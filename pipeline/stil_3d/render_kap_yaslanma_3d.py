#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktor kabi neden yaslanir?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, "Backgrounder on Reactor Pressure Vessel Issues"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-reactor-pressure-vessel-issues
Notronlar, atom dizilimi, cubuk deneyi ve gerilme renkleri temsilidir.
"""
from maket2 import *
import render_bariyer_3d as bk
import render_yakit_demeti_3d as yd
import render_tmi_kontrol_3d as tm
import atom
import yakit

NAME = "reaktor-kabi-neden-yaslanir"
K = Kisa(NAME, vurgu=['yaşlanıyor', 'nötronlar', 'yakıtı', ('nötronlar', 'atomlara'), 'direnci', 'gevrekleşme', ('orta', 'bölümü'), ('ani', 'soğuma'), ('soğuk', 'gerilme'), ('az', 'nötron'), ('ek', 'inceleme'), 'kanalda', 'takip'],
         kaynak=YAV + [("Reactor Pressure Vessel notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(seb=zt("Sebebi"), rea=zt("Reaktörün"), cek=zt("Çekirdekten"), cel=zt("çelikteki"), zam=zt("Zamanla"), dir=zt("direnci"), bun=zt("Buna"), en=zt("En"), muh=zt("Mühendislerin"), bas=zt("Basınç"), sog=zt("soğuk"),
         ger=zt("gerilme"), yuz=zt("yüzden"), duv=zt("duvara"), gev=zt("Gevrekleşme", 2))
NOT = Mat((0.35, 0.65, 1.0), 0.5, emi=(0.35, 0.95, 1.8), cast=False)


def notron(S, t, n=60, k=1.0):
    """cekirdekten kab duvarina giden notronlar (arka yari, gorunur taraf)."""
    rng = np.random.default_rng(6)
    for i in range(int(n * k)):
        a = rng.uniform(-0.25, math.pi + 0.25)
        y = rng.uniform(1.8, 5.4)
        f = (rng.uniform() + t * 0.55) % 1.0
        q = 1.70 + 0.55 * f
        S.add(SPH, TRS((math.cos(a) * q, y + 0.10 * f, -math.sin(a) * q), s=0.055 if f < 0.9 else 0.075), NOT)


def halka(S, a):
    kapali(S)
    S.light((-3, 5, 9), 14.0, (1.0, 0.97, 0.92), 1.6)
    S.add(("ky_bant", lambda: m_lathe([(2.44, 1.5), (2.50, 1.55), (2.50, 5.65), (2.44, 5.7)], 160)), TRS((0, 0, 0)), Mat((0.62, 0.30, 0.06), 0.7, emi=(0.75 * a, 0.30 * a, 0.03 * a)))


def kab(u, t, e0, e1, g0, g1, fov, cut, ek=None, kor=0.4, isik=1.6):
    return katki(bk, lambda: bk.kab_sahne(t, bk.kcam(u, e0, e1, g0, g1, fov), cut=cut, kor=kor, on=1.0, isik=isik), ek or (lambda S: None))


def kapali(S):
    """kabin kesilmemis dis govdesi: silindir, yarim kure dip ve dort nozul."""
    m = Mat(srgb((156, 162, 170)), 0.42, 0.45, pat="fircali", scale=0.6)
    a = np.linspace(-math.pi / 2, 0, 30)
    pr = [(max(0.0, 2.45 * math.cos(q)), 0.05 + 2.45 * math.sin(q)) for q in a] + [(2.45, 8.95)]
    S.add(("ky_govde", lambda: m_lathe(pr, 160)), TRS((0, 0, 0)), m)
    for k in range(4):
        q = math.pi / 4 + k * math.pi / 2
        d = np.array((math.cos(q), 0, math.sin(q)))
        S.add(CYL, align(tuple(d * 2.2 + (0, 7.6, 0)), tuple(d * 3.8 + (0, 7.6, 0)), 0.52), m)


def kisi(S):
    kapali(S)
    S.light((3, 7, 9), 14.0, (1.0, 0.97, 0.92), 2.0)
    """olcek: kalkan duvarinin ustunde duran isci."""
    doz.insan(S, TRS((-4.2, 6.9, -0.5), ry(0.7)), ust=srgb((224, 120, 40)), alt=srgb((44, 52, 74)), uzun_kol=True)
    S.add(SPH, TRS((-4.2, 6.9 + 1.755, -0.5), s=(0.13, 0.10, 0.14)), r((236, 206, 60)))


def sh_a1(u, t): return kab(u, t, (2.6, 9.4, 17.2), (2.1, 8.9, 16.2), (-0.7, 5.2, 0), (-0.7, 5.1, 0), 56, 1.0, kisi)
def sh_a1b(u, t): return kab(u, t, (2.6, 6.8, 13.6), (2.1, 6.2, 12.4), (0, 4.9, 0), (0, 4.5, 0), 48, 1.0, kor=0.7)
def sh_a2(u, t): return kab(u, t, (0.6, 5.6, 14.4), (0.4, 5.2, 13.2), (0, 4.3, 0), (0, 4.1, 0), 48, 1.0, lambda S: notron(S, t, 90))
def sh_a3(u, t): return kab(u, t, (-1.6, 8.2, 17.0), (-1.2, 7.6, 16.0), (0, 4.6, 0), (0, 4.4, 0), 48, 1.0, kor=1.0)
def sh_n1(u, t): return kab(u, t, (-0.9, 4.6, 6.6), (-0.5, 4.5, 6.1), (1.55, 4.0, -0.6), (1.65, 3.95, -0.7), 50, 1.0, lambda S: notron(S, t, 110))
def sh_bant2(u, t):
    a = 0.55 + 0.45 * math.sin((u + 1.9) * 4.5)
    return kab(u, t, (3.8, 7.6, 13.0), (3.2, 7.2, 12.2), (0, 4.6, 0), (0, 4.5, 0), 46, 1.0, lambda S: halka(S, a))


def sh_bant(u, t):
    a = 0.55 + 0.45 * math.sin(u * 4.5)
    return kab(u, t, (-2.6, 5.0, 18.2), (-2.0, 4.8, 17.2), (0, 4.9, 0), (0, 4.8, 0), 48, 1.0, lambda S: halka(S, a))


def soguk(S, t):
    """soguk su nozul hizasindan ic duvar boyunca iner."""
    rng = np.random.default_rng(9)
    for i in range(330):
        f = (rng.uniform() + t * 0.42) % 1.0
        s = -1 if i % 2 else 1
        a = 0.35 + rng.uniform(-0.45, 0.45) * (0.25 + 0.75 * f)
        q = 2.04 + 0.08 * rng.uniform()
        y = 7.5 - 7.0 * f
        S.particle((s * math.cos(a) * q, y, -math.sin(a) * q), 0.24, (0.30, 0.66, 1.0, 0.42), kind=1, seed=i * 0.61, rot=i)
        if i % 3 == 0:
            S.add(SPH, TRS((s * math.cos(a) * q, y, -math.sin(a) * q), s=(0.045, 0.10, 0.045)), Mat((0.2, 0.55, 0.95), 0.4, emi=(0.08, 0.32, 0.75), cast=False))


def sh_su1(u, t): return kab(u, t, (1.2, 8.6, 16.6), (0.9, 8.1, 15.6), (0, 5.0, 0), (0, 4.8, 0), 48, 1.0, lambda S: soguk(S, t))
def sh_oda(u, t): return tm.sh_o3(u, t)


def sh_atom(u, t):
    """notron, celikteki demir atomlarina carpar ve onlari yerinden oynatir."""
    S = Sahne()
    atom_ortami(S)
    v = u - 0.95
    m = Mat(srgb((150, 158, 170)), 0.45, 0.35)
    for i in range(-3, 4):
        for j in range(-4, 5):
            for q in range(3):
                p = np.array((i * 2.5, j * 2.5, -q * 2.5), float)
                d = np.linalg.norm(p - np.array((-1.2, 0.6, 0.0)))
                if v > 0 and q < 2:
                    g = math.exp(-d / 2.6) * sm(clamp01((v - d * 0.05) / 0.35))
                    rng = np.random.default_rng((i + 9) * 100 + (j + 9) * 10 + q)
                    p = p + g * rng.normal(0, 1.35, 3)
                    vur = g * math.exp(-max(0, v - d * 0.05) * 1.6)
                else:
                    vur = 0.0
                S.add(SPH, TRS(tuple(p), s=1.02), m if vur < 0.03 else Mat(srgb((214, 150, 90)), 0.5, 0.1, emi=(1.0 * vur, 0.42 * vur, 0.08 * vur)))
    p0, p1 = np.array((-15.0, 13.0, 15.0)), np.array((-1.2, 0.6, 1.4))
    if v < 0:
        k = clamp01(u / 0.95)
        p = p0 + (p1 - p0) * k
        atom.neutron(S, p, 0.55, glow=1.4, trail=[p + (p0 - p1) * 0.025 * j for j in range(1, 9)])
    else:
        S.particle(tuple(p1), 4 + 9 * v, (0.5, 0.8, 1.0, 0.45 * math.exp(-v * 2.4)), kind=0, add=True)
        p = p1 + np.array((9.0, 3.0, 9.0)) * v
        if v < 1.2:
            atom.neutron(S, p, 0.55, glow=1.2, trail=[p - np.array((9.0, 3.0, 9.0)) * 0.03 * j for j in range(1, 6)])
    return ciz(S, kc(u, (5, 4, 31), (4, 3.4, 28), (0, 0.4, 0), fov=46), t)


def cubuk(S, y, k, gevrek):
    """uc noktadan egilen centikli celik cubuk: taze celik bukulur, gevrek celik kirilir."""
    m = Mat(srgb((176, 182, 190)), 0.4, 0.55, pat="fircali", scale=2.0)
    for s in (-1, 1):
        S.add(CYL, TRS((1.15 * s, y - 0.30, 0), rx(math.pi / 2), (0.14, 0.9, 0.14)), L.CEL)
        S.add(BOX, TRS((1.15 * s, y - 0.50, 0), s=(0.42, 0.24, 0.9)), r((66, 78, 94)))
    a = (0.36 if not gevrek else 0.10) * k
    kir = gevrek and k > 0.55
    q = sm(clamp01((k - 0.55) / 0.25)) if kir else 0.0
    for s in (-1, 1):
        T = TRS((0.10 * q * s, y - 0.62 * a - 0.10 * q, 0), rz(s * (a + 0.34 * q)))
        S.add(BOX, T @ TRS((0.78 * s, 0, 0), s=(1.56, 0.30, 0.42)), m)
        if gevrek and q > 0.05:
            S.add(BOX, T @ TRS((0.005 * s, 0, 0), s=(0.02, 0.28, 0.40)), r((236, 120, 40), 0.55))
    if not gevrek or not kir:
        S.add(BOX, TRS((0, y - 0.62 * a, 0), s=(0.16, 0.29, 0.42)), m)
    S.add(BOX, TRS((0, y + 0.62 - 0.30 * k - (0.28 * a if not gevrek else 0), 0), s=(0.26, 0.80, 0.50)), r((214, 160, 40)))
    if kir:
        rng = np.random.default_rng(5)
        v = (k - 0.55) * 2.0
        for i in range(12):
            d = rng.normal(0, 1, 3)
            S.add(BOX, TRS((0.5 * d[0] * v, y + 0.3 * abs(d[1]) * v - 0.7 * v * v, 0.25 + 0.4 * abs(d[2]) * v), rz(i) @ rx(i * 2.0), 0.035), m)


def deney(u, t, e0, e1, g0, k):
    S = ko.hol(((0, 0.3, 0), 3.8), 1.0)
    S.add(BOX, TRS((0, -0.95, -0.55), s=(3.4, 0.5, 0.5)), r((66, 78, 94)))
    S.add(BOX, TRS((0, 0.45, -0.72), s=(3.4, 3.1, 0.12)), r((52, 62, 78)))
    for y, ad, g in ((1.12, "YENİ ÇELİK", False), (-0.32, "GEVREK ÇELİK", True)):
        cubuk(S, y, k, g)
        S.add(BOX, TRS((0, y - 0.62, -0.30), s=(3.2, 0.06, 1.0)), r((66, 78, 94)))
        tabela(S, 0, y - (0.66 if not g else 0.47), 0.24, ad, 0.17, 1.60, r((34, 104, 178), 0.15) if not g else r((196, 84, 24), 0.2))
    return ciz(S, kc(u, e0, e1, g0, fov=46), t)


def sh_d1(u, t): return deney(u, t, (-0.9, 1.2, 9.8), (-0.6, 1.1, 9.2), (0, 0.42, 0), sm(clamp01((u - 0.5) / 2.2)))
def sh_d2(u, t): return deney(u, t, (1.6, 0.4, 7.9), (1.3, 0.35, 7.5), (0.0, 0.36, 0), 1.0)


def sh_gerilme(u, t):
    """kab duvari kesiti: icten soguk (mavi), distan sicak (kirmizi), ic yuzde catlak."""
    S = ko.hol(((0, 0.5, 0), 4.2), 1.0)
    k = sm(clamp01(u / 1.0))
    n = 9
    for i in range(n):
        f = i / (n - 1)
        so = np.array((44, 120, 226)) * (1 - f) + np.array((226, 92, 40)) * f
        c = np.array((168, 174, 182)) * (1 - k) + so * k
        w = 1.9 / n
        cek = 0.035 * k * (1 - f)
        S.add(BOX, TRS((-0.95 + w * (i + 0.5), 0.35, 0), s=(w * 1.002, 2.9 - cek, 1.1)), r(tuple(int(v) for v in c), 0.12, 0.6))
    q = sm(clamp01((t - Z["ger"] + 0.5) / 1.0))
    if q > 0.02:
        for j, (a, b) in enumerate((((-0.95, 0.42), (-0.72, 0.34)), ((-0.72, 0.34), (-0.52, 0.44)), ((-0.52, 0.44), (-0.30, 0.36)))):
            h = clamp01(q * 3 - j)
            if h > 0.02:
                e = (a[0] + (b[0] - a[0]) * h, a[1] + (b[1] - a[1]) * h)
                S.add(BOX, TRS(((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, 0.553), rz(math.atan2(e[1] - a[1], e[0] - a[0])), (math.hypot(e[0] - a[0], e[1] - a[1]) + 0.02, 0.050 - 0.013 * j, 0.012)), KOYU_)
    for i in range(26):
        f = (i * 0.137 + t * 0.7) % 1.0
        S.add(SPH, TRS((-1.12 - 0.05 * (i % 3), 1.85 - 3.0 * f, -0.45 + 0.9 * ((i * 0.37) % 1.0)), s=(0.05, 0.13, 0.05)), Mat((0.2, 0.55, 0.95), 0.4, emi=(0.08, 0.32, 0.75), cast=False))
    tabela(S, -0.78, 1.42, 0.62, "SOĞUK", 0.19, 1.0, r((34, 104, 178), 0.15))
    tabela(S, 0.62, 1.42, 0.62, "SICAK", 0.19, 1.0, r((186, 60, 30), 0.2))
    return ciz(S, kc(u, (-1.8, 1.1, 8.6), (-1.3, 1.0, 8.0), (-0.05, 0.72, 0), fov=46), t)


def sh_ust2(u, t): return sh_ust(u + 2, t, ((-1.4, 0.9, 5.6), (-1.0, 0.85, 5.2)))


def sh_ust(u, t, kk=((0.8, 1.5, 9.2), (0.5, 1.4, 8.6))):
    """cekirdek ustten: dis siradaki demetler dusuk guclu, duvara az notron gider."""
    S = ko.hol(((0, 0, 0), 4.0), 1.0)
    S.ssao = 0.15
    T = TRS((0, 0.35, 0), rx(math.pi / 2 - 0.45), 0.72)
    S.add(("ky_duv", lambda: m_lathe([(2.20, -0.45), (2.42, -0.45), (2.42, 0.45), (2.20, 0.45), (2.20, -0.45)], 140)), T, Mat(srgb((168, 176, 186)), 0.4, 0.5))
    k = sm(clamp01((u - 0.3) / 0.8))
    P = [tuple(p) for p in yakit.core_positions()]
    st = set((round(x / 0.217, 0), round(z / 0.217, 0)) for x, z in P)
    for x, z in P:
        i, j = round(x / 0.217, 0), round(z / 0.217, 0)
        dis_ = any((i + a, j + b) not in st for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        c0 = np.array((236, 138, 44))
        c = c0 * (1 - k) + np.array((70, 110, 168)) * k if dis_ else c0
        S.add(BOX, T @ TRS((x, 0, z), s=(0.196, 0.7, 0.196)), r(tuple(int(v) for v in c), 0.35))
    rng = np.random.default_rng(2)
    for i in range(70):
        a = rng.uniform(0, 6.28)
        f = (rng.uniform() + t * 0.6) % 1.0
        if i % 5 and k > 0.5:
            continue
        q = 1.70 + 0.46 * f
        S.add(SPH, T @ TRS((q * math.cos(a), 0.42, q * math.sin(a)), s=0.05), NOT)
    S.add(CYL, TRS((0, -0.95, -0.6), s=(0.5, 0.5, 0.4)), L.CEL)
    return ciz(S, kc(u - (2 if kk[0][0] < 0 else 0), *kk, (0, 0.45, 0) if kk[0][0] > 0 else (0.35, 0.55, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (2.1, sh_a1b), (Z["seb"] - 0.1, sh_a2), (Z["rea"] - 0.1, sh_a3), (Z["cek"] - 0.1, sh_n1), (Z["cel"] - 0.05, sh_atom), (Z["zam"] - 0.1, sh_d1), (Z["bun"] - 0.1, sh_d2), (Z["en"] - 0.1, sh_bant), (Z["en"] + 1.8, sh_bant2), (Z["muh"] - 0.1, sh_oda),
         (Z["bas"] - 0.1, sh_su1), (Z["sog"] + 0.9, sh_gerilme), (Z["yuz"] - 0.3, yd.sh_c1), (Z["duv"] - 0.5, sh_ust), (Z["duv"] + 1.3, sh_ust2), (Z["gev"] - 0.1, ds("GEVREKLEŞME SINIRI", "EK İNCELEME", "SINIRA GELİRSE ŞART", 1, 0.068)), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["seb"] - 0.1, [("ÇELİK REAKTÖR KABI", WHITE, 76, None), ("İÇERİDEN YAŞLANIYOR", AMBER, 72, None)])
    kutu(img, t, Z["seb"], Z["rea"] - 0.1, [("SEBEBİ: NÖTRONLAR", CYAN, 78, None)])
    kutu(img, t, Z["rea"], Z["cek"] - 0.1, [("YAKIT KABIN İÇİNDE", WHITE, 76, None)])
    kutu(img, t, Z["cek"], Z["zam"] - 0.1, [("KAÇAN NÖTRONLAR", CYAN, 80, None), ("ÇELİĞE ÇARPIYOR", WHITE, 80, Z["cel"] - 0.4)])
    kutu(img, t, Z["zam"], Z["en"] - 0.1, [("ÇATLAMA DİRENCİ AZALIR", WHITE, 64, None), ("ADI: GEVREKLEŞME", AMBER, 78, Z["bun"])])
    kutu(img, t, Z["en"], Z["muh"] - 0.1, [("EN ÇOK ETKİLENEN YER", WHITE, 68, None), ("ORTA BÖLÜM", AMBER, 94, Z["en"] + 1.0)])
    kutu(img, t, Z["muh"], Z["yuz"] - 0.3, [("HESAPLANAN TEHLİKE", WHITE, 72, None), ("ANİ SOĞUMA", CYAN, 94, Z["muh"] + 1.2)])
    kutu(img, t, Z["yuz"] - 0.2, Z["gev"] - 0.1, [("BİRÇOK REAKTÖRDE ÖNLEM", WHITE, 62, None), ("DUVARA DAHA AZ NÖTRON", YES, 64, Z["duv"] - 0.3)])
    kutu(img, t, Z["gev"], END0, [("SINIRA GELİRSE", WHITE, 82, None), ("EK İNCELEME ŞART", AMBER, 78, Z["gev"] + 1.0)])


K.kur("render_kap_yaslanma_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
