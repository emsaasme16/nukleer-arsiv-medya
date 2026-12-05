#!/usr/bin/env python3
"""Gercekci 3D Short: Atomun enerjisi prize nasil ulasir? (nukleer-santral-elektrigi-nasil-uretir.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-02 gunluk Shorts gorevi (Bolum 6: Isidan elektrige).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/nukleer-santral-elektrigi-nasil-uretir.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynak: ABD NRC, Reactor Concepts Manual, bolum 1 "Nuclear Power for Electrical Generation":
- "In a fossil-fueled power plant, heat, from the burning of coal, oil, or natural gas, converts (boils) water into
  steam (A), which is piped to the turbine (B). In the turbine, the steam passes through the blades, which spins the
  electrical generator (C), resulting in a flow of electricity. After leaving the turbine, the steam is converted
  (condensed) back into water in the condenser (D). The water is then pumped (E) back to the boiler (F)"
- "In a nuclear power plant, many of the components are similar to those in a fossil-fueled plant, except that the
  steam boiler is replaced by a Nuclear Steam Supply System (NSSS). The NSSS consists of a nuclear reactor and all of
  the components necessary to produce high pressure steam"
- "Like a fossil-fueled plant, a nuclear power plant boils water to produce electricity. Unlike a fossil-fueled plant,
  the nuclear plant's energy does not come from the combustion of fuel, but from the fissioning (splitting) of fuel atoms."
Gorsel: duvar prizi, iletim hatti direkleri, kazan ocagi (su borulu duvar ve alev), turbin salonu
(render_kaynar_su_3d.turbin_sahne), santral dis plani, koruma kabi ici reaktor + basinclandirici
(render_basinc_kaynama_3d.pz_sahne), atom olceginde fisyon zinciri (render_reaktor_kritik_3d).
Kullanim: WORK=/tmp/el KALITE=2 FPS=60 python3 render_santral_elektrik_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_basinc_kaynama_3d as rb
import render_kaynar_su_3d as ks
import santral
from altyazi_kelime import Altyazi

NAME = "nukleer-santral-elektrigi-nasil-uretir"
TOTAL = float(os.environ.get("TOTAL_SN", "48.6"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(amerikan=zt("Amerikan"), komur=zt("kömür"), fosil=zt("Fosil"), yanan=zt("yanan"), buhar=zt("Buhar"),
         kanatlarin=zt("kanatların"), elektrik=zt("elektrik"), turbinden=zt("Türbinden"), pompalarla=zt("pompalarla"),
         nukleer2=zt("Nükleer", 2), tek=zt("Tek"), nukleer3=zt("nükleer", 3), yani=zt("Yani"), yani2=zt("Yani", 2),
         fark2=zt("Fark", 2), yakit2=zt("yakıt", 2), devami=zt("Devamı") - 0.03, takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["prize", "aynıdır", "kaynatır", "jeneratörünü", "yoğuşturucuda", "aynıdır", "nükleer", "reaktör", "su",
         "bölünmesinden", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {}, son=END0)


# ----------------------------------------------------------------- priz ve iletim hatti
def priz_sahne(t, cam):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.03, 0.028, 0.026)
    S.sky_zen, S.sky_hor = (0.3, 0.28, 0.25), (0.36, 0.33, 0.3)
    S.sun_dir = norm((-0.4, 0.6, 0.7))
    S.sun_col = (1.3, 1.2, 1.05)
    S.amb, S.env = 0.6, 0.6
    S.exposure = 0.9
    S.shadow_box = ((0, 0.3, 0), 0.3)
    S.add(BOX, TRS((0, 0.3, -0.01), s=(2.0, 1.4, 0.02)), Mat(srgb((196, 188, 172)), 0.9, 0.0, pat="boya", scale=0.4))
    plate = Mat(srgb((236, 234, 228)), 0.45, 0.0)
    S.add(("priz_kapak", lambda: santral.m_chamfer_box(1.0, 1.0, 1.0, 0.12)), TRS((0, 0.3, 0.008), s=(0.082, 0.082, 0.012)), plate)
    S.add(CYL, TRS((0, 0.3, 0.012), rx(math.pi / 2), (0.026, 0.012, 0.026)), Mat(srgb((214, 212, 206)), 0.5, 0.0))
    for s in (-1, 1):
        S.add(CYL, TRS((s * 0.0095, 0.3, 0.019), rx(math.pi / 2), (0.0025, 0.004, 0.0025)), Mat((0.02, 0.02, 0.02), 0.9))
    for s in (-1, 1):
        S.add(BOX, TRS((0, 0.3 + s * 0.0215, 0.016), s=(0.006, 0.004, 0.004)), santral.CELIK)
    S.light((0.1, 0.5, 0.4), 1.2, (1.0, 0.9, 0.75), 1.0)
    return ciz(S, cam, t)


def hat_sahne(t, cam):
    """iletim hatti direkleri gokyuzune karsi, alttan bakis; telller sarkik."""
    S = Sahne()
    gunduz(S)
    S.exposure = 0.75
    S.shadow_box = ((0, 15, 0), 60.0)
    for k in range(4):
        santral.pylon(S, TRS((0, 0, -k * 70.0)), h=36.0)
    for y, w in ((36 * 0.72, 9), (36 * 0.88, 7)):
        for s in (-1, 1):
            pts = []
            for k in range(3):
                for j in range(9):
                    f = j / 8
                    z = -k * 70.0 - f * 70.0
                    pts.append((s * (w - 0.5), y - 0.4 - 4.0 * math.sin(math.pi * f), z))
            S.add(("tel_%d_%d" % (int(y), s), lambda pts=pts: m_tube(np.array(pts), 0.06, 6)), np.eye(4),
                  Mat(srgb((60, 62, 64)), 0.6, 0.6))
    S.add(BOX, TRS((0, -0.05, -100), s=(400, 0.1, 400)), Mat(srgb((64, 80, 46)), 1.0, 0.0, pat="cim", scale=0.15))
    if G.Q2:
        import cevre
        cevre.cevre_doldur(S, (0, 0, -60), 30.0, 23, "bina_gunduz", goz=cam.eye, t=t, bos=((0.0, -100.0, 40.0),))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- kazan ocagi: su borulu duvar ve alev
def ocak_sahne(t, cam, alev=1.0, kaynama=1.0):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.02, 0.015, 0.012)
    S.amb, S.env = 0.25, 0.2
    S.exposure = 0.75
    S.bloom, S.bloom_th = 0.5, 1.6
    S.shadow = False
    tube = Mat(srgb((70, 66, 62)), 0.6, 0.7, pat="fircali", scale=0.5)
    zar = Mat(srgb((38, 34, 32)), 0.85, 0.3, pat="beton", scale=0.6)
    S.add(BOX, TRS((0, 6.0, -2.14), s=(6.6, 14.0, 0.06)), zar)                       # boru arasi membran (arka)
    S.add(BOX, TRS((-3.34, 6.0, 0.2), s=(0.06, 14.0, 4.8)), zar)                     # membran (yan)
    for i in range(-14, 15):                                  # arka su borulu duvar
        S.add(CYL_LO, TRS((i * 0.22, 6.0, -2.0), s=(0.1, 14.0, 0.1)), tube)
    for i in range(-10, 11):                                  # yan duvar
        S.add(CYL_LO, TRS((-3.2, 6.0, -2.0 + (i + 10) * 0.22), s=(0.1, 14.0, 0.1)), tube)
    S.add(CYL, TRS((0, 12.6, -1.7), rz(math.pi / 2), (0.5, 6.6, 0.5)), santral.CELIK_KOYU)   # ust kollektor
    S.add(BOX, TRS((0, -0.6, 0), s=(8, 1.0, 8)), Mat(srgb((60, 50, 44)), 0.95, 0.0, pat="beton", scale=0.4))
    S.add(BOX, TRS((0, 1.4, -1.98), s=(5.4, 1.3, 0.1)), Mat(srgb((96, 70, 56)), 0.95, 0.0, pat="beton", scale=0.5))  # refrakter
    for b in range(3):                                        # brulor agizlari
        S.add(CYL, TRS((-1.6 + b * 1.6, 1.4, -1.85), rx(math.pi / 2), (0.32, 0.2, 0.32)), santral.CELIK_KOYU)
        if alev > 0:                                          # alev koku (kucuk kor halka)
            S.add(CYL, TRS((-1.6 + b * 1.6, 1.4, -1.74), rx(math.pi / 2), (0.2, 0.04, 0.2)),
                  Mat((0.9, 0.5, 0.2), 0.6, emi=(3.0 * alev, 1.5 * alev, 0.4 * alev)))
    if alev > 0:                                              # alev: cok sayida kucuk, yumusak, dusuk opakliklik
        rng = np.random.default_rng(3)
        for k in range(900):
            b = k % 3
            f = (t * rng.uniform(0.9, 1.6) + rng.uniform()) % 1.0
            x = -1.6 + b * 1.6 + rng.normal(0, 0.10) * (1 + 2.5 * f)
            y = 1.4 + rng.normal(0, 0.08) + f * 2.6 + 0.6 * f * f
            z = -1.75 + f * 1.6 + rng.normal(0, 0.10) * (1 + f)
            c = (1.0, 0.32 + 0.4 * (1 - f) ** 2, 0.08 * (1 - f) ** 2, 0.16 * alev * (1 - f) ** 1.3)
            S.particle((x, y, z), 0.14 + 0.42 * f, c, kind=1, seed=k, add=True)
        for b in range(3):
            S.light((-1.6 + b * 1.6, 2.2, -0.8), 6.0, (1.0, 0.55, 0.2), 2.2 * alev)
    if kaynama > 0:                                           # borularin ustunde yukselen buhar (ust bolge)
        rng = np.random.default_rng(5)
        for k in range(30):
            f = (t * 0.25 + rng.uniform()) % 1.0
            S.particle((rng.uniform(-3, 3), 7.5 + f * 4.0, -1.7), 0.9, (0.85, 0.85, 0.88, 0.06 * kaynama), kind=1, seed=k)
    return ciz(S, cam, t)


kcam = rb.kcam


# ----------------------------------------------------------------- planlar
def sh_a1(u, t):        # acilis: duvar prizi
    return priz_sahne(t, kcam(u, (0.08, 0.36, 0.5), (0.05, 0.34, 0.4), (0, 0.3, 0), (0, 0.3, 0), 40, dur=2.4))


def sh_a2(u, t):        # iletim hatti, alttan
    return hat_sahne(t, kcam(u, (14.0, 3.0, 24.0), (12.0, 3.5, 22.0), (0, 24.0, -40.0), (0, 26.0, -46.0), 50))


def sh_f1(u, t):        # komur ya da dogal gaz santrali gibi: ocak
    return ocak_sahne(t, kcam(u, (1.0, 1.6, 7.6), (0.7, 1.8, 7.0), (0.0, 2.3, -1.8), (0.0, 2.6, -1.8), 50))


def sh_f1b(u, t):       # kazan: ocak, ters aci (tempo)
    return ocak_sahne(t, kcam(u, (-2.2, 1.4, 6.6), (-1.8, 1.6, 6.2), (0.4, 2.3, -1.8), (0.4, 2.6, -1.8), 50))


def sh_f2(u, t):        # yanan yakit suyu kaynatir: borular yakin
    return ocak_sahne(t, kcam(u, (1.2, 4.0, 2.2), (1.0, 4.6, 1.9), (0.0, 4.5, -2.0), (0.0, 5.4, -2.0), 46))


def sh_t1(u, t):        # buhar turbine gider
    return ks.turbin_sahne(t, kcam(u, (-21.0, 9.5, 14.0), (-19.5, 9.0, 14.5), (-8.0, 3.5, 0), (-7.0, 3.5, 0), 50))


def sh_t2(u, t):        # jeneratoru dondurur
    return ks.turbin_sahne(t, kcam(u, (15.0, 7.5, 12.0), (14.0, 7.0, 11.0), (2.5, 3.0, 0), (3.5, 3.0, 0), 48))


def sh_y1(u, t):        # yogusturucu ve pompa
    return ks.turbin_sahne(t, kcam(u, (7.0, -3.9, 15.0), (5.5, -3.9, 14.5), (-3.0, -1.2, 0), (-4.0, -1.0, 0), 52), yogus=1.0)


def sh_y2(u, t):
    return ks.turbin_sahne(t, kcam(u, (-3.0, -2.0, 13.0), (-4.0, -2.2, 12.5), (-10.0, -3.6, 5.5), (-10.5, -3.0, 5.0), 48), yogus=1.0)


def sh_n1(u, t):        # nukleer santralde de parcalarin cogu ayni: dis plan
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50), poz=0.8)


def sh_n2(u, t):        # buhar kazaninin yerini NSSS alir: ocak -> reaktor
    return ocak_sahne(t, kcam(u, (1.0, 1.6, 7.6), (1.4, 1.9, 8.4), (0.0, 2.3, -1.8), (0.0, 2.6, -1.8), 50),
                      alev=1.0 - sm(clamp01(u / 1.6)))


def sh_n3(u, t):        # reaktor kabi ve borular
    return rb.pz_sahne(t, kcam(u, (3.0, 12.5, 15.5), (2.2, 11.8, 14.2), (-1.0, 6.0, 1.0), (-1.0, 6.2, 1.0), 48), kesit=0.0)


def sh_n4(u, t):        # reaktor ve yuksek basincli buhar ureten bilesenler: genis, basinclandirici
    return rb.pz_sahne(t, kcam(u, (1.0, 19.0, 15.5), (0.4, 18.4, 14.8), (-5.0, 3.0, 0), (-5.2, 3.2, 0), 52), kesit=0.0)


def sh_k1(u, t):        # nukleer santral da su kaynatir: turbin salonu genis
    return ks.turbin_sahne(t, kcam(u, (6.0, 8.0, 18.0), (4.5, 7.6, 17.0), (-4.0, 2.5, 0), (-4.5, 2.5, 0), 48))


T_F = Z["fark2"] - 0.6


def sh_z1(u, t):        # atomlarin bolunmesi: fisyon zinciri
    return rk.zincir_sahne(t, t - T_F, "denge", lambda ev, uu: rk.zcam(ev, uu, 90, 0.4 + 0.05 * u, 0.12))


def sh_z2(u, t):
    return rk.zincir_sahne(t, t - T_F, "denge", lambda ev, uu: rk.zcam(ev, uu, 120, -0.5 + 0.05 * u, 0.2, 48))


def sh_son1(u, t):
    return rk.zincir_sahne(t, t - T_F, "denge", lambda ev, uu: rk.zcam(ev, uu, 150, 1.0 + 0.05 * u, 0.3, 48))


SHOTS = [(-1.0, sh_a1), (2.3, sh_a2), (Z["amerikan"] + 0.6, sh_f1), (Z["komur"] - 0.1, sh_f1b), (Z["yanan"] - 0.6, sh_f2), (Z["buhar"] - 0.1, sh_t1),
         (Z["elektrik"] - 0.6, sh_t2), (Z["turbinden"] - 0.1, sh_y1), (Z["pompalarla"] - 0.2, sh_y2),
         (Z["nukleer2"] - 0.1, sh_n1), (Z["tek"] - 0.1, sh_n2), (Z["nukleer3"] - 0.1, sh_n3), (Z["yani"] - 0.1, sh_n4),
         (Z["yani2"] - 0.1, sh_k1), (Z["fark2"] - 0.1, sh_z1), (Z["yakit2"] - 0.2, sh_z2), (END0, sh_son1)]

win2 = kc.win2


def yazilar(img, t):
    a = 1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])
    ka = a * fade(t, -0.2, 0.15)
    rb.koyu_kutu(img, 60, 330, 1020, 700, ka)
    lines(img, [("ATOMUN ENERJİSİ", WHITE), ("PRİZE NASIL", AMBER), ("ULAŞIR?", AMBER)], 400, ka, 92)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["amerikan"], Z["fosil"] - 0.1, 0.3, 0.3), 50)
    cardl(img, ["Kömür ya da doğal gaz", "santraliyle büyük ölçüde aynı"], 540, 540, win2(t, Z["komur"] - 0.2, Z["fosil"] - 0.1, 0.3, 0.3), 50, amber=True)
    lines(img, [("YANAN YAKIT", AMBER), ("SUYU KAYNATIR", WHITE)], 420, win(t, Z["fosil"] + 0.1, Z["buhar"] - 0.1, 0.25), 90)
    lines(img, [("BUHAR TÜRBİNİ ÇEVİRİR", WHITE), ("JENERATÖR DÖNER", CYAN)], 420, win(t, Z["buhar"] + 0.1, Z["turbinden"] - 0.1, 0.25), 78)
    lines(img, [("YOĞUŞUR, POMPALANIR", WHITE), ("KAZANA DÖNER", AMBER)], 420, win(t, Z["turbinden"] + 0.2, Z["nukleer2"] - 0.1, 0.25), 76)
    lines(img, [("NÜKLEER SANTRALDE", WHITE), ("PARÇALARIN ÇOĞU AYNI", CYAN)], 420, win(t, Z["nukleer2"] + 0.1, Z["tek"] - 0.1, 0.25), 74)
    lines(img, [("TEK FARK:", WHITE), ("KAZAN YERİNE REAKTÖR", AMBER)], 420, win(t, Z["tek"] + 0.1, Z["yani"] - 0.1, 0.25), 76)
    cardl(img, ["Nükleer buhar", "üretim sistemi"], 540, 780, win2(t, Z["nukleer3"] - 0.1, Z["yani2"] - 0.1, 0.3, 0.3), 60)
    lines(img, [("O DA SU", WHITE), ("KAYNATIR", AMBER)], 420, win(t, Z["yani2"] + 0.2, Z["fark2"] - 0.1, 0.25), 100)
    ka2 = win(t, Z["fark2"] + 0.1, END0, 0.25)
    rb.koyu_kutu(img, 60, 340, 1020, 660, ka2)
    lines(img, [("ENERJİ YANMADAN DEĞİL", WHITE), ("ATOMLARIN BÖLÜNMESİNDEN", AMBER)], 430, ka2, 66)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual, bölüm 1"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 6 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [205.0, 205.1, 205.2, 205.3, 192.5, 168.9, 158.7, 152.1, 142.7, 133.7, 125.3, 117.3, 102.9, 96.5, 90.3, 84.6, 79.4, 75.9, 75.5, 75.8, 75.6, 75.8, 75.5, 75.7, 74.6, 66.2, 68.1, 70.5, 72.9, 83.1, 93.6, 99.7, 106.1, 113.1, 120.7, 124.6, 122.8, 115.3, 108.4, 100.9, 88.5, 82.8, 77.6, 72.6, 73.3, 78.3, 89.2, 95.3, 98.0, 98.0, 98.1, 111.8, 111.5, 107.0, 100.0, 93.6, 82.1, 72.0, 63.2, 60.1, 62.5, 71.2, 71.9, 71.9, 72.0, 71.4, 62.6, 62.5, 62.5, 62.5, 64.6, 69.0, 73.7, 84.0, 95.7, 95.7, 95.7, 93.5, 87.5, 76.8, 67.4, 64.9, 59.4, 57.5, 52.0, 52.5, 52.2, 51.0, 53.9, 52.3, 49.2, 46.1, 43.7, 44.3, 39.7, 35.8, 35.6]   # 2026-12-05 ham olcum (turbin salonu + ocak duzeltmesinden sonra; NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/el"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_santral_elektrik_3d", frame, NFRAMES, NAME)
