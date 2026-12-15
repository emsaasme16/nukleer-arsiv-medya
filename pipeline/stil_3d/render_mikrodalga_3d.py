#!/usr/bin/env python3
"""Gercekci 3D Short: Mit mi, gercek mi? Mikrodalga yemegi radyoaktif yapar mi? (mikrodalga-yemegi-radyoaktif-yapar-mi.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-15 yerel Shorts gorevi (Bolum 7: radyasyon ve doz; iyonlastirmayan isinim).
Kaynak (2026-12-15 acilip okundu): ABD EPA RadTown, "Non-Ionizing Radiation Used in Microwave Ovens": "Microwaves do not make food
radioactive."; "microwaves that penetrate food, causing molecules in the food to vibrate and generate heat that cooks the food.";
"The non-ionizing radiation used by a microwave oven does not make the food radioactive. Microwaves are only produced when the oven
is operating."; "safety interlocks which ensure that the oven turns off anytime the door is opened."; "Most injuries from microwave
ovens are the result of heat related burns from overheated food or liquids."; "Never operate if the door appears dented or broken."
Gorsel: mutfak tezgahinda logosuz mikrodalga firin (doner tabla, corba kasesi, buhar), kesit (magnetron, dalga kilavuzu, kabin
icinde yansiyan dalgalar), titresen su molekulleri, kapi acilinca sonen firin, ezik kapi, tasan sicak sut.
"""
from short_kit import *
import render_basinc_kaynama_3d as rb

NAME = "mikrodalga-yemegi-radyoaktif-yapar-mi"
K = Kisa(NAME, vurgu=["gerçek", "radyoaktif", "mit", ("mikrodalga", "elektromanyetik"), "titreştirir", ("ısı", "pişer"), "iyonlaştırmayan",
                      ("çalışırken", "kilidi"), "hasarlı", "yanıklardan", "kanalda", "takip"],
         kaynak=[("ABD Çevre Koruma Ajansı (EPA):", WHITE, F_SB), ("Non-Ionizing Radiation Used", MUTED, F_M), ("in Microwave Ovens", MUTED, F_M)])
zt = K.zt
END0 = K.son

GOVDE = Mat(srgb((206, 208, 210)), 0.5, 0.05)
SIYAH = Mat(srgb((24, 25, 28)), 0.5, 0.0)
PANEL = Mat(srgb((40, 42, 46)), 0.35, 0.1)
IC = Mat(srgb((188, 190, 186)), 0.6, 0.1)
CAM_F = Mat(srgb((30, 34, 38)), 0.12, 0.0, alpha=0.32, cast=False)
TABLA = Mat(srgb((214, 226, 222)), 0.12, 0.0, alpha=0.7)
KASE = Mat(srgb((236, 232, 222)), 0.35, 0.0, pat="seramik", scale=4)
CORBA = Mat(srgb((196, 120, 52)), 0.5, 0.0)
TEZGAH = Mat(srgb((96, 98, 104)), 0.7, 0.0, pat="beton", scale=1.2)
DOLAP = Mat(srgb((150, 120, 92)), 0.7, 0.0, pat="ahsap", scale=1.0)
FAYANS = Mat(srgb((176, 186, 190)), 0.6, 0.0, pat="seramik", scale=2.0)
DUVAR = Mat(srgb((170, 176, 172)), 0.95, 0.0, pat="boya", scale=0.3)

FW, FH, FD = 0.50, 0.30, 0.40            # firin dis olculeri (m)
FP = np.array([0.0, 0.92 + FH / 2, -0.28])


