#!/usr/bin/env python3
"""Gercekci 3D Short: Mit mi, gercek mi? Reaktorun suyu asla kaynamaz. (reaktorun-suyu-asla-kaynamaz-mi.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-02 gunluk Shorts gorevi (Bolum 10: Reaktor turleri). Haftalik ders: hukum
("Yani bu bir mit.") kapanistan hemen once.

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktorun-suyu-asla-kaynamaz-mi.words.json (kapanis V1 kaydindan eklendi; +-0,1 sn).
Kaynak: ABD NRC, Reactor Concepts Manual, bolum 1 "Nuclear Power for Electrical Generation":
- "Inside the reactor vessel, a steam/water mixture is produced when very pure water (reactor coolant) moves upward
  through the core absorbing heat. ... The steam/water mixture leaves the top of the core and enters two stages of
  moisture separation, where water droplets are removed before the steam is allowed to enter the steam line. The steam
  line, in turn, directs the steam to the main turbine, causing it to turn the turbine and the attached electrical
  generator. The unused steam is exhausted to the condenser where it is condensed into water. The resulting water
  (condensate) is pumped out of the condenser with a series of pumps and back to the reactor vessel."
- "Boiling water reactors comprise about one-third of the power reactors in the United States."
- "The pressurized water reactor (PWR) differs from the boiling water reactor in that steam is produced in the steam
  generator rather than in the reactor vessel. ... Pressurized water reactors make up about two-thirds".
Gorsel: koruma kabi ici PWR kabi + basinclandirici (render_basinc_kaynama_3d), yeni kesitli kaynar su reaktoru kabi
(cekirdekte yukselen buhar kabarciklari, ustte iki kademe nem ayirici borulari ve kurutucu, buhar hatti), su alti
kaynayan demet, turbin salonu (turbin govdesi, donen kaplin, jenerator, yogusturucu, pompa).
Kullanim: WORK=/tmp/bw KALITE=2 FPS=60 python3 render_kaynar_su_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_bariyer_3d as bk
import render_basinc_kaynama_3d as rb
import santral
from altyazi_kelime import Altyazi

NAME = "reaktorun-suyu-asla-kaynamaz-mi"
TOTAL = float(os.environ.get("TOTAL_SN", "48.2"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(reaktorun=zt("Reaktörün"), amerika=zt("Amerika'daki"), onlarda=zt("Onlarda"), buhar1=zt("Buhar"),
         ama=zt("ama"), amerikan=zt("Amerikan"), cekirdegin=zt("çekirdeğin"), kaynar=zt("kaynar"),
         reaktor=zt("Reaktör"), bu=zt("Bu"), nem=zt("nem"), su_d=zt("damlacıkları"), buhar3=zt("Buhar", 4),
         jenerator=zt("jeneratörü"), sonra=zt("Sonra"), pompalarla=zt("pompalarla"), yani=zt("Yani"), mit=zt("mit", 2),
         kaynar2=zt("Kaynar", 2), devami=zt("Devamı") - 0.03, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15

VURGU = ["", "", "kaynamaz", "basınçlı", "sıvı", ("üretecinde", "üçte"), "kaynar", "karışımı", "ayırıcılardan", "ayrılır",
         "türbine", "pompalarla", "mit", "kaynatır", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na", ("Amerika'daki",): "ABD'deki"}, son=END0)

# ----------------------------------------------------------------- kesitli kaynar su reaktoru kabi (koruma kabi ici)
KR = 2.6                      # kab dis yaricapi
KH0, KH1 = 0.0, 18.0          # govde
C_Y0, C_Y1 = 1.4, 5.2         # cekirdek
SEP_Y0, SEP_Y1 = 7.2, 10.6    # 1. kademe: ayirici borulari
DRY_Y0, DRY_Y1 = 12.0, 14.2   # 2. kademe: kurutucu
W_LVL = 11.2                  # su seviyesi (ayiricilarin ust ucunun ustunde)
A0, A1 = rb.A0, rb.A1
KCELIK = yakit.REAKTOR_CELIK.but(rough=0.72)
KIC = Mat(srgb((150, 146, 140)), 0.62, 0.85, pat="fircali", scale=0.6)
SU = Mat(srgb((18, 70, 110)), 0.5, 0.0, pat="su", scale=2.0, alpha=0.4)
SU_YUZ = Mat(srgb((40, 110, 150)), 0.6, 0.0, pat="su", scale=1.5, alpha=0.65)


def bwr_kab(S, t, kaynama=1.0, ayirici=1.0, buhar_k=1.0, damla=0.0, kesit=1.0):
    T0 = np.eye(4)
    Ri = KR - 0.18
    L = KH1 - KH0
    if kesit > 0:
        S.add(("bwr_govde", lambda: yakit.m_arc_tube(KR, Ri, A0, A1, 72)), TRS((0, (KH0 + KH1) / 2, 0), s=(1, L, 1)), KCELIK)
        S.add(("bwr_ust", lambda: rb.m_lathe_arc(rb._bas(KR, True), A0, A1)), TRS((0, KH1, 0), s=(1, 0.7, 1)), KCELIK)
        S.add(("bwr_ust_i", lambda: rb.m_lathe_arc(rb._bas(Ri, True), A0, A1, flip=True)), TRS((0, KH1, 0), s=(1, 0.7, 1)), KIC)
        S.add(("bwr_alt", lambda: rb.m_lathe_arc(rb._bas(KR, False), A0, A1)), TRS((0, KH0, 0), s=(1, 0.8, 1)), KCELIK)
        S.add(("bwr_alt_i", lambda: rb.m_lathe_arc(rb._bas(Ri, False), A0, A1, flip=True)), TRS((0, KH0, 0), s=(1, 0.8, 1)), KIC)
        lv = W_LVL + 0.05 * math.sin(t * 2.3)
        S.add(("bwr_su", lambda: rb.m_lathe_arc([(Ri - 0.03, -0.5), (Ri - 0.03, 0.5)], A0, A1, 48, flip=True)),
              TRS((0, (KH0 + lv) / 2, 0), s=(1, lv - KH0, 1)), SU)
        S.add(("bwr_suyuz", lambda: rb.m_lathe_arc([(0.0, 0.0), (Ri - 0.03, 0.0)], A0, A1, 48)), TRS((0, lv, 0)), SU_YUZ)
        # cekirdek kalkani (shroud) ve cekirdek: demet ustleri
        S.add(("bwr_shroud", lambda: yakit.m_arc_tube(2.0, 1.94, A0, A1, 64)), TRS((0, (C_Y0 + SEP_Y0) / 2, 0), s=(1, SEP_Y0 - C_Y0, 1)), KIC)
        pos = yakit.core_positions(0.24)
        for (x, z) in pos:
            if x * x + z * z < 1.85 ** 2:
                S.add(BOX, TRS((x, (C_Y0 + C_Y1) / 2, z), s=(0.21, C_Y1 - C_Y0, 0.21)),
                      yakit.ZIRK.but(pat="kafes", scale=1 / 0.026, rough=0.55))
        # 1. kademe: ayirici borulari (dik borular dizisi), 2. kademe: kurutucu (oluklu kutu)
        S.add(CYL, TRS((0, SEP_Y0 - 0.2, 0), s=(1.95, 0.4, 1.95)), KIC)
        for i in range(-4, 5):
            for j in range(-4, 5):
                x, z = i * 0.4, j * 0.4
                if x * x + z * z < 1.75 ** 2:
                    S.add(CYL_LO, TRS((x, (SEP_Y0 + SEP_Y1) / 2, z), s=(0.12, SEP_Y1 - SEP_Y0, 0.12)), KIC)
                    S.add(CYL_LO, TRS((x, SEP_Y1 + 0.2, z), s=(0.16, 0.4, 0.16)), KIC)
        for k in range(-3, 4):
            S.add(BOX, TRS((k * 0.5, (DRY_Y0 + DRY_Y1) / 2, 0), s=(0.12, DRY_Y1 - DRY_Y0, 3.2 - abs(k) * 0.25)),
                  KIC.but(pat="kafes", scale=6.0))
        # kaynama: cekirdekte ve ustunde yukselen kabarciklar
        if kaynama > 0:
            rng = np.random.default_rng(3)
            for k in range(260):
                x, z = rng.uniform(-1.7, 1.7), rng.uniform(-0.2, 1.7)
                if x * x + z * z > 1.8 ** 2:
                    continue
                f = (t * rng.uniform(0.35, 0.6) + rng.uniform()) % 1.0
                y = C_Y0 + 1.0 + f * (SEP_Y0 - C_Y0 - 0.6)
                S.particle((x, y, z), 0.03 + 0.04 * f, (0.85, 0.93, 1.0, 0.4 * kaynama * math.sin(f * math.pi)), kind=2)
        # ust boslukta buhar, ayiricilardan inen damlacıklar
        if buhar_k > 0:
            rng = np.random.default_rng(13)
            for k in range(60):
                a = rng.uniform(0, 6.283)
                rr = rng.uniform(0, Ri - 0.3)
                yy = rng.uniform(lv + 0.3, KH1 + 1.2)
                a += t * 0.2
                S.particle((rr * math.cos(a), yy + 0.2 * math.sin(t + k), rr * math.sin(a)), 1.1,
                           (0.86, 0.88, 0.9, 0.09 * buhar_k), kind=1, seed=k * 1.3)
        if damla > 0:
            rng = np.random.default_rng(23)
            for k in range(150):
                x, z = rng.uniform(-1.6, 1.6), rng.uniform(-0.3, 1.6)
                f = (t * rng.uniform(0.7, 1.1) + rng.uniform()) % 1.0
                y = DRY_Y1 + 0.3 - f * (DRY_Y1 + 0.3 - lv)
                S.particle((x, y, z), 0.03, (0.6, 0.8, 1.0, 0.85 * damla), kind=0)
        S.light((0, 4.0, 1.6), 6.0, (0.6, 0.85, 1.0), 1.2)
        S.light((0, 12.5, 1.6), 6.0, (0.95, 0.97, 1.0), 1.0)
        S.light((0, 3.0, 0.4), 3.0, (1.0, 0.6, 0.3), 0.6)
    # buhar hatlari (ust govdeden disari), besleme suyu nozulu
    for s in (-1, 1):
        a = math.pi / 2 + s * 1.0
        d = np.array([math.cos(a), 0, math.sin(a)])
        S.add(CYL, TRS(tuple(d * (KR + 1.6) + (0, 14.8, 0)), ry(-a) @ rz(math.pi / 2), (0.32, 3.2, 0.32)), bk.BORU)
    S.add(BOX, TRS((0, -3.0, 0), s=(60, 0.1, 60)), ZEMIN_MAT)


def bwr_sahne(t, cam, **kw):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.5, 0.65, 0.55))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env = 0.32, 0.25
    S.exposure = kw.pop("poz", 0.8)
    S.shadow_box = ((0, 8, 0), 14.0)
    bwr_kab(S, t, **kw)
    kontrol.kalkan(S, np.eye(4), cut=1.0, ri=3.4, ro=5.0, h=16.0, y0=-3.0)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        S.add(BOX, TRS((math.cos(a) * 22, 15, math.sin(a) * 22), ry(-a + math.pi / 2), (24, 40, 0.8)),
              Mat(srgb((96, 98, 100)), 0.92, 0.0, pat="beton", scale=0.3))
    for k in range(8):
        a = k * math.pi / 4
        p = (math.cos(a) * 12, 24, math.sin(a) * 12)
        S.add(SPH, TRS(p, s=0.25), Mat((0.9, 0.9, 0.85), 0.5, emi=(3.0, 2.9, 2.6)))
        S.light(p, 18.0, (1.0, 0.97, 0.9), 0.75)
    return ciz(S, cam, t)


import kontrol  # noqa  (kalkan)


def kaynayan_demet(t, cam):
    """su alti demet: cubuk yuzeylerinden kopup yukselen buhar kabarciklari (kaynama)."""
    S = Sahne()
    rk.ortam_su(S, dens=0.9, caus=0.45, cscale=14)
    S.shadow = False
    yakit.assembly(S, np.eye(4))
    P = yakit.ASSY + 0.002
    for (x, z) in [(-P, 0), (0, -P), (-P, -P), (P, -P), (P, 0)]:
        kc.komsu(S, TRS((x, 0, z)))
    rng = np.random.default_rng(8)
    off = -8 * yakit.PITCH
    for k in range(320):
        i, j = rng.integers(0, 17), rng.integers(0, 17)
        x = off + i * yakit.PITCH + yakit.PITCH / 2
        z = off + j * yakit.PITCH + yakit.PITCH / 2
        f = (t * rng.uniform(0.25, 0.45) + rng.uniform()) % 1.0
        y = 3.3 + f * 0.9
        S.particle((x, y, z), 0.0018 + 0.0035 * f, (0.85, 0.93, 1.0, 0.7 * math.sin(f * math.pi)), kind=2)
    S.light((0.4, 4.4, 0.7), 1.2, (0.6, 0.9, 1.0), 3.0)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- turbin salonu
BOYA_T = Mat(srgb((70, 98, 120)), 0.55, 0.2, pat="boya", scale=0.4)
BOYA_J = Mat(srgb((150, 140, 110)), 0.55, 0.2, pat="boya", scale=0.4)


def turbin_sahne(t, cam, buhar_k=1.0, yogus=0.0):
    """buhar hatti -> turbin govdesi -> donen kaplin -> jenerator; altta yogusturucu ve pompa."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.025, 0.032)
    S.sky_zen, S.sky_hor, S.gnd = (0.3, 0.32, 0.36), (0.36, 0.38, 0.42), (0.1, 0.1, 0.11)
    S.sun_dir = norm((-0.3, 0.8, 0.5))
    S.sun_col = (1.4, 1.4, 1.45)
    S.amb, S.env = 0.5, 0.6
    S.exposure = 0.8
    S.shadow_box = ((0, 3, 0), 16.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(80, 0.1, 40)), ZEMIN_MAT)
    S.add(BOX, TRS((0, 0.6, 0), s=(30, 1.2, 6)), Mat(srgb((120, 118, 112)), 0.92, 0.0, pat="beton", scale=0.3))
    # turbin: govde (kesik konik kaplama), yatak kutulari
    for i, (x, r, l) in enumerate([(-9.0, 2.0, 5.0), (-3.6, 2.6, 5.0)]):
        S.add(("turb_%d" % i, lambda r=r: m_lathe([(r * 0.7, -0.5), (r, -0.2), (r, 0.2), (r * 0.7, 0.5)], 64, cap0=True, cap1=True)),
              TRS((x, 1.2 + r * 0.6, 0), rz(math.pi / 2), (1, l, 1)), BOYA_T)
        S.add(BOX, TRS((x, 1.2 + r * 0.3, 0), s=(l * 0.9, r * 0.6, r * 1.6)), BOYA_T)
    for x in (-12, -6.3, -0.8, 1.6, 9.4):
        S.add(BOX, TRS((x, 1.9, 0), s=(0.8, 1.4, 1.6)), santral.CELIK_KOYU)
    # mil ve donen kaplin (civatali flans), jenerator
    S.add(CYL, TRS((0.4, 2.6, 0), rz(math.pi / 2), (0.25, 2.6, 0.25)), santral.CELIK)
    rot = rx(t * 6.0 * buhar_k)
    S.add(CYL, TRS((0.4, 2.6, 0), rot @ rz(math.pi / 2), (0.7, 0.3, 0.7)), santral.CELIK)
    for k in range(8):
        a = k * math.pi / 4 + t * 6.0 * buhar_k
        S.add(CYL_LO, TRS((0.4, 2.6 + 0.55 * math.cos(a), 0.55 * math.sin(a)), rz(math.pi / 2), (0.06, 0.4, 0.06)),
              santral.CELIK_KOYU)
    S.add(CYL, TRS((5.4, 2.8, 0), rz(math.pi / 2), (1.9, 7.0, 1.9)), BOYA_J)
    S.add(BOX, TRS((5.4, 1.6, 0), s=(7.4, 1.2, 3.6)), BOYA_J)
    for k in range(6):
        S.add(BOX, TRS((2.6 + k * 1.1, 2.8, 1.95), s=(0.08, 2.6, 0.06)), santral.CELIK_KOYU)
    # buhar hatti: yukaridan turbine iner
    path = np.array([(-14, 9.0, -4.0), (-11, 9.0, -4.0), (-9.5, 8.0, -2.0), (-9.0, 5.0, -0.5), (-9.0, 4.0, 0.0)])
    S.add(("turb_hat", lambda: m_tube(path, 0.45, 16)), np.eye(4), bk.BORU)
    # yogusturucu (altta, kutu) ve pompa
    S.add(BOX, TRS((-6, -2.2, 0), s=(12, 3.2, 5.0)), Mat(srgb((92, 104, 112)), 0.6, 0.3, pat="boya", scale=0.4))
    S.add(CYL, TRS((-14.5, 0.9, 4.0), s=(0.6, 1.8, 0.6)), BOYA_T)
    S.add(CYL, TRS((-14.5, 2.2, 4.0), s=(0.45, 0.9, 0.45)), santral.CELIK_KOYU)
    path2 = np.array([(-12, -1.0, 2.6), (-14.5, -1.0, 3.6), (-14.5, 0.2, 4.0)])
    S.add(("turb_kond", lambda: m_tube(path2, 0.25, 12)), np.eye(4), bk.BORU)
    path3 = np.array([(-14.5, 2.6, 4.0), (-14.5, 4.0, 4.0), (-14.5, 6.0, 0.0), (-20, 6.0, -2.0)])
    S.add(("turb_don", lambda: m_tube(path3, 0.25, 12)), np.eye(4), bk.BORU)
    if buhar_k > 0:                                   # hattaki hafif sizinti degil: turbin giris ustunde ince buhar
        rng = np.random.default_rng(31)
        for k in range(12):
            f = (t * 0.3 + rng.uniform()) % 1.0
            S.particle((-9.0 + rng.uniform(-1, 1), 4.6 + f * 2.0, rng.uniform(-0.5, 0.5)), 0.8,
                       (0.9, 0.9, 0.92, 0.05 * buhar_k * math.sin(f * math.pi)), kind=1, seed=k)
    for k in range(5):
        p = (-12 + k * 6, 14, 2)
        S.add(BOX, TRS(p, s=(2.0, 0.1, 0.4)), Mat((0.9, 0.9, 0.9), 0.5, emi=(2.4, 2.4, 2.3)))
        S.light(p, 16.0, (1.0, 1.0, 0.97), 0.8)
    S.add(BOX, TRS((0, 8, -9), s=(80, 16, 0.4)), santral.PANEL.but(rough=0.85))
    return ciz(S, cam, t)


