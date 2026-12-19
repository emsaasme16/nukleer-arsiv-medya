#!/usr/bin/env python3
"""Gercekci 3D Short: Mit mi, gercek mi? Nukleer atik sonsuza kadar mi tehlikeli? (nukleer-atik-sonsuza-kadar-mi-tehlikeli.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 18: yarilanma omru; acilis kalibi: yaygin inanisi sorgulama).
Kaynak (2026-12-19 nrc.gov'dan indirilip okundu): ABD NRC, "Backgrounder on Radioactive Waste":
- "The fission creates radioactive isotopes of lighter elements such as cesium-137 and strontium-90. These isotopes, called "fission
  products," account for most of the heat and penetrating radiation in high-level waste."
- "Radioactive isotopes eventually decay, or disintegrate, to harmless materials. ... Strontium-90 and cesium-137 have half-lives of about
  30 years (half the radioactivity will decay in 30 years). Plutonium-239 has a half-life of 24,000 years."
- "Transuranic wastes ... account for most of the radioactive hazard remaining in high-level waste after 1,000 years."
- Hesap: 60 yil = 1/4, 90 yil = 1/8, 300 yil = 10 yarilanma = 1/1024.
Gorsel: 1.024 isikli cubuk (32 x 32): her yarilanmada yarisi soner; 300 yilda 1 tanesi kalir. Plutonyum panosu ayni duzende, mavi.
Kullanim: WORK=... KALITE=2 FPS=60 python render_yarilanma_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_yakit_havuzu_3d as hv
import render_kuru_kap_3d as kk
import render_kontrol_cubugu_3d as kc_
import render_sogutma_kulesi_3d as sk
import santral

NAME = "nukleer-atik-sonsuza-kadar-mi-tehlikeli"
K = Kisa(NAME,
         vurgu=["gerçek", "sonsuza", ("ısının", "fisyon"), "30 yılda", ("dörtte", "sekizde"), "binde", "yavaş", "24.000 yıl", "1.000 yıl", "değil", "binlerce", "kanalda", "takip"],
         degistir={("otuz", "yılda"): "30 yılda", ("altmış", "yılda"): "60 yılda", ("doksan", "yılda"): "90 yılda", ("üç", "yüz", "yıl"): "300 yıl",
                   ("plütonyum", "239"): "plütonyum-239", ("yirmi", "dört", "bin", "yıl"): "24.000 yıl", ("bin", "yıl"): "1.000 yıl"},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on Radioactive Waste", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(nuk=zt("Nükleer"), kul=zt("Kullanılmış"), sez=zt("sezyum"), amer=zt("Amerikan"), bu=zt("bu"), otuz=zt("otuz"), iner=zt("iner"), alt=zt("Altmış"), dok=zt("doksan"), uc=zt("Üç"), binde=zt("binde"),
         ama=zt("Ama"), onun=zt("Onun"), yirmi=zt("yirmi"), bin=zt("Bin"), agir=zt("ağır"), yani=zt("Yani"), ama2=zt("Ama", 2))

# ----------------------------------------------------------------- 1.024 isikli cubuk panosu
N = 32
AR = 0.30
_sira = np.random.default_rng(1024).permutation(N * N)               # sonme sirasi: buyuk olan en son
_rank = np.empty(N * N, int)
_rank[_sira] = np.arange(N * N)
# son kalan cubuk ortaya yakin olsun
_son = int(np.argmax(_rank))
_hedef = (N // 2 + 2) * N + N // 2 - 3
_rank[_son], _rank[_hedef] = _rank[_hedef], _rank[_son]
GOVDE = Mat(srgb((58, 62, 70)), 0.75, 0.3)
TABLA = Mat(srgb((36, 40, 48)), 0.92, 0.1, pat="fircali", scale=1.0)
CERCEVE = Mat(srgb((104, 110, 118)), 0.7, 0.4, pat="fircali", scale=1.0)


def yil_cs(t):
    """sayac (sezyum/stronsiyum): 0 -> 30 -> 60 -> 90 -> 300 yil."""
    P = [(Z["otuz"] - 0.3, 0.0), (Z["iner"] + 0.2, 30.0), (Z["alt"] - 0.1, 30.0), (Z["alt"] + 1.0, 60.0), (Z["dok"] - 0.1, 60.0), (Z["dok"] + 1.0, 90.0), (Z["uc"] - 0.1, 90.0), (Z["binde"] + 0.3, 300.0)]
    if t <= P[0][0]:
        return 0.0
    for (a, ya), (b, yb) in zip(P[:-1], P[1:]):
        if t <= b:
            return ya + (yb - ya) * sm((t - a) / (b - a))
    return 300.0


def yil_pu(t):
    P = [(Z["yirmi"] - 0.5, 0.0), (Z["yirmi"] + 1.3, 24000.0)]
    return 24000.0 * sm(clamp01((t - P[0][0]) / (P[1][0] - P[0][0])))


def pano(S, T, kalan, renk, t, guc=1.0):
    """kalan: 0..1 yanik cubuk orani; sinirdakiler yumusakca soner."""
    L = N * AR
    S.add(BOX, T @ TRS((0, 0.05, 0), s=(L + 0.5, 0.10, L + 0.5)), TABLA)
    for s in (-1, 1):
        S.add(BOX, T @ TRS((s * (L / 2 + 0.3), 0.14, 0), s=(0.14, 0.28, L + 0.74)), CERCEVE)
        S.add(BOX, T @ TRS((0, 0.14, s * (L / 2 + 0.3)), s=(L + 0.74, 0.28, 0.14)), CERCEVE)
    M = N * N
    esik = M * (1 - kalan)
    for i in range(M):
        g = clamp01((_rank[i] + 0.999 - esik) / 1.0) if kalan < 0.01 else clamp01((_rank[i] + 0.5 - esik) / (0.02 * M * kalan + 1.0) + 0.5)
        x, z = (i % N - (N - 1) / 2) * AR, (i // N - (N - 1) / 2) * AR
        S.add(Q(CYL_LO, CYL), T @ TRS((x, 0.20, z), s=(0.075, 0.22, 0.075)), GOVDE)
        p = g * guc * (0.92 + 0.08 * math.sin(t * 3 + i * 1.7))
        S.add(SPH_LO, T @ TRS((x, 0.33, z), s=0.082), Mat(tuple(0.05 + 0.25 * c * p for c in renk), 0.5, 0.0, emi=tuple(1.15 * c * p for c in renk)))
        if kalan < 0.02 and g > 0.5:
            S.particle(tuple((T @ np.array([x, 0.42, z, 1]))[:3]), 0.42, (*renk, 0.45), add=True)


AMB, MAV = (1.0, 0.50, 0.10), (0.16, 0.55, 1.0)


def pano_sahne(t, cam, ikili=False, kalan_cs=None, kalan_pu=1.0, tek="cs"):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.018, 0.022, 0.032)
    S.sun_dir = norm((0.4, 0.8, 0.5))
    S.sun_col = (1.0, 1.0, 1.1)
    S.amb, S.env, S.exposure = 0.8, 0.5, 1.0
    S.bloom, S.bloom_th = 0.35, 1.0
    S.parca_maskesiz = True
    S.shadow_box = ((0, 0, 0), 13.0)
    S.ssao_r = 0.12
    S.add(BOX, TRS((0, -0.1, 0), s=(90, 0.2, 90)), Mat(srgb((46, 50, 58)), 0.98, pat="beton", scale=0.3))
    if ikili:
        pano(S, TRS((0, 0, -5.6)), kalan_cs, AMB, t)
        pano(S, TRS((0, 0, 5.6)), kalan_pu, MAV, t)
        S.light((0, 3, 5), 11.0, MAV, 0.6 * kalan_pu)
    elif tek == "cs":
        pano(S, TRS((0, 0, 0)), kalan_cs, AMB, t)
        S.light((0, 3, 0), 11.0, (1.0, 0.6, 0.25), 0.8 * kalan_cs)
    else:
        pano(S, TRS((0, 0, 0)), kalan_pu, MAV, t)
        S.light((0, 3, 0), 11.0, MAV, 0.7 * kalan_pu)
    for s in (-1, 1):
        S.light((s * 9, 7, 8), 18.0, (0.85, 0.92, 1.0), 0.5)
    return ciz(S, cam, t)


def kal_cs(t): return 0.5 ** (yil_cs(t) / 30.0)
def kal_pu(t): return 0.5 ** (yil_pu(t) / 24000.0)


def pc(u, e0, e1, g0, g1=None, fov=44, dur=3.0):
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.1, far=400)


_k = hv.kcam


def kap_sahasi(t, cam):
    """hv.kuru_kap'in yer titremesi olmayan surumu: beton doseme arazinin 0,18 m ustunde."""
    S = Sahne()
    gunduz(S)
    S.exposure, S.bloom, S.bloom_th, S.ssao = 0.78, 0.2, 2.5, 0.0
    S.shadow_box = ((0, 0, 0), 30.0)
    S.add(BOX, TRS((0, -0.07, 0), s=(38, 0.5, 24)), ZEMIN_MAT.but(col=srgb((74, 74, 74))))
    for k in range(-3, 4):
        S.add(BOX, TRS((k * 5.0, 0.183, 0), s=(0.05, 0.01, 24)), Mat(srgb((40, 40, 42)), 1.0))
    for i in range(6):
        for j in range(2):
            x, z = -12.5 + i * 5.0, -3.0 + j * 6.0
            S.add(CYL, TRS((x, 3.08, z), s=(1.65, 5.8, 1.65)), hv.BETON_K)
            S.add(CYL, TRS((x, 6.03, z), s=(1.6, 0.12, 1.6)), santral.CELIK)
            for k in range(4):
                a = k * math.pi / 2 + 0.4
                S.add(BOX, TRS((x + math.cos(a) * 1.66, 0.78, z + math.sin(a) * 1.66), ry(-a), (0.05, 0.4, 0.5)), santral.CELIK_KOYU)

    santral.fence(S, TRS((0, 0, -13.5)), length=40.0)
    import cevre
    cevre.cevre_doldur(S, (0, 0, 0), 45.0, 17, "bina_gunduz", goz=cam.eye, t=t, bos=((0.0, 0.0, 30.0),))
    return ciz(S, cam, t)


