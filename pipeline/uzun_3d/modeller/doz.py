"""Bolum 7 (Radyasyon ve doz, 2026-12-19) modelleri: kumsal, laboratuvar masasi (kaynak, dedektor, engeller), DNA sarmali,
tomografi ve rontgen odasi, meyve tabagi, iyonlastirici isinim (alfa, beta, gama). Olculer metre (atom/DNA sahneleri birimsiz).
Genis yuzeyler mat (PARLAMA YOK). Gercek marka/logo yok."""
import math
import numpy as np
from gercekci import *
import santral, atom

# ================================================================= KUMSAL
KUM = Mat(srgb((206, 182, 142)), 1.0, 0.0, pat="toprak", scale=0.9, cast=False)
KUM_ISLAK = Mat(srgb((146, 122, 92)), 0.85, 0.0, pat="toprak", scale=0.7)
DENIZ = Mat(srgb((36, 104, 128)), 0.62, 0.0, pat="su", scale=0.35, cast=False)
DENIZ_SIG = Mat(srgb((78, 160, 164)), 0.66, 0.0, pat="su", scale=0.6, cast=False)
KOPUK = Mat(srgb((226, 232, 232)), 0.95, 0.0, alpha=0.75, cast=False)
BEZ_K = Mat(srgb((196, 58, 44)), 0.9, 0.0)
BEZ_B = Mat(srgb((232, 226, 212)), 0.92, 0.0)
DIREK = Mat(srgb((176, 138, 92)), 0.8, 0.0, pat="ahsap", scale=8.0)
HAVLU_M = Mat(srgb((54, 112, 158)), 0.95, 0.0, pat="kagit", scale=6.0)
HAVLU_B = Mat(srgb((226, 220, 204)), 0.95, 0.0, pat="kagit", scale=6.0)
SEPET = Mat(srgb((166, 124, 74)), 0.95, 0.0, pat="ahsap", scale=14.0)
TEPE = Mat(srgb((74, 96, 74)), 1.0, 0.0, pat="cim", scale=0.02, cast=False)


def _normalli(tris):
    out = []
    for a, b, c in tris:
        n = np.cross(np.subtract(b, a), np.subtract(c, a))
        n = n / (np.linalg.norm(n) + 1e-9)
        for v in (a, b, c):
            out.append((*v, *n))
        for v in (a, c, b):
            out.append((*v, *(-n)))
    return np.array(out, np.float32)


def m_dilim(k, n=8, R=1.35, h=0.42):
    """semsiye bezinin k. dilimi: hafif kubbeli, kenari sarkik."""
    a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
    nr, na = 10, 8
    P = []
    for i in range(nr + 1):
        r = R * i / nr
        row = []
        for j in range(na + 1):
            f = j / na
            a = a0 + (a1 - a0) * f
            sark = 0.05 * (i / nr) ** 2 * math.sin(math.pi * f)       # telller arasinda hafif cokme
            row.append((math.cos(a) * r * (1 - 0.04 * math.sin(math.pi * f) * i / nr), h * (1 - (i / nr) ** 1.8) - sark, math.sin(a) * r * (1 - 0.04 * math.sin(math.pi * f) * i / nr)))
        P.append(row)
    for j in range(na + 1):
        pass
    tr = []
    for i in range(nr):
        for j in range(na):
            a, b, c, d = P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]
            tr += [(a, b, c), (a, c, d)]
    # kenar firfiri
    for j in range(na):
        a, b = P[nr][j], P[nr][j + 1]
        a2, b2 = (a[0], a[1] - 0.12, a[2]), (b[0], b[1] - 0.12, b[2])
        tr += [(a, a2, b2), (a, b2, b)]
    return _normalli(tr)


def semsiye(S, T, egim=0.12):
    R = T @ TRS((0, 0, 0), rz(egim))
    S.add(CYL, R @ TRS((0, 1.05, 0), s=(0.022, 2.1, 0.022)), DIREK)
    for k in range(8):
        S.add(("semsiye_%d" % k, lambda k=k: m_dilim(k)), R @ TRS((0, 1.78, 0)), BEZ_K if k % 2 == 0 else BEZ_B)
        a = 2 * math.pi * k / 8
        S.add(CYL_LO, R @ align((0, 1.72, 0), (math.cos(a) * 1.3, 1.76, math.sin(a) * 1.3), 0.007), DIREK)
    S.add(SPH, R @ TRS((0, 2.23, 0), s=0.035), DIREK)


def havlu(S, T, m=HAVLU_M):
    S.add(BOX, T @ TRS((0, 0.012, 0), s=(0.85, 0.02, 1.8)), m)
    for z in (-0.72, -0.6, 0.6, 0.72):
        S.add(BOX, T @ TRS((0, 0.0225, z), s=(0.85, 0.003, 0.06)), HAVLU_B)


