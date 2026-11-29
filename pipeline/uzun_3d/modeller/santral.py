"""Santral dis yapilari. Olculer metre; tarif: NRC Reactor Concepts Manual (PWR koruma kabi, kum saati
bicimli dogal cekisli kule "several hundred feet tall"). Ayrinti kaynakta yoksa sade geometri."""
import math
import numpy as np
from gercekci import *

BETON = Mat(srgb((168, 164, 156)), 0.88, pat="beton", scale=0.35)
BETON_KOYU = Mat(srgb((128, 124, 118)), 0.9, pat="beton", scale=0.35)
PANEL = Mat(srgb((150, 158, 168)), 0.55, 0.15, pat="boya", scale=0.5)
PANEL_BEJ = Mat(srgb((196, 186, 160)), 0.6, 0.1, pat="boya", scale=0.5)
CELIK = Mat(srgb((140, 142, 146)), 0.35, 1.0, pat="fircali", scale=1.0)
CELIK_KOYU = Mat(srgb((70, 72, 76)), 0.5, 0.9)
CAM = Mat(srgb((30, 40, 50)), 0.08, 0.0)
ASFALT = Mat(srgb((48, 48, 50)), 0.9, pat="asfalt", scale=1.0)
CIM = Mat(srgb((70, 88, 48)), 0.95, pat="cim", scale=0.15)
TOPRAK = Mat(srgb((110, 96, 78)), 0.95, pat="toprak", scale=0.3)


def P(S, T, mesh, M, mat):
    S.add(mesh, T @ M, mat)


def tower_mesh(h=150.0):
    rb, rt, rtop = 0.42 * h * 0.62, 0.26 * h * 0.62, 0.29 * h * 0.62
    return ("kule_%d" % int(h), lambda: m_hyperboloid(rb, rt, rtop, h - 10.0, (h - 10.0) * 0.78, 72, 48, 0.0))


def cooling_tower(S, T, h=150.0, mat=BETON, steam=None, t=0.0, steam_col=(0.85, 0.87, 0.9), steam_a=0.5):
    """dogal cekisli kule: kabuk 10 m yukseklikte X kolonlar uzerinde baslar; tabanda su havuzu."""
    rb = 0.42 * h * 0.62
    S.add(tower_mesh(h) if not Q2 else ("kule_q2_%d" % int(h), lambda: m_hyperboloid(
        rb, 0.26 * h * 0.62, 0.29 * h * 0.62, h - 10.0, (h - 10.0) * 0.78, 200, 120, 0.8)), T @ TRS((0, 10.0, 0)), mat)
    if Q2:
        tower_details(S, T, "k%d" % int(h), rb, 0.26 * h * 0.62, 0.29 * h * 0.62, h - 10.0, 10.0, mat)
    n = 48
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        p0 = np.array([math.cos(a0) * rb, 0, math.sin(a0) * rb])
        p1 = np.array([math.cos(a1) * rb, 10.2, math.sin(a1) * rb])
        p2 = np.array([math.cos(a1) * rb, 0, math.sin(a1) * rb])
        p3 = np.array([math.cos(a0) * rb, 10.2, math.sin(a0) * rb])
        S.add(Q(CYL_LO, CYL), T @ align(p0, p1, 0.45), mat)
        S.add(Q(CYL_LO, CYL), T @ align(p2, p3, 0.45), mat)
    S.add(("havuz_kenar", lambda: m_lathe([(1.0, 0), (1.0, 1.0), (1.03, 1.0), (1.03, 0)], 72)),
          T @ TRS((0, 0, 0), s=(rb + 3, 1.2, rb + 3)), BETON_KOYU)
    S.add(PLANE, T @ TRS((0, 0.6, 0), s=(2 * rb + 5, 1, 2 * rb + 5)),
          Mat(srgb((40, 50, 55)), 0.15, pat="su", scale=0.3))
    if steam is not None:
        top = h
        rtop = 0.29 * h * 0.62
        rng = np.random.default_rng(7)
        N = Q(70, 170)
        if Q2:
            steam_a = steam_a * 0.62
        for k in range(N):
            ph = (k / N + t * steam) % 1.0
            ang = rng.uniform(0, 6.28)
            rr = rng.uniform(0, 0.8) * rtop
            drift = np.array([1.0, 0, 0.3]) * ph * h * 0.9
            pos = np.array([math.cos(ang) * rr, top + ph * h * 0.75, math.sin(ang) * rr]) + drift
            size = rtop * (0.55 + 1.6 * ph) * Q(1.0, 0.8)
            a = steam_a * (1 - ph) ** 1.3 * min(1.0, ph * 8)
            S.particle(tuple((T @ np.append(pos, 1))[:3]), size, (*steam_col, a), kind=1, seed=k * 0.71 + ph,
                       rot=k * 1.7)


