"""Santral / yapi cevresi doldurma (KALITE=2, 2026-11-28 kullanici karari: uzak/genis planda yapi cevresi bos
birakilmaz). Yalnizca KALITE=2 yollarindan cagrilir; KALITE'siz ciktiyi etkilemez.

    cevre_doldur(S, merkez, yaricap, tohum, tur, goz=None, t=0.0, gol=None, gorus=(), bos=(), pompa=None)

  merkez : ana yapinin (koruma kabi ya da kule) taban merkezi, (x, y, z) metre
  yaricap: bu yaricap icinde arazi DUZ kalir (saha); disinda hafif inip cikan zemin, ormanlar, tarlalar
  tohum  : yerlesim tohumu (ayni tohum -> ayni saha; mesh onbellek anahtarlari buna bagli)
  tur    : "santral_gunduz" | "santral_gece" | "kule_gunduz" | "kule_gece" | "bina_gunduz" | "bina_gece"
           santral_*: tam saha altyapisi (yollar, otopark, cevre citi + kapi, salt sahasi, enerji nakil hatlari,
           idari bina, depolar, su tanklari, boru kopruleri, aydinlatma); kule_/bina_*: arazi + bitki + servis yolu
  goz    : o anki kamera konumu (LOD secimi: yakin karolar ayrintili agac, uzaklar sade)
  gol    : (cx, cz, yari_x, yari_z) sogutma suyu golu (dunya koordinati); kiyi, kum/tas, su alma yapisi
  gorus  : [(goz, hedef), ...] videodaki kamera bakis cizgileri; bu cizgileri kesen agac/cali konmaz
           (ana yapinin onu kapanmaz)
  bos    : [(x, z, r), ...] ek bos birakilacak daireler (dunya)
  pompa  : (x, z) varsa gol suyu pompa evi konumu (su alma yapisi buna baglanir); yoksa cevre kendisi koyar

Yerlesim koordinatlari genel tip PWR sahasina goredir (koruma kabi merkezde; turbin binasi +x, kule -z, gol -x).
Belirli gercek bir santral taklit edilmez. Olcek metre. Tekrarlanan her sey (agac, cit, direk, arac, kafes direk,
tas, cali, cim) birlesik ya da ornekli (instanced) mesh; karo + LOD. Zemin malzemeleri ZEMIN_MAT kuralina uyar
(koyu, tam puruzlu, metal yok)."""
import math
import os
import hashlib
import numpy as np
from gercekci import *
import santral

# ----------------------------------------------------------------- malzemeler (hepsi mat; parlama yok)
ZEMIN = Mat(srgb((56, 56, 58)), 1.0, 0.0, pat="beton", scale=0.35)          # = dikey_kit.ZEMIN_MAT
ASFALT = ZEMIN.but(pat="asfalt", scale=1.0)
CAKIL = Mat(srgb((74, 72, 68)), 1.0, 0.0, pat="toprak", scale=0.6)
CIM_A = Mat(srgb((62, 78, 44)), 1.0, pat="cim", scale=0.15)
CIM_B = Mat(srgb((74, 84, 46)), 1.0, pat="cim", scale=0.12)                 # acik, kuru tarla
CIM_C = Mat(srgb((52, 68, 40)), 1.0, pat="cim", scale=0.12)                 # koyu cayir
TARLA = Mat(srgb((82, 74, 62)), 1.0, pat="toprak", scale=0.25)              # surulmus tarla
KUM = Mat(srgb((120, 108, 86)), 1.0, pat="toprak", scale=0.5)
TAS = Mat(srgb((96, 94, 90)), 0.95, pat="beton", scale=0.8)
CIZGI = Mat(srgb((150, 150, 140)), 0.95, pat="asfalt", scale=1.0)           # yol serit cizgisi (parlak degil)
CIZGI_S = Mat(srgb((150, 128, 50)), 0.95, pat="asfalt", scale=1.0)
GALV = Mat(srgb((132, 136, 140)), 0.55, 0.7, pat="fircali", scale=2.0)
CELIK_K = Mat(srgb((70, 72, 76)), 0.6, 0.8)
IZOLATOR = Mat(srgb((120, 70, 52)), 0.5, 0.0, pat="seramik", scale=2.0)
TRAFO = Mat(srgb((92, 100, 96)), 0.6, 0.2, pat="boya", scale=1.0)
BETON = Mat(srgb((150, 146, 138)), 0.92, pat="beton", scale=0.35)
GOVDE = Mat(srgb((70, 56, 42)), 1.0, pat="ahsap", scale=1.0)
YAPRAK = [Mat(srgb(c), 1.0, pat="cim", scale=0.4) for c in ((30, 44, 30), (36, 50, 32), (46, 60, 34), (56, 66, 38))]
CALI = Mat(srgb((34, 46, 28)), 1.0, pat="cim", scale=0.6)
OT = Mat(srgb((46, 56, 34)), 1.0, pat="cim", scale=0.5)
ARAC_RENK = [(0.55, 0.05, 0.05), (0.75, 0.75, 0.78), (0.08, 0.1, 0.2), (0.35, 0.36, 0.38), (0.9, 0.9, 0.88),
             (0.12, 0.22, 0.4)]
KABAN = Mat(srgb((60, 60, 62)), 0.4, 0.0)

ACIK = Q2 and os.environ.get("KALITE_CEVRE", "1") != "0"      # KALITE_CEVRE=0: 1. asama gorunumu (karsilastirma)
_C = {}          # yerlesim onbellegi (surec basina bir kez hesaplanir; her alt ornekte yalniz ogeler eklenir)


# ================================================================= gurultu ve arazi
def vnoise(x, z, seed):
    """deger gurultusu, numpy dizileri; 0..1."""
    x = np.asarray(x, np.float64)
    z = np.asarray(z, np.float64)
    ix, iz = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fz = x - ix, z - iz
    ux, uz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a = _hv(ix, iz, seed)
    b = _hv(ix + 1, iz, seed)
    c = _hv(ix, iz + 1, seed)
    d = _hv(ix + 1, iz + 1, seed)
    return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz


def _hv(ix, iz, seed):
    h = (ix * 374761393 + iz * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def fbm(x, z, seed, oct=4, f=1.0):
    s, a, n = 0.0, 0.5, 0.0
    for k in range(oct):
        s = s + a * vnoise(x * f, z * f, seed + 17 * k)
        n += a
        a *= 0.5
        f *= 2.03
    return s / n


def _sm(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


class Arazi:
    """yukseklik alani: saha (yaricap) icinde 0; disarida yumusak tepeler; gol icinde cukur."""

    def __init__(self, merkez, yaricap, tohum, gol=None):
        self.c = np.asarray(merkez, float)
        self.R = float(yaricap)
        self.seed = int(tohum)
        self.gol = gol

    def gol_d(self, x, z):
        """gol kiyisina isaretli uzaklik (m; <0 icerde). superelips + gurultulu kiyi."""
        if self.gol is None:
            return np.full(np.shape(x), 1e4)
        cx, cz, ax, az = self.gol
        ax, az = ax * 0.94, az * 0.94
        dx, dz = (np.asarray(x) - cx) / ax, (np.asarray(z) - cz) / az
        r = (np.abs(dx) ** 4 + np.abs(dz) ** 4) ** 0.25
        wob = (fbm(np.asarray(x) / 60.0, np.asarray(z) / 60.0, self.seed + 5, 3) - 0.5) * 0.12
        return (r - 1.0 - wob) * min(ax, az)

    def h(self, x, z):
        x = np.asarray(x, np.float64)
        z = np.asarray(z, np.float64)
        dx, dz = x - self.c[0], z - self.c[2]
        r = np.sqrt(dx * dx + dz * dz)
        k = _sm((r - self.R) / 380.0)                       # saha kenarindan 380 m'de tam genlik
        k2 = _sm((r - self.R - 300.0) / 1400.0)
        n1 = fbm(x / 420.0, z / 420.0, self.seed, 4) - 0.45
        n2 = fbm(x / 1300.0, z / 1300.0, self.seed + 9, 3) - 0.4
        y = k * n1 * 34.0 + k2 * np.maximum(n2, -0.1) * 150.0
        y = np.maximum(y, k * -3.0)
        if self.gol is not None:
            g = self.gol_d(x, z)
            y = np.where(g < 40.0, y * _sm(g / 40.0), y)       # kiyiya yaklasinca tepeler soner
            y = y - _sm(-g / 25.0) * 4.5                         # kiyidan 25 m iceride tam derinlik
            y = np.where((g > 0) & (g < 12.0), np.maximum(y, 0.0), y)
        return y + self.c[1]

    def nrm(self, x, z, e=1.5):
        hx = (self.h(x + e, z) - self.h(x - e, z)) / (2 * e)
        hz = (self.h(x, z + e) - self.h(x, z - e)) / (2 * e)
        n = np.stack([-hx, np.ones_like(hx), -hz], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


def m_grid(A, cx, cz, half, step, hole=0.0, drop=0.0, mask=None, lift=0.0):
    """arazi karesi (yerel: merkez cx,cz -> 0,0). hole>0: |x|,|z|<hole olan hucreler atlanir.
    mask(x,z)->bool dizi: yalniz True hucreler (draped katman). y = h + lift - drop."""
    n = int(round(2 * half / step))
    xs = np.linspace(-half, half, n + 1)
    X, Z = np.meshgrid(xs, xs, indexing="ij")
    Y = A.h(X + cx, Z + cz) + lift - drop
    N = A.nrm(X + cx, Z + cz)
    i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    keep = np.ones(len(i), bool)
    if hole > 0:
        mx = (xs[i] + xs[i + 1]) / 2
        mz = (xs[j] + xs[j + 1]) / 2
        keep &= ~((np.abs(mx) < hole - step) & (np.abs(mz) < hole - step))
    if mask is not None:
        mx = (xs[i] + xs[i + 1]) / 2 + cx
        mz = (xs[j] + xs[j + 1]) / 2 + cz
        keep &= mask(mx, mz)
    i, j = i[keep], j[keep]
    P = np.stack([X, Y, Z], -1)
    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
    out = []
    for k in (0, 2, 1, 0, 3, 2):
        a, b = q[k]
        out.append(np.concatenate([P[a, b], N[a, b]], -1))
    tri = np.stack(out, 1).reshape(-1, 6)
    return tri.astype(np.float32)


# ================================================================= mesh birlestirme yardimcilari
def _xf(base, M):
    """base (n,6) yerel tris -> M (4x4) ile donusturulmus (n,6)."""
    p = base[:, :3] @ M[:3, :3].T + M[:3, 3]
    Ni = np.linalg.inv(M[:3, :3]).T
    n = base[:, 3:] @ Ni.T
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    return np.concatenate([p, n], 1)


def _xf_many(base, Ms):
    """ayni yerel mesh, cok donusum (k,4,4) -> (k*n,6). Donusumler olcek+donme+oteleme."""
    if len(Ms) == 0:
        return np.zeros((0, 6), np.float32)
    Ms = np.asarray(Ms, np.float64)
    R = Ms[:, :3, :3]
    p = np.einsum("kij,nj->kni", R, base[:, :3]) + Ms[:, None, :3, 3]
    Ni = np.transpose(np.linalg.inv(R), (0, 2, 1))
    n = np.einsum("kij,nj->kni", Ni, base[:, 3:])
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    return np.concatenate([p, n], 2).reshape(-1, 6)


def _cat(parts):
    parts = [p for p in parts if p is not None and len(p)]
    if not parts:
        return np.zeros((3, 6), np.float32)       # bos mesh yerine tek dejenere ucgen
    return np.concatenate(parts).astype(np.float32)


_BASE = {}


def _base(name):
    b = _BASE.get(name)
    if b is None:
        b = {
            "box": lambda: m_box(),
            "cyl8": lambda: m_cyl(8),
            "cyl6o": lambda: m_cyl(6, False),
            "cyl12": lambda: m_cyl(12),
            "cone9": lambda: _m_cone(9),
            "cone5": lambda: _m_cone(5),
            "sph85": lambda: m_sphere(8, 5),
            "sph64": lambda: m_sphere(6, 4),
            "blade": lambda: _m_blade(),
        }[name]().astype(np.float64)
        _BASE[name] = b
    return b


def _m_cone(seg):
    """taban yaricapi 1, y 0..1, kapali taban."""
    tris = []
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p0 = (math.cos(a0), 0.0, math.sin(a0))
        p1 = (math.cos(a1), 0.0, math.sin(a1))
        am = (a0 + a1) / 2
        n = norm((math.cos(am), 0.7, math.sin(am)))
        n0 = norm((math.cos(a0), 0.7, math.sin(a0)))
        n1 = norm((math.cos(a1), 0.7, math.sin(a1)))
        tris += [(*p0, *n0), (0, 1, 0, *n), (*p1, *n1)]
        tris += [(*p0, 0, -1, 0), (*p1, 0, -1, 0), (0, 0, 0, 0, -1, 0)]
    return np.array(tris, np.float32)


def _m_blade():
    """cim kumesi: 5 egik ince yaprak (yerel y 0..1)."""
    tris = []
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]]) * 0.08
        tip = d * 0.35 + np.array([0, 1.0, 0])
        n = norm(np.cross(s, tip))
        for q in (-s, s, tip):
            tris.append((*q, *n))
        for q in (s, -s, tip):
            tris.append((*q, *(-n)))
    return np.array(tris, np.float32)


def T4(pos=(0, 0, 0), R=None, s=1.0):
    return TRS(tuple(float(v) for v in pos), R, s)


# ================================================================= agaclar (karo + LOD)
def _tree_parts(kind, hgt, rot, lod):
    """tek agac: [(parca_adi, M)], parca 'gov' ya da 'tac'. kind 0 igne yaprakli, 1 yaprakli."""
    out = []
    Ry = ry(rot)
    if kind == 0:
        if lod == 0:
            out.append(("gov", "cyl8", TRS((0, hgt * 0.12, 0), Ry, (hgt * 0.022, hgt * 0.24, hgt * 0.022))))
            for k, (y0, rr, hh) in enumerate(((0.16, 0.30, 0.46), (0.40, 0.23, 0.38), (0.62, 0.15, 0.38))):
                out.append(("tac", "cone9", TRS((0, hgt * y0, 0), Ry, (hgt * rr, hgt * hh, hgt * rr))))
        else:
            out.append(("tac", "cone5", TRS((0, hgt * 0.1, 0), Ry, (hgt * 0.27, hgt * 0.9, hgt * 0.27))))
    else:
        if lod == 0:
            out.append(("gov", "cyl8", TRS((0, hgt * 0.22, 0), Ry, (hgt * 0.035, hgt * 0.44, hgt * 0.035))))
            for (ox, oy, oz, rr) in ((0, 0.62, 0, 0.34), (0.18, 0.52, 0.08, 0.26), (-0.14, 0.55, -0.12, 0.27),
                                     (0.02, 0.8, 0.05, 0.22)):
                c = Ry[:3, :3] @ np.array([ox, oy, oz]) * hgt
                out.append(("tac", "sph85", TRS(tuple(c), Ry, (hgt * rr, hgt * rr * 0.85, hgt * rr))))
        else:
            out.append(("tac", "sph64", TRS((0, hgt * 0.62, 0), Ry, (hgt * 0.36, hgt * 0.36, hgt * 0.36))))
    return out


