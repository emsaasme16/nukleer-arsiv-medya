#!/usr/bin/env python3
"""Gercekci 3D Short: Isinlama tesisinde neden havuz var?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-commercial-irradiators
Modeller, renkler ve kisiler temsili.
"""
from maket3 import *
import render_isinlanmis_yiyecek_3d as iy

NAME = "isinlama-tesisinde-neden-havuz-var"
K = Kisa(NAME, vurgu=[('havuzun', 'kimse'), ('kobalt', '60'), ('Gama', 'öldürüyor'), 'bandıyla', ('yükseliyor', 'ışınlanıyor'), 'tutuyor', ('beton', 'duvarlar'), 'radyoaktif', 'Hayır', ('50',), 'kanalda', 'takip'],
         kaynak=YAV + [("Commercial Irradiators notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(cik=zt("çıkınca"), met=zt("Metalin"), gam=zt("Gama"), mik=zt("mikroplarla"), bah=zt("Baharatlar"), tas=zt("taşıma"), kob=zt("Kobalt", 2), uru=zt("ürünler"), son=zt("sonra"), su=zt("Su"), hav=zt("havadayken"), kal=zt("kalın"),
         peki=zt("Peki"), hay=zt("Hayır"), amer=zt("Amerika'da"), elli=zt("50"))


def hv(u, t, e0, e1, g0, k, isin=0.0, uyari=0.0, fov=46):
    S = hol(3.8)
    havuz(S, t, k, isin, uyari)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return hv(u, t, (1.3, 1.7, 8.6), (0.9, 1.4, 7.8), (0, 0.15, 0), 0.0)
def sh_a2(u, t): return hv(u, t, (-1.2, 1.4, 8.8), (-0.8, 1.3, 8.4), (0, 0.55, 0), sm(clamp01(u / 1.5)), 0.0, 1.0, 48)
def sh_m1(u, t): return hv(u, t, (0.7, 0.4, 5.6), (0.4, 0.2, 5.0), (0, -0.35, 0), 0.0, 0.0, 0.0, 44)
def sh_y1(u, t): return hv(u, t, (1.4, 1.5, 9.0), (1.0, 1.4, 8.5), (0, 0.55, 0), sm(clamp01(u / 1.3)), 0.0, 1.0, 48)
def sh_y2(u, t): return hv(u, t, (-1.3, 1.5, 9.0), (-0.9, 1.4, 8.5), (0, 0.50, 0), 1 - sm(clamp01((u - 0.1) / 1.4)), 0.0, 0.6, 48)
def sh_su(u, t): return hv(u, t, (0.9, 0.7, 6.6), (0.6, 0.5, 6.1), (0, -0.20, 0), 0.0, 1.0, 0.0, 44)


def sh_urun(u, t):
    """baharat, meyve, tibbi malzeme."""
    S = hol(3.6)
    S.add(BOX, TRS((0, -0.92, 0), s=(3.7, 0.50, 1.5)), L.AHSAP)
    for i, (x, c) in enumerate(((-1.42, (196, 70, 30)), (-0.98, (216, 160, 40)), (-1.20, (120, 84, 44)))):
        z = 0.30 if i < 2 else -0.25
        S.add(("m3_cnk", lambda: m_lathe([(0, 0), (0.13, 0), (0.24, 0.16), (0.215, 0.16), (0.12, 0.03), (0, 0.03)], 48)), TRS((x, -0.67, z), s=1.05), BET)
        S.add(SPH, TRS((x, -0.545, z), s=(0.21, 0.13, 0.21)), r(c, 0.02, 0.95))
    iy.I.kap(S, TRS((0, -0.67, 0.05), ry(0.15), 0.42))
    S.add(BOX, TRS((1.22, -0.40, -0.20), ry(-0.2), (0.86, 0.54, 0.44)), r((226, 230, 232)))
    for a, b in ((0.34, 0.11), (0.11, 0.34)):
        S.add(BOX, TRS((1.22, -0.40, -0.20), ry(-0.2)) @ TRS((0, 0, 0.225), s=(a, b, 0.01)), r((206, 48, 40), 0.1))
    Q = TRS((1.16, -0.62, 0.40), ry(0.25))
    S.add(CYL, Q @ TRS((0, 0, 0), rz(math.pi / 2), (0.055, 0.50, 0.055)), Mat(srgb((206, 224, 232)), 0.2))
    S.add(CYL, Q @ align((-0.25, 0, 0), (-0.48, 0, 0), 0.007), L.CEL)
    S.add(CYL, Q @ align((0.25, 0, 0), (0.42, 0, 0), 0.022), r((70, 130, 190)))
    S.add(CYL, Q @ TRS((0.43, 0, 0), rz(math.pi / 2), (0.055, 0.02, 0.055)), r((70, 130, 190)))
    return ciz(S, kc(u, (0.9, 1.5, 8.0), (0.5, 1.3, 7.4), (0, -0.05, 0), fov=44), t)


def sh_duvar(u, t):
    """isin kalin duvarda durur; arkadaki kisi korunur."""
    S = hol(4.0)
    S.add(BOX, TRS((0.25, 0.10, 0), s=(0.95, 2.6, 2.0)), Mat(srgb((160, 160, 154)), 0.9, pat="beton", scale=1.5))
    S.add(BOX, TRS((0.25, 0.10, 1.005), s=(0.95, 2.6, 0.01)), Mat(srgb((150, 148, 140)), 0.95, pat="beton", scale=3.0))
    for i in range(6):
        S.add(CYL, TRS((-1.55 + 0.09 * i, 0.05, 0.5), s=(0.032, 0.9, 0.032)), Mat(srgb((176, 186, 196)), 0.35, 0.5, emi=(0.03, 0.18, 0.34)))
    for y in (-0.44, 0.54):
        S.add(BOX, TRS((-1.32, y, 0.5), s=(0.62, 0.06, 0.14)), L.CEL)
    S.add(CYL, TRS((-1.32, -0.83, 0.5), s=(0.05, 0.74, 0.05)), L.CEL)
    for i in range(16):
        f = (t * 0.6 + i * 0.37) % 1.0
        y = -0.5 + 0.075 * i
        x = -0.98 + 0.74 * f
        k = 1.0 if f < 0.85 else 1 - (f - 0.85) / 0.15
        S.add(SPH, TRS((x, y, 0.62), s=0.048 * k + 0.001), r((120, 255, 140), 1.0).but(cast=False))
    adam(S, 1.45, 0.35, -0.5, (60, 110, 150))
    return ciz(S, kc(u, (0.5, 1.1, 9.0), (0.25, 1.0, 8.5), (0, 0.18, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (Z["cik"] - 0.5, sh_a2), (Z["met"] - 0.1, sh_m1), (Z["gam"] - 0.1, ds("METALİN ADI", "KOBALT-60", "GAMA KAYNAĞI", 1, 0.088)), (Z["mik"] - 0.1, iy.sh_k3), (Z["bah"] - 0.1, sh_urun), (Z["tas"] - 0.1, iy.sh_b1),
         (Z["kob"] - 0.1, sh_y1), (Z["uru"] - 0.1, iy.sh_o3), (Z["son"] - 0.1, sh_y2), (Z["su"] - 0.1, sh_su), (Z["hav"] - 0.4, sh_duvar), (Z["peki"] - 0.1, iy.sh_a2), (Z["hay"] - 0.1, iy.sh_y2),
         (Z["amer"] - 0.1, ds("AMERİKA'DA YAKLAŞIK", "50 TESİS", "IŞINLAMA", -1, 0.105)), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["met"] - 0.1, [("METAL SUDAN ÇIKINCA", WHITE, 72, None), ("ODA BOŞ OLMALI", AMBER, 88, Z["cik"] + 0.3)])
    kutu(img, t, Z["met"], Z["bah"] - 0.1, [("KOBALT-60", CYAN, 92, None), ("MİKROBU ÖLDÜRÜR", AMBER, 80, Z["mik"])])
    kutu(img, t, Z["bah"], Z["kob"] - 0.1, [("BAHARAT, MEYVE", WHITE, 82, None), ("TIBBİ MALZEME", CYAN, 84, Z["bah"] + 1.4)])
    kutu(img, t, Z["kob"], Z["su"] - 0.1, [("YÜKSEL, IŞINLA", WHITE, 82, None), ("HAVUZA GERİ İN", CYAN, 82, Z["son"])])
    kutu(img, t, Z["su"], Z["peki"] - 0.1, [("SUDA: SU KORUR", CYAN, 80, None), ("HAVADA: KALIN DUVAR", AMBER, 74, Z["hav"])])
    kutu(img, t, Z["peki"], Z["amer"] - 0.1, [("ÜRÜN RADYOAKTİF Mİ?", WHITE, 74, None), ("HAYIR", YES, 100, Z["hay"])])
    kutu(img, t, Z["amer"], END0, [("AMERİKA'DA", WHITE, 84, None), ("YAKLAŞIK 50 TESİS", AMBER, 80, Z["elli"])])


K.kur("render_isinlama_havuzu_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
