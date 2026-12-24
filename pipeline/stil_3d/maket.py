"""Ortak kucuk modeller: maket santral, inek, sutun, tabela (2026-12-24)."""
from short_kit import *
import doz
import render_santral_80_yil_3d as s8
import render_sogutma_kulesi_3d as sk
L, ko = s8.L, s8.ko
XB = "Poppins-ExtraBold.ttf"
BET = Mat(srgb((176, 176, 170)), 0.85)
BEJ = Mat(srgb((150, 142, 124)), 0.85)
CATI = Mat(srgb((74, 84, 98)), 0.8)


def r(c, e=0.0, rough=0.7):
    q = srgb(c)
    return Mat(q, rough, 0.0, emi=tuple(e * x for x in q))


def maket(S, T, kule=True):
    """kucuk PWR maketi: taban 0, yukseklik ~1.3 birim."""
    S.add(CYL, T @ TRS((0, 0.36, 0), s=(0.34, 0.72, 0.34)), BET)
    S.add(SPH, T @ TRS((0, 0.72, 0), s=(0.34, 0.30, 0.34)), BET)
    S.add(BOX, T @ TRS((0.78, 0.26, 0.05), s=(0.85, 0.52, 0.55)), BEJ)
    S.add(BOX, T @ TRS((0.78, 0.54, 0.05), s=(0.90, 0.05, 0.60)), CATI)
    S.add(BOX, T @ TRS((0.05, 0.16, 0.52), s=(0.62, 0.32, 0.36)), BEJ)
    S.add(BOX, T @ TRS((0.05, 0.34, 0.52), s=(0.66, 0.04, 0.40)), CATI)
    if kule:
        S.add(("mk_kule", lambda: m_lathe([(0.50, 0.0), (0.42, 0.3), (0.345, 0.7), (0.32, 0.98), (0.35, 1.35), (0.32, 1.35), (0.29, 0.98), (0.30, 0.6)], 72)), T @ TRS((-1.02, 0, -0.35)), BET)


def tabela(S, x, y, z, txt, h=0.34, w=2.2, mat=None, T=None):
    T = np.eye(4) if T is None else T
    S.add(BOX, T @ TRS((x, y, z), s=(w, h * 1.5, 0.05)), mat or L.LACI)
    L.yazi(S, T @ TRS((x, y, z + 0.04)), txt, h, L.KREM, font=XB)


def sutun(S, x, h, k, c, ust, alt=None, w=1.42, hs=0.62):
    """y=-1.2 zeminden yukselen, onunde yazi olan sutun."""
    k = max(0.02, sm(clamp01(k)))
    S.add(BOX, TRS((x, -1.13, 0), s=(w + 0.2, 0.16, 1.5)), ko.KP.CELIK_KESIT)
    S.add(BOX, TRS((x, -1.05 + h * k / 2, 0), s=(w, h * k, 1.2)), r(c, 0.2))
    if k > 0.5:
        q = (k - 0.5) * 2
        L.yazi(S, TRS((x, -1.05 + h * k - 0.42, 0.61), s=(q, q, 1)), ust, hs, L.KREM, font=XB)
        if alt:
            L.yazi(S, TRS((x, -1.05 + h * k - 0.42 - 0.62, 0.61), s=(q, q, 1)), alt, 0.36, L.KREM, font=XB)


def inek(S, T, t=0.0):
    """siyah beyaz inek; +x yonune bakar, ~1.45 m."""
    B, K, P = r((222, 220, 212), 0, 0.9), r((40, 36, 34), 0, 0.9), r((204, 150, 140), 0, 0.8)
    pr = [(0.0, -0.92), (0.12, -0.91), (0.22, -0.87), (0.31, -0.78), (0.365, -0.64), (0.385, -0.45), (0.390, -0.20), (0.400, 0.05), (0.400, 0.30), (0.385, 0.52), (0.335, 0.70), (0.24, 0.82), (0.12, 0.88), (0.0, 0.89)]
    S.add(("mk_inek", lambda: m_lathe(pr, 72)), T @ TRS((0, 1.05, 0), rz(-math.pi / 2), (1.0, 1.0, 0.84)), B)
    for x, y, a, b in ((-0.46, 1.17, 0.27, 0.23), (0.12, 0.98, 0.24, 0.24), (0.54, 1.22, 0.20, 0.20), (-0.14, 1.30, 0.17, 0.16)):
        S.add(SPH, T @ TRS((x, y, 0), s=(a, b, 0.352)), K)
    S.add(SPH, T @ TRS((0.66, 1.12, 0), s=(0.27, 0.32, 0.275)), B)
    for x in (-0.60, 0.52):
        for z in (-0.18, 0.18):
            S.add(CYL, T @ align((x, 0.92, z), (x + 0.02, 0.46, z), 0.085), B)
            S.add(SPH, T @ TRS((x + 0.02, 0.46, z), s=0.080), B)
            S.add(CYL, T @ align((x + 0.02, 0.46, z), (x, 0.08, z), 0.056), B)
            S.add(CYL, T @ TRS((x + 0.01, 0.05, z), s=(0.072, 0.10, 0.072)), K)
    S.add(SPH, T @ TRS((-0.34, 0.70, 0), s=(0.20, 0.14, 0.17)), P)
    for x in (-0.42, -0.27):
        for z in (-0.07, 0.07):
            S.add(CYL, T @ TRS((x, 0.55, z), s=(0.020, 0.09, 0.020)), P)
    bas = 0.05 * math.sin(t * 1.3)
    S.add(CYL, T @ align((0.72, 1.16, 0), (1.06, 1.36 + bas, 0), 0.17), B)
    H = T @ TRS((1.12, 1.40 + bas, 0), rz(-0.45))
    S.add(SPH, H @ TRS((0.0, 0, 0), s=(0.20, 0.165, 0.150)), K)
    S.add(SPH, H @ TRS((0.17, -0.02, 0), s=(0.20, 0.115, 0.105)), B)
    S.add(SPH, H @ TRS((0.32, -0.03, 0), s=(0.085, 0.095, 0.105)), P)
    for z in (-1, 1):
        S.add(SPH, H @ TRS((-0.08, 0.07, 0.20 * z), rx(0.35 * z), (0.055, 0.045, 0.12)), K)
        S.add(CYL, H @ align((-0.06, 0.13, 0.08 * z), (-0.02, 0.27, 0.13 * z), 0.022), r((206, 196, 172)))
        S.add(SPH, H @ TRS((0.09, 0.055, 0.118 * z), s=0.024), r((16, 14, 14), 0, 0.25))
        S.add(SPH, H @ TRS((0.375, -0.01, 0.045 * z), s=0.018), r((70, 46, 44)))
    sal = 0.10 * math.sin(t * 2.1)
    S.add(CYL, T @ align((-0.88, 1.20, 0), (-1.02, 0.62, sal), 0.022), B)
    S.add(SPH, T @ TRS((-1.03, 0.56, sal), s=(0.045, 0.10, 0.045)), K)


def sise(S, T, renk, dolu=0.8):
    """numune sisesi: govde dolu renkte, kapak ve etiket."""
    S.add(("mk_sis", lambda: m_lathe([(0, 0), (0.30, 0), (0.34, 0.05), (0.34, 0.66), (0.24, 0.80), (0.17, 0.84), (0.17, 0.92), (0, 0.92)], 64)), T, Mat(srgb(renk), 0.22))
    S.add(CYL, T @ TRS((0, 0.98, 0), s=(0.21, 0.14, 0.21)), Mat(srgb((60, 96, 140)), 0.5))
