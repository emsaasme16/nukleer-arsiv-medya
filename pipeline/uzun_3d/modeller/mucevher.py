"""Fasetli mucevher tasi, yuzuk, takoz vb. (2026-12-23, mavi topaz Short'u). Tas saydam degil: her faset, bakisa gore degisen
sahte ic yansima parlakligi alir (emisyon); boylece saydam yuzey siralama sorunu olmadan kesme tas gibi parlar. Bicimler temsili."""
import math
import numpy as np
from gercekci import *

_F = None


def _fasetler():
    """oval kesim: tabla (sekizgen), tac, kusak, kulah. Her faset 4 alt ucgene bolunur. -> [(ucgen 3x3, normal)]"""
    global _F
    if _F is not None:
        return _F
    n = 16
    ox, oz = 1.25, 1.0
    cev = lambda r, y, k0=0.0, m=n: [np.array([r * ox * math.cos(2 * math.pi * (k + k0) / m), y, r * oz * math.sin(2 * math.pi * (k + k0) / m)]) for k in range(m)]
    T, O, Gu, Ga = cev(0.56, 0.36, 0.5, 8), cev(0.80, 0.22, 0.0, 8), cev(1.0, 0.045), cev(1.0, -0.045)
    P, C = cev(0.52, -0.46, 0.5, 8), np.array([0.0, -0.86, 0.0])
    tr = []
    ust = np.array([0.0, 0.36, 0.0])
    for k in range(8):
        a, b = T[k - 1], T[k]
        tr += [(ust, a, b), (a, O[k], b)]                                        # tabla, yildiz
        g0, g1, g2, g3 = Gu[(2 * k - 1) % n], Gu[2 * k], Gu[(2 * k + 1) % n], O[(k + 1) % 8]
        tr += [(O[k], g0, g1), (O[k], g1, g2), (O[k], g2, b), (b, g2, g3)]
    for k in range(n):
        tr += [(Gu[k], Ga[k], Gu[(k + 1) % n]), (Gu[(k + 1) % n], Ga[k], Ga[(k + 1) % n])]
    for k in range(8):
        a, b, c = Ga[2 * k], Ga[(2 * k + 1) % n], Ga[(2 * k + 2) % n]
        p, q = P[k], P[(k + 1) % 8]
        tr += [(a, p, b), (b, p, c), (c, p, q), (p, C, q)]
    out, rng = [], np.random.default_rng(4)
    for (a, b, c) in tr:
        w = rng.dirichlet((3, 3, 3))
        m = a * w[0] + b * w[1] + c * w[2]
        for u in ((a, b, m), (b, c, m), (c, a, m)):
            u = np.array(u)
            nn = np.cross(u[1] - u[0], u[2] - u[0])
            if np.dot(nn, u.mean(0)) < 0:
                u, nn = u[[0, 2, 1]], -nn
            out.append((u, nn / (np.linalg.norm(nn) + 1e-12)))
    _F = out
    return out


def _mesh(k, u, nn):
    return ("mc_f%d" % k, lambda: np.array([(*p, *nn) for p in u], np.float32))


TURUNCU, MAVI, SOLUK = np.array((1.0, 0.36, 0.05)), np.array((0.03, 0.30, 0.95)), np.array((0.62, 0.72, 0.80))


def renk(k):
    """0 turuncu -> 0,45 soluk -> 1 derin mavi."""
    k = max(0.0, min(1.0, k))
    return TURUNCU + (SOLUK - TURUNCU) * (k / 0.45) if k < 0.45 else SOLUK + (MAVI - SOLUK) * ((k - 0.45) / 0.55)


def tas(S, T, goz, col, parla=1.0):
    """kesme tas. T: 4x4 (olcek icerebilir); goz: kamera konumu (dunya)."""
    A = T[:3, :3]
    s = np.linalg.norm(A[:, 0])
    Rn = A / s
    ters = np.linalg.inv(T)
    g = (ters @ np.array([*goz, 1.0]))[:3]
    for k, (u, nn) in enumerate(_fasetler()):
        c0 = u.mean(0)
        v = g - c0
        v = v / (np.linalg.norm(v) + 1e-9)
        if np.dot(v, nn) < -0.02:
            continue
        r = 2 * np.dot(v, nn) * nn - v
        rw = Rn @ r
        x = math.sin(9.0 * rw[0] + 2.1 * k) * math.cos(8.0 * rw[2] - 1.3 * k) + 0.6 * math.sin(11.0 * rw[1] + 0.7 * k)
        b = 0.10 + 0.55 * max(0.0, 0.5 + 0.5 * x) ** 2.2
        w = max(0.0, x - 1.05) * 1.2                                             # beyaz kivilcim
        e = tuple(parla * (b * c + w * (0.55 + 0.45 * c)) for c in col)
        S.add(_mesh(k, u, nn), T, Mat(tuple(0.10 * c for c in col), 0.16, 0.0, emi=e, cast=False))
    S.add(SPH, T @ TRS((0, -0.1, 0), s=(1.0, 0.3, 0.8)), Mat((0.02, 0.02, 0.03), 0.9))  # golge veren ic govde


ALTIN = Mat(srgb((226, 196, 138)), 0.30, 1.0, pat="fircali", scale=3.0)
GUMUS = Mat(srgb((206, 210, 216)), 0.28, 1.0, pat="fircali", scale=3.0)


def yuzuk(S, T, goz, col, mat=GUMUS):
    """tasli yuzuk; halka duseyde (xy), tas ustte."""
    S.add(("mc_halka", lambda: m_torus(1.0, 0.085, 96, 16)), T @ TRS((0, 0, 0), rx(math.pi / 2), (1.0, 1.7, 1.0)), mat)
    S.add(("mc_yuva", lambda: m_lathe([(0.20, 0.0), (0.30, 0.10), (0.50, 0.34), (0.54, 0.40), (0.48, 0.40), (0.22, 0.10), (0.20, 0.0)], 48)), T @ TRS((0, 0.98, 0), s=(1.2, 1.0, 1.0)), mat)
    for a in (0.6, 2.54, 3.74, 5.68):
        x, z = 0.66 * math.cos(a), 0.53 * math.sin(a)
        S.add(CYL, T @ align((x * 0.75, 1.20, z * 0.75), (x, 1.60, z), 0.040), mat)
        S.add(SPH, T @ TRS((x * 0.96, 1.61, z * 0.96), s=0.055), mat)
    tas(S, T @ TRS((0, 1.52, 0), s=0.54), goz, col)


def dis(S, T):
    """porselen azi disi kaplamasi."""
    m = Mat(srgb((226, 222, 210)), 0.32, 0.0)
    S.add(("mc_dis", lambda: m_lathe([(0.0, -0.62), (0.62, -0.60), (0.70, -0.45), (0.80, -0.05), (0.78, 0.28), (0.62, 0.46), (0.34, 0.50), (0.0, 0.40)], 56)), T, m)
    for x, z in ((0.36, 0.33), (-0.36, 0.33), (0.36, -0.33), (-0.36, -0.33)):
        S.add(SPH, T @ TRS((x, 0.36, z), s=(0.33, 0.27, 0.32)), m)
