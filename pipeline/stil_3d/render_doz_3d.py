#!/usr/bin/env python3
"""Gercekci 3D Short: Bir tomografi kac gogus rontgeni eder? (tomografi-kac-rontgen-eder.mp4), 1080x1920, KALITE=2 (60 fps).
2026-12-12 yerel Shorts gorevi (Bolum 7: Radyasyon ve doz).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.1). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/tomografi-kac-rontgen-eder.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynak (2026-12-12 acilip okundu): ABD NRC, "Doses in Our Daily Lives": "On average, Americans receive a radiation dose of
about 0.62 rem (620 millirem) each year. Half of this dose comes from natural background radiation. Most of this
background exposure comes from radon in the air, with smaller amounts from cosmic rays and the Earth itself. ... The other
half (0.31 rem or 310 mrem) comes from man-made sources of radiation, including medical, commercial, and industrial
sources. In general, a yearly dose of 620 millirem from all radiation sources has not been shown to cause humans any
harm."; tablo: X-Rays Dental 1.5, Chest 10; CT Head 200, Full body 1,000 (mrem); "Medical procedures account for nearly
all (96%) human exposure to man-made radiation. For example, a chest x-ray typically gives a dose of about 0.01 rem
(10 millirem) and a full-body CT gives a dose of 1 rem (1,000 mrem)".
Gorsel: hastanede gogus rontgeni odasi (dik detektor panosu, tavan kolonlu tup, hasta), bilgisayarli tomografi odasi
(halka gantri, kayan masa, yatan hasta), radon evi planlari (render_radon_3d: ev, kesit, oturma odasi, toprak), 2D doz
cubuklari (dogrusal olcek, 1.000 mrem = tam). Logo/marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_doz_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_basinc_kaynama_3d as rb
import render_radon_3d as rd
import santral
from altyazi_kelime import Altyazi

NAME = "tomografi-kac-rontgen-eder"
TOTAL = float(os.environ.get("TOTAL_SN", "49.55"))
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


Z = dict(ama=zt("ama"), amerikan=zt("Amerikan"), y620=zt("620"), bunun=zt("Bunun", 2), en=zt("En"), daha=zt("daha"),
         toprak=zt("toprak"), diger=zt("Diğer"), insan=zt("İnsan", 2), y96=zt("%96'sı"), kurulun=zt("Kurulun"),
         dis=zt("diş"), gogus=zt("göğüs", 2), bas=zt("baş"), tum=zt("tüm", 2), kurula=zt("Kurula"), y620b=zt("620", 2),
         yani=zt("Yani"), devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["100", "620", "doğal", "radon", "insan", "%96'sı", ("1,5", "1.000"), "gösterilmemiştir", "yüzlerce", "kanalda",
         "takip"]
AY = Altyazi(WORDS, O, VURGU, {("bir", "buçuk,"): "1,5,", ("1000",): "1.000", ("Kuruluna",): "Kurulu'na"}, son=END0)

kcam = rb.kcam
win2 = kc.win2

# ----------------------------------------------------------------- malzemeler (mat)
BEYAZ_C = Mat(srgb((214, 216, 218)), 0.6, 0.1, pat="boya", scale=0.6)
GRI_C = Mat(srgb((120, 126, 132)), 0.6, 0.4, pat="fircali", scale=0.8)
KOYU_C = Mat(srgb((40, 44, 50)), 0.7, 0.2)
MASA = Mat(srgb((70, 90, 120)), 0.7, 0.0, pat="boya", scale=0.6)
DUVAR = Mat(srgb((176, 190, 196)), 0.9, 0.0, pat="boya", scale=0.5)
ZEMIN_H = Mat(srgb((92, 104, 110)), 0.95, 0.0, pat="beton", scale=0.6)


def oda(S):
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.035, 0.04)
    S.exposure = 0.85
    S.shadow_box = ((0, 1.2, 0), 5.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(10, 0.1, 10)), ZEMIN_H)
    S.add(BOX, TRS((0, 1.5, -3.2), s=(10, 3.0, 0.1)), DUVAR)
    S.add(BOX, TRS((-4.2, 1.5, 0), s=(0.1, 3.0, 10)), DUVAR)
    for k in range(3):
        p = (-1.5 + k * 1.5, 2.95, 0.0)
        S.add(BOX, TRS(p, s=(1.0, 0.04, 0.5)), Mat((0.9, 0.9, 0.9), 0.5, emi=(1.6, 1.6, 1.55)))
        S.light(p, 6.0, (1.0, 1.0, 0.97), 0.8)


def rontgen_sahne(t, cam, isin=0.0):
    """gogus rontgeni: duvarda dik detektor panosu, karsida tavan kolonlu tup, panoya donuk hasta."""
    S = Sahne()
    oda(S)
    S.add(BOX, TRS((0.0, 1.3, -2.95), s=(0.5, 1.6, 0.2)), GRI_C)                  # kolon
    S.add(BOX, TRS((0.0, 1.4, -2.78), s=(0.6, 0.6, 0.14)), BEYAZ_C)               # detektor
    santral.human(S, TRS((0.0, 0, -2.45), ry(math.pi)), col=srgb((120, 160, 200)))
    S.add(BOX, TRS((0.0, 2.6, 0.6), s=(0.16, 0.8, 0.16)), GRI_C)                  # tavan kolonu
    S.add(BOX, TRS((0.0, 1.45, 0.6), s=(0.5, 0.4, 0.45)), BEYAZ_C)                # tup
    S.add(BOX, TRS((0.0, 1.45, 0.34), s=(0.3, 0.3, 0.1)), KOYU_C)                 # kolimator
    S.add(BOX, TRS((0.0, 2.95, 0.6), s=(0.3, 0.06, 4.0)), GRI_C)                  # tavan rayi
    if isin > 0:
        S.light((0.0, 1.45, 0.2), 1.0, (0.7, 0.85, 1.0), 0.8 * isin)
    S.add(BOX, TRS((3.0, 0.5, -2.0), s=(1.2, 1.0, 0.8)), BEYAZ_C)                 # konsol
    return ciz(S, cam, t)


def m_halka():
    return m_lathe([(0.38, -0.35), (0.95, -0.35), (0.95, 0.35), (0.38, 0.35), (0.38, -0.35)], 72, smooth=False)


HALKA = ("bt_halka", m_halka)


def bt_sahne(t, cam, masa_x=0.0):
    """bilgisayarli tomografi: halka gantri (eksen x), kayan masa, yatan hasta."""
    S = Sahne()
    oda(S)
    S.add(HALKA, TRS((0.0, 1.15, 0.0), rz(math.pi / 2), (1.0, 1.0, 1.0)), BEYAZ_C)
    S.add(BOX, TRS((0.0, 0.35, 0.0), s=(0.6, 0.7, 1.7)), BEYAZ_C)                 # gantri ayagi
    S.add(BOX, TRS((1.6, 0.4, 0.0), s=(1.8, 0.8, 0.6)), BEYAZ_C)                  # masa govdesi
    S.add(BOX, TRS((1.3 + masa_x, 0.86, 0.0), s=(2.2, 0.08, 0.5)), MASA)          # kayan tabla
    santral.human(S, TRS((2.2 + masa_x, 0.92, 0.0), rz(math.pi / 2) @ ry(math.pi / 2)), col=srgb((120, 160, 200)))
    S.add(BOX, TRS((-3.0, 0.5, 2.2), s=(1.0, 1.0, 0.8)), BEYAZ_C)
    return ciz(S, cam, t)


def mx(t):
    return -1.4 * sm(clamp01((t - Z["ama"] + 0.3) / 3.0)) if t < Z["diger"] else -1.4


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_r1(u, t):        # acilis: gogus rontgeni, yan
    return rontgen_sahne(t, kcam(u, (3.6, 2.1, 3.6), (3.3, 2.0, 3.3), (0.0, 1.3, -0.9), (0.0, 1.3, -1.0), 50), isin=win(t, 1.0, 1.6, 0.1))


def sh_r2(u, t):
    return rontgen_sahne(t, kcam(u, (-3.0, 2.2, 3.6), (-2.7, 2.1, 3.3), (0.0, 1.3, -1.0), (0.0, 1.3, -1.1), 50))


def sh_c1(u, t):        # ama tum vucut BT: genis
    return bt_sahne(t, kcam(u, (4.2, 2.4, 4.6), (3.8, 2.2, 4.2), (0.6, 1.0, 0.0), (0.4, 1.0, 0.0), 46), mx(t))


def sh_c2(u, t):
    return bt_sahne(t, kcam(u, (-3.2, 1.8, 3.4), (-2.9, 1.7, 3.1), (0.4, 1.1, 0.0), (0.4, 1.1, 0.0), 46), mx(t))


def sh_c3(u, t):        # yakin: halka ve masa
    return bt_sahne(t, kcam(u, (3.0, 2.2, 3.8), (2.7, 2.1, 3.5), (0.3, 1.1, 0.0), (0.3, 1.1, 0.0), 48), mx(t))


def sh_e1(u, t):        # Amerika'da bir kisi: ev
    return rd.dis_sahne(t, rd.lc(u, (9, 5.5, 30), (7, 5.0, 26), (0, 3.0, 0), (0, 3.0, 0), 44))


def sh_e2(u, t):
    return rd.dis_sahne(t, rd.lc(u, (-14, 4.0, 22), (-12, 4.2, 20), (0, 3.0, 0), (0, 3.2, 0), 44))


def sh_k1(u, t):        # dogal: ev kesiti
    return rd.kesit_sahne(t, rd.lc(u, (5, 2.0, 34), (4, 1.8, 31), (0, -1.6, 0), (0, -1.6, 0), 46))


def sh_k2(u, t):        # havadaki radon: oturma odasi
    return rd.kesit_sahne(t, rd.lc(u, (-3.4, 2.0, 9.5), (-3.0, 2.0, 9.0), (-1.4, 1.2, -1.8), (-1.4, 1.2, -1.8), 42), yer=0.0)


def sh_g1(u, t):        # kozmik isinlar: evden goge bakis
    return rd.dis_sahne(t, rd.lc(u, (6, 1.6, 16), (5.5, 1.6, 15), (0, 9.0, -4), (0, 10.0, -4), 50))


def sh_t1(u, t):        # toprak: kesit, yer alti
    return rd.sh_y3(u, t)


def sh_son(u, t):
    return bt_sahne(t, kcam(u, (4.2, 2.4, 4.6), (4.0, 2.4, 4.4), (0.4, 1.0, 0.0), (0.4, 1.0, 0.0), 46, dur=4.0), -1.4)


SHOTS = [(-1.0, sh_r1), (2.0, sh_r2), (Z["ama"] - 0.1, sh_c1), (6.3, sh_c3), (Z["amerikan"] - 0.1, sh_e1), (10.2, sh_e2),
         (Z["bunun"] - 0.1, sh_k1), (Z["en"] - 0.1, sh_k2), (Z["daha"] - 0.1, sh_g1), (Z["toprak"] - 0.4, sh_k1),
         (Z["diger"] - 0.1, sh_r2), (Z["insan"] - 0.1, sh_c1), (Z["y96"] + 1.2, sh_r1), (Z["kurulun"] - 0.1, sh_c2),
         (Z["gogus"] - 0.1, sh_c3), (Z["bas"] + 0.4, sh_c1), (Z["kurula"] - 0.1, sh_e1), (Z["y620b"] - 0.1, sh_k2),
         (Z["yani"] - 0.1, sh_r2), (Z["yani"] + 2.2, sh_c2), (END0, sh_son)]


# ----------------------------------------------------------------- 2D
def cubuklar(img, t):
    a = win(t, Z["kurulun"], Z["kurula"] - 0.1, 0.3)
    if a <= 0.003:
        return
    rb.koyu_kutu(img, 50, 330, 1030, 900, a)
    label(img, "DOZ (milirem)", 540, 380, a, 46, CYAN, F_B)
    rows = [("Diş röntgeni", 1.5, "1,5", "dis"), ("Göğüs röntgeni", 10, "10", "gogus"), ("Baş tomografisi", 200, "200", "bas"),
            ("Tüm vücut tomografisi", 1000, "1.000", "tum")]
    for i, (ad, v, vs, key) in enumerate(rows):
        k = a * fade(t, Z[key] - 0.15, Z[key] + 0.25)
        y = 450 + i * 110
        label(img, ad, 540, y, k, 40, WHITE, F_SB)
        x0, x1 = 110, 970
        w = max(6, int((x1 - x0) * v / 1000.0 * sm(clamp01((t - Z[key] + 0.1) / 0.8))))
        over = img.copy()
        cv2.rectangle(over, (x0, y + 34), (x0 + w, y + 74), AMBER if v >= 200 else CYAN, -1)
        cv2.addWeighted(over, k, img, 1 - k, 0, dst=img)
        label(img, vs, x0 + w - 70 if w > 760 else x0 + w + 70, y + 54, k, 38, NAVYTXT if w > 760 else WHITE, F_B)


def bolunme(img, t):
    a = win(t, Z["y620"] - 0.1, Z["insan"] - 0.1, 0.3)
    if a <= 0.003:
        return
    rb.koyu_kutu(img, 50, 330, 1030, 760, a)
    label(img, "YILDA ORTALAMA 620 mrem", 540, 390, a, 54, WHITE, F_B)
    x0, xm, x1, y = 110, 540, 970, 470
    over = img.copy()
    cv2.rectangle(over, (x0, y), (xm - 4, y + 70), (90, 170, 110), -1)
    k2 = fade(t, Z["diger"] - 0.1, Z["diger"] + 0.3)
    cv2.addWeighted(over, a, img, 1 - a, 0, dst=img)
    label(img, "doğal · 310", (x0 + xm) // 2, y + 120, a * fade(t, Z["bunun"], Z["bunun"] + 0.3), 40, WHITE, F_SB)
    if k2 > 0:
        over = img.copy()
        cv2.rectangle(over, (xm + 4, y), (x1, y + 70), AMBER, -1)
        cv2.addWeighted(over, a * k2, img, 1 - a * k2, 0, dst=img)
        label(img, "insan yapımı · 310", (xm + x1) // 2, y + 120, a * k2, 40, WHITE, F_SB)
    lines(img, [("radon > kozmik, toprak", CYAN)], 660, a * fade(t, Z["en"], Z["en"] + 0.3) * (1 - fade(t, Z["diger"] - 0.2, Z["diger"])), 44)


def yazilar(img, t):
    ka = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    rb.koyu_kutu(img, 60, 330, 1020, 720, ka)
    lines(img, [("GÖĞÜS RÖNTGENİ ≈ 10 mrem", WHITE), ("TÜM VÜCUT", WHITE), ("TOMOGRAFİSİ: 100 KATI", AMBER)], 400, ka, 76)
    k1 = win(t, Z["amerikan"], Z["y620"] - 0.2, 0.3)
    rb.koyu_kutu(img, 60, 330, 1020, 560, k1)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 390, k1, 54)
    bolunme(img, t)
    k3 = win(t, Z["insan"], Z["kurulun"] - 0.1, 0.3)
    rb.koyu_kutu(img, 60, 330, 1020, 640, k3)
    lines(img, [("İNSAN YAPIMI DOZUN", WHITE), ("%96'SI TIBBİ İŞLEM", AMBER)], 420, k3, 76)
    cubuklar(img, t)
    k5 = win(t, Z["kurula"], Z["yani"] - 0.1, 0.3)
    rb.koyu_kutu(img, 60, 330, 1020, 720, k5)
    lines(img, [("YILDA 620 mrem:", WHITE), ("ZARAR VERDİĞİ", AMBER), ("GÖSTERİLMEMİŞ", AMBER)], 400, k5, 76)
    k6 = win(t, Z["yani"] + 0.1, END0, 0.25)
    rb.koyu_kutu(img, 60, 330, 1020, 640, k6)
    lines(img, [("DOZ, İŞLEME GÖRE", WHITE), ("YÜZLERCE KAT DEĞİŞİR", AMBER)], 420, k6, 74)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC):", "Doses in Our Daily Lives"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 7 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [167.9, 168.5, 169.1, 170.7, 165.0, 165.3, 165.9, 166.5, 169.2, 178.6, 178.9, 179.7, 180.7, 175.0, 164.1, 144.0, 134.8, 129.6, 129.7, 129.8, 128.7, 124.2, 124.8, 125.6, 126.5, 127.3, 127.9, 128.1, 130.6, 130.8, 130.7, 130.5, 130.2, 116.4, 117.8, 125.5, 143.1, 152.8, 146.5, 130.8, 137.6, 156.8, 165.5, 166.0, 166.7, 167.4, 180.5, 180.8, 181.1, 181.5, 181.8, 167.1, 167.4, 164.9, 144.7, 141.6, 140.8, 139.9, 140.8, 160.5, 181.4, 182.2, 181.9, 180.6, 180.6, 181.0, 181.4, 181.7, 181.9, 174.9, 161.3, 141.5, 132.5, 129.3, 129.3, 118.0, 116.5, 116.1, 115.8, 115.4, 115.1, 120.8, 130.3, 148.6, 158.8, 166.1, 165.9, 145.6, 141.8, 141.1, 146.1, 166.5, 164.0, 145.7, 129.1, 114.1, 100.0, 87.8, 84.1]   # 2026-12-12 ham olcum (NORM=0 olc)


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
        cli("render_doz_3d", frame, NFRAMES, NAME)
