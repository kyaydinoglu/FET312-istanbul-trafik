"""Yayımlanan deney girdilerini doğrula, eksik dosyaları indir."""
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests

from .config import PROC

URL = "https://github.com/kyaydinoglu/FET312-istanbul-trafik/releases/download/colab-girdiler"
HASHES = {
    "anadolu.npz": "7db8c5c3062d026740208db2d5861b598db4225d5fec7e8a182be7f47d03149e",
    "avrupa.npz": "8fe3f14db45b62e7be0a421fa1590e61b02b050b32c7aafff0a62942e3c81b97",
}


def check(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path} yayımlanmış dosyayla eşleşmiyor. Yerel veriyi ayrı bir klasöre taşıyıp tekrar deneyin.")


def fetch(folder=PROC):
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in HASHES.items():
        target = folder / name
        if target.exists():
            check(target, expected)
            continue
        with requests.get(f"{URL}/{name}", stream=True, timeout=(15, 120)) as response:
            response.raise_for_status()
            with NamedTemporaryFile(dir=folder, delete=False) as tmp:
                path = Path(tmp.name)
                try:
                    for chunk in response.iter_content(1024 * 1024):
                        tmp.write(chunk)
                    tmp.close()
                    check(path, expected)
                    path.replace(target)
                finally:
                    path.unlink(missing_ok=True)
    print("İki veri dosyası da doğrulandı.")


if __name__ == "__main__":
    fetch()
