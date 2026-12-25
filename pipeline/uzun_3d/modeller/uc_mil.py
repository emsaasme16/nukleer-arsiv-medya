"""Bolum 11 modelleri: nehirdeki iki uniteli santral (gece/gunduz), hasarli kalp kesiti, 177 demetlik kalp haritasi,
kopuren ve buhari kacan tencere, zincir, yakit toplama, ornek masasi. Olculer sade; sayilar kaynaklar.md'den. Logo/yazi yok."""
import math
import numpy as np
from gercekci import *
import santral, yakit, tmi, ev
import guvenlik as gv
import mutfak as MK

CIM = Mat(srgb((70, 82, 52)), 1.0, 0.0, pat="cim", scale=0.05)
TOPRAK = Mat(srgb((104, 94, 78)), 1.0, 0.0, pat="toprak", scale=0.08)
YAPRAK = Mat(srgb((44, 62, 42)), 1.0, 0.0, pat="cim", scale=0.5)
GOVDE_A = Mat(srgb((74, 58, 46)), 1.0)
CELIK = Mat(srgb((150, 156, 162)), 0.6, 0.4, pat="fircali", scale=0.8)
KOYU = Mat(srgb((62, 66, 72)), 0.8, 0.2)
MOLOZ = [Mat(srgb(c), 0.95, 0.0) for c in ((92, 84, 76), (74, 70, 68), (112, 98, 82), (60, 56, 54))]
KATI = Mat(srgb((84, 66, 54)), 0.9, 0.05, pat="toprak", scale=1.5)


def clamp(x):
    return max(0.0, min(1.0, x))


def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


# ================================================================= NEHIRDEKI SANTRAL
_AGAC = ("um_agac", lambda: m_lathe([(1.0, 0.0), (0.35, 0.42), (0.72, 0.40), (0.22, 0.74), (0.45, 0.72), (0.0, 1.25)], 9))


def agac(S, x, y, z, h):
    S.add(CYL_LO, TRS((x, y + h * 0.1, z), s=(h * 0.03, h * 0.2, h * 0.03)), GOVDE_A)
    S.add(_AGAC, TRS((x, y + h * 0.12, z), ry(x * 3.1), (h * 0.22, h * 0.7, h * 0.22)), YAPRAK)