def m_kum(x0=-60, x1=60, z0=-14.0, z1=30.0, nx=300, nz=170):
    """kum yuzeyi: hafif dalgali, denize dogru egimli (y = 0 civari, kiyida -0.35)."""
    rng = np.random.default_rng(3)
    ph = rng.uniform(0, 6.28, 12)

    def y(x, z):
        e = -0.40 * np.clip((-z - 4.0) / 8.0, 0, 1.4)
        g = 0.035 * np.sin(x * 1.1 + ph[0] + 0.6 * np.sin(z * 0.9)) + 0.03 * np.sin(z * 1.7 + ph[1] + 0.5 * np.sin(x * 0.7))
        g = g + 0.02 * np.sin(x * 2.9 + z * 1.3 + ph[2]) + 0.012 * np.sin(x * 5.3 - z * 4.1 + ph[3])
        duz = np.clip((np.hypot(x - 0.1, z - 0.3) - 1.4) / 1.6, 0.0, 1.0)
        g = g * duz
        dune = 0.5 * np.clip((z - 12) / 14.0, 0, 1) ** 2
        return e + g * np.clip((z + 9.0) / 4.0, 0.15, 1.0) + dune
    xs, zs = np.linspace(x0, x1, nx), np.linspace(z0, z1, nz)
    X, Z = np.meshgrid(xs, zs)
    Y = y(X, Z)
    e = 0.05
    N = np.stack([-(y(X + e, Z) - y(X - e, Z)) / (2 * e), np.ones_like(X), -(y(X, Z + e) - y(X, Z - e)) / (2 * e)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V = np.concatenate([np.stack([X, Y, Z], -1), N], -1)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, b, c, a, c, d], 2).reshape(-1, 6).astype(np.float32)


def m_kopuk(k, n=420, L=70.0):
    """kiyi kopugu: kalinligi degisen, dalgali, kesintisiz ince serit."""
    x = np.linspace(-L, L, n + 1)
    z = 0.30 * np.sin(x * 0.33 + k * 2.1) + 0.17 * np.sin(x * 0.93 + k) + 0.07 * np.sin(x * 2.7 + k * 3)
    w = 0.10 + 0.07 * np.sin(x * 0.7 + k * 1.7) + 0.05 * np.sin(x * 2.1 + k)
    tr = []
    for i in range(n):
        a, b = (x[i], 0.0, z[i] - w[i]), (x[i], 0.0, z[i] + w[i])
        c, d = (x[i + 1], 0.0, z[i + 1] + w[i + 1]), (x[i + 1], 0.0, z[i + 1] - w[i + 1])
        for v in (a, b, c, a, c, d):
            tr.append((*v, 0.0, 1.0, 0.0))
    return np.array(tr, np.float32)


def kumsal(S, t, kisi=True, semsiyeler=True, aksam=0.0):
    """+z kameraya, deniz -z yonunde (kiyi z ~ -10)."""
    import cevre
    S.add(("kum_yuzey", m_kum), np.eye(4), KUM)
    S.add(BOX, TRS((0, -0.33, -11.4), s=(160, 0.02, 4.0)), KUM_ISLAK)
    S.add(PLANE_HI, TRS((0, -0.30, -3012.0), s=(9000, 1, 6000)), DENIZ)
    S.add(PLANE_HI, TRS((0, -0.285, -15.5), s=(160, 1, 8.0)), DENIZ_SIG)
    # kiyiya vuran kopuk seritleri: yavas ileri geri
    for k in range(3):
        f = (t * 0.085 + k / 3.0) % 1.0
        z = -18.0 + 7.4 * f
        a = 0.6 * math.sin(math.pi * min(1.0, f * 1.05)) ** 0.8
        S.add(("kopuk7_%d" % k, lambda k=k: m_kopuk(k)), TRS((0, -0.275 + 0.004 * k, z), s=(1, 1, 0.8 + 0.5 * (1 - f))), KOPUK.but(alpha=a * 0.7))
    # uzak kara: alcak yesil tepeler (yalniz iki yanda)
    S.add(("sahil_sirt", lambda: cevre.m_ridge(2600.0, -60.0, 150.0, 7, seg=220, back=500.0)), TRS((-900, 0, 700)), TEPE)
    if semsiyeler:
        semsiye(S, TRS((0, 0, 0)))
        havlu(S, TRS((0.25, 0.02, 0.35), ry(0.25)))
        S.add(("sepet", lambda: m_lathe([(0.0, 0.0), (0.13, 0.0), (0.17, 0.2), (0.155, 0.2), (0.12, 0.02)], 28)), TRS((-0.75, 0.0, 0.45)), SEPET)
        S.add(CYL, TRS((-0.72, 0.22, 0.42), rz(0.3), (0.035, 0.2, 0.035)), Mat(srgb((240, 172, 60)), 0.7))
        for (x, z, r) in ((-9.5, -3.0, 0.4), (8.5, -4.5, -0.3), (15.0, -1.0, 0.1), (-17.0, -5.0, 0.2)):
            semsiye(S, TRS((x, 0, z), ry(r * 5)), egim=r * 0.3)
            havlu(S, TRS((x + 0.9, 0.07, z + 0.5), ry(r)), HAVLU_B)
    if kisi:
        sac = (0.05, 0.03, 0.02)
        insan(S, TRS((-3.2, -0.05, -5.4), ry(2.6)), ust=srgb((232, 226, 214)), alt=srgb((60, 96, 130)), sac=sac, yuru=t * 2.2)
        insan(S, TRS((5.6, -0.02, -6.0), ry(-2.2)), ust=srgb((198, 120, 88)), alt=srgb((70, 74, 88)), sac=(0.12, 0.07, 0.03), yuru=t * 2.0 + 1)
        insan(S, TRS((11.5, -0.1, -8.5), ry(1.2)), ust=srgb((110, 150, 120)), alt=srgb((210, 200, 180)), sac=sac, yuru=t * 1.7 + 2)


