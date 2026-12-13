#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktorun 4 acil sogutma sisteminden hangisi elektriksiz calisir?
(hangi-acil-sogutma-sistemi-elektriksiz-calisir.mp4), 1080x1920, KALITE=2 (60 fps). 2026-12-13 yerel Shorts gorevi
(Bolum 8: guvenlik katmanlari, acil kalp sogutma sistemleri).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.2). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/hangi-acil-sogutma-sistemi-elektriksiz-calisir.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynak (2026-12-13 acilip okundu): ABD NRC, Reactor Concepts Manual, bolum 4 "Pressurized Water Reactor Systems",
s. 4-24: "There are two purposes of the emergency core cooling systems (ECCS). The first is to provide core cooling to
minimize fuel damage following a loss of coolant accident. This is accomplished by the injection of large amounts of
cool, borated water into the reactor coolant system. The second is to provide extra neutron poisons to ensure the
reactor remains shutdown ... This water source is called the refueling water storage tank (RWST)." "... the emergency
core cooling systems consist of four separate systems ... the high pressure injection (or charging) system, the
intermediate pressure injection system, the cold leg accumulators, and the low pressure injection system (residual
heat removal). Even though the diagram shows only one pump in each system, there are actually two, each of which is
capable of providing sufficient flow. Also, these systems must be able to operate when the normal supply of power is
lost to the plant. For this reason, these systems are powered from the plant emergency (diesel generators) power
system." "The cold leg accumulators do not require electrical power to operate. These tanks contain large amounts of
borated water with a pressurized nitrogen gas bubble in the top. If the pressure of the primary system drops low
enough, the nitrogen will force the borated water out of the tank and into the reactor coolant system." "... the
residual heat removal system has a feature that allows it to take water from the containment sump, pump it through
the residual heat removal system heat exchanger for cooling, and then send the cooled water back to the reactor ...
used when the refueling water storage tank goes empty after a large primary system break." s. 4-28: "... not all have
an intermediate pressure injection system." (bu yuzden seste "Bu reaktorde dort ...")
Gorsel: koruma kabi icinde dort donguluk birincil devre (../uzun_3d/modeller/birincil.py) + her donguye bir akumulator
tanki ve soguk bacaga baglanan enjeksiyon hatti; soguk bacak kirigi (buhar/su jeti); santral dis plani ve buyuk su
tanki (render_sogutma_kulesi_3d, cevre dolu); su alti yakit demeti (render_basinc_kaynama_3d.sh_b1); acil sogutma
pompa odasi (iki yatay pompa); acil dizel jenerator odasi; kesitli akumulator (bor katkili su + basincli azot, seviye
duser, su cek valften cikar); kabin tabaninda toplanan su ve havuzcuk (sump). Logo/marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_akumulator_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_basinc_kaynama_3d as rb
import render_sogutma_kulesi_3d as sk
import birincil as bi
import santral
from altyazi_kelime import Altyazi

NAME = "hangi-acil-sogutma-sistemi-elektriksiz-calisir"
TOTAL = float(os.environ.get("TOTAL_SN", "58.0"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS, encoding="utf-8"))["words"]


def _tr(x):
    return x.replace("İ", "i").replace("I", "ı").lower()


