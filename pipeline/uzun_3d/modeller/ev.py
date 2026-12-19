"""Kesitli ev ve radon (pipeline/stil_3d/render_radon_3d.py modellerinin uzun bolum kopyasi, 2026-12-19, Bolum 7)."""
import math
import numpy as np
from gercekci import *
import santral

ZEMIN_MAT = Mat(srgb((56, 56, 58)), 1.0, 0.0, pat="beton", scale=0.35)


def clamp01(x):
    return max(0.0, min(1.0, x))


def m_rock(seed, n=26):
    """duzensiz, keskin yuzlu tas parcasi (rastgele noktalarin dis bukey kabugu, duz normaller)."""
    from scipy.spatial import ConvexHull
    rng = np.random.default_rng(seed)
    v = rng.normal(0, 1, (n, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    v *= rng.uniform(0.75, 1.0, (n, 1))
    hull = ConvexHull(v)
    tris = []
    c0 = v.mean(0)
    for f in hull.simplices:
        a, b, c = v[f[0]], v[f[1]], v[f[2]]
        nn = np.cross(b - a, c - a)
        nn /= np.linalg.norm(nn) + 1e-9
        if np.dot(nn, a - c0) < 0:
            b, c = c, b
            nn = -nn
        for q in (a, b, c):
            tris.append((*q, *nn))
    return np.array(tris, np.float32)


ROCKS = [("tas%d" % k, (lambda k=k: m_rock(100 + k))) for k in range(6)]


# ----------------------------------------------------------------- malzemeler (hepsi mat; parlama yok)
TOPRAK = Mat(srgb((112, 86, 62)), 1.0, pat="toprak", scale=0.5)
KIL = Mat(srgb((138, 104, 72)), 1.0, pat="toprak", scale=0.6)
KAYA = Mat(srgb((112, 106, 98)), 0.97, pat="toprak", scale=0.35)
TAS = Mat(srgb((84, 80, 76)), 0.95, pat="toprak", scale=1.0)
CIM = Mat(srgb((62, 78, 44)), 1.0, pat="cim", scale=0.15)
BETON = Mat(srgb((150, 148, 142)), 0.95, pat="beton", scale=0.6)
SIVA = Mat(srgb((214, 204, 186)), 0.9, pat="boya", scale=0.6)           # dis duvar (krem)
IC_DUVAR = Mat(srgb((200, 196, 188)), 0.92, pat="boya", scale=0.6)
DOSEME = Mat(srgb((132, 98, 66)), 0.85, pat="ahsap", scale=2.0)          # parke: mat
KIREMIT = Mat(srgb((128, 62, 46)), 0.9, pat="beton", scale=1.2)
CAM = Mat(srgb((18, 24, 30)), 0.12, 0.0)
KASA = Mat(srgb((236, 234, 228)), 0.7, pat="boya", scale=0.6)
KANEPE = Mat(srgb((60, 84, 110)), 0.95, pat="duz")
MASA = Mat(srgb((110, 78, 52)), 0.85, pat="ahsap", scale=3.0)
PVC = Mat(srgb((226, 226, 220)), 0.7, 0.0, pat="boya", scale=0.6)
FAN = Mat(srgb((70, 74, 80)), 0.7, 0.3)
KIT = Mat(srgb((236, 236, 232)), 0.7, 0.0)
KIT_K = Mat(srgb((40, 120, 160)), 0.6, 0.0)
KAZAN = Mat(srgb((180, 182, 184)), 0.7, 0.3, pat="fircali")
URAN_N = Mat(srgb((200, 170, 90)), 0.7, emi=(0.25, 0.18, 0.05))         # kayadaki uranyum/radyum noktaciklari
YOL = ZEMIN_MAT.but(pat="asfalt", scale=1.0)
RN = (0.72, 0.56, 1.0)                                                    # radon parcacigi (soluk mor)

W, D = 8.0, 7.0            # ev: x -4..4, z -3.5..3.5
HB, H1 = 2.6, 2.8          # bodrum yuksekligi, kat yuksekligi
ZC = D / 2                 # kesit duzlemi (on duvar kaldirilir)


# ----------------------------------------------------------------- yardimci meshler
def _tri(P, inside):
    """ucgen listesi -> (konum, normal); normal disari bakacak bicimde siralanir."""
    out = []
    c = np.asarray(inside, float)
    for a, b, d in P:
        a, b, d = (np.asarray(v, float) for v in (a, b, d))
        n = np.cross(b - a, d - a)
        n /= np.linalg.norm(n) + 1e-12
        if np.dot(n, (a + b + d) / 3 - c) < 0:
            b, d = d, b
            n = -n
        for v in (a, b, d):
            out.append((*v, *n))
    return out


def m_prizma():
    """ucgen prizma: taban y=0 (x -0.5..0.5), tepe (0, 1), z -0.5..0.5 boyunca."""
    A, B, C = (-0.5, 0.0), (0.5, 0.0), (0.0, 1.0)
    f = lambda p, z: (p[0], p[1], z)
    T = [(f(A, .5), f(B, .5), f(C, .5)), (f(A, -.5), f(B, -.5), f(C, -.5))]
    for p, q in ((A, B), (B, C), (C, A)):
        T += [(f(p, .5), f(q, .5), f(q, -.5)), (f(p, .5), f(q, -.5), f(p, -.5))]
    return np.array(_tri(T, (0, 0.33, 0)), np.float32)


PRIZMA = ("prizma", m_prizma)


# ----------------------------------------------------------------- ev
def pencere(S, T, w=1.2, h=1.3):
    S.add(BOX, T @ TRS((0, 0, 0), s=(w + 0.16, h + 0.16, 0.06)), KASA)
    S.add(BOX, T @ TRS((0, 0, 0.02), s=(w, h, 0.06)), CAM)
    S.add(BOX, T @ TRS((0, 0, 0.05), s=(0.05, h, 0.04)), KASA)


def ev(S, T, kesik=False, ic=True, t=0.0, renk=SIVA, cati=KIREMIT):
    """iki katli bodrumlu ev. kesik: on duvar (z+) yok, ic gorunur."""
    # bodrum (beton): taban dokme + yan/arka duvarlar
    S.add(BOX, T @ TRS((0, -HB - 0.15, 0), s=(W, 0.3, D)), BETON)
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * (W / 2 - 0.15), -HB / 2, 0), s=(0.3, HB, D)), BETON)
    S.add(BOX, T @ TRS((0, -HB / 2, -D / 2 + 0.15), s=(W, HB, 0.3)), BETON)
    if not kesik:
        S.add(BOX, T @ TRS((0, -HB / 2, D / 2 - 0.15), s=(W, HB, 0.3)), BETON)
    # katlar
    for k in range(2):
        y0 = k * H1
        S.add(BOX, T @ TRS((0, y0 + 0.1, 0), s=(W, 0.2, D)), DOSEME if ic else SIVA)
        for sx in (-1, 1):
            S.add(BOX, T @ TRS((sx * (W / 2 - 0.12), y0 + H1 / 2, 0), s=(0.24, H1, D)), renk)
            if ic:
                S.add(BOX, T @ TRS((sx * (W / 2 - 0.25), y0 + H1 / 2, 0), s=(0.02, H1 - 0.2, D - 0.5)), IC_DUVAR)
            for z in (-1.6, 1.6):
                pencere(S, T @ TRS((sx * (W / 2 + 0.005), y0 + 1.5, z), ry(sx * math.pi / 2)))
        S.add(BOX, T @ TRS((0, y0 + H1 / 2, -D / 2 + 0.12), s=(W, H1, 0.24)), renk)
        if ic:
            S.add(BOX, T @ TRS((0, y0 + H1 / 2, -D / 2 + 0.25), s=(W - 0.5, H1 - 0.2, 0.02)), IC_DUVAR)
        if not kesik:
            S.add(BOX, T @ TRS((0, y0 + H1 / 2, D / 2 - 0.12), s=(W, H1, 0.24)), renk)
            for x in ((-2.2, 2.2) if k == 1 else (-2.4,)):
                pencere(S, T @ TRS((x, y0 + 1.5, D / 2 + 0.005)))
            if k == 0:
                S.add(BOX, T @ TRS((1.6, 1.1, D / 2 + 0.01), s=(1.0, 2.1, 0.06)), Mat(srgb((92, 62, 44)), 0.8, pat="ahsap", scale=3))
    S.add(BOX, T @ TRS((0, 2 * H1 + 0.1, 0), s=(W + 0.1, 0.2, D + 0.1)), SIVA)                  # tavan
    S.add(PRIZMA, T @ TRS((0, 2 * H1 + 0.2, 0), ry(math.pi / 2), (D + 0.7, 2.2, W + 0.6)), cati)  # cati
    S.add(BOX, T @ TRS((2.2, 2 * H1 + 1.6, -1.0), s=(0.6, 1.6, 0.6)), Mat(srgb((150, 120, 100)), 0.9, pat="beton"))  # baca
    if ic:
        # bodrum: kazan, raf, merdiven; zemin kat: kanepe, masa, iki kisi, lamba; ust kat: yatak
        S.add(BOX, T @ TRS((-3.0, -HB + 0.8, -2.6), s=(0.9, 1.6, 0.8)), KAZAN)
        S.add(BOX, T @ TRS((2.8, -HB + 0.9, -3.0), s=(1.6, 1.8, 0.45)), MASA)
        for k in range(8):
            S.add(BOX, T @ TRS((3.3, -HB + 0.16 + k * 0.33, 1.6 - k * 0.3), s=(1.0, 0.06, 0.3)), MASA)
        S.add(BOX, T @ TRS((-1.6, 0.45, -2.4), s=(2.4, 0.5, 0.9)), KANEPE)
        S.add(BOX, T @ TRS((-1.6, 0.85, -2.85), s=(2.4, 0.6, 0.25)), KANEPE)
        S.add(BOX, T @ TRS((-1.4, 0.45, -0.9), s=(1.2, 0.06, 0.7)), MASA)
        for x in (-2.2, -1.0):
            santral.human(S, T @ TRS((x, 0.2, -1.5), ry(0.0)), col=(0.55, 0.3, 0.25), helmet=(0.16, 0.11, 0.08))
        S.add(CYL_LO, T @ TRS((2.6, 1.0, -2.6), s=(0.04, 1.6, 0.04)), FAN)
        S.add(CYL_LO, T @ TRS((2.6, 1.9, -2.6), s=(0.25, 0.3, 0.25)), Mat((1, 0.95, 0.85), 0.5, emi=(1.6, 1.4, 1.0), cast=False))
        S.light((2.6, 1.9, -2.4), 4.0, (1.0, 0.9, 0.75), 0.9)
        S.add(BOX, T @ TRS((1.0, H1 + 0.45, -2.0), s=(2.0, 0.5, 2.2)), Mat(srgb((180, 186, 196)), 0.95, pat="duz"))
        S.light((0, -0.6, 0.5), 5.0, (0.95, 0.95, 1.0), 0.7)


