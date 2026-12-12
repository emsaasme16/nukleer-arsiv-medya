#!/usr/bin/env python3
"""Gercekci 3D Short: Kullanilmis yakitta enerjinin %90'i kalir mi? (kullanilmis-yakitta-yuzde-90-enerji-kalir-mi.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-12 yerel Shorts gorevi (Bolum 9: Kullanilmis yakit ve atik).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.2). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/kullanilmis-yakitta-yuzde-90-enerji-kalir-mi.words.json (kapanis V2 kaydindan eklendi; +-0,05 sn).
Kaynak (2026-12-12 acilip okundu): ABD DOE Office of Nuclear Energy, "5 Fast Facts about Spent Nuclear Fuel"
(energy.gov/ne/articles/5-fast-facts-about-spent-nuclear-fuel): "The fuel used in today's commercial reactors is made up
of small ceramic pellets of low-enriched uranium oxide. The fuel pellets are stacked vertically and encased in a metallic
cladding to form a fuel rod. These fuel rods are bundled together into tall fuel assemblies"; "The fuel is a solid when it
goes into the reactor and a solid when it comes out."; "initially stored in steel-lined concrete pools surrounded by
water. It's later removed from the pools and placed into dry storage casks that are made of steel and concrete";
"Spent nuclear fuel can be recycled to make new fuel and byproducts. More than 90% of its potential energy still remains
in the fuel, even after five years of operation in a reactor."; "The United States does not currently recycle spent
nuclear fuel but foreign countries, such as France, do."; "some advanced reactor designs in development that could
consume or run on spent nuclear fuel in the future"; "some in the industry actually consider it a valuable resource".
Gorsel: su alti cekirdekten kaldirilan demet (render_yakit_havuzu_3d), 2D enerji cubugu (%90+ amber), seramik peletler,
kesitli yakit cubugu ve demet (render_yakit_peleti_3d), su dolu kanal, havuz binasi, su alti raflar, kuru depolama
kaplari (KALITE=2'de cevre dolu), santral dis planlari (render_sogutma_kulesi_3d; genel model, bayrak/logo yok).
Kullanim: WORK=... KALITE=2 FPS=60 python render_yakit_enerji_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_basinc_kaynama_3d as rb
import render_yakit_havuzu_3d as hv
import render_yakit_peleti_3d as yp
import render_sogutma_kulesi_3d as sk
from altyazi_kelime import Altyazi

NAME = "kullanilmis-yakitta-yuzde-90-enerji-kalir-mi"
TOTAL = float(os.environ.get("TOTAL_SN", "46.45"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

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


Z = dict(ama=zt("ama"), bunu=zt("Bunu"), peki=zt("Peki"), kucuk=zt("Küçük"), tupler=zt("tüplere"),
         tupler2=zt("tüpler"), reaktore=zt("reaktöre", 1), yakit2=zt("Yakıt", 2), cikar=zt("çıkar"), once=zt("Önce"),
         suyun=zt("suyun"), sonra=zt("sonra"), kuru=zt("kuru"), oysa=zt("Oysa"), geri=zt("geri"), fransa=zt("Fransa"),
         amerika=zt("Amerika"), gelecekte=zt("Gelecekte"), dogrudan=zt("doğrudan"), yani=zt("Yani"),
         sektorde=zt("sektörde"), devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["%90'ından", "Bakanlığı", "yakıta", "peletler", "katı", ("havuzlarda", "kaplara"), "dönüştürülüp", "Fransa",
         "yapmıyor", "reaktörler", "değerli", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {}, son=END0)

kcam = rb.kcam
win2 = kc.win2
POS = yakit.core_positions()
SEC = hv.SEC


# ----------------------------------------------------------------- cekirdek: demet kaldirma / indirme
def lift_tek(t):
    def f(k):
        return 0.6 + 2.6 * sm(clamp01((t + 0.8) / 4.5)) if k == SEC[0] else 0.0
    return f


def lift_hepsi(t0, yukari=True):
    """SEC demetleri sirayla kalkar (yukari) ya da yerine iner (asagi)."""
    def mk(t):
        def f(k):
            i = SEC.index(k)
            s = t0 + (i % 26) * 0.07
            a = sm(clamp01((t - s) / 1.4))
            return 3.6 * a if yukari else 3.6 * (1 - a)
        return f
    return mk


def sh_a1(u, t):        # acilis: su alti cekirdek, bir demet kaldirilir
    x, z = POS[SEC[0]]
    return hv.cekirdek_kaldir(t, kc.ccam(u, (0.2, 6.4, 2.0), (0.1, 6.8, 1.8), (x, 4.6, z), (x, 5.6, z), 46, ap=0.03), lift_tek(t))


def sh_a2(u, t):        # demet suyun icinde yukari cikar: yakin, alcak
    x, z = POS[SEC[0]]
    y = lift_tek(t)(SEC[0])
    return hv.cekirdek_kaldir(t, kc.ccam(u, (x + 1.0, 4.6 + y * 0.5, z + 1.4), (x + 0.9, 5.0 + y * 0.6, z + 1.2),
                                         (x, 3.8 + y * 0.7, z), (x, 4.2 + y * 0.8, z), 44, ap=0.06), lift_tek(t))


def sh_a3(u, t):        # ama %90: genis su alti bakis, kaldirilan demet
    x, z = POS[SEC[0]]
    return hv.cekirdek_kaldir(t, kc.ccam(u, (x - 2.2, 6.6, z + 3.0), (x - 2.0, 6.9, z + 2.6), (x, 4.6, z), (x, 5.0, z), 46,
                                         ap=0.03), lift_tek(t))


def sh_b1(u, t):        # Enerji Bakanligi: cekirdek genis, demetler sirayla kalkar
    return hv.cekirdek_kaldir(t, kc.ccam(u, (0.4, 9.6, 2.6), (0.3, 9.2, 2.4), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.02),
                              lift_hepsi(Z["bunu"] + 0.2)(t), vinc=False)


def sh_q1(u, t):        # peki bu yakita ne oluyor: tek demet, asagidan yukari
    return yp.demet_sahne(t, yp.kam((1.4, 0.8 + 1.2 * u, 2.2), (0.0, 1.0 + 1.2 * u, 0.0), 44, ap=0.1))


def sh_p1(u, t):        # kucuk seramik peletler: yakin
    return yp.seramik_sahne(t, yp.kam((0.06 - 0.01 * u, 0.06, 0.09), (0.0, 0.005, 0.0), 34, near=0.002, far=5, ap=0.4))


def sh_p2(u, t):        # metal tuplere dizilir
    n = int(clamp01((t - Z["tupler"] + 0.6) / 1.6) * yp.NPEL)
    cx = -0.13 + 0.03 * u
    return yp.cubuk_sahne(t, yp.kam((cx + 0.03, 0.06, 0.13), (cx, 0.004, 0.0), 36, near=0.003, far=10, ap=0.3),
                          n_in=n, plug=0.0)


def sh_p3(u, t):        # tupler demet olur: ustten 17x17
    return yp.demet_sahne(t, yp.kam((0.35 + 0.05 * u, 4.9, 0.45), (0.0, 3.9, 0.0), 40, ap=0.08))


def sh_r1(u, t):        # reaktore girer: demetler yerine iner
    return hv.cekirdek_kaldir(t, kc.ccam(u, (-0.6, 12.5, 3.0), (-0.4, 12.0, 2.8), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.02),
                              lift_hepsi(Z["reaktore"] - 0.6, yukari=False)(t), vinc=False)


def sh_k1(u, t):        # kati girer, kati cikar: su dolu kanalda tasinan demet
    return hv.kanal(t, kc.ccam(u, (1.2, 2.6, 4.0), (1.0, 2.3, 4.6), (0, 0.6, -3.0), (0, 0.6, -2.4), 50, ap=0.03),
                    t - Z["yakit2"])


def sh_h1(u, t):        # havuz binasi genis
    return hv.havuz_sahne(t, kcam(u, (9.0, 7.5, 12.0), (8.0, 7.0, 11.0), (-1.0, -2.0, 0), (-1.2, -2.2, 0), 50))


def sh_i1(u, t):        # suyun altinda: raflar
    return hv.su_alti_raf(t, kc.ccam(u, (1.5, -5.0, 4.0), (1.2, -5.4, 3.4), (0, -7.6, 0), (0, -7.6, 0), 46, ap=0.04))


def sh_d1(u, t):        # kuru depolama kaplari
    return hv.kuru_kap(t, kcam(u, (16.0, 4.0, 18.0), (14.0, 4.6, 17.0), (-2.0, 3.0, 0), (-3.0, 3.0, 0), 46))


def sh_d2(u, t):
    return hv.kuru_kap(t, kcam(u, (8.0, 3.2, 22.0), (6.5, 3.4, 21.0), (-6.0, 3.0, 0.0), (-6.5, 3.0, 0.0), 44))


def sh_c1(u, t):        # oysa bu yakit: kesitli yakit cubugu
    return yp.cubuk_sahne(t, yp.kam((0.02 + 0.03 * u, 0.07, 0.16), (0.04, 0.004, 0.0), 38, near=0.003, far=10, ap=0.25))


def sh_c2(u, t):        # yeni yakita cevrilebilir: taze demet, yukaridan asagi yan bakis
    return yp.demet_sahne(t, yp.kam((-1.6, 3.4 - 0.8 * u, 2.0), (0.0, 3.0 - 0.8 * u, 0.0), 44, ap=0.1))


def sh_f1(u, t):        # Fransa: santral dis plan (genel model)
    return sk.sh_reaktor(u, t)


def sh_us1(u, t):       # Amerika su an yapmiyor: kaplar bekler
    return hv.kuru_kap(t, kcam(u, (-15.0, 3.6, 16.0), (-13.5, 3.8, 15.0), (2.0, 3.0, 0.0), (2.5, 3.0, 0.0), 46))


def sh_g1(u, t):        # gelecekte yeni reaktorler: havadan santral
    return sk.sh_dongu1(u, t)


def sh_g2(u, t):
    return sk.sh_a1(u, t)


def sh_y1(u, t):        # yani: su alti raflar
    return hv.su_alti_raf(t, kc.ccam(u, (0.5, -4.4, 4.6), (0.3, -4.8, 4.0), (0, -7.6, 0), (0, -7.6, 0), 46, ap=0.04))


def sh_y2(u, t):        # degerli kaynak: havuz genis
    return hv.havuz_sahne(t, kcam(u, (-9.0, 8.0, 11.0), (-8.4, 7.4, 10.0), (0.5, -2.0, 0), (0.6, -2.2, 0), 50), sicak=0.3)


def sh_son1(u, t):
    return hv.havuz_sahne(t, kcam(u, (-9.0, 8.0, 11.0), (-8.6, 8.2, 10.6), (0.5, -2.0, 0), (0.5, -2.0, 0), 50, dur=4.0), sicak=0.3)


SHOTS = [(-1.0, sh_a1), (2.3, sh_a2), (Z["ama"] - 0.1, sh_a3), (6.6, sh_b1), (Z["peki"] - 0.1, sh_q1),
         (Z["kucuk"] - 0.1, sh_p1), (Z["tupler"] - 0.5, sh_p2), (Z["tupler2"] - 0.1, sh_p3), (Z["reaktore"] - 0.4, sh_r1),
         (Z["yakit2"] - 0.1, sh_k1), (Z["once"] - 0.1, sh_h1), (Z["suyun"] - 0.1, sh_i1), (Z["sonra"] - 0.1, sh_d1),
         (Z["kuru"] - 0.1, sh_d2), (Z["oysa"] - 0.1, sh_c1), (Z["geri"] - 0.1, sh_c2), (Z["fransa"] - 0.1, sh_f1),
         (Z["amerika"] - 0.1, sh_us1), (Z["gelecekte"] - 0.1, sh_g1), (Z["dogrudan"] - 0.1, sh_g2),
         (Z["yani"] - 0.1, sh_y1), (Z["sektorde"] - 0.1, sh_y2), (END0, sh_son1)]


# ----------------------------------------------------------------- 2D enerji cubugu
def enerji_cubugu(img, t):
    a = win(t, Z["ama"] - 0.05, Z["peki"] - 0.2, 0.3)
    if a <= 0.003:
        return
    x0, x1, y0, y1 = 110, 970, 900, 990
    k = sm(clamp01((t - Z["ama"]) / 1.2))          # amber dolar (yuzde 90+)
    xs = x0 + int((x1 - x0) * 0.09)                 # ilk %9: kullanilan (gri)
    over = img.copy()
    cv2.rectangle(over, (x0 - 14, y0 - 14), (x1 + 14, y1 + 14), (8, 14, 30), -1)
    cv2.rectangle(over, (x0, y0), (xs, y1), (96, 104, 116), -1)
    cv2.rectangle(over, (xs, y0), (xs + int((x1 - xs) * k), y1), AMBER, -1)
    cv2.rectangle(over, (x0, y0), (x1, y1), WHITE, 3, cv2.LINE_AA)
    cv2.addWeighted(over, a, img, 1 - a, 0, dst=img)
    blit(img, pill("%90'dan FAZLASI HÂLÂ İÇİNDE", F_B, 46, NAVYTXT, AMBER, padx=24, pady=12, fill=AMBER, fill_a=0.95),
         540, y1 + 70, op=a * fade(t, Z["ama"] + 0.6, Z["ama"] + 1.0))
    label(img, "KALAN ENERJİ", 540, y0 - 60, a, 44, WHITE, F_B)


def yazilar(img, t):
    ka = (1.0 - fade(t, Z["bunu"] - 0.3, Z["bunu"])) * fade(t, -0.2, 0.15)
    rb.koyu_kutu(img, 60, 330, 1020, 720, ka)
    lines(img, [("5 YIL REAKTÖRDE", WHITE), ("AMA ENERJİSİNİN", WHITE), ("%90+ HÂLÂ İÇİNDE", AMBER)], 400, ka, 84)
    enerji_cubugu(img, t)
    lines(img, [("ABD ENERJİ", CYAN), ("BAKANLIĞI (DOE)", CYAN)], 400, win2(t, Z["bunu"], Z["peki"] - 0.1, 0.3, 0.3), 64)
    lines(img, [("SERAMİK PELET", WHITE), ("ÇUBUK · DEMET", AMBER)], 420, win(t, Z["kucuk"] + 0.1, Z["yakit2"] - 0.1, 0.25), 78)
    lines(img, [("KATI GİRER", WHITE), ("KATI ÇIKAR", AMBER)], 420, win(t, Z["yakit2"] + 0.1, Z["once"] - 0.1, 0.25), 92)
    rb.koyu_kutu(img, 60, 340, 1020, 600, win(t, Z["once"] + 0.1, Z["oysa"] - 0.1, 0.25))
    lines(img, [("1 · ÇELİK KAPLI", WHITE), ("BETON HAVUZ", CYAN)], 420, win(t, Z["once"] + 0.1, Z["sonra"] - 0.1, 0.25), 84)
    lines(img, [("2 · ÇELİK + BETON", WHITE), ("KURU KAPLAR", AMBER)], 420, win(t, Z["sonra"] + 0.1, Z["oysa"] - 0.1, 0.25), 84)
    ka2 = win(t, Z["oysa"] + 0.1, Z["fransa"] - 0.1, 0.25)
    rb.koyu_kutu(img, 60, 340, 1020, 640, ka2)
    lines(img, [("GERİ DÖNÜŞTÜRÜLÜP", WHITE), ("YENİ YAKIT OLABİLİR", AMBER)], 420, ka2, 76)
    cardl(img, ["FRANSA: geri dönüştürüyor"], 540, 560, win2(t, Z["fransa"], Z["amerika"] - 0.1, 0.3, 0.3), 54, amber=True)
    cardl(img, ["ABD: şu an dönüştürmüyor"], 540, 560, win2(t, Z["amerika"], Z["gelecekte"] - 0.1, 0.3, 0.3), 54)
    rb.koyu_kutu(img, 40, 330, 1040, 700, win(t, Z["gelecekte"] + 0.1, Z["yani"] - 0.1, 0.25))
    lines(img, [("GELECEKTE BAZI", WHITE), ("YENİ REAKTÖRLER", CYAN), ("BU YAKITLA ÇALIŞABİLİR", CYAN)], 400,
          win(t, Z["gelecekte"] + 0.1, Z["yani"] - 0.1, 0.25), 70)
    ka3 = win(t, Z["yani"] + 0.2, END0, 0.25)
    rb.koyu_kutu(img, 60, 340, 1020, 640, ka3)
    lines(img, [("SADECE ATIK DEĞİL", WHITE), ("DEĞERLİ BİR KAYNAK", AMBER)], 420, ka3, 80)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Enerji Bakanlığı (DOE):", "5 Fast Facts about", "Spent Nuclear Fuel"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 9 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [66.9, 65.3, 63.7, 62.4, 61.6, 68.6, 60.2, 52.8, 58.8, 60.1, 61.6, 62.4, 62.8, 67.9, 70.1, 70.8, 71.6, 70.8, 69.8, 66.5, 65.5, 65.2, 63.4, 59.9, 67.2, 67.4, 66.8, 64.2, 67.4, 76.9, 81.1, 71.6, 62.8, 62.8, 71.6, 81.6, 87.2, 90.1, 89.8, 95.0, 108.3, 115.1, 114.8, 111.9, 98.1, 98.1, 98.1, 111.9, 111.9, 111.9, 111.9, 111.9, 109.7, 96.2, 89.0, 85.4, 85.4, 86.1, 89.8, 92.3, 99.5, 113.4, 129.3, 137.9, 147.7, 142.2, 144.9, 142.6, 144.3, 137.7, 128.9, 118.9, 111.5, 104.7, 98.4, 86.3, 86.3, 86.3, 86.3, 86.3, 98.4, 105.0, 112.2, 115.5, 115.6, 114.8, 104.7, 94.8, 87.7, 78.0, 68.4, 60.0]   # 2026-12-12 ham olcum (NORM=0 olc)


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
        cli("render_yakit_enerji_3d", frame, NFRAMES, NAME)
