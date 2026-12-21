"""Bolum 9 modelleri (2026-12-21): kullanilmis yakitin yolu.

kamp(S,u,...)          : safakta kamp atesi: tas halka, komurlesmis odunlar, gri kul, kulun altindan cikan koz, dal
agaclar(S,...)         : aciklik cevresinde sade igne yaprakli agaclar (arka plan)
yakit_makinesi_su(S,u) : su altinda cekirdek ustu: demet tepeleri, yakit makinesi diregi demeti yukari ceker
kanal(S,u,...)         : su dolu transfer kanali: raylar, araba ustunde yatik demet
havuz(S,...)           : kullanilmis yakit havuzu (~12 m derin): beton duvar + celik astar, dibinde raflar, raf
                         aralarinda bor levhalar, ustte kopru vinc, korkuluk, salon; su yuzeyi istege bagli
kanister / dik_kap / yatay_siginak / kap_sahasi : kuru depolama (celik silindir, dik beton kap, tek aracli garaj
                         buyuklugunde yatay beton siginak, beton zeminli saha + cit)
futbol_sahasi / olimpik_havuz : olcek karsilastirmasi (yigin yuksekligi < 9 m; havuzun yarisindan az hacim)
kaya_kesiti / tunel    : derin jeolojik depo (yuzlerce metre derinde tunel agi, tabandaki deliklerde metal kaplar)
Olculer temsili; kaynak degerleri: NRC (havuz ~40 ft, yakit ustunde >= 20 ft su; kap 2-6 duzine demet; yatay
siginak tek aracli garaj boyu), DOE (futbol sahasi, 10 yarda), IAEA (derin depo yuzlerce metre).
Marka, logo, gercek tesis modeli yok.
"""
import math
import numpy as np
from gercekci import Mat, TRS, srgb, rx, ry, rz, norm, align, m_lathe, m_torus, BOX, CYL, SPH, CYL_LO, SPH_LO
import yakit

# ------------------------------------------------------------------ malzemeler (hepsi mat: PARLAMA YOK)
TOPRAK = Mat(srgb((66, 60, 50)), 1.0, 0.0, pat="toprak", scale=3.0)
KUL = Mat(srgb((96, 94, 91)), 1.0, 0.0, pat="toprak", scale=9.0)
KUL_K = Mat(srgb((78, 76, 74)), 1.0, 0.0, pat="toprak", scale=5.0)
KOMUR = Mat(srgb((30, 27, 25)), 0.95, 0.0, pat="ahsap", scale=6.0)
ODUN = Mat(srgb((96, 74, 54)), 0.9, 0.0, pat="ahsap", scale=3.0)
TAS = Mat(srgb((92, 90, 86)), 0.95, 0.0, pat="beton", scale=6.0)
GOVDE = Mat(srgb((46, 38, 32)), 1.0, 0.0, pat="ahsap", scale=1.0)
IGNE = [Mat(srgb(c), 1.0, 0.0, pat="cim", scale=1.5) for c in ((26, 48, 30), (32, 56, 34), (24, 42, 30))]
CIM = Mat(srgb((58, 70, 44)), 1.0, 0.0, pat="cim", scale=0.6)

BETON = Mat(srgb((132, 129, 123)), 0.94, 0.0, pat="beton", scale=0.35)
BETON_A = Mat(srgb((148, 145, 139)), 0.94, 0.0, pat="beton", scale=0.5)
BETON_K = Mat(srgb((104, 102, 98)), 0.95, 0.0, pat="beton", scale=0.4)
ASTAR = Mat(srgb((150, 156, 160)), 0.72, 0.5, pat="fircali", scale=1.2)
CELIK = Mat(srgb((158, 162, 166)), 0.7, 0.6, pat="fircali", scale=1.5)
CELIK_K = Mat(srgb((88, 92, 98)), 0.75, 0.5, pat="fircali", scale=2.0)
RAF = Mat(srgb((170, 172, 176)), 0.66, 0.6, pat="fircali", scale=4.0)
BOR = Mat(srgb((54, 56, 60)), 0.85, 0.2, pat="duz", scale=1.0)
SARI = Mat(srgb((196, 160, 44)), 0.6, 0.2, pat="boya", scale=1.5)
BOYA_G = Mat(srgb((122, 132, 138)), 0.75, 0.1, pat="boya", scale=1.0)
SU = Mat(srgb((34, 90, 112)), 0.6, 0.0, pat="su", scale=0.25, alpha=0.5)
SU_ALT = Mat(srgb((20, 64, 84)), 1.0, 0.0)
SIYAH = Mat(srgb((12, 13, 15)), 1.0, 0.0)
KAYA = Mat(srgb((92, 90, 88)), 0.97, 0.0, pat="beton", scale=0.06)
KAYA_A = Mat(srgb((118, 112, 104)), 0.97, 0.0, pat="beton", scale=0.06)
KAYA_T = Mat(srgb((104, 100, 96)), 0.97, 0.0, pat="beton", scale=0.8)
CIZGI = Mat(srgb((226, 228, 226)), 0.9, 0.0)
SAHA_CIM = Mat(srgb((62, 104, 54)), 1.0, 0.0, pat="cim", scale=0.3)
SAHA_CIM2 = Mat(srgb((54, 92, 48)), 1.0, 0.0, pat="cim", scale=0.3)
YIGIN = Mat(srgb((120, 124, 128)), 0.8, 0.3, pat="kafes", scale=1 / 0.23)


