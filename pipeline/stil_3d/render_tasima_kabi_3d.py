#!/usr/bin/env python3
"""Gercekci 3D Short: Kullanilmis yakit tasima kabi atese dayanir mi? (yakit-tasima-kabi-ateste-dayanir-mi.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-12 yerel Shorts gorevi (Bolum 9: Kullanilmis yakit ve atik).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.1). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/yakit-tasima-kabi-ateste-dayanir-mi.words.json (kapanis V1 kaydindan eklendi; +-0,05 sn).
Kaynaklar (2026-12-12 acilip okundu):
- ABD NRC, "Backgrounder on Transportation of Spent Fuel and Radioactive Materials": "If it is transported, it must be
  placed in containers that shield and contain the radioactivity and dissipate the heat."; paketler "Prevent the loss of
  radioactive contents, Provide shielding and heat dissipation and Prevent nuclear criticality"; "a package must pass
  impact, puncture, fire and water immersion tests. Transportation packages must survive these tests in sequence,
  including a 30-foot drop onto a rigid surface followed by a fully-engulfing fire of 1475 degrees Fahrenheit for 30
  minutes. These very severe tests equate to the package hitting a concrete highway overpass at high speed, and being
  involved in a severe and long-lasting fire. The test sequence encompasses more than 99 percent of vehicle accidents."
  (30 ft = 9,1 m; 1475 F = 801,7 C)
- ABD NRC, "Transportation of Spent Nuclear Fuel": "the spent fuel assemblies still generate significant amounts of
  radiation and heat".
- ABD DOE, "5 Fast Facts about Spent Nuclear Fuel": "Over the last 55 years, more than 2,500 cask shipments of spent fuel
  have been transported across the United States without any radiological releases to the environment or harm to the
  public."
Gorsel: genel bir yatay tasima kabi (kanatli celik govde, iki uc darbe sonumleyici; belirli bir tasarim/logo yok), test
sahasi (rijit beton blok + celik plaka, kafes kuleler ve kanca), havuz atesi, zimba (delinme), su tanki, kesitli kap ici
yakit demetleri, otoyol ve beton ust gecit (render_mikroreaktor_3d tir/yol/tren modelleri), cevre dolu dis planlar.
Kullanim: WORK=... KALITE=2 FPS=60 python render_tasima_kabi_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_basinc_kaynama_3d as rb
import render_mikroreaktor_3d as mr
import santral
from altyazi_kelime import Altyazi

NAME = "yakit-tasima-kabi-ateste-dayanir-mi"
TOTAL = float(os.environ.get("TOTAL_SN", "55.48"))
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


Z = dict(ama=zt("ama"), bu2=zt("Bu", 2), amerikan=zt("Amerikan"), yakit2=zt("yakıt", 3), bu3=zt("Bu", 3),
         isiyi=zt("ısıyı"), zincir=zt("zincirleme"), onay=zt("Onay"), carpma=zt("çarpma"), delinme=zt("delinme"),
         ates=zt("ateş"), suya=zt("suya"), once=zt("Önce"), zemine=zt("zemine"), sonra=zt("Sonra", 2), otuz=zt("otuz"),
         kurula=zt("Kurula"), beton=zt("beton"), yanmak=zt("yanmak"), arac=zt("araç"), enerji=zt("Enerji"),
         elli=zt("elli"), cevreye=zt("Çevreye"), devami=zt("Devamı") - 0.05, takip=zt("Takip") + 0.04)
END0 = Z["devami"] - 0.15

VURGU = ["sızmamalı", "kap", "radyasyon", "radyasyonu", "testlerini", ("9 metreden", "zemine"), ("800 °C'lik", "30 dakika"),
         ("köprüsüne", "%99'undan"), "sevkiyat", "olmadı", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("dokuz", "metreden"): "9 metreden", ("sekiz", "yüz", "santigrat", "derecelik"): "800 °C'lik",
                               ("otuz", "dakika"): "30 dakika", ("elli", "beş", "yılda"): "55 yılda",
                               ("iki", "bin", "beş", "yüzden"): "2.500'den", ("Kuruluna",): "Kurulu'na"}, son=END0)

# ----------------------------------------------------------------- malzemeler (mat; parlama yok)
KAP_CELIK = Mat(srgb((150, 154, 158)), 0.55, 0.55, pat="fircali", scale=0.8)
KAP_KANAT = Mat(srgb((120, 124, 128)), 0.6, 0.5, pat="fircali", scale=1.2)
SONUM = Mat(srgb((176, 178, 176)), 0.6, 0.3, pat="boya", scale=0.6)            # darbe sonumleyici: acik gri
KURSUN = Mat(srgb((86, 90, 96)), 0.7, 0.3)
BETON_T = Mat(srgb((132, 130, 124)), 0.95, 0.0, pat="beton", scale=0.4)
PLAKA = Mat(srgb((70, 72, 76)), 0.75, 0.5, pat="fircali", scale=0.8)
KULE = Mat(srgb((180, 70, 40)), 0.7, 0.3, pat="boya", scale=0.5)
KABLO = Mat(srgb((40, 40, 42)), 0.6, 0.6)
L_GOV, R_GOV, L_SON, R_SON = 5.2, 1.1, 0.9, 1.5


def kap(S, T, kesik=False, sicak=0.0):
    """yatay tasima kabi; T govde ekseninin merkezi, uzun eksen x. kesik: on-ust ceyrek acik, icinde yakit demetleri."""
    RX = rz(math.pi / 2)
    if not kesik:
        S.add(CYL, T @ TRS((0, 0, 0), RX, (R_GOV, L_GOV, R_GOV)), KAP_CELIK)
        for k in range(26):                                   # isi kanatlari (halka)
            x = -L_GOV / 2 + 0.3 + k * (L_GOV - 0.6) / 25
            S.add(CYL, T @ TRS((x, 0, 0), RX, (R_GOV + 0.13, 0.035, R_GOV + 0.13)), KAP_KANAT)
    else:
        n = 48
        for i in range(n):                                    # dis celik kabuk + ic kursun katman (segment)
            a = (i + 0.5) * 2 * math.pi / n
            if -0.15 < a < 1.75:                              # +z ve ust arasi ceyrek acik
                continue
            for r, th, m in ((R_GOV - 0.09, 0.18, KAP_CELIK), (R_GOV - 0.3, 0.24, KURSUN), (R_GOV - 0.48, 0.1, KAP_CELIK)):
                S.add(BOX, T @ TRS((0, r * math.sin(a), r * math.cos(a)), rx(-a), (L_GOV, th, r * 2 * math.pi / n + 0.01)), m)
        S.add(BOX, T @ TRS((0, -0.62, 0), s=(L_GOV, 0.05, 1.0)), KAP_CELIK)   # sepet tabani
        for i in range(3):                                    # 3x3 sepet: yatay yakit demetleri
            for j in range(3):
                y, z = -0.42 + i * 0.26, -0.26 + j * 0.26
                yakit.assembly(S, T @ TRS((-2.0, y, z), rz(-math.pi / 2)), lod=1)
                if sicak > 0:
                    S.particle(tuple((T @ np.array((0.0, y, z, 1.0)))[:3]), 0.5, (1.0, 0.6, 0.35, 0.05 * sicak), kind=1, seed=i * 3 + j, add=True)
    for sx in (-1, 1):                                        # uc darbe sonumleyiciler
        S.add(CYL, T @ TRS((sx * (L_GOV / 2 + L_SON / 2 - 0.05), 0, 0), RX, (R_SON, L_SON, R_SON)), SONUM)
        S.add(CYL, T @ TRS((sx * (L_GOV / 2 + L_SON - 0.06), 0, 0), RX, (R_SON - 0.12, 0.04, R_SON - 0.12)), KAP_KANAT)
        for sz in (-1, 1):                                    # tasima pimleri
            S.add(CYL, T @ TRS((sx * (L_GOV / 2 - 0.5), 0, sz * (R_GOV + 0.1)), rx(math.pi / 2), (0.16, 0.3, 0.16)), KAP_KANAT)


# tir ve trende modul yerine kap
mr.MH = 0.04


def _kap_yuk(S, T, kapak=1.0):
    kap(S, T @ TRS((0, R_SON, 0)))


mr.modul = _kap_yuk


# ----------------------------------------------------------------- test sahasi
TX = (0.0, 0.0, 0.0)


def saha(S, t, goz, kule=True):
    gunduz(S)
    S.exposure = 0.78
    S.bloom, S.bloom_th = 0.2, 2.5
    S.shadow_box = ((0, 3, 0), 16.0)
    S.add(BOX, TRS((0, -0.15, 0), s=(70, 0.3, 70)), ZEMIN_MAT)
    S.add(BOX, TRS((0, 0.6, 0), s=(9.0, 1.5, 6.0)), BETON_T)              # rijit blok
    S.add(BOX, TRS((0, 1.38, 0), s=(8.4, 0.06, 5.4)), PLAKA)              # celik plaka
    if kule:
        for sx in (-1, 1):                                    # iki kafes kule + kiris
            x = sx * 7.5
            for cx in (-0.6, 0.6):
                for cz in (-0.6, 0.6):
                    S.add(BOX, TRS((x + cx, 8.0, cz), s=(0.16, 16.0, 0.16)), KULE)
            for k in range(16):
                S.add(BOX, TRS((x, 0.5 + k, 0.6), rz(0.7 * (1 if k % 2 else -1)), (0.08, 1.6, 0.08)), KULE)
                S.add(BOX, TRS((x, 0.5 + k, -0.6), rz(0.7 * (1 if k % 2 else -1)), (0.08, 1.6, 0.08)), KULE)
        S.add(BOX, TRS((0, 16.2, 0), s=(16.4, 0.6, 0.8)), KULE)
    for (x, z) in ((-26, -18), (24, -24)):                    # olcum kulubeleri
        S.add(BOX, TRS((x, 1.3, z), s=(4.0, 2.6, 3.0)), Mat(srgb((200, 200, 196)), 0.85, 0.0, pat="beton", scale=0.4))
    if G.Q2:
        import cevre
        cevre.cevre_doldur(S, (0, 0, 0), 60.0, 19, "bina_gunduz", goz=goz, t=t, bos=((0.0, 0.0, 22.0),))


T_BIRAK = 0.55          # ilk dusme: birakma ani (plan zamani)


def dusme_y(td):
    """td: birakmadan beri sn. 9,1 m serbest dusme (1,36 sn), sonra plakada."""
    yb = 1.41 + R_SON + 9.1
    if td <= 0:
        return yb
    y = yb - 0.5 * 9.81 * td * td
    return max(1.41 + R_SON, y)


def dusme_sahne(t, cam, td, toz=True):
    S = Sahne()
    saha(S, t, cam.eye)
    y = dusme_y(td)
    kap(S, TRS((0, y, 0)))
    yk = y + R_SON
    S.add(CYL, TRS((0, (yk + 15.6) / 2 + 0.3 if td <= 0 else 15.4, 0), s=(0.03, max(0.2, 15.6 - yk) if td <= 0 else 0.6, 0.03)), KABLO)
    if toz:
        ti = td - math.sqrt(2 * 9.1 / 9.81)
        if ti > 0:                                            # carpma: toz halkasi
            rng = np.random.default_rng(7)
            for k in range(120):
                a = rng.uniform(0, 2 * math.pi)
                r = 1.5 + ti * rng.uniform(2.0, 5.0)
                h = 1.45 + ti * rng.uniform(0.2, 1.2)
                S.particle((math.cos(a) * r, h, math.sin(a) * r * 0.8), 0.5 + ti * 0.9,
                           (0.55, 0.52, 0.48, 0.22 * max(0.0, 1 - ti / 2.0)), kind=1, seed=k)
    return ciz(S, cam, t)


def ates_sahne(t, cam, guc=1.0):
    """havuz atesi: kap celik sehpada, alev her yani sarar; ustte koyu duman."""
    S = Sahne()
    saha(S, t, cam.eye, kule=False)
    S.exposure = 0.5
    S.bloom, S.bloom_th = 0.3, 2.2
    S.add(BOX, TRS((0, 0.15, 0), s=(12.0, 0.3, 8.0)), Mat(srgb((30, 26, 24)), 0.9, 0.0))       # havuz kenari
    S.add(BOX, TRS((0, 0.31, 0), s=(11.4, 0.02, 7.4)), Mat(srgb((20, 14, 10)), 0.9, 0.0, emi=(0.6 * guc, 0.2 * guc, 0.05 * guc)))
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 2.4, 0.9, 0), s=(0.3, 1.2, 1.6)), santral.CELIK_KOYU)
    kap(S, TRS((0, 1.5 + R_SON, 0)))
    rng = np.random.default_rng(3)
    for k in range(1500):                                     # alev: kucuk, yumusak, dusuk opaklik
        f = (t * rng.uniform(0.7, 1.2) + rng.uniform()) % 1.0
        x = rng.uniform(-5.4, 5.4)
        z = rng.uniform(-3.4, 3.4)
        y = 0.4 + f * rng.uniform(4.0, 7.0)
        x += math.sin(t * 2 + k) * 0.3 * f
        c = (1.0, 0.36 + 0.36 * (1 - f) ** 2, 0.08 * (1 - f) ** 2, 0.38 * guc * (1 - f) ** 1.2)
        S.particle((x, y, z), 0.35 + 1.0 * f, c, kind=1, seed=k, add=True)
    for k in range(160):                                      # duman
        f = (t * rng.uniform(0.12, 0.2) + rng.uniform()) % 1.0
        S.particle((rng.uniform(-5, 5) + f * 3.0, 6.0 + f * 16.0, rng.uniform(-3, 3)), 2.0 + f * 5.0,
                   (0.08, 0.075, 0.07, 0.4 * guc * math.sin(f * math.pi)), kind=1, seed=500 + k)
    for x in (-3.5, 0.0, 3.5):
        S.light((x, 2.5, 3.5), 12.0, (1.0, 0.5, 0.18), 2.0 * guc)
    return ciz(S, cam, t)


def zimba_sahne(t, cam, u):
    """delinme testi: kap zimbanin ustune duser (plaka ustunde celik silindir)."""
    S = Sahne()
    saha(S, t, cam.eye)
    S.add(CYL, TRS((0, 1.41 + 0.5, 0.0), s=(0.08, 1.0, 0.08)), santral.CELIK)
    y = max(1.41 + 1.0 + R_GOV + 0.02, 1.41 + 1.0 + R_GOV + 2.2 - 0.5 * 9.81 * max(0.0, u - 0.6) ** 2)
    kap(S, TRS((0, y, 0)))
    return ciz(S, cam, t)


def su_sahne(t, cam):
    """suya batirma: kap tank tabaninda, kabarciklar."""
    S = Sahne()
    rk.ortam_su(S, dens=0.3, caus=0.45, cscale=3)
    S.shadow = False
    S.add(BOX, TRS((0, -0.1, 0), s=(16, 0.2, 12)), Mat(srgb((110, 118, 120)), 0.9, 0.0, pat="beton", scale=0.4))
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 6.2, 4, 0), s=(0.3, 8, 12)), Mat(srgb((100, 110, 114)), 0.9, 0.0, pat="beton", scale=0.4))
    S.add(BOX, TRS((0, 4, -5.0), s=(12.5, 8, 0.3)), Mat(srgb((100, 110, 114)), 0.9, 0.0, pat="beton", scale=0.4))
    kap(S, TRS((0, R_SON, 0)))
    rng = np.random.default_rng(11)
    for k in range(60):
        f = (t * 0.25 + rng.uniform()) % 1.0
        S.particle((rng.uniform(-3, 3), R_SON * 2 + f * 6.0, rng.uniform(-1, 1)), 0.03, (0.85, 0.95, 1.0, 0.5 * math.sin(f * math.pi)), kind=2)
    S.light((0, 6.5, 2.0), 9.0, (0.6, 0.9, 1.0), 2.0)
    return ciz(S, cam, t)


def kesit_sahne(t, cam, sicak=1.0):
    """atolyede kesitli kap: celik + kursun kabuk, ici yakit demetleri."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.03, 0.033, 0.04)
    S.exposure = 0.85
    S.shadow_box = ((0, 1.5, 0), 6.0)
    S.add(BOX, TRS((0, -0.05, 0), s=(30, 0.1, 30)), ZEMIN_MAT)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 1.6, 0.4, 0), s=(0.5, 0.8, 2.2)), santral.CELIK_KOYU)
    kap(S, TRS((0, 0.8 + R_SON, 0)), kesik=True, sicak=sicak)
    S.light((0.0, 0.8 + R_SON + 0.4, 1.2), 3.5, (1.0, 0.92, 0.8), 1.6)
    S.light((1.5, 4.0, 3.5), 9.0, (1.0, 0.97, 0.92), 1.1)
    S.light((-2.0, 3.0, 2.5), 7.0, (0.8, 0.9, 1.0), 0.6)
    return ciz(S, cam, t)


