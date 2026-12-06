#!/usr/bin/env python3
"""Bolum 4 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim04.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum04 as b
from common3d import F_XB, F_GR

b.label = lambda *a, **k: None          # sahne yazilari olmadan
b.cardl = lambda *a, **k: None
b.etiket = lambda *a, **k: None
b.kutu = lambda *a, **k: None


def big(img, lines, x, y, size, cols):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(zip(lines, cols)):
        xx = x
        for part in t.split("→"):               # ok isareti Poppins'te yok: DejaVu ile
            if xx != x:
                fa = ImageFont.truetype(F_GR, int(size * 0.9))
                d.text((xx, y + i * size * 1.05 + size * 0.12), "→", font=fa, fill=c, stroke_width=10, stroke_fill=(6, 12, 32))
                xx += d.textlength("→", font=fa) + size * 0.15
            f = ImageFont.truetype(F_XB, size)
            d.text((xx, y + i * size * 1.05), part, font=f, fill=c, stroke_width=10, stroke_fill=(6, 12, 32))
            xx += d.textlength(part, font=f)
    return np.array(im)


def kare(fn, u):
    return b.G.birikim(lambda t: fn(t, t), u, b.FPS)


out = sys.argv[1]
# 1: santrifuj salonu
img = kare(lambda v, t: b.s5_salon(v, t), 3.0)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["%0,7 → %5"], 60, 470, 150, [(255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-1.png"), optimize=True)
# 2: masada yuksuk ve pelet
img = kare(lambda v, t: b.s1_masa(v, t), 6.0)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["1 PELET =", "1 TON KÖMÜR"], 50, 440, 110, [(255, 255, 255), (255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-2.png"), optimize=True)
