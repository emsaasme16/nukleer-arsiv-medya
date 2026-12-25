"""Ortak modeller 3: isinlama havuzu, bardak, molekul, deri, saydam govde, kuyu blogu (2026-12-25). Olculer temsili."""
from maket2 import *
import render_teknesyum_3d as te
import atom
MAVI = Mat(srgb((14, 74, 130)), 0.25, alpha=0.52, cast=False)
CAMM = Mat(srgb((190, 214, 224)), 0.12, alpha=0.20, cast=False)
TUR = r((255, 140, 40), 0.9)
KIRMIZI_Y = (255, 110, 86)


def hol(r_=3.6, c=(0, 0.2, 0), p=1.0):
    return ko.hol((c, r_), p)


def gosterici(S, x, y, z, txt, w=1.5, h=0.30, c=(34, 104, 178)):
    S.add(BOX, TRS((x, y, z), s=(w, h * 1.7, 0.06)), r(c, 0.1))
    L.yazi(S, TRS((x, y, z + 0.04)), txt, h, L.KREM, font=XB)


# ------------------------------------------------------------- isinlama havuzu (kesit)
def havuz(S, t, k, isin=0.0, uyari=0.0):
    """onu camli havuz: 3.0 x 2.0 x 1.4; raf k=0 dipte, k=1 suyun ustunde."""
    B_ = r((150, 152, 150), 0, 0.9)
    S.add(BOX, TRS((0, -1.10, 0), s=(3.5, 0.20, 1.9)), B_)
    for x in (-1.62, 1.62):
        S.add(BOX, TRS((x, -0.10, 0), s=(0.26, 2.0, 1.9)), B_)
    S.add(BOX, TRS((0, -0.10, -0.82), s=(3.0, 2.0, 0.26)), B_)
    y = -0.62 + 1.95 * k
    for z in (-0.02,):
        for dy in (-0.31, 0.31):
            S.add(BOX, TRS((0, y + dy, z), s=(1.9, 0.07, 0.16)), L.CEL)
        for x in (-0.93, 0.93):
            S.add(BOX, TRS((x, y, z), s=(0.07, 0.69, 0.16)), L.CEL)
        for i in range(11):
            S.add(CYL, TRS((-0.75 + 0.15 * i, y, z), s=(0.042, 0.56, 0.042)), Mat(srgb((176, 186, 196)), 0.35, 0.5, emi=(0.03, 0.18, 0.34)))
    for x in (-0.80, 0.80):
        S.add(CYL, align((x, y + 0.34, -0.02), (x, 7.5, -0.02), 0.016), L.CEL)
    ic = clamp01((0.75 - y) / 0.5)
    if ic > 0.02:
        S.particle((0, y, 0.25), 1.9, (0.15, 0.45, 1.0, 0.38 * ic), kind=0, add=True)
        S.light((0, y, 0.6), 2.6, (0.25, 0.6, 1.0), 1.1 * ic)
    S.add(BOX, TRS((0, -0.18, 0.06), s=(2.96, 1.66, 1.50)), MAVI)
    S.add(BOX, TRS((0, -0.10, 0.86), s=(2.98, 1.98, 0.04)), Mat(srgb((190, 214, 224)), 0.12, alpha=0.06, cast=False))
    S.add(BOX, TRS((0, 0.655, 0.06), s=(2.96, 0.012, 1.50)), Mat(srgb((120, 190, 226)), 0.2, alpha=0.35, cast=False))
    if isin > 0:
        for i in range(16):
            a = i / 16 * 2 * math.pi + 0.2
            f = (t * 0.7 + i * 0.37) % 1.0
            d = np.array((math.cos(a) * 1.35, math.sin(a) * 0.62, 0.55))
            p = np.array((0.55 * math.cos(a), y + 0.2 * math.sin(a), 0.12)) + d * f * 0.62
            S.add(SPH, TRS(tuple(p), s=0.045 * (1 - f) + 0.004), r((120, 255, 140), 1.0))
    if uyari > 0:
        a = 0.5 + 0.5 * math.sin(t * 9)
        for x in (-1.62, 1.62):
            S.add(CYL, TRS((x, 0.97, 0.5), s=(0.09, 0.14, 0.09)), KOYU_)
            S.add(SPH, TRS((x, 1.09, 0.5), s=0.11), r((255, 60, 36), 0.25 + 0.75 * a * uyari))
        S.light((0, 1.3, 1.2), 2.4, (1.0, 0.25, 0.12), 0.9 * a * uyari)