kcam = bk.kcam


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: PWR kabi ve borular
    return rb.pz_sahne(t, kcam(u, (3.0, 12.5, 15.5), (2.2, 11.8, 14.2), (-1.0, 6.0, 1.0), (-1.0, 6.2, 1.0), 48), kesit=0.0)


def sh_a2(u, t):        # su asla kaynamaz: basinclandirici kesit
    return rb.pz_sahne(t, kcam(u, (-9.0, 6.0, 19.0), (-9.6, 6.0, 17.6), rb.pc(0, 5.6, 0), rb.pc(0, 5.6, 0), 46), kesit=1.0)


def sh_p1(u, t):        # ucte ikisi basincli su reaktoru: koruma kabi ici genis
    return rb.pz_sahne(t, kcam(u, (1.0, 19.0, 15.5), (0.4, 18.4, 14.8), (-5.0, 3.0, 0), (-5.2, 3.2, 0), 52), kesit=0.0)


def sh_p2(u, t):        # basinc suyu sivi tutar: basinclandirici yakin
    return rb.pz_sahne(t, kcam(u, (-9.0, 4.5, 15.0), (-9.6, 5.0, 13.8), rb.pc(0, 4.0, 0), rb.pc(0, 5.4, 0), 46), kesit=1.0)


def sh_b1(u, t):        # ucte bir baska calisir: kaynar su reaktoru kabi, kapali, alttan
    return bwr_sahne(t, kcam(u, (6.0, 2.0, 16.0), (5.0, 2.5, 15.0), (0, 9.0, 0), (0, 9.5, 0), 50), kesit=1.0, kaynama=0.4)


