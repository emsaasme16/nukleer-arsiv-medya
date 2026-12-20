"""Three Mile Island anlatimi: gosterge yakin plani, acik takili tahliye vanasi (kesit), su seviyesi dusen kap, kisilan su
hatti. Olculer sade ve temsili (kaynakta yok). Logo ve yazi yok; etiketleri konu betigi basar (2026-12-20)."""
import math
import numpy as np
from gercekci import *
import yakit
import guvenlik as gv

GOVDE = Mat(srgb((150, 156, 162)), 0.5, 0.35, pat="fircali", scale=0.8)
KESIT_M = Mat(srgb((196, 132, 78)), 0.7, 0.0)
IC = Mat(srgb((88, 96, 104)), 0.7, 0.2)
DISK = Mat(srgb((214, 168, 64)), 0.5, 0.2)
MIL = Mat(srgb((176, 180, 186)), 0.35, 0.8)
YAY_M = Mat(srgb((70, 120, 160)), 0.5, 0.4)
ZEM = Mat(srgb((70, 74, 80)), 0.95, 0.0, pat="beton", scale=0.4)
DUVAR = Mat(srgb((92, 97, 102)), 0.95, 0.0, pat="beton", scale=0.3)

def clamp(x): return max(0.0, min(1.0, x))


P_KAPALI, P_ACIK = (-0.24, 1.55, 0.06), (0.24, 1.55, 0.06)


def _ic(S, poz=1.0):
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.018, 0.026)
    S.sun_dir = norm((-0.45, 0.7, 0.6))
    S.sun_col = (1.0, 1.0, 1.02)
    S.amb, S.env, S.exposure = 0.45, 0.3, poz
    S.ssao = 0.0


# ----------------------------------------------------------------- gosterge
def gosterge(t, yanan="kapali", alarm=0.0, seviye=None):
    """yakin plan: pano uzerinde iki buyuk lamba (solda kapali, sagda acik) + cevrede kadranlar, dugmeler."""
    S = Sahne()
    _ic(S, 1.05)
    S.sun_col = (0.5, 0.54, 0.6)
    S.bloom, S.bloom_th = 0.22, 1.4
    S.shadow_box = ((0, 1.4, 0), 2.0)
    S.add(BOX, TRS((0, 1.5, -0.1), s=(4.0, 3.4, 0.2)), gv.PANO)
    S.add(BOX, TRS((0, 1.5, 0.01), s=(1.06, 0.64, 0.03)), gv.PANO_K)
    for (x, _, _), ad, c in ((P_KAPALI, "kapali", (0.08, 0.80, 0.26)), (P_ACIK, "acik", (1.15, 0.22, 0.10))):
        on = ad == yanan
        S.add(BOX, TRS((x, 1.5, 0.03), s=(0.44, 0.50, 0.04)), gv.CAM_K)
        S.add(CYL, TRS((x, 1.55, 0.06), rx(math.pi / 2), (0.145, 0.05, 0.145)), MIL)
        S.add(SPH, TRS((x, 1.55, 0.075), s=(0.12, 0.12, 0.07)),
              Mat(tuple(0.12 * k + 0.02 for k in c), 0.35, emi=tuple(k * (0.9 if on else 0.02) for k in c)))
        if on:
            S.light((x, 1.55, 0.45), 1.6, c, 0.9)
    for k in range(6):                                                         # ust kadranlar
        x = -1.0 + k * 0.4
        S.add(CYL, TRS((x, 2.12, 0.02), rx(math.pi / 2), (0.14, 0.04, 0.14)), gv.KADRAN)
        v = 0.8 * math.sin(k * 1.7) + 0.06 * math.sin(t * 2 + k)
        S.add(BOX, TRS((x + 0.05 * math.sin(-v), 2.12 + 0.05 * math.cos(v), 0.045), rz(v), (0.012, 0.11, 0.006)), gv.IBRE)
    for j in range(4):
        for k in range(12):
            x = -1.1 + k * 0.2
            r = (k * 5 + j * 3) % 7
            if r < 4:
                S.add(CYL_LO, TRS((x, 1.0 - j * 0.17, 0.04), rx(math.pi / 2), (0.034, 0.07, 0.034)),
                      Mat(srgb(((46, 48, 54), (150, 46, 38), (196, 190, 172), (60, 92, 130))[r]), 0.7))
            else:
                on = alarm > 0 and math.sin(t * 6 + k + j) > 0.2
                S.add(BOX, TRS((x, 1.0 - j * 0.17, 0.02), s=(0.07, 0.04, 0.03)),
                      Mat((0.05, 0.05, 0.05), 0.6, emi=tuple(v * (0.8 if on else 0.35) for v in (gv.TURUNCU if r > 5 else gv.YESIL))))
    for k in range(12):                                                        # alarm kutucuklari
        on = alarm * (0.5 + 0.5 * (math.sin(t * 6 + k * 1.3) > 0)) if k % 2 else 0.0
        S.add(BOX, TRS((-1.1 + k * 0.2, 2.45, 0.02), s=(0.17, 0.14, 0.03)),
              Mat(srgb((128, 130, 124)), 0.8, emi=tuple(v * 0.55 * on for v in gv.TURUNCU)))
    if seviye is not None:                                                     # sagda su seviyesi gostergesi
        S.add(BOX, TRS((0.78, 1.5, 0.03), s=(0.26, 0.64, 0.04)), gv.CAM_K)
        S.add(BOX, TRS((0.78, 1.21 + 0.29 * seviye, 0.055), s=(0.14, 0.58 * seviye, 0.02)),
              Mat((0.02, 0.05, 0.08), 0.6, emi=(0.08, 0.45, 0.75)))
    S.light((0.4, 2.2, 1.6), 4.0, (0.95, 0.97, 1.0), 0.8)
    return S


