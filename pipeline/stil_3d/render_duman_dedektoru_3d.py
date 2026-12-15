#!/usr/bin/env python3
"""Gercekci 3D Short: Duman dedektorunde neden radyoaktif madde var? (duman-dedektorunde-neden-radyoaktif-madde-var.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-14 yerel Shorts gorevi (Bolum 7: radyasyon ve doz).
Kaynaklar (2026-12-14 acilip okundu):
ABD NRC, "Backgrounder on Smoke Detectors": "In the late 1930s, a Swiss physicist was working on a sensor for detecting poison
gas. Walter Jaeger's device failed to register small amounts of gas. Frustrated, he lit a cigarette-and the smoke moved the meter
on his gadget. Jaeger's experiment helped pave the way for today's smoke detector."; "Most units sold today use one microcurie or
less of americium-241. A 2001 NRC study found people with two of these units in their homes receive less than 0.002 millirems of
radiation dose each year. ... An East Coast resident receives that dose in about 12 hours"; "Two electrodes, or charged plates,
attract the ions, creating a small but steady current. Any smoke entering the chamber would interrupt the current and trigger the
alarm." ABD EPA RadTown, "Americium in Ionization Smoke Detectors": "Never tamper with an ionization smoke detector."
"""
from short_kit import *
import render_radon_3d as rd
import birincil as bi

NAME = "duman-dedektorunde-neden-radyoaktif-madde-var"
K = Kisa(NAME, vurgu=["zehirli", "dumanı", "sonu", "etmiyor", ("sigara", "ibresi"), "duman", ("radyoaktif", "amerikyum"),
                      ("alfa", "akım"), ("bozulur", "alarm"), "zararlı", ("doz", "12"), "açma", "kanalda", "takip"],
         degistir={("on", "iki"): "12"},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on Smoke Detectors", MUTED, F_M),
                 ("ABD Çevre Koruma Ajansı (EPA):", WHITE, F_SB), ("Americium in Ionization Smoke Detectors", MUTED, F_M)])
zt = K.zt
Z = dict(yanlis=zt("Yanlışlıkla"), otuz=zt("1930'ların"), yapti=zt("Yaptığı"), etm=zt("fark"), cani=zt("Canı"), sigara=zt("sigara"),
         ibre=zt("cihazın"), deney=zt("deney"), bugun=zt("Bugün"), icinde=zt("içinde"), amer=zt("radyoaktif"), sacti=zt("Saçtığı"),
         hava=zt("havaya"), plaka=zt("plaka"), akim=zt("akım"), duman=zt("Duman", 2), bozul=zt("bozulur"), alarm=zt("alarm"),
         peki=zt("Peki"), nrc=zt("Amerikan"), ev=zt("evdeki"), doga=zt("doğadan"), oniki=zt("yaklaşık"), yeter=zt("Yeter"))
END0 = K.son

PIRINC = Mat(srgb((176, 138, 72)), 0.42, 0.85, pat="fircali", scale=1.0)
CEVIZ = Mat(srgb((104, 70, 46)), 0.6, 0.0, pat="ahsap", scale=0.25)
MASA = Mat(srgb((120, 84, 56)), 0.75, 0.0, pat="ahsap", scale=0.08)
KADRAN = Mat(srgb((214, 208, 188)), 0.9, 0.0, pat="kagit", scale=0.6)
SIYAH = Mat(srgb((28, 28, 30)), 0.6, 0.0)
CELIK = Mat(srgb((160, 164, 170)), 0.45, 0.8, pat="fircali", scale=1.0)
CAM_M = Mat(srgb((190, 214, 222)), 0.08, 0.0, alpha=0.16, cast=False)
DUVAR30 = Mat(srgb((120, 138, 140)), 0.95, 0.0, pat="boya", scale=0.02)
KAGIT = Mat(srgb((206, 200, 182)), 0.95, 0.0, pat="kagit", scale=0.4)
BEYAZ = Mat(srgb((206, 208, 208)), 0.6, 0.0)


def duman(S, p0, yon, t, n=26, r0=0.25, r1=1.6, L=9.0, hiz=0.16, a=0.34, col=(0.80, 0.82, 0.86), seed=0, dal=0.5):
    """p0'dan yon dogrultusunda yukselen, genisleyen duman/gaz."""
    yon = np.asarray(yon, float)
    for i in range(n):
        ph = (t * hiz + i / n) % 1.0
        w = ph ** 0.8
        q = np.asarray(p0, float) + yon * L * ph + np.array([math.sin(t * 1.3 + ph * 7 + seed), 0.0, math.cos(t * 1.1 + ph * 6 + seed)]) * dal * w
        S.particle(tuple(q), r0 + (r1 - r0) * w, (*col, a * math.sin(math.pi * min(1.0, ph * 1.02)) ** 0.7), kind=1, seed=i * 0.61 + seed, rot=i * 1.7 + t * 0.2)


