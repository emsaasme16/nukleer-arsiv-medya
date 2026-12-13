"""PWR birincil devresi (Bolum 5, 2026-12-12). Tarif: NRC Reactor Concepts Manual bolum 4 "Pressurized Water
Reactor Systems" (s. 4-3..4-19): reaktor kabi + cekirdek fici + alt destek plakasi + ust ic donanim (kilavuz
sutunlar), numune tutuculari; dongu = reaktor sogutma pompasi + buhar ureteci + borular (2/3/4 dongu);
buhar ureteci (ters U tupler, tup aynasi, iki asamali nem ayirma: siklon ayiricilar + kurutucular, besleme halkasi);
pompa (alta hidrolik bolum: cark + salyangoz, ortada conta paketi, ustte hava sogutmali buyuk motor);
basinclandirici (su + buhar, alt baslikta elektrikli isiticilar, tepede puskurtme agzi, tahliye ve emniyet vanalari,
tahliye tanki). Kaynakta olcu olmayan her sey tipik, sade oranlarla. Metre, y yukari; reaktor kabi orijinde
(yakit.vessel ile ayni koordinat: silindir y 0..9, nozullar y=7,6)."""
import math
import numpy as np
from gercekci import *
import yakit

_M = {}


def mesh(key, fn):
    if key not in _M:
        _M[key] = (key, fn)
    return _M[key]


# ----------------------------------------------------------------- malzemeler (genis yuzeyler mat: parlama yok)
YALITIM = Mat(srgb((172, 174, 176)), 0.72, 0.25, pat="boya", scale=0.8)     # yansitici metal yalitim panelleri
CELIK = Mat(srgb((128, 130, 134)), 0.6, 0.9, pat="fircali", scale=0.8)
CELIK_IC = Mat(srgb((150, 152, 156)), 0.55, 0.9, pat="fircali", scale=1.2)    # paslanmaz kaplama (ic yuz)
KESIT_M = Mat(srgb((172, 120, 78)), 0.7, 0.2)                                  # kesit yuzu
MOTOR_BOYA = Mat(srgb((70, 96, 120)), 0.55, 0.25, pat="boya", scale=1.0)
SARI_BOYA = Mat(srgb((206, 170, 52)), 0.6, 0.2, pat="boya", scale=1.5)
BETON = Mat(srgb((126, 124, 118)), 0.95, 0.0, pat="beton", scale=0.35)
BETON_KOYU = Mat(srgb((112, 110, 106)), 0.93, 0.0, pat="beton", scale=0.35)
IZGARA = Mat(srgb((120, 122, 124)), 0.7, 0.6, pat="kafes", scale=4.0)
TUP_M = Mat(srgb((186, 170, 150)), 0.45, 1.0, pat="fircali", scale=3.0)        # alasim 600/690 tupler (acik)
VANA_M = Mat(srgb((88, 92, 98)), 0.5, 0.8, pat="fircali", scale=1.0)
KIRMIZI_TEKER = Mat(srgb((150, 40, 32)), 0.6, 0.2, pat="boya")


# ----------------------------------------------------------------- yardimci geometri
def m_kabuk(profile, t, a0=0.0, a1=2 * math.pi, seg=64):
    """kalinlikli donel kabuk: profile [(r,y)] dis yuz; ic yuz normal boyunca t iceride; a0..a1 acik ise kesit yuzleri."""
    pr = np.asarray(profile, float)
    n = len(pr)
    nr = np.zeros((n, 2))
    for i in range(n):
        a = pr[max(i - 1, 0)]
        b = pr[min(i + 1, n - 1)]
        d = b - a
        nn = np.array([d[1], -d[0]])
        nr[i] = nn / (np.linalg.norm(nn) + 1e-12)
    inner = pr - nr * t
    inner[:, 0] = np.maximum(inner[:, 0], 0.0)
    full = abs((a1 - a0) - 2 * math.pi) < 1e-6
    angs = np.linspace(a0, a1, seg + 1)
    tris = []
    for (P, sg) in ((pr, 1.0), (inner, -1.0)):
        for j in range(seg):
            c0, s0, c1, s1 = math.cos(angs[j]), math.sin(angs[j]), math.cos(angs[j + 1]), math.sin(angs[j + 1])
            for i in range(n - 1):
                q = []
                for (ii, c, s) in ((i, c0, s0), (i, c1, s1), (i + 1, c1, s1), (i + 1, c0, s0)):
                    r, y = P[ii]
                    nx, ny = nr[ii] * sg
                    q.append((r * c, y, r * s, nx * c, ny, nx * s))
                order = (0, 2, 1, 0, 3, 2) if sg > 0 else (0, 1, 2, 0, 2, 3)
                tris += [q[k] for k in order]
    if not full:
        for b, sgn in ((a0, -1.0), (a1, 1.0)):
            c, s = math.cos(b), math.sin(b)
            nn = (-s * sgn, 0.0, c * sgn)
            for i in range(n - 1):
                q = [(pr[i][0] * c, pr[i][1], pr[i][0] * s), (pr[i + 1][0] * c, pr[i + 1][1], pr[i + 1][0] * s),
                     (inner[i + 1][0] * c, inner[i + 1][1], inner[i + 1][0] * s), (inner[i][0] * c, inner[i][1], inner[i][0] * s)]
                tris += [(*q[0], *nn), (*q[1], *nn), (*q[2], *nn), (*q[0], *nn), (*q[2], *nn), (*q[3], *nn)]
    return np.array(tris, np.float32)