def _box(S, c, s, m, M=None):
    T = TRS(c, s=s)
    S.add(BOX, T if M is None else M @ T, m)


# ================================================================== kamp atesi
_KUL_PROF = [(0.52, 0.0), (0.47, 0.03), (0.38, 0.065), (0.25, 0.095), (0.12, 0.112), (0.0, 0.118)]
KOZ_P = (0.08, 0.10, 0.06)         # kozun cikacagi yer (kulun tepesine yakin)


def kamp(S, u, kor=1.0, acik=0.0, ufle=0.0, dal=0.0, sonme=0.0):
    """acik 0..1: dal kulu aralar, koz gorunur; ufle 0..1: koz kizarir; sonme 0..1: koz soner (sahne 6)."""
    S.add(CYL, TRS((0, -0.05, 0), s=(60, 0.1, 60)), TOPRAK)
    S.add(CYL, TRS((0, -0.048, 0), s=(0.85, 0.1, 0.85)), KUL_K)
    rng = np.random.default_rng(9)
    for k in range(15):
        a = k / 15 * 2 * math.pi + rng.uniform(-0.08, 0.08)
        r = 0.62 + rng.uniform(-0.03, 0.03)
        s = (0.08 + rng.uniform(0, 0.05), 0.035 + rng.uniform(0, 0.025), 0.065 + rng.uniform(0, 0.04))
        f1 = rng.uniform(0.75, 1.2)
        S.add(SPH, TRS((math.cos(a) * r, s[1] * 0.45, math.sin(a) * r), ry(rng.uniform(0, 6.28)) @ rz(rng.uniform(-0.25, 0.25)), s),
              TAS.but(col=tuple(c * f1 for c in TAS.col)))
        S.add(SPH, TRS((math.cos(a) * (r + 0.03), s[1] * 0.35, math.sin(a) * (r + 0.03)), ry(rng.uniform(0, 6.28)), (s[0] * 0.7, s[1] * 0.8, s[2] * 0.6)),
              TAS.but(col=tuple(c * f1 * 0.9 for c in TAS.col)))
    # kul ve komur kirintilari, cubuk parcalari, cevrede cam igneleri
    rk = np.random.default_rng(21)
    for k in range(70):
        a = rk.uniform(0, 2 * math.pi)
        r = 0.5 * math.sqrt(rk.uniform(0, 1))
        y = max(0.0, 0.118 * (1 - (r / 0.52) ** 1.6))
        s = (0.008 + rk.uniform(0, 0.02), 0.004 + rk.uniform(0, 0.008), 0.008 + rk.uniform(0, 0.02))
        S.add(BOX, TRS((math.cos(a) * r, y, math.sin(a) * r), ry(rk.uniform(0, 3)) @ rx(rk.uniform(-0.4, 0.4)), s),
              KOMUR if k % 3 == 0 else (KUL_K if k % 3 == 1 else KUL.but(col=srgb((150, 148, 144)))))
    for k in range(40):
        a = rk.uniform(0, 2 * math.pi)
        r = rk.uniform(0.8, 2.6)
        b = (math.cos(a) * r, 0.004, math.sin(a) * r)
        d = rk.uniform(0, math.pi)
        L = rk.uniform(0.05, 0.25)
        S.add(CYL_LO, align(b, (b[0] + math.cos(d) * L, 0.006, b[2] + math.sin(d) * L), 0.003 + rk.uniform(0, 0.004)), ODUN if k % 2 else KOMUR)
    S.add(("kul_tepe", lambda: m_lathe(_KUL_PROF, 64, cap1=False)), TRS((0, 0, 0)), KUL)
    # komurlesmis odun parcalari (yari gomulu)
    for (a, b, r) in (((-0.34, 0.05, -0.12), (0.05, 0.13, 0.02), 0.035), ((0.30, 0.04, -0.22), (-0.02, 0.12, -0.02), 0.03),
                      ((0.05, 0.04, 0.36), (0.02, 0.12, 0.05), 0.032), ((-0.40, 0.03, 0.20), (-0.15, 0.06, 0.10), 0.028)):
        S.add(CYL, align(a, b, r), KOMUR)
    # kulun acilan yeri: koyu cukur + koz parcalari
    g = clamp((acik - 0.15) / 0.6) * kor * (1 - sonme)
    if acik > 0.01:
        S.add(SPH, TRS((KOZ_P[0], KOZ_P[1] - 0.01, KOZ_P[2]), s=(0.075 * acik + 0.01, 0.022, 0.06 * acik + 0.01)), KUL_K)
    pul = 0.55 + 0.45 * ufle + 0.06 * math.sin(u * 7.1) + 0.04 * math.sin(u * 13.3)
    rr = np.random.default_rng(4)
    for i in range(16):
        p = (KOZ_P[0] + rr.uniform(-0.06, 0.06), KOZ_P[1] + 0.004 + rr.uniform(0, 0.012), KOZ_P[2] + rr.uniform(-0.05, 0.05))
        s = (0.016 + rr.uniform(0, 0.016), 0.010 + rr.uniform(0, 0.008), 0.016 + rr.uniform(0, 0.014))
        e = g * pul * (0.7 + 0.3 * rr.uniform())
        S.add(BOX, TRS(p, ry(rr.uniform(0, 3)) @ rx(rr.uniform(-0.3, 0.3)), s),
              KOMUR.but(emi=(1.7 * e, 0.36 * e, 0.05 * e), col=srgb((40, 30, 26))))
    if g > 0.01:
        S.light((KOZ_P[0], KOZ_P[1] + 0.12, KOZ_P[2]), 0.9, (1.0, 0.42, 0.12), 0.55 * g * pul)
        S.particle((KOZ_P[0], KOZ_P[1] + 0.01, KOZ_P[2]), 0.16, (1.0, 0.42, 0.10, 0.22 * g * pul), add=True)
        if ufle > 0.05:              # ufleyince havalanan kul tozu ve kucuk kivilcimlar
            for i in range(26):
                ph = (u * 0.9 + i / 26) % 1.0
                q = (KOZ_P[0] - 0.08 * ph + 0.02 * math.sin(i * 2.1), KOZ_P[1] + 0.02 + 0.16 * ph, KOZ_P[2] + 0.05 * math.sin(i * 1.3) * ph)
                if i % 4 == 0:
                    S.particle(q, 0.004, (1.0, 0.55, 0.18, 0.7 * ufle * (1 - ph) * g), add=True)
                else:
                    S.particle(q, 0.012, (0.62, 0.6, 0.58, 0.18 * ufle * (1 - ph)), kind=1, seed=i * 0.7)
    if dal > 0.001:                 # elde tutulan dal: ucu kozun yanina
        tip = np.array((KOZ_P[0] + 0.03, KOZ_P[1] + 0.005 + 0.03 * (1 - dal), KOZ_P[2] + 0.01))
        base = tip + np.array((0.55, 0.42, 0.45)) * (0.9 + 0.1 * dal)
        base = base + np.array((0.03 * math.sin(u * 1.8), 0.0, -0.03 * math.sin(u * 1.8))) * acik * (1 - acik)
        S.add(CYL, align(tip, base, 0.011), ODUN)
        S.add(CYL, align(tip, tip + (base - tip) * 0.12, 0.0115), KOMUR)


