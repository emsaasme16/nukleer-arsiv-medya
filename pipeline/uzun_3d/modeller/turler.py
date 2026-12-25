"""Bolum 10 modelleri (2026-12-25): reaktor turleri. Olculer metre, y yukari; kesitler +z yonune (kameraya) acik.
Tarif: IAEA BPTC Modul IV s. 8-15 ve NRC Reactor Concepts Manual bolum 3.
  bwr_kap     : kaynar su reaktoru kabi (~22 m, cap ~6 m): alttan giren kontrol cubuklari, cekirdek, buhar ayiricilar, kurutucu
  kandu       : yatik tank (kalandriya), yuzlerce yatay basinc borusu, kisa yakit demetleri; yakit_makinesi
  kandu_demet : ~0,5 m boy, ~10 cm cap, 37 cubuklu demet
  grafit_gaz  : grafit blok yigini, dik kanallar, gaz akisi
  kure_yatak  : kure yakitli (cakil yatakli) kap kesiti, helyum akisi ; kure_kesit : tek kure + kapli parcaciklar
  sodyum_kap  : havuz tipi hizli reaktor kabi kesiti (cekirdek, pompa, ara isi degistirici, sivi sodyum)
  modul       : fabrikada hazirlanan kucuk reaktor modulu ; yuzer_santral ; molekul (su / agir su)
Kaynakta olcu olmayan ayrintilar sade ve tipik oranli. Logo, yazi yok. Genis yuzeyler mat."""
import math
import numpy as np
from gercekci import *
from birincil import m_kabuk, yumusak_yol
from santral import m_chamfer_box
from turbin import _xf

PI = math.pi
CELIK = Mat(srgb((128, 134, 142)), 0.62, 0.55, pat="fircali", scale=0.8)
CELIK_A = Mat(srgb((168, 173, 178)), 0.60, 0.55, pat="fircali", scale=1.5)
CELIK_K = Mat(srgb((66, 72, 80)), 0.7, 0.4, pat="fircali", scale=1.0)
YESIL = Mat(srgb((92, 116, 104)), 0.75, 0.15, pat="boya", scale=0.5)
MAVI = Mat(srgb((52, 86, 122)), 0.75, 0.15, pat="boya", scale=0.5)
SARI = Mat(srgb((196, 150, 40)), 0.7, 0.1, pat="boya", scale=0.5)
BAKIR = Mat(srgb((172, 112, 74)), 0.6, 0.6, pat="fircali", scale=1.5)
BETON = Mat(srgb((120, 119, 114)), 0.96, 0.0, pat="beton", scale=0.35)
GRAFIT = [Mat(srgb(c), 0.85, 0.0, pat="beton", scale=1.6) for c in ((70, 72, 78), (62, 64, 70), (78, 80, 86))]
KOR = Mat(srgb((140, 96, 70)), 0.7, 0.1, emi=(0.42, 0.15, 0.04))
KANAL = Mat(srgb((150, 150, 146)), 0.6, 0.45, pat="fircali", scale=2.0)
SU = Mat(srgb((36, 110, 150)), 0.9, 0.0, alpha=0.26)
AGIR_SU = Mat(srgb((40, 130, 150)), 0.9, 0.0, alpha=0.16)
SODYUM = Mat(srgb((176, 182, 190)), 0.62, 0.55)
TURUNCU = Mat(srgb((220, 120, 50)), 0.7, 0.1, emi=(0.20, 0.08, 0.02))
_M = {}


def mesh(key, fn):
    """(anahtar, fn) cifti; motor onbellegi anahtara gore."""
    k = "tur_" + key
    if k not in _M:
        _M[k] = (k, fn)
    return _M[k]


def cok(tri, Ts):
    """ayni agi bircok 4x4 donusumle tek agda birlestirir."""
    return np.concatenate([_xf(tri, T) for T in Ts])


def _izgara_daire(p, R):
    n = int(R / p) + 1
    return [(i * p, j * p) for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i * p, j * p) <= R]


# ================================================================= KAYNAR SU
BWR_H, BWR_R = 22.0, 3.0
BWR_PROF = [(0.05, 0.0), (1.1, 0.18), (2.0, 0.7), (2.65, 1.5), (2.95, 2.4), (3.0, 3.2), (3.0, 18.6), (2.95, 19.4), (2.65, 20.4), (2.0, 21.2), (1.1, 21.8), (0.05, 22.0)]


