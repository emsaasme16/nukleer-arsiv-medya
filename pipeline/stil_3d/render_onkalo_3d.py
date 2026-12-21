#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer atik 430 metre derine neden gomulur (nukleer-atik-430-metre-derine-neden-gomulur.mp4),
1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-21 acildi ve okundu): IAEA Bulletin, "A sustainable solution for spent fuel and high level waste disposal"
https://www.iaea.org/bulletin/a-sustainable-solution-for-spent-fuel-and-high-level-waste-disposal
(Onkalo 400-430 m, 10 km tunel + gelecek yuzyilda 40 km, bakir kap + bentonit kil + ana kaya, reaktorde 3-6 yil,
havuzda sogutma, on binlerce - milyonlarca yil yalitim, ilk devreye alan ulke).
Olculer temsili; marka/logo yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_onkalo_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import yakit
import yakit_yolu as YY
import render_yakit_havuzu_3d as hv

NAME = "nukleer-atik-430-metre-derine-neden-gomulur"
K = Kisa(NAME,
         vurgu=["430", "100", "Onkalo.", "ilk", "derin?", ("3", "6"), ("sıcak", "radyoaktiftir."), "havuzunda", "azalır.", "bakır",
                "bentonit", "kaya", "milyonlarca", "uzun.", "10", "40", "ilk", "kanalda", "takip"],
         kaynak=[("Uluslararası Atom Enerjisi Ajansı (IAEA):", WHITE, F_SB),
                 ("IAEA Bulletin, A sustainable solution", MUTED, F_M), ("for spent fuel and high level waste disposal", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), bur=zt("Burası"), kul=zt("Kullanılmış"), pek=zt("Peki"), yak=zt("Yakıt", 2), cik=zt("Çıktığında"),
         onc=zt("Önce"), isi=zt("Isısı"), ulu=zt("Uluslararası"), pas=zt("paslanmaya"), kap=zt("Kapların"), en=zt("En"),
         bu=zt("Bu", 3), mil=zt("milyonlarca"), ati=zt("Atığın"), bug=zt("Bugün"), onu=zt("Önümüzdeki"), fin=zt("Finlandiya,"))

BAKIR = Mat(srgb((178, 104, 66)), 0.55, 0.85, pat="fircali", scale=1.2)
BAKIR_K = Mat(srgb((140, 82, 54)), 0.6, 0.8, pat="fircali", scale=2.0)
BENTONIT = Mat(srgb((172, 160, 132)), 1.0, 0.0, pat="beton", scale=2.5)
GRANIT = Mat(srgb((84, 78, 80)), 0.95, 0.0, pat="beton", scale=0.9)
KAYA_D = Mat(srgb((98, 96, 94)), 0.97, 0.0, pat="beton", scale=0.7)


class bakir_kap:
    """yakit_yolu modellerinde celik kap yerine bakir kap (tunel ve kanister celik malzemeyi kullanir)."""
    def __enter__(self):
        self.c, self.k = YY.CELIK, YY.CELIK_K
        YY.CELIK, YY.CELIK_K = BAKIR, BAKIR_K

    def __exit__(self, *a):
        YY.CELIK, YY.CELIK_K = self.c, self.k


# ----------------------------------------------------------------- tunel ici
def tunel(u, t, e0, e1, g0, g1, indir=1.0, fov=50):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.01, 0.01, 0.012)
    S.sun_dir = norm((0.2, 1.0, 0.1))
    S.sun_col = (0.25, 0.24, 0.22)
    S.amb, S.env = 0.35, 0.3
    S.exposure = 1.1
    S.ssao = 0.0
    S.shadow_box = ((0, 2.5, -10), 16.0)
    S.fog = (0.02, 0.0, 0.0, 0.6)
    S.fog_col = (0.03, 0.028, 0.026)
    with bakir_kap():
        YY.tunel(S, t, indir=indir)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, far=200), t)


