"""Eğitim: A (sıfırdan), ön eğitim (kaynak), B (B1 başlık → B2 ince ayar), ek modeller.

    python -m src.train --stage A        --seeds 0 1 2
    python -m src.train --stage pretrain --seeds 0 1 2
    python -m src.train --stage B        --seeds 0 1 2
    python -m src.train --stage Bpart    --seeds 0 1 2   # kısmi ince ayar: B1'den, yalnızca cell2 + başlık
    python -m src.train --stage unet|mlp --seeds 0 1 2
    python -m src.train --stage A --fraction 0.1 --tag A_f10      # veri miktarı deneyi

Her çalıştırma results/history/<tag>_s<seed>.csv (epoch başına kayıp ve doğrulama metrikleri),
results/val_runs.csv (tohum başına özet) ve checkpoints/<tag>_s<seed>.pt yazar. Test kümesine dokunmaz.
"""
import argparse
import csv
import json
import random
import time
from dataclasses import asdict

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from .config import CKPT, RESULTS, SOURCE, SOURCE_SPLITS, SPLITS, TARGET, TrainCfg
from .data import Grid, Normalizer, WindowDataset, window_starts
from .metrics import Metrics, free_flow
from .models import build_model, count_params

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def set_seed(s):
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)
    torch.cuda.manual_seed_all(s)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def masked_l1(pred, y, m):
    return (torch.abs(pred - y) * m).sum() / m.sum().clamp_min(1)


def loader(ds, cfg, shuffle, seed=0):
    g = torch.Generator()
    g.manual_seed(seed)
    # Eğitim pencereleri yalnızca eğitim döneminin içinde karıştırılır; dönemler arası karışma yok.
    return DataLoader(ds, batch_size=cfg.batch_size, shuffle=shuffle, generator=g,
                      num_workers=cfg.num_workers, pin_memory=DEV.type == "cuda", drop_last=False)


@torch.no_grad()
def evaluate(model, dl, norm, ff, collect=False):
    model.eval()
    met, loss_sum, n = Metrics(ff), 0.0, 0
    keep = []
    for x, y, m, t in dl:
        x, y, m = x.to(DEV), y.to(DEV), m.to(DEV)
        p = model(x)
        loss_sum += masked_l1(p, y, m).item() * len(x)
        n += len(x)
        pk, yk = norm.speed_inv(p.float().cpu().numpy()), norm.speed_inv(y.cpu().numpy())
        met.update(pk, yk, m.cpu().numpy())
        if collect:
            keep.append((t.numpy(), pk.astype(np.float32), yk.astype(np.float32), m.cpu().numpy() > 0))
    out = met.result()
    out["loss"] = loss_sum / max(n, 1)
    return (out, keep) if collect else out


def fit(model, train_dl, val_dl, norm, ff, groups, epochs, patience, cfg, log, start_epoch=0):
    """Doğrulama MAE'sine göre erken durdurma; en iyi ağırlıklar geri yüklenir."""
    opt = torch.optim.Adam(groups, weight_decay=cfg.weight_decay)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, factor=0.5, patience=2)
    scaler = torch.cuda.amp.GradScaler(enabled=cfg.amp and DEV.type == "cuda")
    best, best_state, bad = float("inf"), None, 0
    for ep in range(epochs):
        model.train()
        tl, n, t0 = 0.0, 0, time.time()
        for x, y, m, _ in train_dl:
            x, y, m = x.to(DEV), y.to(DEV), m.to(DEV)
            opt.zero_grad(set_to_none=True)
            with torch.autocast(DEV.type, enabled=cfg.amp and DEV.type == "cuda"):
                loss = masked_l1(model(x), y, m)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tl += loss.item() * len(x)
            n += len(x)
        v = evaluate(model, val_dl, norm, ff)
        sched.step(v["mae"])
        log.append({"epoch": start_epoch + ep + 1, "train_loss": tl / max(n, 1), "val_loss": v["loss"],
                    "val_mae": v["mae"], "val_rmse": v["rmse"], "lr": opt.param_groups[0]["lr"],
                    "sec": round(time.time() - t0, 1)})
        print(log[-1])
        if v["mae"] < best - 1e-4:
            best, bad = v["mae"], 0
            best_state = {k: t.detach().clone() for k, t in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best_state)
    return best