def insan(S, T, ust=(0.5, 0.5, 0.5), alt=(0.1, 0.12, 0.2), sac=(0.05, 0.03, 0.02), yuru=0.0, onluk=False, kollar=1.0, uzun_kol=False, eller=None):
    """sivil insan figuru (1,75 m): baretsiz, sacli, kol ve bacak eklemli; yumusak kapsul bicimleri."""
    ten = Mat(srgb((196, 154, 124)), 0.75)
    u, a = Mat(ust, 0.92, pat="kagit", scale=5.0), Mat(alt, 0.92, pat="kagit", scale=5.0)
    sw = math.sin(yuru) * 0.32 if yuru else 0.0
    for s, side in ((-1, sw), (1, -sw)):
        hip = np.array([0.095 * s, 0.93, 0.0])
        diz = hip + np.array([0.0, -0.44, 0.22 * side + 0.02])
        ayak = diz + np.array([0.0, -0.43, 0.18 * side - 0.03 - 0.10 * max(0, -side)])
        S.add(CYL, T @ align(hip, diz, 0.078), a)
        S.add(SPH, T @ TRS(tuple(diz), s=0.072), a)
        S.add(CYL, T @ align(diz, ayak, 0.058), a)
        S.add(SPH, T @ TRS(tuple(ayak + np.array([0, -0.015, 0.06])), s=(0.05, 0.045, 0.13)), Mat(srgb((60, 52, 46)), 0.9))
    S.add(("govde_i", lambda: m_lathe([(0.0, 0.0), (0.155, 0.0), (0.165, 0.1), (0.145, 0.26), (0.175, 0.46), (0.165, 0.56), (0.08, 0.64), (0.0, 0.66)], 32)),
          T @ TRS((0, 0.88, 0), s=(1.05, 1.0, 0.72)), u)
    if onluk:
        S.add(("onluk_i", lambda: m_lathe([(0.19, 0.0), (0.2, 0.15), (0.172, 0.5), (0.185, 0.7), (0.17, 0.86), (0.07, 0.94)], 32)),
              T @ TRS((0, 0.58, 0), s=(1.05, 1.0, 0.8)), Mat(srgb((222, 224, 226)), 0.92, pat="kagit", scale=5.0))
    kol = Mat(srgb((222, 224, 226)), 0.92, pat="kagit", scale=5.0) if onluk else u
    S.add(SPH, T @ TRS((0, 1.425, 0), s=(0.205, 0.072, 0.098)), kol)          # omuz hatti
    for s, side in ((-1, -sw), (1, sw)):
        om = np.array([0.172 * s, 1.415, 0.0])
        dir_ = om + np.array([0.05 * s, -0.28, 0.16 * side])
        el = dir_ + np.array([0.0, -0.25, 0.1 + 0.16 * side])
        if eller is not None:                                             # ((sol el xyz), (sag el xyz)) govde eksenlerinde
            el = np.array(eller[0 if s < 0 else 1], float)
            dir_ = 0.5 * (om + el) + np.array([0.07 * s, -0.10, -0.02])
        S.add(SPH, T @ TRS(tuple(om), s=(0.062, 0.060, 0.062)), kol)
        S.add(CYL, T @ align(om, dir_, 0.052), kol)
        S.add(SPH, T @ TRS(tuple(dir_), s=0.048), kol if (onluk or uzun_kol) else ten)
        S.add(CYL, T @ align(dir_, el, 0.04), kol if (onluk or uzun_kol) else ten)
        S.add(SPH, T @ TRS(tuple(el), s=(0.04, 0.055, 0.045)), ten)
    S.add(CYL, T @ TRS((0, 1.54, 0.0), s=(0.05, 0.12, 0.05)), ten)
    S.add(SPH, T @ TRS((0, 1.67, 0.008), s=(0.085, 0.115, 0.1)), ten)
    S.add(SPH, T @ TRS((0, 1.705, -0.016), s=(0.093, 0.1, 0.104)), Mat(sac, 0.95))


