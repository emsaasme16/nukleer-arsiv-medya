"""Bolum 20 modelleri (kucuk reaktorler ve fuzyon): iki kaide, dort soru, guc kupleri, cizim panosu, tencereler, maliyet
bloklari, ogrenme basamaklari, siparis dugumu, kucuk kapta dogal dolasim, fuzyon tepkimesi, deniz suyu taneleri, 45 varil,
miknatis, carpisma, sonen gaz, alan raylari, 192 isin, enerji sutunlari, islak odun, iki esik, dokuz dilimli halka, takvim,
26 maket, lityum, notron yagmuru, sokulen duvar parcasi, karsilastirma tablosu. Genel ve logosuz (2026-12-26)."""
import math
import numpy as np
from gercekci import *
import turler as TU, tokamak as TOK, uc_akk as UE, atom, yakit

E = np.eye(4)
PI = math.pi
clamp, sm = UE.clamp, UE.sm
AH, CELIK, KOYU, SIYAH, KIR = UE.AH, UE.CELIK, UE.KOYU, UE.SIYAH, UE.KIR
KREM, TUR, GRI, MAVI, YESIL, SARI, KIZIL, BET = UE.KREM, UE.TUR, UE.GRI, UE.MAVI, UE.YESIL, UE.SARI, UE.KIZIL, UE.BET
CIM = UE.CIM
zemin, _isik = UE.zemin, UE._isik
SONUK = Mat(srgb((60, 68, 76)), 0.8)
PRO = Mat(srgb((206, 92, 62)), 0.5)
NOT_ = Mat(srgb((96, 140, 182)), 0.5)
CAM = Mat(srgb((120, 170, 200)), 0.5, alpha=0.20)
PLZ = (1.0, 0.36, 0.66)


def _kaide(S, x, z=0.0, r=1.05, h=0.5, m=None):
    S.add(CYL, TRS((x, h / 2, z), s=(r, h, r)), m or KIR)


def _simit(S, T, guc=1.0):
    """kucuk parlayan plazma halkasi ve saydam kap."""
    S.add(("ug_plz", lambda: m_torus(1.0, 0.20, 96, 20)), T, Mat(srgb((230, 110, 160)), 0.6, emi=(0.95 * guc, 0.30 * guc, 0.55 * guc)))
    for k in range(12):
        a = k * PI / 6
        S.add(("ug_bob", lambda: m_torus(0.42, 0.055, 36, 8)), T @ TRS((math.sin(a), 0, math.cos(a)), ry(a - PI / 2)), TOK.BOBIN)
    S.add(CYL, T @ TRS((0, 0, 0), s=(0.30, 1.0, 0.30)), TOK.SOLENOID)


def iki_yol(S, u, a=1.0, b=1.0):
    zemin(S)
    for x, q in ((-2.3, sm(a)), (2.3, sm(b))):
        _kaide(S, x, r=1.5)
        if q < 0.02:
            continue
        T = TRS((x, 0.5 + 1.2 * (1 - q), 0), s=q)
        if x < 0:
            TU.modul(S, T @ TRS((0, 1.45, 0), ry(0.15 * u), 0.175), dik=True)
        else:
            _simit(S, T @ TRS((0, 1.15, 0), rx(0.32) @ ry(0.1 * u), 1.0), 0.8 + 0.1 * math.sin(u * 5))
            S.light((x, 1.8, 1.2), 3.0, PLZ, 0.8 * q)
    _isik(S)


def dort(S, u, k):
    """dort soru: calisma dugmesi, lamba, madeni para yigini, varil."""
    zemin(S)
    for i in range(4):
        x = -4.2 + 2.8 * i
        _kaide(S, x)
        q = sm(clamp(k - i))
        if q < 0.02:
            continue
        T = TRS((x, 0.5 + 1.1 * (1 - q), 0), s=q)
        if i == 0:
            S.add(BOX, T @ TRS((0, 0.65, 0), s=(1.1, 1.3, 0.5)), KOYU)
            S.add(CYL, T @ TRS((0, 0.80, 0.28), rx(PI / 2), (0.32, 0.14, 0.32)), Mat(srgb((92, 180, 96)), 0.5, emi=(0.05, 0.32, 0.07)))
            S.add(CYL, T @ TRS((0, 0.80, 0.25), rx(PI / 2), (0.40, 0.06, 0.40)), CELIK)
            S.add(BOX, T @ TRS((0, 0.25, 0.26), s=(0.6, 0.12, 0.04)), KREM)
        elif i == 1:
            S.add(CYL, T @ TRS((0, 0.12, 0), s=(0.36, 0.24, 0.36)), KOYU)
            UE._amp(S, T @ TRS((0, 0.48, 0), rx(PI), 1.9) @ TRS((0, 0.0, 0)), 1.0)
            S.light((x, 1.6, 0.9), 2.6, (1.0, 0.85, 0.6), 0.8)
        elif i == 2:
            for (dx, dz, n) in ((-0.34, 0.1, 9), (0.32, 0.2, 5), (0.05, -0.3, 13)):
                for j in range(n):
                    S.add(CYL, T @ TRS((dx + 0.015 * math.sin(j * 2.3), 0.045 + j * 0.085, dz), s=(0.27, 0.072, 0.27)), Mat(srgb((196, 150, 70)), 0.5, 0.5))
        else:
            S.add(CYL, T @ TRS((0, 0.62, 0), s=(0.45, 1.2, 0.45)), SARI)
            for y in (0.05, 0.42, 0.82, 1.2):
                S.add(("ue_vh", lambda: m_torus(0.45, 0.03, 48, 8)), T @ TRS((0, y, 0)), KOYU)
    _isik(S)


# ================================================================= KUCUK REAKTOR
def boylar(S, u, k):
    """buyuk ve kucuk kap; yanlarinda 4 ve 1 guc kupu."""
    zemin(S)
    _kaide(S, -2.9, r=1.5, h=0.3)
    yakit.vessel(S, TRS((-2.9, 0.62, 0), s=0.30), cut=1.0, nozul_kes=True)
    for a, b in ((-0.30, 0.0), (-0.10, 0.0), (0.10, 0.0), (0.30, 0.0), (-0.2, -0.2), (0.0, -0.2), (0.2, -0.2)):
        S.add(BOX, TRS((-2.9 + a, 1.45, b), s=(0.17, 1.25, 0.17)), UE.SICAK)
    _kaide(S, 2.2, r=0.95, h=0.3)
    TU.modul(S, TRS((2.2, 1.55, 0), ry(0.12 * u), 0.155), dik=True)
    for i in range(4):
        q = sm(clamp(k * 5 - i))
        if q > 0.02:
            S.add(BOX, TRS((-0.7, 0.36 + i * 0.74, 0.3), s=0.68 * q), TUR)
    q = sm(clamp(k * 5 - 4))
    if q > 0.02:
        S.add(BOX, TRS((3.85, 0.36, 0.3), s=0.68 * q), TUR)
    _isik(S)


