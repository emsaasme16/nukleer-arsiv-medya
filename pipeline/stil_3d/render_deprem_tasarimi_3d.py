#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer santral depreme gore nasil tasarlanir?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Seismic Reviews at U.S. Nuclear Power Plants"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-seismic-reviews-at-us-nuclear-power-plants
Sutun yukseklikleri ve sarsinti genlikleri temsilidir, olcekli degildir.
"""
from maket import *
import render_santral_insaat_3d as ins
import render_fukusima_jenerator_3d as fj

NAME = "nukleer-santral-depreme-gore-nasil-tasarlanir"
K = Kisa(NAME, vurgu=[('şiddetli', 'depreme'), 'bitmiyor', ('hata', 'payı'), ('büyüklüğüne', 'uzaklığına'), ('yumuşak', 'büyütebilir'), ('10.000', 'güçlü'), 'Fukuşima', ('bütün', 'yeniden'), ('aşıyorsa', 'ek'), 'kanalda', 'takip'],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Seismic Reviews notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(hes=zt("Hesap"), amer=zt("Amerikan"), hata=zt("hata"), sar=zt("Sarsıntının"), uz=zt("uzaklığına"), zem=zt("Zemin"), yum=zt("Yumuşak"), uzm=zt("Uzmanlar"), fuk=zt("2011'de"),
         ard=zt("Ardından"), dep=zt("deprem"), yeni=zt("Yeni"), asi=zt("aşıyorsa"), ek=zt("ek"))
YES = (126, 232, 110)
KAYA, TOPRAK, CIM = Mat(srgb((92, 90, 92)), 0.95, pat="beton", scale=2.0), Mat(srgb((134, 98, 66)), 0.95, pat="beton", scale=2.0), r((88, 122, 70), 0, 0.95)


def titre(t, g=1.0):
    return g * (0.030 * math.sin(t * 21) + 0.016 * math.sin(t * 33 + 1))


def zemin(S, x, w, yum=0.35, sal=0.0):
    """zemin blogu (ust yuzey y=0.30)."""
    ust = -1.2 + 1.46 * (1.0 - yum)
    S.add(BOX, TRS((x, (ust - 1.2) / 2, 0), s=(w, ust + 1.2, 2.4)), KAYA)
    S.add(BOX, TRS((x + sal * 0.5, (ust + 0.26) / 2, 0), s=(w, 0.26 - ust, 2.4)), TOPRAK)
    S.add(BOX, TRS((x + sal, 0.28, 0), s=(w, 0.05, 2.4)), CIM)


def dalgali(u, t, e0, e1, g0, merkez=((1.5, -0.55, 1.0),), g=1.0, fov=46):
    S = ko.hol(((0, 0.3, 0), 4.0), 1.0)
    s = titre(t, g)
    zemin(S, 0, 3.7, 0.35, s * 0.6)
    maket(S, TRS((-0.12 + s, 0.30, -0.1), rz(-s * 0.35), 0.98))
    for i, (x, y, b) in enumerate(merkez):
        S.add(SPH, TRS((x, y, 1.21), s=(0.13 * b, 0.13 * b, 0.05)), r((255, 90, 30), 1.0))
        for q in range(3):
            f = (t * 0.55 + q / 3 + i * 0.17) % 1.0
            S.add(("mk_dlg", lambda: m_torus(1.0, 0.022, 96, 10)), TRS((x, y, 1.215), rx(math.pi / 2), (0.15 + 0.42 * f) * b), r((255, 150, 50), 0.9 * (1 - f)).but(alpha=max(0.02, 0.95 * (1 - f)), cast=False))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return dalgali(u, t, (2.0, 1.9, 8.6), (1.5, 1.7, 7.9), (0, 0.25, 0), merkez=((1.15, -0.45, 1.0),))
def sh_a2(u, t): return dalgali(u, t, (-2.2, 1.3, 8.3), (-1.7, 1.2, 7.7), (0, 0.25, 0), merkez=((1.15, -0.45, 1.0),))
def sh_buy(u, t): return dalgali(u, t, (1.6, 1.6, 8.4), (1.2, 1.5, 7.8), (0, 0.25, 0), merkez=((1.0, -0.45, 0.6 + 0.65 * sm(clamp01(u / 1.6))),), g=0.6 + 0.9 * sm(clamp01(u / 1.6)))


def sh_uzak(u, t):
    k = sm(clamp01(u / 0.9))
    return dalgali(u, t, (0.6, 1.5, 8.2), (0.4, 1.4, 7.8), (0, 0.25, 0), merkez=((-0.9 + 2.05 * k, -0.45, 1.0),), g=1.5 - 1.1 * k)


def pay(u, t, e0, e1, k2):
    S = ko.hol(((0, 1.0, 0), 5.4), 1.0)
    S.add(BOX, TRS((0, -0.85, 0), s=(3.3, 0.70, 1.6)), ko.KP.CELIK_KESIT)
    S.add(BOX, TRS((0, 0.375, 0), s=(3.0, 1.75, 1.4)), r((40, 92, 170), 0.2))
    for y, a in ((0.95, "BİLİNEN EN"), (0.50, "ŞİDDETLİ"), (0.05, "DEPREM")):
        L.yazi(S, TRS((0, y, 0.71)), a, 0.34, L.KREM, font=XB)
    k = sm(clamp01(k2))
    if k > 0.02:
        y = 1.265 + 0.46 + 1.4 * (1 - k)
        S.add(BOX, TRS((0, y, 0), s=(3.0 * k, 0.92 * k, 1.4 * k)), r((222, 120, 30), 0.2))
        L.yazi(S, TRS((0, y, 0.71 * k + 0.004), s=(k, k, 1)), "+ HATA PAYI", 0.40, L.KREM, font=XB)
    return ciz(S, kc(u, e0, e1, (0, 1.05, 0), fov=46, dur=3.5), t)


def sh_pay(u, t): return pay(u, t, (2.0, 1.7, 8.8), (1.3, 1.5, 8.2), (t - Z["hata"] + 0.15) / 0.4)


def zeminler(u, t, e0, e1, g0, k):
    """solda sert kaya, sagda yumusak zemin; sagdaki daha cok sallanir."""
    S = ko.hol(((0, 0.3, 0), 4.6), 1.0)
    for x, ad, yum, g in ((-0.95, "SERT KAYA", 0.10, 0.5), (0.95, "TOPRAK", 0.70, 0.5 + 2.0 * k)):
        s = titre(t + x, g)
        zemin(S, x, 1.75, yum, s * 0.8)
        maket(S, TRS((x - 0.30 + s, 0.30, -0.1), rz(-s * 0.7), 0.72), kule=False)
        tabela(S, x, -0.42, 1.24, ad, 0.21, 1.55)
    return ciz(S, kc(u, e0, e1, g0, fov=fov_z, dur=3.5), t)


fov_z = 46
def sh_z1(u, t): return zeminler(u, t, (-1.5, 1.7, 8.9), (-0.9, 1.5, 8.4), (0, 0.20, 0), 0.0)
def sh_z2(u, t): return zeminler(u, t, (1.4, 1.4, 9.3), (1.0, 1.3, 8.8), (0.0, 0.20, 0), sm(clamp01((t - Z["yum"]) / 0.8)))


def _d(bas, buyuk, alt, s, h):
    f = lambda u, t: s8.dosya(u, t, bas, buyuk, alt, (0.28 * s, 1.05, 0.84), (0.18 * s, 0.98, 0.74), (0, 0.14, -0.06), h)
    f.__name__ = "d_" + bas[:4]
    return f


sh_d1 = _d("SARSINTI TAHMİNİ", "10.000", "YILDA BEKLENEN", 1, 0.115)
sh_d2 = _d("DEPREM TEHLİKESİ", "YENİDEN", "HESAPLANACAK", -1, 0.092)


def sh_kar(u, t):
    S = ko.hol(((0, 1.0, 0), 5.4), 1.0)
    sutun(S, -1.05, 2.1, 1.0, (40, 92, 170), "ESKİ", "TASARIM", w=1.8, hs=0.50)
    k = sm(clamp01((t - Z["asi"] + 0.3) / 0.5))
    sutun(S, 1.05, 1.85 + 1.75 * k, 1.0, (206, 70, 40), "YENİ", "SONUÇ", w=1.8, hs=0.50)
    S.add(BOX, TRS((0, 1.07, 0.66), s=(4.1, 0.045, 0.03)), r((240, 220, 120), 0.9))
    return ciz(S, kc(u, (-1.5, 2.0, 11.0), (-0.8, 1.8, 10.4), (0, 1.15, 0), fov=46), t)


def sh_ek(u, t):
    """guclendirme: duvara baglanan tank, capraz destekler."""
    S = ko.hol(((0, 0.3, 0), 3.6), 1.0)
    s = titre(t, 0.35)
    S.add(BOX, TRS((0, -1.12, 0), s=(3.4, 0.16, 2.2)), BET)
    T = TRS((s, -1.04, 0))
    S.add(CYL, T @ TRS((0, 1.05, 0), s=(0.62, 2.0, 0.62)), Mat(srgb((150, 164, 176)), 0.45, 0.4))
    S.add(SPH, T @ TRS((0, 2.05, 0), s=(0.62, 0.22, 0.62)), Mat(srgb((150, 164, 176)), 0.45, 0.4))
    k = sm(clamp01((t - Z["ek"] + 0.2) / 0.5))
    m = r((232, 170, 30), 0.15)
    for y in (0.55, 1.55):
        S.add(("mk_kus", lambda: m_torus(0.645, 0.045, 96, 12)), T @ TRS((0, y, 0)), m)
    if k > 0.02:
        for sx in (-1, 1):
            for sz in (-1, 1):
                a, b = np.array((sx * 0.46 + s, 0.51, sz * 0.46)), np.array((sx * 1.42, -1.0, sz * 0.92))
                S.add(CYL, align(b, b + (a - b) * k, 0.055), m)
                S.add(BOX, TRS((sx * 1.42, -1.01, sz * 0.92), s=(0.30, 0.06, 0.30)), L.CEL)
    return ciz(S, kc(u, (2.2, 1.2, 7.2), (1.7, 1.1, 6.6), (0, 0.30, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (Z["hes"] - 0.1, sh_a2), (Z["amer"] - 0.1, sh_pay), (Z["sar"] - 0.1, sh_buy), (Z["uz"] - 0.15, sh_uzak), (Z["zem"] - 0.1, sh_z1), (Z["yum"] - 0.1, sh_z2), (Z["uzm"] - 0.1, sh_d1),
         (Z["fuk"] - 0.1, fj.sh_d1), (Z["ard"] - 0.1, sk.sh_nrc2), (Z["dep"] - 0.1, sh_d2), (Z["yeni"] - 0.1, sh_kar), (Z["ek"] - 0.15, sh_ek), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["amer"] - 0.1, [("SANTRAL DEPREME GÖRE", WHITE, 70, None), ("NASIL TASARLANIR?", AMBER, 78, None)])
    kutu(img, t, Z["amer"], Z["sar"] - 0.1, [("EN ŞİDDETLİ DEPREM", WHITE, 76, None), ("+ HATA PAYI", AMBER, 88, Z["hata"])])
    kutu(img, t, Z["sar"], Z["zem"] - 0.1, [("DEPREMİN BÜYÜKLÜĞÜ", WHITE, 72, None), ("VE UZAKLIĞI", CYAN, 80, Z["uz"])])
    kutu(img, t, Z["zem"], Z["uzm"] - 0.1, [("ZEMİN DE ÖNEMLİ", CYAN, 82, None), ("TOPRAK DAHA ÇOK SALLAR", AMBER, 64, Z["yum"])])
    kutu(img, t, Z["uzm"], Z["fuk"] - 0.1, [("10.000 YILDA BEKLENEN", WHITE, 68, None), ("EN GÜÇLÜ SARSINTI", AMBER, 78, None)])
    kutu(img, t, Z["fuk"], Z["yeni"] - 0.1, [("2011: FUKUŞİMA", AMBER, 84, None), ("YENİDEN HESAP İSTENDİ", WHITE, 68, Z["ard"])])
    kutu(img, t, Z["yeni"], END0, [("YENİ SONUÇ BÜYÜKSE", WHITE, 74, None), ("EK ADIM ŞART", YES, 86, Z["ek"])])


K.kur("render_deprem_tasarimi_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
