#!/usr/bin/env python3
"""Gercekci 3D Short: Kapatilan nukleer santrale ne olur? (kapatilan-nukleer-santrale-ne-olur.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Decommissioning Nuclear Power Plants"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-decommissioning-nuclear-power-plants
(DECON / SAFSTOR, 60 yil, 300-400 milyon dolar, mali guvence.) Sahneler temsili.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_sokum_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz, cevre
import render_santral_80_yil_3d as s8
import render_santral_insaat_3d as ins
import render_sogutma_kulesi_3d as sk
import render_kuru_kap_3d as kk
import render_yakit_havuzu_3d as hv
import render_yarilanma_3d as ya
L, ko = s8.L, s8.ko
L.m_yazi.__defaults__ = ("Poppins-Bold.ttf", 380)          # buyuk rakamlarda kenar puruzsuz

NAME = "kapatilan-nukleer-santrale-ne-olur"
K = Kisa(NAME,
         vurgu=["kapandı.", "60", "bırakılamaz.", "yakıt", "iki", "sökmek.", "temizlenir", "beklemek.", "azalır,", "60", "parası?", "güvence", "milyon", "arazi", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Decommissioning notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), kap=zt("Kapanan"), once=zt("Önce"), cik=zt("çıkarılır"), sonra=zt("Sonra"), bir=zt("Birincisi"), kir=zt("Kirlenmiş"), iki=zt("İkincisi"), tes=zt("Tesis"),
         rad=zt("radyoaktiflik"), sok=zt("söküm"), amer=zt("Amerikan"), enc=zt("60", 2), peki=zt("Peki"), sir=zt("Şirket"), guv=zt("güvence"), mal=zt("Maliyet"), uc=zt("300"), ara=zt("Sonunda"), yen=zt("yeniden"))
YES = (126, 232, 110)


def sh_a1(u, t): return kk.sh_s1(u, t)
def sh_a2(u, t): return kk.sh_s2(u, t)
def sh_bek(u, t): return sk.dis_sahne(t, sk.orbit(u, 0.95, -0.05, 420, 400, 120, 115, (-20, 40, -110), 50), gorunur=0.0)
def sh_nrc(u, t): return sk.dis_sahne(t, sk.orbit(u, 0.30, 0.05, 340, 325, 190, 185, (0, 20, -80), 50), gorunur=0.0)


def sh_yak(u, t):
    p = yakit_p()
    return cekirdek(t, hv.kc.ccam(u, (0.5, 9.4, 3.6), (0.3, 9.2, 3.3), (p[0] * 0.5, 5.2, p[1] * 0.5), (p[0] * 0.5, 5.4, p[1] * 0.5), 50, ap=0.02),
                              lambda k: 0.6 + 2.2 * sm(clamp01(u / 2.4)) if k == hv.SEC[0] else 0.0)


def demet_sade(S, x, y, z):
    """Uzak gorunum demeti: ince 'kafes' dokusu bu mesafede hare (moire) yapiyordu; yerine cerceveli, ortasi acik sade baslik."""
    Y, A, L = hv.yakit, hv.yakit.ASSY, hv.yakit.ROD_L
    ust = y + 0.07 + L
    S.add(BOX, TRS((x, y + 0.07 + L / 2, z), s=(A * 0.96, L, A * 0.96)), Y.ZIRK.but(pat="fircali"))
    S.add(BOX, TRS((x, ust + 0.03, z), s=(A * 0.80, 0.06, A * 0.80)), Mat(srgb((44, 52, 62)), 0.8, 0.2))
    m = Mat(srgb((150, 156, 164)), 0.55, 0.5)
    for q in (-1, 1):
        S.add(BOX, TRS((x + q * A * 0.42, ust + 0.045, z), s=(A * 0.12, 0.09, A * 0.96)), m)
        S.add(BOX, TRS((x, ust + 0.045, z + q * A * 0.42), s=(A * 0.72, 0.09, A * 0.12)), m)
    S.add(BOX, TRS((x, ust + 0.04, z), s=(A * 0.72, 0.05, A * 0.10)), m)
    S.add(BOX, TRS((x, ust + 0.04, z), s=(A * 0.10, 0.05, A * 0.72)), m)


def cekirdek(t, cam, lift):
    """hv.cekirdek_kaldir'in berrak sulu hali."""
    S = Sahne()
    hv.rk.ortam_su(S, dens=0.10, caus=0.3, cscale=4)
    S.shadow = False
    for k, (x, z) in enumerate(hv.yakit.core_positions()):
        demet_sade(S, x, lift(k), z)
    S.add(("kab_ic", lambda: m_lathe([(1, 0), (1, 1)], 96)), TRS((0, -0.5, 0), s=(2.2, 6.0, 2.2)), hv.yakit.REAKTOR_CELIK.but(rough=0.7))
    x, z = yakit_p()
    y = lift(hv.SEC[0])
    S.add(BOX, TRS((x, y + 6.9, z), s=(0.25, 6.0, 0.25)), Mat(srgb((206, 164, 44)), 0.6, 0.2))
    S.add(BOX, TRS((x, y + 3.95, z), s=(0.30, 0.16, 0.30)), Mat(srgb((60, 64, 72)), 0.6, 0.4))
    S.light((0.0, 8.2, 1.2), 3.6, (0.75, 0.95, 1.0), 3.4)
    return ciz(S, cam, t)


