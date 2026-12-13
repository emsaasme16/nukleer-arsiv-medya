#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktor binasinda neden yagmur yagdirilir? (reaktor-binasinda-neden-yagmur-yagdirilir.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-13 yerel Shorts gorevi (Bolum 8: guvenlik katmanlari, koruma kabi spreyi ve
celik astar).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.2). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktor-binasinda-neden-yagmur-yagdirilir.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynak (2026-12-13 acilip okundu): ABD NRC, Reactor Concepts Manual, bolum 4 "Pressurized Water Reactor Systems",
s. 4-27: "Upon the occurrence of either a secondary break or primary break inside the containment building, the
containment atmosphere would become filled with steam. To reduce the pressure and temperature of the building, the
containment spray system is automatically started. The containment spray pump will take a suction from the refueling
water storage tank and pump the water into spray rings located in the upper part of the containment. The water
droplets, being cooler than the steam, will remove heat from the steam, which will cause the steam to condense. This
will cause a reduction in the pressure of the building and will also reduce the temperature of the containment
atmosphere ... the containment spray system has the capability to take water from the containment sump if the
refueling water storage tank goes empty." s. 4-26: "To limit the leakage out of containment following an accident,
there is a steel liner that covers the inside surface of the containment building. This liner acts as a vapor proof
membrane to prevent any gas from escaping through any cracks that may develop in the concrete." s. 4-24: RWST suyu
borludur ("cool, borated water ... This water source is called the refueling water storage tank (RWST)").
Gorsel: render_akumulator_3d koruma kabi ici (dort dongu, akumulatorler, kirik jeti, taban suyu, havuzcuk) + tepede
iki sprey halkasi ve nozullar, dusen damlalar, hacmi dolduran buhar (yogunluk zamanla artar/azalir); santral dis
plani ve buyuk su tanki; sprey pompasi (yatay pompa odasi); kesitli kabin duvari (beton + ic yuzde celik astar,
catlak, gaz molekulleri astarda durur). Logo/marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_kabin_spreyi_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_basinc_kaynama_3d as rb
import render_sogutma_kulesi_3d as sk
import render_akumulator_3d as ak
import birincil as bi
import santral
from altyazi_kelime import Altyazi

NAME = "reaktor-binasinda-neden-yagmur-yagdirilir"
TOTAL = float(os.environ.get("TOTAL_SN", "46.85"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS, encoding="utf-8"))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if ak._tr(w["text"].rstrip(".,;:!?")) == ak._tr(txt):
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(hem=zt("hem"), amerikan=zt("Amerikan"), kabin=zt("kabın"), koparsa=zt("koparsa"), havasi=zt("havası"),
         basinc=zt("Basınç"), oan=zt("O"), sprey=zt("sprey"), pompa=zt("pompa"), tepesindeki=zt("tepesindeki"),
         damlalar=zt("Damlalar"), buharin=zt("Buharın"), boylece=zt("Böylece"), peki=zt("Peki"), sistem=zt("Sistem"),
         yeniden=zt("yeniden", 2), bir_de=zt("Bir", 4), beton=zt("Beton"), beton2=zt("Beton", 2),
         devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["yağmur", "buharla", "yükselir", "kendiliğinden", "halkalara", "soğuktur", "suya", "düşer",
         "boşalırsa", "dibinde", "kalkan", "çelikle", "sızamaz", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("kurulumun",): "Kurulu'nun"}, son=END0)   # 1. analiz duzeltmesi: transkript yazimi ekrana cikmasin

kcam = rb.kcam
pol = ak.pol


# ----------------------------------------------------------------- buhar yogunlugu ve sprey zamani
def buhar_k(t):
    """kabin havasindaki buhar: kiriktan sonra dolar, sprey calisinca azalir."""
    up = sm(clamp01((t - Z["koparsa"]) / 2.6))
    down = sm(clamp01((t - Z["damlalar"] - 0.5) / 6.0))
    return up * (1.0 - 0.85 * down)


def sprey_k(t):
    a = sm(clamp01((t - Z["sprey"] + 0.2) / 0.8))
    return max(a, 1.0 if t < Z["amerikan"] else 0.0)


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
    n = int(Q(420, 900))
    for i in range(n):
        r = HALKA_R[i % 2] + rng.normal(0, 0.25) + 0.0
        a = rng.uniform(0, 2 * math.pi)
        ph = (rng.uniform() + t * 0.55) % 1.0
        sp = ph * 3.2                                           # koni seklinde yayilma
        x = math.cos(a) * (r + rng.normal(0, 1.0) * sp)
        z = math.sin(a) * (r + rng.normal(0, 1.0) * sp)
        y = HALKA_Y - 0.4 - ph * (HALKA_Y - bi.ZEMIN_Y - 0.6)
        S.particle((x, y, z), 0.045, (0.7, 0.85, 1.0, 0.75 * k * min(1.0, ph * 8)), kind=0, add=False)


