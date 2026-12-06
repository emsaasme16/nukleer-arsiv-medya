"""Nukleer yakit cevriminin on ucu (Bolum 4, 2026-12-06). Olculer metre, y yukari.
Tarifler: ABD DOE "Nuclear Fuel Cycle"; ABD NRC "In Situ Recovery Facilities", "Conventional Uranium Mills",
"Uranium Conversion", "Uranium Enrichment", "Fuel Fabrication"; NRC Reactor Concepts Manual bolum 1.
Kaynakta olcu verilmeyen ayrintilar (ocak basamaklari, kamyon, santrifuj boyu, silindir boyu) sade ve tipik
oranlarla; geniş yüzeyler MAT (PARLAMA YOK kurali)."""
import math
import numpy as np
from gercekci import *
from santral import m_chamfer_box

# ----------------------------------------------------------------- malzemeler (geniş yüzeyler mat)
KAYA = Mat(srgb((132, 108, 90)), 0.97, pat="toprak", scale=0.06)
KAYA_ACIK = Mat(srgb((166, 136, 106)), 0.97, pat="toprak", scale=0.05)
KAYA_KOYU = Mat(srgb((96, 76, 62)), 0.97, pat="toprak", scale=0.08)
KAYA_KIZIL = Mat(srgb((150, 92, 66)), 0.97, pat="toprak", scale=0.07)
ARAZI = Mat(srgb((146, 134, 116)), 0.98, pat="toprak", scale=0.03)
CEVHER = Mat(srgb((118, 104, 70)), 0.95, pat="toprak", scale=0.25)
KUMTASI = Mat(srgb((186, 160, 112)), 0.96, pat="toprak", scale=0.4)
CIM_K = Mat(srgb((92, 104, 60)), 0.97, pat="cim", scale=0.15)
SARI_PASTA = Mat(srgb((206, 164, 46)), 0.93, pat="toprak", scale=6.0)
UO2_TOZ = Mat(srgb((34, 33, 32)), 0.95, pat="toprak", scale=20.0)
SERAMIK_PEL = Mat(srgb((74, 72, 70)), 0.72, 0.0, pat="seramik", scale=1.0)
YESIL_PEL = Mat(srgb((58, 56, 55)), 0.9, 0.0, pat="toprak", scale=40.0)      # pismemis (ham) pelet: daha mat/tozlu
SARI_BOYA = Mat(srgb((214, 164, 36)), 0.5, 0.15, pat="boya", scale=1.0)
BEYAZ_BOYA = Mat(srgb((206, 206, 200)), 0.55, 0.1, pat="boya", scale=1.0)
GRI_BOYA = Mat(srgb((150, 154, 156)), 0.55, 0.2, pat="boya", scale=1.0)
MAVI_BOYA = Mat(srgb((44, 70, 112)), 0.5, 0.2, pat="boya", scale=1.0)
CELIK = Mat(srgb((150, 152, 156)), 0.42, 1.0, pat="fircali", scale=1.0)
CELIK_K = Mat(srgb((70, 72, 76)), 0.55, 0.9)
LASTIK = Mat((0.025, 0.025, 0.027), 0.9, 0.0)
CAM_K = Mat(srgb((22, 28, 34)), 0.15, 0.0)
ASTAR = Mat(srgb((20, 20, 22)), 0.7, 0.0)                 # HDPE astar (mat siyah)
ATIK = Mat(srgb((128, 124, 116)), 0.97, pat="toprak", scale=0.5)
SU_MAT = Mat(srgb((52, 70, 76)), 0.6, 0.0, pat="su", scale=0.4)    # pürüzlü: göz almaz
ZEMIN_EPOKSI = Mat(srgb((92, 98, 100)), 0.88, 0.0, pat="beton", scale=0.5)
BETON = Mat(srgb((160, 156, 148)), 0.9, pat="beton", scale=0.35)
AHSAP = Mat(srgb((92, 62, 42)), 0.72, 0.0, pat="ahsap", scale=9.0)
PIRINC = Mat(srgb((236, 230, 214)), 0.55, 0.0)
PIRINC_AMBER = Mat(srgb((238, 168, 64)), 0.5, 0.0, emi=(0.16, 0.08, 0.01))
U238_MOL = Mat(srgb((150, 172, 206)), 0.3, 0.0, emi=(0.18, 0.28, 0.5))
U235_MOL = Mat(srgb((255, 176, 70)), 0.3, 0.0, emi=(1.1, 0.55, 0.12))
FLOR = Mat(srgb((196, 214, 90)), 0.35, 0.0, emi=(0.05, 0.07, 0.01))
URAN = Mat(srgb((120, 126, 136)), 0.3, 0.5)

