#!/usr/bin/env python3
"""Gercekci 3D Short: Silah plutonyumu elektrik uretir mi?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-mixed-oxide-fuel
Modeller, renkler ve kisiler temsili.
"""
from maket4 import *
import render_yakit_demeti_3d as yd
import render_yakit_peleti_3d as yp

NAME = "silah-plutonyumu-elektrik-uretir-mi"
K = Kisa(NAME, vurgu=['elektrik', ('binlerce', 'söküldü'), 'plütonyum', ('2000', 'anlaştı'), ('otuz', 'dört', 'ton'), 'planı', ('uranyumla', 'karıştırılacak'), "%5'i", 'zorlaşıyor', 'yıllardır', ('silahtan', 'değil'), 'kanalda', 'takip'],
         kaynak=YAV + [("Karışık oksit yakıt bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(ele=zt("elektrik"), sog=zt("Soğuk"), ger=zt("Geriye"), yil=zt("2000"), her=zt("Her"), ton=zt("otuz"), plan=zt("Amerika'nın"), plu=zt("Plütonyum", 3), kar=zt("Karışımın"), yuz=zt("%5'i"), bu=zt("Bu"), zor=zt("zorlaşıyor"), avr=zt("Avrupa'da"), ama=zt("Ama"), kul=zt("kullanılmış"))


def fuzeler(u, t, e0, e1, sok, fov=46):
    S = hol(4.2)
    S.add(BOX, TRS((0, -1.12, 0), s=(4.2, 0.16, 2.2)), ko.KP.CELIK_KESIT)
    n = 0
    for j, z in enumerate((-0.55, 0.45)):
        for i in range(5 - j):
            x = (i - (4 - j) / 2) * 0.82
            k = sm(clamp01((u - 0.3 - 0.18 * n) / 0.7)) if sok else 0.0
            fuze(S, TRS((x, -1.04, z), ry(i), 0.92), k)
            n += 1
    return ciz(S, kc(u, e0, e1, (0, 0.10, 0), fov=fov), t)


def sh_a1(u, t): return fuzeler(u, t, (-1.4, 1.2, 8.8), (-0.9, 1.0, 8.0), False)
def sh_s1(u, t): return fuzeler(u, t, (1.5, 1.6, 9.0), (1.0, 1.4, 8.4), True)


def ampul(u, t):
    """soru: plutonyum kabindan ampule."""
    S = hol(3.6)
    S.add(CYL, TRS((-0.95, -1.10, 0), s=(0.72, 0.20, 0.72)), r((58, 72, 92)))
    S.add(CYL, TRS((0.95, -1.10, 0), s=(0.72, 0.20, 0.72)), r((58, 72, 92)))
    fici(S, TRS((-0.95, -1.0, 0), None, 1.1))
    k = 0.35 + 0.65 * sm(clamp01((u - 0.4) / 0.6))
    S.add(CYL, TRS((0.95, -0.78, 0), s=(0.20, 0.44, 0.20)), L.CEL)
    S.add(SPH, TRS((0.95, -0.02, 0), s=(0.50, 0.58, 0.50)), Mat(srgb((255, 226, 150)), 0.15, emi=(0.9 * k, 0.72 * k, 0.34 * k), alpha=0.55, cast=False))
    S.add(CYL, TRS((0.95, -0.30, 0), s=(0.04, 0.60, 0.04)), r((255, 210, 110), 1.2 * k))
    S.particle((0.95, 0.0, 0.1), 1.5, (1.0, 0.8, 0.4, 0.45 * k), kind=0, add=True)
    for i in range(7):
        f = (t * 0.7 + i / 7) % 1.0
        S.add(SPH, TRS((-0.40 + 0.85 * f, -0.55 + 0.25 * math.sin(math.pi * f), 0.3), s=0.045), r((255, 200, 60), 1.0))
    return ciz(S, kc(u, (0.6, 0.9, 7.6), (0.3, 0.8, 7.0), (0, -0.05, 0), fov=44), t)


def fici(S, T, yazi="PLÜTONYUM"):
    S.add(CYL, T @ TRS((0, 0.50, 0), s=(0.36, 1.0, 0.36)), r((60, 84, 112)))
    for y in (0.03, 0.34, 0.68, 0.98):
        S.add(CYL, T @ TRS((0, y, 0), s=(0.385, 0.05, 0.385)), L.CEL)
    S.add(BOX, T @ TRS((0, 0.51, 0.365), s=(0.62, 0.20, 0.03)), r((226, 160, 40), 0.1))
    L.yazi(S, T @ TRS((0, 0.51, 0.385)), yazi, 0.075, KOYU_, font=XB)


def sh_fici(u, t):
    """cok sayida kap."""
    S = hol(4.2)
    S.add(BOX, TRS((0, -1.12, 0), s=(4.2, 0.16, 2.8)), ko.KP.CELIK_KESIT)
    n = 0
    for j in range(3):
        for i in range(4):
            k = sm(clamp01((u + 0.6 - 0.07 * n) / 0.35))
            n += 1
            if k > 0.02:
                fici(S, TRS(((i - 1.5) * 0.92, -1.04 + 1.2 * (1 - k), 0.75 - 0.85 * j), ry(0.06 * math.sin(n * 2)), 0.90))
    return ciz(S, kc(u, (1.4, 1.9, 8.6), (0.9, 1.7, 8.0), (0, -0.35, 0), fov=44), t)


def sh_ton(u, t):
    """iki esit yigin: her ulke 34 ton."""
    S = hol(4.2)
    k = sm(clamp01((t - Z["ton"] + 0.4) / 0.6))
    for x, c, ad_ in ((-1.05, (44, 84, 150), "AMERİKA"), (1.05, (170, 56, 50), "RUSYA")):
        S.add(BOX, TRS((x, -1.12, 0), s=(1.8, 0.16, 1.6)), ko.KP.CELIK_KESIT)
        S.add(BOX, TRS((x, -0.40, 0), s=(1.45, 1.28, 1.1)), r(c, 0.12))
        if k > 0.02:
            L.yazi(S, TRS((x, -0.28, 0.57), s=(k, k, 1)), "34", 0.62, L.KREM, font=XB)
            L.yazi(S, TRS((x, -0.76, 0.57), s=(k, k, 1)), "TON", 0.26, L.KREM, font=XB)
        gosterici(S, x, 0.62, 0.2, ad_, 1.45, 0.24, c)
        S.add(CYL, TRS((x, 0.32, 0.12), s=(0.04, 0.30, 0.04)), L.CEL)
    return ciz(S, kc(u, (-0.9, 1.0, 8.6), (-0.5, 0.9, 8.0), (0, -0.12, 0), fov=44), t)


def sh_kar(u, t):
    """iki huni: az turuncu, cok gri tanecik tek kapta birlesir."""
    S = hol(3.8)
    S.add(CYL, TRS((0, -1.12, 0), s=(1.5, 0.16, 1.2)), r((58, 72, 92)))
    for x, c, ad_ in ((-0.95, (150, 156, 164), "URANYUM"), (0.95, (240, 130, 36), "PLÜTONYUM")):
        S.add(("m4_hun", lambda: m_lathe([(0.10, 0), (0.12, 0.18), (0.56, 0.66), (0.56, 0.98), (0.53, 0.98), (0.53, 0.68), (0.08, 0.18), (0.08, 0)], 72)), TRS((x, 0.42, 0)), CAMM.but(alpha=0.35))
        S.add(("m4_dol", lambda: m_lathe([(0, 0.18), (0.08, 0.18), (0.51, 0.68), (0.51, 0.80), (0, 0.86)], 64)), TRS((x, 0.42, 0)), r(c, 0.12))
        gosterici(S, x, 1.66, 0.1, ad_, 1.42, 0.21, (62, 74, 92) if x < 0 else (190, 96, 24))
        for i in range(20 if x < 0 else 3):
            f = (t * 0.85 + i / (20 if x < 0 else 3)) % 1.0
            S.add(SPH, TRS((x * (1 - 0.75 * f), 0.42 - 0.95 * f * f - 0.15 * f, 0.05 * math.sin(i * 2.2)), s=0.040), r(c, 0.35))
    S.add(("m4_kap", lambda: m_lathe([(0, 0), (0.80, 0), (0.80, 0.85), (0.76, 0.85), (0.76, 0.04), (0, 0.04)], 80)), TRS((0, -1.04, 0)), CAMM.but(alpha=0.35))
    rng = np.random.default_rng(8)
    dolu = 0.35 + 0.35 * clamp01(u / 3)
    for i in range(230):
        a, d, y = rng.uniform(0, 6.28), 0.70 * math.sqrt(rng.uniform()), rng.uniform(0, 1)
        S.add(SPH, TRS((d * math.cos(a), -0.96 + dolu * y, d * math.sin(a)), s=0.066), r((240, 130, 36), 0.35) if i % 20 == 0 else r((150, 156, 164), 0.05))
    return ciz(S, kc(u, (0.8, 1.2, 8.9), (0.4, 1.1, 8.3), (0, 0.68, 0), fov=46), t)


def sh_yuzde(u, t):
    """100 parcadan 5'i plutonyum."""
    S = hol(4.0, (0, 0.4, 0))
    k = sm(clamp01((t - Z["yuz"] + 0.2) / 0.5))
    S.add(BOX, TRS((0, -0.98, 0), s=(3.7, 0.14, 1.3)), ko.KP.CELIK_KESIT)
    for i in range(10):
        for j in range(10):
            p = (i, j) in ((2, 7), (7, 8), (5, 5), (1, 2), (8, 3))
            c = r((128, 134, 142), 0.06, 0.85) if not p else r(tuple(int(a + (b - a) * k) for a, b in zip((128, 134, 142), (255, 130, 30))), 0.7 * k)
            S.add(CYL, TRS((-1.35 + 0.30 * i, -0.76 + 0.30 * j, 0.22 * k if p else 0.0), rx(math.pi / 2), (0.132, 0.34, 0.132)), c)
    return ciz(S, kc(u, (1.3, 1.2, 9.4), (0.8, 1.1, 8.8), (0, 1.02, 0), fov=46, dur=4.0), t)


SHOTS = [(-1.0, sh_a1), (Z["ele"] - 0.1, ampul), (Z["sog"] - 0.1, sh_s1), (Z["ger"] - 0.1, sh_fici), (Z["yil"] - 0.1, ds("ANLAŞMA", "2000", "AMERİKA VE RUSYA", 1, 0.170)), (Z["her"] - 0.1, sh_ton), (Z["plan"] - 0.1, dy("AMERİKA'NIN PLANI", "YAKIT", "PLÜTONYUM + URANYUM", 1, 0.140)),
         (Z["plu"] - 0.1, sh_kar), (Z["kar"] - 0.1, sh_yuzde), (Z["bu"] - 0.1, yd.sh_a1), (Z["bu"] + 2.0, yd.sh_s1), (Z["avr"] - 0.1, yp.sh_f3), (Z["ama"] - 0.1, sh_a1), (Z["kul"] - 0.2, yd.sh_g3), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["sog"] - 0.1, [("SİLAH PLÜTONYUMU", WHITE, 78, None), ("ELEKTRİK ÜRETİR Mİ?", AMBER, 74, Z["ele"])])
    kutu(img, t, Z["sog"], Z["yil"] - 0.1, [("BİNLERCE SİLAH SÖKÜLDÜ", WHITE, 62, None), ("PLÜTONYUMU KALDI", AMBER, 78, Z["ger"])])
    kutu(img, t, Z["yil"], Z["plan"] - 0.1, [("2000 ANLAŞMASI", WHITE, 84, None), ("HER BİRİ 34 TON", AMBER, 84, Z["ton"])])
    kutu(img, t, Z["plan"], Z["kar"] - 0.1, [("PLAN: SANTRAL YAKITI", AMBER, 70, None), ("URANYUMLA KARIŞTIR", WHITE, 74, Z["plu"])])
    kutu(img, t, Z["kar"], Z["bu"] - 0.1, [("%5'İ PLÜTONYUM", AMBER, 82, None), ("PLAN 2018'DE İPTAL OLDU", WHITE, 62, None)])
    kutu(img, t, Z["bu"], Z["avr"] - 0.1, [("REAKTÖRDE YANINCA", WHITE, 74, None), ("BAŞKA AMAÇLA KULLANMAK ZOR", CYAN, 56, Z["zor"] - 1.4)])
    kutu(img, t, Z["avr"], END0, [("AVRUPA YILLARDIR ÜRETİYOR", WHITE, 58, None), ("AMA SİLAHTAN DEĞİL", AMBER, 74, Z["ama"])])


K.kur("render_silah_plutonyum_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
