# İstanbul saatlik trafik hızı tahmini: sıfırdan ConvLSTM ve aktarım öğrenmesi

FET312 Derin Öğrenme final projesi · Group2 · Kadir Yiğit Aydınoğlu (20040301009), bireysel proje.

**Araştırma sorusu.** Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki
1–3 saatin ortalama hız haritasını, yalnızca Anadolu yakası verisiyle sıfırdan eğitilen aynı
ConvLSTM'den daha düşük MAE ile tahmin eder mi? Hedef eğitim verisi azaldığında (%10, %25) fark büyür mü?

| | |
|---|---|
| Veri | İBB Saatlik Trafik Yoğunluk Veri Seti [1], İBB Açık Veri Lisansı. Geohash-6 hücre, saatlik ortalama hız ve araç sayısı |
| Görev | Regresyon: son 12 saatin haritaları → sonraki 1, 2, 3. saatin ortalama hız haritası |
| Temel modeller | Son değer, mevsimsel naive (1 hafta önce), ridge regresyon, hücre bazında MLP, U-Net (ek) |
| A modeli | ConvLSTM, rastgele ağırlıklar, yalnızca Anadolu yakası (517.747 parametre, gizli boyut 64) |
| B modeli | Aynı ConvLSTM, Avrupa yakasında ön eğitim → B1 yalnızca yeni başlık, B2 kısmi ince ayar (cell2 + başlık), B3 tam ince ayar |
| Metrikler | MAE (ana), RMSE, MAPE (hız ≥ 5 km/sa), sıkışıklık F1 |
| Rapor / video | `docs/` · YouTube bağlantısı final teslimde eklenecek |

## Veri alt kümesi ve bölünme

Ham veri 7,5 GB olduğu için yalnızca Temmuz 2021 – Ocak 2025 arası ve iki yaka ızgarası kullanılır
(2020 – Haziran 2021 pandemi kısıtlamaları nedeniyle dışarıda). Tüm sınırlar `src/config.py` içindedir.

| Küme | Bölge | Dönem |
|---|---|---|
| Eğitim | Anadolu | 1 Tem 2023 – 30 Haz 2024 |
| Doğrulama | Anadolu | 1 Tem – 30 Eyl 2024 |
| Test (bir kez) | Anadolu | 1 Eki 2024 – 31 Oca 2025 |
| Ön eğitim (B) | Avrupa | 1 Tem 2021 – 31 Mar 2024 (erken durdurma: Nis–Haz 2024) |

Bölünme zamana göredir; 15 saatlik pencerenin (12 girdi + 3 hedef) tamamı tek bir kümede olmalıdır.
Normalleştirme yalnızca eğitim döneminden hesaplanır (B için kaynak eğitim dönemi). `python -m src.data`
`results/splits.json` dosyasını yazar ve iki sızıntı koşulunu `assert` ile sınar: kaynak ve hedef hücreler
kesişmez; kaynak dönem hedefin doğrulama/test döneminden önce biter.

## Kurulum

```bash
pip install -r requirements.txt
```

Colab'da (T4 GPU) her not defterinin ilk hücresi depoyu klonlar, bağımlılıkları kurar ve `data/`,
`results/`, `checkpoints/` klasörlerini Google Drive'daki `MyDrive/FET312/` altına bağlar; böylece
oturum kapansa da veri ve sonuçlar kalır. Depo gizliyse Colab'ın Gizli anahtarlar (🔑) bölümüne
`GITHUB_TOKEN` eklenir. Veri ve model ağırlıkları depoya konmaz (`.gitignore`).

## Yeniden üretme (sırasıyla)

| Not defteri | Ne yapar | Komutlar | Süre (T4) |
|---|---|---|---|
| `notebooks/…_FET312_1.ipynb` | İndirme, ızgara, bölünme, veri keşfi | `python -m src.download` · `python -m src.build_grid` · `python -m src.data` | ~15 dk (CPU) |
| `notebooks/…_FET312_2.ipynb` | Temel modeller, A için arama, A 3 tohum | `python -m src.evaluate --split val` · `bash tools/run_search_A.sh` · `bash tools/run_A_final.sh` | ~4 sa |
| `notebooks/…_FET312_3.ipynb` | Ön eğitim, B1/B2/B3, MLP, U-Net, veri miktarı deneyi, öğrenme eğrileri | `bash tools/run_B.sh` · `bash tools/run_Bpart.sh` · `bash tools/run_fraction.sh` · `python -m src.plots curves_mean` | ~7 sa |
| `notebooks/…_FET312_4.ipynb` | Test kümesi (bir kez), hata analizi (A ve en iyi B: B3) | `python -m src.evaluate --split test --final` · `python -m src.plots compare A B2 A B3` | ~10 dk |

