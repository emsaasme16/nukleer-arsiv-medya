"""Acil sogutma, sprey, dizel ve acil durum bolgeleri modelleri (pipeline/stil_3d Shorts modellerinin uzun bolum kopyasi, 2026-12-19).
Kaynak: render_akumulator_3d, render_kabin_spreyi_3d, render_acil_durum_bolgeleri_3d. Sahne islevleri Sahne dondurur."""
import math
import numpy as np
from gercekci import *
from gercekci import Q, Q2
import birincil as bi
import santral
import cevre as CV

ZEMIN_MAT = Mat(srgb((56, 56, 58)), 1.0, 0.0, pat="beton", scale=0.35)


def clamp01(x):
    return max(0.0, min(1.0, x))


def sm(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


# ----------------------------------------------------------------- koruma kabi ici: dort dongu + akumulatorler
KB = Mat(srgb((108, 108, 104)), 0.95, 0.0, pat="beton", scale=0.35)
KBK = Mat(srgb((82, 82, 80)), 0.95, 0.0, pat="beton", scale=0.35)


def _zemin(S):
    """kabin zemini ve duvari, parlamasin diye koyu betonla (modul rengi geri alinir)."""
    e = bi.BETON, bi.BETON_KOYU
    bi.BETON, bi.BETON_KOYU = KB, KBK
    try:
        bi.kabin_ici_zemin(S)
    finally:
        bi.BETON, bi.BETON_KOYU = e


AK_BOYA = Mat(srgb((132, 150, 128)), 0.62, 0.15, pat="boya", scale=1.0)          # akumulator: mat yesilimsi boya
AK_R, AK_H = 1.7, 6.0                                                             # yaricap, govde boyu (m)
AK_D, AK_DA = 15.6, 0.5                                                           # kabin icinde konum (yaricap, aci farki)
AK_PROF = [(0.0, -AK_R * 0.62)] + [(AK_R * math.sin(a), -AK_R * 0.62 * math.cos(a)) for a in np.linspace(0.15, math.pi / 2, 10)] + \
          [(AK_R, AK_H)] + [(AK_R * math.cos(a), AK_H + AK_R * 0.62 * math.sin(a)) for a in np.linspace(0.0, math.pi / 2 - 0.15, 10)] + \
          [(0.0, AK_H + AK_R * 0.62)]
SU_K = Mat(srgb((38, 104, 140)), 0.35, 0.0, pat="su", scale=1.2, alpha=0.6)
SU_UST = Mat(srgb((70, 140, 172)), 0.4, 0.0, pat="su", scale=1.0, alpha=0.75)
TABAN_SU = Mat(srgb((30, 62, 84)), 0.85, 0.0, pat="su", scale=0.8, alpha=0.62)    # kabin tabaninda su: mat (parlama yok)
CIZGI = Mat(srgb((176, 60, 48)), 0.7, 0.1, pat="boya", scale=2.0)


def ak_taban(k):
    a = bi.DONGU_A[k] + AK_DA
    return np.array([math.cos(a) * AK_D, bi.ZEMIN_Y + 1.2, math.sin(a) * AK_D])


def ak_yolu(k):
    """akumulator alt cikisi -> yatay -> soguk bacagin ortasina (pompa basmasi ile kap nozulu arasi)."""
    g, b = bi.soguk_bacak(k)
    q = b[1] * 0.55 + b[2] * 0.45
    c = ak_taban(k)
    a = bi.DONGU_A[k] + AK_DA
    ic = np.array([-math.cos(a), 0, -math.sin(a)])
    p0 = c + ic * (AK_R + 0.1) + np.array([0, 0.3, 0])
    y = bi.ZEMIN_Y + 1.5
    return [p0, np.array([p0[0], y, p0[2]]), np.array([q[0], y, q[2]]), q - np.array([0, 0.36, 0])]


def akumulator(S, k, hl=0.0):
    c = ak_taban(k)
    m = AK_BOYA if hl <= 0 else AK_BOYA.but(emi=(0.16 * hl, 0.13 * hl, 0.05 * hl))
    S.add(("ak_govde", lambda: m_lathe(AK_PROF, 64)), TRS(tuple(c + np.array([0, AK_R * 0.62, 0]))), m)
    for b in range(4):                                                    # ayaklar
        aa = b * math.pi / 2 + 0.4
        S.add(BOX, TRS((c[0] + math.cos(aa) * AK_R * 0.8, (bi.ZEMIN_Y + c[1] + 0.4) / 2, c[2] + math.sin(aa) * AK_R * 0.8),
                       s=(0.25, c[1] + 0.4 - bi.ZEMIN_Y, 0.25)), bi.CELIK)
    S.add(("ak_bilezik", lambda: m_torus(1.0, 0.03, 48, 6)), TRS(tuple(c + np.array([0, AK_R * 0.62 + AK_H * 0.5, 0])), s=AK_R), bi.CELIK)
    top = c + np.array([0, AK_R * 0.62 + AK_H + AK_R * 0.62, 0])
    S.add(CYL, TRS(tuple(top + np.array([0, 0.25, 0])), s=(0.18, 0.5, 0.18)), bi.CELIK)          # azot baglantisi
    bi.boru(S, "ak_%d" % k, ak_yolu(k), 0.2, bi.CELIK, rr=0.6)
    p = ak_yolu(k)
    bi.vana(S, TRS(tuple(p[1] * 0.6 + p[2] * 0.4 + np.array([0, 0.05, 0]))), s=1.2, teker=False, aktuator=True)


def akis(S, t, hiz=1.0, yog=1.0):
    for k in range(4):
        hp = bi.sicak_bacak(k)
        g, b = bi.soguk_bacak(k)
        for (pts, col, r, n) in ((hp, (1.0, 0.62, 0.25), 0.42, 9), (g, (0.35, 0.8, 1.0), 0.4, 12), (b, (0.35, 0.8, 1.0), 0.36, 8)):
            up = np.array([0, r + 0.08, 0])
            for i in range(int(n * yog)):
                s = i / n + t * 0.22 * hiz
                S.particle(tuple(bi.yol_noktasi(np.array(pts), s) + up), 0.16, (*col, 0.9), kind=0, add=True)


def enjeksiyon(S, t, k_list=(0, 1, 2, 3), k=1.0):
    """akumulator hatlarinda soguk bacaga akan bor katkili su (camgobegi noktalar)."""
    if k <= 0:
        return
    for kk in k_list:
        P = bi.yumusak_yol(ak_yolu(kk), 0.6)
        for i in range(10):
            s = (i / 10 + t * 0.55) % 1.0
            S.particle(tuple(bi.yol_noktasi(P, s) + np.array([0, 0.26, 0])), 0.2, (0.45, 0.9, 1.0, 0.95 * k), kind=0, add=True)


KIRIK_K = 2


def kirik_nokta():
    g, b = bi.soguk_bacak(KIRIK_K)
    return b[1] * 0.75 + b[2] * 0.25


def kirik_jet(S, t, k=1.0):
    """soguk bacak kirigindan fiskiran su/buhar (beyaz-gri, yari saydam; buyuk parlak alan yok)."""
    if k <= 0:
        return
    p0 = kirik_nokta()
    a = bi.DONGU_A[KIRIK_K] + 0.45
    out = np.array([math.cos(a), 0.0, math.sin(a)])
    rng = np.random.default_rng(11)
    for i in range(260):
        ph = (rng.uniform() + t * 0.9) % 1.0
        d = out * (0.6 + ph * 7.5) + np.array([0, ph * 3.5 + rng.normal(0, 0.4) * ph * 2, 0]) + rng.normal(0, 0.5, 3) * ph * 2.0
        sz = 0.25 + ph * 1.6
        S.particle(tuple(p0 + d), sz, (0.86, 0.88, 0.9, 0.62 * k * (1 - ph) ** 1.2), kind=1, seed=i * 0.37 + ph, rot=i * 1.3)
    for i in range(70):                                               # dusen su damlalari
        ph = (rng.uniform() + t * 1.2) % 1.0
        d = out * (0.5 + ph * 4.0) + np.array([0, 0.8 * ph - 6.0 * ph * ph, 0]) + rng.normal(0, 0.25, 3)
        S.particle(tuple(p0 + d), 0.06, (0.55, 0.78, 0.95, 0.85 * k), kind=0, add=True)


def taban_suyu(S, t, h=0.0, akis_k=0.0):
    """kabin tabaninda toplanan su (mat) ve havuzcuga (sump) akis."""
    if h > 0:
        S.add(("taban_su", lambda: m_lathe([(5.5, 0.0), (19.4, 0.0)], 96, smooth=False)), TRS((0, bi.ZEMIN_Y + 0.02 + h, 0)), TABAN_SU)
    a = bi.DONGU_A[3] + 0.9
    sp = np.array([math.cos(a) * 16.5, bi.ZEMIN_Y + 0.03, math.sin(a) * 16.5])
    S.add(BOX, TRS(tuple(sp), s=(3.0, 0.08, 3.0)), bi.IZGARA)                                    # havuzcuk izgarasi
    S.add(BOX, TRS(tuple(sp + np.array([0, -0.6, 0])), s=(3.2, 1.1, 3.2)), bi.BETON_KOYU)
    if akis_k > 0:
        rng = np.random.default_rng(4)
        for i in range(140):
            ph = (rng.uniform() + t * 0.18) % 1.0
            r0 = rng.uniform(8.0, 18.0)
            a0 = rng.uniform(0, 2 * math.pi)
            p = np.array([math.cos(a0) * r0, 0, math.sin(a0) * r0])
            q = p * (1 - ph) + sp * ph
            q[1] = bi.ZEMIN_Y + 0.12 + h
            S.particle(tuple(q), 0.1, (0.45, 0.85, 1.0, 0.8 * akis_k * min(1, ph * 6)), kind=0, add=True)
    return sp


def kabin(t, hiz=1.0, akis_on=1.0, poz=0.78, hl=0.0, kirik=0.0, enj=0.0, su_h=0.0, sump=0.0, donus=0.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.7, 0.5))
    S.sun_col = (0.9, 0.9, 0.95)
    S.amb, S.env = 0.34, 0.26
    S.exposure = poz
    S.shadow_box = ((0, 10, 0), 24.0)
    _zemin(S)
    bi.birincil_devre(S, t=t * hiz)
    for k in range(4):
        akumulator(S, k, hl=hl)
    if akis_on > 0:
        akis(S, t, hiz=hiz)
    kirik_jet(S, t, kirik)
    enjeksiyon(S, t, k=enj)
    sp = taban_suyu(S, t, su_h, sump)
    if donus > 0:                                                         # havuzcuktan kaba geri donen su (RHR)
        P = bi.yumusak_yol([sp + np.array([0, 0.3, 0]), np.array([sp[0], bi.ZEMIN_Y + 1.2, sp[2]]),
                            np.array([0.0, bi.ZEMIN_Y + 1.2, 6.5]), np.array([0.0, bi.NOZ_Y - 1.0, 3.2])], 0.8)
        for i in range(16):
            s = (i / 16 + t * 0.4) % 1.0
            S.particle(tuple(bi.yol_noktasi(P, s)), 0.15, (0.45, 0.9, 1.0, 0.95 * donus), kind=0, add=True)
    for k in range(10):                                   # tavan projektorleri (kucuk isik kaynaklari)
        a = k * 2 * math.pi / 10 + 0.2
        p = (math.cos(a) * 17.5, 33.0, math.sin(a) * 17.5)
        S.add(SPH, TRS(p, s=0.3), Mat((0.9, 0.9, 0.85), 0.5, emi=(3.0, 2.9, 2.6)))
        S.light(p, 30.0, (1.0, 0.97, 0.9), 0.9)
    if kirik > 0:                                         # alarm lambalari (kucuk, donen amber)
        for k in range(3):
            a = k * 2.1 + 0.6
            p = (math.cos(a) * 19.0, 9.0, math.sin(a) * 19.0)
            on = 0.5 + 0.5 * math.sin(t * 7.0 + k)
            S.add(SPH, TRS(p, s=0.22), Mat((0.9, 0.5, 0.1), 0.5, emi=(3.0 * on, 1.6 * on, 0.3 * on)))
            S.light(p, 12.0, (1.0, 0.55, 0.15), 0.6 * on)
    return S


