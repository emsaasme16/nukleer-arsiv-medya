"""Bolum 15 modelleri (olay olcegi): yedi basamakli merdiven, deprem kaydedici, on katli kup yiginlari, deneme cubuklari, hendekteki cihaz,
hurdalik, uc soru sutunlari, yirtik ag, tedavi cihazi, zincirleme tepkime tanki, grafit reaktor, atik tanki, sinir sutunlari, kavanozlar.
Hepsi sade, logosuz ve bayraksiz (2026-12-25)."""
import math
import numpy as np
from gercekci import *
import santral, uc_cer as UC, uc_fuk as FK, uc_ders as UD, doz as DZ, lisans as LI, isinlama as IS

E = np.eye(4)
PI = math.pi
clamp, sm = UC.clamp, UC.sm
AH, CELIK, KOYU, SIYAH = UC.AHSAP, UC.CELIK, UC.KOYU, UC.SIYAH
KIR, BET, PAN, PAN2, SARI = FK.KIR, FK.BET, FK.PAN, FK.PAN2, FK.SARI
KAGIT, KIRMIZI, MURE = UD.KAGIT, UD.KIRMIZI, UD.MURE
RENK = ((104, 112, 118), (74, 120, 104), (98, 130, 92), (136, 136, 78), (168, 132, 62), (178, 108, 52), (172, 80, 46), (150, 52, 42))
KREM = Mat(srgb((206, 202, 190)), 0.95, cast=False)
PAS = Mat(srgb((112, 70, 44)), 0.95, 0.1, pat="beton", scale=3.0)
PAS2 = Mat(srgb((88, 76, 66)), 0.9, 0.2, pat="beton", scale=3.0)
KURSUN = Mat(srgb((94, 98, 106)), 0.7, 0.5, pat="beton", scale=4.0)
CIM = Mat(srgb((74, 92, 50)), 0.98, 0.0, pat="beton", scale=0.8)


def zemin(S, c=(88, 94, 98), w=60, sc=0.4):
    S.add(BOX, TRS((0, -0.1, 0), s=(w, 0.2, w)), Mat(srgb(c), 0.92, 0.0, pat="beton", scale=sc))


# ================================================================= MERDIVEN  (basamak i merkezi)
BX = [-3.9 + i * 1.1 for i in range(8)]
BY = [0.10] + [0.42 * i + 0.10 for i in range(1, 8)]


def merdiven(S, u, isik=(1,) * 8, isaret=None, hl=None):
    """0..7: 0 yerdeki plaka. isik: her basamagin yanma orani; isaret: sayi (kesirli olabilir) uzerindeki kure."""
    zemin(S)
    for i in range(8):
        q = clamp(isik[i])
        c = srgb(RENK[i])
        g = 0.05 + (0.24 + 0.05 * math.sin(u * 4) * (hl == i)) * q + (0.30 if hl == i else 0) * q
        m = Mat(tuple(x * (0.35 + 0.65 * q) for x in c), 0.78, 0.0, pat="beton", scale=0.8, emi=tuple(g * x for x in c))
        S.add(BOX, TRS((BX[i], BY[i] / 2, 0), s=(1.06, BY[i], 2.4)), m)
        if i:
            LI.yazi(S, TRS((BX[i], BY[i] - 0.21, 1.215)), str(i), 0.40, Mat(srgb((214, 212, 204)), 0.9, cast=False, emi=(0.10 * q,) * 3))
        else:
            LI.yazi(S, TRS((BX[i], 0.105, 0.62), rx(-PI / 2)), "0", 0.6, Mat(srgb((190, 192, 190)), 0.9, cast=False))
    if isaret is not None:
        i = max(0.0, min(7.0, isaret))
        a, f = int(i), i - int(i)
        b = min(7, a + 1)
        x = BX[a] + (BX[b] - BX[a]) * f
        y = BY[a] + (BY[b] - BY[a]) * sm(f) + 0.42 * math.sin(PI * f) + 0.30
        S.add(SPH, TRS((x, y, 0.55), s=0.26), Mat(srgb((214, 150, 60)), 0.4, 0.2, emi=(0.62, 0.34, 0.09)))
        S.light((x, y + 0.5, 1.4), 3.0, (1.0, 0.72, 0.36), 0.7)
    S.light((-4, 6.0, 6), 17, (0.95, 0.97, 1.0), 0.9)
    S.light((5, 5.0, 6), 14, (1.0, 0.94, 0.84), 0.6)


# ================================================================= DEPREM KAYDEDICI (masa)
def kaydedici(S, u, k=0.0):
    """donen kagit tamburu ve igne; k: sarsinti siddeti. egri gecmisi kagitta gorunur."""
    AC = E
    S.add(BOX, TRS((0, -0.02, 0), s=(2.4, 0.04, 1.4)), Mat(srgb((92, 68, 50)), 0.88, 0.0, pat="ahsap", scale=3.0))
    S.add(("uo_kaide", lambda: santral.m_chamfer_box(0.62, 0.05, 0.34, 0.012)), TRS((0, 0.025, 0)), KOYU)
    for x in (-0.25, 0.25):
        S.add(BOX, TRS((x, 0.12, 0), s=(0.022, 0.16, 0.05)), CELIK)
    S.add(CYL, TRS((0, 0.17, 0), rz(PI / 2), (0.095, 0.44, 0.095)), KAGIT)
    for s in (-1, 1):
        S.add(CYL, TRS((s * 0.228, 0.17, 0), rz(PI / 2), (0.100, 0.014, 0.100)), CELIK)
    def y(t):
        g = sm(k) * (0.35 + 0.65 * abs(math.sin(t * 1.3)))
        return 0.062 * g * (math.sin(t * 23) * 0.6 + math.sin(t * 37 + 1) * 0.4) + 0.0016 * math.sin(t * 9)
    P = []
    for i in range(150):                                                    # onde gorunen yarim tur; en yeni iz ignede
        a = -0.36 + 2.0 * i / 149
        t = u - i * 0.018
        P.append((0.02 + y(t), 0.17 + 0.0962 * math.sin(a + 0.4), 0.0962 * math.cos(a + 0.4 - 0.0)))
    for a, b in zip(P[:-1], P[1:]):
        if a[2] > -0.05:
            S.add(CYL_LO, align(a, b, 0.0017), UD.KEMER.but(col=srgb((168, 44, 32)), emi=(0.05, 0.01, 0.006)))
    p = P[0]
    S.add(CYL_LO, align((0.02, 0.33, 0.19), (p[0], p[1] + 0.003, p[2] + 0.004), 0.0035), SIYAH)
    S.add(CYL, align((0.30, 0.05, 0.19), (0.30, 0.33, 0.19), 0.008), CELIK)
    S.add(CYL, align((0.30, 0.33, 0.19), (0.0, 0.33, 0.19), 0.006), CELIK)
    for i in range(5):
        S.add(CYL_LO, TRS((-0.16 + i * 0.08, 0.17, 0), rz(PI / 2), (0.0957, 0.0012, 0.0957)), MURE)


