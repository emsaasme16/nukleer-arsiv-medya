#!/usr/bin/env python3
"""Gercekci 3D Short: Kanser tohumu nasil calisir?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-medical-use-of-radioactive-materials
Modeller, renkler ve kisiler temsili.
"""
from maket3 import *

NAME = "kanser-tohumu-nasil-calisir"
K = Kisa(NAME, vurgu=[('tohumu', 'kanserin'), 'radyoaktif', 'tümöre', ('meme', 'prostat'), 'dışarıdan', ('bıçağı', 'kobalt', 'noktaya'), 'ilacı', ('iyot', 'tiroidi'), ('üçte', 'radyasyon'), 'kanalda', 'takip'],
         kaynak=YAV + [("Medical Use bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(kan=zt("kanserin"), toh=zt("Tohumun"), isi=zt("Işınını"), bu=zt("Bu", 2), mem=zt("meme"), iki=zt("İkinci"), gam=zt("Gama"), kob=zt("kobalt"), tek=zt("tek"), uc=zt("Üçüncü"), rad=zt("Radyoaktif", 2), tir=zt("tiroidi"),
         amer=zt("Amerika'da"), ucte=zt("üçte"))
TITAN = Mat(srgb((176, 182, 190)), 0.38, 0.6)
TUMOR = (190, 84, 104)


def tohum(S, T, kesik=0.0, isi=1.0):
    """ince metal kapsul, uzunluk ~2; kesik: icindeki kaynak gorunur."""
    m = TITAN.but(alpha=1.0 - 0.78 * kesik, cast=False) if kesik > 0.02 else TITAN
    if kesik > 0.02:
        S.add(CYL, T @ TRS((0, 0, 0), rz(math.pi / 2), (0.15, 1.35, 0.15)), r((255, 150, 50), 0.55 * isi + 0.2))
    S.add(CYL, T @ TRS((0, 0, 0), rz(math.pi / 2), (0.25, 1.70, 0.25)), m)
    for x in (-0.85, 0.85):
        S.add(SPH, T @ TRS((x, 0, 0), s=(0.16, 0.25, 0.25)), m)


def ts(u, t, e0, e1, kesik, isin=0.0, fov=44):
    S = hol(3.0)
    S.add(CYL, TRS((0, -1.05, 0), s=(1.45, 0.20, 1.1)), r((58, 72, 92)))
    S.add(CYL, TRS((0, -0.52, 0), s=(0.09, 0.92, 0.09)), L.CEL)
    T = TRS((0, 0.12, 0), ry(0.30 * math.sin(t * 0.8)) @ rz(0.10), 1.25)
    tohum(S, T, kesik, 0.8 + 0.2 * math.sin(t * 4))
    return ciz(S, kc(u, e0, e1, (0, 0.05, 0), fov=fov), t)


def sh_a1(u, t): return ts(u, t, (0.9, 1.1, 7.2), (0.6, 0.9, 6.4), 0.0)
def sh_t1(u, t): return ts(u, t, (-1.0, 0.9, 6.6), (-0.7, 0.8, 5.9), sm(clamp01((u - 0.2) / 0.8)))


_ug = np.random.default_rng(8)
_YUM = [(np.array(v) / np.linalg.norm(v), _ug.uniform(0.26, 0.40)) for v in _ug.normal(size=(60, 3))]


def tumor(S, c, R_, t, saydam=0.0, col=TUMOR):
    """yumrulu kitle."""
    m = r(col, 0.05, 0.75)
    if saydam > 0:
        m = m.but(alpha=1 - saydam, cast=False)
    S.add(SPH, TRS(tuple(c), s=R_ * 0.93), m)
    if saydam < 0.05:
        for v, q in _YUM:
            S.add(SPH, TRS(tuple(np.asarray(c) + v * R_ * 0.80), s=R_ * q), m)


def doku(u, t, e0, e1, isin, fov=44):
    """tumorun icinde tohumlar; isin yakin cevrede kalir."""
    S = hol(3.2)
    S.add(CYL, TRS((0, -0.88, 0), s=(1.6, 0.22, 1.2)), r((58, 72, 92)))
    S.add(BOX, TRS((0, -0.88, 1.20), s=(1.05, 0.25, 0.06)), r((44, 84, 160)))
    L.yazi(S, TRS((0, -0.88, 1.24)), "TÜMÖR", 0.17, L.KREM, font=XB)
    c = np.array((0, 0.18, 0))
    tumor(S, c, 1.02, t, 0.62)
    yer = [(-0.45, 0.30, 0.1), (0.38, 0.42, -0.1), (0.05, -0.05, 0.35), (-0.35, -0.42, 0.0), (0.45, -0.32, 0.15)]
    gir = sm(clamp01((u + 0.25) / 1.0))
    for i, p in enumerate(yer):
        q = c + np.array(p) + np.array((0, 1.8, 0)) * (1 - gir) * (0 if isin else 1)
        T = TRS(tuple(q), rz(0.5 + i) @ ry(i), 0.19)
        tohum(S, T)
        if isin > 0:
            S.particle(tuple(q), 0.75 + 0.08 * math.sin(t * 5 + i), (1.0, 0.55, 0.15, 0.30 * isin), kind=0, add=True)
            for j in range(9):
                f = (t * 0.8 + j * 0.37 + i * 0.21) % 1.0
                a, b = j * 2.4 + i, 0.9 * math.sin(j * 1.7 + i)
                d = np.array((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))
                S.add(SPH, TRS(tuple(q + d * (0.12 + 0.42 * f)), s=0.026 * (1 - f) + 0.002), r((255, 200, 80), 1.0))
    return ciz(S, kc(u, e0, e1, tuple(c), fov=fov), t)


def sh_a2(u, t): return doku(u, t, (0.8, 1.0, 6.4), (0.5, 0.8, 5.6), 0.0)
def sh_t2(u, t): return doku(u, t, (-0.9, 0.9, 6.2), (-0.5, 0.7, 5.4), 1.0)


def nokta(S, p, k, t, c=(1.0, 0.5, 0.12), R_=0.05):
    if k > 0.02:
        S.add(SPH, TRS(tuple(p), s=R_ * 0.55 * k), r(tuple(int(255 * x) for x in c), 0.9))
        S.particle(tuple(p), R_ * 4.2 * (1 + 0.12 * math.sin(t * 6)), (*c, 0.45 * k), kind=0, add=True)


def sh_yer(u, t):
    """meme, prostat, rahim agzi: temsili govdede uc bolge."""
    k = clamp01((t - Z["mem"] + 0.1) / 0.3)
    k2 = clamp01((t - Z["mem"] - 0.55) / 0.3)

    def ek(S):
        nokta(S, (0.085, 1.29, 0.13), k, t)
        nokta(S, (0.0, 0.915, 0.07), k2, t)
    return govde(u, t, (0.6, 2.05, 3.3), (0.35, 2.0, 3.1), (0, 1.36, 0), ek, 38)


def sh_dis(u, t):
    """disaridan gelen isin."""
    def ek(S):
        h = np.array((0, 1.30, 0.03))
        for s in (-1, 1):
            for j in range(12):
                f = (t * 0.9 + j / 12) % 1.0
                p = h + np.array((s * 0.95, 0.32, 0.25)) * (1 - f)
                S.add(SPH, TRS(tuple(p), s=0.011), r((120, 255, 140), 1.0))
            S.add(CYL, align(tuple(h + np.array((s * 1.02, 0.344, 0.268))), tuple(h + np.array((s * 0.86, 0.29, 0.226))), 0.060), L.CEL)
        nokta(S, h, 1.0, t, R_=0.045)
    return govde(u, t, (0.5, 2.0, 3.4), (0.3, 1.95, 3.1), (0, 1.36, 0), ek, 38)


def bicak(u, t, e0, e1, k, fov=40):
    """basin cevresinde kaynaklar; ince isinlar tek noktada bulusur."""
    h = np.array((0.012, 1.70, 0.01))

    def ek(S):
        S.saydam_maskesiz = True; n = 0
        for kat in range(4):
            el = 0.12 + kat * 0.30
            m = 14 - 3 * kat
            for i in range(m):
                a = 2 * math.pi * i / m + kat * 0.3
                d = np.array((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)))
                p = h + d * 0.36
                if d[2] > 0.80 and kat == 0:
                    continue
                S.add(CYL, align(tuple(p), tuple(p + d * 0.055), 0.014), L.CEL)
                S.add(SPH, TRS(tuple(p), s=0.0125), r((110, 200, 255), 0.9))
                if k > 0.02:
                    S.add(CYL_LO, align(tuple(p), tuple(p + (h - p) * k), 0.0022), r((130, 255, 150), 0.8).but(alpha=0.55, cast=False))
                n += 1
        nokta(S, h, sm(clamp01((k - 0.9) / 0.1)), t, R_=0.028)
    return govde(u, t, e0, e1, (0, 1.70, 0), ek, fov, kemik=False)


def sh_g1(u, t): return bicak(u, t, (0.55, 1.95, 1.65), (0.40, 1.90, 1.50), 0.0)
def sh_g2(u, t): return bicak(u, t, (-0.45, 1.88, 1.45), (-0.25, 1.82, 1.15), sm(clamp01((t - Z["kob"] - 0.2) / 1.1)))


def sh_ilac(u, t):
    """ilac kabi ve kapsul."""
    S = hol(3.2)
    S.add(BOX, TRS((0, -0.92, 0), s=(3.0, 0.50, 1.6)), L.AHSAP)
    S.add(("m3_ilc", lambda: m_lathe([(0, 0), (0.44, 0), (0.48, 0.05), (0.48, 1.05), (0.40, 1.16), (0.36, 1.18), (0, 1.18)], 72)), TRS((-0.62, -0.67, -0.1)), r((206, 120, 44), 0.05, 0.35))
    S.add(CYL, TRS((-0.62, 0.62, -0.1), s=(0.44, 0.24, 0.44)), r((228, 230, 232)))
    S.add(CYL, TRS((-0.62, -0.17, -0.1), s=(0.488, 0.52, 0.488)), r((232, 230, 222)))
    iy_ = te_yonca(S, TRS((-0.62, -0.17, 0.40), s=0.20))
    for i, (x, z, a) in enumerate(((0.55, 0.25, 0.4), (0.95, -0.15, -0.5), (1.02, 0.45, 1.3))):
        T = TRS((x, -0.55, z), ry(a), 0.85)
        for s, c in ((-1, (60, 130, 200)), (1, (232, 232, 228))):
            S.add(CYL, T @ TRS((0.12 * s, 0, 0), rz(math.pi / 2), (0.13, 0.24, 0.13)), r(c, 0.04, 0.35))
            S.add(SPH, T @ TRS((0.24 * s, 0, 0), s=0.13), r(c, 0.04, 0.35))
    return ciz(S, kc(u, (0.9, 1.2, 7.2), (0.6, 1.0, 6.6), (0.05, -0.05, 0), fov=44), t)


def te_yonca(S, T):
    import isinlama as I
    S.add(("is_yonca", I.m_yonca), T, r((40, 40, 44)))


def sh_tir(u, t):
    """iyot tiroidde toplanir; hastalikli tiroit kuculur."""
    k = sm(clamp01((t - Z["tir"] - 0.1) / 1.4))

    def ek(S):
        S.saydam_maskesiz = True; b = 1.0 - 0.38 * k
        c = np.array((0, 1.515, 0.052))
        for s in (-1, 1):
            S.add(SPH, TRS(tuple(c + np.array((0.024 * s * b, 0, 0))), rz(0.25 * s), (0.017 * b, 0.034 * b, 0.014 * b)), r((214, 90, 80), 0.35))
        S.add(SPH, TRS(tuple(c - np.array((0, 0.012 * b, 0))), s=(0.018 * b, 0.010 * b, 0.010 * b)), r((214, 90, 80), 0.35))
        S.particle(tuple(c), 0.15, (1.0, 0.45, 0.2, 0.30), kind=0, add=True)
        for i in range(26):
            f = clamp01((u + 0.6 - i * 0.05) / 1.1)
            a = i * 2.4
            son = c + np.array((0.026 * math.cos(a), 0.024 * math.sin(a * 1.7), 0.014))
            p = np.array((0.0, 1.61, 0.06)) * (1 - f) + son * f
            S.add(SPH, TRS(tuple(p), s=0.0042), r((255, 200, 70), 1.0))
    return govde(u, t, (0.30, 1.92, 1.22), (0.18, 1.86, 1.00), (0, 1.56, 0), ek, 40, kemik=False)


def sh_uc(u, t):
    """her uc hastadan biri."""
    S = hol(4.0)
    k = sm(clamp01((t - Z["ucte"] + 0.1) / 0.4))
    S.add(BOX, TRS((0, -1.12, 0), s=(4.0, 0.16, 1.6)), ko.KP.CELIK_KESIT)
    for i, x in enumerate((-1.18, 0.0, 1.18)):
        a = np.array((120, 134, 150)) + (np.array((255, 150, 46)) - np.array((120, 134, 150))) * (k if i == 1 else 0)
        c = tuple(int(q) for q in a)
        S.add(CYL, TRS((x, -1.0, 0), s=(0.46, 0.08, 0.46)), r(c, 0.35 * k if i == 1 else 0))
        doz.insan(S, TRS((x, -0.96, 0), s=1.30), ust=srgb(c), alt=srgb(tuple(int(q * 0.75) for q in c)))
    return ciz(S, kc(u, (0.8, 0.9, 9.0), (0.5, 0.8, 8.5), (0, 0.22, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (Z["kan"] - 0.4, sh_a2), (Z["toh"] - 0.1, sh_t1), (Z["isi"] - 0.1, sh_t2), (Z["bu"] - 0.1, sh_yer), (Z["iki"] - 0.1, sh_dis), (Z["gam"] - 0.1, sh_g1), (Z["kob"] - 0.3, sh_g2),
         (Z["uc"] - 0.1, sh_ilac), (Z["rad"] - 0.1, sh_tir), (Z["amer"] - 0.1, te.sh_h1), (Z["ucte"] - 0.6, sh_uc), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["toh"] - 0.1, [("BU KÜÇÜCÜK TOHUM", WHITE, 76, None), ("KANSERİN İÇİNE KONUYOR", AMBER, 62, Z["kan"])])
    kutu(img, t, Z["toh"], Z["bu"] - 0.1, [("1. İÇERİDEN IŞIN", AMBER, 84, None), ("EN ÇOK TÜMÖRE", WHITE, 80, Z["isi"])])
    kutu(img, t, Z["bu"], Z["iki"] - 0.1, [("MEME, PROSTAT", WHITE, 82, None), ("RAHİM AĞZI", WHITE, 82, Z["mem"] + 0.7)])
    kutu(img, t, Z["iki"], Z["uc"] - 0.1, [("2. DIŞARIDAN IŞIN", CYAN, 80, None), ("GAMA BIÇAĞI: TEK NOKTA", WHITE, 62, Z["gam"])])
    kutu(img, t, Z["uc"], Z["amer"] - 0.1, [("3. İLAÇLA", YES, 92, None), ("İYOT TİROİDDE TOPLANIR", WHITE, 64, Z["rad"])])
    kutu(img, t, Z["amer"], END0, [("AMERİKA'DA YATAN HASTALAR", WHITE, 56, None), ("3'TE 1'İNDE RADYASYON", AMBER, 66, Z["ucte"])])


K.kur("render_kanser_tohumu_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
