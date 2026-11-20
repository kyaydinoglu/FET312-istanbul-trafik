"""Rapor şekilleri: öğrenme eğrileri, veri miktarı eğrisi, tahmin–gerçek, en büyük hatalar.

    python -m src.plots curves A B             # results/fig_curves.png
    python -m src.plots fraction               # results/fig_fraction.png (A_f10, B_f10, ... etiketleri)
    python -m src.plots errors B2              # test sonrası: fig_pred_true.png + largest_errors.csv
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import HORIZON, RESULTS, SPLITS, TARGET  # noqa: E402


def curves(tags):
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for tag in tags:
        for f in sorted((RESULTS / "history").glob(f"{tag}_s*.csv")):
            h = pd.read_csv(f)
            lab = f.stem
            ax[0].plot(h.epoch, h.train_loss, "--", alpha=.7, label=f"{lab} eğitim")
            ax[0].plot(h.epoch, h.val_loss, alpha=.9, label=f"{lab} doğrulama")
            ax[1].plot(h.epoch, h.val_mae, label=lab)
    ax[0].set(xlabel="epoch", ylabel="maskeli L1 (standartlaştırılmış)", title="Kayıp")
    ax[1].set(xlabel="epoch", ylabel="MAE (km/sa)", title="Doğrulama MAE")
    for a in ax:
        a.grid(alpha=.3)
    ax[0].legend(fontsize=6, ncol=2)
    ax[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_curves.png", dpi=150)


def fraction():
    v = pd.read_csv(RESULTS / "val_runs.csv")
    v = v[v["tag"].str.match(r"^(A|B)(_f\d+_?)?\d?$")]                 # A, B1, B2 ve _fNN sürümleri
    v["model"] = v["tag"].str.replace(r"_f\d+_?", "", regex=True)       # A_f10 → A, B_f10_2 → B2
    g = v.groupby(["model", "fraction"])["val_mae"].agg(["mean", "std"]).reset_index()
    fig, ax = plt.subplots(figsize=(5, 4))
    for m, d in g.groupby("model"):
        ax.errorbar(d["fraction"] * 100, d["mean"], yerr=d["std"], marker="o", capsize=3, label=m)
    ax.set(xlabel="hedef eğitim verisi (%)", ylabel="doğrulama MAE (km/sa)", xscale="log")
    ax.grid(alpha=.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_fraction.png", dpi=150)


def errors(tag):
    from .data import Grid
    z = np.load(RESULTS / f"test_preds_{tag}.npz")
    pred, starts = z["pred"].astype(np.float32), z["starts"]
    g = Grid(TARGET.name)
    true = np.stack([g.speed[t:t + HORIZON] for t in starts])
    m = np.isfinite(true)
    fig, ax = plt.subplots(1, HORIZON, figsize=(13, 4))
    for h in range(HORIZON):
        p, y = pred[:, h][m[:, h]], true[:, h][m[:, h]]
        ax[h].hexbin(y, p, gridsize=60, bins="log", mincnt=1)
        lim = [0, np.nanpercentile(y, 99.5)]
        ax[h].plot(lim, lim, "r--", lw=1)
        ax[h].set(xlabel="gerçek (km/sa)", ylabel="tahmin (km/sa)", title=f"{h + 1} saat sonrası")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_pred_true.png", dpi=150)
    # En büyük 30 hata: ne zaman, nerede
    err = np.where(m, np.abs(pred - true), -1)
    flat = np.argsort(err.ravel())[::-1][:30]
    k, h, i, j = np.unravel_index(flat, err.shape)
    t = g.times[starts[k] + h]
    pd.DataFrame({"zaman": t, "ufuk": h + 1, "satir": i, "sutun": j,
                  "gercek": true[k, h, i, j], "tahmin": pred[k, h, i, j],
                  "mutlak_hata": err[k, h, i, j], "saat": t.hour, "gun": t.day_name()}
                 ).to_csv(RESULTS / f"largest_errors_{tag}.csv", index=False)
    # Saat ve gün bazında MAE
    hrs = (np.asarray(g.times[starts].hour)[:, None] + np.arange(HORIZON)) % 24       # (N,3)
    abs_err = np.where(m, np.abs(pred - true), np.nan)            # (N,3,H,W)
    by = [np.nanmean(abs_err[hrs == hh]) if (hrs == hh).any() else np.nan for hh in range(24)]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(range(24), by)
    ax.set(xlabel="saat", ylabel="MAE (km/sa)", title=f"{tag}: saate göre test MAE")
    fig.tight_layout()
    fig.savefig(RESULTS / f"fig_mae_by_hour_{tag}.png", dpi=150)


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    {"curves": lambda: curves(rest or ["A", "B1", "B2"]), "fraction": fraction,
     "errors": lambda: errors(rest[0] if rest else "B2")}[cmd]()
