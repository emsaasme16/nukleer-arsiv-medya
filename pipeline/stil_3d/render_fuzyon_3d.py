#!/usr/bin/env python3
"""Gercekci 3D Short: 1 gram fuzyon yakiti kac litre petrole esit? (bir-gram-fuzyon-yakiti-kac-litre-petrol.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 20: fuzyon; acilis kalibi: somut nesne + sayi + "ama").
Kaynaklar (2026-12-19 energy.gov'dan indirilip okundu):
- DOE "DOE Explains...Deuterium-Tritium Fusion Fuel": "The fusion energy released from just 1 gram of deuterium-tritium fuel equals the
  energy from about 2,400 gallons of oil." (2.400 galon = 9.085 L); "most elements will not fuse unless they are in the interior of a
  star."; "Tritium is not common. It is a radioactive isotope that decays relatively quickly, with a 12-year half-life. It is rare in
  nature"; "When deuterium and tritium fuse, they create a helium atom ... and an energetic neutron."
- DOE "DOE Explains...Fusion Energy Science": "Plasmas are gases that are so hot that electrons are freed from atomic nuclei."
- DOE "DOE Explains...Tokamaks": "A tokamak is a machine that confines a plasma using magnetic fields in a donut shape".
- DOE "DOE Explains...Fusion Reactions": "Fusion reactions power the Sun and other stars."
Kullanim: WORK=... KALITE=2 FPS=60 python render_fuzyon_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import tokamak as tk
import gunes as gunes_m
import cevrim
import doz
import santral
import render_radon_3d as ev_

NAME = "bir-gram-fuzyon-yakiti-kac-litre-petrol"
K = Kisa(NAME,
         vurgu=["1 gram", "9.000 litre", "hidrojenden", ("helyum", "nötron"), "Güneş", "füzyon", "yıldızın", "plazmaya", "mıknatıslar",
                ("az", "12 yılda"), "küçücük", "yıldızı", "kanalda", "takip"],
         degistir={("bir", "gram"): "1 gram", ("dokuz", "bin", "litre"): "9.000 litre", ("on", "iki", "yılda"): "12 yılda", ("iki", "çeşit"): "2 çeşit"},
         kaynak=[("ABD Enerji Bakanlığı (DOE):", WHITE, F_SB), ("Deuterium-Tritium Fusion Fuel", MUTED, F_M),
                 ("Fusion Energy Science · Tokamaks", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), petrol=zt("petrole"), yakit=zt("Yakıt"), dot=zt("döteryum"), cek=zt("Çekirdekleri"), birl=zt("birleşince"), hel=zt("helyum"),
         amer=zt("Amerikan"), gunes=zt("Güneş"), peki=zt("Peki"), cunku=zt("Çünkü"), yildiz=zt("yıldızın"), dunya=zt("Dünya'da"), plaz=zt("plazmaya"), sicak=zt("sıcak"), onu=zt("Onu"), mik=zt("güçlü"),
         ust=zt("Üstelik"), on2=zt("on"), yani=zt("Yani"), zor=zt("Zor"))

CAM = Mat(srgb((190, 214, 222)), 0.12, 0.0, alpha=0.20, cast=False)
METAL = Mat(srgb((168, 172, 178)), 0.45, 0.8, pat="fircali", scale=6.0)
BUZ = Mat(srgb((150, 214, 235)), 0.45, 0.0, emi=(0.10, 0.42, 0.55))


# ----------------------------------------------------------------- 1 gram yakit: kucuk cam kapsul
def kapsul(S, T, t, s=1.0):
    """metal kapakli cam tup; dipte az miktarda (1 g) donuk isikli yakit."""
    S.add(("fz_cam", lambda: m_lathe([(0.0, 0.0), (0.03, 0.0), (0.036, 0.008), (0.036, 0.10), (0.030, 0.112), (0.030, 0.12)], 48)), T, CAM)
    S.add(("fz_yakit", lambda: m_lathe([(0.0, 0.004), (0.029, 0.004), (0.032, 0.010), (0.032, 0.014), (0.022, 0.017), (0.0, 0.018)], 40)), T, BUZ)
    S.add(CYL, T @ TRS((0, 0.128, 0), s=(0.034, 0.022, 0.034)), METAL)
    for k in range(3):
        S.add(CYL, T @ TRS((0, 0.121 + 0.007 * k, 0), s=(0.0352, 0.0025, 0.0352)), METAL)
    S.add(CYL, T @ TRS((0, -0.008, 0), s=(0.048, 0.016, 0.048)), METAL)
    p = (T @ np.array([0, 0.018, 0, 1]))[:3]
    S.particle(tuple(p), 0.06 * s, (0.35, 0.8, 1.0, 0.22 + 0.04 * math.sin(t * 3)), add=True)


def masa_sahne(t, cam):
    S = Sahne()
    doz.lab_ortam(S, sh=((0, 1.0, 0), 1.2))
    doz.lab(S)
    S.ssao_r = 0.05
    kapsul(S, TRS((0, 0.921, 0.1)), t)
    S.add(BOX, TRS((0, 0.908, 0.1), s=(0.2, 0.012, 0.16)), doz.KOYU)
    S.add(BOX, TRS((-0.62, 0.99, -0.12), s=(0.36, 0.17, 0.22)), doz.BEYAZ)           # terazi/cihaz govdesi
    S.add(BOX, TRS((-0.62, 1.0, -0.005), s=(0.18, 0.06, 0.006)), Mat(srgb((20, 30, 34)), 0.5, emi=(0.02, 0.14, 0.16)))
    S.add(CYL, TRS((0.5, 0.965, -0.1), s=(0.05, 0.12, 0.05)), METAL)
    S.add(CYL, TRS((0.66, 0.95, -0.16), s=(0.035, 0.09, 0.035)), doz.BEYAZ)
    S.light((0.3, 1.3, 0.6), 1.2, (1.0, 0.97, 0.92), 0.7)
    S.light((0, 0.95, 0.22), 0.4, (0.4, 0.85, 1.0), 0.5)
    return ciz(S, cam, t)


VARIL_M = [Mat(srgb((132, 44, 36)), 0.62, 0.12, pat="boya", scale=1.0), Mat(srgb((44, 62, 88)), 0.62, 0.12, pat="boya", scale=1.0),
           Mat(srgb((70, 74, 78)), 0.62, 0.12, pat="boya", scale=1.0)]


def varil_sahne(t, cam, n=45, gor=1.0):
    """depoda 45 varil (45 x ~200 L = ~9.000 L) ve onlarinde 1 gramlik kapsul."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.034, 0.04)
    S.sun_dir = norm((0.4, 0.8, 0.6))
    S.sun_col = (1.3, 1.25, 1.15)
    S.amb, S.env, S.exposure = 0.7, 0.5, 0.9
    S.shadow_box = ((0, 1.2, -1), 5.5)
    S.ssao_r = 0.25
    S.bloom, S.bloom_th = 0.2, 2.0
    S.add(BOX, TRS((0, -0.05, 0), s=(40, 0.1, 40)), ZEMIN_MAT)
    S.add(BOX, TRS((0, 4, -6.5), s=(40, 8.2, 0.3)), Mat(srgb((104, 110, 114)), 0.95, pat="boya", scale=0.3))
    for x in range(-9, 10, 3):
        S.add(BOX, TRS((x, 4, -6.2), s=(0.25, 8, 0.25)), santral.CELIK_KOYU)
    i = 0
    for kat in range(3):                                                  # 3 kat x 3 sira x 5 = 45
        for z in range(3):
            for x in range(5):
                if i < n:
                    k = clamp01(gor * 45 - i)
                    if k > 0:
                        cevrim.varil(S, TRS((-1.32 + x * 0.66, 0.02 + kat * 0.96 + 0.6 * (1 - sm(k)), -2.6 + z * 0.66), ry(i * 1.3)), col=VARIL_M[(i * 7 + kat) % 3])
                i += 1
    for kat in range(1, 3):
        S.add(BOX, TRS((0, kat * 0.96 - 0.02, -1.94), s=(3.5, 0.04, 2.1)), cevrim.AHSAP)
    S.add(BOX, TRS((0.0, 0.45, 0.75), s=(0.42, 0.9, 0.42)), Mat(srgb((84, 88, 94)), 0.9, pat="beton", scale=1.2))   # kaide
    kapsul(S, TRS((0.0, 0.916, 0.75)), t)
    S.light((0.0, 1.15, 1.2), 1.0, (0.45, 0.85, 1.0), 0.5)
    S.light((-3, 4, 4), 12.0, (1.0, 0.96, 0.9), 0.8)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- atom alti: D + T -> He + n
