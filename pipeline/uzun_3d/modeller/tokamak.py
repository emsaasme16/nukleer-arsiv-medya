"""Tokamak (2026-12-19): simit biçimli fuzyon deney makinesi. Olculer metre, y yukari.
Tarif (ABD DOE "DOE Explains...Tokamaks"): toroidal alan bobinleri plazmanin cevresinde uzun yol boyunca alan kurar, merkezi
solenoid kisa yol boyunca ikinci alani verir, ucuncu bobin takimi plazmayi bicimlendirir ve yerinde tutar. Boyut ve sayilar tipik
oranlarla; belirli bir makinenin kopyasi degil, logo yok. Genis yuzeyler mat."""
import math
import numpy as np
from gercekci import *

R0, A0, KAP, DEL = 3.0, 1.0, 1.55, 0.30
KAB = Mat(srgb((132, 136, 142)), 0.62, 0.55, pat="fircali", scale=0.8)
KAB_IC = Mat(srgb((84, 80, 82)), 0.8, 0.25, pat="seramik", scale=2.2)
BOBIN = Mat(srgb((54, 84, 128)), 0.62, 0.15, pat="boya", scale=0.7)
SOLENOID = Mat(srgb((62, 118, 84)), 0.62, 0.15, pat="boya", scale=0.7)
HALKA = Mat(srgb((104, 108, 114)), 0.6, 0.45, pat="fircali", scale=0.6)
BAKIR = Mat(srgb((168, 112, 72)), 0.55, 0.7, pat="fircali", scale=2.0)
CELIK = Mat(srgb((120, 124, 130)), 0.55, 0.7, pat="fircali", scale=0.8)
KOYU = Mat(srgb((46, 50, 58)), 0.8, 0.2)


def dkesit(th, a, kap=KAP):
    """D biçimli kesit: (yaricap kaymasi, y)."""
    return a * math.cos(th + DEL * math.sin(th)), kap * a * math.sin(th)


def m_dsimit(a, ph0, ph1, ic=False, kap=KAP, nph=96, nth=56):
    """D kesitli simit kabugu, ph0..ph1 (rad, +z'den +x'e) arasi; ic=True: normaller ice."""
    s = -1.0 if ic else 1.0
    P = np.zeros((nph + 1, nth + 1, 6), np.float32)
    for j in range(nth + 1):
        th = 2 * math.pi * j / nth
        r, y = dkesit(th, a, kap)
        r1, y1 = dkesit(th + 1e-3, a, kap)
        r_, y_ = dkesit(th - 1e-3, a, kap)
        nr, ny = (y1 - y_), -(r1 - r_)
        L = math.hypot(nr, ny)
        nr, ny = s * nr / L, s * ny / L
        for i in range(nph + 1):
            ph = ph0 + (ph1 - ph0) * i / nph
            c, q = math.sin(ph), math.cos(ph)
            P[i, j] = ((R0 + r) * c, y, (R0 + r) * q, nr * c, ny, nr * q)
    A, B, C, D = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    T = np.stack([A, C, B, A, D, C] if not ic else [A, B, C, A, C, D], 2)
    return T.reshape(-1, 6).astype(np.float32)


def m_kesit_yuz(a0, a1, ph, yon, kap=KAP, nth=64):
    """kabuk kalinligini kapatan kesit halkasi (ph duzleminde)."""
    out = []
    c, q = math.sin(ph), math.cos(ph)
    n = (yon * q, 0.0, -yon * c)
    for j in range(nth):
        p = []
        for th in (2 * math.pi * j / nth, 2 * math.pi * (j + 1) / nth):
            for a in (a0, a1):
                r, y = dkesit(th, a, kap)
                p.append(((R0 + r) * c, y, (R0 + r) * q, *n))
        out += [p[0], p[1], p[3], p[0], p[3], p[2], p[0], p[3], p[1], p[0], p[2], p[3]]
    return np.array(out, np.float32)


