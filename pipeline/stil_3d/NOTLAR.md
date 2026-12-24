# 3D görsel dil (pipeline/stil_3d)

Beş Short'un görüntüsü bu klasörle yeniden üretildi (2026-11-25). Ses, metin, rakamlar ve sahne
zamanları eski koddakiyle aynıdır; yalnızca görsel dil değişti. Ekranda alt not yoktur; son kartta
kaynak adları ve `DEVAMI KANALDA · BÖLÜM 1` yazar.

## Dosyalar

- `gl3d.py`: gerçek 3D katman. moderngl + EGL (başsız, Mesa llvmpipe). Küre, yuvarlak kenarlı kutu,
  silindir, simit (torus), koni ve boru (muz) mesh'leri; örnekli (instanced) çizim; Lambert +
  Blinn-Phong, fresnel kenar ışığı, metal, şerit/bant deseni, 4x MSAA. Dünya koordinatı piksel
  uzayıdır (x sağa, y aşağı); kamera düzken z=0 düzlemi ekranla 1:1 örtüşür, böylece eski 2D sahne
  koordinatları doğrudan kullanılır. `Cam(yaw, pitch, dolly, pivot, shift)` yörünge/dolly verir.
- `common3d.py`: ortak modül. `Frame` katman sırası: arka plan (lacivert degrade, vinyet, hacimsel
  ışık huzmeleri, paralakslı toz: uzak/yakın katmanlar bulanık = alan derinliği) → 2D alt katman →
  3D katman + yumuşak gölge → glow + bloom → yazılar (her zaman en üstte, koyu konturlu) → hafif gren.
  `source_card()` son kart, `render_video()` çok süreçli dilimli kodlama + `concat -c copy` + ses.
- `render_atom_3d.py` (atomun-kutlesi-nerede, zaman çizelgesi `../short1_atomun_kutlesi/tl3.py`)
- `render_kuvvet_3d.py` (cekirdek-neden-dagilmiyor), `render_muz_3d.py` (muz-radyoaktif-mi)
- `render_kalkan_3d.py` (radyasyon-neyle-durur), `render_yakit_3d.py` (kullanilmis-yakit-ne-kadar-yer-kaplar)

## Kurulum

```
python3 -m pip install numpy scipy opencv-python-headless moderngl
python3 -m pip install --ignore-installed pillow
apt-get install -y libegl1 libosmesa6 libgl1-mesa-dri
# Poppins (Regular, Medium, SemiBold, Bold, ExtraBold, Light) ~/.fonts altına, sonra fc-cache -f
```

## Çalıştırma

Ses yeniden üretilmez; mevcut videodan alınır:

```
mkdir -p /tmp/ses
ffmpeg -i ../../muz-radyoaktif-mi.mp4 -vn -c:a copy /tmp/ses/muz-radyoaktif-mi.m4a
cd pipeline/stil_3d
WORK=/tmp/r3d/muz python3 render_muz_3d.py still 1.5 10.5 33     # kare kontrolü (PNG)
WORK=/tmp/r3d/muz python3 render_muz_3d.py render                 # tam video
```

`render` 4 süreçte 16 dilim kodlar (libx264, crf 18, yuv420p, preset medium), `concat -c copy` ile
birleştirir, sesi `-c:a copy` ile ekler ve `-movflags +faststart` yazar. Çıktı:
`$WORK/<video-adi>.mp4` (ortam değişkenleri: `WORK`, `AUDIO`, `OUTMP4`, `WORKERS`).
Kare sayıları orijinal videolarla aynıdır (1146, 1095, 1095, 1575, 1680). 4 çekirdekte bir video
yaklaşık 2-4 dakika sürer. EGL açılmazsa `libegl1` / Mesa paketleri eksiktir.

## Gerçekçi dikey 3D Shorts (2026-11-26'dan itibaren)

Kullanıcı kararı: tesis, cihaz ve olaylar gerçekçi sinematik 3D ile; soyut küre yalnızca atom altı ölçekte. Videoda
uyarı/alt not yok ("canlandırma", "şematik", "yapay ses" vb.); yapay ses bilgisi yalnızca platform açıklamasında.

