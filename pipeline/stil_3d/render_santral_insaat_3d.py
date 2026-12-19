#!/usr/bin/env python3
"""Gercekci 3D Short: Bir nukleer santral kac parcadan olusur? (nukleer-santral-kac-parcadan-olusur.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 19: Turkiye ve nukleer, Akkuyu; acilis kalibi: sasirtici sayi + "ama").
Kaynak (2026-12-19 enerji.gov.tr'den indirilip okundu; sayfa guncelleme tarihi 15.09.2025): T.C. Enerji ve Tabii Kaynaklar Bakanligi,
"Nükleer Enerji":
- "Yaklaşık 550 bin parçadan oluşan nükleer santral projeleri..."
- "... İşbirliğine İlişkin Anlaşma, 12 Mayıs 2010 tarihinde imzalanmıştır."
- "1 Aralık 2014: ÇED Olumlu Kararı alındı. 15 Haziran 2017: Elektrik üretim lisansı verildi. 2 Nisan 2018: Birinci ünite için inşaat
  lisansı alındı ve reaktör binası inşaatı başladı. 8 Nisan 2020: İkinci ünitenin temeli atıldı. 10 Mart 2021: Üçüncü ünitenin temeli
  atıldı. 28 Ekim 2021: Dördüncü üniteye lisans verilerek sahadaki tüm üniteler inşa aşamasına ulaştı."
- Hesap: 12 Mayis 2010 - 2 Nisan 2018 = 7 yil 10,7 ay ("yaklasik sekiz yil").
Gorsel: genel bir kiyi santiyesi (dort silindir yapi, kule vincler, deniz); belirli bir fotograf ya da proje cizimi kopyalanmaz, logo yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_santral_insaat_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import santral
import birincil
import cevrim
import doz
import cevre

NAME = "nukleer-santral-kac-parcadan-olusur"
K = Kisa(NAME,
         vurgu=["550.000", "8 yıl", "2010", "çevre", "lisansı", "2018'de", ("2020'de", "2021'de"), "lisans", "4 ünite", "beton", "kanalda", "takip"],
         degistir={("beş", "yüz", "elli", "bin"): "550.000", ("sekiz", "yıl"): "8 yıl", ("dört", "ünite"): "4 ünite"},
         kaynak=[("T.C. Enerji ve Tabii Kaynaklar Bakanlığı:", WHITE, F_SB), ("Nükleer Enerji (enerji.gov.tr)", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(parca=zt("parça."), ama=zt("Ama"), ins=zt("inşaat"), sekiz=zt("sekiz"), enerji=zt("Enerji"), y10=zt("2010"), once=zt("Önce"), sonra=zt("Sonra"), ilk=zt("İlk"), y18=zt("2018'de"),
         ikinci=zt("İkinci"), y20=zt("2020'de"), ucuncu=zt("üçüncününki"), ayni=zt("Aynı"), boy=zt("Böylece"), yani=zt("Yani"), sonra2=zt("sonra", 2))

BETN = Mat(srgb((156, 154, 148)), 0.95, 0.0, pat="beton", scale=0.25)
BET_Y = Mat(srgb((134, 132, 126)), 0.96, 0.0, pat="beton", scale=0.35)
DEMIR = Mat(srgb((112, 78, 58)), 0.85, 0.4)
KALIP = Mat(srgb((186, 150, 70)), 0.85, 0.0, pat="boya", scale=0.6)
VINC = Mat(srgb((206, 160, 44)), 0.7, 0.1, pat="boya", scale=0.8)
VINC_K = Mat(srgb((176, 62, 46)), 0.7, 0.1, pat="boya", scale=0.8)
TOPRAK = Mat(srgb((128, 110, 88)), 1.0, 0.0, pat="toprak", scale=0.05)
DENIZ = Mat(srgb((34, 62, 78)), 0.78, 0.0, pat="su", scale=0.2)
CEL = Mat(srgb((158, 162, 168)), 0.5, 0.7, pat="fircali", scale=2.0)


# ----------------------------------------------------------------- parcalar
def parca_sahne(t, cam, oran=1.0):
    """atolye zemininde duzenli siralanmis yuzlerce santral parcasi: vana, flans, boru, motor, pano, yay, tank, civata."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.10, 0.115, 0.135)
    S.sun_dir = norm((0.45, 0.8, 0.35))
    S.sun_col = (1.8, 1.75, 1.65)
    S.amb, S.env, S.exposure = 0.8, 0.6, 0.85
    S.bloom, S.bloom_th = 0.15, 2.2
    S.fog, S.fog_col = (0.016, 0.01, 0.0, 0.92), (0.10, 0.115, 0.135)
    S.shadow_box = ((0, 0, -6), 20.0)
    S.ssao_r = 0.3
    S.add(BOX, TRS((0, -0.1, -40), s=(200, 0.2, 260)), Mat(srgb((82, 86, 90)), 0.97, pat="beton", scale=0.3))
    boya = [Mat(srgb(c), 0.6, 0.15, pat="boya", scale=1.2) for c in ((48, 92, 138), (70, 118, 92), (176, 120, 48), (150, 60, 50), (128, 134, 140))]
    rng = np.random.default_rng(55)
    a = 1.7
    for j in range(46):
        for i in range(-9, 10):
            x, z = i * a, 5.5 - j * a
            k = int(rng.integers(0, 9))
            d = rng.uniform(-0.12, 0.12)
            c = boya[int(rng.integers(0, 5))]
            g = sm(clamp01((t + 1.0) * 2.2 - 0.05 * j - 0.03 * abs(i))) if t < 3 else 1.0
            if g <= 0.01:
                continue
            T = TRS((x, 0.0, z), ry(d + (0.0 if k % 2 else math.pi / 2)), s=g)
            uzak = j > 16
            if k == 0:
                if uzak:
                    S.add(BOX, T @ TRS((0, 0.4, 0), s=(0.8, 0.8, 0.5)), c)
                else:
                    birincil.vana(S, T @ TRS((0, 0.45, 0)), s=0.9, govde=c)
            elif k == 1:
                S.add(("in_flans", lambda: m_lathe([(0.34, 0), (0.62, 0), (0.62, 0.12), (0.42, 0.12), (0.38, 0.34), (0.34, 0.34), (0.34, 0)], 40, smooth=False)), T, CEL)
                if not uzak:
                    for q in range(12):
                        b = q * math.pi / 6
                        S.add(CYL_LO, T @ TRS((0.53 * math.cos(b), 0.14, 0.53 * math.sin(b)), s=(0.035, 0.10, 0.035)), santral.CELIK_KOYU)
            elif k == 2:
                for q in range(3):
                    S.add(Q(CYL_LO, CYL), T @ TRS((0, 0.16 + (0.28 if q == 2 else 0), (-0.17, 0.17, 0.0)[q]), rz(math.pi / 2), (0.155, 1.35, 0.155)), CEL)
            elif k == 3:
                S.add(CYL, T @ TRS((0, 0.42, 0), rz(math.pi / 2), (0.34, 0.95, 0.34)), c)
                S.add(BOX, T @ TRS((0, 0.06, 0), s=(0.9, 0.12, 0.6)), santral.CELIK_KOYU)
                S.add(CYL_LO, T @ TRS((0.6, 0.42, 0), rz(math.pi / 2), (0.06, 0.3, 0.06)), CEL)
                S.add(BOX, T @ TRS((0, 0.82, 0), s=(0.3, 0.14, 0.26)), santral.CELIK_KOYU)
            elif k == 4:
                S.add(BOX, T @ TRS((0, 0.62, 0), s=(0.8, 1.24, 0.42)), Mat(srgb((168, 170, 168)), 0.7, 0.1, pat="boya", scale=1.0))
                S.add(BOX, T @ TRS((0, 0.95, 0.215), s=(0.5, 0.26, 0.01)), santral.CELIK_KOYU)
            elif k == 5:
                S.add(("in_yay", lambda: m_tube(np.array([(0.24 * math.cos(q * 0.35), 0.06 + q * 0.0068, 0.24 * math.sin(q * 0.35)) for q in range(150)]), 0.035, 8)), T, c)
            elif k == 6:
                S.add(("in_dirsek", lambda: m_tube(np.array([(0.5 - 0.6 * math.cos(q), 0.22, 0.5 - 0.6 * math.sin(q) - 0.3) for q in np.linspace(0, math.pi / 2, 20)]), 0.20, 20)), T, CEL)
            elif k == 7:
                for q in range(8):
                    S.add(CYL_LO, T @ TRS((-0.45 + 0.3 * (q % 4), 0.19, -0.2 + 0.4 * (q // 4)), s=(0.055, 0.38, 0.055)), CEL)
                    S.add(("in_somun", lambda: m_lathe([(1, 0), (1, 1)], 6, smooth=False, cap0=True, cap1=True)), T @ TRS((-0.45 + 0.3 * (q % 4), 0.02, -0.2 + 0.4 * (q // 4)), s=(0.10, 0.09, 0.10)), santral.CELIK_KOYU)
            else:
                S.add(CYL, T @ TRS((0, 0.55, 0), s=(0.42, 0.8, 0.42)), Mat(srgb((190, 192, 194)), 0.55, 0.3))
                S.add(SPH, T @ TRS((0, 0.95, 0), s=(0.42, 0.18, 0.42)), Mat(srgb((190, 192, 194)), 0.55, 0.3))
    doz.insan(S, TRS((0.85, 0, 2.6), ry(math.pi)), ust=srgb((206, 120, 40)), alt=srgb((50, 56, 70)), yuru=t * 4.0)
    S.light((-6, 8, 6), 26.0, (1.0, 0.97, 0.92), 0.7)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- belge masasi
KAG = Mat(srgb((214, 211, 202)), 0.95, 0.0, pat="kagit", scale=8.0)
YAZI = Mat(srgb((70, 74, 84)), 0.95)
MAS = Mat(srgb((88, 60, 42)), 0.82, 0.0, pat="ahsap", scale=2.6)


def belge(S, T, n=17, imza=0.0, muhur=0.0, renk=(38, 92, 148), tohum=1):
    """A4 belge (okunaksiz satir cizgileri), altta imza ve muhur."""
    S.add(BOX, T @ TRS((0, 0.0012, 0), s=(0.21, 0.0024, 0.297)), KAG)
    rng = np.random.default_rng(tohum)
    S.add(BOX, T @ TRS((0, 0.0026, -0.125), s=(0.11, 0.0005, 0.007)), Mat(srgb(renk), 0.9))
    for k in range(n):
        w = rng.uniform(0.12, 0.165) if k % 5 != 4 else 0.08
        S.add(BOX, T @ TRS((-0.0825 + w / 2, 0.0026, -0.10 + k * 0.0098), s=(w, 0.0004, 0.0022)), YAZI)
    if imza > 0:
        q = int(60 * imza) + 2
        P = np.array([(0.025 + 0.055 * s / 60 + 0.004 * math.sin(s * 0.7), 0.0032, 0.112 + 0.010 * math.sin(s * 0.55) * math.exp(-s / 70)) for s in range(62)])
        for a, b in zip(P[:q - 1], P[1:q]):
            S.add(CYL_LO, T @ align(tuple(a), tuple(b), 0.0007), Mat(srgb((20, 34, 110)), 0.7))
    if muhur > 0:
        h = 0.12 * (1 - muhur)
        M = Mat(srgb(renk), 0.85)
        for r in (0.021, 0.015):
            S.add(("in_muhur%d" % int(r * 1000), lambda r=r: m_torus(1.0, 0.07, 48, 6)), T @ TRS((-0.05, 0.0030 + h, 0.112), s=(r, 0.0006, r)), M)
        for k in range(5):
            b = k * 2 * math.pi / 5
            S.add(BOX, T @ TRS((-0.05 + 0.007 * math.cos(b), 0.0030 + h, 0.112 + 0.007 * math.sin(b)), ry(-b), (0.010, 0.0006, 0.002)), M)


def masa_ortam(S):
    ic_mekan(S, warm=True)
    S.bg = (0.035, 0.033, 0.03)
    S.sun_dir = norm((0.5, 0.75, -0.35))
    S.sun_col = (1.7, 1.55, 1.35)
    S.amb, S.env, S.exposure = 0.6, 0.5, 0.80
    S.bloom, S.bloom_th = 0.1, 2.5
    S.shadow_box = ((0, 0.02, 0), 0.55)
    S.ssao_r = 0.015
    S.shadow_bias = 0.0006
    S.add(BOX, TRS((0, -0.02, 0), s=(3, 0.04, 2)), MAS)
    S.add(BOX, TRS((0, 0.7, -1.0), s=(4, 1.6, 0.05)), Mat(srgb((92, 88, 82)), 0.97, pat="boya", scale=0.6))
    S.light((0.4, 0.6, 0.3), 1.4, (1.0, 0.88, 0.7), 0.6)


def kalem(S, uc, yon, hareket=0.0):
    uc = np.asarray(uc, float)
    d = norm(yon)
    S.add(CYL, align(tuple(uc + d * 0.012), tuple(uc + d * 0.14), 0.0040), Mat(srgb((52, 66, 104)), 0.4, 0.4))
    S.add(("in_uc", lambda: m_lathe([(0.0, 0), (1.0, 1.0)], 20)), align(tuple(uc), tuple(uc + d * 0.013), 0.0040) @ TRS((0, -0.5, 0)), Mat(srgb((170, 140, 70)), 0.35, 0.9))


def masa_sahne(t, cam, tip="anlasma", u=0.0):
    S = Sahne()
    masa_ortam(S)
    if tip == "anlasma":
        k = clamp01((u - 0.3) / 1.6)
        T = TRS((0, 0.001, 0), ry(0.06))
        belge(S, TRS((-0.235, 0.0, -0.01), ry(0.04)), tohum=4)
        belge(S, T, n=19, imza=k, tohum=2)
        s = min(60, int(60 * k))
        p = np.array([0.025 + 0.055 * s / 60 + 0.004 * math.sin(s * 0.7), 0.004, 0.112 + 0.010 * math.sin(s * 0.55) * math.exp(-s / 70), 1.0])
        kalem(S, (T @ p)[:3] + np.array([0, 0.03 * sm((u - 2.0) / 0.5), 0]), (0.62, 0.66, -0.42))
    elif tip == "rapor":
        for q in range(26):                                              # kalin rapor: ust uste ciltler
            S.add(BOX, TRS((0.004 * math.sin(q * 2.1), 0.0025 + q * 0.0050, 0.003 * math.cos(q * 1.7)), ry(0.02 * math.sin(q * 3.3)), (0.214, 0.0044, 0.301)), KAG.but(col=tuple(c * (0.86 + 0.14 * ((q * 7) % 5) / 4) for c in KAG.col)))
        belge(S, TRS((0, 0.1315, 0), ry(0.02)), n=15, muhur=sm(clamp01((u - 0.5) / 0.25)), renk=(42, 124, 72), tohum=7)
        for q in range(4):
            S.add(BOX, TRS((-0.30, 0.012 + q * 0.024, -0.02), ry(0.1 + 0.05 * q), (0.23, 0.022, 0.31)), [Mat(srgb(c), 0.85, pat="kagit", scale=4.0) for c in ((52, 96, 72), (64, 86, 112), (140, 108, 60), (110, 60, 54))][q])
    else:
        belge(S, TRS((0.235, 0.0, 0.0), ry(-0.05)), tohum=9)
        belge(S, TRS((0, 0.001, 0), ry(-0.04)), n=14, muhur=sm(clamp01((u - 0.4) / 0.25)), imza=1.0, renk=(176, 60, 44), tohum=8)
        kalem(S, (0.15, 0.006, 0.11), (0.2, 0.035, -0.9))
    return ciz(S, cam, t)


# ----------------------------------------------------------------- santiye
UX = (-165.0, -55.0, 55.0, 165.0)                                        # dort unite, kiyi boyunca
RR, HH = 22.0, 46.0


def vinc(S, p, h=78.0, ang=0.0, kol=52.0, yuk=20.0, m=VINC):
    """kule vinc: kafes govde, donen kol, karsi agirlik, halat ve yuk."""
    T = TRS(tuple(p))
    b = 1.1
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(BOX, T @ TRS((sx * b, h / 2, sz * b), s=(0.28, h, 0.28)), m)
    n = int(h / 3.2)
    for k in range(n):
        y = (k + 0.5) * h / n
        for s in (-1, 1):
            a = 0.97 if (k + (s > 0)) % 2 else -0.97
            S.add(BOX, T @ TRS((0, y, s * b), rz(a), (0.14, 3.9, 0.14)), m)
            S.add(BOX, T @ TRS((s * b, y, 0), rx(a), (0.14, 3.9, 0.14)), m)
    B = T @ TRS((0, h, 0), ry(ang))
    S.add(BOX, B @ TRS((0, 0.8, 0), s=(3.2, 1.6, 3.2)), m)
    S.add(BOX, B @ TRS((2.2, 2.2, 1.5), s=(2.0, 2.4, 1.8)), santral.CAM)      # kabin
    S.add(BOX, B @ TRS((0, 5.5, 0), s=(0.7, 9.0, 0.7)), m)
    for sz in (-0.7, 0.7):
        S.add(BOX, B @ TRS((kol / 2, 1.6, sz), s=(kol, 0.24, 0.24)), m)
    S.add(BOX, B @ TRS((kol / 2, 3.0, 0), s=(kol, 0.24, 0.24)), m)
    for k in range(int(kol / 2.6)):
        x = 1.3 + k * 2.6
        S.add(BOX, B @ TRS((x, 2.3, 0.35), rz(0.9 if k % 2 else -0.9) , (0.12, 2.9, 0.12)), m)
        S.add(BOX, B @ TRS((x, 2.3, -0.35), rz(-0.9 if k % 2 else 0.9), (0.12, 2.9, 0.12)), m)
    S.add(BOX, B @ TRS((-8, 1.8, 0), s=(16, 0.6, 1.8)), m)
    S.add(BOX, B @ TRS((-14, 0.3, 0), s=(3.6, 3.2, 2.2)), BET_Y)
    S.add(CYL_LO, B @ align((0, 10, 0), (kol * 0.72, 3.0, 0), 0.09), santral.CELIK_KOYU)
    S.add(CYL_LO, B @ align((0, 10, 0), (-14, 2.0, 0), 0.09), santral.CELIK_KOYU)
    x = kol * 0.62
    S.add(CYL_LO, B @ align((x, 1.6, 0), (x, 1.6 - yuk, 0), 0.08), santral.CELIK_KOYU)
    S.add(BOX, B @ TRS((x, 1.0 - yuk, 0), s=(4.2, 1.2, 1.4)), DEMIR)


def unite(S, x, k, t, i=0):
    """k: 0..1 ilerleme. 0-0,12 temel plakasi; sonra silindir duvar yukselir; 0,9'dan sonra kubbe."""
    S.add(CYL, TRS((x, 0.6, 0), s=(31, 1.2, 31)), BET_Y)
    S.add(BOX, TRS((x, 0.5, -46), s=(60, 1.0, 34)), BET_Y)
    if k > 0.08:
        kb = clamp01((k - 0.08) / 0.5)                                   # yardimci bina
        santral.building(S, TRS((x, 0, -46)), 50, max(3.0, 26 * kb), 26, BETN, windows=0)
    hd = 1.2 + HH * clamp01((k - 0.05) / 0.80)
    if k <= 0.06:                                                        # yalniz temel: donati izgarasi
        for q in range(-9, 10):
            L = 2 * math.sqrt(max(0.0, 27 ** 2 - (q * 2.8) ** 2))
            S.add(BOX, TRS((x + q * 2.8, 1.6, 0), s=(0.22, 0.22, L)), DEMIR)
            S.add(BOX, TRS((x, 1.8, q * 2.8), s=(L, 0.22, 0.22)), DEMIR)
        return
    S.add(("in_duvar", lambda: np.concatenate([m_lathe([(1.0, 0), (1.0, 1)], 128), m_lathe([(0.93, 1), (0.93, 0)], 128), m_lathe([(0.93, 1), (1.0, 1)], 128)])), TRS((x, 1.2, 0), s=(RR, hd - 1.2, RR)), BETN)
    for q in range(int((hd - 1.2) / 4.6)):                               # dokum katmanlari
        S.add(("in_halka", lambda: m_torus(1.0, 0.004, 128, 6)), TRS((x, 1.2 + (q + 1) * 4.6, 0), s=(RR, RR * 1.6, RR)), BET_Y)
    if k < 0.88:
        n = 84
        for q in range(n):                                               # filiz donatilar
            a = q * 2 * math.pi / n
            S.add(BOX, TRS((x + 0.965 * RR * math.cos(a), hd + 1.6, 0.965 * RR * math.sin(a)), s=(0.16, 3.4, 0.16)), DEMIR)
        for q in range(40):                                              # kalip ve calisma iskelesi
            a = q * 2 * math.pi / 40
            S.add(BOX, TRS((x + 1.03 * RR * math.cos(a), hd - 1.9, 1.03 * RR * math.sin(a)), ry(-a), (0.35, 3.8, 3.3)), KALIP)
            S.add(BOX, TRS((x + 1.07 * RR * math.cos(a), hd - 3.6, 1.07 * RR * math.sin(a)), ry(-a), (1.6, 0.18, 3.6)), santral.CELIK_KOYU)
    else:
        kk = clamp01((k - 0.88) / 0.12)
        S.add(("kubbe_q2", lambda: m_lathe([(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 48)], 192)), TRS((x, hd - 0.2 + 16 * (1 - sm(kk)), 0), s=(RR, RR * 0.9, RR)), BETN)


SCAM = dict(
    s1=((-300, 60, 210), (-285, 62, 200), (-30, 18, -20), None, 50, 3.0),
    s2=((-262, 12, 66), (-256, 12, 60), (-150, 26, -8), None, 56, 3.0),
    s3=((-215, 74, 120), (-205, 72, 112), (-160, 20, 0), None, 50, 3.0),
    s4=((-110, 46, 130), (-104, 45, 122), (-50, 12, 0), None, 50, 3.0),
    s5=((10, 46, 130), (16, 45, 122), (58, 10, 0), None, 50, 3.0),
    s6=((118, 46, 120), (124, 45, 112), (166, 6, -4), None, 50, 3.0),
    s7=((-430, 215, 420), (-360, 222, 460), (-46, 10, -10), (-30, 10, -10), 52, 3.8),
    s8=((330, 90, 250), (315, 92, 245), (30, 15, -10), None, 52, 3.0),
    b1=((-260, 70, 230), (-240, 70, 226), (0, 4, -20), None, 52, 3.0),
    son=((-360, 130, 330), (-340, 130, 325), (-10, 10, -20), None, 52, 4.0),
)
_GORUS = []
for e0, e1, g0, g1, fov, dur in SCAM.values():
    for k in (0.0, 1.0):
        _GORUS.append((tuple(lerp(e0, e1, k)), tuple(g0 if g1 is None else g1)))


def sc(nm, u):
    e0, e1, g0, g1, fov, dur = SCAM[nm]
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=1.0, far=9000)


def saha(t, cam, ks=(None,) * 4, vincler=True, tam=False):
    S = Sahne()
    sk.ortam(S)
    S.sky_zen, S.sky_hor = (0.14, 0.27, 0.55), (0.56, 0.66, 0.78)
    S.sun_dir = norm((0.35, 0.6, 0.55))
    S.clouds = 0.4
    S.exposure *= 0.92
    S.ssao = 0.25
    S.add(BOX, TRS((0, 0.10, -18), s=(470, 0.20, 190)), TOPRAK)
    S.add(BOX, TRS((0, 0.24, 52), s=(470, 0.10, 10)), ZEMIN_MAT.but(pat="asfalt", scale=1.0))
    S.add(BOX, TRS((0, 0.9, 80), s=(470, 2.0, 4)), BET_Y)                 # kiyi duvari
    rng = np.random.default_rng(6)
    for q in range(150):                                                  # dalgakiran taslari
        S.add(ROCKS[q % 6], TRS((rng.uniform(-235, 235), 0.2, 84 + rng.uniform(0, 5)), ry(q), s=rng.uniform(1.4, 2.8)), BET_Y)
    for i, k in enumerate(ks):
        if k is None:
            for q in range(4):                                            # yalniz isaret kaziklari
                S.add(BOX, TRS((UX[i] + (-24, 24, -24, 24)[q], 0.9, (-24, -24, 24, 24)[q]), s=(0.25, 1.8, 0.25)), VINC_K)
            continue
        unite(S, UX[i], k, t, i)
        if vincler:
            vinc(S, (UX[i] + 33, 0, 14), h=84 - 6 * (i % 2), ang=0.35 * math.sin(0.25 * t + i * 1.9) + 2.4 + 0.7 * i, yuk=16 + 4 * math.sin(0.3 * t + i), m=VINC if i % 2 == 0 else VINC_K)
    if any(k is not None for k in ks):
        for q in range(5):
            cevrim.damperli(S, TRS(((-190 + q * 92 + 5.0 * t) % 440 - 220, 0.3, 50.5 if q % 2 else 54), ry(math.pi / 2), s=0.62), yuk=1.0, wheel=-t * 3)
        for q in range(26):                                               # malzeme yiginlari, konteynerler
            x, z = rng.uniform(-225, 225), rng.uniform(30, 44)
            if q % 2:
                S.add(BOX, TRS((x, 1.5, z), ry(rng.uniform(-0.1, 0.1)), (6.1, 2.6, 2.4)), [cevrim.MAVI_BOYA, VINC_K, cevrim.GRI_BOYA, KALIP][q % 4])
            else:
                for w in range(5):
                    S.add(BOX, TRS((x, 0.5 + 0.35 * w, z), s=(9.0, 0.28, 2.0)), DEMIR if q % 4 else cevrim.AHSAP)
        for q in range(14):
            santral.human(S, TRS((rng.uniform(-200, 200), 0.3, rng.uniform(24, 46)), ry(rng.uniform(0, 6))), col=(0.85, 0.42, 0.08), walk=t * 3 + q)
    cevre.cevre_doldur(S, (0, 0, -20), 250.0, 29, "bina_gunduz", goz=cam.eye, t=t, gol=(0.0, 780.0, 2400.0, 694.0), pompa=(-340.0, 74.0), gorus=_GORUS, su_mat=DENIZ)
    return ciz(S, cam, t)


def u1(t, a, b, k0, k1):
    return k0 + (k1 - k0) * sm(clamp01((t - a) / (b - a)))


def pcam(u, e0, e1, g0, fov=48, dur=3.0):
    return kc(u, e0, e1, g0, None, fov=fov, dur=dur, near=0.05, far=300)


def mcam(u, e0, e1, g0, fov=40, dur=3.0):
    return kc(u, e0, e1, g0, None, fov=fov, dur=dur, near=0.01, far=20)


def sh_a1(u, t): return parca_sahne(t, pcam(u, (0.4, 2.3, 9.6), (0.2, 3.0, 8.8), (0.0, 0.7, -2.0), fov=52, dur=3.2))
def sh_a2(u, t): return parca_sahne(t, pcam(u, (5.0, 5.2, 8.0), (4.0, 8.0, 9.0), (0.0, 0.0, -7.0), fov=52))
def sh_a3(u, t): return saha(t, sc("b1", u))
def sh_b1(u, t): return masa_sahne(t, mcam(u, (0.16, 0.42, 0.52), (0.12, 0.38, 0.46), (-0.02, 0.01, 0.02)), "anlasma", u)
def sh_b2(u, t): return masa_sahne(t, mcam(u, (0.20, 0.17, 0.32), (0.17, 0.16, 0.29), (0.05, 0.01, 0.09)), "anlasma", u)
def sh_c1(u, t): return masa_sahne(t, mcam(u, (0.30, 0.50, 0.50), (0.24, 0.46, 0.44), (-0.04, 0.08, 0.01)), "rapor", u)
def sh_c2(u, t): return masa_sahne(t, mcam(u, (-0.18, 0.44, 0.50), (-0.12, 0.40, 0.46), (0.02, 0.01, 0.085)), "lisans", u)
def sh_d1(u, t): return saha(t, sc("s2", u), ks=(u1(t, Z["ilk"], Z["y18"] + 1.4, 0.07, 0.30), None, None, None))
def sh_d2(u, t): return saha(t, sc("s3", u), ks=(u1(t, Z["ilk"], Z["y18"] + 1.4, 0.07, 0.30), None, None, None))
def sh_e1(u, t): return saha(t, sc("s4", u), ks=(0.55, u1(t, Z["ikinci"] + 0.6, Z["y20"] + 1.0, 0.03, 0.16), None, None))
def sh_e2(u, t): return saha(t, sc("s5", u), ks=(0.68, 0.34, u1(t, Z["ucuncu"] + 0.3, Z["ucuncu"] + 2.0, 0.03, 0.15), None))
def sh_e3(u, t): return saha(t, sc("s6", u), ks=(0.76, 0.46, 0.24, 0.05))
def sh_f1(u, t): return saha(t, sc("s7", u), ks=(0.86, 0.66, 0.40, 0.16))
def sh_g1(u, t): return masa_sahne(t, mcam(u, (-0.28, 0.46, 0.46), (-0.22, 0.42, 0.40), (0.0, 0.07, 0.01)), "rapor", 2.0 + u)
def sh_g2(u, t): return saha(t, sc("s8", u), ks=(1.0, 0.80, 0.55, 0.30))
def sh_son(u, t): return saha(t, sc("son", u), ks=(1.0, 0.80, 0.55, 0.30))


SHOTS = [(-1.0, sh_a1), (zt("yaklaşık") + 0.1, sh_a2), (Z["ama"] - 0.1, sh_a3), (Z["enerji"] - 0.1, sh_b1), (Z["y10"] - 0.2, sh_b2), (Z["once"] - 0.1, sh_c1), (Z["sonra"] - 0.1, sh_c2),
         (Z["ilk"] - 0.1, sh_d1), (Z["y18"] - 0.6, sh_d2), (Z["ikinci"] - 0.1, sh_e1), (Z["ucuncu"] - 0.1, sh_e2), (Z["ayni"] - 0.1, sh_e3), (Z["boy"] - 0.1, sh_f1),
         (Z["yani"] - 0.1, sh_g1), (Z["sonra2"] - 0.1, sh_g2), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("NÜKLEER SANTRAL", WHITE, 78, None), ("≈ 550.000 PARÇA", AMBER, 94, None)])
    kutu(img, t, Z["ama"], Z["enerji"] - 0.1, [("AKKUYU", CYAN, 100, None), ("İNŞAAT ≈ 8 YIL BEKLEDİ", AMBER, 64, Z["sekiz"] - 0.3)])
    kutu(img, t, Z["enerji"], Z["once"] - 0.1, [("12 MAYIS 2010", CYAN, 84, Z["y10"] - 0.2), ("ANLAŞMA İMZALANDI", WHITE, 68, Z["y10"])] if t > Z["y10"] - 0.3 else [("ENERJİ VE TABİİ", CYAN, 64, None), ("KAYNAKLAR BAKANLIĞI:", CYAN, 64, None)])
    kutu(img, t, Z["once"], Z["ilk"] - 0.1, [("2014 · ÇEVRE RAPORU ONAYI", WHITE, 54, None), ("2017 · ÜRETİM LİSANSI", AMBER, 62, Z["sonra"])])
    kutu(img, t, Z["ilk"], Z["ikinci"] - 0.1, [("1. ÜNİTE", WHITE, 88, None), ("NİSAN 2018", AMBER, 104, Z["y18"] - 0.3)])
    kutu(img, t, Z["ikinci"], Z["ucuncu"] - 0.1, [("2. ÜNİTE", WHITE, 88, None), ("NİSAN 2020", AMBER, 104, Z["y20"] - 0.2)])
    kutu(img, t, Z["ucuncu"], Z["ayni"] - 0.1, [("3. ÜNİTE", WHITE, 88, None), ("MART 2021", AMBER, 104, None)])
    kutu(img, t, Z["ayni"], Z["boy"] - 0.1, [("4. ÜNİTE", WHITE, 88, None), ("LİSANS: EKİM 2021", AMBER, 76, None)])
    kutu(img, t, Z["boy"], Z["yani"] - 0.1, [("4 ÜNİTE", AMBER, 120, None), ("AYNI SAHADA, YAN YANA", WHITE, 60, None)])
    kutu(img, t, Z["yani"], END0, [("ÖNCE KÂĞIT", WHITE, 92, None), ("SONRA BETON VE ÇELİK", AMBER, 66, Z["sonra2"])])
    a = win(t, Z["boy"] + 0.2, Z["yani"] - 0.3, 0.25)
    if a > 0:
        cam = sc("s7", t - Z["boy"] + 0.1)
        for i, x in enumerate(UX):
            etiket(img, cam, (x, 62, 0), str(i + 1), a, CYAN, 50)


K.kur("render_santral_insaat_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