def yumusak_yol(pts, r=0.8, n=6):
    """kose yuvarlatilmis cokgen yol (boru dirsekleri)."""
    P = [np.asarray(p, float) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        da, dc = norm(a - b), norm(c - b)
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        rr = min(r, la * 0.45, lc * 0.45)
        p0, p1 = b + da * rr, b + dc * rr
        for k in range(n + 1):
            f = k / n
            out.append((1 - f) ** 2 * p0 + 2 * (1 - f) * f * b + f * f * p1)
    out.append(P[-1])
    # ara noktalar (uzun duz parcalarda tup halkalari icin)
    dense = [out[0]]
    for q in out[1:]:
        L = np.linalg.norm(q - dense[-1])
        m = max(1, int(L / 1.5))
        for k in range(1, m + 1):
            dense.append(dense[-1] + (q - dense[-1]) * (1.0 / (m - k + 1)))
    return np.array(dense)


def yol_noktasi(path, s):
    """path uzerinde 0..1 arasi yay uzunlugu orani -> nokta."""
    P = np.asarray(path, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L = d[-1]
    x = (s % 1.0) * L
    i = max(0, min(int(np.searchsorted(d, x)) - 1, len(P) - 2))
    f = (x - d[i]) / max(d[i + 1] - d[i], 1e-6)
    return P[i] * (1 - f) + P[i + 1] * f


def boru(S, key, pts, r, mat, T=None, rr=0.8, flans=True):
    path = yumusak_yol(pts, rr)
    M = np.eye(4) if T is None else T
    S.add(mesh("boru_" + key, lambda: m_tube(path, r, 20)), M, mat)
    if flans:
        for p, q in ((path[0], path[1]), (path[-1], path[-2])):
            S.add(CYL, M @ align(p, p + norm(p - q) * 0.12, r * 1.22), CELIK)
    return path


def vana(S, T, s=1.0, govde=VANA_M, teker=True, aktuator=False):
    """sade vana: govde (kure+flans), kapak, mil ve el carki ya da aktuator."""
    S.add(SPH, T @ TRS((0, 0, 0), s=0.26 * s), govde)
    S.add(CYL, T @ TRS((0, 0.28 * s, 0), s=(0.16 * s, 0.25 * s, 0.16 * s)), govde)
    S.add(CYL_LO, T @ TRS((0, 0.62 * s, 0), s=(0.03 * s, 0.5 * s, 0.03 * s)), CELIK)
    if aktuator:
        S.add(CYL, T @ TRS((0, 0.95 * s, 0), s=(0.24 * s, 0.4 * s, 0.24 * s)), SARI_BOYA)
    elif teker:
        S.add(("vana_teker", lambda: m_torus(1.0, 0.08, 24, 8)), T @ TRS((0, 0.88 * s, 0), s=0.22 * s), KIRMIZI_TEKER)


# ----------------------------------------------------------------- reaktor kabi ic donanimi
FICI_R = 1.98
ALT_PLAKA_Y = 1.45
CORE_Y = 1.6
UST_PLAKA_Y = 5.62
UST_DESTEK_Y = 8.05


def fici(S, T, cut=0.0, y0=0.6, y1=7.9, alpha=1.0, numune=True, numune_kalk=0.0):
    """cekirdek ficisi (silindir), alt destek plakasi, numune tutuculari (fici disinda)."""
    a1 = 2 * math.pi - cut * math.pi
    m = CELIK_IC.but(alpha=alpha)
    if cut > 0:
        S.add(("fici_kes_%d" % int(cut * 20), lambda: yakit.m_arc_tube(FICI_R, FICI_R - 0.06, 0, a1, 72)),
              T @ TRS((0, (y0 + y1) / 2, 0), ry(math.pi / 2 + cut * math.pi / 2), (1, y1 - y0, 1)), m)
    else:
        S.add(CYL_OPEN, T @ TRS((0, (y0 + y1) / 2, 0), s=(FICI_R, y1 - y0, FICI_R)), m)
    S.add(("fici_flans_%d" % int(cut * 20), lambda: m_kabuk([(FICI_R + 0.25, 0), (FICI_R + 0.25, 0.25)], 0.3, 0, a1 if cut > 0 else 2 * math.pi, 64)),
          T @ TRS((0, y1 - 0.1, 0), ry(math.pi / 2 + cut * math.pi / 2) if cut > 0 else None), m)
    S.add(CYL, T @ TRS((0, ALT_PLAKA_Y, 0), s=(FICI_R - 0.04, 0.22, FICI_R - 0.04)), CELIK_IC.but(pat="kafes", scale=6.0, alpha=alpha))
    for k in range(8):                                     # alt destek kolonlari
        a = k * math.pi / 4
        S.add(CYL_LO, T @ TRS((math.cos(a) * 1.2, (y0 + ALT_PLAKA_Y) / 2, math.sin(a) * 1.2), s=(0.08, ALT_PLAKA_Y - y0, 0.08)), m)
    if numune:
        for k, a in enumerate((math.pi * 0.62, math.pi * 0.88, math.pi * 1.12, math.pi * 1.38, math.pi * 0.08, math.pi * 1.92)):
            if cut > 0 and math.sin(a) > 0.2:
                continue
            dy = numune_kalk if k == 2 else 0.0
            p = (math.cos(a) * (FICI_R + 0.07), 3.6 + dy, math.sin(a) * (FICI_R + 0.07))
            S.add(BOX, T @ TRS(p, ry(-a), (0.07, 1.1, 0.16)), CELIK.but(alpha=alpha))
            S.add(BOX, T @ TRS((p[0], p[1] + 0.6, p[2]), ry(-a), (0.09, 0.08, 0.2)), CELIK.but(alpha=alpha))


def ust_ic(S, T, cut=0.0, alpha=1.0, kilavuz=True, hl=0.0):
    """ust ic donanim: ust cekirdek plakasi, kilavuz sutunlar, ust destek plakasi."""
    m = CELIK_IC.but(alpha=alpha)
    if hl > 0:
        m = m.but(emi=(0.25 * hl, 0.18 * hl, 0.05 * hl))
    S.add(CYL, T @ TRS((0, UST_PLAKA_Y, 0), s=(FICI_R - 0.05, 0.12, FICI_R - 0.05)), m.but(pat="kafes", scale=6.0))
    S.add(CYL, T @ TRS((0, UST_DESTEK_Y, 0), s=(FICI_R + 0.1, 0.35, FICI_R + 0.1)), m)
    if kilavuz:
        for (x, z) in yakit.core_positions(0.43):
            if x * x + z * z > 1.55 ** 2:
                continue
            if cut > 0 and z > 0.05:
                continue
            S.add(CYL_LO, T @ TRS((x, (UST_PLAKA_Y + UST_DESTEK_Y) / 2, z), s=(0.085, UST_DESTEK_Y - UST_PLAKA_Y, 0.085)), m)
            S.add(CYL_LO, T @ TRS((x, UST_PLAKA_Y + 0.5, z), s=(0.1, 0.08, 0.1)), m)


def kab_ici(S, T, cut=1.0, alpha=1.0, core_glow=0.05, kilavuz=True, ust_hl=0.0, rcca_ins=None, numune_kalk=0.0, lod=1):
    """kesitli kap + fici + cekirdek + ust ic donanim (+ istenirse tum kontrol cubugu kumelerinin ucu)."""
    fici(S, T, cut=cut, alpha=alpha, numune_kalk=numune_kalk)
    yakit.core(S, T @ TRS((0, CORE_Y, 0)), lod=lod, glow=core_glow)
    ust_ic(S, T, cut=cut, alpha=alpha, kilavuz=kilavuz, hl=ust_hl)
    if rcca_ins is not None:
        # kumeler: kilavuz sutun icinde surucu milleri ve cekirdege giren absorban demetin tepesi (sade)
        top = CORE_Y + 0.07 + yakit.ROD_L
        for (x, z) in yakit.core_positions(0.43):
            if x * x + z * z > 1.55 ** 2 or (cut > 0 and z > 0.05):
                continue
            yb = top + 0.15 - rcca_ins * yakit.ROD_L
            S.add(BOX, T @ TRS((x, yb + 0.55, z), s=(0.17, 0.05, 0.17)), CELIK_IC)
            S.add(CYL_LO, T @ TRS((x, yb + 0.55 + (UST_DESTEK_Y + 1.2 - yb - 0.55) / 2, z), s=(0.025, UST_DESTEK_Y + 1.2 - yb - 0.55, 0.025)), CELIK)


# ----------------------------------------------------------------- buhar ureteci
SG_PROF = [(0.0, -1.55), (0.6, -1.48), (1.1, -1.2), (1.45, -0.8), (1.66, -0.3), (1.72, 0.0), (1.72, 10.2), (1.86, 10.9),
           (2.28, 12.2), (2.3, 12.6), (2.3, 17.0), (2.1, 18.1), (1.6, 18.8), (0.9, 19.15), (0.0, 19.3)]


def buhar_ureteci(S, T, mat=YALITIM, ayrinti=True):
    """dis gorunum: alt kanal basligi (yari kure), alt govde, konik gecis, genis ust govde ve kubbe; nozullar,
    destek ayaklari, insan kapaklari, besleme suyu ve buhar cikisi. T: kanal basligi merkezi (tup aynasi) yerel y=0."""
    S.add(mesh("sg_dis", lambda: m_lathe(SG_PROF, 72)), T, mat)
    for y in (2.0, 4.5, 7.0, 9.5, 13.5, 15.8):              # yalitim panel bantlari
        S.add(CYL, T @ TRS((0, y, 0), s=(2.33 if y > 12 else 1.75, 0.06, 2.33 if y > 12 else 1.75)), mat.but(col=tuple(c * 0.88 for c in mat.col)))
    S.add(CYL, T @ TRS((0, 0.0, 0), s=(1.86, 0.35, 1.86)), CELIK)                       # tup aynasi bileziği
    S.add(CYL, T @ TRS((0, 19.35, 0), s=(0.45, 0.6, 0.45)), CELIK)                      # buhar cikis nozulu
    if ayrinti:
        for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi):                            # ayaklar
            S.add(CYL_LO, T @ TRS((math.cos(a) * 1.1, -4.2, math.sin(a) * 1.1), s=(0.18, 3.6, 0.18)), BETON_KOYU.but(pat="boya", col=srgb((92, 96, 100))))
        S.add(CYL, T @ TRS((2.35, 14.2, 0), rz(math.pi / 2), (0.25, 0.5, 0.25)), CELIK)   # besleme suyu nozulu
        for a in (0.4, 2.6):                                                             # insan kapaklari (ust)
            S.add(CYL, T @ TRS((math.cos(a) * 2.32, 16.2, math.sin(a) * 2.32), ry(-a) @ rz(math.pi / 2), (0.32, 0.12, 0.32)), CELIK)
        for a in (0.9, 2.2):                                                             # kanal basligi insan kapaklari
            S.add(CYL, T @ TRS((math.cos(a) * 1.35, -1.0, math.sin(a) * 1.35), ry(-a) @ rz(0.9), (0.28, 0.1, 0.28)), CELIK)


def m_u_tup(rr, leg0, leg1, r):
    pts = [(-rr, leg0, 0.0), (-rr, leg1, 0.0)]
    for k in range(1, 16):
        a = math.pi - math.pi * k / 16
        pts.append((rr * math.cos(a), leg1 + rr * math.sin(a), 0.0))
    pts += [(rr, leg1, 0.0), (rr, leg0, 0.0)]
    dense = []
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i + 1])
        m = max(1, int(np.linalg.norm(b - a) / 0.8))
        for k in range(m):
            dense.append(a + (b - a) * k / m)
    dense.append(np.array(pts[-1]))
    return m_tube(dense, r, 8)


