#!/usr/bin/env python3
"""Gercekci 3D Short: Bir nukleer santral kac kilometrekare kaplar? (santral-kac-kilometrekare-kaplar.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-21 yerel Shorts gorevi (acilis kalibi: somut nesne + kaynakli sayi + "ama").
Kaynak (2026-12-21 acildi ve okundu): ABD Enerji Bakanligi (DOE), Office of Nuclear Energy, "3 Reasons Why Nuclear is Clean
and Sustainable" https://www.energy.gov/ne/articles/3-reasons-why-nuclear-clean-and-sustainable
("A typical 1,000-megawatt nuclear facility in the United States needs a little more than 1 square mile to operate. NEI says
wind farms require 360 times more land area ... and solar photovoltaic plants require 75 times more space."; "more than 3 million
solar panels ... or more than 430 wind turbines (capacity factor not included)"; yakit enerji yogunlugu "about 1 million times").
1 mil kare = 2,59 km2. Alan karelerinin kenarlari olcekli: 1,61 km, x sqrt(75) = 13,9 km, x sqrt(360) = 30,5 km.
Panel, turbin ve santral bicimleri temsili; marka/logo yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_santral_alan_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import santral
import render_sogutma_kulesi_3d as sk
import render_yakit_peleti_3d as yp

NAME = "santral-kac-kilometrekare-kaplar"
K = Kisa(NAME,
         vurgu=["3", "km²'ye", "1.000", "yer", "75", "360", "430'dan", "tam", "nereden", "Yakıttan.", "milyon", "elektrik.", "kanalda", "takip"],
         kaynak=[("Amerikan Enerji Bakanlığı (DOE):", WHITE, F_SB), ("3 Reasons Why Nuclear is", MUTED, F_M),
                 ("Clean and Sustainable", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), amer=zt("Amerikan"), bin=zt("1.000"), peki=zt("Peki"), nuk=zt("Nükleer"), yet=zt("75"), ruz=zt("Rüzgar"),
         tur=zt("Türbinle"), bu=zt("Bu", 3), fark=zt("Fark"), yak=zt("Yakıttan."), bak=zt("Bakanlığa"), mil=zt("milyon"), az=zt("Az"))

MERKEZ = (0.0, 0.0, -40.0)
KENAR = 1609.0                        # 1 mil kare -> kenar 1,61 km (2,59 km2)
PANEL_M = Mat(srgb((22, 32, 60)), 0.45, 0.15, pat="fircali", scale=3.0)
CERCEVE = Mat(srgb((176, 180, 186)), 0.5, 0.6, pat="fircali", scale=2.0)
CELIK_D = Mat(srgb((150, 152, 156)), 0.6, 0.5, pat="fircali", scale=1.0)
BEYAZ = Mat(srgb((226, 228, 230)), 0.45, 0.05, pat="boya", scale=0.5)
TARLA = [Mat(srgb(c), 1.0, 0.0, pat="cim", scale=0.05) for c in ((92, 104, 52), (120, 116, 64), (74, 92, 46), (132, 124, 82))]
GUNES_RENK, RUZ_RENK = (96, 176, 255), (126, 232, 110)


def gun(S, aksam=0.0):
    sk.ortam(S)
    if aksam > 0:
        S.sun_dir = norm((-0.75, 0.16 + 0.2 * (1 - aksam), -0.55))
        S.sun_col = (2.6, 1.9, 1.3)
        S.sky_hor = (0.62, 0.48, 0.42)
        S.exposure = 0.78


# ----------------------------------------------------------------- santral (gunduz)
def santral_sahne(u, t, e0, e1, g0, g1, fov=46, aksam=0.0):
    cam = kc(u, e0, e1, g0, g1, fov=fov, far=9000)
    S = Sahne()
    gun(S, aksam)
    santral.plant_pwr(S, t, night=False, steam=0.06, people=False, goz=cam.eye)
    S.exposure *= 0.92
    return ciz(S, cam, t)


def sh_p1(u, t): return santral_sahne(u, t, (260, 120, 330), (230, 110, 300), (0, 30, -60), (0, 30, -70), 46)
def sh_p2(u, t): return santral_sahne(u, t, (-300, 150, 240), (-260, 140, 280), (10, 20, -40), (20, 20, -40), 46)
def sh_p3(u, t): return santral_sahne(u, t, (180, 40, 210), (150, 46, 230), (0, 40, -20), (0, 44, -30), 48)
def sh_p4(u, t): return santral_sahne(u, t, (360, 210, 420), (330, 230, 380), (0, 20, -80), (0, 20, -80), 46)
def sh_son(u, t): return santral_sahne(u, t, (420, 260, 520), (400, 270, 500), (0, 40, -80), (0, 40, -80), 46)


# ----------------------------------------------------------------- gunes santrali
def gunes_sahne(u, t, e0, e1, g0, g1, fov=46, aksam=0.0):
    cam = kc(u, e0, e1, g0, g1, fov=fov, far=9000)
    S = Sahne()
    gun(S, aksam)
    S.shadow_box = ((0, 0, -120), 200)
    L, nrow, dz = 260.0, 46, 7.0
    S.add(BOX, TRS((0, 0.06, -nrow * dz / 2 + 4), s=(L + 30, 0.12, nrow * dz + 20)), ZEMIN_MAT.but(col=srgb((112, 106, 92))))
    ex, ez = cam.eye[0], cam.eye[2]
    for r in range(nrow):
        z = -r * dz
        S.add(BOX, TRS((0, 1.7, z), rx(-0.5), (L, 0.06, 4.2)), PANEL_M)
        yakin = abs(z - ez) < 70 and abs(ex) < 200
        if yakin:
            for x in np.arange(-L / 2, L / 2 + 0.1, 2.05):              # modul cerceveleri
                S.add(BOX, TRS((x, 1.72, z), rx(-0.5), (0.05, 0.07, 4.22)), CERCEVE)
            S.add(BOX, TRS((0, 1.72, z), rx(-0.5), (L, 0.07, 0.05)), CERCEVE)
            for x in np.arange(-L / 2 + 2, L / 2, 8.0):                  # ayaklar
                S.add(BOX, TRS((x, 0.9, z - 0.6), s=(0.12, 1.8, 0.12)), CELIK_D)
                S.add(BOX, TRS((x, 0.55, z + 0.9), s=(0.12, 1.1, 0.12)), CELIK_D)
    S.add(BOX, TRS((L / 2 + 10, 1.4, 8), s=(6, 2.8, 3)), BEYAZ)            # inverter kosku
    if G.Q2:
        import cevre
        cevre.cevre_doldur(S, (0.0, 0.0, -nrow * dz / 2 + 4), 190.0, 23, "bina_gunduz", goz=cam.eye, t=t,
                           bos=((0.0, -nrow * dz / 2 + 4, 175.0),))
    else:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), sk.CIM_MAT)
    return ciz(S, cam, t)


def sh_g1(u, t): return gunes_sahne(u, t, (-40, 9, 22), (-30, 8.5, 16), (10, 1.5, -40), (14, 1.5, -46), 48)
def sh_g2(u, t): return gunes_sahne(u, t, (-210, 120, 120), (-190, 130, 100), (0, 0, -150), (10, 0, -150), 46)
def sh_g3(u, t): return gunes_sahne(u, t, (60, 12, 26), (52, 12, 20), (-10, 2, -60), (-14, 2, -64), 48)


# ----------------------------------------------------------------- ruzgar ciftligi
def ruzgar_turbini(S, x, z, t, faz=0.0):
    S.add(CYL, TRS((x, 22.5, z), s=(2.3, 45, 2.3)), BEYAZ)
    S.add(CYL, TRS((x, 67.5, z), s=(1.7, 45, 1.7)), BEYAZ)
    S.add(BOX, TRS((x, 91.5, z - 1.0), s=(3.2, 3.4, 10.0)), BEYAZ)
    S.add(CYL, TRS((x, 91.5, z + 4.6), rx(math.pi / 2), (1.5, 2.4, 1.5)), BEYAZ)
    a0 = t * 1.1 + faz
    for k in range(3):
        a = a0 + k * 2 * math.pi / 3
        S.add(BOX, TRS((x + 29.0 * math.cos(a), 91.5 + 29.0 * math.sin(a), z + 5.4), rz(a), (55.0, 2.0, 0.45)), BEYAZ)


def ruzgar_sahne(u, t, e0, e1, g0, g1, fov=46, aksam=0.0):
    cam = kc(u, e0, e1, g0, g1, fov=fov, far=12000)
    S = Sahne()
    gun(S, aksam)
    S.fog = (0.00025, 0.0, 0.0, 0.5)
    S.shadow_box = ((0, 0, -500), 700)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(30000, 1, 30000)), sk.CIM_MAT)
    rng = np.random.default_rng(4)
    for i in range(-6, 7):                                      # tarlalar
        for j in range(0, 10):
            S.add(BOX, TRS((i * 180 + rng.uniform(-20, 20), 0.03 + 0.002 * ((i + j) % 3), -j * 160 + 60), s=(170, 0.05, 150)),
                  TARLA[(i * 7 + j * 3) % 4])
    S.add(BOX, TRS((0, 0.08, 40), s=(3000, 0.1, 7)), ZEMIN_MAT.but(pat="asfalt", scale=1.0))
    for i in range(-3, 4):
        for j in range(0, 6):
            ruzgar_turbini(S, i * 320 + (j % 2) * 160, -j * 300 - 80, t, faz=i * 1.7 + j * 0.9)
    return ciz(S, cam, t)


def sh_w1(u, t): return ruzgar_sahne(u, t, (60, 30, 160), (50, 34, 140), (0, 80, -80), (0, 84, -80), 48)
def sh_w2(u, t): return ruzgar_sahne(u, t, (-500, 240, 420), (-460, 250, 380), (0, 60, -700), (20, 60, -700), 46)
def sh_w3(u, t): return ruzgar_sahne(u, t, (220, 40, 200), (200, 44, 180), (0, 80, -500), (0, 80, -500), 46, aksam=1.0)


# ----------------------------------------------------------------- kuşbakışı alan karşılaştırması
def kare(img, cam, kenar, col, k, y=0.0):
    if k <= 0.003:
        return
    h = kenar / 2
    P = [proj(cam, (MERKEZ[0] + sx * h, y, MERKEZ[2] + sz * h)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if any(p[0] < -900 for p in P):
        return
    pts = np.array(P, np.int32)
    ov = img.copy()
    cv2.fillPoly(ov, [pts], col, cv2.LINE_AA)
    img[:] = blend(img, ov, 0.26 * k)
    ov = img.copy()
    cv2.polylines(ov, [pts], True, (12, 18, 30), 12, cv2.LINE_AA)
    cv2.polylines(ov, [pts], True, col, 6, cv2.LINE_AA)
    img[:] = blend(img, ov, k)


def harita(u, t, e0, e1, kat=(), fov=46, cevre_yok=False):
    cam = kc(u, e0, e1, MERKEZ, None, fov=fov, near=20.0, far=400000)
    S = Sahne()
    gun(S)
    S.fog = (0.000004, 0.0, 0.0, 0.35)
    S.shadow_box = (MERKEZ, 400)
    S.add(PLANE_HI, TRS((0, -0.4, 0), s=(400000, 1, 400000)), sk.CIM_MAT.but(scale=0.002))
    rng = np.random.default_rng(9)
    for k in range(90):                                         # uzak orman ve tarla lekeleri
        x, z, s = rng.uniform(-60000, 60000), rng.uniform(-80000, 30000), rng.uniform(1500, 6000)
        S.add(BOX, TRS((x, 0.02 + 0.001 * k, z), ry(rng.uniform(0, 3)), (s, 0.05, s * rng.uniform(0.5, 1.2))),
              Mat(srgb((48, 64, 40) if k % 2 else (104, 108, 70)), 1.0, 0.0, pat="cim", scale=0.001))
    import cevre
    acik = cevre.ACIK
    if cevre_yok:
        cevre.ACIK = False
        for k in range(260):                                    # yakin tarla ve koru lekeleri
            x, z, s = rng.uniform(-18000, 18000), rng.uniform(-22000, 12000), rng.uniform(250, 1400)
            S.add(BOX, TRS((x, 0.12 + 0.001 * (k % 50), z), ry(rng.uniform(0, 3)), (s, 0.05, s * rng.uniform(0.4, 1.0))),
                  TARLA[k % 4] if k % 3 else Mat(srgb((40, 58, 36)), 1.0, 0.0, pat="cim", scale=0.01))
    try:
        santral.plant_pwr(S, t, night=False, steam=0.06, people=False, goz=cam.eye)
    finally:
        cevre.ACIK = acik
    img = ciz(S, cam, t)
    for (kenar, col, k) in kat:
        kare(img, cam, kenar, col, k)
    return img


def sh_a1(u, t):
    img = harita(u, t, (0, 2600, 1700), (0, 3200, 2200), kat=((KENAR, AMBER, fade(u, 0.3, 0.9)),))
    return img


def sh_a2(u, t): return harita(u, t, (0, 3200, 2200), (0, 4300, 3000), kat=((KENAR, AMBER, 1.0),))


def sh_a3(u, t):
    k = sm(clamp01((u - 0.5) / 2.0))
    return harita(u, t, (0, 5200, 3600), (0, 26000, 18000), kat=((KENAR * (1 + (math.sqrt(75) - 1) * k), GUNES_RENK, fade(u, 0.3, 0.7)),
                                                              (KENAR, AMBER, 1.0)), cevre_yok=True)


def sh_a4(u, t):
    k = sm(clamp01((u - 0.3) / 2.0))
    return harita(u, t, (0, 26000, 18000), (0, 70000, 48000), cevre_yok=True,
                  kat=((KENAR * (math.sqrt(75) + (math.sqrt(360) - math.sqrt(75)) * k), RUZ_RENK, fade(u, 0.2, 0.6)),
                       (KENAR * math.sqrt(75), GUNES_RENK, 1.0), (KENAR, AMBER, 1.0)))


# ----------------------------------------------------------------- yakit
def sh_f1(u, t): return yp.seramik_sahne(t, yp.kam((0.06 - 0.01 * u / 2, 0.06, 0.09), (0.0, 0.005, 0.0), 34, near=0.002, far=5, ap=0.4))
def sh_f2(u, t): return yp.demet_sahne(t, yp.kam((1.4, 0.8 + 1.0 * u / 3, 2.2), (0.0, 1.0 + 1.0 * u / 3, 0.0), 44, ap=0.1))
def sh_f3(u, t): return yp.demet_sahne(t, yp.kam((0.35 + 0.05 * u, 4.9, 0.45), (0.0, 3.9, 0.0), 40, ap=0.08))


SHOTS = [(-1.0, sh_p1), (2.2, sh_g1), (Z["ama"] - 0.1, sh_a1), (Z["amer"] - 0.1, sh_p2), (Z["bin"] - 0.1, sh_p3),
         (Z["peki"] - 0.1, sh_a2), (Z["nuk"] - 0.1, sh_a3), (Z["yet"] - 0.4, sh_g2), (Z["ruz"] - 0.1, sh_a4),
         (Z["tur"] - 0.1, sh_w1), (Z["tur"] + 2.0, sh_w2), (Z["bu"] - 0.1, sh_g3), (Z["bu"] + 2.3, sh_w3),
         (Z["fark"] - 0.1, sh_f1), (Z["bak"] - 0.1, sh_f2), (Z["bak"] + 2.9, sh_f3), (Z["az"] - 0.1, sh_p4), (END0, sh_son)]
GR = (126, 232, 110)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU SANTRAL =", WHITE, 74, None), ("3 MİLYON+", AMBER, 120, 0.9), ("GÜNEŞ PANELİ", WHITE, 80, 1.9)])
    kutu(img, t, Z["ama"], Z["amer"] - 0.1, [("AMA YALNIZ", WHITE, 78, None), ("≈ 2,6 KM²", AMBER, 128, Z["ama"] + 0.9)])
    kutu(img, t, Z["amer"], Z["peki"] - 0.1, [("AMERİKAN ENERJİ", CYAN, 60, None), ("BAKANLIĞI'NA GÖRE", CYAN, 60, None),
                                              ("1.000 MW", AMBER, 112, Z["bin"]), ("TİPİK SANTRAL", WHITE, 70, Z["bin"] + 0.5)])
    kutu(img, t, Z["peki"], Z["nuk"] - 0.1, [("AYNI ELEKTRİK İÇİN", WHITE, 74, None), ("NE KADAR ALAN?", AMBER, 92, Z["peki"] + 1.2)])
    kutu(img, t, Z["nuk"], Z["ruz"] - 0.1, [("GÜNEŞ SANTRALİ", GUNES_RENK, 80, None), ("75 KAT", GUNES_RENK, 128, Z["yet"])])
    kutu(img, t, Z["ruz"], Z["tur"] - 0.1, [("RÜZGAR ÇİFTLİĞİ", GR, 80, None), ("360 KAT", GR, 128, Z["ruz"] + 1.1)])
    kutu(img, t, Z["tur"], Z["bu"] - 0.1, [("430+", GR, 128, Z["tur"] + 1.0), ("RÜZGAR TÜRBİNİ", WHITE, 80, Z["tur"] + 1.6)])
    kutu(img, t, Z["bu"], Z["fark"] - 0.1, [("KAPASİTE FAKTÖRÜ", WHITE, 74, None), ("HESABA KATILMADI", AMBER, 74, Z["bu"] + 2.5)])
    kutu(img, t, Z["fark"], Z["bak"] - 0.1, [("FARK NEREDEN?", WHITE, 84, None), ("YAKITTAN", AMBER, 120, Z["yak"])])
    kutu(img, t, Z["bak"], Z["az"] - 0.1, [("ENERJİ YOĞUNLUĞU", WHITE, 76, None), ("≈ 1 MİLYON KAT", AMBER, 104, Z["mil"] - 0.4)])
    kutu(img, t, Z["az"], END0, [("AZ YAKIT", WHITE, 84, None), ("AZ ALAN", WHITE, 84, Z["az"] + 0.85), ("ÇOK ELEKTRİK", AMBER, 92, Z["az"] + 1.6)])


K.kur("render_santral_alan_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
