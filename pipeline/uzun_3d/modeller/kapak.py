"""Reaktor kabi kapagi ve borik asit asinmasi (2026-12-24): oyuklu celik kubbe, surucu nozullari, asit kabugu, celik kesiti.
Metre olcegi; bicimler temsili, kaynakta olcu verilmeyen kalinliklar gorsel oran icindir."""
import math
import numpy as np
from gercekci import *

R, KY = 2.2, 0.72                                   # kubbe yaricapi, basiklik
A0, B0 = 0.40, math.pi / 2                          # oyugun merkezi (kutup acisi, cevre acisi)
CELIK_K = Mat(srgb((148, 150, 154)), 0.62, 0.7, pat="fircali", scale=1.2)
CELIK_KESIT = Mat(srgb((172, 176, 182)), 0.55, 0.75, pat="fircali", scale=2.5)
PAS = Mat(srgb((112, 66, 42)), 1.0, 0.0, pat="toprak", scale=6.0)
PAS_K = Mat(srgb((92, 46, 26)), 1.0, 0.0, pat="toprak", scale=8.0)
ASTAR = Mat(srgb((214, 218, 224)), 0.45, 0.6)
KABUK = Mat(srgb((222, 220, 210)), 0.95, 0.0, pat="kagit", scale=5.0)
KABUK_K = Mat(srgb((190, 168, 138)), 0.98, 0.0, pat="kagit", scale=5.0)
NOZUL = Mat(srgb((186, 190, 196)), 0.4, 0.9, pat="fircali", scale=3.0)
_RN = np.random.default_rng(21)


def nokta(a, b, r=R):
    return np.array([r * math.sin(a) * math.cos(b), r * KY * math.cos(a), r * math.sin(a) * math.sin(b)])


def derinlik(a, b):
    """oyuk derinligi (m): uzunca, duzensiz kenarli."""
    x, y = (b - B0) * R * math.sin(A0), (a - A0) * R
    w = 1 + 0.16 * math.sin(3 * math.atan2(y, x) + 0.8) + 0.09 * math.sin(7 * math.atan2(y, x))
    q = math.hypot(x / (0.185 * w), y / (0.125 * w))
    if q >= 1:
        return 0.0
    return 0.150 * min(1.0, 1.9 * (1 - q ** 2.4)) + 0.007 * math.sin(60 * x) * math.sin(70 * y) * (1 - q)


def _yama(a0, a1, b0, b1, na, nb, oyuk=False, sec=None):
    A, Bq = np.linspace(a0, a1, na + 1), np.linspace(b0, b1, nb + 1)
    D = np.array([[derinlik(a, b) if oyuk else 0.0 for b in Bq] for a in A])
    P = np.array([[nokta(a, b, R) * (1 - D[i, j] / R) for j, b in enumerate(Bq)] for i, a in enumerate(A)])
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = np.cross(dv, du)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    if (N * P).sum() < 0:
        N = -N
    out = []
    for i in range(na):
        for j in range(nb):
            if sec is not None and (max(D[i, j], D[i + 1, j], D[i, j + 1], D[i + 1, j + 1]) > 0.004) != sec:
                continue
            for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)):
                out.append((*P[p, q], *N[p, q]))
    return np.array(out, np.float32)


def m_dudak():
    """oyugun agzi boyunca ince, asinmis kenar."""
    P = []
    for i in range(241):
        f = 2 * math.pi * i / 240
        w = 1 + 0.16 * math.sin(3 * f + 0.8) + 0.09 * math.sin(7 * f)
        r = 1 / math.hypot(math.cos(f) / (0.185 * w), math.sin(f) / (0.125 * w))
        P.append(nokta(A0 + r * math.sin(f) / R, B0 + r * math.cos(f) / (R * math.sin(A0)), R * 0.9995))
    return m_tube(np.array(P), 0.0045, 10)


DA, DB = 0.16, 0.42


def nozullar():
    out = []
    for i in range(-5, 6):
        for j in range(-5, 6):
            x, z = i * 0.31, j * 0.31
            if math.hypot(x, z) < 1.62:
                p = nokta(A0, B0)
                if math.hypot(x - p[0], z - p[2]) > 0.24 and not (z > p[2] - 0.12 and abs(x - p[0]) < 0.72):   # oyugun onu acik
                    out.append((x, z))
    return out