def bwr_kap(S, T, u=0.0, cubuk=0.35, kaynama=1.0, akis=1.0, hl=0.0, boru=True):
    """cubuk 0 = asagida (cekilmis), 1 = tam iceride. hl: kontrol cubuklari vurgusu."""
    S.add(mesh("bwr_kabuk", lambda: m_kabuk(BWR_PROF, 0.17, PI, 2 * PI, 72)), T, CELIK)
    # flans, etek
    S.add(mesh("bwr_flans", lambda: m_kabuk([(3.28, 18.0), (3.28, 18.7)], 0.3, PI, 2 * PI, 72)), T, CELIK_K)
    S.add(mesh("bwr_etek", lambda: m_kabuk([(3.0, -1.0), (3.0, 1.9)], 0.12, PI, 2 * PI, 48)), T, CELIK_K)
    # cekirdek zarfi (shroud)
    S.add(mesh("bwr_zarf", lambda: m_kabuk([(2.42, 4.2), (2.42, 11.0), (2.1, 11.6)], 0.06, PI, 2 * PI, 64)), T, CELIK_A)
    P = [(x, z) for (x, z) in _izgara_daire(0.30, 2.25) if z <= 0.02]
    S.add(mesh("bwr_yakit", lambda: cok(m_box(), [TRS((x, 7.6, z), s=(0.255, 4.3, 0.255)) for (x, z) in P])), T, KANAL)
    S.add(mesh("bwr_kor", lambda: cok(m_box(), [TRS((x, 7.5, z + 0.131), s=(0.17, 3.7, 0.012)) for (x, z) in P if z > -0.16])), T, KOR)
    for y in (5.35, 9.85):
        S.add(mesh("bwr_plaka%d" % int(y), lambda: m_kabuk([(2.36, 0.0), (2.36, 0.14)], 2.34, PI, 2 * PI, 48)), T @ TRS((0, y, 0)), CELIK_K)
    # kontrol cubuklari (hac kesitli) + alttaki suruculer
    C = [(x + 0.15, z - 0.15) for (x, z) in _izgara_daire(0.60, 1.95) if z <= 0.2]
    kol = m_box()
    S.add(mesh("bwr_kilavuz", lambda: cok(m_cyl(14), [TRS((x, 3.1, z), s=(0.10, 4.2, 0.10)) for (x, z) in C])), T, CELIK_A)
    S.add(mesh("bwr_surucu", lambda: cok(m_cyl(14), [TRS((x, -1.6, z), s=(0.085, 4.6, 0.085)) for (x, z) in C])), T, CELIK_K)
    cm = Mat(srgb((66, 74, 92)), 0.7, 0.3) if hl <= 0 else Mat(srgb((90, 150, 190)), 0.6, 0.2, emi=(0.10 * hl, 0.50 * hl, 0.75 * hl))
    y = 3.45 + 4.1 * cubuk
    S.add(mesh("bwr_hac", lambda: np.concatenate([cok(kol, [TRS((x, 0, z), s=(0.27, 4.0, 0.03)) for (x, z) in C]),
                                                  cok(kol, [TRS((x, 0, z), s=(0.03, 4.0, 0.27)) for (x, z) in C])])), T @ TRS((0, y, 0)), cm)
    if hl > 0:                                   # on siradaki cubuklari kesit yuzunde belirgin goster
        S.add(mesh("bwr_hac_on", lambda: cok(kol, [TRS((x, 0, 0.30), s=(0.09, 4.0, 0.03)) for (x, z) in C if z > -0.2])), T @ TRS((0, y, 0)), cm)
    # buhar ayiricilar: dik borular + basliklar
    A = [(x, z) for (x, z) in _izgara_daire(0.42, 2.0) if z <= 0.02]
    S.add(mesh("bwr_ayir", lambda: cok(m_cyl(18), [TRS((x, 12.6, z), s=(0.11, 2.4, 0.11)) for (x, z) in A])), T, CELIK_A)
    S.add(mesh("bwr_ayir2", lambda: cok(m_cyl(18), [TRS((x, 14.2, z), s=(0.17, 1.0, 0.17)) for (x, z) in A])), T, CELIK)
    # kurutucu: sik dik levhalar
    L = [(-2.2 + 0.2 * k) for k in range(23)]
    S.add(mesh("bwr_kurut", lambda: cok(m_box(), [TRS((x, 16.4, -math.sqrt(max(0.05, 2.6 ** 2 - x * x)) / 2), s=(0.05, 1.7, math.sqrt(max(0.05, 2.6 ** 2 - x * x)))) for x in L])), T, KANAL)
    S.add(mesh("bwr_kur_cer", lambda: m_kabuk([(2.7, 15.4), (2.7, 17.4)], 0.05, PI, 2 * PI, 48)), T, CELIK_K)
    # buhar cikisi (sag) ve besleme suyu girisi (sol)
    if not boru:
        akis = 0.0
    if boru:
        S.add(mesh("bwr_buhar", lambda: m_tube(yumusak_yol([(2.8, 17.75, -0.4), (6.2, 17.75, -0.4), (6.2, 6.0, -0.4), (12.0, 6.0, -0.4)], 0.9), 0.36, 28)), T, YESIL)
    if boru:
        S.add(mesh("bwr_besle", lambda: m_tube(yumusak_yol([(-2.8, 12.0, -0.4), (-5.4, 12.0, -0.4), (-5.4, 2.0, -0.4), (-11.0, 2.0, -0.4)], 0.8), 0.26, 24)), T, MAVI)
    # su hacmi (cekirdek + ustu), 14 m'ye kadar
    S.add(mesh("bwr_su", lambda: m_kabuk([(2.78, 1.6), (2.8, 12.2)], 2.76, PI, 2 * PI, 48)), T, SU)
    if kaynama > 0:
        rng = np.random.default_rng(5)
        for k in range(int(260 * kaynama)):
            x = rng.uniform(-2.1, 2.1)
            f = (u * rng.uniform(0.10, 0.18) + rng.uniform()) % 1.0
            yy = 6.0 + 7.0 * f
            p = (T @ np.array([x + 0.05 * math.sin(3 * u + k), yy, 0.14 + 0.10 * rng.uniform(), 1.0]))[:3]
            S.particle(tuple(p), 0.03 + 0.06 * f, (0.86, 0.94, 1.0, 0.55 * math.sin(PI * min(1.0, f * 1.02))), kind=0)
        for k in range(int(70 * kaynama)):       # kurutucudan ustte buhar
            f = (u * rng.uniform(0.08, 0.14) + rng.uniform()) % 1.0
            p = (T @ np.array([rng.uniform(-1.8, 1.8) * (1 - 0.3 * f) + 1.2 * f, 17.3 + 1.6 * f, -0.3 * rng.uniform(), 1.0]))[:3]
            S.particle(tuple(p), 0.42, (0.95, 0.96, 0.98, 0.10 * math.sin(PI * f)), kind=1, seed=k * 0.7, rot=k)
    if akis > 0:
        for (pts, col, faz) in (([(2.9, 17.75, 0.02), (6.2, 17.75, 0.02), (6.2, 6.0, 0.02), (12.0, 6.0, 0.02)], (1.0, 0.72, 0.42), 0.0),
                                ([(-11.0, 2.0, -0.05), (-5.4, 2.0, -0.05), (-5.4, 12.0, -0.05), (-2.8, 12.0, -0.05)], (0.35, 0.65, 1.0), 0.4)):
            a = np.array(pts, float)
            seg = np.linalg.norm(np.diff(a, axis=0), axis=1)
            cum = np.concatenate([[0], np.cumsum(seg)])
            for j in range(26):
                s = ((u * 0.07 + j / 26 + faz) % 1.0) * cum[-1]
                i = min(len(seg) - 1, int(np.searchsorted(cum, s, "right")) - 1)
                q = a[i] + (a[i + 1] - a[i]) * (s - cum[i]) / seg[i]
                S.particle(tuple((T @ np.array([*q, 1.0]))[:3]), 0.17, (*col, 0.75 * akis), add=True)


# ================================================================= AGIR SU (yatik tank)
K_R, K_L, K_P = 3.8, 6.0, 0.286


def kandu_yer():
    return _izgara_daire(K_P, 3.12)


def kandu_demet(S, T, glow=0.0):
    """37 cubuklu kisa demet: eksen x, boy 0,5 m, yaricap 0,05 m."""
    yer = [(0.0, 0.0)] + [(0.0148 * math.cos(a), 0.0148 * math.sin(a)) for a in np.arange(6) * PI / 3]
    yer += [(0.0287 * math.cos(a), 0.0287 * math.sin(a)) for a in np.arange(12) * PI / 6 + 0.26]
    yer += [(0.0433 * math.cos(a), 0.0433 * math.sin(a)) for a in np.arange(18) * PI / 9]
    X = rz(PI / 2)
    m = Mat(srgb((170, 174, 180)), 0.45, 0.75, pat="fircali", scale=12.0, emi=(0.35 * glow, 0.13 * glow, 0.03 * glow))
    S.add(mesh("kd_cubuk", lambda: cok(m_cyl(18), [TRS((0, y, z), X, (0.0065, 0.48, 0.0065)) for (y, z) in yer])), T, m)
    for sx in (-1, 1):                            # uc plakalari: halkalar + kollar
        for r in (0.0148, 0.0287, 0.0433):
            S.add(mesh("kd_halka%d" % int(r * 1e4), lambda r=r: m_torus(r, 0.0016, 48, 8)), T @ TRS((sx * 0.243, 0, 0), rz(PI / 2)), CELIK_K)
        for k in range(6):
            S.add(BOX, T @ TRS((sx * 0.243, 0, 0), rx(k * PI / 6), (0.002, 0.09, 0.003)), CELIK_K)
    for x in (-0.12, 0.0, 0.12):                  # aralik takozlari
        S.add(mesh("kd_takoz", lambda: cok(m_box(), [TRS((0, 0.0495 * math.cos(a), 0.0495 * math.sin(a)), rx(a), (0.03, 0.002, 0.004)) for a in np.arange(18) * PI / 9])), T @ TRS((x, 0, 0)), CELIK_A)


