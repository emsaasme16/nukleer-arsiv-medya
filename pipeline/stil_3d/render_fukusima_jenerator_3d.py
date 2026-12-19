#!/usr/bin/env python3
"""Gercekci 3D Short: Fukusima'da jeneratorler kac dakika calisti? (fukusimada-jeneratorler-kac-dakika-calisti.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 13: Fukushima Daiichi; acilis kalibi: zaman
baskisi).
Kaynak (2026-12-19 nrc.gov'dan tarayicida acildi ve okundu): ABD NRC, "Backgrounder on NRC Response to Lessons Learned
from Fukushima":
- "On March 11, 2011, a 9.0-magnitude earthquake struck Japan about 231 miles (372 kilometers) northeast of Tokyo off the
  Honshu Island coast. Eleven reactors at four sites ... along the northeast coast automatically shut down after the quake.
  Fukushima Dai-ichi lost all power from the electric grid, with diesel generators providing power for about 40 minutes.
  At that point, an estimated 45-foot-high (14 meter) tsunami hit the site, damaging many of the generators. Four of six
  Fukushima Dai-ichi reactors lost all power from the generators. The tsunami also damaged some of the site's battery
  backup systems."
- "Units 1, 2 and 3 ... were operating when the earthquake hit. ... One of Unit 6's diesel generators continued working,
  providing power to keep both Units 5 and 6 ... safely shut down. Steam-driven and battery-powered safety systems at
  Units 1, 2 and 3 worked for several hours (and more than a day in some cases). Those systems eventually failed and all
  three reactors overheated, melting their cores to some degree."
Gorsel: kiyida alti kutu reaktor binasi (kubbesiz), deniz tarafinda turbin binalari, deniz duvari, sebeke hatlari, cevre;
dizel jenerator odasi (calisirken / su basinca); tsunami dalgasi ve sahayi basan su. Belirli bir fotograf kopyalanmaz;
marka/logo yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_fukusima_jenerator_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import santral
import cevre

NAME = "fukusimada-jeneratorler-kac-dakika-calisti"
K = Kisa(NAME,
         vurgu=["durdurdu", "40 dakika", "2011", "11 reaktör", "kesildi", "40 dakika", "14 metrelik", "dördü", "saatlerce",
                "eridi", "devam", "güvenle", "tek", "kanalda", "takip"],
         degistir={("kırk", "dakika"): "40 dakika", ("on", "bir", "reaktör"): "11 reaktör", ("on", "dört", "metrelik"): "14 metrelik", ("dokuz",): "9"},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on NRC Response to", MUTED, F_M),
                 ("Lessons Learned from Fukushima", MUTED, F_M)])
zt = K.zt
END0 = K.son

Z = dict(ama=zt("Ama"), mart=zt("Mart"), japonya=zt("Japonya'da"), kiyi=zt("kıyıdaki"), amerikan=zt("Amerikan"),
         dizel=zt("Dizel"), sonra=zt("Sonra", 2), bozdu=zt("bozdu."), alti=zt("Altı"), calisan=zt("Çalışan"),
         sonunda=zt("Sonunda"), altinci=zt("Altıncı"), besinci=zt("Beşinci"), yani=zt("Yani"))
T_DALGA = Z["sonra"] + 0.4                 # dalganin kiyiya vardigi an

# ----------------------------------------------------------------- malzemeler (mat)
BLOK = Mat(srgb((186, 184, 176)), 0.9, pat="beton", scale=0.3)
BLOK_MAVI = Mat(srgb((150, 168, 186)), 0.85, pat="boya", scale=0.4)
BLOK_KOYU = Mat(srgb((96, 94, 90)), 0.95, pat="beton", scale=0.4)
DENIZ = Mat(srgb((30, 48, 58)), 0.75, 0.0, pat="su", scale=0.2)
SEL = Mat(srgb((70, 74, 66)), 0.8, 0.0, pat="su", scale=0.3)            # bulanik sel suyu
MOTOR = Mat(srgb((58, 84, 70)), 0.6, 0.3, pat="boya", scale=0.6)
DUVAR_I = Mat(srgb((150, 150, 144)), 0.95, pat="beton", scale=0.5)
ZEMIN_I = Mat(srgb((84, 86, 84)), 0.95, pat="beton", scale=0.5)

UNITE_Z = (-165.0, -110.0, -55.0, 0.0, 110.0, 165.0)
KIYI = 100.0


def seviye_dis(t):
    """kiyidaki deniz seviyesi (m): dalga gelince ~14 m'ye cikar, sonra yavasca iner."""
    k = clamp01((t - T_DALGA + 0.4) / 1.2)
    return 0.3 + 13.7 * sm(k) * (1.0 - 0.55 * clamp01((t - T_DALGA - 3.0) / 6.0))