def containment_pwr(S, T, r=21.0, h=48.0, mat=BETON, alpha=1.0):
    """buyuk kuru PWR koruma kabi: dikey silindir + yari kure kubbe, kubbe tabani bilezik, gergi kolonlari."""
    m = mat.but(alpha=alpha)
    sg = Q(96, 192)
    S.add(("kab_govde", lambda: m_lathe([(1, 0), (1, 1)], 96)) if not Q2 else
          ("kab_govde_q2", lambda: m_lathe([(1, y) for y in np.linspace(0, 1, 9)], sg)), T @ TRS((0, 0, 0), s=(r, h, r)), m)
    S.add(("kubbe", lambda: m_lathe([(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 24)], 96)) if not Q2
          else ("kubbe_q2", lambda: m_lathe([(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 48)], sg)),
          T @ TRS((0, h, 0), s=(r * 1.001, r * 0.92, r * 1.001)), m)
    if Q2 and alpha >= 0.999:
        containment_details(S, T, r, h, mat)
    S.add(("bilezik", lambda: m_lathe([(1.0, 0), (1.04, 0), (1.04, 1), (1.0, 1)], 96, smooth=False)),
          T @ TRS((0, h - 1.2, 0), s=(r, 1.4, r)), m.but(col=tuple(c * 0.9 for c in mat.col)))
    for i in range(3):        # 3 gergi kolonu (buttress)
        a = 2 * math.pi * i / 3 + 0.4
        S.add(BOX, T @ TRS((math.cos(a) * (r + 0.6), h / 2, math.sin(a) * (r + 0.6)), ry(-a), (1.6, h, 2.4)), m)
    # ekipman kapagi
    S.add(CYL, T @ TRS((r * math.cos(2.3), 9, r * math.sin(2.3)), ry(-2.3) @ rz(math.pi / 2), (3.2, 1.6, 3.2)),
          CELIK_KOYU.but(alpha=alpha))


def building(S, T, w, h, d, mat=PANEL, roof=BETON_KOYU, doors=0, windows=0, t=0.0, lit=0.0):
    if Q2:
        S.add(("bina_%d_%d_%d" % (w * 10, h * 10, d * 10), lambda: m_chamfer_box(w, h, d, 0.18)),
              T @ TRS((0, h / 2, 0)), mat)
        building_details(S, T, w, h, d, mat, roof)
    else:
        S.add(BOX, T @ TRS((0, h / 2, 0), s=(w, h, d)), mat)
    S.add(BOX, T @ TRS((0, h + 0.4, 0), s=(w + 0.6, 0.8, d + 0.6)), roof)
    for i in range(doors):
        x = -w / 2 + w * (i + 1) / (doors + 1)
        S.add(BOX, T @ TRS((x, 3.0, d / 2 + 0.05), s=(4.5, 6, 0.1)), Mat(srgb((110, 112, 116)), 0.5, 0.6, pat="boya", scale=3))
    for i in range(windows):
        x = -w / 2 + w * (i + 0.5) / windows
        e = (1.0, 0.8, 0.55) if (lit > 0 and (i * 7) % 3 != 0) else (0, 0, 0)
        S.add(BOX, T @ TRS((x, h * 0.72, d / 2 + 0.06), s=(w / windows * 0.6, 1.6, 0.1)),
              CAM.but(emi=tuple(c * lit for c in e)))
        if Q2:                                                   # pencere kasasi ve kayitlari
            ww = w / windows * 0.6
            for (cx, cy, sx, sy) in ((0, 0.85, ww + 0.2, 0.12), (0, -0.85, ww + 0.3, 0.18), (-ww / 2 - 0.05, 0, 0.12, 1.8),
                                     (ww / 2 + 0.05, 0, 0.12, 1.8)):
                S.add(BOX, T @ TRS((x + cx, h * 0.72 + cy, d / 2 + 0.12), s=(sx, sy, 0.16)), CELIK_KOYU)
            for k in range(1, max(2, int(ww / 1.2))):
                S.add(BOX, T @ TRS((x - ww / 2 + ww * k / max(2, int(ww / 1.2)), h * 0.72, d / 2 + 0.12), s=(0.06, 1.6, 0.06)), CELIK_KOYU)


