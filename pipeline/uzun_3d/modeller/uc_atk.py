"""Bolum 18 modelleri (atik sonsuza kadar mi): tas levha, uyari taslari ve tuz deposu kesiti, acilan silindir, yuz kova, zaman ipi,
cetvel, laboratuvar tartisi, Oklo kesiti, kildeki orman, mezar odasi, tunc top, bakir kap katmanlari, inis rampasi, derinlik kesiti,
varil, yikilan anitlar, elden ele defter. Hepsi sade ve logosuz (2026-12-26)."""
import math
import numpy as np
from gercekci import *
import santral, yakit, yakit_yolu as YY, uc_cer as UC, uc_ders as UD, uc_olc as UO, uc_bom as UB

E = np.eye(4)
PI = math.pi
clamp, sm = UC.clamp, UC.sm
AH, CELIK, KOYU, SIYAH = UC.AHSAP, UC.CELIK, UC.KOYU, UC.SIYAH
KIR, KREM, KAGIT, MURE = UB.KIR if hasattr(UB, "KIR") else UC.KOYU, UO.KREM, UD.KAGIT, UD.MURE
TUR, GRI = UB.TUR, UB.GRI
MAVI = Mat(srgb((60, 128, 168)), 0.35)
BAKIR = Mat(srgb((184, 104, 66)), 0.32, 0.85)
KIL = Mat(srgb((126, 118, 108)), 0.98, 0.0, pat="toprak", scale=1.6)
KAYA = Mat(srgb((104, 98, 94)), 0.95, 0.0, pat="toprak", scale=0.8)
CIM = Mat(srgb((96, 128, 66)), 0.98, 0.0, pat="cim", scale=0.25)
KUM = Mat(srgb((176, 146, 106)), 0.98, 0.0, pat="toprak", scale=0.12)
TAS = Mat(srgb((146, 142, 134)), 0.92, 0.0, pat="beton", scale=1.2)
TUZ = Mat(srgb((196, 188, 184)), 0.6, 0.0, pat="toprak", scale=0.5)
TOPR = Mat(srgb((128, 92, 62)), 0.98, 0.0, pat="toprak", scale=0.7)
zemin, _isik = UB.zemin, UB._isik
PARLAK_T = Mat(srgb((230, 130, 40)), 0.4, emi=(0.8, 0.33, 0.05))


def _yarim(key, ro, ri):
    return (key, lambda: yakit.m_arc_tube(ro, ri, PI, 2 * PI, 72))


# ================================================================= TAS LEVHA
def _isaret(S, T, k, y0=0.0):
    """tasa kazinmis cizgiler: k ile sirayla belirir (yuz yerine soyut kazma yasagi: kurek ve egik cizgi)."""
    m = Mat(srgb((54, 50, 46)), 0.98)
    parca = [((0, 0.62), 0.0, (0.05, 0.62)), ((0, 0.24), 0.0, (0.26, 0.20)), ((0, 0.95), PI / 2, (0.05, 0.24)), ((0, 0.52), 0.85, (0.06, 1.30))]
    for i, ((x, y), a, (w, h)) in enumerate(parca):
        q = clamp(k * 4 - i)
        if q > 0.02:
            S.add(BOX, T @ TRS((x, y + y0, 0.001), rz(a), (w, h * q, 0.03)), m if i < 3 else Mat(srgb((176, 66, 40)), 0.9))


def levha(S, u, k=0.0):
    """masada boş tas levha, keski ve cekic; k: kazinan isaret."""
    S.add(BOX, TRS((0, -0.04, 0), s=(5.0, 0.08, 3.0)), Mat(srgb((104, 78, 56)), 0.88, 0.0, pat="ahsap", scale=1.6))
    T = TRS((0, 0.02, -0.25), rx(-0.35))
    S.add(("ua_lev", lambda: santral.m_chamfer_box(1.5, 1.35, 0.16, 0.04)), T @ TRS((0, 0.66, 0)), TAS)
    S.add(BOX, TRS((0, 0.22, -0.52), rx(0.5), (0.9, 0.08, 0.5)), AH)
    _isaret(S, T @ TRS((0, 0.07, 0.07)), k)
    S.add(CYL, TRS((0.95, 0.035, 0.42), rz(PI / 2) @ rx(0.4), (0.03, 0.42, 0.03)), CELIK)
    S.add(BOX, TRS((-0.95, 0.09, 0.36), ry(0.5), (0.30, 0.14, 0.14)), KOYU)
    S.add(CYL, TRS((-0.95, 0.09, 0.36), ry(0.5) @ rx(PI / 2), (0.03, 0.75, 0.03)), AH)
    S.light((0.9, 1.7, 1.3), 4.0, (1.0, 0.90, 0.74), 1.0)


# ================================================================= COL DEPOSU
def _tasdikme(S, x, z, h, a, isaret=True, y=0.0):
    T = TRS((x, y, z), ry(a))
    S.add(("ua_dik", lambda: santral.m_chamfer_box(1.0, 1.0, 1.0, 0.10)), T @ TRS((0, h / 2, 0), rz(0.02 * math.sin(x)), (1.5, h, 0.9)), TAS)
    if isaret:
        _isaret(S, T @ TRS((0, h * 0.38, 0.455), s=(1.2, 1.2, 1.0)), 1.0)


def col(S, u, tas=1.0):
    """colde dikili uyari taslari (ornek tasarim)."""
    S.add(("ua_col", lambda: UC.m_yuzey(np.linspace(-160, 160, 160), np.linspace(-260, 60, 160),
          lambda X, Z: 0.35 * np.sin(X * 0.11 + 0.6 * np.sin(Z * 0.05)) + 0.25 * np.sin(Z * 0.17 + X * 0.03) + 9 * clamp_np((-Z - 120) / 140) * (0.6 + 0.4 * np.sin(X * 0.035)))), E, KUM)
    for i in range(9):
        a = -1.15 + i * 0.29
        r = 15
        q = clamp(tas * 9 - i)
        if q > 0.02:
            _tasdikme(S, r * math.sin(a), -r * math.cos(a) + 6, 5.2 * q, -a, q > 0.95)
    rng = np.random.default_rng(4)
    for i in range(40):
        x, z = rng.uniform(-50, 50), rng.uniform(-60, 14)
        s = rng.uniform(0.25, 0.6)
        S.add(SPH_LO, TRS((x, 0.1 + 0.35 * math.sin(x * 0.11), z), s=(s, s * 0.55, s)), Mat(srgb((104, 112, 70)), 0.95))


def clamp_np(x):
    return np.clip(x, 0, 1)


