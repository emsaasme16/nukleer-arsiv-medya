"""Ortak modeller 4: basamaklar, eriyen yakit, evler, muz, kongre binasi, kapsul, fuze, hucre, kalabalik (2026-12-25). Olculer temsili."""
from maket3 import *
import render_radon_3d as rd
TUGLA_M = Mat(srgb((158, 74, 52)), 0.92)
DERZ = Mat(srgb((206, 196, 180)), 0.95)
TAHTA = Mat(srgb((176, 126, 78)), 0.85)
KIRMIZI_M = r((214, 60, 46), 0.35)
KADEME = [((76, 158, 92), "1"), ((212, 170, 44), "2"), ((222, 118, 36), "3"), ((204, 48, 40), "4")]


def basamak(u, t, e0, e1, g0, yan, fov=46, dur=3.0):
    """dort basamak; yan: 1-4 parlayan basamak, 0: sirayla hepsi."""
    S = hol(4.0)
    for i, (c, n) in enumerate(KADEME):
        h = 0.42 * (i + 1)
        x = -1.38 + 0.92 * i
        if yan:
            a = (0.22 + 0.12 * math.sin(t * 5)) if i + 1 == yan else 0.02
        else:
            a = 0.16 * sm(clamp01((u + 0.5 - i * 0.28) / 0.4)) + 0.05
        k = 1.0 if (not yan or i + 1 == yan) else 0.42
        S.add(BOX, TRS((x, -1.2 + h / 2, 0), s=(0.90, h, 1.5)), r(tuple(int(v * k) for v in c), a))
        L.yazi(S, TRS((x, -1.2 + h - 0.22, 0.765)), n, 0.34, L.KREM, font=XB)
    i = (yan or 1) - 1
    if yan:
        h = 0.42 * (i + 1)
        q = clamp01(u / 0.5)
        doz.insan(S, TRS((-1.38 + 0.92 * i, -1.2 + h + 0.25 * (1 - sm(q)), 0.05), ry(0.25), 0.62), ust=srgb((40, 84, 140)), alt=srgb((44, 50, 66)), uzun_kol=True)
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=dur), t)


def erime(u, t, e0, e1, g0, k0=0.25, k1=1.0, fov=44):
    """yakit cubuklari kizarir, ust kisimlari erir, damlar (temsili kesit)."""
    S = hol(3.2)
    S.shadow = False; S.saydam_maskesiz = True
    k = k0 + (k1 - k0) * sm(clamp01(u / 2.4))
    S.add(CYL, TRS((0, -1.10, 0), s=(1.7, 0.20, 1.2)), L.CEL)
    S.add(("m4_kab", lambda: m_lathe([(1.36, 0.0), (1.36, 2.5), (1.42, 2.5), (1.42, 0.0)], 96)), TRS((0, -1.0, 0)), CAMM.but(alpha=0.09))
    rng = np.random.default_rng(4)
    for i in range(7):
        for j in range(3):
            x, z = -0.93 + 0.31 * i, -0.42 + 0.42 * j
            m = clamp01(1 - (x * x + z * z) / 1.5)
            kk = clamp01(k * (0.55 + 0.7 * m))
            h = 2.1 * (1 - 0.42 * kk * (0.6 + 0.4 * rng.uniform()))
            c = tuple(int(a + (b - a) * kk) for a, b in zip((112, 120, 132), (214, 62, 14)))
            S.add(CYL, align((x, -1.0, z), (x + 0.10 * kk * math.sin(i * 2.1 + j), -1.0 + h, z), 0.085), r(c, 0.42 * kk))
            if kk > 0.35:
                S.add(SPH, TRS((x + 0.10 * kk * math.sin(i * 2.1 + j), -1.0 + h, z), s=(0.12, 0.09 + 0.03 * math.sin(t * 3 + i), 0.12)), r((255, 128, 26), 0.75))
                f = (t * 0.55 + rng.uniform()) % 1.0
                S.add(SPH, TRS((x + 0.12, -1.0 + (h - 0.1) * (1 - f * f), z + 0.09), s=(0.036, 0.055, 0.036)), r((255, 150, 40), 0.9))
    S.add(SPH, TRS((0, -0.98, 0), s=(1.15 * k, 0.17 * k, 0.75 * k)), r((236, 84, 18), 0.6))
    S.light((0, 0.0, 0.9), 1.8, (1.0, 0.42, 0.12), 0.30 * k)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


