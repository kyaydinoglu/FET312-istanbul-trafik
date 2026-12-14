"""Temel modeller, doğrulama özetleri ve TEK SEFERLİK test değerlendirmesi.

    python -m src.evaluate --split val              # temel modeller doğrulamada + tohum özetleri
    python -m src.evaluate --split test --final     # en sonda, bir kez (results/TEST_USED oluşur)
    python -m src.evaluate --split test --final --add Bpart   # sonradan eklenen B2 (kısmi) senaryosu, bir kez

Test için hangi modellerin kullanılacağı results/selected.json dosyasında yazılır, örn.
    {"models": ["A", "B1", "B2"]}
Bu dosya yalnızca doğrulama sonuçlarına bakılarak doldurulur.
"""
import argparse
import json

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from .config import CKPT, HORIZON, IN_STEPS, RESULTS, SEASON, SOURCE, SOURCE_SPLITS, SPLITS, TARGET, TrainCfg
from .data import Grid, Normalizer, WindowDataset, window_starts
from .metrics import Metrics, free_flow
from .models import build_model

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")   # MPS ConvLSTM’de tutarsız sonuç verdi


# ------------------------------------------------------------------ temel modeller
def cell_mean(g):
    s = g.speed[g.period_mask(*SPLITS["train"])]
    with np.errstate(all="ignore"):
        m = np.nanmean(s, 0)
    return np.nan_to_num(m, nan=np.nanmean(m))


def baseline_last(g, starts, fallback):
    out = np.empty((len(starts), HORIZON) + g.speed.shape[1:], np.float32)
    for k, t in enumerate(starts):
        win = g.speed[t - IN_STEPS:t]
        last = pd.DataFrame(win.reshape(IN_STEPS, -1)).ffill().iloc[-1].to_numpy().reshape(win.shape[1:])
        last = np.where(np.isfinite(last), last, fallback)
        out[k] = last[None]
    return out


def baseline_seasonal(g, starts, fallback):
    out = np.empty((len(starts), HORIZON) + g.speed.shape[1:], np.float32)
    for k, t in enumerate(starts):
        for h in range(HORIZON):
            v = g.speed[t + h - SEASON] if t + h - SEASON >= 0 else fallback
            out[k, h] = np.where(np.isfinite(v), v, fallback)
    return out


def ridge_features(ds, k):
    x, _, _, _ = ds[k]                          # (12,6,H,W)
    x = x.numpy()
    f = np.concatenate([x[:, 0], x[:, 2], x[-1, 3:6]], 0)    # 12 hız + 12 maske + 3 zaman = 27
    return f.reshape(f.shape[0], -1).T                        # (H·W, 27)