_M = {}


def mesh(key, fn):
    if key not in _M:
        _M[key] = (key, fn)
    return _M[key]


def ctr(T, p):
    return (T @ np.array([p[0], p[1], p[2], 1.0]))[:3]


# ================================================================= ACIK OCAK
OCAK_R = 230.0
OCAK_D = 126.0
OCAK_N = 9


def ocak_profil(R0=OCAK_R, D=OCAK_D, n=OCAK_N, dis=4000.0):
    """dis arazi halkasi + basamakli cukur (kenardan merkeze, asagi): basamak alni ve duz basamak."""
    pr = [(dis, 0.0), (R0 + 30, 0.0), (R0, -0.6)]
    h = D / n
    r = R0
    y = -0.6
    run_face = h * 0.62                   # ~58° alin egimi
    bench = (R0 - 45.0 - n * run_face) / n
    for i in range(n):
        r -= run_face
        y -= h
        pr.append((r, y))
        if i < n - 1:
            r -= bench
            pr.append((r, y))
    pr.append((0.0, y))
    return pr


def ocak(S, T, t=0.0):
    """basamakli acik ocak (elips: x 1, z 0.78), dis arazi, rampa, pasa yigini."""
    S.add(mesh("ocak", lambda: m_lathe(ocak_profil(), 160, smooth=False)), T @ TRS((0, 0, 0), s=(1.0, 1.0, 0.78)), KAYA)
    # basamak tabanlarinda katmanli kaya gorunumu: bant renkleri degisir
    h = OCAK_D / OCAK_N
    pr = ocak_profil()
    for i in range(OCAK_N - 1):
        y = -0.6 - h * (i + 1)
        r_out = [p[0] for p in pr if abs(p[1] - y) < 0.01]
        if len(r_out) >= 2:
            ro, ri = max(r_out), min(r_out)
            S.add(mesh("ocak_bant_%d" % i, lambda ro=ro, ri=ri: m_lathe([(ro, 0.0), (ri, 0.0)], 160)),
                  T @ TRS((0, y + 0.12, 0), s=(1.0, 1.0, 0.78)), (KAYA_ACIK, KAYA_KIZIL, KAYA, KAYA_KOYU)[i % 4])
    # spiral rampa (yol): kenardan tabana, cukur duvarini izleyen egik serit
    for k in range(RAMPA_N):
        q0, q1 = rampa(k / RAMPA_N), rampa((k + 1) / RAMPA_N)
        d = q1 - q0
        L = float(np.linalg.norm(d))
        yaw = math.atan2(d[0], d[2])
        pitch = -math.asin(d[1] / L)
        c = (q0 + q1) / 2
        S.add(BOX, T @ TRS(tuple(c - np.array([0, 1.5, 0])), ry(yaw) @ rx(pitch), (13.0, 3.0, L + 0.8)), KAYA_KOYU)
    p0, p1 = rampa(0.0), rampa(1.0)
    # pasa (ortu kaya) yiginlari: kesik koni tepeler
    for (x, z, r, hh) in ((420, -260, 140, 38), (-380, -300, 170, 30), (520, 160, 110, 26)):
        S.add(mesh("pasa_%d" % r, lambda r=r, hh=hh: m_lathe([(1.0, 0.0), (0.62, 1.0), (0.0, 1.0)], 64, smooth=False)),
              T @ TRS((x, 0, z), s=(r, hh, r * 0.8)), KAYA_ACIK)
    return p0, p1


RAMPA_N = 90


def rampa(s):
    """spiral rampa merkez cizgisi (s 0: kenar, 1: taban): 2,3 tur; yaricap derinlikle daralir (elips z 0,78)."""
    th = math.radians(200) + s * 2.3 * 2 * math.pi
    y = -0.6 - s * (OCAK_D - 1.0) + 0.3
    r = (OCAK_R - 10.0) - s * (OCAK_R - 10.0 - 60.0)
    return np.array([math.cos(th) * r, y, math.sin(th) * r * 0.78])


