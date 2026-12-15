"""Mutfak benzetmesi (Bolum 6, 2026-12-15): ocak, celik caydanlik, kaynayan suyun buhari ve buharla donen
kagit firildak. Olculer metre, y yukari; tezgah ust yuzu y=0.9, ocak gozu (0, 0.9, 0). Gercek marka/logo yok.
Genis yuzeyler mat (PARLAMA YOK); yalniz kucuk alev halkasi isik verir."""
import math
import numpy as np
from gercekci import *

TEZGAH = Mat(srgb((168, 160, 148)), 0.82, 0.0, pat="beton", scale=3.0)      # mat tas tezgah
DOLAP = Mat(srgb((206, 198, 184)), 0.75, 0.0, pat="boya", scale=1.0)
DOLAP_K = Mat(srgb((150, 120, 90)), 0.7, 0.0, pat="ahsap", scale=6.0)
FAYANS = Mat(srgb((54, 74, 84)), 0.78, 0.0, pat="seramik", scale=5.0)
DUVAR = Mat(srgb((92, 98, 104)), 0.92, 0.0, pat="boya", scale=0.6)
OCAK = Mat(srgb((28, 28, 30)), 0.55, 0.1)                                     # cam-seramik degil: mat siyah emaye
IZGARA = Mat(srgb((40, 40, 42)), 0.6, 0.7)
CAYDANLIK = Mat(srgb((168, 170, 174)), 0.52, 1.0, pat="fircali", scale=6.0)
SAP = Mat(srgb((30, 30, 32)), 0.7, 0.0)
KAGIT_K = Mat(srgb((214, 68, 52)), 0.9, 0.0, pat="kagit", scale=8.0)
KAGIT_S = Mat(srgb((236, 186, 60)), 0.9, 0.0, pat="kagit", scale=8.0)
KAGIT_M = Mat(srgb((60, 120, 196)), 0.9, 0.0, pat="kagit", scale=8.0)
KAGIT_Y = Mat(srgb((70, 160, 90)), 0.9, 0.0, pat="kagit", scale=8.0)
CUBUK = Mat(srgb((180, 140, 96)), 0.8, 0.0, pat="ahsap", scale=20.0)
ALEV = Mat((0.05, 0.1, 0.4), 0.5, 0.0, emi=(0.6, 1.2, 4.0))
CAM = Mat(srgb((150, 180, 210)), 0.2, 0.0, emi=(0.55, 0.62, 0.7))


def caydanlik_profil():
    return [(0.0, 0.0), (0.105, 0.0), (0.118, 0.012), (0.122, 0.05), (0.118, 0.12), (0.1, 0.17), (0.07, 0.2),
            (0.05, 0.205), (0.0, 0.21)]


AGIZ_UC = np.array([0.215, 0.235, 0.0])          # caydanlik yerelinde emzik ucu


def caydanlik(S, T):
    S.add(("cay_govde", lambda: m_lathe(caydanlik_profil(), 64)), T, CAYDANLIK)
    S.add(SPH, T @ TRS((0, 0.215, 0), s=(0.022, 0.014, 0.022)), SAP)                 # kapak topuzu
    # emzik: govdeden disa ve yukari egik tup
    pts = np.array([(0.09, 0.06, 0.0), (0.14, 0.1, 0.0), (0.18, 0.16, 0.0), (0.205, 0.215, 0.0), AGIZ_UC])
    S.add(("cay_emzik", lambda: m_tube(pts, 0.016, 16)), T, CAYDANLIK)
    # sap: yay
    arc = np.array([(-0.07 + 0.14 * k / 16, 0.2 + 0.09 * math.sin(math.pi * k / 16), 0.0) for k in range(17)])
    S.add(("cay_sap", lambda: m_tube(arc, 0.011, 10)), T, SAP)


def ocak(S, T, alev=1.0):
    S.add(BOX, T @ TRS((0, 0.004, 0), s=(0.6, 0.012, 0.55)), OCAK)
    for (x, z, r) in ((0.0, 0.0, 0.09), (0.0, -0.22, 0.07), (-0.2, 0.13, 0.06), (0.2, 0.13, 0.06)):
        S.add(CYL, T @ TRS((x, 0.006, z), s=(r, 0.012, r)), IZGARA)
        if x == 0 and z == 0:
            if alev > 0:
                S.add(("alev", lambda: m_torus(1.0, 0.07, 48, 8)), T @ TRS((x, 0.018, z), s=(r * 0.95, 1.0, r * 0.95)),
                      ALEV.but(emi=tuple(c * alev for c in ALEV.emi)))
                S.light(tuple((T @ np.array([x, 0.06, z, 1.0]))[:3]), 0.5, (0.45, 0.6, 1.0), 0.6 * alev)
        # izgara kollari
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            S.add(BOX, T @ TRS((x + math.cos(a) * r, 0.03, z + math.sin(a) * r), ry(-a), (r * 0.9, 0.012, 0.012)), IZGARA)