def tuz(S, u, varil=0.0, isi=0.0):
    """col kesiti (sikistirilmis olcek): kaya katmanlari, acik renk tuz tabakasi, icinde odalar ve variller; kuyu."""
    S.add(BOX, TRS((0, -0.5, -40), s=(300, 1.0, 80)), KUM)
    y = -1.0
    for h, m in ((4.0, TOPR), (6.0, KAYA), (4.0, Mat(srgb((132, 96, 76)), 0.96, 0.0, pat="toprak", scale=0.6)), (12.0, TUZ), (14.0, KAYA)):
        S.add(BOX, TRS((0, y - h / 2, -8), s=(300, h, 16)), m)
        y -= h
    S.add(BOX, TRS((-8, -10.0, 0.05), s=(1.0, 19.0, 0.12)), SIYAH)
    S.add(BOX, TRS((-8, 2.6, -2), s=(3.4, 5.2, 3.4)), GRI)
    S.add(BOX, TRS((-12.5, 1.2, -2.4), s=(4.6, 2.4, 3.6)), KREM)
    S.add(BOX, TRS((3.0, -20.0, 0.05), s=(23.0, 0.9, 0.12)), SIYAH)
    for i in range(5):
        x = -4.0 + i * 4.4
        S.add(BOX, TRS((x, -20.0, 0.06), s=(3.4, 2.2, 0.14)), Mat(srgb((30, 28, 28)), 1.0))
        for j in range(6):
            for q in range(2):
                h = i == 3 and j == 3 and q == 1
                S.add(CYL, TRS((x - 1.3 + j * 0.52, -20.78 + q * 0.62, 0.35), s=(0.21, 0.56, 0.21)), (Mat(srgb((230, 130, 40)), 0.5, emi=(0.9 * isi, 0.36 * isi, 0.05 * isi)) if h and isi > 0.02 else MAVI))
        S.light((x, -19.4, 1.6), 3.4, (1.0, 0.93, 0.82), 0.45)


def varil(S, u, k, kesik=True):
    """varil kesiti: altta acik gri tuzlar, ustte turuncu emici; k ile karisip isinir, kapak kalkar."""
    zemin(S, (92, 96, 100))
    if kesik:
        S.add(_yarim("ua_var", 1.0, 0.96), TRS((0, 1.5, 0), s=(1, 2.9, 1)), MAVI)
    else:
        S.add(CYL, TRS((0, 1.5, 0), s=(1.0, 2.9, 1.0)), MAVI)
    for y in (0.08, 1.0, 1.98):
        S.add(("ua_vh", lambda: UB_yarim_halka()), TRS((0, y, 0), s=(1.02, 1, 1.02)), KOYU)
    S.add(CYL, TRS((0, 0.05, 0), s=(1.0, 0.08, 1.0)), KOYU)
    g = sm((k - 0.72) / 0.28)
    S.add(CYL, TRS((-0.35 * g, 2.98 + 0.75 * g, 0), rz(0.6 * g), (1.03, 0.07, 1.03)), KOYU)
    rng = np.random.default_rng(6)
    for i in range(640):
        a, r = PI + PI * rng.uniform(), 0.9 * math.sqrt(rng.uniform())
        org = i % 2
        y0 = 0.14 + 1.15 * rng.uniform() + (1.2 if org else 0.0)
        y1 = 0.14 + 2.35 * rng.uniform()
        y = y0 + (y1 - y0) * sm(k * 1.7)
        z = r * math.sin(a) * (0.98 if i % 5 else 0.05)
        q = sm((k - 0.45) / 0.4) * (0.6 + 0.4 * math.sin(u * 5 + i))
        m = Mat(srgb((214, 128, 52)) if org else srgb((186, 186, 178)), 0.85, emi=(1.0 * q, 0.34 * q, 0.05 * q))
        S.add(SPH_LO, TRS((r * math.cos(a), y, z), s=0.075), m)
    if k > 0.4:
        S.light((0, 1.4, 0.9), 3.2, (1.0, 0.5, 0.2), 1.1 * sm((k - 0.4) / 0.5))
    for i in range(int(46 * g)):
        f = (u * 0.35 + rng.uniform()) % 1
        S.particle((rng.normal(0.35, 0.25 + 0.4 * f), 3.0 + 2.6 * f, rng.normal(0, 0.25 + 0.3 * f)), 0.5 + 0.8 * f, (0.42, 0.40, 0.38, 0.16 * (1 - f)), kind=1, seed=i * 0.7, rot=i)
    _isik(S)


def UB_yarim_halka():
    return yakit.m_arc_tube(1.0, 0.965, PI, 2 * PI, 72) * np.array([1, 0.07, 1, 1, 1, 1], np.float32)


# ================================================================= SILINDIR
def silindir(S, u, k, kesik=0.0):
    """dik beton kap ve cevresindekiler; k ile kapagi kalkar, icinde celik kap ve demet baslari."""
    S.add(BOX, TRS((0, -0.5, 0), s=(4000, 0.4, 4000)), CIM)
    for i in range(50):
        UC.agac2(S, -90 + i * 3.7, 0, -62 - 10 * math.sin(i * 2.1), 8 + 3 * math.sin(i * 1.3), i % 3, 1)
    S.add(BOX, TRS((0, -0.3, 0), s=(60, 0.6, 60)), Mat(srgb((112, 114, 114)), 0.95, 0.0, pat="beton", scale=0.4))
    for i, (x, z) in enumerate(((-6, -5), (0, -7), (6, -5), (12, -7), (-12, -7))):
        YY.dik_kap(S, TRS((x, 0, z)))
    YY.dik_kap(S, E, cut=1.0, kanister_on=False)
    if k < 0.999 or True:
        YY.kanister(S, TRS((0, 0.4, 0)), cut=1.0 if kesik > 0.5 else 0.0, kapak=0.0)
    q = sm(k)
    S.add(CYL, TRS((2.6 * sm((k - 0.55) / 0.45), 5.92 + 2.4 * q, -0.4 * q), s=(1.72, 0.24, 1.72)), CELIK)
    if kesik < 0.5:
        S.add(("ua_on", lambda: yakit.m_arc_tube(1.7, 0.97, 0, PI, 72)), TRS((0, 2.9, 0), s=(1, 5.8, 1)), YY.BETON)
    S.light((0, 6.8, 2.0), 5, (1, 0.95, 0.85), 0.8)