def ada(S, u, gece_=True, lit=1.0, evler=True, buhar=(1, 1)):
    """nehirde ada: iki unite, dort kule. On kiyida kasaba evleri (z ~ 250-330)."""
    S.add(BOX, TRS((0, -2.6, 0), s=(9000, 0.1, 9000)), Mat(srgb((16, 34, 48) if gece_ else (34, 62, 74)), 0.45, 0.0, pat="su", scale=0.06))
    S.add(BOX, TRS((0, -1.6, -70), s=(760, 3.2, 270)), TOPRAK)
    S.add(BOX, TRS((0, 0.02, -70), s=(752, 0.1, 262)), CIM)
    S.add(BOX, TRS((0, 0.08, -20), s=(420, 0.1, 110)), Mat(srgb((116, 114, 108)), 0.95, pat="beton", scale=0.2))
    S.add(BOX, TRS((0, 0.10, 46), s=(700, 0.1, 8)), santral.ASFALT)
    for k, x in enumerate((-80, 80)):
        santral.containment_pwr(S, TRS((x, 0, -6)))
        santral.building(S, TRS((x + (44 if x < 0 else -44), 0, -4)), 34, 22, 40, santral.PANEL, windows=4, lit=lit)
        santral.building(S, TRS((x, 0, -58)), 84, 30, 34, santral.PANEL_BEJ, windows=6, lit=lit)
    for k, (x, z) in enumerate(((-300, -70), (-205, -120), (205, -120), (300, -70))):
        ac = buhar[0 if x < 0 else 1]
        santral.cooling_tower(S, TRS((x, 0, z)), 113, steam=0.04 if ac else None, t=u,
                              steam_col=(0.30, 0.32, 0.38) if gece_ else (0.92, 0.93, 0.95), steam_a=0.42)
    for x in range(-300, 301, 60):
        santral.lamp_post(S, TRS((x, 0, 52), ry(math.pi / 2)), on=lit)
        if gece_ and lit > 0:
            S.light((x, 7.5, 48), 26, (1.0, 0.82, 0.55), 0.9 * lit)
    if gece_ and lit > 0:
        for x in (-80, 80):
            S.light((x + 34, 14, 40), 60, (1.0, 0.86, 0.62), 1.2 * lit)
            S.light((x - 34, 26, 34), 60, (0.85, 0.9, 1.0), 0.8 * lit)
    rng = np.random.default_rng(5)
    for k in range(26):
        S.add(SPH_LO, TRS((-1900 + 150 * k, -60, -1250 + rng.uniform(-150, 100)), s=(300, rng.uniform(150, 260), 260)),
              Mat(srgb((58, 72, 54)), 1.0, 0.0, pat="cim", scale=0.02))
    for k in range(60):
        x = rng.uniform(-372, 372)
        z = rng.choice((56.0, 58.0, -190.0, -186.0)) + rng.uniform(-3, 1.5)
        if abs(x) > 130 or z < 0:
            agac(S, x, 0, z, rng.uniform(8, 15))
    # on kiyi
    S.add(BOX, TRS((0, -1.6, 420), s=(2400, 3.4, 440)), TOPRAK)
    S.add(BOX, TRS((0, 0.12, 421), s=(2400, 0.1, 436)), CIM)
    if evler:
        S.add(BOX, TRS((0, 0.2, 262), s=(900, 0.08, 7)), santral.ASFALT)
        for k in range(9):
            x = -176 + 44 * k + rng.uniform(-5, 5)
            ev.ev(S, TRS((x, 0.17, 244), ry(math.pi + rng.uniform(-0.08, 0.08))), ic=False)
            agac(S, x + 17, 0.1, 238 + rng.uniform(-3, 8), rng.uniform(9, 13))
            agac(S, x + 20, 0.1, 285 + rng.uniform(-3, 12), rng.uniform(8, 12))
        for k in range(7):
            santral.lamp_post(S, TRS((-165 + 55 * k, 0.17, 267), ry(math.pi / 2)), on=lit)
            if gece_:
                S.light((-165 + 55 * k, 7.0, 262), 20, (1.0, 0.8, 0.5), 0.9)


# ================================================================= HASARLI KALP
Y0, H = 1.2, 4.0


def _kap(S, kapak=True):
    n0 = len(S.items)
    yakit.vessel(S, np.eye(4), cut=1.0, head=kapak, nozul_kes=True)
    S.items[n0:] = [q for q in S.items[n0:] if q[0] != "kab_alt"]   # dip de kesik cizilir (icindeki kutle gorunsun)
    S.add(("um_dip_kes", _m_dip), np.eye(4), yakit.REAKTOR_CELIK)


def _m_dip(ro=2.42, ri=2.197, b=0.85, seg=48, nh=20):
    """alt yari kurenin arka yarisi (z<0): dis yuz, ic yuz ve kesit yuzu."""
    tris = []
    A = [math.pi + math.pi * j / seg for j in range(seg + 1)]
    F = [math.pi / 2 * i / nh for i in range(nh + 1)]

    def P(r, a, f, sg):
        x, y, z = math.cos(f) * math.cos(a), -math.sin(f), math.cos(f) * math.sin(a)
        n = np.array([x, y / b, z])
        n = n / np.linalg.norm(n) * sg
        return (r * x, r * b * y, r * z, *n)
    for r, sg in ((ro, 1), (ri, -1)):
        for j in range(seg):
            for i in range(nh):
                q = [P(r, A[j], F[i], sg), P(r, A[j + 1], F[i], sg), P(r, A[j + 1], F[i + 1], sg), P(r, A[j], F[i + 1], sg)]
                for k in ((0, 1, 2, 0, 2, 3) if sg > 0 else (0, 2, 1, 0, 3, 2)):
                    tris.append(q[k])
    for i in range(2 * nh):                                   # kesit halkasi, +z'ye bakar
        f0, f1 = math.pi * i / (2 * nh), math.pi * (i + 1) / (2 * nh)
        v = lambda r, f: (r * math.cos(f), -r * b * math.sin(f), 0.0, 0.0, 0.0, 1.0)
        q = [v(ro, f0), v(ri, f0), v(ri, f1), v(ro, f1)]
        for k in (0, 1, 2, 0, 2, 3):
            tris.append(q[k])
    return np.array(tris, np.float32)


