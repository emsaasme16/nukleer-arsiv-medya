"""Bolum 17 modelleri (santralin yaninda yasamak): kule kesiti, damla damla dolan bardak, yil cizelgesi ve saat, atmosfer battaniyesi,
bilet ve 400 takvim, komur santrali, sizan boru ve kuyu, cevre ornekleri, 62 tesis, once/sonra sutunlari, bes km halkasi ve iz,
kum yigini, iyot cekmecesi, otopark, kapanan pencere, deprem cantasi. Hepsi sade ve logosuz (2026-12-25)."""
import math
import numpy as np
from gercekci import *
import santral, uc_cer as UC, uc_fuk as FK, uc_ders as UD, uc_olc as UO, uc_bom as UB, uc_mil as UM

E = np.eye(4)
PI = math.pi
clamp, sm = UC.clamp, UC.sm
AH, CELIK, KOYU, SIYAH = UC.AHSAP, UC.CELIK, UC.KOYU, UC.SIYAH
KIR, KREM, KAGIT, MURE = FK.KIR, UO.KREM, UD.KAGIT, UD.MURE
TUR, GRI, CAM = UB.TUR, UB.GRI, UB.CAM
MAVI = Mat(srgb((60, 128, 168)), 0.35)
zemin, _isik = UB.zemin, UB._isik


def cayir_(S, c=(96, 128, 66)):
    S.add(BOX, TRS((0, -0.5, -300), s=(3000, 1.0, 1400)), Mat(srgb(c), 0.98, 0.0, pat="cim", scale=0.25))


# ================================================================= KOMSU EV
def komsu(S, u, buhar=0.05, inek=True):
    """uc ev, dere, otlayan inekler; uzakta sogutma kulesi ve koruma binasi."""
    cayir_(S)
    for i, (x, z, a) in enumerate(((-9, -4, 0.25), (3, -9, -0.15), (15, -3, -0.4))):
        FK.ev_(S, TRS((x, 0, z), ry(a)), i, 0.0)
    S.add(BOX, TRS((0, 0.012, 9), ry(0.05), (300, 0.02, 3.2)), Mat(srgb((74, 76, 78)), 0.95, 0.0, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 0.015, -46), ry(-0.06), (500, 0.02, 7)), Mat(srgb((52, 104, 128)), 0.2))
    rng = np.random.default_rng(8)
    for i in range(46):
        x, z = rng.uniform(-90, 90), -22 - 110 * rng.uniform()
        if abs(z + 46) < 8:
            continue
        UC.agac2(S, x, 0, z, rng.uniform(4, 8), i % 3, 1)
    if inek:
        for i, (x, z, a) in enumerate(((-16, -16, 0.4), (-11, -19, 2.2), (9, -20, 1.2))):
            UC.inek(S, TRS((x, 0, z), ry(a)), u + i * 1.7)
    santral.cooling_tower(S, TRS((95, 0, -560)), h=150, steam=buhar if buhar else None, t=u)
    santral.containment_pwr(S, TRS((-10, 0, -540)))
    santral.building(S, TRS((-62, 0, -545)), 60, 26, 34)


# ================================================================= KULE KESITI
def _m_kule_yarim(d=0.0, n=60, ny=34):
    H, o = 9.0, []
    R = lambda y: 3.6 - 1.75 * sm(y / 7.0) + 0.35 * clamp((y - 7) / 2) - d
    for i in range(n):
        a, b = PI + PI * i / n, PI + PI * (i + 1) / n
        for j in range(ny):
            y0, y1 = 0.7 + (H - 0.7) * j / ny, 0.7 + (H - 0.7) * (j + 1) / ny
            q = [(R(y) * math.cos(t), y, R(y) * math.sin(t)) for t, y in ((a, y0), (b, y0), (b, y1), (a, y1))]
            s = 1 if d == 0 else -1
            nr = np.array((math.cos((a + b) / 2), 0.15, math.sin((a + b) / 2))) * s
            nr /= np.linalg.norm(nr)
            for k in (0, 1, 2, 0, 2, 3):
                o.append((*q[k], *nr))
    for s in (-1, 1):                                                         # kesit kenari
        for j in range(ny):
            y0, y1 = 0.7 + (H - 0.7) * j / ny, 0.7 + (H - 0.7) * (j + 1) / ny
            r = lambda y: 3.6 - 1.75 * sm(y / 7.0) + 0.35 * clamp((y - 7) / 2)
            q = [(s * (r(y0) - 0.16), y0, 0), (s * r(y0), y0, 0), (s * r(y1), y1, 0), (s * (r(y1) - 0.16), y1, 0)]
            for k in (0, 1, 2, 0, 2, 3):
                o.append((*q[k], 0, 0, 1))
    return np.array(o, np.float32)


