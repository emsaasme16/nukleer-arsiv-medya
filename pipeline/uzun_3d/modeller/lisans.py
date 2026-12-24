"""Operator lisansi sahneleri (2026-12-24): uc boyutlu yazi (yazi), lisans belgesi, kumanda koltugu, sinav salonu,
hekim odasi, alti yillik karolar. Metre olcegi. Belge temsili: kurum adi, muhur, logo yok."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from gercekci import *
import doz as DZ
import guvenlik as gv

FNT = os.path.join(os.path.expanduser("~"), ".fonts")


def m_yazi(txt, font="Poppins-Bold.ttf", px=72):
    """metin -> xy duzleminde (+z'ye bakan) dortgenler; buyuk harf yuksekligi ~0.7, ortasi (0,0)."""
    f = ImageFont.truetype(os.path.join(FNT, font), px)
    x0, y0, x1, y1 = f.getbbox(txt)
    im = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4), 0)
    ImageDraw.Draw(im).text((2 - x0, 2 - y0), txt, font=f, fill=255)
    A = np.asarray(im) > 127
    H, W = A.shape
    out = []
    for r in range(H):
        d = np.diff(np.concatenate([[0], A[r].astype(int), [0]]))
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            xa, xb = (a - W / 2) / px, (b - W / 2) / px
            ya, yb = (H / 2 - r - 1.02) / px, (H / 2 - r + 0.02) / px
            p = [(xa, ya, 0), (xb, ya, 0), (xb, yb, 0), (xa, yb, 0)]
            for i in (0, 1, 2, 0, 2, 3):
                out.append((*p[i], 0, 0, 1))
    return np.array(out, np.float32), W / px


_GEN = {}


def yazi(S, T, txt, h, mat, sol=False, font="Poppins-Bold.ttf"):
    """h: punto yuksekligi (m). sol=True: T sol kenar."""
    k = "yz_%s_%s" % (font[8:11], txt)
    if k not in _GEN:
        _GEN[k] = m_yazi(txt, font)
    m, w = _GEN[k]
    S.add((k, lambda: m), T @ TRS((w * h / 2 if sol else 0, 0, 0), s=(h, h, h)), mat)


KAGIT = Mat(srgb((206, 202, 190)), 0.95, 0.0, pat="kagit", scale=9.0)
LACI = Mat(srgb((26, 52, 96)), 0.85)
MUREK = Mat(srgb((34, 38, 48)), 0.95, cast=False)
MAVI_Y = Mat(srgb((20, 74, 150)), 0.95, cast=False)
KREM = Mat(srgb((214, 210, 198)), 0.95, cast=False)
KIRM = Mat(srgb((176, 38, 30)), 0.9, cast=False)
YES = Mat(srgb((30, 128, 70)), 0.9, cast=False)
AHSAP = Mat(srgb((116, 82, 54)), 0.85, 0.0, pat="duz", scale=2.0)
KUMAS = Mat(srgb((44, 52, 66)), 0.97, 0.0, pat="kagit", scale=8.0)
PLASTIK = Mat(srgb((36, 38, 43)), 0.7, 0.1)
CEL = Mat(srgb((150, 154, 160)), 0.5, 0.85, pat="fircali", scale=5.0)