def damperli(S, T, yuk=1.0, wheel=0.0):
    """maden kamyonu (~13 m x 7 m x 6,5 m): sasi, sol on kabin, egik damper kasasi, 6 teker. Burun +z."""
    sar = SARI_BOYA
    S.add(mesh("dmp_sasi", lambda: m_chamfer_box(4.0, 1.4, 11.5, 0.2)), T @ TRS((0, 2.4, 0)), CELIK_K)
    S.add(mesh("dmp_kasa", lambda: m_chamfer_box(6.8, 2.6, 8.6, 0.25)), T @ TRS((0, 4.6, -1.6), rx(-0.06)), sar)
    S.add(BOX, T @ TRS((0, 5.9, 3.6), s=(6.8, 0.25, 2.6)), sar)               # kabin koruma saçağı
    S.add(mesh("dmp_kabin", lambda: m_chamfer_box(2.2, 2.0, 2.0, 0.15)), T @ TRS((-2.1, 4.4, 4.2)), sar)
    S.add(BOX, T @ TRS((-2.1, 4.7, 5.21), s=(1.9, 0.9, 0.04)), CAM_K)
    S.add(mesh("dmp_motor", lambda: m_chamfer_box(3.6, 2.4, 2.0, 0.2)), T @ TRS((0.8, 3.4, 5.0)), sar)
    S.add(BOX, T @ TRS((0.8, 3.0, 6.05), s=(3.2, 1.6, 0.12)), CELIK_K)        # radyator izgarasi
    if yuk > 0:
        S.add(mesh("dmp_yuk", lambda: m_lathe([(1.0, 0.0), (0.55, 0.6), (0.0, 0.75)], 24, smooth=True)),
              T @ TRS((0, 5.8, -1.6), s=(3.2 * yuk, 1.6 * yuk, 4.0 * yuk)), CEVHER)
    for z, sx_list in ((3.6, (-2.9, 2.9)), (-3.4, (-2.9, -1.6, 1.6, 2.9))):
        for sx in sx_list:
            W = T @ TRS((sx, 1.75, z), rz(math.pi / 2) @ rx(wheel))
            S.add(("dmp_teker", lambda: m_cyl(28)), W @ TRS((0, 0, 0), s=(1.75, 1.2, 1.75)), LASTIK)
            S.add(("dmp_jant", lambda: m_cyl(20)), W @ TRS((0, 0, 0), s=(0.8, 1.22, 0.8)), CELIK_K)
    for k in range(5):                          # kasa yan nervurlari
        for sx in (-1, 1):
            S.add(BOX, T @ TRS((sx * 3.45, 4.6, -5.0 + k * 1.7), rx(-0.06), (0.12, 2.5, 0.25)), SARI_BOYA.but(col=srgb((190, 140, 28))))
    S.add(BOX, T @ TRS((0, 1.9, 6.1), s=(5.4, 0.5, 0.4)), CELIK_K)                     # tampon
    for sx in (-1.6, 1.6):
        S.add(BOX, T @ TRS((sx, 4.6, 6.08), s=(0.4, 0.25, 0.06)), Mat((1, 1, 1), 0.3, emi=(1.2, 1.15, 1.0)))
    S.add(BOX, T @ TRS((-3.3, 3.2, 4.6), rx(0.0), (0.12, 3.2, 0.8)), CELIK_K)          # merdiven


