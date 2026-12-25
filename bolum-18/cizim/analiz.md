# Bölüm 18 çizim analizi (2026-12-26)

- Yöntem: KALITE=2, 2560x1440, yerel GPU. 65 çekim; süreler ses gelmeden önceki tahmine göre (seslendirme bitince yeniden denetlenecek).
- Model denemesi: 32 modelin tek kareleri. Düzeltilenler: toprak ve kil katmanlarındaki beton derz izleri, depolama sahasının ve maden ocağının kahverengi ufku, ince sondaj kulesi.
- 1. tur: her çekimden 3 kare. Düzeltilenler: uzaktan görünmeyen 300 metrelik ip, ay yüzeyi gibi duran deniz dibi, gövdeyi örten yazı, okunmayan tuz etiketi, hareketsiz kalan kural çekimi (yıl sayacı ve yakınlaşan kamera eklendi), çok kısa son çekim.
- 2. tur: düzeltilen çekimler, bitiş kartı ve iki küçük resim.
- Parlama: %1,5'i geçen kare yok (sınır %2).
- Yeni modeller: `modeller/uc_atk.py`.
- Ölçekli görseller: 1 metre = 1.000 yıl ipi (300 m, 10 m, 30 cm, 8 cm) ve 105 m'lik sahalar; 100 kova (95/4/1); 720 ve 717 küre; 100 x 60 = 6.000 bakır kap; Onkalo kesitinde 1 birim = 20 m. Tuz deposu kesitinin derinliği ve ayrılan yakıt küplerinin oranı ölçekli değildir. Uyarı taşlarının biçimi örnek tasarımdır.
- Bekleyen: seslendirme, gerçek süreyle yeniden deneme, tam render, son görüntü analizi.