def seviye_ic(t):
    """sahaya giren sel suyu (m)."""
    return 4.5 * sm(clamp01((t - T_DALGA - 0.2) / 1.6)) * (1.0 - 0.5 * clamp01((t - T_DALGA - 6.0) / 8.0))


def ortam(S):
    sk.ortam(S)
    S.sky_zen = (0.12, 0.18, 0.30)          # mart, kapali ve serin
    S.sky_hor = (0.42, 0.46, 0.52)
    S.clouds = 0.7
    S.sun_col = (1.9, 1.85, 1.75)
    S.fog = (0.0005, 0.01, 0.0, 0.55)


def tesis(S, t, goz, isik56=0.0, buhar=0.0, dalga=True, gorus=()):
    S.add(BOX, TRS((-20, 0.04, 0), s=(230, 0.08, 420)), ZEMIN_MAT)
    for i, z in enumerate(UNITE_Z):
        santral.building(S, TRS((0, 0, z)), 42, 46, 40, BLOK_MAVI if i % 2 else BLOK, windows=0)
        S.add(BOX, TRS((0, 47.5, z), s=(43, 2.5, 41)), BLOK_KOYU)
        santral.building(S, TRS((58, 0, z)), 36, 22, 44, BLOK, doors=1, windows=5,
                         lit=(isik56 if i >= 4 else 0.0))                                  # turbin binasi
        if buhar > 0 and i < 3:            # asiri isinan 1-3: binalardan yukselen ince buhar
            rng = np.random.default_rng(31 + i)
            for k in range(60):
                ph = (k / 60 + t * 0.04) % 1.0
                p = (rng.uniform(-12, 12) + ph * 30, 49 + ph * 70, z + rng.uniform(-12, 12))
                S.particle(p, 8 + 18 * ph, (0.8, 0.82, 0.84, 0.22 * buhar * (1 - ph) * min(1, ph * 6)), kind=1, seed=k + i, rot=k)
    santral.building(S, TRS((-60, 0, 55)), 30, 14, 26, santral.BETON, windows=4)
    S.add(BOX, TRS((KIYI + 2, 5.0, 0), s=(4, 10, 440)), BLOK_KOYU)                         # deniz duvari
    for k in range(4):
        santral.pylon(S, TRS((-150 - k * 55, 0, -60 + k * 30)), 34)
    santral.fence(S, TRS((-110, 0, 0), ry(math.pi / 2)), 300)
    if dalga:
        h = seviye_dis(t)
        S.add(PLANE, TRS((KIYI + 900, h, 0), s=(1800, 1, 3000)), DENIZ)
        hi = seviye_ic(t)
        if hi > 0.05:
            S.add(PLANE, TRS((-20, 0.1 + hi, 0), s=(240, 1, 430)), SEL)
        # dalga sirti: kiyiya yaklasan uzun su silindiri + kopuk
        k = clamp01((t - (T_DALGA - 3.2)) / 3.2)
        if 0 < k < 1:
            x = KIYI + 520 * (1 - k)
            hh = 3 + 11 * k
            S.add(Q(CYL_LO, CYL), align((x, hh * 0.45, -220), (x, hh * 0.45, 220), hh * 0.6), DENIZ)
            rng = np.random.default_rng(5)
            for j in range(160):
                zz = rng.uniform(-220, 220)
                S.particle((x - hh * 0.3 + rng.uniform(-2, 2), hh * 0.95 + rng.uniform(-1, 2), zz), 5 + rng.uniform(0, 5),
                           (0.82, 0.85, 0.86, 0.45), kind=1, seed=j, rot=j)
        if T_DALGA - 0.2 < t < T_DALGA + 2.5:   # duvarda patlayan kopuk
            a = win(t, T_DALGA - 0.2, T_DALGA + 2.5, 0.6)
            rng = np.random.default_rng(8)
            for j in range(220):
                zz = rng.uniform(-220, 220)
                ph = ((t - T_DALGA) * 0.6 + j / 220) % 1.0
                S.particle((KIYI + rng.uniform(-6, 6), 10 + ph * 16, zz), 6 + 8 * ph, (0.85, 0.87, 0.88, 0.5 * a * (1 - ph)),
                           kind=1, seed=j, rot=j)
    else:
        S.add(PLANE, TRS((KIYI + 900, 0.3, 0), s=(1800, 1, 3000)), DENIZ)
    cevre.cevre_doldur(S, (0, 0, 0), 240.0, 13, "bina_gunduz", goz=goz, t=t, gol=(KIYI + 700.0, 0.0, 700.0, 1800.0),
                       gorus=_GORUS, su_mat=DENIZ)


