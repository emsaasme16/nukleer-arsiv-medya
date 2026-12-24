#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktor kapagindaki oyuk nasil olustu? (reaktor-kapagindaki-oyuk-nasil-olustu.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Improvements Resulting From Davis-Besse Incident"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-improvements-resulting-from-davis-besse-incident
("On March 5, 2002, maintenance workers ... discovered a football-sized void in the reactor vessel head"; "near-failure of one of three
barriers"; "fined FirstEnergy more than $5 million (the largest fine in NRC history)"; "The task force made 51 recommendations").
Kullanim: WORK=.. KALITE=2 FPS=60 python render_kapak_oyugu_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import kapak as KP
import doz, lisans as L
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)          # yakin planda harf kenari puruzsuz
import render_sogutma_kulesi_3d as sk
import render_bariyer_3d as rb
import render_tmi_kontrol_3d as tm

NAME = "reaktor-kapagindaki-oyuk-nasil-olustu"
K = Kisa(NAME,
         vurgu=["oyuk", "çalışmaya", "2002.", "kapağında", "borik", "suyuna", "buharlaştı,", "çeliği", "olmadı.", "delinecekti.", "kapalı", "milyon", "büyük",
                "51", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Davis-Besse bilgi notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), yil=zt("Yıl"), amer=zt("Amerika'daki"), bos=zt("boşluğu"), suc=zt("Suçlu"), reak=zt("Reaktörü"), cat=zt("Çatlaklardan"), ger=zt("geriye"),
         asit=zt("Asit", 2), kaza=zt("Kaza"), ama2=zt("Ama", 2), ner=zt("neredeyse"), san=zt("Santral,"), kapa=zt("kapalı"), kur=zt("Amerikan"), bes=zt("5"),
         tar=zt("Kurulun"), son51=zt("Sonra"), den=zt("denetimleri"), engel=zt("3"))
KIRM = (255, 96, 78)
ZEM = Mat(srgb((104, 108, 112)), 0.97, 0.0, pat="beton", scale=0.5)
DUV = Mat(srgb((122, 134, 146)), 0.95, 0.0, pat="beton", scale=0.35)
SARI_ = Mat(srgb((206, 164, 44)), 0.7, 0.1)


def hol(sh=((0, 1.0, 0), 4.5), poz=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.04, 0.055)
    S.sun_dir, S.sun_col = norm((-0.5, 0.75, 0.55)), (1.35, 1.32, 1.28)
    S.amb, S.env, S.exposure = 0.85, 0.65, poz
    S.shadow_box = sh
    S.bloom, S.bloom_th = 0.22, 1.7
    S.parca_maskesiz = True
    S.ssao = 0.0
    S.add(BOX, TRS((0, -1.35, 0), s=(60, 0.3, 60)), ZEM)
    S.add(BOX, TRS((0, 8, -9), s=(60, 30, 0.5)), DUV)
    for x in (-10, -5, 0, 5, 10):
        S.add(BOX, TRS((x + 1.2, 8, -8.6), s=(0.6, 30, 0.6)), Mat(srgb((92, 100, 110)), 0.9))
    S.add(BOX, TRS((0, 5.2, -8.2), s=(60, 0.5, 0.5)), SARI_)
    S.light((3, 5, 5), 14.0, (1.0, 0.96, 0.9), 0.7)
    return S


def stand(S):
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        S.add(CYL, TRS((math.cos(a) * 2.1, -0.78, math.sin(a) * 2.1), s=(0.12, 0.95, 0.12)), SARI_)


def kapak_sahne(u, t, e0, e1, g0, g1=None, fov=42, top=False, ekip=False, kabuk=1.0, isik=False, dur=3.0, noz=True, oyuk=True):
    S = hol()
    stand(S)
    KP.kubbe(S, np.eye(4), oyuk=oyuk, kabuk=kabuk, noz=noz)
    if top:
        p = KP.nokta(KP.A0 + 0.02, KP.B0 + 0.37)
        KP.top(S, TRS(tuple(p * 1.045), ry(0.5) @ rx(0.45)))
    if ekip:
        doz.insan(S, TRS((-1.35, -1.2, 2.75), ry(2.55)), ust=srgb((214, 128, 40)), alt=srgb((52, 60, 78)), uzun_kol=True)
        doz.insan(S, TRS((1.55, -1.2, 2.65), ry(-2.5)), ust=srgb((206, 206, 200)), alt=srgb((60, 72, 92)), uzun_kol=True, eller=((-0.16, 1.30, 0.42), (0.10, 1.38, 0.46)))
        p = KP.nokta(KP.A0, KP.B0)
        S.light(tuple(p + [0.2, 0.7, 0.6]), 2.2, (1.0, 0.95, 0.8), 0.9)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.02), t)


