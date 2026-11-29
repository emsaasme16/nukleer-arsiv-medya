#!/usr/bin/env python3
"""Gercekci 3D Short: Ucakta radyasyon alir miyiz? (ucakta-radyasyon-alir-miyiz.mp4), 1080x1920, KALITE=2 (60 fps).
2026-11-29 gunluk Shorts gorevi (Bolum 7: Radyasyon ve doz).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=5.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/ucakta-radyasyon-alir-miyiz.words.json (kapanis 5 kelimesi eklenen V1 kaydinin bagimsiz transkriptinden).
Kaynaklar:
- ABD EPA, RadTown "Cosmic Radiation" (epa.gov/radtown/cosmic-radiation): "Radiation from space is called cosmic
  radiation, which is constantly hitting the Earth."; "The Earth's atmosphere and magnetic shield protect us from cosmic
  radiation."; "The magnetic shield diverts most of the radiation around the earth. Earth's atmosphere shields us from
  most of the remaining radiation"; "When we fly in an airplane, we are closer to outer space. With less atmosphere to
  protect us, we are exposed to more cosmic radiation than when we are standing on the ground."; "If we take a one-way
  flight across the country (New York to Los Angeles), we likely receive 2-5 millirem (mrem)"; "The radiation from two
  cross-country flights is about equal to the radiation dose from a single chest x-ray."; "the average dose of
  radiation people receive is 620 mrem (6.2 mSv) per year. Most people do not fly frequently enough to add a significant
  amount"; "The Federal Aviation Administration (FAA) tracks crew members' exposure to cosmic radiation".
- ABD NRC, "Doses in Our Daily Lives": "a chest x-ray typically gives a dose of about 0.01 rem (10 millirem)".
Gorsel: genel cift motorlu yolcu ucagi (belirli bir model/firma degil, boya ve logo yok); kalkis pisti (KALITE=2'de
cevre dolu: arazi + bitki), bulut tabakasi ustunde seyir; uzaydan Dunya, atmosfer kabugu, manyetik alan cizgileri ve
gelen kozmik parcaciklar (sapar / atmosferde durur).
Kullanim: WORK=/tmp/k3 KALITE=2 FPS=60 python3 render_ucak_radyasyon_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
if Q2:
    import cevre
from altyazi_kelime import Altyazi

NAME = "ucakta-radyasyon-alir-miyiz"
TOTAL = 52.09
NFRAMES = int(round(TOTAL * FPS))
BOLUM = 7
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


Z = dict(ve=zt("ve"), neden=zt("Neden"), uzaydan=zt("Uzaydan"), kozmik=zt("kozmik"), dunyanin=zt("Dünyanın"),
         atmosferi=zt("atmosferi"), ama=zt("Ama"), uzaya=zt("uzaya"), seni=zt("seni"), abd=zt("ABD"),
         ucusta=zt("uçuşta"), abdde=zt("ABD'de"), yaklasik=zt("yaklaşık"), bu=zt("Bu"), iki2=zt("iki", 2),
         gogus=zt("göğüs"), ortalama=zt("Ortalama"), y620=zt("620"), yani=zt("Yani"), kucuk=zt("küçük"),
         havayolu=zt("Havayolu"), federal=zt("Federal"), devami=zt("Devamı"), takip=zt("Takip", 2))
END0 = Z["devami"] - 0.15

VURGU = ["radyasyon", "neden", "kozmik", ("manyetik", "atmosferi"), "hava", "fazla", "2-5 mrem", "röntgeni", "620 mrem",
         "küçük", "takip", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("iki", "ile", "beş", "milirem"): "2-5 mrem", ("620", "milirem"): "620 mrem",
                               ("Havayolu",): "Hava yolu"}, son=END0)

# ----------------------------------------------------------------- ucak (genel cift motorlu yolcu ucagi; logo yok)
BOYA = Mat(srgb((214, 216, 220)), 0.5, 0.0)
GOVDE_ALT = Mat(srgb((150, 154, 160)), 0.55, 0.0)
KANAT = Mat(srgb((188, 192, 198)), 0.45, 0.2)
MOTOR = Mat(srgb((176, 180, 186)), 0.42, 0.3)
CAM = Mat(srgb((22, 26, 34)), 0.25, 0.0)
SIYAH = Mat(srgb((14, 14, 16)), 0.6, 0.0)
GOV = ("ucak_govde", lambda: m_cyl(64 if Q2 else 32))
BURUN = ("ucak_burun2", lambda: m_lathe([(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 24)], 64))
KUYRUK = ("ucak_kuyruk2", lambda: m_lathe([(1.0, 0.0), (0.82, 0.4), (0.5, 0.8), (0.18, 1.0), (0.0, 1.0)], 64))


def m_prizma(pts):
    """noktalarin dis bukey kabugu (duz normaller): kanat, dumen, stabilize."""
    from scipy.spatial import ConvexHull
    v = np.asarray(pts, float)
    hull = ConvexHull(v)
    c0 = v.mean(0)
    tris = []
    for f in hull.simplices:
        a, b, c = v[f[0]], v[f[1]], v[f[2]]
        nn = np.cross(b - a, c - a)
        nn /= np.linalg.norm(nn) + 1e-9
        if np.dot(nn, a - c0) < 0:
            b, c = c, b
            nn = -nn
        for q in (a, b, c):
            tris.append((*q, *nn))
    return np.array(tris, np.float32)


def _plan(x_kok_on, x_kok_arka, x_uc_on, x_uc_arka, z0, z1, y0, y1, t0, t1):
    """yatay yuzey: kok (z0) ve uc (z1) veterleri, kalinlik t0/t1."""
    P = []
    for (xa, xb, z, y, tt) in ((x_kok_on, x_kok_arka, z0, y0, t0), (x_uc_on, x_uc_arka, z1, y1, t1)):
        for x in (xa, xb):
            for dy in (-tt / 2, tt / 2):
                P.append((x, y + dy, z))
    return P


KANAT_SAG = ("kanat_sag", lambda: m_prizma(_plan(3.0, -4.5, -6.5, -8.6, 0.0, 17.0, -1.3, -0.2, 0.55, 0.18)))
KANAT_SOL = ("kanat_sol", lambda: m_prizma(_plan(3.0, -4.5, -6.5, -8.6, 0.0, -17.0, -1.3, -0.2, 0.55, 0.18)))
STAB_SAG = ("stab_sag", lambda: m_prizma(_plan(-14.5, -18.2, -18.6, -20.0, 0.0, 6.4, 0.8, 1.2, 0.3, 0.12)))
STAB_SOL = ("stab_sol", lambda: m_prizma(_plan(-14.5, -18.2, -18.6, -20.0, 0.0, -6.4, 0.8, 1.2, 0.3, 0.12)))
DUMEN = ("dumen", lambda: m_prizma([(x, y, z) for (x, y) in ((-13.5, 1.2), (-19.0, 1.2), (-21.0, 7.6), (-18.6, 7.6))
                                    for z in (-0.18, 0.18)]))


def ucak(S, T, isik=True, t=0.0, teker=0.0):
    """T: ucagin merkezi; burun +x, kanatlar +-z, y yukari. Boy ~41 m, govde capi ~4 m, kanat acikligi ~34 m."""
    R = rz(-math.pi / 2)                                    # silindir/lathe ekseni y -> x
    S.add(GOV, T @ TRS((1.0, 0, 0), R, (2.0, 28.0, 2.0)), BOYA)
    S.add(BURUN, T @ TRS((15.0, 0, 0), R, (2.0, 5.0, 2.0)), BOYA)
    S.add(KUYRUK, T @ TRS((-13.0, 0.0, 0), rz(math.pi / 2), (2.0, 8.0, 2.0)), BOYA)
    for sz in (-1, 1):                                          # kokpit camlari, yolcu pencereleri
        S.add(BOX, T @ TRS((16.4, 1.15, sz * 1.25), ry(sz * 0.6) @ rx(-sz * 0.75) @ rz(-0.35), (1.1, 0.4, 0.06)), CAM)
        for k in range(26):
            S.add(BOX, T @ TRS((11.5 - k * 0.92, 0.55, sz * 1.95), s=(0.28, 0.4, 0.12)), CAM)
    S.add(KANAT_SAG, T, KANAT)
    S.add(KANAT_SOL, T, KANAT)
    S.add(STAB_SAG, T, KANAT)
    S.add(STAB_SOL, T, KANAT)
    S.add(DUMEN, T, BOYA)
    for sz in (-1, 1):                                          # motorlar
        ex, ez = 3.2, sz * 6.0
        S.add(CYL, T @ TRS((ex, -2.6, ez), R, (1.15, 4.6, 1.15)), MOTOR)
        S.add(CYL, T @ TRS((ex + 2.32, -2.6, ez), R, (0.98, 0.05, 0.98)), SIYAH)               # giris
        S.add(BOX, T @ TRS((ex - 1.2, -1.75, ez), s=(3.4, 1.0, 0.3)), KANAT)                   # pilon
        if isik:                                                # kanat ucu seyir isiklari (kucuk)
            S.add(SPH, T @ TRS((-7.6, -0.2, sz * 17.1), s=0.14),
                  Mat((1, 1, 1), 0.5, emi=(2.0, 0.1, 0.1) if sz < 0 else (0.1, 2.0, 0.3), cast=False))
    if teker > 0:                                              # inis takimi (kalkista)
        for (x, z) in ((12.5, 0), (-1.5, 2.2), (-1.5, -2.2)):
            S.add(CYL_LO, T @ TRS((x, -2.4, z), s=(0.15, 1.6 * teker, 0.15)), GOVDE_ALT)
            S.add(CYL, T @ TRS((x, -3.2 * teker, z), rx(math.pi / 2), (0.55, 0.4, 0.55)), SIYAH)


def gok(S, yukseklik=0.0, gun_bati=False):
    gunduz(S)
    S.sun_dir = norm((0.5, 0.42, -0.35)) if not gun_bati else norm((0.6, 0.12, -0.5))
    S.sun_col = (2.6, 2.45, 2.2) if not gun_bati else (2.4, 1.6, 1.0)
    k = clamp01(yukseklik)
    S.sky_zen = tuple(a * (1 - k) + b * k for a, b in zip((0.12, 0.26, 0.62), (0.04, 0.09, 0.30)))
    S.sky_hor = (0.55, 0.64, 0.8) if not gun_bati else (0.75, 0.55, 0.42)
    S.sun_disk = 0.0
    S.clouds = 0.25 * (1 - k)
    S.exposure = 0.6
    S.bloom = 0.25
    S.bloom_th = 2.5
    S.fog = (0.00012, 0.0006, 0.0, 0.5)
    S.fog_col = S.sky_hor
    S.shadow_box = ((0, 0, 0), 60)
    S.ssao_r = 0.8


def bulut_tabakasi(S, c, t, y0=-1300.0, n=520, yay=9000.0, a0=0.38, seed=5):
    """ucagin altinda yumusak bulut tabakasi (parcacik); c: ucak konumu (kamera ile birlikte kayar)."""
    rng = np.random.default_rng(seed)
    cx, cz = c[0], c[2]
    for k in range(n):
        x = rng.uniform(-yay, yay)
        z = rng.uniform(-yay, yay)
        x = (x - cx * 0.0) % (2 * yay) - yay + cx
        y = y0 + rng.uniform(-80, 120) + c[1] * 0.0
        s = rng.uniform(350, 900)
        S.particle((x, y, z + cz), s, (0.96, 0.98, 1.0, a0 * rng.uniform(0.6, 1.0)), kind=1, seed=k * 0.37, rot=k)


def kozmik_iz(S, t, c, n=14, alan=60.0, hiz=220.0, seed=3, a=0.8):
    """yukaridan gelen kozmik parcaciklar (kucuk isik + iz); c merkez."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        p0 = np.array(c, float) + rng.uniform([-alan, 40, -alan], [alan, 160, alan])
        d = np.array(norm((rng.uniform(-0.3, 0.3), -1.0, rng.uniform(-0.3, 0.3))))
        ph = (t * rng.uniform(0.6, 1.0) + rng.uniform()) % 1.0
        p = p0 + d * ph * hiz
        al = a * math.sin(ph * math.pi)
        S.particle(tuple(p), 0.35, (0.6, 0.85, 1.0, al), kind=0, add=True)
        for i in range(1, 7):
            q = p - d * i * 2.2
            S.particle(tuple(q), 0.3 * (1 - i / 7), (0.5, 0.8, 1.0, al * 0.5 * (1 - i / 7)), kind=0, add=True)


