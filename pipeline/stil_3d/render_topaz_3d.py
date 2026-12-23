#!/usr/bin/env python3
"""Gercekci 3D Short: Mavi topaz reaktorde nasil renklenir? (mavi-topaz-reaktorde-nasil-renklenir.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-23 yerel Shorts gorevi (acilis kalibi: somut nesne + beklenmedik donusum + "ama").
Kaynak (2026-12-23 acildi ve okundu): ABD NRC, "Backgrounder on Irradiated Gemstones" (Mart 2024)
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-irradiated-gemstones
("Topaz is the most commonly treated stone. Typically orange, topaz becomes blue after it has been exposed."; "set aside, typically for a
couple of months, to allow any radioactivity to decay"; "the longer the stones are exposed ... the deeper ... the color"; "large blue topaz
stone (six carats) ... the dose during the first year could be 0.03 millirem"; "a porcelain crown or false teeth would give twice that dose").
Hesap: 6 karat = 6 x 0,2 g = 1,2 g. Tas, sepet, kap ve olcer bicimleri temsili; marka/logo yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_topaz_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz
import mucevher as MC
import render_cerenkov_3d as ck
import render_teknesyum_3d as tk

NAME = "mavi-topaz-reaktorde-nasil-renklenir"
K = Kisa(NAME,
         vurgu=["turuncu", "mavi", "topaz.", "yaygını.", "nötronlar", "derinleşir.", "radyoaktif", "hemen", "ay", "tehlikeli", "6", "0,03", "2", "reaktörden",
                "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Irradiated Gemstones bilgi notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), adi=zt("Adı"), amer=zt("Amerikan"), tas=zt("taşların"), reak=zt("Reaktörde"), isin=zt("Işınlama"), der=zt("derinleşir."),
         ama2=zt("Ama", 2), rad=zt("radyoaktif"), bu=zt("Bu", 2), sat=zt("satılmaz."), gen=zt("Genellikle"), son=zt("sonra"), peki=zt("Peki"), teh=zt("tehlikeli"),
         kur=zt("Kurul,"), kar=zt("karatlık"), izin=zt("İzin"), dz=zt("0,03"), por=zt("Porselen"), kat=zt("2"), yani=zt("Yani"), rk=zt("reaktörden"))
TUR2, MAV2 = (255, 158, 66), (110, 190, 255)
KADIFE = Mat(srgb((30, 34, 52)), 1.0, 0.0, pat="kagit", scale=6.0)
KADIFE2 = Mat(srgb((44, 48, 70)), 1.0, 0.0, pat="kagit", scale=6.0)
CELIK = Mat(srgb((150, 154, 160)), 0.5, 0.9, pat="fircali", scale=2.0)


def vitrin(sh=6.0, ton=1.0):
    """kuyumcu tezgahi: kadife zemin, arkada yumusak isikli ahsap/duvar."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.05, 0.06, 0.09)
    S.sun_dir, S.sun_col = norm((-0.4, 0.85, 0.5)), (1.5 * ton, 1.45 * ton, 1.4 * ton)
    S.sky_zen, S.sky_hor, S.gnd = (0.26, 0.29, 0.36), (0.32, 0.36, 0.44), (0.10, 0.10, 0.13)
    S.amb, S.env, S.exposure = 0.95, 0.8, 1.05
    S.shadow_box = ((0, 0, 0), sh)
    S.bloom, S.bloom_th = 0.32, 1.35
    S.parca_maskesiz = True
    S.ssao = 0.0
    S.add(BOX, TRS((0, -0.2, 0), s=(60, 0.4, 30)), Mat(srgb((88, 94, 112)), 1.0, 0.0, pat="kagit", scale=2.0))
    S.add(BOX, TRS((0, 9, -12), s=(70, 34, 0.4)), Mat(srgb((92, 104, 126)), 0.95))
    for k in range(-7, 8):                                   # arka vitrin: kucuk yuzuk kutulari, taslar
        for yy in (2.2, 7.1):
            c = ((58, 64, 92), (96, 74, 70), (52, 76, 96))[(k + int(yy)) % 3]
            S.add(BOX, TRS((k * 2.1 + 0.5 * (yy > 5), yy + 0.42, -10.3), s=(1.1, 0.84, 1.1)), Mat(srgb(c), 0.95, pat="kagit", scale=4.0))
            S.add(SPH, TRS((k * 2.1 + 0.5 * (yy > 5), yy + 1.02, -10.3), s=(0.26, 0.18, 0.26)), Mat((0.1, 0.1, 0.1), 0.3, emi=((0.10, 0.45, 0.95), (0.95, 0.75, 0.35), (0.8, 0.9, 1.0))[k % 3], cast=False))
    S.add(BOX, TRS((0, 2.1, -10.4), s=(60, 0.2, 2.4)), Mat(srgb((120, 124, 134)), 0.8))
    S.add(BOX, TRS((0, 7.0, -10.4), s=(60, 0.2, 2.4)), Mat(srgb((120, 124, 134)), 0.8))
    for x in (-6, 0, 6):
        S.light((x, 6.2, -8.8), 6.0, (1.0, 0.86, 0.66), 0.8)
    return S


