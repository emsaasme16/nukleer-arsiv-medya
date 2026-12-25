"""Bolum 12 modelleri (Cernobil 1986): dikleşen yokus ve araba, fren pedali, kontrol cubugu kanali (INSAG-7 Sekil 1: 7 m kalp,
altta ve ustte 1,25 m su, arada grafit uc), cubuklu kalp kesiti, kalkan kapak, helikopter, Pripyat, itfaiyeci esyasi, inek,
tiroit, ilk ortu ve celik kemer, mektup, terazi, durdurma dugmesi. Sayilar kaynaklar.md'den; gerisi sade. Logo/yazi yok (2026-12-25)."""
import math
import numpy as np
from gercekci import *
import santral, cernobil as CE, rbmk as RB, uc_mil as UM, cevre

E = np.eye(4)
CIM = Mat(srgb((74, 86, 54)), 1.0, 0.0, pat="cim", scale=0.05)
ASF = Mat(srgb((56, 56, 58)), 0.95, 0.0, pat="asfalt", scale=0.6)
CIZ = Mat(srgb((190, 188, 178)), 0.85)
CELIK = Mat(srgb((150, 156, 162)), 0.6, 0.4, pat="fircali", scale=0.8)
KOYU = Mat(srgb((52, 55, 60)), 0.75, 0.2)
SIYAH = Mat(srgb((26, 26, 28)), 0.8)
AHSAP = Mat(srgb((134, 102, 70)), 0.85, 0.0, pat="ahsap", scale=2.0)
EMICI = Mat(srgb((58, 104, 78)), 0.6, 0.2, pat="fircali", scale=1.0)
GRAF = Mat(srgb((158, 158, 164)), 0.75, 0.0, pat="beton", scale=1.2)
SU = Mat(srgb((52, 132, 186)), 0.5, 0.0, alpha=0.40)


def clamp(x):
    return max(0.0, min(1.0, x))


def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def m_yuzey(xs, zs, f):
    """y = f(x, z) yuzeyi; normaller sayisal turevden."""
    X, Z = np.meshgrid(np.asarray(xs, float), np.asarray(zs, float), indexing="ij")
    Y = f(X, Z)
    e = 0.5
    N = np.stack([f(X - e, Z) - f(X + e, Z), np.full_like(X, 2 * e), f(X, Z - e) - f(X, Z + e)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V = np.concatenate([np.stack([X, Y, Z], -1), N], -1).astype(np.float32)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, c, b, a, d, c], 2).reshape(-1, 6)


def agac2(S, x, y, z, h, tur=1, lod=0):
    """cevre.py'nin dalli agaci. tur 0 igne yaprakli, 1 yaprakli."""
    v = int(abs(x * 7 + z * 13)) % cevre.NV
    M = TRS((x, y, z), ry(x * 3.7 + z), h)
    for p, i in (("yap", 0), ("odun", 1)):
        if i == 1 and len(cevre._proto(tur, lod, v)[1]) == 0:
            continue
        S.add(("uc_ag_%s%d%d%d" % (p, tur, lod, v), lambda i=i, tur=tur, lod=lod, v=v: np.asarray(cevre._proto(tur, lod, v)[i], np.float32)), M,
              cevre.KABUK if i else cevre.YAPRAK2[(v % 2) if tur == 0 else 2 + v % 4])


def ot(S, x, y, z, s, k=0):
    k = k % 4
    S.add(("uc_ot%d" % k, lambda k=k: np.asarray(cevre._proto_ot(k, 9, 0.45, 0.3, 0.02), np.float32)), TRS((x, y - 0.02, z), ry(x * 5 + z), s), Mat(srgb(((92, 116, 50), (104, 122, 56), (84, 106, 48), (112, 124, 62))[k]), 0.95, pat="ot2"))


def _m_ufuk():
    return cevre.m_ridge(1500.0, 20.0, 210.0, 7)


# ================================================================= YOKUS
def yol_y(x):
    x = np.asarray(x, float)
    return np.where(x < 0, 0.0, np.where(x < 230, -x * x / 1000.0, -52.9 - 0.46 * (x - 230)))


def egim(x):
    return 0.0 if x < 0 else (x / 500.0 if x < 230 else 0.46)


def _arazi(X, Z):
    d = np.clip((np.abs(Z) - 7.0) / 60.0, 0, 1)
    dalga = 7 * np.sin(X * 0.021 + 1.3) * np.sin(Z * 0.017) + 3 * np.sin(X * 0.06 + Z * 0.045)
    return yol_y(X) - 0.12 + d * d * (3 - 2 * d) * (dalga + np.where(Z < 0, 0.16 * (-Z - 7), -0.10 * (Z - 7)))


def yokus(S, x_araba, renk=(0.34, 0.07, 0.06), fren=0.0):
    """+x yonune dogru dikleşen yol; araba x_araba'da."""
    S.add(("uc_arazi", lambda: m_yuzey(np.linspace(-160, 560, 145), np.linspace(-260, 260, 105), _arazi)), E, CIM)
    S.add(("uc_yol", lambda: m_yuzey(np.linspace(-160, 560, 200), np.linspace(-4.2, 4.2, 3), lambda X, Z: yol_y(X))), E, ASF)
    for x in range(-60, 420, 8):
        y = float(yol_y(x))
        S.add(BOX, TRS((x, y + 0.012, 0), rz(-math.atan(egim(x))), (3.2, 0.012, 0.16)), CIZ)
    for x in range(-60, 420, 6):                                   # korkuluk (vadi tarafi, +z)
        y = float(yol_y(x))
        S.add(BOX, TRS((x, y + 0.4, 5.2), s=(0.12, 0.9, 0.12)), KOYU)
        S.add(BOX, TRS((x + 3, float(yol_y(x + 3)) + 0.72, 5.1), rz(-math.atan(egim(x + 3))), (6.3, 0.28, 0.06)), CELIK)
    rng = np.random.default_rng(12)
    for i in range(230):
        x, z = rng.uniform(-90, 480), rng.choice((-1, 1)) * rng.uniform(13, 170)
        agac2(S, x, float(_arazi(np.array(x), np.array(z))) - 0.2, z, rng.uniform(7, 14), tur=0 if i % 3 else 1, lod=0 if math.hypot(x - x_araba, z) < 60 else 1)
    S.add(BOX, TRS((400, -240, 0), s=(9000, 2, 9000)), CIM)                 # vadi tabani ve ufuk sirtlari
    S.add(("uc_ufuk", _m_ufuk), TRS((200, -240, 0), s=(1, 1.6, 1)), Mat(srgb((78, 92, 74)), 1.0, 0.0, pat="cim", scale=0.01))
    S.add(("uc_ufuk", _m_ufuk), TRS((200, -240, 0), ry(1.4), (1.8, 2.4, 1.8)), Mat(srgb((96, 108, 104)), 1.0, 0.0, pat="cim", scale=0.01))
    a = math.atan(egim(x_araba))
    TT = TRS((x_araba, float(yol_y(x_araba)) + 0.01, 2.1), rz(-a) @ ry(math.pi / 2))
    import arac
    arac.binek(S, TT, col=renk, lights=0.0, wheel_rot=x_araba / 0.34)
    if fren > 0:
        for sx in (-0.62, 0.62):
            S.add(BOX, TT @ TRS((sx, 0.78, -2.27), s=(0.36, 0.11, 0.02)), Mat((0.5, 0.02, 0.02), 0.4, emi=(1.6 * fren, 0.05, 0.03)))
    return TT