PC = KP.nokta(KP.A0, KP.B0)


def ek(d): return tuple(PC + np.array(d))


def sh_a1(u, t): return kapak_sahne(u, t, ek((0.45, 1.05, 1.75)), ek((0.30, 0.95, 1.45)), ek((-0.10, 0.16, 0)), fov=42, top=True)
def sh_a2(u, t): return kapak_sahne(u, t, ek((-0.30, 0.85, 0.90)), ek((-0.15, 0.80, 0.72)), ek((0, 0.09, 0)), fov=42)
def sh_a3(u, t): return kapak_sahne(u, t, (2.6, 3.2, 7.4), (1.9, 2.9, 6.6), (0, 1.35, 0.4), fov=48, ekip=True)
def sh_a4(u, t): return kapak_sahne(u, t, (-2.2, 3.1, 4.6), (-1.5, 2.9, 3.9), (0, 1.75, 0.6), fov=46, ekip=True)
def sh_a5(u, t): return kapak_sahne(u, t, (3.6, 4.6, 7.6), (2.9, 4.4, 7.1), (0, 0.95, 0.3), fov=48, ekip=True, oyuk=False, kabuk=0.0)
def sh_a6(u, t): return kapak_sahne(u, t, ek((0.55, 1.15, 1.25)), ek((0.40, 1.10, 1.10)), ek((0, -0.02, 0)), fov=44, dur=4.0)


def kesit_sahne(u, t, e0, e1, g0, g1=None, k=0.0, siz=1.0, bu=1.0, kab=0.0, fov=44):
    S = hol(((0, 1.0, 0), 5.5), 1.0)
    KP.kesit(S, t, k, siz, bu, kab)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_k1(u, t): return kesit_sahne(u, t, (2.6, 3.8, 9.4), (2.0, 3.4, 8.6), (0.3, 1.5, 0), siz=0.0, bu=0.0, kab=0.85)
def sh_k2(u, t): return kesit_sahne(u, t, (-1.2, 1.2, 9.2), (-0.8, 0.8, 8.4), (0.1, 0.6, 0), siz=0.0, bu=0.0)
def sh_k3(u, t): return kesit_sahne(u, t, (1.2, 2.2, 6.4), (0.9, 2.4, 6.0), (0.1, 1.6, 0), siz=1.0, bu=fade(u, 0.6, 1.2))
def sh_k4(u, t): return kesit_sahne(u, t, (2.2, 3.4, 6.6), (1.8, 3.2, 6.0), (0.6, 1.9, 0), siz=1.0, bu=0.8, kab=sm(clamp01(u / 1.3)))
def sh_k5(u, t): return kesit_sahne(u, t, (1.6, 2.8, 7.4), (1.3, 2.4, 6.6), (0.7, 1.35, 0), k=0.94 * sm(clamp01(u / 1.8)), siz=1.0, bu=0.6, kab=1.0)
def sh_k6(u, t): return kesit_sahne(u, t, (1.5, 0.9, 4.6), (1.3, 0.7, 3.9), (0.95, 0.55, 0), k=0.97, siz=0.0, bu=0.0, kab=0.6)


def sh_engel(u, t): return rb.sh_k1(u, t)
def sh_oda(u, t): return tm.sh_o4(u, t)


