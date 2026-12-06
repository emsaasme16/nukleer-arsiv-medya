# Bölüm 4 · Görsel analiz (still kareler, KALITE=2, 2560×1440)

Her sahneden 7 kare (sahne süresinin %4, 19, 34, 50, 66, 81, 96'sı) ve ek kontrol kareleri çizildi, 2×2 tabakalarla incelendi; parlama otomatik ölçüldü (≥ 245 piksel oranı; en yüksek %0,64, sınır %2).

## Tur 1 · bulunan → düzeltilen
- Masa turuncu ve düz → koyu ceviz rengi, belirgin damar (ahşap deseni ölçeği).
- Yüksükte gövdeden taşan halkalar → halkalar kaldırıldı; gümüş renk, çukur deseni, alt kenar bileziği.
- Açık ocak sise gömülü, rampa üçgen lekeler → sis azaltıldı, basamaklarda renkli kaya bantları, kenardan tabana 2,3 turluk spiral rampa; kamyonlar rampada iniyor/çıkıyor; kamera ufuk ve dağlar görünecek açıda.
- Atık havuzu görünmüyordu (set yolu kutusu üstünü kapatmıştı) → ters kesik piramit havuz (plastik astar iç yüzleri), çevresinde boşluklu arazi; zamanla atık → toprak tabakası → su olarak doluyor.
- Çözme tankında kare çözelti yüzeyi tank duvarından taşıyordu → yuvarlak yüzey.
- Yeraltı kesitinde kartlar kuyu kulesini örtüyordu → kartlar sağa alındı, kamera yeniden konumlandı, "cevher katmanı" etiketi kanalın üstünden kaldırıldı.
- UF6 hazne çekiminde hazne kadrajı taşıyordu ve yarı saydam kabin garipti → kamera geri çekildi, kabin yerine ısıtma istasyonu çerçevesi.
- Pres çekiminde aşırı yakın kamera ve bant altında siyah duvar → kamera geri çekildi, bant ayakları ince dikmeler.
- Yakıt demeti çekiminde insan figürü ve sarı direk kadrajı kapatıyordu → direk ve figür kaldırıldı; demetteki parlak bant için ışık azaltıldı.
- U-235 çekirdeğinde nötronlar parlama yüzünden beyaz-turuncu görünüyordu → parlama kaldırıldı (renkler U-238 ile aynı).
- Kamyon tekerleklerinde sarı jant ve kopuk halka → koyu jant, kasa nervürleri, tampon, far, merdiven.
- Ocak çekimindeki üç etiket üst üste biniyordu → aralık artırıldı.
- Ayıklanan pirinç yığınlarının etiketleri tanelerin üstüne biniyordu → etiketler yığınların dışına alındı.
- Özet listesi turuncu masa üstünde → koyu yarı saydam kutu.
- Son su altı çekimi düz kutulara benziyordu → demetlerin hepsi çubuklu, kamera yandan, kostik azaltıldı.

## Kalan (bilinen, yayını engellemeyen)
- Binalar, kamyon ve römork sade geometri (bölüm 2-3'teki santral binalarıyla aynı düzey).
- Kurak arazi sahnelerinde genel ton açık toprak rengi; gökyüzü ve uzak dağlar görünüyor, geniş alan parlaması yok.
- Santrifüj ve UF6 silindiri ölçüleri kaynakta olmadığından tipik oranlarla.

## Son analiz · tam render (2560×1440, 60 fps, 35858 kare, 597,6 sn)
Ölçüm: 2 fps parlama (en yüksek %0,86, 304 s; %2'yi aşan kare yok), ortalama parlaklık sıçramaları (sahne içindekilerin hepsi 0,5-1 sn'lik çekim geçişi; tek karede en büyük fark 3,7/255, sert kesme yok), 5 sn'de bir kare ve 2×2 tabakalar, yazı geçişleri 4 fps ızgarayla.
Ses: -14,1 LUFS, gerçek tepe -1,7 dBFS; ses-görüntü farkı 0,02 sn.

### bulunan → düzeltilen (ilk tam render sonrası, ikinci tam render)
- Yazılar 0,5-1 sn boyunca yarı saydam kalıyordu (okunurluk kuralı) → yazı geçişi keskinleştirildi: yarı saydam aralık ≈ 0,17 sn.
- Adım listesi kutusu 22-28 sn arasında ~2,8 sn boş duruyordu → kutu ilk adım yazısıyla birlikte açılıyor.

### Kalan (bilinen, yayını engellemeyen)
- Özet kutusu ilk satırdan ~0,6 sn önce açılıyor (kısa, bilinçli giriş).
- Binalar, kamyon ve römork sade geometri; kurak arazi sahnelerinde hafif bej ton.
- Santrifüj ve UF6 silindiri oranları kaynakta olmadığından tipik.
- Yavaş çekimlerde (≈270-290 s kamyon, ≈465-480 s tüp) görüntü yalnızca kamera kayması ve değişen yazılarla ilerliyor.