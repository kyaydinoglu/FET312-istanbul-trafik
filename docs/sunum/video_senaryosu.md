# Sunum videosu — konuşma metni

FET312 · Group2 · Kadir Yiğit Aydınoğlu (20040301009). Slaytlar: `KadirYigitAydinoglu_20040301009_Group2_FET312_Presentation.pptx`.
Toplam ~1170 kelime ≈ 9.8 dakika (dakikada ~120 kelime). Sınır: 10 dakika.

Kayıt: PowerPoint → Slayt Gösterisi → Kaydet; bitince Dosya → Dışa Aktar → Video (.mp4, 1080p). Dosya 100 MB’ı aşarsa 720p seç.

## 1. Anadolu yakasında trafik hızını tahmin etmek: sıfırdan mı, aktarım öğrenmesiyle mi?

Merhaba, ben Kadir Yiğit Aydınoğlu, öğrenci numaram 20040301009. Bu, FET312 Derin Öğrenme dersi için bireysel olarak hazırladığım final projesinin sunumu; grup adım Group2. Projede İstanbul'un saatlik trafik verisiyle Anadolu yakasında bir sonraki bir ila üç saatin ortalama hız haritasını tahmin ediyorum. Aynı ConvLSTM modelini iki kez eğittim: bir kez sıfırdan, bir kez de Avrupa yakasında önceden eğitip Anadolu'ya aktararak. Yaklaşık dokuz dakikada soruyu, veriyi, modelleri, sonuçları ve sınırlılıkları anlatacağım.

## 2. Soru: Avrupa yakasında öğrenilen bilgi Anadolu’ya taşınır mı?

Araştırma sorum şu: Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki bir ila üç saatin hız haritasını, yalnızca Anadolu verisiyle sıfırdan eğitilen aynı modelden daha düşük hatayla tahmin eder mi? Ve hedef veri azaldığında bu fark büyür mü? Veri, İstanbul Büyükşehir Belediyesi'nin açık veri portalındaki saatlik trafik yoğunluk veri seti. Her satır bir geohash hücresi ve bir saat için ortalama hız ve araç sayısı veriyor. Bunu bir görüntü dizisine çevirdim: Anadolu yakası 64'e 40'lık bir ızgara ve 803 dolu hücre. Model son 12 saatin haritalarını görüyor, sonraki üç saatin hız haritasını üretiyor. Haritalarda gece üçte yolların açık, sabah sekizde ve akşam altıda ise merkezde hızların 20 kilometrenin altına düştüğünü görüyorsunuz.

## 3. Veri hazırlama: zamana göre bölünme, sızıntı yok

Veri hazırlamada en önemli karar bölünmenin zamana göre yapılması. Anadolu yakasında Temmuz 2023'ten Haziran 2024'e kadar bir yıl eğitim, sonraki üç ay doğrulama, Ekim 2024'ten Ocak 2025'e kadar da test. Avrupa yakasındaki ön eğitim verisi Temmuz 2021'de başlıyor ve Anadolu'nun doğrulama dönemi başlamadan bitiyor; yani ön eğitim test dönemini hiç görmüyor. İki yakayı Boğaz hattına göre ayırdım ve aradaki bir hücrelik şeridi atadım; kodda kaynak ve hedef hücrelerin kesişmediğini assert ile sınıyorum. Normalleştirme istatistikleri yalnızca eğitim döneminden hesaplanıyor. Ayrıca şehrin neredeyse boş olduğu saatler var; hedef saatleri dolu olmayan ve girdi saatlerinin dörtte birinden fazlası eksik olan pencereleri dışarıda bıraktım. Kayıp, yalnızca gözlenen hücrelerde hesaplanan maskeli L1.

## 4. Aynı ConvLSTM, iki eğitim yolu