def sh_b2(u, t):        # cok saf su cekirdekten yukari akar: kesit, cekirdek
    return bwr_sahne(t, kcam(u, (2.5, 4.5, 10.5), (2.0, 4.8, 9.6), (0, 3.6, 0), (0, 4.2, 0), 46), kaynama=1.0)


def sh_b3(u, t):        # ve kaynar: su alti kaynayan demet
    return kaynayan_demet(t, kc.ccam(u, (0.85, 3.45, 0.42), (0.8, 3.6, 0.4), (0, 3.8, 0), (0, 3.9, 0), 40))


def sh_m1(u, t):        # kabin icinde su ile buhar karisimi: kesit, ust cekirdek + ayiricilar
    return bwr_sahne(t, kcam(u, (3.0, 8.0, 12.0), (2.4, 8.6, 11.0), (0, 6.5, 0), (0, 7.5, 0), 46), kaynama=1.0)


def sh_s1(u, t):        # iki asamali nem ayiricilar
    return bwr_sahne(t, kcam(u, (2.5, 11.5, 10.0), (2.0, 12.0, 9.4), (0, 10.0, 0), (0, 11.0, 0), 46), kaynama=1.0,
                     buhar_k=1.2, damla=sm(clamp01(u / 0.6)))


def sh_s2(u, t):        # su damlaciklari ayrilir: kurutucu yakin
    return bwr_sahne(t, kcam(u, (1.8, 13.5, 7.5), (1.4, 13.0, 7.0), (0, 12.5, 0), (0, 12.2, 0), 46), kaynama=0.6,
                     buhar_k=1.4, damla=1.0)


