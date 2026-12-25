#!/usr/bin/env python3
"""Gercekci 3D Short: Santral yakininda kanser riski daha mi cok?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-analysis-of-cancer-risks-in-populations-near-nuclear-facilities
Modeller, renkler ve kisiler temsili.
"""
from maket4 import *
import render_komsu_doz_3d as kd
import render_acil_durum_bolgeleri_3d as ad

NAME = "santral-yakininda-kanser-daha-mi-cok"
K = Kisa(NAME, vurgu=['kanser', ('çok', 'az'), 'endişeleniyor', "1990'da", 'aynıydı', ('ayrıntılı', 'çalışma'), 'durduruldu', 'zordu', 'neden', ('büyük', 'insan', 'grupları'), 'taşınıyor', 'kanalda', 'takip'],
         kaynak=YAV + [("Santral çevresinde kanser riski notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(kan=zt("kanser"), san=zt("Santraller"), ins=zt("İnsanlar"), yil=zt("1990'da"), kans=zt("Kanserden"), ayni=zt("aynıydı"), y10=zt("2010'da"), ama=zt("Ama"), cun=zt("Çünkü"), peki=zt("Peki"), cok=zt("Çok", 2), bes=zt("büyük", 2), ust=zt("Üstelik"))
INS = [(66, 110, 168), (176, 92, 66), (84, 140, 96), (190, 150, 60), (120, 92, 150)]


def sh_ins(u, t):
    """endiseli komsular; arkada kucuk santral maketi."""
    S = hol(3.8)
    S.add(BOX, TRS((0, -1.14, 0), s=(4.0, 0.12, 2.6)), r((74, 118, 66)))
    maket(S, TRS((0.55, -1.08, -0.95), None, 0.95))
    for x, z, a, c in ((-1.15, 0.45, 0.5, (150, 84, 66)), (-0.45, 0.72, 0.15, (72, 104, 92)), (0.98, 0.62, -0.45, (54, 84, 138))):
        adam(S, x, z, a, c, y=-1.08)
    return ciz(S, kc(u, (-1.2, 1.0, 8.0), (-0.8, 0.9, 7.3), (0, -0.10, 0), fov=44), t)


def sh_oran(u, t):
    """iki esit sutun: yakinda reaktor var / yok."""
    S = hol(4.2)
    sutun(S, -0.95, 1.75, clamp01((u + 0.1) / 0.7), (60, 130, 190), "VAR", None, hs=0.36)
    sutun(S, 0.95, 1.75, clamp01((u - 0.1) / 0.7), (60, 130, 190), "YOK", None, hs=0.36)
    maket(S, TRS((-0.95, 0.70, 0), None, 0.52))
    ev_m(S, TRS((0.95, 0.70, 0), ry(-0.2), 0.55), False)
    k = sm(clamp01((t - Z["ayni"] + 0.15) / 0.35))
    if k > 0.02:
        for y in (-0.10, 0.10):
            S.add(BOX, TRS((0, y, 0.75), s=(0.42 * k, 0.085, 0.06)), r((126, 232, 110), 0.8))
    return ciz(S, kc(u, (0.8, 1.2, 8.8), (0.4, 1.1, 8.2), (0, 0.15, 0), fov=46), t)


def sh_zor(u, t):
    """iki sonuc birbirine cok yakin: pano ve soru isareti."""
    S = hol(4.0)
    S.add(BOX, TRS((0, -1.13, 0), s=(3.4, 0.14, 1.5)), ko.KP.CELIK_KESIT)
    for x in (-1.2, 1.2):
        S.add(CYL, TRS((x, -0.55, -0.05), s=(0.08, 1.05, 0.08)), L.CEL)
    S.add(BOX, TRS((0, 0.35, 0), s=(3.0, 1.75, 0.10)), r((36, 48, 68)))
    S.add(BOX, TRS((0, 1.02, 0.06), s=(2.9, 0.34, 0.02)), r((44, 84, 160)))
    L.yazi(S, TRS((0, 1.02, 0.08)), "SONUÇ", 0.24, L.KREM, font=XB)
    for i in range(6):
        h = 0.62 + 0.16 * math.sin(i * 2.1) + 0.05 * math.sin(t * 1.6 + i * 1.7)
        S.add(BOX, TRS((-1.22 + 0.24 * i, -0.42 + h / 2, 0.08), s=(0.15, h, 0.05)), r((70, 150, 210) if i % 2 else (150, 170, 190), 0.25))
    L.yazi(S, TRS((0.82, 0.18, 0.08), s=1.0 + 0.04 * math.sin(t * 3)), "?", 0.95, r((255, 190, 60), 0.5), font=XB)
    return ciz(S, kc(u, (-0.9, 0.9, 7.6), (-0.5, 0.8, 7.0), (0, 0.10, 0), fov=44), t)


def sh_az(u, t):
    """kucuk grup: tek renkli figur."""
    S = hol(3.8)
    S.add(CYL, TRS((0, -1.10, 0), s=(1.5, 0.18, 1.2)), r((58, 72, 92)))
    kalabalik(S, 5, 3, lambda i: ((255, 130, 40), 0.6, 1.0) if i == 7 else ((112, 132, 156), 0.05, 1.0), 0.50, 0.55, y=-1.0, s=2.4)
    return ciz(S, kc(u, (0.9, 1.3, 7.0), (0.6, 1.2, 6.4), (0, -0.42, 0), fov=42), t)


def sh_grup(u, t):
    """grup buyur: yuzlerce figur."""
    S = hol(4.4)
    S.add(BOX, TRS((0, -1.10, 0), s=(4.6, 0.18, 4.2)), r((58, 72, 92)))
    def f(i):
        x, z = i % 21 - 10, i // 21 - 8
        d = max(abs(x) * 0.8, abs(z))
        k = sm(clamp01((u - 0.4 - 0.16 * d) / 0.4)) if d > 1.7 else 1.0
        return (INS[(i * 7 + i // 5) % 5], 0.05, k) if i % 71 else ((255, 130, 40), 0.7, k)
    kalabalik(S, 21, 17, f, 0.205, 0.225, y=-1.0, s=1.0)
    q = sm(clamp01(u / 3.2))
    return ciz(S, kc(q * 3.2, (0.6, 1.8, 5.2), (1.0, 3.2, 8.2), (0, -0.70, 0), fov=44, dur=3.2), t)


def sh_tas(u, t):
    """tasinma: ev, kutular ve giden kamyon."""
    S = hol(4.0)
    S.add(BOX, TRS((0, -1.12, 0), s=(4.4, 0.16, 2.4)), r((74, 118, 66)))
    S.add(BOX, TRS((0, -1.03, 0.72), s=(4.4, 0.03, 0.80)), Mat(srgb((62, 64, 68)), 0.95))
    ev_m(S, TRS((-1.05, -1.04, -0.35), ry(0.18), 0.95), True)
    x = 0.40 + 0.26 * max(0.0, u - 0.3)
    z = 0.72
    S.add(BOX, TRS((x, -0.42, z), s=(1.15, 0.80, 0.62)), r((232, 232, 226)))
    S.add(BOX, TRS((x, -0.42, z + 0.315), s=(0.90, 0.16, 0.01)), r((214, 120, 40), 0.1))
    S.add(BOX, TRS((x + 0.82, -0.52, z), s=(0.42, 0.58, 0.58)), r((54, 98, 160)))
    S.add(BOX, TRS((x + 0.90, -0.38, z), s=(0.28, 0.22, 0.60)), r((34, 44, 58), 0.05, 0.3))
    for a in (-0.38, 0.72):
        for b in (-0.27, 0.27):
            S.add(CYL, TRS((x + a, -0.88, z + b), rx(math.pi / 2), (0.145, 0.10, 0.145)), KOYU_)
            S.add(BOX, TRS((x + a, -0.88, z + b * 1.21), rz(-t * 3), (0.18, 0.03, 0.02)), L.CEL)
    for i, (a, b, s) in enumerate(((-0.42, 0.10, 0.24), (-0.16, 0.16, 0.20), (-0.36, 0.10, 0.18))):
        S.add(BOX, TRS((a, -1.04 + s / 2 + (0.24 if i == 2 else 0), b), ry(0.3 * i), s), r((186, 142, 90)))
    return ciz(S, kc(u, (0.6, 1.4, 10.2), (0.4, 1.3, 9.5), (0.10, -0.10, 0), fov=44), t)


SHOTS = [(-1.0, ad.sh_a1), (Z["kan"] - 0.1, kd.sh_k1), (Z["san"] - 0.1, ad.sh_a2), (Z["ins"] - 0.1, sh_ins), (Z["yil"] - 0.7, ds("BÜYÜK RAPOR", "1990", "KANSERDEN ÖLÜM ORANI", 1, 0.170)), (Z["kans"] - 0.1, sh_oran), (Z["y10"] - 0.1, ds("DAHA AYRINTILI", "2010", "YENİ ÇALIŞMA İSTENDİ", -1, 0.170)),
         (Z["ama"] - 0.1, dy("YENİ ÇALIŞMA", "2015", "DURDURULDU", 1, 0.170)), (Z["cun"] - 0.1, sh_zor), (Z["peki"] - 0.1, sh_az), (Z["bes"] - 0.5, sh_grup), (Z["ust"] - 0.1, sh_tas), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["san"] - 0.1, [("SANTRALE YAKIN YAŞAMAK", WHITE, 62, None), ("KANSER RİSKİNİ ARTIRIR MI?", AMBER, 58, Z["kan"])])
    kutu(img, t, Z["san"], Z["yil"] - 0.7, [("ÇOK AZ RADYASYON SALIYOR", WHITE, 58, None), ("İNSANLAR ENDİŞELİ", AMBER, 78, Z["ins"])])
    kutu(img, t, Z["yil"] - 0.6, Z["y10"] - 0.1, [("1990 RAPORU", WHITE, 88, None), ("ÖLÜM ORANI AYNI", YES, 84, Z["ayni"] - 0.2)])
    kutu(img, t, Z["y10"], Z["peki"] - 0.1, [("2010: YENİ ÇALIŞMA", WHITE, 74, None), ("2015: DURDURULDU", KIRMIZI_Y, 78, Z["ama"])])
    kutu(img, t, Z["peki"], Z["ust"] - 0.1, [("NEDEN ZOR?", AMBER, 92, None), ("ÇOK İNSAN GEREKİYOR", WHITE, 72, Z["bes"] - 0.4)])
    kutu(img, t, Z["ust"], END0, [("İNSANLAR TAŞINIYOR", CYAN, 76, None)])


K.kur("render_kanser_risk_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
