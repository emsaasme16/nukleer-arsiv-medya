"""Genel gecis nukleer denizalti (2026-12-20). Belirli bir sinif / ulke / numara / bayrak YOK; olculer temsili.
Eksen: burun +x, boy ~41, govde yaricapi 2. denizalti(S,T,t,kesik) ; pervane(S,T,aci) ; reaktor(S,T,t,isi) ; dizel(S,T,t)
"""
import math
import numpy as np
from gercekci import Mat, TRS, srgb, rx, ry, rz, m_lathe, m_torus, m_tube, BOX, CYL, SPH
import ucak as _uc
import yakit

R = 2.0
GOVDE = Mat(srgb((50, 56, 64)), 0.62, 0.15, pat="boya", scale=0.35)
KOYU = Mat(srgb((34, 38, 44)), 0.7, 0.1)
IC = Mat(srgb((150, 156, 160)), 0.8, 0.0)
CELIK = Mat(srgb((158, 164, 170)), 0.45, 0.75, pat="fircali")
BRONZ = Mat(srgb((152, 112, 62)), 0.42, 0.8)
BORU = Mat(srgb((172, 178, 184)), 0.45, 0.5)
YESIL = Mat(srgb((84, 116, 108)), 0.6, 0.1)
XA, XB = -9.5, 8.0          # kesilebilir orta govde


def _kure(n, a0, a1):
    return np.linspace(a0, a1, n)


def _yelken():
    Y = (-1.0, 0.0, 0.0)
    return _uc._loft([((6.4, 1.7, 0), 6.2, Y, (0, 0, 1), 0.20, 0.0), ((6.1, 4.3, 0), 5.7, Y, (0, 0, 1), 0.19, 0.0)], 0.0, 1.0, 24)


def _dumen(y1, sg):
    Y = (-1.0, 0.0, 0.0)
    return _uc._loft([((-15.0, sg * 0.6, 0), 3.0, Y, (0, 0, 1), 0.13, 0.0), ((-16.0, sg * y1, 0), 1.9, Y, (0, 0, 1), 0.11, 0.0)], 0.0, 1.0, 18)


def _pala():
    """burulmus, geriye supurulmus pala; kok eksende, uc +y."""
    ist = []
    for k in range(7):
        q = k / 6
        r = 0.30 + 1.45 * q
        kord = 0.62 + 0.42 * math.sin(q * math.pi) - 0.30 * q
        b = 0.95 - 0.62 * q
        ist.append(((0.25, r, 0.35 * kord + 0.30 * q * q), kord, (-math.sin(b) * 0.9, 0.0, -math.cos(b)), (math.cos(b), 0.0, -math.sin(b)), 0.10, 0.0))
    return _uc._loft(ist, 0.0, 1.0, 14)


def pervane(S, T, aci=0.0):
    Q = T @ TRS((-19.9, 0, 0), rx(aci))
    S.add(("dz_gobek", lambda: m_lathe([(0.0, -1.0), (0.16, -0.7), (0.30, -0.2), (0.36, 0.5), (0.0, 0.5)], 40)), Q @ TRS((0, 0, 0), rz(-math.pi / 2)), BRONZ)
    for k in range(7):
        S.add(("dz_pala", _pala), Q @ TRS((0, 0, 0), rx(k * 2 * math.pi / 7)), BRONZ)


def _halka_yarim(r0, r1):
    return yakit.m_arc_tube(r1, r0, math.pi * 0.0, math.pi * 1.0, 72)


