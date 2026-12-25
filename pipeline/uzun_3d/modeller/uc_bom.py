"""Bolum 16 modelleri (santral bomba gibi patlar mi): atom izgarasi, uc kutu, iki meydan, tek sira ve dallanan notron, dagilan parcalar,
yokustaki bisiklet, yari gomulu deney reaktoru, cakil alani, sandik karsilastirmasi, iki kap, bos kiliflar, ampuller, pencere.
Hepsi sade, logosuz ve bayraksiz; silah yapimina iliskin ayrinti yoktur (2026-12-25)."""
import math
import numpy as np
from gercekci import *
import santral, uc_cer as UC, uc_fuk as FK, uc_ders as UD, uc_olc as UO, doz as DZ

E = np.eye(4)
PI = math.pi
clamp, sm = UC.clamp, UC.sm
AH, CELIK, KOYU, SIYAH = UC.AHSAP, UC.CELIK, UC.KOYU, UC.SIYAH
KIR, BET, PAN, PAN2, SARI = FK.KIR, FK.BET, FK.PAN, FK.PAN2, FK.SARI
KAGIT, MURE = UD.KAGIT, UD.MURE
GRI = Mat(srgb((118, 126, 136)), 0.6, 0.1)
TUR = Mat(srgb((214, 124, 40)), 0.5, 0.1, emi=(0.34, 0.15, 0.03))
CAM = Mat(srgb((160, 180, 188)), 0.10, 0.0, alpha=0.14)
KREM = UO.KREM
zemin = UO.zemin


def _isik(S):
    S.light((-4, 6.0, 6), 17, (0.95, 0.97, 1.0), 0.9)
    S.light((5, 5.0, 6), 14, (1.0, 0.94, 0.84), 0.65)


# ================================================================= ATOMLAR
YEDI = (137, 212, 388, 455, 603, 741, 866)


def izgara(S, u, k=1.0):
    """1.000 kure (40 x 25), 7'si turuncu; k: turuncularin yanmasi."""
    zemin(S, (66, 72, 80))
    for n in range(1000):
        i, j = n % 40, n // 40
        h = n in YEDI
        y = 0.10 + (0.10 * sm(k) * (1 + 0.3 * math.sin(u * 3 + n)) if h else 0)
        S.add(SPH_LO, TRS((-4.29 + i * 0.22, y, -2.64 + j * 0.22), s=0.088 + 0.02 * h * sm(k)), TUR if h and k > 0.02 else GRI)
    _isik(S)


KX = (-3.0, 0.0, 3.0)


