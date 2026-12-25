"""Bolum 13 modelleri (Fukusima 2011): kiyida alti unite, deniz duvari ve tsunami, su basan bodrum kesiti, yalitim yogusturucusu,
buharla donen pompa, seviyesi dusen kaynar su kabi, koruma kabi + bina kesiti, tava, kiyi haritasi, kasaba, masa uzeri esyalar.
Olculer IAEA DG raporundan (duvar 5,5 m, dalga 14-15 m, tepe ~35 m); gerisi sade ve logosuz (2026-12-25)."""
import math
import numpy as np
from gercekci import *
import santral, birincil as bi, uc_cer as UC, turler as TU, acil as AC, arac, atom

E = np.eye(4)
PI = math.pi
DENIZ_Y = -10.0
SU_M = Mat(srgb((24, 58, 72)), 0.45, 0.0, pat="su", scale=0.06)
SEL_M = Mat(srgb((50, 62, 60)), 0.55, 0.0, pat="su", scale=0.10)
KOPUK = Mat(srgb((158, 166, 164)), 0.95, 0.0, pat="toprak", scale=0.5)
BET = Mat(srgb((136, 134, 126)), 0.95, 0.0, pat="beton", scale=0.10)
BETK = Mat(srgb((92, 92, 90)), 0.95, 0.0, pat="beton", scale=0.2)
PAN = Mat(srgb((138, 154, 168)), 0.8, 0.0, pat="boya", scale=0.12)
PAN2 = Mat(srgb((166, 170, 168)), 0.85, 0.0, pat="boya", scale=0.12)
KIR = Mat(srgb((70, 74, 80)), 0.8, 0.3)
TOPRAK = Mat(srgb((112, 100, 82)), 1.0, 0.0, pat="toprak", scale=0.08)
CIM = Mat(srgb((74, 88, 56)), 1.0, 0.0, pat="cim", scale=0.05)
SARI = Mat(srgb((196, 150, 44)), 0.7, 0.1, pat="boya", scale=1.0)
CELIK = UC.CELIK
KOYU = UC.KOYU
UX = (-150.0, -62.0, 26.0, 114.0, 300.0, 392.0)      # unite x'leri
UY = (0.0, 0.0, 0.0, 0.0, 3.0, 3.0)
clamp, sm = UC.clamp, UC.sm


# ================================================================= SANTRAL
def _tepe(X, Z):
    d = np.clip((-Z - 92.0) / 46.0, 0, 1)
    d = d * d * (3 - 2 * d)
    return -0.35 + 25.3 * d + np.clip((-Z - 190) / 500, 0, 1) * 60 * (0.6 + 0.4 * np.sin(X * 0.006 + 1)) + d * 1.2 * np.sin(X * 0.03) * np.sin(Z * 0.05)


def reaktor_binasi(S, x, y, hasar=False, yan=0.0):
    z = -45.0
    S.add(BOX, TRS((x, y + 15, z), s=(46, 30, 44)), BET)
    for k in (-1, 1):
        S.add(BOX, TRS((x + k * 23.1, y + 15, z), s=(0.8, 30.2, 44.4)), BETK)
    if not hasar:
        S.add(BOX, TRS((x, y + 38, z), s=(45, 16, 43)), PAN)
        S.add(BOX, TRS((x, y + 46.3, z), s=(46, 0.8, 44)), PAN2)
        for i in range(5):                                    # sade acik renk seritler
            S.add(BOX, TRS((x - 18 + i * 9, y + 38, z + 21.6), s=(3.2, 15.6, 0.3)), PAN2)
    else:                                                      # ust kat: yalniz celik iskelet
        rng = np.random.default_rng(int(x) + 700)
        for i in range(6):
            for s in (-1, 1):
                h = 16 * rng.uniform(0.55, 1.0)
                e = rng.uniform(-1.6, 1.6)
                S.add(BOX_, align((x - 22 + i * 8.8, y + 30, z + s * 21), (x - 22 + i * 8.8 + e, y + 30 + h, z + s * 21 + rng.uniform(-2, 1)), 0.45), KIR)
        for s in (-1, 1):
            for j, yy in enumerate((36, 43)):
                S.add(BOX_, align((x - 22, y + yy + rng.uniform(-1, 1), z + s * 21), (x + 22 * rng.uniform(0.3, 1), y + yy - rng.uniform(0, 3), z + s * 21), 0.4), KIR)
        for i in range(5):
            S.add(BOX_, align((x - 20 + i * 9, y + 45 - rng.uniform(0, 5), z - 20), (x - 20 + i * 9 + rng.uniform(-3, 3), y + 40 - rng.uniform(0, 8), z + 20), 0.35), KIR)
        for i in range(70):
            w = rng.uniform(1.0, 5.5)
            S.add(BOX, TRS((x + rng.uniform(-20, 20), y + 30.6 + rng.uniform(0, 2.6), z + rng.uniform(-19, 19)), ry(rng.uniform(0, 6)) @ rx(rng.uniform(-0.6, 0.6)), (w, 0.35, w * 0.6)), (BET, PAN, BETK)[i % 3])
        for i in range(34):
            w = rng.uniform(1.0, 4.0)
            S.add(BOX, TRS((x + rng.uniform(-34, 34), y + 0.5 if i % 2 else y + 20.4, z + (rng.uniform(24, 27) if i % 2 else rng.uniform(26, 60))), ry(rng.uniform(0, 6)) @ rx(rng.uniform(-0.5, 0.5)), (w, 0.4, w * 0.7)), (BET, PAN2, BETK)[i % 3])


BOX_ = ("fk_cubuk", lambda: m_cyl(8))


def baca(S, x, z=-84.0, h=112.0):
    """ince baca, kafes destekli."""
    S.add(CYL, TRS((x, h / 2, z), s=(1.7, h, 1.7)), PAN2)
    a = 9.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(BOX_, align((x + sx * a, 0, z + sz * a), (x + sx * 2, h - 16, z + sz * 2), 0.35), KIR)
    n = 7
    for i in range(n):
        y0, y1 = i * (h - 16) / n, (i + 1) * (h - 16) / n
        r0, r1 = a + (2 - a) * i / n, a + (2 - a) * (i + 1) / n
        for sz in (-1, 1):
            for s in (-1, 1):
                S.add(BOX_, align((x - s * r0, y0, z + sz * r0), (x + s * r1, y1, z + sz * r1), 0.18), KIR)
                S.add(BOX_, align((x + sz * r0, y0, z - s * r0), (x + sz * r1, y1, z + s * r1), 0.18), KIR)


def santral_kiyi(S, u, hasar=(), gece_=False, su=None, enkaz=False, tank=False, tepe_ekip=False, agac=True, isik=1.0):
    """su: (zf, h) baskin suyu on kenari ve yuksekligi (denizden m)."""
    S.add(BOX, TRS((0, DENIZ_Y - 0.55, 2300), s=(12000, 1.0, 4480)), SU_M)
    S.add(BOX, TRS((0, -5.6, -26), s=(3000, 10.4, 136)), TOPRAK)             # ust teras (y ~ -0,4)
    S.add(BOX, TRS((0, -0.35, 30), s=(3000, 0.1, 24)), UC.ASF)
    S.add(BOX, TRS((0, -8.6, 60), s=(3000, 5.0, 44)), BETK)                  # alt teras (y -6,1): deniz suyu pompalari
    S.add(BOX, TRS((346, 1.2, -36), s=(210, 3.6, 112)), TOPRAK)
    S.add(("fk_tepe", lambda: UC.m_yuzey(np.linspace(-1500, 1500, 160), np.linspace(-1300, -60, 110), _tepe)), E, CIM)
    for k, x in enumerate(UX):
        reaktor_binasi(S, x, UY[k], hasar=(k + 1) in hasar)
        S.add(BOX, TRS((x, UY[k] + 10, -2), s=(80 if k < 4 else 78, 20, 38)), PAN2)              # turbin binasi
        S.add(BOX, TRS((x, UY[k] + 20.3, -2), s=(81, 0.7, 39)), BET)
        for i in range(9):
            S.add(BOX, TRS((x - 34 + i * 8.5, UY[k] + 14.5, 17.1), s=(4.6, 2.2, 0.2)), Mat(srgb((44, 56, 66)), 0.5, 0.1, emi=((0.55 * isik, 0.42 * isik, 0.24 * isik) if gece_ and (i * 7 + k * 3) % 5 < 2 else (0, 0, 0))))
        S.add(BOX, TRS((x - 22, UY[k] + 3.2, 17.2), s=(7, 6.4, 0.3)), KIR)
        for i in range(4):                                                                       # deniz suyu pompalari
            S.add(CYL, TRS((x - 12 + i * 8, -4.4, 60), s=(1.3, 3.4, 1.3)), PAN)
            S.add(CYL, TRS((x - 12 + i * 8, -2.3, 60), s=(0.9, 1.2, 0.9)), KIR)
        S.add(BOX, TRS((x, -5.6, 72), s=(34, 1.0, 9)), BET)
    for x in (-106, 70, 346):
        baca(S, x)
    for (x0, z0, x1, z1) in ((-330, 82, -250, 250), (-250, 250, 60, 330), (470, 82, 420, 260), (420, 260, 170, 318)):    # dalgakiranlar, ustu denizden 5,5 m
        c, L = ((x0 + x1) / 2, (z0 + z1) / 2), math.hypot(x1 - x0, z1 - z0)
        S.add(BOX, TRS((c[0], -8.4, c[1]), ry(-math.atan2(z1 - z0, x1 - x0)), (L + 9, 7.8, 9)), BET)
    S.add(BOX, TRS((60, 29, -205), s=(64, 8, 26)), PAN2)                                          # tepedeki sismik yalitimli bina
    S.add(BOX, TRS((60, 33.3, -205), s=(66, 0.7, 28)), BET)
    for i in range(12):
        S.add(BOX, TRS((32 + i * 5.1, 29.6, -191.8), s=(3.2, 1.9, 0.3)), Mat(srgb((60, 72, 82)), 0.5, emi=(0.9, 0.7, 0.42) if gece_ else (0, 0, 0)))
    for i in range(12):
        S.add(BOX, TRS((32 + i * 5.1, 29.6, -218.2), s=(3.2, 1.9, 0.3)), Mat(srgb((60, 72, 82)), 0.5, emi=(0.9, 0.7, 0.42) if gece_ else (0, 0, 0)))
    if gece_:
        S.light((60, 30, -232), 46, (1.0, 0.8, 0.5), 1.3)
        S.light((60, 31, -180), 40, (1.0, 0.8, 0.5), 1.2)
    if agac:
        rng = np.random.default_rng(5)
        for i in range(620):
            x, z = rng.uniform(-560, 620), -rng.uniform(140, 520)
            if abs(x - 60) < 74 and z > -262 or (tank and -230 < x < 20 and z > -330):
                continue
            UC.agac2(S, x, float(_tepe(np.array(x), np.array(z))) - 0.3, z, rng.uniform(11, 19), int(rng.uniform() < 0.72), 1)
    if tank:
        for i in range(9):
            for j in range(5):
                x, z = -215 + i * 24, -176 - j * 27
                y = float(_tepe(np.array(x), np.array(z)))
                S.add(CYL, TRS((x, y + 5.4, z), s=(9.0, 11, 9.0)), (PAN2, PAN)[(i + j) % 3 == 0])
                S.add(CYL, TRS((x, y + 11.1, z), s=(9.2, 0.4, 9.2)), BET)
    if tepe_ekip:
        tepe_ekipman(S, u)
    if enkaz:
        rng = np.random.default_rng(9)
        for i in range(90):
            x, z = rng.uniform(-200, 160), rng.uniform(20, 42)
            w = rng.uniform(0.6, 3.4)
            S.add(BOX, TRS((x, -0.1, z), ry(rng.uniform(0, 6)) @ rz(rng.uniform(-0.3, 0.3)), (w, 0.25, w * 0.35)), (KIR, BET, UC.AHSAP)[i % 3])
        for i in range(7):
            arac.binek(S, TRS((-160 + i * 47, 0.1 + 0.3 * (i % 2), 33 + (i * 5) % 7), ry(i * 1.9) @ rz(0.25 if i % 2 else 1.6)), col=(0.30, 0.31, 0.33), lights=0.0)
    if su:
        baskin(S, u, *su)


