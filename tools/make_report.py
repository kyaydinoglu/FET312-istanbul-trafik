# -*- coding: utf-8 -*-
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
    p = t.cell(0, 0).paragraphs[0]
    if Path(path).exists():
        set_par(p, "")
        p.runs[0].add_picture(str(path), width=Inches(width))
    else:
        set_par(p, f"{PENDING} {Path(path).name}")


def picture_after(p, path, caption, width=6.3):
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

a_m, b2_m, b2_sd, a_sd = mean_of("A"), mean_of("B2"), sd_of("B2"), sd_of("A")
summary = (
    "İstanbul’un Anadolu yakasında 803 geohash hücresinin sonraki 1–3 saatteki ortalama hızını, son 12 saatin hız ve "
    "araç sayısı haritalarından tahmin ettim (İBB saatlik trafik yoğunluk veri seti, Temmuz 2023 – Ocak 2025, zamana "
    "göre bölündü). Üç tür modeli tek bir protokolle karşılaştırdım: temel modeller (en iyisi mevsimsel naive), "
    "sıfırdan eğitilen ConvLSTM (A) ve Avrupa yakasında kendi ön eğitimimden aynı başlangıç noktasıyla uyarlanan "
    "ConvLSTM’in üç senaryosu: B1 yalnızca yeni başlık, B2 kısmi ince ayar (son ConvLSTM bloğu + başlık), B3 tam "
    "ince ayar. Test MAE (3 tohum): mevsimsel naive 4,48; A 3,51 ± 0,03; B1 3,95 ± 0,05; B2 3,54 ± 0,01; B3 3,49 ± "
    "0,03 km/sa. Doğrulamaya göre en iyi B senaryosu B3 oldu; tam veride A’ya üstünlüğü (0,03 km/sa) tohum standart "
    "sapması içinde kaldı. Hedef eğitim verisinin yalnızca %10’u kullanıldığında ise B3 hatayı 0,25 km/sa azalttı "
    "(4,15 → 3,90). Aktarım öğrenmesi hedef veri azken işe yarıyor; ağın ne kadar uyarlandığı da önemli: gövdeyi "
    "dondurmak (B1) ya da yalnızca son bloğu açmak (B2) tam ince ayarın gerisinde kaldı.")
fill(P(20), [summary])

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

plan = T(33)
for r, (w, txt) in enumerate([
    ("10", "Veri indirme (43 aylık CSV), ızgara dönüşümü, bölünmeler, veri keşfi"),
    ("11", "Temel modeller; A modelinin ilk sürümü ve duman testleri"),
    ("12", "A için hiperparametre araması (9 ayar) ve 3 tohumlu son eğitim"),
    ("13", "Proje kliniği; Avrupa yakasında ön eğitim, B1 ve B3 (tam ince ayar), MLP, U-Net"),
    ("14", "Proje önerisi teslimi; veri miktarı deneyi, öğrenme eğrileri"),
    ("Final", "Test kümesinde tek değerlendirme, değerlendirme ölçütlerine göre B2 (kısmi ince ayar), hata analizi, rapor, video, GitHub deposu"),
], start=1):
    cell(plan, r, 0, w)
    cell(plan, r, 1, txt)
    cell(plan, r, 2, "K. Y. Aydınoğlu")
fill(P(36), [
    "Proje bireyseldir (öğretim üyesi onaylı); tüm kodu, not defterlerini, raporu ve videoyu ben hazırladım. Not "
    "defterleri: …_FET312_1 (veri), …_2 (temel modeller ve A), …_3 (B, ek modeller, veri miktarı), …_4 (test ve "
    "hata analizi)."])

fill(P(39), [
    "ConvLSTM [1], ızgara üzerindeki uzamsal-zamansal tahmin için önerildi ve A/B modellerimin temelidir. DCRNN "
    "[2] trafik hızını yol grafı üzerinde tahmin eder; İBB verisi geohash hücreleri olarak geldiği için ızgarayı "
    "seçtim. Traffic4cast 2019 [3] şehir trafiğini video tahmini olarak ele alıp U-Net [4] tabanlı modellerin gücünü "
    "gösterdi; ek U-Net karşılaştırmam buna dayanır. Traffic4cast 2021 [5] şehirler ve dönemler arası az örnekli "
    "aktarımı inceledi. Bu proje, aynı fikri İBB verisinde yakadan yakaya, aynı mimari ve bütçeyle, 3 tohum ve bir "
    "veri miktarı eğrisiyle sınar."])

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

