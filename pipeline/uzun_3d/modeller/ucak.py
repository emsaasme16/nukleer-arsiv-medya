"""Genel gecis tipi genis govdeli cift motorlu yolcu ucagi (2026-11-29). Belirli bir model / havayolu / logo YOK.

Olculer (m): boy ~63,7, govde yuksekligi 6,1 / genisligi 5,9, kanat acikligi ~63,6 (egik kanat ucu dahil), kuyruk
yuksekligi govde ekseninden ~13. Koordinat: burun +x, y yukari, sag kanat +z (sol = -z, kirmizi seyir lambasi);
orijin govde ekseninde, kanat merkezi civari.

Ayrintilar: superelips kesitli lofted govde (burun asagida, kuyruk konisi yukari kalkik), beyaz govde + acik gri
karin (boya ayrimi), govde boyutuyla orantili yuvarlak pencereler (0,25 x 0,37 m, 0,53 m aralik), 4 cift yolcu kapisi
ve 2 kargo kapisi (ince koyu kontur + kapi penceresi), uretim ek yeri cizgileri, 3+3 kokpit cami (cam yansimali, koyu).
Kanat: NACA kalinlik dagilimli kanat profili, 33 derece ok, 6 derece dihedral, egik uc; govdeye ayri ic flap, dis flap,
kanatcik (aileron) ve aralarinda dar bosluklar; hucum kenari metal serit, slat ve spoiler ek cizgileri, flap ray
fairingleri, kanat-govde fairingi. Kuyruk: dikey stabilize + ayri dumen, yatay stabilize + ayri irtifa dumeni.
Motor: nasel (ic kanal + parlak giris halkasi), 22 burulmus fan kanadi, koni, cekirdek kaporta + egzoz konisi, pilon.
Isiklar: kirmizi / yesil seyir (sabit), beyaz cift flas (kanat ucu + kuyruk), kirmizi doner isik (ust / alt).
Istege bagli kanat ucu buhar izi, inis takimi (teker), flap acisi.

Kullanim:
    import ucak
    ucak.ucak(S, TRS((x, y, z), R), t=t, flap=0.0, teker=0.0, isik=1.0, buhar=0.0, fan_hiz=2.5)
Olcekli simge: TRS(konum, R, s=40.0) (kozmik isin kesitinde). Isik noktasi parcaciklari T ile olceklenir.
"""
import math
import numpy as np

from gercekci import Mat, TRS, srgb, rz, ry, rx, m_lathe, m_torus, CYL, SPH

# ----------------------------------------------------------------- malzemeler (dogrusal)
BOYA = Mat(srgb((232, 234, 237)), 0.30, 0.0)
GOBEK = Mat(srgb((176, 181, 188)), 0.38, 0.05)
KANAT = Mat(srgb((192, 196, 202)), 0.40, 0.12)
KANAT_ALT = Mat(srgb((170, 175, 182)), 0.45, 0.1)
HUCUM = Mat(srgb((208, 211, 216)), 0.32, 0.45)
CIZGI = Mat(srgb((120, 125, 133)), 0.5, 0.0, cast=False)
KAPI = Mat(srgb((92, 97, 105)), 0.5, 0.0, cast=False)
COK_KOYU = Mat(srgb((22, 23, 26)), 0.7, 0.0)
CAM = Mat(srgb((14, 18, 26)), 0.05, 0.25, cast=False)
PENCERE = Mat(srgb((26, 30, 38)), 0.12, 0.15, cast=False)
NASEL = Mat(srgb((226, 228, 232)), 0.30, 0.0)
LIP = Mat(srgb((214, 217, 222)), 0.14, 1.0)
FAN = Mat(srgb((86, 90, 98)), 0.28, 0.9)
KONI = Mat(srgb((60, 63, 70)), 0.3, 0.7)
EGZOZ = Mat(srgb((110, 106, 102)), 0.45, 0.8)
LASTIK = Mat(srgb((20, 20, 22)), 0.85, 0.0)
GRI_METAL = Mat(srgb((150, 154, 160)), 0.35, 0.8)

RG, RY = 2.95, 3.05          # govde yari genislik / yari yukseklik
XB, XU = 23.0, 30.0          # burun baslangic / uc
XK, XS = -18.0, -33.7        # kuyruk konisi baslangic / son
NSE = 2.2                    # superelips us