SG_TUP_R = [0.12 + 0.105 * k for k in range(14)]
SG_TUP_UST = 9.4


def u_tup_yolu(rr, y0=0.35, y1=SG_TUP_UST, n=120):
    """tek U tupun icinden akis yolu (sicak bacak -x, soguk bacak +x)."""
    out = []
    L1 = y1 - y0
    Lb = math.pi * rr
    tot = 2 * L1 + Lb
    for i in range(n + 1):
        s = tot * i / n
        if s < L1:
            out.append((-rr, y0 + s, 0.0))
        elif s < L1 + Lb:
            a = math.pi - (s - L1) / rr
            out.append((rr * math.cos(a), y1 + rr * math.sin(a), 0.0))
        else:
            out.append((rr, y1 - (s - L1 - Lb), 0.0))
    return np.array(out)


def buhar_ureteci_kesit(S, T, t=0.0, akis=1.0, kaynama=1.0, ayirici_don=1.0, sicak=1.0, ust=True, alt=True):
    """yari acik buhar ureteci (+z yarisi kesik). Tup demeti: x-y duzleminde ic ice ters U tupler, z'de siralar."""
    a0, a1 = math.pi, 2 * math.pi        # yalniz -z yarisi (arka) kalir; kamera +z'de
    S.add(mesh("sg_kabuk", lambda: m_kabuk(SG_PROF[3:-3], 0.12, a0, a1, 48)), T, YALITIM)
    S.add(mesh("sg_alt_kabuk", lambda: m_kabuk(SG_PROF[:5], 0.14, a0, a1, 32)), T, CELIK)
    S.add(mesh("sg_ust_kabuk", lambda: m_kabuk(SG_PROF[-4:], 0.12, a0, a1, 32)), T, YALITIM)
    # tup aynasi (kalin disk, kesitte yarisi), bolme plakasi
    S.add(mesh("sg_ayna", lambda: m_kabuk([(1.6, -0.3), (1.6, 0.35)], 1.6, a0, a1, 40)), T, KESIT_M)
    S.add(BOX, T @ TRS((0, -0.75, -0.75), s=(0.05, 1.5, 1.5)), CELIK)
    # tup sargisi (wrapper) arka yarim
    S.add(("sg_sargi", lambda: yakit.m_arc_tube(1.62, 1.6, 0, math.pi, 48)), T @ TRS((0, 5.3, 0), ry(math.pi), (1, 10.0, 1)), CELIK_IC.but(alpha=0.9))
    if alt:
        for k, rr in enumerate(SG_TUP_R):
            mk = mesh("sg_u_%d" % k, lambda rr=rr: m_u_tup(rr, 0.35, SG_TUP_UST, 0.018))
            for row in range(9):
                z = -0.04 - row * 0.15
                if rr * rr + z * z > 1.55 ** 2:
                    continue
                g = 1.0 if row == 0 else 0.0
                S.add(mk, T @ TRS((0, 0, z)), TUP_M if g == 0 else TUP_M.but(emi=(0.35 * sicak, 0.12 * sicak, 0.03 * sicak)))
        # destek plakalari (yumurta kafesi)
        for y in (1.6, 3.0, 4.4, 5.8, 7.2, 8.6):
            S.add(mesh("sg_dp", lambda: m_kabuk([(1.58, -0.03), (1.58, 0.03)], 1.58, a0, a1, 32)), T @ TRS((0, y, 0)), IZGARA)
        # birincil akis: on siradaki tuplerde isikli damlalar (sicak bacakta turuncu, soguk bacakta sariya-maviye)
        if akis > 0:
            for k in (1, 4, 7, 10, 13):
                rr = SG_TUP_R[k]
                path = u_tup_yolu(rr)
                for j in range(5):
                    s = (t * 0.06 * akis + j / 5 + k * 0.13) % 1.0
                    p = yol_noktasi(path, s)
                    c = np.array([1.0, 0.45, 0.12]) * (1 - s) + np.array([0.95, 0.75, 0.35]) * s
                    S.particle(tuple((T @ np.array([p[0], p[1], -0.04 + 0.03, 1.0]))[:3]), 0.07, (c[0], c[1], c[2], 0.9 * sicak), add=True)
        # ikincil: tuplerin arasinda kabarciklar (kaynama)
        if kaynama > 0:
            rng = np.random.default_rng(31)
            for i in range(220):
                x = rng.uniform(-1.45, 1.45)
                z = rng.uniform(-1.4, -0.02)
                if x * x + z * z > 1.5 ** 2:
                    continue
                sp = rng.uniform(0.6, 1.4)
                y = 0.6 + ((rng.uniform(0, 12) + t * 1.1 * sp) % 11.0)
                sz = 0.025 + 0.03 * clamp_(y / 11.0)
                S.particle(tuple((T @ np.array([x, y, z, 1.0]))[:3]), sz, (0.85, 0.93, 1.0, 0.55 * kaynama), kind=2)
    # su seviyesi (ust govdede), besleme halkasi
    S.add(mesh("sg_su", lambda: m_kabuk([(2.17, -0.01), (2.17, 0.01)], 2.17, a0, a1, 40)), T @ TRS((0, 13.3, 0)),
          Mat(srgb((60, 110, 130)), 0.35, 0.0, pat="su", scale=0.6, alpha=0.55))
    S.add(("sg_halka", lambda: m_torus(1.0, 0.06, 40, 10)), T @ TRS((0, 12.3, 0), s=(2.0, 1.0, 2.0)), CELIK)
    if ust:
        # siklon ayiricilar: guverte uzerinde dikey borular (arka yari + orta sira), kurutucular (sevron kutular)
        S.add(mesh("sg_guverte", lambda: m_kabuk([(2.15, -0.05), (2.15, 0.05)], 2.15, a0, a1, 40)), T @ TRS((0, 13.9, 0)), CELIK)
        for (x, z) in ((-1.4, -0.4), (-0.7, -0.4), (0.0, -0.4), (0.7, -0.4), (1.4, -0.4), (-1.05, -1.15), (-0.35, -1.15),
                       (0.35, -1.15), (1.05, -1.15), (-0.6, -1.75), (0.6, -1.75)):
            S.add(CYL, T @ TRS((x, 14.9, z), s=(0.26, 2.0, 0.26)), CELIK_IC)
            S.add(CYL, T @ TRS((x, 16.0, z), s=(0.2, 0.2, 0.2)), CELIK)
            if ayirici_don > 0 and z > -0.5:                   # donen buhar-su karisimi (sarmal isik)
                for j in range(6):
                    a = t * 6.0 * ayirici_don + j * math.pi / 3 + x
                    yy = 14.1 + ((j * 0.33 + t * 0.9) % 1.8)
                    S.particle(tuple((T @ np.array([x + math.cos(a) * 0.2, yy, z + 0.27 + math.sin(a) * 0.05, 1.0]))[:3]), 0.05,
                               (0.8, 0.9, 1.0, 0.6 * ayirici_don), kind=2)
        for x in (-1.2, 0.0, 1.2):
            S.add(BOX, T @ TRS((x, 17.2, -0.7), s=(0.9, 0.7, 1.2)), CELIK.but(pat="kafes", scale=10.0))
        # kuru buhar (ust bolum): yumusak beyaz, kucuk; cikis nozuluna dogru
        if kaynama > 0:
            rng = np.random.default_rng(7)
            for i in range(60):
                x, z = rng.uniform(-1.6, 1.6), rng.uniform(-1.4, -0.05)
                y = 17.8 + ((rng.uniform(0, 1.4) + t * 0.5) % 1.4)
                S.particle(tuple((T @ np.array([x * (1 - (y - 17.8) / 2.0), y, z, 1.0]))[:3]), 0.18, (0.92, 0.95, 1.0, 0.1 * kaynama), kind=1)