def gecit_sahne(t, cam, tir_x):
    """otoyol + beton ust gecit; tir gecidin altina yaklasir."""
    S = Sahne()
    mr.ortam(S)
    mr.yol_arazi(S, t, cam.eye)
    BG = Mat(srgb((150, 148, 140)), 0.95, 0.0, pat="beton", scale=0.35)
    S.add(BOX, TRS((0, 6.4, 0), s=(9.0, 1.0, 40.0)), BG)                      # tabliye (z boyunca)
    S.add(BOX, TRS((0, 7.2, 0), s=(9.0, 0.6, 40.0)), BG)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 4.4, 8.0, 0), s=(0.3, 0.9, 40.0)), BG)
    for z in (-10.0, 10.0):                                    # orta ve yan ayaklar (serit disinda)
        S.add(BOX, TRS((0, 3.0, z), s=(1.4, 6.0, 1.4)), BG)
    S.add(BOX, TRS((0, 3.0, -17.0), s=(9.0, 6.0, 1.2)), BG)
    S.add(BOX, TRS((0, 3.0, 17.0), s=(9.0, 6.0, 1.2)), BG)
    mr.tir(S, TRS((tir_x, 0, 3.2)), t)
    santral.car(S, TRS((tir_x + 80 - t * 6, 0, -3.2), ry(-math.pi / 2)), col=(0.75, 0.75, 0.78))
    S.shadow_box = ((tir_x * 0.5, 0, 0), 60)
    return ciz(S, cam, t)


