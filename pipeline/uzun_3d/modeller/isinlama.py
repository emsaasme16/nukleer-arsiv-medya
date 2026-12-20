"""Gida isinlama (2026-12-20): cilek, cilek kabi, karton koli, yuruyen bant, beton isinlama odasi, uc isin kaynagi (rontgen, elektron,
gama), bakteri + kuf, patates (filizli/filizsiz), steril poset, Radura isaretli etiket, market rafi. Bicimler temsilidir, marka yoktur.
Bant ust yuzu y=0, bant +x yonunde akar; cilek kabi 2,4 birim genistir.
"""
import math
import numpy as np
from gercekci import *                                                  # noqa
import bardak as B

BETON = Mat(srgb((128, 128, 124)), 0.96, 0.0, pat="beton", scale=0.35)
BETON_K = Mat(srgb((84, 88, 92)), 0.96, 0.0, pat="beton", scale=0.35)
LASTIK = Mat(srgb((38, 40, 44)), 0.92, 0.0, pat="plastik", scale=2.0)
CELIK = Mat(srgb((150, 156, 164)), 0.5, 0.75, pat="fircali", scale=1.5)
KARTON = Mat(srgb((176, 134, 88)), 0.95, 0.0, pat="karton", scale=0.8)
BANT_ = Mat(srgb((204, 178, 128)), 0.7)
SARI = Mat(srgb((214, 166, 40)), 0.8)
KARA = Mat(srgb((30, 30, 34)), 0.75)
KAP = Mat(srgb((92, 142, 158)), 0.85, 0.0, pat="karton", scale=1.0)
CILEK = Mat(srgb((196, 30, 28)), 0.36)
YAPRAK = Mat(srgb((74, 122, 48)), 0.8)
CEKIRDEK = Mat(srgb((214, 176, 92)), 0.6)
PATATES = Mat(srgb((172, 130, 80)), 0.95, 0.0, pat="toprak", scale=1.2)
FILIZ = Mat(srgb((204, 206, 150)), 0.7)
FILIZ_U = Mat(srgb((142, 92, 130)), 0.7)
TAHTA = Mat(srgb((158, 116, 72)), 0.92, 0.0, pat="ahsap", scale=1.2)
DUVAR = Mat(srgb((112, 122, 124)), 0.97, 0.0, pat="duz", scale=0.4)
ETIKET = Mat(srgb((226, 224, 214)), 0.92, pat="kagit", scale=2)
MOR = Mat((0.4, 0.2, 0.9), 0.4, emi=(0.62, 0.26, 1.5), cast=False)
CAMG = Mat((0.2, 0.6, 0.9), 0.4, emi=(0.16, 0.75, 1.35), cast=False)
YES = Mat((0.2, 0.9, 0.3), 0.4, emi=(0.16, 1.05, 0.24), cast=False)


def izgara(X):
    """(m, n+1, 3) kapali (son sutun = ilk sutun) izgaradan ucgen agi; normaller disa."""
    du = np.gradient(X, axis=0)
    dv = np.roll(X[:, :-1], -1, 1) - np.roll(X[:, :-1], 1, 1)
    dv = np.concatenate([dv, dv[:, :1]], 1)
    N = np.cross(du, dv)
    if np.sum(N * (X - X.mean((0, 1)))) < 0:
        N = -N
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    V = np.concatenate([X, N], -1)
    a, b, c_, d = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]
    return np.stack([a, c_, b, a, d, c_], 2).reshape(-1, 6).astype(np.float32)


_CP = np.array(B._yum([(0.0, -0.64), (0.10, -0.62), (0.26, -0.44), (0.42, -0.12), (0.49, 0.14), (0.42, 0.35), (0.20, 0.43), (0.0, 0.41)], 90))