# ------------------------------------------------------------- bardak, molekul
def bardak(S, T, t, doz_=0.0, seed=3):
    S.add(("m3_su", lambda: m_lathe([(0, 0.06), (0.36, 0.06), (0.43, 1.02), (0, 1.02)], 72)), T, Mat(srgb((96, 170, 210)), 0.2, alpha=0.42, cast=False))
    if doz_ > 0:
        rng = np.random.default_rng(seed)
        for i in range(16):
            a, q, y = rng.uniform(0, 6.28) + 0.2 * t, 0.30 * math.sqrt(rng.uniform()), rng.uniform(0.15, 0.95)
            p = (q * math.cos(a), y + 0.02 * math.sin(t * 2 + i), q * math.sin(a))
            S.add(SPH, T @ TRS(p, s=0.030 * doz_), TUR)
    S.add(("m3_cam", lambda: m_lathe([(0, 0), (0.40, 0), (0.48, 1.25), (0.455, 1.25), (0.375, 0.05), (0, 0.05)], 72)), T, CAMM)


OKS, HID = r((206, 60, 48), 0.05, 0.5), r((226, 230, 236), 0.05, 0.5)


def suyu(S, T, trit=1.0, t=0.0):
    """su molekulu; sagdaki hidrojen trityum olunca turuncu ve parlak."""
    S.add(SPH, T @ TRS(s=0.55), OKS)
    for s in (-1, 1):
        a = math.radians(-38)
        p = (0.72 * s * math.cos(a), 0.72 * math.sin(a), 0)
        m = HID if s < 0 or trit < 0.05 else r((255, 150, 46), 0.35 + 0.35 * trit)
        S.add(SPH, T @ TRS(p, s=0.33 if s < 0 else 0.33 + 0.05 * trit), m)


def elma_cekirdek(S, c, n, t, s=0.30, isi=0.0):
    """kucuk cekirdek: 1 proton + n notron."""
    P = [(0, 0.0, 0)] if n == 0 else [(-0.9, -0.5, 0), (0.9, -0.5, 0), (0, 0.95, 0)][: n + 1]
    R = ry(t * 0.7)
    for i, p in enumerate(P):
        q = np.asarray(c) + (R @ np.asarray(p, float)) * s
        S.add(SPH, TRS(tuple(q), s=s), r((226, 92, 40), 0.15 + isi) if i == 0 else r((170, 186, 226), 0.05))


def yorunge(S, c, R_, t, faz=0.0):
    S.add(("m3_yor", lambda: m_torus(1.0, 0.010, 120, 8)), TRS(tuple(c), rx(1.15), R_), r((110, 190, 240), 0.5))
    a = t * 2.4 + faz
    p = np.asarray(c) + rx(1.15) @ np.array((R_ * math.cos(a), 0, R_ * math.sin(a)))
    S.add(SPH, TRS(tuple(p), s=0.085), r((90, 200, 255), 0.9))