def belge(S, T, iptal=0.0):
    """cerceveli lisans belgesi, 0.42 x 0.30 m, +z'ye bakar, alt kenari y=0."""
    S.add(BOX, T @ TRS((0, 0.15, -0.012), s=(0.45, 0.33, 0.02)), AHSAP)
    S.add(BOX, T @ TRS((0, 0.15, 0.0), s=(0.42, 0.30, 0.004)), KAGIT)
    z = 0.0035
    S.add(BOX, T @ TRS((0, 0.262, 0.001), s=(0.42, 0.076, 0.006)), LACI)
    yazi(S, T @ TRS((0, 0.262, 0.0052)), "OPERATÖR LİSANSI", 0.040, KREM, font="Poppins-ExtraBold.ttf")
    S.add(BOX, T @ TRS((-0.145, 0.135, z), s=(0.092, 0.118, 0.002)), Mat(srgb((132, 150, 168)), 0.95))      # vesikalik
    S.add(SPH, T @ TRS((-0.145, 0.153, z + 0.001), s=(0.021, 0.027, 0.004)), Mat(srgb((190, 150, 122)), 0.9))
    S.add(SPH, T @ TRS((-0.145, 0.170, z + 0.0012), s=(0.023, 0.014, 0.004)), Mat(srgb((50, 36, 28)), 0.95))
    S.add(BOX, T @ TRS((-0.145, 0.095, z + 0.001), s=(0.070, 0.036, 0.003)), Mat(srgb((56, 78, 110)), 0.95))
    yazi(S, T @ TRS((-0.075, 0.178, z)), "GEÇERLİLİK", 0.022, MUREK, True)
    yazi(S, T @ TRS((-0.075, 0.137, z)), "6 YIL", 0.058, MAVI_Y, True, "Poppins-ExtraBold.ttf")
    yazi(S, T @ TRS((-0.075, 0.090, z)), "YALNIZ BU SANTRALDE", 0.0215, MUREK, True)
    for i, w in enumerate((0.35, 0.30)):
        S.add(BOX, T @ TRS((-0.18 + w / 2, 0.048 - i * 0.018, z), s=(w, 0.0035, 0.001)), Mat(srgb((150, 148, 140)), 0.95, cast=False))
    if iptal > 0.02:
        q = T @ TRS((0, 0.13, 0.010 + 0.10 * (1 - iptal)), rz(0.22), (iptal, iptal, 1))
        S.add(BOX, q @ TRS(s=(0.36, 0.082, 0.004)), KIRM)
        yazi(S, q @ TRS((0, 0, 0.0032)), "SONA ERDİ", 0.056, KREM, font="Poppins-ExtraBold.ttf")


