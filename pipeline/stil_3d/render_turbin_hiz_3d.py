#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer santral turbini saniyede kac tur atar? (turbin-saniyede-kac-tur-atar.mp4), 1080x1920, KALITE=2,
60 fps. 2026-12-23 yerel Shorts gorevi (acilis kalibi: somut nesne + kaynakli sayi + "ama").
Kaynak (2026-12-23 acildi ve okundu): ABD NRC, AP1000 Design Control Document Rev. 19, Section 10.2 "Turbine-Generator"
https://www.nrc.gov/docs/ML1117/ML11171A342.pdf ("The turbine is a 1800-rpm, tandem-compound, six-flow, reheat unit with 52-inch
last-stage blades"; "one double-flow, high-pressure turbine ... three double-flow, low-pressure turbines"; Tablo 10.2-2: yuk kalkinca
hiz artar, %101'de vanalar kapanmaya baslar, %110'da acil sistem; Tablo 10.2-4: ana vanalar 0,3 sn).
Hesap: 1800/60 = 30 tur/sn; 30 x 0,3 = 9 tur; 52 inc = 1,32 m. Turbin, vana ve jenerator bicimleri temsili; marka/logo yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_turbin_hiz_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import turbin as TB
import birincil as B
import yakit as YK
import santral, doz
import render_ilk_ampul_3d as ia

NAME = "turbin-saniyede-kac-tur-atar"
K = Kisa(NAME,
         vurgu=["1", "30", "1.800", "alçak", "mile", "jeneratörü", "koparsa?", "hızlanmaya", "%1", "%10'a", "sürer?", "onda", "9", "dizginleyen",
                "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("AP1000 tasarım belgesi, Bölüm 10.2", (206, 218, 234), F_M)], bolum=6)
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), amer=zt("Amerikan"), dak=zt("dakikada"), buhar=zt("Buhar"), sonra=zt("sonra"), hepsi=zt("Hepsi"), mil=zt("Mil"),
         peki=zt("Peki"), kop=zt("koparsa?"), yuk=zt("Yük"), hiz=zt("Hız"), van=zt("vanaları"), artis=zt("Artış"), acil=zt("acil"),
         kap=zt("Vanaların"), san=zt("Saniyenin"), bu=zt("Bu", 3), dokuz=zt("9"), dev=zt("Dev"), bir=zt("saniyeden"))
W0 = 3.9                                                    # gorunen donme hizi (rad/sn; kanat adimindan kucuk, geri donme yanilsamasi yok)
KIRM = (255, 92, 74)
BUH = (0.92, 0.94, 1.0)
ISARET = Mat(srgb((226, 120, 34)), 0.6, 0.1)
KESIK = Mat(srgb((176, 112, 70)), 0.75, 0.2)
VGOV = Mat(srgb((84, 104, 122)), 0.62, 0.3, pat="boya", scale=0.8)
VIC = Mat(srgb((120, 122, 126)), 0.6, 0.8, pat="fircali", scale=1.0)
TIKAC = Mat(srgb((186, 188, 192)), 0.42, 1.0, pat="fircali", scale=2.0)


def salon(sh, isik=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.020, 0.028, 0.042)
    S.sun_dir = norm((-0.45, 0.8, 0.45))
    S.sun_col = (1.35 * isik, 1.33 * isik, 1.36 * isik)
    S.amb, S.env, S.exposure = 0.95, 0.7, 1.12
    S.shadow_box = sh
    S.bloom, S.bloom_th = 0.25, 1.9
    S.parca_maskesiz = True
    return S


# ----------------------------------------------------------------- alcak basinc rotoru (son sira kanat 1,32 m)
HUB = 1.15
SIRA = [(0.75, 0.42, 44), (1.55, 0.62, 44), (2.45, 0.88, 42), (3.5, 1.32, 40)]      # x, kanat boyu, adet