SU_AC = ("um_su_acik", lambda: m_cyl(64, False))


def kesik_dip(S):
    """tmi.kap_su sahnesi: opak dip yerine kesik dip, suyun alt kapagi yerine yari kure."""
    out = []
    for q in S.items:
        if q[0] == "kab_alt":
            continue
        if q[0] == "cyl" and abs(q[3].alpha - 0.40) < 1e-6:
            ust = 2 * q[2][1, 3]
            S_ = SU_AC
            out.append((S_[0], S_[1], TRS((0, ust / 2, 0), s=(2.150, ust, 2.150)), q[3]))
            continue
        out.append(q)
    S.items[:] = out
    S.add(("um_dip_kes", _m_dip), np.eye(4), yakit.REAKTOR_CELIK)
    S.add(("um_dip_su", lambda: m_lathe([(math.cos(f), -math.sin(f)) for f in np.linspace(0, math.pi / 2, 16)][::-1], 64)),
          TRS((0, 0.0, 0), s=(2.17, 2.17 * 0.85, 2.17)), Mat(srgb((40, 112, 158)), 0.5, 0.0, alpha=0.30))
    return S


def _su(S, y, a=0.36):
    if y > -1.5:
        S.add(SU_AC, TRS((0, y / 2, 0), s=(2.150, max(0.05, y), 2.150)), Mat(srgb((40, 112, 158)), 0.5, 0.0, alpha=a))
        S.add(CYL, TRS((0, y, 0), s=(2.175, 0.03, 2.175)), Mat(srgb((96, 170, 205)), 0.6, 0.0, alpha=0.4))
        S.add(("um_dip_su", lambda: m_lathe([(math.cos(f), -math.sin(f)) for f in np.linspace(0, math.pi / 2, 16)][::-1], 64)),
              TRS((0, 0.0, 0), s=(2.17, 2.17 * 0.85, 2.17)), Mat(srgb((40, 112, 158)), 0.5, 0.0, alpha=a * 0.8))


def moloz(S, n, r, y0, y1, seed, boy=(0.05, 0.13), zmax=None):
    rng = np.random.default_rng(seed)
    for i in range(n):
        a, q = rng.uniform(0, 6.283), math.sqrt(rng.uniform()) * r
        x, z = q * math.cos(a), q * math.sin(a)
        if zmax is not None and z > zmax:
            z = -z
        y = y0 + (y1 - y0) * rng.uniform() * (1 - 0.35 * (q / r) ** 2)
        b = rng.uniform(*boy)
        S.add(BOX, TRS((x, y, z), ry(rng.uniform(0, 6)) @ rx(rng.uniform(0, 3)), (b, b * rng.uniform(0.5, 1.6), b * rng.uniform(0.6, 1.2))), MOLOZ[i % 4])


