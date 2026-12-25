#!/usr/bin/env python3
"""Gercekci 3D Short: Tugla evde neden daha cok radyasyon var?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-biological-effects-of-radiation
Modeller, renkler ve kisiler temsili.
"""
from maket4 import *

NAME = "tugla-evde-neden-daha-cok-radyasyon-var"
K = Kisa(NAME, vurgu=['tuğla', 'doğal', ('her', 'yerde'), ('uzaydan', 'topraktan', 'vücudumuzun'), ('muz', 'cevizi'), 'granitten', 'nereden', ('radon', 'toron'), ('üçte', 'ikisi'), ('310', 'milirem'), 'kanalda', 'takip'],
         kaynak=YAV + [("Radyasyonun etkileri bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(ama=zt("Ama"), cun=zt("Çünkü"), uz=zt("Uzaydan"), top=zt("topraktan"), vuc=zt("vücudumuzun"), muz=zt("Muz"), gra=zt("Granitten"), peki=zt("Peki"), rad=zt("Topraktan", 2), dog=zt("Doğal", 3), ame=zt("Amerika'da"), sayi=zt("310"))


def sh_a1(u, t): return iki_ev(u, t, (-1.5, 1.5, 9.8), (-1.0, 1.3, 9.0), (0, -0.25, 0))
def sh_a2(u, t): return iki_ev(u, t, (-1.3, 0.7, 6.4), (-1.1, 0.6, 5.8), (-0.95, -0.55, 0))
def sh_a3(u, t): return iki_ev(u, t, (0.6, 2.4, 9.8), (0.3, 2.1, 9.2), (0, -0.25, 0))


def sh_uzay(u, t):
    """gece gogunden inen uzay isinlari, altta ev."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.020, 0.030, 0.075)
    S.bloom, S.bloom_th = 0.40, 1.1
    S.sun_dir, S.sun_col = norm((-0.4, 0.7, 0.6)), (1.4, 1.45, 1.6)
    S.sky_zen, S.sky_hor, S.gnd = (0.14, 0.18, 0.30), (0.18, 0.24, 0.38), (0.06, 0.08, 0.12)
    rng = np.random.default_rng(21)
    for i in range(150):
        S.add(SPH, TRS((rng.uniform(-9, 9), rng.uniform(-4, 9), -9 - rng.uniform(0, 3)), s=rng.uniform(0.012, 0.034)), r((236, 240, 255), 1.0).but(cast=False))
    S.add(CYL, TRS((0, -1.10, 0), s=(1.35, 0.20, 1.2)), r((74, 118, 66)))
    ev_m(S, TRS((0, -1.0, 0), ry(-0.25), 1.15), True)
    y_ = norm((-0.35, -1.0, 0.06))
    for i in range(34):
        f = (t * 0.75 + rng.uniform()) % 1.0
        a = np.array((rng.uniform(-1.2, 2.4), 3.2, rng.uniform(-0.6, 1.0)))
        p = a + np.asarray(y_) * 4.4 * f
        q = p - np.asarray(y_) * 0.34
        S.add(CYL_LO, align(tuple(p), tuple(q), 0.014), r((130, 210, 255), 1.1).but(cast=False))
        S.add(SPH, TRS(tuple(p), s=0.030), r((220, 244, 255), 1.2).but(cast=False))
    return ciz(S, kc(u, (0.8, 0.6, 7.8), (0.5, 0.5, 7.3), (0, 0.10, 0), fov=46), t)


def sh_vuc(u, t):
    """vucudun icindeki dogal parcaciklar."""
    def ek(S):
        for i, q in enumerate(NOK):
            S.add(SPH, TRS((q[0], q[1] + 0.008 * math.sin(t * 2 + i), q[2]), s=0.0115 + 0.003 * math.sin(t * 4 + i * 1.7)), TUR)
    return govde(u, t, (-0.7, 2.05, 4.6), (-0.4, 1.98, 4.3), (0, 1.16, 0), ek, 36)


def sh_muz(u, t):
    S = hol(3.0)
    S.add(BOX, TRS((0, -0.92, 0), s=(3.4, 0.50, 1.8)), L.AHSAP)
    muzlar(S, TRS((-0.55, -0.02, 0.0), ry(0.25), 0.92))
    S.add(("m4_kase", lambda: m_lathe([(0, 0), (0.34, 0.0), (0.62, 0.30), (0.58, 0.31), (0.32, 0.05), (0, 0.05)], 72)), TRS((0.82, -0.67, 0)), r((214, 220, 224), 0, 0.4))
    rng = np.random.default_rng(2)
    for i in range(16):
        a, d = i * 2.4, 0.36 * math.sqrt((i % 9 + 0.5) / 9)
        ceviz(S, TRS((0.82 + d * math.cos(a), -0.46 + (0.13 if i > 8 else 0) + 0.05 * d, d * math.sin(a)), ry(rng.uniform(0, 6)) @ rx(rng.uniform(-0.5, 0.5)), 0.92))
    return ciz(S, kc(u, (0.8, 1.2, 7.4), (0.4, 1.0, 6.7), (0.08, -0.35, 0), fov=44), t)


def sh_kon(u, t):
    S = hol(3.6)
    S.add(BOX, TRS((0, -1.10, 0), s=(4.2, 0.20, 2.2)), r((74, 118, 66)))
    kongre(S, TRS((0, -1.0, 0), ry(0.10 * math.sin(t * 0.5)), 0.92))
    rng = np.random.default_rng(5)
    for i in range(26):
        f = (t * 0.35 + rng.uniform()) % 1.0
        S.add(SPH, TRS((rng.uniform(-1.7, 1.7), -0.8 + 1.5 * f, 0.72), s=0.030 * math.sin(math.pi * f) + 0.002), r((255, 206, 60), 1.0).but(cast=False))
    return ciz(S, kc(u, (-1.6, 1.1, 8.2), (-1.0, 1.0, 7.4), (0, -0.05, 0), fov=44), t)


def sh_uc(u, t):
    """uc esit dilim: ikisi radon ve toron."""
    S = hol(3.8)
    for i in range(3):
        k = sm(clamp01((u - 0.15 * i) / 0.45))
        c = (224, 132, 40) if i < 2 else (78, 104, 134)
        S.add(BOX, TRS((0, -0.72 + 0.86 * i, 0), s=(2.4 * k + 0.01, 0.80, 1.2)), r(c, 0.22 if i < 2 else 0.05))
        if k > 0.7:
            L.yazi(S, TRS((0, -0.72 + 0.86 * i, 0.62)), ("RADON", "TORON", "DİĞER")[i] if i == 2 else ("RADON + TORON", "GAZLARI")[1 - i], 0.24, L.KREM, font=XB)
    S.add(BOX, TRS((0, -1.17, 0), s=(2.8, 0.08, 1.5)), ko.KP.CELIK_KESIT)
    return ciz(S, kc(u, (1.3, 1.2, 8.6), (0.8, 1.0, 8.0), (0, 0.20, 0), fov=44), t)


def sh_kisi(u, t):
    """bir kisi, cevresinde dogal parcaciklar; yaninda tabela."""
    S = hol(3.6)
    S.add(CYL, TRS((0, -1.13, 0), s=(1.7, 0.14, 1.2)), r((74, 118, 66)))
    adam(S, -0.55, 0, 0.25, (46, 96, 150), y=-1.06)
    isin_noktalari(S, -0.55, 26, t, 1.0, 4)
    k = sm(clamp01((t - Z["sayi"] + 0.3) / 0.4))
    S.add(CYL, TRS((0.85, -0.5, 0), s=(0.035, 1.1, 0.035)), L.CEL)
    S.add(BOX, TRS((0.85, 0.30, 0), s=(1.30, 0.80, 0.07)), L.LACI)
    if k > 0.02:
        L.yazi(S, TRS((0.85, 0.40, 0.045), s=(k, k, 1)), "310", 0.40, L.KREM, font=XB)
        L.yazi(S, TRS((0.85, 0.09, 0.045), s=(k, k, 1)), "MİLİREM / YIL", 0.13, L.KREM, font=XB)
    return ciz(S, kc(u, (0.9, 0.9, 7.2), (0.5, 0.8, 6.6), (0.10, -0.12, 0), fov=44), t)


SHOTS = [(-1.0, sh_a1), (2.2, sh_a2), (Z["cun"] - 0.1, sh_a3), (Z["uz"] - 0.1, sh_uzay), (Z["top"] - 0.1, rd.sh_y3), (Z["vuc"] - 0.1, sh_vuc), (Z["muz"] - 0.1, sh_muz), (Z["gra"] - 0.1, sh_kon),
         (Z["peki"] - 0.1, rd.sh_e3), (Z["rad"] - 0.1, rd.sh_y4), (Z["dog"] - 0.1, sh_uc), (Z["ame"] - 0.1, sh_kisi), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["cun"] - 0.1, [("TUĞLA EVDE DAHA ÇOK", WHITE, 72, None), ("AMA BU DOĞAL", YES, 88, Z["ama"])])
    kutu(img, t, Z["cun"], Z["muz"] - 0.1, [("TUĞLADA DOĞAL URANYUM VAR", AMBER, 56, None), ("UZAY, TOPRAK, VÜCUDUMUZ", WHITE, 60, Z["uz"])])
    kutu(img, t, Z["muz"], Z["gra"] - 0.1, [("MUZ VE BREZİLYA CEVİZİ", AMBER, 64, None), ("DOĞAL OLARAK DAHA FAZLA", WHITE, 60, None)])
    kutu(img, t, Z["gra"], Z["peki"] - 0.1, [("AMERİKAN KONGRE BİNASI", WHITE, 62, None), ("GRANİT: ÇOĞU EVDEN FAZLA", AMBER, 58, Z["gra"] + 1.2)])
    kutu(img, t, Z["peki"], Z["ame"] - 0.1, [("EN BÜYÜK PAY", WHITE, 84, None), ("RADON VE TORON GAZI", AMBER, 70, Z["rad"] + 0.6)])
    kutu(img, t, Z["ame"], END0, [("DOĞADAN YILDA", WHITE, 82, None), ("ORTALAMA 310 MİLİREM", CYAN, 70, Z["sayi"])])


K.kur("render_tugla_ev_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