def fit_ridge(ds, cells, max_rows=2_000_000, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(ds))[: max(1, max_rows // max(cells.sum(), 1))]
    X, Y, M = [], [], []
    cflat = cells.ravel()
    for k in idx:
        X.append(ridge_features(ds, k)[cflat])
        _, y, m, _ = ds[k]
        Y.append(y.numpy().reshape(HORIZON, -1).T[cflat])
        M.append(m.numpy().reshape(HORIZON, -1).T[cflat] > 0)
    X, Y, M = np.concatenate(X), np.concatenate(Y), np.concatenate(M)
    return [ridge_fit(X[M[:, h]], Y[M[:, h], h]) for h in range(HORIZON)]


def ridge_fit(X, y, alpha=1.0):
    """Kapalı biçimli ridge (sabit terim cezasız): (XᵀX + αI) w = Xᵀy."""
    Xb = np.hstack([X, np.ones((len(X), 1))]).astype(np.float64)
    reg = alpha * np.eye(Xb.shape[1])
    reg[-1, -1] = 0
    return np.linalg.solve(Xb.T @ Xb + reg, Xb.T @ y)


def ridge_predict(w, X):
    return X @ w[:-1] + w[-1]


def baseline_ridge(models, ds, norm):
    H, W = ds.g.speed.shape[1:]
    out = np.empty((len(ds), HORIZON, H, W), np.float32)
    for k in range(len(ds)):
        f = ridge_features(ds, k)
        for h, r in enumerate(models):
            out[k, h] = norm.speed_inv(ridge_predict(r, f)).reshape(H, W)
    return out


def score(pred, g, starts, ff):
    met = Metrics(ff)
    for a in range(0, len(starts), 64):
        st = starts[a:a + 64]
        true = np.stack([g.speed[t:t + HORIZON] for t in st])
        m = np.isfinite(true)
        met.update(pred[a:a + 64], np.nan_to_num(true), m.astype(np.float32))
    return met.result()


# ------------------------------------------------------------------ sinir ağları
def model_predict(tag, seed, split):
    """tag: A, B1, B2, unet, mlp, A_f10, B_f10_2, ... Döndürür: (B,3,H,W) km/sa tahmin."""
    tgt = Grid(TARGET.name)
    if tag.startswith("B"):
        norm = Normalizer(Grid(SOURCE.name), SOURCE_SPLITS["train"])
    else:
        norm = Normalizer(tgt, SPLITS["train"])
    # B1/B2/Bpart (ve B_f10_1/2) aynı B çalıştırmasının ayarlarını paylaşır
    run = (tag[:-1] if "_" in tag else "B") if tag.startswith("B") else tag
    cfg = TrainCfg(**json.loads((RESULTS / f"cfg_{run}.json").read_text()))
    name = "convlstm" if tag[0] in "AB" else tag
    model = build_model(name, cfg).to(DEV)
    model.load_state_dict(torch.load(CKPT / f"{tag}_s{seed}.pt", map_location=DEV))
    model.eval()
    ds = WindowDataset(tgt, norm, window_starts(tgt, *SPLITS[split]))
    preds = []
    with torch.no_grad():
        for x, _, _, _ in DataLoader(ds, batch_size=32):
            preds.append(norm.speed_inv(model(x.to(DEV)).float().cpu().numpy()))
    return np.concatenate(preds)


def summarize(df, by="model"):
    num = [c for c in df.columns if c not in (by, "seed") and df[c].dtype != object]
    g = df.groupby(by)[num]
    out = g.mean().round(3).astype(str) + " ± " + g.std(ddof=1).fillna(0).round(3).astype(str)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["val", "test"], required=True)
    ap.add_argument("--final", action="store_true", help="test için zorunlu onay")
    ap.add_argument("--add", nargs="+", help="test kullanıldıktan sonra eklenen yeni senaryo(lar); "
                    "yalnızca daha önce testte değerlendirilmemiş modeller, her biri bir kez")
    ap.add_argument("--seeds", type=int, nargs="+", default=TrainCfg().seeds)
    a = ap.parse_args()
    flag = RESULTS / "TEST_USED"
    if a.split == "test" and a.final and a.add:
        return add_to_test(a.add, a.seeds)
    if a.split == "test":
        if not a.final:
            raise SystemExit("Test kümesi yalnızca en sonda, --final ile bir kez kullanılır.")
        if flag.exists():
            raise SystemExit(f"Test kümesi zaten kullanıldı ({flag.read_text().strip()}).")
    RESULTS.mkdir(parents=True, exist_ok=True)

    tgt = Grid(TARGET.name)
    ff = free_flow(tgt, SPLITS["train"])
    fb = cell_mean(tgt)
    norm = Normalizer(tgt, SPLITS["train"])
    starts = window_starts(tgt, *SPLITS[a.split])
    rows = []
    for name, pred in [("last_value", baseline_last(tgt, starts, fb)),
                       ("seasonal_naive", baseline_seasonal(tgt, starts, fb))]:
        rows.append({"model": name, "seed": 0, **score(pred, tgt, starts, ff)})
    tr = WindowDataset(tgt, norm, window_starts(tgt, *SPLITS["train"]))
    ds = WindowDataset(tgt, norm, starts)
    ridge = fit_ridge(tr, tgt.cells)
    rows.append({"model": "linear_ridge", "seed": 0, **score(baseline_ridge(ridge, ds, norm), tgt, starts, ff)})

    if a.split == "test":
        sel = json.loads((RESULTS / "selected.json").read_text())["models"]
        for tag in sel:
            for seed in a.seeds:
                pred = model_predict(tag, seed, "test")
                rows.append({"model": tag, "seed": seed, **score(pred, tgt, starts, ff)})
                if seed == 0:
                    np.savez_compressed(RESULTS / f"test_preds_{tag}.npz", pred=pred.astype(np.float16),
                                        starts=starts)
        flag.write_text(pd.Timestamp.now().isoformat())

    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / f"{a.split}_baselines_and_models.csv", index=False)
    if a.split == "val" and (RESULTS / "val_runs.csv").exists():
        v = pd.read_csv(RESULTS / "val_runs.csv").rename(columns={"tag": "model"})
        v.columns = [c.replace("val_", "") for c in v.columns]
        df = pd.concat([df, v[[c for c in v.columns if c in df.columns or c in ("params", "trainable", "sec")]]])
    s = summarize(df)
    s.to_csv(RESULTS / f"{a.split}_summary.csv")
    print(s[["mae", "rmse", "mape", "f1"]])


def add_to_test(tags, seeds):
    """Test zaten kullanıldıktan sonra eklenen senaryoyu (B2 kısmi ince ayar) bir kez değerlendirir.
    Daha önce test edilmiş hiçbir model yeniden çalıştırılmaz; seçim yalnızca doğrulamaya dayanır."""
    old = pd.read_csv(RESULTS / "test_baselines_and_models.csv")
    tgt = Grid(TARGET.name)
    ff = free_flow(tgt, SPLITS["train"])
    starts = window_starts(tgt, *SPLITS["test"])
    rows = []
    for tag in tags:
        flag = RESULTS / f"TEST_USED_{tag}"
        if tag in set(old["model"]) or flag.exists():
            raise SystemExit(f"{tag} testte zaten değerlendirildi.")
        for seed in seeds:
            pred = model_predict(tag, seed, "test")
            rows.append({"model": tag, "seed": seed, **score(pred, tgt, starts, ff)})
            if seed == 0:
                np.savez_compressed(RESULTS / f"test_preds_{tag}.npz", pred=pred.astype(np.float16), starts=starts)
        flag.write_text(pd.Timestamp.now().isoformat())
    df = pd.concat([old, pd.DataFrame(rows)])
    df.to_csv(RESULTS / "test_baselines_and_models.csv", index=False)
    s = summarize(df)
    s.to_csv(RESULTS / "test_summary.csv")
    print(s[["mae", "rmse", "mape", "f1"]])


if __name__ == "__main__":
    main()
