#!/usr/bin/env python3
"""Gercekci 3D Short: Santralde acil durumun dort basamagi, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-incident-response
Modeller, renkler ve kisiler temsili.
"""
from maket4 import *
import render_acil_durum_bolgeleri_3d as ad
import render_siber_3d as si

NAME = "santralde-alarm-kac-basamak"
K = Kisa(NAME, vurgu=[('dört', 'basamağı'), 'eriyor', ('olağan', 'dışı'), 'beklenmiyor', 'alarm', 'Güvenlikte', ('saha', 'acil'), 'Halkı', ('genel', 'acil'), 'eriyor', 'Sızıntı', 'haberi', ('24', 'saat'), 'kanalda', 'takip'],
         kaynak=YAV + [("Olay müdahalesi bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(dor=zt("Dördüncüsünde"), bir=zt("Birinci"), dis=zt("Dışarıda"), iki=zt("İkinci"), guv=zt("Güvenlikte"), uc=zt("Üçüncüsü,"), hal=zt("Halkı"), dort=zt("Dördüncüsü,"), yak=zt("Yakıt", 2), siz=zt("Sızıntı,", 2), peki=zt("Peki"), amer=zt("Amerika'da"), saat=zt("24"))


def sh_a1(u, t): return basamak(u, t, (-1.6, 1.6, 8.6), (-1.0, 1.4, 7.9), (0, -0.25, 0), 0)
def sh_er1(u, t): return erime(u, t, (0.9, 1.0, 6.4), (0.6, 0.8, 5.8), (0, 0.10, 0), 0.15, 0.85)
def sh_b1(u, t): return basamak(u, t, (-2.0, 0.9, 6.4), (-1.6, 0.8, 5.9), (-0.75, -0.10, 0), 1)
def sh_b2(u, t): return basamak(u, t, (0.9, 1.2, 6.6), (0.4, 1.1, 6.1), (-0.35, 0.05, 0), 2)
def sh_b3(u, t): return basamak(u, t, (-1.0, 1.4, 6.8), (-0.5, 1.3, 6.3), (0.30, 0.25, 0), 3)
def sh_b4(u, t): return basamak(u, t, (1.8, 1.7, 7.0), (1.3, 1.6, 6.4), (0.75, 0.45, 0), 4)
def sh_er2(u, t): return erime(u, t, (-0.9, 0.9, 5.8), (-0.6, 0.7, 5.3), (0, 0.10, 0), 0.6, 1.0)


def sh_saat(u, t):
    """duvar saati ve gece gunduz nobet tutan iki kisi."""
    S = hol(3.8)
    S.add(CYL, TRS((0, 1.15, -1.0), rx(math.pi / 2), (0.92, 0.10, 0.92)), L.CEL)
    S.add(CYL, TRS((0, 1.15, -0.96), rx(math.pi / 2), (0.84, 0.08, 0.84)), r((236, 236, 230)))
    for i in range(12):
        a = i * math.pi / 6
        S.add(BOX, TRS((0.70 * math.sin(a), 1.15 + 0.70 * math.cos(a), -0.91), rz(-a), (0.035, 0.13, 0.02)), KOYU_)
    for h, w, hz in ((0.42, 0.06, 0.55), (0.62, 0.04, 6.6)):
        a = 0.6 + t * hz
        S.add(BOX, TRS((0.5 * h * math.sin(a), 1.15 + 0.5 * h * math.cos(a), -0.89), rz(-a), (w, h, 0.02)), r((30, 40, 60)))
    S.add(SPH, TRS((0, 1.15, -0.88), s=0.05), r((204, 60, 44)))
    S.add(BOX, TRS((0, -0.45, -0.25), s=(2.9, 0.08, 0.8)), L.AHSAP)
    for x in (-1.3, 1.3):
        S.add(BOX, TRS((x, -0.83, -0.25), s=(0.08, 0.74, 0.7)), L.AHSAP)
    for x, c in ((-0.72, (34, 74, 120)), (0.72, (120, 62, 44))):
        dizustu(S, TRS((x, -0.41, -0.22), s=0.62), t + x)
        doz.insan(S, TRS((x + 0.03, -1.2, 0.45), ry(math.pi)), ust=srgb(c), alt=srgb((36, 40, 56)), uzun_kol=True, eller=((-0.16, 0.90, 0.46), (0.16, 0.90, 0.46)))
    return ciz(S, kc(u, (1.5, 1.3, 7.8), (1.1, 1.2, 7.2), (0, 0.25, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (Z["dor"] - 0.1, sh_er1), (Z["bir"] - 0.1, sh_b1), (Z["dis"] - 0.1, ad.sh_a1), (Z["iki"] - 0.1, sh_b2), (Z["guv"] - 0.1, si.sh_alarm), (Z["uc"] - 0.1, sh_b3), (Z["hal"] - 0.1, si.sh_guv),
         (Z["dort"] - 0.1, sh_b4), (Z["yak"] - 0.1, sh_er2), (Z["siz"] - 0.1, ad.harita_plani(ad.m_ruz1, 1.0, Z["siz"] - 2.0)), (Z["peki"] - 0.1, si.sh_tel), (Z["amer"] - 0.1, si.sh_ekip), (Z["saat"] - 0.6, sh_saat), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["bir"] - 0.1, [("AMERİKA'DA 4 BASAMAK", WHITE, 72, None), ("4: YAKIT ERİYEBİLİR", KIRMIZI_Y, 72, Z["dor"])])
    kutu(img, t, Z["bir"], Z["iki"] - 0.1, [("1. OLAĞAN DIŞI OLAY", YES, 72, None), ("ÖNEMLİ SIZINTI BEKLENMEZ", WHITE, 58, Z["dis"])])
    kutu(img, t, Z["iki"], Z["uc"] - 0.1, [("2. ALARM", AMBER, 96, None), ("GÜVENLİKTE CİDDİ DÜŞÜŞ", WHITE, 62, Z["guv"])])
    kutu(img, t, Z["uc"], Z["dort"] - 0.1, [("3. SAHA ACİL DURUMU", (255, 160, 70), 72, None), ("KORUYAN SİSTEMDE ARIZA", WHITE, 62, Z["hal"])])
    kutu(img, t, Z["dort"], Z["siz"] - 0.1, [("4. GENEL ACİL DURUM", KIRMIZI_Y, 72, None), ("YAKIT ERİYEBİLİR", WHITE, 68, Z["yak"])])
    kutu(img, t, Z["siz"], Z["peki"] - 0.1, [("SIZINTI", KIRMIZI_Y, 96, None), ("ÇEVREYE ULAŞABİLİR", WHITE, 72, None)])
    kutu(img, t, Z["peki"], END0, [("HABERİ KİM BEKLİYOR?", WHITE, 72, None), ("24 SAAT AÇIK MERKEZ", CYAN, 74, Z["saat"] - 0.4)])


K.kur("render_alarm_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
