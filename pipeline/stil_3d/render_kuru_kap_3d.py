#!/usr/bin/env python3
"""Gercekci 3D Short: 70'ten fazla sahada bekleyen beton silindirler ne? (beton-silindirlerin-icinde-ne-var.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-12 yerel Shorts gorevi (Bolum 9: Kullanilmis yakit ve atik).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.1). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/beton-silindirlerin-icinde-ne-var.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynaklar (2026-12-12 acilip okundu):
- ABD NRC, "Dry Cask Storage": "In the late 1970s and early 1980s, the need for alternative storage began to grow when
  pools at many nuclear reactors began to fill up with stored spent fuel. Utilities began looking at options such as dry
  cask storage"; "Dry cask storage allows spent fuel that has already been cooled in the spent fuel pool for at least one
  year to be surrounded by inert gas inside a container called a cask. The casks are typically steel cylinders that are
  either welded or bolted closed. The steel cylinder provides a leak-tight confinement of the spent fuel. Each cylinder is
  surrounded by additional steel, concrete, or other material to provide radiation shielding"; "With some designs, the
  steel cylinders containing the fuel are placed vertically in a concrete vault; other designs orient the cylinders
  horizontally."; "The first dry storage installation was licensed by the NRC in 1986".
- ABD DOE, "5 Fast Facts about Spent Nuclear Fuel": "Spent fuel from U.S. commercial nuclear power reactors is stored at
  more than 70 sites in 35 states"; "Roughly a quarter of these sites no longer have a reactor in operation."
Gorsel: beton saha uzerinde dik kuru depolama kaplari (render_yakit_havuzu_3d.kuru_kap; KALITE=2'de cevre dolu), su
alti raflar ve havuz binasi, kesitli dik kap (beton dis silindir, celik astar, celik ic silindir, 3x3 yakit demeti, soy
gaz), ic silindire indirilen demet, kapak kaynagi (kucuk kivilcim), yatay beton moduller, buharsiz (kapanmis) santral
(render_sogutma_kulesi_3d). Belirli bir tasarim/logo yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_kuru_kap_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_basinc_kaynama_3d as rb
import render_yakit_havuzu_3d as hv
import render_sogutma_kulesi_3d as sk
import santral
from altyazi_kelime import Altyazi

NAME = "beton-silindirlerin-icinde-ne-var"
TOTAL = float(os.environ.get("TOTAL_SN", "52.52"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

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


Z = dict(ama=zt("ama"), amerikan=zt("Amerikan"), yil70=zt("1970'lerin"), havuzlari=zt("havuzları"), kuru=zt("Kuru"),
         kullanilmis=zt("Kullanılmış"), soygaz=zt("soygazla"), silindir=zt("Silindir"), sizdirmaz=zt("Sızdırmaz"),
         disini=zt("Dışını"), bazi=zt("Bazı"), yatay=zt("yatay"), kurul=zt("Kurul"), y1986=zt("1986'da"),
         enerji=zt("Enerji"), otuz=zt("otuz"), bu2=zt("Bu", 2), devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["yok", "dolmaya", "Kuru", "soy gazla", "kaynakla", "Sızdırmaz", "kalkandır", ("dik", "yatay"), "1986'da",
         ("35", "70'ten"), "dörtte", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("otuz", "beş"): "35", ("yetmişten",): "70'ten", ("soygazla",): "soy gazla"}, son=END0)

kcam = rb.kcam
win2 = kc.win2

# ----------------------------------------------------------------- malzemeler (mat)
BETON_K = hv.BETON_K
ASTAR = Mat(srgb((110, 114, 118)), 0.6, 0.5, pat="fircali", scale=0.8)
KANISTER = Mat(srgb((168, 172, 176)), 0.5, 0.6, pat="fircali", scale=0.6)


def halka_kesik(S, T, r, th, h, m, n=48, acik=(-0.2, 1.75)):
    """dik silindir kabuk segmentleri; acik araligindaki acilar (rad, +z'den saat yonu tersine) cizilmez."""
    for i in range(n):
        a = (i + 0.5) * 2 * math.pi / n
        if acik[0] < a < acik[1]:
            continue
        S.add(BOX, T @ TRS((r * math.sin(a), h / 2, r * math.cos(a)), ry(a), (r * 2 * math.pi / n + 0.01, h, th)), m)


def demetler(S, T, y0=0.0, dy=0.0):
    for i in range(3):
        for j in range(3):
            yakit.assembly(S, T @ TRS((-0.25 + i * 0.25, y0 + (dy if (i, j) == (1, 1) else 0.0), -0.25 + j * 0.25)), lod=1)


def kesit_sahne(t, cam, dis=True, gaz=1.0):
    """atolyede kesitli dik kap: beton dis silindir + celik astar + celik ic silindir; ici 3x3 demet ve soy gaz."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.033, 0.04)
    S.exposure = 0.85
    S.shadow_box = ((0, 2.5, 0), 6.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(30, 0.1, 30)), ZEMIN_MAT)
    T = TRS((0, 0.1, 0))
    S.add(CYL, T @ TRS((0, 0.15, 0), s=(0.9, 0.3, 0.9)), KANISTER)
    halka_kesik(S, T, 0.88, 0.04, 4.9, KANISTER)
    demetler(S, T, 0.3)
    if dis:
        S.add(CYL, T @ TRS((0, -0.05, 0), s=(1.75, 0.1, 1.75)), BETON_K)
        halka_kesik(S, T, 1.08, 0.06, 5.4, ASTAR)
        halka_kesik(S, T, 1.45, 0.66, 5.6, BETON_K)
    if gaz > 0:
        rng = np.random.default_rng(9)
        for k in range(90):
            f = (t * 0.08 + rng.uniform()) % 1.0
            S.particle((rng.uniform(-0.75, 0.75), 0.4 + f * 4.4, rng.uniform(-0.75, 0.75)), 0.35,
                       (0.55, 0.75, 1.0, 0.05 * gaz * math.sin(f * math.pi)), kind=1, seed=k)
    S.light((2.0, 5.0, 4.0), 10.0, (1.0, 0.97, 0.92), 1.1)
    S.light((-2.5, 3.0, 3.0), 8.0, (0.8, 0.9, 1.0), 0.6)
    return ciz(S, cam, t)


def yukleme_sahne(t, cam, u, kapak=0.0, kaynak=0.0):
    """ic silindire demet indirilir (u), sonra kapak konur ve kaynaklanir."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.033, 0.04)
    S.exposure = 0.85
    S.shadow_box = ((0, 2.5, 0), 6.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(30, 0.1, 30)), ZEMIN_MAT)
    T = TRS((0, 0.0, 0))
    S.add(CYL, T @ TRS((0, 0.15, 0), s=(0.9, 0.3, 0.9)), KANISTER)
    halka_kesik(S, T, 0.88, 0.04, 4.9, KANISTER, acik=(9, 9))
    demetler(S, T, 0.3, dy=4.6 * (1 - sm(clamp01(u / 2.4))))
    if kapak > 0:
        S.add(CYL, T @ TRS((0, 4.9 + 1.2 * (1 - kapak), 0), s=(0.9, 0.18, 0.9)), KANISTER)
    if kaynak > 0:
        a = t * 1.6
        p = (0.9 * math.sin(a), 4.92, 0.9 * math.cos(a))
        S.particle(p, 0.05, (0.8, 0.9, 1.0, 0.9 * kaynak), add=True)
        rng = np.random.default_rng(int(t * 30))
        for k in range(14):
            S.particle((p[0] + rng.normal(0, 0.08), p[1] + rng.uniform(0, 0.2), p[2] + rng.normal(0, 0.08)), 0.015,
                       (1.0, 0.75, 0.4, 0.8 * kaynak), add=True)
        S.light(p, 1.2, (0.7, 0.85, 1.0), 1.6 * kaynak)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 3.0, 3.0, -2.0), s=(0.3, 6.0, 0.3)), santral.CELIK)
    S.add(BOX, TRS((0, 6.0, -2.0), s=(6.3, 0.4, 0.4)), Mat(srgb((200, 160, 40)), 0.6, 0.2, pat="boya", scale=0.5))
    santral.human(S, TRS((1.8, 0, 1.4), ry(-2.2)), col=srgb((230, 232, 236)))
    S.light((1.5, 6.0, 3.5), 10.0, (1.0, 0.97, 0.92), 1.1)
    return ciz(S, cam, t)