def kandu(S, T, u=0.0, kesit=False, kor=0.3, hl=None, hl_a=0.0):
    """eksen x; kesit=True: on (+z) yarisi acik, icerideki borular ve kisa demetler gorunur."""
    Y = kandu_yer()
    X = rz(PI / 2)
    if kesit:
        # kabuk x ekseni etrafinda: m_kabuk y ekseninde; rz ile yatir. acik taraf +z
        S.add(mesh("kn_yari", lambda: m_kabuk([(K_R, -K_L / 2), (K_R, K_L / 2)], 0.06, PI, 2 * PI, 72)), T @ TRS((0, 0, 0), X), CELIK)
        for sx in (-1, 1):
            S.add(mesh("kn_uc", lambda: m_kabuk([(K_R, -0.35), (K_R, 0.35)], K_R - 0.01, PI, 2 * PI, 72)), T @ TRS((sx * (K_L / 2 + 0.35), 0, 0), X), CELIK_K)
        arka = [(y, z) for (y, z) in Y if z < -0.05]
        on = [(y, z) for (y, z) in Y if abs(z) <= 0.05]
        S.add(mesh("kn_tup", lambda: cok(m_cyl(16), [TRS((0, y, z), X, (0.066, K_L, 0.066)) for (y, z) in arka])), T, BAKIR)
        S.add(mesh("kn_tup_on", lambda: cok(m_kabuk([(0.075, -K_L / 2), (0.075, K_L / 2)], 0.008, PI, 2 * PI, 20), [TRS((0, y, 0), X) for (y, z) in on])), T, BAKIR)
        d = Mat(srgb((166, 170, 176)), 0.5, 0.6, pat="fircali", scale=4.0, emi=(0.35 * kor, 0.13 * kor, 0.03 * kor))
        S.add(mesh("kn_dem", lambda: cok(m_cyl(20), [TRS((-K_L / 2 + 0.25 + 0.5 * k, y, 0.0), X, (0.054, 0.47, 0.054)) for (y, z) in on for k in range(12)])), T, d)
        S.add(mesh("kn_dem_uc", lambda: cok(m_cyl(20), [TRS((-K_L / 2 + 0.5 * k, y, 0.0), X, (0.050, 0.03, 0.050)) for (y, z) in on for k in range(1, 12)])), T, CELIK_K)
        S.add(mesh("kn_su", lambda: m_kabuk([(K_R - 0.08, -K_L / 2), (K_R - 0.08, K_L / 2)], K_R - 0.1, PI, 2 * PI, 48)), T @ TRS((0, 0, -0.10), X), AGIR_SU)
    else:
        S.add(mesh("kn_govde", lambda: m_kabuk([(K_R, -K_L / 2 - 0.7), (K_R, K_L / 2 + 0.7)], 0.06, 0, 2 * PI, 96)), T @ TRS((0, 0, 0), X), CELIK)
        for sx in (-1, 1):
            S.add(CYL, T @ TRS((sx * (K_L / 2 + 0.62), 0, 0), X, (K_R - 0.05, 0.12, K_R - 0.05)), CELIK_K)
            S.add(mesh("kn_agiz", lambda: cok(m_cyl(18), [TRS((0, y, z), X, (0.085, 0.42, 0.085)) for (y, z) in Y])), T @ TRS((sx * (K_L / 2 + 0.85), 0, 0)), CELIK_A)
            S.add(mesh("kn_kapak", lambda: cok(m_cyl(18), [TRS((0, y, z), X, (0.055, 0.44, 0.055)) for (y, z) in Y])), T @ TRS((sx * (K_L / 2 + 0.86), 0, 0)), CELIK_K)
        for x in (-K_L / 2 - 0.5, 0.0, K_L / 2 + 0.5):
            S.add(mesh("kn_cember", lambda: m_torus(K_R + 0.03, 0.09, 96, 10)), T @ TRS((x, 0, 0), X), CELIK_K)
    if hl is not None and hl_a > 0:
        y, z = hl
        for sx in (-1, 1):
            S.add(mesh("kn_hl", lambda: m_torus(0.10, 0.018, 32, 10)), T @ TRS((sx * (K_L / 2 + 1.07), y, z), X), Mat(srgb((255, 180, 70)), 0.6, 0.0, emi=(1.0 * hl_a, 0.55 * hl_a, 0.12 * hl_a)))


def yakit_makinesi(S, T, yon=1.0):
    """yakit degistirme makinesi: kopru ustunde silindir govde; agiz yerel +x*yon yonunde, agiz ucu x=0."""
    X = rz(PI / 2)
    s = -yon
    S.add(CYL, T @ TRS((s * 0.35, 0, 0), X, (0.14, 0.7, 0.14)), CELIK_A)
    S.add(CYL, T @ TRS((s * 1.25, 0, 0), X, (0.42, 1.2, 0.42)), YESIL)
    S.add(CYL, T @ TRS((s * 2.55, 0, 0), X, (0.26, 1.5, 0.26)), CELIK)
    for x in (0.72, 1.78):
        S.add(mesh("ym_hal", lambda: m_torus(0.43, 0.05, 40, 10)), T @ TRS((s * x, 0, 0), X), CELIK_K)
    S.add(mesh("ym_kizak", lambda: m_chamfer_box(2.6, 0.3, 1.5, 0.05)), T @ TRS((s * 1.7, -0.62, 0)), SARI)
    for z in (-0.6, 0.6):
        S.add(BOX, T @ TRS((s * 1.25, -0.3, z), s=(0.3, 0.6, 0.12)), CELIK_K)


def molekul(S, c, agir=0.0, u=0.0, s=1.0):
    """su molekulu: oksijen + iki hidrojen; agir > 0: her hidrojen cekirdeginde fazladan notron (ikinci kure)."""
    R = ry(0.4 * math.sin(u * 0.4)) @ rx(0.15 * math.sin(u * 0.5))
    T = TRS(c, R, s)
    S.add(SPH, T, Mat(srgb((206, 70, 60)), 0.45, 0.0, emi=(0.05, 0.01, 0.01)))
    for sg in (-1, 1):
        a = math.radians(-38)
        d = np.array([sg * math.cos(a), math.sin(a), 0.0])
        S.add(CYL, T @ align(np.zeros(3), d * 1.95, 0.16), CELIK_A)
        p = d * 2.05
        S.add(SPH, T @ TRS(tuple(p + np.array([-0.30 * agir, 0, 0.0])), s=0.42), Mat(srgb((236, 128, 60)), 0.4, 0.0, emi=(0.14, 0.05, 0.01)))
        if agir > 0.02:
            S.add(SPH, T @ TRS(tuple(p + np.array([0.36 * agir, 0, 0.10])), s=0.42 * agir), Mat(srgb((130, 170, 226)), 0.4, 0.0, emi=(0.05, 0.12, 0.25)))