def kubbe(S, T, oyuk=True, kabuk=1.0, noz=True, boy=1.5):
    for k, ar in enumerate(((0.001, A0 - DA, 0, 2 * math.pi, 14, 96), (A0 + DA, math.pi / 2, 0, 2 * math.pi, 40, 96),
                            (A0 - DA, A0 + DA, B0 + DB, B0 - DB + 2 * math.pi, 14, 84))):
        S.add(("kp_g%d" % k, lambda ar=ar: _yama(*ar)), T, CELIK_K)
    if oyuk:
        S.add(("kp_dudak", m_dudak), T, PAS_K)               # iki malzemenin basamakli sinirini orter
        S.add(("kp_y0", lambda: _yama(A0 - DA, A0 + DA, B0 - DB, B0 + DB, 200, 230, True, False)), T, CELIK_K)
        S.add(("kp_y1", lambda: _yama(A0 - DA, A0 + DA, B0 - DB, B0 + DB, 200, 230, True, True)), T, PAS)
    else:
        S.add(("kp_y2", lambda: _yama(A0 - DA, A0 + DA, B0 - DB, B0 + DB, 14, 24)), T, CELIK_K)
    S.add(("kp_fl", lambda: m_lathe([(R - 0.02, -0.02), (R + 0.32, -0.02), (R + 0.32, -0.30), (R - 0.10, -0.30)], 96)), T, CELIK_K)
    for k in range(36):
        a = 2 * math.pi * k / 36
        S.add(CYL, T @ TRS((math.cos(a) * (R + 0.17), 0.05, math.sin(a) * (R + 0.17)), s=(0.055, 0.28, 0.055)), NOZUL)
    if noz:
        for x, z in nozullar():
            y = KY * math.sqrt(max(0.0, R * R - x * x - z * z))
            S.add(CYL, T @ TRS((x, y + boy / 2 - 0.05, z), s=(0.052, boy, 0.052)), NOZUL)
            S.add(CYL, T @ TRS((x, y + 0.03, z), s=(0.075, 0.07, 0.075)), CELIK_K)
            S.add(CYL, T @ TRS((x, y + boy - 0.05, z), s=(0.075, 0.10, 0.075)), CELIK_K)
    if kabuk > 0:                                   # beyaz borik asit birikintisi: oyugun cevresinde, asagi akan
        for i in range(int(900 * kabuk)):
            q = _RN_K[i]
            a, b = A0 + 0.03 + q[0] * 0.24, B0 + q[1] * (0.16 + 0.55 * q[0])
            if derinlik(a, b) > 0.0 or abs(q[1]) > 1:
                continue
            p = nokta(a, b)
            s = 0.005 + 0.013 * q[2] ** 2
            S.add(SPH, T @ TRS(tuple(p), ry(q[2] * 6), (s * 1.9, s * 0.75, s * 1.2)), KABUK if i % 4 else KABUK_K)


_RN_K = np.column_stack([_RN.uniform(0, 1, 900), _RN.normal(0, 0.55, 900), _RN.uniform(0, 1, 900)])


def top(S, T):
    """olcek icin Amerikan futbolu topu (28 cm)."""
    S.add(("kp_top", lambda: m_lathe([(0.084 * math.cos(a) ** 1.25, 0.14 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 40)], 48)),
          T @ TRS((0, 0, 0), rz(math.pi / 2)), Mat(srgb((124, 66, 38)), 0.75, 0.0, pat="kagit", scale=9.0))
    for x in (-0.085, 0.085):
        S.add(("kp_ser", lambda: m_torus(1.0, 0.035, 48, 8)), T @ TRS((x, 0, 0), rz(math.pi / 2), (0.066, 0.12, 0.066)), KABUK)
    for k in range(6):
        S.add(BOX, T @ TRS((-0.045 + 0.018 * k, 0.083, 0), s=(0.005, 0.005, 0.036)), KABUK)
    S.add(BOX, T @ TRS((0, 0.084, 0), s=(0.12, 0.004, 0.005)), KABUK)


# ----------------------------------------------------------------- celik kesiti: nozul, catlak, kabuk, buyuyen oyuk
KAL = 1.6                                           # celik kalinligi (gorsel birim)


def _ust(x, z, k):
    """oyuklu ust yuzey (k 0..1)."""
    d = 1.50 * k * math.exp(-(((x - 1.05) / 0.72) ** 4)) * max(0.0, 1 - 0.25 * z * z)
    return KAL - d - 0.03 * k * math.sin(11 * x + 3 * z) * (1 if 0.3 < x < 1.8 and z > -1.9 else 0)


