"""Bolum 19 modelleri (Akkuyu): koy ve yukselen dort unite, muhurlu belge, firin, takvim rayi, karo cizelgesi, cift kabuklu bina
kesiti (dogal dolasim, tanklar, kor tutucu), iki devre, on lamba, davul ve ev, sarsma tablasi, kuru saha, fis, termosifon,
iki yol, karne. Genel ve logosuz (2026-12-26)."""
import math
import numpy as np
from gercekci import *
import santral, yakit, turler as TU, yakit_yolu as YY, uc_cer as UC, uc_ders as UD, uc_olc as UO, uc_bom as UB, uc_atk as UA

E = np.eye(4)
PI = math.pi
clamp, sm = UC.clamp, UC.sm
AH, CELIK, KOYU, SIYAH, KIR = UC.AHSAP, UC.CELIK, UC.KOYU, UC.SIYAH, UA.KIR
KREM, KAGIT, MURE, TUR, GRI, MAVI = UO.KREM, UD.KAGIT, UD.MURE, UB.TUR, UB.GRI, UA.MAVI
CIM, TOPR = UA.CIM, UA.TOPR
BET = Mat(srgb((158, 158, 154)), 0.95, 0.0, pat="beton", scale=0.35)
SARI = Mat(srgb((214, 150, 40)), 0.6)
KIZIL = Mat(srgb((176, 66, 40)), 0.7)
YESIL = Mat(srgb((88, 140, 84)), 0.6)
zemin, _isik, _insan = UB.zemin, UB._isik, UB._insan
SICAK = Mat(srgb((232, 116, 48)), 0.45, emi=(0.75, 0.26, 0.05))
SOGUK = Mat(srgb((86, 178, 214)), 0.4, emi=(0.03, 0.12, 0.17))


def _yol(P, f):
    """kirik cizgi uzerinde f (0..1) konumu."""
    P = [np.asarray(p, float) for p in P]
    L = [np.linalg.norm(b - a) for a, b in zip(P[:-1], P[1:])]
    s = (f % 1.0) * sum(L)
    for a, b, l in zip(P[:-1], P[1:], L):
        if s <= l:
            return a + (b - a) * (s / max(l, 1e-6))
        s -= l
    return P[-1]


def _boru(S, P, r, m):
    for a, b in zip(P[:-1], P[1:]):
        S.add(CYL, align(a, b, r), m)
    for p in P[1:-1]:
        S.add(SPH, TRS(p, s=r), m)


# ================================================================= KOY
def koy(S, u, k=(0, 0, 0, 0), vinc=True):
    """Akdeniz kiyisinda genel bir koy; k: dort unitenin yukselme orani (0..1)."""
    def f(X, Z):
        kx = np.clip((np.abs(X) - 215) / 160, 0, 1)
        d = np.clip((-Z - 150) / 420, 0, 1)
        return 2.0 + 95 * d * (0.7 + 0.3 * np.sin(X * 0.011 + 1)) + 60 * kx * kx * (0.75 + 0.25 * np.sin(Z * 0.02)) + 8 * np.clip(d * 3 + kx * 2, 0, 1) * np.sin(X * 0.05) * np.sin(Z * 0.043)
    S.add(("ue_koy", lambda: UC.m_yuzey(np.linspace(-700, 700, 260), np.linspace(-800, 24, 190), f)), E, Mat(srgb((98, 104, 66)), 0.98, 0.0, pat="toprak", scale=0.05))
    S.add(BOX, TRS((0, -1.0, 1500), s=(9000, 2.0, 3000)), Mat(srgb((36, 92, 118)), 0.16, 0.0))
    S.add(BOX, TRS((0, -0.4, 26), s=(1400, 3.4, 9)), Mat(srgb((170, 158, 132)), 0.95, 0.0, pat="toprak", scale=0.1))
    rng = np.random.default_rng(17)
    for i in range(210):
        x, z = rng.uniform(-420, 420), rng.uniform(-420, -20)
        if abs(x) < 215 and z > -160:
            continue
        UC.agac2(S, x, float(f(np.array(x), np.array(z))), z, rng.uniform(7, 13), 0 if i % 3 else 1, 1)
    if max(k) > 0:
        S.add(BOX, TRS((0, 1.7, -64), s=(420, 1.0, 150)), BET)
    for i in range(4):
        q = clamp(k[i])
        x = -150 + i * 100
        if q <= 0.01:
            continue
        if q < 0.7:
            S.add(("ue_halka", lambda: yakit.m_arc_tube(21, 19.6, 0, 2 * PI, 96)), TRS((x, 2 + 24 * q / 0.7, -90), s=(1, 48 * q / 0.7, 1)), BET)
        else:
            santral.containment_pwr(S, TRS((x, 2, -90)))
        h = 24 * clamp(q * 1.3)
        santral.building(S, TRS((x + 4, 2, -36)), 58, max(h, 1.0), 30)
        if vinc and q < 0.995:
            S.add(BOX, TRS((x + 34, 42, -96), s=(2.4, 80, 2.4)), SARI)
            T = TRS((x + 34, 82, -96), ry(0.5 + 0.5 * math.sin(u * 0.22 + i)))
            S.add(BOX, T @ TRS((-20, 1, 0), s=(66, 2, 2)), SARI)
            S.add(BOX, T @ TRS((14, -2, 0), s=(6, 4, 3)), BET)
            S.add(CYL_LO, T @ TRS((-40, -10, 0), s=(0.2, 20, 0.2)), KOYU)


def belge(S, u, k=1.0, cekmece=False):
    """masada muhurlu belge; k: kagidin inmesi / cekmeceden cikmasi."""
    S.add(BOX, TRS((0, -0.04, 0), s=(5.0, 0.08, 3.0)), Mat(srgb((104, 78, 56)), 0.88, 0.0, pat="ahsap", scale=1.6))
    y = 0.012 + 0.9 * (1 - sm(k))
    T = TRS((0, y, 0), ry(0.08 + 0.5 * (1 - sm(k))) @ rx(0.35 * (1 - sm(k))))
    S.add(BOX, T, KAGIT) if False else S.add(BOX, T @ TRS((0, 0, 0), s=(1.05, 0.008, 1.42)), Mat(srgb((214, 200, 168)), 0.9, 0.0, pat="kagit", scale=1.0))
    S.add(BOX, T @ TRS((0, 0.006, -0.52), s=(0.60, 0.004, 0.06)), MURE)
    for i in range(9):
        S.add(BOX, T @ TRS((-0.02 * (i % 3), 0.006, -0.36 + i * 0.075), s=(0.82 - 0.11 * ((i * 7) % 3), 0.004, 0.018)), MURE)
    S.add(CYL, T @ TRS((0.30, 0.018, 0.50), s=(0.125, 0.03, 0.125)), KIZIL)
    S.add(("ue_muh", lambda: m_torus(0.095, 0.012, 40, 8)), T @ TRS((0.30, 0.034, 0.50)), KIZIL)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((0.30 + s * 0.05, 0.004, 0.64), ry(s * 0.25), (0.05, 0.006, 0.2)), KIZIL)
    S.add(CYL, TRS((0.95, 0.05, 0.1), rz(PI / 2) @ rx(0.5), (0.022, 0.6, 0.022)), KOYU)
    S.light((0.8, 1.6, 1.0), 4.0, (1.0, 0.90, 0.74), 0.9)


