# -*- coding: utf-8 -*-
"""Final raporunu (docx) şablondan üretir; sayıları ve şekilleri results/ klasöründen okur.

Kullanım:
  .venv/bin/python -I tools/make_report.py <sablon_tr.docx> <cikti.docx> <results_klasoru> [teslim_tarihi]

Sonuç dosyası henüz yoksa ilgili yere sarı vurgulu "⟨SONUÇ BEKLENİYOR⟩" yazılır; eğitimler
bitince betik yeniden çalıştırılır. Yorum gerektiren birkaç paragraf ⟨YORUM⟩ ile işaretlidir.
"""
import copy
import json
import sys
from pathlib import Path

import docx
import pandas as pd
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

SRC, OUT, R = sys.argv[1], sys.argv[2], Path(sys.argv[3])
DATE = sys.argv[4] if len(sys.argv) > 4 else "⟨GG Ay 2026⟩"
ROOT = Path(__file__).resolve().parents[1]
BLACK = RGBColor(0, 0, 0)
PENDING = "⟨SONUÇ BEKLENİYOR⟩"

d = docx.Document(SRC)
els = [e for e in d.element.body.iterchildren() if e.tag in (qn("w:p"), qn("w:tbl"))]
P = lambda i: Paragraph(els[i], d)
T = lambda i: Table(els[i], d)


# ---------------------------------------------------------------- yardımcılar
def set_par(p, text, color=BLACK):
    runs = p.runs
    r = p.add_run(text) if not runs else runs[0]
    if runs:
        r.text = text
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)
    if color is not None:
        r.font.color.rgb = color
        r.font.italic = False
    if "⟨" in text:
        r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return p


def add_after(p, text, color=BLACK):
    new = copy.deepcopy(p._p)
    p._p.addnext(new)
    return set_par(Paragraph(new, d), text, color)


def fill(p, texts):
    set_par(p, texts[0])
    last = p
    for t in texts[1:]:
        last = add_after(last, t)
    return last


def cell(t, r, c, text):
    set_par(t.cell(r, c).paragraphs[0], str(text))


def add_rows(t, n, like=1):
    for _ in range(n):
        t.rows[like]._tr.addnext(copy.deepcopy(t.rows[like]._tr))


def add_cols(t, n, widths):
    """Tabloya sağdan n sütun ekler (son hücre kopyalanır) ve sütun genişliklerini (twip) ayarlar."""
    for row in t.rows:
        last = row._tr.findall(qn("w:tc"))[-1]
        for _ in range(n):
            last.addnext(copy.deepcopy(last))
    grid = t._tbl.tblGrid
    for _ in range(n):
        grid.append(copy.deepcopy(grid.findall(qn("w:gridCol"))[-1]))
    for g, w in zip(grid.findall(qn("w:gridCol")), widths):
        g.set(qn("w:w"), str(w))
    for row in t.rows:
        for tc, w in zip(row._tr.findall(qn("w:tc")), widths):
            tcw = tc.get_or_add_tcPr().find(qn("w:tcW"))
            if tcw is not None:
                tcw.set(qn("w:w"), str(w))
                tcw.set(qn("w:type"), "dxa")


def small(t, pt=8.5):
    for row in t.rows:
        for c in row.cells:
            for par in c.paragraphs:
                for r in par.runs:
                    r.font.size = Pt(pt)


def picture_in(t, path, width=6.3):
    """Şablondaki şekil yer tutucu tablosuna resmi koyar."""
    p = t.cell(0, 0).paragraphs[0]
    if Path(path).exists():
        set_par(p, "")
        p.runs[0].add_picture(str(path), width=Inches(width))
    else:
        set_par(p, f"{PENDING} {Path(path).name}")


def picture_after(p, path, caption, width=6.3):
    """Paragraftan sonra resim + gri başlık ekler; başlık paragrafını döndürür."""
    img = add_after(p, "")
    if Path(path).exists():
        img.runs[0].add_picture(str(path), width=Inches(width))
    else:
        set_par(img, f"{PENDING} {Path(path).name}")
    img.alignment = 1
    cap = add_after(img, caption, RGBColor(0x6B, 0x6B, 0x8A))
    cap.alignment = 1
    for r in cap.runs:
        r.font.italic = True
    return cap


def read_csv(name):
    f = R / name
    return pd.read_csv(f) if f.exists() else None


def tr(x, nd=2, sign=False):
    """Türkçe ondalık: 3,33"""
    return (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}").replace(".", ",").replace("-", "−")


def ms(series, nd=2):
    s = series.dropna()
    if len(s) == 0:
        return PENDING
    if len(s) == 1:
        return tr(s.iloc[0], nd)
    return f"{tr(s.mean(), nd)} ± {tr(s.std(ddof=1), nd)}"


def num(x):
    return f"{int(x):,}".replace(",", ".")


# ---------------------------------------------------------------- sonuçları oku
runs = read_csv("val_runs.csv")
base_val = read_csv("val_baselines_and_models.csv")
test = read_csv("test_baselines_and_models.csv")
splits = json.loads((R / "splits.json").read_text()) if (R / "splits.json").exists() else None


def model_runs(tag):
    if runs is None:
        return None
    r = runs[runs["tag"] == tag]
    return r if len(r) else None


def val_cell(tag, col, nd=2):
    r = model_runs(tag)
    return PENDING if r is None else ms(r[f"val_{col}"], nd)


def base_cell(name, col, df=base_val, nd=2):
    if df is None or name not in set(df["model"]):
        return PENDING
    return ms(df[df["model"] == name][col], nd)