Her iki model de aynı mimariyi kullanıyor. Girdi 12 saatlik, altı kanallı bir harita dizisi. Önce bir evrişim katmanı kanalları 16'ya çıkarıyor, sonra gizli boyutu 64 olan iki ConvLSTM hücresi zamanı işliyor, en sonda bir evrişim başlığı üç ufuk için hız haritası üretiyor. Toplam yaklaşık 518 bin parametre. A modeli rastgele ağırlıklarla başlıyor ve yalnızca Anadolu verisiyle 20 epoch eğitiliyor. B modeli önce Avrupa yakasında, iki buçuk yıllık veride beş epoch ön eğitim görüyor. Sonra başlık sıfırlanıyor ve aynı başlangıç noktasından üç senaryo deniyorum. B1'de gövde donuk, yalnızca 37 bin parametrelik yeni başlık beş epoch eğitiliyor. B2 ve B3, B1'in ağırlıklarından devam ediyor ve 15 epoch daha eğitiliyor: B2'de yalnızca son ConvLSTM bloğu ve başlık açık, 332 bin parametre; B3'te ise tüm ağ açık. Gövdeye on kat küçük öğrenme oranı veriyorum ki ön eğitimde öğrenilenler hemen bozulmasın. Adil karşılaştırma için hedef veride A ve B'nin toplam bütçesi aynı: 20 epoch. Her model üç tohumla eğitildi ve sonuçları ortalama artı eksi standart sapma olarak veriyorum.

## 5. Temel modeller ve doğrulamada ayar seçimi

Karşılaştırmanın anlamlı olması için önce basit temel modeller kurdum. En güçlüsü mevsimsel naive: bir hafta önceki aynı saatin hızını tahmin olarak veriyor ve doğrulamada 4,16 kilometre ortalama mutlak hata yapıyor. Ek olarak hücre bazında küçük bir MLP ve uzamsal karşılaştırma için bir U-Net de eğittim. A modelinin ayarları için öğrenme oranı ve gizli kanal sayısı üzerinde üçe üç ızgara araması yaptım; dokuz çalıştırma, tohum sıfır, en fazla 12 epoch. Tablodaki değerler doğrulama MAE'si. En iyisi öğrenme oranı 1e-3 ve gizli boyut 64 oldu; dokuz ayarın hepsi mevsimsel naive'i geçti. Bu seçimlerin hiçbirinde test kümesini kullanmadım; test yalnızca en sonda bir kez açıldı.

## 6. Öğrenme eğrileri: aşırı öğrenme yok, B3 A’ya yetişiyor

Her model için eğitim ve doğrulama kaybı ayrı panelde, sağ altta da ana ölçüt olan doğrulama MAE'si var; çizgiler üç tohumun ortalaması, gölge standart sapma. Hiçbir modelde aşırı öğrenme yok: doğrulama kaybı eğitim kaybının altında kalıyor ve aradaki fark açılmıyor. En iyi epoch çoğunlukla 17 ile 20 arası; modeller bütçe sınırında hafifçe eksik öğrenmiş. MAE grafiğinde yeşil B1 ilk beş epoch'ta A'nın gerisinde ve 3,83'te kalıyor. Gövde açılınca B3 hızla yetişiyor ve A ile aynı yerde, yaklaşık 3,34'te bitiyor. Yalnızca son bloğu açan B2 ise 3,41'de, ikisinin biraz gerisinde kalıyor.

## 7. Test sonuçları: B3 ≈ A, B2 ve B1 geride

Şimdi test kümesi, yani Ekim 2024 ile Ocak 2025 arası; bu küme yalnızca bir kez kullanıldı. Grafikte üç tohumun ortalama test MAE'si var. Mevsimsel naive 4,48. ConvLSTM A 3,51 ile bunu yaklaşık yüzde 22 geçiyor. Doğrulamaya göre en iyi B senaryosu tam ince ayar, yani B3: 3,49, A'dan yalnızca 0,03 daha iyi; bu fark tohumlar arasındaki standart sapmanın içinde, dolayısıyla anlamlı saymıyorum. Yalnızca son bloğu açan B2 3,54 ile biraz geride, yalnızca başlığı eğitilen B1 ise 3,95 ile açıkça geride. Yani ağın ne kadarı uyarlanırsa sonuç o kadar iyi: Avrupa'da öğrenilen ilk katmanlar Anadolu'ya olduğu gibi uymuyor. İlginç bir sonuç da U-Net'in 3,45 ile en iyi model olması; üstelik yaklaşık sekiz kat daha hızlı eğitiliyor. Test hataları doğrulamadan biraz yüksek, ama mevsimsel naive de benzer biçimde kötüleştiği için bunu Ekim–Ocak döneminin daha değişken trafiğine bağlıyorum. RMSE ve MAPE'de sıralama aynı; sıkışıklık F1'inde de ilk iki U-Net ve B3.

