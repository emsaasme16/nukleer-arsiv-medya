#!/usr/bin/env python3
"""Gercekci 3D Short: Santral cevresinde neden inek sutu olculur?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Environmental Monitoring at Nuclear Power Plants" (Ocak 2021)
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-environmental-monitoring-at-nuclear-power-plants
Numuneler, harita ve mesafeler temsilidir.
"""
from maket import *
import render_santral_insaat_3d as ins

NAME = "santral-cevresinde-neden-sut-olculur"
K = Kisa(NAME, vurgu=[('inek', 'sütü'), 'neden', ('az', 'radyoaktif'), 'izlemek', ('balık', 'süt'), 'hepsinden', ('bağımsız', 'doğruluyor'), 'ne', ('mil', 'ölçülemiyor'), '1,5', 'her', 'herkes', 'kanalda', 'takip'],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Environmental Monitoring notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(peki=zt("Peki"), san=zt("Santraller"), bu=zt("Bu"), hava=zt("Hava"), gol=zt("göl"), icme=zt("içme"), bal=zt("balık"), sut=zt("süt"), kiyi=zt("kıyı"), hep=zt("Hepsinden"), bag=zt("Bağımsız"),
         son=zt("Sonuç"), amer=zt("Amerikan"), gen=zt("genellikle"), olc=zt("ölçülemiyor"), yak=zt("yaklaşık"), rap=zt("Raporlar"), inte=zt("İnternette"))
YES = (126, 232, 110)
AX, AZ = -66.0, 78.0


def mera(u, t, e0, e1, g0, fov=46):
    S = Sahne()
    sk.ortam(S)
    o = np.array((AX, 0, AZ), float)
    cam = kc(u, tuple(o + e0), tuple(o + e1), tuple(o + g0), fov=fov, near=0.15, far=9000)
    sk.santral_sahne(S, t, goz=cam.eye)
    S.ssao = 0.2
    inek(S, TRS((AX, 0.05, AZ)), t)
    inek(S, TRS((AX + 3.4, 0.05, AZ - 6.0), ry(2.6)), t + 1.7)
    # sut gugumu ve olcer
    S.add(("mk_gug", lambda: m_lathe([(0, 0), (0.17, 0), (0.18, 0.03), (0.18, 0.34), (0.11, 0.44), (0.11, 0.52), (0.13, 0.54), (0.13, 0.57), (0, 0.57)], 64)), TRS((AX + 0.75, 0.05, AZ + 0.95)), Mat(srgb((176, 182, 188)), 0.35, 0.7))
    S.add(BOX, TRS((AX + 0.05, 0.20, AZ + 1.05), s=(0.62, 0.30, 0.40)), L.AHSAP)
    doz.dedektor(S, TRS((AX + 0.08, 0.35, AZ + 1.05), ry(0.1), 1.25), 0.12 + 0.04 * math.sin(t * 3))
    S.shadow_box = ((AX, 0.6, AZ), 3.4)
    return ciz(S, cam, t)


def sh_a1(u, t): return mera(u, t, (1.0, 1.75, 6.7), (0.7, 1.6, 6.0), (0.24, 0.95, 0))
def sh_a2(u, t): return mera(u, t, (0.8, 1.05, 4.0), (0.6, 0.95, 3.6), (0.38, 0.36, 0.95), fov=44)


AD = (("HAVA", "hava"), ("GÖL SUYU", "gol"), ("İÇME SUYU", "icme"), ("BALIK", "bal"), ("SÜT", "sut"), ("ÇAMUR", "kiyi"))


def balik(S, T):
    m = Mat(srgb((120, 142, 156)), 0.35, 0.3)
    S.add(SPH, T @ TRS(s=(0.50, 0.19, 0.11)), m)
    S.add(SPH, T @ TRS((0, -0.05, 0), s=(0.46, 0.15, 0.112)), r((198, 204, 200), 0, 0.5))
    for a in (0.6, -0.6):
        S.add(SPH, T @ TRS((-0.56, 0.13 * (1 if a > 0 else -1), 0), rz(-a), (0.19, 0.065, 0.025)), m)
    S.add(SPH, T @ TRS((0.02, 0.18, 0), rz(-0.25), (0.19, 0.08, 0.02)), m)
    S.add(SPH, T @ TRS((0.34, 0.05, 0.080), s=0.030), r((14, 14, 16), 0, 0.2))


def numune(u, t, e0, e1, g0, hepsi=False, fov=46):
    S = ko.hol(((0, 0.6, 0), 5.0), 1.0)
    KD = Mat(srgb((88, 98, 112)), 0.85)
    for i, (ad, z) in enumerate(AD):
        x, y0, zz = (i % 3 - 1) * 1.25, (1.32, 0.02)[i // 3], (-1.0, 0.3)[i // 3]
        S.add(BOX, TRS((x, (y0 - 1.2) / 2, zz), s=(1.18, y0 + 1.2, 1.1)), KD)
        S.add(BOX, TRS((x, y0 - 0.17, zz + 0.57), s=(1.14, 0.27, 0.05)), L.LACI)
        L.yazi(S, TRS((x, y0 - 0.17, zz + 0.605)), ad, 0.172, L.KREM, font=XB)
        k = 1.0 if hepsi else sm(clamp01((t - Z[z] + 0.12) / 0.28))
        if k < 0.02:
            continue
        T = TRS((x, y0, zz + 0.1), ry(0.25 * math.sin(t * 0.8 + i)), 0.80 * k)
        if i == 0:                                                       # hava filtresi: pervaneli ornekleyici
            S.add(BOX, T @ TRS((0, 0.30, 0), s=(0.62, 0.60, 0.40)), r((196, 170, 60)))
            S.add(CYL, T @ TRS((0, 0.33, 0.21), rx(math.pi / 2), (0.23, 0.05, 0.23)), r((40, 46, 54)))
            S.add(CYL, T @ TRS((0, 0.33, 0.24), rx(math.pi / 2), (0.18, 0.03, 0.18)), r((214, 214, 206)))
            S.add(CYL, T @ TRS((0, 0.74, 0), s=(0.05, 0.28, 0.05)), L.CEL)
        elif i in (1, 2, 4):
            sise(S, T, {1: (58, 118, 132), 2: (120, 176, 204), 4: (232, 230, 220)}[i])
        elif i == 3:
            S.add(BOX, T @ TRS((0, 0.05, 0), s=(1.25, 0.06, 0.50)), r((206, 210, 212)))
            balik(S, T @ TRS((0.05, 0.27, 0.02)))
        else:
            S.add(CYL, T @ TRS((0, 0.10, 0), s=(0.46, 0.20, 0.46)), r((196, 200, 204)))
            S.add(SPH, T @ TRS((0, 0.19, 0), s=(0.41, 0.17, 0.41)), Mat(srgb((92, 70, 50)), 0.8, pat="beton", scale=4.0))
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=4.0), t)