# ================================================================= ON KATLI KUPLER (1 birim = 10 cm)
def _m_yigin(nx, ny, nz, e=0.10):
    """yan yana kucuk kuplerin gorunen yuzu: her kup yuzu biraz kucuk bir kare (kup kenari 1)."""
    tri = []
    o = 0.5 - e / 2
    def yuz(c, a, b, n):
        p = [c - a * o - b * o, c + a * o - b * o, c + a * o + b * o, c - a * o + b * o]
        for i in (0, 1, 2, 0, 2, 3):
            tri.append((*p[i], *n))
    X, Y, Z = np.eye(3)
    for i in range(nx):
        for j in range(ny):
            for s in (-1, 1):
                yuz(np.array((i + .5 - nx / 2, j + .5, s * nz / 2)), X * s, Y, Z * s)
        for k in range(nz):
            yuz(np.array((i + .5 - nx / 2, ny, k + .5 - nz / 2)), X, -Z, Y)
    for k in range(nz):
        for j in range(ny):
            for s in (-1, 1):
                yuz(np.array((s * nx / 2, j + .5, k + .5 - nz / 2)), -Z * s, Y, X * s)
    return np.array(tri, np.float32)


BOY = ((1, 1, 1), (5, 2, 1), (5, 5, 4), (10, 10, 10), (25, 20, 20), (50, 50, 40), (100, 100, 100))
KX = (-9.0, -7.9, -6.6, -5.0, -2.2, 2.6, 11.0)


def kupler(S, u, k=7.0, insan_=True):
    """k: gorunen yigin sayisi (0..7). kup kenari 1 cm, 1 birim = 10 cm."""
    zemin(S, (92, 98, 102), 160, 0.12)
    for i, (a, b, c) in enumerate(BOY):
        q = sm(k - i)
        if q < 0.01:
            continue
        T = TRS((KX[i], 0, 0), s=(0.1, 0.1 * q, 0.1))
        r = srgb(RENK[i + 1])
        S.add(("uo_y%d" % i, lambda a=a, b=b, c=c: _m_yigin(a, b, c, 0.14 if a < 50 else 0.18)), T, Mat(r, 0.7, 0.0, emi=tuple(0.10 * x for x in r)))
        S.add(BOX, T @ TRS((0, b * 0.497, 0), s=(a * 0.985, b * 0.985, c * 0.985)), Mat(tuple(x * 0.35 for x in r), 0.9))
    if insan_:
        DZ.insan(S, TRS((19.2, 0, 1.0), ry(-0.5), (10, 10, 10)), ust=srgb((70, 98, 128)), alt=srgb((44, 48, 60)))
    S.light((-6, 9, 12), 30, (0.95, 0.97, 1.0), 0.8)
    S.light((14, 14, 16), 34, (1.0, 0.95, 0.86), 0.6)


# ================================================================= DENEME: KONTROL CUBUKLARI
def cubuklar(S, u, inen=(), k=0.0, hl=(), kart=0.0):
    """8x5 cubuk, ustte suruculer; inen: dusen cubuk indeksleri (k 0..1); hl: turuncu yananlar."""
    zemin(S, (84, 90, 96))
    S.add(BOX, TRS((0, 0.75, 0), s=(7.4, 1.5, 4.6)), Mat(srgb((60, 74, 88)), 0.8, 0.1, alpha=0.42))
    S.add(BOX, TRS((0, 0.06, 0), s=(7.6, 0.12, 4.8)), KIR)
    S.add(BOX, TRS((0, 3.7, 0), s=(7.4, 0.12, 4.6)), KIR.but(alpha=0.35))
    for n in range(40):
        i, j = n % 8, n // 8
        x, z = -3.08 + i * 0.88, -1.76 + j * 0.88
        d = 1.55 * sm(k) if n in inen else 0.0
        h = n in hl
        m = Mat(srgb((206, 120, 36)), 0.6, 0.1, emi=(0.26, 0.12, 0.02)) if h else Mat(srgb((72, 122, 98)), 0.6, 0.2)
        S.add(CYL, TRS((x, 2.62 - d, z), s=(0.085, 2.0, 0.085)), m)
        S.add(CYL, TRS((x, 3.95, z), s=(0.15, 0.42, 0.15)), CELIK)
        S.add(SPH_LO, TRS((x, 4.20, z), s=0.07), Mat((0.5, 0.25, 0.08), 0.5, emi=(0.8, 0.36, 0.06)) if h or (n in inen and k > 0.1) else Mat((0.1, 0.4, 0.25), 0.5, emi=(0.05, 0.42, 0.20)))
        S.add(CYL, TRS((x, 0.76, z), s=(0.12, 1.3, 0.12)), Mat(srgb((120, 130, 138)), 0.6, 0.4, alpha=0.5))
    S.light((-4, 6, 6), 15, (0.95, 0.97, 1.0), 0.9)
    S.light((5, 4, 6), 13, (1.0, 0.94, 0.84), 0.6)


def kart(S, u, degis=0.0):
    """masada elektronik kart; yanmis parca. degis 0..1: eski kart kalkar, yenisi yerine kayar."""
    def bir(T, yan):
        S.add(("uo_kart", lambda: santral.m_chamfer_box(0.30, 0.006, 0.20, 0.002)), T, Mat(srgb((30, 88, 62)), 0.6, 0.1))
        rng = np.random.default_rng(5)
        for i in range(26):
            x, z = rng.uniform(-0.13, 0.13), rng.uniform(-0.085, 0.085)
            if abs(x - 0.05) < 0.04 and abs(z) < 0.04:
                continue
            w, d = rng.uniform(0.010, 0.030), rng.uniform(0.008, 0.02)
            S.add(BOX, T @ TRS((x, 0.007, z), s=(w, 0.009, d)), (SIYAH, KOYU, CELIK)[i % 3])
        for i in range(12):
            S.add(BOX, T @ TRS((-0.13 + i * 0.0235, 0.0036, 0.092), s=(0.012, 0.001, 0.012)), Mat(srgb((176, 140, 62)), 0.4, 0.6))
        S.add(BOX, T @ TRS((0.05, 0.009, 0), s=(0.05, 0.013, 0.05)), SIYAH if not yan else Mat(srgb((52, 34, 24)), 0.95, emi=(0.16, 0.05, 0.01)))
        if yan:
            S.add(CYL, T @ TRS((0.05, 0.0035, 0), s=(0.045, 0.0008, 0.045)), Mat(srgb((34, 30, 24)), 0.95, cast=False))
    q = sm(degis)
    bir(TRS((-0.62 * q, 0.004 + 0.10 * math.sin(PI * min(1, q * 1.2)) * (q < 0.83), 0.02 - 0.1 * q), ry(0.2 + 0.5 * q)), True)
    if q > 0.02:
        bir(TRS((0.72 * (1 - q), 0.004 + 0.06 * (1 - q), 0.02), ry(0.2)), False)


