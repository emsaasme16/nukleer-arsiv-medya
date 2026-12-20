#!/usr/bin/env python3
"""Gercekci 3D Short: Isinlanmis yiyecek radyoaktif olur mu (isinlanmis-yiyecek-radyoaktif-olur-mu.mp4), 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-20 acildi ve okundu): EPA RadTown, "Food Irradiation" https://www.epa.gov/radtown/food-irradiation
Kullanim: WORK=.. KALITE=2 FPS=60 python render_isinlanmis_yiyecek_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import isinlama as I
import bardak as B
import doz

NAME = "isinlanmis-yiyecek-radyoaktif-olur-mu"
K = Kisa(NAME,
         vurgu=["radyasyondan", "radyoaktif", "hayır.", "ışınlama", ("röntgen", "elektron", "gama"), "değmez.", "ışın", ("bakteri", "koparır."), "ölür", "filizlenmesini", "yıllarca",
                "çözmez.", "zehir,", "işaret", "kalmaz.", "kanalda", "takip"],
         kaynak=[("ABD Çevre Koruma Ajansı (EPA):", WHITE, F_SB), ("RadTown, Food Irradiation", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(peki=zt("Peki"), cev=zt("Cevap"), pak=zt("Paketli"), bnt=zt("bant"), ora=zt("Orada"), ron=zt("röntgen"), ele=zt("elektron"), gam=zt("gama"), yiy=zt("Yiyecek", 2), ici=zt("İçinden"),
         bu=zt("Bu", 2), kop=zt("kimyasal"), bak=zt("Bakteri", 2), amer=zt("Amerikan"), pat=zt("patatesin"), tam=zt("Tam"), yil=zt("buzdolabı"), ama=zt("Ama"), zeh=zt("Bakterinin"), kal=zt("yiyecekte"),
         ame2=zt("Amerika'da"), eti=zt("etiketinde"), yani=zt("Yani"))
Z["ama2"] = Z["yani"] + 1.9


def perde(S, x, t):
    """bandin ustunde ince isin perdesi: asagi inen mavi damlalar."""
    rng = np.random.default_rng(15)
    for i in range(130):
        z, f0, dx = rng.uniform(-1.05, 1.05), rng.uniform(), rng.uniform(-0.12, 0.12)
        S.add(SPH_LO, TRS((x + dx, 3.5 - 3.4 * ((f0 + t * 0.9) % 1.0), z), s=0.034), I.CAMG)
    S.light((x, 1.8, 0.8), 3.6, (0.25, 0.7, 1.0), 1.2)


def a1(u, t, e0, e1, g0, g1, fov):                        # cilekler isin perdesinden cikiyor
    S = Sahne()
    I.ortam(S, ((0.5, 1.0, 0), 5.5), 0.85)
    I.salon(S, t, yuk=False, v=0.55, kapi=-13.6)
    S.add(BOX, TRS((0.2, 3.95, -0.1), s=(1.0, 0.8, 3.2)), I.CELIK)
    S.add(BOX, TRS((0.2, 0.7, -1.75), s=(0.7, 6.3, 0.22)), I.CELIK)
    S.add(BOX, TRS((0.2, 3.53, -0.1), s=(0.5, 0.06, 2.5)), I.CAMG.but(emi=(0.10, 0.45, 0.8)))
    perde(S, 0.2, t)
    for i in range(-3, 3):
        I.kap(S, TRS((1.0 + 0.55 * (t + 1) + 3.3 * i, 0.01, 0)))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_a1(u, t): return a1(u, t, (4.6, 2.9, 5.4), (4.2, 2.6, 5.0), (1.2, 0.9, 0), (1.5, 0.85, 0), 48)
def sh_a1b(u, t): return a1(u, t, (-1.0, 2.3, 4.4), (0.2, 2.0, 4.2), (0.6, 0.95, 0), (1.3, 0.95, 0), 44)


def ol(u, t, e0, e1, g0, g1, kur=None, fov=44, det=True):
    """tezgahta cilek kabi + olcer."""
    S = Sahne()
    B.ortam(S, 1.0, ((0, 1.0, 0.3), 4.5))
    B.oda(S)
    I.kap(S, TRS((0.45, 0, -0.35), ry(-0.12), 0.95))
    if det:
        doz.dedektor(S, TRS((-0.75, 0, 1.25), ry(0.22), 3.8), 0.05 + 0.02 * math.sin(t * 6) * math.sin(t * 2.7))
    if kur:
        kur(S)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_a2(u, t): return ol(u, t, (0.9, 2.6, 6.8), (0.5, 2.3, 6.2), (0, 0.75, 0.3), (0, 0.75, 0.3))


def sh_a3(u, t):
    def kur(S):
        for p, r, s in (((-0.55, 0.43, 1.2), 0.5, 0.95), ((0.35, 0.41, 1.45), 2.2, 0.9)):
            I.cilek(S, TRS(p, ry(r) @ rz(1.75), s))
    return ol(u, t, (-0.6, 1.4, 4.2), (0.1, 1.2, 3.7), (0, 0.62, 0.8), (0, 0.60, 0.9), kur, fov=40, det=False)


def sal(u, t, e0, e1, g0, g1, fov=50):
    S = Sahne()
    I.ortam(S, ((0, 1.5, 0), 11.0))
    I.salon(S, t, v=1.5)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_b1(u, t): return sal(u, t, (-9.5, 5.6, 9.5), (-7.5, 4.8, 8.6), (2.0, 0.9, 0), (2.5, 1.0, 0), 52)
def sh_b2(u, t): return sal(u, t, (-2.6, 2.9, 3.4), (0.2, 2.6, 2.4), (6, 1.25, 0), (6.5, 1.15, 0), 54)


def od(u, t, kay, e0, e1, g0, g1, v=0.5, fov=50):
    S = Sahne()
    I.odaici(S, t, v)
    kay(S, t)
    for i in range(6):
        x = -9.0 + (i * 3.4 + t * v) % 20.4
        (I.koli if i % 2 else I.kap)(S, TRS((x, 0.01, 0)))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def uclu(S, t):
    for x, m, c in ((-2.6, I.MOR, (0.55, 0.3, 1.0)), (0.0, I.CAMG, (0.25, 0.7, 1.0)), (2.6, I.YES, (0.3, 1.0, 0.45))):
        S.add(BOX, TRS((x, 3.9, -0.6), s=(1.6, 0.5, 1.2)), I.CELIK)
        S.add(BOX, TRS((x, 3.62, -0.6), s=(1.2, 0.06, 0.8)), m)
        S.light((x, 2.4, 0.5), 2.6, c, 0.9)
    S.add(BOX, TRS((0, 4.4, -0.6), s=(19, 0.25, 0.5)), I.CELIK)


def sh_o0(u, t): return od(u, t, uclu, (1.8, 2.6, 8.6), (0.8, 2.4, 7.8), (0, 1.8, 0), (0, 1.8, 0), fov=52)
def sh_o1(u, t): return od(u, t, I.rontgen, (2.4, 2.6, 7.6), (1.6, 2.3, 7.0), (0, 1.9, 0), (0, 1.8, 0))
def sh_o2(u, t): return od(u, t, I.elektron, (-2.4, 2.4, 7.4), (-1.6, 2.2, 6.8), (0, 1.9, 0), (0, 1.8, 0))
def sh_o3(u, t): return od(u, t, I.gamaraf, (3.2, 2.8, 7.4), (2.6, 2.6, 6.9), (0, 1.6, -0.8), (0, 1.6, -0.8))


def sh_o4(u, t):                                          # yukaridan: kaynak rafi ile bant arasinda bosluk
    return od(u, t, lambda S, t: I.gamaraf(S, t, dalgali=False), (4.6, 5.2, 5.4), (3.4, 5.4, 5.8), (0, 0.9, -1.3), (0, 0.9, -1.3))


def ic(u, t, e0, e1, g0, g1, ad="x", mat=I.MOR, fov=44):
    """yari saydam dev cilek: isin girer ve cikar."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.018, 0.022, 0.030)
    S.bloom, S.bloom_th = 0.4, 1.2
    for i in range(7):
        d = -8.0 + (u * 5.2 + i * 2.35 + 4) % 16.5
        y, z = (-1.0, 0.1, -0.4, 0.5, -0.8, 0.3, -0.2)[i], (0.3, -0.2, 0.5, 0.2, -0.3, 0.4, 0.0)[i]
        I.dalga(S, ad + "b", (d, y, z), (1, 0, 0), mat, boy=0.75, gen=0.22, L=2.3, r=0.05)
    T = TRS((0, -0.25, 0), ry(0.4 + 0.12 * math.sin(t * 0.6)) @ rz(0.10), 3.1)
    S.add(("is_cilek", I.m_cilek), T, I.CILEK.but(alpha=0.50, cast=False))
    S.add(("is_cek", I.m_cekirdek), T, I.CEKIRDEK)
    S.add(("is_canak", I.m_canak), T, I.YAPRAK)
    S.add(("is_oz", lambda: m_lathe(B._yum([(0, -0.42), (0.10, -0.36), (0.22, -0.05), (0.20, 0.22), (0, 0.32)], 50), 60)), T, Mat(srgb((232, 150, 130)), 0.7, alpha=0.55, cast=False))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_g(u, t): return ic(u, t, (1.2, 1.2, 10.0), (0.4, 0.8, 9.4), (0, 0.1, 0), (0, 0.1, 0))