cam_at = mr.cam_at
kcam = rb.kcam
win2 = kc.win2


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_d1(u, t):        # acilis: test sahasi, kap 9 m yukarida, birakilir
    return dusme_sahne(t, cam_at((22 - 1.0 * u, 2.5, 28 - 1.0 * u), (0, 10.0, 0), 50), t - T_BIRAK)


def sh_d2(u, t):        # carpma: alcak, yakin
    return dusme_sahne(t, cam_at((19.0 - 0.5 * u, 4.0, 22.0), (0, 3.6, 0), 44), t - T_BIRAK)


def sh_f1(u, t):        # atesin icinde: genis
    return ates_sahne(t, cam_at((24 - 1.2 * u, 5.0, 26), (0, 5.0, 0), 46))


def sh_f2(u, t):        # ama sizmamali: alevler arasinda kap
    return ates_sahne(t, cam_at((15.0 - 0.6 * u, 3.6, 17.0), (0, 4.0, 0), 44))


def tx(u):
    return -45.0 + u * 20.0


def sh_t1(u, t):        # bu bir tasima kabi: tir yol kenarindan
    x = tx(u + 1.0)
    return mr.yol_sahne(t, cam_at((x + 26 - 3 * u, 3.0, 19), (x - 2, 2.0, 2), 46), x)