# ================================================================= SORULAR
def sorular(S, u, k):
    """dort kaide: reaktor kabi, sallanan ev, fis, atik varili; k 0..4 sirayla belirir."""
    zemin(S)
    for i in range(4):
        q = sm(clamp(k - i))
        x = -4.2 + i * 2.8
        S.add(CYL, TRS((x, 0.25, 0), s=(1.05, 0.5, 1.05)), KIR)
        if q < 0.02:
            continue
        T = TRS((x, 0.5 + 1.2 * (1 - q), 0), s=q)
        if i == 0:
            yakit.vessel(S, T @ TRS((0, 0.42, 0), s=0.155), cut=1.0, nozul_kes=True)
            for a, b in ((-0.12, 0.0), (0.0, 0.0), (0.12, 0.0), (-0.06, -0.1), (0.06, -0.1)):
                S.add(BOX, T @ TRS((a, 0.85, b), s=(0.09, 0.7, 0.09)), SICAK)
        elif i == 1:
            ev(S, T @ TRS((0.05 * math.sin(u * 17), 0, 0), rz(0.03 * math.sin(u * 17)), 0.62))
        elif i == 2:
            fis_(S, T @ TRS((0, 0.75, 0), s=0.9), 0.35 + 0.1 * math.sin(u * 1.5))
        else:
            S.add(CYL, T @ TRS((0, 0.62, 0), s=(0.45, 1.2, 0.45)), SARI)
            for y in (0.05, 0.42, 0.82, 1.2):
                S.add(("ue_vh", lambda: m_torus(0.45, 0.03, 48, 8)), T @ TRS((0, y, 0)), KOYU)
    _isik(S)


def ev(S, T, isik=1.0):
    S.add(BOX, T @ TRS((0, 0.75, 0), s=(1.7, 1.5, 1.4)), KREM)
    S.add(("ue_cati", _m_cati), T @ TRS((0, 1.5, 0)), KIZIL)
    S.add(BOX, T @ TRS((0, 0.45, 0.705), s=(0.36, 0.9, 0.03)), AH)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((s * 0.55, 0.9, 0.705), s=(0.36, 0.40, 0.03)), Mat(srgb((214, 170, 90)), 0.4, emi=(0.6 * isik, 0.42 * isik, 0.16 * isik)))


def _m_cati():
    a, b, h = 1.0, 0.85, 0.75
    v = [(-a, 0, b), (a, 0, b), (a, h, 0), (-a, h, 0), (-a, 0, -b), (a, 0, -b)]
    o = []
    def dort(p, q, r, s):
        n = np.cross(np.subtract(q, p), np.subtract(r, p)); n = n / np.linalg.norm(n)
        for w in (p, q, r, p, r, s):
            o.append((*w, *n))
    dort(v[0], v[1], v[2], v[3]); dort(v[5], v[4], v[3], v[2]); dort(v[4], v[5], v[1], v[0])
    for tri in ((v[4], v[0], v[3]), (v[1], v[5], v[2])):
        n = np.cross(np.subtract(tri[1], tri[0]), np.subtract(tri[2], tri[0])); n = n / np.linalg.norm(n)
        for w in tri:
            o.append((*w, *n))
    return np.array(o, np.float32)


def fis_(S, T, acik):
    """yatay fis (solda) ve priz kutusu (sagda); acik: aralik."""
    S.add(BOX, T @ TRS((0.62, 0, 0), s=(0.36, 0.9, 0.8)), KREM)
    S.add(CYL, T @ TRS((0.43, 0, 0), rz(PI / 2), (0.30, 0.04, 0.30)), GRI)
    for s in (-1, 1):
        S.add(CYL, T @ TRS((0.40, 0, s * 0.12), rz(PI / 2), (0.05, 0.04, 0.05)), SIYAH)
    F = T @ TRS((-acik, 0, 0))
    S.add(CYL, F @ TRS((0.08, 0, 0), rz(PI / 2), (0.27, 0.40, 0.27)), KOYU)
    S.add(CYL, F @ TRS((-0.22, 0, 0), rz(PI / 2), (0.15, 0.24, 0.15)), KOYU)
    for s in (-1, 1):
        S.add(CYL, F @ TRS((0.40, 0, s * 0.12), rz(PI / 2), (0.035, 0.26, 0.035)), CELIK)
    S.add(CYL, F @ TRS((-0.95, 0, 0), rz(PI / 2), (0.05, 1.3, 0.05)), KOYU)


def fis(S, u, k):
    """fis prizden cekilir (k), ustteki lamba soner."""
    zemin(S)
    S.add(BOX, TRS((0, 0.35, 0), s=(3.4, 0.7, 1.4)), KIR)
    fis_(S, TRS((0, 1.25, 0)), 0.02 + 0.85 * sm(k))
    _amp(S, TRS((0.1, 3.3, 0), s=1.6), 1.0 if k < 0.35 else 0.02)
    S.light((0.1, 2.6, 0.8), 4.0, (1.0, 0.86, 0.6), 1.2 if k < 0.35 else 0.15)
    _isik(S)


def _amp(S, T, yan):
    S.add(("ub_amp", lambda: m_lathe([(0.0, 0.0), (0.10, 0.02), (0.18, 0.10), (0.20, 0.20), (0.17, 0.30), (0.09, 0.42), (0.075, 0.50)], 36)), T @ TRS((0, -0.5, 0)),
          Mat(srgb((190, 150, 90)), 0.35, emi=(0.62 * yan, 0.44 * yan, 0.20 * yan)) if yan > 0.1 else Mat(srgb((74, 80, 88)), 0.3))
    S.add(CYL, T @ TRS((0, 0.06, 0), s=(0.082, 0.14, 0.082)), CELIK)
    S.add(CYL_LO, T @ TRS((0, 1.6, 0), s=(0.010, 3.0, 0.010)), SIYAH)