def mean_of(tag, col="mae"):
    r = model_runs(tag)
    return None if r is None else float(r[f"val_{col}"].mean())


def sd_of(tag, col="mae"):
    r = model_runs(tag)
    return None if r is None or len(r) < 2 else float(r[f"val_{col}"].std(ddof=1))


def test_cell(name, col, nd=2):
    return base_cell(name, col, test, nd)


# ---------------------------------------------------------------- kapak
set_par(P(0), "FET312 DERİN ÖĞRENME · FİNAL PROJESİ RAPORU", None)
set_par(P(1), "Avrupa yakasında öğrenilen trafik dinamikleri, Anadolu yakasında "
              "sonraki 1–3 saatin hız tahminine aktarılabilir mi?")
set_par(P(2), "ConvLSTM ile İstanbul saatlik trafik hızı haritası tahmini: sıfırdan model ve aktarım öğrenmesi")
for r, v in enumerate([
    "Group2",
    "Zaman serisi (geohash ızgarası üzerinde uzamsal-zamansal seri; her saat bir “trafik görüntüsü”)",
    "Regresyon (çok adımlı tahminleme: 1, 2 ve 3 saat sonrası)",
    "İBB Saatlik Trafik Yoğunluk Veri Seti [6], İBB Açık Veri Portalı, İBB Açık Veri Lisansı",
    "İki katmanlı ConvLSTM (gizli kanal 64) + evrişimli başlık; yalnızca Anadolu yakası verisiyle, rastgele ağırlıklardan",
    "Aynı ConvLSTM; Avrupa yakasında kendi ön eğitimim → Anadolu yakasında B1 (yalnızca yeni başlık), "
    "B2 (kısmi ince ayar: son ConvLSTM bloğu + başlık), B3 (tam ince ayar)",
    "https://github.com/kyaydinoglu/FET312-istanbul-trafik",
    "⟨YouTube bağlantısı⟩",
    DATE,
]):
    cell(T(3), r, 1, v)
team = T(5)
cell(team, 1, 0, "Kadir Yiğit Aydınoğlu")
cell(team, 1, 1, "20040301009")
cell(team, 1, 2, "Bireysel proje (öğretim üyesi onaylı): tüm çalışma")
for row in list(team.rows)[2:]:
    row._tr.getparent().remove(row._tr)

# ---------------------------------------------------------------- özet
a_m, b2_m, b2_sd, a_sd = mean_of("A"), mean_of("B2"), sd_of("B2"), sd_of("A")
sn = base_cell("seasonal_naive", "mae", test) if test is not None else None
if test is not None and "B2" in set(test["model"]) and "A" in set(test["model"]):
    ta = test[test.model == "A"]["mae"].mean()
    tb = test[test.model == "B2"]["mae"].mean()
    ts = test[test.model == "seasonal_naive"]["mae"].mean()
    t10a = test[test.model == "A_f10"]["mae"].mean()
    t10b = test[test.model == "B_f10_2"]["mae"].mean()
    verdict = (f"tam veride B2’nin A’ya üstünlüğü ({tr(ta - tb)} km/sa) tohum standart sapması içinde kaldı; "
               f"hedef eğitim verisinin yalnızca %10’u kullanıldığında ise B2 hatayı {tr(t10a - t10b)} km/sa "
               f"azalttı ({tr(t10a)} → {tr(t10b)})")
    summary = (f"İstanbul’un Anadolu yakasında 803 geohash hücresinin sonraki 1–3 saatteki ortalama hızını, son 12 "
               f"saatin hız ve araç sayısı haritalarından tahmin ettim. Veri, İBB’nin saatlik trafik yoğunluk veri "
               f"setidir (Temmuz 2023 – Ocak 2025, zamana göre bölündü). A modeli sıfırdan eğitilen bir ConvLSTM, "
               f"B modeli ise Avrupa yakasında önceden eğitilip Anadolu yakasına önce yeni başlıkla, sonra ince "
               f"ayarla aktarılan aynı ağdır. Test kümesinde ortalama MAE: mevsimsel naive {tr(ts, 2)}, A {tr(ta, 2)}, "
               f"B2 {tr(tb, 2)} km/sa (3 tohum). Sonuç olarak {verdict}. Aktarım öğrenmesi, "
               f"hedef veri azken işe yarıyor (Bölüm 9.4).")
else:
    summary = PENDING
fill(P(20), [summary])

# ---------------------------------------------------------------- 1. problem
fill(P(24), [
    "Anadolu yakasındaki her ~1,2 × 0,6 km’lik geohash bölgesinin sonraki 1, 2 ve 3. saatteki ortalama hızını "
    "tahmin ettim; böyle bir tahmin rota planlaması, toplu taşıma ve trafik yönetimi için kullanılabilir. Problem "
    "kolay değildir: sıkışıklık zirve saatlerinde hızla değişir ve komşu bölgelere yayılır, araç geçmeyen hücre-"
    "saatler ve bütün şehrin boş olduğu saatler vardır, kaza ve hava gibi dış etkenler veride yoktur ve güçlü "
    "günlük/haftalık döngü basit temel modelleri güçlü kılar."])
fill(P(27), [
    "Veri türü: zaman serisi (geohash ızgarası üzerinde uzamsal-zamansal; her saat 64 × 40 hücrelik çok kanallı "
    "bir harita). Görev türü: regresyon, son 12 saatin haritalarından sonraki 3 saatin ortalama hız haritası. "
    "Araştırma sorusu: “Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki 1–3 saatin "
    "ortalama hız haritasını yalnızca Anadolu yakası verisiyle sıfırdan eğitilen aynı ConvLSTM’den daha düşük MAE "
    "ile tahmin eder mi; hedef eğitim verisi azaldığında (%10, %25) fark büyür mü?”"])
