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

## 4. aşama: Dünya, bulut, kozmik ışın, uçak (2026-11-29)

Görseller (sol: yayınlanmış `ucakta-radyasyon-alir-miyiz.mp4` karesi, yazılı; sağ: yeni model, KALITE=2, 1080×1920, yazısız —
kozmik kesitte yalnız irtifa ölçeği): `gorsel-dunya-1..3.png`, `gorsel-bulut-1..3.png`, `gorsel-kozmik-1..2.png`,
`gorsel-ucak-1..3.png`. Yalnız yeni kareler: `gorsel-kareler/yeni-*.png`; ölçümler: `gorsel-olcum.json`.
Yeniden üretme: `KALITE=2 python3 gorsel_test.py hepsi CIKIS` (eski kareler mp4'ten okunur; video yeniden üretilmedi).

| Örnek | Eski kare (sn) | İçerik |
|---|---|---|
| dunya-1 | 8,0 | Tam disk, gündüz + terminatör, yıldızlar |
| dunya-2 | 9,7 | Manyetik alan çizgileri (Dünya arkasında doğru gizlenir) |
| dunya-3 | 10,7 | Alçak yörüngeden ufuk, mavi atmosfer kenarı |
| bulut-1 | 12,0 | Seyir, uçak bulut denizinin üstünde |
| bulut-2 | 24,0 | Geniş plan, uçak uzakta |
| bulut-3 | 0,5 | Kalkış: bulutlar uçağın üstünde ve uzakta (cevre + pist) |
| kozmik-1 | 15,0 | 0-30 km yan kesit, hava sağanakları, uçak ~11 km |
| kozmik-2 | 19,6 | 0-19 km yakın kesit |
| ucak-1 | 32,0 | Ön-alttan, gök fonu |
| ucak-2 | 28,0 (motor yakın çekimi) | Yerine kanat üstü bakış |
| ucak-3 | 40,0 | Arka-üstten, flaş anı, kanat ucu buharı |

### Yapılanlar
- **Motor** (`gercekci.py`): yalnız iki isteğe bağlı kanca (`S.arka`, `S.on_cizim`); atanmazsa kod yolu aynı.
- **Ortak** (`modeller/arka.py`): 128³ döşenebilir gürültü hacmi (spektral Perlin + Worley, önbellek), tam ekran program
  önbelleği, göz ışını. Bulunan hata: ışını inv(VP) ile yakın/uzak düzlemden kurmak (0,3 m / 250 km) float32'de yönleri
  nicemliyor, bulutlarda ekran hizalı 4-5 px kare bloklar çıkıyordu; görüntü uzayından (`invP` + kamera dönmesi) kuruldu.
- **Dünya** (`dunya.py`): CPU'da 4096×2048 haritalar (~65 sn, bir kez): çok düşük frekanslı taban + kıyıda fraktal ayrıntı
  (kara %38 harita alanı), nem/enlem biyomları (tropik, çöl kuşağı, ılıman, tayga, tundra, kutup buzu, deniz buzu), kıyıda
  açık sığ şelf → koyu derin okyanus, şehir ışıkları; bulut haritası büyük cephe sistemleri + 20 sarmal siklon (Gauss ağırlıklı
  dönme). GPU: analitik küre, kabartma normali, Rayleigh + Mie tek saçılma (kenar parlaması, terminatörde kızıllaşma, yer
  gölgesi), GGX okyanus parlaması (pürüzlü, göz almaz), ayrı dönen bulut katmanı + yüzeye bulut gölgesi, gece şehir ışıkları
  (texel altı gürültüyle noktalara bölünür), yıldızlar (açısal Gauss, iki katman). Alan çizgileri ince, soluk, önbellekli.
- **Bulut** (`bulut.py`): ray-marching (en çok 200 ana adım, boşlukta atlama), kaplama haritası × kaplamaya bağlı kubbe
  profili (Nubis: dikey duvar yok) × Perlin-Worley şekil × iki döndürülmüş örnekli ayrıntı erozyonu; 6 adımlı ışık yürüyüşü,
  Beer + powder, 3 oktav çoklu saçılma, çift loblu HG (güneşe karşı gümüş kenar), yüksekliğe göre gök ortam ışığı;
  boşluklarda 11 km aşağıda puslu okyanus/kara + bulut gölgesi; hava perspektifi. Sprite/disk yok. Renk nötr beyaz-gri-mavi.
- **Kozmik ışın** (`kozmik.py`): fiziksel benzetimli sağanak (bkz. NOTLAR), GPU şerit izler: parlak kısa kuyruk (1,3 km)
  + soluk 9 km dallanma izi; renkler mavi (EM), mor (hadron/nükleon), camgöbeği (muon); birincil çarpışmada küçük parlama;
  arka plan yoğunluğa göre atmosfer (uzay → koyu mavi → açık mavi), yıldız, alçak bulut bandı, yer kesiti; bloom eşiği arka
  planın üstünde (yalnız izler parlar). Ölçek: 0 km, ≈ 11 km (kesikli uçak çizgisi), 30 km.
- **Uçak** (`ucak.py`): genel geniş gövdeli çift motorlu (logo/firma yok), boy 63,7 m; bkz. dosya başı. Pencereler
  0,25 × 0,37 m (0,53 m aralık, kapılarda boşluk), 4 çift yolcu kapısı + 2 kargo kapısı konturu, ek yeri halkaları, 6 kokpit
  camı ortak eşik hizasında, kanat profili loft, ayrı flap/aileron/dümen/irtifa dümeni (dar boşluklarla), hücum kenarı metal,
  slat/spoiler çizgileri, flap ray fairingleri, nasel + parlak giriş halkası + 22 burulmuş fan kanadı + koni, egzoz konisi,
  pilon, iniş takımı (kalkışta), kırmızı/yeşil seyir, beyaz çift flaş, kırmızı döner ışık, kanat ucu buharı.

### Doğrulama
- KALITE'siz: eski (`da18fa6`) ve yeni kodla soğutma kulesi 16 / 30,6, reaktör kritik 1,0 / 39,5, uçak radyasyon 1,0 / 8,0,
  Bölüm 2 t = 4 — **piksel farkı 0** (7 kare).
- KALITE=2: `render_sogutma_kulesi_3d.py` (16, 46,2), `render_reaktor_kritik_3d.py` (1,0, 39,5), `bolum02.py`
  (`KALITE_CIKIS=1440`, 2560×1440, t = 4 ve 200) hatasız; soğutma 16 ve reaktör 1,0 eski kodun KALITE=2 çıktısıyla da birebir aynı.
- Yeni modüller KALITE'siz de çalışıyor (tek örnek: ucak-1 2,3 sn, kozmik 1,3 sn, Dünya 0,7 sn).
- PARLAMA YOK: ≥ 245 piksel oranı en çok %0,19 (kozmik-1, iz çekirdekleri); bulut karelerinde 0 (bulut-3'te %0,02).
- Kadraj (uçak sınır kutusu / kare genişliği): ucak-1 0,57, ucak-3 0,56, bulut-1 0,61, bulut-2 0,25, bulut-3 0,35.
  ucak-2 kanat üstü bakış (kanat kadrajın bir kenarından girer; motor yakın çekimi yok).

### Kare süresi (KALITE=2, 4 alt örnek, 1080×1920, 4 çekirdek, önbellek dolu, boş makinede sıralı)

| Örnek | sn | Örnek | sn |
|---|---|---|---|
| dunya-1 | 2,96 | kozmik-1 | 3,95 |
| dunya-2 | 2,32 | kozmik-2 | 3,09 |
| dunya-3 | 2,13 | ucak-1 (gök fonu) | 3,60 |
| bulut-1 | 10,77 | ucak-2 | 14,35 |
| bulut-2 | 15,75 | ucak-3 | 11,69 |
| bulut-3 (kalkış) | 14,54 | | |

Bulut ray-marching seyir karelerinin ~%70'i. `olcek=0.5` ile bulut-1 13,3 → 5,3 sn (aynı ölçümde). İlk çağrıda ek hazırlık:
gürültü hacmi ~7 sn, Dünya haritaları ~65 sn (sonra önbellek). 60 fps 50 sn'lik bir Short'un bulutlu planları için 4 çekirdekte
saatler mertebesi; üretim takvimine göre `olcek=0.5` değerlendirilmeli.

### Dürüst görsel değerlendirme
- **Bulut**: en büyük kazanç. Çamurlu sepya sis ve yuvarlak sprite sınırları tamamen gitti; beyaz, hacimli kümülüs/strato-
  kümülüs, gölgeli alt, boşluklardan puslu yer, ufuk pusu. Eksikler: yakında (1-3 km) ayrıntı hâlâ "pamuk" kadar yumuşak,
  fotoğraftaki karnabahar keskinliği yok; tek ışık yürüyüşü yüzünden güneş tarafı/gölge kontrastı gerçekten düşük; tek örnekte
  hafif ince gren (4 alt örnekle büyük ölçüde gider). Alçak bakışta (bulut-3) bulut tabanları düz ve biraz "kesik".
- **Dünya**: oyuncak mavi top yerine inandırıcı bir "mavi bilye": kıtalar, çöl/orman tonları, sığ şelf, sarmal siklonlar,
  ince mavi limb. Eksikler: kıta biçimleri gürültü kökenli olduğu için kıyılar yer yer fazla girintili / benekli (özellikle
  çöl dokusu yakında); alçak yörünge çekiminde (dunya-3) 4096 harita yetersiz, yüzey bulanık-benekli; şehir ışıkları gece
  yarıküresinde sınırlı inandırıcılıkta (ayrıca ayarlanmadı); okyanus parlaması bu karelerde zor fark ediliyor.
- **Kozmik ışın**: eskiden yoktu; şimdi dallanan sağanaklar, 8-12 km'de yoğun, yerde seyrek; ölçek okunuyor. Tek karede
  "uçak irtifasında yoğun" farkı orta düzeyde okunuyor (hareket halinde daha belirgin olmalı, video render'ı yapılmadı).
  Birincil izler uzun düz çizgiler olarak "yağmur" gibi görünebilir. Uçak simgesi gerçek ölçekte görünmeyeceği için ~3 km'ye
  büyütüldü (şema gereği).
- **Uçak**: düz kutu pencereli eski modele göre belirgin biçimde gerçekçi (kanat profili, flap boşlukları, nasel ve fan,
  orantılı pencereler, kokpit camları, ışıklar). Eksikler: burun profili biraz uzun/yuvarlak; panel çizgileri seyrek (yalnız
  3 ek halkası + kapı/kanat çizgileri), perçin/doku yok; kokpit camlarının çerçeve ayrıntısı basit; fan yalnız ön tarafta
  görünür; kanat-gövde birleşiminde yakın çekimde küçük kesişim izleri olabilir (yakın denetlenmedi); iniş takımı basit.
  Boya tamamen beyaz/gri (logo yasağı gereği), kuyrukta renk yok.

### Eksikler / sonraki adım
- Mevcut uçak Short'u yeni modellere geçirilmedi (yayınlandı, yeniden üretilmedi); yeni Short'lar `stil_3d/NOTLAR.md`
  örneğiyle kullanabilir.
- Video render'ı yapılmadı: bulut akışının zamansal titreşimi, kozmik iz animasyonu ve uçak ışıklarının yanıp sönmesi
  hareket halinde denetlenmedi.
- Bulut: ikinci ışık yürüyüşü / daha keskin yakın ayrıntı (daha yüksek çözünürlüklü ayrıntı hacmi), bulut tabanında yağmur
  perdesi yok; bulutların uçağa gölgesi ve uçağın buluta gölgesi yok.
- Dünya: 8192 harita veya yakında prosedürel ayrıntı katmanı; deniz/kara oranı ve kıta biçimi elle seçilebilir tohum.
- Uçak: pencereden (kabin içi) bakış modeli yok (kanat üstü bakış kullanıldı); kabin içi, perçin, kir/eskime yok.
