#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktorun suyu neden mavi parlar? (reaktor-suyu-neden-mavi-parlar.mp4), 1080x1920, KALITE=2, 60 fps.
Konu: Cerenkov isigi. 2026-12-20.
Kaynak (2026-12-20 acildi ve okundu): ABD Enerji Bakanligi, "Cherenkov Radiation Explained"
https://www.energy.gov/ne/articles/cherenkov-radiation-explained
Kullanim: WORK=.. KALITE=2 FPS=60 python render_cerenkov_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import bulut
import cerenkov as ce

NAME = "reaktor-suyu-neden-mavi-parlar"
K = Kisa(NAME,
         vurgu=["masmavi", "lamba", "yüklü", "ışıktan", "doğru.", "yavaşlar.", "%75'ine", "geçebilir.", "uçağı", "patlaması", "ışıkla.", "dalgası",
                "kısadır.", "mavi", "Çerenkov", "Nobel", "izi.", "kanalda", "takip"],
         kaynak=[("ABD Enerji Bakanlığı (DOE):", WHITE, F_SB), ("Cherenkov Radiation Explained", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), isigin=zt("Işığın"), firl=zt("fırlayan"), hic=zt("Hiçbir"), bos=zt("Boşlukta"), ama2=zt("Ama", 2), girince=zt("girince"), amer=zt("Amerikan"),
         hizi=zt("hızı,"), yuz=zt("%75'ine"), yakit=zt("Yakıttan", 2), isigi=zt("ışığı"), ses=zt("Ses"), arka=zt("Arkasında"), burada=zt("Burada"),
         parc=zt("Parçacık"), ardinda=zt("ardında"), bu=zt("Bu", 4), goz=zt("Gözümüz"), mor=zt("mor"), bunu=zt("Bunu"), cer=zt("Çerenkov"),
         kesif=zt("Keşif"), yani=zt("Yani"), suda=zt("suda", 2))


# ------------------------------------------------------------------ havuz
def su_alti(dens=0.055):
    S = Sahne()
    rk.ortam_su(S, dens=dens, caus=0.35, cscale=1.2)
    S.fog_col = (0.001, 0.010, 0.040)
    S.sky_zen, S.sky_hor, S.gnd = (0.012, 0.035, 0.085), (0.008, 0.025, 0.065), (0.004, 0.012, 0.03)
    S.sun_col = (0.06, 0.09, 0.14)
    S.shadow = False
    S.parca_maskesiz = True
    S.bloom = 0.35
    S.exposure = 0.85
    return S


def hav(u, t, e0, e1, g0, g1=None, fov=52, k=1.0, ust=False, dur=3.0, ek=None):
    S = su_alti(0.018 if ust else 0.055)
    ce.havuz(S, t, k, ust)
    if ust:
        S.light((3.0, 12.5, 5.0), 14.0, (0.85, 0.9, 1.0), 0.8)
        q = sm(u / dur)                      # su yuzeyinin hemen ustunde, bakis isini boyunca kalbin mavi isimasi
        e = np.array(e0) * (1 - q) + np.array(e1) * q
        for yk, bo, al in ((1.0, 4.2, 0.50), (1.2, 7.5, 0.26)):
            h = np.array([0.0, yk, 0.0])
            f = (7.6 - e[1]) / (h[1] - e[1])
            S.particle(tuple(e + (h - e) * f), bo * f, (0.16, 0.55, 1.0, al * (1 + 0.04 * math.sin(t * 2.3))), kind=0, add=True)
    else:
        rk.su_kabarcik(S, t, (0, 2.4, 0), 3.0, n=70, seed=4, size=0.022, speed=0.10)
    if ek:
        ek(S)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def sh_a1(u, t): return hav(u, t, (1.5, 15.0, 4.6), (1.0, 13.2, 3.8), (0, 1.2, 0.9), fov=52, ust=True, dur=4.5, k=1.7)
def sh_a2(u, t): return hav(u, t, (2.6, 4.4, 2.2), (1.9, 3.8, 2.7), (0, 1.75, 0), fov=58)
def sh_g1(u, t): return hav(u, t, (-2.6, 3.0, 2.0), (-2.0, 2.4, 2.4), (0, 1.1, 0), fov=58)
def sh_z1(u, t): return hav(u, t, (-1.4, 4.6, 2.9), (-2.2, 5.6, 2.2), (0, 1.3, 0), fov=58)
def sh_son(u, t): return hav(u, t, (-2.2, 5.6, 2.2), (-1.6, 6.4, 2.6), (0, 1.3, 0), fov=58, dur=4.0)


_RN = np.random.default_rng(8)
_PR = [(_RN.uniform(-0.9, 0.9), _RN.uniform(0.2, 1.8), _RN.uniform(0, 1), norm((_RN.uniform(-0.9, 0.9), _RN.uniform(-0.3, 0.8), _RN.uniform(0.5, 1.0)))) for _ in range(16)]


def parcalar(S, t):
    """yakittan disari firlayan yuklu parcaciklar: parlak nokta + mavi iz."""
    for x, y, f0, d in _PR:
        f = (t * 0.75 + f0) % 1.0
        a = math.sin(min(1.0, f * 1.15) * math.pi)
        p = np.array([x, y, 1.05]) + np.array(d) * 1.25 * f
        S.particle(tuple(p), 0.11, (1.0, 0.82, 0.45, a), kind=0, add=True)
        for j in range(12):
            q = p - np.array(d) * 0.07 * j
            S.particle(tuple(q), 0.08 + 0.008 * j, (0.2, 0.6, 1.0, 0.32 * a * (1 - j / 12)), kind=0, add=True)


def sh_f1(u, t): return hav(u, t, (1.7, 2.9, 3.0), (1.2, 2.6, 3.1), (0, 1.5, 0), fov=58, ek=lambda S: parcalar(S, t))


# ------------------------------------------------------------------ isik yarisi: bosluk ve su sutunu
YB = {}
H = 8.6


def yaris(t, cam, f_bos=None, f_su=None, f_par=None, tek=False, bos=False):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.008, 0.011, 0.022)
    S.bloom = 0.5
    S.parca_maskesiz = True
    S.sun_col = (0.9, 0.95, 1.05)
    S.shadow = False
    met = Mat(srgb((120, 128, 138)), 0.5, 0.6, pat="fircali")
    S.add(BOX, TRS((0, -H / 2 - 0.65, 0), s=(40, 0.3, 40)), Mat(srgb((32, 36, 46)), 0.9, pat="beton", scale=0.4))
    for x, su in (((0.0, not bos),) if tek else ((-1.35, False), (1.35, True))):
        for y in (-H / 2 - 0.2, H / 2 + 0.2):
            S.add(CYL, TRS((x, y, 0), s=(1.05, 0.34, 1.05)), met)
        S.add(("ck_cam", lambda: m_lathe([(0.92, -H / 2), (0.92, H / 2)], 72)), TRS((x, 0, 0)), Mat(srgb((16, 96, 190)), 0.7, alpha=0.50, emi=(0.0, 0.05, 0.16), cast=False) if su else Mat(srgb((150, 165, 185)), 0.6, alpha=0.06, cast=False))
        for k in range(9):
            S.add(("ck_olc", lambda: m_torus(0.94, 0.018, 72, 8)), TRS((x, -H / 2 + H * k / 8, 0)), met)
        if su:
            for k in range(26):
                a = k * 2.4
                y = (-0.5 + (k * 0.37 + t * 0.05) % 1.0) * H
                S.particle((x + 0.55 * math.cos(a), y, 0.75 + 0.2 * math.sin(a)), 0.05, (0.7, 0.9, 1.0, 0.35), kind=2)
    xs = 0.0 if tek else 1.35

    def isik(x, f):
        if f is None:
            return
        y = -H / 2 + H * f
        S.add(SPH, TRS((x, y, 0.96), s=(0.20, 0.20, 0.10)), Mat((0.9, 0.8, 0.5), 0.6, emi=(1.0, 0.80, 0.42), cast=False))
        S.particle((x, y, 1.75), 1.4, (1.0, 0.80, 0.42, 0.55), kind=0, add=True)
        for j in range(22):
            yy = y - 0.09 * j
            if yy > -H / 2:
                S.particle((x, yy, 1.45), 0.42 * (1 - j / 28), (1.0, 0.78, 0.40, 0.42 * (1 - j / 22)), kind=0, add=True)
    isik(0.0 if bos else -1.35, f_bos)
    isik(xs, f_su)
    if f_par is not None:
        y = -H / 2 + H * f_par
        ce.iz_konisi(S, t, (xs, y, 1.0), (0, 1, 0), max(0.0, H * f_par), 1.0, aci=0.45, n=9, adim=0.24)
        S.add(SPH, TRS((xs + 0.0, y, 1.0), s=(0.16,) * 3), Mat(srgb((255, 120, 60)), 0.4, emi=(0.9, 0.25, 0.05)))
        S.particle((xs, y, 1.1), 0.9, (1.0, 0.45, 0.12, 0.5), kind=0, add=True)
    YB["cam"] = cam
    return ciz(S, cam, t)


