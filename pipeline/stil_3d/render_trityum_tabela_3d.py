#!/usr/bin/env python3
"""Gercekci 3D Short: Pilsiz cikis tabelasi nasil yanar? (pilsiz-cikis-tabelasi-nasil-yanar.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-14 yerel Shorts gorevi (Bolum 7: radyasyon ve doz; trityum).
Kaynaklar (2026-12-14 acilip okundu):
ABD EPA RadTown, "Tritium in Exit Signs": "Tritium exit signs will glow without electricity or batteries for more than 10 years.";
"radioactive particles from tritium decay and hit a small bit of material called a phosphor, making it fluoresce or emit light.";
"If a tritium exit sign is damaged, the tritium could be released."; "If a tritium exit sign is broken, never tamper with it. Leave
the area immediately and call for help."; "Unwanted tritium exit signs may not be put into ordinary trash".
ABD NRC, "Backgrounder on Tritium EXIT Signs": "Tritium ... is a form of hydrogen. In EXIT signs, tritium gas is contained in
sealed glass tubes lined with a light-emitting compound. The tritium gives off low-energy beta radiation that causes the lining to
glow. This type of radiation cannot penetrate a sheet of paper or clothing."; "can be used where it is hard to install electric
signs, such as above doors."
"""
from short_kit import *
import birincil as bi
import santral

NAME = "pilsiz-cikis-tabelasi-nasil-yanar"
K = Kisa(NAME, vurgu=["kablosu", ("10", "ışık"), "cam", ("trityum", "radyoaktif"), "beta", ("kaplamaya", "parlar"), "görünür", "kapıların",
                      "kağıdı", "kırılırsa", ("dokunma", "uzaklaş"), "atılmaz", "kanalda", "takip"],
         degistir={("on", "yıldan"): "10 yıldan"} if False else {("on",): "10"},
         kaynak=[("ABD Çevre Koruma Ajansı (EPA):", WHITE, F_SB), ("Tritium in Exit Signs", MUTED, F_M),
                 ("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on Tritium EXIT Signs", MUTED, F_M)])
zt = K.zt
Z = dict(kablosu=zt("kablosu"), ama=zt("Ama"), on=zt("on"), sirri=zt("Sırrı"), tup=zt("Tüplerin"), hid=zt("hidrojenin"), beta1=zt("Trityum", 2),
         parca=zt("Parçacıklar"), carpar=zt("çarpar"), parlar=zt("kaplama"), bu=zt("Bu", 2), kes=zt("kesilse"), cikis=zt("çıkış"), kablo=zt("Kablo"),
         nrc=zt("Amerikan"), isinim=zt("ışınım"), kagit=zt("kağıdı"), ama2=zt("Ama", 2), gaz=zt("gaz"), dokun=zt("dokunma"), uzak=zt("uzaklaş"),
         eski=zt("Eskiyen"))
END0 = K.son

YESIL = (0.16, 1.05, 0.34)
KOYU_P = Mat(srgb((22, 40, 34)), 0.75, 0.0)
CERCEVE = Mat(srgb((150, 154, 158)), 0.6, 0.35, pat="fircali", scale=0.2)
BEYAZ = Mat(srgb((196, 200, 202)), 0.7, 0.0)
SIYAH = Mat(srgb((26, 26, 28)), 0.7, 0.0)
SARI_E = Mat(srgb((214, 176, 40)), 0.85, 0.0)
CAM_T = Mat(srgb((200, 226, 220)), 0.08, 0.0, alpha=0.22, cast=False)


# ----------------------------------------------------------------- tabela (birim cm, yuz +z)
def _cr_yol(P, n=14):
    P = [np.asarray(p, float) for p in P]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for j in range(n):
            out.append(dk_cr(P[i - 1], P[i], P[i + 1], P[i + 2], j / n))
    out.append(P[-2])
    return np.array(out)


