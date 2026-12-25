"""Ortak kucuk modeller 2: kasa, para, dron, kalp pili, akciger, dizustu, kadran (2026-12-25). Olculer temsili."""
from maket import *
YES = (126, 232, 110)
YAV = [("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB)]
ACC = (206, 218, 234)
ALTIN = Mat(srgb((214, 160, 52)), 0.45, 0.5)
KOYU_ = r((34, 38, 46))


def katki(mod, fn, ek):
    """baska betigin sahnesine cizimden hemen once ek nesne koyar."""
    old = mod.ciz
    mod.ciz = lambda S, c, t: (ek(S), old(S, c, t))[1]
    try:
        return fn()
    finally:
        mod.ciz = old


def ds(bas, buyuk, alt, s, h):
    f = lambda u, t: s8.dosya(u, t, bas, buyuk, alt, (0.28 * s, 1.05, 0.84), (0.18 * s, 0.98, 0.74), (0, 0.14, -0.06), h)
    f.__name__ = "d_" + bas[:5]
    return f


def dy(bas, buyuk, alt, s, h):
    """ayni belge, yandan yakin."""
    f = lambda u, t: s8.dosya(u + 2.0, t, bas, buyuk, alt, (-0.26 * s, 0.98, 0.88), (-0.18 * s, 0.90, 0.80), (0, 0.16, -0.05), h)
    f.__name__ = "y_" + bas[:5]
    return f


def dis(u, t, e0, e1, g0, fn, fov=50, gor=0.0, dur=3.0):
    """gercek olcekli santral dis plani + ek nesneler; gor: kule buhari."""
    S = Sahne()
    sk.ortam(S)
    cam = kc(u, e0, e1, g0, fov=fov, near=0.2, far=9000, dur=dur)
    sk.santral_sahne(S, t, goz=cam.eye)
    if gor > 0:
        sk.buhar(S, t, gorunur=gor)
    S.ssao = 0.2
    fn(S)
    return ciz(S, cam, t)


def deste(S, T, n=1, w=0.40):
    """banknot destesi (n kat)."""
    for i in range(n):
        q = T @ TRS((0.008 * math.sin(i * 2.1), 0.045 + i * 0.09, 0.008 * math.cos(i * 1.3)), ry(0.05 * math.sin(i * 3)))
        S.add(BOX, q @ TRS(s=(w, 0.082, 0.19)), r((92, 134, 92), 0.05, 0.9))
        S.add(BOX, q @ TRS(s=(0.085, 0.086, 0.194)), r((222, 214, 190), 0, 0.9))


def kasa(S, T, ac=0.0, dolu=1.0, renk=(70, 82, 98)):
    """celik kasa: 1 x 1 x 0.8, tabani y=0, kapisi +z'de soldan acilir."""
    m, ic = Mat(srgb(renk), 0.55, 0.35), r((40, 44, 52))
    k = 0.07
    S.add(BOX, T @ TRS((0, 0.5, -0.40 + k / 2), s=(1, 1, k)), m)
    for x in (-0.5 + k / 2, 0.5 - k / 2):
        S.add(BOX, T @ TRS((x, 0.5, 0), s=(k, 1, 0.8)), m)
    for y in (k / 2, 1 - k / 2):
        S.add(BOX, T @ TRS((0, y, 0), s=(1, k, 0.8)), m)
    S.add(BOX, T @ TRS((0, 0.5, -0.31), s=(0.86, 0.86, 0.02)), ic)
    S.add(BOX, T @ TRS((0, 0.50, -0.02), s=(0.86, 0.02, 0.6)), Mat(srgb((120, 128, 138)), 0.5, 0.4))
    if dolu > 0.02 and ac > 0.02:
        for kat in (0.07, 0.51):
            for x in (-0.28, 0.0, 0.28):
                for z in (-0.14, 0.10):
                    n = int(round(4 * dolu))
                    if n:
                        deste(S, T @ TRS((x, kat, z), s=(0.62, 0.95, 1.0)), n)
    D = T @ TRS((-0.5, 0.5, 0.40), ry(-ac * 1.95)) @ TRS((0.5, 0, 0.035))
    S.add(BOX, D @ TRS(s=(0.985, 0.985, 0.07)), m)
    S.add(BOX, D @ TRS((0, 0, 0.037), s=(0.84, 0.84, 0.012)), Mat(srgb(tuple(int(c * 1.25) for c in renk)), 0.55, 0.35))
    S.add(CYL, D @ TRS((0.05, 0, 0.055), rx(math.pi / 2), (0.15, 0.05, 0.15)), Mat(srgb((178, 184, 190)), 0.4, 0.6))
    for i in range(3):
        a = i * math.pi / 3 + ac * 3
        S.add(CYL, D @ align((0.05 - 0.22 * math.cos(a), -0.22 * math.sin(a), 0.095), (0.05 + 0.22 * math.cos(a), 0.22 * math.sin(a), 0.095), 0.016), Mat(srgb((200, 204, 208)), 0.35, 0.7))
    S.add(SPH, D @ TRS((0.05, 0, 0.10), s=0.045), Mat(srgb((200, 204, 208)), 0.35, 0.7))


def sikke(S, p, a=0.0, b=0.12):
    S.add(CYL, TRS(tuple(p), ry(a) @ rx(math.pi / 2), (b, b * 0.22, b)), ALTIN)


def dron(S, T, t):
    """dort pervaneli dron, ~1 m."""
    g, m = Mat(srgb((52, 56, 64)), 0.55, 0.1), Mat(srgb((150, 156, 164)), 0.45, 0.5)
    S.add(L.YASTIK, T @ TRS((0, 0, 0), s=(0.20, 0.075, 0.27)), g)
    S.add(L.YASTIK, T @ TRS((0, 0.06, 0.02), s=(0.13, 0.04, 0.17)), r((214, 110, 34)))
    for sx in (-1, 1):
        for sz in (-1, 1):
            e = np.array((0.42 * sx, 0.05, 0.40 * sz))
            S.add(CYL, T @ align((0.12 * sx, 0.01, 0.14 * sz), tuple(e), 0.022), g)
            S.add(CYL, T @ TRS(tuple(e + [0, 0.02, 0]), s=(0.045, 0.09, 0.045)), m)
            S.add(CYL, T @ TRS(tuple(e + [0, 0.075, 0]), s=(0.245, 0.004, 0.245)), Mat(srgb((170, 178, 186)), 0.6, alpha=0.22, cast=False))
            for q in (0, 1):
                S.add(BOX, T @ TRS(tuple(e + [0, 0.075, 0]), ry(t * 23 * sx * sz + q * math.pi / 2), (0.47, 0.008, 0.035)), KOYU_)
            S.add(SPH, T @ TRS(tuple(e + [0, -0.045, 0]), s=0.024), r((235, 60, 40) if sz > 0 else (70, 220, 100), 1.0))
        S.add(CYL, T @ align((0.11 * sx, -0.04, 0), (0.19 * sx, -0.21, 0), 0.012), g)
        S.add(CYL, T @ align((0.19 * sx, -0.21, -0.20), (0.19 * sx, -0.21, 0.20), 0.012), g)
    S.add(SPH, T @ TRS((0, -0.10, 0.17), s=0.058), KOYU_)
    S.add(CYL, T @ TRS((0, -0.10, 0.225), rx(math.pi / 2), (0.028, 0.02, 0.028)), Mat(srgb((60, 90, 140)), 0.25, 0.3))


def pil(S, T, kesik=0.0, isi=1.0):
    """kalp pili: yuvarlatilmis metal govde (genislik ~2), ustte baglanti blogu ve kablo; kesik: govde saydamlasir."""
    m = Mat(srgb((178, 184, 192)), 0.42, 0.55, pat="fircali", scale=1.5)
    if kesik > 0.02:
        S.add(CYL, T @ TRS((-0.34, -0.10, 0), rz(math.pi / 2), (0.21, 0.62, 0.17)), Mat((0.30, 0.12, 0.05), 0.8, emi=(0.80 * isi, 0.24 * isi, 0.03 * isi)))
        for x in (-0.68, 0.0):
            S.add(CYL, T @ TRS((x, -0.10, 0), rz(math.pi / 2), (0.24, 0.07, 0.19)), Mat(srgb((196, 200, 206)), 0.4, 0.6))
        S.add(BOX, T @ TRS((0.47, -0.10, 0.0), s=(0.62, 0.74, 0.05)), r((36, 104, 70)))
        for i in range(9):
            S.add(BOX, T @ TRS((0.27 + 0.20 * (i % 3), 0.14 - 0.24 * (i // 3), 0.05), s=(0.12, 0.13, 0.05)), KOYU_ if i % 2 else ALTIN)
        S.light(tuple((T @ np.array([-0.34, -0.1, 0.9, 1.0]))[:3]), 2.2, (1.0, 0.5, 0.18), 0.8 * isi)
        m = m.but(alpha=1.0 - 0.80 * kesik, cast=False)
    S.add(L.YASTIK, T @ TRS((0, -0.08, 0), s=(1.0, 0.82, 0.27)), m)
    S.add(L.YASTIK, T @ TRS((0.10, 0.80, 0), s=(0.62, 0.22, 0.20)), Mat(srgb((132, 164, 186)), 0.35, 0.0))
    for x in (-0.14, 0.32):
        S.add(CYL, T @ TRS((x, 0.80, 0.19), rx(math.pi / 2), (0.075, 0.03, 0.075)), ALTIN)
    q = np.linspace(0, 1, 60)
    pts = np.stack([0.70 + 0.55 * np.sin(q * 2.6), 0.80 + 0.35 * np.sin(q * 5.0) - 1.9 * q ** 2, 0.02 + 0.10 * np.sin(q * 6)], 1)
    S.add(("mk_pilk", lambda: m_tube(pts, 0.050, 14)), T, r((214, 208, 196), 0, 0.6))


def akciger(S, T, t, k=1.0, u=0.0):
    """saydam akcigerler + soluk borusu; k: icine cekilen parcaciklar."""
    pm = Mat(srgb((214, 128, 128)), 0.75, alpha=0.52, cast=False)
    q = (1 - np.cos(np.linspace(0, math.pi, 60))) / 2
    pr = [(0.90 * s ** 0.42 * (1 - s) ** 0.62, -1.0 + 1.95 * s) for s in q]
    ne = 1 + 0.03 * math.sin(t * 2.2)
    for s in (-1, 1):
        S.add(("mk_akc", lambda: m_lathe(pr, 72)), T @ TRS((0.66 * s, -0.25, 0), rz(-0.10 * s), (0.95 * ne, 1.0 * ne, 0.78 * ne)), pm)
        S.add(CYL, T @ align((0, 0.42, 0), (0.46 * s, 0.02, 0), 0.075), r((232, 208, 190)))
        for a, b in (((0.46, 0.02), (0.78, -0.18)), ((0.46, 0.02), (0.56, -0.62)), ((0.78, -0.18), (0.90, -0.60)), ((0.46, 0.02), (0.66, 0.34))):
            S.add(CYL, T @ align((a[0] * s, a[1], 0.02), (b[0] * s, b[1], 0.02), 0.038), r((232, 208, 190)))
            S.add(SPH, T @ TRS((b[0] * s, b[1], 0.02), s=0.045), r((232, 208, 190)))
    S.add(CYL, T @ align((0, 0.42, 0), (0, 1.55, 0), 0.105), r((232, 208, 190)))
    for i in range(9):
        S.add(("mk_hal2", lambda: m_torus(0.108, 0.018, 48, 10)), T @ TRS((0, 0.52 + i * 0.115, 0)), r((206, 176, 158)))
    rng = np.random.default_rng(4)
    for i in range(int(34 * k)):
        s, h = (-1 if i % 2 else 1), rng.uniform(0, 1.6)
        son = np.array((s * rng.uniform(0.45, 0.88), rng.uniform(-0.75, 0.30), rng.uniform(0.15, 0.36)))
        f = clamp01((u - h) / 1.1)
        if f <= 0:
            continue
        yol = [np.array((rng.uniform(-0.05, 0.05), 1.75, 0.13)), np.array((0, 0.42, 0.13)), son]
        p = yol[0] + (yol[1] - yol[0]) * f * 2 if f < 0.5 else yol[1] + (yol[2] - yol[1]) * (f - 0.5) * 2
        S.add(SPH, T @ TRS(tuple(p), s=0.030), r((255, 140, 40), 1.0))
        S.particle(tuple((T @ np.array([*p, 1.0]))[:3]), 0.16, (1.0, 0.5, 0.15, 0.30), kind=0, add=True)


def dizustu(S, T, t, kirmizi=False):
    g = Mat(srgb((62, 66, 74)), 0.5, 0.3)
    S.add(BOX, T @ TRS((0, 0.02, 0), s=(0.90, 0.04, 0.60)), g)
    S.add(BOX, T @ TRS((0, 0.043, 0.0), s=(0.80, 0.006, 0.34)), KOYU_)
    E = T @ TRS((0, 0.04, -0.30), rx(-0.28))
    S.add(BOX, E @ TRS((0, 0.31, 0), s=(0.90, 0.60, 0.03)), g)
    S.add(BOX, E @ TRS((0, 0.31, 0.017), s=(0.83, 0.53, 0.004)), r((14, 20, 26)))
    c = (230, 70, 50) if kirmizi else (70, 220, 120)
    for i in range(11):
        w = 0.12 + 0.10 * ((i * 7 + int(t * 5)) % 6)
        S.add(BOX, E @ TRS((-0.37 + w / 2, 0.53 - i * 0.043, 0.021), s=(w, 0.016, 0.003)), r(c, 0.9))


def kadran(S, T, k, sinir=0.72, yazi="GÜÇ"):
    """buyuk gosterge: ibre k (0..1), kirmizi izin siniri."""
    S.add(CYL, T @ TRS((0, 0, -0.06), rx(math.pi / 2), (1.28, 0.16, 1.28)), Mat(srgb((66, 78, 94)), 0.5, 0.35))
    S.add(CYL, T @ TRS((0, 0, 0.03), rx(math.pi / 2), (1.16, 0.02, 1.16)), r((226, 224, 214), 0.05))
    A = lambda q: math.radians(215 - 250 * q)
    for i in range(41):
        q = i / 40
        a = A(q)
        c = (206, 48, 36) if q > sinir else (40, 150, 80)
        S.add(BOX, T @ TRS((0.98 * math.cos(a), 0.98 * math.sin(a), 0.05), rz(a), (0.15, 0.055, 0.02)), r(c, 0.15))
        if i % 5 == 0:
            S.add(BOX, T @ TRS((0.82 * math.cos(a), 0.82 * math.sin(a), 0.05), rz(a), (0.13, 0.022, 0.02)), KOYU_)
    a = A(sinir)
    S.add(BOX, T @ TRS((0.93 * math.cos(a), 0.93 * math.sin(a), 0.07), rz(a), (0.42, 0.04, 0.05)), r((206, 48, 36), 0.4))
    L.yazi(S, T @ TRS((0, -0.52, 0.05)), yazi, 0.30, L.LACI, font=XB)
    a = A(k)
    S.add(BOX, T @ TRS((0.36 * math.cos(a), 0.36 * math.sin(a), 0.09), rz(a), (0.86, 0.045, 0.02)), r((24, 30, 40)))
    S.add(SPH, T @ TRS((0, 0, 0.09), s=(0.10, 0.10, 0.05)), KOYU_)


def adam(S, x, z, a, ust, y=-1.2, **k):
    doz.insan(S, TRS((x, y, z), ry(a)), ust=srgb(ust), alt=srgb((44, 50, 66)), uzun_kol=True, **k)
