#!/usr/bin/env python3
"""Gercekci 3D Short: Mit mi, gercek mi? Radyoaktif maddeyi sadece kubbe mi tutar?
(radyoaktif-maddeyi-sadece-kubbe-mi-tutar.mp4), 1080x1920, KALITE=2 (60 fps). 2026-11-30 gunluk Shorts gorevi
(Bolum 8 konusu: guvenlik katmanlari). Haftalik ders: hukum ("Bu bir mit.") kapanistan hemen once.

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=2.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/radyoaktif-maddeyi-sadece-kubbe-mi-tutar.words.json (kapanis kelimeleri eklenen kaydin zamanlarina kaydirildi).
Kaynaklar:
- ABD NRC, Reactor Concepts Manual, bolum 2: "The fission products are usually very highly radioactive. They emit a
  large amount of radiation, and therefore, must be contained within the plant. A system of "barriers" has been
  developed to prevent these atoms from escaping into the environment. These barriers are the fuel pellet and
  cladding, the reactor coolant system pressure boundary, and the containment."
- Ayni el kitabi, bolum 4: "The primary system (also called the Reactor Coolant System) consists of the reactor vessel,
  the steam generators, the reactor coolant pumps, a pressurizer, and the connecting piping. ... A second function is
  to contain any fission products that escape the fuel."
- NRC Glossary "Cladding": "The thin-walled metal tube that forms the outer jacket of a nuclear fuel rod. It prevents
  corrosion of the fuel by the coolant and the release of fission products into the coolant."
- NRC Glossary "Containment structure": "A gas-tight shell or other enclosure around a nuclear reactor to confine
  fission products ... Such enclosures are usually dome-shaped and made of steel-reinforced concrete."
- NRC Glossary "Defense in depth": "... multiple independent and redundant layers of defense ... so that no single
  layer, no matter how robust, is exclusively relied upon."
Gorsel: santral dis planlari (KALITE=2'de cevre dolu), fisyon urunleri (render_reaktor_durunca_3d.bozunma_sahne),
kesitli cubuk ve kesik pelet (render_pelet_sicaklik_3d), su alti demet (render_kontrol_cubugu_3d), reaktor kabi ve
borular (yeni: kab_sahne), cekirdek ustu.
Kullanim: WORK=/tmp/v2 KALITE=2 FPS=60 python3 render_bariyer_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_reaktor_durunca_3d as rd
import render_pelet_sicaklik_3d as pk
import kontrol
from altyazi_kelime import Altyazi

NAME = "radyoaktif-maddeyi-sadece-kubbe-mi-tutar"
TOTAL = float(os.environ.get("TOTAL_SN", "55.85"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(radyo=zt("Radyoaktif"), sadece=zt("sadece"), mit=zt("Mit"), abd=zt("ABD"), bolun=zt("bölünmeden"),
         genel=zt("genellikle"), iceride=zt("içeride", 2), bunun=zt("Bunun"), ilki=zt("İlki"), kilif=zt("Kılıf", 2),
         fisyon=zt("Fisyon", 2), ikinci=zt("İkincisi"), basinc=zt("basınç"), kabi=zt("reaktör", 2),
         yakittan=zt("Yakıttan"), ucuncu=zt("Üçüncüsü"), gaz=zt("Gaz"), genel2=zt("Genellikle"), celik=zt("çelik"),
         bu=zt("Bu"), hicbir=zt("Hiçbir"), yani=zt("Yani"), son=zt("son"), mit2=zt("mit", 2), devami=zt("Devamı"),
         takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["santralin", "kubbe", "gerçek", "radyoaktiftir", "bariyerler", "kılıf", "borudur", "önler", "basınç", "tutar",
         "koruma", "sızdırmaz", "betondan", "derinlemesine", "güvenilmez", "son", "mit", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na"}, son=END0)


# ----------------------------------------------------------------- reaktor kabi ve borular (koruma kabi ici)
MAT_CELIK = yakit.REAKTOR_CELIK.but(rough=0.78)
BORU = yakit.PASLANMAZ.but(rough=0.62)


def mat_kap(S, T, **kw):
    """yakit.vessel, PARLAMA YOK icin mat celikle (Bolum 3'teki gibi)."""
    old = yakit.REAKTOR_CELIK
    yakit.REAKTOR_CELIK = MAT_CELIK
    try:
        yakit.vessel(S, T, **kw)
    finally:
        yakit.REAKTOR_CELIK = old


def kab_sahne(t, cam, cut=0.0, kor=0.0, isik=1.0, on=0.0):
    """koruma kabi icinde reaktor kabi: beton kuyu (kalkan), kapak nozullari, dort sicak/soguk bacak borusu
    kabdan disari uzanir. cut>0: kabin on yarisi kesik, cekirdek ici gorunur (kor: cekirdek isimasi)."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.7, 0.55, 0.35))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env = 0.3, 0.25
    S.exposure = 0.7
    S.shadow_box = ((0, 5, 0), 12.0)
    mat_kap(S, TRS((0, 0, 0)), cut=cut, head=True)
    if cut > 0:
        if on > 0:                                           # mat boyali demetler: karanlikta da okunur cekirdek
            for k, (x, z) in enumerate(yakit.core_positions()):
                c = ((150, 146, 138), (128, 125, 119))[(int(round(x / 0.217)) + int(round(z / 0.217))) % 2]
                S.add(BOX, TRS((x, 3.6, z), s=(0.200, 4.0, 0.200)),
                      Mat(srgb(c), 0.75, 0.0, emi=(0.07 + 0.10 * kor, 0.062 + 0.06 * kor, 0.052 + 0.02 * kor)))
                for y in (1.7, 2.5, 3.3, 4.1, 4.9, 5.55):
                    S.add(BOX, TRS((x, y, z), s=(0.212, 0.06, 0.212)), Mat(srgb((120, 126, 132)), 0.6, 0.2))
        else:
            yakit.core(S, TRS((0, 1.6, 0)), lod=1, glow=kor)
    kontrol.kalkan(S, np.eye(4), cut=1.0 if cut > 0 else 0.6, ri=3.4, ro=5.2, h=9.5, y0=-2.6)
    for k in range(4):                                       # bacak borulari: nozuldan disari, sonra asagi
        a = math.pi / 4 + k * math.pi / 2
        d = np.array([math.cos(a), 0.0, math.sin(a)])
        r0 = 2.42 + 1.25
        L = 7.0
        c = d * (r0 + L / 2) + np.array([0, 9.0 - 1.4, 0])
        S.add(CYL, TRS(tuple(c), ry(-a) @ rz(math.pi / 2), (0.42, L, 0.42)), BORU)
        e = d * (r0 + L) + np.array([0, 9.0 - 1.4, 0])
        S.add(SPH, TRS(tuple(e), s=0.5), BORU)
        S.add(CYL, TRS(tuple(e - np.array([0, 4.0, 0])), s=(0.42, 8.0, 0.42)), BORU)
        for q in range(3):                                   # boru destek kelepceleri
            p = d * (r0 + 1.5 + q * 2.0) + np.array([0, 9.0 - 1.4, 0])
            S.add(CYL, TRS(tuple(p), ry(-a) @ rz(math.pi / 2), (0.47, 0.18, 0.47)), santral_celik())
    S.add(BOX, TRS((0, -2.65, 0), s=(40, 0.1, 40)), ZEMIN_MAT)
    for k in range(6):                                       # koruma kabi ic duvari (uzak, kavisli)
        a = k * math.pi / 3 + 0.3
        S.add(BOX, TRS((math.cos(a) * 19, 15, math.sin(a) * 19), ry(-a + math.pi / 2), (21, 40, 0.8)),
              Mat(srgb((96, 98, 100)), 0.92, 0.0, pat="beton", scale=0.3))
    for k in range(8):                                       # tavan lambalari (kucuk isik kaynaklari)
        a = k * math.pi / 4
        p = (math.cos(a) * 12, 20, math.sin(a) * 12)
        S.add(SPH, TRS(p, s=0.25), Mat((0.9, 0.9, 0.85), 0.5, emi=(3.0, 2.9, 2.6)))
        S.light(p, 14.0, (1.0, 0.97, 0.9), 0.7 * isik)
    if cut > 0 and kor > 0:
        S.light((0, 4.0, 1.2), 3.0, (1.0, 0.6, 0.3), 1.2 * kor)
    if on > 0:                                               # on dolgu isigi (kesik kapta koyu cekirdek icin)
        S.light((1.5, 6.0, 7.5), 12.0, (0.9, 0.95, 1.0), 2.2 * on)
        S.light((-2.5, 3.0, 5.5), 9.0, (1.0, 0.85, 0.65), 1.6 * on)
    return ciz(S, cam, t)


def santral_celik():
    import santral
    return santral.CELIK


def kcam(u, e0, e1, g0, g1, fov=42, dur=2.8):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return Cam(tuple(e), tuple(g), fov=fov, near=0.1, far=400, aperture=0.1)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # santralin onundesin: genis
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 480, 30, 40, (0, 40, -60), 50), poz=0.8)


def sh_a2(u, t):        # radyoaktif madde... : koruma kabi yaklasir
    return sk.dis_sahne(t, sk.cam_at((70 - 20 * sm(u / 2.5), 14, 95), (0, 34, 0), 48), poz=0.85)


def sh_a3(u, t):        # sadece su beton kubbe mi: alttan kubbeye bakis
    return sk.dis_sahne(t, sk.cam_at((40 + 6 * u, 6, 58 - 4 * u), (0, 52, 0), 50), poz=0.85)


def sh_a4(u, t):        # mit mi gercek mi: yan genis
    return sk.dis_sahne(t, sk.orbit(u, -0.4, 0.06, 270, 255, 60, 66, (0, 40, 0), 36), poz=0.85)


T_B = Z["abd"] - 0.4


def sh_f1(u, t):        # bolunmeden dogan fisyon urunleri
    return rd.bozunma_sahne(t, t - T_B, kc.gcam(u, 85, 78, -0.4, 0.2, 0.1, 46, tgt=(-20, 0, 8)), aktif=0.0, bolunme=True)


def sh_f2(u, t):        # fisyon urunleri yakin
    return rd.bozunma_sahne(t, t - T_B, kc.gcam(u, 72, 64, 0.5, 0.15, 0.05, 44, tgt=(-2, 4, -8)), aktif=0.0, yakin=True)


T_R = Z["genel"] - 0.3


def sh_f3(u, t):        # cok radyoaktif: bozunmalar
    return rd.bozunma_sahne(t, t - T_R, kc.gcam(u, 76, 68, 0.1, 0.2, 0.1, 46, tgt=(0, 0, -8)), aktif=1.0, yakin=True)


def sh_b0(u, t):        # bariyerler sistemi: santral genis (kubbe, binalar)
    return sk.dis_sahne(t, sk.orbit(u, 0.4, 0.08, 330, 310, 70, 80, (0, 30, 0), 40), poz=0.85)


def sh_p1(u, t):        # 1: yakit peleti ve kilif (kesitli cubuk)
    return rd.pelet_sahne(t, rd.pcam(u, (0.03, 0.21, 0.115), (0.025, 0.2, 0.1), (0, 0.15, 0), (0, 0.145, 0), 34), isi=0.4)


def sh_p2(u, t):        # peletler kilifin icinde: yan aci
    return rd.pelet_sahne(t, rd.pcam(u, (-0.05, 0.12, 0.1), (-0.035, 0.13, 0.075), (0, 0.14, 0), (0, 0.14, 0), 34), isi=0.4)


def sh_p3(u, t):        # kilif: ince duvarli metal boru (kesik uc)
    return pk.kesit_sahne(t, pk.kcam(u, (0.018, 0.024, 0.032), (0.015, 0.021, 0.028), (0.001, -0.002, 0), (0.001, -0.002, 0)), sicak=0.55)


def sh_p4(u, t):        # fisyon urunleri suya gecmez: su alti demet
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.62, 4.55, 0.8), (-0.56, 4.45, 0.74), (0, 3.95, 0), (0, 3.9, 0), 46), 0.05,
                          komsu_ins=0.05, notron=0.3)


def sh_p5(u, t):
    return kc.cubuk_sahne(t, kc.ccam(u, (0.9, 3.5, 0.4), (0.85, 3.6, 0.38), (0, 3.85, 0), (0, 3.86, 0), 40), 0.05,
                          komsu_ins=0.05, notron=0.3)


def sh_k1(u, t):        # 2: basinc siniri: reaktor kabi ve borular (koruma kabi ici)
    return kab_sahne(t, kcam(u, (1.5, 13.5, 17.5), (1.0, 12.8, 16.4), (0, 5.0, 0), (0, 5.2, 0), 48))


def sh_k2(u, t):        # borular: alcak aci, nozul ve boru
    return kab_sahne(t, kcam(u, (-7.5, 10.0, 14.5), (-6.8, 9.6, 13.8), (2.0, 6.5, 0.5), (2.0, 6.6, 0.5), 48))


def sh_k3(u, t):        # yakittan kacani da tutar: kab kesik, cekirdek icerde
    return kab_sahne(t, kcam(u, (1.0, 8.0, 17.8), (0.8, 7.6, 16.8), (0, 4.4, 0), (0, 4.2, 0), 50), cut=1.0, kor=0.35)


def sh_k4(u, t):
    return kc.cekirdek_sahne(t, kc.ccam(u, (0.8, 6.2, 2.4), (0.7, 5.9, 2.2), (0, 4.0, 0), (0, 3.9, 0), 50), lambda k: 0.0)


def sh_c1(u, t):        # 3: koruma kabi
    return sk.dis_sahne(t, sk.cam_at((95 - 15 * sm(u / 2.5), 20, 110), (0, 36, 0), 44), poz=0.85)


def sh_c2(u, t):        # gaz sizdirmaz, kubbe bicimli: kubbe ustten
    return sk.dis_sahne(t, sk.orbit(u, 1.6, 0.12, 120, 110, 95, 92, (0, 50, 0), 44), poz=0.85)


def sh_c3(u, t):        # celik donatili beton: duvar yakin
    return sk.dis_sahne(t, sk.cam_at((75 + 3 * u, 10, 60 - 2 * u), (0, 30, 0), 42), poz=0.85)


def sh_d1(u, t):        # derinlemesine savunma: katmanlar (pelet kesiti)
    return pk.kesit_sahne(t, pk.kcam(u, (0.03, 0.045, 0.06), (0.024, 0.042, 0.062), (0, 0.008, 0), (0, 0.008, 0), dur=2.5), sicak=0.55)


def sh_d2(u, t):        # katman 2: kab
    return kab_sahne(t, kcam(u, (-3, 14, 14), (-3.4, 14.5, 15), (0, 5, 0), (0, 5, 0), 50))


def sh_d3(u, t):        # katman 3: koruma kabi
    return sk.dis_sahne(t, sk.cam_at((70, 14, 95), (0, 34, 0), 48), poz=0.85)


def sh_y1(u, t):        # kubbe son katman: geri cekilen genis plan
    return sk.dis_sahne(t, sk.orbit(u, 0.75, 0.08, 330, 420, 40, 60, (0, 30, -30), 48), poz=0.82)


def sh_m1(u, t):        # bu bir mit: kubbe yakin
    return sk.dis_sahne(t, sk.cam_at((60, 12, 80), (0, 38, 0), 48), poz=0.85)


def sh_son1(u, t):
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.06, 520, 500, 30, 36, (0, 40, -60), 50), poz=0.8)


SHOTS = [(-1.0, sh_a1), (Z["radyo"] - 0.1, sh_a2), (Z["sadece"] - 0.1, sh_a3), (Z["mit"] - 0.1, sh_a4),
         (Z["abd"] - 0.1, sh_f1), (Z["bolun"] + 0.6, sh_f2), (Z["genel"] - 0.1, sh_f3), (Z["bunun"] - 0.1, sh_b0),
         (Z["ilki"] - 0.1, sh_p1), (Z["ilki"] + 1.6, sh_p2), (Z["kilif"] - 0.1, sh_p3), (Z["fisyon"] - 0.1, sh_p4),
         (Z["fisyon"] + 1.6, sh_p5), (Z["ikinci"] - 0.1, sh_k1), (Z["kabi"] - 0.3, sh_k2), (Z["yakittan"] - 0.1, sh_k3),
         (Z["yakittan"] + 1.6, sh_k4), (Z["ucuncu"] - 0.1, sh_c1), (Z["gaz"] - 0.1, sh_c2), (Z["celik"] - 0.1, sh_c3),
         (Z["bu"] - 0.1, sh_d1), (Z["hicbir"] - 0.1, sh_d2), (Z["hicbir"] + 1.7, sh_d3), (Z["yani"] - 0.1, sh_y1),
         (Z["mit2"] - 0.5, sh_m1), (END0, sh_son1)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-820)
win2 = kc.win2
koyu_kutu = pk.koyu_kutu
KATMAN = [("1", "PELET + KILIF", Z["ilki"]), ("2", "BASINÇ SINIRI", Z["ikinci"]), ("3", "KORUMA KABI", Z["ucuncu"])]


def katman_baslik(img, t, i, t1):
    no, ad, t0 = KATMAN[i]
    a = win(t, t0 - 0.1, t1, 0.25)
    if a <= 0.003:
        return
    koyu_kutu(img, 110, 350, 970, 520, a * 0.8)
    label(img, "BARİYER %s / 3" % no, 540, 395, a, 44, CYAN, F_B)
    label(img, ad, 540, 470, a, 84, AMBER, F_XB)


def ozet(img, t):
    a = win(t, Z["bu"] - 0.1, Z["yani"] - 0.1, 0.3)
    if a <= 0.003:
        return
    koyu_kutu(img, 110, 350, 970, 790, a * 0.8)
    label(img, "DERİNLEMESİNE SAVUNMA", 540, 400, a, 56, CYAN, F_XB)
    for i, (no, ad, _) in enumerate(KATMAN):
        k = a * fade(t, Z["bu"] + 0.3 + 0.35 * i, Z["bu"] + 0.7 + 0.35 * i)
        label(img, "%s · %s" % (no, ad), 540, 490 + 80 * i, k, 60, WHITE if i < 2 else AMBER, F_XB)
    cardl(img, ["Hiçbir katmana tek", "başına güvenilmez"], 540, 900, win2(t, Z["hicbir"] - 0.1, Z["yani"] - 0.1, 0.3, 0.3), 50,
          amber=True)


def yazilar(img, t):
    a = 1.0 - fade(t, Z["mit"] - 0.35, Z["mit"] - 0.1)
    koyu_kutu(img, 90, 345, 990, 720, a * 0.55)
    lines(img, [("RADYOAKTİF MADDEYİ", WHITE), ("SADECE KUBBE Mİ", AMBER), ("TUTAR?", AMBER)], 420, a, 96)
    lines(img, [("MİT Mİ, GERÇEK Mİ?", CYAN)], 420, win(t, Z["mit"], Z["abd"] - 0.1, 0.25), 86)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 400, win2(t, Z["abd"], Z["bolun"] + 0.5, 0.3, 0.3), 54)
    lines(img, [("FİSYON ÜRÜNLERİ", AMBER)], 430, win(t, Z["bolun"] + 0.6, Z["genel"] - 0.1, 0.25), 90)
    lines(img, [("FİSYON ÜRÜNLERİ", AMBER), ("ÇOK RADYOAKTİF", WHITE)], 430, win(t, Z["genel"] - 0.1, Z["iceride"] - 0.2, 0.0), 90)
    lines(img, [("İÇERİDE", WHITE), ("TUTULMALI", AMBER)], 430, win(t, Z["iceride"] - 0.2, Z["bunun"] - 0.1, 0.25), 96)
    lines(img, [("BARİYERLER", WHITE), ("SİSTEMİ", CYAN)], 430, win(t, Z["bunun"], Z["ilki"] - 0.1, 0.25), 100)
    katman_baslik(img, t, 0, Z["ikinci"] - 0.1)
    cardl(img, ["İnce duvarlı", "metal boru"], 540, 700, win2(t, Z["kilif"], Z["fisyon"] - 0.1, 0.3, 0.3), 54)
    cardl(img, ["Fisyon ürünleri", "suya geçmez"], 540, 700, win2(t, Z["fisyon"], Z["ikinci"] - 0.1, 0.3, 0.3), 54, amber=True)
    katman_baslik(img, t, 1, Z["ucuncu"] - 0.1)
    cardl(img, ["Reaktör kabı", "ve borular"], 540, 700, win2(t, Z["kabi"], Z["yakittan"] - 0.1, 0.3, 0.3), 54)
    cardl(img, ["Yakıttan kaçanı", "da tutar"], 540, 700, win2(t, Z["yakittan"], Z["ucuncu"] - 0.1, 0.3, 0.3), 54, amber=True)
    katman_baslik(img, t, 2, Z["bu"] - 0.1)
    cardl(img, ["Gaz sızdırmaz,", "kubbe biçimli"], 540, 700, win2(t, Z["gaz"], Z["celik"] - 0.1, 0.3, 0.3), 54)
    cardl(img, ["Çelik donatılı", "beton"], 540, 700, win2(t, Z["celik"], Z["bu"] - 0.1, 0.3, 0.3), 54, amber=True)
    ozet(img, t)
    koyu_kutu(img, 90, 360, 990, 610, win(t, Z["yani"], END0, 0.25) * 0.7)
    lines(img, [("KUBBE TEK DUVAR DEĞİL", WHITE), ("SON KATMAN", AMBER)], 430, win(t, Z["yani"] + 0.05, END0, 0.25), 80)
    stamp(img, "MİT", 540, 780, fade(t, Z["mit2"] - 0.1, Z["mit2"] + 0.1) * (1 - fade(t, END0 - 0.1, END0 + 0.3)), AMBER, 150,
          pop=0.3 * (1 - fade(t, Z["mit2"] - 0.1, Z["mit2"] + 0.3)))


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 450, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual, bölüm 2 ve 4", "NRC Glossary: Cladding,",
            "Containment structure, Defense in depth"]
    for i, r in enumerate(rows):
        label(img, r, 540, 540 + i * 56, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i in (0, 2) else MUTED, F_SB if i in (0, 2) else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1060,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 8 (guvenlik katmanlari) henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [111.6, 111.0, 110.9, 112.2, 127.9, 129.6, 130.6, 132.0, 132.3, 133.7, 143.3, 137.9, 129.1, 120.8, 105.9, 97.3, 91.1, 85.3, 74.9, 71.1, 65.8, 61.7, 57.8, 54.1, 56.0, 56.4, 57.9, 65.6, 67.1, 67.0, 72.7, 68.9, 66.5, 72.4, 77.0, 77.0, 77.0, 77.0, 72.1, 65.4, 61.3, 57.6, 55.5, 51.9, 45.9, 40.8, 37.8, 38.2, 39.6, 41.6, 43.3, 43.3, 44.8, 48.9, 52.4, 57.3, 62.1, 63.5, 63.9, 64.3, 64.6, 66.2, 68.8, 70.1, 70.4, 67.1, 61.0, 60.1, 63.7, 70.4, 80.3, 91.5, 104.4, 114.9, 122.6, 132.0, 137.7, 136.5, 130.7, 122.5, 117.2, 112.1, 104.8, 97.9, 88.7, 77.8, 72.9, 72.9, 72.9, 72.9, 74.9, 79.4, 87.8, 100.1, 110.0, 118.8, 128.1, 135.1, 138.2, 138.5, 137.7, 140.1, 141.4, 132.3, 117.3, 103.6, 92.1, 82.3, 73.1, 64.2, 58.8, 57.5, 57.5]   # 2026-11-30 ham olcum (NORM=0 olc); 15,3 sn sonrasi okunus duzeltmesindeki +0,24 sn kaymaya gore yeniden orneklendi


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/v2"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_bariyer_3d", frame, NFRAMES, NAME)