def seyir_sahne(t, cam, P, R=None, yukseklik=0.6, kozmik=0.0, gun_bati=False, bulut=True):
    S = Sahne()
    gok(S, yukseklik, gun_bati)
    S.shadow_box = (tuple(P), 40)
    ucak(S, TRS(tuple(P), np.eye(3) if R is None else R))
    if bulut:
        bulut_tabakasi(S, P, t)
    if kozmik > 0:
        kozmik_iz(S, t, P, n=int(18 * kozmik))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- kalkis (pist + cevre)
PIST = Mat(srgb((48, 48, 50)), 1.0, 0.0, pat="asfalt", scale=1.0)
CIZGI = Mat(srgb((150, 150, 142)), 0.95, 0.0, pat="asfalt", scale=1.0)
CIM = Mat(srgb((62, 78, 44)), 1.0, pat="cim", scale=0.15)
_GORUS = [((-160.0, 4.0, 60.0), (60.0, 20.0, 0.0)), ((120.0, 30.0, 160.0), (20.0, 40.0, 0.0))]


def kalkis_sahne(t, cam, x, y, pitch):
    S = Sahne()
    gok(S, 0.0)
    S.exposure = 0.58
    S.shadow_box = ((x, 0, 0), 120)
    if not (Q2 and cevre.ACIK):
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CIM)
    S.add(BOX, TRS((0, 0.05, 0), s=(3000, 0.1, 45)), PIST)
    for k in range(-60, 60):
        S.add(BOX, TRS((k * 25.0, 0.11, 0), s=(12, 0.02, 0.9)), CIZGI)
    for sz in (-1, 1):
        S.add(BOX, TRS((0, 0.11, sz * 20.5), s=(3000, 0.02, 0.8)), CIZGI)
        for k in range(-40, 40):                                    # pist kenar lambalari (sonuk)
            S.add(CYL_LO, TRS((k * 60.0, 0.35, sz * 24.0), s=(0.12, 0.7, 0.12)), GOVDE_ALT)
    ucak(S, TRS((x, y, 0), rz(pitch)), teker=1.0 if y < 25 else 0.0)
    if Q2 and cevre.ACIK:
        bos = tuple((k * 120.0, 0.0, 70.0) for k in range(-12, 13))
        cevre.cevre_doldur(S, (0, 0, 0), 260.0, 11, "bina_gunduz", goz=cam.eye, t=t, gorus=_GORUS, bos=bos)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- uzaydan Dunya (birim: km)