# ----------------------------------------------------------------- tahliye vanasi (kesit)
def _yari(S, key, ro, ri, y0, y1, mat, T=np.eye(4)):
    S.add((key, lambda: yakit.m_arc_tube(ro, ri, 0, math.pi, 40)), T @ TRS((0, (y0 + y1) / 2, 0), ry(math.pi), (1, y1 - y0, 1)), mat)


def vana_sahne(t, acik=1.0, akis=1.0, titre=0.0):
    """arka yarisi duran vana: alttan buhar gelir; disk kalkiksa saga cikar. acik 0..1."""
    S = Sahne()
    _ic(S, 1.0)
    S.parca_maskesiz = True
    S.shadow_box = ((0, 1.2, 0), 5.0)
    S.add(BOX, TRS((0, -3.2, 0), s=(30, 0.2, 30)), ZEM)
    S.add(BOX, TRS((0, 4, -6), s=(30, 16, 0.4)), DUVAR)
    for x in (-4.2, 4.6):
        S.add(CYL, TRS((x, 2, -5.0), s=(0.32, 12, 0.32)), GOVDE)
    for y in (-1.6, 3.8):
        S.add(CYL, TRS((0, y, -5.2), rz(math.pi / 2), (0.22, 24, 0.22)), GOVDE)
    # giris borusu, govde, oturma yuzeyi
    _yari(S, "tv_giris", 0.62, 0.48, -3.1, -0.1, GOVDE)
    _yari(S, "tv_flans", 0.95, 0.48, -0.75, -0.5, GOVDE)
    _yari(S, "tv_oturma", 1.15, 0.46, -0.12, 0.12, KESIT_M)
    _yari(S, "tv_govde", 1.15, 0.95, 0.1, 2.1, GOVDE)
    _yari(S, "tv_tavan", 1.3, 0.12, 2.1, 2.35, KESIT_M)
    for s in (-1, 1):                                                          # kesit yuzleri (bakir renk)
        S.add(BOX, TRS((s * 1.05, 1.1, 0.0), s=(0.2, 2.0, 0.03)), KESIT_M) if s < 0 else None
        S.add(BOX, TRS((s * 0.55, -1.6, 0.0), s=(0.14, 3.0, 0.03)), KESIT_M)
    R = TRS((1.0, 1.15, 0), rz(-math.pi / 2))                                  # cikis borusu (saga)
    _yari(S, "tv_cikis", 0.60, 0.48, 0.0, 4.2, GOVDE, R)
    # ust yay kutusu
    _yari(S, "tv_yaykutu", 0.75, 0.62, 2.35, 4.1, GOVDE)
    S.add(CYL, TRS((0, 4.2, 0), s=(0.85, 0.22, 0.85)), GOVDE)
    y = 0.12 + 0.62 * acik + 0.012 * titre * math.sin(t * 38)
    S.add(CYL, TRS((0, y + 0.10, 0), s=(0.62, 0.20, 0.62)), DISK)
    S.add(CYL, TRS((0, y + 0.28, 0), s=(0.30, 0.2, 0.30)), DISK)
    S.add(CYL, TRS((0, y + 1.9, 0), s=(0.085, 3.4, 0.085)), MIL)
    ya, yu = y + 2.45, 4.05
    n = 72
    pr = None
    for k in range(n + 1):
        a = k / n * 6 * 2 * math.pi
        p = (0.40 * math.cos(a), ya + (yu - ya) * k / n, 0.40 * math.sin(a))
        if pr is not None:
            S.add(CYL_LO, align(pr, p, 0.045), YAY_M)
        pr = p
    S.add(CYL, TRS((0, ya - 0.05, 0), s=(0.52, 0.09, 0.52)), MIL)
    rng = np.random.default_rng(6)
    g = akis
    for i in range(70):                                                        # gelen buhar
        f = (t * rng.uniform(0.6, 0.9) * (0.25 + 0.75 * acik) + rng.uniform()) % 1.0
        S.particle((rng.uniform(-0.34, 0.34), -3.0 + 2.9 * f, rng.uniform(-0.2, 0.1)), 0.24,
                   (0.86, 0.92, 1.0, 0.16 * g * math.sin(f * math.pi) ** 0.5), kind=1, seed=i, rot=i + t)
    if acik > 0.05:
        for i in range(150):                                                   # diskin cevresinden cikisa
            f = (t * rng.uniform(0.5, 0.8) + rng.uniform()) % 1.0
            s0 = rng.choice((-1, 1))
            z = rng.uniform(-0.3, 0.15)
            if f < 0.25:
                q = f / 0.25
                p = (s0 * (0.2 + 0.6 * q), 0.12 + 0.35 * q * acik + 0.1 * q, z)
            elif f < 0.45:
                q = (f - 0.25) / 0.2
                p = (s0 * 0.8 * (1 - q) + 0.9 * q, 0.5 + 0.7 * q, z)
            else:
                q = (f - 0.45) / 0.55
                p = (0.9 + 5.2 * q, 1.15 + rng.uniform(-0.28, 0.28) * (1 + 0.8 * max(0, q - 0.75) * 4), z)
            S.particle(p, 0.20 + 0.30 * f * f, (0.90, 0.95, 1.0, 0.22 * g * acik * math.sin(min(1, f * 1.1) * math.pi) ** 0.5), kind=1, seed=i, rot=i + t * 0.8)
    S.light((1.5, 3.0, 4.5), 9.0, (1.0, 0.97, 0.92), 1.2)
    S.light((-3.0, 0.0, 4.0), 8.0, (0.6, 0.8, 1.0), 0.8)
    return S


