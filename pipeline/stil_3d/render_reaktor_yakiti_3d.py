#!/usr/bin/env python3
"""Gercekci 3D Short: Mit mi, gercek mi? Reaktor yakiti bomba yakitiyla ayni mi? (reaktor-yakiti-bomba-yakitiyla-ayni-mi.mp4),
1080x1920, KALITE=2 (60 fps). 2026-11-29 gunluk Shorts gorevi (Bolum 4: Yakit, madenden peletlere).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=4.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktor-yakiti-bomba-yakitiyla-ayni-mi.words.json.
Kaynaklar (ABD NRC):
- "Uranium Enrichment" (nrc.gov/materials/fuel-cycle-fac/ur-enrichment.html): "When uranium is mined, it consists of
  approximately 99.3% uranium-238 (U238), 0.7% uranium-235 (U235)"; "Commercially, the U235 isotope is enriched to 3 to
  5% (from the natural state of 0.7%)"; UF6 gaz; "UF6 gas is placed in a gas centrifuge cylinder and rotated at a high
  speed"; agir molekuller dis duvarda, "The lighter gas molecules (containing U235) collect closer to the center";
  "The stream that is slightly enriched in U235 is withdrawn and fed into the next centrifuge".
- Glossary "High-enriched uranium": "Uranium enriched to at least 20 percent uranium-235".
- Glossary "Depleted uranium": "Depleted uranium can be blended with highly enriched uranium, such as that from weapons,
  to make reactor fuel."
Gorsel: uranyum cevheri, oran izgarasi (150 cekirdek kuresi; atom alti olcek: amber = U-235), santrifuj salonu
(sira sira silindirler, ust boru hatlari; olcu kaynakta yok: sade, genel bicim), kesitli santrifuj ici (donen gaz:
agir dista, hafif merkezde), peletler ve yakit cubugu (yakit.py). Dis plan yok (cevre gerekmez).
Kullanim: WORK=/tmp/k2 KALITE=2 FPS=60 python3 render_reaktor_yakiti_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
from altyazi_kelime import Altyazi

NAME = "reaktor-yakiti-bomba-yakitiyla-ayni-mi"
TOTAL = 58.76
NFRAMES = int(round(TOTAL * FPS))
BOLUM = 4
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


Z = dict(mit=zt("Mit"), madenden=zt("Madenden"), y993=zt("%99,3'ü"), u238=zt("238'dir"), reaktorde=zt("Reaktörde"),
         y07=zt("%0,7"), abd=zt("ABD"), y3=zt("%3"), buna=zt("Buna"), zengin=zt("zenginleştirme"), gaza=zt("gaza"),
         santrifuj=zt("santrifüjlerde"), agir=zt("Ağır"), hafif=zt("hafif"), gaz=zt("Gaz"), adim=zt("adım"),
         kurul=zt("Kurul"), y20=zt("%20"), yuksek=zt("yüksek"), reaktor2=zt("Reaktör", 2), sinirin=zt("sınırın"),
         hatta=zt("Hatta"), fakir=zt("fakirleştirilmiş"), karis=zt("karıştırılıp"), donus=zt("dönüştürülebilir"),
         yani=zt("Yani"), oran=zt("oran"), bu_mit=zt("mit", 2), devami=zt("Devamı"), takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["bomba", "mit", "%99,3'ü", "%0,7", ("%3", "5"), "zenginleştirme", "santrifüjlerde", ("dışa", "merkeze"), "adım",
         "%20", "altında", "silahlardan", "oran", "mit", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na"}, son=END0)

# ----------------------------------------------------------------- malzemeler (mat; parlama yok)
METAL_GOV = Mat(srgb((150, 154, 160)), 0.5, 1.0, pat="fircali", scale=1.0)
BORU = Mat(srgb((120, 124, 130)), 0.62, 1.0, pat="fircali", scale=1.0)
DUVAR = Mat(srgb((88, 92, 98)), 0.95, 0.0, pat="boya", scale=0.5)
TABAN = ZEMIN_MAT
CEVHER = [Mat(srgb(c), 0.95, 0.0, pat="toprak", scale=0.8) for c in ((70, 64, 52), (82, 74, 56), (60, 58, 50))]
TEPSI = Mat(srgb((110, 112, 116)), 0.6, 1.0, pat="fircali", scale=1.0)
U238 = Mat(srgb((120, 132, 150)), 0.45, 0.0)
U235 = Mat(srgb((255, 181, 71)), 0.35, 0.0, emi=(0.9, 0.5, 0.12))


# ----------------------------------------------------------------- oran izgarasi (atom alti: 150 cekirdek)
_GRID = np.array([(x - 2.5, y - 2.0, z - 2.0) for x in range(6) for y in range(5) for z in range(5)], float) * 2.6
_ORDER = np.random.default_rng(4).permutation(len(_GRID))


def izgara(S, n_amber, merkez=(0, 0, 0), dagil=0.0, t=0.0, R=None, kayma=0.0, hl=0.0):
    """150 kure: ilk n_amber (karisik sirada) U-235 amber; n_amber kesirli olabilir (son kure soner/belirir)."""
    R = ry(0.12 * t) if R is None else R
    c = np.asarray(merkez, float)
    for k, i in enumerate(_ORDER):
        p = (R @ _GRID[i]) * (1 + dagil) + c
        p = p + np.array([0, math.sin(t * 1.3 + i) * 0.25, 0])
        f = clamp01(n_amber - k)
        if f > 0.01:
            m = U235.but(emi=tuple(e * (0.6 + 0.6 * hl) for e in U235.emi))
            S.add(SPH, TRS(tuple(p), s=0.9 + 0.15 * f), m if f > 0.99 else m.but(alpha=f))
        if f < 0.99:
            S.add(SPH, TRS(tuple(p), s=0.9), U238 if f < 0.01 else U238.but(alpha=1 - f))


def oran_sahne(t, cam, n_amber, hl=0.0, ikinci=None):
    """ikinci: (n_amber2, merkez1, merkez2) iki blok yan yana (karistirma)."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.2
    S.bloom = 0.5
    S.bloom_th = 1.3
    if ikinci is None:
        izgara(S, n_amber, t=t, hl=hl)
    else:
        n2, c1, c2 = ikinci
        izgara(S, n_amber, c1, t=t, hl=hl)
        izgara(S, n2, c2, t=t + 3, R=ry(-0.1 * t))
    atom.dust(S, t, n=90, R=70, a=0.1)
    return ciz(S, cam, t)