def buhar_hacim(S, t, k):
    if k <= 0.01:
        return
    rng = np.random.default_rng(33)
    n = int(Q(160, 300))
    for i in range(n):
        r = math.sqrt(rng.uniform()) * 18.5
        a = rng.uniform(0, 2 * math.pi) + t * 0.05
        y = rng.uniform(bi.ZEMIN_Y + 1.0, 32.0) + math.sin(t * 0.7 + i) * 0.6
        S.particle((math.cos(a) * r, y, math.sin(a) * r), Q(4.2, 3.2), (0.82, 0.84, 0.86, 0.12 * k), kind=1,
                   seed=i * 0.53, rot=i * 1.1 + t * 0.1)


def kabin2(t, cam, sprey=None, buhar=None, kirik=0.0, su_h=0.0, sump=0.0, donus=0.0, poz=0.78, hiz=0.4):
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
        ak.akumulator(S, k)
    halkalar(S)
    ak.kirik_jet(S, t, kirik)
    sp = ak.taban_suyu(S, t, su_h, sump)
    damlalar(S, t, sprey_k(t) if sprey is None else sprey)
    buhar_hacim(S, t, buhar_k(t) if buhar is None else buhar)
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
    return ciz(S, cam, t)


# ----------------------------------------------------------------- kesitli kabin duvari: beton + celik astar
BETON_K = Mat(srgb((120, 118, 112)), 0.95, 0.0, pat="beton", scale=0.5)
ASTAR = Mat(srgb((178, 182, 188)), 0.45, 0.5, pat="fircali", scale=1.5)
CATLAK = Mat(srgb((20, 20, 22)), 1.0, 0.0)


def duvar_sahne(t, cam, gaz=1.0, poz=0.8):
    S = Sahne()
    ak.oda(S, poz)
    # duvar parcasi: ic yuz x=0 (celik astar), beton x 0..3.6, yukseklik 7, derinlik 6 (on kesit z=+3)
    S.add(BOX, TRS((1.8 + 0.1, 3.5, 0.0), s=(3.6, 7.0, 6.0)), BETON_K)
    S.add(BOX, TRS((0.0, 3.5, 0.0), s=(0.14, 7.0, 6.02)), ASTAR)
    for j in range(5):                                      # astar kaynak dikisleri
        S.add(BOX, TRS((-0.005, 0.6 + j * 1.45, 0.0), s=(0.03, 0.06, 6.0)), bi.CELIK)
    for j in range(8):                                      # donati kesitleri (on yuz)
        for i in range(3):
            S.add(CYL_LO, TRS((0.6 + i * 1.2, 0.6 + j * 0.85, 3.0), rx(math.pi / 2), (0.07, 0.04, 0.07)), bi.CELIK)
    pts = [(3.75, 5.6), (3.0, 5.1), (2.3, 5.5), (1.5, 4.7), (0.8, 4.95), (0.12, 4.4)]   # catlak: dis yuzden astara
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        S.add(BOX, TRS(((x0 + x1) / 2, (y0 + y1) / 2, 3.01), rz(ang), (L, 0.07, 0.02)), CATLAK)
        S.add(BOX, TRS(((x0 + x1) / 2, 7.01, -1.0 + (x0 + x1) / 4), ry(0.4), (L, 0.02, 0.06)), CATLAK)
    if gaz > 0:                                             # gaz molekulleri: kabin icinden duvara gelir, astarda geri seker
        rng = np.random.default_rng(8)
        for i in range(120):
            ph = (rng.uniform() + t * 0.35) % 1.0
            y, z = rng.uniform(0.5, 6.6), rng.uniform(-2.8, 2.8)
            d = 1.0 - abs(2 * ph - 1.0)                     # 0 -> 1 (astara deger) -> 0
            x = -0.12 - (1.0 - d) * 4.5
            S.particle((x, y + math.sin(t * 2 + i) * 0.1, z), 0.06, (1.0, 0.62, 0.25, 0.9 * gaz), kind=0, add=True)
    santral.human(S, TRS((-3.5, 0.0, 3.0), ry(0.9)), col=srgb((60, 90, 140)))
    return ciz(S, cam, t)