fill(P(30), [
    "Ana metrik, gözlenen hücre-saatlerde MAE’dir (km/sa; ufuk başına ve ortalama). Ek metrikler: RMSE (sıkışıklık "
    "anlarındaki büyük hatalar), MAPE (yalnızca gerçek hız ≥ 5 km/sa) ve sıkışıklık F1 (hız, hücrenin eğitim "
    "dönemindeki serbest akış hızının, yani 95. yüzdeliğinin %50’sinin altındaysa “sıkışık”). Başarı ölçütü: B’nin "
    "ortalama MAE’si A’dan 3 tohumun SS’sinden büyük farkla düşükse aktarım işe yaramış sayılır; A ve B ayrıca en "
    "iyi temel modeli geçmelidir."])

# ---------------------------------------------------------------- 2. plan
plan = T(33)
for r, (w, txt) in enumerate([
    ("10", "Veri indirme (43 aylık CSV), ızgara dönüşümü, bölünmeler, veri keşfi"),
    ("11", "Temel modeller; A modelinin ilk sürümü ve duman testleri"),
    ("12", "A için hiperparametre araması (9 ayar) ve 3 tohumlu son eğitim"),
    ("13", "Proje kliniği; Avrupa yakasında ön eğitim, B1/B2, MLP, U-Net"),
    ("14", "Proje önerisi teslimi; veri miktarı deneyi, öğrenme eğrileri"),
    ("Final", "Test kümesinde tek değerlendirme, hata analizi, rapor, video, GitHub deposu"),
], start=1):
    cell(plan, r, 0, w)
    cell(plan, r, 1, txt)
    cell(plan, r, 2, "K. Y. Aydınoğlu")
fill(P(36), [
    "Proje bireyseldir (öğretim üyesi onaylı); tüm kodu, not defterlerini, raporu ve videoyu ben hazırladım. Not "
    "defterleri: …_FET312_1 (veri), …_2 (temel modeller ve A), …_3 (B, ek modeller, veri miktarı), …_4 (test ve "
    "hata analizi)."])

# ---------------------------------------------------------------- 3. ilgili çalışmalar
fill(P(39), [
    "ConvLSTM [1], ızgara üzerindeki uzamsal-zamansal tahmin için önerildi ve A/B modellerimin temelidir. DCRNN "
    "[2] trafik hızını yol grafı üzerinde tahmin eder; İBB verisi geohash hücreleri olarak geldiği için ızgarayı "
    "seçtim. Traffic4cast 2019 [3] şehir trafiğini video tahmini olarak ele alıp U-Net [4] tabanlı modellerin gücünü "
    "gösterdi; ek U-Net karşılaştırmam buna dayanır. Traffic4cast 2021 [5] şehirler ve dönemler arası az örnekli "
    "aktarımı inceledi. Bu proje, aynı fikri İBB verisinde yakadan yakaya, aynı mimari ve bütçeyle, 3 tohum ve bir "
    "veri miktarı eğrisiyle sınar."])

# ---------------------------------------------------------------- 4. veri seti
tr_n = splits["target"]["train"]["n_windows"] if splits else 7398
va_n = splits["target"]["val"]["n_windows"] if splits else 2127
te_n = splits["target"]["test"]["n_windows"] if splits else 2647
src_n = splits["source"]["train"]["n_windows"] if splits else 22032
fill(P(43), [
    "Veriyi İBB, Açık Veri Portalı’nda “İBB Açık Veri Lisansı” ile yayımlıyor [6]. Şehir 6 karakterli geohash "
    "hücrelerine bölünmüş; her hücre-saat için tekil araç sayısı ve en düşük/en yüksek/ortalama hız (km/sa) var. "
    "Ocak 2020 – Ocak 2025 arası 61 aylık CSV yayımlanmış; ben Temmuz 2021 – Ocak 2025 arasındaki 43 dosyayı "
    "(5,3 GB) kullandım. Etiketleme yoktur; hedef, gelecekteki saatin ölçülen ortalama hızıdır. Portal ölçümün "
    "hangi araç ya da cihaz verisinden üretildiğini belirtmiyor."])
summ = T(45)
for r, v in enumerate([
    f"Hedef (Anadolu): {num(tr_n + va_n + te_n)} pencere; kaynak (Avrupa): {num(src_n)} eğitim penceresi",
    "Girdi 12 saat × 6 kanal × 64 × 40 hücre; çıktı 3 × 64 × 40 (Avrupa ızgarası 64 × 48)",
    "Sonraki 1, 2, 3. saatin ortalama hız haritası (km/sa); gözlenmeyen hücreler kayıptan maskelenir",
    "Kanallar: ortalama hız, log(1 + araç sayısı), gözlem maskesi, saatin sin/cos kodu, hafta sonu/resmî tatil",
    "Yalnızca iki yaka ızgarası (803 ve 1.021 hücre) ve Temmuz 2021 – Ocak 2025; 2020 – Haziran 2021 pandemi "
    "kısıtlamaları nedeniyle dışarıda. Amaç: ~30 dk’lık Colab bütçesi",
], start=1):
    cell(summ, r, 1, v)
