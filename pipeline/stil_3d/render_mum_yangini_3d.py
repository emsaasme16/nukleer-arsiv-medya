#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer santralde yangini mum mu cikardi? (nukleer-santralde-yangini-mum-mu-cikardi.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Fire Protection for Nuclear Power Plants"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-fire-protection-for-nuclear-power-plants
Sahneler ve kisiler temsili.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_mum_yangini_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz
from santral import m_chamfer_box
import bardak as B
import acil as AC
import render_santral_80_yil_3d as s8
import render_duman_dedektoru_3d as dd
import render_sogutma_kulesi_3d as sk
L, ko, op = s8.L, s8.ko, s8.op
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)

NAME = "nukleer-santralde-yangini-mum-mu-cikardi"
K = Kisa(NAME,
         vurgu=["mum", "kablo", "1975,", "kaçağı", "yalıtıma", "7", "628'i", "izleyemedi.", "acil", "kökten", "dedektörler", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Fire Protection notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), yil=zt("Yıl"), bro=zt("Browns"), isc=zt("İşçiler"), mum=zt("mum", 2), hava=zt("Hava", 2), yan=zt("Yangın"), etk=zt("Etkilenen"), n628=zt("628'i"),
         ope=zt("Operatörler"), rea=zt("Reaktörü"), acil=zt("acil"), bu=zt("Bu", 2), bug=zt("Bugün"), ded=zt("dedektörler"), yed=zt("yedek"))
YES = (126, 232, 110)
KIR = (255, 96, 78)
H = math.pi / 2
KBL = [Mat(srgb(c), 0.75, 0.0) for c in ((34, 36, 42), (150, 48, 40), (44, 84, 140), (196, 150, 44), (58, 112, 74), (92, 96, 104))]
YANIK = [Mat(srgb(c), 0.98, 0.0, pat="toprak", scale=3.0) for c in ((22, 20, 20), (30, 26, 24), (38, 32, 28))]
KOPUK = Mat(srgb((206, 176, 112)), 0.98, 0.0, pat="toprak", scale=2.0)
TAVA = Mat(srgb((150, 156, 164)), 0.6, 0.5)
MUM = Mat(srgb((214, 206, 184)), 0.6)


def alev(S, p, t, boy=0.30, egim=0.0, guc=1.0, n=26, isik=True, koyu=0.0):
    """mum/kablo alevi: yukseldikce +x yonune egilen isikli damlaciklar."""
    rng = np.random.default_rng(int(abs(p[0]) * 97 + abs(p[2]) * 31) % 9973)
    tit = 0.05 * math.sin(t * 13 + p[0] * 5) + 0.03 * math.sin(t * 21)
    for i in range(n):
        f = (rng.uniform() + t * rng.uniform(1.3, 2.0)) % 1.0
        x = egim * boy * f ** 1.4 + tit * boy * f + rng.uniform(-0.09, 0.09) * boy * (1 - f)
        z = rng.uniform(-0.09, 0.09) * boy * (1 - f)
        c = (1.0, (0.78 - 0.42 * f) * (1 - 0.32 * koyu), (0.30 - 0.22 * f) * (1 - 0.6 * koyu))
        S.particle((p[0] + x, p[1] + boy * (0.10 + 0.95 * f) * (1 - 0.35 * abs(egim) * f), p[2] + z), boy * (0.36 - 0.24 * f), (*c, 0.42 * guc * (1 - 0.35 * koyu) * (1 - 0.75 * f)), add=True)
    if isik:
        S.light((p[0] + 0.3 * egim * boy, p[1] + 0.6 * boy, p[2] + 0.15), 3.2, (1.0, 0.60, 0.26), 0.9 * guc * (1 + 0.10 * math.sin(t * 11)))


def duman(S, p, t, n=22, R=0.5, a=0.20, yuk=2.6):
    rng = np.random.default_rng(7)
    for i in range(n):
        f = (rng.uniform() + t * 0.22) % 1.0
        S.particle((p[0] + rng.uniform(-0.4, 0.4) + 0.4 * f * math.sin(i + t * 0.4), p[1] + yuk * f, p[2] + rng.uniform(-0.3, 0.3)), R * (0.4 + f), (0.16, 0.15, 0.15, a * math.sin(math.pi * min(1, f * 1.1 + 0.02))), kind=1, seed=i * 0.7, rot=i)