fill(P(78), [
    "(i) Son değer: her hücrenin son gözlenen hızı; (ii) mevsimsel naive: bir hafta önceki aynı saat; (iii) ridge "
    "regresyon: hücrenin son 12 saatlik hızı ve maskesi + zaman kodları → 3 ufuk, tüm hücrelerde ortak ağırlıklar; "
    "(iv) hücre bazında MLP (1 × 1 evrişimler, 9.027 parametre); (v) ek olarak 12 kareyi kanal olarak yığan küçük "
    "U-Net [4]. Eksik değerde (ör. bir hafta önce boş) hücrenin eğitim ortalaması kullanıldı."])
set_par(P(80), "Her saatin haritası 3 × 3 evrişimle gömülür, iki katmanlı ConvLSTM [1] 12 saati sırayla işler ve "
               "son gizli durumdan evrişimli başlık 3 ufku birden üretir. Basitten başlayıp adım adım büyüttüm: önce tek "
               "tohumla gizli kanal 16 (40.243 parametre), sonra 32 ve 64 denendi; doğrulama MAE’si her adımda düştü "
               "ve 64 seçildi (Bölüm 8.2, Ek A). Eğitim kaybı doğrulama kaybının üstünde kaldığı ve aşırı öğrenme "
               "görülmediği için dropout eklemedim (0); yinelemeli hücrelerde zaman adımları arasında istatistik "
               "karıştıran batch normalization kullanmadım; düzenlileştirme için ağırlık azaltma (1e-4) ve doğrulama "
               "MAE’sine göre erken durdurma yeterli oldu. Toplam 517.747 parametrenin tamamı eğitilebilir.")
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
set_par(P(84), "Ağırlıklar ve kaynakları: A ile aynı mimariyi Avrupa yakasında (aynı veri setinin ayrık hücreleri, "
               "Temmuz 2021 – Mart 2024) 5 epoch önceden eğittim; ağırlıklar depoda yayımlandı [8]. Beklenen ön "
               "işleme olarak kaynak eğitim döneminin normalleştirme istatistikleri kullanıldı. Ön eğitim verisi "
               "test örneklerini içermez (farklı hücreler, test döneminden önce biter; kodda assert). Üç senaryo da "
               "aynı ön eğitimli noktadan başlar: çıktı başlığı yeniden başlatılır, önce yalnızca yeni başlık "
               "eğitilir (B1), B2 ve B3 B1’in kaydedilmiş ağırlıklarından devam eder; böylece önceden eğitilmiş "
               "gövde, rastgele başlığın büyük gradyanlarından korunur. Parametre sayıları PyTorch ile sayıldı.")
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

trt = T(89)
for r, (va, vb) in enumerate([
    ("Maskeli L1 (MAE)", "aynı"),
    ("Adam, 1e-3", "Adam; B1 1e-3; B2 cell2 1e-4 / başlık 1e-3; B3 gövde 1e-4 / başlık 1e-3"),
    ("ReduceLROnPlateau (× 0,5, sabır 2)", "aynı"),
    ("16", "16"),
    ("20; doğrulama MAE’sinde sabır 5", "B1 5 + (B2 ya da B3) 15 = 20, A ile aynı; sabır 5; ön eğitim ayrıca 5"),
    ("Ağırlık azaltma 1e-4", "aynı"),
    ("0, 1, 2", "0, 1, 2 (her tohum kendi ön eğitimli modelinden)"),
    ("Colab T4, ~95 sn/epoch, ~30 dk/tohum", "Kaggle T4; ön eğitim ~5 dk/epoch; B1 4, B2 21, B3 30 dk/tohum"),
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
    "Ayarlanan: öğrenme oranı ve gizli kanal sayısı (katman genişliği). Arama uzayı {3e-4, 1e-3, 3e-3} × {16, 32, "
    "64}, yöntem ızgara araması, 9 deneme (tohum 0, en fazla 12 epoch, sabır 3), seçim yalnızca doğrulama MAE’siyle."
    + search_txt + " Seçilen ayarla A 3 tohumla ve 20 epoch’la yeniden eğitildi; 30 epoch T4’te ~47 dakikaya "
    "çıkacağı için bütçe 20 epoch’la sınırlandı. Yığın boyutu (16) GPU belleğine göre sabitlendi. B senaryoları "
    "aynı mimariyi kullandı; öğrenme oranları değerlendirme ölçütlerindeki tipik ayarlardan alındı (başlık 1e-3, "
    "ince ayarda gövde 1e-4) ve ayrıca aranmadı.",
    "Adil karşılaştırma için tüm modeller aynı kaydedilmiş zaman bölünmesini (results/splits.json), aynı girdi "
    "pencerelerini ve hedef veride aynı 20 epoch bütçesini kullandı; normalleştirme istatistikleri yalnızca eğitim "
    "döneminden hesaplandı (B için kaynak eğitim döneminden), veri artırma yok. En iyi A ayarı ve en iyi B senaryosu "
    "doğrulama kümesinde seçildi; her son yapılandırma 3 tohumla eğitildi ve ortalama ± SS raporlandı. "
    "Değerlendirmede model.eval() ve torch.no_grad() kullanıldı. Test kümesi en sonda, her model için bir kez "
    "kullanıldı."])