# ----------------------------------------------------------------- yardimcilar
def _izgara(P, sar=True, dis=None):
    """P (nu, nv, 3) izgarasi -> (pos, nrm) ucgen listesi; sar: v yonunde kapali. dis: (nu, 3) disari referans noktalari."""
    P = np.asarray(P, np.float64)
    nu, nv = P.shape[:2]
    du = np.gradient(P, axis=0)
    if sar:
        dv = (np.roll(P, -1, axis=1) - np.roll(P, 1, axis=1)) * 0.5
    else:
        dv = np.gradient(P, axis=1)
    N = np.cross(du, dv)
    ln = np.linalg.norm(N, axis=-1, keepdims=True)
    # dejenere (uc noktasi) normaller: komsulardan
    N = np.where(ln > 1e-12, N / np.maximum(ln, 1e-12), 0.0)
    if dis is not None:
        ref = P - np.asarray(dis, np.float64)[:, None, :]
        s = np.sign((N * ref).sum(-1).sum())
        if s < 0:
            N = -N
    for i in range(nu):                                     # sifir normal -> satir ortalamasi
        bad = np.linalg.norm(N[i], axis=-1) < 0.5
        if bad.any():
            j = min(max(i + (1 if i < nu / 2 else -1), 0), nu - 1)
            N[i][bad] = N[j][bad]
    vmax = nv if sar else nv - 1
    tris = []
    i0 = np.arange(nu - 1)
    out = []
    for j in range(vmax):
        j1 = (j + 1) % nv
        a, b, c, d = (P[:-1, j], P[1:, j], P[:-1, j1], P[1:, j1])
        na, nb, nc, nd = (N[:-1, j], N[1:, j], N[:-1, j1], N[1:, j1])
        for (p, n) in ((a, na), (b, nb), (c, nc), (c, nc), (b, nb), (d, nd)):
            out.append(np.concatenate([p, n], -1))
    arr = np.stack(out, 1).reshape(-1, 6)
    return arr.astype(np.float32)


def _kapak(loop, n_dis):
    """kapali dongu (m,3) -> ucgen yelpaze kapagi, normal n_dis yonunde."""
    c = loop.mean(0)
    n = np.asarray(n_dis, float)
    n = n / (np.linalg.norm(n) + 1e-12)
    out = []
    m = len(loop)
    for k in range(m):
        a, b = loop[k], loop[(k + 1) % m]
        for p in (c, a, b):
            out.append((*p, *n))
    return np.array(out, np.float32)


def _birlestir(*parcalar):
    return np.concatenate([p for p in parcalar if p is not None and len(p)], 0).astype(np.float32)


# ----------------------------------------------------------------- govde
def kesit(x):
    """x -> (merkez y, yari yukseklik, yari genislik)."""
    if x >= XB:
        u = min((x - XB) / (XU - XB), 1.0)
        f = max(1.0 - u ** 2.3, 0.0) ** 0.45
        return -0.28 * RY * u ** 2, RY * f, RG * f
    if x <= XK:
        u = min((XK - x) / (XK - XS), 1.0)
        top = RY * (1 - 0.27 * u ** 1.8)
        bot = -RY + (RY + 1.45) * u ** 1.25
        return 0.5 * (top + bot), 0.5 * (top - bot), RG * (1 - 0.87 * u ** 1.35)
    return 0.0, RY, RG


def yuzey(x, th):
    """govde yuzeyi: th = 0 sag (+z), pi/2 ust. -> (nokta, normal)."""
    def P(xx, tt):
        c, h, w = kesit(xx)
        s, co = math.sin(tt), math.cos(tt)
        return np.array((xx, c + h * math.copysign(abs(s) ** (2 / NSE), s), w * math.copysign(abs(co) ** (2 / NSE), co)))
    p = P(x, th)
    e = 1e-3
    du = P(x + e, th) - P(x - e, th)
    dv = P(x, th + e) - P(x, th - e)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n) + 1e-12
    c, _, _ = kesit(x)
    if np.dot(n, p - np.array((x, c, 0.0))) < 0:
        n = -n
    return p, n


def _th_y(x, y, sag=True):
    """kesitte y yuksekligine karsilik gelen aci (sag / sol yan)."""
    c, h, w = kesit(x)
    s = max(-0.999, min(0.999, (y - c) / h))
    sv = math.copysign(abs(s) ** (NSE / 2), s)
    th = math.asin(sv)
    return th if sag else math.pi - th


def _x_ornek():
    a = np.array([XU - (XU - XB) * (1 - math.cos(math.pi / 2 * k / 33)) for k in range(34)])   # uca dogru sik
    b = np.linspace(XB, XK, 40)[1:]
    c = np.linspace(XK, XS, 40)[1:]
    return np.concatenate([a, b, c])


