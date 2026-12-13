#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktor suyu dakikada kac litre temizlenir? (reaktor-suyu-dakikada-kac-litre-temizlenir.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-13 yerel Shorts gorevi (Bolum 5: reaktorun ici, kimyasal ve hacim kontrol
sistemi).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.2). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktor-suyu-dakikada-kac-litre-temizlenir.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynak (2026-12-13 acilip okundu): ABD NRC, Reactor Concepts Manual, bolum 4 "Pressurized Water Reactor Systems",
s. 4-21: "The chemical and volume control system (CVCS) is a major support system for the reactor coolant system.
Some of the functions of the system are to: Purify the reactor coolant system using filters and demineralizers, Add
and remove boron as necessary, and Maintain the level of the pressurizer at the desired setpoint. A small amount of
water (about 75 gpm) is continuously routed through the chemical and volume control system (called letdown). This
provides a continuous cleanup of the reactor coolant system which maintains the purity of the coolant and helps to
minimize the amount of radioactive material in the coolant. The reactor coolant pump seals prevent the leakage of
primary coolant to the containment atmosphere. The chemical and volume control system provides seal injection to keep
the seals cool and provide lubrication for the seals. This water has been cooled by the heat exchangers and cleaned by
the filters and demineralizers." s. 4-15: "(approximately 100,000 gallons per minute per pump)".
Hesap: 75 galon x 3,785 L = 283,9 L ~ 280 L/dk; 283,9 / 378.500 = 0,00075 (binde birden az).
Gorsel: koruma kabi ici (render_akumulator_3d birincil devre) + soguk bacaktan ayrilan ince ayirma hatti (akis);
kimyasal ve hacim kontrol odasi: isi degistirici, iki filtre, kesitli iyon degistirici (recine yatagi, kirlilik
taneleri tutulur), bor asidi tanki, yatay dolum pompasi; basinclandirici kesiti (render_basinc_kaynama_3d.sh_e2);
kesitli reaktor sogutma pompasi conta paketine temiz su. Logo/marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_kimyasal_hacim_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_basinc_kaynama_3d as rb
import render_akumulator_3d as ak
import birincil as bi
import santral
from altyazi_kelime import Altyazi

NAME = "reaktor-suyu-dakikada-kac-litre-temizlenir"
TOTAL = float(os.environ.get("TOTAL_SN", "48.75"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS, encoding="utf-8"))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if ak._tr(w["text"].rstrip(".,;:!?")) == ak._tr(txt):
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(her=zt("her"), amerikan=zt("Amerikan"), dakikada=zt("dakikada"), yetmis=zt("yetmiş"), iki=zt("iki"),
         bu=zt("Bu"), binde=zt("binde"), ayrilan=zt("Ayrılan"), once=zt("Önce"), sonra=zt("sonra"), iyon=zt("iyon"),
         boylece=zt("Böylece"), radyoaktif=zt("radyoaktif"), ayni=zt("Aynı"), bor=zt("bor"),
         basinc=zt("Basınçlandırıcıdaki"), temiz=zt("Temiz", 2), contalarina=zt("contalarına"), onlari=zt("Onları"),
         devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["yıkanır", "280", "binde", "kimyasal", "iyon", "radyoaktif", "bor", "seviyesini", "contalarına", "yağlar",
         "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("yetmiş", "beş"): "75", ("iki", "yüz", "seksen"): "280"}, son=END0)

kcam = rb.kcam
tcam = ak.tcam
pol = ak.pol


# ----------------------------------------------------------------- koruma kabi: ayirma (letdown) hatti
def letdown_yolu():
    g, b = bi.soguk_bacak(1)
    p0 = g[2]                                            # gecis bacagi dip noktasi
    a = math.atan2(p0[2], p0[0])
    return [p0 - np.array([0, 0.45, 0]), np.array([p0[0], bi.ZEMIN_Y + 0.6, p0[2]]),
            np.array([math.cos(a) * 19.2, bi.ZEMIN_Y + 0.6, math.sin(a) * 19.2]),
            np.array([math.cos(a) * 19.2, bi.ZEMIN_Y + 4.0, math.sin(a) * 19.2])]


def kabin3(t, cam, hiz=1.0, ld=1.0, poz=0.78):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.7, 0.5))
    S.sun_col = (0.9, 0.9, 0.95)
    S.amb, S.env = 0.34, 0.26
    S.exposure = poz
    S.shadow_box = ((0, 10, 0), 24.0)
    bi.kabin_ici_zemin(S)
    bi.birincil_devre(S, t=t * hiz)
    for k in range(4):
        ak.akumulator(S, k)
    ak.akis(S, t, hiz=hiz)
    Q0 = letdown_yolu()
    bi.boru(S, "letdown", Q0, 0.1, bi.CELIK, rr=0.6)
    bi.vana(S, TRS(tuple(Q0[1] * 0.5 + Q0[2] * 0.5 + np.array([0, 0.05, 0]))), s=0.8, teker=False, aktuator=True)
    if ld > 0:
        P = bi.yumusak_yol(Q0, 0.6)
        for i in range(18):
            s = (i / 18 + t * 0.5) % 1.0
            S.particle(tuple(bi.yol_noktasi(P, s) + np.array([0, 0.16, 0])), 0.12, (1.0, 0.75, 0.3, 0.95 * ld), kind=0, add=True)
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.2
        p = (math.cos(a) * 17.5, 33.0, math.sin(a) * 17.5)
        S.add(SPH, TRS(p, s=0.3), Mat((0.9, 0.9, 0.85), 0.5, emi=(3.0, 2.9, 2.6)))
        S.light(p, 30.0, (1.0, 0.97, 0.9), 0.9)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- kimyasal ve hacim kontrol odasi