RE = 6371.0
OKYANUS = Mat(srgb((18, 46, 92)), 0.7, 0.0, pat="su", scale=0.0004)
KARA = Mat(srgb((70, 84, 56)), 1.0, 0.0, pat="toprak", scale=0.002)


def _alan_cizgisi(L, faz, n=90):
    """dipol alan cizgisi: r = L R cos^2(enlem), manyetik eksen y."""
    pts = []
    for lat in np.linspace(-1.25, 1.25, n):
        r = L * RE * math.cos(lat) ** 2
        if r < RE * 1.01:
            continue
        pts.append((r * math.cos(lat) * math.cos(faz), r * math.sin(lat), r * math.cos(lat) * math.sin(faz)))
    return np.array(pts)


def uzay_sahne(t, cam, alan=0.0, parcacik=1.0, sapma=0.0, durma=0.0):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.012, 0.02, 0.045)
    S.sun_dir = norm((0.8, 0.25, 0.5))
    S.sun_col = (3.0, 2.9, 2.8)
    S.amb = 0.5
    S.bloom = 0.4
    S.bloom_th = 1.5
    S.add(("dunya", lambda: m_sphere(96, 64)), TRS((0, 0, 0), ry(0.02 * t), (RE, RE, RE)), OKYANUS)
    rng = np.random.default_rng(2)
    for k in range(60):                                          # bulutlar
        a, b = rng.uniform(0, 6.28), rng.uniform(-1.2, 1.2)
        d = np.array((math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a)))
        S.particle(tuple(d * (RE + 15)), rng.uniform(400, 900), (0.9, 0.92, 0.95, 0.35), kind=1, seed=k)
    S.add(("atm", lambda: m_sphere(96, 64)), TRS((0, 0, 0), s=(RE * 1.035,) * 3),
          Mat((0.3, 0.55, 1.0), 1.0, emi=(0.05, 0.12, 0.3), alpha=0.18, add=True, cast=False))
    for k in range(400):                                         # yildizlar (uzakta kucuk noktalar)
        d = np.array(norm(rng.normal(0, 1, 3)))
        S.particle(tuple(d * 90000), 60, (0.8, 0.85, 1.0, rng.uniform(0.2, 0.6)), kind=0, add=True)
    if alan > 0:                                                 # manyetik alan cizgileri (soluk camgobegi)
        for i, L in enumerate((2.2, 3.2, 4.5)):
            for j in range(8):
                pts = _alan_cizgisi(L, j * math.pi / 4 + 0.02 * t)
                S.add(("alan_%d_%d_%d" % (i, j, int(t * 50)), lambda pts=pts: m_tube(pts, 30.0, 6)), np.eye(4),
                      Mat((0.2, 0.8, 1.0), 1.0, emi=(0.1, 0.5, 0.7), alpha=0.35 * alan, add=True, cast=False))
    if parcacik > 0:                                             # gelen kozmik parcaciklar (soldan-yukaridan)
        for k in range(60):
            r0 = np.array((-60000.0, rng.uniform(-14000, 14000), rng.uniform(-14000, 14000)))
            ph = (t * 0.35 + k / 60) % 1.0
            p = r0 + np.array((1.0, 0, 0)) * ph * 75000
            dd = np.linalg.norm(p)
            if dd < RE * 4.5 and sapma > 0:                     # alan icinde sapar (dunyanin cevresinden dolasir)
                yon = 1 if r0[1] >= 0 else -1
                p = p + np.array((0, yon, 0)) * sapma * (RE * 4.5 - dd) * 0.9
            hit = np.linalg.norm(p) < RE * 1.05
            if hit and durma > 0:
                continue
            a = 0.8 * math.sin(ph * math.pi) * parcacik
            S.particle(tuple(p), 160, (0.7, 0.9, 1.0, a), kind=0, add=True)
            for i in range(1, 6):
                S.particle(tuple(p - np.array((1.0, 0, 0)) * i * 900), 130 * (1 - i / 6),
                           (0.5, 0.8, 1.0, a * 0.4 * (1 - i / 6)), kind=0, add=True)
    return ciz(S, cam, t)


