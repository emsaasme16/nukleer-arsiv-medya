"""Uranyumlu cam (2026-12-20): oluklu kadeh / kase / vazo / surahi, morotesi el lambasi, antika dolabi, cam ustasi atolyesi,
camin icindeki atomlar, kirik cam, karanlikta parlayan rakamli eski masa saati. Bicimler temsilidir, marka yoktur.
Masa sahneleri birimsizdir (kadeh boyu 2,2); atolye metredir.
    kadeh(S,T,uv) kase vazo surahi ; lamba(S,T,k) ; ortam(S,gun) oda(S) ; dolap(S,uv) ; atolye(S,t) ; kafes(S) ; saat(S,T,k,..)
"""
import math
import numpy as np
from gercekci import *                                                  # noqa
import doz

AHSAP = Mat(srgb((126, 84, 50)), 0.9, 0.0, pat="ahsap", scale=1.3)
AHSAP_K = Mat(srgb((84, 54, 34)), 0.9, 0.0, pat="ahsap", scale=1.0)
DUVAR = Mat(srgb((92, 104, 104)), 0.97, 0.0, pat="beton", scale=0.25)
KARA = Mat(srgb((30, 30, 34)), 0.6)
PIRINC = Mat(srgb((178, 136, 66)), 0.42, 0.85)
TUGLA = Mat(srgb((112, 86, 74)), 0.97, 0.0, pat="beton", scale=1.0)
GUN, UVR = np.array(srgb((206, 218, 128))), np.array((0.16, 0.95, 0.16))


def _oluklu(prof, n=16, der=0.05, seg=336, y0=-9.0, y1=99.0):
    """dikey oluklu donel yuzey; oluk yalniz y0..y1 arasinda (yumusak gecis)."""
    P = np.array(prof, float)
    a = np.linspace(-math.pi, math.pi, seg + 1)                         # once arka (z<0) sonra on yari cizilir: saydam sira dogru (kamera +z)
    k = np.clip((P[:, 1] - y0) / 0.12, 0, 1) * np.clip((y1 - P[:, 1]) / 0.12, 0, 1)
    m = 1 - der * k[:, None] * (0.5 - 0.5 * np.cos(n * a))[None, :]
    R = P[:, 0][:, None] * m
    X = np.stack([R * np.cos(a), np.repeat(P[:, 1][:, None], seg + 1, 1), R * np.sin(a)], -1)
    du = np.gradient(X, axis=0)
    dv = (np.roll(X[:, :-1], -1, 1) - np.roll(X[:, :-1], 1, 1))
    dv = np.concatenate([dv, dv[:, :1]], 1)
    N = np.cross(du, dv)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    V = np.concatenate([X, N], -1)
    a_, b_, c_, d_ = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]
    return np.stack([a_, c_, b_, a_, d_, c_], 2).transpose(1, 0, 2, 3).reshape(-1, 6).astype(np.float32)


def _yum(p, n=90):
    """kaba profil noktalarini Catmull-Rom ile yumusatir."""
    p = np.array(p, float)
    out = []
    for q in np.linspace(0, len(p) - 1.0001, n):
        i = int(q); f = q - i
        a, b, c, d = (p[min(max(j, 0), len(p) - 1)] for j in (i - 1, i, i + 1, i + 2))
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return out


def cam(uv=0.0, a=0.0):
    c = GUN * (1 - 0.5 * uv) + UVR * 0.5 * uv
    return Mat(tuple(c), 0.16, 0.0, emi=tuple(UVR * 0.62 * uv), alpha=0.36 + 0.34 * uv + a, cast=True)


def _parca(S, T, ad, dis, ic, n, der, uv, y0, y1):
    m = cam(uv)
    S.add(("ub_%s_ic" % ad, lambda: _oluklu(_yum(ic), 1, 0.0, 144)), T, m.but(alpha=0.22 + 0.26 * uv))
    S.add(("ub_%s_dis" % ad, lambda: _oluklu(_yum(dis, 170), n, der, y0=y0, y1=y1)), T, m)


