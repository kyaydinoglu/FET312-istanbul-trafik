# -*- coding: utf-8 -*-
"""Rapor şablonundaki [Ö] bölümlerini doldurup proje önerisi .docx üretir.

Kullanım:
  .venv/bin/python -I tools/make_outline.py <sablon_tr.docx> <cikti.docx> [teslim_tarihi]
"""
import copy
import sys

import docx
from docx.oxml.ns import qn
from docx.shared import RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

SRC, OUT = sys.argv[1], sys.argv[2]
DATE = sys.argv[3] if len(sys.argv) > 3 else "27 Kasım 2026"
BLACK = RGBColor(0, 0, 0)
GRAY = "7A7D94"

d = docx.Document(SRC)
body = d.element.body
els = [e for e in body.iterchildren() if e.tag in (qn("w:p"), qn("w:tbl"))]
P = lambda i: Paragraph(els[i], d)
T = lambda i: Table(els[i], d)


def set_par(p, text, color=BLACK):
    """İlk koşunun biçimini koruyarak paragraf metnini değiştirir."""
    runs = p.runs
    if not runs:
        r = p.add_run(text)
    else:
        r = runs[0]
        r.text = text
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)
    if color is not None:
        r.font.color.rgb = color
        r.font.italic = False
    return p


def add_after(p, text, color=BLACK):
    new = copy.deepcopy(p._p)
    p._p.addnext(new)
    return set_par(Paragraph(new, d), text, color)


def fill(p, texts):
    """Paragrafı ilk metinle doldurur, kalanları ardına yeni paragraf olarak ekler."""
    set_par(p, texts[0])
    last = p
    for t in texts[1:]:
        last = add_after(last, t)
    return last


def cell(t, r, c, text):
    set_par(t.cell(r, c).paragraphs[0], text)


def is_gray(i):
    p = P(i)
    return bool(p.runs) and p.runs[0].font.color.type and str(p.runs[0].font.color.rgb) == GRAY


# ---------------------------------------------------------------- Kapak
set_par(P(0), "FET312 DERİN ÖĞRENME · FİNAL PROJESİ ÖNERİSİ", None)
set_par(P(1), "Avrupa yakasında öğrenilen trafik dinamikleri, Anadolu yakasında "
              "sonraki 1–3 saatin hız tahminine aktarılabilir mi?")
set_par(P(2), "ConvLSTM ile İstanbul saatlik trafik hızı haritası tahmini: "
              "sıfırdan model ve aktarım öğrenmesi")
cov = T(3)
for r, v in enumerate([
    "Group2",
    "Zaman serisi (ızgara üzerinde uzamsal-zamansal seri; her saat bir “trafik görüntüsü”)",
    "Regresyon (çok adımlı tahminleme: 1, 2 ve 3 saat sonrası)",
    "İBB Saatlik Trafik Yoğunluk Veri Seti, İBB Açık Veri Portalı, İBB Açık Veri Lisansı",
    "ConvLSTM kodlayıcı + evrişimli çıktı başlığı; rastgele ağırlıklarla yalnızca "
    "Anadolu yakası verisiyle eğitilir",
    "Aynı ConvLSTM, Avrupa yakası verisiyle önceden eğitilir; Anadolu yakasında önce "
    "yalnızca yeni başlık, sonra ince ayar",
    "https://github.com/kyaydinoglu/FET312-istanbul-trafik (gizli; öğretim üyesi ortak çalışan olarak eklenecek)",
    "Final teslimde eklenecek",
    DATE,
]):
    cell(cov, r, 1, v)

team = T(5)
cell(team, 1, 0, "Kadir Yiğit Aydınoğlu")
cell(team, 1, 1, "20040301009")
cell(team, 1, 2, "Bireysel proje (öğretim üyesi onaylı): tüm çalışma")
for row in list(team.rows)[2:]:
    row._tr.getparent().remove(row._tr)