def sh_t2(u, t):        # NRC: havadan, tiri izleyen
    x = tx(u)
    return mr.yol_sahne(t, cam_at((x + 30 - 6 * u, 26 - 2 * u, 32), (x + 2, 1.5, 0), 44), x)


def sh_k1(u, t):        # radyasyon ve isi: kesitli kap
    return kesit_sahne(t, cam_at((1.5 - 0.4 * u, 3.0, 12.5), (0, 2.1, 0), 40))


def sh_k2(u, t):
    return kesit_sahne(t, cam_at((-6.0 + 0.4 * u, 4.8, 10.5), (0.3, 2.1, 0), 42))


def park_kap(t, cam):
    S = Sahne()
    mr.ortam(S)
    mr.yol_arazi(S, t, cam.eye)
    mr.tir(S, TRS((0.0, 0, 3.2)), 0.0)
    santral.human(S, TRS((-1.0, 0, 6.4), ry(0.4)))
    santral.human(S, TRS((-3.4, 0, 6.8), ry(-2.4)), col=(0.2, 0.42, 0.7))
    S.shadow_box = ((0, 0, 0), 60)
    return ciz(S, cam, t)


def sh_p1(u, t):        # radyasyonu tutmali: dorse ustunde kap, yakin
    return park_kap(t, cam_at((-1.6 + 12.0 - 1.0 * u, 4.0, 20.0 - 0.6 * u), (-1.6, 3.0, 3.2), 44))