def mumluk(S, T, t, egim=0.0, guc=1.0, boy=0.30):
    S.add(("mu_mum", lambda: m_lathe([(0, 0), (0.085, 0), (0.085, 0.52), (0.075, 0.56), (0.05, 0.545), (0, 0.54)], 48)), T, MUM)
    for i in range(5):
        a = i * 1.3
        S.add(SPH, T @ TRS((0.083 * math.cos(a), 0.50 - 0.07 * (i % 3), 0.083 * math.sin(a)), s=(0.016, 0.05, 0.016)), MUM)
    p = (T @ np.array([0, 0.60, 0, 1.0]))[:3]
    S.add(CYL_LO, T @ TRS((0, 0.575, 0), s=(0.007, 0.07, 0.007)), Mat(srgb((30, 26, 24)), 0.95))
    if guc > 0.02:
        alev(S, tuple(p), t, boy, egim, guc)


TEN = Mat(srgb((196, 154, 124)), 0.75)


def mum_eli(S, mum, omuz, kol=True):
    """mumu kavrayan el (avuc, dort parmak, basparmak); kol=True ise omuza dogru mavi kollu onkol da cizilir."""
    c = np.array([mum[0], mum[1] + 0.17, mum[2]], float)
    d = np.array(omuz, float) - c
    a0 = math.atan2(d[2], d[0])
    yon = np.array([math.cos(a0), 0.0, math.sin(a0)])
    S.add(SPH, TRS(tuple(c + yon * 0.118), ry(-a0), (0.036, 0.088, 0.062)), TEN)
    def parmak(ad, dy, r0, uz, kal):
        yol = [c + np.array([0.104 * math.cos(a0 + r0 + uz * k), dy, 0.104 * math.sin(a0 + r0 + uz * k)]) for k in np.linspace(0, 1, 14)]
        S.add(("mu_pr_%s_%.2f_%.2f_%.2f" % (ad, a0, c[0], c[2]), lambda yol=yol: m_tube(np.array(yol), kal, 12)), np.eye(4), TEN)
        S.add(SPH, TRS(tuple(yol[-1]), s=kal), TEN)
    for i in range(4):
        parmak("p%d" % i, -0.063 + 0.042 * i, 0.25, 1.75 - 0.10 * abs(i - 1.5), 0.021)
    parmak("b", 0.045, -0.25, -1.15, 0.024)
    bilek = c + yon * 0.150 + np.array([0, -0.03, 0])
    S.add(SPH, TRS(tuple(bilek), s=0.050), TEN)
    if kol:
        y = np.array(omuz, float) - bilek
        y /= np.linalg.norm(y)
        S.add(CYL, doz.align(bilek, bilek + y * 0.10, 0.040), TEN)
        S.add(CYL, doz.align(bilek + y * 0.09, bilek + y * 1.6, 0.056), Mat(srgb((70, 98, 128)), 0.92, pat="kagit", scale=5.0))
    return bilek