def pano(S, u, k):
    """cizim panosu: 5 x 11 kagit, ucu yanar (temsili)."""
    zemin(S)
    S.add(BOX, TRS((0, 2.35, -0.2), s=(10.4, 4.5, 0.12)), AH)
    yan = (17, 30, 41)
    for n in range(55):
        i, j = n % 11, n // 11
        q = sm(clamp(k * 3 - yan.index(n) * 0.7)) if n in yan else 0.0
        x, y = -4.6 + i * 0.92, 4.05 - j * 0.86
        T = TRS((x, y, -0.12 + 0.28 * q), rz(0.03 * math.sin(n * 7.1)), 1 + 0.12 * q)
        S.add(BOX, T @ TRS((0, 0, 0), s=(0.74, 0.66, 0.02)), Mat(srgb((176, 172, 162)), 0.9) if q < 0.05 else Mat(srgb((226, 170, 92)), 0.8, emi=(0.36 * q, 0.22 * q, 0.06 * q)))
        S.add(BOX, T @ TRS((0, -0.03, 0.013), s=(0.17, 0.34, 0.012)), MAVI)
        for y0 in (0.14, -0.20):
            S.add(CYL, T @ TRS((0, y0, 0.013), rx(PI / 2), (0.085, 0.012, 0.085)), MAVI)
        S.add(BOX, T @ TRS((0, -0.12, 0.021), s=(0.10, 0.10, 0.006)), KIZIL)
        for d in range(4):
            S.add(BOX, T @ TRS((0.24, 0.12 - 0.10 * d, 0.013), s=(0.16, 0.022, 0.008)), GRI)
        S.add(SPH_LO, T @ TRS((0, 0.28, 0.02), s=0.025), KIZIL)
    _isik(S)


def _m_tencere():
    return m_lathe([(0.0, 0.0), (0.96, 0.0), (1.0, 0.05), (1.0, 0.95), (1.05, 0.98), (1.05, 1.02), (0.95, 1.02), (0.95, 0.08), (0.0, 0.08)], 48)


def _tencere(S, T, u, buh=1.0, seed=0):
    S.add(("ug_ten", _m_tencere), T, Mat(srgb((150, 156, 162)), 0.55, 0.5, pat="fircali", scale=1.0))
    S.add(CYL, T @ TRS((0, 0.80, 0), s=(0.94, 0.04, 0.94)), Mat(srgb((206, 132, 58)), 0.7))
    for s in (-1, 1):
        S.add(("ug_kul", lambda: m_torus(0.20, 0.045, 24, 8)), T @ TRS((s * 1.12, 0.82, 0), rx(PI / 2)), KOYU)
    rng = np.random.default_rng(seed)
    n = 10
    for i in range(n):
        f = (u * 0.22 + rng.uniform()) % 1
        p = (T @ np.array([rng.normal(0, 0.35), 1.0 + 1.6 * f, rng.normal(0, 0.3), 1]))[:3]
        s = np.linalg.norm(T[:3, 0])
        S.particle(tuple(p), s * (0.5 + 0.7 * f), (0.8, 0.82, 0.85, 0.09 * buh * math.sin(PI * f)), kind=1, seed=i * 0.7 + seed, rot=i)


def _alev(S, x, y, z, r, u):
    S.add(CYL, TRS((x, y - 0.03, z), s=(r, 0.06, r)), SIYAH)
    for i in range(14):
        a = i * 2 * PI / 14
        S.add(SPH_LO, TRS((x + math.cos(a) * r * 0.8, y + 0.04, z + math.sin(a) * r * 0.8), s=(0.025, 0.06 + 0.015 * math.sin(u * 11 + i), 0.025)), Mat((0.1, 0.2, 0.5), 0.6, emi=(0.10, 0.35, 0.95)))