def save_run(tag, seed, model, log, val, extra):
    (RESULTS / "history").mkdir(parents=True, exist_ok=True)
    CKPT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(RESULTS / "history" / f"{tag}_s{seed}.csv", index=False)
    torch.save(model.state_dict(), CKPT / f"{tag}_s{seed}.pt")
    extra = {k: extra.get(k) for k in ("params", "trainable", "sec", "fraction")}   # sabit sütun sırası
    row = {"tag": tag, "seed": seed, **extra, **{f"val_{k}": v for k, v in sorted(val.items())}}
    f = RESULTS / "val_runs.csv"
    new = not f.exists()
    with open(f, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["A", "pretrain", "B", "Bpart", "unet", "mlp"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--tag")
    ap.add_argument("--fraction", type=float, default=1.0)
    ap.add_argument("--cfg", default="{}", help='TrainCfg alanlarını değiştirmek için JSON, örn. {"lr":3e-4}')
    a = ap.parse_args()
    cfg = TrainCfg(**json.loads(a.cfg))
    cfg.train_fraction = a.fraction
    tag = a.tag or a.stage
    RESULTS.mkdir(parents=True, exist_ok=True)

    tgt = Grid(TARGET.name)
    ff = free_flow(tgt, SPLITS["train"])
    if a.stage in ("pretrain", "B", "Bpart"):
        src = Grid(SOURCE.name)
        norm = Normalizer(src, SOURCE_SPLITS["train"])       # B, önceden eğitilmiş modelin ön işlemesini kullanır
    else:
        norm = Normalizer(tgt, SPLITS["train"])
    (RESULTS / f"norm_{tag}.json").write_text(json.dumps(norm.to_dict(), indent=2))
    (RESULTS / f"cfg_{tag}.json").write_text(json.dumps(asdict(cfg), indent=2))   # test, modeli bununla kurar

    if a.stage == "pretrain":
        ff_src = free_flow(src, SOURCE_SPLITS["train"])
        tr = WindowDataset(src, norm, window_starts(src, *SOURCE_SPLITS["train"]))
        va = WindowDataset(src, norm, window_starts(src, *SOURCE_SPLITS["val"]))
    else:
        tr = WindowDataset(tgt, norm, window_starts(tgt, *SPLITS["train"]), fraction=cfg.train_fraction)
        va = WindowDataset(tgt, norm, window_starts(tgt, *SPLITS["val"]))
    print(f"{tag}: eğitim {len(tr)} pencere, doğrulama {len(va)} pencere, cihaz {DEV}")

    for seed in a.seeds:
        set_seed(seed)
        tdl, vdl = loader(tr, cfg, True, seed), loader(va, cfg, False)
        log, t0 = [], time.time()
        if a.stage in ("A", "unet", "mlp"):
            model = build_model("convlstm" if a.stage == "A" else a.stage, cfg).to(DEV)
            fit(model, tdl, vdl, norm, ff, [{"params": model.parameters(), "lr": cfg.lr}],
                cfg.epochs, cfg.patience, cfg, log)
            extra = {"params": count_params(model), "trainable": count_params(model, True)}
        elif a.stage == "pretrain":
            model = build_model("convlstm", cfg).to(DEV)
            fit(model, tdl, vdl, norm, ff_src, [{"params": model.parameters(), "lr": cfg.lr}],
                cfg.pretrain_epochs, cfg.patience, cfg, log)
            extra = {"params": count_params(model), "trainable": count_params(model, True)}
        elif a.stage == "Bpart":
            # Raporda B2 (kısmi ince ayar). B1'in kaydedilmiş ağırlıklarından başlar (B3 ile aynı başlangıç),
            # stem + cell1 donuk; yalnızca son ConvLSTM bloğu (cell2) ve başlık eğitilir.
            model = build_model("convlstm", cfg).to(DEV)
            model.load_state_dict(torch.load(CKPT / f"B1_s{seed}.pt", map_location=DEV))
            log = pd.read_csv(RESULTS / "history" / f"B1_s{seed}.csv").to_dict("records")
            for n, p in model.named_parameters():
                p.requires_grad = n.startswith(("cell2.", "head."))
            fit(model, tdl, vdl, norm, ff, [{"params": list(model.cell2.parameters()), "lr": cfg.b2_lr_body},
                                            {"params": model.head_parameters(), "lr": cfg.b2_lr_head}],
                cfg.b2_epochs, cfg.patience, cfg, log, start_epoch=len(log))
            extra = {"params": count_params(model), "trainable": count_params(model, True)}
        else:  # B
            model = build_model("convlstm", cfg).to(DEV)
            model.load_state_dict(torch.load(CKPT / f"pretrain_s{seed}.pt", map_location=DEV))
            model.reset_head()                                     # yeni başlık
            # B1: gövde donuk, yalnızca başlık
            for p in model.body_parameters():
                p.requires_grad = False
            b1_trainable = count_params(model, True)
            fit(model, tdl, vdl, norm, ff, [{"params": model.head_parameters(), "lr": cfg.lr}],
                cfg.b1_epochs, cfg.patience, cfg, log)
            v1 = evaluate(model, vdl, norm, ff)
            save_run(f"{tag}1", seed, model, log, v1, {"params": count_params(model), "trainable": b1_trainable,
                                                         "sec": round(time.time() - t0, 1),
                                                         "fraction": cfg.train_fraction})
            # B2: tüm katmanlar çözülür, gövdeye küçük öğrenme oranı
            for p in model.body_parameters():
                p.requires_grad = True
            fit(model, tdl, vdl, norm, ff, [{"params": model.body_parameters(), "lr": cfg.b2_lr_body},
                                            {"params": model.head_parameters(), "lr": cfg.b2_lr_head}],
                cfg.b2_epochs, cfg.patience, cfg, log, start_epoch=len(log))
            tag_final = f"{tag}2"
            extra = {"params": count_params(model), "trainable": count_params(model, True)}
        v = evaluate(model, vdl, norm, ff if a.stage != "pretrain" else ff_src)
        extra["sec"] = round(time.time() - t0, 1)
        extra["fraction"] = cfg.train_fraction
        save_run(tag_final if a.stage == "B" else tag, seed, model, log, v, extra)
        print(tag, seed, {k: round(x, 3) for k, x in v.items() if "_h" not in k})


if __name__ == "__main__":
    main()