# ----------------------------------------------------------------- kap: su seviyesi ve kalp
def kap_su(t, seviye=1.0, isi=0.0, erime=0.0):
    """on yarisi kesik kap; seviye 1: kalbin ustu de suda, 0: kalbin yarisi acikta. isi: acikta kalan kisim isinir."""
    S = Sahne()
    _ic(S, 0.95)
    S.parca_maskesiz = True
    S.shadow_box = ((0, 4, 0), 10.0)
    yakit.vessel(S, np.eye(4), cut=1.0, head=True, nozul_kes=True)
    S.add(BOX, TRS((0, -2.6, 0), s=(40, 0.2, 40)), ZEM)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        S.add(BOX, TRS((math.cos(a) * 16, 12, math.sin(a) * 16), ry(-a + math.pi / 2), (19, 32, 0.8)), DUVAR)
    y0, H = 1.2, 4.0
    ysu = 7.6 - (7.6 - 3.0) * (1 - seviye)
    for k, (x, z) in enumerate(yakit.core_positions()):
        r = math.hypot(x, z)
        c = ((150, 146, 138), (128, 125, 119))[(int(round(x / 0.217)) + int(round(z / 0.217))) % 2]
        kis = erime * 1.3 * max(0.0, 1 - r / 1.2) * (0.75 + 0.25 * math.sin(k * 2.3))
        ust = y0 + H - kis
        nb = 8
        hb = (ust - y0) / nb
        for q in range(nb):
            ym = y0 + (q + 0.5) * hb
            g = isi * clamp((ym - ysu) / 1.4 + 0.25) if ym > ysu - 0.35 else 0.0
            S.add(BOX, TRS((x, ym, z), s=(0.200, hb * 1.001, 0.200)),
                  Mat(srgb(tuple(v * (1 - 0.45 * min(1, g)) for v in c)), 0.75, 0.0, emi=(0.02 + 0.95 * g, 0.02 + 0.20 * g, 0.02 + 0.015 * g)))
        for y in (1.5, 2.3, 3.1, 3.9, 4.7):
            if y < ust:
                S.add(BOX, TRS((x, y, z), s=(0.212, 0.05, 0.212)), Mat(srgb((120, 126, 132)), 0.6, 0.2))
    # su: kabin ic capinda tam silindir (on yari kesik oldugu icin onden de gorunur)
    S.add(CYL, TRS((0, ysu / 2 + 0.10, 0), s=(2.17, ysu - 0.20, 2.17)), Mat(srgb((40, 112, 158)), 0.5, 0.0, alpha=0.40))
    S.add(CYL, TRS((0, ysu, 0), s=(2.175, 0.03, 2.175)), Mat(srgb((96, 170, 205)), 0.6, 0.0, alpha=0.45))
    rng = np.random.default_rng(8)
    for i in range(int(40 + 60 * (1 - seviye))):                               # kaynama + buhar
        f = (t * rng.uniform(0.25, 0.45) + rng.uniform()) % 1.0
        x = rng.uniform(-1.7, 1.7)
        if f < 0.6:
            S.particle((x, 1.2 + (ysu - 1.2) * f / 0.6, 2.2 * math.sqrt(max(0.05, 1 - (x / 2.17) ** 2))), 0.035 + 0.03 * f, (0.86, 0.94, 1.0, 0.55), kind=2)
        elif seviye < 0.97:
            q = (f - 0.6) / 0.4
            S.particle((x, ysu + (8.2 - ysu) * q, 1.3), 0.30 + 0.25 * q, (0.9, 0.94, 1.0, 0.16 * math.sin(q * math.pi)), kind=1, seed=i, rot=i + t * 0.5)
    S.light((1.5, 6.0, 7.0), 12.0, (0.9, 0.95, 1.0), 0.9 - 0.4 * isi)
    if isi > 0:
        S.light((0, 4.8, 2.6), 5.0, (1.0, 0.45, 0.14), 1.6 * isi)
    return S