def agaclar(S, n=46, r0=9.0, r1=24.0, seed=3):
    rng = np.random.default_rng(seed)
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(r0, r1)
        x, z = math.cos(a) * r, math.sin(a) * r
        h = rng.uniform(7, 13)
        S.add(CYL_LO, TRS((x, h * 0.4, z), s=(0.09 * h / 10, h * 0.8, 0.09 * h / 10)), GOVDE)
        m = IGNE[k % 3]
        S.add(SPH, TRS((x, h * 0.55, z), ry(rng.uniform(0, 6)), (h * 0.17, h * 0.40, h * 0.16)), m)
        S.add(SPH, TRS((x, h * 0.86, z), ry(rng.uniform(0, 6)), (h * 0.10, h * 0.2, h * 0.10)), m)
    # kutuk oturak
    S.add(CYL, TRS((-1.6, 0.18, 0.9), ry(0.4) @ rz(math.pi / 2), (0.18, 1.6, 0.18)), ODUN)


def clamp(x):
    return max(0.0, min(1.0, x))


# ================================================================== yakit degisimi (su altinda)
def yakit_makinesi_su(S, u, kalk=0.0, bos=None, hl=0.0):
    """cekirdek ustu, su altinda. kalk 0..1: demet cekirdekten 4,4 m yukari cekilir. bos: bos kalan konum indeksi."""
    pos = yakit.core_positions()
    k_sec = bos if bos is not None else 96
    for k, (x, z) in enumerate(pos):
        if k == k_sec:
            continue
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    S.add(CYL, TRS((0, -0.12, 0), s=(2.25, 0.24, 2.25)), CELIK_K)
    x, z = pos[k_sec]
    y = 4.4 * kalk
    yakit.assembly(S, TRS((x, y, z)), lod=0, glow=0.0)
    top = y + 0.07 + yakit.ROD_L + 0.09
    S.add(BOX, TRS((x, top + 0.12, z), s=(0.24, 0.24, 0.24)), CELIK)               # tutucu
    S.add(CYL, TRS((x, top + 0.24 + 6.0, z), s=(0.09, 12.0, 0.09)), CELIK)        # direk
    S.add(CYL, TRS((x, top + 0.24 + 6.0, z), s=(0.16, 12.0, 0.16)), CELIK.but(alpha=0.35))
    if hl > 0:
        S.light((x, y + 2.0, z + 0.6), 2.2, (0.6, 0.85, 1.0), 0.6 * hl)
    return (x, y, z)


def kanal(S, u, ilerle=0.0):
    """su dolu transfer kanali: iki beton duvar, raylar, araba ustunde yatik demet (x yonunde ilerler)."""
    L = 30.0
    for sz in (-1, 1):
        _box(S, (0, 2.5, sz * 1.6), (L, 5.0, 0.4), BETON_K)
    _box(S, (0, -0.1, 0), (L, 0.2, 3.6), BETON_K)
    for sz in (-1, 1):
        _box(S, (0, 0.06, sz * 0.5), (L, 0.08, 0.08), CELIK)
    x = -8.0 + 16.0 * ilerle
    _box(S, (x, 0.3, 0), (4.6, 0.3, 1.2), CELIK_K)
    for sx in (-1.7, 1.7):
        for sz in (-0.5, 0.5):
            S.add(CYL, TRS((x + sx, 0.16, sz), rx(math.pi / 2), (0.14, 0.1, 0.14)), CELIK)
    _box(S, (x - 2.1, 0.75, 0), (0.25, 0.6, 0.5), CELIK)
    yakit.assembly(S, TRS((x - 1.95, 0.62, 0), rz(-math.pi / 2)), lod=0)