picture_in(T(96), R / "fig_curves_mean.png", width=4.6)
set_par(P(97), "Şekil 3. A, B1, B2 ve B3 için epoch başına eğitim (kesikli) ve doğrulama (düz) kaybı ve ana ölçüt olan doğrulama MAE’si (3 tohum ortalaması ± SS). B2 ve B3, B1’in 5. epoch’undan devam eder (dikey çizgi). B’nin kaybı kaynak normalleştirmesiyle ölçüldüğü için modeller MAE üzerinden karşılaştırılır.", None)
set_par(P(98), "Hiçbir modelde aşırı öğrenme belirtisi yok: doğrulama kaybı her epoch’ta eğitim kaybının altında kaldı (eğitim kaybı yalnızca gözlenen ve daha gürültülü eğitim döneminde ölçülür) ve aralarındaki fark açılmadı. En iyi doğrulama MAE’si A’da 18–20., B2’de 17–20., B3’te 18–20. epoch’ta geldi; modeller bütçe sınırında, hafifçe eksik öğrenmiş durumda. B1 5 epoch’ta 3,83’te kaldı: Avrupa yakasında öğrenilen dondurulmuş gövde, yalnızca yeni başlıkla Anadolu yakasına uyum sağlayamadı. Gövde açılınca hata hızla düştü; ancak yalnızca son bloğu açan B2 (3,41) tüm katmanları açan B3’ün (3,34) gerisinde kaldı.")
set_par(P(99), "9.2 Karşılaştırma tablosu", None)
vt = T(100)


def dk(tag, plus=None):
    r = model_runs(tag)
    if r is None:
        return PENDING
    sec = r["sec"].reset_index(drop=True)
    if plus is not None and model_runs(plus) is not None:
        sec = sec + model_runs(plus)["sec"].reset_index(drop=True)
    return tr(sec.mean() / 60, 1) + " dk"


rows = [
    ("Mevsimsel naive", "0", "—", "—", "seasonal_naive"),
    ("Ridge regresyon", "84", "—", "—", "linear_ridge"),
    ("MLP (hücre bazında)", "9.027", "yok", "20 / " + dk("mlp"), "mlp"),
    ("U-Net (ek)", "487.747", "yok", "20 / " + dk("unet"), "unet"),
    ("A. Sıfırdan", "517.747", "yok", "20 / " + dk("A"), "A"),
    ("B1. Yalnızca başlık", "37.123", "gömme, cell1–2", "5 / " + dk("B1"), "B1"),
    ("B2. Kısmi ince ayar", "332.291", "gömme, cell1", "5+15 / " + dk("Bpart", plus="B1"), "Bpart"),
    ("B3. Tam ince ayar", "517.747", "yok", "5+15 / " + dk("B2"), "B2"),
]


def vcell(tag, col):
    return base_cell(tag, col, nd=3) if tag in ("seasonal_naive", "linear_ridge") else val_cell(tag, col, 3)


