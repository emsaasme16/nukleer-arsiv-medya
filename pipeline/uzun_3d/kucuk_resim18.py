#!/usr/bin/env python3
"""Bolum 18 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim18.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum18 as b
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


def tas(v, u):
    c = b.Cam((-0.62, 1.02, 2.15), (-0.42, 0.70, 0), fov=44, near=0.02, far=30)
    return b.ciz(b.masa(b.UA.levha, u, 1.0), c, u)


def tunel(v, u):
    c = b.Cam((-0.6, 2.6, 4.2), (-1.35, 2.0, -2.5), fov=52, near=0.05, far=90)
    return b.ciz(b.ic_(b.UA.tunel_ic, u, 0.12, r=8), c, u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, tas, 4.0, ["BURAYI", "KAZMA!"], 40, 40, 128),
        (2, tunel, 3.0, ["300.000", "YIL?"], 40, 40, 140)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 181, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