# ---------------------------------------------------------------- 1. Problem
fill(P(24), [
    "Anadolu yakasındaki her ~1,2 × 0,6 km’lik geohash bölgesinin sonraki 1, 2 ve 3. saatteki "
    "ortalama hızını tahmin edeceğim; sonuç rota planlaması ve trafik yönetimi için kullanılabilir. "
    "Zorluklar: sıkışıklık zirvelerde hızla değişir ve komşu bölgelere yayılır, araç geçmeyen "
    "hücre-saatler eksiktir, kaza ve hava gibi dış etkenler veride yoktur, güçlü günlük ve "
    "haftalık mevsimsellik basit temel modelleri güçlü kılar.",
])
fill(P(27), [
    "Veri türü: zaman serisi (ızgara üzerinde uzamsal-zamansal; her saat H × W boyutlu, çok "
    "kanallı bir harita). Görev türü: regresyon, yani son 12 saatin haritalarından sonraki "
    "3 saatin ortalama hız haritasını tahmin etmek. Araştırma sorusu: “Avrupa yakasında "
    "önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki 1–3 saatin ortalama hız "
    "haritasını yalnızca Anadolu yakası verisiyle sıfırdan eğitilen aynı ConvLSTM’den daha "
    "düşük MAE ile tahmin eder mi; hedef eğitim verisi azaldığında (%10, %25) fark büyür mü?”",
])
fill(P(30), [
    "Ana metrik: gözlenen hücre-saatlerde MAE (km/sa), ufuk başına ve ortalama. Ek metrikler: "
    "RMSE (büyük hatalar), MAPE (yalnızca gerçek hız ≥ 5 km/sa) ve sıkışıklık F1 (hız, hücrenin "
    "eğitim dönemindeki serbest akış hızının %50’sinin altındaysa “sıkışık”). Başarı ölçütü: "
    "B’nin ortalama MAE’si A’dan 3 tohumun SS’sinden büyük farkla düşükse aktarım işe yaramış "
    "sayılacak; A ve B ayrıca en iyi temel modeli geçmelidir.",
])

# ---------------------------------------------------------------- 2. Plan
plan = T(33)
rows = [
    ("10", "Proje önerisi teslimi (27 Kasım); veri indirme, alt küme ve ızgara dönüşümü; bölünmelerin kaydı; veri keşfi"),
    ("11", "Temel modeller (son değer, mevsimsel naive, doğrusal regresyon, MLP); A modelinin ilk sürümü"),
    ("12", "A modelinin doğrulama verisiyle ayarlanması; ek U-Net karşılaştırması"),
    ("13", "Proje kliniği; Avrupa yakasında ön eğitim (B’nin kaynak modeli)"),
    ("14", "B1 (yalnızca başlık) ve B2 (ince ayar); 3 tohum; veri miktarı deneyi"),
    ("Final", "Test kümesinde tek değerlendirme, hata analizi, rapor, video, GitHub deposu"),
]
for r, (w, txt) in enumerate(rows, start=1):
    cell(plan, r, 0, w)
    cell(plan, r, 1, txt)
    cell(plan, r, 2, "K. Y. Aydınoğlu")
fill(P(36), [
    "Proje bireyseldir (öğretim üyesi onaylı); tüm kod, not defterleri, rapor ve video bana aittir.",
])

# ---------------------------------------------------------------- 3. İlgili çalışmalar
fill(P(39), [
    "ConvLSTM [1], ızgara üzerindeki uzamsal-zamansal tahmin için önerildi ve A/B modellerimin "
    "temelidir. DCRNN [2] trafik hızını yol grafı üzerinde tahmin eder; İBB verisi geohash "
    "hücreleri olarak geldiği için ızgarayı seçtim. Traffic4cast 2019 [3] şehir trafiğini video "
    "tahmini olarak ele alıp U-Net [4] tabanlı modellerin gücünü gösterdi; Traffic4cast 2021 [5] "
    "şehirler ve dönemler arası az örnekli aktarımı inceledi. Benim katkım, bunun İBB verisinde "
    "yakadan yakaya küçük ölçekli, 3 tohumlu ve veri miktarı eğrili bir A/B karşılaştırmasıdır.",
])