def hasarli_kalp(S, k=1.0, dip=1.0, kor=0.0):
    """on yari kesik gorunum: kenarda ayakta demetler, ustte bosluk, altinda moloz, katilasmis kutle, demet dipleri; kabin dibinde kutle."""
    for i, (x, z) in enumerate(yakit.core_positions()):
        r = math.hypot(x, z)
        c = ((150, 146, 138), (128, 125, 119))[(int(round(x / 0.217)) + int(round(z / 0.217))) % 2]
        if r > 1.42:
            if z > 0.35:
                continue                                          # onde kalan dis demetler gosterimde acilir
            ust = Y0 + H
        else:
            if z > 0.62:
                continue
            ust = Y0 + H - k * (2.75 + 0.35 * math.sin(i * 2.3))
        m = Mat(srgb(c), 0.8)
        S.add(BOX, TRS((x, (Y0 + ust) / 2, z), s=(0.200, ust - Y0, 0.200)), m)
        for y in (1.5, 2.3, 3.1, 3.9, 4.7):
            if y < ust:
                S.add(BOX, TRS((x, y, z), s=(0.212, 0.05, 0.212)), Mat(srgb((120, 126, 132)), 0.6, 0.2))
    kt = KATI if kor <= 0 else KATI.but(emi=(0.9 * kor, 0.22 * kor, 0.03 * kor))
    if k > 0.1:
        S.add(SPH, TRS((0, Y0 + 1.25, -0.1), s=(1.35, 0.42 * k, 1.05)), kt)
        moloz(S, 260, 1.32, Y0 + 1.5, Y0 + 2.15, 4, zmax=0.85)
    if dip > 0.02:
        S.add(SPH, TRS((0, -1.42, -0.1), s=(1.42 * math.sqrt(dip), 0.42 * dip, 1.25 * math.sqrt(dip))), kt)
        moloz(S, int(90 * dip), 1.15, -1.10, -0.92, 9, zmax=0.8)


def kap_hasar(t, su=6.4, k=1.0, dip=1.0, kamera=None, isik=1.0, kor=0.0, kapak=True, poz=0.95):
    S = Sahne()
    tmi._ic(S, poz)
    S.parca_maskesiz = True
    S.shadow_box = ((0, 3, 0), 9.0)
    _kap(S, kapak)
    S.add(BOX, TRS((0, -2.6, 0), s=(40, 0.2, 40)), tmi.ZEM)
    for j in range(6):
        a = j * math.pi / 3 + 0.3
        S.add(BOX, TRS((math.cos(a) * 16, 12, math.sin(a) * 16), ry(-a + math.pi / 2), (19, 32, 0.8)), tmi.DUVAR)
    hasarli_kalp(S, k, dip, kor)
    if su:
        _su(S, su, 0.26)
    if kamera is not None:
        S.add(CYL, TRS((0, (kamera + 12.5) / 2, 0.25), s=(0.035, 12.5 - kamera, 0.035)), KOYU)
        S.add(CYL, TRS((0, kamera, 0.25), s=(0.11, 0.34, 0.11)), CELIK)
        S.add(SPH, TRS((0, kamera - 0.18, 0.25), s=0.085), Mat((0.6, 0.6, 0.55), 0.4, emi=(1.3, 1.25, 1.1)))
        S.light((0, kamera - 0.55, 0.7), 3.6, (1.0, 0.95, 0.82), 1.9)
    S.light((1.5, 6.0, 7.0), 13.0, (0.9, 0.95, 1.0), 0.95 * isik)
    S.light((-3.0, 0.5, 6.0), 9.0, (0.8, 0.9, 1.0), 0.6 * isik)
    if kor > 0:
        S.light((0, 2.6, 2.4), 4.5, (1.0, 0.42, 0.12), 1.2 * kor)
    return S


def eriyik(S, t, a):
    """kalpten kabin dibine akan kizgin damlalar (kesit yuzunun onunde)."""
    if a <= 0.01:
        return
    rng = np.random.default_rng(17)
    for i in range(90):
        f = (t * rng.uniform(0.10, 0.17) + rng.uniform()) % 1.0
        x = rng.normal(0.35, 0.13)
        y = 2.6 - 3.8 * f ** 1.3
        S.particle((x + 0.25 * f, y, 2.05), 0.075 + 0.05 * rng.uniform(), (1.0, 0.40 - 0.12 * f, 0.08, 0.85 * a * math.sin(min(1.0, f * 1.05) * math.pi) ** 0.4), kind=0)
    S.add(SPH, TRS((0.1, -1.46, 0.0), s=(1.3 * math.sqrt(a), 0.36 * a, 1.1 * math.sqrt(a))), KATI.but(emi=(0.85 * a, 0.2 * a, 0.03 * a)))
    S.light((0.3, 0.4, 2.8), 4.0, (1.0, 0.42, 0.12), 1.0 * a)