def firin(S, T, t, calis=0.0, kapi=0.0, kesit=False, ezik=False, dalga=0.0, kase=True, sicak=0.0):
    """logosuz tezgah ustu mikrodalga; on yuz +z, kapi solda menteseli."""
    w, h, d = FW, FH, FD
    if not kesit:
        S.add(BOX, T @ TRS((0, 0, -0.01), s=(w, h, d - 0.02)), GOVDE)
    else:                                                  # kesit: ust ve sag yan acik
        S.add(BOX, T @ TRS((0, -h / 2 + 0.01, 0), s=(w, 0.02, d)), GOVDE)
        S.add(BOX, T @ TRS((-w / 2 + 0.01, 0, 0), s=(0.02, h, d)), GOVDE)
        S.add(BOX, T @ TRS((0, 0, -d / 2 + 0.01), s=(w, h, 0.02)), GOVDE)
        S.add(BOX, T @ TRS((w / 2 - 0.12, 0, 0), s=(0.012, h - 0.02, d - 0.02)), IC)        # kabin/kontrol bolmesi
        S.add(BOX, T @ TRS((w / 2 - 0.06, -0.05, -0.04), s=(0.085, 0.085, 0.09)), Mat(srgb((120, 124, 130)), 0.4, 0.7, pat="fircali"))  # magnetron
        for k in range(5):
            S.add(BOX, T @ TRS((w / 2 - 0.06, -0.05, -0.04), s=(0.095, 0.006, 0.095)) @ TRS((0, -2.6 + 1.3 * k, 0)), Mat(srgb((150, 156, 160)), 0.4, 0.8))
        S.add(BOX, T @ TRS((w / 2 - 0.09, 0.07, -0.04), s=(0.05, 0.05, 0.12)), Mat(srgb((176, 150, 96)), 0.4, 0.8, pat="fircali"))   # dalga kilavuzu
    # ic kabin tavani ve isik
    il = calis * (0.9 + 0.1 * math.sin(t * 9)) if not kesit else calis
    S.add(BOX, T @ TRS((-0.06, -h / 2 + 0.035, 0.0), s=(w - 0.16, 0.01, d - 0.06)), IC)
    if il > 0:
        S.light(tuple((T @ np.array([-0.06, 0.05, 0.03, 1]))[:3]), 0.35, (1.0, 0.85, 0.55), 1.6 * il)
    # doner tabla, kase
    c = T @ TRS((-0.06, -h / 2 + 0.045, 0.0), ry(0.9 * t * (calis > 0.5)))
    S.add(CYL, c @ TRS((0, 0.004, 0), s=(0.13, 0.008, 0.13)), TABLA)
    if kase:
        S.add(("mk_kase", lambda: bi_kase()), c @ TRS((0.0, 0.008, 0.0)), KASE)
        S.add(CYL, c @ TRS((0, 0.052, 0), s=(0.068, 0.004, 0.068)), CORBA.but(emi=(0.06 * sicak, 0.02 * sicak, 0.0)))
        if sicak > 0:
            q = (c @ np.array([0, 0.06, 0, 1]))[:3]
            for i in range(16):
                ph = (t * 0.35 + i / 16) % 1.0
                S.particle(tuple(q + np.array([0.03 * math.sin(i * 2.1 + t), 0.18 * ph, 0.03 * math.cos(i * 1.7)])), 0.025 + 0.05 * ph,
                           (0.92, 0.92, 0.94, 0.28 * sicak * math.sin(math.pi * ph)), kind=1, seed=i, rot=i)
    if dalga > 0:                                          # dalgalar: kilavuzdan kabine, duvarlarda yansiyarak kaseye
        for j in range(7):
            ph = (t * 0.9 + j / 7) % 1.0
            for k in range(26):
                s = k / 25
                x = 0.13 - 0.36 * s
                y = 0.07 - 0.14 * s + 0.018 * math.sin(s * 34 - t * 14 + j)
                z = -0.04 + 0.22 * math.sin(j * 1.3) * s
                a = dalga * 0.85 * math.sin(math.pi * min(1.0, max(0.0, (ph * 1.4 - s * 0.4))))
                S.particle(tuple((T @ np.array([x, y, z, 1]))[:3]), 0.016, (0.55, 0.85, 1.0, max(0.0, a)), add=True)
    # kapi: cerceve + koyu cam + delikli ekran; kontrol paneli
    K_ = T @ TRS((-w / 2 + 0.005, 0, d / 2), ry(-1.6 * kapi)) @ TRS((w / 2 - 0.065, 0, 0.0))
    if not kesit:
        S.add(BOX, K_ @ TRS((0, 0, 0.008), s=(w - 0.13, h - 0.02, 0.018)), GOVDE)
        if ezik:
            S.add(SPH, K_ @ TRS((0.10, -0.05, 0.016), s=(0.035, 0.03, 0.006)), GOVDE.but(col=srgb((150, 152, 156))))
            for k in range(3):
                a = 0.4 + k * 1.9
                S.add(BOX, K_ @ TRS((0.10 + 0.03 * math.cos(a), -0.05 + 0.03 * math.sin(a), 0.021), rz(a), (0.035, 0.0015, 0.002)), SIYAH)
        S.add(BOX, K_ @ TRS((-0.01, 0.0, 0.019), s=(w - 0.21, h - 0.09, 0.004)), CAM_F.but(emi=(0.55 * il, 0.42 * il, 0.2 * il)))
        S.add(BOX, K_ @ TRS((0.17, 0.0, 0.022), s=(0.018, 0.16, 0.012)), Mat(srgb((176, 178, 180)), 0.4, 0.6, pat="fircali"))
        S.add(BOX, T @ TRS((w / 2 - 0.065, 0, d / 2 + 0.008), s=(0.12, h - 0.02, 0.018)), PANEL)
        S.add(BOX, T @ TRS((w / 2 - 0.065, 0.10, d / 2 + 0.018), s=(0.08, 0.026, 0.004)), Mat(srgb((20, 30, 26)), 0.3, emi=(0.05, 0.45 * (0.3 + calis), 0.2 * (0.3 + calis))))
        for i in range(3):
            for j in range(3):
                S.add(BOX, T @ TRS((w / 2 - 0.09 + 0.025 * i, 0.045 - 0.025 * j, d / 2 + 0.019), s=(0.018, 0.018, 0.004)), Mat(srgb((70, 72, 78)), 0.5))
        S.add(CYL, T @ TRS((w / 2 - 0.065, -0.08, d / 2 + 0.02), rx(math.pi / 2), (0.022, 0.01, 0.022)), Mat(srgb((176, 178, 180)), 0.4, 0.6))
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(CYL_LO, T @ TRS((sx * (w / 2 - 0.04), -h / 2 - 0.006, sz * (d / 2 - 0.04)), s=(0.012, 0.012, 0.012)), SIYAH)