class _Karo:
    __slots__ = ("key", "c", "trees", "bush", "grass", "kc")


def _yerlesim(A, merkez, yaricap, tohum, tur, gol, gorus, bos, yollar, R_out):
    """agac / cali / cim konumlari (dunya). Karolar: 250 m."""
    rng = np.random.default_rng(tohum)
    c = np.asarray(merkez, float)
    # aday noktalar: halka alaninda duzgun rastgele, yogunluk maskesi ile
    area = math.pi * (R_out ** 2 - yaricap ** 2)
    n_c = int(area / (115.0 if YESIL else 140.0))                                 # ~140 m2'ye bir aday (orman icinde 1/~150 m2 agac)
    rr = np.sqrt(rng.uniform((yaricap + 20) ** 2, R_out ** 2, n_c))
    aa = rng.uniform(0, 2 * math.pi, n_c)
    x = c[0] + np.cos(aa) * rr
    z = c[2] + np.sin(aa) * rr
    forest = fbm(x / 260.0, z / 260.0, tohum + 31, 4)
    hedge = np.abs(fbm(x / 140.0, z / 140.0, tohum + 41, 2) - 0.5)         # tarla sinirlari (ince seritler)
    dens = np.where(forest > 0.56, 0.9, 0.0) + np.where(hedge < 0.025, 0.5, 0.0) + 0.02
    dens *= _sm((rr - yaricap - 20) / 120.0)
    if YESIL and gol is not None:                    # kiyi agaclari (gol kenarinda seyrek sira)
        gd_ = A.gol_d(x, z)
        dens = dens + np.where((gd_ > 7.0) & (gd_ < 24.0) & (fbm(x / 90.0, z / 90.0, tohum + 61, 2) > 0.45), 0.35, 0.0)
    keep = rng.uniform(0, 1, n_c) < dens
    x, z, rr = x[keep], z[keep], rr[keep]
    # bos alanlar
    ok = np.ones(len(x), bool)
    if gol is not None:
        ok &= A.gol_d(x, z) > (7.0 if YESIL else 14.0)
    for (bx, bz, br) in bos:
        ok &= (x - bx) ** 2 + (z - bz) ** 2 > br * br
    for pts, w in yollar:
        ok &= _dist_poly(x, z, pts) > w * 0.5 + 6.0
    x, z = x[ok], z[ok]
    n = len(x)
    kind = (rng.uniform(0, 1, n) < np.where(fbm(x / 500.0, z / 500.0, tohum + 51, 2) > 0.5, 0.75, 0.3)).astype(int)
    hgt = np.where(kind == 0, rng.uniform(13, 24, n), rng.uniform(9, 17, n))
    rot = rng.uniform(0, 2 * math.pi, n)
    col = np.where(kind == 0, rng.integers(0, 2, n), 2 + rng.integers(0, 2, n))
    y = A.h(x, z) - 0.3
    # kamera bakis cizgileri: agac tepesi cizginin ustune cikiyorsa kaldir
    ok = np.ones(n, bool)
    for (e, tg) in gorus:
        e = np.asarray(e, float)
        tg = np.asarray(tg, float)
        d = tg - e
        L2 = d[0] ** 2 + d[2] ** 2 + 1e-9
        s = ((x - e[0]) * d[0] + (z - e[2]) * d[2]) / L2
        sc = np.clip(s, 0, 1)
        px, pz = e[0] + d[0] * sc, e[2] + d[2] * sc
        hd = np.sqrt((x - px) ** 2 + (z - pz) ** 2)
        yl = e[1] + d[1] * sc
        w = 30.0 + 0.06 * np.sqrt(L2) * sc
        blk = (hd < w) & (y + hgt * 1.1 > yl - 3.0) & (s > -0.05)
        near = (x - e[0]) ** 2 + (z - e[2]) ** 2 < 70.0 ** 2
        # alcak kamera: on plan (300 m, +-38 derece) bos; ana yapinin onu kapanmaz
        fw = math.atan2(d[0], d[2])
        da = np.abs((np.arctan2(x - e[0], z - e[2]) - fw + math.pi) % (2 * math.pi) - math.pi)
        on = (e[1] < 150.0) & ((x - e[0]) ** 2 + (z - e[2]) ** 2 < 300.0 ** 2) & (da < 0.66)
        ok &= ~(blk | near | on)
    T = dict(x=x[ok], z=z[ok], y=y[ok], kind=kind[ok], hgt=hgt[ok], rot=rot[ok], col=col[ok])
    # calilar: orman kenari ve saha kenari
    m = int(area / (1300.0 if YESIL else 2500.0))
    rr = np.sqrt(rng.uniform((yaricap * 0.75) ** 2, (yaricap + 700) ** 2, m))
    aa = rng.uniform(0, 2 * math.pi, m)
    bx = c[0] + np.cos(aa) * rr
    bz = c[2] + np.sin(aa) * rr
    okb = np.ones(m, bool)
    fo = fbm(bx / 260.0, bz / 260.0, tohum + 31, 4)                 # yalniz orman kenari ve tarla siniri boyunca
    he = np.abs(fbm(bx / 140.0, bz / 140.0, tohum + 41, 2) - 0.5)
    okb &= ((fo > 0.5) & (fo < (0.6 if YESIL else 0.58))) | (he < 0.04)
    if gol is not None:
        okb &= A.gol_d(bx, bz) > 6.0
    for (qx, qz, qr) in bos:
        okb &= (bx - qx) ** 2 + (bz - qz) ** 2 > qr * qr
    for pts, w in yollar:
        okb &= _dist_poly(bx, bz, pts) > w * 0.5 + 2.5
    for (e, tg) in gorus:
        fw = math.atan2(tg[0] - e[0], tg[2] - e[2])
        da = np.abs((np.arctan2(bx - e[0], bz - e[2]) - fw + math.pi) % (2 * math.pi) - math.pi)
        okb &= ~(((bx - e[0]) ** 2 + (bz - e[2]) ** 2 < 120.0 ** 2) & (da < 0.66) & (e[1] < 150.0))
        okb &= (bx - e[0]) ** 2 + (bz - e[2]) ** 2 > 25.0 ** 2
    B = dict(x=bx[okb], z=bz[okb], y=A.h(bx[okb], bz[okb]) - 0.2, s=rng.uniform(0.8, 2.2, okb.sum()))
    # cim kumeleri: saha kenarinda ve yol kenarinda yogun, kucuk
    g = 14000
    rr = np.sqrt(rng.uniform((yaricap * 0.55) ** 2, (yaricap + 500) ** 2, g))
    aa = rng.uniform(0, 2 * math.pi, g)
    gx = c[0] + np.cos(aa) * rr
    gz = c[2] + np.sin(aa) * rr
    okg = np.ones(g, bool)
    if gol is not None:
        okg &= A.gol_d(gx, gz) > 1.0
    for (qx, qz, qr) in bos:
        okg &= (gx - qx) ** 2 + (gz - qz) ** 2 > qr * qr
    for pts, w in yollar:
        okg &= _dist_poly(gx, gz, pts) > w * 0.5 + 0.6
    Gd = dict(x=gx[okg], z=gz[okg], y=A.h(gx[okg], gz[okg]), s=rng.uniform(0.35, 0.8, okg.sum()),
              r=rng.uniform(0, 6.28, okg.sum()))
    return T, B, Gd


def _dist_poly(x, z, pts):
    """noktalardan cokgen cizgiye (yatay) en kisa uzaklik."""
    x = np.asarray(x, float)
    z = np.asarray(z, float)
    d = np.full(x.shape, 1e9)
    for (a, b) in zip(pts[:-1], pts[1:]):
        ax, az = a[0], a[1]
        vx, vz = b[0] - ax, b[1] - az
        L2 = vx * vx + vz * vz + 1e-9
        s = np.clip(((x - ax) * vx + (z - az) * vz) / L2, 0, 1)
        d = np.minimum(d, np.hypot(x - ax - vx * s, z - az - vz * s))
    return d


KARO = 250.0


def _karolar(T, B, Gd, tohum):
    """agaclari karolara ayir: her karo icin (renk, lod) basina birlesik mesh kurucu."""
    kx = np.floor(T["x"] / KARO).astype(int)
    kz = np.floor(T["z"] / KARO).astype(int)
    out = {}
    for key in set(zip(kx.tolist(), kz.tolist())):
        sel = (kx == key[0]) & (kz == key[1])
        out[key] = np.nonzero(sel)[0]
    bkx = np.floor(B["x"] / KARO).astype(int)
    bkz = np.floor(B["z"] / KARO).astype(int)
    bsel = {}
    for key in set(zip(bkx.tolist(), bkz.tolist())):
        bsel[key] = np.nonzero((bkx == key[0]) & (bkz == key[1]))[0]
    gkx = np.floor(Gd["x"] / KARO).astype(int)
    gkz = np.floor(Gd["z"] / KARO).astype(int)
    gsel = {}
    for key in set(zip(gkx.tolist(), gkz.tolist())):
        gsel[key] = np.nonzero((gkx == key[0]) & (gkz == key[1]))[0]
    return out, bsel, gsel


def _tree_mesh(T, idx, cen, col, lod, part):
    """lod 0: ayrintili (govde + katmanli tac), 1: sade, 2: uzak (her iki agactan biri, 1,3 kat buyuk tac)."""
    groups = {}
    for n_, i in enumerate(idx):
        if T["col"][i] != col:
            continue
        if lod == 2 and (i % 2):
            continue
        P = TRS((T["x"][i] - cen[0], T["y"][i] - cen[1], T["z"][i] - cen[2]))
        hg = float(T["hgt"][i]) * (1.0 if lod < 2 else 1.25)
        for (pn, base, M) in _tree_parts(int(T["kind"][i]), hg, float(T["rot"][i]), min(lod, 1)):
            if pn != part:
                continue
            groups.setdefault(base, []).append(P @ M)
    return _cat([_xf_many(_base(b), Ms) for b, Ms in groups.items()])


def _bush_mesh(B, idx, cen):
    """cali: 3 duzensiz, ic ice gecen kucuk top (tek puruzsuz kubbe degil)."""
    Ms = []
    for i in idx:
        s = B["s"][i]
        for k, (ox, oz, f) in enumerate(((0, 0, 1.0), (0.55, 0.3, 0.7), (-0.4, 0.5, 0.65))):
            a = i * 1.3 + k * 2.1
            Ms.append(TRS((B["x"][i] - cen[0] + (ox * math.cos(a) - oz * math.sin(a)) * s,
                           B["y"][i] - cen[1] + s * 0.3 * f, B["z"][i] - cen[2] + (ox * math.sin(a) + oz * math.cos(a)) * s),
                          ry(a) @ rx(0.3 * k), (s * 0.8 * f, s * 0.6 * f, s * 0.75 * f)))
    return _cat([_xf_many(_base("sph64"), Ms)])


def _grass_mesh(Gd, idx, cen):
    Ms = [TRS((Gd["x"][i] - cen[0], Gd["y"][i] - cen[1] - 0.02, Gd["z"][i] - cen[2]), ry(Gd["r"][i]),
              (Gd["s"][i], Gd["s"][i] * 0.9, Gd["s"][i])) for i in idx]
    return _cat([_xf_many(_base("blade"), Ms)])


# ================================================================= saha altyapisi (birlesik mesh kuruculari)
class Kurucu:
    """parcalari malzeme basina biriktirir; sonra her malzeme icin tek mesh."""

    def __init__(self):
        self.g = {}

    def add(self, mat_key, base, M):
        self.g.setdefault(mat_key, {}).setdefault(base, []).append(np.asarray(M, np.float64))

    def tris(self, mat_key, arr):
        self.g.setdefault(mat_key, {}).setdefault("_raw", []).append(np.asarray(arr, np.float64))

    def box(self, mk, c, s, R=None):
        self.add(mk, "box", T4(c, R, s))

    def cyl(self, mk, a, b, r, base="cyl8"):
        self.add(mk, base, align(tuple(a), tuple(b), r))

    def build(self, mk):
        parts = []
        for base, Ms in self.g.get(mk, {}).items():
            if base == "_raw":
                parts += Ms
            else:
                parts.append(_xf_many(_base(base), Ms))
        return _cat(parts)


def _strip(A, pts, w, lift, step=6.0):
    """arazi uzerine serilmis serit (yol) mesh'i; pts dunya (x,z) cokgen cizgi."""
    P = []
    for (a, b) in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / step))
        for k in range(n):
            s = k / n
            P.append((a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s))
    P.append(tuple(pts[-1]))
    P = np.array(P, float)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    L_ = P + nrm * w / 2
    R_ = P - nrm * w / 2
    yL = A.h(L_[:, 0], L_[:, 1]) + lift
    yR = A.h(R_[:, 0], R_[:, 1]) + lift
    tris = []
    for i in range(len(P) - 1):
        q = [(L_[i, 0], yL[i], L_[i, 1]), (R_[i, 0], yR[i], R_[i, 1]), (R_[i + 1, 0], yR[i + 1], R_[i + 1, 1]),
             (L_[i + 1, 0], yL[i + 1], L_[i + 1, 1])]
        nn = norm(np.cross(np.subtract(q[2], q[0]), np.subtract(q[1], q[0])))
        if nn[1] < 0:
            nn = -nn
        for k in (0, 2, 1, 0, 3, 2):
            tris.append((*q[k], *nn))
    # her iki yon de gorunsun diye sarim: arka yuz ayiklama yok varsayimi; yine de normal yukari
    return np.array(tris, np.float64)