# ================================================================= 177 DEMETLIK HARITA
SIRA = (5, 9, 11, 13, 13, 15, 15, 15, 15, 15, 13, 13, 11, 9, 5)


def demetler177():
    out = [((c - (n - 1) / 2), r - 7.0) for r, n in enumerate(SIRA) for c in range(n)]
    return out


def harita(S, k=1.0, p=0.62):
    """ustten bakista 177 demet; 42'si (en distakiler) ayakta. k: hasarin acilmasi 0..1."""
    D = demetler177()
    o = sorted(range(len(D)), key=lambda i: -(math.hypot(*D[i]) + 0.001 * i))
    sag = set(o[:42])
    S.add(CYL, TRS((0, -0.15, 0), s=(5.9, 0.3, 5.9)), KOYU)
    S.add(("um_halka", lambda: m_lathe([(5.55, 0), (5.55, 1.5), (5.9, 1.5), (5.9, 0)], 96, smooth=False)), np.eye(4), CELIK)
    yes, tur = np.array(srgb((92, 176, 128))), np.array(srgb((150, 92, 56)))
    gri = np.array(srgb((150, 150, 146)))
    for i, (x, z) in enumerate(D):
        r = math.hypot(x, z)
        if i in sag:
            h, c = 1.9, gri * (1 - k) + yes * k
        else:
            q = clamp(k * 1.8 - 0.8 * r / 7.5)
            h, c = 1.9 - q * (0.95 + 0.45 * (1 - r / 7.5) + 0.12 * math.sin(i * 2.1)), gri * (1 - q) + tur * q
        S.add(BOX, TRS((x * p, h / 2, z * p), s=(p * 0.88, h, p * 0.88)), Mat(tuple(c), 0.75))


# ================================================================= TENCERE (KESIT)
CAM_T = Mat(srgb((150, 186, 200)), 0.35, 0.0, alpha=0.20)


def tencere_cam(S, T, t, su=0.6, kopuk=0.0, kapak=0.0, kayna=1.0):
    """cam tencere: su 0..1, kopuk (su ustunden kapaga kadar dolan kabarciklar), kapak aralanmasi 0..1."""
    R, HH = 0.118, 0.135
    S.add(CYL, T @ TRS((0, 0.006, 0), s=(R, 0.012, R)), gv.TENCERE)
    ys = 0.012 + su * (HH - 0.02)
    S.add(CYL, T @ TRS((0, (0.012 + ys) / 2, 0), s=(R * 0.96, ys - 0.012, R * 0.96)), Mat(srgb((46, 120, 164)), 0.5, 0.0, alpha=0.55))
    S.add(CYL, T @ TRS((0, HH / 2, 0), s=(R, HH, R)), CAM_T)
    S.add(("um_agiz", lambda: m_torus(1.0, 0.03, 64, 8)), T @ TRS((0, HH, 0), s=(R, R, R)), gv.TENCERE)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((s * (R + 0.014), 0.105, 0), s=(0.03, 0.012, 0.05)), Mat(srgb((40, 40, 44)), 0.7))
    ky = HH + 0.006 + 0.020 * kapak
    TK = T @ TRS((0, ky, 0), rz(0.10 * kapak))
    S.add(("um_kapak", lambda: m_lathe([(1.03, 0.0), (1.03, 0.05), (0.75, 0.16), (0.25, 0.23), (0.0, 0.24)], 64)), TK @ TRS((0, 0, 0), s=(R, R * 0.9, R)), gv.TENCERE)
    S.add(SPH, TK @ TRS((0, 0.034, 0), s=(0.016, 0.013, 0.016)), Mat(srgb((40, 40, 44)), 0.7))
    rng = np.random.default_rng(3)
    P = lambda x, y, z: tuple((T @ np.array([x, y, z, 1.0]))[:3])
    for i in range(int(70 * kayna)):                                       # suda yukselen kabarciklar (on yuzde)
        a = rng.uniform(-1.25, 1.25)
        f = (t * rng.uniform(0.4, 0.8) + rng.uniform()) % 1.0
        S.particle(P(math.sin(a) * R * 1.01, 0.014 + (ys - 0.014) * f, math.cos(a) * R * 1.01), 0.0028 + 0.003 * f, (0.86, 0.95, 1.0, 0.75), kind=2)
    if kopuk > 0.01:
        yk = ys + (HH - 0.004 - ys) * kopuk
        for i in range(620):
            a = rng.uniform(-1.45, 1.45)
            f = rng.uniform()
            y = ys + (yk - ys) * ((f + t * 0.10 * rng.uniform(0.6, 1.2)) % 1.0)
            S.particle(P(math.sin(a) * R * 1.01, y, math.cos(a) * R * 1.01), rng.uniform(0.0045, 0.0085), (0.93, 0.96, 1.0, 0.72), kind=2)