def kadeh(S, T, uv=0.0):
    _parca(S, T, "kadeh", [(0, 0.0), (0.60, 0.0), (0.64, 0.05), (0.42, 0.13), (0.15, 0.26), (0.12, 0.50), (0.20, 0.62), (0.13, 0.74), (0.36, 0.92), (0.60, 1.20), (0.67, 1.60), (0.70, 2.16), (0.69, 2.20), (0.65, 2.20)],
           [(0, 0.98), (0.32, 1.02), (0.54, 1.26), (0.61, 1.62), (0.645, 2.19)], 14, 0.075, uv, 0.80, 2.02)


def vazo(S, T, uv=0.0):
    _parca(S, T, "vazo", [(0, 0.0), (0.46, 0.0), (0.50, 0.08), (0.62, 0.5), (0.72, 1.0), (0.60, 1.55), (0.34, 1.95), (0.30, 2.2), (0.50, 2.55), (0.48, 2.58)],
           [(0, 0.12), (0.40, 0.12), (0.64, 1.0), (0.28, 2.0), (0.26, 2.2), (0.46, 2.56)], 18, 0.06, uv, 0.12, 1.8)


def kase(S, T, uv=0.0):
    _parca(S, T, "kase", [(0, 0.0), (0.42, 0.0), (0.46, 0.06), (0.36, 0.16), (0.62, 0.34), (0.95, 0.66), (1.06, 1.0), (1.04, 1.03)],
           [(0, 0.24), (0.40, 0.28), (0.86, 0.66), (1.0, 1.02)], 24, 0.06, uv, 0.2, 0.92)


def surahi(S, T, uv=0.0):
    _parca(S, T, "surahi", [(0, 0.0), (0.56, 0.0), (0.62, 0.06), (0.72, 0.6), (0.64, 1.2), (0.40, 1.8), (0.36, 2.1), (0.48, 2.5), (0.46, 2.52)],
           [(0, 0.1), (0.52, 0.1), (0.64, 0.6), (0.34, 1.8), (0.32, 2.1), (0.44, 2.5)], 16, 0.06, uv, 0.12, 1.6)
    S.add(("ub_kulp", lambda: m_tube([(0.40 + 0.62 * math.sin(a) ** 0.8, 1.45 + 0.85 * math.cos(a), 0) for a in np.linspace(0.06, math.pi - 0.06, 40)], 0.06, 12)), T, cam(uv).but(alpha=1.0))


def lamba(S, T, k=1.0):
    """morotesi el lambasi: siyah uzun govde, altinda mor tup. Yerel eksen: x boyunca, isik -y yonune."""
    S.add(BOX, T @ TRS((0, 0.10, 0), s=(1.7, 0.20, 0.36)), KARA)
    S.add(BOX, T @ TRS((0, 0.02, 0.17), s=(1.7, 0.16, 0.03)), KARA)
    S.add(BOX, T @ TRS((0, 0.02, -0.17), s=(1.7, 0.16, 0.03)), KARA)
    S.add(CYL, T @ TRS((0, -0.01, 0), rz(math.pi / 2), (0.07, 1.5, 0.07)), Mat((0.16, 0.10, 0.24), 0.4, emi=(0.42 * k, 0.16 * k, 1.15 * k), cast=False))
    S.add(CYL, T @ TRS((-1.15, 0.10, 0), rz(math.pi / 2), (0.10, 0.65, 0.10)), KARA)
    S.add(BOX, T @ TRS((-0.95, 0.215, 0), s=(0.16, 0.04, 0.10)), Mat(srgb((170, 60, 50)), 0.6))
    if k > 0.01:
        c = (T @ np.array([0, -0.25, 0, 1.0]))[:3]
        S.light(tuple(c), 5.5, (0.42, 0.16, 1.0), 1.5 * k)


