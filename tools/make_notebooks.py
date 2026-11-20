"""notebooks/ altındaki 4 not defterini üretir (yönergedeki adlandırmayla)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "KadirYigitAydinoglu_20040301009_Group2_FET312"

SETUP = [
    "# Colab kurulumu: depoyu klonla, bağımlılıkları kur, veriyi Drive'da tut\n",
    "import os, sys\n",
    "IN_COLAB = 'google.colab' in sys.modules\n",
    "if IN_COLAB:\n",
    "    from google.colab import drive\n",
    "    drive.mount('/content/drive')\n",
    "    # Depo gizli: Colab > Gizli anahtarlar (🔑) bölümüne GITHUB_TOKEN ekleyin (repo okuma izni yeterli)\n",
    "    from google.colab import userdata\n",
    "    REPO = f\"https://{userdata.get('GITHUB_TOKEN')}@github.com/kyaydinoglu/FET312-istanbul-trafik.git\"\n",
    "    if not os.path.exists('/content/proje'):\n",
    "        !git clone -q $REPO /content/proje\n",
    "    %cd /content/proje\n",
    "    !pip -q install -r requirements.txt\n",
    "    # data/ klasörünü Drive'a bağla: CSV'ler ve ızgara dizileri oturumlar arasında kalır\n",
    "    os.makedirs('/content/drive/MyDrive/FET312_data', exist_ok=True)\n",
    "    if not os.path.exists('data'):\n",
    "        os.symlink('/content/drive/MyDrive/FET312_data', 'data')\n",
    "else:\n",
    "    %cd ..\n",
]


def md(*lines):
    return {"cell_type": "markdown", "metadata": {}, "source": [l + "\n" for l in lines]}


def code(*lines):
    src = []
    for l in lines:
        src.extend(l if isinstance(l, list) else [l + "\n"])
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src}


NB = {
    1: [
        md("# 1. Veri: indirme, ızgara, bölünmeler, keşif",
           "İBB Saatlik Trafik Yoğunluk Veri Seti (İBB Açık Veri Lisansı). Temmuz 2021 – Ocak 2025 arası 43 aylık CSV indirilir,",
           "Anadolu (hedef) ve Avrupa (kaynak) yakası geohash-6 ızgaralarına dönüştürülür."),
        code(SETUP),
        code("!python -m src.download            # ~5 GB, bir kez"),
        code("!python -m src.build_grid          # data/processed/{anadolu,avrupa}.npz"),
        code("!python -m src.data                # results/splits.json + sızıntı denetimleri (assert)"),
        md("## Veri keşfi: örnek haritalar, eksiklik, günlük/haftalık döngü"),
        code("import numpy as np, matplotlib.pyplot as plt",
             "from src.data import Grid",
             "from src.config import SPLITS",
             "g = Grid('anadolu')",
             "tr = g.period_mask(*SPLITS['train'])",
             "fig, ax = plt.subplots(1, 3, figsize=(14, 4))",
             "for a, hh in zip(ax, [3, 8, 18]):",
             "    k = np.where(tr & (g.times.hour == hh) & (g.times.dayofweek == 2))[0][10]",
             "    im = a.imshow(g.speed[k], origin='lower', vmin=0, vmax=90, cmap='RdYlGn')",
             "    a.set_title(str(g.times[k]))",
             "fig.colorbar(im, ax=ax, label='ortalama hız (km/sa)'); plt.show()"),
        code("obs = np.isfinite(g.speed[tr]).mean(0)",
             "plt.imshow(np.where(g.cells, obs, np.nan), origin='lower'); plt.colorbar(label='gözlem oranı'); plt.title('Eğitim döneminde gözlem oranı'); plt.show()",
             "import pandas as pd",
             "s = pd.Series(np.nanmean(g.speed[tr].reshape(tr.sum(), -1), 1), index=g.times[tr])",
             "s.groupby([s.index.dayofweek, s.index.hour]).mean().plot(figsize=(12, 3), title='Haftanın gün-saatine göre ortalama hız'); plt.show()",
             "plt.hist(g.speed[tr][np.isfinite(g.speed[tr])], bins=100); plt.title('Hedef dağılımı (eğitim)'); plt.xlabel('km/sa'); plt.show()"),
    ],
    2: [
        md("# 2. Temel modeller ve A modeli (sıfırdan ConvLSTM)",
           "Tüm seçimler yalnızca doğrulama kümesine göre yapılır. Test kümesine bu not defterinde dokunulmaz."),
        code(SETUP),
        code("!python -m src.evaluate --split val    # son değer, mevsimsel naive, ridge → results/val_summary.csv"),
        md("## Hiperparametre araması (tohum 0): öğrenme oranı × gizli kanal"),
        code("import itertools, json, subprocess",
             "for lr, hid in itertools.product([3e-4, 1e-3, 3e-3], [16, 32, 64]):",
             "    cfg = json.dumps({'lr': lr, 'hidden': hid})",
             "    subprocess.run(['python', '-m', 'src.train', '--stage', 'A', '--seeds', '0',",
             "                    '--tag', f'Asearch_lr{lr}_h{hid}', '--cfg', cfg], check=True)"),
        code("import pandas as pd",
             "v = pd.read_csv('results/val_runs.csv')",
             "v[v.tag.str.startswith('Asearch')].sort_values('val_mae')[['tag', 'val_mae', 'val_rmse', 'params', 'sec']]"),
        md("En iyi ayarı aşağıya yazın ve 3 tohumla yeniden eğitin."),
        code("import json; BEST = {'lr': 1e-3, 'hidden': 32}   # TODO: arama tablosundan",
             "!python -m src.train --stage A --seeds 0 1 2 --cfg '{json.dumps(BEST)}'"),
        md("## Ek karşılaştırma modelleri"),
        code("!python -m src.train --stage mlp  --seeds 0 1 2",
             "!python -m src.train --stage unet --seeds 0 1 2"),
    ],
    3: [
        md("# 3. B modeli: Avrupa yakasında ön eğitim → Anadolu yakasında B1 (başlık) ve B2 (ince ayar)"),
        code(SETUP),
        code("import json; BEST = {'lr': 1e-3, 'hidden': 32}   # TODO: 2. not defterindeki seçim (A ile aynı mimari)",
             "!python -m src.train --stage pretrain --seeds 0 1 2 --cfg '{json.dumps(BEST)}'"),
        code("!python -m src.train --stage B --seeds 0 1 2 --cfg '{json.dumps(BEST)}'"),
        md("## Veri miktarı deneyi: hedef eğitimin son %10 ve %25'i"),
        code("for f in [0.1, 0.25]:",
             "    tag = int(f * 100)",
             "    !python -m src.train --stage A --fraction {f} --tag A_f{tag} --seeds 0 1 2 --cfg '{json.dumps(BEST)}'",
             "    !python -m src.train --stage B --fraction {f} --tag B_f{tag}_ --seeds 0 1 2 --cfg '{json.dumps(BEST)}'"),
        md("## Öğrenme eğrileri ve doğrulama özeti"),
        code("!python -m src.plots curves A B1 B2",
             "!python -m src.plots fraction",
             "!python -m src.evaluate --split val",
             "from IPython.display import Image, display",
             "display(Image('results/fig_curves.png')); display(Image('results/fig_fraction.png'))",
             "import pandas as pd; pd.read_csv('results/val_summary.csv', index_col=0)[['mae', 'rmse', 'mape', 'f1', 'params', 'trainable']]"),
    ],
    4: [
        md("# 4. Son değerlendirme (test kümesi, bir kez) ve hata analizi",
           "`results/selected.json` yalnızca doğrulama sonuçlarına göre doldurulur. `--final` bir kez çalışır;",
           "ikinci çalıştırma `results/TEST_USED` yüzünden reddedilir."),
        code(SETUP),
        code("import json; json.dump({'models': ['A', 'B1', 'B2']}, open('results/selected.json', 'w'))",
             "!python -m src.evaluate --split test --final"),
        code("import pandas as pd; pd.read_csv('results/test_summary.csv', index_col=0)[['mae', 'rmse', 'mape', 'f1']]"),
        code("!python -m src.plots errors B2",
             "!python -m src.plots errors A",
             "from IPython.display import Image, display",
             "display(Image('results/fig_pred_true.png')); display(Image('results/fig_mae_by_hour_B2.png'))",
             "pd.read_csv('results/largest_errors_B2.csv').head(15)"),
        md("A ve B aynı örneklerde mi yanılıyor? En büyük hataların saat/gün dağılımı ve yoğun–seyrek hücre karşılaştırması burada yorumlanır."),
    ],
}


def main():
    out = ROOT / "notebooks"
    out.mkdir(exist_ok=True)
    for i, cells in NB.items():
        nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                           "accelerator": "GPU"}, "nbformat": 4, "nbformat_minor": 5}
        (out / f"{PREFIX}_{i}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print("yazıldı:", sorted(p.name for p in out.glob("*.ipynb")))


if __name__ == "__main__":
    main()
