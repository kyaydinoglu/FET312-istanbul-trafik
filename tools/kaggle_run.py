"""Kaggle'da arka plan çalıştırması: veri setinden projeyi kurar, kalan eğitimleri yapar.

Kaggle'da: /kaggle/input/<veri seti>/ içinde proje.zip (ya da açılmış hâli) bulunur.
Çıktılar (checkpoints/, results/) /kaggle/working/proje altında kalır ve çalıştırma
bittiğinde Kaggle çıktısı olarak indirilebilir. Veri (data/) sonunda silinir.
"""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

W = "/kaggle/working/proje"
os.makedirs(W, exist_ok=True)

# 1) Projeyi veri setinden kur (Kaggle zip'i açmış ya da açmamış olabilir)
zips = glob.glob("/kaggle/input/**/proje.zip", recursive=True)
if zips:
    zipfile.ZipFile(zips[0]).extractall(W)
else:
    root = os.path.dirname(os.path.dirname(glob.glob("/kaggle/input/**/src/train.py", recursive=True)[0]))
    shutil.copytree(root, W, dirs_exist_ok=True)
os.chdir(W)
print("kuruldu:", sorted(os.listdir(W)), flush=True)

subprocess.run([sys.executable, "-m", "pip", "-q", "install", "holidays"], check=False)
subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv"], check=False)

# 2) Kalan işler (tamamlananlar atlanır)
with open("results/kaggle.log", "w") as log:
    p = subprocess.Popen(["bash", "tools/run_resume.sh"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        log.write(line)
        log.flush()
        if "{'epoch'" not in line:          # Kaggle günlüğünü kısa tut
            print(line, end="", flush=True)
    p.wait()

# 3) Doğrulama özeti ve öğrenme eğrileri
for cmd in (["-m", "src.evaluate", "--split", "val"], ["-m", "src.plots", "curves", "A", "B1", "B2"],
            ["-m", "src.plots", "fraction"]):
    subprocess.run([sys.executable] + cmd, check=False)

shutil.rmtree("data", ignore_errors=True)       # çıktıya veri koyma
print("KAGGLE_BITTI", flush=True)
