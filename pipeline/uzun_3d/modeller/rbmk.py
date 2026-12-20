"""RBMK (Cernobil tipi) kalp: grafit kutuk yigini (~12 m genis, ~7 m yuksek; OECD-NEA) ve icinden gecen ayri yakit
borulari (boru ~7 m; Dunya Nukleer Birligi). Kutuk adimi ve boru capi kaynakta yok: sade, seyreltilmis (adim 0.5 m).
Logo ve yazi yok (2026-12-20)."""
import math
import numpy as np
from gercekci import *

R_KALP, H_KALP, ADIM = 6.0, 7.0, 0.5
GRAFIT = [Mat(srgb(c), 0.78, 0.0, pat="beton", scale=1.6) for c in ((62, 64, 70), (54, 56, 62), (70, 72, 78))]
DERZ = Mat(srgb((22, 23, 26)), 0.95)
BORU_M = Mat(srgb((168, 172, 178)), 0.42, 0.9, pat="fircali", scale=3.0)
BORU_CAM = Mat(srgb((120, 160, 180)), 0.35, 0.0, alpha=0.30)
PLAKA = Mat(srgb((74, 80, 88)), 0.6, 0.6, pat="fircali", scale=0.6)
BETON = Mat(srgb((104, 102, 98)), 0.95, 0.0, pat="beton", scale=0.35)
YAKIT = Mat(srgb((150, 120, 84)), 0.5, 0.2)
CUBUK = Mat(srgb((70, 96, 74)), 0.6, 0.3)


def sutunlar():
    n = int(R_KALP / ADIM) + 1
    out = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, z = i * ADIM, j * ADIM
            if math.hypot(x, z) <= R_KALP - 0.1:
                out.append((i, j, x, z))
    return out


SUT = sutunlar()


def kalp(S, t=0.0, kesit=True, buhar=0.0, kor=0.25, cubuk=0.0, plaka=True, parla=0.0):
    """kesit: z>0 yarisi yok; kesim yuzunde her ikinci sutun acik, icindeki boru ve yakit gorunur.
    buhar 0: borular su dolu, az kabarcik; 1: cogu buhar. cubuk 0..1: kontrol cubuklari iner."""
    nseg = 10
    h = H_KALP / nseg
    for (i, j, x, z) in SUT:
        if kesit and j > 0:
            continue
        on = kesit and j == 0
        if on and i % 2 == 0:
            boru(S, x, z, t, buhar, kor, i)
            continue
        seed = (i * 7 + j * 13) % 3
        if on or not kesit and math.hypot(x, z) > R_KALP - 0.75:
            for k in range(nseg):
                S.add(BOX, TRS((x, (k + 0.5) * h, z), s=(ADIM - 0.022, h - 0.02, ADIM - 0.022)), GRAFIT[(seed + k) % 3])
            S.add(BOX, TRS((x, H_KALP / 2, z), s=(ADIM - 0.06, H_KALP - 0.02, ADIM - 0.06)), DERZ)
        else:
            S.add(BOX, TRS((x, H_KALP / 2, z), s=(ADIM - 0.022, H_KALP, ADIM - 0.022)), GRAFIT[seed])
        if (i + j) % 2 == 0:
            S.add(CYL_LO, TRS((x, H_KALP + 0.5, z), s=(0.085, 1.0, 0.085)), BORU_M)
            S.add(CYL_LO, TRS((x, H_KALP + 1.02, z), s=(0.12, 0.10, 0.12)), PLAKA)
        elif cubuk > 0 and (i % 4 == 1 and j % 4 == 0):
            S.add(CYL_LO, TRS((x, H_KALP + 2.2 - 1.6 * cubuk, z), s=(0.10, 3.4, 0.10)), CUBUK)
    if plaka:
        S.add(CYL, TRS((0, -0.35, 0), s=(R_KALP + 0.5, 0.6, R_KALP + 0.5)), PLAKA)


