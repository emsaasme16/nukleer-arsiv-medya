#!/usr/bin/env python3
"""Bolum 13 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim13.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum13 as b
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


def kap_yakin(v, u):
    S = b.ic20(u)
    b.FK.kap(S, b.E4, u, sev=6.6, isi=1.0, kaynama=0.8, erime=0.35)
    return b.ciz(S, b.Cam((-2.2, 8.0, 10.6), (-3.0, 7.2, 0), fov=46, near=0.05, far=200), u)


def dalga(v, u):
    S = b.san()
    b.FK.santral_kiyi(S, u)
    b.FK.baskin(S, u, 104, 14.5)
    return b.ciz(S, b.Cam((-262, 42, 176), (-20, 0, 44), fov=46, far=9000), u)


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, kap_yakin, 8.0, ["DURDU AMA", "SOĞUMADI"], 50, 400, 112),
        (2, dalga, 3.0, ["15 METRELİK", "DALGA"], 50, 400, 112)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 181, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