def yakit_p():
    return hv.yakit.core_positions()[hv.SEC[0]]


# ----------------------------------------------------------------- iki yol tabelalari
def sh_yol(u, t):
    S = ko.hol(((0, 1.2, 0), 5.0), 1.0)
    for i, (n, ad, c) in enumerate((("1", "SÖK", (0.95, 0.50, 0.12)), ("2", "BEKLE", (0.10, 0.38, 0.85)))):
        q = sm(clamp01((u - 0.05 - 0.45 * i) / 0.4))
        x = (i - 0.5) * 2.9
        S.add(CYL, TRS((x, 0.1, -0.16), s=(0.09, 2.6, 0.09)), ko.KP.CELIK_KESIT)
        S.add(CYL, TRS((x, -1.14, -0.16), s=(0.42, 0.12, 0.42)), ko.KP.CELIK_KESIT)
        S.add(BOX, TRS((x, 2.15, 0), s=(2.56, 1.96, 0.10)), Mat(srgb((206, 206, 200)), 0.8))
        S.add(BOX, TRS((x, 2.15, 0.05), s=(2.40, 1.80, 0.04)), Mat(tuple(0.30 * v for v in c), 0.8, emi=tuple(0.14 * v for v in c)))
        if q > 0.02:
            L.yazi(S, TRS((x, 2.58, 0.08), s=(q, q, 1)), n, 1.05, L.KREM, font="Poppins-ExtraBold.ttf")
            L.yazi(S, TRS((x, 1.66, 0.08), s=(q, q, 1)), ad, 0.62, L.KREM, font="Poppins-ExtraBold.ttf")
    return ciz(S, kc(u, (1.6, 2.0, 13.6), (1.0, 1.8, 12.8), (0, 1.60, 0), fov=48), t)


def sh_vinc(u, t): return ko.sh_vinc(max(0.0, 2.8 - 1.5 * u), t)


# ----------------------------------------------------------------- buyuk borunun kesilmesi
_KV = np.random.default_rng(12)
_KIV = [(norm((_KV.uniform(-0.7, 0.7), _KV.uniform(-0.2, 1.0), _KV.uniform(0.4, 1.0))), _KV.uniform(0, 1), _KV.uniform(1.2, 2.6)) for _ in range(46)]


