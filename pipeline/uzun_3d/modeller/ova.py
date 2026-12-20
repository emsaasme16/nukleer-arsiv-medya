"""Ova: 419 calisan + 76 insaat halindeki reaktoru temsil eden izgara; 31 kaide; yuz evlik gece mahallesi; cam sutunlar.
Dizilis ve bicimler temsilidir, sayilar kaynaktan (IAEA PRIS, WNA). Parcalar tek ag olarak birlestirilir."""
import math
import numpy as np
from gercekci import *                                                  # noqa
import santral
import cevre

BET = Mat(srgb((196, 190, 178)), 0.9, 0.0, pat="beton", scale=0.12)
BET_A = Mat(srgb((214, 208, 196)), 0.85, 0.0, pat="beton", scale=0.12)
HOL = Mat(srgb((92, 128, 160)), 0.8, 0.0, pat="boya", scale=0.2)
PLAKA = Mat(srgb((126, 124, 118)), 1.0, 0.0, pat="beton", scale=0.1)
CIMEN = Mat(srgb((88, 106, 62)), 1.0, 0.0, pat="cim", scale=0.15)
TOPRAK = Mat(srgb((150, 122, 88)), 1.0, 0.0, pat="toprak", scale=0.08)
ASFALT = Mat(srgb((74, 76, 80)), 1.0, 0.0, pat="asfalt", scale=0.3)
VINC = Mat(srgb((214, 160, 40)), 0.7, 0.0, pat="boya", scale=1)
KALIP = Mat(srgb((176, 92, 52)), 0.9, 0.0)

AX, AZ = 62.0, 70.0                                                     # izgara araligi
SUT, SAT = 21, 20                                                       # 21 x 20 = 420, bir yer bos -> 419


def yerler():
    p = [((i - (SUT - 1) / 2) * AX, (j - (SAT - 1) / 2) * AZ) for j in range(SAT) for i in range(SUT)]
    return p[:-1]


def insaat_yerler():                                                    # 4 x 19 = 76, sagda
    x0 = (SUT / 2) * AX + 70
    return [(x0 + i * AX, (j - 9) * AZ) for j in range(19) for i in range(4)]


def _kopya(tri, M3, T3):
    """tri: (n,6). Her (olcek vektoru, oteleme) icin kopya (donme yok)."""
    out = []
    for s, p in zip(M3, T3):
        a = np.array(tri, np.float32)
        s = np.asarray(s, np.float32)
        a[:, :3] = a[:, :3] * s + np.asarray(p, np.float32)
        n = a[:, 3:6] / s
        a[:, 3:6] = n / np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
        out.append(a)
    return np.concatenate(out)


def _kabuk(seg=40):
    R, H = 14.0, 30.0
    pr = [(R, 0), (R, H * 0.5), (R, H), (R + 0.5, H), (R + 0.5, H + 1.2), (R, H + 1.2)]
    pr += [(R * math.cos(a), H + 1.2 + 0.8 * R * math.sin(a)) for a in np.linspace(0.05, math.pi / 2 - 0.02, 10)]
    k = 6
    return np.concatenate([m_lathe(pr[:k], seg, smooth=False),
                           m_lathe([(R * math.cos(a), H + 1.2 + 0.8 * R * math.sin(a)) for a in np.linspace(0, math.pi / 2, 14)], seg)])


def kutular(P, dx, dy, dz, s):
    return _kopya(m_box(), [s] * len(P), [(x + dx, dy, z + dz) for x, z in P])


def cok(S, ad, P, kabuk=BET_A):
    """verilen yerlere kucuk santral: koruma kabi, turbin binasi, taban, baca."""
    S.add((ad + "_kab", lambda: _kopya(_kabuk(), [(1, 1, 1)] * len(P), [(x - 8, 0.6, z) for x, z in P])), np.eye(4), kabuk)
    S.add((ad + "_hol", lambda: kutular(P, 17, 8.5, 0, (20, 16, 30))), np.eye(4), HOL)
    S.add((ad + "_cati", lambda: kutular(P, 17, 17.0, 0, (21, 1.0, 31))), np.eye(4), BET)
    S.add((ad + "_yan", lambda: kutular(P, -8, 5.5, -18, (16, 10, 9))), np.eye(4), BET)
    S.add((ad + "_tab", lambda: kutular(P, 1, 0.35, -2, (54, 0.7, 48))), np.eye(4), PLAKA)
    S.add((ad + "_baca", lambda: _kopya(m_cyl(10), [(1.0, 44, 1.0)] * len(P), [(x + 4, 22, z - 17) for x, z in P])), np.eye(4), BET)