def yatay_moduller(t, cam):
    """yatay tasarim: yan yana beton moduller; birinin kapagi acik, icinde yatay celik silindir."""
    S = Sahne()
    gunduz(S)
    S.exposure = 0.8
    S.bloom, S.bloom_th = 0.25, 2.5
    S.shadow_box = ((0, 0, 0), 26.0)
    S.add(BOX, TRS((0, -0.15, 0), s=(40, 0.3, 24)), ZEMIN_MAT)
    for i in range(7):
        x = -12.0 + i * 4.0
        S.add(BOX, TRS((x, 2.5, -3.0), s=(3.8, 5.0, 6.5)), BETON_K)
        S.add(BOX, TRS((x, 5.08, -3.0), s=(3.4, 0.16, 6.0)), BETON_K.but(rough=0.95))
        if i == 3:
            S.add(BOX, TRS((x, 2.2, 0.35), s=(2.6, 2.6, 0.2)), Mat(srgb((20, 22, 26)), 0.9, 0.0))       # acik kapak boslugu
            S.add(CYL, TRS((x, 2.2, -0.6), rx(math.pi / 2), (0.88, 4.0, 0.88)), KANISTER)
            S.add(BOX, TRS((x + 3.0, 1.5, 2.2), ry(0.5), (2.4, 3.0, 0.6)), BETON_K)                    # kapak bloku
        else:
            S.add(BOX, TRS((x, 2.2, 0.32), s=(2.6, 2.6, 0.12)), BETON_K.but(rough=0.95))
    santral.fence(S, TRS((-18, 0, 8)), length=36.0)
    if G.Q2:
        import cevre
        cevre.cevre_doldur(S, (0, 0, 0), 45.0, 23, "bina_gunduz", goz=cam.eye, t=t, bos=((0.0, 0.0, 30.0),))
    return ciz(S, cam, t)


