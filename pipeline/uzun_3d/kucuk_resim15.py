#!/usr/bin/env python3
"""Bolum 15 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim15.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum15 as b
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


def yedi(v, u):
    return b.ciz(b.mer(u, (1,) * 8, 7, 7), b.Cam((3.4, 3.6, 7.4), (0.75, 1.75, 0), fov=44, near=0.05, far=80), u)


def sekiz(v, u):
    S = b.mer(u, (0.25,) * 7 + (1,), None, 7)
    S.add(b.BOX, b.TRS((b.BX[7] + 1.1, 1.73, 0), s=(1.06, 3.46, 2.4)), b.Mat(b.srgb((170, 180, 190)), 0.4, alpha=0.42))
    return b.ciz(S, b.Cam((4.6, 3.9, 6.6), (2.1, 2.0, 0), fov=44, near=0.05, far=80), u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, yedi, 8.0, ["3'TEN", "7'YE"], 50, 90, 150),
        (2, sekiz, 3.0, ["8 NEDEN", "YOK?"], 50, 60, 130)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 181, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