def _dashes(A, pts, lift, dash=3.0, gap=9.0, w=0.15, off=0.0):
    """kesikli serit cizgisi (kutular)."""
    Ms = []
    for (a, b) in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        ang = math.atan2(dx, dz)
        s = 0.0
        while s < L - dash:
            x = a[0] + dx * (s + dash / 2) - dz * off
            z = a[1] + dz * (s + dash / 2) + dx * off
            y = float(A.h(x, z)) + lift
            Ms.append(T4((x, y, z), ry(ang), (w, 0.04, dash)))
            s += dash + gap
    return Ms


def _resample(pts, step):
    out = []
    for (a, b) in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / step))
        for k in range(n):
            s = k / n
            out.append((a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s))
    out.append(tuple(pts[-1]))
    return out


def _bezier(p0, p1, p2, n=12):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]) for s in np.linspace(0, 1, n)]


def _fence_line(K, A, pts, h=2.6, post=3.0, mk_post="galv", mk_mesh="cit"):
    """cevre citi: direkler, ust/alt boru, dikenli tel kollari; panel (saydam) ayri malzeme."""
    P = _resample(pts, post)
    for i, (x, z) in enumerate(P):
        y = float(A.h(x, z))
        K.cyl(mk_post, (x, y, z), (x, y + h, z), 0.05, "cyl6o")
        if i % 2 == 0:
            K.cyl(mk_post, (x, y + h, z), (x, y + h + 0.45, z + 0.3), 0.025, "cyl6o")
    for (a, b) in zip(P[:-1], P[1:]):
        ya, yb = float(A.h(*a)), float(A.h(*b))
        for yy in (h - 0.05, 0.12):
            K.cyl(mk_post, (a[0], ya + yy, a[1]), (b[0], yb + yy, b[1]), 0.03, "cyl6o")
        for k in range(3):
            K.cyl(mk_post, (a[0], ya + h + 0.15 + k * 0.13, a[1] + 0.1 + k * 0.09),
                  (b[0], yb + h + 0.15 + k * 0.13, b[1] + 0.1 + k * 0.09), 0.008, "cyl6o")
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ang = math.atan2(b[0] - a[0], b[1] - a[1])
        K.box(mk_mesh, ((a[0] + b[0]) / 2, (ya + yb) / 2 + h / 2, (a[1] + b[1]) / 2), (0.02, h - 0.1, L), ry(ang))


def m_pylon_lattice(h=42.0):
    """kafes enerji nakil diregi (tek mesh; yerel: hat yonu +z, kollar x ekseninde). Dort ana dikme, capraz
    kafes, uc kol (her iki yanda), toprak teli tepeligi, izolator zincirleri. Cikis: (tris, baglanti noktalari)."""
    parts = []
    b0, b1 = 4.2, 1.1
    nl = 10
    lev = [h * 0.78 * k / nl for k in range(nl + 1)]

    def w(y):
        y = min(y, h * 0.78)
        return b0 + (b1 - b0) * (y / (h * 0.78)) ** 0.8
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts = [(sx * w(y), y, sz * w(y)) for y in lev] + [(sx * b1, h * 0.97, sz * b1)]
            for a, b in zip(pts[:-1], pts[1:]):
                parts.append(_xf(_base("cyl6o"), align(a, b, 0.14)))
    for k in range(nl):
        y0, y1 = lev[k], lev[k + 1]
        w0, w1 = w(y0), w(y1)
        for s in (-1, 1):
            parts.append(_xf(_base("cyl6o"), align((-w0, y0, s * w0), (w1, y1, s * w1), 0.05)))
            parts.append(_xf(_base("cyl6o"), align((w0, y0, s * w0), (-w1, y1, s * w1), 0.05)))
            parts.append(_xf(_base("cyl6o"), align((s * w0, y0, -w0), (s * w1, y1, w1), 0.05)))
            parts.append(_xf(_base("cyl6o"), align((s * w0, y0, w0), (s * w1, y1, -w1), 0.05)))
        for s in (-1, 1):
            parts.append(_xf(_base("cyl6o"), align((-w1, y1, s * w1), (w1, y1, s * w1), 0.05)))
            parts.append(_xf(_base("cyl6o"), align((s * w1, y1, -w1), (s * w1, y1, w1), 0.05)))
    att = []
    for ya, L in ((h * 0.6, 10.5), (h * 0.74, 12.5), (h * 0.88, 9.0)):
        for sx in (-1, 1):
            tip = (sx * L, ya, 0)
            for sz in (-1, 1):
                parts.append(_xf(_base("cyl6o"), align((sx * w(ya), ya - 1.4, sz * w(ya)), tip, 0.08)))
                parts.append(_xf(_base("cyl6o"), align((sx * w(ya), ya, sz * w(ya)), tip, 0.08)))
            parts.append(_xf(_base("cyl6o"), align(tip, (tip[0], ya - 3.2, 0), 0.12)))     # izolator zinciri
            for k in range(8):
                parts.append(_xf(_base("cyl8"), TRS((tip[0], ya - 0.5 - k * 0.34, 0), s=(0.22, 0.05, 0.22))))
            att.append((tip[0], ya - 3.2, 0.0))
    parts.append(_xf(_base("cyl6o"), align((-b1, h * 0.97, 0), (b1, h * 0.97, 0), 0.08)))
    for sx in (-1, 1):
        parts.append(_xf(_base("cyl6o"), align((sx * b1, h * 0.97, 0), (sx * 3.0, h, 0), 0.07)))
        att.append((sx * 3.0, h, 0.0))
    return np.concatenate(parts).astype(np.float32), att


def _catenary(a, b, sag, n=14):
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = []
    for s in np.linspace(0, 1, n):
        p = a + (b - a) * s
        p[1] -= sag * 4 * s * (1 - s)
        out.append(tuple(p))
    return out


def m_car_parts(cols):
    """park etmis araclar icin parca kurucular: govde (renk basina), cam, teker."""
    return None


# ================================================================= ana yerlesim
def _saha(A, c, tohum, santral_tur, gol, pompa, gece, R):
    """kalici (zamandan bagimsiz) saha yerlesimi. Donus: dict(meshler: [(anahtar, kurucu, Mat, M)], ogeler: [...],
    yollar: [(pts, w)], bos: [(x,z,r)], hareket: [...], isiklar: [...])."""
    cx, cy, cz = c
    K = Kurucu()
    yollar = []
    bos = []
    lamba = []            # (x, y, z) lamba basi
    rng = np.random.default_rng(tohum + 3)
    W_ = lambda x, z: (cx + x, cz + z)
    if santral_tur:
        # --- yollar (dunya xz) -----------------------------------------------------------
        y_ana = [W_(140, 40), W_(290, 40)] + _bezier(W_(330, 40), W_(520, 40), W_(640, 160), 10)[1:] + \
            [W_(900, 420), W_(1300, 640), W_(2200, 900)]
        y_guney = _bezier(W_(640, 160), W_(700, 300), W_(640, 520), 10) + [W_(560, 900), W_(520, 1600)]
        y_otopark = [W_(190, 44), W_(190, 74)]
        y_kule = [W_(-60, -160), W_(-60, -300), W_(10, -330), W_(200, -330)] if True else []
        y_depo = [W_(140, 40), W_(140, -150), W_(210, -150)]
        yollar += [(y_ana, 9.0), (y_guney, 8.0), (y_otopark, 7.0), (y_kule, 6.0), (y_depo, 7.0)]
        for pts, w in yollar:
            K.tris("asfalt", _strip(A, pts, w, 0.09))
        for pts, w in yollar[:2]:
            for M in _dashes(A, _resample(pts, 20.0), 0.13):
                K.add("cizgi", "box", M)
            for off in (-w / 2 + 0.35, w / 2 - 0.35):
                K.tris("cizgi", _strip(A, _offset(pts, off), 0.15, 0.115, 8.0))
        # --- otopark (idari binanin onu) ---------------------------------------------------
        ox, oz = cx + 190, cz + 104
        K.box("asfalt", (ox, cy + 0.08, oz), (110, 0.1, 56))
        for k in range(23):
            for row in (-1, 1):
                K.box("cizgi", (ox - 52 + k * 4.7, cy + 0.14, oz + row * 14), (0.12, 0.02, 5.2))
        K.box("cizgi", (ox, cy + 0.14, oz), (104, 0.02, 0.15))
        cars = []
        for k in range(22):
            for row in (-1, 1):
                if rng.uniform() < 0.62:
                    cars.append(((ox - 49.6 + k * 4.7, oz + row * 14.2), 0.0 if row < 0 else math.pi,
                                 int(rng.integers(0, len(ARAC_RENK)))))
        _cars(K, A, cars)
        for k in range(5):
            lamba.append((ox - 44 + k * 22, cy, oz))
        # --- idari bina, bekci kulubesi, depolar, atolye -----------------------------------
        binalar = [((cx + 190, cz + 160), 64, 14, 22, santral.PANEL_BEJ, 8),        # idari bina
                   ((cx + 312, cz + 26), 8, 4, 6, santral.PANEL, 2),                # guvenlik kulubesi
                   ((cx + 200, cz - 200), 70, 12, 34, santral.PANEL, 0),            # depo 1
                   ((cx + 200, cz - 262), 54, 10, 28, santral.PANEL_BEJ, 0),        # depo 2
                   ((cx + 120, cz - 270), 30, 8, 20, santral.BETON, 3)]             # atolye
        for (p, w, h, d, m, win) in binalar:
            bos.append((p[0], p[1], max(w, d) * 0.75 + 6))
        # --- cevre citi + guvenlik kapisi ------------------------------------------------
        x0, x1, z0, z1 = cx - 100, cx + 300, cz - 335, cz + 200
        kap = cz + 40
        cit = [[(x1, kap + 9), (x1, z1), (x0, z1), (x0, cz - 124)],            # bati: pompa evi citin parcasi
               [(x0, cz - 176), (x0, z0), (x1, z0), (x1, kap - 9)]]
        for pts in cit:
            _fence_line(K, A, pts)
        for s in (-1, 1):                                                             # kapi: bariyer + kolon
            K.box("beton", (x1, cy + 1.6, kap + s * 6.0), (0.8, 3.2, 0.8))
        K.box("bariyer", (x1, cy + 1.05, kap - 2.5), (0.15, 0.15, 6.4))
        K.box("beton", (x1 + 6, cy + 0.12, kap), (12, 0.25, 1.2))                     # orta ada
        K.box("galv", (x1 + 6, cy + 5.6, kap), (14, 0.5, 20))                          # kapi sundurmasi
        for (sx, sz) in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            K.cyl("galv", (x1 + 6 + sx * 6.5, cy, kap + sz * 9.5), (x1 + 6 + sx * 6.5, cy + 5.4, kap + sz * 9.5), 0.18)
        # --- salt sahasi (trafo merkezi) ------------------------------------------------
        sx0, sz0 = cx + 205, cz - 80                     # merkez; 100 x 80 m cakil
        K.box("cakil", (sx0, cy + 0.06, sz0), (100, 0.1, 80))
        bos.append((sx0, sz0, 62))
        _fence_line(K, A, [(sx0 - 52, sz0 - 42), (sx0 + 52, sz0 - 42), (sx0 + 52, sz0 + 42), (sx0 - 52, sz0 + 42),
                           (sx0 - 52, sz0 - 42)], h=2.4)
        out_pts = []
        for bay in range(4):                              # 4 fider, her biri: portal, kesici, ayirici, akim trafosu
            bz = sz0 - 30 + bay * 20
            for xx in (sx0 - 40, sx0 + 38):               # portal (kafes kiris)
                for s in (-1, 1):
                    K.box("galv", (xx, cy + 8, bz + s * 7), (0.6, 16, 0.6))
                K.box("galv", (xx, cy + 15.6, bz), (0.8, 0.8, 15))
                for s in (-1, 1):
                    K.cyl("galv", (xx, cy + 0.5, bz + s * 7), (xx, cy + 15.2, bz + s * 3.5), 0.12)
            for ph in (-1, 0, 1):
                z = bz + ph * 3.2
                for k, xx in enumerate((sx0 - 30, sx0 - 18, sx0 - 6, sx0 + 8, sx0 + 22)):
                    K.box("beton", (xx, cy + 0.3, z), (1.2, 0.6, 1.2))
                    K.cyl("galv", (xx, cy + 0.6, z), (xx, cy + 3.2, z), 0.12)
                    hh = (4.2, 3.0, 4.2, 3.4, 3.0)[k]
                    K.cyl("izolator", (xx, cy + 3.2, z), (xx, cy + 3.2 + hh, z), 0.16, "cyl8")
                    for r_ in range(int(hh / 0.35)):
                        K.add("izolator", "cyl8", T4((xx, cy + 3.4 + r_ * 0.35, z), s=(0.3, 0.06, 0.3)))
                    if k == 1:                                                         # kesici tanki
                        K.add("galv", "cyl12", T4((xx, cy + 2.6, z), rz(math.pi / 2), (0.5, 2.2, 0.5)))
                for (a, b) in ((sx0 - 40, sx0 - 30), (sx0 - 30, sx0 - 6), (sx0 - 6, sx0 + 38)):
                    K.cyl("iletken", (a, cy + 7.4, z), (b, cy + 7.4, z), 0.06, "cyl6o")
                out_pts.append((sx0 + 38, cy + 15.0, z))
            # bara (ana toplama): portal uzerinden enlemesine boru
        for ph in (-1, 0, 1):
            K.cyl("galv", (sx0 + 14, cy + 9.5, sz0 - 34 + ph * 2), (sx0 + 14, cy + 9.5, sz0 + 34 + ph * 2), 0.12, "cyl8")
        for k in range(6):
            z = sz0 - 30 + k * 12
            K.cyl("galv", (sx0 + 14, cy + 0.2, z), (sx0 + 14, cy + 6.0, z), 0.15)
            K.cyl("izolator", (sx0 + 14, cy + 6.0, z), (sx0 + 14, cy + 9.4, z), 0.17)
        K.box("panel", (sx0 - 36, cy + 2.5, sz0 + 36), (16, 5, 8))                        # kumanda binasi
        # --- ana trafolar (turbin binasinin dogu duvari) ve salt sahasina iletkenler -------
        for k, z in enumerate((cz - 12.0, cz + 4.0)):
            tx = cx + 92.0
            K.box("beton", (tx, cy + 0.4, z), (11, 0.8, 9))                                 # yag cukuru / temel
            K.box("trafo", (tx, cy + 3.3, z), (6.5, 5.0, 4.5))
            for f in range(10):                                                         # radyator kanatlari
                K.box("trafo", (tx - 4.0, cy + 3.0, z - 2.0 + f * 0.45), (1.2, 4.2, 0.08))
                K.box("trafo", (tx + 4.0, cy + 3.0, z - 2.0 + f * 0.45), (1.2, 4.2, 0.08))
            K.add("trafo", "cyl12", T4((tx - 1.0, cy + 6.6, z), rx(math.pi / 2), (0.7, 3.6, 0.7)))   # genlesme tanki
            for ph in (-1, 0, 1):
                K.cyl("izolator", (tx + 1.5, cy + 5.8, z + ph * 1.4), (tx + 1.5, cy + 8.8, z + ph * 1.4), 0.2)
                K.cyl("iletken", (tx + 1.5, cy + 8.8, z + ph * 1.4), (sx0 - 40, cy + 15.0, sz0 - 30 + k * 20 + ph * 3.2),
                      0.05, "cyl6o")
            # yangin duvari
            K.box("beton", (tx, cy + 4.5, z + 8.0), (12, 9, 0.5))
        bos.append((cx + 92, cz - 4, 16))
        # --- enerji nakil hatlari: salt sahasindan iki yone kafes direkler ---------------------
        hat = []
        for (dirx, dirz, n) in ((0.92, -0.39, 9), (0.42, -0.91, 8)):
            pts = [(sx0 + 70 + dirx * 0, sz0 + dirz * 0)]
            for k in range(1, n + 1):
                pts.append((sx0 + 60 + dirx * 330 * k, sz0 - 10 + dirz * 330 * k + 40 * math.sin(k * 0.9)))
            hat.append(pts)
        # --- su tanklari, boru kopruleri ------------------------------------------------
        tanks = [(cx + 62, cz - 104, 8, 13), (cx + 86, cz - 104, 8, 13), (cx + 40, cz + 82, 5, 9)]
        for (x, z, r, h) in tanks:
            bos.append((x, z, r + 8))
        K.box("cakil", (cx + 74, cy + 0.06, cz - 104), (52, 0.1, 26))
        # boru koprusu: turbin binasi -> tanklar; yardimci bina -> kule yolu boyunca
        for (a, b) in (((cx + 70, cz - 22), (cx + 70, cz - 92)), ((cx - 10, cz - 47), (cx - 10, cz - 110)),
                       ((cx - 10, cz - 110), (cx - 56, cz - 110))):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(L / 8))
            for k in range(n + 1):
                x = a[0] + (b[0] - a[0]) * k / n
                z = a[1] + (b[1] - a[1]) * k / n
                dx, dz = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
                for s in (-1, 1):
                    K.cyl("celikk", (x + s * dx * 1.6, cy, z + s * dz * 1.6), (x + s * dx * 1.6, cy + 6.2, z + s * dz * 1.6), 0.15)
                K.cyl("celikk", (x - dx * 1.8, cy + 6.2, z - dz * 1.8), (x + dx * 1.8, cy + 6.2, z + dz * 1.8), 0.14)
            for k, (off, r) in enumerate(((-1.0, 0.42), (0.0, 0.3), (1.0, 0.42))):
                dx, dz = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
                K.cyl("boru", (a[0] + dx * off, cy + 6.8 + r, a[1] + dz * off), (b[0] + dx * off, cy + 6.8 + r, b[1] + dz * off), r, "cyl12")
        # --- aydinlatma direkleri: yollar boyunca ------------------------------------------
        for pts, w in yollar[:2]:
            P = _offset(_resample(pts, 45.0), -(w / 2 + 1.5))
            for i, (x, z) in enumerate(P[1:-1]):
                if (x - cx) ** 2 + (z - cz) ** 2 > 1400 ** 2:
                    continue
                lamba.append((x, float(A.h(x, z)), z))
        for x in np.arange(cx - 90, cx + 300, 50):
            lamba.append((x, cy, cz + 197.0))
            lamba.append((x, cy, cz - 332.0))
        R_saha = 0
    else:
        hat = []
        tanks = []
        binalar = []
        # tek basina kule/bina: kisa bir servis yolu, alcak cit
        y_s = [W_(0, 0 + 160), W_(60, 300), W_(260, 520), W_(800, 900)]
        yollar.append((y_s, 6.0))
        K.tris("asfalt", _strip(A, y_s, 6.0, 0.09))
        for M in _dashes(A, _resample(y_s, 20.0), 0.13):
            K.add("cizgi", "box", M)
    # --- lambalar: tek mesh (direk + kol), bas ayri malzeme (gece isik) ------------------------
    for (x, y, z) in lamba:
        K.cyl("celikk", (x, y, z), (x, y + 10.0, z), 0.13, "cyl8")
        K.box("celikk", (x + 0.7, y + 10.0, z), (1.6, 0.16, 0.3))
        K.box("lamba", (x + 1.2, y + 9.88, z), (0.6, 0.08, 0.3))
    # --- gol: kiyi kumu, taslar, su alma yapisi ------------------------------------------------
    if gol is not None:
        gx, gz, ax, az = gol
        # su alma yapisi: pompa evine en yakin kiyi noktasi
        px, pz = pompa if pompa is not None else (cx - 110.0, cz - 150.0)
        best = None
        for a in np.linspace(0, 2 * math.pi, 720):
            for r in np.linspace(0.3, 1.2, 60):
                x, z = gx + math.cos(a) * ax * r, gz + math.sin(a) * az * r
                if abs(float(A.gol_d(x, z))) < 2.0:
                    d = (x - px) ** 2 + (z - pz) ** 2
                    if best is None or d < best[0]:
                        best = (d, x, z)
        _, ix, iz = best
        ang = math.atan2(gx - ix, gz - iz)          # gole dogru
        Rg = ry(ang)
        dirv = np.array([math.sin(ang), 0, math.cos(ang)])
        side = np.array([dirv[2], 0, -dirv[0]])
        base = np.array([ix, cy, iz])
        for k in range(3):                                                           # beton giris odalari
            p = base + dirv * 9.0 + side * (k - 1) * 7.0
            K.box("beton", (p[0], cy - 1.2, p[2]), (6.0, 4.2, 14.0), Rg)
            K.box("izgara", tuple(p + dirv * 7.05 + np.array([0, -1.0, 0])), (5.0, 3.0, 0.15), Rg)
        K.box("beton", tuple(base + dirv * 9.0 + np.array([0, 1.0, 0])), (22.0, 0.4, 15.0), Rg)    # ust plaka
        for s in (-1, 1):
            for k in range(8):
                p = base + dirv * (2.5 + k * 1.9) + side * s * 11.0
                K.cyl("korkuluk", (p[0], cy + 1.2, p[2]), (p[0], cy + 2.3, p[2]), 0.03, "cyl6o")
            a_ = base + dirv * 2.2 + side * s * 11.0
            b_ = base + dirv * 16.0 + side * s * 11.0
            K.cyl("korkuluk", (a_[0], cy + 2.3, a_[2]), (b_[0], cy + 2.3, b_[2]), 0.035, "cyl6o")
        K.cyl("boru", (base[0], cy + 0.6, base[2]), (px, cy + 0.6, pz), 0.8, "cyl12")       # pompa evine
        if pompa is None:
            bos.append((px, pz, 20))
        bos.append((base[0] + dirv[0] * 9, base[2] + dirv[2] * 9, 18))
        # kiyida taslar
        rr = np.random.default_rng(tohum + 77)
        Ms = []
        for a in np.linspace(0, 2 * math.pi, 900, endpoint=False):
            if rr.uniform() < 0.45:
                continue
            for r in np.linspace(0.85, 1.1, 30):
                x, z = gx + math.cos(a) * ax * r, gz + math.sin(a) * az * r
                if abs(float(A.gol_d(x, z))) < 1.2:
                    s = rr.uniform(0.25, 1.1)
                    x += rr.normal(0, 1.2)
                    z += rr.normal(0, 1.2)
                    Ms.append(T4((x, float(A.h(x, z)) + s * 0.15, z), ry(rr.uniform(0, 6.28)) @ rx(rr.uniform(-0.4, 0.4)),
                                 (s * 1.3, s * 0.7, s)))
                    break
        for M in Ms:
            K.add("tas", "sph64", M)
    return dict(K=K, yollar=yollar, bos=bos, lamba=lamba, hat=hat, binalar=binalar, tanks=tanks)


