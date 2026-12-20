"""Cerenkov isigi modelleri (2026-12-20): havuz tipi arastirma reaktoru kalbi (mavi isima), ses ustu ucak + sok konisi,
su molekulleri, dalga seritleri, laboratuvar sisesi, madalya. Olculer temsili (genel gecis; marka / model yok).
    havuz(S,t,k,su_ust) ; jet(S,T,t) ; sok(S,T,u,k) ; molekul(S,p,R,s,mavi) ; dalga(S,key,boy,gen,T,mat) ; sise(S,T,t,k) ; madalya(S,T)
"""
import math
import numpy as np
from gercekci import Mat, TRS, srgb, rx, ry, rz, norm, m_lathe, m_torus, m_tube, BOX, CYL, SPH
import ucak as _uc

CELIK = Mat(srgb((150, 156, 162)), 0.5, 0.7, pat="fircali")
KOYU = Mat(srgb((58, 64, 70)), 0.65, 0.5)
DUVAR = Mat(srgb((120, 140, 150)), 0.85, 0.0, pat="beton", scale=0.35)
MAVI = (0.10, 0.42, 1.0)
ADIM = 0.30


def kalp(S, t=0.0, k=1.0):
    """7x7 kisa yakit demeti, araliklarda mavi isima. Taban y=0, ust y~2,1."""
    n = 7
    tit = 1.0 + 0.04 * math.sin(t * 2.3)
    S.add(BOX, TRS((0, -0.12, 0), s=(2.5, 0.2, 2.5)), KOYU)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(CYL, TRS((sx * 1.0, -1.1, sz * 1.0), s=(0.07, 1.9, 0.07)), CELIK)
            S.add(CYL, TRS((sx * 1.22, 4.0, sz * 1.22), s=(0.045, 8.2, 0.045)), CELIK)
    for i in range(n):
        for j in range(n):
            x, z = (i - 3) * ADIM, (j - 3) * ADIM
            if (i, j) in ((1, 1), (5, 1), (1, 5), (5, 5)):           # kontrol cubugu kanallari
                S.add(CYL, TRS((x, 2.6, z), s=(0.05, 5.4, 0.05)), KOYU)
                continue
            S.add(BOX, TRS((x, 0.95, z), s=(0.20, 1.9, 0.20)), CELIK.but(emi=(0.004 * k, 0.05 * k * tit, 0.19 * k * tit)))
            S.add(BOX, TRS((x, 1.96, z), s=(0.22, 0.10, 0.22)), KOYU)
            S.add(BOX, TRS((x, 2.06, z), s=(0.16, 0.10, 0.03)), CELIK)
    rng = np.random.default_rng(3)
    for i in range(8):
        for j in range(8):
            x, z = (i - 3.5) * ADIM, (j - 3.5) * ADIM
            for y in (0.35, 0.95, 1.55, 2.05):
                a = (0.075 + 0.03 * rng.uniform()) * k * tit * (1.0 if y < 1.8 else 0.6)
                S.particle((x, y, z), 0.42, (*MAVI, a), kind=0, add=True)
    for y, s, a in ((0.9, 5.2, 0.14), (1.6, 7.5, 0.07), (2.6, 5.0, 0.05)):
        S.particle((0, y, 0), s, (*MAVI, a * k), kind=0, add=True)
    for p, r, g in (((0, 2.9, 0), 6.0, 1.6), ((2.2, 1.0, 0.8), 4.5, 1.1), ((-2.2, 1.0, 0.8), 4.5, 1.1), ((0, 1.0, 2.2), 4.5, 1.1), ((0, 1.0, -2.2), 4.5, 1.1)):
        S.light(p, r, (0.07, 0.36, 1.0), 0.75 * g * k)


