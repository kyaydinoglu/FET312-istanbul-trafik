// Sunum slaytları + konuşma metni (notlar) üretir.
// Kullanım: NODE_PATH=<pptxgenjs klasörü> node tools/make_slides.js <apply_theme.js yolu>
// Çıktı: docs/sunum/KadirYigitAydinoglu_20040301009_Group2_FET312_Presentation.pptx ve video_senaryosu.md
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);

const ROOT = path.join(__dirname, "..");
const R = (p) => path.join(ROOT, "results", p);
const OUT = path.join(ROOT, "docs", "sunum");
const FILE = path.join(OUT, "KadirYigitAydinoglu_20040301009_Group2_FET312_Presentation.pptx");

const THEME = {
  name: "FET312 Bogaz",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2333", lt1: "FFFFFF", dk2: "16324F", lt2: "EEF2F5",
    accent1: "16324F", accent2: "D9822B", accent3: "0B7A75", accent4: "6B7A8F",
    accent5: "C0392B", accent6: "A9B8C8", hlink: "0B7A75", folHlink: "6B7A8F",
  },
};
const HEX = { navy: "16324F", amber: "D9822B", teal: "0B7A75", grey: "6B7A8F", light: "EEF2F5", line: "D5DCE3", ink: "1B2333" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 × 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "Kadir Yiğit Aydınoğlu";
pres.title = "FET312 final projesi — İstanbul trafik hızı tahmini";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "KAPAK",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.7, w: 11.7, h: 2.2, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: "Cambria" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.2, w: 11.7, h: 1.8, fontSize: 18, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "ICERIK",
  background: { color: "FFFFFF" },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 30, bold: true, color: C.text2, valign: "middle", align: "left", fontFace: "Cambria" }, text: "" } },
    { text: { text: "FET312 · Group2 · K. Y. Aydınoğlu", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: HEX.grey } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.grey, align: "right" },
});