def sh_p2(u, t):        # isiyi dagitmali: kanatlar yakin
    return park_kap(t, cam_at((-9.0 + 0.6 * u, 5.0, 23.0), (-1.6, 3.0, 3.2), 42))


def sh_k3(u, t):        # zincirleme tepkimeyi onlemeli: kesit, ustten
    return kesit_sahne(t, cam_at((2.4, 9.6 - 0.3 * u, 8.0), (0, 2.1, 0), 42))


def sh_s1(u, t):        # onay: test sahasi genis (kap blok ustunde)
    return dusme_sahne(t, cam_at((-24 + 1.5 * u, 9.0, 22), (0, 5.0, 0), 46), 5.0, toz=False)


def sh_z1(u, t):        # delinme: zimba
    return zimba_sahne(t, cam_at((13.0 - 0.4 * u, 5.0, 15.0), (0, 3.2, 0), 44), u)


def sh_f3(u, t):        # ates (kisa)
    return ates_sahne(t, cam_at((-16 + 0.8 * u, 4.0, 18), (0, 3.2, 0), 46))


def sh_w1(u, t):        # suya batirma
    return su_sahne(t, kc.ccam(u, (0.8, 6.5, 12.5), (0.6, 6.2, 11.8), (0, 1.2, 0), (0, 1.1, 0), 50, ap=0.03))