def sh_t1(u, t):        # buhar dogrudan turbine gider: buhar hatti ve turbin
    return turbin_sahne(t, kcam(u, (-2.0, 9.0, 16.0), (-3.0, 8.4, 15.0), (-6.0, 3.0, 0), (-5.0, 3.0, 0), 46))


def sh_t2(u, t):        # jeneratoru dondurur: donen kaplin yakin
    return turbin_sahne(t, kcam(u, (2.4, 4.2, 6.5), (1.8, 4.0, 6.0), (1.6, 2.7, 0), (1.8, 2.7, 0), 44))


def sh_y1(u, t):        # yogusturucuda suya doner, pompalar geri gonderir
    return turbin_sahne(t, kcam(u, (-4.0, 4.5, 15.0), (-6.0, 4.2, 14.0), (-9.0, 0.5, 1.0), (-12.0, 1.0, 2.0), 50), yogus=1.0)


def sh_y2(u, t):
    return turbin_sahne(t, kcam(u, (-10.0, 3.5, 11.0), (-11.0, 3.2, 10.2), (-14.0, 1.6, 3.6), (-14.4, 1.8, 3.8), 46), yogus=1.0)


def sh_v1(u, t):        # yani bu bir mit: kaynayan cekirdek, genis kesit
    return bwr_sahne(t, kcam(u, (5.0, 9.0, 21.0), (4.4, 8.8, 20.0), (0, 8.0, 0), (0, 8.0, 0), 50), kaynama=1.0)


