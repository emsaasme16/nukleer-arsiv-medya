"""Ilk reaktor (2026-12-20): duvar tenisi salonu, grafit bloklardan yigin, uc kontrol cubugu, 1942 kiyafetli kalabalik, karli stadyum,
duvar saati, zincirleme tepkime kafesi, imzali sise. Bicimler temsilidir. Olcek: metre (kafes ve sise sahneleri birimsiz)."""
import math
import numpy as np
from gercekci import *                                                  # noqa
import doz, cevre
from ova import _kopya

GRAFIT = [Mat(srgb(c), 0.62, 0.25, pat="fircali", scale=1.2) for c in ((58, 60, 66), (48, 50, 55), (70, 72, 78))]
AHSAP = Mat(srgb((150, 108, 68)), 0.88, 0.0, pat="ahsap", scale=2.0)
PARKE = Mat(srgb((138, 100, 64)), 0.95, 0.0, pat="ahsap", scale=1.2)
SIVA = Mat(srgb((150, 146, 134)), 0.97, 0.0, pat="beton", scale=0.35)
CIZGI = Mat(srgb((150, 44, 38)), 0.95)
CELIK = Mat(srgb((140, 146, 154)), 0.45, 0.8, pat="fircali", scale=2.0)
KARA = Mat(srgb((34, 34, 36)), 0.6)
URAN = Mat(srgb((86, 84, 78)), 0.45, 0.7, pat="fircali", scale=3.0)
KIRMIZI, SARI, MAVI = (Mat(srgb(c), 0.7, 0.0) for c in ((196, 52, 44), (218, 166, 48), (58, 128, 190)))

KAT, BLK = 0.36, 0.52
Z0 = -2.2


def _yari(j):
    y = (j + 0.5) * KAT
    return 3.35 * math.sqrt(max(0.05, 1 - (max(0.0, y - 2.2) / 4.1) ** 2)) * (0.90 + 0.10 * min(1, y / 1.4))


def _yigin(k, n=16):
    rng = np.random.default_rng(5)
    M, T = [], []
    for j in range(n):
        w, wu = _yari(j), (_yari(j + 1) if j < n - 1 else 0.0)
        m = int(w / BLK)
        for a in range(-m, m + 1):
            for b in range(-m, m + 1):
                x, z = a * BLK, b * BLK
                if math.hypot(x, z) > w * 1.16:
                    continue
                ic = math.hypot(abs(x) + BLK, abs(z)) < min(w * 1.16, m * BLK + 9) and abs(a) < m and abs(b) < m and math.hypot(abs(x) + BLK, abs(z) + BLK) < wu * 1.16 - 0.3 and j < n - 1
                q, dx, dz = int(rng.integers(0, 3)), rng.normal(0, 0.006), rng.normal(0, 0.010)
                if ic or q != k:
                    continue
                M.append((BLK - 0.018, KAT - 0.016, BLK - 0.018))
                T.append((x + dx, (j + 0.5) * KAT + 0.12, Z0 + z + dz))
    return _kopya(m_box(), M, T)


def yigin(S, n=16, iskele=True):
    for k in range(3):
        S.add(("tr_yigin%d_%d" % (k, n), lambda k=k: _yigin(k, n)), np.eye(4), GRAFIT[k])
    S.add(BOX, TRS((0, 2.5, Z0), s=(3.6, 4.5, 3.6)), Mat((0.004, 0.004, 0.005), 1.0))
    if iskele:
        for x in (-3.85, 3.85):
            for z in (-3.6, 0, 3.6):
                S.add(BOX, TRS((x, 2.6, Z0 + z), s=(0.16, 5.2, 0.16)), AHSAP)
            for y in (0.2, 2.0, 3.8):
                S.add(BOX, TRS((x, y, Z0), s=(0.14, 0.16, 7.6)), AHSAP)
        for y in (0.12, 5.2):
            S.add(BOX, TRS((0, y, Z0 - 3.65), s=(8.0, 0.16, 0.16)), AHSAP)


def cubuk(S, x, y, cekik, mat, boy=4.4, parlak=0.0):
    """yigina onden giren yassi kontrol cubugu; cekik: disaridaki boy (m)."""
    z = Z0 + 3.3 + cekik - boy / 2
    m = mat.but(emi=tuple(c * parlak for c in mat.col))
    S.add(BOX, TRS((x, y, z), s=(0.10, 0.055, boy)), m)
    S.add(BOX, TRS((x, y, Z0 + 3.42), s=(0.26, 0.20, 0.10)), KARA)
    S.add(SPH, TRS((x, y, z + boy / 2), s=0.07), m)