def bi_kase():
    return m_lathe([(0.0, 0.0), (0.04, 0.0), (0.042, 0.006), (0.07, 0.03), (0.08, 0.055), (0.083, 0.058), (0.077, 0.058), (0.064, 0.032), (0.038, 0.012), (0, 0.012)], 48)


def mutfak(t, cam, poz=0.92, **kw):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.03, 0.03, 0.03)
    S.sun_dir = norm((0.45, 0.7, 0.55))
    S.sun_col = (1.15, 1.08, 0.98)
    S.sky_zen, S.sky_hor, S.gnd = (0.36, 0.36, 0.38), (0.42, 0.42, 0.42), (0.26, 0.22, 0.18)
    S.amb, S.env, S.exposure = 0.6, 0.45, poz
    S.bloom, S.bloom_th = 0.22, 2.0
    S.shadow_box = ((0, 1.0, -0.3), 1.6)
    S.ssao_r = 0.12
    S.add(BOX, TRS((0, -0.05, 0.6), s=(6, 0.1, 4)), ZEMIN_MAT.but(col=srgb((86, 80, 74)), pat=PAT["ahsap"], scale=0.8))
    S.add(BOX, TRS((0, 0.45, -0.25), s=(3.2, 0.9, 0.62)), DOLAP)
    S.add(BOX, TRS((0, 0.91, -0.24), s=(3.24, 0.04, 0.66)), TEZGAH)
    for x in (-1.2, -0.4, 0.4, 1.2):
        S.add(BOX, TRS((x, 0.45, 0.065), s=(0.78, 0.84, 0.01)), DOLAP.but(col=srgb((160, 130, 100))))
        S.add(BOX, TRS((x + 0.3, 0.75, 0.075), s=(0.12, 0.012, 0.014)), Mat(srgb((170, 172, 176)), 0.4, 0.7))
    S.add(BOX, TRS((0, 1.3, -0.57), s=(3.2, 0.78, 0.02)), FAYANS)
    for i in range(14):
        S.add(BOX, TRS((-1.6 + i * 0.23, 1.3, -0.555), s=(0.004, 0.78, 0.004)), DUVAR)
    for j in range(6):
        S.add(BOX, TRS((0, 0.93 + j * 0.13, -0.555), s=(3.2, 0.004, 0.004)), DUVAR)
    S.add(BOX, TRS((0, 1.95, -0.58), s=(3.2, 0.5, 0.02)), DUVAR)
    S.add(BOX, TRS((0, 2.05, -0.4), s=(3.2, 0.62, 0.36)), DOLAP)
    S.add(BOX, TRS((0, 1.73, -0.4), s=(3.2, 0.02, 0.34)), Mat((0.9, 0.9, 0.85), 0.5, emi=(0.9, 0.82, 0.66), cast=False))
    S.light((0, 1.6, -0.2), 1.8, (1.0, 0.9, 0.75), 0.7)
    firin(S, TRS(tuple(FP)), t, **kw)
    S.add(CYL, TRS((-0.85, 1.02, -0.3), s=(0.09, 0.2, 0.09)), Mat(srgb((180, 70, 50)), 0.5, 0.2))      # kavanoz/kap
    S.add(CYL, TRS((0.75, 0.98, -0.25), s=(0.045, 0.12, 0.045)), Mat(srgb((236, 236, 230)), 0.3, pat="seramik"))
    S.add(CYL, TRS((1.05, 0.935, -0.2), s=(0.16, 0.01, 0.16)), Mat(srgb((120, 130, 140)), 0.4, 0.6))
    return ciz(S, cam, t)