def sh_t1(u, t): return tunel(u, t, (1.5, 3.4, 9.0), (1.2, 3.2, 6.0), (-0.2, 1.2, -12.0), (-0.2, 1.0, -10.0))
def sh_t1b(u, t): return tunel(u, t, (-1.6, 2.2, 1.0), (-1.4, 2.0, -1.5), (1.0, 0.8, -16.0), (0.8, 0.6, -16.0), fov=50)
def sh_t2(u, t): return tunel(u, t, (-1.4, 1.2, 3.0), (-1.2, 1.4, 1.4), (0.6, 2.4, -18.0), (0.4, 2.2, -18.0), fov=52)
def sh_t3(u, t): return tunel(u, t, (1.5, 3.0, 3.8), (1.2, 2.8, 3.0), (0, 1.2, -2.0), (0, 0.6, -2.0), indir=sm(clamp01(u / 2.6)), fov=48)


# ----------------------------------------------------------------- kaya kesiti (yuzey + 430 m derinlik)
def kesit_sahne(t, tunel_k=1.0):
    S = Sahne()
    gunduz(S)
    S.fog = (0.0, 0.0, 0.0, 0.0)
    S.exposure = 0.75
    S.ssao = 0.0
    S.shadow_box = ((-40, -200, 0), 400)
    S.add(BOX, TRS((0, -0.65, -1800), s=(3000, 0.1, 3000)), Mat(srgb((74, 82, 56)), 1.0, 0.0, pat="cim", scale=0.05))
    YY.kaya_kesiti(S, TRS((0, 0, 0)), tunel_k=tunel_k, sahne_genis=1600.0)
    for (y0, y1, c) in ((-0.7, -7.0, (86, 64, 44)), (-7.0, -60.0, (122, 112, 98)), (-60.0, -260.0, (92, 88, 86)), (-260.0, -560.0, (70, 62, 64))):
        S.add(BOX, TRS((0, (y0 + y1) / 2, 0.05), s=(1600.0, y0 - y1, 0.1)), Mat(srgb(c), 0.97, 0.0, pat="duz"))
    return S


def olcu(img, cam, a, b, txt, k):
    if k <= 0.003:
        return
    (x0, y0), (x1, y1) = proj(cam, a), proj(cam, b)
    ov = img.copy()
    for (xa, ya, xb, yb) in ((x0, y0, x1, y1), (x0 - 18, y0, x0 + 18, y0), (x1 - 18, y1, x1 + 18, y1)):
        cv2.line(ov, (int(xa), int(ya)), (int(xb), int(yb)), (20, 30, 50), 11, cv2.LINE_AA)
        cv2.line(ov, (int(xa), int(ya)), (int(xb), int(yb)), AMBER, 5, cv2.LINE_AA)
    img[:] = blend(img, ov, k)
    blit(img, pill(txt, F_XB, 54, NAVYTXT, AMBER, padx=26, pady=10, fill=AMBER, fill_a=0.95), int(x0) - 120, int((y0 + y1) / 2), op=k)


def kesit(u, t, e0, e1, g0, g1, fov=48, tunel_k=1.0, cetvel=0.0):
    cam = kc(u, e0, e1, g0, g1, fov=fov, far=8000)
    img = ciz(kesit_sahne(t, tunel_k), cam, t)
    olcu(img, cam, (205, 0, 0), (205, YY.DEP_Y, 0), "430 m", cetvel)
    return img


def sh_k1(u, t): return kesit(u, t, (60, -120, 760), (50, -140, 700), (40, -210, 0), (40, -220, 0), cetvel=fade(u, 0.3, 0.9))
def sh_k2(u, t): return kesit(u, t, (-320, 120, 900), (-260, 60, 860), (-20, -130, 0), (10, -200, 0), 46)
def sh_k3(u, t): return kesit(u, t, (40, -400, 520), (40, -230, 900), (40, -420, 0), (40, -240, 0), 48)
def sh_k4(u, t): return kesit(u, t, (320, -180, 720), (300, -190, 700), (60, -290, 0), (60, -300, 0), 48, tunel_k=0.2)
def sh_k5(u, t): return kesit(u, t, (300, -190, 700), (260, -200, 690), (60, -300, 0), (60, -310, 0), 48, tunel_k=0.2 + 0.8 * sm(clamp01((u - 0.3) / 2.2)))


