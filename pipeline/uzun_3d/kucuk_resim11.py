#!/usr/bin/env python3
"""Bolum 11 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim11.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum11 as b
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


b._lamba_ad = lambda *a, **k: None


def vana_yakin(v, u):
    cam = b.Cam((1.9, 1.5, 6.6), (1.75, 1.15, 0), fov=44, near=0.05, far=80)
    return b.ciz(b.TM.vana_sahne(u, 0.95, 1.0), cam, u)


def gosterge_yakin(v, u):
    cam = b.Cam((0.52, 1.50, 1.95), (0.34, 1.40, 0.0), fov=42, near=0.05, far=40)
    return b.ciz(b.TM.gosterge(u, "kapali", 1.0), cam, u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, vana_yakin, 8.0, ["VANA", "AÇIK KALDI"], 500, 392, 124),
        (2, gosterge_yakin, 3.0, ["GÖSTERGE:", "KAPALI"], 470, 415, 118)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 181, 71), (255, 181, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