# ================================================================= LABORATUVAR MASASI
TEZGAH = Mat(srgb((92, 98, 104)), 0.85, 0.0, pat="duz", scale=1.0)
AYAK = Mat(srgb((150, 154, 158)), 0.6, 0.5, pat="fircali", scale=2.0)
L_DUVAR = Mat(srgb((104, 116, 124)), 0.95, 0.0, pat="duz", scale=0.5)
L_ZEMIN = Mat(srgb((64, 68, 72)), 0.97, 0.0, pat="beton", scale=0.5)
KURSUN = Mat(srgb((84, 88, 96)), 0.75, 0.6, pat="fircali", scale=3.0)
ALU = Mat(srgb((176, 180, 186)), 0.55, 0.9, pat="fircali", scale=6.0)
KAGIT = Mat(srgb((214, 208, 192)), 0.95, 0.0, pat="kagit", scale=6.0)
SARI = Mat(srgb((206, 160, 40)), 0.75, 0.0, pat="duz", scale=3.0)
KOYU = Mat(srgb((34, 37, 42)), 0.7, 0.1)
BEYAZ = Mat(srgb((206, 208, 210)), 0.75, 0.0, pat="duz", scale=1.0)
BETON = Mat(srgb((142, 140, 134)), 0.95, 0.0, pat="beton", scale=0.8)


def lab_ortam(S, sh=((0, 1.0, 0), 2.6)):
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.8, 0.45))
    S.sun_col = (0.95, 0.95, 1.0)
    S.amb, S.env = 0.7, 0.5
    S.exposure = 1.0
    S.shadow_box = sh
    S.bloom, S.bloom_th = 0.4, 1.6


def lab(S, w=5.0):
    S.add(BOX, TRS((0, -0.05, 0), s=(80, 0.1, 60)), L_ZEMIN)
    S.add(BOX, TRS((0, 3.4, -2.2), s=(80, 7.0, 0.1)), L_DUVAR)
    S.add(BOX, TRS((0, 0.88, 0), s=(w, 0.05, 0.9)), TEZGAH)
    S.add(BOX, TRS((0, 0.8, 0), s=(w - 0.1, 0.1, 0.8)), AYAK)
    for x in (-w / 2 + 0.15, 0, w / 2 - 0.15):
        for z in (-0.35, 0.35):
            S.add(BOX, TRS((x, 0.4, z), s=(0.05, 0.8, 0.05)), AYAK)
    # arka raf ve cihaz kutulari
    S.add(BOX, TRS((0, 1.95, -2.0), s=(5.2, 0.04, 0.35)), AYAK)
    rng = np.random.default_rng(9)
    x = -2.4
    while x < 2.3:
        ww, hh = rng.uniform(0.18, 0.5), rng.uniform(0.14, 0.34)
        S.add(BOX, TRS((x + ww / 2, 1.97 + hh / 2, -2.0), s=(ww, hh, 0.26)), (BEYAZ, KOYU, AYAK, L_DUVAR)[int(rng.integers(0, 4))])
        x += ww + rng.uniform(0.06, 0.25)
    S.light((-1.2, 2.9, 1.2), 5.0, (1.0, 1.0, 0.97), 0.9)
    S.light((1.4, 2.9, 1.2), 5.0, (0.95, 0.98, 1.0), 0.8)


def kaynak(S, T, t, parl=1.0, ayak=True):
    """kucuk kapsul kaynak: kursun kap icinde, agzi +x'e acik; ucta sicak isik noktasi."""
    S.add(("kaynak_kap", lambda: m_lathe([(0.0, -0.07), (0.07, -0.07), (0.07, 0.07), (0.022, 0.07), (0.022, 0.0), (0.0, 0.0)], 40)),
          T @ TRS((0, 0, 0), rz(-math.pi / 2)), KURSUN)
    if ayak:                               # tezgaha (y = 0.905) kadar inen ayak
        h = max(0.02, T[1, 3] - 0.068 - 0.905)
        S.add(BOX, TRS((T[0, 3] - 0.01, 0.905 + h / 2, T[2, 3]), s=(0.10, h, 0.10)), KOYU)
        S.add(BOX, TRS((T[0, 3] - 0.01, 0.915, T[2, 3]), s=(0.17, 0.02, 0.17)), KOYU)
    S.add(SPH, T @ TRS((0.03, 0, 0), s=0.014), Mat((0.9, 0.6, 0.2), 0.5, emi=(2.6 * parl, 1.5 * parl, 0.4 * parl), cast=False))
    p = (T @ np.array([0.07, 0, 0, 1.0]))[:3]
    S.particle(tuple(p), 0.05 * (1 + 0.1 * math.sin(t * 9)), (1.0, 0.7, 0.3, 0.6 * parl), add=True)