def rotor(S, T, aci, isaret=True, yatak=1):
    S.add(CYL, T @ TRS((0, 0, 0), TB.AX, (0.55, 12.0, 0.55)), TB.ROTOR)
    S.add(TB.mesh("th_gob", lambda: m_lathe([(0.55, -4.1), (HUB * 0.9, -3.8), (HUB, -3.3), (HUB * 0.94, 0.0), (HUB, 3.3), (HUB * 0.9, 3.8), (0.55, 4.1)], 72)),
          T @ TRS((0, 0, 0), TB.AX), TB.ROTOR.but(rough=0.5))
    for sg in (-1, 1):
        for i, (x, L, n) in enumerate(SIRA):
            R = T @ TRS((sg * x, 0, 0), TB.AX @ ry(aci + 0.05 * i))
            S.add(TB.mesh("th_d%d" % i, lambda: TB.m_disk(HUB + 0.07, 0.40)), R, TB.ROTOR.but(rough=0.48))
            S.add(TB.mesh("th_k%d_%d" % (i, sg), lambda L=L, n=n: TB.m_kanat_dizisi(HUB + 0.02, HUB + L, n, 0.27, 0.75 * sg, 0.03)), R, TB.KANAT)
            if isaret and i == 3:                            # boyali tek kanat: donus gozle izlenir
                S.add(BOX, R @ TRS((HUB + L / 2, 0, 0), rx(0.75 * sg), (L + 0.01, 0.285, 0.05)), ISARET)
    for sx in (-5.4, 5.4):                                   # yatak ayaklari
        if yatak:
            S.add(CYL, T @ TRS((sx, 0, 0), TB.AX, (0.95, 0.9, 0.95)), TB.GOVDE)
            S.add(BOX, T @ TRS((sx, -1.65, 0), s=(1.0, 2.6, 2.0)), TB.GOVDE)
        else:                                                # alcak besik: rotor yuzu acik kalir
            S.add(BOX, T @ TRS((sx, -1.75, 0), s=(0.8, 2.4, 1.5)), TB.GOVDE)
            S.add(CYL, T @ TRS((sx * 1.10, 0, 0), TB.AX, (0.78, 0.16, 0.78)), TB.CELIK)


def atolye(u, t, e0, e1, g0, g1, w, fov=46, adam=True, yatak=1):
    S = salon(((0, 0, 0), 9.0))
    y0 = -2.95
    S.add(BOX, TRS((0, y0 - 0.15, 0), s=(60, 0.3, 60)), TB.ZEMIN)
    S.add(BOX, TRS((0, 8, -11), s=(60, 24, 0.4)), TB.DUVAR)
    for k in range(-4, 5):
        S.add(BOX, TRS((k * 5.0, 8, -10.6), s=(0.5, 24, 0.5)), TB.CELIK)
    S.add(BOX, TRS((0, 5.8, -10.4), s=(60, 0.6, 0.6)), TB.SARI)
    rotor(S, np.eye(4), w, yatak=yatak)
    if adam:
        doz.insan(S, TRS((5.1, y0, 3.3), ry(-2.4)), ust=srgb((204, 120, 40)), alt=srgb((44, 56, 84)))
    S.light((-3, 5, 7), 16.0, (1.0, 0.97, 0.9), 0.8)
    S.light((5, 4, 6), 14.0, (0.85, 0.92, 1.0), 0.8)
    cam = kc(u, e0, e1, g0, g1, fov=fov)
    return ciz(S, cam, t), cam


def olcu(img, cam, p, q, txt, a):
    """iki 3B nokta arasi olcu cizgisi + hap etiket."""
    if a <= 0.003:
        return
    P, Q = [np.array(proj(cam, r)) for r in (p, q)]
    ov = img.copy()
    d = (Q - P) / (np.linalg.norm(Q - P) + 1e-6)
    n = np.array([-d[1], d[0]]) * 26
    for c, th in (((10, 16, 30), 16), (AMBER, 8)):
        for a_, b_ in ((P, Q), (P - n, P + n), (Q - n, Q + n)):
            cv2.line(ov, tuple(int(v) for v in a_), tuple(int(v) for v in b_), c, th, cv2.LINE_AA)
    img[:] = blend(img, ov, a)
    m = (P + Q) / 2
    blit(img, pill(txt, F_XB, 54, NAVYTXT, AMBER, padx=26, pady=10, fill=AMBER, fill_a=0.96), int(np.clip(m[0] + 190, 200, 880)), int(m[1]), op=a)