# ================================================================== kullanilmis yakit havuzu
PX0, PX1, PZ0, PZ1, PY0 = -6.0, 6.0, -4.0, 4.0, -12.5          # havuz ici (deck y=0)
SU_Y = -0.7
RAF_X0, RAF_X1, RAF_Z0, RAF_Z1 = -5.6, 2.4, -3.6, 3.6
RAF_P = 0.28
RAF_Y0, RAF_H = PY0 + 0.3, 3.9
RAF_NX = int(round((RAF_X1 - RAF_X0) / RAF_P))
RAF_NZ = int(round((RAF_Z1 - RAF_Z0) / RAF_P))


def raf_hucre(i, j):
    return (RAF_X0 + (i + 0.5) * RAF_P, RAF_Z0 + (j + 0.5) * RAF_P)


def raf_dolu(i, j):
    h = (i * 7919 + j * 104729) % 97
    return h < 74 or (i > RAF_NX - 6 and j > RAF_NZ - 6 and False)


def havuz(S, u=0.0, yuzey=True, salon=True, bor_hl=0.0, cerenkov=0.0, kopru_x=-1.0, kanca_y=None, kanca_demet=False,
          kap=0.0, kap_y=None, kap_dolu=0, kap_kapak=0.0, dolu_k=1.0, raf_isik=0.0):
    """kap: 0 yok, 1 havuz kosesinde celik silindir (kap_y tabani); kap_dolu: yerlestirilmis demet sayisi."""
    # duvarlar (kalin beton) + ic celik astar
    W = 1.8
    _box(S, (0, (PY0 - 1.0) / 2, PZ0 - W / 2), (PX1 - PX0 + 2 * W, -PY0 + 1.0, W), BETON)
    _box(S, (0, (PY0 - 1.0) / 2, PZ1 + W / 2), (PX1 - PX0 + 2 * W, -PY0 + 1.0, W), BETON)
    _box(S, (PX0 - W / 2, (PY0 - 1.0) / 2, 0), (W, -PY0 + 1.0, PZ1 - PZ0), BETON)
    _box(S, (PX1 + W / 2, (PY0 - 1.0) / 2, 0), (W, -PY0 + 1.0, PZ1 - PZ0), BETON)
    _box(S, (0, PY0 - 0.5, 0), (PX1 - PX0 + 2 * W, 1.0, PZ1 - PZ0 + 2 * W), BETON)
    t = 0.02
    _box(S, (0, PY0 / 2, PZ0 + t), (PX1 - PX0, -PY0, 0.04), ASTAR)
    _box(S, (0, PY0 / 2, PZ1 - t), (PX1 - PX0, -PY0, 0.04), ASTAR)
    _box(S, (PX0 + t, PY0 / 2, 0), (0.04, -PY0, PZ1 - PZ0), ASTAR)
    _box(S, (PX1 - t, PY0 / 2, 0), (0.04, -PY0, PZ1 - PZ0), ASTAR)
    _box(S, (0, PY0 + 0.02, 0), (PX1 - PX0, 0.04, PZ1 - PZ0), ASTAR)
    # derinlik isaret seritleri (her 1 m) ince koyu
    for d in range(1, 13):
        _box(S, (PX1 - 0.05, -d, PZ0 + 0.6), (0.02, 0.04, 0.5), CELIK_K)
    # raflar: uzun ince levhalar (hucre duvarlari) + levha aralarinda koyu bor levhalar
    yc = RAF_Y0 + RAF_H / 2
    for i in range(RAF_NX + 1):
        x = RAF_X0 + i * RAF_P
        _box(S, (x, yc, (RAF_Z0 + RAF_Z1) / 2), (0.008, RAF_H, RAF_Z1 - RAF_Z0), RAF)
        _box(S, (x + 0.016, yc - 0.02, (RAF_Z0 + RAF_Z1) / 2), (0.018, RAF_H - 0.04, RAF_Z1 - RAF_Z0 - 0.04),
             BOR.but(emi=(0.12 * bor_hl, 0.4 * bor_hl, 0.8 * bor_hl)) if bor_hl > 0 else BOR)
    for j in range(RAF_NZ + 1):
        z = RAF_Z0 + j * RAF_P
        _box(S, ((RAF_X0 + RAF_X1) / 2, yc, z), (RAF_X1 - RAF_X0, RAF_H, 0.008), RAF)
        _box(S, ((RAF_X0 + RAF_X1) / 2, yc - 0.02, z + 0.016), (RAF_X1 - RAF_X0 - 0.04, RAF_H - 0.04, 0.018),
             BOR.but(emi=(0.12 * bor_hl, 0.4 * bor_hl, 0.8 * bor_hl)) if bor_hl > 0 else BOR)
    _box(S, ((RAF_X0 + RAF_X1) / 2, RAF_Y0 - 0.15, 0), (RAF_X1 - RAF_X0 + 0.1, 0.3, RAF_Z1 - RAF_Z0 + 0.1), CELIK_K)
    n_dolu = 0
    for i in range(RAF_NX):
        for j in range(RAF_NZ):
            if raf_dolu(i, j) and ((i * 31 + j * 17) % 100) / 100.0 < dolu_k:
                x, z = raf_hucre(i, j)
                yakit.assembly(S, TRS((x, RAF_Y0 + 0.12, z)), lod=1)
                n_dolu += 1
    if cerenkov > 0:            # yeni konmus demetlerin ustunde soluk mavi isima (Cerenkov)
        for (i, j) in ((3, 4), (4, 4), (3, 5), (5, 6), (6, 5), (4, 7)):
            x, z = raf_hucre(i, j)
            for y in (0.4, 1.4, 2.6, 3.6):
                S.particle((x, RAF_Y0 + y, z), 0.32, (0.12, 0.42, 1.0, 0.05 * cerenkov), add=True)
            S.light((x, RAF_Y0 + 3.0, z), 1.2, (0.1, 0.4, 1.0), 0.25 * cerenkov)
    if raf_isik > 0:
        S.light((-1.6, RAF_Y0 + RAF_H + 2.5, 0), 8.0, (0.8, 0.92, 1.0), 0.25 * raf_isik)
    # kap yukleme alani: celik silindir
    if kap > 0:
        ky = PY0 + 0.05 if kap_y is None else kap_y
        kanister(S, TRS((4.3, ky, 0.0)), cut=0.0, dolu=kap_dolu, kapak=kap_kapak, acik_ust=True)
        S.add(CYL, TRS((4.3, ky + 5.4 + 6.5, 0.0), s=(0.05, 13.0, 0.05)), CELIK) if kap_y is not None and kap_y > PY0 + 0.1 else None
    # kenar: deck (havuz acikligi cevresinde 4 parca), korkuluk
    D = 14.0
    _box(S, (0, -0.15, PZ0 - W - D / 2 + W), (PX1 - PX0 + 2 * D, 0.3, D), BETON_A)
    _box(S, (0, -0.15, PZ1 + D / 2), (PX1 - PX0 + 2 * D, 0.3, D), BETON_A)
    _box(S, (PX0 - D / 2, -0.15, 0), (D, 0.3, PZ1 - PZ0), BETON_A)
    _box(S, (PX1 + D / 2, -0.15, 0), (D, 0.3, PZ1 - PZ0), BETON_A)
    for (a, b) in (((PX0 - 0.4, PZ0 - 0.4), (PX1 + 0.4, PZ0 - 0.4)), ((PX0 - 0.4, PZ1 + 0.4), (PX1 + 0.4, PZ1 + 0.4)),
                   ((PX0 - 0.4, PZ0 - 0.4), (PX0 - 0.4, PZ1 + 0.4))):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = int(L / 1.5) + 1
        for k in range(n + 1):
            p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            S.add(CYL_LO, TRS((p[0], 0.55, p[1]), s=(0.025, 1.1, 0.025)), SARI)
        for y in (0.55, 1.08):
            S.add(CYL_LO, align((a[0], y, a[1]), (b[0], y, b[1]), 0.022), SARI)
    # kopru vinc (deck uzerindeki raylarda x yonunde gezer)
    for sz in (-1, 1):
        _box(S, (0, 0.12, sz * (PZ1 + 1.2)), (PX1 - PX0 + 4, 0.16, 0.25), CELIK_K)
    if kopru_x is not None:
        bx = kopru_x
        _box(S, (bx, 1.9, 0), (0.7, 0.6, PZ1 - PZ0 + 3.2), SARI)
        for sz in (-1, 1):
            _box(S, (bx, 1.0, sz * (PZ1 + 1.2)), (0.9, 1.6, 0.5), SARI)
        _box(S, (bx, 2.55, 0.0), (1.4, 0.8, 1.4), BOYA_G)
        if kanca_y is not None:
            S.add(CYL, TRS((bx, (2.2 + kanca_y) / 2, 0.0), s=(0.08, 2.2 - kanca_y, 0.08)), CELIK)
            _box(S, (bx, kanca_y - 0.1, 0.0), (0.26, 0.2, 0.26), CELIK)
            if kanca_demet:
                yakit.assembly(S, TRS((bx, kanca_y - 0.2 - 3.82, 0.0)), lod=0)
    if yuzey:
        S.add(BOX, TRS((0, SU_Y, 0), s=(PX1 - PX0, 0.02, PZ1 - PZ0)), SU)
    if salon:
        H = 18.0
        _box(S, (0, H, 0), (60, 0.4, 44), BOYA_G)
        for sx in (-1, 1):
            _box(S, (sx * 26, H / 2, 0), (0.5, H, 44), BETON_A)
        _box(S, (0, H / 2, -20), (52, H, 0.5), BETON_A)
        _box(S, (0, H / 2, 22), (52, H, 0.5), BETON_A)
        for k in range(-2, 3):
            S.light((k * 8.0, H - 1.0, 0), 22.0, (0.95, 0.97, 1.0), 0.2)
    return n_dolu