# ---------------------------------------------------------------- 4. Veri seti
fill(P(43), [
    "Veriyi İBB, Açık Veri Portalı’nda “İBB Açık Veri Lisansı” ile yayımlıyor [6]. Şehir 6 "
    "karakterli geohash hücrelerine bölünmüş; her hücre-saat için tekil araç sayısı ve en "
    "düşük/en yüksek/ortalama hız (km/sa) var. Ocak 2020 – Ocak 2025, 61 aylık CSV, ≈105 milyon "
    "satır, ≈7,5 GB. Etiketleme yok; hedef gelecekteki ölçülen hızdır. Portal ölçümün hangi "
    "araç verisinden üretildiğini belirtmiyor; bu bir sınırlılık olarak raporlanacak.",
])
summ = T(45)
for r, v in enumerate([
    "Hedef (Anadolu yakası) ≈ 13.900 saatlik pencere; kaynak (Avrupa yakası) ≈ 26.300 pencere",
    "Girdi: 12 saat × 6 kanal × H × W ızgara (Anadolu yakası için H × W ≈ 64 × 40 hücre)",
    "Sonraki 1, 2, 3. saatin ortalama hız haritası (3 × H × W, km/sa); gözlenmeyen hücreler kayıptan maskelenir",
    "Kanallar: ortalama hız, log(1 + araç sayısı), gözlem maskesi, saatin sin/cos kodu, "
    "hafta sonu/tatil bayrağı; 1 saat adımlı kayan pencereler",
    "Yalnızca iki yaka ızgarası ve Temmuz 2021 – Ocak 2025; pandemi kısıtlamalarının "
    "sürdüğü 2020 – Haziran 2021 dağılım kayması nedeniyle dışarıda. Amaç: 30 dk’lık Colab bütçesi",
], start=1):
    cell(summ, r, 1, v)
fill(P(48), [
    "Hazır ağırlık yok (ImageNet trafik haritalarına uzak); ön eğitimi aynı ConvLSTM ile, aynı "
    "veri setinin Avrupa yakası hücrelerinde (Temmuz 2021 – Haziran 2024) kendim yapacağım. İki "
    "yaka aynı günlük düzeni ve ölçüm sürecini paylaşır; evrişimli katmanlar konumdan bağımsız "
    "olduğundan farklı boyutlu ızgaraya doğrudan uygulanır. Sızıntı yok: kaynak hücreler hedefle "
    "kesişmez (köprü/tünel hücreleri çıkarılır) ve kaynak dönem hedefin doğrulama/test "
    "döneminden önce biter; kodda assert ile sınanacak.",
])
spl = T(50)
for r, (n, how) in enumerate([
    ("≈ 8.780", "1 Tem 2023 – 30 Haz 2024 (Anadolu yakası)"),
    ("≈ 2.200", "1 Tem – 30 Eyl 2024"),
    ("≈ 2.950", "1 Eki 2024 – 31 Oca 2025; en sonda bir kez kullanılacak"),
], start=1):
    cell(spl, r, 1, n)
    cell(spl, r, 2, how)
set_par(P(51), "Bölünme zamana göre; sınırı aşan pencereler atılır. Sınırlar splits.json "
               "dosyasına yazılır; temel modeller, A ve B aynı dosyayı kullanır.")
fill(P(54), [
    "Kişisel veri yok; yalnızca hücre düzeyinde toplu sayı ve hız. Araç kaynağı bilinmediği "
    "için örneklem yanlı olabilir; gece ve çevre ilçelerde az araç gürültülü ortalama verir. "
    "Hata analizinde yoğun ve seyrek hücreler ayrı raporlanacak.",
])

