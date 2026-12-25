# Uzun bölüm üretimi (pipeline/uzun_3d) · 16:9, 1920×1080, 30 fps

Bölüm 1 (`bolum-01/bolum-01-atomun-icinde-ne-sakli.mp4`) bu klasörle üretildi (2026-11-25).
Sonraki bölümler için şablon: `bolum01.py` kopyalanıp sahne fonksiyonları değiştirilir; geri kalan her şey ortaktır.

## Dosyalar

- `gl3d.py`, `common3d.py`: `pipeline/stil_3d/` modüllerinin 16:9 kopyası (yalnızca W/H = 1920/1080, kamera
  merkezi ve toz alanı değişti; `T()` ok işaretlerini → ← ↔ DejaVu Sans Bold ile çizer, Poppins'te yok).
  Görsel dil aynı: perspektif kamera, Lambert + Blinn-Phong, fresnel kenar ışığı, bloom, alan derinliği, parçacıklar.
- `render_kit.py`: yeniden kullanılabilir parçalar. Paketlenmiş gerçek nükleon sayılı çekirdekler (`NUC`: N12, C, FE,
  U, RB, CS), atom (elektron bulutu), terazi, yay, Ay, Güneş, cırt cırt, arşiv rafı kartları, açık renkli rakam
  kartı (`card`), rozet, sol üst etiket (`corner_tag`), bitiş kartı (`end_card`: sol yarı dolu, sağ yarı YouTube
  bitiş ekranı için boş), çok süreçli dilimli render (`render_long`).
- `bolum01.py`: 7 sahne. Her sahne `sceneN(t, u, D)`; `u` sahnenin ses başlangıcından itibaren saniye, `D` sesin
  gerçek süresi. Senaryodaki "+0:12" ipuçları plan saniyesidir: `p = u * PLAN[k] / D` ile sese esnetilir.
  Sahne sınırlarında 1,1 sn çapraz geçiş; her sahne hafif kamera dolly'siyle açılır.
- `sesler.py`: ses zinciri + birleştirme + `cues.json` + müzik (D majör pad, seyrek arpej) + geçiş whoosh'ları + miks.
- `altyazi.py`: senaryodaki seslendirme metninden (etiketsiz) SRT; satır ≤ 42 karakter, en çok 2 satır.
- `kucuk_resim.py`: iki küçük resim (1280×720 PNG).

## Kurulum

```
python3 -m pip install numpy scipy opencv-python-headless moderngl fonttools
python3 -m pip install --ignore-installed pillow
apt-get update && apt-get install -y libegl1 libosmesa6 libgl1-mesa-dri    # önce apt-get update şart
# Poppins (Regular, Medium, SemiBold, Bold, ExtraBold, Light) ~/.fonts altına, sonra fc-cache -f
```

## Çalıştırma (Bölüm 1)

```
# 1) Ses: sahne mp3'leri /tmp/bolum1/ses/sahne_01.mp3 ... (ElevenLabs, her sahne ayrı çağrı, tek take)
python3 sesler.py /tmp/bolum1                 # -> cues.json, ses_final.wav, mix.wav (-14 LUFS, tepe -1,5)
# 2) Kare kontrolü
WORK=/tmp/bolum1 python3 bolum01.py still 10 70 200
# 3) Tam render (4 süreç, ~40 dilim, libx264 crf 22, maxrate 1100k; yarım kalan dilimler atlanmaz, bitmişler atlanır)
WORK=/tmp/bolum1 python3 bolum01.py render    # -> /tmp/bolum1/sessiz.mp4
# 4) Birleştir
ffmpeg -i /tmp/bolum1/sessiz.mp4 -i /tmp/bolum1/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k \
       -movflags +faststart bolum-01/bolum-01-atomun-icinde-ne-sakli.mp4
# 5) Ek dosyalar
python3 altyazi.py ../../bolum-01/senaryo.md /tmp/bolum1/cues.json ../../bolum-01/altyazi-tr.srt
python3 kucuk_resim.py ../../bolum-01
```

## Ses ayarları

- Ses: Can Seçkin (voice_id `rSuyucEH95GpZEfLV0AM`), `eleven_v4`, perde kaydırma YOK.
- Zincir: `highpass=70`, `equalizer=3000 Hz +1,5 dB`, hafif `deesser`, `acompressor` oran 2:1, yankı yok.
- Sahneler arası 0,8 sn sessizlik, başta 1,0 sn, sonda 6 sn (bitiş kartı).
- Müzik sese göre 14 dB altta (sidechain; `sesler.py` farkı ölçüp müzik kazancını ayarlar).
- Final: iki geçişli `loudnorm` (-14 LUFS, linear) + `alimiter level=false`; AAC sonrası ölçüm: -14 LUFS, tepe ≤ -1,5 dBFS.

## Kurallar (yeni bölüm için)

- Ekranda yalnızca senaryonun "Ekran yazısı" metinleri ve rakam/etiketler; tam altyazı yakılmaz; alt kenarda yazı yok.
- Sol üstte küçük `NÜKLEER ARŞİV · BÖLÜM N`. "ANİMASYON · ŞEMATİK" notu yok.
- Son 15-20 sn: kaynaklar (kurum adları) + "BÖLÜM N+1: ... · YAKINDA"; sağ yarı boş.
- Dosya GitHub için < 95 MB: 10 dakikada crf 22 + maxrate 1100k yeterli; büyükse maxrate'i düşür.
- Grafikte eksen sayıları yok; yalnızca senaryodaki değerler etiketlenir (eğri şekli şematik, işaretli noktalar
  senaryodaki değerlerdir).

## Bölüm 2 ve sonrası: gerçekçi 3D (`gercekci.py` + `modeller/`), 2026-11-26

Kullanıcı kararı: tesisler, cihazlar ve olaylar gerçek hayattaki gibi görünen sinematik 3D sahnelerle anlatılır;
soyut küreler yalnızca atom altı ölçekte. Ekranda "canlandırma / şematik / ölçekli değil" notu YOK.

- `gercekci.py`: metre ölçekli, y yukarı dünya; `Sahne` (nesneler, parçacıklar, ışıklar, gökyüzü/sis/kostik ayarları),
  `Cam(goz, hedef, fov, aperture)`, `ciz(S, cam, t)` -> uint8 RGB. PBR (GGX + Lambert, metal/pürüzlülük), prosedürel
  dokular (`pat`: beton, ahsap, fircali, boya, toprak, cim, seramik, kafes, su, asfalt, kagit, karton), gölge haritası
  (2048, PCF), SSAO (yarım çözünürlük), üstel yükseklik sisi, su altı kostik, yumuşak parçacıklar (buhar, kabarcık,
  ışık noktası), alan derinliği, bloom, ACES, vinyet, gren. Görünüm kırpma (frustum) ana ve geometri geçişlerinde.
  Hazır ortamlar: `gece`, `gunduz`, `ic_mekan`, `atom_ortami`.
- `modeller/`: `santral.py` (PWR koruma kabı, türbin/yardımcı bina, X kolonlu hiperbolik kule + havuz + buhar, direk,
  lamba, çit, insan, araç, tank, `plant_pwr` yerleşimi), `yakit.py` (pelet, kesitli çubuk, 17×17 demet, 193 demetlik
  çekirdek, kesitli reaktör kabı), `kapan.py` (fare kapanı, top, masa, oda, deterministik zincir benzetimi),
  `arsiv.py` (arşiv odası), `atom.py` (gerçek nükleon sayılı çekirdekler, U-236 -> Rb-93 + Cs-140 + 3n eşlemesi).
  Henüz yok (sonraki bölümlerde eklenecek): BWR binası, türbin-jeneratör, pompa, vana, yakıt havuzu, kuru depolama kabı.
- Hız (4 çekirdek, llvmpipe): çoğu kare 0,4-0,9 sn; yakın demet çekimi 3-5 sn. Çok süreçli render ~1-1,5 saat.
- Dikkat: GLSL `pow(negatif, x)` NaN verir ve bloom ile siyah bloklara yayılır; tabanları `clamp` et.
  Poppins'te → ↔ ⁻ ⁴ yok: `T()` ve `card()` bunları DejaVu ile çizer.
- Bölüm 2: `TAIL=14 python3 sesler.py $WORK`, `WORK=$WORK python3 bolum02.py still 12 200`, `... render`,
  `python3 kucuk_resim02.py ../../bolum-02`. Metin zamanlaması `at(sahne, "ifade")` (karakter oranı) ile senaryodan.

## KALITE=2 (görüntü kalitesi testi, 2026-11-28) — yalnız ortam değişkeniyle

`KALITE` tanımlı değilse (ya da 1 ise) motor ve modeller bugünküyle **bire bir aynı** çıktı verir (eski/yeni kodla
KALITE'siz render: Short 6 kare + iki başka Short 6 kare + Bölüm 2 iki kare, piksel farkı 0). Pazartesi 02:00 bölüm ve
07:00 Shorts rutinleri bir şey değiştirmeden çalışır. `KALITE=2` açınca (`gercekci.Q2`):

- **Birikim** (`G.birikim(fn, t, fps)`): kare süresi içinde (t ± 0,5/fps) `KALITE_ALT` (4) alt örnek; her alt örnekte
  kamera Halton(2,3) ile alt piksel kaydırılır (TAA benzeri kenar yumuşatma, 4x MSAA ile 16 konum) ve doğrusal ışıkta
  ortalanır (hareket bulanıklığı). Yazılar birikimden sonra çizildiği için keskin kalır. İsteğe bağlı iç çözünürlük:
  `KALITE_SS=1.5` (Lanczos ile küçültme; varsayılan 1.0, maliyet ×2,25).
- **Gölge**: harita 4096, PCSS (16 örnek engelleyici arama + değişken yarıçaplı 16 örnek PCF, piksel başına döndürülen
  Poisson diski). `ZEMIN_MAT` ve `shadow_box` kuralı aynen geçerli.
- **Ortam ışığı (IBL)**: HDRI indirilemedi (polyhaven / ambientCG ağda 403); gökyüzü gölgelendiricisi (bulutlar dahil)
  512×256 eşdikdörtgen haritaya çizilir → 7 pürüzlülük mip'i (yatayda sarmalı Gauss) + 9 katsayılı küresel harmonik
  ışınım haritası. Yansımalar (metal, su) ve dağınık ortam ışığı bundan gelir. Gök ayarı değişmedikçe önbellekte.
- **Dokular**: indirme yok (ağ kapalı); prosedürel dokulara türev tabanlı normal haritası (Mikkelsen) ve mikro ayrıntı:
  beton (gözenek + 1,25 m'de kalıp/döküm izi + dikey akıntı lekesi), boyalı panel (trapez sac oluğu + ek yeri), çim,
  asfalt (lastik izi), toprak, seramik; su yüzeyine ikinci dalgacık oktavı. Fırçalı metalde kabartma YOK (ince
  çubuklarda kumlanma yaptı), yalnız yavaş değişen pürüzlülük. Ayrıntılar piksel ayak izine göre uzakta söner.
- **Geometri** (`santral.py`, `yakit.py`, sogutma betiği): kule 200×120 bölüm, üst saçak bileziği, taban kirişi,
  kolon kaidesi, sahanlıklı kafesli dış merdiven, uçak ikaz lambaları, iç püskürtme boruları; koruma kabı 192 bölüm +
  havalandırma bacası, ana buhar hatları, ekipman kapağı sahanlığı/merdiveni, kubbe korkuluğu; binalar pahlı gövde,
  parapet, çatı HVAC + fan, iniş boruları, kablo tavası, pencere kasası/kayıtları, çatı merdiveni; tank kubbesi, merdiveni,
  korkuluğu, bantları; çit üst/alt borusu; yakıt demetinde 48 bölümlü çubuk, ızgara karıştırma kanatçıkları, üst başlık
  yaprak yayları. Buhar: 2,4× parçacık (daha küçük/seyrek), alan bükümlü çok oktavlı gürültü, güneşe göre sarma
  aydınlatma + Henyey-Greenstein ileri saçılma (güneşe karşı gümüş kenar).
- **Son işlem**: ACES aynı; kromatik sapma yok; keskinleştirme yok; gren birikimden sonra çok hafif (σ ≈ 0,9).
- Bölüm 2 1440p: `KALITE=2 KALITE_CIKIS=1440` → 3D 2560×1440, yazılar 1920 düzeninden 4/3 ölçekle yeniden çizilir.
  Aralık render'ı: `kalite_test.py <modul> T0 T1 FPS <ses kaynağı mp4> <çıkış>` (KT_WORK, WORKERS, VENC).
- Maliyet ve sonuçlar: `ornek/kalite-testi/RAPOR.md`.

## KALITE=2 · 2. aşama: çevre doldurma (`modeller/cevre.py`, 2026-11-28)

**Kural: Uzak/geniş planda yapı çevresi boş bırakılmaz; cevre_doldur kullanılır (kullanıcı kararı 2026-11-28).**

```
import cevre                                   # yalnız KALITE=2 yolunda; cevre.ACIK = Q2 ve KALITE_CEVRE != "0"
cevre.cevre_doldur(S, merkez, yaricap, tohum, tur, goz=cam.eye, t=t, gol=(cx, cz, yari_x, yari_z),
                   gorus=[(goz, hedef), ...], bos=[(x, z, r), ...], pompa=(x, z), su_mat=None)
```

- `merkez`: ana yapının taban merkezi; `yaricap` içinde arazi düz (saha), dışında 380 m'de tam genlikli hafif tepeler.
  `tur`: `santral_gunduz|santral_gece` (tam saha altyapısı) ya da `kule_*|bina_*` (arazi + bitki + servis yolu).
- Ekledikleri: arazi (ince iç ızgara ±1,5 km + kaba dış ±6 km), sisle solan 3 katman dağ silueti (3,3 / 4,5 / 6,2 km),
  karolu (250 m) ve LOD'lu ağaç/çalı/çim, tarla lekeleri; santral türünde asfalt yollar + şerit çizgileri, otopark ve
  park etmiş araçlar, çevre çiti + güvenlik kapısı (bariyer, sundurma), aydınlatma direkleri, şalt sahası (portal, kesici,
  ayırıcı, izolatör, bara, kumanda binası), ana trafolar + yangın duvarı, iki yöne kafes direkli nakil hatları (sarkan
  iletken, ağaçsız koridor), idari bina, güvenlik kulübesi, depolar, atölye, su tankları, boru köprüleri; `gol` verilirse
  göl çukuru, su yüzeyi, kıyı kumu/taşları, su alma yapısı (+ `pompa` yoksa pompa evi). Canlılık: yolda yavaş 2 araç,
  gündüz kuş sürüsü, karo başına rüzgâr salınımı, bayrak; gece lamba başları, pencereler, uzak kasaba ışıkları.
- `gorus`: videodaki kamera bakış çizgileri; çizgiyi kesen ve alçak kameranın önündeki (300 m, ±38°) ağaçlar konmaz →
  ana yapının önü kapanmaz. Soğutma kulesi betiği bu listeyi `_gorus()` ile plan fonksiyonlarını çizimsiz çalıştırıp toplar.
- `S.shadow_box` dolu alanı kapsayacak biçimde değiştirilir (santral: merkez + (70, 0, -60), 560 m). Bölüm betiği
  sonradan kendi gölge kutusunu yazıyorsa `santral._cevre_acik()` ile atlar (bkz. `bolum02.s1_dis`).
- Zemin malzemeleri ZEMIN_MAT kuralında (koyu, pürüzlülük 1, metal yok); çizgiler parlak değil.
- Bağlı yerler: `santral.plant_pwr(..., goz=, gorus=)` (KALITE=2'de düz çim/eski direkler yerine cevre),
  `stil_3d/render_sogutma_kulesi_3d.py` `santral_sahne`. Yeni bir sahnede geniş plan varsa aynı çağrı eklenir.
- `KALITE_CEVRE=0` → 1. aşama görünümü (karşılaştırma). KALITE'siz çıktı değişmez (piksel farkı 0 doğrulandı).

## KALITE=2 · 3. aşama: ağaç ve yeşil alan (2026-11-29)

`cevre.cevre_doldur` KALITE=2'de artık dallı/kartlı ağaçlar (4 LOD), çok ölçekli çim/tarla zemini, yol kenarı geçişi,
yumuşak kıyı + sığ su + sazlık ve kameraya yakın çim demetleri çizer. Çağrı biçimi değişmedi. Ortam değişkenleri:
`KALITE_YESIL=0` → 2. aşama görünümü (karşılaştırma); `KALITE_YAKINCIM=0` → yakın çim kapalı. Motor: `gercekci.py`
desen 14-24 (yaprak, igne, arazi, kiyi, su_sig, kabuk, ot2, yolkenari) yalnız KALITE=2 şaderinde; normal vektörünün
uzunluğu desene özel veri taşır (bkz. `_fs_yesil`); `Sahne.site_c` saha merkezi/yarıçapı. Karşılaştırma ve süre:
`ornek/kalite-testi/yesil_test.py`, sonuçlar `ornek/kalite-testi/RAPOR.md` (kare süresi ≈ 1,2-1,36×).

## Bölüm 3 (2026-11-29): KALITE=2, 2560×1440, 60 fps, parçalı çizim

- `bolum03.py`: 7 sahne; `FPS = 60` (common3d'deki 30 yerine). Sahne süreleri `$CUES` → `$WORK/cues.json` → `bolum-03/cizim/cues.json`.
  Metin zamanlaması `at(sahne, "ifade")`: bağımsız transkriptin kelime zamanları (`bolum-03/cizim/kelimeler.json`, eleven_scribe_v1)
  varsa ifadenin ilk iki kelimesi aranır (karakter oranı tahminine en yakın eşleşme), yoksa karakter oranı.
- `python3 bolum03.py render_aralik K0 K1 cikis.mp4`: [K0, K1) kareleri (kare = sn × 60), sessiz, `VENC` ile, `WORKERS` süreç,
  dilimler `$DILIM_DIR` (varsayılan `$WORK/aralik_K0_K1`) altında; var olan dilim atlanır (kaldığı yerden devam).
  Bulut dilim rutinleri `bolum-03/cizim/plan.json`'daki 8 aralığı `env` (KALITE=2, KALITE_CIKIS=1440) ve `venc` ile çizer.
- Senaryo biçimi: her sahnede **Seslendirme** (ElevenLabs okunuşu) + **Altyazı metni** (normal yazım, aynı cümle sayısı) +
  **3D görsel**. `altyazi.py` Altyazı metni varsa metni oradan, zamanı seslendirme cümlelerinden alır (cümle sayısı eşit olmalı).
- Yeni modeller: `modeller/kontrol.py` (kontrol çubuğu kümesi `rcca`, kapak üstü sürücü mekanizmaları `crdm`, beton biyolojik
  kalkan `kalkan`), `modeller/arac.py` (pahlı gövdeli binek araç, jant, far/stop; `santral.car` eski sahneler için duruyor).
  `santral.plant_pwr(..., arac=False)`: santralin kendi hareketli aracı kapatılır (varsayılan True → eski çıktı aynı).
- Kesitler: `yakit.vessel(cut=1.0)` ve `kontrol.kalkan(cut=1.0)` +z yarısını açar (kamera +z tarafında). `cut=0.5` yalnız −x
  yönünde 90° dilim açar. Kap kubbesinde güneş lekesi oluşmasın diye `bolum03.mat_kap` daha mat çelik (pürüzlülük 0,78) kullanır.
- Poppins'te ↑ ↓ yok ve `T()`/`card()` bunları çizmez: ekranda "artar / düşer / azalır" yazılır.
- Küçük resim: `KALITE=2 KALITE_CIKIS=1440 python3 kucuk_resim03.py ../../bolum-03`.

## 4. aşama (2026-11-29): Dünya, bulut, kozmik ışın, uçak modelleri

Yeni, yeniden kullanılabilir modüller `modeller/` altında. Mevcut betikler bunları çağırmaz; KALITE'siz çıktı bire bir aynı
(6 kare + Bölüm 2 t = 4, piksel farkı 0). Motor değişikliği yalnız iki isteğe bağlı kanca:
`S.arka = fn(R, S, cam)` (gökyüzü yerine tam ekran arka plan; `R.ms` bağlı, derinlik 1,0) ve
`S.on_cizim = fn(R, S, cam)` (parçacıklardan sonra, derinlik testi açık / yazımı kapalı). Atanmazsa motor eski yoldan geçer.

- `arka.py`: `gurultu_hacmi()` (128³ RGBA dösenebilir Perlin-Worley + Worley fbm, ~7 sn bir kez; `~/.cache/nukleer_arsiv/`,
  `NA_ONBELLEK` ile değişir, atomik yazım → çok süreçli render güvenli), `doku3d(R)`, `program(R, ad, fs)`, `kamera(prog, cam)`,
  `ara_hedef`, `kopyala`. Göz ışını `invP` + `kamR` ile kurulur (inv(VP) ile uzak düzlemden kurmak float32'de ekranda kare
  bloklar üretiyordu).
- `bulut.py`: `bulut_denizi(S, irtifa=11000, taban=6200, tepe=8200, kaplama=0.6, tip=0.55, t=0, gunes=None,
  ruzgar=(14,0,5), olcek=1.0, adim=200, parlaklik=1.0, ortam=1.0, yer=True, yer_y=0, pus=None, su=0.55,
  kaplama_olcek=26000, sekil_olcek=5200, ayrinti_olcek=420, sonum=0.05, gunes_col=(2.6,2.5,2.35), gunes_disk=0, uzak=160000)`.
  Metre birimi. Seyirde uçak bulut denizinin üstünde; alçakta `irtifa=göz y, taban=1700, tepe=2900, tip=0.95, yer=False`
  (yeri motor nesneleri / `cevre` çizer). `S.sun_*`, `S.sky_*`, `S.gnd` (IBL alt yarıküre: bulut üstünde parlak), `S.fog`
  de ayarlanır. Uçak hızıyla akış: `ruzgar=(230, 0, 6)` (+x uçuşta bulutlar geriye akar).
- `dunya.py`: `dunya(S, merkez=(0,0,0), R=6371, t=0, donme=0.02, bulut_donme=0.026, faz=0, eksen_egim=0.41,
  gunes=(0.8,0.25,0.5), gunes_siddet=22, yildiz=1, sehir=1.6, parlama=1, bulut=1, poz=1, kabartma=4, atm_olcek=1)`;
  `alan_cizgileri(S, merkez, R, gorunurluk=1, Lar=(2.0,2.9,4.1), n_boylam=6, kalinlik=None, egim=0.18, t=0)`.
  km birimi önerilir (`Cam(..., near=50, far=400000)`). Haritalar (4096×2048: yüzey RGB, ek RGBA, bulut) ilk çağrıda ~65 sn,
  sonra önbellekten. Dünya `gl_FragDepth` yazar: alan çizgileri arkada doğru gizlenir. Alan çizgisi mesh'leri önbellekli
  (eski betikteki gibi her karede yeni anahtar üretmez).
- `kozmik.py`: `kesit(S, t, oran=7, x_yari=11, seed=7, sabit=(), genislik=1.5, guc=3.2, isik=1, flash=True, parl=1,
  iz_boyu=9, iz_guc=0.16)`, `kamera(alt=-1.6, ust=40, x=0, fov=26)`, `olcek_ciz(img, cam, x=-9.8, isaretler=((0,"0 km"),
  (11,"≈ 11 km")), yaz=fn(img, metin, x, y))`, `saganak(seed, x0, E0)`, `yagmur(t, ...)`, `yogunluk_profili()`.
  km birimi, y = irtifa. `sabit=[(başlangıç_sn, x_km, E_GeV)]` büyük sağanak yerleştirir. Benzetim: atmosfer derinliği
  X = 1030·e^(−y/7,2) g/cm², hadron λ ≈ 90-110, EM X0 = 37 g/cm², kritik enerji 0,16 GeV, muon 2 MeV/(g/cm²).
  Zaman ortalamalı iz yoğunluğu 8-12 km'de en çok, yerde ~%11 (tepeye göre).
- `ucak.py`: `ucak(S, T, t=0, flap=0, aileron=0, teker=0, isik=1, buhar=0, fan_hiz=2.5, ayrinti=True)`. Burun +x, sağ kanat +z,
  metre; `T` ölçek içerebilir (kozmik kesitte `TRS(..., s=0.048)` km'de ~3 km simge). `kanat_plan(z)`, `kesit(x)`, `yuzey(x, th)`
  yardımcıları kamera kapsamı hesabı için dışarıdan kullanılabilir.

Örnek / karşılaştırma: `ornek/kalite-testi/gorsel_test.py` (`KALITE=2 python3 gorsel_test.py hepsi CIKIS`), sonuçlar ve kare
süreleri `ornek/kalite-testi/RAPOR.md` → "4. aşama".

Kare süresi (KALITE=2, 4 alt örnek, 1080×1920, 4 çekirdek, önbellek dolu): Dünya 2,4-3,8 sn; kozmik kesit 3-3,7 sn;
uçak gök fonunda 3,8 sn; bulut denizi + uçak 11-16 sn (bulut ray-marching kare süresinin ~%70'i); kalkış (cevre + bulut)
~15 sn. KALITE'siz (tek örnek): ucak-1 2,3 sn, kozmik 1,3 sn, Dünya 0,7 sn.

KALITE=2 test sonuçları (2026-12-12, ayrıntı `ornek/kalite-testi/RAPOR.md`): Short 60 fps ≈ 12,7 sn/kare/süreç (eski 1,34),
4 süreçte ≈ 3,6 saat; Bölüm 2 1440p ortalama 67,5 sn/kare/süreç (yakın demet 180 sn'ye kadar) → 10 dk bölüm bu makinede
≈ 84 saat, tek oturumda bitmez (yerel GPU önerilir). 1440p crf 18 ≈ 18 Mb/s: uzun bölüm 95 MB'a sığmaz; tam kaliteli
mp4 `split -b 90M -d -a 2 x.mp4 x.mp4.part` ile parçalanıp yerelde `cat x.mp4.part* > x.mp4` ile birleştirilir.

modeller/voyager.py (2026-12-20): arac(S,T,sicak,cihaz,manyeto), rtg_yer(i), rtg_kesit(S,T,t,isi,akim). Uzayda genis los dolgu parcaciklari
yalniz S.parca_maskesiz=True ile; aksi halde parcaciklar birbirini keser ve gokyuzunde keskin yay kenarlari cikar.

modeller/turler.py + bolum10.py (2026-12-25): bwr_kap, kandu, kandu_demet, yakit_makinesi, molekul, grafit_gaz, kure_yatak, kure_kesit,
parcacik_kesit, sodyum_kap, modul, yuzer_santral, kamyon, motor, kalem, ilk_yigin, tuz_dongusu, portal_vinc. Parcaciklar saydam (alpha) yuzeyin
arkasinda kalirsa gorunmez: yuzeyin onune (z) konmali. Yakin planda B.kab_ici cekirdegi parlar: bolum10.kab_ici_m kullan.
SSAO hatasi (2026-12-25): kamera ufka paralel ya da yukari bakinca gercekci.py zemin normalini ters ceviriyor, zemin aniden kararip aciliyor.
Cozum bolum10.py'de (G.FS_SSAO yamasi: dot(n, p) > 0 ise n = -n); motora alinmadi, yeni betiklerde ayni yama kullanilabilir.
