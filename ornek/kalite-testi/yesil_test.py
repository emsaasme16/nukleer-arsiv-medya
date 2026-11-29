#!/usr/bin/env python3
"""3. asama (agac ve yesil alan) karsilastirma / sure olcumu. KALITE=2 ile calistirilir.

  KALITE=2 python3 yesil_test.py genis CIKIS_KLASORU            # 6 genis plan (sogutma kulesi Short'u, yazisiz) + sure
  KALITE=2 python3 yesil_test.py yakin CIKIS_KLASORU            # 2 yakin plan (ozel kamera)
  KALITE=2 python3 yesil_test.py kam CIKIS ex ey ez tx ty tz fov # tek kamera (hata ayiklama)
  KALITE_YESIL=0 ... -> 2. asama gorunumu (onceki)
"""
import os
import sys
import time
import json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline", "stil_3d"))
os.environ.setdefault("NOTXT", "1")
_argv = sys.argv[:]
sys.argv = [sys.argv[0]]
import render_sogutma_kulesi_3d as R          # noqa: E402
from PIL import Image                          # noqa: E402
import numpy as np                             # noqa: E402
sys.argv = _argv

GENIS = [16.0, 30.6, 43.4, 46.2, 49.6, 52.2]
# yakin planlar: (goz, hedef, fov) — 1: orman kenari, insan boyu; 2: gol kiyisi, sazlik ve kule
YAKIN = [((-340.0, 1.8, 400.0), (-450.0, 9.0, 560.0), 55),
         ((-542.0, 4.5, 128.0), (-390.0, 4.0, -60.0), 60)]


def yakin_kare(goz, hedef, fov, t=20.0):
    cam = R.cam_at(goz, hedef, fov)
    return R.G.birikim(lambda tt: R.dis_sahne(tt, R.cam_at(goz, hedef, fov)), t, R.FPS)


def main():
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    sure = {}
    if mode == "genis":
        for t in GENIS:
            t0 = time.time()
            Image.fromarray(R.frame(t, yazi=False)).save(os.path.join(out, "genis_%05.2f.png" % t))
            sure["ilk_%.2f" % t] = time.time() - t0
        for t in GENIS:                       # onbellek dolu: kararli kare suresi
            t0 = time.time()
            R.frame(t + 1.0 / R.FPS, yazi=False)
            sure["%.2f" % t] = time.time() - t0
            print("t=%.2f  %.2f sn" % (t, sure["%.2f" % t]), flush=True)
        json.dump(sure, open(os.path.join(out, "sure.json"), "w"), indent=1)
    elif mode == "yakin":
        for i, (g, h, f) in enumerate(YAKIN):
            t0 = time.time()
            Image.fromarray(yakin_kare(g, h, f)).save(os.path.join(out, "yakin_%d.png" % (i + 1)))
            print("yakin", i + 1, "%.1f sn" % (time.time() - t0), flush=True)
    elif mode == "kam":
        v = [float(a) for a in sys.argv[3:10]]
        img = yakin_kare(tuple(v[0:3]), tuple(v[3:6]), v[6])
        Image.fromarray(img).save(os.path.join(out, "kam.png"))


if __name__ == "__main__":
    main()