def lamp_post(S, T, h=9.0, on=1.0):
    S.add(CYL_LO, T @ TRS((0, h / 2, 0), s=(0.12, h, 0.12)), CELIK_KOYU)
    S.add(BOX, T @ TRS((0.6, h, 0), s=(1.4, 0.18, 0.3)), CELIK_KOYU)
    S.add(BOX, T @ TRS((1.1, h - 0.12, 0), s=(0.5, 0.06, 0.25)), Mat((1, 1, 1), 0.3, emi=(6 * on, 4.8 * on, 3.2 * on)))
    if on > 0:
        p = (T @ np.array([1.1, h - 0.4, 0, 1]))[:3]
        S.particle(tuple(p), 1.6, (1.0, 0.8, 0.55, 0.35 * on), kind=0, add=True)


def human(S, T, col=(0.75, 0.55, 0.15), helmet=(0.95, 0.95, 0.9), walk=0.0):
    """sade, oranli insan figuru (1,75 m), is kiyafeti ve baret."""
    skin = Mat(srgb((190, 150, 120)), 0.6)
    cloth = Mat(col, 0.8)
    pants = Mat(srgb((45, 55, 75)), 0.85)
    sw = math.sin(walk) * 0.35
    for s, side in ((-1, sw), (1, -sw)):
        hip = np.array([0.1 * s, 0.92, 0])
        foot = hip + np.array([0, -0.88, 0.0]) + np.array([0, 0, side * 0.5])
        S.add(CYL_LO, T @ align(hip, foot, 0.075), pants)
        S.add(BOX, T @ TRS(tuple(foot + np.array([0, 0.04, 0.06])), s=(0.11, 0.08, 0.26)), CELIK_KOYU)
    S.add(CYL_LO, T @ TRS((0, 1.2, 0), s=(0.19, 0.6, 0.13)), cloth)
    S.add(SPH_LO, T @ TRS((0, 1.5, 0), s=(0.2, 0.08, 0.13)), cloth)
    for s, side in ((-1, -sw), (1, sw)):
        sh = np.array([0.23 * s, 1.47, 0])
        hand = sh + np.array([0.04 * s, -0.62, side * 0.35])
        S.add(CYL_LO, T @ align(sh, hand, 0.055), cloth)
        S.add(SPH_LO, T @ TRS(tuple(hand), s=0.05), skin)
    S.add(SPH_LO, T @ TRS((0, 1.66, 0), s=(0.1, 0.12, 0.11)), skin)
    S.add(SPH_LO, T @ TRS((0, 1.73, 0), s=(0.125, 0.07, 0.135)), Mat(helmet, 0.35))


def car(S, T, col=(0.55, 0.05, 0.05), lights=0.0):
    paint = Mat(col, 0.25, 0.6)
    S.add(BOX, T @ TRS((0, 0.62, 0), s=(1.8, 0.62, 4.4)), paint)
    S.add(BOX, T @ TRS((0, 1.15, -0.2), s=(1.6, 0.5, 2.3)), paint)
    S.add(BOX, T @ TRS((0, 1.15, -0.2), s=(1.62, 0.42, 2.0)), CAM)
    for x in (-0.85, 0.85):
        for z in (-1.4, 1.4):
            S.add(CYL, T @ TRS((x, 0.34, z), rz(math.pi / 2), (0.34, 0.25, 0.34)), Mat((0.03, 0.03, 0.03), 0.8))
    if lights > 0:
        for x in (-0.6, 0.6):
            S.add(BOX, T @ TRS((x, 0.7, 2.21), s=(0.35, 0.12, 0.02)), Mat((1, 1, 1), 0.2, emi=(8 * lights, 7.5 * lights, 6 * lights)))
            S.add(BOX, T @ TRS((x, 0.75, -2.21), s=(0.35, 0.12, 0.02)), Mat((1, 0, 0), 0.2, emi=(4 * lights, 0.2, 0.1)))