YERB = [((-1.5, 0.1, 0.4), 0.6, 1.0), ((1.2, 0.5, -0.8), -0.9, 1.0), ((0.1, -0.35, 1.7), 1.45, 0.85), ((-2.9, 0.7, -2.4), -0.3, 1.0), ((3.0, 0.2, -2.6), 1.1, 1.05), ((0.2, 1.5, -2.9), 0.2, 0.9), ((2.3, -0.5, 1.3), 0.3, 0.8)]


def bk(u, t, olu, e0, e1, g0, g1, dal=False, zeh=False, fov=46):
    S = Sahne()
    I.mikro(S)
    for i, (p, r, s) in enumerate(YERB):
        o = max(0.0, min(1.0, olu(i)))
        q = (p[0] + (1 - o) * 0.12 * math.sin(t * 1.1 + i * 2), p[1] - 0.45 * o + (1 - o) * 0.08 * math.sin(t * 1.5 + i), p[2])
        I.bakteri(S, TRS(q, ry(i * 0.5) @ rz(r), s), t, o, i * 1.7)
    I.kuf(S, TRS((-1.2, -1.6, -5.0), None, 1.3), max(0.0, min(1.0, olu(2))))
    if dal:
        for i in range(6):
            I.dalga(S, "xc", (-2.6 + 1.05 * i, 5.5 - (u * 6.5 + i * 2.1) % 12.5, 0.9 - 0.7 * (i % 3)), (0.12, -1, 0), I.MOR, boy=0.6, gen=0.17, L=2.0, r=0.04)
    if zeh:
        rng = np.random.default_rng(17)
        for i in range(34):
            p = np.array([rng.uniform(-3.0, 3.0), rng.uniform(-0.8, 1.9), rng.uniform(-2.5, 2.4)])
            k = sm((u * 1.6 - rng.uniform(0, 0.8)) / 0.4)
            p += 0.12 * np.array([math.sin(t + i), math.cos(t * 1.2 + i), math.sin(t * 0.8 + 2 * i)])
            if k > 0.02:
                I.zehir(S, p, t, i, 0.95 * k)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_k1(u, t): return bk(u, t, lambda i: 0.0, (1.4, 2.4, 8.2), (0.6, 2.0, 7.4), (0, 0.3, 0), (0, 0.3, 0), dal=True)