def dedektor(S, T, deger=0.3):
    """tasinabilir olcer: sari govde, tutamak, ibreli gosterge (sayisiz), kabloyla bagli prob."""
    S.add(BOX, T @ TRS((0, 0.07, 0), s=(0.24, 0.12, 0.14)), SARI)
    S.add(BOX, T @ TRS((0, 0.165, 0), s=(0.16, 0.02, 0.025)), KOYU)
    for x in (-0.07, 0.07):
        S.add(BOX, T @ TRS((x, 0.145, 0), s=(0.02, 0.05, 0.025)), KOYU)
    S.add(BOX, T @ TRS((-0.03, 0.078, 0.071), s=(0.13, 0.075, 0.006)), Mat(srgb((226, 224, 210)), 0.8, emi=(0.18, 0.17, 0.13)))
    for k in range(7):
        a = math.radians(150 - 20 * k)
        S.add(BOX, T @ TRS((-0.03 + math.cos(a) * 0.05, 0.05 + math.sin(a) * 0.05, 0.0745), rz(a), (0.012, 0.0025, 0.002)), KOYU)
    a = math.radians(150 - 120 * max(0.0, min(1.0, deger)))
    S.add(BOX, T @ TRS((-0.03 + math.cos(a) * 0.024, 0.05 + math.sin(a) * 0.024, 0.076), rz(a), (0.05, 0.003, 0.002)), Mat(srgb((190, 40, 30)), 0.7))
    for k in range(2):
        S.add(CYL, T @ TRS((0.075, 0.095 - 0.045 * k, 0.074), rx(math.pi / 2), (0.014, 0.012, 0.014)), KOYU)
    pts = np.array([(-0.12, 0.07, 0.0), (-0.19, 0.03, 0.02), (-0.26, 0.02, 0.08), (-0.32, 0.03, 0.04)])
    S.add(("ded_kablo", lambda: m_tube(pts, 0.006, 8)), T, KOYU)
    S.add(CYL, T @ TRS((-0.4, 0.03, 0.04), rz(math.pi / 2), (0.024, 0.18, 0.024)), AYAK)


def engel(S, T, tur, hl=0.0):
    e = (0.12 * hl, 0.11 * hl, 0.08 * hl)
    S.add(BOX, T @ TRS((0, 0.012, 0), s=(0.12, 0.024, 0.34)), KOYU)
    if tur == "kagit":
        S.add(BOX, T @ TRS((0, 0.19, 0), s=(0.004, 0.34, 0.34)), KAGIT.but(emi=e))
    elif tur == "alu":
        S.add(BOX, T @ TRS((0, 0.19, 0), s=(0.018, 0.34, 0.34)), ALU.but(emi=e))
    else:
        for k in range(3):
            S.add(BOX, T @ TRS((0, 0.077 + 0.107 * k, 0), s=(0.16, 0.103, 0.34)), KURSUN.but(emi=e))


ALFA_C, BETA_C, GAMA_C = (1.0, 0.45, 0.22), (0.3, 0.65, 1.0), (0.75, 0.45, 1.0)


def alfa(S, p, t, s=0.012, a=1.0):
    for k, v in enumerate(((-1, -1, 1), (1, -1, -1), (-1, 1, -1), (1, 1, 1))):
        c = np.asarray(p) + (ry(t * 5.0)[:3, :3] @ np.array(v, float)) * s * 0.62
        m = atom.PROTON_GLOW if k % 3 == 0 else atom.NEUTRON_GLOW
        S.add(SPH, TRS(tuple(c), s=s), m.but(emi=tuple(x * 0.6 for x in m.emi), alpha=min(1.0, a), cast=False))
    S.particle(tuple(p), s * 4.2, (*ALFA_C, 0.5 * a), add=True)


def beta(S, p, d, s=0.007, a=1.0, iz=9, adim=0.016):
    S.particle(tuple(p), s * 3.2, (*BETA_C, 0.95 * a), add=True)
    for k in range(1, iz):
        S.particle(tuple(np.asarray(p) - np.asarray(d) * adim * k), s * 2.2 * (1 - k / iz), (*BETA_C, 0.55 * a * (1 - k / iz)), add=True)


def gama(S, p0, d, L, t, a=1.0, lam=0.06, amp=0.014, hiz=0.9, n=110, sonum=None, up=(0, 1, 0), s=0.0075):
    """gama isini: ilerleyen isik dalgasi p0 -> p0+d*L. sonum=(L0, k): L0'dan sonra ustel zayiflama."""
    d, up = norm(np.asarray(d, float)), np.asarray(up, float)
    for i in range(n):
        q = L * i / (n - 1)
        aa = a
        if sonum is not None and q > sonum[0]:
            aa *= math.exp(-(q - sonum[0]) / sonum[1])
        if aa < 0.02:
            break
        ph = 2 * math.pi * (q / lam - t * hiz / lam)
        zarf = 0.45 + 0.55 * math.sin(2 * math.pi * (q / (lam * 5) - t * hiz / (lam * 5))) ** 2
        S.particle(tuple(np.asarray(p0) + d * q + up * amp * math.sin(ph) * zarf), s, (*GAMA_C, 0.85 * aa * (0.4 + 0.6 * zarf)), add=True)


# ================================================================= DNA
DNA_OMURGA = Mat(srgb((92, 150, 196)), 0.5, 0.0, emi=(0.03, 0.07, 0.11))
DNA_RENK = [Mat(srgb(c), 0.5, 0.0, emi=tuple(0.10 * x for x in srgb(c))) for c in ((226, 120, 70), (230, 190, 80), (110, 190, 120), (190, 110, 170))]