def zt(txt, n=1):
    k = 0
    for w in _W:
        if _tr(w["text"].rstrip(".,;:!?")) == _tr(txt):
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(ama=zt("ama"), amerikan=zt("Amerikan"), boru=zt("boru"), kacar=zt("kaçar"), oan=zt("O"),
         tanktan=zt("tanktan"), bor=zt("Bor", 2), kapali=zt("kapalı"), bu_isi=zt("Bu", 2), yuksek=zt("Yüksek"),
         akumulator=zt("akümülatör"), pompali=zt("Pompalı"), her=zt("Her", 2), elektrik=zt("Elektrik", 2),
         dizel=zt("dizel"), peki=zt("Peki"), iclerinde=zt("İçlerinde"), tepelerinde=zt("tepelerinde"),
         reaktorun=zt("Reaktörün"), kendi=zt("kendiliğinden"), ne=zt("Ne"), buyuk_t=zt("Büyük", 3), koruma=zt("Koruma"),
         sogutulur=zt("soğutulur"), yeniden=zt("yeniden"),
         devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["elektrik", "kaçar", "bor", "nötronları", "dört", "akümülatör", "iki", "tek", "dizel", "akümülatörler", "azot",
         "kendiliğinden", "elektrik", "kaybolmaz", "reaktöre", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {}, son=END0)

kcam = rb.kcam

# ----------------------------------------------------------------- koruma kabi ici: dort dongu + akumulatorler
bi.BETON = Mat(srgb((108, 108, 104)), 0.95, 0.0, pat="beton", scale=0.35)
bi.BETON_KOYU = Mat(srgb((82, 82, 80)), 0.95, 0.0, pat="beton", scale=0.35)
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
    for i in range(160):
        ph = (rng.uniform() + t * 0.9) % 1.0
        d = out * (0.6 + ph * 7.5) + np.array([0, ph * 3.5 + rng.normal(0, 0.4) * ph * 2, 0]) + rng.normal(0, 0.5, 3) * ph * 2.0
        sz = 0.25 + ph * 1.6
        S.particle(tuple(p0 + d), sz, (0.78, 0.8, 0.82, 0.32 * k * (1 - ph) ** 1.2), kind=1, seed=i * 0.37 + ph, rot=i * 1.3)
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


def kabin(t, cam, hiz=1.0, akis_on=1.0, poz=0.78, hl=0.0, kirik=0.0, enj=0.0, su_h=0.0, sump=0.0, donus=0.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.7, 0.5))
    S.sun_col = (0.9, 0.9, 0.95)
    S.amb, S.env = 0.34, 0.26
    S.exposure = poz
    S.shadow_box = ((0, 10, 0), 24.0)
    bi.kabin_ici_zemin(S)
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
    return ciz(S, cam, t)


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


def pompa_odasi(t, cam, iki_calisir=True, poz=0.8):
    S = Sahne()
    oda(S, poz)
    for i, T in enumerate(PMP_T):
        yatay_pompa(S, T, t, calisiyor=(i == 0 or iki_calisir))
    bi.boru(S, "pmp_ana", [(1.7, 4.3, -2.2), (1.7, 5.2, -2.2), (1.7, 5.2, 2.2), (1.7, 4.3, 2.2)], 0.26, bi.CELIK, rr=0.5)
    bi.boru(S, "pmp_cikis", [(1.7, 5.2, 0.0), (1.7, 7.5, 0.0), (-9.6, 7.5, 0.0)], 0.32, bi.CELIK, rr=0.8)
    bi.boru(S, "pmp_emis", [(3.1, 1.05, -2.2), (4.6, 1.05, -2.2), (4.6, 1.05, 2.2), (3.1, 1.05, 2.2)], 0.32, bi.CELIK, rr=0.5)
    santral.human(S, TRS((-3.4, 0.0, 4.6), ry(0.6)), col=srgb((60, 90, 140)))
    return ciz(S, cam, t)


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


def dizel_odasi(t, cam, calisiyor=1.0, poz=0.8):
    S = Sahne()
    oda(S, poz, h=12.0)
    dizel(S, TRS((0.0, 0.0, 0.0)), t, calisiyor)
    santral.human(S, TRS((5.6, 0.0, 4.2), ry(2.4)), col=srgb((60, 90, 140)))
    return ciz(S, cam, t)


AK_KESIT_T = TRS((0.0, 1.4, 0.0))


def seviye(t):
    """akumulator su seviyesi (0..1): basinc dusunce azot suyu iter."""
    return 0.64 - 0.36 * sm(clamp01((t - Z["reaktorun"] - 0.6) / 4.2))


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


def ak_odasi(t, cam, poz=0.8, akis_k=0.0):
    S = Sahne()
    oda(S, poz)
    ak_kesit(S, t, seviye(t), akis_k)
    santral.human(S, TRS((-3.2, 0.0, 2.6), ry(0.5)), col=srgb((60, 90, 140)))
    return ciz(S, cam, t)


def tcam(u, e0, e1, g0, g1, fov=46, dur=3.0):
    return kcam(u, e0, e1, g0, g1, fov, dur)


# ----------------------------------------------------------------- dis plan: buyuk su tanki (RWST)
RWST = np.array((95.0, 0.0, 30.0))


def dis(t, cam):
    return sk.dis_sahne(t, cam, poz=0.8)


def dcam(eye, tgt, fov=46):
    return sk.cam_at(np.array(eye, float), tuple(tgt), fov)


def dkcam(u, e0, e1, g, fov=44, dur=3.0):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    return dcam(e, g, fov)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def pol(a, r, y):
    return (math.cos(a) * r, y, math.sin(a) * r)


def AA(k):
    return bi.DONGU_A[k] + AK_DA


