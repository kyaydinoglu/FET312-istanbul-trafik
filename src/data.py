"""Bölünmeler, normalleştirme ve pencere veri kümesi."""
import json

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from .config import HORIZON, IN_STEPS, MIN_HOUR_OBS, MIN_INPUT_HOURS, PROC, RESULTS, SOURCE, SOURCE_SPLITS, SPLITS, TARGET

try:
    import holidays
    _TR_HOL = holidays.country_holidays("TR", years=range(2020, 2026))
except Exception:                      # paket yoksa yalnızca hafta sonu
    _TR_HOL = {}


class Grid:
    """Bir bölgenin saatlik ızgarası (npz) + zaman öznitelikleri."""

    def __init__(self, name):
        z = np.load(PROC / f"{name}.npz")
        self.name = name
        self.speed = z["speed"].astype(np.float32)          # (T,H,W), NaN = gözlem yok
        self.count = z["count"].astype(np.float32)
        self.cells = z["cells"]
        self.lat_idx0, self.lon_idx0 = int(z["lat_idx0"]), int(z["lon_idx0"])
        self.times = pd.date_range(str(z["t0"]), periods=len(self.speed), freq="h")
        h = self.times.hour.to_numpy()
        off = (self.times.dayofweek >= 5) | np.array([d in _TR_HOL for d in self.times.date])
        self.tfeat = np.stack([np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24),
                               off.astype(float)], 1).astype(np.float32)   # (T,3)

    def period_mask(self, start, end):
        return (self.times >= pd.Timestamp(start)) & (self.times < pd.Timestamp(end))

    def abs_cells(self):
        i, j = np.nonzero(self.cells)
        return set(zip((i + self.lat_idx0).tolist(), (j + self.lon_idx0).tolist()))


class Normalizer:
    """Yalnızca eğitim döneminden hesaplanan istatistikler."""

    def __init__(self, grid: Grid, train_period):
        m = grid.period_mask(*train_period)
        s = grid.speed[m]
        c = np.log1p(grid.count[m][np.isfinite(s)])
        s = s[np.isfinite(s)]
        self.s_mean, self.s_std = float(s.mean()), float(s.std())
        self.c_mean, self.c_std = float(c.mean()), float(c.std())

    def to_dict(self):
        return dict(s_mean=self.s_mean, s_std=self.s_std, c_mean=self.c_mean, c_std=self.c_std)

    def speed_inv(self, z):
        return z * self.s_std + self.s_mean


def window_starts(grid: Grid, start, end):
    """Hedefin ilk saati t; girdi t-12..t-1, hedef t..t+2. 15 saatin tamamı dönemin içinde olmalı.

    Veri kalitesi filtresi (tüm modeller ve temel modeller için aynı): veride bütün şehrin
    boş olduğu saatler var (ör. Ocak 2024'ün ~yarısı). Hedef saatlerinden biri boşsa ya da
    girdi saatlerinin MIN_INPUT_HOURS'tan azı doluysa pencere kullanılmaz.
    """
    inside = grid.period_mask(start, end)
    obs = np.isfinite(grid.speed[:, grid.cells]).mean(1) >= MIN_HOUR_OBS     # (T,) saat dolu mu
    T = len(grid.times)
    ok = []
    for t in range(IN_STEPS, T - HORIZON + 1):
        if not (inside[t - IN_STEPS] and inside[t + HORIZON - 1]):
            continue
        if obs[t:t + HORIZON].all() and obs[t - IN_STEPS:t].sum() >= MIN_INPUT_HOURS:
            ok.append(t)
    return np.array(ok, dtype=np.int64)


class WindowDataset(Dataset):
    def __init__(self, grid: Grid, norm: Normalizer, starts, fraction=1.0):
        if fraction < 1.0:                       # zamanca en son kısmı tut (doğrulamaya yakın)
            starts = starts[int(len(starts) * (1 - fraction)):]
        self.g, self.n, self.starts = grid, norm, starts
        sp = grid.speed
        mask = np.isfinite(sp)
        sz = np.where(mask, (sp - norm.s_mean) / norm.s_std, 0.0)
        cz = (np.log1p(grid.count) - norm.c_mean) / norm.c_std
        cz = np.where(mask, cz, 0.0)
        self.base = np.stack([sz, cz, mask], 1).astype(np.float16)   # (T,3,H,W)
        self.mask = mask

    def __len__(self):
        return len(self.starts)

    def __getitem__(self, k):
        t = int(self.starts[k])
        b = torch.from_numpy(self.base[t - IN_STEPS:t].astype(np.float32))             # (12,3,H,W)
        tf = torch.from_numpy(self.g.tfeat[t - IN_STEPS:t])[:, :, None, None]
        tf = tf.expand(-1, -1, b.shape[-2], b.shape[-1])
        x = torch.cat([b, tf], 1)                                                       # (12,6,H,W)
        y = torch.from_numpy(self.base[t:t + HORIZON, 0].astype(np.float32))            # (3,H,W) z
        m = torch.from_numpy(self.mask[t:t + HORIZON].astype(np.float32))
        return x, y, m, t


def make_splits(write=True):
    """Bölünme dosyasını yazar ve sızıntı koşullarını sınar."""
    tgt, src = Grid(TARGET.name), Grid(SOURCE.name)
    # 1) Kaynak ve hedef hücreler kesişmez
    overlap = tgt.abs_cells() & src.abs_cells()
    assert not overlap, f"kaynak ve hedef ortak hücre içeriyor: {len(overlap)}"
    # 2) Kaynak dönemi hedefin doğrulama/test döneminden önce biter
    assert pd.Timestamp(SOURCE.end) <= pd.Timestamp(SPLITS["val"][0]), "kaynak dönem doğrulamaya taşıyor"
    # 3) Hedef bölünmeleri sıralı ve çakışmasız
    assert SPLITS["train"][1] <= SPLITS["val"][0] and SPLITS["val"][1] <= SPLITS["test"][0]
    out = {"target": {}, "source": {}}
    for k, (a, b) in SPLITS.items():
        out["target"][k] = {"start": a, "end": b, "n_windows": int(len(window_starts(tgt, a, b)))}
    for k, (a, b) in SOURCE_SPLITS.items():
        out["source"][k] = {"start": a, "end": b, "n_windows": int(len(window_starts(src, a, b)))}
    out["target"]["cells"], out["source"]["cells"] = int(tgt.cells.sum()), int(src.cells.sum())
    out["target"]["grid"], out["source"]["grid"] = list(tgt.cells.shape), list(src.cells.shape)
    if write:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / "splits.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out


if __name__ == "__main__":
    print(json.dumps(make_splits(), indent=2, ensure_ascii=False))