def m_yastik(e=0.42, n=48, m=28):
    """yuvarlatilmis yastik (superelipsoit), yaricap 1."""
    f = lambda c: np.sign(c) * np.abs(c) ** e
    A, B = np.meshgrid(np.linspace(0, 2 * math.pi, n + 1), np.linspace(-math.pi / 2, math.pi / 2, m + 1))
    P = np.stack([f(np.cos(B)) * f(np.cos(A)), f(np.sin(B)), f(np.cos(B)) * f(np.sin(A))], -1)
    N = np.stack([np.sign(np.cos(B)) * np.abs(np.cos(B)) ** (2 - e) * np.sign(np.cos(A)) * np.abs(np.cos(A)) ** (2 - e),
                  np.sign(np.sin(B)) * np.abs(np.sin(B)) ** (2 - e),
                  np.sign(np.cos(B)) * np.abs(np.cos(B)) ** (2 - e) * np.sign(np.sin(A)) * np.abs(np.sin(A)) ** (2 - e)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    V = np.concatenate([P, N], -1)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    return np.stack([a, b, c, a, c, d], 2).reshape(-1, 6).astype(np.float32)


YASTIK = ("yastik_k", m_yastik)


def koltuk(S, T, don=0.0):
    """operator koltugu; +z yonune bakar."""
    for k in range(5):
        a = k * 2 * math.pi / 5
        S.add(CYL, T @ align((0, 0.10, 0), (0.30 * math.cos(a), 0.06, 0.30 * math.sin(a)), 0.02), PLASTIK)
        S.add(SPH, T @ TRS((0.30 * math.cos(a), 0.035, 0.30 * math.sin(a)), s=0.034), PLASTIK)
    S.add(CYL, T @ TRS((0, 0.27, 0), s=(0.03, 0.36, 0.03)), CEL)
    Q = T @ TRS((0, 0, 0), ry(don))
    S.add(YASTIK, Q @ TRS((0, 0.47, 0.0), s=(0.25, 0.045, 0.24)), KUMAS)
    S.add(YASTIK, Q @ TRS((0, 0.84, -0.25), rx(-0.10), (0.22, 0.28, 0.04)), KUMAS)
    S.add(YASTIK, Q @ TRS((0, 1.22, -0.285), rx(-0.10), (0.13, 0.065, 0.035)), KUMAS)
    S.add(CYL, Q @ align((0, 0.46, -0.20), (0, 1.18, -0.315), 0.018), PLASTIK)
    for s in (-1, 1):
        S.add(CYL, Q @ align((0.27 * s, 0.48, 0.0), (0.30 * s, 0.68, 0.0), 0.016), PLASTIK)
        S.add(BOX, Q @ TRS((0.30 * s, 0.69, 0.02), s=(0.06, 0.03, 0.26)), PLASTIK)


def pano_kagit(S, T):
    """gozetmenin elindeki yazi altligi."""
    S.add(BOX, T @ TRS(s=(0.23, 0.31, 0.008)), AHSAP)
    S.add(BOX, T @ TRS((0, -0.01, 0.006), s=(0.20, 0.26, 0.003)), KAGIT)
    S.add(BOX, T @ TRS((0, 0.14, 0.008), s=(0.09, 0.025, 0.012)), CEL)
    for i in range(6):
        S.add(BOX, T @ TRS((0.015, 0.08 - i * 0.032, 0.009), s=(0.12, 0.005, 0.001)), MUREK)
        S.add(BOX, T @ TRS((-0.075, 0.08 - i * 0.032, 0.009), s=(0.014, 0.014, 0.001)), YES)


def gozetmen(S, T, yuru=0.0):
    DZ.insan(S, T, ust=srgb((96, 74, 60)), alt=srgb((40, 42, 50)), sac=(0.16, 0.15, 0.14), yuru=yuru, uzun_kol=True,
             eller=((-0.10, 1.12, 0.30), (0.12, 1.10, 0.30)))
    pano_kagit(S, T @ TRS((0.0, 1.17, 0.33), ry(math.pi) @ rx(0.5)))


def oda_koltuk(t, alarm=0.0, isik=1.0, dolu=False, don=0.0, gz=False):
    """kontrol odasi + orta masanin onunde kumanda koltugu (panoya bakar)."""
    S = gv.kontrol_odasi(t, alarm, isik)
    koltuk(S, TRS((-0.35, 0, -1.55), ry(math.pi)), don)
    if dolu:
        aday(S, TRS((-0.35, 0, -1.55), ry(math.pi)), srgb((74, 96, 126)), t, (0.05, 0.035, 0.025), sandalye=False)
    if gz:
        S.ssao = 0.0
        gozetmen(S, TRS((0.95, 0, -1.2), ry(math.pi + 0.7)))
    return S


def masa_belge(t, iptal=0.0, alarm=0.0):
    """belge gorevli masasinin on kenarinda; arkada bulanik kumanda panosu."""
    S = gv.kontrol_odasi(t, alarm, 1.0)
    T = TRS((-0.78, 0.785, 0.30), ry(0.12) @ rx(-0.16))
    belge(S, T, iptal)
    S.light((-0.9, 1.5, 1.2), 2.2, (1.0, 0.97, 0.92), 0.55)
    S.shadow_box = ((-0.6, 0.9, -0.6), 3.2)
    return S


def _ic(S, poz=1.0):
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.035, 0.04)
    S.sun_dir, S.sun_col = norm((-0.35, 0.85, 0.5)), (0.75, 0.76, 0.80)
    S.amb, S.env, S.exposure = 0.55, 0.4, poz
    S.bloom, S.bloom_th = 0.2, 1.6


def sinif(t, isaret=3.0):
    """yazili sinav: sirali masalar, adaylar, tahtada konu basliklari. On masadaki kagitta isaretler sirayla gelir."""
    S = Sahne()
    _ic(S, 0.95)
    S.ssao = 0.0
    S.shadow_box = ((0, 1.0, 0.5), 4.6)
    S.add(BOX, TRS((0, -0.05, 0), s=(14, 0.1, 14)), DZ.H_ZEMIN)
    S.add(BOX, TRS((0, 1.6, -4.0), s=(14, 3.4, 0.1)), DZ.H_DUVAR)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 4.6, 1.6, 0), s=(0.1, 3.4, 14)), DZ.H_DUVAR)
    S.add(BOX, TRS((0, 3.2, 0), s=(14, 0.05, 14)), Mat(srgb((104, 110, 114)), 0.95, cast=False))
    for x in (-2.2, 0.0, 2.2):
        S.add(BOX, TRS((x, 3.16, -0.6), s=(1.1, 0.04, 0.34)), Mat((0.6, 0.6, 0.6), 0.5, emi=(0.95, 0.96, 0.92)))
        S.light((x, 2.9, -0.6), 6.5, (1.0, 0.99, 0.95), 0.62)
    S.add(BOX, TRS((0, 1.75, -3.93), s=(3.9, 1.5, 0.05)), CEL)
    S.add(BOX, TRS((0, 1.75, -3.90), s=(3.78, 1.38, 0.03)), Mat(srgb((30, 66, 56)), 0.97))
    for i, tx in enumerate(("REAKTÖR TEORİSİ", "ISI", "SİSTEMLER")):
        yazi(S, TRS((-1.62, 2.17 - i * 0.42, -3.875)), tx, 0.30, KREM, True)
    rk = ((74, 96, 126), (120, 84, 70), (84, 112, 92), (104, 98, 122), (130, 118, 92), (70, 84, 96))
    n = 0
    for zi, z in enumerate((0.9, -0.6, -2.1)):
        for x in (-1.75, 0.0, 1.75):
            S.add(BOX, TRS((x, 0.74, z), s=(1.15, 0.035, 0.6)), AHSAP)
            for sx in (-0.52, 0.52):
                for sz in (-0.25, 0.25):
                    S.add(CYL_LO, TRS((x + sx, 0.36, z + sz), s=(0.018, 0.72, 0.018)), CEL)
            S.add(BOX, TRS((x, 0.761, z + 0.06), s=(0.23, 0.004, 0.32)), KAGIT)
            for r in range(8):
                S.add(BOX, TRS((x + 0.012, 0.764, z - 0.05 + r * 0.034), s=(0.14 + 0.02 * ((r * 5) % 3), 0.0008, 0.005)), MUREK)
            if not (zi == 0 and x == 0.0):                         # on orta sira bos: izleyicinin yeri
                aday(S, TRS((x, 0, z + 0.52), ry(math.pi)), srgb(rk[n % 6]), t + n * 1.7, (0.05 + 0.02 * (n % 3), 0.035, 0.025))
            n += 1
    gozetmen(S, TRS((2.95, 0, -2.6), ry(-0.5)))
    return S