TANK_BOYA = Mat(srgb((150, 156, 162)), 0.55, 0.35, pat="boya", scale=1.0)
BOR_BOYA = Mat(srgb((196, 186, 150)), 0.6, 0.15, pat="boya", scale=1.0)
RECINE = Mat(srgb((176, 140, 92)), 0.95, 0.0, pat="beton", scale=4.0)
DEM_PROF = [(0.0, -0.55)] + [(1.0 * math.sin(a), -0.55 * math.cos(a)) for a in np.linspace(0.2, math.pi / 2, 8)] + \
           [(1.0, 3.6)] + [(1.0 * math.cos(a), 3.6 + 0.55 * math.sin(a)) for a in np.linspace(0.0, math.pi / 2 - 0.2, 8)] + [(0.0, 4.15)]
HX = (-5.0, 2.0, 0.0)          # isi degistirici merkezi
FL = [(-0.8, 0.0, -1.0), (-0.8, 0.0, 1.0)]
DM = [(2.6, 0.0, 1.4), (2.6, 0.0, -1.4)]          # DM[0] kesitli, kameraya yakin
BAT = (7.0, 0.0, -4.0)         # bor asidi tanki
CP = (6.5, 0.0, 4.6)           # dolum pompasi kaidesi (kesitli iyon degistiricinin onunu kapatmasin)


def yol_cvcs():
    return [(-9.6, 4.6, 0.0), (-7.4, 4.6, 0.0), (-7.4, 2.0, 0.0), (-2.6, 2.0, 0.0), (-2.0, 2.0, 0.0), (-2.0, 2.4, -1.0),
            (-0.8, 2.4, -1.0), (-0.8, 2.4, 1.0), (1.2, 2.4, 1.0), (1.2, 4.8, 1.0), (2.6, 4.8, 1.4), (2.6, 4.8, -1.4),
            (4.6, 4.8, -1.4), (4.6, 1.05, -1.4), (4.6, 1.05, 6.4), (10.2, 1.05, 6.4), (10.2, 1.05, 4.6), (9.6, 1.05, 4.6)]