def dna(S, t, n=46, adim=0.62, R=2.1, tur=10.5, donus=0.18, kopuk=0.0, kopuk_i=23, vurgu=0.0, y0=0.0):
    """cift sarmal, eksen y. kopuk 0..1: kopuk_i. basamagin yarisi ve bir omurga halkasi disari ayrilir."""
    def yer(i, yan):
        a = 2 * math.pi * i / tur + t * donus + (2.4 if yan else 0.0)
        return np.array([math.cos(a) * R, (i - n / 2) * adim + y0, math.sin(a) * R])
    for yan in (0, 1):
        for i in range(n):
            p = yer(i, yan)
            kay = np.zeros(3)
            if kopuk > 0 and yan == 0 and abs(i - kopuk_i) <= 1:
                d = norm(np.array([p[0], 0.15, p[2]]))
                kay = d * kopuk * (1.5 if i == kopuk_i else 0.5)
            e = vurgu if (yan == 0 and abs(i - kopuk_i) <= 1) else 0.0
            m = DNA_OMURGA if e <= 0 else DNA_OMURGA.but(emi=(0.03 + 1.3 * e, 0.07 + 0.5 * e, 0.11 + 0.1 * e))
            S.add(SPH, TRS(tuple(p + kay), s=0.42), m)
            if i + 1 < n:
                q = yer(i + 1, yan)
                if not (kopuk > 0.02 and yan == 0 and kopuk_i - 2 <= i <= kopuk_i + 1):
                    S.add(CYL_LO, align(p, q, 0.24), DNA_OMURGA)
    for i in range(n):
        p, q = yer(i, 0), yer(i, 1)
        m = (p + q) / 2
        r = (i * 7) % 4
        kop = kopuk if abs(i - kopuk_i) <= 0 else 0.0
        kay = norm(np.array([p[0], 0.15, p[2]])) * kop * 1.5
        S.add(CYL_LO, align(p + kay, m + kay, 0.17), DNA_RENK[r])
        S.add(CYL_LO, align(m, q, 0.17), DNA_RENK[r ^ 1])


def dna_ortam(S):
    atom_ortami(S)
    S.bloom, S.bloom_th = 0.55, 1.2
    S.exposure = 1.0


# ================================================================= HASTANE (tomografi, rontgen)
H_BEYAZ = Mat(srgb((204, 206, 208)), 0.7, 0.05, pat="duz", scale=0.6)
H_GRI = Mat(srgb((116, 122, 128)), 0.65, 0.35, pat="fircali", scale=0.8)
H_MASA = Mat(srgb((70, 90, 120)), 0.85, 0.0, pat="duz", scale=0.6)
H_DUVAR = Mat(srgb((132, 150, 158)), 0.95, 0.0, pat="duz", scale=0.5)
H_ZEMIN = Mat(srgb((84, 96, 102)), 0.97, 0.0, pat="beton", scale=0.6)
H_SERIT = Mat(srgb((60, 120, 150)), 0.8, 0.0)


def hastane(S):
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.035, 0.04)
    S.exposure = 0.8
    S.shadow_box = ((0, 1.2, 0), 5.0)
    S.sun_dir = norm((0.3, 0.85, 0.5))
    S.sun_col = (0.8, 0.8, 0.82)
    S.add(BOX, TRS((0, -0.05, 0), s=(14, 0.1, 14)), H_ZEMIN)
    S.add(BOX, TRS((0, 1.5, -3.2), s=(14, 3.0, 0.1)), H_DUVAR)
    S.add(BOX, TRS((0, 0.95, -3.14), s=(14, 0.08, 0.02)), H_SERIT)
    S.add(BOX, TRS((-5.2, 1.5, 0), s=(0.1, 3.0, 14)), H_DUVAR)
    S.add(BOX, TRS((3.6, 1.55, -3.13), s=(1.8, 0.9, 0.04)), Mat(srgb((30, 42, 52)), 0.6, emi=(0.06, 0.09, 0.11)))   # gozlem penceresi
    S.add(BOX, TRS((0, 3.02, 0), s=(14, 0.04, 14)), Mat(srgb((120, 128, 132)), 0.95, 0.0, emi=(0.20, 0.22, 0.23), cast=False))
    for k in range(3):
        p = (-1.8 + k * 1.8, 2.95, 0.0)
        S.add(BOX, TRS(p, s=(1.0, 0.04, 0.5)), Mat((0.9, 0.9, 0.9), 0.5, emi=(1.0, 1.0, 0.97)))
        S.light(p, 6.0, (1.0, 1.0, 0.97), 0.75)


def m_gantri():
    pr = [(0.38, -0.12), (0.46, -0.33), (0.56, -0.36), (0.98, -0.34), (1.04, -0.26), (1.04, 0.26), (0.98, 0.34), (0.56, 0.36), (0.46, 0.33), (0.38, 0.12), (0.38, -0.12)]
    return m_lathe(pr, 96, smooth=False)