def clamp_(x):
    return max(0.0, min(1.0, x))


# ----------------------------------------------------------------- reaktor sogutma pompasi
PMP_CASE = [(0.0, -0.9), (0.55, -0.88), (0.95, -0.7), (1.15, -0.35), (1.2, 0.0), (1.12, 0.4), (0.9, 0.7), (0.55, 0.85), (0.4, 0.95)]


def pompa(S, T, t=0.0, hiz=1.0, kesit=0.0, conta_hl=0.0, motor_mat=MOTOR_BOYA):
    """T: salyangoz merkezi. Ustte motor ayagi, conta paketi, motor ve volan kapagi (toplam ~6,5 m)."""
    if kesit > 0:
        S.add(mesh("pmp_kab_k", lambda: m_kabuk(PMP_CASE, 0.12, math.pi, 2 * math.pi, 40)), T, CELIK)
        # cark: 6 egri kanat + gobek, doner
        R = ry(-t * 9.0 * hiz)
        S.add(CYL, T @ TRS((0, 0.1, 0), R, (0.35, 0.3, 0.35)), CELIK_IC)
        for k in range(7):
            a = k * 2 * math.pi / 7
            S.add(BOX, T @ TRS((0, 0.0, 0), R @ ry(a)) @ TRS((0.55, 0.0, 0), ry(0.5), (0.55, 0.42, 0.05)), CELIK_IC)
        S.add(CYL, T @ TRS((0, -0.35, 0), R, (0.9, 0.04, 0.9)), CELIK_IC)
    else:
        S.add(mesh("pmp_kab", lambda: m_lathe(PMP_CASE, 48)), T, CELIK)
    # emis (alttan) ve basma (yandan) agizlari
    S.add(CYL, T @ TRS((0, -1.25, 0), s=(0.5, 0.7, 0.5)), CELIK)
    S.add(CYL, T @ TRS((1.35, 0.0, 0), rz(math.pi / 2), (0.46, 0.9, 0.46)), CELIK)
    # mil ve conta paketi (ust ust halkalar), motor ayagi (4 kolon)
    S.add(CYL, T @ TRS((0, 1.6, 0), R if kesit > 0 else None, (0.12, 1.6, 0.12)), CELIK_IC)
    cm = CELIK if conta_hl <= 0 else CELIK.but(emi=(0.6 * conta_hl, 0.45 * conta_hl, 0.1 * conta_hl))
    for k in range(3):
        S.add(CYL, T @ TRS((0, 1.15 + k * 0.22, 0), s=(0.42, 0.16, 0.42)), cm)
    for a in (0.785, 2.356, 3.927, 5.498):
        S.add(BOX, T @ TRS((math.cos(a) * 0.85, 1.75, math.sin(a) * 0.85), ry(-a), (0.14, 1.5, 0.45)), motor_mat)
    S.add(CYL, T @ TRS((0, 2.55, 0), s=(1.05, 0.15, 1.05)), motor_mat)
    # motor: govde + sogutma kanatciklari, volan kapagi, tepe
    S.add(CYL, T @ TRS((0, 3.85, 0), s=(1.0, 2.5, 1.0)), motor_mat)
    for k in range(16):
        a = k * 2 * math.pi / 16
        S.add(BOX, T @ TRS((math.cos(a) * 1.03, 3.85, math.sin(a) * 1.03), ry(-a), (0.08, 2.2, 0.06)), motor_mat.but(rough=0.65))
    for a in (0.3, 3.4):                                     # hava sogutucular (yan kutular)
        S.add(BOX, T @ TRS((math.cos(a) * 1.25, 3.7, math.sin(a) * 1.25), ry(-a), (0.5, 1.6, 0.9)), motor_mat.but(rough=0.7))
    S.add(CYL, T @ TRS((0, 5.35, 0), s=(1.12, 0.5, 1.12)), motor_mat.but(col=tuple(c * 0.85 for c in motor_mat.col)))
    S.add(SPH, T @ TRS((0, 5.6, 0), s=(0.9, 0.3, 0.9)), motor_mat)
    S.add(BOX, T @ TRS((0, 6.0, 0), s=(0.5, 0.25, 0.3)), CELIK)