def uc_kutu(S, u, k=(1, 1, 1), sey=0.0):
    """dogal | santral | silah: 100'er atom; turuncu sayisi 1 (0,7), 5 ve 90. k: kutularin dolusu."""
    zemin(S)
    for b, (x, m) in enumerate(zip(KX, (1, 4, 91))):
        S.add(BOX, TRS((x, 0.10, 0), s=(2.3, 0.2, 2.3)), KIR)
        S.add(BOX, TRS((x, 1.20, 0), s=(2.1, 2.0, 2.1)), CAM)
        for a in (-1, 1):
            for c in (-1, 1):
                S.add(BOX, TRS((x + a * 1.05, 1.2, c * 1.05), s=(0.035, 2.0, 0.035)), CELIK)
        rng = np.random.default_rng(40 + b)
        sec = set(rng.permutation(100)[:m].tolist())
        if b < 2:                                                            # gorunen on yuzde olsun
            sec = set(([87] if b == 0 else [82, 47, 95, 19]))
        for n in range(100):
            q = sm(k[b] * 1.4 - 0.4 * n / 100)
            if q <= 0.01:
                continue
            i, r = n % 20, n // 20
            px, pz = -0.80 + (i % 5) * 0.40, -0.66 + (i // 5) * 0.44
            if b == 2 and n in sec and (n * 37 % 100) / 100 < sey * 1.05 and n not in (12, 47, 83, 91):
                sec.discard(n)                                             # seyreltme: turuncular griye doner
            S.add(SPH, TRS((x + px, 0.40 + r * 0.38 + (1 - q) * 1.6, pz), s=0.165), TUR if n in sec else GRI)
    _isik(S)


# ================================================================= IKI MEYDAN
def _insan(S, x, z, m, y=0.0):
    S.add(("ub_piyon", lambda: m_lathe([(0.0, 0.0), (0.17, 0.0), (0.15, 0.10), (0.10, 0.45), (0.12, 0.62), (0.05, 0.72), (0.0, 0.73)], 20)), TRS((x, y, z)), m)
    S.add(SPH_LO, TRS((x, y + 0.84, z), s=0.115), m)


BESLI = (12, 37, 55, 71, 88)


def meydanlar(S, u, sol, sag):
    """10 x 10 kisi iki meydanda. sol: dalga yaricapi (0..1), herkes yanar; sag: yalniz bes kisi konusur, dalga soner."""
    zemin(S, (92, 98, 102))
    for s, o in ((-1, sol), (1, sag)):
        cx = s * 3.3
        S.add(BOX, TRS((cx, 0.03, 0), s=(5.7, 0.06, 5.7)), Mat(srgb((122, 116, 104)), 0.92, 0.0, pat="beton", scale=0.8))
        for n in range(100):
            x, z = -2.34 + (n % 10) * 0.52, -2.34 + (n // 10) * 0.52
            d = math.hypot(x + 0.3, z - 0.3) / 3.8
            if s < 0:
                on = sm((o * 1.25 - d) * 6)
            else:
                on = (1.0 if n in BESLI else 0.0) * sm((o * 1.25 - d) * 6) * (0.55 + 0.45 * math.sin(u * 3 + n))
            c = (214, 124, 40) if on > 0.05 else (96, 106, 118) if n not in BESLI or s < 0 else (150, 112, 70)
            r = srgb(c)
            _insan(S, cx + x, z, Mat(r, 0.7, emi=(0.42 * on, 0.18 * on, 0.03 * on)), 0.06 + 0.07 * on * abs(math.sin(u * 5 + n)))
    _isik(S)


# ================================================================= NOTRON SAYISI
def sira(S, u, k, cubuk=0.0):
    """reaktor: tek sira cekirdek; her bolunmeden bir bolunme. fazla notronlari yanda koyu cubuk tutar."""
    zemin(S, (58, 64, 74))
    n = 9
    f = (k * n) % n
    for i in range(n):
        x = -4.4 + i * 1.1
        a = max(0.0, 1 - abs(f - i) * 0.9)
        S.add(SPH, TRS((x, 0.55, 0), s=0.30 + 0.05 * a), Mat(srgb((214, 124, 40)), 0.45, 0.1, emi=(0.10 + 0.9 * a, 0.05 + 0.40 * a, 0.02 + 0.08 * a)))
        S.add(CYL, TRS((x, 0.12, 0), s=(0.12, 0.24, 0.12)), KOYU)
    i, g = int(f), f - int(f)
    if i < n - 1:
        S.add(SPH, TRS((-4.4 + (i + g) * 1.1, 0.55 + 0.35 * math.sin(PI * g), 0), s=0.09), Mat(srgb((190, 220, 240)), 0.4, emi=(0.55, 0.80, 0.95)))
    for z in (-1.35,):
        S.add(BOX, TRS((0, 0.9 - 1.4 * (1 - sm(cubuk)), z), s=(9.6, 1.5, 0.22)), Mat(srgb((50, 56, 62)), 0.6, 0.4))
        for q in range(2):                                                   # fazla notronlar cubukta kaybolur
            h = (u * 0.8 + q * 0.5) % 1
            S.add(SPH_LO, TRS((-4.4 + i * 1.1 + 0.5 * h, 0.55 + 0.2 * h, z * h * 0.92), s=0.07 * (1 - 0.5 * h)), Mat(srgb((190, 220, 240)), 0.4, emi=(0.35 * (1 - h), 0.5 * (1 - h), 0.6 * (1 - h))))
    S.light((-4.4 + i * 1.1, 1.3, 0.9), 3.0, (1.0, 0.6, 0.25), 0.9)
    _isik(S)


def agac(S, u, k):
    """dallanan isik: 1, 2, 4, 8, 16, 32 (k 0..6 adim)."""
    P = [[(0.0, 0.0)]]
    for g in range(1, 6):
        N = 2 ** g
        P.append([((i + 0.5) / N * 2 - 1, g) for i in range(N)])
    for g in range(6):
        a = sm(k - g)
        if a <= 0.01:
            break
        for i, (x, _) in enumerate(P[g]):
            p = np.array((x * 5.2 * (0.35 + 0.13 * g), 4.15 - g * 0.72, 0.5 * math.sin(i * 1.9 + g)))
            r = 0.26 - 0.030 * g
            S.add(SPH, TRS(tuple(p), s=r * a), Mat(srgb((214, 124, 40)), 0.45, emi=(0.95 * a, 0.42 * a, 0.08 * a)))
            if g:
                x0 = P[g - 1][i // 2][0]
                q = np.array((x0 * 5.2 * (0.35 + 0.13 * (g - 1)), 4.15 - (g - 1) * 0.72, 0.5 * math.sin((i // 2) * 1.9 + g - 1)))
                S.add(CYL_LO, align(tuple(q), tuple(q + (p - q) * a), 0.022), Mat(srgb((150, 180, 200)), 0.5, emi=(0.22, 0.34, 0.42)))
    zemin(S, (44, 50, 60))
    S.light((0, 2.4, 3.0), 10, (1.0, 0.62, 0.28), 0.25 + 0.16 * clamp(k / 6) * 3)
    _isik(S)


def parcalar(S, u, k):
    """bir arada duran kizgin parcalar isiyla birbirinden uzaklasir ve soner."""
    zemin(S, (58, 64, 74))
    rng = np.random.default_rng(6)
    a = sm(k)
    for i in range(46):
        d = rng.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        r = 0.72 * rng.uniform(0.2, 1) ** 0.5
        p = np.array((0, 1.75, 0)) + d * (r + a * rng.uniform(0.9, 2.2))
        p[1] = max(0.16, p[1] - 0.9 * a * a)
        s = rng.uniform(0.20, 0.34)
        g = (1 - a) ** 1.3
        S.add(("ub_tas%d" % (i % 4), lambda i=i: _tas(i % 4)), TRS(tuple(p), rx(i + a * 2) @ ry(i * 1.3 + a), (s, s, s)), Mat(srgb((92, 74, 62)), 0.8, emi=(1.1 * g + 0.02, 0.42 * g, 0.06 * g)))
    S.light((0, 1.8, 1.8), 6.0, (1.0, 0.55, 0.22), 1.3 * (1 - a))
    _isik(S)


def _tas(t):
    g = np.random.default_rng(t + 90)
    M = m_sphere(7, 5).copy()
    n = M.shape[0] // 3
    f = {}
    for i in range(M.shape[0]):
        key = tuple(np.round(M[i, :3], 2))
        if key not in f:
            f[key] = g.uniform(0.72, 1.12)
        M[i, :3] *= f[key]
    for i in range(n):
        a, b, c = M[3 * i, :3], M[3 * i + 1, :3], M[3 * i + 2, :3]
        q = np.cross(b - a, c - a)
        L = np.linalg.norm(q)
        if L > 1e-9:
            q = q / L
            if q @ (a + b + c) < 0:
                q = -q
            M[3 * i:3 * i + 3, 3:6] = q
    return M


# ================================================================= YOKUS VE BISIKLET
def yokus(S, u, x, fren=0.0):
    """acik havada egimli yol; x: bisikletin yeri; fren: on fren pabucu kizarir."""
    eg = -0.16
    T = TRS((0, 0, 0), rz(eg))
    S.add(BOX, T @ TRS((0, -0.3, 0), s=(90, 0.6, 3.6)), Mat(srgb((74, 76, 78)), 0.95, 0.0, pat="beton", scale=0.6))
    S.add(BOX, T @ TRS((0, -0.42, 0), s=(90, 0.6, 60)), UO.CIM)
    for i in range(24):
        S.add(BOX, T @ TRS((-36 + i * 3, 0.004, -0.9), s=(1.3, 0.01, 0.10)), KREM)
    rng = np.random.default_rng(3)
    for i in range(26):
        a, z = -38 + i * 3.1 + rng.uniform(-1, 1), (-5.5 - rng.uniform(0, 9)) if i % 4 else 6.5
        UC.agac2(S, a, a * math.tan(eg) * 1.0 - 0.1, z, rng.uniform(3.5, 6.5), i % 3, 1)
    B = T @ TRS((x, 0.0, 0.55), ry(PI))
    FK.bisiklet(S, B)
    if fren > 0.02:
        for d in (-0.52, 0.52):
            p = (T @ np.array((x + d, 0.62, 0.55, 1.0)))[:3]
            S.add(BOX, TRS(tuple(p), rz(eg), (0.10, 0.07, 0.10)), Mat((0.4, 0.12, 0.04), 0.6, emi=(1.0 * fren, 0.30 * fren, 0.04 * fren)))


# ================================================================= DENEY REAKTORU (1954)
def duzluk(S):
    S.add(BOX, TRS((0, -5.0, -96), s=(900, 10.0, 180)), Mat(srgb((148, 128, 94)), 0.98, 0.0, pat="beton", scale=0.10))
    rng = np.random.default_rng(14)
    for i in range(520):
        x, z = rng.uniform(-60, 60), -6.5 - 70 * rng.uniform() ** 1.6
        if math.hypot(x, z + 2) < 8:
            continue
        UC.ot(S, x, 0, z, rng.uniform(0.8, 1.8), i)
    S.add(("ub_dag", lambda: UC.m_yuzey(np.linspace(-700, 700, 140), np.linspace(-420, -190, 40),
          lambda X, Z: np.maximum(0, 1 - ((Z + 300) / 105) ** 2) * (34 + 22 * np.sin(X * 0.013) + 12 * np.sin(X * 0.037 + 1) + 5 * np.sin(X * 0.09)))), E, Mat(srgb((116, 108, 112)), 1.0))


def boraks(S, u, cubuk=0.0, tp=None, guc=0.0):
    """kesit: z=0 duzleminde kesilmis toprak; yari gomulu tank, kalp, ustte cubuk mekanizmasi. cubuk: disari cikma 0..1; tp: buhar patlamasindan sonra sn."""
    p = tp is not None and tp >= 0
    t = max(0.0, tp) if p else 0.0
    duzluk(S)
    TOP = Mat(srgb((120, 96, 68)), 0.98, 0.0, pat="beton", scale=0.4)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 26.6, -4.0, -3.2), s=(50, 8.0, 6.4)), TOP)
        S.add(BOX, TRS((s * 26.6, -20.0, -3.2), s=(50, 24.2, 6.4)), TOP)
        S.add(("ub_set", lambda: _m_rampa()), TRS((s * 1.6, 0.0, -3.2), ry(0 if s > 0 else PI), (4.6, 1.6, 6.4)), TOP)
    S.add(BOX, TRS((0, -5.6, -3.2), s=(3.4, 4.8, 6.4)), TOP)
    S.add(BOX, TRS((0, -20.0, -3.2), s=(3.4, 24.2, 6.4)), TOP)
    S.add(BOX, TRS((0, -1.0, -4.8), s=(3.4, 5.2, 3.2)), TOP)
    MT = Mat(srgb((126, 134, 140)), 0.5, 0.6, pat="fircali", scale=2.0)
    if not p or t < 0.05:
        pass
    S.add(("ub_tank", lambda: UO._m_yarim_tank(1.5, 4.4)), TRS((0, -3.1, -1.7)), MT)
    if not p:
        S.add(("ub_dolgu", lambda: UO._m_yarim_dolu(1.0)), TRS((0, -3.0, -1.7), s=(1.38, 3.7, 1.38)), Mat(srgb((46, 112, 140)), 0.4, 0.0, alpha=0.30, emi=(0.02 * guc, 0.16 * guc, 0.34 * guc)))
        for i in range(6):
            for j in range(3):
                x, z = -0.62 + i * 0.248, -1.85 - j * 0.30
                S.add(BOX, TRS((x, -1.95, z), s=(0.17, 1.3, 0.20)), Mat(srgb((150, 154, 152)), 0.5, 0.4, emi=(1.0 * guc, 0.42 * guc, 0.10 * guc)))
        S.add(BOX, TRS((0, -1.55 + 2.0 * sm(cubuk), -1.72), s=(0.10, 1.5, 0.10)), Mat(srgb((40, 44, 50)), 0.5, 0.4))
        S.add(CYL, TRS((0, 0.55 + 2.0 * sm(cubuk), -1.72), s=(0.035, 2.8, 0.035)), CELIK)
    else:
        rng = np.random.default_rng(31)
        for i in range(12):
            S.add(BOX, TRS((rng.uniform(-1.1, 1.1), -2.95 + rng.uniform(0, 0.3), -1.75 - rng.uniform(0, 0.8)), rz(i) @ rx(i * 1.7), (0.17, rng.uniform(0.3, 0.8), 0.12)), Mat(srgb((96, 92, 88)), 0.7, 0.3))
    h = max(0.0, 13.0 * t - 4.9 * t * t)                                      # en cok 8.6 m
    Tm = TRS((0.35 * t, 2.6 + h, -2.6), rz(0.5 * t) @ rx(0.25 * t))
    if h > 0 or not p:
        S.add(BOX, Tm @ TRS((0, 0, 0), s=(1.25, 0.10, 1.25)), KIR)
        S.add(CYL, Tm @ TRS((0, 0.55, 0), s=(0.26, 1.0, 0.26)), CELIK)
        S.add(BOX, Tm @ TRS((0.42, 0.35, 0.1), s=(0.34, 0.5, 0.42)), Mat(srgb((70, 96, 116)), 0.6, 0.2))
        S.add(CYL, Tm @ TRS((-0.40, 0.45, 0.1), s=(0.13, 0.8, 0.13)), SARI)
    for s in (-1, 1):
        for z in (-3.6, -2.0):
            S.add(CYL, TRS((s * 1.75, 1.75, z), s=(0.05, 1.7, 0.05)), KOYU)
    for z in (-3.6, -2.0):
        S.add(BOX, TRS((0, 2.53, z), s=(3.6, 0.07, 0.10)), KOYU)
    if p:
        for i in range(70):
            v = np.array((rng.normal(0, 3.2), rng.uniform(8, 21), rng.normal(0, 2.4)))
            q = np.array((rng.uniform(-1, 1), 0.6, -2.2)) + v * t + np.array((0, -4.9 * t * t, 0))
            if q[1] < 0.05:
                continue
            w = rng.uniform(0.05, 0.26)
            S.add(BOX, TRS(tuple(q), rx(i + t * 4) @ ry(i), (w, w * 1.8, w * 0.4)), (CELIK, KIR, KOYU)[i % 3])
        H = 24 * (1 - math.exp(-t * 0.9))                                   # koyu gri sutun
        for i in range(210):
            f = rng.uniform()
            y = f * H
            r = (0.5 + 1.9 * f * min(1, t)) * rng.uniform(0, 1)
            a = rng.uniform(0, 2 * PI)
            g = rng.uniform(0.26, 0.46)
            S.particle((r * math.cos(a) + 0.3 * t * f, 0.4 + y, -2.2 + r * math.sin(a)), 0.9 + 1.7 * f * min(1.5, t) + 0.5 * rng.uniform(), (g, g, g * 1.02, 0.60 * min(1, t * 8)), kind=1, seed=i * 0.7, rot=i + t * 0.3)


def _m_rampa():
    """1x1x1 ucgen kesitli dolgu: x=0'da yukseklik 1, x=1'de 0."""
    A = [(0, 0), (1, 0), (0, 1)]
    o = []
    for z, nz in ((0.5, 1), (-0.5, -1)):
        for q in (A if nz > 0 else A[::-1]):
            o.append((q[0], q[1], z, 0, 0, nz))
    n = np.array((1, 1, 0)) / math.sqrt(2)
    for q in ((1, 0, .5), (1, 0, -.5), (0, 1, -.5), (1, 0, .5), (0, 1, -.5), (0, 1, .5)):
        o.append((*q, *n))
    return np.array(o, np.float32)


def karavan(S, T, u):
    """uzaktaki yonetim karavani, anten ve ucayak uzerinde kameralar."""
    S.add(("ub_kar", lambda: santral.m_chamfer_box(4.6, 2.2, 2.2, 0.18)), T @ TRS((0, 1.6, 0)), Mat(srgb((160, 166, 164)), 0.55, 0.3))
    S.add(BOX, T @ TRS((0, 1.05, 1.11), s=(4.5, 0.20, 0.02)), Mat(srgb((52, 92, 112)), 0.7))
    for x in (-1.4, 0.2):
        S.add(BOX, T @ TRS((x, 1.95, 1.11), s=(0.95, 0.62, 0.03)), Mat(srgb((150, 126, 84)), 0.5, emi=(0.30, 0.22, 0.10)))
    S.add(BOX, T @ TRS((1.6, 1.50, 1.11), s=(0.75, 1.75, 0.03)), KOYU)
    for x in (-1.2, 1.2):
        S.add(CYL, T @ TRS((x, 0.42, 0.95), rx(PI / 2), (0.42, 0.24, 0.42)), UD.LASTIK)
        S.add(CYL, T @ TRS((x, 0.42, 1.08), rx(PI / 2), (0.20, 0.03, 0.20)), CELIK)
    S.add(CYL, T @ TRS((-1.9, 4.0, -0.4), s=(0.03, 2.8, 0.03)), CELIK)
    for i, x in enumerate((3.6, 4.9)):
        for a in range(3):
            q = a * 2 * PI / 3 + 0.4
            S.add(CYL_LO, T @ align((x + 0.45 * math.cos(q), 0, 1.2 + 0.45 * math.sin(q)), (x, 1.35, 1.2), 0.025), KOYU)
        S.add(BOX, T @ TRS((x, 1.52, 1.2), s=(0.22, 0.30, 0.52)), SIYAH)
        S.add(CYL, T @ TRS((x, 1.52, 0.86), rx(PI / 2), (0.08, 0.20, 0.08)), CELIK)
        for d in (-0.13, 0.13):
            S.add(CYL, T @ TRS((x, 1.80, 1.2 + d), rz(PI / 2), (0.13, 0.05, 0.13)), KOYU)


def cakil(S, u, k):
    """ustten: cakil ortu yayilir (k), yaninda ayni olcekte futbol sahasi (105 x 68 m; 1 birim = 10 m)."""
    S.add(BOX, TRS((0, -0.1, 0), s=(160, 0.2, 160)), Mat(srgb((148, 128, 94)), 0.98, 0.0, pat="beton", scale=0.12))
    r = 5.0 * max(0.02, sm(k))                                                # pi*5^2 = 78 -> 7.800 m2
    S.add(CYL, TRS((-6.3, 0.02, 0), s=(r, 0.05, r)), Mat(srgb((150, 150, 148)), 0.98, 0.0, pat="beton", scale=3.0))
    S.add(CYL, TRS((-6.3, 0.10, 0), s=(0.22, 0.2, 0.22)), KOYU)
    S.add(BOX, TRS((6.3, 0.02, 0), s=(10.5, 0.05, 6.8)), Mat(srgb((66, 104, 58)), 0.98, 0.0, pat="cim", scale=1.0))
    B = Mat(srgb((206, 208, 200)), 0.9, cast=False)
    for x in (-5.0, 0, 5.0):
        S.add(BOX, TRS((6.3 + x, 0.05, 0), s=(0.05, 0.012, 6.4)), B)
    for z in (-3.2, 3.2):
        S.add(BOX, TRS((6.3, 0.05, z), s=(10.0, 0.012, 0.05)), B)
    S.add(("ub_orta", lambda: m_torus(0.915, 0.025, 48, 6)), TRS((6.3, 0.05, 0)), B)
    for s in (-1, 1):
        for a in (-2.0, 2.0):
            S.add(BOX, TRS((6.3 + s * 4.2, 0.05, a), s=(1.65, 0.012, 0.05)), B)
        S.add(BOX, TRS((6.3 + s * 3.38, 0.05, 0), s=(0.05, 0.012, 4.0)), B)


# ================================================================= KARSILASTIRMA, SEYRELTME, AMPULLER
def sandiklar(S, u, k):
    """onde tek sandik; arkada ufka uzanan sandik tarlasi (k 0..1 belirir)."""
    zemin(S, (92, 98, 102), 300, 0.12)
    m = Mat(srgb((150, 112, 66)), 0.9, 0.0, pat="ahsap", scale=2.0)
    def bir(x, z, s=1.0):
        S.add(("ub_san", lambda: santral.m_chamfer_box(0.8, 0.6, 0.8, 0.03)), TRS((x, 0.3 * s, z), s=(s, s, s)), m)
    bir(-3.4, 2.2)
    S.add(CYL, TRS((-3.4, 0.01, 2.2), s=(0.95, 0.02, 0.95)), UD.KEMER)
    if k > 0.01:
        n = int(26 * sm(k)) + 1
        S.add(("ub_tarla", lambda: _m_tarla()), TRS((3.0, 0, -1.0 - 0.0), s=(1, max(0.02, sm(k)), 1)), m)
    _isik(S)


def _m_tarla():
    b = santral.m_chamfer_box(0.8, 0.6, 0.8, 0.03)
    L = []
    for i in range(34):
        for j in range(46):
            for h in range(3):
                q = b.copy()
                q[:, 0] += i * 0.95
                q[:, 1] += 0.3 + h * 0.62
                q[:, 2] -= j * 0.95
                L.append(q)
    return np.concatenate(L).astype(np.float32)


def iki_kap(S, u, k):
    """koyu turuncu surahi mavi kaba bosalir; kaptaki renk acilir."""
    S.add(BOX, TRS((0, -0.02, 0), s=(2.4, 0.04, 1.4)), Mat(srgb((104, 78, 56)), 0.88, 0.0, pat="ahsap", scale=3.0))
    q = sm(k)
    c0, c1 = np.array(srgb((70, 130, 160))), np.array(srgb((196, 150, 96)))
    c = tuple(c0 * (1 - q) + c1 * q)
    S.add(CYL, TRS((0.12, 0.13, 0), s=(0.15, 0.26, 0.15)), Mat(srgb((160, 180, 188)), 0.10, 0.0, alpha=0.18))
    S.add(CYL, TRS((0.12, 0.065 + 0.02 * q, 0), s=(0.143, 0.11 + 0.04 * q, 0.143)), Mat(c, 0.3, alpha=0.82))
    for y in (0.004, 0.258):
        S.add(("ub_hl", lambda: m_torus(0.15, 0.005, 56, 10)), TRS((0.12, y, 0)), Mat(srgb((170, 188, 194)), 0.2, alpha=0.6))
    a = 1.15 * sm(k * 5) * (1 - 0.0 * q)
    T = TRS((-0.105, 0.352, 0), rz(-a)) @ TRS((-0.05, -0.06, 0))
    S.add(CYL, T, CELIK) if False else None
    S.add(CYL, T @ TRS((0, 0, 0), s=(0.052, 0.14, 0.052)), Mat(srgb((160, 180, 188)), 0.10, 0.0, alpha=0.22))
    d = 0.10 * (1 - 0.8 * q)
    S.add(CYL, T @ TRS((0, -0.066 + d / 2, 0), s=(0.048, d, 0.048)), Mat(srgb((214, 104, 24)), 0.3, emi=(0.20, 0.07, 0.01)))
    if 0.10 < k < 0.97:
        for i in range(26):
            f = ((u * 2.2 + i / 26) % 1)
            x0 = -0.075 + 0.10 * f
            S.add(SPH_LO, TRS((x0, 0.385 - 0.24 * f * f - 0.02 * f, 0), s=(0.009, 0.016, 0.009)), Mat(srgb((214, 104, 24)), 0.3, emi=(0.20, 0.07, 0.01)))


def kiliflar(S, u, k):
    """bos koni kiliflar sirayla kutulara iner."""
    zemin(S)
    for i in range(5):
        for j in range(3):
            x, z = -3.6 + i * 1.8, -2.6 + j * 1.9
            q = sm(k * 6 - (i + 2 - j) * 0.8)
            S.add(("ub_kutu", lambda: _m_acik_kutu()), TRS((x, 0, z), s=(1.2, 0.8, 1.2)), Mat(srgb((92, 104, 88)), 0.85))
            S.add(("ub_koni", lambda: m_lathe([(0.0, 1.5), (0.06, 1.44), (0.40, 0.10), (0.42, 0.0), (0.37, 0.0), (0.34, 0.10), (0.04, 1.36)], 40)), TRS((x, 0.06 + 1.6 * (1 - q), z)), Mat(srgb((132, 138, 140)), 0.5, 0.4))
    _isik(S)


def _m_acik_kutu():
    L = []
    for (x, y, z, a, b, c) in ((0, 0.03, 0, 1, 0.06, 1), (-0.47, 0.5, 0, 0.06, 1, 1), (0.47, 0.5, 0, 0.06, 1, 1), (0, 0.5, -0.47, 1, 1, 0.06), (0, 0.5, 0.47, 1, 1, 0.06)):
        q = m_box().copy()
        q[:, 0] = q[:, 0] * a + x
        q[:, 1] = q[:, 1] * b + y
        q[:, 2] = q[:, 2] * c + z
        L.append(q)
    return np.concatenate(L)


def ampul(S, T, yan, turuncu=False):
    c = (1.0, 0.50, 0.14) if turuncu else (1.0, 0.86, 0.60)
    S.add(("ub_amp", lambda: m_lathe([(0.0, 0.0), (0.10, 0.02), (0.18, 0.10), (0.20, 0.20), (0.17, 0.30), (0.09, 0.42), (0.075, 0.50)], 36)), T @ TRS((0, -0.5, 0)), Mat(srgb((190, 184, 170)), 0.35, emi=tuple(0.62 * yan * x for x in c)))
    S.add(CYL, T @ TRS((0, 0.06, 0), s=(0.082, 0.14, 0.082)), CELIK)
    S.add(CYL_LO, T @ TRS((0, 1.6, 0), s=(0.010, 3.0, 0.010)), SIYAH)


def ampuller(S, u, k):
    """on ampul; k ilerledikce yanar, biri turuncu."""
    zemin(S, (70, 74, 82))
    for i in range(10):
        x, z = -3.6 + (i % 5) * 1.8, -0.9 + (i // 5) * 1.5
        on = sm(k * 12 - i)
        y = 2.25 - 0.45 * (i // 5) + 0.02 * math.sin(u * 1.3 + i)
        ampul(S, TRS((x, y, z), s=(1.5, 1.5, 1.5)), on, i == 7)
        if on > 0.02:
            S.light((x, y - 0.5, z + 0.3), 3.2, (1.0, 0.52, 0.18) if i == 7 else (1.0, 0.86, 0.62), 0.40 * on)


def pencere(S, u):
    """evin ici: genis pencere, masa, perde; disarida tarla ve uzakta sogutma kulesi (dis sahne ayri eklenir)."""
    D = Mat(srgb((168, 158, 140)), 0.95)
    S.add(BOX, TRS((-3.1, 1.4, 0), s=(3.4, 3.4, 0.16)), D)
    S.add(BOX, TRS((3.1, 1.4, 0), s=(3.4, 3.4, 0.16)), D)
    S.add(BOX, TRS((0, 2.75, 0), s=(3.0, 0.7, 0.16)), D)
    S.add(BOX, TRS((0, 0.30, 0), s=(3.0, 1.2, 0.16)), D)
    for x in (-1.40, 0, 1.40):
        S.add(BOX, TRS((x, 1.65, 0), s=(0.07, 1.55, 0.10)), KREM)
    for y in (0.93, 2.38):
        S.add(BOX, TRS((0, y, 0), s=(2.87, 0.07, 0.12)), KREM)
    S.add(BOX, TRS((0, 0.88, 0.20), s=(3.2, 0.05, 0.42)), AH)
    for s in (-1, 1):
        S.add(("ub_perde", lambda: _m_perde()), TRS((s * 1.75, 0.55, 0.22), s=(0.75, 2.1, 1)), Mat(srgb((150, 106, 78)), 0.95, 0.0, pat="kagit", scale=5.0))
    S.add(CYL, TRS((0, 2.72, 0.24), rz(PI / 2), (0.022, 4.6, 0.022)), AH)
    S.add(CYL, TRS((-0.95, 0.99, 0.22), s=(0.10, 0.17, 0.10)), Mat(srgb((156, 86, 58)), 0.9))
    for i in range(16):
        a = i * 2.4
        S.add(SPH_LO, TRS((-0.95 + 0.10 * math.cos(a), 1.13 + 0.013 * i, 0.22 + 0.10 * math.sin(a)), ry(-a) @ rz(0.7), (0.11, 0.018, 0.04)), Mat(srgb((66, 112, 58)), 0.8))
    S.add(CYL, TRS((0.75, 0.955, 0.24), s=(0.045, 0.10, 0.045)), Mat(srgb((86, 116, 134)), 0.6))


def _m_perde(n=60):
    o = []
    for i in range(n):
        a, b = i / n - 0.5, (i + 1) / n - 0.5
        za, zb = 0.045 * math.sin(a * 44), 0.045 * math.sin(b * 44)
        t = np.array((zb - za, 0, -(b - a) * 0.75))
        nr = -t / np.linalg.norm(t) if t[2] < 0 else t / np.linalg.norm(t)
        nr = np.array((-(zb - za), 0, (b - a) * 0.75))
        nr /= np.linalg.norm(nr)
        for q in ((a, 0, za), (b, 0, zb), (b, 1, zb), (a, 0, za), (b, 1, zb), (a, 1, za)):
            o.append((*q, *nr))
    return np.array(o, np.float32)


def yayilim(S, u, k):
    """masa haritasi: kucuk hasarli bina; benekler ruzgarla sinir cizgilerini asarak yayilir (k 0..1). Ulke bicimleri uydurmadir."""
    S.add(BOX, TRS((0, -0.30, 0), s=(60, 0.2, 60)), Mat(srgb((70, 74, 80)), 0.95))
    S.add(("ub_har", lambda: santral.m_chamfer_box(13.0, 0.3, 7.6, 0.08)), TRS((0, -0.05, 0)), Mat(srgb((124, 138, 104)), 0.98, 0.0, pat="beton", scale=0.8))
    L = Mat(srgb((226, 222, 204)), 0.9, cast=False)
    for q, (a, b) in enumerate((((-1.6, -3.7), (-0.6, 3.7)), ((2.4, -3.7), (1.7, 3.7)), ((-1.3, 0.9), (2.0, -0.4)), ((2.1, 0.6), (6.4, 1.3)))):
        rng = np.random.default_rng(70 + q)
        n = 16
        t = np.linspace(0, 1, n + 1)
        w = np.convolve(rng.normal(0, 0.30, n + 5), np.ones(5) / 5, "valid")
        P = [(a[0] + (b[0] - a[0]) * i + (w[j] if abs(b[1] - a[1]) > 4 else 0), 0.115, a[1] + (b[1] - a[1]) * i + (0 if abs(b[1] - a[1]) > 4 else w[j])) for j, i in enumerate(t)]
        for c, d in zip(P[:-1], P[1:]):
            S.add(CYL_LO, align(c, d, 0.022), L)
    x0, z0 = -4.6, 0.9
    S.add(BOX, TRS((x0, 0.27, z0), s=(0.42, 0.34, 0.34)), Mat(srgb((176, 176, 168)), 0.9))
    S.add(BOX, TRS((x0 + 0.12, 0.45, z0), rz(0.5), (0.20, 0.03, 0.30)), KOYU)
    S.add(CYL, TRS((x0 - 0.34, 0.40, z0), s=(0.035, 0.62, 0.035)), Mat(srgb((178, 70, 58)), 0.8))
    rng = np.random.default_rng(16)
    for i in range(620):
        f = rng.uniform() ** 0.8
        a = clamp((k * 1.25 - f) * 5)
        x, z = x0 + 0.3 + f * 10.3, z0 - 1.6 * f + rng.normal(0, 0.12 + 1.15 * f)
        if a <= 0.01 or abs(z) > 3.6 or x > 6.3:
            continue
        S.add(BOX, TRS((x, 0.112 + 0.25 * (1 - a), z), ry(i), (0.075 * a, 0.02, 0.075 * a)), Mat(srgb((222, 120, 34)), 0.7, emi=(0.38, 0.15, 0.02)))
    _isik(S)
