"""Bolum 14 modelleri (kazalardan sonra ne degisti): atolyede acik araba iskeleti (kemer, hava yastigi, fren), yuvali santral maketi,
santral agi, konferans masasi, denetleyen/isleten kurum, masa telefonu, suya giren araba kesiti, malzeme deposu, toplanti, olcek basamaklari.
Hepsi sade, logosuz ve bayraksiz (2026-12-25)."""
import math
import numpy as np
from gercekci import *
import santral, uc_cer as UC, uc_fuk as FK, acil as AC, arac, doz as DZ, guvenlik as GV

E = np.eye(4)
PI = math.pi
clamp, sm = UC.clamp, UC.sm
AH, CELIK, KOYU, SIYAH = UC.AHSAP, UC.CELIK, UC.KOYU, UC.SIYAH
KIR, BET, PAN, PAN2, SARI = FK.KIR, FK.BET, FK.PAN, FK.PAN2, FK.SARI
KAGIT = Mat(srgb((196, 192, 180)), 0.95, 0.0, pat="kagit", scale=4.0)
KUMAS = Mat(srgb((66, 78, 94)), 0.97, 0.0, pat="kagit", scale=6.0)
BOYA = Mat(srgb((58, 96, 122)), 0.55, 0.3)
KEMER = Mat(srgb((206, 120, 36)), 0.85, 0.0, emi=(0.10, 0.045, 0.008))
YASTIK = Mat(srgb((184, 186, 180)), 0.95, 0.0, pat="kagit", scale=5.0)
LASTIK = Mat(srgb((30, 31, 33)), 0.9)
KIRMIZI = Mat(srgb((176, 42, 32)), 0.6, 0.1)
MURE = Mat(srgb((96, 100, 108)), 0.9)


def _boru(S, key, P, r, mat, T=E):
    S.add((key, lambda: m_tube(np.array(P, float), r, 12)), T, mat)


# ================================================================= ARABA ISKELETI (on: +x, 1 birim = 1 m)
def _siluet():
    return [(-2.05, 0.50), (-2.05, 0.95), (-1.55, 1.02), (-1.05, 1.42), (0.05, 1.45), (0.72, 1.02), (1.85, 0.86), (2.05, 0.50)]


def iskelet(S, T, u, kemer=0.0, yastik=0.0, fren=0.0, goster=0.5, don=0.0):
    """disi borularla cizilmis acik araba: koltuk, direksiyon, motor; kemer/yastik/fren 0..1 yerine gelir."""
    P = _siluet()
    Q = []
    for a, b in zip(P[:-1], P[1:]):
        for k in range(8):
            Q.append((a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8))
    Q.append(P[-1])
    Q = np.array(Q)
    for _ in range(3):
        Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    for s in (-1, 1):
        _boru(S, "ud_sil%d" % s, [(x, y, s * (0.80 if y < 1.0 else 0.80 - 0.32 * (y - 1.0))) for x, y in Q], 0.034, BOYA, T)
        S.add(BOX, T @ TRS((0, 0.42, s * 0.62), s=(4.0, 0.10, 0.09)), KOYU)
        S.add(BOX, T @ TRS((-0.28, 0.93, s * 0.78), s=(0.06, 0.92, 0.05)), BOYA)
    for x in (-2.05, -1.05, 0.05, 2.05):
        y = {-2.05: 0.80, -1.05: 1.40, 0.05: 1.43, 2.05: 0.52}[x]
        S.add(CYL, T @ align((x, y, -0.70), (x, y, 0.70), 0.028), BOYA)
    for x in (-1.6, -0.9, 0.1, 0.9, 1.6):
        S.add(BOX, T @ TRS((x, 0.42, 0), s=(0.08, 0.07, 1.24)), KOYU)
    S.add(BOX, T @ TRS((-0.35, 0.47, 0), s=(1.9, 0.03, 1.2)), Mat(srgb((64, 68, 74)), 0.9))
    for (x, f) in ((1.32, 1), (-1.32, 0)):                                   # tekerler ve fren
        for s in (-1, 1):
            W = T @ TRS((x, 0.34, s * 0.84), rx(PI / 2))
            Wd = W @ TRS((0, 0, 0), ry(-don))
            S.add(("ud_las", lambda: m_torus(0.255, 0.088, 56, 18)), Wd, LASTIK)
            S.add(CYL, Wd @ TRS((0, 0, 0), s=(0.055, 0.17, 0.055)), CELIK)
            for i in range(5):
                a = 2 * PI * i / 5
                S.add(CYL_LO, Wd @ align((0, 0, 0), (0.20 * math.cos(a), 0, 0.20 * math.sin(a)), 0.018), CELIK)
            S.add(("ud_jant", lambda: m_torus(0.205, 0.022, 48, 10)), Wd, CELIK)
            q = sm(fren)
            if q > 0.01:                                                    # yeni disk ve kirmizi kaliper disaridan kayar
                d = s * (1 - q) * 1.1
                D = T @ TRS((x, 0.34, s * 0.70 + d), rx(PI / 2))
                S.add(CYL, D @ TRS((0, 0, 0), s=(0.170, 0.024, 0.170)), Mat(srgb((158, 162, 168)), 0.45, 0.7, pat="fircali", scale=6.0))
                S.add(BOX, T @ TRS((x - 0.13, 0.44, s * 0.72 + d), rz(0.7), (0.17, 0.10, 0.11)), KIRMIZI)
            else:
                S.add(CYL, T @ TRS((x, 0.34, s * 0.71), rx(PI / 2), (0.12, 0.05, 0.12)), KIR)
    S.add(("ud_blok", lambda: santral.m_chamfer_box(0.72, 0.42, 0.62, 0.05)), T @ TRS((1.25, 0.70, 0)), Mat(srgb((98, 104, 112)), 0.6, 0.5, pat="fircali", scale=3.0))
    S.add(BOX, T @ TRS((1.25, 0.94, 0), s=(0.62, 0.07, 0.30)), KIRMIZI.but(emi=(0, 0, 0)))
    for i in range(4):
        S.add(CYL, T @ TRS((1.0 + i * 0.17, 0.99, 0), s=(0.03, 0.06, 0.03)), KOYU)
    for i in range(6):
        S.add(BOX, T @ TRS((1.90, 0.52 + i * 0.05, 0), s=(0.03, 0.02, 0.9)), KOYU)
    for s in (-1, 1):                                                       # koltuklar
        z = s * 0.36
        S.add(("ud_minder", lambda: santral.m_chamfer_box(0.52, 0.16, 0.46, 0.05)), T @ TRS((-0.42, 0.62, z)), KUMAS)
        S.add(("ud_sirt", lambda: santral.m_chamfer_box(0.15, 0.64, 0.46, 0.05)), T @ TRS((-0.74, 0.96, z), rz(0.22)), KUMAS)
        S.add(("ud_bas", lambda: santral.m_chamfer_box(0.09, 0.17, 0.26, 0.03)), T @ TRS((-0.86, 1.32, z), rz(0.22)), KUMAS)
    S.add(("ud_gogus", lambda: santral.m_chamfer_box(0.26, 0.20, 1.30, 0.05)), T @ TRS((0.52, 0.92, 0)), Mat(srgb((44, 48, 54)), 0.85))
    D = T @ TRS((0.20, 0.98, 0.36), rz(0.42) @ rz(PI / 2))
    S.add(("ud_dir", lambda: m_torus(0.17, 0.016, 56, 12)), D, SIYAH)
    S.add(CYL, D @ TRS((0, 0, 0), s=(0.055, 0.04, 0.055)), KOYU)
    for i in range(3):
        a = 2 * PI * i / 3 + 0.5
        S.add(CYL_LO, D @ align((0, 0, 0), (0.165 * math.cos(a), 0, 0.165 * math.sin(a)), 0.011), KOYU)
    S.add(CYL, T @ align((0.20, 0.98, 0.36), (0.46, 0.86, 0.36), 0.024), KOYU)
    G_ = T @ TRS((0.375, 1.130, 0.02), rz(0.42))                            # hiz gostergesi
    S.add(CYL, G_ @ TRS((0, 0, 0), rz(PI / 2), (0.080, 0.03, 0.080)), Mat(srgb((150, 154, 150)), 0.9))
    a = -2.2 + 4.4 * clamp(goster)
    S.add(CYL_LO, G_ @ align((-0.02, 0, 0), (-0.02, 0.066 * math.cos(a), 0.066 * math.sin(a)), 0.005), KIRMIZI)
    for i in range(9):
        b = -2.2 + 4.4 * i / 8
        S.add(CYL_LO, G_ @ align((-0.018, 0.060 * math.cos(b), 0.060 * math.sin(b)), (-0.018, 0.074 * math.cos(b), 0.074 * math.sin(b)), 0.003), SIYAH)
    if kemer > 0.01:                                                         # kemer yukaridan asagi cekilir
        q = sm(kemer)
        for s in (-1, 1):
            z = s * 0.36
            A = np.array((-0.34, 1.30, z + s * 0.36))
            B_ = np.array((-0.40, 0.72, z - s * 0.24))
            m1, m2 = np.array((-0.55, 1.24, z + s * 0.12)), np.array((-0.52, 0.95, z - s * 0.06))
            pts = [A, m1, m2, B_]
            top = q * 3
            for i in range(3):
                w = clamp(top - i)
                if w > 0:
                    b = pts[i] + (pts[i + 1] - pts[i]) * w
                    S.add(CYL_LO, T @ align(pts[i], b, 0.022), KEMER)
                    S.add(SPH, T @ TRS(tuple(b), s=0.024), KEMER)
            if q > 0.95:
                S.add(CYL_LO, T @ align(B_, (-0.40, 0.72, z + s * 0.24), 0.022), KEMER)
            S.add(BOX, T @ TRS(tuple(A), s=(0.06, 0.09, 0.04)), KOYU)
            S.add(BOX, T @ TRS(tuple(B_ + np.array((0, -0.02, 0))), s=(0.05, 0.10, 0.04)), KIRMIZI)
    if yastik > 0.01:
        q = sm(yastik)
        q = q * (1 + 0.10 * math.sin(PI * min(1, yastik)))
        S.add(SPH, T @ TRS((0.10 - 0.10 * q, 1.02, 0.36), rz(0.42), (0.04 + 0.13 * q, 0.03 + 0.25 * q, 0.03 + 0.25 * q)), YASTIK)
        S.add(SPH, T @ TRS((0.34 - 0.10 * q, 1.02, -0.36), rz(0.2), (0.04 + 0.15 * q, 0.03 + 0.25 * q, 0.03 + 0.27 * q)), YASTIK)


