#!/usr/bin/env python3
"""Gercekci 3D Short: Yakit peleti 1.400 °C'de nasil pisirilir? (yakit-peleti-nasil-pisirilir.mp4), 1080x1920, KALITE=2 (60 fps).
2026-12-07 yerel Shorts gorevi (Bolum 4: Madenden yakita, yakit uretimi).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/yakit-peleti-nasil-pisirilir.words.json.
Kaynaklar (2026-12-07 acilip okundu):
- ABD NRC, "Fuel Fabrication": "The UF6, in solid form in containers, is heated to gaseous form, and then the UF6 gas is
  chemically processed to form uranium dioxide (UO2) powder. This powder is then pressed into pellets, sintered into
  ceramic form, loaded into Zircaloy tubes, and constructed into fuel assemblies. ... a fuel assembly may contain up to
  264 fuel rods".
- ABD DOE, "Nuclear Fuel Cycle": "The powder is pressed into ceramic pellets and sintered (baked) at a high temperature
  (over 2,550 F)." Hesap: (2.550 - 32) x 5/9 = 1.399 °C ≈ 1.400 °C.
Gorsel: uretim salonu (UF6 silindiri, isitma istasyonu, toz hunisi, pres, firin tuneli, pelet bandi), kesitli yakit
cubugu ve 17x17 demet (../uzun_3d/modeller: cevrim.py, yakit.py; Bolum 4 sahne 6 modelleri). Logo, marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_yakit_peleti_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_mikroreaktor_3d as mr
import render_uranyum_silindiri_3d as us
import cevrim as CV
from cevrim import mesh
from altyazi_kelime import Altyazi

NAME = "yakit-peleti-nasil-pisirilir"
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


Z = dict(ama=zt("ama"), zengin=zt("Zenginleştirilmiş"), silindir=zt("silindirlerde"), yeniden=zt("Yeniden"),
         sonra=zt("Sonra"), uranyum2=zt("uranyum", 2), toz=zt("Toz", 2), enerji=zt("Enerji"), f2550=zt("2550"),
         yani=zt("Yani"), pisen=zt("Pişen"), sonra2=zt("Sonra", 2), zirk=zt("zirkonyum"), cubuk=zt("çubukları"),
         nukleer=zt("Nükleer"), k264=zt("264'e"), reaktor=zt("Reaktörün"), ici=zt("içi"),
         devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

DEGISTIR = {("1400",): "1.400", ("ama",): "Ama", ("pişirilir",): "pişirilir.", ("şey",): "şey,",
            ("hekzaflorür",): "hekzaflorür,", ("halde",): "hâlde", ("çevrilir.",): "çevrilir,",
            ("Sonra", "kimyasal"): "sonra kimyasal", ("haline",): "hâline", ("2550",): "2.550",
            ("Fahrenheit",): "fahrenhayt", ("Kuruluna",): "Kurulu'na", ("değil,",): "değil.", ("içi",): "İçi"}
VURGU = ["1.400", "yakıtıdır", ("silindirlerde", "katı"), ("gaza", "dioksit"), "preslenir", "2.550", "1.400",
         "seramiğe", "zirkonyum", "264'e", "metal", "seramik", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, DEGISTIR, son=END0)

# ----------------------------------------------------------------- ortamlar (Bolum 4'ten)
ZIRK = getattr(yakit, "ZIRK", CV.CELIK)


def ortam_salon(S):
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.022, 0.026)
    S.sun_dir = norm((0.3, 0.9, 0.25))
    S.sun_col = (1.3, 1.3, 1.25)
    S.amb, S.env = 0.9, 0.7
    S.exposure = 1.05
    S.bloom = 0.3
    S.bloom_th = 1.8


def uretim_salonu(S):
    ortam_salon(S)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(60, 1, 60)), CV.ZEMIN_EPOKSI)
    S.add(BOX, TRS((0, 4.5, -6), s=(30, 9, 0.2)), CV.GRI_BOYA.but(rough=0.9))
    for x in (-6, 0, 6):
        S.add(BOX, TRS((x, 7.5, -1), s=(2.0, 0.06, 0.4)), Mat((1, 1, 1), 0.5, emi=(1.8, 1.8, 1.7)))


def kam(eye, tgt, fov=42, near=0.02, far=200, ap=0.08):
    return Cam(tuple(float(v) for v in eye), tuple(float(v) for v in tgt), fov=fov, near=near, far=far, aperture=ap)


TOZ_Y = ("toz_yigin", lambda: m_lathe([(1.0, 0.0), (0.0, 0.6)], 40))
HUNI = ("huni", lambda: m_lathe([(0.12, 0.0), (1.0, 1.0), (1.0, 1.6), (0.96, 1.6), (0.96, 1.0), (0.1, 0.0)], 40, smooth=False))


def pelet_bandi(S, u, x0, x1, z=0.0, y=0.9, n=26, hiz=0.12, mat=None, glow_fn=None):
    S.add(BOX, TRS(((x0 + x1) / 2, y - 0.03, z), s=(abs(x1 - x0), 0.04, 0.12)), Mat(srgb((40, 40, 42)), 0.85))
    for k in range(int(abs(x1 - x0) / 0.5) + 1):
        xx = min(x0, x1) + k * 0.5
        S.add(BOX, TRS((xx, (y - 0.05) / 2, z), s=(0.04, y - 0.05, 0.04)), CV.CELIK_K)
    S.add(BOX, TRS(((x0 + x1) / 2, y - 0.07, z), s=(abs(x1 - x0), 0.03, 0.16)), CV.CELIK_K)
    for i in range(n):
        f = (i / n + u * hiz) % 1.0
        x = x0 + (x1 - x0) * f
        m = mat or CV.SERAMIK_PEL
        if glow_fn is not None:
            g = glow_fn(x)
            if g > 0.01:
                m = m.but(emi=(1.0 * g, 0.36 * g, 0.07 * g))
        yakit.pellet(S, (x, y + yakit.PEL_H / 2, z), mat=m)


# ----------------------------------------------------------------- sahneler
def toz_sahne(t, cam, dusen=True, silindir=True):
    """isitma istasyonundaki UF6 silindiri + toz hunisi (UO2 tozu dusuyor)."""
    S = Sahne()
    uretim_salonu(S)
    S.shadow_box = ((0, 1.5, 0), 7)
    if silindir:
        CV.uf6_silindir(S, TRS((-3.2, 0.5, -1.5)))
        S.add(BOX, TRS((-3.2, 0.25, -1.5), s=(3.0, 0.5, 1.6)), CV.BETON)
        for (x, z) in ((-5.0, -2.5), (-1.4, -2.5), (-5.0, -0.5), (-1.4, -0.5)):
            S.add(BOX, TRS((x, 1.2, z), s=(0.12, 2.4, 0.12)), CV.SARI_BOYA)
        for z in (-2.5, -0.5):
            S.add(BOX, TRS((-3.2, 2.4, z), s=(3.72, 0.12, 0.12)), CV.SARI_BOYA)
        S.add(CYL_LO, align((-1.2, 1.6, -1.5), (0.6, 3.2, -1.5), 0.08), CV.CELIK)
    S.add(HUNI, TRS((1.0, 1.4, 0), s=(0.7, 1.0, 0.7)), CV.CELIK)
    S.add(TOZ_Y, TRS((1.0, 2.3, 0), s=(0.62, 0.8, 0.62)), CV.UO2_TOZ)
    if dusen:
        for i in range(30):
            ph = (t * 1.2 + i / 30) % 1.0
            S.particle((1.0 + 0.02 * math.sin(i * 3), 1.4 - ph * 0.9, 0.02 * math.cos(i * 5)), 0.03, (0.05, 0.05, 0.05, 0.7),
                       kind=1, seed=i)
    S.add(CYL, TRS((1.0, 0.3, 0), s=(0.35, 0.6, 0.35)), CV.CELIK.but(rough=0.6))
    S.add(TOZ_Y, TRS((1.0, 0.6, 0), s=(0.3, 0.25, 0.3)), CV.UO2_TOZ)
    for (x, z) in ((0.5, 0.5), (1.5, 0.5), (0.5, -0.5), (1.5, -0.5)):
        S.add(CYL_LO, align((x, 0, z), (x * 0.9 + 0.1, 1.5, z * 0.8), 0.04), CV.CELIK_K)
    santral_insan(S, (2.8, 0, 1.6), 2.4)
    return ciz(S, cam, t)


def santral_insan(S, p, a):
    import santral
    santral.human(S, TRS(p, ry(a)), col=(0.88, 0.89, 0.9))


def pres_sahne(t, cam):
    S = Sahne()
    uretim_salonu(S)
    S.shadow_box = ((0, 0.8, 0), 2.0)
    S.shadow_bias = 0.0006
    ph = (t * 0.9) % 1.0
    z = sm(ph / 0.4) if ph < 0.4 else (1 - sm((ph - 0.4) / 0.3) if ph < 0.7 else 0.0)
    CV.pres(S, TRS((0, 0.48, 0)), zimba=z)
    S.add(BOX, TRS((0, 0.24, 0), s=(0.9, 0.48, 0.5)), CV.GRI_BOYA)
    pelet_bandi(S, t, 0.3, 1.6, y=0.92, mat=CV.YESIL_PEL)
    S.add(SPH_LO, TRS((0, 0.92, 0), s=(0.03, 0.01, 0.03)), CV.UO2_TOZ)
    return ciz(S, cam, t)


def firin_sahne(t, cam, tepsi=False):
    S = Sahne()
    uretim_salonu(S)
    S.shadow_box = ((0, 0.8, 0), 3.5)
    CV.firin(S, TRS((0, 0, 0), ry(math.pi / 2)), L=3.2, sic=1.0)
    pelet_bandi(S, t, -2.8, -1.7, y=0.62, mat=CV.YESIL_PEL, n=12, hiz=0.1)
    pelet_bandi(S, t, 1.62, 3.0, y=0.62, n=14, hiz=0.1, glow_fn=lambda x: max(0.0, 1 - (x - 1.62) / 0.4) * 0.5)
    S.light((1.75, 0.7, 0.2), 0.6, (1.0, 0.55, 0.2), 1.2)
    if tepsi:                                                    # acilis: firin onunde tepside UO2 tozu
        S.add(BOX, TRS((-2.2, 0.82, 0.9), s=(0.9, 0.04, 0.6)), CV.CELIK.but(rough=0.6))
        S.add(BOX, TRS((-2.2, 0.41, 0.9), s=(0.8, 0.8, 0.5)), CV.GRI_BOYA)
        S.add(TOZ_Y, TRS((-2.2, 0.84, 0.9), s=(0.34, 0.22, 0.24)), CV.UO2_TOZ)
    return ciz(S, cam, t)


def seramik_sahne(t, cam):
    """pismis seramik peletler (mat, koyu gri) masada; mastar."""
    S = Sahne()
    ortam_salon(S)
    S.bg = (0.03, 0.033, 0.04)
    S.shadow_box = ((0, 0.01, 0), 0.08)
    S.add(BOX, TRS((0, -0.01, 0), s=(0.4, 0.02, 0.3)), Mat(srgb((40, 44, 50)), 0.9))
    for i in range(7):
        yakit.pellet(S, (-0.04 + i * 0.012, yakit.PEL_H / 2, 0.012 * (i % 2)), mat=CV.SERAMIK_PEL)
    for i in range(4):
        yakit.pellet(S, (-0.02 + i * 0.013, yakit.PEL_R, 0.035), R=rz(math.pi / 2), mat=CV.SERAMIK_PEL)
    yakit.pellet(S, (0.0, yakit.PEL_H / 2, -0.03), mat=CV.SERAMIK_PEL)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * (yakit.PEL_R + 0.0015), 0.006, -0.03), s=(0.002, 0.012, 0.012)), CV.CELIK)
    S.add(BOX, TRS((0, 0.014, -0.03), s=(0.03, 0.002, 0.012)), CV.CELIK)
    S.light((0.05, 0.12, 0.08), 0.4, (1.0, 0.97, 0.92), 0.6)
    return ciz(S, cam, t)


NPEL = 22


def cubuk_sahne(t, cam, n_in=22, plug=1.0, kaynak=0.0):
    S = Sahne()
    ortam_salon(S)
    S.bg = (0.03, 0.033, 0.04)
    S.shadow_box = ((0.1, 0.12, 0), 0.3)
    S.shadow_bias = 0.0004
    S.add(BOX, TRS((0.1, -0.006, 0), s=(1.2, 0.012, 0.4)), Mat(srgb((48, 52, 58)), 0.9))
    R = rz(-math.pi / 2)
    T0 = TRS((-0.12, yakit.ROD_R + 0.001, 0), R)
    yakit.fuel_rod_cut(S, T0, n_pel=n_in, cut=1.0, show_spring=n_in >= NPEL)
    for i in range(NPEL - n_in):
        x = -0.12 - 0.012 - i * yakit.PEL_H * 1.05
        yakit.pellet(S, (x, yakit.ROD_R + 0.001, 0.0), R=R, mat=CV.SERAMIK_PEL)
    L = NPEL * yakit.PEL_H + 0.2
    S.add(CYL, TRS((-0.12 + L + 0.012 - 0.03 * (1 - plug), yakit.ROD_R + 0.001, 0), R, (yakit.ROD_R, 0.016, yakit.ROD_R)), ZIRK)
    if kaynak > 0:
        p = (-0.12 + L + 0.004, yakit.ROD_R + 0.001, 0.0)
        S.particle(p, 0.006, (0.75, 0.85, 1.0, 0.9 * kaynak), add=True)
        S.light(p, 0.08, (0.7, 0.85, 1.0), 1.5 * kaynak)
    return ciz(S, cam, t)


def demet_sahne(t, cam):
    S = Sahne()
    ortam_salon(S)
    S.bg = (0.03, 0.033, 0.04)
    S.shadow_box = ((0, 2.0, 0), 2.6)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(30, 1, 30)), CV.ZEMIN_EPOKSI)
    yakit.assembly(S, np.eye(4))
    S.light((1, 3.5, 1.5), 6, (1, 0.97, 0.92), 0.9)
    S.light((0.8, 1.0, 1.2), 4, (1, 0.97, 0.92), 0.7)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: firin onunde tepside toz
    return firin_sahne(t, kam((-1.3 - 0.1 * u, 1.45, 2.3 - 0.15 * u), (-2.15, 0.86, 0.85), 38, ap=0.12), tepsi=True)


def sh_a1b(u, t):       # firin agzi, kizgin peletler cikar
    return firin_sahne(t, kam((3.4 - 0.2 * u, 1.5, 2.9), (1.4, 0.7, 0), 42, ap=0.15))


def sh_a2(u, t):        # ama: cikan sey reaktor yakiti (pismis peletler bantta)
    return firin_sahne(t, kam((2.6 - 0.05 * u, 0.84, 0.5), (2.3, 0.66, 0), 36, ap=0.2))


def sh_a3(u, t):        # yakit demeti (kisa)
    k = 0.1 * u
    return demet_sahne(t, kam((1.5 - 0.2 * k, 1.2 + 0.6 * u, 2.4), (0.0, 1.4 + 0.6 * u, 0.0), 44, ap=0.1))


def sh_u1(u, t):        # zenginlestirilmis UF6 silindiri istasyonda
    return toz_sahne(t, kam((4.0 - 0.3 * u, 3.0, 7.0), (-2.6, 1.0, -1.2), 42), dusen=False)


def sh_u2(u, t):        # silindirde kati halde: yakin
    return toz_sahne(t, kam((-0.2 + 0.2 * u, 2.2, 4.2), (-3.2, 1.0, -1.5), 42, ap=0.1), dusen=False)


def sh_g1(u, t):        # yeniden isitilip gaza cevrilir: molekuller
    img, R = us.molekul_sahne(t, mr.cam_at((0.0, 0.0, 20.0 - 1.0 * u), (0, 0, -10), 44), gaz=1.0)
    return img


def sh_p1(u, t):        # kimyasal islem: hat boyunca
    return toz_sahne(t, kam((5.0 - 0.4 * u, 3.4, 4.8), (-0.4, 1.4, -0.8), 42))


def sh_p2(u, t):        # uranyum dioksit tozu: huni, dusen toz
    return toz_sahne(t, kam((2.6 - 0.1 * u, 1.9, 2.4), (1.0, 1.1, 0.0), 40, ap=0.15))


def sh_pr1(u, t):       # pres
    return pres_sahne(t, kam((2.2 - 0.2 * u, 1.9, 3.1), (0.5, 0.85, 0), 38, ap=0.12))


def sh_pr2(u, t):       # kucuk peletler bantta
    return pres_sahne(t, kam((1.35, 1.12, 0.55 - 0.05 * u), (1.0, 0.93, 0), 36, ap=0.2))


def sh_f1(u, t):        # firin genel
    return firin_sahne(t, kam((4.8 - 0.3 * u, 2.6, 5.2), (0.2, 0.7, 0), 44))


def sh_f2(u, t):        # firin girisi: ham peletler
    return firin_sahne(t, kam((-3.4 + 0.2 * u, 1.3, 1.9), (-1.9, 0.62, 0), 38, ap=0.18))


def sh_f3(u, t):        # firin cikisi: sicak peletler
    return firin_sahne(t, kam((2.6 + 0.2 * u, 1.3, 1.7), (1.8, 0.66, 0), 38, ap=0.18))


def sh_s1(u, t):        # sert seramik: peletler yakin
    return seramik_sahne(t, kam((0.06 - 0.01 * u, 0.06, 0.09), (0.0, 0.005, 0.0), 34, near=0.002, far=5, ap=0.4))


def sh_c1(u, t):        # peletler zirkonyum alasimi tupe dizilir
    n = int(clamp01((t - Z["sonra2"] + 0.2) / 2.6) * NPEL)
    cx = -0.13 + 0.03 * u
    return cubuk_sahne(t, kam((cx + 0.03, 0.06, 0.13), (cx, 0.004, 0.0), 36, near=0.003, far=10, ap=0.3), n_in=n, plug=0.0)


def sh_c2(u, t):        # tapa takilir, kaynak: yakit cubugu
    L = NPEL * yakit.PEL_H + 0.2
    pl = clamp01(u / 0.8)
    kv = win(u, 0.9, 2.0, 0.2)
    return cubuk_sahne(t, kam((L - 0.12 + 0.04, 0.07, 0.15), (L - 0.16, 0.004, 0.0), 38, near=0.003, far=10, ap=0.3),
                       n_in=NPEL, plug=pl, kaynak=kv)


def sh_d1(u, t):        # yakit demeti: asagidan yukari
    return demet_sahne(t, kam((1.4, 0.8 + 1.2 * u, 2.2), (0.0, 1.0 + 1.2 * u, 0.0), 44, ap=0.1))


def sh_d2(u, t):        # ustten: 17 x 17 dizilim, 264'e kadar cubuk
    return demet_sahne(t, kam((0.35 + 0.05 * u, 4.9, 0.45), (0.0, 3.9, 0.0), 40, ap=0.08))


def sh_r1(u, t):        # metal cubuk degil: kesitli cubuk genis
    return cubuk_sahne(t, kam((0.02 + 0.03 * u, 0.07, 0.16), (0.04, 0.004, 0.0), 38, near=0.003, far=10, ap=0.25))


def sh_r2(u, t):        # ici seramik dolu tup: yakin
    return cubuk_sahne(t, kam((0.0 + 0.02 * u, 0.045, 0.09), (0.0, 0.004, 0.0), 34, near=0.002, far=10, ap=0.35))


SHOTS = [(-1.0, sh_a1), (2.3, sh_a1b), (Z["ama"] - 0.1, sh_a2), (6.4, sh_a3), (Z["zengin"] - 0.1, sh_u1),
         (Z["silindir"] - 0.1, sh_u2), (Z["yeniden"] - 0.1, sh_g1), (Z["sonra"] - 0.1, sh_p1),
         (Z["uranyum2"] - 0.1, sh_p2), (Z["toz"] - 0.1, sh_pr1), (Z["toz"] + 1.6, sh_pr2), (Z["enerji"] - 0.1, sh_f1),
         (Z["f2550"] - 0.1, sh_f2), (Z["f2550"] + 1.8, sh_f3), (Z["pisen"] - 0.1, sh_s1), (Z["sonra2"] - 0.1, sh_c1),
         (Z["cubuk"] - 0.4, sh_c2), (Z["nukleer"] - 0.1, sh_d1), (Z["k264"] - 0.3, sh_d2), (Z["reaktor"] - 0.1, sh_r1),
         (Z["ici"] - 0.1, sh_r2)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
koyu_kutu = us.koyu_kutu
kutu_satir = us.kutu_satir


def yazilar(img, t):
    a = (1.0 - fade(t, Z["zengin"] - 0.3, Z["zengin"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 720, a)
    b = a * (1.0 - fade(t, Z["ama"] - 0.25, Z["ama"]))
    lines(img, [("BU TOZ", WHITE)], 390, b, 80)
    lines(img, [("1.400 °C ÜSTÜNDE", AMBER)], 500, b, 92)
    lines(img, [("PİŞİRİLİR", WHITE)], 610, b, 80)
    k = a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2)
    lines(img, [("AMA FIRINDAN", WHITE), ("REAKTÖR YAKITI", AMBER), ("ÇIKAR", WHITE)], 400, k, 84)
    kutu_satir(img, t, Z["zengin"], Z["silindir"] - 0.1, [("ZENGİNLEŞTİRİLMİŞ", WHITE), ("UF6", AMBER)], 86)
    kutu_satir(img, t, Z["silindir"], Z["yeniden"] - 0.1, [("SİLİNDİRDE", WHITE), ("KATI HÂLDE", CYAN)], 92)
    kutu_satir(img, t, Z["yeniden"], Z["sonra"] - 0.1, [("ISITILIR", WHITE), ("GAZA ÇEVRİLİR", CYAN)], 92)
    kutu_satir(img, t, Z["sonra"], Z["uranyum2"] - 0.2, [("KİMYASAL", WHITE), ("İŞLEM", CYAN)], 96)
    kutu_satir(img, t, Z["uranyum2"] - 0.1, Z["toz"] - 0.1, [("URANYUM DİOKSİT", WHITE), ("UO2 TOZU", AMBER)], 86)
    kutu_satir(img, t, Z["toz"], Z["enerji"] - 0.1, [("PRESLENİR", AMBER), ("KÜÇÜK PELETLER", WHITE)], 90)
    kutu_satir(img, t, Z["enerji"], Z["f2550"] - 0.1, [("ENERJİ BAKANLIĞI'NA", WHITE), ("GÖRE PİŞİRME", AMBER)], 80)
    k = win(t, Z["f2550"] - 0.1, Z["pisen"] - 0.1, 0.25)
    koyu_kutu(img, 120, 330, 960, 700, k)
    lines(img, [("2.550 °F ÜSTÜ", AMBER)], 410, k, 104)
    label(img, "≈ 1.400 °C", 540, 590, k * fade(t, Z["yani"] - 0.1, Z["yani"] + 0.3), 100, CYAN, F_XB)
    kutu_satir(img, t, Z["pisen"], Z["sonra2"] - 0.1, [("TOZ", WHITE), ("SERT SERAMİK", AMBER)], 100)
    kutu_satir(img, t, Z["sonra2"], Z["cubuk"] - 0.5, [("ZİRKONYUM", CYAN), ("ALAŞIMI TÜP", WHITE)], 96)
    kutu_satir(img, t, Z["cubuk"] - 0.4, Z["nukleer"] - 0.1, [("YAKIT", WHITE), ("ÇUBUĞU", AMBER)], 108)
    kutu_satir(img, t, Z["nukleer"], Z["k264"] - 0.3, [("NRC'YE GÖRE", WHITE), ("BİR YAKIT DEMETİ", AMBER)], 86)
    k = win(t, Z["k264"] - 0.2, Z["reaktor"] - 0.1, 0.25)
    koyu_kutu(img, 140, 340, 940, 660, k)
    label(img, "264'E KADAR", 540, 440, k, 104, AMBER, F_XB)
    label(img, "YAKIT ÇUBUĞU", 540, 580, k, 72, WHITE, F_B)
    kutu_satir(img, t, Z["reaktor"], Z["ici"] - 0.1, [("METAL ÇUBUK", WHITE), ("DEĞİL", AMBER)], 100)
    kutu_satir(img, t, Z["ici"], END0, [("İÇİ SERAMİK", AMBER), ("DOLU BİR TÜP", WHITE)], 96)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.4)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 400, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = [("ABD Nükleer Düzenleme Kurulu (NRC),", WHITE, F_SB), ("Fuel Fabrication", MUTED, F_M),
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
HEDEF = [84.6, 83.4, 81.9, 80.3, 83.1, 94.7, 98.6, 98.3, 98.0, 91.1, 91.3, 88.0, 82.3, 72.2, 72.2, 73.2, 83.4, 94.6, 101.1, 108.1, 109.7, 112.2, 112.2, 112.1, 112.1, 107.8, 100.1, 87.8, 83.0, 79.7, 81.5, 92.9, 90.0, 78.9, 69.3, 66.0, 68.7, 75.9, 86.5, 92.5, 93.2, 89.5, 88.6, 91.7, 104.6, 105.4, 102.6, 94.6, 83.0, 77.6, 77.4, 88.3, 99.3, 99.1, 98.9, 98.8, 98.7, 98.6, 92.9, 81.5, 71.5, 67.6, 67.9, 68.2, 68.3, 64.2, 64.0, 63.9, 63.8, 63.8, 63.3, 61.3, 61.3, 67.6, 65.1, 67.4, 70.1, 72.2, 74.8, 85.3, 85.3, 85.3, 85.3, 85.3, 74.8, 70.0, 65.4, 62.6, 62.3, 62.1, 65.8, 65.3, 64.8, 64.3, 60.8, 56.9, 55.4, 54.4, 49.3, 44.7, 41.2]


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
        cli("render_yakit_peleti_3d", frame, NFRAMES, NAME)