def aday(S, T, ust, t, sac, sandalye=True):
    """masada oturan kisi (ayakta figurun ust govdesi + yatay bacaklar + sandalye)."""
    ten = Mat(srgb((196, 154, 124)), 0.75)
    u, a = Mat(ust, 0.92, pat="kagit", scale=5.0), Mat(srgb((44, 48, 62)), 0.92)
    if sandalye:
        S.add(BOX, T @ TRS((0, 0.45, 0), s=(0.42, 0.04, 0.40)), PLASTIK)
        S.add(BOX, T @ TRS((0, 0.78, -0.21), s=(0.40, 0.28, 0.03)), PLASTIK)
    for sx in (-0.18, 0.18) if sandalye else ():
        for sz in (-0.18, 0.18):
            S.add(CYL_LO, T @ TRS((sx, 0.22, sz), s=(0.013, 0.44, 0.013)), CEL)
    Q = T @ TRS((0, 0.50, -0.05), rx(0.20 if sandalye else 0.08))
    S.add(("govde_i", lambda: m_lathe([(0.0, 0.0), (0.155, 0.0), (0.165, 0.1), (0.145, 0.26), (0.175, 0.46), (0.165, 0.56), (0.08, 0.64), (0.0, 0.66)], 32)),
          Q @ TRS(s=(1.05, 0.95, 0.75)), u)
    S.add(SPH, Q @ TRS((0, 0.52, 0), s=(0.205, 0.075, 0.10)), u)
    S.add(CYL, Q @ TRS((0, 0.63, 0.01), s=(0.05, 0.12, 0.05)), ten)
    bas = Q @ TRS((0, 0.76, 0.05), rx((0.35 if sandalye else 0.0) + 0.05 * math.sin(t * 0.9)))
    S.add(SPH, bas @ TRS(s=(0.085, 0.115, 0.10)), ten)
    S.add(SPH, bas @ TRS((0, 0.032, -0.022), s=(0.094, 0.100, 0.105)), Mat(sac, 0.95))
    for s in (-1, 1):
        S.add(CYL, T @ align((0.09 * s, 0.53, 0.0), (0.11 * s, 0.52, 0.40), 0.075), a)
        S.add(CYL, T @ align((0.11 * s, 0.52, 0.40), (0.11 * s, 0.06, 0.42), 0.055), a)
        S.add(SPH, T @ TRS((0.11 * s, 0.05, 0.47), s=(0.05, 0.045, 0.12)), PLASTIK)
        dx = 0.012 * math.sin(t * 5.0) if s > 0 else 0.0
        om, di, el = (0.185 * s, 1.00, 0.06), (0.26 * s, 0.80, 0.26), (0.10 * s + dx, 0.79, 0.44)
        S.add(SPH, T @ TRS(om, s=0.062), u)
        S.add(CYL, T @ align(om, di, 0.05), u)
        S.add(SPH, T @ TRS(di, s=0.047), u)
        S.add(CYL, T @ align(di, el, 0.038), u)
        S.add(SPH, T @ TRS(el, s=(0.04, 0.032, 0.05)), ten)
        if s > 0 and sandalye:
            S.add(CYL_LO, T @ align((el[0] - 0.01, 0.768, el[2] + 0.03), (el[0] + 0.04, 0.90, el[2] - 0.03), 0.005), Mat(srgb((206, 150, 40)), 0.8))


