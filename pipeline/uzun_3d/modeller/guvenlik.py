"""Bolum 8 modelleri: katlari acilan sogan, tencere, kontrol odasi, ayri pompa odalari (biri su altinda), batarya odasi,
itfaiye araci + tasinabilir pompa (2026-12-19). Logo, marka ve yazi yok."""
import math
import numpy as np
from gercekci import *
from gercekci import Q, Q2
import birincil as bi
import santral
import doz as DZ
import acil as AC

clamp01, sm = AC.clamp01, AC.sm

# ================================================================= SOGAN
KABUK = Mat(srgb((168, 104, 52)), 0.62, 0.0, pat="kagit", scale=14.0)
KATLAR = [Mat(srgb((214, 196, 160)), 0.5, 0.0, pat="kagit", scale=10.0), Mat(srgb((216, 206, 180)), 0.48, 0.0, pat="kagit", scale=10.0),
          Mat(srgb((206, 210, 176)), 0.46, 0.0, pat="kagit", scale=10.0)]
GOBEK = Mat(srgb((190, 206, 140)), 0.45, 0.0, pat="kagit", scale=10.0)
KOK = Mat(srgb((150, 128, 92)), 0.95)
R_KAT = (0.060, 0.054, 0.044, 0.033)           # dis kabuk + uc kat
R_GOB = 0.021


def prof(r, sivri=1.0):
    """sogan profili: basik kure, ustte sivrilen boyun (merkez y=0)."""
    out = []
    for a in np.linspace(0.06, math.pi - 0.10, 34):
        rr, y = r * math.sin(a), -r * 0.88 * math.cos(a)
        f = max(0.0, (a - 2.35) / 0.8)
        y += sivri * r * 0.75 * f * f
        out.append((rr, y))
    return out


def sogan(S, T, ac=(0, 0, 0, 0), parla=0.0):
    """ac[i] 0..1: i. katin iki yarisi yana acilip tezgaha kase gibi yatar. T: tezgah ustu, sogan tabani."""
    y0 = R_KAT[0] * 0.88
    R_ = R_KAT + (R_GOB,)
    for i in range(4):                                  # kat acildikca ic kisim tahtaya oturur
        y0 -= sm(ac[i]) * (R_[i] - R_[i + 1]) * 0.88
    X = (0.335, 0.235, 0.150, 0.085)
    for i, r in enumerate(R_KAT):
        m = KABUK if i == 0 else KATLAR[i - 1]
        a = sm(ac[i])
        for s in (-1, 1):
            p0, p1 = (0.0, math.pi) if s > 0 else (math.pi, 2 * math.pi)
            th = 0.0012 if i == 0 else 0.0042
            x = s * X[i] * a
            y = y0 + (r * 0.98 - y0) * a + math.sin(math.pi * a) * 0.055
            z = (0.03 * (i % 2) - 0.01) * a
            # yarim kabugun disa bakan yonu ry ile +x/-x'e cevrilir, sonra rz ile agzi yukari bakar
            S.add(("sogan_%d_%d" % (i, s), lambda r=r, th=th, p0=p0, p1=p1: bi.m_kabuk(prof(r), th, p0, p1, 48)),
                  T @ TRS((x, y, z), rz(-s * math.pi / 2 * a) @ ry(math.pi / 2)), m)
    g = GOBEK if parla <= 0 else GOBEK.but(emi=(0.30 * parla, 0.26 * parla, 0.08 * parla))
    S.add(("sogan_gobek", lambda: m_lathe([(0.0, -R_GOB * 0.88)] + prof(R_GOB, 1.8) + [(0.0, R_GOB * 1.9)], 40)), T @ TRS((0, y0, 0)), g)
    k = 1 - sm(ac[0] * 3)
    if k > 0.02:
        S.add(CYL_LO, T @ TRS((0, y0 + R_KAT[0] * 1.55, 0), s=(0.006 * k, 0.03 * k, 0.006 * k)), KABUK)
        for j in range(12):
            aa = j * 0.52
            S.add(CYL_LO, T @ align((0, 0.004, 0), (math.cos(aa) * 0.016, 0.001, math.sin(aa) * 0.016), 0.0009), KOK)