def kaide(S, r=2.0, h=0.5):
    S.add(("tz_kaide", lambda: m_lathe([(0, 0), (r, 0), (r, h - 0.08), (r - 0.08, h), (0, h)], 80)), np.eye(4), KADIFE2)


def tas_sahne(u, t, e0, e1, g0, k, fov=42, ek=None, hiz=0.35, s=1.0, dur=3.0):
    S = vitrin()
    cam = kc(u, e0, e1, g0, fov=fov, dur=dur, ap=0.16)
    kaide(S, 2.6)
    MC.tas(S, TRS((0, 1.50, 0), rx(0.30) @ ry(t * hiz), s), cam.eye, MC.renk(k))
    if ek:
        ek(S, cam)
    return ciz(S, cam, t)


def sh_t1(u, t): return tas_sahne(u, t, (1.4, 3.6, 7.6), (1.0, 3.3, 6.9), (0, 1.95, 0), 0.0, 44)
def sh_t2(u, t): return tas_sahne(u, t, (-1.2, 3.4, 6.9), (-0.9, 3.3, 6.3), (0, 1.95, 0), 1.0, 44)


def sh_t3(u, t):                                             # adi topaz: tek tas, etiketli kucuk kutuda
    return tas_sahne(u, t, (3.3, 2.8, 5.9), (2.9, 2.7, 5.6), (0, 1.95, 0), 1.0, 44)


def sh_tepsi(u, t):
    S = vitrin(8.0)
    cam = kc(u, (2.4, 6.2, 8.4), (1.2, 5.6, 7.6), (0, 0.9, -0.4), fov=52, dur=4.0)
    S.add(BOX, TRS((0, 0.12, 0), s=(7.6, 0.24, 6.4)), KADIFE)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 3.85, 0.25, 0), s=(0.14, 0.5, 6.6)), CELIK)
        S.add(BOX, TRS((0, 0.25, sx * 3.25), s=(7.8, 0.5, 0.14)), CELIK)
    for i in range(4):
        for j in range(3):
            x, z = (i - 1.5) * 1.75, (j - 1) * 1.85
            S.add(("tz_yuva", lambda: m_torus(0.62, 0.10, 40, 10)), TRS((x, 0.26, z)), KADIFE2)
            MC.tas(S, TRS((x, 0.66, z), ry(0.5 * i + 0.8 * j + 0.12 * t), 0.52), cam.eye, MC.renk(0.78 + 0.22 * ((i * 5 + j * 3) % 7) / 6))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- reaktor havuzu ve notronlar
def _sepet(S, y, eye, k):
    """tel sepet icinde taslar, havuza iner."""
    for a in range(10):
        q = a * math.pi / 5
        S.add(CYL, TRS((0.42 * math.cos(q), y + 0.30, 1.05 + 0.42 * math.sin(q)), s=(0.014, 0.62, 0.014)), CELIK)
    for yy in (0.0, 0.30, 0.60):
        S.add(("tz_sep", lambda: m_torus(0.42, 0.018, 48, 8)), TRS((0, y + yy, 1.05)), CELIK)
    S.add(CYL, TRS((0, y, 1.05), s=(0.42, 0.03, 0.42)), CELIK)
    S.add(CYL, TRS((0, y + 3.6, 1.05), s=(0.02, 6.0, 0.02)), CELIK)
    for i, (x, z) in enumerate(((0.0, 0.16), (-0.19, -0.04), (0.19, -0.06))):
        MC.tas(S, TRS((x, y + 0.20, 1.05 + z), rx(0.5) @ ry(i * 1.1), 0.145), eye, MC.renk(k), 1.2)


