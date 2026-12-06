#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer santral yilin yuzde kacinda calisir? (santral-yilin-yuzde-kacinda-calisir.mp4), 1080x1920,
KALITE=2 (60 fps). 2026-12-06 yerel Shorts gorevi (Bolum 6: Isidan elektrige).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/santral-yilin-yuzde-kacinda-calisir.words.json.
Kaynak (2026-12-06 acilip okundu): ABD DOE Office of Nuclear Energy, "Nuclear Power is the Most Reliable Energy Source
and It's Not Even Close": "Nuclear energy has the highest capacity factor of any energy source."; "nuclear power plants
are producing maximum power more than 92% of the time during the year."; "they require less maintenance and are designed
to operate for longer stretches before refueling (typically every 1.5 or 2 years)."; "A typical nuclear reactor produces
1 gigawatt (GW) of electricity."; "you would need almost two coal ... plants (each of 1 GW size) to generate the same
amount of electricity onto the grid."
Gorsel: santral dis planlari render_sogutma_kulesi_3d.py, iletim hatti render_santral_elektrik_3d.py, turbin salonu
render_kaynar_su_3d.py, su alti yakit degisimi render_yakit_havuzu_3d.py'den; yeni: iki komur santrali (kazan binasi,
turbin binasi, iki baca, komur sahasi, konveyor; logo yok) + cevre_doldur. Ekranda yil cubugu (%92).
Kullanim: WORK=... KALITE=2 FPS=60 python render_kapasite_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_santral_elektrik_3d as se
import render_yakit_havuzu_3d as yh
import render_kontrol_cubugu_3d as kc
import render_reaktor_kritik_3d as rk
import santral
import yakit
if Q2:
    import cevre
from altyazi_kelime import Altyazi

NAME = "santral-yilin-yuzde-kacinda-calisir"
O = 1.0
NOTXT = os.environ.get("NOTXT") == "1"
WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS, encoding="utf-8"))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(ama=zt("ama"), amerikan=zt("Amerikan"), nukleer=zt("nükleer"), y92b=zt("%92'sinden", 2), bu2=zt("Bu", 2),
         neden=zt("Neden"), bakim=zt("bakım"), yakit=zt("yakıt"), yakit2=zt("Yakıt", 2), tipik=zt("Tipik"),
         gw=zt("gigawatt"), bak3=zt("Bakanlığa", 2), sebeke=zt("şebekeye"), iki3=zt("iki", 3), aradaki=zt("Aradaki"),
         zamanda=zt("zamanda"), devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

VURGU = [("%92'sinden", "1,5"), "%92'sinden", "yüksek", "", ("bakım", "uzun"), "1,5", "1 gigavat", "2 kömür", "zamanda",
         "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("bir", "buçuk"): "1,5", ("iki", "yılda"): "2 yılda", ("bir", "gigawatt"): "1 gigavat",
                                ("bir", "gigawatt'lık"): "1 gigavatlık", ("iki", "kömür"): "2 kömür"}, son=END0)

# ----------------------------------------------------------------- komur santrali (logosuz, genel bicim)
KOMUR = Mat(srgb((34, 32, 30)), 1.0, 0.0, pat="toprak", scale=1.5)
BACA = Mat(srgb((168, 164, 156)), 0.9, 0.0, pat="beton", scale=0.25)
BACA_K = Mat(srgb((150, 60, 50)), 0.85, 0.0, pat="boya", scale=0.5)
YIGIN = ("komur_yigin", lambda: m_lathe([(1.0, 0.0), (0.7, 0.35), (0.3, 0.62), (0.0, 0.7)], 40))