tcam = ak.tcam


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: kabin ici, alttan yukari; tepeden yagan damlalar
    return kabin2(t, kcam(u, pol(-0.05, 16.8, 6.5), pol(0.03, 16.6, 6.9), (-3.0, 22.0, 0.0), (-3.0, 23.0, 0.0), 58), buhar=0.15)


def sh_a2(u, t):        # hem de bilerek: halkalar ve damlalar, orta yukseklik
    return kabin2(t, kcam(u, pol(-1.57, 17.0, 22.0), pol(-1.5, 16.8, 22.5), (0.0, 26.0, 0.0), (0.0, 26.0, 0.0), 56), buhar=0.15)


def sh_d0(u, t):        # NRC: santral dis plani, koruma kabi
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 260, 240, 30, 36, (0, 34, 0), 46), poz=0.8)


def sh_b1(u, t):        # boru koparsa: kirik jeti, kabin dolmaya baslar
    p = ak.kirik_nokta()
    out = np.array([math.cos(ak.KA), 0.0, math.sin(ak.KA)])
    g = p + out * 3.0 + np.array([0, 1.2, 0])
    return kabin2(t, kcam(u, pol(ak.KA + 0.95, 17.4, 18.0), pol(ak.KA + 0.88, 17.2, 17.0), tuple(g), tuple(g), 52), kirik=1.0, hiz=1.6)


def sh_b2(u, t):        # kabin havasi buharla dolar: genis ust aci
    return kabin2(t, kcam(u, (4.0, 36.0, 17.0), (5.5, 35.0, 16.0), (-1.0, 6.0, -1.0), (-1.0, 6.0, -1.0), 56), kirik=0.8, hiz=1.6)


def sh_b3(u, t):        # basinc ve sicaklik yukselir: alcak aci, buhar yogun
    return kabin2(t, kcam(u, pol(0.0, 17.2, 9.0), pol(0.08, 17.0, 9.6), (-2.0, 12.0, 0.0), (-2.0, 13.0, 0.0), 56), kirik=0.6, hiz=1.6)


def sh_c1(u, t):        # sprey sistemi kendiliginden calisir: sprey pompasi
    return ak.pompa_odasi(t, tcam(u, (9.5, 6.0, 12.5), (8.6, 5.6, 11.6), (0.5, 1.8, 0.0), (0.5, 1.8, 0.0), 48))


def sh_c2(u, t):        # pompa buyuk tanktaki suyu: dis plan, buyuk su tanki
    R = ak.RWST
    return ak.dis(t, ak.dkcam(u, R + (70.0, 26.0, 62.0), R + (62.0, 24.0, 56.0), (40.0, 14.0, 20.0), 44))


def sh_c3(u, t):        # tepedeki halkalara: halka yakin, damlalar baslar
    return kabin2(t, kcam(u, pol(-1.57, 16.0, 25.0), pol(-1.5, 15.8, 25.4), pol(-1.0, 10.0, HALKA_Y - 1.0), pol(-0.95, 10.0, HALKA_Y - 1.2), 52))   # 1. analiz duzeltmesi: basinclandirici kubbesi kadraji kapliyordu


def sh_d1(u, t):        # damlalar buhardan soguk: damlalar, orta plan, buhar
    return kabin2(t, kcam(u, pol(-1.8, 17.2, 16.0), pol(-1.74, 17.0, 15.2), pol(-1.4, 7.0, 14.0), pol(-1.4, 7.0, 13.0), 52))


def sh_d2(u, t):        # buhar yogusur: genis, buhar azalir
    return kabin2(t, kcam(u, (0.0, 37.0, -17.5), (1.4, 36.4, -17.0), (0.0, 6.0, 1.0), (0.0, 6.0, 1.0), 56))


def sh_d3(u, t):        # basinc ve sicaklik duser: alttan genis
    return kabin2(t, kcam(u, pol(-3.14, 16.8, 7.0), pol(-3.06, 16.6, 7.6), (2.0, 21.0, 0.0), (2.0, 20.0, 0.0), 58))


def sh_e1(u, t):        # tank bosalirsa: dis plan tank
    R = ak.RWST
    return ak.dis(t, ak.dkcam(u, R + (-30.0, 22.0, 80.0), R + (-24.0, 20.0, 72.0), tuple(R + (0.0, 7.0, 0.0)), 40))