def _tohum(n=120):
    """cekirdek yerleri: (aci, yaricap, y)."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_CP, axis=0), axis=1) * (_CP[1:, 0] + _CP[:-1, 0]))])
    f = (np.arange(n) + 0.5) / n * 0.90 + 0.02
    k = np.arange(len(_CP))
    I = np.interp(f * s[-1], s, k)
    return np.arange(n) * 2.39996 % (2 * math.pi), np.interp(I, k, _CP[:, 0]), np.interp(I, k, _CP[:, 1])


def m_cilek(seg=130):
    a = np.linspace(0, 2 * math.pi, seg + 1)
    A, r, y = _tohum()
    R = np.repeat(_CP[:, 0][:, None], seg + 1, 1)
    X0 = np.stack([R * np.cos(a), np.repeat(_CP[:, 1][:, None], seg + 1, 1), R * np.sin(a)], -1)
    P = np.stack([r * np.cos(A), y, r * np.sin(A)], 1)
    d2 = ((X0[:, :, None, :] - P[None, None]) ** 2).sum(-1).min(-1)
    k = (1 - 0.055 * np.exp(-d2 / 0.0011)) * (1 + 0.035 * np.cos(3 * a + 0.6)[None, :])
    return izgara(X0 * np.stack([k, np.ones_like(k), k], -1))


def m_cekirdek():
    u = m_sphere(8, 5)
    out = []
    for aa, rr, yy in zip(*_tohum()):
        rr = rr * (1 + 0.035 * math.cos(3 * aa + 0.6)) * 0.965
        w = u.copy()
        w[:, :3] = w[:, :3] * np.array([0.011, 0.019, 0.011]) + np.array([rr * math.cos(aa), yy, rr * math.sin(aa)])
        out.append(w)
    return np.concatenate(out).astype(np.float32)


def m_canak(n=9):
    """canak yapraklari + sap."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + 0.15 * math.sin(i * 3)
        c, s_ = math.cos(a), math.sin(a)
        L = 0.40 + 0.07 * math.sin(i * 2.3)
        s = np.linspace(0, 1, 14)
        x, y = 0.03 + L * s, 0.43 + 0.05 * np.sin(s * math.pi) - 0.07 * s ** 2.5 + 0.05 * s * math.sin(i * 1.9)
        w = 0.085 * np.sin(math.pi * np.clip(s * 0.93 + 0.07, 0, 1)) ** 0.8
        for yon in (1, -1):
            for j in range(13):
                for (p, q, r_) in (((j, 1), (j, -1), (j + 1, 1)), ((j + 1, 1), (j, -1), (j + 1, -1))):
                    for (k, e) in ((p, q, r_) if yon > 0 else (p, r_, q)):
                        v = (x[k], y[k] + (0.0 if yon > 0 else -0.006) + 0.02 * abs(e), e * w[k])
                        nn = np.array([-0.2, 1.0, -0.35 * e]) * yon
                        nn /= np.linalg.norm(nn)
                        out.append((c * v[0] - s_ * v[2], v[1], s_ * v[0] + c * v[2], c * nn[0] - s_ * nn[2], nn[1], s_ * nn[0] + c * nn[2]))
    sap = m_tube([(0, 0.40, 0), (0.01, 0.52, 0.0), (0.05, 0.64, 0.02)], 0.026, 10)
    return np.concatenate([np.array(out, np.float32), np.asarray(sap, np.float32)])


def cilek(S, T):
    S.add(("is_cilek", m_cilek), T, CILEK)
    S.add(("is_cek", m_cekirdek), T, CEKIRDEK)
    S.add(("is_canak", m_canak), T, YAPRAK)


def _yerler():
    rng = np.random.default_rng(12)
    Y = []
    for nx, nz, y in ((4, 3, 0.36), (4, 3, 0.80), (3, 2, 1.14)):
        for i in range(nx):
            for j in range(nz):
                p = ((i - (nx - 1) / 2) * 0.54 + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.04, 0.04), (j - (nz - 1) / 2) * 0.43 + rng.uniform(-0.04, 0.04))
                Y.append((p, ry(rng.uniform(0, 6.28)) @ rz(rng.uniform(0.9, 2.1)) @ ry(rng.uniform(0, 6.28)), rng.uniform(0.54, 0.64)))
    return Y


_YER = _yerler()


def kap(S, T, kapak=False):
    """acik cilek kabi 2,4 x 0,75 x 1,7."""
    S.add(BOX, T @ TRS((0, 0.03, 0), s=(2.4, 0.06, 1.7)), KAP)
    for z in (-0.83, 0.83):
        S.add(BOX, T @ TRS((0, 0.36, z), s=(2.4, 0.72, 0.05)), KAP)
    for x in (-1.18, 1.18):
        S.add(BOX, T @ TRS((x, 0.36, 0), s=(0.05, 0.72, 1.7)), KAP)
    for p, R, s in _YER:
        cilek(S, T @ TRS(p, R, s))
    if kapak:
        S.add(BOX, T @ TRS((0, 1.06, 0), s=(2.42, 0.74, 1.72)), Mat(srgb((190, 206, 212)), 0.15, alpha=0.16, cast=False))