SORU = ("NÖTRON SAYISI", "ISI AKIŞI", "SOĞUTMA HATTI", "ACİL DURUM")


def kagit_yakin(t, k):
    """sinav kagidi yakin plan: k=0..4 arasi isaretlenen soru sayisi; kalem isaret noktasini izler."""
    S = Sahne()
    _ic(S, 0.9)
    S.shadow_box = ((0, 0.05, 0), 0.8)
    S.add(BOX, TRS((0, -0.02, 0), s=(4, 0.04, 4)), AHSAP)
    S.light((-0.4, 0.7, -0.3), 1.8, (1.0, 0.97, 0.9), 0.45)
    P = TRS((0, 0.002, 0), rx(-math.pi / 2))
    S.add(BOX, P @ TRS(s=(0.30, 0.40, 0.003)), KAGIT)
    yazi(S, P @ TRS((0, 0.155, 0.0025)), "YAZILI SINAV", 0.036, MAVI_Y, font="Poppins-ExtraBold.ttf")
    for i, s in enumerate(SORU):
        y = 0.095 - i * 0.075
        S.add(BOX, P @ TRS((-0.118, y, 0.002), s=(0.028, 0.028, 0.002)), MUREK)
        S.add(BOX, P @ TRS((-0.118, y, 0.0026), s=(0.022, 0.022, 0.002)), KREM)
        yazi(S, P @ TRS((-0.090, y, 0.0025)), s, 0.0225, MUREK, True)
        S.add(BOX, P @ TRS((-0.02, y - 0.026, 0.002), s=(0.14, 0.003, 0.001)), Mat(srgb((160, 158, 150)), 0.95))
        q = max(0.0, min(1.0, k - i))
        a, b, c = np.array([-0.128, y, .0045]), np.array([-0.120, y - 0.010, .0045]), np.array([-0.102, y + 0.016, .0045])
        if q > 0.02:
            m = a + (b - a) * min(1, q / 0.4)
            S.add(BOX, P @ TRS(tuple((a + m) / 2), rz(math.atan2(b[1] - a[1], b[0] - a[0])), (np.linalg.norm(m - a) + .003, 0.005, 0.002)), YES)
        if q > 0.4:
            m = b + (c - b) * (q - 0.4) / 0.6
            S.add(BOX, P @ TRS(tuple((b + m) / 2), rz(math.atan2(c[1] - b[1], c[0] - b[0])), (np.linalg.norm(m - b) + .003, 0.005, 0.002)), YES)
    i = min(3, int(k))
    q = min(1.0, k - i)
    y = 0.095 - i * 0.075
    uc = (-0.128 + 0.026 * q, 0.012, -(y + 0.012 * math.sin(q * 5)))
    v = norm((0.42, 0.75, 0.50))
    uc = np.array(uc)
    S.add(CYL, align(tuple(uc + 0.016 * v), tuple(uc + 0.19 * v), 0.0055), Mat(srgb((206, 150, 40)), 0.7))
    S.add(("kalem_uc", lambda: m_lathe([(0.0, 0.0), (0.0055, 0.018)], 20)), TRS(tuple(uc)) @ align(tuple(-0.5 * np.asarray(v)), tuple(0.5 * np.asarray(v)), 1.0), Mat(srgb((190, 160, 120)), 0.8))
    S.add(CYL, align(tuple(uc + 0.19 * v), tuple(uc + 0.205 * v), 0.006), KIRM)
    return S