def _offset(pts, off):
    P = np.array(pts, float)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    return [tuple(p) for p in (P + n * off)]


def _cars(K, A, cars):
    for ((x, z), a, ci) in cars:
        y = float(A.h(x, z)) + 0.08
        R = ry(a)
        M = T4((x, y, z), R)
        K.add("arac%d" % ci, "box", M @ TRS((0, 0.62, 0), s=(1.8, 0.62, 4.4)))
        K.add("arac%d" % ci, "box", M @ TRS((0, 1.12, -0.2), s=(1.6, 0.45, 2.3)))
        K.add("arac_cam", "box", M @ TRS((0, 1.12, -0.2), s=(1.63, 0.38, 2.0)))
        for wx in (-0.85, 0.85):
            for wz in (-1.4, 1.4):
                K.add("teker", "cyl8", M @ TRS((wx, 0.34, wz), rz(math.pi / 2), (0.34, 0.25, 0.34)))


def _mats(gece):
    m = {"asfalt": ASFALT, "cizgi": CIZGI, "cakil": CAKIL, "galv": GALV, "celikk": CELIK_K, "izolator": IZOLATOR,
         "trafo": TRAFO, "beton": BETON, "panel": santral.PANEL, "iletken": Mat(srgb((60, 62, 64)), 0.6, 0.6),
         "boru": Mat(srgb((170, 170, 166)), 0.6, 0.3, pat="boya", scale=1.0), "tas": TAS, "teker": KABAN.but(col=(0.03, 0.03, 0.03), rough=0.8),
         "arac_cam": santral.CAM, "izgara": CELIK_K, "korkuluk": santral.KORKULUK,
         "bariyer": Mat(srgb((190, 60, 40)), 0.6, 0.0, pat="boya", scale=2.0),
         "cit": Mat(srgb((130, 135, 140)), 0.5, 0.8, alpha=0.22, cast=False),
         "lamba": Mat((1, 1, 1), 0.3, emi=(6.0, 4.8, 3.2) if gece else (0, 0, 0))}
    for i, c in enumerate(ARAC_RENK):
        m["arac%d" % i] = Mat(c, 0.35, 0.5)
    return m


# ================================================================= daglar, kasaba isiklari
def m_ridge(R, h0, h1, seed, seg=360, back=380.0):
    """merkez cevresinde halka sirt (yerel). Ust kenar gurultulu; one ve arkaya egimli iki yuz."""
    a = np.linspace(0, 2 * math.pi, seg + 1)
    x, z = np.cos(a), np.sin(a)
    n = fbm(x * 3.0 + 10, z * 3.0 + 10, seed, 5)
    top = h0 + (h1 - h0) * _sm((n - 0.25) / 0.55)
    tris = []
    for i in range(seg):
        for (rA, yA, rB, yB) in ((R - back, -30.0, R, None), (R, None, R + back, -30.0)):
            p = []
            for j in (i, i + 1):
                yt = top[j]
                ya = yt if yA is None else yA
                yb = yt if yB is None else yB
                p.append(((x[j] * rA, ya, z[j] * rA), (x[j] * rB, yb, z[j] * rB)))
            q = [p[0][0], p[1][0], p[1][1], p[0][1]]
            nn = norm(np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0])))
            if nn[1] < 0:
                nn = -nn
            for k in (0, 1, 2, 0, 2, 3):
                tris.append((*q[k], *nn))
    return np.array(tris, np.float32)


def _kasaba(c, tohum, A):
    """uzak kasaba isiklari: birkac kume (dunya noktalari)."""
    rng = np.random.default_rng(tohum + 91)
    out = []
    for (ang, d, n) in ((0.55, 2600, 260), (2.2, 3200, 180), (4.1, 2900, 220), (5.3, 3600, 140)):
        cx = c[0] + math.cos(ang) * d
        cz = c[2] + math.sin(ang) * d
        for k in range(n):
            r = abs(rng.normal(0, 160))
            a = rng.uniform(0, 6.28)
            x, z = cx + math.cos(a) * r, cz + math.sin(a) * r
            out.append((x, float(A.h(x, z)) + rng.uniform(2, 9), z, rng.uniform(0.5, 1.0)))
        # kasabaya giden yol boyunca sokak lambalari
        for k in range(30):
            s = k / 30
            x = c[0] + math.cos(ang + 0.05) * (900 + (d - 900) * s)
            z = c[2] + math.sin(ang + 0.05) * (900 + (d - 900) * s)
            out.append((x, float(A.h(x, z)) + 9, z, 0.8))
    return out


# ================================================================= giris noktasi
def _anahtar(*a):
    return hashlib.md5(repr(a).encode()).hexdigest()[:10]