# ----------------------------------------------------------------- basinclandirici
PZR_R = 1.15
PZR_PROF = [(0.0, -1.0), (0.5, -0.92), (0.85, -0.72), (1.07, -0.4), (1.15, 0.0), (1.15, 11.0), (1.07, 11.4), (0.85, 11.72),
            (0.5, 11.92), (0.0, 12.0)]


def basinclandirici(S, T, mat=YALITIM):
    """dis gorunum. T: alt basligin ekvatoru (y=0); govde 11 m."""
    S.add(mesh("pzr_dis", lambda: m_lathe(PZR_PROF, 64)), T, mat)
    for y in (2.5, 5.0, 7.5, 10.0):
        S.add(CYL, T @ TRS((0, y, 0), s=(1.18, 0.06, 1.18)), mat.but(col=tuple(c * 0.88 for c in mat.col)))
    S.add(("pzr_etek", lambda: m_lathe([(1.0, -3.0), (1.0, -0.6)], 48)), T, CELIK)          # destek etegi
    S.add(CYL, T @ TRS((0, -1.3, 0), s=(0.2, 0.6, 0.2)), CELIK)                             # dalgalanma nozulu
    for a in (0.0, 2.1, 4.2):                                                               # tepe nozullari
        S.add(CYL, T @ TRS((math.cos(a) * 0.55, 12.0, math.sin(a) * 0.55), s=(0.12, 0.4, 0.12)), CELIK)