def sh_n1(u, t): return numune(u, t, (1.1, 1.9, 9.0), (0.6, 1.7, 8.5), (0, 0.84, -0.3))
def sh_n2(u, t): return numune(u, t, (-1.0, 1.7, 8.8), (-0.6, 1.6, 8.4), (0, 0.84, -0.3), hepsi=True)


def sh_lab(u, t):
    S = Sahne()
    doz.lab_ortam(S)
    doz.lab(S)
    doz.insan(S, TRS((-0.15, 0, -0.85)), ust=srgb((90, 110, 130)), onluk=True, sac=(0.05, 0.035, 0.03), eller=((-0.22, 1.02, 0.42), (0.22, 1.02, 0.42)))
    sise(S, TRS((-0.55, 0.905, 0.12), s=0.36), (232, 230, 220))
    sise(S, TRS((-0.88, 0.905, 0.02), s=0.36), (58, 118, 132))
    doz.dedektor(S, TRS((0.48, 0.905, 0.14), ry(-0.15), 1.25), 0.15 + 0.05 * math.sin(t * 2.4))
    return ciz(S, kc(u, (0.8, 1.75, 4.1), (0.5, 1.7, 3.6), (-0.10, 1.34, 0), fov=44, dur=4.0), t)


def harita(u, t, e0, e1, g0, k=1.0, fov=46):
    """masada temsili harita: ortada santral, solan halkalar, 1 mil cemberi."""
    S = ko.hol(((0, 0, 0), 4.0), 1.0)
    S.add(("mk_dsk", lambda: m_lathe([(0, 0), (1, 0), (1, 1), (0, 1)], 180, smooth=False)), TRS((0, -0.50, 0), s=(2.05, 0.16, 2.05)), L.AHSAP)
    S.add(("mk_dsk", lambda: m_lathe([(0, 0), (1, 0), (1, 1), (0, 1)], 180, smooth=False)), TRS((0, -0.35, 0), s=(1.96, 0.04, 1.96)), r((92, 120, 82), 0, 0.95))
    S.add(CYL, TRS((0, -0.85, 0), s=(0.35, 0.72, 0.35)), L.AHSAP)
    maket(S, TRS((0.0, -0.31, 0), s=0.52))
    for q in range(4):
        f = (t * 0.35 + q / 4) % 1.0
        S.add(("mk_hal2", lambda: m_torus(1.0, 0.012, 128, 10)), TRS((0, -0.28, 0), s=0.45 + 1.05 * f), r((255, 170, 60), 0.9 * (1 - f)).but(alpha=max(0.02, 0.9 * (1 - f) ** 1.5), cast=False))
    if k > 0.02:
        S.add(("mk_mil", lambda: m_torus(1.55, 0.035, 160, 12)), TRS((0, -0.28, 0), s=k), r((80, 200, 240), 0.8))
        S.add(CYL, TRS((1.30, -0.05, 0.84), s=(0.022, 0.50, 0.022)), L.CEL)
        T = TRS((1.30, 0.32, 0.84), ry(0.12), 0.80 * k)
        S.add(BOX, T @ TRS(s=(0.98, 0.42, 0.05)), L.LACI)
        L.yazi(S, T @ TRS((0, 0, 0.04)), "1 MİL", 0.30, L.KREM, font=XB)
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=4.0), t)


