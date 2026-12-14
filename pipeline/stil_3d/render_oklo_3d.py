#!/usr/bin/env python3
"""Gercekci 3D Short: 2 milyar yillik dogal reaktor, Oklo (iki-milyar-yillik-dogal-reaktor.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-14 yerel Shorts gorevi (Bolum 3: zincirleme tepkime).
Kaynaklar (2026-12-14 acilip okundu):
IAEA, "Meet Oklo, the Earth's Two-billion-year-old only Known Natural Nuclear Reactor" (10 Agustos 2018): "All natural uranium
today contains 0.720% of U-235 ... that bit of rock from Oklo contained only 0.717%"; "they discovered a footprint of fission
products in the ore"; "natural fission that occurred over two billion years ago"; "Without water to slow the neutrons down,
controlled fission would not have been possible."
IAEA, S. Eklund, "Oklo - A Nuclear Reactor 1800 Million Years Ago": "the uranium-23[5] concentration about 2 000 million years
ago was much higher ... over 3% instead of the 0.7%"; "over a period of some hundreds of thousands of years"; "there is no risk
that the OKLO process will recur in any other mine. The concentration of U-235 has, in the course of millions of years,
decreased too far."
Gorsel: cevher taneleri, bitkisiz kadim arazi ve yer kesiti (katmanlar, catlaklardan sizan su, cevher mercegi), gaz difuzyon
tesisi, acik ocak, oran izgarasi, fisyon, suda yavaslayan notron.
"""
from short_kit import *
import render_santrifuj_3d as sc
import render_sari_pasta_3d as sp
import render_uranyum_bolunur_3d as ub
import render_basinc_kaynama_3d as rb
import cevre

ryk = sc.ryk
NAME = "iki-milyar-yillik-dogal-reaktor"
K = Kisa(NAME, vurgu=[("2 milyar", "reaktör"), "kimse", "1972", "Oklo", "%0,72'si", "düşük", "izleri", ("U-235'in", "%3'ün"),
                      ("su", "zincirleme"), "binlerce", ("olamaz", "azaldı"), "kanalda", "takip"],
         degistir={("iki", "milyar"): "2 milyar"},
         kaynak=[("Uluslararası Atom Enerjisi Ajansı (IAEA):", WHITE, F_SB), ("Meet Oklo, the Earth's Two-billion-year-old", MUTED, F_M),
                 ("only Known Natural Nuclear Reactor", MUTED, F_M), ("IAEA Bulletin: Oklo, A Nuclear Reactor", MUTED, F_M),
                 ("1800 Million Years Ago", MUTED, F_M)], bolum=3)
zt = K.zt
Z = dict(reaktor=zt("reaktör"), ama=zt("Ama"), yil72=zt("Yıl", 2), fransa=zt("Fransa'da"), gabon=zt("Gabon'daki"), gelen=zt("gelen"),
         dogal=zt("Doğal"), u1=zt("U-235'tir"), bu2=zt("Bu", 2), cevher=zt("Cevher"), izler=zt("çekirdek"), ajans=zt("Uluslararası"),
         cag=zt("çağda"), y3=zt("%3'ün"), su=zt("Cevherdeki"), notron=zt("nötronları"), yavas=zt("yavaşlattı"), zincir=zt("zincirleme"), kend=zt("kendiliğinden"),
         yuz=zt("Yüz"), bugun=zt("Bugün"), cunku=zt("çünkü"))
END0 = K.son