def toz_bulutu(S, p, t, n=10, seed=0, a=0.12, R=6.0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        ph = (t * 0.25 + i / n) % 1.0
        off = rng.normal(0, 1, 3) * np.array([R, R * 0.3, R])
        q = np.asarray(p) + off * (0.4 + ph) + np.array([0, ph * R * 0.8, 0])
        S.particle(tuple(q), R * (0.6 + ph * 1.4), (0.62, 0.55, 0.46, a * (1 - ph) * min(1, ph * 6)), kind=1, seed=i * 0.7, rot=i)


# ================================================================= KESİT BLOKLARI (yeralti madeni, ISR)
def katman_blok(S, T, W=220.0, D=70.0, H=110.0, katmanlar=None):
    """onu (+z) kesik toprak blogu: yatay katmanlar. katmanlar: [(kalinlik, mat)] ustten asagi."""
    if katmanlar is None:
        katmanlar = [(18, KAYA_ACIK), (30, KAYA), (14, CEVHER), (48, KAYA_KOYU)]
    y = 0.0
    out = []
    for (k, m) in katmanlar:
        S.add(BOX, T @ TRS((0, y - k / 2, 0), s=(W, k, D)), m)
        out.append((y, y - k))
        y -= k
    return out


def kafes_kule(S, T, h=26.0, b=7.0):
    """maden kuyusu kulesi (kafes, kasnak)."""
    m = CELIK_K.but(col=srgb((120, 70, 50)), pat="boya")
    top = 1.6
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(CYL_LO, T @ align((sx * b / 2, 0, sz * b / 2), (sx * top, h, sz * top), 0.28), m)
    for k in range(5):
        y0, y1 = h * k / 5, h * (k + 1) / 5
        w0 = b / 2 - (b / 2 - top) * k / 5
        w1 = b / 2 - (b / 2 - top) * (k + 1) / 5
        for s in (-1, 1):
            S.add(CYL_LO, T @ align((-w0, y0, s * w0), (w1, y1, s * w1), 0.12), m)
            S.add(CYL_LO, T @ align((s * w0, y0, -w0), (s * w1, y1, w1), 0.12), m)
    S.add(("kasnak", lambda: m_torus(1.0, 0.08, 40, 8)), T @ TRS((0, h + 1.2, 0), rx(math.pi / 2), (2.2, 2.2, 2.2)), m)
    S.add(BOX, T @ TRS((0, h, 0), s=(4.0, 0.5, 4.0)), m)


def kuyu_basi(S, T):
    """ISR kuyu basi: beton taban, celik boru, vana, mavi kapak."""
    S.add(BOX, T @ TRS((0, 0.1, 0), s=(1.4, 0.2, 1.4)), BETON)
    S.add(CYL_LO, T @ TRS((0, 0.7, 0), s=(0.12, 1.2, 0.12)), CELIK)
    S.add(BOX, T @ TRS((0, 1.05, 0), s=(0.5, 0.3, 0.3)), MAVI_BOYA)
    S.add(CYL_LO, T @ align((0, 0.95, 0), (0.9, 0.3, 0), 0.06), GRI_BOYA)


# ================================================================= DEGIRMEN, VARIL, ATIK
def varil(S, T, acik=False, dolu=1.0, col=None):
    """55 galonluk (~208 L) celik varil: d 0,57 m, h 0,88 m; iki yuvarlanma cemberi."""
    m = (col or MAVI_BOYA)
    S.add(("varil", lambda: m_cyl(36, cap=not acik)) if not acik else ("varil_acik", lambda: m_cyl(36, False)),
          T @ TRS((0, 0.44, 0), s=(0.286, 0.88, 0.286)), m)
    for y in (0.29, 0.59):
        S.add(("varil_cember", lambda: m_torus(1.0, 0.03, 36, 6)), T @ TRS((0, y, 0), s=(0.29, 0.29, 0.29)), m)
    S.add(("varil_cember", lambda: m_torus(1.0, 0.03, 36, 6)), T @ TRS((0, 0.875, 0), s=(0.287, 0.287, 0.287)), CELIK)
    if acik:
        S.add(("varil_ic", lambda: m_cyl(36, False)), T @ TRS((0, 0.44, 0), s=(0.28, 0.88, 0.28)), m.but(col=tuple(c * 0.4 for c in m.col)))
        S.add(BOX, T @ TRS((0, 0.02, 0), s=(0.5, 0.02, 0.5)), m)
        S.add(("pasta_yuzey", lambda: m_lathe([(1.0, 0.0), (0.7, 0.06), (0.3, 0.12), (0.0, 0.14)], 36)),
              T @ TRS((0, 0.88 * dolu - 0.06, 0), s=(0.279, 0.6, 0.279)), SARI_PASTA)
    else:
        S.add(("varil_kapak", lambda: m_lathe([(1.0, 0.0), (0.92, 0.02), (0.15, 0.02), (0.15, 0.04), (0.0, 0.04)], 36)),
              T @ TRS((0, 0.88, 0), s=(0.286, 1.0, 0.286)), m)


def palet(S, T):
    S.add(BOX, T @ TRS((0, 0.07, 0), s=(1.2, 0.14, 1.2)), AHSAP)


def konveyor(S, a, b, w=1.2):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    yaw = math.atan2(d[0], d[2])
    pitch = -math.asin(d[1] / L)
    c = (a + b) / 2
    S.add(BOX, TRS(tuple(c), ry(yaw) @ rx(pitch), (w, 0.5, L)), GRI_BOYA)
    S.add(BOX, TRS(tuple(c + np.array([0, 0.32, 0])), ry(yaw) @ rx(pitch), (w * 0.85, 0.06, L)), Mat(srgb((30, 30, 32)), 0.85))
    n = int(L / 6)
    for k in range(n + 1):
        p = a + d * k / max(n, 1)
        if p[1] > 1.0:
            S.add(CYL_LO, TRS(tuple((p + np.array([0, -p[1] / 2, 0]))), s=(0.18, p[1], 0.18)), CELIK_K)


def m_havuz(W, D, derin, eg):
    """ters kesik piramit: ic yuzler (normaller iceri/yukari). ust kenar y=0, taban y=-derin."""
    w0, d0 = W / 2, D / 2
    w1, d1 = w0 - derin * eg, d0 - derin * eg
    top = [(-w0, 0, -d0), (w0, 0, -d0), (w0, 0, d0), (-w0, 0, d0)]
    bot = [(-w1, -derin, -d1), (w1, -derin, -d1), (w1, -derin, d1), (-w1, -derin, d1)]
    tris = []
    for i in range(4):
        a, b = top[i], top[(i + 1) % 4]
        c, d = bot[(i + 1) % 4], bot[i]
        q = [a, b, c, d]
        n = norm(np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0])))
        if n[1] < 0:
            n = -n
            q = [a, d, c, b]
        for k in (0, 1, 2, 0, 2, 3):
            tris.append((*q[k], *n))
    for k in (0, 1, 2, 0, 2, 3):
        tris.append((*bot[(0, 3, 2, 0, 2, 1)[k]], 0, 1, 0))
    return np.array(tris, np.float32)