def pylon(S, T, h=32.0):
    """iletim hatti diregi (kafes kule, sade)."""
    m = Mat(srgb((120, 124, 128)), 0.5, 0.8)
    b = 4.0
    pts = [(-b, 0, -b), (b, 0, -b), (b, 0, b), (-b, 0, b)]
    top = [(-0.8, h, -0.8), (0.8, h, -0.8), (0.8, h, 0.8), (-0.8, h, 0.8)]
    for p, q in zip(pts, top):
        S.add(CYL_LO, T @ align(p, q, 0.18), m)
    for k in range(6):
        y0, y1 = h * k / 6, h * (k + 1) / 6
        w0, w1 = b - (b - 0.8) * k / 6, b - (b - 0.8) * (k + 1) / 6
        for s in (-1, 1):
            S.add(CYL_LO, T @ align((-w0, y0, s * w0), (w1, y1, s * w1), 0.07), m)
            S.add(CYL_LO, T @ align((s * w0, y0, -w0), (s * w1, y1, w1), 0.07), m)
    for y, wdt in ((h * 0.72, 9), (h * 0.88, 7)):
        S.add(BOX, T @ TRS((0, y, 0), s=(wdt * 2, 0.4, 0.6)), m)


def tank(S, T, r=6.0, h=10.0):
    S.add(Q(CYL, CYL_HI), T @ TRS((0, h / 2, 0), s=(r, h, r)), Mat(srgb((200, 202, 205)), 0.45, 0.4, pat="boya", scale=0.6))
    if Q2:
        tank_details(S, T, r, h)


def fence(S, T, length=60.0):
    m = Mat(srgb((130, 135, 140)), 0.5, 0.8)
    n = int(length / 3)
    for i in range(n + 1):
        S.add(CYL_LO, T @ TRS((-length / 2 + i * 3, 1.2, 0), s=(0.05, 2.4, 0.05)), m)
    S.add(BOX, T @ TRS((0, 1.2, 0), s=(length, 2.2, 0.02)), m.but(alpha=0.25))
    if Q2:
        S.add(CYL_LO, T @ align((-length / 2, 2.35, 0), (length / 2, 2.35, 0), 0.035), m)
        S.add(CYL_LO, T @ align((-length / 2, 0.1, 0), (length / 2, 0.1, 0), 0.025), m)