Tohumlar 0, 1, 2. Her çalıştırma `results/history/<etiket>_s<tohum>.csv` (epoch başına kayıp/MAE),
`results/val_runs.csv` (parametre ve eğitilebilir parametre sayısı, süre, doğrulama metrikleri) ve
`results/cfg_<etiket>.json` yazar. Test kümesi `results/TEST_USED` dosyasıyla kilitlenir.

**B senaryoları ve kod etiketleri.** Üç senaryo aynı ön eğitimli başlangıçtan çıkar; B2 ve B3, B1'in
kaydedilmiş ağırlıklarından devam eder.

| Senaryo | Kod etiketi | Eğitilen katmanlar | Eğitilebilir / toplam | Öğrenme oranı |
|---|---|---|---|---|
| B1 öznitelik çıkarma | `B1` | yalnızca yeni başlık | 37.123 / 517.747 | 1e-3, 5 epoch |
| B2 kısmi ince ayar | `Bpart` | son ConvLSTM (`cell2`) + başlık; gömme ve `cell1` donuk | 332.291 / 517.747 | 1e-4 / 1e-3, 15 epoch |
| B3 tam ince ayar | `B2` (tarihsel ad) | tüm katmanlar | 517.747 / 517.747 | 1e-4 / 1e-3, 15 epoch |

Tam ince ayar ilk sürümde `B2` etiketiyle eğitildiği için dosya adları (`checkpoints/B2_s*.pt`,
`results/history/B2_s*.csv`) bu adı korur; raporda bu senaryo B3'tür. Kısmi ince ayar (`Bpart`),
değerlendirme ölçütleri yayımlandıktan sonra eklendi: diğer modellerin testi yapılmış olduğundan
yalnızca bu senaryo `python -m src.evaluate --split test --final --add Bpart` ile bir kez test edildi
(`results/TEST_USED_Bpart`). Hiçbir model yeniden test edilmedi.

**Duman testi (veri indirmeden, ~5 dk, CPU):**

```bash
export FET312_SMOKE=1
python -m src.build_grid --synthetic && python -m src.data
python -m src.train --stage A --seeds 0 --cfg '{"epochs":2,"num_workers":0,"hidden":8}'
```

## Depo yapısı

```
src/config.py       bölgeler, dönemler, eğitim ayarları (tek kaynak)
src/download.py     İBB CKAN API'sinden aylık CSV indirme
src/build_grid.py   CSV → geohash ızgarası (npz), Boğaz hattına göre yaka ayrımı
src/data.py         bölünmeler, normalleştirme, pencere veri kümesi, sızıntı denetimleri
src/models.py       ConvLSTM (A/B), U-Net, hücre bazında MLP
src/train.py        A, ön eğitim, B1→B3 (tam) ve B1→B2 (kısmi, Bpart), ek modeller; erken durdurma, AMP
src/evaluate.py     temel modeller, doğrulama özeti (ortalama ± SS), tek seferlik test
src/metrics.py      MAE, RMSE, MAPE, sıkışıklık F1
src/plots.py        öğrenme eğrileri, veri miktarı eğrisi, tahmin–gerçek, en büyük hatalar
notebooks/          KadirYigitAydinoglu_20040301009_Group2_FET312_{1..4}.ipynb
docs/               proje önerisi ve rapor (PDF)
tools/              öneri belgesi ve not defteri üreticileri
```

## Kaynak

[1] İstanbul Büyükşehir Belediyesi, “Saatlik Trafik Yoğunluk Veri Seti,” İBB Açık Veri Portalı, 2025.
[Çevrimiçi]. Erişim: https://data.ibb.gov.tr/dataset/hourly-traffic-density-data-set