def _profil(x):
    P = np.array(_siluet())
    X = np.concatenate([[-2.09], P[1:-1, 0], [2.09]])
    Y = np.concatenate([[0.90], P[1:-1, 1], [0.62]])
    k = np.linspace(-2.09, 2.09, 121)
    y = np.maximum(np.interp(k, X, Y), np.interp(k, [0.6, 0.8, 1.7, 2.09], [0.0, 1.10, 1.02, 0.80]))   # kaput motoru ortsun
    for _ in range(14):
        y[1:-1] = (y[:-2] + 2 * y[1:-1] + y[2:]) / 4
    return np.interp(x, k, y)


def _m_kabuk(cam=False):
    """araba kaportasi: profilin iki yandan ve ustten kapatilmasi; cam=True yalniz yan camlar."""
    def zz(y):
        return 0.84 if y < 0.98 else 0.84 - 0.36 * (y - 0.98)
    tri = []
    def dort(a, b, c, d):
        n = np.cross(np.subtract(b, a), np.subtract(d, a))
        n = n / max(1e-9, np.linalg.norm(n))
        for p in (a, b, c, a, c, d):
            tri.append((*p, *n))
    if cam:
        xs = np.linspace(-1.02, 0.42, 25)
        for s in (-1, 1):
            for a, b in zip(xs[:-1], xs[1:]):
                if -0.34 < (a + b) / 2 < -0.26:
                    continue
                ya, yb = _profil(a) - 0.09, _profil(b) - 0.09
                if min(ya, yb) < 1.05:
                    continue
                q = [(a, 1.04, s * (zz(1.04) + 0.006)), (b, 1.04, s * (zz(1.04) + 0.006)), (b, yb, s * (zz(yb) + 0.006)), (a, ya, s * (zz(ya) + 0.006))]
                dort(*(q if s > 0 else q[::-1]))
        for x0, x1 in ((-1.42, -1.10), (0.20, 0.62)):                      # on ve arka cam
            y0, y1 = _profil(x0), _profil(x1)
            z0, z1 = zz(y0) - 0.10, zz(y1) - 0.10
            dort((x0, y0 + 0.008, z0), (x1, y1 + 0.008, z1), (x1, y1 + 0.008, -z1), (x0, y0 + 0.008, -z0))
        return np.array(tri, np.float32)
    xs = np.linspace(-2.09, 2.09, 121)
    def alt(x):                                                             # camurluk bosluklari
        y = 0.36
        for c in (-1.32, 1.32):
            d = 0.42 ** 2 - (x - c) ** 2
            if d > 0:
                y = max(y, 0.34 + math.sqrt(d))
        return y
    for a, b in zip(xs[:-1], xs[1:]):
        ya, yb = _profil(a), _profil(b)
        for s in (-1, 1):
            Ya = [alt(a), max(alt(a), min(0.98, ya)), ya]
            Yb = [alt(b), max(alt(b), min(0.98, yb)), yb]
            for i in range(2):
                q = [(a, Ya[i], s * zz(Ya[i])), (b, Yb[i], s * zz(Yb[i])), (b, Yb[i + 1], s * zz(Yb[i + 1])), (a, Ya[i + 1], s * zz(Ya[i + 1]))]
                dort(*(q if s > 0 else q[::-1]))
        dort((a, ya, zz(ya)), (b, yb, zz(yb)), (b, yb, -zz(yb)), (a, ya, -zz(ya)))
    for x, s in ((-2.09, -1), (2.09, 1)):
        y = _profil(x)
        q = [(x, 0.36, 0.84), (x, 0.36, -0.84), (x, y, -0.84), (x, y, 0.84)]
        dort(*(q if s > 0 else q[::-1]))
    return np.array(tri, np.float32)