def ucam(u, e0, e1, g0, g1, fov=44, dur=3.0, ap=0.0, near=0.5, far=40000):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return Cam(tuple(e), tuple(g), fov=fov, near=near, far=far, aperture=ap)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
V = 70.0                 # gorsel seyir hizi (m/sn; kamera ucakla birlikte)


def sh_k1(u, t):         # acilis: pistten kalkis, alcak aci
    x = -60 + 55 * (t + 1.0)
    y = max(0.0, (t + 1.0 - 0.6)) ** 1.6 * 4.0
    return kalkis_sahne(t, ucam(u, (-160, 4, 60), (-150, 4.5, 58), (x, y + 5, 0), (x, y + 6, 0), 40, near=0.5, far=9000),
                        x, y + 3.2, 0.05 + 0.1 * clamp01(t))


def sh_k2(u, t):         # yan aci, tirmanis
    x = -60 + 55 * (t + 1.0)
    y = max(0.0, (t + 1.0 - 0.6)) ** 1.6 * 4.0
    return kalkis_sahne(t, ucam(u, (x + 40, 30, 160), (x + 70, 40, 150), (x, y + 2, 0), (x + 20, y + 4, 0), 38, far=9000),
                        x, y + 3.2, 0.17)


def sh_b1(u, t):         # neden? bulutlarin icinden yukari
    P = np.array((V * t, -700 + 260 * u, 0.0))
    return seyir_sahne(t, ucam(u, P + (-60, -18, 40), P + (-50, -10, 38), P, P + (10, 4, 0), 46), P, rz(0.15), 0.15)


