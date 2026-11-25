"""Hocanın 2 sayfalık proje önerisi şablonunu doldurur.

Kullanım: python -I tools/make_proposal.py <sablon.docx> <cikti.docx> "<GG Ay YYYY>" "<e-posta>"
Mavi yer tutucular metinle, gri yönergeler silinir; metin siyah, italik değil.
"""
import copy
import sys

import docx
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

SRC, OUT, DATE, MAIL = sys.argv[1:5]
BLACK = RGBColor(0, 0, 0)
d = docx.Document(SRC)
els = [e for e in d.element.body.iterchildren() if e.tag in (qn("w:p"), qn("w:tbl"))]
P = lambda i: Paragraph(els[i], d)
T = lambda i: Table(els[i], d)


def put(p, text, keep_first=False):
    """Paragraf metnini değiştirir. keep_first: ilk koşuyu (örn. kalın etiket) korur."""
    runs = p.runs
    start = 1 if keep_first and len(runs) > 1 else 0
    if not runs:
        r = p.add_run(text)
    else:
        r = runs[start]
        r.text = text
        for extra in runs[start + 1:]:
            extra._r.getparent().remove(extra._r)
    r.font.color.rgb = BLACK
    r.font.italic = False
    return p


def cell(t, r, c, text):
    put(t.cell(r, c).paragraphs[0], text)


def drop(p):
    p._p.getparent().remove(p._p)


def after(p, text):
    new = copy.deepcopy(p._p)
    p._p.addnext(new)
    return put(Paragraph(new, d), text)


# ---------------------------------------------------------------- başlık ve kimlik
put(P(1), "Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında 1–3 saat sonraki trafik hızını "
          "sıfırdan eğitilen modelden daha iyi tahmin eder mi?")
t = T(2)
cell(t, 0, 1, "Group2")
cell(t, 0, 3, DATE)
cell(t, 1, 1, "Zaman serisi (ızgara üzerinde uzamsal-zamansal; her saat bir trafik haritası)")
cell(t, 1, 3, "Regresyon (1, 2 ve 3 saat sonrası)")
t = T(4)
cell(t, 1, 0, "Kadir Yiğit Aydınoğlu")
cell(t, 1, 1, "20040301009")
cell(t, 1, 2, MAIL)
cell(t, 1, 3, "Bireysel proje (öğretim üyesi onaylı): veri hattı, temel modeller, A ve B modelleri, "
              "değerlendirme, rapor ve video")
for row in list(t.rows)[2:]:
    row._tr.getparent().remove(row._tr)

# ---------------------------------------------------------------- 1. problem
put(P(8), "İstanbul’un Anadolu yakasındaki her ~1,2 × 0,6 km’lik geohash hücresinin sonraki 1, 2 ve 3. saatteki "
          "ortalama hızını, son 12 saatin hız ve araç sayısı haritalarından tahmin edeceğim; böyle bir tahmin rota "
          "planlaması ve trafik yönetimi için kullanılabilir.")
put(P(9), "Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki 1–3 saatin ortalama hız "
          "haritasını yalnızca Anadolu yakası verisiyle sıfırdan eğitilen aynı ConvLSTM’den daha düşük MAE ile "
          "tahmin eder mi; hedef eğitim verisi azaldığında (%10, %25) fark büyür mü?", keep_first=True)

# ---------------------------------------------------------------- 2. veri
t = T(11)
cell(t, 0, 1, "İBB Saatlik Trafik Yoğunluk Veri Seti [1], https://data.ibb.gov.tr/dataset/hourly-traffic-density-data-set")
cell(t, 1, 1, "İBB Açık Veri Lisansı (akademik kullanıma açık). İBB her geohash-6 hücresi ve saat için araç "
              "sayısını ve hızları aylık CSV olarak yayımlıyor; ölçümün kaynağı belirtilmiyor.")
cell(t, 2, 1, "Oca 2020 – Oca 2025, ≈105 milyon satır (≈7,5 GB). Örnek: son 12 saatin 6 kanallı 64 × 40 "
              "haritası (803 dolu hücre); hedefte ≈12.200, kaynakta ≈24.000 saatlik pencere.")
cell(t, 3, 1, "Sonraki 1, 2 ve 3. saatin ortalama hız haritası (km/sa); gözlenmeyen hücreler kayıptan maskelenir.")
cell(t, 4, 1, "Zamana göre: eğitim Tem 2023 – Haz 2024 / doğrulama Tem – Eyl 2024 / test Eki 2024 – Oca 2025 "
              "(en sonda bir kez); normalleştirme yalnızca eğitimden.")
cell(t, 5, 1, "Eksik hücre-saatler, gece seyrek ölçüm, aykırı hızlar; 2020 – Haz 2021 pandemi dönemi dışarıda. "
              "Kişisel veri yok.")

# ---------------------------------------------------------------- 3. modeller
t = T(13)
cell(t, 1, 1, "Son değer; mevsimsel naive (bir hafta önceki aynı saat); ridge regresyon; hücre bazında MLP; "
              "ek olarak küçük U-Net.")