def AKC(k=0):
    return ak_taban(k) + np.array([0, AK_H * 0.5, 0])


# ----------------------------------------------------------------- atolye odalari (pompa, dizel, kesitli akumulator)
DUVAR_A = Mat(srgb((104, 106, 108)), 0.93, 0.0, pat="beton", scale=0.3)
POMPA_BOYA = Mat(srgb((64, 96, 132)), 0.55, 0.25, pat="boya", scale=1.0)
DIZEL_BOYA = Mat(srgb((150, 128, 70)), 0.6, 0.2, pat="boya", scale=1.0)
JEN_BOYA = Mat(srgb((92, 100, 108)), 0.55, 0.3, pat="boya", scale=1.0)
CELIK_K = Mat(srgb((70, 72, 76)), 0.55, 0.8, pat="fircali", scale=1.0)


def oda(S, poz=0.8, w=40, d=40, h=14.0):
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.4, 0.75, 0.55))
    S.sun_col = (0.95, 0.95, 1.0)
    S.amb, S.env = 0.36, 0.28
    S.exposure = poz
    S.shadow_box = ((0, 3, 0), 12.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(w, 0.1, d)), ZEMIN_MAT)
    S.add(BOX, TRS((0, h / 2, -8), s=(w, h, 0.6)), DUVAR_A)
    S.add(BOX, TRS((-10, h / 2, 0), s=(0.6, h, d)), DUVAR_A)
    S.add(BOX, TRS((0, 0.02, 2.6), s=(w, 0.04, 0.12)), Mat(srgb((170, 150, 60)), 0.8, 0.0, pat="boya", scale=2))   # yer cizgisi
    for k in range(5):                                    # tavan lambalari
        p = (-6 + k * 4.0, h - 1.0, -2.0)
        S.add(BOX, TRS(p, s=(1.6, 0.1, 0.5)), Mat((0.9, 0.9, 0.9), 0.5, emi=(2.2, 2.2, 2.1)))
        S.light(p, 20.0, (1.0, 0.98, 0.94), 0.9)


