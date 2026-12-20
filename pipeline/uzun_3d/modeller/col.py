"""Col ve ilk elektrik (2026-12-20): col arazisi (adacayi calilari, uzak sirtlar), tuglali deney binasi, telde dort ampul,
kucuk deney reaktoru kesiti, sivi metal borusu ve potasi. Bicimler temsilidir; belirli bir yapinin kopyasi degildir. Olcek: metre."""
import math
import numpy as np
from gercekci import *                                                  # noqa
import santral, cevre, birincil
from ova import _kopya

KUM = Mat(srgb((132, 114, 90)), 1.0, 0.0, pat="toprak", scale=0.10, cast=False)
CALI = [Mat(srgb(c), 1.0) for c in ((84, 92, 66), (98, 102, 74), (70, 80, 58))]
TUGLA = Mat(srgb((122, 84, 68)), 0.95, 0.0, pat="beton", scale=0.8)
CATI = Mat(srgb((92, 88, 84)), 0.95, 0.0, pat="beton", scale=0.4)
YOL = Mat(srgb((72, 70, 68)), 1.0, 0.0, pat="asfalt", scale=0.5)
PIRINC = Mat(srgb((176, 134, 66)), 0.42, 0.85, pat="fircali", scale=4.0)
BAKALIT = Mat(srgb((30, 26, 24)), 0.55)
CELIK = Mat(srgb((132, 138, 146)), 0.5, 0.75, pat="fircali", scale=2.0)
CIVA = Mat(srgb((222, 220, 214)), 0.24, 0.95, pat="su", scale=2.2)


def _yuk(x, z):
    r = np.hypot(x, z)
    k = np.clip((r - 70) / 260.0, 0, 1)
    k = k * k * (3 - 2 * k)
    return k * (cevre.fbm(x * 0.004 + 3, z * 0.004 + 9, 5) - 0.5) * 22.0


def _arazi():
    g = np.concatenate([np.linspace(-2600, -420, 30), np.linspace(-400, 400, 101), np.linspace(420, 2600, 30)])
    X, Z = np.meshgrid(g, g, indexing="ij")
    Y = _yuk(X, Z)
    P = np.stack([X, Y, Z], -1)
    dx, dz = np.gradient(Y, g, axis=0), np.gradient(Y, g, axis=1)
    N = np.stack([-dx, np.ones_like(Y), -dz], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V = np.concatenate([P, N], -1)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, c, b, a, d, c], 2).reshape(-1, 6).astype(np.float32)


def _calilar(k):
    rng = np.random.default_rng(40 + k)
    M, T = [], []
    while len(M) < 2600:
        r, a = 420 * math.sqrt(rng.uniform()), rng.uniform(0, 6.283)
        x, z = r * math.cos(a), r * math.sin(a)
        if (abs(x) < 36 and abs(z) < 24) or abs(z - 30) < 6.5 or (abs(x - 4) < 6 and 10 < z < 34):
            continue
        y = float(_yuk(np.array([x]), np.array([z]))[0])
        s = rng.uniform(0.35, 0.9)
        for q in range(3):
            o = rng.normal(0, 0.45, 2) * s
            M.append((s * rng.uniform(0.5, 0.9), s * rng.uniform(0.5, 0.85), s * rng.uniform(0.5, 0.9)))
            T.append((x + o[0], y + 0.25 * s, z + o[1]))
    return _kopya(m_sphere(7, 5), M, T)


def arazi(S):
    S.add(("col_yer", _arazi), np.eye(4), KUM)
    for k in range(3):
        S.add(("col_cali%d" % k, lambda k=k: _calilar(k)), np.eye(4), CALI[k])
    S.add(("col_dag", lambda: cevre.m_ridge(2500, 30, 300, 17, 360, 600)), np.eye(4), Mat(srgb((116, 98, 88)), 1.0, pat="toprak", scale=0.004, cast=False))
    S.add(BOX, TRS((0, 0.06, 30), s=(900, 0.16, 7)), YOL)
    S.add(BOX, TRS((4, 0.05, 20), s=(7, 0.14, 20)), YOL)