def kapali_santral(u, t, eye, tgt, fov=48):
    """buharsiz kule: reaktoru artik calismayan saha."""
    return sk.dis_sahne(t, sk.cam_at(eye, tgt, fov), gorunur=0.0)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: dik beton kap, alcak aci
    return hv.kuru_kap(t, kcam(u, (13.0, 2.6, 17.0), (12.0, 2.8, 16.0), (2.5, 4.4, 3.0), (2.5, 4.6, 3.0), 46))


def sh_a2(u, t):        # havuzda en az 1 yil: su alti raflar
    return hv.su_alti_raf(t, kc.ccam(u, (1.5, -5.0, 4.0), (1.2, -5.4, 3.4), (0, -7.6, 0), (0, -7.6, 0), 46, ap=0.04))


def sh_a3(u, t):        # ama icinde su yok: kesitli kap
    return kesit_sahne(t, sk.cam_at((6.0 - 0.4 * u, 5.6, 10.5), (0, 2.6, 0), 44))


def sh_h1(u, t):        # NRC: havuz binasi
    return hv.havuz_sahne(t, kcam(u, (9.0, 7.5, 12.0), (8.0, 7.0, 11.0), (-1.0, -2.0, 0), (-1.2, -2.2, 0), 50))


def sh_h2(u, t):        # 1970'lerin sonu: raflar ustten, dolu
    return hv.havuz_sahne(t, kcam(u, (-7.6, 6.0, 6.6), (-7.2, 5.6, 6.2), (0.0, -8.0, 0), (0.2, -8.2, 0), 50), sicak=0.3, ust=False)


def sh_h3(u, t):        # havuzlar dolmaya basladi
    return hv.su_alti_raf(t, kc.ccam(u, (-2.6, -6.4, 2.2), (-2.2, -6.6, 1.8), (0, -7.4, -0.5), (0, -7.4, -0.5), 46, ap=0.04))


def sh_k1(u, t):        # kuru kaplar: saha genis
    return hv.kuru_kap(t, kcam(u, (16.0, 4.0, 18.0), (14.0, 4.6, 17.0), (-2.0, 3.0, 0), (-3.0, 3.0, 0), 46))


def sh_y1(u, t):        # celik silindire konur: demet iner
    return yukleme_sahne(t, sk.cam_at((6.5 - 0.3 * u, 8.6, 9.5), (0, 3.2, 0), 46), u + 0.3)


def sh_g1(u, t):        # soy gaz: kesit, ic silindir (dis yok)
    return kesit_sahne(t, sk.cam_at((4.8, 4.4 - 0.2 * u, 8.6), (0, 2.6, 0), 44), dis=False, gaz=1.4)


def sh_w1(u, t):        # kapak + kaynak
    return yukleme_sahne(t, sk.cam_at((4.0 - 0.2 * u, 8.0, 5.2), (0, 4.6, 0), 42), 9.0, kapak=sm(clamp01(u / 0.6)),
                         kaynak=clamp01((u - 0.6) / 0.3))