# ================================================================= YOL KENARI
def hendek(S, u):
    """gun: asfalt, hendek, otlar; hendekte kapali sari cihaz."""
    S.add(BOX, TRS((0, -0.35, -5.2), s=(80, 0.7, 7.0)), Mat(srgb((66, 68, 70)), 0.95, 0.0, pat="beton", scale=0.6))
    for i in range(16):
        S.add(BOX, TRS((-30 + i * 4, 0.004, -5.2), s=(1.8, 0.01, 0.14)), KREM)
    S.add(("uo_hendek", lambda: UC.m_yuzey(np.linspace(-24, 24, 180), np.linspace(-1.9, 22, 120),
          lambda X, Z: -0.62 * np.exp(-((Z - 0.6) / 1.15) ** 2) + 0.05 * np.sin(X * 1.7 + Z) * np.cos(Z * 1.3 - X * 0.6) + 0.035 * np.maximum(0, Z - 3) - 0.02)), E, CIM)
    S.add(BOX, TRS((0, -0.6, -40), s=(160, 1.0, 62)), CIM)
    rng = np.random.default_rng(9)
    for i in range(420):
        x, z = rng.uniform(-9, 9), rng.uniform(-1.6, 7)
        if abs(x - 0.1) < 0.7 and abs(z - 0.75) < 0.6:
            continue
        y = -0.62 * math.exp(-((z - 0.6) / 1.15) ** 2) + 0.035 * max(0, z - 3) - 0.04
        UC.ot(S, x, y, z, rng.uniform(0.7, 1.5), i)
    for i in range(12):
        UC.agac2(S, -26 + i * 5 + rng.uniform(-1, 1), 0, -14 - rng.uniform(0, 9), rng.uniform(4.5, 7.5), i % 3, 1)
    T = TRS((0.1, -0.44, 0.70), ry(0.5) @ rz(0.10))
    S.add(("uo_cihaz", lambda: santral.m_chamfer_box(0.50, 0.24, 0.26, 0.04)), T, Mat(srgb((178, 134, 34)), 0.75, 0.1))
    S.add(BOX, T @ TRS((0, 0.19, 0), s=(0.30, 0.025, 0.035)), SIYAH)
    for x in (-0.14, 0.14):
        S.add(BOX, T @ TRS((x, 0.15, 0), s=(0.025, 0.09, 0.035)), SIYAH)
    for x in (-0.27, 0.27):
        S.add(CYL, T @ TRS((x, 0, 0), rz(PI / 2), (0.045, 0.06, 0.045)), CELIK)
    yonca(S, T @ TRS((0, 0.0, 0.132)), 0.085)


def yonca(S, T, r):
    """sari uyari karesi ustunde uc kanatli isaret (z=0, +z)."""
    S.add(BOX, T @ TRS((0, 0, -0.002), s=(r * 2.4, r * 2.4, 0.004)), Mat(srgb((196, 158, 40)), 0.85, cast=False))
    m = Mat(srgb((26, 22, 28)), 0.9, cast=False)
    S.add(CYL, T @ TRS((0, 0, 0.002), rx(PI / 2), (r * 0.18, 0.003, r * 0.18)), m)
    def kan():
        o = []
        for k in range(3):
            a0 = PI / 2 + PI + k * 2 * PI / 3 - PI / 6
            for i in range(12):
                a, b = a0 + PI / 3 * i / 12, a0 + PI / 3 * (i + 1) / 12
                p = [(0.28 * math.cos(a), 0.28 * math.sin(a), 0), (math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0), (0.28 * math.cos(b), 0.28 * math.sin(b), 0)]
                for j in (0, 1, 2, 0, 2, 3):
                    o.append((*p[j], 0, 0, 1))
        return np.array(o, np.float32)
    S.add(("uo_yonca", kan), T @ TRS((0, 0, 0.003), s=(r, r, r)), m)


# ================================================================= HURDALIK
def paket(S, T, ac=0.0, parlak=0.0, u=0.0):
    """kursun kap: govde, kapak, uyari isareti. ac: kapak kayar; parlak: kaynaktan yayilan isinim cizgileri (gama)."""
    S.add(CYL, T @ TRS((0, 0.36, 0), s=(0.34, 0.72, 0.34)), KURSUN)
    for y in (0.08, 0.64):
        S.add(CYL, T @ TRS((0, y, 0), s=(0.365, 0.05, 0.365)), KOYU)
    q = sm(ac)
    S.add(CYL, T @ TRS((0.62 * q, 0.77 - 0.70 * q, 0.10 * q), rz(-1.25 * q), (0.36, 0.12, 0.36)), KURSUN)
    S.add(("uo_kulp", lambda: m_torus(0.10, 0.018, 24, 8)), T @ TRS((0.62 * q + 0.08 * q, 0.84 - 0.66 * q, 0.1 * q), rx(PI / 2) if q < 0.5 else rz(0.4)), CELIK)
    yonca(S, T @ TRS((0, 0.36, 0.350)), 0.13)
    if q > 0.5:
        S.add(CYL, T @ TRS((0, 0.725, 0), s=(0.12, 0.012, 0.12)), SIYAH)
        S.add(CYL, T @ TRS((0, 0.75, 0), s=(0.035, 0.05, 0.035)), CELIK)