def boru(S, x, z, t, buhar, kor, i=0):
    """acik sutun: yari saydam boru, icinde yakit demeti, su / buhar kabarciklari (yukari akar)."""
    S.add(BOX, TRS((x, H_KALP / 2, z - ADIM * 0.5), s=(ADIM, H_KALP, 0.03)), DERZ)
    S.add(CYL, TRS((x, H_KALP / 2, z), s=(0.17, H_KALP, 0.17)),
          BORU_CAM.but(col=tuple(srgb((70, 140, 180))), alpha=0.34 * (1 - 0.6 * buhar) + 0.06))
    for y in (0.04, H_KALP - 0.04):
        S.add(CYL, TRS((x, y, z), s=(0.20, 0.10, 0.20)), BORU_M)
    S.add(CYL, TRS((x, H_KALP + 0.5, z), s=(0.16, 1.0, 0.16)), BORU_M)
    S.add(CYL, TRS((x, H_KALP + 1.02, z), s=(0.21, 0.10, 0.21)), PLAKA)
    m = YAKIT.but(emi=(0.85 * kor, 0.34 * kor, 0.08 * kor))
    for k in range(6):
        a = k * math.pi / 3 + 0.2
        S.add(CYL_LO, TRS((x + 0.072 * math.cos(a), H_KALP / 2, z + 0.072 * math.sin(a)), s=(0.022, H_KALP - 0.5, 0.022)), m)
    for y in np.linspace(0.8, H_KALP - 0.8, 7):
        S.add(CYL_LO, TRS((x, y, z), s=(0.105, 0.05, 0.105)), BORU_M)
    if buhar > 0.05:
        buhar_bulutu(S, x, z, t, buhar, i)
    rng = np.random.default_rng(100 + i)
    for q in range(int(16 + 46 * buhar)):
        f = (t * rng.uniform(0.16, 0.26) * (1 + 0.6 * buhar) + rng.uniform()) % 1.0
        y = (0.15 if buhar > 0.5 else 0.4) * H_KALP + f * H_KALP * (0.83 if buhar > 0.5 else 0.56)
        a = rng.uniform(0, 6.283)
        rr = rng.uniform(0.09, 0.14)
        S.particle((x + rr * math.cos(a), y, z + 0.19), 0.016 + 0.018 * f * (1 + buhar),
                   (0.86, 0.93, 1.0, (0.45 + 0.2 * buhar) * math.sin(f * math.pi)), kind=2)


def salon(S):
    """kalbin cevresi: beton kuyu (arka yari), taban, tavan lambalari."""
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.7, 0.6))
    S.sun_col = (1.15, 1.13, 1.1)
    S.amb, S.env = 0.42, 0.3
    S.exposure = 1.0
    S.ssao = 0.0
    S.shadow_box = ((0, 4, 0), 12.0)
    S.add(BOX, TRS((0, -0.75, 0), s=(44, 0.2, 44)), BETON.but(col=srgb((54, 54, 56)), rough=1.0))
    for k in range(13):                                   # beton kuyu: arkada yay
        a = math.pi + k * math.pi / 12
        S.add(BOX, TRS((math.cos(a) * 8.6, 3.4, math.sin(a) * 8.6), ry(-a + math.pi / 2), (2.45, 8.2, 1.2)), BETON)
        S.add(BOX, TRS((math.cos(a) * 8.0, 7.4, math.sin(a) * 8.0), ry(-a + math.pi / 2), (2.2, 0.25, 0.12)), PLAKA)
    for k in range(7):
        a = k * math.pi / 3.5 + 0.2
        S.add(BOX, TRS((math.cos(a) * 20, 9, math.sin(a) * 20), ry(-a + math.pi / 2), (20, 26, 0.8)),
              Mat(srgb((88, 92, 96)), 0.95, 0.0, pat="beton", scale=0.3))
        p = (math.cos(a) * 9, 15.5, math.sin(a) * 9)
        S.light(p, 16.0, (1.0, 0.97, 0.9), 0.9)
    S.light((0, 4.0, 6.0), 9.0, (0.85, 0.92, 1.0), 0.8)


def karbon(S, t, merkez=(0, 0, 0), nx=7, ny=3, nz=3, a=3.0, alpha=1.0):
    """grafit kristali: ust uste altigen karbon katmanlari (duragan kafes)."""
    C = Mat(srgb((96, 102, 114)), 0.45, 0.1, emi=(0.015, 0.018, 0.024))
    B = Mat(srgb((70, 76, 88)), 0.6)
    b1, b2 = np.array([a * 1.5, 0, a * 0.866]), np.array([a * 1.5, 0, -a * 0.866])
    for L in range(-ny, ny + 1):
        ofs = np.array([a if L % 2 else 0.0, L * 5.2, 0])
        for i in range(-nx, nx + 1):
            for j in range(-nx, nx + 1):
                p = np.array(merkez, float) + ofs + i * b1 + j * b2
                if abs(p[0]) > 26 or abs(p[2]) > nz * 5:
                    continue
                q = p + np.array([a, 0, 0])
                tit = 0.06 * np.sin(t * 5 + np.array([i, j, L]) * 2.1)
                S.add(SPH, TRS(tuple(p + tit), s=0.62), C)
                S.add(SPH, TRS(tuple(q + tit), s=0.62), C)
                S.add(CYL_LO, align(tuple(p), tuple(q), 0.13), B)
                for c in (b1, b2):
                    S.add(CYL_LO, align(tuple(q), tuple(p + c), 0.13), B)


def buhar_bulutu(S, x, z, t, g, i=0):
    """boru icinde yukselen buhar (yumusak duman parcaciklari)"""
    rng = np.random.default_rng(300 + i)
    for q in range(int(26 * g)):
        f = (t * rng.uniform(0.18, 0.26) + rng.uniform()) % 1.0
        S.particle((x + rng.uniform(-0.05, 0.05), 0.3 + f * (H_KALP - 0.3), z + 0.2), 0.14 + 0.10 * f,
                   (0.92, 0.95, 1.0, 0.34 * math.sin(f * math.pi) ** 0.5), kind=1, seed=q, rot=q + t * 0.4)
