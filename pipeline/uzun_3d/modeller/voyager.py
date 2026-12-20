"""Voyager uzay araci ve radyoizotop jeneratoru (2026-12-20).

Olculer (NASA Voyager SSS): govde ~1,8 m cap, 3,66 m anten, RTG kolu 3,7 m, bilim kolu 3 m, antenler 10 m, yukseklik ~3,8 m.
    import voyager as vy
    vy.arac(S, T, sicak=0..1, cihaz=(1,1,1,1))   # yerel +y: canak ekseni (Dunya yonu), +x: RTG kolu, -x: bilim kolu
    vy.rtg_yer(i)        # i. jeneratorun merkezi (yerel)
    vy.rtg_kesit(S, T, t, isi, akim)              # yarim kesik jenerator: sicak yakit, termokupl bacaklari, soguk kanatlar
"""
import math
import numpy as np
from gercekci import *
import yakit

BEYAZ = Mat(srgb((196, 194, 188)), 0.75, 0.0, pat="boya", scale=1.0)
SIYAH = Mat(srgb((26, 26, 30)), 0.7, 0.1, pat="duz")
ALTIN = Mat(srgb((176, 128, 52)), 0.42, 0.85, pat="fircali", scale=3.0)
GRI = Mat(srgb((128, 130, 134)), 0.55, 0.6, pat="fircali", scale=2.0)
KOYU = Mat(srgb((58, 60, 66)), 0.65, 0.5, pat="fircali", scale=2.0)
BAKIR = Mat(srgb((176, 96, 58)), 0.4, 0.9, pat="fircali", scale=4.0)


def _canak():
    f, R = 1.55, 1.83
    r = np.linspace(0.02, R, 26)
    ic = [(x, x * x / (4 * f)) for x in r]
    dis = [(x, x * x / (4 * f) - 0.035) for x in r]
    a = m_lathe(dis, 96)                              # alt yuz (disari-asagi)
    b = m_lathe(ic[::-1], 96)                         # ust yuz (iceri-yukari)
    k = m_lathe([(R, dis[-1][1]), (R + 0.02, dis[-1][1] + 0.02), (R, ic[-1][1])], 96)
    return np.concatenate([a, b, k], 0)