def hurdalik(S, u, ac=0.0, kisi=True, isin=0.0):
    """aksam: hurda yiginlari, tel cit, baraka; ortada iki kursun kap."""
    S.add(BOX, TRS((0, -0.1, 0), s=(140, 0.2, 140)), Mat(srgb((104, 92, 76)), 0.98, 0.0, pat="beton", scale=0.35))
    rng = np.random.default_rng(21)
    for (cx, cz, R, H, n) in ((-6.2, -4.6, 3.2, 2.4, 130), (5.6, -5.4, 3.6, 2.8, 150), (-0.6, -8.2, 3.4, 1.8, 90)):
        for i in range(n):
            a, r = rng.uniform(0, 2 * PI), math.sqrt(rng.uniform(0, 1)) * R
            y = max(0.08, H * (1 - (r / R) ** 1.3) * rng.uniform(0.6, 1.0))
            R3 = ry(rng.uniform(0, 6)) @ rz(rng.uniform(-0.8, 0.8)) @ rx(rng.uniform(-0.6, 0.6))
            m = (PAS, PAS2, KOYU, CELIK, Mat(srgb((82, 104, 112)), 0.85, 0.2))[int(rng.integers(0, 5))]
            t = i % 4
            p = (cx + r * math.cos(a), y, cz + r * math.sin(a))
            if t == 0:
                S.add(CYL, TRS(p, R3, (0.07, rng.uniform(1.0, 2.4), 0.07)), m)
            elif t == 1:
                S.add(BOX, TRS(p, R3, (rng.uniform(0.7, 1.7), 0.05, rng.uniform(0.5, 1.1))), m)
            elif t == 2:
                S.add(CYL, TRS(p, R3, (0.30, rng.uniform(0.3, 0.8), 0.30)), m)
            else:
                S.add(("uo_hal", lambda: m_torus(0.34, 0.09, 24, 10)), TRS(p, R3), m)
        S.add(("uo_tepe", lambda: UC.m_yuzey(np.linspace(-1, 1, 40), np.linspace(-1, 1, 40), lambda X, Z: np.maximum(0, 1 - (X * X + Z * Z)) - 0.02)), TRS((cx, 0, cz), s=(R, H * 0.62, R)), PAS2)
    S.add(BOX, TRS((10.5, 1.4, -9.5), s=(5.0, 2.8, 3.2)), Mat(srgb((116, 120, 112)), 0.95, 0.0, pat="beton", scale=0.6))
    S.add(BOX, TRS((10.5, 2.88, -9.5), rx(0.06), (5.6, 0.10, 3.9)), PAS)
    S.add(BOX, TRS((9.6, 1.05, -7.88), s=(0.95, 2.1, 0.06)), KOYU)
    S.add(BOX, TRS((11.6, 1.6, -7.88), s=(0.9, 0.7, 0.05)), Mat(srgb((150, 120, 70)), 0.6, emi=(0.55, 0.36, 0.14)))
    for i in range(22):
        S.add(CYL_LO, TRS((-16 + i * 1.6, 1.1, -12), s=(0.04, 2.2, 0.04)), KOYU)
    for y in (0.4, 0.9, 1.4, 1.9):
        S.add(CYL_LO, align((-16, y, -12), (18, y, -12), 0.012), CELIK)
    for i in range(14):                                                    # arkada mahalle
        h = 5 + 5 * rng.uniform()
        S.add(BOX, TRS((-40 + i * 6.4, h / 2, -34 - 6 * (i % 2)), s=(5.0, h, 6)), Mat(srgb((128, 120, 110) if i % 2 else (112, 112, 116)), 0.95, 0.0, pat="beton", scale=0.5))
        for a in range(3):
            for b in range(int(h // 2.4)):
                L = rng.uniform() < 0.4
                S.add(BOX, TRS((-41.5 + i * 6.4 + a * 1.5, 1.6 + b * 2.4, -30.9 - 6 * (i % 2)), s=(0.8, 1.1, 0.06)), Mat(srgb((160, 128, 76)), 0.6, emi=(0.5, 0.33, 0.13)) if L else Mat(srgb((40, 48, 58)), 0.4))
    paket(S, TRS((-0.52, 0, 0.2), ry(0.25)), ac)
    paket(S, TRS((0.72, 0, -0.35), ry(-0.35)), 0.0)
    if kisi:
        DZ.insan(S, TRS((-1.85, 0, -0.35), ry(1.15)), ust=srgb((104, 78, 58)), alt=srgb((52, 54, 62)), eller=((-0.14, 0.92, 0.40), (0.16, 0.95 + 0.03 * math.sin(u * 3), 0.42)))
        DZ.insan(S, TRS((2.05, 0, 0.0), ry(-1.35)), ust=srgb((70, 86, 78)), alt=srgb((60, 56, 52)), sac=(0.10, 0.09, 0.08))
    if isin > 0.01:                                                        # gama: her yone giden ince dalgalar
        for i in range(9):
            a = 0.35 + 2.45 * i / 8
            d = np.array((math.cos(a), math.sin(a) * 0.75, 0.35 * math.sin(i * 2.1)))
            DZ.gama(S, np.array((-0.52, 0.80, 0.2)), d / np.linalg.norm(d), 2.6, u + i * 0.31, a=0.9 * isin, n=70, lam=0.22, amp=0.05, s=0.016)


# ================================================================= UC SORU
def _ev(S, T, k):
    S.add(BOX, T @ TRS((0, 0.16, 0), s=(0.30, 0.32, 0.28)), Mat(srgb(((186, 172, 150), (160, 120, 96), (150, 158, 160))[k % 3]), 0.95))
    S.add(("uo_cati", lambda: m_lathe([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], 4, False)), T @ TRS((0, 0.32, 0), ry(PI / 4), (0.25, 0.17, 0.25)), Mat(srgb((120, 62, 46)), 0.95))


def uc_soru(S, u, dol=(0, 0, 0), hl=-1, sec=0.0):
    """uc kaide: evler ve insan | koruma binasi kesiti | ust uste kalkanlar; arkalarinda 0..7 cam sutunlar. sec: en yuksek sutun parlar."""
    zemin(S)
    mx = max(range(3), key=lambda i: dol[i])
    for i, x in enumerate((-3.2, 0.0, 3.2)):
        b = 1.0 if hl in (-1, i) else 0.55
        S.add(CYL, TRS((x, 0.28, 0), s=(1.18, 0.56, 1.18)), Mat(srgb((96, 100, 104)), 0.9, 0.0, pat="beton", scale=1.0))
        S.add(("uo_halka", lambda: m_torus(1.18, 0.035, 72, 10)), TRS((x, 0.56, 0)), Mat(srgb((150, 120, 60)), 0.5, 0.4, emi=(0.30 * (hl == i) + 0.02, 0.16 * (hl == i) + 0.01, 0.02)))
        T = TRS((x, 0.56, 0))
        if i == 0:
            S.add(CYL, T @ TRS((0, 0.02, 0), s=(1.05, 0.04, 1.05)), CIM)
            for k, (a, z) in enumerate(((-0.55, -0.35), (0.05, -0.55), (0.60, -0.20), (-0.15, 0.10))):
                _ev(S, T @ TRS((a, 0.04, z), ry(0.3 * k)), k)
            DZ.insan(S, T @ TRS((0.38, 0.04, 0.52), ry(-0.3), (0.34, 0.34, 0.34)), ust=srgb((70, 98, 128)), alt=srgb((44, 48, 60)))
            DZ.insan(S, T @ TRS((-0.50, 0.04, 0.55), ry(0.4), (0.34, 0.34, 0.34)), ust=srgb((170, 110, 60)), alt=srgb((60, 64, 74)))
        elif i == 1:
            S.add(("uo_kab", lambda: _m_yarim(0.72, 0.95)), T, Mat(srgb((160, 156, 146)), 0.9, 0.0, pat="beton", scale=1.2))
            S.add(("uo_kap", lambda: m_lathe([(0.0, 0.0), (0.7, 0.10), (1.0, 0.30), (1.0, 1.7), (0.7, 1.95), (0.0, 2.05)], 32)), T @ TRS((0, 0.10, -0.06), s=(0.24, 0.42, 0.24)), CELIK)
            S.add(CYL, T @ TRS((0, 0.42, -0.06), s=(0.246, 0.30, 0.246)), Mat(srgb((196, 110, 44)), 0.6, emi=(0.42, 0.17, 0.03)))
            for s in (-1, 1):
                S.add(CYL, T @ TRS((s * 0.48, 0.42, -0.1), s=(0.10, 0.70, 0.10)), KOYU)
        else:
            for k in range(4):
                S.add(("uo_kalkan", lambda: santral.m_chamfer_box(0.92, 0.92, 0.07, 0.03)), T @ TRS((-0.20 + 0.13 * k, 0.50, -0.55 + 0.36 * k), ry(-0.35)), Mat(srgb(((92, 118, 132), (92, 118, 132), (120, 134, 120), (168, 132, 62))[k]), 0.5, 0.2, alpha=(1, 0.95, 0.9, 0.85)[k]))
        S.add(BOX, TRS((x, 0.75, -1.9), s=(0.70, 1.5, 0.50)), KIR)
        h = 2.4
        S.add(BOX, TRS((x, 1.5 + h / 2, -1.9), s=(0.62, h, 0.42)), Mat(srgb((150, 168, 178)), 0.15, 0.0, alpha=0.18))
        d = clamp(dol[i] / 7.0) * h
        if d > 0.01:
            c = srgb(RENK[int(round(max(1, min(7, dol[i]))))])
            g = 0.22 + 0.35 * sm(sec) * (i == mx)
            S.add(BOX, TRS((x, 1.5 + d / 2, -1.9), s=(0.54, d, 0.36)), Mat(c, 0.6, emi=tuple(g * v for v in c)))
        for k in range(8):
            S.add(BOX, TRS((x + 0.38, 1.5 + h * k / 7, -1.70), s=(0.12, 0.016, 0.02)), CELIK)
    S.light((-4, 6.0, 6), 17, (0.95, 0.97, 1.0), 0.9)
    S.light((5, 5.0, 6), 14, (1.0, 0.94, 0.84), 0.65)


def _m_yarim(r, h, n=40):
    """arka yarisi duran kubbeli kabuk (z<0), +z yonu acik."""
    o = []
    prof = [(r, 0), (r, h)] + [(r * math.cos(a), h + r * 0.75 * math.sin(a)) for a in np.linspace(0.12, PI / 2, 12)]
    for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
        for i in range(n):
            a, b = PI + PI * i / n, PI + PI * (i + 1) / n
            P = [(r0 * math.cos(a), y0, r0 * math.sin(a)), (r0 * math.cos(b), y0, r0 * math.sin(b)), (r1 * math.cos(b), y1, r1 * math.sin(b)), (r1 * math.cos(a), y1, r1 * math.sin(a))]
            c = (a + b) / 2
            nr = np.array((math.cos(c), max(0, (y0 + y1) / 2 - h) / r, math.sin(c)))
            nr = nr / np.linalg.norm(nr)
            for s, d in ((1, 0.0), (-1, 0.07)):
                q = [(p[0] * (1 - d), p[1], p[2] * (1 - d)) for p in P]
                for j in ((0, 1, 2, 0, 2, 3) if s < 0 else (0, 2, 1, 0, 3, 2)):
                    o.append((*q[j], *(nr * s)))
    return np.array(o, np.float32)


# ================================================================= IP CAMBAZI
def cambaz(S, u, k):
    """ip uzerinde yuruyen kisi (k 0..1 yol); alttaki agda buyuk yirtik."""
    zemin(S, (74, 78, 86))
    for s in (-1, 1):
        S.add(CYL, TRS((s * 5.0, 2.2, 0), s=(0.11, 4.4, 0.11)), CELIK)
        S.add(BOX, TRS((s * 5.3, 4.36, 0), s=(1.1, 0.08, 0.9)), AH)
    x = -4.0 + 8.0 * clamp(k)
    y = 4.35 - 0.16 * (1 - (x / 5) ** 2)
    S.add(CYL_LO, align((-5, 4.36, 0), (x, y, 0), 0.018), KREM)
    S.add(CYL_LO, align((x, y, 0), (5, 4.36, 0), 0.018), KREM)
    eg = 0.06 * math.sin(u * 2.3)
    T = TRS((x, y, 0), rx(eg) @ ry(PI / 2))
    DZ.insan(S, T, ust=srgb((150, 62, 48)), alt=srgb((40, 44, 58)), yuru=u * 2.0, eller=((-0.42, 1.12, 0.22), (0.42, 1.12, 0.22)))
    S.add(CYL_LO, T @ align((-2.0, 1.06, 0.24), (2.0, 1.06, 0.24), 0.018), SARI)
    IPM = Mat(srgb((150, 150, 140)), 0.95)
    def yy(a, b):
        return 1.55 - 0.45 * (1 - (a / 4.4) ** 2) * (1 - (b / 1.7) ** 2) + 0.02 * math.sin(u * 1.4 + a)
    def yirt(a, b):
        return ((a - 0.4) / 1.35) ** 2 + ((b + 0.1) / 0.95) ** 2 < 1
    def cizg(P):
        for p, q in zip(P[:-1], P[1:]):
            if not (yirt(p[0], p[2]) or yirt(q[0], q[2])):
                S.add(CYL_LO, align(p, q, 0.011), IPM)
    A = np.linspace(-4.4, 4.4, 41)
    B = np.linspace(-1.7, 1.7, 17)
    for b in B:
        cizg([(a, yy(a, b), b) for a in A])
    for a in A:
        cizg([(a, yy(a, b), b) for b in B])
    for i in range(9):                                                     # sarkan ip uclari
        t = 2 * PI * i / 9
        a, b = 0.4 + 1.30 * math.cos(t), -0.1 + 0.90 * math.sin(t)
        S.add(CYL_LO, align((a, yy(a, b), b), (a - 0.10 * math.cos(t), yy(a, b) - 0.42 - 0.12 * (i % 3), b), 0.011), IPM)
    for s in (-1, 1):
        for a in (-4.4, 4.4):
            S.add(CYL, TRS((a, 0.8, s * 1.75), s=(0.05, 1.6, 0.05)), KOYU)
    S.light((-3, 7, 6), 16, (1.0, 0.95, 0.86), 0.9)
    S.light((4, 5, 6), 14, (0.9, 0.95, 1.0), 0.6)


# ================================================================= TERK EDILMIS KLINIK
def klinik(S, u, bas=True):
    """bos oda: dokulen sivalar, kirik pencere, kollu tedavi cihazi; bas=False: cihaz basi sokulmus."""
    S.add(BOX, TRS((0, -0.05, 0), s=(14, 0.1, 14)), Mat(srgb((112, 106, 96)), 0.95, 0.0, pat="beton", scale=0.9))
    S.add(BOX, TRS((0, 1.7, -3.6), s=(14, 3.4, 0.1)), Mat(srgb((128, 138, 128)), 0.97, 0.0, pat="beton", scale=0.5))
    S.add(BOX, TRS((-4.8, 1.7, 0), s=(0.1, 3.4, 14)), Mat(srgb((120, 130, 122)), 0.97, 0.0, pat="beton", scale=0.5))
    rng = np.random.default_rng(3)
    for i in range(18):
        S.add(CYL, TRS((rng.uniform(-4, 5), rng.uniform(0.2, 3.1), -3.545), rx(PI / 2), (rng.uniform(0.08, 0.36), 0.008, rng.uniform(0.06, 0.24))), Mat(srgb((150, 142, 126)), 0.98, cast=False))
        S.add(BOX, TRS((rng.uniform(-4, 4), 0.02, rng.uniform(-3, 2.5)), ry(i), (rng.uniform(0.05, 0.22), 0.03, rng.uniform(0.05, 0.18))), BET)
    S.add(BOX, TRS((2.9, 1.9, -3.53), s=(1.7, 1.2, 0.04)), Mat(srgb((130, 146, 160)), 0.5, emi=(0.34, 0.40, 0.46)))
    for x in (2.05, 2.9, 3.75):
        S.add(BOX, TRS((x, 1.9, -3.49), s=(0.06, 1.25, 0.06)), KREM)
    S.light((2.6, 2.0, -2.0), 6.5, (0.80, 0.90, 1.0), 0.9)
    G = Mat(srgb((158, 162, 156)), 0.7, 0.1)
    S.add(("uo_gov", lambda: santral.m_chamfer_box(0.95, 2.1, 0.75, 0.08)), TRS((-1.6, 1.05, -2.3)), G)
    S.add(CYL, TRS((-1.6, 1.55, -1.72), rx(PI / 2), (0.36, 0.45, 0.36)), KOYU)
    S.add(("uo_kol", lambda: santral.m_chamfer_box(0.30, 1.5, 0.30, 0.05)), TRS((-1.6, 2.05, -1.35)), G)
    S.add(("uo_kol2", lambda: santral.m_chamfer_box(0.30, 0.30, 0.95, 0.05)), TRS((-1.6, 2.72, -1.0)), G)
    if bas:
        S.add(CYL, TRS((-1.6, 2.42, -0.60), s=(0.30, 0.50, 0.30)), KURSUN)
        S.add(CYL, TRS((-1.6, 2.13, -0.60), s=(0.18, 0.10, 0.18)), KOYU)
    else:
        for a in range(5):
            S.add(CYL_LO, align((-1.6 + 0.05 * a - 0.1, 2.60, -0.62), (-1.62 + 0.09 * a - 0.18, 2.25 - 0.05 * (a % 3), -0.55), 0.012), (KIRMIZI, SIYAH, SARI)[a % 3])
    S.add(BOX, TRS((-1.6, 0.75, 0.1), s=(0.62, 0.10, 2.0)), Mat(srgb((70, 74, 80)), 0.95))
    S.add(BOX, TRS((-1.6, 0.36, 0.1), s=(0.30, 0.70, 0.60)), G)
    S.add(BOX, TRS((1.4, 0.45, -2.9), rz(0.32), (0.5, 0.9, 0.45)), AH)


def mavi_toz(S, u, a=1.0):
    """karanlik masa: acilmis kucuk metal kapsul ve mavi parildayan toz."""
    S.items = []
    S.add(BOX, TRS((0, -0.02, 0), s=(2.4, 0.04, 1.6)), Mat(srgb((82, 62, 48)), 0.9, 0.0, pat="ahsap", scale=3.0))
    T = TRS((-0.10, 0.035, -0.02), rz(1.42) @ rx(0.4))
    S.add(CYL, T, CELIK) if False else None
    S.add(CYL, TRS((-0.13, 0.036, -0.03), ry(0.5) @ rz(PI / 2), (0.036, 0.075, 0.036)), CELIK)
    S.add(CYL, TRS((-0.093, 0.036, -0.05), ry(0.5) @ rz(PI / 2), (0.024, 0.010, 0.024)), SIYAH)
    rng = np.random.default_rng(8)
    g = a * (0.85 + 0.15 * math.sin(u * 1.7))
    for i in range(170):
        r = abs(rng.normal(0, 0.034))
        t = rng.uniform(0, 2 * PI)
        s = rng.uniform(0.0014, 0.0038)
        S.add(BOX, TRS((0.0 + 1.5 * r * math.cos(t), s * 0.6 + max(0, 0.008 - r * 0.2), 0.0 + r * math.sin(t)), ry(i) @ rx(i * 0.7), (s, s, s)), Mat(srgb((90, 140, 176)), 0.7, emi=(0.05 * g, 0.42 * g, 0.95 * g)))
    S.light((0.0, 0.07, 0.03), 0.55, (0.25, 0.60, 1.0), 1.1 * g)


# ================================================================= YAKIT TESISI: TANK
def cokelti(S, u, isi=0.0):
    """silindir tank, ustunde huni ve merdiven; isi: mavi parilti."""
    S.add(BOX, TRS((0, -0.1, 0), s=(30, 0.2, 30)), Mat(srgb((116, 122, 122)), 0.85, 0.0, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 3, -4.2), s=(30, 6.2, 0.2)), Mat(srgb((130, 138, 138)), 0.95, 0.0, pat="beton", scale=0.4))
    for i in range(4):
        S.add(CYL, TRS((0, 3.3 + i * 0.36, -3.95), rz(PI / 2), (0.08, 30, 0.08)), (CELIK, KOYU, SARI, CELIK)[i])
    G = Mat(srgb((150, 172, 184)), 0.18, 0.0, alpha=0.30)
    S.add(CYL, TRS((0, 1.55, 0), s=(0.80, 1.6, 0.80)), G)
    f = 0.85 + 0.15 * math.sin(u * 9)
    S.add(CYL, TRS((0, 1.35, 0), s=(0.74, 1.15, 0.74)), Mat(srgb((120, 116, 60)) if isi < 0.05 else (0.10, 0.22, 0.36), 0.5, alpha=0.75, emi=(0.02, 0.32 * isi * f, 0.95 * isi * f)))
    for y in (0.72, 2.38):
        S.add(CYL, TRS((0, y, 0), s=(0.88, 0.10, 0.88)), CELIK)
    for a in range(4):
        t = PI / 4 + a * PI / 2
        S.add(CYL, TRS((0.78 * math.cos(t), 0.35, 0.78 * math.sin(t)), s=(0.06, 0.72, 0.06)), CELIK)
    S.add(("uo_huni", lambda: m_lathe([(0.10, 0.0), (0.12, 0.35), (0.42, 0.75), (0.40, 0.75), (0.10, 0.36), (0.08, 0.0)], 32)), TRS((0, 2.42, 0)), CELIK)
    S.add(CYL, align((0.8, 1.2, 0), (3.4, 1.2, -1.2), 0.07), CELIK)
    S.add(CYL, TRS((3.6, 1.1, -1.3), s=(0.55, 2.0, 0.55)), CELIK)
    S.add(BOX, TRS((-1.7, 0.75, 0.1), s=(1.1, 0.06, 1.0)), KOYU)
    for x in (-2.2, -1.2):
        for z in (-0.35, 0.55):
            S.add(CYL, TRS((x, 0.36, z), s=(0.03, 0.75, 0.03)), KOYU)
    S.light((-4, 4.5, 4), 13, (0.95, 0.97, 1.0), 0.9 - 0.45 * isi)
    if isi > 0.01:
        S.light((0, 1.5, 1.3), 6.0, (0.25, 0.60, 1.0), 1.7 * isi * f)


# ================================================================= GRAFIT REAKTOR (hava sogutmali)
def pil(S, u, kor=0.0, ins=True):
    """grafit yuz: yatay kanal agizlari; ortadakiler yanar. onunde asansorlu platform."""
    S.add(BOX, TRS((0, -0.1, 4), s=(40, 0.2, 26)), Mat(srgb((104, 106, 106)), 0.9, 0.0, pat="beton", scale=0.4))
    S.add(BOX, TRS((0, 5.0, -1.3), s=(11.0, 10.4, 2.4)), Mat(srgb((74, 76, 80)), 0.9, 0.05, pat="beton", scale=0.7))
    for s in (-1, 1):
        S.add(BOX, TRS((s * 7.2, 5.0, -0.6), s=(3.4, 10.4, 3.8)), BET)
    S.add(BOX, TRS((0, 10.6, -0.6), s=(18, 1.0, 3.8)), BET)
    n = 0
    for i in range(20):
        for j in range(17):
            x, y = -4.94 + i * 0.52, 0.72 + j * 0.54
            d = math.hypot((x - 0.5) / 2.7, (y - 5.3) / 2.1)
            f = clamp(kor * 1.5 - d * 0.9) * (0.75 + 0.25 * math.sin(u * 6 + i * 1.7 + j * 2.9))
            S.add(CYL_LO, TRS((x, y, -0.09), rx(PI / 2), (0.125, 0.06, 0.125)), Mat((0.02, 0.02, 0.022), 0.9) if f < 0.02 else Mat((0.25, 0.09, 0.03), 0.9, emi=(1.05 * f, 0.36 * f, 0.05 * f)))
            if f > 0.35 and (i * 7 + j * 3) % 3 == 0:
                h = 0.40 * f * (1 + 0.25 * math.sin(u * 13 + n))
                S.add(("uo_alev", lambda: m_lathe([(0.0, 0.0), (1.0, 0.16), (0.7, 0.5), (0.0, 1.0)], 12)), TRS((x, y - 0.03, 0.06), rx(0.25), (0.10, h, 0.07)), Mat((0.4, 0.14, 0.03), 0.6, emi=(1.1, 0.46, 0.08), alpha=0.72))
            n += 1
    yp = 3.2
    for s in (-1, 1):
        S.add(BOX, TRS((s * 5.0, 5.2, 1.5), s=(0.18, 10.4, 0.22)), SARI)
    S.add(BOX, TRS((0, yp, 1.6), s=(9.9, 0.16, 1.5)), KOYU)
    for y in (0.5, 1.0):
        S.add(CYL_LO, align((-4.9, yp + y, 2.3), (4.9, yp + y, 2.3), 0.03), SARI)
    for i in range(9):
        S.add(CYL_LO, TRS((-4.9 + i * 1.225, yp + 0.5, 2.3), s=(0.03, 1.0, 0.03)), SARI)
    if ins:
        for x, a in ((-2.2, 0.35), (1.9, -0.3)):
            DZ.insan(S, TRS((x, yp + 0.08, 1.55), ry(PI + a)), ust=srgb((186, 182, 170)), alt=srgb((170, 168, 158)), sac=(0.3, 0.3, 0.28))
    if kor > 0.01:
        S.light((0.5, 5.3, 1.6), 8.5, (1.0, 0.50, 0.18), 1.6 * kor * (0.9 + 0.1 * math.sin(u * 8)))
    S.light((-5, 8, 9), 20, (0.9, 0.95, 1.0), 0.7)
    S.light((6, 5, 10), 18, (1.0, 0.95, 0.86), 0.45)


# ================================================================= ATIK TANKI (kesit)
def atik_tanki(S, u, su=1.0, isi=0.0, tp=None):
    """yer alti beton cukurunda tank; su: ceket seviyesi 0..1; isi: tuz tortusu; tp: patlamadan sonra gecen sn."""
    p = tp is not None and tp >= 0
    TOP = Mat(srgb((98, 80, 60)), 0.98, 0.0, pat="beton", scale=0.4)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 11.0, -3.6, -2.6), s=(12.4, 7.2, 8.0)), TOP)
        S.add(BOX, TRS((s * 11.0, 0.05, -2.6), s=(12.4, 0.16, 8.0)), CIM)
        S.add(BOX, TRS((s * 4.45, -3.3, -2.4), s=(0.7, 6.6, 7.4)), BET)
    S.add(BOX, TRS((0, -7.0, -2.6), s=(34, 1.0, 8.0)), BET)
    S.add(BOX, TRS((0, -3.6, -6.3), s=(9.6, 7.2, 0.6)), BET)
    S.add(BOX, TRS((0, -0.2, -24), s=(120, 0.4, 35)), CIM)
    t = max(0.0, tp) if p else 0.0
    kt = TRS((0.4 * t, 0.45 + (13 * t - 4.9 * t * t if p else 0), -2.4), rz(0.9 * t) @ rx(0.5 * t)) if not p or 13 * t - 4.9 * t * t > -1 else None
    if kt is not None:
        S.add(("uo_plaka", lambda: santral.m_chamfer_box(9.6, 0.8, 7.0, 0.1)), kt, BET)
    if su > 0.01 and not p:
        S.add(BOX, TRS((0, -6.5 + 2.6 * su, -2.6), s=(8.1, 5.2 * su, 6.6)), Mat(srgb((40, 104, 128)), 0.5, alpha=0.13))
        S.add(BOX, TRS((0, -6.5 + 5.2 * su, -2.6), s=(8.1, 0.03, 6.6)), Mat(srgb((74, 134, 152)), 0.35, pat="su", scale=0.6, alpha=0.55))
    if not p:
        ce = Mat(srgb((140, 146, 150)), 0.5, 0.6, pat="fircali", scale=2.0)
        S.add(("uo_tank", lambda: UC.m_govde and _m_yarim_tank(2.9, 5.0)), TRS((0, -6.45, -2.4)), ce)
        h = 3.6 - 1.7 * clamp(isi)
        tz = (0.30 + 0.55 * isi, 0.22 + 0.06 * isi, 0.10)
        S.add(("uo_yarim_dolu", lambda: _m_yarim_dolu(1.0)), TRS((0, -6.40, -2.4), s=(2.78, h, 2.78)), Mat(tz, 0.85, 0.0, pat="beton", scale=2.0, emi=(0.85 * isi ** 2, 0.26 * isi ** 2, 0.03 * isi ** 2)))
        for i in range(int(26 * clamp(isi * 1.4) * (1 - 0.5 * isi))):
            f = (u * 0.35 + i * 0.137) % 1
            S.particle((-2.2 + 4.4 * ((i * 0.618) % 1), -6.4 + h + 2.2 * f, -1.9), 0.55 + 0.7 * f, (0.72, 0.74, 0.76, 0.20 * math.sin(PI * f)), kind=1, seed=i * 0.9, rot=i + u * 0.2)
    if isi > 0.05 and not p:
        S.light((0, -4.2, 0.6), 7.0, (1.0, 0.48, 0.16), 1.0 * isi)
    if p:
        rng = np.random.default_rng(17)
        for i in range(90):
            v = np.array((rng.normal(0, 3.4), rng.uniform(7, 19), rng.normal(0, 2.6)))
            q = np.array((rng.uniform(-3, 3), -1.0, -2.4)) + v * t + np.array((0, -4.9 * t * t, 0))
            if q[1] < 0.1 and v[1] - 9.8 * t < 0:
                q[1] = 0.12
            w = rng.uniform(0.15, 0.8)
            S.add(BOX, TRS(tuple(q), rx(i + t * 3 * rng.uniform()) @ ry(i), (w, w * 0.5, w * 0.8)), (BET, PAS2, KOYU)[i % 3])
        for i in range(170):
            r = rng.uniform(0, 1) ** 0.6 * (2.6 + 4.6 * (1 - math.exp(-t * 0.9)))
            a = rng.uniform(0, 2 * PI)
            yy = rng.uniform(0, 1) * (3 + 15 * (1 - math.exp(-t * 0.7)))
            r *= 0.55 + 0.6 * yy / 15
            g = rng.uniform(0.34, 0.50)
            S.particle((r * math.cos(a) + 0.5 * t, -2.5 + yy, -2.6 + r * math.sin(a) * 0.6), 2.0 + 2.6 * (1 - math.exp(-t)) + rng.uniform(), (g * 1.05, g, g * 0.94, 0.55 * min(1, t * 5)), kind=1, seed=i * 0.7, rot=i + t * 0.1)
        S.light((0, 1.0, 1.0), 14, (1.0, 0.55, 0.22), 1.6 * math.exp(-t * 2.2))


