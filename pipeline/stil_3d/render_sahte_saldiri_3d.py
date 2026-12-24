#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer santrale neden sahte saldiri duzenlenir?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Force-on-Force Security Inspections"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-force-on-force-security-inspections
Kisiler, plan ve belgeler temsili; gercek tesis yerlesimi ya da silah gosterilmez.
"""
from maket import *

NAME = "santrale-neden-sahte-saldiri-duzenlenir"
K = Kisa(NAME, vurgu=[('3', 'saldırı'), 'sahte', 'güvenlik', "1991'den", ('komando', 'zayıf'), 'özel', 'danışmanlar', 'önceden', ('sınava', 'gerçek'), '8', 'sıklaştı', ('zayıflık', 'hemen'), 'kanalda', 'takip'],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Force-on-Force denetim notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), sin=zt("Bu", 2), amer=zt("Amerika'da"), muf=zt("Müfettişler"), zay=zt("zayıf"), ozel=zt("özel"), sah=zt("Sahte", 2), den=zt("Denetim"), san=zt("Santrale", 1 if False else 2),
         cun=zt("Çünkü"), iki=zt("ikinci"), esk=zt("Eskiden"), eyl=zt("Eylül"), sik=zt("sıklaştı"), one=zt("Önemli"), hem=zt("hemen"))
YES = (126, 232, 110)
SIYAH, TUR, LAC, HAKI = srgb((38, 40, 46)), (206, 92, 30), srgb((36, 62, 108)), srgb((86, 94, 62))


def rakip(S, T, yuru=0.0, yelek=True, onde=False):
    """sahte saldirgan: koyu giysi, turuncu SAHTE yelegi."""
    doz.insan(S, T, ust=SIYAH, alt=SIYAH, sac=(0.03, 0.03, 0.035), yuru=yuru, uzun_kol=True)
    if yelek:
        S.add(("mk_yelek", lambda: m_lathe([(0.178, 0.0), (0.172, 0.12), (0.196, 0.30), (0.186, 0.40)], 40)), T @ TRS((0, 0.98, 0), s=(1.06, 1.0, 0.78)), r(TUR, 0.10))
        for on in ((True, False) if onde else (False,)):
            L.yazi(S, T @ TRS((0, 1.24, 0.158 if on else -0.158), ry(0 if on else math.pi)), "SAHTE", 0.082, L.KREM, font=XB)


def koruma(S, T, yuru=0.0, renk=LAC):
    doz.insan(S, T, ust=renk, alt=srgb((30, 36, 50)), sac=(0.05, 0.04, 0.03), yuru=yuru, uzun_kol=True)
    S.add(SPH, T @ TRS((0, 1.755, -0.005), s=(0.108, 0.065, 0.118)), Mat(renk, 0.8))
    S.add(CYL, T @ TRS((0, 1.735, 0.09), s=(0.085, 0.012, 0.085)), Mat(renk, 0.8))


def disari(u, t, e0, e1, g0, fov, v, yelek):
    S = Sahne()
    sk.ortam(S)
    cam = kc(u, e0, e1, g0, fov=fov, near=0.2, far=9000)
    sk.santral_sahne(S, t, goz=cam.eye)
    S.ssao = 0.2
    for i, (x, z) in enumerate(((-1.5, 0.0), (0.1, 0.9), (1.5, -0.3), (-0.4, -2.0), (0.9, -2.6))):
        rakip(S, TRS((AX + x, 0.05, AZ + z - v * u), ry(math.pi)), yuru=9.0 * u + i * 1.4 + 0.6, yelek=yelek)
    S.shadow_box = ((AX, 0.5, AZ - 1.5), 6.0)
    return ciz(S, cam, t)


AX, AZ = -66.0, 78.0
def sh_a1(u, t): return disari(u, t, (AX + 1.6, 2.0, AZ + 6.4), (AX + 1.2, 1.9, AZ + 5.0), (AX + 0.3, 2.1, AZ - 6), 52, 1.0, True)
def sh_a2(u, t): return disari(u, t, (AX + 0.5, 1.8, AZ + 6.0), (AX + 0.3, 1.7, AZ + 4.6), (AX + 0.1, 1.25, AZ - 1.0), 44, 0.6, True)


def _d(bas, buyuk, alt, s, h):
    f = lambda u, t: s8.dosya(u, t, bas, buyuk, alt, (0.28 * s, 1.05, 0.84), (0.18 * s, 0.98, 0.74), (0, 0.14, -0.06), h)
    f.__name__ = "d_" + bas[:4]
    return f


sh_d1 = _d("GÜVENLİK SINAVI", "1991", "BAŞLANGIÇ YILI", 1, 0.150)
sh_d2 = _d("SINAV TARİHİ", "HABERLİ", "ÖNCEDEN BİLDİRİLİR", -1, 0.092)


def plan(u, t, e0, e1, g0, zayif=0.0, tamam=0.0, fov=46):
    """masada temsili maket: cit, oklar, zayif nokta."""
    S = ko.hol(((0, 0.3, 0), 3.6), 1.0)
    S.add(BOX, TRS((0, -0.30, 0), s=(4.3, 0.12, 3.3)), L.AHSAP)
    for x in (-1.9, 1.9):
        for z in (-1.4, 1.4):
            S.add(BOX, TRS((x, -0.78, z), s=(0.14, 0.84, 0.14)), L.AHSAP)
    S.add(BOX, TRS((0, -0.225, 0), s=(4.0, 0.03, 3.0)), r((86, 112, 78), 0, 0.95))
    maket(S, TRS((0.1, -0.21, -0.25), s=0.85))
    m = r((170, 176, 182))
    for a, b in (((-1.8, -1.3), (1.8, -1.3)), ((-1.8, 1.25), (1.8, 1.25)), ((-1.8, -1.3), (-1.8, 1.25)), ((1.8, -1.3), (1.8, 1.25))):
        n = 13
        for i in range(n + 1):
            x, z = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            S.add(CYL, TRS((x, -0.10, z), s=(0.014, 0.22, 0.014)), m)
        for y in (-0.03, -0.12):
            S.add(CYL, align((a[0], y, a[1]), (b[0], y, b[1]), 0.009), m)
    if zayif > 0.02:
        c = tuple(int(p + (q - p) * tamam) for p, q in zip((226, 54, 36), (70, 190, 84)))
        p = 1.0 + 0.10 * math.sin(t * 5) * (1 - tamam)
        S.add(("mk_hal", lambda: m_torus(0.26, 0.030, 72, 12)), TRS((0.95, 0.07, 1.25), rx(math.pi / 2), zayif * p), r(c, 0.7))
        S.add(CYL, TRS((0.95, 0.42, 1.25), s=(0.018 * zayif, 0.55, 0.018 * zayif)), r(c, 0.4))
        S.add(SPH, TRS((0.95, 0.74, 1.25), s=0.10 * zayif), r(c, 0.7))
    if tamam < 0.5:
        for i, (x, z, dx, dz) in enumerate(((-1.0, 2.0, 0, -1), (0.95, 2.05, 0, -1))):
            k = 0.10 * math.sin(t * 3 + i)
            S.add(CYL, align((x, -0.14, z + 0.10 + k), (x, -0.14, z - 0.32 + k), 0.045), r((214, 70, 36), 0.4))
            S.add(("mk_ok", lambda: m_lathe([(0.0, 0.0), (0.12, 0.0), (0.0, 0.24)], 32)), TRS((x, -0.14, z - 0.32 + k), rx(-math.pi / 2)), r((214, 70, 36), 0.4))
    for x, a in ((-1.1, 0.12), (1.15, -0.2)):
        L.gozetmen(S, TRS((x, -1.2, -2.25), ry(a)))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_p1(u, t): return plan(u, t, (1.5, 3.3, 8.4), (1.1, 3.0, 7.6), (0, -0.10, 0))
def sh_p2(u, t): return plan(u, t, (2.6, 2.3, 5.8), (2.2, 2.1, 5.2), (0.75, 0.0, 0.5), zayif=sm(clamp01(u / 0.4)))
def sh_p3(u, t): return plan(u, t, (-0.6, 2.2, 6.2), (-0.1, 2.0, 5.6), (0.65, 0.05, 0.4), zayif=1.0, tamam=sm(clamp01((t - Z["hem"] + 0.1) / 0.4)))


def sh_egit(u, t):
    S = ko.hol(((0, 0, 0), 4.2), 1.0)
    for i in range(5):
        rakip(S, TRS(((i - 2) * 0.60, -1.2, -0.2 - 0.25 * (i % 2)), ry(0.05 * (i - 2))), yuru=6.0 * u + 0.5 * i, onde=True)
    return ciz(S, kc(u, (1.7, 0.7, 7.6), (1.2, 0.6, 6.9), (0, -0.10, 0), fov=46), t)


def sh_asker(u, t):
    S = ko.hol(((0, 0, 0), 3.4), 1.0)
    L.gozetmen(S, TRS((-0.76, -1.2, 0.0), ry(0.35)))
    koruma(S, TRS((0.02, -1.2, 0.15), ry(0.0)), renk=HAKI)
    koruma(S, TRS((0.78, -1.2, -0.05), ry(-0.35)), renk=HAKI)
    return ciz(S, kc(u, (-0.9, 0.55, 6.2), (-0.5, 0.5, 5.6), (0, -0.15, 0), fov=44), t)


def ekip(u, t, e0, e1, g0, k2):
    S = ko.hol(((0, 0, 0), 4.6), 1.0)
    for g, (x0, ad, c) in enumerate(((-1.02, "SINAV", (196, 88, 30)), (1.02, "NÖBET", (34, 104, 178)))):
        q = 1.0 if g == 0 else sm(clamp01(k2))
        if q < 0.02:
            continue
        S.add(CYL, TRS((x0, -1.14, 0), s=(0.94 * q, 0.12, 0.94 * q)), r(c, 0.15))
        S.add(BOX, TRS((x0, 1.02, -0.75), s=(1.75 * q, 0.56 * q, 0.06)), r(c, 0.10))
        L.yazi(S, TRS((x0, 1.02, -0.70), s=(q, q, 1)), ad, 0.40, L.KREM, font=XB)
        S.add(CYL, TRS((x0, -0.05, -0.80), s=(0.04, 2.2, 0.04)), L.CEL)
        for i in range(3):
            koruma(S, TRS((x0 + (i - 1) * 0.54, -1.08, 0.18 - 0.28 * (i % 2)), ry((i - 1) * -0.2), q))
    return ciz(S, kc(u, e0, e1, g0, fov=46), t)


def sh_e1(u, t): return ekip(u, t, (-0.9, 1.0, 9.3), (-0.5, 0.9, 8.9), (0, 0.20, 0), (t - Z["iki"] + 0.1) / 0.4)


def sh_sut(u, t):
    S = ko.hol(((0, 1.0, 0), 5.4), 1.0)
    sutun(S, -1.05, 3.3, 1.0, (120, 130, 144), "8 YIL", "ESKİDEN", w=1.75, hs=0.56)
    sutun(S, 1.05, 1.40, (t - Z["sik"] + 0.4) / 0.4, (214, 110, 30), "3 YIL", None, w=1.75, hs=0.56)
    return ciz(S, kc(u, (1.4, 2.0, 10.8), (0.8, 1.8, 10.2), (0, 0.90, 0), fov=46, dur=4.5), t)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["amer"] - 0.1, sh_d1), (Z["muf"] - 0.1, sh_p1), (Z["zay"] - 0.35, sh_p2), (Z["sah"] - 0.1, sh_egit), (Z["den"] - 0.1, sh_asker),
         (Z["san"] - 0.1, sh_d2), (Z["cun"] - 0.1, sh_e1), (Z["esk"] - 0.1, sh_sut), (Z["one"] - 0.1, sh_p3), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["sin"] - 0.1, [("3 YILDA BİR SALDIRI", WHITE, 78, None), ("AMA HEPSİ SAHTE", AMBER, 84, None)])
    kutu(img, t, Z["sin"], Z["muf"] - 0.1, [("BU BİR GÜVENLİK SINAVI", WHITE, 66, None), ("1991'DEN BERİ", CYAN, 84, Z["amer"])])
    kutu(img, t, Z["muf"], Z["sah"] - 0.1, [("KOMANDO TARZI BASKIN", WHITE, 68, None), ("ARANAN: ZAYIF NOKTA", AMBER, 72, Z["zay"] - 0.3)])
    kutu(img, t, Z["sah"], Z["san"] - 0.1, [("ÖZEL EĞİTİMLİ EKİP", CYAN, 78, None), ("ASKERÎ DANIŞMANLAR", WHITE, 70, Z["den"])])
    kutu(img, t, Z["san"], Z["esk"] - 0.1, [("ÖNCEDEN HABER VERİLİR", WHITE, 68, None), ("ÇÜNKÜ 2 EKİP GEREKİR", AMBER, 70, Z["cun"])])
    kutu(img, t, Z["esk"], Z["one"] - 0.1, [("ESKİDEN: 8 YILDA BİR", WHITE, 72, None), ("ŞİMDİ: 3 YILDA BİR", AMBER, 78, Z["sik"] - 0.3)])
    kutu(img, t, Z["one"], END0, [("ZAYIFLIK BULUNURSA", WHITE, 74, None), ("HEMEN GİDERİLİR", YES, 82, Z["hem"])])


K.kur("render_sahte_saldiri_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