def koli(S, T, s=(1.9, 1.35, 1.6), etiket=False):
    S.add(BOX, T @ TRS((0, s[1] / 2, 0), s=s), KARTON)
    S.add(BOX, T @ TRS((0, s[1] / 2, 0), s=(s[0] * 1.004, s[1] * 1.004, 0.20)), BANT_)
    S.add(BOX, T @ TRS((0, s[1] * 0.86, s[2] / 2 + 0.003), s=(0.42, 0.09, 0.008)), KARA)
    if etiket:
        radura(S, T @ TRS((0, s[1] * 0.42, s[2] / 2 + 0.03), s=0.40))


def bant(S, t, x0=-14.0, x1=14.0, v=1.0, w=2.3, zemin=-2.4):
    L, c = x1 - x0, (x0 + x1) / 2
    S.add(BOX, TRS((c, -0.06, 0), s=(L, 0.12, w)), LASTIK)
    n = int(L / 1.4)
    for i in range(n):
        x = x0 + (i * 1.4 + t * v) % (n * 1.4)
        S.add(BOX, TRS((x, 0.004, 0), s=(0.05, 0.012, w * 0.98)), LASTIK.but(col=srgb((62, 64, 70))))
    for z in (-w / 2 - 0.07, w / 2 + 0.07):
        S.add(BOX, TRS((c, -0.08, z), s=(L, 0.34, 0.10)), CELIK)
    for i in range(int(L / 3.5) + 1):
        x = x0 + i * 3.5
        for z in (-w / 2 - 0.07, w / 2 + 0.07):
            S.add(BOX, TRS((x, (zemin - 0.2) / 2, z), s=(0.16, -zemin - 0.2, 0.12)), CELIK)
        S.add(BOX, TRS((x, zemin * 0.6, 0), s=(0.10, 0.10, w)), CELIK)


def ortam(S, kutu=((0, 1.0, 0), 5.0), g=1.0):
    B.ortam(S, g, kutu)
    S.sun_col = tuple(np.array((1.28, 1.24, 1.16)) * (0.05 + 0.95 * g))
    S.sky_zen, S.sky_hor = (0.17 * g + 0.02,) * 3, (0.20 * g + 0.03,) * 3
    S.ssao = 0.35


def _daire(tr, cx, cy, r, m=36):
    for i in range(m):
        a, b = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m
        for p in ((cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a)), (cx + r * math.cos(b), cy + r * math.sin(b))):
            tr.append((*p, 0, 0, 0, 1.0))


def _yay(tr, a0, a1, r0, r1):
    m = max(4, int(abs(a1 - a0) * 16))
    for i in range(m):
        a, b = a0 + (a1 - a0) * i / m, a0 + (a1 - a0) * (i + 1) / m
        q = [(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a)), (r1 * math.cos(b), r1 * math.sin(b)), (r0 * math.cos(b), r0 * math.sin(b))]
        for j in (0, 1, 2, 0, 2, 3):
            tr.append((*q[j], 0, 0, 0, 1.0))


def m_yonca():
    """uc kanatli radyasyon isareti, z=0 duzleminde, +z'ye bakar."""
    tr = []
    for k in range(3):
        a0 = k * 2 * math.pi / 3
        _yay(tr, a0, a0 + math.pi / 3, 0.30, 1.0)
    _daire(tr, 0, 0, 0.2)
    return np.array(tr, np.float32)


def m_radura():
    """Radura: alt yarisi dolu, ust yarisi kesik halka; icinde iki yaprak ve ustunde nokta. Yaricap 1."""
    tr = []
    _yay(tr, math.pi, 2 * math.pi, 0.82, 1.0)
    g = 0.14
    L = (math.pi - 6 * g) / 5
    for i in range(5):
        a = g + i * (L + g)
        _yay(tr, a, a + L, 0.82, 1.0)
    _daire(tr, 0, 0.30, 0.27)
    for s in (1, -1):
        p0, p1 = np.array([0.03 * s, -0.66]), np.array([0.66 * s, 0.02])
        d = p1 - p0
        nn = np.array([-d[1], d[0]])
        q = np.linspace(0, 1, 22)
        gen = np.sin(math.pi * np.clip(q, 0, 1)).clip(0) ** 0.85
        ust = p0 + d * q[:, None] + nn * (0.24 * gen)[:, None]
        alt = p0 + d * q[:, None] - nn * (0.24 * gen)[:, None]
        for i in range(21):
            for (x, y) in (alt[i], alt[i + 1], ust[i + 1], alt[i], ust[i + 1], ust[i]):
                tr.append((x, y, 0, 0, 0, 1.0))
    return np.array(tr, np.float32)


