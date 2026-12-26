import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import HORIZON, RESULTS, SPLITS, TARGET

PAL = {"A": "#16324F", "B1": "#8A97A8", "Bpart": "#E3A869", "B2": "#C4661A", "unet": "#0B7A75"}
INK, GRID = "#1B2333", "#E3E8ED"
SEQ = matplotlib.colors.LinearSegmentedColormap.from_list("bogaz", ["#DCE6EF", "#6F8FAF", "#16324F", "#0B1A2A"])
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9AA6B2",
    "axes.labelcolor": INK, "xtick.color": "#5A6675", "ytick.color": "#5A6675", "text.color": INK,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.labelsize": 10,
    "legend.frameon": False, "grid.color": GRID, "grid.linewidth": .8, "font.size": 10,
})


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


NAMES = {"A": "A (sıfırdan)", "B1": "B1 (yalnızca başlık)", "Bpart": "B2 (kısmi: cell2 + başlık)",
         "B2": "B3 (tam ince ayar)"}


def _mean_hist(tag):
    hs = [pd.read_csv(f).set_index("epoch") for f in sorted((RESULTS / "history").glob(f"{tag}_s*.csv"))]
    if not hs:
        return None
    c = pd.concat(hs, keys=range(len(hs)))
    return c.groupby(level=1).agg(["mean", "std"])