fill(P(48), [
    "Hazır ağırlık kullanmadım (ImageNet ağırlıkları hız ve araç sayısı haritalarına uzak). Ön eğitimi aynı "
    "ConvLSTM ile, aynı veri setinin Avrupa yakası hücrelerinde (Temmuz 2021 – Mart 2024 eğitim, Nisan – Haziran "
    "2024 erken durdurma) kendim yaptım. İki yaka aynı günlük düzeni ve ölçüm sürecini paylaşır; evrişimli "
    "katmanlar konumdan bağımsız olduğundan farklı boyutlu ızgaraya doğrudan uygulanır. Sızıntı yoktur: hücreler "
    "Boğaz hattına göre ayrıldı, hattın iki yanındaki birer hücre (köprü/tünel ve kıyı) iki kümeden de çıkarıldı "
    "ve kaynak dönem hedefin doğrulama/test döneminden önce biter. İki koşul kodda assert ile sınandı."])
spl = T(50)
for r, (n, how) in enumerate([
    (num(tr_n), "1 Tem 2023 – 30 Haz 2024 (Anadolu yakası)"),
    (num(va_n), "1 Tem – 30 Eyl 2024"),
    (num(te_n), "1 Eki 2024 – 31 Oca 2025; en sonda bir kez kullanıldı"),
], start=1):
    cell(spl, r, 1, n)
    cell(spl, r, 2, how)
set_par(P(51), "Bölünme zamana göredir. Bir pencerenin 15 saatinin (12 girdi + 3 hedef) tamamı tek bir dönemde "
               "olmalıdır; sınırı aşan pencereler atıldı. Sınırlar ve pencere sayıları results/splits.json "
               "dosyasındadır; temel modeller, A ve B aynı pencereleri kullanır.")
fill(P(54), [
    "Kişisel veri yoktur; yalnızca hücre düzeyinde toplu sayı ve hız vardır. Araç kaynağı bilinmediği için "
    "örneklem yanlı olabilir (ör. belirli bir navigasyon uygulamasının kullanıcıları). Gece ve çevre ilçelerde az "
    "araç gürültülü ortalama verir; bu yüzden hata analizinde saat ve hücre yoğunluğuna göre ayrım yaptım."])

# ---------------------------------------------------------------- 5. veri keşfi
picture_in(T(57), ROOT / "results/eda/fig_maps.png")
set_par(P(58), "Şekil 1. Anadolu yakası ızgarası: üç saat için ortalama hız haritası ve eğitim dönemindeki gözlem "
               "oranı (yalnızca modele giren 803 hücre).", None)
cap2 = picture_after(P(61), ROOT / "results/eda/fig_time.png",
                     "Şekil 2. Üstte haftanın gün-saatine göre ortalama hız; altta günlük gözlem oranı (mavi: "
                     "eğitim, yeşil: doğrulama, kırmızı: test).")
set_par(P(61), "Hız güçlü bir günlük ve haftalık döngü izler: gece ~58 km/sa, akşam zirvesinde ~46 km/sa; hafta "
               "sonu ortalaması hafta içinden ~2 km/sa yüksektir. Bu döngü mevsimsel naive modeli güçlü kılar.")
fill(P(64), [
    "Geohash çözümüm portalın enlem/boylam değerleriyle birebir örtüşüyor; aynı hücre-saat için tekrar eden kayıt "
    "yok. Fiziksel olmayan hızlar (> 200 km/sa) atıldı. En önemli sorun bütün şehrin boş olduğu saatlerdir: hedef "
    "bölgede 13.944 saatin 1.150’sinde (≈%8) hiç gözlem yok; Ocak 2024’ün yaklaşık yarısı ve Aralık 2024 sonu "
    "boştur (Şekil 2). Saatler ya neredeyse tamamen dolu ya da boş olduğundan, hedef saatlerinden biri boşsa ya da "
    "12 girdi saatinin 9’undan azı doluysa pencereyi kullanmadım; kural tüm modellere aynı uygulanır. Eğitim "
    "döneminde %50’den az gözlenen hücreler ızgaradan çıkarıldı. Kısayol olabilecek kimlik sütunu kullanılmadı."])

# ---------------------------------------------------------------- 6. veri hazırlama
normf = R / "norm_A.json"
norm_txt = ""
if normf.exists():
    nm = json.loads(normf.read_text())
    norm_txt = (f" Eğitim döneminden hesaplanan istatistikler: hız ortalaması {tr(nm['s_mean'], 1)}, SS "
                f"{tr(nm['s_std'], 1)} km/sa; log(1 + araç) ortalaması {tr(nm['c_mean'], 2)}, SS {tr(nm['c_std'], 2)}.")
fill(P(68), [
    "Her saat, geohash indeksinden 64 × 40’lık ızgaraya yerleştirildi. Hız ve log(1 + araç sayısı) z-skoruna "
    "çevrildi; gözlenmeyen hücreler 0 yapılıp ayrı bir maske kanalıyla işaretlendi." + norm_txt +
    " B modelinde, önceden eğitilmiş modelin beklediği ön işleme için kaynak (Avrupa) eğitim döneminin "
    "istatistikleri kullanıldı. Saat (sin/cos) ve hafta sonu/resmî tatil bilgisi sabit kanal olarak eklendi."])
fill(P(71), [
    "Veri artırma kullanmadım: çevirme ve döndürme yol ağının coğrafi yapısını bozar, zaman serisinde titreşim ise "
    "zaten gürültülü olan ortalama hızlara ek gürültü katar. Düzenlileştirme için ağırlık azaltma ve erken "
    "durdurma yeterli oldu."])