# ------------------------------------------------------------- deri
def deri(u, t, tur="beta", fov=46):
    """isin derinin ust yuzeyinde kalir (temsili kesit)."""
    S = hol(3.4)
    S.add(BOX, TRS((0, -1.05, 0), s=(3.6, 0.30, 1.6)), L.CEL)
    for y, h, c in ((0.02, 0.10, (232, 178, 150)), (-0.23, 0.40, (214, 132, 116)), (-0.66, 0.46, (222, 190, 120))):
        S.add(BOX, TRS((0, y, 0), s=(3.3, h, 1.4)), r(c, 0.03, 0.8))
    for i in range(9):
        x = -1.4 + 0.35 * i
        S.add(CYL, align((x, -0.42, 0.705), (x + 0.10 * math.sin(i * 2.0), -0.06, 0.705), 0.016), r((170, 60, 56)))
    for i in range(13):
        f = (t * 0.55 + i * 0.281) % 1.0
        x = -1.35 + 0.225 * i
        z = 0.45 * math.sin(i * 2.7)
        y = 1.75 - 1.66 * min(1.0, f / 0.8)
        k = 1.0 if f < 0.8 else 1 - (f - 0.8) / 0.2
        if tur == "alfa":
            for dx, dy, c in ((-0.045, 0, (255, 140, 60)), (0.045, 0, (226, 230, 238)), (0, 0.07, (255, 140, 60)), (0, -0.05, (226, 230, 238))):
                S.add(SPH, TRS((x + dx, y + dy, z), s=0.052 * k + 0.001), r(c, 0.5))
        else:
            S.add(SPH, TRS((x, y, z), s=0.055 * k + 0.001), r((90, 210, 255), 0.9))
            S.add(CYL_LO, align((x, y, z), (x, y + 0.22 * k + 0.01, z), 0.012), r((60, 150, 220), 0.6).but(alpha=0.5, cast=False))
        if f > 0.76:
            S.add(("m3_iz", lambda: m_torus(1.0, 0.06, 40, 8)), TRS((x, 0.085, z), s=0.05 + 0.5 * (f - 0.76)), r((255, 220, 120), 0.8).but(alpha=max(0.02, k), cast=False))
    return ciz(S, kc(u, (1.5, 1.3, 8.4), (1.0, 1.15, 7.8), (0, 0.22, 0), fov=fov), t)


# ------------------------------------------------------------- saydam govde
_SAC = (0.0123, 0.0456, 0.0789)


class _Say:                                                  # saydam govde; ic ice gecen sac kuresi atlanir (cizgilenme olmasin)
    def __init__(self, S): self.S = S
    def add(self, mesh, T, m):
        if np.allclose(m.col, _SAC):
            return
        self.S.add(mesh, T, te.HAYAL)


def govde(u, t, e0, e1, g0, fn, fov=42, kemik=True, dur=3.0):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.034, 0.056, 0.104)
    S.bloom, S.bloom_th = 0.40, 1.2
    S.parca_maskesiz, S.shadow = True, False
    S.sun_dir, S.sun_col = norm((-0.4, 0.7, 0.6)), (1.5, 1.55, 1.65)
    S.sky_zen, S.sky_hor, S.gnd = (0.16, 0.20, 0.30), (0.20, 0.26, 0.38), (0.06, 0.08, 0.12)
    S.add(("vc_taban", lambda: m_lathe([(0, 0), (0.62, 0), (0.66, -0.03), (0.66, -0.08), (0, -0.08)], 72)), np.eye(4), Mat(srgb((52, 68, 92)), 0.9))
    if kemik:
        te.iskelet(S)
    fn(S)
    doz.insan(_Say(S), np.eye(4), sac=_SAC)
    S.light((0.3, 1.5, 0.8), 2.5, (0.7, 0.9, 1.0), 0.7)
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=dur, near=0.02), t)


_rg = np.random.default_rng(17)
NOK = []
while len(NOK) < 90:                                         # govde icine dagilan noktalar
    q = (_rg.uniform(-0.17, 0.17), _rg.uniform(0.15, 1.76), _rg.uniform(-0.07, 0.07))
    if (q[1] > 0.92 and q[1] < 1.44 and abs(q[0]) < 0.13) or (q[1] < 0.9 and 0.06 < abs(q[0]) < 0.12 and abs(q[2]) < 0.04) or (q[1] > 1.60 and abs(q[0]) < 0.06):
        NOK.append(q)


# ------------------------------------------------------------- yeralti kuyu blogu
KATMAN = [(0.55, 0.10, (104, 136, 74)), (0.28, 0.44, (150, 116, 82)), (-0.12, 0.36, (176, 160, 134)), (-0.55, 0.50, (206, 178, 120)), (-0.95, 0.30, (122, 116, 116))]
MADEN_Y = -0.55


