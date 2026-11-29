#!/usr/bin/env python3
"""Bolum 3 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=/tmp/b3 python3 kucuk_resim03.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum03 as b
from common3d import F_XB

b.label = lambda *a, **k: None          # sahne yazilari ve gostergeler olmadan
b.cardl = lambda *a, **k: None
b.guc_cubugu = lambda *a, **k: None
b.gosterge = lambda *a, **k: None


def big(img, lines, x, y, size, cols):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(zip(lines, cols)):
        f = ImageFont.truetype(F_XB, size)
        d.text((x, y + i * size * 1.05), t, font=f, fill=c, stroke_width=10, stroke_fill=(6, 12, 32))
    return np.array(im)


def kare(fn, u):
    return b.G.birikim(lambda t: fn(t, t), u, b.FPS)


out = sys.argv[1]
# 1: kesitli reaktor kabi ve beton kalkan; cekirdekten kacan notron izleri
img = kare(lambda v, t: b.s3_kacis(v, t), 4.6)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["k = 1"], 60, 480, 170, [(255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-1.png"), optimize=True)
# 2: gecikmeli notron oncusu (amber) gec bir notron firlatir
tb = b.S5["u235"] - b.S5["grup"] - 2.5
img = kare(lambda v, t: b.s5_oncul(v, t + b.S5["grup"]), tb + 1.1)
img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
img = big(img, ["GEÇ KALAN", "NÖTRONLAR"], 50, 470, 100, [(255, 255, 255), (255, 181, 71)])
Image.fromarray(img).save(os.path.join(out, "kucuk-resim-2.png"), optimize=True)