# ================================================================== kuru depolama
KAN_R, KAN_H = 0.85, 4.8


def _kanister_konum(n=32, p=0.235):
    out = []
    for i in range(-4, 4):
        for j in range(-4, 4):
            x, z = (i + 0.5) * p, (j + 0.5) * p
            if math.hypot(abs(x) + p / 2, abs(z) + p / 2) < KAN_R * 0.97:
                out.append((x, z))
    return out[:n]


def kanister(S, T, cut=0.0, dolu=32, kapak=1.0, kaynak=0.0, acik_ust=False):
    """celik silindir (cap ~1,7 m, boy ~4,8 m). cut>0: on yarisi kesik (sepet + demetler gorunur)."""
    if cut > 0:
        S.add(("kan_kes", lambda: yakit.m_arc_tube(KAN_R, KAN_R - 0.03, math.pi, 2 * math.pi, 72)), T @ TRS((0, KAN_H / 2, 0), s=(1, KAN_H, 1)), CELIK)
    else:
        S.add(("kan_govde", lambda: m_lathe([(KAN_R, 0.0), (KAN_R, KAN_H)], 72, cap0=True)), T, CELIK)
        for y in (0.06, KAN_H - 0.05):
            S.add(("kan_halka", lambda: m_torus(1.0, 0.02, 96, 8)), T @ TRS((0, y, 0), s=(KAN_R + 0.005, 1, KAN_R + 0.005)), CELIK_K)
    pos = _kanister_konum()
    p = 0.235
    for (x, z) in pos:                      # sepet hucreleri (ince plakalar)
        if cut > 0 and z > 0.05:
            continue
        S.add(BOX, T @ TRS((x, KAN_H / 2, z - p / 2), s=(p, KAN_H - 0.3, 0.008)), RAF)
    for k, (x, z) in enumerate(pos):
        if k < dolu:
            yakit.assembly(S, T @ TRS((x, 0.15, z), s=(1, 1.15, 1)), lod=1)
    if kapak > 0:
        y = KAN_H + 0.6 * (1 - kapak)
        S.add(CYL, T @ TRS((0, y + 0.12, 0), s=(KAN_R - 0.01, 0.24, KAN_R - 0.01)), CELIK)
        if kaynak > 0:
            S.add(("kan_kaynak", lambda: m_torus(KAN_R - 0.01, 0.03, 96, 8)), T @ TRS((0, y + 0.24, 0)),
                  CELIK.but(emi=(2.2 * kaynak, 0.9 * kaynak, 0.3 * kaynak)))
    elif not acik_ust:
        pass