fill(P(74), [
    "Yığın boyutu 16. Eğitim pencereleri yalnızca eğitim döneminin içinde karıştırıldı; doğrulama ve test "
    "pencereleri sırayla okundu. Kayıp yalnızca gözlenen hedef hücrelerde hesaplandı (maskeli L1)."])

# ---------------------------------------------------------------- 7. modeller
fill(P(78), [
    "(i) Son değer: her hücrenin son gözlenen hızı; (ii) mevsimsel naive: bir hafta önceki aynı saat; (iii) ridge "
    "regresyon: hücrenin son 12 saatlik hızı ve maskesi + zaman kodları → 3 ufuk, tüm hücrelerde ortak ağırlıklar; "
    "(iv) hücre bazında MLP (1 × 1 evrişimler, 9.027 parametre); (v) ek olarak 12 kareyi kanal olarak yığan küçük "
    "U-Net [4]. Eksik değerde (ör. bir hafta önce boş) hücrenin eğitim ortalaması kullanıldı."])
set_par(P(80), "Her saatin haritası 3 × 3 evrişimle gömülür, iki katmanlı ConvLSTM [1] 12 saati sırayla işler ve "
               "son gizli durumdan evrişimli başlık 3 ufku birden üretir. Gizli kanal sayısı doğrulamaya göre 64 "
               "seçildi (Bölüm 8.2).")
a = T(81)
add_rows(a, 1, like=3)
for r, row in enumerate([
    ("Girdi", "12 × 6 × 64 × 40 (adım × kanal × H × W)", "—"),
    ("Conv2d(6, 16, 3, padding=1) + ReLU (her adımda)", "12 × 16 × 64 × 40", "880"),
    ("ConvLSTM(16, 64, 3)", "12 × 64 × 64 × 40", "184.576"),
    ("ConvLSTM(64, 64, 3); son gizli durum", "64 × 64 × 40", "295.168"),
    ("Başlık: Conv2d(64, 64, 3) + ReLU → Conv2d(64, 3, 1)", "3 × 64 × 40", "37.123"),
    ("Toplam", "", "517.747"),
], start=1):
    for c, v in enumerate(row):
        if v or c != 1:
            cell(a, r, c, v)
set_par(P(84), "A ile aynı mimari Avrupa yakasında önceden eğitildi; aktarımda çıktı başlığı yeniden başlatıldı. "
               "Parametre sayıları PyTorch ile sayıldı.")
b = T(85)
add_rows(b, 1, like=2)
for r, row in enumerate([
    ("B1. Öznitelik çıkarma", "Yalnızca yeni başlık; gömme ve iki ConvLSTM donmuş", "37.123 / 517.747", "1e-3"),
    ("B2. Kısmi ince ayar", "B1’den devam; son ConvLSTM (cell2) + başlık çözüldü, gömme ve cell1 donmuş",
     "332.291 / 517.747", "cell2 1e-4, başlık 1e-3"),
    ("B3. Tam ince ayar", "B1’den devam; tüm katmanlar çözüldü", "517.747 / 517.747", "gövde 1e-4, başlık 1e-3"),
], start=1):
    for c, v in enumerate(row):
        cell(b, r, c, v)

# ---------------------------------------------------------------- 8. eğitim
trt = T(89)
for r, (va, vb) in enumerate([
    ("Maskeli L1 (MAE)", "aynı"),
    ("Adam, 1e-3", "Adam; B1 1e-3, B2 gövde 1e-4 / başlık 1e-3"),
    ("ReduceLROnPlateau (× 0,5, sabır 2)", "aynı"),
    ("16", "16"),
    ("20; doğrulama MAE’sinde sabır 5", "B1 5 + B2 15 = 20 (A ile aynı); ön eğitim ayrıca 5"),
    ("Ağırlık azaltma 1e-4", "aynı"),
    ("0, 1, 2", "0, 1, 2 (her tohum kendi ön eğitimli modelinden)"),
    ("Colab T4, ~95 sn/epoch, ≤ ~32 dk", "Kaggle T4; ön eğitim ~5 dk/epoch, hedefte A ile benzer (~30 dk)"),
], start=1):
    cell(trt, r, 1, va)
    cell(trt, r, 2, vb)
search = runs[runs["tag"].str.startswith("Asearch")] if runs is not None else None
search_txt = ""
if search is not None and len(search):
    best = search.sort_values("val_mae").iloc[0]
    search_txt = (f" En iyi ayar {best['tag'].replace('Asearch_', '')} oldu (doğrulama MAE {tr(best['val_mae'], 3)}); "
                  f"dokuz ayarın tamamı mevsimsel naive modeli geçti (Ek A).")
fill(P(93), [
    "A için öğrenme oranı {3e-4, 1e-3, 3e-3} × gizli kanal {16, 32, 64} ızgarasını tohum 0 ile, en fazla 12 epoch "
    "ve sabır 3 bütçesiyle denedim (9 çalıştırma)." + search_txt + " Seçilen ayarla A modeli 3 tohumla ve 20 "
    "epoch’la yeniden eğitildi; 30 epoch T4’te ~47 dakikaya çıkacağı için bütçeyi 20 epoch’la sınırladım. B, aynı "
    "mimariyi ve öğrenme oranını kullandı; hedef veride A ile aynı 20 epoch bütçesi B1 ve B2 arasında 5/15 "
    "bölündü. Ön eğitimin süresi ayrıca raporlandı. Test kümesi bu kararların hiçbirinde kullanılmadı."])