const notes = [];
let secName = "";
function slide(master, title, note) {
  const s = pres.addSlide({ masterName: master, sectionTitle: secName });
  s.addText(title, { placeholder: "title" });
  s.addNotes(note);
  notes.push({ title, note });
  return s;
}
function section(t) { secName = t; pres.addSection({ title: t }); }
function txt(s, text, o) { s.addText(text, Object.assign({ isTextBox: true, fontSize: 16, color: C.text1, valign: "top", margin: 0 }, o)); }
function bullets(s, items, o) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    Object.assign({ isTextBox: true, fontSize: 16, color: C.text1, valign: "top", paraSpaceAfter: 8, margin: 0 }, o));
}
function card(s, x, y, w, h, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: name });
}
function stat(s, x, y, big, small, color) {
  txt(s, big, { x, y, w: 3.6, h: 0.8, fontSize: 40, bold: true, color, fontFace: "Cambria" });
  txt(s, small, { x, y: y + 0.8, w: 3.6, h: 0.6, fontSize: 14, color: HEX.grey });
}
const CHART_TXT = { catAxisLabelColor: HEX.ink, valAxisLabelColor: HEX.grey, catAxisLabelFontSize: 13, valAxisLabelFontSize: 12,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt" };

// 1 ---------------------------------------------------------------- kapak
section("Giriş");
{
  const s = slide("KAPAK", "Anadolu yakasında trafik hızını tahmin etmek: sıfırdan mı, aktarım öğrenmesiyle mi?",
    "Merhaba, ben Kadir Yiğit Aydınoğlu, öğrenci numaram 20040301009. Bu, FET312 Derin Öğrenme dersi için bireysel olarak hazırladığım final projesinin sunumu; grup adım Group2. " +
    "Projede İstanbul'un saatlik trafik verisiyle Anadolu yakasında bir sonraki bir ila üç saatin ortalama hız haritasını tahmin ediyorum. " +
    "Aynı ConvLSTM modelini iki kez eğittim: bir kez sıfırdan, bir kez de Avrupa yakasında önceden eğitip Anadolu'ya aktararak. Yaklaşık dokuz dakikada soruyu, veriyi, modelleri, sonuçları ve sınırlılıkları anlatacağım.");
  s.addText([
    { text: "FET312 Derin Öğrenme · Final projesi · Group2", options: { breakLine: true } },
    { text: "Kadir Yiğit Aydınoğlu · 20040301009 · bireysel proje", options: { breakLine: true } },
    { text: "Veri: İBB Saatlik Trafik Yoğunluk Veri Seti (İBB Açık Veri Lisansı)" },
  ], { placeholder: "body" });
}

// 2 ---------------------------------------------------------------- soru ve veri
{
  const s = slide("ICERIK", "Soru: Avrupa yakasında öğrenilen bilgi Anadolu’ya taşınır mı?",
    "Araştırma sorum şu: Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki bir ila üç saatin hız haritasını, yalnızca Anadolu verisiyle sıfırdan eğitilen aynı modelden daha düşük hatayla tahmin eder mi? Ve hedef veri azaldığında bu fark büyür mü? " +
    "Veri, İstanbul Büyükşehir Belediyesi'nin açık veri portalındaki saatlik trafik yoğunluk veri seti. Her satır bir geohash hücresi ve bir saat için ortalama hız ve araç sayısı veriyor. " +
    "Bunu bir görüntü dizisine çevirdim: Anadolu yakası 64'e 40'lık bir ızgara ve 803 dolu hücre. Model son 12 saatin haritalarını görüyor, sonraki üç saatin hız haritasını üretiyor. " +
    "Haritalarda gece üçte yolların açık, sabah sekizde ve akşam altıda ise merkezde hızların 20 kilometrenin altına düştüğünü görüyorsunuz.");
  stat(s, 0.6, 1.35, "803", "Anadolu hücresi (geohash-6, 64×40 ızgara)", HEX.navy);
  stat(s, 4.6, 1.35, "12 → 3 sa", "son 12 saatin haritası → sonraki 1–3 saatin hızı", HEX.teal);
  stat(s, 8.6, 1.35, "3,5 yıl", "Tem 2021 – Oca 2025, saatlik", HEX.amber);
  s.addImage({ path: R("eda/fig_maps.png"), x: 0.9, y: 3.35, w: 11.5, h: 11.5 * 434 / 1500, altText: "Anadolu yakası hız haritaları: gece 03, sabah 08, akşam 18 ve gözlem oranı" });
}

// 3 ---------------------------------------------------------------- veri hazırlama
section("Yöntem");
{
  const s = slide("ICERIK", "Veri hazırlama: zamana göre bölünme, sızıntı yok",
    "Veri hazırlamada en önemli karar bölünmenin zamana göre yapılması. Anadolu yakasında Temmuz 2023'ten Haziran 2024'e kadar bir yıl eğitim, sonraki üç ay doğrulama, Ekim 2024'ten Ocak 2025'e kadar da test. " +
    "Avrupa yakasındaki ön eğitim verisi Temmuz 2021'de başlıyor ve Anadolu'nun doğrulama dönemi başlamadan bitiyor; yani ön eğitim test dönemini hiç görmüyor. " +
    "İki yakayı Boğaz hattına göre ayırdım ve aradaki bir hücrelik şeridi atadım; kodda kaynak ve hedef hücrelerin kesişmediğini assert ile sınıyorum. " +
    "Normalleştirme istatistikleri yalnızca eğitim döneminden hesaplanıyor. Ayrıca şehrin neredeyse boş olduğu saatler var; hedef saatleri dolu olmayan ve girdi saatlerinin dörtte birinden fazlası eksik olan pencereleri dışarıda bıraktım. Kayıp, yalnızca gözlenen hücrelerde hesaplanan maskeli L1.");
  // zaman çizelgesi: 2021-07 … 2025-02 (43 ay) → x 1.6 … 12.4
  const x0 = 1.9, W = 10.6, m = (y, mo) => x0 + W * (((y - 2021) * 12 + (mo - 7)) / 43);
  const bar = (row, a, b, color, label, name) => {
    s.addShape(pres.shapes.RECTANGLE, { x: m(...a), y: row, w: m(...b) - m(...a), h: 0.5, fill: { color }, line: { color: "FFFFFF", width: 1 }, objectName: name });
    txt(s, label, { x: m(...a), y: row, w: m(...b) - m(...a), h: 0.5, fontSize: 12, color: "FFFFFF", bold: true, align: "center", valign: "middle" });
  };
  txt(s, "Avrupa", { x: 0.6, y: 1.55, w: 1.2, h: 0.5, fontSize: 14, bold: true, color: HEX.grey, valign: "middle" });
  txt(s, "Anadolu", { x: 0.6, y: 2.25, w: 1.2, h: 0.5, fontSize: 14, bold: true, color: HEX.grey, valign: "middle" });
  bar(1.55, [2021, 7], [2024, 4], HEX.grey, "ön eğitim (B)", "on_egitim");
  bar(1.55, [2024, 4], [2024, 7], "A9B8C8", "erken dur.", "kaynak_dogrulama");
  bar(2.25, [2023, 7], [2024, 7], HEX.navy, "eğitim", "egitim");
  bar(2.25, [2024, 7], [2024, 10], HEX.teal, "doğr.", "dogrulama");
  bar(2.25, [2024, 10], [2025, 2], HEX.amber, "test (bir kez)", "test");
  [[2022, 1], [2023, 1], [2024, 1], [2025, 1]].forEach(([y, mo]) =>
    txt(s, String(y), { x: m(y, mo) - 0.4, y: 2.85, w: 0.8, h: 0.3, fontSize: 12, color: HEX.grey, align: "center" }));
  const items = [
    ["Yaka ayrımı", "Boğaz hattı + 1 hücrelik tampon; kaynak ve hedef hücreler kesişmez (assert)"],
    ["Normalleştirme", "Yalnızca eğitim döneminden; B modeli kaynak verinin istatistiklerini kullanır"],
    ["Pencere filtresi", "3 hedef saat dolu, 12 girdi saatinin en az 9’u dolu (≥ %10 hücre gözlenmiş)"],
    ["Kayıp", "Maskeli L1: yalnızca gözlenen hücreler; girdi: hız, log araç sayısı, maske, saat, tatil"],
  ];
  items.forEach(([h, b], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 3.55 + Math.floor(i / 2) * 1.6;
    card(s, x, y, 5.95, 1.35, HEX.light, "kart_" + i);
    txt(s, h, { x: x + 0.3, y: y + 0.18, w: 5.4, h: 0.4, fontSize: 17, bold: true, color: HEX.navy });
    txt(s, b, { x: x + 0.3, y: y + 0.6, w: 5.4, h: 0.65, fontSize: 14 });
  });
}

// 4 ---------------------------------------------------------------- modeller
{
  const s = slide("ICERIK", "Aynı ConvLSTM, iki eğitim yolu",
    "Her iki model de aynı mimariyi kullanıyor. Girdi 12 saatlik, altı kanallı bir harita dizisi. Önce bir evrişim katmanı kanalları 16'ya çıkarıyor, sonra gizli boyutu 64 olan iki ConvLSTM hücresi zamanı işliyor, en sonda bir evrişim başlığı üç ufuk için hız haritası üretiyor. Toplam yaklaşık 518 bin parametre. " +
    "A modeli rastgele ağırlıklarla başlıyor ve yalnızca Anadolu verisiyle 20 epoch eğitiliyor. " +
    "B modeli önce Avrupa yakasında, iki buçuk yıllık veride beş epoch ön eğitim görüyor. Sonra başlık sıfırlanıyor. B1 aşamasında gövde donuk, yalnızca 37 bin parametrelik başlık beş epoch eğitiliyor. B2 aşamasında tüm ağ açılıyor ve 15 epoch daha eğitiliyor; gövdeye on kat küçük öğrenme oranı veriyorum ki ön eğitimde öğrenilenler hemen bozulmasın. " +
    "Adil karşılaştırma için hedef veride A ve B'nin toplam bütçesi aynı: 20 epoch. Her model üç tohumla eğitildi ve sonuçları ortalama artı eksi standart sapma olarak veriyorum.");
  const steps = [["Girdi", "12 sa × 6 kanal\n64 × 40"], ["Stem", "Conv 3×3\n6 → 16"], ["ConvLSTM × 2", "gizli 64\n(gövde)"], ["Başlık", "Conv → 3 ufuk\n37.123 param."], ["Çıktı", "1–3 sa sonra\nhız haritası"]];
  steps.forEach(([h, b], i) => {
    const x = 0.6 + i * 2.5;
    card(s, x, 1.45, 2.15, 1.35, i === 2 ? HEX.navy : i === 3 ? HEX.amber : HEX.light, "blok_" + i);
    const fc = i === 2 || i === 3 ? "FFFFFF" : HEX.navy;
    txt(s, h, { x: x + 0.1, y: 1.55, w: 1.95, h: 0.4, fontSize: 16, bold: true, color: fc, align: "center" });
    txt(s, b, { x: x + 0.1, y: 1.95, w: 1.95, h: 0.75, fontSize: 13, color: fc, align: "center" });
    if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.18, y: 1.98, w: 0.3, h: 0.3, fill: { color: HEX.grey }, line: { color: HEX.grey }, objectName: "ok_" + i });
  });
  txt(s, "Toplam 517.747 parametre · Adam · ReduceLROnPlateau · erken durdurma (doğrulama MAE) · 3 tohum", { x: 0.6, y: 2.95, w: 12, h: 0.35, fontSize: 13, color: HEX.grey });
  card(s, 0.6, 3.55, 5.0, 2.65, HEX.light, "kart_A");
  txt(s, "A · sıfırdan", { x: 0.9, y: 3.75, w: 4.4, h: 0.45, fontSize: 20, bold: true, color: HEX.navy });
  bullets(s, ["Rastgele ağırlıklar", "Yalnızca Anadolu eğitim verisi", "20 epoch, öğrenme oranı 1e-3", "Ayar: 3 × 3 ızgara araması (doğrulamada)"], { x: 0.9, y: 4.35, w: 4.5, h: 2.2 });
  card(s, 5.9, 3.55, 6.85, 2.65, "FBEFE2", "kart_B");
  txt(s, "B · aktarım öğrenmesi", { x: 6.2, y: 3.75, w: 6.3, h: 0.45, fontSize: 20, bold: true, color: HEX.amber });
  bullets(s, [
    "Ön eğitim: Avrupa yakası, Tem 2021 – Mar 2024, 5 epoch",
    "B1: gövde donuk, yeni başlık 5 epoch (37 bin param.)",
    "B2: tüm ağ 15 epoch; gövde 1e-4, başlık 1e-3",
    "Hedef bütçe A ile aynı: 5 + 15 = 20 epoch",
  ], { x: 6.2, y: 4.35, w: 6.3, h: 2.2 });
}