def kaporta(S, T, u):
    iskelet(S, T, u, 1, 1, 1)
    S.add(("ud_kabuk", _m_kabuk), T, Mat(srgb((62, 104, 130)), 0.42, 0.25))
    S.add(("ud_kcam", lambda: _m_kabuk(True)), T, Mat(srgb((26, 34, 42)), 0.25, 0.2))
    for s in (-1, 1):
        S.add(CYL, T @ TRS((2.085, 0.60, s * 0.60), rz(PI / 2), (0.075, 0.03, 0.075)), Mat(srgb((186, 188, 180)), 0.4))
        S.add(BOX, T @ TRS((-2.09, 0.78, s * 0.64), s=(0.03, 0.08, 0.24)), KIRMIZI)
        S.add(BOX, T @ TRS((-0.52, 0.93, s * 0.85), s=(0.16, 0.022, 0.02)), CELIK)
        S.add(BOX, T @ TRS((-0.30, 0.68, s * 0.843), s=(0.010, 0.56, 0.008)), KOYU)
        S.add(BOX, T @ TRS((0.60, 0.68, s * 0.843), s=(0.010, 0.52, 0.008)), KOYU)
    S.add(BOX, T @ TRS((2.09, 0.46, 0), s=(0.05, 0.10, 1.60)), KOYU)
    S.add(BOX, T @ TRS((-2.09, 0.46, 0), s=(0.05, 0.10, 1.60)), KOYU)


def atolye(S, u):
    """tamirhane: beton zemin, takim dolaplari, tavan lambalari."""
    S.add(BOX, TRS((0, -0.06, 0), s=(40, 0.12, 40)), Mat(srgb((112, 114, 114)), 0.9, 0.0, pat="beton", scale=0.4))
    S.add(BOX, TRS((0, 3.0, -6.0), s=(30, 6.2, 0.2)), Mat(srgb((104, 116, 124)), 0.95, 0.0, pat="beton", scale=0.3))
    S.add(BOX, TRS((0, 0.55, -5.86), s=(30, 1.1, 0.06)), Mat(srgb((62, 84, 98)), 0.9))
    for x in (-6.2, -4.9, 4.6, 5.9):
        S.add(("ud_dolap", lambda: santral.m_chamfer_box(1.15, 1.05, 0.62, 0.03)), TRS((x, 0.55, -5.4)), Mat(srgb((150, 58, 42)) if x in (-4.9, 5.9) else srgb((70, 92, 108)), 0.6, 0.2))
        for i in range(4):
            S.add(BOX, TRS((x, 0.22 + i * 0.23, -5.07), s=(0.7, 0.03, 0.03)), CELIK)
    S.add(BOX, TRS((0, 2.35, -5.86), s=(5.2, 1.7, 0.05)), Mat(srgb((84, 78, 68)), 0.95))
    rng = np.random.default_rng(4)
    for i in range(16):                                                     # duvarda takimlar
        x, L = -2.35 + i * 0.31, rng.uniform(0.35, 0.75)
        S.add(CYL, align((x, 2.95, -5.80), (x, 2.95 - L, -5.80), 0.026), CELIK)
        S.add(SPH, TRS((x, 2.95 - L, -5.80), s=(0.07, 0.09, 0.03)), (KIRMIZI, KOYU, CELIK)[i % 3])
    for x in (-3.2, 3.2):
        S.add(BOX, TRS((x, 5.2, -2.2), s=(2.4, 0.08, 0.22)), Mat(srgb((180, 184, 186)), 0.8, emi=(0.75, 0.76, 0.74)))
    for s in (-1, 1):                                                       # lift kaideleri
        S.add(BOX, TRS((0, 0.05, s * 0.42), s=(2.0, 0.10, 0.16)), SARI)
    S.light((-3, 4.6, 3.5), 16, (0.95, 0.97, 1.0), 0.9)
    S.light((4, 4.2, 4), 14, (1.0, 0.93, 0.82), 0.6)


# ================================================================= YUVALI SANTRAL MAKETI
YUVA_X = (-0.42, -0.14, 0.14, 0.42)


def _parca(S, T, i):
    if i == 0:                                                              # gosterge ve kisi
        S.add(CYL, T @ TRS((0, 0.075, 0), rx(PI / 2), (0.055, 0.02, 0.055)), KOYU)
        S.add(CYL, T @ TRS((0, 0.075, 0.011), rx(PI / 2), (0.048, 0.004, 0.048)), KAGIT)
        S.add(CYL_LO, T @ align((0, 0.075, 0.016), (0.026, 0.103, 0.016), 0.0035), KIRMIZI)
        for k in range(7):
            a = PI * (0.1 + 0.8 * k / 6)
            S.add(CYL_LO, T @ align((0.036 * math.cos(a), 0.075 + 0.036 * math.sin(a), 0.014), (0.045 * math.cos(a), 0.075 + 0.045 * math.sin(a), 0.014), 0.0016), SIYAH)
        S.add(CYL, T @ TRS((0, 0.012, 0), s=(0.020, 0.024, 0.020)), KOYU)
    elif i == 1:                                                            # kontrol cubugu demeti
        S.add(CYL, T @ TRS((0, 0.150, 0), s=(0.048, 0.012, 0.048)), CELIK)
        for k in range(5):
            a = 2 * PI * k / 5
            S.add(CYL, T @ align((0.034 * math.cos(a), 0.005, 0.034 * math.sin(a)), (0.034 * math.cos(a), 0.148, 0.034 * math.sin(a)), 0.0075), Mat(srgb((92, 98, 108)), 0.5, 0.6))
        S.add(CYL, T @ TRS((0, 0.172, 0), s=(0.008, 0.045, 0.008)), CELIK)
    else:                                                                   # tasinabilir pompa
        S.add(BOX, T @ TRS((0, 0.035, 0), s=(0.13, 0.016, 0.075)), KOYU)
        S.add(CYL, T @ TRS((-0.02, 0.082, 0), rz(PI / 2), (0.034, 0.075, 0.034)), SARI)
        S.add(CYL, T @ TRS((0.038, 0.076, 0), rx(PI / 2), (0.032, 0.045, 0.032)), BOYA)
        S.add(CYL, T @ TRS((0.038, 0.115, 0), s=(0.010, 0.04, 0.010)), BOYA)
        for s in (-1, 1):
            S.add(("ud_tk", lambda: m_torus(0.020, 0.008, 24, 8)), T @ TRS((-0.045, 0.026, s * 0.045), rx(PI / 2)), LASTIK)