def sut_sahne(t, cam, tasma=0.0):
    """kenarindan tasip kopuren sicak sut: yaniklar."""
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.03, 0.03, 0.03)
    S.sun_dir = norm((0.45, 0.7, 0.55))
    S.sun_col = (1.15, 1.08, 0.98)
    S.amb, S.env, S.exposure = 0.6, 0.45, 0.92
    S.bloom, S.bloom_th = 0.22, 2.0
    S.shadow_box = ((0, 1.0, -0.3), 0.6)
    S.ssao_r = 0.05
    S.add(BOX, TRS((0, 0.91, -0.24), s=(3.24, 0.04, 0.66)), TEZGAH)
    S.add(BOX, TRS((0, 1.3, -0.57), s=(3.2, 0.78, 0.02)), FAYANS)
    firin(S, TRS(tuple(FP)), t, calis=0.0, kapi=0.0, kase=False)
    c = np.array([0.42, 0.93, -0.02])
    S.add(("mk_kupa", lambda: m_lathe([(0, 0), (0.038, 0), (0.04, 0.1), (0.036, 0.1), (0.034, 0.006), (0, 0.006)], 40)), TRS(tuple(c)), KASE)
    S.add(CYL, TRS(tuple(c + (0, 0.092 + 0.012 * tasma, 0)), s=(0.036 + 0.006 * tasma, 0.01 + 0.012 * tasma, 0.036 + 0.006 * tasma)), Mat(srgb((240, 236, 226)), 0.6))
    if tasma > 0:
        S.add(("mk_kopuk", lambda: m_torus(1.0, 0.18, 48, 10)), TRS(tuple(c + (0, 0.101, 0)), s=0.039 * (0.8 + 0.2 * tasma)), Mat(srgb((244, 240, 230)), 0.7))
        for k in range(3):
            a = 0.6 + k * 2.1
            S.add(BOX, TRS(tuple(c + (0.0395 * math.cos(a), 0.085 - 0.02 * tasma, 0.0395 * math.sin(a))), ry(-a), (0.002, 0.03 * tasma, 0.008)), Mat(srgb((244, 240, 230)), 0.6))
    for i in range(18):
        ph = (t * 0.4 + i / 18) % 1.0
        S.particle(tuple(c + (0.02 * math.sin(i * 2 + t), 0.12 + 0.2 * ph, 0.02 * math.cos(i * 1.7))), 0.03 + 0.08 * ph, (0.93, 0.93, 0.95, 0.5 * math.sin(math.pi * ph)), kind=1, seed=i, rot=i)
    return ciz(S, cam, t)


def mol(t, cam, heat):
    return rb.mol_sahne(t, cam, heat=heat)


# ----------------------------------------------------------------- planlar
def fk(u, e0, e1, g0, g1=None, fov=44, dur=3.0, ap=0.0):
    return kc(u, e0, e1, g0, g1, fov, dur, near=0.01, far=60, ap=ap)