def havuz(S, t=0.0, k=1.0, su_ust=False):
    """derin yuvarlak havuz: beton/celik duvar, taban, kalp; su_ust: yuzey + kenar platformu + korkuluk."""
    S.add(("cr_duvar", lambda: m_lathe([(3.6, -2.2), (3.6, 8.0)], 96)), TRS((0, 0, 0)), DUVAR)
    S.add(CYL, TRS((0, -2.3, 0), s=(3.7, 0.2, 3.7)), Mat(srgb((64, 78, 88)), 1.0))
    for y in (0.5, 3.2, 5.9):
        S.add(("cr_kusak%.1f" % y, lambda y=y: m_torus(3.58, 0.05, 96, 8)), TRS((0, y, 0)), CELIK)
    kalp(S, t, k)
    if su_ust:
        S.add(BOX, TRS((0, 7.3, 0), s=(7.4, 0.02, 7.4)), Mat(srgb((16, 70, 120)), 0.55, 0.0, pat="su", scale=1.1, alpha=0.18, cast=False))
        S.add(("cr_platform", lambda: m_lathe([(3.6, 7.7), (3.6, 8.1), (3.75, 8.16), (9.0, 8.16)], 96)), TRS((0, 0, 0)), Mat(srgb((92, 98, 104)), 0.9, pat="beton", scale=0.5))
        for y in (8.75, 9.25):
            S.add(("cr_kork%.2f" % y, lambda: m_torus(4.0, 0.03, 96, 8)), TRS((0, y, 0)), CELIK)
        for a in range(20):
            q = a * math.pi / 10
            S.add(CYL, TRS((4.0 * math.cos(q), 8.7, 4.0 * math.sin(q)), s=(0.03, 1.1, 0.03)), CELIK)


# ------------------------------------------------------------------ ses ustu ucak
def _kanat(sg):
    X = (-1.0, 0.0, 0.0)
    return _uc._loft([((3.0, -0.25, sg * 0.5), 9.6, X, (0, 1, 0), 0.045, 0.0), ((-1.2, -0.28, sg * 2.4), 5.2, X, (0, 1, 0), 0.04, 0.0),
                      ((-4.6, -0.32, sg * 5.0), 1.6, X, (0, 1, 0), 0.035, 0.0)], 0.0, 1.0, 18)


def _kuyruk():
    X = (-1.0, 0.0, 0.0)
    return _uc._loft([((-3.0, 0.6, 0), 4.6, X, (0, 0, 1), 0.05, 0.0), ((-5.9, 3.0, 0), 1.6, X, (0, 0, 1), 0.04, 0.0)], 0.0, 1.0, 18)


def jet(S, T, t=0.0):
    """ince govdeli, delta kanatli genel gecis ses ustu ucak; burun +x, boy ~20."""
    G = Mat(srgb((120, 128, 140)), 0.55, 0.1)
    S.add(("cr_jet", lambda: m_lathe([(0.0, 10.6), (0.12, 9.6), (0.42, 7.4), (0.74, 4.6), (0.88, 1.5), (0.90, -3.0), (0.80, -6.4), (0.62, -8.0), (0.46, -8.1), (0.40, -7.2), (0.0, -7.0)], 64)),
          T @ TRS((0, 0, 0), rz(-math.pi / 2)), G)
    for sg in (-1, 1):
        S.add(("cr_kanat%d" % sg, lambda sg=sg: _kanat(sg)), T, G.but(col=srgb((98, 106, 118))))
    S.add(("cr_kuyruk", _kuyruk), T, G.but(col=srgb((98, 106, 118))))
    S.add(SPH, T @ TRS((5.6, 0.50, 0), s=(1.9, 0.42, 0.42)), Mat(srgb((16, 22, 32)), 0.08, 0.2))
    p = (T @ np.array([-8.4, 0, 0, 1.0]))[:3]
    S.particle(tuple(p), 1.5, (1.0, 0.55, 0.22, 0.6), kind=0, add=True)


def sok(S, T, u, k=1.0, aci=0.62, boy=34.0):
    """burundan acilan sok konisi: saydam koni + geriye dogru buyuyen halkalar."""
    r = math.tan(aci) * boy
    S.add(("cr_koni", lambda: m_lathe([(0.02, 0.0), (r * 0.5, -boy * 0.5), (r, -boy)], 96)), T @ TRS((10.8, 0, 0), rz(-math.pi / 2)),
          Mat((0.75, 0.88, 1.0), 0.6, alpha=0.10 * k, cast=False))
    for i in range(9):
        f = (i / 9 + u * 0.30) % 1.0
        S.add(("cr_sok", lambda: m_torus(1.0, 0.012, 96, 6)), T @ TRS((10.8 - boy * f, 0, 0), rz(math.pi / 2), (math.tan(aci) * boy * f + 0.01, 1.0 + 9 * f, math.tan(aci) * boy * f + 0.01)),
              Mat((0.9, 0.95, 1.0), 0.7, alpha=0.55 * k * (1 - f) ** 0.7, emi=(0.20, 0.23, 0.28), cast=False))


# ------------------------------------------------------------------ su molekulu, dalga, sise, madalya
OKS = Mat(srgb((206, 52, 44)), 0.42)
HID = Mat(srgb((226, 230, 236)), 0.45)