def sh_a1(u, t):        # acilis: kabin ici, akumulator tanki duvar boyunca (yan)
    c = AKC(0)
    return kabin(t, kcam(u, pol(AA(0) + 1.3, 17.6, 11.0), pol(AA(0) + 1.22, 17.4, 10.5), tuple(c), tuple(c + (0.0, 0.3, 0.0)), 54))


def sh_a2(u, t):        # ama biri elektrik istemez: tek akumulator, orta plan
    c = AKC(1)
    return kabin(t, kcam(u, pol(AA(1) - 1.0, 17.6, 9.0), pol(AA(1) - 0.94, 17.4, 8.6), tuple(c), tuple(c), 52), hl=0.4)


def sh_g1(u, t):        # NRC el kitabi: dort donguluk devre + dort akumulator, genis
    return kabin(t, kcam(u, (4.0, 36.0, 17.0), (5.5, 35.0, 16.0), (-1.0, 6.0, -1.0), (-1.0, 6.0, -1.0), 56), hl=0.5)


KA = bi.DONGU_A[KIRIK_K] + 0.45                 # jet yonu (aci)


def sh_k1(u, t):        # buyuk bir boru koparsa: soguk bacak kirigi, yukaridan yan
    p = kirik_nokta()
    out = np.array([math.cos(KA), 0.0, math.sin(KA)])
    g = p + out * 3.0 + np.array([0, 1.2, 0])
    return kabin(t, kcam(u, pol(KA + 0.95, 17.4, 18.0), pol(KA + 0.88, 17.2, 17.0), tuple(g), tuple(g), 52), kirik=1.0, hiz=1.6)


def sh_k2(u, t):        # su hizla kacar: kirik, genis aci (duvar dibinden)
    p = kirik_nokta()
    out = np.array([math.cos(KA), 0.0, math.sin(KA)])
    g = p + out * 3.0 + np.array([0, 1.0, 0])
    return kabin(t, kcam(u, pol(KA + 0.55, 17.4, 14.0), pol(KA + 0.48, 17.2, 13.2), tuple(g), tuple(g), 54), kirik=1.0, hiz=1.6)


def sh_t1(u, t):        # buyuk tank: santral dis plani, RWST on planda
    return dis(t, dkcam(u, RWST + (70.0, 26.0, 62.0), RWST + (62.0, 24.0, 56.0), (40.0, 14.0, 20.0), 44))


def sh_i1(u, t):        # soguk, bor katkili su basilir: enjeksiyon hatlari
    return kabin(t, kcam(u, pol(1.9, 16.5, 27.0), pol(1.8, 16.0, 26.0), (0.0, 4.0, 0.0), (0.0, 4.0, 0.0), 56), kirik=0.6, enj=1.0, hiz=0.6)


def sh_b1(u, t):        # bor notronlari yutar: su alti yakit demeti
    return rb.sh_b1(u, t)


def sh_d1(u, t):        # dort sistem: kabin genis, ust aci
    return kabin(t, kcam(u, (0.0, 37.0, -17.5), (1.4, 36.4, -17.0), (0.0, 6.0, 1.0), (0.0, 6.0, 1.0), 56), enj=0.6, hiz=0.4)


def sh_p1(u, t):        # yuksek, orta, dusuk basincli pompalar: pompa odasi genis
    return pompa_odasi(t, tcam(u, (9.5, 6.0, 12.5), (8.6, 5.6, 11.6), (0.5, 1.8, 0.0), (0.5, 1.8, 0.0), 48))


def sh_a3(u, t):        # bir de akumulator tanklari
    c = AKC(2)
    return kabin(t, kcam(u, pol(AA(2) + 1.12, 17.6, 10.5), pol(AA(2) + 1.04, 17.4, 10.0), tuple(c), tuple(c + (0.0, 0.3, 0.0)), 54), hl=0.4)


def sh_p2(u, t):        # pompali her sistemde iki pompa
    return pompa_odasi(t, tcam(u, (-6.5, 4.5, 9.5), (-5.8, 4.2, 8.8), (0.8, 1.3, 0.0), (0.8, 1.3, 0.0), 48))


def sh_p3(u, t):        # her biri tek basina yeter: biri calisir, digeri bekler
    return pompa_odasi(t, tcam(u, (6.5, 3.0, 8.5), (5.9, 2.8, 7.9), (0.4, 1.2, 0.6), (0.4, 1.2, 0.6), 46), iki_calisir=False)