# ----------------------------------------------------------------- yuzey tesisi (orman ortasinda)
def yuzey(u, t, e0, e1, g0, g1, fov=46, aksam=0.0):
    cam = kc(u, e0, e1, g0, g1, fov=fov, far=6000)
    S = Sahne()
    gunduz(S)
    if aksam > 0:
        S.sun_dir = norm((-0.75, 0.30, -0.55))
        S.sun_col = (2.9, 2.3, 1.7)
    S.exposure = 0.8
    S.ssao = 0.0
    S.bloom, S.bloom_th = 0.2, 2.5
    S.add(BOX, TRS((-70, 0.08, -10), s=(150, 0.2, 60)), ZEMIN_MAT)
    boya = Mat(srgb((170, 168, 162)), 0.85, 0.05, pat="boya", scale=0.3)
    cam_m = Mat(srgb((34, 44, 56)), 0.5, 0.1, pat="duz")
    kenar = Mat(srgb((120, 122, 124)), 0.8, 0.2, pat="fircali", scale=1.0)
    for (x, w, h, d) in ((-120, 24, 12, 18), (-80, 30, 8, 20), (-40, 14, 18, 14)):
        S.add(BOX, TRS((x, h / 2, -d / 2 - 4), s=(w, h, d)), boya)
        S.add(BOX, TRS((x, h + 0.3, -d / 2 - 4), s=(w + 0.6, 0.6, d + 0.6)), kenar)
        for yy in np.arange(2.4, h - 1.0, 3.4):
            S.add(BOX, TRS((x, yy, -3.9), s=(w - 2.0, 1.1, 0.25)), cam_m)
            S.add(BOX, TRS((x + w / 2 + 0.02, yy, -d / 2 - 4), s=(0.25, 1.1, d - 2.0)), cam_m)
    S.add(BOX, TRS((-120, 14, -8), s=(7, 28, 7)), boya)
    S.add(BOX, TRS((-120, 28.6, -8), s=(8, 1.2, 8)), kenar)
    for k in range(6):
        S.add(CYL, TRS((-116.5 + 0.0, 2 + 4.4 * k, -4.45), s=(0.12, 0.12, 0.12)), kenar)
    S.add(BOX, TRS((-15, 3.5, -2), s=(12, 7, 10)), YY.BETON_K)                        # rampa agzi
    S.add(BOX, TRS((-15, 2.6, 3.05), s=(7, 5.2, 0.1)), Mat(srgb((12, 13, 15)), 1.0, 0.0))
    for i in range(5):
        S.add(BOX, TRS((-118 + 22 * i, 1.0, 14), s=(4.2, 1.8, 2.0)), Mat(srgb((60 + 30 * (i % 3), 70, 90)), 0.7, 0.2, pat="boya"))
    if G.Q2:
        import cevre
        cevre.cevre_doldur(S, (-70, 0, -10), 80.0, 31, "bina_gunduz", goz=cam.eye, t=t, bos=((-70.0, -10.0, 70.0),))
    else:
        YY.agaclar(S, n=60, r0=90.0, r1=200.0, seed=5)
    return ciz(S, cam, t)


def sh_y1(u, t): return yuzey(u, t, (40, 70, 170), (20, 62, 150), (-70, 6, -10), (-70, 4, -12))
def sh_y2(u, t): return yuzey(u, t, (-190, 50, 120), (-175, 44, 110), (-60, 8, -10), (-55, 8, -10), 48, aksam=1.0)
def sh_son(u, t): return tunel(u, t, (0.0, 2.6, 4.0), (0.0, 2.5, 2.4), (0, 1.6, -20.0), (0, 1.6, -20.0), fov=50)


# ----------------------------------------------------------------- reaktor ve havuz
def lift(u):
    def f(k):
        return 0.6 + 2.6 * sm(clamp01(u / 3.0)) if k == hv.SEC[0] else 0.0
    return f


def sh_r1(u, t):
    x, z = yakit.core_positions()[hv.SEC[0]]
    return hv.cekirdek_kaldir(t, kc(u, (0.2, 6.4, 2.0), (0.1, 6.8, 1.8), (x, 4.6, z), (x, 5.6, z), fov=46, ap=0.03), lift(u))