def _kafes(L, r=0.12, n=18):
    """uc boylamali ince kafes kol, +y boyunca 0..L."""
    P = [np.array([r * math.cos(a), 0, r * math.sin(a)]) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    out = []
    for p in P:
        out.append(m_tube([p, p + (0, L, 0)], 0.008, 6))
    h = L / n
    for k in range(n):
        for j in range(3):
            a, b = P[j] + (0, k * h, 0), P[(j + 1) % 3] + (0, (k + 1) * h, 0)
            out.append(m_tube([a, b], 0.005, 5))
            out.append(m_tube([P[j] + (0, k * h, 0), P[(j + 1) % 3] + (0, k * h, 0)], 0.005, 5))
    return np.concatenate(out, 0)


def _cub(S, T, a, b, r, m):
    S.add(CYL, T @ align(a, b, r), m)


def rtg_yer(i):
    return (1.75 + 0.62 * i, -0.95 - 0.12 * i, 0.0)


def rtg(S, T, sicak=0.0):
    """tek jenerator, ekseni yerel +y; ~0,51 m boy, 0,4 m cap; alti kanat."""
    g = KOYU.but(emi=(0.55 * sicak, 0.16 * sicak, 0.03 * sicak))
    S.add(("vy_rtg_g", lambda: m_lathe([(0.0, -0.255), (0.10, -0.25), (0.135, -0.21), (0.135, 0.21), (0.10, 0.25), (0.0, 0.255)], 48)), T, g)
    for k in range(6):
        a = k * math.pi / 3
        S.add(BOX, T @ TRS((0, 0, 0), ry(a)) @ TRS((0.17, 0, 0), s=(0.09, 0.42, 0.008)), g)
    for y in (-0.2, 0.2):
        S.add(("vy_bilez", lambda: m_torus(0.137, 0.010, 48, 10)), T @ TRS((0, y, 0)), GRI)


def arac(S, T, sicak=0.0, cihaz=(1, 1, 1, 1), manyeto=True):
    S.add(("vy_canak", _canak), T, BEYAZ)
    # ikincil yansitici ve uc ayak
    S.add(("vy_ikincil", lambda: m_lathe([(0.0, -0.03), (0.17, -0.02), (0.2, 0.03), (0.0, 0.07)], 40)), T @ TRS((0, 1.32, 0)), GRI)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        _cub(S, T, (1.15 * math.cos(a), 0.2, 1.15 * math.sin(a)), (0.15 * math.cos(a), 1.32, 0.15 * math.sin(a)), 0.014, BEYAZ)
    S.add(CYL, T @ TRS((0, 0.12, 0), s=(0.16, 0.26, 0.16)), GRI)
    # ongen govde (10 bolme)
    S.add(("vy_govde", lambda: m_lathe([(0.0, -0.235), (0.89, -0.235), (0.89, 0.235), (0.0, 0.235)], 10, smooth=False)), T @ TRS((0, -0.62, 0)), SIYAH)
    for k in range(10):
        a = (k + 0.5) * 2 * math.pi / 10
        m = ALTIN if k % 3 == 0 else (GRI if k % 3 == 1 else KOYU)
        S.add(BOX, T @ TRS((0, -0.62, 0), ry(a)) @ TRS((0.853, 0, 0), s=(0.02, 0.38, 0.44)), m)
    S.add(("vy_plak", lambda: m_lathe([(0.0, 0.0), (0.155, 0.0), (0.155, 0.012), (0.0, 0.012)], 48, smooth=False)),
          T @ TRS((0, -0.62, 0), ry(1.5 * 2 * math.pi / 10)) @ TRS((0.866, 0, 0), rz(-math.pi / 2)), ALTIN)
    S.add(SPH, T @ TRS((0, -0.82, 0), s=0.35), GRI)
    for k in range(6):                                  # canak-govde baglanti cubuklari
        a = k * math.pi / 3
        _cub(S, T, (0.8 * math.cos(a), -0.39, 0.8 * math.sin(a)), (0.95 * math.cos(a + 0.5), 0.1, 0.95 * math.sin(a + 0.5)), 0.016, BEYAZ)
    for k in range(4):                                  # ayaklar (firlatma baglantisi)
        a = k * math.pi / 2 + 0.4
        _cub(S, T, (0.7 * math.cos(a), -0.85, 0.7 * math.sin(a)), (0.5 * math.cos(a), -1.4, 0.5 * math.sin(a)), 0.02, GRI)
    # RTG kolu
    _cub(S, T, (0.75, -0.70, 0.12), (1.5, -0.90, 0.0), 0.022, GRI)
    _cub(S, T, (0.75, -0.80, -0.12), (1.5, -0.90, 0.0), 0.022, GRI)
    d = np.array(rtg_yer(2)) - np.array(rtg_yer(0))
    d = d / np.linalg.norm(d)
    for i in range(3):
        p = np.array(rtg_yer(i))
        rtg(S, T @ align(p - d * 0.5, p + d * 0.5, 1.0), sicak)
        _cub(S, T, p - d * 0.33, p + d * 0.33, 0.05, GRI)
    # bilim kolu ve tarama platformu
    u = np.array((-3.1, -0.75, 0.0))
    for dz, dy in ((0.13, 0.1), (-0.13, 0.1), (0.0, -0.12)):
        _cub(S, T, (-0.8, -0.62 + dy, dz), u + (0.1, dy * 0.6, dz * 0.6), 0.014, GRI)
    for k in range(7):
        x = -0.95 - 0.3 * k
        _cub(S, T, (x, -0.55, 0.12), (x - 0.15, -0.74, 0.0), 0.008, GRI)
        _cub(S, T, (x, -0.55, -0.12), (x - 0.15, -0.74, 0.0), 0.008, GRI)
    S.add(BOX, T @ TRS(u, s=(0.34, 0.28, 0.5)), SIYAH)
    _cub(S, T, u + (-0.05, -0.05, 0.2), u + (-0.05, -0.05, 0.95), 0.10, GRI)        # dar acili kamera
    _cub(S, T, u + (-0.05, 0.2, 0.2), u + (-0.05, 0.2, 0.6), 0.07, KOYU)
    _cub(S, T, u + (0.02, -0.32, 0.1), u + (0.02, -0.32, 0.5), 0.17, ALTIN)
    S.add(BOX, T @ TRS((-1.7, -0.45, 0), s=(0.3, 0.24, 0.26)), KOYU)
    S.add(BOX, T @ TRS((-2.35, -0.48, 0), s=(0.22, 0.2, 0.24)), ALTIN)
    for p, c in zip(CIHAZ, cihaz):                                                  # cihaz durum isiklari
        S.add(SPH_LO, T @ TRS(p, s=0.035), Mat((0.02, 0.03, 0.03), 0.6, emi=(0.15 * c, 1.5 * c, 0.6 * c)))
        if c > 0.02:
            S.particle(tuple((T @ np.array([*p, 1.0]))[:3]), 0.22, (0.25, 1.0, 0.55, 0.55 * c), kind=0, add=True)
    # plazma dalgasi antenleri (10 m) ve manyetometre kolu
    for s in (-1, 1):
        _cub(S, T, (0.3 * s, -0.85, -0.6), (0.3 * s + 5.5 * s, -2.6, -8.0), 0.012, GRI)
    if manyeto:
        S.add(("vy_kafes", lambda: _kafes(9.0)), T @ TRS((0.0, -0.7, 0.75), rx(math.pi / 2 - 0.12) @ ry(0.3)), GRI)


CIHAZ = [(-1.7, -0.29, 0.10), (-2.35, -0.34, 0.10), (-3.1, -0.56, 0.10), (-3.15, -0.8, 0.27)]


# ----------------------------------------------------------------- kesit (buyutulmus, birim ~ yaricap 1)
def rtg_kesit(S, T, t, isi=1.0, akim=1.0, kanat=True):
    """ekseni yerel +y, boy 4: ortada sicak plutonyum topaklari, cevrede termokupl bacak ciftleri, dista soguk kabuk."""
    for k in range(6):                                  # yakit istifi
        y = -1.5 + 0.6 * k
        S.add(("vy_yakit", lambda: m_lathe([(0.0, -0.5), (0.9, -0.5), (1.0, -0.4), (1.0, 0.4), (0.9, 0.5), (0.0, 0.5)], 64)),
              T @ TRS((0, y, 0), s=(0.42, 0.54, 0.42)),
              Mat((0.12, 0.04, 0.02), 0.8, emi=(0.50 * isi, 0.095 * isi, 0.009 * isi)))
    a0, a1 = 0.0, 1.5 * math.pi * 0.86
    R0 = ry(-2.35)
    S.add(("vy_kabuk", lambda: yakit.m_arc_tube(1.30, 1.22, a0, a1, 72)), T @ TRS((0, 0, 0), R0, (1, 4.0, 1)), KOYU.but(rough=0.7))
    S.add(("vy_ickabuk", lambda: yakit.m_arc_tube(0.60, 0.56, a0, a1, 72)), T @ TRS((0, 0, 0), R0, (1, 3.8, 1)),
          GRI.but(emi=(0.30 * isi, 0.07 * isi, 0.01 * isi)))
    na = 15
    for j in range(9):
        y = -1.68 + j * 0.42
        for i in range(na):
            a = a0 + (i + 0.5) / na * (a1 - a0)
            for s, m in ((-0.045, BAKIR), (0.045, GRI)):                    # iki farkli malzemeden bacak cifti
                S.add(BOX, T @ TRS((0, y, 0), R0 @ ry(-a - s)) @ TRS((0.91, 0, 0), s=(0.58, 0.11, 0.065)), m)
    if kanat:
        for i in range(5):
            a = a0 + (i + 0.5) / 5 * (a1 - a0)
            S.add(BOX, T @ TRS((0, 0, 0), R0 @ ry(-a)) @ TRS((1.62, 0, 0), s=(0.66, 3.8, 0.05)), KOYU)
    for y in (-2.05, 2.05):
        S.add(("vy_kapakk", lambda: yakit.m_arc_tube(1.34, 0.30, a0, a1, 72)), T @ TRS((0, y, 0), R0, (1, 0.10, 1)), GRI)
    if akim > 0.01:                                     # bacaklardan disari akan elektrik
        rng = np.random.default_rng(8)
        for k in range(150):
            a = a0 + (rng.integers(0, na) + 0.5) / na * (a1 - a0)
            y = -1.68 + rng.integers(0, 9) * 0.42
            f = (t * rng.uniform(0.5, 0.9) + rng.uniform()) % 1.0
            r = 0.62 + 0.6 * f
            M = (T @ TRS((0, 0, 0), R0 @ ry(-a)))
            p = (M @ np.array([r, y + 0.13, 0.0, 1.0]))[:3]
            S.particle(tuple(p), 0.11, (0.35, 0.8, 1.0, 0.95 * akim * math.sin(f * math.pi)), kind=0, add=True)