def cvcs_odasi(t, cam, kirli=1.0, kesit=1.0, poz=0.8, bor_akis=0.0):
    S = Sahne()
    ak.oda(S, poz, w=44, d=44, h=12.0)
    # isi degistirici: yatay govde, eyerler, nozullar
    S.add(CYL, TRS(HX, rz(math.pi / 2), (0.9, 4.6, 0.9)), TANK_BOYA)
    for x in (-1.6, 1.6):
        S.add(SPH, TRS((HX[0] + x * 1.45, HX[1], HX[2]), s=(0.25, 0.9, 0.9)), TANK_BOYA)
        S.add(BOX, TRS((HX[0] + x, 0.6, 0.0), s=(0.3, 1.2, 1.4)), bi.CELIK)
    for x in (-1.2, 1.2):
        S.add(CYL, TRS((HX[0] + x, HX[1] + 1.05, 0.0), s=(0.18, 0.4, 0.18)), bi.CELIK)
    # filtreler
    for p in FL:
        S.add(CYL, TRS((p[0], 1.3, p[2]), s=(0.38, 2.0, 0.38)), TANK_BOYA)
        S.add(CYL, TRS((p[0], 2.35, p[2]), s=(0.45, 0.12, 0.45)), bi.CELIK)
        for k in range(6):
            a = k * math.pi / 3
            S.add(CYL_LO, TRS((p[0] + math.cos(a) * 0.43, 2.45, p[2] + math.sin(a) * 0.43), s=(0.04, 0.1, 0.04)), bi.CELIK)
    # iyon degistiriciler: biri kesitli (recine yatagi gorunur)
    for i, p in enumerate(DM):
        T = TRS((p[0], 0.85, p[2]))
        if i == 0 and kesit > 0:                    # kesit: acik yuz (+x,+z) kameraya doner
            S.add(("dm_kesit", lambda: bi.m_kabuk(DEM_PROF, 0.07, 0.75 * math.pi, 1.75 * math.pi, 48)), T, TANK_BOYA)
            S.add(("dm_recine", lambda: bi.m_kabuk([(0.92, 0.2), (0.92, 2.9)], 0.9, 0.75 * math.pi, 1.75 * math.pi, 40)), T, RECINE)
        else:
            S.add(("dm_govde", lambda: m_lathe(DEM_PROF, 48)), T, TANK_BOYA)
        for b in range(3):
            aa = b * 2 * math.pi / 3 + 0.5
            S.add(BOX, TRS((p[0] + math.cos(aa) * 0.75, 0.35, p[2] + math.sin(aa) * 0.75), s=(0.18, 0.7, 0.18)), bi.CELIK)
    # bor asidi tanki
    S.add(CYL, TRS((BAT[0], 2.6, BAT[2]), s=(1.5, 5.2, 1.5)), BOR_BOYA)
    S.add(SPH, TRS((BAT[0], 5.2, BAT[2]), s=(1.5, 0.35, 1.5)), BOR_BOYA)
    bi.boru(S, "bat_cikis", [(BAT[0], 0.5, BAT[2] + 1.5), (BAT[0], 0.5, -1.0), (10.8, 0.5, -1.0), (10.8, 1.05, 4.6), (9.6, 1.05, 4.6)], 0.14, bi.CELIK, rr=0.5)
    # dolum pompasi
    ak.yatay_pompa(S, TRS(CP), t, calisiyor=True)
    bi.boru(S, "cvcs_ana", yol_cvcs(), 0.16, bi.CELIK, rr=0.5)
    bi.boru(S, "cvcs_donus", [(CP[0] + 1.7, 3.6, CP[2]), (CP[0] + 1.7, 6.5, CP[2]), (-9.6, 6.5, CP[2])], 0.16, bi.CELIK, rr=0.6)
    # akis: kirli (amber) su iyon degistiriciye kadar, sonra temiz (camgobegi)
    P = bi.yumusak_yol([np.array(p, float) for p in yol_cvcs()], 0.5)
    n = 60
    for i in range(n):
        s = (i / n + t * 0.12) % 1.0
        q = bi.yol_noktasi(P, s)
        kir = kirli if s < 0.62 else 0.0
        col = (1.0, 0.7, 0.3) if kir > 0.5 else (0.45, 0.9, 1.0)
        S.particle(tuple(q + np.array([0, 0.2, 0])), 0.1, (*col, 0.95), kind=0, add=True)
    if kesit > 0:                                   # recinenin kesit yuzlerinde tutulan taneler + suzulen su
        rng = np.random.default_rng(5)
        p = DM[0]
        for i in range(90):
            a = (0.75 * math.pi - 0.03) if i % 2 == 0 else (1.75 * math.pi + 0.03)
            r = rng.uniform(0.12, 0.88)
            y = 0.85 + rng.uniform(1.4, 2.85)
            S.particle((p[0] + math.cos(a) * r, y, p[2] + math.sin(a) * r), 0.05, (1.0, 0.6, 0.2, 0.95 * kirli), kind=0, add=True)
        for i in range(50):
            a = rng.uniform(-0.25 * math.pi, 0.75 * math.pi)
            r = rng.uniform(0.1, 0.8)
            y = 0.85 + 3.6 - ((rng.uniform() + t * 0.4) % 1.0) * 3.3
            S.particle((p[0] + math.cos(a) * r, y, p[2] + math.sin(a) * r), 0.04, (0.55, 0.9, 1.0, 0.8), kind=0, add=True)
    if bor_akis > 0:
        Pb = bi.yumusak_yol([np.array(x, float) for x in [(BAT[0], 0.5, BAT[2] + 1.5), (BAT[0], 0.5, -1.0), (10.8, 0.5, -1.0), (10.8, 1.05, 4.6), (9.6, 1.05, 4.6)]], 0.5)
        for i in range(16):
            s = (i / 16 + t * 0.5) % 1.0
            S.particle(tuple(bi.yol_noktasi(Pb, s) + np.array([0, 0.2, 0])), 0.1, (1.0, 0.95, 0.6, 0.95 * bor_akis), kind=0, add=True)
    santral.human(S, TRS((-3.0, 0.0, 4.5), ry(0.6)), col=srgb((60, 90, 140)))
    return ciz(S, cam, t)