def atik_havuzu(S, T, W=180.0, D=120.0, derin=9.0, atik=1.0, toprak=1.0, su=1.0, eg=3.0):
    """topraga acilmis havuz: ic yuzler plastik astar (mat siyah); doluluk seviyeleri:
    atik (gri kum) -> toprak tabakasi -> su. atik/toprak/su 0..1 (zamanla dolar)."""
    S.add(("havuz_%d_%d" % (W, D), lambda: m_havuz(W, D, derin, eg)), T, ASTAR)
    R = 3000.0                                  # havuz cevresindeki arazi (ortada havuz boslugu)
    for (cx, cz, sx, sz) in ((0, -(D / 2 + R / 2), 2 * R + W, R), (0, D / 2 + R / 2, 2 * R + W, R),
                             (-(W / 2 + R / 2), 0, R, D), (W / 2 + R / 2, 0, R, D)):
        S.add(PLANE_HI, T @ TRS((cx, 0.0, cz), s=(sx, 1, sz)), ARAZI)
    for (cx, cz, sx, sz) in ((0, -(D / 2 + 6), W + 24, 12), (0, D / 2 + 6, W + 24, 12), (-(W / 2 + 6), 0, 12, D), (W / 2 + 6, 0, 12, D)):
        S.add(BOX, T @ TRS((cx, 0.05, cz), s=(sx, 0.1, sz)), KAYA_KOYU)          # set ustu yol
    def kat(y, mat, lift=0.0):
        k = (y + derin) / derin
        w = (W - 2 * derin * eg) + (2 * derin * eg) * k
        d = (D - 2 * derin * eg) + (2 * derin * eg) * k
        S.add(BOX, T @ TRS((0, y - 0.25 + lift, 0), s=(w - 0.4, 0.5, d - 0.4)), mat)
    y_atik = -derin + 0.2 + 4.2 * atik
    if atik > 0.01:
        kat(y_atik, ATIK)
    if toprak > 0.01:
        kat(y_atik + 1.6 * toprak, KAYA)
    if su > 0.01:
        k = (y_atik + 1.6 * toprak + 2.0 * su + derin) / derin
        w = (W - 2 * derin * eg) + (2 * derin * eg) * k
        d = (D - 2 * derin * eg) + (2 * derin * eg) * k
        S.add(PLANE_HI, T @ TRS((0, y_atik + 1.6 * toprak + 2.0 * su, 0), s=(w - 0.3, 1, d - 0.3)), SU_MAT.but(cast=False))


# ================================================================= DONUSTURME: UF6
def uf6_molekul(S, pos, s=1.0, R=None, alpha=1.0, glow=0.0):
    """UF6: ortada uranyum, sekiz yuzlu konumlarda 6 flor (bag cubuklari)."""
    R = np.eye(3) if R is None else R
    c = np.asarray(pos, float)
    um = URAN.but(alpha=alpha, emi=(0.1 * glow, 0.12 * glow, 0.2 * glow))
    S.add(SPH, TRS(tuple(c), s=0.9 * s), um)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        q = c + R @ np.array(d, float) * 1.9 * s
        S.add(SPH, TRS(tuple(q), s=0.55 * s), FLOR.but(alpha=alpha))
        S.add(CYL_LO, align(tuple(c), tuple(q), 0.14 * s), CELIK.but(alpha=alpha, metal=0.2, rough=0.5))


UF6_L, UF6_R = 3.8, 0.61          # 14 tonluk silindir: olcu kaynakta yok, tipik (~1,2 m cap)