- `dikey_kit.py`: `../uzun_3d/gercekci.py` motorunu (PBR, gölge, SSAO, sis, alan derinliği, bloom) ve
  `../uzun_3d/modeller/` modellerini 1080×1920'ye uyarlar (yüklenirken `gercekci.W, H = 1080, 1920`). Yazılar bu
  klasördeki `common3d.py` (T / pill / blit) ile. Yardımcılar: `path` (Catmull-Rom kamera; anahtarlar çok farklı
  uzaklıktaysa aşar, makro çekimlerde açık yörünge kullan), `shots` (çapraz geçiş), `lines` (üst başlıklar, y 380-620),
  `cardl` (rakam kartı), `stamp` (MİT / GERÇEK damgası), `end_card` (kaynaklar + `DEVAMI KANALDA · BÖLÜM N`),
  `m_rock` (kömür/taş parçası), `render` (24 dilim, 4 süreç, crf 19, `mix.wav` ile AAC 192k).
- Ses: tek mp3 `$WORK/ses/sahne_01.mp3` → `TAIL=5.5 python3 ../uzun_3d/sesler.py $WORK` (doğal zincir, perde kaydırma
  yok, -14 LUFS). Metin zamanları `ffmpeg -af silencedetect=n=-36dB:d=0.16` sınırlarından elle `Z` sözlüğüne yazılır.
- Konu betikleri: `render_uranyum_komur_3d.py` (uranyum-komurun-milyonlarca-kati-enerji-verir-mi),
  `render_kayip_kutle_3d.py` (kayip-kutle-nereye-gider), `render_uranyum_bolunur_3d.py` (uranyumun-hepsi-bolunur-mu).
- Çalıştırma: `WORK=/tmp/s1 python3 render_uranyum_komur_3d.py still 1 9 20` (kare kontrolü), sonra `... render`
  → `$WORK/<ad>.mp4`. 4 çekirdekte bir video ≈ 15-25 dk.

- Zemin/yer düzlemleri mat: speküler düşük, bloom zemine uygulanmaz — kullanıcı 2026-11-27 parlama şikayeti.
  `dikey_kit.ZEMIN_MAT` (koyu ton, pürüzlülük 1.0, metal 0) yer düzlemlerinde varsayılan; açık gri beton döşeme
  kullanma. `shadow_box` yarıçapı zemin döşemesini tamamen kapsamalı, yoksa gölge haritası sınırında keskin
  aydınlık takozlar oluşur (ay-bir-stadyuma-sigar-mi v2: 160 → 300).
- Kelime kelime altyazı (2026-11-27): `altyazi_kelime.py` (`Altyazi(words.json, ofset, vurgu, degistir)`; alttan %28,
  sağda 140 px boşluk, 1-3 kelime, Poppins ExtraBold 72, vurgu #3fd0ff / #ffb547 kutu, sesteki okunuş `degistir` ile
  normal yazıma döner). Örnek kullanım ve parlama ölçümü (`... olc`): `render_sogutma_kulesi_3d.py` →
  `ornek/yeni-kurallar-ornegi.mp4`.
