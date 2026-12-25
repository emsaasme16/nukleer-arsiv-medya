#!/usr/bin/env python3
"""Gercekci 3D Short: Cernobil'de kac kisi radyasyon hastasi oldu?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-biological-effects-of-radiation
Modeller, renkler ve kisiler temsili.
"""
from maket4 import *
import render_cernobil_tahliye_3d as ct

NAME = "cernobilde-kac-kisi-radyasyon-hastasi-oldu"
K = Kisa(NAME, vurgu=[('134', 'kişi'), ('çalışanları', 'itfaiyecilerdi'), "28'i", 'nedir', 'hücreleri', 'organlar', ('yüksekse', 'erken'), ('80', 'bin'), ('310', 'milirem'), 'onarabiliyor', 'kanalda', 'takip'],
         kaynak=YAV + [("Radyasyonun etkileri bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(yuz=zt("134"), bun=zt("Bunlar"), itf=zt("itfaiyecilerdi"), yir=zt("28'i"), peki=zt("Peki"), cok=zt("Çok"), oka=zt("O"), org=zt("organlar"), doz=zt("Doz", 2), bel=zt("belirtiler"), ald=zt("Aldıkları"), sek=zt("80"), dog=zt("Doğadan"), uc=zt("310"), dus=zt("Düşük", 2), ona=zt("onarabiliyor"))


def kisiler(u, t, e0, e1, kayip, fov=44):
    """134 kucuk figur; 28'i kararir."""
    S = hol(4.2)
    S.add(BOX, TRS((0, -1.10, 0), s=(3.1, 0.18, 4.1)), r((50, 62, 80)))
    rng = np.random.default_rng(28)
    sec = set(rng.permutation(134)[:28].tolist())

    def f(i):
        if i >= 134:
            return (0, 0, 0), 0, 0
        g = sm(clamp01((u + 0.55 - 0.0045 * i) / 0.25)) if not kayip else 1.0
        if kayip and i in sec:
            q = sm(clamp01((u - 0.25 - 0.012 * (i % 30)) / 0.5))
            return tuple(int(a + (b - a) * q) for a, b in zip((236, 170, 60), (46, 46, 54))), 0.13, 1.0
        return (236, 170, 60), 0.13, g
    kalabalik(S, 11, 13, f, 0.255, 0.29, y=-1.0, s=1.2)
    return ciz(S, kc(u, e0, e1, (0, -0.68, 0), fov=fov), t)


def sh_134(u, t): return kisiler(u, t, (0.9, 3.7, 7.9), (0.6, 3.5, 7.4), False)
def sh_28(u, t): return kisiler(u, t, (-1.0, 3.7, 7.8), (-0.6, 3.4, 7.2), True)


def sh_kim(u, t):
    """santral calisani (beyaz) ve itfaiyeci (kask)."""
    S = hol(3.6)
    S.add(CYL, TRS((0, -1.12, 0), s=(1.7, 0.16, 1.2)), r((58, 72, 92)))
    doz.insan(S, TRS((-0.62, -1.04, 0), ry(0.22)), ust=srgb((226, 228, 230)), alt=srgb((206, 208, 212)), uzun_kol=True)
    S.add(SPH, TRS((-0.62, 0.685, 0.0), s=(0.135, 0.105, 0.150)), r((240, 240, 240)))
    S.add(CYL, TRS((-0.62, 0.655, 0.01), s=(0.150, 0.018, 0.168)), r((240, 240, 240)))
    doz.insan(S, TRS((0.62, -1.04, 0), ry(-0.22)), ust=srgb((60, 58, 52)), alt=srgb((60, 58, 52)), uzun_kol=True)
    for y in (0.02, 0.22):
        S.add(CYL, TRS((0.62, y, 0), s=(0.205, 0.035, 0.150)), r((236, 206, 60), 0.35))
    S.add(SPH, TRS((0.62, 0.685, 0.0), s=(0.135, 0.105, 0.150)), r((196, 44, 36), 0.05, 0.4))
    S.add(CYL, TRS((0.62, 0.655, 0.01), s=(0.165, 0.018, 0.185)), r((196, 44, 36), 0.05, 0.4))
    return ciz(S, kc(u, (0.7, 0.9, 6.2), (0.4, 0.85, 5.7), (0, 0.10, 0), fov=44), t)


def sh_soru(u, t):
    def ek(S):
        for i, q in enumerate(NOK):
            S.add(SPH, TRS((q[0], q[1], q[2]), s=0.010 + 0.004 * math.sin(t * 5 + i)), r((255, 90, 50), 1.0))
    return govde(u, t, (0.7, 2.0, 4.4), (0.4, 1.92, 4.0), (0, 1.16, 0), ek, 36)


def sh_h1(u, t): return doku(u, t, (0.9, 0.9, 6.4), (0.5, 0.8, 5.7), lambda i, u: sm(clamp01((u - 0.5 - 0.07 * ((i * 7) % 28)) / 0.5)) * (1.0 if (i * 7) % 28 < 14 else 0.0))
def sh_h2(u, t): return doku(u, t, (-0.9, 1.0, 6.6), (-0.5, 0.9, 6.2), lambda i, u: 1.0 if (i * 7) % 28 < 14 else sm(clamp01((u - 0.05 * ((i * 7) % 28 - 14)) / 0.4)) * (1.0 if (i * 7) % 28 < 25 else 0.0))
def sh_h3(u, t): return doku(u, t, (0.7, 0.9, 6.0), (0.4, 0.8, 5.5), lambda i, u: 0.55 * (1 - sm(clamp01((t - Z["ona"] + 0.5) / 0.9))) if i in (8, 14, 19) else 0.0, 0.25, onar=True)


def sh_org(u, t):
    """organ bolgeleri kizarir."""
    def ek(S):
        a = 0.6 + 0.4 * math.sin(t * 5)
        for p, s in (((-0.07, 1.30, 0.03), (0.055, 0.10, 0.05)), ((0.07, 1.30, 0.03), (0.055, 0.10, 0.05)), ((0.045, 1.13, 0.045), (0.06, 0.042, 0.035)), ((0.0, 1.01, 0.04), (0.10, 0.065, 0.05))):
            S.add(SPH, TRS(p, None, s), r((230, 70, 50), 0.35 + 0.35 * a).but(cast=False))
        S.particle((0, 1.16, 0.08), 0.42, (1.0, 0.25, 0.12, 0.15 * a), kind=0, add=True)
    return govde(u, t, (-0.6, 1.9, 3.5), (-0.4, 1.8, 3.1), (0, 1.20, 0), ek, 36)


def sh_erken(u, t):
    """iki cizgi: yuksek dozda belirti cok daha erken."""
    S = hol(4.0)
    for y, c, h, ad_ in ((0.55, (214, 60, 46), 0.75, "YÜKSEK DOZ"), (-0.60, (222, 160, 50), 2.05, "DAHA DÜŞÜK DOZ")):
        S.add(BOX, TRS((0, y - 0.22, 0), s=(3.4, 0.07, 0.5)), L.CEL)
        q = min(h, 1.25 * max(0.0, u - 0.1))
        S.add(BOX, TRS((-1.6 + q / 2, y - 0.14, 0.02), s=(q + 0.01, 0.10, 0.36)), r(c, 0.45))
        S.add(SPH, TRS((-1.6 + q, y - 0.06, 0.02), s=0.12 + (0.05 + 0.02 * math.sin(t * 8) if q >= h else 0)), r(c, 0.9 if q >= h else 0.3))
        S.add(BOX, TRS((-0.65, y + 0.30, 0), s=(1.95, 0.36, 0.05)), r((44, 56, 74)))
        L.yazi(S, TRS((-0.65, y + 0.30, 0.035)), ad_, 0.185, L.KREM, font=XB)
    S.add(BOX, TRS((0, -1.12, 0), s=(3.8, 0.12, 1.0)), ko.KP.CELIK_KESIT)
    for x in (-1.66, 1.66):
        S.add(BOX, TRS((x, -0.30, -0.10), s=(0.08, 1.7, 0.2)), r((58, 72, 92)))
    return ciz(S, kc(u, (0.9, 0.9, 8.0), (0.5, 0.8, 7.4), (0, 0.0, 0), fov=44), t)


def sh_kiyas(u, t):
    """gercek oran: 80.000'e karsi 310."""
    S = hol(4.4)
    H = 2.9
    S.add(BOX, TRS((-0.95, -1.13, 0), s=(1.62, 0.16, 1.5)), ko.KP.CELIK_KESIT)
    S.add(BOX, TRS((0.95, -1.13, 0), s=(1.62, 0.16, 1.5)), ko.KP.CELIK_KESIT)
    S.add(BOX, TRS((-0.95, -1.05 + H / 2, 0), s=(1.42, H, 1.2)), r((204, 56, 44), 0.18))
    L.yazi(S, TRS((-0.95, 1.36, 0.62)), "80.000", 0.33, L.KREM, font=XB)
    k = sm(clamp01((t - Z["uc"] + 0.3) / 0.4))
    h = H * 310 / 80000
    S.add(BOX, TRS((0.95, -1.05 + h / 2, 0), s=(1.42, h, 1.2)), r((96, 220, 120), 0.8))
    if k > 0.02:
        S.add(BOX, TRS((0.95, -0.40, 0.1), s=(1.30 * k, 0.56 * k, 0.06)), r((34, 104, 84), 0.1))
        L.yazi(S, TRS((0.95, -0.40, 0.14), s=(k, k, 1)), "310", 0.40, L.KREM, font=XB)
    return ciz(S, kc(u, (0.8, 1.2, 9.6), (0.4, 1.1, 9.0), (0, 0.55, 0), fov=46), t)


SHOTS = [(-1.0, ct.sh_p1), (Z["yuz"] + 0.5, sh_134), (Z["bun"] - 0.1, sh_kim), (Z["yir"] - 0.1, sh_28), (Z["peki"] - 0.1, sh_soru), (Z["cok"] - 0.1, sh_h1), (Z["oka"] - 0.1, sh_h2), (Z["org"] - 0.1, sh_org), (Z["doz"] - 0.1, sh_erken),
         (Z["ald"] - 0.1, ds("EN DÜŞÜK DOZ", "80.000", "MİLİREM", 1, 0.105)), (Z["dog"] - 0.1, sh_kiyas), (Z["dus"] - 0.1, sh_h3), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["bun"] - 0.1, [("ÇERNOBİL", WHITE, 92, None), ("134 KİŞİ HASTALANDI", AMBER, 76, Z["yuz"])])
    kutu(img, t, Z["bun"], Z["yir"] - 0.1, [("SANTRAL ÇALIŞANLARI", WHITE, 72, None), ("VE İTFAİYECİLER", AMBER, 80, Z["itf"])])
    kutu(img, t, Z["yir"], Z["peki"] - 0.1, [("28 KİŞİ", KIRMIZI_Y, 96, None), ("İLK 3 AYDA ÖLDÜ", WHITE, 80, None)])
    kutu(img, t, Z["peki"], Z["doz"] - 0.1, [("RADYASYON HASTALIĞI", WHITE, 70, None), ("HÜCRELER ÖLÜYOR", KIRMIZI_Y, 80, Z["cok"] + 0.9)])
    kutu(img, t, Z["doz"], Z["ald"] - 0.1, [("DOZ YÜKSEKSE", WHITE, 84, None), ("BELİRTİ ERKEN ÇIKAR", AMBER, 74, Z["bel"])])
    kutu(img, t, Z["ald"], Z["dus"] - 0.1, [("EN AZ 80.000 MİLİREM", KIRMIZI_Y, 70, None), ("ABD'DE DOĞADAN YILDA 310", YES, 56, Z["uc"])])
    kutu(img, t, Z["dus"], END0, [("DÜŞÜK DOZDA", WHITE, 84, None), ("VÜCUT ONARABİLİYOR", YES, 74, Z["ona"])])


K.kur("render_cernobil_hasta_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