def mean_val(tag, col, df):
    if df is None or tag not in set(df["model"]):
        return None
    return float(df[df["model"] == tag][col].mean())


add_cols(vt, 2, [1650, 1050, 1350, 1300, 1340, 1340, 1340])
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
for row in vt.rows:
    for c in row.cells:
        for par in c.paragraphs:
            par.paragraph_format.keep_with_next = True
set_par(P(101), "Tablo 4. Karşılaştırma tablosu (3 tohum ortalaması ± SS; temel modeller deterministik). MAE ve "
                "RMSE km/sa; her sütunda en iyi değer kalın. Epoch: hedef verideki bütçe (B2 ve B3 için B1’in 5 "
                "epoch’u dahil); süre T4 GPU’da tohum başına, ön eğitim (~25 dk) hariç. Seçim doğrulama MAE’siyle; "
                "test sütunları seçimden sonra bir kez hesaplandı.", None)
tt = ("Aktarım öğrenmesi yardımcı oldu mu? Tam veride yalnızca sınırlı ölçüde. Doğrulamaya göre en iyi B "
      "senaryosu B3 (3,338 ± 0,004) oldu ve A’dan (3,332 ± 0,009) ayırt edilemedi; testte B3 3,485 ± 0,029, A 3,513 "
      "± 0,032 km/sa verdi, yani 0,03 km/sa’lik fark tohum SS’si içinde ve Bölüm 1.3’teki ölçüte göre anlamlı değil. "
      "Senaryolar arasında sıra B3 < B2 < B1: ağın ne kadarı uyarlanırsa hata o kadar azaldı. Nedenleri: (i) hedef "
      "veri seti küçük değil (7.398 eğitim penceresi, 517 bin parametre için yeterli) ve eğrilerde aşırı öğrenme "
      "yok, bu yüzden tüm katmanları açmanın bir riski olmadı; (ii) kaynak ve hedef aynı şehir, aynı ölçüm süreci "
      "ve aynı günlük düzen olsa da yol ağı ve yoğunluk farklı; dondurulan gömme ve ilk ConvLSTM katmanının "
      "Avrupa’ya özgü öznitelikleri Anadolu’ya uymadı ve B2 B3’e 0,07 km/sa geride kaldı; (iii) B1 tüm gövdeyi "
      "dondurduğu için en kötü sonucu verdi (3,95). B2’nin tek avantajı daha az eğitilebilir parametre (332.291) ve "
      "daha kısa süre (21 dk) ile ConvLSTM’ler arasında en düşük test SS’sini (0,013) vermesi. Testte hatalar doğrulamadan yüksek "
      "(A 3,33 → 3,51) ama mevsimsel naive de aynı yönde kötüleştiği için (4,16 → 4,48) bu fark Ekim–Ocak "
      "döneminin daha değişken trafiğinden kaynaklanıyor; modellerin sıralaması doğrulamadakiyle aynı kaldı. "
      "Sıkışıklık F1 testte B3 0,70, B2 0,69, A 0,69, B1 0,63. Ek olarak U-Net hem doğrulamada hem testte en iyi "
      "(3,449) ve yaklaşık 8 kat hızlı.")
fill(P(104), [tt])
cap4 = picture_after(P(107), R / "fig_fraction.png",
                     "Şekil 4. Hedef eğitim verisi miktarına göre doğrulama MAE’si (A, B1 ve B3; 3 tohum ortalaması ± SS, log ölçek).",
                     width=2.7)
set_par(P(107), "Ön eğitim tohum başına ~25 dakika ek GPU süresi gerektirdi ve tam veride karşılığını vermedi. Hedef verisi azaldığında ise tablo değişti (Şekil 4): eğitim döneminin son %25’iyle B3 doğrulamada 3,436, A 3,500; son %10’uyla B3 3,552, A 3,736 km/sa MAE verdi. Testte B3’ün üstünlüğü %25’te 0,10 (3,79 → 3,69), %10’da 0,25 km/sa (4,15 → 3,90) oldu ve her iki durumda tohum SS’sinin birkaç katı. B1 az veride de en kötü kaldı (%10’da 4,69). Yani Avrupa yakasında öğrenilen dinamikler, hedef veri azken açıkça işe yarıyor; bir yıllık hedef veri olduğunda katkısı kayboluyor.")