# ================================================================= GRAFIT + GAZ
def grafit_gaz(S, T, u=0.0, n=5, akis=1.0):
    """grafit blok yigini: her blokta dik kanal, kanalda yakit; gaz yukari akar. On sira kesik (kanallar gorunur)."""
    a, h, kat = 0.9, 0.9, 5
    for j in range(3):
        for i in range(-n, n + 1):
            for k in range(kat):
                m = GRAFIT[(i * 7 + j * 3 + k * 5) % 3]
                if j == 0:                        # on sira: yarim blok, kanal acik
                    S.add(mesh("gr_yarim", _yarim_blok), T @ TRS((i * a, (k + 0.5) * h, 0.0)), m)
                else:
                    S.add(BOX, T @ TRS((i * a, (k + 0.5) * h, -j * a), s=(a - 0.03, h - 0.02, a - 0.03)), m)
    for j in range(1, 3):                         # ust yuzde kanal agizlari
        for i in range(-n, n + 1):
            S.add(CYL, T @ TRS((i * a, kat * h - 0.005, -j * a), s=(0.2, 0.02, 0.2)), Mat(srgb((20, 21, 24)), 0.95))
    for i in range(-n, n + 1):
        for k in range(4):
            S.add(CYL, T @ TRS((i * a, 0.55 + k * 1.1, 0.0), s=(0.085, 0.98, 0.085)), KOR)
            S.add(CYL, T @ TRS((i * a, 0.03 + k * 1.1, 0.0), s=(0.10, 0.06, 0.10)), CELIK_K)
    if akis > 0:
        rng = np.random.default_rng(8)
        for i in range(-n, n + 1):
            for q in range(16):
                f = (u * 0.16 + q / 16 + rng.uniform(0, 0.03)) % 1.0
                sg = 1 if q % 2 else -1
                c = np.array([0.35, 0.65, 1.0]) * (1 - f) + np.array([1.0, 0.55, 0.2]) * f
                p = (T @ np.array([i * a + sg * 0.145, -0.5 + f * (kat * h + 1.4), 0.06, 1.0]))[:3]
                S.particle(tuple(p), 0.075, (c[0], c[1], c[2], 0.75 * akis * math.sin(PI * f) ** 0.5), add=True)


def _yarim_blok():
    a, h, r = 0.87, 0.88, 0.2
    pts = [(-a / 2, 0.0), (-r, 0.0)] + [(-r * math.cos(t), -r * math.sin(t)) for t in np.linspace(0, PI, 17)[1:-1]] + [(r, 0.0), (a / 2, 0.0), (a / 2, -a / 2), (-a / 2, -a / 2)]
    tris = []
    n = len(pts)
    for i in range(n):                            # yan yuzler
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % n]
        d = np.array([x1 - x0, z1 - z0])
        L = np.linalg.norm(d) + 1e-9
        nn = (-d[1] / L, 0.0, d[0] / L)
        A, B, C, D = (x0, -h / 2, z0), (x1, -h / 2, z1), (x1, h / 2, z1), (x0, h / 2, z0)
        tris += [(*v, *nn) for v in (A, B, C, A, C, D)]
    for sy in (-1, 1):                            # alt / ust: serit ucgenler
        ins = pts[1:-3]
        up = [(x, 0.0) for (x, _) in ins]
        nn = (0.0, float(sy), 0.0)
        xs = [-a / 2] + [p[0] for p in ins] + [a / 2]
        zs = [0.0] + [p[1] for p in ins] + [0.0]
        for i in range(len(xs) - 1):
            A, B = (xs[i], sy * h / 2, zs[i]), (xs[i + 1], sy * h / 2, zs[i + 1])
            C, D = (xs[i + 1], sy * h / 2, -a / 2), (xs[i], sy * h / 2, -a / 2)
            tris += [(*v, *nn) for v in ((A, B, C, A, C, D) if sy > 0 else (A, C, B, A, D, C))]
    return np.array(tris, np.float32)


# ================================================================= KURE YATAK
KY_R, KY_H = 1.5, 5.0


def _kure_yer(r=0.075, seed=3):
    """yaklasik sikisik, hafif bozulmus dizilis; +z yarisi yok."""
    rng = np.random.default_rng(seed)
    P = []
    dy = r * 1.64
    k = 0
    y = r
    while y < KY_H - 0.6:
        ox = (k % 2) * r
        nx = int(KY_R / (2 * r)) + 1
        for i in range(-nx, nx + 1):
            for j in range(-nx, 1):
                x, z = i * 2 * r + ox, j * 2 * r + (k % 2) * r - r * 0.3
                if math.hypot(x, z) < KY_R - r * 1.1 and z > -4.2 * r - 0.0 and z <= r:
                    P.append((x + rng.uniform(-0.42, 0.42) * r, y + rng.uniform(-0.45, 0.30) * r, z + rng.uniform(-0.45, 0.45) * r))
        y += dy
        k += 1
    return P


def kure_yatak(S, T, u=0.0, akis=1.0, kor=1.0):
    S.add(mesh("ky_kap", lambda: m_kabuk([(0.45, -1.6), (0.5, -0.9), (KY_R + 0.45, 0.0), (KY_R + 0.45, KY_H + 0.3), (KY_R * 0.9, KY_H + 1.1), (0.2, KY_H + 1.4)], 0.12, PI, 2 * PI, 64)), T, CELIK)
    S.add(mesh("ky_grafit", lambda: m_kabuk([(KY_R + 0.32, 0.0), (KY_R + 0.32, KY_H + 0.2)], 0.30, PI, 2 * PI, 64)), T, GRAFIT[0])
    P = _kure_yer()
    m = Mat(srgb((74, 76, 84)), 0.62, 0.05, pat="beton", scale=6.0, emi=(0.05 * kor, 0.018 * kor, 0.004 * kor))
    S.add(mesh("ky_kureler", lambda: cok(m_sphere(18, 12), [TRS(p, s=0.0745) for p in P])), T, m)
    if akis > 0:
        rng = np.random.default_rng(12)
        for q in range(150):
            f = (u * rng.uniform(0.10, 0.16) + rng.uniform()) % 1.0
            x = rng.uniform(-KY_R + 0.1, KY_R - 0.1)
            c = np.array([0.35, 0.65, 1.0]) * (1 - f) + np.array([1.0, 0.55, 0.2]) * f
            p = (T @ np.array([x + 0.03 * math.sin(6 * f + q), KY_H + 0.5 - f * (KY_H + 0.6), 0.16, 1.0]))[:3]
            S.particle(tuple(p), 0.05, (c[0], c[1], c[2], 0.75 * akis * math.sin(PI * f) ** 0.5), add=True)


def kure_kesit(S, T, ac=1.0):
    """tek kure (yaricap 1 birim): on-ust ceyregi acik; icinde yuzlerce kapli yakit parcacigi."""
    S.add(mesh("kk_kabuk", lambda: m_kabuk([(math.sin(a), -math.cos(a)) for a in np.linspace(0.0, PI, 48)], 0.10, PI, 2 * PI, 72)), T, GRAFIT[2])
    S.add(mesh("kk_yuz", lambda: m_lathe([(0.0, 0.0), (0.985, 0.0)], 72, smooth=False)), T @ TRS((0, 0, -0.02), rx(PI / 2)), GRAFIT[1])
    rng = np.random.default_rng(9)
    P = []
    while len(P) < 420:
        r, a = 0.82 * math.sqrt(rng.uniform()), rng.uniform(0, 2 * PI)
        p = (r * math.cos(a), r * math.sin(a), rng.uniform(-0.01, 0.012))
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 0.046 ** 2 for q in P):
            P.append(p)
    S.add(mesh("kk_parca", lambda: cok(m_sphere(14, 9), [TRS(p, s=0.019) for p in P])), T, Mat(srgb((200, 150, 80)), 0.5, 0.1, emi=(0.10, 0.05, 0.01)))