def _govde_mesh(th0, th1, nth=72):
    xs = _x_ornek()
    ths = np.linspace(th0, th1, nth)
    P = np.zeros((len(xs), nth, 3))
    for i, x in enumerate(xs):
        c, h, w = kesit(x)
        s, co = np.sin(ths), np.cos(ths)
        P[i, :, 0] = x
        P[i, :, 1] = c + h * np.sign(s) * np.abs(s) ** (2 / NSE)
        P[i, :, 2] = w * np.sign(co) * np.abs(co) ** (2 / NSE)
    ref = np.array([(x, kesit(x)[0], 0.0) for x in xs])
    m = _izgara(P, sar=False, dis=ref)
    return m


TH_AYIR = math.asin(-(0.38) ** (NSE / 2))          # boya ayrimi y = -0,38 RY civari


def m_govde_ust():
    return _govde_mesh(TH_AYIR, math.pi - TH_AYIR, 96)


def m_govde_alt():
    return _govde_mesh(math.pi - TH_AYIR, 2 * math.pi + TH_AYIR, 48)


def _yuzey_serit(pts_nrm, gen, ofs=0.006):
    """yuzey uzerindeki cizgi (noktalar, normaller) -> ince serit mesh."""
    P = np.array([p for p, n in pts_nrm])
    N = np.array([n for p, n in pts_nrm])
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    B = np.cross(N, T)
    B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-12
    A = P + N * ofs - B * gen / 2
    C = P + N * ofs + B * gen / 2
    out = []
    for i in range(len(P) - 1):
        for (p, n) in ((A[i], N[i]), (A[i + 1], N[i + 1]), (C[i], N[i]), (C[i], N[i]), (A[i + 1], N[i + 1]), (C[i + 1], N[i + 1])):
            out.append((*p, *n))
    return np.array(out, np.float32)