def _dalga_f(X, Z):
    k = 7 * np.sin(X * 0.021) + 4 * np.sin(X * 0.057 + 2) + 2 * np.sin(X * 0.13 + 1)
    d = np.clip((Z - k) / 17.0, 0, 1)
    return np.where(Z < k, -0.25, (1 - (1 - d) ** 2.2) * (1 + 0.10 * np.exp(-((Z - k - 16) / 14.0) ** 2)) + 0.018 * np.sin(X * 0.09 + Z * 0.05) * d + 0.012 * np.sin(X * 0.21 - Z * 0.16) * d)


def _m_kopuk():
    """on kenarda parcali kopuk: dalga yuzeyinin hemen ustunde, gurultu altinda kalan yerde kaybolur."""
    def f(X, Z):
        import cevre
        k = 7 * np.sin(X * 0.021) + 4 * np.sin(X * 0.057 + 2) + 2 * np.sin(X * 0.13 + 1)
        g = cevre.fbm(X * 0.9, Z * 1.6, 5, oct=4, f=0.16)
        g = (g - g.mean()) / g.std()
        d = np.clip((Z - k) / 26.0, 0, 1)
        return _dalga_f(X, Z) + np.clip(0.055 * (g + 0.9 - 2.6 * d), -0.12, 0.03)
    return UC.m_yuzey(np.linspace(-460, 560, 900), np.linspace(-15, 44, 110), f)


def baskin(S, u, zf, h, taban=-1.0, gen=1.0):
    """kiyiya giren su: on kenari zf'de, ustu denizden h metre; mesh on kenardan +z'ye uzanir."""
    top = DENIZ_Y + h
    H = max(0.4, h + 1.0)
    S.add(("fk_dalga", lambda: UC.m_yuzey(np.linspace(-900, 900, 420), np.concatenate([np.linspace(-16, 44, 90), np.linspace(50, 700, 40)]), _dalga_f)), TRS((0, top - H, zf), s=(gen, H, 1.0)), SEL_M)
    S.add(("fk_kopuk", _m_kopuk), TRS((0, top - H, zf), s=(gen, H, 1.0)), KOPUK)
    rng = np.random.default_rng(3)
    for i in range(520):                                             # on kenarda ince serpinti
        x = rng.uniform(-420, 520)
        k = 7 * math.sin(x * 0.021) + 4 * math.sin(x * 0.057 + 2) + 2 * math.sin(x * 0.13 + 1)
        f = (u * rng.uniform(0.7, 1.2) + rng.uniform()) % 1.0
        S.particle((x, top - H * 0.45 + 5.0 * f * (1 - f) * 4 * rng.uniform(0.3, 1), zf + k + 4 - 6 * f), rng.uniform(0.25, 0.7), (0.80, 0.85, 0.86, 0.55 * (1 - f)))


def patlama(S, u, k, t):
    """unite k'nin ust kati: savrulan levhalar ve gri toz (t: patlamadan sonra sn)."""
    if t < 0:
        return
    x, y, z = UX[k - 1], UY[k - 1] + 36, -45.0
    rng = np.random.default_rng(12)
    for i in range(110):
        d = np.array([rng.normal(0, 1), rng.uniform(0.2, 1.7), rng.normal(0, 1)])
        v = d * rng.uniform(9, 22)
        p = np.array([x, y, z]) + v * t * (1 - 0.06 * min(t, 6)) + np.array([0, -4.9 * t * t, 0])
        if p[1] < 0.5:
            continue
        w = rng.uniform(1.2, 5.0)
        S.add(BOX, TRS(tuple(p), rx(t * rng.uniform(-3, 3) + i) @ ry(i), (w, 0.3, w * 0.7)), (PAN, PAN2, KIR)[i % 3])
    for i in range(150):
        a = rng.uniform(0, 2 * PI)
        r = rng.uniform(0.2, 1) * (16 + 34 * (1 - math.exp(-t * 0.8)))
        yy = rng.uniform(-0.1, 1.0) * (18 + 62 * (1 - math.exp(-t * 0.55)))
        al = 0.62 * min(1, t * 4) * math.exp(-t * 0.12)
        g = rng.uniform(0.50, 0.70)
        S.particle((x + math.cos(a) * r + t * 1.5, y + yy, z + math.sin(a) * r), 9 + 9 * (1 - math.exp(-t * 0.6)) + 5 * rng.uniform(), (g, g, g * 1.01, al), kind=1, seed=i * 0.71, rot=i + t * 0.05)


def tepe_ekipman(S, u, x0=60.0, z0=-168.0):
    y = 24.9
    S.add(BOX, TRS((x0, y + 0.1, z0), s=(96, 0.5, 34)), UC.ASF)
    import guvenlik as GV
    for i in range(5):
        GV.seyyar_pompa(S, TRS((x0 - 30 + i * 7, y + 0.35, z0 + 8), ry(0.2), 1.5), u)
        dizel_romork(S, TRS((x0 - 32 + i * 13, y + 0.35, z0 - 4)))
    GV.itfaiye(S, TRS((x0 + 26, y + 0.35, z0 + 8)), u, 0.0)
    for (dx, dz, r) in ((8, 11, 1.2), (12, 10, -1.6), (-14, 2.5, 0.3)):
        santral.human(S, TRS((x0 + dx, y + 0.35, z0 + dz), ry(r)), col=srgb((60, 90, 140)))


def dizel_romork(S, T):
    """tasinabilir jenerator: konteyner govde, izgara, egzoz, teker."""
    S.add(("fk_kont", lambda: santral.m_chamfer_box(8.0, 3.0, 2.6, 0.08)), T @ TRS((0, 2.3, 0)), Mat(srgb((66, 104, 124)), 0.75, 0.1, pat="boya", scale=1.0))
    for i in range(10):
        S.add(BOX, T @ TRS((-3.4 + i * 0.3, 2.4, 1.32), s=(0.12, 1.8, 0.05)), KOYU)
    S.add(BOX, T @ TRS((2.2, 2.3, 1.32), s=(1.8, 2.0, 0.05)), PAN2)
    for i in range(3):
        S.add(CYL, T @ TRS((-2.4 + i * 2.4, 0.5, 1.0), rx(PI / 2), (0.5, 0.35, 0.5)), UC.SIYAH)
    S.add(CYL_LO, T @ TRS((-3.2, 4.3, -0.6), s=(0.12, 1.2, 0.12)), KIR)


