# Sunum videosu — konuşma metni

FET312 · Group2 · Kadir Yiğit Aydınoğlu (20040301009). Slaytlar: `KadirYigitAydinoglu_20040301009_Group2_FET312_Presentation.pptx`.
Konuşma metni 838 kelime. Dakikada 110 kelimeyle yaklaşık 7.6 dakika. Süre sınırı 10 dakika.

Kayıt: PowerPoint → Slayt Gösterisi → Kaydet; bitince Dosya → Dışa Aktar → Video (.mp4, 1080p). Dosya 100 MB’ı aşarsa 720p seç.

## 1. Anadolu yakasında trafik hızını tahmin etmek: sıfırdan mı, aktarım öğrenmesiyle mi?

Merhaba, ben Kadir Yiğit Aydınoğlu. Öğrenci numaram 20040301009. Group2 adıyla bireysel hazırladığım projede İstanbul trafiğini inceledim. Diyelim ki Anadolu yakasında akşam altıdaki trafik hızını tahmin edeceğiz. Avrupa yakasında daha önce gördüğümüz trafik örüntüleri bu tahmini iyileştirir mi? Bunu ölçmek için aynı ağı iki farklı şekilde eğittim.

## 2. Soru: Avrupa yakasında öğrenilen bilgi Anadolu’ya taşınır mı?

Araştırma sorum şu: Avrupa yakasında önceden eğitilmiş bir ConvLSTM, Anadolu yakasında sonraki bir ila üç saatin hız haritasını, yalnızca Anadolu verisiyle sıfırdan eğitilen aynı modelden daha düşük hatayla tahmin eder mi? Ve hedef veri azaldığında bu fark büyür mü? Veri, İstanbul Büyükşehir Belediyesi'nin açık veri portalındaki saatlik trafik yoğunluk veri seti. Bunu bir görüntü dizisine çevirdim: Anadolu yakası 64'e 40'lık bir ızgara ve 803 dolu hücre. Model son 12 saatin haritalarını görüyor, sonraki üç saatin hız haritasını üretiyor. Haritalarda gece üçte yolların açık, sabah sekizde ve akşam altıda ise merkezde hızların 20 kilometrenin altına düştüğünü görüyorsunuz.

## 3. Veri hazırlama: zamana göre bölünme, sızıntı yok

Veri hazırlamada en önemli karar bölünmenin zamana göre yapılması. Anadolu yakasında Temmuz 2023'ten Haziran 2024'e kadar bir yıl eğitim, sonraki üç ay doğrulama, Ekim 2024'ten Ocak 2025'e kadar da test. Avrupa yakasındaki ön eğitim verisi Temmuz 2021'de başlıyor ve Anadolu'nun doğrulama dönemi başlamadan bitiyor; yani ön eğitim test dönemini hiç görmüyor. İki yakayı Boğaz hattına göre ayırdım ve aradaki bir hücrelik şeridi atadım; kodda kaynak ve hedef hücrelerin kesişmediğini assert ile sınıyorum. Normalleştirme istatistikleri yalnızca eğitim döneminden hesaplanıyor. Kayıp, yalnızca gözlenen hücrelerde hesaplanan maskeli L1.

## 4. Aynı ConvLSTM, iki eğitim yolu

Her iki model de aynı mimariyi kullanıyor. Girdi 12 saatlik, altı kanallı bir harita dizisi. Önce bir evrişim katmanı kanalları 16'ya çıkarıyor, sonra gizli boyutu 64 olan iki ConvLSTM hücresi zamanı işliyor, en sonda bir evrişim başlığı üç ufuk için hız haritası üretiyor. Toplam yaklaşık 518 bin parametre. A modeli rastgele ağırlıklarla başlıyor ve yalnızca Anadolu verisiyle 20 epoch eğitiliyor. B modeli önce Avrupa yakasında, iki buçuk yıllık veride beş epoch ön eğitim görüyor. Sonra başlık sıfırlanıyor ve aynı başlangıç noktasından üç senaryo deniyorum. B1'de gövde donuk, yalnızca 37 bin parametrelik yeni başlık beş epoch eğitiliyor. B2 ve B3, B1'in ağırlıklarından devam ediyor ve 15 epoch daha eğitiliyor: B2'de yalnızca son ConvLSTM bloğu ve başlık açık, 332 bin parametre; B3'te ise tüm ağ açık. Gövdeye on kat küçük öğrenme oranı veriyorum ki ön eğitimde öğrenilenler hemen bozulmasın. Adil karşılaştırma için hedef veride A ve B'nin toplam bütçesi aynı: 20 epoch. Her model üç tohumla eğitildi ve sonuçları ortalama artı eksi standart sapma olarak veriyorum.

