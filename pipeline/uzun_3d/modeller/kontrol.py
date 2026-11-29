"""Kontrol cubuklari ve reaktor kabi cevresi (Bolum 3, 2026-11-29).

Tarif: NRC Reactor Concepts Manual bolum 1 (PWR demetinde kontrol cubuklarinin hareket ettigi kilavuz tupler;
cubugun ust ucu bir surucu miline baglanir), bolum 2 (PWR'de cubuklar kabin ustunden, BWR'de altindan girer;
notronlarin bir kismi kabin cevresindeki yogun beton kalkanda sogurulur) ve bolum 4 (kap semasi: kontrol cubugu
surucu mekanizmasi, cubuk hareket gövdesi, kapak, kontrol cubugu kilavuz tupu, surucu mili, kontrol cubugu kumesi).
Olculer kaynakta yok: sade, tipik oranlar (kume demet genisligine, govdeler kapak capina gore).

  rcca(S, T, ins, ...)        : 17x17 demetin kilavuz tuplerine giren kontrol cubugu kumesi (orumcek gobek + kollar
                                + ince absorban cubuklar). ins: demet ustunden asagi giris (m).
  crdm(S, T, n_ring, ...)     : kapak ustunde surucu mekanizmasi govdeleri (alt mandal govdesi + ince hareket govdesi).
  kalkan(S, T, cut)           : kabin cevresinde beton biyolojik kalkan (cut>0: on yarisi kesik).
  guc_cubugu(img, ...)        : ekranda sade dikey guc gostergesi (2D, yazi katmani).
"""
import math
import numpy as np
from gercekci import *
import yakit

ABSORBAN = Mat(srgb((78, 80, 86)), 0.42, 1.0, pat="fircali", scale=1.4)          # paslanmaz kaplamali absorban cubuk
ORUMCEK = Mat(srgb((168, 170, 175)), 0.34, 1.0, pat="fircali", scale=1.2)
GOVDE = Mat(srgb((150, 152, 158)), 0.4, 1.0, pat="fircali", scale=0.8)
KALKAN_BETON = Mat(srgb((150, 148, 142)), 0.92, 0.0, pat="beton", scale=0.5)    # mat beton (parlama yok)


def rcca(S, T, ins=0.0, top_y=None, L=None, hl=0.0):
    """T: demetin yerel cercevesi (yakit.assembly ile ayni). ins: cubuklarin demet ust basligindan asagi
    girdigi uzunluk (m). top_y: demet ust basligi yuksekligi (varsayilan yakit.ROD_L + 0.16)."""
    top_y = (yakit.ROD_L + 0.16) if top_y is None else top_y
    L = yakit.ROD_L * 0.98 if L is None else L
    hub_y = top_y + 0.32 - ins          # gobek: cubuklar tam disaridayken baslik ustunde
    off = -8 * yakit.PITCH
    m_abs = ABSORBAN if hl <= 0 else ABSORBAN.but(emi=(0.5 * hl, 0.12 * hl, 0.05 * hl))
    S.add(CYL, T @ TRS((0, hub_y + 0.08, 0), s=(0.024, 0.16, 0.024)), ORUMCEK)       # gobek
    S.add(CYL, T @ TRS((0, hub_y + 0.5, 0), s=(0.011, 0.8, 0.011)), ORUMCEK)         # surucu mili
    for (i, j) in yakit.GT:
        if (i, j) == (8, 8):                 # merkez: olcum tupu
            continue
        x, z = off + i * yakit.PITCH, off + j * yakit.PITCH
        S.add(CYL_LO, T @ align((0, hub_y + 0.1, 0), (x * 0.55, hub_y + 0.085, z * 0.55), 0.0022), ORUMCEK)
        S.add(CYL_LO, T @ align((x * 0.55, hub_y + 0.085, z * 0.55), (x, hub_y + 0.07, z), 0.0022), ORUMCEK)
        S.add(CYL_LO, T @ TRS((x, hub_y + 0.07 - L / 2, z), s=(0.0043, L, 0.0043)), m_abs)


def crdm(S, T, r_dome=2.42, hy=9.0, alpha=1.0, n_max=60):
    """kapak (yari kure, yaricap r_dome, taban y=hy+0.3) ustunde dikey surucu govdeleri."""
    m = GOVDE.but(alpha=alpha)
    k = 0
    for (x, z) in yakit.core_positions(0.36):
        if x * x + z * z > 1.65 ** 2 or k >= n_max:
            continue
        k += 1
        h0 = hy + 0.3 + r_dome * 0.7 * math.sqrt(max(0.0, 1 - (x * x + z * z) / r_dome ** 2))
        S.add(CYL_LO, T @ TRS((x, h0 + 0.55, z), s=(0.12, 1.1, 0.12)), m)            # mandal govdesi
        S.add(CYL_LO, T @ TRS((x, h0 + 2.1, z), s=(0.065, 2.0, 0.065)), m)           # hareket govdesi
        S.add(CYL_LO, T @ TRS((x, h0 + 3.12, z), s=(0.08, 0.05, 0.08)), m)
    # ust destek cercevesi (sade halka)
    S.add(("crdm_halka", lambda: m_torus(1.0, 0.025, 64, 8)), T @ TRS((0, hy + 0.3 + r_dome * 0.7 + 1.6, 0), s=(1.85, 1.0, 1.85)), m)


def kalkan(S, T, cut=0.0, ri=3.4, ro=5.2, h=12.0, y0=-2.6):
    """beton biyolojik kalkan: kabin cevresinde kalin silindir."""
    if cut > 0:
        a1 = 2 * math.pi - cut * math.pi
        S.add(("kalkan_kes_%d" % int(cut * 20), lambda: yakit.m_arc_tube(1.0, ri / ro, 0, a1, 72)),
              T @ TRS((0, y0 + h / 2, 0), ry(math.pi / 2 + cut * math.pi / 2), (ro, h, ro)), KALKAN_BETON)
    else:
        S.add(("kalkan", lambda: m_lathe([(1, 0), (1, 1)], 72)), T @ TRS((0, y0, 0), s=(ro, h, ro)), KALKAN_BETON)