def dis(t, cam, **kw):
    S = Sahne()
    ortam(S)
    tesis(S, t, cam.eye, **kw)
    return ciz(S, cam, t)


def pcj(nm, u, t, sars):
    """deprem: kamera sarsintisi (goz ve hedef ayni kaymayla)."""
    e0, e1, g0, g1, fov, dur = CAMS[nm]
    j = sars * np.array((math.sin(t * 37.0), math.sin(t * 29.0 + 1.0), math.cos(t * 41.0))) * 0.8
    g1 = g0 if g1 is None else g1
    return cm(u, tuple(np.array(e0) + j), tuple(np.array(e1) + j), tuple(np.array(g0) + j * 0.6), tuple(np.array(g1) + j * 0.6), fov, dur)


def cm(u, e0, e1, g0, g1=None, fov=46, dur=3.0):
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=1.0, far=9000)


CAMS = dict(
    d1=((420, 70, 260), (400, 66, 240), (0, 25, -10), None, 46, 4.6),
    d2=((260, 30, -260), (250, 30, -240), (20, 25, -60), None, 48, 3.0),
    d3=((-220, 140, 300), (-200, 130, 280), (20, 15, -20), None, 48, 3.0),
    d4=((-120, 6, 80), (-118, 6, 70), (-170, 22, -20), None, 52, 3.0),
    w1=((300, 40, 120), (290, 38, 110), (160, 8, -30), None, 50, 3.0),
    w2=((150, 22, 200), (145, 22, 190), (60, 14, -40), None, 52, 3.0),
    f1=((240, 120, 260), (230, 115, 250), (20, 10, -40), None, 48, 3.0),
    f2=((180, 60, -280), (170, 58, -270), (20, 30, -80), None, 46, 3.0),
    u56=((200, 50, 330), (190, 48, 320), (30, 20, 135), None, 46, 3.0),
    son=((520, 160, 120), (500, 154, 110), (0, 25, 0), None, 46, 4.0),
    lab=((250, 170, 470), (240, 166, 455), (0, 20, -20), None, 56, 3.8),
    d5=((330, 9, -60), (322, 10, -52), (40, 28, -40), None, 48, 3.0),
    d6=((-60, 180, -340), (-52, 172, -322), (30, 10, -20), None, 46, 3.0),
    d4b=((-215, 40, -170), (-208, 38, -160), (-150, 24, 0), None, 48, 3.0),
    f3=((125, 70, -40), (118, 68, -36), (0, 52, -110), None, 46, 3.0),
)
_GORUS = []
for e0, e1, g0, g1, fov, dur in CAMS.values():
    for k in (0.0, 0.5, 1.0):
        _GORUS.append((tuple(np.array(e0) * (1 - k) + np.array(e1) * k), tuple(g0 if g1 is None else g1)))


def pc(nm, u):
    e0, e1, g0, g1, fov, dur = CAMS[nm]
    return cm(u, e0, e1, g0, g1, fov, dur)


def sh_d1(u, t): return dis(t, pc("d1", u))
def sh_d2(u, t): return dis(t, pcj("d2", u, t, clamp01(1.0 - (t - Z["mart"]) / 4.0)))
def sh_d3(u, t): return dis(t, pcj("d3", u, t, 0.5 * clamp01(1.0 - (t - Z["japonya"] - 1.2) / 2.5)))
def sh_d4(u, t): return dis(t, pc("d4", u))
def sh_d4b(u, t): return dis(t, pc("d4b", u))
def sh_d5(u, t): return dis(t, pc("d5", u))
def sh_d6(u, t): return dis(t, pc("d6", u))
def sh_f3(u, t): return dis(t, pc("f3", u), buhar=1.0)
def sh_w1(u, t): return dis(t, pc("w1", u))
def sh_w2(u, t): return dis(t, pc("w2", u))
def sh_f1(u, t): return dis(t, pc("f1", u), isik56=0.8)
def sh_lab(u, t): return dis(t, pc("lab", u), isik56=0.8)
def sh_f2(u, t): return dis(t, pc("f2", u), buhar=1.0)
def sh_u56(u, t): return dis(t, pc("u56", u), isik56=1.0)
def sh_son(u, t): return dis(t, pc("son", u), isik56=1.0)