def sh_e1(u, t):        # elektrik kesilirse: dizel odasi genis, motor duruyor -> calisir
    on = clamp01((t - Z["dizel"] + 0.3) / 0.6)
    return dizel_odasi(t, tcam(u, (11.0, 6.5, 13.0), (10.0, 6.0, 12.0), (0.5, 2.0, 0.0), (0.5, 2.0, 0.0), 50), calisiyor=on)


def sh_e2(u, t):        # acil dizel jeneratorler: motor yakin
    return dizel_odasi(t, tcam(u, (-6.0, 4.6, 8.0), (-5.4, 4.3, 7.3), (0.0, 2.2, 0.0), (0.4, 2.2, 0.0), 48))


def sh_ak1(u, t):       # peki akumulatorler: kesitli tank tam boy
    return ak_odasi(t, tcam(u, (2.0, 5.5, 15.5), (1.8, 5.2, 14.5), (1.5, 4.6, 0.0), (1.5, 4.6, 0.0), 46))


def sh_ak2(u, t):       # icinde bor katkili su: alt yari
    return ak_odasi(t, tcam(u, (-2.5, 3.6, 9.5), (-2.0, 3.4, 9.0), (0.0, 3.4, 0.0), (0.0, 3.2, 0.0), 46))


def sh_ak3(u, t):       # tepesinde basincli azot: ust yari
    return ak_odasi(t, tcam(u, (2.6, 9.5, 9.0), (2.2, 9.2, 8.5), (0.0, 7.4, 0.0), (0.0, 7.6, 0.0), 46))


def sh_ak4(u, t):       # basinc dusunce: tank + cikis borusu, seviye iner
    return ak_odasi(t, tcam(u, (6.0, 5.2, 15.0), (5.4, 5.0, 14.2), (3.0, 3.4, 0.0), (3.0, 3.4, 0.0), 48), akis_k=1.0)


def sh_ak5(u, t):       # azot suyu kendiliginden iter: cek valf ve akis
    return ak_odasi(t, tcam(u, (5.0, 2.6, 7.5), (4.6, 2.4, 7.0), (2.8, 0.6, 0.0), (3.2, 0.6, 0.0), 46), akis_k=1.0)


def sh_ak6(u, t):       # ne pompa ne elektrik: tank, genis
    return ak_odasi(t, tcam(u, (-6.0, 6.5, 14.0), (-5.4, 6.2, 13.2), (1.5, 4.0, 0.0), (1.5, 4.0, 0.0), 48), akis_k=1.0)


def sh_t2(u, t):        # buyuk tank bosalinca
    return dis(t, dkcam(u, RWST + (-30.0, 22.0, 80.0), RWST + (-24.0, 20.0, 72.0), tuple(RWST + (0.0, 7.0, 0.0)), 40))


def sh_s1(u, t):        # koruma kabinin dibinde toplanir
    h = 0.05 + 0.25 * sm(clamp01((t - Z["koruma"] + 0.3) / 2.5))
    sa = bi.DONGU_A[3] + 0.9
    g = pol(sa + 0.25, 12.0, bi.ZEMIN_Y + 1.0)
    return kabin(t, kcam(u, pol(sa + 1.05, 17.4, 13.0), pol(sa + 0.98, 17.2, 12.4), g, g, 54), su_h=h, sump=1.0, hiz=0.3)


def sh_s2(u, t):        # sogutulur ve yeniden reaktore doner
    return kabin(t, kcam(u, pol(-0.6, 16.5, 25.0), pol(-0.5, 16.0, 24.0), (4.0, 3.5, 1.0), (4.0, 3.5, 1.0), 56), su_h=0.3, sump=0.6, donus=1.0, hiz=0.3)


def sh_son(u, t):
    return kabin(t, kcam(u, (4.0, 36.0, 17.0), (4.4, 35.6, 16.6), (-1.0, 6.0, -1.0), (-1.0, 6.0, -1.0), 56, dur=4.5), hl=0.3)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["amerikan"] - 0.1, sh_g1), (Z["boru"] - 0.4, sh_k1),
         (Z["kacar"] - 0.4, sh_k2), (Z["oan"] - 0.1, sh_t1), (Z["tanktan"] + 0.5, sh_i1), (Z["bor"] - 0.1, sh_b1),
         (Z["bu_isi"] - 0.2, sh_d1), (Z["yuksek"] - 0.1, sh_p1), (Z["akumulator"] - 0.1, sh_a3),
         (Z["pompali"] - 0.1, sh_p2), (Z["her"] - 0.1, sh_p3), (Z["elektrik"] - 0.1, sh_e1), (Z["dizel"] + 0.8, sh_e2),
         (Z["peki"] - 0.1, sh_ak1), (Z["iclerinde"] - 0.1, sh_ak2), (Z["tepelerinde"] - 0.1, sh_ak3),
         (Z["reaktorun"] - 0.1, sh_ak4), (Z["kendi"] - 0.3, sh_ak5), (Z["ne"] - 0.1, sh_ak6), (Z["buyuk_t"] - 0.1, sh_t2),
         (Z["koruma"] - 0.1, sh_s1), (Z["sogutulur"] - 0.1, sh_s2), (END0, sh_son)]