def sh_u1(u, t):         # uzaydan dunyaya kozmik radyasyon gelir
    return uzay_sahne(t, ucam(u, (-9000, 6000, 26000), (-7500, 5500, 24500), (-4000, 0, 0), (-3500, 0, 0), 40,
                              near=50, far=200000), parcacik=1.0)


def sh_u2(u, t):         # manyetik kalkan: alan cizgileri, parcaciklar sapar
    return uzay_sahne(t, ucam(u, (4000, 9000, 30000), (2500, 8000, 29000), (0, 0, 0), (0, 0, 0), 46, near=50, far=200000),
                      alan=sm((t - Z["dunyanin"]) / 0.8), parcacik=1.0, sapma=sm((t - Z["dunyanin"] - 0.4) / 1.2))


def sh_u3(u, t):         # atmosfer: ufuk cizgisi yakin, parcaciklar atmosferde durur
    return uzay_sahne(t, ucam(u, (-RE - 1400, 1500, 2600), (-RE - 1300, 1450, 2500), (-RE + 300, 400, -3000),
                              (-RE + 300, 350, -3000), 50, near=20, far=200000), alan=0.6, parcacik=1.0, sapma=1.0, durma=1.0)


def sh_c1(u, t):         # yukseldikce: bulutlarin ustunde tirmanis
    P = np.array((V * t, 300 + 120 * u, 0.0))
    return seyir_sahne(t, ucam(u, P + (40, 10, 70), P + (30, 8, 64), P + (-4, 0, 0), P, 44), P, rz(0.12), 0.45)