def radura(S, T, zemin=True, col=(34, 120, 62)):
    if zemin:
        S.add(BOX, T @ TRS((0, 0, -0.03), s=(2.6, 2.6, 0.04)), ETIKET)
    S.add(("is_rad", m_radura), T @ TRS((0, 0, 0.012)), Mat(srgb(col), 0.85, cast=False))


def salon(S, t, yuk=True, v=1.0, kapi=6.0):
    """disaridan: bant, beton isinlama odasina giriyor (on duvar x=kapi)."""
    S.add(BOX, TRS((0, -2.5, 0), s=(90, 0.2, 60)), BETON_K)
    S.add(BOX, TRS((0, 6, -13), s=(90, 22, 0.4)), DUVAR)
    for i in range(-5, 6):
        S.add(BOX, TRS((i * 6.0, 6, -12.6), s=(0.5, 20, 0.5)), CELIK.but(col=srgb((96, 102, 110))))
    bant(S, t, -22.0, kapi + 10, v)
    x = kapi + 5
    for z in (-5.75, 5.75):
        S.add(BOX, TRS((x, 3.0, z), s=(10, 11, 7.9)), BETON)
    S.add(BOX, TRS((x, 5.75, 0), s=(10, 5.5, 3.6)), BETON)
    S.add(BOX, TRS((x, -1.75, 0), s=(9.9, 1.6, 3.6)), BETON_K)
    S.add(BOX, TRS((kapi + 9, 1.0, 0), s=(0.3, 5, 3.6)), Mat((0.01, 0.012, 0.016), 0.95))
    for z in (-1.88, 1.88):
        S.add(BOX, TRS((kapi - 0.06, 1.0, z), s=(0.14, 4.1, 0.28)), SARI)
        for j in range(5):
            S.add(BOX, TRS((kapi - 0.14, -0.7 + 0.82 * j, z), s=(0.02, 0.34, 0.285)), KARA)
    S.add(BOX, TRS((kapi - 0.06, 3.1, 0), s=(0.14, 0.28, 4.0)), SARI)
    for j in range(6):
        S.add(BOX, TRS((kapi - 0.14, 3.1, -1.6 + 0.64 * j), s=(0.02, 0.285, 0.28)), KARA)
    S.add(BOX, TRS((kapi - 0.05, 4.4, 0), s=(0.08, 1.7, 1.7)), SARI)
    S.add(("is_yonca", m_yonca), TRS((kapi - 0.11, 4.4, 0), ry(-math.pi / 2), 0.68), KARA)
    k = 0.6 + 0.4 * math.sin(t * 5)
    for z in (-1.5, 1.5):
        S.add(SPH, TRS((kapi - 0.15, 3.62, z), s=0.16), Mat((0.9, 0.4, 0.05), 0.5, emi=(1.0 * k, 0.36 * k, 0.03), cast=False))
    S.light((kapi + 3, 2.2, 0), 5.0, (0.35, 0.75, 1.0), 1.1)
    if yuk:
        for i in range(8):
            x = -24 + (i * 4.4 + t * v) % 35.2
            if x < kapi + 8:
                (koli if i % 2 else kap)(S, TRS((x, 0.01, 0)))


def odaici(S, t, v=0.8):
    """isinlama odasinin ici: kalin beton, koyu."""
    ortam(S, ((0, 1.2, 0), 6.0), 0.42)
    S.add(BOX, TRS((0, -2.5, 0), s=(60, 0.2, 40)), BETON_K)
    S.add(BOX, TRS((0, 4, -6.0), s=(60, 16, 0.4)), BETON)
    for i in range(-4, 5):
        S.add(BOX, TRS((i * 4.0, 4, -5.78), s=(0.07, 16, 0.05)), BETON_K)
    for y in (0.5, 4.0, 7.5):
        S.add(BOX, TRS((0, y, -5.78), s=(60, 0.07, 0.05)), BETON_K)
    bant(S, t, -18, 18, v)


def dalga(S, ad, p, d, mat, boy=0.55, gen=0.16, L=1.7, r=0.035):
    """ilerleyen kisa dalga paketi: p merkez, d yon (3B)."""
    d = norm(np.asarray(d, float))

    def m():
        x = np.linspace(-L / 2, L / 2, 170)
        return m_tube([(a, gen * math.exp(-(a / (L * 0.26)) ** 2) * math.sin(2 * math.pi * a / boy), 0) for a in x], r, 8)
    u = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
    z = norm(np.cross(d, u))
    y = np.cross(z, d)
    S.add(("is_dl_" + ad, m), TRS(tuple(p), np.stack([d, y, z], 1)), mat)