def zemin_kesit(S, uranyum=1.0):
    """kesik zemin: on yuzu z=ZC'de; bodrum hacmi bos. toprak / kil / kaya katmanlari, cim ust yuzey."""
    X, ZB, YB = 26.0, -22.0, -9.0
    hx, hz = W / 2 + 0.02, D / 2 + 0.02
    katman = [(0.0, -1.2, TOPRAK), (-1.2, -4.6, KIL), (-4.6, YB, KAYA)]
    for y0, y1, m in katman:
        h, yc = y0 - y1, (y0 + y1) / 2
        S.add(BOX, TRS(((-X - hx) / 2, yc, (ZB + ZC) / 2), s=(X - hx, h, ZC - ZB)), m)       # sol
        S.add(BOX, TRS(((X + hx) / 2, yc, (ZB + ZC) / 2), s=(X - hx, h, ZC - ZB)), m)        # sag
        S.add(BOX, TRS((0, yc, (ZB - hz) / 2), s=(2 * hx, h, -hz - ZB)), m)                   # arka
        if y1 < -HB - 0.3:                                                                   # bodrum alti
            top = min(y0, -HB - 0.3)
            S.add(BOX, TRS((0, (top + y1) / 2, 0), s=(2 * hx, top - y1, 2 * hz)), m)
    S.add(BOX, TRS(((-X - hx) / 2, 0.0, (ZB + ZC) / 2), s=(X - hx, 0.04, ZC - ZB)), CIM)
    S.add(BOX, TRS(((X + hx) / 2, 0.0, (ZB + ZC) / 2), s=(X - hx, 0.04, ZC - ZB)), CIM)
    S.add(BOX, TRS((0, 0.0, (ZB - hz) / 2), s=(2 * hx, 0.04, -hz - ZB)), CIM)
    S.add(BOX, TRS((0, YB - 0.1, 30), s=(90, 0.1, 54)), ZEMIN_MAT)                            # kesitin onu: diorama tabani
    rng = np.random.default_rng(5)
    for k in range(46):                                                                      # kaya bloklari + uranyum
        x, y = rng.uniform(-14, 14), rng.uniform(-8.6, -4.8)
        s = rng.uniform(0.35, 0.8)
        S.add(ROCKS[k % 6], TRS((x, y, ZC - 0.25), ry(k) @ rx(k * 0.7), (s, s * 0.8, s)), TAS)
    for k in range(70):
        x, y = rng.uniform(-14, 14), rng.uniform(-8.8, -1.4)
        if abs(x) < W / 2 + 0.3 and y > -HB - 0.4:
            continue
        S.add(SPH_LO, TRS((x, y, ZC + 0.01), s=0.05), URAN_N.but(emi=tuple(e * uranyum for e in URAN_N.emi)))
    for k in range(18):                                                                      # toprakta cakil
        x, y = rng.uniform(-14, 14), rng.uniform(-4.4, -0.3)
        s = rng.uniform(0.12, 0.3)
        if abs(x) < W / 2 + 0.6 and y > -HB - 0.6:
            continue
        S.add(ROCKS[k % 6], TRS((x, y, ZC - 0.1), ry(k), (s, s * 0.7, s)), TAS)