def dk_cr(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def _yay(cx, cy, rx_, ry_, a0, a1, n=30):
    return [(cx + rx_ * math.cos(math.radians(a)), cy + ry_ * math.sin(math.radians(a)), 0) for a in np.linspace(a0, a1, n)]


def _sedil(x, y):
    return [(x, y, 0), (x + 0.1, y - 1.0, 0), (x + 1.0, y - 1.6, 0), (x + 0.7, y - 2.6, 0), (x - 0.7, y - 2.7, 0)]


def harfler():
    """CIKIS (Turkce harflerle) cam tup yollari; taban y=0, boy 12."""
    H = 12.0
    L, x = [], 0.0
    L.append(np.array(_yay(x + 4.4, H / 2, 4.4, H / 2, 48, 312)))                       # C
    L.append(_cr_yol(_sedil(x + 4.4, -0.9), 8))
    x += 8.4 + 3.0
    L.append(np.array([(x, 0, 0), (x, H / 2, 0), (x, H, 0)]))                            # I
    x += 3.4
    L.append(np.array([(x, 0, 0), (x, H / 2, 0), (x, H, 0)]))                            # K
    L.append(np.array([(x + 1.5, H * 0.52, 0), (x + 4.4, H * 0.76, 0), (x + 7.2, H, 0)]))
    L.append(np.array([(x + 1.5, H * 0.48, 0), (x + 4.4, H * 0.24, 0), (x + 7.4, 0, 0)]))
    x += 7.4 + 3.4
    L.append(np.array([(x, 0, 0), (x, H / 2, 0), (x, H, 0)]))                            # I
    x += 3.2
    L.append(_cr_yol([(x + 7.4, H * 0.82, 0), (x + 5.8, H * 0.97, 0), (x + 3.7, H, 0), (x + 1.2, H * 0.90, 0), (x + 0.6, H * 0.73, 0), (x + 1.8, H * 0.58, 0),
                      (x + 4.2, H * 0.49, 0), (x + 6.7, H * 0.37, 0), (x + 7.4, H * 0.22, 0), (x + 6.2, H * 0.05, 0), (x + 3.7, 0, 0), (x + 1.4, H * 0.05, 0), (x, H * 0.19, 0)], 10))   # S
    L.append(_cr_yol(_sedil(x + 3.7, -0.9), 8))
    w = x + 7.4
    return [p - np.array([w / 2, H / 2 - 0.9, 0]) for p in L], w


HARF, HW = harfler()
PW, PH = 54.0, 22.0


def m_dilim(a0, a1, r0, r1, n=14):
    tris = []
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        p = [(r0 * math.cos(a), r0 * math.sin(a), 0), (r1 * math.cos(a), r1 * math.sin(a), 0), (r1 * math.cos(b), r1 * math.sin(b), 0), (r0 * math.cos(b), r0 * math.sin(b), 0)]
        for k in (0, 1, 2, 0, 2, 3):
            tris.append((*p[k], 0, 0, 1))
    return np.array(tris, np.float32)


def tabela(S, T, parlak=1.0, kirik=False, isik=True, cam=True):
    S.add(BOX, T @ TRS((0, 0, -1.6), s=(PW, PH, 3.0)), BEYAZ)                         # govde (arkasi duz: pil ve kablo yok)
    S.add(BOX, T @ TRS((0, 0, 0.0), s=(PW - 1.6, PH - 1.6, 0.4)), KOYU_P)
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * (PW / 2 - 0.3), 0, 0.5), s=(0.9, PH, 1.6)), CERCEVE)
        S.add(BOX, T @ TRS((0, sx * (PH / 2 - 0.3), 0.5), s=(PW, 0.9, 1.6)), CERCEVE)
        for sy in (-1, 1):
            S.add(CYL, T @ TRS((sx * (PW / 2 - 2.2), sy * (PH / 2 - 2.2), 0.35), rx(math.pi / 2), (0.5, 0.4, 0.5)), CERCEVE)
    for i, P in enumerate(HARF):
        sonuk = kirik and i in (2, 3, 4)
        p = parlak * (0.04 if sonuk else 1.0)
        e = tuple(c * p for c in YESIL)
        if not (kirik and i in (3,)):
            S.add(("tt_ic%d" % i, lambda P=P: m_tube(P, 0.60, 14)), T @ TRS((0, 0, 1.2)), Mat(srgb((120, 170, 130)), 0.7, 0.0, emi=e))
            for q in (P[0], P[-1]):
                S.add(SPH_LO, T @ TRS(tuple(q + (0, 0, 1.2)), s=0.60), Mat(srgb((120, 170, 130)), 0.7, 0.0, emi=e))
            if cam:
                S.add(("tt_cam%d" % i, lambda P=P: m_tube(P, 0.80, 14)), T @ TRS((0, 0, 1.2)), CAM_T)
    # uyari etiketi (radyasyon isareti)
    E_ = T @ TRS((PW / 2 - 4.6, -PH / 2 + 2.6, 0.25))
    S.add(BOX, E_ @ TRS((0, 0, 0), s=(4.2, 2.6, 0.1)), SARI_E)
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        S.add(("tt_dilim%d" % k, lambda a=a: m_dilim(a - 0.5, a + 0.5, 0.28, 1.0)), E_ @ TRS((-1.0, 0, 0.07)), SIYAH)
    S.add(CYL, E_ @ TRS((-1.0, 0, 0.06), rx(math.pi / 2), (0.19, 0.03, 0.19)), SIYAH)
    for k in range(3):
        S.add(BOX, E_ @ TRS((1.0, 0.6 - 0.5 * k, 0.07), s=(1.6 - 0.3 * (k == 2), 0.18, 0.02)), SIYAH)
    if isik and parlak > 0:
        M = T @ np.array([0, 0, 14, 1.0])
        sc = float(np.linalg.norm(T[:3, 0]))
        S.light(tuple(M[:3]), 46 * sc, (0.25, 1.0, 0.42), 0.95 * parlak)