def m_dbobin(a=1.75, w=0.30, d=0.42, n=72):
    """D bicimli toroidal alan bobini: dikdortgen kesitli kapali halka, x-y duzleminde (x = yaricap)."""
    tr = []
    pts = []
    for j in range(n + 1):
        th = 2 * math.pi * j / n
        r, y = dkesit(th, a, 1.42)
        r1, y1 = dkesit(th + 1e-3, a, 1.42)
        r_, y_ = dkesit(th - 1e-3, a, 1.42)
        nr, ny = (y1 - y_), -(r1 - r_)
        L = math.hypot(nr, ny)
        pts.append((np.array([max(R0 + r, 1.02), y, 0.0]), np.array([nr / L, ny / L, 0.0])))
    z = np.array([0, 0, 1.0])
    for j in range(n):
        (p, m), (q, k) = pts[j], pts[j + 1]
        for s1, nn in ((d / 2, 1), (-d / 2, -1)):                       # dis ve ic yuz
            a_, b_ = p + m * s1 - z * w / 2, p + m * s1 + z * w / 2
            c_, e_ = q + k * s1 - z * w / 2, q + k * s1 + z * w / 2
            f = [(*a_, *(m * nn)), (*b_, *(m * nn)), (*e_, *(k * nn)), (*c_, *(k * nn))]
            tr += [f[0], f[1], f[2], f[0], f[2], f[3], f[0], f[2], f[1], f[0], f[3], f[2]]
        for s2 in (-1, 1):                                               # yan yuzler
            a_, b_ = p - m * d / 2 + z * s2 * w / 2, p + m * d / 2 + z * s2 * w / 2
            c_, e_ = q - k * d / 2 + z * s2 * w / 2, q + k * d / 2 + z * s2 * w / 2
            nn = tuple(z * s2)
            f = [(*a_, *nn), (*b_, *nn), (*e_, *nn), (*c_, *nn)]
            tr += [f[0], f[1], f[2], f[0], f[2], f[3], f[0], f[2], f[1], f[0], f[3], f[2]]
    return np.array(tr, np.float32)


def acik(ph, kes):
    """kes = (merkez, yari_aci): bu dilim acik mi (rad)."""
    if kes is None:
        return False
    d = (ph - kes[0] + math.pi) % (2 * math.pi) - math.pi
    return abs(d) < kes[1]


def plazma(S, t, guc=1.0, icten=False):
    """sicak plazma: hacimsel golgelendirici (gunes.plazma) + cevreye vuran pembe isik."""
    if guc <= 0.002:
        return
    import gunes
    gunes.plazma(S, t, guc, R0=R0, A=0.84 * A0, KAP=KAP, DEL=DEL, **(dict(rsol=1.88, cik=1.30) if icten else {}))
    f = 1.0 + 0.05 * math.sin(t * 9.0)
    for k in range(6):
        ph = k * math.pi / 3
        S.light((R0 * math.sin(ph), 0, R0 * math.cos(ph)), 3.0, (1.0, 0.42, 0.75), 0.9 * guc * f)


def tokamak(S, t, kes=(0.0, 0.85), guc=1.0, bobin=True, dis=True, hl=0.0, icten=False):
    """kes=(merkez acisi, yari aci): +z'den olculur; bu dilimde kap ve bobinler kaldirilir (icerisi gorunur)."""
    if kes is None:
        p0, p1 = 0.0, 2 * math.pi
    else:
        p0, p1 = kes[0] + kes[1], kes[0] + 2 * math.pi - kes[1]
    key = "%.3f_%.3f" % (p0, p1)
    S.add(("tok_dis" + key, lambda: m_dsimit(1.22, p0, p1)), TRS((0, 0, 0)), KAB)
    S.add(("tok_ic" + key, lambda: m_dsimit(1.10, p0, p1, ic=True)), TRS((0, 0, 0)), KAB_IC)
    if kes is not None:
        S.add(("tok_y0" + key, lambda: m_kesit_yuz(1.10, 1.22, p0, -1)), TRS((0, 0, 0)), CELIK)
        S.add(("tok_y1" + key, lambda: m_kesit_yuz(1.10, 1.22, p1, 1)), TRS((0, 0, 0)), CELIK)
    nb = 18
    for k in range(nb):
        ph = (k + 0.5) * 2 * math.pi / nb
        if bobin and not acik(ph, kes):
            m = BOBIN if hl <= 0 else BOBIN.but(emi=(0.03 * hl, 0.16 * hl, 0.42 * hl))
            S.add(("tok_bob", m_dbobin), TRS((0, 0, 0), ry(ph - math.pi / 2)), m)
        if not acik(ph + math.pi / nb, kes) and k % 3 == 0:              # orta duzlem girisleri (port)
            q = ph + math.pi / nb
            p = np.array([math.sin(q), 0, math.cos(q)])
            S.add(BOX, TRS(tuple(p * 4.75), ry(q), (0.62, 0.8, 1.3)), KAB)
            S.add(BOX, TRS(tuple(p * 5.42), ry(q), (0.82, 1.0, 0.08)), CELIK)
    for k in range(6):                                                    # merkezi solenoid: alti modul
        y = -2.05 + k * 0.82
        S.add(CYL, TRS((0, y, 0), s=(0.78, 0.74, 0.78)), SOLENOID)
        S.add(CYL, TRS((0, y + 0.41, 0), s=(0.70, 0.08, 0.70)), BAKIR)
    if dis:
        for R, y in ((2.1, 2.75), (4.4, 2.45), (5.25, 1.35), (5.25, -1.35), (4.4, -2.45), (2.1, -2.75)):
            if kes is None or (abs(y) > 2 and not (R > 4 and y > 0)):
                S.add(("tok_pf%.2f" % R, lambda R=R: m_torus(1.0, 0.15 / R, 96, 12)), TRS((0, y, 0), s=R), HALKA)
        for k in range(9):                                                # ayaklar
            ph = k * 2 * math.pi / 9
            S.add(BOX, TRS((math.sin(ph) * 4.0, -3.15, math.cos(ph) * 4.0), ry(ph), (0.35, 1.2, 0.5)), CELIK)
    plazma(S, t, guc, icten)