# ---------------------------------------------------------------- 7. Modeller
fill(P(78), [
    "(i) Son değer; (ii) mevsimsel naive: bir hafta önceki aynı saat; (iii) ridge regresyon: "
    "hücrenin son 12 saati + saat/gün kodları → 3 ufuk; (iv) hücre bazında küçük MLP. Ek "
    "karşılaştırma: 12 kareyi kanal olarak yığan küçük U-Net [4].",
])
set_par(P(80), "Her adımdaki harita küçük bir evrişimle gömülür, iki katmanlı ConvLSTM [1] "
               "12 saati işler ve son gizli durumdan evrişimli bir başlık 3 ufku birden "
               "üretir. Kayıp, gözlem maskesiyle ağırlıklandırılmış L1 (MAE) olacak.")
a = T(81)
a.rows[3]._tr.addnext(copy.deepcopy(a.rows[3]._tr))   # 5 katman satırı için bir satır ekle
for r, row in enumerate([
    ("Girdi", "12 × 6 × 64 × 40 (adım × kanal × H × W)", "—"),
    ("Conv2d(6, 16, 3, padding=1) + ReLU (her adımda)", "12 × 16 × 64 × 40", "880"),
    ("ConvLSTM(16, 32, 3)", "12 × 32 × 64 × 40", "55.424"),
    ("ConvLSTM(32, 32, 3); son gizli durum", "32 × 64 × 40", "73.856"),
    ("Başlık: Conv2d(32, 32, 3) + ReLU → Conv2d(32, 3, 1)", "3 × 64 × 40", "9.347"),
    ("Toplam", "", "139.507"),
], start=1):
    for c, v in enumerate(row):
        if v or c != 1:
            cell(a, r, c, v)
set_par(P(84), "A ile aynı mimari, Avrupa yakasında (4.3) önceden eğitilir; aktarımda "
               "başlık yeniden başlatılır. Parametre sayıları PyTorch ile doğrulandı.")
b = T(85)
for r, row in enumerate([
    ("Yalnızca başlık; gömme ve iki ConvLSTM donmuş", "9.347 / 139.507", "1e-3"),
    ("Tüm katmanlar çözülür (B1’den devam)", "139.507 / 139.507", "gövde 1e-4, başlık 1e-3"),
], start=1):
    for c, v in enumerate(row, start=1):
        cell(b, r, c, v)

# ---------------------------------------------------------------- 8. Eğitim
tr = T(89)
for r, (va, vb) in enumerate([
    ("Maskeli L1 (MAE)", "aynı"),
    ("Adam, 1e-3 (adaylar: 3e-4, 1e-3, 3e-3)", "Adam; B1 1e-3, B2 gövde 1e-4 / başlık 1e-3"),
    ("ReduceLROnPlateau (× 0,5, sabır 2)", "aynı"),
    ("16", "16"),
    ("30; doğrulama MAE’sinde sabır 5", "B1 10 + B2 20 = 30 (A ile aynı); ön eğitim ayrıca 15"),
    ("Ağırlık azaltma 1e-4; dropout adayları 0 / 0,1", "aynı"),
    ("0, 1, 2", "0, 1, 2 (her tohum kendi ön eğitimli modelinden başlar)"),
    ("Colab T4 GPU, hedef ≤ 25 dk", "ön eğitim ≤ 30 dk, ince ayar ≤ 20 dk"),
], start=1):
    cell(tr, r, 1, va)
    cell(tr, r, 2, vb)
fill(P(93), [
    "A: öğrenme oranı {3e-4, 1e-3, 3e-3} × gizli kanal {16, 32, 64}, tohum 0 ile ≤ 9 çalıştırma; "
    "B: öğrenme oranı ve B1/B2 epoch bölüşümü {5/25, 10/20}. Seçim yalnızca doğrulama MAE’sine "
    "göre; seçilen ayar 3 tohumla. A ve B aynı bölünme, girdi, kayıp ve 30 epoch bütçeyle; ön "
    "eğitim süresi ayrıca raporlanacak. Veri miktarı deneyi: A ve B2, hedef eğitimin son %10, "
    "%25, %100’üyle. Test en sonda bir kez.",
])