# ================================================================= IKINCI (BLOK) VANA
def blok_vana(S, k):
    """cikis borusunda surgu: k 1 -> kapali."""
    X = 3.5
    S.add(BOX, TRS((X, 1.95, -0.35), s=(0.5, 0.55, 0.5)), tmi.GOVDE)
    S.add(BOX, TRS((X, 1.95 - 0.80 * k, 0.0), s=(0.16, 0.98, 0.92)), tmi.DISK)
    S.add(CYL, TRS((X, 3.0 - 0.45 * k, 0), s=(0.07, 1.6, 0.07)), tmi.MIL)
    m = Mat(srgb((178, 52, 40)), 0.55, 0.1)
    T = TRS((X, 3.55, 0), ry(5.0 * k))
    S.add(("um_cark", lambda: m_torus(1.0, 0.12, 48, 10)), T @ TRS((0, 0, 0), s=0.55), m)
    for j in range(3):
        S.add(BOX, T @ TRS((0, 0, 0), ry(j * math.pi / 3), (1.0, 0.06, 0.07)), m)


# ================================================================= ZINCIR
def zincir(S, n=5, hl=None, dusus=0.0):
    """yan yana gecmis halkalar; hl[i] parlama 0..1. Son halka kalin beton-celik."""
    pts = [(math.cos(a) * 0.62 + (0.62 if math.cos(a) > 0 else -0.62) * 0.55, math.sin(a) * 0.62, 0.0) for a in np.linspace(0, 2 * math.pi, 49)]
    pts[-1] = pts[0]
    for i in range(n):
        e = (hl or [0] * n)[i]
        son = i == n - 1
        m = Mat(srgb((176, 178, 176) if son else (120, 126, 134)), 0.7, 0.1 if son else 0.3, pat="beton" if son else "fircali", scale=1.0,
                emi=tuple(e * c for c in ((0.10, 0.34, 0.40) if son else (0.75, 0.30, 0.04))))
        x = (i - (n - 1) / 2) * 1.46
        S.add(("um_bakla%d" % son, lambda r=0.21 if son else 0.135: m_tube(np.array(pts), r, 16)), TRS((x, 1.6, 0), rx(math.pi / 2 * (i % 2) + 0.35)), m)