def sh_h1(u, t):         # hicbir sey isiktan hizli gidemez: isik darbesi bosluk sutununda
    return yaris(t, kc(u, (-3.2, 1.2, 13.5), (-2.2, 1.6, 12.6), (0, 1.3, 0), fov=52), f_bos=(u * 0.62) % 1.0, tek=True, bos=True)


def sh_h2(u, t):
    return yaris(t, kc(u, (3.4, 3.2, 10.6), (2.8, 2.8, 11.4), (0, 1.3, 0), fov=52), f_bos=(u * 0.62 + 0.15) % 1.0, tek=True, bos=True)


def sh_w1(u, t):         # suya girince yavaslar: iki sutun
    return yaris(t, kc(u, (0.8, 1.9, 16.2), (0.4, 1.7, 15.4), (0, 1.45, 0), fov=54), f_bos=(u * 0.5) % 1.0, f_su=(u * 0.5) % 1.0 * 0.75)


def sh_w2(u, t):         # %75: bitis cizgisinde fark
    f = min(1.0, sm(u / max(0.5, Z["yuz"] - Z["hizi"] + 0.3)) * 0.96)
    return yaris(t, kc(u, (2.6, 1.4, 15.6), (1.4, 1.6, 15.0), (0, 1.45, 0), fov=54), f_bos=f, f_su=f * 0.75)