D_P = [(np.array([-0.95, 0, 0]), 1), (np.array([0.95, 0, 0]), 0)]
T_P = [(np.array([0, 1.05, 0]), 1), (np.array([-0.95, -0.6, 0]), 0), (np.array([0.95, -0.6, 0]), 0)]
HE_P = [np.array(p) * 1.12 for p in ((0.62, 0.62, 0.62), (-0.62, -0.62, 0.62), (-0.62, 0.62, -0.62), (0.62, -0.62, -0.62))]


def nukleon(S, p, proton, e=0.0):
    m = atom.PROTON if proton else atom.NEUTRON
    S.add(SPH, TRS(tuple(p), s=1.0), m.but(emi=tuple(a + b * e for a, b in zip(m.emi, (0.9, 0.5, 0.2)))))


def atom_bas():
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.020, 0.032, 0.070)
    S.bloom = 0.35
    S.bloom_th = 1.2
    S.parca_maskesiz = True
    return S


def cekirdek_sahne(t, cam, dT=(-3.1, 3.1), birles=None):
    """birles None: D ve T yan yana yuzer. Yoksa birles = birlesme anindan itibaren gecen sure (sn, eksi: once)."""
    S = atom_bas()
    atom.dust(S, t, n=200, R=45.0, a=0.35)
    if birles is None or birles < 0:
        k = 0.0 if birles is None else sm(clamp01((birles + 1.5) / 1.5)) ** 1.6
        xd, xt = dT[0] * (1 - k), dT[1] * (1 - k)
        Rd, Rt = ry(t * 0.9) @ rz(0.4), ry(-t * 0.7) @ rx(0.3)
        for p, z in D_P:
            nukleon(S, Rd @ p + np.array([xd - 0.6 * k, 0.15 * math.sin(t * 1.7), 0]), z)
        for p, z in T_P:
            nukleon(S, Rt @ p + np.array([xt + 0.6 * k, -0.15 * math.sin(t * 1.5), 0]), z)
        if birles is not None:
            for s, x in ((-1, xd), (1, xt)):
                for q in range(10):
                    S.particle((x + s * (1.8 + q * 0.7), 0.0, 0.0), 1.0 - 0.07 * q, (0.5, 0.75, 1.0, 0.16 * (1 - q / 10) * k), add=True)
    else:
        f = math.exp(-birles * 2.2)
        S.particle((0, 0, 0), 7.0 + 22 * min(1.0, birles * 1.6), (1.0, 0.72, 0.42, 0.42 * f), add=True)
        for q in range(60):
            a, b = q * 2.399, math.acos(1 - 2 * (q + 0.5) / 60)
            r = 2 + 20 * (1 - math.exp(-birles * 1.6))
            S.particle((r * math.sin(b) * math.cos(a), r * math.cos(b), r * math.sin(b) * math.sin(a)), 0.5, (1.0, 0.7, 0.35, 0.7 * f), add=True)
        R = ry(t * 1.1) @ rx(0.5)
        ph = np.array([-0.85, -0.75, 0.0]) * min(birles, 4.0) * 1.1                         # helyum yavas geri teper
        for i, p in enumerate(HE_P):
            nukleon(S, R @ p + ph, i < 2, e=0.6 * f)
        d = np.array([3.4, 3.0, 0.0]) * 1.1
        pn = d * min(birles, 1.3) + np.array([0.35, 0.3, 0])* max(0.0, birles - 1.3)        # notron hizla uzaklasir
        atom.neutron(S, tuple(pn), s=1.0, glow=0.9, trail=[tuple(pn - d * 0.05 * q) for q in range(1, 16) if 0.05 * q < birles])
        S.light((0, 0, 4), 18.0, (1.0, 0.7, 0.4), 1.2 * f)
    return ciz(S, cam, t)


