#!/usr/bin/env python3
"""Gercekci 3D Short: 100 kilo buharda ne kadar su kalir? (yuz-kilo-buharda-ne-kadar-su-kalir.mp4), 1080x1920,
KALITE=2 (60 fps). 2026-12-12 yerel Shorts gorevi (Bolum 5: reaktorun ici, buhar ureteci).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.2). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/yuz-kilo-buharda-ne-kadar-su-kalir.words.json (kapanis V2 kaydindan eklendi; +-0,05 sn).
Kaynak (2026-12-12 acilip okundu): ABD NRC, Reactor Concepts Manual, bolum 4 "Pressurized Water Reactor Systems",
s. 4-11: "Inside of the steam generator, the hot reactor coolant flows inside of the many tubes. The secondary coolant,
or feedwater, flows around the outside of the tubes, where it picks up heat from the primary coolant. When the feedwater
absorbs sufficient heat, it starts to boil and form steam. ... the steam/water mixture passes through multiple stages of
moisture separation. One stage causes the mixture to spin, which slings the water to the outside. The water is then
drained back to be used to make more steam. The drier steam is routed to the second stage of separation. In this stage,
the mixture is forced to make rapid changes in direction. Because of the steam's ability to change direction and the
water's inability to change, the steam exits the steam generator, and the water is drained back for reuse. The two stage
process of moisture removal is so efficient at removing the water that for every 100 pounds of steam that exits the
steam generator, the water content is less than 0.25 pounds. It is important to maintain the moisture content of the
steam as low as possible to prevent damage to the turbine blading." s. 4-20: "Since the primary and secondary systems
are physically separated from each other (by the steam generator tubes), the secondary system will contain little or no
radioactive material." (100 pound'da 0,25 pound = 100 kg'da 0,25 kg; ayni oran.)
Gorsel: yari kesitli buhar ureteci (../uzun_3d/modeller/birincil.buhar_ureteci_kesit: ters U tuplerde sicak birincil
su, tuplerin arasinda kaynama, siklon ayiricilarda donen karisim, kurutucular, kuru buhar), koruma kabi ici
(render_pompa_3d.kabin), turbin salonu (render_kaynar_su_3d.turbin_sahne). Logo/marka yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_buhar_ureteci_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_basinc_kaynama_3d as rb
import render_kaynar_su_3d as ks
import render_sogutma_kulesi_3d as sk
import render_pompa_3d as rp
import birincil as bi
from altyazi_kelime import Altyazi

NAME = "yuz-kilo-buharda-ne-kadar-su-kalir"
TOTAL = float(os.environ.get("TOTAL_SN", "53.05"))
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


Z = dict(ama=zt("ama"), burasi=zt("Burası"), amerikan=zt("Amerikan"), reaktorden=zt("reaktörden"),
         besleme=zt("Besleme"), iki=zt("İki"), aralarinda=zt("Aralarında"), yuzden=zt("yüzden"), peki=zt("Peki"),
         ilk=zt("İlk"), disari=zt("dışarı"), ikinci=zt("İkinci", 2), doner=zt("döner"), sonuc=zt("Sonuç"),
         cunku=zt("Çünkü"), turbin=zt("türbin"), devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
Z["bu_y"] = Z["yuzden"] - 0.15
END0 = Z["devami"] - 0.15

VURGU = ["çeyrek", "üreteci", "tüpün", "kaynar", "karışmaz", "duvarı", "radyoaktif", "kurur", "döndürülür", "ani",
         "dönemez", "100", "türbin", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("üretici",): "üreteci", ("Kuruluna",): "Kurulu'na"}, son=END0)

kcam = rb.kcam

# ----------------------------------------------------------------- kesitli buhar ureteci (salon)
TS = TRS((0.0, 6.0, 0.0))           # tup aynasi merkezi; ayaklar yere (y=0) iner
ZEMIN_SG = Mat(srgb((84, 86, 88)), 0.95, 0.0, pat="beton", scale=0.4)
DUVAR_SG = Mat(srgb((98, 100, 102)), 0.93, 0.0, pat="beton", scale=0.3)


def sg_sahne(t, cam, akis=1.0, kaynama=1.0, ayirici=1.0, poz=0.8):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.35, 0.75, 0.6))
    S.sun_col = (0.95, 0.95, 1.0)
    S.amb, S.env = 0.38, 0.3
    S.exposure = poz
    S.shadow_box = ((0, 12, 0), 14.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(80, 0.1, 80)), ZEMIN_SG)
    S.add(BOX, TRS((0, 16, -9), s=(80, 32, 0.6)), DUVAR_SG)
    bi.buhar_ureteci_kesit(S, TS, t=t, akis=akis, kaynama=kaynama, ayirici_don=0.0)
    # modeldeki tup sargisi on yariya (kameraya) dusuyor ve tup demetini gri bir perdeyle ortuyor: arka yariyla degistir
    S.items = [it for it in S.items if it[0] != "sg_sargi"]
    S.add(("sg_sargi_arka", lambda: bi.yakit.m_arc_tube(1.62, 1.6, math.pi, 2 * math.pi, 48)),
          TS @ TRS((0, 5.3, 0), s=(1, 10.0, 1)), bi.CELIK_IC)
    if ayirici > 0:
        ayirici_akis(S, t, ayirici)
        kurutucu_akis(S, t, ayirici)
    for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi):                       # ayaklar
        S.add(CYL_LO, TS @ TRS((math.cos(a) * 1.1, -4.2, math.sin(a) * 1.1), s=(0.18, 3.6, 0.18)),
              Mat(srgb((92, 96, 100)), 0.8, 0.2, pat="boya"))
    for k in range(5):                                                         # duvar lambalari
        p = (-12 + k * 6.0, 26.0, -6.0)
        S.add(BOX, TRS(p, s=(1.4, 0.12, 0.5)), Mat((0.9, 0.9, 0.9), 0.5, emi=(2.2, 2.2, 2.1)))
        S.light(p, 24.0, (1.0, 0.98, 0.94), 0.9)
    S.light((0.0, 12.0, 8.0), 18.0, (0.9, 0.95, 1.0), 0.5)                       # kesite dolgu isigi
    return ciz(S, cam, t)


def _p(S, x, y, z, size, rgba):
    p = TS @ np.array([x, y, z, 1.0])
    S.particle(tuple(p[:3]), size, rgba, kind=0, add=True)


AYIRICI_X = (-1.4, -0.7, 0.0, 0.7, 1.4)


def ayirici_akis(S, t, k=1.0):
    """1. asama (siklon ayiricilar, on sira): karisim sarmal donerek yukselir (beyaz), savrulan su damlalari
    disa ve asagi akar (mavi). Ayiricilar yerel y 13,9..15,9, z -0,4, yaricap 0,26."""
    rng = np.random.default_rng(17)
    for x0 in AYIRICI_X:
        for j in range(30):
            ph = rng.uniform(0, 1)
            u = (ph + t * 0.55) % 1.0
            a = u * 6 * math.pi + x0 * 3
            y = 13.95 + u * 1.9
            x, z = x0 + math.cos(a) * 0.31, -0.4 + math.sin(a) * 0.31
            if z < -0.4:
                continue
            _p(S, x, y, z, 0.045, (0.9, 0.95, 1.0, 0.8 * k))
        for j in range(5):                                  # savrulan damlalar: disa ve asagi
            ph = rng.uniform(0, 1)
            u = (ph + t * 0.8) % 1.0
            a = rng.uniform(-0.3, math.pi + 0.3)
            r = 0.32 + u * 0.25
            _p(S, x0 + math.cos(a) * r, 15.2 - u * 1.2, -0.4 + abs(math.sin(a)) * r, 0.03, (0.35, 0.7, 1.0, 0.85 * k))


def kurutucu_akis(S, t, k=1.0):
    """2. asama (kurutucular, yerel y ~16,85..17,55, z on yuz ~ -0,1): buhar zikzakla yukari gecer (beyaz),
    yon degistiremeyen damlalar ayrilip asagi duser (mavi)."""
    rng = np.random.default_rng(23)
    for x0 in (-1.2, 0.0, 1.2):
        for j in range(30):
            ph = rng.uniform(0, 1)
            u = (ph + t * 0.45) % 1.0
            y = 16.5 + u * 1.5
            tri = abs(((y * 4.0) % 2.0) - 1.0) * 2 - 1           # -1..1 zikzak
            _p(S, x0 - 0.3 + rng.uniform(0, 0.6) * 0.3 + 0.22 * tri, y, -0.05, 0.035, (0.92, 0.96, 1.0, 0.8 * k))
        for j in range(6):
            ph = rng.uniform(0, 1)
            u = (ph + t * 0.7) % 1.0
            _p(S, x0 + rng.uniform(-0.4, 0.4), 16.9 - u * 0.9, -0.05, 0.03, (0.35, 0.7, 1.0, 0.85 * k))


def sy(y):
    """tup aynasina gore yukseklik -> dunya y."""
    return 6.0 + y


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: kesitli buhar ureteci, tam boy
    return sg_sahne(t, kcam(u, (5.0, 15.0, 27.0), (4.2, 15.0, 25.0), (0.0, 14.5, 0.0), (0.0, 14.8, 0.0), 46))


def sh_a2(u, t):        # ama: ust bolum, ayiricilar ve kuru buhar
    return sg_sahne(t, kcam(u, (3.0, sy(17.8), 10.5), (2.4, sy(17.5), 9.6), (0.0, sy(15.6), -0.5), (0.0, sy(15.8), -0.5), 46))


def sh_k1(u, t):        # burasi bir buhar ureteci: koruma kabi ici (1. dongu)
    return rp.kabin(t, kcam(u, (-17.5, 15.0, 1.5), (-17.0, 14.4, 2.6), (-8.1, 16.0, 8.1), (-8.1, 15.6, 8.1), 50))


def sh_k2(u, t):
    return rp.kabin(t, kcam(u, (2.0, 30.0, -3.0), (1.0, 29.0, -2.0), (-8.1, 14.0, 8.1), (-8.1, 14.0, 8.1), 50))


def sh_t1(u, t):        # sicak su tuplerin icinden: tup demeti orta plan
    return sg_sahne(t, kcam(u, (2.2, sy(5.5), 10.5), (1.6, sy(5.2), 9.6), (0.0, sy(5.0), -0.5), (0.0, sy(5.0), -0.5), 46), kaynama=0.25)


def sh_t2(u, t):        # besleme suyu disarida kaynar
    return sg_sahne(t, kcam(u, (-2.0, sy(7.5), 8.0), (-1.6, sy(7.0), 7.4), (0.0, sy(6.5), -0.5), (0.0, sy(6.5), -0.5), 46))


def sh_t3(u, t):        # iki su karismaz: tup duvari yakin
    return sg_sahne(t, kcam(u, (0.9, sy(3.6), 4.6), (0.7, sy(3.4), 4.2), (0.0, sy(3.4), -0.4), (0.0, sy(3.4), -0.4), 44))


def sh_tb1(u, t):       # ikinci devre: turbin salonu genis
    return ks.turbin_sahne(t, kcam(u, (6.0, 8.0, 18.0), (4.5, 7.6, 17.0), (-4.0, 2.5, 0), (-4.5, 2.5, 0), 48))


def sh_tb2(u, t):
    return ks.turbin_sahne(t, kcam(u, (-21.0, 9.5, 14.0), (-19.5, 9.0, 14.5), (-8.0, 3.5, 0), (-7.0, 3.5, 0), 50))


def sh_p1(u, t):        # peki buhar nasil kurur: ust yarim genis
    return sg_sahne(t, kcam(u, (-4.0, sy(14.0), 15.0), (-3.4, sy(14.4), 13.8), (0.0, sy(14.5), 0.0), (0.0, sy(14.8), 0.0), 46))


def sh_s1(u, t):        # 1. asama: donen ayiricilar yakin
    return sg_sahne(t, kcam(u, (1.4, sy(15.6), 6.0), (1.0, sy(15.4), 5.4), (0.0, sy(15.0), -0.5), (0.0, sy(15.0), -0.5), 44))


def sh_s2(u, t):
    return sg_sahne(t, kcam(u, (-1.8, sy(15.2), 5.8), (-1.4, sy(15.4), 5.2), (0.0, sy(15.2), -0.5), (0.2, sy(15.4), -0.5), 44))


def sh_d1(u, t):        # 2. asama: kurutucular
    return sg_sahne(t, kcam(u, (0.8, sy(18.2), 6.0), (0.5, sy(18.0), 5.4), (0.0, sy(17.2), -0.7), (0.0, sy(17.2), -0.7), 44))


def sh_d2(u, t):
    return sg_sahne(t, kcam(u, (-2.2, sy(17.0), 6.6), (-1.8, sy(17.3), 6.0), (0.0, sy(17.2), -0.7), (0.0, sy(17.4), -0.7), 46))


def sh_r1(u, t):        # sonuc: tam boy kesit, kuru buhar cikar
    return sg_sahne(t, kcam(u, (-5.0, 16.0, 27.0), (-4.2, 16.0, 25.0), (0.0, 15.0, 0.0), (0.0, 15.2, 0.0), 46))


def sh_tb3(u, t):       # turbin kanatlari: turbin yakin
    return ks.turbin_sahne(t, kcam(u, (15.0, 7.5, 12.0), (14.0, 7.0, 11.0), (2.5, 3.0, 0), (3.5, 3.0, 0), 48))


def sh_x1(u, t):        # santral dis plani
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50), poz=0.8)


def sh_son(u, t):
    return sk.dis_sahne(t, sk.orbit(u + 1.7, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50, dur=6.0), poz=0.8)   # son kart: dis planin devami (parlaklik sicramasi yok)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["burasi"] - 0.1, sh_k1), (Z["amerikan"] + 1.2, sh_k2),
         (Z["reaktorden"] - 0.1, sh_t1), (Z["besleme"] - 0.1, sh_t2), (Z["besleme"] + 2.6, sh_t1), (Z["iki"] - 0.1, sh_t3),
         (Z["bu_y"] - 0.1, sh_tb1), (Z["bu_y"] + 2.6, sh_tb2), (Z["peki"] - 0.1, sh_p1), (Z["ilk"] - 0.1, sh_s1),
         (Z["disari"] - 0.1, sh_s2), (Z["ikinci"] - 0.1, sh_d1), (Z["doner"] - 0.6, sh_d2), (Z["sonuc"] - 0.1, sh_r1),
         (Z["cunku"] - 0.1, sh_tb3), (Z["cunku"] + 2.5, sh_x1), (END0, sh_son)]


# ----------------------------------------------------------------- 2D
kk = rb.koyu_kutu


def yazilar(img, t):
    k0 = (1.0 - fade(t, Z["burasi"] - 0.3, Z["burasi"])) * fade(t, -0.2, 0.15)
    kk(img, 60, 330, 1020, 720, k0)
    lines(img, [("BU KAZANDA", WHITE), ("SU KAYNIYOR", WHITE)], 400, k0, 80)
    lines(img, [("100 kg BUHARDA < 0,25 kg SU", AMBER)], 640, k0 * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2), 56)
    k1 = win(t, Z["burasi"], Z["amerikan"] - 0.1, 0.25)
    kk(img, 60, 330, 1020, 560, k1)
    lines(img, [("BUHAR ÜRETECİ", CYAN)], 420, k1, 84)
    k2 = win(t, Z["amerikan"], Z["besleme"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 700, k2)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 390, k2, 52)
    lines(img, [("SICAK REAKTÖR SUYU", WHITE), ("TÜPLERİN İÇİNDE", AMBER)], 560, k2 * fade(t, Z["reaktorden"], Z["reaktorden"] + 0.3), 62)
    k3 = win(t, Z["besleme"], Z["iki"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k3)
    lines(img, [("BESLEME SUYU DIŞARIDA", WHITE), ("ISINIR, KAYNAR", CYAN)], 400, k3, 66)
    k4 = win(t, Z["iki"], Z["bu_y"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k4)
    lines(img, [("İKİ SU KARIŞMAZ", WHITE)], 400, k4, 78)
    lines(img, [("ARADA TÜP DUVARI", AMBER)], 530, k4 * fade(t, Z["aralarinda"], Z["aralarinda"] + 0.3), 66)
    k5 = win(t, Z["bu_y"], Z["peki"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 720, k5)
    lines(img, [("İKİNCİ DEVRE:", WHITE), ("RADYOAKTİF MADDE", AMBER), ("YOK YA DA ÇOK AZ", AMBER)], 400, k5, 68)
    k6 = win(t, Z["peki"], Z["ilk"] - 0.1, 0.25)
    kk(img, 60, 330, 1020, 560, k6)
    lines(img, [("BUHAR NASIL KURUR?", WHITE)], 420, k6, 74)
    k7 = win(t, Z["ilk"], Z["ikinci"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k7)
    lines(img, [("1. AŞAMA: DÖNDÜRME", CYAN)], 400, k7, 70)
    lines(img, [("SU DIŞARI SAVRULUR", WHITE)], 530, k7 * fade(t, Z["disari"], Z["disari"] + 0.3), 62)
    k8 = win(t, Z["ikinci"], Z["sonuc"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 640, k8)
    lines(img, [("2. AŞAMA:", CYAN), ("ANİ YÖN DEĞİŞİMİ", CYAN)], 390, k8, 66)
    lines(img, [("BUHAR DÖNER, SU DÖNEMEZ", AMBER)], 570, k8 * fade(t, Z["doner"] - 0.5, Z["doner"] - 0.2), 54)
    k9 = win(t, Z["sonuc"], Z["cunku"] - 0.1, 0.3)
    kk(img, 60, 330, 1020, 720, k9)
    lines(img, [("100 kg BUHARDA", WHITE), ("< 0,25 kg SU", AMBER)], 400, k9, 88)
    k10 = win(t, Z["cunku"], END0, 0.3)
    kk(img, 60, 330, 1020, 640, k10)
    lines(img, [("TÜRBİN KANATLARINI", WHITE), ("KORUMAK İÇİN", AMBER)], 400, k10, 72)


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
    # Bolum 5 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [112.1, 111.8, 111.5, 111.7, 111.6, 115.4, 126.2, 126.2, 125.9, 125.5, 124.8, 124.5, 124.4, 111.8, 111.6, 111.5, 112.1, 113.2, 114.1, 118.0, 127.7, 123.6, 115.7, 101.5, 94.5, 90.4, 89.1, 90.5, 90.4, 90.0, 86.1, 87.2, 86.1, 88.0, 87.3, 90.6, 91.3, 90.5, 90.1, 87.1, 78.2, 77.8, 78.2, 78.3, 79.2, 83.3, 94.9, 108.2, 114.6, 114.5, 114.5, 114.5, 126.1, 125.7, 125.0, 124.3, 124.7, 127.5, 127.8, 125.7, 113.9, 99.9, 94.2, 93.4, 92.2, 94.6, 94.0, 93.3, 93.3, 98.5, 99.3, 98.5, 97.6, 96.5, 95.9, 95.4, 107.0, 106.1, 105.1, 104.3, 104.0, 104.0, 111.6, 114.0, 113.7, 113.4, 113.1, 113.0, 113.0, 116.8, 124.6, 125.1, 125.8, 126.7, 127.7, 112.0, 111.5, 113.6, 129.5, 122.8, 113.6, 108.3, 99.9, 90.9, 82.5, 74.2]   # 2026-12-12 ham olcum (NORM=0 olc)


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
        cli("render_buhar_ureteci_3d", frame, NFRAMES, NAME)