def rontgen(S, t):
    """ustte rontgen kafasi; mor dalgalar asagi."""
    S.add(BOX, TRS((0, 5.6, 0), s=(2.6, 1.5, 2.2)), CELIK)
    S.add(CYL, TRS((0, 7.4, 0), s=(0.5, 2.4, 0.5)), CELIK)
    S.add(("is_huni4", lambda: m_lathe([(0.75, 0.0), (1.35, -0.9), (1.28, -0.9), (0.7, 0.0)], 4, False)), TRS((0, 4.87, 0), ry(math.pi / 4)), CELIK)
    S.add(BOX, TRS((0, 4.05, 0), s=(1.5, 0.08, 1.4)), Mat(srgb((170, 120, 60)), 0.5, 0.6, emi=(0.30, 0.12, 0.55)))
    for i in range(9):
        f = (t * 0.62 + i * 0.377) % 1.0
        dx, dz = -0.95 + 0.95 * (i % 3), (-0.45, 0.1, 0.6)[i // 3]
        dalga(S, "x", (dx * (0.55 + 0.6 * f), 3.6 - 5.2 * f, dz), (dx * 0.12, -1, 0), MOR)
    S.light((0, 2.4, 1.5), 4.5, (0.55, 0.3, 1.0), 1.0)


def elektron(S, t):
    """hizlandirici borusu + yassi tarama hunisi; mavi elektron perdesi."""
    S.add(CYL, TRS((0, 7.2, 0), s=(0.42, 2.6, 0.42)), CELIK)
    for y in (6.2, 6.7, 7.2, 7.7):
        S.add(("is_halka", lambda: m_torus(0.5, 0.11, 48, 12)), TRS((0, y, 0)), Mat(srgb((164, 96, 56)), 0.45, 0.8))
    S.add(("is_huni4b", lambda: m_lathe([(0.45, 0.0), (1.9, -2.0), (1.84, -2.0), (0.4, 0.0)], 4, False)), TRS((0, 6.0, 0), ry(math.pi / 4)), CELIK)
    S.add(BOX, TRS((0, 3.98, 0), s=(2.75, 0.10, 2.75)), CELIK.but(col=srgb((110, 116, 124))))
    rng = np.random.default_rng(5)
    for i in range(230):
        x, z, f0, h = rng.uniform(-1.1, 1.1), rng.uniform(-0.75, 0.85), rng.uniform(), rng.uniform(0.9, 1.15)
        y = 3.9 - 3.3 * ((f0 + t * 0.95 * h) % 1.0)
        S.add(SPH_LO, TRS((x, y, z), s=0.040), CAMG)
        S.add(CYL_LO, TRS((x, y + 0.14, z), s=(0.012, 0.24, 0.012)), CAMG.but(emi=(0.06, 0.32, 0.6)))
    S.light((0, 2.2, 1.5), 4.5, (0.25, 0.7, 1.0), 1.0)


def gamaraf(S, t, dalgali=True, z=-3.2):
    """gama kaynagi: metal raf icinde kapali metal cubuklar; isin yiyecege dogru gelir."""
    S.add(BOX, TRS((0, 4.35, z), s=(5.0, 0.24, 0.5)), CELIK)
    S.add(BOX, TRS((0, 0.15, z), s=(5.0, 0.24, 0.5)), CELIK)
    for x in (-2.45, 2.45):
        S.add(BOX, TRS((x, 0.95, z), s=(0.2, 7.0, 0.5)), CELIK)
    for i in range(15):
        S.add(CYL, TRS((-2.1 + 0.3 * i, 2.25, z), s=(0.085, 4.0, 0.085)), Mat(srgb((170, 178, 180)), 0.35, 0.6, emi=(0.02, 0.20, 0.06)))
    if dalgali:
        for i in range(10):
            f = (t * 0.55 + i * 0.377) % 1.0
            dalga(S, "g", (-1.7 + 0.85 * (i % 5), 0.7 + 1.0 * (i // 5) + 0.2 * (i % 3), z + 0.4 + 7.0 * f), (0.04 * (i % 5 - 2), 0, 1), YES, boy=0.42)
    S.light((0, 2.2, z + 1.2), 5.0, (0.3, 1.0, 0.45), 0.8)


# ================================================================= BAKTERI
def _kapsul(L=1.0, r=0.42):
    return [(r * math.cos(x), (-L / 2 if x < 0 else L / 2) + r * math.sin(x)) for x in np.linspace(-math.pi / 2, math.pi / 2, 28)]


def m_tuy(L=1.0, r=0.42, n=90):
    rng = np.random.default_rng(6)
    out = []
    for i in range(n):
        y, a = rng.uniform(-L / 2 - 0.25, L / 2 + 0.25), rng.uniform(0, 6.283)
        e = max(0.0, abs(y) - L / 2)
        rr = math.sqrt(max(0.01, r * r - e * e))
        p = np.array([rr * math.cos(a), y, rr * math.sin(a)])
        d = norm(np.array([math.cos(a), 1.2 * np.sign(y) * e / r, math.sin(a)]))
        q = p + d * rng.uniform(0.16, 0.30) + rng.normal(0, 0.03, 3)
        out.append(np.asarray(m_tube([tuple(p * 0.97), tuple((p + q) / 2 + rng.normal(0, 0.015, 3)), tuple(q)], 0.009, 5), np.float32))
    return np.concatenate(out)


def _kamci(k):
    return m_tube([(0.14 * min(1, q * 3) * math.sin(q * 11 - k * math.pi / 6), -0.9 - 1.7 * q, 0.14 * min(1, q * 3) * math.cos(q * 11 - k * math.pi / 6)) for q in np.linspace(0, 1, 60)], 0.018, 7)


def bakteri(S, T, t, olu=0.0, faz=0.0, renk=(96, 170, 92)):
    """cubuk bakteri; olu=1: gri, buzusmus, hareketsiz."""
    c = np.array(srgb(renk)) * (1 - olu) + np.array(srgb((112, 108, 104))) * olu
    T = T @ TRS((0, 0, 0), rz(0.10 * (1 - olu) * math.sin(t * 3 + faz)), (1 - 0.22 * olu, 1 - 0.12 * olu, 1 - 0.22 * olu))
    S.add(("is_bkt", lambda: m_lathe(_kapsul(), 56)), T, Mat(tuple(c), 0.45 + 0.4 * olu, emi=tuple(c * 0.10 * (1 - olu))))
    S.add(("is_tuy", m_tuy), T, Mat(tuple(c * 0.75), 0.8))
    if olu < 0.5:
        k = int((t * 14 + faz * 5) % 12)
        S.add(("is_kmc%d" % k, lambda: _kamci(k)), T, Mat(tuple(c * 0.8), 0.7))


def kuf(S, T, olu=0.0):
    """kuf iplikleri ve spor baslari."""
    m = Mat(tuple(np.array(srgb((118, 138, 150))) * (1 - olu) + np.array(srgb((92, 88, 84))) * olu), 0.85)
    rng = np.random.default_rng(8)
    for i in range(9):
        x0, z0, h, e = rng.uniform(-2.2, 2.2), rng.uniform(-0.8, 0.8), rng.uniform(1.6, 3.2), rng.uniform(-0.6, 0.6)
        S.add(("is_kf%d" % i, lambda x0=x0, z0=z0, h=h, e=e: m_tube([(x0 + e * q * q, h * q, z0 + 0.1 * math.sin(q * 6)) for q in np.linspace(0, 1, 24)], 0.05, 8)), T, m)
        for j in range(26):
            v = norm(rng.normal(0, 1, 3)) * 0.24
            S.add(SPH_LO, T @ TRS((x0 + e + v[0], h + v[1], z0 + 0.1 * math.sin(6) + v[2]), s=0.085), m)


def zehir(S, p, t, i=0, s=1.0):
    """temsili zehir molekulu: turuncu kume."""
    c = Mat(srgb((222, 110, 36)), 0.45, emi=(0.22, 0.07, 0.01))
    T = TRS(tuple(p), ry(t * 0.7 + i) @ rx(i * 1.3), s)
    for q, r in (((0, 0, 0), 0.15), ((0.17, 0.08, 0), 0.11), ((-0.14, 0.12, 0.06), 0.11), ((0.02, -0.18, 0.05), 0.12), ((-0.06, 0.02, -0.17), 0.10)):
        S.add(SPH, T @ TRS(q, s=r), c)


def _doku(n=150):
    """cilek yuzeyi: yumusak tumsekli zemin."""
    x, z = np.linspace(-16, 16, n), np.linspace(-14, 9, n)
    X, Z = np.meshgrid(x, z)
    Y = 0.32 * np.sin(X * 1.3 + 0.6 * np.sin(Z)) * np.cos(Z * 1.2) + 0.16 * np.sin(X * 2.9 + Z * 2.1)
    dx, dz = np.gradient(Y, x, axis=1), np.gradient(Y, z, axis=0)
    N = np.stack([-dx, np.ones_like(Y), -dz], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V = np.concatenate([np.stack([X, Y, Z], -1), N], -1)
    a, b, c, d = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]
    return np.stack([a, c, b, a, d, c], 2).reshape(-1, 6).astype(np.float32)


def mikro(S):
    atom_ortami(S)
    S.bg = (0.020, 0.024, 0.030)
    S.bloom, S.bloom_th = 0.4, 1.2
    S.add(("is_doku", _doku), TRS((0, -1.7, 0)), Mat(srgb((132, 42, 42)), 0.6))


# ================================================================= PATATES
_PB = np.array([0.78, 0.56, 0.60])


def _goz(seed, n=9):
    E = np.random.default_rng(seed + 100).normal(0, 1, (n, 3))
    E[:, 1] = np.abs(E[:, 1]) * 0.9
    E[:, 2] += 0.35
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def m_patates(seed):
    rng = np.random.default_rng(seed)
    v, u = np.linspace(0.001, math.pi - 0.001, 60), np.linspace(0, 2 * math.pi, 91)
    D = np.stack([np.sin(v)[:, None] * np.cos(u), np.repeat(np.cos(v)[:, None], 91, 1), np.sin(v)[:, None] * np.sin(u)], -1)
    k = np.ones(D.shape[:2])
    for _ in range(7):
        w, f = rng.normal(0, 1.5, 3), rng.uniform(0, 6)
        k += 0.030 * np.sin(D @ w * 1.4 + f)
    for e in _goz(seed):
        k -= 0.055 * np.exp(-((D - e) ** 2).sum(-1) / 0.010)
    return izgara(D * k[..., None] * _PB)


def patates(S, T, seed=1, filiz=0.0):
    S.add(("is_pt%d" % seed, lambda: m_patates(seed)), T, PATATES)
    if filiz > 0.02:
        ust = np.linalg.inv(T[:3, :3] / np.linalg.norm(T[:3, 0])) @ np.array([0, 1.0, 0])
        for i, e in enumerate(_goz(seed)[:6]):
            h = (0.42 + 0.22 * ((i * 7) % 5) / 4) * filiz
            T2 = T @ TRS(tuple(e * _PB * 0.93))
            q = norm(e * 0.8 + ust * 0.9) * h
            q2 = q + norm(ust + e * 0.15) * h * 0.55
            S.add(CYL, T2 @ align(np.zeros(3), q, 0.050), FILIZ)
            S.add(SPH, T2 @ TRS(tuple(q), s=0.052), FILIZ)
            S.add(CYL, T2 @ align(q, q2, 0.044), FILIZ)
            S.add(SPH, T2 @ TRS(tuple(q2), s=(0.062, 0.085, 0.062)), FILIZ_U)
            S.add(SPH, T2 @ TRS(tuple(q + np.array([0.05, 0.02, 0.02])), s=0.036), FILIZ_U)


def kasa(S, T, filiz=0.0, n0=0):
    """ahsap kasa 3,4 x 1,5 x 2,4 icinde patatesler."""
    for j in range(3):
        for z in (-1.2, 1.2):
            S.add(BOX, T @ TRS((0, 0.24 + 0.48 * j, z), s=(3.4, 0.38, 0.07)), TAHTA)
        for x in (-1.68, 1.68):
            S.add(BOX, T @ TRS((x, 0.24 + 0.48 * j, 0), s=(0.07, 0.38, 2.36)), TAHTA)
    for x in (-1.6, 1.6):
        for z in (-1.13, 1.13):
            S.add(BOX, T @ TRS((x, 0.74, z), s=(0.14, 1.46, 0.10)), TAHTA)
    S.add(BOX, T @ TRS((0, 0.06, 0), s=(3.3, 0.08, 2.3)), TAHTA)
    rng = np.random.default_rng(30 + n0)
    for k, (nx, nz, y) in enumerate(((3, 3, 0.95), (3, 2, 1.46))):
        for i in range(nx):
            for j in range(nz):
                p = ((i - 1) * 0.98 + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.05, 0.05), (j - (nz - 1) / 2) * 0.76 + rng.uniform(-0.05, 0.05))
                patates(S, T @ TRS(p, ry(rng.uniform(-0.8, 0.8)) @ rz(rng.uniform(-0.2, 0.2)), 0.66), 1 + (i + 3 * j + k) % 6, filiz * (1.0 if k else 0.55))


# ================================================================= POSET, ETIKET, RAF
def _yuz(X, yon):
    N = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1))
    N *= np.where(N[..., 2:3] * yon < 0, -1, 1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    V = np.concatenate([X, N], -1)
    a, b, c, d = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]
    t = np.stack([a, d, c, a, c, b], 2) if yon > 0 else np.stack([a, c, d, a, b, c], 2)
    return t.reshape(-1, 6).astype(np.float32)


def m_poset():
    """kenarlari yapisik, ortasi sisik poset: 2 x 2,5; z kalinlik."""
    x, y = np.linspace(-1, 1, 81), np.linspace(-1, 1, 101)
    X, Y = np.meshgrid(x, y)
    h = 0.30 * (np.clip(1 - np.abs(X / 0.90) ** 4, 0, 1) * np.clip(1 - np.abs(Y / 0.88) ** 4, 0, 1)) ** 0.6
    b = (0.014 * np.sin(X * 9 + Y * 5) + 0.011 * np.sin(Y * 14 - X * 4)) * np.clip(h * 5, 0, 1)
    return np.concatenate([_yuz(np.stack([X, Y * 1.25, yon * (h + 0.012 + b)], -1), yon) for yon in (1, -1)])


def poset(S, T, renk=(150, 96, 60), isaret=True):
    """steril edilmis, kapali yiyecek poseti (2 x 2,5), dik durur."""
    S.add(("is_pst", m_poset), T @ TRS((0, 1.25, 0)), Mat(srgb((158, 164, 170)), 0.42, 0.55))
    S.add(BOX, T @ TRS((0, 1.28, 0.33), s=(1.15, 1.25, 0.03)), Mat(srgb(renk), 0.85, pat="kagit", scale=3))
    if isaret:
        radura(S, T @ TRS((0, 1.42, 0.352), s=0.34), zemin=False, col=(236, 234, 222))
        S.add(BOX, T @ TRS((0, 0.88, 0.348), s=(0.8, 0.06, 0.012)), ETIKET)


def etiketli(S, T):
    """on yuzunde Radura etiketi olan cilek kabi; etikette yazi yerine cizgiler."""
    kap(S, T, kapak=True)
    E = T @ TRS((0, 0.44, 0.885))
    S.add(BOX, E @ TRS(s=(2.0, 0.84, 0.03)), ETIKET)
    radura(S, E @ TRS((-0.55, 0, 0.020), s=0.36), zemin=False)
    for i, w in enumerate((0.95, 0.80, 0.90, 0.55)):
        S.add(BOX, E @ TRS((-0.04 + w / 2, 0.24 - 0.16 * i, 0.018), s=(w, 0.07 if i == 0 else 0.04, 0.008)), Mat(srgb((70, 78, 84)), 0.9))


def raf(S, tur="poset", nx=4, kat=3, dx=2.6, dy=3.5):
    """kiler / market rafi; raf ust yuzleri y = dy*j."""
    W = nx * dx + 1.0
    S.add(BOX, TRS((0, dy * kat / 2 - 1.0, -1.7), s=(W + 30, dy * kat + 14, 0.15)), DUVAR)
    for x in (-W / 2, W / 2):
        S.add(BOX, TRS((x, dy * kat / 2 - 1.2, 0), s=(0.16, dy * kat + 6, 2.8)), CELIK)
    ren = ((150, 84, 52), (64, 104, 92), (170, 130, 56), (92, 78, 120))
    for j in range(-1, kat + 1):
        S.add(BOX, TRS((0, dy * j - 0.08, 0), s=(W, 0.16, 2.8)), TAHTA if tur == "poset" else CELIK)
        for i in range(nx):
            T = TRS(((i - (nx - 1) / 2) * dx, dy * j, 0.1))
            if tur == "poset":
                for k in (0, 1, 2):
                    poset(S, T @ TRS((0.03 * k, 0, 0.55 - 0.72 * k), rx(-0.06)), ren[(i + j) % 4], isaret=k == 0)
            elif (i + j) % 2:
                koli(S, T, etiket=True)
            else:
                etiketli(S, T)