def sh_w0(u, t):
    return yaris(t, kc(u, (-4.4, 2.6, 14.0), (-3.6, 2.2, 14.6), (0, 1.4, 0), fov=54), f_bos=(0.1 + u * 0.4) % 1.0, f_su=((0.1 + u * 0.4) % 1.0) * 0.75)


def sh_w3(u, t):         # parcacik suda isigi gecer
    d = Z["ses"] - Z["yakit"]
    x = u / d
    return yaris(t, kc(u, (2.2, 1.0, 13.8), (1.2, 1.8, 13.0), (0, 1.4, 0), (0, 1.4, 0), fov=52, dur=d), f_su=0.32 + 0.40 * x, f_par=0.10 + 0.78 * x, tek=True)


# ------------------------------------------------------------------ ucak
def ucus(u, t, e0, e1, g0, g1=None, fov=46, k=0.0):
    S = Sahne()
    bulut.bulut_denizi(S, irtifa=11500.0, taban=5200.0, tepe=7200.0, kaplama=0.5, t=t, gunes=(0.35, 0.55, 0.6), parlaklik=0.62, ruzgar=(-330.0, 0, 0))
    S.sun_col = (1.9, 1.85, 1.75)
    S.exposure = 0.55
    S.ssao = 0.0
    S.parca_maskesiz = True
    P = np.array((0.0, 11500.0, 0.0))
    S.shadow_box = (tuple(P), 14.0)
    T = TRS((0, 11500.0 + 0.12 * math.sin(t * 1.3), 0), rx(0.05 * math.sin(t * 0.9)) @ rz(0.03))
    ce.jet(S, T, t)
    if k > 0:
        ce.sok(S, T, u, k)
    return ciz(S, kc(u, tuple(P + e0), tuple(P + e1), tuple(P + g0), None if g1 is None else tuple(P + g1), fov=fov, near=0.3, far=200000), t)