# ================================================================= PROJE
def firin(S, u, k, ekmek=0.0):
    """bos arsaya kurulan firin: duvarlar yukselir, baca tuter, tezgaha ekmek gelir."""
    S.add(BOX, TRS((0, -0.1, 0), s=(400, 0.2, 400)), CIM)
    S.add(BOX, TRS((0, 0.02, 0), s=(9, 0.08, 7)), TOPR)
    for x in (-4.4, 4.4):
        for z in (-3.4, 3.4):
            S.add(CYL, TRS((x, 0.5, z), s=(0.07, 1.0, 0.07)), AH)
    q = sm(k)
    if q > 0.02:
        S.add(BOX, TRS((0, 1.3 * q, -0.8), s=(5.2, 2.6 * q, 3.4)), KREM)
        if q > 0.6:
            g = sm((q - 0.6) / 0.4)
            S.add(("ue_cati", _m_cati), TRS((0, 2.6 * q, -0.8), s=(2.9, 1.7 * g, 2.3)), KIZIL)
            S.add(BOX, TRS((1.6, 2.6 + 1.0 * g, -1.4), s=(0.6, 2.4 * g, 0.6)), Mat(srgb((132, 84, 66)), 0.95))
            S.add(BOX, TRS((-1.2, 1.15, 0.92), s=(1.5, 1.1, 0.05)), Mat(srgb((230, 130, 50)), 0.6, emi=(1.0 * g, 0.42 * g, 0.10 * g)))
            S.add(BOX, TRS((1.3, 0.95, 0.92), s=(0.9, 1.9, 0.05)), AH)
            S.add(BOX, TRS((-1.2, 0.45, 1.5), s=(2.4, 0.9, 0.7)), AH)
            rng = np.random.default_rng(3)
            for i in range(26):
                f = (u * 0.14 + rng.uniform()) % 1
                S.particle((1.6 + rng.normal(0, 0.12 + 0.4 * f) + 0.8 * f, 5.0 + 2.6 * f, -1.4), 0.5 + 0.9 * f, (0.72, 0.72, 0.72, 0.13 * (1 - f) * g), kind=1, seed=i * 0.7, rot=i)
    for i in range(6):
        g = clamp(ekmek * 6 - i)
        if g > 0.02:
            S.add(SPH, TRS((-2.1 + i * 0.36, 0.98, 1.5), ry(0.3), (0.16 * g, 0.12 * g, 0.26 * g)), Mat(srgb((190, 122, 60)), 0.85))
    _insan2(S, 3.4, 2.2, MAVI, 1.9)
    _insan2(S, -2.9, -0.0 + 2.2, KIZIL, 1.9)
    for i in range(30):
        UC.agac2(S, -46 + i * 3.2, 0, -24 - 5 * math.sin(i * 2.1), 6 + 2 * math.sin(i * 1.3), i % 3, 1)


def _insan2(S, x, z, m, s):
    S.add(("ub_piyon", lambda: m_lathe([(0.0, 0.0), (0.17, 0.0), (0.15, 0.10), (0.10, 0.45), (0.12, 0.62), (0.05, 0.72), (0.0, 0.73)], 20)), TRS((x, 0.05, z), s=s), m)
    S.add(SPH_LO, TRS((x, 0.05 + 0.84 * s, z), s=0.115 * s), m)


def takvim(S, u, x):
    """raylı takvim: 2024, 2025, 2026 kaideleri; bayrak x (0..2) konumuna kayar."""
    zemin(S)
    S.add(BOX, TRS((0, 0.62, 0), s=(9.4, 0.10, 0.34)), CELIK)
    for i in range(3):
        S.add(BOX, TRS((-3.4 + i * 3.4, 0.30, 0), s=(1.5, 0.6, 1.2)), KIR if i < 2 else MAVI)
        if x > i + 0.5:
            for s in (-1, 1):
                S.add(BOX, TRS((-3.4 + i * 3.4, 1.15, 0), rz(s * PI / 4), (0.11, 0.9, 0.08)), KIZIL)
    X = -3.4 + 3.4 * x
    S.add(BOX, TRS((X, 0.74, 0), s=(0.8, 0.16, 0.6)), SARI)
    S.add(CYL, TRS((X, 1.9, 0), s=(0.05, 2.4, 0.05)), KREM)
    S.add(BOX, TRS((X + 0.65, 2.75, 0), s=(1.25, 0.72, 0.04)), TUR)
    _isik(S)


def karolar(S, u, nx, ny, renk, k=1.0, a=0.42):
    """nx x ny dik karo cizelgesi; renk: karo basina mat listesi (sag ust kosede biter); k ile sirayla dolar."""
    zemin(S)
    W, H = nx * a, ny * a
    S.add(BOX, TRS((0, 0.35 + H / 2, -0.10), s=(W + 0.25, H + 0.25, 0.10)), KOYU)
    n = nx * ny
    for m in range(n):
        i, j = m % nx, m // nx
        r = renk[m] if m < len(renk) else None
        x, y = -W / 2 + (i + 0.5) * a, 0.35 + H - (j + 0.5) * a
        q = clamp(k * n - m)
        if r is None or q < 0.02:
            S.add(BOX, TRS((x, y, -0.04), s=(a * 0.86, a * 0.86, 0.03)), Mat(srgb((60, 68, 76)), 0.8))
        else:
            S.add(BOX, TRS((x, y, 0.01), s=(a * 0.86 * q, a * 0.86 * q, 0.12)), r)
    _isik(S)