def denizalti(S, T, t=0.0, kesik=False, hiz=2.2):
    S.add(("dz_burun", lambda: m_lathe([(R * math.cos(a), 7.0 * math.sin(a)) for a in _kure(28, 0, math.pi / 2)], 72)), T @ TRS((12.0, 0, 0), rz(-math.pi / 2)), GOVDE)
    S.add(CYL, T @ TRS(((XB + 12.0) / 2, 0, 0), rz(math.pi / 2), (R, 12.0 - XB, R)), GOVDE)
    S.add(("dz_kic", lambda: m_lathe([(0.30, -9.8), (0.55, -8.6), (1.05, -6.4), (1.55, -4.0), (1.88, -1.8), (R, 0.0)], 72)), T @ TRS((XA, 0, 0), rz(-math.pi / 2)), GOVDE)
    M = T @ TRS(((XA + XB) / 2, 0, 0), rz(math.pi / 2), (1, XB - XA, 1))
    if not kesik:
        S.add(CYL, T @ TRS(((XA + XB) / 2, 0, 0), rz(math.pi / 2), (R, XB - XA, R)), GOVDE)
    else:
        for ad, r0, r1, m in (("dis", 1.90, 2.0, GOVDE), ("ic", 1.80, 1.90, IC)):
            S.add(("dz_yarim_" + ad, lambda r0=r0, r1=r1: _halka_yarim(r0, r1)), T @ TRS(((XA + XB) / 2, 0, 0), rx(math.pi) @ rz(math.pi / 2), (1, XB - XA, 1)), m)
        for x in (XA, XB):
            S.add(CYL, T @ TRS((x, 0, 0), rz(math.pi / 2), (1.9, 0.08, 1.9)), IC)
    S.add(("dz_yelken", _yelken), T, GOVDE)
    for sg in (-1, 1):
        S.add(("dz_dumen%d" % sg, lambda sg=sg: _dumen(2.7, sg)), T, KOYU)
        S.add(("dz_dumen1", lambda: _dumen(2.7, 1)), T @ TRS((0, 0, 0), rx(sg * math.pi / 2)), KOYU)
    for z in (-0.16, 0.2):
        S.add(CYL, T @ TRS((3.6 + z * 2, 4.9, 0), s=(0.07, 1.5, 0.07)), KOYU)
    pervane(S, T, t * hiz)


# ------------------------------------------------------------------ ic duzen
X_R, X_BU, X_TU = 4.6, 1.4, -4.2


def reaktor(S, T, t=0.0, isi=1.0, kesik=True, kes_aci=0.0):
    """kompakt basincli su reaktoru: yarim kesik celik kap, su, kisa demetli kalp. Merkez kap ortasi, yukseklik ~2,9."""
    A = T @ TRS((0, 0, 0), ry(kes_aci))
    if kesik:
        S.add(("dz_kap", lambda: yakit.m_arc_tube(0.86, 0.74, 0, math.pi, 72)), A @ TRS((0, 0, 0), ry(math.pi), (1, 2.1, 1)), CELIK)
        S.add(("dz_su", lambda: yakit.m_arc_tube(0.74, 0.02, 0, math.pi, 72)), A @ TRS((0, 0, 0), ry(math.pi), (1, 2.0, 1)), Mat(srgb((30, 92, 140)), 0.35, alpha=0.55, cast=False))
    else:
        S.add(CYL, A @ TRS((0, 0, 0), s=(0.86, 2.1, 0.86)), CELIK)
    S.add(("dz_kubbe", lambda: m_lathe([(0.86 * math.cos(a), 0.5 * math.sin(a)) for a in _kure(16, 0, math.pi / 2)], 64)), A @ TRS((0, 1.05, 0)), CELIK)
    S.add(("dz_kubbe", lambda: m_lathe([(0.86 * math.cos(a), 0.5 * math.sin(a)) for a in _kure(16, 0, math.pi / 2)], 64)), A @ TRS((0, -1.05, 0), rx(math.pi)), CELIK)
    S.add(CYL, A @ TRS((0, 1.07, 0), s=(0.97, 0.14, 0.97)), CELIK)
    for k in range(5):
        S.add(CYL, A @ TRS(((k - 2) * 0.22, 1.66, 0), s=(0.035, 0.5, 0.035)), KOYU)
    for i in range(7):
        for j in range(7):
            x, z = (i - 3) * 0.165, (j - 3) * 0.165
            if x * x + z * z > 0.60 ** 2:
                continue
            S.add(BOX, A @ TRS((x, -0.18, z), s=(0.135, 1.15, 0.135)), Mat(srgb((150, 92, 60)), 0.6, 0.2, pat="fircali", emi=(0.46 * isi, 0.11 * isi, 0.014 * isi)))
            S.add(BOX, A @ TRS((x, 0.43, z), s=(0.145, 0.08, 0.145)), CELIK)
    c = (A @ np.array([0, -0.1, 0.9, 1.0]))[:3]
    S.light(tuple(c), 2.6, (1.0, 0.45, 0.15), 1.1 * isi)
    c = (A @ np.array([0, -0.15, 0.3, 1.0]))[:3]
    S.particle(tuple(c), 1.9, (1.0, 0.40, 0.10, 0.13 * isi), kind=0, add=True)