def sh_r1(u, t):
    img, cam = atolye(u, t, (10.9, 2.6, 12.6), (10.2, 2.4, 11.9), (2.5, 1.25, 0), None, 0.30 + 0.12 * u)
    if not NOTXT:
        olcu(img, cam, (3.75, HUB + 0.05, 0.0), (3.75, HUB + 1.32, 0.0), "1,3 metre", fade(u, 0.35, 0.8))
    return img


def sh_r2(u, t): return atolye(u, t, (6.9, 1.2, 5.6), (6.3, 1.0, 5.2), (2.9, 0.2, 0), (2.7, 0.2, 0), W0 * u, 50, adam=False)[0]
def sh_r3(u, t): return atolye(u, t, (15.6, 2.4, 6.4), (14.6, 2.1, 5.6), (3.5, 0.35, 0), None, W0 * u, 46, adam=False, yatak=0)[0]
def sh_r4(u, t): return atolye(u, t, (-7.6, 2.4, 7.8), (-6.8, 2.0, 7.0), (-1.6, 0.0, 0), None, W0 * (u + 0.10 * u * u), 48, adam=False)[0]
def sh_r5(u, t): return atolye(u, t, (-13.4, 3.4, 8.6), (-12.4, 3.0, 7.8), (-2.9, 0.35, 0), None, W0 * u, 46, adam=False, yatak=0)[0]


# ----------------------------------------------------------------- turbin salonu
def buhar_yol(S, pts, u, n, size, k, hiz=0.07, faz=0.0, col=(1.0, 0.84, 0.66)):
    if k <= 0.01:
        return
    for j in range(n):
        s = (u * hiz + j / n + faz) % 1.0
        S.particle(tuple(TB.yol_noktasi(pts, s)), size, (*col, k), add=True)


def hall(u, t, e0, e1, g0, g1, sh, fov=50, buhar=1.0, jen=0.0, el=0.0, alt=False, ap=0.0):
    S = salon(sh)
    TB.turbin_salonu(S, t=t, hiz=1.2, kesit=1.0, jen_kesit=jen, elektron=el, alt=alt)
    buhar_yol(S, TB.yol_buhar_hp(), t, 40, 0.42, 0.8 * buhar)
    for z in (-7.5, 7.5):
        buhar_yol(S, TB.yol_msr(z), t, 24, 0.38, 0.7 * buhar, faz=0.3)
        for i in range(3):
            buhar_yol(S, TB.yol_lp(i, z), t, 18, 0.38, 0.6 * buhar, faz=0.1 * i, col=(0.82, 0.88, 1.0))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, far=900, ap=ap), t)


def sh_h1(u, t): return hall(u, t, (58, 15, 27), (50, 14, 27), (12, -1, 0), (8, -1, 0), ((8, 0, 0), 48), 52)
def sh_hp(u, t):
    S = salon(((-29, 0, 0), 14))
    TB.turbin_salonu(S, t=t, hiz=1.2, kesit=1.0, alt=False)
    buhar_yol(S, TB.yol_buhar_hp(), t, 50, 0.4, 0.9, 0.1)
    for sg in (-1, 1):
        for k in range(60):
            s, a = (t * 0.28 + k / 60) % 1.0, k * 2.399
            r = 1.0 + 0.35 * ((k * 0.37) % 1.0)
            S.particle((-29 + sg * s * 5, math.cos(a) * r, abs(math.sin(a)) * r * 0.6 + 0.3), 0.2, (1.0, 0.8, 0.6, 0.7 * (1 - s * 0.6)), add=True)
    return ciz(S, kc(u, (-19.2, 6.2, 5.0), (-20.4, 5.4, 4.7), (-29.6, 0.2, 0), fov=50, far=900), t)