def tencereler(S, u, k=1.0):
    """solda bir buyuk, sagda on kucuk tencere."""
    zemin(S)
    S.add(BOX, TRS((0, 0.45, 0), s=(11.6, 0.9, 4.2)), AH)
    S.add(BOX, TRS((0, 0.94, 0), s=(11.9, 0.09, 4.4)), Mat(srgb((92, 96, 100)), 0.8, pat="seramik"))
    _alev(S, -3.4, 1.05, 0, 1.0, u)
    _tencere(S, TRS((-3.4, 1.14, 0), s=(1.35, 1.45, 1.35)), u, 1.0, 1)
    for i in range(10):
        q = sm(clamp(k * 10 - i))
        x, z = 0.1 + (i % 5) * 1.22, -0.95 + 1.85 * (i // 5)
        _alev(S, x, 1.05, z, 0.33, u + i)
        if q > 0.02:
            _tencere(S, TRS((x, 1.14 + 0.5 * (1 - q), z), s=0.44 * q), u, 0.8, i + 3)
    _isik(S)


def maliyet(S, u, k):
    """ortadaki reaktor dortte bire iner; cevresindeki dort is ayni oranda kuculmez."""
    zemin(S)
    S.add(BOX, TRS((0, 0.15, 0), s=(9.6, 0.3, 3.2)), KIR)
    h = 2.6 * (1 - 0.75 * sm(k))
    S.add(BOX, TRS((0, 0.3 + h / 2, 0.1), s=(1.35, h, 1.35)), TUR)
    for i, x in enumerate((-3.9, -2.1, 2.1, 3.9)):
        q = 2.6 * (1 - (0.28, 0.36, 0.18, 0.22)[i] * sm(k))
        S.add(BOX, TRS((x, 0.3 + q / 2, 0), s=(1.2, q, 1.2)), MAVI)
        S.add(BOX, TRS((x, 0.3 + 1.3, -0.62), s=(1.24, 2.6, 0.03)), SONUK)
    _isik(S)


def birim(S, u, k, x=0.0):
    """birim maliyet: buyuk 100, kucuk 113-183 araligi (x 0..1)."""
    zemin(S)
    a = 0.022
    S.add(BOX, TRS((-1.8, 100 * a / 2 * 1 + 0.02, 0), s=(1.4, 100 * a, 1.4)), MAVI)
    v = 113 + 70 * x
    hk = v * a * sm(k)
    if k > 0.02:
        S.add(BOX, TRS((1.8, hk / 2 + 0.02, 0), s=(1.4, hk, 1.4)), TUR)
        for lim in (113, 183):
            S.add(BOX, TRS((1.8, lim * a + 0.02, 0.0), s=(2.3 * sm(k), 0.035, 1.75)), Mat(srgb((230, 226, 214)), 0.7, emi=(0.12, 0.12, 0.11)))
    S.add(BOX, TRS((0, 100 * a + 0.02, -0.8), s=(6.4, 0.03, 0.03)), KREM)
    _isik(S)


def tekrar(S, u, k):
    """sekiz unite banttan cikar; her birinin arkasindaki maliyet sutunu bir oncekinden kisa (yuzde 15 ogrenme, temsili)."""
    zemin(S)
    S.add(BOX, TRS((0, 0.42, 0.9), s=(11.6, 0.16, 1.3)), KOYU)
    for i in range(36):
        f = (i / 36 + u * 0.02) % 1
        S.add(BOX, TRS((-5.75 + 11.5 * f, 0.515, 0.9), s=(0.05, 0.03, 1.2)), GRI)
    for x in (-5, -2.5, 0, 2.5, 5):
        S.add(BOX, TRS((x, 0.18, 0.9), s=(0.16, 0.36, 1.1)), CELIK)
    for n in range(8):
        q = sm(clamp(k * 8 - n))
        x = -4.75 + n * 1.36
        if q > 0.02:
            TU.modul(S, TRS((x, 1.18 + 0.5 * (1 - q), 0.9), s=0.082 * q), dik=True)
            h = 3.1 * (n + 1) ** math.log2(0.85) * q
            S.add(BOX, TRS((x, h / 2, -0.75), s=(0.86, h, 0.6)), TUR if n < 7 else YESIL)
    S.add(BOX, TRS((0, 3.1 * 8 ** math.log2(0.85), -0.42), s=(11.4, 0.035, 0.03)), KREM)
    _isik(S)


def dugum(S, u):
    """solda bos fabrika, sagda bekleyen kasaba; aradaki kopru ortadan acik, siparis kagidi ve para kendi yakasinda bekler."""
    zemin(S)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 3.4, 0.35, 0), s=(3.6, 0.7, 3.0)), KIR)
        a = 0.62 + 0.05 * math.sin(u * 1.1 + s)
        T = TRS((s * 1.6, 0.68, 0), rz(-s * -a))
        S.add(BOX, T @ TRS((-s * 0.75, 0, 0), s=(1.5, 0.09, 0.9)), AH)
    S.add(BOX, TRS((-3.6, 1.35, -0.5), s=(2.6, 1.3, 1.5)), GRI)
    for i in range(3):
        S.add(BOX, TRS((-4.47 + i * 0.87, 2.12, -0.5), rz(0.32), (0.86, 0.1, 1.5)), KIZIL)
    S.add(CYL, TRS((-4.6, 2.4, -0.9), s=(0.16, 1.7, 0.16)), KOYU)
    S.add(BOX, TRS((-3.1, 1.1, 0.27), s=(0.8, 0.8, 0.04)), KOYU)
    for i, (x, z, r) in enumerate(((2.5, -0.6, 0.2), (3.6, -0.7, -0.1), (4.5, -0.3, 0.1))):
        UE.ev(S, TRS((x, 0.7, z), ry(r), 0.55), 0.15)
    for x, m in ((-2.15, SARI), (2.1, MAVI)):
        S.add(("ub_piyon", lambda: m_lathe([(0.0, 0.0), (0.17, 0.0), (0.15, 0.10), (0.10, 0.45), (0.12, 0.62), (0.05, 0.72), (0.0, 0.73)], 20)), TRS((x, 0.70, 1.1), s=1.25), m)
        S.add(SPH, TRS((x, 0.70 + 1.05, 1.1), s=0.15), m)
    y = 1.5 + 0.06 * math.sin(u * 2)
    S.add(BOX, TRS((1.55, y, 1.2), rz(0.1), (0.42, 0.55, 0.03)), KREM)
    S.add(CYL, TRS((-1.6, y, 1.2), rx(PI / 2), (0.24, 0.06, 0.24)), Mat(srgb((196, 150, 70)), 0.5, 0.5))
    _isik(S)


def dogal(S, u):
    """kucuk kap su dolu kuyuda: icerideki su pompasiz doner; isi kuyu suyuna gecer."""
    zemin(S)
    K = Mat(srgb((104, 110, 118)), 0.95, 0.0, pat="beton", scale=0.5)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 2.75, 2.2, -0.4), s=(0.5, 4.4, 3.2)), K)
    S.add(BOX, TRS((0, 0.15, -0.4), s=(6.0, 0.3, 3.2)), K)
    S.add(BOX, TRS((0, 2.2, -2.0), s=(6.0, 4.4, 0.3)), K)
    S.add(BOX, TRS((0, 2.15, -0.9), s=(4.98, 3.7, 2.0)), Mat(srgb((40, 112, 150)), 0.9, alpha=0.30))
    S.add(("ug_kap", lambda: TU.m_kabuk([(0.05, 0.0), (0.6, 0.08), (0.9, 0.35), (0.95, 0.7), (0.95, 2.9), (0.8, 3.25), (0.45, 3.5), (0.05, 3.55)], 0.10, PI, 2 * PI, 72)), TRS((0, 0.45, 0)), CELIK)
    for i in range(5):
        S.add(BOX, TRS((-0.36 + i * 0.18, 1.25, -0.05), s=(0.12, 0.85, 0.14)), Mat(srgb((214, 116, 50)), 0.6, emi=(0.55, 0.20, 0.04)))
    for s in (-1, 1):
        S.add(BOX, TRS((s * 0.55, 2.0, -0.05), s=(0.05, 1.9, 0.5)), KOYU)
    rng = np.random.default_rng(4)
    P = [(0.0, 0.9), (0.0, 3.45), (0.75, 3.2), (0.75, 1.0), (0.0, 0.85)]
    for i in range(110):
        f = (u * 0.10 + rng.uniform()) % 1
        q = UE._yol(P, f)
        s = 1 if i % 2 else -1
        x = q[0] * s + rng.uniform(-0.09, 0.09) + (rng.uniform(-0.3, 0.3) if abs(q[0]) < 0.05 else 0)
        sic = 1 - clamp((f - 0.36) * 3) if f > 0.36 else clamp(f * 4)
        c = np.array([1.0, 0.5, 0.2]) * sic + np.array([0.35, 0.7, 1.0]) * (1 - sic)
        S.particle((x, q[1], 0.25), 0.10, (*c, 0.75), add=True)
    _isik(S)


# ================================================================= FUZYON
def _cek(S, c, n, s, P):
    """p proton + n notron, kucuk kume. P: konumlar, n: proton maskesi"""
    for i, p in enumerate(P):
        S.add(SPH, TRS((c[0] + p[0] * s, c[1] + p[1] * s, c[2] + p[2] * s), s=s), PRO if i < n else NOT_)