F = tuple(FP)
F_IC = tuple(FP + (-0.06, -0.08, 0.0))
Z = dict(cevap=zt("Cevap"), amerikan=zt("Amerikan"), bu=zt("Bu"), titres=zt("Titreşim"), mikro1=zt("Mikrodalga"), mikro2=zt("Mikrodalga", 3), dalgalar=zt("Dalgalar", 3), asiri=zt("aşırı"),
         kapi=zt("kapı"), kapisi=zt("Kapısı"), kaza=zt("Kazaların"))


def sh_a1(u, t):        # acilis: calisan firin, ic isik, doner kase
    return mutfak(t, fk(u, (0.55, 1.22, 0.75), (0.42, 1.18, 0.62), F_IC), calis=1.0, sicak=0.7)


def sh_a1b(u, t):       # radyoaktif yapar: kase yakin, buhar
    return mutfak(t, fk(u, (0.30, 1.32, 0.32), (0.25, 1.29, 0.27), tuple(FP + (-0.06, -0.09, 0.0)), fov=40), calis=1.0, kesit=True, sicak=1.0)


def sh_a2(u, t):        # MIT damgasi: firin onden
    return mutfak(t, fk(u, (-0.1, 1.15, 0.95), (-0.05, 1.13, 0.85), F), calis=1.0, sicak=1.0)


def sh_b1(u, t):        # EPA: mutfak genis
    return mutfak(t, fk(u, (1.1, 1.45, 1.5), (0.9, 1.4, 1.3), (0, 1.1, -0.3), fov=48), calis=1.0, sicak=1.0)


def sh_b2(u, t):        # mikrodalga denen dalgalar: kesit
    return mutfak(t, fk(u, (0.48, 1.4, 0.55), (0.40, 1.36, 0.47), F_IC), calis=1.0, kesit=True, dalga=1.0, sicak=1.0)


def sh_c1(u, t):        # yemegin icine girer: kase yakin
    return mutfak(t, fk(u, (0.16, 1.18, 0.26), (0.12, 1.16, 0.2), tuple(FP + (-0.06, -0.1, 0.0)), fov=40), calis=1.0, kesit=True, dalga=1.0, sicak=1.0)


def sh_c2(u, t):        # molekuller titresir
    return mol(t, rb._scam(u, 34, 30, 0.4, 0.3, pitch=0.1, fov=44, tgt=(0, -2, 0)), 1.0)


def sh_c3(u, t):        # isi uretir, yemek piser: kesit, kase buhar
    return mutfak(t, fk(u, (0.32, 1.3, 0.3), (0.26, 1.27, 0.25), tuple(FP + (-0.06, -0.09, 0.0)), fov=40), calis=1.0, kesit=True, sicak=1.0)


def sh_d1(u, t):        # iyonlastirmayan, radyoaktif yapmaz: kase sicak, firin acik
    return mutfak(t, fk(u, (0.35, 1.3, 0.55), (0.28, 1.26, 0.48), F_IC), calis=0.0, kapi=1.0, sicak=1.0)


def sh_e1b(u, t):       # radyoaktif yapmaz: kase tezgahta, genis
    return mutfak(t, fk(u, (-0.7, 1.4, 1.1), (-0.6, 1.36, 1.0), (0, 1.0, -0.3), fov=46), calis=0.0, kapi=1.0, sicak=0.8)


def sh_e1(u, t):        # yalnizca calisirken: firin calisir
    return mutfak(t, fk(u, (-0.55, 1.25, 0.8), (-0.45, 1.22, 0.7), F), calis=1.0, sicak=0.8)


def sh_e2(u, t):        # kapi acilinca kilit kapatir
    k = sm((t - Z["kapi"] + 0.1) / 0.6)
    return mutfak(t, fk(u, (0.3, 1.2, 0.85), (0.25, 1.2, 0.8), F), calis=1.0 - k, kapi=0.85 * k, sicak=0.8)


def sh_f1(u, t):        # kapisi hasarli
    return mutfak(t, fk(u, (0.32, 1.2, 0.72), (0.26, 1.18, 0.64), tuple(FP + (0.0, -0.02, 0.2)), fov=42), ezik=True, kapi=0.06)