def maket(S, u, on=(0, 0, 0, 0), bos=0.0):
    """masada santral maketi; onunde dort yuva. on[i]: parca iner. bos: dorduncu yuvanin isigi."""
    S.add(BOX, TRS((0, -0.05, 0), s=(3.4, 0.1, 2.2)), AH)
    S.add(("ud_kaide", lambda: santral.m_chamfer_box(1.24, 0.07, 0.86, 0.015)), TRS((0, 0.035, 0)), Mat(srgb((82, 60, 44)), 0.6, 0.0, pat="ahsap", scale=3.0))
    S.add(BOX, TRS((0, 0.072, -0.14), s=(1.16, 0.006, 0.52)), FK.CIM)
    S.add(CYL, TRS((-0.05, 0.155, -0.16), s=(0.095, 0.17, 0.095)), PAN2)      # koruma binasi
    S.add(SPH, TRS((-0.05, 0.24, -0.16), s=(0.095, 0.075, 0.095)), PAN2)
    S.add(BOX, TRS((0.19, 0.125, -0.15), s=(0.30, 0.105, 0.15)), PAN)
    S.add(BOX, TRS((0.19, 0.181, -0.15), s=(0.31, 0.008, 0.16)), KIR)
    S.add(BOX, TRS((-0.05, 0.105, -0.01), s=(0.16, 0.065, 0.09)), PAN)
    S.add(("ud_kule", lambda: m_hyperboloid(0.115, 0.070, 0.080, 0.34, 0.25)), TRS((-0.40, 0.075, -0.20)), BET)
    S.add(CYL, TRS((0.42, 0.20, -0.24), s=(0.010, 0.25, 0.010)), PAN2)
    for x, z in ((-0.22, 0.03), (-0.27, 0.06), (0.42, 0.02), (0.48, -0.06), (0.36, 0.05), (-0.52, 0.04)):
        S.add(CYL_LO, TRS((x, 0.09, z), s=(0.004, 0.03, 0.004)), AH)
        S.add(SPH, TRS((x, 0.118, z), s=(0.020, 0.026, 0.020)), Mat(srgb((66, 90, 50)), 1.0))
    for i, x in enumerate(YUVA_X):
        T = TRS((x, 0.071, 0.27))
        S.add(CYL, T @ TRS((0, 0.0015, 0), s=(0.080, 0.003, 0.080)), Mat(srgb((30, 28, 28)), 0.9))
        g = on[i] if i < 3 else bos
        e = 0.65 * clamp(g * (1.0 if i < 3 else 0.75 + 0.25 * math.sin(u * 2.4)))
        S.add(("ud_yuva", lambda: m_torus(0.084, 0.006, 56, 10)), T @ TRS((0, 0.003, 0)), Mat(srgb((150, 126, 80)), 0.5, 0.4, emi=(0.95 * e, 0.52 * e, 0.12 * e)))
        if i < 3 and on[i] > 0.01:
            q = sm(on[i])
            _parca(S, T @ TRS((0, 0.004 + 0.42 * (1 - q), 0)), i)


# ================================================================= MASADA UC UYARI
def uyarilar(S, u, k=3.0, emir=False):
    """yan yana uc kagit: vana, cubuk, dalga (emir=True: pompa, havuz, bosaltma)."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.8, 0.06, 1.6)), AH)
    for i, x in enumerate((-0.27, 0.0, 0.27)):
        q = sm(k - i)
        if q <= 0.01:
            continue
        T = TRS((x, 0.003, 0.55 * (1 - q)), ry(0.05 * (1 - i)))
        S.add(BOX, T, KAGIT) if False else S.add(BOX, T @ TRS((0, 0, 0), s=(0.21, 0.003, 0.297)), KAGIT)
        S.add(BOX, T @ TRS((0, 0.002, -0.118), s=(0.13, 0.0008, 0.010)), Mat(srgb((44, 84, 124)), 0.8))
        for j in range(4):
            S.add(BOX, T @ TRS((-0.012 * (j == 3), 0.002, 0.078 + j * 0.014), s=(0.15 - 0.03 * (j == 3), 0.0006, 0.003)), MURE)
        M = T @ TRS((0, 0.004, -0.02))
        C = Mat(srgb((176, 62, 40)), 0.8)
        L = Mat(srgb((44, 84, 124)), 0.8)
        def ciz_(P, m=L, r=0.0018):
            for a, b in zip(P[:-1], P[1:]):
                S.add(CYL_LO, M @ align((a[0], 0, a[1]), (b[0], 0, b[1]), r), m)
        if not emir and i == 0:                                             # vana cizimi
            ciz_([(-0.075, 0.03), (-0.03, 0.03)]); ciz_([(0.03, 0.03), (0.075, 0.03)])
            ciz_([(-0.03, 0.055), (-0.03, 0.005), (0.03, 0.055), (0.03, 0.005), (-0.03, 0.055)])
            ciz_([(0, 0.03), (0, -0.02)]); ciz_([(-0.025, -0.02), (0.025, -0.02)], C, 0.0026)
        elif not emir and i == 1:                                           # cubuk ve ucu
            ciz_([(-0.028, 0.065), (-0.028, -0.065)]); ciz_([(0.028, 0.065), (0.028, -0.065)])
            ciz_([(-0.010, -0.065), (-0.010, 0.0), (0.010, 0.0), (0.010, -0.065)])
            ciz_([(-0.010, 0.006), (-0.010, 0.045), (0.010, 0.045), (0.010, 0.006), (-0.010, 0.006)], C, 0.0026)
        elif not emir:                                                      # dalga ve duvar
            ciz_([(-0.08, 0.05), (0.08, 0.05)], MURE, 0.0012)
            ciz_([(0.045, 0.05), (0.045, 0.018)], L, 0.003)
            ciz_([(-0.08 + 0.16 * t / 24, 0.045 - 0.095 * math.exp(-((t / 24 - 0.52) / 0.17) ** 2)) for t in range(25)], C, 0.0026)
        elif i == 0:                                                        # pompa
            ciz_([(0.035 * math.cos(a) - 0.02, 0.01 + 0.035 * math.sin(a)) for a in np.linspace(0, 2 * PI, 25)])
            ciz_([(-0.02, -0.025), (0.07, -0.025)], C, 0.0026); ciz_([(-0.055, 0.05), (0.03, 0.05)], MURE)
        elif i == 1:                                                        # havuz duzeyi
            ciz_([(-0.065, -0.045), (-0.065, 0.05), (0.065, 0.05), (0.065, -0.045)])
            ciz_([(-0.063, -0.015), (0.063, -0.015)], C, 0.0026)
            for x_ in (-0.03, 0, 0.03):
                ciz_([(x_, 0.048), (x_, 0.018)], MURE)
        else:                                                               # bosaltma borusu
            ciz_([(0.045 * math.cos(a), 0.02 + 0.045 * math.sin(a)) for a in np.linspace(0, 2 * PI, 29)])
            ciz_([(0.0, -0.025), (0.0, -0.05), (0.06, -0.05), (0.06, -0.075)], C, 0.0026)
        if emir:
            S.add(CYL, T @ TRS((0.07, 0.003, 0.118), s=(0.016, 0.004, 0.016)), Mat(srgb((140, 40, 34)), 0.6))
    S.add(CYL, TRS((0.62, 0.05, -0.28), s=(0.045, 0.10, 0.045)), Mat(srgb((70, 88, 104)), 0.6))
    for i in range(3):
        S.add(CYL_LO, align((0.62 + 0.01 * i, 0.03, -0.28), (0.58 + 0.035 * i, 0.19, -0.29 + 0.02 * i), 0.0045), (SIYAH, SARI, KOYU)[i])


def karne(S, u, k):
    """halka acik rapor: satirlar ve isaretler."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.8, 0.06, 1.6)), AH)
    T = TRS((0, 0.003, 0), ry(0.03))
    S.add(BOX, T @ TRS((0, 0, 0), s=(0.30, 0.004, 0.40)), KAGIT)
    S.add(BOX, T @ TRS((0, 0.0025, -0.165), s=(0.20, 0.0008, 0.014)), Mat(srgb((44, 84, 124)), 0.8))
    for i in range(7):
        z = -0.12 + i * 0.042
        S.add(BOX, T @ TRS((-0.035, 0.0025, z), s=(0.16 - 0.03 * (i % 3), 0.0006, 0.005)), MURE)
        S.add(BOX, T @ TRS((0, 0.0024, z + 0.021), s=(0.25, 0.0004, 0.0010)), KIR)
        if k * 7 > i:
            m = Mat(srgb((46, 116, 74)), 0.8) if i != 4 else Mat(srgb((190, 120, 36)), 0.8)
            S.add(CYL_LO, T @ align((0.088, 0.004, z), (0.098, 0.004, z + 0.010), 0.0022), m)
            S.add(CYL_LO, T @ align((0.098, 0.004, z + 0.010), (0.117, 0.004, z - 0.012), 0.0022), m)
    i = min(6.99, k * 7)
    z = -0.12 + int(i) * 0.042
    S.add(CYL_LO, T @ align((0.118, 0.004, z), (0.165, 0.13, z + 0.06), 0.0045), SARI)