D_ = [(-0.62, 0, 0), (0.62, 0, 0)]
T_ = [(0, 0.72, 0), (-0.66, -0.42, 0), (0.66, -0.42, 0)]
H_ = [(-0.62, 0.62, 0.4), (0.62, -0.62, 0.4), (0.62, 0.62, -0.4), (-0.62, -0.62, -0.4)]


def fuzyon(S, u, k, y=1.9):
    """doteryum ve trityum yaklasir (k<0.5), birlesir; helyum ve hizli notron cikar."""
    zemin(S)
    s = 0.40
    if k < 0.5:
        q = sm(k * 2)
        x = 3.6 * (1 - q) + 0.42 * q
        _cek(S, (-x, y + 0.05 * math.sin(u * 2), 0), 1, s, D_)
        _cek(S, (x, y - 0.05 * math.sin(u * 2.3), 0), 1, s, T_)
    else:
        q = (k - 0.5) * 2
        g = math.exp(-7 * q)
        w = 1 - (1 - q) ** 2
        _cek(S, (-1.7 * w, y, 0), 2, s, H_)
        nx = 0.4 + 4.6 * w
        S.add(SPH, TRS((nx, y + 0.5 * w, 0.3 * w), s=s), NOT_)
        for i in range(10):
            f = i / 10
            S.particle((nx - 1.8 * f * w, y + 0.5 * w * (1 - 0.35 * f), 0.3 * w), 0.32 * (1 - f), (0.45, 0.72, 1.0, 0.30 * (1 - f)), add=True)
        S.particle((0, y, 0.2), 1.2 + 3.0 * q, (1.0, 0.62, 0.30, 0.55 * g), add=True)
        S.light((0, y, 1.2), 6.0, (1.0, 0.65, 0.35), 2.2 * g)
    _isik(S)


def bol(S, u, k):
    """solda agir cekirdek ikiye ayrilir, sagda iki hafif cekirdek birlesir."""
    zemin(S)
    A = atom.get("U235")
    q = sm(k)
    P, I = A.P, A.isp
    s = 0.145
    for i in range(len(P)):
        d = (0.85 * q) * (1 if P[i][0] > 0 else -1)
        S.add(SPH_LO, TRS((-2.7 + P[i][0] * s + d, 1.9 + P[i][1] * s, P[i][2] * s), s=s), PRO if I[i] else NOT_)
    x = 1.35 * (1 - q) + 0.30 * q
    if q < 0.97:
        _cek(S, (2.7 - x, 1.9, 0), 1, 0.30, D_)
        _cek(S, (2.7 + x, 1.9, 0), 1, 0.30, T_)
    else:
        _cek(S, (2.7, 1.9, 0), 2, 0.30, H_)
    S.add(BOX, TRS((0, 1.7, -0.2), s=(0.04, 3.2, 0.04)), KREM)
    _isik(S)