def sh_k2(u, t):                                          # bag kopar: DNA
    S = Sahne()
    doz.dna_ortam(S)
    k = sm((u - 0.9) / 0.5)
    doz.dna(S, t, kopuk=k, vurgu=0.8 * k)
    d = 10 - 11.0 * u
    if d > 0.4:
        I.dalga(S, "xd", (d * 0.35, d, 2.0), (-0.35, -1, 0), I.MOR, boy=1.4, gen=0.45, L=5.0, r=0.10)
    return ciz(S, kc(u, (2.5, 2.0, 17.0), (1.2, 1.0, 14.5), (0, 0, 0), (0, 0, 0), fov=46), t)


def sh_k3(u, t): return bk(u, t, lambda i: sm((u - 0.15 - 0.16 * i) / 0.6), (-1.6, 2.0, 7.4), (-0.6, 1.6, 6.6), (0, 0.1, 0), (0, 0.0, 0))


def pt(u, t, e0, e1, g0, g1, f, fov=46):
    S = Sahne()
    B.ortam(S, 1.0, ((0, 1.2, 0), 6.5))
    S.add(BOX, TRS((0, -0.1, 0), s=(40, 0.2, 30)), I.BETON_K)
    S.add(BOX, TRS((0, 5, -6), s=(40, 24, 0.2)), B.DUVAR)
    for x in (-4.2, 0, 4.2):
        for j in range(2):
            I.kasa(S, TRS((x, 1.55 * j, -3.9), ry(0.04 * x)), 0.0, 3 + j)
    I.kasa(S, TRS((-1.95, 0, 0.2), ry(0.10)), f, 0)
    I.kasa(S, TRS((1.95, 0, 0.2), ry(-0.10)), 0.0, 0)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_p1(u, t): return pt(u, t, (0.0, 4.6, 10.6), (0.0, 4.2, 9.8), (0, 1.1, 0), (0, 1.1, 0), 0.15 + 0.5 * sm(u / 2.2), 50)
