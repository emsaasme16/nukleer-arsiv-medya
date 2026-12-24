#!/usr/bin/env python3
"""Gercekci 3D Short: Santraldeki mufettis neden en cok 7 yil kalir? (santraldeki-mufettis-neden-7-yil-kalir.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on NRC Resident Inspectors Program" (Aralik 2022)
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-nrc-resident-inspectors-program
Kisiler ve belgeler temsili; kurum logosu yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_mufettis_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import acil as AC
import doz, santral
import render_santral_80_yil_3d as s8
import render_santral_insaat_3d as ins
import render_sogutma_kulesi_3d as sk
L, ko, op = s8.L, s8.ko, s8.op
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)          # buyuk rakamlarda kenar puruzsuz

NAME = "santraldeki-mufettis-neden-7-yil-kalir"
K = Kisa(NAME,
         vurgu=["müfettiş", "7", "değil.", "gözü", "2", "inceliyor,", "hemen", "yaptırım", "7", "tarafsız", "sosyal", "1978'de", "150", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Resident Inspectors Program notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), santin=zt("Santralin"), amer=zt("Amerikan"), gozu=zt("gözü"), her=zt("Her", 2), kon=zt("Kontrol"), kay=zt("kayıt"), tes=zt("testleri"),
         one=zt("Önemli"), hem=zt("hemen"), sor=zt("Sorun", 2), peki=zt("Peki"), tar=zt("Tarafsız"), cal=zt("çalışanlarıyla"), sant=zt("Santral"), prog=zt("Program"), y78=zt("1978'de"), bug=zt("Bugün"), yuz=zt("150"))
YES = (126, 232, 110)


def pm(u, t, e0, e1, g0, g1=None, figs=(), fov=48, dur=3.0):
    """pompa odasi; figs: (x, z, yaw, hiz)."""
    S = AC.pompa_odasi(t)
    S.exposure = 0.92
    S.add(BOX, TRS((11.0, 7, 0), s=(0.6, 14, 40)), AC.DUVAR_A)               # sag duvar: arkada siyah bosluk kalmasin
    for i, (x, z, yaw, v) in enumerate(figs):
        L.gozetmen(S, TRS((x + math.sin(yaw) * v * u, 0, z + math.cos(yaw) * v * u), ry(yaw)), yuru=7.0 * u + i if v else 0.0)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


H = math.pi / 2
def sh_a1(u, t): return pm(u, t, (1.9, 1.75, 7.6), (1.7, 1.7, 7.3), (-1.4, 1.25, 5.2), figs=((-2.0, 5.3, H, 0.40),), fov=46)
def sh_a2(u, t): return pm(u, t, (-4.9, 1.9, 8.3), (-4.4, 1.85, 7.9), (-0.6, 1.25, 5.0), figs=((-1.6, 5.4, H, 0.40),), fov=48)
def sh_a3(u, t): return pm(u, t, (0.6, 1.75, 7.9), (0.4, 1.72, 7.4), (-0.9, 1.62, 5.2), figs=((-1.0, 5.2, 0.75, 0.0),), fov=40)
def sh_iki(u, t): return pm(u, t, (1.6, 1.9, 9.0), (1.3, 1.8, 8.4), (-1.2, 1.15, 5.2), figs=((-2.0, 5.3, 0.55, 0.0), (-0.7, 5.5, 0.30, 0.0)), fov=46)
def sh_test(u, t): return pm(u, t, (2.4, 2.4, 9.6), (2.0, 2.2, 9.0), (-1.4, 1.1, 3.8), figs=((-1.4, 5.0, math.pi - 0.3, 0.0),), fov=50)
def sh_git(u, t): return pm(u, t, (2.6, 1.8, 7.4), (2.3, 1.8, 7.2), (-1.6, 1.30, 4.9), figs=((0.0, 5.4, -H, 0.45),), fov=48)
def sh_oda(u, t): return ciz(L.oda_koltuk(t, 0.0, 1.0, dolu=True, gz=True), kc(u, (2.5, 1.85, 0.2), (2.1, 1.8, -0.1), (-0.1, 1.05, -1.8), fov=56), t)
def sh_oda2(u, t): return ciz(L.oda_koltuk(t, 0.8, 0.9, dolu=True, gz=True), kc(u, (-0.7, 1.95, 0.9), (-0.4, 1.85, 0.6), (0.35, 1.15, -1.9), fov=56), t)
def sh_oda3(u, t): return ciz(L.oda_koltuk(t, 0.0, 1.0, dolu=True, gz=True), kc(u, (2.2, 1.65, -0.1), (1.95, 1.6, -0.3), (0.7, 1.25, -1.35), fov=44), t)


def _d(bas, buyuk, alt, s, h):
    return lambda u, t: s8.dosya(u, t, bas, buyuk, alt, (0.28 * s, 1.05, 0.84), (0.18 * s, 0.98, 0.74), (0, 0.14, -0.06), h)


sh_d1 = _d("GÖREV SÜRESİ", "7 YIL", "AYNI YERDE EN ÇOK", 1, 0.135)
sh_d2 = _d("CİDDİ SORUN", "YAPTIRIM", "GÜNDEME GELİR", -1, 0.074)
sh_d3 = _d("PROGRAM", "1978", "BAŞLANGIÇ YILI", 1, 0.150)
for n_, f_ in (("sh_d1", sh_d1), ("sh_d2", sh_d2), ("sh_d3", sh_d3)):
    f_.__name__ = n_


# ----------------------------------------------------------------- yemekhane: calisanlar bir arada, mufettis ayri
RK = ((214, 128, 40), (70, 98, 128), (92, 116, 96), (150, 60, 52), (206, 206, 200), (120, 98, 122))


def yemek(u, t, e0, e1, g0, fov=48):
    S = ko.hol(((0, 0.2, 0.4), 4.6), 1.0)
    Y = -1.2
    for m, (mx, mz) in enumerate(((-1.5, 0.0), (-3.6, -2.4))):
        S.add(CYL, TRS((mx, Y + 0.74, mz), s=(0.72, 0.04, 0.72)), L.AHSAP)
        S.add(CYL, TRS((mx, Y + 0.36, mz), s=(0.06, 0.72, 0.06)), L.CEL)
        S.add(CYL, TRS((mx, Y + 0.02, mz), s=(0.34, 0.04, 0.34)), L.CEL)
        for q in range(4):
            a = q * math.pi / 2 + 0.5
            x, z = mx + 1.02 * math.sin(a), mz + 1.02 * math.cos(a)
            L.aday(S, TRS((x, Y, z), ry(a + math.pi)), srgb(RK[(q + 3 * m) % 6]), t + q * 1.3, (0.05 + 0.03 * (q % 3), 0.035, 0.025))
            S.add(CYL, TRS((mx + 0.40 * math.sin(a + 0.35), Y + 0.81, mz + 0.40 * math.cos(a + 0.35)), s=(0.045, 0.10, 0.045)), Mat(srgb((214, 210, 200) if q % 2 else (150, 60, 52)), 0.6))
    L.gozetmen(S, TRS((0.55 + 0.22 * u, Y, 0.9), ry(H)), yuru=5.0 * u)
    S.light((-1.5, 2.2, 1.0), 4.0, (1.0, 0.92, 0.78), 0.8)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_y1(u, t): return yemek(u, t, (0.6, 1.5, 8.2), (0.3, 1.3, 7.6), (-0.75, 0.15, 0))
def sh_y2(u, t): return yemek(u, t, (3.6, 1.0, 5.2), (3.3, 0.9, 4.8), (-0.35, 0.10, 0.1), fov=48)


# ----------------------------------------------------------------- 150 mufettis
def sh_150(u, t):
    S = ko.hol(((0, 0, -3), 11.0), 1.0)
    k = sm(clamp01(u / 1.1)) * 150
    for i in range(150):
        r, c = i // 15, i % 15
        if i > k:
            continue
        santral.human(S, TRS(((c - 7) * 0.72 + 0.10 * math.sin(i * 2.3), -1.2, 1.6 - r * 0.95 + 0.10 * math.cos(i * 1.7)), ry(0.25 * math.sin(i * 1.1))),
                      col=srgb((96, 74, 60) if i % 3 else (70, 90, 116)), helmet=srgb((206, 206, 200)))
    return ciz(S, kc(u, (3.4, 4.6, 10.6), (2.4, 5.0, 10.0), (0, -0.5, -2.2), fov=54), t)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_d1), (Z["santin"] - 0.1, sh_a2), (Z["amer"] - 0.1, sk.sh_nrc1), (Z["gozu"] - 0.15, sh_a3), (Z["her"] - 0.1, sh_iki),
         (Z["kon"] - 0.1, sh_oda), (Z["kay"] - 0.1, ins.sh_c1), (Z["tes"] - 0.1, sh_test), (Z["one"] - 0.1, sh_oda2), (Z["hem"] - 0.1, sh_oda3), (Z["sor"] - 0.1, sh_d2),
         (Z["peki"] - 0.1, sh_git), (Z["tar"] - 0.1, sk.sh_dongu3), (Z["sant"] - 0.1, sh_y1), (Z["cal"] + 1.2, sh_y2), (Z["prog"] - 0.1, sh_d3), (Z["bug"] - 0.1, sh_150), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["santin"] - 0.1, [("MÜFETTİŞ HER GÜN BURADA", WHITE, 62, None), ("AMA EN ÇOK 7 YIL", AMBER, 88, None)])
    kutu(img, t, Z["santin"], Z["her"] - 0.1, [("SANTRAL ÇALIŞANI DEĞİL", WHITE, 66, None), ("NRC'NİN GÖZÜ KULAĞI", CYAN, 74, Z["amer"])])
    kutu(img, t, Z["her"], Z["kon"] - 0.1, [("HER SANTRALDE", WHITE, 80, None), ("EN AZ 2 MÜFETTİŞ", CYAN, 86, None)])
    kutu(img, t, Z["kon"], Z["one"] - 0.1, [("KONTROL ODASI", CYAN, 74, None), ("KAYIT DEFTERLERİ", WHITE, 74, Z["kay"]), ("TEST VE ONARIM", AMBER, 74, Z["tes"])])
    kutu(img, t, Z["one"], Z["peki"] - 0.1, [("SORUN GÖRÜRSE BİLDİRİR", WHITE, 64, None), ("CİDDİYSE: YAPTIRIM", AMBER, 80, Z["sor"])])
    kutu(img, t, Z["peki"], Z["sant"] - 0.1, [("NEDEN EN ÇOK 7 YIL?", WHITE, 78, None), ("TARAFSIZ KALSIN DİYE", YES, 74, Z["tar"])])
    kutu(img, t, Z["sant"], Z["prog"] - 0.1, [("ÇALIŞANLARLA", WHITE, 80, None), ("SOSYAL ETKİNLİK YOK", AMBER, 78, Z["sant"] + 1.1)])
    kutu(img, t, Z["prog"], END0, [("1978'DEN BERİ", CYAN, 88, None), ("YAKLAŞIK 150 MÜFETTİŞ", AMBER, 70, Z["bug"])])


K.kur("render_mufettis_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