def uf6_silindir(S, T, kesit=0.0, kati=1.0, col=None):
    """yatay UF6 depolama/tasima silindiri: kalin govde, uclarda etek bilezikleri, bir ucta vana koruyucu.
    T: silindirin alt orta noktasi; eksen x. kesit>0: on yari acilir, iceride sivi->kati gosterilir."""
    m = col or GRI_BOYA.but(col=srgb((196, 198, 196)))
    Rx = rz(math.pi / 2)
    if kesit > 0:
        import yakit
        S.add(("uf6_kes", lambda: yakit.m_arc_tube(UF6_R, UF6_R - 0.016, 0, 2 * math.pi - math.pi * 0.95, 64)),
              T @ TRS((0, UF6_R, 0), Rx @ ry(math.pi * 0.5 + math.pi * 0.475), (1, UF6_L, 1)), m)
        # icerik: sivi (sicak, hafif amber isik) -> kati (gri kristal)
        warm = 1 - kati
        cm = Mat(tuple(srgb((210, 208, 200))[i] * (0.55 + 0.45 * kati) for i in range(3)), 0.85 - 0.5 * warm, 0.0,
                 pat="toprak" if kati > 0.5 else "duz", scale=30.0, emi=(0.16 * warm, 0.1 * warm, 0.04 * warm))
        S.add(("uf6_ic", lambda: m_cyl(48)), T @ TRS((0, UF6_R * 0.8, 0), Rx, (UF6_R * 0.95, UF6_L * 0.96, UF6_R * 0.95)), cm.but(alpha=1.0))
    else:
        S.add(("uf6_govde", lambda: m_cyl(48)), T @ TRS((0, UF6_R, 0), Rx, (UF6_R, UF6_L, UF6_R)), m)
    for sx in (-1, 1):
        S.add(("uf6_etek", lambda: m_lathe([(1.0, 0.0), (1.0, 1.0), (0.96, 1.0), (0.96, 0.0)], 48, smooth=False)),
              T @ TRS((sx * (UF6_L / 2 - 0.12), UF6_R, 0), Rx, (UF6_R * 1.04, 0.24, UF6_R * 1.04)), m)
        S.add(("uf6_kapak", lambda: m_lathe([(1.0, 0.0), (0.8, 0.12), (0.0, 0.16)], 48)),
              T @ TRS((sx * UF6_L / 2, UF6_R, 0), rz(-sx * math.pi / 2), (UF6_R * 0.98, 0.9, UF6_R * 0.98)), m)
    S.add(BOX, T @ TRS((UF6_L / 2 + 0.12, UF6_R * 1.55, 0), s=(0.22, 0.28, 0.28)), CELIK)            # vana koruyucu
    S.add(CYL_LO, T @ TRS((UF6_L / 2 + 0.12, UF6_R * 1.55 + 0.2, 0), s=(0.04, 0.2, 0.04)), CELIK)


def romork(S, T, wheel=0.0):
    """yassi romork + cekici (burun +x)."""
    S.add(BOX, T @ TRS((0, 1.2, 0), s=(9.0, 0.3, 2.5)), CELIK_K)
    for x in (-3.4, -2.3):
        for sz in (-1, 1):
            S.add(("rk_teker", lambda: m_cyl(24)), T @ TRS((x, 0.5, sz * 1.0), rx(math.pi / 2) @ ry(wheel), (0.5, 0.35, 0.5)), LASTIK)
    cab = T @ TRS((6.2, 0, 0))
    S.add(mesh("cekici_kabin", lambda: m_chamfer_box(2.4, 2.6, 2.5, 0.18)), cab @ TRS((0.6, 2.4, 0)), Mat(srgb((160, 30, 28)), 0.45, 0.3, pat="boya"))
    S.add(BOX, cab @ TRS((1.86, 2.9, 0), s=(0.04, 1.0, 2.1)), CAM_K)
    S.add(BOX, cab @ TRS((-0.6, 1.2, 0), s=(3.6, 0.35, 1.2)), CELIK_K)
    for x in (-1.2, 1.2):
        for sz in (-1, 1):
            S.add(("rk_teker", lambda: m_cyl(24)), cab @ TRS((x, 0.5, sz * 1.05), rx(math.pi / 2) @ ry(wheel), (0.5, 0.35, 0.5)), LASTIK)