def cevre_doldur(S, merkez, yaricap, tohum, tur, goz=None, t=0.0, gol=None, gorus=(), bos=(), pompa=None,
                 R_dis=2600.0, su_mat=None, golge=None):
    """sahneye cevre ekler (bkz. modul aciklamasi). S.shadow_box dolu alani kapsayacak bicimde genisletilir
    (golge=(merkez, yaricap) verilirse o kullanilir)."""
    n_once = len(S.items)                 # cevreden once sahnede olanlar (yakin cim bunlarin altina girmez)
    gece = tur.endswith("gece")
    santral_tur = tur.startswith("santral")
    merkez = tuple(float(v) for v in merkez)
    gorus = tuple((tuple(float(v) for v in e), tuple(float(v) for v in g)) for e, g in gorus)
    bos = tuple(tuple(float(v) for v in b) for b in bos)
    key = _anahtar(merkez, yaricap, tohum, tur.split("_")[0], gol, gorus, bos, pompa, R_dis)
    st = _C.get(key)
    if st is None:
        st = _hazirla(key, merkez, yaricap, tohum, santral_tur, gol, gorus, bos, pompa, R_dis, gece)
        _C[key] = st
    A = st["A"]
    c = np.asarray(merkez)
    eye = np.asarray(goz if goz is not None else (c[0] + 600, c[1] + 80, c[2] + 600), float)
    # --- arazi ------------------------------------------------------------------------------
    for (k, fn, mat, M) in st["statik"]:
        S.add((k, fn), M, mat)
    # --- daglar (renk gok/sis rengine gore: uzak katman daha soluk) ------------------------
    for i, (k, fn) in enumerate(st["dag"]):
        f = (0.22, 0.4, 0.56)[i]
        if gece:
            col = tuple(0.012 * (1 - f) + S.fog_col[j] * f * 0.9 for j in range(3))
        else:
            base = srgb((34, 46, 40))
            col = tuple((base[j] * (1 - f) + S.sky_hor[j] * f) * 0.42 for j in range(3))   # gunes aydinlatir: koyu taban
        S.add((k, fn), T4(c), Mat(col, 1.0, cast=False))
    # --- agaclar: karo + LOD + ruzgar ------------------------------------------------------
    sb_c, sb_r = st["golge"] if golge is None else golge
    if YESIL:
        S.site_c = (float(c[0]), float(c[2]), float(yaricap), 0.0)
        _yesil_ciz(S, st, key, eye, t, sb_c, sb_r, goz, n_once)
    for kk, (cen, idx_t, idx_b, idx_g) in ([] if YESIL else st["karo"].items()):
        d = math.hypot(cen[0] - eye[0], cen[2] - eye[2])
        lod = 0 if d < 420.0 else (1 if d < 1300.0 else 2)
        ph = (kk[0] * 1.7 + kk[1] * 2.3)
        sway = 0.0035 * math.sin(t * 1.9 + ph) + 0.0015 * math.sin(t * 3.7 + ph * 1.3)
        Msw = T4(cen) @ np.array([[1, sway, 0, 0], [0, 1, 0, 0], [0, sway * 0.4, 1, 0], [0, 0, 0, 1]], float)
        incast = math.hypot(cen[0] - sb_c[0], cen[2] - sb_c[2]) < sb_r + KARO
        for col in range(4):
            if len(idx_t):
                mk = "cv_%s_k%d_%d_c%d_l%d" % (key, kk[0], kk[1], col, lod)
                S.add((mk, (lambda i=idx_t, ce=cen, co=col, lo=lod: _tree_mesh(st["T"], i, ce, co, lo, "tac"))),
                      Msw, YAPRAK[col].but(cast=incast))
        if len(idx_t) and lod == 0:
            mk = "cv_%s_k%d_%d_gov" % (key, kk[0], kk[1])
            S.add((mk, (lambda i=idx_t, ce=cen: _tree_mesh_all(st["T"], i, ce))), Msw, GOVDE.but(cast=incast))
        if len(idx_b) and d < 1400:
            mk = "cv_%s_k%d_%d_cali" % (key, kk[0], kk[1])
            S.add((mk, (lambda i=idx_b, ce=cen: _bush_mesh(st["B"], i, ce))), T4(cen), CALI.but(cast=incast))
        if len(idx_g) and d < 380:
            mk = "cv_%s_k%d_%d_ot" % (key, kk[0], kk[1])
            S.add((mk, (lambda i=idx_g, ce=cen: _grass_mesh(st["G"], i, ce))), Msw, OT.but(cast=False))
    # --- saha altyapisi ---------------------------------------------------------------------
    mats = _mats(gece)
    for (mk, k, fn) in st["saha"]:
        S.add((k, fn), np.eye(4), mats[mk])
    for (P, R) in st["direkler"]:
        S.add(st["direk_mesh"], T4(P, R), GALV)
    S.add(st["kablo"], np.eye(4), mats["iletken"])
    # binalar (santral.building: KALITE=2 ayrintilariyla)
    for (p, w, h, d, m, win) in st["binalar"]:
        santral.building(S, T4((p[0], merkez[1], p[1])), w, h, d, m, doors=1 if w > 20 else 0, windows=win,
                         lit=(0.7 if gece else 0.0))
    for (x, z, r, h) in st["tanks"]:
        santral.tank(S, T4((x, merkez[1], z)), r, h)
    if gol is not None and pompa is None:
        px, pz = (c[0] - 110.0, c[2] - 150.0)
        santral.building(S, T4((px, merkez[1], pz)), 26, 9, 16, santral.BETON_KOYU, windows=2, lit=0.5 if gece else 0.0)
    if gol is not None:
        sm_ = su_mat if su_mat is not None else Mat(srgb((34, 46, 54)), 0.78, 0.0, pat="su", scale=0.25)
        S.add(st["su"], np.eye(4), sm_.but(cast=False, pat="su_sig") if YESIL else sm_.but(cast=False))
    # --- canlilik ---------------------------------------------------------------------------
    _canli(S, st, t, gece, c)
    # --- gece isiklari ----------------------------------------------------------------------
    if gece:
        for (x, y, z) in st["lamba"]:
            S.particle((x + 1.2, y + 9.6, z), 2.2, (1.0, 0.8, 0.55, 0.32), kind=0, add=True)
        for (x, y, z, b) in st["kasaba"]:
            S.particle((x, y, z), 9.0 + 6.0 * b, (1.0, 0.78, 0.5, 0.18 * b), kind=0, add=True)
        S.add(st["kasaba_mesh"], np.eye(4), Mat((1, 1, 1), 1.0, emi=(2.2, 1.7, 1.1), cast=False))
    # --- golge kutusu: dolu (ayrintili) alani kapsar --------------------------------------------
    S.shadow_box = (tuple(sb_c), float(sb_r))
    return st


def _tree_mesh_all(T, idx, cen):
    return _cat([_tree_mesh(T, idx, cen, col, 0, "gov") for col in range(4)])


def _hazirla(key, merkez, yaricap, tohum, santral_tur, gol, gorus, bos, pompa, R_dis, gece):
    c = np.asarray(merkez, float)
    A = Arazi(merkez, yaricap, tohum, gol)
    st = dict(A=A)
    sa = _saha(A, merkez, tohum, santral_tur, gol, pompa, gece, yaricap)
    bos_all = list(bos) + sa["bos"]
    # arazi: ic kare ince, dis kare kaba (ortusen, 0,4 m asagida -> catlak yok)
    half_in = 1500.0
    statik = []
    zem = [("cv_%s_ic" % key, lambda: m_grid(A, c[0], c[2], half_in, 12.0), CIM_A, T4((c[0], 0, c[2]))),
           ("cv_%s_dis" % key, lambda: m_grid(A, c[0], c[2], 6000.0, 75.0, hole=half_in, drop=0.4), CIM_A.but(cast=False),
            T4((c[0], 0, c[2])))]
    if not YESIL:
        statik += zem
    # tarla/toprak katmanlari (arazi uzerine serili, 0,25 m yukarida)

    def maske(th0, th1, s, sd):
        def f(x, z):
            r = np.hypot(x - c[0], z - c[2])
            v = fbm(x / s, z / s, tohum + sd, 3)
            ok = (v > th0) & (v < th1) & (r > yaricap + 60) & (r < half_in - 30)
            if gol is not None:
                ok &= A.gol_d(x, z) > 25
            for (bx, bz, br) in bos_all:
                ok &= (x - bx) ** 2 + (z - bz) ** 2 > (br + 10) ** 2
            return ok
        return f
    for (nm, mat, th0, th1, s, sd) in (() if YESIL else (("tarla", TARLA, 0.66, 2.0, 180.0, 61), ("kuru", CIM_B, -1.0, 0.34, 220.0, 71),
                                       ("koyu", CIM_C, 0.63, 2.0, 120.0, 81))):
        statik.append(("cv_%s_%s" % (key, nm), (lambda m=maske(th0, th1, s, sd): m_grid(A, c[0], c[2], half_in, 12.0,
                                                                                         mask=m, lift=0.22)),
                       mat.but(cast=False), T4((c[0], 0, c[2]))))
    if gol is not None and not YESIL:
        gx_, gz_ = gol[0], gol[1]
        statik.append(("cv_%s_kum" % key, lambda: m_grid(A, gx_, gz_, max(gol[2], gol[3]) + 30.0, 4.0,
                                                          mask=lambda x, z: (np.abs(A.gol_d(x, z) - 3.0) < 6.0), lift=0.12),
                       KUM.but(cast=False), T4((gx_, 0, gz_))))
    st["statik"] = statik
    st["dag"] = [("cv_%s_dag%d" % (key, i), (lambda R=R, a=a, b=b, i=i: m_ridge(R, a, b, tohum + 100 + i)))
                 for i, (R, a, b) in enumerate(((3300.0, 60.0, 260.0), (4500.0, 180.0, 520.0), (6200.0, 380.0, 900.0)))]
    # agac yerlesimi
    yol_kac = [(p, w) for p, w in sa["yollar"]]
    for pts in sa["hat"]:                                     # hat koridoru acik (agac yok)
        yol_kac.append((pts, 40.0))
    T, B, Gd = _yerlesim(A, merkez, yaricap, tohum, None, gol, gorus, bos_all, yol_kac, R_dis)
    if YESIL:
        T = _yesil_hazirla(st, key, A, c, yaricap, tohum, gol, gorus, bos_all, sa, T, B, half_in, R_dis)
        Gd["bk"] = _bicim(st, Gd["x"], Gd["z"])
    st["T"], st["B"], st["G"] = T, B, Gd
    kt, kb, kg = _karolar(T, B, Gd, tohum)
    karo = {}
    for kk in set(kt) | set(kb) | set(kg):
        cen = np.array([(kk[0] + 0.5) * KARO, 0.0, (kk[1] + 0.5) * KARO])
        cen[1] = float(A.h(cen[0], cen[2]))
        karo[kk] = (cen, kt.get(kk, np.zeros(0, int)), kb.get(kk, np.zeros(0, int)), kg.get(kk, np.zeros(0, int)))
    st["karo"] = karo
    # saha birlesik meshleri
    K = sa["K"]
    st["saha"] = [(mk, "cv_%s_s_%s" % (key, mk), (lambda mk=mk: K.build(mk))) for mk in K.g]
    # enerji nakil hatlari: direkler + kablolar
    dmesh, att = m_pylon_lattice(42.0)
    st["direk_mesh"] = ("cv_direk42", lambda: dmesh)
    direkler = []
    kablo = []
    for li, pts in enumerate(sa["hat"]):
        Ps = []
        for i, (x, z) in enumerate(pts):
            if i == 0:
                continue
            j0 = max(0, i - 1)
            j1 = min(len(pts) - 1, i + 1)
            dx, dz = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]
            ang = math.atan2(dx, dz)
            P = (x, float(A.h(x, z)) - 0.2, z)
            R = ry(ang)
            direkler.append((P, R))
            Ps.append((P, R))
        for (P0, R0), (P1, R1) in zip(Ps[:-1], Ps[1:]):
            for a in att:
                a0 = np.asarray(P0) + R0[:3, :3] @ np.asarray(a)
                a1 = np.asarray(P1) + R1[:3, :3] @ np.asarray(a)
                L = np.linalg.norm(a1 - a0)
                kablo.append(m_tube(_catenary(a0, a1, L * 0.028, 16), 0.07 if a[1] < 40 else 0.04, 4).astype(np.float64))
        # salt sahasi portalindan ilk direge: hat li -> fider 2li ve 2li+1 (her biri 3 faz)
        if Ps:
            P1, R1 = Ps[0]
            sx0, sz0 = c[0] + 205, c[2] - 80
            for k, a in enumerate(att[:6]):
                a1 = np.asarray(P1) + R1[:3, :3] @ np.asarray(a)
                bay = 2 * li + k // 3
                a0 = np.array([sx0 + 38, c[1] + 15.0, sz0 - 30 + bay * 20 + (k % 3 - 1) * 3.2])
                kablo.append(m_tube(_catenary(a0, a1, 5.0, 14), 0.06, 4).astype(np.float64))
    st["direkler"] = direkler
    st["kablo"] = ("cv_%s_kablo" % key, lambda: _cat(kablo))
    st["binalar"] = sa["binalar"]
    st["tanks"] = sa["tanks"]
    st["lamba"] = sa["lamba"]
    st["yollar"] = sa["yollar"]
    # gol suyu yuzeyi: kiyi cizgisinin 3 m disina kadar duz levha (kenari zeminin altinda kalir)
    if gol is not None and not YESIL:
        st["su"] = ("cv_%s_su" % key, lambda: _water(A, gol, c[1]))
    # kasaba isiklari (gece)
    kas = _kasaba(c, tohum, A)
    st["kasaba"] = kas
    st["kasaba_mesh"] = ("cv_%s_kasaba" % key, lambda: _cat([_xf_many(_base("box"), [T4((x, y, z), s=(2.5, 1.6, 2.5))
                                                                                       for (x, y, z, b) in kas])]))
    # golge kutusu: saha (dolu alan) + cevresindeki ilk agac kusagi
    if santral_tur:
        st["golge"] = ((c[0] + 70.0, c[1], c[2] - 60.0), 560.0)
    else:
        st["golge"] = ((c[0], c[1], c[2]), yaricap + 250.0)
    return st


def _water(A, gol, y0):
    gx, gz, ax, az = gol
    n = 90
    xs = np.linspace(gx - ax, gx + ax, n + 1)
    zs = np.linspace(gz - az, gz + az, n + 1)
    tris = []
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    D = A.gol_d(X, Z)
    y = y0 - 0.35
    for i in range(n):
        for j in range(n):
            if min(D[i, j], D[i + 1, j], D[i, j + 1], D[i + 1, j + 1]) > 3.0:
                continue
            q = [(xs[i], y, zs[j]), (xs[i + 1], y, zs[j]), (xs[i + 1], y, zs[j + 1]), (xs[i], y, zs[j + 1])]
            for k in (0, 2, 1, 0, 3, 2):
                tris.append((*q[k], 0, 1, 0))
    return np.array(tris, np.float32)