// 5 ---------------------------------------------------------------- temel modeller ve arama
{
  const s = slide("ICERIK", "Temel modeller ve doğrulamada ayar seçimi",
    "Karşılaştırmanın anlamlı olması için önce basit temel modeller kurdum. En güçlüsü mevsimsel naive: bir hafta önceki aynı saatin hızını tahmin olarak veriyor ve doğrulamada 4,16 kilometre ortalama mutlak hata yapıyor. Ek olarak hücre bazında küçük bir MLP ve uzamsal karşılaştırma için bir U-Net de eğittim. " +
    "A modelinin ayarları için öğrenme oranı ve gizli kanal sayısı üzerinde üçe üç ızgara araması yaptım; dokuz çalıştırma, tohum sıfır, en fazla 12 epoch. Tablodaki değerler doğrulama MAE'si. En iyisi öğrenme oranı 1e-3 ve gizli boyut 64 oldu; dokuz ayarın hepsi mevsimsel naive'i geçti. " +
    "Bu seçimlerin hiçbirinde test kümesini kullanmadım; test yalnızca en sonda bir kez açıldı.");
  const base = [["Son değer", "5,50"], ["Ridge regresyon", "5,27"], ["Mevsimsel naive (t − 1 hafta)", "4,16"], ["Hücre bazında MLP", "4,08"], ["U-Net (ek)", "3,28"]];
  txt(s, "Temel modeller · doğrulama MAE (km/sa)", { x: 0.6, y: 1.45, w: 5.6, h: 0.4, fontSize: 17, bold: true, color: HEX.navy });
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy } } });
  s.addTable([[hdr("Model"), hdr("MAE")]].concat(base.map(([a, b], i) => [
    { text: a, options: { fill: { color: i === 2 ? "FBEFE2" : "FFFFFF" }, bold: i === 2 } },
    { text: b, options: { align: "right", fill: { color: i === 2 ? "FBEFE2" : "FFFFFF" }, bold: i === 2 } }])),
    { x: 0.6, y: 2.0, w: 5.6, colW: [4.3, 1.3], fontSize: 15, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.5 });
  txt(s, "A için arama: öğrenme oranı × gizli kanal (doğrulama MAE)", { x: 6.9, y: 1.45, w: 5.9, h: 0.4, fontSize: 17, bold: true, color: HEX.navy });
  const grid = [["3e-4", "3,949", "3,655", "3,521"], ["1e-3", "3,685", "3,601", "3,433"], ["3e-3", "3,706", "3,479", "3,562"]];
  s.addTable([[hdr("lr \\ gizli"), hdr("16"), hdr("32"), hdr("64")]].concat(grid.map((r) => r.map((v, j) => {
    const best = v === "3,433";
    return { text: v, options: { align: j ? "center" : "left", bold: best || j === 0, color: best ? "FFFFFF" : HEX.ink, fill: { color: best ? HEX.teal : "FFFFFF" } } };
  }))), { x: 6.9, y: 2.0, w: 5.8, colW: [1.6, 1.4, 1.4, 1.4], fontSize: 15, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.5 });
  card(s, 6.9, 4.35, 5.8, 1.55, HEX.light, "secim");
  txt(s, "Seçilen: lr 1e-3, gizli 64 → 3 tohum × 20 epoch: doğrulama MAE 3,33 ± 0,01", { x: 7.2, y: 4.55, w: 5.3, h: 1.2, fontSize: 16, color: HEX.navy, bold: true, valign: "middle" });
  txt(s, "Tüm seçimler yalnızca doğrulama kümesiyle yapıldı; test kümesi en sonda bir kez kullanıldı.", { x: 0.6, y: 5.3, w: 5.6, h: 0.8, fontSize: 14, color: HEX.grey, italic: true });
}