# ----------------------------------------------------------------- cevher tasi: koyu, kirik yuzlu; sari kabuk lekeleri
def _tas_r(d, seed):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (30, 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    h = rng.uniform(0.70, 0.98, 30)
    q = d @ n.T
    r = np.min(np.where(q > 0.12, h / np.maximum(q, 0.12), 9.0), axis=1)      # duzlemlerle kesilmis govde
    return r + 0.075 * g3(d + seed, 2.6, 5, 0.55)


def _leke(d, seed):
    return np.clip(g3(d + 5 * seed, 1.9, 5, 0.62) * 0.11 - 0.030, -0.05, 0.012)


def m_tas(seed, kabuk=False, seg=260, rings=150):
    """yumusak normalli (kose ortalamasi) duzensiz tas; kabuk: sari ikincil mineral lekeleri."""
    def R(th, ph):
        d = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1)
        r = _tas_r(d.reshape(-1, 3), seed) + (_leke(d.reshape(-1, 3), seed) if kabuk else 0.0)
        return d * r.reshape(th.shape)[..., None] * np.array([1.15, 0.82, 0.95])
    th, ph = np.meshgrid(np.linspace(0.004, math.pi - 0.004, rings + 1), np.linspace(0, 2 * math.pi, seg + 1), indexing="ij")
    P = R(th, ph)
    e = 0.006
    N = np.cross(R(th, ph + e) - R(th, ph - e), R(th + e, ph) - R(th - e, ph))
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
    N *= np.sign((N * P).sum(-1, keepdims=True) + 1e-12)
    V = np.concatenate([P, N], -1)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, c, b, a, d, c], 2).reshape(-1, 6).astype(np.float32)


CEV = Mat(srgb((66, 66, 72)), 0.62, 0.25, pat="beton", scale=2.2)
SARI = Mat(srgb((168, 142, 70)), 0.95, 0.0, pat="toprak", scale=3.0)
TABLA = Mat(srgb((70, 76, 86)), 0.9, 0.0, pat="beton", scale=1.0)


def tas(S, T, seed=3):
    S.add(("oktas%d" % seed, lambda: m_tas(seed)), T, CEV)
    S.add(("okkabuk%d" % seed, lambda: m_tas(seed, True)), T, SARI)


def tas_sahne(t, cam, poz=1.0, kor=0.0):
    """kaya bir inceleme masasinda; arkada raflar ve numune taslari."""
    S = Sahne()
    sp.ic_ortam(S, poz)
    S.shadow_box = ((0, 1, 0), 5.0)
    S.sun_dir = norm((-0.55, 0.62, 0.5))
    S.sun_col = (2.2, 2.15, 2.1)
    S.add(BOX, TRS((0, -0.1, 0), s=(9, 0.2, 5.0)), TABLA)
    S.add(BOX, TRS((0, 4, -7), s=(40, 16, 0.3)), Mat(srgb((104, 118, 136)), 0.95, 0.0, pat="boya", scale=0.3))
    for j in range(3):
        S.add(BOX, TRS((0, 0.6 + j * 2.6, -6.2), s=(22, 0.16, 1.5)), Mat(srgb((86, 92, 102)), 0.8, 0.1))
        for k in range(9):
            tas(S, TRS((-8 + k * 2.0 + 0.3 * math.sin(k * 3 + j), 1.18 + j * 2.6, -6.1), ry(k * 1.7 + j) @ rx(0.4 * k), 0.55 + 0.1 * math.sin(k * 5)), 3 + (k + j) % 3)
    tas(S, TRS((0, 0.98, 0), ry(0.5 + 0.10 * t), 1.5), 3)
    tas(S, TRS((2.5, 0.35, -1.0), ry(1.0), 0.55), 4)
    tas(S, TRS((-2.3, 0.3, 0.6), ry(2.2), 0.42), 5)
    S.light((3.0, 4.2, 3.5), 5.0, (1.0, 0.96, 0.88), 1.5)
    S.light((-3.5, 2.5, 2.0), 4.0, (0.6, 0.8, 1.0), 0.9)
    if kor > 0:
        S.light((0, 1.6, 1.9), 2.2, (1.0, 0.55, 0.15), 2.0 * kor)
        rng = np.random.default_rng(2)
        for i in range(46):
            ph = (t * 0.45 + i / 46) % 1.0
            a, b = rng.uniform(0, 6.28), rng.uniform(-0.6, 1.0)
            d = np.array([math.cos(a), b, math.sin(a)]) / math.sqrt(1 + b * b)
            S.particle(tuple(np.array([0, 1.0, 0]) + d * (1.35 + 1.3 * ph)), 0.07, (1.0, 0.68, 0.25, 0.9 * kor * (1 - ph)), add=True)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- kadim arazi ve yer kesiti (metre)
