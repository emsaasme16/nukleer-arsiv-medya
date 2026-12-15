"""PWR ikincil devre: turbin salonu (Bolum 6, 2026-12-15). Olculer metre, y yukari; mil ekseni x yonunde, y=0.
Tarif: NRC Reactor Concepts Manual bolum 4 s. 4-20 (ana buhar sistemi buhar ureteci cikisinda baslar ->
yuksek basinc turbini -> nem ayirici/yeniden isiticilar (MSR) -> alcak basinc turbinleri -> vakumdaki ana
yogusturucu; toplama haznesi (hotwell), yogusum pompalari, temizleme, alcak/yuksek basinc besleme suyu isiticilari
(turbinden alinan buharla), ana besleme pompalari) ve bolum 1 (jenerator: rotor = miknatis, stator = tel bobin;
yogusturucuda binlerce metal tup; dolasim suyu; cebri cekisli kule tepesinde fanlar; kum saati bicimli dogal
cekisli kule). Kaynakta olcu olmayan her sey tipik, sade oranlarla. Genis yuzeyler MAT (PARLAMA YOK)."""
import math
import numpy as np
from gercekci import *

_M = {}


def mesh(key, fn):
    if key not in _M:
        _M[key] = (key, fn)
    return _M[key]


# ----------------------------------------------------------------- malzemeler
GOVDE = Mat(srgb((92, 118, 104)), 0.62, 0.25, pat="boya", scale=0.6)          # turbin dis govdesi (koyu yesil boya)
GOVDE_IC = Mat(srgb((140, 142, 146)), 0.55, 0.85, pat="fircali", scale=1.0)
KESIT = Mat(srgb((176, 124, 80)), 0.7, 0.2)
ROTOR = Mat(srgb((168, 170, 174)), 0.38, 1.0, pat="fircali", scale=2.0)
KANAT = Mat(srgb((196, 196, 192)), 0.32, 1.0, pat="fircali", scale=4.0)
JEN_BOYA = Mat(srgb((54, 84, 128)), 0.58, 0.25, pat="boya", scale=0.6)
BAKIR = Mat(srgb((196, 112, 62)), 0.38, 1.0, pat="fircali", scale=3.0)
KUTUP_K = Mat(srgb((150, 52, 46)), 0.5, 0.6)
KUTUP_M = Mat(srgb((52, 78, 150)), 0.5, 0.6)
CELIK = Mat(srgb((128, 130, 134)), 0.55, 0.9, pat="fircali", scale=0.8)
YALITIM = Mat(srgb((176, 178, 180)), 0.72, 0.25, pat="boya", scale=0.8)
SARI = Mat(srgb((206, 166, 40)), 0.6, 0.2, pat="boya", scale=1.5)
KIRMIZI = Mat(srgb((150, 44, 34)), 0.6, 0.2, pat="boya")
BETON = Mat(srgb((132, 130, 124)), 0.95, 0.0, pat="beton", scale=0.35)
ZEMIN = Mat(srgb((96, 98, 96)), 0.92, 0.0, pat="beton", scale=0.5)
IZGARA = Mat(srgb((120, 122, 124)), 0.72, 0.6, pat="kafes", scale=4.0)
DUVAR = Mat(srgb((150, 158, 168)), 0.7, 0.15, pat="boya", scale=0.5)
TUP = Mat(srgb((176, 150, 120)), 0.45, 1.0, pat="fircali", scale=3.0)         # yogusturucu tupleri (bakir-nikel/titan)
MOTOR = Mat(srgb((70, 96, 120)), 0.55, 0.25, pat="boya", scale=1.0)
SU = Mat(srgb((40, 70, 92)), 0.55, 0.0, pat="su", scale=0.6)                   # mat su (parlama yok)

AX = rz(-math.pi / 2)            # lathe y ekseni -> x ekseni


def _xf(tris, M):
    """mesh ucgenlerini M (4x4) ile donustur."""
    t = np.asarray(tris, np.float32).copy()
    R = M[:3, :3]
    t[:, :3] = (t[:, :3] @ R.T + M[:3, 3]).astype(np.float32)
    n = t[:, 3:6] @ np.linalg.inv(R)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    t[:, 3:6] = n.astype(np.float32)
    return t