def yatay_pompa(S, T, t=0.0, calisiyor=True):
    """acil sogutma pompasi (yatay): kaide, motor (kanatli), kaplin korumasi, salyangoz govde, emis/basma."""
    S.add(BOX, T @ TRS((0.2, 0.18, 0), s=(5.0, 0.36, 1.6)), CELIK_K)
    S.add(CYL, T @ TRS((-1.0, 1.05, 0), rz(math.pi / 2), (0.62, 2.2, 0.62)), POMPA_BOYA)                  # motor
    for i in range(9):
        S.add(("motor_kanat", lambda: m_torus(1.0, 0.035, 40, 6)), T @ TRS((-1.9 + i * 0.22, 1.05, 0), rz(math.pi / 2), 0.64), POMPA_BOYA)
    S.add(CYL, T @ TRS((-2.2, 1.05, 0), rz(math.pi / 2), (0.5, 0.25, 0.5)), CELIK_K)                     # fan kapagi
    S.add(BOX, T @ TRS((-1.0, 0.55, 0), s=(1.8, 0.4, 1.0)), POMPA_BOYA)                                   # motor ayagi
    S.add(BOX, T @ TRS((0.55, 1.05, 0), s=(0.8, 0.7, 0.7)), Mat(srgb((196, 150, 40)), 0.6, 0.2, pat="boya"))   # kaplin korumasi
    S.add(CYL, T @ TRS((1.7, 1.05, 0), rz(math.pi / 2), (0.85, 0.75, 0.85)), POMPA_BOYA)                 # salyangoz
    S.add(CYL, T @ TRS((1.7, 0.45, 0), s=(0.5, 0.5, 0.5)), CELIK_K)
    S.add(CYL, T @ TRS((2.6, 1.05, 0), rz(math.pi / 2), (0.32, 1.0, 0.32)), bi.CELIK)                    # emis
    S.add(CYL, T @ TRS((1.7, 2.4, 0), s=(0.26, 1.9, 0.26)), bi.CELIK)                                    # basma (yukari)
    bi.vana(S, T @ TRS((1.7, 3.0, 0.0), rz(math.pi / 2)), s=1.2, teker=True)
    led = (0.2, 2.6, 0.5) if calisiyor else (2.2, 0.3, 0.2)
    S.add(BOX, T @ TRS((-1.0, 1.85, 0), s=(0.3, 0.12, 0.3)), Mat((0.1, 0.1, 0.1), 0.5, emi=led))         # durum lambasi
    if calisiyor:                                                                                        # donen mil isareti
        a = t * 30.0
        S.add(BOX, T @ TRS((0.55, 1.05, 0), rx(a), (1.0, 0.08, 0.5)), CELIK_K)