# ================================================================= BINA KESITI
def kesit(S, u, elek=1.0, dogal=0.0, tank=0.0, erime=0.0, akis=1.0, kor=1.0, hl=0.0, faz=None):
    """cift kabuklu bina yarim kesiti (sadelestirilmis, 1 birim = ~3,5 m): kap, buhar ureteci, ana pompa, dis hava esanjoru, su tanki, kor tutucu."""
    zemin(S, (78, 84, 90))
    dis = [(6.2, 0.0), (6.2, 9.2)] + [(6.2 * math.cos(a), 9.2 + 5.2 * math.sin(a)) for a in np.linspace(0.05, PI / 2 - 0.02, 18)]
    ic_ = [(5.4, 0.0), (5.4, 9.0)] + [(5.4 * math.cos(a), 9.0 + 4.5 * math.sin(a)) for a in np.linspace(0.05, PI / 2 - 0.02, 18)]
    S.add(("ue_dis", lambda: TU.m_kabuk(dis, 0.36, PI, 2 * PI, 72)), E, BET)
    S.add(("ue_ic", lambda: TU.m_kabuk(ic_, 0.22, PI, 2 * PI, 72)), E, Mat(srgb((132, 136, 138)), 0.8, 0.1))
    S.add(("ue_dose", lambda: yakit.m_arc_tube(5.3, 1.75, PI, 2 * PI, 72)), TRS((0, 3.1, 0), s=(1, 0.35, 1)), BET)
    S.add(("ue_kuyu", lambda: yakit.m_arc_tube(2.05, 1.7, PI, 2 * PI, 72)), TRS((0, 3.2, 0), s=(1, 4.6, 1)), BET)
    # kap
    s = 0.42
    K = TRS((0, 3.6, 0), s=s)
    yakit.vessel(S, K, cut=1.0, nozul_kes=True)
    yan = 0.35 + 0.65 * kor
    for i in range(5):
        for j in range(2):
            y = 5.0 - 1.75 * sm(clamp(erime * 2.2 - 0.12 * ((i * 3 + j) % 5))) * (1 if erime > 0 else 0)
            h = 1.5 * (1 - 0.97 * sm(clamp(erime * 1.5)))
            S.add(BOX, TRS((-0.56 + i * 0.28, y, -0.12 - j * 0.28), s=(0.22, max(h, 0.05), 0.22)), Mat(srgb((214, 104, 48)), 0.6, emi=(0.95 * yan, 0.30 * yan, 0.05 * yan)))
    S.light((0, 5.0, 1.4), 3.4, (1.0, 0.5, 0.2), 0.9 * yan)
    # buhar ureteci + borular
    S.add(("ue_bu", lambda: m_lathe([(0.0, -1.3), (0.5, -1.2), (0.72, -0.8), (0.72, 1.0), (0.95, 1.4), (0.95, 2.3), (0.6, 2.7), (0.0, 2.8)], 48)), TRS((3.35, 6.6, -1.2)), CELIK)
    A = [(0.95, 6.75, -0.5), (2.0, 6.75, -0.8), (3.2, 5.6, -0.5)]
    B = [(3.0, 5.2, -0.5), (2.2, 4.3, -0.5), (1.4, 5.9, -0.45), (0.95, 5.9, -0.45)]
    _boru(S, A, 0.17, Mat(srgb((176, 92, 60)), 0.45, 0.6)); _boru(S, B, 0.17, Mat(srgb((84, 120, 150)), 0.45, 0.6))
    S.add(CYL, TRS((2.2, 4.55, -0.5), s=(0.36, 0.7, 0.36)), Mat(srgb((92, 132, 96)), 0.5, emi=(0.05 * elek, 0.45 * elek, 0.08 * elek)) if elek > 0.05 else KOYU)
    rng = np.random.default_rng(5)
    faz = u * (0.30 * elek + 0.10 * dogal) * akis if faz is None else faz
    for i in range(16):
        S.add(SPH_LO, TRS(tuple(_yol(A, faz + i / 16) + np.array((0, 0, 0.18))), s=0.075), SICAK)
        S.add(SPH_LO, TRS(tuple(_yol(B, faz + i / 16) + np.array((0, 0, 0.18))), s=0.075), SOGUK)
    # dogal dolasim: buhar yukari, disaridaki hava esanjorunde yogusur, su geri iner
    if dogal > 0.02:
        P1 = [(3.5, 9.4, -0.8), (3.5, 10.6, -0.4), (6.9, 10.6, 0.1), (6.9, 11.6, 0.3)]
        P2 = [(7.7, 10.2, 0.4), (7.7, 8.6, 0.3), (4.4, 8.6, -0.1), (4.2, 7.0, -0.5)]
        cm = Mat(srgb((150, 156, 160)), 0.5, 0.4)
        _boru(S, P1, 0.13, cm); _boru(S, P2, 0.13, cm)
        S.add(BOX, TRS((7.4, 11.0, 0.2), s=(1.7, 1.5, 0.8)), Mat(srgb((104, 112, 118)), 0.6, 0.3))
        for i in range(8):
            S.add(BOX, TRS((6.72 + i * 0.2, 11.0, 0.64), s=(0.06, 1.35, 0.08)), CELIK)
        for i in range(12):
            S.add(SPH_LO, TRS(tuple(_yol(P1, u * 0.16 + i / 12) + np.array((0, 0, 0.16))), s=0.08 * dogal), SICAK)
            S.add(SPH_LO, TRS(tuple(_yol(P2, u * 0.16 + i / 12) + np.array((0, 0, 0.16))), s=0.08 * dogal), SOGUK)
        for i in range(26):
            f = (u * 0.28 + rng.uniform()) % 1
            x = 6.7 + 1.4 * rng.uniform()
            S.add(CYL_LO, TRS((x, 11.9 + 1.9 * f, 0.3), s=(0.025, 0.32, 0.025)), Mat(srgb((236, 170, 90)), 0.5, emi=(0.7 * (1 - f) * dogal, 0.34 * (1 - f) * dogal, 0.08 * dogal)))
    # basincli su tanki
    dol = 1 - 0.75 * sm(tank)
    S.add(("ue_tk", lambda: TU.m_kabuk([(0.05, 0.0), (0.62, 0.15), (0.62, 1.9), (0.05, 2.05)], 0.06, PI, 2 * PI, 40)), TRS((-3.5, 7.0, -0.4)), CELIK)
    S.add(CYL, TRS((-3.5, 7.15 + 0.85 * dol, -0.5), s=(0.54, 1.7 * dol, 0.40)), SOGUK)
    C = [(-3.5, 7.0, -0.35), (-3.5, 6.35, -0.35), (-0.95, 6.35, -0.45)]
    _boru(S, C, 0.12, Mat(srgb((84, 120, 150)), 0.45, 0.6))
    if 0.02 < tank < 0.99:
        for i in range(12):
            S.add(SPH_LO, TRS(tuple(_yol(C, u * 0.35 + i / 12) + np.array((0, 0, 0.15))), s=0.075), SOGUK)
    # kor tutucu
    em = 0.5 * hl
    S.add(("ue_kt", lambda: TU.m_kabuk([(0.10, 0.0), (0.9, 0.12), (1.45, 0.6), (1.55, 1.75)], 0.16, PI, 2 * PI, 60)), TRS((0, 0.45, 0)), Mat(srgb((112, 134, 150)), 0.5, 0.3, emi=(em * 0.10, em * 0.20, em * 0.28)))
    S.add(CYL, TRS((0, 0.25, -0.4), s=(0.9, 0.4, 0.5)), KIR)
    e = clamp(erime * 1.6 - 0.6)
    if e > 0.01:
        P = [(0, 2.65, -0.1), (0, 1.0, -0.1)]
        for i in range(40):
            f = (u * 0.7 + i / 40) % 1
            if f < e * 2.5 and e < 0.96:
                S.add(SPH_LO, TRS((0.07 * math.sin(i * 2.4), 2.65 - 1.75 * f, -0.12 + 0.06 * math.cos(i * 1.7)), s=(0.075, 0.13, 0.075)), Mat(srgb((236, 120, 44)), 0.5, emi=(1.3, 0.42, 0.06)))
        for q in range(12):
            y = 0.05 + 1.0 * q / 12
            if y > 0.05 + 1.0 * e:
                break
            r = float(np.interp(y, [0.0, 0.12, 0.6, 1.75], [0.10, 0.86, 1.36, 1.46]))
            S.add(("ue_er2", lambda: yakit.m_arc_tube(1.0, 0.01, PI, 2 * PI, 60)), TRS((0, 0.45 + y, 0), s=(r, 0.09, r)), Mat(srgb((206, 74, 26)), 0.6, emi=(0.62, 0.13, 0.015)))
        S.light((0, 1.5, 0.9), 4.0, (1.0, 0.5, 0.2), 1.5 * e)
    S.light((-3, 9, 5), 12, (1.0, 0.96, 0.9), 0.8); S.light((4, 4, 5), 9, (0.9, 0.95, 1.0), 0.5)
    _isik(S)