def gcam(u, d0, d1, yaw0, dyaw, pitch=0.12, fov=44, tgt=(0, 0, 0), dur=2.6, ap=0.12):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    d = d0 + (d1 - d0) * k
    yaw = yaw0 + dyaw * k
    c = np.array(tgt, float)
    eye = c + np.array([math.sin(yaw) * d, math.sin(pitch) * d, math.cos(yaw) * d])
    return Cam(tuple(eye), tuple(c), fov=fov, aperture=ap)


def lcam(u, e0, e1, g0, g1, fov=44, dur=3.0, ap=0.15, near=0.01):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return Cam(tuple(e), tuple(g), fov=fov, near=near, far=400, aperture=ap)


# ----------------------------------------------------------------- pelet / cevher masasi
def masa_ortam(S):
    ic_mekan(S, warm=False)
    S.sun_dir = norm((0.35, 1.0, 0.45))
    S.sun_col = (1.6, 1.55, 1.5)
    S.amb = 0.55
    S.exposure = 1.1
    S.shadow_box = ((0, 0, 0), 0.25)
    S.shadow_bias = 0.0004
    S.ssao_r = 0.01
    S.bloom = 0.2
    S.bloom_th = 2.5


def pelet_sahne(t, cam, cubuk=False):
    S = Sahne()
    masa_ortam(S)
    S.add(BOX, TRS((0, -0.004, 0), s=(0.5, 0.008, 0.4)), TEPSI)
    S.add(BOX, TRS((0, -0.02, 0), s=(3, 0.02, 3)), TABAN)
    rng = np.random.default_rng(8)
    for k in range(14):                               # tepside dizili peletler
        x = -0.06 + (k % 7) * 0.02
        z = -0.012 + (k // 7) * 0.024
        yakit.pellet(S, (x, yakit.PEL_H / 2, z))
    for k in range(4):                                # yatik peletler
        yakit.pellet(S, (0.04 + k * 0.012, yakit.PEL_R, 0.05 + rng.uniform(-0.005, 0.005)), rx(math.pi / 2) @ rz(0.2 * k))
    if cubuk:
        yakit.fuel_rod_cut(S, TRS((-0.02, yakit.ROD_R, 0.06), rz(-math.pi / 2)), n_pel=24, cut=0.6, show_spring=False)
    S.light((0.1, 0.25, 0.2), 0.8, (1.0, 0.95, 0.9), 0.6)
    return ciz(S, cam, t)


def cevher_sahne(t, cam):
    S = Sahne()
    masa_ortam(S)
    S.shadow_box = ((0, 0, 0), 0.6)
    S.add(BOX, TRS((0, -0.02, 0), s=(3, 0.02, 3)), Mat(srgb((54, 50, 44)), 1.0, 0.0, pat="toprak", scale=0.6))
    rng = np.random.default_rng(3)
    for k in range(26):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.0, 0.35)
        s = rng.uniform(0.03, 0.09)
        S.add(ROCKS[k % 6], TRS((math.cos(a) * r, s * 0.6, math.sin(a) * r), ry(rng.uniform(0, 6)) @ rx(rng.uniform(-0.4, 0.4)),
                                (s, s * 0.8, s * 1.1)), CEVHER[k % 3])
    return ciz(S, cam, t)


