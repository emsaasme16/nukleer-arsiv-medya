# Bölüm 5 · Sahne analizi (tam render öncesi, KALITE=2, 2560×1440)

Yöntem: 3 tur still kare (1. tur 29 kare, 2. tur 35 kare, son tur 79 kare: her sahneden en az 9 kare; başı, ortası,
sonu ve kamera hareketlerinin uçları), 2×2 tabakalar Read ile incelendi. Parlama ölçümü (üst %20 yazı bandı hariç,
≥245 piksel oranı): 79 karenin hiçbiri %2'yi aşmadı.

## Bulunan → düzeltilen

- Şehir caddesi (Sahne 1 ve 4): kamera z = 9 m'de bina gövdesinin içinde kalıyordu, kare simsiyahtı → kamera kaldırıma (z = 6,6 m) alındı.
- Şehir binaları kanal bağımsız rastgele renkle pembe/yeşil (oyuncak görünümü) → nötr gri-bej cephe (sehir.py).
- Birincil devre geniş planları: kamera koruma kabı duvarının dışında kalıyor, kare duvarla doluyordu → koruma kabı kameraya bakan yarısı kesik (kesit görünüm), kamera dışarıda; arka yarı duvar + kirişler.
- Birincil devre çok beyaz (yalıtım 196 gri + parlak beton zemin, 8 lamba) → yalıtım 172, zemin betonu 126, lamba gücü 1,6 → 0,8, pozlama 0,95.
- Kesitli kapta ön (kesik) yarıdaki nozul kameranın önünü kapatıyordu → yakit.vessel(nozul_kes=True) ile kesik yarıdaki nozullar çizilmiyor (varsayılan kapalı; eski bölümler değişmez).
- Kesit sahnelerinde çekirdek tam blok olduğu için akış parçacıkları görünmüyordu → çekirdeğin ön yarısı da kesik; akış parçacıkları kesit yüzünün önünde (z = 0,25-0,4).
- Buhar üreteci sargısı ve basınçlandırıcı suyu yarım silindirleri kameraya bakan (+z) yarıdaydı, tüpleri ve su seviyesini örtüyordu → arka yarıya alındı (ry(π)).
- Su damlasının yolu: fıçı ile duvar arasındaki iniş, fıçının arka yarısının arkasında kalıyordu → iniş kesit kenarındaki halka açıklığından, çekirdekten çıkış kesit yüzünün önünden; giriş/çıkış boruları kabın iki yanında görünür.
- Numune tutucusu kesitte görünmüyordu → kesit düzlemine yakın, yukarı çekilen bir tutucu ve işaret çizgisi.
- Kap duvarı yakın planı anlaşılmıyordu → geniş plandan duvar kesitine dolly, iki etiket işaret çizgisiyle.
- Kapalı kap havada asılı görünüyordu → nozulların altında çelik destek ayakları.
- Üstten 193 demet planında çekirdeğin yarısı kesikti → bu planda çekirdek tam.
- Çekirdek içinde ışık kaynağı küçük bir lamba lekesi gibi görünüyordu → kaldırıldı (hafif sıcak yayılım kaldı).
- Vurgulanan (emisyonlu) bileşenler fazla sarıydı → vurgu 0,5-0,6 → 0,3-0,35.
- Basınçlandırıcı kadrajdan taşıyordu, "buhar" etiketi başlık kartının üstüne biniyordu → kamera geri, etiketler gövdenin yanında.
- "Motor: 6.000-10.000 beygir" etiketi kare üst kenarında kesiliyordu → sabit ekran konumu.
- Sahne 7 zamanlaması: bağımsız transkript "buhar üretici" yazdığı için ifade eşleşmiyordu → okunuş eşleştirmesine üretici/üreteci eşdeğerliği.

## Kalan (bilinen, küçük)

- Kap duvarı kesitinde paslanmaz kaplama katmanı ince (gerçek oranında); etiket ve işaret çizgisiyle gösteriliyor.
- Su altı akış planında (Sahne 3, "Su ısıyı alır") parçacıklar su sisi içinde soluk renkli; mavi→turuncu geçiş belirgin değil, yukarı akış hareketi okunuyor.
- İnsan figürü sade (ölçek için).

Kontrol listesi: (1) gerçekçilik: düz mavi Dünya/bulut yok, sepya ton yok; (2) konu görüntüyle: nötron yavaşlaması, çubuk girişi, SCRAM, su yolu, pompa çarkı, U tüpler, püskürtme ve ısıtıcılar görüntüde; (3) tek model %60'ı aşmıyor (Sahne 3 tüp yakın planı bilinçli yakın çekim, etiketli); (4) yazılar koyu kutulu/kartlı, rakamlar kaynaklar.md ile aynı; (5) parlama yok; (6) 3 sn'den uzun hareketsiz bölüm yok (her planda dolly/animasyon); (7) bitiş kartı "BÖLÜM 6: ISIDAN ELEKTRİĞE · YAKINDA"; (8) ekran rakamları: 193, 173 inç ≈ 4,4 m, 121, 150-200, 200'den fazla, ≈ 75 galon/dk, 6.000-10.000 beygir, ≈ 100.000 galon/dk ≈ 380.000 L/dk, ≈ 90 psi ≈ 6 bar, 100 kg → < 0,25 kg, ≈ 6 kat.

## Son analiz: bulunan → düzeltilen / kalan

Tam render (2560x1440, 60 fps, 34639 kare, 577,32 s) birleştirildi: ses −14,1 LUFS, tepe −2,2 dBFS, görüntü/ses süre farkı < 0,01 s.

- Parlama (2 kare/sn, 1155 kare, ≥245 piksel oranı, üst %20 hariç): %2'yi aşan kare 0.
- 0,5 sn'de %20'den büyük parlaklık sıçraması: 29. 26'sı sahne geçişi, plan geçişi (1 sn çapraz geçiş), açılış/kapanış kararması ya da bitiş kartı kararması. Kalan 3'ü kare şeridiyle incelendi: 172,5 s yakından geçen farlı araç, 180,5 s fisyon ışıması (yumuşak, parlama değil), 509,5 s özet panelinin açılması. Hepsi içerikten; düzeltme gerekmedi.
- 5 sn'de bir kare (115 kare, 29 tabaka) incelendi: yazı taşması, kesik etiket, boş kare, yanlış rakam bulunmadı. Yeni sorun yok; yukarıdaki "Kalan" maddeleri geçerli.