## 8. Hedef veri azaldıkça aktarım öğrenmesi kazanıyor

Araştırma sorusunun ikinci yarısı için aynı deneyi eğitim verisinin yüzde 10'u ve yüzde 25'iyle tekrarladım; kısıtlı veri dönemi doğrulamaya en yakın aylardan alındı, doğrulama ve test kümeleri aynı kaldı. Grafik test MAE'sini gösteriyor. Tam veride iki çizgi neredeyse üst üste. Veri azaldıkça A hızla kötüleşiyor: yüzde 10'da 4,16. Tam ince ayarlı B3 ise 3,90'da kalıyor. Fark yüzde 25'te 0,10, yüzde 10'da 0,25 kilometre ve her üç tohumda da aynı yönde; standart sapmanın birkaç katı. Yani ön eğitim bir tür veri yerine geçiyor: Anadolu'da yalnızca bir aylık veri olsa, Avrupa'da öğrenilen trafik dinamikleri belirgin bir kazanç sağlıyor; bir yıllık veri olduğunda ise model bunları kendisi öğrenebiliyor.

## 9. Tipik hatalar: aykırı ölçümler, gece ve akşam zirvesi

Hata analizinde en iyi A modelinin ve en iyi B senaryosu B3'ün tohum sıfır tahminlerine baktım. Soldaki grafik tahmin ile gerçeği karşılaştırıyor, üstte A, altta B3; iki model de aynı biçimde yanılıyor: noktalar köşegene yakın, ancak 120 kilometrenin üstü hiç tahmin edilmiyor ve en düşük hızlar biraz yukarı çekiliyor; bu, L1 kaybıyla eğitilen bir modelden beklenen bir ortalamaya çekilme. En büyük 30 hatanın yarısından fazlası yalnızca iki hücrede toplanıyor ve çoğunda gerçek hız 130 ile 199 kilometre arasında, genellikle gece. Bunlar büyük olasılıkla tek bir aracın yansıdığı aykırı ölçümler; bu hataların 12'si A modelinde de aynı hücre ve saatte var, yani sorun modelde değil veride. Sağ alttaki grafikte saate göre hata var: gece iki ile dört arası, araç az ve ölçüm seyrekken, ve akşam altıdaki zirvede hata en yüksek; öğle saatlerinde en düşük. B3 akşam saatlerinde A'dan biraz daha iyi.

## 10. Sonuç: aktarım öğrenmesi, veri azken işe yarıyor

Özetlersem: ConvLSTM, en iyi temel modeli test kümesinde yüzde 22 geçiyor. Avrupa yakasında ön eğitim, Anadolu'da bir yıllık veri varken anlamlı bir kazanç sağlamıyor; ama hedef veri yüzde 10'a indiğinde hatayı 0,25 kilometre azaltıyor. Üç senaryonun en iyisi tam ince ayar; yalnızca başlığı ya da yalnızca son bloğu eğitmek yetmiyor, gövdenin tamamının uyarlanması gerekiyor. Sınırlılıklar: tek şehir ve tek veri kaynağı var; ölçümün hangi araçlardan geldiğini bilmiyoruz ve 130 kilometreyi aşan aykırı değerleri temizlemedim. Hava durumu, kaza ve etkinlik bilgisi yok. Hesaplama bütçesi nedeniyle eğitim 20 epoch ve ön eğitim beş epoch ile sınırlı kaldı, ayar araması tek tohumla yapıldı; üç tohum varyansı ancak kabaca ölçüyor. Sonraki adımlar hava durumu özellikleri, daha uzun ön eğitim ve U-Net'in iyi sonucu nedeniyle mimari karşılaştırmanın genişletilmesi olabilir. Kod, not defterleri ve rapor GitHub deposunda. Dinlediğiniz için teşekkürler.