# ================================================================= YAKIT TOPLAMA
def toplama(t, indir=0.5):
    """kapagi acik, su dolu kap: ustte platform, uzun sapli tutucu molozdan parca alir; yanda kap (bidon)."""
    S = kap_hasar(t, su=8.6, k=1.0, dip=1.0, kapak=False, poz=0.95)
    PL = Mat(srgb((196, 158, 60)), 0.7, 0.1, pat="boya", scale=2.0)
    S.add(BOX, TRS((0, 9.55, -1.2), s=(6.4, 0.16, 2.4)), CELIK)
    for x in (-3.0, -1.0, 1.0, 3.0):
        S.add(BOX, TRS((x, 10.1, -2.3), s=(0.06, 1.1, 0.06)), PL)
    S.add(BOX, TRS((0, 10.62, -2.3), s=(6.2, 0.06, 0.06)), PL)
    for (x, r) in ((-1.5, 0.3), (0.95, -0.4)):
        santral.human(S, TRS((x, 9.63, -0.9), ry(r)), col=srgb((196, 196, 188)))
    y = 3.35 + 3.6 * (1 - indir)
    x = 0.25 + 0.35 * math.sin(t * 0.25)
    S.add(CYL, TRS((x, (y + 10.6) / 2, 0.55), s=(0.035, 10.6 - y, 0.035)), CELIK)
    for s in (-1, 1):
        S.add(BOX, TRS((x + s * 0.09, y - 0.16, 0.55), rz(s * 0.25), (0.035, 0.36, 0.06)), CELIK)
    S.add(BOX, TRS((x, y - 0.32, 0.55), ry(0.5), (0.13, 0.12, 0.12)), MOLOZ[2])
    S.add(CYL, TRS((-1.05, 5.75, 0.7), s=(0.27, 1.5, 0.27)), Mat(srgb((132, 150, 162)), 0.6, 0.4, pat="fircali", scale=1.0))
    S.add(("um_bidon", lambda: m_torus(1.0, 0.09, 48, 8)), TRS((-1.05, 6.5, 0.7), s=0.27), CELIK)
    S.add(CYL, TRS((-1.05, 8.6, 0.7), s=(0.02, 4.2, 0.02)), KOYU)
    S.light((0, 7.6, 3.4), 7.0, (0.75, 0.92, 1.0), 1.0)
    return S


# ================================================================= ORNEK MASASI
def sise(S, T, renk, dolu=0.8):
    S.add(("um_sise", lambda: m_lathe([(0.0, 0.0), (0.045, 0.0), (0.048, 0.01), (0.048, 0.15), (0.022, 0.20), (0.022, 0.235), (0.0, 0.235)], 40)), T, Mat(srgb((190, 208, 214)), 0.35, 0.0, alpha=0.30))
    S.add(CYL, T @ TRS((0, 0.006 + 0.07 * dolu, 0), s=(0.044, 0.14 * dolu, 0.044)), Mat(srgb(renk), 0.8))
    S.add(CYL, T @ TRS((0, 0.243, 0), s=(0.025, 0.022, 0.025)), Mat(srgb((60, 92, 130)), 0.7))


def ornek_masasi(S, T, u):
    AH = Mat(srgb((150, 116, 78)), 0.85, 0.0, pat="ahsap", scale=3.0)
    S.add(BOX, T @ TRS((0, 0.76, 0), s=(1.7, 0.05, 0.75)), AH)
    for x in (-0.78, 0.78):
        for z in (-0.3, 0.3):
            S.add(BOX, T @ TRS((x, 0.37, z), s=(0.06, 0.74, 0.06)), AH)
    # hava orneleyici: kutu + yuvarlak suzgec
    S.add(BOX, T @ TRS((-0.62, 0.90, -0.05), s=(0.26, 0.22, 0.2)), Mat(srgb((74, 98, 120)), 0.7))
    S.add(CYL, T @ TRS((-0.62, 1.09, -0.05), s=(0.016, 0.18, 0.016)), CELIK)
    S.add(CYL, T @ TRS((-0.62, 1.20, -0.03), rx(math.pi / 2), (0.075, 0.035, 0.075)), Mat(srgb((206, 204, 194)), 0.9))
    sise(S, T @ TRS((-0.20, 0.785, 0.05)), (96, 150, 176))
    sise(S, T @ TRS((0.18, 0.785, 0.05)), (214, 212, 202))
    S.add(CYL, T @ TRS((0.58, 0.815, 0.05), s=(0.13, 0.06, 0.13)), Mat(srgb((184, 186, 188)), 0.6))
    rng = np.random.default_rng(2)
    S.add(SPH, T @ TRS((0.58, 0.835, 0.05), s=(0.118, 0.045, 0.118)), Mat(srgb((92, 68, 46)), 1.0, pat="toprak", scale=8.0))
    for i in range(26):
        a, q = rng.uniform(0, 6.28), 0.09 * math.sqrt(rng.uniform())
        S.add(SPH_LO, T @ TRS((0.58 + q * math.cos(a), 0.868, 0.05 + q * math.sin(a)), s=rng.uniform(0.006, 0.014)), Mat(srgb((76, 56, 40)), 1.0))
