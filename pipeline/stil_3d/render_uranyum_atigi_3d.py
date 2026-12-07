#!/usr/bin/env python3
"""Gercekci 3D Short: Uranyum madeninin atigi nereye gider? (uranyum-atigi-nereye-gider.mp4), 1080x1920, KALITE=2 (60 fps).
2026-12-07 yerel Shorts gorevi (Bolum 4: Madenden yakita, degirmen atigi).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/uranyum-atigi-nereye-gider.words.json.
Kaynaklar (2026-12-07 acilip okundu):
- ABD NRC, "Conventional Uranium Mills": "In most cases, sulfuric acid is the leaching agent"; "extracting 90 to 95 percent
  of the uranium from the ore, the leaching agent also extracts several other "heavy metal" constituents, including
  molybdenum, vanadium, selenium, iron, lead, and arsenic"; "Mill tailings are the fine-grained, sandy waste ... typically
  created in slurry form ... deposited in an impoundment"; "the mill tailings contain the heavy metal ore constituents, as
  well as a residual amount of radium ... The radium, in turn, decays to produce a radioactive gas, known as radon, which
  may then be released to the environment."
- ABD DOE, "Nuclear Fuel Cycle": "The remainder of the ore, nearly all the rock material, becomes tailings"; "The tailings
  are placed into a pond in the ground on top of a plastic liner to prevent leakage. The waste is then covered with a
  layer of soil and then water."
Gorsel: belirli bir tesis taklit edilmez; degirmen (render_sari_pasta_3d sahneleri), astarli atik havuzu
(../uzun_3d/modeller/cevrim.py: atik_havuzu), camur borusu, radon (soluk yukselen gaz). Logo, marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_uranyum_atigi_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_mikroreaktor_3d as mr
import render_sari_pasta_3d as sp
import render_uranyum_silindiri_3d as us
import cevrim as CV
import cevre
from altyazi_kelime import Altyazi

NAME = "uranyum-atigi-nereye-gider"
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


Z = dict(ama=zt("ama"), hikaye=zt("Hikaye"), cevher=zt("Cevher"), sulfurik=zt("sülfürik"), nukleer=zt("Nükleer"),
         y90=zt("%90"), geriye=zt("Geriye"), buna=zt("Buna"), ince=zt("İnce"), peki=zt("Peki"), atikta=zt("Atıkta"),
         radyum=zt("radyum"), radyum2=zt("radyum", 2), bu2=zt("Bu", 2), enerji=zt("Enerji"), plastik=zt("plastik"),
         sonra=zt("Sonra"), toprak=zt("toprak"), ardindan=zt("ardından"), yani=zt("Yani"), ama2=zt("ama", 2),
         devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

DEGISTIR = {("Hikaye",): "Hikâye", ("asit",): "asit,",
            ("95'ini",): "%95'ini", ("kalan",): "kalan,", ("denir.",): "denir:", ("İnce",): "ince,",
            ("atık",): "atık,", ("gitti",): "gitti,", ("hikayesi",): "hikâyesi"}
VURGU = [("%95'ine", "havuzda"), "değirmende", "sülfürik", ("%90", "%95'ini"), "taşın", ("atığı", "çamur"), "saklanıyor",
         ("molibden", "radyum"), "radon", "yayılabilir", ("plastik", "astarın"), ("toprak", "suyla"),
         ("gitti", "bitmedi"), "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, DEGISTIR, son=END0)


# ----------------------------------------------------------------- dis ortam (Bolum 4: kurak gunduz, mavi gok)
def ortam_kurak(S):
    gunduz(S)
    S.sun_dir = norm((0.55, 0.62, 0.3))
    S.sun_col = (2.7, 2.6, 2.4)
    S.sky_zen = (0.17, 0.33, 0.7)
    S.sky_hor = (0.6, 0.7, 0.84)
    S.gnd = (0.24, 0.21, 0.18)
    S.clouds = 0.45
    S.fog = (0.00004, 0.003, 0.0, 0.22)
    S.fog_col = (0.62, 0.7, 0.82)
    S.amb = 0.95
    S.env = 0.9
    S.exposure = 0.85
    S.bloom = 0.25
    S.bloom_th = 2.0


CAMUR = Mat(srgb((120, 116, 106)), 0.95, 0.0, pat="toprak", scale=0.6)       # kumlu camur
BORU = Mat(srgb((40, 40, 42)), 0.8, 0.0)                                      # HDPE camur borusu (mat siyah)
ARAZI_K = Mat(srgb((118, 120, 84)), 0.97, pat="cim", scale=0.12)            # kuru cayir (kum/sepya degil)
DAG = Mat(tuple(c * 0.6 for c in srgb((112, 122, 96))), 1.0, pat="toprak", scale=0.004, cast=False)
ISLAK = Mat(srgb((92, 92, 88)), 0.8, 0.0, pat="toprak", scale=0.5, cast=False)


def havuz_sahne(t, cam, atik=1.0, toprak=0.0, su=0.0, akis=0.0, radon=0.0, kamyon=True):
    S = Sahne()
    sp.ortam(S)                                               # mavi gok, notr pus (sepya ton yok)
    S.shadow_box = ((cam.tgt[0], 0, cam.tgt[2]), 170)
    eski = CV.ARAZI
    CV.ARAZI = ARAZI_K
    try:
        CV.atik_havuzu(S, np.eye(4), atik=atik, toprak=toprak, su=su)
    finally:
        CV.ARAZI = eski
    S.add(("at_dag", lambda: cevre.m_ridge(2600, 120, 330, 51, 360, 420)), np.eye(4), DAG, )
    y_atik = -9.0 + 0.2 + 4.2 * atik
    if atik > 0.3 and toprak < 0.01:                          # islak camur lekeleri (yuzey tekduze olmasin)
        rng = np.random.default_rng(21)
        for i in range(14):
            x, z = rng.uniform(-70, 60), rng.uniform(-42, 42)
            r = rng.uniform(3.0, 9.0)
            S.add(("leke", lambda: m_lathe([(1.0, 0.0), (0.0, 0.02)], 32)), TRS((x, y_atik + 0.03, z), ry(i), (r, 1, r * 0.6)),
                  ISLAK)
    for (x, z) in ((-96, -20), (-96, 30), (0, 66), (60, -66), (96, -30), (-50, 66)):   # izleme istasyonlari (setin ustu)
        S.add(BOX, TRS((x, 0.9, z), s=(1.2, 1.8, 1.0)), CV.BEYAZ_BOYA)
        S.add(CYL_LO, TRS((x + 0.9, 2.2, z), s=(0.06, 4.4, 0.06)), CV.CELIK_K)
        S.add(BOX, TRS((x + 0.9, 4.4, z), rx(-0.5), (1.4, 0.06, 0.9)), Mat(srgb((30, 40, 60)), 0.5, 0.2))
    # camur borusu: setin ustunden havuza iner (sag kenar)
    p0, p1, p2 = (140.0, 1.2, 20.0), (96.0, 1.2, 20.0), (70.0, y_atik + 1.4, 18.0)
    S.add(CYL_LO, align(p0, p1, 0.45), BORU)
    S.add(CYL_LO, align(p1, p2, 0.45), BORU)
    for k in range(6):
        x = 96.0 + k * 8.0
        S.add(BOX, TRS((x, 0.5, 20.0), s=(0.6, 1.0, 1.6)), CV.BETON)
    if akis > 0:
        for i in range(40):
            ph = (t * 0.9 + i / 40) % 1.0
            q = np.array(p2) + np.array([-ph * 3.0, -ph * ph * 1.3, math.sin(i * 2.1) * 0.6 * ph])
            S.particle(tuple(q), 0.5 + 1.2 * ph, (0.55, 0.52, 0.46, 0.55 * akis * (1 - 0.6 * ph)), kind=1, seed=i, rot=i)
        S.add(("camur_yayilma", lambda: m_lathe([(1.0, 0.0), (0.0, 0.08)], 40)), TRS((64.0, y_atik + 0.02, 18.0), s=(9, 1, 7)),
              CAMUR.but(col=srgb((100, 96, 88)), rough=0.7))
    if radon > 0:                                             # radon: soluk, yavas yukselen gaz (renksiz gazin cizimi)
        rng = np.random.default_rng(12)
        for i in range(70):
            base = rng.uniform([-70, 0, -45], [70, 0, 45])
            ph = (t * 0.12 + i / 70) % 1.0
            q = base + np.array([math.sin(t * 0.3 + i) * 3.0 + 6.0 * ph, y_atik + 0.5 + ph * 16.0, 0.0])
            S.particle(tuple(q), 4.0 + 9.0 * ph, (0.82, 0.86, 0.9, 0.11 * radon * math.sin(math.pi * ph)), kind=1, seed=i * 0.37, rot=i)
    if kamyon:
        CV.damperli(S, TRS((-60 + 3 * t, 0.2, -66), ry(math.pi / 2)), yuk=1.0, wheel=t * 2)
    for k, (x, z, a) in enumerate(((96, -66, 1.0), (-96, 30, 2.1))):
        import santral
        santral.human(S, TRS((x, 0.12, z), ry(a)), col=(0.85, 0.6, 0.2))
    return ciz(S, cam, t)


def kam(eye, tgt, fov=44, far=9000, ap=0.03):
    return Cam(tuple(float(v) for v in eye), tuple(float(v) for v in tgt), fov=fov, near=0.3, far=far, aperture=ap)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: kumlu atik yuzeyi, alcaktan
    return havuz_sahne(t, kam((55.0 - 2.0 * u, 3.5, 70.0 - 1.0 * u), (25.0, -4.0, 25.0), 42))


def sh_a1b(u, t):       # setten havuza bakis
    return havuz_sahne(t, kam((100.0 - 3.0 * u, 18.0, 90.0), (10.0, -4.0, 0.0), 44))


def sh_a2(u, t):        # ama ozel bir havuzda: genis, dagli
    a = 0.75 + 0.04 * u
    return havuz_sahne(t, kam((math.cos(a) * 230, 95 - 3 * u, math.sin(a) * 230), (0, -5, 0), 44))


def sh_s1(u, t):        # degirmen genis (kamyon gelir)
    a = 2.3 - 0.05 * u
    return sp.dis_sahne(t, cam_at((60 + math.cos(a) * 230, 110 - 4 * u, 10 + math.sin(a) * 230), (55, 4, 6), 48), kamyon_s=0.97)


cam_at = mr.cam_at


def sh_s2(u, t):        # kirici
    return sp.kirici_sahne(t, cam_at((7.5 - 0.5 * u, 15.0, 8.5), (0, 6.4, 0), 50))


def sh_s3(u, t):        # asit tanki ici
    return sp.dis_sahne(t, cam_at((40.5 - 0.8 * u, 15.5, 1.0), (48, 7.6, -9.5), 48))


def sh_s4(u, t):        # tank sirasi
    return sp.dis_sahne(t, cam_at((22 + 6 * u, 34, 36), (50, 6, -2), 46))


def sh_s5(u, t):        # %90-95
    return sp.dis_sahne(t, cam_at((76 - 4 * u, 18, 26), (44, 6, -4), 46))


def sh_g1(u, t):        # geriye kalan: neredeyse tasin tamami -> boru havuza bosaltir
    return havuz_sahne(t, kam((120.0 - 4 * u, 22.0, 70.0), (68.0, -3.0, 18.0), 44), atik=0.75, akis=1.0)


def sh_g2(u, t):        # degirmen atigi: boru agzi yakin
    return havuz_sahne(t, kam((84.0 - 1.5 * u, 6.0, 34.0), (66.0, -4.0, 18.0), 42), atik=0.75, akis=1.0)


def sh_g3(u, t):        # ince, kumlu camur: yuzey yakin
    return havuz_sahne(t, kam((48.0 - 1.0 * u, -1.6, 32.0), (40.0, -4.6, 22.0), 40, ap=0.06), atik=0.75, akis=1.0)


def sh_k1(u, t):        # peki neden saklaniyor: havuz yukaridan
    return havuz_sahne(t, kam((20.0 + 6 * u, 140.0, 120.0), (0.0, -5.0, 0.0), 44))


def sh_k2(u, t):        # agir metaller: yuzey, yan kayma
    return havuz_sahne(t, kam((-104.0 + 3.0 * u, 7.0, 78.0), (-60.0, -3.0, 36.0), 42))


def sh_k3(u, t):        # bir miktar radyum: farkli aci
    return havuz_sahne(t, kam((-80.0, 10.0, -50.0 + 3 * u), (-20.0, -4.6, 0.0), 44))


def sh_r1(u, t):        # radon gazi yukselir
    return havuz_sahne(t, kam((70.0, 12.0, 80.0 - 2 * u), (10.0, 2.0, 0.0), 44), radon=fade(u, 0.0, 0.8))


def sh_r2(u, t):        # cevreye yayilabilir: genis
    a = 0.9 + 0.04 * u
    return havuz_sahne(t, kam((math.cos(a) * 200, 60, math.sin(a) * 200), (0, 4, 0), 46), radon=1.0)


def sh_l1(u, t):        # DOE: plastik astar (bos havuz)
    return havuz_sahne(t, kam((130.0 - 4 * u, 34.0, 100.0), (0.0, -7.0, 0.0), 44), atik=0.0, kamyon=False)


def sh_l2(u, t):        # astar ustunde havuz: atik dolar
    return havuz_sahne(t, kam((-60.0 + 2 * u, 14.0, 82.0), (-40.0, -7.0, 40.0), 44), atik=sm(clamp01(u / 2.6)), kamyon=False)


def sh_c1(u, t):        # toprak katmani
    return havuz_sahne(t, kam((110.0, 40.0, 110.0 - 3 * u), (0.0, -4.0, 0.0), 44), toprak=sm(clamp01(u / 1.8)))


def sh_c2(u, t):        # ardindan su
    return havuz_sahne(t, kam((-120.0 + 3 * u, 45.0, 120.0), (0.0, -3.0, 0.0), 44), toprak=1.0, su=sm(clamp01(u / 1.6)))


def sh_y1(u, t):        # uranyum gitti, tasin hikayesi bitmedi: yukselen genis plan
    a = 0.6 + 0.03 * u
    return havuz_sahne(t, kam((math.cos(a) * 240, 70 + 12 * u, math.sin(a) * 240), (0, -2, 0), 46), toprak=1.0, su=1.0)


SHOTS = [(-1.0, sh_a1), (2.5, sh_a1b), (Z["ama"] - 0.1, sh_a2), (Z["hikaye"] - 0.1, sh_s1), (Z["cevher"] - 0.1, sh_s2),
         (Z["sulfurik"] - 0.1, sh_s3), (Z["nukleer"] - 0.1, sh_s4), (Z["y90"] - 0.1, sh_s5), (Z["geriye"] - 0.1, sh_g1),
         (Z["buna"] - 0.1, sh_g2), (Z["ince"] - 0.1, sh_g3), (Z["peki"] - 0.1, sh_k1), (Z["atikta"] - 0.1, sh_k2),
         (Z["radyum"] - 0.6, sh_k3), (Z["radyum2"] - 0.1, sh_r1), (Z["bu2"] - 0.1, sh_r2), (Z["enerji"] - 0.1, sh_l1),
         (Z["plastik"] - 0.1, sh_l2), (Z["sonra"] - 0.1, sh_c1), (Z["ardindan"] - 0.1, sh_c2), (Z["yani"] - 0.1, sh_y1)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
koyu_kutu = us.koyu_kutu
kutu_satir = us.kutu_satir


def yazilar(img, t):
    a = (1.0 - fade(t, Z["hikaye"] - 0.3, Z["hikaye"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 720, a)
    b = a * (1.0 - fade(t, Z["ama"] - 0.25, Z["ama"]))
    lines(img, [("BU KUMDAN", WHITE)], 390, b, 80)
    lines(img, [("URANYUMUN %95'İ", AMBER)], 500, b, 92)
    lines(img, [("ALINDI", WHITE)], 610, b, 80)
    k = a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2)
    lines(img, [("AMA YİNE DE", WHITE), ("ÖZEL BİR HAVUZDA", AMBER), ("SAKLANIYOR", WHITE)], 400, k, 84)
    kutu_satir(img, t, Z["hikaye"], Z["cevher"] - 0.1, [("HİKÂYE", WHITE), ("DEĞİRMENDE BAŞLAR", AMBER)], 86)
    kutu_satir(img, t, Z["cevher"], Z["sulfurik"] - 0.1, [("CEVHER", WHITE), ("KIRILIR", AMBER)], 100)
    kutu_satir(img, t, Z["sulfurik"], Z["nukleer"] - 0.1, [("SÜLFÜRİK ASİTLE", CYAN), ("YIKANIR", WHITE)], 90)
    kutu_satir(img, t, Z["nukleer"], Z["y90"] - 0.3, [("NRC'YE GÖRE", WHITE), ("ASİT URANYUMU ÇÖZER", AMBER)], 80)
    k = win(t, Z["y90"] - 0.2, Z["geriye"] - 0.1, 0.25)
    koyu_kutu(img, 140, 340, 940, 640, k)
    label(img, "%90-95", 540, 440, k, 128, AMBER, F_XB)
    label(img, "URANYUM ALINIR", 540, 570, k, 64, WHITE, F_B)
    kutu_satir(img, t, Z["geriye"], Z["buna"] - 0.1, [("GERİYE: NEREDEYSE", WHITE), ("TAŞIN TAMAMI", AMBER)], 84)
    kutu_satir(img, t, Z["buna"], Z["ince"] - 0.1, [("DEĞİRMEN", WHITE), ("ATIĞI", AMBER)], 108)
    kutu_satir(img, t, Z["ince"], Z["peki"] - 0.1, [("İNCE, KUMLU", WHITE), ("ÇAMUR", CYAN)], 100)
    kutu_satir(img, t, Z["peki"], Z["atikta"] - 0.1, [("PEKİ NEDEN", WHITE), ("SAKLANIYOR?", AMBER)], 96)
    kutu_satir(img, t, Z["atikta"], Z["radyum"] - 0.2, [("AĞIR METALLER", AMBER), ("MOLİBDEN · VANADYUM", WHITE),
                                                        ("ARSENİK", WHITE)], 76)
    kutu_satir(img, t, Z["radyum"] - 0.1, Z["radyum2"] - 0.1, [("+ BİR MİKTAR", WHITE), ("RADYUM", AMBER)], 100)
    kutu_satir(img, t, Z["radyum2"], Z["bu2"] - 0.1, [("RADYUM BOZUNUR", WHITE), ("RADON GAZI", CYAN)], 92)
    kutu_satir(img, t, Z["bu2"], Z["enerji"] - 0.1, [("ÇEVREYE", WHITE), ("YAYILABİLİR", AMBER)], 100)
    kutu_satir(img, t, Z["enerji"], Z["plastik"] - 0.1, [("ENERJİ BAKANLIĞI'NA", WHITE), ("GÖRE", WHITE)], 84)
    kutu_satir(img, t, Z["plastik"], Z["sonra"] - 0.1, [("PLASTİK ASTAR", AMBER), ("ÜSTÜNDE HAVUZ", WHITE)], 92)
    kutu_satir(img, t, Z["sonra"], Z["ardindan"] - 0.1, [("ÜSTÜNE", WHITE), ("TOPRAK KATMANI", AMBER)], 92)
    kutu_satir(img, t, Z["ardindan"], Z["yani"] - 0.1, [("ARDINDAN", WHITE), ("SU", CYAN)], 108)
    k = win(t, Z["yani"], END0, 0.25)
    koyu_kutu(img, 100, 330, 980, 650, k)
    lines(img, [("URANYUM GİTTİ", WHITE)], 400, k * fade(t, Z["yani"], Z["yani"] + 0.3), 88)
    lines(img, [("TAŞIN HİKÂYESİ", AMBER), ("BİTMEDİ", AMBER)], 510, k * fade(t, Z["ama2"] - 0.1, Z["ama2"] + 0.2), 84)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.4)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 400, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = [("ABD Nükleer Düzenleme Kurulu (NRC),", WHITE, F_SB), ("Conventional Uranium Mills", MUTED, F_M),
            ("ABD Enerji Bakanlığı (DOE),", WHITE, F_SB), ("Nuclear Fuel Cycle", MUTED, F_M)]
    for i, (r, c, f) in enumerate(rows):
        label(img, r, 540, 490 + i * 54, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 36, c, f, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 4 yayinlandi (yayin-kaydi.md: '## Bölüm 4 uzun video (2026-12-07)')
    label(img, "DEVAMI KANALDA · BÖLÜM 4", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 960)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [135.5, 134.9, 134.1, 133.0, 131.6, 137.6, 137.5, 137.5, 137.4, 147.9, 148.2, 148.6, 148.9, 149.3, 148.3, 136.6, 132.4, 123.9, 108.7, 97.1, 97.1, 97.1, 110.7, 117.7, 125.2, 130.3, 130.6, 129.9, 129.1, 128.1, 127.0, 132.9, 150.5, 148.4, 146.1, 144.1, 129.5, 122.9, 120.9, 119.0, 117.3, 115.4, 120.7, 122.6, 125.5, 143.1, 145.5, 145.0, 144.4, 140.1, 137.1, 137.1, 137.2, 131.6, 131.6, 131.6, 131.6, 131.8, 131.8, 131.7, 135.4, 154.4, 158.7, 158.6, 140.5, 143.1, 144.8, 145.2, 145.9, 152.2, 152.3, 152.2, 142.6, 125.0, 115.9, 113.9, 108.4, 111.6, 113.1, 115.1, 117.8, 121.7, 138.8, 138.0, 138.8, 139.6, 140.0, 127.6, 127.9, 128.3, 143.4, 143.3, 142.4, 141.6, 140.9, 140.6, 140.3, 138.6, 126.4, 114.9, 107.1, 97.2, 86.3, 76.1]


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    mr.rk.HEDEF = HEDEF
    return mr.rk.esitle(img, t)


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
        print("HEDEF =", mr.rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_uranyum_atigi_3d", frame, NFRAMES, NAME)