def basinclandirici_kesit(S, T, t=0.0, seviye=0.55, puskurtme=0.0, isitici=0.0, kaynama=0.0, sikisma=0.0):
    """yari acik basinclandirici: altta su (seviye 0..1 govde), ustte buhar; isiticilar; tepede puskurtme."""
    a0, a1 = math.pi, 2 * math.pi
    S.add(mesh("pzr_kabuk", lambda: m_kabuk(PZR_PROF, 0.13, a0, a1, 48)), T, YALITIM)
    H = 11.0
    yl = -0.6 + seviye * (H + 0.6)
    # su: arka yarim silindir (yari saydam) + duz yuzey
    S.add(("pzr_su_g", lambda: yakit.m_arc_tube(1.0, 0.0, 0, math.pi, 40)), T @ TRS((0, (yl - 0.6) / 2, 0), ry(math.pi), (1, yl + 0.6, 1)),
          Mat(srgb((40, 96, 126)), 0.3, 0.0, alpha=0.42))
    S.add(mesh("pzr_su_y", lambda: m_kabuk([(1.0, -0.01), (1.0, 0.01)], 1.0, a0, a1, 40)), T @ TRS((0, yl, 0)),
          Mat(srgb((70, 130, 160)), 0.25, 0.0, pat="su", scale=1.5, alpha=0.7))
    # isiticilar: alttan giren dikey cubuklar (arka yari)
    for k in range(13):
        x = -0.9 + k * 0.15
        for z in (-0.15, -0.5, -0.8):
            if x * x + z * z > 0.95 ** 2:
                continue
            m = CELIK_IC if isitici <= 0 else CELIK_IC.but(emi=(2.2 * isitici, 0.7 * isitici, 0.12 * isitici))
            S.add(CYL_LO, T @ TRS((x, 0.6, z), s=(0.025, 3.2, 0.025)), m)
    if isitici > 0:
        S.light(tuple((T @ np.array([0, 0.8, -0.3, 1.0]))[:3]), 2.2, (1.0, 0.45, 0.15), 1.6 * isitici)
    # kabarciklar (isitici ya da kaynama)
    kb = max(isitici, kaynama)
    if kb > 0:
        rng = np.random.default_rng(12)
        for i in range(90):
            x, z = rng.uniform(-0.9, 0.9), rng.uniform(-0.9, -0.05)
            if x * x + z * z > 0.92 ** 2:
                continue
            y = -0.2 + ((rng.uniform(0, 8) + t * 1.4 * rng.uniform(0.7, 1.3)) % max(0.5, yl + 0.2))
            S.particle(tuple((T @ np.array([x, y, z, 1.0]))[:3]), 0.03 + 0.02 * rng.uniform(), (0.9, 0.95, 1.0, 0.6 * kb), kind=2)
    # buhar bolumu: yumusak beyaz, sikisinca daha yogun
    rng = np.random.default_rng(4)
    for i in range(40):
        x, z = rng.uniform(-0.9, 0.9), rng.uniform(-0.9, -0.05)
        y = yl + 0.3 + rng.uniform(0, max(0.3, H - yl - 0.3))
        S.particle(tuple((T @ np.array([x, y, z, 1.0]))[:3]), 0.35, (0.9, 0.93, 0.98, 0.05 + 0.08 * sikisma), kind=1)
    # puskurtme agzi ve damlalar (koni)
    S.add(CYL, T @ TRS((0, 11.3, -0.2), s=(0.1, 0.8, 0.1)), CELIK)
    if puskurtme > 0:
        rng = np.random.default_rng(9)
        for i in range(160):
            a = rng.uniform(0, 2 * math.pi)
            k = (rng.uniform() + t * 1.6) % 1.0
            r = 0.05 + k * 0.85 * rng.uniform(0.5, 1.0)
            y = 10.8 - k * (10.8 - yl) * 0.75
            p = (math.cos(a) * r, y, -0.2 + math.sin(a) * r * 0.8)
            if p[2] > 0.05:
                continue
            S.particle(tuple((T @ np.array([*p, 1.0]))[:3]), 0.025, (0.6, 0.85, 1.0, 0.8 * puskurtme), kind=2)