# ---------------------------------------------------------------- 9. sonuçlar
picture_in(T(96), R / "fig_curves_mean.png", width=6.3)
set_par(P(97), "Şekil 3. A ve B (epoch 1–5 B1, 6–20 B2) için eğitim/doğrulama kaybı ve doğrulama MAE’si (3 tohum ortalaması ± SS). B’nin kaybı kaynak normalleştirmesiyle ölçüldüğünden A ile karşılaştırma MAE üzerinden yapılır; tohum başına eğriler results/fig_curves.png.", None)
set_par(P(98), "Üç tohumda da doğrulama kaybı eğitim kaybının altında kaldı ve son epoch’lara kadar düşmeye devam etti; aşırı öğrenme görülmedi. Erken durdurma A için 18–20., B2 için (B1 dahil) 18–20. epoch’u seçti; yani modeller bütçe sınırında, hafifçe eksik öğrenmiş durumda. B2 ilk 5 epoch’ta (yalnızca başlık eğitilirken) A’dan yavaş ilerledi, gövde açıldıktan sonra hızla yetişti ve 20. epoch’ta A ile aynı düzeye geldi. B1’in doğrulama MAE’si 3,83’te kaldı: Avrupa yakasında öğrenilen gövde, yalnızca yeni başlıkla Anadolu yakasına yeterince uyum sağlayamadı.")
vt = T(100)


def dk(tag, plus=None):
    r = model_runs(tag)
    if r is None:
        return PENDING
    sec = r["sec"].reset_index(drop=True)
    if plus is not None and model_runs(plus) is not None:
        sec = sec + model_runs(plus)["sec"].reset_index(drop=True)
    return tr(sec.mean() / 60, 1) + " dk"


rows = [  # ad, eğitilebilir, donuk, epoch / süre, kod etiketi (doğrulama/test)
    ("Mevsimsel naive", "0", "—", "—", "seasonal_naive"),
    ("Ridge regresyon", "84", "—", "—", "linear_ridge"),
    ("MLP (hücre bazında)", "9.027", "yok", "20 / " + dk("mlp"), "mlp"),
    ("U-Net (ek)", "487.747", "yok", "20 / " + dk("unet"), "unet"),
    ("A. Sıfırdan (ConvLSTM)", "517.747", "yok", "20 / " + dk("A"), "A"),
    ("B1. Yalnızca başlık", "37.123", "gömme, cell1, cell2", "5 / " + dk("B1"), "B1"),
    ("B2. Kısmi ince ayar", "332.291", "gömme, cell1", "5 + 15 / " + dk("Bpart", plus="B1"), "Bpart"),
    ("B3. Tam ince ayar", "517.747", "yok", "5 + 15 / " + dk("B2"), "B2"),
]


def vcell(tag, col):
    return base_cell(tag, col, nd=3) if tag in ("seasonal_naive", "linear_ridge") else val_cell(tag, col, 3)


def mean_val(tag, col, df):
    if df is None or tag not in set(df["model"]):
        return None
    return float(df[df["model"] == tag][col].mean())


add_cols(vt, 2, [1750, 950, 1400, 1150, 1370, 1370, 1370])
add_rows(vt, len(rows) - 4, like=1)
heads = ["Model", "Eğitilebilir param.", "Dondurulan katmanlar", "Epoch / süre", "Doğr. MAE",
         "Test MAE", "Test RMSE"]
for c, h in enumerate(heads):
    set_par(vt.cell(0, c).paragraphs[0], h, RGBColor(0xFF, 0xFF, 0xFF))
vals = {}
for r, (name, tp, fr, ep, tag) in enumerate(rows, start=1):
    cells = [name, tp, fr, ep, vcell(tag, "mae"), test_cell(tag, "mae", 3), test_cell(tag, "rmse", 3)]
    for c, v in enumerate(cells):
        cell(vt, r, c, v)
    vdf = base_val if tag in ("seasonal_naive", "linear_ridge") else (
        runs[runs.tag == tag].rename(columns={"tag": "model", "val_mae": "mae"}) if runs is not None else None)
    vals[r] = [mean_val(tag, "mae", vdf), mean_val(tag, "mae", test), mean_val(tag, "rmse", test)]
for k, c in enumerate((4, 5, 6)):
    cand = {r: v[k] for r, v in vals.items() if v[k] is not None}
    if cand:
        rb = min(cand, key=cand.get)
        for run in vt.cell(rb, c).paragraphs[0].runs:
            run.font.bold = True
small(vt)
set_par(P(101), "Tablo 4. Karşılaştırma tablosu (3 tohum ortalaması ± SS; temel modeller deterministik). MAE ve "
                "RMSE km/sa; her sütunda en iyi değer kalın. Epoch: hedef verideki bütçe (B2 ve B3 için B1’in 5 "
                "epoch’u dahil); süre T4 GPU’da tohum başına, ön eğitim (~25 dk) hariç.", None)
if test is not None:
    tt = ("Test kümesinde (bir kez) ortalama MAE / RMSE / F1: mevsimsel naive "
          f"{test_cell('seasonal_naive', 'mae')} / {test_cell('seasonal_naive', 'rmse')} / {test_cell('seasonal_naive', 'f1')}; "
          f"A {test_cell('A', 'mae')} / {test_cell('A', 'rmse')} / {test_cell('A', 'f1')}; "
          f"B1 {test_cell('B1', 'mae')} / {test_cell('B1', 'rmse')} / {test_cell('B1', 'f1')}; "
          f"B2 {test_cell('B2', 'mae')} / {test_cell('B2', 'rmse')} / {test_cell('B2', 'f1')}. "
          "Test hataları doğrulamadan yüksek (A 3,33 → 3,51); mevsimsel naive model de aynı yönde kötüleştiği için (4,16 → 4,48) bu fark modellerden değil, Ekim–Ocak döneminin daha değişken trafiğinden kaynaklanıyor. Modellerin sıralaması doğrulamadakiyle aynı kaldı: U-Net < B2 ≤ A < B1 < MLP < mevsimsel naive. Tam veride B2’nin A’ya üstünlüğü testte de 0,03 km/sa ile tohum SS’si içinde kaldı.")