def sh_c2(u, t):         # seni koruyan hava azalir: yuksek, koyu gok, kozmik izler
    P = np.array((V * t, 1100, 0.0))
    return seyir_sahne(t, ucam(u, P + (-30, 60, -60), P + (-26, 55, -54), P, P + (6, 0, 0), 50), P, None, 0.95, kozmik=0.6)


def sh_e1(u, t):         # EPA: seyir, yan
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (8, 6, 62), P + (-4, 6, 60), P + (0, 0, 0), P + (0, 0, 0), 40), P, None, 0.8)


def sh_e2(u, t):         # daha fazla kozmik radyasyon: parcaciklar ucagin cevresinde
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (50, 30, -45), P + (46, 28, -40), P, P, 46), P, None, 0.85, kozmik=1.0)


def sh_r1(u, t):         # dogu kiyisindan bati kiyisina: uzun seyir, genis (gun batimi yonu)
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (-140, 40, 110), P + (-120, 36, 100), P + (30, 0, 0), P + (30, 0, 0), 40), P, None,
                       0.7, gun_bati=True)


def sh_r2(u, t):         # tek yon bir ucus: arkadan
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (-70, 12, 8), P + (-64, 11, 6), P + (10, 0, 0), P + (10, 0, 0), 46), P, None, 0.7,
                       gun_bati=True)


def sh_r3(u, t):         # 2-5 mrem: motor yakin
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (9, -1.5, 14), P + (6, -1.8, 13), P + (2, -2.5, 6), P + (1, -2.5, 6), 44, near=0.2),
                       P, None, 0.75, kozmik=0.5, gun_bati=True)


def sh_g1(u, t):         # iki ucus: ustten
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (-20, 90, 30), P + (-14, 84, 26), P, P + (4, 0, 0), 42), P, None, 0.7)


def sh_g2(u, t):         # bir gogus rontgeni kadar: on asagidan
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (70, -14, 30), P + (64, -12, 26), P, P, 44), P, None, 0.7)


def sh_o1(u, t):         # ortalama yillik doz: genis, bulutlar ve ufuk
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (180, 60, 260), P + (160, 54, 240), P + (-20, -60, 0), P + (-20, -60, 0), 40), P, None,
                       0.65)


def sh_o2(u, t):
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (-90, 20, -120), P + (-80, 18, -110), P + (10, -20, 0), P + (10, -20, 0), 42), P, None,
                       0.65)


def sh_y1(u, t):         # payi kucuk: sakin seyir, bulut ustu
    P = np.array((V * t, 900, 0.0))
    return seyir_sahne(t, ucam(u, P + (30, 20, 90), P + (20, 18, 86), P, P, 38), P, None, 0.6)