def _m_yarim_tank(r, h, n=48):
    """on yarisi kesilmis silindir (z<0 duvar) + taban halkasi."""
    o = []
    for i in range(n):
        a, b = PI + PI * i / n, PI + PI * (i + 1) / n
        for R, s in ((r, 1), (r - 0.10, -1)):
            P = [(R * math.cos(a), 0, R * math.sin(a)), (R * math.cos(b), 0, R * math.sin(b)), (R * math.cos(b), h, R * math.sin(b)), (R * math.cos(a), h, R * math.sin(a))]
            c = (a + b) / 2
            for j in ((0, 2, 1, 0, 3, 2) if s > 0 else (0, 1, 2, 0, 2, 3)):
                o.append((*P[j], s * math.cos(c), 0, s * math.sin(c)))
        for y, s in ((h, 1), (0.0, 1), (0.10, 1)):
            q = 0.0 if y < h else r - 0.10
            P = [(q * math.cos(a), y, q * math.sin(a)), (q * math.cos(b), y, q * math.sin(b)), (r * math.cos(b), y, r * math.sin(b)), (r * math.cos(a), y, r * math.sin(a))]
            for j in (0, 1, 2, 0, 2, 3):
                o.append((*P[j], 0, 1, 0))
    for s in (-1, 1):
        x0, x1 = sorted((s * (r - 0.10), s * r))
        P = [(x0, 0, 0), (x1, 0, 0), (x1, h, 0), (x0, h, 0)]
        for j in (0, 1, 2, 0, 2, 3):
            o.append((*P[j], 0, 0, 1))
    return np.array(o, np.float32)