def sh_e2(u, t):        # kabin dibinde biriken su: taban ve havuzcuk
    sa = bi.DONGU_A[3] + 0.9
    g = pol(sa + 0.25, 12.0, bi.ZEMIN_Y + 1.0)
    return kabin2(t, kcam(u, pol(sa + 1.05, 17.4, 13.0), pol(sa + 0.98, 17.2, 12.4), g, g, 54), su_h=0.3, sump=1.0, buhar=0.1)


def sh_e3(u, t):        # yeniden puskurtur: havuzcuktan halkalara
    return kabin2(t, kcam(u, pol(-0.6, 16.5, 25.0), pol(-0.5, 16.0, 24.0), (8.0, 14.0, 1.0), (8.0, 15.0, 1.0), 58), su_h=0.3, sump=0.6, donus=1.0, buhar=0.1)


def sh_f1(u, t):        # gizli kalkan: dis plan, koruma kabi duvari yakin
    return sk.dis_sahne(t, sk.orbit(u, 0.55, 0.06, 120, 110, 22, 26, (0, 30, 0), 44), poz=0.8)


def sh_f2(u, t):        # beton duvarin ic yuzu celikle kapli: kesitli duvar
    return duvar_sahne(t, tcam(u, (-6.5, 5.2, 11.0), (-6.0, 5.0, 10.2), (1.2, 3.6, 0.5), (1.2, 3.6, 0.5), 46))


def sh_f3(u, t):        # beton catlasa bile gaz sizamaz: catlak ve astar yakin
    return duvar_sahne(t, tcam(u, (-3.5, 6.0, 10.5), (-3.2, 5.8, 9.8), (1.4, 4.6, 2.5), (1.3, 4.6, 2.5), 46))


def sh_son(u, t):
    return kabin2(t, kcam(u, (4.0, 36.0, 17.0), (4.4, 35.6, 16.6), (-1.0, 6.0, -1.0), (-1.0, 6.0, -1.0), 56, dur=4.5), buhar=0.05, sprey=0.5)


SHOTS = [(-1.0, sh_a1), (Z["hem"] - 0.1, sh_a2), (Z["amerikan"] - 0.1, sh_d0), (Z["kabin"] - 0.1, sh_b1),
         (Z["havasi"] - 0.2, sh_b2), (Z["basinc"] - 0.1, sh_b3), (Z["oan"] - 0.1, sh_c1), (Z["pompa"] - 0.2, sh_c2),
         (Z["tepesindeki"] - 0.2, sh_c3), (Z["damlalar"] - 0.1, sh_d1), (Z["buharin"] + 0.6, sh_d2),
         (Z["boylece"] + 0.6, sh_d3), (Z["peki"] - 0.1, sh_e1), (Z["sistem"] - 0.1, sh_e2), (Z["yeniden"] - 0.3, sh_e3),
         (Z["bir_de"] - 0.1, sh_f1), (Z["beton"] - 0.1, sh_f2), (Z["beton2"] - 0.1, sh_f3), (END0, sh_son)]

# dis planlarin bakis cizgileri (cevre: bu cizgileri kesen agac konmaz)
sk._GORUS[:] = ak.sk._GORUS[:] + [(tuple(np.array((0, 34, 0)) + (math.sin(0.95) * 260, 0, math.cos(0.95) * 260)), (0, 34, 0)),
                                  (tuple(np.array((0, 30, 0)) + (math.sin(0.55) * 120, -8, math.cos(0.55) * 120)), (0, 30, 0))]

# ----------------------------------------------------------------- 2D
kk = rb.koyu_kutu


def olcer(img, t, k, a):
    """basinc gostergesi (rb.olcer ile ayni; konum yazi kutusunun altinda)."""
    rb.olcer(img, t, k, a)


