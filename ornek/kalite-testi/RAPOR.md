# Kalite testi raporu

## Asıl görev: TEST 1 ve TEST 2 (istek 2026-11-28, videolar 2026-12-12)

Bu bölüm 28 Kasım'daki "çözünürlük ve 3D animasyon, max performans" isteğinin iki test videosunu raporlar.
1.-2. aşamanın kodu (`24592b2`) o gün yazıldı; render'lar oturum kesintileri yüzünden 12 Aralık'ta tamamlandı.
Arada başka oturumlar 3.-4. aşamayı (aşağıda) ekledi. **Hiçbir platforma yayın yok**; `stok.md`, `yayin-kaydi.md`,
`topluluk/` ve yayınlanmış mp4'lere dokunulmadı; ses üretilmedi (mevcut videolardan alındı).

### Hangi yenilik çalıştı (KALITE=2, ayrıntı `pipeline/uzun_3d/NOTLAR.md` → "KALITE=2")

| | Yenilik | Durum |
|---|---|---|
| a | Kenar yumuşatma | **Çalıştı**: kare içinde 4 alt örnek, kamera Halton(2,3) alt piksel kaydırma (TAA benzeri; 4x MSAA ile 16 konum). İnce kafes/çizgi titreşimi gitti; en çarpıcısı Bölüm 2'de 193 demetlik çekirdekteki moiré'nin tamamen kaybolması. 1,5x süper örnekleme `KALITE_SS=1.5` ile hazır ama testlerde kapalı (maliyet ×2,25, jitter birikimi aynı işi görüyor). |
| b | Hareket bulanıklığı | **Çalıştı**: aynı 4 alt örnek t ± 0,5/fps aralığında, doğrusal ışıkta ortalama. Hızlı kamera, su yüzeyi ve buharda doğal iz. Yazılar birikimden sonra çizildiği için keskin. |
| c | Gölge | **Çalıştı**: 4096 harita, PCSS (engelleyici arama + değişken yarıçaplı 16 örnek PCF). ZEMIN_MAT / shadow_box kuralı aynen. |
| d | HDRI ortam ışığı | **Kısmen**: polyhaven.com / dl.polyhaven.org ağ vekilinde 403 → indirilemedi. Yedek plan çalıştı: prosedürel gökyüzünden (bulutlar dahil) 512×256 ön-filtrelenmiş ortam haritası (7 pürüzlülük seviyesi) + 9 katsayılı küresel harmonik ışınım; metal ve su yansımaları bunu kullanıyor. |
| e | PBR doku setleri | **İndirme çalışmadı** (ambientCG ve polyhaven 403; `dokular/` ve `LISANS.md` bu yüzden oluşturulmadı — indirilen varlık yok). Yedek: prosedürel dokulara türev tabanlı normal haritası + mikro ayrıntı (beton kalıp izleri ve akıntı lekeleri, trapez sac, çim, asfalt, toprak, seramik, ikinci su dalgacığı). Fırçalı metal kabartması ince yakıt çubuklarında kumlanma yaptığı için geri alındı (yalnız pürüzlülük değişimi kaldı). |
| f | Geometri + buhar | **Çalıştı**: kule 200×120 bölüm, saçak bileziği, taban kirişi, kafesli dış merdiven + sahanlıklar, uçak ikaz lambaları, iç püskürtme boruları; koruma kabı 192 bölüm + havalandırma bacası, ana buhar hatları, sahanlık/merdiven, kubbe korkuluğu; binalarda pah, parapet, çatı HVAC + fan, iniş boruları, kablo tavası, pencere kasası; tank kubbe/merdiven/korkuluk; yakıt demetinde 48 bölümlü çubuk, karıştırma kanatçıkları, üst başlık yaprak yayları. Buhar 2,4× parçacık, alan bükümlü gürültü, güneşe göre aydınlatma + ileri saçılma. |
| g | Son işlem | **Çalıştı**: ACES aynı; kromatik sapma yok; keskinleştirme yok; gren birikimden sonra çok hafif. |

**Üretim bozulmadı**: KALITE tanımsızken eski (`HEAD` öncesi çalışma ağacı) ve yeni kodla render: soğutma kulesi
6 kare, reaktör kritik 3 kare, uranyumun hepsi bölünür mü 3 kare, Bölüm 2 iki kare — hepsinde **piksel farkı 0**.

### TEST 1: soğutma kulesi Short (bitti)