- KAPANIŞ (kullanıcı seçimi 2026-11-28, kesin): metin [curious] ile başlar; son cümle tam olarak "[calm] Devamı kanalda. Takip et, kaçırma." (kapanıştan hemen önce [calm] etiketi, iki ayrı cümle). Başka duygu etiketi ([warmly], [excited], [softly]) yok. Referans kayıt: flow ZMWmxdkHR2yJopH7fBR2 / generation V6nmZzF1KrHlova21s8g.
- `altyazi_kelime.Altyazi` vurgu listesinde bir cümleye demet verilebilir (`("yükselir", "16 km")`).
- Parlaklık eşitleme (2026-11-28, `render_reaktor_kritik_3d.py`): gündüz dış plan (ort. ~135) ile koyu atom ölçeği (~22)
  arasındaki kesmeler 0,5 sn'de %20 sıçrama sınırını aşıyordu. Çözüm: atom sahnesinin zemini açıldı (S.bg lacivert,
  ort. ~51), dış planlar poz 0,8; sonra `NORM=0 ... olc` ile ham eğri ölçülür, `hedef_hesapla()` log parlaklıkta
  ileri/geri kırpmanın (0,5 sn'de ≤ %14) ortalamasını `HEDEF` listesine yazar, `esitle()` her kareyi bu hedefe kazanç
  (< 1) ya da gama (> 1, beyazı patlatmaz) ile çeker. Son kart karartması 4 sn'ye yayıldı. Sonuç: en kötü %0,97 / %17,6.

## KALITE=2 (2026-11-28 kalite testi)

Ayrıntı: `../uzun_3d/NOTLAR.md` → "KALITE=2". Ortam değişkeni yoksa çıktı değişmez. Short için:

```
ffmpeg -i ../../sogutma-kulesi-duman-mi.mp4 -vn -c:a pcm_s16le $WORK/mix.wav        # ses mevcut videodan
KALITE=2 FPS=60 LP_NUM_THREADS=1 WORK=$WORK OUTMP4=cikis.mp4 \
  VENC="-c:v libx264 -preset slow -crf 16 -profile:v high -pix_fmt yuv420p -g 120" \
  python3 render_sogutma_kulesi_3d.py render
```

`FPS` yalnız KALITE=2'de okunur (zaman çizelgesi saniye tabanlı; kare sayısı ölçeklenir, ses/altyazı zamanı aynı).
`VENC` verilirse `dikey_kit.render` kodlama ayarlarını ondan alır. `dikey_kit.shots` KALITE=2'de 3D katmanı
`G.birikim` ile alt örneklerden toplar.

- 2. aşama (2026-11-28, çevre doldurma): **Uzak/geniş planda yapı çevresi boş bırakılmaz; cevre_doldur kullanılır
  (kullanıcı kararı 2026-11-28).** Santral/kule/bina gösteren Short'ta KALITE=2 yolunda
  `cevre.cevre_doldur(S, merkez, yaricap, tohum, tur, goz=cam.eye, t=t, gorus=..., gol=...)` çağrılır (örnek:
  `render_sogutma_kulesi_3d.py` → `santral_sahne`, `_gorus`). Kullanım ve parametreler: `../uzun_3d/NOTLAR.md` →
  "2. aşama: çevre doldurma". Karşılaştırma için `KALITE_CEVRE=0`.
- 3. aşama (2026-11-29, ağaç ve yeşil alan): `cevre_doldur` kullanan Short'lar (soğutma kulesi, reaktör kritik, uçak
  radyasyon) KALITE=2'de yeni ağaç/çim/kıyıyı kendiliğinden alır; betik değişikliği gerekmez. Eski görünüm:
  `KALITE_YESIL=0`. Ayrıntı: `../uzun_3d/NOTLAR.md`, `ornek/kalite-testi/RAPOR.md`.

## Dünya / bulut / kozmik ışın / uçak modelleri (2026-11-29, 4. aşama)

Ayrıntı ve fonksiyon imzaları: `../uzun_3d/NOTLAR.md` → "4. aşama". Mevcut Short betikleri bu modelleri kendiliğinden
KULLANMAZ (çıktıları değişmez); yeni Short'ta `dikey_kit` içe aktarıldıktan sonra:

```
from dikey_kit import *
import bulut, dunya, kozmik, ucak            # ../uzun_3d/modeller yolda

def sh_seyir(u, t):                            # bulut denizinin üstünde seyir (metre)
    P = np.array((0.0, 11000.0, 0.0)); S = Sahne()
    bulut.bulut_denizi(S, irtifa=11000, t=t, gunes=(-0.45, 0.42, 0.75), ruzgar=(230, 0, 6))
    S.exposure, S.bloom, S.bloom_th, S.shadow_box = 0.6, 0.22, 2.5, (tuple(P), 40)
    ucak.ucak(S, TRS(tuple(P)), t=t)
    return ciz(S, Cam(tuple(P + (-150, 22, 135)), tuple(P + (4, -8, 0)), fov=40, near=0.3, far=250000), t)

def sh_dunya(u, t):                            # uzaydan Dünya (km)
    S = Sahne(); dunya.dunya(S, t=t, faz=1.0); dunya.alan_cizgileri(S, gorunurluk=0.8, t=t)
    S.exposure, S.bloom, S.bloom_th, S.ssao, S.shadow = 1.0, 0.3, 2.0, 0.0, False
    return ciz(S, Cam((-20000, 9000, 46000), (0, 0, 0), fov=38, near=50, far=400000), t)

def sh_kozmik(u, t):                           # hava sağanağı yan kesiti (km); ölçek yazısı frame() içinde
    S = Sahne(); kozmik.kesit(S, t)
    ucak.ucak(S, TRS((3, 11, 1), s=0.048), t=t, isik=0, ayrinti=False)
    return ciz(S, kozmik.kamera(), t)
# frame(): img = shots(...); kozmik.olcek_ciz(img, kozmik.kamera(), yaz=lambda im, s, x, y: label(im, s, x + 70, y, 1, 40, WHITE, F_B))
```

Kurallar: tek model (uçak, Dünya) kadraj genişliğinin %60'ını geçmez (`ornek/kalite-testi/gorsel_test.py:ucak_kapsama`);
motor yakın çekimi yerine kanat üstü bakış (`ucak-2` örneği). PARLAMA YOK: örnek karelerde ≥245 piksel oranı en çok %0,19.
Kare süresi: bulut denizi + uçak 11-16 sn / kare (KALITE=2, 4 alt örnek); 60 fps 50 sn'lik Short ≈ 3000 kare → 4 çekirdekte
~9-13 saat. Gerekirse `bulut_denizi(..., olcek=0.5)` (ara doku + bikubik büyütme; bulut-1 karesi 13,3 → 5,3 sn, bulutlar hafif yumuşar).

## Yeni ortak parçalar (2026-12-19)

- `../uzun_3d/modeller/gunes.py`: `gunes(S, R, t)` (S.arka; hareketli granüller, kenar kararması, taç) ve `plazma(S, t, guc)`
  (S.on_cizim; D kesitli simitte hacimsel plazma). Örnek: `render_fuzyon_3d.py`.
- `../uzun_3d/modeller/tokamak.py`: kesitli tokamak (`tokamak(S, t, kes=(merkez, yarı açı))`, `salon`, `ortam`). Bölüm 20 için hazır.
- `S.parca_maskesiz = True`: parçacık çizilirken derinlik yazımı gerçekten kapanır. moderngl'de `ctx.depth_mask` etkisizdir; bu
  yüzden aynı düzlemdeki parıltı/buhar diskleri birbirini maskeler (koyu diskler, keskin yay izleri). Varsayılan değişmedi; yeni
  sahnelerde aç.
- Alçak kamerada yerde dikdörtgen koyu leke görünürse neden SSAO'dur: `S.ssao = 0.0` (dış plan) yeterli.
- `cevre_doldur` arazisiyle aynı yükseklikteki zemin döşemesi titrer (yeşil çizgiler): döşemenin üst yüzünü ≥ 0,15 m yap.
- `T()` ok işaretini (→) çizmez (kutu çıkar); iki nokta ya da yazı kullan.
- Kule vinç, yükselen silindir yapı ve belge masası: `render_santral_insaat_3d.py`; ışıklı yarılanma panosu: `render_yarilanma_3d.py`;
  numaralı merdiven ve tambur sismograf: `render_ines_3d.py`.
- Kapanış sesi: anlatım perdesi ~157-163 Hz olduğunda V1 (141 Hz) sınırı tutmuyor; V2 (kullanilmis-yakitta-yuzde-90 videosunun v2
  kaydı, 148 Hz) kullanıldı.

## Havuz ve denizaltı sahneleri (2026-12-20)
- Saydam yüzey derinlik yazar: arkasında kalan parçacık ışıması (kind=0) silinir ya da çizgiyle kesilir. Işıma camın önüne konur; havuzda su yüzeyi düzlemi kullanılmaz.
- Geniş deniz tabanında ssao=0 ve pat="beton" kullan; ssao ile "toprak" deseni birlikte siyah kırıklar çıkardı.
- Poppins'te "→" yok (kutu çıkar); ekran yazısında ok kullanma.
- Yeni modeller: uzun_3d/modeller/cerenkov.py (havuz kalbi, uçak, şok konisi, su molekülleri), denizalti.py (gövde, kesit, reaktör, türbin, dizel).