## 5. Temel modeller ve doğrulamada ayar seçimi

İlk karşılaştırmam çok basit bir tahminle. Geçen hafta bugün, aynı saatte hız neyse onu kullanıyorum. Bu yöntem doğrulamada yaklaşık 4,16 kilometre/saat hata verdi. Son değeri taşımaktan ve doğrusal regresyondan daha iyi. Sağdaki tabloda üç öğrenme oranı ve üç kanal sayısıyla yaptığım dokuz denemeyi görüyorsunuz. En düşük doğrulama hatasını 64 kanal ve binde bir öğrenme oranıyla aldım. Bu ayarı üç farklı tohumla yeniden eğittim. Kısmi ince ayarı ilk testlerden sonra ekledim ve yalnızca bu yeni modeli ayrıca test ettim.

## 6. Öğrenme eğrileri: aşırı öğrenme yok, B3 A’ya yetişiyor

Her model için eğitim ve doğrulama kaybı ayrı panelde, sağ altta da ana ölçüt olan doğrulama MAE'si var; çizgiler üç tohumun ortalaması, gölge standart sapma. Hiçbir modelde aşırı öğrenme yok: doğrulama kaybı eğitim kaybının altında kalıyor ve aradaki fark açılmıyor. MAE grafiğinde yeşil B1 ilk beş epoch'ta A'nın gerisinde ve 3,83'te kalıyor. Gövde açılınca B3 hızla yetişiyor ve A ile aynı yerde, yaklaşık 3,34'te bitiyor. Yalnızca son bloğu açan B2 ise 3,41'de, ikisinin biraz gerisinde kalıyor.

## 7. Test sonuçları: B3 ≈ A, B2 ve B1 geride

Grafikte kısa çubuk daha düşük hata demek. Sıfırdan eğittiğim A modeli 3,51 ile haftalık tahmine göre hatayı yaklaşık yüzde 22 azalttı. B3 ise 3,49’a indi. Yuvarlamadan önce fark 0,028 kilometre/saat. Bu, üç eğitim arasında gördüğüm değişime yakın. O yüzden tam veride aktarımın belirgin bir üstünlüğü olduğunu söyleyemiyorum. Yalnızca başlığı eğitince hata 3,95’e, son bloğu da açınca 3,54’e geliyor. Ek karşılaştırma için eğittiğim U-Net, 3,45 ile en düşük hatayı verdi.

## 8. Hedef veri azaldıkça aktarım öğrenmesi kazanıyor

Peki, elimde daha az eğitim örneği olsaydı ne değişirdi? Grafiği sağdan sola okuyalım. Önce tüm pencereleri, sonra son dörtte birini, en son da son yüzde onunu kullandım. İki çizgi arasındaki fark 0,028’den 0,103’e ve ardından 0,251 kilometre/saate çıkıyor. Son iki deneyde üç tohumun üçünde de B3 daha iyi. Burada hücre seçimiyle A’nın normalizasyonu yine bütün eğitim yılına dayanıyor. Ayrıca son pencereleri aldığım için mevsim de değişiyor. Bu yüzden farkın tamamını veri miktarına bağlayamam.

## 9. Tipik hatalar: aykırı ölçümler, gece ve akşam zirvesi

Soldaki grafiklerde üst sıra A, alt sıra B3. Nokta köşegenden uzaklaştıkça hata büyüyor. İki model de çok düşük hızları yüksek tahmin etme eğiliminde. Tohum sıfır için her modelin en büyük 30 hatasını karşılaştırdım. Hücre, saat ve tahmin ufkunu birlikte sayınca 27 kayıt ortak. Aynı hücre ve saat için farklı ufukları birleştirince 12 ortak olay kalıyor. B3’ün en büyük 30 hatasından 16’sı iki hücrede toplanıyor. Ölçümlerin doğru olup olmadığını elimdeki veriden ayıramıyorum. Sağdaki grafikte hatanın gece iki ile dört arasında ve akşam altıda yükseldiğini görebilirsiniz.

## 10. Sonuç: aktarım öğrenmesi, veri azken işe yarıyor

Başta sorduğum soruya dönersem, bir yıllık eğitim verisiyle Avrupa yakasındaki ön eğitimin katkısı küçük kaldı. Daha az pencereyle eğittiğimde ise tam ince ayarın avantajı arttı. Bu sonucu başka bir şehirde ve farklı mevsimlerden seçilmiş eşit sayıda pencereyle sınamak isterdim. U-Net’in daha kısa sürede daha düşük hata vermesi de önemli. Bir sonraki deneyde onu da aynı aktarım koşullarında karşılaştırırdım. Kod ve sonuçlar ekrandaki GitHub adresinde. Dinlediğiniz için teşekkürler.