# ----------------------------------------------------------------- koridor (metre)
DUVAR = Mat(srgb((168, 176, 178)), 0.95, 0.0, pat="boya", scale=0.06)
LAMBRI = Mat(srgb((98, 122, 132)), 0.95, 0.0, pat="boya", scale=0.06)
ZEMIN = Mat(srgb((112, 118, 120)), 1.0, 0.0, pat="beton", scale=0.6)
KAPI = Mat(srgb((120, 86, 60)), 0.8, 0.0, pat="ahsap", scale=0.5)
CKAPI = Mat(srgb((92, 108, 116)), 0.7, 0.2, pat="boya", scale=0.2)
TP = np.array([0.0, 2.36, -5.86])


def koridor(t, cam, isik=1.0, yuru=None, kapi=0.0, yerde=0.0, poz=0.95, cop=False, yakin=False, kisi2=False):
    S = Sahne()
    ic_mekan(S, warm=False)
    g = isik
    S.bg = (0.01, 0.014, 0.02)
    S.sun_dir = norm((0.25, 0.85, 0.5))
    S.sun_col = tuple(0.12 + 0.75 * g for _ in range(3))
    S.sky_zen = tuple(a * (0.22 + 0.78 * g) for a in (0.32, 0.36, 0.42))
    S.sky_hor = tuple(a * (0.22 + 0.78 * g) for a in (0.38, 0.41, 0.46))
    S.gnd = tuple(a * (0.22 + 0.78 * g) for a in (0.24, 0.24, 0.24))
    S.amb, S.env, S.exposure = 0.62, 0.35, poz
    S.bloom, S.bloom_th = 0.22, 1.0
    S.shadow_box = (tuple(TP), 0.8) if yakin else ((0, 1.2, -2.5), 6.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(3.2, 0.1, 13)), ZEMIN)
    S.add(BOX, TRS((0, 2.85, 0), s=(3.2, 0.1, 13)), Mat(srgb((172, 176, 178)), 0.95))
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 1.6, 1.4, 0), s=(0.1, 2.8, 13)), DUVAR)
        S.add(BOX, TRS((sx * 1.545, 0.55, 0), s=(0.02, 1.1, 13)), LAMBRI)
        S.add(BOX, TRS((sx * 1.53, 1.12, 0), s=(0.05, 0.07, 13)), BEYAZ)
        for z in (-3.6, -0.6, 2.4):
            S.add(BOX, TRS((sx * 1.53, 1.05, z), s=(0.06, 2.1, 0.95)), KAPI)
            S.add(BOX, TRS((sx * 1.52, 2.13, z), s=(0.08, 0.08, 1.11)), BEYAZ)
            S.add(SPH, TRS((sx * 1.47, 1.0, z + 0.36), s=0.035), CERCEVE)
    S.add(BOX, TRS((0, 1.4, -6.0), s=(3.2, 2.8, 0.1)), DUVAR)
    S.add(BOX, TRS((0, 1.07, -5.93), s=(2.06, 2.16, 0.06)), BEYAZ)
    for sx in (-1, 1):                                     # cift kanatli cikis kapisi (panik barli)
        M = TRS((sx * 0.95, 1.03, -5.87), ry(sx * 1.15 * kapi))
        S.add(BOX, M @ TRS((-sx * 0.475, 0, 0), s=(0.93, 2.04, 0.05)), CKAPI)
        S.add(BOX, M @ TRS((-sx * 0.475, 0.0, 0.06), s=(0.78, 0.05, 0.05)), CERCEVE)
        S.add(BOX, M @ TRS((-sx * 0.475, 0.55, 0.03), s=(0.26, 0.5, 0.01)), Mat(srgb((70, 96, 110)), 0.3))
    if kapi > 0:
        S.light((0, 1.3, -5.6), 2.5, (0.8, 0.9, 1.0), 0.6 * kapi)
    for k in range(4):                                     # tavan lambalari
        p = (0, 2.79, -4.2 + k * 2.8)
        S.add(BOX, TRS(p, s=(0.9, 0.04, 0.28)), Mat((0.8, 0.8, 0.8), 0.6, emi=tuple(1.15 * g * c for c in (1.0, 0.99, 0.95)), cast=False))
        if g > 0.02:
            S.light((0, 2.6, p[2]), 3.0, (1.0, 0.97, 0.92), 0.55 * g)
    if yerde > 0:                                          # yere dusmus, camlari kirik tabela
        M = TRS((0.05, 0.035, -2.2), ry(0.35) @ rx(-math.pi / 2), 0.016)
        tabela(S, M, 0.9, kirik=True)
        rng = np.random.default_rng(3)
        for i in range(34):
            a, r = rng.uniform(0, 6.28), 0.12 + 0.75 * rng.uniform() ** 1.5
            S.add(BOX, TRS((0.05 + math.cos(a) * r, 0.01, -2.2 + 0.2 + math.sin(a) * r * 0.7), ry(a * 3) @ rx(0.3), (0.03 * rng.uniform(0.4, 1.4), 0.004, 0.018)), CAM_T.but(alpha=0.6, col=(0.5, 0.75, 0.68)))
        for i in range(60):
            ph = (t * 0.22 + i / 60) % 1.0
            a = i * 2.4
            S.particle((0.02 + 0.05 * math.cos(a) + 0.35 * ph * math.cos(a), 0.10 + 1.15 * ph, -2.2 + 0.30 * ph * math.sin(a)), 0.02 + 0.016 * (i % 3), (0.6, 1.0, 0.75, 0.85 * yerde * math.sin(math.pi * ph)), add=True)
        tabela_duvarda = False
    else:
        tabela_duvarda = not cop
    if cop:                                                # cop kutusu ve onunde eski tabela
        S.add(("tt_cop", lambda: m_lathe([(0, 0), (0.24, 0), (0.30, 0.72), (0.33, 0.72), (0.33, 0.76), (0.28, 0.76), (0.23, 0.04), (0, 0.04)], 48)), TRS((0.62, 0, -2.4)), Mat(srgb((86, 96, 104)), 0.6, 0.4, pat="fircali", scale=1))
        tabela(S, TRS((-0.28, 0.27, -2.35), ry(0.28) @ rx(-0.16), 0.0175), 0.45)
    if tabela_duvarda:
        tabela(S, TRS(tuple(TP), s=0.0165), 1.0)
    if yuru is not None:
        santral.human(S, TRS((0.25, 0, yuru), ry(math.pi)), col=srgb((62, 92, 130)), helmet=srgb((58, 42, 32)), walk=t * 5.5)
    if kisi2:
        santral.human(S, TRS((-0.7, 0, yuru - 1.0 if yuru is not None else -1.0), ry(math.pi)), col=srgb((150, 96, 70)), helmet=srgb((40, 34, 32)), walk=t * 5.2 + 1.5)
    return ciz(S, cam, t)