# ----------------------------------------------------------------- santrifuj salonu
SIRA, ADET, DX, DZ = 6, 18, 1.2, 2.4
SR, SH = 0.13, 3.2                     # silindir yaricapi / boyu (kaynakta yok: genel bicim)
GOV = ("santrifuj_q2", lambda: m_cyl(48)) if Q2 else CYL


def salon_sahne(t, cam, akis=0.0, isik=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.sun_dir = norm((0.2, 1.0, 0.3))
    S.sun_col = (0.5, 0.5, 0.52)
    S.amb = 0.7
    S.exposure = 1.05
    S.shadow_box = ((0, 1.5, 0), 16)
    S.ssao_r = 0.3
    S.bloom = 0.25
    S.bloom_th = 2.5
    S.fog = (0.02, 0.0, -100, 0.6)
    S.fog_col = (0.05, 0.06, 0.08)
    S.add(BOX, TRS((0, -0.05, 0), s=(40, 0.1, 30)), TABAN)
    S.add(BOX, TRS((0, 6.0, 0), s=(40, 0.2, 30)), DUVAR)
    S.add(BOX, TRS((0, 3.0, -9.5), s=(40, 6.0, 0.2)), DUVAR)
    S.add(BOX, TRS((0, 3.0, 9.5), s=(40, 6.0, 0.2)), DUVAR)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 13.5, 3.0, 0), s=(0.2, 6.0, 20)), DUVAR)
    x0 = -(ADET - 1) * DX / 2
    for r in range(SIRA):
        z = -7.0 + r * DZ
        for a in range(ADET):
            x = x0 + a * DX
            S.add(GOV, TRS((x, 0.35 + SH / 2, z), s=(SR, SH, SR)), METAL_GOV)
            S.add(CYL, TRS((x, 0.17, z), s=(SR * 1.25, 0.34, SR * 1.25)), BORU)                   # kaide
            S.add(CYL, TRS((x, 0.35 + SH + 0.04, z), s=(SR * 1.05, 0.08, SR * 1.05)), BORU)      # ust kapak
            S.add(CYL_LO, TRS((x, 0.35 + SH + 0.32, z), s=(0.018, 0.5, 0.018)), BORU)          # baglanti borusu
        for dz in (-0.12, 0.0, 0.12):                                                         # ust boru hatlari
            S.add(CYL_LO, TRS((0, 0.35 + SH + 0.6, z + dz), rz(math.pi / 2), (0.035, ADET * DX + 1, 0.035)), BORU)
    for k in range(6):                                                                        # tavan lambalari (kucuk)
        S.add(BOX, TRS((-8 + k * 3.2, 5.88, -2.0), s=(1.2, 0.04, 0.18)),
              Mat((0.9, 0.95, 1.0), 0.5, emi=(1.3 * isik, 1.35 * isik, 1.45 * isik), cast=False))
        S.light((-8 + k * 3.2, 5.5, -2.0), 9.0, (0.85, 0.9, 1.0), 1.6 * isik)
    if akis > 0:                                    # boru hatlarinda ilerleyen gaz (makineden makineye): kucuk isiklar
        for r in range(SIRA):
            z = -7.0 + r * DZ
            for k in range(10):
                ph = (k / 10 + t * 0.12 + r * 0.17) % 1.0
                x = x0 - 0.5 + ph * (ADET * DX)
                S.particle((x, 0.35 + SH + 0.6, z), 0.06, (1.0, 0.72, 0.3, 0.7 * akis), kind=0, add=True)
    return ciz(S, cam, t)