def sh_lp(u, t): return hall(u, t, (-19, 11.5, 21), (-8, 10.5, 20), (2, -0.6, 0), (10, -0.6, 0), ((6, 0, 0), 30), 54)
def sh_mil(u, t): return hall(u, t, (33.5, 3.4, 8.2), (32.0, 3.0, 7.6), (18.5, 0.2, 0), None, ((20, 0, 0), 24), 52)
def sh_jen(u, t):
    S = salon(((39, 0, 0), 12))
    TB.turbin_salonu(S, t=t, hiz=1.2, kesit=1.0, jen_kesit=2.0, elektron=1.0, alt=False)
    cx, L = sum(TB.JEN_X) / 2, TB.JEN_X[1] - TB.JEN_X[0]
    R = TRS((cx, 0, 0), TB.AX @ ry(t * 1.2 * 3.0))
    S.add(CYL, R @ TRS((0, 0, 0), s=(1.35, L - 1.5, 1.35)), Mat(srgb((112, 116, 122)), 0.55, 0.9, pat="fircali", scale=1.0))
    for k in range(32):                                      # rotor oluklarindaki sargi cubuklari, iki kutup rengi
        a = 2 * math.pi * k / 32
        m = TB.BAKIR if k % 16 not in (0, 1, 2) else (Mat(srgb((178, 58, 48)), 0.6, 0.3) if k < 16 else Mat(srgb((58, 96, 176)), 0.6, 0.3))
        S.add(BOX, R @ TRS((math.cos(a) * 1.35, 0, math.sin(a) * 1.35), ry(-a), (0.10, L - 1.9, 0.13)), m)
    for y in (-(L / 2 - 0.9), L / 2 - 0.9):
        S.add(CYL, R @ TRS((0, y, 0), s=(1.42, 0.5, 1.42)), TB.CELIK)
    return ciz(S, kc(u, (48.6, 5.6, 13.0), (47.4, 5.0, 12.2), (39.6, 0.3, 0), fov=46, far=900), t)


def sh_kes(u, t):
    """buharin butun yollari kesilir: salondaki buhar soner."""
    return hall(u, t, (-52, 13, 21), (-46, 12, 21), (-24, 1.0, 0), (-20, 1.0, 0), ((-22, 0, 0), 34), 54, buhar=1.0 - sm(clamp01((u - 0.2) / 0.7)))


def sh_h2(u, t): return hall(u, t, (60, 20, 33), (54, 21, 35), (8, -1, 0), None, ((8, 0, 0), 48), 52, buhar=0.0)