def kule_kesit(S, u):
    """yarim kule: ilik su borudan puskurur, damlalar iner, hava alttan girip buharla yukselir."""
    zemin(S, (92, 100, 104))
    B = Mat(srgb((156, 156, 150)), 0.92, 0.0, pat="beton", scale=0.6)
    S.add(("uk_kd", lambda: _m_kule_yarim(0.0)), E, B)
    S.add(("uk_ki", lambda: _m_kule_yarim(0.16)), E, B.but(col=srgb((120, 122, 120))) if False else Mat(srgb((116, 120, 120)), 0.95))
    for i in range(13):
        a = PI + PI * i / 12
        S.add(CYL, align((3.75 * math.cos(a), 0, 3.75 * math.sin(a)), (3.45 * math.cos(a), 0.75, 3.45 * math.sin(a)), 0.07), B)
    S.add(("uk_hv", lambda: UO._m_yarim_dolu(1.0)), TRS((0, 0.02, 0), s=(3.4, 0.16, 3.4)), Mat(srgb((52, 110, 140)), 0.15))
    for i in range(7):
        x = -2.4 + i * 0.8
        L = math.sqrt(max(0.1, 3.0 ** 2 - x * x))
        S.add(CYL, align((x, 2.55, 0), (x, 2.55, -L * 0.9), 0.05), Mat(srgb((170, 96, 58)), 0.5, 0.4))
    S.add(CYL, TRS((0, 2.55, 0.06), rz(PI / 2), (0.09, 5.6, 0.09)), Mat(srgb((170, 96, 58)), 0.5, 0.4))
    S.add(CYL, TRS((3.9, 1.3, 0.06), s=(0.09, 2.6, 0.09)), Mat(srgb((170, 96, 58)), 0.5, 0.4))
    S.add(CYL, TRS((3.35, 2.55, 0.06), rz(PI / 2), (0.09, 1.1, 0.09)), Mat(srgb((170, 96, 58)), 0.5, 0.4))
    D = Mat(srgb((110, 176, 204)), 0.3)
    rng = np.random.default_rng(4)
    for i in range(420):
        f = (u * rng.uniform(0.55, 0.8) + rng.uniform()) % 1
        x, z = rng.uniform(-2.8, 2.8), -rng.uniform(0.05, 2.2)
        if x * x + z * z > 8.2:
            continue
        S.add(SPH_LO, TRS((x, 2.45 - 2.3 * f, z), s=(0.022, 0.05, 0.022)), D)
    for i in range(150):                                                       # yukselen nemli hava: ince seritler
        f = (u * 0.16 + rng.uniform()) % 1
        y = 2.8 + 8.4 * f
        a = PI + PI * rng.uniform()
        r = (1.6 if y > 5 else 2.4) * rng.uniform(0, 0.9)
        g = 0.80 + 0.08 * rng.uniform()
        S.particle((r * math.cos(a) + 0.8 * f * f, y, r * math.sin(a)), 0.8 + 0.8 * f, (g, g, g * 1.02, 0.11 * math.sin(PI * min(1, f * 1.05))), kind=1, seed=i * 0.7, rot=i + u * 0.1)
    _isik(S)


# ================================================================= BARDAK
KAY = ((-1.5, (128, 92, 58)), (-0.5, (92, 104, 190)), (0.5, (96, 148, 72)), (1.5, (150, 156, 164)))


def bardak(S, u, k, fazla=0.0, kay=(1, 1, 1, 1), tane=0.0):
    """dort kaynaktan (toprak, uzay, yemek, hava) damlayan mavi damlalarla dolan bardak; fazla: tek kucuk turuncu damla (0..1 dusus)."""
    zemin(S, (74, 82, 92))
    for y in (0.06, 2.6):
        S.add(("uk_b%d" % int(y * 10), lambda: m_torus(0.95, 0.03, 64, 10)), TRS((0, y, 0)), Mat(srgb((170, 188, 196)), 0.2, alpha=0.6))
    h = 0.06 + 2.2 * clamp(k)
    S.add(CYL, TRS((0, 0.06 + h / 2, 0), s=(0.90, h, 0.90)), Mat(srgb((58, 124, 162)), 0.25, alpha=0.85))
    S.add(CYL, TRS((0, 1.33, 0), s=(0.95, 2.6, 0.95)), Mat(srgb((160, 180, 190)), 0.08, 0.0, alpha=0.14))
    for i, (x, c) in enumerate(KAY):
        a = sm(kay[i])
        if a < 0.02:
            continue
        p = (x * 1.55, 4.15, -0.2)
        m = Mat(srgb(c), 0.8)
        if i == 0:
            S.add(("uk_tas", lambda: UB._tas(1)), TRS(p, ry(0.4), (0.42 * a, 0.30 * a, 0.40 * a)), m)
        elif i == 1:
            S.add(SPH, TRS(p, s=0.30 * a), Mat(srgb((236, 200, 110)), 0.6, emi=(0.45, 0.32, 0.10)))
            for q in range(8):
                b = q * PI / 4 + u * 0.3
                S.add(CYL_LO, align((p[0] + 0.38 * math.cos(b), p[1] + 0.38 * math.sin(b), p[2]), (p[0] + 0.55 * math.cos(b), p[1] + 0.55 * math.sin(b), p[2]), 0.025 * a), Mat(srgb((236, 200, 110)), 0.6, emi=(0.45, 0.32, 0.10)))
        elif i == 2:
            S.add(SPH, TRS(p, s=(0.32 * a, 0.30 * a, 0.32 * a)), Mat(srgb((176, 58, 44)), 0.5))
            S.add(CYL_LO, TRS((p[0], p[1] + 0.33, p[2]), rz(0.2), (0.02, 0.18, 0.02)), AH)
        else:
            for q in range(5):
                S.add(BOX, TRS((p[0] + 0.05 * math.sin(u * 2 + q), p[1] - 0.24 + q * 0.12, p[2]), rz(0.10 * math.sin(u * 1.6 + q)), (0.62 * a, 0.035, 0.05)), m)
        for q in range(4 if i < 3 else 6):                                    # hava (radon) en cok
            f = (u * 0.55 + q / (4 if i < 3 else 6) + i * 0.13) % 1
            y = 3.75 - (3.75 - h) * f * f
            S.add(SPH_LO, TRS((p[0] * (1 - f) ** 1.2 + 0.10 * (i - 1.5) * f, y, -0.2 * (1 - f)), s=(0.07, 0.09, 0.07)), Mat(srgb((70, 150, 190)), 0.3, emi=(0.03, 0.10, 0.14)))
    if tane > 0.02:                                                            # suya karismis trityum: birkac kucuk turuncu tane
        for i in range(9):
            a, q = i * 2.4 + u * 0.12, 0.35 + 0.5 * ((i * 0.37) % 1)
            S.add(SPH_LO, TRS((q * math.cos(a), 0.12 + (h - 0.12) * ((i * 0.618) % 1), 0.92 * math.sqrt(max(0, 1 - (q * math.cos(a) / 0.92) ** 2))), s=0.042 * sm(tane * 2 - i * 0.1)), Mat(srgb((230, 130, 40)), 0.4, emi=(0.9, 0.38, 0.06)))
    if fazla > 0:
        f = clamp(fazla)
        S.add(SPH, TRS((0, 3.9 - (3.84 - h) * f * f, 0.35), s=0.055), Mat(srgb((230, 130, 40)), 0.4, emi=(0.9, 0.38, 0.06)))
        S.light((0, 3.9 - (3.84 - h) * f * f, 0.9), 1.6, (1.0, 0.55, 0.2), 0.8)
    _isik(S)