# ------------------------------------------------------------- evler
def ev_m(S, T, tugla=True):
    """kucuk ev; tugla duvarda gercek derz cizgileri, ahsapta yatay lambri."""
    W, H, D = 1.5, 0.95, 1.1
    S.add(BOX, T @ TRS((0, H / 2, 0), s=(W, H, D)), TUGLA_M if tugla else TAHTA)
    n = 10 if tugla else 7
    dy_ = H / n
    for i in range(1, n):
        m = DERZ if tugla else Mat(srgb((112, 76, 44)), 0.95)
        S.add(BOX, T @ TRS((0, i * dy_, 0), s=(W + 0.008, 0.010, D + 0.008)), m)
    if tugla:
        for i in range(n):
            for j in range(8):
                x = -W / 2 + (j + (0.5 if i % 2 else 0.98)) * W / 8
                if x < W / 2 - 0.01:
                    S.add(BOX, T @ TRS((x, (i + 0.5) * dy_, D / 2 + 0.002), s=(0.010, dy_, 0.006)), DERZ)
    S.add(BOX, T @ TRS((0, 0.27, D / 2 + 0.012), s=(0.28, 0.54, 0.03)), r((70, 46, 34)))
    S.add(SPH, T @ TRS((0.09, 0.27, D / 2 + 0.035), s=0.018), L.CEL)
    for x in (-0.48, 0.48):
        S.add(BOX, T @ TRS((x, 0.52, D / 2 + 0.010), s=(0.36, 0.36, 0.03)), r((236, 232, 222)))
        S.add(BOX, T @ TRS((x, 0.52, D / 2 + 0.022), s=(0.30, 0.30, 0.02)), r((255, 214, 130), 0.55))
        S.add(BOX, T @ TRS((x, 0.52, D / 2 + 0.034), s=(0.018, 0.30, 0.01)), r((236, 232, 222)))
    c = r((120, 52, 42)) if tugla else r((74, 84, 98))
    a = math.radians(34)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((0, H + 0.19, s * 0.31), rx(s * a), (W + 0.22, 0.055, 0.80)), c)
    S.add(("m4_uc", lambda: _ucgen()), T @ TRS((0, H, 0), s=(W, 0.40, D)), TUGLA_M if tugla else TAHTA)
    S.add(BOX, T @ TRS((0.45, H + 0.42, -0.20), s=(0.18, 0.46, 0.18)), TUGLA_M)


def _ucgen():
    """uclari ucgen prizma: x uzunluk 1, z genislik 1, y 0..1."""
    A = [(-0.5, 0, 0.5), (-0.5, 1, 0), (-0.5, 0, -0.5)]
    B = [(0.5, 0, 0.5), (0.5, 0, -0.5), (0.5, 1, 0)]
    return np.array([(*p, *n) for F, n in ((A, (-1, 0, 0)), (B, (1, 0, 0))) for p in F], np.float32)