def tahliye_tanki(S, T):
    """yatay silindir tank (su + azot), ayaklar. T: merkez."""
    S.add(("pzr_tank", lambda: m_lathe([(0.0, -3.4), (0.7, -3.25), (1.2, -2.8), (1.3, -2.4), (1.3, 2.4), (1.2, 2.8), (0.7, 3.25), (0.0, 3.4)], 48)),
          T @ TRS((0, 0, 0), rz(math.pi / 2)), YALITIM)
    for x in (-1.8, 1.8):
        S.add(BOX, T @ TRS((x, -1.1, 0), s=(0.3, 0.9, 2.0)), CELIK)


# ----------------------------------------------------------------- dort dongulu yerlesim
DONGU_A = [math.pi / 4 + k * math.pi / 2 for k in range(4)]
SG_D = 11.5
SG_Y = 9.2
PMP_D = 8.6
PMP_DA = 0.55
PMP_Y = 6.2
NOZ_Y = 7.6
PZR_A = DONGU_A[0] + math.pi / 4
PZR_P = (math.cos(PZR_A) * 9.5, 6.4, math.sin(PZR_A) * 9.5)
ZEMIN_Y = 2.7                                        # koruma kabi ici ana kat (capraz bacak dibi 2,8)
TANK_P = np.array([math.cos(PZR_A + 0.35) * 14.5, ZEMIN_Y + 1.55, math.sin(PZR_A + 0.35) * 14.5])


def tahliye_yolu():
    """basinclandirici tepesinden tahliye tankina boru noktalari."""
    top = np.array(PZR_P) + np.array([0, 12.3, 0])
    return [top, top + np.array([0, 1.6, 0]), np.array([TANK_P[0], top[1] + 1.6, TANK_P[2]]), TANK_P + np.array([0, 1.2, 0])]


def _r(a, d, y):
    return np.array([math.cos(a) * d, y, math.sin(a) * d])


def sicak_bacak(k):
    a = DONGU_A[k]
    return [_r(a, 3.0, NOZ_Y), _r(a, SG_D - 1.6, NOZ_Y), _r(a, SG_D - 0.6, SG_Y - 1.6)]


def soguk_bacak(k):
    """buhar ureteci cikisi -> asagi (gecis bacagi) -> pompa emisi; pompa basmasi -> kaba giris nozulu."""
    a = DONGU_A[k]
    ap = a + PMP_DA
    c = _r(a, SG_D, SG_Y)
    out = _r(a, SG_D + 0.6, SG_Y - 1.6)
    low = _r(a + PMP_DA * 0.5, SG_D + 0.3, 3.2)
    psuc = _r(ap, PMP_D, PMP_Y - 1.6)
    gecis = [out, _r(a, SG_D + 1.0, 4.6), low, _r(ap, PMP_D, 3.2), psuc]
    pdis = _r(ap, PMP_D, PMP_Y) + norm(_r(ap - 0.5, 1.0, 0) - _r(ap, 1.0, 0)) * 0.0
    tang = norm(np.array([-math.sin(ap), 0, math.cos(ap)]))
    d0 = _r(ap, PMP_D, PMP_Y) - tang * 1.8
    basma = [_r(ap, PMP_D, PMP_Y) - tang * 1.3, d0, _r(a + 0.34, 3.0, NOZ_Y + 0.0)]
    return gecis, basma


def dongu(S, k, t=0.0, sg=True, pmp=True, hl=None, sicak_col=None):
    """bir dongu: buhar ureteci, pompa, sicak bacak, gecis bacagi, soguk bacak."""
    a = DONGU_A[k]
    hlm = lambda m, key: m if (hl is None or hl.get(key, 0) <= 0) else m.but(emi=(0.5 * hl[key], 0.36 * hl[key], 0.08 * hl[key]))
    if sg:
        buhar_ureteci(S, TRS(tuple(_r(a, SG_D, SG_Y)), ry(-a)), mat=hlm(YALITIM, "sg"))
    if pmp:
        ap = a + PMP_DA
        tang = np.array([-math.sin(ap), 0, math.cos(ap)])
        R = ry(-math.atan2(-tang[2], -tang[0]))
        pompa(S, TRS(tuple(_r(ap, PMP_D, PMP_Y)), R), t=t, motor_mat=hlm(MOTOR_BOYA, "pmp"))
    hp = boru(S, "sicak_%d" % k, sicak_bacak(k), 0.42, hlm(YALITIM, "boru"))
    gecis, basma = soguk_bacak(k)
    boru(S, "gecis_%d" % k, gecis, 0.4, hlm(YALITIM, "boru"), rr=1.2)
    boru(S, "soguk_%d" % k, basma, 0.36, hlm(YALITIM, "boru"), rr=1.2)
    S.add(CYL, align(_r(a + 0.34, 2.4, NOZ_Y), _r(a + 0.34, 3.1, NOZ_Y), 0.5), CELIK)     # giris nozulu (kaba)
    return hp