def pedal(S, k):
    """ayak bosluğu: gaz ve fren pedali, ayakkabi. k: basma 0..1."""
    HALI = Mat(srgb((58, 60, 66)), 1.0, 0.0, pat="toprak", scale=9.0)
    S.add(BOX, TRS((0, -0.02, 0), s=(1.6, 0.04, 1.4)), HALI)
    S.add(BOX, TRS((0, 0.42, -0.56), rx(-0.35), (1.6, 1.0, 0.05)), HALI)
    LAS = Mat(srgb((34, 34, 36)), 0.85, 0.0, pat="plastik", scale=8.0)
    for (x, w, h, kk) in ((-0.06, 0.15, 0.10, k), (0.22, 0.075, 0.17, 0.0)):
        T = TRS((x, 0.62, -0.62), rx(-0.14 - 0.24 * kk))
        S.add(BOX, T @ TRS((0, -0.22, 0.13), rx(-0.35), (0.026, 0.46, 0.03)), CELIK)
        P = T @ TRS((0, -0.43, 0.24), rx(-0.75))
        S.add(BOX, P @ TRS((0, 0, 0), s=(w, h, 0.028)), LAS)
        for j in range(4):
            S.add(BOX, P @ TRS((0, -h * 0.36 + j * h * 0.24, 0.017), s=(w * 0.86, h * 0.09, 0.010)), CELIK.but(rough=0.7))
    # ayakkabi: tabani pedalin yuzeyinde, burnu yukari
    P = TRS((-0.06, 0.62, -0.62), rx(-0.14 - 0.24 * k)) @ TRS((0, -0.43, 0.24), rx(-0.75))
    A = P @ TRS((0, -0.045, 0.028), rx(math.pi / 2) @ ry(math.pi))
    DERI = Mat(srgb((70, 46, 32)), 0.6)
    S.add(("uc_ayakkabi", lambda: m_govde([(0, 0.075, -0.150), (0, 0.075, -0.142), (0, 0.072, -0.10), (0, 0.066, -0.04), (0, 0.052, 0.03), (0, 0.042, 0.09), (0, 0.036, 0.135), (0, 0.032, 0.150)],
          [(0.005, 0.01), (0.030, 0.050), (0.040, 0.062), (0.040, 0.056), (0.046, 0.042), (0.048, 0.032), (0.034, 0.024), (0.005, 0.005)])), A, DERI)
    S.add(("uc_taban", lambda: m_govde([(0, 0.010, -0.152), (0, 0.010, -0.140), (0, 0.010, -0.05), (0, 0.010, 0.05), (0, 0.010, 0.12), (0, 0.010, 0.155)],
          [(0.010, 0.012), (0.036, 0.013), (0.040, 0.013), (0.050, 0.013), (0.044, 0.013), (0.010, 0.012)])), A, SIYAH)
    for q in range(4):
        S.add(CYL_LO, A @ align((-0.024, 0.098 - q * 0.007, 0.012 + q * 0.018), (0.024, 0.098 - q * 0.007, 0.012 + q * 0.018), 0.0030), Mat(srgb((170, 160, 140)), 0.9))
    b = tuple((A @ np.array([0, 0.10, -0.085, 1.0]))[:3])
    KOT = Mat(srgb((44, 54, 78)), 0.95, 0.0, pat="kagit", scale=6.0)
    d = np.array([-0.07, 0.86, 0.36]) - np.array(b)
    S.add(CYL, align(tuple(np.array(b) - 0.01 * d), tuple(np.array(b) + d), 0.062), KOT)
    S.add(("uc_paca", lambda: m_torus(1.0, 0.10, 40, 8)), align(tuple(np.array(b) - 0.012 * d), tuple(np.array(b) + 0.03 * d), 0.062) @ TRS((0, 0, 0), s=(1, 0.4, 1)), KOT)


# ================================================================= KONTROL CUBUGU KANALI
Y_UC, Y_SU = 4.5, 1.25           # grafit uc boyu; tam yukaridayken altindaki (ve ustundeki) su


def kanal(S, k, u, x=0.0, r=0.30, parla=0.0, yeni=False, blok=True, ust=7.0):
    """tek kontrol cubugu kanali, on yarisi acik. k: asagi inis (m, 0..7). y 0..7 kalp yuksekligi."""
    if blok:
        for s in (-1, 1):
            for i in range(7):
                S.add(BOX, TRS((x + s * (r + 0.62), i + 0.5, -0.1), s=(1.16, 0.985, 1.3)), RB.GRAFIT[(i + (s > 0)) % 3])
        for i in range(7):
            S.add(BOX, TRS((x, i + 0.5, -0.62), s=(2 * r + 0.1, 0.985, 0.25)), RB.GRAFIT[(i + 2) % 3])
    S.add(("uc_kan", lambda: _yarim(1.0, 0.94)), TRS((x, 3.5, 0), s=(r * 1.10, 7.0, r * 1.10)), CELIK)
    ab = 7.0 - k                                                    # emicinin alt ucu
    S.add(CYL, TRS((x, ab + ust / 2, 0), s=(r * 0.80, ust, r * 0.80)), EMICI)
    if yeni:                                                        # yeni cubuk: altta su sutunu birakmayan uzun uc
        g1, g0 = ab - 0.05, ab - 7.0
    else:
        g1, g0 = ab - Y_SU, ab - Y_SU - Y_UC
        S.add(CYL, TRS((x, ab - Y_SU / 2, 0), s=(r * 0.22, Y_SU, r * 0.22)), CELIK)
    g0c = max(g0, -0.9)
    if g1 > g0c:
        S.add(CYL, TRS((x, (g0c + g1) / 2, 0), s=(r * 0.80, g1 - g0c, r * 0.80)), GRAF)
    for (y0, y1) in ((0.0, max(0.0, g0)), (max(0.0, g1), ab)):       # su yalniz cubugun birakdigi bosluklarda
        if y1 - y0 > 0.02:
            S.add(CYL, TRS((x, (y0 + y1) / 2, 0), s=(r, y1 - y0, r)), SU.but(alpha=0.72))
    if parla > 0:                                                   # alt bolgede hizlanan tepkime
        for s in (-1, 1):
            S.add(BOX, TRS((x + s * (r + 0.62), 0.75, 0.56), s=(1.10, 1.4, 0.02)), Mat((0.1, 0.03, 0.01), 0.8, emi=(0.85 * parla, 0.27 * parla, 0.04 * parla), alpha=0.55))
        S.light((x, 0.8, 1.3), 3.2, (1.0, 0.5, 0.18), 1.5 * parla)
    rng = np.random.default_rng(5)
    for q in range(60):                                              # nötronlar: suda soner, grafitte yoluna devam eder
        y = rng.uniform(0.15, 6.8)
        dolu = (y < ab) and not (g0 < y < g1)
        f = (u * rng.uniform(0.25, 0.45) + rng.uniform()) % 1.0
        x0 = x - (r + 1.1) + f * 2 * (r + 1.1)
        if y > ab and f > 0.42 or dolu and f > 0.56:
            continue
        hiz = 1.0 + (parla if y < 1.5 else 0)
        S.particle((x0, y + 0.10 * math.sin(f * 9 + q), 0.62), 0.045 * hiz, (0.55, 0.95, 1.0, 0.85 * math.sin(math.pi * min(1, f * 1.0 + 0.05))), kind=2)