def isin_noktalari(S, x, n, t, yar=1.15, seed=1):
    """evin cevresinde yavas hareket eden parlak noktalar."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        a, h = rng.uniform(0, 6.28), rng.uniform(-0.85, 0.55)
        f = (t * 0.35 + rng.uniform()) % 1.0
        d = 0.62 + (yar - 0.62) * f
        S.add(SPH, TRS((x + d * math.cos(a), h + 0.08 * math.sin(t * 2 + i), 0.62 + 0.35 * abs(math.sin(a)) * f), s=0.036 * math.sin(math.pi * f) + 0.002), r((255, 206, 60), 1.0).but(cast=False))


def iki_ev(u, t, e0, e1, g0, k=1.0, fov=46):
    S = hol(4.0)
    for x in (-1.02, 1.02):
        S.add(CYL, TRS((x, -1.10, 0), s=(1.0, 0.20, 0.95)), r((74, 118, 66)))
    ev_m(S, TRS((-1.02, -1.0, 0), ry(0.22)), True)
    ev_m(S, TRS((1.02, -1.0, 0), ry(-0.22)), False)
    isin_noktalari(S, -1.02, int(34 * k), t, seed=3)
    isin_noktalari(S, 1.02, int(13 * k), t, seed=8)
    gosterici(S, -1.02, -0.92, 1.02, "TUĞLA", 1.05, 0.21, (150, 62, 40))
    gosterici(S, 1.02, -0.92, 1.02, "AHŞAP", 1.05, 0.21, (150, 104, 56))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


# ------------------------------------------------------------- muz, ceviz, kongre binasi
def _muz():
    p = [(0.62 * math.cos(a), 0.62 * math.sin(a), 0.0) for a in np.linspace(math.radians(205), math.radians(335), 40)]
    return m_tube(p, 0.115, 20)


def muzlar(S, T):
    for i, a in enumerate((-0.42, -0.14, 0.14, 0.42)):
        q = T @ TRS((0, 0, 0), ry(a * 1.2) @ rx(a * 0.9))
        S.add(("m4_muz", _muz), q, r((240, 198, 40), 0.05, 0.55))
        for s in (-1, 1):
            b = math.radians(270 + 65 * s)
            S.add(SPH, q @ TRS((0.62 * math.cos(b), 0.62 * math.sin(b), 0), s=0.112), r((240, 198, 40), 0.05, 0.55))
            S.add(CYL, q @ align((0.62 * math.cos(b), 0.62 * math.sin(b) + 0.05, 0), (0.62 * math.cos(b) + 0.05 * s, 0.62 * math.sin(b) + 0.18, 0), 0.036), r((92, 74, 34)))


def ceviz(S, T):
    S.add(SPH, T @ TRS(s=(0.215, 0.105, 0.115)), r((116, 74, 46), 0, 0.9))
    S.add(SPH, T @ TRS((0, 0.028, 0.02), s=(0.165, 0.094, 0.098)), r((226, 204, 168), 0, 0.8))


def kongre(S, T):
    """beyaz tas kubbeli bina (temsili)."""
    G = Mat(srgb((214, 210, 202)), 0.85)
    G2 = Mat(srgb((186, 182, 174)), 0.9)
    S.add(BOX, T @ TRS((0, 0.06, 0), s=(3.5, 0.12, 1.3)), G2)
    S.add(BOX, T @ TRS((0, 0.40, 0), s=(1.15, 0.60, 0.95)), G)
    for x in (-1.1, 1.1):
        S.add(BOX, T @ TRS((x, 0.36, 0), s=(1.1, 0.50, 0.85)), G)
        S.add(BOX, T @ TRS((x, 0.63, 0), s=(1.16, 0.05, 0.92)), G2)
        for i in range(5):
            S.add(BOX, T @ TRS((x - 0.42 + 0.21 * i, 0.36, 0.43), s=(0.085, 0.26, 0.02)), r((58, 70, 88)))
    for i in range(8):
        S.add(CYL, T @ TRS((-0.49 + 0.14 * i, 0.38, 0.55), s=(0.032, 0.52, 0.032)), G)
    S.add(BOX, T @ TRS((0, 0.68, 0.10), s=(1.24, 0.08, 1.05)), G2)
    S.add(CYL, T @ TRS((0, 0.86, 0), s=(0.42, 0.30, 0.42)), G2)
    for i in range(20):
        a = i * math.pi / 10
        S.add(CYL, T @ TRS((0.44 * math.cos(a), 0.88, 0.44 * math.sin(a)), s=(0.024, 0.28, 0.024)), G)
    S.add(CYL, T @ TRS((0, 1.05, 0), s=(0.48, 0.05, 0.48)), G)
    S.add(("m4_kub", lambda: m_lathe([(0.42, 0), (0.41, 0.14), (0.35, 0.30), (0.24, 0.42), (0.10, 0.49), (0, 0.50)], 64)), T @ TRS((0, 1.07, 0)), G)
    S.add(CYL, T @ TRS((0, 1.62, 0), s=(0.075, 0.16, 0.075)), G)
    S.add(SPH, T @ TRS((0, 1.73, 0), s=(0.045, 0.07, 0.045)), r((92, 110, 100)))


# ------------------------------------------------------------- kapsul
def kapsul(S, T, ac=0.0, isi=1.0):
    """iki yarim celik kapsul; ac: ayrilma; icinde kucuk parlak parca."""
    for s in (-1, 1):
        q = T @ TRS((0, s * (0.0 + 0.42 * ac), 0), rx(0 if s > 0 else math.pi))
        S.add(("m4_kps", lambda: m_lathe([(0.20, 0.0), (0.28, 0.0), (0.28, 0.42), (0.24, 0.52), (0, 0.55)], 64)), q, L.CEL)
        S.add(("m4_kph", lambda: m_lathe([(0.20, 0.004), (0.20, 0.40), (0, 0.42)], 64)), q, KOYU_)
    S.add(CYL, T @ TRS(s=(0.13, 0.26, 0.13)), r((255, 150, 40), 0.9 * isi))
    if ac > 0.05:
        S.particle(tuple((T @ np.array((0, 0, 0, 1.0)))[:3]), 0.75, (1.0, 0.6, 0.2, 0.40 * ac), kind=0, add=True)


# ------------------------------------------------------------- fuze
def fuze(S, T, sok=0.0):
    """genel fuze bicimi (temsili); sok: burun yukari ayrilir."""
    g = Mat(srgb((158, 166, 160)), 0.6, 0.2)
    S.add(CYL, T @ TRS((0, 0.75, 0), s=(0.17, 1.30, 0.17)), g)
    for y in (0.35, 0.95):
        S.add(CYL, T @ TRS((0, y, 0), s=(0.174, 0.05, 0.174)), r((60, 70, 74)))
    S.add(("m4_brn", lambda: m_lathe([(0.17, 0), (0.155, 0.18), (0.11, 0.36), (0.05, 0.49), (0, 0.54)], 56)), T @ TRS((0, 1.40 + 0.55 * sok, 0)), r((196, 70, 48)))
    for i in range(4):
        S.add(BOX, T @ TRS((0, 0.20, 0), ry(i * math.pi / 2 + 0.4)) @ TRS((0.24, 0, 0), s=(0.20, 0.30, 0.02)), r((90, 100, 104)))


# ------------------------------------------------------------- hucre
def hucre(S, p, R_, t, olu=0.0, faz=0.0, onar=0.0):
    """tek hucre: saydam zar, cekirdek; olu: kararir ve burusur."""
    k = 1 - 0.28 * olu
    q = np.asarray(p, float) + 0.03 * (1 - olu) * np.array((math.sin(t * 1.3 + faz), math.cos(t * 1.1 + faz), 0))
    a = tuple(int(x + (y - x) * olu) for x, y in zip((236, 128, 128), (78, 66, 74)))
    b = tuple(int(x + (y - x) * olu) for x, y in zip((190, 50, 84), (44, 36, 44)))
    S.add(SPH, TRS(tuple(q), s=R_ * 0.42 * k), r(b, 0.35 * (1 - olu) + 0.03))
    S.add(SPH, TRS(tuple(q), rz(faz), (R_ * k * (1 + 0.10 * olu), R_ * k * (1 - 0.18 * olu), R_ * k)), r(a, 0.10).but(alpha=0.25 + 0.27 * olu, cast=False))
    if onar > 0:
        S.particle(tuple(q), R_ * 1.5, (0.3, 1.0, 0.55, 0.45 * onar), kind=0, add=True)


def doku(u, t, e0, e1, olum, isin=1.0, fov=44, onar=False):
    """hucre toplulugu; olum: fonksiyon(i, u) -> 0..1."""
    S = hol(3.2)
    S.shadow = False; S.saydam_maskesiz = True
    S.add(CYL, TRS((0, -1.12, 0), s=(1.7, 0.16, 1.2)), r((58, 72, 92)))
    n = 0
    for j in range(5):
        for i in range(6 - j % 2):
            x = (i - (5 - j % 2) / 2) * 0.52
            y = -0.62 + 0.45 * j
            o = olum(n, u)
            hucre(S, (x, y, 0.10 * math.sin(n * 2.3)), 0.245, t, o, n * 1.7, (0.5 + 0.5 * math.sin(t * 4 + n)) if (onar and n in (8, 14, 19)) else 0.0)
            n += 1
    for i in range(int(16 * isin)):
        f = (t * 0.9 + i * 0.37) % 1.0
        y = -0.7 + 0.13 * i
        x = -2.1 + 4.2 * f
        S.add(CYL_LO, align((x, y, 0.42), (x + 0.26, y, 0.42), 0.014), r((255, 214, 80), 1.1).but(cast=False))
    return ciz(S, kc(u, e0, e1, (0, 0.18, 0), fov=fov), t)


# ------------------------------------------------------------- kalabalik (kucuk figurler)
def figur(S, x, y, z, c, s=1.0, e=0.1):
    S.add(SPH, TRS((x, y + 0.285 * s, z), s=0.062 * s), r((228, 186, 158) if e <= 0.12 else c, e if e > 0.12 else 0.05))
    S.add(("m4_fig", lambda: m_lathe([(0.0, 0.0), (0.075, 0.0), (0.085, 0.06), (0.095, 0.15), (0.070, 0.205), (0.0, 0.225)], 20)), TRS((x, y, z), s=s), r(c, e))


def kalabalik(S, nx, nz, renk, dx=0.26, dz=0.26, y=-1.0, s=1.0, z0=0.0):
    """renk(i) -> (renk, emi, gorunurluk)."""
    for j in range(nz):
        for i in range(nx):
            c, e, k = renk(j * nx + i)
            if k > 0.02:
                figur(S, (i - (nx - 1) / 2) * dx, y, z0 + ((nz - 1) / 2 - j) * dz, c, s * k, e)
