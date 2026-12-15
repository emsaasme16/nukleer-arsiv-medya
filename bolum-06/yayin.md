# Bölüm 6 · Yayın bilgileri (YouTube)

Bu dosya yükleme yapmaz; yükleme kullanıcının bilgisayarındaki görev tarafından yapılır.

- **Video:** bolum-06/video/parcalar.txt (parçalar sırayla birleştirilir)
- **Biçim:** 2560×1440, 60 fps, KALITE=2; süre 9:50,5 (35.431 kare). Çizim planı: `bolum-06/cizim/plan.json`; ses: `bolum-06/cizim/mix-wav/parcalar.txt` (mix.wav, GitHub 100 MB sınırı nedeniyle 2 parça; sırayla birleştirilir).
- **Küçük resim:** `bolum-06/kucuk-resim-1.png` (birincil: "ISIDAN ELEKTRİĞE"), `bolum-06/kucuk-resim-2.png` (alternatif: "SADECE ÜÇTE BİR?")
- **Altyazı:** `bolum-06/altyazi-tr.srt` (Türkçe)
- **Kategori:** Eğitim
- **Kitle:** Çocuklara özel değil
- **Yapay zekâ kullanımı (değiştirilmiş ya da yapay içerik):** Evet (seslendirme yapay ses; görüntüler bilgisayarla üretilmiş 3D)
- **Ücretli tanıtım:** Yok

## Başlık

Nükleer Santral Elektriği Nasıl Üretir? Isıdan Elektriğe | Nükleer Arşiv Bölüm 6

(Alternatif: Türbin, Jeneratör ve Soğutma Kulesi: Isının Sadece Üçte Biri Neden Elektrik Olur? | Nükleer Arşiv Bölüm 6)

## Açıklama

```
Bir nükleer santral, ocakta kaynayan bir çaydanlık ve buharla dönen bir fırıldakla aynı fikirle çalışır. Nükleer Arşiv'in altıncı bölümünde buharın peşinden gidiyoruz: ana buhar hattı, yüksek ve alçak basınç türbinleri, mıknatısın bobin içinde döndüğü jeneratör, binlerce tüplü ve vakumla çalışan yoğuşturucu, besleme suyu ısıtıcıları ve pompalar, deniz suyu ve soğutma kuleleri. Kulenin tepesindeki beyaz bulut nedir? Ve reaktörde üretilen ısının neden yalnızca yaklaşık üçte biri elektriğe dönüşür? Benzetmemiz: kaynayan su ve pervane.

Seslendirme yapay ses ile yapılmıştır.

Bölümler:
00:00 Çaydanlık ve fırıldak
01:25 Buhar hattı ve türbin
02:42 Jeneratör: mıknatıs ve bobin
04:00 Yoğuşturucu ve döngünün kapanması
05:28 Soğutma kulesi ve beyaz bulut
06:59 Enerji nereye gidiyor?
08:32 Özet ve sıradaki bölüm

Kaynaklar:
- ABD Nükleer Düzenleme Kurulu (NRC), "Reactor Concepts Manual: Nuclear Power for Electrical Generation": https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/01.pdf
- ABD Nükleer Düzenleme Kurulu (NRC), "Reactor Concepts Manual: Pressurized Water Reactor Systems": https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/04.pdf
- ABD Nükleer Düzenleme Kurulu (NRC), "Unit 3: Nuclear Reactors/Energy Generation": https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/unit3-nuclear-reactors-energy-generation
- ABD Nükleer Düzenleme Kurulu (NRC), "The Student Corner: What Is Nuclear Energy?": https://www.nrc.gov/education-regulatory-research/the-student-corner/what-is-nuclear-energy
- Uluslararası Atom Enerjisi Ajansı (IAEA), "Efficient Water Management in Water Cooled Reactors" (NP-T-2.6, 2012): https://www-pub.iaea.org/MTCD/Publications/PDF/P1569_web.pdf
- Uluslararası Atom Enerjisi Ajansı (IAEA), "Nuclear Power beyond Electricity" (2018): https://www.iaea.org/newscenter/news/nuclear-power-beyond-electricity-towards-greater-efficiency-in-energy-production-and-water-management

Önceki: Bölüm 5 · Reaktörün içi
Sıradaki: Bölüm 7 · Radyasyon ve doz

#NükleerArşiv #nükleer #atom #fizik #bilim #keşfet #keşfetbeniöneçıkar #eğitim #trending
```

## Etiketler

nükleer arşiv, nükleer santral, elektrik üretimi, ısıdan elektriğe, buhar türbini, türbin, jeneratör, elektrik jeneratörü, yoğuşturucu, kondenser, soğutma kulesi, besleme suyu, verim, termik verim, basınçlı su reaktörü, PWR, kaynar su reaktörü, nükleer enerji, enerji dönüşümü, nükleer fizik, fizik, bilim, mühendislik, 3D animasyon, Türkçe bilim

## Bitiş ekranı

Son ~18 saniyede (yaklaşık 09:32'den sonra) ekranın sol yarısında "BÖLÜM 7: RADYASYON VE DOZ · YAKINDA" ve kaynaklar kartı var; sağ yarı YouTube bitiş ekranı öğeleri (abone ol, sonraki video) için boş bırakıldı.

## Üretim notu

- Seslendirme: ElevenLabs Eleven v4, ses "Can Seçkin" (voice_id rSuyucEH95GpZEfLV0AM), perde kaydırma yok; 7 sahne, her biri tek take (Sahne 3 dinleme kontrolünde "Türbin" → "Dürbün" okunduğu için açılış cümlesi değiştirilip bir kez yeniden üretildi). Ses flow'u: AMuJEUMXFM5yJa50MXpG.
- Dinleme kontrolü (bağımsız, ayrı flow 5cVf3SB83rCzprKxdcCb, eleven_scribe_v1): transkriptler `bolum-06/cizim/transkript.json`, kelime zamanları `bolum-06/cizim/kelimeler.json`.
- Sahne başlangıçları (sn): `bolum-06/cues.json`.
- Kod: `pipeline/uzun_3d/bolum06.py` (`render_aralik`), yeni modeller `pipeline/uzun_3d/modeller/turbin.py` (türbin salonu: ana buhar hattı, yüksek basınç türbini, nem ayırıcı/yeniden ısıtıcılar, alçak basınç türbinleri, kesitli jeneratör, yoğuşturucular, besleme ekipmanı, cebri çekişli kule, kesitli doğal çekişli kule) ve `modeller/mutfak.py` (mutfak, çaydanlık, kâğıt fırıldak).