BICAK = Mat(srgb((170, 174, 180)), 0.4, 0.9, pat="fircali", scale=6.0)
TAHTA = Mat(srgb((150, 108, 68)), 0.8, 0.0, pat="ahsap", scale=4.0)


def dograma(S, T):
    S.add(BOX, T @ TRS((0.0, 0.011, 0.0), s=(0.92, 0.022, 0.34)), TAHTA)
    S.add(BOX, T @ TRS((0.30, 0.0245, 0.125), ry(0.12), s=(0.17, 0.003, 0.028)), BICAK)
    S.add(BOX, T @ TRS((0.435, 0.029, 0.109), ry(0.12), s=(0.10, 0.014, 0.022)), Mat(srgb((40, 34, 30)), 0.7))


TENCERE = Mat(srgb((158, 162, 168)), 0.42, 0.9, pat="fircali", scale=4.0)


def tencere(S, T):
    S.add(("tencere", lambda: m_lathe([(0.0, 0.0), (0.112, 0.0), (0.118, 0.008), (0.118, 0.125), (0.123, 0.13), (0.114, 0.132), (0.110, 0.125),
                                       (0.110, 0.012), (0.0, 0.010)], 64)), T, TENCERE)
    S.add(CYL, T @ TRS((0, 0.095, 0), s=(0.109, 0.004, 0.109)), Mat(srgb((120, 138, 146)), 0.35, 0.0, pat="su", scale=12.0))
    for s in (-1, 1):
        arc = np.array([(s * (0.118 + 0.03 * math.sin(math.pi * k / 10)), 0.105, -0.035 + 0.07 * k / 10) for k in range(11)])
        S.add(("ten_kulp_%d" % s, lambda a=arc: m_tube(a, 0.006, 10)), T, Mat(srgb((40, 40, 44)), 0.7))


def buhar_yumusak(S, p, t, guc=1.0, r=0.075, h=0.34, n=150, size=0.034, seed=5):
    """tencerenin ustunde ince, yavas yukselen buhar."""
    if guc <= 0.01:
        return
    rng = np.random.default_rng(seed)
    for k in range(n):
        ph = (k / n + t * 0.16) % 1.0
        a, q = rng.uniform(0, 6.28), math.sqrt(rng.uniform()) * r
        x = math.cos(a) * q * (1 + 0.5 * ph) + 0.02 * math.sin(t * 0.8 + k) * ph
        z = math.sin(a) * q * (1 + 0.5 * ph)
        S.particle((p[0] + x, p[1] + ph * h, p[2] + z), size * (0.6 + 1.3 * ph), (0.9, 0.92, 0.95, 0.13 * guc * min(1, ph * 6) * (1 - ph) ** 2.0),
                   kind=1, seed=k * 0.41, rot=k * 1.7)


# ================================================================= KONTROL ODASI
PANO = Mat(srgb((86, 98, 104)), 0.8, 0.1, pat="boya", scale=2.0)
PANO_K = Mat(srgb((52, 60, 66)), 0.85, 0.1, pat="boya", scale=2.0)
KD_DUVAR = Mat(srgb((74, 80, 86)), 0.95, 0.0, pat="duz", scale=0.6)
KD_ZEMIN = Mat(srgb((58, 62, 68)), 0.95, 0.0, pat="kagit", scale=3.0)
MASA = Mat(srgb((104, 98, 90)), 0.8, 0.0, pat="duz", scale=1.0)
CAM_K = Mat(srgb((14, 20, 26)), 0.55, 0.0)
KADRAN = Mat(srgb((196, 198, 192)), 0.8)
IBRE = Mat(srgb((170, 40, 30)), 0.7)