def _yuvarlak_dikdortgen(x0, y0, w, h, r, n=10):
    """yan yuzeyde (x, y) duzleminde yuvarlak koseli dikdortgen konturu."""
    pts = []
    for (cx, cy, a0) in ((x0 + w / 2 - r, y0 + h / 2 - r, 0), (x0 - w / 2 + r, y0 + h / 2 - r, 90),
                         (x0 - w / 2 + r, y0 - h / 2 + r, 180), (x0 + w / 2 - r, y0 - h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts


def _kontur_mesh(pts_xy, sag=True, gen=0.028):
    pn = []
    for (x, y) in pts_xy:
        th = _th_y(x, y, sag)
        pn.append(yuzey(x, th))
    return _yuzey_serit(pn, gen, 0.007)


KAPILAR = (21.2, 11.4, -6.4, -16.2)
KARGO = (15.0, -9.6)


def m_kapilar():
    parca = []
    for sag in (True, False):
        for x in KAPILAR:
            parca.append(_kontur_mesh(_yuvarlak_dikdortgen(x, 0.05, 1.07, 1.88, 0.22), sag))
        if sag:
            for x in KARGO:
                parca.append(_kontur_mesh(_yuvarlak_dikdortgen(x, -1.75, 2.7, 1.55, 0.12), sag, 0.025))
    return _birlestir(*parca)


def m_ek_yerleri():
    """uretim ek yeri halkalari (cok ince, boya tonunda koyu)."""
    parca = []
    for x in (19.6, 6.8, -11.2):
        pn = [yuzey(x, th) for th in np.linspace(0, 2 * math.pi, 160)]
        parca.append(_yuzey_serit(pn, 0.016, 0.004))
    return _birlestir(*parca)


def pencere_konumlari():
    """(x, sag) listesi: kapilardan 0,75 m uzak, 0,53 m aralik."""
    out = []
    x = 19.9
    while x > -17.4:
        if all(abs(x - k) > 0.95 for k in KAPILAR):
            out.append(x)
        x -= 0.53
    return out


PEN_Y = 0.42


def _th_z(x, z):
    """ust yuzeyde |z| genisligine karsilik gelen aci (0..pi/2)."""
    c, h, w = kesit(x)
    q = max(0.0, min(0.999, abs(z) / w))
    return math.acos(q ** (NSE / 2))


def _cam_yamasi(x0, x1, a0, a1, kip, sag, n=14, ofs=0.03):
    """govde yuzeyinde kavisli cam paneli. kip 'z': a = ust yuzeyde |z|/w orani (on cam); 'y': a = mutlak y (yan)."""
    P = np.zeros((n, n, 3))
    for i, x in enumerate(np.linspace(x0, x1, n)):
        c, h, w = kesit(x)
        for j, a in enumerate(np.linspace(a0, a1, n)):
            if kip == "z":
                th = _th_z(x, a * w)
                th = th if sag else math.pi - th
            else:
                th = _th_y(x, a, sag)
            p, nn = yuzey(x, th)
            P[i, j] = p + nn * ofs
    ref = np.array([(x, kesit(x)[0], 0.0) for x in np.linspace(x0, x1, n)])
    return _izgara(P, sar=False, dis=ref)


def m_kokpit():
    """6 panel: 2 on cam (burnun on yuzunde), her yanda 2 yan cam; alt kenarlar ortak esik hizasinda."""
    parca = []
    for sag in (True, False):
        parca.append(_cam_yamasi(27.45, 28.2, 0.05, 0.74, "z", sag))
        parca.append(_cam_yamasi(26.45, 27.3, 1.22, 1.95, "y", sag))
        parca.append(_cam_yamasi(25.55, 26.3, 1.22, 2.02, "y", sag))
    return _birlestir(*parca)


# ----------------------------------------------------------------- kanat profili ve loft
def _profil(c0, c1, n=22, tc=0.12, m=0.022, p=0.4):
    xs = c0 + (c1 - c0) * (0.5 - 0.5 * np.cos(np.linspace(0, math.pi, n)))
    yt = 5 * tc * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    yc = np.where(xs < p, m / p ** 2 * (2 * p * xs - xs ** 2), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xs - xs ** 2))
    up = np.stack([xs, yc + yt], 1)[::-1]
    lo = np.stack([xs, yc - yt], 1)
    if c0 <= 1e-6:
        lo = lo[1:]
    loop = np.concatenate([up, lo], 0)
    if c1 >= 1 - 1e-6:
        loop = loop[:-1]
    return loop


def _loft(istasyonlar, c0, c1, n=22, kapak=True):
    """istasyonlar: [(le (3,), kord, kord_yon (3,), kalinlik_yon (3,), tc, burulma)] -> mesh."""
    P = []
    ref = []
    for (le, kord, cd, td, tc, bur) in istasyonlar:
        lp = _profil(c0, c1, n, tc)
        cd = np.asarray(cd, float)
        td = np.asarray(td, float)
        ca, sa = math.cos(bur), math.sin(bur)
        cdr, tdr = cd * ca + td * sa, -cd * sa + td * ca
        pts = np.asarray(le, float) + kord * (lp[:, :1] * cdr + lp[:, 1:2] * tdr)
        P.append(pts)
        ref.append(pts.mean(0))
    P = np.array(P)
    m = _izgara(P, sar=True, dis=np.array(ref))
    if not kapak:
        return m
    sp = np.asarray(istasyonlar[-1][0], float) - np.asarray(istasyonlar[0][0], float)
    sp /= np.linalg.norm(sp) + 1e-12
    return _birlestir(m, _kapak(P[0], -sp), _kapak(P[-1], sp))


TAN_OK = math.tan(math.radians(33))
DIH = math.tan(math.radians(6))


def kanat_plan(z):
    """|z| -> (hucum x, firar x, y, t/c, burulma)."""
    z = abs(z)
    if z <= 30.0:
        xle = 5.6 - TAN_OK * max(z - 2.9, 0.0)
        if z <= 10.2:
            xte = -6.2
        else:
            xte = -6.2 + ((5.6 - TAN_OK * 27.1 - 2.1) + 6.2) * (z - 10.2) / 19.8
        tc = 0.145 + (0.105 - 0.145) * min(max(z - 2.9, 0) / 27.1, 1)
    else:
        u = min((z - 30.0) / 1.8, 1.0)
        xle = (5.6 - TAN_OK * 27.1) - 3.2 * u ** 1.2
        xte = (5.6 - TAN_OK * 27.1 - 2.1) - 1.5 * u
        tc = 0.105 - 0.03 * u
    y = -1.75 + max(z - 2.9, 0.0) * DIH + (0.0 if z <= 30 else 0.25 * ((z - 30) / 1.8) ** 2)
    bur = math.radians(2.5 - 3.5 * min(max(z - 2.9, 0) / 27.1, 1))
    return xle, xte, y, tc, bur


def _kanat_ist(z, sg):
    xle, xte, y, tc, bur = kanat_plan(z)
    return ((xle, y, sg * z), xle - xte, (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), tc, bur)


# kanat acikligi boyunca bolumler: (z0, z1, firar kesimi) ; kesim < 1 ise arkada hareketli yuzey
KANAT_BOL = [(2.0, 3.3, 1.0), (3.3, 10.0, 0.72), (10.0, 10.6, 1.0), (10.6, 21.4, 0.73), (21.4, 22.0, 1.0),
             (22.0, 27.6, 0.76), (27.6, 30.0, 1.0), (30.0, 31.8, 1.0)]
HAREKETLI = [("flap_ic", 3.3, 10.0, 0.72), ("flap_dis", 10.6, 21.4, 0.73), ("aileron", 22.0, 27.6, 0.76)]


def _zler(z0, z1, adim=1.6):
    n = max(2, int(math.ceil((z1 - z0) / adim)) + 1)
    return np.linspace(z0, z1, n)


def m_kanat(sg, parca="ana"):
    out = []
    for (z0, z1, kes) in KANAT_BOL:
        zs = _zler(z0, z1)
        if parca == "ana":
            out.append(_loft([_kanat_ist(z, sg) for z in zs], 0.065, kes, 18))
        elif parca == "hucum":
            out.append(_loft([_kanat_ist(z, sg) for z in zs], 0.0, 0.0651, 12))
    return _birlestir(*out)


def m_hareketli(sg, ad):
    for (a, z0, z1, kes) in HAREKETLI:
        if a == ad:
            zs = _zler(z0 + 0.05, z1 - 0.05)
            return _loft([_kanat_ist(z, sg) for z in zs], kes + 0.006, 1.0, 14)


def mentese(sg, ad):
    for (a, z0, z1, kes) in HAREKETLI:
        if a == ad:
            pts = []
            for z in (z0, z1):
                xle, xte, y, tc, bur = kanat_plan(z)
                c = xle - xte
                pts.append(np.array((xle - c * kes, y + 0.01 * c, sg * z)))
            return pts


def _ust_nokta(z, frac, sg):
    xle, xte, y, tc, bur = kanat_plan(z)
    c = xle - xte
    lp = _profil(frac - 1e-4, frac + 1e-4, 3, tc)
    up = lp[0]                       # ust yuzey (dongunun basi = ust, c1 ucu)
    ca, sa = math.cos(bur), math.sin(bur)
    cdr = np.array((-1.0, 0, 0)) * ca + np.array((0, 1.0, 0)) * sa
    tdr = -np.array((-1.0, 0, 0)) * sa + np.array((0, 1.0, 0)) * ca
    p = np.array((xle, y, sg * z)) + c * (up[0] * cdr + up[1] * tdr)
    return p, tdr


def m_kanat_cizgileri(sg):
    """slat ve spoiler ek yerleri (ust yuzey), spoiler panel ayrimlari."""
    parca = []
    for frac, z0, z1 in ((0.13, 3.0, 29.5), (0.6, 3.4, 9.9), (0.6, 10.7, 21.3)):
        pn = []
        for z in np.linspace(z0, z1, 40):
            p, n = _ust_nokta(z, frac, sg)
            pn.append((p, n))
        parca.append(_yuzey_serit(pn, 0.03, 0.01))
    for z in list(np.linspace(3.4, 9.9, 3)) + list(np.linspace(10.7, 21.3, 5)):
        xle, xte, y, tc, bur = kanat_plan(z)
        pn = []
        for f in np.linspace(0.6, 0.72, 5):
            pn.append(_ust_nokta(z, f, sg))
        parca.append(_yuzey_serit(pn, 0.03, 0.01))
    return _birlestir(*parca)


# ----------------------------------------------------------------- kuyruk
def _dikey_ist(y):
    u = (y - 2.3) / 10.9
    xle = -20.8 - 0.84 * (y - 2.3)
    kord = 9.0 + (3.2 - 9.0) * u
    return ((xle, y, 0.0), kord, (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.11, 0.0)


def m_dikey(parca="ana"):
    ys = np.linspace(2.3, 13.2, 9)
    if parca == "ana":
        ys2 = np.linspace(3.2, 12.7, 8)
        b = _loft([_dikey_ist(y) for y in ys2], 0.0, 0.69, 18)
        ys3 = np.linspace(12.6, 13.2, 3)
        c = _loft([_dikey_ist(y) for y in ys3], 0.0, 1.0, 18)
        d = _loft([_dikey_ist(y) for y in np.linspace(2.3, 3.25, 3)], 0.0, 1.0, 18)
        return _birlestir(b, c, d)
    ys2 = np.linspace(3.3, 12.55, 8)
    return _loft([_dikey_ist(y) for y in ys2], 0.696, 1.0, 12)


def _yatay_ist(z, sg):
    u = (z - 1.0) / 9.6
    xle = -24.0 - 0.75 * (z - 1.0)
    kord = 5.6 + (2.0 - 5.6) * u
    y = 1.2 + (z - 1.0) * math.tan(math.radians(7))
    return ((xle, y, sg * z), kord, (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 0.10, 0.0)


def m_yatay(sg, parca="ana"):
    if parca == "ana":
        a = _loft([_yatay_ist(z, sg) for z in np.linspace(1.0, 1.85, 2)], 0.0, 1.0, 16)
        b = _loft([_yatay_ist(z, sg) for z in np.linspace(1.8, 10.25, 7)], 0.0, 0.7, 16)
        c = _loft([_yatay_ist(z, sg) for z in np.linspace(10.2, 10.6, 2)], 0.0, 1.0, 16)
        return _birlestir(a, b, c)
    return _loft([_yatay_ist(z, sg) for z in np.linspace(1.9, 10.15, 7)], 0.706, 1.0, 12)


# ----------------------------------------------------------------- motor
NASEL_PROFIL = [(1.30, -0.2), (1.45, 0.6), (1.70, 2.0), (1.90, 3.8), (1.96, 5.0), (1.90, 6.3), (1.80, 6.95),
                (1.70, 7.18), (1.60, 7.22), (1.53, 7.08), (1.50, 6.7), (1.50, 6.0)]


def m_fan(n=22, r0=0.52, r1=1.49, kord=0.42):
    out = []
    rs = np.linspace(r0, r1, 9)
    ss = np.linspace(-0.5, 0.5, 5)
    for b in range(n):
        ph = 2 * math.pi * b / n
        for kal in (-0.006, 0.006):
            P = np.zeros((len(rs), len(ss), 3))
            for i, r in enumerate(rs):
                beta = math.radians(62 - 36 * (r - r0) / (r1 - r0))
                c = kord * (0.8 + 0.4 * (r - r0) / (r1 - r0))
                for j, s in enumerate(ss):
                    ax = s * c * math.cos(beta)             # eksen yonu (y)
                    tg = s * c * math.sin(beta) + kal
                    P[i, j] = (r * math.cos(ph) - tg * math.sin(ph), ax, r * math.sin(ph) + tg * math.cos(ph))
            m = _izgara(P, sar=False)
            if kal < 0:
                m[:, 3:6] *= -1
            out.append(m)
    return _birlestir(*out)


GOV = ("na_ucak_govde_ust", m_govde_ust)
GOV_ALT = ("na_ucak_govde_alt", m_govde_alt)
KAPI_M = ("na_ucak_kapi", m_kapilar)
EK_M = ("na_ucak_ek", m_ek_yerleri)
KOKPIT_M = ("na_ucak_kokpit", m_kokpit)
NASEL_M = ("na_ucak_nasel", lambda: m_lathe(NASEL_PROFIL, 64))
LIP_M = ("na_ucak_lip", lambda: m_torus(1.0, 0.055, 64, 10))
FAN_M = ("na_ucak_fan", m_fan)
KONI_M = ("na_ucak_koni", lambda: m_lathe([(0.56, 5.85), (0.54, 6.15), (0.42, 6.55), (0.22, 6.85), (0.0, 6.98)], 32))
CEKIRDEK_M = ("na_ucak_cekirdek", lambda: m_lathe([(1.05, 0.3), (0.98, -0.4), (0.86, -1.0), (0.74, -1.45)], 48))
EGZOZ_M = ("na_ucak_egzoz", lambda: m_lathe([(0.0, -2.55), (0.28, -2.15), (0.5, -1.6), (0.58, -1.3), (0.6, -0.9)], 32))
DISK_M = ("na_ucak_disk", lambda: m_lathe([(0.0, 0.0), (1.0, 0.0)], 48))
TEKER_M = ("na_ucak_teker", lambda: m_lathe([(0.3, -0.3), (0.62, -0.28), (0.66, -0.15), (0.66, 0.15), (0.62, 0.28),
                                              (0.3, 0.3)], 32, cap0=True, cap1=True))


def _pilon(sg):
    from scipy.spatial import ConvexHull
    z = sg * 9.7
    pts = []
    for (x, y) in ((6.0, -1.55), (4.6, -1.2), (0.6, -1.05), (-1.8, -1.0), (-1.0, -1.65), (2.0, -1.62)):
        for dz in (-0.32, 0.32):
            pts.append((x, y, z + dz))
    v = np.array(pts)
    hull = ConvexHull(v)
    c0 = v.mean(0)
    tris = []
    for f in hull.simplices:
        a, b, c = v[f[0]], v[f[1]], v[f[2]]
        nn = np.cross(b - a, c - a)
        nn /= np.linalg.norm(nn) + 1e-9
        if np.dot(nn, a - c0) < 0:
            b, c = c, b
            nn = -nn
        for q in (a, b, c):
            tris.append((*q, *nn))
    return np.array(tris, np.float32)


MOTOR_Z, MOTOR_Y, MOTOR_X = 9.7, -3.35, -0.2


def _eksen_don(p0, p1, aci):
    """p0-p1 ekseni etrafinda aci kadar donme (4x4)."""
    k = np.asarray(p1, float) - np.asarray(p0, float)
    k /= np.linalg.norm(k) + 1e-12
    K = np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0)))
    Rm = np.eye(3) + math.sin(aci) * K + (1 - math.cos(aci)) * K @ K
    M = np.eye(4)
    M[:3, :3] = Rm
    M[:3, 3] = np.asarray(p0, float) - Rm @ np.asarray(p0, float)
    return M


