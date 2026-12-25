#!/usr/bin/env python3
"""Bolum 19 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim19.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum19 as b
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


def ic(v, u):
    c = b.Cam((2.6, 7.4, 13.5), (-2.6, 7.0, 0), fov=46, near=0.05, far=90)
    return b.ciz(b.ic_(b.UE.kesit, u, 1.0, 1.0, **b.GB), c, u)


def deprem(v, u):
    c = b.Cam((-0.6, 2.4, 8.2), (-3.0, 1.95, 0), fov=44, near=0.05, far=90)
    return b.ciz(b.ic_(b.UE.sarsma, u, 1.0, 1.0, **b.G8), c, u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, ic, 4.0, ["AKKUYU'NUN", "İÇİ"], 30, 40, 112),
        (2, deprem, 3.0, ["YA DEPREM", "OLURSA?"], 30, 30, 112)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 191, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
