#!/usr/bin/env python3
"""Gercekci 3D Short: Polonyum fabrikada ne ise yarar?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-polonium-210
Modeller, renkler ve kisiler temsili.
"""
from maket3 import *
import render_kalp_pili_3d as kp
import render_duman_dedektoru_3d as dd

NAME = "polonyum-fabrikada-ne-ise-yarar"
K = Kisa(NAME, vurgu=['kâğıt', 'öldürebilir', 'polonyum', ("1898'de", "Polonya'dan"), 'Alfa', 'deriyi', ('Tehlike', 'içine'), 'işe', ('statik', 'elektriği'), ('folyoda', 'kafesin'), '138', ('100',), 'kanalda', 'takip'],
         kaynak=YAV + [("Polonium-210 bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(ama=zt("Ama"), adi=zt("Adı"), mar=zt("Marie"), pol=zt("Polonya'dan"), alf=zt("Alfa"), der=zt("deriyi"), teh=zt("Tehlike"), ic=zt("içine"), peki=zt("Peki"), fab=zt("Fabrikalarda"), po=zt("Polonyum", 2), kaf=zt("koruyucu"),
         guc=zt("Gücünün"), dun=zt("Dünyada"), yuz=zt("100"))


def numune(u, t, e0, e1, uy=0.0, fov=44):
    """kucuk metal parca cam kapta."""
    S = hol(3.0)
    S.add(CYL, TRS((0, -1.05, 0), s=(1.35, 0.20, 1.1)), r((58, 72, 92)))
    S.add(CYL, TRS((0, -0.78, 0), s=(0.62, 0.34, 0.62)), KOYU_)
    S.add(CYL, TRS((0, -0.585, 0), s=(0.40, 0.05, 0.40)), L.CEL)
    S.add(("m3_prc", lambda: m_lathe([(0, 0), (0.24, 0), (0.27, 0.03), (0.27, 0.13), (0.24, 0.16), (0, 0.16)], 64)), TRS((0, -0.56, 0)), Mat(srgb((196, 200, 208)), 0.35, 0.6, emi=(0.05, 0.10, 0.18)))
    S.particle((0, -0.35, 0.1), 0.95, (0.35, 0.60, 1.0, 0.30 + 0.05 * math.sin(t * 4)), kind=0, add=True)
    S.add(("m3_kub", lambda: m_lathe([(0.55, 0.0), (0.55, 0.85), (0.50, 1.10), (0.36, 1.30), (0.16, 1.40), (0.0, 1.42)], 72)), TRS((0, -0.61, 0)), CAMM)
    S.add(SPH, TRS((0, 0.86, 0), s=0.07), CAMM)
    if uy > 0:
        a = 0.5 + 0.5 * math.sin(t * 8)
        S.light((0, 0.6, 1.4), 2.6, (1.0, 0.22, 0.10), 1.0 * uy * a)
    return ciz(S, kc(u, e0, e1, (0, -0.02, 0), fov=fov), t)


def sh_a1(u, t): return numune(u, t, (0.9, 0.9, 6.8), (0.6, 0.7, 6.0))
def sh_a3(u, t): return numune(u, t, (-0.8, 0.8, 6.0), (-0.5, 0.6, 5.5))


GOV = [q for q in NOK if 0.92 < q[1] < 1.44]


def ic(u, t, e0, e1, g0, fov=38, tur=1.0):
    """agizdan giren tanecikler mideye iner, oradan yayilir."""
    def ek(S):
        yol = [np.array((0.0, 1.625, 0.09)), np.array((0.0, 1.50, 0.02)), np.array((0.035, 1.16, 0.045))]
        for a, b in zip(yol[:-1], yol[1:]):
            S.add(CYL, align(tuple(a), tuple(b), 0.0085), r((226, 150, 140), 0.05).but(alpha=0.6, cast=False))
        S.add(SPH, TRS((0.045, 1.13, 0.045), rz(0.5), (0.062, 0.042, 0.034)), r((226, 120, 110), 0.12).but(alpha=0.65, cast=False))
        rng = np.random.default_rng(12)
        for i in range(56):
            f = clamp01((u + 0.7 - i * 0.026) / 1.5) * tur
            if f <= 0:
                continue
            m = yol[2] + rng.normal(size=3) * np.array((0.024, 0.014, 0.012))
            h = np.array(GOV[i % len(GOV)]) if i % 2 else m
            if f < 0.3:
                p = yol[0] + (yol[1] - yol[0]) * f / 0.3
            elif f < 0.65:
                p = yol[1] + (m - yol[1]) * (f - 0.3) / 0.35
            else:
                p = m + (h - m) * (f - 0.65) / 0.35
            S.add(SPH, TRS(tuple(p), s=0.0078), r((255, 90, 50), 1.0))
        S.particle((0.04, 1.13, 0.06), 0.11, (1.0, 0.3, 0.12, 0.35 * clamp01(u)), kind=0, add=True)
    return govde(u, t, e0, e1, g0, ek, fov)


def sh_a2(u, t): return ic(u, t, (0.6, 2.0, 2.9), (0.4, 1.95, 2.6), (0, 1.47, 0))
def sh_teh(u, t): return ic(u, t, (-0.7, 2.0, 3.4), (-0.4, 1.95, 3.1), (0, 1.34, 0), 38)


def sh_harita(u, t):
    """Polonya bayragi: ust beyaz, alt kirmizi (dalgali)."""
    S = hol(3.4)
    S.add(CYL, TRS((-1.35, 0.10, 0), s=(0.045, 2.6, 0.045)), L.CEL)
    S.add(SPH, TRS((-1.35, 1.44, 0), s=0.085), ALTIN)
    S.add(CYL, TRS((-1.35, -1.16, 0), s=(0.36, 0.10, 0.36)), r((58, 72, 92)))
    n = 44
    for i in range(n):
        x = i / n
        z = lambda q: 0.17 * q * math.sin(6.5 * q - t * 3.0)
        a, b = z(x), z(x + 1 / n)
        L_ = 2.55 / n
        T = TRS((-1.28 + 2.55 * (x + 0.5 / n), 0, (a + b) / 2), ry(-math.atan2(b - a, L_)))
        for y, c in ((1.06, (232, 232, 230)), (0.36, (206, 34, 54))):
            S.add(BOX, T @ TRS((0, y, 0), s=(L_ * 1.10, 0.70, 0.02)), r(c, 0.03, 0.85))
    return ciz(S, kc(u, (0.9, 0.9, 7.6), (0.5, 0.8, 7.0), (0, 0.30, 0), fov=44), t)


def sh_kd(u, t):
    """alfa: hem kagit hem deri durdurur."""
    return deri(u, t, "alfa")


def makine(u, t, e0, e1, g0, k=1.0, fov=46):
    """plastik film bandi, ustunde statik giderici cubuk: yukler (kivilcimlar) cubuktan sonra kaybolur."""
    S = hol(3.8)
    S.add(BOX, TRS((0, -1.02, 0), s=(4.0, 0.30, 1.9)), ko.KP.CELIK_KESIT)
    for x in (-1.75, 1.75):
        S.add(CYL, TRS((x, -0.42, 0), rx(math.pi / 2), (0.36, 1.5, 0.36)), L.CEL)
        for z in (-0.82, 0.82):
            S.add(BOX, TRS((x, -0.62, z), s=(0.22, 0.75, 0.10)), r((66, 78, 94)))
        for q in range(4):
            a = -t * 2.2 + q * math.pi / 2
            S.add(CYL, TRS((x + 0.22 * math.cos(a), -0.42 + 0.22 * math.sin(a), 0.755), rx(math.pi / 2), (0.04, 0.02, 0.04)), KOYU_)
    S.add(BOX, TRS((0, -0.05, 0), s=(3.5, 0.02, 1.35)), Mat(srgb((150, 196, 214)), 0.18, alpha=0.75))
    for i in range(12):
        x = -1.7 + (i * 0.2833 + t * 0.5) % 3.4
        S.add(BOX, TRS((x, -0.036, 0), s=(0.02, 0.004, 1.33)), r((220, 236, 240), 0.1))
    for x in (-0.30, 0.30):
        for z in (-0.82, 0.82):
            S.add(CYL, TRS((x, -0.047, z), s=(0.045, 1.65, 0.045)), L.CEL)
    S.add(BOX, TRS((0, 0.62, 0), s=(0.72, 0.30, 1.80)), r((214, 160, 40)))
    S.add(BOX, TRS((0, 0.45, 0), s=(0.52, 0.05, 1.5)), Mat(srgb((230, 214, 170)), 0.35, 0.5, emi=(0.10, 0.08, 0.04)))
    for i in range(16):                                      # film ustundeki yukler
        f = (i / 16 + t * 0.147) % 1.0
        x = -1.7 + 3.4 * f
        a = clamp01((0.05 - x) / 0.30)
        if a > 0.02:
            z = 0.52 * math.sin(i * 2.3)
            for d in ((0.075, 0.018), (0.018, 0.075)):
                S.add(BOX, TRS((x, 0.10 + 0.02 * math.sin(t * 9 + i), z), s=(d[0] * a, d[1] * a, 0.018)), r((255, 226, 70), 1.0))
    for i in range(22):                                      # havadaki iyonlar
        f = (t * 0.9 + i * 0.31) % 1.0
        S.add(SPH, TRS((0.20 * math.sin(i * 2.7), 0.42 - 0.44 * f, 0.62 * math.sin(i * 1.9)), s=0.026 * (1 - 0.5 * f)), r((110, 210, 255), 1.0))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_m1(u, t): return makine(u, t, (1.8, 1.9, 7.8), (1.3, 1.6, 7.1), (0, 0.10, 0))
def sh_m2(u, t): return makine(u, t, (-1.6, 1.3, 5.4), (-1.1, 1.1, 5.0), (0, 0.18, 0), fov=44)


def sh_kaf(u, t):
    """folyo seridi, ustunde koruyucu kafes."""
    S = hol(3.2)
    S.add(CYL, TRS((0, -1.10, 0), s=(1.5, 0.18, 1.0)), r((58, 72, 92)))
    T = TRS((0, 0.12, 0), ry(0.30 * math.sin(t * 0.7)) @ rx(0.35), 0.80)
    S.add(BOX, T @ TRS((0, 0, -0.16), s=(2.7, 1.25, 0.18)), r((214, 160, 40)))
    S.add(BOX, T @ TRS((0, 0, -0.05), s=(2.35, 0.72, 0.02)), Mat(srgb((236, 206, 120)), 0.30, 0.6, emi=(0.12, 0.09, 0.03)))
    S.add(CYL, TRS((0, -0.64, -0.12), s=(0.09, 0.84, 0.09)), L.CEL)
    k = sm(clamp01((t - Z["kaf"] + 0.4) / 0.6))
    d = 0.14 + 0.55 * (1 - k)
    if k > 0.02:
        for i in range(12):
            S.add(CYL, T @ TRS((-1.21 + 0.22 * i, 0, d), s=(0.017, 1.05, 0.017)), L.CEL)
        for y in (-0.52, -0.26, 0, 0.26, 0.52):
            S.add(CYL, T @ TRS((0, y, d), rz(math.pi / 2), (0.017, 2.60, 0.017)), L.CEL)
    return ciz(S, kc(u, (0.7, 0.8, 7.0), (0.4, 0.7, 6.4), (0, 0.05, 0), fov=44), t)


def sh_yari(u, t):
    """iki sutun: ilk gun ve 138 gun sonra."""
    S = hol(4.4)
    sutun(S, -0.95, 2.50, 1.0, (60, 130, 190), "BUGÜN", None, hs=0.34)
    sutun(S, 0.95, 1.25, clamp01((u - 0.2) / 0.8), (214, 120, 40), "138 GÜN", None, hs=0.30)
    return ciz(S, kc(u, (0.7, 1.0, 9.0), (0.4, 0.9, 8.5), (0, 0.30, 0), fov=46), t)


def sh_100(u, t):
    """terazide 100 gram."""
    S = hol(3.0)
    S.add(BOX, TRS((0, -0.92, 0), s=(3.0, 0.50, 1.6)), L.AHSAP)
    S.add(BOX, TRS((0, -0.50, 0.05), s=(1.75, 0.34, 1.15)), r((222, 224, 226)))
    S.add(BOX, TRS((0, -0.50, 0.63), s=(1.10, 0.22, 0.02)), KOYU_)
    L.yazi(S, TRS((0, -0.50, 0.65)), "100 g", 0.19, r((120, 255, 150), 1.0), font=XB)
    S.add(CYL, TRS((0, -0.30, 0), s=(0.10, 0.10, 0.10)), L.CEL)
    S.add(CYL, TRS((0, -0.23, 0), s=(0.66, 0.05, 0.66)), L.CEL)
    S.add(("m3_prc", lambda: m_lathe([(0, 0), (0.24, 0), (0.27, 0.03), (0.27, 0.13), (0.24, 0.16), (0, 0.16)], 64)), TRS((0, -0.20, 0), s=1.05), Mat(srgb((196, 200, 208)), 0.35, 0.6, emi=(0.05, 0.10, 0.18)))
    S.particle((0, -0.05, 0.1), 0.75, (0.35, 0.60, 1.0, 0.28), kind=0, add=True)
    return ciz(S, kc(u, (0.7, 0.9, 6.2), (0.4, 0.7, 5.5), (0, -0.25, 0), fov=44), t)


def sh_kagit(u, t):

    return kp.sh_kagit(u, t)


SHOTS = [(-1.0, sh_a1), (1.55, sh_kagit), (Z["ama"] - 0.1, sh_a2), (Z["adi"] - 0.1, sh_a3), (Z["mar"] - 0.1, ds("KEŞİF YILI", "1898", "MARIE CURIE", 1, 0.150)), (Z["pol"] - 0.7, sh_harita), (Z["alf"] - 0.1, sh_kagit), (Z["der"] - 0.4, sh_kd),
         (Z["teh"] - 0.1, sh_teh), (Z["peki"] - 0.1, sh_m1), (Z["fab"] + 0.9, sh_m2), (Z["po"] - 0.1, sh_kaf), (Z["guc"] - 0.1, sh_yari), (Z["dun"] - 0.1, sh_100), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["adi"] - 0.1, [("KÂĞIT DURDURUR", WHITE, 84, None), ("YUTULURSA ÖLDÜREBİLİR", KIRMIZI_Y, 64, Z["ama"])])
    kutu(img, t, Z["adi"], Z["alf"] - 0.1, [("ADI POLONYUM", AMBER, 88, None), ("POLONYA'DAN GELİYOR", WHITE, 70, Z["pol"] - 0.6)])
    kutu(img, t, Z["alf"], Z["teh"] - 0.1, [("ALFA IŞINI YAYAR", WHITE, 80, None), ("DERİYİ GEÇEMEZ", YES, 84, Z["der"])])
    kutu(img, t, Z["teh"], Z["peki"] - 0.1, [("TEHLİKE", KIRMIZI_Y, 92, None), ("VÜCUDA GİRİNCE", WHITE, 80, Z["ic"] - 0.4)])
    kutu(img, t, Z["peki"], Z["po"] - 0.1, [("NE İŞE YARIYOR?", WHITE, 82, None), ("STATİK ELEKTRİĞİ GİDERİR", AMBER, 60, Z["fab"])])
    kutu(img, t, Z["po"], Z["guc"] - 0.1, [("İNCE METAL FOLYODA", WHITE, 72, None), ("KORUYUCU KAFESTE", CYAN, 78, Z["kaf"])])
    kutu(img, t, Z["guc"], Z["dun"] - 0.1, [("138 GÜNDE", AMBER, 96, None), ("GÜCÜ YARIYA İNER", WHITE, 74, None)])
    kutu(img, t, Z["dun"], END0, [("DÜNYADA YILDA", WHITE, 82, None), ("YALNIZ 100 GRAM KADAR", AMBER, 66, Z["yuz"])])


K.kur("render_polonyum_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
