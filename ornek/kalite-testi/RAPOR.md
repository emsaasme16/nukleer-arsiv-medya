# Kalite testi raporu

(1. ve 2. aşamanın ayrıntısı `pipeline/uzun_3d/NOTLAR.md` → "KALITE=2" ve `cevre.py` açıklamasındadır; bu dosya 3. aşamayla başladı.)

## 3. aşama: ağaç ve yeşil alan (2026-11-29)

Görseller: `yesil-karsilastirma-1..6.png` (soğutma kulesi Short'u, yazısız, t = 16,0 / 30,6 / 43,4 / 46,2 / 49,6 / 52,2 sn;
sol: değişiklik öncesi commit `f04e07b`, sağ: yeni) ve `yesil-yakin-1.png` (orman kenarı, insan boyu),
`yesil-yakin-2.png` (göl kıyısı, sazlık, kule). Yeniden üretme: `KALITE=2 python3 yesil_test.py genis|yakin <klasör>`;
önceki görünüm `KALITE_YESIL=0` ile.

### Yapılanlar
- **CC0 doku**: polyhaven.com / ambientCG / dl.polyhaven.org yine ağ vekilinde 403 (bağlantı reddi). Hiçbir şey indirilmedi;
  `dokular/` klasörü açılmadı. Her şey prosedürel.
- **Ağaçlar** (`cevre.py`, yalnız KALITE=2): her tür ve LOD için 6 prototip.
  - Yapraklı: konik gövde + 4-6 ana dal + ikincil dallar; dal uçlarında ve taç yüzeyinde 10-15 küme, kümede 13
    düzensiz 7 köşeli kart (LOD0). Kartlar şaderde 3 ölçekli gürültüyle delinir (desen `yaprak`); aynı kesme gölge
    haritasında ve SSAO derinliğinde de yapılır (gölge benekli, boşluklardan gökyüzü görünür).
  - İğne yapraklı: gövde + 13-16 kat sarkan dal halkası (her dalda ana kart + iki eğik yan kart), ince iğne kesmesi.
  - Işık: normal vektörünün **uzunluğu** tepe merkezine göre ortam örtüsünü taşır (taç içi koyu, dış yüzey açık);
    sarma aydınlatma, güneş tarafında altın-yeşil kenar, güneşe karşı geçirgenlik. Ağaç/koru ölçeğinde iki tonlu renk
    sapması, en/boy çeşitliliği; karo başına rüzgâr salınımı (önceki gibi).
  - LOD (karo merkezine uzaklık): < 220 m tam, < 650 m sade (3 kart/küme, gövde), < 1500 m 8 kart, ötesi 5 kart ve
    ağaçların üçte biri atlanır. Uzaktan orman: zeminde gerçek ağaç yoğunluğundan (Gauss süzgeçli histogram) türeyen
    koyu "taç dokusu"; bakış çizgisi için açılan boşluklar bu yüzden koyu leke bırakmaz.
  - Orman kenarı: çalı sayısı ~2 kat, çalıların %30'u 4-7,5 m genç ağaç; kıyıda seyrek ağaç sırası.
- **Çim / tarla** (desen `arazi`): kuru sarı yamalar, nemli koyu bölgeler (göle yakın daha koyu), orta ölçek yamalar,
  tutam ölçeği, toprak açıklıkları; saha içinde 9 m biçim şeritleri, dışarıda parselli tarlalar (sürülmüş, filiz
  sırası, anız/ekin, nadas; 0,9 m sıra, uzakta söner; parsel kenarında çim şeridi). Türev tabanlı normal haritası,
  pürüzlülük 1 (mat). Eski 12 m basamaklı tarla/kuru/koyu katmanları kalktı.
- **Yakın çim**: kamera yerden < 40 m ise çevresindeki 54 m içinde 12 m'lik hücrelerde tek üçgenli ince çim
  demetleri (3 yoğunluk kademesi), kök koyu → uç açık, renk altındaki zeminden; hücre başına faz farklı rüzgâr
  dalgası. Saha yarıçapı içinde biçilmiş kısa çim, dışarıda uzun ot. Sahnedeki beton/bina/yol ayak izlerinin içine
  girmez (cevreden önce eklenen nesnelerin sınır kutuları).
- **Yol kenarı**: asfalt altından 4 m dışarı çakıl → toprak → çim geçişi.
- **Kıyı**: göl kıyı çizgisi `gol_d = 0` eğrisi ikiye bölme ile bulunur, yumuşatılır; 26 m genişlikte şerit (ıslak
  kum → kuru kum/çakıl → çim, gürültüyle bozulan sınır). Su yüzeyi kıyıdan içeri halkalar: sığda açık/kumlu renk,
  derine doğru koyu; kıyıda yansıma daha da pürüzlü (göz almıyor). Sazlık: kıyı boyunca gürültü maskeli kümeler,
  hafif salınım. Basamaklı/tırtıklı kenar giderildi.