def ortam(S, gun=1.0, kutu=((0, 1.2, 0), 5.0)):
    """gun=1: yumusak gunduz odasi; gun=0: karanlik oda."""
    g = max(0.0, min(1.0, gun))
    ic_mekan(S)
    S.bg = (0.006, 0.007, 0.012)
    S.sun_dir = norm((-0.5, 0.75, 0.62))
    S.sun_col = tuple(np.array((1.35, 1.22, 1.02)) * (0.03 + 0.97 * g))
    S.amb, S.env, S.exposure = 0.30 + 0.60 * g, 0.18 + 0.36 * g, 1.0
    S.sky_zen, S.sky_hor = tuple(np.array((0.05, 0.055, 0.085)) * (1 - g) + np.array((0.19, 0.185, 0.17)) * g), tuple(np.array((0.06, 0.065, 0.10)) * (1 - g) + np.array((0.22, 0.21, 0.19)) * g)
    S.gnd = tuple(np.array((0.03, 0.03, 0.04)) * (1 - g) + np.array((0.09, 0.07, 0.05)) * g)
    S.shadow, S.shadow_box = True, kutu
    S.bloom, S.bloom_th, S.ssao, S.ssao_r = 0.40, 1.1, 0.5, 0.2


def oda(S):
    S.add(BOX, TRS((0, -0.12, 0.4), s=(16, 0.24, 6.4)), AHSAP)
    S.add(BOX, TRS((0, 5, -5.2), s=(60, 24, 0.2)), DUVAR)
    S.add(BOX, TRS((0, 0.2, -5.05), s=(60, 3.2, 0.12)), AHSAP_K)
    S.add(BOX, TRS((0, 1.86, -4.98), s=(60, 0.14, 0.2)), AHSAP_K)
    for i in range(-5, 6):
        S.add(BOX, TRS((i * 2.4, 0.5, -4.97), s=(1.9, 2.1, 0.05)), AHSAP_K.but(rough=0.95))
    S.add(BOX, TRS((0, 6.4, -5.0), s=(3.2, 2.4, 0.10)), AHSAP_K)                        # cerceve
    S.add(BOX, TRS((0, 6.4, -4.93), s=(2.8, 2.0, 0.04)), Mat(srgb((84, 100, 108)), 0.95, pat="kagit"))


def dolap(S, uv=0.0, kat=4):
    """antika dolabi: raflarda uranyumlu cam parcalar."""
    S.add(BOX, TRS((0, 5.2, -1.15), s=(10.4, 14.6, 0.2)), AHSAP_K)
    for x in (-5.2, 5.2):
        S.add(BOX, TRS((x, 5.2, 0), s=(0.25, 14.6, 2.4)), AHSAP)
    tur = (kadeh, kase, vazo, surahi)
    for j in range(kat):
        y = -0.6 + 3.5 * j
        S.add(BOX, TRS((0, y - 0.09, 0), s=(10.2, 0.18, 2.3)), AHSAP)
        S.add(BOX, TRS((0, y - 0.09, 1.17), s=(10.2, 0.24, 0.07)), AHSAP_K)
        for i in range(5):
            tur[(i + 3 * j) % 4](S, TRS((-4.0 + 2.0 * i, y, 0.12 + 0.1 * ((i + j) % 3))), uv)


def ocak(S, t):
    S.add(("ub_kubbe", lambda: m_lathe([(1.25, 0), (1.25, 1.3), (1.12, 1.75), (0.75, 2.15), (0.32, 2.35), (0.30, 4.4)], 64)), TRS((0, 0, 0)), TUGLA)
    for y in (0.35, 0.8, 1.45):
        S.add(("ub_kus", lambda: m_torus(1.26, 0.035, 72, 8)), TRS((0, y, 0)), Mat(srgb((70, 66, 62)), 0.6, 0.6))
    f = 1 + 0.05 * math.sin(t * 7) + 0.04 * math.sin(t * 11.3)
    S.add(CYL, TRS((0.72, 1.18, 0.98), ry(math.radians(36)) @ rx(math.pi / 2), (0.34, 0.32, 0.34)), Mat((0.9, 0.4, 0.1), 0.9, emi=(0.95 * f, 0.26 * f, 0.03 * f), cast=False))
    S.add(("ub_agiz", lambda: m_torus(0.37, 0.07, 48, 12)), TRS((0.78, 1.18, 1.06), ry(math.radians(36)) @ rx(math.pi / 2)), Mat(srgb((104, 62, 46)), 0.95))
    S.light((1.3, 1.3, 1.8), 4.6, (1.0, 0.58, 0.30), 1.2 * f)