def sh_u1(u, t): return ucus(u, t, (20, 7.5, 24), (16, 6.5, 26), (0.8, 1.5, 0), fov=48)
def sh_u2(u, t): return ucus(u, t, (8, 11, 48), (3, 10, 50), (-1.5, 1.5, 0), fov=52, k=sm(u / 0.8))


# ------------------------------------------------------------------ su molekulleri ve parcacik
_RM = np.random.default_rng(21)
_ML = []
for _ in range(900):
    _p = _RM.uniform((-6.5, -9, -8), (6.5, 9, 1.0))
    if all(np.linalg.norm(_p - q[0]) > 1.75 for q in _ML):
        _ML.append((_p, _RM.uniform(0, 6.28, 3), _RM.uniform(0, 6.28, 3)))
    if len(_ML) > 120:
        break
YON = np.array(norm((0.30, 0.95, -0.06)))


def mol(u, t, e0, e1, g0, g1=None, fov=50, f=None, kon=1.0, dur=3.0, acik=0.85):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.006, 0.020, 0.045)
    S.bloom = 0.5
    S.shadow = False
    S.parca_maskesiz = True
    bas = np.array([-2.4, -8.5, 0.6])
    p = bas + YON * 17.5 * f
    for q, r0, fz in _ML:
        s = float(np.dot(q - bas, YON))
        dik = q - bas - YON * s
        m = np.linalg.norm(dik)
        if m < 0.9:
            continue
        gec = 17.5 * f - s - m * 0.9                     # dalga molekule ulasinca
        tit = math.exp(-max(gec, 0) / 3.2) * (1 if gec > 0 else 0) * math.exp(-m / 4.5)
        o = dik / m * 0.35 * tit * math.cos(gec * 3) + 0.06 * np.sin(t * 1.7 + fz)
        ce.molekul(S, q + o, ry(r0[0] + 0.3 * t * 0.5 + 1.2 * tit * math.sin(t * 25 + fz[0])) @ rx(r0[1]) @ rz(r0[2]), 0.82, 0.38 * tit)
    ce.iz_konisi(S, t, p, YON, 17.5 * f, kon, aci=acik, n=15, adim=0.62)
    S.add(SPH, TRS(tuple(p), s=(0.30,) * 3), Mat(srgb((255, 130, 60)), 0.4, emi=(0.9, 0.28, 0.06)))
    S.particle(tuple(p), 1.9, (1.0, 0.5, 0.15, 0.55), kind=0, add=True)
    S.light(tuple(p + np.array([0, -1.0, 1.2])), 7.0, (0.2, 0.5, 1.0), 1.4)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def sh_b1(u, t): return mol(u, t, (3.5, -1.0, 15.5), (2.5, 0.5, 14.5), (0, 0, 0), fov=54, f=0.10 + 0.80 * min(1, u / 3.6), dur=3.6)
def sh_m1(u, t): return mol(u, t, (-3.5, -3.6, 9.5), (-3.0, -2.6, 9.0), (-0.6, -1.6, 0), fov=52, f=0.14 + 0.42 * min(1, u / 2.6))
def sh_m2(u, t): return mol(u, t, (2.0, 7.0, 12.5), (3.0, 6.0, 14.0), (0.1, 0.4, 0), fov=52, f=0.50 + 0.34 * min(1, u / 1.9))


# ------------------------------------------------------------------ dalga boyu
DB = {}


def sh_d1(u, t):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.010, 0.012, 0.024)
    S.shadow = False
    S.bloom = 0.4
    for ad, y, boy, gen, c, e in (("k", 1.50, 4.2, 0.42, (220, 60, 46), (0.55, 0.08, 0.04)), ("m", 0.0, 1.7, 0.42, (50, 120, 240), (0.05, 0.26, 0.95)),
                                  ("v", -1.50, 1.15, 0.40, (140, 80, 235), (0.28, 0.10, 0.85))):
        ce.dalga(S, ad, boy, gen, TRS(((t * 1.6) % boy, y, 0)), Mat(srgb(c), 0.45, emi=e), r=0.075, uz=24)
    c = kc(u, (1.6, 0.6, 11.6), (0.9, 0.2, 10.9), (0, -0.35, 0), fov=52)
    DB["cam"] = c
    AT_toz(S, t)
    return ciz(S, c, t)