def tomografi(S, t, masa_x=0.0, isik=1.0):
    """halka gantri (eksen x), kayan masa, ortulu yatan hasta."""
    S.add(("gantri7", m_gantri), TRS((0, 1.15, 0), rz(math.pi / 2)), H_BEYAZ)
    S.add(("gantri_isik", lambda: m_torus(1.0, 0.014, 96, 8)), TRS((0.362, 1.15, 0), rz(math.pi / 2), (0.72, 1.0, 0.72)),
          Mat((0.2, 0.5, 0.6), 0.5, emi=(0.2 * isik, 0.9 * isik, 1.1 * isik), cast=False))
    S.add(BOX, TRS((0, 0.3, 0), s=(0.62, 0.6, 1.9)), H_BEYAZ)
    S.add(BOX, TRS((1.75, 0.36, 0), s=(1.7, 0.72, 0.5)), H_BEYAZ)
    S.add(BOX, TRS((1.75, 0.08, 0), s=(1.8, 0.16, 0.62)), H_GRI)
    S.add(BOX, TRS((1.35 + masa_x, 0.83, 0), s=(2.3, 0.07, 0.5)), H_MASA)
    ten = Mat(srgb((196, 154, 124)), 0.75)
    X = 0.35 + masa_x
    S.add(SPH, TRS((X, 1.0, 0), s=(0.115, 0.1, 0.085)), ten)
    S.add(SPH, TRS((X - 0.03, 0.985, 0), s=(0.115, 0.1, 0.09)), Mat((0.05, 0.03, 0.02), 0.95))
    S.add(BOX, TRS((X, 0.89, 0), s=(0.3, 0.06, 0.36)), Mat(srgb((214, 216, 216)), 0.95))
    S.add(("ortu7", lambda: m_lathe([(0.0, 0.0), (0.12, 0.02), (0.2, 0.12), (0.2, 0.5), (0.165, 0.95), (0.12, 1.4), (0.1, 1.55), (0.0, 1.6)], 32)),
          TRS((X + 0.16, 0.92, 0), rz(-math.pi / 2), (0.62, 1.0, 1.1)), Mat(srgb((104, 142, 168)), 0.95, pat="kagit", scale=4.0))
    S.add(BOX, TRS((-3.4, 0.5, 1.6), s=(1.1, 1.0, 0.6)), H_BEYAZ)
    S.add(BOX, TRS((-3.4, 1.25, 1.5), s=(0.6, 0.4, 0.05)), KOYU)


def rontgen(S, t, isin=0.0):
    S.add(BOX, TRS((0, 1.3, -2.95), s=(0.5, 1.6, 0.2)), H_GRI)
    S.add(BOX, TRS((0, 1.35, -2.78), s=(0.62, 0.62, 0.12)), H_BEYAZ)
    insan(S, TRS((0, 0, -2.45), ry(math.pi)), ust=srgb((110, 148, 176)), alt=srgb((70, 78, 96)))
    S.add(BOX, TRS((0, 2.3, 0.62), s=(0.14, 1.4, 0.14)), H_GRI)
    S.add(BOX, TRS((0, 1.45, 0.62), s=(0.44, 0.34, 0.4)), H_BEYAZ)
    S.add(BOX, TRS((0, 1.45, 0.37), s=(0.28, 0.28, 0.12)), KOYU)
    S.add(BOX, TRS((0, 2.95, 0.6), s=(0.3, 0.06, 4.0)), H_GRI)
    if isin > 0:
        for k in range(26):
            a, b = math.sin(k * 2.4) * 0.2, math.cos(k * 1.7) * 0.22
            f = (k / 26 + t * 1.1) % 1.0
            S.particle((a * f, 1.42 + b * f, 0.3 - 2.7 * f), 0.034, (*GAMA_C, 0.8 * isin), add=True)


# ================================================================= MEYVE TABAGI (tezgah ustunde)
MUZ = Mat(srgb((226, 184, 62)), 0.8, 0.0, pat="seramik", scale=8.0)
MUZ_U = Mat(srgb((86, 70, 40)), 0.9, 0.0)
HAVUC = Mat(srgb((214, 112, 40)), 0.85, 0.0, pat="seramik", scale=10.0)
YAPRAK_M = Mat(srgb((70, 112, 48)), 0.9, 0.0)
PATATES = Mat(srgb((176, 140, 92)), 0.95, 0.0, pat="toprak", scale=9.0)
TAHTA = Mat(srgb((150, 108, 68)), 0.85, 0.0, pat="ahsap", scale=7.0)


def m_muz(n=40, sides=20):
    """egri, uclarda incelen, hafif koseli muz."""
    C, rad = [], []
    for i in range(n + 1):
        f = i / n
        a = math.radians(200 + 140 * f)
        C.append((math.cos(a) * 0.1, math.sin(a) * 0.1 + 0.1, 0.0))
        rad.append(0.0185 * min(1.0, (math.sin(math.pi * min(max(f, 0.0), 1.0)) * 1.9 + 0.02)) ** 0.7 + 0.003)
    C = np.array(C)
    V = []
    for i in range(n + 1):
        d = norm(C[min(n, i + 1)] - C[max(0, i - 1)])
        nrm = np.array([-d[1], d[0], 0.0])
        row = []
        for j in range(sides + 1):
            a = 2 * math.pi * j / sides
            k = 1.0 + 0.07 * math.cos(5 * a)
            o = (nrm * math.cos(a) + np.array([0, 0, 1.0]) * math.sin(a))
            row.append((C[i] + o * rad[i] * k, o))
        V.append(row)
    tr = []
    for i in range(n):
        for j in range(sides):
            for (p, q) in ((V[i][j], V[i + 1][j]), ):
                A, B_, C_, D = V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]
                for v in (A, B_, C_, A, C_, D):
                    tr.append((*v[0], *v[1]))
    return np.array(tr, np.float32)


