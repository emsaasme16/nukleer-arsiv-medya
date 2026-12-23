#!/usr/bin/env python3
"""Gercekci 3D Short: Hastanedeki bu madde neden 6 saatte kaybolur? (hastanedeki-madde-neden-6-saatte-kaybolur.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-23 yerel Shorts gorevi (acilis kalibi: somut nesne + kaynakli sayi + "ama").
Kaynaklar (2026-12-23 acildi ve okundu):
- DOE/NNSA, "NNSA's Molybdenum-99 Program ..." https://www.energy.gov/nnsa/nnsas-molybdenum-99-program-establishing-reliable-domestic-supply-mo-99-without-use-highly
  ("technetium-99m (Tc-99m), is used in over 40,000 medical procedures in the United States each day to diagnose heart disease and cancer")
- DOE/EIS-0249F, Medical Isotopes Production Project https://www.energy.gov/sites/prod/files/2018/06/f52/EIS-0249-Vol1.pdf
  ("half lives ... of 66 hours and 6 hours"; "fissioning of uranium-235 in a nuclear reactor"; "gamma camera imaging equipment"; "short
  physical half-life (6 h) minimizes the radiation dose received by the patient")
Hesap: 24 saat = 4 yarilanma -> 1/16 = yaklasik %6. Bicimler temsili; marka/logo yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_teknesyum_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz, santral
import birincil as B
import turbin as TB
import render_cerenkov_3d as ck
import render_ilk_ampul_3d as ia
import render_mikroreaktor_3d as mr

NAME = "hastanedeki-madde-neden-6-saatte-kaybolur"
K = Kisa(NAME,
         vurgu=["6", "40.000'den", "teknesyum.", ("kalp", "kanser"), "nasıl", "molibden", "bölününce", "66", "dönüşüyor.", "kalbe", "kamera", "Kısa",
                "azaltıyor.", "hastanede", "kanalda", "takip"],
         kaynak=[("Amerikan Enerji Bakanlığı (DOE)", WHITE, F_SB), ("NNSA Molibden-99 Programı", (206, 218, 234), F_M),
                 ("Tıbbi İzotop Üretimi raporu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(alti=zt("6"), ama=zt("Ama"), kirk=zt("40.000'den"), adi=zt("Adı"), amer=zt("Amerikan"), kalp=zt("kalp"), kans=zt("kanser"), peki=zt("Peki"),
         madde=zt("madde"), yola=zt("Yola"), onu=zt("onu"), mol=zt("Molibden", 2), ur=zt("uranyum"), onun=zt("Onun"), s66=zt("66"), bu2=zt("sırada"),
         tek=zt("Teknesyum", 3), kemik=zt("kemiğe"), yay=zt("Yaydığı"), kam=zt("kamera"), kisa=zt("Kısa"), hasta=zt("Hastanın"),
         reak=zt("Reaktörde", 2), birkac=zt("birkaç"))
TC, MO = (0.25, 0.85, 1.0), (1.0, 0.55, 0.14)
TC2, MO2 = (96, 214, 255), (255, 181, 71)
CAM_ = Mat(srgb((170, 196, 214)), 0.25, 0.0, alpha=0.20, cast=False)
ALUM = Mat(srgb((178, 182, 188)), 0.5, 0.9, pat="fircali", scale=3.0)
KURSUN = Mat(srgb((96, 101, 110)), 0.72, 0.5, pat="fircali", scale=1.2)
KAUCUK = Mat(srgb((120, 66, 60)), 0.9)
MASA = Mat(srgb((108, 118, 126)), 0.95, 0.0, pat="beton", scale=0.7)
_RN = np.random.default_rng(12)
_N = 170
_r, _a, _y = np.sqrt(_RN.uniform(0, 1, _N)) * 0.40, _RN.uniform(0, 2 * math.pi, _N), _RN.uniform(0.10, 0.92, _N)
_SIRA = _RN.permutation(_N) / _N


def tane(S, p, r, col, k=1.0):
    """isikli kati tanecik: saydam cam/vucut icinden gorunur (parcacik saydam yuzeyin arkasinda silinir)."""
    if k > 0.05:
        S.add(SPH_LO if "SPH_LO" in globals() else SPH, TRS(tuple(p[:3]), s=r * k), Mat(tuple(0.4 * c for c in col), 0.6, emi=tuple(1.35 * c for c in col), cast=False))


# ----------------------------------------------------------------- makro tezgah: sise, kursun kap, uretec
def tezgah(sh=((0, 0.8, 0), 5.0)):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.045, 0.07)
    S.sun_dir = norm((-0.5, 0.8, 0.5))
    S.sun_col = (1.15, 1.15, 1.2)
    S.sky_zen, S.sky_hor, S.gnd = (0.20, 0.25, 0.33), (0.24, 0.30, 0.38), (0.10, 0.11, 0.13)
    S.amb, S.env, S.exposure = 0.85, 0.7, 1.0
    S.shadow_box = sh
    S.bloom, S.bloom_th = 0.30, 1.6
    S.parca_maskesiz = True
    S.add(BOX, TRS((0, -0.1, 0), s=(40, 0.2, 14)), MASA)
    S.add(BOX, TRS((0, 6, -7), s=(60, 26, 0.3)), doz.L_DUVAR)
    S.add(BOX, TRS((0, 3.1, -6.0), s=(26, 0.16, 1.6)), doz.AYAK)
    rng, x = np.random.default_rng(5), -9.0
    while x < 9:
        w, h = rng.uniform(0.6, 1.5), rng.uniform(0.7, 1.9)
        S.add(BOX, TRS((x + w / 2, 3.18 + h / 2, -6.0), s=(w, h, 0.9)), (doz.BEYAZ, doz.H_GRI, doz.H_SERIT, doz.AYAK)[int(rng.integers(0, 4))])
        x += w + rng.uniform(0.15, 0.8)
    S.light((-3, 4, 4), 10.0, (1.0, 0.98, 0.95), 0.7)
    return S


def sise(S, T, t, kalan=1.0, col=TC, dolu=0.95):
    S.add(("tk_sivi", lambda: m_lathe([(0, 0.05), (0.42, 0.05), (0.44, 0.10), (0.44, 0.95), (0.0, 0.95)], 64)), T,
          Mat(srgb((24, 74, 104)), 0.5, alpha=0.32, emi=tuple(0.03 + 0.10 * c * kalan for c in (0.1, 0.5, 0.8)), cast=False))
    for i in range(_N):                                      # tanecikler: sirasi gelen soner
        k = clamp01((kalan - _SIRA[i]) / 0.03)
        if k <= 0.01:
            continue
        a = _a[i] + 0.25 * t * (0.6 + 0.6 * _SIRA[i])
        p = T @ np.array([_r[i] * math.cos(a), _y[i] * dolu + 0.02 * math.sin(t * 2 + i), _r[i] * math.sin(a), 1.0])
        tane(S, p, 0.021 * float(np.linalg.norm(T[:3, 0])), col, k)
    S.add(("tk_cam", lambda: m_lathe([(0.0, 0.0), (0.46, 0.0), (0.50, 0.06), (0.50, 1.12), (0.44, 1.26), (0.26, 1.34), (0.26, 1.46), (0.31, 1.50)], 72)), T, CAM_)
    S.add(CYL, T @ TRS((0, 1.54, 0), s=(0.32, 0.16, 0.32)), ALUM)
    S.add(CYL, T @ TRS((0, 1.63, 0), s=(0.17, 0.03, 0.17)), KAUCUK)
    S.light(tuple((T @ np.array([0, 0.6, 0.4, 1.0]))[:3]), 2.6, col, 0.9 * kalan)


def kap(S, T):
    """kursun tasima kabi (govde + yaninda kapak)."""
    S.add(("tk_kap", lambda: m_lathe([(0.0, 0.0), (0.86, 0.0), (0.90, 0.05), (0.90, 1.35), (0.86, 1.40), (0.60, 1.40), (0.58, 1.34), (0.58, 0.2), (0.0, 0.2)], 72)), T, KURSUN)
    S.add(("tk_kapak", lambda: m_lathe([(0.0, 0.0), (0.88, 0.0), (0.90, 0.05), (0.90, 0.34), (0.84, 0.42), (0.26, 0.44), (0.22, 0.66), (0.0, 0.68)], 72)),
          T @ TRS((1.55, 0.0, -1.0)), KURSUN)


def kalan_v(t, t0, dur, saat):
    return 0.5 ** (saat * sm(clamp01((t - t0) / dur)) / 6.0)


def sise_sahne(u, t, e0, e1, g0, kalan, fov=44, col=TC):
    S = tezgah()
    sise(S, np.eye(4), t, kalan, col)
    kap(S, TRS((-1.75, 0, -1.15)))
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=4.0), t)


def sh_v1(u, t): return sise_sahne(u, t, (1.5, 1.9, 5.0), (1.1, 1.6, 4.5), (-0.1, 1.05, 0), 1.0)
def sh_v2(u, t): return sise_sahne(u, t, (0.9, 1.2, 3.3), (0.6, 1.1, 3.1), (0, 1.12, 0), kalan_v(t, Z["alti"] - 0.1, 1.3, 6))
def sh_v3(u, t): return sise_sahne(u, t, (-1.6, 1.6, 4.0), (-1.2, 1.5, 3.7), (0, 1.20, 0), 1.0)
def sh_v4(u, t): return sise_sahne(u, t, (1.2, 1.5, 3.9), (0.8, 1.3, 3.5), (0, 1.18, 0), kalan_v(t, Z["peki"] + 0.1, 3.0, 24))


def uretec(S, T, t, kesit=True, oran=0.35):
    """molibden/teknesyum ureteci: kursun govde (kesit), icte cam kolon; turuncu tanecik (Mo) camgobegine (Tc) doner."""
    ar = (math.pi, 2 * math.pi) if kesit else (0.0, 2 * math.pi)
    S.add(TB.mesh("ur_g%d" % kesit, lambda: B.m_kabuk([(1.18, 0.0), (1.25, 0.08), (1.25, 2.5), (1.16, 2.62)], 0.42, *ar, 72)), T, KURSUN)
    S.add(CYL, T @ TRS((0, 0.06, 0), s=(1.15, 0.12, 1.15)), KURSUN)
    if not kesit:
        S.add(CYL, T @ TRS((0, 2.62, 0), s=(1.12, 0.12, 1.12)), KURSUN)
        S.add(CYL, T @ TRS((0, 2.72, 0), s=(0.5, 0.12, 0.5)), ALUM)
    S.add(("ur_tut", lambda: m_tube(np.array([(0.95 * math.cos(a), 2.55 + 0.85 * math.sin(a), -0.35) for a in np.linspace(0, math.pi, 24)]), 0.06, 10)), T, ALUM)
    if kesit:
        S.add(("ur_dol", lambda: m_lathe([(0, 0.0), (0.33, 0.0), (0.33, 1.5), (0.0, 1.5)], 48)), T @ TRS((0, 0.45, 0)), Mat(srgb((172, 166, 152)), 0.95, pat="kagit", scale=3.0, alpha=0.40, cast=False))
        for i in range(_N):
            a, r = _a[i], 0.36 * _r[i] / 0.40
            f = (t * 0.10 + _SIRA[i]) % 1.0
            tc = f < oran
            y = 0.5 + 1.4 * (_y[i] - 0.1) / 0.82
            p = T @ np.array([r * math.cos(a), y, 0.10 + abs(r * math.sin(a)), 1.0])
            tane(S, p, 0.027, TC if tc else MO)
        S.add(("ur_cam", lambda: m_lathe([(0.0, -0.06), (0.40, -0.06), (0.42, 0.0), (0.42, 1.7), (0.16, 1.85), (0.16, 2.0)], 64)), T @ TRS((0, 0.4, 0)), CAM_)
        S.light(tuple((T @ np.array([0, 1.3, 0.9, 1.0]))[:3]), 3.0, (1.0, 0.7, 0.4), 0.7)


def uretec_sahne(u, t, e0, e1, g0, kesit, oran, fov=46, tc_sise=False):
    S = tezgah(((0, 1.2, 0), 6.0))
    uretec(S, np.eye(4), t, kesit, oran)
    if tc_sise:
        sise(S, TRS((2.15, 0, 0.5), s=0.9), t, 1.0)
        S.add(("ur_hort", lambda: m_tube(B.yumusak_yol(np.array([(0, 2.35, 0), (0, 2.95, 0.05), (1.2, 3.1, 0.3), (2.15, 2.4, 0.5), (2.15, 1.45, 0.5)]), 0.5, 8), 0.04, 10)), np.eye(4), Mat(srgb((150, 190, 206)), 0.5))
    return ciz(S, kc(u, e0, e1, g0, fov=fov, dur=3.0), t)


def sh_u1(u, t): return uretec_sahne(u, t, (2.6, 2.6, 7.2), (2.1, 2.3, 6.6), (0, 1.25, 0), False, 0.0)
def sh_u2(u, t): return uretec_sahne(u, t, (1.4, 2.0, 5.4), (1.0, 1.8, 5.0), (0, 1.55, 0), True, 0.02)
def sh_u3(u, t): return uretec_sahne(u, t, (2.8, 2.7, 7.4), (2.4, 2.4, 6.7), (0.75, 1.55, 0), True, 0.10 + 0.45 * sm(clamp01(u / 2.6)), tc_sise=True)


# ----------------------------------------------------------------- hastane: gama kamera
def _goruntu():
    n, out = 22, []
    for i in range(n):
        for j in range(n):
            x, y = (i + 0.5) / n * 2 - 1, (j + 0.5) / n * 2 - 1
            r = math.hypot(x * 1.05, y * 0.95)
            v = math.exp(-((r - 0.45) / 0.17) ** 2) * (0.78 + 0.22 * math.cos(3 * math.atan2(y, x) + 0.6)) + 0.05 * abs(math.sin(i * 7.1 + j * 3.3))
            out.append((x, y, min(1.0, v)))
    return n, out


GOR = _goruntu()


def ekran(S, T, dolu=1.0):
    """monitor: kalp kesitinin halka bicimli gama goruntusu."""
    S.add(BOX, T @ TRS((0, 0, -0.03), s=(1.12, 1.0, 0.05)), doz.KOYU)
    S.add(BOX, T @ TRS((0, -0.62, -0.05), s=(0.10, 0.3, 0.06)), doz.H_GRI)
    n, G_ = GOR
    for k, (x, y, v) in enumerate(G_):
        if (k * 37 % len(G_)) / len(G_) > dolu:
            v = 0.02
        c = (min(1.0, 2.2 * v), max(0.0, min(1.0, 2.0 * v - 0.55)), max(0.0, 2.6 * v - 1.9) + 0.10 * (1 - v))
        S.add(BOX, T @ TRS((x * 0.45, y * 0.45, 0.0), s=(0.9 / n, 0.9 / n, 0.01)), Mat((0.01, 0.01, 0.015), 0.9, emi=tuple(0.80 * q for q in c), cast=False))


def kamera_oda(u, t, e0, e1, g0, g1=None, fov=48, isin=0.0, parla=1.0, mon=True, dolu=1.0):
    S = Sahne()
    doz.hastane(S)
    S.parca_maskesiz = True
    S.exposure = 0.92
    S.ssao = 0.0                                             # tavanda ekran kenari golge izi olmasin
    S.add(("gantri7", doz.m_gantri), TRS((0, 1.15, 0), rz(math.pi / 2)), doz.H_BEYAZ)
    S.add(("gantri_isik", lambda: m_torus(1.0, 0.014, 96, 8)), TRS((0.362, 1.15, 0), rz(math.pi / 2), (0.72, 1.0, 0.72)), Mat((0.2, 0.5, 0.6), 0.5, emi=(0.12, 0.54, 0.66), cast=False))
    S.add(BOX, TRS((0, 0.3, 0), s=(0.62, 0.6, 1.9)), doz.H_BEYAZ)
    S.add(BOX, TRS((1.75, 0.36, 0), s=(1.7, 0.72, 0.5)), doz.H_BEYAZ)
    S.add(BOX, TRS((1.75, 0.08, 0), s=(1.8, 0.16, 0.62)), doz.H_GRI)
    S.add(BOX, TRS((1.05, 0.83, 0), s=(2.5, 0.07, 0.54)), doz.H_MASA)
    S.add(BOX, TRS((0.33, 0.885, 0), s=(0.30, 0.05, 0.36)), Mat(srgb((214, 216, 216)), 0.95))
    doz.insan(S, TRS((2.02, 0.985, 0), rz(math.pi / 2) @ ry(math.pi / 2)), ust=srgb((120, 160, 190)), alt=srgb((120, 160, 190)))
    S.add(("tk_ortu", lambda: m_lathe([(0.0, 0.0), (0.22, 0.02), (0.25, 0.10), (0.24, 0.55), (0.19, 0.98), (0.0, 1.0)], 40)), TRS((1.05, 0.93, 0), rz(-math.pi / 2), (0.80, 1.0, 1.12)), Mat(srgb((206, 214, 218)), 0.95, pat="kagit", scale=4.0))
    for p, s, r in (((0.70, 1.60, 0), (0.62, 0.15, 0.60), 0.0), ((0.70, 1.08, -0.50), (0.62, 0.60, 0.15), 0.0)):   # iki dedektor basligi
        S.add(BOX, TRS(p, s=s), doz.H_BEYAZ)
        q = (0, -0.085, 0) if s[1] < 0.2 else (0, 0, 0.085)
        S.add(BOX, TRS(tuple(np.add(p, q)), s=tuple(0.86 * v if v > 0.2 else 0.03 for v in s)), Mat(srgb((40, 62, 84)), 0.7, emi=(0.02, 0.10 + 0.25 * isin, 0.16 + 0.35 * isin)))
        S.add(BOX, TRS((0.42, p[1], p[2]), s=(0.14, 0.12, 0.12)), doz.H_GRI)
    H = np.array([0.68, 1.135, 0.03])
    tit = 1 + 0.10 * math.sin(t * 7)
    for sz, a in ((0.34, 0.35), (0.16, 0.8), (0.08, 0.9)):
        S.particle(tuple(H), sz * tit, (*TC, a * parla), add=True)
    S.light(tuple(H + [0, 0.15, 0.1]), 1.3, TC, 0.9 * parla)
    if isin > 0:
        for k in range(26):
            f = (t * 1.5 + k * 0.618) % 1.0
            th = (k * 2.399) % (2 * math.pi)
            if k % 2:
                d = np.array([0.20 * math.cos(th), 0.40, 0.20 * math.sin(th)])
            else:
                d = np.array([0.20 * math.cos(th), 0.18 * math.sin(th) - 0.03, -0.46])
            for j in range(5):
                q = f - 0.035 * j
                if 0 < q < 1:
                    tane(S, H + d * q, 0.0085, (0.45, 1.0, 0.18), 1 - j / 5)
    if mon:
        S.add(BOX, TRS((2.35, 0.45, -1.7), s=(1.3, 0.9, 0.6)), doz.H_BEYAZ)
        ekran(S, TRS((2.35, 1.70, -1.6), ry(-0.15)), dolu)
    doz.insan(S, TRS((1.9, 0.0, 1.35) if not mon else (3.05, 0.0, -0.75), ry(-2.3) if not mon else ry(-2.0)), ust=srgb((70, 128, 142)), alt=srgb((60, 108, 124)), onluk=True)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=3.0), t)


def sh_h1(u, t): return kamera_oda(u, t, (4.0, 2.5, 4.8), (3.5, 2.3, 4.3), (0.85, 1.05, -0.3), fov=52)
def sh_h2(u, t): return kamera_oda(u, t, (2.0, 1.9, 2.5), (1.7, 1.8, 2.2), (0.55, 1.12, -0.05), fov=48)
def sh_h3(u, t): return kamera_oda(u, t, (1.9, 1.75, 1.9), (1.6, 1.65, 1.7), (0.62, 1.18, -0.1), fov=48, isin=1.0)
def sh_h4(u, t): return kamera_oda(u, t, (2.5, 1.85, 1.2), (2.42, 1.80, 0.7), (2.35, 1.80, -1.6), fov=50, dolu=clamp01(u / 1.0))
def sh_h5(u, t): return kamera_oda(u, t, (3.6, 2.2, 3.6), (3.2, 2.1, 3.2), (1.15, 1.15, -0.5), fov=52)
def sh_son(u, t): return kamera_oda(u, t, (4.2, 2.6, 4.8), (4.0, 2.5, 4.6), (1.0, 1.05, -0.4), fov=52)


# ----------------------------------------------------------------- saydam vucut
HAYAL = Mat(srgb((92, 150, 196)), 0.6, 0.0, alpha=0.17, emi=(0.015, 0.05, 0.08), cast=False)
KEMIK = Mat(srgb((206, 200, 184)), 0.8, 0.0)


class _Saydam:
    def __init__(self, S): self.S = S
    def add(self, mesh, T, m): self.S.add(mesh, T, HAYAL)


def iskelet(S, parla=0.0):
    m = KEMIK.but(emi=tuple(0.55 * parla * c for c in TC))
    S.add(SPH, TRS((0, 1.68, 0.0), s=(0.070, 0.090, 0.082)), m)
    S.add(SPH, TRS((0, 1.615, 0.030), s=(0.046, 0.042, 0.056)), m)
    for i in range(20):                                      # omurga
        S.add(CYL, TRS((0, 0.97 + i * 0.029, -0.045), s=(0.020, 0.021, 0.020)), m)
    for i in range(8):                                       # kaburgalar (on yani acik yay)
        w = (0.085, 0.105, 0.118, 0.126, 0.130, 0.130, 0.124, 0.112)[i]
        S.add(("isk_kab%d" % i, lambda w=w: m_tube(np.array([(w * math.sin(a), -0.02 * (1 - math.cos(a)), -0.045 + 0.075 * (1 - math.cos(a))) for a in np.linspace(-2.6, 2.6, 40)]), 0.0065, 8)),
              TRS((0, 1.43 - i * 0.034, 0)), m)
    S.add(BOX, TRS((0, 1.33, 0.10), s=(0.022, 0.17, 0.010)), m)
    S.add(("isk_leg", lambda: m_torus(1.0, 0.22, 40, 10)), TRS((0, 0.95, -0.005), rx(0.35), (0.105, 0.09, 0.07)), m)
    for s in (-1, 1):
        S.add(CYL, TRS((0.085 * s, 1.445, 0.02), rz(math.pi / 2), (0.009, 0.16, 0.009)), m)
        for a, b, r in (((0.095, 0.93, 0), (0.095, 0.49, 0.02), 0.019), ((0.095, 0.48, 0.02), (0.095, 0.07, -0.01), 0.015),
                        ((0.172, 1.415, 0), (0.222, 1.135, 0), 0.013), ((0.222, 1.13, 0), (0.222, 0.885, 0.1), 0.010)):
            a, b = np.array(a) * [s, 1, 1], np.array(b) * [s, 1, 1]
            S.add(CYL, align(a, b, r), m)
            for q in (a, b):
                S.add(SPH, TRS(tuple(q), s=r * 1.5), m)


KALP_P = np.array([0.028, 1.335, 0.035])
_HED = [KALP_P] * 5 + [np.array(p) for p in ((0, 1.05, -0.03), (0, 1.2, -0.03), (0.10, 0.95, 0.0), (-0.10, 0.95, 0.0), (0.095, 0.7, 0.0), (-0.095, 0.7, 0.0), (0, 1.66, 0.0))]


def vucut(u, t, e0, e1, g0, g1=None, fov=40, gel=1.0, kalan=1.0, kemik=0.0):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.034, 0.056, 0.104)
    S.bloom, S.bloom_th = 0.40, 1.2
    S.parca_maskesiz = True
    S.shadow = False
    S.sun_dir, S.sun_col = norm((-0.4, 0.7, 0.6)), (1.5, 1.55, 1.65)
    S.sky_zen, S.sky_hor, S.gnd = (0.16, 0.20, 0.30), (0.20, 0.26, 0.38), (0.06, 0.08, 0.12)
    S.add(("vc_taban", lambda: m_lathe([(0, 0), (0.62, 0), (0.66, -0.03), (0.66, -0.08), (0, -0.08)], 72)), np.eye(4), Mat(srgb((52, 68, 92)), 0.9))
    S.add(("vc_halka", lambda: m_torus(0.63, 0.008, 72, 8)), np.eye(4), Mat((0.1, 0.4, 0.5), 0.5, emi=(0.1, 0.6, 0.8), cast=False))
    iskelet(S, kemik)
    at = 1 + 0.06 * math.sin(t * 7.0)
    S.add(SPH, TRS(tuple(KALP_P), rz(0.5), (0.045 * at, 0.058 * at, 0.042 * at)), Mat(srgb((172, 52, 56)), 0.55, emi=tuple(0.35 * gel * kalan * c for c in TC)))
    K0 = np.array([-0.222, 1.13, 0.03])                       # koldan girer
    for i in range(_N):
        k = clamp01((kalan - _SIRA[i]) / 0.03)
        f = clamp01(gel * 1.5 - 0.5 * _SIRA[(i * 7) % _N])
        if k < 0.01 or f <= 0.0:
            continue
        h = _HED[i % len(_HED)] + np.array([_r[i] * math.cos(_a[i]), (_y[i] - 0.5) * 0.45, _r[i] * math.sin(_a[i])]) * (0.19 if i % len(_HED) < 5 else 0.105)
        om = np.array([-0.172, 1.40, 0.02])
        q = K0 + (om - K0) * f / 0.35 if f < 0.35 else om + (h - om) * sm((f - 0.35) / 0.65)
        tane(S, q, 0.0058, TC, k)
    S.particle(tuple(KALP_P), 0.20 * at, (*TC, 0.32 * gel * kalan), add=True)
    doz.insan(_Saydam(S), np.eye(4))
    S.light((0.3, 1.5, 0.8), 2.5, (0.7, 0.9, 1.0), 0.7)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=3.0, near=0.02), t)


def sh_b1(u, t): return vucut(u, t, (0.35, 1.62, 1.75), (0.25, 1.60, 1.6), (0, 1.60, 0), fov=44)
def sh_b2(u, t): return vucut(u, t, (0.8, 1.5, 3.2), (0.4, 1.5, 2.5), (0, 1.42, 0), (0, 1.48, 0), fov=46, gel=sm(clamp01(u / 1.8)), kemik=0.6 * fade(t, Z["kemik"] - 0.3, Z["kemik"] + 0.3))
def sh_b3(u, t): return vucut(u, t, (-0.7, 1.55, 2.6), (-0.4, 1.52, 2.0), (0, 1.48, 0), (0, 1.55, 0), fov=46, kalan=kalan_v(t, Z["kisa"] + 0.3, 3.2, 24), kemik=0.3)


# ----------------------------------------------------------------- reaktor, bolunme, yol
def _kasa(S, T, kapak=1.0):
    S.add(BOX, T @ TRS((0, 1.45, 0), s=(12.6, 2.7, 2.5)), Mat(srgb((196, 202, 206)), 0.75, 0.05, pat="boya", scale=0.4))
    S.add(BOX, T @ TRS((0, 0.75, 0), s=(12.62, 0.35, 2.52)), Mat(srgb((40, 116, 150)), 0.8))


mr.modul = _kasa


def sh_t1(u, t):
    x = mr.tx(u)
    return mr.yol_sahne(t - 22.0, mr.cam_at((x + 27 - 4 * u, 5.5, 19), (x + 1.5, 2.2, 1), 46), x)


def sh_t2(u, t):
    x = mr.tx(u + 1.4)
    return mr.yol_sahne(t - 22.0, mr.cam_at((x + 26 - 5 * u, 23 - 2 * u, 28), (x + 2, 1.5, 0), 44), x)


def sh_r1(u, t): return ck.hav(u, t, (2.4, 4.6, 2.6), (1.8, 4.0, 2.9), (0, 1.6, 0), fov=58, k=1.7)
def sh_r2(u, t): return ia.sh_f1(0.32 + 0.27 * u, t)
def sh_r3(u, t): return ck.hav(u, t, (1.5, 14.6, 4.6), (1.0, 13.2, 3.8), (0, 1.2, 0.9), fov=52, ust=True, k=1.9)


SHOTS = [(-1.0, sh_v1), (Z["alti"] - 0.25, sh_v2), (Z["ama"] - 0.1, sh_h1), (Z["kirk"] - 0.1, sh_h2), (Z["adi"] - 0.1, sh_v3), (Z["amer"] - 0.1, sh_h5),
         (Z["kalp"] - 0.1, sh_b1), (Z["peki"] - 0.1, sh_v4), (Z["madde"] + 0.5, sh_h1), (Z["yola"] - 0.1, sh_u1), (Z["onu"] - 0.1, sh_u2), (Z["mol"] - 0.1, sh_r1),
         (Z["ur"] - 0.15, sh_r2), (Z["onun"] - 0.1, sh_t1), (Z["s66"] - 0.1, sh_t2), (Z["bu2"] - 0.25, sh_u3), (Z["tek"] - 0.1, sh_b2),
         (Z["yay"] - 0.1, sh_h3), (Z["kam"] - 0.1, sh_h4), (Z["kisa"] - 0.1, sh_b3), (Z["reak"] - 0.1, sh_r3), (Z["birkac"] - 0.1, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU MADDENİN YARISI", WHITE, 72, None), ("6 SAATTE KAYBOLUR", AMBER, 84, None)])
    kutu(img, t, Z["ama"], Z["adi"] - 0.1, [("ABD'DE HER GÜN", WHITE, 78, None), ("40.000+ İŞLEM", AMBER, 108, Z["kirk"])])
    kutu(img, t, Z["adi"], Z["amer"] - 0.1, [("ADI", WHITE, 70, None), ("TEKNESYUM-99m", TC2, 96, None)])
    kutu(img, t, Z["amer"], Z["peki"] - 0.1, [("DOE'YE GÖRE", CYAN, 66, None), ("KALP HASTALIĞI", WHITE, 84, Z["kalp"]), ("KANSER TANISI", WHITE, 84, Z["kans"])])
    kutu(img, t, Z["peki"], Z["yola"] - 0.1, [("24 SAATTE KALAN: ≈ %6", TC2, 74, Z["peki"] + 1.0), ("NASIL YETİŞİYOR?", AMBER, 88, Z["madde"] + 0.5)])
    kutu(img, t, Z["yola"], Z["mol"] - 0.1, [("YOLA ÇIKAN", WHITE, 80, None), ("MOLİBDEN-99", MO2, 108, Z["onu"] + 0.4)])
    kutu(img, t, Z["mol"], Z["onun"] - 0.1, [("REAKTÖRDE OLUŞUR", WHITE, 76, None), ("URANYUM BÖLÜNÜNCE", MO2, 78, Z["ur"])])
    kutu(img, t, Z["onun"], Z["bu2"] - 0.35, [("MOLİBDENİN YARI ÖMRÜ", WHITE, 66, None), ("66 SAAT", MO2, 128, Z["s66"])])
    kutu(img, t, Z["bu2"] - 0.25, Z["tek"] - 0.1, [("MOLİBDEN", MO2, 88, None), ("TEKNESYUMA DÖNÜŞÜR", TC2, 74, Z["bu2"] + 0.5)])
    kutu(img, t, Z["tek"], Z["yay"] - 0.1, [("KALBE YA DA KEMİĞE", WHITE, 76, None), ("YÖNLENDİRİLİR", TC2, 88, Z["kemik"])])
    kutu(img, t, Z["yay"], Z["kisa"] - 0.1, [("GAMA IŞINLARI", (184, 255, 116), 88, None), ("GÖRÜNTÜYE DÖNÜŞÜR", WHITE, 74, Z["kam"])])
    kutu(img, t, Z["kisa"], Z["reak"] - 0.1, [("KISA ÖMÜR", WHITE, 92, None), ("DAHA AZ DOZ", AMBER, 108, Z["hasta"])])
    kutu(img, t, Z["reak"], END0, [("REAKTÖRDEN", WHITE, 88, None), ("HASTANEYE", TC2, 108, Z["birkac"])])


K.kur("render_teknesyum_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