def dik_kap(S, T, cut=0.0, kanister_on=True):
    """dik beton kap: beton govde (cap ~3,4 m, boy ~5,8 m), celik ust kapak, alt/ust hava delikleri."""
    R, H = 1.7, 5.8
    if cut > 0:
        S.add(("dik_kes", lambda: yakit.m_arc_tube(R, KAN_R + 0.12, math.pi, 2 * math.pi, 72)), T @ TRS((0, H / 2, 0), s=(1, H, 1)), BETON)
        S.add(("dik_ic", lambda: yakit.m_arc_tube(KAN_R + 0.13, KAN_R + 0.10, math.pi, 2 * math.pi, 72)), T @ TRS((0, H / 2, 0), s=(1, H, 1)), CELIK_K)
        if kanister_on:
            kanister(S, T @ TRS((0, 0.4, 0)), cut=1.0)
    else:
        S.add(("dik_govde", lambda: m_lathe([(R, 0.0), (R, H)], 72)), T, BETON)
    if cut <= 0:
        S.add(CYL, T @ TRS((0, H + 0.12, 0), s=(R + 0.02, 0.24, R + 0.02)), CELIK_K)
    S.add(CYL, T @ TRS((0, 0.15, 0), s=(R + 0.05, 0.3, R + 0.05)), BETON_K)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        if cut > 0 and math.sin(a) > -0.05:
            continue
        for y in (0.55, H - 0.5):
            S.add(BOX, T @ TRS((math.cos(a) * R, y, math.sin(a) * R), ry(-a), (0.06, 0.28, 0.7)), SIYAH)


def yatay_siginak(S, T, n=6, cut_k=-1):
    """yatay beton siginaklar (her biri tek aracli garaj boyunda: ~3,0 x 4,6 x 6,0 m), yan yana."""
    w, h, d = 3.2, 4.6, 6.2
    for k in range(n):
        M = T @ TRS(((k - (n - 1) / 2) * (w + 0.1), 0, 0))
        if k == cut_k:
            for sx in (-1, 1):
                S.add(BOX, M @ TRS((sx * (w / 2 - 0.3), h / 2, 0), s=(0.6, h, d)), BETON_A)
            S.add(BOX, M @ TRS((0, h - 0.3, -0.2), s=(w, 0.6, d - 0.4)), BETON_A)
            S.add(BOX, M @ TRS((0, h / 2, -d / 2 + 0.3), s=(w, h, 0.6)), BETON_A)
            S.add(BOX, M @ TRS((0, 0.3, 0), s=(w, 0.6, d)), BETON_A)
            S.add(BOX, M @ TRS((0, 1.0, 0), s=(1.2, 0.3, d - 1.2)), CELIK_K)
            S.add(("kan_yatay", lambda: m_lathe([(KAN_R, 0.0), (KAN_R, KAN_H)], 72, cap0=True, cap1=True)),
                  M @ TRS((0, 1.15 + KAN_R, -KAN_H / 2 + 0.1), rx(math.pi / 2)), CELIK)
        else:
            S.add(BOX, M @ TRS((0, h / 2, 0), s=(w, h, d)), BETON_A)
            S.add(BOX, M @ TRS((0, h * 0.42, d / 2 + 0.08), s=(w * 0.72, h * 0.62, 0.16)), BETON)       # kapak
            S.add(BOX, M @ TRS((0, h + 0.15, 0.6), s=(w * 0.6, 0.3, 0.5)), BETON)                      # havalandirma
        S.add(BOX, M @ TRS((0, h * 0.06, d / 2 + 0.2), s=(w * 0.5, 0.22, 0.12)), SIYAH)