def _dilim(k, z0=-3.0, z1=0.0):
    X = np.linspace(-4.2, 4.2, 130)
    Z = np.linspace(z0, z1, 22)
    Y = np.array([[_ust(x, z, k) for x in X] for z in Z])
    ust, on, pas = [], [], []
    dx = np.gradient(Y, X, axis=1)
    for i in range(len(Z) - 1):
        for j in range(len(X) - 1):
            hed = pas if min(Y[i, j], Y[i, j + 1]) < KAL - 0.05 else ust
            for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)):
                n = norm((-dx[p, q], 1.0, 0.0))
                hed.append((X[q], Y[p, q], Z[p], *n))
    for j in range(len(X) - 1):
        for x, y in ((X[j], 0.0), (X[j + 1], 0.0), (X[j + 1], Y[-1, j + 1]), (X[j], 0.0), (X[j + 1], Y[-1, j + 1]), (X[j], Y[-1, j])):
            on.append((x, y, z1, 0, 0, 1))
    return [np.array(q if q else [(0, 0, 0, 0, 1, 0)] * 3, np.float32) for q in (ust, on, pas)]


_DL = {}


def kesit(S, t, k=0.0, sizinti=1.0, buhar=1.0, kabuk=0.0, su=True):
    """k: oyugun buyumesi 0..1; altta ince paslanmaz astar ve reaktor suyu."""
    kk = int(round(60 * max(0.0, min(1.0, k))))
    if kk not in _DL:
        _DL[kk] = _dilim(kk / 60.0)
    for ad, i, m in (("u", 0, CELIK_K), ("o", 1, CELIK_KESIT), ("p", 2, PAS)):
        S.add(("kp_d%s%d" % (ad, kk), lambda i=i, kk=kk: _DL[kk][i]), np.eye(4), m)
    S.add(BOX, TRS((0, -0.07, -1.5), s=(8.4, 0.14, 3.04)), ASTAR)
    if su:
        S.add(BOX, TRS((0, -1.45, -0.8), s=(8.4, 2.6, 1.55)), Mat(srgb((34, 104, 168)), 0.6, emi=(0.01, 0.08, 0.16)))
        for i in range(60):
            q = _RN_K[i]
            S.particle((q[1] * 3.4, -2.6 + ((q[0] * 2.4 + t * 0.35 * (0.5 + q[2])) % 2.4), 0.05), 0.05 + 0.05 * q[2], (0.7, 0.9, 1.0, 0.35), kind=2)
    # nozul borusu ve catlak
    S.add(CYL, TRS((-0.15, 1.6, 0.0), s=(0.30, 6.2, 0.30)), NOZUL)
    S.add(CYL, TRS((-0.15, KAL + 0.06, 0.0), s=(0.40, 0.16, 0.40)), CELIK_K)
    pts = [(-0.03 + 0.05 * math.sin(i * 2.1), -0.10 + i * 0.185, 0.305) for i in range(10)]
    S.add(("kp_cat", lambda: m_tube(np.array(pts), 0.020, 6)), np.eye(4), Mat(srgb((18, 16, 18)), 1.0))
    if sizinti > 0:                                 # catlaktan yukselen su
        S.add(("kp_su", lambda: m_tube(np.array([(a, b, c + 0.012) for a, b, c in pts]), 0.034, 8)), np.eye(4), Mat(srgb((60, 160, 220)), 0.25, emi=(0.02, 0.20, 0.36), cast=False))
        for i in range(12):
            f = (t * 0.40 + i / 12) % 1.0
            j = f * (len(pts) - 1.01)
            a, b = pts[int(j)], pts[int(j) + 1]
            p = [a[c] + (b[c] - a[c]) * (j - int(j)) for c in range(3)]
            S.add(SPH, TRS((p[0], p[1], p[2] + 0.03), s=(0.024, 0.050, 0.020)), Mat(srgb((110, 200, 240)), 0.3, emi=(0.06, 0.34, 0.54), cast=False))
    if buhar > 0:
        for i in range(46):
            f = (t * 0.33 + i / 46) % 1.0
            a = i * 2.4
            S.particle((0.15 + 0.9 * f * math.cos(a) * 0.5 + 0.3 * f, KAL + 0.15 + 2.4 * f, 0.25 + 0.3 * f * math.sin(a)), 0.22 + 0.75 * f, (0.86, 0.92, 1.0, 0.16 * buhar * math.sin(math.pi * f)), kind=1)
    n = int(520 * kabuk)
    for i in range(n):
        q = _RN_K[i]
        x = 0.35 + 1.5 * abs(q[1])
        z = -0.03 - 1.9 * q[0]
        if x > 2.9:
            continue
        s = 0.025 + 0.065 * q[2] ** 1.6
        S.add(SPH, TRS((x, _ust(x, z, kk / 60.0) + 0.02, z), s=(s * 1.35, s * 0.8, s)), KABUK if i % 4 else KABUK_K)