# ----------------------------------------------------------------- radon parcaciklari
def _rn(S, p, a, s=0.09):
    S.particle(tuple(p), s, RN + (a,), kind=0, add=True)


def gaz_yer(S, t, n=120, a=0.7):
    """kayadan yukselen radon: bodrum altinda dokmeye takilir ve catlaga (x 0,6) dogru suzulur."""
    rng = np.random.default_rng(11)
    for k in range(n):
        x0, ph0, v = rng.uniform(-13, 13), rng.uniform(0, 1), rng.uniform(0.05, 0.09)
        ph = (ph0 + t * v) % 1.0
        y = -8.8 + ph * 9.0
        x = x0 + 0.25 * math.sin(t * 0.7 + k)
        if abs(x0) < W / 2 + 0.3 and y > -HB - 0.45:
            y = -HB - 0.45 + 0.05 * math.sin(t + k)
            x = x0 + (0.6 - x0) * clamp01((ph - 0.7) * 3.0)
        if y > -0.05:
            continue
        _rn(S, (x, y, ZC + 0.05), a * min(1.0, ph * 4.0))


def gaz_ic(S, t, n=150, a=0.65, sizinti=1.0, cekis=0.0):
    """ev icinde dolasan radon (bodrum + zemin kat + ust kat). cekis: azaltma sisteminde parcaciklar azalir."""
    rng = np.random.default_rng(23)
    for k in range(n):
        if rng.uniform(0, 1) < cekis:
            continue
        fl = (0, 0, 0, 1, 1, 2)[k % 6]
        ylo, yhi = ((-HB + 0.2, -0.2), (0.3, H1 - 0.2), (H1 + 0.3, 2 * H1 - 0.2))[fl]
        x = rng.uniform(-W / 2 + 0.5, W / 2 - 0.5) + 0.3 * math.sin(t * 0.4 + k)
        z = rng.uniform(-D / 2 + 0.5, D / 2 - 0.3)
        y = rng.uniform(ylo, yhi) + 0.15 * math.sin(t * 0.5 + k * 1.7)
        _rn(S, (x, y, z), a * sizinti * (0.6 + 0.4 * math.sin(t * 0.8 + k) ** 2))
    for k in range(int(14 * sizinti)):                                                       # catlaktan giris
        ph = (k / 14 + t * 0.35) % 1.0
        _rn(S, (0.6 + 0.3 * math.sin(k), -HB - 0.3 + ph * 1.2, 0.6 + 0.2 * math.cos(k)), a * (1 - ph))