def komur_santrali(S, T, t=0.0):
    santral.building(S, T @ TRS((0, 0, 0)), 36, 62, 30, santral.PANEL, doors=1, windows=3)          # kazan binasi
    santral.building(S, T @ TRS((44, 0, 2)), 52, 28, 32, santral.PANEL_BEJ, doors=2, windows=5)      # turbin binasi
    for k, x in enumerate((-34.0, -50.0)):                                                          # iki baca
        S.add(CYL, T @ TRS((x, 80, -10), s=(4.2, 160, 4.2)), BACA)
        for y in (150.0, 156.0):
            S.add(CYL_LO, T @ TRS((x, y, -10), s=(4.35, 1.6, 4.35)), BACA_K)
        S.add(CYL_LO, align(tuple((T @ np.array([x, 6, -10, 1]))[:3]), tuple((T @ np.array([-18, 6, -10, 1]))[:3]), 1.6), santral.PANEL)
    for k in range(3):                                                                              # komur yiginlari
        S.add(YIGIN, T @ TRS((-30 + k * 34, 0, 70), ry(k), (16, 14, 11)), KOMUR)
    S.add(CYL_LO, align(tuple((T @ np.array([10, 2, 60, 1]))[:3]), tuple((T @ np.array([0, 40, 14, 1]))[:3]), 1.4), santral.PANEL)
    for k in range(5):
        q = np.array([10, 0, 60]) + (np.array([0, 0, 14]) - np.array([10, 0, 60])) * (k + 0.5) / 5
        h = 2 + 38 * (k + 0.5) / 5
        S.add(CYL_LO, align(tuple((T @ np.array([q[0], 0, q[2], 1]))[:3]), tuple((T @ np.array([q[0], h, q[2], 1]))[:3]), 0.35), santral.PANEL)
    for k in range(3):
        santral.tank(S, T @ TRS((85 + k * 14, 0, -20)), 5.0, 9.0)


def komur_sahne(t, cam, n=2):
    S = Sahne()
    sk.ortam(S)
    CV = Q2 and cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), sk.CIM_MAT)
    xs = (-115.0, 115.0) if n == 2 else (0.0,)
    for x in xs:
        S.add(BOX, TRS((x + 20, 0.05, 20), s=(220, 0.1, 150)), ZEMIN_MAT)
        komur_santrali(S, TRS((x, 0, 0)), t)
    S.add(BOX, TRS((0, 0.06, 110), s=(900, 0.1, 9)), ZEMIN_MAT.but(pat="asfalt", scale=1.0))
    if CV:
        bos = tuple((x + 20, 20, 120.0) for x in xs) + tuple((x, 110.0, 8.0) for x in range(-400, 401, 20))
        cevre.cevre_doldur(S, (0.0, 0.0, 20.0), 300.0, 61, "bina_gunduz", goz=cam.eye, t=t, bos=bos, gorus=())
    S.shadow_box = ((0, 0, 20), 320)
    S.exposure *= 0.9
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
cam_at = sk.cam_at
orbit = sk.orbit
TOP = sk.TOP


def lift(t, t0, yuk=3.0):
    def f(k):
        if k != yh.SEC[0]:
            return 0.0
        return 0.6 + yuk * sm(clamp01((t - t0) / 3.5))
    return f


def sh_a1(u, t):        # acilis: santral genis, kule
    return sk.dis_sahne(t, orbit(u, 0.55, 0.06, 760, 700, 60, 70, (-60, 170, -230), 52))


def sh_a2(u, t):        # iletim hatti: elektrik surekli
    return se.hat_sahne(t, cam_at((14 - 3 * u / 3, 2.0, 30), (0, 26, -60), 52))


def sh_a3(u, t):        # koruma kabi on planda
    return sk.dis_sahne(t, cam_at((60 - 25 * sm(u / 2.6), 26, 120), (-20, 70, -120), 50), poz=0.8)


def sh_y1(u, t):        # ama yakit: su alti cekirdek, bir demet kaldirilir
    x, z = yakit.core_positions()[yh.SEC[0]]
    return yh.cekirdek_kaldir(t, kc.ccam(u, (0.2, 6.4, 2.0), (0.1, 6.8, 1.8), (x, 4.6, z), (x, 5.6, z), 46, ap=0.03),
                              lift(t, Z["ama"]))


def sh_y2(u, t):        # cekirdek genis
    return yh.cekirdek_kaldir(t, kc.ccam(u, (0.4, 9.6, 2.6), (0.3, 9.2, 2.4), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.02),
                              lift(t, Z["ama"]))