def sh_h1(u, t): return harita(u, t, (1.2, 3.5, 7.8), (0.8, 3.2, 7.2), (0.05, -0.15, 0.1), k=sm(clamp01((t - Z["gen"]) / 0.5)))
def sh_h2(u, t): return harita(u, t, (2.6, 2.4, 6.2), (2.2, 2.2, 5.8), (0.35, -0.05, 0.2))


def sh_s1(u, t): return sk.dis_sahne(t, sk.orbit(u, 0.75, 0.06, 165, 155, 62, 58, (18, 22, -4), 46), gorunur=0.0)      # bina plani; kule buhari radyoaktif sanilmasin
def sh_s2(u, t): return sk.dis_sahne(t, sk.orbit(u, 0.95, -0.05, 420, 400, 120, 115, (-20, 40, -110), 50), gorunur=0.0)


def _d(bas, buyuk, alt, s, h):
    f = lambda u, t: s8.dosya(u, t, bas, buyuk, alt, (0.28 * s, 1.05, 0.84), (0.18 * s, 0.98, 0.74), (0, 0.14, -0.06), h)
    f.__name__ = "d_" + bas[:4]
    return f


sh_d1 = _d("ÇEVRE RAPORU", "HER YIL", "YAYIMLANIR", 1, 0.100)


def sh_pc(u, t):
    """dizustu bilgisayarda rapor sayfasi (temsili)."""
    S = Sahne()
    doz.lab_ortam(S)
    doz.lab(S)
    T = TRS((0, 0.905, 0.05))
    S.add(BOX, T @ TRS((0, 0.012, 0.10), s=(0.62, 0.024, 0.42)), r((120, 126, 134)))
    S.add(BOX, T @ TRS((0, 0.026, 0.06), s=(0.54, 0.004, 0.20)), r((36, 40, 46)))
    E = T @ TRS((0, 0.02, -0.11), rx(-0.22))
    S.add(BOX, E @ TRS((0, 0.22, 0), s=(0.62, 0.42, 0.018)), r((44, 48, 56)))
    S.add(BOX, E @ TRS((0, 0.22, 0.011), s=(0.57, 0.37, 0.003)), r((222, 226, 230), 0.35))
    S.add(BOX, E @ TRS((0, 0.355, 0.014), s=(0.57, 0.10, 0.003)), r((26, 70, 130), 0.3))
    L.yazi(S, E @ TRS((0, 0.355, 0.017)), "ÇEVRE RAPORU", 0.058, L.KREM, font=XB)
    k = clamp01(u / 1.0)
    for i in range(6):
        h = (0.10, 0.07, 0.12, 0.06, 0.09, 0.05)[i] * sm(clamp01(k * 2 - i * 0.15))
        S.add(BOX, E @ TRS((-0.20 + i * 0.08, 0.075 + h / 2, 0.014), s=(0.05, max(0.002, h), 0.003)), r((40, 130, 190), 0.3))
    return ciz(S, kc(u, (0.45, 1.60, 2.05), (0.3, 1.52, 1.80), (0, 1.11, 0), fov=42), t)


SHOTS = [(-1.0, sh_a1), (Z["peki"] - 0.1, sh_a2), (Z["san"] - 0.1, sh_s1), (Z["bu"] - 0.1, sh_s2), (Z["hava"] - 0.1, sh_n1), (Z["hep"] - 0.1, sh_n2), (Z["bag"] - 0.1, sh_lab),
         (Z["son"] - 0.1, sk.sh_nrc1), (Z["amer"] - 0.1, sh_h1), (Z["yak"] - 0.4, sh_h2), (Z["rap"] - 0.1, sh_d1), (Z["inte"] - 0.1, sh_pc), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["san"] - 0.1, [("SANTRALİN YANINDA", WHITE, 74, None), ("SÜT NEDEN ÖLÇÜLÜR?", AMBER, 76, None)])
    kutu(img, t, Z["san"], Z["hava"] - 0.1, [("ÇEVREYE AZ MİKTARDA", WHITE, 72, None), ("RADYOAKTİF MADDE ÇIKAR", AMBER, 64, None), ("İZLEMEK ZORUNLU", CYAN, 76, Z["bu"])])
    kutu(img, t, Z["hava"], Z["bag"] - 0.1, [("NELER ÖLÇÜLÜYOR?", CYAN, 80, None)])
    kutu(img, t, Z["bag"], Z["son"] - 0.1, [("BAĞIMSIZ LABORATUVAR", WHITE, 68, None), ("ÖLÇÜMÜ DOĞRULAR", YES, 78, None)])
    kutu(img, t, Z["son"], Z["rap"] - 0.1, [("SONUÇ NE?", WHITE, 84, None), ("GENELLİKLE 1 MİL (1,5 KM)", CYAN, 62, Z["gen"]), ("ÖTEDE ÖLÇÜLEMİYOR", AMBER, 74, Z["olc"])])
    kutu(img, t, Z["rap"], END0, [("RAPORLAR HER YIL", WHITE, 78, None), ("HERKESE AÇIK", YES, 86, Z["inte"])])


K.kur("render_sut_olcumu_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