def sh_h1(u, t):
    y = 3.3 - 0.95 * sm(clamp01(u / 1.2))
    e0, e1 = (1.5, 3.9, 3.0), (1.1, 3.4, 2.95)
    eye = kc(u, e0, e1, (0, 2.95, 1.0), fov=62).eye
    return ck.hav(u, t, e0, e1, (0, 2.95, 1.0), fov=62, k=1.6, ek=lambda S: _sepet(S, y, eye, 0.0))


def notronlar(S, t, yogun=1.0):
    """her yonden gelen notron toplari tasa carpar."""
    m = Mat(srgb((178, 192, 214)), 0.4, 0.1, emi=(0.10, 0.13, 0.18))
    for i in range(int(16 * yogun)):
        f = (t * 0.85 + i * 0.618) % 1.0
        a, b = i * 2.399, math.asin(((i * 0.37) % 1.0) * 1.5 - 0.6)
        d = np.array([math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)])
        c = np.array([0, 1.75, 0])
        if f < 0.72:
            p = c + d * (4.6 - (4.6 - 0.85) * f / 0.72)
            S.add(SPH, TRS(tuple(p), s=0.095), m)
            for j in range(1, 7):
                S.particle(tuple(p + d * 0.11 * j), 0.12 * (1 - j / 8), (0.5, 0.75, 1.0, 0.5 * (1 - j / 7)), add=True)
        else:
            q = (f - 0.72) / 0.28
            S.particle(tuple(c + d * 0.95), 0.9 * (0.4 + q), (0.55, 0.85, 1.0, 0.75 * (1 - q)), add=True)


def isin_sahne(u, t, e0, e1, k, fov=46):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.012, 0.034, 0.080)
    S.bloom, S.bloom_th = 0.40, 1.2
    S.parca_maskesiz = True
    S.shadow = False
    S.sun_dir, S.sun_col = norm((-0.4, 0.8, 0.5)), (1.3, 1.45, 1.7)
    cam = kc(u, e0, e1, (0, 1.95, 0), fov=fov)
    MC.tas(S, TRS((0, 1.75, 0), rx(0.30) @ ry(0.4 + t * 0.30), 1.0), cam.eye, MC.renk(k), 1.1)
    notronlar(S, t)
    for y, s, a in ((-2.0, 9.0, 0.16), (-3.0, 14.0, 0.10)):
        S.particle((0, y, -4), s, (0.05, 0.35, 1.0, a), add=True)
    return ciz(S, cam, t)


def renk_k(t): return sm(clamp01((t - Z["isin"] + 0.1) / (Z["der"] + 0.5 - Z["isin"])))


def sh_n1(u, t): return isin_sahne(u, t, (1.0, 3.2, 7.2), (0.7, 3.0, 6.4), 0.0)
def sh_n2(u, t): return isin_sahne(u, t, (-1.4, 3.0, 6.2), (-1.0, 2.8, 5.6), renk_k(t))


# ----------------------------------------------------------------- kristal kafes: eser elementler
_KR = np.random.default_rng(6)
_KAF = [(i, j, k) for i in range(-4, 5) for j in range(-5, 6) for k in range(0, 3)]
_ESER = [(-2, 1, 2), (1, 3, 2), (2, -1, 2), (-1, -3, 2), (3, 2, 1), (0, 0, 2)]


def sh_k1(u, t):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.018, 0.034, 0.070)
    S.bloom, S.bloom_th = 0.40, 1.2
    S.parca_maskesiz = True
    S.shadow = False
    S.sun_dir, S.sun_col = norm((-0.4, 0.7, 0.7)), (1.6, 1.7, 1.9)
    R = ry(0.35 + 0.10 * u) @ rx(0.18)
    A = [Mat(srgb(c), 0.45, 0.05, emi=tuple(0.05 * q for q in srgb(c))) for c in ((92, 150, 214), (150, 178, 204), (70, 110, 176))]
    bag = Mat(srgb((86, 108, 142)), 0.6, 0.1)
    es = set(_ESER)
    yan = fade(t, Z["rad"] - 0.35, Z["rad"] + 0.15)
    for (i, j, k) in _KAF:
        p = R @ (np.array([i, j, k], float) * 1.30)
        if (i, j, k) in es:
            nb = 1 + 0.10 * math.sin(t * 6 + i)
            S.add(SPH, TRS(tuple(p), s=0.44), Mat(srgb((236, 150, 52)), 0.45, emi=(0.22 + 0.42 * yan, 0.09 + 0.15 * yan, 0.01)))
            S.particle(tuple(p), 2.2 * nb, (1.0, 0.55, 0.15, 0.45 * yan), add=True)
            if yan > 0.1:                                    # yayilan isinlar
                for q in range(3):
                    f = (t * 0.7 + q / 3 + i * 0.21) % 1.0
                    a = q * 2.1 + i + j
                    d = R @ np.array([math.cos(a), math.sin(a), 0.7])
                    for w in range(6):
                        S.particle(tuple(p + d * (0.5 + 4.0 * f - 0.13 * w)), 0.20 * (1 - w / 8), (1.0, 0.80, 0.35, 0.8 * yan * (1 - f) * (1 - w / 6)), add=True)
        else:
            S.add(SPH, TRS(tuple(p), s=0.30), A[(i + 2 * j + 3 * k) % 3])
        for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            q = (i + d[0], j + d[1], k + d[2])
            if q[0] < 5 and q[1] < 6 and q[2] < 3:
                S.add(CYL_LO, align(p, R @ (np.array(q, float) * 1.30), 0.055), bag)
    return ciz(S, kc(u, (0.6, 0.8, 15.0), (-0.6, 0.4, 12.6), (0, 0.4, 0), fov=48), t)