def insaatlar(S, t):
    P = insaat_yerler()
    n = len(P)
    h = [(0.30 + 0.62 * ((i * 37) % 19) / 18) for i in range(n)]
    duv = lambda: np.concatenate([m_lathe([(14, 0), (14, 1)], 40), m_lathe([(12.6, 1), (12.6, 0)], 40), m_lathe([(12.6, 1), (14, 1)], 40)])
    S.add(("ov_i_duv", lambda: _kopya(duv(), [(1, 30 * k, 1) for k in h], [(x - 6, 0.6, z) for x, z in P])), np.eye(4), BET)
    S.add(("ov_i_kal", lambda: _kopya(m_lathe([(14.1, 0), (14.7, 0), (14.7, 1), (14.1, 1)], 40), [(1, 2.6, 1)] * n, [(x - 6, 30 * k - 3, z) for k, (x, z) in zip(h, P)])), np.eye(4), KALIP)
    S.add(("ov_i_tab", lambda: kutular(P, 1, 0.3, 0, (54, 0.6, 56))), np.eye(4), TOPRAK)
    S.add(("ov_i_gov", lambda: kutular(P, 14, 27, 8, (1.8, 54, 1.8))), np.eye(4), VINC)
    for i, (x, z) in enumerate(P):
        B = TRS((x + 14, 54, z + 8), ry(0.35 * math.sin(0.35 * t + i) + 2.2 + i * 1.3))
        S.add(BOX, B @ TRS((11, 0.6, 0), s=(44, 1.3, 1.3)), VINC)
        S.add(BOX, B @ TRS((-9, -0.6, 0), s=(4, 3, 2.6)), BET)
        S.add(BOX, B @ TRS((0, 3.2, 0), s=(1.1, 6, 1.1)), VINC)
        S.add(CYL_LO, B @ align((22, 0.2, 0), (22, -15, 0), 0.12), santral.CELIK_KOYU)
        S.add(BOX, B @ TRS((22, -16, 0), s=(4, 1.4, 1.6)), KALIP)


def ova(S, t, insaat=False):
    S.add(("ov_yer", lambda: _kopya(m_box(), [(14000, 1, 14000)], [(0, -0.55, 0)])), np.eye(4), CIMEN)
    L = SAT * AZ + 40
    for i in range(SUT + 1):
        if i % 3 == 0:
            S.add(BOX, TRS(((i - SUT / 2) * AX + 1, 0.02, 0), s=(7, 0.12, L)), ASFALT)
    for j in range(0, SAT + 1, 2):
        S.add(BOX, TRS((0, 0.04, (j - SAT / 2) * AZ - 2), s=(SUT * AX + 30, 0.12, 7)), ASFALT)
    cok(S, "ov_c", yerler())
    if insaat:
        insaatlar(S, t)
    S.add(("ov_dag", lambda: cevre.m_ridge(4200, 60, 420, 31, 360, 900)), np.eye(4), Mat(srgb((96, 112, 104)), 1.0, pat="toprak", scale=0.004, cast=False))
    S.add(("ov_agac", _agaclar), np.eye(4), Mat(srgb((54, 78, 44)), 1.0, 0.0))


def _agaclar():
    """ova cevresinde koruluk: basit tac kumeleri."""
    rng = np.random.default_rng(12)
    M, T = [], []
    while len(M) < 5400:
        x, z = rng.uniform(-2300, 2300), rng.uniform(-2300, 2300)
        if (-720 < x < 1080 and -780 < z < 780) or cevre.fbm(np.array([x * 0.0016 + 5]), np.array([z * 0.0016 + 5]), 4, 3)[0] < 0.5:
            continue
        s = rng.uniform(3.5, 6)
        for q in range(3):                                              # katmanli cam agaci
            M.append((s * (1 - 0.26 * q), s * 1.7, s * (1 - 0.26 * q)))
            T.append((x, s * (0.5 + 0.95 * q), z))
    return _kopya(m_lathe([(1.0, 0), (0.02, 1)], 9), M, T)


# ------------------------------------------------------------------ 31 kaide
RENK = [(66, 108, 150), (170, 92, 62), (92, 132, 92), (184, 150, 78), (120, 96, 140), (70, 136, 138)]