def fici(S, T, sic=1.0, r=0.17):
    """borunun ucundaki erimis cam (yesilimsi turuncu kor)."""
    S.add(SPH, T @ TRS(s=(r, r * 0.95, r * 1.25)), Mat((0.8, 0.36, 0.10), 0.22, emi=(0.72 * sic, 0.24 * sic, 0.03 * sic), cast=False))


def atolye(S, t, sisme=0.0):
    ic_mekan(S)
    S.sun_dir, S.sun_col = norm((-0.4, 0.8, 0.5)), (0.75, 0.70, 0.62)
    S.amb, S.env, S.exposure, S.ssao = 0.85, 0.4, 1.0, 0.0
    S.shadow, S.shadow_box = True, ((0.8, 1.2, 1.0), 4.5)
    S.bloom, S.bloom_th = 0.45, 1.2
    S.add(BOX, TRS((0, -0.05, 0), s=(30, 0.1, 30)), Mat(srgb((96, 86, 76)), 0.97, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 3, -3.2), s=(30, 8, 0.3)), TUGLA)
    S.add(BOX, TRS((-4.2, 3, 2), s=(0.3, 8, 20)), TUGLA)
    for j in range(22):
        S.add(BOX, TRS((0, 0.15 + 0.26 * j, -3.04), s=(30, 0.02, 0.02)), Mat(srgb((92, 60, 46)), 0.97))
        for i in range(-12, 13):
            S.add(BOX, TRS((i * 0.62 + 0.31 * (j % 2), 0.28 + 0.26 * j, -3.04), s=(0.02, 0.24, 0.02)), Mat(srgb((92, 60, 46)), 0.97))
    ocak(S, t)
    for k, y in enumerate((1.15, 1.75, 2.35)):                                        # raf ve bitmis parcalar
        S.add(BOX, TRS((2.9, y, -2.85), s=(2.6, 0.06, 0.42)), AHSAP)
        for i in range(6):
            (kadeh, vazo, surahi)[(i + k) % 3](S, TRS((1.85 + 0.42 * i, y + 0.03, -2.85), s=0.155), 0.0)
    S.add(BOX, TRS((2.9, 0.42, 0.2), s=(0.9, 0.07, 0.45)), AHSAP)                      # tezgah
    for x in (2.5, 3.3):
        for z in (0.03, 0.37):
            S.add(BOX, TRS((x, 0.2, z), s=(0.06, 0.4, 0.06)), AHSAP_K)


def usta(S, x, z, yaw, t, sisme):
    """cam ustasi: uzun boruyu agzinda tutar, ucunda erimis cam sisar."""
    T = TRS((x, 0, z), ry(yaw))
    doz.insan(S, T, ust=srgb((196, 186, 166)), alt=srgb((62, 58, 62)), sac=(0.14, 0.08, 0.04), eller=((-0.05, 1.45, 0.38), (0.06, 1.33, 0.66)))
    S.add(BOX, T @ TRS((0, 1.0, 0.135), s=(0.30, 0.72, 0.03)), Mat(srgb((112, 70, 44)), 0.9))
    a, b = np.array((0.0, 1.615, 0.11)), np.array((0.0, 1.10, 1.45))
    S.add(CYL, T @ align(a, b, 0.016), Mat(srgb((150, 150, 152)), 0.45, 0.8))
    r = 0.07 + 0.11 * sisme
    c = b + norm(b - a) * r * 1.0
    fici(S, T @ TRS(tuple(c), rx(0.37) @ rz(t * 2.0)), 1.0 - 0.25 * sisme, r)
    q = (T @ np.array([*c, 1.0]))[:3]
    S.light(tuple(q + np.array([0, 0.1, 0.25])), 1.6, (1.0, 0.5, 0.2), 0.6)