def birincil_devre(S, t=0.0, hl=None, pzr=True, kap=True, kab_cut=0.0):
    if kap:
        yakit.vessel(S, np.eye(4), cut=kab_cut, head=True)
    for k in range(4):
        dongu(S, k, t=t, hl=hl)
    if pzr:
        hm = YALITIM if (hl is None or hl.get("pzr", 0) <= 0) else YALITIM.but(emi=(0.5 * hl["pzr"], 0.36 * hl["pzr"], 0.08 * hl["pzr"]))
        basinclandirici(S, TRS(PZR_P), mat=hm)
        hp = sicak_bacak(0)
        mid = hp[0] * 0.45 + hp[1] * 0.55
        boru(S, "dalga", [np.array(PZR_P) + np.array([0, -1.6, 0]), np.array([PZR_P[0], 4.8, PZR_P[2]]),
                          np.array([mid[0], 4.8, mid[2]]), mid - np.array([0, 0.4, 0])], 0.16, CELIK, rr=0.6)
        top = np.array(PZR_P) + np.array([0, 12.3, 0])
        tank_p = TANK_P
        boru(S, "tahliye", tahliye_yolu(), 0.1, CELIK, rr=0.5, flans=False)
        tahliye_tanki(S, TRS(tuple(tank_p), ry(-(PZR_A + 0.35))))
        vana(S, TRS(tuple(top + np.array([0, 1.0, 0]) + norm(tank_p - top) * np.array([1, 0, 1]) * 1.2)), s=1.1, aktuator=True)
        for j in range(2):
            vana(S, TRS(tuple(top + np.array([0.4 * (j * 2 - 1), 0.6, 0.0]))), s=0.9, teker=False, aktuator=False)
        g, b = soguk_bacak(1)
        boru(S, "puskurtme", [b[1] + np.array([0, 0.4, 0]), np.array([b[1][0], 21.0, b[1][2]]),
                              np.array([PZR_P[0], 21.0, PZR_P[2]]), top + np.array([0, -0.1, 0])], 0.07, CELIK, rr=0.5, flans=False)


def kaideler(S, y=ZEMIN_Y):
    """buhar ureteci ayaklari, pompa destek kolonlari ve basinclandirici etegi altina beton kaideler (kata oturur)."""
    for k in range(4):
        a = DONGU_A[k]
        c = _r(a, SG_D, SG_Y)
        for b in (0.0, math.pi / 2, math.pi, 1.5 * math.pi):
            p = c + np.array([math.cos(b - a) * 1.1, 0, math.sin(b - a) * 1.1])
            yy = SG_Y - 6.0
            S.add(BOX, TRS((p[0], (y + yy) / 2 + 0.05, p[2]), s=(0.7, yy - y + 0.1, 0.7)), BETON_KOYU)
        ap = a + PMP_DA
        q = _r(ap, PMP_D, PMP_Y)
        for b in (0.5, 2.6, 4.7):
            S.add(CYL_LO, TRS((q[0] + math.cos(b) * 0.95, (y + PMP_Y - 0.7) / 2, q[2] + math.sin(b) * 0.95),
                              s=(0.12, PMP_Y - 0.7 - y, 0.12)), CELIK)
    S.add(CYL, TRS((PZR_P[0], (y + PZR_P[1] - 3.0) / 2, PZR_P[2]), s=(1.2, PZR_P[1] - 3.0 - y + 0.05, 1.2)), BETON_KOYU)


def kabin_ici_zemin(S, r_ic=5.4, r_dis=19.5, y=ZEMIN_Y, duvar=True):
    """koruma kabi ici: operasyon katı (beton, kap boslugu acik), ic duvar."""
    S.add(mesh("zemin_halka", lambda: m_lathe([(r_ic, 0.0), (r_dis, 0.0)], 96, smooth=False)), TRS((0, y, 0)), BETON)
    S.add(mesh("zemin_halka_alt", lambda: m_lathe([(r_dis, -0.8), (r_ic, -0.8)], 96, smooth=False)), TRS((0, y, 0)), BETON_KOYU)
    S.add(mesh("bosluk_duvar", lambda: m_lathe([(r_ic, -0.8), (r_ic, 0.0)], 96)), TRS((0, y, 0)), BETON_KOYU)
    if duvar:
        S.add(mesh("kabin_duvar", lambda: m_lathe([(r_dis + 1.5, 0.0), (r_dis + 1.5, 40.0)], 120)), TRS((0, y - 6, 0)), BETON.but(col=srgb((136, 134, 128))))
        S.add(mesh("kabin_alt", lambda: m_lathe([(0.0, 0.0), (r_dis + 1.6, 0.0)], 96, smooth=False)), TRS((0, -3.0, 0)), BETON_KOYU)
        for k in range(24):                                          # duvar kirisleri / lamba bantlari
            a = k * 2 * math.pi / 24
            S.add(BOX, TRS((math.cos(a) * (r_dis + 1.2), y + 18.0, math.sin(a) * (r_dis + 1.2)), ry(-a), (0.5, 36.0, 0.7)), BETON_KOYU)
        # polar vinc rayi (halka kiris)
        S.add(("vinc_ray", lambda: m_torus(1.0, 0.02, 120, 6)), TRS((0, y + 26.0, 0), s=(r_dis + 0.8, 30.0, r_dis + 0.8)), SARI_BOYA)
