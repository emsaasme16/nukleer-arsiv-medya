#!/usr/bin/env python3
"""Gercekci 3D Short: Yuzde 1 farkla uranyum nasil ayrilir? (santrifuj-uranyumu-nasil-ayirir.mp4), 1080x1920,
KALITE=2 (60 fps). 2026-12-06 yerel Shorts gorevi (Bolum 4: Madenden yakita, "Santrifuj uranyumu nasil ayirir?").

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/santrifuj-uranyumu-nasil-ayirir.words.json.
Kaynaklar (2026-12-06 acilip okundu):
- ABD NRC, "Uranium Enrichment": "approximately 99.3% uranium-238 (U238), 0.7% uranium-235 (U235)"; "Commercially, the
  U235 isotope is enriched to 3 to 5% (from the natural state of 0.7%)"; "UF6 gas is placed in a gas centrifuge
  cylinder and rotated at a high speed ... the heavier gas molecules (UF6 containing U238 atoms) move towards the outside
  of the cylinder. The lighter gas molecules (containing U235) collect closer to the center. The stream that is slightly
  enriched in U235 is withdrawn and fed into the next centrifuge; the next higher stage. The slightly depleted stream
  ... is recycled back into the next lower stage."; "A gas centrifuge facility contains long lines of many rotating
  cylinders."; gaz difuzyonu: "It took many hundreds of barriers, one after the other".
- ABD DOE, "Nuclear Fuel Cycle": "the 1 percent mass difference between the two uranium isotopes"; "In the centrifuge
  process, the number of stages may only be 10 to 20, instead of a thousand or more for diffusion."
Gorsel: santrifuj salonu, kesitli santrifuj ve oran izgarasi render_reaktor_yakiti_3d.py'den; yeni: kaskad (kademeler
arasi akis), uzun kaskad sirasi (10-20 kademe), gaz difuzyonu salonu (uzun sira hantal kademe birimleri). Belirli bir
tesis taklit edilmez; logo yok. Kaynakta olmayan sayi ekranda yok. Ic mekan + atom alti olcek: cevre gerekmez.
Kullanim: WORK=... KALITE=2 FPS=60 python render_santrifuj_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_yakiti_3d as ryk
import santral
from altyazi_kelime import Altyazi

NAME = "santrifuj-uranyumu-nasil-ayirir"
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


Z = dict(iki=zt("iki"), yalniz=zt("yalnızca"), ama=zt("ama"), amerikan=zt("Amerikan"), madenden=zt("madenden"),
         y07=zt("%0,7'si"), u235=zt("235'tir"), yakit=zt("Yakıt"), y3=zt("%3"), uranyum=zt("Uranyum", 3),
         santrifuj=zt("santrifüjde"), agir=zt("Ağır"), hafif=zt("hafif"), ama2=zt("Ama", 2), biraz=zt("Biraz"),
         biraz2=zt("biraz", 2), enerji=zt("Enerji"), on=zt("10"), eski=zt("Eski"), bin=zt("1000"), y1=zt("%1'lik"),
         donen=zt("dönen", 2), devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

VURGU = [("%1", "ayrılıyorlar"), ("%0,7'si", "U-235'tir"), ("%3", "5'e"), "santrifüjde", ("duvara", "merkezde"),
         "yetmez", ("üst", "alt"), ("10", "20"), "1.000", ("%1'lik", "yakıta"), "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("uranyum", "235'tir."): "U-235'tir.", ("1000",): "1.000", ("halinde",): "hâlinde"},
           son=END0)

# ----------------------------------------------------------------- malzemeler (mat; parlama yok)
GOV, METAL_GOV, BORU, DUVAR, TABAN = ryk.GOV, ryk.METAL_GOV, ryk.BORU, ryk.DUVAR, ryk.TABAN
SR, SH = ryk.SR, ryk.SH
BIRIM = Mat(srgb((132, 136, 140)), 0.7, 0.5, pat="fircali", scale=0.8)          # difuzyon kademe birimi (hantal)
BIRIM_K = Mat(srgb((92, 96, 100)), 0.75, 0.4, pat="boya", scale=0.6)
SARI_B = Mat(srgb((200, 160, 40)), 0.6, 0.25, pat="boya", scale=0.5)
AMB_P = (1.0, 0.72, 0.3)
MAVI_P = (0.55, 0.7, 1.0)


def ic_ortam(S, poz=1.05):
    ic_mekan(S, warm=False)
    S.sun_dir = norm((0.2, 1.0, 0.3))
    S.sun_col = (0.5, 0.5, 0.52)
    S.amb = 0.7
    S.exposure = poz
    S.ssao_r = 0.3
    S.bloom = 0.25
    S.bloom_th = 2.5
    S.fog = (0.02, 0.0, -100, 0.6)
    S.fog_col = (0.05, 0.06, 0.08)


def makine(S, x, z):
    S.add(GOV, TRS((x, 0.35 + SH / 2, z), s=(SR, SH, SR)), METAL_GOV)
    S.add(CYL, TRS((x, 0.17, z), s=(SR * 1.25, 0.34, SR * 1.25)), BORU)
    S.add(CYL, TRS((x, 0.35 + SH + 0.04, z), s=(SR * 1.05, 0.08, SR * 1.05)), BORU)
    S.add(CYL_LO, TRS((x, 0.35 + SH + 0.32, z), s=(0.018, 0.5, 0.018)), BORU)


# ----------------------------------------------------------------- kaskad: kademeler arasi akis
def kaskad_sahne(t, cam, nk=5, dx=2.6, yuk=1.0, akis=1.0, alt_akis=1.0, ayrik=None):
    """nk kademe soldan saga (x); her kademe 3x2 makine. ust hat (amber): zenginlesen gaz bir ust kademeye (saga);
    alt hat (gri-mavi): fakirlesen gaz bir alt kademeye (sola)."""
    S = Sahne()
    ic_ortam(S)
    S.shadow_box = ((0, 1.5, 0), max(9.0, nk * dx * 0.6))
    L = nk * dx + 8
    S.add(BOX, TRS((0, -0.05, 0), s=(L + 10, 0.1, 16)), TABAN)
    S.add(BOX, TRS((0, 3.4, -5.0), s=(L + 10, 6.8, 0.2)), DUVAR)
    S.add(BOX, TRS((0, 6.8, 0), s=(L + 10, 0.2, 16)), DUVAR)
    xs = [(k - (nk - 1) / 2) * dx for k in range(nk)]
    yu, ya = 0.35 + SH + 0.95, 0.35 + SH + 0.7
    for k, x in enumerate(xs):
        for i in range(3):
            for j in range(2):
                makine(S, x - 0.5 + i * 0.5, -0.45 + j * 0.9)
        S.add(CYL_LO, align((x - 0.5, 0.35 + SH + 0.57, -0.45), (x + 0.5, 0.35 + SH + 0.57, -0.45), 0.03), BORU)
        S.add(CYL_LO, align((x - 0.5, 0.35 + SH + 0.57, 0.45), (x + 0.5, 0.35 + SH + 0.57, 0.45), 0.03), BORU)
        S.add(CYL_LO, align((x, 0.35 + SH + 0.57, -0.45), (x, yu, 0.25), 0.03), BORU)
        S.add(CYL_LO, align((x, 0.35 + SH + 0.57, 0.45), (x, ya, -0.25), 0.03), BORU)
        S.add(BOX, TRS((x, 0.012, 1.25), s=(dx - 0.5, 0.01, 0.1)), Mat(srgb((200, 170, 40)), 0.8))    # yuruyus cizgisi
        if ayrik is not None:                       # kademe isigi: bu kademe zenginlesme sirasinda yandi
            on = clamp01((ayrik - k) * 1.0)
            S.add(BOX, TRS((x, 0.9, 0.62), s=(0.25, 0.06, 0.02)), Mat((0, 0, 0), 0.4, emi=(0.2 + 1.4 * on, 1.0 * on + 0.1, 0.2 * on)))
    S.add(CYL_LO, align((xs[0] - 1.0, yu, 0.25), (xs[-1] + 1.0, yu, 0.25), 0.07), SARI_B)
    S.add(CYL_LO, align((xs[0] - 1.0, ya, -0.25), (xs[-1] + 1.0, ya, -0.25), 0.07), BORU)
    for k in range(nk - 1):
        for i in range(7):
            ph = (t * 0.45 + i / 7 + k * 0.13) % 1.0
            if akis > 0:
                S.particle((xs[k] + dx * ph, yu, 0.25), 0.16, AMB_P + (0.85 * akis,), add=True)
            if alt_akis > 0:
                S.particle((xs[k + 1] - dx * ph, ya, -0.25), 0.15, MAVI_P + (0.7 * alt_akis,), add=True)
    for k in range(4):
        x = -L / 2 + 4 + k * (L - 8) / 3
        S.add(BOX, TRS((x, 6.68, 0), s=(1.4, 0.04, 0.2)), Mat((0.9, 0.95, 1.0), 0.5, emi=(1.3, 1.35, 1.45), cast=False))
        S.light((x, 6.2, 0.5), 9.0, (0.85, 0.9, 1.0), 1.6)
    santral.human(S, TRS((xs[0] - 1.6, 0, 1.6), ry(0.6)), col=(0.9, 0.9, 0.92), helmet=(0.95, 0.85, 0.2), walk=0)
    return ciz(S, cam, t)


def uzun_kaskad(t, cam, n=16, yanan=16.0):
    """uzun sira: n kademe kumesi derinlige (-z) dizilir; her kademe 4x2 makine; ust hat amber akis."""
    S = Sahne()
    ic_ortam(S, 1.0)
    dz = 2.4
    S.shadow_box = ((0, 1.5, -n * dz / 2), n * dz * 0.6)
    S.add(BOX, TRS((0, -0.05, -n * dz / 2), s=(16, 0.1, n * dz + 12)), TABAN)
    S.add(BOX, TRS((0, 6.8, -n * dz / 2), s=(16, 0.2, n * dz + 12)), DUVAR)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 6.5, 3.4, -n * dz / 2), s=(0.2, 6.8, n * dz + 12)), DUVAR)
    yu = 0.35 + SH + 0.9
    for k in range(n):
        z = -k * dz
        for i in range(4):
            for j in range(2):
                makine(S, -1.2 + i * 0.8 + (j - 0.5) * 0.0, z - 0.45 + j * 0.9)
        on = clamp01(yanan - k)
        S.add(BOX, TRS((-2.0, 0.9, z), s=(0.04, 0.08, 0.3)), Mat((0, 0, 0), 0.4, emi=(0.2 + 1.4 * on, 1.0 * on + 0.1, 0.2 * on)))
        S.add(BOX, TRS((0, 6.68, z), s=(1.4, 0.04, 0.2)), Mat((0.9, 0.95, 1.0), 0.5, emi=(1.2, 1.25, 1.35), cast=False))
        if k % 3 == 0:
            S.light((0, 6.2, z), 8.0, (0.85, 0.9, 1.0), 1.4)
    S.add(CYL_LO, align((1.8, yu, 2.0), (1.8, yu, -n * dz), 0.07), SARI_B)
    S.add(CYL_LO, align((2.1, yu - 0.25, 2.0), (2.1, yu - 0.25, -n * dz), 0.06), BORU)
    for i in range(int(n * 3)):
        ph = (t * 0.06 + i / (n * 3)) % 1.0
        S.particle((1.8, yu, 2.0 - ph * (n * dz + 2)), 0.1, AMB_P + (0.8,), add=True)
    santral.human(S, TRS((0.6, 0, 1.4), ry(-0.3)), col=(0.9, 0.9, 0.92), helmet=(0.95, 0.85, 0.2), walk=t * 1.6)
    return ciz(S, cam, t)


def difuzyon_sahne(t, cam, n=26):
    """eski gaz difuzyonu: cok uzun salonda art arda hantal kademe birimleri (zar kutulari), aralarinda kalin borular."""
    S = Sahne()
    ic_ortam(S, 0.95)
    S.fog = (0.018, 0.0, -100, 0.6)
    dz = 5.0
    Lz = n * dz + 20
    S.shadow_box = ((0, 2, -20), 30)
    S.add(BOX, TRS((0, -0.05, -Lz / 2 + 10), s=(30, 0.1, Lz)), TABAN)
    S.add(BOX, TRS((0, 9.0, -Lz / 2 + 10), s=(30, 0.2, Lz)), DUVAR)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 13, 4.5, -Lz / 2 + 10), s=(0.2, 9.0, Lz)), DUVAR)
    S.add(BOX, TRS((0, 4.5, -Lz + 10), s=(26, 9.0, 0.2)), DUVAR)
    for side in (-1, 1):
        x = side * 4.2
        for k in range(n):
            z = -k * dz
            S.add(BOX, TRS((x, 1.6, z), s=(3.0, 3.2, 3.2)), BIRIM)
            S.add(BOX, TRS((x, 3.3, z), s=(3.1, 0.2, 3.3)), BIRIM_K)
            S.add(CYL, TRS((x, 3.9, z), s=(0.9, 1.0, 0.9)), BIRIM_K)                      # kompresor kapagi
            S.add(CYL_LO, align((x, 2.4, z - 1.6), (x, 2.4, z - dz + 1.6), 0.45), BORU)   # birimden birime
            if k % 2 == 0:
                S.add(BOX, TRS((0, 8.88, z), s=(1.6, 0.04, 0.24)), Mat((0.9, 0.95, 1.0), 0.5, emi=(1.0, 1.05, 1.1), cast=False))
            if k % 4 == 0:
                S.light((0, 8.0, z), 12.0, (0.85, 0.9, 1.0), 1.4)
    for i in range(40):                                   # gaz birimden birime yavasca ilerler
        ph = (t * 0.03 + i / 40) % 1.0
        for side in (-1, 1):
            S.particle((side * 4.2, 2.4, 1.0 - ph * n * dz), 0.14, AMB_P + (0.55,), add=True)
    santral.human(S, TRS((0.2, 0, 2.0), ry(0.2)), col=(0.9, 0.9, 0.92), helmet=(0.95, 0.85, 0.2), walk=t * 1.5)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
lcam, gcam = ryk.lcam, ryk.gcam


def sh_k1(u, t):        # acilis: kesitli santrifuj, karisik gaz doner
    return ryk.kesit_sahne(t, u, lcam(u, (1.9, 2.4, 3.3), (1.7, 2.35, 3.0), (0, 1.9, 0), (0, 1.95, 0), 44, ap=0.1, near=0.02))


def sh_k1b(u, t):       # iki uranyum turu: kesit, yakin, ust kisim
    return ryk.kesit_sahne(t, u, lcam(u, (0.95, 3.0, 1.4), (0.88, 2.95, 1.28), (0, 2.6, 0), (0, 2.55, 0), 40, ap=0.15, near=0.02),
                           ayris=0.25 * sm(u / 2.0))


def sh_o1(u, t):        # %1: iki tur yan yana (oran izgarasi, amber tek kure one)
    p = ry(0.12 * t) @ ryk._GRID[ryk._ORDER[0]]
    return ryk.oran_sahne(t, gcam(u, 26, 21, -0.6, 0.25, 0.12, tgt=tuple(p)), 1.0, hl=0.6)


def sh_s1(u, t):        # ama ayriliyorlar: salon genis
    return ryk.salon_sahne(t, lcam(u, (9.5, 4.2, 6.5), (8.8, 4.0, 5.8), (0, 1.8, -3), (0, 1.8, -3), 50, ap=0.05, near=0.05), akis=0.6)


def sh_s2(u, t):        # NRC: salon, sira arasi alcak
    return ryk.salon_sahne(t, lcam(u, (-6.5, 1.2, -1.9), (-5.6, 1.3, -1.9), (4, 2.2, -1.6), (5, 2.2, -1.6), 48, ap=0.08, near=0.05))


def sh_c1(u, t):        # madenden cikan uranyum: cevher
    return ryk.cevher_sahne(t, lcam(u, (0.75, 0.42, 0.85), (0.62, 0.36, 0.72), (0, 0.03, 0), (0, 0.03, 0), 42, ap=0.3))


def sh_g1(u, t):        # %0,7 U-235: izgara, tek amber vurgulu
    p = ry(0.12 * t) @ ryk._GRID[ryk._ORDER[0]]
    return ryk.oran_sahne(t, gcam(u, 34, 29, 0.5, 0.25, -0.05, tgt=tuple(p * 0.6)), 1.0, hl=sm((t - Z["y07"] + 0.3) / 1.0))


def sh_g2(u, t):
    p = ry(0.12 * t) @ ryk._GRID[ryk._ORDER[0]]
    return ryk.oran_sahne(t, gcam(u, 30, 27, 1.2, 0.2, -0.1, tgt=tuple(p * 0.7)), 1.0, hl=1.0)


def sh_r1(u, t):        # yakit: peletler + cubuk
    return ryk.pelet_sahne(t, lcam(u, (0.16, 0.06, 0.2), (0.14, 0.05, 0.17), (0, 0.006, 0.04), (0.01, 0.006, 0.05), 40, ap=0.5), cubuk=True)


def sh_g3(u, t):        # %3-5: amber kureler artar (1 -> 6)
    n = 1.0 + 5.0 * sm((t - Z["y3"] + 0.1) / 1.4)
    return ryk.oran_sahne(t, gcam(u, 38, 33, -0.2, 0.3, 0.2), n, hl=0.5)


def sh_s3(u, t):        # uranyum gaz halinde: salon, boru hatlarinda gaz
    return ryk.salon_sahne(t, lcam(u, (-9.5, 5.0, -3.4), (-7.5, 5.0, -3.4), (0, 3.4, -3.6), (2, 3.4, -3.6), 50, ap=0.05, near=0.05), akis=1.0)


def sh_k2(u, t):        # santrifujde cok yuksek hizla doner
    return ryk.kesit_sahne(t, u, lcam(u, (1.3, 2.0, 2.2), (1.15, 2.0, 1.95), (0, 1.9, 0), (0, 1.95, 0), 44, ap=0.1, near=0.02))


def sh_k3(u, t):        # agir molekuller duvara
    return ryk.kesit_sahne(t, u, lcam(u, (0.85, 2.3, 1.3), (0.78, 2.25, 1.18), (0, 2.1, 0), (0, 2.05, 0), 40, ap=0.15, near=0.02),
                           ayris=sm((t - Z["agir"]) / 1.0), hafif=sm((t - Z["hafif"]) / 1.0))


def sh_k4(u, t):        # hafif olanlar merkezde: ustten
    return ryk.kesit_sahne(t, u, lcam(u, (0.28, 3.9, 0.42), (0.25, 3.85, 0.38), (0, 2.8, 0), (0, 2.8, 0), 40, ap=0.15, near=0.02),
                           ayris=1.0, hafif=sm((t - Z["hafif"]) / 1.0))


def sh_k5(u, t):        # tek makine yetmez: tek santrifuj, geri cekilen kamera
    return ryk.kesit_sahne(t, u, lcam(u, (1.4, 2.4, 2.4), (1.9, 2.6, 3.4), (0, 1.9, 0), (-0.3, 1.9, -1.0), 46, ap=0.06, near=0.02),
                           ayris=1.0, hafif=1.0)


def sh_q1(u, t):        # zenginlesen gaz ust kademeye (amber, saga)
    return kaskad_sahne(t, lcam(u, (-3.5, 5.6, 9.5), (-2.0, 5.4, 9.0), (-1.0, 3.4, 0), (0.0, 3.4, 0), 44, ap=0.05, near=0.05),
                        alt_akis=sm((t - Z["biraz2"] + 0.2) / 0.6))


def sh_q2(u, t):        # fakirlesen gaz alt kademeye (gri-mavi, sola): boru hatlari yakin
    return kaskad_sahne(t, lcam(u, (3.0, 4.6, 3.6), (2.2, 4.7, 3.4), (0.0, 4.4, 0), (-0.8, 4.4, 0), 44, ap=0.1, near=0.05))


def sh_u1(u, t):        # DOE: uzun kaskad sirasi
    return uzun_kaskad(t, lcam(u, (4.2, 4.2, 4.0), (3.6, 4.0, 2.6), (0, 2.0, -14), (0, 2.0, -16), 48, ap=0.04, near=0.05))


def sh_u2(u, t):        # 10-20 kademe: kademe isiklari sirayla yanar
    yan = 20.0 * sm((t - Z["on"] + 0.2) / 1.8)
    return uzun_kaskad(t, lcam(u, (-3.6, 2.2, 3.0), (-3.2, 2.3, 1.6), (0.4, 2.2, -16), (0.4, 2.2, -18), 46, ap=0.04, near=0.05),
                       n=20, yanan=yan)


def sh_d1(u, t):        # eski gaz difuzyonu: hantal birimler
    return difuzyon_sahne(t, lcam(u, (8.5, 6.5, 6.0), (7.5, 6.2, 4.0), (0, 2.0, -12), (0, 2.0, -15), 48, ap=0.04, near=0.1))


def sh_d2(u, t):        # bin ya da daha fazla: salon boyunca uzanan sonsuz sira
    return difuzyon_sahne(t, lcam(u, (0.0, 4.6, 6.0), (0.0, 4.4, 2.5), (0, 3.0, -60), (0, 3.0, -64), 44, ap=0.03, near=0.1), n=40)


def sh_p1(u, t):        # %1'lik fark -> yakit: peletler
    return ryk.pelet_sahne(t, lcam(u, (0.12, 0.09, 0.18), (0.1, 0.08, 0.16), (0.0, 0.005, 0.01), (-0.01, 0.005, 0.01), 40, ap=0.5))


def sh_s4(u, t):        # donen silindirlerde: salon, sira boyunca
    return ryk.salon_sahne(t, lcam(u, (6.0, 5.2, 4.5), (4.8, 5.0, 4.2), (-2, 3.4, -4), (-3, 3.4, -4), 48, ap=0.05, near=0.05), akis=1.0)


def sh_son1(u, t):
    return ryk.salon_sahne(t, lcam(u, (9.0, 3.6, -0.5), (8.2, 3.4, -0.8), (0, 2.0, -3.5), (0, 2.0, -3.5), 48, ap=0.05, near=0.05), isik=0.9)


def sh_son2(u, t):
    return ryk.pelet_sahne(t, lcam(u, (0.14, 0.08, -0.14), (0.12, 0.07, -0.12), (0, 0.005, 0), (0, 0.005, 0), 40, ap=0.5))


SHOTS = [(-1.0, sh_k1), (Z["iki"] - 0.1, sh_k1b), (Z["yalniz"] - 0.1, sh_o1), (Z["ama"] - 0.1, sh_s1),
         (Z["amerikan"] - 0.1, sh_s2), (Z["madenden"] - 0.1, sh_c1), (Z["y07"] - 0.1, sh_g1), (Z["u235"] - 0.1, sh_g2),
         (Z["yakit"] - 0.1, sh_r1), (Z["y3"] - 0.3, sh_g3), (Z["uranyum"] - 0.1, sh_s3), (Z["santrifuj"] - 0.1, sh_k2),
         (Z["agir"] - 0.1, sh_k3), (Z["hafif"] - 0.1, sh_k4), (Z["ama2"] - 0.1, sh_k5), (Z["biraz"] - 0.1, sh_q1),
         (Z["biraz2"] + 0.3, sh_q2), (Z["enerji"] - 0.1, sh_u1), (Z["on"] - 0.3, sh_u2), (Z["eski"] - 0.1, sh_d1),
         (Z["bin"] - 0.3, sh_d2), (Z["y1"] - 0.1, sh_p1), (Z["donen"] - 0.1, sh_s4), (END0 + 1.6, sh_son2)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def kutu_satir(img, t, a0, a1, rows, size, y0=420, x0=120, x1=960, r=0.25):
    k = win(t, a0, a1, r)
    koyu_kutu(img, x0, y0 - 70, x1, y0 - 70 + int(size * 1.18 * len(rows)) + 60, k)
    lines(img, rows, y0, k, size)


def yazilar(img, t):
    a = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 720, a)
    lines(img, [("AĞIRLIK FARKI", WHITE)], 400, a, 84)
    label(img, "YALNIZCA %1", 540, 515, a, 110, AMBER, F_XB)
    lines(img, [("AMA AYRILIYORLAR", CYAN)], 640, a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2), 72)
    kutu_satir(img, t, Z["amerikan"], Z["y07"] - 0.1, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC)", CYAN)], 56)
    k = win(t, Z["y07"] - 0.1, Z["yakit"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 600, k)
    label(img, "U-235", 540, 420, k, 70, WHITE, F_XB)
    label(img, "YALNIZCA %0,7", 540, 520, k, 84, AMBER, F_XB)
    k = win(t, Z["yakit"], Z["uranyum"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 600, k)
    label(img, "YAKIT İÇİN", 540, 420, k, 70, WHITE, F_XB)
    label(img, "%3-5", 540, 525, k, 100, AMBER, F_XB)
    kutu_satir(img, t, Z["uranyum"], Z["agir"] - 0.1, [("UF6 GAZI", WHITE), ("SANTRİFÜJDE DÖNER", CYAN)], 80)
    kutu_satir(img, t, Z["agir"], Z["hafif"] - 0.1, [("AĞIR: DUVARA", (170, 200, 240))], 90)
    kutu_satir(img, t, Z["hafif"], Z["ama2"] - 0.1, [("AĞIR: DUVARA", (170, 200, 240)), ("HAFİF: MERKEZE", AMBER)], 84)
    kutu_satir(img, t, Z["ama2"], Z["biraz"] - 0.1, [("TEK MAKİNE", WHITE), ("YETMEZ", AMBER)], 96)
    kutu_satir(img, t, Z["biraz"], Z["biraz2"] - 0.1, [("ZENGİNLEŞEN GAZ", AMBER), ("ÜST KADEMEYE", WHITE)], 76)
    kutu_satir(img, t, Z["biraz2"], Z["enerji"] - 0.1, [("ZENGİNLEŞEN: ÜSTE", AMBER), ("FAKİRLEŞEN: ALTA", (170, 200, 240))], 76)
    kutu_satir(img, t, Z["enerji"], Z["on"] - 0.1, [("ABD ENERJİ", CYAN), ("BAKANLIĞI (DOE)", CYAN)], 64)
    k = win(t, Z["on"] - 0.1, Z["eski"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 600, k)
    label(img, "SANTRİFÜJ", 540, 420, k, 70, WHITE, F_XB)
    label(img, "10-20 KADEME", 540, 525, k, 92, AMBER, F_XB)
    kutu_satir(img, t, Z["eski"], Z["bin"] - 0.1, [("ESKİ YÖNTEM:", WHITE), ("GAZ DİFÜZYONU", CYAN)], 80)
    k = win(t, Z["bin"] - 0.1, Z["y1"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 600, k)
    label(img, "GAZ DİFÜZYONU", 540, 420, k, 66, WHITE, F_XB)
    label(img, "1.000+ KADEME", 540, 525, k, 92, AMBER, F_XB)
    kutu_satir(img, t, Z["y1"], END0, [("%1 FARK", AMBER), ("YAKITA DÖNÜŞÜR", WHITE)], 96)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.2)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    for _ in range(2):
        koyu_kutu(img, 60, 380, 1020, 760, fade(t, END0 - 1.4, END0 + 1.8))
        koyu_kutu(img, 250, 1615, 830, 1705, fade(t, Z["devami"] - 0.1, Z["devami"] + 0.3))
    label(img, "KAYNAKLAR", 540, 430, fade(t, END0 + 0.1, END0 + 0.45), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Uranium Enrichment", "ABD Enerji Bakanlığı (DOE),", "Nuclear Fuel Cycle"]
    for i, r in enumerate(rows):
        label(img, r, 540, 520 + i * 56, fade(t, END0 + 0.2 + 0.08 * i, END0 + 0.55 + 0.08 * i), 36,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 4 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [86.2, 86.4, 86.6, 86.8, 87.2, 89.5, 89.7, 90.2, 92.1, 94.5, 95.3, 92.5, 81.2, 77.2, 76.5, 87.2, 88.9, 84.0, 79.5, 72.2, 63.3, 62.8, 66.2, 75.5, 77.3, 78.0, 76.4, 67.0, 62.3, 60.3, 62.3, 71.0, 80.9, 87.6, 94.3, 95.5, 99.8, 101.6, 101.8, 89.6, 89.7, 90.0, 90.2, 90.5, 90.8, 91.0, 91.4, 91.3, 88.8, 88.8, 88.6, 89.2, 89.5, 86.2, 86.4, 89.2, 101.7, 105.9, 106.9, 106.6, 107.8, 107.1, 101.6, 101.1, 95.1, 89.4, 78.4, 68.8, 64.3, 60.2, 58.9, 59.2, 59.1, 58.8, 57.9, 54.9, 55.6, 56.6, 53.8, 53.9, 54.0, 56.0, 63.8, 70.5, 80.4, 90.9, 95.1, 94.9, 95.3, 87.5, 79.2, 72.6, 63.7, 59.7, 55.1, 51.6]   # 2026-12-06 ham olcum (NORM=0 olc, analiz turu 1 sonrasi)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    ryk.rk.HEDEF = HEDEF
    return ryk.rk.esitle(img, t)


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
        print("HEDEF =", ryk.rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_santrifuj_3d", frame, NFRAMES, NAME)