// 6 ---------------------------------------------------------------- öğrenme eğrileri
section("Sonuçlar");
{
  const s = slide("ICERIK", "Öğrenme eğrileri: aşırı öğrenme yok, B2 hızla yetişiyor",
    "Solda kayıp, sağda doğrulama MAE'si var; çizgiler üç tohumun ortalaması, gölge standart sapma. " +
    "Doğrulama kaybı eğitim kaybının altında kalıyor ve son epoch'lara kadar düşmeye devam ediyor; yani aşırı öğrenme yok, hatta modeller bütçe sınırında hafifçe eksik öğrenmiş. Erken durdurma çoğunlukla 18 ile 20. epoch'u seçti. B'nin kaybı farklı bir ölçekte, bu yüzden asıl karşılaştırma sağdaki MAE. " +
    "Sağda turuncu B eğrisinin ilk beş epoch'ta, yani yalnızca başlık eğitilirken A'nın gerisinde kaldığını görüyorsunuz. Noktalı çizgide gövde açılınca hızla yetişiyor ve 20. epoch'ta A ile aynı yerde, yaklaşık 3,33'te bitiyor. Her iki model de ikinci epoch'tan itibaren mevsimsel naive'in altında.");
  s.addImage({ path: path.join(OUT, "egriler.png"), x: 0.6, y: 1.35, w: 12.1, h: 12.1 * 919 / 2400, altText: "A ve B için kayıp ve doğrulama MAE eğrileri" });
  txt(s, "B’nin kaybı kaynak normalleştirmesiyle ölçülür; modeller arası karşılaştırma için sağdaki MAE (km/sa) kullanılır.", { x: 0.6, y: 6.15, w: 12.1, h: 0.5, fontSize: 14, color: HEX.grey, italic: true });
}