def kesim(u, t, e0, e1, g0, fov=46):
    S = ko.hol(((0, 0.4, 0), 4.6), 0.95)
    CK = Mat(srgb((132, 138, 146)), 0.55, 0.6, pat="fircali", scale=2.0)
    boru = lambda: np.concatenate([m_lathe([(0.62, 0), (0.62, 1)], 72), m_lathe([(0.50, 1), (0.50, 0)], 72), m_lathe([(0.50, 1), (0.62, 1)], 72), m_lathe([(0.62, 0), (0.50, 0)], 72)])
    for x0, x1, dy in ((-7.0, 0.0, 0.0), (0.05, 2.2, -0.03), (2.9, 4.9, -0.75)):
        S.add(("so_boru", boru), TRS((x0, 0.35 + dy, 0), rz(-H), (1, x1 - x0, 1)), CK)
    for x in (-5.4, -3.0, -0.9, 1.4):
        S.add(BOX, TRS((x, -0.72, 0), s=(0.22, 0.98, 0.9)), ko.SARI_)
        S.add(BOX, TRS((x, -0.24, 0), s=(0.26, 0.10, 1.2)), ko.SARI_)
    for i, x in enumerate((-2.9, -2.1, 3.4, 4.2)):                     # atik varilleri
        z = 1.55 if x < 0 else 1.7
        S.add(CYL, TRS((x, -0.75, z), s=(0.31, 0.90, 0.31)), Mat(srgb((206, 164, 44)), 0.65, 0.1))
        for y in (-1.0, -0.72, -0.44, -0.30):
            S.add(("so_cem", lambda: m_torus(1.0, 0.05, 48, 6)), TRS((x, y, z), s=0.315), Mat(srgb((70, 72, 76)), 0.6, 0.4))
    a = 0.10 + 0.30 * math.sin(u * 0.9)
    p = np.array([0.02, 0.35 + 0.66 * math.sin(a), 0.66 * math.cos(a)])
    el = p + np.array([-0.30, 0.02, 0.34])
    yaw = 2.72
    T = TRS((-0.62, -1.2, 1.35), ry(yaw))
    q = np.linalg.inv(T) @ np.array([*el, 1.0])
    doz.insan(S, T, ust=srgb((206, 206, 200)), alt=srgb((196, 196, 190)), sac=srgb((206, 164, 44)), uzun_kol=True, eller=((q[0] - 0.10, q[1] - 0.05, q[2]), (q[0], q[1], q[2])))
    S.add(CYL, align(tuple(el), tuple(p + (el - p) * 0.12), 0.022), Mat(srgb((60, 64, 72)), 0.5, 0.5))
    f = 0.8 + 0.2 * math.sin(t * 9.0)
    S.add(SPH, TRS(tuple(p), s=0.045), Mat((1, 0.7, 0.3), 0.5, emi=(1.6 * f, 0.8 * f, 0.25 * f), cast=False))
    S.particle(tuple(p), 0.5, (1.0, 0.55, 0.2, 0.35 * f), add=True)
    for d, f0, v in _KIV:
        s = (t * 1.6 + f0) % 1.0
        r = p + np.array(d) * v * s * 0.8 + np.array([0, -2.2 * s * s, 0])
        if r[1] > -1.18:
            S.particle(tuple(r), 0.035, (1.0, 0.62, 0.22, 0.9 * (1 - s)), add=True)
    S.light(tuple(p + np.array([0, 0.2, 0.4])), 2.6, (1.0, 0.62, 0.30), 0.9 * f)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


H = math.pi / 2
def sh_k1(u, t): return kesim(u, t, (2.9, 1.5, 6.4), (2.4, 1.3, 5.8), (-0.1, 0.0, 0.2))


# ----------------------------------------------------------------- radyoaktiflik zamanla azalir
def sh_az(u, t):
    S = ko.hol(((0, 1.2, 0), 5.5), 0.95)
    for i, h in enumerate((4.2, 2.7, 1.75, 1.1, 0.65)):
        k = sm(clamp01((u - 0.16 * i + 0.25) / 0.4))
        x = (i - 2) * 1.12
        c = np.array((0.95, 0.42, 0.10)) * (1 - i / 5) + np.array((0.12, 0.62, 0.30)) * (i / 5)
        S.add(BOX, TRS((x, -1.13, 0), s=(1.02, 0.16, 1.3)), ko.KP.CELIK_KESIT)
        S.add(BOX, TRS((x, -1.05 + h * max(k, 0.01) / 2, 0), s=(0.88, h * max(k, 0.01), 1.0)), Mat(tuple(0.35 * c), 0.7, 0.05, emi=tuple(0.22 * c)))
    return ciz(S, kc(u, (1.8, 2.4, 13.4), (1.2, 2.1, 12.6), (0, 1.5, 0), fov=48), t)


def sh_sok(u, t): return ins.saha(t, ins.sc("s7", u), ks=(1.0, 0.80 - 0.10 * u, 0.40 - 0.08 * u, 0.12))


# ----------------------------------------------------------------- para: guvence kasasi ve maliyet
ALT = Mat(srgb((196, 150, 60)), 0.42, 0.75)