def galeri(S, yanik=0.0, vurgu=0.0, t=0.0, sargi=0.0):
    """kablo tavalari x boyunca, x=1,3'teki beton duvarin deliginden gecer. yanik: 0..1 duvardan sola kararma."""
    for y, h in ((-0.55, 1.5), (3.15, 2.1)):
        S.add(BOX, TRS((1.65, y, -0.9), s=(0.7, h, 9.0)), ko.DUV)
    S.add(BOX, TRS((1.65, 1.15, -3.6), s=(0.7, 1.95, 3.9)), ko.DUV)
    S.add(BOX, TRS((1.65, 1.15, 1.9), s=(0.7, 1.95, 3.3)), ko.DUV)
    S.add(BOX, TRS((1.62, 1.15, -0.7), s=(0.56, 1.95, 1.95)), KOPUK if yanik < 0.3 else KOPUK.but(col=tuple(c * (1 - 0.8 * yanik) for c in KOPUK.col)))
    for j, y in enumerate((0.42, 1.02, 1.62)):
        for z in (-1.45, 0.05):
            S.add(BOX, TRS((-3.0, y, z), s=(12, 0.13, 0.05)), TAVA)
        for i in range(12):
            S.add(BOX, TRS((1.0 - 0.8 * i, y - 0.03, -0.7), s=(0.05, 0.04, 1.5)), TAVA)
        for i in range(11):
            pts = [(x, y + 0.05 + 0.02 * math.sin(x * 1.7 + i), -1.36 + i * 0.132 + 0.014 * math.sin(x * 1.1 + i * 2)) for x in np.linspace(-9, 1.5, 44)]
            k = (i * 5 + j) % 6
            xs = 1.5 - 6.5 * yanik * (0.75 + 0.25 * math.sin(i * 2.3 + j))      # bu x'ten saga yanik
            m = KBL[k]
            if vurgu > 0 and (i * 3 + j) % 5 < 2:
                m = Mat(srgb((236, 150, 40)), 0.6, emi=(0.55 * vurgu, 0.25 * vurgu, 0.03))
            S.add(("mu_kb%d_%d" % (j, i), lambda pts=pts: m_tube(np.array(pts), 0.052, 10)), np.eye(4), m)
            if yanik > 0.02 and not (vurgu > 0 and (i * 3 + j) % 5 < 2):
                kx = round(xs, 1)
                q = [(x, y + 0.05 + 0.02 * math.sin(x * 1.7 + i) + 0.006 * math.sin(x * 23 + i), -1.36 + i * 0.132 + 0.014 * math.sin(x * 1.1 + i * 2)) for x in np.linspace(kx, 1.5, 40)]
                S.add(("mu_yk%d_%d_%.1f" % (j, i, kx), lambda q=q: m_tube(np.array(q), 0.060, 10)), np.eye(4), YANIK[(i + j) % 3])
        if sargi > 0:
            S.add(("mu_sar", lambda: m_chamfer_box(5.2, 0.44, 1.72, 0.06)), TRS((-1.35 - 5.2 * (1 - sargi), y + 0.05, -0.7)), Mat(srgb((196, 190, 172)), 0.95, 0.0, pat="kagit", scale=3.0))
            for q in range(6):
                S.add(BOX, TRS((-3.7 + 0.94 * q - 5.2 * (1 - sargi), y + 0.05, -0.7), s=(0.07, 0.47, 1.75)), TAVA)


def gal(u, t, e0, e1, g0, g1=None, fov=46, dur=3.0, poz=0.80, yanik=0.0, vurgu=0.0, isci=False, mum=None, egim=0.0, ates=0, dum=0.0, sargi=0.0, onarim=False):
    S = ko.hol(((-0.8, 0.8, 0), 5.0), poz)
    S.bloom = 0.35
    galeri(S, yanik, vurgu, t, sargi)
    if mum is not None:
        mumluk(S, TRS(mum), t, egim)
        if not isci:
            mum_eli(S, mum, (mum[0] - 0.55, mum[1] - 0.75, mum[2] + 1.25))
    if isci:
        T = TRS((-0.25, -1.2, 1.42), ry(2.35), 1.12)
        bilek = mum_eli(S, mum, (T @ np.array([0.172, 1.415, 0.0, 1.0]))[:3], kol=False)
        el = np.linalg.inv(T) @ np.append(bilek, 1.0)
        doz.insan(S, T, ust=srgb((70, 98, 128)), alt=srgb((52, 60, 78)), uzun_kol=True, eller=((-0.20, 0.95, 0.12), tuple(el[:3])))
    if onarim:
        for i, (x, yaw, c) in enumerate(((-1.0, 2.7, (214, 128, 40)), (-2.6, 2.9, (70, 98, 128)))):
            doz.insan(S, TRS((x, -1.2, 1.35), ry(yaw), 1.12), ust=srgb(c), alt=srgb((52, 60, 78)), uzun_kol=True,
                      eller=((-0.12, 1.42 + 0.04 * math.sin(t * 5 + i), 0.52), (0.12, 1.48 + 0.04 * math.cos(t * 4 + i), 0.52)))
        S.light((-1.6, 1.8, 1.0), 3.0, (1.0, 0.95, 0.8), 0.9)
    for i in range(ates):
        k = clamp01(ates_k(u) * ates - i)
        if k > 0.02:
            alev(S, (1.15 - 0.42 * i, 0.50 + 0.60 * (i % 3), -0.05 - 0.42 * ((i * 2) % 3)), t + i, 1.05 * k, -0.15, 0.9, n=34, isik=i % 2 == 0, koyu=1.0)
    if dum > 0:
        duman(S, (0.4, 1.7, -0.5), t, a=0.22 * dum)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def ates_k(u): return clamp01(0.25 + 0.75 * u / 2.0)