def conta_sahne(t, cam, poz=0.8):
    """kesitli reaktor sogutma pompasi: conta paketine temiz su (conta enjeksiyonu)."""
    S = Sahne()
    ak.oda(S, poz)
    T = TRS((0.0, 1.6, 0.0))
    k = clamp01((t - Z["contalarina"] + 0.3) / 0.6)
    bi.pompa(S, T, t=t, hiz=1.0, kesit=1.0, conta_hl=0.6 * k)
    S.add(CYL, TRS((0.0, 0.08, 0.0), s=(0.9, 0.16, 0.9)), bi.CELIK)
    Q0 = [(4.5, 2.95, 0.0), (1.2, 2.95, 0.0), (0.45, 2.95, 0.0)]
    bi.boru(S, "conta_enj", Q0, 0.06, bi.CELIK, rr=0.3)
    P = bi.yumusak_yol([np.array(p, float) for p in Q0], 0.3)
    for i in range(14):
        s = (i / 14 + t * 0.6) % 1.0
        S.particle(tuple(bi.yol_noktasi(P, s) + np.array([0, 0.09, 0])), 0.06, (0.45, 0.9, 1.0, 0.95), kind=0, add=True)
    rng = np.random.default_rng(9)
    for i in range(40):                              # conta cevresinde donen temiz su
        a = rng.uniform(0, 2 * math.pi) + t * 3.0
        y = 1.6 + 1.1 + rng.uniform(0, 0.66)
        S.particle((math.cos(a) * 0.5, y, math.sin(a) * 0.5), 0.035, (0.55, 0.92, 1.0, 0.85 * k), kind=0, add=True)
    santral.human(S, TRS((-2.6, 0.0, 2.2), ry(0.5)), col=srgb((60, 90, 140)))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: kabin ici genis, ayirma hattinda akis
    return kabin3(t, kcam(u, (4.0, 36.0, 17.0), (5.5, 35.0, 16.0), (-1.0, 6.0, -1.0), (-1.0, 6.0, -1.0), 56))