def bina(S, isik=0.0, direk=True):
    """tuglali deney binasi: yuksek salon + alcak kanat; pencereler isik (0..1) ile yanar."""
    santral.building(S, TRS((-7, 0, -4)), 20, 14, 18, TUGLA, CATI, windows=4, lit=1.0 * isik)
    santral.building(S, TRS((14, 0, -2)), 22, 7.5, 14, TUGLA, CATI, windows=6, lit=1.15 * isik)
    c = santral.CAM.but(emi=tuple(v * 0.9 * isik for v in (1.0, 0.8, 0.55)))
    for i in range(4):                                                  # yuksek salonun alt pencere sirasi
        S.add(BOX, TRS((-14.5 + 5 * i, 5.0, 5.06), s=(2.6, 2.4, 0.1)), c)
        S.add(BOX, TRS((-14.5 + 5 * i, 5.0, 5.13), s=(0.1, 2.4, 0.1)), CELIK)
        S.add(BOX, TRS((-14.5 + 5 * i, 3.7, 5.15), s=(2.9, 0.2, 0.25)), CATI)
    for z in (-9, -3, 2):
        S.add(BOX, TRS((-17.06, 9.5, z), s=(0.1, 2.4, 2.6)), c)
    S.add(BOX, TRS((5.2, 1.5, 5.1), s=(1.9, 3.0, 0.12)), Mat(srgb((70, 60, 52)), 0.8, pat="ahsap"))
    S.add(BOX, TRS((5.2, 3.3, 5.8), s=(3.0, 0.18, 1.6)), CATI)
    S.add(CYL, TRS((-12, 17.5, -8), s=(0.7, 7, 0.7)), CELIK)
    if isik > 0.02:
        S.light((4, 4.5, 10), 22.0, (1.0, 0.78, 0.5), 1.3 * isik)
        S.particle((5.2, 3.0, 6.4), 2.2, (1.0, 0.8, 0.5, 0.35 * isik), add=True)
    if direk:
        for i in range(7):
            x = -190 + 60 * i
            y = float(_yuk(np.array([float(x)]), np.array([42.0]))[0])
            S.add(CYL_LO, TRS((x, y + 4.5, 42), s=(0.16, 9, 0.16)), Mat(srgb((84, 66, 50)), 1.0, pat="ahsap"))
            S.add(BOX, TRS((x, y + 8.4, 42), s=(0.16, 0.18, 2.4)), Mat(srgb((84, 66, 50)), 1.0))
            if i < 6:
                y2 = float(_yuk(np.array([float(x + 60)]), np.array([42.0]))[0])
                for zz in (-1.0, 1.0):
                    p = [(60 * s, (y2 - y) * s - 4 * 1.1 * s * (1 - s), 0) for s in np.linspace(0, 1, 13)]
                    S.add(("col_tel%d" % i, lambda p=p: m_tube(np.array(p), 0.03, 5)), TRS((x, y + 8.55, 42 + zz)), BAKALIT)


# ------------------------------------------------------------------ ampuller
AMP_X = (-1.29, -0.43, 0.43, 1.29)
AMP_Y = -0.62


def _cam_prof():
    """E27 tipi armut ampul (birim ~ dm): y=0 duyun alti, asagi sarkar."""
    p = [(0.135, 0.0), (0.15, -0.06), (0.20, -0.16), (0.27, -0.27), (0.315, -0.38), (0.325, -0.47)]
    p += [(0.325 * math.cos(a), -0.47 - 0.325 * math.sin(a)) for a in np.linspace(0.15, math.pi / 2, 12)]
    return p


