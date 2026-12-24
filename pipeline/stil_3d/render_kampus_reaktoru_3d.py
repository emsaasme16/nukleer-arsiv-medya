#!/usr/bin/env python3
"""Gercekci 3D Short: Universitede neden nukleer reaktor var? (universitede-neden-nukleer-reaktor-var.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Research and Test Reactors"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-research-and-test-reactors
(31 reaktor; >=2 MW yilda bir, alti iki yilda bir denetim; 6 yillik operator lisansi.) Kampus ve kisiler temsili.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_kampus_reaktoru_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz, cevre, atom as AT
import bardak as B
import render_santral_80_yil_3d as s8
import render_cerenkov_3d as ck
import render_sogutma_kulesi_3d as sk
L, ko, op = s8.L, s8.ko, s8.op
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)          # buyuk rakamlarda kenar puruzsuz

NAME = "universitede-neden-nukleer-reaktor-var"
K = Kisa(NAME,
         vurgu=["üniversitede", "elektrik", "araştırma", "31", "üniversitelerde.", "tıbba,", "riskli", "sınırlı", "düşük", "denetim", "yıl,", "lisans", "ilk", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Research and Test Reactors notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), adi=zt("Adı"), amer=zt("Amerikan"), n31=zt("31"), cogu=zt("Çoğu"), fiz=zt("Fizikten"), tip=zt("tıbba"), jeo=zt("jeolojiden"), ark=zt("arkeolojiye"),
         peki=zt("Peki"), ici=zt("İçinde"), kur=zt("Kurul"), dus=zt("düşük"), yine=zt("Yine"), mw=zt("2"), daha=zt("daha"), kum=zt("Kumandaya"), alti=zt("6"), yani=zt("Yani"), ilk=zt("ilk"))
YES = (126, 232, 110)
UST = ((150, 60, 52), (70, 98, 128), (196, 160, 70), (92, 116, 96), (206, 206, 200), (120, 98, 122))


# ----------------------------------------------------------------- havuz tipi reaktor, platformda ogrenciler
def ogr(S, t, gz=False):
    for i, a in enumerate((-2.35, -2.05, -1.72, -1.05, -0.75)):
        R = 4.55 + 0.25 * (i % 2)
        T = TRS((R * math.cos(a), 8.16, R * math.sin(a)), ry(-a - math.pi / 2))
        if gz and i == 2:
            L.gozetmen(S, T)
        else:
            doz.insan(S, T, ust=srgb(UST[i % 6]), alt=srgb((52, 60, 78)), sac=(0.05 + 0.04 * (i % 3), 0.04, 0.03), uzun_kol=True, onluk=(i == 3))
    S.light((0.0, 11.0, -2.2), 8.0, (1.0, 0.94, 0.86), 3.2)


def hu(u, t, e0, e1, g0, g1=None, fov=54, gz=False, dur=3.0, k=1.7): return ck.hav(u, t, e0, e1, g0, g1, fov=fov, ust=True, dur=dur, k=k, ek=lambda S: ogr(S, t, gz))
def sh_a1(u, t): return hu(u, t, (1.2, 13.4, 5.2), (0.8, 12.9, 4.8), (0, 7.3, -4.0), fov=70)
def sh_a2(u, t): return hu(u, t, (-2.4, 11.0, 4.2), (-1.8, 10.8, 3.9), (0.0, 9.1, -4.0), fov=54)
def sh_a3(u, t): return hu(u, t, (2.8, 10.8, 3.0), (2.2, 10.6, 2.8), (-0.9, 9.3, -4.2), fov=50, gz=True)
def sh_son(u, t): return hu(u, t, (0.8, 12.9, 4.8), (1.2, 13.4, 5.2), (0, 7.1, -3.8), fov=70, dur=4.0)


# ----------------------------------------------------------------- kampus
KIRMT = Mat(srgb((140, 84, 66)), 0.95, 0.0, pat="beton", scale=0.8)
TAS = Mat(srgb((186, 180, 166)), 0.92, 0.0, pat="beton", scale=0.6)


def kampus(u, t, e0, e1, g0, fov=50):
    S = Sahne()
    sk.ortam(S)
    S.sky_zen, S.sky_hor = (0.14, 0.27, 0.55), (0.52, 0.62, 0.74)
    S.clouds, S.ssao = 0.4, 0.25
    cam = kc(u, e0, e1, g0, fov=fov, near=0.3, far=9000)
    T = TRS((0, 0, -26))
    for x in (-19, 19):
        S.add(BOX, T @ TRS((x, 6.0, -2), s=(24, 12, 16)), KIRMT)
        S.add(BOX, T @ TRS((x, 12.2, -2), s=(25, 0.6, 17)), TAS)
        for i in range(6):
            for y in (3.2, 8.4):
                S.add(BOX, T @ TRS((x - 9.5 + 3.8 * i, y, 6.03), s=(1.9, 2.9, 0.12)), TAS)
                S.add(BOX, T @ TRS((x - 9.5 + 3.8 * i, y, 6.10), s=(1.5, 2.5, 0.08)), Mat(srgb((52, 68, 84)), 0.35, 0.1))
                S.add(BOX, T @ TRS((x - 9.5 + 3.8 * i, y, 6.16), s=(0.10, 2.5, 0.06)), TAS)
    S.add(BOX, T @ TRS((0, 6.5, -2), s=(15, 13, 16)), KIRMT)
    for i in range(6):                                                 # basamaklar
        S.add(BOX, T @ TRS((0, 0.12 + 0.2 * i, 13.2 - 0.6 * i), s=(16.5, 0.24, 1.6)), TAS)
    S.add(BOX, T @ TRS((0, 0.62, 8.0), s=(16.5, 1.24, 6.4)), TAS)
    for i in range(6):
        x = -6.6 + 2.64 * i
        S.add(CYL, T @ TRS((x, 5.6, 10.2), s=(0.58, 8.8, 0.58)), TAS)
        S.add(BOX, T @ TRS((x, 1.4, 10.2), s=(1.6, 0.4, 1.6)), TAS)
        S.add(BOX, T @ TRS((x, 9.9, 10.2), s=(1.6, 0.4, 1.6)), TAS)
    S.add(BOX, T @ TRS((0, 11.0, 8.6), s=(16.0, 1.9, 5.6)), TAS)
    S.add(("ka_aln", lambda: m_prizma(8.4, 3.0, 5.8)), T @ TRS((0, 11.95, 8.6)), TAS)
    S.add(BOX, T @ TRS((0, 4.0, 6.1), s=(3.4, 5.4, 0.2)), B.AHSAP_K)
    L.yazi(S, T @ TRS((0, 11.0, 11.45)), "ÜNİVERSİTE", 1.75, Mat(srgb((44, 50, 62)), 0.9), font="Poppins-ExtraBold.ttf")
    S.add(BOX, TRS((0, 0.04, 0), s=(7.0, 0.08, 26.0)), Mat(srgb((168, 160, 146)), 0.95, 0.0, pat="beton", scale=0.8))
    for i, (x, z, y) in enumerate(((-1.6, 2.0, math.pi), (-0.7, 2.4, math.pi), (1.7, -5.0, 0.0), (2.4, 0.5, math.pi), (-2.3, -7.0, 0.0), (0.6, -9.0, math.pi))):
        v = -0.9 if y else 0.9
        doz.insan(S, TRS((x, 0.08, z + v * u), ry(y)), ust=srgb(UST[i]), alt=srgb((52, 60, 78)), sac=(0.05 + 0.03 * i, 0.04, 0.03), yuru=6.0 * t + i, uzun_kol=True)
        S.add(BOX, TRS((x, 1.30, z + v * u - (0.17 if not y else -0.17)), s=(0.28, 0.42, 0.14)), Mat(srgb(UST[(i + 3) % 6]), 0.9))        # sirt cantasi
    cevre.cevre_doldur(S, (0, 0, -20), 60.0, 23, "bina_gunduz", goz=cam.eye, t=t, gorus=[((5.0, 2.6, 13.0), (0, 6.5, -20)), ((-9.0, 5.5, 15.0), (0, 6.0, -20))])
    S.shadow_box = ((0, 4, -14), 42)
    return ciz(S, cam, t)


def m_prizma(a, h, d):
    """ucgen alinlik."""
    P = [np.array(p, float) for p in ((-a, 0, d / 2), (a, 0, d / 2), (0, h, d / 2), (-a, 0, -d / 2), (a, 0, -d / 2), (0, h, -d / 2))]
    out = []
    def uc(i, j, k):
        n = np.cross(P[j] - P[i], P[k] - P[i]); n = n / np.linalg.norm(n)
        for q in (i, j, k):
            out.append((*P[q], *n))
    uc(0, 1, 2); uc(4, 3, 5)
    for i, j in ((1, 4), (2, 5)), ((2, 5), (0, 3)), ((0, 3), (1, 4)):
        uc(i[0], i[1], j[1]); uc(i[0], j[1], j[0])
    v = np.array(out, np.float32)
    r = m_box_ref().shape[1]
    return np.concatenate([v, np.zeros((len(v), r - 6), np.float32)], axis=1) if r > 6 else v


def m_box_ref(): return m_sphere(6, 4)


def sh_c1(u, t): return kampus(u, t, (5.0, 2.6, 13.0), (4.2, 2.5, 11.6), (0, 10.0, -20), fov=60)
def sh_c2(u, t): return kampus(u, t, (-9.0, 5.5, 15.0), (-8.0, 5.2, 13.8), (0, 8.6, -20), fov=58)


# ----------------------------------------------------------------- dort bilim dali
def dallar(u, t, e0, e1, g0, fov=48):
    S = ko.hol(((0, 0.8, 0), 5.0), 1.0)
    KD = Mat(srgb((88, 98, 112)), 0.85)
    for i, (ad, z) in enumerate((("FİZİK", "fiz"), ("TIP", "tip"), ("JEOLOJİ", "jeo"), ("ARKEOLOJİ", "ark"))):
        x, y0 = (-1.32, 1.32)[i % 2], (1.55, -0.72)[i // 2]
        zz = -1.0 if i < 2 else 0.3
        k = sm(clamp01((t - Z[z] + 0.15) / 0.3))
        S.add(BOX, TRS((x, (y0 - 1.2) / 2 + 0.25, zz), s=(2.2, y0 + 1.7, 1.2)), KD)
        S.add(BOX, TRS((x, y0 + 0.16, zz + 0.62), s=(2.06, 0.50, 0.05)), L.LACI)
        L.yazi(S, TRS((x, y0 + 0.16, zz + 0.66)), ad, 0.36, L.KREM, font="Poppins-ExtraBold.ttf")
        if k < 0.02:
            continue
        T = TRS((x, y0 + 0.50, zz), ry(0.5 * t), k)
        if i == 0:                                                      # atom
            for q in range(14):
                a, b = q * 2.4, math.acos(1 - 2 * (q + 0.5) / 14)
                S.add(SPH, T @ TRS((0.15 * math.sin(b) * math.cos(a), 0.72 + 0.15 * math.cos(b), 0.15 * math.sin(b) * math.sin(a)), s=0.095), Mat(srgb((206, 84, 60) if q % 2 else (90, 120, 170)), 0.5))
            for q in range(3):
                R = TRS((0, 0.72, 0), rz(q * math.pi / 3) @ rx(1.15))
                S.add(("ka_yor", lambda: m_torus(0.62, 0.012, 96, 8)), T @ R, Mat(srgb((120, 190, 220)), 0.5, emi=(0.10, 0.28, 0.36)))
                a = t * 3 + q * 2
                S.add(SPH, T @ R @ TRS((0.62 * math.cos(a), 0, 0.62 * math.sin(a)), s=0.055), Mat(srgb((120, 210, 240)), 0.4, emi=(0.15, 0.45, 0.60)))
        elif i == 1:                                                    # ilac sisesi
            S.add(("ka_sis", lambda: m_lathe([(0, 0), (0.36, 0), (0.40, 0.05), (0.40, 0.78), (0.30, 0.92), (0.20, 0.96), (0.20, 1.06), (0, 1.06)], 64)), T, Mat(srgb((150, 184, 196)), 0.25))
            S.add(CYL, T @ TRS((0, 1.13, 0), s=(0.24, 0.16, 0.24)), Mat(srgb((150, 156, 164)), 0.4, 0.8))
            S.add(("ka_etk", lambda: m_lathe([(0.408, 0.18), (0.408, 0.62)], 64)), T, L.KREM)
            S.add(("ka_etk2", lambda: m_lathe([(0.412, 0.34), (0.412, 0.46)], 64)), T, Mat(srgb((40, 120, 190)), 0.8))
        elif i == 2:                                                    # kaya
            S.add(ROCKS[2], T @ TRS((0, 0.42, 0), s=0.52), Mat(srgb((132, 116, 98)), 0.95, pat="toprak", scale=2.0))
            S.add(ROCKS[4], T @ TRS((0.42, 0.18, 0.18), s=0.22), Mat(srgb((108, 112, 118)), 0.95, pat="toprak", scale=2.0))
        else:                                                           # toprak vazo
            S.add(("ka_vaz", lambda: m_lathe([(0, 0), (0.20, 0), (0.24, 0.06), (0.42, 0.36), (0.44, 0.56), (0.30, 0.82), (0.17, 0.95), (0.17, 1.08), (0.26, 1.18), (0.21, 1.18), (0.12, 1.06)], 72)), T, Mat(srgb((168, 98, 62)), 0.9, pat="beton", scale=2.0))
            for y, r in ((0.40, 0.436), (0.60, 0.432)):
                S.add(("ka_ser%.2f" % y, lambda r=r: m_torus(r, 0.014, 72, 8)), T @ TRS((0, y, 0)), Mat(srgb((52, 40, 36)), 0.9))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_b1(u, t): return dallar(u, t, (1.2, 2.6, 13.0), (0.8, 2.4, 12.2), (0, 0.9, 0))
def sh_b2(u, t): return dallar(u, t, (-1.6, 2.2, 11.6), (-1.0, 2.0, 11.0), (0, 0.75, 0), fov=51)


def _d(ad, bas, buyuk, alt, s, h):
    f = lambda u, t: s8.dosya(u, t, bas, buyuk, alt, (0.28 * s, 1.05, 0.84), (0.18 * s, 0.98, 0.74), (0, 0.14, -0.06), h)
    f.__name__ = ad
    return f


sh_d1 = _d("sh_d1", "DENETLENEN", "31", "ARAŞTIRMA VE TEST REAKTÖRÜ", 1, 0.200)
sh_d2 = _d("sh_d2", "NRC'YE GÖRE", "DÜŞÜK", "RİSK DÜZEYİ", -1, 0.110)
sh_d3 = _d("sh_d3", "2 MW VE ÜSTÜ", "HER YIL", "DENETİM", 1, 0.095)
sh_d4 = _d("sh_d4", "DAHA KÜÇÜK", "2 YIL", "BİR DENETİM", -1, 0.135)


sh_d5 = _d("sh_d5", "OPERATÖR LİSANSI", "6 YIL", "GEÇERLİLİK SÜRESİ", 1, 0.135)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, ck.sh_a2), (Z["adi"] - 0.1, sh_a2), (Z["amer"] - 0.1, ck.sh_z1), (Z["n31"] - 0.3, sh_d1), (Z["cogu"] - 0.1, sh_c1), (Z["fiz"] - 0.1, sh_b1),
         (Z["ark"] + 0.75, sh_b2), (Z["peki"] - 0.1, sh_c2), (Z["ici"] - 0.1, ck.sh_g1), (Z["kur"] - 0.1, sh_d2), (Z["yine"] - 0.1, sh_a3), (Z["mw"] - 0.1, sh_d3), (Z["daha"] - 0.1, sh_d4),
         (Z["kum"] - 0.1, op.sh_sim), (Z["alti"] - 0.1, sh_d5), (Z["yani"] - 0.1, op.sh_s2), (Z["ilk"] - 0.1, sh_a2), (END0 - 0.1, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["adi"] - 0.1, [("ÜNİVERSİTEDE REAKTÖR", WHITE, 70, None), ("AMA ELEKTRİK ÜRETMİYOR", AMBER, 64, None)])
    kutu(img, t, Z["adi"], Z["fiz"] - 0.1, [("ARAŞTIRMA REAKTÖRÜ", CYAN, 74, None), ("ABD'DE 31 TANE", AMBER, 88, Z["n31"]), ("ÇOĞU ÜNİVERSİTEDE", WHITE, 74, Z["cogu"])])
    kutu(img, t, Z["fiz"], Z["peki"] - 0.1, [("NE İŞE YARIYOR?", WHITE, 84, None)])
    kutu(img, t, Z["peki"], Z["yine"] - 0.1, [("KAMPÜSTE RİSKLİ Mİ?", WHITE, 76, None), ("RADYOAKTİF MADDE SINIRLI", CYAN, 58, Z["ici"]), ("NRC: RİSK DÜŞÜK", YES, 84, Z["dus"])])
    kutu(img, t, Z["yine"], Z["kum"] - 0.1, [("YİNE DE DENETİM VAR", WHITE, 74, None), ("2 MW VE ÜSTÜ: HER YIL", AMBER, 66, Z["mw"]), ("KÜÇÜKLER: 2 YILDA BİR", CYAN, 66, Z["daha"])])
    kutu(img, t, Z["kum"], Z["yani"] - 0.1, [("KUMANDAYA OTURANA", WHITE, 74, None), ("6 YILLIK LİSANS ŞART", AMBER, 74, Z["alti"])])
    kutu(img, t, Z["yani"], END0, [("GELECEĞİN MÜHENDİSİ", WHITE, 72, None), ("İLK REAKTÖRÜ KAMPÜSTE", YES, 66, Z["ilk"])])


K.kur("render_kampus_reaktoru_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