def sh_a2(u, t):        # yikanir: kesitli iyon degistirici
    p = DM[0]
    return cvcs_odasi(t, tcam(u, (p[0] + 5.0, 6.8, p[2] + 6.5), (p[0] + 4.5, 6.5, p[2] + 5.9), (p[0], 2.6, p[2]), (p[0], 2.6, p[2]), 46))


def sh_n1(u, t):        # NRC: kabin, ust aci
    return kabin3(t, kcam(u, (0.0, 37.0, -17.5), (1.4, 36.4, -17.0), (0.0, 6.0, 1.0), (0.0, 6.0, 1.0), 56))


def sh_l1(u, t):        # dakikada ~75 galon ana devreden ayrilir: ayirma hatti yakin
    Q0 = letdown_yolu()                              # 1. analiz duzeltmesi: ayrilma noktasi (gecis bacagi) kadrajda
    g = Q0[0] * 0.5 + Q0[1] * 0.5 + np.array([0, 0.8, 0])
    return kabin3(t, kcam(u, pol(2.03, 17.2, 14.0), pol(2.08, 17.0, 13.4), tuple(g), tuple(g), 46))


def sh_l2(u, t):        # yani ~280 litre: kontrol odasi genis
    return cvcs_odasi(t, tcam(u, (12.0, 9.0, 14.0), (11.0, 8.5, 13.0), (0.5, 2.0, 0.0), (0.5, 2.0, 0.0), 54))


def sh_p1(u, t):        # tek bir sogutma pompasi: kabin, pompa
    c = np.array(bi._r(bi.DONGU_A[1] + bi.PMP_DA, bi.PMP_D, bi.PMP_Y))
    a = bi.DONGU_A[1] + bi.PMP_DA
    return kabin3(t, kcam(u, pol(a + 0.5, 17.2, 12.0), pol(a + 0.45, 17.0, 11.6), tuple(c + (0, 1.0, 0)), tuple(c + (0, 1.0, 0)), 50))


def sh_p2(u, t):        # binde birinden az: genis, ince ayirma hatti
    return kabin3(t, kcam(u, pol(1.9, 16.5, 27.0), pol(1.8, 16.0, 26.0), (0.0, 4.0, 0.0), (0.0, 4.0, 0.0), 56))


def sh_c1(u, t):        # kimyasal ve hacim kontrol sistemi: oda genis
    return cvcs_odasi(t, tcam(u, (-7.5, 8.5, 14.0), (-6.8, 8.0, 13.2), (1.0, 2.0, 0.0), (1.0, 2.0, 0.0), 54))


def sh_c2(u, t):        # once sogutulur: isi degistirici
    return cvcs_odasi(t, tcam(u, (HX[0] - 3.0, 5.4, 9.5), (HX[0] - 2.5, 5.1, 8.8), HX, HX, 46))


def sh_c3(u, t):        # filtreler
    return cvcs_odasi(t, tcam(u, (-3.6, 4.0, 5.6), (-3.2, 3.8, 5.0), (-0.8, 1.6, 0.0), (-0.8, 1.6, 0.0), 46))


def sh_c4(u, t):        # iyon degistiriciler: kesit yakin, taneler tutulur
    p = DM[0]
    return cvcs_odasi(t, tcam(u, (p[0] + 4.6, 4.6, p[2] + 5.0), (p[0] + 4.2, 4.4, p[2] + 4.6), (p[0], 2.8, p[2]), (p[0], 2.8, p[2]), 44))


def sh_c5(u, t):        # su temiz kalir: oda genis, temiz akis
    return cvcs_odasi(t, tcam(u, (8.0, 6.0, 12.0), (7.2, 5.6, 11.2), (1.0, 2.2, 0.0), (1.0, 2.2, 0.0), 50))