M0 = (0.62, 0.42, 0.62)
def sh_a1(u, t): return gal(u, t, (0.35, 1.45, 4.2), (0.45, 1.35, 3.5), (0.62, 1.22, 0.3), mum=M0, egim=0.25 + 0.35 * sm(clamp01(u / 2.0)), poz=0.62, fov=44)
def sh_f1(u, t): return gal(u, t, (-2.8, 1.9, 5.4), (-2.3, 1.8, 4.8), (0.0, 1.25, -0.4), yanik=0.30 + 0.12 * u, ates=6, dum=1.0, poz=0.66, fov=50)
def sh_i1(u, t): return gal(u, t, (-2.4, 1.7, 5.8), (-2.0, 1.6, 5.2), (0.1, 0.95, 0.2), mum=M0, egim=0.2, isci=True, fov=48)
def sh_i2(u, t): return gal(u, t, (0.0, 1.35, 2.9), (0.15, 1.30, 2.6), (0.72, 1.18, 0.35), mum=M0, egim=0.15 + 0.12 * math.sin(t * 5), isci=True, fov=44)
def sh_h1(u, t):
    k = sm(clamp01(u / 1.0))
    return gal(u, t, (-0.6, 1.6, 3.4), (-0.9, 1.7, 3.9), (0.85, 1.15, 0.1), mum=(M0[0] + 0.25 * k, M0[1], M0[2] - 0.12 * k), egim=0.3 + 1.0 * k, yanik=0.10 * k, ates=4 if u > 0.8 else 0, dum=k, poz=0.72, fov=48)
def sh_y1(u, t): return gal(u, t, (-3.6, 1.7, 4.4), (-3.0, 1.6, 4.0), (-0.4, 1.15, -0.5), yanik=0.85, poz=0.95, dum=0.35)
def sh_y2(u, t): return gal(u, t, (-3.0, 2.3, 4.6), (-2.5, 2.1, 4.0), (-0.6, 1.10, -0.6), yanik=0.85, vurgu=sm(clamp01((t - Z["n628"] + 0.1) / 0.4)), poz=0.95)
def sh_o1(u, t): return gal(u, t, (0.4, 1.9, 6.2), (-0.1, 1.8, 5.6), (-1.5, 1.00, 0), yanik=0.85, onarim=True, poz=0.95, fov=50)
def sh_s1(u, t): return gal(u, t, (-3.4, 2.2, 5.6), (-2.9, 2.1, 5.0), (-0.9, 1.15, -0.4), sargi=sm(clamp01((u + 0.1) / 0.9)), poz=0.98, fov=50)


def sh_son(u, t): return gal(u, t, (-3.0, 2.0, 5.6), (-3.5, 2.1, 6.2), (-0.7, 1.05, -0.4), sargi=1.0, poz=0.86, fov=50, dur=4.0)


def sh_saat(u, t):
    """yaklasik yedi saat: ibreler hizla doner."""
    S = Sahne()
    B.ortam(S, 0.45)
    B.oda(S)
    s = 12.0 + 7.0 * sm(clamp01((u - 0.1) / 2.0))
    _saat(S, s)
    S.light((0.2, 2.4, 2.6), 4.5, (1.0, 0.82, 0.6), 0.7)
    return ciz(S, kc(u, (0.6, 2.0, 5.9), (0.3, 1.8, 5.3), (0, 1.62, 0), fov=46), t)


def _saat(S, s):
    h = int(s) % 12
    B.saat(S, TRS((0, 1.36, 0), ry(0.10)), 0.25, h, (s - int(s)) * 60, 0.0)