# ----------------------------------------------------------------- buhar vanasi kesiti (acili vana: buhar soldan girer, asagi cikar)
def buhar_vanasi(S, T, kalk, t, akim=1.0, x_uz=6.5):
    """kalk 1 acik, 0 kapali (tikac yuvada)."""
    ar = (math.pi, 2 * math.pi)                              # -z yarisi durur, +z yuzu acik
    kb = lambda key, pr, th: S.add(TB.mesh(key, lambda: B.m_kabuk(pr, th, *ar, 72)), T, VGOV)
    kb("bv_g", [(1.42 * math.cos(a), 0.12 + 1.22 * math.sin(a)) for a in np.radians(np.linspace(-53, 64, 28))] + [(0.62, 1.42)], 0.20)
    kb("bv_c", [(0.86, -4.6), (0.86, -0.85)], 0.18)
    S.add(TB.mesh("bv_yuva", lambda: B.m_kabuk([(0.84, -0.98), (0.84, -0.66), (0.70, -0.60)], 0.16, *ar, 72)), T @ TRS((0, 0, 0.02)), KESIK)
    # giris borusu (arka yari kabuk) + flans
    S.add(TB.mesh("bv_gir", lambda: TB._kabuk_x([(0.80, 0.0), (0.80, x_uz)], 0.16, math.pi / 2, 1.5 * math.pi)), T @ TRS((-x_uz - 1.18, 0.22, 0)), VGOV)
    S.add(TB.mesh("bv_fl", lambda: TB._kabuk_x([(1.04, 0.0), (1.04, 0.22)], 0.24, math.pi / 2, 1.5 * math.pi)), T @ TRS((-2.6, 0.22, 0)), VGOV)
    S.add(TB.mesh("bv_fl2", lambda: B.m_kabuk([(1.10, -3.0), (1.10, -2.78)], 0.24, *ar, 72)), T, VGOV)
    # tikac + mil + yay + piston
    y = -0.60 + 0.78 * kalk
    S.add(TB.mesh("bv_tik", lambda: m_lathe([(0.0, -0.16), (0.42, -0.12), (0.70, 0.10), (0.70, 0.42), (0.52, 0.56), (0.0, 0.58)], 64)), T @ TRS((0, y, 0)), TIKAC)
    S.add(CYL, T @ TRS((0, y + 1.75, 0), s=(0.13, 2.5, 0.13)), TIKAC)
    S.add(CYL, T @ TRS((0, 1.52, -0.02), s=(0.66, 0.24, 0.66)), TB.CELIK)
    for sx in (-0.72, 0.72):
        S.add(CYL, T @ TRS((sx, 2.75, -0.15), s=(0.09, 2.3, 0.09)), TB.CELIK)
    ust, alt = 3.75, y + 2.35                                # yay: kapaninca uzar, tikaci iter
    S.add(TB.mesh("bv_yay", lambda: YK.m_spring(7, 0.42, 0.065, 1.0)), T @ TRS((0, (ust + alt) / 2, 0), s=(1, ust - alt, 1)), Mat(srgb((206, 104, 40)), 0.5, 0.5))
    S.add(CYL, T @ TRS((0, alt - 0.04, 0), s=(0.54, 0.09, 0.54)), TB.CELIK)
    S.add(CYL, T @ TRS((0, 4.15, -0.02), s=(0.80, 0.8, 0.80)), TB.SARI)
    # buhar tanecikleri
    n = 150
    for j in range(n):
        q = (t * 0.55 + j / n) % 1.0
        a, r = j * 2.399, 0.55 * math.sqrt((j * 0.618) % 1.0)
        if q < 0.55:
            s = q / 0.55
            p = (-x_uz - 1.0 + s * (x_uz + 0.7), 0.22 + r * math.sin(a), -0.1 + 0.5 * r * math.cos(a))
            k = 0.75
        else:
            s = (q - 0.55) / 0.45
            p = (r * math.cos(a) * (1.0 if s > 0.15 else 1.5), -0.45 - 4.0 * s, -0.1 + 0.5 * r * math.sin(a))
            k = 0.75 * akim
        S.particle(tuple((T @ np.array([*p, 1.0]))[:3]), 0.20, (1.0, 0.86, 0.70, 0.62 * k), add=True)


def vana_sahne(u, t, e0, e1, g0, g1, kalk, akim, fov=48, iki=False):
    S = salon(((0, 0, 0), 9.0))
    S.exposure = 0.92                                        # acik duvarli sahne: komsu planlarla parlaklik esit
    S.add(BOX, TRS((0, -4.75, 0), s=(60, 0.3, 60)), TB.ZEMIN)
    S.add(BOX, TRS((0, 8, -9), s=(60, 30, 0.4)), TB.DUVAR)
    for k in range(-4, 5):
        S.add(BOX, TRS((k * 5.0 + 1.5, 8, -8.6), s=(0.5, 30, 0.5)), TB.CELIK)
    B.boru(S, "th_ark", [(-20, 3.6, -6.5), (20, 3.6, -6.5)], 0.42, TB.YALITIM)
    buhar_vanasi(S, np.eye(4), kalk, t, akim)
    if iki:
        for x in (4.6, 9.2):
            buhar_vanasi(S, TRS((x, 0, -2.2)), kalk, t + x, akim, x_uz=1.6)
    S.light((-3, 4, 6), 14.0, (1.0, 0.96, 0.9), 0.9)
    S.light((3, 2, 6), 12.0, (0.85, 0.92, 1.0), 0.8)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_v1(u, t):                                             # %1: vanalar kapanmaya baslar (yavas kisilma)
    k = 1.0 - 0.45 * sm(clamp01((u - (Z["van"] - Z["hiz"]) + 0.2) / 1.3))
    return vana_sahne(u, t, (-3.4, 2.0, 9.6), (-2.8, 1.8, 9.0), (-0.5, 0.5, 0), None, k, 0.45 + 0.55 * k)


def sh_v2(u, t):                                             # tikac yakin
    k = 0.55 - 0.15 * sm(clamp01(u / 1.6))
    return vana_sahne(u, t, (-1.9, 1.5, 5.0), (-1.4, 1.2, 4.7), (0, -0.1, 0), None, k, k, 46)