def plant_pwr(S, t=0.0, night=True, cut=0.0, steam=0.04, lit=1.0, people=True, goz=None, gorus=(), arac=True):
    """tam bir PWR santral yerlesimi (koruma kabi merkezde, 0,0).
    KALITE=2: cevre.cevre_doldur ile cevre doldurulur (goz: LOD, gorus: bakis cizgileri bos kalir)."""
    I = np.eye(4)
    CV = False
    if Q2:
        import cevre
        CV = cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(3000, 1, 3000)), CIM)
    S.add(BOX, TRS((10, 0.05, 40), s=(260, 0.1, 9)), ASFALT)
    S.add(BOX, TRS((-60, 0.05, 0), s=(9, 0.1, 160)), ASFALT)
    S.add(BOX, TRS((15, 0.04, 0), s=(150, 0.08, 90)), Mat(srgb((120, 118, 112)), 0.9, pat="beton", scale=0.2))
    containment_pwr(S, I, alpha=1.0 - cut)
    building(S, TRS((52, 0, -2)), 58, 34, 38, PANEL, doors=2, windows=6, lit=lit * (0.6 if night else 0))
    building(S, TRS((0, 0, -34)), 40, 22, 24, PANEL_BEJ, windows=5, lit=lit * (0.5 if night else 0))
    building(S, TRS((-36, 0, 6)), 22, 18, 30, BETON, windows=3, lit=lit * (0.4 if night else 0))
    cooling_tower(S, TRS((-40, 0, -190)), 150, steam=steam, t=t,
                  steam_col=(0.32, 0.34, 0.4) if night else (0.92, 0.93, 0.95), steam_a=0.55 if night else 0.6)
    tank(S, TRS((95, 0, 30)), 7, 12)
    tank(S, TRS((95, 0, 52)), 7, 12)
    for i, x in enumerate((-20, 20, 60, 100)):
        lamp_post(S, TRS((x, 0, 46), ry(math.pi / 2)), on=1.0 if night else 0.0)
    if not CV:
        for k in range(4):
            pylon(S, TRS((160 + k * 70, 0, -40 - k * 12)), 34)
    fence(S, TRS((20, 0, 52)), 200)
    if CV:
        cevre.cevre_doldur(S, (0, 0, 0), 400.0, 5, "santral_gece" if night else "santral_gunduz", goz=goz, t=t,
                           gol=(-330.0, -120.0, 210.0, 320.0), gorus=gorus)
    if people:
        human(S, TRS((30, 0, 42), ry(0.4)), walk=t * 3.0)
        human(S, TRS((33, 0, 43.5), ry(0.6)), col=(0.2, 0.45, 0.8), walk=t * 3.0 + 1.0)
    if arac:          # Bolum 3: arac=False -> hareketli arac sahneye disaridan eklenir
        car(S, TRS((-5 + (t * 4.0) % 80, 0, 38), ry(math.pi / 2)), lights=1.0 if night else 0.0)
    car(S, TRS((70, 0, 44)), col=(0.75, 0.75, 0.78))
    car(S, TRS((74, 0, 44)), col=(0.08, 0.1, 0.2))


# ----------------------------------------------------------------- KALITE=2 ayrintilari (yalnizca Q2'de cagrilir)
CYL_HI = ("cyl_hi", lambda: m_cyl(48))
KORKULUK = Mat(srgb((196, 170, 60)), 0.55, 0.3, pat="boya", scale=2.0)          # sari boyali korkuluk
GALVANIZ = Mat(srgb((150, 154, 158)), 0.45, 0.85, pat="fircali", scale=2.0)
UYARI = Mat(srgb((60, 10, 8)), 0.4, emi=(4.0, 0.25, 0.12))                       # ucak ikaz lambasi


def hyper_r(y, r_base, r_throat, r_top, h, y_throat):
    """m_hyperboloid ile ayni profil: kabuk yuksekligi y'deki dis yaricap."""
    if y <= y_throat:
        k = y / y_throat
        return r_throat + (r_base - r_throat) * (1 - k) ** 1.6
    k = (y - y_throat) / (h - y_throat)
    return r_throat + (r_top - r_throat) * k ** 1.8


def m_chamfer_box(w, h, d, b):
    """pahli kutu (metre olcekli, merkez orijinde): 24 noktanin dis bukey kabugu, duz normaller."""
    from scipy.spatial import ConvexHull
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                pts += [(sx * (w / 2 - b), sy * (h / 2 - b), sz * d / 2), (sx * (w / 2 - b), sy * h / 2, sz * (d / 2 - b)),
                        (sx * w / 2, sy * (h / 2 - b), sz * (d / 2 - b))]
    v = np.array(pts, float)
    hull = ConvexHull(v)
    tris = []
    for f, eq in zip(hull.simplices, hull.equations):
        a, bb, c = v[f[0]], v[f[1]], v[f[2]]
        nn = eq[:3]
        if np.dot(np.cross(bb - a, c - a), nn) < 0:
            bb, c = c, bb
        for q in (a, bb, c):
            tris.append((*q, *nn))
    return np.array(tris, np.float32)


def _box_tris(c, s, R=None):
    """birlesik mesh icin: kutu ucgenleri (konum + normal) dunya disinda yerel koordinatta."""
    bx = m_box().astype(np.float64)
    R = np.eye(3) if R is None else R
    p = (bx[:, :3] * np.asarray(s)) @ R.T + np.asarray(c)
    n = bx[:, 3:] @ R.T
    return np.concatenate([p, n], 1)


