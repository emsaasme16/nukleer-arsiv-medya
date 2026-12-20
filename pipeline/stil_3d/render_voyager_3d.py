#!/usr/bin/env python3
"""Gercekci 3D Short: Voyager'in pili 49 yildir nasil calisiyor? (voyager-pili-49-yildir-nasil-calisir.mp4), 1080x1920,
KALITE=2, 60 fps. Konu: uzayda radyoizotop jeneratoru. 2026-12-20.

Kaynaklar (2026-12-20 acildi ve okundu): NASA, "NASA's Voyager 1 Makes History Reaching One Light-Day From Earth" (18.11.2026);
NASA Voyager FAQ; ABD Enerji Bakanligi, "The History of Nuclear Power in Space" ve "What is a Radioisotope Power System?".
Kullanim: WORK=.. KALITE=2 FPS=60 python render_voyager_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import dunya as DN
import voyager as vy
import atom as AT

NAME = "voyager-pili-49-yildir-nasil-calisir"
K = Kisa(NAME,
         vurgu=["26", "49", "1977'de", "sönük.", "yaramaz.", "üç", "ısı", "elektriğe", "parça", "88", "4", "kapatıyor.", "ışık", "24",
                "atomlardan", "kanalda", "takip"],
         kaynak=[("NASA:", WHITE, F_SB), ("Voyager 1 Makes History Reaching One", MUTED, F_M), ("Light-Day From Earth · Voyager FAQ", MUTED, F_M),
                 ("ABD Enerji Bakanlığı (DOE):", WHITE, F_SB), ("The History of Nuclear Power in Space", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(milyar=zt("milyar"), ama=zt("Ama"), bu2=zt("Bu"), firlat=zt("fırlatılan"), o=zt("O"), panel=zt("Güneş", 2), buy=zt("Bu", 2),
         uc=zt("üç"), plut=zt("Plütonyum"), kendi=zt("kendiliğinden"), jen=zt("Jeneratör", 2), dogru=zt("doğrudan"),
         icinde=zt("İçinde"), amerikan=zt("Amerikan"), yari=zt("yarıya"), yine=zt("Yine"), dort=zt("4"), muh=zt("Mühendisler"),
         birer=zt("birer"), kasim=zt("18"), isik=zt("ışık"), artik=zt("Artık"), saat=zt("24"), yani=zt("Yani"), gucunu=zt("gücünü"))


_SY = np.random.default_rng(31)
_SY = [(norm(np.array((math.cos(a), 0.0, math.sin(a))) * 1.0 + _SY.normal(0, 0.16, 3)), _SY.uniform(0.7, 1.25), _SY.uniform()) for a in np.linspace(0, 2 * math.pi, 46)]
_SYR = rz(0.95) @ rx(0.35)


def samanyolu(S, k=1.0):
    """genis, los gokada seridi + cok hafif mavi dolgu (karanlik uzay tek duze siyah kalmasin)."""
    S.parca_maskesiz = True
    for d, b, c in _SY:
        p = _SYR @ np.asarray(d) * 900.0
        S.particle(tuple(p), 430.0 * b, (0.20 + 0.10 * c, 0.23, 0.36 - 0.08 * c, 0.05 * k), kind=0, add=True)
    for j in range(26):
        a, y = j * 2.39996, 1 - 2 * (j + 0.5) / 26
        q = math.sqrt(1 - y * y)
        S.particle((900 * q * math.cos(a), 900 * y, 900 * q * math.sin(a)), 800.0, (0.10, 0.14, 0.27, 0.035 * k), kind=0, add=True)


def uzay(gunes=(0.5, 0.35, 0.6), kuvvet=2.2, yildiz=1.0):
    """derin uzay: yalniz yildizlar; Gunes yonunden isik."""
    S = Sahne()
    DN.dunya(S, merkez=(0, -9e6, 0), R=1.0, yildiz=yildiz, gunes=gunes)
    S.sun_col = (kuvvet, kuvvet * 0.97, kuvvet * 0.9)
    S.sky_zen, S.sky_hor, S.gnd = (0.07, 0.09, 0.14), (0.09, 0.11, 0.16), (0.05, 0.06, 0.09)
    S.sun_disk = 0.0
    S.amb, S.env = 1.0, 0.8
    S.shadow_box = ((0, 0, 0), 6.5)
    S.ssao_r = 0.25
    S.bloom = 0.5
    samanyolu(S)
    return S


def yildiz_gunes(S, p, s=1.0):
    """cok uzaktaki Gunes: kucuk, parlak nokta."""
    S.particle(p, 2.6 * s, (1.0, 0.90, 0.70, 0.40), kind=0, add=True)
    S.particle(p, 0.75 * s, (1.0, 0.97, 0.9, 1.0), kind=0, add=True)


ANA = rz(0.42) @ rx(0.5)                # arac durusu: canak yukari-one


def _ara(u, t, e0, e1, g0, g1=None, fov=46, R=ANA, gunes=(0.5, 0.45, 0.7), cihaz=(1, 1, 1, 1), kuvvet=2.4, son=None, dur=3.0):
    S = uzay(gunes, kuvvet)
    T = TRS((0, 0, 0), R @ ry(0.05 * u))
    vy.arac(S, T, 0.0, cihaz)
    S.light((4, 3, 6), 14.0, (0.75, 0.85, 1.0), 0.5)
    cam = kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.05, far=2000)
    if son:
        son(S, T, cam)
    return S, T, cam


def sh_a1(u, t):
    S, T, c = _ara(u, t, (-2.6, 1.6, 10.8), (-1.2, 1.5, 9.6), (0.1, 0.75, 0))
    return ciz(S, c, t)


RT = {}


def _rtg(u, t, e0, e1, g0, g1=None, fov=44, **kw):
    S, T, c = _ara(u, t, e0, e1, g0, g1, fov, R=rz(0.12) @ rx(0.25), gunes=(0.35, 0.6, 0.7), kuvvet=4.2, **kw)
    RT["cam"], RT["T"] = c, T
    return ciz(S, c, t)


def sh_r1(u, t): return _rtg(u, t, (3.2, 0.6, 4.2), (2.9, 0.2, 3.2), (2.35, -0.45, 0))
def sh_r2(u, t): return _rtg(u, t, (0.6, 0.9, 4.6), (1.4, 0.5, 4.2), (1.7, -0.65, 0), (2.1, -0.75, 0), fov=50)
def sh_r3(u, t): return _rtg(u, t, (5.2, -0.2, 2.6), (4.0, 0.3, 4.2), (2.75, -0.55, 0), fov=52)


def sh_a2(u, t):
    S, T, c = _ara(u, t, (4.5, -1.5, 8.6), (3.4, -0.8, 8.0), (0, -0.1, 0), R=rz(-0.25) @ rx(0.75))
    return ciz(S, c, t)


def sh_dun(u, t):        # 1977: Dunya'dan uzaklasma
    S = Sahne()
    DN.dunya(S, merkez=(-9.0, -13.0, -34.0), R=13.0, t=t, faz=2.4, gunes=(0.55, 0.45, 0.65), gunes_siddet=15, atm_olcek=1.0)
    S.sun_col = (2.6, 2.5, 2.35)
    S.sky_zen, S.sky_hor, S.gnd = (0.06, 0.08, 0.13), (0.08, 0.11, 0.18), (0.08, 0.14, 0.24)
    S.sun_disk = 0.0
    samanyolu(S)
    S.shadow_box = ((0, 0, 0), 6.5)
    S.ssao_r = 0.25
    d = 2.2 * u / 2.5
    vy.arac(S, TRS((0.9 + 0.25 * d, 1.0 + 0.5 * d, -3.0 + 1.0 * d), rz(0.5) @ rx(0.35) @ ry(0.1 * u)))
    return ciz(S, kc(u, (0, 0.4, 9.5), (0.2, 0.6, 9.8), (0.0, -0.3, 0), fov=52), t)


def sh_gun(u, t):        # Gunes cok sonuk: aracin arkasindan Gunes'e bakis
    S, T, c = _ara(u, t, (3.4, -2.6, 9.8), (2.6, -2.2, 9.2), (0.3, 1.1, 0), R=rx(-0.95) @ rz(-0.2), gunes=(0.28, 0.35, -0.8), kuvvet=2.8)
    yildiz_gunes(S, (-13, 46, -90), 0.8)
    return ciz(S, c, t)


PANEL = Mat(srgb((24, 38, 92)), 0.42, 0.3)


def sh_pan(u, t):        # gunes paneli: cok az isik duser
    S = uzay((0.3, 0.5, -0.5), 0.8)
    S.sky_zen, S.sky_hor, S.gnd = (0.05, 0.065, 0.11), (0.06, 0.08, 0.13), (0.03, 0.04, 0.06)
    T = TRS((0, -0.4, 0), ry(0.45 + 0.03 * u) @ rx(0.75))
    S.add(BOX, T, vy.GRI.but(alpha=0.0))
    S.add(BOX, T @ TRS((0, 0, 0), s=(3.3, 0.05, 5.2)), vy.GRI)
    for i in range(6):
        for j in range(10):
            p = T @ TRS((-1.35 + 0.54 * i, 0.032, -2.34 + 0.52 * j), s=(0.50, 0.012, 0.48))
            S.add(BOX, p, PANEL)
            for k in (-0.15, 0.15):
                S.add(BOX, p @ TRS((k * 2, 0.6, 0), s=(0.02, 0.2, 0.98)), vy.GRI)
    S.light((2.2, 3.5, 2.5), 8.0, (0.6, 0.72, 1.0), 0.45)
    yildiz_gunes(S, (10.5, -4, -90), 0.8)
    return ciz(S, kc(u, (0.6, 3.0, 7.4), (0.2, 2.7, 6.7), (0.1, 0.35, 0), fov=50), t)


def _stud(sis=(0.010, 0.013, 0.022)):
    S = Sahne()
    atom_ortami(S)
    S.bg = sis
    S.bloom = 0.45
    S.bloom_th = 1.1
    return S


def topak(t, cam, isi=1.0, n=1):
    """akkor plutonyum yakit topagi; grafit tabla, koyu oda."""
    S = _stud()
    S.shadow = True
    S.shadow_box = ((0, 0, 0), 3.0)
    S.sun_col = (0.8, 0.85, 1.0)
    S.ssao = 0.8
    S.add(BOX, TRS((0, -1.08, 0), s=(30, 0.5, 30)), Mat(srgb((44, 46, 52)), 0.85, 0.0, pat="beton", scale=0.6))
    for k in range(n):
        x = (k - (n - 1) / 2) * 1.9
        S.add(("vy_topak", lambda: m_lathe([(0.0, -0.8), (0.64, -0.8), (0.72, -0.72), (0.72, 0.72), (0.64, 0.8), (0.0, 0.8)], 72)), TRS((x, 0, 0)),
              Mat((0.16, 0.06, 0.03), 0.85, pat="beton", scale=3.0, emi=(0.62 * isi, 0.115 * isi, 0.010 * isi)))
        S.light((x, 0.4, 1.6), 5.0, (1.0, 0.42, 0.12), 1.6 * isi)
        S.particle((x, 0.1, 0), 2.4, (1.0, 0.36, 0.08, 0.16 * isi), kind=0, add=True)
    return ciz(S, cam, t)


def sh_t1(u, t): return topak(t, kc(u, (1.6, 1.5, 5.4), (1.0, 1.2, 4.6), (0, 0.2, 0), fov=44))


PU = AT.Cekirdek(94, 144, 5)


def _cek(u, t, e0, e1, hiz=1.0):
    """plutonyum-238 cekirdegi: alfa parcaciklari firlar, cekirdek titrer."""
    S = _stud((0.008, 0.012, 0.03))
    R = ry(0.25 * t) @ rx(0.3)
    tit = 0.10 * math.sin(t * 46)
    AT.draw(S, PU.P, PU.isp, (tit, 0, 0), 1.0, R)
    for k in range(3):
        f = (u * 0.75 * hiz + k * 0.36) % 1.08
        d = np.array(norm([(1, 0.55, 0.5), (-0.8, 0.75, 0.55), (0.35, -0.9, 0.6)][k]))
        p = d * (7.0 + 24 * f)
        for j, o in enumerate(((0.8, 0.5, 0), (-0.8, 0.5, 0.2), (0, -0.7, 0.7), (0, 0.1, -0.9))):
            m = AT.PROTON if j % 2 else AT.NEUTRON
            S.add(SPH, TRS(tuple(p + np.array(o))), m.but(emi=tuple(e + g for e, g in zip(m.emi, (0.35, 0.16, 0.05)))))
        for j in range(16):
            S.particle(tuple(p - d * j * 0.9), 2.6 * (1 - j / 18), (1.0, 0.55, 0.2, 0.28 * (1 - j / 16)), kind=0, add=True)
    S.particle((0, 0, 0), 16.0, (1.0, 0.4, 0.12, 0.10 + 0.04 * math.sin(t * 6)), kind=0, add=True)
    AT.dust(S, t, n=90, R=45, a=0.2)
    return ciz(S, kc(u, e0, e1, (0, 0, 0), fov=46), t)


def sh_c1(u, t): return _cek(u, t, (10, 8, 46), (6, 6, 38))
def sh_c2(u, t): return _cek(u, t, (-14, 5, 40), (-10, 4, 33))


KS = {}


def _kes(u, t, e0, e1, g0=(0, 0, 0), g1=None, fov=46, akim=1.0, isi=1.0):
    S = _stud((0.012, 0.015, 0.026))
    S.ssao = 0.7
    S.ssao_r = 0.2
    T = TRS((0, 0, 0), rx(0.10) @ ry(0.05 * math.sin(t * 0.6)))
    vy.rtg_kesit(S, T, t, isi, akim)
    S.light((0.6, 0.4, 1.6), 3.4, (1.0, 0.45, 0.15), 0.7 * isi)
    S.light((-3, 3, 5), 10.0, (0.7, 0.85, 1.0), 0.6)
    S.sun_col = (1.3, 1.25, 1.2)
    c = kc(u, e0, e1, g0, g1, fov=fov)
    KS["cam"], KS["T"] = c, T
    return ciz(S, c, t)


def sh_k1(u, t): return _kes(u, t, (2.4, 2.0, 8.6), (1.7, 1.5, 7.2), akim=0.0)
def sh_k2(u, t): return _kes(u, t, (0.6, 1.0, 5.2), (0.9, 0.7, 4.4), (0.35, 0.1, 0), akim=1.0)
def sh_k3(u, t): return _kes(u, t, (3.4, 3.6, 6.2), (2.2, 3.9, 6.0), (0, 0.1, 0), akim=1.0)
def sh_k4(u, t): return _kes(u, t, (-1.8, 1.6, 8.4), (-0.9, 1.1, 7.2), akim=1.0)


def sh_y1(u, t):         # 88 yil: isi yariya iner
    k = sm((t - Z["yari"] + 0.1) / 1.6)
    return topak(t, kc(u, (-1.8, 1.3, 5.6), (-1.2, 1.2, 5.0), (0, 0.2, 0), fov=44), 1.0 - 0.62 * k)


def sh_cih(u, t):        # cihazlar tek tek kapanir
    s = [1.0 - sm((t - Z["birer"] + 0.05 - d) / 0.2) for d in (-0.55, 0.0, 0.45, 9.0)]
    S, T, c = _ara(u, t, (-3.0, 1.5, 4.4), (-2.7, 1.1, 3.8), (-2.2, -0.35, 0), fov=48, R=rz(0.05) @ rx(0.35), gunes=(-0.2, 0.6, 0.7), cihaz=s, kuvvet=1.9)
    return ciz(S, c, t)


def sh_uzak(u, t):       # bir isik gunu: arac kuculerek uzaklasir
    S, T, c = _ara(u, t, (-2.5, 1.8, 10.0), (-4.5, 3.4, 17.0), (0, 0, 0), (0, 0.4, 0), R=rz(0.3) @ rx(0.9), fov=44)
    yildiz_gunes(S, (36, -30, -90), 0.8)
    return ciz(S, c, t)


def sh_sin(u, t):        # canaktan Dunya yonune giden sinyal halkalari
    R = rz(0.55) @ rx(-0.35)
    def ek(S, T, c):
        for k in range(7):
            f = (u * 0.42 + k / 7) % 1.0
            r = 0.9 + 1.3 * f
            S.add(("vy_halka", lambda: m_torus(1.0, 0.011, 96, 8)), T @ TRS((0, 0.9 + 9.0 * f, 0), s=(r, 1.0, r)),
                  Mat((0.02, 0.05, 0.08), 0.6, emi=(0.2, 0.95, 1.5), alpha=0.85 * math.sin(f * math.pi), add=True, cast=False))
    S, T, c = _ara(u, t, (2.4, -1.0, 12.0), (1.4, -0.4, 11.2), (-1.2, 1.9, 0), R=R, fov=50, son=ek)
    yildiz_gunes(S, (-52, 78, -90), 1.0)
    return ciz(S, c, t)


def sh_gel(u, t):        # Dunya: sinyal 24 saat sonra gelir
    S = Sahne()
    DN.dunya(S, merkez=(0, -3.2, -20.0), R=9.0, t=t, faz=0.6, gunes=(0.7, 0.4, 0.6), gunes_siddet=15)
    S.sun_disk = 0.0
    S.ssao = 0.0
    samanyolu(S)
    d = np.array(norm((0.22, 0.62, 0.70)))
    for k in range(6):
        f = (u * 0.40 + k / 6) % 1.0
        p = np.array((0, -3.2, -20.0)) + d * (9.4 + 15.0 * (1 - f))
        q = p + d * 0.01
        M = align(p, q, 1.0)
        r = 1.1 + 2.2 * (1 - f)
        M[:3, :3] = M[:3, :3] @ np.diag((r, 100.0, r))
        S.add(("vy_halka2", lambda: m_torus(1.0, 0.018, 96, 8)), M,
              Mat((0.02, 0.05, 0.08), 0.6, emi=(0.2, 0.95, 1.5), alpha=0.9 * math.sin(min(f * 1.02, 1) * math.pi) ** 0.6, add=True, cast=False))
    return ciz(S, kc(u, (0, 1.5, 8.0), (0.3, 1.3, 6.8), (0.6, 0.9, -20), fov=56), t)


def sh_a3(u, t):
    S, T, c = _ara(u, t, (-5.0, -0.6, 8.4), (-3.8, -0.2, 7.8), (0.1, 0, 0), R=rz(0.2) @ rx(0.65), gunes=(0.6, 0.5, 0.5))
    return ciz(S, c, t)


def sh_a4(u, t):
    S, T, c = _ara(u, t, (5.6, 3.6, 6.6), (4.6, 3.4, 6.6), (0.3, 0.55, 0), gunes=(0.6, 0.5, 0.5))
    return ciz(S, c, t)


def sh_son(u, t):
    S, T, c = _ara(u, t, (2.2, 1.4, 10.4), (3.2, 1.8, 12.0), (0, 0, 0), dur=4.0)
    return ciz(S, c, t)


SHOTS = [(-1.0, sh_a1), (Z["milyar"] - 0.6, sh_a4), (Z["ama"] - 0.1, sh_r1), (Z["bu2"] - 0.1, sh_a2), (Z["firlat"] - 1.0, sh_dun),
         (Z["o"] - 0.1, sh_gun), (Z["panel"] - 0.1, sh_pan), (Z["buy"] - 0.1, sh_r2), (Z["uc"] - 0.5, sh_r3),
         (Z["plut"] - 0.1, sh_t1), (Z["kendi"] - 0.1, sh_c1), (Z["jen"] - 0.1, sh_k1), (Z["dogru"] - 0.1, sh_k2),
         (Z["icinde"] - 0.1, sh_k3), (Z["amerikan"] - 0.1, sh_c2), (Z["yari"] - 0.5, sh_y1), (Z["yine"] - 0.1, sh_r1),
         (Z["muh"] - 0.1, sh_cih), (Z["kasim"] - 0.1, sh_uzak), (Z["artik"] - 0.1, sh_sin), (Z["saat"] - 0.6, sh_gel),
         (Z["yani"] - 0.1, sh_a3), (Z["gucunu"] - 0.1, sh_k4), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["bu2"] - 0.1, [("26 MİLYAR KM UZAKTA", WHITE, 78, None), ("PİLİ 49 YILDIR", AMBER, 104, None), ("ÇALIŞIYOR", AMBER, 104, None)])
    kutu(img, t, Z["bu2"], Z["o"] - 0.1, [("VOYAGER 1", CYAN, 100, None), ("1977'DE FIRLATILDI", WHITE, 76, Z["firlat"] - 0.9)])
    kutu(img, t, Z["o"], Z["buy"] - 0.1, [("GÜNEŞ ÇOK SÖNÜK", WHITE, 82, None), ("PANEL YETMEZ", AMBER, 88, Z["panel"])])
    kutu(img, t, Z["buy"], Z["plut"] - 0.1, [("3 NÜKLEER JENERATÖR", AMBER, 78, None), ("YAKIT: PLÜTONYUM", WHITE, 70, None)])
    if "cam" in RT:
        k = win(t, Z["uc"] - 0.2, Z["plut"] - 0.2, 0.2)
        for i in range(3):
            p = RT["T"] @ np.array([*vy.rtg_yer(i), 1.0])
            etiket(img, RT["cam"], p[:3], str(i + 1), k * fade(t, Z["uc"] - 0.2 + 0.15 * i, Z["uc"] + 0.15 * i), AMBER, 54, dy=-130)
    kutu(img, t, Z["plut"], Z["jen"] - 0.1, [("PLÜTONYUM-238", AMBER, 92, None), ("BOZUNUR, ISI VERİR", WHITE, 74, Z["kendi"])])
    kutu(img, t, Z["jen"], Z["amerikan"] - 0.1, [("ISI ELEKTRİĞE DÖNER", CYAN, 78, None), ("DÖNEN PARÇA: 0", AMBER, 88, Z["icinde"])])
    if "cam" in KS:
        k = win(t, Z["jen"] + 0.2, Z["icinde"] - 0.2, 0.2)
        for p, s, c in (((0.0, 0.9, 0.42), "SICAK", (255, 150, 90)), ((-1.3, -0.9, 0.3), "SOĞUK", (130, 205, 255))):
            etiket(img, KS["cam"], (KS["T"] @ np.array([*p, 1.0]))[:3], s, k, c, 46)
    kutu(img, t, Z["amerikan"], Z["yine"] - 0.1, [("DOE'YE GÖRE", CYAN, 62, None), ("ISININ YARIYA İNMESİ", WHITE, 72, None), ("88 YIL", AMBER, 120, Z["yari"])])
    kutu(img, t, Z["yine"], Z["kasim"] - 0.1, [("HER YIL -4 WATT", AMBER, 92, None), ("CİHAZLAR KAPATILIYOR", WHITE, 70, Z["muh"])])
    kutu(img, t, Z["kasim"], Z["artik"] - 0.1, [("18 KASIM 2026", CYAN, 76, None), ("1 IŞIK GÜNÜ UZAKTA", AMBER, 82, None)])
    kutu(img, t, Z["artik"], Z["yani"] - 0.1, [("SİNYAL DÜNYA'YA", WHITE, 76, None), ("24 SAATTE GELİYOR", AMBER, 84, None)])
    kutu(img, t, Z["yani"], END0, [("EN UZAK SES", WHITE, 84, None), ("GÜCÜ ATOMDAN", AMBER, 90, Z["gucunu"])])


K.kur("render_voyager_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