def _canli(S, st, t, gece, c):
    """hareket: yolda yavas giden 2 arac, uzakta kus surusu, bayrak."""
    yol = st["yollar"][0][0] if st["yollar"] else None
    A = st["A"]
    if yol is not None:
        P = np.array(_resample(yol, 4.0), float)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for k, (v, off, ci, yon) in enumerate(((7.5, 0.35, 1, 1), (6.0, 0.62, 3, -1))):
            s = (off * L[-1] + yon * v * t) % L[-1]
            i = int(np.searchsorted(L, s)) - 1
            i = max(0, min(len(P) - 2, i))
            f = (s - L[i]) / max(1e-6, L[i + 1] - L[i])
            x, z = P[i] + (P[i + 1] - P[i]) * f
            d = (P[i + 1] - P[i]) * yon
            ang = math.atan2(d[0], d[1])
            lat = np.array([d[1], -d[0]]) / (np.linalg.norm(d) + 1e-9) * 2.1
            x, z = x + lat[0], z + lat[1]
            santral.car(S, T4((x, float(A.h(x, z)) + 0.1, z), ry(ang)), col=ARAC_RENK[ci], lights=1.0 if gece else 0.0)
    if not gece:
        # kus surusu: uzakta V bicimli, yavasca suzulur; kanat cirpma
        base = np.array([c[0] - 380 + 9.0 * t, c[1] + 150 + 6 * math.sin(t * 0.3), c[2] + 260 - 4.0 * t])
        km = Mat(srgb((30, 30, 32)), 0.9, cast=False)
        for k in range(14):
            row = (k + 1) // 2
            side = 1 if k % 2 else -1
            p = base + np.array([-row * 4.5, math.sin(k * 1.7) * 1.5, side * row * 3.6])
            fl = math.sin(t * 9.0 + k * 0.8) * 0.5
            for s in (-1, 1):
                S.add(BOX, T4(tuple(p + np.array([0, 0, s * 0.45])), rx(s * fl), (0.35, 0.05, 0.9)), km)
    # bayrak: idari bina onunde direk + dalgalanan kumas (8 serit)
    if st["binalar"]:
        (px, pz) = st["binalar"][0][0]
        x, z = px - 20, pz - 16
        y0 = float(A.h(x, z))
        S.add(CYL_LO, T4((x, y0 + 6, z), s=(0.07, 12, 0.07)), GALV)
        fm = Mat(srgb((30, 60, 120)), 0.8, cast=False)
        for k in range(8):
            u = (k + 0.5) / 8
            w = math.sin(t * 4.0 - u * 5.0) * 0.35 * u
            S.add(BOX, T4((x + 0.1 + u * 2.4, y0 + 11.0, z + w), ry(math.cos(t * 4.0 - u * 5.0) * 0.4 * u), (0.32, 1.6, 0.03)), fm)


# ================================================================= 3. asama: agac ve yesil alan (KALITE=2, 2026-11-29)
# KALITE_YESIL=0 -> 2. asama gorunumu (karsilastirma icin). Yeni desenler gercekci.py'de (yalniz KALITE=2 golgelendiricisi):
#   yaprak/igne (14/15): gurultuyle delikli, kenari duzensiz kart; normal UZUNLUGU tac ici ortam ortusu tasir
#   arazi (16): cok olcekli cim (kuru/nemli yama, toprak acikligi, saha cimi bicim seritleri, sirali tarla parselleri);
#               normal uzunlugu: 0,3..1 gol uzakligi, 1..2 orman tabani
#   kiyi (19), su_sig (20), kabuk (21), ot2 (22), yolkenari (24)
YESIL = ACIK and os.environ.get("KALITE_YESIL", "1") != "0"

KABUK = Mat(srgb((78, 70, 60)), 0.96, pat="kabuk", scale=1.0)
# 0-1 igne yaprakli (koyu mavi-yesil), 2-5 yaprakli (yesil, sari-yesil, koyu)
YAPRAK2 = [Mat(srgb(c), 0.82, pat=p) for c, p in (((33, 49, 34), "igne"), ((38, 54, 34), "igne"), ((60, 78, 34), "yaprak"),
                                                    ((66, 82, 34), "yaprak"), ((78, 88, 38), "yaprak"), ((46, 64, 30), "yaprak"))]
CALI2 = [Mat(srgb((44, 60, 30)), 0.85, pat="yaprak"), Mat(srgb((58, 70, 34)), 0.85, pat="yaprak")]
ARAZI = Mat(srgb((62, 78, 44)), 1.0, pat="arazi", scale=1.0)
KIYI = Mat(srgb((120, 108, 86)), 1.0, pat="kiyi", scale=1.0)
YOLKENARI = Mat(srgb((100, 96, 88)), 1.0, pat="yolkenari", scale=1.0)
OT2 = Mat((0.04, 0.05, 0.032), 0.85, pat="ot2", scale=1.0, cast=False)       # scale 1: zemin rengini alir
SAZ = Mat(srgb((104, 110, 56)), 0.85, pat="ot2", scale=0.2, cast=False)
NV = 6                                    # agac prototipi cesidi (tur ve LOD basina)


def _enc(tris, f):
    """normal vektorlerini f (n,) uzunluguna olcekle (golgelendiriciye ek veri)."""
    n = tris[:, 3:6]
    n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    tris[:, 3:6] = n * np.asarray(f, np.float64).reshape(-1, 1)
    return tris


def _frustum(a, b, r0, r1, sides):
    """konik govde/dal parcasi (kapaksiz) a->b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d) + 1e-9
    d /= L
    u = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    out = []
    for i in range(sides):
        a0, a1 = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
        n0 = u * math.cos(a0) + v * math.sin(a0)
        n1 = u * math.cos(a1) + v * math.sin(a1)
        p = [a + n0 * r0, a + n1 * r0, b + n1 * r1, b + n0 * r1]
        nn = [n0, n1, n1, n0]
        for k in (0, 1, 2, 0, 2, 3):
            out.append((*p[k], *nn[k]))
    return out


def _card(rng, c, nrm, size, nv=6, jit=(0.55, 1.0), stretch=1.0):
    """duzensiz cokgen yaprak kumesi karti (merkezden yelpaze). nrm: kart normali."""
    nrm = np.asarray(nrm, float)
    nrm /= np.linalg.norm(nrm) + 1e-9
    u = np.cross(nrm, rng.normal(0, 1, 3))
    u /= np.linalg.norm(u) + 1e-9
    v = np.cross(nrm, u)
    a0 = rng.uniform(0, 2 * math.pi)
    rim = []
    for k in range(nv):
        a = a0 + 2 * math.pi * k / nv + rng.uniform(-0.25, 0.25)
        r = size * rng.uniform(*jit)
        rim.append(c + (u * math.cos(a) * stretch + v * math.sin(a)) * r + nrm * rng.normal(0, size * 0.12))
    tris = []
    for k in range(nv):
        tris += [c, rim[k], rim[(k + 1) % nv]]
    return tris


def _proto_yaprakli(seed, lod):
    """yaprakli agac (yukseklik 1). Donus: (yaprak tris, odun tris); yaprak normalleri tac merkezinden disa, uzunluk = AO."""
    rng = np.random.default_rng(1000 + seed * 13 + lod)
    hb = rng.uniform(0.36, 0.48)
    lean = rng.normal(0, 0.025, 2)
    C = np.array([lean[0], hb + rng.uniform(0.22, 0.28), lean[1]])
    rad = np.array([rng.uniform(0.31, 0.4), rng.uniform(0.26, 0.33), rng.uniform(0.31, 0.4)])
    top = np.array([lean[0] * 0.6, hb, lean[1] * 0.6])
    wood = []
    if lod == 0:
        wood += _frustum((0, -0.05, 0), top, 0.032, 0.02, 7)
    elif lod == 1:
        wood += _frustum((0, -0.05, 0), top, 0.034, 0.022, 4)
    nb = int(rng.integers(4, 7))
    ends = []
    for k in range(nb):
        az = 2 * math.pi * k / nb + rng.uniform(-0.4, 0.4)
        el = rng.uniform(0.55, 1.1)
        dvec = np.array([math.cos(az) * math.cos(el), math.sin(el), math.sin(az) * math.cos(el)])
        s0 = top - np.array([0, rng.uniform(0, 0.08), 0])
        e = C + dvec * rad * rng.uniform(0.6, 0.85)
        ends.append(e)
        if lod == 0:
            wood += _frustum(s0, e, 0.013, 0.005, 5)
            m = s0 + (e - s0) * rng.uniform(0.45, 0.65)
            for _ in range(int(rng.integers(1, 3))):
                d2 = rng.normal(0, 1, 3)
                d2[1] = abs(d2[1]) + 0.3
                d2 /= np.linalg.norm(d2)
                e2 = C + d2 * rad * rng.uniform(0.6, 0.9)
                wood += _frustum(m, e2, 0.006, 0.003, 4)
                ends.append(e2)
    for _ in range(int(rng.integers(2, 5))):
        d2 = rng.normal(0, 1, 3)
        d2 /= np.linalg.norm(d2)
        ends.append(C + d2 * rad * rng.uniform(0.3, 0.7))
    # LOD: kume sayisi, kume basina kart, kart boyu
    ncard, csz, nv = {0: (13, 0.05, 7), 1: (3, 0.1, 6), 2: (1, 0.17, 6), 3: (1, 0.27, 7)}[lod]
    for _ in range(int(rng.integers(3, 6))):                     # tac yuzeyini dolduran ek kumeler
        d2 = rng.normal(0, 1, 3)
        d2[1] = abs(d2[1]) * 0.8
        d2 /= np.linalg.norm(d2)
        ends.append(C + d2 * rad * rng.uniform(0.75, 0.95))
    if lod == 3:
        ends = [C + np.array([math.cos(a) * 0.5, rng.uniform(-0.2, 0.35), math.sin(a) * 0.5]) * rad
                for a in rng.uniform(0, 2 * math.pi, 4)] + [C + np.array([0, 0.5, 0]) * rad]
    elif lod == 2:
        ends = ends[:8]
    elif lod == 1:
        ends = ends[:11]
    leaf = []
    for e in ends:
        cr = rng.uniform(0.09, 0.15)
        for _ in range(ncard):
            off = rng.normal(0, 1, 3)
            off = off / (np.linalg.norm(off) + 1e-9) * cr * rng.uniform(0.2, 1.0) * (1.0 if lod == 0 else 0.6 if lod == 1 else 0.0)
            p = e + off
            outw = (p - C) / rad
            nrm = outw / (np.linalg.norm(outw) + 1e-9) + rng.normal(0, 0.6, 3)
            nrm[1] += 0.4
            leaf += _card(rng, p, nrm, csz * rng.uniform(0.8, 1.2), nv, (0.4, 1.0) if lod == 0 else (0.55, 1.0))
    leaf = np.array(leaf, np.float64).reshape(-1, 3)
    q = (leaf - C) / rad
    e = np.linalg.norm(q, axis=1)
    ndir = q / (e[:, None] + 1e-9)
    ndir[:, 1] += 0.25
    ao = np.clip(0.18 + 0.82 * _sm((e - 0.15) / 0.85) ** 1.2 + 0.12 * q[:, 1], 0.1, 1.0)
    leaf = _enc(np.concatenate([leaf, ndir], 1), ao)
    wood = np.array(wood, np.float64).reshape(-1, 6) if wood else np.zeros((0, 6))
    return leaf, wood


def _proto_igne(seed, lod):
    """igne yaprakli agac (yukseklik 1): govde + katmanli sarkan dal halkalari (dal kartlari)."""
    rng = np.random.default_rng(2000 + seed * 17 + lod)
    Rb = rng.uniform(0.2, 0.27)
    y0 = rng.uniform(0.08, 0.16)
    wood = []
    if lod == 0:
        wood += _frustum((0, -0.05, 0), (0, 0.97, 0), 0.022, 0.003, 6)
    elif lod == 1:
        wood += _frustum((0, -0.05, 0), (0, 0.6, 0), 0.024, 0.01, 4)
    nlev = {0: int(rng.integers(13, 17)), 1: 8, 2: 5, 3: 4}[lod]
    nbr = {0: (7, 9), 1: (5, 6), 2: (4, 5), 3: (3, 4)}[lod]
    leaf = []
    aoL = []
    ys = np.sort(y0 + (0.95 - y0) * (np.arange(nlev) + rng.uniform(-0.25, 0.25, nlev)) / nlev)
    for li, y in enumerate(ys):
        f = (0.97 - y) / (0.97 - y0)
        R = Rb * max(f, 0.05) ** 0.85 * rng.uniform(0.85, 1.1)
        nb = int(rng.integers(*nbr))
        a0 = li * 2.39996
        for k in range(nb):
            az = a0 + 2 * math.pi * k / nb + rng.uniform(-0.3, 0.3)
            dvec = np.array([math.cos(az), 0, math.sin(az)])
            side = np.array([-dvec[2], 0, dvec[0]])
            Rk = R * rng.uniform(0.8, 1.15)
            w = Rk * rng.uniform(0.5, 0.75) * (1.0 if lod == 0 else 1.25 if lod == 1 else 1.5)
            sp = [0.0, 0.3, 0.65, 1.0] if lod == 0 else [0.0, 0.5, 1.0]
            wp = [0.12, 1.0, 0.75, 0.0] if lod == 0 else [0.15, 1.0, 0.0]
            for tilt in ((0.0,) if lod else (0.0, 0.65, -0.65)):
                sd = side * math.cos(tilt) + np.array([0, -abs(math.sin(tilt)), 0]) * (0.0 if tilt == 0 else 1.0)
                sd = sd * (1.0 if tilt == 0 else 0.75)
                P = []
                for s_, ww in zip(sp, wp):
                    c = np.array([0, y, 0]) + dvec * Rk * s_ + np.array([0, -0.12 * Rk * s_ - 0.3 * Rk * s_ * s_, 0])
                    if tilt:
                        c = c + np.array([0, -0.06 * Rk, 0]) + side * np.sign(tilt) * w * 0.25 * s_
                    P.append((c - sd * w * 0.5 * ww, c + sd * w * 0.5 * ww, s_))
                for (l0, r0, s0), (l1, r1, s1) in zip(P[:-1], P[1:]):
                    for tri in ((l0, r0, r1), (l0, r1, l1)):
                        if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) < 1e-9:
                            continue
                        for pnt in tri:
                            leaf.append(pnt)
                            ss = np.linalg.norm((pnt - np.array([0, pnt[1], 0]))) / (Rk + 1e-9)
                            aoL.append(np.clip(0.15 + 0.7 * ss ** 0.8 + 0.25 * (y - y0) / (0.95 - y0), 0.1, 1.0))
    # tepe: iki capraz kucuk kart
    for a in (0.0, math.pi / 2):
        d = np.array([math.cos(a), 0, math.sin(a)]) * 0.035
        for tri in ((np.array([0, 0.9, 0]) - d, np.array([0, 0.9, 0]) + d, np.array([0, 1.02, 0])),):
            for pnt in tri:
                leaf.append(pnt)
                aoL.append(1.0)
    leaf = np.array(leaf, np.float64)
    radial = leaf * np.array([1, 0, 1])
    rn = np.linalg.norm(radial, axis=1, keepdims=True) + 1e-9
    ndir = radial / rn * 0.8 + np.array([0, 0.7, 0])
    leaf = _enc(np.concatenate([leaf, ndir], 1), np.array(aoL))
    wood = np.array(wood, np.float64).reshape(-1, 6) if wood else np.zeros((0, 6))
    return leaf, wood


def _proto_cali(seed, lod):
    """cali (yaricap 1): 3-4 kume, alt kisim koyu."""
    rng = np.random.default_rng(3000 + seed * 7 + lod)
    leaf = []
    nk = 5 if lod == 0 else 4
    for k in range(nk):
        c = np.array([rng.normal(0, 0.45), rng.uniform(0.35, 0.75), rng.normal(0, 0.45)])
        for _ in range(9 if lod == 0 else 4):
            p = c + rng.normal(0, 0.25, 3)
            leaf += _card(rng, p, (p - np.array([0, 0.2, 0])) + rng.normal(0, 0.5, 3), (0.24 if lod == 0 else 0.5) * rng.uniform(0.8, 1.2), 5)
    leaf = np.array(leaf, np.float64)
    C = np.array([0, 0.45, 0])
    q = leaf - C
    e = np.linalg.norm(q / np.array([1.0, 0.6, 1.0]), axis=1)
    ao = np.clip(0.15 + 0.75 * _sm(e / 1.0) + 0.3 * np.clip(leaf[:, 1] - 0.3, 0, 1), 0.1, 1.0)
    return _enc(np.concatenate([leaf, q], 1), ao)


def _proto_ot(seed, n_blade=7, h=1.0, lean=0.35, w=0.05):
    """cim / saz demeti (yukseklik ~h): tek ucgen ince yapraklar; normal uzunlugu kok 0,3 -> uc 1."""
    rng = np.random.default_rng(4000 + seed)
    tris = []
    for k in range(n_blade):
        a = rng.uniform(0, 2 * math.pi)
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]]) * w * rng.uniform(0.7, 1.3)
        hh = h * rng.uniform(0.6, 1.1)
        base = d * rng.uniform(0, 0.08)
        tip = base + d * hh * lean * rng.uniform(0.4, 1.2) + np.array([0, hh, 0])
        nrm = np.cross(s, tip - base)
        nrm /= np.linalg.norm(nrm) + 1e-9
        nrm = nrm * 0.5 + np.array([0, 0.5, 0])
        nrm /= np.linalg.norm(nrm)
        for p, f in ((base - s, 0.3), (base + s, 0.3), (tip, 1.0)):
            tris.append((*p, *(nrm * f)))
    return np.array(tris, np.float64)


_PR = {}


def _proto(kind, lod, var):
    k = (kind, lod, var)
    p = _PR.get(k)
    if p is None:
        p = (_proto_igne if kind == 0 else _proto_yaprakli)(var, lod)
        _PR[k] = p
    return p


def _inst_many(base, P, rot, S3):
    if len(P) == 0 or len(base) == 0:
        return np.zeros((0, 6))
    c, s = np.cos(rot), np.sin(rot)
    # ry(rot): x' = c x + s z ; z' = -s x + c z
    bp = base[None, :, :3] * S3[:, None, :]
    x = c[:, None] * bp[..., 0] + s[:, None] * bp[..., 2]
    z = -s[:, None] * bp[..., 0] + c[:, None] * bp[..., 2]
    pos = np.stack([x, bp[..., 1], z], -1) + P[:, None, :]
    bn = base[None, :, 3:]
    nx = c[:, None] * bn[..., 0] + s[:, None] * bn[..., 2]
    nz = -s[:, None] * bn[..., 0] + c[:, None] * bn[..., 2]
    nrm = np.stack([nx, np.broadcast_to(bn[..., 1], nx.shape), nz], -1)
    return np.concatenate([pos, nrm], -1).reshape(-1, 6)


def _tree_mesh2(T, idx, cen, col, lod, part):
    """yeni agac karosu: part 'yap' (yaprak kartlari, renk grubu col) ya da 'odun' (govde + dallar, yalniz lod 0)."""
    out = []
    for var in range(NV):
        sel = [i for i in idx if (part == "odun" or T["kind"][i] == (0 if col < 2 else 1)) and T["var"][i] == var
               and (lod < 3 or i % 3)]
        if not sel:
            continue
        sel = np.array(sel)
        for kind in (0, 1):
            s2 = sel[T["kind"][sel] == kind]
            if not len(s2):
                continue
            leaf, wood = _proto(kind, lod, var)
            h = T["hgt"][s2]
            wf = T["wf"][s2]
            P = np.stack([T["x"][s2] - cen[0], T["y"][s2] - cen[1], T["z"][s2] - cen[2]], 1)
            S3 = np.stack([h * wf, h, h * wf], 1)
            out.append(_inst_many(leaf if part == "yap" else wood, P, T["rot"][s2], S3))
    return _cat(out)


def _bush_mesh2(B, idx, cen, lod, grp):
    out = []
    for var in range(4):
        sel = np.array([i for i in idx if (i % 4) == var and (i // 4) % 2 == grp], int)
        if not len(sel):
            continue
        base = _PR.get(("cali", lod, var))
        if base is None:
            base = _PR[("cali", lod, var)] = _proto_cali(var, lod)
        s = B["s"][sel]
        P = np.stack([B["x"][sel] - cen[0], B["y"][sel] - cen[1] - 0.15, B["z"][sel] - cen[2]], 1)
        S3 = np.stack([s * 1.1, s * 0.9, s * 1.1], 1)
        out.append(_inst_many(base, P, sel * 1.7 % 6.283, S3))
    return _cat(out)


def _grass_mesh2(Gd, idx, cen):
    out = []
    for var in range(4):
        sel = np.array([i for i in idx if i % 4 == var], int)
        if not len(sel):
            continue
        base = _PR.get(("ot", var))
        if base is None:
            base = _PR[("ot", var)] = _proto_ot(var, 9, 0.45, 0.3, 0.02)
        s = Gd["s"][sel] * Gd["bk"][sel]
        P = np.stack([Gd["x"][sel] - cen[0], Gd["y"][sel] - cen[1] - 0.03, Gd["z"][sel] - cen[2]], 1)
        out.append(_inst_many(base, P, Gd["r"][sel], np.stack([s, s, s], 1)))
    return _cat(out)


# ----------------------------------------------------------------- arazi (normal uzunlugu kodlu)
def _grid_enc(A, c, half, step, encf, hole=0.0, drop=0.0):
    tri = m_grid(A, c[0], c[2], half, step, hole=hole, drop=drop).astype(np.float64)
    x = tri[:, 0] + c[0]
    z = tri[:, 2] + c[2]
    return _enc(tri, encf(x, z)).astype(np.float32)


def _grid_h(A, c, half, step):
    """m_grid'in cizdigi (dogrusal ucgen) yuzeyin yuksekligi: kiyi/yol seritleri zemine tam oturur."""
    n = int(round(2 * half / step))
    xs = np.linspace(-half, half, n + 1)
    X, Z = np.meshgrid(xs, xs, indexing="ij")
    Hh = A.h(X + c[0], Z + c[2])

    def f(x, z):
        u = (np.asarray(x) - c[0] + half) / step
        v = (np.asarray(z) - c[2] + half) / step
        i = np.clip(np.floor(u).astype(int), 0, n - 1)
        j = np.clip(np.floor(v).astype(int), 0, n - 1)
        fu, fv = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        h00, h10, h01, h11 = Hh[i, j], Hh[i + 1, j], Hh[i, j + 1], Hh[i + 1, j + 1]
        return np.where(fu >= fv, h00 + fu * (h10 - h00) + fv * (h11 - h10), h00 + fv * (h01 - h00) + fu * (h11 - h01))
    return f