def boru_koprusu(S, a, b, n=4, h=6.0, r=0.25):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    side = norm(np.cross(d, (0, 1, 0)))
    for i in range(n):
        o = side * (i - (n - 1) / 2) * (2.4 * r + 0.25)
        S.add(CYL_LO, align(tuple(a + o + np.array([0, h, 0])), tuple(b + o + np.array([0, h, 0])), r),
              (GRI_BOYA, BEYAZ_BOYA, SARI_BOYA, GRI_BOYA)[i % 4])
    for k in range(int(L / 9) + 1):
        p = a + d * k / max(1, int(L / 9))
        S.add(BOX, TRS(tuple(p + np.array([0, h / 2, 0])), s=(0.3, h, 0.3)), CELIK_K)
        S.add(BOX, TRS(tuple(p + np.array([0, h - r * 1.4, 0])), ry(math.atan2(side[0], side[2])), (0.25, 0.25, n * (2.4 * r + 0.25) + 0.6)), CELIK_K)


# ================================================================= ZENGINLESTIRME
SF_H, SF_R = 4.2, 0.16           # santrifuj gövdesi (kaynakta olcu yok; ince uzun silindir)


def santrifuj(S, T, isik=0.0):
    S.add(("sf_govde", lambda: m_cyl(28)), T @ TRS((0, 0.35 + SF_H / 2, 0), s=(SF_R, SF_H, SF_R)), BEYAZ_BOYA.but(col=srgb((214, 216, 214))))
    S.add(("sf_taban", lambda: m_cyl(20)), T @ TRS((0, 0.17, 0), s=(SF_R * 1.5, 0.34, SF_R * 1.5)), CELIK_K)
    S.add(("sf_kapak", lambda: m_cyl(20)), T @ TRS((0, 0.35 + SF_H + 0.06, 0), s=(SF_R * 1.08, 0.12, SF_R * 1.08)), CELIK)
    for k in range(3):        # alma/besleme borulari
        S.add(CYL_LO, T @ TRS((0.05 * (k - 1), 0.35 + SF_H + 0.45, 0.0), s=(0.018, 0.7, 0.018)), CELIK)
    if isik > 0:
        S.add(BOX, T @ TRS((0, 1.2, SF_R * 0.98), s=(0.03, 0.03, 0.01)), Mat((0, 0, 0), 0.4, emi=(0.2 * isik, 1.6 * isik, 0.4 * isik)))


def santrifuj_salonu(S, nx=34, nz=8, dx=0.75, dz=3.6, t=0.0):
    """uzun sıralar: her sira nx makine; tavanda boru basliklari; epoksi zemin; tavan lambalari."""
    S.add(PLANE_HI, TRS((0, 0, -nz * dz / 2 + dz / 2), s=(nx * dx + 30, 1, nz * dz + 30)), ZEMIN_EPOKSI)
    for j in range(nz):
        z = -j * dz
        for i in range(nx):
            x = (i - nx / 2) * dx
            santrifuj(S, TRS((x, 0, z)), isik=0.6 + 0.4 * math.sin(i * 1.3 + j))
        for k, (yy, rr, mm) in enumerate(((5.25, 0.06, CELIK), (5.45, 0.045, GRI_BOYA), (5.62, 0.035, SARI_BOYA))):
            S.add(CYL_LO, align((-nx * dx / 2 - 1, yy, z + 0.05 * k), (nx * dx / 2 + 1, yy, z + 0.05 * k), rr), mm)
        S.add(BOX, TRS((0, 0.02, z + dz / 2), s=(nx * dx, 0.01, 0.12)), Mat(srgb((200, 170, 40)), 0.7))     # yuruyus cizgisi
    for j in range(nz + 1):
        for i in range(0, nx, 6):
            x = (i - nx / 2) * dx
            S.add(BOX, TRS((x, 8.0, -j * dz + dz / 2), s=(1.4, 0.08, 0.3)), Mat((1, 1, 1), 0.5, emi=(2.2, 2.2, 2.1)))
    S.add(BOX, TRS((0, 8.3, -nz * dz / 2 + dz / 2), s=(nx * dx + 30, 0.2, nz * dz + 30)), GRI_BOYA.but(rough=0.9))