def _yarim(ro, ri):
    import yakit
    M = yakit.m_arc_tube(ro, ri, math.pi, 2 * math.pi, 32)
    return M


# ================================================================= CUBUKLU KALP
KX = [i * RB.ADIM for i in range(-11, 12) if i % 4 == 1]


def cubuklu_kalp(S, u, k=0.0, buhar=0.1, kor=0.15, alt=0.0, plaka=True, ks=None):
    """rbmk kesiti + kesim yuzunde kontrol cubugu kanallari. k: inis (m); ks: cubuk basina inis listesi."""
    RB.kalp(S, u, buhar=buhar, kor=kor, plaka=plaka)
    for n, x in enumerate(KX):
        kk = ks[n] if ks is not None else k
        ab = 7.0 - kk
        S.add(BOX, TRS((x, 3.5, 0.27), s=(0.34, 7.0, 0.05)), Mat(srgb((40, 104, 150)), 0.6))
        S.add(BOX, TRS((x, ab + 3.4, 0.33), s=(0.24, 6.8, 0.12)), EMICI)
        g1, g0 = ab - Y_SU, max(0.0, ab - Y_SU - Y_UC)
        if g1 > g0:
            S.add(BOX, TRS((x, (g0 + g1) / 2, 0.33), s=(0.24, g1 - g0, 0.12)), GRAF)
    if alt > 0:
        for i in range(-11, 12):
            if i % 2 == 0:
                S.add(CYL_LO, TRS((i * RB.ADIM, 1.35, 0.20), s=(0.10, 2.3, 0.05)), Mat((0.2, 0.05, 0.01), 0.7, emi=(1.25 * alt, 0.42 * alt, 0.06 * alt), alpha=0.8))
        for x in (-3.6, 0, 3.6):
            S.light((x, 1.2, 1.6), 5.0, (1.0, 0.48, 0.16), 1.2 * alt)


def ust_kapak(S, u, h=0.0, egik=0.0, buhar=0.0):
    """kalbin ustundeki agir kapak plakasi; h: yukselme, egik: aci."""
    T = TRS((0, RB.H_KALP + 1.9 + h, 0), rz(egik))
    KP = Mat(srgb((112, 118, 124)), 0.7, 0.3, pat="fircali", scale=0.5)
    S.add(("uc_kapak", lambda: m_lathe([(0, -0.5), (1.0, -0.5), (1.0, 0.5), (0, 0.5)], 72, smooth=False)), T @ TRS((0, 0, 0), s=(7.4, 1.5, 7.4)), KP)
    for i in range(-12, 13):
        for j in range(-12, 13):
            x, z = i * 0.55, j * 0.55
            if x * x + z * z < 6.6 ** 2 and (i + j) % 2 == 0:
                S.add(CYL_LO, T @ TRS((x, 0.95, z), s=(0.13, 0.45, 0.13)), CELIK)
                if h > 0.05:
                    S.add(CYL_LO, T @ TRS((x, -1.0 - 0.25 * ((i * 3 + j) % 4) / 3, z), s=(0.07, 0.7, 0.07)), CELIK)
    if buhar > 0:
        rng = np.random.default_rng(8)
        for q in range(420):
            a = rng.uniform(0, 6.283)
            f = (u * rng.uniform(0.35, 0.7) + rng.uniform()) % 1.0
            r = 5.0 + 6.5 * f
            S.particle((math.cos(a) * r, RB.H_KALP + 0.9 + (1.2 + h) * f + 2.4 * f * f, math.sin(a) * r), 0.5 + 1.5 * f, (0.62, 0.64, 0.68, 0.20 * buhar * math.sin(math.pi * f)), kind=1, seed=q * 0.31, rot=q + u)


# ================================================================= SANTRAL (varyantli)
def santral2(S, u, goz, hasar=False, duman=0.0, ortu=0.0, kemer=0.0, baca=True, gece_=False):
    S.add(BOX, TRS((0, 0.04, 20), s=(460, 0.08, 240)), CE.ZEMIN_MAT)
    for x in (-150.0, -75.0, 0.0):
        CE.reaktor_blogu(S, x)
    CE.reaktor_blogu(S, CE.U4[0], hasar=hasar, t=u, duman=duman)
    santral.building(S, TRS((-37, 0, 70)), 300, 30, 50, santral.PANEL, doors=4, windows=12)
    santral.building(S, TRS((150, 0, 60)), 40, 18, 30, santral.BETON, windows=4)
    if baca:
        CE.baca(S)
    if ortu > 0:
        ilk_ortu(S, ortu, u, vinc=kemer <= 0)
    if kemer > 0:
        celik_kemer(S, TRS((95 + 260 * (1 - kemer), 0, 10)))
    for i in range(3):
        santral.pylon(S, TRS((-260 + i * 60, 0, 150 + i * 20)), 34)
    santral.fence(S, TRS((-20, 0, 125)), 260)
    cevre.cevre_doldur(S, (0, 0, 0), 330.0, 11, "santral_gece" if gece_ else "santral_gunduz", goz=goz, t=u, gol=(-40.0, -720.0, 520.0, 260.0), gorus=CE._GORUS, su_mat=CE.SU)