- **Motor** (`gercekci.py`, yalnız KALITE=2 yolu): yeni desen numaraları 14-24, gölge ve geometri geçişinde yaprak
  kesmesi (örnek verisine pürüzlülük/desen eklendi), `Sahne.site_c` (saha merkezi + yarıçap) uniform'u.

### Doğrulama
- KALITE'siz yol: eski (`f04e07b`) ve yeni kodla 6 kare (soğutma kulesi 16 / 30,6 / 46,2; reaktör kritik 1,0 / 39,5;
  Bölüm 2 t = 4) — **piksel farkı 0**.
- KALITE=2: `render_sogutma_kulesi_3d.py`, `render_reaktor_kritik_3d.py`, `bolum02.py` (`KALITE_CIKIS=1440`, 2560×1440)
  still kareleri hatasız, NaN yok. Yaprak deseni olmayan sahnelerde KALITE=2 çıktısı eskisiyle aynı (en çok 1 seviye,
  birkaç piksel).

### Kare süresi (KALITE=2, 4 alt örnek, 1080×1920, 4 çekirdek, önbellek dolu, aynı makinede sıralı ölçüm)

| t (sn) | önceki | yeni | oran |
|---|---|---|---|
| 16,0 (havadan) | 4,34 | 5,44 | 1,25 |
| 30,6 (yerden, yakın çim) | 4,75 | 6,46 | 1,36 |
| 43,4 | 4,48 | 5,38 | 1,20 |
| 46,2 | 4,90 | 6,30 | 1,29 |
| 49,6 | 5,01 | 5,98 | 1,19 |
| 52,2 | 5,09 | 6,18 | 1,21 |

Sınır 1,4; en kötü 1,36 (ölçüm gürültüsü ±%5 civarı, sınıra yakın). Yakın çim yalnız ~0,25 sn; maliyetin çoğu
yaprak kartları ve zemin şaderi. Süreç başına ilk kare + ~3 sn hazırlık (yerleşim, orman yoğunluğu).
Yakın plan karesi: orman kenarı ~19 sn, göl kıyısı ~7-9 sn (çok yakın ağaç LOD0).

### Dürüst görsel değerlendirme
- **Yakın / orta plan** belirgin biçimde iyileşti: koni/küre ağaçlar yerine dallı, parçalı taçlı, arasından gökyüzü
  görünen ağaçlar; yeşil, çok tonlu çayır; yumuşak kıyı ve sazlık. Yine de **fotoğraf düzeyinde değil**: yakında
  yaprak kartlarının düz kenarları ve tekrar eden delik deseni seçilebiliyor (kâğıt kesik hissi, özellikle 5 m'den
  yakın); iğne yapraklılar katmanlı ama hâlâ biraz "oyun ağacı"; çim tek üçgen demetlerden oluştuğu için ayrık
  tutamlar görünüyor; renkler ACES altında hafif doygun.
- **Videodaki geniş planlarda** fark ince: sis ve uzaklık yüzünden ağaçlar birkaç piksel. Kazanç: 16 sn'de yumuşak
  kumlu kıyı ve biçim şeritleri, 30,6 sn'de ön planda kısa biçilmiş çim, uzakta parselli tarla/orman dokusu.
  **Kötüleşen**: 43,4 sn'de ön plandaki tek tük ağaçlar eski toplu kürelere göre daha ince ve seyrek görünüyor
  (uzaktan iskelet gibi); 52,2 sn'de fark yok denecek kadar az.
- Gece sahnelerinde (Bölüm 2) yeni zemin ve ağaçlar sorunsuz ama ayrıca ayarlanmadı.

### Eksikler / sonraki adım
- Gerçek CC0 yaprak/kabuk/çim dokusu (ağ izni olursa): kart başına UV olmadığı için kesme 3B gürültüden; UV'li kart
  ve alfa dokusu en büyük adım olur.
- Yaprak titremesi yok (yalnız karo salınımı); LOD geçişleri ani (kamera hareketinde karo değişiminde atlama olabilir —
  video render'ında kontrol edilmedi).
- Gövde dokusu basit; kök, düşmüş dal, orman tabanı nesnesi yok. Kıyı taşları hâlâ basit küreler.
- 43,4 sn tipindeki uzak tekil ağaçlar için LOD2'de daha dolu taç gerekli.
- Video render'ı yapılmadı (istenmedi); hareket halinde titreşim/atlama denetlenmedi.