# ================================================================= YIL VE SAAT
def yil(S, u, k, dk=0.0):
    """arkada 365 gunluk duvar cizelgesi (k ile dolar), onde saat; dk: turuncu dilim (dakika)."""
    zemin(S, (74, 82, 92))
    S.add(BOX, TRS((-1.9, 2.0, -1.0), s=(5.3, 3.5, 0.10)), AH)
    for n in range(365):
        i, j = n % 27, n // 27
        on = n < 365 * k
        S.add(BOX, TRS((-1.9 - 2.42 + i * 0.186, 3.50 - j * 0.232, -0.93), s=(0.150, 0.190, 0.03)), MAVI if on else KREM)
    T = TRS((2.55, 1.75, -0.4), ry(-0.25))
    S.add(CYL, T @ TRS((0, 0, 0), rx(PI / 2), (1.35, 0.16, 1.35)), KOYU)
    S.add(CYL, T @ TRS((0, 0, 0.07), rx(PI / 2), (1.24, 0.06, 1.24)), KREM)
    for q in range(12):
        a = q * PI / 6
        S.add(BOX, T @ TRS((1.05 * math.sin(a), 1.05 * math.cos(a), 0.11), rz(-a), (0.05, 0.20 if q % 3 == 0 else 0.11, 0.02)), MURE)
    n = int(round(dk * 4))
    for q in range(n):                                                         # 1 dakika = 6 derece
        a = (q + 0.5) / 4 * PI / 30
        S.add(BOX, T @ TRS((0.47 * math.sin(a), 0.47 * math.cos(a), 0.112), rz(-a), (0.028, 0.92, 0.015)), TUR)
    a = dk * PI / 30
    S.add(BOX, T @ TRS((0.46 * math.sin(a), 0.46 * math.cos(a), 0.14), rz(-a), (0.05, 1.0, 0.02)), MURE)
    b = PI / 3 + a / 12
    S.add(BOX, T @ TRS((0.28 * math.sin(b), 0.28 * math.cos(b), 0.16), rz(-b), (0.075, 0.62, 0.02)), MURE)
    S.add(CYL, T @ TRS((0, 0, 0.16), rx(PI / 2), (0.07, 0.06, 0.07)), CELIK)
    _isik(S)


# ================================================================= UCUS
def battaniye(S, u, k):
    """yer dilimi ustunde yukari dogru incelen hava katmanlari; ucak yukselir; isinlar katmanlarda azalir."""
    zemin(S, (52, 60, 74))
    S.add(BOX, TRS((0, 0.10, 0), s=(8.4, 0.2, 3.0)), Mat(srgb((92, 122, 66)), 0.98, 0.0, pat="cim", scale=1.0))
    rng = np.random.default_rng(2)
    for i in range(16):
        x = -3.8 + i * 0.5
        S.add(BOX, TRS((x, 0.27, rng.uniform(-1.1, 1.1)), s=(0.16, 0.14 + 0.16 * rng.uniform(), 0.16)), (KIR, KREM, GRI)[i % 3])
    for j in range(7):
        S.add(BOX, TRS((0, 0.50 + j * 0.56, 0), s=(8.4, 0.54, 3.0)), Mat(srgb((96, 156, 190)), 0.9, alpha=0.30 * (0.62 ** j), cast=False))
    for i in range(34):                                                        # uzaydan gelen isinlar
        x, z = rng.uniform(-4, 4), rng.uniform(-1.3, 1.3)
        dur = 0.5 + 3.3 * rng.uniform() ** 1.6
        f = (u * 0.7 + rng.uniform()) % 1
        y = 5.6 - (5.6 - dur) * f
        S.add(CYL_LO, align((x, y, z), (x + 0.06, y + 0.42, z), 0.012), Mat(srgb((236, 200, 110)), 0.5, emi=(0.75, 0.52, 0.15)))
    y = 0.42 + 3.35 * sm(k)
    T = TRS((-2.6 + 4.2 * k, y, 0.9), rz(0.35 * math.sin(PI * clamp(k))))
    W = Mat(srgb((178, 184, 188)), 0.4, 0.2)
    S.add(("uk_gov", lambda: m_lathe([(0.0, -0.62), (0.05, -0.55), (0.09, -0.3), (0.095, 0.35), (0.07, 0.52), (0.0, 0.62)], 24)), T @ TRS((0, 0, 0), rz(-PI / 2)), W)
    S.add(BOX, T @ TRS((0, -0.02, 0), s=(0.24, 0.02, 1.25)), W)
    S.add(BOX, T @ TRS((-0.50, 0.03, 0), s=(0.14, 0.015, 0.46)), W)
    S.add(BOX, T @ TRS((-0.52, 0.16, 0), rz(-0.4), (0.13, 0.26, 0.015)), Mat(srgb((176, 74, 52)), 0.6))
    _isik(S)


def bilet(S, T):
    S.add(BOX, T, KAGIT) if False else None
    S.add(BOX, T @ TRS((0, 0, 0), s=(1.7, 0.03, 0.72)), KREM)
    S.add(BOX, T @ TRS((0, 0.017, -0.27), s=(1.7, 0.006, 0.18)), Mat(srgb((60, 112, 142)), 0.8))
    S.add(BOX, T @ TRS((0.45, 0.017, 0.05), s=(0.012, 0.006, 0.46)), MURE)
    for i, w in enumerate((0.8, 0.55, 0.7)):
        S.add(BOX, T @ TRS((-0.72 + w / 2, 0.017, -0.05 + i * 0.13), s=(w, 0.006, 0.035)), MURE)
    for i in range(12):
        S.add(BOX, T @ TRS((0.55 + i * 0.022, 0.017, 0.07), s=(0.007 + 0.006 * (i % 3), 0.006, 0.34)), MURE)