def sh_a1(u, t): return kap_sahasi(t, _k(u, (13.0, 2.6, 17.0), (11.5, 2.9, 15.8), (2.5, 4.4, 3.0), (2.5, 4.6, 3.0), 46))
def sh_a2(u, t): return kap_sahasi(t, _k(u, (-15.0, 5.6, 17.0), (-13.5, 5.8, 16.0), (2.0, 3.0, 0.0), (2.5, 3.0, 0.0), 46))
def sh_b1(u, t): return hv.su_alti_raf(t, kc_.ccam(u, (1.5, -5.0, 4.0), (1.2, -5.4, 3.4), (0, -7.6, 0), (0, -7.6, 0), 46, ap=0.04))
def sh_b2(u, t): return kk.kesit_sahne(t, sk.cam_at((5.6 - 0.4 * u, 5.4, 9.8), (0, 2.6, 0), 44))
def sh_b3(u, t): return kk.kesit_sahne(t, sk.cam_at((6.4 - 0.4 * u, 4.6, 7.4), (0, 2.9, 0), 46), dis=False, gaz=1.2)
def sh_c0(u, t): return pano_sahne(t, pc(u, (9.5, 5.5, 12.5), (6.0, 8.5, 14.5), (0, 0.2, 0.5), fov=46), kalan_cs=kal_cs(t))
def sh_c1(u, t): return pano_sahne(t, pc(u, (0.8, 19.0, 15.5), (0.2, 18.6, 14.6), (0, 0.6, 0.0)), kalan_cs=kal_cs(t))
def sh_c2(u, t): return pano_sahne(t, pc(u, (-3.2, 14.5, 17.5), (-2.4, 14.5, 17.0), (0, 0.4, -0.2)), kalan_cs=kal_cs(t))
def sh_c3(u, t): return pano_sahne(t, pc(u, (2.6, 17.0, 15.5), (1.6, 11.0, 11.0), (0, 0.4, 0.2), (-0.4, 0.4, 0.5)), kalan_cs=kal_cs(t))
def sh_c4(u, t): return pano_sahne(t, pc(u, (1.2, 5.2, 6.6), (0.6, 4.4, 5.6), (-0.6, 0.3, 0.8)), kalan_cs=kal_cs(t))
def sh_p1(u, t): return pano_sahne(t, pc(u, (-8.5, 5.5, 13.0), (-6.0, 8.5, 14.5), (0, 0.2, 0.5), fov=46), tek="pu", kalan_pu=1.0)
def sh_p2(u, t): return pano_sahne(t, pc(u, (0.8, 19.0, 15.5), (0.2, 18.6, 14.6), (0, 0.6, 0.0)), tek="pu", kalan_pu=kal_pu(t))
def sh_q1(u, t): return pano_sahne(t, pc(u, (1.0, 26.0, 27.0), (0.4, 25.0, 25.5), (0, 0.0, -1.6), fov=46), ikili=True, kalan_cs=0.0, kalan_pu=0.5 ** (1000 / 24000.0))
def sh_q2(u, t): return pano_sahne(t, pc(u, (-9.0, 9.0, 22.0), (-7.5, 9.0, 21.0), (0.3, 0.0, 2.2), fov=46), ikili=True, kalan_cs=0.0, kalan_pu=0.5 ** (1000 / 24000.0))
def sh_y1(u, t): return kap_sahasi(t, _k(u, (8.0, 3.2, 22.0), (6.5, 3.4, 21.0), (-6.0, 3.0, 0.0), (-6.5, 3.0, 0.0), 44))
def sh_y2(u, t): return kap_sahasi(t, _k(u, (24.0, 20.0, 30.0), (22.0, 19.0, 28.0), (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 46))
def sh_son(u, t): return kap_sahasi(t, _k(u, (16.0, 5.0, 18.0), (15.0, 5.4, 17.4), (-2.0, 3.0, 0), (-2.4, 3.0, 0), 46, dur=4.0))


SHOTS = [(-1.0, sh_a1), (Z["nuk"] - 0.1, sh_a2), (Z["kul"] - 0.1, sh_b1), (Z["kul"] + 1.6, sh_b2), (Z["sez"] - 0.1, sh_b3), (Z["amer"] - 0.1, sh_c0), (Z["bu"] - 0.1, sh_c1),
         (Z["alt"] - 0.1, sh_c2), (Z["uc"] - 0.1, sh_c3), (Z["binde"] - 0.35, sh_c4), (Z["ama"] - 0.1, sh_p1), (Z["onun"] - 0.1, sh_p2), (Z["bin"] - 0.1, sh_q1), (Z["agir"] - 0.5, sh_q2),
         (Z["yani"] - 0.1, sh_y1), (Z["ama2"] - 0.1, sh_y2), (END0, sh_son)]


def sayi(v):
    return f"{int(round(v)):,}".replace(",", ".")


def yazilar(img, t):
    kutu(img, t, -1.0, Z["kul"] - 0.1, [("MİT Mİ, GERÇEK Mİ?", CYAN, 70, None), ("NÜKLEER ATIK SONSUZA", WHITE, 62, None), ("KADAR TEHLİKELİ", AMBER, 80, None)])
    kutu(img, t, Z["kul"], Z["amer"] - 0.1, [("ISI VE IŞINIMIN ÇOĞU:", WHITE, 62, None), ("SEZYUM · STRONSİYUM", AMBER, 72, Z["sez"])])
    kutu(img, t, Z["amer"], Z["alt"] - 0.1, [("SEZYUM-137, STRONSİYUM-90", WHITE, 50, None), ("30 YILDA YARIYA İNER", AMBER, 70, Z["otuz"] - 0.2)])
    kutu(img, t, Z["alt"], Z["uc"] - 0.1, [("60 YIL: 1/4", WHITE, 88, None), ("90 YIL: 1/8", AMBER, 88, Z["dok"])])
    kutu(img, t, Z["uc"], Z["ama"] - 0.1, [("300 YIL SONRA", WHITE, 80, None), ("≈ BİNDE 1", AMBER, 120, Z["binde"] - 0.2)])
    kutu(img, t, Z["ama"], Z["bin"] - 0.1, [("PLÜTONYUM-239", CYAN, 80, None), ("YARILANMA: 24.000 YIL", WHITE, 62, Z["yirmi"] - 0.3)])
    kutu(img, t, Z["bin"], Z["yani"] - 0.1, [("1.000 YIL SONRA", WHITE, 76, None), ("KALAN TEHLİKENİN ÇOĞU:", WHITE, 54, None), ("AĞIR ELEMENTLER", CYAN, 78, Z["agir"] - 0.2)])
    kutu(img, t, Z["yani"], END0, [("SONSUZA KADAR DEĞİL", AMBER, 72, None), ("BİR KISMI BİNLERCE YIL", WHITE, 62, Z["ama2"])])
    a = win(t, Z["bu"], Z["ama"] - 0.15, 0.25)
    if a > 0:
        koyu_kutu(img, 300, 1500, 780, 1700, a)
        label(img, "%s. YIL" % sayi(yil_cs(t)) if yil_cs(t) >= 0.5 else "BAŞLANGIÇ", 540, 1565, a, 84 if yil_cs(t) >= 0.5 else 66, CYAN, F_XB)
        n = int(round(1024 * kal_cs(t)))
        label(img, "%s / 1.024 ışık" % sayi(n), 540, 1650, a, 46, WHITE, F_B)
    a = win(t, Z["onun"], Z["bin"] - 0.15, 0.25)
    if a > 0:
        koyu_kutu(img, 300, 1500, 780, 1700, a)
        label(img, "%s. YIL" % sayi(round(yil_pu(t), -2)) if yil_pu(t) >= 50 else "BAŞLANGIÇ", 540, 1565, a, 76 if yil_pu(t) >= 50 else 66, CYAN, F_XB)
        label(img, "%s / 1.024 ışık" % sayi(1024 * kal_pu(t)), 540, 1650, a, 46, WHITE, F_B)
    a = win(t, Z["bin"] + 0.1, Z["agir"] - 0.6, 0.2)
    if a > 0:
        cam = pc(t - Z["bin"] + 0.1, (1.0, 26.0, 27.0), (0.4, 25.0, 25.5), (0, 0.0, -1.6), fov=46)
        for p, s, c in (((0, 0.4, -5.6), "SEZYUM: SÖNDÜ", AMBER), ((0, 0.4, 3.0), "PLÜTONYUM: SÜRÜYOR", CYAN)):
            x, y = proj(cam, p)
            blit(img, pill(s, F_B, 46, NAVYTXT, c, padx=24, pady=10, fill=c, fill_a=0.95), int(x), int(y), op=a)


K.kur("render_yarilanma_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