def ucak(S, T, t=0.0, flap=0.0, aileron=0.0, teker=0.0, isik=1.0, buhar=0.0, fan_hiz=2.5, ayrinti=True):
    """S'e ucagi ekler. T: 4x4 (konum, yon, istege bagli olcek). flap / aileron derece (asagi +)."""
    T = np.asarray(T, float)
    S.add(GOV, T, BOYA)
    S.add(GOV_ALT, T, GOBEK)
    S.add(KOKPIT_M, T, CAM)
    if ayrinti:
        S.add(KAPI_M, T, KAPI)
        S.add(EK_M, T, CIZGI)
        # pencereler: yuvarlatilmis (elips disk), yuzeyin hafif disinda
        for sag in (True, False):
            for x in pencere_konumlari():
                th = _th_y(x, PEN_Y, sag)
                p, n = yuzey(x, th)
                M = np.eye(4)
                yax = n                                     # disk ekseni (CYL y) = yuzey normali
                xax = np.array((1.0, 0, 0)) - n * n[0]
                xax /= np.linalg.norm(xax)
                zax = np.cross(xax, yax)
                M[:3, 0], M[:3, 1], M[:3, 2] = xax * 0.125, yax * 0.012, zax * 0.185
                M[:3, 3] = p + n * 0.004
                S.add(CYL, T @ M, PENCERE)
            for x in KAPILAR:                               # kapi pencereleri
                th = _th_y(x, PEN_Y + 0.05, sag)
                p, n = yuzey(x, th)
                M = np.eye(4)
                xax = np.array((1.0, 0, 0)) - n * n[0]
                xax /= np.linalg.norm(xax)
                zax = np.cross(xax, n)
                M[:3, 0], M[:3, 1], M[:3, 2] = xax * 0.12, n * 0.012, zax * 0.17
                M[:3, 3] = p + n * 0.006
                S.add(CYL, T @ M, PENCERE)
    # kanat-govde fairingi
    S.add(SPH, T @ TRS((-0.8, -2.25, 0.0), s=(15.5, 1.95, 3.12)), GOBEK)
    for sg in (-1, 1):
        S.add(("na_ucak_kanat_%d" % sg, lambda sg=sg: m_kanat(sg, "ana")), T, KANAT)
        S.add(("na_ucak_hucum_%d" % sg, lambda sg=sg: m_kanat(sg, "hucum")), T, HUCUM)
        if ayrinti:
            S.add(("na_ucak_kcizgi_%d" % sg, lambda sg=sg: m_kanat_cizgileri(sg)), T, CIZGI)
        for (ad, z0, z1, kes) in HAREKETLI:
            ang = math.radians(flap if ad.startswith("flap") else aileron * sg)
            p0, p1 = mentese(sg, ad)
            M = _eksen_don(p0, p1, -ang * sg) if ang else np.eye(4)
            S.add(("na_ucak_%s_%d" % (ad, sg), lambda sg=sg, ad=ad: m_hareketli(sg, ad)), T @ M, KANAT)
        for z in (6.2, 12.5, 16.6, 20.6):                   # flap ray fairingleri
            xle, xte, y, tc, bur = kanat_plan(z)
            S.add(SPH, T @ TRS((xte + 0.4, y - 0.42, sg * z), s=(2.6, 0.42, 0.34)), KANAT_ALT)
        # yatay stabilize + irtifa dumeni
        S.add(("na_ucak_yatay_%d" % sg, lambda sg=sg: m_yatay(sg, "ana")), T, KANAT)
        S.add(("na_ucak_irtifa_%d" % sg, lambda sg=sg: m_yatay(sg, "dumen")), T, KANAT)
        # motor
        R = rz(-math.pi / 2)
        E = T @ TRS((MOTOR_X, MOTOR_Y, sg * MOTOR_Z), R)
        S.add(NASEL_M, E, NASEL)
        S.add(LIP_M, E @ TRS((0, 7.17, 0), s=(1.6, 1.0, 1.6)), LIP)
        S.add(DISK_M, E @ TRS((0, 5.8, 0), s=(1.5, 1.0, 1.5)), COK_KOYU)
        S.add(FAN_M, E @ TRS((0, 6.0, 0), ry(2 * math.pi * fan_hiz * t * sg)), FAN)
        S.add(KONI_M, E, KONI)
        S.add(CEKIRDEK_M, E, GRI_METAL)
        S.add(DISK_M, E @ TRS((0, 0.05, 0), s=(1.28, 1.0, 1.28)), COK_KOYU)
        S.add(EGZOZ_M, E, EGZOZ)
        S.add(("na_ucak_pilon_%d" % sg, lambda sg=sg: _pilon(sg)), T, BOYA)
    S.add(("na_ucak_dikey", lambda: m_dikey("ana")), T, BOYA)
    S.add(("na_ucak_dumen", lambda: m_dikey("dumen")), T, BOYA)
    if teker > 0.01:
        _teker(S, T, teker)
    if isik > 0:
        _isiklar(S, T, t, isik)
    if buhar > 0:
        _buhar(S, T, t, buhar)