# ----------------------------------------------------------------- 1930'lar laboratuvari (birim: 10 cm)
def gosterge(S, T, aci, r=1.5):
    """yuvarlak analog gosterge; yuzu +z. aci: 0 (sol) .. 1 (sag)."""
    S.add(CYL, T @ TRS((0, 0, -0.25), rx(math.pi / 2), (r * 1.1, 0.5, r * 1.1)), SIYAH)
    S.add(CYL, T @ TRS((0, 0, 0.02), rx(math.pi / 2), (r, 0.08, r)), KADRAN)
    S.add(("dt_halka", lambda: m_torus(1.0, 0.07, 64, 14)), T @ TRS((0, 0, 0.06), rx(math.pi / 2), r * 1.04), PIRINC)
    for k in range(21):
        th = math.radians(215 - 250 * k / 20.0)
        b = k % 5 == 0
        c = np.array([math.cos(th), math.sin(th)]) * r * (0.80 if b else 0.84)
        S.add(BOX, T @ TRS((c[0], c[1], 0.075), rz(th), (r * (0.18 if b else 0.10), 0.035 if b else 0.02, 0.02)), SIYAH)
    th = math.radians(215 - 250 * aci)
    d = np.array([math.cos(th), math.sin(th), 0.0])
    S.add(CYL_LO, T @ align(tuple(-d * r * 0.16 + np.array([0, 0, 0.16])), tuple(d * r * 0.74 + np.array([0, 0, 0.16])), 0.032), Mat(srgb((170, 34, 26)), 0.5))
    S.add(CYL, T @ TRS((0, 0, 0.15), rx(math.pi / 2), (0.11, 0.12, 0.11)), PIRINC)
    S.add(CYL, T @ TRS((0, 0, 0.26), rx(math.pi / 2), (r * 0.99, 0.01, r * 0.99)), CAM_M.but(alpha=0.06))


OD = np.array([2.5, 0.0, 0.3])          # algilayici odasi (cam fanus) merkezi


