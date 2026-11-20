"""MAE, RMSE, MAPE ve sıkışıklık F1; yalnızca gözlenen hücre-saatlerde, km/sa cinsinden."""
import numpy as np

from .config import CONGESTION_RATIO, HORIZON, MAPE_MIN_SPEED


def free_flow(grid, train_period):
    """Hücre başına serbest akış hızı = eğitim dönemindeki 95. yüzdelik."""
    s = grid.speed[grid.period_mask(*train_period)]
    with np.errstate(all="ignore"):
        ff = np.nanpercentile(s, 95, axis=0)
    return np.nan_to_num(ff, nan=np.nanmean(ff))


class Metrics:
    def __init__(self, ff):
        self.ff = ff                      # (H,W)
        self.s = {k: np.zeros(HORIZON) for k in ["ae", "se", "ape", "n", "n_ape", "tp", "fp", "fn"]}

    def update(self, pred, true, mask):
        """pred/true/mask: (B, 3, H, W) numpy, km/sa."""
        m = mask > 0
        err = pred - true
        thr = CONGESTION_RATIO * self.ff
        pc, tc = pred < thr, true < thr
        big = m & (true >= MAPE_MIN_SPEED)
        ax = (0, 2, 3)
        s = self.s
        s["ae"] += np.where(m, np.abs(err), 0).sum(ax)
        s["se"] += np.where(m, err ** 2, 0).sum(ax)
        s["n"] += m.sum(ax)
        s["ape"] += np.where(big, np.abs(err) / np.maximum(true, 1e-6), 0).sum(ax)
        s["n_ape"] += big.sum(ax)
        s["tp"] += (m & pc & tc).sum(ax)
        s["fp"] += (m & pc & ~tc).sum(ax)
        s["fn"] += (m & ~pc & tc).sum(ax)

    def result(self):
        s, out = self.s, {}
        n = np.maximum(s["n"], 1)
        per = {
            "mae": s["ae"] / n,
            "rmse": np.sqrt(s["se"] / n),
            "mape": 100 * s["ape"] / np.maximum(s["n_ape"], 1),
            "f1": 2 * s["tp"] / np.maximum(2 * s["tp"] + s["fp"] + s["fn"], 1),
        }
        for k, v in per.items():
            out[k] = float(v.mean())
            for h in range(HORIZON):
                out[f"{k}_h{h + 1}"] = float(v[h])
        return out