def _para(S, x, z, n, k, r=0.36):
    m = int(n * k)
    for i in range(m):
        S.add(CYL, TRS((x + 0.012 * math.sin(i * 2.7 + x), -1.16 + 0.085 * i, z + 0.012 * math.cos(i * 1.9)), s=(r, 0.072, r)), ALT if i % 2 else ALT.but(col=tuple(c * 0.86 for c in ALT.col)))


def sh_kasa(u, t):
    S = ko.hol(((0, 0.6, 0), 4.6), 0.95)
    G = Mat(srgb((74, 88, 106)), 0.5, 0.6, pat="fircali", scale=2.0)
    for p, s in (((0, 0.45, -1.35), (4.4, 3.3, 0.2)), ((-2.1, 0.45, -0.3), (0.2, 3.3, 2.2)), ((2.1, 0.45, -0.3), (0.2, 3.3, 2.2)), ((0, 2.0, -0.3), (4.4, 0.2, 2.2)), ((0, -1.12, -0.3), (4.4, 0.16, 2.2))):
        S.add(BOX, TRS(p, s=s), G)
    D = TRS((2.2, 0.45, 0.8), ry(1.05))                                # acik kapi
    S.add(BOX, D @ TRS((1.05, 0, 0), s=(2.1, 3.3, 0.26)), G)
    S.add(("so_cark", lambda: m_torus(0.42, 0.045, 64, 10)), D @ TRS((1.05, 0, 0.26), rx(H)), ko.SARI_)
    for q in range(3):
        S.add(CYL, D @ TRS((1.05, 0, 0.24), rz(q * math.pi / 3), (0.03, 0.84, 0.03)), ko.SARI_)
    k = sm(clamp01((u + 0.2) / 2.4))
    for i in range(5):
        for j in range(2):
            _para(S, -1.6 + i * 0.80, -0.9 + j * 0.85, 18 - 5 * j + (i * 3) % 5, clamp01(k * 1.5 - 0.10 * i), 0.34)
    S.light((0, 1.4, 0.6), 3.2, (1.0, 0.86, 0.6), 0.9)
    return ciz(S, kc(u, (-1.4, 1.8, 7.6), (-0.9, 1.5, 6.8), (0.25, 0.35, 0), fov=48), t)


def sh_mal(u, t):
    S = ko.hol(((0, 1.0, 0), 4.6), 0.95)
    for i, (n, tx) in enumerate(((30, "300"), (40, "400"))):
        x = (i - 0.5) * 2.7
        k = sm(clamp01((t - Z["mal"] - 0.35 * i) / 0.9))
        for a, b in ((-0.42, -0.35), (0.42, -0.35), (0.0, 0.36)):
            _para(S, x + a, b, n, k, 0.38)
        S.add(BOX, TRS((x, -0.72, 1.05), rx(-0.18), (2.1, 0.92, 0.07)), L.LACI)
        L.yazi(S, TRS((x, -0.56, 1.13), rx(-0.18)), tx, 0.62, L.KREM, font="Poppins-ExtraBold.ttf")
        L.yazi(S, TRS((x, -0.98, 1.06), rx(-0.18)), "MİLYON $", 0.30, L.KREM, font="Poppins-ExtraBold.ttf")
    return ciz(S, kc(u, (1.2, 2.4, 11.8), (0.7, 2.1, 11.0), (0, 0.95, 0), fov=48), t)


# ----------------------------------------------------------------- temizlenmis arazi
def arazi(u, t, e0, e1, g0, fov=50):
    S = Sahne()
    sk.ortam(S)
    S.sky_zen, S.sky_hor = (0.14, 0.27, 0.55), (0.52, 0.62, 0.74)
    S.clouds, S.ssao = 0.4, 0.25
    cam = kc(u, e0, e1, g0, fov=fov, near=0.3, far=9000)
    S.add(BOX, TRS((0, 0.05, 0), s=(3.2, 0.10, 130)), Mat(srgb((158, 144, 118)), 1.0, 0.0, pat="toprak", scale=0.3))
    for i, (x, z, c, y) in enumerate(((-0.7, 2.0, (150, 60, 52), math.pi), (0.5, 2.3, (70, 98, 128), math.pi), (0.9, -8.0, (196, 160, 70), 0.0), (-0.8, -14.0, (92, 116, 96), math.pi))):
        v = -0.9 if y else 0.9
        doz.insan(S, TRS((x, 0.1, z + v * u), ry(y)), ust=srgb(c), alt=srgb((52, 60, 78)), sac=(0.06 + 0.04 * i, 0.04, 0.03), yuru=6.0 * t + i)
    cevre.cevre_doldur(S, (0, 0, 0), 120.0, 17, "bina_gunduz", goz=cam.eye, t=t, gorus=[((2.6, 2.6, 13.0), (0, 1.6, -20)), ((-4.0, 6.5, 18.0), (0, 0, -25))])
    S.shadow_box = ((0, 0, -10), 60)
    return ciz(S, cam, t)