picture_in(T(110), R / "fig_pred_true_AB.png", width=5.0)
set_par(P(111), "Şekil 5. En iyi A modeli (üstte) ve doğrulamaya göre en iyi B senaryosu B3’ün (altta) test kümesinde tahmin–gerçek dağılımı, ufuk başına (tohum 0).", None)
cap6 = picture_after(P(114), R / "fig_mae_by_hour_AB.png",
                     "Şekil 6. A ve B3’ün test MAE’si, günün saatine göre.", width=3.4)
set_par(P(114), "İki model de aynı biçimde yanılıyor (Şekil 5): noktalar köşegen çevresinde, ancak ~120 km/sa’in üstü hiç tahmin edilmiyor ve çok düşük hızlar (< 15 km/sa) olduğundan yüksek tahmin ediliyor; ufuk uzadıkça dağılım genişliyor. B3’ün testteki en büyük 30 hatasının 16’sı yalnızca iki hücrede (ızgarada (38, 17) ve (49, 28) çevresi) toplandı. Bu hatalarda gerçek değer çoğunlukla 130 km/sa’in üstünde (18/30; en yüksek 199 km/sa) ve gece saatlerinde; büyük olasılıkla tek bir aracın ölçüme yansıdığı aykırı değerler. Ters yönde, (38, 17) hücresinde bir pazar öğleden sonra 12 km/sa gerçek hıza karşı ~110 km/sa tahmin edildi; ani bir kapanma ya da kaza olabilir. 30 hatanın 12’si A’da da aynı hücre ve saatte görülüyor; ortak yön, hataların modele değil verideki aykırı ve seyrek ölçümlere bağlı olması. Saate göre MAE (Şekil 6) her iki modelde gece 02–04 arasında (az araç, seyrek ölçüm) ve 18:00 akşam zirvesinde en yüksek, öğle saatlerinde en düşük; B3 akşam 18–23 arasında A’dan biraz daha iyi. Verinin sınırlılıkları: ölçüm kaynağı bilinmiyor, aykırı hızlar temizlenmemiş ve boş saatler test döneminin bir kısmını dışarıda bırakıyor.")
set_par(P(117), "Araştırma sorusunun yanıtı veri miktarına bağlı. Bir yıllık Anadolu yakası verisiyle, Avrupa yakasında ön eğitilmiş ConvLSTM’in en iyi senaryosu (B3, tam ince ayar) sıfırdan eğitilen modelden (A) ölçülebilir biçimde iyi değil: doğrulamada fark −0,006, testte +0,028 km/sa ve tohum SS’si içinde. Hedef verisi %25 ve %10’a indiğinde B3 her tohumda A’yı geçiyor ve fark 0,10 ve 0,25 km/sa’e çıkıyor. Ağın ne kadar uyarlandığı belirleyici: yalnızca başlık (B1) ve yalnızca son blok (B2) yetmiyor, gövdenin tamamının hedef yakaya uyarlanması gerekiyor. Ayrıca aynı veriyle eğitilen U-Net her iki ConvLSTM’den biraz daha iyi (test 3,449) ve yaklaşık 8 kat hızlı; bu çalışmada zamansal yinelemeli yapı, uzamsal kodlayıcı-çözücüye üstünlük sağlamadı.")

fill(P(120), [
    "Sonuçları sınırlayanlar: (i) tek şehir ve tek veri kaynağı; ölçümün hangi araçlardan geldiği bilinmiyor; "
    "(ii) bazı hücrelerde 130 km/sa’i aşan aykırı ölçümler var ve temizlenmedi; bütün şehrin boş olduğu saatler pencereleri azalttı ve test döneminin bir kısmını (Aralık 2024) dışarıda "
    "bıraktı; (iii) hesaplama bütçesi nedeniyle epoch sayıları 20 ve ön eğitim 5 epoch’la sınırlı kaldı, arama "
    "tek tohumla yapıldı ve B öğrenme oranları aranmadı; (iv) kaza, hava ve etkinlik bilgisi yok; (v) 3 tohum varyansı "
    "kabaca ölçer; (vi) B2 (kısmi ince ayar), değerlendirme ölçütleri yayımlandıktan sonra eklendi ve diğer modellerin "
    "testinden sonra, yalnızca kendisi için bir kez test edildi; seçimi etkilemedi. Sonraki "
    "adımlar: hava durumu ve tatil öznitelikleri, daha uzun ön eğitim, Avrupa yakasının daha eski yılları ile "
    "zamansal ön eğitim ve grafa dayalı modellerle [2] karşılaştırma."])