## Saydam cam ve ışınlama sahneleri (2026-12-20, ikinci tur)
- Saydam (alpha < 0,999) döner yüzey derinlik yazmadan, ağ sırasıyla çizilir: önce arka yarı, sonra ön yarı çizilmeli ve nesne döndürülmemeli; yoksa kenarda dişli iz çıkar. Örnek: `bardak._oluklu`.
- Güçlü turuncu emisyon ton eşlemede sarıya kayar.
- Kamera yolunun önünden geçen direk kadrajı bütünüyle kapatabilir; yalnız arka direği çiz.
- Yeni modeller: uzun_3d/modeller/col.py, tarih.py, bardak.py, isinlama.py. `doz.insan` için `uzun_kol` ve `eller` parametreleri eklendi.

## Saydam kap, mücevher ve vana sahneleri (2026-12-23)
- Saydam cam/vücut içindeki parçacık (S.particle) silinir; ışıklı katı küre kullan (`render_teknesyum_3d.tane`).
- `modeller/mucevher.py`: fasetli taş (`tas(S, T, goz, renk(k))`, k: 0 turuncu, 1 mavi), `yuzuk`, `dis`. Kameranın konumu (goz) verilmeli.
- `render_turbin_hiz_3d.py`: türbin rotoru (`rotor`), buhar vanası kesiti (`buhar_vanasi`), kopan iletim hattı. `render_teknesyum_3d.py`: gama kamera odası, molibden üreteci, saydam vücut.
- Görünen dönüş hızı kanat adımının yarısından az olmalı (kare başına), yoksa rotor geriye dönüyor gibi görünür.
- `ck.hav` havuzunda kamera duvarın içinde (yarıçap < 3,6) kalmalı; dışarıdan bakınca kare kararır.

## 2026-12-24 (ikinci parti): yeniden kullanılabilir sahneler
- `render_santral_80_yil_3d.dosya(u, t, bas, buyuk, alt, e0, e1, g0, h)`: masadaki dosyada büyük sayı; `sutunlar`: yükselen sütunlar. Büyük rakamın kenarı tırtıklı çıkarsa betikte `L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)`.
- `modeller/kapak.py`: reaktör kapağı, oyuk, kesit. `render_kapak_oyugu_3d.sh_vinc(2.8 - 1.5*u, t)`: kapak kalkar (söküm).
- `render_sg_borulari_3d`: boru aynası, incelen boru kesiti. `render_radyum_saat_3d`: `kadran`, `firca`, `kap`, `vitrin`, `atolye(dolu=0/1)`.
- `render_mufettis_3d`: `pm` (pompa odasında müfettiş; figs = x, z, yön, hız), `yemek`, `sh_150` (kalabalık). `render_sokum_3d`: `sh_yol` (iki tabela), `kesim` (boru kesen işçi, kıvılcım), `sh_az` (azalan sütunlar), `sh_kasa`, `sh_mal`, `arazi`.
- `render_kampus_reaktoru_3d`: `hu` (havuz + platformda öğrenciler), `kampus`, `dallar` (dört etiketli stant). `render_bileklik_3d`: `bant`, `olcum`, `kol`, `sh_deri`, `cop`. `render_mum_yangini_3d`: `galeri(yanik, vurgu, sargi)`, `alev(koyu=1: yangın)`, `mumluk`, `sh_saat`.
- Kadraj dersleri: yazı kutusu üst %17-37'yi kaplar, kişi ve etiketler onun altında kalacak biçimde bakış noktası yükseltilir; yan yana iki nesnede kamera uzaklığı ≥ genişliğin 3 katı; zemine yakın etiket levhasının alt kenarı zeminin üstünde olmalı.
- `araclar/zincir.sh <ad> <önceki ad>` (is klasörü): render'ları sırayla çalıştırır, her biri bitince ayrı bildirim gelir.
