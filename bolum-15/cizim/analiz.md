# Bölüm 15 çizim analizi (2026-12-25)

- Yöntem: KALITE=2, 2560x1440, yerel GPU. 89 çekim; süreler ses gelmeden önceki tahmine göre (seslendirme bitince yeniden denetlenecek).
- 1. tur: her çekimden 2 kare. Düzeltilenler: Çernobil açısı, küp yığınının boş açılışı ve üst üste binen sayılar, ip cambazının kadrajı, atık tankını örten su, erken biten tank patlaması, iz haritası, boş kalan sınır sahnesi, sekizinci basamak, etiket çakışmaları, ölçüm yapan görevlinin yönü.
- 2. tur: düzeltilen 15 çekimden 3'er kare. 3. tur: 4 çekimden 2'şer kare ve bitiş kartı.
- Parlama: hiçbir denemede 245 üstü piksel oranı %1,5'i geçmedi.
- Yeni modeller: `modeller/uc_olc.py` (basamak merdiveni, deprem kaydedici, küp yığınları, kontrol çubuğu denemesi, elektronik kart, hendek, hurdalık, üç soru kaideleri, ip cambazı, klinik, mavi toz, yakıt tesisi tankı, grafit reaktör, atık tankı, sınır sütunları, kavanozlar, yakıt tabletleri).
- Ölçekli görseller: küpler 1 cm kenarlı ve sayıları birebir (1 … 1.000.000); Çernobil sütunu sınırın 32,3 katı, Fukuşima sütunu Çernobil'in onda biri.
- Bekleyen: seslendirme, gerçek süreyle yeniden deneme, tam render, son görüntü analizi.