def ilk_ortu(S, k, u, vinc=True):
    """beton basamakli duvarlar ve celik cati, vinclerle yukselir (k 0..1)."""
    B1 = Mat(srgb((120, 118, 112)), 0.95, 0.0, pat="beton", scale=0.2)
    C1 = Mat(srgb((104, 104, 106)), 0.8, 0.2, pat="fircali", scale=0.2)
    x0 = CE.U4[0]
    for i in range(4):
        h = 60 * sm(k * 4 - i * 0.7) * (1 - 0.20 * i)
        if h > 0.5:
            S.add(BOX, TRS((x0 + 36 + 5 * i, h / 2, 0), s=(7, h, 62)), B1)
            S.add(BOX, TRS((x0, h / 2, 31 + 5 * i), s=(70, h, 7)), B1)
    if k > 0.7:
        q = sm((k - 0.7) / 0.3)
        for i in range(9):
            S.add(BOX, TRS((x0 - 30 + i * 7.6, 62 + 26 * (1 - q), 0), rx(0.10), (7.2, 1.6, 64)), C1)
    for (x, z, a) in ((x0 + 88, 38, 2.6), (x0 + 20, 92, 1.1)) if vinc else ():                 # paletli vincler
        T = TRS((x, 0, z), ry(a + 0.12 * math.sin(u * 0.3 + x)))
        KR = Mat(srgb((168, 122, 40)), 0.8, 0.1, pat="boya", scale=0.6)
        S.add(BOX, T @ TRS((0, 1.2, 0), s=(9, 2.4, 11)), KOYU)
        S.add(BOX, T @ TRS((0, 4.4, 0), s=(7, 4.0, 9)), KR)
        for sx in (-1.2, 1.2):
            for sy in (-1.0, 1.0):
                S.add(CYL_LO, T @ align((sx, 5 + sy, 0), (sx * 0.4, 86 + sy * 0.4, 46), 0.20), KR)
        for i in range(24):
            f0, f1 = i / 24, (i + 1) / 24
            p = lambda f, s: (s * (1.2 - 0.72 * f), 5 + 81 * f + (-1 if s > 0 else 1) * (1 - 0.6 * f), 46 * f)
            S.add(CYL_LO, T @ align(p(f0, 1), p(f1, -1), 0.10), KR)
        S.add(CYL_LO, T @ align((0, 86, 46), (0, 70, 46), 0.10), SIYAH)
        S.add(BOX, T @ TRS((0, 69, 46), s=(1.2, 2, 1.2)), KR)


def _m_kemer(R=1.0, n=64):
    """yarim elips kemer kabugu, eksen x (-0.5..0.5); dis ve ic yuz."""
    tris = []
    A = np.linspace(0, math.pi, n + 1)
    for (r, sg) in ((1.0, 1), (0.955, -1)):
        for i in range(n):
            q = []
            for (a, x) in ((A[i], -0.5), (A[i], 0.5), (A[i + 1], 0.5), (A[i + 1], -0.5)):
                q.append((x, r * math.sin(a) ** 0.8, r * math.cos(a), 0.0, sg * math.sin(a), sg * math.cos(a)))
            for j in ((0, 1, 2, 0, 2, 3) if sg > 0 else (0, 2, 1, 0, 3, 2)):
                tris.append(q[j])
    for (x, sg) in ((-0.5, -1), (0.5, 1)):
        for i in range(n):
            v = lambda r, a: (x, r * math.sin(a) ** 0.8, r * math.cos(a), float(sg), 0.0, 0.0)
            q = [v(1.0, A[i]), v(1.0, A[i + 1]), v(0.955, A[i + 1]), v(0.955, A[i])]
            for j in (0, 1, 2, 0, 2, 3):
                tris.append(q[j])
    return np.array(tris, np.float32)


def celik_kemer(S, T):
    """NSC: 840 ft (256 m) genis, 350 ft (107 m) yuksek (NRC)."""
    K = Mat(srgb((168, 172, 176)), 0.7, 0.25, pat="fircali", scale=0.08)
    S.add(("uc_kemer", _m_kemer), T @ TRS((0, 0, 0), s=(150, 107, 128)), K)
    for i in range(-7, 8):
        S.add(("uc_kemer", _m_kemer), T @ TRS((i * 10.4, 0, 0), s=(0.7, 107.5, 128.5)), K.but(col=srgb((132, 137, 142))))
    for s in (-1, 1):                                                         # ucun kapali duvari
        for i in range(24):
            z = -122 + i * 10.6
            h = 104 * max(0.0, 1 - (z / 127.0) ** 2) ** 0.4
            if h > 4:
                S.add(BOX, T @ TRS((s * 72, h / 2, z), s=(1.5, h, 10.3)), K.but(col=srgb((138, 142, 146) if i % 2 else (146, 150, 154))))
        S.add(BOX, T @ TRS((0, 1.5, s * 126), s=(170, 3, 8)), santral.BETON)


# ================================================================= HELIKOPTER
def helikopter(S, T, u, kum=0.0):
    G_ = Mat(srgb((92, 100, 84)), 0.75, 0.1, pat="boya", scale=0.8)
    CAMK = Mat(srgb((26, 34, 42)), 0.3)
    S.add(SPH, T @ TRS((0, 0, 0), s=(1.45, 1.35, 4.6)), G_)
    S.add(SPH, T @ TRS((0, -0.15, 3.0), s=(1.25, 1.1, 1.9)), G_)
    S.add(SPH, T @ TRS((0, 0.28, 3.5), s=(1.05, 0.72, 1.35)), CAMK)
    S.add(SPH, T @ TRS((0, 1.35, 0.3), s=(0.95, 0.65, 2.3)), G_)
    S.add(CYL, T @ align((0, 0.4, -3.4), (0, 1.0, -10.0), 0.42), G_)
    S.add(BOX, T @ TRS((0, 2.0, -10.2), rx(-0.5), (0.18, 2.8, 1.0)), G_)
    S.add(BOX, T @ TRS((0, 0.95, -9.0), s=(3.4, 0.10, 0.8)), G_)
    for i in range(4):
        S.add(BOX, T @ TRS((1.47, 0.25, 1.3 - i * 1.15), s=(0.04, 0.55, 0.55)), CAMK)
        S.add(BOX, T @ TRS((-1.47, 0.25, 1.3 - i * 1.15), s=(0.04, 0.55, 0.55)), CAMK)
    for (x, z) in ((-1.5, -1.0), (1.5, -1.0), (0, 3.2)):
        S.add(CYL_LO, T @ TRS((x, -1.55, z), s=(0.06, 0.8, 0.06)), KOYU)
        S.add(CYL, T @ TRS((x, -1.85, z), rz(math.pi / 2), (0.36, 0.24, 0.36)), SIYAH)
    S.add(CYL, T @ TRS((0, 2.2, 0.3), s=(0.18, 0.7, 0.18)), KOYU)
    a = u * 21.0
    for i in range(5):
        S.add(BOX, T @ TRS((0, 2.5, 0.3), ry(a + i * 1.2566)) @ TRS((0, 0, 5.2), s=(0.42, 0.05, 9.6)), SIYAH.but(alpha=0.55))
    S.add(CYL, T @ TRS((0, 2.48, 0.3), s=(10.0, 0.01, 10.0)), Mat(srgb((60, 62, 66)), 0.9, alpha=0.10, cast=False))
    for i in range(3):
        S.add(BOX, T @ TRS((0.4, 3.2, -10.6), rx(a * 1.7 + i * 2.094)) @ TRS((0, 0.85, 0), s=(0.05, 1.7, 0.2)), SIYAH.but(alpha=0.6))