def lab(t, cam, ibre=0.06, gaz=0.0, sig=0.0, poz=0.95, kisi=True):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.024, 0.03)
    S.sun_dir = norm((-0.45, 0.75, 0.6))
    S.sun_col = (1.15, 1.08, 0.98)
    S.sky_zen, S.sky_hor, S.gnd = (0.30, 0.32, 0.36), (0.36, 0.37, 0.39), (0.12, 0.10, 0.09)
    S.amb, S.env, S.exposure = 0.55, 0.55, poz
    S.bloom, S.bloom_th = 0.22, 2.2
    S.shadow_box = ((0, 2, 0), 13)
    S.ssao_r = 1.0
    S.add(BOX, TRS((0, -0.3, 0.5), s=(26, 0.6, 10)), MASA)
    S.add(BOX, TRS((0, 8, -7), s=(80, 40, 0.5)), DUVAR30)
    S.add(BOX, TRS((0, -4.0, -6.6), s=(80, 16, 0.4)), Mat(srgb((92, 76, 62)), 0.85, pat="ahsap", scale=0.06))
    for j in range(2):                                    # raf ve siseler
        y = 7.6 + j * 4.6
        S.add(BOX, TRS((0, y, -5.4), s=(30, 0.3, 2.4)), CEVIZ)
        rng = np.random.default_rng(4 + j)
        x = -13.5
        while x < 13.5:
            h, r = rng.uniform(1.2, 2.6), rng.uniform(0.35, 0.62)
            c = [(58, 84, 66), (110, 72, 40), (150, 160, 160), (70, 88, 112)][rng.integers(0, 4)]
            S.add(("dt_sise", lambda: m_lathe([(0, 0), (1, 0), (1, 0.68), (0.8, 0.78), (0.36, 0.84), (0.36, 0.96), (0.44, 0.97), (0.44, 1.0), (0, 1.0)], 36)),
                  TRS((x, y + 0.15, -5.4 + rng.uniform(-0.3, 0.4)), s=(r, h, r)), Mat(srgb(c), 0.35, 0.0))
            S.add(BOX, TRS((x, y + 0.15 + h * 0.36, -5.4 + r + 0.36), s=(r * 1.0, h * 0.26, 0.03)), KAGIT)
            x += r * 2 + rng.uniform(0.25, 0.9)
    # olcum cihazi: ceviz kutu, gosterge, dugmeler, pirinc uclar
    S.add(BOX, TRS((-2.6, 2.1, -0.8), s=(5.4, 4.2, 3.0)), CEVIZ)
    S.add(BOX, TRS((-2.6, 2.1, 0.72), s=(5.0, 3.8, 0.08)), Mat(srgb((38, 38, 42)), 0.5, 0.0))
    gosterge(S, TRS((-2.6, 2.55, 0.86)), ibre + 0.004 * math.sin(t * 17), 1.35)
    for x in (-4.3, -2.6, -0.9):
        S.add(CYL, TRS((x, 0.72, 0.95), rx(math.pi / 2), (0.28, 0.4, 0.28)), SIYAH)
        S.add(BOX, TRS((x, 0.86, 1.17), s=(0.04, 0.2, 0.03)), KADRAN)
    for x in (-3.6, -1.6):
        S.add(CYL, TRS((x, 4.4, -0.8), s=(0.16, 0.5, 0.16)), PIRINC)
        S.add(SPH, TRS((x, 4.7, -0.8), s=0.2), PIRINC)
    # algilayici: pirinc taban, iki plaka, cam fanus, kablolar
    S.add(CYL, TRS(tuple(OD + (0, 0.2, 0)), s=(1.5, 0.4, 1.5)), CEVIZ)
    S.add(CYL, TRS(tuple(OD + (0, 0.45, 0)), s=(1.35, 0.12, 1.35)), PIRINC)
    for y in (1.2, 2.3):
        S.add(CYL, TRS(tuple(OD + (0, y, 0)), s=(0.85, 0.07, 0.85)), PIRINC)
    S.add(CYL_LO, TRS(tuple(OD + (0, 0.85, 0)), s=(0.07, 0.8, 0.07)), PIRINC)
    S.add(CYL_LO, TRS(tuple(OD + (0, 2.75, 0)), s=(0.07, 0.9, 0.07)), PIRINC)
    S.add(("dt_fanus", lambda: m_lathe([(1.15, 0.0), (1.15, 1.9)] + [(1.15 * math.cos(a), 1.9 + 0.9 * math.sin(a)) for a in np.linspace(0.1, 1.45, 12)], 48)),
          TRS(tuple(OD + (0, 0.5, 0))), CAM_M)
    for k, (a, b) in enumerate((((-1.6, 4.7, -0.8), OD + (0, 3.2, 0)), ((-3.6, 4.7, -0.8), OD + (-1.2, 0.5, -0.4)))):
        a, b = np.array(a, float), np.array(b, float)
        pts = [a * (1 - s) + b * s + np.array([0, 1.1 * math.sin(math.pi * s) * (1 if k == 0 else 0.9), -0.4 * k * math.sin(math.pi * s)]) for s in np.linspace(0, 1, 24)]
        S.add(("dt_kablo%d" % k, lambda pts=pts: m_tube(np.array(pts), 0.06, 8)), np.eye(4), Mat(srgb((110, 40, 34) if k == 0 else (40, 44, 52)), 0.8))
    # gaz sisesi ve hortum
    g = np.array([5.9, 0, -0.4])
    S.add(("dt_erlen", lambda: m_lathe([(0, 0), (1.0, 0), (1.02, 0.1), (0.3, 1.25), (0.28, 1.7), (0.34, 1.75)], 40)), TRS(tuple(g), s=1.05), CAM_M.but(alpha=0.3))
    S.add(("dt_erlen_s", lambda: m_lathe([(0, 0.04), (0.94, 0.04), (0.66, 0.55), (0, 0.55)], 40)), TRS(tuple(g), s=1.0), Mat(srgb((126, 138, 70)), 0.5))
    # defter, kalem
    S.add(BOX, TRS((-6.8, 0.08, 1.9), ry(0.25), (3.0, 0.16, 2.1)), Mat(srgb((60, 70, 92)), 0.9))
    S.add(BOX, TRS((-6.8, 0.18, 1.9), ry(0.25), (2.8, 0.06, 1.95)), KAGIT)
    S.add(CYL_LO, TRS((-6.5, 0.27, 2.0), ry(0.9) @ rz(math.pi / 2), (0.05, 1.6, 0.05)), Mat(srgb((170, 130, 50)), 0.6))
    # kulluk ve sigara
    if sig > 0:
        c = np.array([3.2, 0, 3.4])
        S.add(("dt_kulluk", lambda: m_lathe([(0, 0.0), (0.8, 0.0), (0.95, 0.35), (0.85, 0.35), (0.72, 0.12), (0, 0.1)], 40)), TRS(tuple(c)), Mat(srgb((86, 96, 104)), 0.35, 0.1))
        u0, u1 = c + np.array([-0.55, 0.42, 0.15]), c + np.array([0.75, 0.40, -0.1])
        S.add(CYL, align(tuple(u0), tuple(u1), 0.075), Mat(srgb((214, 212, 204)), 0.9))
        S.add(SPH, TRS(tuple(u0), s=0.085), Mat(srgb((120, 60, 40)), 0.8, emi=(1.5, 0.42, 0.08)))
        duman(S, u0 + (0, 0.1, 0), (-0.09, 0.92, -0.36), t, n=34, r0=0.08, r1=0.7, L=6.5, hiz=0.2, a=0.2 * sig, dal=0.35)
        duman(S, OD + (0.2, 1.2, 0.9), (-0.05, 0.6, -0.5), t, n=16, r0=0.35, r1=0.9, L=2.4, hiz=0.24, a=0.26 * sig, seed=3, dal=0.3)
    if gaz > 0:
        duman(S, g + (0, 1.8, 0), (-0.95, 0.25, 0.1), t, n=34, r0=0.22, r1=1.0, L=4.4, hiz=0.2, a=0.40 * gaz, col=(0.62, 0.78, 0.30), seed=7, dal=0.35)
    if kisi:
        import santral
        santral.human(S, TRS((-9.4, -9.4, -3.2), ry(1.1), 10.5), col=srgb((196, 198, 196)), helmet=srgb((62, 46, 36)))
    for p, c, k in (((-7, 11, 5), (1.0, 0.86, 0.66), 1.3), ((8, 10, 6), (0.8, 0.9, 1.0), 0.9)):
        S.light(p, 13, c, k)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- dedektor (birim cm; tavana asili: taban ustte, y asagi)
PROF = [(6.2, 0.0), (6.2, -1.0), (5.9, -1.5), (5.2, -2.3), (4.4, -3.2), (3.6, -3.7), (0.0, -3.9)]


