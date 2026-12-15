#!/usr/bin/env python3
"""Bolum 6 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim06.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum06 as b
from common3d import F_XB

b.label = lambda *a, **k: None          # sahne yazilari olmadan
b.cardl = lambda *a, **k: None
b.etiket = lambda *a, **k: None
b.kutu = lambda *a, **k: None
b.liste = lambda *a, **k: None


def big(img, lines, x, y, size, cols):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F_XB, size)
    for i, (t, c) in enumerate(zip(lines, cols)):
        d.text((x, y + i * size * 1.05), t, font=f, fill=c, stroke_width=10, stroke_fill=(6, 12, 32))
    return np.array(im)


out = sys.argv[1]
# 1: kesitli alcak basinc turbinleri ve jenerator
u1 = b.S2["turbin"] + 1.0
img = b.G.birikim(lambda t: b.s2_lp(t, t), u1, b.FPS)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["ISIDAN", "ELEKTRİĞE"], 60, 420, 120, [(255, 255, 255), (255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-1.png"), optimize=True)
# 2: aksam isiginda kule ve beyaz bulut
u2 = b.S5["acik"] + 1.0
img = b.G.birikim(lambda t: b.s5_bulut(t, t), u2, b.FPS)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["SADECE", "ÜÇTE BİR?"], 60, 420, 120, [(255, 255, 255), (255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-2.png"), optimize=True)
print("tamam")