def studyo(t, cam, aci, parlak=1.0):
    """tabela boslukta doner: arkasi duz (pil yuvasi ve kablo yok)."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.022, 0.036, 0.070)
    S.sun_dir = norm((-0.4, 0.6, 0.7))
    S.sun_col = (1.5, 1.5, 1.55)
    S.sky_zen, S.sky_hor, S.gnd = (0.30, 0.36, 0.46), (0.34, 0.40, 0.50), (0.12, 0.14, 0.18)
    S.amb, S.env, S.exposure = 0.7, 0.6, 0.95
    S.bloom, S.bloom_th = 0.22, 1.0
    S.shadow_box = ((0, 0, 0), 40)
    S.add(BOX, TRS((0, -19, 0), s=(400, 1, 300)), Mat(srgb((44, 56, 78)), 1.0, 0.0))
    tabela(S, TRS((0, 0, 0), ry(aci)), parlak)
    M = TRS((0, 0, 0), ry(aci))
    for sx in (-1, 1):                                     # arka yuz: yalniz iki asma deligi
        S.add(CYL, M @ TRS((sx * 17, 6, -3.15), rx(math.pi / 2), (0.8, 0.1, 0.8)), SIYAH)
    atom.dust(S, t, n=50, R=55, a=0.12)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- cam tup kesiti (mikro olcek): trityum gazi, beta, isiyan kaplama
R_T, L_T = 5.0, 34.0
_rt = np.random.default_rng(9)
GAZ = [(_rt.uniform(-15, 15), 4.0 * math.sqrt(_rt.uniform()), _rt.uniform(0, 6.28), _rt.uniform(0, 6.28), _rt.uniform(0.6, 1.4)) for _ in range(46)]
BETA = [(_rt.uniform(-12, 12), _rt.uniform(0.6, 2.6), _rt.uniform(0, 6.28), _rt.uniform(0.15 * math.pi, 1.85 * math.pi), _rt.uniform()) for _ in range(30)]


def tup_sahne(t, cam, beta=1.0, isima=1.0, gaz=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.030, 0.040)
    S.sun_dir = norm((-0.3, 0.6, 0.75))
    S.sun_col = (1.0, 1.05, 1.1)
    S.sky_zen, S.sky_hor = (0.26, 0.36, 0.42), (0.3, 0.42, 0.46)
    S.amb, S.env, S.exposure = 0.6, 0.6, 0.95
    S.bloom, S.bloom_th = 0.25, 1.1
    S.shadow = False
    RZ = rz(math.pi / 2)
    # kesit: ust-on acik (kameraya +z); arka yarisi gorunur
    S.add(("tk_cam", lambda: bi.m_kabuk([(R_T + 0.9, -L_T / 2), (R_T + 0.9, L_T / 2)], 0.55, 0.75 * math.pi, 1.95 * math.pi, 72)), TRS((0, 0, 0), RZ), Mat(srgb((150, 196, 196)), 0.15, 0.0, emi=(0.01, 0.05, 0.045)))
    e = isima * (0.9 + 0.1 * math.sin(t * 3))
    S.add(("tk_kap", lambda: bi.m_kabuk([(R_T + 0.34, -L_T / 2), (R_T + 0.34, L_T / 2)], 0.34, 0.75 * math.pi, 1.95 * math.pi, 72)), TRS((0, 0, 0), RZ),
          Mat(srgb((126, 176, 128)), 0.95, 0.0, pat="seramik", scale=0.02, emi=(0.04 + 0.06 * e, 0.06 + 0.42 * e, 0.05 + 0.13 * e)))
    T_ = Mat(srgb((226, 120, 70)), 0.4, emi=(0.16, 0.05, 0.02))
    for x, r, a, f, v in GAZ if gaz > 0 else []:           # T2 molekulleri
        q = np.array([x + 1.2 * math.sin(0.5 * v * t + f), r * math.sin(a + 0.25 * v * t), r * math.cos(a + 0.25 * v * t)])
        d = ry(v * t + f) @ rz(f * 2 + t * 0.6 * v) @ np.array([0.36, 0, 0])
        S.add(SPH, TRS(tuple(q + d), s=0.40 * gaz), T_)
        S.add(SPH, TRS(tuple(q - d), s=0.40 * gaz), T_)
    for x, r, a, b, f in BETA if beta > 0 else []:         # beta: kaynaktan duvara, carpinca yesil parilti
        ph = (t * 0.62 + f) % 1.0
        p0 = np.array([x, r * math.sin(a), r * math.cos(a)])
        p1 = np.array([x + 2.5 * math.sin(f * 20), R_T * math.sin(b), R_T * math.cos(b)])
        if p1[2] > 3.4:
            p1[2] = -abs(p1[2]) * 0.6
            p1[1] = math.copysign(math.sqrt(max(0.0, R_T ** 2 - p1[2] ** 2)), p1[1])
        if ph < 0.42:
            k = ph / 0.42
            q = p0 + (p1 - p0) * k
            for j in range(9):
                kk = k - 0.045 * j
                if kk > 0:
                    S.particle(tuple(p0 + (p1 - p0) * kk), 0.46 - 0.035 * j, (0.45, 0.85, 1.0, 0.95 * beta * (1 - j / 9)), add=True)
        elif ph < 0.85:
            k = (ph - 0.42) / 0.43
            S.particle(tuple(p1 * np.array([1, 0.97, 0.97])), 1.3 + 1.5 * k, (0.45, 1.0, 0.55, 0.85 * isima * (1 - k)), add=True)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- atom olcegi: hidrojen ve trityum
def atom_sahne(t, cam, beta=None):
    """solda hidrojen (1 proton), sagda trityum (1 proton + 2 notron). beta: 0..1 salim."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.045, 0.09)
    S.amb, S.bloom, S.bloom_th = 1.3, 0.5, 1.2
    P_ = Mat(srgb((236, 96, 56)), 0.32, emi=(0.14, 0.035, 0.012))
    N_ = Mat(srgb((166, 186, 216)), 0.3, emi=(0.03, 0.045, 0.07))
    merk = [(-6.4, 0.0, 0.0), (6.0, 0.0, 0.0)] if beta is None else [None, (0.0, 0.0, 0.0)]
    if merk[0]:
        S.add(SPH, TRS(merk[0], s=1.5), P_)
    c = np.array(merk[1])
    R = ry(0.8 * t) @ rx(0.5)
    for k in range(3):
        a = k * 2 * math.pi / 3
        q = c + R @ np.array([math.cos(a), math.sin(a), 0.15 * (k - 1)]) * 1.55
        m = P_ if k == 0 or (beta is not None and beta > 0.02 and k == 1) else N_
        S.add(SPH, TRS(tuple(q), s=1.5), m)
    for i, cc in enumerate(merk):                          # elektron
        if cc is None:
            cc, rr = merk[1], 6.6
        elif beta is not None:
            continue
        else:
            rr = 4.9
        RR = rx(1.15) @ rz(0.35 * (1 if i else -1))
        S.add(("ta_yor%.1f" % rr, lambda rr=rr: m_torus(rr, 0.035, 90, 8)), TRS(tuple(cc), RR), Mat((0.3, 0.6, 0.9), 0.5, emi=(0.12, 0.35, 0.55), alpha=0.5))
        e = np.array(cc) + RR @ np.array([math.cos(t * 2.4 + i), 0, math.sin(t * 2.4 + i)]) * rr
        S.add(SPH, TRS(tuple(e), s=0.36), Mat(srgb((90, 190, 240)), 0.3, emi=(0.3, 0.8, 1.2)))
        S.particle(tuple(e), 1.1, (0.4, 0.8, 1.0, 0.6), add=True)
    if beta is not None and beta > 0:
        S.particle(tuple(c), 3 + 6 * beta, (0.5, 0.85, 1.0, 0.6 * (1 - beta)), add=True)
        d = norm((0.75, 0.62, 0.35))
        for j in range(14):
            k = beta * 20 - j * 0.55
            if k > 0:
                S.particle(tuple(c + d * (1.5 + k)), 1.15 - 0.07 * j, (0.45, 0.85, 1.0, 0.95 * (1 - j / 14)), add=True)
        S.add(SPH, TRS(tuple(c + d * (1.5 + beta * 20)), s=0.42), Mat(srgb((120, 210, 250)), 0.3, emi=(0.5, 1.1, 1.5)))
    atom.dust(S, t, n=90, R=34, a=0.12)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- kagit: beta durur