def gaz_dis(S, t, n=50, a=0.6):
    """disaridaki havada seyrek radon (ic ortalamanin ~1/3'u yogunlukta)."""
    rng = np.random.default_rng(31)
    for k in range(n):
        x = rng.uniform(-14, 14)
        if abs(x) < W / 2 + 0.4:
            x += math.copysign(W / 2 + 0.6, x)
        y = rng.uniform(0.3, 8.0) + 0.2 * math.sin(t * 0.5 + k)
        z = rng.uniform(-10, ZC + 2.0)
        _rn(S, (x + 0.4 * math.sin(t * 0.3 + k), y, z), a)


def catlaklar(S):
    S.add(BOX, TRS((0.6, -HB + 0.002, 0.6), ry(0.5), (1.6, 0.004, 0.025)), Mat((0.02, 0.02, 0.02), 1.0))
    S.add(BOX, TRS((1.1, -HB + 0.002, 0.95), ry(-0.4), (0.7, 0.004, 0.02)), Mat((0.02, 0.02, 0.02), 1.0))
    S.add(CYL_LO, align((2.4, -HB - 0.4, -1.0), (2.4, 0.2, -1.0), 0.05), Mat(srgb((120, 100, 70)), 0.6, 0.6))  # su borusu
    S.add(CYL_LO, TRS((2.4, -HB + 0.01, -1.0), s=(0.11, 0.01, 0.11)), Mat((0.02, 0.02, 0.02), 1.0))          # boru cevresi bosluk
    S.add(BOX, TRS((-W / 2 + 0.31, -HB + 0.006, 0.2), s=(0.035, 0.012, D - 0.9)), Mat((0.02, 0.02, 0.02), 1.0))  # duvar-taban derzi