PMP_T = [TRS((0.0, 0.0, -2.2)), TRS((0.0, 0.0, 2.2))]


def pompa_odasi(t, iki_calisir=True, poz=0.8, calisir=True):
    S = Sahne()
    oda(S, poz)
    for i, T in enumerate(PMP_T):
        yatay_pompa(S, T, t, calisiyor=calisir and (i == 0 or iki_calisir))
    bi.boru(S, "pmp_ana", [(1.7, 3.3, -2.2), (1.7, 5.2, -2.2), (1.7, 5.2, 2.2), (1.7, 3.3, 2.2)], 0.26, bi.CELIK, rr=0.5)
    bi.boru(S, "pmp_cikis", [(1.7, 5.2, 0.0), (1.7, 7.5, 0.0), (-9.6, 7.5, 0.0)], 0.32, bi.CELIK, rr=0.8)
    bi.boru(S, "pmp_emis", [(3.1, 1.05, -2.2), (4.6, 1.05, -2.2), (4.6, 1.05, 2.2), (3.1, 1.05, 2.2)], 0.32, bi.CELIK, rr=0.5)
    santral.human(S, TRS((-3.4, 0.0, 4.6), ry(0.6)), col=srgb((60, 90, 140)))
    return S


def dizel(S, T, t=0.0, calisiyor=1.0):
    """acil dizel jenerator: kizak, V motor blogu, silindir kapaklari, volan, jenerator, kontrol panosu, egzoz."""
    S.add(BOX, T @ TRS((0, 0.25, 0), s=(10.5, 0.5, 2.8)), CELIK_K)
    S.add(BOX, T @ TRS((-1.6, 1.55, 0), s=(5.6, 2.1, 2.0)), DIZEL_BOYA)                                   # blok
    for s in (-1, 1):                                                                                   # V silindir sirasi
        for i in range(8):
            x = -4.0 + i * 0.68
            S.add(BOX, T @ TRS((x, 2.85, s * 0.62), rx(s * 0.5), (0.55, 0.5, 0.62)), DIZEL_BOYA)
            S.add(BOX, T @ TRS((x, 3.15, s * 0.78), rx(s * 0.5), (0.45, 0.14, 0.5)), CELIK_K)
    S.add(CYL, T @ TRS((-1.6, 3.4, 0), rz(math.pi / 2), (0.28, 5.4, 0.28)), CELIK_K)                     # emme manifoldu
    S.add(CYL, T @ TRS((1.55, 1.5, 0), rz(math.pi / 2), (1.15, 0.5, 1.15)), CELIK_K)                     # volan muhafazasi
    if calisiyor > 0:
        a = t * 20.0 * calisiyor
        S.add(BOX, T @ TRS((1.82, 1.5, 0), rx(a), (0.06, 2.0, 0.2)), Mat(srgb((200, 180, 60)), 0.6, 0.2))
    S.add(CYL, T @ TRS((3.4, 1.6, 0), rz(math.pi / 2), (1.3, 3.0, 1.3)), JEN_BOYA)                         # jenerator
    for i in range(6):
        S.add(("jen_kanat", lambda: m_torus(1.0, 0.04, 48, 6)), T @ TRS((2.2 + i * 0.48, 1.6, 0), rz(math.pi / 2), 1.32), JEN_BOYA)
    S.add(BOX, T @ TRS((4.6, 3.2, 0), s=(1.0, 0.8, 1.2)), JEN_BOYA)                                       # klemens kutusu
    S.add(CYL, T @ TRS((-3.2, 5.6, 0), s=(0.42, 4.6, 0.42)), CELIK_K)                                     # egzoz
    S.add(CYL, T @ TRS((-3.2, 4.1, 0), s=(0.6, 1.2, 0.6)), Mat(srgb((120, 120, 118)), 0.8, 0.1, pat="beton", scale=1.5))
    on = calisiyor
    S.add(BOX, T @ TRS((6.8, 1.2, 1.6), s=(1.2, 2.4, 0.7)), Mat(srgb((180, 184, 188)), 0.6, 0.2, pat="boya"))  # pano
    for i in range(3):
        col = (0.2 * on + 0.6 * (1 - on), 2.4 * on + 0.1, 0.4 * on)
        S.add(SPH, T @ TRS((6.5 + i * 0.3, 1.9, 1.98), s=0.06), Mat((0.1, 0.1, 0.1), 0.5, emi=col))


def dizel_odasi(t, calisiyor=1.0, poz=0.8):
    S = Sahne()
    oda(S, poz, h=12.0)
    dizel(S, TRS((0.0, 0.0, 0.0)), t, calisiyor)
    santral.human(S, TRS((5.6, 0.0, 4.2), ry(2.4)), col=srgb((60, 90, 140)))
    return S


AK_KESIT_T = TRS((0.0, 1.4, 0.0))