def dedektor(S, T, t=0.0, led=0.0, kesit=False):
    S.add(CYL, T @ TRS((0, 0.15, 0), s=(6.6, 0.3, 6.6)), BEYAZ)
    if kesit:
        S.add(("dd_kabuk", lambda: bi.m_kabuk([(r, y) for r, y in PROF[::-1]], 0.22, math.pi * 1.0, math.pi * 2.0, 64)), T, BEYAZ)
        S.add(CYL, T @ TRS((0, -0.35, 0), s=(5.6, 0.18, 5.6)), Mat(srgb((34, 92, 62)), 0.6))           # devre karti
        rng = np.random.default_rng(3)
        for i in range(26):
            a, r = rng.uniform(0, 6.28), rng.uniform(2.9, 5.1)
            S.add(BOX if i % 2 else CYL_LO, T @ TRS((math.cos(a) * r, -0.62, math.sin(a) * r), ry(a), (0.34, 0.4, 0.26)),
                  [SIYAH, Mat(srgb((176, 130, 60)), 0.6), Mat(srgb((60, 80, 120)), 0.5)][i % 3])
    else:
        S.add(("dd_dis", lambda: m_lathe(PROF[::-1], 72)), T, BEYAZ)
        for k in range(36):                                # hava yariklari
            a = k * 2 * math.pi / 36
            S.add(BOX, T @ TRS((math.cos(a) * 5.52, -1.92, math.sin(a) * 5.52), ry(-a) @ rz(0.72), (0.12, 0.95, 0.42)), SIYAH)
        for r in (1.1, 1.9, 2.7):                          # on izgara halkalari
            S.add(("dd_h%.1f" % r, lambda r=r: m_torus(r, 0.09, 56, 10)), T @ TRS((0, -3.84 + 0.02 * r, 0)), Mat(srgb((120, 124, 126)), 0.7))
    S.add(SPH, T @ TRS((3.0, -3.72, 1.6), s=0.22), Mat(srgb((120, 24, 20)), 0.4, emi=(0.15 + 3.2 * led, 0.02 + 0.16 * led, 0.02 + 0.1 * led)))


def odacik(S, T, t, akim=1.0, dmn=0.0, alfa=1.0, iyon=1.0, plk=1.0):
    """iyonlasma odacigi (birim cm): iki plaka, alt plakanin ortasinda kaynak; alfa izleri, +/- iyonlar, duman."""
    S.add(CYL, T @ TRS((0, 1.6, 0), s=(2.5, 0.12, 2.5)), CELIK.but(emi=(0.10 * plk, 0.03 * plk, 0.01 * plk)))
    S.add(CYL, T @ TRS((0, -1.6, 0), s=(2.5, 0.12, 2.5)), CELIK.but(emi=(0.01 * plk, 0.05 * plk, 0.10 * plk)))
    S.add(CYL, T @ TRS((0, -1.46, 0), s=(0.62, 0.16, 0.62)), PIRINC)
    S.add(CYL, T @ TRS((0, -1.35, 0), s=(0.36, 0.06, 0.36)), Mat(srgb((208, 176, 84)), 0.5, 0.5, emi=(0.9, 0.55, 0.12)))
    rng = np.random.default_rng(12)
    o = (T @ np.array([0, -1.3, 0, 1]))[:3]
    X = lambda q: tuple((T @ np.array([*q, 1.0]))[:3])
    sc = float(np.linalg.norm(T[:3, 0]))
    for i in range(int(22 * alfa)):                        # alfa parcaciklari: yukari yelpaze
        a, b = rng.uniform(0, 6.28), rng.uniform(0.05, 0.95)
        d = np.array([math.cos(a) * b, 1.0, math.sin(a) * b])
        d /= np.linalg.norm(d)
        ph = (t * 1.25 + rng.uniform()) % 1.0
        for j in range(9):
            s_ = ph * 2.75 - j * 0.11
            if s_ > 0:
                S.particle(X(np.array([0, -1.3, 0]) + d * s_), (0.20 if j == 0 else 0.11) * sc, (1.0, 0.72, 0.28, (0.95 if j == 0 else 0.42 * (1 - j / 9)) * (1 - ph ** 4)), add=True)
    tut = 0.85 * dmn
    for i in range(int(92 * iyon)):                        # iyon ciftleri plakalara suruklenir
        art = i % 2 == 0
        r, a = 2.1 * math.sqrt(rng.uniform()), rng.uniform(0, 6.28)
        y0 = rng.uniform(-1.0, 1.0)
        f0, sec = rng.uniform(), rng.uniform()
        ph = (t * 0.55 * (1.0 - 0.9 * tut * (sec < 0.9)) + f0) % 1.0
        y = y0 + ((1.48 if not art else -1.48) - y0) * ph   # + iyonlar (-) plakaya, - iyonlar (+) plakaya
        al = (0.9 if sec > tut else 0.9 * (1 - 0.8 * dmn)) * min(1.0, 8 * ph) * akim
        q = X((math.cos(a) * r, y, math.sin(a) * r))
        S.particle(q, 0.15 * sc, ((1.0, 0.42, 0.22) if art else (0.35, 0.82, 1.0)) + (al,), add=True)
    if dmn > 0:
        for i in range(34):
            ph = (t * 0.22 + i / 34) % 1.0
            q = np.array([-4.2 + 7.4 * ph, rng.uniform(-1.0, 1.0) + 0.3 * math.sin(t + i), rng.uniform(-1.6, 1.6)])
            S.particle(X(q), (0.65 + 0.45 * ph) * sc, (0.62, 0.64, 0.68, 0.30 * dmn * math.sin(math.pi * ph)), kind=1, seed=i * 0.7, rot=i + 0.2 * t)
    return o