def nc(birles):
    """helyum ve notronun ekran konumu icin ayni formuller."""
    ph = np.array([-0.85, -0.75, 0.0]) * min(birles, 4.0) * 1.1
    pn = np.array([3.4, 3.0, 0.0]) * 1.1 * min(birles, 1.3) + np.array([0.35, 0.3, 0]) * max(0.0, birles - 1.3)
    return ph, pn


# ----------------------------------------------------------------- Gunes
def gunes_sahne(t, cam, R=10.0):
    S = Sahne()
    S.bg = (0.0, 0.0, 0.0)
    S.sun_disk, S.amb, S.env, S.ssao, S.shadow = 0.0, 0.0, 0.0, 0.0, False
    S.exposure, S.bloom, S.bloom_th = 1.0, 0.30, 1.0
    gunes_m.gunes(S, R, t)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- tokamak
def tok(t, cam, poz=0.72, **kw):
    S = Sahne()
    tk.ortam(S, poz)
    tk.salon(S)
    tk.tokamak(S, t, **kw)
    return ciz(S, cam, t)


def tc(u, e0, e1, g0, g1=None, fov=46, dur=3.0):
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.05, far=200)


# ----------------------------------------------------------------- gaz -> plazma
def plazma_sahne(t, cam):
    """notr doteryum/trityum atomlari isindikca hizlanir; elektronlar cekirdekten kopar (plazma)."""
    S = atom_bas()
    k = sm(clamp01((t - Z["sicak"] + 0.1) / 1.2))                     # 0 gaz, 1 plazma
    S.bg = tuple(a * (1 - k) + b * k for a, b in zip((0.020, 0.032, 0.070), (0.080, 0.022, 0.050)))
    atom.dust(S, t * (1 + 3 * k), n=160, R=45.0, a=0.35, col=(0.5 + 0.5 * k, 0.7 - 0.2 * k, 1.0 - 0.4 * k))
    tau = t * 0.5 + 2.6 * max(0.0, t - Z["sicak"]) * k                # hizlanan zaman
    rng = np.random.default_rng(31)
    g = [(-4.8, 8.5), (3.6, 9.4), (-0.4, 4.2), (6.0, 2.6), (-6.2, 0.6), (1.8, -1.6), (-3.2, -4.6), (5.4, -5.4), (0.6, -8.6), (-6.4, -9.4)]
    for i, (x, y) in enumerate(g):
        fx, fy, fz = rng.uniform(0.7, 1.5, 3)
        c = np.array([x + 1.1 * math.sin(tau * fx + i), y + 1.1 * math.cos(tau * fy + 2 * i), rng.uniform(-5, 4) + 1.4 * math.sin(tau * fz)])
        R = ry(tau * 1.3 + i) @ rx(0.5 * i)
        for p, z in (D_P if i % 2 else T_P):
            nukleon(S, R @ p * 0.8 + c, z, e=0.5 * k)
        S.particle(tuple(c), 4.0, (1.0, 0.45, 0.55, 0.40 * k), add=True)
        a = tau * 5.0 + i * 1.7                                       # elektron: once yorungede, sonra serbest
        yor = c + np.array([3.0 * math.cos(a), 1.2 * math.sin(a), 2.4 * math.sin(a)])
        d = norm(rng.normal(0, 1, 3) * np.array([1, 1, 0.5]))
        q = tau * 4.0 * (0.7 + 0.5 * rng.uniform())
        ser = np.array([((x + d[0] * q + 8) % 16) - 8, ((y + d[1] * q + 13) % 26) - 13, 3.0 * math.sin(q * 0.3 + i)])
        e = yor * (1 - k) + ser * k if k < 1 else ser
        S.add(SPH, TRS(tuple(e), s=0.36), Mat(srgb((90, 190, 255)), 0.3, emi=(0.15, 0.7, 1.3)))
        S.particle(tuple(e), 1.3, (0.35, 0.75, 1.0, 0.5), add=True)
        if k < 0.6:
            S.add(("fz_yor", lambda: m_torus(1.0, 0.008, 96, 6)), TRS(tuple(c), rx(0.46), (3.0, 3.0, 2.7)), Mat((0.1, 0.2, 0.3), 0.5, emi=(0.05, 0.22, 0.35), alpha=0.7 * (1 - k / 0.6)))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- trityum izgarasi