def _cyl_tris(a, b, r, seg=8):
    M = align(a, b, r)
    cy = m_cyl(seg, False).astype(np.float64)
    p = cy[:, :3] @ M[:3, :3].T + M[:3, 3]
    Ninv = np.linalg.inv(M[:3, :3]).T
    n = cy[:, 3:] @ Ninv.T
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    return np.concatenate([p, n], 1)


def m_tower_ladder(rfun, y0, y1, off=0.6, width=0.5, step=0.32, cage=1.4):
    """kabuk disinda profili izleyen dikme merdiven: iki korkuluk, basamaklar, emniyet kafesi halkalari,
    her 30 m'de dinlenme sahanligi. Tek mesh (yerel: +x yonunde, y yukari)."""
    parts = []
    ys = np.arange(y0, y1, 1.0)
    for sz in (-width / 2, width / 2):
        pts = [(rfun(y) + off, y, sz) for y in ys]
        parts.append(m_tube(pts, 0.035, 6).astype(np.float64))
    for y in np.arange(y0 + 0.2, y1, step):
        x = rfun(y) + off
        parts.append(_box_tris((x, y, 0), (0.04, 0.04, width)))
    for y in np.arange(y0 + 2.5, y1, cage):
        x = rfun(y) + off
        ring = [(x + 0.35 + 0.42 * math.cos(a), y, 0.42 * math.sin(a) * 1.3) for a in np.linspace(-1.9, 1.9, 12)]
        parts.append(m_tube(ring, 0.02, 4).astype(np.float64))
    for y in np.arange(y0 + 30, y1 - 5, 30):
        x = rfun(y) + off
        parts.append(_box_tris((x + 0.6, y - 0.05, 0), (1.6, 0.08, 2.4)))
        for sz in (-1.2, 1.2):
            parts.append(_box_tris((x + 0.6, y + 0.55, sz), (1.6, 0.05, 0.05)))
        parts.append(_box_tris((x + 1.4, y + 0.55, 0), (0.05, 0.05, 2.4)))
    return np.concatenate(parts).astype(np.float32)


def m_spray(rb, n=28):
    """kule icindeki sicak su dagitim (puskurtme) borulari: merkez yukselen boru + radyal kollar + halka."""
    parts = [_cyl_tris((0, 0, 0), (0, 1.0, 0), 1.2, 16)]
    for i in range(n):
        a = 2 * math.pi * i / n
        parts.append(_cyl_tris((0, 1.0, 0), (math.cos(a) * rb, 1.0, math.sin(a) * rb), 0.18, 8))
        for k in range(1, 7):                          # puskurtme memeleri
            q = k / 7 * rb
            parts.append(_box_tris((math.cos(a) * q, 0.78, math.sin(a) * q), (0.12, 0.35, 0.12)))
    for rr in (rb * 0.45, rb * 0.8):
        ring = [(rr * math.cos(a), 1.0, rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 96)]
        parts.append(m_tube(ring, 0.14, 6).astype(np.float64))
    return np.concatenate(parts).astype(np.float32)