def _fil():
    n = 260
    s = np.linspace(0, 1, n)
    ang = math.pi * (0.15 + 0.70 * s)
    c = np.stack([-0.15 * np.cos(ang), -0.40 - 0.035 * np.sin(ang), 0.06 * np.sin(2 * ang)], 1)
    h = s * 2 * math.pi * 26
    return m_tube(c + np.stack([0 * h, 0.013 * np.cos(h), 0.013 * np.sin(h)], 1), 0.0042, 6)


def ampul(S, T, k=1.0):
    """k: 0 sonuk .. 1 yanik."""
    S.add(CYL, T @ TRS((0, 0.20, 0), s=(0.155, 0.24, 0.155)), BAKALIT)
    S.add(("am_pir", lambda: m_lathe([(0.115, 0.10)] + [(0.125 + 0.012 * math.cos(i * math.pi), 0.10 - 0.013 * i) for i in range(10)] + [(0.13, -0.03)], 40)), T, PIRINC)
    S.add(("am_fil", _fil), T, Mat(srgb((90, 80, 70)), 0.6, 0.5, emi=(5.0 * k, 2.6 * k, 0.8 * k), cast=False))
    for x in (-0.145, 0.145):
        S.add(CYL_LO, T @ align((x * 0.35, -0.02, 0), (x * 0.93, -0.40, 0), 0.0055), CELIK)
    S.add(("am_sap", lambda: m_lathe([(0.0, -0.20), (0.035, -0.19), (0.04, -0.10), (0.08, 0.0)], 24)), T, Mat(srgb((190, 200, 205)), 0.3, alpha=0.35, cast=False))
    S.add(("am_cam", lambda: m_lathe(_cam_prof(), 56)), T, Mat(srgb((214, 206, 186)), 0.12, 0.0, alpha=0.16 + 0.05 * k, emi=(0.13 * k, 0.085 * k, 0.035 * k), cast=False))
    if k > 0.01:
        p = (T @ np.array([0, -0.42, 0, 1.0]))[:3]
        S.light(tuple(p + np.array([0, 0, 0.1])), 5.0, (1.0, 0.72, 0.40), 0.75 * k)
        S.particle(tuple(p), 0.62, (1.0, 0.66, 0.30, 0.42 * k), add=True)
        S.particle(tuple(p), 1.7, (1.0, 0.60, 0.26, 0.13 * k), add=True)


def ampul_ortam(S):
    ic_mekan(S, warm=True)
    S.sky_zen, S.sky_hor, S.gnd = (0.10, 0.10, 0.11), (0.12, 0.11, 0.11), (0.05, 0.045, 0.04)
    S.sun_dir = norm((-0.4, 0.7, 0.6))
    S.sun_col = (0.55, 0.60, 0.72)
    S.shadow_box = ((0, -0.5, 0), 4.5)
    S.parca_maskesiz = True
    S.bloom, S.bloom_th = 0.45, 1.3