def _m_yarim_dolu(r, n=48):
    """yarim silindir dolgu: ust yuz ve on kesit yuzu."""
    o = []
    for i in range(n):
        a, b = PI + PI * i / n, PI + PI * (i + 1) / n
        for p in ((0, 1, 0), (r * math.cos(b), 1, r * math.sin(b)), (r * math.cos(a), 1, r * math.sin(a))):
            o.append((*p, 0, 1, 0))
    P = [(-r, 0, 0), (r, 0, 0), (r, 1, 0), (-r, 1, 0)]
    for j in (0, 1, 2, 0, 2, 3):
        o.append((*P[j], 0, 0, 1))
    return np.array(o, np.float32)


# ================================================================= SINIR VE SUTUNLAR (1 birim yukseklik = 30.000 TBq)
def sutunlar(S, u, kc=1.0, kf=1.0):
    """yarim saydam sinir levhasi y=1; Cernobil sutunu 32.3 birim, Fukusima onda biri."""
    zemin(S, (92, 98, 104), 240, 0.10)
    h = 32.3 * sm(kc)
    for x, y, c, k in ((-3.2, max(0.02, h), RENK[7], "c"), (3.2, max(0.02, 3.23 * sm(kf)), RENK[6], "f")):
        r = srgb(c)
        S.add(CYL, TRS((x, y / 2, 0), s=(1.25, y, 1.25)), Mat(r, 0.72, 0.0, pat="beton", scale=0.5, emi=tuple(0.16 * v for v in r)))
        for i in range(1, int(y) + 1):
            S.add(("uo_cizgi", lambda: m_torus(1.255, 0.022, 64, 8)), TRS((x, i, 0)), KOYU)
        S.add(CYL, TRS((x, 0.04, 0), s=(1.6, 0.08, 1.6)), KIR)
    S.add(BOX, TRS((0, 1.0, 0), s=(12.5, 0.03, 4.6)), Mat(srgb((214, 170, 80)), 0.5, alpha=0.34, emi=(0.22, 0.14, 0.03)))
    for z in (-2.3, 2.3):
        S.add(CYL_LO, align((-6.25, 1.0, z), (6.25, 1.0, z), 0.03), Mat(srgb((214, 170, 80)), 0.5, emi=(0.5, 0.32, 0.06)))
    S.light((-6, 9, 12), 30, (0.95, 0.97, 1.0), 0.9)
    S.light((8, 6, 12), 26, (1.0, 0.94, 0.84), 0.6)
    S.light((-6, 26, 10), 30, (0.95, 0.97, 1.0), 0.8)