def hekim(t):
    """muayene odasi: goz tablosu, sedye, hekim ve operator."""
    S = Sahne()
    DZ.hastane(S)
    S.ssao = 0.0
    S.shadow_box = ((0, 1.1, -1.2), 3.4)
    S.add(BOX, TRS((-0.30, 1.62, -3.12), s=(0.78, 1.12, 0.03)), KAGIT)
    y = 2.04
    for r, h in (("E", .26), ("F P", .19), ("T O Z", .15), ("L P E D", .115), ("P E C F D", .085)):
        yazi(S, TRS((-0.30, y - h * 0.4, -3.10)), r, h, MUREK, font="Poppins-ExtraBold.ttf")
        y -= h * 0.85 + 0.045
    S.add(BOX, TRS((-1.75, 0.62, -2.2), s=(0.8, 0.16, 1.8)), DZ.H_SERIT)
    S.add(BOX, TRS((-1.75, 0.28, -2.2), s=(0.7, 0.52, 1.6)), DZ.BEYAZ)
    DZ.insan(S, TRS((-0.62, 0, -1.55), ry(1.25)), ust=srgb((70, 98, 128)), alt=srgb((44, 48, 60)))
    DZ.insan(S, TRS((0.24, 0, -1.45), ry(-1.40)), ust=srgb((150, 170, 180)), alt=srgb((60, 64, 74)), sac=(0.13, 0.11, 0.10), onluk=True,
             eller=((-0.12, 1.12 + 0.01 * math.sin(t * 2), 0.30), (0.14, 1.30 + 0.02 * math.sin(t * 1.6), 0.62)))
    S.add(CYL, TRS((-0.41, 1.31 + 0.02 * math.sin(t * 1.6), -1.40), rz(math.pi / 2), (0.03, 0.03, 0.03)), CEL)     # dinleme aleti
    return S


def yillar(t, k, hek=0.0):
    """alti yil karosu: k = tamamlanan yil (0..6), her karoda uygulama sinavi isareti; cift yillarda hekim isareti (hek 0..1)."""
    S = gv.kontrol_odasi(t, 0.0, 1.0)
    S.shadow_box = ((0.0, 0.9, 1.6), 2.2)
    S.ssao = 0.0
    S.add(BOX, TRS((0, 0.74, 1.75), s=(2.6, 0.05, 1.0)), AHSAP)
    S.light((0.2, 2.2, 2.9), 3.6, (1.0, 0.98, 0.94), 0.55)
    for i in range(6):
        x, z = -0.36 + (i % 3) * 0.36, 1.62 + (i // 3) * 0.0
        yk = 0.785 + (1 - i // 3) * 0.40
        on = max(0.0, min(1.0, k - i))
        T = TRS((x, yk + 0.165, z))
        S.add(BOX, T @ TRS(s=(0.33, 0.37, 0.06)), Mat(srgb((34, 62, 104)), 0.85, emi=tuple(0.10 * on * c for c in (0.2, 0.6, 1.0))))
        yazi(S, T @ TRS((0, 0.098, 0.032)), "%d. YIL" % (i + 1), 0.080, KREM, font="Poppins-ExtraBold.ttf")
        if on > 0.02:
            yazi(S, T @ TRS((0, -0.012, 0.032), s=(on, on, 1)), "SINAV", 0.066, Mat(srgb((60, 190, 235)), 0.8, emi=(0.03, 0.22, 0.32), cast=False))
        hk = max(0.0, min(1.0, hek * 3 - i // 2)) if i % 2 else 0.0
        if hk > 0.02:
            yazi(S, T @ TRS((0, -0.112, 0.032), s=(hk, hk, 1)), "HEKİM", 0.066, Mat(srgb((255, 176, 66)), 0.8, emi=(0.32, 0.16, 0.03), cast=False))
    return S