def kaideler(S, n=31):
    """n kaide: iki halka; her birinde bir kucuk santral maketi. Kaide renkleri sustur."""
    S.add(BOX, TRS((0, -0.1, 0), s=(60, 0.2, 60)), Mat(srgb((74, 80, 92)), 1.0, pat="beton", scale=0.3))
    S.add(("ov_sal", lambda: m_lathe([(22, 0), (22, 14)], 96)), np.eye(4), Mat(srgb((84, 94, 112)), 1.0, pat="beton", scale=0.2, cast=False))
    P = []
    for k in range(n):
        R, m, i = (8.6, 19, k) if k < 19 else (5.0, 12, k - 19)
        a = 2 * math.pi * i / m + (0.12 if k >= 19 else 0)
        P.append((R * math.sin(a), R * math.cos(a), 0.5 if k < 19 else 0.9))
    for k, (x, z, h) in enumerate(P):
        S.add(CYL, TRS((x, h / 2, z), s=(1.0, h, 1.0)), Mat(srgb(RENK[k % 6]), 0.85, 0.0, pat="boya", scale=1))
        B = TRS((x, h, z), ry(math.atan2(x, z)), 0.036)
        S.add(("ov_kab1", _kabuk), B @ TRS((-8, 0, 0)), BET_A)
        S.add(BOX, B @ TRS((15, 8, 0), s=(17, 16, 26)), HOL)
        S.add(BOX, B @ TRS((15, 16.5, 0), s=(18, 1, 27)), BET)
    return P


# ------------------------------------------------------------------ 100 evlik gece mahallesi
def mahalle(S, t, yanan, parla=1.0):
    """5 x 20 = 100 ev; yanan: isigi yanan ev sayisi."""
    sira = np.random.default_rng(5).permutation(100)
    P = [((i - 2) * 17 + (2 if j % 2 else -2), (j - 9.5) * 17) for j in range(20) for i in range(5)]
    on = [P[k] for k in sira[:yanan]]
    off = [P[k] for k in sira[yanan:]]
    S.add(BOX, TRS((0, -0.1, 0), s=(9000, 0.2, 9000)), Mat(srgb((62, 78, 56)), 1.0, pat="cim", scale=0.2))
    for j in range(21):
        S.add(BOX, TRS((0, 0.03, (j - 10) * 17 - 0.2), s=(96, 0.08, 4)), ASFALT)
    for x in (-50, 50):
        S.add(BOX, TRS((x, 0.03, 0), s=(6, 0.08, 350)), ASFALT)
    S.add(("mh_agac", _mh_agac), np.eye(4), Mat(srgb((54, 78, 50)), 1.0))
    S.add(("mh_duv", lambda: kutular(P, 0, 2.6, 0, (9, 5.2, 7.5))), np.eye(4), Mat(srgb((176, 168, 152)), 0.95, pat="boya", scale=0.4))
    S.add(("mh_cat", lambda: np.concatenate([_cati(x, z) for x, z in P])), np.eye(4), Mat(srgb((120, 70, 56)), 0.95, pat="boya", scale=0.4))

    def pen(Q):
        out = []
        for dx in (-2.8, 0.0, 2.8):
            out.append(kutular(Q, dx, 2.9, 3.78, (1.7, 1.9, 0.1)))
        for dz in (-1.8, 1.8):
            out.append(kutular(Q, 4.53, 2.9, dz, (0.1, 1.9, 1.7)))
            out.append(kutular(Q, -4.53, 2.9, dz, (0.1, 1.9, 1.7)))
        return np.concatenate(out)
    S.add(("mh_p_on%d" % yanan, lambda: pen(on)), np.eye(4), Mat(srgb((230, 180, 110)), 0.6, emi=tuple(c * parla for c in (1.5, 0.92, 0.36))))
    S.add(("mh_p_of%d" % yanan, lambda: pen(off)), np.eye(4), Mat(srgb((28, 34, 46)), 0.7))
    S.add(("mh_yer%d" % yanan, lambda: kutular(on, 0, 0.05, 5.6, (9, 0.06, 3.4))), np.eye(4), Mat(srgb((120, 96, 60)), 1.0, emi=tuple(c * parla for c in (0.20, 0.12, 0.045))))
    S.add(("ov_dag2", lambda: cevre.m_ridge(2200, 90, 330, 9, 240, 500)), np.eye(4), Mat(srgb((92, 106, 128)), 1.0, cast=False))
    return on


def _mh_agac():
    rng = np.random.default_rng(21)
    M, T = [], []
    while len(M) < 2100:
        x, z = rng.uniform(-420, 420), rng.uniform(-520, 330)
        if abs(x) < 58 and abs(z) < 182:
            continue
        s = rng.uniform(2.2, 4.0)
        for q in range(3):
            M.append((s * (1 - 0.26 * q), s * 1.7, s * (1 - 0.26 * q)))
            T.append((x, s * (0.5 + 0.95 * q), z))
    return _kopya(m_lathe([(1.0, 0), (0.02, 1)], 9), M, T)


def _cati(x, z):
    w, d, y0, y1 = 5.1, 4.4, 5.1, 7.9
    a, b, c, e = (-w, y0, -d), (w, y0, -d), (w, y0, d), (-w, y0, d)
    r0, r1 = (-w, y1, 0), (w, y1, 0)
    T = []
    for q in ((e, c, r1, r0), (b, a, r0, r1), (c, b, r1), (a, e, r0)):
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        n = n / np.linalg.norm(n)
        for k in ((0, 1, 2), (0, 2, 3)) if len(q) == 4 else ((0, 1, 2),):
            for m in k:
                T.append((q[m][0] + x, q[m][1], q[m][2] + z, *n))
    return np.array(T, np.float32)