def kagit_sahne(t, cam):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.022, 0.040, 0.075)
    S.sun_dir = norm((-0.5, 0.6, 0.65))
    S.sun_col = (1.5, 1.5, 1.5)
    S.sky_zen, S.sky_hor, S.gnd = (0.3, 0.36, 0.46), (0.34, 0.4, 0.5), (0.14, 0.16, 0.2)
    S.amb, S.env, S.exposure = 0.7, 0.5, 0.95
    S.bloom, S.bloom_th = 0.25, 1.3
    S.shadow_box = ((0, 0, 0), 16)
    S.add(BOX, TRS((0, -6.6, 0), s=(90, 0.6, 60)), Mat(srgb((54, 70, 96)), 1.0, 0.0))

    def m_kagit(n=60):                                     # hafif kivrik kagit
        u = np.linspace(-1, 1, n + 1)
        Y, X = np.meshgrid(u * 6.2, u * 4.6, indexing="ij")
        f = lambda y, x: 0.35 * np.sin(y * 0.34 + 0.5) + 0.10 * np.sin(x * 0.9 + y * 0.5)
        Zp = f(Y, X)
        e = 0.01
        N = np.stack([np.ones_like(Y), -(f(Y + e, X) - Zp) / e, -(f(Y, X + e) - Zp) / e], -1)
        N /= np.linalg.norm(N, axis=-1, keepdims=True)
        V = np.concatenate([np.stack([Zp, Y, X], -1), N], -1)
        a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
        return np.stack([a, b, c, a, c, d], 2).reshape(-1, 6).astype(np.float32)
    S.add(("tk_kagit", m_kagit), np.eye(4), Mat(srgb((208, 206, 196)), 0.95, 0.0, pat="kagit", scale=0.3))
    S.add(BOX, TRS((0, -6.25, 0), s=(1.2, 0.4, 5.0)), CERCEVE)
    S.add(CYL, TRS((-11.5, 0, 0), rx(math.pi / 2) @ rz(0.0), (1.1, 9.0, 1.1)), CAM_T.but(alpha=0.35))     # isiyan tup (kaynak)
    S.add(CYL, TRS((-11.5, 0, 0), rx(math.pi / 2), (0.85, 8.8, 0.85)), Mat(srgb((120, 170, 130)), 0.7, emi=tuple(0.9 * c for c in YESIL)))
    S.light((-9.5, 0, 2), 9, (0.3, 1.0, 0.45), 0.8)
    rng = np.random.default_rng(6)
    for i in range(46):
        y, z = rng.uniform(-4.6, 4.8), rng.uniform(-3.6, 3.6)
        ph = (t * 0.75 + rng.uniform()) % 1.0
        x = -10.4 + 10.2 * min(1.0, ph / 0.6)
        if ph < 0.6:
            for j in range(9):
                S.particle((x - 0.34 * j, y * min(1.0, 0.25 + ph * 1.25), z), 0.40 - 0.03 * j, (0.45, 0.85, 1.0, 0.95 * (1 - j / 9)), add=True)
        elif ph < 0.85:
            k = (ph - 0.6) / 0.25
            S.particle((-0.35, y, z), 0.6 + 0.9 * k, (0.6, 0.85, 1.0, 0.8 * (1 - k)), add=True)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar
def lk(u, e0, e1, g0, g1=None, fov=46, dur=3.0, ap=0.0, near=0.02):
    return kc(u, e0, e1, g0, g1, fov, dur, near=near, far=3000, ap=ap)


def sh_a1(u, t):        # acilis: karanlik koridorda isiyan tabela
    return koridor(t, lk(u, (0.5, 1.6, -2.1), (0.3, 1.7, -3.0), (0, 2.0, -6), (0, 2.1, -6), fov=50), isik=0.12)


def sh_a1b(u, t):       # kablosu yok: tabela doner, arkasi duz
    return studyo(t, lk(u, (0, 8, 92), (0, 6, 84), (0, 0, 0), fov=44), 2.4 + 1.1 * u)


def sh_a2(u, t):        # ama bu tabela on yildan uzun sure
    return koridor(t, lk(u, (-0.42, 2.0, -4.55), (-0.30, 2.1, -4.75), tuple(TP), fov=44), isik=0.12, yakin=True)


def sh_b1(u, t):        # sirri: ince cam tupler (yakin, kayma)
    return koridor(t, lk(u, (-0.42, 2.46, -5.28), (0.20, 2.44, -5.28), (-0.22, 2.36, -5.86), (0.14, 2.36, -5.86), fov=42), isik=0.3, yakin=True)