def sh_w2(u, t):        # sizdirmaz: kapali ic silindir
    return yukleme_sahne(t, sk.cam_at((7.5 - 0.4 * u, 4.6, 8.5), (0, 2.6, 0), 44), 9.0, kapak=1.0)


def sh_c1(u, t):        # disini saran celik ve beton: kesit tam
    return kesit_sahne(t, sk.cam_at((7.0 - 0.4 * u, 6.0, 10.5), (0, 2.6, 0), 46), gaz=0.6)


def sh_c2(u, t):
    return kesit_sahne(t, sk.cam_at((-1.0, 10.5 - 0.4 * u, 6.5), (0, 2.4, 0), 44), gaz=0.6)


def sh_d1(u, t):        # dik durur
    return hv.kuru_kap(t, kcam(u, (8.0, 3.2, 22.0), (6.5, 3.4, 21.0), (-6.0, 3.0, 0.0), (-6.5, 3.0, 0.0), 44))


def sh_m1(u, t):        # yatay
    return yatay_moduller(t, kcam(u, (10.0, 3.6, 14.0), (8.5, 3.8, 13.0), (0.0, 2.4, -1.0), (-0.5, 2.4, -1.0), 46))


def sh_m2(u, t):        # 1986: saha genis
    return hv.kuru_kap(t, kcam(u, (-15.0, 3.6, 16.0), (-13.5, 3.8, 15.0), (2.0, 3.0, 0.0), (2.5, 3.0, 0.0), 46))