def kum(S, p, u, h=42.0, a=1.0, seed=1):
    """p'den asagi dokulen kum/bor (mat, bej)."""
    rng = np.random.default_rng(seed)
    for q in range(520):
        f = (u * 0.42 + rng.uniform()) % 1.0
        r = 0.5 + 4.6 * f
        S.particle((p[0] + rng.normal(0, 0.5) * r - 3 * f, p[1] - h * f ** 1.4, p[2] + rng.normal(0, 0.5) * r), 0.5 + 2.2 * f,
                   (0.52, 0.45, 0.34, 0.26 * a * (1 - f) ** 0.5), kind=1, seed=q * 0.7, rot=q)


# ================================================================= PRIPYAT
CEPHE = [Mat(srgb(c), 0.92, 0.0, pat="beton", scale=0.3) for c in ((172, 168, 158), (158, 160, 160), (178, 170, 152))]
PENC = Mat(srgb((40, 48, 56)), 0.4)


def apartman(S, T, w=52, kat=9, isik=0.0, seed=0):
    h = kat * 2.9
    S.add(BOX, T @ TRS((0, h / 2, 0), s=(w, h, 12)), CEPHE[seed % 3])
    S.add(BOX, T @ TRS((0, h + 0.4, 0), s=(w + 0.5, 0.8, 12.5)), santral.BETON_KOYU)
    rng = np.random.default_rng(seed + 40)
    n = int(w / 3.25)
    for i in range(n):
        for j in range(kat):
            x, y = -w / 2 + (i + 0.5) * w / n, j * 2.9 + 1.7
            on = isik > rng.uniform()
            S.add(BOX, T @ TRS((x, y, 6.02), s=(1.5, 1.45, 0.06)), PENC.but(emi=(0.75, 0.52, 0.27)) if on else PENC)
            if i % 4 == 1 and j > 0:
                S.add(BOX, T @ TRS((x + 1.6, y - 0.85, 6.6), s=(2.9, 1.0, 1.2)), CEPHE[(seed + 1) % 3])
    for i in range(0, n, 4):
        S.add(BOX, T @ TRS((-w / 2 + (i + 0.5) * w / n, 1.2, 6.05), s=(1.5, 2.4, 0.1)), KOYU)


def yaprakli(S, x, z, h, lod=0):
    agac2(S, x, 0.0, z, h * 1.15, 1, lod)


def pripyat(S, u, isik=0.0):
    """genis cadde, dokuz katli bloklar, agac sirasi, oyun alani. Cadde z ekseni boyunca (kamera +z'den bakar)."""
    S.add(BOX, TRS((0, -0.1, -60), s=(700, 0.2, 700)), CIM)
    S.add(BOX, TRS((0, 0.02, -60), s=(13, 0.08, 420)), ASF)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 9.6, 0.05, -60), s=(5.2, 0.14, 420)), santral.BETON)
        for i in range(6):
            z = 46 - i * 62
            apartman(S, TRS((s * 40, 0, z), ry(-s * math.pi / 2)), 48, 9 if (i + (s > 0)) % 3 else 5, isik, seed=i * 2 + (s > 0))
        for i in range(24):
            yaprakli(S, s * (15.5 + (i % 2) * 2.5), 74 - i * 13, 6.5 + (i * 37 % 5) * 0.5, 0 if i < 9 else 1)
        for i in range(9):
            santral.lamp_post(S, TRS((s * 7.6, 0, 66 - i * 34), ry(0 if s < 0 else math.pi)), h=8.0, on=0.0)
    for i in range(3):
        apartman(S, TRS((-62 + i * 62, 0, -300)), 54, 16 if i == 1 else 9, isik, seed=20 + i)
    for i in range(60):
        S.add(BOX, TRS((0, 0.065, 90 - i * 6), s=(0.16, 0.01, 2.8)), CIZ)


def salincak(S, T, u, g=0.10):
    M1 = Mat(srgb((150, 74, 56)), 0.8, 0.1, pat="boya", scale=2.0)
    for s in (-1, 1):
        for q in (-1, 1):
            S.add(CYL_LO, T @ align((s * 1.7, 0, q * 0.8), (s * 1.7, 2.4, 0), 0.04), M1)
    S.add(CYL_LO, T @ align((-1.75, 2.4, 0), (1.75, 2.4, 0), 0.045), M1)
    for i, x in enumerate((-0.8, 0.8)):
        a = g * math.sin(u * 1.9 + i * 1.3)
        K = T @ TRS((x, 2.4, 0), rx(a))
        for q in (-0.22, 0.22):
            S.add(CYL_LO, K @ TRS((q, -0.95, 0), s=(0.010, 1.9, 0.010)), CELIK)
        S.add(BOX, K @ TRS((0, -1.9, 0), s=(0.5, 0.04, 0.2)), AHSAP)


# ================================================================= ITFAIYECI ESYASI
def itfaiye_bank(S):
    S.add(BOX, TRS((0, -0.02, 0), s=(8, 0.04, 6)), Mat(srgb((86, 84, 80)), 0.95, 0.0, pat="beton", scale=0.8))
    S.add(BOX, TRS((0, 1.6, -0.75), s=(8, 3.4, 0.1)), Mat(srgb((104, 110, 108)), 0.95, 0.0, pat="boya", scale=0.8))
    S.add(BOX, TRS((0, 0.44, 0), s=(1.9, 0.05, 0.42)), AHSAP)
    for x in (-0.8, 0.8):
        S.add(BOX, TRS((x, 0.21, 0), s=(0.06, 0.42, 0.36)), KOYU)
    MI = Mat(srgb((112, 114, 100)), 0.55, 0.1)
    T = TRS((-0.35, 0.47, 0.0), ry(0.5))
    S.add(("uc_mig", lambda: m_lathe([(1.18, 0.0), (1.20, 0.05), (1.0, 0.13), (0.96, 0.42), (0.80, 0.74), (0.50, 0.95), (0.0, 1.03)], 56)), T @ TRS((0, 0, 0), s=(0.135, 0.155, 0.165)), MI)
    S.add(BOX, T @ TRS((0, 0.115, 0), s=(0.022, 0.135, 0.27)), MI)
    for i in range(3):                                                    # katlanmis ceket
        S.add(("uc_kat%d" % i, lambda i=i: _yastik(0.27 - 0.01 * i, 0.034, 0.18)), TRS((0.38, 0.505 + i * 0.058, 0.0), ry(0.12 - 0.05 * i)), Mat(srgb((96, 84, 60)), 1.0, 0.0, pat="toprak", scale=10.0))
    for i, x in enumerate((-0.02, 0.06)):                                 # eldivenler
        G1 = TRS((x, 0.485, 0.10), ry(0.4 + 0.5 * i))
        DE = Mat(srgb((92, 74, 54)), 0.9, 0.0, pat="toprak", scale=10.0)
        S.add(SPH, G1 @ TRS((0, 0, 0), s=(0.045, 0.02, 0.06)), DE)
        for q in range(4):
            S.add(SPH_LO, G1 @ TRS((-0.032 + q * 0.021, 0, 0.075), s=(0.011, 0.012, 0.04)), DE)
        S.add(SPH_LO, G1 @ TRS((0.05, 0, 0.02), ry(0.7), (0.012, 0.012, 0.035)), DE)
        S.add(CYL, G1 @ TRS((0, 0, -0.065), rx(math.pi / 2), (0.043, 0.06, 0.02)), DE)