# ----------------------------------------------------------------- dizel jenerator odasi
def motor(S, x, z, calisir, t):
    v = 0.006 * calisir * math.sin(t * 90.0 + x)                                    # calisirken hafif titresim
    S.add(BOX, TRS((x, 0.35, z), s=(7.0, 0.7, 2.8)), santral.CELIK_KOYU)             # kaide
    S.add(("motor_g", lambda: santral.m_chamfer_box(5.2, 2.0, 1.9, 0.12)), TRS((x - 0.4, 1.75 + v, z)), MOTOR)
    for k in range(8):                                                                # silindir kapaklari
        S.add(BOX, TRS((x - 2.6 + k * 0.62, 2.95 + v, z), s=(0.5, 0.35, 1.2)), MOTOR)
    S.add(BOX, TRS((x + 2.9, 1.6 + v, z), s=(1.2, 1.8, 2.0)), santral.CELIK)         # alternator
    S.add(Q(CYL_LO, CYL), align((x - 1.0, 3.2, z), (x - 1.0, 7.5, z), 0.28), santral.CELIK)   # egzoz
    S.add(BOX, TRS((x - 3.6, 2.2, z + 2.2), s=(0.9, 1.6, 0.4)), santral.CELIK_KOYU)  # kontrol kutusu
    S.add(BOX, TRS((x - 3.6, 2.6, z + 2.42), s=(0.12, 0.12, 0.04)),
          Mat((0.1, 0.1, 0.1), 0.5, emi=(0.3, 2.2, 0.5) if calisir > 0.5 else (0.0, 0.0, 0.0)))


def jen_sahne(t, cam, calisir=1.0, su=0.0, isik=1.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.02, 0.025)
    S.exposure = 0.8
    S.shadow_box = ((0, 2, 0), 12.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(24, 0.1, 16)), ZEMIN_I)
    S.add(BOX, TRS((0, 4.5, -7.0), s=(24, 9, 0.3)), DUVAR_I)
    S.add(BOX, TRS((-11.0, 4.5, 0), s=(0.3, 9, 16)), DUVAR_I)
    S.add(BOX, TRS((0, 9.0, 0), s=(24, 0.3, 16)), DUVAR_I)
    motor(S, -4.0, -2.5, calisir, t)
    motor(S, 5.0, -2.5, calisir * 0.0 if calisir < 0.5 else calisir, t)
    for k in range(3):
        p = (-6 + k * 6, 8.7, 1.0)
        S.add(BOX, TRS(p, s=(1.6, 0.08, 0.5)), Mat((0.9, 0.9, 0.9), 0.5, emi=tuple(c * isik for c in (1.6, 1.6, 1.55))))
        if isik > 0.02:
            S.light(p, 14.0, (1.0, 0.98, 0.94), 0.9 * isik)
    if isik < 0.5:                                                                    # ust pencereden soluk gun isigi
        S.light((-8, 7.5, 6), 16.0, (0.6, 0.66, 0.75), 0.5)
    if su > 0.02:
        S.add(PLANE, TRS((0, su, 0), s=(24, 1, 16)), SEL)
    return ciz(S, cam, t)


def jc(u, e0, e1, g0, fov=50):
    return kc(u, e0, e1, g0, None, fov=fov, dur=3.0, near=0.1, far=200)


def sh_j1(u, t): return jen_sahne(t, jc(u, (9, 4.5, 9), (8, 4.3, 8), (-2, 2.0, -2.5)))
def sh_j2(u, t): return jen_sahne(t, jc(u, (-9, 3.2, 6), (-8, 3.0, 5.4), (0, 2.0, -2.5)))


def sh_j3(u, t):        # su basar, isiklar soner
    k = clamp01((t - Z["sonra"] - 0.6) / 2.0)
    su = 2.4 * sm(clamp01((t - T_DALGA - 0.2) / 2.5))
    return jen_sahne(t, jc(u, (8, 3.5, 8), (7.5, 3.4, 7.4), (-2, 1.6, -2.5)), calisir=1.0 - k, su=su,
                     isik=1.0 - k + 0.15 * k * (math.sin(t * 23) > 0.6))