def sh_e1(u, t):        # 35 eyalet, 70+ saha: havadan
    return hv.kuru_kap(t, kcam(u, (24.0, 22.0, 30.0), (22.0, 21.0, 28.0), (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 46))


def sh_e2(u, t):
    return yatay_moduller(t, kcam(u, (-16.0, 12.0, 20.0), (-14.5, 11.5, 19.0), (0.0, 2.0, -2.0), (0.5, 2.0, -2.0), 46))


def sh_s1(u, t):        # dortte biri: reaktor calismiyor, kule buharsiz
    return kapali_santral(u, t, (60 - 25 * sm(u / 2.6), 26, 120), (-20, 70, -120), 50)


def sh_s2(u, t):
    c = sk.orbit(u, 0.55, 0.06, 760, 700, 60, 70, (-60, 170, -230), 52)
    return sk.dis_sahne(t, c, gorunur=0.0)


def sh_son1(u, t):
    return hv.kuru_kap(t, kcam(u, (16.0, 5.0, 18.0), (15.0, 5.4, 17.4), (-2.0, 3.0, 0), (-2.4, 3.0, 0), 46, dur=4.0))


SHOTS = [(-1.0, sh_a1), (2.6, sh_a2), (Z["ama"] - 0.1, sh_a3), (Z["amerikan"] - 0.1, sh_h1), (Z["yil70"] - 0.1, sh_h2),
         (Z["havuzlari"] - 0.3, sh_h3), (Z["kuru"] - 0.1, sh_k1), (Z["kullanilmis"] - 0.1, sh_y1), (Z["soygaz"] - 0.5, sh_g1),
         (Z["silindir"] - 0.1, sh_w1), (Z["sizdirmaz"] - 0.1, sh_w2), (Z["disini"] - 0.1, sh_c1), (Z["disini"] + 2.0, sh_c2),
         (Z["bazi"] - 0.1, sh_d1), (Z["yatay"] - 0.5, sh_m1), (Z["kurul"] - 0.1, sh_m2), (Z["enerji"] - 0.1, sh_e1),
         (Z["otuz"] - 0.1, sh_e2), (Z["bu2"] - 0.1, sh_s1), (Z["bu2"] + 2.4, sh_s2), (END0, sh_son1)]


def yazilar(img, t):
    ka = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    rb.koyu_kutu(img, 60, 330, 1020, 720, ka)
    lines(img, [("EN AZ 1 YIL HAVUZDA", WHITE), ("AMA ŞİMDİ", WHITE), ("İÇİNDE SU YOK", AMBER)], 400, ka, 84)
    k1 = win(t, Z["amerikan"], Z["kuru"] - 0.1, 0.3)
    rb.koyu_kutu(img, 60, 330, 1020, 640, k1)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, k1, 50)
    lines(img, [("1970'LERİN SONU:", WHITE), ("HAVUZLAR DOLUYOR", AMBER)], 480, k1 * fade(t, Z["yil70"] - 0.1, Z["yil70"] + 0.2), 70)
    k2 = win(t, Z["kuru"] + 0.1, Z["kullanilmis"] - 0.1, 0.25)
    rb.koyu_kutu(img, 60, 340, 1020, 560, k2)
    lines(img, [("KURU KAPLAR", AMBER)], 420, k2, 100)
    rb.koyu_kutu(img, 60, 340, 1020, 620, win(t, Z["kullanilmis"] + 0.1, Z["bazi"] - 0.1, 0.25))
    lines(img, [("ÇELİK SİLİNDİR", WHITE), ("+ SOY GAZ", CYAN)], 420, win(t, Z["kullanilmis"] + 0.1, Z["silindir"] - 0.1, 0.25), 84)
    lines(img, [("KAYNAK YA DA CIVATA", WHITE), ("SIZDIRMAZ", AMBER)], 420, win(t, Z["silindir"] + 0.1, Z["disini"] - 0.1, 0.25), 80)
    lines(img, [("ÇELİK + BETON", WHITE), ("= RADYASYON KALKANI", AMBER)], 420, win(t, Z["disini"] + 0.1, Z["bazi"] - 0.1, 0.25), 76)
    k3 = win(t, Z["bazi"] + 0.1, Z["kurul"] - 0.1, 0.25)
    rb.koyu_kutu(img, 60, 340, 1020, 560, k3)
    lines(img, [("DİK YA DA YATAY", AMBER)], 420, k3, 90)
    cardl(img, ["1986: ilk kuru depolama izni"], 540, 560, win2(t, Z["kurul"], Z["enerji"] - 0.1, 0.3, 0.3), 54, amber=True)
    k4 = win(t, Z["enerji"], Z["bu2"] - 0.1, 0.3)
    rb.koyu_kutu(img, 60, 330, 1020, 700, k4)
    lines(img, [("ABD ENERJİ BAKANLIĞI (DOE):", CYAN)], 380, k4, 48)
    lines(img, [("35 EYALET", WHITE), ("70'TEN FAZLA SAHA", AMBER)], 480, k4 * fade(t, Z["otuz"] - 0.1, Z["otuz"] + 0.2), 84)
    k5 = win(t, Z["bu2"] + 0.1, END0, 0.25)
    rb.koyu_kutu(img, 60, 330, 1020, 640, k5)
    lines(img, [("SAHALARIN ~1/4'ÜNDE", WHITE), ("ÇALIŞAN REAKTÖR YOK", AMBER)], 420, k5, 76)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 450, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC):", "Dry Cask Storage", "ABD Enerji Bakanlığı (DOE):",
            "5 Fast Facts about Spent Nuclear Fuel"]
    for i, r in enumerate(rows):
        label(img, r, 540, 540 + i * 56, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1060,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 9 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [146.2, 136.1, 127.2, 119.5, 112.5, 98.7, 86.6, 86.3, 86.3, 86.3, 96.2, 109.6, 113.9, 114.2, 114.5, 114.8, 114.9, 114.7, 114.5, 114.1, 114.0, 126.1, 126.7, 127.3, 119.8, 112.5, 98.7, 98.7, 98.7, 98.7, 112.5, 123.4, 123.4, 123.4, 123.4, 108.3, 101.4, 95.3, 92.1, 92.3, 88.7, 87.2, 86.9, 87.3, 99.5, 105.7, 105.8, 105.8, 105.8, 105.7, 92.8, 92.9, 93.2, 103.1, 108.7, 109.1, 109.4, 118.9, 135.6, 141.2, 151.5, 161.8, 162.4, 163.6, 163.1, 161.9, 165.0, 171.2, 161.4, 142.4, 142.0, 143.5, 141.7, 140.6, 138.9, 139.0, 138.5, 138.7, 138.5, 138.5, 136.8, 142.0, 138.4, 144.2, 136.2, 141.9, 136.2, 137.9, 136.8, 151.8, 152.6, 152.1, 150.6, 149.2, 138.7, 138.6, 139.7, 159.2, 147.3, 131.6, 116.3, 102.5, 90.7, 79.6, 75.7]   # 2026-12-12 ham olcum (NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ["WORK"], "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_kuru_kap_3d", frame, NFRAMES, NAME)
