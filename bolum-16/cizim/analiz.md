# Bölüm 16 çizim analizi (2026-12-25)

- Yöntem: KALITE=2, 2560x1440, yerel GPU. 66 çekim; süreler ses gelmeden önceki tahmine göre (seslendirme bitince yeniden denetlenecek).
- 1. tur: her çekimden 2 kare. Düzeltilenler: boş görünen yayılım haritası (yerine sınırları aşan benekli masa haritası), kadrajdan taşan iki meydan ve çekirdek sırası, turuncuya kaçan çöl, kesitin altındaki boşluk, yazının arkasında kalan mekanizma ve parçalar, yıkık bina yerine itfaiye aracını gösteren açı, boşalan silah kutusu (artık renkleri seyreliyor).
- 2. tur: düzeltilen 11 çekimden 3'er kare. 3. tur: 2 çekimden 2'şer kare, bitiş kartı ve küçük resimler.
- Parlama: hiçbir denemede 245 üstü piksel oranı %1,5'i geçmedi.
- Yeni modeller: `modeller/uc_bom.py` (1.000 atom ızgarası, üç kutu, iki meydan, tek sıra ve dallanan nötron, dağılan parçalar, yokuş ve bisiklet, BORAX-I kesiti, karavan ve kameralar, çakıl alanı, sandıklar, iki kap, boş kılıflar, ampuller, yayılım haritası, pencere).
- Ölçekli görseller: 1.000 atomda 7, 100 atomda 4 ve 91 turuncu; çakıl alanı 7.800 m² ve futbol sahası 105 × 68 m aynı ölçekte; 10 ampulden 1'i. Sandık tarlası ölçekli değildir.
- Bekleyen: seslendirme, gerçek süreyle yeniden deneme, tam render, son görüntü analizi.