def meyveler(S, T):
    S.add(BOX, T @ TRS((0, 0.012, 0), s=(0.62, 0.024, 0.36)), TAHTA)
    for k, (rot, z, y) in enumerate(((0.0, 0.0, 0.0), (0.16, 0.034, 0.003), (-0.14, -0.034, 0.003))):
        M = T @ TRS((-0.14, 0.044 + y, z + 0.02), ry(rot))
        S.add(("muz7", m_muz), M, MUZ)
        for a in (200, 340):
            S.add(SPH, M @ TRS((math.cos(math.radians(a)) * 0.1, math.sin(math.radians(a)) * 0.1 + 0.1, 0), s=0.0075), MUZ_U)
    for k, (x, z, r) in enumerate(((0.12, -0.06, 0.3), (0.14, 0.0, 0.1), (0.12, 0.065, -0.1))):
        M = T @ TRS((x, 0.045, z), ry(r) @ rz(-math.pi / 2))
        S.add(("havuc7", lambda: m_lathe([(0.0, -0.1), (0.006, -0.085), (0.012, -0.03), (0.019, 0.05), (0.021, 0.07), (0.015, 0.085), (0.0, 0.088)], 28)), M @ TRS((0, 0, 0), rx(math.pi)), HAVUC)
        for j in range(5):
            S.add(CYL_LO, M @ align((0, -0.085, 0), (0.016 * math.cos(j * 1.3), -0.145, 0.016 * math.sin(j * 1.3)), 0.0022), YAPRAK_M)
    for (x, z, r, s) in ((-0.03, 0.12, 0.4, 1.0), (0.05, 0.135, 1.2, 0.85), (-0.1, 0.13, 2.0, 0.9)):
        S.add(SPH, T @ TRS((x, 0.024 + 0.026 * s, z), ry(r), (0.042 * s, 0.027 * s, 0.031 * s)), PATATES)


def potasyum(S, T, t, a=1.0, n=26):
    """yiyecekten ara sira cikan kucuk isik kivilcimlari (dogal potasyum-40 bozunmalari)."""
    rng = np.random.default_rng(4)
    for k in range(n):
        x, z = rng.uniform(-0.24, 0.24), rng.uniform(-0.06, 0.14)
        d = norm(rng.normal(0, 1, 3) + np.array([0, 1.4, 0.4]))
        f = (t * 0.45 + rng.uniform(0, 1)) % 1.0
        if f > 0.45:
            continue
        p = (T @ np.array([x, 0.06, z, 1.0]))[:3] + d * f * 0.5
        S.particle(tuple(p), 0.006, (*BETA_C, 0.9 * a * (1 - f / 0.45)), add=True)


# ================================================================= KAMP ATESI (uzaklik benzetmesi)
def ates(S, T, t, guc=1.0):
    ODUN = Mat(srgb((84, 58, 40)), 0.95, 0.0, pat="ahsap", scale=8.0)
    for k in range(6):
        a = k * math.pi / 3
        S.add(CYL, T @ align((math.cos(a) * 0.42, 0.04, math.sin(a) * 0.42), (math.cos(a + 0.3) * 0.05, 0.3, math.sin(a + 0.3) * 0.05), 0.045), ODUN)
    for k in range(12):
        a = k * math.pi / 6
        S.add(SPH, T @ TRS((math.cos(a) * 0.62, 0.05, math.sin(a) * 0.62), ry(k), (0.12, 0.08, 0.1)), Mat(srgb((96, 92, 88)), 0.95, pat="beton", scale=3.0))
    rng = np.random.default_rng(2)
    for k in range(70):
        f = (rng.uniform(0, 1) + t * rng.uniform(0.7, 1.2)) % 1.0
        r = rng.uniform(0, 0.24) * (1 - 0.75 * f)
        a = rng.uniform(0, 6.28) + t * 0.6
        p = (T @ np.array([math.cos(a) * r, 0.12 + f * 0.95, math.sin(a) * r, 1.0]))[:3]
        c = (1.0, 0.62 - 0.35 * f, 0.18 - 0.1 * f)
        S.particle(tuple(p), 0.15 * (1 - 0.6 * f), (*c, 0.34 * guc * (1 - f) ** 0.8), kind=1, seed=k * 0.4 + f, rot=k, add=True)
    for k in range(18):
        f = (rng.uniform(0, 1) + t * 0.5) % 1.0
        p = (T @ np.array([math.sin(k * 2.1 + t) * 0.3 * f, 0.5 + f * 1.8, math.cos(k * 1.3 + t) * 0.3 * f, 1.0]))[:3]
        S.particle(tuple(p), 0.012, (1.0, 0.6, 0.2, 0.9 * (1 - f)), add=True)
    S.light(tuple((T @ np.array([0, 0.6, 0, 1.0]))[:3]), 6.0, (1.0, 0.55, 0.22), (2.2 + 0.25 * math.sin(t * 11) + 0.2 * math.sin(t * 7.3)) * guc)