# ================================================================= KAVANOZLAR (masa)
def kavanoz(S, u, k):
    """solda cok, sagda az katlanmis kagit; k 0..1 dolus."""
    S.add(BOX, TRS((0, -0.02, 0), s=(2.4, 0.04, 1.4)), Mat(srgb((104, 78, 56)), 0.88, 0.0, pat="ahsap", scale=3.0))
    CAM = Mat(srgb((160, 180, 188)), 0.10, 0.0, alpha=0.16)
    rng = np.random.default_rng(2)
    for x, n in ((-0.20, 64), (0.20, 7)):
        S.add(CYL, TRS((x, 0.13, 0), s=(0.115, 0.26, 0.115)), CAM)
        for y in (0.004, 0.258):
            S.add(("uo_hlk", lambda: m_torus(0.115, 0.005, 48, 10)), TRS((x, y, 0)), Mat(srgb((170, 188, 194)), 0.2, 0.0, alpha=0.6))
        for i in range(n):
            r, a = 0.080 * math.sqrt(rng.uniform()), rng.uniform(0, 2 * PI)
            yh = 0.012 + 0.0030 * i
            f = clamp(k * 1.15 * n - i) if n > 10 else clamp(k * 1.15 * n - i)
            if f <= 0:
                continue
            S.add(BOX, TRS((x + r * math.cos(a), yh + (1 - sm(f)) * 0.40, r * math.sin(a)), ry(i * 1.3) @ rz(rng.uniform(-0.5, 0.5)) @ rx(rng.uniform(-0.4, 0.4)), (0.060, 0.004, 0.034)), KAGIT if i % 5 else Mat(srgb((178, 160, 110)), 0.95, pat="kagit", scale=5.0))


