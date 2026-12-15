# Bölüm 6 · Görüntü analizi (still kareler, KALITE=2, 2560×1440)

Tur 1: 38 kare (her sahneden 4-7 kare, kamera hareketlerinin uçları dahil), 4'erli tabakalarla Read ile incelendi. Tur 2: sorunlu 16 kare; tur 3: 4 kare.

## Bulunan → düzeltilen / kalan
- Mutfak: buhar açık renk duvarda görünmüyordu → duvar ve fayans koyu tona alındı, buhar yoğunluğu artırıldı; ardından büyük buhar parçacıklarının yuvarlak kenarları seçildi → parçacık boyu ve saydamlık sonu küçültüldü (düzeltildi).
- Mutfak: ocak plakası tezgâhla z-çakışması yapıp tırtıklı kenar veriyordu → plaka yükseltildi (düzeltildi). Çaydanlıkta iki parlak lekesi → pürüzlülük 0,36 → 0,52 (düzeltildi).
- Yoğuşturucu: tüp demetinin önüne konan ikinci tüp plakası kesitte tüpleri siyah bir levha gibi kapatıyordu (Sahne 4'te tamamen karanlık kare) → kaldırıldı; tüp sayısı 176 → 880/yoğuşturucu (binlerce tüp görünümü) (düzeltildi).
- Yoğuşturucu yakın planı çok yakındı (anlaşılmayan tüp yığını) → kamera geri çekildi (düzeltildi).
- Türbin salonu genel planında ön yarıdaki geniş ızgara zemin kadrajı kaplıyor, alt kattaki yoğuşturucu ve pompaları gizliyordu → kesitte yalnız dar sarı korkuluklu yürüme yolu bırakıldı, alt kat görünür (düzeltildi).
- Dört durak listesi türbinlerin üstüne biniyordu → sağ tarafa taşındı (düzeltildi).
- Jeneratör kesitinde kamera rotora çok yakındı (kadrajın > %60'ı) → geri çekildi, rotor + stator + sargı başları birlikte görünüyor; kesit ön (+z) yarıyı açacak biçimde değiştirildi (düzeltildi).
- Gündüz santral planlarında kulenin beyaz bulutu görünmüyordu → kule tepesine beyaz, hacimli, yavaş dağılan bulut eklendi; bulut sahnesi kamerası kulenin tepesini kadraja alacak biçimde değişti (düzeltildi).
- Doğal çekişli kule kesiti: içteki serpme su ve yükselen hava zor seçiliyordu → damla sayısı ve boyu, ılık hava saydamlığı artırıldı; kamera karşıdan (kesik yüze bakar) konumlandı (kısmen düzeldi: kule yarı kabuk olarak okunuyor, iç akış ince ayrıntı düzeyinde).
- Sahne 5 "üç devre, üç duvar" kutuları: mavi üstünde koyu yazı okunmuyordu → koyu dolgu + beyaz yazı (düzeltildi).
- Sahne 6 şehir planında kamera bir bina duvarına bakıyordu → yol ekseni boyunca bakan kamera (düzeltildi).
- Sahne 6 enerji tablosunda boş kutu 4 sn görünüyordu → kutu ısı değeri söylenirken açılıyor (düzeltildi).

## Kontrol listesi sonucu
- Gerçekçilik: santral ve kuleler çevre doldurma (arazi, ağaç, göl, yollar) ile; türbin salonu kesitli, dönen kanat dizileri, jeneratör rotor/stator; düz mavi Dünya yok; sepya ton yok.
- Konu görüntüyle: buharın kanatları itmesi (parçacıklar kanat dizileri arasında), elektron akışı (stator çubuklarında ışık noktaları), yoğuşma (buhar → damla → hazne), dolaşım suyu, kule içi akış, enerji akışı (reaktör → türbin binası → hat / kule).
- Kamera: tek model kadrajın %60'ını geçmiyor (jeneratör yakın planı düzeltildi).
- Yazılar: parlak zeminde koyu kutu ya da açık kart; geçişte yarı saydamlık ≤ 0,4 sn (keskin()).
- Parlama: tam render sonrası otomatik ölçülür (son analiz).
- Rakamlar kaynaklar.md ile aynı: %20, 5-10 °F ≈ 3-6 °C, 60 m, %33, 3030/1000/2030 MW, %32-33, %36-39, 70'ten fazla, 950-1250 MW.
- Bitiş kartı: "BÖLÜM 7: RADYASYON VE DOZ · YAKINDA", kaynaklar NRC ve IAEA, sağ yarı boş.

## Son analiz (tam render, 2560×1440, 60 fps) — bulunan → düzeltilen / kalan
- Biçim: 2560×1440, 60 fps, 35.431 kare (plan ile aynı), video 590,517 sn / ses 590,520 sn (fark 0,003 sn); ses -14,1 LUFS, tepe -1,9 dBFS.
- Parlama (2 fps, 1.181 kare): ≥245 parlaklıktaki piksel oranı en çok %0,21 (sınır %2). 0,5 sn'de %20'den büyük ortalama parlaklık sıçramalarının hepsi sahne içi çekim geçişleri (1 sn çapraz geçiş: mutfak→santral, gece santrali, alt kat, ısıtıcılar, deniz, şema karartması, verim, şehir, ölçek, mutfak) ve bitiş kartı kararmasına denk geliyor; titreyen parlaklık yok.
- Her 5 sn'de bir kare (119 kare, 30 tabaka) Read ile incelendi:
  - 82-85 sn: dört durak listesinin koyu kutusu sönünce yazılar açık duvar üstünde kalıyordu → yazılar kutuyla birlikte sönüyor (düzeltildi, dilim c005 yeniden çizildi).
  - 265-287 sn: yoğuşturucu yakın planında kameraya yakın buhar parçacıkları bulanık yuvarlak lekeler gibi görünüyordu → bu çekimde buhar parçacıkları kapatıldı, damlalar ve soğutma suyu kaldı (düzeltildi, c016-c017).
  - 397-408 sn ve 466-471 sn: açık gökyüzü üstünde kutusuz beyaz yazı (zayıf kontrast) → koyu kutulu etiket (düzeltildi, c024, c028).
  - 446-449 sn: enerji tablosunun kutusu çubuklar gelmeden boş görünüyordu → çubuklar kutuyla birlikte açılıyor (düzeltildi, c027).
  - 572 sn: bitiş kartı açılırken ayırıcı çizgi saydamlık yerine siyah çiziliyordu (Bölüm 5 kodundan gelen hata) → yarı saydam çizgi (düzeltildi, c034).
  - Kalan: doğal çekişli kule kesiti yarım kabuk olarak okunuyor ama kum saati biçimi kesitte belirgin değil; cebri çekişli kulenin fanları yan açıdan görünmüyor (yalnız fan bacaları). Rakamlar ve yazımlar kaynaklar.md ile aynı; bitiş kartı "BÖLÜM 7: RADYASYON VE DOZ · YAKINDA" doğru.
