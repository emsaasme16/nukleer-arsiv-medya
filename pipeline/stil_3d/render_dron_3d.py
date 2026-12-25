#!/usr/bin/env python3
"""Gercekci 3D Short: Santralin ustunde dron ucarsa ne olur?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, "Drones and Nuclear Power Plant Security"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/drones-and-nuclear-power-plant-security
Yerlesim, kisiler ve belgeler temsili; gercek bir tesisin guvenlik duzeni gosterilmez.
"""
from maket2 import *
import render_sahte_saldiri_3d as ss
import render_deprem_tasarimi_3d as dp
import render_mufettis_3d as mf

NAME = "santralin-ustunde-dron-ucarsa-ne-olur"
K = Kisa(NAME, vurgu=['dron', 'vuramıyor', ('düşürme', 'yok'), 'bildirim', "2024'te", ('dört', 'federal'), 'kısıtlandı', 'sağlam', ('kasırgaya', 'depreme'), ('silahlı', 'algılayan'), 'kanalda', 'takip'],
         kaynak=YAV + [("Drones and Security notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(guv=zt("Güvenlik"), cun=zt("Çünkü"), ust=zt("üstünden"), bun=zt("Bunun"), kur=zt("kural"), hab=zt("Haber"), n1=zt("Kurulu'na"), n2=zt("havacılık"), n3=zt("federal"), n4=zt("yerel"), baz=zt("Bazı"),
         peki=zt("Peki"), san=zt("Santraller"), hor=zt("hortuma"), dep=zt("depreme"), ic=zt("İçeride"), fiz=zt("fiziksel"), izi=zt("izinsiz"))
AX, AZ = ss.AX, ss.AZ


def sh_a1(u, t):
    def ek(S):
        dron(S, TRS((AX + 0.25 + 0.5 * math.sin(u * 0.8), 4.0 + 0.10 * math.sin(t * 2.2), AZ + 1.0 - 0.8 * u), ry(math.pi + 0.35) @ rx(0.10), 1.5), t)
        S.shadow_box = ((AX, 2.5, AZ), 6.0)
    return dis(u, t, (AX + 1.2, 3.1, AZ + 7.6), (AX + 0.9, 3.2, AZ + 6.6), (AX + 0.5, 4.3, AZ - 4), ek, 50)


def sh_a2(u, t):
    def ek(S):
        dron(S, TRS((AX + 0.75, 3.05 + 0.08 * math.sin(t * 2.2), AZ - 1.2), ry(0.5), 1.0), t)
        ss.koruma(S, TRS((AX - 0.45, 0.05, AZ + 1.4), ry(math.pi - 0.45)))
        ss.koruma(S, TRS((AX - 1.35, 0.05, AZ + 0.6), ry(math.pi - 0.65)))
        S.shadow_box = ((AX, 1.5, AZ), 5.0)
    return dis(u, t, (AX + 0.9, 1.35, AZ + 7.4), (AX + 0.7, 1.35, AZ + 6.7), (AX + 0.05, 2.25, AZ), ek, 44)


def sh_ust(u, t):
    def ek(S):
        dron(S, TRS((-6 + 5 * u, 74, 44 - 3 * u), ry(1.9) @ rx(0.10), 7.0), t)
    return dis(u, t, (-52, 88, 112), (-47, 86, 106), (8, 60, 10), ek, 48)


def sh_tel(u, t):
    """gorevli telsizle bildirir."""
    S = ko.hol(((0, 0, 0), 3.4), 1.0)
    doz.insan(S, TRS((-0.25, -1.2, 0.2), ry(0.25)), ust=srgb((36, 62, 108)), alt=srgb((30, 36, 50)), uzun_kol=True, eller=((-0.20, 0.98, 0.16), (0.13, 1.50, 0.24)))
    H_ = TRS((-0.25, -1.2, 0.2), ry(0.25))
    S.add(SPH, H_ @ TRS((0, 1.755, -0.005), s=(0.108, 0.065, 0.118)), r((36, 62, 108)))
    S.add(CYL, H_ @ TRS((0, 1.735, 0.09), s=(0.085, 0.012, 0.085)), r((36, 62, 108)))
    S.add(BOX, H_ @ TRS((0.13, 1.56, 0.27), rx(-0.15), (0.07, 0.17, 0.045)), KOYU_)
    S.add(CYL, H_ @ TRS((0.155, 1.72, 0.26), s=(0.008, 0.20, 0.008)), KOYU_)
    for q in range(3):
        f = (t * 0.7 + q / 3) % 1.0
        S.add(("mk_dlg2", lambda: m_torus(1.0, 0.030, 72, 10)), H_ @ TRS((0.155, 1.84, 0.26), rx(math.pi / 2), 0.08 + 0.42 * f), r((90, 200, 255), 0.9).but(alpha=max(0.02, 0.9 * (1 - f)), cast=False))
    return ciz(S, kc(u, (0.7, 0.6, 5.0), (0.45, 0.55, 4.5), (-0.15, 0.22, 0), fov=44), t)


def sh_dort2(u, t): return sh_dort(u, t, ((-1.6, 1.0, 8.6), (-1.1, 0.95, 8.0)))


def sh_dort(u, t, k2=((0.8, 1.6, 10.2), (0.4, 1.5, 9.6))):
    """haber merkezden dort kuruma gider."""
    S = ko.hol(((0, 0.6, 0), 5.0), 1.0)
    S.add(CYL, TRS((0, -1.12, 0.6), s=(0.75, 0.16, 0.75)), r((66, 78, 94)))
    maket(S, TRS((0.05, -1.04, 0.6), s=0.55), kule=False)
    for i, (x, y, ad, w) in enumerate(((-1.02, 2.25, "NRC", 1.7), (1.02, 2.25, "FAA", 1.7), (-1.02, 0.95, "FBI", 1.7), (1.02, 0.95, "YEREL POLİS", 1.8))):
        k = sm(clamp01((t - Z["n%d" % (i + 1)] + 0.35) / 0.35))
        h = 0.42 if len(ad) < 4 else 0.24
        S.add(BOX, TRS((x, y, -0.8), s=(w, 0.92, 0.07)), r((40, 52, 70)))
        if k > 0.02:
            S.add(BOX, TRS((x, y, -0.75), s=(w * k, 0.92 * k, 0.05)), r((34, 104, 178), 0.15))
            L.yazi(S, TRS((x, y, -0.71), s=(k, k, 1)), ad, h, L.KREM, font=XB)
            for q in range(5):
                f = (t * 0.9 + q / 5) % 1.0
                p = np.array((0, -0.45, 0.6)) * (1 - f) + np.array((x * 0.75, y - 0.45, -0.6)) * f
                S.add(SPH, TRS(tuple(p), s=0.045), r((255, 190, 70), 1.0))
    return ciz(S, kc(u, *k2, (0, 0.78, 0), fov=46 if k2[0][0] > 0 else 52, dur=4.0), t)


def sh_yasak(u, t):
    """santralin ustunde kisitli bolge: dron sinirda durur."""
    S = ko.hol(((0, 0.6, 0), 4.6), 1.0)
    S.add(CYL, TRS((0, -1.12, 0), s=(1.9, 0.16, 1.9)), r((88, 122, 70), 0, 0.95))
    maket(S, TRS((0.05, -1.04, 0), s=0.92))
    k = sm(clamp01(u / 0.5))
    S.add(SPH, TRS((0, -1.0, 0), s=(1.72 * k, 1.95 * k, 1.72 * k)), Mat(srgb((230, 70, 44)), 0.8, alpha=0.20, emi=(0.10, 0.02, 0.01), cast=False))
    for y, b in ((-1.02, 1.72), (0.0, 1.47), (0.62, 0.95)):
        S.add(("mk_hal3", lambda: m_torus(1.0, 0.012, 120, 8)), TRS((0, y, 0), s=max(0.02, b * k)), r((240, 80, 50), 0.9))
    x = 1.22 + 0.9 * (1 - sm(clamp01(u / 0.9)))
    dron(S, TRS((x, 1.02 + 0.04 * math.sin(t * 3), 0.55), ry(-1.2) @ rx(0.05), 0.75), t)
    return ciz(S, kc(u, (-1.0, 1.7, 9.0), (-0.5, 1.6, 8.5), (0.08, 0.05, 0), fov=46), t)


def sh_hortum(u, t):
    S = ko.hol(((0, 0.8, 0), 5.0), 0.95)
    S.add(CYL, TRS((0, -1.12, 0), s=(2.1, 0.16, 1.9)), r((88, 122, 70), 0, 0.95))
    maket(S, TRS((0.55, -1.04, 0.1), s=0.95), kule=False)
    c = np.array((-1.05 + 0.35 * sm(u / 2.0), -1.0, -0.35))
    rng = np.random.default_rng(8)
    for i in range(900):
        h = rng.uniform() ** 0.8
        q = 0.10 + 0.75 * h ** 1.7
        a = rng.uniform(0, 6.28) + t * (7.5 - 4.5 * h)
        p = c + (math.cos(a) * q + 0.16 * math.sin(h * 5 + t * 1.5), 3.6 * h, math.sin(a) * q)
        g = 0.42 + 0.22 * rng.uniform()
        S.particle(tuple(p), 0.13 + 0.26 * h, (g, g * 1.02, g * 1.06, 0.20), kind=1, seed=i * 0.7, rot=a)
    for i in range(14):
        a = t * 6.0 + i * 0.9
        S.add(BOX, TRS(tuple(c + (math.cos(a) * (0.28 + 0.03 * i), 0.18 + 0.13 * i, math.sin(a) * (0.28 + 0.03 * i))), ry(a * 2) @ rx(a), (0.08, 0.02, 0.05)), r((96, 78, 58)))
    return ciz(S, kc(u, (0.9, 1.3, 9.2), (0.6, 1.2, 8.6), (0, 0.42, 0), fov=46), t)


def sh_engel(u, t):
    """beton bariyerler ve tel cit."""
    def ek(S):
        for i in range(7):
            x = AX - 4.8 + i * 1.6
            S.add(BOX, TRS((x, 0.42, AZ - 1.0), s=(1.45, 0.72, 0.30)), BET)
            S.add(BOX, TRS((x, 0.60, AZ - 0.845), s=(1.45, 0.14, 0.01)), r((226, 176, 40), 0.05))
        for i in range(25):
            S.add(CYL_LO, TRS((AX - 6 + 0.5 * i, 1.5, AZ - 3.0), s=(0.03, 2.9, 0.03)), L.CEL)
        for y in np.arange(0.2, 2.9, 0.16):
            S.add(CYL_LO, align((AX - 6, y, AZ - 3.0), (AX + 6, y, AZ - 3.0), 0.008), L.CEL)
        S.shadow_box = ((AX, 1.0, AZ - 1), 7.0)
    return dis(u, t, (AX + 2.2, 1.9, AZ + 5.4), (AX + 1.7, 1.8, AZ + 4.7), (AX, 1.45, AZ - 2), ek, 48)


def sh_kamera(u, t):
    """izinsiz girisi algilayan sistem: ekran ve uyari."""
    S = ko.hol(((0, 0.2, 0), 3.2), 0.95)
    for x in (-0.98, 0.98):
        S.add(BOX, TRS((x, -0.80, -0.08), s=(0.12, 0.90, 0.08)), L.CEL)
        S.add(BOX, TRS((x, -1.17, 0.0), s=(0.9, 0.06, 0.6)), L.CEL)
    a = 0.5 + 0.5 * math.sin(t * 7)
    for i, x in enumerate((-0.98, 0.98)):
        for j, y in enumerate((0.05, 1.12)):
            S.add(BOX, TRS((x, y, -0.05), s=(1.84, 0.98, 0.08)), KOYU_)
            S.add(BOX, TRS((x, y, -0.005), s=(1.72, 0.86, 0.01)), r((34, 58, 66), 0.35))
            for q in range(10):
                S.add(BOX, TRS((x - 0.80 + q * 0.178, y - 0.02, 0.004), s=(0.014, 0.44, 0.004)), r((130, 160, 160), 0.4))
            for q in range(3):
                S.add(BOX, TRS((x, y - 0.18 + q * 0.17, 0.004), s=(1.70, 0.010, 0.004)), r((130, 160, 160), 0.4))
            if i == 1 and j == 0:
                px = x - 0.25 + 0.12 * u
                S.add(BOX, TRS((px, y - 0.06, 0.010), s=(0.11, 0.34, 0.004)), r((255, 150, 60), 0.8))
                S.add(SPH, TRS((px, y + 0.17, 0.010), s=(0.065, 0.075, 0.006)), r((255, 150, 60), 0.8))
                for sx, sy, w, h in ((0, 0.30, 0.42, 0.02), (0, -0.28, 0.42, 0.02), (-0.21, 0.01, 0.02, 0.58), (0.21, 0.01, 0.02, 0.58)):
                    S.add(BOX, TRS((px + sx, y + sy, 0.014), s=(w, h, 0.004)), r((255, 60, 40), 0.4 + 0.6 * a))
    return ciz(S, kc(u, (-0.9, 1.2, 9.4), (-0.6, 1.1, 8.9), (0, 0.85, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (Z["guv"] - 0.1, sh_a2), (Z["cun"] - 0.1, ds("HAVA ARACI DÜŞÜRME", "YETKİ YOK", "SANTRAL GÜVENLİĞİ", 1, 0.074)), (Z["ust"] - 0.1, sh_ust), (Z["bun"] - 0.1, sh_tel),
         (Z["kur"] - 0.2, ds("YENİ KURAL", "2024", "BİLDİRİM ZORUNLU", -1, 0.150)), (Z["hab"] - 0.1, sh_dort), (Z["n3"] - 0.4, sh_dort2), (Z["baz"] - 0.1, sh_yasak), (Z["peki"] - 0.1, sk.sh_reaktor), (Z["san"] - 0.1, sh_hortum), (Z["dep"] - 0.2, dp.sh_a1),
         (Z["ic"] - 0.1, ss.sh_asker), (Z["fiz"] - 0.1, sh_engel), (Z["izi"] - 0.2, sh_kamera), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["guv"] - 0.1, [("SANTRALİN ÜSTÜNDE DRON", AMBER, 66, None)])
    kutu(img, t, Z["guv"], Z["cun"] - 0.1, [("SANTRALİN ÜSTÜNDE DRON", WHITE, 64, None), ("AMA VURAMIYORLAR", AMBER, 82, None)])
    kutu(img, t, Z["cun"], Z["bun"] - 0.1, [("DÜŞÜRME", WHITE, 86, None), ("YETKİSİ YOK", (255, 110, 86), 96, Z["ust"])])
    kutu(img, t, Z["bun"], Z["hab"] - 0.1, [("BİLDİRMEK ZORUNLU", CYAN, 78, None), ("2024'TEN BERİ", WHITE, 80, Z["kur"])])
    kutu(img, t, Z["hab"], Z["baz"] - 0.1, [("HABER 4 YERE GİDER", AMBER, 78, None)])
    kutu(img, t, Z["baz"], Z["peki"] - 0.1, [("BAZI SANTRALLERDE", WHITE, 76, None), ("UÇUŞ KISITLI", AMBER, 92, None)])
    kutu(img, t, Z["peki"], Z["ic"] - 0.1, [("BİNA NE KADAR SAĞLAM?", WHITE, 68, None), ("KASIRGA, HORTUM, DEPREM", YES, 62, Z["san"])])
    kutu(img, t, Z["ic"], END0, [("SİLAHLI EKİP", WHITE, 78, None), ("ENGEL + ALGILAMA", CYAN, 80, Z["fiz"])])


K.kur("render_dron_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