def sh_d3(u, t):        # once 9 m: yukaridan asagi bakis, ikinci dusme
    return dusme_sahne(t, cam_at((-18.0, 7.0, 21.0), (0, 6.5, 0), 48), u - 0.4)


def sh_d4(u, t):        # sert zemin: yandan carpma
    return dusme_sahne(t, cam_at((-15.0 + 0.4 * u, 3.0, 14.0), (0, 3.0, 0), 44), u + 0.9)


def sh_f4(u, t):        # 800 C, 30 dakika: ates genis
    return ates_sahne(t, cam_at((22 - 1.0 * u, 6.0, -25), (0, 5.0, 0), 46))


def sh_f5(u, t):
    return ates_sahne(t, cam_at((-16 + 0.5 * u, 3.4, 16.0), (0, 4.0, 0), 44))


def gx(u):
    return 70.0 - u * 18.0


def sh_g1(u, t):        # beton ust gecit, tir yaklasir
    x = gx(u)
    return gecit_sahne(t, cam_at((-40 + 2 * u, 5.0, 22), (x * 0.4, 4.0, 0), 48), x)


def sh_g2(u, t):        # havadan gecit ve tir
    x = gx(u + 2.4)
    return gecit_sahne(t, cam_at((48 - 3 * u, 30, 46), (x * 0.5, 2.0, 0), 44), x)