def dort_yuz(S, u, k):
    """onde tek bilet, arkada 20 x 20 = 400 takvim blogu (k ile sira sira belirir)."""
    zemin(S)
    bilet(S, TRS((0, 0.60, 2.3), rx(0.45), (1.25, 1.25, 1.25)))
    S.add(BOX, TRS((0, 0.22, 2.2), s=(1.2, 0.44, 0.5)), KIR)
    R = Mat(srgb((166, 62, 48)), 0.7)
    for n in range(int(400 * clamp(k))):
        i, j = n % 20, n // 20
        T = TRS((-4.75 + i * 0.5, 0.0, 0.9 - j * 0.5))
        S.add(BOX, T @ TRS((0, 0.17, 0), rx(-0.2), (0.34, 0.32, 0.05)), KREM)
        S.add(BOX, T @ TRS((0, 0.305, -0.024), rx(-0.2), (0.345, 0.075, 0.056)), R)
    _isik(S)


def komur(S, u):
    """komur santrali: kazan binasi, uzun baca, komur yigini, bant; koyu ince duman."""
    cayir_(S, (118, 122, 84))
    P = Mat(srgb((120, 124, 126)), 0.8, 0.2)
    santral.building(S, TRS((0, 0, -30)), 46, 44, 30)
    santral.building(S, TRS((40, 0, -26)), 40, 22, 26)
    S.add(CYL, TRS((-38, 55, -34), s=(4.2, 110, 4.2)), Mat(srgb((150, 146, 138)), 0.92, 0.0, pat="beton", scale=0.1))
    for y in (88, 98, 107):
        S.add(CYL, TRS((-38, y, -34), s=(4.3, 4.5, 4.3)), Mat(srgb((164, 62, 48)), 0.8))
    S.add(("uk_kom", lambda: UC.m_yuzey(np.linspace(-26, 26, 70), np.linspace(-13, 13, 40),
          lambda X, Z: np.maximum(-0.6, 9.5 * (1 - np.sqrt((X / 24) ** 2 + (Z / 12) ** 2)) + 0.25 * np.sin(X * 1.3) * np.sin(Z * 1.7)))), TRS((-6, 0, 14)), Mat(srgb((38, 38, 42)), 0.75, 0.0, pat="beton", scale=1.2))
    S.add(BOX, align((-4, 9, 12), (4, 34, -16), 1.0) @ TRS((0, 0, 0), s=(1.6, 1.0, 1.6)), P) if False else None
    S.add(CYL, align((-4, 9, 12), (4, 34, -16), 1.3), P)
    rng = np.random.default_rng(5)
    for i in range(120):
        f = (u * 0.05 + rng.uniform()) % 1
        g = rng.uniform(0.28, 0.38)
        S.particle((-38 + 80 * f + rng.normal(0, 2 + 5 * f), 111 + 26 * f ** 0.7 + rng.normal(0, 1 + 4 * f), -34 + rng.normal(0, 2 + 5 * f)), 5 + 15 * f, (g, g, g, 0.30 * (1 - f) * min(1, f * 12)), kind=1, seed=i * 0.7, rot=i)


def cubuk2(S, u, k):
    """nukleer 1 birim, komur 33 birim (0,0009 ve 0,03 milirem)."""
    zemin(S)
    for x, h, c in ((-1.3, 0.1, (60, 128, 168)), (1.3, 3.3, (70, 70, 76))):
        S.add(CYL, TRS((x, 0.05, 0), s=(0.85, 0.1, 0.85)), KIR)
        q = max(0.02, h * sm(k))
        S.add(BOX, TRS((x, 0.1 + q / 2, 0), s=(0.9, q, 0.9)), Mat(srgb(c), 0.55, 0.1))
    _isik(S)


# ================================================================= SIZINTI, KUYU, ORNEKLER
def sizinti(S, u, k):
    """toprak kesiti: gomulu boru sizdirir, mavi iz yeralti suyundan kuyuya ulasir (k 0..1)."""
    S.add(BOX, TRS((0, -0.05, -60), s=(400, 0.1, 114)), Mat(srgb((96, 128, 66)), 0.98, 0.0, pat="cim", scale=0.6))
    S.add(BOX, TRS((0, -1.45, -3.0), s=(60, 2.7, 6)), Mat(srgb((116, 90, 62)), 0.98, 0.0, pat="beton", scale=0.7))
    S.add(BOX, TRS((0, -3.3, -3.0), s=(60, 1.0, 6)), Mat(srgb((70, 104, 116)), 0.8, 0.0, pat="beton", scale=1.4))
    S.add(BOX, TRS((0, -8.8, -3.0), s=(60, 10.0, 6)), Mat(srgb((92, 84, 78)), 0.98, 0.0, pat="beton", scale=0.5))
    B = Mat(srgb((132, 140, 146)), 0.45, 0.6)
    S.add(CYL, TRS((-5.2, -1.1, 0.05), rz(PI / 2), (0.24, 7.2, 0.24)), B)
    for x in (-7.6, -5.4, -3.2):
        S.add(CYL, TRS((x, -1.1, 0.05), rz(PI / 2), (0.31, 0.16, 0.31)), KOYU)
    S.add(CYL, TRS((-1.7, -0.5, 0.05), s=(0.24, 1.4, 0.24)), B)
    S.add(BOX, TRS((-1.7, 0.7, -1.4), s=(2.6, 1.5, 2.2)), Mat(srgb((150, 154, 152)), 0.8))
    S.add(BOX, TRS((-4.3, -1.32, 0.27), rz(0.5), (0.16, 0.025, 0.02)), SIYAH)
    rng = np.random.default_rng(12)
    W = Mat(srgb((86, 178, 214)), 0.4, emi=(0.03, 0.12, 0.17))
    for i in range(560):
        f = rng.uniform()
        a = clamp((k * 1.2 - f) * 6)
        if a <= 0.02:
            continue
        g = f / 0.28
        if f < 0.28:
            x, y = -4.3 + rng.normal(0, 0.05 + 0.22 * g) + 0.25 * g, -1.4 - 1.5 * g
        else:
            g = (f - 0.28) / 0.72
            x, y = -4.0 + 9.4 * g + rng.normal(0, 0.12), -3.25 + rng.normal(0, 0.18)
            y = min(-2.85, max(-3.7, y))
        S.add(SPH_LO, TRS((x + 0.04 * math.sin(u * 2 + i), y, 0.03), s=0.055 * a), W)
    S.add(CYL, TRS((5.4, -1.5, 0.0), s=(0.42, 3.9, 0.42)), Mat(srgb((150, 146, 136)), 0.95, 0.0, pat="beton", scale=1.5))
    S.add(CYL, TRS((5.4, 0.40, 0.0), s=(0.62, 0.8, 0.62)), Mat(srgb((158, 150, 136)), 0.95, 0.0, pat="beton", scale=1.5))
    for s in (-1, 1):
        S.add(BOX, TRS((5.4 + s * 0.55, 1.3, 0), s=(0.09, 1.2, 0.09)), AH)
    S.add(("uk_cati", lambda: UB._m_rampa()), TRS((5.4, 1.85, 0), s=(0.95, 0.5, 1.4)), Mat(srgb((150, 72, 52)), 0.9))
    S.add(("uk_cati", lambda: UB._m_rampa()), TRS((5.4, 1.85, 0), ry(PI), (0.95, 0.5, 1.4)), Mat(srgb((150, 72, 52)), 0.9))
    S.add(CYL, TRS((5.4, 1.75, 0), rz(PI / 2), (0.07, 1.05, 0.07)), AH)
    S.light((0, 2, 5), 12, (1, 0.97, 0.9), 0.5)