def salon(S, arka=True, balkon=True):
    S.add(BOX, TRS((0, -0.05, 2), s=(11.6, 0.1, 18)), PARKE)
    S.add(BOX, TRS((0, 4.4, -6.6), s=(11.6, 9.0, 0.3)), SIVA)
    for x in (-5.8, 5.8):
        S.add(BOX, TRS((x, 4.4, 2), s=(0.3, 9.0, 18)), SIVA)
    S.add(BOX, TRS((0, 8.9, 2), s=(11.6, 0.2, 18)), Mat(srgb((96, 92, 86)), 0.97, pat="ahsap", scale=0.6))
    for x in (-5.62, 5.62):                                              # duvar cizgileri
        S.add(BOX, TRS((x, 4.6, 2), s=(0.03, 0.08, 17)), CIZGI)
    S.add(BOX, TRS((0, 0.012, 4.4), s=(11.2, 0.012, 0.07)), CIZGI)
    S.add(BOX, TRS((0, 0.012, 6.6), s=(0.07, 0.012, 4.4)), CIZGI)
    S.add(BOX, TRS((0, 4.6, -6.42), s=(11.2, 0.08, 0.03)), CIZGI)
    S.add(BOX, TRS((0, 0.5, -6.42), s=(11.2, 0.08, 0.03)), CIZGI)
    S.add(BOX, TRS((0, 4.4, 10.95), s=(11.6, 9.0, 0.3)), SIVA)
    if balkon:
        S.add(BOX, TRS((0, 3.1, 9.0), s=(11.6, 0.2, 3.4)), AHSAP)
        S.add(BOX, TRS((0, 4.15, 7.4), s=(11.6, 0.08, 0.08)), CELIK)
        S.add(BOX, TRS((0, 3.7, 7.4), s=(11.6, 0.05, 0.05)), CELIK)
        for i in range(12):
            S.add(BOX, TRS((-5.5 + i, 3.65, 7.4), s=(0.05, 1.0, 0.05)), CELIK)
    for x, z in ((-2.4, 4.0), (2.4, 4.0), (-2.4, -0.5), (2.4, -0.5)):    # tavan lambalari
        S.add(CYL_LO, TRS((x, 8.2, z), s=(0.015, 1.3, 0.015)), KARA)
        S.add(("tr_abajur", lambda: m_lathe([(0.06, 0.28), (0.12, 0.22), (0.40, 0.0), (0.38, 0.0), (0.1, 0.2)], 40)), TRS((x, 7.3, z)), Mat(srgb((52, 74, 62)), 0.6))
        S.add(SPH, TRS((x, 7.34, z), s=0.11), Mat((1, 0.9, 0.7), 0.5, emi=(1.8, 1.45, 0.95), cast=False))
        S.light((x, 6.9, z), 8.5, (1.0, 0.84, 0.62), 1.15)


def salon_ortam(S):
    ic_mekan(S)
    S.sun_dir = norm((-0.35, 0.75, 0.6))
    S.sun_col = (0.95, 0.86, 0.74)
    S.amb, S.env, S.exposure = 0.95, 0.5, 1.0
    S.sky_zen, S.sky_hor, S.gnd = (0.17, 0.155, 0.14), (0.20, 0.18, 0.16), (0.09, 0.075, 0.06)
    S.shadow = True
    S.shadow_box = ((0, 3, 1.5), 9.0)
    S.bloom, S.bloom_th, S.ssao, S.ssao_r = 0.35, 1.3, 0.7, 0.4


TAKIM = ((62, 58, 56), (84, 70, 54), (52, 60, 76), (98, 92, 82), (70, 78, 70), (44, 44, 50), (110, 84, 62))
SAC = ((0.05, 0.03, 0.02), (0.16, 0.09, 0.04), (0.30, 0.28, 0.26), (0.02, 0.02, 0.02))


def kisi(S, x, z, y=0.0, yaw=math.pi, k=0, yuru=0.0, onluk=False):
    doz.insan(S, TRS((x, y, z), ry(yaw)), ust=srgb(TAKIM[k % 7]), alt=srgb(TAKIM[(k * 3 + 2) % 7]), sac=SAC[(k * 5) % 4], yuru=yuru, onluk=onluk, uzun_kol=True)