def sh_r2(u, t): return hv.su_alti_raf(t, kc(u, (1.5, -5.0, 4.0), (1.2, -5.4, 3.4), (0, -7.6, 0), (0, -7.6, 0), fov=46, ap=0.04), sicak=1.0)
def sh_h1(u, t): return hv.havuz_sahne(t, kc(u, (9.0, 7.5, 12.0), (8.0, 7.0, 11.0), (-1.0, -2.0, 0), (-1.2, -2.2, 0), fov=50))
def sh_h2(u, t): return hv.havuz_sahne(t, kc(u, (-7.6, 6.0, 6.6), (-7.2, 5.6, 6.2), (0.0, -8.0, 0), (0.2, -8.2, 0), fov=50), sicak=0.2, ust=False)


# ----------------------------------------------------------------- katmanlar: bakir kap, bentonit, ana kaya (kesit)
HOLE_H = 6.0
TABAN = -HOLE_H - 0.1


def katman(u, t, e0, e1, g0, g1, ben=0.0, kaya=0.0, kesik=True, fov=44):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.012, 0.012, 0.014)
    S.sun_dir = norm((-0.35, 0.85, 0.55))
    S.sun_col = (1.6, 1.52, 1.4)
    S.amb, S.env = 0.4, 0.3
    S.exposure = 1.0
    S.ssao = 0.0
    S.bloom, S.bloom_th = 0.15, 2.5
    S.shadow_box = ((0, -3, 0), 7.0)
    S.add(BOX, TRS((0, -HOLE_H - 0.6, -3), s=(30, 1.0, 30)), Mat(srgb((40, 39, 38)), 1.0, 0.0, pat="beton", scale=0.7))
    S.add(BOX, TRS((0, -3, -9.0), s=(30, 14, 1.0)), Mat(srgb((30, 29, 28)), 1.0, 0.0, pat="beton", scale=0.5))
    S.light((3.0, 1.5, 4.0), 12.0, (1.0, 0.95, 0.86), 0.9)
    S.light((0.6, TABAN + 2.2, 2.4), 5.0, (1.0, 0.96, 0.9), 0.7)
    with bakir_kap():
        if kesik:
            YY.kanister(S, TRS((0, TABAN + 0.5, 0), s=0.62), cut=1.0)
            S.add(CYL, TRS((0, TABAN + 0.47, 0), s=(0.54, 0.14, 0.54)), BAKIR)
        else:
            S.add(("onk_kap", lambda: m_lathe([(0.53, 0.0), (0.53, 3.0)], 64, cap0=True, cap1=True)), TRS((0, TABAN + 0.5, 0)), BAKIR)
    if ben > 0.003:
        h = (HOLE_H - 0.5) * ben
        S.add(("onk_ben", lambda: yakit.m_arc_tube(1.25, 0.56, math.pi, 2 * math.pi, 72)), TRS((0, TABAN + 0.5 + h / 2, 0), s=(1, h, 1)), BENTONIT)
        S.add(CYL, TRS((0, TABAN + 0.25, 0), s=(1.25, 0.5 * min(1.0, ben * 4), 1.25)), BENTONIT)
    if kaya > 0.003:
        h = HOLE_H * sm(kaya)
        S.add(("onk_kaya", lambda: yakit.m_arc_tube(4.1, 1.27, math.pi, 2 * math.pi, 72)), TRS((0, TABAN + h / 2, 0), s=(1, h, 1)), GRANIT)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, far=200), t)


def sh_b1(u, t): return katman(u, t, (2.8, -2.6, 7.6), (2.2, -2.8, 7.0), (0, -4.4, 0), (0, -4.5, 0), kesik=False)
def sh_b2(u, t): return katman(u, t, (-2.2, -2.2, 6.4), (-1.7, -2.4, 6.0), (0, -4.3, 0), (0, -4.4, 0))
def sh_b3(u, t): return katman(u, t, (2.4, -0.6, 6.0), (2.0, -0.8, 5.6), (0, -3.4, 0), (0, -3.4, 0), ben=sm(clamp01(u / 1.8)))
def sh_b4(u, t): return katman(u, t, (3.6, 0.6, 9.4), (3.2, 0.4, 8.8), (0, -3.2, 0), (0, -3.2, 0), ben=1.0, kaya=clamp01(u / 1.6), fov=46)
def sh_b5(u, t): return katman(u, t, (-3.8, 0.8, 8.8), (-2.6, 0.4, 9.4), (0, -3.2, 0), (0, -3.2, 0), ben=1.0, kaya=1.0, fov=46)