# ----------------------------------------------------------------- bekletme rafi ve olcum
def sh_raf(u, t):
    """kursun kaplarda bekleyen taslar; arkada takvim yapraklari duser."""
    S = tk.tezgah(((0, 1.6, 0), 7.0))
    cam = kc(u, (2.8, 3.2, 9.4), (1.6, 2.8, 8.2), (0, 1.75, 0), fov=48, dur=3.5)
    for j, y in enumerate((0.0, 2.35)):
        if j:
            S.add(BOX, TRS((0, y - 0.08, -0.4), s=(8.6, 0.16, 2.6)), doz.AYAK)
            for x in (-4.2, 4.2):
                S.add(BOX, TRS((x, y / 2, -0.4), s=(0.16, y, 2.4)), doz.AYAK)
        for i in range(3):
            x = (i - 1) * 2.35
            T = TRS((x, y, -0.4))
            S.add(("tk_kap", lambda: m_lathe([(0.0, 0.0), (0.86, 0.0), (0.90, 0.05), (0.90, 1.35), (0.86, 1.40), (0.60, 1.40), (0.58, 1.34), (0.58, 0.2), (0.0, 0.2)], 72)), T, tk.KURSUN)
            if (i, j) != (1, 0):
                S.add(("tz_kpk", lambda: m_lathe([(0.0, 0.0), (0.92, 0.0), (0.92, 0.16), (0.2, 0.20), (0.16, 0.38), (0.0, 0.40)], 64)), T @ TRS((0, 1.40, 0)), tk.KURSUN)
            else:
                MC.tas(S, T @ TRS((0, 1.72, 0), rx(0.3) @ ry(0.3 * t), 0.46), cam.eye, MC.renk(1.0))
            S.add(BOX, T @ TRS((0, 0.72, 0.91), s=(0.72, 0.42, 0.02)), Mat(srgb((214, 206, 180)), 0.95))
    return ciz(S, cam, t)


def sh_olc(u, t):
    """olcum: prob tasin ustunden gecer, ibre dusuk kalir."""
    S = Sahne()
    doz.lab_ortam(S, ((0, 1.0, 0), 1.6))
    S.ssao = 0.0
    S.sun_col, S.exposure = (1.5, 1.5, 1.55), 1.20
    doz.lab(S)
    cam = kc(u, (0.42, 1.44, 1.15), (0.30, 1.38, 1.05), (-0.09, 1.06, 0.02), fov=46, near=0.02)
    doz.dedektor(S, TRS((0.13, 0.905, -0.04), ry(-0.15)), 0.10 + 0.04 * math.sin(t * 9))
    S.add(CYL, TRS((-0.27, 0.915, 0.12), s=(0.085, 0.02, 0.085)), KADIFE)
    MC.tas(S, TRS((-0.27, 0.958, 0.12), rx(0.35) @ ry(0.25 * t), 0.042), cam.eye, MC.renk(1.0))
    S.light((-0.3, 1.5, 0.5), 1.6, (0.9, 0.95, 1.0), 0.6)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- yuzuk