def kap_sahasi(S, T, nx=6, nz=3, cut=None, cit=True):
    """beton zeminli saha: dik kaplar sira sira, cevresinde cit."""
    S.add(BOX, T @ TRS((0, -0.3, 0), s=(nx * 5.2 + 10, 0.6, nz * 5.2 + 10)), BETON_A)
    for i in range(nx):
        for j in range(nz):
            p = ((i - (nx - 1) / 2) * 5.2, 0, (j - (nz - 1) / 2) * 5.2)
            dik_kap(S, T @ TRS(p), cut=1.0 if cut == (i, j) else 0.0)
    if cit:
        X, Z = nx * 5.2 / 2 + 8, nz * 5.2 / 2 + 8
        for (a, b) in (((-X, -Z), (X, -Z)), ((X, -Z), (X, Z)), ((X, Z), (-X, Z)), ((-X, Z), (-X, -Z))):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = int(L / 3.0)
            for k in range(n + 1):
                q = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                S.add(CYL_LO, T @ TRS((q[0], 1.4, q[1]), s=(0.05, 2.8, 0.05)), CELIK)
            S.add(BOX, T @ TRS(((a[0] + b[0]) / 2, 1.35, (a[1] + b[1]) / 2), ry(-math.atan2(b[1] - a[1], b[0] - a[0])), (L, 2.5, 0.02)),
                  Mat(srgb((150, 156, 160)), 0.8, 0.4, pat="kafes", scale=6.0, alpha=0.55))


# ================================================================== olcek
YARD = 0.9144


def futbol_sahasi(S, T, yigin_h=0.0):
    """Amerikan futbolu sahasi (120 x 53,3 yarda, uc bolgeler dahil); yigin_h: tum yakitin yigin yuksekligi (m)."""
    L, W = 120 * YARD, 53.33 * YARD
    S.add(BOX, T @ TRS((0, -0.05, 0), s=(L + 30, 0.1, W + 30)), CIM)
    for k in range(24):
        x = -L / 2 + (k + 0.5) * L / 24
        S.add(BOX, T @ TRS((x, 0.005, 0), s=(L / 24, 0.01, W)), SAHA_CIM if k % 2 else SAHA_CIM2)
    for yd in range(10, 111, 5):
        x = -L / 2 + yd * YARD
        S.add(BOX, T @ TRS((x, 0.02, 0), s=(0.12, 0.01, W)), CIZGI)
    for sz in (-1, 1):
        S.add(BOX, T @ TRS((0, 0.02, sz * W / 2), s=(L, 0.01, 0.15)), CIZGI)
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * L / 2, 0.02, 0), s=(0.15, 0.01, W)), CIZGI)
        x = sx * (L / 2 + 1.0)
        S.add(CYL, T @ TRS((x, 1.5, 0), s=(0.1, 3.0, 0.1)), SARI)
        S.add(CYL, T @ TRS((x, 3.0, 0), rx(math.pi / 2), (0.07, 5.6, 0.07)), SARI)
        for sz in (-1, 1):
            S.add(CYL, T @ TRS((x, 3.0 + 4.6, sz * 2.8), s=(0.06, 9.2, 0.06)), SARI)
    if yigin_h > 0.01:
        Lx, Wz = 100 * YARD, W - 2.0
        S.add(BOX, T @ TRS((0, yigin_h / 2, 0), s=(Lx, yigin_h, Wz)), YIGIN)


def olimpik_havuz(S, T, dolu=0.0):
    """50 x 25 m, ~2 m derin. dolu 0..1: havuzun yarisindan az hacimde kutu (2.000 ton yakit)."""
    L, W, D = 50.0, 25.0, 2.0
    for sz in (-1, 1):
        S.add(BOX, T @ TRS((0, -1.3, sz * (W / 2 + 4)), s=(L + 16, 2.6, 8)), BETON_A)
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * (L / 2 + 4), -1.3, 0), s=(8, 2.6, W)), BETON_A)
    S.add(BOX, T @ TRS((0, -D - 0.02, 0), s=(L, 0.04, W)), Mat(srgb((120, 170, 190)), 0.8, 0.0, pat="seramik", scale=2.0))
    for sz in (-1, 1):
        S.add(BOX, T @ TRS((0, -D / 2, sz * W / 2), s=(L, D, 0.06)), Mat(srgb((150, 190, 205)), 0.8, 0.0, pat="seramik", scale=2.0))
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * L / 2, -D / 2, 0), s=(0.06, D, W)), Mat(srgb((150, 190, 205)), 0.8, 0.0, pat="seramik", scale=2.0))
    for k in range(1, 10):
        z = -W / 2 + k * 2.5
        S.add(BOX, T @ TRS((0, -D + 0.03, z), s=(L - 4, 0.02, 0.25)), Mat(srgb((30, 40, 60)), 0.9))
    S.add(BOX, T @ TRS((0, -0.25, 0), s=(L, 0.02, W)), SU.but(alpha=0.42 if dolu <= 0.01 else 0.22))
    if dolu > 0.01:
        h = D * 0.44 * dolu
        S.add(BOX, T @ TRS((-L * 0.25, -D + h / 2, 0), s=(L * 0.5 - 0.4, h, W - 0.4)), YIGIN.but(col=srgb((70, 74, 80))))


# ================================================================== derin jeolojik depo
DEP_Y = -430.0