def _yastik(a, b, c, n=5.0):
    """superelipsoit yastik."""
    M = m_sphere(40, 24).copy()
    p = M[:, :3].astype(float)
    k = (np.abs(p) ** n).sum(1) ** (-1 / n)
    q = p * k[:, None]
    g = np.sign(q) * np.abs(q) ** (n - 1) / np.array([a, b, c])
    g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
    return np.concatenate([q * np.array([a, b, c]), g], 1).astype(np.float32)


# ================================================================= CAYIR, INEK, SUT
def cayir(S, u):
    f = lambda X, Z: 0.35 * np.sin(X * 0.11) * np.sin(Z * 0.09 + 1) + np.where(Z < -20, (-20 - Z) * 0.05, 0.0)
    S.add(("uc_cayir", lambda: m_yuzey(np.linspace(-160, 160, 90), np.linspace(-220, 40, 90), f)), E, Mat(srgb((86, 108, 54)), 1.0, 0.0, pat="cim", scale=0.09))
    rng = np.random.default_rng(6)
    for i in range(2600):
        x, z = rng.uniform(-11, 11), rng.uniform(-13, 6)
        ot(S, x, float(f(np.array(x), np.array(z))), z, rng.uniform(0.35, 0.75), i)
    for i in range(80):
        x, z = rng.uniform(-120, 120), rng.uniform(-150, -45)
        yaprakli(S, x, z, rng.uniform(7, 12), 1)


def m_govde(P, R, sides=28):
    """P (N,3) boyunca degisen eliptik kesit; R (N,2): yanal ve dikey yaricap. Araya yumusak ara noktalar girer."""
    P, R = np.asarray(P, float), np.asarray(R, float)
    n = len(P)
    t = np.linspace(0, n - 1, (n - 1) * 8 + 1)

    def cr_(A, q):
        i = np.clip(q.astype(int), 0, n - 2)
        w = (q - i)[:, None]
        a, b, c, d = A[np.maximum(i - 1, 0)], A[i], A[i + 1], A[np.minimum(i + 2, n - 1)]
        return 0.5 * (2 * b + (c - a) * w + (2 * a - 5 * b + 4 * c - d) * w ** 2 + (3 * b - a - 3 * c + d) * w ** 3)
    p, r = cr_(P, t), np.maximum(cr_(R, t), 0.002)
    tg = np.gradient(p, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    X = np.tile([1.0, 0, 0], (len(p), 1))
    Y = np.cross(tg, X)
    Y /= np.linalg.norm(Y, axis=1, keepdims=True)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    V = p[:, None] + X[:, None] * (np.cos(a)[None, :, None] * r[:, None, :1]) + Y[:, None] * (np.sin(a)[None, :, None] * r[:, None, 1:])
    N = X[:, None] * (np.cos(a)[None, :, None] / r[:, None, :1]) + Y[:, None] * (np.sin(a)[None, :, None] / r[:, None, 1:])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    G = np.concatenate([V, N], 2).astype(np.float32)
    A_, B_, C_, D_ = G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]
    return np.stack([A_, B_, C_, A_, C_, D_], 2).reshape(-1, 6)


_IG = ([(0, 1.18, -0.98), (0, 1.13, -0.90), (0, 1.08, -0.60), (0, 1.00, -0.10), (0, 1.04, 0.40), (0, 1.13, 0.75), (0, 1.08, 0.98), (0, 0.80, 1.20), (0, 0.52, 1.34), (0, 0.36, 1.42), (0, 0.20, 1.53), (0, 0.10, 1.60), (0, 0.08, 1.61)],
       [(0.02, 0.02), (0.22, 0.24), (0.33, 0.36), (0.39, 0.42), (0.34, 0.40), (0.25, 0.33), (0.19, 0.26), (0.14, 0.19), (0.115, 0.15), (0.125, 0.15), (0.095, 0.11), (0.075, 0.075), (0.01, 0.01)])


def inek(S, T, u, bas=1.0):
    """otlayan inek (agzi yerde), kesintisiz govde."""
    K = Mat(srgb((116, 72, 46)), 0.95, 0.0)
    A = Mat(srgb((196, 186, 170)), 0.95)
    sal = 0.03 * math.sin(u * 1.1)
    TB = T @ TRS((0, 0, 0), ry(sal))
    S.add(("uc_inek", lambda: m_govde(*_IG)), TB, K)
    S.add(SPH, T @ TRS((0, 0.62, -0.42), s=(0.16, 0.11, 0.20)), Mat(srgb((184, 140, 124)), 0.9))
    for n, (x, z, a) in enumerate(((-0.19, 0.60, 0.0), (0.19, 0.70, 0.05), (-0.21, -0.72, -0.05), (0.21, -0.62, 0.0))):
        ar = z < 0
        S.add(("uc_bac%d" % ar, lambda ar=ar: m_govde([(0, 1.0, 0), (0, 0.80, 0.02), (0, 0.55, -0.05 if ar else 0.0), (0, 0.42, -0.07 if ar else 0.01), (0, 0.18, -0.02), (0, 0.07, 0.01), (0, 0.0, 0.03)],
              [(0.12, 0.20), (0.11, 0.17), (0.07, 0.09), (0.058, 0.066), (0.040, 0.045), (0.055, 0.06), (0.06, 0.07)], 16)), T @ TRS((x, 0, z), rx(a)), K)
        S.add(CYL, T @ TRS((x, 0.035, z + 0.02), s=(0.062, 0.07, 0.075)), SIYAH)
    for s in (-1, 1):
        S.add(SPH, TB @ TRS((s * 0.19, 0.50, 1.30), rz(-s * 0.35) @ rx(0.5), (0.11, 0.028, 0.055)), K)
        S.add(CYL_LO, TB @ align((s * 0.07, 0.56, 1.32), (s * 0.15, 0.66, 1.40), 0.018), A)
        S.add(SPH_LO, TB @ TRS((s * 0.112, 0.38, 1.45), s=0.017), SIYAH)
    S.add(SPH, TB @ TRS((0, 0.09, 1.60), s=(0.074, 0.06, 0.05)), Mat(srgb((58, 46, 42)), 0.9))
    q = 0.06 * math.sin(u * 2)
    S.add(CYL_LO, T @ align((0, 1.16, -0.98), (q, 0.55, -1.06), 0.02), K)
    S.add(SPH_LO, T @ TRS((q, 0.46, -1.06), s=(0.04, 0.13, 0.04)), SIYAH)