def sh_op(u, t): return ciz(L.oda_koltuk(t, 1.0, 0.42, dolu=True, gz=True), kc(u, (-1.7, 1.9, 1.0), (-1.3, 1.8, 0.6), (0.0, 1.20, -2.1), fov=58), t)
def sh_op2(u, t): return ciz(L.oda_koltuk(t, 1.0, 0.42, dolu=True, gz=True), kc(u, (2.3, 1.8, 0.4), (1.95, 1.75, 0.1), (-0.3, 1.15, -2.0), fov=56), t)
def sh_d1(u, t): return s8.dosya(u, t, "YANGIN", "1975", "BROWNS FERRY SANTRALİ", (0.28, 1.05, 0.84), (0.18, 0.98, 0.74), (0, 0.14, -0.06), 0.150)
def sh_d2(u, t): return s8.dosya(u, t, "YANGIN KURALLARI", "DEĞİŞTİ", "YANGINDAN SONRA", (-0.26, 1.05, 0.84), (-0.16, 0.98, 0.74), (0, 0.14, -0.06), 0.092)
def sh_ay(u, t): return ciz(AC.pompa_odasi(t), kc(u, (3.0, 2.9, 11.6), (2.5, 2.7, 10.8), (-0.4, 1.6, 2.2), fov=54), t)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_f1), (Z["yil"] - 0.1, sh_d1), (Z["bro"] - 0.1, sk.sh_a1), (Z["isc"] - 0.1, sh_i1), (Z["mum"] - 0.1, sh_i2), (Z["hava"] - 0.1, sh_h1),
         (Z["yan"] - 0.1, sh_saat), (Z["etk"] - 0.1, sh_y1), (Z["n628"] - 0.2, sh_y2), (Z["ope"] - 0.1, sh_op), (Z["rea"] - 0.1, sh_op2), (Z["acil"] - 0.1, sh_o1),
         (Z["bu"] - 0.1, sh_d2), (Z["bug"] - 0.1, sh_s1), (Z["ded"] - 0.1, dd.sh_e1), (Z["yed"] - 0.1, sh_ay), (END0 - 0.1, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["yil"] - 0.1, [("YANGINI BİR MUM BAŞLATTI", WHITE, 62, None), ("1.600+ KABLO ETKİLENDİ", AMBER, 66, None)])
    kutu(img, t, Z["yil"], Z["isc"] - 0.1, [("YIL 1975", CYAN, 100, None), ("BROWNS FERRY, ABD", WHITE, 74, Z["bro"])])
    kutu(img, t, Z["isc"], Z["yan"] - 0.1, [("MUMLA HAVA KAÇAĞI", WHITE, 74, None), ("ARIYORLARDI", WHITE, 74, None), ("ALEV KABLOLARA SIÇRADI", KIR, 62, Z["hava"] + 0.7)])
    kutu(img, t, Z["yan"], Z["etk"] - 0.1, [("YANGIN YAKLAŞIK", WHITE, 78, None), ("7 SAAT SÜRDÜ", AMBER, 100, Z["yan"] + 1.2)])
    kutu(img, t, Z["n628"] - 0.15, Z["ope"] - 0.1, [("628 KABLO", AMBER, 104, None), ("GÜVENLİK İÇİN ÖNEMLİYDİ", WHITE, 62, Z["n628"] + 1.1)])
    kutu(img, t, Z["ope"], Z["bu"] - 0.1, [("SANTRALİ NORMAL İZLEYEMEDİLER", WHITE, 50, None), ("ACİL ONARIMLA", CYAN, 80, Z["acil"]), ("DURDURDULAR", CYAN, 80, Z["acil"])])
    kutu(img, t, Z["bu"], Z["bug"] - 0.1, [("YANGIN KURALLARI", WHITE, 78, None), ("KÖKTEN DEĞİŞTİ", AMBER, 86, Z["bu"] + 1.2)])
    kutu(img, t, Z["bug"], END0, [("BUGÜN ŞART: ENGEL", CYAN, 72, None), ("DEDEKTÖR", CYAN, 70, Z["ded"]), ("YEDEK EKİPMAN", CYAN, 70, Z["yed"])])


K.kur("render_mum_yangini_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
