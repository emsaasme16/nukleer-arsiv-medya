#!/usr/bin/env python3
"""4. asama (Dunya, bulut, kozmik isin, ucak) ornek kareler + eski/yeni karsilastirma. KALITE=2 ile calistirilir.

  KALITE=2 python3 gorsel_test.py hepsi CIKIS [ESKI_MP4]     # tum ornekler -> CIKIS/yeni-*.png, gorsel-*-N.png, olcum.json
  KALITE=2 python3 gorsel_test.py tek CIKIS ad              # tek ornek (ad: dunya-1, bulut-2, ...)
Sol: yayinlanmis ucakta-radyasyon-alir-miyiz.mp4'teki kare (yazili), sag: yeni model (yazisiz; kozmik kesitte yalniz
irtifa olcegi). Video yeniden uretilmez.
"""
import os
import sys
import time
import json
import math
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(KOK, "pipeline", "stil_3d"))
from dikey_kit import *                 # noqa: E402,F401
import dikey_kit as DK                  # noqa: E402
import cevre                            # noqa: E402
import bulut                            # noqa: E402
import dunya                            # noqa: E402
import kozmik                           # noqa: E402
import ucak                             # noqa: E402
from PIL import Image                   # noqa: E402

ESKI = os.path.join(KOK, "ucakta-radyasyon-alir-miyiz.mp4")
_W = json.load(open(os.path.join(KOK, "pipeline", "stil_3d", "metinler", "ucakta-radyasyon-alir-miyiz.words.json")))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + 1.0
    raise KeyError(txt)


# ----------------------------------------------------------------- olcum
def ucak_kapsama(cam, T):
    """ucagin ekrandaki sinir kutusu (genislik, yukseklik orani)."""
    pts = []
    for x in np.linspace(ucak.XS, ucak.XU, 24):
        c, h, w = ucak.kesit(x)
        for (yy, zz) in ((c + h, 0), (c - h, 0), (c, w), (c, -w)):
            pts.append((x, yy, zz))
    for sg in (-1, 1):
        xle, xte, y, tc, bur = ucak.kanat_plan(31.8)
        pts += [(xle, y, sg * 31.8), (xte, y, sg * 31.8), (-31.2, 2.4, sg * 10.6), (ucak.MOTOR_X + 7.2, ucak.MOTOR_Y - 2, sg * 9.7)]
    pts.append((-30.0, 13.2, 0.0))
    xs, ys = [], []
    for p in pts:
        q = T @ np.array((*p, 1.0))
        r = cam.project(q[:3])
        if r is None:
            continue
        xs.append(r[0])
        ys.append(r[1])
    x0, x1 = max(min(xs), 0), min(max(xs), W)
    y0, y1 = max(min(ys), 0), min(max(ys), H)
    return max(0.0, (x1 - x0) / W), max(0.0, (y1 - y0) / H)


# ----------------------------------------------------------------- sahneler
def seyir(t, goz, hedef, fov=40, irtifa=11000.0, gunes=(-0.45, 0.42, 0.75), kaplama=0.6, R=None, flap=0.0, buhar=0.0,
          poz=0.6, **bkw):
    P = np.array((230.0 * 0.0, irtifa, 0.0))
    T = TRS(tuple(P), R)
    S = Sahne()
    bkw.setdefault("ruzgar", (230.0, 0.0, 6.0))             # ucak +x yonunde ~230 m/sn: bulutlar geriye akar
    bulut.bulut_denizi(S, irtifa=irtifa, t=t, gunes=gunes, kaplama=kaplama, **bkw)
    S.shadow_box = (tuple(P), 40)
    S.exposure = poz
    S.bloom = 0.22
    S.bloom_th = 2.5
    S.ssao_r = 0.8
    ucak.ucak(S, T, t=t, flap=flap, buhar=buhar)
    cam = Cam(tuple(P + goz), tuple(P + hedef), fov=fov, near=0.3, far=250000)
    return ciz(S, cam, t), cam, T


PIST = Mat(srgb((48, 48, 50)), 1.0, 0.0, pat="asfalt", scale=1.0)
CIZGI = Mat(srgb((150, 150, 142)), 0.95, 0.0, pat="asfalt", scale=1.0)
GORUS = [((-300.0, 6.0, 170.0), (60.0, 20.0, 0.0))]


def kalkis(t, goz, hedef, fov=38):
    x, y = 30.0 + 0.0 * t, 14.0
    S = Sahne()
    gunduz(S)
    bulut.bulut_denizi(S, irtifa=goz[1], taban=1700.0, tepe=2900.0, kaplama=0.5, tip=0.95, t=t, yer=False,
                       gunes=(0.5, 0.42, -0.35), sonum=0.03)
    S.fog = (0.00012, 0.0006, 0.0, 0.5)
    S.exposure = 0.58
    S.bloom, S.bloom_th = 0.22, 2.5
    S.shadow_box = ((x, 0, 0), 120)
    S.ssao_r = 0.8
    S.add(BOX, TRS((0, 0.05, 0), s=(3000, 0.1, 45)), PIST)
    for k in range(-60, 60):
        S.add(BOX, TRS((k * 25.0, 0.11, 0), s=(12, 0.02, 0.9)), CIZGI)
    for sg in (-1, 1):
        S.add(BOX, TRS((0, 0.11, sg * 20.5), s=(3000, 0.02, 0.8)), CIZGI)
    T = TRS((x, y, 0), rz(0.16))
    ucak.ucak(S, T, t=t, flap=15.0, teker=1.0)
    bos = tuple((k * 120.0, 0.0, 70.0) for k in range(-12, 13))
    cam = Cam(goz, hedef, fov=fov, near=0.5, far=60000)
    cevre.cevre_doldur(S, (0, 0, 0), 260.0, 11, "bina_gunduz", goz=cam.eye, t=t, gorus=GORUS, bos=bos)
    return ciz(S, cam, t), cam, T