# ================================================================= TIROIT
def tiroit(S, u, dolu=0.0):
    """boyun ve omuz (yari saydam), soluk borusu, kelebek bicimli bez; dolu: biriken iyot 0..1."""
    n0, p0 = len(S.items), len(S.parts)
    TEN = Mat(srgb((176, 152, 140)), 0.7, 0.0, alpha=0.34)
    S.add(("uc_boyun", lambda: m_lathe([(2.6, -2.3), (2.2, -1.75), (1.35, -1.35), (0.86, -1.0), (0.74, -0.4), (0.72, 0.4), (0.78, 0.95), (0.98, 1.3)], 72)), TRS((0, 0, 0), s=(1.0, 1.0, 0.72)), TEN)
    S.add(CYL, TRS((0, 0.1, 0.12), s=(0.17, 3.4, 0.17)), Mat(srgb((186, 164, 150)), 0.8))
    for i in range(16):
        S.add(("uc_halka", lambda: m_torus(1.0, 0.18, 40, 8)), TRS((0, -1.5 + i * 0.2, 0.12), s=(0.185, 0.22, 0.185)), Mat(srgb((214, 200, 188)), 0.8))
    BZ = Mat(srgb((168, 72, 66)), 0.7, 0.0, pat="toprak", scale=3.0, emi=(0.10 + 0.10 * dolu, 0.02 + 0.16 * dolu, 0.02))
    for s in (-1, 1):
        S.add(SPH, TRS((s * 0.29, -0.10, 0.24), rz(-s * 0.20), (0.17, 0.46, 0.17)), BZ)
    S.add(SPH, TRS((0, -0.32, 0.36), s=(0.27, 0.13, 0.09)), BZ)
    rng = np.random.default_rng(9)
    for q in range(90):
        s = 1 if q % 2 else -1
        hed = np.array([s * 0.28 + rng.normal(0, 0.05), -0.10 + rng.normal(0, 0.17), 0.62])
        bas_ = np.array([rng.uniform(-0.12, 0.12), 1.2, 0.72])
        gir = q / 90
        f = clamp((dolu * 1.5 - gir) * 2.2)
        if f <= 0:
            continue
        p = bas_ * (1 - f) + hed * f
        S.particle((p[0], p[1], p[2]), 0.045, (0.98, 0.78, 0.25, 0.9), kind=2)
    U_ = TRS((0, TIR_Y, 0))
    S.items[n0:] = [(a, b, U_ @ M, m) for (a, b, M, m) in S.items[n0:]]
    S.parts[p0:] = [((q[0][0], q[0][1] + TIR_Y, q[0][2]),) + tuple(q[1:]) for q in S.parts[p0:]]


TIR_Y = 2.3


# ================================================================= TERAZI, MEKTUP, DUGME, KRONOMETRE
def terazi(S, u, e):
    """iki kefeli terazi: e -1 sol agir, +1 sag agir."""
    PR = Mat(srgb((158, 128, 74)), 0.55, 0.6, pat="fircali", scale=1.5)
    S.add(CYL, TRS((0, 0.05, 0), s=(0.62, 0.10, 0.62)), AHSAP)
    S.add(("uc_ayak", lambda: m_lathe([(0.20, 0.1), (0.09, 0.25), (0.055, 0.6), (0.045, 2.2), (0.07, 2.3), (0.0, 2.42)], 40)), E, PR)
    a = -0.20 * e
    T = TRS((0, 2.28, 0), rz(a))
    S.add(BOX, T @ TRS((0, 0, 0), s=(2.9, 0.07, 0.05)), PR)
    out = []
    for s in (-1, 1):
        p = (T @ np.array([s * 1.42, 0, 0, 1.0]))[:3]
        for q in range(3):
            b = q * 2.094 + 0.5
            S.add(CYL_LO, align(tuple(p), (p[0] + 0.44 * math.cos(b), p[1] - 1.05, 0.44 * math.sin(b)), 0.007), CELIK)
        S.add(("uc_kefe", lambda: m_lathe([(0.0, 0.0), (0.55, 0.02), (0.88, 0.14), (1.0, 0.30), (0.97, 0.31), (0.85, 0.17), (0.5, 0.06), (0.0, 0.05)], 48)), TRS((p[0], p[1] - 1.14, 0), s=(0.50, 0.42, 0.50)), PR)
        out.append((p[0], p[1] - 1.12, 0))
    return out


def dosya(S, T, renk, n=3):
    for i in range(n):
        S.add(BOX, T @ TRS((0.01 * (i % 2), 0.014 + i * 0.030, 0), ry(0.07 * ((i * 5) % 3 - 1)), (0.32, 0.026, 0.23)), Mat(srgb(tuple(int(c * (1 - 0.08 * i)) for c in renk)), 0.95, 0.0, pat="karton", scale=4.0))


def mektup(S, k):
    """masada bir zarf; k arttikca ustune dosyalar gelir ve kaybolur."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.6, 0.06, 1.5)), AHSAP)
    KG = Mat(srgb((206, 198, 178)), 0.95, 0.0, pat="kagit", scale=4.0)
    S.add(BOX, TRS((0, 0.006, 0), ry(0.12), (0.30, 0.008, 0.19)), KG)
    for s in (-1, 1):
        S.add(BOX, TRS((0, 0.0115, 0), ry(0.12)) @ TRS((s * 0.072, 0, -0.042), ry(s * 0.55), (0.170, 0.0015, 0.0022)), Mat(srgb((132, 122, 104)), 0.95))
    S.add(CYL, TRS((0, 0.012, 0.004), s=(0.017, 0.004, 0.017)), Mat(srgb((140, 40, 34)), 0.6))
    for i, (x, z, r, c) in enumerate(((0.03, 0.02, 0.3, (96, 112, 126)), (-0.05, 0.0, -0.2, (138, 118, 82)), (0.02, -0.02, 0.1, (104, 92, 84)), (0.0, 0.02, -0.35, (120, 126, 112)))):
        q = sm(k * 4 - i)
        if q > 0:
            dosya(S, TRS((x + (1 - q) * (0.9 if i % 2 else -0.9), 0.016 + i * 0.064 + 0.22 * math.sin(math.pi * q), z), ry(r)), c, 2)
    S.add(CYL, TRS((-0.62, 0.05, -0.28), s=(0.045, 0.10, 0.045)), Mat(srgb((70, 88, 104)), 0.6))
    for i in range(3):
        S.add(CYL_LO, align((-0.62 + 0.01 * i, 0.03, -0.28), (-0.66 + 0.035 * i, 0.19, -0.29 + 0.02 * i), 0.0045), (SIYAH, Mat(srgb((150, 60, 44)), 0.7), KOYU)[i])


def dugme(S, k, u, alarm=0.0):
    """kumanda panosu: kapagi acik, halkali kirmizi dugme; k: basma 0..1. Panonun geri kalani tmi.gosterge'den."""
    HA = Mat(srgb((190, 166, 60)), 0.7, 0.1)
    S.add(BOX, TRS((0, 1.5, 0.03), s=(0.66, 0.62, 0.05)), HA)
    S.add(BOX, TRS((0, 1.5, 0.05), s=(0.60, 0.56, 0.04)), Mat(srgb((60, 63, 68)), 0.8, 0.1))
    S.add(("uc_bil", lambda: m_torus(1.0, 0.16, 56, 12)), TRS((0, 1.48, 0.075), rx(math.pi / 2), (0.165, 0.20, 0.165)), CELIK)
    z = 0.155 - 0.060 * k
    R1 = Mat(srgb((176, 34, 28)), 0.5, 0.0, pat="plastik", scale=3.0, emi=(0.10 + 0.5 * k, 0.01, 0.01))
    S.add(CYL, TRS((0, 1.48, z / 2 + 0.03), rx(math.pi / 2), (0.135, z, 0.135)), R1)
    S.add(SPH, TRS((0, 1.48, z + 0.03), s=(0.135, 0.135, 0.03)), R1)
    S.add(BOX, TRS((0, 1.90, 0.20), rx(-1.0), (0.46, 0.38, 0.02)), Mat(srgb((130, 150, 160)), 0.3, 0.0, alpha=0.35))
    if k > 0:
        S.light((0, 1.48, 0.5), 1.4, (1.0, 0.22, 0.14), 0.7 * k)