def _ag(seed=9):
    rng = np.random.default_rng(seed)
    P = np.array([(x, y, z) for x in range(-5, 6) for y in range(-6, 7) for z in range(-3, 1)], float) * 2.3
    P[:, 0] += 1.15 * ((P[:, 1] / 2.3) % 2)
    P += rng.normal(0, 0.42, P.shape)
    P = P[np.linalg.norm(P, axis=1) > 2.2]
    B = []
    for i in range(len(P)):
        d = np.linalg.norm(P - P[i], axis=1)
        for j in np.argsort(d)[1:4]:
            if j > i and d[j] < 3.1:
                B.append((i, int(j)))
    return P, B


_AG = None


def kafes(S, t, par=0.0):
    """camin icindeki duzensiz ag: silisyum (gri) oksijen (kirmizimsi), ortada tek uranyum atomu (yesil)."""
    global _AG
    _AG = _AG or _ag()
    P, B = _AG
    SI, OK = Mat(srgb((120, 130, 150)), 0.5), Mat(srgb((170, 84, 74)), 0.5)
    for i, p in enumerate(P):
        q = p + 0.05 * np.array([math.sin(t * 2 + i), math.cos(t * 2.3 + i * 1.7), math.sin(t * 1.7 + i * 2.1)])
        S.add(SPH, TRS(tuple(q), s=0.52 if i % 3 == 0 else 0.36), SI if i % 3 == 0 else OK)
    for i, j in B:
        S.add(CYL_LO, align(P[i], P[j], 0.09), Mat(srgb((84, 90, 104)), 0.7))
    S.add(SPH, TRS((0, 0, 0), s=1.35 * (1 + 0.04 * par)), Mat(srgb((96, 150, 70)), 0.45, emi=tuple(UVR * 0.75 * par)))
    if par > 0.01:
        S.particle((0, 0, 0.4), 7.0, (0.2, 1.0, 0.25, 0.42 * par), add=True)


def paket(S, key, p, yon, boy, mat, r=0.13, gen=0.62, L=6.5):
    """gauss zarfli kisa dalga paketi; p merkez, yon duzlem acisi."""
    def m():
        x = np.linspace(-L / 2, L / 2, 260)
        return m_tube([(a, gen * math.exp(-(a / (L * 0.24)) ** 2) * math.sin(2 * math.pi * a / boy), 0) for a in x], r, 10)
    S.add(("ub_pk_" + key, m), TRS(tuple(p), rz(yon)), mat)


def _kirik(seed, n=7):
    """kalin cam kirigi: duzensiz cokgen prizma."""
    rng = np.random.default_rng(seed)
    a = np.sort(rng.uniform(0, 2 * math.pi, n))
    r = rng.uniform(0.45, 1.0, n)
    U = np.stack([r * np.cos(a), np.full(n, 0.09), r * np.sin(a)], 1)
    D = U * np.array([1.04, -1, 1.04])
    T = []
    def ucgen(a, b, c, o):
        m = np.cross(b - a, c - a); m /= np.linalg.norm(m) + 1e-9
        if np.dot(m, (a + b + c) / 3 - o) < 0:
            m = -m; b, c = c, b
        for p in (a, b, c):
            T.append((*p, *m))
    o = np.zeros(3)
    for i in range(n):
        j = (i + 1) % n
        ucgen(np.array([0, 0.09, 0]), U[i], U[j], o); ucgen(np.array([0, -0.09, 0]), D[i], D[j], o)
        ucgen(U[i], U[j], D[i], o); ucgen(U[j], D[j], D[i], o)
    return np.array(T, np.float32)


