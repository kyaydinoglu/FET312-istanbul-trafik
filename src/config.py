"""Projenin tek ayar dosyası. Rapordaki her sayı buradan gelir."""
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROC = DATA / "processed"
RESULTS = ROOT / "results"
CKPT = ROOT / "checkpoints"

# İBB CKAN API'si; kaynak kimlikleri buradan okunur (bkz. src/download.py)
CKAN_PACKAGE = "https://data.ibb.gov.tr/api/3/action/package_show?id=hourly-traffic-density-data-set"

# Geohash-6 hücre boyu (15 bit enlem, 15 bit boylam)
DLAT = 180 / 2 ** 15   # ≈ 0.00549°
DLON = 360 / 2 ** 15   # ≈ 0.01099°

# Boğaz hattı (enlem, boylam): bir hücre bu hattın doğusundaysa Anadolu yakasıdır.
# 41.01'in güneyinde (Marmara) sınır 28.99 boylamı alınır.
BOSPHORUS = [(40.70, 28.99), (41.01, 28.99), (41.04, 29.01), (41.08, 29.05),
             (41.12, 29.07), (41.17, 29.06), (41.21, 29.11), (41.30, 29.13)]
BUFFER_CELLS = 1  # köprü/tünel ve kıyı hücrelerini iki kümeden de çıkaran tampon


@dataclass
class Region:
    name: str
    side: str                 # "asia" | "europe"
    lat: tuple                # (güney, kuzey)
    lon: tuple                # (batı, doğu)
    start: str                # dahil
    end: str                  # hariç


TARGET = Region("anadolu", "asia", (40.85, 41.20), (29.00, 29.44), "2023-07-01", "2025-02-01")
SOURCE = Region("avrupa", "europe", (40.95, 41.30), (28.58, 29.11), "2021-07-01", "2024-07-01")

# Hedef bölgenin zaman bölünmesi [başlangıç, bitiş)
SPLITS = {
    "train": ("2023-07-01", "2024-07-01"),
    "val":   ("2024-07-01", "2024-10-01"),
    "test":  ("2024-10-01", "2025-02-01"),
}
# Kaynak (ön eğitim) bölünmesi: erken durdurma için son 3 ay
SOURCE_SPLITS = {
    "train": ("2021-07-01", "2024-04-01"),
    "val":   ("2024-04-01", "2024-07-01"),
}

MIN_OBS_RATE = 0.5      # eğitim döneminde bu orandan az gözlenen hücre ızgaradan çıkar
MIN_HOUR_OBS = 0.10     # bir saat, hücrelerin en az %10 kadarı gözlendiyse dolu sayılır
MIN_INPUT_HOURS = 9     # pencerenin 12 girdi saatinden en az 9 tanesi dolu olmalı
IN_STEPS = 12           # girdi: son 12 saat
HORIZON = 3             # çıktı: sonraki 1, 2, 3. saat
SEASON = 168            # mevsimsel naive: 1 hafta
MAPE_MIN_SPEED = 5.0    # km/sa
CONGESTION_RATIO = 0.5  # hız < 0.5 × serbest akış (eğitimde 95. yüzdelik) → sıkışık


@dataclass
class TrainCfg:
    hidden: int = 32
    lr: float = 1e-3
    weight_decay: float = 1e-4
    dropout: float = 0.0
    batch_size: int = 16
    epochs: int = 30
    patience: int = 5
    # B modeli
    b1_epochs: int = 10
    b2_epochs: int = 20
    b2_lr_body: float = 1e-4
    b2_lr_head: float = 1e-3
    pretrain_epochs: int = 15
    train_fraction: float = 1.0   # veri miktarı deneyi: 0.1 / 0.25 / 1.0
    amp: bool = True
    num_workers: int = 2
    seeds: list = field(default_factory=lambda: [0, 1, 2])


# ---------------------------------------------------------------- duman testi
# FET312_SMOKE=1 iken küçük ızgara ve kısa dönemlerle tüm hat birkaç dakikada sınanır
# (sahte veri: python -m src.build_grid --synthetic). Gerçek sonuçlar bu ayarlarla üretilmez.
import os  # noqa: E402

if os.environ.get("FET312_SMOKE"):
    PROC, RESULTS, CKPT = DATA / "smoke", ROOT / "results_smoke", ROOT / "checkpoints_smoke"
    TARGET = Region("anadolu", "asia", (41.00, 41.10), (29.05, 29.25), "2024-01-01", "2024-03-01")
    SOURCE = Region("avrupa", "europe", (41.00, 41.10), (28.75, 28.95), "2023-10-01", "2024-01-01")
    SPLITS = {"train": ("2024-01-01", "2024-02-01"), "val": ("2024-02-01", "2024-02-15"),
              "test": ("2024-02-15", "2024-03-01")}
    SOURCE_SPLITS = {"train": ("2023-10-01", "2023-12-01"), "val": ("2023-12-01", "2024-01-01")}