// 7 ---------------------------------------------------------------- test karşılaştırması
{
  const s = slide("ICERIK", "Test sonuçları: tam veride B2 ≈ A",
    "Şimdi test kümesi, yani Ekim 2024 ile Ocak 2025 arası; bu küme yalnızca bir kez kullanıldı. " +
    "Grafikte üç tohumun ortalama test MAE'si var. Mevsimsel naive 4,48. ConvLSTM A 3,51 ile bunu yaklaşık yüzde 22 geçiyor. B2 3,49, yani A'dan yalnızca 0,03 daha iyi; bu fark tohumlar arasındaki standart sapmanın içinde, dolayısıyla anlamlı saymıyorum. Yalnızca başlığı eğitilen B1 ise 3,95 ile açıkça geride: Avrupa'da öğrenilen gövde, uyarlanmadan Anadolu'ya yetmiyor. " +
    "İlginç bir sonuç da U-Net'in 3,45 ile en iyi model olması; üstelik yaklaşık sekiz kat daha hızlı eğitiliyor. Test hataları doğrulamadan biraz yüksek, ama mevsimsel naive de benzer biçimde kötüleştiği için bunu Ekim–Ocak döneminin daha değişken trafiğine bağlıyorum. RMSE ve MAPE'de sıralama aynı; sıkışıklık F1'inde de ilk üç U-Net, B2 ve A.");
  const labels = ["Mevsimsel naive", "MLP", "B1 (başlık)", "A (sıfırdan)", "B2 (ince ayar)", "U-Net (ek)"];
  const vals = [4.483, 4.189, 3.946, 3.513, 3.485, 3.449];
  s.addChart(pres.charts.BAR, [{ name: "Test MAE", labels, values: vals }], Object.assign({
    x: 0.6, y: 1.35, w: 7.6, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin",
    chartColors: ["A9B8C8", "A9B8C8", "E8B98A", HEX.navy, HEX.amber, HEX.teal],
    varyColors: true,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", dataLabelFontSize: 13, dataLabelColor: HEX.ink,
    valAxisMinVal: 3.0, valAxisMaxVal: 4.8, valAxisMajorUnit: 0.3, valAxisLabelFormatCode: "0.0",
    valGridLine: { color: "E3E8ED", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Test MAE (km/sa, 3 tohum ort.; eksen 3,0’dan başlar)", titleFontSize: 14, titleColor: HEX.grey,
  }, CHART_TXT));
  stat(s, 8.8, 1.5, "%22", "A’nın mevsimsel naive’den daha düşük test MAE’si", HEX.navy);
  stat(s, 8.8, 3.1, "0,03", "B2’nin A’ya üstünlüğü — tohum SS’si (~0,03) içinde", HEX.amber);
  stat(s, 8.8, 4.7, "3,45", "U-Net: en düşük MAE, ~8 kat hızlı eğitim", HEX.teal);
}

// 8 ---------------------------------------------------------------- veri miktarı
{
  const s = slide("ICERIK", "Hedef veri azaldıkça aktarım öğrenmesi kazanıyor",
    "Araştırma sorusunun ikinci yarısı için aynı deneyi eğitim verisinin yüzde 10'u ve yüzde 25'iyle tekrarladım; kısıtlı veri dönemi doğrulamaya en yakın aylardan alındı, doğrulama ve test kümeleri aynı kaldı. " +
    "Grafik test MAE'sini gösteriyor. Tam veride iki çizgi neredeyse üst üste. Veri azaldıkça A hızla kötüleşiyor: yüzde 10'da 4,16. B2 ise 3,90'da kalıyor. Fark yüzde 25'te 0,10, yüzde 10'da 0,25 kilometre ve her üç tohumda da aynı yönde; standart sapmanın birkaç katı. " +
    "Yani ön eğitim bir tür veri yerine geçiyor: Anadolu'da yalnızca bir aylık veri olsa, Avrupa'da öğrenilen trafik dinamikleri belirgin bir kazanç sağlıyor; bir yıllık veri olduğunda ise model bunları kendisi öğrenebiliyor.");
  s.addChart(pres.charts.LINE, [
    { name: "A (sıfırdan)", labels: ["%10", "%25", "%100"], values: [4.155, 3.788, 3.513] },
    { name: "B2 (ön eğitim + ince ayar)", labels: ["%10", "%25", "%100"], values: [3.904, 3.685, 3.485] },
  ], Object.assign({
    x: 0.6, y: 1.35, w: 7.6, h: 5.3, chartColors: [HEX.navy, HEX.amber], lineSize: 3, lineDataSymbol: "circle", lineDataSymbolSize: 9,
    showValue: false,
    valAxisMinVal: 3.3, valAxisMaxVal: 4.3, valAxisMajorUnit: 0.2, valAxisLabelFormatCode: "0.0",
    valGridLine: { color: "E3E8ED", size: 0.75 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 13, legendColor: HEX.ink,
    showTitle: true, title: "Test MAE (km/sa) — hedef eğitim verisi oranına göre", titleFontSize: 14, titleColor: HEX.grey,
    showCatAxisTitle: true, catAxisTitle: "Anadolu eğitim verisinin kullanılan kısmı", catAxisTitleFontSize: 13, catAxisTitleColor: HEX.grey,
  }, CHART_TXT));
  stat(s, 8.8, 1.5, "−0,25", "%10 veride B2 − A (test MAE, km/sa)", HEX.amber);
  stat(s, 8.8, 3.1, "−0,10", "%25 veride B2 − A", HEX.amber);
  stat(s, 8.8, 4.7, "−0,03", "tam veride — anlamlı değil", HEX.grey);
}

// 9 ---------------------------------------------------------------- hata analizi
{
  const s = slide("ICERIK", "Tipik hatalar: aykırı ölçümler, gece ve akşam zirvesi",
    "Hata analizinde B2'nin tohum sıfır tahminlerine baktım. Üstteki grafik tahmin ile gerçeği karşılaştırıyor; noktalar köşegene yakın, ancak model 120 kilometrenin üstünü hiç tahmin etmiyor ve en düşük hızları biraz yukarı çekiyor; bu, L1 kaybıyla eğitilen bir modelden beklenen bir ortalamaya çekilme. " +
    "En büyük 30 hatanın yarısından fazlası yalnızca iki hücrede toplanıyor ve çoğunda gerçek hız 130 ile 199 kilometre arasında, genellikle gece. Bunlar büyük olasılıkla tek bir aracın yansıdığı aykırı ölçümler; bu hataların 12'si A modelinde de aynı hücre ve saatte var, yani sorun modelde değil veride. " +
    "Sağ alttaki grafikte saate göre hata var: gece iki ile dört arası, araç az ve ölçüm seyrekken, ve akşam altıdaki zirvede hata en yüksek; öğle saatlerinde en düşük.");
  s.addImage({ path: R("fig_pred_true.png"), x: 0.6, y: 1.3, w: 11.0, h: 11.0 * 600 / 1950, altText: "B2 test tahmin–gerçek dağılımı, 1–3 saat ufuk" });
  bullets(s, [
    "Model 120 km/sa üstünü tahmin etmiyor; uçlar ortalamaya çekiliyor (L1 kaybı)",
    "En büyük 30 hatanın 16’sı 2 hücrede; gerçek hız çoğunlukla 130–199 km/sa → aykırı ölçüm",
    "Bu hataların 12’si A’da da aynı yerde ve saatte: model değil, veri kaynaklı",
  ], { x: 0.6, y: 4.85, w: 7.3, h: 1.9, fontSize: 15 });
  s.addImage({ path: R("fig_mae_by_hour_B2.png"), x: 8.3, y: 4.6, w: 4.4, h: 2.2, altText: "B2 test MAE, günün saatine göre" });
}

// 10 --------------------------------------------------------------- sonuç
section("Sonuç");
{
  const s = slide("KAPAK", "Sonuç: aktarım öğrenmesi, veri azken işe yarıyor",
    "Özetlersem: ConvLSTM, en iyi temel modeli test kümesinde yüzde 22 geçiyor. Avrupa yakasında ön eğitim, Anadolu'da bir yıllık veri varken anlamlı bir kazanç sağlamıyor; ama hedef veri yüzde 10'a indiğinde hatayı 0,25 kilometre azaltıyor. Yalnızca başlığı eğitmek yetmiyor, gövdenin de ince ayarla uyarlanması gerekiyor. " +
    "Sınırlılıklar: tek şehir ve tek veri kaynağı var; ölçümün hangi araçlardan geldiğini bilmiyoruz ve 130 kilometreyi aşan aykırı değerleri temizlemedim. Hava durumu, kaza ve etkinlik bilgisi yok. Hesaplama bütçesi nedeniyle eğitim 20 epoch ve ön eğitim beş epoch ile sınırlı kaldı, ayar araması tek tohumla yapıldı; üç tohum varyansı ancak kabaca ölçüyor. " +
    "Sonraki adımlar hava durumu özellikleri, daha uzun ön eğitim ve U-Net'in iyi sonucu nedeniyle mimari karşılaştırmanın genişletilmesi olabilir. Kod, not defterleri ve rapor GitHub deposunda. Dinlediğiniz için teşekkürler.");
  s.addText([
    { text: "Tam veride B2 ≈ A (fark 0,03 < SS) · %10 veride B2, A’dan 0,25 km/sa iyi", options: { bullet: true, breakLine: true } },
    { text: "Yalnızca başlık (B1) yetmiyor; gövdenin ince ayarı gerekiyor", options: { bullet: true, breakLine: true } },
    { text: "Sınırlılıklar: tek şehir, aykırı ölçümler, hava/kaza bilgisi yok, 20 epoch bütçesi, 3 tohum", options: { bullet: true, breakLine: true } },
    { text: "github.com/kyaydinoglu/FET312-istanbul-trafik", options: { bullet: false, color: "E8B98A" } },
  ], { placeholder: "body", paraSpaceAfter: 8 });
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  await pres.writeFile({ fileName: FILE });
  await applyTheme(FILE, THEME);
  const words = notes.reduce((n, x) => n + x.note.split(/\s+/).length, 0);
  const md = ["# Sunum videosu — konuşma metni", "",
    `FET312 · Group2 · Kadir Yiğit Aydınoğlu (20040301009). Slaytlar: \`${path.basename(FILE)}\`.`,
    `Toplam ~${words} kelime ≈ ${(words / 120).toFixed(1)} dakika (dakikada ~120 kelime). Sınır: 10 dakika.`, "",
    "Kayıt: PowerPoint → Slayt Gösterisi → Kaydet; bitince Dosya → Dışa Aktar → Video (.mp4, 1080p). Dosya 100 MB’ı aşarsa 720p seç.", ""]
    .concat(notes.flatMap((x, i) => [`## ${i + 1}. ${x.title}`, "", x.note, ""]));
  fs.writeFileSync(path.join(OUT, "video_senaryosu.md"), md.join("\n"));
  console.log("yazıldı:", FILE, "kelime:", words);
})();
