"""Binek arac (Bolum 3, 2026-11-29): pahli govde ve kabin, cam seridi, jantli tekerlekler, tampon, far ve stop
lambalari, ayna. Olcek: ~4,5 m x 1,8 m x 1,45 m (tipik kompakt sedan). santral.car'in yerine kullanilir
(santral.car eski sahneler icin aynen duruyor). Govde yerel +z yonune bakar."""
import math
import numpy as np
from gercekci import *
from santral import m_chamfer_box

_M = {}


def _mesh(key, fn):
    if key not in _M:
        _M[key] = (key, fn)
    return _M[key]


GOVDE_ALT = _mesh("arac_alt", lambda: m_chamfer_box(1.82, 0.62, 4.5, 0.16))
KABIN = _mesh("arac_kabin", lambda: m_chamfer_box(1.58, 0.55, 2.3, 0.1))
CAM_SERIT = _mesh("arac_cam", lambda: m_chamfer_box(1.6, 0.36, 2.12, 0.08))
TAMPON = _mesh("arac_tampon", lambda: m_chamfer_box(1.86, 0.22, 0.2, 0.07))
JANT = ("arac_jant", lambda: m_cyl(24))

LASTIK_M = Mat((0.025, 0.025, 0.027), 0.85, 0.0)
JANT_M = Mat(srgb((170, 172, 176)), 0.3, 1.0, pat="fircali", scale=2.0)
CAM_M = Mat(srgb((18, 24, 30)), 0.12, 0.0)
SIYAH_PLASTIK = Mat(srgb((22, 22, 24)), 0.7, 0.0)


def binek(S, T, col=(0.62, 0.64, 0.68), lights=1.0, wheel_rot=0.0):
    paint = Mat(col, 0.32, 0.55)
    S.add(GOVDE_ALT, T @ TRS((0, 0.62, 0)), paint)
    S.add(KABIN, T @ TRS((0, 1.15, -0.25)), paint)
    S.add(CAM_SERIT, T @ TRS((0, 1.17, -0.25)), CAM_M)
    for z in (2.27, -2.27):
        S.add(TAMPON, T @ TRS((0, 0.42, z)), SIYAH_PLASTIK)
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * 0.93, 1.05, 0.75), s=(0.12, 0.08, 0.14)), SIYAH_PLASTIK)      # ayna
        for z in (-1.42, 1.42):
            W = T @ TRS((sx * 0.8, 0.34, z), rz(math.pi / 2) @ rx(wheel_rot))
            S.add(JANT, W @ TRS((0, 0, 0), s=(0.34, 0.24, 0.34)), LASTIK_M)
            S.add(JANT, W @ TRS((0, 0, 0), s=(0.21, 0.25, 0.21)), JANT_M)
    if lights > 0:
        for x in (-0.62, 0.62):
            S.add(BOX, T @ TRS((x, 0.72, 2.255), s=(0.34, 0.11, 0.02)), Mat((1, 1, 1), 0.2, emi=(7 * lights, 6.6 * lights, 5.4 * lights)))
            S.add(BOX, T @ TRS((x, 0.78, -2.255), s=(0.36, 0.1, 0.02)), Mat((1, 0, 0), 0.2, emi=(3.5 * lights, 0.15, 0.08)))
            S.particle(tuple((T @ np.array([x, 0.72, 2.3, 1.0]))[:3]), 0.35, (1.0, 0.95, 0.85, 0.35 * lights), add=True)