def tower_details(S, T, key, rb, rt, rtop, hs, y0, mat, ladder_ang=0.67, ic=True):
    """dogal cekisli kule ayrintilari (Q2): ust saçak bilezigi, taban bilezik kirisi, dis merdiven, ikaz lambalari,
    ic puskurtme borulari. key: mesh onbellek anahtari."""
    yt = hs * 0.78
    rf = lambda y: hyper_r(y, rb, rt, rtop, hs, yt)
    S.add(("%s_sacak" % key, lambda: m_lathe([(rtop - 1.6, hs - 0.2), (rtop + 0.55, hs - 0.2), (rtop + 0.75, hs + 0.6),
                                              (rtop + 0.55, hs + 1.2), (rtop - 1.6, hs + 1.2)], 200, smooth=False)),
          T @ TRS((0, y0, 0)), mat)
    S.add(("%s_kiris" % key, lambda: m_lathe([(rb - 1.4, 0), (rb + 0.5, 0), (rb + 0.5, 1.6), (rb - 1.4, 1.6)], 200,
                                             smooth=False)), T @ TRS((0, y0 - 0.6, 0)), mat)
    S.add(("%s_merdiven" % key, lambda: m_tower_ladder(rf, 0.5, hs + 1.0)), T @ TRS((0, y0, 0), ry(-ladder_ang)), GALVANIZ)
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        S.add(SPH_LO, T @ TRS((math.cos(a) * (rtop + 0.8), y0 + hs + 1.5, math.sin(a) * (rtop + 0.8)), s=0.35), UYARI)
    for i in range(4):
        a = 2 * math.pi * i / 4 + 0.6
        r = rf(hs * 0.5) + 0.5
        S.add(SPH_LO, T @ TRS((math.cos(a) * r, y0 + hs * 0.5, math.sin(a) * r), s=0.3), UYARI)
    if ic:
        S.add(("%s_puskurtme" % key, lambda: m_spray(rb * 0.9)), T @ TRS((0, y0 + 0.6, 0)), GALVANIZ.but(col=srgb((128, 130, 132)), rough=0.75, metal=0.2))
    # kolon temel kaideleri (X kolonlarin oturdugu)
    S.add(("%s_kaide" % key, lambda: m_lathe([(rb - 1.0, 0), (rb + 1.0, 0), (rb + 1.0, 0.5), (rb - 1.0, 0.5)], 200,
                                             smooth=False)), T @ TRS((0, 0.0, 0)), mat)


def containment_details(S, T, r, h, mat):
    """koruma kabi ayrintilari (Q2): havalandirma bacasi (kab yuzeyinde, kubbe ustune kadar), ana buhar borulari,
    personel kapisi sahanligi + korkuluk, kubbe tepesinde korkuluklu platform."""
    a = 0.35 * math.pi
    top = h + r * 0.92 + 9.0
    cx, cz = math.cos(a) * (r + 1.6), math.sin(a) * (r + 1.6)
    S.add(CYL_HI, T @ TRS((cx, top / 2, cz), s=(1.1, top, 1.1)), GALVANIZ)
    for y in np.arange(6.0, h + r * 0.6, 6.0):
        S.add(BOX, T @ TRS((math.cos(a) * (r + 0.8), y, math.sin(a) * (r + 0.8)), ry(-a), (1.6, 0.35, 0.35)), GALVANIZ)
    S.add(CYL_HI, T @ TRS((cx, top + 0.3, cz), s=(1.25, 0.6, 1.25)), CELIK_KOYU)
    for z in (-5.5, 5.5):                                         # ana buhar hatlari -> turbin binasi
        S.add(CYL_HI, T @ align((r * 0.98, 24.0, z), (24.0, 24.0, z), 0.55), CELIK)
        for x in (r + 0.8, r + 2.0):
            S.add(BOX, T @ TRS((x, 12.0, z), s=(0.35, 24.0, 0.35)), CELIK_KOYU)
    ah = 2.3                                                     # ekipman kapagi sahanligi
    px, pz = math.cos(ah) * (r + 1.6), math.sin(ah) * (r + 1.6)
    S.add(BOX, T @ TRS((px, 7.0, pz), ry(-ah), (3.0, 0.2, 6.0)), GALVANIZ)
    for sz in (-3.0, 3.0):
        S.add(BOX, T @ TRS((px, 8.1, pz), ry(-ah)) @ TRS((0, 0, sz), s=(3.0, 0.06, 0.06)), KORKULUK)
    for k in range(8):
        y = 7.0 * k / 8
        S.add(BOX, T @ TRS((math.cos(ah) * (r + 3.2 + k * 0.28), y + 0.4, math.sin(ah) * (r + 3.2 + k * 0.28)), ry(-ah),
                           (0.28, 0.08, 1.2)), GALVANIZ)
    S.add(CYL_HI, T @ TRS((0, h + r * 0.92 + 0.15, 0), s=(2.2, 0.3, 2.2)), CELIK_KOYU)
    S.add(("kubbe_korkuluk", lambda: m_torus(1.0, 0.012, 64, 6)), T @ TRS((0, h + r * 0.92 + 1.2, 0), s=(2.2, 1, 2.2)),
          KORKULUK)