SIC = Mat(srgb((214, 96, 60)), 0.5, 0.25)
SOG = Mat(srgb((72, 128, 196)), 0.5, 0.25)


def makine(S, T, t=0.0, isi=1.0, buhar=1.0):
    """govde ici: reaktor, buhar ureteci, turbin, disli kutusu, saft. On (+z) acik."""
    S.add(BOX, T @ TRS(((XA + XB) / 2, -1.45, 0), s=(XB - XA, 0.10, 2.2)), Mat(srgb((86, 92, 98)), 0.85, pat="kafes", scale=2.0))
    Tr = T @ TRS((X_R, -0.02, -0.15), s=(0.86,) * 3)
    reaktor(S, Tr, t, isi)
    S.add(CYL, T @ TRS((X_R + 1.8, 0, 0), rz(math.pi / 2), (1.84, 0.08, 1.84)), IC)
    S.add(("dz_bu", lambda: m_lathe([(0.0, -1.2), (0.42, -1.1), (0.46, -0.9), (0.46, 0.2), (0.64, 0.45), (0.64, 1.0), (0.45, 1.25), (0.0, 1.32)], 48)), T @ TRS((X_BU, -0.1, -0.15)), BORU)
    for ad, y, m in (("a", 0.46, SIC), ("b", -0.72, SOG)):
        S.add(("dz_hat_" + ad, lambda y=y: m_tube(np.array([(X_R - 0.7, y, 0.1), (X_R - 1.4, y, 0.42), (X_BU + 0.9, y - 0.05, 0.42), (X_BU + 0.35, y - 0.05, 0.1)]), 0.13, 14)), T, m)
    S.add(("dz_hat_c", lambda: m_tube(np.array([(X_BU, 1.2, -0.15), (X_BU - 0.2, 1.48, -0.1), (X_BU - 1.4, 1.5, 0.0), (X_TU + 2.0, 1.48, 0.0), (X_TU + 1.4, 1.2, 0.0), (X_TU + 1.3, 0.6, 0.0)]), 0.12, 14)), T, BORU)
    # turbin: ust kapagi acik, donen kanat diskleri
    S.add(CYL, T @ TRS((X_TU, 0, 0), rz(math.pi / 2), (0.16, 5.0, 0.16)), CELIK)
    a = t * 5.0
    for k in range(7):
        r = 0.50 + 0.075 * k
        D = T @ TRS((X_TU + 1.2 - k * 0.42, 0, 0), rx(a))
        S.add(CYL, D @ TRS((0, 0, 0), rz(math.pi / 2), (r * 0.55, 0.14, r * 0.55)), CELIK)
        for j in range(18):
            S.add(BOX, D @ TRS((0, 0, 0), rx(j * math.pi / 9)) @ TRS((0, r * 0.76, 0), ry(0.6), (0.05, r * 0.5, 0.10)), CELIK)
    S.add(("dz_turb", lambda: _halka_yarim(1.06, 1.16)), T @ TRS((X_TU, 0, 0), rx(math.pi) @ rz(math.pi / 2), (1, 3.4, 1)), YESIL)
    S.add(BOX, T @ TRS((X_TU - 2.6, -0.1, 0), s=(1.3, 1.9, 1.8)), YESIL)
    S.add(CYL, T @ TRS((X_TU - 4.2, 0, 0), rz(math.pi / 2), (0.20, 3.2, 0.20)), CELIK)
    for k in range(4):
        S.add(BOX, T @ TRS((X_TU - 3.7, 0, 0), rx(a * 0.4 + k * math.pi / 2)) @ TRS((0, 0.24, 0), s=(0.3, 0.10, 0.10)), BRONZ)
    if buhar > 0:
        yol = np.array([(X_BU, 1.2, 0.1), (X_BU - 0.2, 1.5, 0.15), (X_TU + 2.0, 1.5, 0.15), (X_TU + 1.3, 0.8, 0.2), (X_TU - 1.4, 0.2, 0.5)])
        seg = np.linalg.norm(np.diff(yol, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        for k in range(46):
            f = ((t * 0.40 + k / 46) % 1.0) * cum[-1]
            i = min(int(np.searchsorted(cum, f, side="right")) - 1, len(seg) - 1)
            p = yol[i] + (yol[i + 1] - yol[i]) * (f - cum[i]) / seg[i]
            p = p + 0.07 * np.array([math.sin(k * 7.1), math.sin(k * 3.3), math.cos(k * 5.7)])
            q = (T @ np.array([*p, 1.0]))[:3]
            S.particle(tuple(q), 0.30 + 0.16 * (f / cum[-1]), (0.94, 0.96, 1.0, 0.30 * buhar), kind=1, seed=k, rot=k + t)


def dizel(S, T, t=0.0):
    """kesik dizel motor: alti silindir, inip cikan pistonlar, ustten hava emer."""
    G = Mat(srgb((82, 104, 96)), 0.6, 0.15, pat="boya", scale=0.6)
    S.add(BOX, T @ TRS((0, -1.0, 0), s=(5.2, 1.1, 1.8)), G)
    S.add(BOX, T @ TRS((0, 0.55, -0.55), s=(5.2, 2.1, 0.7)), G)
    S.add(CYL, T @ TRS((0, -0.65, 0.45), rz(math.pi / 2), (0.12, 5.6, 0.12)), CELIK)
    for k in range(6):
        x = -2.1 + k * 0.84
        a = t * 9.0 + (0, 4, 2, 5, 1, 3)[k] * math.pi / 3
        y = 0.55 + 0.42 * math.cos(a)
        S.add(("dz_sil", lambda: yakit.m_arc_tube(0.38, 0.33, 0, math.pi, 40)), T @ TRS((x, 0.75, 0.0), ry(math.pi), (1, 1.7, 1)), CELIK)
        S.add(CYL, T @ TRS((x, y, 0.0), s=(0.32, 0.42, 0.32)), Mat(srgb((190, 194, 198)), 0.4, 0.7))
        S.add(BOX, T @ TRS((x, (y - 0.65) / 2, 0.10), s=(0.10, max(0.1, y + 0.65), 0.10)), KOYU)
        S.add(("dz_emme", lambda: m_tube(np.array([(0, 0, 0), (0, 0.4, 0), (0, 0.65, -0.3), (0, 0.75, -0.9)]), 0.13, 12)), T @ TRS((x, 1.65, 0)), BORU)
        yan = max(0.0, math.cos(a)) ** 6
        q = (T @ np.array([x, y + 0.5, 0.2, 1.0]))[:3]
        S.particle(tuple(q), 0.8, (1.0, 0.55, 0.18, 0.5 * yan), kind=0, add=True)
    S.add(CYL, T @ TRS((0, 2.4, -0.95), rz(math.pi / 2), (0.26, 5.4, 0.26)), BORU)
    S.add(CYL, T @ TRS((-2.2, 3.6, -0.95), s=(0.26, 2.4, 0.26)), BORU)
    for k in range(60):
        f = (t * 0.55 + k / 60) % 1.0
        if f < 0.45:
            p = (-2.2 + 0.9 * math.sin(k * 5.1) * (1 - f / 0.45), 7.2 - 2.5 * f / 0.45, -0.8 + 0.8 * math.cos(k * 3.7) * (1 - f / 0.45))
        else:
            g = (f - 0.45) / 0.55
            x = -2.1 + (k % 6) * 0.84
            p = (x, 3.2 - 1.6 * g, 0.75 - 0.6 * g)
        q = (T @ np.array([*p, 1.0]))[:3]
        S.particle(tuple(q), 0.42, (0.55, 0.80, 1.0, 0.34 * math.sin(f * math.pi)), kind=0, add=True)
