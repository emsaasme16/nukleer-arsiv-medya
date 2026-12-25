# Bölüm 19 çizim analizi (2026-12-26)

- Yöntem: KALITE=2, 2560x1440, yerel GPU. 58 çekim; süreler ses gelmeden önceki tahmine göre (seslendirme bitince yeniden denetlenecek).
- Model denemesi: 22 modelin tek kareleri. Düzeltilenler: ters duran kap kesiti, kor tutucudan taşan eriyik, yanlış yöne bakan raylar, sönük duran yanan lamba.
- 1. tur: her çekimden 3 kare. Düzeltilenler: taze yakıtta görünen ışınım çizgileri (yerine altıgen yakıt demeti), kum tepesi gibi duran kara haritası, basamaklı dalga kesiti, çizgileri ve modeli örten etiketler, pompa dururken sıçrayan su hareketi, çok yakın sarsma tablası.
- 2. tur: düzeltilen 22 çekim, bitiş kartı ve iki küçük resim.
- Parlama: %1,5'i geçen kare yok (sınır %2).
- Yeni modeller: `modeller/uc_akk.py`.
- Ölçekli görseller: 100 karodan 70'i, 10 lambadan 1'i, 60 karoda 10 + 8 dolu ve 42 boş, 205 figür, sarsıntı sütununda 1,0 ve 1,4 çizgileri, 1 birim = 4 km haritada 100 km'lik halka. Koy ve kıyı çizgisi genel arazidir, gerçek harita değildir. Bina kesiti sadeleştirilmiştir; dalga ve platform yüksekliği ölçekli değildir.
- Bekleyen: seslendirme, gerçek süreyle yeniden deneme, tam render, son görüntü analizi. Yayından önce 1. ünitenin güncel durumu yeniden denetlenmeli.