def kalabalik(S, t, yer=49):
    """49 kisi: 30'u salonda, 19'u balkonda; hepsi yigina bakar."""
    rng = np.random.default_rng(7)
    i = 0
    for sira, (n, z) in enumerate(((7, 3.3), (8, 4.3), (8, 5.3), (7, 6.3))):
        for a in range(n):
            x = (a - (n - 1) / 2) * 1.28 + rng.normal(0, 0.12)
            kisi(S, x, z + rng.normal(0, 0.14), 0, math.pi + rng.normal(0, 0.22) - x * 0.05 + 0.05 * math.sin(t * 0.9 + i), i, onluk=(i % 9 == 4))
            i += 1
    for sira, (n, z) in enumerate(((10, 7.8), (9, 8.7))):
        for a in range(n):
            x = (a - (n - 1) / 2) * 1.08 + rng.normal(0, 0.08)
            kisi(S, x, z, 3.2, math.pi + rng.normal(0, 0.18), i)
            i += 1


def blok(S, T, kesik=0.0, disk=1.0):
    """tek grafit blok: ustunde iki yuva, icinde kucuk uranyum diskleri. Birim ~ 1."""
    S.add(BOX, T @ TRS((0, -0.14, 0), s=(1.7, 0.42, 0.8)), GRAFIT[0])
    S.add(BOX, T @ TRS((0, 0.16, 0.335), s=(1.7, 0.18, 0.13)), GRAFIT[2])
    S.add(BOX, T @ TRS((0, 0.16, -0.335), s=(1.7, 0.18, 0.13)), GRAFIT[2])
    for x, w in ((-0.79, 0.12), (0.0, 0.26), (0.79, 0.12)):
        S.add(BOX, T @ TRS((x, 0.16, 0), s=(w, 0.18, 0.56)), GRAFIT[2])
    for x in (-0.43, 0.43):
        S.add(("tr_yuva", lambda: m_lathe([(0.29, 0.0), (0.29, 0.02), (0.22, 0.02), (0.22, 0.0)], 48)), T @ TRS((x, 0.235, 0)), GRAFIT[1])
        S.add(("tr_yuva2", lambda: m_lathe([(0.22, 0.0), (0.22, 0.17)], 48)), T @ TRS((x, 0.078, 0)), GRAFIT[1])


def disk(S, T, s=1.0, par=0.0):
    S.add(("tr_disk", lambda: m_lathe([(0, 0), (0.17, 0), (0.19, 0.02), (0.19, 0.20), (0.17, 0.22), (0, 0.22)], 64)), T @ TRS(s=s),
          URAN.but(emi=(0.55 * par, 0.35 * par, 0.08 * par)))


def saat(S, T, saat_=15, dk=36, sn=0.0):
    S.add(("tr_saatk", lambda: m_lathe([(0, -0.1), (1.12, -0.1), (1.16, 0.0), (1.12, 0.12), (1.02, 0.12), (1.0, 0.04), (0, 0.04)], 96)), T @ TRS(R=rx(math.pi / 2)), Mat(srgb((70, 48, 32)), 0.6, pat="ahsap", scale=3.0))
    S.add(CYL, T @ TRS((0, 0, 0.05), rx(math.pi / 2), (1.0, 0.02, 1.0)), Mat(srgb((204, 196, 176)), 0.95, pat="kagit", scale=2.0))
    for i in range(60):
        a = i * math.pi / 30
        b = i % 5 == 0
        r, L = 0.90 - (0.04 if b else 0), (0.16 if b else 0.06)
        S.add(BOX, T @ TRS((math.sin(a) * r, math.cos(a) * r, 0.068), rz(-a), (0.05 if b else 0.014, L, 0.01)), KARA)

    def ibre(a, L, w, z, m):
        S.add(BOX, T @ TRS((0, 0, z), rz(-a)) @ TRS((0, L / 2 - 0.1, 0), s=(w, L, 0.016)), m)
    ibre(2 * math.pi * ((saat_ % 12) + dk / 60) / 12, 0.62, 0.075, 0.085, KARA)
    ibre(2 * math.pi * dk / 60, 0.90, 0.05, 0.105, KARA)
    ibre(2 * math.pi * sn / 60, 0.95, 0.016, 0.125, KIRMIZI)
    S.add(CYL, T @ TRS((0, 0, 0.12), rx(math.pi / 2), (0.06, 0.05, 0.06)), PIRINC)


PIRINC = Mat(srgb((176, 134, 66)), 0.42, 0.85)