def trityum_sahne(t, cam):
    """16 trityum cekirdegi; 12 yil sayaci dolarken yarisi solup kaybolur."""
    S = atom_bas()
    atom.dust(S, t, n=160, R=45.0, a=0.3)
    sira = np.random.default_rng(21).permutation(16)
    k12 = yil(t) / 12.0
    for i in range(16):
        x, y = -6.6 + 4.4 * (i % 4), 6.6 - 4.4 * (i // 4)
        o = int(np.where(sira == i)[0][0])
        g = 1.0 if o >= 8 else 1.0 - sm(clamp01((k12 * 8.6 - o) / 0.8))
        if g <= 0.01:
            continue
        R = ry(t * 0.8 + i) @ rx(0.4 + i)
        for p, z in T_P:
            m = atom.PROTON if z else atom.NEUTRON
            S.add(SPH, TRS(tuple(R @ p * (0.55 + 0.35 * g) + np.array([x, y, 0])), s=0.55 + 0.35 * g), m.but(alpha=g) if g < 0.99 else m)
        if 0.02 < g < 0.98:
            S.particle((x, y, 1.5), 3.2, (0.5, 0.8, 1.0, 0.45 * math.sin(math.pi * g)), add=True)
    return ciz(S, cam, t)


def yil(t):
    return 12.0 * clamp01((t - Z["on2"] + 0.3) / 1.6)


T_BIRLES = Z["birl"] + 0.5


def sh_a1(u, t): return masa_sahne(t, kc(u, (0.30, 1.16, 0.80), (0.20, 1.10, 0.58), (0.0, 0.975, 0.1), fov=38, dur=3.6, near=0.02, far=60))
def sh_a2(u, t): return masa_sahne(t, kc(u, (-0.10, 1.03, 0.46), (0.0, 1.02, 0.40), (0.0, 0.955, 0.1), fov=36, near=0.02, far=60))
def sh_n1b(u, t): return cekirdek_sahne(t, kc(u, (-2.0, 1.0, 22.5), (-0.8, 1.0, 22.5), (0, -0.3, 0), fov=46, far=300))
def sh_g0b(u, t): return gunes_sahne(t, kc(u, (-30, -8, 36), (-27, -7, 34), (1.5, 0.8, 0), fov=42, far=900))
def sh_h1b(u, t): return trityum_sahne(t, kc(u, (5, 2, 41), (3.5, 2, 40), (0, 0.6, 0), fov=44, far=300))
def sh_v1(u, t): return varil_sahne(t, kc(u, (0.5, 1.45, 2.9), (1.5, 2.2, 5.8), (0.0, 1.00, 0.6), (0.0, 1.25, -1.2), fov=48, dur=1.8, far=80), gor=clamp01((u + 0.1) / 1.1))
def sh_v2(u, t): return varil_sahne(t, kc(u, (-2.6, 1.5, 4.6), (-2.2, 1.5, 4.2), (0.0, 1.3, -1.0), fov=48, far=80))
def sh_n1(u, t): return cekirdek_sahne(t, kc(u, (0, 2.5, 27), (1.2, 2.0, 25), (0, 0, 0), fov=46, far=300))
def sh_n2(u, t): return cekirdek_sahne(t, kc(u, (3, 3, 25), (1.0, 3.0, 29), (0, 0, 0), (0.6, 0.5, 0), fov=48, dur=3.5, far=300), birles=t - T_BIRLES)
def sh_g0(u, t): return gunes_sahne(t, kc(u, (14, 5, 60), (10, 4, 54), (0, 0.8, 0), fov=44, far=900))
def sh_e1(u, t): return ev_.sh_e1(u, t)
def sh_g1(u, t): return gunes_sahne(t, kc(u, (-14, 8, 25), (-11, 7, 21), (-1.5, 1.5, 0), fov=46, far=900))
def sh_t0(u, t): return tok(t, tc(u, (2.4, 8.6, 12.4), (1.6, 8.0, 11.4), (0, -0.3, 0), fov=50))
def sh_t1(u, t): return plazma_sahne(t, kc(u, (1.5, 1.0, 40), (0.0, 0.5, 34), (0, 0.5, 0), fov=46, far=300))
def sh_t3(u, t): return tok(t, tc(u, (-7.4, 6.4, 10.4), (-6.2, 6.0, 10.6), (0, -0.2, 0.2), fov=50), hl=0.5 + 0.5 * math.sin(t * 5) ** 2)
def sh_h1(u, t): return trityum_sahne(t, kc(u, (0, 0, 45), (0.0, 0.0, 43), (0, 1.2, 0), fov=44, far=300))
def sh_k1(u, t): return masa_sahne(t, kc(u, (-0.26, 1.10, 0.62), (-0.20, 1.07, 0.50), (0.0, 0.97, 0.1), fov=38, near=0.02, far=60))
def sh_t4(u, t): return tok(t, tc(u, (3.0, 5.4, 10.6), (1.4, 4.6, 9.2), (0, -0.2, 0.4), fov=50))
def sh_son(u, t): return tok(t, tc(u, (-2.4, 8.8, 12.6), (-1.8, 8.4, 12.0), (0, -0.3, 0), fov=50, dur=4.0))


SHOTS = [(-1.0, sh_a1), (zt("yalnızca") + 0.1, sh_a2), (Z["ama"] - 0.1, sh_v1), (Z["petrol"] + 0.1, sh_v2), (Z["yakit"] - 0.1, sh_n1), (Z["dot"] - 0.2, sh_n1b), (Z["cek"] - 0.1, sh_n2), (Z["amer"] - 0.1, sh_g0), (Z["gunes"] - 0.1, sh_g0b),
         (Z["peki"] - 0.1, sh_e1), (Z["cunku"] - 0.1, sh_g1), (Z["dunya"] - 0.1, sh_t1), (Z["onu"] - 0.1, sh_t0), (Z["mik"] - 0.1, sh_t3),
         (Z["ust"] - 0.1, sh_h1), (zt("bulunur") + 0.1, sh_h1b), (Z["yani"] - 0.1, sh_k1), (Z["zor"] - 0.1, sh_t4), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("1 GRAM", AMBER, 130, None), ("FÜZYON YAKITI", WHITE, 84, None)])
    kutu(img, t, Z["ama"], Z["yakit"] - 0.1, [("1 GRAM YAKIT", WHITE, 76, None), ("≈ 9.000 LİTRE PETROL", AMBER, 78, Z["ama"] + 0.4)])
    kutu(img, t, Z["yakit"], Z["cek"] - 0.1, [("YAKIT: 2 ÇEŞİT", WHITE, 72, None), ("HİDROJEN", CYAN, 96, None)])
    kutu(img, t, Z["cek"], Z["amer"] - 0.1, [("ÇEKİRDEKLER BİRLEŞİR", WHITE, 64, None), ("ENERJİ ÇIKAR", AMBER, 88, T_BIRLES)])
    kutu(img, t, Z["amer"], Z["peki"] - 0.1, [("GÜNEŞ DE", WHITE, 84, None), ("FÜZYONLA PARLAR", AMBER, 78, None)])
    kutu(img, t, Z["peki"], Z["cunku"] - 0.1, [("PEKİ EVİMİZDE", WHITE, 78, None), ("NEDEN YOK?", AMBER, 96, None)])
    kutu(img, t, Z["cunku"], Z["dunya"] - 0.1, [("ÇOĞU ELEMENT", WHITE, 74, None), ("YALNIZ YILDIZDA", AMBER, 80, None), ("BİRLEŞİR", AMBER, 80, None)])
    kutu(img, t, Z["dunya"], Z["onu"] - 0.1, [("YAKIT ÇOK SICAK", WHITE, 74, None), ("PLAZMA OLMALI", AMBER, 86, None), ("ELEKTRONLAR KOPAR", CYAN, 54, Z["sicak"] + 0.5)])
    kutu(img, t, Z["onu"], Z["ust"] - 0.1, [("TOKAMAK", CYAN, 100, None), ("PLAZMAYI MIKNATIS TUTAR", WHITE, 56, Z["mik"])])
    kutu(img, t, Z["ust"], Z["yani"] - 0.1, [("TRİTYUM DOĞADA AZ", WHITE, 68, None), ("%d YILDA YARISI GİDER" % 12, AMBER, 66, Z["on2"])])
    kutu(img, t, Z["yani"], Z["zor"] - 0.1, [("YAKIT KÜÇÜCÜK", CYAN, 90, None)])
    kutu(img, t, Z["zor"], END0, [("ZOR OLAN:", WHITE, 80, None), ("YILDIZI KAPTA TUTMAK", AMBER, 66, None)])
    a = win(t, Z["dot"] - 0.1, Z["cek"] - 0.1, 0.25)
    if a > 0:
        cam = kc(t - Z["dot"] + 0.2, (-2.0, 1.0, 22.5), (-0.8, 1.0, 22.5), (0, -0.3, 0), fov=46, far=300)
        etiket(img, cam, (-3.0, -3.0, 0), "DÖTERYUM", a, CYAN, 44)
        etiket(img, cam, (3.0, -3.0, 0), "TRİTYUM", a * fade(t, zt("trityum") - 0.1, zt("trityum") + 0.1), AMBER, 44)
    a = win(t, Z["hel"] - 0.1, Z["amer"] - 0.1, 0.25)
    if a > 0:
        cam = kc(t - Z["cek"] + 0.1, (3, 3, 25), (1.0, 3.0, 29), (0, 0, 0), (0.6, 0.5, 0), fov=48, dur=3.5, far=300)
        ph, pn = nc(max(0.0, t - T_BIRLES))
        etiket(img, cam, tuple(ph + np.array([0, -3.2, 0])), "HELYUM", a, AMBER, 44)
        x, y = proj(cam, tuple(pn))
        if x < 1150:
            etiket(img, cam, tuple(pn), "NÖTRON", a * fade(t, zt("nötron") - 0.3, zt("nötron")), CYAN, 44, dx=min(0, 900 - int(x)), dy=100)
    a = win(t, Z["on2"] - 0.2, Z["yani"] - 0.1, 0.25)
    if a > 0:
        label(img, "%d. YIL" % int(round(yil(t))), 540, 1600, a, 110, CYAN, F_XB)


K.kur("render_fuzyon_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