else:
    tt = PENDING
fill(P(104), [tt])
cap4 = picture_after(P(107), R / "fig_fraction.png",
                     "Şekil 4. Hedef eğitim verisi miktarına göre doğrulama MAE’si (A, B1 ve B2; 3 tohum ortalaması ± SS, log ölçek).",
                     width=2.7)
if a_m is not None and b2_m is not None:
    diff = a_m - b2_m
    thr = max(a_sd or 0, b2_sd or 0)
    worked = "işe yaradı" if diff > thr else "anlamlı bir iyileşme sağlamadı"
    set_par(P(107), f"Tam veriyle doğrulamada A {tr(a_m, 3)}, B2 {tr(b2_m, 3)} km/sa MAE verdi (fark {tr(diff, 3, True)}; en büyük "
                    f"SS {tr(thr, 3)}). Bölüm 1.3’teki ölçüte göre aktarım öğrenmesi {worked}. ⟨YORUM: maliyet "
                    "(ön eğitim süresi) ve az veride fark, Şekil 4⟩".replace("⟨YORUM: maliyet (ön eğitim süresi) ve az veride fark, Şekil 4⟩", "Üstelik ön eğitim tohum başına ~25 dakika ek GPU süresi gerektirdi. Hedef verisi azaldığında ise tablo değişti: eğitim verisinin %25’iyle B2 doğrulamada 3,436, A 3,500; %10’uyla B2 3,552, A 3,736 km/sa MAE verdi. Testte fark %25’te 0,10, %10’da 0,25 km/sa oldu ve her iki durumda tohum SS’sinin birkaç katı. Yani ön eğitim, hedef veri azken açıkça işe yarıyor; bir yıllık veri olduğunda ise katkısı kayboluyor (Şekil 4)."))
else:
    set_par(P(107), PENDING)

# ---------------------------------------------------------------- 10. hata analizi
picture_in(T(110), R / "fig_pred_true.png")
set_par(P(111), "Şekil 5. Seçilen modelin (B2, tohum 0) test kümesinde tahmin–gerçek dağılımı, ufuk başına.", None)
cap6 = picture_after(P(114), R / "fig_mae_by_hour_B2.png",
                     "Şekil 6. B2’nin test MAE’si, günün saatine göre.", width=4.2)
set_par(P(114), "Testteki en büyük 30 hatanın 16’sı yalnızca iki hücrede (ızgarada (38, 17) ve (49, 28) çevresi) toplandı. Bu hatalarda gerçek değer çoğunlukla 130 km/sa’in üstünde (18/30; en yüksek 199 km/sa) ve gece saatlerinde; büyük olasılıkla tek bir aracın ölçüme yansıdığı aykırı değerler. Ters yönde, (38, 17) hücresinde bir pazar öğleden sonra 12 km/sa gerçek hıza karşı ~110 km/sa tahmin edildi; ani bir kapanma ya da kaza olabilir. 30 hatanın 12’si A’da da aynı hücre ve saatte görülüyor, yani bu hatalar modele değil veriye bağlı. Saate göre MAE (Şekil 6) gece 02–04 arasında (az araç, seyrek ölçüm) ve 18:00 akşam zirvesinde en yüksek, öğle saatlerinde en düşük.")
set_par(P(117), "Araştırma sorusunun yanıtı veri miktarına bağlı. Bir yıllık Anadolu yakası verisiyle, Avrupa yakasında ön eğitilmiş ConvLSTM (B2) sıfırdan eğitilen modelden (A) ölçülebilir biçimde iyi değil: doğrulamada fark −0,006, testte +0,028 km/sa ve tohum SS’si içinde. Hedef verisi %25 ve %10’a indiğinde B2 her tohumda A’yı geçiyor ve fark 0,10 ve 0,25 km/sa’e çıkıyor. Yalnızca başlığı eğitmek (B1) yetmiyor; gövdenin de hedef yakaya uyarlanması gerekiyor. Ayrıca aynı veriyle eğitilen U-Net, her iki ConvLSTM’den biraz daha iyi (test 3,449) ve yaklaşık 8 kat hızlı; bu çalışmada zamansal yinelemeli yapı, uzamsal kodlayıcı-çözücüye üstünlük sağlamadı.")

# ---------------------------------------------------------------- 11–13
fill(P(120), [
    "Sonuçları sınırlayanlar: (i) tek şehir ve tek veri kaynağı; ölçümün hangi araçlardan geldiği bilinmiyor; "
    "(ii) bazı hücrelerde 130 km/sa’i aşan aykırı ölçümler var ve temizlenmedi; bütün şehrin boş olduğu saatler pencereleri azalttı ve test döneminin bir kısmını (Aralık 2024) dışarıda "
    "bıraktı; (iii) hesaplama bütçesi nedeniyle epoch sayıları 20 ve ön eğitim 5 epoch’la sınırlı kaldı, arama "
    "tek tohumla yapıldı; (iv) kaza, hava ve etkinlik bilgisi yok; (v) 3 tohum varyansı kabaca ölçer. Sonraki "
    "adımlar: hava durumu ve tatil öznitelikleri, daha uzun ön eğitim, Avrupa yakasının daha eski yılları ile "
    "zamansal ön eğitim ve grafa dayalı modellerle [2] karşılaştırma."])