X0, X1, ZD = -70.0, 70.0, -90.0


def yuz(x, z):
    """bitkisiz kaya/kum arazi; x ~ -13 cevresinde sig dere yatagi."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    P = np.stack([x, np.zeros_like(x), z], -1)
    h = 4.2 * np.maximum(g3(P, 0.045, 6, 0.52), -0.19) + 0.5 * np.abs(g3(P, 0.5, 4))
    h = h + np.clip(-z - 22, 0, 70) * 0.09
    dere = np.exp(-((x + 12 + 3.5 * np.sin(z * 0.09)) / 4.2) ** 2)
    return h * (1 - dere) + (-2.0) * dere


def m_ust(n=(420, 270)):
    xs, zs = np.linspace(X0, X1, n[0]), np.linspace(ZD, 0.0, n[1])
    X, Zz = np.meshgrid(xs, zs, indexing="ij")
    Y = yuz(X, Zz)
    e = 0.12
    N = np.stack([-(yuz(X + e, Zz) - Y) / e, np.ones_like(Y), -(yuz(X, Zz + e) - Y) / e], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V = np.concatenate([np.stack([X, Y, Zz], -1), N], -1)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, c, b, a, d, c], 2).reshape(-1, 6).astype(np.float32)


def sinir(k, x):
    """katman ust siniri k=0 yuzey; asagi dogru dalgali."""
    if k == 0:
        return yuz(x, np.zeros_like(x))
    y = [0, -5.2, -9.4, -18.6, -26.0, -60.0][k]
    if k == 5:
        return np.full_like(x, y)
    return y + 1.7 * g3(np.stack([x, np.full_like(x, 9.0 * k), np.zeros_like(x)], -1), 0.06, 5)


def m_katman(k):
    xs = np.linspace(X0, X1, 900)
    u, a = sinir(k, xs), sinir(k + 1, xs)
    nv = 48 if k < 4 else 90
    G_ = []
    for j in range(nv + 1):
        y = u + (a - u) * j / nv
        zz = 0.75 * g3(np.stack([xs, y * 2.2, np.full_like(xs, 4.0 * k)], -1), 0.35, 6, 0.6) - 0.15
        if j in (0,) and k == 0:
            zz = zz * 0
        G_.append(np.stack([xs, y, zz], -1))
    G_ = np.array(G_)
    dx = np.gradient(G_, axis=1)
    dy = np.gradient(G_, axis=0)
    N = np.cross(dy, dx)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    N *= np.sign(N[..., 2:3] + 1e-9)
    V = np.concatenate([G_, N], -1)
    a_, b, c, d = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]
    return np.stack([a_, d, b, b, d, c], 2).reshape(-1, 6).astype(np.float32)


KAT = [Mat(srgb((126, 118, 108)), 1.0, pat="toprak", scale=0.5), Mat(srgb((120, 126, 134)), 1.0, pat="beton", scale=0.5),
       Mat(srgb((138, 128, 114)), 1.0, pat="beton", scale=0.35), Mat(srgb((104, 112, 122)), 1.0, pat="beton", scale=0.45),
       Mat(srgb((128, 122, 124)), 1.0, pat="toprak", scale=0.9)]
UST = Mat(srgb((112, 106, 100)), 1.0, pat="toprak", scale=0.35)
SU = Mat(srgb((52, 92, 118)), 0.55, 0.0, pat="su", scale=0.6)
KORD = [((1.5, -13.6), (8.4, 2.3)), ((-16.5, -12.6), (5.0, 1.5)), ((18.5, -14.6), (5.6, 1.7))]      # cevher mercekleri
CATLAK = [[(-12, -2.2), (-10.6, -4.6), (-9.4, -6.2), (-8.2, -8.4), (-5.8, -10.4), (-3.6, -12.4)],
          [(-13, -2.2), (-14.2, -5.0), (-13.8, -7.6), (-15.6, -9.8), (-16.2, -11.6)],
          [(-9.6, -1.6), (-5.2, -3.8), (-1.2, -5.8), (1.6, -8.2), (2.4, -10.0), (4.2, -11.8)],
          [(1.6, -8.2), (7.2, -9.2), (12.0, -10.8), (16.4, -13.2)],
          [(6.0, -15.2), (10.0, -17.0), (12.5, -20.6)], [(-2.0, -15.4), (-5.0, -18.0), (-6.5, -22.0)]]


_r0 = np.random.default_rng(6).uniform(-1, 1, (6, 26))


def _yol(P, s):
    P = np.asarray(P, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    d = s * L[-1]
    i = min(len(P) - 2, int(np.searchsorted(L, d, side="right")) - 1)
    f = (d - L[i]) / max(L[i + 1] - L[i], 1e-9)
    return P[i] * (1 - f) + P[i + 1] * f


def kesit(t, cam, tepki=0.0, su=1.0, poz=0.8, gun=0.0):
    S = Sahne()
    sp.mr.ortam(S)
    S.exposure = poz
    S.clouds = 0.6
    a = gun
    S.sun_dir = norm((0.5 * math.cos(a) + 0.12, 0.62, 0.62 + 0.2 * math.sin(a)))
    S.sun_col = (2.5, 2.4, 2.25)
    S.shadow_box = ((cam.tgt[0], -6, -8), 46)
    S.add(("okust", m_ust), np.eye(4), UST)
    for k in range(5):
        S.add(("okkat%d" % k, lambda k=k: m_katman(k)), np.eye(4), KAT[k])
    S.add(("okdag", lambda: cevre.m_ridge(700, 40, 130, 23, 300, 160)), np.eye(4), Mat(srgb((118, 116, 122)), 1.0, pat="toprak", scale=0.01, cast=False))
    S.add(("okarka", lambda: m_plane(1)), TRS((0, 3.2, -1090), s=(6000, 1, 2000)), Mat(srgb((108, 104, 100)), 1.0, pat="toprak", scale=0.02, cast=False))
    S.add(PLANE_HI, TRS((-12, -0.95, -46.5), s=(26, 1, 91)), SU)
    rng = np.random.default_rng(8)
    for i in range(70):                                   # yuzeyde kaya parcalari
        x, z = rng.uniform(-60, 60), rng.uniform(-60, -2.0)
        if abs(x + 12 + 3.5 * math.sin(z * 0.09)) < 6:
            continue
        s = rng.uniform(0.25, 1.1)
        S.add(ROCKS[i % 6], TRS((x, float(yuz(np.float64(x), np.float64(z))) + s * 0.25, z), ry(i) @ rx(i * 0.7), s), KAT[i % 3])
    nab = 0.75 + 0.25 * math.sin(t * 2.6)
    for i, ((x, y), (rx_, ry_)) in enumerate(KORD):       # cevher mercekleri: koyu, sari damarli; tepkimede korlasir
        e = tepki * nab
        S.add(("okmercek%d" % i, lambda i=i: m_tas(7 + i)), TRS((x, y, -0.2), s=(rx_, ry_ * 1.25, 0.9)),
              CEV.but(emi=(0.75 * e, 0.24 * e, 0.035 * e)))
        S.add(("okmkabuk%d" % i, lambda i=i: m_tas(7 + i, True)), TRS((x, y, -0.2), s=(rx_, ry_ * 1.25, 0.9)),
              SARI.but(emi=(0.55 * e, 0.24 * e, 0.035 * e)))
        if tepki > 0:
            S.light((x, y, 3.2), 6.0, (1.0, 0.55, 0.18), 1.5 * e)
            for j in range(26):                            # cevherde dolasan notron isiltilari
                ph = (t * 0.7 + rng.uniform()) % 1.0
                b = rng.uniform(0, 6.28)
                r = rng.uniform(0.2, 0.95)
                S.particle((x + math.cos(b) * r * rx_ * 0.9, y + math.sin(b) * r * ry_, 1.0), 0.34, (1.0, 0.8, 0.45, 0.85 * tepki * math.sin(math.pi * ph)), add=True)
    for i, P in enumerate(CATLAK):                         # catlaklar ve sizan su
        Q_ = np.array([_yol(P, s) for s in np.linspace(0, 1, 26)])
        Q_ = np.c_[Q_[:, 0] + 0.22 * _r0[i], Q_[:, 1], np.full(26, 0.10)]
        S.add(("okcatlak%d" % i, lambda Q_=Q_: m_tube(Q_, 0.11, 8)), np.eye(4), Mat(srgb((34, 62, 84)), 0.6, 0.0, emi=(0.0, 0.03 * su, 0.07 * su)))
        n = 16
        for j in range(n if su > 0 else 0):
            q = _yol(P, (j / n + t * 0.16) % 1.0)
            S.particle((q[0], q[1], 0.6), 0.24, (0.35, 0.8, 1.0, 0.95 * su), add=True)
    return ciz(S, cam, t)


def kk(u, e0, e1, g0, g1=None, fov=46, dur=3.0):
    return kc(u, e0, e1, g0, g1, fov, dur, near=0.3, far=6000)


# ----------------------------------------------------------------- suda yavaslayan notron (atom olcegi)
_r = np.random.default_rng(31)
MOL = [(np.array([-30 + 60 * (i + 0.5) / 34 + _r.uniform(-2, 2), _r.uniform(-17, 17), _r.uniform(-12, 8)]),
        ry(_r.uniform(0, 6.28)) @ rx(_r.uniform(0, 6.28)), _r.uniform(0, 6.28)) for i in range(34)]
ZIG = np.array([(-26, 15, 2), (-9, 5, 3), (-4, -7, 2), (5, -2, 3), (7, 5.0, 2), (12.5, 3.0, 1.5)], float)
ZT = [0.0, 0.42, 1.0, 1.7, 2.4, 3.3]


def yavas_sahne(t, u, cam):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.045, 0.095)
    S.amb, S.bloom, S.bloom_th = 1.3, 0.5, 1.3
    O_, H_ = Mat(srgb((205, 62, 58)), 0.35, emi=(0.05, 0.01, 0.01)), Mat(srgb((228, 230, 236)), 0.35, emi=(0.04, 0.04, 0.05))
    for c, R, ph in MOL:
        if np.linalg.norm(c - np.array([17, 1, 0])) < 11:
            continue
        cc = c + 0.25 * np.array([math.sin(t * 2 + ph), math.cos(t * 1.7 + ph), math.sin(t * 1.3 + ph)])
        Rt = R @ ry(t * 0.4 + ph)
        S.add(SPH, TRS(tuple(cc), s=1.25), O_)
        for sg in (-1, 1):
            S.add(SPH, TRS(tuple(cc + Rt @ np.array([math.sin(sg * 0.912), math.cos(0.912), 0]) * 1.45), s=0.78), H_)
    for k in (1, 2, 3):                                    # carpisma noktalarinda molekul
        S.add(SPH, TRS(tuple(ZIG[k] + np.array([0.6, -1.9 if k != 2 else -2.0, 0])), s=1.25), O_)
        S.add(SPH, TRS(tuple(ZIG[k] + np.array([-0.6, -0.9, 0])), s=0.78), H_)
    U = atom.get("U235")
    atom.draw(S, U.P, U.isp, (19.5, 1.0, 0.0), 0.92, R=ry(0.2 * t), glow=0.5 * fade(u, 3.1, 3.4))
    i = max([j for j in range(5) if ZT[j] <= u] or [0])
    f = clamp01((u - ZT[i]) / (ZT[i + 1] - ZT[i]))
    pos = ZIG[i] + (ZIG[i + 1] - ZIG[i]) * f
    hiz = [1.0, 0.55, 0.32, 0.2, 0.12][i]
    d = norm(ZIG[i + 1] - ZIG[i])
    if u < 3.35:
        atom.neutron(S, pos, 1.25, glow=1.2 + hiz, trail=[pos - d * 1.1 * hiz * j for j in range(1, 14) if 1.1 * hiz * j < np.linalg.norm(pos - ZIG[i]) + 0.5])
    atom.dust(S, t, n=80, R=36, a=0.1)
    return ciz(S, cam, t)


def bolunme_sahne(t, u, cam, t0=0.7):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb, S.bloom, S.bloom_th = 1.25, 0.55, 1.2
    Q_, grp, isp, cap, sep = ub.split_pts(u, t0)
    s = 0.62
    pts = (Q_ @ (ry(0.3 + 0.1 * u) @ rz(0.6)).T) * s
    hot = fade(u, t0 - 0.5, t0) * (1 - 0.6 * sep)
    for i in range(len(pts)):
        if i == cap and u < t0 - 0.3:
            continue
        if grp[i] == 2 and sep > 0:
            atom.neutron(S, pts[i], s, glow=1.3)
            continue
        m = atom.PROTON if isp[i] else atom.NEUTRON
        if hot > 0:
            m = m.but(emi=tuple(x + y * hot for x, y in zip(m.emi, (0.6, 0.26, 0.06))))
        S.add(SPH, TRS(tuple(pts[i]), s=s), m)
    if sep > 0:
        S.particle((0, 0, 0), 24 * sep + 6, (1.0, 0.8, 0.5, min(0.8, 2.2 * sep * (1 - sep))), add=True)
    atom.dust(S, t, n=110, R=50, a=0.14)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # bu kaya: yakin
    return tas_sahne(t, kc(u, (3.6, 3.6, 9.4), (2.4, 3.1, 8.6), (0, 0.8, 0), fov=44))


def sh_a2(u, t):        # reaktor gibi calisti: yer kesiti, korlasan cevher
    return kesit(t, kk(u, (7, -3.0, 44), (5, -5.0, 38), (1, -9.0, 0)), tepki=fade(u, 0.1, 0.9))


def sh_a3(u, t):        # ama onu kimse yapmadi: bitkisiz arazi, dere
    return kesit(t, kk(u, (12, 9.5, 14), (8, 9.0, 10), (-9, 0.5, -34), (-9, 1.0, -36), 50), tepki=0.6)


def sh_f1(u, t):        # 1972 Fransa: gaz difuzyon tesisi
    return sc.difuzyon_sahne(t, kc(u, (8.5, 6.5, 6.0), (7.6, 6.2, 4.4), (0, 2.0, -12), (0, 2.0, -14), 48, near=0.1))


def sh_g0(u, t):        # Gabon'daki Oklo madeni: acik ocak
    return sp.sh_m1(u, t)


def sh_g2(u, t):        # uranyum olculuyor: numune
    return tas_sahne(t, kc(u, (-5.0, 3.2, 8.2), (-4.4, 3.1, 7.8), (0, 0.8, 0), fov=44))


def acam(u, t, d0, d1, dy=0.0, fov=44):
    """kamera, ilk amber kurenin disindan bakar (kure hep onde)."""
    p = ry(0.12 * t) @ ryk._GRID[ryk._ORDER[0]]
    d = norm(p * np.array([1, 0.25, 1]) + 1e-6)
    k = u / 3.0
    yan = np.cross(d, (0, 1, 0))
    eye = p + (d + yan * (0.28 - 0.16 * k) + np.array([0, 0.16, 0])) * (d0 + (d1 - d0) * k)
    return Cam(tuple(eye), tuple(p * 0.75 + np.array([0, dy, 0])), fov=fov, aperture=0.12)


def sh_o1(u, t):        # dogal uranyum: oran izgarasi, tek amber
    return ryk.oran_sahne(t, acam(u, t, 30, 26, 1.5), 1.0, hl=sm(u / 1.2))


def sh_o1b(u, t):       # ayni izgara, amber tek kure yakin
    return ryk.oran_sahne(t, acam(u, t, 17, 14, 0.5), 1.0, hl=1.0)


def sh_o2(u, t):        # bu ornekte biraz dusuk: kaya, baska aci
    return tas_sahne(t, kc(u, (6.2, 4.8, 6.6), (5.5, 4.5, 6.2), (0, 0.8, 0), fov=44))


def sh_c1(u, t):        # cevher incelenince: yakin kabuk
    return tas_sahne(t, kc(u, (-2.9, 3.5, 9.6), (-2.2, 3.2, 8.8), (0.0, 0.8, 0), fov=42))


def sh_c2(u, t):        # cekirdek bolunmesinin izleri
    return bolunme_sahne(t, u, kc(u, (3, 4, 46), (2, 5, 50), (0, 0, 0), fov=42))


def sh_e1(u, t):        # IAEA: kadim arazi, yan
    return kesit(t, kk(u, (-34, 12, 20), (-30, 11.5, 18), (-4, -1, -24), fov=48), tepki=0.0)


def sh_o3(u, t):        # o cagda %3'un ustunde: amber kureler artar
    n = 1.0 + 4.0 * sm((t - Z["y3"] + 0.5) / 1.2)
    return ryk.oran_sahne(t, ryk.gcam(u, 42, 37, -0.2, 0.3, 0.2, tgt=(0, 3.5, 0)), n, hl=0.6)


def sh_s1(u, t):        # cevherdeki su: catlaklardan sizinti
    return kesit(t, kk(u, (-9, -4.5, 25), (-5, -7.5, 23), (-6, -6.5, 0), (-2.5, -9.5, 0), 46), tepki=0.0)


def sh_s2(u, t):        # notronlari yavaslatti
    return yavas_sahne(t, u * 2.2 + 0.2, kc(u * 1.6, (-2, 5, 50), (4, 4, 45), (0, 0, 0), (4, 0, 0), 44))


def sh_z1(u, t):        # zincirleme tepkime
    return rk.zincir_sahne(t, u * 1.3 + 0.9, "ust", lambda ev, uu: rk.zcam(ev, uu, 112, 0.5 + 0.05 * u, 0.15))


def sh_z2(u, t):        # kendiliginden basladi: cevher korlasir, yakin
    return kesit(t, kk(u, (6, -9.5, 24), (4.5, -10.5, 21), (1.2, -13.0, 0), fov=46), tepki=fade(u, 0.0, 0.7))


def sh_y1(u, t):        # yuz binlerce yil: genis, gunes kayar
    return kesit(t, kk(u, (-6, 5, 50), (4, 4, 48), (1, -7.0, 0), fov=48), tepki=1.0, gun=2.2 * u)


def sh_b1(u, t):        # bugun bir daha olamaz: cevher sogur
    return kesit(t, kk(u, (12, -2.0, 34), (10, -3.0, 32), (2, -10.0, 0), fov=46), tepki=1.0 - fade(u, 0.1, 1.0))


def sh_b2(u, t):        # U-235 zamanla azaldi: amber azalir
    n = 5.0 - 4.0 * sm((u - 0.3) / 1.8)
    return ryk.oran_sahne(t, ryk.gcam(u, 40, 37, 0.9, 0.25, 0.15, tgt=(0, 3.5, 0)), n, hl=0.6)


def sh_son(u, t):
    return tas_sahne(t, kc(u, (3.4, 3.6, 9.2), (2.2, 3.3, 8.9), (0, 0.8, 0), fov=44, dur=4.5))


SHOTS = [(-1.0, sh_a1), (Z["reaktor"] - 0.2, sh_a2), (Z["ama"] - 0.1, sh_a3), (Z["yil72"] - 0.1, sh_f1), (Z["gabon"] - 0.15, sh_g0),
         (Z["gelen"] - 0.1, sh_g2), (Z["dogal"] - 0.1, sh_o1), (Z["dogal"] + 2.2, sh_o1b), (Z["bu2"] - 0.1, sh_o2),
         (Z["cevher"] - 0.1, sh_c1), (Z["izler"] - 0.2, sh_c2), (Z["ajans"] - 0.1, sh_e1), (Z["cag"] - 0.1, sh_o3), (Z["su"] - 0.1, sh_s1),
         (Z["notron"] - 0.05, sh_s2), (Z["zincir"] - 0.1, sh_z1), (Z["kend"] - 0.1, sh_z2), (Z["yuz"] - 0.1, sh_y1), (Z["bugun"] - 0.1, sh_b1),
         (Z["cunku"] - 0.1, sh_b2), (END0, sh_son)]


def yazilar(img, t):
    k0 = fade(t, -0.2, 0.15)
    if t < Z["yil72"]:
        kutu(img, t, -1.0, Z["ama"] - 0.05, [("BU KAYA", WHITE, 96, None), ("2 MİLYAR YIL ÖNCE", AMBER, 84, None), ("REAKTÖRDÜ", WHITE, 96, None)])
        kutu(img, t, Z["ama"] - 0.05, Z["yil72"] - 0.1, [("AMA ONU", WHITE, 90, None), ("KİMSE YAPMADI", AMBER, 92, None)])
    kutu(img, t, Z["yil72"], Z["gabon"] - 0.1, [("FRANSA", WHITE, 84, None), ("1972", AMBER, 120, None)])
    kutu(img, t, Z["gabon"], Z["dogal"] - 0.1, [("OKLO MADENİ", AMBER, 92, None), ("GABON", WHITE, 84, None)])
    kutu(img, t, Z["dogal"], Z["bu2"] - 0.1, [("DOĞAL URANYUM", WHITE, 78, None), ("%0,720 U-235", AMBER, 96, None)])
    kutu(img, t, Z["bu2"], Z["cevher"] - 0.1, [("DOĞAL: %0,720", WHITE, 72, None), ("BU KAYA: %0,717", AMBER, 84, None)])
    kutu(img, t, Z["cevher"], Z["ajans"] - 0.1, [("CEVHERİN İÇİNDE", WHITE, 78, None), ("FİSYON İZLERİ", AMBER, 92, Z["izler"])])
    kutu(img, t, Z["ajans"], Z["cag"] - 0.1, [("ULUSLARARASI ATOM", CYAN, 64, None), ("ENERJİSİ AJANSI (IAEA)", CYAN, 64, None)])
    kutu(img, t, Z["cag"], Z["su"] - 0.1, [("BUGÜN: %0,72 U-235", WHITE, 66, None), ("O ÇAĞDA: > %3", AMBER, 92, Z["y3"])])
    kutu(img, t, Z["su"], Z["zincir"] - 0.1, [("SU, NÖTRONLARI", WHITE, 80, None), ("YAVAŞLATTI", CYAN, 92, Z["yavas"] - 0.2)])
    kutu(img, t, Z["zincir"], Z["yuz"] - 0.1, [("ZİNCİRLEME TEPKİME", WHITE, 70, None), ("KENDİLİĞİNDEN BAŞLADI", AMBER, 64, Z["kend"])])
    kutu(img, t, Z["yuz"], Z["bugun"] - 0.1, [("YÜZ BİNLERCE YIL", AMBER, 86, None), ("SÜRDÜ", WHITE, 92, None)])
    kutu(img, t, Z["bugun"], END0, [("BUGÜN OLAMAZ", WHITE, 88, None), ("U-235 ÇOK AZALDI", AMBER, 78, Z["cunku"])])


K.kur("render_oklo_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