def moderator(S, u, su=1.0):
    """solda grafit bloklar arasinda yakit, sagda su dolu kapta yakit; su azalinca sagdaki korlugu soner."""
    zemin(S)
    for i in range(5):
        for j in range(4):
            S.add(BOX, TRS((-3.6 + i * 0.56, 0.35 + j * 0.62, -0.1), s=(0.52, 0.58, 0.9)), Mat(srgb((52, 54, 58)), 0.75, 0.1))
        S.add(CYL, TRS((-3.6 + i * 0.56, 1.3, 0.42), s=(0.09, 2.5, 0.09)), SICAK)
    S.add(BOX, TRS((2.4, 0.06, 0), s=(3.2, 0.12, 1.4)), CELIK)
    for x in (0.86, 3.94):
        S.add(BOX, TRS((x, 1.4, 0), s=(0.12, 2.7, 1.4)), CELIK)
    S.add(BOX, TRS((2.4, 1.4, -0.7), s=(3.2, 2.7, 0.08)), CELIK)
    g = sm(su)
    for i in range(5):
        S.add(CYL, TRS((1.3 + i * 0.55, 1.35, 0), s=(0.10, 2.4, 0.10)), Mat(srgb((int(70 + 130 * g), int(56 + 52 * g), int(50 + 10 * g))), 0.5, emi=(1.0 * g, 0.26 * g, 0.02 * g)))
    h = max(0.03, 2.5 * su)
    S.add(BOX, TRS((2.4, 0.12 + h / 2, 0.05), s=(2.94, h, 1.2)), Mat(srgb((70, 150, 186)), 0.2, alpha=0.26))
    _isik(S)


def deniz_suyu(S, u):
    """kiyi kesiti: santral binasi, denizden alinan soguk su ve geri verilen ilik su."""
    S.add(BOX, TRS((-112, -23.0, -6), s=(224, 46.0, 12)), TOPR)
    S.add(BOX, TRS((-112, 0.05, -6), s=(224, 0.12, 12)), CIM)
    S.add(BOX, TRS((114, -25.4, -6), s=(228, 41.2, 12)), Mat(srgb((150, 132, 100)), 0.98, 0.0, pat="toprak", scale=0.5))
    S.add(BOX, TRS((114, -2.8, -6), s=(228, 4.0, 11.9)), Mat(srgb((44, 112, 142)), 0.3))
    S.add(BOX, TRS((200, -1.2, -260), s=(1200, 0.4, 500)), Mat(srgb((44, 112, 142)), 0.2))
    S.add(BOX, TRS((-300, -0.4, -260), s=(576, 0.8, 500)), CIM)
    santral.containment_pwr(S, TRS((-10, 0.1, -7), s=0.12))
    S.add(BOX, TRS((-5.0, 1.3, -5), s=(4.5, 2.6, 4)), KREM)
    A = [(9, -3.6, 0.1), (0, -3.6, 0.1), (-4.0, -3.6, 0.1), (-4.0, 0.4, 0.1)]
    B = [(-6.2, 0.4, 0.1), (-6.2, -1.6, 0.1), (0, -1.6, 0.1), (5, -1.6, 0.1)]
    _boru(S, A, 0.34, Mat(srgb((74, 112, 140)), 0.5, 0.4)); _boru(S, B, 0.34, Mat(srgb((160, 110, 84)), 0.5, 0.4))
    for i in range(20):
        S.add(SPH_LO, TRS(tuple(_yol(A, u * 0.09 + i / 20) + np.array((0, 0, 0.36))), s=0.13), SOGUK)
        S.add(SPH_LO, TRS(tuple(_yol(B, u * 0.09 + i / 20) + np.array((0, 0, 0.36))), s=0.13), SICAK)
    S.light((0, 4, 12), 26, (1, 0.97, 0.9), 0.35)


def lambalar(S, u, k):
    """on lamba; k>0 birincisi yanar."""
    zemin(S)
    S.add(BOX, TRS((0, 3.75, 0), s=(10.4, 0.12, 0.5)), KOYU)
    for i in range(10):
        _amp(S, TRS((-4.5 + i, 3.0, 0), s=1.5), 1.0 * sm(k) if i == 0 else 0.02)
        S.add(CYL, TRS((-4.5 + i, 3.45, 0), s=(0.02, 0.6, 0.02)), SIYAH)
    S.light((-4.5, 2.2, 0.9), 4.5, (1.0, 0.86, 0.6), 1.8 * sm(k))
    _isik(S)


# ================================================================= DEPREM
def _davul(S, x, z, s, t, renk):
    """t: vurustan gecen sure (sn); tokmak iner, halka yayilir."""
    S.add(CYL, TRS((x, 0.5 * s, z), s=(0.62 * s, 0.9 * s, 0.62 * s)), renk)
    S.add(CYL, TRS((x, 0.98 * s, z), s=(0.65 * s, 0.07 * s, 0.65 * s)), KREM)
    for y in (0.08, 0.92):
        S.add(("ue_dh", lambda: m_torus(1.0, 0.05, 48, 8)), TRS((x, y * s, z), s=(0.64 * s, 1.0 * s, 0.64 * s)), AH)
    a = 0.75 * min(1, abs(t) * 2.2)
    S.add(CYL, TRS((x + 1.4 * s, 1.05 * s, z)) @ TRS((0, 0, 0), rz(-a)) @ TRS((-0.7 * s, 0.12, 0), rz(PI / 2), (0.045 * s, 1.4 * s, 0.045 * s)), AH)
    S.add(SPH, TRS((x + 1.4 * s, 1.05 * s, z)) @ TRS((0, 0, 0), rz(-a)) @ TRS((-1.4 * s, 0.14 * s, 0), s=0.15 * s), KOYU)