def parcacik_kesit(S, T):
    """kapli yakit parcacigi: yari kesik ic ice katmanlar (cekirdek + kaplamalar), yaricap 1."""
    for i, (r, th, c) in enumerate(((1.0, 0.10, (70, 74, 82)), (0.89, 0.10, (150, 160, 172)), (0.78, 0.09, (84, 88, 98)), (0.68, 0.16, (46, 48, 54)))):
        S.add(mesh("pk%d" % i, lambda r=r, th=th: m_kabuk([(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0.0, PI, 40)], th, PI, 2 * PI, 64)), T,
              Mat(srgb(c), 0.7, 0.15))
    S.add(SPH, T @ TRS((0, 0, 0), s=0.50), Mat(srgb((206, 150, 66)), 0.6, 0.05, emi=(0.30, 0.14, 0.03)))


# ================================================================= SODYUM (havuz tipi hizli reaktor)
def sodyum_kap(S, T, u=0.0, akis=1.0, kor=1.0):
    prof = [(0.05, -0.2), (3.0, 0.1), (5.2, 1.0), (6.2, 2.6), (6.4, 4.0), (6.4, 12.0)]
    S.add(mesh("sk_dis", lambda: m_kabuk(prof, 0.08, PI, 2 * PI, 80)), T, CELIK)
    S.add(mesh("sk_kapak", lambda: m_kabuk([(6.9, 12.0), (6.9, 13.0)], 6.88, PI, 2 * PI, 80)), T, CELIK_K)
    S.add(mesh("sk_na_ust", lambda: m_kabuk([(6.28, 10.05), (6.28, 10.2)], 6.26, PI, 2 * PI, 64)), T, SODYUM)
    S.add(mesh("sk_na_yuz", _na_yuz), T @ TRS((0, 0, 0.12)), Mat(srgb((132, 142, 156)), 0.6, 0.35, alpha=0.40))
    # cekirdek: altigen demetler
    H = []
    for q in range(-7, 8):
        for r in range(-7, 8):
            x, z = 0.27 * (q + r / 2), 0.27 * r * 0.866
            if math.hypot(x, z) < 1.75 and z <= 0.03:
                H.append((x, z))
    S.add(mesh("sk_yakit", lambda: cok(m_cyl(6), [TRS((x, 4.0, z), s=(0.145, 3.0, 0.145)) for (x, z) in H])), T, KANAL)
    S.add(mesh("sk_kor", lambda: cok(m_cyl(6), [TRS((x, 4.0, z), s=(0.150, 1.2, 0.150)) for (x, z) in H])), T, KOR.but(emi=(0.55 * kor, 0.18 * kor, 0.04 * kor)))
    S.add(mesh("sk_izgara", lambda: m_kabuk([(2.2, 1.9), (2.2, 2.5)], 2.18, PI, 2 * PI, 48)), T, CELIK_K)
    S.add(mesh("sk_ust", lambda: m_kabuk([(1.2, 7.6), (1.2, 13.6)], 0.06, 0, 2 * PI, 40)), T @ TRS((0, 0, -0.9)), CELIK_A)
    # pompa (sol) ve ara isi degistirici (sag)
    S.add(CYL, T @ TRS((-4.2, 8.0, -0.9), s=(0.35, 9.4, 0.35)), CELIK_A)
    S.add(CYL, T @ TRS((-4.2, 3.8, -0.9), s=(0.85, 1.4, 0.85)), YESIL)
    S.add(CYL, T @ TRS((-4.2, 13.9, -0.9), s=(0.8, 1.9, 0.8)), YESIL)
    S.add(mesh("sk_ihx", lambda: m_kabuk([(0.95, 3.6), (0.95, 9.4)], 0.06, PI, 2 * PI, 40)), T @ TRS((4.1, 0, -0.6)), BAKIR)
    S.add(mesh("sk_ihx_t", lambda: cok(m_cyl(10), [TRS((x, 6.5, z), s=(0.05, 5.6, 0.05)) for (x, z) in _izgara_daire(0.17, 0.82) if z <= 0.02])), T @ TRS((4.1, 0, -0.6)), CELIK_A)
    for x, r in ((3.7, 0.24), (4.6, 0.24)):
        S.add(mesh("sk_boru%d" % int(x * 10), lambda x=x, r=r: m_tube(yumusak_yol([(x, 9.2, -0.7), (x, 14.4 + (x - 3.7), -0.7), (11.5, 14.4 + (x - 3.7), -0.7)], 0.6), r, 20)), T, TURUNCU if x > 4 else MAVI)
    if akis > 0:
        rng = np.random.default_rng(4)
        yol = np.array([(-4.2, 3.2), (-2.4, 2.2), (0.0, 2.4), (0.0, 5.6), (0.6, 8.4), (3.0, 9.6), (4.1, 9.2), (4.1, 3.6), (1.6, 1.3), (-2.8, 1.5), (-4.2, 3.2)])
        seg = np.linalg.norm(np.diff(yol, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        for q in range(120):
            f = (u * 0.045 + q / 120) % 1.0
            s = f * cum[-1]
            i = min(len(seg) - 1, int(np.searchsorted(cum, s, "right")) - 1)
            p = yol[i] + (yol[i + 1] - yol[i]) * (s - cum[i]) / seg[i] + rng.normal(0, 0.16, 2)
            sicak = 1.0 if cum[3] < s < cum[7] - 2.5 else 0.0
            c = np.array([0.45, 0.7, 1.0]) * (1 - sicak) + np.array([1.0, 0.5, 0.15]) * sicak
            S.particle(tuple((T @ np.array([p[0], p[1], 0.22, 1.0]))[:3]), 0.13, (c[0], c[1], c[2], 0.8 * akis), add=True)
        for q in range(26):                       # ikinci devre
            f = (u * 0.09 + q / 26) % 1.0
            x = 4.6 + f * 6.9
            S.particle(tuple((T @ np.array([x, 15.3, -0.42, 1.0]))[:3]), 0.13, (1.0, 0.6, 0.25, 0.8 * akis), add=True)
            S.particle(tuple((T @ np.array([11.5 - f * 7.8, 14.4, -0.42, 1.0]))[:3]), 0.13, (0.45, 0.7, 1.0, 0.8 * akis), add=True)


# ================================================================= KUCUK MODUL, YUZER SANTRAL
def modul(S, T, dik=False):
    """kucuk reaktor modulu: ~16 m x 3 m kapali silindir. dik=False: eksen x."""
    R = np.eye(3) if dik else rz(PI / 2)
    S.add(mesh("mod_govde", lambda: m_kabuk([(0.05, -8.0), (0.9, -7.75), (1.4, -7.1), (1.5, -6.4), (1.5, 6.4), (1.4, 7.1), (0.9, 7.75), (0.05, 8.0)], 0.08, 0, 2 * PI, 72)), T @ TRS((0, 0, 0), R), CELIK_A)
    for y in (-5.0, -1.5, 2.0, 5.2):
        S.add(mesh("mod_cember", lambda: m_torus(1.53, 0.07, 64, 10)), T @ TRS((0, 0, 0), R) @ TRS((0, y, 0)), CELIK_K)
    S.add(mesh("mod_flans", lambda: m_kabuk([(1.72, 3.4), (1.72, 3.9)], 0.24, 0, 2 * PI, 72)), T @ TRS((0, 0, 0), R), CELIK_K)
    for a in (0.6, 2.2, 3.9, 5.3):
        S.add(CYL, T @ TRS((0, 0, 0), R) @ TRS((math.cos(a) * 1.65, 4.6, math.sin(a) * 1.65), rz(PI / 2) @ rx(a) if False else ry(-a) @ rz(PI / 2), (0.22, 0.5, 0.22)), CELIK)


def yuzer_santral(S, T, u=0.0):
    """yuzer santral: ~144 m tekne govdesi, ust bina, baca benzeri direk; hafif salinim."""
    T = T @ TRS((0, 0.15 * math.sin(u * 0.6), 0), rz(0.004 * math.sin(u * 0.5)))
    KIRMIZI, BEYAZ, KOYU = Mat(srgb((104, 40, 36)), 0.8, 0.0, pat="boya", scale=0.3), Mat(srgb((168, 168, 163)), 0.8, 0.0, pat="boya", scale=0.3), Mat(srgb((38, 56, 80)), 0.8, 0.0, pat="boya", scale=0.3)
    S.add(mesh("yz_alt", lambda: m_chamfer_box(140.0, 6.0, 30.0, 1.2)), T @ TRS((0, 0.0, 0)), KIRMIZI)
    S.add(mesh("yz_ust", lambda: m_chamfer_box(144.0, 7.0, 30.4, 0.6)), T @ TRS((0, 6.0, 0)), KOYU)
    for (x, w, h, d) in ((-8, 62, 11, 25), (-46, 24, 17, 24), (38, 34, 8, 24), (-46, 14, 23, 16)):
        S.add(mesh("yz_b%d%d" % (w, h), lambda w=w, h=h, d=d: m_chamfer_box(float(w), float(h), float(d), 0.4)), T @ TRS((x, 9.5 + h / 2, 0)), BEYAZ)
    CAM = Mat(srgb((34, 46, 58)), 0.35, 0.0)
    for y in (14.0, 17.4, 20.8):
        S.add(mesh("yz_pen", lambda: cok(m_box(), [TRS((-56 + 2.0 * k, 0, sz * 12.04), s=(1.0, 1.1, 0.08)) for k in range(11) for sz in (-1, 1)])), T @ TRS((0, y, 0)), CAM)
    S.add(mesh("yz_pan", lambda: cok(m_box(), [TRS((-36 + 4.0 * k, 15.0, sz * 12.55), s=(0.25, 10.0, 0.1)) for k in range(15) for sz in (-1, 1)])), T, KOYU)
    for x in (-20, 8):
        S.add(mesh("yz_kub", lambda: m_kabuk([(5.0 * math.cos(a), 5.0 * 0.5 * math.sin(a)) for a in np.linspace(0, 1.55, 12)], 0.2, 0, 2 * PI, 48)), T @ TRS((x, 20.5, 0)), BEYAZ)
    S.add(CYL, T @ TRS((-46, 40, 0), s=(0.35, 14, 0.35)), CELIK_K)
    for sz in (-1, 1):
        S.add(mesh("yz_kork", lambda: cok(m_box(), [TRS((-71 + 3.0 * k, 0.55, 0), s=(0.08, 1.1, 0.08)) for k in range(48)] + [TRS((0, 1.1, 0), s=(142, 0.07, 0.07)), TRS((0, 0.6, 0), s=(142, 0.05, 0.05))])), T @ TRS((0, 9.5, sz * 14.8)), BEYAZ)


def _na_yuz():
    """sodyum kesit yuzu: kap profilinin ic siniri, yelpaze ucgenler (normal +z)."""
    p = [(2.95, 0.22), (5.1, 1.1), (6.1, 2.66), (6.3, 4.05), (6.3, 10.15)]
    pol = [(-x, y) for (x, y) in p[::-1]] + [(0.0, -0.05)] + p
    n = len(pol)
    out = []
    for i in range(n):
        a, b = pol[i], pol[(i + 1) % n]
        out += [(0.0, 5.0, 0.0, 0, 0, 1), (a[0], a[1], 0.0, 0, 0, 1), (b[0], b[1], 0.0, 0, 0, 1)]
    return np.array(out, np.float32)


# ================================================================= ARACLAR, MOTOR
LASTIK = Mat(srgb((26, 26, 28)), 0.92)
CAM_K = Mat(srgb((26, 36, 46)), 0.30, 0.0)


def _teker(S, T, r=0.5, w=0.32, don=0.0):
    X = rx(PI / 2)
    S.add(CYL, T @ TRS((0, 0, 0), X, (r, w, r)), LASTIK)
    S.add(CYL, T @ TRS((0, 0, 0), X, (r * 0.56, w + 0.03, r * 0.56)), CELIK_A)
    for k in range(5):
        a = don + k * 2 * PI / 5
        S.add(CYL_LO, T @ TRS((math.cos(a) * r * 0.36, math.sin(a) * r * 0.36, 0), X, (0.05, w + 0.06, 0.05)), CELIK_K)


def kamyon(S, T, don=0.0, yuk="kasa", renk=(150, 158, 166), isik=1.0):
    """cekici + yari romork, burun +x, boy ~15 m. yuk: kasa | modul | tanker."""
    G = Mat(srgb(renk), 0.6, 0.15, pat="boya", scale=0.4)
    c = T @ TRS((5.4, 0, 0))
    S.add(mesh("km_kab", lambda: m_chamfer_box(1.9, 2.3, 2.4, 0.16)), c @ TRS((0.5, 2.15, 0)), G)
    S.add(mesh("km_burun", lambda: m_chamfer_box(1.3, 1.15, 2.1, 0.14)), c @ TRS((2.0, 1.45, 0)), G)
    S.add(mesh("km_ruzgar", lambda: m_chamfer_box(1.5, 0.7, 2.2, 0.2)), c @ TRS((0.2, 3.55, 0)), G)
    S.add(BOX, c @ TRS((1.455, 2.65, 0), s=(0.03, 0.85, 2.0)), CAM_K)
    for sz in (-1, 1):
        S.add(BOX, c @ TRS((0.75, 2.6, sz * 1.203), s=(0.95, 0.75, 0.02)), CAM_K)
        S.add(BOX, c @ TRS((1.5, 2.6, sz * 1.42), s=(0.10, 0.55, 0.22)), CELIK_K)
        S.add(CYL, c @ TRS((-0.95, 0.95, sz * 1.0), rz(PI / 2), (0.30, 1.1, 0.30)), CELIK_A)
        S.add(CYL, c @ TRS((-0.62, 2.7, sz * 1.05), s=(0.07, 2.6, 0.07)), CELIK_A)
        S.add(SPH, c @ TRS((2.64, 1.35, sz * 0.78), s=(0.05, 0.13, 0.17)), Mat((0.5, 0.5, 0.45), 0.5, emi=(1.3 * isik, 1.2 * isik, 1.0 * isik)))
        S.add(BOX, c @ TRS((1.9, 1.02, sz * 1.0), s=(1.25, 0.10, 0.42)), CELIK_K)
        _teker(S, c @ TRS((1.9, 0.5, sz * 1.0)), don=don)
        for x in (-1.5, -2.6):
            _teker(S, c @ TRS((x, 0.5, sz * 0.98)), w=0.45, don=don)
        for x in (-5.2, -6.35):
            _teker(S, T @ TRS((x, 0.5, sz * 0.98)), w=0.45, don=don)
    for k in range(5):
        S.add(BOX, c @ TRS((2.66, 1.2 + 0.13 * k, 0), s=(0.03, 0.05, 1.1)), CELIK_K)
    S.add(BOX, c @ TRS((2.62, 0.72, 0), s=(0.25, 0.32, 2.3)), CELIK_K)
    S.add(BOX, c @ TRS((-0.6, 0.85, 0), s=(5.6, 0.28, 0.9)), CELIK_K)
    S.add(BOX, T @ TRS((-1.8, 1.22, 0), s=(11.4, 0.26, 2.4)), CELIK_K)
    if yuk == "kasa":
        S.add(mesh("km_kasa", lambda: m_chamfer_box(11.3, 2.75, 2.5, 0.06)), T @ TRS((-1.8, 2.75, 0)), Mat(srgb((158, 160, 158)), 0.75, 0.05, pat="boya", scale=0.3))
        S.add(mesh("km_nervur", lambda: cok(m_box(), [TRS((-7.2 + 0.6 * k, 2.75, sz * 1.262), s=(0.07, 2.5, 0.03)) for k in range(19) for sz in (-1, 1)])), T, CELIK_A)
        S.add(BOX, T @ TRS((-1.8, 1.42, 0), s=(11.2, 0.08, 2.54)), Mat(srgb((160, 60, 40)), 0.7))
    elif yuk == "tanker":
        S.add(mesh("km_tank", lambda: m_kabuk([(0.05, -5.5), (0.9, -5.35), (1.18, -5.0), (1.18, 5.0), (0.9, 5.35), (0.05, 5.5)], 0.05, 0, 2 * PI, 48)), T @ TRS((-1.8, 2.55, 0), rz(PI / 2)), CELIK_A)
        for x in (-5.4, -3.0, -0.6, 1.8):
            S.add(mesh("km_tcem", lambda: m_torus(1.19, 0.05, 48, 8)), T @ TRS((x, 2.55, 0), rz(PI / 2)), CELIK_K)
    elif yuk == "modul":
        for x in (-5.4, -1.8, 1.8):
            S.add(BOX, T @ TRS((x, 1.55, 0), s=(0.4, 0.5, 2.0)), SARI)
        modul(S, T @ TRS((-1.8, 2.75, 0), s=0.66))


def motor(S, T, u=0.0, alev=1.0):
    """dort silindirli motor kesiti: pistonlar iner cikar, yanma parlar, krank doner. ~0,5 m boy, eksen x."""
    r, L, kr = 0.043, 0.145, 0.043
    w = u * 5.0
    S.add(mesh("mt_blok", lambda: m_chamfer_box(0.46, 0.05, 0.16, 0.012)), T @ TRS((0, 0.335, -0.03)), CELIK_K)
    S.add(mesh("mt_karter", lambda: m_chamfer_box(0.50, 0.10, 0.17, 0.02)), T @ TRS((0, -0.105, -0.05)), CELIK_K)
    S.add(BOX, T @ TRS((0, 0.14, -0.085), s=(0.46, 0.36, 0.03)), CELIK)
    for i in range(4):
        x = -0.165 + 0.11 * i
        th = w + (0, PI, PI, 0)[i]
        S.add(mesh("mt_sil", lambda: m_kabuk([(0.052, 0.13), (0.052, 0.31)], 0.008, PI, 2 * PI, 40)), T @ TRS((x, 0, 0)), CELIK_A)
        cy, cz = kr * math.cos(th), kr * math.sin(th)
        y = cy + math.sqrt(L * L - cz * cz)
        S.add(CYL, T @ TRS((x, y + 0.022, 0), s=(r, 0.05, r)), CELIK_A)
        for dy in (0.034, 0.024):
            S.add(CYL, T @ TRS((x, y + dy, 0), s=(r + 0.0008, 0.004, r + 0.0008)), CELIK_K)
        S.add(CYL, T @ align((x, y, 0.0), (x, cy, cz), 0.010), BAKIR)
        S.add(CYL, T @ TRS((x, cy, cz), rz(PI / 2), (0.017, 0.030, 0.017)), CELIK_A)
        for dx in (-0.022, 0.022):
            S.add(BOX, T @ TRS((x + dx, cy * 0.3, cz * 0.3), rx(th), (0.010, 0.115, 0.045)), CELIK)
        S.add(CYL, T @ TRS((x, 0.345, 0), s=(0.008, 0.07, 0.008)), CELIK_A)          # buji
        faz = ((th + (0, 2 * PI, 0, 2 * PI)[i]) % (4 * PI)) / (2 * PI)
        g = alev * max(0.0, 1.0 - faz * 2.2) if faz < 0.46 else 0.0
        if g > 0.01:
            top = 0.31
            yb = y + 0.05
            for k in range(5):
                S.particle(tuple((T @ np.array([x + (k - 2) * 0.014, (top + yb) / 2, 0.012, 1.0]))[:3]), 0.026 + 0.02 * faz, (1.0, 0.52, 0.16, 0.42 * g), add=True)
    S.add(CYL, T @ TRS((0, 0, 0), rz(PI / 2), (0.014, 0.56, 0.014)), CELIK_A)
    S.add(CYL, T @ TRS((0.30, 0, 0), rz(PI / 2), (0.10, 0.025, 0.10)), CELIK)
    for k in range(6):
        a = w + k * PI / 3
        S.add(CYL, T @ TRS((0.315, 0.065 * math.cos(a), 0.065 * math.sin(a)), rz(PI / 2), (0.011, 0.012, 0.011)), CELIK_K)


def kalem(S, T, L=0.175):
    """kursun kalem: altigen govde, konik ahsap uc, grafit uc; eksen x, uc +x."""
    X = rz(-PI / 2)
    S.add(mesh("kl_govde", lambda: m_cyl(6)), T @ TRS((-L / 2, 0, 0), X, (0.0037, L, 0.0037)), Mat(srgb((176, 132, 36)), 0.6, 0.0, pat="boya", scale=20.0))
    S.add(mesh("kl_uc", lambda: m_lathe([(0.0037, 0.0), (0.0012, 0.014)], 36)), T @ TRS((0, 0, 0), X), Mat(srgb((188, 148, 104)), 0.85, 0.0, pat="ahsap", scale=60.0))
    S.add(mesh("kl_grafit", lambda: m_lathe([(0.00125, 0.0), (0.0002, 0.0052)], 28)), T @ TRS((0.0138, 0, 0), X), Mat(srgb((44, 46, 52)), 0.5, 0.3))
    S.add(CYL, T @ TRS((-L - 0.004, 0, 0), X, (0.0039, 0.010, 0.0039)), CELIK_A)
    S.add(CYL, T @ TRS((-L - 0.013, 0, 0), X, (0.0036, 0.010, 0.0036)), Mat(srgb((190, 110, 104)), 0.9))


def ilk_yigin(S, T, n=9, kat=15):
    """1942 grafit yigini: katman katman grafit tugla, ahsap iskele (sade, temsili)."""
    a, h = 0.62, 0.32
    rng = np.random.default_rng(4)
    for m in range(3):
        Ts = []
        rr = np.random.default_rng(4)
        for k in range(kat):
            R = n * (1.0 if k < 8 else 1.0 - 0.09 * (k - 7))
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    q = rr.integers(0, 3)
                    d = math.hypot(i, j)
                    if d <= R and d > R - 1.9 or (k == kat - 1 and d <= R):
                        if q == m:
                            Ts.append(TRS((i * a, (k + 0.5) * h, j * a), s=(a - 0.02, h - 0.015, a - 0.02)))
        S.add(mesh("iy_%d" % m, lambda Ts=Ts: cok(m_box(), Ts)), T, GRAFIT[m])
    AH = Mat(srgb((124, 96, 64)), 0.9, 0.0, pat="ahsap", scale=1.2)
    for x in (-6.6, -3.3, 0.0, 3.3, 6.6):
        S.add(BOX, T @ TRS((x, 3.0, -6.6), s=(0.16, 6.0, 0.16)), AH)
    for y in (1.5, 3.2, 4.9):
        S.add(BOX, T @ TRS((0, y, -6.6), s=(13.4, 0.14, 0.14)), AH)
    for sx in (-1, 1):
        for z in (-5.0, -1.5, 2.0):
            S.add(BOX, T @ TRS((sx * 6.7, 2.4, z), s=(0.15, 4.8, 0.15)), AH)
        for y in (1.6, 3.4):
            S.add(BOX, T @ TRS((sx * 6.7, y, -1.5), s=(0.13, 0.13, 8.0)), AH)


def ayak(S, T, y0, x=(-2.2, 2.2), R=3.8):
    """yatik tank icin beton/celik beşik ayaklar; y0 zemin (yerel)."""
    for xx in x:
        S.add(BOX, T @ TRS((xx, (y0 - R * 0.72) / 2, -0.4), s=(0.7, -(y0 + R * 0.72), 4.6)), BETON)


def tuz_dongusu(S, T, u=0.0):
    """erimis tuz fikri: icinde parlayan sivi yakit tuzu olan kap, dongu borusu, isi degistirici (temsili)."""
    TUZ = Mat(srgb((230, 130, 50)), 0.7, 0.0, emi=(0.50, 0.17, 0.035), alpha=0.72)
    S.add(mesh("tz_kap", lambda: m_kabuk([(0.05, 0.0), (1.2, 0.12), (1.75, 0.6), (1.9, 1.2), (1.9, 4.2), (1.75, 4.8), (1.2, 5.25), (0.05, 5.4)], 0.09, PI, 2 * PI, 64)), T, CELIK)
    S.add(mesh("tz_sivi", lambda: m_kabuk([(1.74, 0.75), (1.79, 1.25), (1.79, 4.3)], 1.72, PI, 2 * PI, 48)), T, TUZ)
    for x in (-1.2, -0.6, 0.0, 0.6, 1.2):
        S.add(BOX, T @ TRS((x, 2.4, -0.05), s=(0.22, 2.6, 0.5)), GRAFIT[0])
    S.add(mesh("tz_ihx", lambda: m_kabuk([(0.75, 0.6), (0.75, 4.4)], 0.07, PI, 2 * PI, 40)), T @ TRS((5.0, 0, 0)), CELIK)
    S.add(mesh("tz_ihxt", lambda: cok(m_cyl(12), [TRS((x, 2.5, z), s=(0.055, 3.6, 0.055)) for (x, z) in _izgara_daire(0.17, 0.62) if z <= 0.02])), T @ TRS((5.0, 0, 0)), BAKIR)
    ust = [(0.0, 5.3, -0.1), (0.0, 6.3, -0.1), (5.0, 6.3, -0.1), (5.0, 4.4, -0.1)]
    alt = [(5.0, 0.6, -0.1), (5.0, -0.7, -0.1), (0.0, -0.7, -0.1), (0.0, 0.1, -0.1)]
    S.add(mesh("tz_ust", lambda: m_tube(yumusak_yol(ust, 0.5), 0.2, 24)), T, TURUNCU)
    S.add(mesh("tz_alt", lambda: m_tube(yumusak_yol(alt, 0.5), 0.2, 24)), T, BAKIR)
    rng = np.random.default_rng(6)
    for q in range(90):
        f = (u * rng.uniform(0.05, 0.10) + rng.uniform()) % 1.0
        x = rng.uniform(-1.6, 1.6)
        S.particle(tuple((T @ np.array([x + 0.08 * math.sin(4 * f + q), 0.9 + 3.3 * f, 0.10, 1.0]))[:3]), 0.055, (1.0, 0.75, 0.35, 0.65 * math.sin(PI * f)), add=True)
    for (pts, faz) in ((ust, 0.0), (alt, 0.5)):
        a = np.array(pts, float)
        seg = np.linalg.norm(np.diff(a, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        for j in range(16):
            s = ((u * 0.10 + j / 16) % 1.0) * cum[-1]
            i = min(len(seg) - 1, int(np.searchsorted(cum, s, "right")) - 1)
            q = a[i] + (a[i + 1] - a[i]) * (s - cum[i]) / seg[i]
            S.particle(tuple((T @ np.array([q[0], q[1], 0.16, 1.0]))[:3]), 0.11, (1.0, 0.8, 0.45, 0.8), add=True)


def portal_vinc(S, T, w=26.0, h=20.0, kanca=8.0):
    """sahadaki portal vinc; kanca yerel y."""
    for sx in (-1, 1):
        for z in (-3.0, 3.0):
            S.add(BOX, T @ TRS((sx * w / 2, h / 2, z), s=(0.9, h, 0.9)), SARI)
        S.add(BOX, T @ TRS((sx * w / 2, 1.0, 0), s=(1.2, 0.8, 8.0)), CELIK_K)
        S.add(BOX, T @ TRS((sx * w / 2, h * 0.6, 0), s=(0.5, 0.5, 6.0)), SARI)
    for z in (-1.4, 1.4):
        S.add(BOX, T @ TRS((0, h, z), s=(w + 3.0, 1.6, 0.8)), SARI)
    S.add(BOX, T @ TRS((0, h + 1.0, 0), s=(3.0, 1.3, 3.4)), CELIK_K)
    for sx in (-0.7, 0.7):
        S.add(CYL_LO, T @ align((sx, h, 0), (sx, kanca, 0), 0.05), CELIK_K)
    S.add(BOX, T @ TRS((0, kanca, 0), s=(2.2, 0.35, 0.4)), CELIK_K)


def cizgili_zemin(S, x0, x1, adim, z0=-9.0, z1=9.0, y=0.0):
    """otopark: asfalt + beyaz park cizgileri."""
    S.add(BOX, TRS(((x0 + x1) / 2, y - 0.05, 0), s=(400, 0.1, 160)), Mat(srgb((62, 63, 66)), 0.95, 0.0, pat="asfalt", scale=0.3))
    n = int(round((x1 - x0) / adim))
    C = Mat(srgb((176, 176, 170)), 0.9, 0.0, pat="boya", scale=0.4)
    for k in range(n + 1):
        S.add(BOX, TRS((x0 + k * adim, y + 0.012, 0), s=(0.28, 0.02, z1 - z0)), C)
    S.add(BOX, TRS(((x0 + x1) / 2, y + 0.012, z0), s=(x1 - x0, 0.02, 0.28)), C)