def pelet(S, u, ac=0.0):
    """masada yakit tabletleri ve kesik cubuk."""
    S.add(BOX, TRS((0, -0.01, 0), s=(1.2, 0.02, 0.8)), Mat(srgb((62, 68, 76)), 0.85, 0.1, pat="fircali", scale=3.0))
    for i in range(5):
        S.add(("uo_pel", lambda: santral and m_lathe([(0.0, 0.0), (0.88, 0.0), (1.0, 0.10), (1.0, 2.3), (0.88, 2.4), (0.0, 2.4)], 40)), TRS((-0.055 + i * 0.026 + 0.004 * math.sin(i * 5), 0.0, 0.022 * math.sin(i * 2.1)), s=(0.0082, 0.0082, 0.0082)), Mat(srgb((48, 48, 52)), 0.55, 0.2))
    S.add(("uo_zarf", lambda: m_tube(np.array([(-0.2, 0, 0), (0.2, 0, 0)], float), 0.0095, 32)), TRS((0.05, 0.0095, -0.05), ry(0.16)), CELIK)


def m_leke(tohum, n=40):
    """yatay, duzensiz kenarli leke (yaricap ~1): golet ve orman haritasi icin."""
    g = np.random.default_rng(tohum)
    f = [(k, g.uniform(0, 2 * PI), 0.26 / k) for k in range(2, 8)]
    R = [1 + sum(a * math.sin(k * 2 * PI * i / n + b) for k, b, a in f) for i in range(n + 1)]
    R[-1] = R[0]
    o = []
    for i in range(n):
        a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n
        for q in ((0, 0, 0), (R[i + 1] * math.cos(b), 0, R[i + 1] * math.sin(b)), (R[i] * math.cos(a), 0, R[i] * math.sin(a))):
            o.append((*q, 0, 1, 0))
    return np.array(o, np.float32)
