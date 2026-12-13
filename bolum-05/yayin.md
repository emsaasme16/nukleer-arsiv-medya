# Bölüm 5 · Yayın bilgileri (YouTube)

Bu dosya yükleme yapmaz; yükleme kullanıcının bilgisayarındaki görev tarafından yapılır.

- **Video:** bolum-05/video/parcalar.txt (parçalar sırayla birleştirilir)
- **Biçim:** 2560×1440, 60 fps, KALITE=2; süre 9:37,3 (34.639 kare). Çizim planı: `bolum-05/cizim/plan.json`; ses: `bolum-05/cizim/mix-wav/parcalar.txt` (mix.wav, GitHub 100 MB sınırı nedeniyle 2 parça; sırayla birleştirilir).
- **Küçük resim:** `bolum-05/kucuk-resim-1.png` (birincil: "REAKTÖRÜN İÇİ"), `bolum-05/kucuk-resim-2.png` (alternatif: "193 DEMET")
- **Altyazı:** `bolum-05/altyazi-tr.srt` (Türkçe)
- **Kategori:** Eğitim
- **Kitle:** Çocuklara özel değil
- **Yapay zekâ kullanımı (değiştirilmiş ya da yapay içerik):** Evet (seslendirme yapay ses; görüntüler bilgisayarla üretilmiş 3D)
- **Ücretli tanıtım:** Yok

## Başlık

Nükleer Reaktörün İçinde Ne Var? Çekirdekte Kim Ne İş Yapar | Nükleer Arşiv Bölüm 5

(Alternatif: Reaktör Kabı, Kontrol Çubukları ve Pompalar: Basınçlı Su Reaktörü Nasıl Çalışır? | Nükleer Arşiv Bölüm 5)

## Açıklama

```
Bir nükleer santralin kubbesinin altında, çelik bir kabın içinde neler oluyor? Nükleer Arşiv'in beşinci bölümünde basınçlı su reaktörünün içini geziyoruz: sökülebilir kapaklı reaktör kabı ve 193 yakıt demeti; nötronları yavaşlatan ve ısıyı taşıyan su; nötron yutan kontrol çubukları ve SCRAM; dakikada yaklaşık 100.000 galon su döndüren reaktör soğutma pompaları; birincil ve ikincil suyu karıştırmadan buhar üreten buhar üreteci ve basıncı ayarlayan basınçlandırıcı. Benzetmemiz: hız tümseği ve trafik polisi.

Seslendirme yapay ses ile yapılmıştır.

Bölümler:
00:00 Kubbenin altında
01:05 Çelik kap ve çekirdek
02:24 Hız tümseği: su
03:46 Trafik polisi: kontrol çubukları
05:13 Bir su damlasının yolculuğu ve pompa
06:47 Buhar üreteci ve basınçlandırıcı
08:28 Özet ve sıradaki bölüm

Kaynaklar:
- ABD Enerji Bakanlığı (DOE), "NUCLEAR 101: How Does a Nuclear Reactor Work?": https://www.energy.gov/ne/articles/nuclear-101-how-does-nuclear-reactor-work
- ABD Nükleer Düzenleme Kurulu (NRC), "Pressurized Water Reactors": https://www.nrc.gov/reactors/power/pwrs
- ABD Nükleer Düzenleme Kurulu (NRC), "Reactor Concepts Manual: Pressurized Water Reactor Systems": https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/04.pdf
- ABD Nükleer Düzenleme Kurulu (NRC), sözlük "Moderator": https://www.nrc.gov/education-regulatory-research/glossary/moderator
- ABD Nükleer Düzenleme Kurulu (NRC), sözlük "Control rod": https://www.nrc.gov/education-regulatory-research/glossary/control-rod
- ABD Nükleer Düzenleme Kurulu (NRC), sözlük "Scram": https://www.nrc.gov/education-regulatory-research/glossary/scram
- ABD Nükleer Düzenleme Kurulu (NRC), sözlük "Reactor core": https://www.nrc.gov/education-regulatory-research/glossary/reactor-core

Önceki: Bölüm 4 · Yakıt: madenden peletlere
Sıradaki: Bölüm 6 · Isıdan elektriğe

#NükleerArşiv #nükleer #atom #fizik #bilim #keşfet #keşfetbeniöneçıkar #eğitim #trending
```

## Etiketler

nükleer arşiv, reaktör, nükleer reaktör, reaktörün içi, basınçlı su reaktörü, PWR, reaktör kabı, reaktör çekirdeği, yakıt demeti, kontrol çubuğu, SCRAM, moderatör, yavaşlatıcı, soğutucu, reaktör soğutma pompası, buhar üreteci, basınçlandırıcı, birincil devre, bor, nükleer santral, nükleer enerji, nükleer fizik, fizik, bilim, 3D animasyon, Türkçe bilim

## Bitiş ekranı

Son ~18 saniyede (yaklaşık 09:19'dan sonra) ekranın sol yarısında "BÖLÜM 6: ISIDAN ELEKTRİĞE · YAKINDA" ve kaynaklar kartı var; sağ yarı YouTube bitiş ekranı öğeleri (abone ol, sonraki video) için boş bırakıldı.

## Üretim notu

- Seslendirme: ElevenLabs Eleven v4, ses "Can Seçkin" (voice_id rSuyucEH95GpZEfLV0AM), perde kaydırma yok; 7 sahne, her biri tek take. Ses flow'u: Xn9vU08HFdkrc2l2EhbU.
- Dinleme kontrolü (bağımsız, ayrı flow 7Je2PXtXGJoG95nxb9j6, eleven_scribe_v1): transkriptler `bolum-05/cizim/transkript.json`, kelime zamanları `bolum-05/cizim/kelimeler.json`.
- Sahne başlangıçları (sn): `bolum-05/cues.json`.
- Kod: `pipeline/uzun_3d/bolum05.py` (`render_aralik`), yeni modeller `pipeline/uzun_3d/modeller/birincil.py` (kesitli kap iç donanımı, çekirdek fıçısı, üst iç donanım, buhar üreteci, reaktör soğutma pompası, basınçlandırıcı, tahliye tankı, dört döngülü yerleşim) ve `modeller/sehir.py` (gece caddesi, hız tümsekleri, trafik polisi).
