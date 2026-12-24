#!/usr/bin/env python3
"""Gercekci 3D Short: Negatif iyon bilekligi radyoaktif mi? (negatif-iyon-bilekligi-radyoaktif-mi.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Negative Ion Products Containing Radioactive Material"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/negative-ion-products-containing-radioactive-material
Urunler temsilidir, marka yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_bileklik_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz
from santral import m_chamfer_box
import render_santral_80_yil_3d as s8
L, ko = s8.L, s8.ko
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)

NAME = "negatif-iyon-bilekligi-radyoaktif-mi"
K = Kisa(NAME,
         vurgu=["bileklik", "uranyum", "yoga", "incelendi.", "lisans", "tehlikeli", "düşük.", "cildin", "değil.", "mıknatıslı", "çöpe", "özel", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Negative Ion Products bilgi notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), ayni=zt("Aynı"), kol=zt("kolye"), yas=zt("yastık"), yog=zt("yoga"), amer=zt("Amerikan"), baz=zt("bazı"), ici=zt("İçlerinde"), peki=zt("Peki"),
         vuc=zt("Vücudun"), sur=zt("Ama", 2), cil=zt("cildin"), her=zt("Her"), mik=zt("Mıknatıslı"), kur=zt("Kurulun"), var=zt("Varsa"), oz=zt("Özel"))
YES = (126, 232, 110)
KAU = Mat(srgb((38, 44, 58)), 0.78, 0.0, pat="kagit", scale=6.0)            # silikon bant
PLK = Mat(srgb((176, 180, 186)), 0.38, 0.85, pat="fircali", scale=3.0)
URA = Mat(srgb((236, 150, 40)), 0.6, 0.0, emi=(0.34, 0.15, 0.02))
TOR = Mat(srgb((70, 200, 110)), 0.6, 0.0, emi=(0.05, 0.28, 0.09))
H = math.pi / 2


def bant(S, T, mat=KAU, plaka=True, yazi="İYON", renk=None):
    """bileklik: yaricap 1, yukseklik 0,62; on yuzde metal plaka."""
    S.add(("bl_bant", lambda: m_lathe([(0.90, -0.31), (1.0, -0.31), (1.04, -0.26), (1.04, 0.26), (1.0, 0.31), (0.90, 0.31), (0.87, 0.26), (0.87, -0.26), (0.90, -0.31)], 160)), T, mat)
    if plaka:
        S.add(("bl_plk", lambda: m_chamfer_box(0.86, 0.46, 0.10, 0.04)), T @ TRS((0, 0, 1.02)), renk or PLK)
        if yazi:
            L.yazi(S, T @ TRS((0, 0, 1.076)), yazi, 0.27, L.KREM, font="Poppins-ExtraBold.ttf")


def iyon(S, t, c, R=1.5, n=16, guc=1.0):
    rng = np.random.default_rng(5)
    for i in range(n):
        a, f = rng.uniform(0, 2 * math.pi), (rng.uniform() + t * 0.16) % 1.0
        r = R * (0.75 + 0.55 * f)
        p = (c[0] + r * math.cos(a + 0.3 * f), c[1] - 0.2 + 1.7 * f + rng.uniform(-0.2, 0.2), c[2] + r * math.sin(a + 0.3 * f))
        k = guc * min(1.0, 5 * f) * min(1.0, 4 * (1 - f))
        if k > 0.05:
            S.add(SPH, TRS(p, s=0.115 * k), Mat(srgb((70, 150, 230)), 0.45, emi=(0.03, 0.11, 0.24)))
            S.add(BOX, TRS((p[0], p[1], p[2] + 0.118 * k), s=(0.12 * k, 0.030 * k, 0.012)), L.KREM)


def stant(S, x=0.0, h=0.9, z=0.0):
    S.add(CYL, TRS((x, -1.2 + h / 2, z), s=(0.72, h, 0.72)), Mat(srgb((206, 206, 200)), 0.8))
    S.add(CYL, TRS((x, -1.2 + h - 0.02, z), s=(0.80, 0.08, 0.80)), PLK)


def ilk(u, t, e0, e1, g0, ion=1.0, fov=44, dur=3.0):
    S = ko.hol(((0, 0.6, 0), 3.6), 0.95)
    stant(S, h=1.0)
    bant(S, TRS((0, 0.42, 0), rx(0.10) @ ry(0.35 * math.sin(t * 0.7))))
    if ion > 0:
        iyon(S, t, (0, 0.5, 0), guc=ion)
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=dur), t)


def sh_a1(u, t): return ilk(u, t, (0.9, 1.7, 6.2), (0.4, 1.4, 5.4), (0, 0.62, 0))
def sh_son(u, t): return ilk(u, t, (-0.7, 1.5, 5.6), (0.2, 1.6, 6.1), (0, 0.62, 0), dur=4.0)


# ----------------------------------------------------------------- bandin kesiti: lastik icinde mineral taneleri
_KR = np.random.default_rng(21)
_TN = []
while len(_TN) < 80:
    p = np.array([_KR.uniform(-1.75, 1.75), _KR.uniform(-0.62, 0.62), _KR.uniform(-0.45, 0.50)])
    r = _KR.uniform(0.05, 0.13)
    if all(np.linalg.norm(p - q[0]) > r + q[1] + 0.03 for q in _TN):
        _TN.append((p, r, len(_TN) % 5))


def sh_kes(u, t):
    S = ko.hol(((0, 0.6, 0), 3.4), 0.95)
    T = TRS((0, 0.55, 0), ry(-0.20 + 0.08 * u) @ rx(0.06))
    S.add(BOX, T @ TRS((0, 0, -0.40), s=(4.1, 1.66, 0.35)), KAU)
    for y in (-0.76, 0.76):
        S.add(BOX, T @ TRS((0, y, 0.05), s=(4.1, 0.14, 1.0)), KAU)
    S.add(BOX, T @ TRS((0, 0, -0.18), s=(4.0, 1.40, 0.10)), Mat(srgb((66, 76, 96)), 0.85, pat="kagit", scale=4.0))
    k = sm(clamp01((u + 0.05) / 0.7))
    for i, (p, r, c) in enumerate(_TN):
        m = URA if c in (0, 3) else TOR if c == 1 else Mat(srgb((128, 128, 134)), 0.9)
        S.add(ROCKS[i % 6], T @ TRS(tuple(p * (1, 1, 0.8)), ry(i) @ rx(i * 1.7), r * k * 1.15), m)
    for i, (x, c, a, ad) in enumerate(((-0.92, URA, "U", "URANYUM"), (0.92, TOR, "Th", "TORYUM"))):
        q = sm(clamp01((u - 0.35 - 0.35 * i) / 0.35))
        if q > 0.02:
            Q = TRS((x, -0.72, 1.55), rx(-0.15), q)
            S.add(("bl_kart", lambda: m_chamfer_box(1.55, 0.95, 0.10, 0.05)), Q, c)
            L.yazi(S, Q @ TRS((0, 0.13, 0.056)), a, 0.60, L.MUREK, font="Poppins-ExtraBold.ttf")
            L.yazi(S, Q @ TRS((0, -0.29, 0.056)), ad, 0.21, L.MUREK, font="Poppins-ExtraBold.ttf")
    return ciz(S, kc(u, (0.7, 1.7, 9.9), (0.4, 1.5, 9.2), (0, 1.48, 0.2), fov=46), t)


# ----------------------------------------------------------------- kolye, yastik, yoga mati
def urun(u, t, e0, e1, g0, fov=48):
    S = ko.hol(((0, 0.6, 0), 4.6), 1.0)
    KD = Mat(srgb((88, 98, 112)), 0.85)
    for i, (ad, z) in enumerate((("KOLYE", "kol"), ("YASTIK", "yas"), ("YOGA MATI", "yog"))):
        x, y0, zz = ((-1.25, 1.55, -1.0), (1.25, 1.55, -1.0), (0.0, -0.45, 0.6))[i]
        k = sm(clamp01((t - Z[z] + 0.15) / 0.3))
        w = 2.1 if i < 2 else 3.0
        S.add(BOX, TRS((x, (y0 - 1.2) / 2, zz), s=(w, y0 + 1.2, 1.3)), KD)
        S.add(BOX, TRS((x, y0 - 0.32, zz + 0.67), s=(w - 0.14, 0.50, 0.05)), L.LACI)
        L.yazi(S, TRS((x, y0 - 0.32, zz + 0.71)), ad, 0.34, L.KREM, font="Poppins-ExtraBold.ttf")
        if k < 0.02:
            continue
        T = TRS((x, y0, zz), ry(0.25 * math.sin(t * 0.8 + i)), k)
        if i == 0:
            S.add(("bl_zin", lambda: m_tube([(0.46 * math.sin(a), 0.92 + 0.62 * math.cos(a) * (1 if math.cos(a) > 0 else 0.85), 0) for a in np.linspace(0.25 - math.pi, math.pi - 0.25, 60)], 0.024, 8)), T, PLK)
            S.add(CYL, T @ TRS((0, 0.34, 0.02), rx(H), (0.30, 0.09, 0.30)), Mat(srgb((40, 46, 60)), 0.5, 0.2))
            S.add(("bl_hal", lambda: m_torus(0.30, 0.035, 72, 10)), T @ TRS((0, 0.34, 0.02), rx(H)), PLK)
            S.add(("bl_ic", lambda: m_torus(0.15, 0.020, 60, 8)), T @ TRS((0, 0.34, 0.07), rx(H)), URA)
        elif i == 1:
            S.add(("bl_yas", L.m_yastik), T @ TRS((0, 0.46, 0), rx(0.30), (0.92, 0.40, 0.66)), Mat(srgb((206, 204, 214)), 0.95, pat="kagit", scale=4.0))
        else:
            M = Mat(srgb((150, 84, 150)), 0.92, pat="kagit", scale=5.0)
            S.add(("bl_mat", lambda: m_tube([(-1.1, 0, 0), (1.1, 0, 0)], 0.30, 48)), T @ TRS((0, 0.31, -0.10)), M)
            S.add(("bl_spi", lambda: m_tube([(0, (0.04 + 0.036 * a / 2) * math.sin(a), (0.04 + 0.036 * a / 2) * math.cos(a)) for a in np.linspace(0, 13.5, 110)], 0.010, 6)), T @ TRS((1.102, 0.31, -0.10)), L.MUREK)
            S.add(BOX, T @ TRS((0, 0.02, 0.32), s=(2.2, 0.04, 0.60)), M)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_u1(u, t): return urun(u, t, (1.0, 2.2, 12.4), (0.5, 2.0, 11.6), (0, 1.75, 0))


# ----------------------------------------------------------------- olcum masasi
def olcum(u, t, e0, e1, g0, fov=44):
    S = ko.hol(((0, 0.0, 0), 3.4), 0.95)
    S.add(BOX, TRS((0, -0.62, 0), s=(7.0, 0.16, 3.2)), Mat(srgb((150, 158, 166)), 0.6, 0.2))
    bant(S, TRS((-0.9, -0.20, 0.3), ry(0.3)))
    T = TRS((1.45, -0.52, -0.3), ry(-0.42))
    S.add(("bl_chz", lambda: m_chamfer_box(1.7, 1.35, 0.7, 0.06)), T @ TRS((0, 0.68, 0)), Mat(srgb((206, 164, 44)), 0.6, 0.1))
    S.add(BOX, T @ TRS((0, 0.92, 0.36), s=(1.35, 0.56, 0.03)), Mat(srgb((14, 26, 24)), 0.6))
    rng = np.random.default_rng(int(t * 8) % 97)
    for i in range(14):
        h = 0.05 + 0.40 * min(1.0, u / 0.6) * (0.35 + 0.65 * rng.uniform())
        S.add(BOX, T @ TRS((-0.58 + 0.089 * i, 0.67 + h / 2, 0.38), s=(0.055, h, 0.012)), Mat((0.1, 0.5, 0.25), 0.6, emi=(0.08, 0.62, 0.26)))
    for i in range(3):
        S.add(CYL, T @ TRS((-0.45 + 0.45 * i, 0.32, 0.38), rx(H), (0.10, 0.07, 0.10)), Mat(srgb((44, 48, 56)), 0.6))
    p = np.array([-0.9 + 0.35 * math.sin(u * 1.4), 1.05, 0.35])
    S.add(CYL, align(tuple(p), tuple(p + (0.12, 0.85, -0.05)), 0.24), PLK)
    S.add(CYL, align(tuple(p + (0.12, 0.85, -0.05)), tuple(p + (0.22, 1.5, -0.08)), 0.11), Mat(srgb((44, 48, 56)), 0.7))
    q = p + (0.22, 1.5, -0.08)
    S.add(("bl_kab_%.3f" % round(float(p[0]), 3), lambda: m_tube([tuple(q * (1 - f) + np.array([1.45, 0.80, -0.5]) * f + np.array([0, 0.55 * math.sin(math.pi * f), 0])) for f in np.linspace(0, 1, 30)], 0.035, 8)), np.eye(4), Mat(srgb((34, 36, 42)), 0.8))
    for i in range(10):                                                  # bilekten sondaya giden isima
        f = (i / 10 + t * 0.9) % 1.0
        a = i * 2.4
        s0 = np.array([-0.9 + 0.9 * math.cos(a), 0.12, 0.3 + 0.9 * math.sin(a)])
        S.particle(tuple(s0 * (1 - f) + p * f), 0.07, (1.0, 0.72, 0.25, 0.85 * math.sin(math.pi * f)), add=True)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_o1(u, t): return olcum(u, t, (0.7, 2.0, 7.6), (0.4, 1.8, 7.0), (0.15, 0.55, 0))
def sh_o2(u, t): return olcum(u, t, (-1.9, 1.6, 4.6), (-1.5, 1.5, 4.1), (-0.65, 0.35, 0.2), fov=42)


# ----------------------------------------------------------------- bilekte: kol, deri kesiti
TEN = Mat(srgb((196, 154, 124)), 0.75)


def kol(S, T):
    S.add(("bl_kol", lambda: m_lathe([(0.0, -4.2), (1.25, -4.2), (1.08, -2.4), (0.86, -0.8), (0.80, 0.0), (0.84, 0.7), (0.98, 1.25), (0.92, 1.9), (0.60, 2.2), (0, 2.3)], 96)), T @ TRS(s=(1.0, 1, 0.78)), TEN)
    for i, (x, l, a) in enumerate(((-0.58, 1.25, 0.10), (-0.20, 1.50, 0.03), (0.20, 1.42, -0.04), (0.56, 1.10, -0.12))):
        S.add(CYL, T @ align((x, 1.9, 0), (x - a * 1.2, 1.9 + l, 0.10), 0.19), TEN)
        S.add(SPH, T @ TRS((x - a * 1.2, 1.9 + l, 0.10), s=0.19), TEN)
    S.add(CYL, T @ align((0.80, 1.1, 0.1), (1.30, 1.95, 0.30), 0.21), TEN)
    S.add(SPH, T @ TRS((1.30, 1.95, 0.30), s=0.21), TEN)


def bilek(u, t, e0, e1, g0, fov=46):
    S = ko.hol(((0, 0.6, 0), 4.0), 0.95)
    T = TRS((0.0, 0.35, 0), rz(-0.30) @ ry(0.25 + 0.10 * math.sin(t)))
    kol(S, T)
    bant(S, T @ TRS((0, 0.05, 0), s=(0.97, 0.90, 0.80)))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_b1(u, t): return bilek(u, t, (0.6, 1.8, 10.4), (0.4, 1.6, 9.6), (0.1, 1.30, 0))


def sh_vuc(u, t):
    """vucut dozu dusuk: figur ve alcak sutun."""
    S = ko.hol(((0, 0.6, 0), 4.0), 0.95)
    doz.insan(S, TRS((-0.85, -1.2, 0), ry(0.25), 1.75), ust=srgb((70, 98, 128)), alt=srgb((52, 60, 78)))
    S.add(BOX, TRS((1.25, 0.45, 0), s=(0.86, 3.3, 0.5)), Mat(srgb((66, 74, 88)), 0.85))
    S.add(BOX, TRS((1.25, 0.45, 0.24), s=(0.66, 3.1, 0.06)), Mat(srgb((28, 32, 42)), 0.9))
    h = 0.42 * sm(clamp01((t - Z["vuc"]) / 1.0)) + 0.02
    S.add(BOX, TRS((1.25, -1.08 + h / 2, 0.29), s=(0.58, h, 0.06)), Mat(srgb((70, 200, 110)), 0.6, emi=(0.06, 0.30, 0.10)))
    for i in range(6):
        S.add(BOX, TRS((1.72, -1.05 + 0.6 * i, 0.22), s=(0.12, 0.03, 0.04)), L.KREM)
    L.yazi(S, TRS((1.25, 2.38, 0.2)), "DOZ", 0.42, L.KREM, font="Poppins-ExtraBold.ttf")
    return ciz(S, kc(u, (0.9, 1.7, 10.4), (0.6, 1.6, 9.8), (0.15, 1.45, 0), fov=46), t)


def sh_deri(u, t):
    """deri kesiti: bandin beta isimasi kisa yolda, en ustteki katmanda durur."""
    S = ko.hol(((0, 0.6, 0), 3.8), 0.95)
    for y, h, c in ((-0.85, 1.3, (206, 160, 96)), (0.35, 1.10, (196, 112, 100)), (1.05, 0.30, (208, 158, 128))):
        S.add(BOX, TRS((0, y, 0), s=(4.6, h, 1.8)), Mat(srgb(c), 0.85, pat="kagit", scale=2.0))
    k = sm(clamp01((t - Z["cil"]) / 0.8))
    S.add(BOX, TRS((0, 1.05, 0.905), s=(3.2, 0.28, 0.02)), Mat(srgb((230, 120, 60)), 0.8, emi=(0.42 * k, 0.14 * k, 0.04 * k)))
    S.add(("bl_bnt", lambda: m_chamfer_box(3.4, 0.46, 1.7, 0.08)), TRS((0, 1.45, 0)), KAU)
    for i in range(9):
        S.add(ROCKS[i % 6], TRS((-1.45 + 0.36 * i, 1.45 + 0.08 * math.sin(i * 2.2), 0.86), ry(i), 0.10), URA if i % 2 else TOR)
    rng = np.random.default_rng(4)
    for i in range(26):
        f = (rng.uniform() + t * 1.1) % 1.0
        x = rng.uniform(-1.5, 1.5)
        S.add(SPH, TRS((x + 0.15 * f * math.sin(i), 1.24 - (0.22 + 0.22 * rng.uniform()) * f, 0.97), s=0.042 * (1 - 0.5 * f)), Mat((1, 0.8, 0.3), 0.5, emi=(1.0, 0.62, 0.16), cast=False))
    L.yazi(S, TRS((-0.0, 0.40, 0.91)), "CİLT", 0.44, L.KREM, font="Poppins-ExtraBold.ttf")
    return ciz(S, kc(u, (1.0, 2.1, 8.4), (0.6, 1.9, 7.6), (0, 0.95, 0), fov=46), t)


# ----------------------------------------------------------------- miknatisli ve hologramli bantlar
def cift(u, t, e0, e1, g0, k=1.0, fov=46):
    S = ko.hol(((0, 0.4, 0), 4.0), 0.95)
    for i, x in enumerate((-1.35, 1.35)):
        stant(S, x, 1.0)
        T = TRS((x, 0.42, 0), rx(0.12) @ ry(0.25 * math.sin(t * 0.8 + i)))
        if i == 0:
            bant(S, T, Mat(srgb((150, 60, 52)), 0.8, pat="kagit", scale=6.0), yazi="")
            M = TRS((0, 0.0, 1.10))
            for s in (-1, 1):                                             # at nali miknatis
                S.add(BOX, T @ M @ TRS((s * 0.13, -0.05, 0), s=(0.09, 0.20, 0.06)), Mat(srgb((196, 46, 40)), 0.6))
                S.add(BOX, T @ M @ TRS((s * 0.13, -0.18, 0), s=(0.09, 0.07, 0.06)), L.KREM)
            S.add(("bl_nal", lambda: m_tube([(0.13 * math.cos(a), 0.13 * math.sin(a), 0) for a in np.linspace(0, math.pi, 24)], 0.045, 10)), T @ M @ TRS((0, 0.05, 0)), Mat(srgb((196, 46, 40)), 0.6))
        else:
            bant(S, T, Mat(srgb((60, 84, 130)), 0.8, pat="kagit", scale=6.0), yazi="")
            for q in range(8):
                a = q / 8 * 2 * math.pi + t * 1.2
                c = tuple(0.45 + 0.35 * math.cos(a + w) for w in (0, 2.1, 4.2))
                S.add(BOX, T @ TRS((-0.32 + 0.091 * q, 0, 1.078), s=(0.088, 0.38, 0.01)), Mat(c, 0.3, 0.3, emi=tuple(0.12 * v for v in c)))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_c0(u, t): return cift(u, t, (-1.9, 1.8, 10.2), (-1.4, 1.7, 9.6), (0, 0.75, 0))
def sh_c1(u, t): return cift(u, t, (1.1, 1.8, 10.4), (0.6, 1.6, 9.4), (0, 0.75, 0))


# ----------------------------------------------------------------- cop kutusu
def cop(u, t, e0, e1, g0, dus, kapak=0.0, fov=46):
    S = ko.hol(((0, 0.6, 0), 4.0), 0.95)
    G = Mat(srgb((70, 112, 92)), 0.7, 0.1)
    S.add(("bl_cop", lambda: m_lathe([(0, 0), (0.98, 0), (1.22, 2.3), (1.30, 2.3), (1.30, 2.42), (1.12, 2.42), (0.90, 0.1), (0, 0.1)], 96)), TRS((0, -1.2, 0)), G)
    for q in range(16):
        a = q * math.pi / 8
        S.add(BOX, TRS((1.12 * math.cos(a), -0.05, 1.12 * math.sin(a)), ry(-a) @ rz(-0.10), (0.04, 1.8, 0.10)), G.but(col=tuple(c * 0.8 for c in G.col)))
    y = 3.4 - 3.6 * dus * dus
    if y > 0.2 and kapak < 0.5:
        bant(S, TRS((0, y, 0), rx(0.5 + 2.2 * dus) @ rz(0.4), 0.72))
    if kapak > 0:
        S.add(("bl_kpk", lambda: m_lathe([(1.36, 0), (1.36, 0.10), (0.9, 0.34), (0, 0.44)], 96)), TRS((0, 1.22 + 1.5 * (1 - kapak), 0), rz(0.35 * (1 - kapak))), G)
        S.add(CYL, TRS((0, 1.74 + 1.5 * (1 - kapak), 0), rz(0.35 * (1 - kapak)), (0.24, 0.14, 0.24)), PLK)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_t0(u, t): return s8.dosya(u, t, "KURULUN ÖNERİSİ", "ÇÖPE AT", "ÖZEL İŞLEM GEREKMEZ", (0.28, 1.05, 0.84), (0.18, 0.98, 0.74), (0, 0.14, -0.06), 0.090)
def sh_t1(u, t): return cop(u, t, (1.2, 2.9, 8.2), (0.8, 2.7, 7.8), (0, 1.05, 0), clamp01((t - Z["var"] + 0.05) / 0.95))
def sh_t2(u, t): return cop(u, t, (-1.4, 2.4, 7.8), (-0.9, 2.2, 7.2), (0, 0.75, 0), 1.0, sm(clamp01((u + 0.1) / 0.5)))
def sh_d1(u, t): return s8.dosya(u, t, "LİSANS SINIRI", "%0,05", "URANYUM + TORYUM", (-0.26, 1.05, 0.84), (-0.16, 0.98, 0.74), (0, 0.14, -0.06), 0.130)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_kes), (Z["ayni"] - 0.1, sh_u1), (Z["amer"] - 0.1, sh_o1), (Z["baz"] - 0.1, sh_o2), (Z["ici"] - 0.1, sh_d1), (Z["peki"] - 0.1, sh_b1),
         (Z["vuc"] - 0.1, sh_vuc), (Z["sur"] - 0.1, sh_deri), (Z["her"] - 0.1, sh_c0), (Z["mik"] - 0.1, sh_c1), (Z["kur"] - 0.1, sh_t0), (Z["var"] - 0.1, sh_t1), (Z["oz"] - 0.1, sh_t2), (END0 - 0.1, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ayni"] - 0.1, [("“NEGATİF İYON” BİLEKLİĞİ", WHITE, 62, None), ("İÇİNDEN URANYUM ÇIKTI", AMBER, 66, None)])
    kutu(img, t, Z["ayni"], Z["amer"] - 0.1, [("AYNI İDDİAYLA", WHITE, 80, None), ("BAŞKA ÜRÜNLER DE VAR", CYAN, 66, None)])
    kutu(img, t, Z["amer"], Z["peki"] - 0.1, [("NRC İÇİN İNCELENDİ", CYAN, 76, None), ("LİSANS GEREKTİRECEK KADAR", AMBER, 58, Z["ici"]), ("URANYUM VE TORYUM", WHITE, 74, Z["ici"] + 1.6)])
    kutu(img, t, Z["peki"], Z["her"] - 0.1, [("TEHLİKELİ Mİ?", WHITE, 92, None), ("VÜCUT DOZU: DÜŞÜK", YES, 72, Z["vuc"]), ("CİLT DOZU: YÜKSELEBİLİR", AMBER, 62, Z["cil"])])
    kutu(img, t, Z["her"], Z["kur"] - 0.1, [("HER ÜRÜN DEĞİL", YES, 88, None), ("MIKNATIS, HOLOGRAM:", WHITE, 66, Z["mik"]), ("BÜYÜK OLASILIKLA DEĞİL", CYAN, 62, Z["mik"] + 1.0)])
    kutu(img, t, Z["kur"], END0, [("KURULUN ÖNERİSİ", CYAN, 80, None), ("ÇÖPE ATIN", AMBER, 108, Z["var"])])


K.kur("render_bileklik_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