def kiriklar(S, uv=0.0, n=24, dus=1.0):
    rng = np.random.default_rng(21)
    m = cam(uv, 0.12)
    for i in range(n):
        a, d = rng.uniform(0, 2 * math.pi), 0.5 + 1.7 * rng.uniform() ** 0.7
        s = rng.uniform(0.07, 0.30) if i % 4 else 0.36
        y = 0.06 + 0.02 * s
        S.add(("ub_kr%d" % (i % 8), lambda i=i: _kirik(i % 8)), TRS((d * math.cos(a), y, d * math.sin(a) * 0.8 + 0.3), ry(a * 3) @ rx(rng.uniform(-0.25, 0.25)), (s, s * 0.7, s)), m)
    for i in range(260):                                                             # toz
        a, d = rng.uniform(0, 2 * math.pi), 0.3 + 2.3 * rng.uniform() ** 0.8
        s = rng.uniform(0.010, 0.034)
        S.add(("ub_kr%d" % (i % 8), lambda i=i: _kirik(i % 8)), TRS((d * math.cos(a), 0.008, d * math.sin(a) * 0.8 + 0.3), ry(i), (s, s * 1.2, s)), m.but(alpha=0.85))


_RK = {"1": [[(-0.2, 0.6), (0.1, 1.0), (0.1, 0.0)]],
       "2": [[(-0.3, 0.75), (-0.2, 0.95), (0.05, 1.0), (0.28, 0.85), (0.28, 0.62), (-0.32, 0.0), (0.34, 0.0)]],
       "3": [[(-0.3, 0.88), (0.0, 1.0), (0.28, 0.85), (0.24, 0.62), (-0.05, 0.53), (0.28, 0.42), (0.3, 0.16), (0.0, 0.0), (-0.32, 0.12)]],
       "4": [[(0.16, 0.0), (0.16, 1.0), (-0.34, 0.3), (0.34, 0.3)]],
       "5": [[(0.28, 1.0), (-0.24, 1.0), (-0.28, 0.55), (0.02, 0.63), (0.3, 0.45), (0.28, 0.14), (0.0, 0.0), (-0.3, 0.1)]],
       "6": [[(0.24, 0.95), (-0.05, 0.95), (-0.3, 0.6), (-0.3, 0.2), (0.0, 0.0), (0.3, 0.18), (0.28, 0.44), (0.0, 0.56), (-0.28, 0.4)]],
       "7": [[(-0.32, 1.0), (0.32, 1.0), (-0.06, 0.0)]],
       "8": [[(0.0, 0.53), (-0.27, 0.68), (-0.2, 0.95), (0.0, 1.0), (0.2, 0.95), (0.27, 0.68), (0.0, 0.53), (-0.3, 0.36), (-0.24, 0.06), (0.0, 0.0), (0.24, 0.06), (0.3, 0.36), (0.0, 0.53)]],
       "9": [[(-0.24, 0.05), (0.05, 0.05), (0.3, 0.4), (0.3, 0.8), (0.0, 1.0), (-0.3, 0.82), (-0.28, 0.56), (0.0, 0.44), (0.28, 0.6)]],
       "0": [[(0.0, 1.0), (-0.28, 0.85), (-0.31, 0.5), (-0.28, 0.15), (0.0, 0.0), (0.28, 0.15), (0.31, 0.5), (0.28, 0.85), (0.0, 1.0)]]}
_DUZ = set("147")


def _rakam(c):
    out = []
    for yol in _RK[c]:
        q = np.array(yol, float)
        if c in _DUZ:
            P = np.concatenate([np.linspace(q[i], q[i + 1], 14) for i in range(len(q) - 1)])
        else:
            P = np.array(_yum(q, 90))
        v = m_tube(np.c_[P, np.zeros(len(P))], 0.075, 10)
        out.append(v)
        uc = m_sphere(14, 8).copy()
        for e in (P[0], P[-1]):
            w = uc.copy(); w[:, :3] = w[:, :3] * 0.075 + np.array([e[0], e[1], 0]); out.append(w)
    return np.concatenate(out).astype(np.float32)