def davullar(S, u, yakin=True, uzak=True, per=2.6):
    """ev ortada; solda yakin orta davul, sagda uzak buyuk davul; halkalar uzaklastikca zayiflar, ev gelen halkaya gore titrer."""
    S.add(BOX, TRS((0, -0.1, 0), s=(400, 0.2, 400)), Mat(srgb((150, 134, 104)), 0.98, 0.0, pat="toprak", scale=0.25))
    EV = np.array((-1.0, 0.0))
    sars = 0.0
    for ok, x, z, s, guc, m in ((yakin, -4.6, 1.2, 0.9, 1.0, MAVI), (uzak, 13.0, -9.0, 2.6, 2.4, KIZIL)):
        t = (u % per) if ok else 9
        _davul(S, x, z, s, t if t < per / 2 else per - t, m)
        d = math.hypot(x - EV[0], z - EV[1])
        if not ok:
            continue
        v = 5.0
        for n in range(4):
            tt = u % per + n * per
            r = 0.7 * s + v * tt
            g = guc / (1 + r * 0.55) ** 1.25
            if g < 0.03 or r > 24:
                continue
            S.add(("ue_dg", lambda: m_torus(1.0, 0.5, 96, 6)), TRS((x, 0.02, z), s=(r, 0.09 + 0.24 * g, r)) if False else TRS((x, 0.02, z), s=(r, 0.02, r)), Mat(srgb((236, 170, 80)), 0.6, emi=(0.0, 0.0, 0.0), alpha=0.0)) if False else None
            for q in range(72):
                a = 2 * PI * q / 72
                S.add(BOX, TRS((x + r * math.cos(a), 0.03, z + r * math.sin(a)), ry(-a), (0.10 + 0.22 * g, 0.05 + 0.35 * g, 2 * PI * r / 72 * 1.02)), Mat(srgb((226, 150, 62)), 0.7, emi=(0.5 * min(g, 1), 0.22 * min(g, 1), 0.04)))
            sars += g * math.exp(-((r - d) / 1.1) ** 2)
    ev(S, TRS((EV[0] + 0.16 * sars * math.sin(u * 34), 0, EV[1]), rz(0.05 * sars * math.sin(u * 34 + 0.6))))
    for i in range(34):
        UC.agac2(S, -52 + i * 3.4, 0, -34 - 6 * math.sin(i * 2.1), 6 + 2 * math.sin(i * 1.3), i % 3, 1)


def sarsma(S, u, k, pay=0.0):
    """sarsma tablasi: ustunde cift kabuklu bina maketi; yanda sarsinti sutunu, tasarim cizgisi (1,0) ve pay cizgisi (1,4)."""
    zemin(S)
    d = 0.13 * k * math.sin(u * 26) * (0.7 + 0.3 * math.sin(u * 3.1))
    S.add(BOX, TRS((-1.6, 0.25, 0), s=(4.8, 0.5, 3.2)), KOYU)
    for x in (-3.4, 0.2):
        S.add(CYL, TRS((x, 0.58, 0), rx(PI / 2), (0.12, 2.6, 0.12)), CELIK)
    S.add(BOX, TRS((-1.6 + d, 0.78, 0), s=(4.6, 0.18, 3.0)), CELIK)
    santral.containment_pwr(S, TRS((-1.6 + d, 0.87, 0), s=0.044))
    S.add(BOX, TRS((0.05 + d, 1.27, 0.1), s=(0.9, 0.8, 1.3)), KREM)
    H = 2.0
    S.add(BOX, TRS((3.0, 0.1, 0), s=(1.3, 0.2, 1.0)), KIR)
    h = max(0.03, H * k * (0.92 + 0.08 * math.sin(u * 7)))
    S.add(BOX, TRS((3.0, 0.2 + h / 2, 0), s=(0.7, h, 0.6)), MAVI)
    S.add(BOX, TRS((3.0, 0.2 + H, 0.02), s=(1.5, 0.05, 0.7)), KREM)
    if pay > 0.02:
        S.add(BOX, TRS((3.0, 0.2 + H + 0.4 * H * pay / 2, 0), s=(0.7, 0.4 * H * pay, 0.6)), Mat(srgb((230, 150, 60)), 0.5, alpha=0.55))
        S.add(BOX, TRS((3.0, 0.2 + H * (1 + 0.4 * pay), 0.02), s=(1.5, 0.05, 0.7)), TUR)
    _isik(S)


def kuru_saha(S, u, k):
    """kiyi kesiti: yuksek platformda bina; k ile dalga yukselir, platformun altinda kalir."""
    S.add(BOX, TRS((-114, -22.0, -8), s=(224, 50.0, 16)), Mat(srgb((132, 112, 90)), 0.98, 0.0, pat="toprak", scale=0.4))
    S.add(BOX, TRS((-14, 3.05, -8), s=(24, 0.12, 16)), BET)
    S.add(BOX, TRS((-300, 2.6, -210), s=(596, 0.8, 400)), CIM)
    S.add(BOX, TRS((114, -26.0, -8), s=(232, 41.2, 16)), Mat(srgb((150, 132, 100)), 0.98, 0.0, pat="toprak", scale=0.5))
    santral.containment_pwr(S, TRS((-14.5, 3.1, -9), s=0.13))
    S.add(BOX, TRS((-8.2, 4.5, -7), s=(5, 2.8, 4)), KREM)
    q = sm(k)
    def dalga(X, Z):
        on = 2.3 * q * np.exp(-((X - (22 - 23 * q)) / 5.0) ** 2) + 1.3 * q
        return on + 0.10 * np.sin(X * 1.1 - u * 2.2) + 0.06 * np.sin(X * 2.3 + Z * 0.8 + u * 1.7)
    S.add(("ue_dal%d" % int(u * 60), lambda: UC.m_yuzey(np.linspace(-2.05, 200, 500), np.linspace(-16, 0, 14), dalga)), E, Mat(srgb((52, 122, 150)), 0.25))
    xs = np.concatenate([np.linspace(-2.0, 40, 261), np.linspace(41, 200, 40)])
    for a, b in zip(xs[:-1], xs[1:]):
        y = float(dalga(np.array((a + b) / 2), np.array(0.0)))
        S.add(BOX, TRS(((a + b) / 2, (y - 5.4) / 2, -0.12), s=(b - a + 0.02, y + 5.4, 0.2)), Mat(srgb((44, 108, 138)), 0.35))
    S.add(BOX, TRS((200, -0.4, -420), s=(1400, 0.4, 800)), Mat(srgb((52, 122, 150)), 0.22))
    S.light((0, 6, 14), 30, (1, 0.97, 0.9), 0.35)