def uzay(t, goz, hedef=(0, 0, 0), fov=40, alan=0.0, faz=1.0, gunes=(0.8, 0.25, 0.5)):
    S = Sahne()
    dunya.dunya(S, t=t, faz=faz, gunes=gunes)
    S.exposure = 1.0
    S.bloom, S.bloom_th = 0.3, 2.0
    S.ssao = 0.0
    S.shadow = False
    S.vignette = 0.25
    if alan:
        dunya.alan_cizgileri(S, gorunurluk=alan, t=t)
    cam = Cam(goz, hedef, fov=fov, near=50, far=400000)
    return ciz(S, cam, t), cam, None


def kesit(t, alt=-1.6, ust=40.0, x=0.0, ucak_x=3.0, sabit=((0.0, -2.0, 4e4),)):
    S = Sahne()
    kozmik.kesit(S, t, sabit=tuple((t - a, b, c) for a, b, c in sabit))
    s = 48.0                                   # simge olcegi: ~3 km boy (gercek boyda 64 m gorunmez)
    T = TRS((ucak_x, 11.0, 1.0), ry(math.radians(8)) @ rx(math.radians(4)), s / 1000.0)
    ucak.ucak(S, T, t=t, isik=0.0, ayrinti=False)
    cam = kozmik.kamera(alt=alt, ust=ust, x=x)
    return ciz(S, cam, t), cam, None


ORNEK = {
    # ad: (eski_t, uretici)
    "dunya-1": (8.0, lambda t: uzay(t, (-20000, 9000, 46000), fov=38, faz=1.0)),
    "dunya-2": (zt("Dünyanın") + 1.2, lambda t: uzay(t, (14000, 16000, 50000), fov=40, alan=0.8, faz=2.2)),
    "dunya-3": (zt("atmosferi") + 0.8, lambda t: uzay(t, (7485.8, 2432.3, 0.0), (7010.2, 2277.8, -866.0), fov=52, faz=0.3,
                                                       gunes=(0.136, 0.431, -0.892))),
    "bulut-1": (12.0, lambda t: seyir(t, (-150, 22, 135), (4, -8, 0), 40)),
    "bulut-2": (24.0, lambda t: seyir(t, (-260, 70, 380), (0, -150, -200), 42, kaplama=0.66)),
    "bulut-3": (0.5, lambda t: kalkis(t, (-330.0, 6.0, 190.0), (40.0, 60.0, 0.0), 40)),
    "kozmik-1": (zt("seni") + 0.6, lambda t: kesit(t)),
    "kozmik-2": (zt("uçuşta") + 0.8, lambda t: kesit(t, alt=-0.8, ust=19.0, x=0.0, ucak_x=1.5)),
    "ucak-1": (32.0, lambda t: seyir(t, (195, -52, 150), (0, -3, 0), 38)),
    "ucak-2": (28.0, lambda t: seyir(t, (-13.5, 4.6, 5.2), (-14.0, -1.0, 26.0), 54, kaplama=0.62)),
    "ucak-3": (40.0, lambda t: seyir(t, (-230, 60, -125), (2, -2, 0), 38, buhar=1.0)),
}
T_ORNEK = {"ucak-3": 1.02, "ucak-1": 1.06, "kozmik-1": 6.0, "kozmik-2": 7.5}


def yeni_kare(ad):
    t = T_ORNEK.get(ad, 1.0)
    fn = ORNEK[ad][1]
    meta = {}

    def f(tt):
        im, cam, T = fn(tt)
        meta["cam"], meta["T"] = cam, T
        return im
    t0 = time.time()
    im = G.birikim(f, t, 60)
    sure = time.time() - t0
    if ad.startswith("kozmik"):
        cam = meta["cam"]
        isaret = ((0.0, "0 km"), (11.0, "≈ 11 km")) if ad == "kozmik-2" else ((0.0, "0 km"), (11.0, "≈ 11 km"),
                                                                              (30.0, "30 km"))
        kozmik.olcek_ciz(im, cam, x=-9.4 if ad == "kozmik-1" else -4.4, isaretler=isaret,
                         yaz=lambda img, s, x, y: label(img, s, x + 70, y, 1.0, 40, WHITE, F_B))
    lum = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
    out = {"sure_sn": round(sure, 2), "parlak_oran": round(float((lum >= 245).mean()), 5), "ort": round(float(lum.mean()), 1)}
    if meta.get("T") is not None:
        out["ucak_kapsama"] = [round(v, 3) for v in ucak_kapsama(meta["cam"], meta["T"])]
    return im, out


def eski_kare(t, mp4=ESKI):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", mp4, "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(1920, 1080, 3)


def yan_yana(sol, sag):
    ara = np.full((1920, 16, 3), 12, np.uint8)
    return np.concatenate([sol, ara, sag], 1)


def main():
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    adlar = list(ORNEK) if mode == "hepsi" else sys.argv[3:]
    yol = os.path.join(out, "olcum.json")
    olc = json.load(open(yol)) if os.path.exists(yol) else {}
    for ad in adlar:
        im, o = yeni_kare(ad)
        Image.fromarray(im).save(os.path.join(out, "yeni-%s.png" % ad))
        eski = eski_kare(ORNEK[ad][0])
        o["eski_t"] = round(ORNEK[ad][0], 2)
        Image.fromarray(yan_yana(eski, im)).save(os.path.join(out, "gorsel-%s.png" % ad), optimize=True)
        olc[ad] = o
        print(ad, o, flush=True)
        json.dump(olc, open(yol, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