def sh_c1(u, t):        # tuplerin icinde trityum gazi: kesit
    return tup_sahne(t, lk(u, (7, 6, 33), (4, 5, 28), (0, 0, 0), fov=40), beta=0.0, isima=0.25)


def sh_d1(u, t):        # hidrojenin radyoaktif bir turu
    return atom_sahne(t, lk(u, (0, 3, 44), (0, 2.5, 41), (0, 0.4, 0), fov=40))


def sh_e1(u, t):        # trityum beta saciyor
    return atom_sahne(t, lk(u, (-2, 3, 34), (-1, 2.6, 36), (1.5, 1.5, 0), fov=44), beta=sm((u - 0.45) / 1.2) if u > 0.45 else 0.0)


def sh_f1(u, t):        # parcaciklar kaplamaya carpar
    return tup_sahne(t, lk(u, (-8, 5, 30), (-4, 4, 26), (0, 0, 0), fov=40), beta=1.0, isima=0.45)


def sh_f2(u, t):        # ve kaplama parlar
    return tup_sahne(t, lk(u, (5, 7, 25), (3, 5, 22), (0, -0.4, 0), fov=40), beta=1.0, isima=0.45 + 0.9 * sm(u / 0.8))


def sh_g1(u, t):        # elektrik kesilir: isiklar soner
    g = 1.0 if t < Z["kes"] - 0.15 else 0.10 + 0.9 * (1 - sm((t - Z["kes"] + 0.15) / 0.18))
    if 0.18 < t - Z["kes"] < 0.28:
        g = 0.5
    return koridor(t, lk(u, (0.9, 1.6, 3.2), (0.6, 1.6, 2.2), (0, 1.5, -6), fov=50), isik=g, yuru=-0.6 - 0.5 * u, kisi2=True)


def sh_g2(u, t):        # cikis yolu gorunur: insanlar kapiya yurur
    return koridor(t, lk(u, (-0.9, 1.5, -0.2), (-0.7, 1.55, -0.9), (0, 1.75, -6), fov=50), isik=0.10, yuru=-2.8 - 1.0 * u, kapi=sm((u - 0.1) / 1.0))


def sh_h1(u, t):        # kablo cekmenin zor oldugu kapilarin ustu
    return koridor(t, lk(u, (1.15, 0.75, -3.3), (0.85, 0.8, -3.5), (0, 1.95, -5.9), fov=54), isik=0.75)


def sh_i1(u, t):        # NRC: tabela yakin, uyari etiketi
    return koridor(t, lk(u, (0.75, 2.12, -5.0), (0.62, 2.16, -5.08), (0.16, 2.34, -5.86), fov=44), isik=0.5, yakin=True)


def sh_i2(u, t):        # bu isinim bir kagidi bile gecemez
    return kagit_sahne(t, lk(u, (9, 6, 33), (6, 5, 31), (-3.4, -0.3, 0), fov=42))


def sh_j1(u, t):        # tabela kirilirsa
    return koridor(t, lk(u, (0.9, 1.25, -0.35), (0.7, 1.15, -0.6), (0.02, 0.2, -2.2), fov=46), isik=0.5, yerde=1.0)


def sh_j2(u, t):        # dokunma, hemen uzaklas
    return koridor(t, lk(u, (-0.95, 0.75, -0.6), (-1.05, 0.8, -0.4), (0.1, 0.65, -3.2), fov=52), isik=0.6, yerde=1.0, yuru=-3.2 - 1.0 * u)


