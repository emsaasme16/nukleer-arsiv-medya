#!/usr/bin/env python3
"""Gercekci 3D Short: Bir denizalti tek yakitla Dunya'yi kac kez dolasir? (denizalti-tek-yakitla-dunyayi-kac-kez-dolasir.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-20.
Kaynaklar (2026-12-20 acildi ve okundu): ABD Enerji Bakanligi / NNSA, "Powering the Navy"; Dunya Nukleer Birligi,
"Nuclear-Powered Ships"; NASA, "Facts About Earth" (ekvator capi 12.756 km -> cevre ~40.000 km).
Hesap: 1 milyon mil = 1,6 milyon km / 40.074 km = ~40 tur; 62.000 mil = ~100.000 km = ~2,5 tur.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_denizalti_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import dunya as DN
import atom as AT
import denizalti as dz

NAME = "denizalti-tek-yakitla-dunyayi-kac-kez-dolasir"
K = Kisa(NAME,
         vurgu=["40", "buçuk", "1955'te", "100", "milyon", "güç", "reaktörü", "ısıtır.", "pervaneyi.", "hava", "istemez.", "yüzeye", "40", "onlarca", "kanalda", "takip"],
         kaynak=[("ABD Enerji Bakanlığı (NNSA):", WHITE, F_SB), ("Powering the Navy", MUTED, F_M), ("Dünya Nükleer Birliği (WNA):", WHITE, F_SB),
                 ("Nuclear-Powered Ships", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(dunya=zt("Dünya'nın"), kirk=zt("40"), ama=zt("Ama"), yalniz=zt("yalnız"), ilk=zt("İlk"), tarih=zt("1955'te"), amer=zt("Amerikan"), yuz=zt("100"),
         bugun=zt("Bugünküler"), bir=zt("1"), peki=zt("Peki"), govde=zt("Gövdenin"), basinc=zt("basınçlı"), uran=zt("Uranyum"), suyu=zt("suyu"), isi=zt("Bu", 2) if False else zt("ısı"),
         turbin=zt("türbini"), perv=zt("türbin"), dizel=zt("Dizel"), istemez=zt("Reaktör", 2) if False else zt("istemez."), buyuz=zt("yüzden"),
         yuzeye=zt("yüzeye"), wna=zt("Nükleer", 2), otuz=zt("30"), yani=zt("Yani"), onlarca=zt("onlarca"))


# ------------------------------------------------------------------ su alti
_RD = np.random.default_rng(6)


def deniz_alti(t, dens=0.016, isik=1.0, taban=True):
    S = Sahne()
    rk.ortam_su(S, dens=dens, caus=0.55, cscale=9.0)
    S.fog_col = (0.010 * isik, 0.085 * isik, 0.140 * isik)
    S.bg = tuple(S.fog_col)
    S.sun_dir = norm((0.25, 1.0, 0.35))
    S.sun_col = (1.25 * isik, 1.65 * isik, 1.8 * isik)
    S.sky_zen, S.sky_hor, S.gnd = (0.12, 0.34, 0.46), (0.05, 0.18, 0.27), (0.02, 0.06, 0.09)
    S.shadow_box = ((-2, 0, 0), 26.0)
    S.ssao = 0.0
    S.parca_maskesiz = True
    S.bloom = 0.35
    if taban:
        S.add(("dz_taban", _taban), TRS(((-t * 3.0) % 60.0 - 30.0, -17.0, 0)), Mat(srgb((112, 116, 104)), 0.95, pat="beton", scale=0.25, cast=False))
    for k in range(9):                    # yuzeyden inen isik huzmeleri
        x = -26 + k * 6.5 + 1.5 * math.sin(t * 0.3 + k)
        for j in range(10):
            S.particle((x - j * 1.1, 20 - j * 3.2, -12 - 3 * (k % 3)), 4.6 - 0.15 * j, (0.35, 0.75, 0.85, 0.022 * isik * (1 - j / 11) * (1 + 0.4 * math.sin(t * 0.8 + k * 2))), kind=0, add=True)
    for k in range(90):                   # asili parcaciklar: ileri hareket hissi
        p = _PB[k]
        x = (p[0] - t * 3.0 * p[3]) % 60.0 - 30.0
        S.particle((x, p[1], p[2]), 0.07, (0.7, 0.9, 0.95, 0.35), kind=2)
    return S


_PB = np.stack([_RD.uniform(0, 60, 90), _RD.uniform(-11, 11, 90), _RD.uniform(-9, 11, 90), _RD.uniform(0.7, 1.2, 90)], 1)


def _taban():
    n, m = 150, 70
    xs, zs = np.linspace(-95, 95, n), np.linspace(-70, 40, m)
    X, Zz = np.meshgrid(xs, zs, indexing="ij")
    xp = X % 60.0
    c, s = np.cos(2 * np.pi * xp / 60) * 9.55, np.sin(2 * np.pi * xp / 60) * 9.55      # 60 birimde dikissiz tekrar
    Y = 5.0 * g3(np.stack([c * 0.16 + 5, s * 0.16 + 3, Zz * 0.08], -1), 1.0, 2) + 0.5 * g3(np.stack([c * 0.4, s * 0.4, Zz * 0.22], -1), 1.0, 2)
    P = np.stack([X, Y, Zz], -1)
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    V = np.concatenate([P, N], -1)
    a, b, c_, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, c_, b, a, d, c_], 2).reshape(-1, 6).astype(np.float32)


def iz(S, t, T, n=40, k=1.0):
    """pervane arkasinda kabarcikli iz."""
    for i in range(n):
        f = (t * 0.5 + i / n) % 1.0
        a = i * 2.4 + t * 2
        r = 0.5 + 1.3 * f
        p = (T @ np.array([-20.8 - 12 * f, r * math.cos(a), r * math.sin(a), 1.0]))[:3]
        S.particle(tuple(p), 0.5 + 1.6 * f, (0.75, 0.92, 0.98, 0.16 * k * (1 - f)), kind=1, seed=i, rot=a)


def alt(u, t, e0, e1, g0, g1=None, fov=50, dur=3.0, dens=0.016, isik=1.0, kay=0.0):
    S = deniz_alti(t, dens, isik)
    T = TRS((kay * u, 0.18 * math.sin(t * 0.7), 0), rz(0.012 * math.sin(t * 0.5)))
    dz.denizalti(S, T, t, hiz=3.0)
    iz(S, t, T)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.1, far=900), t)


def sh_a1(u, t): return alt(u, t, (33, -3.0, 22), (28, -2.0, 24), (4, 0.6, 0), (2, 0.6, 0), fov=52, dur=4.5)
def sh_a2(u, t): return alt(u, t, (26, 5.5, 13), (23, 4.0, 15), (8, 2.4, 0), fov=52)
def sh_p1(u, t): return alt(u, t, (14, -9.5, 18), (8, -8.5, 20), (-1, 0.6, 0), fov=54)
def sh_s1(u, t): return alt(u, t, (-34, 4.0, 13), (-32, 3.0, 11), (-16, 0, 0), fov=48)
def sh_u1(u, t): return alt(u, t, (-6, 11, 27), (0, 8.5, 30), (-1, 1.0, 0), fov=52, dur=4.0)
def sh_u2(u, t): return alt(u, t, (25, 1.2, -16), (22, 1.8, -20), (3, 0.6, 0), fov=52)
def sh_z1(u, t): return alt(u, t, (-26, 7.0, 22), (-32, 9.0, 24), (0, 0.5, 0), (4, 0.5, 0), fov=52, kay=2.4)
def sh_son(u, t): return alt(u, t, (30, 4.0, 26), (28, 5.0, 30), (2, 0.5, 0), fov=52, dur=4.0)


# ------------------------------------------------------------------ Dunya ve turlar
def tur_say(t):
    if t < Z["ama"]:
        return 40 * sm((t - Z["dunya"]) / (Z["ama"] - 0.9 - Z["dunya"]))
    return 2.5 * sm((t - Z["ama"] - 0.1) / (Z["ilk"] - 1.0 - Z["ama"]))


def yer(u, t, e0, e1, g, n, R_=10.0):
    S = Sahne()
    DN.dunya(S, merkez=(0, 0, 0), R=R_, t=t, faz=4.1, gunes=(0.45, 0.45, 0.78), gunes_siddet=14)
    S.sun_col = (2.2, 2.1, 2.0)
    S.sun_disk = 0.0
    S.parca_maskesiz = True
    S.ssao = 0.0
    S.bloom = 0.18
    S.shadow = False
    tam = int(n)
    EG = rz(0.36) @ rx(0.32)
    aralik = 0.30 if n > 3 or t < Z["ama"] else 0.62
    for k in range(tam + 1):
        h = (k - (20 if t < Z["ama"] else 1)) * aralik * 1.0
        r = math.sqrt(max(0.1, (R_ * 1.022) ** 2 - h * h))
        son = k == tam
        f = (n - tam) if son else 1.0
        if f <= 0.01:
            continue
        m = Mat((0.4, 0.2, 0.05), 0.6, emi=((0.75, 0.38, 0.08) if son else (0.48, 0.23, 0.05)), cast=False)
        kal = 0.055 if t < Z["ama"] else 0.11
        if son:
            adim = max(2, int(48 * f))
            key = ("dz_yay_%d" % adim) + ("i" if t >= Z["ama"] else "")
            S.add((key, lambda a=adim, q=kal: m_tube(np.array([(math.cos(2 * math.pi * j / 48), 0, math.sin(2 * math.pi * j / 48)) for j in range(a + 1)]), q / 10, 8)),
                  TRS((0, 0, 0), EG) @ TRS((0, h, 0), s=(r, 10.0, r)), m)
            a = 2 * math.pi * f
            p = (EG @ np.array([r * math.cos(a), h, r * math.sin(a)]))
            S.particle(tuple(p), 1.5, (1.0, 0.72, 0.30, 0.8), kind=0, add=True)
            S.particle(tuple(p), 0.5, (1.0, 0.95, 0.8, 1.0), kind=0, add=True)
        else:
            S.add(("dz_tur%.3f" % kal, lambda q=kal: m_torus(1.0, q / 10, 160, 8)), TRS((0, 0, 0), EG) @ TRS((0, h, 0), s=(r, 10.0, r)), m)
    return ciz(S, kc(u, e0, e1, g, fov=46, near=0.5, far=4000), t)


def sh_e1(u, t): return yer(u, t, (6, 8, 34), (1, 7, 36), (0, 3.4, 0), tur_say(t))
def sh_e2(u, t): return yer(u, t, (-6, 5, 35), (-2, 4, 33), (0, 3.4, 0), tur_say(t))


# ------------------------------------------------------------------ yuzey
def _dalga_yuzey(t):
    n, m = 170, 130
    xs, zs = np.linspace(-70, 60, n), np.linspace(-95, 45, m)
    X, Zz = np.meshgrid(xs, zs, indexing="ij")
    Y = 0.30 * np.sin(X * 0.22 + t * 1.1 + 0.5 * np.sin(Zz * 0.11)) + 0.20 * np.sin(Zz * 0.34 - t * 1.3 + X * 0.10) + 0.12 * np.sin(X * 0.7 + Zz * 0.5 + t * 2.1)
    r = np.sqrt(((X - 17) / 4.5) ** 2 + (Zz / 3.2) ** 2)
    Y = Y + 0.7 * np.exp(-(r - 1.0) ** 2 * 3) * (X < 22)
    P = np.stack([X, Y, Zz], -1)
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    V = np.concatenate([P, N], -1)
    a, b, c_, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, c_, b, a, d, c_], 2).reshape(-1, 6).astype(np.float32)


def yuzey(u, t, e0, e1, g0, g1=None, fov=46, dur=3.5):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((-0.55, 0.42, 0.55))
    S.sun_col = (2.3, 2.1, 1.85)
    S.exposure = 0.78
    S.ssao = 0.0
    S.bloom, S.bloom_th = 0.2, 2.5
    S.parca_maskesiz = True
    S.fog = (0.0035, 0.01, 0.0, 0.6)
    S.shadow_box = ((0, 0, 0), 26.0)
    MAV = Mat(srgb((18, 62, 84)), 0.34, 0.0, pat="su", scale=0.5)
    S.add(BOX, TRS((0, -1.15, 0), s=(3000, 0.1, 3000)), MAV)
    for k in range(5):                   # yavas yukselip alcalan dalga sirtlari (onceden kurulmus agdan, kaydirma ile)
        pass
    S.add(("dz_deniz", lambda: _dalga_yuzey(0.0)), TRS((-(t * 2.2) % 28.56 - 14.0, -0.62 + 0.06 * math.sin(t), 0), s=(1.6, 1, 1.5)), MAV)
    T = TRS((0, -0.35 + 0.12 * math.sin(t * 0.9), 0), rz(0.012 * math.sin(t * 0.8)))
    dz.denizalti(S, T, t, hiz=2.0)
    for k in range(110):                 # burun ve bordada kopuk
        f = (t * 0.30 + k / 110) % 1.0
        sg = 1 if k % 2 else -1
        x = 17.2 - 40 * f
        z = sg * (0.9 + 1.4 * min(1, f * 5) + 2.6 * f + 0.4 * math.sin(k * 3.1))
        S.particle((x, -0.25 + 0.35 * math.exp(-f * 9), z), 0.9 + 1.5 * f, (0.90, 0.94, 0.96, 0.34 * (1 - f)), kind=1, seed=k, rot=k)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.2, far=4000), t)


def sh_y1(u, t): return yuzey(u, t, (31, 5.0, 20), (27, 4.4, 23), (3, 1.4, 0), fov=50)


# ------------------------------------------------------------------ kalp, karsilastirma sutunlari
def stud(sis=(0.010, 0.013, 0.020)):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = sis
    S.sky_zen, S.sky_hor, S.gnd = (0.16, 0.18, 0.22), (0.20, 0.22, 0.27), (0.06, 0.06, 0.07)
    S.sun_dir = norm((-0.4, 0.8, 0.55))
    S.sun_col = (1.3, 1.3, 1.35)
    S.parca_maskesiz = True
    S.shadow_box = ((0, 0, 0), 5.0)
    S.bloom = 0.4
    return S


ZEM = Mat(srgb((54, 58, 66)), 0.92, pat="beton", scale=0.5)


def kalp(u, t, e0, e1, g0, g1=None, isi=1.0, fov=44, dur=3.0):
    S = stud()
    S.add(BOX, TRS((0, -1.72, 0), s=(40, 0.2, 40)), ZEM)
    dz.reaktor(S, TRS((0, 0, 0), ry(0.10 * math.sin(t * 0.4))), t, isi)
    for k in range(26):
        f = (t * 0.45 + k / 26) % 1.0
        a = k * 2.4
        S.particle((0.55 * math.cos(a), -0.8 + 1.6 * f, 0.30 * abs(math.sin(a))), 0.045, (0.8, 0.93, 1.0, 0.45 * math.sin(f * math.pi)), kind=2)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def sh_k1(u, t): return kalp(u, t, (1.9, 1.7, 6.8), (1.2, 1.2, 6.0), (0, 0.35, 0))
def sh_k2(u, t): return kalp(u, t, (-2.0, 1.7, 6.4), (-1.0, 1.1, 5.6), (0, 0.0, 0), fov=46)
def sh_k3(u, t): return kalp(u, t, (-2.6, 2.4, 5.6), (-1.6, 2.0, 5.2), (0, 0.1, 0), dur=4.0)
def sh_k4(u, t): return kalp(u, t, (1.7, 1.0, 5.4), (0.8, 0.6, 6.4), (0, 0.0, 0), fov=46)


KB = {}


def sutun(u, t, e0, e1, g0, g1, dur=3.0):
    """iki sutun: 100 bin km (1 kup) ve 1,6 milyon km (16 kup)."""
    S = stud((0.012, 0.016, 0.026))
    S.shadow_box = ((0, 4.0, 0), 11.0)
    S.add(BOX, TRS((0, -0.1, 0), s=(60, 0.2, 60)), ZEM)
    n = 16 * sm((t - Z["bugun"] - 0.1) / 2.4)
    S.add(BOX, TRS((-1.15, 0.31, 0), s=(1.05, 0.56, 1.05)), Mat(srgb((96, 150, 200)), 0.6, emi=(0.02, 0.06, 0.10)))
    for k in range(16):
        a = clamp01(n - k)
        if a <= 0.01:
            continue
        S.add(BOX, TRS((1.15, 0.31 + 0.60 * k + 0.9 * (1 - a), 0), s=(1.05 * a, 0.56 * a, 1.05 * a)), Mat(srgb((232, 146, 52)), 0.6, emi=(0.12, 0.05, 0.01)))
    S.light((3.5, 6.0, 4.5), 12.0, (1.0, 0.9, 0.75), 0.9)
    c = kc(u, e0, e1, g0, g1, fov=50, dur=dur)
    KB["cam"] = c
    return ciz(S, c, t)


def sh_c1(u, t): return sutun(u, t, (-2.6, 1.9, 5.8), (-1.8, 1.7, 5.0), (-1.15, 0.5, 0), (-1.15, 0.5, 0))
def sh_c2(u, t): return sutun(u, t, (-2.0, 2.5, 10.0), (1.6, 6.8, 20.5), (0, 2.0, 0), (0, 6.5, 0), dur=3.9)


# ------------------------------------------------------------------ govde kesiti
KS = {}


def kesit(u, t, e0, e1, g0, g1=None, fov=46, buhar=1.0, dur=3.0):
    S = deniz_alti(t, 0.010, 0.75, taban=True)
    S.caus = (0.0, 1.0, 0.0, -100.0)
    T = TRS((0, 0.06 * math.sin(t * 0.7), 0))
    dz.denizalti(S, T, t, kesik=True, hiz=3.0)
    dz.makine(S, T, t, 1.0, buhar)
    for x in (-7.0, -3.5, 1.2, 4.8):
        S.light((x, 1.5, 2.6), 5.5, (1.0, 0.93, 0.82), 1.5)
    c = kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.1, far=900)
    KS["cam"], KS["T"] = c, T
    return ciz(S, c, t)


def sh_g1(u, t): return kesit(u, t, (7, 4.5, 25), (5, 2.6, 15), (0.5, 0.3, 0), (3.0, 0.1, 0), fov=52, buhar=0.0)
def sh_g2(u, t): return kesit(u, t, (4.2, 1.6, 7.4), (2.8, 1.5, 7.8), (3.0, 0.15, 0), fov=50)
def sh_g3(u, t): return kesit(u, t, (-2.6, 1.8, 7.6), (-4.0, 1.4, 7.0), (-4.2, 0.1, 0), fov=50)


# ------------------------------------------------------------------ bolunme
_SRC, _DST, _GRP, _ISP, _CAP = AT.compound_split()


def sh_f1(u, t):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.008, 0.012, 0.028)
    S.parca_maskesiz = True
    S.bloom = 0.45
    q = sm((u - 0.65) / 0.35)
    ayr = 7.5 * max(0.0, u - 0.8) ** 0.8 * (1 if u > 0.8 else 0)
    R = ry(0.5) @ rz(0.9)
    mer = {0: np.array([-6.0 * q - ayr, 0, 0]), 1: np.array([5.0 * q + ayr, 0, 0])}
    for i in range(236):
        if _GRP[i] == 2:
            d = np.array([(0.1, 1.0, 0.4), (-0.3, -0.9, 0.5), (0.2, 0.4, 1.0)][i % 3])
            p = _SRC[i] + d * 1.6 * ayr
        else:
            p = _SRC[i] * (1 - q) + (_DST[i] + mer[_GRP[i]]) * q
        p = R @ (p + 0.12 * np.sin(u * 40 + i) * (1 - q))
        S.add(SPH, TRS(tuple(p)), AT.PROTON if _ISP[i] else AT.NEUTRON)
    if u < 0.65:                         # gelen notron
        p = R @ np.array([30 * (1 - u / 0.65) + 8.0, 1.0, 0])
        AT.neutron(S, tuple(p), 1.0, 1.0)
    par = math.exp(-abs(u - 0.9) * 3.0)
    S.particle((0, 0, 0), 30.0, (1.0, 0.45, 0.12, 0.22 * par), kind=0, add=True)
    S.particle((0, 0, 0), 60.0, (1.0, 0.40, 0.12, 0.10 * sm((u - 0.8) / 0.6)), kind=0, add=True)
    AT.dust(S, t, n=90, R=45, a=0.2)
    return ciz(S, kc(u, (6, 8, 46), (3, 6, 56), (0, 1.0, 0), fov=46), t)


# ------------------------------------------------------------------ dizel
def sh_d1(u, t):
    S = stud()
    S.shadow_box = ((0, 1, 0), 7.0)
    S.add(BOX, TRS((0, -1.65, 0), s=(40, 0.2, 40)), ZEM)
    S.add(BOX, TRS((0, 4, -4.0), s=(40, 16, 0.2)), Mat(srgb((64, 72, 82)), 0.9, pat="beton", scale=0.4))
    dz.dizel(S, TRS((0, 0, 0), ry(-0.15)), t)
    S.light((2.5, 4.0, 5.0), 11.0, (1.0, 0.92, 0.8), 1.3)
    return ciz(S, kc(u, (-3.2, 3.4, 9.6), (-1.8, 2.8, 8.6), (-0.2, 1.4, 0), fov=52), t)


SHOTS = [(-1.0, sh_a1), (Z["dunya"] - 1.2, sh_a2), (Z["dunya"] - 0.1, sh_e1), (Z["ama"] - 0.1, sh_e2), (Z["ilk"] - 0.1, sh_y1), (Z["amer"] - 0.1, sh_k1), (Z["yuz"] - 0.8, sh_c1),
         (Z["bugun"] - 0.1, sh_c2), (Z["peki"] - 0.1, sh_p1), (Z["govde"] - 0.1, sh_g1), (Z["uran"] - 0.1, sh_f1), (Z["isi"] - 0.3, sh_g2), (Z["turbin"] - 0.4, sh_g3),
         (Z["perv"] - 0.1, sh_s1), (Z["dizel"] - 0.1, sh_d1), (Z["istemez"] - 0.5, sh_k2), (Z["buyuz"] - 0.2, sh_u1), (Z["yuzeye"] + 0.1, sh_u2),
         (Z["wna"] - 0.4, sh_k3), (Z["otuz"] - 0.1, sh_k4), (Z["yani"] - 0.1, sh_z1), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["dunya"] - 0.1, [("TEK YAKIT YÜKÜ", WHITE, 88, None), ("KAÇ TUR YETER?", AMBER, 96, None)])
    for a0, a1, alt_ in ((Z["dunya"], Z["ama"] - 0.1, "DÜNYA ÇEVRESİNDE"), (Z["ama"], Z["ilk"] - 0.1, "İLK KALP")):
        k = win(t, a0, a1, 0.25)
        if k > 0.003:
            n = tur_say(t)
            koyu_kutu(img, 60, 330, 1020, 640, k)
            s = ("%d TUR" % round(n)) if a0 == Z["dunya"] else ("%.1f TUR" % (round(n * 2) / 2)).replace(".", ",")
            label(img, alt_, 540, 400, k, 70, WHITE, F_XB)
            label(img, s, 540, 530, k, 150, AMBER, F_XB)
    kutu(img, t, Z["ilk"], Z["amer"] - 0.1, [("İLK NÜKLEER DENİZALTI", WHITE, 72, None), ("1955", AMBER, 120, Z["tarih"])])
    kutu(img, t, Z["amer"], Z["yuz"] - 0.9, [("DOE'YE GÖRE", CYAN, 64, None), ("İLK REAKTÖR KALBİ", WHITE, 78, None)])
    kutu(img, t, Z["yuz"] - 0.75, Z["peki"] - 0.1, [("İLK KALP: 100 BİN KM", (130, 195, 245), 72, None), ("BUGÜN: 1,6 MİLYON+ KM", AMBER, 72, Z["bir"])])
    kutu(img, t, Z["peki"], Z["govde"] - 0.1, [("BU GÜÇ NEREDEN?", WHITE, 88, None)])
    kutu(img, t, Z["govde"], Z["uran"] - 0.1, [("GÖVDENİN İÇİNDE", WHITE, 74, None), ("BASINÇLI SU REAKTÖRÜ", AMBER, 74, Z["basinc"])])
    kutu(img, t, Z["uran"], Z["isi"] - 0.3, [("URANYUM BÖLÜNÜR", WHITE, 80, None), ("SU ISINIR", AMBER, 92, Z["suyu"])])
    kutu(img, t, Z["isi"] - 0.15, Z["dizel"] - 0.1, [("ISI BUHAR YAPAR", AMBER, 88, None), ("TÜRBİN DÖNER", WHITE, 80, Z["turbin"] - 0.3), ("PERVANE DÖNER", CYAN, 76, Z["perv"])])
    if "cam" in KS:
        k1 = win(t, Z["basinc"], Z["uran"] - 0.15, 0.2) + win(t, Z["isi"] - 0.1, Z["turbin"] - 0.45, 0.2)
        etiket(img, KS["cam"], (dz.X_R, -1.3, 1.0), "REAKTÖR", k1, AMBER, 44)
        etiket(img, KS["cam"], (dz.X_BU, -1.3, 1.0), "BUHAR", win(t, Z["isi"] + 0.1, Z["turbin"] - 0.45, 0.2), WHITE, 44)
        etiket(img, KS["cam"], (dz.X_TU, -1.5, 1.0), "TÜRBİN", win(t, Z["turbin"] - 0.2, Z["perv"] - 0.15, 0.2), WHITE, 44)
    kutu(img, t, Z["dizel"], Z["buyuz"] - 0.3, [("DİZEL: HAVA İSTER", WHITE, 80, None), ("REAKTÖR: İSTEMEZ", AMBER, 84, Z["istemez"] - 0.4)])
    kutu(img, t, Z["buyuz"] - 0.15, Z["wna"] - 0.5, [("UZUN SÜRE", WHITE, 84, None), ("YÜZEYE ÇIKMADAN", CYAN, 84, Z["yuzeye"] - 0.1)])
    kutu(img, t, Z["wna"] - 0.35, Z["yani"] - 0.1, [("WNA: YENİ KALPLER", CYAN, 76, None), ("30-40 YIL", AMBER, 124, Z["otuz"])])
    kutu(img, t, Z["yani"], END0, [("TEK YAKIT", WHITE, 88, None), ("ONLARCA YIL YOL", AMBER, 90, Z["onlarca"])])


K.kur("render_denizalti_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