def _teker(S, T, k):
    h = 2.2 * k
    for (x, z, ikili) in ((22.0, 0.0, True), (-2.4, 5.4, False), (-2.4, -5.4, False)):
        y0 = -RY + 0.4 if x > 0 else -4.0
        S.add(CYL, T @ TRS((x, y0 - h / 2, z), s=(0.18, h, 0.18)), GRI_METAL)
        if ikili:
            for dz in (-0.42, 0.42):
                S.add(TEKER_M, T @ TRS((x, y0 - h - 0.1, z + dz), rx(math.pi / 2), (0.75, 0.28, 0.75)), LASTIK)
        else:
            S.add(BOX, T @ TRS((x, y0 - h - 0.05, z), s=(3.4, 0.2, 0.25)), GRI_METAL)
            for dx in (-1.45, 1.45):
                for dz in (-0.75, 0.75):
                    S.add(TEKER_M, T @ TRS((x + dx, y0 - h - 0.25, z + dz), rx(math.pi / 2), (1.0, 0.42, 1.0)), LASTIK)


from gercekci import BOX  # noqa: E402


def _nokta(T, p):
    return tuple((T @ np.array((*p, 1.0)))[:3])


def _olcek(T):
    return float(np.linalg.norm(T[:3, 0]))


def _isiklar(S, T, t, k):
    s = _olcek(T)
    xle, xte, y, tc, bur = kanat_plan(31.8)
    uc_y = y + 0.05
    flas = ((t % 1.2) < 0.05) or (0.14 < (t % 1.2) < 0.19)
    don = ((t + 0.4) % 1.0) < 0.14
    lamba = [((xle - 0.6, uc_y, -31.75), (3.0, 0.08, 0.06), 0.11, 0.5, (1.0, 0.15, 0.12), 0.22),
             ((xle - 0.6, uc_y, 31.75), (0.08, 3.0, 0.35), 0.11, 0.5, (0.25, 1.0, 0.45), 0.22)]
    if flas:
        lamba += [((xte + 0.4, uc_y, -31.7), (14, 14, 15), 0.1, 1.6, (1.0, 1.0, 1.0), 0.55),
                  ((xte + 0.4, uc_y, 31.7), (14, 14, 15), 0.1, 1.6, (1.0, 1.0, 1.0), 0.55),
                  ((XS + 0.05, kesit(XS)[0], 0.0), (10, 10, 11), 0.1, 1.3, (1.0, 1.0, 1.0), 0.45)]
    else:
        lamba += [((XS + 0.05, kesit(XS)[0], 0.0), (1.2, 1.2, 1.2), 0.08, 0.5, (1.0, 1.0, 1.0), 0.15)]
    if don:
        lamba += [((2.0, RY + 0.08, 0.0), (6.0, 0.3, 0.2), 0.12, 1.2, (1.0, 0.2, 0.15), 0.45),
                  ((-3.5, -4.22, 0.0), (6.0, 0.3, 0.2), 0.12, 1.2, (1.0, 0.2, 0.15), 0.45)]
    for (p, emi, r, hal, hc, ha) in lamba:
        S.add(SPH, T @ TRS(p, s=r), Mat((1, 1, 1), 0.4, emi=tuple(e * k for e in emi), cast=False))
        S.particle(_nokta(T, p), hal * s, (*hc, ha * k), kind=0, add=True)


def _buhar(S, T, t, k, V=230.0):
    """kanat ucu girdap buhari: uctan geriye ince, soluk iz (ucak cercevesinde akar)."""
    s = _olcek(T)
    xle, xte, y, tc, bur = kanat_plan(31.8)
    ara = 1.6
    faz = (V * t) % ara
    for sg in (-1, 1):
        for i in range(70):
            d = i * ara + faz
            a = k * 0.055 * math.exp(-d / 60.0) * min(1.0, d / 4.0)
            p = (xte - d, y - 0.05 - d * 0.004, sg * (31.6 - d * 0.01))
            S.particle(_nokta(T, p), (0.5 + d * 0.025) * s, (0.95, 0.97, 1.0, a), kind=1, seed=i * 0.31, rot=i)