def kaya_kesiti(S, T, tunel_k=1.0, sahne_genis=600.0):
    """yer yuzu + on yuzu acik kaya blogu; DEP_Y derinlikte tunel agi; rampa ve kuyu."""
    Wd, Dp = sahne_genis, 300.0
    S.add(BOX, T @ TRS((0, -0.6, -Dp / 2), s=(Wd, 1.2, Dp)), CIM)
    S.add(BOX, T @ TRS((0, -4.0, -Dp / 2), s=(Wd, 6.0, Dp)), TOPRAK)
    katman = ((-7.0, -60.0, KAYA_A), (-60.0, -260.0, KAYA), (-260.0, -560.0, KAYA_A.but(col=srgb((100, 98, 96)))))
    for (y0, y1, m) in katman:
        S.add(BOX, T @ TRS((0, (y0 + y1) / 2, -Dp / 2), s=(Wd, y0 - y1, Dp)), m)
    # kuyu ve rampa (on yuzde koyu kesit)
    S.add(BOX, T @ TRS((-120, DEP_Y / 2, 0.3), s=(8.0, -DEP_Y, 0.6)), SIYAH)
    pts = [(-40 + 40 * math.cos(a), -a / (2 * math.pi) * 85.0, 0) for a in np.linspace(0, 2 * math.pi * 5, 60)]
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        if b[1] < DEP_Y + 10:
            break
        S.add(BOX, T @ TRS(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.35), rz(math.atan2(b[1] - a[1], b[0] - a[0])),
                           (math.hypot(b[0] - a[0], b[1] - a[1]) + 1, 5.0, 0.5)), SIYAH.but(col=srgb((22, 22, 24))))
    # depolama seviyesi: ana tunel + kesitte gorunen yan tunel agizlari
    n = int(10 * tunel_k)
    S.add(BOX, T @ TRS((40, DEP_Y, 0.3), s=(320 * tunel_k, 6.0, 0.6)), SIYAH)
    for k in range(n):
        S.add(BOX, T @ TRS((-90 + k * 32, DEP_Y - 1, 0.32), s=(5.0, 5.0, 0.62)), Mat(srgb((60, 58, 54)), 1.0))
    # yuzey binalari
    for (x, w, h, d) in ((-120, 24, 12, 18), (-80, 30, 8, 20), (-40, 14, 18, 14)):
        S.add(BOX, T @ TRS((x, h / 2, -d / 2 - 4), s=(w, h, d)), Mat(srgb((170, 168, 162)), 0.85, 0.05, pat="boya", scale=0.3))
    S.add(BOX, T @ TRS((-120, 26, -8), s=(7, 28, 7)), Mat(srgb((150, 150, 146)), 0.85, 0.05, pat="boya", scale=0.3))


def tunel(S, u, n_delik=8, indir=0.0, isik=1.0):
    """depolama tuneli ici (z boyunca): kaya duvar, duz zemin, tabanda deliklerde metal kaplar; indir: son kap delige iner."""
    L, W, H = 80.0, 4.6, 5.2
    S.add(BOX, TRS((0, -0.1, -L / 2 + 6), s=(W + 0.4, 0.2, L)), Mat(srgb((96, 94, 90)), 0.95, 0.0, pat="beton", scale=0.6))
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * (W / 2 + 0.4), H / 2, -L / 2 + 6), s=(0.8, H + 0.4, L)), KAYA_T)
    S.add(BOX, TRS((0, H + 0.3, -L / 2 + 6), s=(W + 1.6, 0.6, L)), KAYA_T)
    for k in range(n_delik):
        z = -2.0 - k * 7.0
        S.add(CYL, TRS((0, 0.002, z), s=(1.05, 0.02, 1.05)), SIYAH)
        S.add(CYL, TRS((0, 0.02, z), s=(1.12, 0.03, 1.12)), Mat(srgb((70, 68, 66)), 0.95, 0.0, pat="beton", scale=1.0))
        son = k == 0
        if son:
            y = 0.3 + 4.4 * (1 - indir) - 4.4
            S.add(("dep_kap", lambda: m_lathe([(0.52, 0.0), (0.52, 4.6)], 48, cap1=True)), TRS((0, y, z)), CELIK)
        else:
            S.add(CYL, TRS((0, 0.06, z), s=(0.52, 0.08, 0.52)), CELIK_K)
    if indir < 0.999:          # indirme araci
        z = -2.0
        for sx in (-1, 1):
            for sz in (-1, 1):
                _box(S, (sx * 1.7, 2.2, z + sz * 1.0), (0.16, 4.4, 0.16), SARI)
            _box(S, (sx * 1.7, 4.45, z), (0.2, 0.22, 2.3), SARI)
        _box(S, (0, 4.5, z), (3.6, 0.3, 0.4), SARI)
        y_top = 0.3 + 4.4 * (1 - indir) - 4.4 + 4.6
        S.add(CYL, TRS((0, (4.35 + y_top) / 2, z), s=(0.035, max(0.05, 4.35 - y_top), 0.035)), CELIK)
    for k in range(10):
        z = 2.0 - k * 8.0
        S.add(BOX, TRS((0, H - 0.25, z), s=(0.3, 0.06, 1.6)), Mat(srgb((230, 230, 220)), 0.9, 0.0, emi=(1.6 * isik, 1.55 * isik, 1.4 * isik)))
        S.light((0, H - 0.8, z), 9.0, (1.0, 0.96, 0.88), 0.55 * isik)