def ornekler(S, u, hl=-1):
    """masada: hava filtresi, su sisesi, sut sisesi, balik; onde iki rapor."""
    S.add(BOX, TRS((0, -0.02, 0), s=(3.0, 0.04, 1.7)), Mat(srgb((156, 160, 158)), 0.6, 0.1))
    y = lambda i: 0.03 * (hl == i)
    S.add(CYL, TRS((-0.62, 0.05 + y(0), -0.12), s=(0.13, 0.10, 0.13)), CELIK)
    S.add(CYL, TRS((-0.62, 0.11 + y(0), -0.12), s=(0.11, 0.02, 0.11)), Mat(srgb((206, 202, 188)), 0.95))
    for i, (x, c) in enumerate(((-0.24, (74, 146, 180)), (0.10, (214, 210, 198)))):
        S.add(("uk_sis", lambda: m_lathe([(0.0, 0.0), (0.075, 0.0), (0.08, 0.02), (0.08, 0.20), (0.035, 0.28), (0.035, 0.34), (0.0, 0.34)], 40)), TRS((x, y(i + 1), -0.12)), Mat(srgb(c), 0.25))
        S.add(CYL, TRS((x, 0.355 + y(i + 1), -0.12), s=(0.04, 0.04, 0.04)), KOYU)
        S.add(CYL, TRS((x, 0.12 + y(i + 1), -0.12), s=(0.0815, 0.09, 0.0815)), KAGIT)
    T = TRS((0.55, 0.035 + y(3), -0.12), ry(0.3))
    S.add(BOX, T @ TRS((0, -0.02, 0), s=(0.52, 0.025, 0.24)), CELIK)
    F = Mat(srgb((126, 146, 156)), 0.35, 0.3)
    S.add(SPH, T @ TRS((0, 0.035, 0), s=(0.17, 0.035, 0.065)), F)
    S.add(("uk_kuy", lambda: UB._m_rampa()), T @ TRS((0.24, 0.035, 0), ry(PI), (0.10, 0.02, 0.11)), F)
    S.add(SPH_LO, T @ TRS((-0.125, 0.055, 0.03), s=0.008), SIYAH)
    for i, (x, c) in enumerate(((-0.26, (60, 112, 142)), (0.26, (92, 128, 74)))):
        R = TRS((x, 0.02, 0.38), ry(0.12 - 0.22 * i))
        S.add(BOX, R @ TRS((0, 0, 0), s=(0.36, 0.035, 0.46)), Mat(srgb(c), 0.8))
        S.add(BOX, R @ TRS((0, 0.02, -0.08), s=(0.24, 0.004, 0.10)), KAGIT)
        for q in range(2):
            S.add(BOX, R @ TRS((0, 0.0225, -0.10 + q * 0.035), s=(0.18, 0.002, 0.010)), MURE)


def mera(S, u):
    """dere kenarinda otlayan inekler, ortada hava ornekleme direği, uzakta kule."""
    komsu(S, u, inek=False)
    for i, (x, z, a) in enumerate(((-3.0, 14.0, 0.5), (2.6, 13.2, 2.6), (6.0, 11.0, 1.4))):
        UC.inek(S, TRS((x, 0, z), ry(a)), u + i * 1.9)
    S.add(CYL, TRS((-0.4, 1.0, 13.0), s=(0.05, 2.0, 0.05)), CELIK)
    S.add(BOX, TRS((-0.4, 1.75, 13.0), s=(0.5, 0.6, 0.4)), Mat(srgb((176, 176, 166)), 0.6))
    for i in range(4):
        S.add(BOX, TRS((-0.4, 1.60 + i * 0.09, 13.21), s=(0.40, 0.03, 0.02)), KOYU)


# ================================================================= ARASTIRMALAR
def tesisler(S, u, k):
    """masa haritasi ustunde 62 isaret (k ile yanar); yaninda kayit dolaplari."""
    zemin(S)
    S.add(("uk_har", lambda: santral.m_chamfer_box(9.6, 0.2, 5.6, 0.06)), TRS((-1.2, 0.05, 0)), Mat(srgb((150, 148, 126)), 0.98, 0.0, pat="kagit", scale=1.0))
    rng = np.random.default_rng(62)
    P = []
    while len(P) < 62:
        p = (rng.uniform(-5.6, 3.2), rng.uniform(-2.5, 2.5))
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 0.55 for q in P):
            P.append(p)
    for i, (x, z) in enumerate(P):
        a = sm(k * 64 - i)
        S.add(CYL, TRS((x, 0.17, z), s=(0.12, 0.05, 0.12)), GRI)
        if a > 0.02:
            S.add(("uk_igne", lambda: m_lathe([(0.0, 0.0), (0.03, 0.10), (0.11, 0.30), (0.12, 0.38), (0.08, 0.47), (0.0, 0.50)], 20)), TRS((x, 0.17 + 0.8 * (1 - a), z)), TUR)
    for j in range(3):
        T = TRS((5.1, 0, -1.7 + j * 1.5), ry(-0.5))
        S.add(BOX, T @ TRS((0, 1.1, 0), s=(1.0, 2.2, 1.1)), Mat(srgb((88, 108, 116)), 0.6, 0.3))
        for q in range(4):
            S.add(BOX, T @ TRS((-0.02, 0.32 + q * 0.52, 0.56), s=(0.88, 0.46, 0.03)), Mat(srgb((108, 128, 136)), 0.6, 0.3))
            S.add(BOX, T @ TRS((-0.02, 0.38 + q * 0.52, 0.585), s=(0.24, 0.04, 0.03)), CELIK)
    _isik(S)


