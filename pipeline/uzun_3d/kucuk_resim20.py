#!/usr/bin/env python3
"""Bolum 20 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim20.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum20 as b
from common3d import F_XB

b.olcu = lambda *a, **k: None
b.basinc_karsi = lambda *a, **k: None
b.label = lambda *a, **k: None          # sahne yazilari olmadan
b.cardl = lambda *a, **k: None
b.etiket = lambda *a, **k: None
b.kutu = lambda *a, **k: None
b.liste = lambda *a, **k: None
b.yatay = lambda *a, **k: None
b.yazi_sol = lambda *a, **k: None
b.gosterge = getattr(b, 'gosterge', None) and (lambda *a, **k: None)


def big(img, lines, x, y, size, cols):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F_XB, size)
    for i, (t, c) in enumerate(zip(lines, cols)):
        d.text((x, y + i * size * 1.05), t, font=f, fill=c, stroke_width=10, stroke_fill=(6, 12, 32))
    return np.array(im)


def tok(v, u):
    c = b.Cam((-3.4, 2.4, 8.8), (-1.5, 1.0, 0), fov=48, near=0.05, far=120)
    return b.ciz(b._tok(u, 0.55), c, u)


def priz(v, u):
    c = b.Cam((1.2, 2.5, 7.4), (-0.7, 2.2, 0), fov=48, near=0.05, far=90)
    return b.ciz(b.ic_(b.UG.priz, u, 1.0, 1.0, **b.G9), c, u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, tok, 4.0, ["GÜNEŞ'İ", "KUTUYA"], 30, 20, 120),
        (2, priz, 3.0, ["3 ALDIK", "300 HARCADIK"], 30, 10, 104)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 191, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