def sh_d1(u, t):        # DOE: havadan santral
    return sk.dis_sahne(t, orbit(u, 0.9, 0.08, 420, 400, 330, 320, (-20, 0, -110), 48))


def sh_k1(u, t):        # nukleer santraller elektrik uretir: turbin salonu
    return se.ks.turbin_sahne(t, se.kcam(u, (6.0, 8.0, 18.0), (4.5, 7.6, 17.0), (-4.0, 2.5, 0), (-4.5, 2.5, 0), 48))


def sh_h1(u, t):        # %92: iletim hatti
    img = se.hat_sahne(t, cam_at((-10 + 2 * u, 3.0, 24), (2, 24, -70), 50))
    return (img.astype(np.float32) * 0.84).astype(np.uint8)          # turbin salonundan gecis: parlaklik sicramasi < %20


def sh_d2(u, t):
    return sk.dis_sahne(t, orbit(u, 0.35, -0.07, 330, 310, 230, 220, (0, 0, -90), 50))


def sh_g1(u, t):        # en yuksek oran: gol uzerinden
    eye = (-470 + 40 * sm(u / 2.5), 9, -60 - 20 * sm(u / 2.5))
    return sk.dis_sahne(t, cam_at(eye, (-40, 120, -230), 50))


def sh_g2(u, t):
    return sk.dis_sahne(t, cam_at((-250 - 30 * sm(u / 2.5), 30, 60), (-90, 70, -200), 48))


def sh_n1(u, t):        # neden: kule tepesi
    return sk.dis_sahne(t, orbit(u, 0.25, -0.05, 620, 590, 210, 230, TOP + (40, 70, 0), 34))


def sh_k2(u, t):        # daha az bakim: turbin salonu ters aci
    return se.ks.turbin_sahne(t, se.kcam(u, (-7.0, 6.0, 14.0), (-6.0, 5.6, 13.0), (1.0, 2.5, 0), (1.5, 2.5, 0), 48))


def sh_y3(u, t):        # yakit degistirmeden uzun sure: cekirdek, demetler yerinde
    return yh.cekirdek_kaldir(t, kc.ccam(u, (2.6, 9.4, 4.4), (2.2, 9.0, 4.8), (0, 4.6, 0), (0, 4.4, 0), 46, ap=0.02),
                              lambda k: 0.0, vinc=False)


def sh_d3(u, t):        # uzun sure calisma: kondenser binasindan kuleye
    return sk.dis_sahne(t, cam_at((140 - 20 * sm(u / 2), 70, 60), (-30, 40, -170), 46))


def sh_y4(u, t):        # yakit 1,5-2 yilda bir yenilenir: demet kaldirilir
    x, z = yakit.core_positions()[yh.SEC[0]]
    return yh.cekirdek_kaldir(t, kc.ccam(u, (x + 1.0, 4.8, z + 1.4), (x + 0.9, 5.4, z + 1.2), (x, 4.0, z), (x, 4.8, z), 44, ap=0.06),
                              lift(t, Z["yakit2"] - 0.5, 3.2))


def sh_y5(u, t):
    return yh.cekirdek_kaldir(t, kc.ccam(u, (0.4, 9.6, 2.6), (0.3, 9.2, 2.4), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.02),
                              lift(t, Z["yakit2"] - 0.5, 3.2))


def sh_t1(u, t):        # tipik reaktor 1 GW: santral, alcak
    return sk.dis_sahne(t, cam_at((60 - 25 * sm(u / 2.6), 26, 120), (-20, 70, -120), 50), poz=0.8)


def sh_t2(u, t):        # elektrik: hat
    return se.hat_sahne(t, cam_at((10 - 2 * u, 1.8, 18), (0, 30, -40), 54))


def sh_c1(u, t):        # ayni elektrik icin komur santralleri: genis
    return komur_sahne(t, cam_at((150 + 30 * sm(u / 3), 170, 640), (10, 30, 0), 48))