# ================================================================= SANTRAL AGI
AG_P = [(-3.0, -1.3), (-1.2, -1.7), (0.7, -1.4), (-2.3, 0.2), (-0.4, 0.0), (1.1, 0.4), (-2.6, 1.6), (-0.7, 1.7)]
AG_D = [(3.2, -1.5), (4.3, 0.1), (3.1, 1.4)]
AG_L = [(0, 1), (1, 2), (0, 3), (3, 4), (4, 5), (2, 5), (3, 6), (6, 7), (4, 7), (1, 4)]


def ag(S, u, yan=8.0, bag=0.0, sinir=0.0, gec=0.0):
    """masa haritasinda kucuk santraller; yan: isigi yanan sayisi, bag: baglanti 0..1, sinir: duvar, gec: sinir otesi baglanti."""
    S.add(BOX, TRS((0.6, -0.2, 0), s=(11.0, 0.4, 5.6)), Mat(srgb((74, 82, 74)), 0.98, 0.0, pat="cim", scale=0.5))
    S.add(BOX, TRS((0.6, -0.5, 0), s=(11.6, 0.4, 6.2)), AH)
    if sinir > 0.01:
        q = sm(sinir)
        for i in range(27):
            z = -2.7 + i * 0.205
            x = 2.15 + 0.22 * math.sin(z * 1.6)
            S.add(BOX, TRS((x, 0.13 * q, z), ry(-0.33 * math.cos(z * 1.6)), (0.07, 0.26 * q, 0.215)), Mat(srgb((150, 96, 60)), 0.8, emi=(0.22, 0.08, 0.02)))
    def san_(p, e, k):
        x, z = p
        S.add(CYL, TRS((x, 0.02, z), s=(0.30, 0.04, 0.30)), KIR)
        S.add(CYL, TRS((x - 0.06, 0.15, z), s=(0.085, 0.24, 0.085)), PAN2)
        S.add(SPH, TRS((x - 0.06, 0.27, z), s=(0.085, 0.06, 0.085)), PAN2)
        S.add(BOX, TRS((x + 0.12, 0.10, z), s=(0.20, 0.14, 0.15)), PAN)
        S.add(("ud_agh", lambda: m_torus(0.31, 0.018, 48, 8)), TRS((x, 0.045, z)), Mat(srgb((120, 112, 92)), 0.5, emi=(0.95 * e, 0.42 * e, 0.07 * e)))
    for k, p in enumerate(AG_P):
        san_(p, 0.9 * clamp(yan - k), k)
    for k, p in enumerate(AG_D):
        san_(p, 0.9 * clamp(gec * 3 - k), k)
    def yay(a, b, q, renk):
        if q <= 0.01:
            return
        a, b = np.array((a[0], 0.10, a[1])), np.array((b[0], 0.10, b[1]))
        h = 0.32 + 0.10 * np.linalg.norm(b - a)
        P = [a + (b - a) * t + np.array((0, h * 4 * t * (1 - t), 0)) for t in np.linspace(0, q, max(2, int(18 * q) + 2))]
        for c, d in zip(P[:-1], P[1:]):
            S.add(CYL_LO, align(c, d, 0.022), renk)
        f = (u * 0.45 + a[0]) % 1.0
        if f < q:
            p = a + (b - a) * f + np.array((0, h * 4 * f * (1 - f), 0))
            S.add(SPH, TRS(tuple(p), s=0.055), Mat((0.5, 0.42, 0.2), 0.5, emi=(1.1, 0.75, 0.25)))
    M = Mat(srgb((70, 150, 170)), 0.5, emi=(0.05, 0.28, 0.34))
    for k, (i, j) in enumerate(AG_L):
        yay(AG_P[i], AG_P[j], sm(bag * len(AG_L) * 0.6 - k * 0.6 + 0.0), M)
    for k, (i, j) in enumerate(((2, 0), (5, 1), (5, 2))):
        yay(AG_P[i], AG_D[j], sm(gec * 3 - k), M)


