#!/usr/bin/env python3
"""Gercekci 3D Short: Yol yaparken neden radyoaktif madde kullanilir?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-protection-and-security-of-radiation-sources
Modeller, renkler ve kisiler temsili.
"""
from maket4 import *
NAME = "yol-yaparken-neden-radyoaktif-madde-kullanilir"
K = Kisa(NAME, vurgu=[('yol', 'nemini', 'radyoaktif'), 'kapsülün', ('ne', 'kadar', 'su'), 'akışı', ('gizli', 'kusurları'), ('Petrol', 'doğal', 'gaz'), 'kaybolursa', ('yetmiş', 'yedi', 'binden'), ('kısa', 'sürede'), 'kanalda', 'takip'],
         kaynak=YAV + [("Radyasyon kaynakları bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(nem=zt("nemini"), min=zt("Minik"), yay=zt("Yaydığı"), ayni=zt("Aynı"), boru=zt("Boru"), pet=zt("Petrol"), peki=zt("Peki"), ame=zt("Amerika'da"), bin=zt("yetmiş"), ure=zt("üretiminden"), kay=zt("Kaybolan"), kisa=zt("kısa"))
ASF = Mat(srgb((52, 54, 58)), 0.95, pat="beton", scale=3.0)
TOP = Mat(srgb((146, 112, 78)), 0.95, pat="beton", scale=2.0)


def olcer(S, T, t, isik=1.0):
    """toprak nem olcer: sari govde, tutamak, ekran."""
    S.add(BOX, T @ TRS((0, 0.13, 0), s=(0.50, 0.24, 0.34)), r((232, 176, 36)))
    S.add(BOX, T @ TRS((0, 0.02, 0), s=(0.56, 0.05, 0.40)), KOYU_)
    S.add(BOX, T @ TRS((0.10, 0.26, 0.04), s=(0.22, 0.03, 0.18)), KOYU_)
    S.add(BOX, T @ TRS((0.10, 0.278, 0.04), s=(0.17, 0.012, 0.12)), r((110, 255, 150), 0.9 * isik))
    S.add(CYL, T @ TRS((-0.14, 0.52, 0), s=(0.026, 0.62, 0.026)), L.CEL)
    S.add(CYL, T @ TRS((-0.14, 0.84, 0), rz(math.pi / 2), (0.032, 0.20, 0.032)), KOYU_)


def silindir(S, x, t):
    """yol silindiri."""
    c = r((236, 156, 30))
    S.add(CYL, TRS((x - 0.62, -0.42, -0.35), rx(math.pi / 2), (0.40, 0.95, 0.40)), L.CEL)
    for q in range(5):
        a = -t * 1.2 + q * 1.257
        S.add(CYL, TRS((x - 0.62 + 0.28 * math.cos(a), -0.42 + 0.28 * math.sin(a), 0.13), rx(math.pi / 2), (0.035, 0.02, 0.035)), KOYU_)
    for z in (-0.78, 0.08):
        S.add(CYL, TRS((x + 0.72, -0.44, z), rx(math.pi / 2), (0.38, 0.22, 0.38)), KOYU_)
    S.add(BOX, TRS((x + 0.55, 0.02, -0.35), s=(0.95, 0.46, 0.75)), c)
    S.add(BOX, TRS((x - 0.30, -0.08, -0.35), s=(1.0, 0.16, 0.30)), c)
    S.add(BOX, TRS((x + 0.28, 0.98, -0.35), s=(0.85, 0.06, 0.80)), c)
    for a in (0.13, 0.66):
        for z in (-0.70, 0.0):
            S.add(CYL, TRS((x + a, 0.60, z), s=(0.026, 0.76, 0.026)), KOYU_)


def yol(u, t, e0, e1, g0, fov=46):
    S = hol(4.2)
    S.add(BOX, TRS((0, -1.02, 0), s=(5.0, 0.36, 2.6)), TOP)
    S.add(BOX, TRS((1.55, -0.83, -0.35), s=(1.90, 0.05, 1.7)), ASF)
    for i in range(3):
        S.add(BOX, TRS((0.85 + 0.62 * i, -0.80, -0.35), s=(0.34, 0.01, 0.06)), r((236, 236, 226)))
    silindir(S, 1.0 + 0.25 * math.sin(t * 0.5), t)
    olcer(S, TRS((-0.95, -0.84, 0.55), ry(0.2), 1.15), t)
    adam(S, -1.55, 0.25, 1.05, (240, 120, 30), y=-0.84)
    S.add(SPH, TRS((-1.55, 0.895, 0.24), s=(0.125, 0.085, 0.135)), r((244, 206, 40)))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return yol(u, t, (-1.6, 1.6, 8.8), (-1.1, 1.4, 8.0), (0, -0.10, 0))
def sh_a2(u, t): return yol(u, t, (-1.9, 1.0, 7.0), (-1.5, 0.9, 6.3), (-0.95, 0.05, 0.3), 44)


def sh_kap(u, t):
    """kapsulun icindeki minik parca, sonra kapanir."""
    S = hol(3.0)
    S.add(CYL, TRS((0, -1.10, 0), s=(1.2, 0.20, 1.0)), r((58, 72, 92)))
    kapsul(S, TRS((0, 0.15, 0), ry(t * 0.4) @ rz(0.22), 0.92), 1 - sm(clamp01((u - 1.1) / 1.0)))
    return ciz(S, kc(u, (0.8, 0.9, 6.4), (0.4, 0.7, 5.6), (0, 0.10, 0), fov=44), t)


def sh_top(u, t):
    """toprak kesiti: cihaz ustte, isin suya carpip geri doner."""
    S = hol(3.8)
    S.add(BOX, TRS((0, -0.55, 0), s=(3.5, 1.25, 1.5)), TOP)
    S.add(BOX, TRS((0, 0.09, 0), s=(3.52, 0.05, 1.52)), Mat(srgb((112, 84, 58)), 0.95))
    olcer(S, TRS((0, 0.12, 0.30), None, 1.3), t)
    rng = np.random.default_rng(11)
    W_ = [(rng.uniform(-1.6, 1.6), rng.uniform(-1.05, -0.12)) for _ in range(34)]
    for i, (x, y) in enumerate(W_):
        S.add(SPH, TRS((x, y, 0.76), s=(0.050, 0.062, 0.022)), r((70, 170, 255), 0.55))
    for i in range(18):
        x, y = W_[(i * 7) % 34]
        x *= 0.75
        f = (t * 0.55 + i * 0.137) % 1.0
        a, b = np.array((0.0, 0.10, 0.80)), np.array((x, y, 0.80))
        if f < 0.5:
            p, c = a + (b - a) * (f / 0.5), (255, 190, 50)
        else:
            p, c = b + (np.array((0.55 * x, 0.10, 0.80)) - b) * ((f - 0.5) / 0.5), (120, 255, 190)
        S.add(SPH, TRS(tuple(p), s=0.036), r(c, 1.0))
    return ciz(S, kc(u, (0.9, 1.4, 8.8), (0.5, 1.2, 8.1), (0, 0.34, 0), fov=44), t)


def sh_akis(u, t):
    """boruda su; disaridan olcen baslik."""
    S = hol(3.8)
    S.add(CYL, TRS((0, 0.05, 0), rz(math.pi / 2), (0.62, 5.6, 0.62)), Mat(srgb((190, 214, 226)), 0.3, alpha=0.20, cast=False))
    for x in (-1.9, 1.9):
        S.add(CYL, TRS((x, 0.05, 0), rz(math.pi / 2), (0.76, 0.16, 0.76)), L.CEL)
        S.add(BOX, TRS((x, -0.80, 0), s=(0.22, 0.9, 0.5)), L.CEL)
    rng = np.random.default_rng(3)
    for i in range(120):
        q, a = 0.52 * math.sqrt(rng.uniform()), rng.uniform(0, 6.28)
        x = -2.8 + 5.6 * ((rng.uniform() + t * 0.42 * (1.15 - 0.5 * q)) % 1.0)
        S.add(SPH, TRS((x, 0.05 + q * math.sin(a), q * math.cos(a)), s=(0.075, 0.034, 0.034)), r((60, 150, 235), 0.6))
    S.add(BOX, TRS((0, 0.98, 0), s=(0.62, 0.52, 0.62)), r((232, 176, 36)))
    S.add(BOX, TRS((0, -0.86, 0), s=(0.62, 0.40, 0.62)), KOYU_)
    S.add(BOX, TRS((0, 1.02, 0.32), s=(0.42, 0.20, 0.02)), KOYU_)
    for i in range(6):
        S.add(BOX, TRS((-0.15 + 0.06 * i, 0.98 + 0.02 * i, 0.335), s=(0.036, 0.05 + 0.02 * i + 0.02 * math.sin(t * 5 + i), 0.01)), r((110, 255, 150), 0.9))
    for i in range(9):
        f = (t * 0.9 + i / 9) % 1.0
        S.add(CYL_LO, TRS((0.12 * math.sin(i * 2.1), 0.70 - 1.32 * f, 0.10 * math.cos(i * 1.7)), s=(0.014, 0.12, 0.014)), r((255, 200, 60), 1.1).but(cast=False))
    return ciz(S, kc(u, (-1.4, 1.2, 8.4), (-0.9, 1.1, 7.8), (0, 0.18, 0), fov=44), t)


def sh_kaynak(u, t):
    """boru kaynagi ve arkasindaki film: gizli catlak goruntude belirir."""
    S = hol(3.8)
    for s in (-1, 1):
        S.add(CYL, TRS((s * 1.15, -0.35, 0.2), rz(math.pi / 2), (0.50, 2.2, 0.50)), Mat(srgb((120, 130, 142)), 0.45, 0.4))
    S.add(("m4_kyn", lambda: m_torus(0.50, 0.055, 72, 14)), TRS((0, -0.35, 0.2), rz(math.pi / 2)), Mat(srgb((176, 150, 120)), 0.6, 0.3))
    k = sm(clamp01((t - Z["boru"] - 0.6) / 0.6))
    S.add(BOX, TRS((0, 0.95, -0.35), s=(2.5, 1.12, 0.08)), KOYU_)
    S.add(BOX, TRS((0, 0.95, -0.305), s=(2.36, 0.99, 0.01)), r((60, 92, 116), 0.45))
    S.add(BOX, TRS((0, 0.95, -0.297), s=(0.26, 0.99, 0.01)), r((150, 186, 206), 0.5))
    P = [(-0.05, 1.32), (0.05, 1.18), (-0.04, 1.03), (0.06, 0.88), (-0.02, 0.74)]
    for a, b in zip(P[:-1], P[1:]):
        if k > 0.02:
            S.add(CYL_LO, align((a[0], a[1], -0.285), (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, -0.285), 0.020), r((255, 70, 40), 1.0))
    if k > 0.3:
        S.add(("m4_hlk", lambda: m_torus(0.42, 0.024, 72, 10)), TRS((0, 1.03, -0.27), rx(math.pi / 2), 1.0 + 0.04 * math.sin(t * 5)), r((255, 200, 60), 0.9 * k))
    return ciz(S, kc(u, (1.2, 1.0, 8.0), (0.8, 0.9, 7.3), (0, 0.32, 0), fov=44), t)


def sh_petrol(u, t):
    """yer katmanlari, kuyu ve inen olcum aleti."""
    S = hol(4.2)
    for y, h, c in ((0.42, 0.10, (104, 136, 74)), (0.12, 0.50, (150, 116, 82)), (-0.30, 0.34, (176, 160, 134)), (-0.64, 0.34, (40, 36, 40)), (-0.98, 0.34, (122, 116, 116))):
        S.add(BOX, TRS((0, y, 0), s=(3.7, h, 1.6)), Mat(srgb(c), 0.92, pat="beton", scale=2.0))
    for i in range(26):
        S.add(SPH, TRS((-1.7 + 0.136 * i, -0.64 + 0.10 * math.sin(i * 2.3), 0.80), s=(0.045, 0.045, 0.014)), r((214, 160, 50), 0.35))
    S.add(CYL, align((0, 0.50, 0.80), (0, -1.02, 0.80), 0.10), r((30, 32, 38)))
    y = 0.35 - 1.05 * sm(clamp01(u / 2.2))
    S.add(CYL_LO, align((0, 1.75, 0.92), (0, y, 0.92), 0.012), L.CEL)
    S.add(CYL, TRS((0, y - 0.14, 0.92), s=(0.055, 0.32, 0.055)), r((232, 176, 36), 0.3))
    S.particle((0, y - 0.14, 0.98), 0.55, (1.0, 0.7, 0.2, 0.45), kind=0, add=True)
    for a, b in (((-0.55, 0.47), (0, 1.80)), ((0.55, 0.47), (0, 1.80)), ((-0.40, 0.87), (0.40, 0.87)), ((-0.24, 1.27), (0.24, 1.27)), ((-0.55, 0.47), (0.40, 0.87)), ((-0.40, 0.87), (0.24, 1.27))):
        for z in (0.55, 0.05):
            S.add(CYL_LO, align((a[0], a[1], z), (b[0], b[1], z if b[1] < 1.7 else 0.30), 0.028), r((196, 66, 44)))
    S.add(BOX, TRS((1.30, 1.10, 0.2), s=(0.86, 1.06, 0.07)), KOYU_)
    S.add(BOX, TRS((1.30, 1.10, 0.24), s=(0.78, 0.98, 0.01)), r((20, 40, 58), 0.4))
    for i in range(22):
        f = i / 21
        if 0.47 + (0.35 - 1.05 * 1.0) * 0 + 1.45 * f > 1.45 * (1 - (0.35 - y) / 1.05):
            w = 0.10 + 0.05 * math.sin(i * 1.9) + (0.36 if 5 <= i <= 9 else 0)
            S.add(BOX, TRS((0.96 + w / 2, 0.68 + 0.84 * f, 0.25), s=(w, 0.026, 0.006)), r((255, 190, 60) if 5 <= i <= 9 else (90, 200, 220), 0.9))
    return ciz(S, kc(u, (-1.2, 1.4, 9.0), (-0.8, 1.2, 8.4), (0, 0.38, 0), fov=46), t)


def raf(u, t, e0, e1, geri, fov=44):
    """rafta kapsuller; ortadaki yeri bos; geri: kapsul yerine doner."""
    S = hol(3.8)
    for y in (-0.72, 0.42):
        S.add(BOX, TRS((0, y, 0), s=(3.5, 0.08, 0.9)), L.CEL)
    for x in (-1.72, 1.72):
        S.add(BOX, TRS((x, 0.02, 0), s=(0.08, 2.5, 0.9)), r((58, 72, 92)))
    a = 0.5 + 0.5 * math.sin(t * 6)
    for j, y in enumerate((-0.68, 0.46)):
        for i in range(5):
            x = -1.28 + 0.64 * i
            if (i, j) == (2, 1):
                S.add(("m4_yer", lambda: m_torus(0.22, 0.022, 64, 10)), TRS((x, y + 0.02, 0.1)), r((255, 70, 44) if geri < 0.95 else (96, 220, 120), 0.4 + 0.6 * a))
                if geri > 0.02:
                    kapsul(S, TRS((x, y + 0.36 + 0.9 * (1 - geri), 0.1 + 1.0 * (1 - geri)), None, 0.60))
            else:
                kapsul(S, TRS((x, y + 0.36, 0.1), None, 0.60))
    return ciz(S, kc(u, e0, e1, (0, 0.15, 0), fov=fov), t)


def sh_p1(u, t): return raf(u, t, (1.2, 1.1, 7.8), (0.8, 1.0, 7.0), 0.0)
def sh_p2(u, t): return raf(u, t, (-0.9, 1.1, 7.2), (-0.5, 1.0, 6.5), sm(clamp01((t - Z["kisa"] + 0.2) / 0.9)))


def sh_iz(u, t):
    """uretimden atilmaya: uc durak, her birinde kayit isigi."""
    S = hol(4.2)
    S.add(BOX, TRS((0, -0.95, 0), s=(4.0, 0.14, 1.0)), ko.KP.CELIK_KESIT)
    f = clamp01((u + 0.1) / 2.0)
    for i, ad_ in enumerate(("ÜRETİM", "KULLANIM", "ATIM")):
        x = -1.38 + 1.38 * i
        on = f >= i / 2 - 0.05
        S.add(BOX, TRS((x, 0.72, -0.35), s=(1.22, 0.50, 0.08)), r((34, 104, 178) if on else (62, 72, 86), 0.15))
        L.yazi(S, TRS((x, 0.72, -0.30)), ad_, 0.18, L.KREM, font=XB)
        S.add(CYL, TRS((x, -0.20, -0.38), s=(0.035, 1.4, 0.035)), L.CEL)
        S.add(SPH, TRS((x, 1.10, -0.35), s=0.085), r((96, 230, 120) if on else (90, 60, 50), 1.0 if on else 0.05))
    kapsul(S, TRS((-1.38 + 2.76 * f, -0.36, 0.1), rz(0.08 * math.sin(t * 6)), 0.85))
    return ciz(S, kc(u, (0.9, 1.0, 8.8), (0.5, 0.9, 8.2), (0, 0.08, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (Z["nem"] - 0.1, sh_a2), (Z["min"] - 0.1, sh_kap), (Z["yay"] - 0.1, sh_top), (Z["ayni"] - 0.1, sh_akis), (Z["boru"] - 0.1, sh_kaynak), (Z["pet"] - 0.1, sh_petrol), (Z["peki"] - 0.1, sh_p1),
         (Z["ame"] - 0.1, ds("EN RİSKLİ KAYNAKLAR", "77.000+", "AMERİKA'DA İZLENİYOR", 1, 0.105)), (Z["ure"] - 0.1, sh_iz), (Z["kay"] - 0.1, sh_p2), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["min"] - 0.1, [("YOL YAPIMINDA", WHITE, 86, None), ("RADYOAKTİF ÖLÇÜM", AMBER, 78, Z["nem"])])
    kutu(img, t, Z["min"], Z["yay"] - 0.1, [("KAPSÜLÜN İÇİNDE", WHITE, 82, None), ("SIZMASIN DİYE KAPALI", CYAN, 70, None)])
    kutu(img, t, Z["yay"], Z["ayni"] - 0.1, [("TOPRAKTA NE KADAR", WHITE, 72, None), ("SU VAR?", CYAN, 92, None)])
    kutu(img, t, Z["ayni"], Z["pet"] - 0.1, [("BORUDAKİ AKIŞ", WHITE, 84, None), ("KAYNAKTAKİ KUSUR", AMBER, 78, Z["boru"])])
    kutu(img, t, Z["pet"], Z["peki"] - 0.1, [("PETROL VE DOĞAL GAZ", AMBER, 72, None), ("YATAK HARİTASI", WHITE, 80, Z["pet"] + 1.5)])
    kutu(img, t, Z["peki"], Z["ame"] - 0.1, [("YA KAYBOLURSA?", KIRMIZI_Y, 86, None)])
    kutu(img, t, Z["ame"], Z["kay"] - 0.1, [("77.000+ KAYNAK", AMBER, 88, Z["bin"]), ("BAŞTAN SONA İZLENİYOR", WHITE, 66, Z["ure"])])
    kutu(img, t, Z["kay"], END0, [("KAYBOLANLARIN ÇOĞU", WHITE, 72, None), ("KISA SÜREDE BULUNUYOR", YES, 64, Z["kisa"])])


K.kur("render_yol_nem_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