# ----------------------------------------------------------------- kisilan acil su hatti
def su_hatti(t, debi=1.0, kol=0.0):
    """yari saydam boru icinde akan su taneleri; ortada vana carki doner, debi azalinca akis seyrelir."""
    S = Sahne()
    _ic(S, 1.0)
    S.parca_maskesiz = True
    S.shadow_box = ((0, 1.5, 0), 5.0)
    S.add(BOX, TRS((0, -1.6, 0), s=(30, 0.2, 30)), ZEM)
    S.add(BOX, TRS((0, 4, -5), s=(30, 16, 0.4)), DUVAR)
    for y in (3.6, 4.5):
        S.add(CYL, TRS((0, y, -3.8), rz(math.pi / 2), (0.2, 24, 0.2)), GOVDE)
    for x in (-3.0, 3.0):
        S.add(CYL, TRS((x, 0.6, 0), rz(math.pi / 2), (0.55, 4.4, 0.55)), Mat(srgb((80, 150, 190)), 0.3, 0.0, alpha=0.26))
        for q in (-2.2, 2.2):
            S.add(CYL, TRS((x + q, 0.6, 0), rz(math.pi / 2), (0.78, 0.2, 0.78)), GOVDE)
        S.add(BOX, TRS((x, -0.75, 0), s=(0.3, 1.7, 0.9)), IC)
    S.add(SPH, TRS((0, 0.6, 0), s=0.95), GOVDE)
    S.add(CYL, TRS((0, 1.6, 0), s=(0.5, 0.9, 0.5)), GOVDE)
    S.add(CYL, TRS((0, 2.3, 0), s=(0.08, 1.3, 0.08)), MIL)
    cark = Mat(srgb((178, 52, 40)), 0.55, 0.1)
    n = 28
    for k in range(n):
        a0, a1 = kol + k * 2 * math.pi / n, kol + (k + 1) * 2 * math.pi / n
        S.add(CYL_LO, align((0.95 * math.cos(a0), 2.9, 0.95 * math.sin(a0)), (0.95 * math.cos(a1), 2.9, 0.95 * math.sin(a1)), 0.085), cark)
    for k in range(5):
        a = kol + k * 2 * math.pi / 5
        S.add(CYL_LO, align((0, 2.9, 0), (0.95 * math.cos(a), 2.9, 0.95 * math.sin(a)), 0.05), cark)
    rng = np.random.default_rng(3)
    for i in range(260):
        sag = i % 2
        if sag and rng.uniform() > 0.12 + 0.88 * debi:
            rng.uniform(size=3)
            continue
        f = (t * 0.45 * (0.35 + 0.65 * debi) + rng.uniform()) % 1.0
        a, r = rng.uniform(0, 6.283), 0.46 * math.sqrt(rng.uniform())
        S.particle(((0.8 if sag else -5.2) + 4.4 * f, 0.6 + r * math.sin(a), 0.2 + abs(r * math.cos(a))), 0.085,
                   (0.45, 0.80, 1.0, 0.75), kind=0)
    S.light((1.0, 4.0, 5.0), 10.0, (1.0, 0.97, 0.92), 1.2)
    return S