def sh_t3(u, t):        # %99: tir otoyolda, arka-ust
    x = tx(u)
    return mr.yol_sahne(t, cam_at((x + 40, 14, -14), (x - 2, 1.5, 3), 40), x)


def sh_r1(u, t):        # Enerji Bakanligi: trende kap
    xt = 10 + u * 15.0
    return mr.yol_sahne(t, cam_at((xt - 12, 16, -70), (xt - 24, 2.0, -34), 46), tx(u) - 60, tren_x=xt)


def sh_t4(u, t):        # 55 yil, 2.500 sevkiyat: tir yandan
    x = tx(u)
    return mr.yol_sahne(t, cam_at((x - 1, 14.0, 70), (x - 1, 2.2, 3), 40), x)


def sh_t5(u, t):        # sizinti olmadi: park, insanlar
    return park_kap(t, cam_at((-1.6 + 20 - 2.0 * u, 4.0, 24 - 1.2 * u), (-1.6, 2.6, 0), 46))


def sh_son1(u, t):
    x = tx(u * 0.5)
    return mr.yol_sahne(t, cam_at((x + 34 - 2 * u, 22, 30), (x + 2, 1.5, 0), 44), x)


SHOTS = [(-1.0, sh_d1), (2.15, sh_d2), (3.5, sh_f1), (Z["ama"] - 0.1, sh_f2), (Z["bu2"] - 0.1, sh_t1),
         (Z["amerikan"] - 0.1, sh_t2), (Z["yakit2"] - 0.1, sh_k1), (Z["yakit2"] + 2.3, sh_k2), (Z["bu3"] - 0.1, sh_p1),
         (Z["isiyi"] - 0.1, sh_p2), (Z["zincir"] - 0.1, sh_k3), (Z["onay"] - 0.1, sh_s1), (Z["delinme"] - 0.1, sh_z1),
         (Z["ates"] - 0.1, sh_f3), (Z["suya"] - 0.1, sh_w1), (Z["once"] - 0.1, sh_d3), (Z["zemine"] - 0.3, sh_d4),
         (Z["sonra"] - 0.1, sh_f4), (Z["otuz"] - 0.3, sh_f5), (Z["kurula"] - 0.1, sh_g1), (Z["yanmak"] - 0.6, sh_g2),
         (Z["arac"] - 0.1, sh_t3), (Z["enerji"] - 0.1, sh_r1), (Z["elli"] + 0.9, sh_t4), (Z["cevreye"] - 0.1, sh_t5),
         (END0, sh_son1)]