def ampuller(S, t, kk):
    """dort ampul telde asili; arkada tuglali duvar, kumanda kutusu ve kablo borulari."""
    S.add(BOX, TRS((0, 0, -2.6), s=(16, 12, 0.3)), TUGLA.but(col=srgb((92, 62, 52))))
    for j in range(34):                                                 # tugla derzleri
        S.add(BOX, TRS((0, -5.8 + 0.34 * j, -2.448), s=(16, 0.022, 0.012)), Mat(srgb((58, 46, 42)), 1.0))
    S.add(("am_derz", lambda: _kopya(m_box(), [(0.022, 0.34, 0.012)] * 680, [(-8 + 0.8 * i + (0.4 if j % 2 else 0), -5.63 + 0.34 * j, -2.448) for j in range(34) for i in range(20)])), np.eye(4), Mat(srgb((58, 46, 42)), 1.0))
    S.add(BOX, TRS((0, -3.7, 0), s=(16, 0.2, 6)), Mat(srgb((64, 62, 60)), 1.0, pat="beton", scale=0.6))
    S.add(BOX, TRS((0, -2.55, -1.9), s=(3.4, 2.1, 0.9)), Mat(srgb((72, 92, 88)), 0.8, 0.1, pat="boya", scale=1.0))        # olcu dolabi
    for i in range(3):
        c = (-1.05 + 1.05 * i, -2.2, -1.43)
        S.add(CYL, TRS(c, rx(math.pi / 2), (0.36, 0.06, 0.36)), BAKALIT)
        S.add(CYL, TRS((c[0], c[1], c[2] + 0.035), rx(math.pi / 2), (0.31, 0.02, 0.31)), Mat(srgb((206, 200, 180)), 0.8))
        a = 2.2 - 1.5 * sum(kk) / 4 + 0.05 * math.sin(t * 9 + i)
        S.add(BOX, TRS((c[0] + 0.11 * math.cos(a), c[1] - 0.06 + 0.11 * math.sin(a), c[2] + 0.05), rz(a), (0.24, 0.014, 0.01)), Mat(srgb((150, 30, 24)), 0.8))
        S.add(BOX, TRS((c[0], -3.0, c[2]), s=(0.12, 0.26, 0.10)), BAKALIT)
    S.add(CYL_LO, TRS((2.6, 0, -2.35), s=(0.07, 12, 0.07)), CELIK)
    yol = np.array([(x, 0.62 - 0.16 * (1 - (x / 3.4) ** 2) + 0.0, 0) for x in np.linspace(-3.4, 3.4, 40)])
    S.add(("am_tel", lambda: m_tube(yol, 0.028, 10)), np.eye(4), BAKALIT)
    for i, x in enumerate(AMP_X):
        y = 0.62 - 0.16 * (1 - (x / 3.4) ** 2)
        s = 0.02 * math.sin(t * 1.3 + i * 1.7)
        T = TRS((x, y, 0), rz(s))
        S.add(CYL_LO, T @ TRS((0, -0.14, 0), s=(0.02, 0.28, 0.02)), BAKALIT)
        ampul(S, T @ TRS((0, -0.58, 0), s=1.15), kk[i])


# ------------------------------------------------------------------ kucuk deney reaktoru (kesit)
def reaktor(S, t, guc=1.0, akis=1.0):
    """kesik celik kap icinde ince yakit cubugu demeti; sivi metal asagidan yukari akar."""
    pr = [(1.55, -2.6), (1.75, -2.4), (1.75, 2.5), (1.55, 2.7)]
    S.add(("cr_kap", lambda: birincil.m_kabuk(pr, 0.16, 0.74 * math.pi, 2.04 * math.pi, 72)), TRS((0, 0, 0)), CELIK)
    S.add(CYL, TRS((0, -2.7, 0), s=(1.75, 0.3, 1.75)), CELIK)
    S.add(CYL, TRS((0, 2.85, 0), s=(2.0, 0.35, 2.0)), CELIK)
    for k in range(16):
        a = k * math.pi / 8
        S.add(CYL_LO, TRS((1.83 * math.cos(a), 3.08, 1.83 * math.sin(a)), s=(0.07, 0.2, 0.07)), CATI)
    P = [(0.19 * (i + 0.5 * (j % 2)), 0.165 * j) for i in range(-6, 7) for j in range(-6, 7)]
    P = [p for p in P if math.hypot(*p) < 0.98]
    S.add(("cr_cub", lambda: _kopya(m_cyl(14), [(0.062, 3.4, 0.062)] * len(P), [(x, -0.1, z) for x, z in P])), np.eye(4),
          Mat(srgb((150, 120, 96)), 0.55, 0.5, emi=(0.55 * guc, 0.15 * guc, 0.03 * guc)))
    for y in (-1.5, 0, 1.5):
        S.add(("cr_izg", lambda: m_torus(1.08, 0.05, 64, 10)), TRS((0, y, 0)), CELIK)
    for x, y in ((-3.0, -1.9), (-3.0, 2.0)):
        S.add(CYL, TRS((x, y, 0), rz(math.pi / 2), (0.36, 2.7, 0.36)), CELIK)
        S.add(("cr_fl", lambda: m_torus(0.42, 0.08, 40, 10)), TRS((x + 0.5, y, 0), rz(math.pi / 2)), CELIK)
    rng = np.random.default_rng(6)
    for k in range(70):
        a, r, f0 = rng.uniform(0, 6.283), rng.uniform(1.02, 1.5), rng.uniform()
        y = -2.4 + 4.8 * ((f0 + t * 0.28 * akis) % 1.0)
        s = rng.uniform(0.035, 0.075)
        S.add(SPH_LO, TRS((r * math.cos(a), y, r * math.sin(a)), s=(s, s * 1.7, s)), CIVA)
    S.light((0.4, 0.2, 2.0), 5.0, (1.0, 0.45, 0.16), 1.1 * guc)
    S.particle((0, 0, 0.6), 2.6, (1.0, 0.40, 0.12, 0.15 * guc), add=True)