# ================================================================= DUVAR YAKIN
def duvar(S, u, h, zf, damla=1.0):
    """deniz duvari yakindan: duvar x boyunca, disi +z. h: denizden su yuksekligi (duvar disinda)."""
    S.add(BOX, TRS((0, -2.4 + 2.75, 0), s=(260, 10.3, 5.0)), BET)            # ust y = 5,5
    S.add(BOX, TRS((0, 5.7, 1.9), s=(260, 0.5, 1.1)), BETK)
    for i in range(27):
        S.add(BOX, TRS((-130 + i * 10, 0.4, 2.55), s=(0.12, 10.2, 0.06)), BETK)
    rng = np.random.default_rng(4)
    for i in range(150):                                                     # dort ayakli dalga kirici bloklar
        x, z = -125 + (i % 50) * 5.0 + rng.uniform(-1, 1), 5.4 + (i // 50) * 3.0
        T = TRS((x, 1.2 - (i // 50) * 1.4, z), ry(rng.uniform(0, 6)) @ rx(rng.uniform(0, 6)))
        for d in ((0, 1, 0), (0.94, -0.33, 0), (-0.47, -0.33, 0.82), (-0.47, -0.33, -0.82)):
            S.add(CYL_LO, T @ align((0, 0, 0), tuple(2.0 * np.array(d)), 0.55), BET)
    S.add(BOX, TRS((0, -0.55, -300), s=(3000, 1.0, 595)), SU_M)              # ic havza (sakin)
    S.add(BOX, TRS((0, -0.55, 1000), s=(3000, 1.0, 1995)), SU_M)
    if 0.1 < h <= 5.6:                                                       # duvarda duran dalga
        S.add(("fk_dalga", lambda: UC.m_yuzey(np.linspace(-900, 900, 420), np.concatenate([np.linspace(-16, 44, 90), np.linspace(50, 700, 40)]), _dalga_f)), TRS((0, -0.6, zf), s=(0.5, h + 0.6, 0.45)), SEL_M)
    if h > 5.6:                                                               # duvari asan su: disarida h, iceride yayilan sel
        S.add(("fk_tasma", lambda: UC.m_yuzey(np.linspace(-140, 140, 360), np.concatenate([np.linspace(-46, 30, 230), np.linspace(34, 700, 40)]), _tasma_f)), TRS((0, 0, 0), s=(1, h / 9.0, 1)), SEL_M)
        S.add(("fk_tkopuk", lambda: UC.m_yuzey(np.linspace(-90, 90, 1100), np.linspace(-46, 6, 340), _tkopuk_f)), TRS((0, 0, 0), s=(1, h / 9.0, 1)), KOPUK)
    n = 420 if h <= 5.6 else 1500
    for i in range(n):
        x = rng.uniform(-60, 60)
        f = (u * rng.uniform(0.7, 1.2) + rng.uniform()) % 1.0
        if h <= 5.6:
            S.particle((x, max(h, 1) * 0.8 + 2.6 * f * (1 - f) * 4 * rng.uniform(0.2, 1) * damla, max(zf, 2.8) + 2.5 - 4 * f), rng.uniform(0.05, 0.14), (0.82, 0.87, 0.88, 0.6 * (1 - f)))
        else:
            z = 1.0 - 17 * f
            S.particle((x, float(_tasma_f(np.array(x), np.array(z))) * h / 9.0 + 0.2 + 1.5 * f * (1 - f) * 4 * rng.uniform(0, 1), z), rng.uniform(0.05, 0.16), (0.82, 0.87, 0.88, 0.55 * (1 - f)))


def _tasma_f(X, Z):
    k = 1.6 * np.sin(X * 0.17) + 1.0 * np.sin(X * 0.43 + 1) + 0.6 * np.sin(X * 0.9 + 2)
    dis = 9.0 + 0.35 * np.sin(X * 0.11 + Z * 0.08) + 0.2 * np.sin(X * 0.3 - Z * 0.2)
    d = np.clip((Z + 15 + k) / 19.0, 0, 1)
    ic = 1.5 + 0.35 * np.sin(X * 0.4 + 1) * np.sin(Z * 0.5) + 0.8 * np.exp(-((Z + 17 + k) / 3.0) ** 2)
    on = np.clip((Z + 42 + 2.2 * k) / 5.0, 0, 1)
    return (ic + (dis - ic) * d ** 1.7) * on - 0.6 * (1 - on)


def _tkopuk_f(X, Z):
    import cevre
    k = 1.6 * np.sin(X * 0.17) + 1.0 * np.sin(X * 0.43 + 1) + 0.6 * np.sin(X * 0.9 + 2)
    g = cevre.fbm(X * 3.0, Z * 4.2, 9, oct=5, f=0.42)
    g = (g - g.mean()) / g.std()
    y = 1.5 * np.exp(-((Z + 17 + k) / 6.5) ** 2) + 0.9 * np.exp(-((Z + 39 + 2.2 * k) / 4.0) ** 2) - 0.9
    return _tasma_f(X, Z) + np.clip(0.22 * (g + 1.4 * y - 0.35), -0.6, 0.07)


# ================================================================= BODRUM KESITI
def bodrum(S, u, su=0.0, calisir=1.0, akin=0.0):
    """turbin binasi kesiti: zemin kat y=0, bodrum y=-9. su: bodrumdaki su yuksekligi (m)."""
    AC.dizel(S, TRS((-5.5, -9, 0)), u, calisir)
    for x0, x1, y in ((-20, 9.0, -0.4), (14.0, 24, -0.4)):
        S.add(BOX, TRS(((x0 + x1) / 2, y, -1), s=(x1 - x0, 0.8, 12)), BET)
    S.add(BOX, TRS((2, -9.4, -1), s=(44, 0.8, 12)), BET)
    S.add(BOX, TRS((2, -0.5, -7.2), s=(44, 18.0, 0.6)), Mat(srgb((116, 118, 116)), 0.95, 0.0, pat="beton", scale=0.25))
    for x, h, y in ((-20.3, 18.0, -0.5), (24.3, 9.0, -5.0)):
        S.add(BOX, TRS((x, y, -1), s=(0.8, h, 12)), BET)
    S.add(BOX, TRS((24.3, 6.8, -1), s=(0.8, 3.6, 12)), BET)                  # kapi ustu
    S.add(BOX, TRS((2, 8.9, -1), s=(45.4, 0.8, 12)), BET)
    for i in range(9):                                                        # merdiven
        S.add(BOX, TRS((13.6 - i * 0.55, -0.8 - i * 0.95, -4.6), s=(0.6, 0.18, 2.6)), KIR)
    for i in range(6):                                                        # elektrik panolari
        T = TRS((13.6 + i * 1.62, -7.5, -4.2))
        S.add(BOX, T, PAN2) if False else S.add(BOX, T @ TRS((0, 0, 0), s=(1.5, 3.0, 1.2)), PAN2)
        for j in range(3):
            on = calisir > 0.5 and su < 1.2
            S.add(SPH_LO, T @ TRS((-0.4 + j * 0.4, 1.0, 0.63), s=0.09), Mat((0.1, 0.1, 0.1), 0.5, emi=(0.15, 1.5, 0.35) if on else (0.05, 0.02, 0.02)))
        S.add(BOX, T @ TRS((0, -0.1, 0.62), s=(1.1, 1.2, 0.04)), KIR)
    S.add(CYL, TRS((8, -1.6, -6.2), rz(PI / 2), (0.16, 30, 0.16)), KIR)       # kablo borusu
    for x in (-14, -2, 6, 17):
        S.add(BOX, TRS((x, 8.3, 0), s=(2.2, 0.12, 0.5)), Mat((0.5, 0.5, 0.5), 0.5, emi=tuple(1.3 * calisir * c for c in (1, 1, 0.95))))
        S.light((x, 7.6, 1), 13, (0.95, 0.97, 1.0), 0.75 * calisir + 0.18)
        S.light((x, -2.0, 1.5), 11, (1.0, 0.95, 0.85), 0.75 * calisir + 0.18)
    if su > 0.02:
        S.add(BOX, TRS((2, -9 + su / 2, -1), s=(43.6, su, 11.8)), Mat(srgb((60, 92, 96)), 0.6, 0.0, alpha=0.52))
    if akin > 0:                                                              # kapidan giren ve bosluktan dokulen su
        S.add(BOX, TRS((19.2, 0.1 + 0.55 * akin, -1), s=(10.4, 1.1 * akin, 11.7)), Mat(srgb((70, 98, 100)), 0.6, 0.0, alpha=0.55))
        rng = np.random.default_rng(6)
        for i in range(int(1700 * akin)):
            f = (u * rng.uniform(0.7, 1.0) + rng.uniform()) % 1.0
            y1 = -9 + su
            S.particle((13.9 - 2.6 * f * rng.uniform(0.5, 1), 0.7 + (y1 - 0.7) * f * f, 1.0 + rng.uniform(-3, 4.1)), rng.uniform(0.04, 0.13), (0.72, 0.82, 0.84, 0.5), kind=0)
        for i in range(110):
            f = (u * rng.uniform(0.5, 0.9) + rng.uniform()) % 1.0
            S.particle((12.6 + rng.normal(0, 1.0), -9 + su + 1.2 * f, 5.0 * rng.uniform(0, 1)), 0.12 + 0.25 * f, (0.80, 0.87, 0.88, 0.4 * (1 - f)), kind=0)


# ================================================================= KAYNAR SU KABI (seviye, isi)
Y0, Y1 = 5.45, 9.75                                                           # yakitin alt/ust kotu (bwr_kap)


def kap(S, T, u, sev=12.2, isi=0.0, kaynama=0.6, cubuk=1.0, erime=0.0):
    """TU.bwr_kap + degisken su seviyesi; suyun ustunde kalan yakit isindikca kizarir."""
    n0 = len(S.items)
    TU.bwr_kap(S, T, u, cubuk=cubuk, kaynama=0.0, akis=0.0, boru=False)
    kal = []
    for it in S.items[n0:]:
        k = str(it[0])
        if k.endswith("bwr_su") or k.endswith("bwr_kor"):
            continue
        kal.append(it)
    S.items[n0:] = kal
    k = max(0.02, (sev - 1.6) / 10.6)
    S.add(("fk_bwrsu", lambda: bi.m_kabuk([(2.78, 0.0), (2.8, 10.6)], 2.76, PI, 2 * PI, 48)), T @ TRS((0, 1.6, 0), s=(1, k, 1)), TU.SU)
    rng = np.random.default_rng(8)
    for i in range(14):                                                       # on yuzdeki demetler: kizarma yukaridan asagiya
        x = -1.95 + i * 0.30
        for j in range(12):
            y = Y0 + (j + 0.5) * (Y1 - Y0) / 12
            a = clamp((y - sev) / 1.2 + 0.25) if sev < Y1 + 0.3 else 0.0
            g = isi * a
            c = (0.04 + 0.78 * g, 0.012 + 0.15 * g * g, 0.004 + 0.012 * g)
            d = erime * sm((y - 7.2) / 2.0) * rng.uniform(0.4, 1.0)
            if d > 0.75:
                continue
            S.add(BOX, T @ TRS((x + 0.10 * d * rng.uniform(-1, 1), y - 0.5 * d, 0.15), rz(0.5 * d * rng.uniform(-1, 1)), (0.19, 0.345, 0.02)), Mat(srgb((92, 84, 74)), 0.8, 0.1, emi=tuple(q if g > 0.01 else 0 for q in c)))
    if erime > 0:
        for i in range(34):
            r = rng.uniform(0.10, 0.26) * erime
            S.add(SPH_LO, T @ TRS((rng.uniform(-1.6, 1.6), 5.2 - 3.4 * erime * rng.uniform(0.2, 1), 0.12), s=(r * 1.4, r, r)), Mat(srgb((70, 50, 40)), 0.9, 0.0, emi=(0.85 * isi, 0.22 * isi, 0.03)))
    if isi > 0.05:
        S.light(tuple((T @ np.array([0, 8.4, 2.2, 1]))[:3]), 6.0, (1.0, 0.42, 0.14), 1.3 * isi)
    for i in range(int(170 * kaynama)):                                       # kabarcik ve buhar, kesit onunde
        f = (u * rng.uniform(0.10, 0.18) + rng.uniform()) % 1.0
        yb = min(5.0, sev - 0.5)
        p = (T @ np.array([rng.uniform(-2, 2), yb + (sev - yb) * f, 0.24, 1.0]))[:3]
        S.particle(tuple(p), 0.03 + 0.05 * f, (0.86, 0.94, 1.0, 0.5 * math.sin(PI * f)))


# ================================================================= YALITIM YOGUSTURUCUSU
_IC1 = [(2.6, 17.4, -0.3), (5.4, 17.4, -0.3), (5.4, 27.0, -0.3), (8.6, 27.0, -0.3)]
_IC2 = [(8.6, 27.0, -0.3), (17.6, 27.0, -0.3), (17.6, 24.8, -0.3), (8.6, 24.8, -0.3), (8.6, 22.9, -0.3), (17.6, 22.9, -0.3), (20.8, 22.9, -0.3)]
_IC3 = [(20.8, 22.9, -0.3), (20.8, 3.0, -0.3), (2.6, 3.0, -0.3)]
TUR = Mat(srgb((176, 112, 60)), 0.65, 0.3, pat="fircali", scale=1.0)
MAVB = Mat(srgb((70, 112, 146)), 0.65, 0.3, pat="fircali", scale=1.0)


def yogusturucu(S, u, akis=1.0, vana=1.0, sev=12.2, isi=0.0, erime=0.0, faz=None):
    """solda kap, sag ustte su tanki (kesit). vana 1 acik, 0 kapali."""
    import turbin as TB
    kap(S, E, u, sev=sev, isi=isi, kaynama=0.5, erime=erime)
    for key, P, m in (("a", _IC1, TUR), ("b", _IC2, TUR), ("c", _IC3, MAVB)):
        S.add(("fk_ic" + key, lambda P=P: m_tube(np.array(bi.yumusak_yol([np.array(p, float) for p in P], 0.7)), 0.30, 20)), E, m)
    S.add(("fk_tank", lambda: bi.m_kabuk([(3.4, -6.2), (3.4, 6.2)], 0.14, PI, 2 * PI, 64)), TRS((13.4, 24.6, -0.6)) @ TRS((0, 0, 0), rz(PI / 2)), CELIK)
    for s in (-1, 1):
        S.add(("fk_tkap", lambda: m_cyl(48)), TRS((13.4 + s * 6.25, 24.6, -2.3), rz(PI / 2), (3.4, 0.12, 1.7)), CELIK)
    S.add(BOX, TRS((13.4, 23.9, -1.3), s=(12.2, 5.0, 1.3)), Mat(srgb((52, 132, 186)), 0.5, 0.0, alpha=0.34))
    for x in (9.4, 17.4):
        S.add(BOX, TRS((x, 9.4, -2.6), s=(0.7, 24.5, 0.7)), KIR)
    S.add(BOX, TRS((13.4, 21.0, -2.6), s=(12.5, 0.6, 2.4)), KIR)
    V = TRS((20.8, 11.0, -0.3), rz(PI / 2))
    bi.vana(S, V, 2.6)
    on = vana > 0.5
    S.add(SPH, TRS((20.8, 13.6, 0.5), s=0.42), Mat((0.1, 0.1, 0.1), 0.5, emi=(0.10, 1.5, 0.35) if on else (1.5, 0.16, 0.06)))
    fz = u if faz is None else faz
    if akis > 0:
        for P, c, n, hz in ((_IC1, (1.0, 0.72, 0.42), 14, 0.085), (_IC2, (0.85, 0.75, 0.70), 22, 0.05), (_IC3, (0.40, 0.72, 1.0), 26, 0.045)):
            for j in range(n):
                q = TB.yol_noktasi(np.array(P, float), (fz * hz + j / n) % 1.0)
                S.particle((q[0], q[1], 0.12), 0.24, (*c, 0.85 * akis), add=True)
        rng = np.random.default_rng(2)
        for i in range(int(60 * akis)):
            f = (u * rng.uniform(0.10, 0.2) + rng.uniform()) % 1.0
            S.particle((13.4 + rng.uniform(-4, 4), 22.4 + 4.0 * f, -0.4), 0.06 + 0.05 * f, (0.86, 0.94, 1.0, 0.5 * math.sin(PI * f)))


# ================================================================= BUHARLA DONEN POMPA
def _m_cark():
    P = [m_cyl(48) * 1.0]
    out = []
    from turler import cok
    out.append(cok(m_cyl(48), [TRS((0, 0, 0), s=(0.95, 0.30, 0.95))]))
    out.append(cok(m_box(), [TRS((0, 0, 0), ry(2 * PI * k / 40)) @ TRS((1.22, 0, 0), rx(0.6), (0.56, 0.34, 0.035)) for k in range(40)]))
    return np.concatenate(out)


def buhar_pompa(S, u, hiz=1.0, faz=None):
    """solda acik govdeli kucuk turbin, ortada mil, sagda pompa."""
    a = (u if faz is None else faz) * 7.0
    S.add(BOX, TRS((0.6, 0.2, 0), s=(9.8, 0.4, 3.0)), TU.BETON)
    X = rz(PI / 2)
    S.add(("fk_govde", lambda: bi.m_kabuk([(1.95, -0.85), (1.95, 0.85)], 0.16, 0.92 * PI, 2.08 * PI, 64)), TRS((-2.4, 2.2, 0), X), Mat(srgb((74, 110, 92)), 0.7, 0.2, pat="boya", scale=1.0))
    for dx in (-0.34, 0.34):
        S.add(("fk_cark", _m_cark), TRS((-2.4 + dx, 2.2, 0), rx(a) @ X), CELIK)
    S.add(CYL, TRS((0.4, 2.2, 0), X, (0.15, 7.2, 0.15)), CELIK)
    for k in range(3):
        S.add(BOX, TRS((-0.7 + 0.02, 2.2, 0), rx(a + k * PI / 3), (0.16, 0.78, 0.10)), SARI)
    for x in (-1.2, 1.2):
        S.add(BOX, TRS((x, 1.2, 0), s=(0.5, 1.7, 0.9)), KIR)
        S.add(CYL, TRS((x, 2.2, 0), X, (0.36, 0.5, 0.36)), KIR)
    S.add(CYL, TRS((3.0, 2.2, 0), X, (1.35, 1.1, 1.35)), Mat(srgb((66, 104, 140)), 0.7, 0.2, pat="boya", scale=1.0))
    S.add(("fk_flans", lambda: m_torus(1.38, 0.10, 56, 10)), TRS((3.56, 2.2, 0), X), KIR)
    S.add(BOX, TRS((3.0, 0.7, 0), s=(1.2, 0.8, 1.6)), KIR)
    for key, P, m in (("bg", [(-7.5, 6.4, 0.0), (-2.4, 6.4, 0.0), (-2.4, 3.9, 0.0)], TUR), ("bc", [(-2.4, 0.9, -1.4), (-2.4, 0.9, -3.4), (-7.5, 0.9, -3.4)], TUR), ("sg", [(9, 2.2, 0), (4.0, 2.2, 0)], MAVB), ("sc", [(3.0, 3.4, 0), (3.0, 6.4, 0), (9, 6.4, 0)], MAVB)):
        S.add(("fk_bp" + key, lambda P=P: m_tube(np.array(bi.yumusak_yol([np.array(p, float) for p in P], 0.6)), 0.34, 22)), E, m)
    import turbin as TB
    fz = u if faz is None else faz
    if hiz > 0:
        for P, c in (([(-7.5, 6.4, 0.5), (-2.4, 6.4, 0.5), (-2.4, 4.0, 0.5)], (1.0, 0.72, 0.42)), ([(9, 2.2, 0.5), (4.2, 2.2, 0.5)], (0.40, 0.72, 1.0)), ([(3.0, 3.6, 0.5), (3.0, 6.4, 0.5), (9, 6.4, 0.5)], (0.40, 0.72, 1.0))):
            for j in range(10):
                q = TB.yol_noktasi(np.array(P, float), (fz * 0.16 + j / 10) % 1.0)
                S.particle((q[0], q[1], 0.42), 0.16, (*c, 0.85 * hiz), add=True)


# ================================================================= TAVA
DOKUM = Mat(srgb((44, 44, 47)), 0.72, 0.3, pat="toprak", scale=14.0)


def alev(S, T, u, k):
    """tavanin altinda kucuk mavi alevler."""
    if k <= 0.01:
        return
    M = Mat((0.05, 0.10, 0.3), 0.6, emi=(0.16 * k, 0.45 * k, 1.7 * k), alpha=0.85)
    for i in range(26):
        a = 2 * PI * i / 26
        h = (0.020 + 0.004 * math.sin(u * 17 + i * 2.3)) * k
        S.add(("fk_alev", lambda: m_lathe([(0.0, 0.0), (1.0, 0.12), (0.72, 0.5), (0.0, 1.0)], 12)), T @ TRS((0.088 * math.cos(a), 0.016, 0.088 * math.sin(a)), s=(0.0065, h, 0.0065)), M)
    S.light(tuple((T @ np.array([0, 0.03, 0.12, 1]))[:3]), 0.4, (0.35, 0.55, 1.0), 0.35 * k)


def tava(S, T, u, cizir=1.0):
    S.add(("fk_tava", lambda: m_lathe([(0.0, 0.0), (0.118, 0.0), (0.125, 0.006), (0.146, 0.046), (0.150, 0.048), (0.152, 0.045), (0.133, 0.0), (0.128, -0.006), (0.0, -0.006)], 72)), T, DOKUM)
    S.add(("fk_sap", lambda: UC.m_govde([(0.0, 0.036, 0.145), (0.0, 0.046, 0.19), (0.0, 0.056, 0.27), (0.0, 0.060, 0.33)], [(0.026, 0.007), (0.013, 0.007), (0.014, 0.008), (0.016, 0.008)])), T, DOKUM)
    S.add(CYL, T @ TRS((0, 0.006, 0), s=(0.124, 0.006, 0.124)), Mat(srgb((168, 122, 40)), 0.35, 0.0, alpha=0.62))
    PAT = Mat(srgb((206, 160, 74)), 0.8, 0.0, pat="toprak", scale=16.0)
    rng = np.random.default_rng(3)
    yer = []
    for i in range(16):
        a, r = rng.uniform(0, 6.28), 0.092 * math.sqrt(rng.uniform())
        yer.append((math.cos(a) * r, math.sin(a) * r))
        ti = 0.0012 * cizir * math.sin(u * 23 + i * 2.1)
        S.add(BOX, T @ TRS((yer[-1][0], 0.013 + 0.004 * (i % 3) + ti, yer[-1][1]), ry(rng.uniform(0, 6)), (0.052, 0.0095, 0.0095)), PAT)
    for i in range(int(150 * cizir)):
        w = rng.uniform(0.9, 2.0)
        f = (u * w + rng.uniform()) % 1.0
        a, r = rng.uniform(0, 6.28), 0.116 * math.sqrt(rng.uniform())
        S.particle(tuple((T @ np.array([math.cos(a) * r, 0.0105, math.sin(a) * r, 1]))[:3]), 0.0012 + 0.0026 * f, (1.0, 0.90, 0.66, 0.65 * (1 - f)), kind=2)
        if i % 6 == 0:
            S.particle(tuple((T @ np.array([math.cos(a) * r * 1.1, 0.012 + 0.05 * f * (1 - f) * 4 * rng.uniform(0.2, 0.9), math.sin(a) * r * 1.1, 1]))[:3]), 0.0011, (1.0, 0.86, 0.55, 0.8 * (1 - f)))


# ================================================================= KORUMA KABI + BINA KESITI (yaklasik oran)
_KK0 = [(0.0, 4.0), (6.4, 4.6), (9.4, 8.0), (10.3, 12.5), (9.6, 16.8), (7.0, 20.4), (5.3, 22.6), (5.2, 33.0), (4.4, 35.2), (0.0, 36.6)]


def _yumusak(P, n=60):
    P = np.array(P, float)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    q = np.linspace(0, t[-1], n)
    A = np.stack([np.interp(q, t, P[:, i]) for i in (0, 1)], 1)
    for _ in range(10):
        A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4
    return [tuple(p) for p in A]


_KK = _yumusak(_KK0)


def bina_kesit(S, u, h2=0.0, azot=0.0, basinc=0.0, hasar=False, kor=0.0, hiz=1.0):
    BT = Mat(srgb((132, 130, 124)), 0.95, 0.0, pat="beton", scale=0.15)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 21.5, 17.5, -6), s=(1.6, 35, 26)), BT)
        S.add(BOX, TRS((s * 15.4, 36.0, -6), s=(13.8, 1.0, 26)), BT)
        S.add(BOX, TRS((s * 15.8, 22.0, -6), s=(9.8, 0.8, 26)), BT)
        S.add(BOX, TRS((s * 17.0, 11.0, -6), s=(8.0, 0.8, 26)), BT)
        if not hasar:
            S.add(BOX, TRS((s * 21.9, 43.2, -6), s=(0.5, 14.0, 26)), PAN)
        for z in (-18, -6, 5.5):
            S.add(BOX, TRS((s * 21.2, 43, z), s=(0.7, 14, 0.7)), KIR)
    S.add(BOX, TRS((0, 0, -6), s=(44.6, 1.6, 26)), BT)
    S.add(BOX, TRS((0, 17.5, -18.8), s=(43, 35, 0.8)), Mat(srgb((78, 80, 84)), 0.95, 0.0, pat="beton", scale=0.15))
    if not hasar:
        S.add(BOX, TRS((0, 50.4, -6), s=(44.6, 0.8, 26)), PAN2)
        S.add(BOX, TRS((0, 43.2, -18.8), s=(43, 14, 0.4)), PAN)
    S.add(BOX, TRS((0, 47.5, -4), s=(42, 1.4, 1.2)), SARI)                    # vinc kirisi
    S.add(("fk_kk", lambda: bi.m_kabuk(_KK[1:], 0.45, PI, 2 * PI, 80)), TRS((0, 0, -0.4)), CELIK)
    S.add(("fk_biyo", lambda: bi.m_kabuk(_yumusak([(7.6, 5.0), (11.6, 9.0), (11.6, 17.0), (7.0, 23.4), (6.8, 35.4)], 40), 1.6, PI, 2 * PI, 64)), TRS((0, 0, -1.4)), BT)
    kap(S, TRS((0, 11.4, 0), s=0.98), u, sev=5.8, isi=0.75 * kor, kaynama=0.3)
    for s in (-1, 1):                                                         # halka havuz kesiti
        S.add(("fk_halka", lambda: bi.m_kabuk([(3.6, -1.6), (3.6, 1.6)], 0.2, 0, 2 * PI, 48)), TRS((s * 15.6, 5.2, 2.2), rx(PI / 2)), CELIK)
        S.add(BOX, TRS((s * 15.6, 3.6, 1.6), s=(5.4, 2.4, 2.0)), Mat(srgb((52, 132, 186)), 0.6, alpha=0.5))
        S.add(BOX_, align((s * 9.4, 8.6, 1.4), (s * 13.0, 6.4, 1.6), 0.9), CELIK)
    rng = np.random.default_rng(14)
    if azot > 0:
        for i in range(int(130 * azot)):
            y = rng.uniform(7, 33)
            r = np.interp(y, [q[1] for q in _KK], [q[0] for q in _KK]) - 0.9
            x = rng.uniform(-1, 1) * r
            if abs(x) < 3.3 and 11 < y < 31:
                x = math.copysign(3.4 + 0.5 * rng.uniform(), x) if r > 4.2 else 0
                if r <= 4.2:
                    continue
            S.particle((x + 0.3 * math.sin(u + i), y + 0.3 * math.cos(u * 0.8 + 2 * i), 0.6), 0.24, (0.42, 0.62, 1.0, 0.75 * azot), kind=2)
    if h2 > 0:
        for i in range(int(340)):
            q = rng.uniform()
            f = clamp((h2 * 1.45 - q * 0.45) * (1.0 if i % 1 == 0 else 1))
            if f <= 0:
                continue
            s = -1 if i % 2 else 1
            sp = [np.array(p, float) for p in ((s * 2.2, 27, 1.2), (s * 3.6, 34.5, 1.2), (s * rng.uniform(4, 6), 37.5, 1.3), (s * rng.uniform(1, 19.5), rng.uniform(41, 49.4), rng.uniform(1.0, 5.0)))]
            w = f * 3
            k = min(2, int(w))
            p = sp[k] * (1 - (w - k)) + sp[k + 1] * (w - k)
            p = p + 0.35 * np.array([math.sin(u * 1.1 + i), math.cos(u * 0.9 + 2 * i), 0])
            S.particle(tuple(p), 0.30, (1.0, 0.74, 0.30, 0.85), add=False, kind=2)


def iki_bina(S, u, k=1.0):
    """3. ve 4. unite: ortak havalandirma borusu; amber noktalar 3'ten 4'e gecer."""
    BT = Mat(srgb((132, 130, 124)), 0.95, 0.0, pat="beton", scale=0.15)
    for x in (-19.0, 19.0):
        for s in (-1, 1):
            S.add(BOX, TRS((x + s * 14.4, 12, -4), s=(1.0, 24, 16)), BT)
        for y in (0, 8, 16, 24):
            S.add(BOX, TRS((x, y, -4), s=(29.6, 0.8, 16)), BT if y < 24 else PAN2)
        S.add(BOX, TRS((x, 12, -11.8), s=(28, 24, 0.5)), Mat(srgb((92, 96, 102)), 0.95, 0.0, pat="beton", scale=0.2))
    kap(S, TRS((-19, 1.4, 0), s=0.62), u, sev=5.6, isi=0.6, kaynama=0.2)
    S.add(BOX, TRS((19, 11.0, -3), s=(11, 5.6, 8)), Mat(srgb((52, 132, 186)), 0.5, 0.0, alpha=0.5))        # dolu yakit havuzu
    for i in range(8):
        S.add(BOX, TRS((14.7 + i * 1.2, 9.8, -1), s=(0.6, 2.6, 0.6)), CELIK)
    P = [(-10, 14.0, 3.2), (-1.5, 14.0, 3.2), (-1.5, 20.2, 3.2), (1.5, 20.2, 3.2), (1.5, 14.0, 3.2), (9, 14.0, 3.2), (9, 19.0, 3.2)]
    S.add(("fk_ortak", lambda: m_tube(np.array(bi.yumusak_yol([np.array(p, float) for p in P[:4]] + [np.array(p, float) for p in P[4:]], 0.8)), 0.62, 22)), E, CELIK)
    S.add(CYL, TRS((0, 32, 1.5), s=(0.9, 24, 0.9)), PAN2)
    import turbin as TB
    A = np.array(P, float)
    rng = np.random.default_rng(3)
    for j in range(46):
        f = u * 0.055 + j / 46
        q = TB.yol_noktasi(A, f % 1.0)
        if j / 46 > 1.2 * k:
            continue
        S.particle((q[0], q[1], 4.1), 0.26, (1.0, 0.72, 0.26, 0.95), kind=2)
    for i in range(int(110)):
        for x0, a in ((-19, 1.0), (19, clamp(k * 1.5 - 0.5))):
            if rng.uniform() > a:
                continue
            S.particle((x0 + rng.uniform(-12.5, 12.5) + 0.3 * math.sin(u + i), rng.uniform(18.5, 23.0) + 0.2 * math.cos(u + i), rng.uniform(1, 4.2)), 0.24, (1.0, 0.72, 0.26, 0.8), kind=2)


# ================================================================= HARITA (1 birim = 100 m)
def _kiyi(z):
    return 6 * np.sin(z * 0.021) + 9 * np.sin(z * 0.0075 + 0.6) - 9 * math.sin(0.6)


def _har(X, Z):
    import cevre
    X, Z = np.asarray(X, float), np.asarray(Z, float)
    d = np.clip((_kiyi(Z) - X) / 5.0, 0, 1)
    w = np.clip((-X - 55) / 190, 0, 1)
    X1, Z1 = np.atleast_1d(X), np.atleast_1d(Z)
    n = cevre.fbm(X1 * 1.0, Z1 * 1.0, 17, oct=5, f=0.016)
    m = cevre.fbm(X1 * 1.0, Z1 * 1.0, 23, oct=3, f=0.05)
    n = (np.abs(n - 0.5) * 2 if n.min() >= 0 else np.abs(n)).reshape(X.shape)
    m = m.reshape(X.shape)
    return -1.2 + d * (2.3 + 0.8 * m) + d * w * w * (8 + 46 * (1 - n) ** 2.0 + 5 * m)


def harita(S, u, halka=(), a=1.0):
    """halka: [(yaricap_km, alfa)]"""
    S.add(("fk_har", lambda: UC.m_yuzey(np.linspace(-520, 60, 260), np.linspace(-420, 420, 300), _har)), E, Mat(srgb((86, 104, 66)), 1.0, 0.0, pat="cim", scale=0.10))
    S.add(BOX, TRS((900, -0.5, 0), s=(3000, 0.6, 3400)), Mat(srgb((30, 74, 96)), 0.5, 0.0, pat="su", scale=0.05))
    rng = np.random.default_rng(8)
    KM = [Mat(srgb(c), 0.9) for c in ((156, 152, 144), (142, 122, 110), (126, 134, 142))]
    for (cx, cz, n, r) in ((-16, 34, 60, 9), (-26, -52, 70, 11), (-30, 118, 90, 13), (-34, -170, 110, 15), (-70, 60, 40, 12), (-120, -60, 40, 13), (-60, -110, 30, 10)):
        for i in range(n):
            x, z = cx + rng.normal(0, r * 0.5), cz + rng.normal(0, r * 0.6)
            y = float(_har(np.array(x), np.array(z)))
            if y > 0.2:
                w = rng.uniform(0.5, 1.4)
                S.add(BOX, TRS((x, y + 0.3, z), ry(rng.uniform(0, 1.5)), (w, rng.uniform(0.5, 1.2), w * 0.8)), KM[i % 3])
    yol = [(-22 + 8 * math.sin(z * 0.012), z) for z in range(-400, 401, 10)]
    P = np.array([(x, float(_har(np.array(x), np.array(z))) + 0.35, z) for x, z in yol])
    S.add(("fk_haryol", lambda: m_tube(P, 0.45, 6)), E, Mat(srgb((190, 180, 150)), 0.9))
    for i in range(6):
        S.add(BOX, TRS((-3.4, 1.9, -5.5 + i * (1.8 if i < 4 else 2.2)), s=(1.7, 2.6, 1.3)), PAN2)
    for (r, al) in halka:
        if al > 0.01:
            R = r * 10.0
            n = 220
            H = []
            for i in range(n + 1):
                t = 2 * PI * i / n
                x, z = R * math.cos(t), R * math.sin(t)
                H.append((x, max(0.2, float(_har(np.array(x), np.array(z)))) + 1.2, z))
            Y = np.array([q[1] for q in H])
            for _ in range(6):
                Y = np.maximum(Y, (np.roll(Y, 1) + np.roll(Y, -1)) / 2)
            H = [(q[0], y, q[2]) for q, y in zip(H, Y)]
            S.add(("fk_halk%g" % r, lambda H=H, r=r: m_tube(np.array(H), 0.35 + 0.045 * r, 8)), E, Mat(srgb((220, 140, 40)), 0.7, emi=(0.9 * al, 0.42 * al, 0.06 * al), alpha=al if al < 0.99 else 1.0))


# ================================================================= KASABA
def otobus(S, T, don=0.0, renk=(176, 180, 178)):
    M = Mat(srgb(renk), 0.6, 0.1, pat="boya", scale=1.0)
    CAMM = Mat(srgb((36, 46, 54)), 0.35, 0.1)
    S.add(("fk_bus", lambda: santral.m_chamfer_box(10.4, 2.5, 2.5, 0.16)), T @ TRS((0, 1.75, 0)), M)
    S.add(BOX, T @ TRS((0, 2.25, 0), s=(9.7, 0.85, 2.53)), CAMM)
    for i in range(7):
        S.add(BOX, T @ TRS((-4.2 + i * 1.4, 2.25, 0), s=(0.12, 0.9, 2.55)), M)
    S.add(BOX, T @ TRS((5.18, 2.1, 0), s=(0.08, 1.3, 2.2)), CAMM)
    S.add(BOX, T @ TRS((0, 1.15, 0), s=(10.3, 0.22, 2.54)), Mat(srgb((66, 112, 104)), 0.7))
    for x in (-3.2, 3.4):
        for s in (-1, 1):
            S.add(CYL, T @ TRS((x, 0.5, s * 1.12), rx(PI / 2), (0.5, 0.3, 0.5)), UC.SIYAH)
            S.add(CYL, T @ TRS((x, 0.5, s * 1.28), rx(PI / 2), (0.24, 0.04, 0.24)), CELIK)
    for s in (-1, 1):
        S.add(SPH_LO, T @ TRS((5.2, 0.95, s * 0.85), s=(0.07, 0.15, 0.2)), Mat((0.6, 0.6, 0.5), 0.4, emi=(1.1, 1.0, 0.7)))


def ev_(S, T, k=0, isik=0.0):
    """alcak, genis sacakli iki katli ev."""
    D = [Mat(srgb(c), 0.95, 0.0, pat="boya", scale=0.4) for c in ((176, 168, 150), (156, 160, 156), (170, 152, 132), (142, 134, 122))][k % 4]
    C = [Mat(srgb(c), 0.75, 0.05, pat="fircali", scale=3.0) for c in ((62, 70, 80), (84, 62, 54), (66, 72, 68))][k % 3]
    S.add(BOX, T @ TRS((0, 1.5, 0), s=(9.6, 3.0, 7.0)), D)
    S.add(BOX, T @ TRS((-0.8, 4.3, -0.4), s=(7.0, 2.6, 5.4)), D)
    for (x, y, z, w, d, h) in ((0, 3.0, 0, 11.2, 8.6, 1.3), (-0.8, 5.6, -0.4, 8.6, 7.0, 1.9)):
        S.add(("fk_cati", _m_cati), T @ TRS((x, y, z), s=(w, h, d)), C)
    for i, x in enumerate((-3.2, -0.6, 3.0)):
        S.add(BOX, T @ TRS((x, 1.55, 3.52), s=(1.7, 1.5 if i != 2 else 2.2, 0.06)), Mat(srgb((62, 74, 84)), 0.4, 0.1, emi=(0.85 * isik, 0.62 * isik, 0.34 * isik) if i == 1 else (0, 0, 0)))
    for x in (-2.6, 0.9):
        S.add(BOX, T @ TRS((x, 4.4, 2.33), s=(1.6, 1.2, 0.06)), Mat(srgb((62, 74, 84)), 0.4, 0.1))
    S.add(BOX, T @ TRS((0, 0.45, 6.2), s=(10.6, 0.9, 0.2)), BET)


def _m_cati():
    """kirma cati: taban 1x1, yukseklik 1, tepe mahya."""
    a, b = 0.5, 0.5
    m = 0.24
    A, B_, C, D = (-a, 0, b), (a, 0, b), (a, 0, -b), (-a, 0, -b)
    M, N = (-m, 1, 0), (m, 1, 0)
    out = []
    for tri in ((A, B_, N), (A, N, M), (B_, C, N), (C, D, M), (C, M, N), (D, A, M), (A, C, B_), (A, D, C)):
        p = np.array(tri, float)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= np.linalg.norm(n)
        for q in p:
            out.append((*q, *n))
    return np.array(out, np.float32)


def bisiklet(S, T):
    B = Mat(srgb((132, 44, 38)), 0.6, 0.2)
    for x in (-0.52, 0.52):
        S.add(("fk_tek", lambda: m_torus(0.32, 0.018, 48, 10)), T @ TRS((x, 0.34, 0), rx(PI / 2)), UC.SIYAH)
        for k in range(9):
            a = k * PI / 9
            S.add(CYL_LO, T @ align((x + 0.32 * math.cos(a), 0.34 + 0.32 * math.sin(a), 0), (x - 0.32 * math.cos(a), 0.34 - 0.32 * math.sin(a), 0), 0.0022), CELIK)
    for p, q in (((-0.52, 0.34, 0), (-0.12, 0.34, 0)), ((-0.52, 0.34, 0), (-0.2, 0.78, 0)), ((-0.12, 0.34, 0), (-0.22, 0.86, 0)), ((-0.12, 0.34, 0), (0.36, 0.76, 0)), ((-0.2, 0.78, 0), (0.36, 0.80, 0)), ((0.52, 0.34, 0), (0.33, 0.95, 0))):
        S.add(CYL_LO, T @ align(p, q, 0.017), B)
    S.add(BOX, T @ TRS((-0.23, 0.88, 0), s=(0.24, 0.045, 0.12)), UC.SIYAH)
    S.add(CYL_LO, T @ align((0.33, 0.96, -0.26), (0.33, 0.96, 0.26), 0.012), CELIK)
    for k in range(9):
        S.add(BOX, T @ TRS((0.56, 0.72 + 0.022 * k, 0), s=(0.24, 0.006, 0.26)), KIR)


def kasaba(S, u, araclar=(), isik=0.0, bis=True):
    """iki yani alcak evli yol, x boyunca."""
    S.add(BOX, TRS((0, -0.15, 0), s=(900, 0.2, 500)), CIM)
    S.add(BOX, TRS((0, 0.0, 0), s=(700, 0.08, 7.4)), UC.ASF)
    for s in (-1, 1):
        S.add(BOX, TRS((0, 0.05, s * 4.6), s=(700, 0.14, 1.6)), BET)
        S.add(BOX, TRS((0, 0.05, s * 3.45), s=(700, 0.012, 0.12)), UC.CIZ)
    for i in range(50):
        S.add(BOX, TRS((-170 + i * 7, 0.05, 0), s=(3, 0.012, 0.13)), UC.CIZ)
    for i in range(15):
        ev_(S, TRS((-104 + i * 15.5, 0, -15.5 - (i % 3))), i, isik if i == 7 else 0.0)
        ev_(S, TRS((-98 + i * 15.5, 0, 15.5 + (i * 2 % 3)), ry(PI)), i + 2)
        ev_(S, TRS((-110 + i * 17, 0, -34 - (i % 2) * 3), ry(0.1 * (i % 3 - 1))), i + 1)
    for i in range(12):
        x = -110 + i * 21
        S.add(CYL, TRS((x, 4.6, -5.9), s=(0.14, 9.2, 0.14)), BET)
        for y in (8.7, 7.9):
            S.add(BOX, TRS((x, y, -5.9), s=(0.12, 0.12, 1.8)), KIR)
        if i < 11:
            for y, dz in ((8.8, -0.8), (8.8, 0.8), (8.0, 0.0)):
                P = np.array([(x + 21 * q, y - 0.7 * 4 * q * (1 - q), -5.9 + dz) for q in np.linspace(0, 1, 9)])
                S.add(("fk_tel%d%d" % (int(y * 10), int(dz * 10)), lambda P=P - np.array([x, 0, 0]): m_tube(P, 0.022, 5)), TRS((x, 0, 0)), UC.SIYAH)
    rng = np.random.default_rng(2)
    for i in range(46):
        x, z = rng.uniform(-125, 125), rng.choice((-1, 1)) * rng.uniform(25, 60)
        UC.agac2(S, x, 0, z, rng.uniform(5, 9), int(rng.integers(0, 2)), 1)
    S.add(("fk_ufuk", UC._m_ufuk), E, Mat(srgb((78, 90, 82)), 1.0, 0.0, pat="cim", scale=0.02))
    for (tur, x, z, y) in araclar:
        T = TRS((x, 0.04, z), ry(0 if y > 0 else PI))
        if tur == "bus":
            otobus(S, T)
        else:
            arac.binek(S, T @ TRS((0, 0, 0), ry(PI / 2)), col=((0.42, 0.45, 0.50), (0.50, 0.48, 0.44), (0.28, 0.33, 0.40))[int(tur[-1])], lights=0.6)
    if bis:
        bisiklet(S, TRS((2.0, 0.12, -4.75), ry(0.08) @ rx(-0.10)))


# ================================================================= MASA USTU
AH = UC.AHSAP


def yiyecek(S, u):
    """sut sisesi, bardakta su, lahana ve ispanak."""
    S.add(BOX, TRS((0, -0.03, 0), s=(3.0, 0.06, 1.6)), AH)
    S.add(("fk_sise", lambda: m_lathe([(0.0, 0.0), (0.040, 0.0), (0.043, 0.01), (0.043, 0.135), (0.030, 0.165), (0.019, 0.19), (0.019, 0.215), (0.0, 0.215)], 48)), TRS((-0.26, 0, 0.0)), Mat(srgb((198, 194, 184)), 0.55))
    S.add(CYL, TRS((-0.26, 0.222, 0.0), s=(0.022, 0.018, 0.022)), Mat(srgb((66, 104, 140)), 0.6))
    S.add(("fk_bardak", lambda: m_lathe([(0.0, 0.0), (0.030, 0.0), (0.037, 0.12), (0.0355, 0.12), (0.029, 0.006), (0.0, 0.006)], 48)), TRS((-0.10, 0, 0.09)), Mat(srgb((170, 190, 200)), 0.25, 0.0, alpha=0.32))
    S.add(("fk_bsu", lambda: m_lathe([(0.0, 0.0), (0.028, 0.0), (0.0335, 0.085), (0.0, 0.085)], 48)), TRS((-0.10, 0.007, 0.09)), Mat(srgb((92, 150, 180)), 0.3, 0.0, alpha=0.45))
    rng = np.random.default_rng(5)

    def yaprak(k):
        def f():
            r = np.random.default_rng(k)
            n, m = 26, 26
            U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m), indexing="ij")
            w = np.sin(PI * np.clip(V, 0, 1) ** 0.7) ** 0.7 * 0.62 + 0.04
            X = U * w
            Y = V * 1.05
            kv = 0.55 * V ** 2 + 0.25 * U ** 2 * w + 0.055 * np.abs(U) ** 1.5 * np.sin(9 * V + 7 * U + k) + 0.02 * np.sin(22 * V + k)
            P = np.stack([X, Y * np.cos(0.5 * V), kv], -1)
            du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
            N = np.cross(du, dv)
            N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
            G_ = np.concatenate([P, N], -1).astype(np.float32)
            a, b, c, d = G_[:-1, :-1], G_[1:, :-1], G_[1:, 1:], G_[:-1, 1:]
            q = np.stack([a, b, c, a, c, d], 2).reshape(-1, 6)
            t = q.copy()
            t[:, 3:] *= -1
            return np.concatenate([q, t[::-1]])
        return f
    for i in range(24):                                                       # yaprakli sebze: ustu uste acilan yapraklar
        a = i * 2.4
        eg = 0.12 + 0.042 * i
        S.add(("fk_yap%d" % (i % 5), yaprak(i % 5)), TRS((0.13, 0.005, 0.0), ry(a) @ rx(eg), 0.10 + 0.0026 * i), Mat(srgb(((124, 150, 74), (98, 132, 58), (84, 118, 50))[min(2, i // 8)]), 0.8, 0.0, pat="toprak", scale=9.0))
    for i in range(12):                                                       # demet ispanak
        S.add(("fk_yap%d" % (i % 5), yaprak(i % 5)), TRS((0.36 + 0.012 * (i % 4), 0.012 + 0.004 * i, 0.10 - 0.008 * i), ry(-0.5 + 0.09 * i) @ rx(1.25 - 0.03 * (i % 4)), 0.15), Mat(srgb(((58, 98, 46), (70, 112, 52))[i % 2]), 0.8, 0.0, pat="toprak", scale=9.0))


def hesap(S, u, k):
    """masada dalga hesabi: k 0..1 cizgi ilerler."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.6, 0.06, 1.5)), AH)
    KG = Mat(srgb((196, 192, 180)), 0.95, 0.0, pat="kagit", scale=4.0)
    S.add(BOX, TRS((0, 0.002, 0), ry(0.04), (0.42, 0.003, 0.30)), KG)
    R = TRS((0, 0.0045, 0), ry(0.04))
    MV, KZ = Mat(srgb((44, 84, 124)), 0.8), Mat(srgb((176, 62, 40)), 0.8)
    for i in range(6):
        S.add(BOX, R @ TRS((0, 0, 0.10 - i * 0.04), s=(0.36, 0.0008, 0.0008)), Mat(srgb((150, 150, 146)), 0.9))
    S.add(BOX, R @ TRS((-0.18, 0, 0), s=(0.0016, 0.001, 0.23)), KIR)
    S.add(BOX, R @ TRS((0, 0, 0.10), s=(0.36, 0.001, 0.0016)), KIR)
    S.add(BOX, R @ TRS((0, 0.0002, 0.10 - 0.055), s=(0.36, 0.0012, 0.0018)), MV)       # duvar 5,5 m (0,01 = 1 m)
    pts = []
    n = 60
    for i in range(int(n * clamp(k)) + 1):
        x = i / n
        y = 0.15 * math.exp(-((x - 0.62) / 0.13) ** 2) + 0.045 * math.exp(-((x - 0.25) / 0.09) ** 2)
        pts.append((-0.18 + 0.36 * x, 0.0012, 0.10 - y))
    for a, b in zip(pts[:-1], pts[1:]):
        S.add(CYL_LO, R @ align(a, b, 0.0014), KZ)
    if k < 1 and pts:
        p = pts[-1]
        M = R @ TRS((p[0], 0.002, p[2]))
        S.add(CYL_LO, M @ align((0, 0.0, 0), (0.05, 0.13, 0.05), 0.0045), SARI)
        S.add(CYL_LO, M @ align((0, 0.0, 0), (0.003, 0.008, 0.003), 0.0022), UC.SIYAH)
    return R


def raf(S, k):
    """bekleyen dosyalar: tel tepsi, ustune yeni dosya iner."""
    S.add(BOX, TRS((0, -0.03, 0), s=(2.6, 0.06, 1.5)), AH)
    for j in range(3):
        y = 0.02 + j * 0.13
        S.add(BOX, TRS((0, y, 0), s=(0.44, 0.008, 0.32)), KIR)
        for sx in (-1, 1):
            S.add(BOX, TRS((sx * 0.22, y + 0.06, 0), s=(0.008, 0.13, 0.32)), KIR)
        if j < 2:
            UC.dosya(S, TRS((0, y + 0.002, 0.0)), ((138, 118, 82), (96, 112, 126))[j], 3)
    q = sm(k)
    UC.dosya(S, TRS((0, 0.282, 0.55 * (1 - q)), ry(0.2 * (1 - q))), (176, 142, 92), 2)
    S.add(CYL, TRS((0.45, 0.05, 0.05), s=(0.04, 0.10, 0.04)), Mat(srgb((70, 88, 104)), 0.6))


def fanus(S, u):
    """cam fanus altinda kucuk santral modeli."""
    S.add(BOX, TRS((0, -0.05, 0), s=(3, 0.1, 2)), AH)
    S.add(CYL, TRS((0, 0.02, 0), s=(0.30, 0.04, 0.30)), Mat(srgb((74, 54, 40)), 0.6, 0.0, pat="ahsap", scale=3.0))
    S.add(CYL, TRS((0, 0.042, 0), s=(0.255, 0.006, 0.255)), CIM)
    for x in (-0.12, 0.0, 0.12):
        S.add(BOX, TRS((x, 0.095, -0.04), s=(0.075, 0.10, 0.075)), PAN)
        S.add(BOX, TRS((x, 0.148, -0.04), s=(0.078, 0.005, 0.078)), PAN2)
        S.add(BOX, TRS((x, 0.068, 0.045), s=(0.095, 0.046, 0.06)), PAN2)
    S.add(CYL, TRS((0.06, 0.17, -0.12), s=(0.006, 0.26, 0.006)), PAN2)
    S.add(("fk_fanus", lambda: m_lathe([(0.27, 0.0), (0.27, 0.2)] + [(0.27 * math.cos(a), 0.2 + 0.21 * math.sin(a)) for a in np.linspace(0.05, PI / 2, 24)], 96)), TRS((0, 0.043, 0)), Mat(srgb((176, 196, 206)), 0.12, 0.0, alpha=0.09))
    S.add(SPH, TRS((0, 0.475, 0), s=0.026), Mat(srgb((150, 170, 180)), 0.2, 0.0, alpha=0.6))


def aku(S, T, k=0):
    S.add(BOX, T @ TRS((0, 0.10, 0), s=(0.27, 0.18, 0.175)), Mat(srgb(((40, 42, 46), (54, 58, 64), (46, 50, 56))[k % 3]), 0.7))
    S.add(BOX, T @ TRS((0, 0.198, 0), s=(0.275, 0.018, 0.18)), Mat(srgb(((52, 88, 120), (112, 46, 40), (70, 74, 80))[k % 3]), 0.7))
    for s in (-1, 1):
        S.add(CYL, T @ TRS((s * 0.095, 0.218, 0.045), s=(0.012, 0.03, 0.012)), CELIK)


def akuler(S, T, n=8):
    """arac akuleri, kablolarla seri bagli."""
    S.add(BOX, T @ TRS((0, -0.02, 0), s=(3.0, 0.04, 0.7)), Mat(srgb((110, 112, 110)), 0.8, 0.1))
    for s in (-1.4, 1.4):
        for z in (-0.3, 0.3):
            S.add(BOX, T @ TRS((s, -0.4, z), s=(0.05, 0.76, 0.05)), KIR)
    for i in range(n):
        aku(S, T @ TRS((-1.22 + i * 0.35, 0, 0.05 * (i % 2)), ry(0.04 * (i % 3 - 1))), i)
        if i < n - 1:
            x = -1.22 + i * 0.35
            P = np.array([(0.095 + q * 0.16, 0.235 + 0.09 * 4 * q * (1 - q), 0.045 + 0.05 * (i % 2) + q * 0.05 * (1 if i % 2 == 0 else -1)) for q in np.linspace(0, 1, 9)])
            S.add(("fk_kab%d" % (i % 2), lambda P=P: m_tube(P, 0.009, 8)), T @ TRS((x, 0, 0)), Mat(srgb((150, 40, 34)), 0.6) if i % 2 else UC.SIYAH)
    P = np.array([(1.32, 0.235, 0.09), (1.45, 0.38, 0.1), (1.72, 0.2, 0.0), (1.9, -0.3, -0.5), (2.1, -0.7, -1.2)])
    S.add(("fk_kabu", lambda: m_tube(np.array(bi.yumusak_yol([np.array(p) for p in P], 0.12)), 0.012, 8)), T, Mat(srgb((150, 40, 34)), 0.6))


def kilif(S, u, isi=0.5, h2=1.0):
    """yakit cubuklari yakindan: alt yari suda, ust yari kizgin; su molekulleri yaklasir, hidrojen ciftleri ayrilir."""
    R = 0.55
    for i in range(7):
        x = -5.4 + i * 1.8
        z = 0.0 if i % 2 == 0 else -1.6
        for j in range(22):
            y = -5.2 + j * 0.5
            g = isi * sm((y + 1.4) / 4.0)
            S.add(CYL, TRS((x, y, z), s=(R, 0.503, R)), Mat(srgb((132, 128, 122)), 0.75, 0.25, emi=(0.55 * g, 0.10 * g * g + 0.01 * g, 0.008 * g)))
        S.light((x, 3.0, z + 1.6), 2.6, (1.0, 0.42, 0.14), 0.25 * isi)
    S.add(BOX, TRS((0, -4.0, -0.4), s=(15, 4.2, 5.0)), Mat(srgb((44, 116, 160)), 0.5, 0.0, alpha=0.40))
    rng = np.random.default_rng(11)
    OK_, HB = Mat(srgb((176, 48, 40)), 0.5), Mat(srgb((206, 210, 214)), 0.5)
    for i in range(18):                                                       # su molekulu gelir; carptiginda H2 ayrilir
        per = rng.uniform(3.4, 5.4)
        f = (u / per + rng.uniform()) % 1.0
        c = -5.4 + 3.6 * int(rng.integers(0, 4))
        y = rng.uniform(-0.6, 3.6)
        sd = rng.choice((-1, 1))
        hed = np.array([c + sd * 0.42, y, 0.62])
        bas = np.array([c + sd * rng.uniform(1.4, 2.2), y - 1.6, 2.2])
        if f < 0.45:
            q = f / 0.45
            p = bas * (1 - q) + hed * q
            r_ = ry(u + i) @ rz(u * 0.7 + i)
            S.add(SPH, TRS(tuple(p), s=0.17), OK_)
            for s in (-1, 1):
                S.add(SPH, TRS(tuple(p + r_ @ np.array([s * 0.16, 0.12, 0])), s=0.10), HB)
        else:
            q = (f - 0.45) / 0.55
            S.add(SPH, TRS(tuple(hed), s=0.15 * (1 - 0.6 * q)), OK_)
            if h2 > 0:
                p = hed + np.array([sd * 0.5 * q, 4.6 * q, 0.8 * q])
                r_ = ry(1.7 * u + i)
                for s in (-1, 1):
                    S.add(SPH, TRS(tuple(p + r_ @ np.array([s * 0.085, 0.02 * s, 0])), s=0.115 * h2), Mat(srgb((236, 176, 70)), 0.5, emi=(0.30, 0.17, 0.03)))


def robot_kol(S, u):
    """karanlik ic hacimde uzaktan kumandali kol ve cakil gibi donmus yakit."""
    ZM = Mat(srgb((74, 70, 64)), 1.0, 0.0, pat="toprak", scale=0.8)
    S.add(BOX, TRS((0, -0.1, 0), s=(20, 0.2, 16)), ZM)
    S.add(("fk_ic", lambda: bi.m_kabuk([(6.6, -0.5), (6.6, 8.0)], 0.4, PI * 0.95, PI * 2.05, 64)), E, Mat(srgb((96, 92, 86)), 0.95, 0.1, pat="beton", scale=0.5))
    rng = np.random.default_rng(21)
    for i in range(240):
        a, r = rng.uniform(0, 6.28), 2.4 * math.sqrt(rng.uniform())
        w = rng.uniform(0.06, 0.26)
        S.add(SPH_LO, TRS((1.4 + math.cos(a) * r, 0.03 + 0.42 * max(0, 1 - r / 2.4) * rng.uniform(0.4, 1.2), -0.6 + math.sin(a) * r * 0.7), rx(i) @ ry(i), (w, w * 0.6, w * 0.8)), Mat(srgb(((66, 56, 48), (84, 66, 50), (52, 50, 50))[i % 3]), 0.95, 0.0, pat="toprak", scale=3.0))
    q = 0.5 + 0.5 * math.sin(u * 0.55)
    A, B_ = np.array([-5.6, 1.5, -0.4]), np.array([-2.9, 2.3 + 0.25 * q, -0.3])
    C = np.array([-0.4 + 0.5 * q, 1.75 - 0.15 * q, -0.4])
    D = np.array([0.8 + 0.45 * q, 0.95 - 0.30 * q, -0.5])
    for p, r, a in ((A, B_, 0.17), (B_, C, 0.13), (C, D, 0.09)):
        S.add(CYL, align(tuple(p), tuple(r), a), SARI)
    for p, r in ((A, 0.28), (B_, 0.24), (C, 0.18), (D, 0.13)):
        S.add(SPH, TRS(tuple(p), s=r), KIR)
    for s in (-1, 1):
        S.add(CYL_LO, align(tuple(D), tuple(D + np.array([0.18, -0.22, s * 0.13])), 0.03), CELIK)
        S.add(CYL_LO, align(tuple(D + np.array([0.18, -0.22, s * 0.13])), tuple(D + np.array([0.24, -0.42, s * 0.03])), 0.025), CELIK)
    S.add(SPH, TRS(tuple(C + np.array([0.1, 0.24, 0.0])), s=0.09), Mat((0.5, 0.5, 0.5), 0.4, emi=(1.3, 1.3, 1.2)))
    S.light(tuple(C + np.array([0.7, 0.4, 0.9])), 5.0, (1.0, 0.97, 0.9), 2.2)
    S.light((-3.5, 4.0, 3.5), 8.0, (0.7, 0.8, 1.0), 0.7)


def zincir(S, u, on=(1, 1, 1, 1), su=0.0):
    """dort kaide: jenerator, pano, pompa, reaktor kalbi. on: calisiyor mu; su: yukselen su (m)."""
    for i in range(4):
        x = -6.0 + i * 4.0
        S.add(BOX, TRS((x, 0.2, 0), s=(2.9, 0.4, 2.6)), TU.BETON)
        c = (0.10, 1.4, 0.35) if on[i] > 0.5 else (1.4, 0.14, 0.05)
        S.add(SPH, TRS((x, 0.42, 1.12), s=0.10), Mat((0.1, 0.1, 0.1), 0.5, emi=c))
        if i < 3:
            S.add(BOX, TRS((x + 2.0, 0.55, 0.3), s=(1.6, 0.08, 0.08)), SARI)
    AC.dizel(S, TRS((-6.1, 0.4, -0.1), s=0.25), u, on[0])
    for i in range(3):
        S.add(BOX, TRS((-2.75 + i * 0.75, 1.35, -0.1), s=(0.7, 1.9, 0.6)), PAN2)
        S.add(BOX, TRS((-2.75 + i * 0.75, 1.2, 0.21), s=(0.5, 0.8, 0.03)), KIR)
        S.add(SPH_LO, TRS((-2.75 + i * 0.75, 2.0, 0.22), s=0.05), Mat((0.1, 0.1, 0.1), 0.5, emi=(0.1, 1.2, 0.3) if on[1] > 0.5 else (0.03, 0.03, 0.03)))
    AC.yatay_pompa(S, TRS((2.0, 0.4, 0.0), s=0.42), u if on[2] > 0.5 else 0.0, on[2] > 0.5)
    kap(S, TRS((6.0, 0.75, 0), s=0.17), u, sev=12.2 if on[3] > 0.5 else 6.2, isi=0.0 if on[3] > 0.5 else 0.9, kaynama=0.3)
    if su > 0.01:
        S.add(BOX, TRS((0, su / 2, 0.2), s=(60, su, 60)), Mat(srgb((52, 92, 104)), 0.5, 0.0, alpha=0.45))


def uc_kaide(S, u):
    """vana, fren pedali, duvari asan dalga: uc kaza."""
    for x in (-3.4, 0.0, 3.4):
        S.add(CYL, TRS((x, 0.45, 0), s=(1.15, 0.9, 1.15)), TU.BETON)
    for x in (-4.1, -2.7):
        S.add(BOX, TRS((x, 1.25, 0), s=(0.16, 0.75, 0.5)), KIR)
    S.add(BOX, TRS((0.0, 1.9, -0.62), s=(1.5, 2.0, 0.14)), KIR)
    S.add(CYL, TRS((0.0, 2.75, -0.3), rz(PI / 2), (0.05, 1.1, 0.05)), CELIK)
    for x in (-0.5, 0.5):
        S.add(BOX, TRS((x, 2.75, -0.45), s=(0.08, 0.2, 0.4)), KIR)
    bi.boru(S, "fk_v", [(-4.35, 1.75, 0), (-2.45, 1.75, 0)], 0.20, bi.CELIK)
    bi.vana(S, TRS((-3.4, 1.75, 0)), 0.8)
    S.add(BOX_, align((0.0, 2.75, -0.30), (0.0, 1.66, 0.02), 0.055), CELIK)     # pedal kolu ve lastik yuzey
    T = TRS((0.0, 1.55, 0.08), rx(-0.35))
    S.add(("fk_pedal", lambda: santral.m_chamfer_box(0.62, 0.42, 0.08, 0.03)), T, UC.SIYAH)
    for i in range(5):
        S.add(BOX, T @ TRS((0, -0.15 + i * 0.075, 0.05), s=(0.52, 0.03, 0.03)), KIR)
    S.add(BOX, TRS((3.4, 0.98, 0), s=(1.9, 0.16, 1.5)), Mat(srgb((30, 74, 96)), 0.5, 0.0, pat="su", scale=2.0))
    S.add(BOX, TRS((3.15, 1.25, 0), s=(0.16, 0.55, 1.5)), BET)
    S.add(("fk_dalgam", _m_dalgacik), TRS((3.85, 1.0, 0), s=(0.62, 0.95, 0.75)), Mat(srgb((46, 104, 130)), 0.45, 0.0, pat="su", scale=2.0))


def _m_dalgacik():
    """kivrilan kucuk dalga: profil z boyunca uzatilir (-x yonune kirilir)."""
    P = np.array([(1.0, 0.0), (0.85, 0.28), (0.62, 0.62), (0.28, 0.92), (-0.10, 1.06), (-0.48, 1.02), (-0.72, 0.84), (-0.76, 0.64), (-0.60, 0.74), (-0.38, 0.78), (-0.20, 0.66), (-0.12, 0.40), (-0.18, 0.15), (-0.34, 0.0)])
    t = np.linspace(0, len(P) - 1, 90)
    X = np.interp(t, np.arange(len(P)), P[:, 0])
    Y = np.interp(t, np.arange(len(P)), P[:, 1])
    for _ in range(3):
        X[1:-1] = (X[:-2] + X[1:-1] * 2 + X[2:]) / 4
        Y[1:-1] = (Y[:-2] + Y[1:-1] * 2 + Y[2:]) / 4
    n = np.stack([np.gradient(Y), -np.gradient(X)], -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    out = []
    for i in range(len(X) - 1):
        a, b = (X[i], Y[i]), (X[i + 1], Y[i + 1])
        na, nb = n[i], n[i + 1]
        q = [(a[0], a[1], -1, na[0], na[1], 0), (b[0], b[1], -1, nb[0], nb[1], 0), (b[0], b[1], 1, nb[0], nb[1], 0), (a[0], a[1], 1, na[0], na[1], 0)]
        for k in (0, 1, 2, 0, 2, 3):
            out.append(q[k])
        for z in (-1, 1):                                                     # yan kapaklar
            out += [(a[0], a[1], z, 0, 0, z), (b[0], b[1], z, 0, 0, z), (0.15, 0.25, z, 0, 0, z)]
    return np.array(out, np.float32)


# ================================================================= SAHNE YARDIMCILARI
def hatlar(S, u, kop=0.0, sar=0.0):
    """elektrik diregi sirasi; kop: orta aciklikta tel kopar ve duser."""
    S.add(BOX, TRS((0, -0.6, 0), s=(3000, 1.0, 3000)), CIM)
    S.add(("fk_ufuk", UC._m_ufuk), E, Mat(srgb((78, 90, 82)), 1.0, 0.0, pat="cim", scale=0.02))
    X = [-150 + 75 * i for i in range(5)]
    for i, x in enumerate(X):
        santral.pylon(S, TRS((x, 0, 0), rz(sar * 0.010 * math.sin(u * 9 + i))), 34)
    for i in range(4):
        for j, (z, y0) in enumerate(((-6.0, 24.0), (6.0, 24.0), (-4.5, 30.0), (4.5, 30.0))):
            a, b = np.array([X[i], y0, z]), np.array([X[i + 1], y0, z])
            if i == 1 and j in (1, 3) and kop > 0:
                for (p, q, s) in ((a, b, 1), (b, a, -1)):                     # iki parca asagi sarkar
                    P = []
                    for w in np.linspace(0, 1, 14):
                        n = p + (q - p) * 0.5 * w * (1 - 0.45 * kop) + np.array([0, -4 * 3.6 * (0.5 * w) * (1 - 0.5 * w), 0])
                        n[1] = max(0.15, n[1] - kop * 26 * w ** 1.4 - 0.3 * kop * math.sin(u * 5 + 5 * w))
                        P.append(n)
                    for c, d in zip(P[:-1], P[1:]):
                        S.add(BOX_, align(tuple(c), tuple(d), 0.09), UC.SIYAH)
                continue
            P = [a + (b - a) * w + np.array([0, -4 * 3.6 * w * (1 - w), sar * 0.4 * math.sin(u * 7 + i) * w * (1 - w) * 4]) for w in np.linspace(0, 1, 14)]
            for c, d in zip(P[:-1], P[1:]):
                S.add(BOX_, align(tuple(c), tuple(d), 0.09), UC.SIYAH)
    rng = np.random.default_rng(6)
    for i in range(90):
        x, z = rng.uniform(-260, 260), -rng.uniform(35, 190)
        UC.agac2(S, x, -0.1, z, rng.uniform(7, 13), int(rng.uniform() < 0.7), 1)


def _taban_f(X, Z):
    return np.exp(-(X / 9.0) ** 2) + 0.02 * np.sin(X * 0.8 + Z * 0.5)


def deniz_tabani(S, u, k):
    """kesit: alta giren levha, yukari firlayan levha ucu, kabaran su. k 0..1."""
    KA, KB_ = Mat(srgb((112, 92, 74)), 1.0, 0.0, pat="toprak", scale=0.4), Mat(srgb((76, 72, 74)), 1.0, 0.0, pat="toprak", scale=0.4)
    up = 1.5 * sm(k * 3)
    w = 0.2
    for i in range(120):                                                      # ustteki levha (solda): ucu yukari kalkar
        x = -23 + i * w
        y = up * sm((x + 14) / 14.0)
        alt = -9.0 + 0.32 * (x + 23)
        S.add(BOX, TRS((x, (alt + y - 3.6) / 2, 0), s=(w * 1.02, y - 3.6 - alt, 10)), KA)
    for i in range(240):                                                      # alta giren levha
        x = -24 + i * w
        ust = -4.3 - 0.32 * max(0.0, 1.4 - x)
        S.add(BOX, TRS((x, ust - 1.7, 0), s=(w * 1.02, 3.2, 10)), KB_)
    KU = Mat(srgb((38, 98, 130)), 0.6, 0.0, pat="su", scale=0.25)
    h = 1.3 * sm(k * 3) * (1 - 0.55 * sm((k - 0.35) / 0.65))
    d = 22 * sm((k - 0.25) / 0.75)
    for i in range(480):                                                      # su: kabaran dalga iki yana ayrilir
        x = -23.95 + i * 0.1
        t = 1.0 + h * (math.exp(-((x + d) / 4.5) ** 2) + math.exp(-((x - d) / 4.5) ** 2)) * (1.0 - 0.38 * math.exp(-(d / 4.0) ** 2)) + 0.05 * math.sin(x * 1.3 + u * 2)
        a = -3.6 + up * sm((x + 14) / 14.0) if x < 0.95 else -4.3
        S.add(BOX, TRS((x, (a + t) / 2, 0), s=(0.102, t - a, 9.8)), KU)


def on_uc(S, u, k):
    """on uc jenerator; k 0..1: on ikisi durur, biri calisir."""
    for i in range(13):
        r, c = (0, i) if i < 7 else (1, i - 7)
        x = -9.0 + c * 3.0 + (1.5 if r else 0)
        z = -2.6 if r == 0 else 1.6
        on = i == 12 or k * 14 < i + 1
        T = TRS((x, 0.12, z), s=0.25)
        AC.dizel(S, T, u + i, 1.0 if on else 0.0)
        S.add(SPH, TRS((x - 0.2, 0.14, z + 0.62), s=0.13), Mat((0.1, 0.1, 0.1), 0.5, emi=(0.10, 1.4, 0.35) if on else (0.9, 0.08, 0.03)))


def saha_yakin(S, u, araba=0.0, hort=True, ins=True):
    """turbin binasinin onunde itfaiye araci, hortum ve ekip. (enkaz santral_kiyi'den)"""
    import guvenlik as GV
    x = -160.0 - 60 * araba
    GV.itfaiye(S, TRS((x, -0.25, 27.0)), u, 1.0)
    if hort:
        GV.hortum(S, "fk1", [(-157, 0.9, 25.4), (-156, -0.1, 23.6), (-162, -0.1, 21.0), (-171, -0.1, 20.4), (-172, 1.0, 17.6)], 0.11)
        S.add(CYL, TRS((-172, 1.0, 17.4), rx(PI / 2), (0.32, 0.5, 0.32)), Mat(srgb((160, 44, 36)), 0.6, 0.2))
    if ins:
        for (dx, z, r, c) in ((-172.9, 19.4, 2.9, (170, 120, 40)), (-165.5, 23.4, 1.2, (60, 90, 140)), (-150.5, 24.0, -1.1, (170, 120, 40))):
            santral.human(S, TRS((dx, -0.3, z), ry(r)), col=srgb(c))


def baret(S, T):
    SB = Mat(srgb((196, 160, 52)), 0.6)
    S.add(SPH, T @ TRS((0, 1.735, -0.012), s=(0.118, 0.092, 0.132)), SB)
    S.add(CYL, T @ TRS((0, 1.732, 0.012), s=(0.135, 0.012, 0.155)), SB)


def el_carki(S, u, aci, ins=True):
    """dar koridorda buyuk el carkli vana ve calisan."""
    import doz as DZ
    S.add(BOX, TRS((0, -0.05, 0), s=(12, 0.1, 6)), BETK)
    S.add(BOX, TRS((0, 2.0, -1.5), s=(12, 4.2, 0.2)), BET)
    S.add(BOX, TRS((0, 3.4, 0), s=(12, 0.2, 6)), BETK)
    for y, r in ((2.75, 0.22), (0.45, 0.16)):
        S.add(CYL, TRS((0, y, -1.0), rz(PI / 2), (r, 12, r)), CELIK)
    S.add(CYL, TRS((0.4, 1.35, -0.95), rz(PI / 2), (0.26, 12, 0.26)), CELIK)
    S.add(SPH, TRS((0.4, 1.35, -0.95), s=(0.48, 0.42, 0.42)), Mat(srgb((74, 110, 92)), 0.7, 0.2))
    S.add(CYL, TRS((0.4, 1.35, -0.55), rx(PI / 2), (0.05, 0.75, 0.05)), CELIK)
    T = TRS((0.4, 1.35, -0.2)) @ TRS((0, 0, 0), rz(aci))
    S.add(("fk_cark2", lambda: m_torus(0.42, 0.028, 56, 12)), T @ TRS((0, 0, 0), rx(PI / 2)), Mat(srgb((170, 48, 38)), 0.6, 0.1))
    for i in range(5):
        a = i * 2 * PI / 5
        S.add(CYL_LO, T @ align((0, 0, 0), (0.42 * math.cos(a), 0.42 * math.sin(a), 0), 0.018), Mat(srgb((170, 48, 38)), 0.6, 0.1))
    if not ins:
        return
    yon = 2.4
    T = TRS((-0.15, 0, 0.35), ry(yon))
    Ti = np.linalg.inv(T)
    da = 0.10 * math.sin(aci * 2)
    el = [tuple((Ti @ np.array([x, y, z, 1.0]))[:3]) for x, y, z in ((0.27 + da, 1.72, -0.15), (0.0, 1.22 + da, -0.15))]
    DZ.insan(S, T, ust=srgb((176, 172, 158)), alt=srgb((168, 164, 150)), uzun_kol=True, eller=el)
    baret(S, T)


def kablo(S, u, a):
    """6. uniteden 5. uniteye parlayan kablo yolu."""
    P = [(392, 24.2, 0), (392, 24.2, 12), (346, 24.0, 14), (300, 24.2, 12), (300, 24.2, 0)]
    S.add(("fk_kablo", lambda: m_tube(np.array(bi.yumusak_yol([np.array(p, float) for p in P], 3.0)), 0.55, 10)), E, Mat(srgb((210, 150, 50)), 0.6, emi=(0.5 * a, 0.28 * a, 0.05 * a)))
    import turbin as TB
    for j in range(16):
        q = TB.yol_noktasi(np.array(P, float), (u * 0.14 + j / 16) % 1.0)
        S.particle((q[0], q[1] + 0.3, q[2] + 0.8), 1.0, (1.0, 0.82, 0.4, 0.9 * a), add=True)


def uc_kap(S, u, isi=(0.8, 0.8, 0.8), sev=(6.0, 6.0, 6.0), kaynama=0.3):
    """yan yana uc reaktor kabi."""
    for i in range(3):
        x = (i - 1) * 9.5
        kap(S, TRS((x, 0, 0)), u + i, sev=sev[i], isi=isi[i], kaynama=kaynama)