def building_details(S, T, w, h, d, mat, roof, seed=0):
    """bina ayrintilari (Q2): parapet, cati havalandirma (HVAC) uniteleri ve fanlar, dis inis borulari,
    duvarda kablo tavasi/boru hatti, pencere kayitlari, cati merdiveni."""
    rng = np.random.default_rng(seed + int(w * 7 + d * 3))
    for (cx, cz, sx, sz) in ((0, d / 2, w + 0.6, 0.3), (0, -d / 2, w + 0.6, 0.3), (w / 2, 0, 0.3, d + 0.6), (-w / 2, 0, 0.3, d + 0.6)):
        S.add(BOX, T @ TRS((cx, h + 1.2, cz), s=(sx, 0.9, sz)), roof)
    nu = max(1, int(w * d / 500))
    for k in range(nu):
        ux, uz = rng.uniform(-w * 0.35, w * 0.35), rng.uniform(-d * 0.3, d * 0.3)
        uw, ud = rng.uniform(2.5, 4.5), rng.uniform(2.0, 3.0)
        S.add(("hvac", lambda: m_chamfer_box(1.0, 1.0, 1.0, 0.06)), T @ TRS((ux, h + 1.6, uz), s=(uw, 1.6, ud)), GALVANIZ)
        for f in (-0.25, 0.25):
            S.add(CYL, T @ TRS((ux + f * uw, h + 2.45, uz), s=(uw * 0.18, 0.12, uw * 0.18)), CELIK_KOYU)
    for sx in (-1, 1):                                          # inis borulari (on yuz koseleri)
        S.add(CYL_LO, T @ TRS((sx * (w / 2 - 0.6), h / 2, d / 2 + 0.2), s=(0.12, h, 0.12)), CELIK_KOYU)
    S.add(BOX, T @ TRS((0, h * 0.45, d / 2 + 0.25), s=(w * 0.8, 0.25, 0.4)), GALVANIZ)            # kablo tavasi
    for x in np.linspace(-w * 0.4, w * 0.4, max(2, int(w / 6))):
        S.add(BOX, T @ TRS((x, h * 0.45 - 0.3, d / 2 + 0.2), s=(0.12, 0.5, 0.3)), GALVANIZ)
    lx = w / 2 - 1.5                                            # cati merdiveni (yan yuz)
    S.add(("bina_merdiven_%d" % int(h), lambda: m_tower_ladder(lambda y: 0.0, 0.3, h + 1.6, 0.0, 0.45, 0.3, 1.5)),
          T @ TRS((w / 2 + 0.1, 0, d / 2 - 2.0)), GALVANIZ)


def tank_details(S, T, r, h):
    S.add(("tank_kubbe", lambda: m_lathe([(math.cos(a), math.sin(a) * 0.18) for a in np.linspace(0, math.pi / 2, 16)], 64)),
          T @ TRS((0, h, 0), s=(r, r, r)), Mat(srgb((200, 202, 205)), 0.45, 0.4, pat="boya", scale=0.6))
    S.add(("tank_merdiven_%d" % int(h), lambda: m_tower_ladder(lambda y: 0.0, 0.3, h + 0.6, 0.0, 0.45, 0.3, 1.5)),
          T @ TRS((r + 0.05, 0, 0)), GALVANIZ)
    S.add(("tank_korkuluk", lambda: m_torus(1.0, 0.01, 64, 6)), T @ TRS((0, h + 1.1, 0), s=(r * 0.98, 1, r * 0.98)), KORKULUK)
    for y in (h * 0.33, h * 0.66):
        S.add(("tank_bant", lambda: m_lathe([(1.0, 0), (1.006, 0), (1.006, 1), (1.0, 1)], 64, smooth=False)),
              T @ TRS((0, y, 0), s=(r, 0.25, r)), CELIK_KOYU)


def _cevre_acik():
    """KALITE=2 ve cevre doldurma acik mi (bolum betikleri golge kutusunu buna gore birakir)."""
    if not Q2:
        return False
    import cevre
    return cevre.ACIK