fill(P(123), [
    "Ortam: Python 3, PyTorch (Colab ve Kaggle T4 GPU) ve requirements.txt. A ve arama Colab’da, ön eğitim, B, ek modeller ve test Kaggle’da çalıştı; test öncesi kaydedilmiş modellerin doğrulama MAE’leri yeniden hesaplanıp eğitim kayıtlarıyla karşılaştırıldı (fark < 0,001). Apple MPS arka ucu ConvLSTM’de tutarsız tahmin ürettiği için değerlendirmede kullanılmadı. Tohumlar 0, 1, 2; cudnn deterministik. Veri README’deki "
    "komutla İBB CKAN API’sinden indirilir; ızgara, bölünme ve sızıntı denetimi betiklerle yeniden üretilir. Her "
    "tablo ve şekil sırasıyla 1–4 numaralı not defterlerinden gelir; uzun eğitimler tools/run_search_A.sh, "
    "run_A_final.sh, run_B.sh ve run_fraction.sh ile çalışır. Depo: src/ (kod), notebooks/, tools/, results/ "
    "(küçük çıktı dosyaları), docs/ (öneri ve rapor). Veri ve ağırlıklar depoya konmadı."])
set_par(P(126), "İBB saatlik trafik verisiyle Anadolu yakasında 1–3 saat sonrasının hız haritasını tahmin eden ConvLSTM, en iyi temel modeli (mevsimsel naive) testte %22 daha düşük MAE ile geçti (4,48 → 3,49 km/sa). Avrupa yakasında ön eğitim, bir yıllık hedef veriyle anlamlı bir kazanç sağlamadı; ancak hedef verisi %10’a indiğinde hatayı 0,25 km/sa azalttı. Bu nedenle aktarım öğrenmesi, yeni sensör ağı kurulan ya da verisi kısa olan bölgeler için daha değerli. U-Net’in ConvLSTM’den hem iyi hem hızlı olması, sonraki çalışmada mimari karşılaştırmanın genişletilmesi gerektiğini gösteriyor.")

# ---------------------------------------------------------------- kaynakça
refs = [
    "[1] X. Shi, Z. Chen, H. Wang, D.-Y. Yeung, W.-K. Wong ve W.-C. Woo, “Convolutional LSTM network: A machine "
    "learning approach for precipitation nowcasting,” Proc. NeurIPS, 2015, ss. 802–810.",
    "[2] Y. Li, R. Yu, C. Shahabi ve Y. Liu, “Diffusion convolutional recurrent neural network: Data-driven traffic "
    "forecasting,” Proc. ICLR, 2018.",
    "[3] D. P. Kreil vd., “The surprising efficiency of framing geo-spatial time series forecasting as a video "
    "prediction task – Insights from the IARAI Traffic4cast Competition at NeurIPS 2019,” PMLR, c. 123, 2020.",
    "[4] O. Ronneberger, P. Fischer ve T. Brox, “U-Net: Convolutional networks for biomedical image segmentation,” "
    "Proc. MICCAI, 2015, ss. 234–241.",
    "[5] C. Eichenberger vd., “Traffic4cast at NeurIPS 2021 – Temporal and spatial few-shot transfer learning in "
    "gridded geo-spatial processes,” PMLR, c. 176, 2022.",
    "[6] İstanbul Büyükşehir Belediyesi, “Saatlik Trafik Yoğunluk Veri Seti,” İBB Açık Veri Portalı, 2025. "
    "[Çevrimiçi]. Erişim: https://data.ibb.gov.tr/dataset/hourly-traffic-density-data-set",
    "[7] A. Paszke vd., “PyTorch: An imperative style, high-performance deep learning library,” Proc. NeurIPS, 2019.",
]
set_par(P(129), refs[0])
last = P(129)
for t in refs[1:]:
    last = add_after(last, t)

# ---------------------------------------------------------------- ekler
if search is not None and len(search):
    lines = ["Ek A. A modeli hiperparametre araması (tohum 0, ≤ 12 epoch, sabır 3; doğrulama):"]
    for _, rr in search.sort_values("val_mae").iterrows():
        lines.append(f"{rr['tag'].replace('Asearch_', '')}: MAE {tr(rr['val_mae'], 3)}, RMSE {tr(rr['val_rmse'], 3)}, "
                     f"F1 {tr(rr['val_f1'], 3)}, {num(rr['params'])} parametre, {tr(rr['sec'] / 60, 1)} dk")
    fill(P(132), lines)
else:
    fill(P(132), [PENDING])

# ---------------------------------------------------------------- sil
drop = set(range(6, 18)) | {19, 23, 26, 29, 35, 38, 42, 47, 53, 60, 63, 67, 70, 73, 77, 92, 103, 106, 113, 116,
                             119, 122, 125, 128, 130}
drop |= set(range(133, len(els)))     # kontrol listesi
for i in sorted(drop, reverse=True):
    e = els[i]
    if e.getparent() is not None:
        e.getparent().remove(e)
for p in d.paragraphs:
    if "[Ö]" in p.text and p.style.name.startswith("Heading"):
        set_par(p, p.text.replace("[Ö]", "").rstrip(), None)
for sec in d.sections:
    for p in sec.header.paragraphs:
        if "DLXXX" in p.text:
            set_par(p, "FET312 Derin Öğrenme · Final Projesi Raporu · Group2", None)
d.save(OUT)
print("yazıldı:", OUT)