def yuzuk_sahne(u, t, e0, e1, g0, fov=44, hiz=0.35, dur=3.0):
    S = vitrin()
    cam = kc(u, e0, e1, g0, fov=fov, dur=dur, ap=0.16)
    S.add(("tz_minder", lambda: m_lathe([(0, 0), (1.9, 0), (2.05, 0.18), (1.9, 0.42), (0, 0.46)], 80)), np.eye(4), KADIFE2)
    MC.yuzuk(S, TRS((0, 1.50, 0), ry(0.5 + t * hiz)), cam.eye, MC.renk(1.0))
    return ciz(S, cam, t)


def sh_y1(u, t): return yuzuk_sahne(u, t, (2.4, 3.8, 8.2), (1.8, 3.5, 7.4), (0, 2.75, 0))
def sh_y2(u, t): return yuzuk_sahne(u, t, (-2.2, 4.6, 6.2), (-1.8, 4.4, 5.7), (0, 2.90, 0))
def sh_son(u, t): return yuzuk_sahne(u, t, (2.0, 3.9, 9.0), (1.4, 3.6, 8.4), (0, 2.72, 0), dur=4.5)


def sh_kar(u, t):
    """6 karatlik tas hassas terazide."""
    S = vitrin()
    cam = kc(u, (2.0, 3.0, 6.6), (1.4, 2.7, 5.8), (0, 1.60, 0), fov=46, ap=0.14)
    S.add(BOX, TRS((0, 0.42, 0), s=(3.4, 0.84, 2.6)), Mat(srgb((196, 200, 206)), 0.6, 0.05))
    S.add(BOX, TRS((0, 0.44, 1.31), s=(1.9, 0.46, 0.02)), Mat((0.02, 0.05, 0.06), 0.5, emi=(0.02, 0.12, 0.14)))
    S.add(CYL, TRS((0, 0.92, 0), s=(0.3, 0.2, 0.3)), CELIK)
    S.add(("tz_kefe", lambda: m_lathe([(0, 0), (1.05, 0.0), (1.15, 0.10), (1.10, 0.12), (1.0, 0.04), (0, 0.04)], 72)), TRS((0, 1.02, 0)), CELIK)
    MC.tas(S, TRS((0, 1.85, 0), rx(0.25) @ ry(0.3 * t), 0.80), cam.eye, MC.renk(1.0))
    img = ciz(S, cam, t)
    if not NOTXT:
        x, y = proj(cam, (0, 0.44, 1.33))
        label(img, "1,2 g", int(x), int(y), fade(t, Z["kar"], Z["kar"] + 0.3), 58, (120, 240, 230), F_XB)
    return img


# ----------------------------------------------------------------- doz karsilastirmasi: iki isikli sutun
def sutunlar(u, t, e0, e1, g0, k1, k2, fov=48):
    S = vitrin(9.0)
    cam = kc(u, e0, e1, g0, fov=fov, dur=3.5)
    B0 = 1.25                                                # 0,03 -> 1,25 birim; 0,07 -> 2,92 birim
    for x, h, col, kk in ((-1.45, B0, (0.10, 0.42, 1.0), k1), (1.45, B0 * 0.07 / 0.03, (1.0, 0.52, 0.12), k2)):
        S.add(CYL, TRS((x, 0.10, 0), s=(1.0, 0.2, 1.0)), CELIK)
        hh = max(0.02, h * sm(kk))
        S.add(CYL, TRS((x, 0.2 + hh / 2, 0), s=(0.72, hh, 0.72)), Mat(tuple(0.35 * c for c in col), 0.55, 0.0, emi=tuple(0.55 * c for c in col)))
        S.add(("tz_hlk", lambda: m_torus(0.74, 0.03, 56, 8)), TRS((x, 0.2 + hh, 0)), CELIK)
        if x < 0:
            MC.tas(S, TRS((x, 0.2 + hh + 0.62, 0), rx(0.3) @ ry(0.35 * t), 0.58), cam.eye, MC.renk(1.0))
        elif kk > 0.01:
            MC.dis(S, TRS((x, 0.2 + hh + 0.60, 0), ry(0.4 + 0.25 * t), 0.80 * sm(clamp01(kk * 3))))
    img = ciz(S, cam, t)
    if not NOTXT:
        for x, txt, kk, c in ((-1.45, "0,03", k1, MAV2), (1.45, "0,07", k2, TUR2)):
            X, Y = proj(cam, (x, 0.10, 1.05))
            label(img, txt, int(X), int(Y) + 44, clamp01(kk * 2 - 0.6), 62, c, F_XB)
    return img