def once_sonra(S, u, k):
    """cocuk losemisi olum orani: tesis acilmadan once 1,08 ve sonra 1,03 (1 = benzer bolge cizgisi)."""
    zemin(S)
    for x, h, c in ((-1.3, 1.08, (112, 122, 132)), (1.3, 1.03, (60, 128, 168))):
        S.add(CYL, TRS((x, 0.05, 0), s=(0.85, 0.1, 0.85)), KIR)
        q = max(0.02, 2.4 * h * sm(k))
        S.add(BOX, TRS((x, 0.1 + q / 2, 0), s=(0.95, q, 0.95)), Mat(srgb(c), 0.55, 0.1))
    S.add(BOX, TRS((0, 2.5, 0.52), s=(5.2, 0.03, 0.03)), TUR)
    _isik(S)


def iz(S, u, halka=0.0, yol=0.0, bos=0.0):
    """ortada santral, cevresinde evler; halka: 5 km cemberi; yol: evlerden santrale giden iz yarida silinir; bos: santral yerine isaretli bos arsa."""
    S.add(BOX, TRS((0, -0.1, 0), s=(80, 0.2, 80)), Mat(srgb((104, 126, 76)), 0.98, 0.0, pat="cim", scale=0.5))
    if bos < 0.5:
        S.add(("uk_mk", lambda: m_lathe([(0.62, 0.0), (0.42, 0.6), (0.34, 1.0), (0.38, 1.35), (0.33, 1.35), (0.0, 1.2)], 40)), TRS((0.7, 0, -0.3)), Mat(srgb((176, 176, 168)), 0.92))
        S.add(CYL, TRS((-0.5, 0.35, 0), s=(0.36, 0.7, 0.36)), Mat(srgb((168, 168, 160)), 0.92))
        S.add(SPH, TRS((-0.5, 0.70, 0), s=0.36), Mat(srgb((168, 168, 160)), 0.92))
        S.add(BOX, TRS((-1.25, 0.25, 0.1), s=(0.8, 0.5, 0.6)), KREM)
    else:
        S.add(BOX, TRS((0, 0.01, 0), s=(3.0, 0.03, 2.2)), Mat(srgb((150, 128, 94)), 0.98))
        for a in (-1.5, -0.5, 0.5, 1.5):
            for b in (-1.1, 1.1):
                S.add(CYL, TRS((a, 0.25, b), s=(0.03, 0.5, 0.03)), AH)
        for b in (-1.1, 1.1):
            S.add(BOX, TRS((0, 0.42, b), s=(3.0, 0.05, 0.02)), TUR)
        S.add(BOX, TRS((0, 0.75, 0), s=(1.1, 0.6, 0.05)), KREM)
        S.add(CYL, TRS((0, 0.25, 0), s=(0.04, 0.5, 0.04)), AH)
    rng = np.random.default_rng(21)
    for i in range(34):
        a, r = i * 2.399, 2.6 + 5.6 * (i / 34) ** 0.7
        x, z = r * math.cos(a), r * math.sin(a) * 0.85
        T = TRS((x, 0, z), ry(rng.uniform(0, 3)))
        S.add(BOX, T @ TRS((0, 0.16, 0), s=(0.42, 0.32, 0.34)), (KREM, KAGIT, GRI)[i % 3])
        for s in (0, PI):
            S.add(("uk_cati", lambda: UB._m_rampa()), T @ TRS((0, 0.32, 0), ry(s), (0.26, 0.18, 0.40)), Mat(srgb((150, 72, 52)), 0.9))
    if halka > 0.02:
        S.add(("uk_hal", lambda: m_torus(1.0, 0.012, 128, 8)), TRS((0, 0.05, 0), s=(5.0 * sm(halka), 3.0, 5.0 * sm(halka))), TUR)
    if yol > 0.02:
        for i in range(26):
            f = i / 25
            a = clamp((yol * 1.2 - f) * 8) * clamp((0.86 - f) * 3.0)
            if a < 0.03:
                continue
            x, z = 4.3 - 3.6 * f, 2.9 - 2.5 * f + 0.25 * math.sin(f * 7)
            S.add(SPH_LO, TRS((x + 0.07 * (-1) ** i, 0.03, z + 0.07 * (-1) ** i), ry(0.6), (0.11 * a, 0.02, 0.06 * a)), TUR)