def sh_h1(u, t):         # hava yolu ekipleri: kokpit yakin
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (34, 5.0, 14), P + (31, 4.6, 12.5), P + (13, 0.4, 0), P + (13, 0.4, 0), 40, near=0.2),
                       P, None, 0.7)


def sh_h2(u, t):         # FAA takip eder: onden
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (60, 8, -18), P + (54, 7, -16), P, P, 42), P, None, 0.75, kozmik=0.4)


def sh_son1(u, t):       # gun batiminda uzaklasan ucak
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (-60, 30, 90), P + (-100, 34, 120), P, P, 40), P, None, 0.7, gun_bati=True)


def sh_son2(u, t):
    P = np.array((V * t, 1000, 0.0))
    return seyir_sahne(t, ucam(u, P + (-150, -30, -60), P + (-190, -34, -70), P, P, 36), P, None, 0.7, gun_bati=True)


def sh_son3(u, t):
    return uzay_sahne(t, ucam(u, (-6000, 8000, 27000), (-5200, 7600, 26000), (0, 0, 0), (0, 0, 0), 42, near=50,
                              far=200000), alan=0.4, parcacik=0.6, sapma=1.0)


SHOTS = [(-1.0, sh_k1), (Z["ve"] - 0.2, sh_k2), (Z["neden"] - 0.1, sh_b1), (Z["uzaydan"] - 0.1, sh_u1),
         (Z["dunyanin"] - 0.1, sh_u2), (Z["atmosferi"] + 0.2, sh_u3), (Z["ama"] - 0.1, sh_c1), (Z["seni"] - 0.4, sh_c2),
         (Z["abd"] - 0.1, sh_e1), (Z["ucusta"] - 0.2, sh_e2), (Z["abdde"] - 0.1, sh_r1), (Z["abdde"] + 2.0, sh_r2),
         (Z["yaklasik"] - 0.1, sh_r3), (Z["bu"] - 0.1, sh_g1), (Z["gogus"] - 0.6, sh_g2), (Z["ortalama"] - 0.1, sh_o1),
         (Z["ortalama"] + 2.3, sh_o2), (Z["yani"] - 0.1, sh_y1), (Z["havayolu"] - 0.1, sh_h1),
         (Z["federal"] - 0.2, sh_h2), (END0, sh_son1), (END0 + 2.6, sh_son2), (END0 + 5.2, sh_son3)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
def yazilar(img, t):
    a = 1.0 - fade(t, Z["neden"] - 0.3, Z["neden"])
    lines(img, [("UÇAK KALKIYOR,", WHITE), ("RADYASYON ARTIYOR", AMBER)], 430, a, 92)
    lines(img, [("NEDEN?", AMBER)], 440, win(t, Z["neden"], Z["uzaydan"] - 0.05, 0.2), 120)
    lines(img, [("KOZMİK RADYASYON", CYAN)], 420, win(t, Z["kozmik"] - 0.1, Z["dunyanin"] - 0.1, 0.25), 90)
    lines(img, [("MANYETİK KALKAN", CYAN), ("+ ATMOSFER", WHITE)], 420, win(t, Z["dunyanin"] + 0.3, Z["ama"] - 0.1, 0.25), 84)
    cardl(img, ["Çoğunu durdurur"], 540, 640, win(t, Z["atmosferi"] + 0.6, Z["ama"] - 0.1, 0.25), 62, amber=True)
    lines(img, [("YÜKSELDİKÇE", WHITE), ("KORUYAN HAVA AZALIR", AMBER)], 430, win(t, Z["ama"] + 0.2, Z["abd"] - 0.1, 0.25), 78)
    lines(img, [("ABD ÇEVRE KORUMA", CYAN), ("AJANSI (EPA):", CYAN)], 370, win(t, Z["abd"], Z["abdde"] - 0.1, 0.3), 50)
    cardl(img, ["Uçuşta, yerdekinden", "daha fazla kozmik radyasyon"], 540, 560, win(t, Z["ucusta"] - 0.1, Z["abdde"] - 0.1, 0.3), 52)
    label(img, "ABD'DE DOĞUDAN BATIYA", 540, 390, win(t, Z["abdde"], Z["bu"] - 0.1, 0.25), 50, WHITE, F_XB)
    label(img, "TEK YÖN UÇUŞ", 540, 460, win(t, Z["abdde"] + 1.0, Z["bu"] - 0.1, 0.25), 50, MUTED, F_B)
    cardl(img, ["≈ 2-5 mrem"], 540, 600, win(t, Z["yaklasik"], Z["bu"] - 0.1, 0.25), 96, amber=True)
    cardl(img, ["2 uçuş"], 540, 440, win(t, Z["iki2"] - 0.1, Z["ortalama"] - 0.1, 0.25), 80)
    label(img, "≈", 540, 545, win(t, Z["gogus"] - 0.3, Z["ortalama"] - 0.1, 0.25), 90, WHITE, F_XB)
    cardl(img, ["1 göğüs röntgeni"], 540, 650, win(t, Z["gogus"] - 0.1, Z["ortalama"] - 0.1, 0.25), 70, amber=True)
    label(img, "YILLIK ORTALAMA DOZ (ABD)", 540, 390, win(t, Z["ortalama"], Z["yani"] - 0.1, 0.25), 52, WHITE, F_XB)
    cardl(img, ["620 mrem"], 540, 510, win(t, Z["y620"] - 0.2, Z["yani"] - 0.1, 0.25), 96, amber=True)
    ab = win(t, Z["y620"] + 0.3, Z["yani"] - 0.1, 0.25)            # cubuk: 620 ile bir ucus (5 mrem, ust sinir)
    if ab > 0.01:
        label(img, "1 uçuş", 200, 660, ab, 38, WHITE, F_SB)
        bar(img, 300, 660, 640, 5 / 620 * fade(t, Z["y620"] + 0.3, Z["y620"] + 1.0) + 0.006, AMBER, 30, ab)
        label(img, "1 yıl", 200, 720, ab, 38, WHITE, F_SB)
        bar(img, 300, 720, 640, fade(t, Z["y620"] + 0.3, Z["y620"] + 1.0), CYAN, 30, ab)
    lines(img, [("ÇOĞUMUZ İÇİN", WHITE), ("PAYI KÜÇÜK", AMBER)], 430, win(t, Z["yani"] + 0.1, Z["havayolu"] - 0.1, 0.25), 92)
    lines(img, [("UÇUŞ EKİPLERİ:", WHITE)], 400, win(t, Z["havayolu"] + 0.1, END0, 0.25), 80)
    cardl(img, ["FAA dozlarını", "takip eder"], 540, 540, win(t, Z["federal"], END0, 0.25), 62, amber=True)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.0)          # yavas karartma (0,5 sn'de sicrama < %20)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Çevre Koruma Ajansı (EPA),", "RadTown: Cosmic Radiation", "ABD Nükleer Düzenleme Kurulu (NRC),",
            "Doses in Our Daily Lives"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    label(img, "DEVAMI KANALDA · BÖLÜM %d" % BOLUM, 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 52, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [115.0, 116.4, 118.1, 119.9, 110.7, 107.2, 101.7, 91.1, 87.8, 87.8, 77.0, 67.6, 63.8, 60.5, 57.4, 55.0, 56.6, 64.6, 71.8, 76.6, 76.6, 76.6, 76.6, 76.6, 87.3, 93.1, 99.3, 105.9, 109.0, 116.5, 124.5, 133.0, 138.2, 135.1, 135.4, 136.0, 136.4, 138.6, 139.1, 139.1, 139.2, 139.4, 139.5, 139.5, 140.7, 150.9, 150.9, 150.9, 150.9, 138.4, 138.4, 131.0, 114.9, 108.2, 107.2, 106.0, 104.9, 109.4, 109.6, 109.9, 113.5, 129.4, 133.3, 133.1, 133.0, 132.6, 133.2, 132.1, 131.8, 131.6, 141.3, 141.2, 141.2, 141.2, 135.2, 134.7, 134.3, 133.7, 133.1, 132.2, 145.9, 147.3, 147.1, 145.1, 142.1, 142.3, 142.6, 142.9, 142.2, 132.0, 121.3, 110.8, 99.3, 87.4, 76.6, 69.5, 68.7, 64.2, 60.3, 52.9, 49.4, 48.3, 46.1, 45.9]   # 2026-11-29 ham olcum (NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/k3"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_ucak_radyasyon_3d", frame, NFRAMES, NAME)
