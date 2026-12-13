"""Gece sehir caddesi (Bolum 5 benzetmeleri, 2026-12-12): asfalt yol, kaldirim ve bordur, iki yanda isikli
pencereli binalar, sokak lambalari, sari-siyah hiz tumsekleri, kavsak ve yansitici yelekli trafik polisi.
Yol +x yonunde; yol ekseni z=0, genislik 9 m. Gercek marka/logo yok."""
import math
import numpy as np
from gercekci import *
import santral
import arac

ASFALT = Mat(srgb((44, 44, 46)), 0.92, 0.0, pat="asfalt", scale=1.0)       # mat (parlama yok)
KALDIRIM = Mat(srgb((120, 118, 112)), 0.92, 0.0, pat="beton", scale=1.2)
BORDUR = Mat(srgb((150, 148, 142)), 0.9, 0.0, pat="beton", scale=2.0)
CIZGI = Mat(srgb((200, 198, 190)), 0.8, 0.0)
SARI = Mat(srgb((214, 170, 30)), 0.7, 0.0)
SIYAH = Mat(srgb((24, 24, 24)), 0.8, 0.0)
YELEK = Mat(srgb((196, 214, 40)), 0.75, 0.0, emi=(0.05, 0.06, 0.0))
SERIT = Mat(srgb((210, 210, 210)), 0.4, 0.3, emi=(0.25, 0.25, 0.25))       # reflektor serit (farla hafif parlar)
LACIVERT = Mat(srgb((26, 32, 52)), 0.85, 0.0)
TEN = Mat(srgb((176, 136, 108)), 0.6, 0.0)
BEYAZ = Mat(srgb((230, 230, 228)), 0.6, 0.0)

YOL_W = 9.0
BINA_SEED = 5


def tumsek(S, x, w=YOL_W, h=0.09, d=0.9):
    """sari-siyah seritli hiz tumsegi (yuvarlatilmis profil: iki kutu + ince ust)."""
    n = 9
    for i in range(n):
        z = -w / 2 + (i + 0.5) * w / n
        m = SARI if i % 2 == 0 else SIYAH
        S.add(SPH_LO, TRS((x, 0.0, z), s=(d / 2, h, w / n / 2 + 0.01)), m)


def cadde(S, x0=-80.0, x1=160.0, tumsekler=(), kavsak=None, lamba=1.0, seed=BINA_SEED):
    L = x1 - x0
    cx = (x0 + x1) / 2
    S.add(BOX, TRS((cx, -0.05, 0), s=(L, 0.1, YOL_W)), ASFALT)
    for s in (-1, 1):
        S.add(BOX, TRS((cx, 0.06, s * (YOL_W / 2 + 2.2)), s=(L, 0.22, 4.2)), KALDIRIM)
        S.add(BOX, TRS((cx, 0.07, s * (YOL_W / 2 + 0.1)), s=(L, 0.24, 0.22)), BORDUR)
    # orta kesik serit
    x = x0
    while x < x1:
        if kavsak is None or abs(x - kavsak) > 9:
            S.add(BOX, TRS((x + 1.5, 0.003, 0), s=(3.0, 0.01, 0.15)), CIZGI)
        x += 7.0
    for tx in tumsekler:
        tumsek(S, tx)
    rng = np.random.default_rng(seed)
    # binalar
    for s in (-1, 1):
        x = x0
        while x < x1:
            w = rng.uniform(12, 22)
            h = rng.uniform(9, 22)
            if kavsak is not None and abs(x + w / 2 - kavsak) < w / 2 + 8:
                x += w + 2
                continue
            g = rng.uniform(105, 170)                      # notr gri-bej cephe (kanal bagimsiz renk pastel/oyuncak gorunuyordu)
            col = srgb(tuple(int(c) for c in (g * rng.uniform(1.0, 1.06), g * rng.uniform(0.97, 1.02), g * rng.uniform(0.9, 0.97))))
            T = TRS((x + w / 2, 0.15, s * (YOL_W / 2 + 4.3 + 6.0)), ry(math.pi if s < 0 else 0.0))
            santral.building(S, T, w, h, 12.0, mat=Mat(col, 0.85, 0.0, pat="beton", scale=0.4), windows=int(w / 3.2), lit=0.9 * lamba)
            # alt kat pencereleri (sicak isik)
            for k in range(int(w / 4)):
                xx = -w / 2 + 2 + k * 4
                e = (0.9, 0.7, 0.45) if rng.uniform() > 0.35 else (0, 0, 0)
                S.add(BOX, T @ TRS((xx, 2.2, 6.06), s=(2.4, 1.8, 0.08)), santral.CAM.but(emi=tuple(c * lamba for c in e)))
            x += w + rng.uniform(1.0, 3.0)
    # lambalar
    x = x0 + 6
    while x < x1:
        for s in (-1, 1):
            santral.lamp_post(S, TRS((x, 0.17, s * (YOL_W / 2 + 0.9)), ry(math.pi / 2 if s > 0 else -math.pi / 2)), h=8.0, on=lamba)
        x += 28.0
    if kavsak is not None:
        S.add(BOX, TRS((kavsak, -0.049, 0), s=(YOL_W, 0.1, 60)), ASFALT)
        for k in range(8):                                                   # yaya gecidi
            S.add(BOX, TRS((kavsak - 6.5, 0.004, -YOL_W / 2 + 0.6 + k * 1.1), s=(3.0, 0.01, 0.55)), CIZGI)