# ================================================================= SOGUTMA
def termosifon(S, u, k=1.0):
    """gunes panelli su isiticisi: panelde isinan su yukaridaki depoya cikar, soguyan iner."""
    zemin(S)
    T = TRS((0.5, 1.15, 0), rz(-0.62))
    S.add(BOX, T @ TRS((0, 0, 0), s=(3.6, 0.14, 1.9)), KOYU)
    S.add(BOX, T @ TRS((0, 0.08, 0), s=(3.4, 0.03, 1.7)), Mat(srgb((34, 52, 78)), 0.25, 0.3))
    for i in range(7):
        S.add(CYL, T @ TRS((0, 0.12, -0.72 + i * 0.24), rz(PI / 2), (0.03, 3.3, 0.03)), UA.BAKIR)
    S.add(("ue_dep", lambda: m_lathe([(0.0, -1.05), (0.42, -1.0), (0.5, -0.85), (0.5, 0.85), (0.42, 1.0), (0.0, 1.05)], 48)), TRS((-1.35, 2.85, 0), rx(PI / 2)), CELIK)
    for x, h in ((-0.8, 1.9), (1.7, 0.3)):
        for z in (-0.7, 0.7):
            S.add(CYL, TRS((x, h / 2, z), s=(0.05, h, 0.05)), KIR)
    A = [(1.8, 0.42, 1.05), (-0.75, 2.24, 1.05), (-1.1, 3.05, 1.05)]
    B = [(-1.6, 2.6, 1.05), (-2.0, 1.4, 1.05), (0.2, 0.25, 1.05), (1.8, 0.35, 1.05)]
    _boru(S, A, 0.055, UA.BAKIR); _boru(S, B, 0.055, Mat(srgb((84, 120, 150)), 0.45, 0.6))
    for i in range(14):
        S.add(SPH_LO, TRS(tuple(_yol(A, u * 0.16 + i / 14) + np.array((0, 0, 0.09))), s=0.07), SICAK)
        S.add(SPH_LO, TRS(tuple(_yol(B, u * 0.16 + i / 14) + np.array((0, 0, 0.09))), s=0.07), SOGUK)
    _isik(S)


# ================================================================= ATIK VE KARNE
def yollar(S, u, k1=0.0, k2=0.0):
    """ayrilan iki yol: solda ray ve vagon (k1), sagda sahadaki depo ve sonunda bos kaide (k2)."""
    zemin(S)
    S.add(BOX, TRS((0, 0.25, 2.0), s=(2.0, 0.5, 1.2)), KIR)
    S.add(CYL, TRS((0, 0.95, 2.0), s=(0.35, 0.9, 0.35)), GRI)
    for s, k in ((-1, k1), (1, k2)):
        a, b = np.array((s * 0.9, 0.05, 1.5)), np.array((s * 4.6, 0.05, -2.2))
        for i in range(14):
            q = clamp(k * 16 - i)
            if q > 0.02:
                p = a + (b - a) * (i + 0.5) / 14
                S.add(BOX, TRS(tuple(p), ry(s * (PI / 4) - 0.0), (0.14 if s < 0 else 0.62, 0.05, 0.95 * q if s < 0 else 0.34)), AH if s < 0 else TUR)
    if k1 > 0.3:
        for o in (-0.28, 0.28):
            S.add(BOX, TRS((-2.75 + o * 0.7, 0.11, -0.35 + o * 0.7), ry(PI / 4), (0.05, 0.06, 5.0)), CELIK)
        p = np.array((-1.3, 0.0, 1.1)) + (np.array((-4.2, 0.0, -1.8)) - np.array((-1.3, 0.0, 1.1))) * clamp((k1 - 0.3) / 0.7)
        T = TRS(tuple(p), ry(-PI / 4))
        S.add(BOX, T @ TRS((0, 0.36, 0), s=(1.5, 0.14, 0.7)), KOYU)
        S.add(CYL, T @ TRS((0, 0.72, 0), rz(PI / 2), (0.30, 1.2, 0.30)), GRI)
        for x in (-0.5, 0.5):
            for z in (-0.32, 0.32):
                S.add(CYL, T @ TRS((x, 0.22, z), rx(PI / 2), (0.14, 0.08, 0.14)), CELIK)
    if k2 > 0.4:
        q = sm((k2 - 0.4) / 0.4)
        S.add(BOX, TRS((3.0, 0.8 * q, -1.1), ry(-0.5), (1.9, 1.6 * q, 1.4)), KREM)
        S.add(BOX, TRS((3.0, 1.65 * q, -1.1), ry(-0.5), (2.1, 0.14, 1.6)), KIR)
    S.add(CYL, TRS((5.2, 0.2, -2.8), s=(0.75, 0.4, 0.75)), Mat(srgb((86, 92, 98)), 0.7))
    if k2 > 0.8:
        q = sm((k2 - 0.8) / 0.2)
        S.add(("ue_bos", lambda: m_torus(0.7, 0.05, 60, 10)), TRS((5.2, 0.45 + 0.1 * math.sin(u * 2), -2.8), s=q), UA.PARLAK_T)
    _isik(S)


def kalabalik(S, u, n):
    """205 kucuk insan (15 sutun)."""
    zemin(S)
    R = [(60, 112, 142), (150, 60, 46), (92, 128, 74), (176, 128, 64), (96, 88, 120), (60, 128, 120)]
    M = [Mat(srgb(c), 0.75) for c in R]
    for i in range(min(205, int(n))):
        a, b = i % 21, i // 21
        _insan(S, -5.0 + a * 0.5 + 0.22 * (b % 2), 2.6 - b * 0.6, M[(i * 7) % 6])
    _isik(S)


def karne(S, u, k1, k2):
    """iki sutunlu karne: solda dort mavi, sagda uc turuncu kaide levhasi sirayla kalkar."""
    zemin(S)
    for s, n, k, m in ((-1, 4, k1, MAVI), (1, 3, k2, TUR)):
        S.add(BOX, TRS((s * 2.5, 2.05, -0.2), s=(4.3, 3.9, 0.12)), KOYU)
        for i in range(n):
            q = sm(clamp(k - i))
            S.add(BOX, TRS((s * 2.5, 3.45 - i * 0.92, -0.1), s=(3.9, 0.74, 0.05)), Mat(srgb((60, 68, 76)), 0.8))
            if q > 0.02:
                S.add(BOX, TRS((s * 2.5 - 1.95 * (1 - q), 3.45 - i * 0.92, -0.04), s=(3.9 * q, 0.74, 0.12)), m)
    _isik(S)


def gelecek(S, u, k):
    """kamyonda kucuk reaktor modulu."""
    S.add(BOX, TRS((0, -0.1, 0), s=(3000, 0.2, 3000)), CIM)
    S.add(BOX, TRS((0, 0.02, 0), s=(3000, 0.06, 9)), Mat(srgb((74, 76, 80)), 0.95, 0.0, pat="asfalt", scale=0.5))
    for i in range(60):
        S.add(BOX, TRS((-180 + i * 6, 0.06, 0), s=(2.6, 0.02, 0.16)), KREM)
        UC.agac2(S, -180 + i * 6.3, 0, -26 - 8 * math.sin(i * 2.1), 8 + 3 * math.sin(i * 1.3), i % 3, 1)
    TU.kamyon(S, TRS((-14 + 22 * k, 0.05, 2.0)), don=-22 * k / 0.5, yuk="modul")