# ------------------------------------------------------------------ cam sutunlar
def sutunlar(S, t, n, oran, aralik=1.5, h=3.2, sol=3):
    """n cam sutun; icinde 'elektrik payi' kadar parlak dolgu. oran: 0..1 (ya da liste)."""
    S.add(BOX, TRS((0, -0.1, 0), s=(60, 0.2, 60)), Mat(srgb((70, 78, 94)), 1.0, pat="beton", scale=0.4))
    S.add(BOX, TRS((0, 5, -7), s=(60, 16, 0.4)), Mat(srgb((78, 90, 112)), 1.0, pat="beton", scale=0.3))
    P = []
    for k in range(n):
        m = min(sol, n)
        r, c = divmod(k, m)
        say = min(m, n - r * m)
        P.append(((c - (say - 1) / 2) * aralik, 0.0, 1.5 - r * aralik * 1.0))
    for k, p in enumerate(P):
        o = oran[k] if hasattr(oran, "__len__") else oran
        S.add(CYL, TRS((p[0], 0.12, p[2]), s=(0.52, 0.24, 0.52)), Mat(srgb((54, 60, 72)), 0.8, 0.2))
        S.add(CYL, TRS((p[0], 0.26 + h * o / 2, p[2]), s=(0.36, h * o, 0.36)), Mat(srgb((236, 168, 62)), 0.7, emi=(0.42, 0.24, 0.05)))
        for q in range(1, 4):
            S.add(("ov_hal", lambda: m_torus(1.0, 0.03, 48, 8)), TRS((p[0], 0.26 + h * q / 4, p[2]), s=(0.43, 0.43, 0.43)), Mat(srgb((214, 220, 228)), 0.6))
        S.add(CYL, TRS((p[0], 0.26 + h / 2, p[2]), s=(0.41, h, 0.41)), Mat(srgb((170, 200, 224)), 0.4, 0.0, alpha=0.20))
        S.add(CYL, TRS((p[0], 0.30 + h, p[2]), s=(0.46, 0.1, 0.46)), Mat(srgb((54, 60, 72)), 0.8, 0.2))
    return P


# ------------------------------------------------------------------ kayit arsivi
def arsiv(S, t):
    """iki yanda raf, dosya klasorleri; kayitlarin yillar boyu birikmesini anlatir."""
    S.add(BOX, TRS((0, -0.05, -8), s=(12, 0.1, 40)), Mat(srgb((92, 88, 84)), 1.0, pat="beton", scale=0.6))
    S.add(BOX, TRS((0, 3.6, -8), s=(12, 0.1, 40)), Mat(srgb((150, 150, 148)), 1.0))
    S.add(BOX, TRS((0, 1.8, -20), s=(12, 4, 0.2)), Mat(srgb((132, 136, 142)), 1.0, pat="boya"))
    for s in (-1, 1):
        S.add(BOX, TRS((s * 1.95, 1.5, -8), s=(0.05, 3.0, 26)), Mat(srgb((96, 102, 112)), 0.8))
        for y in (0.15, 0.75, 1.35, 1.95, 2.55):
            S.add(BOX, TRS((s * 1.68, y, -8), s=(0.5, 0.04, 26)), Mat(srgb((120, 126, 134)), 0.7, 0.2))
        for k in range(14):
            S.add(BOX, TRS((s * 1.44, 1.5, 4 - k * 2), s=(0.05, 3.0, 0.06)), Mat(srgb((120, 126, 134)), 0.7, 0.2))
        for c in range(5):
            def kl(c=c, s=s):
                rng = np.random.default_rng(3)
                M, T = [], []
                for y in (0.17, 0.77, 1.37, 1.97, 2.57):
                    z = 4.6
                    while z > -20:
                        w = rng.uniform(0.05, 0.09)
                        h = rng.uniform(0.33, 0.42)
                        kk = int(rng.integers(0, 5))
                        if rng.uniform() > 0.06 and kk == c:
                            M.append((0.30, h, w * 0.92))
                            T.append((s * 1.62, y + h / 2, z))
                        z -= w
                return _kopya(m_box(), M, T)
            S.add(("ov_kl%d%d" % (c, s), kl), np.eye(4), Mat(srgb([(96, 108, 124), (140, 108, 98), (106, 116, 106), (168, 158, 138), (112, 114, 118)][c]), 0.9))
    for k in range(5):
        S.light((0, 3.3, 2 - k * 4.5), 6.0, (1.0, 0.95, 0.86), 1.1)