# dis planlarin bakis cizgileri (cevre: bu cizgileri kesen agac konmaz)
sk._GORUS[:] = [(tuple(RWST + (70.0, 26.0, 62.0)), (40.0, 14.0, 20.0)), (tuple(RWST + (62.0, 24.0, 56.0)), (40.0, 14.0, 20.0)),
                (tuple(RWST + (-30.0, 22.0, 80.0)), tuple(RWST + (0.0, 7.0, 0.0))),
                (tuple(RWST + (-24.0, 20.0, 72.0)), tuple(RWST + (0.0, 7.0, 0.0)))]

# ----------------------------------------------------------------- 2D
kk = rb.koyu_kutu


def yazilar(img, t):
    k0 = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    kk(img, 60, 330, 1020, 720, k0)
    lines(img, [("4 ACİL SOĞUTMA", WHITE), ("SİSTEMİ", WHITE)], 400, k0, 84)
    lines(img, [("BİRİ ELEKTRİK İSTEMEZ", AMBER)], 640, k0 * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2), 64)
    k1 = win(t, Z["amerikan"], Z["boru"] - 0.4, 0.3)
    kk(img, 60, 330, 1020, 640, k1)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC) EL KİTABI", CYAN)], 400, k1, 54)
    k2 = win(t, Z["boru"] - 0.3, Z["oan"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k2)
    lines(img, [("BÜYÜK BORU KOPARSA", WHITE), ("SU HIZLA KAÇAR", AMBER)], 400, k2, 70)
    k3 = win(t, Z["oan"], Z["bor"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k3)
    lines(img, [("BÜYÜK TANKTAN", WHITE), ("SOĞUK, BOR KATKILI SU", CYAN)], 400, k3, 74)
    k4 = win(t, Z["bor"], Z["bu_isi"] - 0.2, 0.3)
    kk(img, 60, 330, 1020, 640, k4)
    lines(img, [("BOR NÖTRON YUTAR", WHITE), ("REAKTÖR KAPALI KALIR", AMBER)], 400, k4, 68)
    k5a = win(t, Z["bu_isi"], Z["yuksek"] - 0.1, 0.25)     # 1. analiz duzeltmesi: liste gelene kadar bos kutu kalmasin
    kk(img, 60, 330, 1020, 640, k5a)
    lines(img, [("BU İŞİ 4 SİSTEM", WHITE), ("PAYLAŞIR", AMBER)], 400, k5a, 76)
    k5 = win(t, Z["yuksek"] - 0.1, Z["pompali"] - 0.1, 0.25)
    kk(img, 60, 330, 1020, 790, k5)
    rows = [("1 · YÜKSEK BASINÇ POMPALARI", WHITE), ("2 · ORTA BASINÇ POMPALARI", WHITE),
            ("3 · DÜŞÜK BASINÇ POMPALARI", WHITE), ("4 · AKÜMÜLATÖR TANKLARI", AMBER)]
    t_rows = [Z["yuksek"] - 0.1, Z["yuksek"] + 0.6, Z["yuksek"] + 1.2, Z["akumulator"] - 0.1]
    for i, (txt, col) in enumerate(rows):
        label(img, txt, 540, 400 + i * 100, k5 * fade(t, t_rows[i], t_rows[i] + 0.3), 52, col, F_B, 960)
    k6 = win(t, Z["pompali"], Z["elektrik"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k6)
    lines(img, [("HER SİSTEMDE 2 POMPA", WHITE)], 400, k6, 70)
    lines(img, [("BİRİ TEK BAŞINA YETER", AMBER)], 540, k6 * fade(t, Z["her"], Z["her"] + 0.3), 64)
    k7 = win(t, Z["elektrik"], Z["peki"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k7)
    lines(img, [("ELEKTRİK KESİLİRSE", WHITE)], 400, k7, 72)
    lines(img, [("ACİL DİZEL JENERATÖR", AMBER)], 540, k7 * fade(t, Z["dizel"] - 0.3, Z["dizel"]), 66)
    k8 = win(t, Z["peki"], Z["iclerinde"] - 0.1, 0.25)
    kk(img, 60, 330, 1020, 560, k8)
    lines(img, [("PEKİ AKÜMÜLATÖR?", WHITE)], 420, k8, 76)
    k9 = win(t, Z["iclerinde"], Z["reaktorun"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k9)
    lines(img, [("ÜSTTE: BASINÇLI AZOT", CYAN)], 400, k9 * fade(t, Z["tepelerinde"] - 0.1, Z["tepelerinde"] + 0.2), 64)
    lines(img, [("ALTTA: BOR KATKILI SU", WHITE)], 540, k9, 64)
    k10 = win(t, Z["reaktorun"], Z["ne"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k10)
    lines(img, [("BASINÇ DÜŞÜNCE", WHITE), ("AZOT SUYU İTER", AMBER)], 400, k10, 74)
    k11 = win(t, Z["ne"], Z["buyuk_t"] - 0.1, 0.25)
    kk(img, 60, 330, 1020, 640, k11)
    lines(img, [("POMPA YOK", WHITE), ("ELEKTRİK YOK", AMBER)], 400, k11, 84)
    k12 = win(t, Z["buyuk_t"], Z["koruma"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 560, k12)
    lines(img, [("TANK BOŞALINCA?", WHITE)], 420, k12, 76)
    k13 = win(t, Z["koruma"], END0, 0.3)
    kk(img, 60, 330, 1020, 640, k13)
    lines(img, [("KABİN DİBİNDE TOPLANIR", WHITE)], 400, k13, 62)
    lines(img, [("SOĞUTULUR, REAKTÖRE DÖNER", CYAN)], 540, k13 * fade(t, Z["sogutulur"] - 0.1, Z["sogutulur"] + 0.3), 56)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC):", "Reactor Concepts Manual,", "Pressurized Water Reactor Systems"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 8 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [116.7, 120.0, 121.8, 122.8, 123.2, 123.6, 124.1, 124.3, 116.5, 116.8, 117.4, 118.4, 119.7, 120.9, 130.1, 134.6, 134.5, 134.4, 134.2, 134.2, 132.3, 116.1, 113.7, 113.5, 112.5, 109.4, 102.0, 108.3, 123.5, 129.5, 122.9, 111.5, 104.4, 97.9, 91.9, 80.6, 72.2, 72.2, 72.2, 72.2, 72.2, 72.2, 82.3, 88.2, 94.2, 100.5, 103.5, 109.6, 109.1, 108.6, 108.1, 107.6, 114.7, 123.6, 123.4, 118.9, 104.3, 103.3, 103.0, 102.7, 102.3, 101.3, 101.3, 101.9, 116.2, 116.7, 116.4, 116.1, 115.8, 115.5, 109.1, 108.8, 121.6, 124.2, 123.8, 116.5, 102.2, 98.5, 103.0, 117.4, 123.3, 123.7, 124.1, 125.1, 125.0, 125.0, 124.9, 118.4, 118.4, 119.0, 120.6, 121.7, 121.6, 121.4, 121.1, 108.2, 108.0, 107.7, 107.4, 102.5, 101.3, 100.8, 100.3, 99.3, 100.2, 100.4, 101.6, 108.7, 123.9, 123.1, 113.9, 108.5, 100.1, 91.1, 82.7, 74.4]   # 2026-12-13 ham olcum (NORM=0 olc)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.3), t)
    if not yazi:
        return kapanis(img, t)
    yazilar(img, t)
    img = kapanis(img, t)
    tag(img, t)
    AY.ciz(img, t)
    return img


def olc():
    if os.environ.get("OLC_ALT", "1") == "1":
        G.ALT = 1
    ts = [x * 0.5 for x in range(int(TOTAL / 0.5))]
    res, prev = [], None
    for t in ts:
        im = frame(t, yazi=False)
        lum = (0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2])
        oran = float((lum >= 245).mean())
        ort = float(lum.mean())
        sic = abs(ort - prev) / max(prev, 1.0) if prev is not None else 0.0
        prev = ort
        res.append((t, oran, ort, sic))
        print("%5.1f  >=245: %.3f%%  ort %.1f  sicrama %.1f%%" % (t, oran * 100, ort, sic * 100), flush=True)
    json.dump(res, open(os.path.join(os.environ["WORK"], "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_akumulator_3d", frame, NFRAMES, NAME)