def damla(S, u, k):
    """6.500 tane (100 x 65); biri mavi yanar ve yukselir."""
    zemin(S, (58, 66, 74))
    S.add(("ug_6500", lambda: TU.cok(m_sphere(8, 5), [TRS((-4.95 + (n % 100) * 0.1, 0.05, -3.2 + (n // 100) * 0.1), s=0.040) for n in range(6500) if n != 3862])), E, GRI)
    q = sm(k)
    n = 3862
    p = (-4.95 + (n % 100) * 0.1, 0.05 + 0.55 * q, -3.2 + (n // 100) * 0.1)
    S.add(SPH, TRS(p, s=0.040 + 0.10 * q), Mat(srgb((90, 170, 220)), 0.5, emi=(0.05 * q, 0.35 * q, 0.65 * q)))
    S.light((p[0], p[1] + 0.3, p[2] + 0.3), 1.6, (0.4, 0.75, 1.0), 1.3 * q)
    _isik(S)


def yari(S, u, k):
    """trityum: 16 taneden 12 yilda yarisi, sonra yarisinin yarisi soner."""
    zemin(S)
    S.add(BOX, TRS((0, 0.3, 0), s=(6.4, 0.6, 2.6)), KIR)
    for i in range(16):
        x, z = -2.6 + (i % 8) * 0.743, -0.55 + 1.1 * (i // 8)
        yan = i % 2 == 0
        q = 1 - sm(clamp(k * 1.6 - 0.08 * (i // 2))) if not yan else 1.0
        m = Mat(srgb((86, 176, 140)), 0.5, emi=(0.02 * q, 0.34 * q, 0.20 * q)) if q > 0.05 else SONUK
        S.add(SPH, TRS((x, 0.86, z), s=0.26), m)
    _isik(S)


def variller(S, u, k):
    """solda terazide bir tutam yakit, sagda 45 varil (45 x 200 = 9.000 litre)."""
    zemin(S)
    S.add(CYL, TRS((-4.2, 0.35, 0.4), s=(0.85, 0.7, 0.85)), KIR)
    S.add(("ug_kase", lambda: m_lathe([(0.0, 0.0), (0.25, 0.02), (0.42, 0.14), (0.45, 0.14), (0.27, -0.02), (0.0, -0.03)], 40)), TRS((-4.2, 0.80, 0.4)), CELIK)
    S.add(SPH, TRS((-4.2, 0.86, 0.4), s=(0.13, 0.07, 0.13)), Mat(srgb((120, 200, 230)), 0.5, emi=(0.05, 0.40, 0.55)))
    S.light((-4.2, 1.4, 1.0), 1.8, (0.5, 0.85, 1.0), 0.9)
    for n in range(45):
        q = sm(clamp(k * 45 - n))
        if q < 0.02:
            continue
        i, j, y = n % 5, (n // 5) % 3, n // 15
        T = TRS((-1.2 + i * 1.05, 0.55 + y * 1.12 + 0.6 * (1 - q), -1.5 + j * 1.05))
        S.add(CYL, T @ TRS(s=(0.47, 1.06, 0.47)), Mat(srgb((62, 70, 80)), 0.7, 0.2))
        for h in (-0.52, -0.18, 0.18, 0.52):
            S.add(("ug_vh", lambda: m_torus(0.47, 0.025, 32, 6)), T @ TRS((0, h, 0)), GRI)
    _isik(S)


def miknatis(S, u, k):
    """ayni uclari bakan iki miknatis: yaklastikca titrer, kacar."""
    zemin(S)
    S.add(BOX, TRS((0, 0.45, 0), s=(8.4, 0.9, 2.4)), AH)
    x = 0.72 + 1.3 * (1 - sm(k)) + (0.05 * math.sin(u * 23) * sm(k)) + 0.35 * max(0.0, math.sin(u * 1.7)) * sm(k)
    for s in (-1, 1):
        r = ry(0.12 * math.sin(u * 19 + s) * sm(k))
        T = TRS((s * (x + 1.0), 1.22, 0), r)
        S.add(BOX, T @ TRS((-s * 0.5, 0, 0), s=(1.0, 0.62, 0.62)), KIZIL)
        S.add(BOX, T @ TRS((s * 0.5, 0, 0), s=(1.0, 0.62, 0.62)), GRI)
        for z in (0.315,):
            S.add(BOX, T @ TRS((-s * 0.55, 0, z), s=(0.34, 0.08, 0.02)), KREM)
            S.add(BOX, T @ TRS((-s * 0.55, 0, z), s=(0.08, 0.34, 0.02)), KREM)
    for i in range(7):                                                  # iten alan yaylari
        h = (i - 3) * 0.16
        for s in (-1, 1):
            for j in range(9):
                f = j / 8
                S.particle((s * (0.06 + x * 0.8 * f * f), 1.22 + h * (1 + 1.6 * (1 - f)), 0.35), 0.045, (0.55, 0.8, 1.0, 0.5 * sm(k)), add=True)
    _isik(S)


def carpisma(S, u, k):
    """ust sirada yavas cift geri doner, alt sirada hizli cift birlesir."""
    zemin(S)
    for z, hiz in ((-1.5, 0), (1.0, 1)):
        S.add(BOX, TRS((0, 0.12, z), s=(9.6, 0.24, 1.3)), KIR)
        per = 4.2 if not hiz else 2.1
        f = (u / per) % 1
        y = 0.95
        if not hiz:
            x = 1.35 + 2.6 * abs(2 * f - 1) ** 1.4
            _cek(S, (-x, y, z), 1, 0.30, D_); _cek(S, (x, y, z), 1, 0.30, T_)
        elif f < 0.42:
            x = 0.3 + 4.2 * (1 - f / 0.42)
            _cek(S, (-x, y, z), 1, 0.30, D_); _cek(S, (x, y, z), 1, 0.30, T_)
            for i in range(8):
                for s in (-1, 1):
                    S.particle((s * (x + 0.5 + 0.13 * i), y, z), 0.26 * (1 - i / 8), (1.0, 0.55, 0.3, 0.22 * (1 - i / 8)), add=True)
        else:
            q = (f - 0.42) / 0.58
            _cek(S, (-0.9 * q, y, z), 2, 0.30, H_)
            S.add(SPH, TRS((0.3 + 6.0 * q, y + 0.8 * q, z), s=0.30), NOT_)
            S.particle((0, y, z + 0.2), 0.9 + 1.6 * q, (1.0, 0.65, 0.3, 0.45 * math.exp(-6 * q)), add=True)
    _isik(S)


def soner(S, u, k):
    """kap icinde sicak gaz: duvara degince soner (k)."""
    zemin(S)
    S.add(BOX, TRS((0, 0.25, 0), s=(5.0, 0.5, 3.0)), KIR)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 2.2, 1.9, 0), s=(0.16, 2.8, 2.4)), CELIK)
    S.add(BOX, TRS((0, 0.56, 0), s=(4.5, 0.12, 2.4)), CELIK)
    S.add(BOX, TRS((0, 1.9, -1.2), s=(4.5, 2.8, 0.1)), KOYU)
    q = sm(k)
    rng = np.random.default_rng(6)
    x0 = 1.25 * sm(clamp(k * 2))
    ku = 1 - 0.93 * sm(clamp(k * 2 - 0.8))
    for i in range(190):
        v = rng.normal(0, 1, 3)
        v /= max(1.0, np.linalg.norm(v) / 1.6)
        hz = 3.0 * ku + 0.4
        p = np.array([x0, 1.85, 0]) + v * 0.52 + 0.10 * np.sin(u * hz * np.array([2.1, 2.7, 1.9]) + i * np.array([1.3, 2.1, 0.7]))
        p[0] = min(p[0], 2.05)
        c = np.array(PLZ) * ku + np.array([0.35, 0.38, 0.45]) * (1 - ku)
        S.particle(tuple(p), 0.16, (*c, 0.16 + 0.34 * ku), add=True)
    if ku < 0.9 or k > 0.3:
        w = clamp(k * 2 - 0.6)
        S.add(BOX, TRS((2.11, 1.85, 0), s=(0.03, 1.4 * w + 0.01, 1.2 * w + 0.01)), Mat(srgb((190, 90, 50)), 0.7, emi=(0.75 * w * (0.3 + 0.7 * ku), 0.22 * w, 0.04 * w)))
    S.light((x0, 1.9, 1.2), 4.5, PLZ, 1.3 * ku)
    _isik(S)


# ================================================================= MIKNATIS VE LAZER
def raylar(S, u, guc=0.5, a=1.0):
    """tokamak: plazma icinde sarmal alan yollarini izleyen parcaciklar."""
    TOK.ortam(S)
    TOK.tokamak(S, u, kes=(0.0, 0.95), guc=guc)
    TOK.salon(S, kisi=True)
    for h in range(7):
        for j in range(15):
            f = (j / 15 + u * 0.05 + h * 0.013) % 1
            ph = f * 2 * PI
            th = ph / 1.0 * 1.4 + h * 2 * PI / 7
            r, y = TOK.dkesit(th, 0.92)
            S.particle(((TOK.R0 + r) * math.sin(ph), y, (TOK.R0 + r) * math.cos(ph)), 0.10, (0.55, 0.85, 1.0, 0.85 * a), add=True)


def lazer(S, u, k):
    """192 isin (ust ve alt konilerde 96'sar) kucuk hedefe gelir; k: isinlarin ilerleyisi, sonunda hedef parlar."""
    zemin(S, (44, 48, 56))
    c = np.array([0, 2.6, 0.0])
    S.add(("ug_kub", lambda: TU.m_kabuk([(2.5 * math.sin(a), -2.5 * math.cos(a)) for a in np.linspace(0.12, PI - 0.12, 48)], 0.10, PI, 2 * PI, 72)), TRS(tuple(c)), Mat(srgb((96, 104, 114)), 0.7, 0.4))
    S.add(CYL, TRS((0, 0.1, 0), s=(1.2, 0.2, 1.2)), KOYU)
    q = clamp(k * 1.25)
    for n in range(192):
        ust = 1 if n < 96 else -1
        m = n % 96
        hal = m // 24
        th = (0.41, 0.52, 0.78, 0.87)[hal]
        ph = 2 * PI * (m % 24 + 0.5 * (hal % 2)) / 24
        d = np.array([math.sin(th) * math.cos(ph), ust * math.cos(th), math.sin(th) * math.sin(ph)])
        a = c + d * 2.55
        b = c + d * (2.55 - 2.42 * q)
        if q > 0.02:
            S.add(CYL_LO, align(tuple(a), tuple(b), 0.0085), Mat(srgb((90, 120, 230)), 0.6, emi=(0.16, 0.32, 0.95), cast=False))
        S.add(CYL_LO, align(tuple(c + d * 2.62), tuple(c + d * 2.44), 0.05), GRI)
    S.add(CYL, TRS((0, 2.6, -1.25), rx(PI / 2), (0.02, 2.4, 0.02)), CELIK)
    g = clamp((k - 0.8) * 5)
    S.add(CYL, TRS(tuple(c), s=(0.075, 0.19, 0.075)), Mat(srgb((206, 160, 80)), 0.5, 0.3, emi=(0.8 * g, 0.5 * g, 0.2 * g)))
    S.particle(tuple(c + np.array([0, 0, 0.15])), 0.5 + 0.7 * g, (1.0, 0.72, 0.4, 0.5 * g), add=True)
    S.light(tuple(c + np.array([0, 0, 0.8])), 4.0, (1.0, 0.75, 0.5), 1.6 * g)
    _isik(S)


def enerji(S, u, a, b):
    """giren 2,05 ve cikan 3,15 megajul: ayni olcekte sutunlar."""
    zemin(S)
    for x, v, m, q in ((-1.6, 2.05, MAVI, sm(a)), (1.6, 3.15, TUR, sm(b))):
        S.add(BOX, TRS((x, 0.06, 0), s=(1.9, 0.12, 1.9)), KIR)
        if q > 0.01:
            S.add(BOX, TRS((x, 0.12 + v * q / 2, 0), s=(1.4, v * q, 1.4)), m)
    _isik(S)


def priz(S, u, k, c=1.0):
    """prizden 300 kup (20 x 15), fuzyondan 3 kup; 1 kup = 1 megajul."""
    zemin(S)
    a = 0.24
    for n in range(300):
        i, j = n % 20, n // 20
        q = clamp(k * 15 - j)
        if q > 0.02:
            S.add(BOX, TRS((-4.6 + i * a, 0.14 + j * a + 0.3 * (1 - q), 0), s=a * 0.88), MAVI)
    for j in range(3):
        q = sm(clamp(c * 3 - j))
        if q > 0.02:
            S.add(BOX, TRS((2.9, 0.14 + j * a, 0), s=a * 0.88 * q), Mat(srgb((236, 150, 60)), 0.6, emi=(0.30, 0.14, 0.02)))
    S.add(BOX, TRS((-2.3, 0.0, 0.0), s=(5.1, 0.04, 0.6)), KIR)
    S.add(BOX, TRS((2.9, 0.0, 0.0), s=(1.0, 0.04, 0.6)), KIR)
    _isik(S)


def odun(S, u, k):
    """islak odun ve cevresinde yanmis kibritler; k: alev."""
    zemin(S)
    S.add(BOX, TRS((0, 0.05, 0), s=(9.0, 0.1, 5.0)), Mat(srgb((86, 92, 96)), 0.95, 0.0, pat="beton", scale=0.6))
    for i, (x, z, r) in enumerate(((-0.5, 0.0, 0.10), (0.5, -0.35, -0.28), (0.1, 0.45, 0.35))):
        y = 0.42 if i < 2 else 0.86
        T = TRS((x, y, z * 0.7), ry(r) @ rz(PI / 2), (0.33, 3.0, 0.33))
        S.add(CYL, T, Mat(srgb((74, 56, 44)), 0.75, 0.0, pat="ahsap", scale=1.6))
        for s in (-1, 1):
            c = (T @ np.array([0, s * 0.501, 0, 1]))[:3]
            S.add(CYL, TRS(tuple(c), ry(r) @ rz(PI / 2), (0.30, 0.012, 0.30)), Mat(srgb((156, 122, 84)), 0.9))
    rng = np.random.default_rng(8)
    for i in range(120):
        a, d = rng.uniform(0, 2 * PI), rng.uniform(2.1, 3.7)
        x, z = d * math.cos(a) * 1.15, d * math.sin(a) * 0.62 + 0.3
        t = rng.uniform(0, PI)
        p = np.array([x, 0.13 + 0.03 * rng.uniform(0, 2), z]); v = np.array([math.cos(t), 0, math.sin(t)]) * 0.27
        S.add(CYL_LO, align(tuple(p - v), tuple(p + v * 0.2), 0.022), AH)
        S.add(CYL_LO, align(tuple(p + v * 0.2), tuple(p + v), 0.018), SIYAH)
        S.add(SPH_LO, TRS(tuple(p + v), s=0.034), SIYAH)
    for i in range(int(46 * k)):
        f = (u * rng.uniform(0.7, 1.1) + rng.uniform()) % 1
        S.particle((0.1 + rng.normal(0, 0.16) * (1 - 0.5 * f), 1.05 + 0.85 * f, 0.3 + rng.normal(0, 0.10)), 0.34 * (1 - 0.6 * f), (1.0, 0.62 - 0.32 * f, 0.16, 0.30 * k * (1 - f)), add=True)
    S.light((0.1, 1.5, 0.9), 4.0, (1.0, 0.6, 0.28), 1.5 * k * (1 + 0.1 * math.sin(u * 13)))
    _isik(S)


def esikler(S, u, k):
    """top birinci esigi asar (k 0..1), ikinci esik cok daha yuksek ve onde durur."""
    zemin(S)
    S.add(BOX, TRS((0, 0.1, 0), s=(11.0, 0.2, 2.6)), KIR)
    S.add(BOX, TRS((-1.8, 0.55, 0), s=(0.35, 0.7, 2.2)), YESIL)
    S.add(BOX, TRS((3.4, 1.95, 0), s=(0.45, 3.5, 2.2)), KIZIL)
    q = clamp(k)
    x = -4.6 + 5.2 * q
    y = 0.56 + 1.35 * math.exp(-((x + 1.8) / 0.95) ** 2)
    S.add(SPH, TRS((x, y, 0), rz(-x * 2.6), 0.36), Mat(srgb((230, 150, 80)), 0.5, emi=(0.35, 0.16, 0.03)))
    _isik(S)


# ================================================================= TAKVIM VE ENGELLER
def dokuz(S, u, n=6.0, y9=0.0):
    """dokuz dilimli halka: n dilim yerine iner; bos yerler cizgiyle isaretli."""
    TOK.ortam(S)
    ZEM = Mat(srgb((66, 70, 74)), 0.98, 0.0, pat="beton", scale=0.3)
    S.add(BOX, TRS((0, -3.2, 0), s=(60, 0.3, 60)), ZEM)
    S.add(("ug_cukur", lambda: TU.m_kabuk([(7.6, -3.0), (7.6, 1.6)], 0.5, PI, 2 * PI, 96)), E, Mat(srgb((112, 112, 108)), 0.95, 0.0, pat="beton", scale=0.35))
    dl = 2 * PI / 9
    for i in range(9):
        ph = i * dl
        S.add(BOX, TRS((math.sin(ph) * 4.0, -2.6, math.cos(ph) * 4.0), ry(ph), (0.7, 0.9, 1.0)), TOK.CELIK)
        sira = (3, 4, 5, 6, 2, 7, 1, 8, 0).index(i)
        q = sm(clamp(n - sira))
        if q > 0.01:
            T = TRS((0, 7.0 * (1 - q), 0), ry(ph))
            a0, a1 = -dl / 2 + 0.012, dl / 2 - 0.012
            S.add(("ug_d9", lambda: TOK.m_dsimit(1.22, a0, a1, nph=20)), T, TOK.KAB)
            S.add(("ug_d9i", lambda: TOK.m_dsimit(1.10, a0, a1, ic=True, nph=20)), T, TOK.KAB_IC)
            for g, a, y in (("a", a0, -1), ("b", a1, 1)):
                S.add(("ug_d9" + g, lambda a=a, y=y: TOK.m_kesit_yuz(1.10, 1.22, a, y)), T, TOK.CELIK)
            S.add(("ug_d9bobin", TOK.m_dbobin), T @ TRS((0, 0, 0), ry(-PI / 2)), TOK.BOBIN)
        else:
            S.add(BOX, TRS((math.sin(ph) * 3.0, -2.1, math.cos(ph) * 3.0), ry(ph), (1.5, 0.05, 2.0)), Mat(srgb((214, 150, 40)), 0.6, emi=(0.16, 0.10, 0.02)))
    for k in range(6):
        S.add(CYL, TRS((0, -2.05 + k * 0.82, 0), s=(0.78, 0.74, 0.78)), TOK.SOLENOID)
    for i in range(4):
        a = 0.9 + i * 0.35
        import doz
        doz.insan(S, TRS((math.sin(a) * 6.3, -3.05, math.cos(a) * 6.3), ry(a + PI)), onluk=i % 2 == 0)


def on_kat(S, u, k):
    """1 birim isitma, 10 birim fuzyon gucu."""
    zemin(S)
    S.add(BOX, TRS((-3.0, 0.45, 0), s=0.8), MAVI)
    for n in range(10):
        q = sm(clamp(k * 10 - n))
        if q > 0.02:
            S.add(BOX, TRS((0.3 + (n % 5) * 0.92, 0.45 + (n // 5) * 0.92, 0), s=0.8 * q), TUR)
    S.add(BOX, TRS((-1.35, 0.5, 0), s=(1.2, 0.12, 0.12)), KREM)
    for s in (-1, 1):
        S.add(BOX, TRS((-0.88, 0.5 + s * 0.14, 0), rz(-s * PI / 4), (0.45, 0.12, 0.12)), KREM)
    _isik(S)


YER = {2026: -4.2, 2034: 0.92, 2039: 4.12}


def ray(S, u, y):
    """yil rayi 2026-2039 (olcekli); isaretci y yilinda."""
    zemin(S)
    S.add(BOX, TRS((0, 0.62, 0), s=(9.8, 0.10, 0.34)), CELIK)
    for i in range(14):
        x = -4.2 + i * 0.64
        S.add(BOX, TRS((x, 0.72, 0), s=(0.05, 0.12, 0.34)), KREM)
    for yil, x in YER.items():
        S.add(BOX, TRS((x, 0.29, 0), s=(1.0, 0.58, 1.1)), TUR if y >= yil - 0.05 else KIR)
    X = -4.2 + (y - 2026) * 0.64
    b = (y - 2026) / 13
    T = TRS((X, 0.78, 0), s=1.15 + 0.85 * b)
    S.add(("ub_piyon", lambda: m_lathe([(0.0, 0.0), (0.17, 0.0), (0.15, 0.10), (0.10, 0.45), (0.12, 0.62), (0.05, 0.72), (0.0, 0.73)], 20)), T, MAVI)
    S.add(SPH, T @ TRS((0, 0.84, 0), s=0.125), MAVI)
    if b < 0.5:
        S.add(BOX, T @ TRS((0, 0.45, -0.17), s=(0.24, 0.30, 0.12)), KIZIL)
    _isik(S)


def yirmi_alti(S, u, k):
    """26 kucuk maket; her biri kendi hedef bayragi."""
    zemin(S)
    S.add(BOX, TRS((0, 0.35, 0), s=(11.0, 0.7, 4.6)), AH)
    for n in range(26):
        q = sm(clamp(k * 26 - n))
        x, z = -4.8 + (n % 9) * 1.2 + (0.0 if n < 18 else 0.6), -1.45 + 1.45 * (n // 9)
        S.add(CYL, TRS((x, 0.74, z), s=(0.46, 0.08, 0.46)), KOYU)
        if q > 0.02:
            S.add(("ug_mk", lambda: m_torus(1.0, 0.34, 40, 14)), TRS((x, 0.95, z), s=0.27 * q), Mat(srgb((206, 112, 150)), 0.6, emi=(0.18, 0.05, 0.10)))
            S.add(CYL, TRS((x, 0.95, z), s=(0.10 * q, 0.42 * q, 0.10 * q)), TOK.SOLENOID)
    _isik(S)


LI = [(-0.7, 0.5, 0.2), (0.6, 0.7, 0.1), (0.0, -0.1, 0.8), (-0.9, -0.6, -0.1), (0.9, -0.5, 0.0), (0.1, 0.1, -0.8)]


def lityum(S, u, k):
    """notron lityum cekirdegine carpar; trityum ve helyum cikar."""
    zemin(S)
    s, y = 0.36, 1.8
    if k < 0.45:
        q = k / 0.45
        S.add(SPH, TRS((-5.0 + 4.2 * q, y, 0), s=s), NOT_)
        for i in range(8):
            S.particle((-5.0 + 4.2 * q - 0.18 * i, y, 0), 0.30 * (1 - i / 8), (0.45, 0.72, 1.0, 0.28 * (1 - i / 8)), add=True)
        _cek(S, (0.2, y, 0), 3, s, LI)
    else:
        w = 1 - (1 - (k - 0.45) / 0.55) ** 2
        _cek(S, (0.2 + 2.3 * w, y + 0.55 * w, 0), 1, s, T_)
        _cek(S, (0.2 - 2.0 * w, y - 0.55 * w, 0.4 * w), 2, s, H_)
    _isik(S)


def yagmur(S, u, k):
    """notron yagmuru altindaki duvar karolari zamanla kararir ve catlar."""
    zemin(S)
    T = TRS((2.0, 1.95, 0), ry(0.75))
    S.add(BOX, T @ TRS((0.35, 0, 0), s=(0.5, 3.5, 3.9)), KOYU)
    rng = np.random.default_rng(5)
    for i in range(4):
        for j in range(4):
            y = sm(clamp(k * 1.5 - rng.uniform(0, 0.6)))
            c = np.array((170, 172, 172)) * (1 - y) + np.array((112, 74, 58)) * y
            S.add(BOX, T @ TRS((0.05, -1.3 + 0.87 * i, -1.38 + 0.92 * j), s=(0.16, 0.80, 0.85)), Mat(srgb(tuple(c)), 0.75, 0.2))
            if y > 0.55:
                for q in range(3):
                    S.add(BOX, T @ TRS((-0.035, -1.3 + 0.87 * i + 0.18 * (q - 1), -1.38 + 0.92 * j + 0.12 * (q - 1)), rx(0.6 + 0.8 * q), (0.012, 0.42 * y, 0.025)), SIYAH)
    for i in range(80):
        f = (u * rng.uniform(0.45, 0.7) + rng.uniform()) % 1
        y0, z0 = rng.uniform(0.5, 3.4), rng.uniform(-1.5, 1.5)
        S.particle((-4.8 + 6.6 * f, y0, z0), 0.13, (0.45, 0.75, 1.0, 0.8 * math.sin(PI * min(1, f * 1.02)) ** 0.5), add=True)
        S.particle((-4.95 + 6.6 * f, y0, z0), 0.09, (0.45, 0.75, 1.0, 0.35), add=True)
    _isik(S)


def parca(S, u, k):
    """sokulen duvar karosu vincle kalin kaba iner."""
    zemin(S)
    S.add(("ug_kapk", lambda: TU.m_kabuk([(1.35, 0.0), (1.35, 1.9)], 0.30, 0, 2 * PI, 64)), TRS((0, 0.1, 0)), CELIK)
    S.add(CYL, TRS((0, 0.12, 0), s=(1.35, 0.2, 1.35)), CELIK)
    y = 3.3 - 2.35 * sm(k)
    S.add(BOX, TRS((0, y, 0), ry(0.35 + 0.25 * math.sin(0.6 * u)), (1.5, 1.2, 0.26)), Mat(srgb((130, 84, 62)), 0.75, 0.2))
    for s in (-1, 1):
        S.add(CYL_LO, align((0.4 * s, y + 0.58, 0), (0, y + 1.1, 0), 0.02), SIYAH)
    S.add(CYL_LO, align((0, y + 1.1, 0), (0, 8, 0), 0.03), SIYAH)
    S.add(SPH, TRS((0, y + 1.1, 0), s=0.12), SARI)
    S.add(CYL, TRS((3.0, 0.3, 0), s=(1.4, 0.4, 1.4)), CELIK)
    S.add(CYL, TRS((3.0, 0.62, 0), s=(0.35, 0.25, 0.35)), KOYU)
    _isik(S)


# ================================================================= TABLO, ISIKLAR
SON = [("y", "y", "s", "t"), ("t", "n", "s", "t")]


def tablo(S, u, k):
    """2 sutun x 4 satir isikli tablo: yesil = evet, sari = henuz belli degil/deney, gri = hayir, turuncu = var (atik)."""
    zemin(S)
    S.add(BOX, TRS((0, 2.3, -0.15), s=(10.8, 4.3, 0.12)), KOYU)
    R = {"y": ((92, 180, 96), (0.05, 0.34, 0.08)), "s": ((226, 176, 70), (0.34, 0.22, 0.03)), "n": ((112, 116, 122), (0, 0, 0)), "t": ((222, 128, 60), (0.32, 0.13, 0.02))}
    for j in range(4):
        q = sm(clamp(k - j))
        S.add(BOX, TRS((0, 3.82 - j * 1.0, -0.07), s=(10.4, 0.86, 0.05)), SONUK)
        for i in range(2):
            c, e = R[SON[i][j]]
            m = Mat(srgb(c), 0.5, emi=tuple(v * q for v in e)) if q > 0.05 else KOYU
            S.add(CYL, TRS((-0.75 + i * 2.95, 3.82 - j * 1.0, 0.02), rx(PI / 2), (0.25, 0.14, 0.25)), m)
    _isik(S)


def isiklar(S, u, k=1.0):
    """yukaridan gece sehri: sokak izgarasi ve pencereler; k ile yanar."""
    rng = np.random.default_rng(11)
    S.add(BOX, TRS((0, -0.5, 0), s=(4000, 1.0, 4000)), Mat(srgb((26, 32, 38)), 0.98))
    def bin_():
        r = np.random.default_rng(3); L = []
        for a in range(-14, 15):
            for b in range(-14, 15):
                if a % 4 == 0 or b % 5 == 0:
                    continue
                h = 6 + 26 * r.uniform() ** 2 * math.exp(-(a * a + b * b) / 90)
                L.append(TRS((a * 11 + r.uniform(-1, 1), h / 2, b * 11 + r.uniform(-1, 1)), s=(8 * r.uniform(0.7, 1), h, 8 * r.uniform(0.7, 1))))
        return TU.cok(m_box(), L)
    S.add(("ug_sehir", bin_), E, Mat(srgb((62, 68, 78)), 0.9))
    def pen():
        r = np.random.default_rng(3); q = np.random.default_rng(9); L = []
        for a in range(-14, 15):
            for b in range(-14, 15):
                if a % 4 == 0 or b % 5 == 0:
                    continue
                h = 6 + 26 * r.uniform() ** 2 * math.exp(-(a * a + b * b) / 90)
                x, z, w, d = a * 11 + r.uniform(-1, 1), b * 11 + r.uniform(-1, 1), 8 * r.uniform(0.7, 1), 8 * r.uniform(0.7, 1)
                for y in np.arange(2.0, h - 1, 3.0):
                    for t in (-0.3, 0.0, 0.3):
                        if q.uniform() < 0.55:
                            L.append(TRS((x + t * w, y, z + d / 2 + 0.03), s=(1.1, 1.3, 0.05)))
                        if q.uniform() < 0.4:
                            L.append(TRS((x + w / 2 + 0.03, y, z + t * d), s=(0.05, 1.3, 1.1)))
        return TU.cok(m_box(), L)
    S.add(("ug_pencere", pen), E, Mat(srgb((226, 176, 96)), 0.6, emi=(0.95 * k, 0.62 * k, 0.26 * k), cast=False))
    for a in range(-12, 13, 4):
        for b in range(-15, 16):
            S.particle((a * 11, 3.0, b * 11), 1.6, (1.0, 0.72, 0.38, 0.5 * k), add=True)


def cekirdek(S, u):
    """tek agir cekirdek (temsili), koyu fonda."""
    zemin(S)
    A = atom.get("U235")
    R = ry(0.25 * u)
    Q = A.P @ R.T * 0.20
    for i in range(len(Q)):
        S.add(SPH_LO, TRS((Q[i][0], 1.95 + Q[i][1], Q[i][2]), s=0.20), PRO if A.isp[i] else NOT_)
    _isik(S)