def sh_p2(u, t): return pt(u, t, (-2.6, 3.1, 4.6), (-1.7, 3.0, 4.8), (-1.8, 1.55, 0.2), (-1.3, 1.5, 0.2), 0.65 + 0.35 * sm(u / 1.6), 44)


def rf(u, t, tur, e0, e1, g0, g1, fov=46):
    S = Sahne()
    B.ortam(S, 1.0, ((0, 4, 0), 8.5))
    S.sun_dir = norm((-0.35, 0.5, 0.9))
    S.light((0, 6, 6), 13.0, (1.0, 0.92, 0.80), 0.6)
    I.raf(S, tur)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_r1(u, t): return rf(u, t, "poset", (-2.6, 5.4, 12.0), (-1.2, 5.0, 10.6), (-0.2, 4.6, 0), (0, 4.5, 0))
def sh_r2(u, t): return rf(u, t, "poset", (2.0, 5.0, 7.6), (0.8, 4.9, 7.0), (0.9, 4.6, 0), (0.2, 4.6, 0), 44)
def sh_z1(u, t): return bk(u, t, lambda i: 1.0, (1.8, 2.2, 8.0), (1.0, 1.9, 7.2), (0, 0.1, 0), (0, 0.1, 0))
def sh_z2(u, t): return bk(u, t, lambda i: 1.0, (-1.0, 2.0, 7.2), (-0.2, 1.7, 6.4), (0, 0.2, 0), (0, 0.2, 0), zeh=True)


def sh_z3(u, t):                                          # zehir yiyecekte kalir
    def kur(S):
        rng = np.random.default_rng(23)
        for i in range(46):
            a, r, h = rng.uniform(0, 6.28), rng.uniform(0.2, 1.0), rng.uniform(0, 0.22)
            I.zehir(S, (0.45 + 1.15 * r * math.cos(a), 1.22 + 0.22 * (1 - r) + h + 0.03 * math.sin(t * 2 + i), -0.35 + 0.75 * r * math.sin(a)), t, i, 0.22)
    return ol(u, t, (-0.8, 2.6, 4.6), (0.0, 2.3, 4.0), (0.4, 0.95, -0.2), (0.42, 0.95, -0.2), kur, det=False)


def sh_e1(u, t): return rf(u, t, "market", (-2.4, 5.2, 10.6), (-1.0, 4.8, 9.2), (-0.2, 4.4, 0), (-1.0, 4.2, 0), 46)
def sh_e2(u, t): return rf(u, t, "market", (-0.6, 4.7, 5.0), (-1.3, 4.2, 4.2), (-1.5, 4.05, 0.9), (-1.62, 4.0, 0.9), 42)
def sh_y1(u, t): return ic(u, t, (-1.4, 1.0, 10.4), (-0.6, 0.8, 9.8), (0, 0.1, 0), (0, 0.1, 0), ad="g", mat=I.YES)


def son(u, t, e0, e1, g0, g1): return ol(u, t, e0, e1, g0, g1, lambda S: I.cilek(S, TRS((1.25, 0.42, 1.35), ry(0.7) @ rz(1.75), 0.9)))
def sh_y2(u, t): return son(u, t, (-1.2, 2.5, 6.0), (-0.6, 2.4, 6.6), (0, 0.80, 0.3), (0, 0.80, 0.3))
def sh_son(u, t): return son(u, t, (-0.6, 2.6, 7.6), (0.3, 2.5, 7.2), (0, 1.0, 0.3), (0, 1.0, 0.3))