def mutfak(S, pencere=1.0):
    """tezgah, alt/ust dolaplar, fayans duvar, pencere (sicak aksam isigi disaridan)."""
    S.add(BOX, TRS((0, 0.45, -0.05), s=(3.6, 0.9, 0.7)), DOLAP)
    S.add(BOX, TRS((0, 0.885, -0.05), s=(3.62, 0.03, 0.72)), TEZGAH)
    for k in range(6):
        S.add(BOX, TRS((-1.5 + k * 0.6, 0.45, 0.305), s=(0.57, 0.8, 0.012)), DOLAP_K)
    S.add(BOX, TRS((0, 1.5, -0.42), s=(3.6, 1.2, 0.02)), FAYANS)
    S.add(BOX, TRS((0, 2.4, -0.43), s=(6.0, 3.0, 0.02)), DUVAR)
    S.add(BOX, TRS((0, -0.01, 0.6), s=(6.0, 0.02, 4.0)), Mat(srgb((120, 96, 72)), 0.85, 0.0, pat="ahsap", scale=2.0))
    for k in range(3):
        S.add(BOX, TRS((-1.2 + k * 1.2 if k != 1 else 99, 2.15, -0.22), s=(1.15, 0.7, 0.36)), DOLAP)
    # pencere (ocagin solunda arkada): parlak degil, sicak gun batimi
    S.add(BOX, TRS((-1.25, 1.55, -0.41), s=(0.9, 0.75, 0.02)), CAM.but(emi=(0.62 * pencere, 0.5 * pencere, 0.36 * pencere)))
    for dx in (-0.45, 0.0, 0.45):
        S.add(BOX, TRS((-1.25 + dx, 1.55, -0.4), s=(0.04, 0.78, 0.03)), DOLAP)
    for dy in (-0.39, 0.39):
        S.add(BOX, TRS((-1.25, 1.55 + dy, -0.4), s=(0.94, 0.04, 0.03)), DOLAP)


def buhar(S, T, t, guc=1.0, n=80, ruzgar=(0.02, 0, 0.0)):
    """emzikten cikan buhar jeti: dar baslar, genisleyip yukselir, solar (kind=1 yumusak buhar)."""
    if guc <= 0:
        return
    p0 = (T @ np.append(AGIZ_UC, 1.0))[:3]
    d = norm(np.array([0.55, 0.85, 0.0]))
    rng = np.random.default_rng(3)
    for k in range(n):
        ph = (k / n + t * 0.55) % 1.0
        s = ph * 0.55
        p = p0 + d * s * (1 - 0.35 * ph) + np.array([0, 0.25 * ph * ph, 0]) + np.array(ruzgar) * ph
        p += rng.normal(0, 0.012, 3) * ph * 3
        size = 0.025 + 0.07 * ph
        a = 0.62 * guc * min(1.0, ph * 10) * (1 - ph) ** 2.4
        S.particle(tuple(p), size, (0.95, 0.96, 0.98, a), kind=1, seed=k * 0.37 + ph, rot=k)


def firildak(S, T, aci=0.0, kagit=True):
    """kagit firildak: 4 kivrik kanat (her biri iki ucgen yuzey) + merkez pimi + tahta cubuk. Kanat duzlemi xy,
    eksen +z (buhara doner)."""
    S.add(CYL, T @ TRS((0, -0.17, -0.01), s=(0.0045, 0.34, 0.0045)), CUBUK)
    S.add(SPH, T @ TRS((0, 0, 0.012), s=0.008), SAP)
    R = T @ TRS((0, 0, 0), rz(aci))
    for k, m in enumerate((KAGIT_K, KAGIT_S, KAGIT_M, KAGIT_Y)):
        S.add(("fir_kanat", _kanat_mesh), R @ TRS((0, 0, 0), rz(k * math.pi / 2)), m)


def _kanat_mesh():
    """kare kagidin bir ceyreginden kivrilan kanat: merkezden (0,0) kenara, uc noktasi one (z+) kivrik."""
    L = 0.075
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([L, 0.0, 0.0])
    c = np.array([L * 0.95, L * 0.95, 0.0])
    tip = np.array([0.012, 0.016, 0.022])                    # kivrilip merkeze tutturulan kose
    tris = []

    def tri(p, q, r):
        n = norm(np.cross(q - p, r - p))
        for v in (p, q, r):
            tris.append((*v, *n))
        for v in (p, r, q):
            tris.append((*v, *(-n)))
    # kanat yuzeyi: a-b-c ucgeni ve b-c-tip kivrimi
    mid = (b + c) / 2 + np.array([0, 0, 0.01])
    tri(a, b, mid)
    tri(a, mid, tip)
    tri(b, c, mid)
    tri(mid, c, tip)
    return np.array(tris, np.float32)