def kesit_sahne(t, u, cam, ayris=0.0, hafif=0.0):
    """tek santrifuj, on yarisi kesik; icinde donen gaz: ayris 0 karisik, 1 agir (gri-mavi) dista;
    hafif 0..1: amber (U-235 iceren) molekuller merkeze toplanir."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.sun_dir = norm((0.3, 1.0, 0.6))
    S.sun_col = (0.9, 0.9, 0.95)
    S.amb = 0.65
    S.exposure = 1.2
    S.shadow_box = ((0, 1.6, 0), 3.0)
    S.ssao_r = 0.1
    S.bloom = 0.35
    S.bloom_th = 1.6
    S.add(BOX, TRS((0, -0.05, 0), s=(12, 0.1, 12)), TABAN)
    S.add(BOX, TRS((0, 3.0, -3.0), s=(12, 6.0, 0.2)), DUVAR)
    S.add(("kesit_gov", lambda: yakit.m_arc_tube(1.0, 0.94, 0, math.pi * 1.05, 64)),
          TRS((0, 0.35 + SH / 2, 0), ry(math.pi * 0.98), (SR, SH, SR)), METAL_GOV)
    S.add(CYL, TRS((0, 0.17, 0), s=(SR * 1.25, 0.34, SR * 1.25)), BORU)
    S.add(CYL, TRS((0, 0.35 + SH + 0.04, 0), s=(SR * 1.05, 0.08, SR * 1.05)), BORU)
    S.add(CYL_LO, TRS((0, 0.35 + SH + 0.32, 0), s=(0.018, 0.5, 0.018)), BORU)
    for (x, z) in ((-0.9, -1.2), (0.9, -1.2), (-1.8, -2.2), (1.8, -2.2)):       # arkadaki komsu makineler
        S.add(GOV, TRS((x, 0.35 + SH / 2, z), s=(SR, SH, SR)), METAL_GOV)
    rng = np.random.default_rng(12)
    w = 2.6                                           # gorsel donus hizi (rad/sn; gercek hiz cizilmez)
    for k in range(260):
        agir = k % 9 != 0
        r0 = rng.uniform(0.15, 0.85)
        y = 0.45 + rng.uniform(0, SH - 0.2)
        if agir:
            r = r0 + (0.9 - r0) * ayris
            col = (0.55, 0.65, 0.8, 0.75)
        else:
            r = r0 * (1 - 0.85 * hafif)
            col = (1.0, 0.72, 0.3, 0.9)
        a = rng.uniform(0, 6.28) + w * t / max(r, 0.25) * 0.4
        p = (math.cos(a) * r * SR, y, math.sin(a) * r * SR)
        S.particle(p, 0.012 if agir else 0.014, col, kind=0, add=not agir)
    S.light((0.3, 2.2, 0.8), 2.5, (0.8, 0.9, 1.0), 1.2)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_p1(u, t):        # acilis: tepside yakit peletleri
    return pelet_sahne(t, lcam(u, (0.13, 0.07, 0.17), (0.11, 0.06, 0.15), (-0.01, 0.005, 0), (-0.02, 0.005, 0), 40, ap=0.6))


def sh_p2(u, t):        # mit mi gercek mi: peletler yakin, yan
    return pelet_sahne(t, lcam(u, (-0.1, 0.045, 0.1), (-0.085, 0.04, 0.09), (-0.02, 0.006, 0.0), (-0.025, 0.006, 0.0), 36, ap=0.7))


def sh_c1(u, t):        # madenden cikan uranyum: cevher
    return cevher_sahne(t, lcam(u, (0.75, 0.42, 0.85), (0.62, 0.36, 0.72), (0, 0.03, 0), (0, 0.03, 0), 42, ap=0.3))


def sh_g1(u, t):        # %99,3 U-238: izgara, 1 amber
    return oran_sahne(t, gcam(u, 40, 34, 0.5, 0.25, 0.25), 1.0)


def sh_g2(u, t):        # U-235 yalniz %0,7: amber kure one, yakin
    p = ry(0.12 * t) @ _GRID[_ORDER[0]]
    return oran_sahne(t, gcam(u, 30, 24, -0.7, 0.2, 0.1, tgt=tuple(p)), 1.0, hl=sm((t - Z["y07"] + 0.5) / 1.0))


def sh_g3(u, t):
    return oran_sahne(t, gcam(u, 36, 32, 1.4, 0.2, 0.3), 1.0, hl=1.0)


def sh_r1(u, t):        # NRC: yakit cubugu
    return pelet_sahne(t, lcam(u, (0.16, 0.06, 0.2), (0.14, 0.05, 0.17), (0, 0.006, 0.04), (0.01, 0.006, 0.05), 40, ap=0.5), cubuk=True)


def sh_g4(u, t):        # %3-5: amber kureler artar (1 -> 6)
    n = 1.0 + 5.0 * sm((t - Z["y3"] + 0.2) / 1.4)
    return oran_sahne(t, gcam(u, 38, 33, -0.2, 0.3, 0.2), n, hl=0.5)


def sh_s1(u, t):        # zenginlestirme: santrifuj salonu genis
    return salon_sahne(t, lcam(u, (9.5, 4.2, 6.5), (8.8, 4.0, 5.8), (0, 1.8, -3), (0, 1.8, -3), 50, ap=0.05, near=0.05))


def sh_s2(u, t):        # gaza donusturulur: salon, sira arasi alcak
    return salon_sahne(t, lcam(u, (-6.5, 1.2, -1.9), (-5.6, 1.3, -1.9), (4, 2.2, -1.6), (5, 2.2, -1.6), 48, ap=0.08, near=0.05), akis=0.5)


def sh_k1(u, t):        # santrifuj kesiti: hizla doner, karisik
    return kesit_sahne(t, u, lcam(u, (0.9, 1.9, 1.5), (0.8, 2.0, 1.35), (0, 1.9, 0), (0, 2.0, 0), 44, ap=0.1, near=0.02))


def sh_k2(u, t):        # agir molekuller disa
    return kesit_sahne(t, u, lcam(u, (0.5, 2.3, 0.75), (0.45, 2.25, 0.68), (0, 2.1, 0), (0, 2.05, 0), 40, ap=0.15, near=0.02),
                       ayris=sm((t - Z["agir"]) / 1.0), hafif=sm((t - Z["hafif"]) / 1.0))


def sh_k3(u, t):        # hafif olanlar merkeze: ustten bakis
    return kesit_sahne(t, u, lcam(u, (0.28, 3.9, 0.42), (0.25, 3.85, 0.38), (0, 2.8, 0), (0, 2.8, 0), 40, ap=0.15, near=0.02),
                       ayris=1.0, hafif=sm((t - Z["hafif"]) / 1.0))


def sh_s3(u, t):        # makineden makineye: sira boyunca dolly, boru hatlarinda gaz
    return salon_sahne(t, lcam(u, (-9.5, 5.0, -3.4), (-6.5, 5.0, -3.4), (0, 3.4, -3.6), (3, 3.4, -3.6), 50, ap=0.05, near=0.05), akis=1.0)


def sh_s4(u, t):
    return salon_sahne(t, lcam(u, (6.0, 5.2, 4.5), (4.8, 5.0, 4.2), (-2, 3.4, -4), (-3, 3.4, -4), 48, ap=0.05, near=0.05), akis=1.0)


def sh_h1(u, t):        # NRC: en az %20 -> yuksek zenginlestirilmis (6 -> 30)
    n = 6.0 + 24.0 * sm((t - Z["y20"]) / 1.5)
    return oran_sahne(t, gcam(u, 40, 35, 0.9, 0.25, 0.3), n, hl=0.6)


def sh_h2(u, t):
    return oran_sahne(t, gcam(u, 30, 27, -0.9, 0.2, 0.05), 30.0, hl=0.8)


def sh_r2(u, t):        # reaktor yakiti bu sinirin cok altinda: kesitli yakit cubugu, peletler
    return pelet_sahne(t, lcam(u, (-0.05, 0.05, 0.2), (-0.03, 0.045, 0.18), (0.0, 0.005, 0.06), (0.01, 0.005, 0.06), 38, ap=0.5),
                       cubuk=True)


def sh_m1(u, t):        # silahlardan gelen uranyum + fakirlestirilmis uranyum: iki blok
    return oran_sahne(t, gcam(u, 62, 56, 0.1, 0.15, 0.15), 30.0, hl=0.6, ikinci=(0.0, (-9, 0, 0), (9, 0, 0)))


def sh_m2(u, t):        # karistirilir: bloklar birlesir, amber oran duser
    k = sm((t - Z["karis"] + 0.3) / 1.6)
    return oran_sahne(t, gcam(u, 58, 44, 0.25, 0.1, 0.15), 30.0 * (1 - k) + 6.0 * k, hl=0.6,
                      ikinci=(0.0 if k < 0.999 else 0.0, (-9 * (1 - k), 0, 0), (9 * (1 - k) + 80 * k, 0, -40 * k)))


def sh_r3(u, t):        # reaktor yakitina donusur: peletler
    return pelet_sahne(t, lcam(u, (0.12, 0.09, 0.18), (0.1, 0.08, 0.16), (0.0, 0.005, 0.01), (-0.01, 0.005, 0.01), 40, ap=0.5))


def sh_y1(u, t):        # yani uranyum ayni, oran ayni degil: 6 amber izgara
    return oran_sahne(t, gcam(u, 36, 31, 2.0, 0.25, 0.2), 6.0, hl=0.5)


def sh_y2(u, t):        # bu bir mit: peletler, yan
    return pelet_sahne(t, lcam(u, (-0.13, 0.06, 0.13), (-0.11, 0.05, 0.11), (-0.02, 0.005, 0), (-0.02, 0.005, 0), 38, ap=0.6))


def sh_son1(u, t):
    return salon_sahne(t, lcam(u, (9.0, 3.6, -0.5), (8.2, 3.4, -0.8), (0, 2.0, -3.5), (0, 2.0, -3.5), 48, ap=0.05, near=0.05), isik=0.9)


def sh_son2(u, t):
    return pelet_sahne(t, lcam(u, (0.14, 0.08, -0.14), (0.12, 0.07, -0.12), (0, 0.005, 0), (0, 0.005, 0), 40, ap=0.5))


SHOTS = [(-1.0, sh_p1), (Z["mit"] - 0.1, sh_p2), (Z["madenden"] - 0.1, sh_c1), (Z["y993"] + 0.6, sh_g1),
         (Z["reaktorde"] - 0.1, sh_g2), (Z["y07"] + 0.4, sh_g3), (Z["abd"] - 0.1, sh_r1), (Z["y3"] - 0.6, sh_g4),
         (Z["buna"] - 0.1, sh_s1), (Z["gaza"] - 0.1, sh_s2), (Z["santrifuj"] - 0.1, sh_k1), (Z["agir"] - 0.1, sh_k2),
         (Z["hafif"] - 0.1, sh_k3), (Z["gaz"] - 0.1, sh_s3), (Z["adim"] - 0.6, sh_s4), (Z["kurul"] - 0.1, sh_h1),
         (Z["yuksek"] - 0.3, sh_h2), (Z["reaktor2"] - 0.1, sh_r2), (Z["hatta"] - 0.1, sh_m1), (Z["karis"] - 0.4, sh_m2),
         (Z["donus"] - 0.3, sh_r3), (Z["yani"] - 0.1, sh_y1), (Z["bu_mit"] - 1.2, sh_y2), (END0, sh_son1),
         (END0 + 3.3, sh_son2)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
def yazilar(img, t):
    a = 1.0 - fade(t, Z["mit"] - 0.3, Z["mit"])
    lines(img, [("REAKTÖR YAKITI,", WHITE), ("BOMBA YAKITIYLA", AMBER), ("AYNI MI?", AMBER)], 410, a, 92)
    lines(img, [("MİT Mİ,", WHITE), ("GERÇEK Mİ?", AMBER)], 430, win(t, Z["mit"], Z["madenden"] - 0.1, 0.2), 110)
    label(img, "MADENDEN ÇIKAN URANYUM", 540, 400, win(t, Z["madenden"] + 0.1, Z["reaktorde"] - 0.1, 0.25), 58, WHITE, F_XB)
    cardl(img, ["%99,3 U-238"], 540, 520, win(t, Z["y993"], Z["reaktorde"] - 0.1, 0.25), 80)
    label(img, "REAKTÖRDE BÖLÜNEN", 540, 400, win(t, Z["reaktorde"] + 0.1, Z["abd"] - 0.1, 0.25), 58, WHITE, F_XB)
    cardl(img, ["U-235: yalnızca %0,7"], 540, 520, win(t, Z["y07"] - 0.6, Z["abd"] - 0.1, 0.25), 70, amber=True)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win(t, Z["abd"], Z["buna"] - 0.1, 0.3), 50)
    cardl(img, ["Yakıt: %3-5 U-235"], 540, 560, win(t, Z["y3"] - 0.1, Z["buna"] - 0.1, 0.3), 70, amber=True)
    lines(img, [("ZENGİNLEŞTİRME", AMBER)], 430, win(t, Z["zengin"] - 0.1, Z["gaza"] - 0.1, 0.25), 100)
    lines(img, [("URANYUM GAZI", WHITE), ("SANTRİFÜJDE DÖNER", CYAN)], 430, win(t, Z["gaza"] + 0.1, Z["agir"] - 0.1, 0.25), 84)
    lines(img, [("AĞIR: DIŞA", WHITE)], 420, win(t, Z["agir"], Z["gaz"] - 0.1, 0.25), 96)
    lines(img, [("HAFİF: MERKEZE", AMBER)], 540, win(t, Z["hafif"], Z["gaz"] - 0.1, 0.25), 96)
    lines(img, [("MAKİNEDEN MAKİNEYE", WHITE), ("ADIM ADIM", AMBER)], 430, win(t, Z["gaz"] + 0.1, Z["kurul"] - 0.1, 0.25), 86)
    label(img, "NRC:", 540, 380, win(t, Z["kurul"], Z["reaktor2"] - 0.1, 0.3), 56, CYAN, F_XB)
    cardl(img, ["En az %20 U-235:", "yüksek zenginleştirilmiş"], 540, 520, win(t, Z["y20"] - 0.1, Z["reaktor2"] - 0.1, 0.3), 60)
    lines(img, [("REAKTÖR YAKITI", WHITE), ("BU SINIRIN ÇOK ALTINDA", AMBER)], 430,
          win(t, Z["reaktor2"] + 0.1, Z["hatta"] - 0.1, 0.25), 76)
    label(img, "SİLAHLARDAN GELEN URANYUM", 540, 390, win(t, Z["hatta"] + 0.2, Z["yani"] - 0.1, 0.25), 54, WHITE, F_XB)
    cardl(img, ["+ fakirleştirilmiş uranyum"], 540, 500, win(t, Z["fakir"] - 0.1, Z["yani"] - 0.1, 0.6), 56)
    cardl(img, ["= reaktör yakıtı"], 540, 620, win(t, Z["donus"] - 0.2, Z["yani"] - 0.3, 0.6), 60, amber=True)
    lines(img, [("URANYUM AYNI,", WHITE), ("ORAN AYNI DEĞİL", AMBER)], 430, win(t, Z["yani"] + 0.1, END0, 0.25), 90)
    stamp(img, "MİT", 540, 720, fade(t, Z["bu_mit"] - 0.15, Z["bu_mit"] + 0.1) * (1 - fade(t, END0, END0 + 0.4)), RED, 150,
          pop=0.3 * (1 - fade(t, Z["bu_mit"] - 0.15, Z["bu_mit"] + 0.3)))


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Uranium Enrichment", "NRC Glossary:",
            "High-enriched uranium, Depleted uranium"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    label(img, "DEVAMI KANALDA · BÖLÜM %d" % BOLUM, 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 52, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [59.2, 58.8, 58.4, 58.1, 58.0, 57.9, 57.8, 57.7, 65.1, 65.0, 63.0, 55.3, 52.5, 52.8, 55.7, 62.8, 71.6, 76.6, 77.6, 78.2, 78.0, 78.4, 89.4, 92.3, 94.5, 96.7, 96.2, 90.5, 85.0, 74.5, 69.7, 65.1, 57.5, 55.7, 55.6, 57.6, 61.5, 69.1, 78.8, 84.4, 90.8, 92.7, 94.7, 83.2, 82.4, 80.4, 76.5, 77.5, 88.4, 92.4, 86.2, 86.3, 86.4, 86.6, 86.6, 88.4, 88.6, 85.2, 83.7, 83.2, 84.0, 93.3, 106.4, 109.9, 103.3, 101.2, 99.8, 95.2, 86.9, 76.2, 71.7, 75.1, 83.4, 92.8, 105.8, 111.0, 106.7, 100.7, 88.3, 82.8, 78.4, 79.0, 81.5, 78.9, 72.5, 73.9, 74.9, 75.4, 75.3, 74.5, 67.0, 66.9, 67.1, 65.8, 65.6, 65.5, 61.0, 54.9, 54.4, 54.8, 59.6, 66.7, 66.6, 69.0, 78.7, 85.9, 77.6, 74.1, 65.9, 57.8, 50.8, 47.4, 46.5, 46.8, 47.4, 46.5, 46.6]   # 2026-11-29 ham olcum (NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/k2"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_reaktor_yakiti_3d", frame, NFRAMES, NAME)