def cubuk(S, u, k):
    """yakit cubugu kesiti: ince boru, icinde kati parcalar; demet arkada."""
    zemin(S)
    S.add(("ua_ck", lambda: yakit.m_arc_tube(0.42, 0.36, PI, 2 * PI, 64)), TRS((0, 1.6, 0), rz(PI / 2) , (1, 5.6, 1)) , CELIK)
    for i in range(9):
        x = -2.48 + i * 0.62
        S.add(("ua_pel", lambda: santral.m_chamfer_box(1, 1, 1, 0.01)), TRS((99, 0, 0), s=0.01), KOYU)
        S.add(CYL, TRS((x + 1.0 * sm(k) * (1 if i == 8 else 0), 1.6, 0.0), rz(PI / 2), (0.345, 0.58, 0.345)), Mat(srgb((62, 60, 62)), 0.8))
        g = 0.5 + 0.5 * math.sin(u * 1.4 + i)
        for q in range(3):                                                    # disari cikan isinim cizgileri
            f = (u * 0.45 + q / 3 + i * 0.21) % 1
            a = 0.6 + 1.9 * ((i * 0.37 + q * 0.31) % 1)
            p = np.array((x + 1.5 * f * math.cos(a), 1.95 + 1.5 * f * math.sin(a), 0.15))
            S.add(CYL_LO, align(tuple(p), tuple(p + 0.22 * np.array((math.cos(a), math.sin(a), 0))), 0.012), Mat(srgb((236, 170, 80)), 0.5, emi=(0.9 * (1 - f), 0.5 * (1 - f), 0.12 * (1 - f))))
    for x in (-1.8, 1.8):
        S.add(BOX, TRS((x, 0.58, 0), s=(0.3, 1.16, 0.7)), KIR)
    _isik(S)


# ================================================================= YUZ KOVA VE IP
def _m_kova():
    return m_lathe([(0.0, 0.0), (0.15, 0.0), (0.20, 0.36), (0.215, 0.36), (0.215, 0.38), (0.19, 0.38), (0.185, 0.32), (0.0, 0.32)], 28)


def kovalar(S, u, k):
    """20 x 5 kova: 95 mavi, 4 gri, 1 turuncu."""
    zemin(S)
    for n in range(100):
        i, j = n % 20, n // 20
        q = clamp(k * 110 - n)
        if q < 0.02:
            continue
        m = MAVI if n < 95 else (KREM if n < 99 else TUR)
        z = 1.7 - j * 0.62
        S.add(("ua_kv", _m_kova), TRS((-4.75 + i * 0.5, 0.25 * (1 - q), z)), m)
    if k > 1:
        S.light((4.75, 1.0, -0.4), 2.0, (1.0, 0.6, 0.25), 0.7 * clamp((k - 1) * 3))
    _isik(S)


def ip(S, u, boy, omur=0.0, kal=1.0):
    """cayirda x boyunca serilen ip (metre); her metrede kucuk kazik, 10 metrede bir uzun; basta insan, 105 m saha olcegi."""
    S.add(BOX, TRS((150, -0.05, 0), s=(9000, 0.1, 9000)), CIM)
    boy = max(0.02, boy)
    r = (0.035 if boy > 30 else 0.02) * kal
    S.add(CYL, TRS((boy / 2, 0.10, 0), rz(PI / 2), (r, boy, r)), PARLAK_T)
    for i in range(0, 301):
        if i % 10 and i > 24:
            continue
        h = 1.0 if i % 10 == 0 else 0.22
        S.add(CYL, TRS((i, h / 2, -0.35), s=(0.03 if i % 10 else 0.06, h, 0.03 if i % 10 else 0.06)), KREM)
        if i % 100 == 0:
            S.add(CYL, TRS((i, 3.0, -1.0), s=(0.09, 6.0, 0.09)), KREM)
            S.add(BOX, TRS((i + 0.9, 5.4, -1.0), s=(1.8, 1.1, 0.04)), TUR)
            if kal > 3:
                S.add(CYL, TRS((i, 5, -1.0), s=(0.5, 10, 0.5)), KREM)
                S.add(BOX, TRS((i + 4, 8.6, -1.0), s=(8, 4, 0.2)), TUR)
    UB._insan(S, -0.6, -0.5, MAVI)
    if omur > 0.02:
        S.add(CYL, TRS((0.04 * omur, 0.10, 0), rz(PI / 2), (0.026, 0.08 * omur, 0.026)), MAVI)
    for j in range(3):                                                        # uc saha: 105 x 68 m
        x = 105 * j + 0.0
        S.add(BOX, TRS((x + 52.5, 0.01, -46), s=(103, 0.02, 68)), Mat(srgb((78, 116, 58) if j % 2 else (88, 128, 64)), 0.98, 0.0, pat="cim", scale=0.3))
        for (cx, cz, w, d) in ((52.5, -12.2, 103, 0.35), (52.5, -80, 103, 0.35), (1, -46, 0.35, 68), (104, -46, 0.35, 68), (52.5, -46, 0.35, 68)):
            S.add(BOX, TRS((x + cx, 0.03, cz), s=(w, 0.02, d)), Mat(srgb((214, 214, 206)), 0.9, cast=False))
    for i in range(46):
        UC.agac2(S, -30 + i * 9.0 + 3 * math.sin(i * 3.1), 0, -110 - 12 * math.cos(i * 1.7), 9 + 3 * math.sin(i * 2.3), i % 3, 1)


def cetvel(S, u, boy=30.0, omur=0.0):
    """masada 30 cm'lik ip ve cetvel; omur: 8 cm'lik mavi parca."""
    S.add(BOX, TRS((0, -0.02, 0), s=(1.4, 0.04, 0.8)), Mat(srgb((104, 78, 56)), 0.88, 0.0, pat="ahsap", scale=3.0))
    S.add(BOX, TRS((0, 0.004, 0.055), s=(0.32, 0.006, 0.040)), Mat(srgb((206, 178, 112)), 0.7))
    for i in range(31):
        S.add(BOX, TRS((-0.15 + i * 0.01, 0.0075, 0.042), s=(0.0009, 0.001, 0.016 if i % 5 == 0 else 0.009)), MURE)
    L = boy * 0.01
    S.add(CYL, TRS((-0.15 + L / 2, 0.006, 0.0), rz(PI / 2), (0.0035, L, 0.0035)), TUR)
    if omur > 0.02:
        S.add(CYL, TRS((-0.15 + 0.04 * omur, 0.006, -0.03), rz(PI / 2), (0.0035, 0.08 * omur, 0.0035)), MAVI)