def _lamba(S, T, c, g=1.0, s=0.022):
    S.add(BOX, T @ TRS((0, 0, 0), s=(s * 1.6, s, 0.012)), Mat((0.05, 0.05, 0.05), 0.6, emi=tuple(x * g for x in c)))


YESIL, TURUNCU, KIRMIZI, MAVI = (0.06, 0.75, 0.22), (1.1, 0.55, 0.08), (1.3, 0.12, 0.08), (0.12, 0.55, 0.95)


def pano(S, T, w, t, alarm=0.0, seed=0):
    """dik pano: ustte alarm kutucuklari, ortada kadranlar ve ekranlar, altta lamba sirasi; onde egik konsol."""
    S.add(BOX, T @ TRS((0, 1.35, 0), s=(w, 2.7, 0.35)), PANO)
    S.add(BOX, T @ TRS((0, 2.36, 0.185), s=(w * 0.94, 0.46, 0.02)), PANO_K)
    rng = np.random.default_rng(seed)
    n = int(w / 0.15)
    for j in range(3):
        for i in range(n):
            x = -w * 0.46 + (i + 0.5) * w * 0.92 / n
            yan = alarm > 0 and rng.uniform() < 0.55
            g = alarm * (0.45 + 0.55 * (math.sin(t * 6.0 + j) > -0.2)) if yan else 0.0
            S.add(BOX, T @ TRS((x, 2.22 + j * 0.14, 0.2), s=(0.125, 0.115, 0.012)),
                  Mat(srgb((120, 122, 116)), 0.8, emi=tuple(c * g * 0.7 for c in (KIRMIZI if rng.uniform() < 0.4 else TURUNCU))))
    m = max(1, int(w / 1.5))
    for i in range(m):
        x = -w / 2 + (i + 0.5) * w / m
        S.add(BOX, T @ TRS((x - 0.28, 1.72, 0.185), s=(0.74, 0.5, 0.03)), CAM_K)
        c = KIRMIZI if alarm > 0.5 and i % 2 == 0 else MAVI                  # ekranda egri cizgisi
        pr = None
        for q in range(15):
            f = q / 14
            y = 0.05 * math.sin(f * 7 + seed + i * 2 + t * 0.4) - alarm * 0.22 * sm(f * 1.4) + 0.08 * alarm
            p = np.array([x - 0.28 - 0.31 + 0.62 * f, 1.73 + y, 0.206])
            if pr is not None:
                S.add(BOX, T @ TRS(tuple((p + pr) / 2), rz(math.atan2(p[1] - pr[1], p[0] - pr[0])), (np.linalg.norm(p - pr) * 1.05, 0.010, 0.004)),
                      Mat((0.02, 0.02, 0.02), 0.6, emi=tuple(v * 0.9 for v in c)))
            pr = p
        for k in range(2):                                                    # yuvarlak kadranlar
            px, py = x + 0.28 + k * 0.23, 1.84
            for kk in range(2):
                yy = py - kk * 0.24
                S.add(CYL, T @ TRS((px, yy, 0.19), rx(math.pi / 2), (0.092, 0.03, 0.092)), KADRAN)
                val = 0.9 + 0.12 * math.sin(t * 0.7 + i + k * 2 + kk) - alarm * 1.5 * ((k + kk) % 2 == 0)
                S.add(BOX, T @ TRS((px + 0.035 * math.sin(-val), yy + 0.035 * math.cos(val), 0.209), rz(val), (0.007, 0.075, 0.004)), IBRE)
        for q in range(10):
            x2 = x - 0.62 + q * 0.135
            _lamba(S, T @ TRS((x2, 1.30, 0.19)), YESIL if (q + i + seed) % 4 else TURUNCU, 0.8)
            S.add(CYL_LO, T @ TRS((x2, 1.20, 0.20), rx(math.pi / 2), (0.02, 0.05, 0.02)), PANO_K)
    E = T @ TRS((0, 0.98, 0.50), rx(0.32))                                    # egik konsol
    S.add(BOX, E @ TRS((0, 0, 0), s=(w, 0.06, 0.72)), PANO_K)
    S.add(BOX, T @ TRS((0, 0.44, 0.45), s=(w, 0.88, 0.5)), PANO)
    for i in range(int(w / 0.13)):
        x = -w / 2 + 0.09 + i * 0.13
        for j in range(3):
            r = (i * 7 + j * 3 + seed) % 6
            if r < 3:
                S.add(CYL_LO, E @ TRS((x, 0.045, -0.2 + j * 0.2), s=(0.018, 0.04, 0.018)), Mat(srgb(((40, 42, 46), (150, 40, 34), (190, 186, 170))[r]), 0.7))
            elif r < 5:
                S.add(BOX, E @ TRS((x, 0.036, -0.2 + j * 0.2), s=(0.035, 0.012, 0.03)),
                      Mat((0.05, 0.05, 0.05), 0.6, emi=tuple(v * 0.6 for v in (YESIL, TURUNCU)[r - 3])))