def AT_toz(S, t):
    import atom
    atom.dust(S, t, n=80, R=9, a=0.15)


# ------------------------------------------------------------------ 1934 laboratuvar, 1958 odul
def oda(sis=(0.012, 0.012, 0.016)):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = sis
    S.sky_zen, S.sky_hor, S.gnd = (0.10, 0.10, 0.12), (0.12, 0.11, 0.12), (0.05, 0.045, 0.04)
    S.sun_dir = norm((-0.5, 0.7, 0.5))
    S.sun_col = (0.55, 0.48, 0.40)
    S.shadow_box = ((0, 1, 0), 6.0)
    S.parca_maskesiz = True
    return S


AHSAP = Mat(srgb((92, 60, 38)), 0.75, pat="ahsap" if "ahsap" in __import__("gercekci").PAT else "beton", scale=0.8)


def sh_l1(u, t):
    S = oda()
    S.add(BOX, TRS((0, -0.1, 0), s=(12, 0.2, 5.0)), AHSAP)
    S.add(BOX, TRS((0, 3.0, -3.4), s=(16, 9, 0.2)), Mat(srgb((66, 70, 66)), 0.95, pat="beton", scale=0.5))
    ce.sise(S, TRS((0, 0, 0)), t, 0.9 + 0.05 * math.sin(t * 3))
    for i, (x, h, c) in enumerate(((2.0, 0.32, (110, 46, 40)), (2.05, 0.26, (48, 70, 92)), (1.95, 0.30, (120, 104, 70)))):      # kitaplar
        S.add(BOX, TRS((x, 0.17 + i * 0.30, -0.9), ry(0.15 * (i - 1)), (1.3, h * 0.9, 1.7)), Mat(srgb(c), 0.85))
    for x, r, h in ((-1.95, 0.28, 1.3), (-2.6, 0.36, 0.9)):                                                                     # deney tupleri / beher
        S.add(("ck_beh%.2f" % r, lambda r=r, h=h: m_lathe([(0, 0.0), (r, 0.0), (r, h), (r * 1.08, h + 0.04)], 48)), TRS((x, 0, -0.5)), Mat(srgb((180, 200, 210)), 0.15, alpha=0.25, cast=False))
    S.light((-3.2, 4.0, 3.0), 8.0, (1.0, 0.82, 0.6), 0.8)
    return ciz(S, kc(u, (1.8, 2.5, 8.2), (1.1, 2.1, 7.0), (0, 0.75, 0), fov=50), t)