cell(t, 2, 1, "Evrişimli giriş (6 → 16 kanal) + 2 katmanlı ConvLSTM [2] (gizli kanal doğrulamada {16, 32, 64} "
              "arasından seçilir) + evrişimli başlık; 3 ufku birlikte üretir. Rastgele ağırlıklar, yalnızca "
              "Anadolu yakası verisi, maskeli L1 kaybı.")
cell(t, 3, 1, "Aynı ConvLSTM, Avrupa yakasında (Tem 2021 – Haz 2024) kendi ön eğitimim; yeni başlık. B1: gövde "
              "donuk, yalnızca başlık; B2: tüm ağın ince ayarı (gövdeye 10 kat küçük öğrenme oranı).")
put(P(14), "Trafik haritaları için hazır önceden eğitilmiş model yok; ağırlıklar aynı veri setinin Avrupa "
           "yakasındaki ön eğitimden gelir [3]. Kaynak ve hedef hücreler kesişmez, kaynak dönem doğrulamadan önce "
           "biter (kodda assert ile sınanır).")

# ---------------------------------------------------------------- 4. değerlendirme
put(P(16), "MAE (km/sa; doğrudan yorumlanır, aykırı değerlere RMSE’den az duyarlı), ufuk başına. Ek: RMSE, "
           "MAPE (hız ≥ 5 km/sa) ve sıkışıklık F1.", keep_first=True)
put(P(17), "Temel modeller, A ve B aynı bölünmeyi, girdiyi ve kaybı kullanır. Hedef veride aynı bütçe: erken "
           "durdurmalı 20 epoch (B’de 5 B1 + 15 B2); ön eğitim süresi ayrıca raporlanır. Ayarlar yalnızca "
           "doğrulamaya göre seçilir; 3 tohum, ortalama ± SS; test kümesi en sonda bir kez.", keep_first=True)
put(P(18), "B2’nin ortalama MAE’si A’dan 3 tohumun SS’sinden büyük farkla düşükse aktarım öğrenmesi işe yaramış, "
           "fark SS içindeyse yaramamış sayılır. Karşılaştırma hedef eğitim verisinin %10 ve %25’iyle tekrarlanır; "
           "A ve B ayrıca en iyi temel modeli geçmelidir.", keep_first=True)

# ---------------------------------------------------------------- 5. iş planı
t = T(20)
cell(t, 1, 1, "Veri hattı (indirme, ızgara, bölünme, sızıntı denetimi); temel modeller; A için doğrulamada "
              "öğrenme oranı × gizli kanal araması (9 çalıştırma)")
cell(t, 2, 1, "Avrupa yakasında ön eğitim (B’nin kaynak modeli); seçilen A ayarının 3 tohumla eğitimi")
cell(t, 3, 1, "B1 ve B2, 3 tohum; veri miktarı deneyi (%10, %25); ek MLP ve U-Net; proje kliniği")
cell(t, 4, 1, "Test kümesinde tek değerlendirme, hata analizi, rapor, video; GitHub deposu ve ALMS’ye yükleme")

# ---------------------------------------------------------------- 6. riskler
put(P(23), "(i) Hesaplama: ön eğitim ve 3 tohum ücretsiz Colab kotasını aşabilir → kaldığı yerden devam eden "
           "betiklerle Colab ve Kaggle’a bölünür, gerekirse gizli kanal küçültülür. (ii) Aktarım işe yaramayabilir → "
           "dürüstçe raporlanır, az veride fark sınanır; yedek kaynak Anadolu yakasının 2021–2023 verisiyle ön eğitim. "
           "(iii) Veri kalitesi → gözlem maskesi, maskeli kayıp, pencere filtresi; hava ve kaza bilgisi yok.")

# ---------------------------------------------------------------- kaynakça
refs = [
    "[1] İstanbul Büyükşehir Belediyesi, “Saatlik Trafik Yoğunluk Veri Seti,” İBB Açık Veri Portalı, 2025. "
    "[Çevrimiçi]. Erişim: https://data.ibb.gov.tr/dataset/hourly-traffic-density-data-set",
    "[2] X. Shi, Z. Chen, H. Wang, D.-Y. Yeung, W.-K. Wong ve W.-C. Woo, “Convolutional LSTM network: A machine "
    "learning approach for precipitation nowcasting,” Proc. NeurIPS, 2015, ss. 802–810.",
    "[3] C. Eichenberger vd., “Traffic4cast at NeurIPS 2021 – Temporal and spatial few-shot transfer learning in "
    "gridded geo-spatial processes,” PMLR, c. 176, 2022.",
]
last = put(P(26), refs[0])
rp = [last]
for r in refs[1:]:
    last = after(last, r)
    rp.append(last)
for q in rp:                       # kaynakça küçük punto, sıkı aralık: 2 sayfa sınırı
    q.paragraph_format.space_after = Pt(2)
    q.paragraph_format.space_before = Pt(0)
    for r in q.runs:
        r.font.size = Pt(9)

for sec in d.sections:
    for hp in sec.header.paragraphs:
        if "<GrupAdı>" in hp.text and hp.runs:
            full = hp.text.replace("<GrupAdı>", "Group2")
            hp.runs[0].text = full
            for r in hp.runs[1:]:
                r.text = ""
# ---------------------------------------------------------------- yönergeleri sil (sondan başa)
for i in (25, 22, 7, 5):
    drop(P(i))

d.save(OUT)
print("yazıldı:", OUT)