def ayir(S, u, k):
    """yakit yigini uc parcaya ayrilir: yeniden kullanilacak buyuk mavi, kalan kucuk turuncu."""
    zemin(S)
    q = sm(k)
    rng = np.random.default_rng(9)
    for n in range(216):
        i, j, l = n % 6, (n // 6) % 6, n // 36
        tur = n % 24 == 7
        x0, y0, z0 = (i - 2.5) * 0.36, 0.2 + j * 0.36, (l - 2.5) * 0.36
        if tur:
            m = n // 24
            x1, y1, z1 = 2.6 + (m % 3) * 0.36, 0.2 + 0.36 * (m // 3), 0.0
        else:
            x1, y1, z1 = x0 - 1.4, y0, z0
        f = clamp(q * 1.4 - 0.4 * ((n * 0.37) % 1))
        S.add(BOX, TRS((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f + (1.6 * math.sin(PI * f) if tur else 0), z0 + (z1 - z0) * f), s=0.32), (TUR if tur else Mat(srgb((74, 80, 88)) if q < 0.05 else srgb((60 + 14 * (1 - q), 128 - 48 * (1 - q), 168 - 80 * (1 - q))), 0.6)))
    _isik(S)


# ================================================================= OKLO
def tarti(S, u, k=1.0):
    """laboratuvar: iki sutun atom sayaci; 720 ve 717 tane kucuk kure (24 x 30 dizi), uc bos yuva."""
    zemin(S, (74, 82, 92))
    for s, n in ((-1, 720), (1, 717)):
        x = s * 2.3
        S.add(BOX, TRS((x, 1.95, -0.16), s=(3.5, 3.6, 0.12)), KOYU)
        for m in range(int(720 * clamp(k))):
            i, j = m % 24, m // 24
            p = (x - 1.61 + i * 0.14, 3.58 - j * 0.113, -0.06)
            if m >= n:
                S.add(("ua_bos", lambda: m_torus(0.05, 0.010, 20, 6)), TRS(p, rx(PI / 2)), PARLAK_T)
            else:
                S.add(SPH_LO, TRS(p, s=0.044), MAVI)
    _isik(S)


def maden(S, u):
    """kizil toprakta basamakli acik ocak ve is makinesi yerine sade kamyon; cevrede orman."""
    S.add(("ua_mad", lambda: UC.m_yuzey(np.linspace(-150, 150, 220), np.linspace(-150, 60, 160), _ocak)), E, Mat(srgb((156, 92, 58)), 0.98, 0.0, pat="beton", scale=0.15))
    for c, d in (((0, -2150), (6000, 4000)), ((0, 2060), (6000, 4000)), ((-1650, -45), (3000, 212)), ((1650, -45), (3000, 212))):
        S.add(BOX, TRS((c[0], 0.6, c[1]), s=(d[0], 0.8, d[1])), Mat(srgb((104, 122, 66)), 0.98, 0.0, pat="cim", scale=0.05))
    rng = np.random.default_rng(31)
    for i in range(170):
        a, r = rng.uniform(0, 2 * PI), rng.uniform(82, 145)
        x, z = r * math.cos(a), -45 + r * math.sin(a) * 0.9
        if z > 34 or abs(x) > 148:
            continue
        UC.agac2(S, x, 1.0, z, rng.uniform(9, 16), i % 2, 1)


def _ocak(X, Z):
    R = np.sqrt((X / 1.25) ** 2 + (Z + 45) ** 2)
    d = np.clip((66 - R) / 9.0, 0, 5)
    f = np.floor(d)
    return 1.0 - 6.0 * (f + np.clip((d - f) * 4, 0, 1)) + 0.25 * np.sin(X * 0.8) * np.sin(Z * 0.9)


def oklo(S, u, su=1.0, kor=0.0, zaman=0.0):
    """kaya kesiti: cevher mercegi, sizan su, isinma; zaman 0..1: ustteki daglar degisir, turuncu taneler yerinde, birkaci kayar."""
    def dag(X, Z):
        a = 2.2 * np.exp(-((X + 5 - 6 * zaman) / 4.0) ** 2) * (1 - 0.7 * zaman) + 1.8 * np.exp(-((X - 6 + 3 * zaman) / 3.2) ** 2) * (0.3 + 0.9 * zaman)
        return a * np.clip(-Z / 5, 0, 1) + 0.08 + 0.05 * np.sin(X * 2 + zaman * 9)
    S.add(("ua_dag%d" % int(zaman * 40), lambda: UC.m_yuzey(np.linspace(-60, 60, 260), np.linspace(-24, 0, 50), dag)), E, CIM if zaman < 0.45 else Mat(srgb((104, 124, 74)), 0.98, 0.0, pat="cim", scale=0.25))
    for y, h, c in ((-0.75, 1.5, (150, 98, 66)), (-2.6, 2.2, (128, 112, 96)), (-5.2, 3.0, (112, 104, 100)), (-9.7, 6.0, (88, 82, 82))):
        S.add(BOX, TRS((0, y, -4), s=(120, h, 8)), Mat(srgb(c), 0.97, 0.0, pat="toprak", scale=0.8))
    S.add(SPH, TRS((0, -5.0, 0.0), rz(0.12), (3.4, 0.95, 0.25)), Mat(srgb((58, 54, 58)), 0.8, emi=(0.55 * kor, 0.17 * kor, 0.03 * kor)))
    if kor > 0.05:
        S.light((0, -4.6, 1.6), 5.0, (1.0, 0.5, 0.2), 1.0 * kor)
    W = Mat(srgb((86, 178, 214)), 0.4, emi=(0.03, 0.12, 0.17))
    rng = np.random.default_rng(3)
    if su > 0.02:
        for i in range(260):
            f = (u * 0.10 + rng.uniform()) % 1
            x0 = rng.uniform(-3.4, 3.4)
            y = -0.1 - 4.3 * f
            if rng.uniform() < su:
                S.add(SPH_LO, TRS((x0 + 0.35 * math.sin(f * 7 + i), y, 0.05), s=(0.035, 0.06, 0.035)), W)
    if kor > 0.05:
        for i in range(60):
            f = (u * 0.35 + rng.uniform()) % 1
            S.add(SPH_LO, TRS((rng.uniform(-2.2, 2.2), -4.3 + 1.2 * f, 0.10), s=0.07 * (1 - f) * kor), Mat(srgb((210, 214, 216)), 0.4, alpha=0.7))
    n = 120
    for i in range(n):                                                        # atik taneleri
        a, r = rng.uniform(0, 2 * PI), math.sqrt(rng.uniform())
        x, y = 3.0 * r * math.cos(a), -5.0 + 0.75 * r * math.sin(a) + 0.12 * 3.0 * r * math.cos(a)
        g = clamp((kor * 1.2 + zaman * 30) - i / n)
        if g < 0.02:
            continue
        if i % 8 == 0:                                                        # hareketli olanlar
            x += (0.8 + 1.7 * rng.uniform()) * (1 if x > 0 else -1) * sm(zaman * 1.5)
            y += (0.3 + 0.8 * rng.uniform()) * sm(zaman * 1.5)
            m = Mat(srgb((236, 200, 110)), 0.5, emi=(0.45, 0.32, 0.10))
        else:
            m = PARLAK_T
        S.add(SPH_LO, TRS((x, y, 0.26), s=0.085 * g), m)
    S.light((0, 1, 7), 16, (1, 0.97, 0.9), 0.5)


# ================================================================= KIL
def orman(S, u, kesit=0.0):
    """kil ocagi: dik duran agac govdeleri; kesit: ustte kumda akan su, altta kilde kuru govdeler."""
    G = Mat(srgb((116, 86, 60)), 0.95, 0.0, pat="ahsap", scale=1.2)
    K = Mat(srgb((132, 136, 140)), 0.97, 0.0, pat="toprak", scale=0.7)
    yerler = [(-5.2, -1.5, 0.62, 3.0), (-2.2, 0.2, 0.75, 3.6), (1.0, -1.2, 0.55, 2.6), (4.0, 0.0, 0.7, 3.3), (6.8, -2.0, 0.5, 2.8), (-8.0, 0.1, 0.55, 3.2)]
    if kesit < 0.5:
        S.add(BOX, TRS((0, -0.1, 0), s=(400, 0.2, 400)), K)
        for i in range(4):
            S.add(BOX, TRS((0, 1.2 + i * 2.2, -9 - i * 3.4), s=(200, 2.4, 7)), K if i < 3 else Mat(srgb((184, 156, 108)), 0.98, 0.0, pat="toprak", scale=0.5))
        S.add(BOX, TRS((0, 9.4, -60), s=(400, 0.3, 90)), CIM)
        for x, z, r, h in yerler:
            S.add(("ua_gov", _m_govde), TRS((x, 0, z), ry(x), (r, h, r)), G)
        for (x, z) in ((-3.7, 1.6), (2.6, 1.7)):
            UB._insan(S, x, z, Mat(srgb((178, 96, 44)), 0.8))
    else:
        S.add(BOX, TRS((0, -0.4, -4), s=(80, 9.0, 6)), K)
        S.add(BOX, TRS((0, 5.4, -4), s=(80, 2.6, 6)), Mat(srgb((190, 160, 108)), 0.98, 0.0, pat="toprak", scale=0.8))
        S.add(BOX, TRS((0, 6.8, -40), s=(300, 0.3, 80)), CIM)
        for x, z, r, h in yerler:
            S.add(("ua_gov", _m_govde), TRS((x, -1.0, -1.05), ry(x), (r, h * 1.2, r)), G)
        W = Mat(srgb((86, 178, 214)), 0.4, emi=(0.03, 0.12, 0.17))
        rng = np.random.default_rng(8)
        for i in range(420):
            f = (u * rng.uniform(0.05, 0.09) + rng.uniform()) % 1
            y = 4.22 + 2.2 * rng.uniform() ** 1.6
            S.add(SPH_LO, TRS((-14 + 28 * f, y + 0.05 * math.sin(f * 30 + i), -0.95), s=(0.075, 0.04, 0.04)), W)
        S.light((0, 4, 6), 14, (1, 0.97, 0.9), 0.5)


def _m_govde(n=40, ny=12):
    o = []
    def R(a, y):
        return (1.0 + 0.55 * math.exp(-y * 7)) * (1 + 0.05 * math.sin(5 * a) + 0.03 * math.sin(11 * a + y * 6)) * (1 - 0.12 * y)
    T = lambda a: 1.0 + 0.09 * math.sin(3 * a) + 0.05 * math.sin(7 * a)
    P = lambda a, y: np.array((R(a, y) * math.cos(a), y * T(a), R(a, y) * math.sin(a)))
    for i in range(n):
        a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n
        for j in range(ny):
            q = [P(a, j / ny), P(b, j / ny), P(b, (j + 1) / ny), P(a, (j + 1) / ny)]
            nr = np.array((math.cos((a + b) / 2), 0.1, math.sin((a + b) / 2)))
            for k in (0, 1, 2, 0, 2, 3):
                o.append((*q[k], *nr))
        for q in (np.array((0, 0.96, 0)), P(a, 1), P(b, 1)):
            o.append((*q, 0, 1, 0))
    return np.array(o, np.float32)


def mezar(S, u):
    """toprak kesiti: ahsap sandik, cevresinde komur ve kil katmani."""
    S.add(BOX, TRS((0, -0.05, -30), s=(300, 0.1, 54)), CIM)
    S.add(("ua_tep", lambda: UC.m_yuzey(np.linspace(-7, 7, 60), np.linspace(-9, -3, 30), lambda X, Z: 1.5 * np.exp(-(X / 3.5) ** 2) * np.exp(-((Z + 6) / 2.4) ** 2))), E, CIM)
    S.add(BOX, TRS((0, -4.5, -3.0), s=(90, 9.0, 4)), TOPR)
    S.add(BOX, TRS((0, -3.4, -0.95), s=(7.2, 4.0, 0.5)), Mat(srgb((184, 176, 160)), 0.97, 0.0, pat="beton", scale=1.2))
    S.add(BOX, TRS((0, -3.4, -0.80), s=(6.0, 2.9, 0.5)), Mat(srgb((38, 36, 36)), 0.98, 0.0, pat="beton", scale=2.5))
    S.add(BOX, TRS((0, -3.4, -0.62), s=(4.9, 2.0, 0.5)), AH)
    S.add(BOX, TRS((0, -3.4, -0.36), s=(4.4, 1.55, 0.06)), Mat(srgb((62, 44, 34)), 0.95))
    S.add(BOX, TRS((-0.3, -3.62, -0.1), s=(3.0, 0.55, 0.5)), Mat(srgb((132, 52, 40)), 0.6, 0.0, pat="ahsap", scale=1.0))
    for i, (x, c) in enumerate(((1.55, (176, 128, 64)), (1.95, (92, 128, 120)), (-1.98, (176, 128, 64)))):
        S.add(("ua_vz", lambda: m_lathe([(0.0, 0.0), (0.10, 0.0), (0.16, 0.14), (0.14, 0.28), (0.07, 0.36), (0.09, 0.40), (0.0, 0.40)], 28)), TRS((x, -4.15, -0.05)), Mat(srgb(c), 0.5))
    S.light((0, -2.4, 2.0), 6, (1.0, 0.92, 0.78), 0.8)


def _m_top():
    return m_lathe([(0.0, -1.55), (0.12, -1.52), (0.16, -1.40), (0.10, -1.32), (0.40, -1.25), (0.42, -0.9), (0.38, -0.86), (0.36, -0.1), (0.32, -0.05), (0.27, 1.35), (0.34, 1.45), (0.34, 1.55), (0.20, 1.56), (0.18, 1.2), (0.0, 1.2)], 48)


def top(S, u):
    """deniz dibi: camura yari gomulu tunc top, batik kaburgalari, suzulen kucuk taneler."""
    S.add(("ua_dip", lambda: UC.m_yuzey(np.linspace(-40, 40, 160), np.linspace(-50, 12, 120), lambda X, Z: 0.18 * np.sin(X * 0.7 + np.sin(Z * 0.4)) + 0.12 * np.sin(Z * 0.9) + 0.9 * np.clip((-Z - 12) / 30, 0, 1))), E, Mat(srgb((50, 62, 60)), 0.98, 0.0, pat="toprak", scale=0.7))
    M = Mat(srgb((108, 116, 62)), 0.45, 0.6)
    T = TRS((0, 0.30, 0.6), ry(0.35) @ rz(PI / 2 + 0.16))
    S.add(("ua_top", _m_top), T, M)
    for y in (-0.88, -0.08, 0.7):
        S.add(("ua_th%d" % int(y * 100), lambda: m_torus(0.40 if y < -0.5 else 0.345 if y < 0.3 else 0.31, 0.03, 48, 10)), T @ TRS((0, y, 0)), M)
    S.add(CYL, T @ TRS((0, -0.35, 0), rx(PI / 2), (0.09, 1.0, 0.09)), M)
    for i in range(6):
        S.add(CYL_LO, align((-5 + i * 1.7, 0, -6.0), (-5.6 + i * 1.75, 3.0 - 0.3 * abs(i - 2), -7.6), 0.14), Mat(srgb((64, 58, 48)), 0.95))
    rng = np.random.default_rng(2)
    for i in range(150):
        p = (rng.uniform(-7, 7), (rng.uniform(0, 6) + u * 0.05) % 6, rng.uniform(-8, 5))
        S.add(SPH_LO, TRS(p, s=0.012), Mat(srgb((160, 186, 186)), 0.6, emi=(0.08, 0.12, 0.12)))
    S.add(BOX, TRS((0, 10, -16), s=(200, 40, 0.2)), Mat(srgb((14, 44, 56)), 1.0, emi=(0.004, 0.022, 0.032)))
    S.light((1.5, 3.2, 3.4), 8, (0.75, 0.95, 1.0), 1.2)


def katman(S, u, k):
    """yarim kesit: bakir kap (demetli), kil halka, kaya; k ile sirayla kapanir."""
    zemin(S)
    kk = [sm(k * 3 - i) for i in range(3)]
    S.add(_yarim("ua_bk", 0.62, 0.53), TRS((0, 2.0, 0), s=(1, 3.4, 1)), BAKIR)
    S.add(CYL, TRS((0, 0.28, 0), s=(0.62, 0.10, 0.62)), BAKIR)
    yakit_n = [(-0.24, -0.1), (0.0, -0.1), (0.24, -0.1), (-0.12, -0.32), (0.12, -0.32)]
    for x, z in yakit_n:
        S.add(BOX, TRS((x, 1.95, z), s=(0.17, 3.0, 0.17)), Mat(srgb((92, 98, 106)), 0.4, 0.6))
    S.add(CYL, TRS((0, 3.72 + 1.5 * (1 - kk[0]), 0), s=(0.62, 0.12, 0.62)), BAKIR)
    if kk[1] > 0.02:
        d = 1.6 * (1 - kk[1])
        for i in range(6):
            S.add(("ua_kl", lambda: yakit.m_arc_tube(1.15, 0.64, PI, 2 * PI, 72)), TRS((0, 0.55 + i * 0.62 + d * (1 + i * 0.35), 0), s=(1, 0.60, 1)), Mat(srgb((150, 132, 108) if i % 2 else (140, 122, 100)), 0.98, 0.0, pat="beton", scale=1.6))
    if kk[2] > 0.02:
        S.add(("ua_ky", lambda: yakit.m_arc_tube(2.3, 1.17, PI, 2 * PI, 72)), TRS((0, 2.1 - 4.2 * (1 - kk[2]), 0), s=(1, 4.1, 1)), KAYA)
    _isik(S)


# ================================================================= ONKALO
def giris(S, u):
    """karli orman, kucuk giris yapisi ve rampa agzi."""
    S.add(BOX, TRS((0, -0.5, -150), s=(1200, 1.0, 700)), Mat(srgb((186, 192, 198)), 0.95))
    S.add(BOX, TRS((0, 3.6, -9), s=(12, 7.2, 10)), Mat(srgb((104, 108, 110)), 0.9, 0.0, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 2.4, -3.9), s=(6.2, 4.8, 0.5)), SIYAH)
    S.add(BOX, TRS((0, 7.4, -9), s=(12.6, 0.4, 10.6)), Mat(srgb((192, 198, 204)), 0.95))
    S.add(BOX, TRS((0, 0.02, 14), s=(6.4, 0.06, 40)), Mat(srgb((92, 94, 98)), 0.95, 0.0, pat="beton", scale=0.5))
    for s in (-1, 1):
        S.add(CYL, TRS((s * 3.4, 4.9, -3.6), s=(0.12, 0.2, 0.12)), Mat(srgb((230, 200, 140)), 0.5, emi=(1.0, 0.75, 0.35)))
    rng = np.random.default_rng(12)
    for i in range(170):
        x, z = rng.uniform(-90, 90), rng.uniform(-110, 14)
        if abs(x) < 11 and z > -18:
            continue
        cam_agac(S, x, z, rng.uniform(8, 15))
    S.light((0, 3, 0), 9, (1, 0.8, 0.5), 0.8)


def cam_agac(S, x, z, h):
    S.add(CYL_LO, TRS((x, h * 0.12, z), s=(0.16, h * 0.24, 0.16)), AH)
    for i in range(4):
        r = h * 0.20 * (1 - i * 0.21)
        S.add(("ua_kon", lambda: m_lathe([(1.0, 0.0), (0.5, 0.42), (0.0, 1.0)], 12)), TRS((x, h * (0.14 + i * 0.20), z), ry(x + i), (r, h * 0.30, r)), Mat(srgb((52, 78, 58) if i % 2 else (58, 86, 64)), 0.95))


def tunel_ic(S, u, indir):
    """depolama tuneli: bakir kap yerdeki kuyuya iner, yaninda kil halkalar."""
    YY.tunel(S, u, indir=0.9995)
    z = -2.0
    y = 0.3 - 4.4 * clamp(indir)
    S.add(("ua_bkap", lambda: m_lathe([(0.0, 0.0), (0.50, 0.0), (0.52, 0.05), (0.52, 4.0), (0.48, 4.1), (0.0, 4.1)], 56)), TRS((0, y + 0.1, z)), BAKIR)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(BOX, TRS((sx * 1.7, 2.35, z + sz * 1.0), s=(0.16, 4.7, 0.16)), Mat(srgb((214, 150, 40)), 0.6))
    S.add(BOX, TRS((0, 4.78, z), s=(3.6, 0.24, 0.5)), Mat(srgb((214, 150, 40)), 0.6))
    yt = y + 4.2
    if yt < 4.6:
        S.add(CYL, TRS((0, (4.7 + yt) / 2, z), s=(0.035, 4.7 - yt, 0.035)), CELIK)
    for i in range(3):
        S.add(("ua_hal", lambda: m_torus(0.72, 0.17, 48, 12)), TRS((-1.55, 0.18 + i * 0.34, 1.2)), KIL)


def derin(S, u, zaman=0.0, sondaj=0.0, volkan=0.0):
    """derinlik kesiti (1 birim = 20 m): 430 m'de tuneller, sari cetvel; zaman: buz ortusu gelir gider; sondaj: ustte kule, asagi inen matkap."""
    S.add(BOX, TRS((0, -0.1, -20), s=(260, 0.2, 40)), Mat(srgb((104, 128, 84)), 0.98, 0.0, pat="cim", scale=0.25))
    for y0, y1, c in ((-0.2, -3, (136, 112, 92)), (-3, -12, (118, 112, 108)), (-12, -32, (100, 98, 98))):
        S.add(BOX, TRS((0, (y0 + y1) / 2, -10), s=(260, y0 - y1, 20)), Mat(srgb(c), 0.96, 0.0, pat="toprak", scale=0.5))
    P = [(-9 + 6 * (i % 2) + 0.0, -i * 2.7) for i in range(9)]
    for a, b in zip(P[:-1], P[1:]):
        S.add(BOX, align((a[0], a[1], 0.05), (b[0], b[1], 0.05), 0.22), SIYAH)
    S.add(BOX, TRS((2.5, -21.5, 0.05), s=(24, 0.55, 0.2)), SIYAH)
    for i in range(12):
        x = -7 + i * 1.75
        S.add(BOX, TRS((x, -22.3, 0.06), s=(0.62, 1.15, 0.22)), Mat(srgb((150, 132, 108)), 0.95))
        S.add(BOX, TRS((x, -22.3, 0.12), s=(0.30, 0.85, 0.22)), BAKIR)
    for i in range(5):
        S.add(BOX, TRS((14.5, -i * 5.0, 0.12), s=(0.9, 0.08, 0.2)), PARLAK_T)
    S.add(BOX, TRS((14.95, -10.75, 0.12), s=(0.08, 21.5, 0.2)), PARLAK_T)
    b = math.sin(PI * clamp(zaman * 1.25)) if zaman < 0.8 else 0.0
    if b > 0.03:
        S.add(("ua_buz", lambda: UC.m_yuzey(np.linspace(-1, 1, 90), np.linspace(-1, 0, 30), lambda X, Z: (1 - X ** 4) * (0.8 + 0.12 * np.sin(X * 14) + 0.08 * np.sin(Z * 21 + X * 9)))), TRS((0, 0, 0), s=(60, 5.5 * b, 30)), Mat(srgb((176, 200, 214)), 0.35, alpha=0.96))
        S.add(BOX, TRS((0, 2.0 * b, 0.0), s=(100, 4.0 * b, 0.1)), Mat(srgb((160, 188, 206)), 0.4))
    else:
        rng = np.random.default_rng(5)
        for i in range(60):
            x, z = rng.uniform(-40, 40), rng.uniform(-24, -1.5)
            cam_agac(S, x, z, rng.uniform(1.0, 1.7))
    if volkan > 0.02:
        S.add(("ua_vol", lambda: m_lathe([(1.0, 0.0), (0.55, 0.42), (0.22, 0.92), (0.12, 1.0), (0.10, 0.94), (0.0, 0.94)], 48)), TRS((-14, 0, -26), s=(13, 9 * volkan, 13)), Mat(srgb((92, 82, 78)), 0.97, 0.0, pat="toprak", scale=0.5))
        S.add(SPH_LO, TRS((-14, 8.5 * volkan, -26), s=(1.4, 0.35, 1.4)), Mat(srgb((220, 90, 30)), 0.6, emi=(1.4, 0.4, 0.08)))
        rg = np.random.default_rng(7)
        for i in range(90):
            f = (u * 0.10 + rg.uniform()) % 1
            S.particle((-14 + rg.normal(0, 0.5 + 1.8 * f) + 3 * f, 8.8 * volkan + 7 * f, -26 + rg.normal(0, 0.6 + f)), 1.3 + 2.6 * f, (0.36, 0.34, 0.33, 0.20 * (1 - f) * volkan), kind=1, seed=i * 0.7, rot=i)
    if sondaj > 0.02:
        for s in (-1, 1):
            S.add(CYL_LO, align((5 + s * 1.1, 0, -0.4), (5, 5.0, -0.4), 0.13), KOYU)
        for i in range(4):
            S.add(BOX, TRS((5, 0.9 + i, -0.4), s=(1.9 - i * 0.42, 0.12, 0.12)), KOYU)
        d = 20.5 * sm(sondaj)
        S.add(CYL, TRS((5, 2 - (d + 2) / 2, 0.25), s=(0.10, d + 2, 0.10)), Mat(srgb((214, 150, 40)), 0.5, 0.3))
    S.light((0, 2, 14), 40, (1, 0.97, 0.9), 0.35)


# ================================================================= UNUTMAK
def yikim(S, u, k):
    """anit taslari: zamanla insanlar sokup goturur (k 0..1)."""
    S.add(("ua_col", lambda: UC.m_yuzey(np.linspace(-160, 160, 160), np.linspace(-260, 60, 160), lambda X, Z: 0 * X)), E, KUM)
    for i in range(6):
        x = -6.5 + i * 2.6
        f = clamp(k * 7.5 - ((i * 4) % 6) - 0.4)
        T = TRS((x, 0, -0.5 - (i % 2) * 1.4))
        if f < 1:
            S.add(("ua_dik", lambda: santral.m_chamfer_box(1.0, 1.0, 1.0, 0.10)), T @ TRS((0, 0, 0), rx(-1.45 * sm(f))) @ TRS((0, 2.0, 0), s=(1.3, 4.0, 0.7)), TAS)
        else:
            for j in range(4):
                S.add(("ua_dik", lambda: santral.m_chamfer_box(1.0, 1.0, 1.0, 0.10)), T @ TRS((-0.6 + 0.45 * j, 0.2, -1.2 + 0.5 * (j % 2)), ry(j), (0.5, 0.42, 0.5)), TAS)
        if 0.02 < f:
            UB._insan(S, x + 0.9, 1.1, MAVI if i % 2 else Mat(srgb((150, 60, 46)), 0.8))
        S.add(BOX, T @ TRS((0, 0.05, 0), s=(1.7, 0.12, 1.1)), Mat(srgb((120, 112, 100)), 0.95))


def defter(S, u, k):
    """yan yana kusaklar: defter elden ele gecer (k 0..1)."""
    zemin(S)
    R = [(60, 112, 142), (150, 60, 46), (92, 128, 74), (176, 128, 64), (96, 88, 120), (60, 128, 120)]
    for i in range(6):
        S.add(CYL, TRS((-4.0 + i * 1.6, 0.06, 0), s=(0.55, 0.12, 0.55)), Mat(srgb((74, 78, 84)), 0.7))
        UB._insan(S, -4.0 + i * 1.6, 0.0, Mat(srgb(R[i]), 0.75), 0.12)
    f = clamp(k) * 5
    x = -4.0 + 1.6 * (math.floor(f) + sm((f % 1) * 1.4)) if f < 5 else 4.0
    y = 1.25 + 0.35 * math.sin(PI * clamp((f % 1) * 1.4))
    T = TRS((x, y, 0.55), rx(0.9))
    S.add(BOX, T @ TRS((0, 0, 0), s=(0.76, 0.09, 0.56)), TUR)
    S.add(BOX, T @ TRS((0, 0.012, 0.012), s=(0.72, 0.08, 0.52)), KAGIT)
    S.light((x, y + 0.8, 1.6), 2.4, (1.0, 0.85, 0.6), 0.9)
    _isik(S)


def kiyi_santral(S, u):
    """deniz kiyisinda dort koruma binasi (sade, genel gorunus)."""
    S.add(("ua_kiy", lambda: UC.m_yuzey(np.linspace(-500, 500, 200), np.linspace(-700, 20, 160), lambda X, Z: 2.0 + 70 * np.clip((-Z - 190) / 420, 0, 1) * (0.7 + 0.3 * np.sin(X * 0.012 + 1)) + 6 * np.clip((-Z - 190) / 420, 0, 1) * np.sin(X * 0.05) * np.sin(Z * 0.04))), E, Mat(srgb((138, 128, 92)), 0.98, 0.0, pat="cim", scale=0.08))
    S.add(BOX, TRS((0, -1.0, 500), s=(3000, 2.0, 1000)), Mat(srgb((40, 96, 122)), 0.18, 0.0))
    S.add(BOX, TRS((0, 0.5, 14), s=(1000, 3.2, 14)), Mat(srgb((140, 136, 128)), 0.95, 0.0, pat="beton", scale=0.2))
    for i in range(4):
        x = -150 + i * 100
        santral.containment_pwr(S, TRS((x, 2, -90)))
        santral.building(S, TRS((x + 4, 2, -36)), 58, 24, 30)


def insaat(S, u, k=1.0):
    """temel, kolonlar ve kule vinc: kurulan bir tesis (genel)."""
    S.add(BOX, TRS((0, -0.6, 0), s=(3000, 1.0, 3000)), CIM)
    S.add(BOX, TRS((0, -0.05, 0), s=(70, 0.3, 50)), Mat(srgb((140, 120, 96)), 0.98, 0.0, pat="toprak", scale=0.3))
    B = Mat(srgb((142, 142, 138)), 0.95, 0.0, pat="beton", scale=0.4)
    S.add(BOX, TRS((0, 0.5, 0), s=(40, 0.9, 22)), B)
    for i in range(7):
        for z in (-9, 9):
            S.add(BOX, TRS((-18 + i * 6, 0.9 + 3.5 * clamp(k * 2 - i * 0.1), z), s=(0.8, 7.0 * clamp(k * 2 - i * 0.1), 0.8)), B)
    q = sm(k)
    S.add(BOX, TRS((-18 + 11 * q, 8.2, 0), s=(22 * q + 0.1, 0.6, 20)), B)
    Y = Mat(srgb((214, 150, 40)), 0.6)
    S.add(BOX, TRS((14, 13, -15), s=(1.0, 26, 1.0)), Y)
    a = 0.9 + 0.35 * math.sin(u * 0.25)
    T = TRS((14, 26, -15), ry(a))
    S.add(BOX, T @ TRS((-10, 0.4, 0), s=(30, 0.8, 0.8)), Y)
    S.add(BOX, T @ TRS((6.5, -0.6, 0), s=(3, 2, 1.6)), B)
    S.add(CYL_LO, T @ TRS((-18, -6, 0), s=(0.06, 12, 0.06)), KOYU)
    S.add(BOX, T @ TRS((-18, -12.4, 0), s=(3, 0.8, 1.2)), B)
    for i in range(50):
        UC.agac2(S, -110 + i * 4.6, 0, -75 - 12 * math.sin(i * 2.1), 9 + 3 * math.sin(i * 1.3), i % 3, 1)


def iki_metal(S, u):
    """solda tunc top, sagda saf bakir kap: benzer ama ayni degil."""
    zemin(S)
    M = Mat(srgb((116, 122, 72)), 0.45, 0.6)
    S.add(BOX, TRS((-1.9, 0.35, 0), s=(2.6, 0.7, 1.4)), KIR)
    S.add(("ua_top", _m_top), TRS((-1.9, 1.12, 0), rz(PI / 2) , 0.95), M)
    S.add(CYL, TRS((1.9, 0.15, 0), s=(0.95, 0.3, 0.95)), KIR)
    S.add(("ua_bkap", lambda: m_lathe([(0.0, 0.0), (0.50, 0.0), (0.52, 0.05), (0.52, 4.0), (0.48, 4.1), (0.0, 4.1)], 56)), TRS((1.9, 0.3, 0), s=(1, 0.75, 1)), BAKIR)
    _isik(S)


def kaplar(S, u, k):
    """100 x 60 = 6.000 bakir kap."""
    zemin(S)
    for n in range(6000):
        i, j = n % 100, n // 100
        if n / 6000 > k:
            break
        S.add(CYL_LO, TRS((-9.9 + i * 0.2, 0.22, 3.0 - j * 0.22), s=(0.05, 0.44, 0.05)), BAKIR)
    _isik(S)