def m_kanat_dizisi(r0, r1, n, chord, twist=0.5, th=0.035):
    """bir kanat dizisi: n kanat, kok r0, uc r1; y ekseni etrafinda (sonra x'e cevrilir). kanatlar egik (buhar iter)."""
    box = m_box()
    out = []
    L = r1 - r0
    for k in range(n):
        a = 2 * math.pi * k / n
        # kanat: yaricap boyunca (x yerel), y ekseni boyunca kalinlik yonu egik
        M = TRS((0, 0, 0), ry(a)) @ TRS(((r0 + r1) / 2, 0, 0), rx(twist), (L, chord, th))
        out.append(_xf(box, M))
    return np.concatenate(out)


def m_disk(r, w):
    return m_lathe([(0.0, -w / 2), (r, -w / 2), (r, w / 2), (0.0, w / 2)], 48, smooth=False)


# ----------------------------------------------------------------- turbinler
HP_X = (-34.0, -24.0)
LP_X = [(-16.0, -4.0), (0.0, 12.0), (16.0, 28.0)]
JEN_X = (33.0, 45.0)
UYARICI_X = (46.5, 50.0)


def rotor_ve_kanatlar(S, x0, x1, rmin, rmax, n_dizi, aci, akis=0.0, cift=True, key="hp"):
    """mil + kanat dizileri. cift akisli: buhar ortadan girer iki yana gider (kanat boyu disari dogru artar)."""
    L = x1 - x0
    S.add(CYL, TRS(((x0 + x1) / 2, 0, 0), AX, (0.42, L + 1.6, 0.42)), ROTOR)
    cx = (x0 + x1) / 2
    for side in ((-1, 1) if cift else (1,)):
        for i in range(n_dizi):
            f = (i + 0.5) / n_dizi
            x = cx + side * (0.6 + f * (L / 2 - 0.8)) if cift else x0 + 0.5 + f * (L - 1.0)
            r1 = rmin + (rmax - rmin) * f ** 1.4
            nb = int(36 + 30 * (1 - f))
            kk = "%s_%d_%d" % (key, i, side)
            S.add(mesh("disk_" + kk, lambda rr=rmin * 0.8: m_disk(rr, 0.22)), TRS((x, 0, 0), AX), ROTOR)
            S.add(mesh("kd_" + kk, lambda a=rmin * 0.78, b=r1, n=nb, c=0.16 + 0.12 * f: m_kanat_dizisi(a, b, n, c, 0.6 * side)),
                  TRS((x, 0, 0), AX @ ry(aci * side + i * 0.13)), KANAT)


def hp_turbin(S, t=0.0, hiz=1.0, kesit=0.0, gov=GOVDE):
    """yuksek basinc turbini (cift akisli, kisa kanatli). kesit>0: ust yari govde kalkar (kameraya bakan +z yari)."""
    x0, x1 = HP_X
    aci = t * hiz * 3.0
    rotor_ve_kanatlar(S, x0, x1, 0.75, 1.25, 6, aci, key="hp")
    prof = [(1.3, 0.0), (2.0, 0.8), (2.25, 3.0), (2.25, 7.0), (2.0, 9.2), (1.3, 10.0)]
    a0, a1 = (math.pi * kesit, 2 * math.pi) if kesit > 0 else (0.0, 2 * math.pi)
    k = "hpg_%.2f" % kesit
    S.add(mesh(k, lambda: _kabuk_x(prof, 0.18, a0, a1)), TRS((x0, 0, 0)), gov)
    # yatay ayrim flansi
    for sz in (-1, 1):
        S.add(BOX, TRS(((x0 + x1) / 2, 0, sz * 2.3), s=(x1 - x0 - 0.4, 0.22, 0.32)), CELIK)
    # buhar giris borulari (ust)
    if kesit < 0.5:
        for dx in (-1.2, 1.2):
            S.add(CYL, TRS(((x0 + x1) / 2 + dx, 2.9, 0), s=(0.45, 1.6, 0.45)), CELIK)


def _kabuk_x(prof, th, a0, a1):
    """x ekseni boyunca donel kabuk: prof [(r, x)] -> lathe(y) -> x'e cevrilmis ucgenler; acisal aralik a0..a1
    (aci 0 = +y yonu degil; donusumden sonra kesit +z yarisini acar)."""
    import birincil as B
    tr = B.m_kabuk([(r, y) for r, y in prof], th, a0, a1, 64)
    return _xf(tr, TRS((0, 0, 0), AX @ ry(-math.pi / 2)))


