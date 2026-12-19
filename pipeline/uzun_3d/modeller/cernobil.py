"""Cernobil 4. unite ve cevresi (pipeline/stil_3d/render_cernobil_tahliye_3d.py modelinin uzun bolum kopyasi, 2026-12-19)."""
import math
import numpy as np
from gercekci import *
import santral, cevre

ZEMIN_MAT = Mat(srgb((56, 56, 58)), 1.0, 0.0, pat="beton", scale=0.35)
_GORUS = [((-560, 200, 700), (10, 60, -20)), ((-420, 170, 620), (40, 60, -10)), ((-480, 185, 660), (30, 60, -15))]

# ----------------------------------------------------------------- malzemeler (mat)
BLOK = Mat(srgb((176, 172, 162)), 0.9, pat="beton", scale=0.3)
BLOK_KOYU = Mat(srgb((92, 88, 82)), 0.95, pat="beton", scale=0.4)
YANIK = Mat(srgb((48, 44, 40)), 1.0, pat="beton", scale=0.6)
KIRMIZI = Mat(srgb((150, 52, 42)), 0.85, pat="boya", scale=0.4)
BEYAZ = Mat(srgb((196, 194, 188)), 0.85, pat="boya", scale=0.4)
SU = Mat(srgb((34, 46, 54)), 0.8, 0.0, pat="su", scale=0.25)

U4 = np.array((75.0, 0.0, 0.0))          # hasarli 4. unite reaktor blogu
BACA = np.array((37.0, 0.0, -18.0))
BH = 150.0


def baca(S):
    """havalandirma bacasi: konik govde, ust kisimda kirmizi-beyaz bantlar."""
    n = 10
    for i in range(n):
        y0, y1 = BH * i / n, BH * (i + 1) / n
        r0, r1 = 6.0 - 2.4 * i / n, 6.0 - 2.4 * (i + 1) / n
        m = BLOK if i < 4 else (KIRMIZI if i % 2 == 0 else BEYAZ)
        S.add(Q(CYL_LO, CYL), align(tuple(BACA + (0, y0, 0)), tuple(BACA + (0, y1, 0)), 0.5 * (r0 + r1)), m)
    for k in range(4):                    # dort kafes ayagi
        a = math.pi / 4 + k * math.pi / 2
        p0 = BACA + (math.cos(a) * 16, 0, math.sin(a) * 16)
        p1 = BACA + (math.cos(a) * 5, BH * 0.62, math.sin(a) * 5)
        S.add(Q(CYL_LO, CYL), align(tuple(p0), tuple(p1), 0.6), santral.CELIK_KOYU)


def reaktor_blogu(S, x, hasar=False, t=0.0, duman=1.0):
    santral.building(S, TRS((x, 0, 0)), 64, 46 if hasar else 70, 58, BLOK, windows=0)
    santral.building(S, TRS((x, 0, -40)), 64, 26, 22, BLOK_KOYU, windows=4)       # yan bina
    if not hasar:
        return
    rng = np.random.default_rng(4)
    for k in range(14):                   # kirik ust duvarlar, cokmus cati parcalari
        px = x + rng.uniform(-30, 30)
        pz = rng.uniform(-26, 26)
        h = rng.uniform(4, 24)
        edge = rng.random() < 0.6
        if edge:
            pz = 27.5 * np.sign(pz) if rng.random() < 0.5 else pz
        S.add(BOX, TRS((px, 46 + h / 2, pz), ry(rng.uniform(0, 3.1)), (rng.uniform(4, 14), h, rng.uniform(1.0, 3.0))),
              YANIK if k % 3 else BLOK_KOYU)
    S.add(BOX, TRS((x, 46.5, 0), s=(52, 1.0, 46)), YANIK)
    if duman > 0:                         # koyu duman (ruzgarla egilir) ve icten kucuk turuncu yangin isigi
        rng = np.random.default_rng(9)
        n = int(220 * (1.8 if Q2 else 1.0))
        for k in range(n):
            ph = (k / n + t * 0.03) % 1.0
            ang = rng.uniform(0, 6.28)
            rr = rng.uniform(0, 14)
            pos = (x + math.cos(ang) * rr + ph ** 1.3 * 160, 48 + ph * 190, math.sin(ang) * rr + ph * 40)
            a = 0.48 * duman * (1 - ph) ** 1.2 * min(1.0, ph * 8)
            g = 0.20 + 0.25 * ph
            S.particle(pos, 14 + 40 * ph, (g, g * 0.97, g * 0.94, a), kind=1, seed=k * 0.37 + ph, rot=k)
        S.light((x, 50, 0), 26.0, (1.0, 0.55, 0.25), 0.9 * duman)


def santral_sahne(S, t, goz, duman=1.0):
    S.add(BOX, TRS((0, 0.04, 20), s=(420, 0.08, 200)), ZEMIN_MAT)
    for i, x in enumerate((-150.0, -75.0, 0.0)):
        reaktor_blogu(S, x)
    reaktor_blogu(S, U4[0], hasar=True, t=t, duman=duman)
    santral.building(S, TRS((-37, 0, 70)), 300, 30, 50, santral.PANEL, doors=4, windows=12)   # turbin salonu
    santral.building(S, TRS((150, 0, 60)), 40, 18, 30, santral.BETON, windows=4)
    baca(S)
    for k in range(3):
        santral.pylon(S, TRS((-260 + k * 60, 0, 150 + k * 20)), 34)
    santral.fence(S, TRS((-20, 0, 125)), 260)
    santral.car(S, TRS((60, 0, 112), ry(math.pi / 2)), col=(0.7, 0.72, 0.74))
    cevre.cevre_doldur(S, (0, 0, 0), 330.0, 11, "santral_gunduz", goz=goz, t=t, gol=(-40.0, -720.0, 520.0, 260.0),
                       gorus=_GORUS, su_mat=SU)