def sh_c1(u, t): return sutunlar(u, t, (0.8, 3.6, 11.6), (0.5, 3.6, 11.4), (0, 2.95, 0), clamp01((t - Z["izin"]) / 1.4), 0.0)
def sh_c1b(u, t): return sutunlar(u, t, (-2.6, 3.0, 7.4), (-2.3, 2.9, 7.0), (-1.2, 2.15, 0), 1.0, 0.0)
def sh_c2(u, t): return sutunlar(u, t, (-0.8, 3.5, 11.4), (-0.4, 3.6, 11.4), (0, 2.95, 0), 1.0, clamp01((t - Z["por"] + 0.1) / 1.4))


SHOTS = [(-1.0, sh_t1), (Z["ama"] - 0.1, sh_t2), (Z["adi"] - 0.1, sh_t3), (Z["amer"] - 0.1, sh_tepsi), (Z["tas"] - 0.6, sh_y2), (Z["reak"] - 0.1, sh_h1),
         (Z["reak"] + 1.0, sh_n1), (Z["isin"] - 0.1, sh_n2), (Z["ama2"] - 0.1, sh_k1), (Z["bu"] - 0.1, sh_raf), (Z["son"] - 0.1, sh_olc),
         (Z["peki"] - 0.1, sh_y1), (Z["kur"] - 0.1, sh_kar), (Z["izin"] - 0.1, sh_c1), (Z["dz"] - 0.7, sh_c1b), (Z["por"] - 0.1, sh_c2), (Z["yani"] - 0.1, sh_y2), (Z["rk"] - 0.1, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("REAKTÖRE", WHITE, 84, None), ("TURUNCU GİRDİ", TUR2, 104, None)])
    kutu(img, t, Z["ama"], Z["adi"] - 0.1, [("AMA", WHITE, 84, None), ("MAVİ ÇIKTI", MAV2, 124, None)])
    kutu(img, t, Z["adi"], Z["amer"] - 0.1, [("ADI", WHITE, 74, None), ("TOPAZ", MAV2, 132, None)])
    kutu(img, t, Z["amer"], Z["reak"] - 0.1, [("NRC'YE GÖRE", CYAN, 66, None), ("EN YAYGIN", WHITE, 92, Z["amer"] + 1.6), ("IŞINLANMIŞ TAŞ", WHITE, 84, Z["amer"] + 2.0)])
    kutu(img, t, Z["reak"], Z["isin"] - 0.1, [("REAKTÖRDE", WHITE, 82, None), ("NÖTRON YAĞMURU", CYAN, 90, Z["reak"] + 0.5)])
    kutu(img, t, Z["isin"], Z["ama2"] - 0.1, [("SÜRE UZADIKÇA", WHITE, 84, None), ("RENK DERİNLEŞİR", MAV2, 88, Z["der"] - 0.4)])
    kutu(img, t, Z["ama2"], Z["bu"] - 0.1, [("ESER ELEMENTLER", WHITE, 80, None), ("RADYOAKTİF OLABİLİR", TUR2, 74, Z["rad"] - 0.1)])
    kutu(img, t, Z["bu"], Z["son"] - 0.1, [("HEMEN SATILMAZ", WHITE, 84, None), ("BİRKAÇ AY BEKLER", AMBER, 86, Z["gen"])])
    kutu(img, t, Z["son"], Z["peki"] - 0.1, [("SONRA", WHITE, 80, None), ("ÖLÇÜLÜR", AMBER, 120, None)])
    kutu(img, t, Z["peki"], Z["kur"] - 0.1, [("TAKMAK", WHITE, 88, None), ("TEHLİKELİ Mİ?", AMBER, 104, Z["teh"] - 0.1)])
    kutu(img, t, Z["kur"], Z["izin"] - 0.1, [("NRC'NİN HESABI", CYAN, 70, None), ("6 KARATLIK TOPAZ", WHITE, 86, Z["kar"] - 0.2)])
    kutu(img, t, Z["izin"], Z["por"] - 0.1, [("EN YÜKSEK DÜZEYDE, 1 YIL", WHITE, 60, None), ("0,03 MİLİREM", AMBER, 110, Z["dz"])])
    kutu(img, t, Z["por"], Z["yani"] - 0.1, [("PORSELEN DİŞ", WHITE, 88, None), ("2 KATINI VERİR", TUR2, 96, Z["kat"])])
    kutu(img, t, Z["yani"], END0, [("BU MAVİ TAŞ", MAV2, 92, None), ("REAKTÖRDEN GEÇMİŞ OLABİLİR", WHITE, 56, Z["rk"] - 0.1)])


K.kur("render_topaz_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