def ak_kesit(S, t, lev, akis_k=0.0):
    T = AK_KESIT_T
    S.add(("ak_kabuk_kesit", lambda: bi.m_kabuk(AK_PROF, 0.09, math.pi, 2 * math.pi, 64)), T, AK_BOYA)
    S.add(("ak_kesit_ic", lambda: bi.m_kabuk([(r - 0.09, y) for (r, y) in AK_PROF], 0.02, math.pi, 2 * math.pi, 64)), T, bi.CELIK_IC)
    y0, y1 = -AK_R * 0.62 + 0.25, AK_H + AK_R * 0.62 - 0.25
    yl = y0 + (y1 - y0) * lev
    # alt kafadaki su: kabugun ic yuzunu izleyen acik ust agizli donel yuzey (kafadan disari tasmaz), ustu silindir
    S.add(("ak_su_kafa", lambda: m_lathe([(0.0, -AK_R * 0.62 + 0.12)] +
                                         [((AK_R - 0.13) * math.sin(a), -(AK_R * 0.62 - 0.12) * math.cos(a))
                                          for a in np.linspace(0.12, math.pi / 2, 12)], 64)), T, SU_K)
    S.add(CYL, T @ TRS((0, yl / 2, -0.02), s=(AK_R - 0.13, max(yl, 0.02), AK_R - 0.13)), SU_K)
    S.add(CYL, T @ TRS((0, yl, -0.02), s=(AK_R - 0.13, 0.02, AK_R - 0.13)), SU_UST)
    rng = np.random.default_rng(3)                                                    # azot: titreyen gaz molekulleri
    for i in range(90):
        a = rng.uniform(math.pi, 2 * math.pi)
        r = rng.uniform(0.1, AK_R - 0.25)
        y = yl + 0.15 + ((rng.uniform() + 0.07 * math.sin(t * 3 + i)) % 1.0) * (y1 - yl - 0.2)
        p = T @ np.array([math.cos(a) * r + 0.05 * math.sin(t * 9 + i), y, math.sin(a) * r, 1.0])
        S.particle(tuple(p[:3]), 0.05, (0.85, 0.9, 1.0, 0.8), kind=0, add=True)
    S.add(CYL, T @ TRS((0, y1 + 0.6, 0), s=(0.16, 0.9, 0.16)), bi.CELIK)                                  # azot baglantisi
    bi.boru(S, "akk_cikis", [(0.0, -AK_R * 0.62 - 0.05, 0.0), (0.0, -1.45, 0.0), (2.0, -1.45, 0.0), (8.0, -1.45, 0.0)], 0.2, bi.CELIK, T=T, rr=0.5)
    bi.vana(S, T @ TRS((4.0, -1.45, 0.0)), s=1.4, teker=False, aktuator=True)                              # cek valf (yerel)
    for b in range(4):
        aa = b * math.pi / 2 + 0.4
        S.add(BOX, T @ TRS((math.cos(aa) * AK_R * 0.8, -1.0, math.sin(aa) * AK_R * 0.8), s=(0.25, 1.0, 0.25)), bi.CELIK)
    if akis_k > 0:
        P = np.array([(0.0, y0 + 0.2, 0.0), (0.0, -1.45, 0.0), (8.0, -1.45, 0.0)])
        P = bi.yumusak_yol(P, 0.5)
        for i in range(26):
            s = (i / 26 + t * 0.6) % 1.0
            p = T @ np.array([*bi.yol_noktasi(P, s), 1.0])
            S.particle(tuple(p[:3] + np.array([0, 0.25, 0.25])), 0.09, (0.45, 0.9, 1.0, 0.95 * akis_k), kind=0, add=True)
        for i in range(40):                                                            # tank icinde asagi akan su
            a = rng.uniform(math.pi, 2 * math.pi)
            r = rng.uniform(0.05, 0.6)
            y = y0 + ((rng.uniform() - t * 0.5) % 1.0) * (yl - y0)
            p = T @ np.array([math.cos(a) * r, y, math.sin(a) * r, 1.0])
            S.particle(tuple(p[:3]), 0.045, (0.55, 0.9, 1.0, 0.7 * akis_k), kind=0, add=True)


def ak_odasi(t, lev=0.64, poz=0.8, akis_k=0.0):
    S = Sahne()
    oda(S, poz)
    ak_kesit(S, t, lev, akis_k)
    santral.human(S, TRS((-3.2, 0.0, 2.6), ry(0.5)), col=srgb((60, 90, 140)))
    return S




HALKA_Y = 30.0
HALKA_R = (7.5, 13.5)
DAMLA = Mat(srgb((150, 170, 180)), 0.5, 0.6, pat="fircali", scale=1.0)


def halkalar(S):
    for r in HALKA_R:
        S.add(("sprey_halka_%d" % int(r * 10), lambda r=r: m_torus(1.0, 0.16 / r, 96, 10)), TRS((0, HALKA_Y, 0), s=r), bi.CELIK)
        n = int(r * 3.2)
        for i in range(n):
            a = 2 * math.pi * i / n
            S.add(CYL_LO, TRS((math.cos(a) * r, HALKA_Y - 0.25, math.sin(a) * r), s=(0.07, 0.3, 0.07)), bi.CELIK)
    for k in range(4):                                         # halka destek kollari
        a = k * math.pi / 2 + 0.3
        S.add(CYL_LO, align((math.cos(a) * 7.5, HALKA_Y, math.sin(a) * 7.5), (math.cos(a) * 20.5, HALKA_Y + 1.5, math.sin(a) * 20.5), 0.1), bi.CELIK)
    bi.boru(S, "sprey_besleme", [(20.6, HALKA_Y + 0.0, 0.0), (13.5, HALKA_Y, 0.0)], 0.22, bi.CELIK, rr=0.5)


def damlalar(S, t, k):
    if k <= 0:
        return
    rng = np.random.default_rng(21)
    n = int(Q(900, 2400))
    for i in range(n):
        r = HALKA_R[i % 2] + rng.normal(0, 0.25) + 0.0
        a = rng.uniform(0, 2 * math.pi)
        ph = (rng.uniform() + t * 0.55) % 1.0
        sp = ph * 3.2                                           # koni seklinde yayilma
        x = math.cos(a) * (r + rng.normal(0, 1.0) * sp)
        z = math.sin(a) * (r + rng.normal(0, 1.0) * sp)
        y = HALKA_Y - 0.4 - ph * (HALKA_Y - bi.ZEMIN_Y - 0.6)
        for j in range(6):                                      # dusen damla: kisa dikey iz
            S.particle((x, y + 0.032 * j, z), 0.042, (0.74, 0.88, 1.0, (0.6 - 0.08 * j) * k * min(1.0, ph * 8)), kind=0, add=False)