- Dosya: `sogutma-kulesi-kalite2.mp4` — 1080×1920, **60 fps**, 3169 kare, 52,85 sn, H.264 High (preset slow, crf 16,
  yuv420p, +faststart), AAC 192k (ses `sogutma-kulesi-duman-mi.mp4`'ten; -14,1 LUFS, tepe -2,4 dBFS).
  **53,2 MB**, toplam 8,06 Mb/s (video 7,85 Mb/s). Eski yayın dosyası: 36,9 MB, 5,58 Mb/s, 30 fps.
- Kelime altyazısı, yazılar ve kapanış eskisiyle aynı zamanlarda (zaman çizelgesi saniye tabanlı). Bu Short'ta ayrı bir
  parlaklık eşitleme adımı yok (eşitleme reaktör kritik betiğinde); eskisi gibi bırakıldı.
- Karşılaştırma: `karsilastirma-short-1..4.png` (1 / 8 / 20 / 35 sn; sol ESKİ yayınlanmış video, sağ YENİ).
- Not: video `24592b2` koduyla render edildi; sonradan eklenen çevre/ağaç aşamaları (3. aşama) bu videoda **yok**.
- Kare süresi (tek süreç, tek iş parçacığı, aynı makine, 15 kare ortalaması): **eski 1,34 sn → yeni 12,66 sn (×9,4)**.
  Yeni kare = 4 alt örnek; alt örnek başına ≈ 3,2-4,0 sn (eski 1,34 sn'nin ≈ 3 katı: PCSS, ortam haritası, normal
  haritası, geometri ve parçacık payları %10-25 arası, tek bir darboğaz yok).
- Toplam süre: 4 süreçte 3172 kare ≈ **3 sa 38 dk** (duvar saati ≈ 4,1 sn/kare; bir oturum kesintisi sonrası son dilim
  tek süreçle 700 sn'de tamamlandı). Eski 30 fps render'ı aynı makinede yaklaşık 10-15 dk.

### TEST 2: Bölüm 2, 2560×1440 (bitti)

- Dosya: `bolum02-1440p-kalite2.mp4` — 2560×1440, 30 fps, 1200 kare, 40,0 sn (video 1,0-41,0 sn: gece santral dış
  planı + kule → kubbe saydamlaşır → 193 demetlik çekirdek → 17×17 demet). Ses `bolum-02/bolum-02-fisyon.mp4`'ün aynı
  aralığı, AAC 192k. Render dalın o anki koduyla (`867a189`, 3.-4. aşama çevre/ağaç dahil).
- Boyut: crf 17 ile **109,6 MB (21,9 Mb/s) → 95 MB sınırını aştı**. Yeniden render ~6,5 saat süreceği için crf 17
  ara dosyadan **crf 18** ile yeniden kodlandı: **91,4 MB, toplam 18,3 Mb/s** (video 18,1 Mb/s). Bu ikinci kodlama
  olduğu için doğrudan crf 18 render'ına göre çok küçük bir ek kayıp var (gözle seçilmiyor).
- Karşılaştırma: `karsilastirma-uzun-1..3.png` (8 / 24 / 36 sn; sol ESKİ yayınlanmış 1080p, sağ YENİ 1920'ye küçültülmüş).
  En büyük fark 24 sn: 193 demetlik çekirdekte eskideki moiré/kumlanma tamamen gitti; ızgara ve kostik temiz.
  8 sn: pahlı binalar, çatı üniteleri, havalandırma bacası, ikaz lambaları, çevre (tepeler, kıyı). 36 sn: çubuklar
  titreşimsiz, yanlarda hareket bulanıklığı.
- Kare süresi (tek süreç, tek iş parçacığı, 4 süreç paralel):

| Plan | Eski (1080p, KALITE yok) | Yeni (1440p, KALITE=2) |
|---|---|---|
| Gece dış plan (0-17 sn) | 0,8-1,2 sn | 35-38 sn |
| 193 demetlik çekirdek (17-30 sn) | 1,8-2,4 sn | 24-44 sn |
| 17×17 demet yakın plan (30-41 sn) | 7-14 sn | 76-183 sn |
| **Ortalama (1200 kare)** | ≈ 4-5 sn | **67,5 sn** |

- Toplam: 4 süreçte ≈ **6,5 saat** duvar saati (ilk 4 dilim ≈ 35 dk, oturum duraklaması, kalan 20 dilim 5 sa 56 dk);
  ≈ 19,5 sn/kare duvar saati.

### 10 dakikalık bölüm, 1440p, KALITE=2, tek oturum (4 çekirdek, yazılım GL) tahmini

- 10 dk = 18 000 kare. Bu testin ortalaması (67,5 sn/kare/süreç, 4 süreç): **≈ 84 saat (3,5 gün)**.
  Yalnız dış plan/çekirdek gibi hafif sahnelerle ≈ 40-45 saat; çoğu yakın demet planıysa 200 saati aşar.
  Yani bu makinede tek oturumda **bitmez**; oturumlar bu sürede birkaç kez kesildi (dilimler kaldığı yerden devam
  ettiği için iş kaybolmaz ama takvim tutmaz).
- Öneriler: (1) Uzun bölüm KALITE=2 render'ı yerel GPU'da (dalda `GPU_SONISLEME` ve "yerel GPU" render'ları var;
  yazılım GL'ye göre kat kat hızlı). (2) Burada üretilecekse `KALITE_ALT=2` (alt örnek yarıya; tahmini ≈ %40-45 kısalır, ölçülmedi;
  hareket bulanıklığı kabalaşır) ve ağır yakın planları kısa tutmak. (3) Shorts için 60 fps KALITE=2 ≈ 3,5-4 saat:
  gece rutinine sığar, sabah 07:00 rutinine sığmaz.

### 95 MB sınırı (uzun bölümler)

- 1440p crf 18'de bu içerik ≈ 18 Mb/s → 10 dk ≈ **1,35 GB**. crf'yi artırarak 95 MB'a inmek (≈ 1,2 Mb/s) 1440p'nin
  bütün kazancını siler; önerilmez.
- Öneri: tam kaliteli mp4'ü depoya **90 MB'lık parçalar** halinde koymak, yerelde birleştirmek:
  ```
  split -b 90M -d -a 2 bolum-NN.mp4 bolum-NN.mp4.part     # -> bolum-NN.mp4.part00, part01, ...
  sha256sum bolum-NN.mp4 > bolum-NN.mp4.sha256
  # birleştirme (Linux/macOS):  cat bolum-NN.mp4.part* > bolum-NN.mp4 && sha256sum -c bolum-NN.mp4.sha256
  # birleştirme (Windows):      copy /b bolum-NN.mp4.part00+bolum-NN.mp4.part01+... bolum-NN.mp4
  ```
  10 dk ≈ 15-16 parça. GitHub her itmede 50 MB üstü dosyada uyarı verir (bu testte de verdi), 100 MB'da reddeder;
  90 MB parça sınırın altında kalır. Depo büyümesi hızlı olacağı için yalnız yayınlanan son sürüm parçalanmalı,
  ara sürümler depoya konmamalı. Alternatif: YouTube'a yerelden 1440p yükleyip depoda 1080p crf 22 sürümünü tutmak.

### Yarım kalan / yapılmayan

- HDRI ve CC0 PBR doku indirme: ağ vekili engelledi (403), hiçbir varlık indirilmedi (`dokular/` yok).
- TEST 1 videosu 3.-4. aşama (çevre/ağaç) öncesi kodla; TEST 2 sonrası kodla. İkisi aynı kod sürümünde değil.
- Bölüm 2 1440p için yazılar 1920 düzeninden 4/3 ölçekleniyor; test aralığında doğrulandı, `proj()` kullanan diğer
  sahneler 1440p video olarak denenmedi (yalnız still).

(1. aşamanın ayrıntısı `pipeline/uzun_3d/NOTLAR.md` → "KALITE=2" bölümünde, 2. aşamanınki aşağıdadır.)
## 2. aşama: çevre doldurma (kod 2026-11-28, video ve ölçüm 2026-12-12)

Kural (kullanıcı kararı 2026-11-28): uzak/geniş planda yapı çevresi boş bırakılmaz; `cevre_doldur` kullanılır.
Kullanım: `pipeline/uzun_3d/NOTLAR.md` → "2. aşama: çevre doldurma".

**Not:** 2. aşama 28 Kasım'da 1. aşamanın raporu beklenirken mevcut koda (motor commit'i `24592b2`) eklendi. O sırada
Bölüm 2 aralığı belli değildi, bu yüzden 3 geniş plan PNG'si üretildi. 1. aşama raporu (yukarıda, 12 Aralık) aralığı
**1,0-41,0 sn** olarak veriyor; bu aralık gece santral geniş planını içeriyor. TEST 2 render'ı dalın güncel koduyla
yapıldığı için `plant_pwr` → `cevre_doldur` zaten açık: **o video çevre dolu Bölüm 2 videosunun kendisidir**. Aynı kodla
ikinci bir `bolum02-1440p-kalite2-cevre.mp4` render edilmedi (saatlerce süren aynı iş olurdu). TEST 2 bittiğinde
o dosya bu maddeyi karşılar; **bitti (12 Aralık, `bolum02-1440p-kalite2.mp4`)**. Short videosu 3. aşamayla (ağaç ve yeşil alan, `cevre.py`
üzerinde) birlikte render edildi.

### Eklenenler (`pipeline/uzun_3d/modeller/cevre.py`, yalnız KALITE=2)
- **Arazi**: saha yarıçapı içinde düz, dışında yumuşak tepeler (380 m'de tam genlik, uzakta 150 m'ye kadar). Sisle solan
  3 katman dağ silueti (3,3 / 4,5 / 6,2 km). Tarla lekeleri (sonradan 3. aşamanın zemin deseni bunların yerini aldı).
- **Bitki**: 250 m karolarda birleşik ağaç mesh'i (iğne yapraklı + yapraklı; boy, renk ve dönüş rastgele), LOD, karo
  başına rüzgâr salınımı, orman kenarı ve çit boyunca çalılar, çim kümeleri. Ağaç modeli 3. aşamada dallı/kartlı modele geçti.
- **Saha altyapısı**: asfalt yollar + kesikli orta çizgi ve kenar çizgileri, otopark (46 park yeri, ~28 araç),
  çevre çiti (dikenli tel kollu) + güvenlik kapısı (bariyer, sundurma, kulübe), aydınlatma direkleri, şalt sahası
  (4 fider: portal, kesici, ayırıcı, izolatör, bara, kumanda binası), 2 ana trafo + yangın duvarı, iki yöne giden kafes
  direkli nakil hatları (330 m açıklık, sarkan iletkenler, ağaçsız koridor), idari bina, 2 depo, atölye, 3 su tankı,
  3 boru köprüsü. Eski 4 sade direk (yanlış yönlü kollar) KALITE=2'de kaldırıldı.
- **Su**: göl çukuru + kıyıya uyan su yüzeyi, kıyı kumu ve taşları, 3 hazneli su alma yapısı (ızgara, korkuluk,
  pompa evine boru).
- **Canlılık**: yolda yavaş giden 2 araç (gece farlı), gündüz 14 kuşluk V sürüsü (kanat çırpar), ağaç salınımı,
  dalgalanan bayrak. Gece: lamba başı ışıkları, aydınlık pencereler, uzak kasaba ışıkları.
- **Kurallar**: videodaki tüm kamera bakış çizgileri (`_gorus`, plan fonksiyonları çizimsiz çalıştırılarak toplanır)
  ve alçak kameraların önündeki 300 m'lik alan ağaçsız kalır, ana yapının önü kapanmaz. Zemin malzemeleri ZEMIN_MAT
  kuralında. `shadow_box` dolu sahayı kapsar (560 m). Genel tip PWR sahası, belirli bir santral taklit edilmedi.
- **Bağlantı**: `render_sogutma_kulesi_3d.py` (`santral_sahne`), `santral.plant_pwr` → `bolum02.s1_dis`.
  `KALITE_CEVRE=0` 1. aşama görünümünü verir.

### Doğrulama
- KALITE'siz: değişiklik öncesi ve sonrası Short 4 kare (1,0 / 9,0 / 30,5 / 46,0) + Bölüm 2 2 kare (2,0 / 13,0):
  **piksel farkı 0** (2026-11-28). 3. ve 4. aşama da kendi doğrulamalarında aynı sonucu aldı.
- Videoda ardışık kare farkı tarandı. Medyan 0,54. En büyük iki sıçrama (16,95 ve 18,53 sn) mevcut plan kesmeleri:
  18,53'te yayınlanmış videoda da aynı büyüklükte fark var. Çevre kaynaklı LOD atlaması ya da titreşim görülmedi.

### Çıktılar
| Dosya | Ayrıntı |
|---|---|
| `sogutma-kulesi-kalite2-cevre.mp4` | 1080×1920, 60 fps, crf 16, 52,85 sn, **58,2 MB**, ses mevcut videodan (−14,1 LUFS, tepe −2,4) |
| `bolum02-1440p-kalite2-cevre-1..3.png` | 2560×1440, Bölüm 2 gece geniş planları (t = 2 / 9 / 14 sn), yazılı |
| `cevre-karsilastirma-1..6.png` | sol: `KALITE_CEVRE=0`, sağ: çevre dolu (2. aşama kodu, 3. aşamadan önce); yazısız 3D katman, t = 16 / 30,6 / 43,4 / 46,2 / 49,6 / 52,2 |

**Yazı tipi uyarısı:** bu ortamda Poppins yoktu, indirme izni de verilmedi (lisansı CC0 değil, OFL). Videodaki ve PNG'lerdeki
yazı ile altyazı **yer tutucu DejaVu Sans Bold** ile çizildi. Yayınlanan görünümle aynı değil; yalnız çevreyi
değerlendirmek için.

### Kare süresi (KALITE=2, 4 alt örnek, 1080×1920, 4 çekirdek, ısınmış, boş makinede sıralı, 2026-12-12)

| t (sn) | 1. aşama (`KALITE_CEVRE=0`) | 2. aşama çevre (`KALITE_YESIL=0`) | oran | videodaki hâli (2.+3. aşama) | oran |
|---|---|---|---|---|---|
| 16,0 | 3,57 | 4,62 | 1,29 | 5,45 | 1,53 |
| 30,6 | 3,90 | 5,41 | 1,39 | 7,80 | 2,00 |
| 43,4 | 3,20 | 5,28 | **1,65** | 6,28 | 1,96 |
| 46,2 | 3,67 | 5,34 | 1,45 | 6,32 | 1,72 |
| 49,6 | 3,65 | 5,56 | 1,52 | 6,15 | 1,68 |
| 52,2 | 3,90 | 5,64 | 1,45 | 6,16 | 1,58 |

(1. aşama sütunu iki ölçümün ortalaması.) Video render'ı: 4 süreç × `LP_NUM_THREADS=1`, süreç başına ~23 sn/kare,
3169 kare. Kesintisiz çalışmada ~5 saat sürer; oturum kesintileri yüzünden iki parça hâlinde render edildi
(biten dilimler korundu, yarım kalanlar silindi).

- 2. aşama tek başına 1,6 sınırını yalnız 43,4 sn'de (alçak kamera, ufka kadar orman) aşıyor: **1,65**.
- Videodaki hâl, 3. aşamanın ağaç ve yakın çimi eklendiği için **sınırı belirgin biçimde aşıyor (1,53-2,0)**. Yoğunluk
  düşürülmedi: 3. aşamanın onaylı görünümünü değiştirirdi ve video yeniden ~5 saat sürerdi. Gerekirse en ucuz yol uzak
  LOD'da ağaç oranını azaltmak ve yakın çimi kapatmak (`KALITE_YAKINCIM=0`); 30,6 sn kaynaklı artışın çoğu yakın çimde.

### Dürüst görsel değerlendirme
- Geniş planlarda boş yeşil levha gitti: ufukta katmanlı dağ, ormanlar, tarlalar, yollar, otopark, şalt sahası,
  nakil hatları, göl kıyısı. Saha "kullanılan bir tesis" gibi okunuyor.
- Gece (Bölüm 2): dağ silueti ve saha ışıkları atmosfer katıyor. Uzak kasaba ışıkları yoğun gece sisi yüzünden çok zor seçiliyor.
- Zayıf yanlar: dağ katmanları düz segmentli sırt çizgisi (yakından "kâğıt kesik"); kıyı taşları basit küreler;
  park etmiş araçlar kutu biçimli; şalt sahası uzakta okunuyor ama yakın çekim için ayrıntısız; kuş sürüsü küçük
  (birkaç piksel).

### Eksik kalanlar
- Kare süresi sınırı videodaki hâlde aşılıyor (yukarıda).
- Gerçek yazı tipiyle render yapılmadı.
- Bölüm 2 1440p video: ayrı render yok; çevre dolu hâli 1. aşamanın TEST 2 render'ı (bitti: `bolum02-1440p-kalite2.mp4`, yukarıya bak).
- `kule_*` / `bina_*` türleri yazıldı ama şu an hiçbir sahne kullanmıyor (tek başına kule/bina gösteren başka sahne yok).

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
