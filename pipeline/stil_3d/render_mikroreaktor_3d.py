#!/usr/bin/env python3
"""Gercekci 3D Short: Bir nukleer reaktor kamyona sigar mi? (nukleer-reaktor-kamyona-sigar-mi.mp4), 1080x1920,
KALITE=2 (60 fps). 2026-12-05 yerel Shorts gorevi (Bolum 10: Reaktor turleri ve siradaki adim).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/nukleer-reaktor-kamyona-sigar-mi.words.json (kapanis 2. varyanttan eklendi; +-0,05 sn).
Kaynak: ABD DOE Office of Nuclear Energy, "What is a Nuclear Microreactor?" (energy.gov/ne/articles/what-nuclear-
microreactor): "most would be able to produce 1-20 megawatts of thermal energy that could be used directly as heat or
converted to electric power"; "small enough to transport by truck"; "ship the entire reactor by truck, shipping vessel,
airplane or railcar"; "All components of a microreactor would be fully assembled in a factory and shipped out to
location"; "operating for up to 10 years without refueling"; "remote commercial or residential locations to military
bases"; "emergency response to help restore power to areas hit by natural disasters"; "Can be quickly removed from
sites and exchanged for new ones".
Gorsel: belirli bir tasarim taklit edilmez; konteyner boyutlu, kaburgali celik kasali genel bir reaktor modulu (logo,
marka yok), cekici + dorse, fabrika holu ve tavan vinci, kargo gemisi, ucak (genel model), yuk treni, uzak yerlesim,
cit ile cevrili us, afet sonrasi karanlik kasaba, mobil vinc ile degistirme; buyuk santral planlari
render_sogutma_kulesi_3d sahnesinden.
Kullanim: WORK=... KALITE=2 FPS=60 python render_mikroreaktor_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import santral
import ucak
if Q2:
    import cevre
from altyazi_kelime import Altyazi

NAME = "nukleer-reaktor-kamyona-sigar-mi"
O = 1.0
NOTXT = os.environ.get("NOTXT") == "1"

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS, encoding="utf-8"))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(santral=zt("Santral"), ama=zt("Ama"), mikro=zt("mikro"), kamyonla=zt("Kamyonla"), butun=zt("Bütün"),
         sonra=zt("Sonra"), kamyon2=zt("kamyonla", 2), gemi=zt("gemiyle"), ucak=zt("uçakla"), tren=zt("trenle"),
         cogu=zt("Çoğu"), megavat=zt("megavat"), bu=zt("Bu"), elektrik=zt("elektriğe"), yakit=zt("Yakıt"),
         on=zt("on"), uzak=zt("Uzak"), askeri=zt("askeri"), afet=zt("afetten"), isi=zt("İşi"), yerine=zt("yerine"),
         yani=zt("Yani"), yola2=zt("yola", 2), devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

VURGU = ["kamyonun", "kubbeler", "mikroreaktör", "kamyonla", "fabrikada", "tamamı", "1 ile 20 megavat", "elektriğe",
         "10 yıla", "afetten", "yenisi", "makine", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("mikro", "reaktör."): "mikroreaktör.",
                               ("bir", "ile", "yirmi", "megavat"): "1 ile 20 megavat",
                               ("on", "yıla"): "10 yıla"}, son=END0)

# ----------------------------------------------------------------- malzemeler (hepsi mat; parlama yok)
CIM_MAT = Mat(srgb((62, 78, 44)), 1.0, pat="cim", scale=0.15)
ASFALT = ZEMIN_MAT.but(pat="asfalt", scale=1.0)
SERIT = Mat(srgb((150, 150, 140)), 0.95, pat="asfalt", scale=1.0)
MODUL = Mat(srgb((196, 198, 196)), 0.55, 0.15, pat="boya", scale=0.6)        # acik gri boyali celik kasa
MODUL_K = Mat(srgb((120, 124, 128)), 0.6, 0.5, pat="fircali", scale=1.0)
KABIN = Mat(srgb((40, 64, 96)), 0.4, 0.35, pat="boya", scale=0.5)            # cekici: koyu mavi, logosuz
SASI = Mat(srgb((30, 30, 32)), 0.7, 0.4)
LASTIK = Mat((0.025, 0.025, 0.027), 0.85, 0.0)
JANT = Mat(srgb((150, 152, 156)), 0.35, 0.9, pat="fircali", scale=2.0)
CAMM = Mat(srgb((18, 24, 30)), 0.12, 0.0)
SU = Mat(srgb((26, 44, 62)), 0.8, 0.0, pat="su", scale=0.12)                 # deniz: puruzlu, spekuler dusuk
GOVDE_G = Mat(srgb((92, 40, 36)), 0.75, 0.2, pat="boya", scale=0.3)          # gemi govdesi
GOVDE_U = Mat(srgb((200, 202, 200)), 0.7, 0.1, pat="boya", scale=0.3)
KONT = [Mat(srgb(c), 0.8, 0.2, pat="boya", scale=0.5) for c in ((120, 52, 40), (46, 78, 104), (60, 92, 64), (150, 120, 60),
                                                               (96, 96, 100))]
RAY = Mat(srgb((96, 92, 88)), 0.5, 0.8, pat="fircali", scale=2.0)
TRAVERS = Mat(srgb((70, 62, 54)), 1.0, pat="ahsap", scale=0.5)
BALAST = Mat(srgb((84, 80, 76)), 1.0, pat="toprak", scale=0.8)
LOKO = Mat(srgb((150, 40, 32)), 0.55, 0.3, pat="boya", scale=0.4)
ZEYTIN = Mat(srgb((86, 92, 66)), 0.85, 0.05, pat="boya", scale=0.5)          # us binalari (isaretsiz)
EV_RENK = [Mat(srgb(c), 0.9, 0.0, pat="beton", scale=0.4) for c in ((176, 164, 140), (160, 150, 136), (186, 176, 160),
                                                                    (150, 136, 118))]
CATI = Mat(srgb((120, 58, 44)), 0.85, 0.0, pat="seramik", scale=1.0)
SARI = Mat(srgb((200, 160, 40)), 0.6, 0.3, pat="boya", scale=0.5)            # vinc

ML, MW_, MH = 12.0, 2.6, 2.9         # modul: konteyner olcusunde (m)


# ----------------------------------------------------------------- modeller
def modul(S, T, kapak=1.0):
    """kaburgali celik kasali reaktor modulu; T tabanin merkezi, uzun eksen x."""
    S.add(BOX, T @ TRS((0, MH / 2, 0), s=(ML, MH, MW_)), MODUL)
    for k in range(41):                                   # yan kaburgalar
        x = -ML / 2 + 0.15 + k * (ML - 0.3) / 40
        for sz in (-1, 1):
            S.add(BOX, T @ TRS((x, MH / 2, sz * (MW_ / 2 + 0.03)), s=(0.08, MH - 0.2, 0.06)), MODUL)
    for sx in (-1, 1):                                    # kose direkleri ve uc kapaklari
        for sz in (-1, 1):
            S.add(BOX, T @ TRS((sx * (ML / 2 - 0.08), MH / 2, sz * (MW_ / 2 - 0.08)), s=(0.2, MH + 0.04, 0.2)), MODUL_K)
        S.add(BOX, T @ TRS((sx * (ML / 2 + 0.02), MH / 2, 0), s=(0.06, MH - 0.3, MW_ - 0.4)), MODUL_K)
        for y in (0.06, MH - 0.06):
            S.add(BOX, T @ TRS((0, y, sx * (MW_ / 2 - 0.05)), s=(ML, 0.14, 0.14)), MODUL_K)
    for k in range(3):                                    # ust kapak cizgileri ve kaldirma halkalari
        x = -ML / 2 + 2.0 + k * 4.0
        S.add(BOX, T @ TRS((x, MH + 0.04, 0), s=(3.6, 0.08, MW_ - 0.5)), MODUL)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(BOX, T @ TRS((sx * (ML / 2 - 0.3), MH + 0.12, sz * (MW_ / 2 - 0.3)), s=(0.3, 0.2, 0.3)), MODUL_K)


def teker(S, T, x, z, r=0.52, w=0.32, rot=0.0):
    W = T @ TRS((x, r, z), rz(math.pi / 2) @ rx(rot))
    S.add(CYL, W @ TRS((0, 0, 0), s=(r, w, r)), LASTIK)
    S.add(CYL_LO, W @ TRS((0, 0, 0), s=(r * 0.55, w + 0.02, r * 0.55)), JANT)


def tir(S, T, t=0.0, yuk=True, isik=0.0):
    """cekici + 13,6 m alcak dorse + modul. T: arac tabani, +x ileri (cekici on ucu x=+9,2)."""
    rot = -t * 20.0 / 0.52
    # cekici
    S.add(BOX, T @ TRS((7.6, 2.05, 0), s=(2.3, 2.5, 2.5)), KABIN)            # kabin
    S.add(BOX, T @ TRS((8.78, 2.55, 0), s=(0.06, 1.0, 2.2)), CAMM)           # on cam
    for sz in (-1, 1):
        S.add(BOX, T @ TRS((7.9, 2.6, sz * 1.27), s=(1.0, 0.7, 0.04)), CAMM)  # yan cam
        S.add(BOX, T @ TRS((8.95, 2.6, sz * 1.42), s=(0.1, 0.5, 0.08)), SASI)  # ayna
    S.add(BOX, T @ TRS((8.82, 0.95, 0), s=(0.3, 0.6, 2.5)), SASI)            # tampon
    S.add(BOX, T @ TRS((6.1, 1.05, 0), s=(6.2, 0.4, 1.0)), SASI)             # sasi
    S.add(BOX, T @ TRS((5.3, 1.35, 0), s=(1.6, 0.2, 2.2)), MODUL_K)          # besinci teker
    S.add(BOX, T @ TRS((6.4, 2.7, 0), s=(0.3, 1.6, 2.3)), KABIN)             # kabin arkasi
    for x in (8.1, 5.6, 4.3):
        for sz in (-1, 1):
            teker(S, T, x, sz * 1.0, rot=rot)
    if isik > 0:
        for sz in (-0.85, 0.85):
            S.add(BOX, T @ TRS((8.98, 1.05, sz), s=(0.03, 0.18, 0.35)), Mat((1, 1, 1), 0.2, emi=(5 * isik, 4.8 * isik, 4 * isik)))
    # dorse (alcak platform)
    S.add(BOX, T @ TRS((-1.6, 1.25, 0), s=(13.6, 0.3, 2.55)), SASI)
    S.add(BOX, T @ TRS((4.7, 1.5, 0), s=(1.4, 0.2, 2.4)), SASI)
    for x in (-5.6, -6.9, -8.2):
        for sz in (-1, 1):
            teker(S, T, x, sz * 1.0, r=0.48, rot=rot)
    if yuk:
        modul(S, T @ TRS((-1.6, 1.4, 0)))
        for x in (-6.4, -1.6, 3.2):                                       # baglama kayislari
            S.add(BOX, T @ TRS((x, 1.4 + MH / 2, 0), s=(0.06, MH + 0.1, MW_ + 0.16)), Mat(srgb((180, 120, 30)), 0.9))


def yol_arazi(S, t, goz):
    """otoyol (x ekseni boyunca, z=0) + demiryolu (z=-34) + cevre."""
    CV = Q2 and cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CIM_MAT)
    S.add(BOX, TRS((0, 0.05, 0), s=(3000, 0.1, 14)), ASFALT)
    for k in range(-150, 150):
        S.add(BOX, TRS((k * 10.0, 0.11, 0), s=(4.0, 0.02, 0.18)), SERIT)
    for sz in (-1, 1):
        S.add(BOX, TRS((0, 0.11, sz * 6.4), s=(3000, 0.02, 0.15)), SERIT)
    S.add(BOX, TRS((0, 0.2, -34), s=(3000, 0.4, 4.2)), BALAST)
    for k in range(-300, 300):
        S.add(BOX, TRS((k * 2.5 * 2, 0.45, -34), s=(0.25, 0.14, 2.6)), TRAVERS)
    for sz in (-0.72, 0.72):
        S.add(BOX, TRS((0, 0.6, -34 + sz), s=(3000, 0.16, 0.08)), RAY)
    if CV:
        bos = tuple((x, -17.0, 46.0) for x in range(-300, 301, 30))
        cevre.cevre_doldur(S, (0.0, 0.0, -17.0), 140.0, 21, "bina_gunduz", goz=goz, t=t, bos=bos, gorus=())


def ortam(S):
    gunduz(S)
    S.sun_dir = norm((0.5, 0.45, 0.35))
    S.sun_col = (2.4, 2.25, 2.0)
    S.sky_zen = (0.10, 0.21, 0.48)
    S.sky_hor = (0.42, 0.5, 0.62)
    S.clouds = 0.45
    S.sun_disk = 0.0
    S.amb = 0.85
    S.exposure = 0.8
    S.bloom, S.bloom_th = 0.22, 2.5
    S.fog = (0.0007, 0.01, 0.0, 0.55)
    S.fog_col = (0.42, 0.5, 0.62)
    S.ssao_r = 1.0


def cam_at(eye, tgt, fov=45, near=0.3, far=9000):
    return Cam(tuple(float(v) for v in eye), tuple(float(v) for v in tgt), fov=fov, near=near, far=far)


def yol_sahne(t, cam, tir_x, tren_x=None, tren_yuk=True):
    S = Sahne()
    ortam(S)
    yol_arazi(S, t, cam.eye)
    tir(S, TRS((tir_x, 0, 3.2)), t)
    santral.car(S, TRS((tir_x + 80 - t * 6, 0, -3.2), ry(-math.pi / 2)), col=(0.75, 0.75, 0.78))
    santral.car(S, TRS((tir_x - 70 + t * 3, 0, 3.2), ry(math.pi / 2)), col=(0.12, 0.22, 0.4))
    if tren_x is not None:
        tren(S, tren_x, t, tren_yuk)
    S.shadow_box = ((tir_x, 0, -15), 90)
    return ciz(S, cam, t)


def tren(S, x0, t, yuk=True):
    T = TRS((x0, 0.68, -34))
    S.add(BOX, T @ TRS((0, 2.4, 0), s=(19, 3.6, 3.0)), LOKO)                 # lokomotif
    S.add(BOX, T @ TRS((9.52, 3.3, 0), s=(0.05, 1.0, 2.4)), CAMM)
    S.add(BOX, T @ TRS((0, 4.3, 0), s=(18, 0.2, 2.6)), MODUL_K)
    S.add(BOX, T @ TRS((0, 0.45, 0), s=(19, 0.5, 2.6)), SASI)
    for x in (-7, -5.5, 5.5, 7):
        for sz in (-0.72, 0.72):
            S.add(CYL_LO, T @ TRS((x, 0.45, sz), rz(math.pi / 2), (0.45, 0.14, 0.45)), SASI)
    for i in range(3):                                                    # platform vagonlar
        cx = -21.0 - i * 16.5
        S.add(BOX, T @ TRS((cx, 1.0, 0), s=(15.5, 0.35, 2.8)), SASI)
        for x in (-6, -4.6, 4.6, 6):
            for sz in (-0.72, 0.72):
                S.add(CYL_LO, T @ TRS((cx + x, 0.45, sz), rz(math.pi / 2), (0.45, 0.14, 0.45)), SASI)
        if i == 0 and yuk:
            modul(S, T @ TRS((cx, 1.18, 0)))
        else:
            for j, dx in enumerate((-3.4, 3.4)):
                S.add(BOX, T @ TRS((cx + dx, 1.18 + 1.3, 0), s=(6.0, 2.6, 2.44)), KONT[(i * 2 + j) % len(KONT)])


# ----------------------------------------------------------------- fabrika
def fabrika_sahne(t, cam, vinc_x=0.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.025, 0.032)
    S.sun_dir = norm((-0.4, 0.8, 0.45))
    S.sun_col = (1.6, 1.6, 1.65)
    S.sky_zen, S.sky_hor, S.gnd = (0.34, 0.36, 0.4), (0.42, 0.44, 0.47), (0.12, 0.12, 0.13)
    S.amb, S.env = 0.55, 0.75
    S.exposure = 0.9
    S.bloom, S.bloom_th = 0.3, 2.2
    S.add(BOX, TRS((0, -0.05, 0), s=(80, 0.1, 40)), ZEMIN_MAT)
    S.add(BOX, TRS((0, 0.01, 0), s=(60, 0.01, 0.2)), Mat(srgb((150, 128, 50)), 0.95, pat="asfalt"))
    for sz in (-1, 1):                                                    # duvarlar + kolonlar
        S.add(BOX, TRS((0, 8, sz * 20), s=(80, 16, 0.4)), Mat(srgb((88, 94, 100)), 0.9, pat="beton", scale=0.4))
        for k in range(9):
            x = -36 + k * 9
            S.add(BOX, TRS((x, 7, sz * 19.4), s=(0.6, 14, 0.6)), MODUL_K)
    S.add(BOX, TRS((-40, 8, 0), s=(0.4, 16, 40)), Mat(srgb((88, 94, 100)), 0.9, pat="beton", scale=0.4))
    for k in range(9):                                                    # tavan makaslari + lambalar
        x = -36 + k * 9
        S.add(BOX, TRS((x, 15.2, 0), s=(0.5, 0.8, 39)), MODUL_K)
        for z in (-9, 0, 9):
            S.add(BOX, TRS((x + 4.5, 14.4, z), s=(1.6, 0.1, 0.5)), Mat((1, 1, 1), 0.3, emi=(5.0, 5.0, 4.8)))
    for sz in (-1, 1):                                                    # tavan vinci raylari + kopru
        S.add(BOX, TRS((0, 12.5, sz * 17), s=(80, 0.6, 0.6)), SARI)
    S.add(BOX, TRS((vinc_x, 12.9, 0), s=(1.0, 1.0, 34.6)), SARI)
    S.add(BOX, TRS((vinc_x, 12.2, 0), s=(1.6, 0.9, 1.6)), MODUL_K)
    S.add(CYL_LO, TRS((vinc_x, 10.0, 0), s=(0.03, 4.2, 0.03)), SASI)
    # montaj hatti: uc modul farkli asamada (ic kisim acik, yarim, kapali)
    for i, x in enumerate((-14.0, 2.0, 18.0)):
        for dx in (-4.5, 0, 4.5):
            S.add(BOX, TRS((x + dx, 0.35, 0), s=(0.6, 0.7, 2.8)), SARI)
        if i == 0:                                                        # yalniz celik iskelet + basinc kabi
            T = TRS((x, 0.7, 0))
            for sx in (-1, 1):
                for sz in (-1, 1):
                    S.add(BOX, T @ TRS((sx * (ML / 2 - 0.08), MH / 2, sz * (MW_ / 2 - 0.08)), s=(0.2, MH, 0.2)), MODUL_K)
                for y in (0.06, MH - 0.06):
                    S.add(BOX, T @ TRS((0, y, sx * (MW_ / 2 - 0.08)), s=(ML, 0.16, 0.16)), MODUL_K)
            S.add(CYL, T @ TRS((0, 1.4, 0), rz(math.pi / 2), (1.0, 6.0, 1.0)), Mat(srgb((150, 154, 160)), 0.35, 0.85, pat="fircali", scale=1.5))
            S.add(SPH, T @ TRS((3.0, 1.4, 0), s=(0.5, 1.0, 1.0)), Mat(srgb((150, 154, 160)), 0.35, 0.85, pat="fircali", scale=1.5))
            S.add(SPH, T @ TRS((-3.0, 1.4, 0), s=(0.5, 1.0, 1.0)), Mat(srgb((150, 154, 160)), 0.35, 0.85, pat="fircali", scale=1.5))
        else:
            modul(S, TRS((x, 0.7, 0)))
    for k, (x, z, a) in enumerate(((-11, 2.6, 1.2), (-16.5, -2.4, -0.4), (5, 2.5, 2.0), (21, -2.6, 0.3), (-4, -5, 1.0))):
        santral.human(S, TRS((x, 0, z), ry(a)), col=(0.2, 0.42, 0.7) if k % 2 else (0.75, 0.55, 0.15), walk=t * 2.0 * (k == 4))
    S.shadow_box = ((0, 0, 0), 45)
    S.lights.append(((0, 13, 0), 50, (0.9, 0.92, 0.95), 0.8))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- deniz / havalimani
def gemi_sahne(t, cam):
    S = Sahne()
    ortam(S)
    S.exposure = 0.78
    S.add(PLANE_HI, TRS((0, 0, 0), s=(9000, 1, 9000)), SU)
    gx = -30 + t * 6.0
    T = TRS((gx, 0, 0))
    S.add(BOX, T @ TRS((0, 3.0, 0), s=(140, 9.0, 22)), GOVDE_G)
    S.add(BOX, T @ TRS((0, 7.8, 0), s=(140, 0.6, 22)), GOVDE_U)
    S.add(("pruva", lambda: m_lathe([(0.0, -0.5), (1.0, -0.5), (1.0, 0.5), (0.0, 0.5)], 24)),
          T @ TRS((70, 3.6, 0), s=(12, 9.6, 11)), GOVDE_G)
    S.add(BOX, T @ TRS((-58, 15, 0), s=(14, 14, 18)), GOVDE_U)          # kic kosku
    S.add(BOX, T @ TRS((-51.0, 19, 0), s=(0.1, 2.0, 16)), CAMM)
    S.add(BOX, T @ TRS((-60, 25, 0), s=(4, 6, 4)), Mat(srgb((40, 40, 44)), 0.7))
    for i in range(7):                                                    # konteyner yiginlari
        x = -40 + i * 12.8
        for j in range(3 if i else 0):
            for row in range(-3, 4):
                S.add(BOX, TRS((0, 0, 0)) @ T @ TRS((x, 9.4 + j * 2.6, row * 2.6), s=(12.2, 2.55, 2.45)), KONT[(i + j + row) % len(KONT)])
    modul(S, T @ TRS((54, 8.1, 0)))
    rng = np.random.default_rng(5)
    for k in range(90):                                                   # dalga izi (kucuk, mat)
        ph = (k / 90 + t * 0.2) % 1.0
        S.particle((gx - 70 - ph * 120, 0.4, rng.uniform(-1, 1) * (8 + ph * 25)), 3 + ph * 6, (0.8, 0.84, 0.88, 0.22 * (1 - ph)), kind=1, seed=k)
    S.shadow_box = ((gx, 0, 0), 95)
    return ciz(S, cam, t)


def ucak_sahne(t, cam, yukle=0.0):
    S = Sahne()
    ortam(S)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CIM_MAT)
    S.add(BOX, TRS((0, 0.04, 0), s=(260, 0.08, 160)), ASFALT)
    for k in range(-12, 13):
        S.add(BOX, TRS((k * 10.0, 0.09, 50), s=(4.0, 0.02, 0.3)), Mat(srgb((150, 128, 50)), 0.95, pat="asfalt"))
    ucak.ucak(S, TRS((0, 5.4, 0)), t=t, teker=1.0, isik=0.0, fan_hiz=0.0)
    # yukleyici platform (on kargo kapisi hizasinda) + modul
    py = 1.4 + 2.6 * sm(yukle)
    S.add(BOX, TRS((14, py / 2, 9.5), s=(13, py, 3.6)), SARI)
    modul(S, TRS((14, py, 9.5)))
    santral.human(S, TRS((5, 0, 13), ry(0.6)))
    santral.human(S, TRS((22, 0, 13.5), ry(-0.4)), col=(0.2, 0.42, 0.7))
    for k in range(3):
        santral.building(S, TRS((-120 + k * 70, 0, -120)), 50, 18, 30, santral.PANEL, doors=2, windows=4)
    S.shadow_box = ((0, 0, 0), 80)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- saha: uzak yerlesim / us / afet
def saha_sahne(t, cam, tur="koy", gece_k=0.0, isik=1.0, vinc=None, ikinci=None):
    S = Sahne()
    ortam(S)
    if gece_k > 0:
        gece(S)
        S.exposure = 1.2
    CV = Q2 and cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CIM_MAT)
    S.add(BOX, TRS((0, 0.08, 0), s=(30, 0.16, 18)), Mat(srgb((92, 90, 86)), 1.0, pat="beton", scale=0.4))
    my = 0.16
    if vinc is not None:                                                  # mobil vinc modulu kaldirir
        h = 9.0 * sm(vinc)
        modul(S, TRS((0, my + h, 0)))
        S.add(BOX, TRS((0, 1.6, 14), s=(12, 2.4, 3.0)), SARI)
        teker(S, TRS((0, 0, 14)), -4, 1.3)
        teker(S, TRS((0, 0, 14)), 4, 1.3)
        top = np.array([0.0, my + MH + h + 8.0, 0.0])
        S.add(CYL_LO, align(np.array([0.0, 3.0, 13.0]), top + (0, 8, 0), 0.32), SARI)
        S.add(CYL_LO, align(top + (0, 8, 0), np.array([0.0, my + MH + h + 0.2, 0.0]), 0.03), SASI)
    else:
        modul(S, TRS((0, my, 0)))
    if ikinci is not None:                                                # yeni modulu getiren tir
        tir(S, TRS((-80 + 62 * sm(ikinci), 0, -16)), t)
    # isi esanjoru binasi + borular + trafo
    santral.building(S, TRS((0, 0, -14)), 10, 5, 6, santral.PANEL_BEJ, doors=1, windows=2)
    for dz in (-0.5, 0.5):
        S.add(CYL_LO, align(np.array([dz, 1.8, -1.5]), np.array([dz, 1.8, -11]), 0.18), MODUL_K)
    santral.tank(S, TRS((11, 0, -12)), 2.0, 3.0)
    santral.fence(S, TRS((0, 0, 11)), 40)
    if tur == "us":
        for k, (x, z) in enumerate(((-45, -30), (-20, -42), (25, -40), (50, -25), (55, 20))):
            santral.building(S, TRS((x, 0, z)), 22, 6, 10, ZEYTIN, roof=Mat(srgb((70, 74, 60)), 0.9), doors=1, windows=4)
        santral.fence(S, TRS((0, 0, 60)), 160)
        santral.fence(S, TRS((0, 0, -70)), 160)
    else:
        rng = np.random.default_rng(8)
        for k in range(16):
            a = -2.6 + k * 0.33
            d = 55 + 25 * (k % 3)
            x, z = math.cos(a) * d, math.sin(a) * d - 10
            T = TRS((x, 0, z), ry(-a))
            lit = isik * clamp01((gece_k - 0.0) * 1.0) * (1.0 if k % 4 else 0.6)
            santral.building(S, T, 8, 4.5, 7, EV_RENK[k % 4], roof=CATI, doors=1, windows=2, lit=lit)
        for k in range(4):                                                # direkler: modulden kasabaya
            santral.lamp_post(S, TRS((-14 - k * 12, 0, 9 - k * 6)), h=8.0, on=isik if gece_k > 0 else 0.0)
    for k, (x, z, a) in enumerate(((6, 8, 2.5), (-7, 7.5, 0.8))):
        santral.human(S, TRS((x, 0, z), ry(a)), walk=t * 2.5 * (k == 0))
    if CV:
        cevre.cevre_doldur(S, (0.0, 0.0, 0.0), 95.0, 33 if tur != "us" else 34, "bina_gece" if gece_k > 0 else "bina_gunduz",
                           goz=cam.eye, t=t, gorus=())
    S.shadow_box = ((0, 0, 0), 110)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def tx(u):
    return -45.0 + u * 20.0            # tir 72 km/sa; plan icinde (u) duz sahada kalir


def sh_a1(u, t):        # acilis: yol kenarindan, tir yaklasir ve yanimizdan gecer
    x = tx(u + 1.0)
    return yol_sahne(t, cam_at((x + 30 - 3 * u, 3.4, 21), (x - 2, 2.0, 2), 48), x)


def sh_a2(u, t):        # havadan, tiri izleyen
    x = tx(u)
    return yol_sahne(t, cam_at((x + 30 - 6 * u, 26 - 2 * u, 32), (x + 2, 1.5, 0), 44), x)


def sh_s1(u, t):
    return sk.sh_a1(u + 1.0, t)


def sh_s2(u, t):
    return sk.sh_boy1(u, t)


def sh_b1(u, t):        # mikroreaktor: dorse ustunde modul, insan olcegi, yavas yaklasma
    x = 0.0
    return park_sahne(t, cam_at((x - 1.6 + 16 - 2.0 * u, 3.2, 17 - 1.2 * u), (x - 1.6, 2.6, 0), 46))


def sh_b2(u, t):        # modul yakin, kaburgalar ve ust kapaklar
    x = 0.0
    return park_sahne(t, cam_at((x - 34 + 2.5 * u, 9.0, 40 - u), (x - 1.0, 2.6, 2), 40))


def park_sahne(t, cam):
    """dinlenme alaninda duran tir + modul + iki insan (olcek)."""
    S = Sahne()
    ortam(S)
    x = 0.0
    yol_arazi(S, t, cam.eye)
    tir(S, TRS((x, 0, 3.2)), 0.0)
    santral.human(S, TRS((x - 1.0, 0, 6.2), ry(0.4)))
    santral.human(S, TRS((x - 3.0, 0, 6.6), ry(-2.4)), col=(0.2, 0.42, 0.7))
    S.shadow_box = ((x, 0, 0), 60)
    return ciz(S, cam, t)


def sh_k1(u, t):        # kamyonla tasinacak kadar kucuk: yandan, tum tir kadrajda
    x = tx(u)
    return yol_sahne(t, cam_at((x - 1, 14.0, 86), (x - 1, 2.2, 3), 40), x)


def sh_f1(u, t):        # fabrika holu, genis
    return fabrika_sahne(t, cam_at((-30 + 4 * u, 9 - 0.5 * u, 16), (2, 1.6, 0), 52), vinc_x=-14 + 3 * u)


def sh_f2(u, t):        # montaj: yarim modul ve basinc kabi
    return fabrika_sahne(t, cam_at((-20 + 3 * u, 3.6, 8.5), (-14, 1.8, 0), 48), vinc_x=-14 + 3 * (u + 2))


def sh_m1(u, t):        # sonra: tir otoyolda (kamyonla)
    x = tx(u)
    return yol_sahne(t, cam_at((x + 40, 14, -14), (x - 2, 1.5, 3), 40), x)


def sh_gemi(u, t):
    gx = -30 + t * 6.0
    return gemi_sahne(t, cam_at((gx + 110 - 8 * u, 40, 110), (gx + 30, 8, 0), 44))


def sh_ucak(u, t):
    return ucak_sahne(t, cam_at((58 - 5 * u, 14, 62), (6, 5, 2), 50), yukle=u / 1.1)


def sh_tren(u, t):
    xt = 10 + u * 15.0
    return yol_sahne(t, cam_at((xt - 12, 16, -70), (xt - 24, 2.0, -34), 46), tx(u) - 60, tren_x=xt)


def sh_g1(u, t):        # 1-20 MW isi: modul sahada, egik bakis
    return saha_sahne(t, cam_at((30 - 4 * u, 14, 34), (0, 2, -3), 46))


def sh_g2(u, t):        # isi borulari ve esanjor binasi
    return saha_sahne(t, cam_at((-18 + 3 * u, 6, -2), (2, 1.8, -10), 50))


def sh_e1(u, t):        # elektrik: direkler kasabaya, yuksekten
    return saha_sahne(t, cam_at((50, 36 - 3 * u, 70), (-30, 0, -10), 48))


def sh_y1(u, t):        # 10 yil: yavas yorunge
    a = 0.8 + 0.12 * u
    return saha_sahne(t, cam_at((math.sin(a) * 44, 18, math.cos(a) * 44), (0, 1.5, 0), 44))


def sh_koy(u, t):       # uzak yerlesim
    return saha_sahne(t, cam_at((-110 + 8 * u, 40, 95), (-10, 0, -10), 50))


def sh_us(u, t):        # askeri us
    return saha_sahne(t, cam_at((80 - 6 * u, 34, 90), (0, 0, -10), 48), tur="us")


def sh_afet(u, t):      # afetten sonra: karanlik kasaba, isiklar yeniden yanar
    k = fade(t, Z["afet"] + 1.2, Z["afet"] + 2.4)
    return saha_sahne(t, cam_at((-100 + 6 * u, 32, 80), (-20, 0, -10), 50), gece_k=1.0, isik=k)


def sh_v1(u, t):        # sokulur: vinc modulu kaldirir
    k = clamp01((t - Z["isi"]) / 1.6)
    return saha_sahne(t, cam_at((42 - 3 * u, 15, 22), (0, 6, 2), 46), vinc=k)


def sh_v2(u, t):        # yenisi gelir
    k = clamp01((t - Z["yerine"] + 0.2) / 2.0)
    return saha_sahne(t, cam_at((46, 24, 18), (-20, 2, -10), 46), vinc=1.0, ikinci=k)


def sh_z1(u, t):        # yani: buyuk santral, genis
    return sk.sh_boy2(u, t)


def sh_z2(u, t):        # yola cikabilen bir makine: havadan tir
    x = tx(u)
    return yol_sahne(t, cam_at((x - 40 + 8 * u, 40 + 4 * u, 46), (x + 6, 1.5, 0), 46), x)


def sh_son1(u, t):
    x = tx(u * 0.5)
    return yol_sahne(t, cam_at((x - 60, 30, 60), (x + 10, 1.5, 0), 46), x)


SHOTS = [(-1.0, sh_a1), (2.55, sh_a2), (Z["santral"] - 0.15, sh_s1), (Z["santral"] + 1.9, sh_s2),
         (Z["ama"] - 0.1, sh_b1), (Z["mikro"] - 1.2, sh_b2), (Z["kamyonla"] - 0.1, sh_k1), (Z["butun"] - 0.1, sh_f1),
         (Z["butun"] + 1.8, sh_f2), (Z["sonra"] - 0.1, sh_m1), (Z["gemi"] - 0.1, sh_gemi), (Z["ucak"] - 0.08, sh_ucak),
         (Z["tren"] - 0.1, sh_tren), (Z["cogu"] - 0.1, sh_g1), (Z["cogu"] + 2.4, sh_g2), (Z["bu"] - 0.1, sh_e1),
         (Z["yakit"] - 0.1, sh_y1), (Z["uzak"] - 0.1, sh_koy), (Z["askeri"] - 0.1, sh_us), (Z["afet"] - 0.1, sh_afet),
         (Z["isi"] - 0.1, sh_v1), (Z["yerine"] - 0.1, sh_v2), (Z["yani"] - 0.1, sh_z1), (Z["yola2"] - 0.6, sh_z2),
         (END0, sh_son1)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def yazilar(img, t):
    a = (1.0 - fade(t, Z["santral"] - 0.3, Z["santral"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 90, 330, 990, 650, a)
    lines(img, [("BİR NÜKLEER REAKTÖR", WHITE), ("KAMYONA", AMBER), ("SIĞAR MI?", AMBER)], 400, a, 92)
    ka = win(t, Z["santral"] + 0.1, Z["ama"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 610, ka)
    lines(img, [("DEV KULELER,", WHITE), ("BETON KUBBELER", AMBER)], 420, ka, 88)
    kb = win(t, Z["ama"] + 0.2, Z["mikro"] - 0.1, 0.3)
    koyu_kutu(img, 100, 340, 980, 470, kb)
    lines(img, [("ABD ENERJİ BAKANLIĞI", CYAN), ("(DOE):", CYAN)], 370, kb, 50)
    cardl(img, ["MİKROREAKTÖR"], 540, 470, win(t, Z["mikro"], Z["kamyonla"] - 0.1, 0.3), 84, amber=True)
    kc = win(t, Z["kamyonla"] + 0.1, Z["butun"] - 0.1, 0.25)
    koyu_kutu(img, 120, 350, 960, 610, kc)
    lines(img, [("KAMYONLA TAŞINACAK", WHITE), ("KADAR KÜÇÜK", AMBER)], 420, kc, 84)
    kd = win(t, Z["butun"] + 0.1, Z["sonra"] - 0.1, 0.25)
    koyu_kutu(img, 120, 350, 960, 610, kd)
    lines(img, [("BÜTÜN PARÇALAR", WHITE), ("FABRİKADA BİRLEŞİR", AMBER)], 420, kd, 80)
    for (a0, a1, txt) in ((Z["kamyon2"], Z["gemi"] - 0.12, "KAMYON"), (Z["gemi"], Z["ucak"] - 0.1, "GEMİ"),
                          (Z["ucak"], Z["tren"] - 0.12, "UÇAK"), (Z["tren"], Z["cogu"] - 0.15, "TREN")):
        kk = win(t, a0 - 0.05, a1, 0.12)
        koyu_kutu(img, 240, 400, 840, 560, kk)
        label(img, txt, 540, 480, kk, 120, AMBER, F_XB)
    cardl(img, ["1-20 MW", "ısı"], 540, 500, win(t, Z["megavat"] - 0.3, Z["bu"] - 0.1, 0.3), 96, amber=True)
    ke = win(t, Z["bu"] + 0.1, Z["yakit"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 610, ke)
    lines(img, [("DOĞRUDAN ISI", WHITE), ("YA DA ELEKTRİK", CYAN)], 420, ke, 88)
    cardl(img, ["10 yıla kadar", "yakıt eklemeden"], 540, 500, win(t, Z["on"] - 0.2, Z["uzak"] - 0.1, 0.3), 78, amber=True)
    for (a0, a1, r1, r2) in ((Z["uzak"], Z["askeri"] - 0.1, "UZAK", "YERLEŞİMLER"),
                             (Z["askeri"], Z["afet"] - 0.1, "ASKERİ", "ÜSLER"),
                             (Z["afet"], Z["isi"] - 0.1, "AFET", "BÖLGELERİ")):
        kk = win(t, a0, a1, 0.15)
        koyu_kutu(img, 160, 350, 920, 610, kk)
        lines(img, [(r1, WHITE), (r2, AMBER)], 420, kk, 96)
    kf = win(t, Z["isi"] + 0.1, Z["yani"] - 0.1, 0.25)
    koyu_kutu(img, 160, 350, 920, 610, kf)
    lines(img, [("SÖKÜLÜR,", WHITE), ("YENİSİ GELİR", AMBER)], 420, kf, 96)
    kg = win(t, Z["yani"] + 0.2, END0, 0.25)
    koyu_kutu(img, 120, 350, 960, 610, kg)
    lines(img, [("YOLA ÇIKABİLEN", AMBER), ("BİR MAKİNE", WHITE)], 420, kg, 92)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Enerji Bakanlığı (DOE),", "What is a Nuclear Microreactor?"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 10 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [128.6, 128.2, 128.3, 128.4, 127.6, 111.9, 109.5, 109.6, 109.3, 116.9, 133.2, 142.5, 143.6, 144.5, 157.3, 157.4, 157.6, 152.4, 133.7, 130.4, 130.7, 130.5, 130.8, 123.7, 116.9, 116.8, 116.7, 116.5, 128.3, 128.8, 128.8, 123.2, 115.2, 101.1, 88.7, 83.3, 80.4, 90.6, 100.6, 100.8, 100.7, 100.7, 100.9, 107.5, 121.0, 124.8, 109.5, 105.9, 109.8, 125.2, 124.9, 124.3, 123.6, 120.5, 109.4, 122.8, 126.4, 126.9, 127.4, 128.0, 128.5, 129.1, 118.8, 118.7, 118.7, 118.4, 118.4, 120.5, 116.8, 109.3, 103.2, 96.6, 84.7, 74.3, 74.3, 74.3, 74.3, 74.3, 74.3, 84.7, 90.2, 94.9, 101.1, 108.1, 115.4, 126.4, 131.0, 130.9, 130.0, 114.0, 112.8, 112.0, 111.4, 111.4, 108.7, 98.6, 88.7, 82.1, 72.2, 63.3, 59.1]   # 2026-12-06 ham olcum (NORM=0 olc, KALITE=2, ALT=1)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.3), t)
    if not yazi:
        return kapanis(img, t)
    yazilar(img, t)
    img = kapanis(img, t)
    tag(img, t)
    AY.ciz(img, t)
    return img


def olc():
    if os.environ.get("OLC_ALT", "1") == "1":
        G.ALT = 1
    ts = [x * 0.5 for x in range(int(TOTAL / 0.5))]
    res, prev = [], None
    for t in ts:
        im = frame(t, yazi=False)
        lum = (0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2])
        oran = float((lum >= 245).mean())
        ort = float(lum.mean())
        sic = abs(ort - prev) / max(prev, 1.0) if prev is not None else 0.0
        prev = ort
        res.append((t, oran, ort, sic))
        print("%5.1f  >=245: %.3f%%  ort %.1f  sicrama %.1f%%" % (t, oran * 100, ort, sic * 100), flush=True)
    json.dump(res, open(os.path.join(os.environ.get("WORK", "."), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_mikroreaktor_3d", frame, NFRAMES, NAME)
