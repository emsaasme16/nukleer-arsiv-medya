#!/usr/bin/env python3
"""Gercekci 3D Short: Cernobil'den sonra kac kisi tahliye edildi? (cernobilden-sonra-kac-kisi-tahliye-edildi.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 12: Cernobil; acilis kalibi: sasirtici sayi).
Kaynak (2026-12-19 nrc.gov'dan tarayicida acildi ve okundu): ABD NRC, "Backgrounder on Chernobyl Nuclear Power Plant
Accident":
- "On April 26, 1986, a sudden surge of power during a reactor systems test destroyed Unit 4 of the nuclear power station
  at Chernobyl, Ukraine, in the former Soviet Union. The accident and the fire that followed released massive amounts of
  radioactive material into the environment."
- "The Soviet government also cut down and buried about a square mile of pine forest near the plant ..."
- "After the accident, officials closed off the area within 30 kilometers (18 miles) of the plant, except for persons with
  official business at the plant and those people evaluating and dealing with the consequences of the accident and
  operating the undamaged reactors. The Soviet (and later on, Russian) government evacuated about 115,000 people from the
  most heavily contaminated areas in 1986, and another 220,000 people in subsequent years (Source: UNSCEAR 2008, pg. 53)."
- "The Chernobyl reactors, called RBMKs, were high-powered reactors that used graphite ... and cooled the reactor cores
  with water." (gorselde kubbeli koruma kabi YOK: dikdortgen reaktor bloklari, uzun turbin salonu, havalandirma bacasi)
Gorsel: kubbesiz reaktor bloklari (4 unite), uzun turbin salonu, kirmizi-beyaz bantli havalandirma bacasi, hasarli 4. unite
ve koyu duman; sogutma havuzu, orman (cevre_doldur); bariyerli kontrol noktasi; bos mahalle (render_radon_3d).
Belirli bir fotograf ya da plan kopyalanmaz; marka/logo yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_cernobil_tahliye_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_radon_3d as rd
import santral
import cevre

NAME = "cernobilden-sonra-kac-kisi-tahliye-edildi"
K = Kisa(NAME,
         vurgu=["335 bin", "bıraktı", "1986", "yıkıldı", "radyoaktif", "30 km", "görevli", "115 bin", "220 bin", "2,5 km²",
                "yıllarca", "kanalda", "takip"],
         degistir={("335", "bin"): "335 bin", ("30", "kilometre"): "30 km", ("115", "bin"): "115 bin",
                   ("220", "bin"): "220 bin", ("iki", "buçuk", "kilometrekare"): "2,5 km²"},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on Chernobyl Nuclear", MUTED, F_M),
                 ("Power Plant Accident (UNSCEAR 2008)", MUTED, F_M)])
zt = K.zt
END0 = K.son

Z = dict(hepsi=zt("Hepsi"), n26=zt("26"), cer=zt("Çernobil'in"), kaza=zt("Kaza"), amerikan=zt("Amerikan"),
         y30=zt("30"), bolgeye=zt("Bölgeye"), y1986=zt("1986'da"), sonraki=zt("Sonraki"), santralin=zt("Santralin", 2),
         yani=zt("Yani"), tahliye=zt("tahliye", 2))

# ----------------------------------------------------------------- malzemeler (mat)
BLOK = Mat(srgb((176, 172, 162)), 0.9, pat="beton", scale=0.3)
BLOK_KOYU = Mat(srgb((92, 88, 82)), 0.95, pat="beton", scale=0.4)
YANIK = Mat(srgb((48, 44, 40)), 1.0, pat="beton", scale=0.6)
KIRMIZI = Mat(srgb((150, 52, 42)), 0.85, pat="boya", scale=0.4)
BEYAZ = Mat(srgb((196, 194, 188)), 0.85, pat="boya", scale=0.4)
SU = Mat(srgb((34, 46, 54)), 0.8, 0.0, pat="su", scale=0.25)

U4 = np.array((75.0, 0.0, 0.0))          # hasarli 4. unite reaktor blogu
BACA = np.array((37.0, 0.0, -18.0))
BH = 150.0


def baca(S):
    """havalandirma bacasi: konik govde, ust kisimda kirmizi-beyaz bantlar."""
    n = 10
    for i in range(n):
        y0, y1 = BH * i / n, BH * (i + 1) / n
        r0, r1 = 6.0 - 2.4 * i / n, 6.0 - 2.4 * (i + 1) / n
        m = BLOK if i < 4 else (KIRMIZI if i % 2 == 0 else BEYAZ)
        S.add(Q(CYL_LO, CYL), align(tuple(BACA + (0, y0, 0)), tuple(BACA + (0, y1, 0)), 0.5 * (r0 + r1)), m)
    for k in range(4):                    # dort kafes ayagi
        a = math.pi / 4 + k * math.pi / 2
        p0 = BACA + (math.cos(a) * 16, 0, math.sin(a) * 16)
        p1 = BACA + (math.cos(a) * 5, BH * 0.62, math.sin(a) * 5)
        S.add(Q(CYL_LO, CYL), align(tuple(p0), tuple(p1), 0.6), santral.CELIK_KOYU)


def reaktor_blogu(S, x, hasar=False, t=0.0, duman=1.0):
    santral.building(S, TRS((x, 0, 0)), 64, 46 if hasar else 70, 58, BLOK, windows=0)
    santral.building(S, TRS((x, 0, -40)), 64, 26, 22, BLOK_KOYU, windows=4)       # yan bina
    if not hasar:
        return
    rng = np.random.default_rng(4)
    for k in range(14):                   # kirik ust duvarlar, cokmus cati parcalari
        px = x + rng.uniform(-30, 30)
        pz = rng.uniform(-26, 26)
        h = rng.uniform(4, 24)
        edge = rng.random() < 0.6
        if edge:
            pz = 27.5 * np.sign(pz) if rng.random() < 0.5 else pz
        S.add(BOX, TRS((px, 46 + h / 2, pz), ry(rng.uniform(0, 3.1)), (rng.uniform(4, 14), h, rng.uniform(1.0, 3.0))),
              YANIK if k % 3 else BLOK_KOYU)
    S.add(BOX, TRS((x, 46.5, 0), s=(52, 1.0, 46)), YANIK)
    if duman > 0:                         # koyu duman (ruzgarla egilir) ve icten kucuk turuncu yangin isigi
        rng = np.random.default_rng(9)
        n = int(220 * (1.8 if Q2 else 1.0))
        for k in range(n):
            ph = (k / n + t * 0.03) % 1.0
            ang = rng.uniform(0, 6.28)
            rr = rng.uniform(0, 14)
            pos = (x + math.cos(ang) * rr + ph ** 1.3 * 160, 48 + ph * 190, math.sin(ang) * rr + ph * 40)
            a = 0.48 * duman * (1 - ph) ** 1.2 * min(1.0, ph * 8)
            g = 0.20 + 0.25 * ph
            S.particle(pos, 14 + 40 * ph, (g, g * 0.97, g * 0.94, a), kind=1, seed=k * 0.37 + ph, rot=k)
        S.light((x, 50, 0), 26.0, (1.0, 0.55, 0.25), 0.9 * duman)


def santral_sahne(S, t, goz, duman=1.0):
    S.add(BOX, TRS((0, 0.04, 20), s=(420, 0.08, 200)), ZEMIN_MAT)
    for i, x in enumerate((-150.0, -75.0, 0.0)):
        reaktor_blogu(S, x)
    reaktor_blogu(S, U4[0], hasar=True, t=t, duman=duman)
    santral.building(S, TRS((-37, 0, 70)), 300, 30, 50, santral.PANEL, doors=4, windows=12)   # turbin salonu
    santral.building(S, TRS((150, 0, 60)), 40, 18, 30, santral.BETON, windows=4)
    baca(S)
    for k in range(3):
        santral.pylon(S, TRS((-260 + k * 60, 0, 150 + k * 20)), 34)
    santral.fence(S, TRS((-20, 0, 125)), 260)
    santral.car(S, TRS((60, 0, 112), ry(math.pi / 2)), col=(0.7, 0.72, 0.74))
    cevre.cevre_doldur(S, (0, 0, 0), 330.0, 11, "santral_gunduz", goz=goz, t=t, gol=(-40.0, -720.0, 520.0, 260.0),
                       gorus=_GORUS, su_mat=SU)


def dis(t, cam, duman=1.0, poz=1.0, sis=0.00055):
    S = Sahne()
    sk.ortam(S)
    S.fog = (sis, 0.01, 0.0, 0.5)
    santral_sahne(S, t, cam.eye, duman)
    S.exposure *= poz
    return ciz(S, cam, t)


def cm(u, e0, e1, g0, g1=None, fov=46, dur=3.0):
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=1.0, far=9000)


# plan kameralari (cevre: bakis cizgilerinde agac yok)
CAMS = dict(
    p1=((-300, 34, 430), (-280, 36, 400), (20, 70, -10), None, 50, 4.6),
    p2=((230, 110, 230), (215, 104, 215), (75, 70, 0), None, 46, 3.0),
    p3=((260, 190, -150), (250, 180, -120), (60, 30, 0), None, 48, 3.0),
    p4=((170, 24, 160), (160, 26, 150), (75, 60, 0), (75, 64, 0), 44, 3.0),
    p5=((-700, 620, 900), (-660, 600, 860), (0, 0, -120), None, 46, 3.0),
    p6=((-420, 80, -200), (-400, 84, -190), (60, 60, 0), None, 46, 3.0),
    o1=((-120, 22, 520), (-100, 22, 510), (-330, 18, 760), (-330, 16, 760), 50, 3.0),
    o2=((420, 40, 300), (410, 40, 290), (640, 10, 520), None, 50, 3.0),
    son=((-560, 200, 700), (-540, 196, 680), (10, 60, -20), None, 46, 4.0),
)
_GORUS = []
for e0, e1, g0, g1, fov, dur in CAMS.values():
    for k in (0.0, 0.5, 1.0):
        _GORUS.append((tuple(np.array(e0) * (1 - k) + np.array(e1) * k), tuple(g0 if g1 is None else g1)))


def pc(nm, u):
    e0, e1, g0, g1, fov, dur = CAMS[nm]
    return cm(u, e0, e1, g0, g1, fov, dur)


def sh_p1(u, t): return dis(t, pc("p1", u))
def sh_p2(u, t): return dis(t, pc("p2", u))
def sh_p3(u, t): return dis(t, pc("p3", u))
def sh_p4(u, t): return dis(t, pc("p4", u))
def sh_p5(u, t): return dis(t, pc("p5", u), duman=0.5, sis=0.00022)
def sh_p6(u, t): return dis(t, pc("p6", u), duman=0.5)
def sh_o1(u, t): return dis(t, pc("o1", u), duman=0.3)
def sh_o2(u, t): return dis(t, pc("o2", u), duman=0.3)
def sh_son(u, t): return dis(t, pc("son", u), duman=0.3, sis=0.0003)


# ----------------------------------------------------------------- kontrol noktasi (bariyer, kulube, orman)
def kontrol_sahne(t, cam, bariyer=0.0):
    S = Sahne()
    sk.ortam(S)
    S.add(BOX, TRS((0, 0.05, 0), s=(9, 0.1, 400)), ZEMIN_MAT.but(pat="asfalt", scale=1.0))
    for k in range(-30, 30):
        S.add(BOX, TRS((0, 0.11, k * 6.5), s=(0.18, 0.02, 2.6)), Mat(srgb((150, 150, 140)), 0.95, pat="asfalt"))
    santral.building(S, TRS((8.5, 0, 0)), 4, 3.2, 3.5, santral.PANEL_BEJ, doors=1, windows=2)        # kulube
    S.add(BOX, TRS((-4.6, 0.6, 0), s=(0.5, 1.2, 0.5)), BLOK_KOYU)                                   # bariyer ayagi
    L = 8.4
    T = TRS((-4.6, 1.15, 0), rz(-bariyer * 1.25))
    for i in range(6):                                                                               # cizgili kol
        S.add(BOX, T @ TRS((L * (i + 0.5) / 6, 0, 0), s=(L / 6, 0.22, 0.18)), KIRMIZI if i % 2 == 0 else BEYAZ)
    for z in (-6.0, 6.0):
        santral.fence(S, TRS((-28, 0, z)), 40)
        santral.fence(S, TRS((32, 0, z)), 40)
    santral.human(S, TRS((5.5, 0, 2.6), ry(-1.2)), col=(0.32, 0.38, 0.28))
    santral.car(S, TRS((-2.2, 0, -14 - 3.0 * sm(clamp01(t / 3.0))), ry(0.0)), col=(0.55, 0.58, 0.6))
    santral.car(S, TRS((2.2, 0, -40 + 4.0 * t % 60), ry(math.pi)), col=(0.25, 0.3, 0.4))
    cevre.cevre_doldur(S, (0, 0, 0), 26.0, 21, "bina_gunduz", goz=cam.eye, t=t, gorus=_GORUS_K,
                       bos=((0, 0, 40), (0, 120, 30), (0, -120, 30)))
    return ciz(S, cam, t)


K1 = ((-14, 4.5, 26), (-12, 4.2, 23), (0, 1.5, 0))
K2 = ((12, 2.0, -24), (11, 2.0, -21), (-2, 1.4, 2))
# sabit bakis cizgileri (her karede degisen gorus cevre onbellegini sisirir: 2026-12-19 bellek tasmasi)
_GORUS_K = [(tuple(np.array(e0) * (1 - k) + np.array(e1) * k), g) for e0, e1, g in (K1, K2) for k in (0.0, 0.5, 1.0)]


def sh_k1(u, t):
    return kontrol_sahne(t, cm(u, K1[0], K1[1], K1[2], None, 46), bariyer=0.0)


def sh_k2(u, t):
    return kontrol_sahne(t, cm(u, K2[0], K2[1], K2[2], None, 44), bariyer=0.0)


# ----------------------------------------------------------------- bos mahalle (render_radon_3d evleri)
def sh_e1(u, t):
    return rd.dis_sahne(t, rd.lc(u, (-18, 3.0, 30), (-16, 3.0, 27), (2, 3.0, 0), (2, 3.2, 0), 46))


def sh_e2(u, t):
    return rd.dis_sahne(t, rd.lc(u, (22, 9.0, 34), (19, 8.5, 31), (-4, 2.0, 4), (-4, 2.0, 4), 44))


def sh_e3(u, t):
    return rd.dis_sahne(t, rd.lc(u, (40, 2.0, 18), (36, 2.0, 18), (-20, 2.5, 10), (-20, 2.5, 10), 44))


SHOTS = [(-1.0, sh_p1), (Z["hepsi"] + 0.6, sh_e1), (Z["n26"] - 0.1, sh_p2), (Z["cer"] - 0.1, sh_p3),
         (Z["cer"] + 2.6, sh_p4), (Z["kaza"] - 0.1, sh_p6), (Z["kaza"] + 2.4, sh_p2),
         (Z["amerikan"] - 0.1, sh_p5), (Z["y30"] - 0.3, sh_son),
         (Z["bolgeye"] - 0.1, sh_k1), (Z["bolgeye"] + 2.2, sh_k2),
         (Z["y1986"] - 0.1, sh_e2), (Z["y1986"] + 2.6, sh_e3), (Z["sonraki"] - 0.1, sh_e1), (Z["sonraki"] + 1.6, sh_k2),
         (Z["santralin"] - 0.1, sh_o1), (Z["santralin"] + 2.4, sh_o2),
         (Z["yani"] - 0.1, sh_p3), (Z["tahliye"] - 0.1, sh_e2), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["n26"] - 0.1, [("335.000 KİŞİ", AMBER, 110, None), ("EVİNİ BIRAKTI", WHITE, 80, None)])
    kutu(img, t, Z["n26"], Z["kaza"] - 0.1, [("26 NİSAN 1986", CYAN, 74, None), ("ÇERNOBİL · 4. ÜNİTE", WHITE, 72, None),
                                             ("TESTTE ANİ GÜÇ ARTIŞI", AMBER, 60, None)])
    kutu(img, t, Z["kaza"], Z["amerikan"] - 0.1, [("KAZA VE YANGIN", WHITE, 80, None), ("BÜYÜK MİKTARDA", AMBER, 66, None),
                                                  ("RADYOAKTİF MADDE", AMBER, 66, None)])
    kutu(img, t, Z["amerikan"], Z["bolgeye"] - 0.1, [("ABD NÜKLEER DÜZENLEME", CYAN, 56, None), ("KURULU (NRC):", CYAN, 56, None),
                                                     ("30 KM ÇEVRESİ", AMBER, 100, None), ("KAPATILDI", WHITE, 80, None)])
    kutu(img, t, Z["bolgeye"], Z["y1986"] - 0.1, [("YALNIZCA GÖREVLİLER", WHITE, 72, None), ("GİREBİLDİ", AMBER, 86, None)])
    kutu(img, t, Z["y1986"], Z["sonraki"] - 0.1, [("1986'DA TAHLİYE", WHITE, 70, None), ("≈ 115.000 KİŞİ", AMBER, 100, None)])
    kutu(img, t, Z["sonraki"], Z["santralin"] - 0.1, [("SONRAKİ YILLARDA", WHITE, 64, None), ("+ 220.000", CYAN, 96, None),
                                                      ("TOPLAM ≈ 335.000", AMBER, 74, Z["sonraki"] + 1.2)])
    kutu(img, t, Z["santralin"], Z["yani"] - 0.1, [("≈ 2,5 KM² ÇAM ORMANI", AMBER, 74, None), ("KESİLİP GÖMÜLDÜ", WHITE, 80, None)])
    kutu(img, t, Z["yani"], END0, [("KAZA BİR ANDA", WHITE, 88, None), ("TAHLİYE YILLARCA", AMBER, 86, None)])


K.kur("render_cernobil_tahliye_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