def sh_j6(u, t):        # 6. unitenin jeneratoru calismaya devam eder
    return jen_sahne(t, jc(u, (-9, 4.0, 7), (-8.2, 3.8, 6.2), (1, 2.0, -2.5)), calisir=1.0, su=0.0, isik=1.0)


SHOTS = [(-1.0, sh_d1), (Z["ama"] - 0.1, sh_d5), (Z["mart"] - 0.1, sh_d2), (Z["japonya"] + 1.2, sh_d3),
         (Z["kiyi"] - 0.1, sh_d6), (Z["amerikan"] - 0.1, sh_d4), (Z["amerikan"] + 2.6, sh_d4b), (Z["dizel"] - 0.1, sh_j1), (Z["dizel"] + 1.7, sh_j2),
         (Z["sonra"] - 0.1, sh_w1), (Z["sonra"] + 2.2, sh_w2), (Z["bozdu"] - 1.0, sh_j3),
         (Z["alti"] - 0.1, sh_lab), (Z["calisan"] - 0.1, sh_f2), (Z["calisan"] + 2.4, sh_f3), (Z["sonunda"] - 0.1, sh_f1), (Z["sonunda"] + 2.2, sh_f2),
         (Z["altinci"] - 0.1, sh_j6), (Z["besinci"] - 0.1, sh_u56), (Z["yani"] - 0.1, sh_d1), (END0, sh_son)]


def numaralar(img, t, cam_fn, a0, a1):
    """alti uniteye numara etiketi: 1-4 'GUC YOK' (kirmizi), 5-6 calisir (camgobegi)."""
    a = win(t, a0, a1, 0.3)
    if a <= 0.003:
        return
    cam = cam_fn(t)
    for i, z in enumerate(UNITE_Z):
        col = (255, 96, 80) if i < 4 else CYAN
        etiket(img, cam, (0, 56, z), str(i + 1), a, col=col, size=46)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["mart"] - 0.1, [("DEPREM REAKTÖRLERİ", WHITE, 70, None), ("DURDURDU", WHITE, 80, None),
                                          ("ASIL TEHLİKE: 40 DK SONRA", AMBER, 66, None)])
    kutu(img, t, Z["mart"], Z["amerikan"] - 0.1, [("11 MART 2011", CYAN, 74, None), ("JAPONYA · 9,0 DEPREM", WHITE, 66, None),
                                                  ("11 REAKTÖR KENDİLİĞİNDEN DURDU", AMBER, 50, None)])
    kutu(img, t, Z["amerikan"], Z["sonra"] - 0.1, [("FUKUSHIMA DAIICHI", WHITE, 70, None), ("ŞEBEKE ELEKTRİĞİ YOK", WHITE, 62, None),
                                                   ("DİZEL: ≈ 40 DAKİKA", AMBER, 84, None)])
    kutu(img, t, Z["sonra"], Z["alti"] - 0.1, [("≈ 14 M TSUNAMİ", AMBER, 100, None), ("JENERATÖRLERİN ÇOĞU BOZULDU", WHITE, 52, None)])
    kutu(img, t, Z["alti"], Z["calisan"] - 0.1, [("6 REAKTÖRÜN 4'Ü", WHITE, 80, None), ("JENERATÖR GÜCÜ YOK", AMBER, 72, None)])
    kutu(img, t, Z["calisan"], Z["altinci"] - 0.1, [("ÜNİTE 1-2-3", WHITE, 74, None), ("BUHAR + AKÜ: SAATLERCE", CYAN, 60, None),
                                                    ("SONRA KALPLER KISMEN ERİDİ", AMBER, 52, Z["sonunda"])])
    kutu(img, t, Z["altinci"], Z["yani"] - 0.1, [("6. ÜNİTENİN 1 JENERATÖRÜ", WHITE, 56, None), ("ÇALIŞMAYA DEVAM ETTİ", CYAN, 64, None),
                                                 ("ÜNİTE 5 VE 6 GÜVENDE", AMBER, 66, Z["besinci"])])
    kutu(img, t, Z["yani"], END0, [("TEK BİR JENERATÖR", WHITE, 80, None), ("İKİ REAKTÖR", AMBER, 92, None)])
    numaralar(img, t, lambda tt: pc("lab", tt - (Z["alti"] - 0.1)), Z["alti"] + 0.2, Z["calisan"] - 0.2)


K.kur("render_fukusima_jenerator_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
