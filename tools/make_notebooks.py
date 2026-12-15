import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "KadirYigitAydinoglu_20040301009_Group2_FET312"

SETUP = [
    "# Colab kurulumu: depoyu klonla, bağımlılıkları kur; veri, sonuçlar ve ağırlıklar Drive'da kalır\n",
    "import os, sys\n",
    "IN_COLAB = 'google.colab' in sys.modules\n",
    "if IN_COLAB:\n",
    "    from google.colab import drive, userdata\n",
    "    drive.mount('/content/drive')\n",
    "    DRV = '/content/drive/MyDrive/FET312'\n",
    "    for d in ['data', 'results', 'checkpoints']:\n",
    "        os.makedirs(f'{DRV}/{d}', exist_ok=True)\n",
    "    if not os.path.exists('/content/proje'):\n",
    "        # Depo gizliyse: Colab > Gizli anahtarlar (🔑) bölümüne GITHUB_TOKEN ekleyin (okuma izni yeterli)\n",
    "        try:\n",
    "            tok = 'x-access-token:' + userdata.get('GITHUB_TOKEN') + '@'\n",
    "        except Exception:\n",
    "            tok = ''\n",
    "        url = f'https://{tok}github.com/kyaydinoglu/FET312-istanbul-trafik.git'\n",
    "        !git clone -q {url} /content/proje\n",
    "    %cd /content/proje\n",
    "    !pip -q install -r requirements.txt\n",
    "    for d in ['data', 'results', 'checkpoints']:\n",
    "        if os.path.isdir(d) and not os.path.islink(d):   # depodaki küçük dosyaları Drive'a taşı\n",
    "            !cp -rn {d}/. {DRV}/{d}/ && rm -rf {d}\n",
    "        if not os.path.exists(d):\n",
    "            os.symlink(f'{DRV}/{d}', d)\n",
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
           "Tüm seçimler yalnızca doğrulama kümesine göre yapılır. Test kümesine bu not defterinde dokunulmaz.",
           "Uzun eğitimler `tools/` altındaki betiklerle çalışır (T4'te ~70–95 sn/epoch)."),
        code(SETUP),
        code("!python -m src.evaluate --split val    # son değer, mevsimsel naive, ridge → results/val_summary.csv"),
        md("## Hiperparametre araması (tohum 0, ≤ 12 epoch, sabır 3): öğrenme oranı {3e-4, 1e-3, 3e-3} × gizli kanal {16, 32, 64}"),
        code("!bash tools/run_search_A.sh > results/search_A.log 2>&1; tail -n 2 results/search_A.log"),
        code("import pandas as pd",
             "v = pd.read_csv('results/val_runs.csv')",
             "v[v.tag.str.startswith('Asearch')].sort_values('val_mae')[['tag', 'val_mae', 'val_rmse', 'val_f1', 'params', 'sec']]"),
        md("Doğrulamada en iyi ayar: öğrenme oranı 1e-3, gizli kanal 64. Bu ayarla A modeli 3 tohumla (≤ 20 epoch, sabır 5) eğitilir."),
        code("!bash tools/run_A_final.sh > results/A_final.log 2>&1; tail -n 2 results/A_final.log"),
    ],
    3: [
        md("# 3. B modeli: Avrupa yakasında ön eğitim → Anadolu yakasında B1, B2, B3",
           "Aynı ön eğitimli başlangıç noktasından üç senaryo; hedefte her biri en çok 20 epoch (A ile aynı bütçe):",
           "",
           "| Senaryo | Kod etiketi | Eğitilen | Öğrenme oranı |",
           "|---|---|---|---|",
           "| B1 öznitelik çıkarma | `B1` | yalnızca yeni başlık (37.123 / 517.747) | 1e-3, 5 epoch |",
           "| B2 kısmi ince ayar | `Bpart` | B1'den; cell2 + başlık (332.291 / 517.747) | 1e-4 / 1e-3, 15 epoch |",
           "| B3 tam ince ayar | `B2` (tarihsel ad) | B1'den; tüm katmanlar | 1e-4 / 1e-3, 15 epoch |",
           "",
           "Ön eğitim 5 epoch. Ardından ek modeller (MLP, U-Net)."),
        code(SETUP),
        code("!bash tools/run_B.sh > results/B.log 2>&1; tail -n 2 results/B.log"),
        md("## B2: kısmi ince ayar (B1'in kaydedilmiş ağırlıklarından; gömme ve cell1 donuk)"),
        code("!bash tools/run_Bpart.sh > results/Bpart.log 2>&1; tail -n 2 results/Bpart.log"),
        md("## Veri miktarı deneyi: hedef eğitim döneminin son %10 ve %25'i (A ve B, 3 tohum)"),
        code("!bash tools/run_fraction.sh > results/fraction.log 2>&1; tail -n 2 results/fraction.log"),
        md("## Öğrenme eğrileri ve doğrulama özeti"),
        code("!python -m src.plots curves A B1 Bpart B2",
             "!python -m src.plots curves_mean",
             "!python -m src.plots fraction",
             "!python -m src.evaluate --split val",
             "from IPython.display import Image, display",
             "display(Image('results/fig_curves.png')); display(Image('results/fig_fraction.png'))",
             "import pandas as pd; pd.read_csv('results/val_summary.csv', index_col=0)[['mae', 'rmse', 'mape', 'f1', 'params', 'trainable']]"),
    ],
    4: [
        md("# 4. Son değerlendirme (test kümesi, bir kez) ve hata analizi",
           "`results/selected.json` yalnızca doğrulama sonuçlarına göre doldurulur. `--final` bir kez çalışır;",
           "ikinci çalıştırma `results/TEST_USED` yüzünden reddedilir.",
           "",
           "Not: bu projede B2 (kısmi ince ayar, `Bpart`) değerlendirme ölçütleri yayımlandıktan sonra eklendi. Diğer",
           "modellerin testi zaten yapılmış olduğundan yalnızca bu yeni senaryo `--add Bpart` ile bir kez test edildi;",
           "hiçbir model yeniden test edilmedi ve seçimler yalnızca doğrulamaya göre yapıldı. Baştan çalıştırmada",
           "aşağıdaki tek `--final` çağrısı hepsini birlikte değerlendirir."),
        code(SETUP),
        code("import json; json.dump({'models': ['A', 'B1', 'Bpart', 'B2', 'mlp', 'unet', 'A_f10', 'B_f10_2', 'A_f25', 'B_f25_2']}, open('results/selected.json', 'w'))",
             "!python -m src.evaluate --split test --final"),
        code("import pandas as pd; pd.read_csv('results/test_summary.csv', index_col=0)[['mae', 'rmse', 'mape', 'f1']]"),
        code("!python -m src.plots errors B2",
             "!python -m src.plots errors A",
             "from IPython.display import Image, display",
             "!python -m src.plots compare A B2 A B3",
             "display(Image('results/fig_pred_true_AB.png')); display(Image('results/fig_mae_by_hour_AB.png'))",
             "pd.read_csv('results/largest_errors_B2.csv').head(15)"),
        md("A ve B aynı örneklerde mi yanılıyor? En büyük hataların saat/gün dağılımı ve yoğun–seyrek hücre karşılaştırması burada yorumlanır."),
    ],
}


def strip_comment(line):
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
        elif ch == "#":
            return line[:i].rstrip()
    return line


def clean(cells):
    out = []
    for c in cells:
        if c["cell_type"] != "code":
            continue
        src = "".join(c["source"]).split("\n")
        keep = [strip_comment(l) if l.strip() else l for l in src]
        keep = [l for l, o in zip(keep, src) if l.strip() or not o.strip()]
        text = "\n".join(keep).strip("\n")
        c["source"] = [l + "\n" for l in text.split("\n")]
        c["source"][-1] = c["source"][-1].rstrip("\n")
        out.append(c)
    return out


def main():
    out = ROOT / "notebooks"
    out.mkdir(exist_ok=True)
    for i, cells in NB.items():
        nb = {"cells": clean(cells), "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                           "accelerator": "GPU"}, "nbformat": 4, "nbformat_minor": 5}
        (out / f"{PREFIX}_{i}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print("yazıldı:", sorted(p.name for p in out.glob("*.ipynb")))


if __name__ == "__main__":
    main()
