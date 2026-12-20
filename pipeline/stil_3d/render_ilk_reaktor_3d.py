#!/usr/bin/env python3
"""Gercekci 3D Short: Ilk reaktor neden spor salonundaydi (ilk-reaktor-neden-spor-salonundaydi.mp4), 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-20 acildi ve okundu): ABD Enerji Bakanligi, "10 Intriguing Facts About the World's First Nuclear Chain Reaction"
https://www.energy.gov/ne/articles/10-intriguing-facts-about-worlds-first-nuclear-chain-reaction
Kullanim: WORK=.. KALITE=2 FPS=60 python render_ilk_reaktor_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import tarih as H
import cevre

NAME = "ilk-reaktor-neden-spor-salonundaydi"
K = Kisa(NAME,
         vurgu=["49", "maç", "1942.", "Chicago", "yığın", "Grafit", "uranyum", "ilk", "üç", "acil", "elinde.", "dışarı", "15.36.", "kendine", "kimler",
                "etiketi.", "imzaladı.", "salonunda", "kanalda", "takip"],
         kaynak=[("ABD Enerji Bakanlığı (DOE):", WHITE, F_SB), ("10 Intriguing Facts About the World's First", MUTED, F_M), ("Nuclear Chain Reaction", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), tarih=zt("Tarih"), yer=zt("Yer"), duvar=zt("duvar"), ort=zt("Ortada"), graf=zt("Grafit"), bazi=zt("Bazı"), bu=zt("Bu", 2), ilk=zt("ilk"),
         amer=zt("Amerikan"), uc=zt("üç"), biri=zt("Biri"), acil=zt("acil"), ucun=zt("Üçüncüsü"), cek=zt("Bu", 3), saat=zt("Saat"), zin=zt("Zincirleme"),
         kendi=zt("kendi"), peki=zt("Peki"), bunun=zt("Bunun"), kut=zt("Kutlamada"), yani=zt("Yani"))


def sl(u, t, e0, e1, g0, g1=None, fov=50, kal=True, cek=0.35, par=(0, 0, 0), yig=True, dur=3.0, adam=True, ek=None, n=16):
    S = Sahne()
    H.salon_ortam(S)
    S.ssao = 0.0
    H.salon(S)
    if yig:
        H.yigin(S, n)
        if n == 16:
            H.cubuk(S, -1.3, 2.35, 0.9, H.MAVI, parlak=par[0])
            H.cubuk(S, 0.0, 3.4, 1.5, H.KIRMIZI, parlak=par[1])
            H.cubuk(S, 1.25, 0.93, cek, H.SARI, parlak=par[2])
            if adam:
                H.kisi(S, 1.00, H.Z0 + 3.3 + min(cek, 3.2) + 0.02, 0, math.pi, 3)
    if kal:
        H.kalabalik(S, t)
    if ek:
        ek(S)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def sh_a1(u, t): return sl(u, t, (2.6, 6.9, 10.4), (1.2, 6.5, 9.6), (-0.2, 2.2, 0.5), fov=62, dur=4.4)
def sh_a2(u, t): return sl(u, t, (-4.9, 2.2, 7.0), (-4.6, 2.0, 5.9), (0.6, 1.9, 0.0), fov=56)
def sh_y1(u, t): return sl(u, t, (4.3, 1.2, 6.4), (3.4, 1.5, 5.6), (0, 2.9, -2.0), fov=60, kal=False, adam=False)
def sh_y4(u, t): return sl(u, t, (-4.8, 4.6, 6.6), (-2.8, 5.4, 6.8), (0, 2.8, -2.0), fov=58, kal=False, adam=False)


def sh_c1(u, t):
    p = [0.35 * win(t, Z["uc"] - 0.2 + 0.28 * i, Z["biri"] + 1, 0.2) for i in range(3)]
    return sl(u, t, (1.6, 3.2, 7.2), (1.0, 2.9, 6.6), (0, 2.5, 0.6), fov=56, kal=False, adam=False, par=p)


def sh_c0(u, t): return sl(u, t, (-4.6, 5.2, 4.6), (-3.6, 4.6, 5.4), (0.2, 2.3, 0.2), fov=60)


def sh_c2(u, t):                                          # otomatik: motorlu cubuk
    def ek(S):
        S.add(BOX, TRS((-1.3, 1.95, H.Z0 + 4.0), s=(0.5, 0.45, 0.6)), Mat(srgb((62, 92, 86)), 0.8, pat="boya", scale=2))
        S.add(BOX, TRS((-1.3, 0.87, H.Z0 + 4.0), s=(0.4, 1.74, 0.4)), H.AHSAP)
        for dz in (-0.18, 0.18):
            S.add(CYL, TRS((-1.3, 2.24, H.Z0 + 4.0 + dz), rz(math.pi / 2) @ ry(t * 3), (0.09, 0.3, 0.09)), H.CELIK)
    return sl(u, t, (0.9, 3.1, 4.2), (0.3, 2.9, 3.6), (-1.2, 2.15, 1.2), fov=48, kal=False, adam=False, par=(0.25, 0, 0), ek=ek)


def sh_c2b(u, t): return sl(u, t, (2.2, 4.4, 4.4), (1.7, 4.2, 3.8), (0.0, 3.2, 1.6), fov=48, kal=False, adam=False, par=(0, 0.25, 0))
def sh_c3(u, t): return sl(u, t, (3.6, 1.7, 4.4), (3.1, 1.6, 4.0), (0.9, 1.35, 1.0), fov=50, kal=False, cek=0.35, par=(0, 0, 0.15))


def sh_c4(u, t):
    c = 0.35 + 0.95 * sm((t - Z["cek"]) / 2.4)
    return sl(u, t, (2.9, 1.9, 4.6), (2.7, 1.7, 4.9), (0.9, 1.15, 1.6), (0.9, 1.2, 1.9), fov=48, kal=False, cek=c, par=(0, 0, 0.15))


def sh_bos(u, t):                                         # bos duvar tenisi salonu, ziplayan top
    def ek(S):
        f = (u * 0.85) % 1.0
        x = -1.6 + 1.9 * u
        S.add(SPH, TRS((x, 0.07 + 2.2 * 4 * f * (1 - f), -1.0 + 1.0 * u), s=0.10), Mat(srgb((30, 30, 34)), 0.85))
        S.add(("tr_raket", lambda: m_torus(0.17, 0.014, 48, 8)), TRS((1.5, 0.05, 1.8), ry(0.6), (2.2, 2.2, 2.75)), H.AHSAP)
        M = TRS((1.5, 0.06, 1.8), ry(0.6), 2.2)
        S.add(CYL, M @ align3((0, 0, 0.21), (0, 0, 0.62), 0.018), H.AHSAP)
        for k in range(-4, 5):
            L = math.sqrt(max(0.0, 1 - (k / 5.0) ** 2))
            S.add(BOX, M @ TRS((k * 0.033, 0, 0), s=(0.004, 0.004, 0.42 * L)), H.SIVA)
            S.add(BOX, M @ TRS((0, 0, k * 0.041), s=(0.34 * L, 0.004, 0.004)), H.SIVA)
    return sl(u, t, (1.9, 3.0, 8.8), (1.2, 2.6, 7.6), (0.2, 1.4, -2.0), fov=60, kal=False, yig=False, ek=ek)


def align3(a, b, r): return align(np.array(a), np.array(b), r)


def st(u, t, e0, e1, g0, g1=None, fov=50):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((-0.55, 0.28, 0.6))
    S.sun_col = (1.5, 1.2, 1.0)
    S.sky_zen, S.sky_hor = (0.14, 0.18, 0.28), (0.40, 0.40, 0.46)
    S.fog, S.fog_col = (0.0011, 0.012, 0.0, 0.75), (0.42, 0.44, 0.50)
    S.exposure, S.ssao, S.clouds = 0.72, 0.0, 0.8
    S.shadow_box = ((0, 5, 5), 62.0)
    H.stadyum(S)
    rng = np.random.default_rng(6)
    BN = [Mat(srgb(c), 0.96, pat="beton", scale=0.3) for c in ((126, 88, 72), (112, 104, 96), (140, 118, 94))]
    for i in range(46):                                   # cevre mahalle
        x, z = rng.uniform(-260, 260), rng.uniform(-240, -45)
        w, h, d = rng.uniform(12, 24), rng.uniform(9, 30), rng.uniform(12, 22)
        S.add(BOX, TRS((x, h / 2, z), s=(w, h, d)), BN[i % 3])
        S.add(BOX, TRS((x, h + 0.2, z), s=(w + 0.6, 0.5, d + 0.6)), Mat(srgb((180, 188, 200)), 0.97))
        for a in range(int(w // 4)):
            for b in range(int(h // 4)):
                S.add(BOX, TRS((x - w / 2 + 2.4 + 4 * a, 2.4 + 4 * b, z + d / 2 + 0.05), s=(1.3, 1.7, 0.1)), Mat(srgb((36, 40, 50)), 0.8, emi=(0.5, 0.36, 0.18) if rng.uniform() < 0.25 else (0, 0, 0)))
    H.kar(S, t, tuple(np.array(e0) * 0.6 + np.array(g0) * 0.4))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, near=0.3, far=6000), t)


def sh_s1(u, t): return st(u, t, (46, 20, 74), (34, 16, 66), (-6, 8, -6))
def sh_s2(u, t): return st(u, t, (-16, 2.6, 34), (-12, 3.0, 28), (6, 6.8, -6), fov=54)


def bl(u, t, e0, e1, g0, g1, kur, fov=46):
    S = Sahne()
    H.salon_ortam(S)
    S.shadow_box = ((0, 0.4, 0), 4.5)
    S.ssao_r = 0.15
    S.light((-2.5, 3.2, 2.5), 8.0, (1.0, 0.86, 0.66), 1.3)
    S.add(BOX, TRS((0, -0.40, 0), s=(40, 0.1, 40)), H.PARKE)
    S.add(BOX, TRS((0, 5, -7), s=(40, 14, 0.2)), H.SIVA)
    kur(S)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_g1(u, t):                                          # bloklar dizilir
    def kur(S):
        n = 0
        for j in range(5):
            for i in range(3):
                for k in range(2):
                    dus = sm((u * 9.0 - n + 13) / 2.0)
                    if dus > 0:
                        S.add(BOX, TRS(((i - 1) * 1.28 + 0.2 * (j % 2), -0.13 + 0.45 * j + (1 - dus) * 1.6, 0.5 - k * 0.9), s=(1.26, 0.43, 0.88)), H.GRAFIT[(i + j * 2 + k) % 3])
                    n += 1
    return bl(u, t, (3.4, 2.6, 5.6), (2.6, 3.0, 6.2), (0.1, 0.85, 0), (0.1, 1.05, 0), kur)


def sh_g2(u, t):                                          # blok ve uranyum diskleri
    def kur(S):
        H.blok(S, TRS((0, 0, 0)))
        H.blok(S, TRS((-1.0, 0, -1.15), ry(0.1)))
        for i, x in enumerate((-0.43, 0.43)):
            f = sm((u - 0.15 - 0.55 * i) / 0.8)
            H.disk(S, TRS((x, 0.085 + 0.85 * (1 - f), 0), rx(0.5 * (1 - f))), par=0.03)
        for x, z in ((1.25, 0.35), (1.6, -0.15), (1.2, -0.7)):
            H.disk(S, TRS((x, -0.35, z)), par=0.02)
    return bl(u, t, (1.1, 2.3, 2.9), (0.6, 2.1, 2.5), (0.1, 0.16, 0), (0.05, 0.12, 0), kur, fov=44)


def sh_k1(u, t):
    S = Sahne()
    H.salon_ortam(S)
    S.shadow_box = ((0, 0, 0), 3.0)
    S.add(BOX, TRS((0, 0, -0.2), s=(30, 30, 0.2)), H.SIVA)
    S.light((-1.5, 2.0, 2.4), 7.0, (1.0, 0.86, 0.66), 1.0)
    H.saat(S, TRS((0, 0, 0)), 15, 36, (t * 6) % 60 * 0.16 + 4)
    return ciz(S, kc(u, (0.9, 0.5, 5.0), (0.4, 0.2, 4.4), (0, 0, 0), fov=46), t)


def sh_z1(u, t):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.010, 0.013, 0.024)
    S.bloom, S.bloom_th = 0.45, 1.1
    S.parca_maskesiz = True
    H.kafes(S, t, u)
    return ciz(S, kc(u, (8, 5, 27), (4, 3, 30), (0, 0, 0), fov=50, dur=3.0), t)


def sh_p0(u, t): return sl(u, t, (4.9, 3.0, 6.9), (4.7, 3.4, 6.0), (-0.6, 1.8, 0.4), fov=58, cek=1.3)
def sh_p1(u, t): return sl(u, t, (-3.6, 6.4, 1.6), (-2.6, 6.2, 1.0), (0.6, 2.2, 6.4), fov=60, cek=1.3, n=15)


def ss(u, t, e0, e1, g0, g1=None, imza=12, fov=44):
    S = Sahne()
    H.salon_ortam(S)
    S.shadow_box = ((0, 1.5, 0), 6.0)
    S.light((-3, 5, 4), 12.0, (1.0, 0.86, 0.66), 1.3)
    S.add(BOX, TRS((0, -0.1, 0), s=(9, 0.2, 5)), H.AHSAP)
    S.add(BOX, TRS((0, 5, -9), s=(60, 30, 0.2)), H.SIVA)
    H.sise(S, TRS((0, 0, 0)), imza)
    for x, z in ((-2.2, 0.5), (2.3, -0.2), (3.0, 0.9), (-2.9, -0.8)):     # kagit bardaklar
        S.add(("tr_bardak", lambda: m_lathe([(0.0, 0.02), (0.30, 0.02), (0.42, 0.98), (0.40, 0.98), (0.28, 0.05), (0, 0.05)], 48)), TRS((x, 0, z)), Mat(srgb((196, 190, 176)), 0.95, pat="kagit", scale=2))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_b1(u, t): return ss(u, t, (2.6, 3.4, 8.6), (1.8, 3.0, 7.8), (0, 2.0, 0), imza=12)
def sh_b2(u, t): return ss(u, t, (-0.7, 1.75, 4.6), (0.4, 1.6, 4.2), (0, 1.35, 0), (0, 1.25, 0), imza=1 + u / 0.17)
def sh_y5(u, t): return sl(u, t, (-2.2, 6.6, 9.4), (-0.9, 6.9, 10.2), (0.2, 2.3, 0.0), fov=62, cek=1.3, dur=3.6)
def sh_son(u, t): return sl(u, t, (0.6, 6.8, 10.2), (1.8, 6.6, 9.8), (0, 2.3, 0.0), fov=62, cek=1.3, dur=4.0)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["tarih"] - 0.1, sh_s1), (Z["yer"] - 0.1, sh_s2), (Z["duvar"] - 0.1, sh_bos), (Z["ort"] - 0.1, sh_y1),
         (Z["graf"] - 0.1, sh_g1), (Z["bazi"] - 0.1, sh_g2), (Z["bu"] - 0.1, sh_y4), (Z["amer"] - 0.1, sh_c0), (Z["uc"] - 0.45, sh_c1), (Z["biri"] - 0.1, sh_c2), (Z["acil"] - 0.15, sh_c2b),
         (Z["ucun"] - 0.1, sh_c3), (Z["cek"] - 0.1, sh_c4), (Z["saat"] - 0.1, sh_k1), (Z["zin"] - 0.1, sh_z1), (Z["kendi"] - 0.1, sh_p0),
         (Z["peki"] - 0.1, sh_p1), (Z["bunun"] - 0.1, sh_b1), (Z["kut"] - 0.1, sh_b2), (Z["yani"] - 0.1, sh_y5), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["tarih"] - 0.1, [("SPOR SALONUNDA", WHITE, 84, None), ("49 KİŞİ", AMBER, 116, None), ("AMA MAÇ YOK", WHITE, 84, None)])
    kutu(img, t, Z["tarih"], Z["ort"] - 0.1, [("2 ARALIK 1942", AMBER, 98, None), ("CHICAGO", WHITE, 84, Z["yer"] + 0.2)])
    kutu(img, t, Z["ort"], Z["bu"] - 0.1, [("GRAFİT BLOKLAR", WHITE, 84, None), ("+ URANYUM DİSKLER", AMBER, 80, Z["bazi"])])
    kutu(img, t, Z["bu"], Z["amer"] - 0.1, [("DÜNYANIN İLK", WHITE, 88, None), ("NÜKLEER REAKTÖRÜ", AMBER, 84, Z["ilk"])])
    kutu(img, t, Z["amer"], Z["biri"] - 0.1, [("DOE'YE GÖRE", CYAN, 62, None), ("3 TAKIM KONTROL ÇUBUĞU", AMBER, 66, Z["uc"] - 0.3)])
    kutu(img, t, Z["biri"], Z["cek"] - 0.1, [("1. OTOMATİK", CYAN, 76, None), ("2. ACİL DURUM", (255, 120, 104), 76, Z["acil"]), ("3. ELDE TUTULAN", AMBER, 76, Z["ucun"])])
    kutu(img, t, Z["cek"], Z["saat"] - 0.1, [("ÇUBUK DIŞARI", WHITE, 88, None), ("ÇEKİLİYOR", AMBER, 96, None)])
    kutu(img, t, Z["saat"], Z["peki"] - 0.1, [("SAAT 15.36", AMBER, 108, None), ("TEPKİME SÜRÜYOR", WHITE, 78, Z["zin"])])
    kutu(img, t, Z["peki"], Z["bunun"] - 0.1, [("ORADA KİMLER VARDI?", CYAN, 76, None)])
    kutu(img, t, Z["bunun"], Z["yani"] - 0.1, [("TEK YAZILI KAYIT", WHITE, 82, None), ("BİR ŞİŞE ETİKETİ", AMBER, 86, Z["bunun"] + 1.2)])
    kutu(img, t, Z["yani"], END0, [("İLK REAKTÖR", WHITE, 92, None), ("SPOR SALONUNDA DOĞDU", AMBER, 72, Z["yani"] + 1.2)])


K.kur("render_ilk_reaktor_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