def sh_c6(u, t):        # radyoaktif madde en aza iner: kesit, genis
    p = DM[0]
    return cvcs_odasi(t, tcam(u, (p[0] + 6.5, 5.0, p[2] + 7.0), (p[0] + 6.0, 4.8, p[2] + 6.4), (p[0], 2.4, p[2]), (p[0], 2.4, p[2]), 46))


def sh_b1(u, t):        # ayni sistem bor ekler: bor asidi tanki ve dolum pompasi
    return cvcs_odasi(t, tcam(u, (14.0, 6.0, 4.0), (13.2, 5.6, 3.6), (6.5, 2.5, -0.5), (6.5, 2.5, -0.5), 50), bor_akis=1.0)


def sh_b2(u, t):        # bor: tank yakin
    return cvcs_odasi(t, tcam(u, (11.0, 3.2, 1.5), (10.6, 3.1, 1.2), (7.2, 2.2, -2.0), (7.2, 2.0, -2.0), 46), bor_akis=1.0)


def sh_z1(u, t):        # basinclandiricidaki su seviyesi: kesit
    return rb.sh_e2(u, t)


def sh_d1(u, t):        # temiz suyun bir kismi: dolum pompasi
    return cvcs_odasi(t, tcam(u, (CP[0] - 5.0, 3.6, CP[2] + 5.0), (CP[0] - 4.6, 3.4, CP[2] + 4.5), (CP[0], 1.3, CP[2]), (CP[0], 1.3, CP[2]), 46))


def sh_s1(u, t):        # pompa contalarina: kesitli pompa, conta paketi
    return conta_sahne(t, tcam(u, (3.0, 4.2, 7.5), (2.6, 4.0, 6.8), (0.3, 3.0, 0.0), (0.3, 3.0, 0.0), 46))


def sh_s2(u, t):        # sogutur ve yaglar: conta yakin
    return conta_sahne(t, tcam(u, (-2.4, 3.6, 5.0), (-2.1, 3.5, 4.5), (0.0, 2.9, 0.0), (0.0, 2.9, 0.0), 44))


def sh_son(u, t):
    return kabin3(t, kcam(u, (4.0, 36.0, 17.0), (4.4, 35.6, 16.6), (-1.0, 6.0, -1.0), (-1.0, 6.0, -1.0), 56, dur=4.5))


SHOTS = [(-1.0, sh_a1), (Z["her"] - 0.1, sh_a2), (Z["amerikan"] - 0.1, sh_n1), (Z["dakikada"] - 0.4, sh_l1),
         (Z["iki"] - 1.0, sh_l2), (Z["bu"] - 0.1, sh_p1), (Z["binde"] - 0.3, sh_p2), (Z["ayrilan"] - 0.1, sh_c1),
         (Z["once"] - 0.1, sh_c2), (Z["sonra"] - 0.1, sh_c3), (Z["iyon"] - 0.1, sh_c4), (Z["boylece"] - 0.1, sh_c5),
         (Z["radyoaktif"] - 0.3, sh_c6), (Z["ayni"] - 0.1, sh_b1), (Z["bor"] - 0.1, sh_b2), (Z["basinc"] - 0.1, sh_z1),
         (Z["temiz"] - 0.1, sh_d1), (Z["contalarina"] - 0.5, sh_s1), (Z["onlari"] - 0.1, sh_s2), (END0, sh_son)]

# ----------------------------------------------------------------- 2D
kk = rb.koyu_kutu