def odacik_sahne(t, cam, **kw):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.020, 0.034, 0.066)
    S.sun_dir = norm((-0.4, 0.7, 0.6))
    S.sun_col = (1.5, 1.5, 1.6)
    S.sky_zen, S.sky_hor = (0.3, 0.36, 0.46), (0.36, 0.42, 0.52)
    S.amb, S.env, S.exposure = 0.7, 0.8, 0.95
    S.bloom, S.bloom_th = 0.3, 1.8
    S.shadow_box = ((0, 0, 0), 8)
    S.add(CYL, TRS((0, 2.6, -0.5), s=(7.5, 0.2, 7.5)), Mat(srgb((34, 92, 62)), 0.6))                 # ustte devre karti
    S.add(CYL, TRS((0, -3.4, -0.5), s=(7.5, 0.25, 7.5)), BEYAZ.but(col=srgb((120, 126, 134))))
    for k in range(40):
        a = math.pi + k * math.pi / 39
        S.add(BOX, TRS((math.cos(a) * 6.9, -0.4, -0.5 + math.sin(a) * 6.9), ry(-a), (0.2, 6.0, 0.62)), BEYAZ.but(col=srgb((110, 118, 128))))
    for x in (-2.9, 2.9):
        S.add(CYL_LO, TRS((x, 0.9 if x < 0 else -0.6, -0.4), s=(0.1, 3.4, 0.1)), PIRINC)
    odacik(S, np.eye(4), t, **kw)
    S.light((0, 0.2, 5.0), 7, (0.8, 0.9, 1.0), 0.8)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- gunumuz: oturma odasi (metre)
PARKE = Mat(srgb((150, 116, 82)), 0.7, 0.0, pat="ahsap", scale=0.7)
SIVA = Mat(srgb((176, 182, 184)), 0.95, 0.0, pat="boya", scale=0.08)
TAVAN = Mat(srgb((184, 188, 190)), 0.95, 0.0)
KANEPE = Mat(srgb((70, 96, 118)), 0.95, 0.0, pat="karton", scale=2.0)
DP = np.array([0.0, 2.6, 0.2])


def salon(t, cam, led=0.0, dmn=0.0, halka=0.0, yakin=False, poz=0.95):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.035, 0.04)
    S.sun_dir = norm((0.6, 0.55, 0.55))
    S.sun_col = (1.0, 0.95, 0.88)
    S.sky_zen, S.sky_hor, S.gnd = (0.34, 0.37, 0.42), (0.4, 0.42, 0.45), (0.26, 0.23, 0.2)
    S.amb, S.env, S.exposure = 0.62, 0.5, poz
    S.bloom, S.bloom_th = 0.25, 2.0
    S.shadow_box = (tuple(DP - (0, 0.1, 0)), 0.5) if yakin else ((0, 1.2, 0), 4.2)
    S.add(BOX, TRS((0, -0.05, 0), s=(6.4, 0.1, 6.4)), PARKE)
    S.add(BOX, TRS((0, 1.3, -3.2), s=(6.4, 2.6, 0.1)), SIVA)
    S.add(BOX, TRS((-3.2, 1.3, 0), s=(0.1, 2.6, 6.4)), SIVA)
    S.add(BOX, TRS((3.2, 1.3, 0), s=(0.1, 2.6, 6.4)), SIVA)
    S.add(BOX, TRS((0, 2.65, 0), s=(6.4, 0.1, 6.4)), TAVAN)
    S.add(BOX, TRS((1.5, 1.5, -3.12), s=(1.5, 1.3, 0.04)), Mat(srgb((150, 186, 214)), 0.3, emi=(0.42, 0.55, 0.68)))     # pencere
    for x in (0.72, 1.5, 2.28):
        S.add(BOX, TRS((x, 1.5, -3.08), s=(0.06, 1.4, 0.06)), BEYAZ)
    for y in (0.82, 2.18):
        S.add(BOX, TRS((1.5, y, -3.08), s=(1.62, 0.06, 0.06)), BEYAZ)
    S.add(BOX, TRS((-0.9, 0.28, -2.45), s=(2.2, 0.36, 0.95)), KANEPE)
    S.add(BOX, TRS((-0.9, 0.62, -2.85), s=(2.2, 0.6, 0.24)), KANEPE)
    for x in (-2.08, 0.28):
        S.add(BOX, TRS((x, 0.42, -2.45), s=(0.22, 0.5, 0.95)), KANEPE)
    for x in (-1.4, -0.4):
        S.add(BOX, TRS((x, 0.66, -2.62), rx(-0.3), (0.5, 0.42, 0.14)), Mat(srgb((196, 150, 74)), 0.95))
    S.add(BOX, TRS((-0.8, 0.40, -1.1), s=(1.2, 0.05, 0.6)), Mat(srgb((104, 72, 48)), 0.7, pat="ahsap", scale=1.0))
    for x in (-1.3, -0.3):
        for z in (-1.34, -0.86):
            S.add(BOX, TRS((x, 0.19, z), s=(0.05, 0.38, 0.05)), SIYAH)
    S.add(BOX, TRS((-0.8, 0.01, -1.2), s=(2.6, 0.02, 1.9)), Mat(srgb((132, 138, 142)), 1.0, pat="karton", scale=3.0))
    for i in range(5):                                     # kitaplik
        S.add(BOX, TRS((-2.75, 0.3 + i * 0.42, 0.2), s=(0.36, 0.03, 1.5)), Mat(srgb((120, 88, 60)), 0.8, pat="ahsap", scale=1.0))
        rng = np.random.default_rng(i)
        z = -0.5
        while z < 0.85 and i < 4:
            w = rng.uniform(0.03, 0.07)
            S.add(BOX, TRS((-2.75, 0.32 + i * 0.42 + 0.14, z), s=(0.24, rng.uniform(0.2, 0.3), w * 0.9)), Mat(srgb(tuple(rng.integers(50, 170, 3))), 0.9))
            z += w
    dedektor(S, TRS(tuple(DP), s=0.01 if yakin else 0.014), t, led)
    if led > 0:
        S.light(tuple(DP + (0.03, -0.045, 0.016)), 0.05, (1.0, 0.16, 0.1), 0.5 * led)
    if dmn > 0:
        duman(S, (0.25, 0.9 if not yakin else 2.2, 0.2), (-0.12, 1.0, 0.0), t, n=40, r0=0.05, r1=0.34 if not yakin else 0.10,
              L=1.65 if not yakin else 0.34, hiz=0.2, a=0.30 * dmn, col=(0.60, 0.62, 0.66), dal=0.12 if not yakin else 0.04)
        for i in range(22):                                # tavanda yayilan duman
            a = i * 2.4
            ph = (t * 0.13 + i / 22) % 1.0
            rr = (0.1 + 1.2 * ph) if not yakin else 0.05 + 0.22 * ph
            S.particle((DP[0] + math.cos(a) * rr, DP[1] - (0.10 if not yakin else 0.035), DP[2] + math.sin(a) * rr), 0.28 if not yakin else 0.06,
                       (0.60, 0.62, 0.66, 0.24 * dmn * math.sin(math.pi * ph)), kind=1, seed=i, rot=i)
    if halka > 0:                                          # alarm ses dalgalari
        for i in range(4):
            ph = (t * 1.3 + i / 4) % 1.0
            r = (0.10 + 0.55 * ph) if not yakin else 0.075 + 0.16 * ph
            S.add(("dd_dalga", lambda: m_torus(1.0, 0.012, 72, 8)), TRS(tuple(DP - (0, 0.05 + 0.22 * ph * (1 if not yakin else 0.3), 0)), s=r),
                  Mat((1, 0.2, 0.12), 0.5, emi=(1.3, 0.22, 0.12), alpha=0.8 * halka * (1 - ph), cast=False))
    for p, k in (((-1.2, 2.2, 1.6), 0.75), ((1.6, 2.1, 1.8), 0.65)):
        S.light(p, 3.6, (1.0, 0.95, 0.88), k)
    return ciz(S, cam, t)