def pirinc_tepsi(S, T, n=1000, n_amber=7, seed=4, toplu=0.0, glow=0.0, tepsi=True):
    """yuvarlak tepside pirinc taneleri (~6,5 x 2 mm); n_amber tanesi amber. toplu>0: iki yigina ayrilir."""
    if tepsi:
        S.add(("tepsi", lambda: m_lathe([(0.0, 0.0), (0.98, 0.0), (1.0, 0.1), (1.04, 1.0), (1.0, 1.0), (0.96, 0.12), (0.0, 0.12)], 64, smooth=False)),
              T @ TRS((0, 0, 0), s=(0.16, 0.018, 0.16)), CELIK.but(col=srgb((176, 172, 160)), rough=0.6))
    rng = np.random.default_rng(seed)
    r = 0.135 * np.sqrt(rng.uniform(0, 1, n))
    a = rng.uniform(0, 2 * math.pi, n)
    P = np.stack([r * np.cos(a), np.zeros(n), r * np.sin(a)], 1)
    yaw = rng.uniform(0, math.pi, n)
    am = np.zeros(n, bool)
    am[rng.permutation(n)[:max(0, min(n, int(n_amber)))]] = True
    for i in range(n):
        p = P[i].copy()
        h = 0.0022 + 0.004 * max(0.0, 1 - (p[0] ** 2 + p[2] ** 2) / 0.135 ** 2) * rng.uniform(0.5, 1.0)
        if toplu > 0:
            tgt = np.array([0.06, 0, 0.0]) if am[i] else np.array([-0.035, 0, 0.0])
            rr = 0.035 if am[i] else 0.085
            q = tgt + (p / 0.135) * rr
            p = p * (1 - toplu) + q * toplu
            h = h * (1 - toplu) + toplu * (0.002 + 0.012 * max(0, 1 - np.linalg.norm(p - tgt) / rr))
        m = PIRINC_AMBER.but(emi=(0.16 + glow, 0.08 + glow * 0.45, 0.01 + glow * 0.08)) if am[i] else PIRINC
        S.add(SPH_LO, T @ TRS((p[0], 0.004 + h, p[2]), ry(yaw[i]) @ rz(0.2 * math.sin(i)), (0.0033, 0.0011, 0.0011)), m)
    return am


def yuksuk(S, T):
    """dikis yuksugu: ~17 mm cap, 21 mm boy; ustte kubbe; govdede kucuk cukurlar (kafes deseni)."""
    m = Mat(srgb((196, 190, 176)), 0.42, 1.0, pat="kafes", scale=900.0)
    S.add(("yuksuk", lambda: m_lathe([(1.0, 0.0), (1.02, 0.03), (1.0, 0.08), (0.95, 0.14), (0.9, 0.85), (0.8, 0.95), (0.55, 1.0), (0.0, 1.02)], 64)),
          T @ TRS((0, 0, 0), s=(0.0086, 0.021, 0.0086)), m)
    S.add(("yuksuk_kenar", lambda: m_torus(1.0, 0.035, 64, 8)), T @ TRS((0, 0.0006, 0), s=(0.0087, 0.0087, 0.0087)), m.but(pat="fircali", scale=40.0))


# ================================================================= YAKIT URETIMI
def pres(S, T, zimba=0.0):
    """pelet presi: cerceve, kalip tablasi, inen zimba (zimba 0 ust, 1 alt)."""
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * 0.32, 0.6, 0), s=(0.1, 1.2, 0.3)), MAVI_BOYA)
    S.add(BOX, T @ TRS((0, 1.22, 0), s=(0.78, 0.14, 0.34)), MAVI_BOYA)
    S.add(BOX, T @ TRS((0, 0.42, 0), s=(0.6, 0.12, 0.34)), CELIK)
    y = 0.98 - 0.42 * zimba
    S.add(CYL, T @ TRS((0, y + 0.2, 0), s=(0.03, 0.4, 0.03)), CELIK)
    S.add(CYL, T @ TRS((0, y, 0), s=(0.012, 0.04, 0.012)), CELIK)


def firin(S, T, L=3.0, sic=1.0):
    """surekli sinterleme firini (tunel): yalitimli gövde, iceride sicak bölge (yalniz agzinda kucuk isik)."""
    S.add(mesh("firin_govde", lambda: m_chamfer_box(0.9, 0.9, 1.0, 0.06)), T @ TRS((0, 0.85, 0), s=(1, 1, L)), GRI_BOYA.but(col=srgb((120, 124, 128))))
    S.add(BOX, T @ TRS((0, 0.72, L / 2 + 0.01), s=(0.36, 0.22, 0.02)), Mat((0.02, 0.01, 0.0), 0.9, emi=(2.6 * sic, 0.9 * sic, 0.18 * sic)))
    S.add(BOX, T @ TRS((0, 0.72, -L / 2 - 0.01), s=(0.36, 0.22, 0.02)), Mat((0.02, 0.01, 0.0), 0.9, emi=(1.6 * sic, 0.5 * sic, 0.1 * sic)))
    for k in range(5):
        S.add(BOX, T @ TRS((0.46, 1.1, -L / 2 + L * (k + 0.5) / 5), s=(0.04, 0.24, 0.16)), CELIK_K)
    S.add(BOX, T @ TRS((0, 0.4, 0), s=(0.7, 0.8, L * 0.98)), CELIK_K)
