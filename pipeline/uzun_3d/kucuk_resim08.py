#!/usr/bin/env python3
"""Bolum 8 kucuk resimleri (1280x720 PNG, < 2 MB): KALITE=2 1440p gercekci 3D sahneden, en cok 4 kelime.
Kullanim: KALITE=2 KALITE_CIKIS=1440 WORK=... python kucuk_resim08.py <cikti_klasoru>"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import bolum08 as b
from common3d import F_XB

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


out = sys.argv[1]
for n, fn, u, yazi, x, y, boy in (
        (1, b.s3_kirik, float(os.environ.get("U1", 206.5)) - b.STARTS[2], ["BORU", "YIRTILIRSA?"], 40, 430, 118),
        (2, b.s1_sogan, float(os.environ.get("U2", 11.0)) - b.STARTS[0], ["KAÇ KATMAN", "VAR?"], 40, 30, 120)):
    img = b.G.birikim(lambda t: fn(t, t), u, b.FPS)
    img = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    img = big(img, yazi, x, y, boy, [(255, 255, 255), (255, 181, 71)])
    Image.fromarray(img).save(os.path.join(out, "kucuk-resim-%d.png" % n), optimize=True)
print("tamam")