# ---------------------------------------------------------------- 11. Sınırlılıklar
fill(P(120), [
    "Veri boyutu: CSV’ler parça parça okunup yalnızca ızgara hücreleri NumPy’ye yazılacak. "
    "Eksik hücreler: maske kanalı ve maskeli kayıp; eğitimde gözlem oranı < %50 olan hücreler "
    "çıkarılacak. Hesaplama: gerekirse ızgara 32 × 32’ye, gizli kanal 16’ya inecek, AMP açılacak. "
    "Aktarım işe yaramazsa bu dürüstçe raporlanacak; yedek kaynak, Anadolu yakasının 2021–2023 "
    "verisiyle zamansal ön eğitim. Tatil, hava ve kaza bilgisi yok; veri Ocak 2025’te bitiyor.",
])

# ---------------------------------------------------------------- Kaynakça
refs = [
    "[1] X. Shi, Z. Chen, H. Wang, D.-Y. Yeung, W.-K. Wong ve W.-C. Woo, “Convolutional LSTM "
    "network: A machine learning approach for precipitation nowcasting,” Proc. NeurIPS, 2015, "
    "ss. 802–810.",
    "[2] Y. Li, R. Yu, C. Shahabi ve Y. Liu, “Diffusion convolutional recurrent neural network: "
    "Data-driven traffic forecasting,” Proc. ICLR, 2018.",
    "[3] D. P. Kreil vd., “The surprising efficiency of framing geo-spatial time series "
    "forecasting as a video prediction task – Insights from the IARAI Traffic4cast Competition "
    "at NeurIPS 2019,” PMLR, c. 123, 2020.",
    "[4] O. Ronneberger, P. Fischer ve T. Brox, “U-Net: Convolutional networks for biomedical "
    "image segmentation,” Proc. MICCAI, 2015, ss. 234–241.",
    "[5] C. Eichenberger vd., “Traffic4cast at NeurIPS 2021 – Temporal and spatial few-shot "
    "transfer learning in gridded geo-spatial processes,” PMLR, c. 176, 2022.",
    "[6] İstanbul Büyükşehir Belediyesi, “Saatlik Trafik Yoğunluk Veri Seti,” İBB Açık Veri "
    "Portalı, 2025. [Çevrimiçi]. Erişim: https://data.ibb.gov.tr/dataset/"
    "hourly-traffic-density-data-set",
]
set_par(P(129), refs[0])
last = P(129)
for t in refs[1:]:
    last = add_after(last, t)

# ---------------------------------------------------------------- Silinecekler
drop = set(range(6, 21))                      # kullanım sayfası + özet
drop |= {23, 26, 29, 35, 38, 42, 47, 53, 77, 92, 119, 128, 130}
drop |= set(range(55, 75))                    # 5–6 (öneride yok)
drop |= set(range(94, 118))                   # 9–10
drop |= set(range(121, 127))                  # 12–13
drop |= set(range(131, len(els)))             # ekler, kontrol listesi
for i in sorted(drop, reverse=True):
    e = els[i]
    if e.getparent() is not None:
        e.getparent().remove(e)

# Başlıklardaki “[Ö]” işaretlerini temizle
for p in d.paragraphs:
    if "[Ö]" in p.text and p.style.name.startswith("Heading"):
        set_par(p, p.text.replace("[Ö]", "").rstrip(), None)

for sec in d.sections:
    for p in sec.header.paragraphs:
        if "DLXXX" in p.text:
            set_par(p, "FET312 Derin Öğrenme · Proje Önerisi · Group2", None)
d.save(OUT)
print("yazıldı:", OUT)