def yazilar(img, t):
    k0 = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    kk(img, 60, 330, 1020, 720, k0)
    lines(img, [("KORUMA KABINDA", WHITE), ("YAĞMUR YAĞAR", CYAN)], 400, k0, 84)
    lines(img, [("HEM DE BİLEREK", AMBER)], 640, k0 * fade(t, Z["hem"] - 0.1, Z["hem"] + 0.2), 64)
    k1 = win(t, Z["amerikan"], Z["kabin"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k1)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC) EL KİTABI", CYAN)], 400, k1, 54)
    k2 = win(t, Z["kabin"], Z["oan"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k2)
    lines(img, [("BORU KOPARSA", WHITE), ("KAP BUHARLA DOLAR", AMBER)], 400, k2, 74)
    olcer(img, t, 0.5 + 0.4 * buhar_k(t), win(t, Z["basinc"] - 0.1, Z["oan"] - 0.1, 0.3))
    k3 = win(t, Z["oan"], Z["damlalar"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k3)
    lines(img, [("SPREY KENDİLİĞİNDEN", WHITE), ("ÇALIŞIR", WHITE)], 400, k3, 72)
    lines(img, [("BORLU SU TEPEDEKİ HALKALARA", CYAN)], 600, k3 * fade(t, Z["pompa"], Z["pompa"] + 0.3), 50)
    k4 = win(t, Z["damlalar"], Z["peki"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k4)
    lines(img, [("SOĞUK DAMLALAR", WHITE), ("BUHARI SUYA ÇEVİRİR", CYAN)], 400, k4, 70)
    olcer(img, t, 0.5 + 0.4 * buhar_k(t), win(t, Z["boylece"] - 0.1, Z["peki"] - 0.1, 0.3))
    k5 = win(t, Z["peki"], Z["bir_de"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k5)
    lines(img, [("TANK BOŞALIRSA?", WHITE)], 400, k5, 76)
    lines(img, [("DİPTEKİ SU YENİDEN PÜSKÜRÜR", CYAN)], 540, k5 * fade(t, Z["sistem"], Z["sistem"] + 0.3), 52)
    k6 = win(t, Z["bir_de"], END0, 0.3)
    kk(img, 60, 330, 1020, 640, k6)
    lines(img, [("GİZLİ KALKAN:", WHITE), ("ÇELİK ASTAR", AMBER)], 400, k6, 76)
    lines(img, [("BETON ÇATLASA BİLE GAZ SIZAMAZ", WHITE)], 600, k6 * fade(t, Z["beton2"], Z["beton2"] + 0.3), 46)
    # kesitli duvar etiketleri (3B konumdan)
    if Z["beton"] - 0.1 <= t < END0:
        if t < Z["beton2"] - 0.1:
            u = t - (Z["beton"] - 0.1)
            cam = tcam(u, (-6.5, 5.2, 11.0), (-6.0, 5.0, 10.2), (1.2, 3.6, 0.5), (1.2, 3.6, 0.5), 46)
        else:
            u = t - (Z["beton2"] - 0.1)
            cam = tcam(u, (-3.5, 6.0, 10.5), (-3.2, 5.8, 9.8), (1.4, 4.6, 2.5), (1.3, 4.6, 2.5), 46)
        ke = fade(t, Z["beton"] + 0.2, Z["beton"] + 0.6)
        rb.etiket3d(img, cam, (0.0, 4.5, 3.0), "ÇELİK ASTAR", ke, AMBER, 42)
        rb.etiket3d(img, cam, (1.8, 3.3, 3.0), "BETON", ke, WHITE, 42)
        rb.etiket3d(img, cam, (1.6, 5.4, 3.0), "ÇATLAK", fade(t, Z["beton2"] + 0.1, Z["beton2"] + 0.5), WHITE, 40)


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
HEDEF = [73.2, 75.4, 77.5, 78.7, 79.8, 80.5, 84.0, 95.8, 109.2, 113.8, 114.9, 116.7, 117.1, 117.5, 118.3, 132.5, 124.7, 114.5, 113.7, 113.1, 112.2, 112.5, 125.6, 143.2, 150.1, 145.2, 127.3, 125.1, 130.0, 127.8, 112.1, 109.3, 108.9, 108.3, 112.3, 128.0, 133.5, 133.8, 134.1, 130.3, 114.3, 103.2, 103.9, 108.0, 123.1, 137.1, 137.5, 137.4, 136.1, 136.1, 137.3, 134.7, 132.0, 129.1, 122.9, 110.4, 96.9, 94.8, 98.0, 99.9, 104.7, 107.7, 107.5, 107.2, 105.9, 104.7, 103.9, 103.3, 102.6, 104.8, 105.9, 105.4, 112.8, 128.1, 129.0, 129.4, 113.5, 112.4, 112.0, 111.5, 105.9, 102.8, 102.1, 101.3, 100.4, 109.4, 124.7, 120.5, 111.3, 106.1, 97.4, 88.4, 80.3]   # 2026-12-13 ham olcum (NORM=0 olc)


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
        cli("render_kabin_spreyi_3d", frame, NFRAMES, NAME)
