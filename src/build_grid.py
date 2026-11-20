"""Aylık CSV'leri iki yakanın saatlik ızgara dizilerine dönüştürür.

Çıktı: data/processed/{anadolu,avrupa}.npz
    speed  (T, H, W) float16, gözlenmeyen hücre-saat = NaN   [km/sa]
    count  (T, H, W) float16, tekil araç sayısı (gözlenmeyen = 0)
    cells  (H, W)    bool, modele giren hücreler (doğru yaka + yeterli gözlem)
    t0     ilk saat (ISO), lat_idx0 / lon_idx0: ızgara köşesinin geohash indeksleri

    python -m src.build_grid               # gerçek veri
    python -m src.build_grid --synthetic   # duman testi için sahte veri
"""
import argparse

import numpy as np
import pandas as pd

from .config import (BOSPHORUS, BUFFER_CELLS, DLAT, DLON, MIN_OBS_RATE, PROC, RAW,
                     SOURCE, SOURCE_SPLITS, SPLITS, TARGET, Region)

_B32 = {c: i for i, c in enumerate("0123456789bcdefghjkmnpqrstuvwxyz")}


def geohash_index(gh: str):
    """Geohash → (enlem indeksi, boylam indeksi), her biri 15 bit (6 karakter)."""
    lat = lon = 0
    even = True
    for ch in gh:
        v = _B32[ch]
        for b in range(4, -1, -1):
            bit = (v >> b) & 1
            if even:
                lon = (lon << 1) | bit
            else:
                lat = (lat << 1) | bit
            even = not even
    return lat, lon


def lat_idx(lat):
    return int(np.floor((lat + 90) / DLAT))


def lon_idx(lon):
    return int(np.floor((lon + 180) / DLON))


def grid_shape(r: Region):
    i0, i1 = lat_idx(r.lat[0]), lat_idx(r.lat[1])
    j0, j1 = lon_idx(r.lon[0]), lon_idx(r.lon[1])
    return i0, j0, i1 - i0, j1 - j0


def side_mask(r: Region):
    """Hücre merkezinin Boğaz hattına göre doğru yakada olup olmadığı (tamponla)."""
    i0, j0, H, W = grid_shape(r)
    lat_c = (np.arange(i0, i0 + H) + 0.5) * DLAT - 90
    lon_c = (np.arange(j0, j0 + W) + 0.5) * DLON - 180
    bl, bo = zip(*BOSPHORUS)
    border = np.interp(lat_c, bl, bo)[:, None]
    gap = BUFFER_CELLS * DLON
    if r.side == "asia":
        return lon_c[None, :] > border + gap
    return lon_c[None, :] < border - gap


def hours(r: Region):
    return pd.date_range(r.start, pd.Timestamp(r.end) - pd.Timedelta(hours=1), freq="h")


def build(r: Region, train_period):
    i0, j0, H, W = grid_shape(r)
    times = hours(r)
    T = len(times)
    speed = np.full((T, H, W), np.nan, dtype=np.float32)
    count = np.zeros((T, H, W), dtype=np.float32)
    months = pd.period_range(r.start, times[-1], freq="M").strftime("%Y%m")
    cache = {}
    for m in months:
        f = RAW / f"traffic_density_{m}.csv"
        if not f.exists():
            print("eksik dosya, atlandı:", f.name)
            continue
        for ch in pd.read_csv(f, usecols=["DATE_TIME", "GEOHASH", "AVERAGE_SPEED", "NUMBER_OF_VEHICLES"],
                              chunksize=2_000_000):
            ch["GEOHASH"] = ch["GEOHASH"].astype(str).str[:6]
            for g in ch["GEOHASH"].unique():
                if g not in cache:
                    try:
                        a, b = geohash_index(g)
                        cache[g] = (a - i0, b - j0)
                    except KeyError:
                        cache[g] = (-1, -1)
            ij = np.array([cache[g] for g in ch["GEOHASH"]])
            t = ((pd.to_datetime(ch["DATE_TIME"], errors="coerce") - times[0]) / pd.Timedelta(hours=1)).to_numpy()
            ok = (ij[:, 0] >= 0) & (ij[:, 0] < H) & (ij[:, 1] >= 0) & (ij[:, 1] < W) & \
                 np.isfinite(t) & (t >= 0) & (t < T)
            ti = t[ok].astype(int)
            speed[ti, ij[ok, 0], ij[ok, 1]] = ch["AVERAGE_SPEED"].to_numpy()[ok]
            count[ti, ij[ok, 0], ij[ok, 1]] = ch["NUMBER_OF_VEHICLES"].to_numpy()[ok]
        print(r.name, m, "tamam")
    return finish(r, times, speed, count, train_period)


def finish(r, times, speed, count, train_period):
    # Satır 0 = güney; görselleştirmede kuzey üstte olsun diye ters çevrilmez, çizimde origin="lower".
    speed[(speed < 0) | (speed > 200)] = np.nan          # fiziksel olmayan değerler
    tr = (times >= train_period[0]) & (times < train_period[1])
    obs_rate = np.isfinite(speed[tr]).mean(0)
    cells = side_mask(r) & (obs_rate >= MIN_OBS_RATE)
    speed[:, ~cells] = np.nan
    count[:, ~cells] = 0
    PROC.mkdir(parents=True, exist_ok=True)
    i0, j0, H, W = grid_shape(r)
    np.savez_compressed(PROC / f"{r.name}.npz", speed=speed.astype(np.float16), count=count.astype(np.float16),
                        cells=cells, t0=str(times[0]), lat_idx0=i0, lon_idx0=j0)
    print(f"{r.name}: T={len(times)} H={H} W={W} hücre={cells.sum()} "
          f"gözlem oranı (eğitim)={np.isfinite(speed[tr]).mean():.3f}")


def synthetic(r: Region, train_period, seed=0):
    """Gerçek veriye benzeyen sahte ızgara: günlük/haftalık döngü + yerel sıkışıklık + eksikler."""
    rng = np.random.default_rng(seed)
    _, _, H, W = grid_shape(r)
    times = hours(r)
    h = times.hour.to_numpy()[:, None, None]
    dow = times.dayofweek.to_numpy()[:, None, None]
    free = 40 + 30 * rng.random((1, H, W))
    peak = np.exp(-((h - 8) ** 2) / 3) + np.exp(-((h - 18) ** 2) / 4)
    peak = peak * np.where(dow >= 5, 0.4, 1.0)
    jam = 0.6 * rng.random((1, H, W))
    speed = free * (1 - jam * peak) + rng.normal(0, 3, (len(times), H, W))
    count = np.maximum(0, 50 * (0.3 + peak) * rng.random((1, H, W)) + rng.normal(0, 5, (len(times), H, W)))
    miss = rng.random((len(times), H, W)) < 0.15 * (1 - peak)
    speed = np.where(miss, np.nan, speed).astype(np.float32)
    count = np.where(miss, 0, count).astype(np.float32)
    return finish(r, times, speed, count, train_period)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--only", choices=["anadolu", "avrupa"])
    a = ap.parse_args()
    for r, tp in [(TARGET, SPLITS["train"]), (SOURCE, SOURCE_SPLITS["train"])]:
        if a.only and r.name != a.only:
            continue
        synthetic(r, tp) if a.synthetic else build(r, tp)


if __name__ == "__main__":
    main()
