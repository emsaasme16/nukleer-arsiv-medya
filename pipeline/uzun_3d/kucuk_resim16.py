#!/usr/bin/env python3
"""Bolum 16 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim16.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum16 as b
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


def soru(v, u):
    c = b.Cam((-120, 34, 215), (-34, 40, 0), fov=44, near=0.5, far=12000)
    return b.ciz(b.santral_gun(u, c, steam=0.04, aksam=0.7), c, u)


def patla(v, u):
    S = b.gun_sahne(golge=((0, 4, 0), 18))
    b.UB.boraks(S, u, 1.0, 0.75, 0.25)
    return b.ciz(S, b.Cam((-3.0, 3.4, 20), (-4.6, 4.4, 0), fov=46, near=0.05, far=2000), u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, soru, 8.0, ["BOMBA GİBİ", "PATLAR MI?"], 50, 50, 120),
        (2, patla, 3.0, ["BİLEREK", "PATLATTILAR"], 50, 60, 104)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 181, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