def yazilar(img, t):
    k0 = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    kk(img, 60, 330, 1020, 640, k0)
    lines(img, [("REAKTÖR SUYU", WHITE), ("HER DAKİKA YIKANIR", AMBER)], 400, k0, 80)
    k1 = win(t, Z["amerikan"], Z["dakikada"] - 0.4, 0.3)
    kk(img, 60, 330, 1020, 640, k1)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC) EL KİTABI", CYAN)], 400, k1, 54)
    k2 = win(t, Z["dakikada"] - 0.3, Z["bu"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 700, k2)
    lines(img, [("DAKİKADA", WHITE), ("≈ 75 galon", WHITE)], 390, k2, 72)
    lines(img, [("≈ 280 LİTRE", AMBER)], 610, k2 * fade(t, Z["iki"] - 0.1, Z["iki"] + 0.2), 80)
    k3 = win(t, Z["bu"], Z["ayrilan"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 700, k3)
    lines(img, [("1 SOĞUTMA POMPASI:", WHITE), ("≈ 380.000 L/dk", WHITE)], 390, k3, 66)
    lines(img, [("TEMİZLENEN: BİNDE BİRDEN AZ", CYAN)], 620, k3 * fade(t, Z["binde"] - 0.1, Z["binde"] + 0.2), 52)
    k4 = win(t, Z["ayrilan"], Z["once"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k4)
    lines(img, [("KİMYASAL VE HACİM", CYAN), ("KONTROL SİSTEMİ", CYAN)], 400, k4, 70)
    k5 = win(t, Z["once"], Z["boylece"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 700, k5)
    rows = [("1 · SOĞUTULUR", WHITE), ("2 · FİLTRELER", WHITE), ("3 · İYON DEĞİŞTİRİCİLER", AMBER)]
    tr = [Z["once"], Z["sonra"], Z["iyon"]]
    for i, (txt, col) in enumerate(rows):
        label(img, txt, 540, 420 + i * 100, k5 * fade(t, tr[i] - 0.1, tr[i] + 0.2), 60, col, F_B, 960)
    k6 = win(t, Z["boylece"], Z["ayni"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k6)
    lines(img, [("SU TEMİZ KALIR", WHITE)], 400, k6, 76)
    lines(img, [("RADYOAKTİF MADDE EN AZA İNER", AMBER)], 540, k6 * fade(t, Z["radyoaktif"] - 0.1, Z["radyoaktif"] + 0.2), 48)
    k7 = win(t, Z["ayni"], Z["temiz"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k7)
    lines(img, [("BOR EKLER YA DA ÇIKARIR", WHITE)], 400, k7, 62)
    lines(img, [("BASINÇLANDIRICI SEVİYESİ", CYAN)], 540, k7 * fade(t, Z["basinc"] - 0.1, Z["basinc"] + 0.2), 56)
    k8 = win(t, Z["temiz"], END0, 0.3)
    kk(img, 60, 330, 1020, 640, k8)
    lines(img, [("POMPA CONTALARINA", WHITE)], 400, k8, 72)
    lines(img, [("SOĞUTUR VE YAĞLAR", AMBER)], 540, k8 * fade(t, Z["onlari"] - 0.1, Z["onlari"] + 0.2), 64)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC):", "Reactor Concepts Manual,", "Pressurized Water Reactor Systems"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 5 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [134.1, 133.9, 130.4, 122.1, 107.1, 100.5, 99.3, 101.0, 101.2, 100.6, 108.4, 118.5, 118.5, 118.4, 118.4, 118.3, 118.3, 118.2, 118.2, 130.9, 131.1, 131.2, 131.3, 131.5, 131.4, 119.8, 120.0, 120.0, 119.9, 119.8, 119.7, 119.7, 119.6, 110.8, 97.2, 95.9, 95.6, 101.5, 115.7, 123.5, 125.2, 125.6, 125.2, 124.5, 124.5, 124.5, 124.5, 124.5, 124.5, 117.9, 112.6, 113.7, 118.9, 113.1, 99.2, 92.7, 92.0, 91.9, 104.8, 114.4, 114.0, 113.5, 108.3, 108.2, 108.1, 107.8, 107.4, 118.6, 119.9, 119.8, 117.5, 114.1, 106.9, 100.1, 87.8, 82.4, 77.3, 72.5, 69.8, 74.5, 84.9, 90.6, 87.5, 87.8, 87.6, 83.1, 78.2, 81.7, 86.6, 98.7, 112.5, 115.6, 109.9, 104.3, 95.5, 86.6, 78.6]   # 2026-12-13 ham olcum (NORM=0 olc)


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
        cli("render_kimyasal_hacim_3d", frame, NFRAMES, NAME)