def sh_n1(u, t):
    S = oda((0.014, 0.010, 0.016))
    S.add(BOX, TRS((0, -0.15, 0), s=(14, 0.3, 6)), Mat(srgb((56, 24, 34)), 0.95, pat="beton", scale=1.2))
    S.add(BOX, TRS((0, 3.0, -3.0), s=(16, 9, 0.2)), Mat(srgb((40, 34, 50)), 0.95, pat="beton", scale=0.5))
    S.add(BOX, TRS((0, 0.16, 0), s=(2.0, 0.32, 0.8)), AHSAP)
    ce.madalya(S, TRS((0, 1.82, 0), ry(-0.35 + 0.22 * u) @ rx(-0.10)))
    S.light((-2.5, 4.2, 3.6), 9.0, (1.0, 0.86, 0.62), 1.5)
    S.light((3.0, 1.0, 3.0), 6.0, (0.3, 0.5, 1.0), 0.6)
    return ciz(S, kc(u, (-1.6, 2.6, 9.6), (-0.9, 2.3, 8.6), (0, 1.75, 0), fov=48), t)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["isigin"] - 0.1, sh_f1), (Z["hic"] - 0.1, sh_h1), (Z["bos"] - 0.1, sh_h2), (Z["ama2"] - 0.1, sh_w1),
         (Z["amer"] - 0.1, sh_w0), (Z["hizi"] - 0.1, sh_w2), (Z["yakit"] - 0.1, sh_w3), (Z["ses"] - 0.1, sh_u1), (Z["arka"] - 0.1, sh_u2), (Z["burada"] - 0.1, sh_b1),
         (Z["parc"] - 0.1, sh_m1), (Z["ardinda"] - 0.1, sh_m2), (Z["bu"] - 0.1, sh_d1), (Z["goz"] - 0.1, sh_g1), (Z["bunu"] - 0.1, sh_l1),
         (Z["kesif"] - 0.1, sh_n1), (Z["yani"] - 0.1, sh_z1), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["isigin"] - 0.1, [("BU SU NEDEN", WHITE, 88, None), ("MAVİ PARLIYOR?", CYAN, 100, None), ("İÇİNDE LAMBA YOK", AMBER, 76, Z["ama"])])
    kutu(img, t, Z["isigin"], Z["hic"] - 0.1, [("IŞIĞIN KAYNAĞI:", WHITE, 72, None), ("YÜKLÜ PARÇACIKLAR", AMBER, 82, Z["firl"])])
    kutu(img, t, Z["hic"], Z["ama2"] - 0.1, [("IŞIKTAN HIZLISI YOK", WHITE, 76, None), ("BOŞLUKTA DOĞRU", CYAN, 80, Z["bos"])])
    kutu(img, t, Z["ama2"], Z["amer"] - 0.1, [("IŞIK SUDA", WHITE, 84, None), ("YAVAŞLAR", AMBER, 100, Z["girince"])])
    kutu(img, t, Z["amer"], Z["yakit"] - 0.1, [("DOE'YE GÖRE SUDA", CYAN, 64, None), ("NORMAL HIZIN %75'İ", AMBER, 82, Z["hizi"])])
    if "cam" in YB:
        k = win(t, Z["ama2"] + 0.1, Z["yakit"] - 0.2, 0.2)
        etiket(img, YB["cam"], (-1.35, -1.0, 0.95), "BOŞLUK", k, (200, 210, 225), 46)
        etiket(img, YB["cam"], (1.35, -1.0, 0.95), "SU", k, (120, 200, 255), 46)
    kutu(img, t, Z["yakit"], Z["ses"] - 0.1, [("SUDA PARÇACIK", WHITE, 78, None), ("IŞIĞI GEÇEBİLİR", AMBER, 88, Z["isigi"] - 0.4)])
    kutu(img, t, Z["ses"], Z["burada"] - 0.1, [("SES HIZINI AŞAN UÇAK", WHITE, 74, None), ("SES PATLAMASI", AMBER, 90, Z["arka"])])
    kutu(img, t, Z["burada"], Z["parc"] - 0.1, [("BURADA DA BENZERİ", WHITE, 78, None), ("AMA IŞIKLA", CYAN, 94, Z["burada"] + 1.6)])
    kutu(img, t, Z["parc"], Z["bu"] - 0.1, [("MOLEKÜLLERİ SARSAR", WHITE, 76, None), ("IŞIK DALGASI KALIR", CYAN, 80, Z["ardinda"])])
    kutu(img, t, Z["bu"], Z["goz"] - 0.1, [("KISA DALGA BOYU", CYAN, 86, None)])
    if "cam" in DB:
        k = win(t, Z["bu"] + 0.1, Z["goz"] - 0.15, 0.2)
        for y, s, c in ((0.80, "KIRMIZI: UZUN", (255, 150, 130)), (-0.72, "MAVİ: KISA", (130, 200, 255)), (-2.15, "MOR: DAHA KISA", (200, 165, 255))):
            etiket(img, DB["cam"], (0, y, 0), s, k, c, 44)
    kutu(img, t, Z["goz"], Z["bunu"] - 0.1, [("GÖZÜMÜZ", WHITE, 80, None), ("MAVİ YA DA MOR GÖRÜR", CYAN, 72, None)])
    kutu(img, t, Z["bunu"], Z["kesif"] - 0.1, [("1934", AMBER, 120, None), ("PAVEL ÇERENKOV", WHITE, 80, Z["cer"] - 0.4)])
    kutu(img, t, Z["kesif"], Z["yani"] - 0.1, [("1958", AMBER, 120, None), ("NOBEL FİZİK ÖDÜLÜ", WHITE, 78, None)])
    kutu(img, t, Z["yani"], END0, [("MAVİ IŞIK:", CYAN, 82, None), ("SUDA IŞIĞI GEÇENLERİN İZİ", WHITE, 62, Z["suda"])])


K.kur("render_cerenkov_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
