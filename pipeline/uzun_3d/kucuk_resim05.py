#!/usr/bin/env python3
"""Bolum 5 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim05.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum05 as b
from common3d import F_XB

b.label = lambda *a, **k: None          # sahne yazilari olmadan
b.cardl = lambda *a, **k: None
b.etiket = lambda *a, **k: None
b.kutu = lambda *a, **k: None
b.cizgi = lambda *a, **k: None
b.gosterge = lambda *a, **k: None
b.guc_cubugu = lambda *a, **k: None


def big(img, lines, x, y, size, cols):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F_XB, size)
    for i, (t, c) in enumerate(zip(lines, cols)):
        d.text((x, y + i * size * 1.05), t, font=f, fill=c, stroke_width=10, stroke_fill=(6, 12, 32))
    return np.array(im)


def kare(fn, u):
    return b.G.birikim(lambda t: fn(t, t), u, b.FPS)


out = sys.argv[1]
# 1: kesitli reaktor kabi (kapak, kilavuz sutunlar, cekirdek)
u1 = b.S1["gecen"] + 2.0
img = b.G.birikim(lambda t: b.s1_kap(t - b.S1["gecen"], t), u1, b.FPS)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["REAKTÖRÜN", "İÇİ"], 60, 400, 130, [(255, 255, 255), (255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-1.png"), optimize=True)
# 2: su altinda demet ustleri ve inen kontrol cubugu kumesi
u2 = b.S4["kontrol"] + 1.5
img = b.G.birikim(lambda t: b.s4_kume(t, t), u2, b.FPS)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["193", "DEMET"], 60, 400, 140, [(255, 181, 71), (255, 255, 255)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-2.png"), optimize=True)
print("tamam")