def lp_turbin(S, i, t=0.0, hiz=1.0, kesit=0.0, gov=GOVDE):
    """alcak basinc turbini: cift akisli, uzun kanatli; dis govde dikdortgen kaput (sade), kesitte ic gorunur."""
    x0, x1 = LP_X[i]
    aci = t * hiz * 3.0 + i * 0.4
    rotor_ve_kanatlar(S, x0, x1, 0.9, 2.8, 5, aci, key="lp")
    cx, L = (x0 + x1) / 2, x1 - x0
    # ic govde (donel)
    prof = [(1.0, 0.0), (3.1, 0.6), (3.2, 5.4), (2.0, 6.0), (3.2, 6.6), (3.1, 11.4), (1.0, 12.0)]
    a0, a1 = (math.pi * kesit, 2 * math.pi) if kesit > 0 else (0.0, 2 * math.pi)
    S.add(mesh("lpi_%.2f" % kesit, lambda: _kabuk_x(prof, 0.12, a0, a1)), TRS((x0, 0, 0)), GOVDE_IC)
    # dis kaput: arka ve ust yari (kesitte on yuz ve ust acik)
    W, H = 9.6, 4.4
    S.add(BOX, TRS((cx, -H / 2 if kesit >= 0.5 else 0.0, -W / 2), s=(L + 0.6, H if kesit >= 0.5 else 2 * H, 0.25)), gov)
    hy, hh = (-H / 2, H) if kesit >= 0.5 else (0.0, 2 * H)
    S.add(BOX, TRS((x0 - 0.15, hy, 0), s=(0.3, hh, W)), gov)
    S.add(BOX, TRS((x1 + 0.15, hy, 0), s=(0.3, hh, W)), gov)
    if kesit < 0.5:
        S.add(BOX, TRS((cx, 0.0, W / 2), s=(L + 0.6, 2 * H, 0.25)), gov)
        S.add(BOX, TRS((cx, H + 0.12, 0), s=(L + 0.6, 0.25, W)), gov)
    else:
        # kesit kenari (kesit rengi seridi)
        S.add(BOX, TRS((cx, -H + 0.2, W / 2), s=(L + 0.6, 0.4, 0.25)), KESIT)
    # buhar giris (ust ortada, MSR'den gelen capraz borular)
    S.add(CYL, TRS((cx, H + 1.2, 0), s=(0.9, 2.6, 0.9)), CELIK)


