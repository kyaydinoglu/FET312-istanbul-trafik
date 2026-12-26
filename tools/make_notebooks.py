import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "KadirYigitAydinoglu_20040301009_Group2_FET312"

SETUP = """import os, sys, subprocess
from pathlib import Path
if 'google.colab' in sys.modules:
    from google.colab import drive
    drive.mount('/content/drive')
    root = Path('/content/drive/MyDrive/proje')
    if not root.exists():
        subprocess.run(['git', 'clone', '--depth', '1', 'https://github.com/kyaydinoglu/FET312-istanbul-trafik.git', str(root)], check=True)
else:
    root = Path.cwd()
    if root.name == 'notebooks':
        root = root.parent
if not (root / 'src/comparison.py').exists():
    raise FileNotFoundError('ZIP içindeki proje klasörünü MyDrive altına çıkarın.')
os.chdir(root)
sys.path.insert(0, str(root))
if 'google.colab' in sys.modules:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements.txt'], check=True)
run_dir = root / 'deney1'
os.environ['FET312_RUN'] = str(run_dir)
res = run_dir / 'results'
res.mkdir(parents=True, exist_ok=True)
def run(*args):
    subprocess.run(args, check=True)
""".splitlines(True)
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
           "İBB Saatlik Trafik Yoğunluk Veri Seti (İBB Açık Veri Lisansı). Temmuz 2021 – Ocak 2025 arasındaki 43 aylık veriden hazırlanan",
           "Anadolu (hedef) ve Avrupa (kaynak) yakası geohash-6 ızgaraları indirilir ve SHA-256 ile doğrulanır."),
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
        md("## Veri miktarı deneyi: geçerli eğitim pencerelerinin son %10 ve %25'i (A ve B, 3 tohum)"),
        code("!bash tools/run_fraction.sh > results/fraction.log 2>&1; tail -n 2 results/fraction.log"),
        md("## Öğrenme eğrileri ve doğrulama özeti"),
        code("!python -m src.plots curves A B1 Bpart B2",
             "!python -m src.plots curves_mean",
             "!python -m src.plots fraction",
             "!python -m src.evaluate --split val",
             "from IPython.display import Image, display",
             "display(Image('results/fig_curves_mean.png')); display(Image('results/fig_fraction.png'))",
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


def clean(cells):
    for i,c in enumerate(cells):
        c["id"] = f"cell-{i}"
        if c["cell_type"] == "markdown":
            continue
        lines = []
        for line in c["source"]:
            line = line.rstrip()
            if line.startswith("!"):
                args = line[1:].split("#")[0].split(">")[0].split()
                line = "run(" + ", ".join(map(repr, args)) + ")"
                line = line.replace("'python',", "sys.executable,")
            line = line.replace("'results/", "str(res) + '/")
            lines.append(line)
        c["source"] = "\n".join(lines).splitlines(True)
    return cells

NB[1][2:4] = [code("run(sys.executable, '-m', 'src.fetch_processed')")]
NB[4].insert(2,code("from src.comparison import comparison",
                   "display(comparison(root / 'results'))"))
NB[4].insert(3,md("Kayıtlı deneyde B3, tam veride A’dan 0,028 km/sa daha düşük test MAE’si verdi. Bu fark üç tohumdaki değişime yakın. B1 ve B2’nin geride kalması, iki yaka arasında ilk katmanları da uyarlamanın yararlı olabileceğini gösteriyor. Son %10 pencerede fark 0,25’e çıktı. Hücre seçimi ve A’nın ölçekleri tüm eğitim yılına dayanıyor. ★ sütun minimumudur. B2 ve B3 sürelerine B1 dahildir.",
                 "## Yeni deney (1–3 tamamlandıktan sonra)"))
NB[4][4]["source"] = ["if not (res / 'TEST_USED').exists():\n"] + ["    "+l for l in NB[4][4]["source"]]
NB[4][4]["source"][-1] = "    run(sys.executable, '-m', 'src.evaluate', '--split', 'test', '--final')\n"
NB[4][5] = code("import pandas as pd", "display(comparison(res))")
NB[4][-1] = md("A ve B3’ün en büyük hataları yüksek hızlarda kümeleniyor. Tek başına bu gözlem ölçüm hatasını kanıtlamaz.")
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