def kontrol_odasi(t, alarm=0.0, isik=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.3, 0.85, 0.5))
    S.sun_col = (0.34, 0.38, 0.46)
    S.amb, S.env = 0.50, 0.34
    S.exposure = 1.15
    S.shadow_box = ((0, 1.2, 0), 5.0)
    S.bloom, S.bloom_th = 0.22, 1.4
    S.add(BOX, TRS((0, -0.05, 0), s=(16, 0.1, 13)), KD_ZEMIN)
    S.add(BOX, TRS((0, 1.9, -4.2), s=(16, 3.8, 0.2)), KD_DUVAR)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 6.2, 1.9, 0), s=(0.2, 3.8, 13)), KD_DUVAR)
    S.add(BOX, TRS((0, 3.85, 0), s=(16, 0.1, 13)), Mat(srgb((60, 64, 70)), 0.95))
    pano(S, TRS((0, 0, -3.4)), 5.2, t, alarm, 1)
    pano(S, TRS((-4.1, 0, -2.0), ry(0.72)), 3.2, t, alarm, 4)
    pano(S, TRS((4.1, 0, -2.0), ry(-0.72)), 3.2, t, alarm, 7)
    for k in range(4):                                                         # los tavan lambalari
        p = (-3.6 + 2.4 * k, 3.72, -0.6)
        S.add(BOX, TRS(p, s=(1.3, 0.05, 0.3)), Mat((0.5, 0.5, 0.5), 0.5, emi=tuple(isik * c for c in (0.8, 0.82, 0.8))))
        S.light((p[0], 3.4, p[2]), 6.5, (0.95, 0.97, 1.0), 0.55 * isik)
    S.light((0, 2.0, -2.2), 4.0, (0.35, 0.6, 0.9), 0.35)
    if alarm > 0:
        S.light((0, 2.4, -2.4), 5.0, (1.0, 0.4, 0.15), 0.5 * alarm * (0.6 + 0.4 * math.sin(t * 6.0)))
    S.add(BOX, TRS((0.3, 0.74, 0.15), s=(2.9, 0.05, 0.8)), MASA)                # gorevli masasi
    for x in (-1.0, 1.6):
        S.add(BOX, TRS((x, 0.36, 0.15), s=(0.06, 0.72, 0.7)), MASA)
    for x in (-0.45, 0.35, 1.15):
        S.add(BOX, TRS((x, 1.0, 0.0), rx(-0.1), (0.62, 0.38, 0.035)), CAM_K)
        S.add(BOX, TRS((x, 0.8, -0.02), s=(0.08, 0.1, 0.08)), PANO_K)
        for j in range(4):
            S.add(BOX, TRS((x - 0.1 + 0.05 * ((j * 3) % 4), 0.90 + j * 0.06, 0.028), rx(-0.1), (0.34 - 0.05 * j, 0.016, 0.004)),
                  Mat((0.02, 0.02, 0.02), 0.6, emi=tuple(c * 0.55 for c in (MAVI if j % 2 else YESIL))))
    S.add(BOX, TRS((1.0, 0.775, 0.38), ry(0.2), (0.3, 0.02, 0.22)), Mat(srgb((196, 190, 172)), 0.9, pat="kagit", scale=6.0))   # yordam kitabi
    DZ.insan(S, TRS((-1.45, 0, -1.35), ry(math.pi - 0.25)), ust=srgb((70, 98, 128)), alt=srgb((44, 48, 60)), yuru=0.15 * math.sin(t * 0.5))
    DZ.insan(S, TRS((1.75, 0, 0.75), ry(math.pi + 0.35)), ust=srgb((108, 116, 110)), alt=srgb((50, 48, 52)), sac=(0.10, 0.07, 0.05))
    return S