def sh_v3(u, t):                                             # acil sistem: uc vana birden kapanir
    k = 0.8 * (1.0 - sm(clamp01((u - (Z["acil"] - Z["artis"]) + 0.1) / 0.30)))
    return vana_sahne(u, t, (-1.6, 3.0, 12.6), (0.4, 2.8, 12.0), (3.2, 0.2, -1), None, k, k, 52, iki=True)


def sh_v4(u, t):                                             # 0,3 sn: gercek hizda kapanma, iki kez
    v = u - 0.35
    k = 1.0 - clamp01(v / 0.30) if v < 1.15 else (sm(clamp01((v - 1.15) / 0.4)) if v < 1.75 else 1.0 - clamp01((v - 1.75) / 0.30))
    return vana_sahne(u, t, (2.9, 2.2, 8.4), (2.5, 2.0, 8.0), (0.0, 0.7, 0), None, k, k, 48)


def sh_v5(u, t):                                             # saniyenin onda ucu: yakin
    k = 1.0 - clamp01((u - 0.45) / 0.30)
    return vana_sahne(u, t, (1.7, 0.9, 5.2), (1.4, 0.8, 4.9), (0, -0.15, 0), None, k, k, 46)


def sh_v6(u, t):
    return vana_sahne(u, t, (-2.6, 2.6, 10.2), (-2.0, 2.4, 9.6), (0.0, 0.8, 0), None, 0.0, 0.0)


# ----------------------------------------------------------------- elektrik hatti kopar
_KOP = [0.0]


def _teller(S, t, n=6, d=150.0, h=32.0):
    v = t - _KOP[0]
    for i in range(n):
        santral.pylon(S, TRS((30, 0, 120 - d * i), ry(0.0)), h)
        if i == n - 1:
            break
        for j, (y, x) in enumerate(((0.72 * h, 8.6), (0.72 * h, -8.6), (0.88 * h, 6.6), (0.88 * h, -6.6))):
            if i == 0 and v > 0 and j != 1:                  # ilk aciklikta uc tel kopar ve duser
                q = sm(clamp01(v / 0.9))
                for (z0, sg) in ((120.0, -1.0), (120.0 - d, 1.0)):
                    p = []
                    for s in np.linspace(0, 1, 15):
                        a0, a1 = np.array([0, -7.0 * 4 * s * .5 * (1 - s * .5), sg * d * s * .5]), np.array([1.5 * math.sin(3 * s), -(y - 1.0) * min(1.0, s * 1.7), sg * (13 * s + 24 * max(0, s - .6))])
                        p.append(a0 * (1 - q) + a1 * q)
                    S.add(("kop_%d_%d_%d" % (j, int(sg), int(q * 400)), lambda p=p: m_tube(np.array(p), 0.12, 6)), TRS((30 + x, y - 0.6, z0)), ia.CL.CELIK)
                if v < 0.35:
                    S.particle((30 + x, y - 7, 120 - d / 2), 5.0 * (1 - v / 0.35) + 0.5, (0.7, 0.85, 1.0, 0.9), add=True)
                continue
            p = [(0, -7.0 * 4 * s * (1 - s), -d * s) for s in np.linspace(0, 1, 21)]
            S.add(("il_tel", lambda: m_tube(np.array(p), 0.09, 6)), TRS((30 + x, y - 0.6, 120 - d * i)), ia.CL.CELIK)
            if v < 0:
                for q in range(3):
                    s = (t * 0.55 + q / 3 + i * 0.31) % 1.0
                    S.particle((30 + x, y - 0.6 - 28 * s * (1 - s), 120 - d * (i + s)), 2.4, (0.35, 0.85, 1.0, 0.75), add=True)


ia._teller = _teller


def sh_e1(u, t):
    _KOP[0] = Z["kop"] - 0.35
    return ia.seb(u, t, (54, 15, 188), (50, 16, 180), (30, 17, 40), None, fov=54)