def buhar_hacim(S, t, k):
    if k <= 0.01:
        return
    rng = np.random.default_rng(33)
    n = int(Q(160, 300))
    for i in range(n):
        r = math.sqrt(rng.uniform()) * 18.5
        a = rng.uniform(0, 2 * math.pi) + t * 0.05
        y = rng.uniform(bi.ZEMIN_Y + 1.0, 32.0) + math.sin(t * 0.7 + i) * 0.6
        S.particle((math.cos(a) * r, y, math.sin(a) * r), Q(4.2, 3.2), (0.82, 0.84, 0.86, 0.17 * k), kind=1,
                   seed=i * 0.53, rot=i * 1.1 + t * 0.1)


def kabin2(t, sprey=0.0, buhar=0.0, kirik=0.0, su_h=0.0, sump=0.0, donus=0.0, poz=0.78, hiz=0.4):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.7, 0.5))
    S.sun_col = (0.9, 0.9, 0.95)
    S.amb, S.env = 0.34, 0.26
    S.exposure = poz
    S.shadow_box = ((0, 10, 0), 24.0)
    _zemin(S)
    bi.birincil_devre(S, t=t * hiz)
    for k in range(4):
        akumulator(S, k)
    halkalar(S)
    kirik_jet(S, t, kirik)
    sp = taban_suyu(S, t, su_h, sump)
    damlalar(S, t, sprey)
    buhar_hacim(S, t, buhar)
    if donus > 0:                                     # havuzcuktan sprey halkalarina geri basilan su
        Q0 = [sp + np.array([0, 0.3, 0]), np.array([sp[0], bi.ZEMIN_Y + 1.0, sp[2]]),
              np.array([20.0, bi.ZEMIN_Y + 1.0, 0.0]), np.array([20.0, HALKA_Y, 0.0])]
        bi.boru(S, "donus_sprey", Q0, 0.22, bi.CELIK, rr=1.0)
        P = bi.yumusak_yol(Q0, 1.0)
        for i in range(22):
            s = (i / 22 + t * 0.35) % 1.0
            S.particle(tuple(bi.yol_noktasi(P, s) + np.array([0, 0.3, 0])), 0.18, (0.45, 0.9, 1.0, 0.95 * donus), kind=0, add=True)
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.2
        p = (math.cos(a) * 17.5, 33.0, math.sin(a) * 17.5)
        S.add(SPH, TRS(p, s=0.3), Mat((0.9, 0.9, 0.85), 0.5, emi=(3.0, 2.9, 2.6)))
        S.light(p, 30.0, (1.0, 0.97, 0.9), 0.9)
    return S


# ----------------------------------------------------------------- kesitli kabin duvari: beton + celik astar
BETON_K = Mat(srgb((120, 118, 112)), 0.95, 0.0, pat="beton", scale=0.5)
ASTAR = Mat(srgb((178, 182, 188)), 0.45, 0.5, pat="fircali", scale=1.5)
CATLAK = Mat(srgb((20, 20, 22)), 1.0, 0.0)


def duvar_sahne(t, gaz=1.0, poz=0.8):
    S = Sahne()
    oda(S, poz)
    # duvar parcasi: ic yuz x=0 (celik astar), beton x 0..3.6, yukseklik 7, derinlik 6 (on kesit z=+3)
    S.add(BOX, TRS((1.8 + 0.1, 3.5, 0.0), s=(3.6, 7.0, 6.0)), BETON_K)
    S.add(BOX, TRS((0.0, 3.5, 0.0), s=(0.14, 7.0, 6.02)), ASTAR)
    for j in range(5):                                      # astar kaynak dikisleri
        S.add(BOX, TRS((-0.005, 0.6 + j * 1.45, 0.0), s=(0.03, 0.06, 6.0)), bi.CELIK)
    for j in range(8):                                      # donati kesitleri (on yuz)
        for i in range(3):
            S.add(CYL_LO, TRS((0.6 + i * 1.2, 0.6 + j * 0.85, 3.0), rx(math.pi / 2), (0.07, 0.04, 0.07)), bi.CELIK)
    if gaz > 0:                                             # gaz molekulleri: kabin icinden duvara gelir, astarda geri seker
        rng = np.random.default_rng(8)
        for i in range(120):
            ph = (rng.uniform() + t * 0.35) % 1.0
            y, z = rng.uniform(0.5, 6.6), rng.uniform(-2.8, 2.8)
            d = 1.0 - abs(2 * ph - 1.0)                     # 0 -> 1 (astara deger) -> 0
            x = -0.12 - (1.0 - d) * 4.5
            S.particle((x, y + math.sin(t * 2 + i) * 0.1, z), 0.06, (1.0, 0.62, 0.25, 0.9 * gaz), kind=0, add=True)
    santral.human(S, TRS((-3.5, 0.0, 3.0), ry(0.9)), col=srgb((60, 90, 140)))
    return S




# ----------------------------------------------------------------- olcekler (kaynak: mil -> m)
MI = 1609.34
R_DUMAN = 10 * MI          # plume exposure pathway EPZ
R_GIDA = 50 * MI           # ingestion pathway EPZ
R_HALKA = 2 * MI           # genel acil durumda en az bosaltilan halka
R_ANAHTAR = 5 * MI         # ruzgar yonundeki bolge
YARI_ACI = math.radians(34)                     # "directly downwind and slightly to either side" (temsili genislik)
RUZGAR = np.array([math.sin(0.62), -math.cos(0.62)])   # xz: kuzeydogu (ekranda sag-ust)