fill(P(123), [
    "Ortam: Python 3, PyTorch [7] ve requirements.txt; tohumlar 0, 1, 2 ve cudnn deterministik. Not defterleri "
    "(notebooks/…_FET312_1–4) yeni bir Colab oturumunda baştan sona çalışır: ilk hücre depoyu klonlar, bağımlılıkları "
    "kurar; veri README’deki komutla İBB CKAN API’sinden indirilir, ızgara, bölünme ve sızıntı denetimi betiklerle "
    "yeniden üretilir; her tablo ve şekil bu dört defterden gelir. A ve arama Colab T4’te, ön eğitim, B1/B2/B3, ek "
    "modeller ve test Kaggle T4’te çalıştı; test öncesi kaydedilmiş modellerin doğrulama MAE’leri yeniden hesaplanıp "
    "eğitim kayıtlarıyla karşılaştırıldı (fark < 0,001). Apple MPS arka ucu ConvLSTM’de tutarsız tahmin ürettiği "
    "için kullanılmadı. Depo [8]: src/ (kod), notebooks/, tools/ (eğitim betikleri), results/ (tüm sonuç dosyaları, "
    "eğitim günlükleri ve şekiller), docs/ (öneri, rapor, sunum). İşlenmiş ızgara verisi ve model ağırlıkları "
    "deponun GitHub sürümlerinde yayımlandı; ham CSV’ler boyutu nedeniyle konmadı."])
set_par(P(126), "İBB saatlik trafik verisiyle Anadolu yakasında 1–3 saat sonrasının hız haritasını tahmin eden ConvLSTM, en iyi temel modeli (mevsimsel naive) testte %22 daha düşük MAE ile geçti (4,48 → 3,49 km/sa). Avrupa yakasında ön eğitimden aktarımda üç senaryonun en iyisi tam ince ayar (B3) oldu; yalnızca başlık (B1) ve yalnızca son blok (B2) geride kaldı. Bir yıllık hedef veriyle aktarım anlamlı kazanç sağlamadı, ancak hedef verisi %10’a indiğinde hatayı 0,25 km/sa azalttı. Bu nedenle aktarım öğrenmesi, yeni sensör ağı kurulan ya da verisi kısa olan bölgeler için daha değerli. U-Net’in ConvLSTM’den hem iyi hem hızlı olması, sonraki çalışmada mimari karşılaştırmanın genişletilmesi gerektiğini gösteriyor.")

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
    "[8] K. Y. Aydınoğlu, “FET312-istanbul-trafik: Kod, işlenmiş veri ve önceden eğitilmiş ConvLSTM ağırlıkları,” "
    "GitHub deposu, 2026. [Çevrimiçi]. Erişim: https://github.com/kyaydinoglu/FET312-istanbul-trafik",
]
set_par(P(129), refs[0])
last = P(129)
for t in refs[1:]:
    last = add_after(last, t)

if search is not None and len(search):
    lines = ["Ek A. A modeli hiperparametre araması (tohum 0, ≤ 12 epoch, sabır 3; doğrulama):"]
    for _, rr in search.sort_values("val_mae").iterrows():
        lines.append(f"{rr['tag'].replace('Asearch_', '')}: MAE {tr(rr['val_mae'], 3)}, RMSE {tr(rr['val_rmse'], 3)}, "
                     f"F1 {tr(rr['val_f1'], 3)}, {num(rr['params'])} parametre, {tr(rr['sec'] / 60, 1)} dk")
    fill(P(132), lines)
else:
    fill(P(132), [PENDING])

drop = set(range(6, 18)) | {19, 23, 26, 29, 35, 38, 42, 47, 53, 60, 63, 67, 70, 73, 77, 92, 103, 106, 113, 116,
                             119, 122, 125, 128, 130}
drop |= set(range(133, len(els)))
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
