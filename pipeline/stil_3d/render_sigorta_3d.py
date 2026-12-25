#!/usr/bin/env python3
"""Gercekci 3D Short: Bir nukleer santralin sigortasi kac dolar?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, "Backgrounder on Nuclear Insurance and Disaster Relief"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-nuclear-insurance-and-disaster-relief
Kasa, para ve kisiler temsili; sutun oranlari (0,5 / 15 milyar) gercek olcektedir.
"""
from maket2 import *
import render_tmi_kontrol_3d as tm
import ev as EV

NAME = "santralin-sigortasi-kac-dolar"
K = Kisa(NAME, vurgu=[('500', 'milyon'), '30', 'çevreye', ('1', '100'), 'ikinci', ('ilgisi', '158'), ('15', 'milyar'), 'ailelere', 'geri', 'kanalda', 'takip'],
         kaynak=YAV + [("Nuclear Insurance notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(ama=zt("Ama"), amer=zt("Amerika'da"), cev=zt("çevreye"), tek=zt("Tek"), zar=zt("Zarar", 2), iki=zt("ikinci"), bu=zt("kez"), rea=zt("başına"), d95=zt("95"), y79=zt("1979'da"),
         ev=zt("evinden"), ail=zt("Aileler"), ger=zt("geri"))


def oda1(u, t, e0, e1, g0, buyuk, ac1=1.0, ac2=0.0, dolu1=1.0, mak=True, fov=46):
    S = ko.hol(((0, 0.6, 0), 5.0), 1.0)
    if mak:
        S.add(BOX, TRS((-1.05, -0.85, 0.35), s=(1.9, 0.7, 1.3)), L.AHSAP)
        maket(S, TRS((-0.95, -0.50, 0.35), s=0.72))
    if not mak or buyuk < 0:
        pass
    kasa(S, TRS((0.85 if mak else -1.30, -1.2, 0.2), ry(-0.10), 1.25 if mak else 0.95), ac1, dolu1)
    if buyuk > 0.02:
        kasa(S, TRS((0.62, -1.2, -0.7), ry(-0.08), 2.75 * buyuk), ac2, 1.0, (52, 74, 112))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return oda1(u, t, (0.9, 1.3, 10.0), (0.6, 1.2, 9.3), (-0.22, -0.05, 0), 0, ac1=0.4 + 0.5 * sm(clamp01(u / 1.6)))
def sh_a1b(u, t): return oda1(u, t, (1.5, 0.55, 4.6), (1.2, 0.45, 4.0), (0.72, -0.50, 0.3), 0, ac1=0.95)
def sh_a2(u, t): return oda1(u, t, (-0.8, 1.3, 11.6), (-0.4, 1.2, 10.8), (0.05, 0.20, 0), sm(clamp01(u / 0.45)), ac1=0.8, mak=False)
def sh_z1(u, t):
    k = sm(clamp01((t - Z["iki"] + 0.1) / 0.8))
    return oda1(u, t, (1.2, 1.2, 11.0), (0.7, 1.1, 10.3), (0.05, 0.20, 0), 1.0, ac1=0.85, ac2=0.85 * k, dolu1=0.0, mak=False)


def sh_havuz(u, t):
    """butun santraller ortak kasaya oder."""
    S = ko.hol(((0, 0.2, 0), 5.0), 1.0)
    kasa(S, TRS((0, -1.2, -0.9), s=1.7), 0.85, 0.5, (52, 74, 112))
    for i, (x, z) in enumerate(((-1.45, 1.2), (0.0, 2.0), (1.45, 1.2), (-1.85, -0.9), (1.85, -0.9))):
        S.add(CYL, TRS((x, -1.14, z), s=(0.75, 0.12, 0.75)), r((66, 78, 94)))
        maket(S, TRS((x + 0.08, -1.08, z), s=0.46))
        for q in range(4):
            f = (t * 0.55 + q / 4 + i * 0.13) % 1.0
            p = np.array((x, -0.4, z)) * (1 - f) + np.array((0.1, -0.5, -0.35)) * f + np.array((0, 1.25 * math.sin(math.pi * f), 0))
            sikke(S, p, t * 3 + q, 0.12)
    return ciz(S, kc(u, (0.9, 3.6, 12.2), (0.5, 3.3, 11.5), (0.05, -0.30, 0), fov=46), t)


def sh_158(u, t):
    S = ko.hol(((0, 0, 0), 3.6), 1.0)
    S.add(CYL, TRS((0, -1.12, 0), s=(1.75, 0.16, 1.4)), r((66, 78, 94)))
    maket(S, TRS((-0.18, -1.04, -0.35), s=1.05))
    n = int(8 * sm(clamp01(u / 1.2)))
    for j, x in enumerate((-0.95, -0.35, 0.25, 0.85)):
        deste(S, TRS((x, -1.04, 0.75)), max(1, min(n - j, 5 - j % 2)))
    return ciz(S, kc(u, (-1.1, 1.2, 8.4), (-0.7, 1.1, 7.8), (-0.10, 0.10, 0), fov=46), t)


def sh_sut(u, t):
    S = ko.hol(((0, 1.0, 0), 5.4), 1.0)
    S.add(BOX, TRS((-1.05, -1.13, 0), s=(1.95, 0.16, 1.5)), ko.KP.CELIK_KESIT)
    S.add(BOX, TRS((-1.05, -1.0, 0), s=(1.7, 0.10, 1.2)), r((40, 92, 170), 0.2))
    tabela(S, -1.05, -0.30, 0.3, "0,5 MİLYAR $", 0.22, 1.75)
    sutun(S, 1.05, 3.0, clamp01(u / 1.4), (214, 110, 30), "15", "MİLYAR $", w=1.8, hs=0.70)
    return ciz(S, kc(u, (-1.4, 2.0, 11.4), (-0.8, 1.8, 10.8), (0, 0.85, 0), fov=46, dur=4.0), t)


def sh_aile(u, t):
    S = Sahne()
    sk.ortam(S)
    S.shadow_box = ((0, 2, 2), 12)
    S.ssao = 0.2
    S.add(PLANE_HI, TRS((0, 0, 0), s=(400, 1, 400)), sk.CIM_MAT)
    S.add(BOX, TRS((1.6, 0.03, 7.5), s=(2.0, 0.06, 8.0)), Mat(srgb((150, 146, 138)), 0.95, pat="beton", scale=1.0))
    EV.ev(S, TRS((0, 0, -1.5)), ic=False)
    for i, (x, z) in enumerate(((-9, -14), (9, -16), (-15, -9), (14, -8), (-6, -20), (4, -22))):
        S.add(CYL, TRS((x, 1.2, z), s=(0.22, 2.4, 0.22)), Mat(srgb((92, 70, 50)), 0.95))
        for q in range(5):
            S.add(SPH, TRS((x + 0.9 * math.sin(q * 2.4), 3.6 + 0.6 * math.cos(q * 1.7), z + 0.9 * math.cos(q * 2.4)), s=(1.4, 1.3, 1.4)), Mat(srgb((70, 98, 52)), 1.0, pat="cim", scale=0.6))
    adam(S, 0.65, 7.4, 0.9, (70, 104, 140), y=0.05, eller=((-0.16, 1.02, 0.26), (0.10, 1.12, 0.42)))
    doz.insan(S, TRS((-0.15, 0.05, 7.1), ry(0.75)), ust=srgb((170, 84, 76)), alt=srgb((60, 62, 80)), sac=(0.20, 0.10, 0.05), uzun_kol=True)
    doz.insan(S, TRS((0.15, 0.05, 7.9), ry(1.0), 0.68), ust=srgb((206, 164, 60)), alt=srgb((60, 72, 100)), uzun_kol=True)
    adam(S, 1.75, 7.8, -1.45, (52, 60, 78), y=0.05, eller=((-0.10, 1.12, 0.44), (0.12, 1.12, 0.44)))
    S.add(BOX, TRS((1.24, 1.20, 7.85), ry(-0.1) @ rz(0.10), (0.34, 0.20, 0.03)), r((232, 222, 196), 0.05))
    deste(S, TRS((1.24, 1.26, 7.85), ry(-0.1), 0.55), 1)
    return ciz(S, kc(u, (2.9, 1.75, 13.6), (2.4, 1.7, 12.9), (0.80, 1.30, 7.6), fov=38), t)


def sh_geri(u, t):
    """zarf: artan para geri gider."""
    S = ko.hol(((0, 0, 0), 2.4), 1.0)
    S.ssao = 0.0
    S.add(BOX, TRS((0, -0.35, 0), s=(3.6, 0.12, 2.4)), L.AHSAP)
    for x in (-1.6, 1.6):
        for z in (-1.0, 1.0):
            S.add(BOX, TRS((x, -0.80, z), s=(0.12, 0.80, 0.12)), L.AHSAP)
    k = sm(clamp01((t - Z["ail"] - 0.3) / 1.3))
    G = TRS((0.10 + 0.0 * k, -0.27, 0.10), ry(0.12))
    S.add(BOX, G @ TRS((0, 0.0, 0), s=(1.70, 0.03, 0.95)), r((226, 214, 184)))
    S.add(BOX, G @ TRS((0, 0.13, -0.40), s=(1.70, 0.22, 0.03)), r((206, 192, 160)))
    S.add(BOX, G @ TRS((0, 0.13, 0.46), s=(1.70, 0.22, 0.03)), r((226, 214, 184)))
    for x in (-0.835, 0.835):
        S.add(BOX, G @ TRS((x, 0.13, 0.03), s=(0.03, 0.22, 0.88)), r((216, 203, 172)))
    L.yazi(S, G @ TRS((0, 0.13, 0.48)), "SİGORTAYA İADE", 0.150, L.MUREK, font=XB)
    for i, x in enumerate((-0.52, 0.0, 0.52)):
        q = sm(clamp01(k * 1.6 - i * 0.2))
        deste(S, G @ TRS((x, 0.02 + 0.75 * (1 - q) , 0.02), rx(0.2 * (1 - q)), 1.15), 1)
    return ciz(S, kc(u, (0.7, 1.9, 5.0), (0.45, 1.75, 4.6), (0.08, 0.14, 0), fov=44), t)


SHOTS = [(-1.0, sh_a1), (2.2, sh_a1b), (Z["ama"] - 0.1, sh_a2), (Z["amer"] - 0.1, sk.sh_dongu1), (Z["cev"] - 0.1, ds("SİGORTA POLİÇESİ", "500 MİLYON $", "SANTRAL SAHASI BAŞINA", 1, 0.062)),
         (Z["tek"] - 0.1, ds("YILLIK PRİM", "1,1 MİLYON $", "TEK REAKTÖRLÜ SAHA", -1, 0.062)), (Z["tek"] + 2.3, dy("YILLIK PRİM", "1,1 MİLYON $", "TEK REAKTÖRLÜ SAHA", -1, 0.062)), (Z["zar"] - 0.1, sh_z1), (Z["bu"] - 0.2, sh_havuz), (Z["rea"] - 0.4, sh_158), (Z["d95"] - 0.1, sh_sut),
         (Z["y79"] - 0.1, tm.sh_o1), (Z["ev"] - 0.5, sh_aile), (Z["ail"] - 0.1, sh_geri), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("SİGORTA: 500 MİLYON $", AMBER, 70, None)])
    kutu(img, t, Z["ama"], Z["amer"] - 0.1, [("SİGORTA: 500 MİLYON $", WHITE, 68, None), ("ASIL KASA: 30 KATI", AMBER, 80, None)])
    kutu(img, t, Z["amer"], Z["tek"] - 0.1, [("ÇEVREYE ZARAR İÇİN", WHITE, 74, None), ("ZORUNLU SİGORTA", CYAN, 78, Z["cev"])])
    kutu(img, t, Z["tek"], Z["zar"] - 0.1, [("YILLIK PRİM", WHITE, 80, None), ("1,1 MİLYON DOLAR", AMBER, 80, Z["tek"] + 1.4)])
    kutu(img, t, Z["zar"], Z["bu"] - 0.2, [("500 MİLYONU AŞARSA", WHITE, 74, None), ("2. KASA AÇILIR", AMBER, 88, Z["iki"])])
    kutu(img, t, Z["bu"] - 0.1, Z["d95"] - 0.1, [("DİĞER SANTRALLER DE ÖDER", WHITE, 60, None), ("REAKTÖR BAŞINA 158 MİLYON $", AMBER, 56, Z["rea"])])
    kutu(img, t, Z["d95"], Z["y79"] - 0.1, [("95 REAKTÖRÜN PAYI", WHITE, 76, None), ("15 MİLYAR DOLAR", AMBER, 86, Z["d95"] + 2.2)])
    kutu(img, t, Z["y79"], Z["ail"] - 0.1, [("1979: SANTRAL KAZASI", CYAN, 72, None), ("AİLELERE PARA VERİLDİ", WHITE, 68, Z["ev"])])
    kutu(img, t, Z["ail"], END0, [("ARTAN PARANIN", WHITE, 80, None), ("BİR KISMI GERİ GELDİ", YES, 72, Z["ger"] - 0.5)])


K.kur("render_sigorta_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