# ----------------------------------------------------------------- genis arazi (harita olcegi, metre)
H_ZEMIN = Mat(srgb((40, 52, 34)), 1.0, 0.0)        # cit/yesil sinir (yamalar arasi)
PALET = {
    "orman": [Mat(srgb(c), 1.0, 0.0) for c in ((30, 46, 30), (34, 50, 32), (28, 42, 30))],
    "cayir": [Mat(srgb(c), 1.0, 0.0) for c in ((70, 88, 50), (78, 94, 52), (64, 82, 46))],
    "tarla": [Mat(srgb(c), 1.0, 0.0) for c in ((112, 100, 74), (126, 116, 82), (98, 90, 66), (132, 124, 90))],
    "ekin": [Mat(srgb(c), 1.0, 0.0) for c in ((96, 104, 58), (108, 112, 64))],
    "kasaba": [Mat(srgb(c), 1.0, 0.0) for c in ((104, 100, 96), (92, 90, 88))],
}
SU_H = Mat(srgb((30, 48, 66)), 0.85, 0.0)
YOL_H = Mat(srgb((88, 86, 84)), 1.0, 0.0)
KASABALAR = [(-21000, -9000, 2600), (14000, 23000, 2000), (36000, -40000, 3800), (-52000, 31000, 4200),
             (6000, -27000, 1500), (-30000, -58000, 3000), (63000, 12000, 3500), (-8000, 56000, 2600),
             (27000, 7000, 1300), (-44000, -22000, 1700), (88000, -70000, 4500), (-90000, 80000, 4000)]
GOLLER = [(-34000, 14000, 5200, 2600, 0.5), (48000, 30000, 3800, 2100, -0.4), (-62000, -46000, 6000, 3000, 0.2)]


def _nehir():
    pts = []
    for k in range(80):
        s = -130000 + k * 3300
        pts.append((s, 9000 * math.sin(s / 21000.0) + 4000 * math.sin(s / 7300.0 + 1.0) + 6000))
    return pts


NEHIR = _nehir()


def _tur(x, z):
    """hucre turu: kasaba > orman/cayir/tarla (gurultu)."""
    for (cx, cz, r) in KASABALAR:
        d = math.hypot(x - cx, z - cz)
        if d < r * (0.7 + 0.5 * CV.vnoise(x / 900.0, z / 900.0, 9)):
            return "kasaba"
    n = float(CV.fbm(x / 9000.0, z / 9000.0, 4, oct=4))
    m = float(CV.vnoise(x / 2500.0, z / 2500.0, 6))
    if n > 0.62:
        return "orman"
    if n > 0.55:
        return "cayir"
    return "ekin" if m > 0.62 else ("tarla" if m > 0.3 else "cayir")


def _quad(x0, z0, x1, z1, y):
    p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    return [(*p[i], 0.0, 1.0, 0.0) for i in (0, 2, 1, 0, 3, 2)]


_ARAZI = {}


def _parseller(rng, x0, z0, c, tur):
    """bir hucreyi duzensiz tarla parsellerine boler (orman/kasaba bolunmez)."""
    if tur in ("orman", "kasaba"):
        return [(x0, z0, x0 + c, z0 + c, tur)]
    out = []
    if rng.random() < 0.5:                                  # x yonunde seritler
        n = int(rng.integers(1, 4))
        cuts = np.sort(rng.uniform(0.15, 0.85, n - 1)) if n > 1 else []
        e = [0.0, *cuts, 1.0]
        for k in range(n):
            out.append((x0 + e[k] * c, z0, x0 + e[k + 1] * c, z0 + c, tur if k == 0 else _yan_tur(rng, tur)))
    else:
        n = int(rng.integers(1, 4))
        cuts = np.sort(rng.uniform(0.15, 0.85, n - 1)) if n > 1 else []
        e = [0.0, *cuts, 1.0]
        for k in range(n):
            out.append((x0, z0 + e[k] * c, x0 + c, z0 + e[k + 1] * c, tur if k == 0 else _yan_tur(rng, tur)))
    return out


def _yan_tur(rng, tur):
    return ["tarla", "ekin", "cayir"][int(rng.integers(3))] if rng.random() < 0.6 else tur


