#!/usr/bin/env python3
"""Gercekci 3D Short: Radyum boyali saat neden parlardi? (radyum-boyali-saat-neden-parlardi.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Radium"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-radium
Atolye, saat, siseler ve kisiler temsilidir; gercek kisi ya da marka yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_radyum_saat_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import bardak as B
import render_santral_80_yil_3d as s8
import render_sogutma_kulesi_3d as sk
L = s8.L
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)          # buyuk rakamlarda kenar puruzsuz

NAME = "radyum-boyali-saat-neden-parlardi"
K = Kisa(NAME,
         vurgu=["karanlıkta", "radyoaktifti.", "radyumdu.", "1898'de", "moda", "sağlığa", "1920'lerde", "dudaklarına", "kanseri", "radyum", "güvenli", "2009'da", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Backgrounder on Radium", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(kar=zt("karanlıkta"), ama=zt("Ama"), boy=zt("Boyanın"), cur=zt("Curie'lerin"), kisa=zt("Kısa"), sag=zt("Sağlığa"), y20=zt("1920'lerde"), saat=zt("saat", 2),
         fir=zt("Fırçanın"), dud=zt("dudaklarına"), son=zt("Sonra"), tar=zt("Tarih"), zam=zt("Zamanla"), amer=zt("Amerikan"), den=zt("denetimini"), iki=zt("2009'da"))
PAR = lambda k: Mat(srgb((150, 168, 120)), 0.8, emi=(0.20 * k, 0.72 * k, 0.26 * k))
KADR = Mat(srgb((26, 27, 30)), 0.9)
FILD = Mat(srgb((196, 190, 172)), 0.7)


def ms(u, t, e0, e1, g0, g1=None, gun=0.06, k=1.0, fov=46, dur=3.0):
    S = Sahne()
    B.ortam(S, gun)
    B.oda(S)
    B.saat(S, TRS((0, 1.36, 0), ry(0.12)), k, 10, 9.3, (t * 1.0) % 60)
    if k > 0.3:
        S.light((0.1, 1.5, 1.3), 3.4, (0.35, 1.0, 0.45), 0.55 * k * (1 - 0.7 * gun))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def sh_a1(u, t): return ms(u, t, (0.5, 1.9, 6.2), (0.3, 1.7, 5.4), (0, 1.40, 0), gun=0.16)
def sh_a2(u, t): return ms(u, t, (-1.5, 1.9, 4.5), (-0.8, 1.8, 4.1), (0, 1.68, 0), gun=0.04)
def sh_gun(u, t): return ms(u, t, (1.5, 2.2, 5.6), (0.9, 2.0, 5.2), (0, 1.36, 0), gun=0.9, k=0.0)
def sh_son(u, t): return ms(u, t, (-0.4, 1.8, 5.4), (0.2, 1.7, 6.0), (0, 1.40, 0), gun=0.08, dur=4.0)


# ----------------------------------------------------------------- kadran, firca, boya kabi (birimsiz; kadran yaricapi 1)
def kadran(S, T, n, guc=1.0):
    """yatay kadran: ilk n rakam boyanmis."""
    S.add(("rs_kad", lambda: m_lathe([(0, 0), (1.04, 0), (1.10, 0.03), (1.10, 0.09), (1.04, 0.10), (1.0, 0.06), (0, 0.06)], 96)), T, KADR)
    S.add(("rs_cer", lambda: m_torus(1.07, 0.035, 96, 10)), T @ TRS((0, 0.085, 0)), B.PIRINC)
    P = T @ TRS((0, 0.065, 0), rx(-math.pi / 2))
    for h in range(1, 13):
        a = h * math.pi / 6
        x, y = math.sin(a) * 0.76, math.cos(a) * 0.76
        s = str(h)
        m = PAR(guc) if h <= n else FILD.but(col=tuple(c * 0.28 for c in FILD.col))
        for j, c in enumerate(s):
            S.add(("ub_rk" + c, lambda c=c: B._rakam(c)), P @ TRS((x + (j - (len(s) - 1) / 2) * 0.135, y - 0.105, 0.012), s=(0.20, 0.21, 0.10)), m)


def firca(S, uc, yon, ince=1.0, boya=1.0):
    uc, d = np.asarray(uc, float), np.asarray(norm(yon), float)
    r = 0.045 + 0.040 * (1 - ince)
    S.add(("rs_kil", lambda: m_lathe([(0.0, 0.0), (0.30, 0.12), (0.72, 0.42), (0.95, 0.75), (1.0, 1.0)], 24)), align(tuple(uc), tuple(uc + d * 0.34), r) @ TRS((0, -0.5, 0)), PAR(0.8 * boya))
    S.add(CYL, align(tuple(uc + d * 0.33), tuple(uc + d * 0.62), 0.062), B.PIRINC)
    S.add(CYL, align(tuple(uc + d * 0.60), tuple(uc + d * 3.2), 0.055), Mat(srgb((120, 52, 40)), 0.45))


def kap(S, T, guc=1.0):
    S.add(("rs_kap", lambda: m_lathe([(0, 0), (0.42, 0), (0.50, 0.08), (0.50, 0.44), (0.44, 0.44), (0.44, 0.34)], 64)), T, FILD)
    S.add(CYL, T @ TRS((0, 0.33, 0), s=(0.445, 0.02, 0.445)), PAR(guc))


def tezgah(u, t, e0, e1, g0, n=4, boyama=True, gun=0.30, fov=42, ince=1.0, dur=3.0, kaldir=0.0):
    S = Sahne()
    B.ortam(S, gun, ((0, 0.4, 0), 3.2))
    B.oda(S)
    nn = n + min(3.0, u / 0.9) if boyama else n
    kadran(S, np.eye(4), int(nn))
    kadran(S, TRS((-2.5, 0, -0.9), ry(0.4)), 12, 0.9)
    kadran(S, TRS((2.5, 0, -1.2), ry(-0.3)), 12, 0.9)
    kap(S, TRS((1.75, 0, 0.75)))
    a = (int(nn) + 1) * math.pi / 6
    p = np.array([math.sin(a) * 0.76 + 0.05 * math.sin(t * 6), 0.10 + kaldir, -math.cos(a) * 0.76 + 0.07 * math.cos(t * 5)])
    firca(S, p, (0.62, 0.72, 0.55), ince)
    S.light((0.6, 1.2, 1.0), 3.2, (0.45, 1.0, 0.5), 0.35)
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=dur), t)


def sh_p1(u, t): return tezgah(u, t, (-0.6, 2.7, 3.2), (-0.3, 2.4, 2.8), (0.2, 0.1, 0), n=1)
def sh_p2(u, t): return tezgah(u, t, (2.3, 1.5, 3.0), (2.0, 1.2, 2.4), (1.6, 0.25, 0.55), n=5, boyama=False)
def sh_p3(u, t): return tezgah(u, t, (-1.3, 2.5, 2.9), (-1.0, 2.2, 2.6), (0.1, 0.25, 0), n=2)
def sh_f1(u, t): return tezgah(u, t, (-1.2, 1.35, 3.3), (-0.9, 1.25, 2.9), (-0.20, 0.85, 0.35), n=7, boyama=False, ince=sm(clamp01((u - 0.4) / 0.9)), kaldir=0.38)


# ----------------------------------------------------------------- eski vitrin
CAMK = [Mat(srgb(c), 0.25, 0.0) for c in ((96, 54, 26), (40, 74, 62), (54, 60, 96))]
KUTU = [Mat(srgb(c), 0.9, 0.0, pat="kagit", scale=3.0) for c in ((150, 60, 48), (56, 96, 92), (176, 140, 70))]


def m_etiket(txt="RADYUM", h=0.135, r=0.464):
    """siseye sarilan yazi: duz harf agi silindire bukulur."""
    m, _ = L.m_yazi(txt, "Poppins-ExtraBold.ttf")
    v = np.array(m, np.float32).copy()
    a, z = v[:, 0] * h / r, r + 0.004 + v[:, 2] * h * 0.2
    n = v[:, 3:6].copy()
    v[:, 0], v[:, 1], v[:, 2] = z * np.sin(a), v[:, 1] * h, z * np.cos(a)
    v[:, 3], v[:, 5] = n[:, 0] * np.cos(a) + n[:, 2] * np.sin(a), -n[:, 0] * np.sin(a) + n[:, 2] * np.cos(a)
    return v


def vitrin(u, t, e0, e1, g0, fov=48):
    S = Sahne()
    B.ortam(S, 0.75, ((0, 2.6, 0), 6.0))
    S.add(BOX, TRS((0, 3, -1.3), s=(14, 14, 0.2)), B.AHSAP_K)
    for j in range(4):
        y = -1.6 + 2.5 * j
        S.add(BOX, TRS((0, y - 0.1, 0), s=(14, 0.2, 2.4)), B.AHSAP)
        for i in range(-4, 5):
            x, q = i * 1.35, (i + 2 * j) % 3
            T = TRS((x, y, 0.1 + 0.12 * ((i + j) % 2)), ry(0.05 * math.sin(i * 2.1 + j)))
            if q < 2:
                S.add(("rs_sise", lambda: m_lathe([(0, 0), (0.42, 0), (0.45, 0.05), (0.45, 1.05), (0.36, 1.25), (0.16, 1.38), (0.16, 1.62), (0, 1.62)], 48)), T, CAMK[(i + j) % 3])
                S.add(CYL, T @ TRS((0, 1.68, 0), s=(0.18, 0.16, 0.18)), Mat(srgb((178, 140, 100)), 0.95))
                S.add(("rs_etk", lambda: m_lathe([(0.458, 0.28), (0.458, 0.86)], 48)), T, L.KREM)
                S.add(("rs_etyz", m_etiket), T @ TRS((0, 0.62, 0)), L.KIRM)
                S.add(BOX, T @ TRS((0, 0.46, 0.460), s=(0.34, 0.02, 0.006)), L.MUREK)
            else:
                S.add(BOX, T @ TRS((0, 0.55, 0), s=(0.98, 1.10, 0.6)), KUTU[(i + 2 * j) % 3 if j % 2 else (j + i) % 3])
                S.add(BOX, T @ TRS((0, 0.60, 0.302), s=(0.86, 0.40, 0.01)), L.KREM)
                L.yazi(S, T @ TRS((0, 0.60, 0.310)), "RADYUM", 0.180, L.LACI, font="Poppins-ExtraBold.ttf")
    S.light((1.0, 4.0, 4.0), 8.0, (1.0, 0.9, 0.7), 0.7)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_v1(u, t): return vitrin(u, t, (1.8, 2.9, 7.6), (1.0, 2.7, 6.6), (0, 2.1, 0))
def sh_v2(u, t): return vitrin(u, t, (-0.6, 2.3, 5.0), (0.0, 2.2, 4.5), (0.68, 1.95, 0), fov=46)


# ----------------------------------------------------------------- boya atolyesi (metre)
SAC = ((0.05, 0.035, 0.025), (0.16, 0.09, 0.05), (0.26, 0.16, 0.08))
ELB = ((132, 88, 84), (92, 108, 124), (138, 126, 100), (96, 116, 98), (120, 98, 122), (150, 138, 124))


def atolye(u, t, e0, e1, g0, dolu=1.0, isik=1.0, fov=50, dur=3.0):
    S = Sahne()
    ic_mekan(S)
    S.sun_dir, S.sun_col = norm((-0.4, 0.8, 0.5)), tuple(c * isik for c in (0.85, 0.78, 0.66))
    S.amb, S.env, S.exposure, S.ssao = 0.80 * isik, 0.4 * isik, 1.0, 0.0
    S.shadow, S.shadow_box = True, ((0, 1.0, -0.4), 4.5)
    S.bloom, S.bloom_th = 0.35, 1.2
    S.add(BOX, TRS((0, -0.05, 0), s=(30, 0.1, 30)), Mat(srgb((104, 84, 66)), 0.95, pat="ahsap", scale=0.8))
    S.add(BOX, TRS((0, 2.5, -4.2), s=(30, 6, 0.3)), B.TUGLA)
    for i in range(-3, 4):
        S.add(BOX, TRS((i * 1.9, 2.35, -4.02), s=(1.15, 1.7, 0.05)), B.AHSAP_K)
        for sx in (-1, 1):
            for sy in (-1, 1):
                S.add(BOX, TRS((i * 1.9 + sx * 0.27, 2.35 + sy * 0.40, -3.99), s=(0.48, 0.72, 0.03)), Mat(srgb((92, 112, 128)), 0.4, emi=tuple(0.35 * isik * c for c in (0.55, 0.68, 0.80))))
    n = 0
    for zi, z in enumerate((0.7, -0.9, -2.5)):
        for x in (-1.7, 0.0, 1.7):
            S.add(BOX, TRS((x, 0.74, z), s=(1.25, 0.05, 0.62)), B.AHSAP)
            for sx in (-0.56, 0.56):
                for sz in (-0.26, 0.26):
                    S.add(BOX, TRS((x + sx, 0.36, z + sz), s=(0.05, 0.72, 0.05)), B.AHSAP_K)
            for q in range(5):
                kadran(S, TRS((x - 0.46 + 0.23 * q, 0.768, z - 0.14 + 0.05 * (q % 2)), s=0.085), 12, 1.0)
            kap(S, TRS((x + 0.36, 0.768, z + 0.16), s=0.10))
            S.light((x, 0.95, z - 0.05), 0.9, (0.45, 1.0, 0.5), 0.30)
            T = TRS((x, 0, z + 0.55), ry(math.pi))
            if dolu > 0.5:
                s = SAC[(n * 2 + zi) % 3]
                L.aday(S, T, srgb(ELB[n % 6]), t + n * 1.7, s)
                bas = T @ TRS((0, 0.50, -0.05), rx(0.20)) @ TRS((0, 0.76, 0.05), rx(0.35 + 0.05 * math.sin((t + n * 1.7) * 0.9)))
                S.add(SPH, bas @ TRS((0, 0.045, -0.125), s=(0.062, 0.058, 0.055)), Mat(s, 0.95))          # topuz
            else:
                S.add(BOX, T @ TRS((0, 0.45, 0), s=(0.42, 0.04, 0.40)), B.AHSAP_K)
                S.add(BOX, T @ TRS((0, 0.78, -0.21), s=(0.40, 0.28, 0.03)), B.AHSAP_K)
                for sx in (-0.18, 0.18):
                    for sz in (-0.18, 0.18):
                        S.add(CYL_LO, T @ TRS((sx, 0.22, sz), s=(0.016, 0.44, 0.016)), B.AHSAP_K)
            n += 1
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=dur), t)


def sh_t1(u, t): return atolye(u, t, (2.7, 2.1, 3.3), (2.2, 1.95, 2.8), (-0.3, 0.95, -1.0))
def sh_t2(u, t): return atolye(u, t, (-3.3, 1.9, 1.5), (-2.9, 1.8, 1.2), (-0.6, 1.05, -0.9), fov=46)
def sh_t3(u, t): return atolye(u, t, (2.6, 1.9, 2.7), (2.1, 1.8, 2.3), (-0.2, 0.85, -1.0), dolu=0.0, isik=0.55)
def sh_t4(u, t): return atolye(u, t, (-2.3, 2.6, 3.6), (-1.8, 2.4, 3.2), (0.2, 0.8, -1.2), isik=0.7)


def sh_d1(u, t): return s8.dosya(u, t, "KEŞİF YILI", "1898", "RADYUM ELEMENTİ", (0.30, 1.05, 0.84), (0.20, 0.98, 0.74), (0, 0.14, -0.06), 0.150)
def sh_d2(u, t): return s8.dosya(u, t, "TAM DENETİM", "2009", "RADYUM KULLANIMI", (-0.26, 1.05, 0.84), (-0.16, 0.98, 0.74), (0, 0.14, -0.06), 0.150)


SHOTS = [(-1.0, sh_a1), (Z["kar"] - 0.1, sh_a2), (Z["ama"] - 0.1, sh_p1), (Z["boy"] - 0.1, sh_p2), (Z["cur"] - 0.1, sh_d1), (Z["kisa"] - 0.1, sh_v1), (Z["sag"] - 0.1, sh_v2),
         (Z["y20"] - 0.1, sh_t1), (Z["saat"] - 0.1, sh_p3), (Z["fir"] - 0.1, sh_f1), (Z["dud"] - 0.1, sh_t2), (Z["son"] - 0.1, sh_t3), (Z["tar"] - 0.1, sh_t4),
         (Z["zam"] - 0.1, sh_gun), (Z["amer"] - 0.1, sk.sh_nrc1), (Z["den"] - 0.1, sh_d2), (END0 - 0.1, sh_son)]
YES = (126, 232, 110)
KIR = (255, 96, 78)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU SAAT PİLSİZ", WHITE, 84, None), ("KARANLIKTA PARLIYORDU", YES, 66, None)])
    kutu(img, t, Z["ama"], Z["boy"] - 0.1, [("AMA BOYASI", WHITE, 84, None), ("RADYOAKTİFTİ", AMBER, 104, Z["ama"] + 0.5)])
    kutu(img, t, Z["boy"], Z["kisa"] - 0.1, [("BOYANIN İÇİNDE", WHITE, 76, None), ("RADYUM", YES, 124, Z["boy"] + 0.8)])
    kutu(img, t, Z["kisa"], Z["y20"] - 0.1, [("RADYUM MODASI", CYAN, 88, None), ("SAĞLIK DİYE SATILDI", AMBER, 74, Z["sag"])])
    kutu(img, t, Z["y20"], Z["fir"] - 0.1, [("1920'LER", CYAN, 104, None), ("KADRAN BOYAYAN KADINLAR", WHITE, 62, Z["y20"] + 1.1)])
    kutu(img, t, Z["fir"], Z["son"] - 0.1, [("FIRÇANIN UCU", WHITE, 84, None), ("DUDAKLA İNCELTİLİYORDU", AMBER, 66, Z["dud"])])
    kutu(img, t, Z["son"], Z["zam"] - 0.1, [("ENFEKSİYON, ÇENE KANSERİ", KIR, 62, None), ("“RADYUM KIZLARI”", WHITE, 84, Z["tar"] + 0.7)])
    kutu(img, t, Z["zam"], Z["amer"] - 0.1, [("YERİNİ", WHITE, 78, None), ("GÜVENLİ MADDELER ALDI", YES, 68, Z["zam"] + 1.1)])
    kutu(img, t, Z["amer"], END0, [("NRC'NİN TAM DENETİMİ", CYAN, 70, None), ("ANCAK 2009'DA", AMBER, 96, Z["iki"])])


K.kur("render_radyum_saat_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