def sh_vinc(u, t):
    """yeni kapak vincle iner."""
    S = hol(((0, 1.6, 0), 6.0))
    y = 3.0 - 1.7 * sm(clamp01(u / 2.8))
    S.add(("vc_kap", lambda: m_lathe([(2.0, -1.2), (2.42, -1.2), (2.42, -0.02), (2.05, -0.02), (2.0, -1.2)], 96, smooth=False)), np.eye(4), KP.CELIK_K)
    KP.kubbe(S, TRS((0, y, 0)), oyuk=False, kabuk=0.0, boy=0.9)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        S.add(CYL_LO, align((math.cos(a) * 2.3, y + 0.05, math.sin(a) * 2.3), (0, y + 5.2, 0), 0.035), KP.CELIK_KESIT)
    S.add(CYL, TRS((0, y + 5.6, 0), s=(0.28, 0.8, 0.28)), SARI_)
    S.add(CYL_LO, TRS((0, y + 9, 0), s=(0.05, 7.0, 0.05)), KP.CELIK_KESIT)
    doz.insan(S, TRS((-3.0, -1.2, 2.2), ry(2.2)), ust=srgb((214, 128, 40)), alt=srgb((52, 60, 78)), uzun_kol=True)
    return ciz(S, kc(u, (4.4, 3.8, 11.8), (3.6, 3.4, 11.0), (0, 2.5, 0), fov=50), t)


# ----------------------------------------------------------------- ceza ve oneri belgeleri (masa)
def masa(u, t, tip, e0, e1, g0, fov=42):
    S = Sahne()
    L._ic(S, 1.0)
    S.ssao = 0.0
    S.sun_col = (1.3, 1.25, 1.18)
    S.shadow_box = ((0, 0.05, 0), 0.9)
    S.add(BOX, TRS((0, -0.02, 0), s=(5, 0.04, 4)), L.AHSAP)
    S.light((-0.4, 0.8, 0.3), 2.0, (1.0, 0.96, 0.88), 0.6)
    n = 34 if tip == "51" else 5
    S.add(BOX, TRS((0, 0.004 + (n - 1) * 0.00325, 0), s=(0.425, n * 0.0065 - 0.002, 0.565)), L.KAGIT)       # yigin ici dolu
    for i in range(n):                                       # dosya yigini
        S.add(BOX, TRS((0.004 * math.sin(i * 2.3), 0.004 + i * 0.0065, 0.004 * math.cos(i * 1.7)), ry(0.005 * math.sin(i * 3.1)), (0.44, 0.006, 0.58)), L.KAGIT.but(col=tuple(c * (0.84 + 0.16 * ((i * 5) % 7) / 6) for c in L.KAGIT.col)))
    y = 0.004 + n * 0.0065
    P = TRS((0, y, 0)) @ TRS((0, 0, 0), rx(-math.pi / 2))
    S.add(BOX, P @ TRS(s=(0.44, 0.58, 0.004)), L.KAGIT)
    if tip == "ceza":
        S.add(BOX, P @ TRS((0, 0.225, 0.003), s=(0.44, 0.13, 0.003)), L.KIRM)
        L.yazi(S, P @ TRS((0, 0.225, 0.006)), "CEZA", 0.110, L.KREM, font="Poppins-ExtraBold.ttf")
        q = sm(clamp01((t - Z["bes"] + 0.15) / 0.35))
        if q > 0.02:
            L.yazi(S, P @ TRS((0, 0.075, 0.004), s=(q, q, 1)), "5.000.000 $", 0.062, L.MAVI_Y, font="Poppins-ExtraBold.ttf")
            L.yazi(S, P @ TRS((0, -0.005, 0.004), s=(q, q, 1)), "VE FAZLASI", 0.040, L.MUREK)
        for i in range(5):
            S.add(BOX, P @ TRS((-0.02 * (i % 2), -0.09 - i * 0.034, 0.003), s=(0.34 - 0.05 * (i % 2), 0.005, 0.001)), Mat(srgb((150, 148, 140)), 0.95, cast=False))
    else:
        S.add(BOX, P @ TRS((0, 0.225, 0.003), s=(0.44, 0.13, 0.003)), L.LACI)
        L.yazi(S, P @ TRS((0, 0.225, 0.006)), "ÖNERİLER", 0.076, L.KREM, font="Poppins-ExtraBold.ttf")
        L.yazi(S, P @ TRS((0, 0.030, 0.004)), "51", 0.240, L.MAVI_Y, font="Poppins-ExtraBold.ttf")
        for i in range(3):
            S.add(BOX, P @ TRS((0, -0.15 - i * 0.034, 0.003), s=(0.34 - 0.05 * i, 0.005, 0.001)), Mat(srgb((150, 148, 140)), 0.95, cast=False))
    return ciz(S, kc(u, e0, e1, g0, fov=fov, near=0.02), t)