def kum(S, u, k):
    """dev kum yigini, icinde tek turuncu tane; buyutec gezer."""
    zemin(S)
    rng = np.random.default_rng(9)
    m = [Mat(srgb(c), 0.95) for c in ((176, 156, 118), (158, 138, 102), (190, 172, 136))]
    S.add(("uk_yig", lambda: UC.m_yuzey(np.linspace(-3.2, 3.2, 90), np.linspace(-2.4, 2.4, 70), lambda X, Z: 1.7 * np.maximum(0, 1 - np.sqrt((X / 3) ** 2 + (Z / 2.2) ** 2)) ** 0.9 - 0.01)), E, Mat(srgb((166, 146, 108)), 0.98, 0.0, pat="beton", scale=3.0))
    for i in range(1500):
        a, r = rng.uniform(0, 2 * PI), rng.uniform() ** 0.5 * 1.04
        y = 1.7 * max(0, 1 - r) ** 0.9
        S.add(SPH_LO, TRS((3 * r * math.cos(a), y + 0.01, 2.2 * r * math.sin(a)), s=0.035 + 0.018 * rng.uniform()), m[i % 3])
    p = np.array((0.75, 1.7 * (1 - math.hypot(0.25, 0.40)) ** 0.9 + 0.03, 0.88))
    S.add(SPH, TRS(tuple(p), s=0.05), Mat(srgb((230, 130, 40)), 0.4, emi=(0.8, 0.33, 0.05)))
    q = sm(k)
    c = p + np.array((-2.4 * (1 - q) + 0.5 * math.sin(q * 6) * (1 - q), 0.42, 0.55 * (1 - q) + 0.22))
    S.add(("uk_buy", lambda: m_torus(0.42, 0.04, 56, 12)), TRS(tuple(c), rx(0.75)), KOYU)
    S.add(CYL, TRS(tuple(c), rx(0.75), (0.41, 0.015, 0.41)), Mat(srgb((170, 200, 214)), 0.05, alpha=0.18))
    d = np.array((0.75, 0.16, 0.45))
    d = d / np.linalg.norm(d)
    S.add(CYL, align(tuple(c + d * 0.44), tuple(c + d * 1.25), 0.055), AH)
    _isik(S)


# ================================================================= KAZAYA HAZIRLIK
def cekmece(S, u, k, kutu=1.0):
    """mutfak tezgahi: cekmece acilir (k); icinde kucuk kutu ve tablet seridi."""
    D = Mat(srgb((150, 160, 152)), 0.7)
    S.add(BOX, TRS((0, 0.92, -0.30), s=(9.0, 0.05, 0.72)), Mat(srgb((128, 98, 70)), 0.6, 0.0, pat="ahsap", scale=2.0))
    S.add(BOX, TRS((0, 1.7, -0.72), s=(9.0, 3.6, 0.06)), Mat(srgb((184, 178, 162)), 0.9))
    S.add(BOX, TRS((0, -0.05, 1.5), s=(9.0, 0.1, 5.0)), Mat(srgb((132, 124, 112)), 0.8, 0.0, pat="beton", scale=1.0))
    for x in (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0):
        S.add(BOX, TRS((x, 0.45, -0.30), s=(1.02, 0.88, 0.62)), D)
        S.add(BOX, TRS((x, 0.45, 0.02), s=(0.94, 0.80, 0.02)), Mat(srgb((164, 174, 166)), 0.7))
        S.add(BOX, TRS((x, 0.70, 0.04), s=(0.24, 0.02, 0.03)), CELIK)
    S.add(BOX, TRS((0, 0.33, -0.30), s=(0.98, 0.64, 0.62)), D)
    S.add(BOX, TRS((0, 0.33, 0.02), s=(0.94, 0.56, 0.02)), Mat(srgb((164, 174, 166)), 0.7))
    z = 0.44 * sm(k)
    T = TRS((0, 0.76, z))
    S.add(BOX, T @ TRS((0, 0, 0.02), s=(0.94, 0.22, 0.025)), Mat(srgb((164, 174, 166)), 0.7))
    S.add(BOX, T @ TRS((0, 0.0, 0.05), s=(0.26, 0.025, 0.03)), CELIK)
    W = Mat(srgb((170, 134, 92)), 0.8, 0.0, pat="ahsap", scale=3.0)
    S.add(BOX, T @ TRS((0, -0.085, -0.27), s=(0.90, 0.015, 0.56)), W)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((s * 0.445, -0.01, -0.27), s=(0.015, 0.16, 0.56)), W)
    S.add(BOX, T @ TRS((-0.13, -0.045, -0.16), ry(0.15), (0.24, 0.065, 0.15)), Mat(srgb((214, 208, 192)), 0.8))
    S.add(BOX, T @ TRS((-0.13, -0.011, -0.16), ry(0.15), (0.24, 0.004, 0.045)), TUR)
    R = T @ TRS((0.16, -0.070, -0.15), ry(-0.25))
    S.add(BOX, R, Mat(srgb((158, 164, 168)), 0.3, 0.6)) if False else None
    S.add(BOX, R @ TRS((0, 0, 0), s=(0.20, 0.006, 0.10)), Mat(srgb((158, 164, 168)), 0.3, 0.6))
    for i in range(5):
        for j in range(2):
            S.add(SPH, R @ TRS((-0.076 + i * 0.038, 0.004, -0.024 + j * 0.048), s=(0.014, 0.007, 0.014)), Mat(srgb((226, 220, 204)), 0.6))
    S.add(CYL, TRS((0.95, 1.02, -0.35), s=(0.07, 0.15, 0.07)), Mat(srgb((86, 116, 134)), 0.6))
    S.light((0.4, 2.0, 1.4), 4.5, (1.0, 0.93, 0.80), 0.9)


def otopark(S, u, k):
    """on iki yer dolu (mavi); turuncu araclar gelir, yer bulamaz, doner (k 0..1)."""
    cayir_(S)
    S.add(BOX, TRS((0, 0.0, 0), s=(70, 0.004, 40)), Mat(srgb((78, 82, 86)), 0.95, 0.0, pat="beton", scale=0.4))
    B = Mat(srgb((206, 208, 200)), 0.9, cast=False)
    for i in range(7):
        for z in (-6.0, 6.0):
            S.add(BOX, TRS((-9 + i * 3.0, 0.006, z), s=(0.12, 0.012, 5.2)), B)
    for i in range(6):
        for z, a in ((-6.0, 0.0), (6.0, PI)):
            santral.car(S, TRS((-7.5 + i * 3.0, 0, z), ry(a)), col=(0.05, 0.16, 0.26))
    for j in range(3):
        f = clamp(k * 1.5 - j * 0.22)
        if f <= 0:
            continue
        if f < 0.5:
            x, z, a = 26 - 2 * f * 30 + j * 5.0, 1.3, PI
        else:
            x, z, a = -4 + (f - 0.5) * 2 * 32 + j * 5.0, -1.3, 0.0
        santral.car(S, TRS((x, 0, z), ry(a + PI / 2)), col=(0.62, 0.24, 0.04))