SHOTS = [(-1.0, sh_t1), (2.3, sh_t1b), (Z["ama"] - 0.1, sh_k1), (Z["bur"] - 0.1, sh_y1), (Z["kul"] - 0.1, sh_k2), (Z["pek"] - 0.1, sh_t2),
         (Z["yak"] - 0.1, sh_r1), (Z["cik"] - 0.1, sh_r2), (Z["onc"] - 0.1, sh_h1), (Z["isi"] - 0.1, sh_h2), (Z["ulu"] - 0.1, sh_b1),
         (Z["pas"] - 0.3, sh_b2), (Z["kap"] - 0.1, sh_b3), (Z["en"] - 0.1, sh_b4), (Z["bu"] - 0.1, sh_t3), (Z["mil"] - 0.3, sh_b5),
         (Z["ati"] - 0.1, sh_k3), (Z["bug"] - 0.1, sh_k4), (Z["onu"] - 0.1, sh_k5), (Z["fin"] - 0.1, sh_y2), (END0, sh_son)]
BAK, BEN, YS = (236, 150, 104), (222, 206, 160), (126, 232, 110)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU TÜNELLER", WHITE, 70, None), ("430 METRE", AMBER, 132, None), ("DERİNDE", WHITE, 92, None)])
    kutu(img, t, Z["ama"], Z["bur"] - 0.1, [("AMA KAZI", WHITE, 84, None), ("100 YIL DAHA SÜRECEK", AMBER, 76, Z["ama"] + 0.5)])
    kutu(img, t, Z["bur"], Z["pek"] - 0.1, [("ONKALO, FİNLANDİYA", WHITE, 74, None), ("DÜNYANIN İLK", AMBER, 84, Z["kul"]), ("DERİN DEPOSU", AMBER, 84, Z["kul"] + 0.3)])
    kutu(img, t, Z["pek"], Z["yak"] - 0.1, [("NEDEN BU KADAR", WHITE, 84, None), ("DERİN?", AMBER, 120, None)])
    kutu(img, t, Z["yak"], Z["onc"] - 0.1, [("REAKTÖRDE 3-6 YIL", WHITE, 76, None), ("ÇOK SICAK", KIR, 88, Z["cik"] + 0.6), ("ÇOK RADYOAKTİF", KIR, 84, Z["cik"] + 1.9)])
    kutu(img, t, Z["onc"], Z["ulu"] - 0.1, [("ÖNCE HAVUZDA", WHITE, 84, None), ("SOĞUTULUR", CYAN, 96, Z["onc"] + 0.8)])
    kutu(img, t, Z["ulu"], Z["kap"] - 0.1, [("IAEA'YA GÖRE", CYAN, 62, None), ("1. BAKIR KAP", BAK, 92, Z["pas"] + 0.9)])
    kutu(img, t, Z["kap"], Z["en"] - 0.1, [("1. BAKIR KAP", BAK, 70, None), ("2. BENTONİT KİL", BEN, 84, Z["kap"] + 0.9)])
    kutu(img, t, Z["en"], Z["bu"] - 0.1, [("1. BAKIR KAP", BAK, 62, None), ("2. BENTONİT KİL", BEN, 62, None), ("3. ANA KAYA", WHITE, 84, Z["en"] + 0.8)])
    kutu(img, t, Z["bu"], Z["ati"] - 0.1, [("ON BİNLERCE", WHITE, 84, None), ("MİLYONLARCA YIL", AMBER, 88, Z["mil"] - 0.1), ("YALITIM", WHITE, 76, Z["mil"] + 0.7)])
    kutu(img, t, Z["ati"], Z["bug"] - 0.1, [("TEHLİKE SÜRESİNDEN", WHITE, 78, None), ("ÇOK DAHA UZUN", YS, 92, Z["ati"] + 1.2)])
    kutu(img, t, Z["bug"], Z["fin"] - 0.1, [("BUGÜN 10 KM TÜNEL", WHITE, 76, None), ("100 YILDA +40 KM", AMBER, 84, Z["onu"] + 0.4)])
    kutu(img, t, Z["fin"], END0, [("DEVREYE ALAN", WHITE, 84, None), ("İLK ÜLKE", AMBER, 120, Z["fin"] + 1.4)])


KIR = (255, 120, 104)
K.kur("render_onkalo_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