# ================================================================= AYRI POMPA ODALARI (kesit)
SEL = Mat(srgb((64, 92, 104)), 0.6, 0.0, pat="su", scale=0.8, alpha=0.72)


def ayri_odalar(t, su=1.0, sol_durur=True):
    """ortada kalin beton duvar; solda su baskini (pompa durmus), sagda kuru oda (pompa calisiyor)."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.3, 0.75, 0.6))
    S.sun_col = (0.9, 0.92, 0.95)
    S.amb, S.env = 0.42, 0.3
    S.exposure = 0.85
    S.shadow_box = ((0, 2, 0), 11.0)
    S.add(BOX, TRS((0, -0.25, 0), s=(18.2, 0.5, 8.4)), AC.ZEMIN_MAT)
    S.add(BOX, TRS((0, 3.0, -4.2), s=(19.4, 6.6, 0.6)), AC.DUVAR_A)
    for x, w in ((-9.4, 0.6), (0.0, 1.2), (9.4, 0.6)):
        S.add(BOX, TRS((x, 3.0, -0.0), s=(w, 6.6, 8.4)), AC.DUVAR_A)
    for s in (-1, 1):
        T = TRS((s * 4.9 - 0.3, 0.0, -0.6))
        calis = s > 0 or not sol_durur
        AC.yatay_pompa(S, T, t, calisiyor=calis)
        bi.boru(S, "ao_%d" % s, [(s * 4.9 + 1.4, 3.3, -0.6), (s * 4.9 + 1.4, 5.2, -0.6), (s * 4.9 + 1.4, 5.2, -3.8)], 0.26, bi.CELIK, rr=0.5)
        bi.boru(S, "aoe_%d" % s, [(s * 4.9 + 2.7, 1.05, -0.6), (s * 4.9 + 3.3, 1.05, -0.6), (s * 4.9 + 3.3, 1.05, -3.8)], 0.3, bi.CELIK, rr=0.4)
        p = (s * 4.7, 5.9, 0.5)
        g = 1.0 if s > 0 else 0.55
        S.add(BOX, TRS(p, s=(1.8, 0.1, 0.5)), Mat((0.9, 0.9, 0.9), 0.5, emi=(1.8 * g, 1.8 * g, 1.7 * g)))
        S.light((p[0], 5.4, p[2]), 13.0, (1.0, 0.98, 0.94), 0.9 * g)
    if su > 0.01:
        h = 1.55 * su
        S.add(BOX, TRS((-4.85, h / 2, 0.0), s=(8.45, h, 8.3)), SEL)
    santral.human(S, TRS((7.6, 0.0, 2.4), ry(-2.6)), col=srgb((60, 90, 140)))
    return S


# ================================================================= BATARYA ODASI
HUCRE = Mat(srgb((120, 138, 148)), 0.55, 0.0, pat="duz", scale=2.0)
HUCRE_K = Mat(srgb((46, 50, 56)), 0.75)
RAF = Mat(srgb((150, 132, 70)), 0.7, 0.2, pat="boya", scale=2.0)
BAKIR = Mat(srgb((172, 104, 62)), 0.5, 0.8, pat="fircali", scale=6.0)


def batarya_odasi(t, guc=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.35, 0.8, 0.5))
    S.sun_col = (0.5, 0.52, 0.56)
    S.amb, S.env = 0.42, 0.3
    S.exposure = 1.0
    S.shadow_box = ((0, 1.2, 0), 6.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(16, 0.1, 12)), AC.ZEMIN_MAT)
    S.add(BOX, TRS((0, 2.2, -3.6), s=(16, 4.4, 0.3)), AC.DUVAR_A)
    S.add(BOX, TRS((-6.2, 2.2, 0), s=(0.3, 4.4, 12)), AC.DUVAR_A)
    for (z, kat) in ((-2.4, 2), (0.2, 1)):
        for j in range(kat):
            y = 0.42 + j * 0.95
            S.add(BOX, TRS((0.2, y - 0.05, z), s=(10.4, 0.08, 0.74)), RAF)
            for i in range(20):
                x = -4.75 + i * 0.52
                S.add(BOX, TRS((x, y + 0.29, z), s=(0.44, 0.58, 0.6)), HUCRE)
                S.add(BOX, TRS((x, y + 0.60, z), s=(0.46, 0.06, 0.62)), HUCRE_K)
                for s in (-1, 1):
                    S.add(CYL_LO, TRS((x, y + 0.66, z + s * 0.17), s=(0.03, 0.08, 0.03)), BAKIR)
                if i < 19:
                    S.add(BOX, TRS((x + 0.26, y + 0.69, z + (0.17 if i % 2 else -0.17)), s=(0.54, 0.02, 0.06)), BAKIR)
        for i in range(6):
            S.add(BOX, TRS((-4.9 + i * 2.05, (0.42 + (kat - 1) * 0.95) / 2, z), s=(0.08, 0.42 + (kat - 1) * 0.95, 0.7)), RAF)
    S.add(BOX, TRS((-5.4, 1.1, -3.0), s=(0.9, 2.2, 0.7)), PANO)
    for i in range(3):
        _lamba(S, TRS((-5.62 + i * 0.22, 1.7, -2.64)), YESIL if guc > 0.3 else KIRMIZI, 1.0, 0.05)
    for k in range(3):                                                         # acil durum aydinlatmasi: az ve sicak
        p = (-4.0 + 4.0 * k, 3.9, -1.0)
        S.add(BOX, TRS(p, s=(0.5, 0.12, 0.2)), Mat((0.5, 0.5, 0.5), 0.5, emi=(1.2, 1.0, 0.65)))
        S.light((p[0], 3.6, p[2]), 7.0, (1.0, 0.85, 0.6), 0.85)
    santral.human(S, TRS((3.9, 0.0, 1.9), ry(-2.5)), col=srgb((60, 90, 140)))
    return S


# ================================================================= ITFAIYE ARACI + TASINABILIR POMPA (metre; arac +x'e bakar)
KIRMIZI_B = Mat(srgb((150, 34, 28)), 0.5, 0.1, pat="boya", scale=1.0)
LASTIK = Mat(srgb((26, 26, 28)), 0.95)
CAM_A = Mat(srgb((28, 36, 44)), 0.35, 0.0)
PANJUR = Mat(srgb((160, 164, 168)), 0.55, 0.7, pat="fircali", scale=3.0)
HORTUM = Mat(srgb((186, 168, 120)), 0.9, 0.0, pat="kagit", scale=4.0)


def itfaiye(S, T, t=0.0, cakar=1.0):
    S.add(BOX, T @ TRS((0, 0.75, 0), s=(8.2, 0.35, 2.2)), santral.CELIK_KOYU)
    S.add(("itf_kabin", lambda: santral.m_chamfer_box(2.3, 2.1, 2.5, 0.16)), T @ TRS((2.95, 1.95, 0)), KIRMIZI_B)
    S.add(BOX, T @ TRS((4.105, 2.35, 0), s=(0.03, 0.8, 2.1)), CAM_A)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((3.15, 2.35, s * 1.255), s=(1.3, 0.75, 0.02)), CAM_A)
        for k in range(3):
            S.add(BOX, T @ TRS((-3.1 + k * 1.75, 1.95, s * 1.255), s=(1.55, 1.6, 0.03)), PANJUR)
        S.add(BOX, T @ TRS((-0.9, 1.02, s * 1.26), s=(6.4, 0.12, 0.02)), Mat(srgb((200, 196, 180)), 0.7))
        S.add(SPH, T @ TRS((4.1, 1.25, s * 0.85), s=(0.05, 0.13, 0.16)), Mat((0.5, 0.5, 0.45), 0.5, emi=(1.6, 1.5, 1.2)))
        for x in (2.7, -1.6, -2.9):
            S.add(CYL, T @ TRS((x, 0.52, s * 1.02), rx(math.pi / 2), (0.52, 0.34, 0.52)), LASTIK)
            S.add(CYL, T @ TRS((x, 0.52, s * 1.20), rx(math.pi / 2), (0.26, 0.04, 0.26)), PANJUR)
    S.add(("itf_kasa", lambda: santral.m_chamfer_box(5.9, 2.1, 2.5, 0.1)), T @ TRS((-1.3, 1.95, 0)), KIRMIZI_B)
    for s in (-0.35, 0.35):
        S.add(CYL_LO, T @ align((-4.0, 3.25, s), (2.2, 3.25, s), 0.04), PANJUR)
    for k in range(14):
        S.add(CYL_LO, T @ align((-3.8 + k * 0.45, 3.25, -0.35), (-3.8 + k * 0.45, 3.25, 0.35), 0.025), PANJUR)
    for s in (-1, 1):
        on = cakar * max(0.0, math.sin(t * 7 + s * 1.5)) ** 2
        S.add(BOX, T @ TRS((2.9, 3.1, s * 0.75), s=(0.35, 0.18, 0.5)), Mat(srgb((30, 50, 110)), 0.5, emi=(0.15 * on, 0.45 * on, 1.8 * on)))


def seyyar_pompa(S, T, t=0.0):
    """kizakli tasinabilir pompa: motor kutusu, pompa govdesi, agizlar."""
    S.add(BOX, T @ TRS((0, 0.35, 0), s=(2.8, 0.14, 1.4)), santral.CELIK_KOYU)
    for s in (-1, 1):
        S.add(CYL, T @ TRS((-0.2, 0.34, s * 0.8), rx(math.pi / 2), (0.34, 0.2, 0.34)), LASTIK)
    S.add(("sp_kutu", lambda: santral.m_chamfer_box(1.6, 1.1, 1.2, 0.06)), T @ TRS((-0.5, 0.98, 0)), Mat(srgb((186, 142, 40)), 0.6, 0.1, pat="boya"))
    S.add(CYL, T @ TRS((0.75, 0.85, 0), rz(math.pi / 2), (0.42, 0.45, 0.42)), bi.CELIK)
    S.add(CYL, T @ TRS((0.75, 0.75, 0.6), rx(math.pi / 2), (0.14, 0.7, 0.14)), bi.CELIK)
    S.add(CYL, T @ TRS((1.15, 0.85, 0), rz(math.pi / 2), (0.16, 0.5, 0.16)), bi.CELIK)
    S.add(CYL_LO, T @ TRS((-1.0, 1.8, 0.3), s=(0.06, 0.6, 0.06)), santral.CELIK_KOYU)


def hortum(S, key, pts, r=0.09):
    P = bi.yumusak_yol([np.array(p, float) for p in pts], 1.2)
    S.add(("hortum_" + key, lambda: m_tube(np.array(P), r, 12)), np.eye(4), HORTUM)