SHOTS = [(-1.0, sh_a1), (1.6, sh_a1b), (Z["peki"] - 0.1, sh_a2), (Z["cev"] - 0.1, sh_a3), (Z["pak"] - 0.1, sh_b1), (Z["bnt"] + 0.3, sh_b2), (Z["ora"] - 0.1, sh_o0), (Z["ron"] - 0.1, sh_o1), (Z["ele"] - 0.1, sh_o2), (Z["gam"] - 0.1, sh_o3),
         (Z["yiy"] - 0.1, sh_o4), (Z["ici"] - 0.1, sh_g), (Z["bu"] - 0.1, sh_k1), (Z["kop"] - 0.3, sh_k2), (Z["bak"] - 0.1, sh_k3), (Z["amer"] - 0.1, sh_p1), (Z["pat"] - 0.1, sh_p2), (Z["tam"] - 0.1, sh_r1), (Z["yil"] - 0.1, sh_r2),
         (Z["ama"] - 0.1, sh_z1), (Z["zeh"] - 0.1, sh_z2), (Z["kal"] - 0.1, sh_z3), (Z["ame2"] - 0.1, sh_e1), (Z["eti"] - 0.1, sh_e2), (Z["yani"] - 0.1, sh_y1), (Z["ama2"], sh_y2), (END0, sh_son)]
KIR, MR, YS, MV = (255, 120, 104), (196, 160, 255), (126, 232, 110), (120, 210, 255)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["cev"] - 0.1, [("ÇİLEK RADYASYONDAN GEÇTİ", WHITE, 62, None), ("RADYOAKTİF Mİ?", AMBER, 100, None)])
    kutu(img, t, Z["cev"], Z["pak"] - 0.1, [("CEVAP:", WHITE, 84, None), ("HAYIR", YS, 116, None)])
    kutu(img, t, Z["pak"], Z["ora"] - 0.1, [("PAKETLİ YİYECEK", WHITE, 84, None), ("IŞINLAMA ODASINA GİRER", AMBER, 68, Z["bnt"])])
    kutu(img, t, Z["ora"], Z["ron"] - 0.1, [("ÜÇ IŞINDAN", WHITE, 84, None), ("BİRİ KULLANILIR", AMBER, 84, Z["ora"] + 0.5)])
    kutu(img, t, Z["ron"], Z["yiy"] - 0.1, [("1. RÖNTGEN IŞINI", MR, 76, None), ("2. ELEKTRON DEMETİ", MV, 76, Z["ele"] - 0.2), ("3. GAMA IŞINI", YS, 76, Z["gam"] - 0.2)])
    kutu(img, t, Z["yiy"], Z["bu"] - 0.1, [("KAYNAĞA HİÇ DEĞMEZ", WHITE, 78, None), ("YALNIZCA IŞIN GEÇER", AMBER, 78, Z["ici"] - 0.1)])
    kutu(img, t, Z["bu"], Z["amer"] - 0.1, [("BAKTERİ VE KÜFÜN", WHITE, 80, None), ("BAĞLARI KOPAR", KIR, 96, Z["kop"] - 0.2)])
    kutu(img, t, Z["amer"], Z["tam"] - 0.1, [("EPA'YA GÖRE", CYAN, 62, None), ("PATATESTE FİLİZLENME", WHITE, 72, Z["pat"] - 0.2), ("GECİKİR", AMBER, 96, Z["pat"] + 0.5)])
    kutu(img, t, Z["tam"], Z["ama"] - 0.1, [("TAM STERİL YİYECEK", WHITE, 78, None), ("DOLAPSIZ YILLARCA", AMBER, 84, Z["yil"] - 0.1)])
    kutu(img, t, Z["ama"], Z["ame2"] - 0.1, [("HER ŞEYİ ÇÖZMEZ", WHITE, 86, None), ("ESKİ ZEHİR KALIR", KIR, 90, Z["zeh"] + 0.4)])
    kutu(img, t, Z["ame2"], Z["yani"] - 0.1, [("ABD'DE ETİKETTE", WHITE, 84, None), ("BU İŞARET VAR", YS, 94, Z["eti"])])
    kutu(img, t, Z["yani"], END0, [("IŞIN İÇİNDEN GEÇER", WHITE, 78, None), ("ORADA KALMAZ", YS, 98, Z["ama2"])])


K.kur("render_isinlanmis_yiyecek_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