# ================================================================= KONFERANS
def konferans(S, u, n=12, belge=1.0, kisi=6):
    """halka masa, koltuklar, dosyalar ve ayakta temsilciler; bayrak ve isim yok."""
    S.add(BOX, TRS((0, -0.06, 0), s=(40, 0.12, 40)), Mat(srgb((86, 74, 66)), 0.95, 0.0, pat="kagit", scale=1.0))
    S.add(BOX, TRS((0, 3.2, -7.4), s=(34, 6.6, 0.2)), Mat(srgb((112, 104, 94)), 0.95, 0.0, pat="ahsap", scale=0.5))
    for x in np.linspace(-9, 9, 10):
        S.add(BOX, TRS((x, 3.2, -7.25), s=(0.12, 6.4, 0.12)), Mat(srgb((88, 70, 54)), 0.8, 0.0, pat="ahsap", scale=1.0))
    S.add(("ud_halka", lambda: m_lathe([(1.75, 0.70), (1.75, 0.77), (2.85, 0.77), (2.85, 0.70), (1.75, 0.70)], 96, False)), E, AH)
    S.add(("ud_etek", lambda: m_lathe([(2.70, 0.0), (2.70, 0.70)], 96)), E, Mat(srgb((74, 54, 42)), 0.8, 0.0, pat="ahsap", scale=1.0))
    S.add(("ud_etek2", lambda: m_lathe([(1.86, 0.0), (1.86, 0.70)], 96)), E, Mat(srgb((74, 54, 42)), 0.8, 0.0, pat="ahsap", scale=1.0))
    RK = ((52, 62, 84), (92, 60, 52), (60, 78, 66), (104, 96, 84), (58, 58, 64), (110, 78, 54))
    for i in range(n):
        a = 2 * PI * i / n + 0.13
        c, s = math.cos(a), math.sin(a)
        T = TRS((2.3 * c, 0.772, 2.3 * s), ry(PI / 2 - a))
        S.add(BOX, T @ TRS((0, 0.004, 0.10), s=(0.21, 0.004, 0.30)), KAGIT)
        S.add(BOX, T @ TRS((0, 0.0068, 0.0), s=(0.13, 0.001, 0.012)), Mat(srgb((44, 84, 124)), 0.8))
        for j in range(4):
            S.add(BOX, T @ TRS((0, 0.0068, 0.05 + j * 0.03), s=(0.15, 0.0008, 0.005)), MURE)
        S.add(CYL, T @ TRS((0.24, 0.012, -0.05), s=(0.05, 0.02, 0.05)), KOYU)          # mikrofon
        S.add(CYL_LO, T @ align((0.24, 0.02, -0.05), (0.20, 0.24, 0.12), 0.006), KOYU)
        S.add(SPH, T @ TRS((0.20, 0.25, 0.125), s=0.018), KOYU)
        S.add(CYL, T @ TRS((-0.24, 0.055, 0.02), s=(0.03, 0.11, 0.03)), Mat(srgb((150, 180, 190)), 0.15, 0.0, alpha=0.35))
        if i % 2 or kisi < n / 2 and i >= 2 * kisi:                              # bos koltuk
            K = TRS((3.35 * c, 0, 3.35 * s), ry(PI / 2 - a))
            S.add(("ud_kotur", lambda: santral.m_chamfer_box(0.52, 0.10, 0.50, 0.03)), K @ TRS((0, 0.46, 0)), KUMAS)
            S.add(("ud_ksirt", lambda: santral.m_chamfer_box(0.50, 0.62, 0.08, 0.03)), K @ TRS((0, 0.82, 0.26)), KUMAS)
            S.add(CYL, K @ TRS((0, 0.23, 0), s=(0.035, 0.42, 0.035)), KOYU)
            S.add(CYL, K @ TRS((0, 0.03, 0), s=(0.24, 0.04, 0.24)), KOYU)
        else:
            K = TRS((3.12 * c, 0, 3.12 * s), ry(-PI / 2 - a))
            im = sm(belge) * (0.5 + 0.5 * math.sin(u * 1.1 + i))
            DZ.insan(S, K, ust=srgb(RK[(i // 2) % 6]), alt=srgb((44, 46, 54)), sac=srgb(((46, 34, 26), (110, 96, 84), (28, 24, 22))[i % 3]), uzun_kol=True,
                     eller=((-0.16, 1.00, 0.36), (0.12 + 0.03 * im, 1.00 + 0.05 * im, 0.42)))
    S.light((0, 5.0, 1.5), 13, (1.0, 0.94, 0.84), 1.0)
    S.light((-5, 4.0, 5), 13, (0.95, 0.97, 1.0), 0.6)


def toplanti(S, u, el=0.0):
    """uzun masa, bes kisi; ortadaki elini kaldirir."""
    S.add(BOX, TRS((0, -0.06, 0), s=(30, 0.12, 30)), Mat(srgb((92, 96, 98)), 0.95, 0.0, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 2.6, -3.6), s=(20, 5.4, 0.2)), Mat(srgb((108, 118, 122)), 0.95, 0.0, pat="beton", scale=0.3))
    S.add(BOX, TRS((0, 2.05, -3.45), s=(2.9, 1.5, 0.05)), Mat(srgb((150, 156, 152)), 0.8))
    S.add(BOX, TRS((0, 2.05, -3.47), s=(3.0, 1.6, 0.04)), KOYU)
    for i in range(4):
        S.add(BOX, TRS((-0.35 - 0.1 * (i % 2), 2.50 - i * 0.24, -3.42), s=(1.6 - 0.2 * (i % 2), 0.035, 0.01)), Mat(srgb((60, 92, 126)), 0.8))
        S.add(BOX, TRS((-1.27, 2.50 - i * 0.24, -3.42), s=(0.09, 0.09, 0.01)), KIRMIZI if i == 1 else Mat(srgb((60, 92, 126)), 0.8))
    S.add(("ud_masa", lambda: santral.m_chamfer_box(4.6, 0.07, 1.25, 0.03)), TRS((0, 0.76, 0)), AH)
    for x in (-1.9, 1.9):
        S.add(BOX, TRS((x, 0.37, 0), s=(0.12, 0.72, 0.9)), KOYU)
    RK = ((62, 86, 112), (146, 112, 54), (92, 104, 96), (104, 70, 62), (70, 74, 88))
    for i, x in enumerate((-1.75, -0.9, 0.0, 0.9, 1.75)):
        q = sm(el) if i == 2 else 0.0
        y = -0.12 * 0
        don = (0.0 - x) * 0.32 * sm(el) if i != 2 else 0.0
        e1 = np.array((0.14, 1.00, 0.36)) * (1 - q) + np.array((0.27, 1.93, 0.10)) * q
        T = TRS((x, 0, -0.92), ry(don))
        DZ.insan(S, T, ust=srgb(RK[i]), alt=srgb((48, 52, 62)), sac=srgb(((46, 34, 26), (110, 96, 84), (28, 24, 22), (84, 54, 34), (40, 34, 32))[i]), uzun_kol=True, eller=((-0.16, 1.0, 0.36), tuple(e1)))
        S.add(BOX, TRS((x, 0.798, -0.18), ry(0.08 * (i - 2)), (0.21, 0.004, 0.29)), KAGIT)
        for j in range(5):
            S.add(BOX, TRS((x, 0.801, -0.28 + j * 0.04), ry(0.08 * (i - 2)), (0.15, 0.0008, 0.006)), MURE)
    for x in (-1.3, 0.45, 1.35):
        S.add(CYL, TRS((x, 0.845, 0.25), s=(0.04, 0.09, 0.04)), Mat(srgb((150, 154, 150)), 0.6))
    S.light((0, 4.4, 2.6), 11, (1.0, 0.95, 0.86), 1.0)
    S.light((-4, 3.6, 3), 11, (0.95, 0.97, 1.0), 0.6)


# ================================================================= TELEFON
def telefon(S, u, cal=0.0, isik=True):
    """masada tuslu telefon ve cagri lambasi."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.8, 0.06, 1.6)), Mat(srgb((86, 92, 98)), 0.85))
    GO = Mat(srgb((62, 68, 76)), 0.65)
    ti = 0.004 * cal * math.sin(u * 55) * (1.0 if math.sin(u * 5.2) > -0.2 else 0.0)
    T = TRS((0, 0, 0), ry(-0.15 + ti))
    S.add(("ud_tel", lambda: santral.m_chamfer_box(0.30, 0.05, 0.25, 0.015)), T @ TRS((0, 0.032, 0), rx(0.16)), GO)
    K = T @ TRS((-0.092, 0.075 + 0.004 * cal * abs(math.sin(u * 28)), 0), rx(0.16))
    S.add(("ud_ahi", lambda: santral.m_chamfer_box(0.045, 0.026, 0.20, 0.010)), K @ TRS((0, 0.012, 0)), SIYAH)
    for z in (-0.092, 0.092):
        S.add(("ud_kulak", lambda: santral.m_chamfer_box(0.058, 0.034, 0.058, 0.012)), K @ TRS((0, -0.004, z)), SIYAH)
    for r in range(4):
        for c in range(3):
            S.add(("ud_tus", lambda: santral.m_chamfer_box(0.026, 0.010, 0.020, 0.003)), T @ TRS((0.012 + c * 0.036, 0.062 - 0.0048 * r * 0 , -0.030 + r * 0.031), rx(0.16)) @ TRS((0, 0.004 - 0.0, 0)), Mat(srgb((176, 178, 172)), 0.7))
    S.add(BOX, T @ TRS((0.048, 0.0735, -0.085), rx(0.16), (0.125, 0.006, 0.036)), Mat(srgb((70, 98, 92)), 0.4, emi=(0.03, 0.10, 0.08)))
    y = cal * (0.5 + 0.5 * math.sin(u * 5.2))
    S.add(SPH, T @ TRS((0.128, 0.070, -0.085), s=0.011), Mat((0.35, 0.05, 0.03), 0.4, emi=(1.6 * y, 0.22 * y, 0.08 * y)))
    P = [(-0.15 - 0.02 * i + 0.012 * math.cos(i * 1.7), 0.015, 0.05 - 0.012 * i + 0.014 * math.sin(i * 1.7)) for i in range(18)]
    _boru(S, "ud_kordon", P, 0.005, SIYAH, T)
    S.add(BOX, TRS((0.36, 0.003, 0.03), ry(-0.25), (0.15, 0.006, 0.21)), KAGIT)
    for j in range(6):
        S.add(BOX, TRS((0.36, 0.0066, 0.03), ry(-0.25)) @ TRS((0, 0, -0.07 + j * 0.026), s=(0.11, 0.0006, 0.003)), MURE)
    S.add(CYL_LO, align((0.44, 0.010, 0.10), (0.33, 0.016, 0.13), 0.004), SARI)


# ================================================================= IKI KURUM
def iki_kurum(S, u, ayri=0.0):
    """solda denetleyen, sagda isleten; aradaki kopru kalkar."""
    S.add(BOX, TRS((0, -0.6, 0), s=(60, 0.2, 40)), Mat(srgb((78, 88, 92)), 0.95, 0.0, pat="beton", scale=0.3))
    for s in (-1, 1):
        S.add(("ud_ada", lambda: santral.m_chamfer_box(6.6, 1.0, 5.2, 0.12)), TRS((s * 5.0, 0, 0)), BET)
        S.add(BOX, TRS((s * 5.0, 0.52, 0), s=(6.2, 0.05, 4.8)), FK.CIM)
    L = TRS((-5.2, 0.5, -0.4))                                               # denetleyen: sutunlu bina
    S.add(BOX, L @ TRS((0, 1.45, 0), s=(3.8, 2.3, 2.2)), PAN2)
    S.add(BOX, L @ TRS((0, 0.15, 0.25), s=(4.4, 0.3, 3.2)), BET)
    for i in range(6):
        S.add(CYL, L @ TRS((-1.65 + i * 0.66, 1.42, 1.45), s=(0.13, 2.25, 0.13)), BET)
    S.add(BOX, L @ TRS((0, 2.72, 0.25), s=(4.3, 0.28, 3.1)), BET)
    S.add(("ud_alin", lambda: UC.m_yuzey if False else m_lathe([(0.0, 0.0), (0.0, 0.0)], 3)), E, BET) if False else None
    for i in range(9):
        w = 4.0 * (1 - i / 9)
        S.add(BOX, L @ TRS((0, 2.90 + i * 0.09, 0.25), s=(w, 0.10, 2.9)), BET)
    R = TRS((5.0, 0.5, -0.4))                                                # isleten: kucuk santral
    S.add(CYL, R @ TRS((-0.9, 1.3, 0), s=(1.0, 2.6, 1.0)), PAN2)
    S.add(SPH, R @ TRS((-0.9, 2.6, 0), s=(1.0, 0.75, 1.0)), PAN2)
    S.add(BOX, R @ TRS((1.25, 0.85, 0), s=(2.4, 1.7, 1.7)), PAN)
    S.add(BOX, R @ TRS((1.25, 1.74, 0), s=(2.5, 0.1, 1.8)), KIR)
    S.add(CYL, R @ TRS((2.3, 1.9, -1.1), s=(0.10, 3.8, 0.10)), PAN2)
    q = sm(ayri)                                                            # iki kanatli kopru
    for s in (-1, 1):
        H = TRS((s * 1.72, 0.48, 1.3), rz(-s * 1.15 * q))
        S.add(BOX, H @ TRS((-s * 0.86, 0.02, 0), s=(1.70, 0.10, 1.0)), SARI if False else Mat(srgb((132, 118, 88)), 0.8, 0.0, pat="ahsap", scale=1.0))
        for z in (-0.48, 0.48):
            S.add(BOX, H @ TRS((-s * 0.86, 0.26, z), s=(1.66, 0.05, 0.05)), KIR)
            for i in range(4):
                S.add(BOX, H @ TRS((-s * (0.15 + i * 0.47), 0.14, z), s=(0.04, 0.24, 0.04)), KIR)


# ================================================================= SUYA GIREN ARABA
def suda(S, u, k):
    """kesit: araba iskelenin ucundan suya iner; kemer ve yastik yerinde."""
    S.add(BOX, TRS((-6.2, 0.0, 0), s=(6.4, 0.7, 4.4)), BET)
    for x in (-8.4, -6.2, -3.6):
        for z in (-1.6, 1.6):
            S.add(CYL, TRS((x, -2.6, z), s=(0.20, 4.6, 0.20)), BET)
    S.add(BOX, TRS((0, -5.1, 0), s=(24, 0.4, 7)), FK.TOPRAK)
    a = 1.0 * sm(k * 1.6)
    q = sm(k)
    T = TRS((-1.6 + 2.9 * q, 0.55 - 4.35 * q, 0.2), rz(-0.62 * a + 0.35 * sm(k * 2 - 1)))
    iskelet(S, T, u, kemer=1.0, yastik=1.0)
    S.add(BOX, TRS((4.4, -2.75, 0), s=(14.8, 4.5, 6.0)), Mat(srgb((38, 104, 128)), 0.8, 0.0, alpha=0.30))
    S.add(BOX, TRS((4.4, -0.50, 0), s=(14.8, 0.03, 6.0)), Mat(srgb((70, 130, 150)), 0.35, 0.0, pat="su", scale=0.6, alpha=0.55))
    if q > 0.25:                                                            # hava kabarciklari kesitin onunde
        rng = np.random.default_rng(3)
        for i in range(46):
            f = (u * rng.uniform(0.35, 0.6) + rng.uniform()) % 1.0
            y0 = 0.55 - 4.35 * q + 1.2
            y = y0 + (-0.62 - y0) * f
            if y < -0.62:
                S.add(SPH_LO, TRS((-1.6 + 2.9 * q + rng.uniform(-1.2, 1.2) + 0.08 * math.sin(u * 3 + i), y, 3.05), s=rng.uniform(0.02, 0.055)), Mat(srgb((160, 200, 210)), 0.3, 0.0, alpha=0.6))


# ================================================================= DEPO
def depo(S, u, kapi=1.0):
    """tasinabilir donanimin korundugu depo: iki sira pompa, jenerator romorku ve hortum makaralari."""
    S.add(BOX, TRS((0, -0.1, 0), s=(60, 0.2, 60)), Mat(srgb((112, 114, 114)), 0.9, 0.0, pat="beton", scale=0.3))
    S.add(BOX, TRS((0, 4.0, -12), s=(40, 8.2, 0.3)), PAN2)
    for x in range(-18, 19, 4):
        S.add(BOX, TRS((x, 4.0, -11.7), s=(0.3, 8.2, 0.3)), KIR)
        S.add(BOX, TRS((x, 7.9, 0), s=(0.3, 0.4, 24)), KIR)
    for i, x in enumerate((-9.0, -3.0, 3.0, 9.0)):
        FK.dizel_romork(S, TRS((x, 0, -5.4), ry(0.12)))
    for i, x in enumerate((-7.2, -1.2, 4.8)):
        GV.seyyar_pompa(S, TRS((x, 0, 0.6), ry(0.25)), u)
    for x in (-11.4, 11.0):
        for z in (-2.0, 0.6):
            S.add(("ud_mak", lambda: m_torus(0.62, 0.20, 40, 12)), TRS((x, 0.86, z), rx(PI / 2)), Mat(srgb((150, 62, 44)), 0.9))
            S.add(BOX, TRS((x, 0.2, z), s=(1.2, 0.3, 0.8)), KIR)
    for x in (-9, 0, 9):
        S.add(BOX, TRS((x, 7.4, -1), s=(3.6, 0.1, 0.4)), Mat(srgb((180, 184, 186)), 0.8, emi=(0.7, 0.72, 0.7)))
    S.light((-6, 6.5, 5), 20, (0.95, 0.97, 1.0), 0.9)
    S.light((7, 6.0, 5), 20, (1.0, 0.95, 0.86), 0.7)


# ================================================================= OLCEK
def olcek(S, u, k):
    """yedi basamak, asagidan yukari isiklanir; en altta duz bir sahanlik."""
    S.add(BOX, TRS((0, -0.1, 0), s=(60, 0.2, 60)), Mat(srgb((88, 94, 98)), 0.92, 0.0, pat="beton", scale=0.4))
    R = ((74, 120, 104), (98, 130, 92), (136, 136, 78), (168, 132, 62), (178, 108, 52), (172, 80, 46), (150, 52, 42))
    for i in range(7):
        q = sm(k * 7 - i)
        h = 0.34 * (i + 1) * (0.12 + 0.88 * q)
        c = srgb(R[i])
        S.add(BOX, TRS((-3.3 + i * 1.1, h / 2, 0), s=(1.04, h, 1.7)), Mat(c, 0.75, 0.0, pat="beton", scale=0.8, emi=tuple(0.16 * q * x for x in c)))


def sinama(S, u, k):
    """deprem masasi uzerinde kucuk santral ve yanindaki su kanali: tasarimdan buyugu denenir."""
    S.add(BOX, TRS((0, -0.1, 0), s=(40, 0.2, 40)), Mat(srgb((104, 108, 110)), 0.9, 0.0, pat="beton", scale=0.4))
    d = 0.05 * sm(k) * math.sin(u * 17) + 0.02 * sm(k) * math.sin(u * 29)
    for x in (-3.6, -1.0):
        for z in (-1.2, 1.2):
            S.add(CYL, align((x, 0.0, z), (x + d + 0.12, 0.62, z), 0.10), CELIK)
    T = TRS((-2.3 + d, 0.74, 0))
    S.add(("ud_tabla", lambda: santral.m_chamfer_box(3.6, 0.22, 3.2, 0.05)), T, KIR)
    S.add(CYL, T @ TRS((-0.6, 0.95, 0), s=(0.62, 1.7, 0.62)), PAN2)
    S.add(SPH, T @ TRS((-0.6, 1.8, 0), s=(0.62, 0.45, 0.62)), PAN2)
    S.add(BOX, T @ TRS((0.8, 0.62, 0), s=(1.3, 1.05, 1.2)), PAN)
    S.add(BOX, T @ TRS((0.8, 1.18, 0), s=(1.36, 0.08, 1.26)), KIR)
    h = 0.55 + 0.95 * sm(k)                                                  # su kanali ve duvar
    S.add(BOX, TRS((3.4, 0.10, 0), s=(4.4, 0.2, 3.0)), KIR)
    S.add(BOX, TRS((1.75, 0.70, 0), s=(0.16, 1.0, 2.8)), BET)
    S.add(BOX, TRS((3.7, 0.2 + h / 2, 0), s=(3.6, h, 2.7)), Mat(srgb((38, 104, 128)), 0.7, 0.0, alpha=0.42))
    S.add(BOX, TRS((3.7, 0.2 + h, 0), s=(3.6, 0.03, 2.7)), Mat(srgb((70, 130, 150)), 0.35, 0.0, pat="su", scale=0.8))
    for z in (-1.42, 1.42):
        S.add(BOX, TRS((3.6, 0.95, z), s=(4.0, 1.6, 0.04)), Mat(srgb((176, 196, 206)), 0.12, 0.0, alpha=0.10))
    for i in range(9):
        S.add(BOX, TRS((5.62, 0.25 + i * 0.16, 1.44), s=(0.16 if i % 2 else 0.26, 0.016, 0.02)), KOYU)
    S.light((-4, 5.0, 5), 14, (0.95, 0.97, 1.0), 0.9)
    S.light((5, 4.0, 5), 12, (1.0, 0.95, 0.86), 0.6)