def sh_c1(u, t): return masa(u, t, "ceza", (0.26, 0.98, 0.78), (0.18, 0.92, 0.68), (0, 0.10, -0.06), 44)
def sh_c1b(u, t): return masa(u, t, "ceza", (0.12, 0.80, 0.52), (0.08, 0.76, 0.46), (0, 0.05, -0.10), 44)
def sh_c2(u, t): return masa(u, t, "ceza", (-0.32, 0.86, 0.86), (-0.24, 0.82, 0.78), (0, 0.10, -0.08), 44)
def sh_on(u, t): return masa(u, t, "51", (0.34, 1.10, 0.80), (0.24, 1.04, 0.70), (0, 0.26, -0.06), 46)


SHOTS = [(-1.0, sh_a1), (1.9, sh_a2), (Z["ama"] - 0.1, sk.sh_nrc1), (Z["yil"] - 0.1, sk.sh_dongu2), (Z["amer"] - 0.1, sh_a3), (Z["bos"] - 0.2, sh_a4),
         (Z["suc"] - 0.1, sh_k1), (Z["reak"] - 0.1, sh_k2), (Z["cat"] - 0.1, sh_k3), (Z["ger"] - 0.1, sh_k4), (Z["asit"] - 0.1, sh_k5), (Z["kaza"] - 0.1, sh_oda),
         (Z["ama2"] - 0.1, sh_engel), (Z["ner"] - 0.1, sh_k6), (Z["san"] - 0.1, sh_vinc), (Z["kur"] - 0.1, sh_c1), (Z["bes"] + 0.5, sh_c1b), (Z["tar"] - 0.1, sh_c2),
         (Z["son51"] - 0.1, sh_on), (Z["den"] - 0.4, sh_a5), (END0 - 0.1, sh_a6)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("ÇELİK KAPAKTA", WHITE, 84, None), ("BU OYUK VARDI", KIRM, 96, None)])
    kutu(img, t, Z["ama"], Z["yil"] - 0.1, [("AMA REAKTÖR", WHITE, 84, None), ("ÇALIŞIYORDU", AMBER, 104, Z["ama"] + 0.6)])
    kutu(img, t, Z["yil"], Z["suc"] - 0.1, [("DAVIS-BESSE SANTRALİ", CYAN, 68, None), ("ABD, 5 MART 2002", WHITE, 78, Z["yil"] + 0.4)])
    kutu(img, t, Z["suc"], Z["cat"] - 0.1, [("SUÇLU: BORİK ASİT", AMBER, 84, None), ("SOĞUTMA SUYUNA KATILIR", WHITE, 60, Z["reak"] + 0.8)])
    kutu(img, t, Z["cat"], Z["asit"] - 0.1, [("SU SIZDI, BUHARLAŞTI", WHITE, 70, None), ("GERİYE ASİT KALDI", AMBER, 80, Z["ger"])])
    kutu(img, t, Z["asit"], Z["kaza"] - 0.1, [("ASİT ZAMANLA", WHITE, 80, None), ("ÇELİĞİ YEDİ", KIRM, 112, Z["asit"] + 0.6)])
    kutu(img, t, Z["kaza"], Z["ama2"] - 0.1, [("KAZA", WHITE, 84, None), ("OLMADI", (126, 232, 110), 112, None)])
    kutu(img, t, Z["ama2"], Z["san"] - 0.1, [("3 ENGELDEN BİRİ", WHITE, 84, None), ("NEREDEYSE DELİNİYORDU", KIRM, 66, Z["ner"])])
    kutu(img, t, Z["san"], Z["kur"] - 0.1, [("KAPAK YENİLENDİ", WHITE, 84, None), ("SANTRAL KAPALI KALDI", AMBER, 70, Z["kapa"] - 0.1)])
    kutu(img, t, Z["kur"], Z["tar"] - 0.1, [("NRC'NİN KESTİĞİ CEZA", CYAN, 68, None), ("5 MİLYON $+", AMBER, 108, Z["bes"])])
    kutu(img, t, Z["tar"], Z["son51"] - 0.1, [("NRC TARİHİNİN", WHITE, 80, None), ("EN BÜYÜK CEZASI", AMBER, 88, Z["tar"] + 0.9)])
    kutu(img, t, Z["son51"], END0, [("51 ÖNERİ", CYAN, 104, None), ("DENETİM SIKILAŞTI", WHITE, 76, Z["den"])])


K.kur("render_kapak_oyugu_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