def salon(S, kisi=True):
    """deney salonu: mat zemin, beton duvar, calisma platformu, boru ve kablo hatlari."""
    import santral
    from doz import insan
    ZEM = Mat(srgb((62, 66, 70)), 0.98, 0.0, pat="beton", scale=0.3)
    DUV = Mat(srgb((96, 104, 112)), 0.95, 0.0, pat="beton", scale=0.25)
    S.add(BOX, TRS((0, -3.85, 0), s=(44, 0.2, 44)), ZEM)
    S.add(BOX, TRS((0, 4.5, -14), s=(44, 17, 0.4)), DUV)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 15, 4.5, 0), s=(0.4, 17, 30)), DUV)
        S.add(BOX, TRS((s * 8.4, -0.75, -2), s=(3.0, 0.12, 16)), KOYU)     # platform
        for z in range(-9, 6, 3):
            S.add(BOX, TRS((s * 7.1, -0.2, z), s=(0.05, 1.0, 0.05)), Mat(srgb((196, 156, 48)), 0.7))
            S.add(BOX, TRS((s * 9.6, -2.3, z), s=(0.18, 3.0, 0.18)), CELIK)
        for y in (0.28, -0.2):
            S.add(BOX, TRS((s * 7.1, y, -2), s=(0.05, 0.05, 15.5)), Mat(srgb((196, 156, 48)), 0.7))
        for k in range(4):
            S.add(CYL, TRS((s * (11.5 + 0.5 * k), 2.6 + 0.55 * k, -1), rx(math.pi / 2), (0.16, 26, 0.16)), (CELIK, BAKIR, KAB, BOBIN)[k])
    for k in range(6):
        S.add(BOX, TRS((-12 + k * 4.8, 2.0, -13.6), s=(0.5, 12, 0.5)), CELIK)
        S.add(BOX, TRS((-12 + k * 4.8, 10.2, -6), s=(1.6, 0.12, 0.4)), Mat((0.9, 0.9, 0.9), 0.5, emi=(1.1, 1.1, 1.08), cast=False))
    if kisi:
        insan(S, TRS((-8.2, -0.69, 0.6), ry(1.4)), onluk=True)
        insan(S, TRS((8.0, -0.69, -2.2), ry(-1.5)), ust=srgb((60, 84, 120)))


def ortam(S, poz=0.95):
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.024, 0.032)
    S.sun_dir = norm((0.35, 0.85, 0.55))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env, S.exposure = 0.75, 0.6, poz
    S.bloom, S.bloom_th = 0.30, 1.8
    S.shadow_box = ((0, 0, 0), 11.0)
    S.ssao_r = 0.4
    S.light((-6, 6, 8), 18.0, (0.9, 0.95, 1.0), 0.8)
    S.light((7, 6, 6), 18.0, (1.0, 0.95, 0.88), 0.7)