def sh_g1(u, t):        # kazalarin cogu: tasan sut
    return sut_sahne(t, fk(u, (0.66, 1.16, 0.42), (0.62, 1.14, 0.37), (0.42, 1.0, -0.02), fov=42), tasma=sm(u / 1.5))


def sh_g1b(u, t):       # asiri isinan sivi: genis, kupadan buhar
    return sut_sahne(t, fk(u, (0.05, 1.3, 0.75), (0.1, 1.27, 0.66), (0.3, 1.0, -0.12), fov=46), tasma=1.0)


def sh_son(u, t):
    return mutfak(t, fk(u, (1.1, 1.45, 1.5), (1.0, 1.42, 1.4), (0, 1.1, -0.3), fov=48, dur=4.5), calis=0.0, sicak=0.5)


SHOTS = [(-1.0, sh_a1), (Z["mikro1"] + 0.6, sh_a1b), (Z["cevap"] - 0.15, sh_a2), (Z["amerikan"] - 0.1, sh_b1), (Z["amerikan"] + 1.9, sh_b2), (Z["bu"] - 0.1, sh_c1),
         (Z["bu"] + 1.6, sh_c2), (Z["titres"] - 0.1, sh_c3), (Z["mikro2"] - 0.1, sh_d1), (Z["mikro2"] + 2.3, sh_e1b), (Z["dalgalar"] - 0.1, sh_e1), (Z["kapi"] - 0.4, sh_e2),
         (Z["kapisi"] - 0.1, sh_f1), (Z["kaza"] - 0.1, sh_g1), (Z["asiri"] - 0.1, sh_g1b), (END0, sh_son)]


def yazilar(img, t):
    if t < Z["amerikan"]:
        kutu(img, t, -1.0, Z["cevap"] - 0.05, [("MİT Mİ, GERÇEK Mİ?", CYAN, 70, None), ("MİKRODALGA YEMEĞİ", WHITE, 74, None), ("RADYOAKTİF YAPAR", AMBER, 80, None)])
        a = fade(t, Z["cevap"] + 0.35, Z["cevap"] + 0.55) * (1 - fade(t, Z["amerikan"] - 0.25, Z["amerikan"]))
        stamp(img, "MİT", 540, 520, a, RED, 150, pop=0.3 * (1 - fade(t, Z["cevap"] + 0.35, Z["cevap"] + 0.7)))
    kutu(img, t, Z["amerikan"], Z["bu"] - 0.1, [("ABD ÇEVRE KORUMA", CYAN, 62, None), ("AJANSI'NA (EPA) GÖRE", CYAN, 62, None), ("MİKRODALGA = ELEKTROMANYETİK DALGA", WHITE, 44, Z["amerikan"] + 1.9)])
    kutu(img, t, Z["bu"], Z["mikro2"] - 0.1, [("YEMEĞE GİRER", WHITE, 84, None), ("MOLEKÜLLERİ TİTREŞTİRİR", AMBER, 64, Z["bu"] + 1.6), ("ISI ÜRETİR, YEMEK PİŞER", WHITE, 56, Z["titres"])])
    kutu(img, t, Z["mikro2"], Z["dalgalar"] - 0.1, [("İYONLAŞTIRMAYAN IŞINIM", CYAN, 64, None), ("YEMEK RADYOAKTİF OLMAZ", AMBER, 64, None)])
    kutu(img, t, Z["dalgalar"], Z["kapisi"] - 0.1, [("DALGA YALNIZ", WHITE, 84, None), ("FIRIN ÇALIŞIRKEN", AMBER, 80, None), ("KAPI AÇILINCA KAPANIR", WHITE, 60, Z["kapi"])])
    kutu(img, t, Z["kapisi"], Z["kaza"] - 0.1, [("KAPISI HASARLI FIRIN", WHITE, 70, None), ("KULLANILMAZ", RED, 96, None)])
    kutu(img, t, Z["kaza"], END0, [("KAZALARIN ÇOĞU:", WHITE, 74, None), ("SICAK YEMEK VE", AMBER, 74, None), ("SIVI YANIKLARI", AMBER, 74, None)])


K.kur("render_mikrodalga_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