def saat(S, T, k=1.0, saat_=10, dk=9, sn=0.0):
    """ayakli eski masa saati (yaricap 1): rakamlar ve ibreler karanlikta kendiliginden isir (k)."""
    par = lambda m: Mat(srgb((150, 168, 120)), 0.8, emi=(0.20 * k * m, 0.72 * k * m, 0.26 * k * m))
    S.add(("ub_sk", lambda: m_lathe([(0, -0.34), (0.80, -0.34), (1.08, -0.20), (1.14, 0.05), (1.10, 0.17), (1.00, 0.17), (0.98, 0.06), (0, 0.06)], 96)), T @ TRS(R=rx(math.pi / 2)), PIRINC)
    S.add(CYL, T @ TRS((0, 0, 0.066), rx(math.pi / 2), (0.98, 0.012, 0.98)), Mat(srgb((26, 27, 30)), 0.9))
    for i in range(60):
        a = i * math.pi / 30
        S.add(BOX, T @ TRS((math.sin(a) * 0.93, math.cos(a) * 0.93, 0.077), rz(-a), (0.030 if i % 5 == 0 else 0.010, 0.045, 0.008)), par(0.8 if i % 5 == 0 else 0.35))
    for h in range(1, 13):
        a = h * math.pi / 6
        x, y = math.sin(a) * 0.73, math.cos(a) * 0.73
        s = str(h)
        for j, c in enumerate(s):
            S.add(("ub_rk" + c, lambda c=c: _rakam(c)), T @ TRS((x + (j - (len(s) - 1) / 2) * 0.135, y - 0.105, 0.080), s=(0.20, 0.21, 0.13)), par(1.0))

    def ibre(a, L, w, z, m):
        S.add(BOX, T @ TRS((0, 0, z), rz(-a)) @ TRS((0, L / 2 - 0.08, 0), s=(w, L, 0.012)), PIRINC)
        S.add(BOX, T @ TRS((0, 0, z + 0.010), rz(-a)) @ TRS((0, L * 0.55, 0), s=(w * 0.55, L * 0.55, 0.008)), m)
    ibre(2 * math.pi * ((saat_ % 12) + dk / 60) / 12, 0.50, 0.075, 0.10, par(1.0))
    ibre(2 * math.pi * dk / 60, 0.76, 0.055, 0.125, par(1.0))
    S.add(BOX, T @ TRS((0, 0, 0.15), rz(-2 * math.pi * sn / 60)) @ TRS((0, 0.32, 0), s=(0.012, 0.95, 0.008)), PIRINC)
    S.add(CYL, T @ TRS((0, 0, 0.13), rx(math.pi / 2), (0.05, 0.08, 0.05)), PIRINC)
    for s in (-1, 1):                                                                # ayaklar ve ziller
        S.add(CYL, T @ align(np.array((0.62 * s, -0.85, -0.1)), np.array((0.86 * s, -1.28, 0.05)), 0.06), PIRINC)
        S.add(SPH, T @ TRS((0.86 * s, -1.28, 0.05), s=0.09), PIRINC)
        S.add(("ub_zil", lambda: m_lathe([(0.40, 0), (0.38, 0.14), (0.24, 0.27), (0, 0.32)], 48)), T @ TRS((0.48 * s, 1.07, -0.1), rz(-0.42 * s)), PIRINC)
    S.add(("ub_tut", lambda: m_tube([(0.42 * math.cos(a), 0.42 * math.sin(a), 0) for a in np.linspace(0, math.pi, 30)], 0.04, 10)), T @ TRS((0, 1.28, -0.1)), PIRINC)