def polis(S, T, el=0.0, t=0.0):
    """trafik polisi: lacivert uniforma, floresan yelek ve reflektor seritler, beyaz sapka ve eldiven.
    el 0..1: sag kol yanda -> havada (dur isareti). Yuz +x'e (gelen araca) donuk."""
    for s in (-1, 1):
        hip = np.array([0, 0.92, 0.1 * s])
        S.add(CYL_LO, T @ align(hip, hip + np.array([0, -0.86, 0]), 0.075), LACIVERT)
        S.add(BOX, T @ TRS((0.05, 0.05, 0.1 * s), s=(0.27, 0.09, 0.11)), SIYAH)
    S.add(CYL_LO, T @ TRS((0, 1.22, 0), s=(0.15, 0.62, 0.21)), YELEK)
    for y in (1.05, 1.3):
        S.add(CYL_LO, T @ TRS((0, y, 0), s=(0.155, 0.05, 0.215)), SERIT)
    S.add(SPH_LO, T @ TRS((0, 1.52, 0), s=(0.13, 0.08, 0.22)), YELEK)
    S.add(SPH_LO, T @ TRS((0.01, 1.68, 0), s=(0.1, 0.12, 0.1)), TEN)
    S.add(CYL, T @ TRS((0.01, 1.79, 0), s=(0.12, 0.06, 0.12)), BEYAZ)
    S.add(BOX, T @ TRS((0.1, 1.77, 0), s=(0.12, 0.02, 0.18)), SIYAH)
    # sol kol asagida, sag kol: yandan yukari
    sh = np.array([0, 1.47, -0.24])
    S.add(CYL_LO, T @ align(sh, sh + np.array([0.05, -0.6, -0.04]), 0.055), LACIVERT)
    S.add(SPH_LO, T @ TRS(tuple(sh + np.array([0.05, -0.64, -0.04])), s=0.05), BEYAZ)
    sh = np.array([0, 1.47, 0.24])
    a = el * 2.6
    d = np.array([math.sin(a) * 0.55, -math.cos(a) * 0.62, 0.06 + 0.04 * el])
    hand = sh + d
    S.add(CYL_LO, T @ align(sh, hand, 0.055), LACIVERT)
    S.add(SPH_LO, T @ TRS(tuple(hand), s=0.055), BEYAZ)
    S.add(BOX, T @ TRS(tuple(hand + np.array([0.0, 0.07 * el, 0])), s=(0.04, 0.1, 0.09)), BEYAZ)


def arac_ciz(S, x, z=-2.2, hiz=1.0, col=(0.6, 0.62, 0.66), yon=1, isik=1.0, tumsek_x=()):
    """+x yonunde giden arac (yon=-1: -x). Tumsek ustunden gecerken hafif sicrama."""
    dy = 0.0
    for tx in tumsek_x:
        q = abs(x - tx)
        if q < 1.6:
            dy = max(dy, 0.07 * math.cos(q / 1.6 * math.pi / 2))
    T = TRS((x, dy, z), ry(math.pi / 2 if yon > 0 else -math.pi / 2))
    arac.binek(S, T, col=col, lights=isik, wheel_rot=-x / 0.34 * yon)
    if isik > 0:
        S.light((x + 8.0 * yon, 0.6, z), 8.0, (1.0, 0.92, 0.8), 1.0 * isik)