def iki_devre(S, u):
    """iki ayri devre: turuncu birinci su kap ile buhar ureteci arasinda doner; mavi ikinci su buhar olup turbini cevirir."""
    zemin(S)
    yakit.vessel(S, TRS((-4.2, 0.9, 0), s=0.24), cut=1.0, nozul_kes=True)
    for i in range(5):
        S.add(BOX, TRS((-4.52 + i * 0.16, 1.75, -0.08), s=(0.12, 1.0, 0.12)), Mat(srgb((214, 104, 48)), 0.6, emi=(0.9, 0.28, 0.05)))
    S.light((-4.2, 1.7, 0.8), 2.2, (1.0, 0.5, 0.2), 0.8)
    S.add(("ue_bu", lambda: m_lathe([(0.0, -1.3), (0.5, -1.2), (0.72, -0.8), (0.72, 1.0), (0.95, 1.4), (0.95, 2.3), (0.6, 2.7), (0.0, 2.8)], 48)), TRS((-0.9, 1.45, 0)), CELIK)
    A = [(-3.65, 2.75, 0.3), (-2.4, 2.75, 0.5), (-1.55, 1.1, 0.5)]
    B = [(-1.5, 0.45, 0.5), (-2.6, 0.45, 0.5), (-2.6, 2.2, 0.5), (-3.65, 2.2, 0.3)]
    C = [(-0.9, 4.2, 0.1), (-0.9, 4.75, 0.1), (2.0, 4.75, 0.1), (2.0, 2.9, 0.1)]
    D = [(2.6, 1.2, 0.0), (2.6, 0.4, 0.0), (1.4, 0.4, 0.3), (0.4, 0.4, 0.5), (0.4, 2.3, 0.5), (-0.25, 2.3, 0.4)]
    sic, sog = Mat(srgb((176, 92, 60)), 0.45, 0.6), Mat(srgb((84, 120, 150)), 0.45, 0.6)
    _boru(S, A, 0.13, sic); _boru(S, B, 0.13, sic); _boru(S, C, 0.13, sog); _boru(S, D, 0.11, sog)
    beyaz = Mat(srgb((214, 224, 230)), 0.5, emi=(0.2, 0.22, 0.24))
    for i in range(12):
        for P, m, hz in ((A, SICAK, 0.22), (B, SICAK, 0.16), (C, beyaz, 0.20), (D, SOGUK, 0.14)):
            S.add(SPH_LO, TRS(tuple(_yol(P, u * hz + i / 12) + np.array((0, 0, 0.16))), s=0.075), m)
    # turbin: acik govdede kanatlar, jenerator
    S.add(CYL, TRS((3.2, 2.1, 0), rz(PI / 2), (0.09, 3.2, 0.09)), CELIK)
    for i in range(5):
        r = 0.55 + 0.10 * i
        T = TRS((2.0 + i * 0.36, 2.1, 0), rx(u * 3.2))
        S.add(CYL, T @ TRS((0, 0, 0), rz(PI / 2), (0.22, 0.12, 0.22)), KOYU)
        for q in range(14):
            S.add(BOX, T @ TRS((0, 0, 0), rx(2 * PI * q / 14)) @ TRS((0, 0.2 + (r - 0.2) / 2, 0), ry(0.5), (0.05, r - 0.2, 0.13)), CELIK)
    S.add(BOX, TRS((2.7, 0.7, 0), s=(2.3, 0.9, 1.3)), KIR)
    S.add(CYL, TRS((4.9, 2.1, 0), rz(PI / 2), (0.75, 1.6, 0.75)), Mat(srgb((74, 112, 140)), 0.5, 0.3))
    S.add(BOX, TRS((4.9, 0.7, 0), s=(1.6, 1.3, 1.3)), KIR)
    _isik(S)


def kara(S, u, k):
    """kus bakisi genel kiyi (1 birim = 4 km): santral isareti ve 100 km yaricapli halka (k 0..1 buyur)."""
    def f(X, Z):
        kiyi = 3.0 * np.sin(X * 0.09) + 1.6 * np.sin(X * 0.23 + 1) + 1.0
        d = np.clip((kiyi - Z) / 26, -0.25, 1)
        return np.where(d < 0, d * 3, d * (3.4 + 1.6 * np.sin(X * 0.13 + 1.4 * np.sin(Z * 0.09)) * np.sin(Z * 0.15 + 1.2 * np.sin(X * 0.07)) + 0.7 * np.sin(X * 0.29 + 1.1 * np.sin(Z * 0.21)) * np.sin(Z * 0.33 + 1))) + 0.05
    S.add(("ue_kara", lambda: UC.m_yuzey(np.linspace(-160, 160, 360), np.linspace(-200, 40, 260), f)), E, Mat(srgb((98, 108, 66)), 0.98, 0.0, pat="toprak", scale=0.12))
    S.add(BOX, TRS((0, -0.55, 0), s=(9000, 1.0, 9000)), Mat(srgb((36, 92, 118)), 0.25))
    S.add(CYL, TRS((0, 1.2, 0), s=(0.7, 2.4, 0.7)), KREM)
    S.add(SPH, TRS((0, 2.6, 0), s=1.1), KIZIL)
    r = 25.0 * clamp(k)
    if r > 0.5:
        for q in range(120):
            a = 2 * PI * q / 120
            x, z = r * math.cos(a), r * math.sin(a)
            S.add(BOX, TRS((x, max(0.1, float(f(np.array(x), np.array(z)))) + 0.35, z), ry(-a), (0.55, 0.5, 2 * PI * r / 120 * 0.72)), UA.PARLAK_T)


def taze(S, u):
    """vincte asili taze yakit demeti: altigen dizilmis ince cubuklar, araliklarla tutucu izgaralar (kisaltilmis boy)."""
    zemin(S)
    P = [(q + r / 2, r * 0.866) for q in range(-6, 7) for r in range(-6, 7) if abs(q + r) <= 6]
    a = 0.115
    T = TRS((0, 2.35, 0), ry(0.12 * u))
    S.add(("ue_cub", lambda: TU.cok(m_cyl(10) if "m_cyl" in globals() else m_box(), [TRS((x * a, 0, z * a), s=(0.044, 3.2, 0.044)) for x, z in P])), T, Mat(srgb((156, 164, 170)), 0.35, 0.7))
    for y in (-1.4, -0.7, 0.0, 0.7, 1.4):
        S.add(("ue_izg", lambda: m_lathe([(0.0, -0.05), (0.80, -0.05), (0.80, 0.05), (0.0, 0.05)], 6, smooth=False)), T @ TRS((0, y, 0)), Mat(srgb((112, 134, 150)), 0.5, 0.4))
    S.add(("ue_bas", lambda: m_lathe([(0.0, 0.0), (0.78, 0.0), (0.70, 0.22), (0.30, 0.45), (0.0, 0.45)], 6, smooth=False)), T @ TRS((0, 1.6, 0)), CELIK)
    S.add(CYL, TRS((0, 5.3, 0), s=(0.03, 2.6, 0.03)), KOYU)
    S.add(BOX, TRS((0, 0.2, 0), s=(1.9, 0.4, 1.9)), KIR)
    S.light((1.6, 3.2, 2.4), 6, (1, 0.97, 0.9), 0.8)
    _isik(S)