def kesit_sahne(t, cam, **kw):
    """dedektorun kesiti (cm), tavanda: devre karti ve iyonlasma odacigi."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.05, 0.06, 0.075)
    S.sun_dir = norm((-0.4, 0.35, 0.8))
    S.sun_col = (1.5, 1.45, 1.4)
    S.sky_zen, S.sky_hor, S.gnd = (0.3, 0.33, 0.38), (0.36, 0.39, 0.43), (0.3, 0.3, 0.3)
    S.amb, S.env, S.exposure = 0.7, 0.6, 0.95
    S.bloom, S.bloom_th = 0.25, 1.9
    S.shadow_box = ((0, -2, 0), 12)
    S.add(BOX, TRS((0, 0.8, 0), s=(90, 1.0, 60)), TAVAN)
    S.add(BOX, TRS((0, -20, -30), s=(120, 60, 1)), SIVA.but(scale=0.01))
    dedektor(S, TRS((0, 0, 0), s=1.0), t, 0.2, kesit=True)
    odacik(S, TRS((0, -2.05, 0.4), s=0.72), t, **kw)
    S.light((0, -4, 10), 12, (1.0, 0.97, 0.9), 0.9)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- doz: ev ve gokyuzu
def ekli(mod, fn, cagri):
    """baska bir betigin sahnesine nesne ekler (ciz'den hemen once)."""
    eski = mod.ciz
    mod.ciz = lambda S, cam, t: (fn(S, cam), eski(S, cam, t))[1]
    try:
        return cagri()
    finally:
        mod.ciz = eski


EV_D = [(-1.2, rd.H1 - 0.06, -1.2), (0.9, 2 * rd.H1 - 0.06, -1.4)]


def ev_kesit(t, cam):
    def fn(S, cam):
        for p in EV_D:
            dedektor(S, TRS(p, s=0.075), t, 0.5 + 0.5 * math.sin(t * 3))
    return ekli(rd, fn, lambda: rd.kesit_sahne(t, cam, ic=0.0, dis=0.0, yer=0.0))


def dogal(t, cam, k=1.0):
    """disarida dogal radyasyon: gokten gelen kozmik parcacik izleri, topraktan yukselen isiltilar."""
    def fn(S, cam):
        rng = np.random.default_rng(5)
        for i in range(46):
            x, z = rng.uniform(-16, 16), rng.uniform(-8, 10)
            ph = (t * rng.uniform(0.5, 0.9) + rng.uniform()) % 1.0
            y = 24 * (1 - ph)
            for j in range(10):
                S.particle((x + 0.14 * j, y + 0.40 * j, z), 0.16 - 0.011 * j, (0.45, 0.85, 1.0, 0.95 * k * (1 - j / 10)), add=True)
        for i in range(46):
            x, z = rng.uniform(-12, 12), rng.uniform(5, 11)
            ph = (t * 0.35 + rng.uniform()) % 1.0
            S.particle((x, 0.1 + 2.2 * ph, z), 0.17, (1.0, 0.72, 0.28, 0.9 * k * math.sin(math.pi * ph)), add=True)
    return ekli(rd, fn, lambda: rd.dis_sahne(t, cam))


# ----------------------------------------------------------------- planlar
def lk(u, e0, e1, g0, g1=None, fov=46, dur=3.0, ap=0.0):
    return kc(u, e0, e1, g0, g1, fov, dur, near=0.02, far=3000, ap=ap)


def sh_a1(u, t):        # acilis: 1930'lar laboratuvari, gaz algilayiciya akar
    return lab(t, lk(u, (4.6, 6.2, 18.5), (3.4, 5.6, 16.5), (0.6, 2.6, 0)), gaz=1.0)


def sh_a2(u, t):        # yanlislikla dumani buldu: ibre ve duman
    return lab(t, lk(u, (1.4, 3.8, 13.2), (0.9, 3.6, 12.2), (-0.3, 2.4, 0.4)), sig=1.0, ibre=0.08 + 0.6 * sm((u - 0.2) / 0.7))


def sh_b1(u, t):        # 1930'larin sonu: raf, cihaz, fizikci
    return lab(t, lk(u, (-2.0, 8.5, 19.0), (-1.0, 8.0, 17.8), (-0.6, 3.4, -1)))


def sh_b2(u, t):        # yaptigi cihaz: algilayici yakin, gaz sarar
    return lab(t, lk(u, (6.2, 4.2, 8.0), (5.4, 3.9, 7.4), (2.4, 1.7, 0)), gaz=1.0)


def sh_b3(u, t):        # gazi fark etmiyor: ibre yerinde
    return lab(t, lk(u, (-2.0, 3.3, 8.2), (-2.3, 3.1, 7.2), (-2.4, 2.3, 0.8)), gaz=0.5)


def sh_c1(u, t):        # sigara: kulluk, duman yukselir
    return lab(t, lk(u, (5.6, 3.0, 10.6), (5.0, 2.8, 9.8), (2.7, 1.6, 1.2)), sig=1.0)


def sh_c2(u, t):        # ibre oynuyor
    return lab(t, lk(u, (-1.2, 3.4, 8.0), (-1.8, 3.2, 7.2), (-2.4, 2.3, 0.8)), sig=1.0, ibre=0.06 + 0.62 * sm((t - Z["ibre"] - 0.25) / 0.6) + 0.02 * math.sin(t * 6))


def sh_d1(u, t):        # duman dedektorunun yolu: bugunku salon
    return salon(t, lk(u, (2.3, 1.35, 2.7), (1.9, 1.3, 2.4), (-0.3, 1.75, -0.6), (-0.25, 1.9, -0.5), 58))


def sh_e1(u, t):        # tavandaki dedektor yakin
    return salon(t, lk(u, (0.20, 2.34, 0.52), (0.16, 2.35, 0.47), tuple(DP - (0, 0.012, 0)), fov=34), led=0.5 + 0.5 * math.sin(t * 4), yakin=True)


def sh_e2(u, t):        # icinde: kesit
    return kesit_sahne(t, lk(u, (3.0, -7.0, 22.0), (2.0, -6.0, 18.5), (0, -1.9, 0), fov=40), alfa=0.0, iyon=0.0, akim=0.0)


def sh_e3(u, t):        # amerikyum kaynagi yakin
    return kesit_sahne(t, lk(u, (2.4, -0.2, 9.0), (1.8, -0.4, 7.8), (0, -2.4, 0.4), fov=40), alfa=1.0, iyon=0.0, akim=0.0)


def sh_f1(u, t):        # alfa parcaciklari havaya yuk kazandirir
    return odacik_sahne(t, lk(u, (3.2, 1.0, 13.2), (2.2, 0.8, 12.2), (0, -0.1, 0), fov=40), iyon=sm((t - Z["hava"] + 0.4) / 0.8))


def sh_f2(u, t):        # iki plaka arasinda akim
    return odacik_sahne(t, lk(u, (-4.0, 0.4, 12.6), (-3.0, 0.3, 11.8), (0, -0.1, 0), fov=40))


def sh_g1(u, t):        # duman girince akim bozulur
    return odacik_sahne(t, lk(u, (2.0, 0.6, 13.4), (1.4, 0.5, 12.8), (-0.2, -0.1, 0), fov=40), dmn=sm(u / 0.9))


def sh_g2(u, t):        # alarm calar
    return salon(t, lk(u, (0.23, 2.30, 0.60), (0.20, 2.31, 0.56), tuple(DP - (0, 0.015, 0)), fov=36), led=float(int(t * 6) % 2), dmn=1.0, halka=1.0, yakin=True)


def sh_h1(u, t):        # peki zararli mi: salon
    return salon(t, lk(u, (-1.9, 1.25, 2.8), (-1.6, 1.25, 2.5), (0.3, 1.7, -0.6), fov=58), led=0.4)


def sh_i1(u, t):        # NRC: kesit, kaynak folyoda
    return kesit_sahne(t, lk(u, (-3.0, -5.4, 19.5), (-2.2, -5.0, 17.6), (0, -1.9, 0), fov=40))


J1 = lambda u: rd.lc(u, (4.0, 4.0, 25), (3.2, 3.8, 22.5), (0, 2.6, 0), (0, 2.8, 0), 44)


def sh_j1(u, t):        # evdeki iki dedektor
    return ev_kesit(t, J1(u))


def sh_k1(u, t):        # dogadan 12 saatte alinan
    return dogal(t, rd.lc(u, (11, 4.0, 28), (9, 4.0, 25), (0, 5.0, 0), (0, 5.4, 0), 48))


def sh_l1(u, t):        # yeter ki icini acma
    return salon(t, lk(u, (-0.22, 2.33, 0.56), (-0.18, 2.34, 0.50), tuple(DP - (0, 0.012, 0)), fov=34), led=0.5 + 0.5 * math.sin(t * 4), yakin=True)


def sh_son(u, t):
    return salon(t, lk(u, (2.3, 1.35, 2.7), (2.0, 1.3, 2.5), (-0.3, 1.75, -0.6), fov=58, dur=4.5), led=0.4)


SHOTS = [(-1.0, sh_a1), (Z["yanlis"] - 0.1, sh_a2), (Z["otuz"] - 0.1, sh_b1), (Z["yapti"] - 0.1, sh_b2), (Z["etm"] - 0.15, sh_b3),
         (Z["cani"] - 0.1, sh_c1), (Z["ibre"] - 0.1, sh_c2), (Z["deney"] + 0.45, sh_d1), (Z["bugun"] - 0.1, sh_e1), (Z["icinde"] - 0.1, sh_e2),
         (Z["amer"] - 0.15, sh_e3), (Z["sacti"] - 0.1, sh_f1), (Z["plaka"] - 0.5, sh_f2), (Z["duman"] - 0.1, sh_g1), (Z["alarm"] - 0.15, sh_g2),
         (Z["peki"] - 0.1, sh_h1), (Z["nrc"] - 0.1, sh_i1), (Z["ev"] - 0.1, sh_j1), (Z["doga"] - 0.1, sh_k1), (Z["yeter"] - 0.1, sh_l1), (END0, sh_son)]


def akim_cubugu(img, t, a, k):
    """alt orta: akim gostergesi (yatay cubuk)."""
    if a <= 0.003:
        return
    koyu_kutu(img, 190, 1130, 890, 1260, a)
    label(img, "AKIM", 540, 1166, a, 44, WHITE, F_B)
    over = img.copy()
    cv2.rectangle(over, (240, 1208), (840, 1234), (40, 52, 80), -1, cv2.LINE_AA)
    cv2.rectangle(over, (240, 1208), (int(240 + 600 * clamp01(k)), 1234), CYAN if k > 0.5 else RED, -1, cv2.LINE_AA)
    cv2.addWeighted(over, a, img, 1 - a, 0, dst=img)


def yazilar(img, t):
    if t < Z["otuz"]:
        kutu(img, t, -1.0, Z["yanlis"] - 0.05, [("ZEHİRLİ GAZ", WHITE, 96, None), ("ARIYORDU", WHITE, 96, None)])
        kutu(img, t, Z["yanlis"] - 0.05, Z["otuz"] - 0.1, [("YANLIŞLIKLA", WHITE, 88, None), ("DUMANI BULDU", AMBER, 92, None)])
    kutu(img, t, Z["otuz"], Z["yapti"] - 0.1, [("1930'LARIN SONU", AMBER, 88, None), ("İSVİÇRELİ FİZİKÇİ", WHITE, 72, None)])
    kutu(img, t, Z["yapti"], Z["cani"] - 0.1, [("CİHAZ GAZI", WHITE, 88, None), ("FARK ETMİYOR", AMBER, 92, None)])
    kutu(img, t, Z["cani"], Z["deney"] + 0.3, [("SİGARA DUMANI", WHITE, 84, None), ("İBREYİ OYNATIYOR", AMBER, 80, Z["ibre"])])
    kutu(img, t, Z["deney"] + 0.4, Z["bugun"] - 0.1, [("DUMAN DEDEKTÖRÜNÜN", WHITE, 70, None), ("YOLU AÇILDI", AMBER, 88, None)])
    kutu(img, t, Z["bugun"], Z["sacti"] - 0.1, [("ÇOK AZ MİKTARDA", WHITE, 76, None), ("AMERİKYUM-241", AMBER, 92, Z["amer"])])
    kutu(img, t, Z["sacti"], Z["plaka"] - 0.5, [("ALFA PARÇACIKLARI", AMBER, 76, None), ("HAVAYI İYONLAŞTIRIR", WHITE, 68, Z["hava"])])
    kutu(img, t, Z["plaka"] - 0.4, Z["duman"] - 0.1, [("İKİ PLAKA ARASINDA", WHITE, 72, None), ("SÜREKLİ AKIM", CYAN, 92, None)])
    kutu(img, t, Z["duman"], Z["peki"] - 0.1, [("DUMAN AKIMI BOZAR", WHITE, 74, None), ("ALARM ÇALAR", RED, 96, Z["alarm"])])
    kutu(img, t, Z["peki"], Z["nrc"] - 0.1, [("ZARARLI MI?", AMBER, 108, None)])
    kutu(img, t, Z["nrc"], Z["ev"] - 0.1, [("ABD NÜKLEER DÜZENLEME", CYAN, 60, None), ("KURULU'NA (NRC) GÖRE", CYAN, 60, None)])
    kutu(img, t, Z["ev"], Z["yeter"] - 0.1, [("2 DEDEKTÖR · 1 YIL", WHITE, 80, None), ("≈ DOĞADAN 12 SAAT", AMBER, 80, Z["doga"])])
    kutu(img, t, Z["yeter"], END0, [("YETER Kİ", WHITE, 92, None), ("İÇİNİ AÇMA", AMBER, 104, None)])
    a = win(t, Z["ev"] + 0.1, Z["doga"] - 0.2, 0.25)
    if a > 0:
        cam = J1(t - Z["ev"] + 0.1)
        for i, p in enumerate(EV_D):
            etiket(img, cam, p, "DEDEKTÖR %d" % (i + 1), a, AMBER, 36, dy=56)
    k = 1.0 - 0.85 * sm((t - Z["duman"] - 0.5) / 0.9) + 0.015 * math.sin(t * 9)
    akim_cubugu(img, t, win(t, Z["akim"] - 0.6, Z["alarm"] - 0.2, 0.25), k * sm((t - Z["akim"] + 0.6) / 0.6))


K.kur("render_duman_dedektoru_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