def kafes(S, t, u):
    """grafit icinde uranyum noktalari; her bolunme bir sonrakini tetikler. Sayi artar ve sabit kalir."""
    P = np.array([(x, y, z) for x in range(-2, 3) for y in range(-3, 4) for z in range(-1, 2)], float) * 4.0
    rng = np.random.default_rng(12)
    adim = 0.42
    G = int(max(0, (u + 0.6) / adim)) + 1
    N = (1, 2, 4, 7, 9) + (9,) * 40
    ol, onc = [], [int(len(P) // 2)]
    for g in range(G + 1):
        sec = [len(P) // 2] if g == 0 else [int(i) for i in rng.permutation(len(P))[:N[g]]]
        for j, i in enumerate(sec):
            ol.append((g * adim - 0.6, i, onc[j % len(onc)]))
        onc = sec
    par = np.zeros(len(P))
    for t0, i, o in ol:
        d = u - t0
        if d >= 0:
            par[i] = max(par[i], math.exp(-d / 0.35))
            if d < 0.5:
                S.particle(tuple(P[i]), 5.5 * (0.5 + d), (1.0, 0.55, 0.2, 0.55 * (1 - d / 0.5)), add=True)
        elif d > -adim and i != o:
            f = 1 + d / adim
            q = P[o] * (1 - f) + P[i] * f
            S.add(SPH, TRS(tuple(q), s=0.26), Mat((0.5, 0.7, 1.0), 0.4, emi=(0.35, 0.6, 1.0), cast=False))
            S.particle(tuple(q), 1.5, (0.45, 0.7, 1.0, 0.45), add=True)
    for i, p in enumerate(P):
        S.add(CYL, TRS(tuple(p), rx(0.35), (0.72, 0.55, 0.72)), URAN.but(emi=(1.4 * par[i], 0.62 * par[i], 0.15 * par[i])))
    for x in range(-2, 3):
        for y in range(-3, 4):
            S.add(BOX, TRS((x * 4, y * 4, -7.5), s=(3.9, 3.9, 2.2)), GRAFIT[(x + y) % 3])


def _etiket(r, a0, a1, y0, y1, n=40):
    T = []
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        A, B = (r * math.sin(a), r * math.cos(a)), (r * math.sin(b), r * math.cos(b))
        na, nb = (math.sin(a), 0, math.cos(a)), (math.sin(b), 0, math.cos(b))
        q = [((A[0], y0, A[1]), na), ((B[0], y0, B[1]), nb), ((B[0], y1, B[1]), nb), ((A[0], y1, A[1]), na)]
        for k in (0, 1, 2, 0, 2, 3):
            T.append((*q[k][0], *q[k][1]))
    return np.array(T, np.float32)


def _imza(k, r=1.012):
    """el yazisi imza: buyuk bas harf, degisken harf boylari, sagda kuyruk."""
    rng = np.random.default_rng(100 + k)
    sut, sat = k % 2, k // 2
    a0 = -0.63 + 0.65 * sut + rng.uniform(0, 0.05)
    y0 = 1.63 - 0.160 * sat + rng.uniform(-0.012, 0.012)
    n = int(rng.integers(6, 10))
    gen = rng.uniform(0.036, 0.048)
    K = [(0, 0.0), (0.02, 0.085), (0.055, 0.075), (0.03, 0.02), (0.065, -0.005)]         # bas harf
    x = 0.075
    for i in range(n):
        h = rng.choice([0.022, 0.026, 0.030, 0.070, -0.045], p=[0.3, 0.25, 0.2, 0.15, 0.10])
        g = gen * rng.uniform(0.75, 1.25)
        K += [(x + g * 0.55, h), (x + g * 0.30, h * 0.8), (x + g * 0.75, 0.0)]
        x += g
    K += [(x + 0.05, 0.018), (x + 0.11, 0.004)]
    K = np.array(K, float)
    u = np.linspace(0, len(K) - 1.001, 260)
    P = []
    for q in u:                                                          # Catmull-Rom
        i = int(q); f = q - i
        p = [K[min(max(j, 0), len(K) - 1)] for j in (i - 1, i, i + 1, i + 2)]
        c = 0.5 * ((2 * p[1]) + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)
        aa = a0 + c[0] + 0.25 * c[1]
        P.append((r * math.sin(aa), y0 - 0.02 + c[1] + 0.05 * c[0], r * math.cos(aa)))
    return m_tube(np.array(P), 0.0052, 5)


def sise(S, T, imza=16.0):
    """hasir sepetli sise (yukseklik ~4.2), onunde etiket; imza: yazilmis imza sayisi."""
    cam = Mat(srgb((34, 62, 40)), 0.18, 0.0, cast=True)
    S.add(("tr_sise", lambda: m_lathe([(0, 0.05), (0.8, 0.05), (0.96, 0.3), (0.985, 1.0), (0.90, 1.8), (0.55, 2.35), (0.27, 2.75), (0.23, 3.7), (0.29, 3.74), (0.29, 3.9), (0.22, 3.9)], 96)), T, cam)
    S.add(("tr_mantar", lambda: m_lathe([(0.19, 3.85), (0.2, 4.08), (0, 4.08)], 32)), T, Mat(srgb((176, 134, 92)), 0.95, pat="karton", scale=6.0))
    has = Mat(srgb((190, 152, 92)), 0.95, pat="ahsap", scale=7.0)
    for i in range(7):
        S.add(("tr_has%d" % i, lambda i=i: m_torus(0.965 + 0.012 * min(i, 3), 0.055, 72, 10)), T @ TRS((0, 0.10 + 0.085 * i, 0)), has)
    S.add(("tr_etk", lambda: _etiket(1.003, -0.74, 0.74, 0.72, 1.78)), T, Mat(srgb((212, 200, 170)), 0.97, pat="kagit", scale=2.0))
    mur = Mat(srgb((34, 40, 78)), 0.9)
    for k in range(12):
        if imza > k:
            S.add(("tr_imza%d" % k, lambda k=k: _imza(k)), T, mur)


def stadyum(S):
    """terk edilmis karli stadyum: tribun basamaklari, kuleli on cephe."""
    KAR = Mat(srgb((176, 184, 198)), 0.98, pat="toprak", scale=0.06, cast=False)
    TAS = Mat(srgb((122, 114, 102)), 0.96, pat="beton", scale=0.35)
    TAS2 = Mat(srgb((96, 90, 82)), 0.96, pat="beton", scale=0.35)
    S.add(BOX, TRS((0, -0.3, 0), s=(3000, 0.6, 3000)), KAR)
    for i in range(16):                                                  # tribun
        S.add(BOX, TRS((0, 0.35 + 0.42 * i, 10 - 1.05 * i), s=(96, 0.7 + 0.84 * i if False else 0.72, 1.1)), TAS2)
        S.add(BOX, TRS((0, 0.74 + 0.42 * i, 10 - 1.05 * i), s=(95.6, 0.07, 0.66)), KAR)
        if i % 3 == 1:
            for x in range(-44, 45, 8):
                S.add(BOX, TRS((x, 1.0 + 0.42 * i, 10 - 1.05 * i), s=(0.08, 0.8, 0.08)), CELIK)
    S.add(BOX, TRS((0, 5.0, -9.5), s=(98, 10.0, 5.0)), TAS)              # arka bina
    S.add(BOX, TRS((0, 10.15, -9.5), s=(98.6, 0.35, 5.6)), KAR)
    for i in range(50):
        S.add(BOX, TRS((-49 + 2 * i, 10.6, -7.0), s=(1.1, 0.9, 0.5)), TAS)
    for x in (-49, -17, 17, 49):                                         # kuleler
        S.add(BOX, TRS((x, 7.5, -9.5), s=(7, 15, 7)), TAS)
        S.add(BOX, TRS((x, 15.1, -9.5), s=(7.5, 0.3, 7.5)), KAR)
        for a in (-1, 0, 1):
            for b in (-1, 1):
                S.add(BOX, TRS((x + a * 3.0, 15.8, -9.5 + 3.4 * b), s=(1.3, 1.2, 0.5)), TAS)
        for y in (9.2, 12.2):
            for a in (-1.2, 1.2):
                S.add(BOX, TRS((x + a, y, -5.95), s=(0.8, 1.9, 0.12)), Mat(srgb((30, 34, 42)), 0.7))
    for i in range(-5, 6):
        S.add(BOX, TRS((i * 8.0, 8.2, -6.96), s=(1.6, 1.8, 0.12)), Mat(srgb((30, 34, 42)), 0.7))
    S.add(BOX, TRS((0, 1.7, 15), s=(120, 0.12, 0.12)), CELIK)            # tel cit
    for x in range(-60, 61, 4):
        S.add(BOX, TRS((x, 0.9, 15), s=(0.1, 1.8, 0.1)), CELIK)


def kar(S, t, merkez, n=260, R=(16, 12, 16)):
    rng = np.random.default_rng(8)
    B = rng.uniform(-1, 1, (n, 3))
    for i in range(n):
        y = (B[i, 1] - t * 0.22 * (0.7 + 0.6 * abs(B[i, 0])) + 1) % 2 - 1
        S.particle((merkez[0] + B[i, 0] * R[0] + 0.5 * math.sin(t + i), merkez[1] + y * R[1], merkez[2] + B[i, 2] * R[2]), 0.09, (0.8, 0.85, 0.95, 0.55))