def sh_c2(u, t):        # bir komur santrali yakin
    return komur_sahne(t, cam_at((-25 - 20 * sm(u / 3), 40, 200), (-115, 50, 0), 46))


def sh_c3(u, t):        # neredeyse iki: iki santral yan yana
    return komur_sahne(t, cam_at((10, 300 - 20 * sm(u / 3), 760), (10, 20, 0), 46))


def sh_z1(u, t):        # fark zamanda: santral genis
    return sk.dis_sahne(t, orbit(u, 0.55, 0.08, 800, 760, 70, 80, (-60, 150, -230), 52))


def sh_z2(u, t):
    return sk.dis_sahne(t, orbit(u, 1.25, 0.08, 330, 300, 20, 26, TOP + (30, 40, 0), 58))


def sh_son(u, t):
    return sk.dis_sahne(t, orbit(u, 0.9, 0.05, 460, 440, 300, 290, (-20, 0, -110), 48))


SHOTS = [(-1.0, sh_a1), (2.4, sh_a2), (4.2, sh_a3), (Z["ama"] - 0.1, sh_y1), (8.2, sh_y2), (Z["amerikan"] - 0.1, sh_d1),
         (Z["nukleer"] - 0.1, sh_k1), (Z["y92b"] - 0.4, sh_h1), (16.4, sh_d2), (Z["bu2"] - 0.1, sh_g1), (20.0, sh_g2),
         (Z["neden"] - 0.1, sh_n1), (Z["bakim"] - 1.0, sh_k2), (Z["yakit"] - 0.1, sh_y3), (Z["yakit"] + 1.7, sh_d3), (Z["yakit2"] - 0.1, sh_y4),
         (Z["yakit2"] + 1.8, sh_y5), (Z["tipik"] - 0.1, sh_t1), (Z["gw"] - 0.3, sh_t2), (Z["bak3"] - 0.1, sh_c1),
         (Z["sebeke"] + 0.9, sh_c2), (Z["iki3"] - 0.1, sh_c3), (Z["aradaki"] - 0.1, sh_z1), (Z["zamanda"] - 0.4, sh_z2),
         (END0 + 1.6, sh_son)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def kutu_satir(img, t, a0, a1, rows, size, y0=420, x0=120, x1=960, r=0.25):
    k = win(t, a0, a1, r)
    koyu_kutu(img, x0, y0 - 70, x1, y0 - 70 + int(size * 1.18 * len(rows)) + 60, k)
    lines(img, rows, y0, k, size)


def yil_cubugu(img, t, a, t0, y=780):
    """365 gunluk yil cubugu: %92'ye kadar amber dolar (tam guc), kalan gri."""
    if a <= 0.003:
        return
    koyu_kutu(img, 140, y - 70, 940, y + 70, a)
    k = sm(clamp01((t - t0) / 1.2))
    bar(img, 180, y + 20, 720, 1.0, (70, 76, 88), h=30, a=a)
    bar(img, 180, y + 20, 720, 0.92 * k, AMBER, h=30, a=a)
    label(img, "1 YIL · TAM GÜÇ: %92+", 540, y - 30, a, 40, WHITE, F_B)


def yazilar(img, t):
    a = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 720, a)
    lines(img, [("YILIN %92'SİNDEN FAZLASI", WHITE)], 400, a, 64)
    label(img, "TAM GÜÇ", 540, 515, a, 110, AMBER, F_XB)
    lines(img, [("YAKIT: 1,5-2 YILDA BİR", CYAN)], 640, a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2), 62)
    yil_cubugu(img, t, a * (1 - fade(t, Z["ama"] - 0.2, Z["ama"] + 0.1)), 0.6)
    kutu_satir(img, t, Z["amerikan"], Z["y92b"] - 0.5, [("ABD ENERJİ", CYAN), ("BAKANLIĞI (DOE)", CYAN)], 64)
    k = win(t, Z["y92b"] - 0.4, Z["bu2"] - 0.1, 0.25)
    yil_cubugu(img, t, k, Z["y92b"] - 0.2, y=470)
    kutu_satir(img, t, Z["bu2"], Z["neden"] - 0.1, [("ENERJİ KAYNAKLARI", WHITE), ("İÇİNDE EN YÜKSEK", AMBER)], 72)
    kutu_satir(img, t, Z["neden"], Z["bakim"] - 0.4, [("NEDEN?", AMBER)], 120)
    kutu_satir(img, t, Z["bakim"] - 0.3, Z["yakit"] - 0.1, [("DAHA AZ", WHITE), ("BAKIM", AMBER)], 100)
    kutu_satir(img, t, Z["yakit"], Z["yakit2"] - 0.1, [("YAKIT DEĞİŞMEDEN", WHITE), ("UZUN ÇALIŞMA", AMBER)], 76)
    kutu_satir(img, t, Z["yakit2"], Z["tipik"] - 0.1, [("YAKIT", WHITE), ("1,5-2 YILDA BİR", AMBER)], 84)
    kutu_satir(img, t, Z["tipik"], Z["bak3"] - 0.1, [("TİPİK REAKTÖR", WHITE), ("YAKLAŞIK 1 GW", AMBER)], 84)
    kutu_satir(img, t, Z["bak3"], Z["iki3"] - 0.1, [("AYNI ELEKTRİK İÇİN", WHITE), ("1 GW'LIK KÖMÜR", AMBER),
                                                  ("SANTRALİNDEN", WHITE)], 70)
    kutu_satir(img, t, Z["iki3"], Z["aradaki"] - 0.1, [("NEREDEYSE", WHITE), ("2 TANE", AMBER)], 104)
    kutu_satir(img, t, Z["aradaki"], END0, [("FARK GÜÇTE DEĞİL,", WHITE), ("ZAMANDA", AMBER)], 84)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.2)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    for _ in range(2):
        koyu_kutu(img, 60, 380, 1020, 760, fade(t, END0 - 1.4, END0 + 1.8))
        koyu_kutu(img, 250, 1615, 830, 1705, fade(t, Z["devami"] - 0.1, Z["devami"] + 0.3))
    label(img, "KAYNAK", 540, 430, fade(t, END0 + 0.1, END0 + 0.45), 50, CYAN, F_B)
    rows = ["ABD Enerji Bakanlığı (DOE),", "Nuclear Power is the Most Reliable", "Energy Source and It's Not Even Close"]
    for i, r in enumerate(rows):
        label(img, r, 540, 520 + i * 56, fade(t, END0 + 0.2 + 0.08 * i, END0 + 0.55 + 0.08 * i), 36,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 6 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.3), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [141.3, 142.2, 143.4, 144.4, 145.1, 146.8, 146.5, 139.3, 129.1, 120.3, 112.6, 98.8, 86.7, 80.4, 74.5, 69.6, 71.0, 77.3, 82.9, 89.0, 101.5, 115.7, 123.5, 125.5, 114.7, 114.7, 114.6, 114.5, 114.5, 120.4, 120.7, 120.7, 122.6, 139.4, 139.2, 138.1, 129.7, 129.9, 130.1, 130.3, 119.5, 121.1, 138.1, 157.0, 158.9, 154.0, 139.3, 122.2, 108.8, 102.2, 89.7, 89.7, 89.7, 89.7, 102.2, 102.2, 102.2, 102.2, 89.7, 84.3, 82.8, 78.5, 76.5, 82.1, 88.1, 100.5, 114.2, 121.9, 132.4, 145.6, 154.5, 153.8, 143.4, 137.8, 137.9, 138.0, 138.1, 137.4, 127.0, 127.1, 127.3, 127.6, 128.2, 139.0, 139.0, 139.0, 139.0, 135.3, 135.5, 135.9, 150.7, 150.7, 150.6, 136.5, 122.8, 112.0, 99.9, 92.6, 84.9, 77.8]   # 2026-12-06 ham olcum (NORM=0 olc, analiz turu 2 sonrasi)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.5), t)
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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "."), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_kapasite_3d", frame, NFRAMES, NAME)
