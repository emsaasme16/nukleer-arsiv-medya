#!/usr/bin/env python3
"""Nükleer Arşiv — Instagram hikaye şablonu (onaylı tasarım, sabit).

Bir Short'tan 12 saniyelik hikaye sürümü üretir:
  - koyu lacivert opak başlık paneli (Short'un kendi üst yazısını tamamen örter),
  - panelin üstünde sarı "YENİ VİDEO" rozeti,
  - beyaz Poppins ExtraBold başlık (en çok 3 satır, sığmazsa küçülür),
  - altta "Tamamı profilde" ve küçük yukarı ok,
  - üst ve alt kenarda hafif koyu degrade.

Kullanım:
  python hikaye_sablon.py <kaynak_short.mp4> "<başlık>" <çıktı-hikaye.mp4>

Not: sistem Pillow'u bozuksa şöyle çalıştır:
  python3 -m venv /tmp/v && /tmp/v/bin/pip install -q pillow
  /tmp/v/bin/python hikaye_sablon.py ...
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BURASI = os.path.dirname(os.path.abspath(__file__))
FONT_EXTRABOLD = os.path.join(BURASI, "fonts", "Poppins-ExtraBold.ttf")
FONT_BOLD = os.path.join(BURASI, "fonts", "Poppins-Bold.ttf")

W, H = 1080, 1920
SURE = 12.0          # saniye
FADE = 0.6           # son 0,6 sn görüntü ve ses kararır
FPS = 30
AZAMI_BAYT = 15 * 1024 * 1024

# Panel
PANEL_RENK = (3, 12, 28, 255)
PANEL_X0, PANEL_X1 = 50, 1030
PANEL_UST = 340
PANEL_ALT_EN_AZ = 716   # Short'un üst yazı bölgesi (y ≈ 300-705) her zaman örtülür
PANEL_RADIUS = 40
PANEL_DIKEY_PAY = 120   # satırlar dışındaki toplam dikey boşluk

# Başlık
BASLIK_BOYUT = 84
BASLIK_SATIR = 108      # 84 px yazı için satır yüksekliği
BASLIK_AZAMI_SATIR = 3
BASLIK_AZAMI_GENISLIK = 900

# Rozet
ROZET_RENK = (245, 179, 1, 255)   # #F5B301
ROZET_UST, ROZET_ALT = 260, 369
ROZET_RADIUS = 30
ROZET_BOYUT = 50
ROZET_ARALIK = 8        # harf aralığı (px)
ROZET_YAN_PAY = 52
ROZET_YAZI = "YENİ VİDEO"

# Alt yazı ve ok
ALT_YAZI = "Tamamı profilde"
ALT_BOYUT = 56
ALT_UST = 1727          # büyük harf üst kenarı
OK_UC_Y, OK_TABAN_Y = 1787, 1814
OK_YARI_GENISLIK = 30
OK_KALINLIK = 7

# Degrade (en fazla %60 karartma; video görünür kalır)
UST_DEGRADE_H = 576
ALT_DEGRADE_H = 300
DEGRADE_AZAMI = 0.60


def satirlara_bol(metin, font, genislik):
    kelimeler = metin.split()
    satirlar, satir = [], ""
    for k in kelimeler:
        dene = (satir + " " + k).strip()
        if satir and font.getlength(dene) > genislik:
            satirlar.append(satir)
            satir = k
        else:
            satir = dene
    if satir:
        satirlar.append(satir)
    return satirlar


def baslik_yerlesimi(metin):
    boyut = BASLIK_BOYUT
    while boyut >= 40:
        font = ImageFont.truetype(FONT_EXTRABOLD, boyut)
        satirlar = satirlara_bol(metin, font, BASLIK_AZAMI_GENISLIK)
        if len(satirlar) <= BASLIK_AZAMI_SATIR and all(
            font.getlength(s) <= BASLIK_AZAMI_GENISLIK for s in satirlar
        ):
            return font, satirlar, round(BASLIK_SATIR * boyut / BASLIK_BOYUT)
        boyut -= 2
    raise SystemExit("Başlık 3 satıra sığmıyor; daha kısa bir başlık ver.")


def golgeli_yazi(katman, xy, metin, font, anchor, golge_ofset=(0, 4), golge_blur=5, golge_alfa=150):
    golge = Image.new("RGBA", katman.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(golge)
    gd.text((xy[0] + golge_ofset[0], xy[1] + golge_ofset[1]), metin, font=font,
            anchor=anchor, fill=(0, 0, 0, golge_alfa))
    golge = golge.filter(ImageFilter.GaussianBlur(golge_blur))
    katman.alpha_composite(golge)
    ImageDraw.Draw(katman).text(xy, metin, font=font, anchor=anchor, fill=(255, 255, 255, 255))


def katman_ciz(baslik, yol):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Degradeler
    deg = Image.new("L", (1, H), 0)
    for y in range(UST_DEGRADE_H):
        deg.putpixel((0, y), round(255 * DEGRADE_AZAMI * (1 - y / UST_DEGRADE_H)))
    for i in range(ALT_DEGRADE_H):
        t = (i + 1) / ALT_DEGRADE_H
        deg.putpixel((0, H - ALT_DEGRADE_H + i), round(255 * DEGRADE_AZAMI * t ** 1.5))
    siyah = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    siyah.putalpha(deg.resize((W, H)))
    img.alpha_composite(siyah)

    # Panel
    font, satirlar, satir_h = baslik_yerlesimi(baslik)
    n = len(satirlar)
    panel_alt = max(PANEL_UST + n * satir_h + PANEL_DIKEY_PAY, PANEL_ALT_EN_AZ)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((PANEL_X0, PANEL_UST, PANEL_X1 - 1, panel_alt), radius=PANEL_RADIUS, fill=PANEL_RENK)

    # Başlık: satırlar panelin içinde dikey ve yatay ortalı
    merkez_y = (PANEL_UST + panel_alt) / 2
    taban_kaydir = 0.25 * font.size
    for i, s in enumerate(satirlar):
        y = merkez_y + (i - (n - 1) / 2) * satir_h + taban_kaydir
        golgeli_yazi(img, (W / 2, y), s, font, "ms", golge_ofset=(0, 4), golge_blur=4, golge_alfa=140)

    # Rozet: harf aralıklı siyah yazı, sarı yuvarlak köşeli kutu
    rfont = ImageFont.truetype(FONT_EXTRABOLD, ROZET_BOYUT)
    harfler = list(ROZET_YAZI)
    genislik = sum(rfont.getlength(c) for c in harfler) + ROZET_ARALIK * (len(harfler) - 1)
    rx0 = round(W / 2 - genislik / 2 - ROZET_YAN_PAY)
    rx1 = round(W / 2 + genislik / 2 + ROZET_YAN_PAY)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((rx0, ROZET_UST, rx1, ROZET_ALT), radius=ROZET_RADIUS, fill=ROZET_RENK)
    x = W / 2 - genislik / 2
    taban = (ROZET_UST + ROZET_ALT) / 2 + rfont.getbbox("E", anchor="ls")[1] / -2
    for c in harfler:
        d.text((x, taban), c, font=rfont, anchor="ls", fill=(0, 0, 0, 255))
        x += rfont.getlength(c) + ROZET_ARALIK

    # Alt yazı ve yukarı ok
    afont = ImageFont.truetype(FONT_BOLD, ALT_BOYUT)
    ust = afont.getbbox("T", anchor="ls")[1]   # negatif: tabandan büyük harf üstüne
    golgeli_yazi(img, (W / 2, ALT_UST - ust), ALT_YAZI, afont, "ms",
                 golge_ofset=(0, 3), golge_blur=4, golge_alfa=150)
    ok = [(W / 2 - OK_YARI_GENISLIK, OK_TABAN_Y), (W / 2, OK_UC_Y), (W / 2 + OK_YARI_GENISLIK, OK_TABAN_Y)]
    d = ImageDraw.Draw(img)
    d.line(ok, fill=(255, 255, 255, 255), width=OK_KALINLIK, joint="curve")

    img.save(yol)


def video_uret(kaynak, katman, cikti, crf):
    fade_bas = SURE - FADE
    filtre = (
        f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v0];"
        f"[v0][1:v]overlay=0:0:format=auto,fade=t=out:st={fade_bas}:d={FADE},format=yuv420p[v]"
    )
    komut = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-t", str(SURE), "-i", kaynak,
        "-loop", "1", "-t", str(SURE), "-i", katman,
        "-filter_complex", filtre,
        "-map", "[v]", "-map", "0:a?",
        "-af", f"afade=t=out:st={fade_bas}:d={FADE}",
        "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        "-t", str(SURE), "-movflags", "+faststart",
        cikti,
    ]
    subprocess.run(komut, check=True)


def main():
    if len(sys.argv) != 4:
        raise SystemExit('Kullanım: python hikaye_sablon.py <kaynak_short.mp4> "<başlık>" <çıktı-hikaye.mp4>')
    kaynak, baslik, cikti = sys.argv[1], sys.argv[2], sys.argv[3]
    with tempfile.TemporaryDirectory() as tmp:
        katman = os.path.join(tmp, "katman.png")
        katman_ciz(baslik, katman)
        for crf in (20, 23, 26, 29, 32):
            video_uret(kaynak, katman, cikti, crf)
            if os.path.getsize(cikti) <= AZAMI_BAYT:
                break
        else:
            raise SystemExit("Çıktı 15 MB sınırının altına indirilemedi.")
    print(f"{cikti}: {os.path.getsize(cikti) / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