def sh_ar1(u, t): return arazi(u, t, (2.6, 2.6, 13.0), (2.2, 2.4, 11.5), (0, 1.6, -20))
def sh_ar2(u, t): return arazi(u, t, (-4.0, 6.5, 18.0), (-3.4, 6.0, 16.5), (0, 0.5, -25))


def sh_d1(u, t): return s8.dosya(u, t, "SÖKÜM SÜRESİ", "60 YIL", "EN GEÇ BİTİŞ", (0.28, 1.05, 0.84), (0.18, 0.98, 0.74), (0, 0.14, -0.06), 0.115)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["kap"] - 0.1, sh_bek), (Z["once"] - 0.1, sh_yak), (Z["sonra"] - 0.1, sh_yol), (Z["bir"] - 0.1, sh_vinc), (Z["kir"] - 0.1, sh_k1),
         (Z["iki"] - 0.1, sh_a2), (Z["tes"] - 0.1, sh_nrc), (Z["rad"] - 0.1, sh_az), (Z["sok"] - 0.1, sh_sok), (Z["amer"] - 0.1, sh_bek), (Z["enc"] - 0.6, sh_d1),
         (Z["peki"] - 0.1, sh_a1), (Z["sir"] - 0.1, sh_kasa), (Z["guv"] - 0.1, sh_kasa), (Z["mal"] - 0.1, sh_mal), (Z["ara"] - 0.1, sh_ar1), (Z["yen"] - 0.1, sh_ar2), (END0 - 0.1, sh_a1)]
SHOTS = [s for i, s in enumerate(SHOTS) if i == 0 or s[1] is not SHOTS[i - 1][1]]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["kap"] - 0.1, [("BU SANTRAL KAPANDI", WHITE, 74, None), ("AMA İŞİ 60 YIL SÜREBİLİR", AMBER, 62, None)])
    kutu(img, t, Z["kap"], Z["sonra"] - 0.1, [("ÖYLECE BIRAKILAMAZ", WHITE, 74, None), ("ÖNCE YAKIT ÇIKAR", CYAN, 84, Z["once"])])
    kutu(img, t, Z["sonra"], Z["bir"] - 0.1, [("SONRA İKİ YOL VAR", WHITE, 80, None)])
    kutu(img, t, Z["bir"], Z["iki"] - 0.1, [("1. YOL: HEMEN SÖK", AMBER, 84, None), ("TEMİZLE YA DA KALDIR", WHITE, 70, Z["kir"])])
    kutu(img, t, Z["iki"], Z["amer"] - 0.1, [("2. YOL: BEKLE", CYAN, 96, None), ("RADYOAKTİFLİK AZALIR", YES, 70, Z["rad"]), ("SÖKÜM SONRAYA KALIR", WHITE, 66, Z["sok"])])
    kutu(img, t, Z["amer"], Z["peki"] - 0.1, [("NRC: BÜTÜN İŞ", CYAN, 82, None), ("EN GEÇ 60 YILDA", AMBER, 92, Z["enc"] - 0.4)])
    kutu(img, t, Z["peki"], Z["mal"] - 0.1, [("PEKİ PARASI?", WHITE, 92, None), ("SANTRAL ÇALIŞMADAN ÖNCE", CYAN, 60, Z["sir"]), ("MALİ GÜVENCE ŞART", AMBER, 78, Z["guv"])])
    kutu(img, t, Z["mal"], Z["ara"] - 0.1, [("SÖKÜM MALİYETİ", WHITE, 80, None), ("300–400 MİLYON $", AMBER, 88, Z["uc"])])
    kutu(img, t, Z["ara"], END0, [("ARAZİ TEMİZLENİR", YES, 82, None), ("YENİDEN KULLANILABİLİR", WHITE, 66, Z["yen"])])


K.kur("render_sokum_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