def yazilar(img, t):
    ka = (1.0 - fade(t, Z["bu2"] - 0.3, Z["bu2"])) * fade(t, -0.2, 0.15)
    rb.koyu_kutu(img, 60, 330, 1020, 720, ka)
    lines(img, [("9 METREDEN DÜŞÜŞ", WHITE), ("30 DAKİKA ATEŞ", AMBER), ("AMA SIZINTI YOK", CYAN)], 400, ka, 84)
    lines(img, [("KULLANILMIŞ YAKIT", WHITE), ("TAŞIMA KABI", AMBER)], 420, win(t, Z["bu2"] + 0.1, Z["amerikan"] - 0.1, 0.25), 86)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["amerikan"], Z["yakit2"] - 0.1, 0.3, 0.3), 50)
    lines(img, [("RADYASYON + ISI", AMBER)], 430, win(t, Z["yakit2"] + 0.1, Z["bu3"] - 0.1, 0.25), 96)
    k3 = win(t, Z["bu3"] + 0.1, Z["onay"] - 0.1, 0.25)
    rb.koyu_kutu(img, 60, 330, 1020, 700, k3)
    lines(img, [("1 · RADYASYONU TUT", WHITE)], 390, k3, 64)
    lines(img, [("2 · ISIYI DAĞIT", AMBER)], 480, k3 * fade(t, Z["isiyi"] - 0.1, Z["isiyi"] + 0.2), 64)
    lines(img, [("3 · ZİNCİRLEME", CYAN), ("TEPKİMEYİ ÖNLE", CYAN)], 570, k3 * fade(t, Z["zincir"] - 0.1, Z["zincir"] + 0.2), 64)
    k4 = win(t, Z["onay"] + 0.1, Z["once"] - 0.1, 0.25)
    rb.koyu_kutu(img, 60, 330, 1020, 790, k4)
    lines(img, [("4 TEST, ART ARDA", AMBER)], 390, k4, 72)
    lines(img, [("1 · ÇARPMA", WHITE), ("2 · DELİNME", WHITE), ("3 · ATEŞ", WHITE), ("4 · SUYA BATIRMA", WHITE)], 490, k4, 54, gap=70)
    cardl(img, ["9 m · sert zemin"], 540, 520, win2(t, Z["once"] + 0.1, Z["sonra"] - 0.1, 0.3, 0.3), 70, amber=True)
    cardl(img, ["≈ 800 °C · 30 dakika"], 540, 520, win2(t, Z["sonra"] + 0.1, Z["kurula"] - 0.1, 0.3, 0.3), 66, amber=True)
    lines(img, [("BETON ÜST GEÇİDE", WHITE), ("HIZLA ÇARPMAK", AMBER), ("+ UZUN YANGIN", AMBER)], 400,
          win(t, Z["beton"] - 0.1, Z["arac"] - 0.1, 0.25), 76)
    cardl(img, ["Araç kazalarının", "%99'undan fazlası"], 540, 560, win2(t, Z["arac"], Z["enerji"] - 0.1, 0.3, 0.3), 60, amber=True)
    lines(img, [("ABD ENERJİ BAKANLIĞI", CYAN), ("(DOE):", CYAN)], 370, win2(t, Z["enerji"], Z["elli"] - 0.1, 0.3, 0.3), 54)
    cardl(img, ["55 yılda", "2.500'den fazla sevkiyat"], 540, 560, win2(t, Z["elli"], END0, 0.3, 0.3), 58, amber=True)
    k6 = win(t, Z["cevreye"] + 0.1, END0, 0.25)
    rb.koyu_kutu(img, 60, 660, 1020, 770, k6)
    lines(img, [("RADYOAKTİF SIZINTI: YOK", CYAN)], 690, k6, 60)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 450, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC):", "Transportation of Spent Fuel", "ABD Enerji Bakanlığı (DOE):",
            "5 Fast Facts about Spent Nuclear Fuel"]
    for i, r in enumerate(rows):
        label(img, r, 540, 540 + i * 56, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1060,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 9 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [145.1, 144.6, 144.9, 146.9, 143.1, 152.8, 138.4, 121.4, 119.9, 117.6, 116.9, 123.5, 122.1, 121.6, 122.3, 123.8, 124.8, 125.2, 125.1, 124.7, 122.4, 107.4, 105.1, 104.7, 104.4, 98.3, 86.3, 85.0, 85.0, 85.0, 86.4, 86.5, 86.7, 92.4, 105.3, 117.0, 122.4, 121.9, 120.9, 113.1, 113.4, 107.0, 106.3, 105.6, 106.0, 120.8, 125.7, 119.2, 116.5, 107.3, 94.1, 82.6, 82.6, 82.6, 82.7, 88.5, 100.9, 107.7, 114.3, 119.3, 126.8, 111.3, 120.9, 117.3, 113.2, 112.6, 112.5, 115.2, 114.5, 117.1, 117.8, 119.7, 118.9, 118.0, 117.5, 116.9, 115.4, 114.6, 116.0, 118.4, 117.5, 103.1, 100.4, 100.6, 100.5, 100.8, 101.5, 101.8, 105.4, 105.5, 105.5, 105.9, 105.8, 106.6, 121.5, 123.2, 122.9, 123.0, 122.9, 125.4, 125.1, 124.7, 122.7, 107.6, 96.8, 87.3, 81.8, 74.2, 65.1, 57.1]   # 2026-12-12 ham olcum (NORM=0 olc)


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
        cli("render_tasima_kabi_3d", frame, NFRAMES, NAME)