def defter(S, u):
    """acik nobet defteri: cizgili sayfalar, kalem, kisa el yazisi cizgileri."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.6, 0.06, 1.5)), AHSAP)
    KG = Mat(srgb((204, 198, 182)), 0.95, 0.0, pat="kagit", scale=4.0)
    S.add(BOX, TRS((0, 0.008, 0), s=(0.62, 0.012, 0.42)), Mat(srgb((62, 44, 38)), 0.8))
    rng = np.random.default_rng(3)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 0.151, 0.022, 0), rz(s * 0.03), (0.296, 0.018, 0.40)), KG)
        for i in range(13):
            z = -0.17 + i * 0.027
            S.add(BOX, TRS((s * 0.151, 0.0325, z), rz(s * 0.03), (0.27, 0.0012, 0.0010)), Mat(srgb((140, 160, 176)), 0.95))
            if s < 0 or i < 5:
                x = s * 0.151 - 0.125
                while x < s * 0.151 + (0.10 if i % 4 else -0.02):
                    w = rng.uniform(0.010, 0.034)
                    S.add(BOX, TRS((x + w / 2, 0.033 + s * 0.03 * (x + w / 2 - s * 0.151), z - 0.007), ry(rng.uniform(-0.12, 0.12)), (w, 0.0012, 0.0028)), Mat(srgb((40, 48, 88)), 0.9))
                    x += w + 0.008
    S.add(CYL_LO, align((0.20, 0.045, 0.10), (0.33, 0.05, 0.02), 0.0055), SIYAH)


def bilgisayar(S, u):
    """uzaktaki hesap odasi: dolap boyu bilgisayarlar, bant makaralari, yazici."""
    S.add(BOX, TRS((0, -0.05, 0), s=(20, 0.1, 14)), Mat(srgb((92, 92, 88)), 0.9, 0.0, pat="beton", scale=0.6))
    S.add(BOX, TRS((0, 2.0, -2.6), s=(20, 4.2, 0.1)), Mat(srgb((128, 134, 132)), 0.95, 0.0, pat="boya", scale=0.5))
    GR = Mat(srgb((150, 152, 146)), 0.7, 0.1, pat="boya", scale=0.8)
    for i in range(7):
        x = -4.2 + i * 1.4
        S.add(BOX, TRS((x, 1.0, -1.9), s=(1.34, 2.0, 0.8)), GR)
        S.add(BOX, TRS((x, 1.48, -1.49), s=(1.16, 0.86, 0.03)), KOYU)
        if i % 2 == 0:
            for s in (-1, 1):
                T = TRS((x + s * 0.28, 1.50, -1.45), rz(-u * 1.7 * (1 + 0.2 * i)))
                S.add(CYL, T @ TRS((0, 0, 0), rx(math.pi / 2), (0.24, 0.02, 0.24)), CELIK)
                for q in range(3):
                    S.add(CYL_LO, T @ TRS((0.13 * math.cos(q * 2.094), 0.13 * math.sin(q * 2.094), 0.014), rx(math.pi / 2), (0.05, 0.02, 0.05)), SIYAH)
        else:
            for a in range(8):
                for b in range(4):
                    on = math.sin(u * (1.2 + 0.3 * ((a * 5 + b * 3 + i) % 5)) + a * 2 + b) > 0.2
                    S.add(BOX, TRS((x - 0.42 + a * 0.12, 1.22 + b * 0.16, -1.46), s=(0.045, 0.045, 0.02)), Mat((0.35, 0.2, 0.04), 0.5, emi=(0.75, 0.42, 0.08) if on else (0.02, 0.01, 0.0)))
    S.add(BOX, TRS((1.5, 0.45, 0.6), s=(1.2, 0.9, 0.7)), GR)                 # yazici
    S.add(BOX, TRS((1.5, 0.98, 0.5), s=(1.0, 0.16, 0.4)), KOYU)
    k = (u * 0.03) % 0.2
    for i in range(9):
        S.add(BOX, TRS((1.5, 0.95 - i * 0.1 + 0.0, 0.98), s=(0.78, 0.098, 0.006)), Mat(srgb((206, 204, 192) if (i + int(u * 0.3)) % 2 else (176, 194, 180)), 0.95))


def pompa_salonu(u):
    """sekiz sirkulasyon pompasi, iki sira."""
    import acil as AC, birincil as bi
    S = Sahne()
    AC.oda(S, 0.85, w=46)
    S.shadow_box = ((0, 3, 0), 16.0)
    for j, z in enumerate((-3.6, 3.6)):
        for i in range(4):
            x = -5.6 + i * 3.9
            AC.yatay_pompa(S, TRS((x, 0, z), ry(math.pi / 2)), u, True)
            zz = z - 1.7
            bi.boru(S, "uc_cik%d%d" % (i, j), [(x, 3.2, zz), (x, 5.6, zz)], 0.24, bi.CELIK)
        bi.boru(S, "uc_ana%d" % j, [(-9.6, 5.6, z - 1.7), (8.6, 5.6, z - 1.7)], 0.36, bi.CELIK)
    santral.human(S, TRS((-8.0, 0.0, 6.4), ry(1.6)), col=srgb((60, 90, 140)))
    return S