SHOTS = [(-1.0, sh_r1), (Z["ama"] - 0.1, sh_r2), (Z["amer"] - 0.1, sh_h1), (Z["dak"] - 0.1, sh_r3), (Z["buhar"] - 0.1, sh_hp), (Z["sonra"] - 0.1, sh_lp),
         (Z["hepsi"] - 0.1, sh_mil), (Z["mil"] - 0.1, sh_jen), (Z["peki"] - 0.1, sh_e1), (Z["yuk"] - 0.1, sh_r4), (Z["hiz"] - 0.1, sh_v1),
         (Z["van"] + 0.55, sh_v2), (Z["artis"] - 0.1, sh_v3), (Z["acil"] + 0.9, sh_kes), (Z["kap"] - 0.1, sh_v4), (Z["san"] - 0.1, sh_v5),
         (Z["bu"] - 0.1, sh_r5), (Z["dev"] - 0.1, sh_h2), (Z["bir"] - 0.3, sh_v6)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU KANAT", WHITE, 84, None), ("1 METREDEN UZUN", AMBER, 88, None)])
    kutu(img, t, Z["ama"], Z["amer"] - 0.1, [("AMA SANİYEDE", WHITE, 78, None), ("30 TUR", AMBER, 150, Z["ama"] + 0.5)])
    kutu(img, t, Z["amer"], Z["dak"] - 0.1, [("NRC TASARIM BELGESİ", CYAN, 64, None), ("AP1000 TÜRBİNİ", WHITE, 70, Z["amer"] + 1.0)])
    kutu(img, t, Z["dak"], Z["buhar"] - 0.1, [("DAKİKADA", WHITE, 78, None), ("1.800 DEVİR", AMBER, 124, Z["dak"] + 0.4)])
    kutu(img, t, Z["buhar"], Z["sonra"] - 0.1, [("1 YÜKSEK BASINÇ", AMBER, 80, None), ("TÜRBİNİ", WHITE, 76, None)])
    kutu(img, t, Z["sonra"], Z["hepsi"] - 0.1, [("3 ALÇAK BASINÇ", CYAN, 84, None), ("TÜRBİNİ", WHITE, 76, None)])
    kutu(img, t, Z["hepsi"], Z["mil"] - 0.1, [("HEPSİ", WHITE, 80, None), ("TEK MİLDE", AMBER, 112, Z["hepsi"] + 0.35)])
    kutu(img, t, Z["mil"], Z["peki"] - 0.1, [("MİL DÖNER", WHITE, 80, None), ("ELEKTRİK ÜRETİLİR", CYAN, 80, Z["mil"] + 0.4)])
    kutu(img, t, Z["peki"], Z["yuk"] - 0.1, [("ELEKTRİK HATTI", WHITE, 80, None), ("KOPARSA?", KIRM, 124, Z["kop"] - 0.2)])
    kutu(img, t, Z["yuk"], Z["hiz"] - 0.1, [("YÜK KALKAR", WHITE, 80, None), ("TÜRBİN HIZLANIR", KIRM, 88, Z["yuk"] + 0.8)])
    kutu(img, t, Z["hiz"], Z["artis"] - 0.1, [("HIZ +%1", AMBER, 124, None), ("VANALAR KAPANMAYA BAŞLAR", WHITE, 56, Z["van"] - 0.1)])
    kutu(img, t, Z["artis"], Z["kap"] - 0.1, [("HIZ +%10", KIRM, 124, None), ("ACİL SİSTEM BUHARI KESER", WHITE, 58, Z["acil"] - 0.1)])
    kutu(img, t, Z["kap"], Z["bu"] - 0.1, [("KAPANMA SÜRESİ", WHITE, 78, None), ("0,3 SANİYE", AMBER, 128, Z["san"])])
    kutu(img, t, Z["bu"], Z["dev"] - 0.1, [("0,3 SANİYEDE", WHITE, 80, None), ("YALNIZ 9 TUR", AMBER, 112, Z["dokuz"] - 0.1)])
    kutu(img, t, Z["dev"], END0, [("DEV TÜRBİNİ", WHITE, 84, None), ("VANALAR DİZGİNLER", AMBER, 84, Z["dev"] + 0.7)])


K.kur("render_turbin_hiz_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