def molekul(S, p, R, s=1.0, mavi=0.0):
    T = TRS(tuple(p), R)
    e = (0.05 * mavi, 0.35 * mavi, 1.0 * mavi)
    S.add(SPH, T @ TRS((0, 0, 0), s=(0.62 * s,) * 3), OKS.but(emi=e))
    for sg in (-1, 1):
        S.add(SPH, T @ TRS((sg * 0.55 * s, -0.42 * s, 0), s=(0.38 * s,) * 3), HID.but(emi=e))


def iz_konisi(S, t, p, d, u_iz, k=1.0, aci=0.85, n=14, adim=0.55, r0=0.0):
    """p: parcacik konumu, d: yonu. Geride buyuyen mavi halkalar (koni) ve hafif dolgu."""
    d = np.asarray(d, float)
    y = np.array([0, 1.0, 0])
    v = np.cross(y, d)
    c = float(np.dot(y, d))
    if np.linalg.norm(v) < 1e-6:
        R = np.eye(3)
    else:
        K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        R = np.eye(3) + K + K @ K / (1 + c)
    faz = (t * 2.4) % 1.0
    for i in range(n):
        g = (i + faz) * adim
        if g > u_iz:
            break
        r = r0 + g * math.tan(aci) * 0.8
        a = k * (1 - g / (n * adim)) ** 1.2
        q = np.asarray(p) - d * g
        S.add(("cr_halka", lambda: m_torus(1.0, 0.016, 96, 8)), TRS(tuple(q), R, (r + 0.01, 1.2, r + 0.01)),
              Mat((0.02, 0.06, 0.2), 0.6, emi=(0.10 * a, 0.55 * a, 1.6 * a), alpha=0.75 * a, cast=False))
        S.particle(tuple(q), 1.1 + 1.5 * r, (*MAVI, 0.07 * a), kind=0, add=True)


def dalga(S, key, boy, gen, T, mat, r=0.055, uz=16.0):
    def m():
        n = int(max(200, uz / boy * 40))
        x = np.linspace(-uz / 2, uz / 2, n)
        return m_tube([(a, gen * math.sin(2 * math.pi * a / boy), 0.0) for a in x], r, 12)
    S.add(("cr_dlg_" + key, m), T, mat)


def sise(S, T, t=0.0, k=1.0):
    """genis tabanli cam sise: icinde hafif mavi isiyan sivi ve kucuk kaynak."""
    S.add(("cr_sivi", lambda: m_lathe([(0, 0.06), (0.92, 0.06), (0.98, 0.16), (0.72, 0.95), (0.0, 0.95)], 72)), T,
          Mat(srgb((20, 60, 130)), 0.4, emi=(0.02 * k, 0.16 * k, 0.55 * k), alpha=0.72, cast=False))
    S.add(CYL, T @ TRS((0, 0.36, 0), s=(0.07, 0.42, 0.07)), CELIK)
    S.add(("cr_sise", lambda: m_lathe([(0.0, 0.0), (0.98, 0.0), (1.05, 0.12), (0.30, 1.75), (0.28, 2.35), (0.36, 2.42)], 72)), T,
          Mat(srgb((170, 200, 220)), 0.12, alpha=0.20, cast=False))
    c = (T @ np.array([0, 0.5, 0, 1.0]))[:3]
    S.particle(tuple(c), 2.3, (*MAVI, 0.34 * k), kind=0, add=True)
    S.light(tuple(c + np.array([0, 0.5, 0.9])), 4.5, (0.12, 0.45, 1.0), 1.5 * k)


def madalya(S, T):
    ALT = Mat(srgb((196, 150, 62)), 0.46, 0.85)
    S.add(("cr_mad", lambda: m_lathe([(0, -0.09), (1.42, -0.09), (1.52, -0.05), (1.52, 0.05), (1.42, 0.11), (1.34, 0.11), (1.30, 0.06), (0, 0.06)], 128)), T @ TRS((0, 0, 0), rx(math.pi / 2)), ALT)
    for a in (0, math.pi / 3, 2 * math.pi / 3):
        S.add(("cr_yor", lambda: m_torus(1.0, 0.035, 96, 10)), T @ TRS((0, 0, 0.08), rz(a) @ rx(math.pi / 2), (0.98, 0.9, 0.36)), ALT)
    S.add(SPH, T @ TRS((0, 0, 0.07), s=(0.15, 0.15, 0.10)), ALT)