def _arazi():
    if _ARAZI:
        return _ARAZI
    rng = np.random.default_rng(11)
    groups = {}

    def ekle(x, z, c):
        tur = _tur(x, z)
        for (a0, b0, a1, b1, tt) in _parseller(rng, x - c / 2, z - c / 2, c, tur):
            k = (tt, int(rng.integers(len(PALET[tt]))))
            g = 0.0 if tt in ("orman", "kasaba") else min(10.0, c * 0.012)
            groups.setdefault(k, []).extend(_quad(a0 + g, b0 + g, a1 - g, b1 - g, 0.0))

    c = 700.0                                            # ic bolge: 700 m hucre, 1-3 parsel (+- 28 km)
    n = int(28000 / c)
    for i in range(-n, n):
        for j in range(-n, n):
            if abs(i * c + c / 2) < 900 and abs(j * c + c / 2) < 900:
                continue                                 # santral sahasi ayri
            ekle(i * c + c / 2, j * c + c / 2, c)
    c2 = 2800.0                                          # dis bolge (+- 134 km)
    m = int(134400 / c2)
    for i in range(-m, m):
        for j in range(-m, m):
            x, z = i * c2 + c2 / 2, j * c2 + c2 / 2
            if abs(x) < 28000 and abs(z) < 28000:
                continue
            ekle(x, z, c2)
    for k, tri in groups.items():
        arr = np.array(tri, np.float32)
        _ARAZI[k] = (("harita2_%s_%d" % k, lambda a=arr: a), PALET[k[0]][k[1]])

    def serit(pts, w, y):
        out = []
        for (a, b) in zip(pts[:-1], pts[1:]):
            a, b = np.array(a, float), np.array(b, float)
            d = b - a
            nrm = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-6) * w / 2
            q = [a + nrm, b + nrm, b - nrm, a - nrm]
            for i in (0, 2, 1, 0, 3, 2):
                out.append((q[i][0], y, q[i][1], 0.0, 1.0, 0.0))
        return out

    def kivrik(p, q, amp, seed):
        """p -> q arasinda gurultuyle kivrilan yol."""
        pts = []
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        nrm = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-6)
        for s in np.linspace(0, 1, 40):
            off = amp * math.sin(math.pi * s) * (float(CV.fbm(s * 3.0, seed, 5, oct=3)) - 0.5) * 2
            pts.append(tuple(p + d * s + nrm * off))
        return pts

    _ARAZI["nehir"] = (("harita2_nehir", lambda: np.array(serit(NEHIR, 380, 2.0), np.float32)), SU_H)
    yollar = []
    K = KASABALAR
    ciftler = [(0, 4), (0, 9), (4, 1), (1, 8), (8, 6), (5, 9), (2, 4), (3, 0), (7, 1), (6, 10), (3, 11), (5, 2)]
    for n_, (i, j) in enumerate(ciftler):
        yollar += serit(kivrik(K[i][:2], K[j][:2], 0.12 * math.hypot(K[i][0] - K[j][0], K[i][1] - K[j][1]), n_ * 3.7),
                        70, 3.0)
    yollar += serit(kivrik((0, 300), (27000 * 0.5, 7000 * 0.5 + 2600), 1500, 9.1) + kivrik((13500, 6100), K[8][:2], 800, 2.2),
                    60, 3.0)                                                         # santral giris yolu
    yollar += serit(kivrik((-134000, -15000), (134000, 26000), 9000, 4.4), 90, 3.0)  # otoyol
    _ARAZI["yol"] = (("harita2_yol", lambda a=np.array(yollar, np.float32): a), YOL_H)
    return _ARAZI


DISK = ("disk64", lambda: m_lathe([(0.0, 0.0), (1.0, 0.0)], 64))


def harita_sahne(t, duman=0.0, duman_t0=0.0):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((0.55, 0.6, 0.3))
    S.sun_col = (2.2, 2.05, 1.85)
    S.sky_zen = (0.10, 0.20, 0.46)
    S.sky_hor = (0.42, 0.50, 0.62)
    S.clouds = 0.0
    S.sun_disk = 0.0
    S.amb = 0.95
    S.exposure = 0.9
    S.bloom, S.bloom_th = 0.15, 3.0
    S.fog = (2.5e-6, 0.0, 0.0, 0.35)
    S.fog_col = (0.46, 0.54, 0.66)
    S.shadow = False
    S.ssao = 0.0
    S.add(BOX, TRS((0, -6, 0), s=(900000, 2, 900000)), Mat(srgb((74, 88, 56)), 1.0, 0.0))
    for k, (mesh, mat) in _arazi().items():
        S.add(mesh, np.eye(4), mat)
    for (cx, cz, a, b, r) in GOLLER:
        S.add(DISK, TRS((cx, 1.5, cz), ry(r), s=(a, 1, b)), SU_H)
    S.add(DISK, TRS((-330, 1.5, -120), s=(210, 1, 320)), SU_H)                         # santral sogutma golu
    # santral sahasi (kucuk olcekte gorunur: kubbe, kule, binalar, saha zemini)
    S.add(DISK, TRS((0, 0.5, 0), s=(900, 1, 900)), H_ZEMIN.but(col=srgb((58, 70, 44))))
    S.add(BOX, TRS((15, 0.6, 0), s=(300, 0.4, 220)), ZEMIN_MAT)
    santral.containment_pwr(S, np.eye(4))
    santral.building(S, TRS((52, 0, -2)), 58, 34, 38, santral.PANEL)
    santral.building(S, TRS((0, 0, -34)), 40, 22, 24, santral.PANEL_BEJ)
    santral.cooling_tower(S, TRS((-40, 0, -190)), steam=None)
    if duman > 0:
        sizinti(S, t - duman_t0, duman)
    return S


def sizinti(S, u, a):
    """ruzgarla giden, genisleyip seyrelen sizinti bulutu (parcacik). u: baslangictan beri sn."""
    rng = np.random.default_rng(21)
    n = 900 if Q2 else 380
    L = min(1.0, 0.25 + u / 4.0) * 20000.0                 # bulutun ucu (m), zamanla uzar
    d3 = np.array([RUZGAR[0], 0.0, RUZGAR[1]])
    yan = np.array([-RUZGAR[1], 0.0, RUZGAR[0]])
    for k in range(n):
        ph = (k / n + u * 0.05) % 1.0
        s = ph * L
        w = 200 + 0.16 * s
        p = d3 * s + yan * rng.normal(0, 0.45) * w + np.array([0, 120 + 0.02 * s * rng.uniform(0.3, 1.0), 0])
        size = 260 + 0.13 * s
        al = a * 0.16 * (1 - ph) ** 2.6 * min(1.0, ph * 12)
        S.particle(tuple(p), size * (0.8 if Q2 else 1.0), (0.96, 0.9, 0.78, al), kind=1, seed=k * 0.37, rot=k * 1.3)


def hcam(dist, yaw, pitch, fov=40, tgt=(0, 0, 0)):
    """harita kamerasi: tgt cevresinde yaw (0: guneyden kuzeye bakar), pitch (yere gore egim)."""
    c = np.array(tgt, float)
    eye = c + np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)]) * dist
    return Cam(tuple(eye), tuple(c), fov=fov, near=max(20.0, dist * 0.01), far=max(400000.0, dist * 3))