def _kiyi_cizgisi(A, gol, n=1100):
    """gol_d = 0 egrisi (kapali, yumusak) + disa normal."""
    gx, gz, ax, az = gol
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    lo, hi = np.full(n, 0.3), np.full(n, 1.8)
    for _ in range(40):
        m = (lo + hi) / 2
        d = A.gol_d(gx + np.cos(th) * ax * m, gz + np.sin(th) * az * m)
        lo = np.where(d < 0, m, lo)
        hi = np.where(d < 0, hi, m)
    s = (lo + hi) / 2
    P = np.stack([gx + np.cos(th) * ax * s, gz + np.sin(th) * az * s], 1)
    for _ in range(2):                                         # hafif yumusatma
        P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    e = 0.5
    gxd = (A.gol_d(P[:, 0] + e, P[:, 1]) - A.gol_d(P[:, 0] - e, P[:, 1]))
    gzd = (A.gol_d(P[:, 0], P[:, 1] + e) - A.gol_d(P[:, 0], P[:, 1] - e))
    N = np.stack([gxd, gzd], 1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    for _ in range(3):
        N = (np.roll(N, 2, 0) + np.roll(N, 1, 0) + N + np.roll(N, -1, 0) + np.roll(N, -2, 0))
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    return P, N


def _serit(A, P, N, offs, encs, hfun, lift, closed=True):
    """P (n,2) cizgi, N (n,2) yan yon; offs: yan uzakliklar; encs: her yan sutunun kodu. Donus: tris (m,6)."""
    n = len(P)
    cols = []
    for o in offs:
        Q = P + N * o
        y = hfun(Q[:, 0], Q[:, 1]) + lift
        cols.append(np.stack([Q[:, 0], y, Q[:, 1]], 1))
    nr = A.nrm(P[:, 0], P[:, 1])
    tris = []
    rng_i = range(n) if closed else range(n - 1)
    idx = np.array(list(rng_i))
    idx1 = (idx + 1) % n
    for k in range(len(offs) - 1):
        a, b = cols[k], cols[k + 1]
        ea, eb = encs[k], encs[k + 1]
        q = [(a[idx], ea, nr[idx]), (b[idx], eb, nr[idx]), (b[idx1], eb, nr[idx1]), (a[idx1], ea, nr[idx1])]
        for t in (0, 1, 2, 0, 2, 3):
            p, e, nn = q[t]
            tris.append(np.concatenate([p, nn * e], 1))
    T_ = np.stack(tris, 1).reshape(-1, 6)
    return T_


def _su_mesh(P, N, gol, y0):
    """sig su renk gecisi: kiyidan iceri halkalar + merkez yelpazesi; normal uzunlugu = derinlik kodu."""
    gx, gz = gol[0], gol[1]
    ds = [3.0, 0.0, -2.0, -5.0, -10.0, -18.0, -30.0, -45.0]
    rings = [P + N * d for d in ds]
    encs = [0.2 + 0.8 * min(1.0, max(0.0, -d / 40.0)) for d in ds]
    y = y0 - 0.35
    tris = []
    n = len(P)
    i0 = np.arange(n)
    i1 = (i0 + 1) % n
    up = np.array([0.0, 1.0, 0.0])
    for k in range(len(ds) - 1):
        a, b = rings[k], rings[k + 1]
        q = [(a[i0], encs[k]), (b[i0], encs[k + 1]), (b[i1], encs[k + 1]), (a[i1], encs[k])]
        for t in (0, 2, 1, 0, 3, 2):
            p, e = q[t]
            tris.append(np.concatenate([p[:, :1], np.full((n, 1), y), p[:, 1:], np.tile(up * e, (n, 1))], 1))
    last = rings[-1]
    cpt = np.tile([gx, y, gz, 0, 1.0, 0], (n, 1))
    a = np.concatenate([last[i0, :1], np.full((n, 1), y), last[i0, 1:], np.tile(up, (n, 1))], 1)
    b = np.concatenate([last[i1, :1], np.full((n, 1), y), last[i1, 1:], np.tile(up, (n, 1))], 1)
    tris.append(a)
    tris.append(cpt)
    tris.append(b)
    T1 = np.stack(tris[:-3], 1).reshape(-1, 6) if len(tris) > 3 else np.zeros((0, 6))
    T2 = np.stack(tris[-3:], 1).reshape(-1, 6)
    return np.concatenate([T1, T2]).astype(np.float32)


def _saz_mesh(A, P, N, tohum, bos):
    """sazlik: kiyi boyunca gurultu maskeli kumeler (su icinde ve kiyida)."""
    rng = np.random.default_rng(tohum + 333)
    base = [_proto_ot(50 + k, 30, 1.7, 0.22, 0.028) for k in range(3)]
    out = []
    m = fbm(P[:, 0] / 70.0, P[:, 1] / 70.0, tohum + 444, 3)
    for i in range(0, len(P), 2):
        if m[i] < 0.5:
            continue
        x0, z0 = P[i]
        if any((x0 - bx) ** 2 + (z0 - bz) ** 2 < (br + 4) ** 2 for (bx, bz, br) in bos):
            continue
        for _ in range(int(4 + 12 * _sm((m[i] - 0.5) / 0.12))):
            d = rng.uniform(-3.0, 0.6)
            q = P[i] + N[i] * d + rng.normal(0, 1.3, 2)
            y = float(A.h(q[0], q[1]))
            y = max(y, -0.6)
            s = rng.uniform(0.7, 1.25)
            out.append(_inst_many(base[int(rng.integers(0, 3))], np.array([[q[0], y - 0.05, q[1]]]),
                                  np.array([rng.uniform(0, 6.28)]), np.array([[s, s, s]])))
    return _cat(out)


def _yol_seritleri(A, yollar, hfun):
    """yol kenari: asfaltin altindan 4 m disariya cakil -> toprak -> cim gecisi (yolkenari deseni)."""
    out = []
    for pts, w in yollar:
        P = np.array(_resample(pts, 3.0), float)
        if len(P) < 2:
            continue
        d = np.gradient(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        N = np.stack([-d[:, 1], d[:, 0]], 1)
        h = w / 2
        for sg in (-1, 1):
            offs = [sg * (h - 0.4), sg * (h + 0.4), sg * (h + 1.2), sg * (h + 2.2), sg * (h + 3.2), sg * (h + 4.2)]
            encs = [0.2 + 0.8 * min(1.0, max(0.0, abs(o) - h) / 4.0) for o in offs]
            out.append(_serit(A, P, N, offs, encs, hfun, 0.05, closed=False))
    return _cat(out)


# ----------------------------------------------------------------- kameraya yakin cim demetleri (dinamik hucreler)
HUCRE = 12.0


def _engeller(items):
    """cevre eklenmeden once sahnede olan, zemine oturan buyuk nesnelerin ayak izleri: (Minv, lo, hi, cx, cz, r)."""
    out = []
    for (key, fn, M, mat) in items:
        M = np.asarray(M, float)
        b = _BND.get(key)
        if b is None:
            try:
                v = np.asarray(fn(), np.float64)[:, :3]
                b = (v.min(0), v.max(0))
            except Exception:
                b = None
            _BND[key] = b
        if b is None:
            continue
        lo, hi = b
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        wc = corners @ M[:3, :3].T + M[:3, 3]
        if wc[:, 1].min() > 1.5 or wc[:, 1].max() < -0.5:
            continue
        r = 0.5 * math.hypot(wc[:, 0].max() - wc[:, 0].min(), wc[:, 2].max() - wc[:, 2].min())
        if r < 1.2:
            continue
        out.append((np.linalg.inv(M), lo, hi, float(wc[:, 0].mean()), float(wc[:, 2].mean()), r))
    return out


_BND = {}


def _hucre_mesh(st, kx, kz, lod, eng):
    A = st["A"]
    rng = np.random.default_rng(abs(hash((kx, kz, lod, 7))) % (2 ** 31))
    n = int(HUCRE * HUCRE * {0: 12.0, 1: 6.5, 2: 2.6}[lod])
    x = (kx + rng.uniform(0, 1, n)) * HUCRE
    z = (kz + rng.uniform(0, 1, n)) * HUCRE
    ok = np.ones(n, bool)
    if st.get("gol") is not None:
        ok &= A.gol_d(x, z) > 2.0
    for (bx, bz, br) in st["bos_all"]:
        ok &= (x - bx) ** 2 + (z - bz) ** 2 > br * br
    for pts, w in st["yollar"]:
        ok &= _dist_poly(x, z, pts) > w * 0.5 + 1.0
    y = A.h(x, z)
    cxm, czm = (kx + 0.5) * HUCRE, (kz + 0.5) * HUCRE
    for (Mi, lo, hi, ex, ez, r) in eng:
        if (ex - cxm) ** 2 + (ez - czm) ** 2 > (r + HUCRE) ** 2:
            continue
        p = np.stack([x, y + 0.1, z], 1) @ Mi[:3, :3].T + Mi[:3, 3]
        m = 0.35 / max(1e-6, float(np.abs(Mi[:3, :3]).max()))
        inside = ((p[:, 0] > lo[0] - m) & (p[:, 0] < hi[0] + m) & (p[:, 2] > lo[2] - m) & (p[:, 2] < hi[2] + m) &
                  (p[:, 1] > lo[1] - 1.0) & (p[:, 1] < hi[1] + 1.0))
        ok &= ~inside
    x, z, y = x[ok], z[ok], y[ok]
    cy = float(y.min()) if len(y) else 0.0
    out = []
    k = len(x)
    var = rng.integers(0, 4, k)
    s = rng.uniform(0.45, 1.2, k) * (1.0 if lod < 2 else 1.1)
    s = s * _bicim(st, x, z)
    rot = rng.uniform(0, 6.283, k)
    for v in range(4):
        base = _PR.get(("ot", v))
        if base is None:
            base = _PR[("ot", v)] = _proto_ot(v, 9, 0.45, 0.3, 0.02)
        sel = var == v
        P = np.stack([x[sel] - cxm, y[sel] - cy - 0.03, z[sel] - czm], 1)
        out.append(_inst_many(base, P, rot[sel], np.stack([s[sel]] * 3, 1)))
    return _cat(out), cy


def _bicim(st, x, z):
    """saha cimi bicilmis: saha yaricapi icinde demet boyu 0,28; disarida yuksek ot (yumusak gecis)."""
    c = st["A"].c
    r = np.hypot(np.asarray(x) - c[0], np.asarray(z) - c[2])
    return 0.28 + 0.72 * _sm((r - st["R"] * 0.9) / 80.0)


def _yakin_cim(S, st, eye, t, n_once):
    A = st["A"]
    ge = float(A.h(eye[0], eye[2]))
    if eye[1] - ge > 40.0:
        return
    if "eng" not in st:
        st["eng"] = _engeller(S.items[:n_once])
    eng = st["eng"]
    Rr = 54.0
    k0x, k1x = int(math.floor((eye[0] - Rr) / HUCRE)), int(math.floor((eye[0] + Rr) / HUCRE))
    k0z, k1z = int(math.floor((eye[2] - Rr) / HUCRE)), int(math.floor((eye[2] + Rr) / HUCRE))
    for kx in range(k0x, k1x + 1):
        for kz in range(k0z, k1z + 1):
            cx, cz = (kx + 0.5) * HUCRE, (kz + 0.5) * HUCRE
            d = math.hypot(cx - eye[0], cz - eye[2])
            if d > Rr:
                continue
            lod = 0 if d < 16.0 else (1 if d < 32.0 else 2)
            key = ("cvh_%s_%d_%d_%d" % (st["key"], kx, kz, lod))
            ent = st["hucre"].get(key)
            if ent is None:
                ent = st["hucre"][key] = _hucre_mesh(st, kx, kz, lod, eng)
            mesh, cy = ent
            ph = cx * 0.045 + cz * 0.03
            sw = 0.05 * math.sin(t * 2.3 - ph) + 0.02 * math.sin(t * 4.1 - ph * 1.7)
            Msw = T4((cx, cy, cz)) @ np.array([[1, sw, 0, 0], [0, 1, 0, 0], [0, sw * 0.5, 1, 0], [0, 0, 0, 1]], float)
            S.add((key, (lambda m=mesh: m)), Msw, OT2)


def _gorus_ok(x, z, y, hgt, gorus, on_r=300.0):
    """_yerlesim'deki bakis cizgisi kurali (agac tepesi cizgiyi kesiyorsa ya da alcak kameranin on planindaysa False)."""
    ok = np.ones(len(x), bool)
    for (e, tg) in gorus:
        e = np.asarray(e, float)
        tg = np.asarray(tg, float)
        d = tg - e
        L2 = d[0] ** 2 + d[2] ** 2 + 1e-9
        s = ((x - e[0]) * d[0] + (z - e[2]) * d[2]) / L2
        sc = np.clip(s, 0, 1)
        px, pz = e[0] + d[0] * sc, e[2] + d[2] * sc
        hd = np.sqrt((x - px) ** 2 + (z - pz) ** 2)
        yl = e[1] + d[1] * sc
        w = 30.0 + 0.06 * np.sqrt(L2) * sc
        blk = (hd < w) & (y + hgt * 1.1 > yl - 3.0) & (s > -0.05)
        near = (x - e[0]) ** 2 + (z - e[2]) ** 2 < 70.0 ** 2
        fw = math.atan2(d[0], d[2])
        da = np.abs((np.arctan2(x - e[0], z - e[2]) - fw + math.pi) % (2 * math.pi) - math.pi)
        on = (e[1] < 150.0) & ((x - e[0]) ** 2 + (z - e[2]) ** 2 < on_r ** 2) & (da < 0.66)
        ok &= ~(blk | near | on)
    return ok


def _yesil_hazirla(st, key, A, c, yaricap, tohum, gol, gorus, bos_all, sa, T, B, half_in, R_dis):
    """3. asama: agac ozellikleri (cesit, renk, en), orman kenarinda genc agaclar, kodlu arazi, kiyi, su, saz, yol kenari."""
    rng = np.random.default_rng(tohum + 555)
    # genc agaclar: orman kenari calilarinin bir kismi (4-7,5 m)
    pick = rng.uniform(0, 1, len(B["x"])) < 0.3
    gx_, gz_, gy_ = B["x"][pick], B["z"][pick], B["y"][pick] - 0.1
    gh_ = rng.uniform(4.0, 7.5, len(gx_))
    okg = _gorus_ok(gx_, gz_, gy_, gh_, gorus)
    n0 = len(T["x"])
    st["R"] = float(yaricap)
    st["A"] = A
    T = {k: np.concatenate([v, {"x": gx_, "z": gz_, "y": gy_, "kind": np.ones(len(gx_), int), "hgt": gh_,
                                "rot": rng.uniform(0, 6.283, len(gx_)), "col": np.full(len(gx_), 2)}[k][okg]])
         for k, v in T.items()}
    n = len(T["x"])
    T["var"] = rng.integers(0, NV, n)
    T["wf"] = rng.uniform(0.85, 1.15, n)
    T["col2"] = np.where(T["kind"] == 0, rng.integers(0, 2, n), 2 + rng.integers(0, 4, n))
    T["hgt"] = np.where(T["kind"] == 0, T["hgt"] * 1.05, T["hgt"])
    # orman yogunlugu (gercek agac konumlarindan): zeminde orman tabani / uzaktan tac dokusu
    from scipy.ndimage import gaussian_filter
    cs = 10.0
    Rg = R_dis + 200.0
    nb = int(2 * Rg / cs)
    Hh, _, _ = np.histogram2d(T["x"] - c[0], T["z"] - c[2], bins=nb, range=[[-Rg, Rg], [-Rg, Rg]])
    Dn = gaussian_filter(Hh, 1.3)

    def forest(x, z):
        u = (np.asarray(x) - c[0] + Rg) / cs - 0.5
        v = (np.asarray(z) - c[2] + Rg) / cs - 0.5
        i = np.clip(np.floor(u).astype(int), 0, nb - 2)
        j = np.clip(np.floor(v).astype(int), 0, nb - 2)
        fu, fv = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        d = (Dn[i, j] * (1 - fu) * (1 - fv) + Dn[i + 1, j] * fu * (1 - fv) + Dn[i, j + 1] * (1 - fu) * fv +
             Dn[i + 1, j + 1] * fu * fv)
        return _sm((d - 0.12) / 0.33)

    def encf(x, z):
        lk = np.ones(np.shape(x)) if gol is None else _sm(A.gol_d(x, z) / 80.0)
        return 0.3 + 0.7 * lk + forest(x, z) * lk ** 8

    statik = st["statik"]
    statik.insert(0, ("cv2_%s_ic" % key, lambda: _grid_enc(A, c, half_in, 12.0, encf), ARAZI, T4((c[0], 0, c[2]))))
    statik.insert(1, ("cv2_%s_dis" % key, lambda: _grid_enc(A, c, 6000.0, 75.0, encf, hole=half_in, drop=0.4),
                      ARAZI.but(cast=False), T4((c[0], 0, c[2]))))
    hfun = _grid_h(A, c, half_in, 12.0)
    if gol is not None:
        P, N = _kiyi_cizgisi(A, gol)
        offs = [-14.0, -8.0, -4.0, -2.0, -0.8, 0.0, 0.8, 1.8, 3.0, 4.5, 6.5, 9.0, 12.0]
        encs = [0.2 + 0.8 * min(1.0, max(0.0, (o + 14.0) / 26.0)) for o in offs]
        statik.append(("cv2_%s_kiyi" % key, lambda: _serit(A, P, N, offs, encs, hfun, 0.1).astype(np.float32),
                       KIYI.but(cast=False), np.eye(4)))
        st["su"] = ("cv2_%s_su" % key, lambda: _su_mesh(P, N, gol, c[1]))
        st["saz"] = ("cv2_%s_saz" % key, lambda: _saz_mesh(A, P, N, tohum, bos_all))
    statik.append(("cv2_%s_yolk" % key, lambda: _yol_seritleri(A, sa["yollar"], hfun).astype(np.float32),
                   YOLKENARI.but(cast=False), np.eye(4)))
    st["key"] = key
    st["R"] = float(yaricap)
    st["hucre"] = {}
    st["bos_all"] = bos_all
    st["gol"] = gol
    return T


def _yesil_ciz(S, st, key, eye, t, sb_c, sb_r, goz, n_once):
    """agac / cali / cim karolari (yeni LOD), saz, kameraya yakin cim."""
    for kk, (cen, idx_t, idx_b, idx_g) in st["karo"].items():
        d = math.hypot(cen[0] - eye[0], cen[2] - eye[2])
        lod = 0 if d < 220.0 else (1 if d < 650.0 else (2 if d < 1500.0 else 3))
        ph = (kk[0] * 1.7 + kk[1] * 2.3)
        sway = 0.0035 * math.sin(t * 1.9 + ph) + 0.0015 * math.sin(t * 3.7 + ph * 1.3)
        Msw = T4(cen) @ np.array([[1, sway, 0, 0], [0, 1, 0, 0], [0, sway * 0.4, 1, 0], [0, 0, 0, 1]], float)
        incast = math.hypot(cen[0] - sb_c[0], cen[2] - sb_c[2]) < sb_r + KARO
        if len(idx_t):
            for col in (0, 2):                    # iki malzeme (igne / yaprak); agac basina renk sapmasi golgelendiricide
                mk = "cv2_%s_k%d_%d_c%d_l%d" % (key, kk[0], kk[1], col, lod)
                S.add((mk, (lambda i=idx_t, ce=cen, co=col, lo=lod: _tree_mesh2(st["T"], i, ce, co, lo, "yap"))),
                      Msw, YAPRAK2[col].but(cast=incast))
            if lod <= 1:
                mk = "cv2_%s_k%d_%d_odun%d" % (key, kk[0], kk[1], lod)
                S.add((mk, (lambda i=idx_t, ce=cen, lo=lod: _tree_mesh2(st["T"], i, ce, -1, lo, "odun"))), Msw,
                      KABUK.but(cast=incast))
        if len(idx_b) and d < 1400:
            bl = 0 if d < 350 else 1
            for g in range(2):
                mk = "cv2_%s_k%d_%d_cali%d_%d" % (key, kk[0], kk[1], g, bl)
                S.add((mk, (lambda i=idx_b, ce=cen, lo=bl, g=g: _bush_mesh2(st["B"], i, ce, lo, g))), Msw,
                      CALI2[g].but(cast=incast))
        if len(idx_g) and d < 380:
            mk = "cv2_%s_k%d_%d_ot" % (key, kk[0], kk[1])
            S.add((mk, (lambda i=idx_g, ce=cen: _grass_mesh2(st["G"], i, ce))), Msw, OT2)
    if "saz" in st:
        sw = 0.012 * math.sin(t * 1.7) + 0.005 * math.sin(t * 3.9)
        S.add(st["saz"], np.array([[1, sw, 0, 0], [0, 1, 0, 0], [0, sw * 0.6, 1, 0], [0, 0, 0, 1]], float), SAZ)
    if goz is not None and os.environ.get("KALITE_YAKINCIM", "1") != "0":
        _yakin_cim(S, st, np.asarray(eye, float), t, n_once)