def sh_v2(u, t):        # suyu bilerek kaynatir: cekirdek yakin
    return bwr_sahne(t, kcam(u, (1.6, 6.5, 8.0), (1.2, 6.0, 7.2), (0, 5.0, 0), (0, 4.8, 0), 46), kaynama=1.0)


def sh_son1(u, t):
    return bwr_sahne(t, kcam(u, (5.0, 9.0, 21.0), (4.4, 9.2, 20.4), (0, 8.0, 0), (0, 8.0, 0), 50, dur=4.0), kaynama=1.0)


SHOTS = [(-1.0, sh_a1), (2.6, sh_a2), (Z["amerika"] - 0.1, sh_p1), (Z["onlarda"] - 0.1, sh_p2), (Z["ama"] - 0.1, sh_b1),
         (Z["amerikan"] + 1.2, sh_b2), (Z["kaynar"] - 0.6, sh_b3), (Z["reaktor"] - 0.1, sh_m1), (Z["bu"] - 0.1, sh_s1),
         (Z["su_d"] - 0.3, sh_s2), (Z["buhar3"] - 0.1, sh_t1), (Z["jenerator"] - 0.2, sh_t2), (Z["sonra"] - 0.1, sh_y1),
         (Z["pompalarla"] - 0.2, sh_y2), (Z["yani"] - 0.1, sh_v1), (Z["kaynar2"] - 0.1, sh_v2), (END0, sh_son1)]