def sh_k1(u, t):        # cope atilmaz
    return koridor(t, lk(u, (0.5, 1.25, 0.2), (0.35, 1.15, -0.1), (0.1, 0.42, -2.4), fov=44), isik=0.8, cop=True)


def sh_son(u, t):
    return koridor(t, lk(u, (0.5, 1.6, -2.1), (0.4, 1.65, -2.6), (0, 2.0, -6), fov=50, dur=4.5), isik=0.12)


SHOTS = [(-1.0, sh_a1), (Z["kablosu"] - 0.15, sh_a1b), (Z["ama"] - 0.05, sh_a2), (Z["sirri"] - 0.1, sh_b1), (Z["tup"] - 0.1, sh_c1), (Z["hid"] - 0.1, sh_d1),
         (Z["beta1"] - 0.1, sh_e1), (Z["parca"] - 0.1, sh_f1), (Z["parlar"] - 0.2, sh_f2), (Z["bu"] - 0.1, sh_g1), (Z["cikis"] - 0.1, sh_g2), (Z["kablo"] - 0.1, sh_h1),
         (Z["nrc"] - 0.1, sh_i1), (Z["isinim"] - 0.25, sh_i2), (Z["ama2"] - 0.1, sh_j1), (Z["dokun"] - 0.5, sh_j2), (Z["eski"] - 0.1, sh_k1), (END0, sh_son)]


def yazilar(img, t):
    if t < Z["sirri"]:
        kutu(img, t, -1.0, Z["ama"] - 0.05, [("PİLİ YOK", WHITE, 104, None), ("KABLOSU YOK", WHITE, 104, None)])
        kutu(img, t, Z["ama"] - 0.05, Z["sirri"] - 0.1, [("10 YILDAN UZUN", AMBER, 92, None), ("IŞIK VERİR", WHITE, 92, None)])
    kutu(img, t, Z["sirri"], Z["tup"] - 0.1, [("SIRRI:", WHITE, 84, None), ("İNCE CAM TÜPLER", AMBER, 86, None)])
    kutu(img, t, Z["tup"], Z["hid"] - 0.1, [("TÜPÜN İÇİNDE", WHITE, 84, None), ("TRİTYUM GAZI", AMBER, 92, None)])
    kutu(img, t, Z["hid"], Z["beta1"] - 0.1, [("TRİTYUM =", WHITE, 80, None), ("RADYOAKTİF HİDROJEN", AMBER, 70, None)])
    a = win(t, Z["hid"] + 0.1, Z["beta1"] - 0.15, 0.25)
    if a > 0:
        label(img, "HİDROJEN", 285, 1180, a, 50, WHITE, F_B)
        label(img, "TRİTYUM", 790, 1180, a, 50, AMBER, F_B)
    kutu(img, t, Z["beta1"], Z["parca"] - 0.1, [("BETA PARÇACIĞI", CYAN, 88, None), ("SAÇAR", WHITE, 88, None)])
    kutu(img, t, Z["parca"], Z["bu"] - 0.1, [("CAMDAKİ KAPLAMAYA", WHITE, 72, None), ("ÇARPAR, PARLATIR", AMBER, 80, Z["carpar"])])
    kutu(img, t, Z["bu"], Z["kablo"] - 0.1, [("ELEKTRİK KESİLSE BİLE", WHITE, 64, None), ("ÇIKIŞ YOLU GÖRÜNÜR", AMBER, 70, Z["cikis"])])
    kutu(img, t, Z["kablo"], Z["nrc"] - 0.1, [("KABLO ÇEKMENİN", WHITE, 78, None), ("ZOR OLDUĞU YERLERDE", AMBER, 70, None)])
    kutu(img, t, Z["nrc"], Z["isinim"] - 0.25, [("ABD NÜKLEER DÜZENLEME", CYAN, 60, None), ("KURULU'NA (NRC) GÖRE", CYAN, 60, None)])
    kutu(img, t, Z["isinim"] - 0.15, Z["ama2"] - 0.1, [("BETA IŞINIMI", CYAN, 84, None), ("KAĞIDI GEÇEMEZ", AMBER, 88, Z["kagit"])])
    kutu(img, t, Z["ama2"], Z["dokun"] - 0.5, [("KIRILIRSA", WHITE, 92, None), ("GAZ DIŞARI ÇIKAR", AMBER, 80, Z["gaz"])])
    kutu(img, t, Z["dokun"] - 0.4, Z["eski"] - 0.1, [("DOKUNMA", WHITE, 100, None), ("UZAKLAŞ, HABER VER", AMBER, 74, Z["uzak"] - 0.3)])
    k = win(t, Z["eski"], END0, 0.25)
    kutu(img, t, Z["eski"], END0, [("ESKİ TABELA", WHITE, 92, None), ("ÇÖPE ATILMAZ", AMBER, 92, None)])


K.kur("render_trityum_tabela_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