def blok(S, t, kuyu=1.0, su=0.0, cek=0.0, izle=0.0, yay=0.0, bina=True):
    """kesik yer blogu: solda ve sagda basma kuyusu, ortada cekme kuyusu, kenarlarda izleme kuyusu."""
    S.add(BOX, TRS((0, -1.16, 0), s=(4.3, 0.10, 1.9)), L.CEL)
    for y, h, c in KATMAN:
        S.add(BOX, TRS((0, y, 0), s=(4.1, h, 1.7)), Mat(srgb(c), 0.92, pat="beton", scale=2.0))
    rng = np.random.default_rng(6)
    for i in range(120):
        x, y = rng.uniform(-2.0, 2.0), MADEN_Y + rng.uniform(-0.21, 0.21)
        S.add(SPH, TRS((x, y, 0.85), s=(0.030, 0.030, 0.012)), r((236, 196, 40), 0.35))
    for x, c in ((-1.15, (56, 120, 196)), (1.15, (56, 120, 196)), (0.0, (216, 160, 40))):
        d = sm(clamp01(kuyu))
        S.add(CYL, align((x, 0.95, 0.86), (x, 0.95 - 1.55 * d - 0.01, 0.86), 0.060), Mat(srgb(c), 0.45, 0.2))
        S.add(BOX, TRS((x, 0.66, 0.62), s=(0.30, 0.13, 0.30)), BET)
        S.add(CYL, TRS((x, 0.95, 0.86), s=(0.10, 0.10, 0.10)), L.CEL)
        if bina:
            S.add(CYL, align((x, 0.95, 0.80), (x, 0.95, -0.35), 0.030), L.CEL)
    if bina:
        S.add(BOX, TRS((0, 0.90, -0.50), s=(1.30, 0.60, 0.55)), BEJ)
        S.add(BOX, TRS((0, 1.22, -0.50), s=(1.38, 0.05, 0.62)), CATI)
        for x in (-1.15, 1.15):
            S.add(CYL, TRS((x, 0.88, -0.45), s=(0.28, 0.56, 0.28)), BET)
    if izle > 0:
        for x in (-1.72, 1.72):
            S.add(CYL, align((x, 0.90, 0.86), (x, -0.62, 0.86), 0.042), r((90, 200, 110), 0.5 * izle))
            S.add(SPH, TRS((x, 0.96, 0.86), s=0.085), r((110, 240, 130), (0.5 + 0.4 * math.sin(t * 5)) * izle))
    for x in (-1.15, 1.15):
        for i in range(int(16 * su)):
            f = (t * 0.45 + i / 16) % 1.0
            if f < 0.45:
                p = (x, 0.95 - 1.50 * f / 0.45, 0.945)
            else:
                q = (f - 0.45) / 0.55
                p = (x * (1 - 0.92 * q), MADEN_Y + 0.17 * math.sin(i * 2.1) * math.sin(q * 3.1), 0.90)
            k = clamp01((f - 0.45) / 0.45)
            S.add(SPH, TRS(p, s=0.047), r(tuple(int(a + (b - a) * k) for a, b in zip((70, 170, 255), (255, 200, 40))), 0.6))
        if yay > 0:
            for i in range(6):
                f = (t * 0.4 + i / 6) % 1.0
                S.add(SPH, TRS((x * (1.05 + 0.62 * f), MADEN_Y + 0.12 * math.sin(i * 2.3), 0.90), s=0.045 * (1 - 0.5 * f)), r((255, 90, 60), 0.7 * yay))
    for i in range(int(12 * cek)):
        f = (t * 0.55 + i / 12) % 1.0
        S.add(SPH, TRS((0, -0.60 + 1.50 * f, 0.945), s=0.050), r((255, 200, 40), 0.7))


def blok_sahne(u, t, e0, e1, g0, fov=46, **k):
    S = hol(4.2)
    blok(S, t, **k)
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=4.0), t)