win2 = kc.win2


# ----------------------------------------------------------------- ekran yazilari
def yazilar(img, t):
    a = 1.0 - fade(t, Z["amerika"] - 0.3, Z["amerika"])
    lines(img, [("MİT Mİ, GERÇEK Mİ?", CYAN)], 380, a * fade(t, -0.2, 0.15), 70)
    lines(img, [("REAKTÖRÜN SUYU", WHITE), ("ASLA KAYNAMAZ", AMBER)], 480, a * fade(t, Z["reaktorun"] - 0.2, Z["reaktorun"] + 0.2), 92)
    lines(img, [("ABD'DE ≈ 2/3", AMBER), ("BASINÇLI SU REAKTÖRÜ", WHITE)], 420, win(t, Z["amerika"] + 0.2, Z["onlarda"] - 0.1, 0.25), 80)
    lines(img, [("BUHAR AYRI BİR", WHITE), ("BUHAR ÜRETECİNDE", CYAN)], 420, win(t, Z["buhar1"] - 0.1, Z["ama"] - 0.1, 0.25), 80)
    lines(img, [("≈ 1/3", AMBER), ("KAYNAR SU REAKTÖRÜ", WHITE)], 420, win(t, Z["ama"] + 0.4, Z["amerikan"] - 0.1, 0.25), 84)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["amerikan"], Z["reaktor"] - 0.1, 0.3, 0.3), 50)
    cardl(img, ["Çok saf su çekirdekte", "yukarı akar ve kaynar"], 540, 540, win2(t, Z["cekirdegin"] - 0.2, Z["reaktor"] - 0.1, 0.3, 0.3), 54, amber=True)
    lines(img, [("SU + BUHAR", WHITE), ("KARIŞIMI", AMBER)], 420, win(t, Z["reaktor"] + 0.1, Z["bu"] - 0.1, 0.25), 96)
    lines(img, [("2 KADEME", AMBER), ("NEM AYIRICI", WHITE)], 420, win(t, Z["bu"] + 0.2, Z["buhar3"] - 0.1, 0.25), 96)
    lines(img, [("BUHAR TÜRBİNE GİDER", WHITE), ("JENERATÖR DÖNER", AMBER)], 420, win(t, Z["buhar3"] + 0.1, Z["sonra"] - 0.1, 0.25), 84)
    lines(img, [("YOĞUŞUR, POMPALANIR", WHITE), ("REAKTÖRE DÖNER", CYAN)], 420, win(t, Z["sonra"] + 0.2, Z["yani"] - 0.1, 0.25), 76)
    stamp(img, "MİT", 540, 450, fade(t, Z["mit"] - 0.15, Z["mit"] + 0.1) * (1 - fade(t, END0 - 0.4, END0)), AMBER, 130,
          pop=0.25 * (1 - fade(t, Z["mit"] - 0.15, Z["mit"] + 0.3)))
    ka = win(t, Z["kaynar2"] + 0.2, END0, 0.25)
    rb.koyu_kutu(img, 120, 660, 960, 880, ka)
    lines(img, [("SUYU BİLEREK", WHITE), ("KAYNATIR", AMBER)], 730, ka, 80)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual, bölüm 1"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 10 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [71.9, 72.0, 72.0, 72.1, 72.1, 69.4, 68.4, 68.7, 69.2, 69.3, 69.8, 68.0, 62.5, 62.5, 62.5, 62.4, 62.4, 62.4, 62.4, 62.4, 66.6, 67.5, 69.1, 70.3, 71.9, 73.3, 74.0, 74.7, 75.5, 81.9, 83.2, 83.3, 83.8, 84.0, 79.1, 74.0, 69.4, 60.9, 56.9, 53.2, 49.5, 47.9, 47.1, 46.6, 46.2, 45.7, 49.7, 49.3, 49.3, 56.2, 56.4, 55.8, 55.3, 54.8, 54.9, 62.6, 63.6, 65.0, 67.6, 69.6, 75.2, 85.7, 93.6, 100.7, 114.7, 130.2, 139.0, 141.0, 150.8, 149.6, 144.8, 127.0, 124.9, 125.3, 124.6, 122.9, 119.7, 114.7, 107.2, 100.2, 87.9, 77.1, 71.0, 62.3, 58.6, 55.4, 54.5, 57.9, 62.7, 71.5, 73.2, 70.3, 68.6, 61.2, 53.7, 50.6]   # 2026-12-02 ham olcum (NORM=0 olc, KALITE'siz)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.3), t)
    if not yazi:
        return kapanis(img, t)
    yazilar(img, t)
    img = kapanis(img, t)
    tag(img, t)
    AY.ciz(img, t)
    return img


def olc():
    if os.environ.get("OLC_ALT", "1") == "1":
        G.ALT = 1
    ts = [x * 0.5 for x in range(int(TOTAL / 0.5))]
    res, prev = [], None
    for t in ts:
        im = frame(t, yazi=False)
        lum = (0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2])
        oran = float((lum >= 245).mean())
        ort = float(lum.mean())
        sic = abs(ort - prev) / max(prev, 1.0) if prev is not None else 0.0
        prev = ort
        res.append((t, oran, ort, sic))
        print("%5.1f  >=245: %.3f%%  ort %.1f  sicrama %.1f%%" % (t, oran * 100, ort, sic * 100), flush=True)
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/bw"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_kaynar_su_3d", frame, NFRAMES, NAME)
