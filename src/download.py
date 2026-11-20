"""İBB saatlik trafik yoğunluğu CSV'lerini indirir (yalnızca gereken aylar).

    python -m src.download                 # Temmuz 2021 – Ocak 2025 (43 dosya, ~5 GB)
    python -m src.download --months 202401 202402
"""
import argparse
import re
import time

import pandas as pd
import requests
from tqdm import tqdm

from .config import CKAN_PACKAGE, RAW, SOURCE, TARGET


def needed_months():
    start = min(SOURCE.start, TARGET.start)
    end = max(SOURCE.end, TARGET.end)
    return [p.strftime("%Y%m") for p in pd.period_range(start, pd.Timestamp(end) - pd.Timedelta(days=1), freq="M")]


def resource_urls():
    res = requests.get(CKAN_PACKAGE, timeout=60).json()["result"]["resources"]
    out = {}
    for r in res:
        m = re.search(r"traffic_density_(\d{6})\.csv", r.get("url", ""))
        if m:
            out[m.group(1)] = r["url"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", nargs="*")
    a = ap.parse_args()
    months = a.months or needed_months()
    urls = resource_urls()
    RAW.mkdir(parents=True, exist_ok=True)
    missing = [m for m in months if m not in urls]
    if missing:
        print("Portalda bulunamayan aylar:", missing)
    for m in months:
        if m not in urls:
            continue
        dst = RAW / f"traffic_density_{m}.csv"
        if dst.exists() and dst.stat().st_size > 0:
            continue
        tmp = dst.with_suffix(".part")
        for attempt in range(6):                  # portal zaman zaman bağlantıyı kesiyor
            try:
                fetch(urls[m], tmp, m)
                break
            except requests.RequestException as e:
                print(f"{m}: {e.__class__.__name__}, yeniden deneniyor ({attempt + 1}/6)")
                time.sleep(10 * (attempt + 1))
        else:
            raise SystemExit(f"{m} indirilemedi")
        tmp.rename(dst)


def fetch(url, tmp, m):
    r = requests.get(url, stream=True, timeout=120)   # eski requests sürümleri "with" desteklemez
    try:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with open(tmp, "wb") as f, tqdm(total=total, unit="B", unit_scale=True, desc=m) as bar:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                done += len(chunk)
                bar.update(len(chunk))
        if total and done != total:                   # yarıda kesilen indirme
            raise requests.ConnectionError(f"eksik indirme: {done}/{total} bayt")
    finally:
        r.close()


if __name__ == "__main__":
    main()
