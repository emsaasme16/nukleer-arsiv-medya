#!/usr/bin/env python3
"""Gercekci 3D Short: Atomun yaktigi ilk dort ampul (atomun-yaktigi-ilk-dort-ampul.mp4), 1080x1920, KALITE=2, 60 fps.
Konu: EBR-I, 20 Aralik 1951. 2026-12-20.
Kaynak (2026-12-20 acildi ve okundu): ABD Enerji Bakanligi, "9 Notable Facts About the World's First Nuclear Power Plant - EBR-I"
https://www.energy.gov/ne/articles/9-notable-facts-about-worlds-first-nuclear-power-plant-ebr-i
Kullanim: WORK=.. KALITE=2 FPS=60 python render_ilk_ampul_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import col as CL
import ova as OV
import atom as AT
import santral, turbin, doz, cevre

NAME = "atomun-yaktigi-ilk-dort-ampul"
K = Kisa(NAME,
         vurgu=["dört", "atomdan", "1951.", "çöl.", "reaktörü", "ısı", ("metal", "sodyum"), "elektriğe", "200", "ilk", "tesisi", "5", "kasabayı", "müze.",
                "ampulle", "kanalda", "takip"],
         kaynak=[("ABD Enerji Bakanlığı (DOE):", WHITE, F_SB), ("9 Notable Facts About the World's First", MUTED, F_M), ("Nuclear Power Plant: EBR-I", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), tarih=zt("Tarih"), yer=zt("Yer"), colun=zt("Çölün"), deney=zt("deney"), atom=zt("Atom"), ortaya=zt("ortaya"), bu=zt("Bu", 2),
         sod=zt("sodyum"), isi=zt("Isı", 2), ve=zt("Ve", 2), dort=zt("dört", 2), amer=zt("Amerikan"), atomu=zt("atomu"), sonra=zt("Sonra"),
         aydin=zt("aydınlatacak"), uc=zt("Üç"), seb=zt("şebekeye"), ertesi=zt("Ertesi"), kucuk=zt("küçük"), coldeki=zt("Çöldeki"), yani=zt("Yani"), basla=zt("başladı"))


def amp(u, t, e0, e1, g0, g1=None, fov=46, kk=(1, 1, 1, 1), dur=3.0, ap=0.0):
    S = Sahne()
    CL.ampul_ortam(S)
    CL.ampuller(S, t, kk)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur, ap=ap), t)


def sh_a1(u, t): return amp(u, t, (0.7, -0.1, 7.2), (0.2, -0.3, 6.4), (0, -0.75, 0), fov=50, dur=4.4)
def sh_a2(u, t): return amp(u, t, (-1.9, -0.15, 2.6), (-1.1, -0.35, 2.3), (-0.75, -0.62, 0), (-0.45, -0.62, 0), fov=50)


def sh_v1(u, t):         # tek tek yanar
    kk = [sm((t - Z["dort"] + 0.35 - 0.16 * i) / 0.22) for i in range(4)]
    return amp(u, t, (-1.2, -0.5, 7.0), (-0.5, -0.6, 6.4), (0, -0.8, 0), fov=50, kk=kk)


def sh_y1(u, t): return amp(u, t, (2.6, -0.2, 4.2), (1.2, -0.5, 6.6), (0.5, -0.75, 0), (0, -0.8, 0), fov=50)
def sh_son(u, t): return amp(u, t, (-0.8, -0.3, 6.2), (0.3, -0.2, 6.9), (0, -0.75, 0), fov=50, dur=4.0)


def cl(u, t, e0, e1, g0, g1=None, fov=46, zaman="gun", isik=0.0, dur=3.0, ek=None):
    S = Sahne()
    if zaman == "gece":
        gece(S)
        S.sun_col = (0.55, 0.62, 0.85)
        S.sky_zen, S.sky_hor = (0.012, 0.022, 0.060), (0.075, 0.090, 0.135)
        S.exposure = 1.7
    else:
        gunduz(S)
        S.sun_dir = norm((-0.45, 0.50, 0.60))
        S.sun_col = (2.6, 2.3, 1.9)
        S.clouds = 0.35
        S.exposure = 0.62
        S.fog = (0.00025, 0.01, 0.0, 0.55)
        S.fog_col = (0.66, 0.64, 0.62)
        if zaman == "aksam":
            S.sun_dir = norm((-0.75, 0.22, 0.45))
            S.sun_col = (2.5, 1.5, 0.85)
            S.sky_zen, S.sky_hor = (0.10, 0.17, 0.38), (0.62, 0.45, 0.36)
            S.fog_col = (0.55, 0.42, 0.36)
            S.exposure = 0.72
    S.ssao = 0.0
    CL.arazi(S)
    CL.bina(S, isik)
    if ek:
        ek(S)
    g = np.array(g0, float)
    S.shadow_box = ((0.0, 0.0, 8.0), 75.0)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.3, far=9000), t)


def sh_t1(u, t): return cl(u, t, (-30, 5.5, 62), (-24, 6.5, 56), (1, 8.0, 0), fov=52, zaman="aksam")
def sh_t2(u, t): return cl(u, t, (70, 34, 210), (40, 44, 190), (0, 14, 0), fov=50, zaman="aksam")
def sh_c1(u, t): return cl(u, t, (30, 9, 46), (20, 6, 34), (0, 6.5, 0), fov=52, zaman="aksam", isik=0.35)
def sh_n1(u, t): return cl(u, t, (-34, 6, 44), (-24, 6, 42), (2, 6.5, 0), fov=52, zaman="gece", isik=0.75)
def sh_g1(u, t): return cl(u, t, (38, 10, 50), (30, 12, 54), (2, 6, 0), fov=54, zaman="gece", isik=0.05 + 0.95 * sm((u - 0.3) / 1.6))
def sh_g2(u, t): return cl(u, t, (-58, 30, 78), (-44, 34, 88), (0, 5, 4), fov=50, zaman="gece", isik=1.0)


def sh_m1(u, t):
    def ek(S):
        rng = np.random.default_rng(3)
        for i, (x, z, r) in enumerate(((2.0, 13, 3.0), (3.4, 12.6, 3.3), (6.6, 9.5, 3.0), (-6, 12, 2.6), (-7.2, 13.4, 2.9), (9.5, 14, 3.5))):
            doz.insan(S, TRS((x, 0.1, z + (-0.5 * u if i in (2,) else 0)), ry(r)), ust=srgb(((170, 60, 50), (60, 90, 150), (200, 180, 120), (70, 120, 90), (150, 150, 160), (120, 70, 120))[i]),
                      yuru=(u * 5 if i == 2 else 0.0))
        for i, x in enumerate((20, 26, 33)):
            santral.car(S, TRS((x, 0.12, 17), ry(0.1 * i)), srgb(((150, 40, 36), (60, 80, 120), (190, 190, 186))[i]))
        S.add(BOX, TRS((-12, 1.6, 12), s=(5.0, 2.0, 0.2)), Mat(srgb((46, 62, 78)), 0.9, pat="boya"))          # tanitim panosu
        for x in (-14, -10):
            S.add(BOX, TRS((x, 1.2, 12), s=(0.2, 2.4, 0.2)), CL.CATI)
        for j in range(4):
            S.add(BOX, TRS((-12.2, 2.2 - 0.36 * j, 12.12), s=(3.8 - 0.5 * (j % 2), 0.12, 0.03)), Mat(srgb((196, 190, 176)), 0.9))
    return cl(u, t, (-17, 4.0, 30), (-11, 3.4, 27), (0, 5.2, 0), fov=54, ek=ek)


# ------------------------------------------------------------------ reaktor, cekirdek, sivi metal, jenerator
def studyo(sis=(0.010, 0.013, 0.022)):
    S = Sahne()
    atom_ortami(S)
    S.bg = sis
    S.bloom, S.bloom_th = 0.45, 1.1
    S.shadow = True
    S.ssao = 0.8
    S.ssao_r = 0.3
    S.parca_maskesiz = True
    return S


def rk1(u, t, e0, e1, g0=(0, 0, 0), g1=None, fov=46, guc=1.0):
    S = studyo((0.014, 0.017, 0.026))
    S.shadow_box = ((0, 0, 0), 6.0)
    S.sun_dir = norm((0.3, 0.6, 0.75))
    S.sun_col = (1.6, 1.6, 1.65)
    S.add(BOX, TRS((0, -3.0, 0), s=(40, 0.3, 40)), Mat(srgb((58, 60, 64)), 0.95, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 4, -6), s=(40, 16, 0.3)), Mat(srgb((70, 74, 80)), 0.95, pat="beton", scale=0.4))
    S.parca_maskesiz = False
    CL.reaktor(S, t, guc)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_d1(u, t): return rk1(u, t, (3.0, 2.4, 9.6), (2.0, 1.6, 8.4), (-0.3, 0.1, 0), fov=50)
def sh_d2(u, t): return rk1(u, t, (1.0, 0.6, 4.6), (0.7, 1.2, 4.0), (0.05, 0, 0), (0.05, 0.4, 0), fov=50, guc=1.0 + 0.3 * sm(u / 1.5))
def sh_d3(u, t): return rk1(u, t, (-3.4, 3.4, 8.4), (-2.6, 2.6, 8.8), (-0.4, 0.1, 0), fov=50)


SPL = AT.compound_split()


def sh_f1(u, t):
    S = studyo((0.008, 0.012, 0.03))
    S.shadow = False
    src, dst, grp, isp = SPL[:4]
    f = sm((u - 0.45) / 0.35) * 0.35 + max(0.0, u - 0.6) * 0.55
    R = ry(0.25) @ rx(0.15)
    yer = {0: np.array([-13.0, 1.5, 0]), 1: np.array([12.0, -1.2, 0]), 2: np.array([0, 22.0, 6.0])}
    tit = 0.12 * math.sin(t * 50) * (1 - min(1, f * 4))
    k = sm(min(1.0, f * 2.2))
    P = np.where((grp == 2)[:, None], src * (1 - k), src * (1 - k) + dst * k)
    for g in (0, 1):
        m = grp == g
        AT.draw(S, P[m], isp[m], (R @ yer[g]) * f * 1.15 + np.array([tit, 0, 0]), 1.0, R)
    for j, i in enumerate(np.where(grp == 2)[0]):
        d = np.array(norm([(0.3, 1, 0.5), (-0.9, -1, 0.6), (1.0, -0.9, 0.7)][j]))
        AT.neutron(S, tuple(src[i] * (1 - k) + d * 30 * f), 1.0, 1.0)
    S.particle((0, 0, 0), 26.0, (1.0, 0.5, 0.18, 0.30 * math.exp(-((u - 0.75) / 0.5) ** 2)), add=True)
    AT.dust(S, t, n=90, R=45, a=0.2)
    return ciz(S, kc(u, (6, 8, 46), (2, 6, 50), (0, 0, 0), fov=48), t)


def sh_s1(u, t):
    S = studyo((0.014, 0.018, 0.028))
    S.shadow_box = ((0, 0, 0), 6.0)
    S.sun_dir = norm((0.2, 0.75, 0.65))
    S.sun_col = (1.5, 1.5, 1.55)
    S.sky_zen, S.sky_hor, S.gnd = (0.16, 0.17, 0.20), (0.22, 0.22, 0.24), (0.06, 0.06, 0.07)
    CL.metal_boru(S, t)
    S.light((1.5, 2.5, 4), 9.0, (0.8, 0.9, 1.0), 0.7)
    return ciz(S, kc(u, (3.4, 2.2, 5.0), (1.6, 1.7, 4.8), (0.1, 0.1, 0.4), fov=48), t)


def sh_s2(u, t):
    S = studyo((0.014, 0.018, 0.028))
    S.shadow_box = ((0, 0.5, 0), 5.0)
    S.sun_dir = norm((0.3, 0.8, 0.5))
    S.sun_col = (1.4, 1.4, 1.45)
    S.add(BOX, TRS((0, -1.35, 0), s=(40, 0.3, 40)), Mat(srgb((58, 60, 64)), 0.95, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 4, -6), s=(40, 16, 0.3)), Mat(srgb((66, 72, 80)), 0.95, pat="beton", scale=0.4))
    S.sky_zen, S.sky_hor, S.gnd = (0.16, 0.17, 0.20), (0.22, 0.22, 0.24), (0.06, 0.06, 0.07)
    CL.pota(S, t)
    S.light((-2.5, 3.0, 3), 9.0, (0.8, 0.9, 1.0), 0.8)
    return ciz(S, kc(u, (1.8, 3.6, 5.6), (1.2, 3.0, 4.9), (0, 0.75, 0), fov=50), t)


def sh_j1(u, t):
    S = studyo((0.014, 0.018, 0.028))
    cx = sum(turbin.JEN_X) / 2
    S.shadow_box = ((cx, 0, 0), 9.0)
    S.sun_dir = norm((0.2, 0.7, 0.7))
    S.sun_col = (1.6, 1.55, 1.5)
    S.add(BOX, TRS((cx, -3.35, 0), s=(60, 0.3, 60)), Mat(srgb((58, 60, 64)), 0.95, pat="beton", scale=0.4))
    turbin.jenerator(S, t, 1.6, 2, 1.0)
    S.light((cx - 2, 4, 6), 14.0, (0.9, 0.95, 1.0), 0.8)
    return ciz(S, kc(u, (cx - 13.0, 7.5, 16.0), (cx - 10.0, 6.5, 15.5), (cx, 0.2, 0), fov=50), t)


# ------------------------------------------------------------------ sebeke (diredler) ve kasaba
def _teller(S, t, n=6, d=150.0, h=32.0):
    for i in range(n):
        santral.pylon(S, TRS((30, 0, 120 - d * i), ry(0.0)), h)
        if i == n - 1:
            break
        for y, x in ((0.72 * h, 8.6), (0.72 * h, -8.6), (0.88 * h, 6.6), (0.88 * h, -6.6)):
            p = [(0, -7.0 * 4 * s * (1 - s), -d * s) for s in np.linspace(0, 1, 21)]
            S.add(("il_tel", lambda: m_tube(np.array(p), 0.09, 6)), TRS((30 + x, y - 0.6, 120 - d * i)), CL.CELIK)
            for q in range(3):
                s = (t * 0.55 + q / 3 + i * 0.31) % 1.0
                S.particle((30 + x, y - 0.6 - 28 * s * (1 - s), 120 - d * (i + s)), 2.4, (0.35, 0.85, 1.0, 0.75), add=True)


def seb(u, t, e0, e1, g0, g1=None, fov=50):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((-0.7, 0.30, 0.5))
    S.sun_col = (2.0, 1.5, 1.1)
    S.sky_zen, S.sky_hor = (0.10, 0.18, 0.38), (0.44, 0.42, 0.46)
    S.fog = (0.0005, 0.01, 0.0, 0.6)
    S.fog_col = (0.42, 0.42, 0.48)
    S.ssao = 0.0
    S.exposure = 0.72
    S.parca_maskesiz = True
    S.add(BOX, TRS((0, -0.1, 0), s=(9000, 0.2, 9000)), Mat(srgb((70, 84, 52)), 1.0, pat="cim", scale=0.2))
    S.add(("mh_agac", OV._mh_agac), TRS((0, 0, -40)), Mat(srgb((50, 72, 46)), 1.0))
    S.add(("mh_agac", OV._mh_agac), TRS((-330, 0, 260), ry(1.57)), Mat(srgb((58, 78, 48)), 1.0))
    S.add(("ov_dag2", lambda: cevre.m_ridge(2200, 90, 330, 9, 240, 500)), np.eye(4), Mat(srgb((84, 98, 108)), 1.0, cast=False))
    P = santral
    P.building(S, TRS((-22, 0, 10)), 44, 20, 30, Mat(srgb((176, 168, 150)), 0.95, pat="boya", scale=0.4), P.BETON_KOYU, doors=1, windows=7, lit=0.5)
    P.building(S, TRS((-22, 0, -24)), 30, 12, 20, Mat(srgb((150, 110, 90)), 0.95, pat="boya", scale=0.4), P.BETON_KOYU, windows=5, lit=0.5)
    S.add(("sb_baca", lambda: m_lathe([(2.6, 0), (1.5, 58), (1.2, 58)], 40)), TRS((-40, 0, -30)), Mat(srgb((160, 120, 100)), 0.95, pat="beton", scale=0.3))
    S.add(BOX, TRS((-10, 0.04, 34), s=(90, 0.16, 12)), CL.YOL)
    for x in (-30, -24, -8):
        P.car(S, TRS((x, 0.1, 33), ry(1.57)), srgb((90, 96, 104)))
    _teller(S, t)
    S.shadow_box = ((0, 0, 20), 110.0)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, near=0.5, far=9000), t)


def sh_e1(u, t): return seb(u, t, (36, 13, 118), (24, 16, 112), (-12, 17, 0))
def sh_e2(u, t): return seb(u, t, (64, 22, 150), (58, 30, 128), (26, 22, 0), (26, 20, -20), fov=52)


def kasaba(u, t, yanan, e0, e1, g, p=1.0):
    S = Sahne()
    gece(S)
    S.sky_zen, S.sky_hor = (0.010, 0.018, 0.050), (0.060, 0.075, 0.120)
    S.sun_col = (0.55, 0.64, 0.9)
    S.exposure = 1.75
    S.shadow_box = ((0, 0, 0), 190)
    OV.mahalle(S, t, yanan, p)
    return ciz(S, kc(u, e0, e1, g, fov=50, near=1.0, far=5000), t)


def sh_k1(u, t):
    n = int(max(0, min(5, (t - Z["ertesi"] - 0.55) / 0.22)))
    return kasaba(u, t, (4, 20, 40, 60, 80, 97)[n], (40, 70, 205), (32, 66, 196), (0, 0, 62))


def sh_k2(u, t): return kasaba(u, t, 97, (-70, 26, 160), (-56, 30, 150), (0, 4, 60))


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["tarih"] - 0.1, sh_t1), (Z["yer"] - 0.1, sh_t2), (Z["colun"] - 0.1, sh_c1), (Z["deney"] - 0.1, sh_d1),
         (Z["atom"] - 0.1, sh_f1), (Z["ortaya"] - 0.1, sh_d2), (Z["bu"] - 0.1, sh_s1), (Z["sod"] - 0.1, sh_s2), (Z["isi"] - 0.1, sh_j1),
         (Z["ve"] - 0.1, sh_v1), (Z["amer"] - 0.1, sh_n1), (Z["atomu"] - 0.1, sh_d3), (Z["sonra"] - 0.1, sh_g1), (Z["aydin"] - 0.1, sh_g2),
         (Z["uc"] - 0.1, sh_e1), (Z["seb"] - 0.1, sh_e2), (Z["ertesi"] - 0.1, sh_k1), (Z["kucuk"] - 0.1, sh_k2), (Z["coldeki"] - 0.1, sh_m1),
         (Z["yani"] - 0.1, sh_y1), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["tarih"] - 0.1, [("SIRADAN 4 AMPUL", WHITE, 92, None), ("AMA ELEKTRİĞİ", AMBER, 84, None), ("ATOMDAN GELDİ", AMBER, 96, None)])
    kutu(img, t, Z["tarih"], Z["colun"] - 0.1, [("20 ARALIK 1951", AMBER, 96, None), ("AMERİKA'DA BİR ÇÖL", WHITE, 76, Z["yer"])])
    kutu(img, t, Z["colun"], Z["atom"] - 0.1, [("ÇÖLDEKİ BİNADA", WHITE, 80, None), ("DENEY REAKTÖRÜ", AMBER, 94, Z["deney"])])
    kutu(img, t, Z["atom"], Z["bu"] - 0.1, [("ATOM BÖLÜNÜR", WHITE, 88, None), ("ISI ÇIKAR", AMBER, 104, Z["ortaya"])])
    kutu(img, t, Z["bu"], Z["isi"] - 0.1, [("ISIYI TAŞIYAN: SIVI METAL", CYAN, 64, None), ("SODYUM + POTASYUM", AMBER, 80, Z["sod"])])
    kutu(img, t, Z["isi"], Z["ve"] - 0.1, [("ISI ELEKTRİĞE DÖNDÜ", CYAN, 78, None)])
    kutu(img, t, Z["ve"], Z["amer"] - 0.1, [("4 AMPUL YANDI", WHITE, 92, None), ("4 × 200 WATT", AMBER, 104, Z["ve"] + 0.4)])
    kutu(img, t, Z["amer"], Z["sonra"] - 0.1, [("DOE'YE GÖRE", CYAN, 62, None), ("ATOMLA ELEKTRİK ÜRETEN", WHITE, 64, None), ("İLK SANTRAL", AMBER, 104, Z["amer"] + 0.8)])
    kutu(img, t, Z["sonra"], Z["uc"] - 0.1, [("SONRA AYNI REAKTÖR", WHITE, 76, None), ("BÜTÜN TESİSİ AYDINLATTI", AMBER, 68, Z["sonra"] + 1.2)])
    kutu(img, t, Z["uc"], Z["ertesi"] - 0.1, [("1954 · RUSYA", WHITE, 86, None), ("ŞEBEKEYE 5 MEGAWATT", AMBER, 78, Z["seb"])])
    kutu(img, t, Z["ertesi"], Z["coldeki"] - 0.1, [("1955 · AMERİKA", WHITE, 86, None), ("BİR KASABA AYDINLANDI", AMBER, 74, Z["kucuk"])])
    kutu(img, t, Z["coldeki"], Z["yani"] - 0.1, [("O BİNA BUGÜN", WHITE, 84, None), ("BİR MÜZE", AMBER, 108, Z["coldeki"] + 1.2)])
    kutu(img, t, Z["yani"], END0, [("NÜKLEER ELEKTRİK", WHITE, 84, None), ("4 AMPULLE BAŞLADI", AMBER, 88, Z["yani"] + 1.4)])


K.kur("render_ilk_ampul_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