def jenerator(S, t=0.0, hiz=1.0, kesit=0.0, elektron=0.0, gov=JEN_BOYA):
    """jenerator: icte donen rotor (iki kutuplu miknatis) + bakir sargili stator; kesit>0 ise ust/on yari acik."""
    x0, x1 = JEN_X
    cx, L = (x0 + x1) / 2, x1 - x0
    aci = t * hiz * 3.0
    Rr = TRS((cx, 0, 0), AX @ ry(aci))
    # rotor govdesi + kutup yuzleri
    S.add(CYL, Rr @ TRS((0, 0, 0), s=(1.05, L - 1.2, 1.05)), ROTOR.but(col=srgb((120, 122, 126)), rough=0.55))
    for k, m in ((0, KUTUP_K), (1, KUTUP_M)):
        a = k * math.pi
        S.add(mesh("kutup", lambda: m_box()), Rr @ TRS((math.cos(a) * 0.98, 0, math.sin(a) * 0.98), ry(-a), (0.32, L - 1.6, 1.3)), m)
    # rotor sargi uclari (bakir halkalar)
    for dx in (-(L / 2 - 0.4), L / 2 - 0.4):
        S.add(("jhalka", lambda: m_torus(1.0, 0.12, 48, 10)), TRS((cx + dx, 0, 0), rz(math.pi / 2), (1.0, 1, 1.0)), BAKIR)
    # stator: cekirdek (kesitli kabuk) + oluklarda bakir cubuklar
    a0, a1 = _aralik(kesit)
    prof = [(2.45, 0.3), (2.45, L - 0.3)]
    S.add(mesh("stc_%.2f" % kesit, lambda: _kabuk_x(prof, 0.72, a0, a1)), TRS((x0, 0, 0)), Mat(srgb((70, 74, 80)), 0.55, 0.7))
    nb = 36
    for k in range(nb):
        a = 2 * math.pi * k / nb
        if kesit > 0 and _acik_mi(a, kesit):
            continue
        y, z = math.cos(a) * 1.62, math.sin(a) * 1.62
        S.add(BOX, TRS((cx, y, z), rx(a), (L - 0.2, 0.16, 0.2)), BAKIR)
    # sargi bas kivrimlari (iki uc)
    for dx in (-(L / 2), L / 2):
        S.add(("jsar", lambda: m_torus(1.0, 0.16, 48, 10)), TRS((cx + dx, 0, 0), rz(math.pi / 2), (1.62, 1, 1.62)), BAKIR)
    # dis govde
    S.add(mesh("jg_%.2f" % kesit, lambda: _kabuk_x([(2.9, 0.0), (3.1, 0.4), (3.1, L - 0.4), (2.9, L)], 0.2, a0, a1)),
          TRS((x0, 0, 0)), gov)
    # uyarici (kucuk)
    ux0, ux1 = UYARICI_X
    S.add(CYL, TRS(((ux0 + ux1) / 2, 0, 0), AX, (1.3, ux1 - ux0, 1.3)), gov)
    # elektron akisi: stator cubuklari boyunca kucuk isik noktalari (x boyunca)
    if elektron > 0:
        for k in range(nb):
            a = 2 * math.pi * k / nb
            if kesit > 0 and _acik_mi(a, kesit):
                continue
            y, z = math.cos(a) * 1.62, math.sin(a) * 1.62
            yon = 1 if (k // 3) % 2 == 0 else -1
            for j in range(5):
                s = ((t * 0.35 * yon + j / 5 + k * 0.13) % 1.0)
                S.particle((x0 + 0.4 + s * (L - 0.8), y * 0.93, z * 0.93), 0.11, (0.45, 0.85, 1.0, 0.9 * elektron), add=True)


def _acik_mi(a, kesit):
    """kesitte acik birakilan cubuklar: _kabuk_x'te aci a -> (y=sin a, z=cos a); cubuklar (y=cos a, z=sin a)."""
    y, z = math.cos(a), math.sin(a)
    if kesit >= 2:
        return z > 0.0
    return y > 0.0 if kesit >= 1 else (y > 0.0 and z > 0.0)


def _aralik(kesit):
    """kabuk aci araligi: 0 tam, 0<k<=1 ust (y>0) acik, 2 on (+z) yari acik."""
    if kesit >= 2:
        return math.pi / 2, 3 * math.pi / 2
    return (math.pi * kesit, 2 * math.pi) if kesit > 0 else (0.0, 2 * math.pi)


# ----------------------------------------------------------------- nem ayirici / yeniden isitici, borular
def msr(S, z, kesit=0.0):
    x0, x1 = -30.0, -6.0
    S.add(("msr", lambda: m_lathe([(0.0, 0.0), (1.2, 0.15), (1.7, 0.8), (1.7, 23.2), (1.2, 23.85), (0.0, 24.0)], 48)),
          TRS((x0, 1.2, z), AX), YALITIM)
    for x in (x0 + 3, x1 - 3):
        S.add(BOX, TRS((x, -0.8, z), s=(0.5, 2.4, 2.0)), CELIK)


def capraz_borular(S):
    """HP -> MSR -> LP buhar borulari (sade)."""
    import birincil as B
    for z in (-6.5, 6.5):
        B.boru(S, "hp_msr_%d" % z, [(-29.0, 2.2, 0.0), (-29.0, 4.2, 0.0), (-29.0, 4.2, z * 0.6), (-29.0, 2.6, z)], 0.5, CELIK)
        for i, (x0, x1) in enumerate(LP_X):
            cx = (x0 + x1) / 2
            B.boru(S, "msr_lp_%d_%d" % (z, i), [(-8.0 + i * 0.0 if i == 0 else cx, 2.8, z), (cx, 7.4, z), (cx, 7.4, 0.0), (cx, 6.6, 0.0)],
                   0.55, CELIK)


ANA_BUHAR = [(-80.0, 4.0, -2.0), (-50.0, 4.0, -2.0), (-38.0, 4.0, -2.0), (-36.0, 3.4, -1.2), (-29.0, 3.4, -1.2), (-29.0, 2.3, 0.0)]


def ana_buhar_hatti(S, x_bas=-80.0):
    import birincil as B
    pts = [(x_bas, 4.0, -2.0)] + ANA_BUHAR[1:]
    for dz, k in ((0.0, "a"), (1.6, "b")):
        B.boru(S, "anabuhar_%s_%d" % (k, int(x_bas)), [(p[0], p[1], p[2] + dz) for p in pts], 0.48, YALITIM)
    # durdurma ve kontrol vanalari
    for dz in (0.0, 1.6):
        B.vana(S, TRS((-44.0, 4.0, -2.0 + dz)), s=2.4, aktuator=True)


# ----------------------------------------------------------------- yogusturucu ve besleme suyu
KOND_Y = (-15.5, -5.0)


def yogusturucu(S, i, t=0.0, kesit=0.0, tup_n=(40, 22), su_seviye=0.18):
    """LP turbinin altinda: kutu gövde, yatay (z yonunde) tup demeti, dipte toplama haznesi (hotwell) suyu.
    kesit>0: on (+z) duvar ve x-yan duvari acik, tupler gorunur."""
    x0, x1 = LP_X[i]
    cx, L = (x0 + x1) / 2, x1 - x0 + 1.0
    y0, y1 = KOND_Y
    H = y1 - y0
    W = 10.0
    cy = (y0 + y1) / 2
    S.add(BOX, TRS((cx, cy, -W / 2), s=(L, H, 0.3)), GOVDE)
    S.add(BOX, TRS((cx, y0 - 0.15, 0), s=(L, 0.3, W)), GOVDE)
    S.add(BOX, TRS((x0 - 0.5, cy, 0), s=(0.3, H, W)), GOVDE)
    if kesit < 0.5:
        S.add(BOX, TRS((cx, cy, W / 2), s=(L, H, 0.3)), GOVDE)
        S.add(BOX, TRS((x1 + 0.5, cy, 0), s=(0.3, H, W)), GOVDE)
    else:
        S.add(BOX, TRS((cx, y0 + 0.15, W / 2), s=(L, 0.3, 0.3)), KESIT)
    # boyun (LP turbin egzozuna baglanti)
    S.add(BOX, TRS((cx, y1 + 0.5, -W / 2 + 0.2), s=(L, 1.0, 0.25)), GOVDE)
    # tup demeti: iki demet (x boyunca iki blok), tupler z yonunde uzanir (su kutulari iki yanda)
    nx, ny = tup_n
    S.add(mesh("tup_demet_%d_%d" % (nx, ny), lambda: _tup_demeti(nx, ny, L - 1.6, W - 1.0)),
          TRS((cx, y0 + 2.4, 0)), TUP)
    # su kutulari (z uclari) - tup plakalari
    S.add(BOX, TRS((cx, y0 + 4.6, -(W / 2 + 0.6)), s=(L - 1.0, 5.6, 1.0)), CELIK)
    # hotwell suyu
    S.add(BOX, TRS((cx, y0 + su_seviye * 2.0, 0), s=(L - 0.4, su_seviye * 4.0, W - 0.4)), SU)


def _tup_demeti(nx, ny, Lx, Lz):
    cyl = m_cyl(10, cap=True)
    out = []
    for i in range(nx):
        for j in range(ny):
            x = -Lx / 2 + Lx * (i + 0.5) / nx
            if abs(x) < Lx * 0.06:
                continue                    # buhar koridoru
            y = j * 0.2 + (0.1 if i % 2 else 0.0)
            out.append(_xf(cyl, TRS((x, y, 0), rx(math.pi / 2), (0.065, Lz, 0.065))))
    return np.concatenate(out)


def pompa_dikey(S, T, h=4.0, mat=MOTOR):
    S.add(CYL, T @ TRS((0, h * 0.25, 0), s=(0.7, h * 0.5, 0.7)), CELIK)
    S.add(CYL, T @ TRS((0, h * 0.7, 0), s=(0.9, h * 0.4, 0.9)), mat)
    S.add(CYL, T @ TRS((0, h * 0.93, 0), s=(0.6, 0.15, 0.6)), mat)


def pompa_yatay(S, T, mat=MOTOR):
    S.add(BOX, T @ TRS((0, 0.4, 0), s=(5.2, 0.8, 1.8)), BETON)
    S.add(("salyangoz", lambda: m_lathe([(0.0, -0.5), (1.0, -0.5), (1.2, 0.0), (1.0, 0.5), (0.0, 0.5)], 32)),
          T @ TRS((-1.4, 1.9, 0), rx(math.pi / 2), (1.0, 1.0, 1.0)), CELIK)
    S.add(CYL, T @ TRS((1.2, 1.7, 0), AX, (0.85, 2.6, 0.85)), mat)


def isitici(S, T, L=9.0, r=0.9, kesit=0.0):
    S.add(("isitici", lambda: m_lathe([(0.0, 0.0), (0.7, 0.1), (0.9, 0.6), (0.9, 8.4), (0.7, 8.9), (0.0, 9.0)], 36)),
          T @ TRS((0, 0, 0), AX, (r / 0.9, L / 9.0, r / 0.9)), YALITIM)
    for x in (1.2, L - 1.2):
        S.add(BOX, T @ TRS((x, -r - 0.5, 0), s=(0.4, 1.0, r * 1.6)), CELIK)


BESLEME = dict(hotwell=(6.0, -15.0, 0.0), yogusum=(4.0, -15.5, 9.0), temiz=(-4.0, -15.5, 11.5),
               lp_isitici=(-14.0, -12.0, 11.0), besleme=(-26.0, -15.5, 9.0), hp_isitici=(-36.0, -12.0, 9.0))


def besleme_ekipmani(S, t=0.0):
    """alt katta: yogusum pompalari, temizleme tanklari, alcak basinc isiticilar, ana besleme pompalari,
    yuksek basinc isiticilar (yerlesim sade, tipik)."""
    for k in range(3):
        pompa_dikey(S, TRS((2.0 + k * 3.0, -15.5, 9.0)), 4.2)
    for k in range(3):
        S.add(("temiz_tank", lambda: m_lathe([(0.0, 0.0), (1.2, 0.2), (1.3, 0.8), (1.3, 4.2), (1.0, 4.8), (0.0, 5.0)], 32)),
              TRS((-6.0 + k * 3.0, -15.5, 12.5)), YALITIM)
    for k in range(2):
        isitici(S, TRS((-20.0, -12.5 + k * 2.4, 11.0)), 10.0, 0.9)
    for k in range(2):
        pompa_yatay(S, TRS((-28.0 + k * 0.0, -15.5, 7.0 + k * 3.4)))
    for k in range(2):
        isitici(S, TRS((-44.0, -12.5 + k * 2.4, 9.0)), 9.0, 1.0)


# ----------------------------------------------------------------- bina
def salon(S, kesit=1.0, isik=1.0, uzunluk=(-60.0, 60.0), vinc_x=0.0):
    """turbin binasi: isletme katı (y=-5.2 ızgara/beton, turbinler kaidede), alt kat zemini y=-15.5,
    arka duvar ve cati kirisleri; on duvar kesitte yok. Tavan vinci (sari)."""
    xa, xb = uzunluk
    L = xb - xa
    cx = (xa + xb) / 2
    S.add(BOX, TRS((cx, -15.6, 0), s=(L, 0.2, 44)), ZEMIN)
    # isletme kati: turbin hizasinda bos (yogusturucu altta gorunsun diye on yari ızgara)
    S.add(BOX, TRS((cx, -5.3, -14.0), s=(L, 0.5, 16.0)), ZEMIN)
    if kesit > 0.5:
        S.add(BOX, TRS((cx, -5.3, 7.2), s=(L, 0.2, 2.4)), IZGARA.but(scale=1.6))
        S.add(BOX, TRS((cx, -4.2, 8.3), s=(L, 0.08, 0.08)), SARI)
        for k in range(int(L // 3)):
            S.add(BOX, TRS((xa + 1.5 + k * 3.0, -4.75, 8.3), s=(0.08, 1.1, 0.08)), SARI)
    else:
        S.add(BOX, TRS((cx, -5.3, 14.0), s=(L, 0.3, 16.0)), ZEMIN)
    # turbin kaideleri (beton masa)
    for x0, x1 in [HP_X] + LP_X + [JEN_X]:
        S.add(BOX, TRS(((x0 + x1) / 2, -3.2, -5.6), s=(x1 - x0 + 2, 3.6, 1.2)), BETON)
    S.add(BOX, TRS((cx, -2.3, 0), s=(L - 30.0, 0.6, 12.0)), BETON.but(col=srgb((122, 120, 114))))
    # arka duvar + kolonlar + cati kirisleri
    S.add(BOX, TRS((cx, 6.0, -22.0), s=(L, 44.0, 0.6)), DUVAR)
    for k in range(int(L // 12) + 1):
        x = xa + k * 12.0
        S.add(BOX, TRS((x, 6.0, -21.4), s=(0.9, 44.0, 0.9)), CELIK)
        S.add(BOX, TRS((x, 26.5, 0), s=(0.6, 1.6, 44.0)), CELIK)
        if kesit < 0.5:
            S.add(BOX, TRS((x, 6.0, 21.4), s=(0.9, 44.0, 0.9)), CELIK)
    if kesit < 0.5:
        S.add(BOX, TRS((cx, 6.0, 22.0), s=(L, 44.0, 0.6)), DUVAR)
    # tavan vinci: iki kiris + araba
    for z in (-19.0, 19.0):
        S.add(BOX, TRS((cx, 21.5, z), s=(L, 1.0, 0.8)), CELIK)
    S.add(BOX, TRS((vinc_x, 22.4, 0), s=(1.6, 1.4, 39.0)), SARI)
    S.add(BOX, TRS((vinc_x + 2.6, 22.4, 0), s=(1.6, 1.4, 39.0)), SARI)
    S.add(BOX, TRS((vinc_x + 1.3, 23.4, -3.0), s=(3.8, 1.2, 3.0)), SARI)
    # tavan lambalari
    for k in range(int(L // 15)):
        x = xa + 7.5 + k * 15.0
        for z in (-10.0, 8.0):
            S.light((x, 20.0, z), 26.0, (0.95, 0.96, 1.0), 0.55 * isik)
        S.light((x, -7.5, 4.0), 16.0, (0.95, 0.96, 1.0), 0.6 * isik)


def turbin_salonu(S, t=0.0, hiz=1.0, kesit=1.0, hp_kesit=1.0, lp_kesit=1.0, jen_kesit=0.0, kond_kesit=1.0, elektron=0.0,
                  bina=True, alt=True, isik=1.0):
    if bina:
        salon(S, kesit=kesit, isik=isik)
    ana_buhar_hatti(S, -60.0)
    hp_turbin(S, t, hiz, hp_kesit)
    for z in (-7.5, 7.5):
        msr(S, z)
    capraz_borular(S)
    for i in range(3):
        lp_turbin(S, i, t, hiz, lp_kesit)
    jenerator(S, t, hiz, jen_kesit, elektron)
    if alt:
        for i in range(3):
            yogusturucu(S, i, t, kond_kesit)
        besleme_ekipmani(S, t)


# ----------------------------------------------------------------- akis yollari (parcaciklar icin)
def yol_buhar_hp():
    return np.array(ANA_BUHAR, float)


def yol_msr(z):
    return np.array([(-29.0, 2.2, 0.0), (-29.0, 4.2, 0.0), (-29.0, 4.2, z * 0.6), (-28.0, 2.6, z), (-8.0, 2.6, z)], float)


def yol_lp(i, z):
    x0, x1 = LP_X[i]
    cx = (x0 + x1) / 2
    return np.array([(-8.0, 2.8, z), (cx, 7.4, z), (cx, 7.4, 0.0), (cx, 3.0, 0.0), (cx + (x1 - cx) * 0.8, 0.0, 1.0),
                     (cx + (x1 - cx) * 0.8, -4.5, 3.0), (cx, -9.0, 3.0)], float)


def yol_noktasi(pts, s):
    pts = np.asarray(pts, float)
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    c = np.concatenate([[0], np.cumsum(d)])
    u = s * c[-1]
    k = max(0, min(len(d) - 1, int(np.searchsorted(c, u) - 1)))
    f = (u - c[k]) / max(d[k], 1e-9)
    return pts[k] * (1 - f) + pts[k + 1] * f


# ----------------------------------------------------------------- cebri cekisli kule (fanli)
def cebri_kule(S, T, n=8, t=0.0, buhar=1.0):
    """alcak, uzun dikdortgen kule; her hucrenin tepesinde fan bacasi ve donen fan."""
    Lc = 12.0
    L = n * Lc
    S.add(BOX, T @ TRS((0, 7.0, 0), s=(L, 14.0, 18.0)), BETON)
    # kenarlarda panjur (hava girisi) seridi
    for sz in (-1, 1):
        S.add(BOX, T @ TRS((0, 3.5, sz * 9.05), s=(L - 1.0, 5.0, 0.2)), Mat(srgb((70, 74, 78)), 0.85, 0.2, pat="kafes", scale=6.0))
    S.add(BOX, T @ TRS((0, 14.3, 0), s=(L + 0.6, 0.6, 18.6)), BETON.but(col=srgb((116, 114, 108))))
    for k in range(n):
        x = -L / 2 + Lc * (k + 0.5)
        S.add(("fan_baca", lambda: m_lathe([(4.4, 0.0), (4.6, 1.2), (5.0, 4.2), (5.2, 4.4)], 48)), T @ TRS((x, 14.5, 0)), BETON)
        aci = t * 4.0 + k
        S.add(CYL, T @ TRS((x, 16.0, 0), s=(0.5, 0.6, 0.5)), CELIK)
        S.add(mesh("fan_kanat", lambda: m_kanat_dizisi(0.4, 4.3, 8, 0.9, 0.35, 0.08)), T @ TRS((x, 16.1, 0), ry(aci)), CELIK)
        if buhar > 0:
            rng = np.random.default_rng(k + 3)
            for j in range(10):
                ph = (j / 10 + t * 0.09 + rng.uniform(0, 0.1)) % 1.0
                p = T @ np.array([x + ph * 9.0, 19.0 + ph * 24.0, rng.uniform(-1.5, 1.5) + ph * 3.0, 1.0])
                a = 0.32 * buhar * (1 - ph) ** 1.4 * min(1.0, ph * 6)
                S.particle(tuple(p[:3]), 4.0 + ph * 9.0, (0.93, 0.94, 0.96, a), kind=1, seed=k * 1.3 + j, rot=j)


# ----------------------------------------------------------------- dogal cekisli kule kesiti
def kule_kesit(S, T, h=150.0, t=0.0, su=1.0, hava=1.0, bulut=1.0, mat=None):
    """kum saati kule: kameraya bakan (+z) yarisi kesik; icte dolgu katmani, puskurtme, dusen su damlalari,
    yukselen ilik hava; tepede beyaz bulut."""
    import santral
    import birincil as B
    mat = mat or santral.BETON
    rb, rt, rtop = 0.42 * h * 0.62, 0.26 * h * 0.62, 0.29 * h * 0.62
    hs, yt = h - 10.0, (h - 10.0) * 0.78
    prof = [(santral.hyper_r(y, rb, rt, rtop, hs, yt), y) for y in np.linspace(0, hs, 60)]
    S.add(mesh("kule_kesit_%d" % int(h), lambda: B.m_kabuk(prof, 0.9, math.pi, 2 * math.pi, 160)), T @ TRS((0, 10.0, 0)), mat)
    # kolonlar (yalniz arka yari)
    for i in range(24):
        a = math.pi + math.pi * (i + 0.5) / 24
        p0 = np.array([math.cos(a) * rb, 0, math.sin(a) * rb])
        S.add(CYL_LO, T @ align(p0, p0 * 0.98 + np.array([0, 10.3, 0]), 0.45), mat)
    # havuz + dolgu (yarim)
    S.add(("havuz_su_y", lambda: m_lathe([(0.0, 0.0), (rb + 2, 0.0)], 72)), T @ TRS((0, 0.5, 0)), SU)
    S.add(mesh("dolgu", lambda: B.m_kabuk([(rb * 0.97, 10.0), (rb * 0.97, 14.0)], rb * 0.97 - 0.1, math.pi, 2 * math.pi, 96)),
          T, Mat(srgb((120, 118, 112)), 0.95, 0.0, pat="kafes", scale=2.0))
    # puskurtme borulari
    for k in range(9):
        z = -rb * 0.85 + k * rb * 0.105
        w = math.sqrt(max(0.0, (rb * 0.95) ** 2 - z * z))
        if z > 0.5:
            continue
        S.add(CYL_LO, T @ align((-w, 15.2, z), (w, 15.2, z), 0.25), CELIK)
    rng = np.random.default_rng(5)
    if su > 0:
        for k in range(420):
            r = rng.uniform(0, rb * 0.92) ** 0.5 * (rb * 0.92) ** 0.5
            a = rng.uniform(math.pi, 2 * math.pi)
            ph = (k / 420 * 7.0 + t * 0.9) % 1.0
            y = 15.0 - ph * 14.5
            if y < 14.0 and y > 10.0:
                continue
            p = T @ np.array([math.cos(a) * r, y, math.sin(a) * r, 1.0])
            S.particle(tuple(p[:3]), 0.9, (0.55, 0.75, 0.95, 0.8 * su), kind=0, seed=k, add=True)
    if hava > 0:
        for k in range(110):
            a = rng.uniform(math.pi, 2 * math.pi)
            ph = (k / 110 + t * 0.05) % 1.0
            y = 16.0 + ph * (hs - 6.0)
            rr = santral.hyper_r(y - 10.0, rb, rt, rtop, hs, yt) * rng.uniform(0.15, 0.8)
            p = T @ np.array([math.cos(a) * rr, y, math.sin(a) * rr, 1.0])
            S.particle(tuple(p[:3]), 5.0 + 3.0 * ph, (1.0, 0.75, 0.5, 0.22 * hava * min(1, ph * 5) * (1 - ph)), kind=1, seed=k * 0.3, rot=k)
    if bulut > 0:
        N = 120
        for k in range(N):
            ph = (k / N + t * 0.03) % 1.0
            a = rng.uniform(0, 6.28)
            rr = rng.uniform(0, 0.8) * rtop
            drift = np.array([1.0, 0, 0.25]) * ph * h * 0.8
            pos = np.array([math.cos(a) * rr, h + ph * h * 0.7, math.sin(a) * rr]) + drift
            size = rtop * (0.6 + 1.5 * ph) * 0.8
            al = 0.42 * bulut * (1 - ph) ** 1.3 * min(1.0, ph * 8)
            p = T @ np.append(pos, 1.0)
            S.particle(tuple(p[:3]), size, (0.93, 0.94, 0.96, al), kind=1, seed=k * 0.71 + ph, rot=k * 1.7)