# ------------------------------------------------------------------ sivi metal
def metal_boru(S, t):
    """on yuzu acik celik boru icinde akan gumus rengi sivi metal."""
    S.add(("mb_kab", lambda: birincil.m_kabuk([(1.15, -6), (1.15, 6)], 0.14, 0.60 * math.pi, 1.85 * math.pi, 72)), TRS((0, 0, 0), rz(math.pi / 2)), CELIK)
    for x in (-3.4, 3.4):
        S.add(("mb_fl", lambda: birincil.m_kabuk([(1.45, -0.16), (1.45, 0.16)], 0.32, 0.60 * math.pi, 1.85 * math.pi, 72)), TRS((x, 0, 0), rz(math.pi / 2)), CATI)
    S.add(CYL, TRS((0, -0.02, 0), rz(math.pi / 2), (0.98, 12, 0.98)), CIVA)
    rng = np.random.default_rng(14)
    for k in range(60):                                                 # yuzeyde akan kabariklar
        a, f0, s = rng.uniform(-0.2, 1.75), rng.uniform(), rng.uniform(0.08, 0.2)
        x = -6 + 12 * ((f0 + t * rng.uniform(0.16, 0.22)) % 1.0)
        S.add(SPH, TRS((x, 0.95 * math.sin(a), 0.95 * math.cos(a)), rx(-a), (s * 3.2, s, 0.06)), CIVA)


def pota(S, t):
    """celik potaya dokulen sivi metal: ip gibi akis, halkali yuzey."""
    S.add(("pt", lambda: m_lathe([(0.0, -1.2), (1.2, -1.2), (1.5, 0.5), (1.6, 0.5), (1.6, 0.6), (1.42, 0.6), (1.12, -1.05), (0, -1.05)], 72)), np.eye(4), CELIK)
    S.add(CYL, TRS((0, 0.02, 0), s=(1.36, 0.06, 1.36)), CIVA)
    for k in range(5):
        f = (t * 0.55 + k / 5) % 1.0
        S.add(("pt_h%d" % k, lambda: m_torus(1.0, 0.03, 72, 8)), TRS((0, 0.05, 0), s=(0.14 + 1.15 * f, 0.9 * (1 - f), 0.14 + 1.15 * f)), CIVA)
    S.add(("pt_ak", lambda: m_lathe([(0.20, 0.0), (0.12, 0.10), (0.085, 0.5), (0.09, 1.4), (0.12, 2.6), (0.14, 3.2)], 32)), TRS((0, 0.04, 0), ry(t * 2)), CIVA)
    S.add(CYL, TRS((0, 3.6, 0), s=(0.24, 1.0, 0.24)), CELIK)
    S.add(CYL, TRS((-1.6, 4.0, 0), rz(math.pi / 2), (0.24, 3.4, 0.24)), CELIK)
    S.add(SPH, TRS((0, 4.0, 0), s=0.26), CELIK)