def ev_kapali(S, u, k):
    """pencere onunde perde kapanir (k), pervazda pilli radyo."""
    UB.pencere(S, u)
    M = Mat(srgb((150, 106, 78)), 0.95, 0.0, pat="kagit", scale=5.0)
    for s in (-1, 1):
        w = 0.05 + 1.40 * sm(k)
        S.add(("ub_perde", lambda: UB._m_perde()), TRS((s * (1.45 - w / 2), 0.93, 0.16), s=(w, 1.72, 0.7)), M)
    T = TRS((0.10, 0.905, 0.33), ry(-0.15))
    S.add(("uk_rad", lambda: santral.m_chamfer_box(0.42, 0.24, 0.12, 0.02)), T @ TRS((0, 0.12, 0)), Mat(srgb((150, 60, 46)), 0.5))
    S.add(CYL, T @ TRS((-0.10, 0.12, 0.062), rx(PI / 2), (0.085, 0.01, 0.085)), KOYU)
    for i in range(5):
        S.add(BOX, T @ TRS((-0.10, 0.065 + i * 0.028, 0.069), s=(0.12, 0.008, 0.004)), CELIK)
    S.add(BOX, T @ TRS((0.10, 0.165, 0.062), s=(0.14, 0.05, 0.008)), Mat(srgb((220, 180, 110)), 0.5, emi=(0.45, 0.30, 0.10)))
    for x in (0.06, 0.14):
        S.add(CYL, T @ TRS((x, 0.08, 0.068), rx(PI / 2), (0.022, 0.02, 0.022)), CELIK)
    S.add(CYL_LO, T @ align((0.18, 0.24, 0), (0.34, 0.68, 0), 0.006), CELIK)


def canta(S, u, titre=0.0):
    """giris: kapi, askida mont, yerde sirt cantasi, fener ve su."""
    x = 0.01 * titre * math.sin(u * 40)
    S.add(BOX, TRS((0, -0.05, 0), s=(8, 0.1, 6)), Mat(srgb((124, 94, 66)), 0.7, 0.0, pat="ahsap", scale=1.2))
    S.add(BOX, TRS((x, 1.6, -0.6), s=(8, 3.4, 0.1)), Mat(srgb((172, 164, 146)), 0.95))
    S.add(BOX, TRS((-0.5 + x, 1.08, -0.53), s=(1.06, 2.16, 0.05)), KREM)
    S.add(BOX, TRS((-0.5 + x, 1.06, -0.50), s=(0.92, 2.06, 0.05)), Mat(srgb((96, 116, 106)), 0.7))
    S.add(SPH, TRS((-0.13 + x, 1.02, -0.44), s=0.04), CELIK)
    C = Mat(srgb((178, 74, 42)), 0.85, 0.0, pat="kagit", scale=6.0)
    T = TRS((0.62, 0, -0.18), ry(-0.25))
    S.add(("uk_can", lambda: santral.m_chamfer_box(0.46, 0.60, 0.26, 0.09)), T @ TRS((0, 0.30, 0)), C)
    S.add(("uk_cep", lambda: santral.m_chamfer_box(0.32, 0.24, 0.10, 0.04)), T @ TRS((0, 0.19, 0.16)), Mat(srgb((146, 58, 34)), 0.85))
    S.add(("uk_sap", lambda: m_torus(0.07, 0.013, 24, 8)), T @ TRS((0, 0.62, 0), rx(PI / 2)), KOYU)
    S.add(BOX, T @ TRS((0, 0.47, 0.135), s=(0.34, 0.012, 0.008)), CELIK)
    S.add(CYL, TRS((1.10, 0.13, 0.02), s=(0.05, 0.26, 0.05)), Mat(srgb((84, 158, 190)), 0.25))
    S.add(CYL, TRS((1.10, 0.275, 0.02), s=(0.028, 0.04, 0.028)), KREM)
    S.add(CYL, TRS((1.34, 0.045, 0.12), rz(PI / 2) @ rx(0.3), (0.04, 0.22, 0.04)), KOYU)
    S.add(CYL, TRS((1.46, 0.045, 0.12), rz(PI / 2), (0.055, 0.06, 0.055)), Mat(srgb((230, 210, 150)), 0.4, emi=(0.4, 0.34, 0.18)))
    S.light((0.6, 2.4, 1.8), 6, (1.0, 0.92, 0.78), 0.9)


def ucu_masada(S, u):
    """bardak, bilet ve iyot kutusu yan yana (ozet)."""
    S.add(BOX, TRS((0, -0.02, 0), s=(2.6, 0.04, 1.4)), Mat(srgb((104, 78, 56)), 0.88, 0.0, pat="ahsap", scale=3.0))
    S.add(CYL, TRS((-0.42, 0.085, 0), s=(0.055, 0.13, 0.055)), Mat(srgb((58, 124, 162)), 0.25, alpha=0.85))
    S.add(CYL, TRS((-0.42, 0.10, 0), s=(0.062, 0.20, 0.062)), Mat(srgb((160, 180, 190)), 0.08, 0.0, alpha=0.18))
    S.add(("uk_bh", lambda: m_torus(0.062, 0.003, 48, 8)), TRS((-0.42, 0.20, 0)), Mat(srgb((170, 188, 196)), 0.2, alpha=0.7))
    bilet(S, TRS((0.0, 0.01, 0.05), ry(0.15), (0.20, 0.20, 0.20)))
    S.add(BOX, TRS((0.42, 0.05, 0), ry(-0.3), (0.20, 0.10, 0.12)), Mat(srgb((214, 208, 192)), 0.8))
    S.add(BOX, TRS((0.42, 0.102, 0), ry(-0.3), (0.20, 0.004, 0.04)), TUR)


def silindirler(S, u):
    """santralin arkasindaki beton zeminde kuru depolama silindirleri."""
    import yakit_yolu as YY
    cayir_(S)
    YY.kap_sahasi(S, E)
    santral.cooling_tower(S, TRS((-160, 0, -420)), h=150)
    santral.containment_pwr(S, TRS((-40, 0, -330)))
    rng = np.random.default_rng(3)
    for i in range(30):
        UC.agac2(S, rng.uniform(-120, 120), 0, -60 - 90 * rng.uniform(), rng.uniform(5, 9), i % 3, 1)