def curves_mean():
    tags = [t for t in ("A", "B1", "Bpart", "B2") if _mean_hist(t) is not None]
    fig = plt.figure(figsize=(12, 7))
    gs = fig.add_gridspec(2, 3)
    ax = [fig.add_subplot(gs[i // 3, i % 3]) for i in range(len(tags))]
    ax.append(fig.add_subplot(gs[1, len(tags) - 3:]) if len(tags) > 3 else fig.add_subplot(gs[1, :]))
    col = PAL
    for i, t in enumerate(tags):
        h = _mean_hist(t)
        a = ax[i]
        for k, sty in (("train_loss", "--"), ("val_loss", "-")):
            m, sd = h[(k, "mean")], h[(k, "std")].fillna(0)
            a.plot(h.index, m, sty, color=col[t], label="eğitim" if k == "train_loss" else "doğrulama")
            a.fill_between(h.index, m - sd, m + sd, color=col[t], alpha=.15)
        if t in ("Bpart", "B2"):
            a.axvline(5.5, color="#9AA6B2", lw=.8, ls=":")
        a.set(title=NAMES[t], xlabel="epoch", ylabel="maskeli L1 (std.)" if i % 3 == 0 else None)
        a.grid(True)
        a.legend(fontsize=8)
        m, sd = h[("val_mae", "mean")], h[("val_mae", "std")].fillna(0)
        ax[-1].plot(h.index, m, "o-" if t == "B1" else "-", ms=4, lw=2.5 if t == "B1" else 1.5,
                    color=col[t], label=NAMES[t], zorder=3 if t == "B1" else 2)
        ax[-1].fill_between(h.index, m - sd, m + sd, color=col[t], alpha=.15)
    ax[-1].set(title="Doğrulama MAE (B2 ve B3, B1'in 5. epoch'undan devam eder)", xlabel="epoch",
               ylabel="km/sa", ylim=(3.2, 4.4), xticks=range(1, 21))
    ax[-1].grid(True)
    ax[-1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_curves_mean.png", dpi=150)


def fraction():
    v = pd.read_csv(RESULTS / "val_runs.csv")
    v = v[v["tag"].str.match(r"^(A|B)(_f\d+_?)?\d?$")]
    v["model"] = v["tag"].str.replace(r"_f\d+_?", "", regex=True).replace({"B2": "B3"})
    g = v.groupby(["model", "fraction"])["val_mae"].agg(["mean", "std"]).reset_index()
    fig, ax = plt.subplots(figsize=(5, 4))
    fc = {"A": PAL["A"], "B1": PAL["B1"], "B3": PAL["B2"]}
    for m, d in g.groupby("model"):
        ax.errorbar(d["fraction"] * 100, d["mean"], yerr=d["std"], marker="o", capsize=3, label=m,
                    color=fc.get(m), lw=2)
    ax.set(xlabel="hedef eğitim verisi (%)", ylabel="doğrulama MAE (km/sa)", xscale="log")
    ax.set_xticks([10, 25, 100])
    ax.set_xticklabels(["%10", "%25", "%100"])
    ax.minorticks_off()
    ax.grid(True)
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
    fig.savefig(RESULTS / f"fig_pred_true_{tag}.png", dpi=150)
    err = np.where(m, np.abs(pred - true), -1)
    flat = np.argsort(err.ravel())[::-1][:30]
    k, h, i, j = np.unravel_index(flat, err.shape)
    t = g.times[starts[k] + h]
    pd.DataFrame({"zaman": t, "ufuk": h + 1, "satir": i, "sutun": j,
                  "gercek": true[k, h, i, j], "tahmin": pred[k, h, i, j],
                  "mutlak_hata": err[k, h, i, j], "saat": t.hour, "gun": t.day_name()}
                 ).to_csv(RESULTS / f"largest_errors_{tag}.csv", index=False)
    hrs = (np.asarray(g.times[starts].hour)[:, None] + np.arange(HORIZON)) % 24
    abs_err = np.where(m, np.abs(pred - true), np.nan)
    by = [np.nanmean(abs_err[hrs == hh]) if (hrs == hh).any() else np.nan for hh in range(24)]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(range(24), by)
    ax.set(xlabel="saat", ylabel="MAE (km/sa)", title=f"{NAMES.get(tag, tag)}: saate göre test MAE")
    fig.tight_layout()
    fig.savefig(RESULTS / f"fig_mae_by_hour_{tag}.png", dpi=150)


def _test_arrays(tag, g):
    z = np.load(RESULTS / f"test_preds_{tag}.npz")
    pred, starts = z["pred"].astype(np.float32), z["starts"]
    true = np.stack([g.speed[t:t + HORIZON] for t in starts])
    return pred, true, np.isfinite(true), starts


def compare(tag_a, tag_b, name_a, name_b):
    from .data import Grid
    g = Grid(TARGET.name)
    fig, ax = plt.subplots(2, HORIZON, figsize=(12, 7.2))
    hours = {}
    for row, (tag, name) in enumerate(((tag_a, name_a), (tag_b, name_b))):
        pred, true, m, starts = _test_arrays(tag, g)
        for h in range(HORIZON):
            p, y = pred[:, h][m[:, h]], true[:, h][m[:, h]]
            ax[row, h].hexbin(y, p, gridsize=60, bins="log", mincnt=1, cmap=SEQ)
            lim = [0, np.nanpercentile(y, 99.5)]
            ax[row, h].plot(lim, lim, "--", color=PAL["B2"], lw=1.2)
            ax[row, h].set(xlabel="gerçek (km/sa)", ylabel="tahmin (km/sa)", title=f"{name}: {h + 1} saat sonrası")
        hrs = (np.asarray(g.times[starts].hour)[:, None] + np.arange(HORIZON)) % 24
        e = np.where(m, np.abs(pred - true), np.nan)
        hours[name] = [np.nanmean(e[hrs == hh]) for hh in range(24)]
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_pred_true_AB.png", dpi=150)
    fig, ax = plt.subplots(figsize=(7, 3))
    w = 0.4
    for k, (name, v) in enumerate(hours.items()):
        ax.bar(np.arange(24) + (k - 0.5) * w, v, w, label=name, color=(PAL[tag_a], PAL[tag_b])[k])
    ax.set(xlabel="saat", ylabel="test MAE (km/sa)", xticks=range(0, 24, 2))
    ax.legend(fontsize=9)
    ax.grid(True, axis="y")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_mae_by_hour_AB.png", dpi=150)


def cover():
    from .data import Grid
    g = Grid(TARGET.name)
    sel = g.period_mask(*SPLITS["train"]) & (g.times.hour == 18) & (g.times.dayofweek < 5)
    with np.errstate(all="ignore"):
        m = np.nanmean(g.speed[sel], 0)
    m = np.where(g.cells, m, np.nan)
    h, w = m.shape
    fig = plt.figure(figsize=(w / 8, h / 8))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(m, origin="lower", vmin=10, vmax=80, cmap="RdYlGn", interpolation="nearest")
    ax.axis("off")
    fig.savefig(RESULTS / "fig_cover_map.png", dpi=200, transparent=True)


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    {"curves": lambda: curves(rest or ["A", "B1", "Bpart", "B2"]), "curves_mean": curves_mean, "fraction": fraction,
     "errors": lambda: errors(rest[0] if rest else "B2"),
     "compare": lambda: compare(*rest), "cover": cover}[cmd]()
