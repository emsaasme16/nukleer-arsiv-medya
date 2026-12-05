#!/usr/bin/env python3
"""Gercekci 3D Short: Sari pasta nedir? (sari-pasta-nedir.mp4), 1080x1920, KALITE=2 (60 fps).
2026-12-06 yerel Shorts gorevi (Bolum 4: Madenden yakita, "60 saniyede: Sari pasta nedir?").

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/sari-pasta-nedir.words.json.
Kaynaklar (2026-12-06 acilip okundu):
- ABD NRC, "Conventional Uranium Mills": "Trucks deliver uranium ore to the mill, where it is crushed into smaller
  particles before being extracted (or leached). In most cases, sulfuric acid is the leaching agent ... extracting 90 to
  95 percent of the uranium from the ore"; "The mill then concentrates the extracted uranium to produce a material,
  which is called "yellowcake" because of its yellowish color."; "the yellowcake is transported to a uranium conversion
  facility, where it is processed through the stages of the nuclear fuel cycle to produce fuel".
- ABD NRC sozlugu, "Yellowcake": "The solid form of mixed uranium oxide ... can vary in proportion and color from
  yellow to orange to dark green (blackish) depending on the temperature at which the material is dried ... with
  higher drying temperatures producing a darker and less soluble material."
Gorsel: belirli bir tesis taklit edilmez; basamakli acik ocak tepesi, damperler, isleme tesisi (cevher yigini, kirici
binasi, konveyor, acik liç tanklari, koyulastiricilar, kurutma binasi), kirici ici (silindirler), kurutucu tambur,
laboratuvar masasinda uc renkte numune, variller ve tir (logo, marka yok). Kaynakta olmayan sayi ekranda yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_sari_pasta_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_mikroreaktor_3d as mr
import santral
if Q2:
    import cevre
from altyazi_kelime import Altyazi

NAME = "sari-pasta-nedir"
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


Z = dict(ama=zt("ama"), hikaye=zt("Hikaye"), kamyonlar=zt("Kamyonlar"), isleme=zt("işleme"), cevher=zt("Cevher"),
         kucuk=zt("küçük"), sonra=zt("sonra"), sulfurik=zt("sülfürik"), asit=zt("Asit"), doksan=zt("%90'ı"),
         cozelti=zt("Çözeltideki"), kurutulur=zt("kurutulur"), geriye=zt("Geriye"), oksit=zt("oksit"),
         sarimsi=zt("Sarımsı"), ama2=zt("ama", 2), kurutma=zt("kurutma"), saridan=zt("Sarıdan"), turuncu=zt("turuncuya"),
         koyu=zt("koyu"), sicaklik=zt("Sıcaklık"), koyulasir=zt("koyulaşır"), henuz=zt("henüz"), once=zt("önce", 2),
         donusturme=zt("dönüştürme"), yakit2=zt("yakıt", 2), devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

VURGU = ["sarı", "madende", "cevherini", ("kırılır", "sülfürik"), "%90'ı", "kurutulur", "oksit", "pasta",
         "sıcaklığına", ("turuncuya", "yeşile"), ("koyulaşır", "değildir"), "dönüştürme", "sonra", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Hikaye",): "Hikâye"}, son=END0)

# ----------------------------------------------------------------- malzemeler (hepsi mat; parlama yok)
TOPRAK = Mat(srgb((146, 118, 88)), 1.0, pat="toprak", scale=0.25)          # ocak basamaklari
TOPRAK_K = Mat(srgb((120, 98, 76)), 1.0, pat="toprak", scale=0.3)
CAKIL = Mat(srgb((124, 112, 96)), 1.0, pat="toprak", scale=0.6)            # maden yolu
CEVHER = Mat(srgb((88, 80, 72)), 0.95, pat="toprak", scale=1.2)            # cevher yigini / tas
TAS = Mat(srgb((104, 96, 88)), 0.95, pat="beton", scale=0.8)
GOVDE = Mat(srgb((178, 180, 182)), 0.6, 0.15, pat="boya", scale=0.5)       # damper: acik gri, logosuz
KASA = Mat(srgb((96, 98, 100)), 0.7, 0.4, pat="fircali", scale=1.0)
CELIK = Mat(srgb((150, 154, 158)), 0.55, 0.6, pat="fircali", scale=1.2)     # puruzlu (spekuler dusuk)
TANK_D = Mat(srgb((176, 180, 184)), 0.6, 0.3, pat="boya", scale=0.6)
SIVI = Mat(srgb((118, 112, 62)), 0.75, 0.0)                                  # liç cozeltisi: bulanik, mat
SIVI_K = Mat(srgb((92, 94, 80)), 0.8, 0.0)                                   # koyulastirici
BETON_Z = Mat(srgb((120, 118, 114)), 1.0, pat="beton", scale=0.5)
KAUCUK = Mat(srgb((30, 30, 32)), 0.9, 0.0)
SARI_B = Mat(srgb((200, 160, 40)), 0.6, 0.25, pat="boya", scale=0.5)        # korkuluk / vinc boyasi
VARIL = Mat(srgb((52, 70, 96)), 0.6, 0.3, pat="boya", scale=0.5)
PALET = Mat(srgb((132, 104, 70)), 1.0, pat="ahsap", scale=0.6)
# sari pasta renkleri (sozluk: sari -> turuncu -> koyu yesil/siyahimsi); toz: tamamen mat
TOZ = {"sari": Mat(srgb((200, 164, 58)), 1.0, pat="seramik", scale=6.0),
       "turuncu": Mat(srgb((192, 108, 40)), 1.0, pat="seramik", scale=6.0),
       "yesil": Mat(srgb((50, 62, 40)), 1.0, pat="seramik", scale=6.0)}


def _yigin_mesh(seed=4, seg=64):
    """duzensiz toz yigini: yaricap ve yukseklik acisal gurultuyle oynar (puruzsuz kubbe gibi durmasin)."""
    rng = np.random.default_rng(seed)
    harm = [(k, rng.uniform(0.02, 0.06) / k ** 0.6, rng.uniform(0, 6.28)) for k in range(2, 9)]
    prof = [(1.0, 0.0), (0.86, 0.17), (0.6, 0.4), (0.3, 0.58), (0.0, 0.64)]
    v = m_lathe(prof, seg)
    a = np.arctan2(v[:, 2], v[:, 0])
    r = np.hypot(v[:, 0], v[:, 2])
    f = 1.0 + sum(A * np.sin(k * a + p) for k, A, p in harm) * np.clip(r * 1.4, 0, 1)
    v[:, 0] *= f
    v[:, 2] *= f
    v[:, 1] *= 1.0 + 0.5 * (f - 1.0)
    return v


YIGIN = ("yigin2", _yigin_mesh)
DISK_U = ("disk_ust", lambda: m_lathe([(1.0, 0.0), (0.0, 0.0)], 56))        # normal yukari


def _ocak_profil():
    p, r, y = [], 170.0, 0.0
    for i in range(6):
        p += [(r, y), (r - 7.0, y + 9.0)]
        r, y = r - 21.0, y + 9.0
    p += [(r + 14.0, y), (0.0, y + 1.0)]
    return p


OCAK = ("ocak_tepe", lambda: m_lathe(_ocak_profil(), 72, smooth=False))
OCAK_C = np.array([-480.0, 0.0, -330.0])
YOL_A = np.array([-338.0, 0.0, -232.0])     # ocak eteginden tesise
YOL_B = np.array([-42.0, 0.0, 14.0])


def yon_ry(fx, fz):
    """+x eksenini (fx, 0, fz) yonune ceviren ry acisi."""
    return ry(math.atan2(-fz, fx))


# ----------------------------------------------------------------- modeller
def damper(S, T, t=0.0, yuk=True, hiz=0.0):
    """maden damperi (+x ileri). tabani y=0."""
    rot = -t * hiz / 1.25
    S.add(BOX, T @ TRS((0.2, 1.7, 0), s=(8.6, 0.8, 2.6)), KASA)                 # sasi
    S.add(BOX, T @ TRS((3.6, 3.1, -0.6), s=(1.8, 2.0, 1.9)), GOVDE)            # kabin
    S.add(BOX, T @ TRS((4.52, 3.4, -0.6), s=(0.05, 0.9, 1.6)), mr.CAMM)
    S.add(BOX, T @ TRS((3.6, 3.4, -1.56), s=(1.2, 0.8, 0.04)), mr.CAMM)
    S.add(BOX, T @ TRS((4.3, 2.2, 0.9), s=(1.2, 1.2, 1.1)), KASA)              # motor kaputu
    S.add(BOX, T @ TRS((-0.9, 2.45, 0), s=(6.4, 0.3, 3.8)), GOVDE)             # kasa tabani
    for sz in (-1, 1):
        S.add(BOX, T @ TRS((-0.9, 3.5, sz * 1.85), s=(6.4, 2.1, 0.12)), GOVDE)
    S.add(BOX, T @ TRS((2.25, 3.5, 0), s=(0.12, 2.1, 3.8)), GOVDE)
    S.add(BOX, T @ TRS((3.0, 4.75, 0), s=(1.8, 0.14, 3.8)), GOVDE)             # kabin siperligi
    for (x, r) in ((3.2, 1.25), (-2.6, 1.25)):
        for sz in (-1, 1):
            mr.teker(S, T, x, sz * 1.45, r=r, w=0.85, rot=rot)
    if yuk:
        rng = np.random.default_rng(3)
        for k in range(14):
            x, z = rng.uniform(-3.6, 1.6), rng.uniform(-1.4, 1.4)
            s = rng.uniform(0.5, 0.85)
            S.add(ROCKS[k % 6], T @ TRS((x, 2.9 + rng.uniform(0.2, 0.9), z), ry(k * 1.7), (s, s * 0.8, s)), CEVHER)
        S.add(YIGIN, T @ TRS((-0.9, 2.6, 0), s=(2.6, 2.4, 1.7)), CEVHER)


def lic_tank(S, T, t, r=6.5, h=9.0, sivi=SIVI, kopru=True):
    """ustu acik karistirmali liç tanki (ici gorunur): duvar, taban, sivi, kopru + karistirici."""
    S.add(CYL_OPEN, T @ TRS((0, h / 2, 0), s=(r, h, r)), TANK_D)
    S.add(CYL_OPEN, T @ TRS((0, h / 2, 0), s=(r - 0.12, h, r - 0.12)), TANK_D)
    S.add(DISK_U, T @ TRS((0, h - 0.01, 0), s=(r, 1, r)), TANK_D)
    S.add(DISK_U, T @ TRS((0, h - 1.1, 0), s=(r - 0.12, 1, r - 0.12)), sivi)
    S.add(BOX, T @ TRS((0, h + 0.05, 0), s=(2 * r + 0.6, 0.12, 0.2)), CELIK)   # ust bilezik
    if kopru:
        S.add(BOX, T @ TRS((0, h + 0.35, 0), s=(2 * r + 1.0, 0.2, 1.4)), CELIK)
        for sz in (-0.7, 0.7):
            S.add(BOX, T @ TRS((0, h + 0.9, sz), s=(2 * r + 1.0, 0.06, 0.05)), SARI_B)
            for k in range(-3, 4):
                S.add(BOX, T @ TRS((k * r / 3.2, h + 0.62, sz), s=(0.05, 0.6, 0.05)), SARI_B)
        S.add(BOX, T @ TRS((0, h + 1.0, 0), s=(1.2, 1.1, 1.1)), Mat(srgb((60, 90, 120)), 0.6, 0.3, pat="boya"))  # motor
        S.add(CYL_LO, T @ TRS((0, h - 1.0, 0), ry(t * 2.0), (0.12, 2.2, 0.12)), CELIK)
    rng = np.random.default_rng(int(r * 10))
    for k in range(26):                                                    # yuzeyde donen kopuk
        a = k * 0.73 + t * 0.6
        d = (0.25 + 0.7 * ((k * 0.37) % 1.0)) * (r - 0.6)
        S.particle(tuple((T @ np.array([math.cos(a) * d, h - 1.05, math.sin(a) * d, 1.0]))[:3]), 0.7 + 0.5 * (k % 3),
                   (0.78, 0.76, 0.6, 0.35), kind=1, seed=k * 0.9, rot=a)


def koyulastirici(S, T, t, r=14.0):
    S.add(CYL, T @ TRS((0, 1.6, 0), s=(r, 3.2, r)), BETON_Z)
    S.add(DISK_U, T @ TRS((0, 3.22, 0), s=(r - 0.5, 1, r - 0.5)), SIVI_K)
    S.add(BOX, T @ TRS((0, 3.9, 0), ry(t * 0.25), (2 * r, 0.4, 1.2)), CELIK)  # donen tarak koprusu
    S.add(CYL_LO, T @ TRS((0, 4.2, 0), s=(1.0, 1.4, 1.0)), Mat(srgb((60, 90, 120)), 0.6, 0.3, pat="boya"))


def varil(S, T):
    S.add(CYL, T @ TRS((0, 0.44, 0), s=(0.29, 0.88, 0.29)), VARIL)
    for y in (0.3, 0.59):
        S.add(CYL_LO, T @ TRS((0, y, 0), s=(0.296, 0.03, 0.296)), VARIL)
    S.add(CYL_LO, T @ TRS((0, 0.885, 0), s=(0.3, 0.02, 0.3)), KASA)


def palet_varil(S, T):
    S.add(BOX, T @ TRS((0, 0.07, 0), s=(1.2, 0.14, 1.2)), PALET)
    for dx in (-0.31, 0.31):
        for dz in (-0.31, 0.31):
            varil(S, T @ TRS((dx, 0.14, dz)))


# ----------------------------------------------------------------- dis sahne: ocak + isleme tesisi
def ortam(S):
    mr.ortam(S)
    S.exposure = 0.8


def kamyon_konum(s):
    p = YOL_A + (YOL_B - YOL_A) * s
    d = YOL_B - YOL_A
    return p, d / np.linalg.norm(d)


def dis_sahne(t, cam, kamyon_s=None, tesis=True, tir_x=None):
    S = Sahne()
    ortam(S)
    CV = Q2 and cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), mr.CIM_MAT)
    # acik ocak (basamakli tepe) + basamaklarda damperler
    S.add(OCAK, TRS(tuple(OCAK_C)), TOPRAK)
    S.add(DISK_U, TRS((OCAK_C[0], 0.06, OCAK_C[2]), s=(205, 1, 205)), TOPRAK_K)  # ocak etegi (cimsiz)
    for k, (i, a0, v) in enumerate(((1, 0.6, 0.05), (3, 2.2, -0.06), (2, 4.0, 0.045))):
        R = 170.0 - i * 21.0 - 14.0
        a = a0 + v * t
        p = OCAK_C + np.array([math.cos(a) * R, (i + 1) * 9.0 - 9.0 * (i == -1), math.sin(a) * R])
        f = np.array([-math.sin(a), math.cos(a)]) * np.sign(v)
        damper(S, TRS(tuple(p), yon_ry(f[0], f[1])), t, yuk=(k != 1), hiz=abs(v) * R)
    # tasima yolu (ocak -> tesis)
    d = YOL_B - YOL_A
    L = float(np.linalg.norm(d))
    S.add(BOX, TRS(tuple((YOL_A + YOL_B) / 2 + np.array([0, 0.05, 0])), yon_ry(d[0] / L, d[2] / L), (L + 30, 0.1, 12)), CAKIL)
    if kamyon_s is not None:
        p, u = kamyon_konum(kamyon_s)
        damper(S, TRS(tuple(p + np.array([-u[2], 0, u[0]]) * 2.8), yon_ry(u[0], u[2])), t, yuk=True, hiz=8.0)
        p2, _ = kamyon_konum(min(1.0, kamyon_s + 0.35))
        damper(S, TRS(tuple(p2 - np.array([-u[2], 0, u[0]]) * 2.8), yon_ry(-u[0], -u[2])), t, yuk=False, hiz=8.0)
    if tesis:
        tesis_kur(S, t)
    if tir_x is not None:                                                   # tesisten cikan varil yuklu tir
        tir_varil(S, TRS((tir_x, 0, 70)), t)
    if CV:
        bos = ((OCAK_C[0], OCAK_C[2], 215.0),) + tuple(tuple(YOL_A + d * s)[0::2] + (24.0,) for s in np.linspace(0, 1, 12)) \
            + tuple((x, 70.0, 26.0) for x in range(-200, 401, 40))
        cevre.cevre_doldur(S, (60.0, 0.0, 10.0), 150.0, 41, "bina_gunduz", goz=cam.eye, t=t, bos=bos, gorus=())
    S.shadow_box = ((cam.tgt[0], 0, cam.tgt[2]), 160)
    return ciz(S, cam, t)


def tesis_kur(S, t):
    S.add(BOX, TRS((60, 0.06, 10), s=(250, 0.12, 120)), Mat(srgb((112, 110, 104)), 1.0, pat="beton", scale=0.3))
    S.add(YIGIN, TRS((-30, 0, 30), s=(20, 16, 20)), CEVHER)                 # cevher yigini
    santral.building(S, TRS((0, 0, 0)), 18, 18, 14, santral.PANEL, doors=1, windows=2)      # kirici binasi
    S.add(CYL_LO, align(np.array([-24.0, 2.0, 22.0]), np.array([-7.0, 16.0, 4.0]), 0.9), KASA)  # konveyor galerisi
    for k in range(4):
        q = np.array([-24.0, 0.0, 22.0]) + (np.array([-7.0, 0.0, 4.0]) - np.array([-24.0, 0.0, 22.0])) * (k + 0.5) / 4
        S.add(CYL_LO, align(q, q + np.array([0, 2 + 14 * (k + 0.5) / 4 - 0.8, 0]), 0.25), KASA)
    S.add(CYL_LO, align(np.array([9.0, 12.0, 0.0]), np.array([24.0, 9.6, -3.0]), 0.6), KASA)  # kirici -> tanklar
    for i, x in enumerate((32.0, 48.0, 64.0)):                              # liç tanklari (2 x 3)
        for z in (-10.0, 8.0):
            lic_tank(S, TRS((x, 0, z)), t + i)
    S.add(BOX, TRS((48, 10.4, -1), s=(48, 0.25, 2.0)), CELIK)               # tanklar arasi yuruyus yolu
    koyulastirici(S, TRS((98, 0, -14)), t)
    koyulastirici(S, TRS((98, 0, 22)), t + 3)
    santral.building(S, TRS((140, 0, 4)), 32, 16, 22, santral.PANEL_BEJ, doors=2, windows=4)  # kurutma / paketleme
    S.add(CYL_LO, TRS((150, 22, -2), s=(1.0, 12, 1.0)), Mat(srgb((150, 150, 150)), 0.7, 0.3))  # baca
    for k in range(6):
        palet_varil(S, TRS((126 + k * 1.6, 0.12, 22)))
    for k, (x, z, a) in enumerate(((14, 12, 1.2), (40, 1.5, -0.4), (128, 19, 2.0), (96, 5, 0.3))):
        santral.human(S, TRS((x, 0, z), ry(a)), walk=t * 2.0 * (k == 0))


def tir_varil(S, T, t):
    mr.tir(S, T, t, yuk=False)
    for k in range(5):
        for dz in (-0.62, 0.62):
            palet_varil(S, T @ TRS((-7.4 + k * 1.3 * 2, 1.4, dz)))


# ----------------------------------------------------------------- ic sahneler
def ic_ortam(S, poz=0.9):
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.025, 0.032)
    S.sun_dir = norm((-0.4, 0.8, 0.45))
    S.sun_col = (1.4, 1.4, 1.45)
    S.sky_zen, S.sky_hor, S.gnd = (0.34, 0.36, 0.4), (0.42, 0.44, 0.47), (0.12, 0.12, 0.13)
    S.amb, S.env = 0.55, 0.7
    S.exposure = poz
    S.bloom, S.bloom_th = 0.25, 2.4


def hol(S, w=60, d=36, h=14):
    S.add(BOX, TRS((0, -0.05, 0), s=(w, 0.1, d)), ZEMIN_MAT)
    duvar = Mat(srgb((92, 96, 100)), 0.9, pat="beton", scale=0.4)
    for sz in (-1, 1):
        S.add(BOX, TRS((0, h / 2, sz * d / 2), s=(w, h, 0.4)), duvar)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * w / 2, h / 2, 0), s=(0.4, h, d)), duvar)
    for k in range(int(w / 8) + 1):
        x = -w / 2 + 4 + k * 8
        S.add(BOX, TRS((x, h - 0.6, 0), s=(0.5, 0.8, d - 1)), KASA)
        for z in (-d / 4, d / 4):
            S.add(BOX, TRS((x + 2, h - 1.3, z), s=(1.6, 0.1, 0.5)), Mat((1, 1, 1), 0.3, emi=(4.5, 4.5, 4.3)))
    S.lights.append(((0, h - 1, 0), 45, (0.9, 0.92, 0.95), 0.8))


def lab_sahne(t, cam, odak="hepsi"):
    """numune masasi: uc tepside sari pasta (sari, turuncu, koyu yesil)."""
    S = Sahne()
    ic_ortam(S, 0.95)
    hol(S, 24, 16, 6)
    S.add(BOX, TRS((0, 0.92, 0), s=(5.6, 0.08, 1.8)), Mat(srgb((70, 74, 78)), 0.8, 0.1, pat="beton", scale=1.5))  # masa
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(BOX, TRS((sx * 2.6, 0.45, sz * 0.75), s=(0.08, 0.9, 0.08)), KASA)
    for i, (x, k) in enumerate(((-1.65, "sari"), (0.0, "turuncu"), (1.65, "yesil"))):
        S.add(BOX, TRS((x, 0.99, 0), s=(1.3, 0.06, 1.1)), CELIK)
        S.add(BOX, TRS((x, 1.04, 0), s=(1.18, 0.05, 0.98)), Mat(srgb((120, 124, 128)), 0.8, 0.2))
        S.add(YIGIN, TRS((x, 1.06, 0), ry(i * 1.3), (0.46, 0.42, 0.4)), TOZ[k])
    S.add(BOX, TRS((-1.0, 1.07, 0.72), ry(0.3), (0.5, 0.03, 0.09)), CELIK)              # kepce
    for k in range(5):                                                                # raf + kavanozlar (arka)
        S.add(BOX, TRS((-6 + k * 3, 1.6, -7.4), s=(2.6, 0.06, 0.8)), KASA)
        S.add(BOX, TRS((-6 + k * 3, 2.6, -7.4), s=(2.6, 0.06, 0.8)), KASA)
        for j in range(3):
            S.add(CYL_LO, TRS((-6.8 + k * 3 + j * 0.7, 1.85, -7.4), s=(0.18, 0.44, 0.18)), Mat(srgb((150, 140, 110)), 0.7))
    santral.human(S, TRS((2.4, 0, -1.8), ry(-2.2)), col=(0.85, 0.86, 0.88))
    S.lights.append(((0, 4.5, 1.0), 9, (1.0, 0.98, 0.94), 1.1))
    S.shadow_box = ((0, 0, 0), 9)
    return ciz(S, cam, t)


def kirici_sahne(t, cam):
    """kirici ici: buyuk taslar iki donen silindirin arasindan gecer, kucuk taneler banda duser."""
    S = Sahne()
    ic_ortam(S, 0.95)
    hol(S, 40, 24, 16)
    for sz in (-1, 1):                                                      # huni yan duvarlari
        S.add(BOX, TRS((0, 9.5, sz * 2.6), rx(-sz * 0.5), (5.0, 4.0, 0.2)), KASA)
    for sx in (-1, 1):
        S.add(BOX, TRS((sx * 2.6, 9.5, 0), s=(0.2, 4.0, 6.0)), KASA)
    for sz in (-0.95, 0.95):                                                # silindirler (zit yonde doner)
        S.add(CYL, TRS((0, 6.6, sz), rz(math.pi / 2) @ ry(t * 3.0 * (1 if sz > 0 else -1)), (0.9, 4.4, 0.9)), CELIK)
        for k in range(10):
            S.add(BOX, TRS((0, 6.6, sz), rx(t * 3.0 * (1 if sz > 0 else -1) + k * 0.628)) @ TRS((0, 0.92, 0), s=(4.3, 0.08, 0.12)), KASA)
    rng = np.random.default_rng(7)
    for k in range(18):                                                     # dusen buyuk taslar
        ph = (k / 18 + t * 0.45) % 1.0
        y = 12.5 - ph * 5.6
        x = rng.uniform(-1.8, 1.8)
        z = rng.uniform(-0.6, 0.6) * (1 - ph)
        s = rng.uniform(0.35, 0.6)
        S.add(ROCKS[k % 6], TRS((x, y, z), rx(t * 2 + k) @ ry(k), (s, s, s)), CEVHER)
    S.add(BOX, TRS((0, 1.0, 0), s=(30, 0.12, 2.4)), KAUCUK)                 # bant
    for sz in (-1.3, 1.3):
        S.add(BOX, TRS((0, 0.8, sz), s=(30, 0.5, 0.15)), KASA)
    for k in range(70):                                                     # kucuk taneler bantta akar
        x = -15 + ((k * 0.43 + t * 2.4) % 30.0)
        S.add(ROCKS[k % 6], TRS((x, 1.16, ((k * 0.61) % 1.8) - 0.9), ry(k), (0.13, 0.1, 0.13)), CEVHER)
    for k in range(10):
        ph = (k / 10 + t * 1.3) % 1.0
        S.add(ROCKS[k % 6], TRS((((k * 0.37) % 1.6) - 0.8, 5.6 - ph * 4.3, ((k * 0.53) % 1.0) - 0.5), ry(k), (0.14, 0.12, 0.14)), CEVHER)
    for x in (-8, 8):
        santral.human(S, TRS((x, 0, 4.0), ry(1.2 if x < 0 else -2.0)))
    S.shadow_box = ((0, 0, 0), 20)
    return ciz(S, cam, t)


def kurutma_sahne(t, cam, dolu=0.5):
    """kurutucu tambur (doner, egik) + bosaltma ucundan dokulen sari toz + yigin."""
    S = Sahne()
    ic_ortam(S, 0.95)
    hol(S, 48, 26, 15)
    egim = 0.06
    R = rz(math.pi / 2 + egim)
    for x in (-8.0, 2.0):                                                   # tasiyici kaideler + makaralar
        S.add(BOX, TRS((x, 1.4, 0), s=(1.4, 2.8, 4.4)), BETON_Z)
        for sz in (-1, 1):
            S.add(CYL_LO, TRS((x, 3.0, sz * 1.5), rz(math.pi / 2), (0.35, 0.8, 0.35)), CELIK)
    S.add(CYL, TRS((-3.0, 4.6, 0), R @ ry(t * 0.8), (1.8, 14.0, 1.8)), Mat(srgb((120, 116, 108)), 0.65, 0.4, pat="fircali", scale=0.8))
    for dx in (-8.0, 2.0, -3.0):
        S.add(CYL, TRS((dx, 4.6 - (dx + 3) * math.tan(egim) * 0.0, 0), R, (1.95, 0.5, 1.95)), KASA)
    S.add(CYL, TRS((-2.0, 4.55, 0), R, (1.98, 0.9, 1.98)), Mat(srgb((70, 74, 80)), 0.6, 0.4))   # disli
    S.add(BOX, TRS((5.2, 4.0, 0), s=(2.0, 5.0, 4.4)), KASA)                 # bosaltma kafasi
    S.add(BOX, TRS((5.2, 1.6, 0), s=(1.0, 0.8, 1.0)), KASA)
    # toz akisi + toplama kabi
    for k in range(60):
        ph = (k / 60 + t * 1.6) % 1.0
        S.particle((5.2 + ((k * 0.31) % 0.4) - 0.2, 1.2 - ph * 0.9, ((k * 0.47) % 0.4) - 0.2), 0.22 + 0.25 * ph,
                   (0.84, 0.68, 0.2, 0.55 * (1 - ph * 0.6)), kind=1, seed=k * 0.7, rot=k)
    S.add(CYL_OPEN, TRS((5.2, 0.45, 0), s=(1.1, 0.9, 1.1)), CELIK)
    S.add(YIGIN, TRS((5.2, 0.15 + 0.3 * dolu, 0), s=(1.05, 0.5, 1.05)), TOZ["sari"])
    for k in range(8):
        palet_varil(S, TRS((10 + (k % 4) * 1.5, 0, -3 + (k // 4) * 1.6)))
    santral.human(S, TRS((8.0, 0, 3.0), ry(-2.4)), col=(0.85, 0.86, 0.88))
    S.shadow_box = ((0, 0, 0), 20)
    return ciz(S, cam, t)


def donusum_sahne(t, cam, tir_x):
    """donusturme tesisi (genel; logosuz): uzun proses binalari, tanklar, baca; varil yuklu tir gelir."""
    S = Sahne()
    ortam(S)
    CV = Q2 and cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), mr.CIM_MAT)
    S.add(BOX, TRS((0, 0.05, 0), s=(3000, 0.1, 14)), mr.ASFALT)
    for k in range(-150, 150):
        S.add(BOX, TRS((k * 10.0, 0.11, 0), s=(4.0, 0.02, 0.18)), mr.SERIT)
    S.add(BOX, TRS((40, 0.06, -60), s=(150, 0.12, 90)), Mat(srgb((112, 110, 104)), 1.0, pat="beton", scale=0.3))
    santral.building(S, TRS((10, 0, -70)), 60, 22, 30, santral.PANEL, doors=2, windows=6)
    santral.building(S, TRS((70, 0, -60)), 34, 30, 26, santral.PANEL_BEJ, doors=1, windows=4)
    santral.building(S, TRS((-20, 0, -30)), 20, 9, 14, santral.PANEL_BEJ, doors=1, windows=2)
    S.add(CYL_LO, TRS((88, 30, -68), s=(1.4, 60, 1.4)), Mat(srgb((160, 160, 160)), 0.7, 0.3))
    for k in range(4):
        santral.tank(S, TRS((100 + (k % 2) * 12, 0, -30 - (k // 2) * 12)), 4.0, 9.0)
    santral.fence(S, TRS((40, 0, -14)), 150)
    tir_varil(S, TRS((tir_x, 0, 3.2)), t)
    if CV:
        bos = tuple((x, -17.0, 46.0) for x in range(-300, 301, 30))
        cevre.cevre_doldur(S, (40.0, 0.0, -50.0), 110.0, 52, "bina_gunduz", goz=cam.eye, t=t, bos=bos, gorus=())
    S.shadow_box = ((tir_x, 0, -30), 110)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
cam_at = mr.cam_at


def sh_a1(u, t):        # acilis: masada sari pasta, yakindan yavas yaklasma
    return lab_sahne(t, cam_at((-1.65 + 1.3 - 0.2 * u, 2.05 - 0.05 * u, 2.9 - 0.25 * u), (-1.5, 1.05, 0), 40))


def sh_a2(u, t):        # uc renk: ne de her zaman sari
    return lab_sahne(t, cam_at((1.2 - 0.6 * u, 2.4, 3.6), (0.0, 1.1, 0), 42))


def sh_m1(u, t):        # madende baslar: ocak havadan
    c = OCAK_C
    a = 0.7 + 0.05 * u
    return dis_sahne(t, cam_at((c[0] + math.cos(a) * 380, 170 - 6 * u, c[2] + math.sin(a) * 380), (c[0], 20, c[2]), 46),
                     tesis=False)


def sh_m2(u, t):        # basamakta damper (yakin, olcek)
    c = OCAK_C
    i, a0, v = 1, 0.6, 0.05
    R = 170.0 - i * 21.0 - 14.0
    a = a0 + v * t
    p = c + np.array([math.cos(a) * R, 18.0, math.sin(a) * R])
    out = np.array([math.cos(a), 0, math.sin(a)])
    return dis_sahne(t, cam_at(p + out * 30 + np.array([0, 9, 0]) + np.array([-math.sin(a), 0, math.cos(a)]) * 10,
                               p + np.array([0, 2.5, 0]), 44), tesis=False)


def sh_m3(u, t):        # kamyon tesise gider (yol boyunca, yukaridan)
    s = 0.86 + 0.035 * u
    p, d = kamyon_konum(s)
    return dis_sahne(t, cam_at(p + np.array([-d[2], 0, d[0]]) * 60 - d * 40 + np.array([0, 38, 0]), p + d * 30, 46),
                     kamyon_s=s)


def sh_m4(u, t):        # isleme tesisi genis
    a = 2.3 - 0.05 * u
    return dis_sahne(t, cam_at((60 + math.cos(a) * 230, 110 - 4 * u, 10 + math.sin(a) * 230), (55, 4, 6), 48), kamyon_s=0.97)


def sh_k1(u, t):        # kirici: taslar silindirlere
    return kirici_sahne(t, cam_at((7.5 - 0.5 * u, 15.0, 8.5), (0, 6.4, 0), 50))


def sh_k2(u, t):        # kucuk taneler bantta
    return kirici_sahne(t, cam_at((-10 + 1.2 * u, 3.6, 5.0), (-3, 1.0, 0), 44))


def sh_l1(u, t):        # liç tanklari (yukaridan, sira)
    return dis_sahne(t, cam_at((22 + 6 * u, 34, 36), (50, 6, -2), 46))


def sh_l2(u, t):        # acik tankin ici: donen bulanik cozelti
    return dis_sahne(t, cam_at((40.5 - 0.8 * u, 15.5, 1.0), (48, 7.6, -9.5), 48))


def sh_l3(u, t):        # %90-95: tank sirasi boyunca
    return dis_sahne(t, cam_at((76 - 4 * u, 18, 26), (44, 6, -4), 46))


def sh_d1(u, t):        # cozelti koyulastiricilarda derisir
    return dis_sahne(t, cam_at((70 + 4 * u, 34, 48), (98, 3, 4), 46))


def sh_d2(u, t):        # kurutucu tambur
    return kurutma_sahne(t, cam_at((-14 + 2 * u, 7.5, 13), (0, 3.8, 0), 46), dolu=0.3)


def sh_p1(u, t):        # toz dokulur
    return kurutma_sahne(t, cam_at((10.5 - 0.6 * u, 3.0, 5.2), (5.2, 1.0, 0), 44), dolu=0.5 + 0.2 * u)


def sh_p2(u, t):        # sari pasta: yakin
    return lab_sahne(t, cam_at((-1.65 - 0.9 + 0.3 * u, 1.85, 2.1), (-1.65, 1.1, 0), 40))


def sh_r1(u, t):        # renk sicakliga bagli: uc tepsi
    return lab_sahne(t, cam_at((-2.6 + 0.5 * u, 2.7, 3.4), (0.2, 1.05, 0), 42))


def sh_r2(u, t):        # sari -> turuncu -> koyu yesil: kamera tepsiler boyunca kayar
    x = -1.65 + 3.3 * sm(u / 3.0)
    return lab_sahne(t, cam_at((x - 0.4, 1.9, 1.7), (x, 1.12, 0), 40))


def sh_r3(u, t):        # sicaklik arttikca: tambur sicak uc
    return kurutma_sahne(t, cam_at((4 - 1.5 * u, 9.0, -9.5), (-3, 4.4, 0), 46), dolu=0.8)


def sh_v1(u, t):        # henuz yakit degil: variller
    return kurutma_sahne(t, cam_at((17.5 - 0.6 * u, 3.2, 5.5), (11.5, 0.8, -1.0), 44), dolu=0.9)


def tx(u):
    return -45.0 + u * 16.0


def sh_v2(u, t):        # tir variller ile yolda
    x = tx(u)
    return donusum_sahne(t, cam_at((x + 26 - 4 * u, 7.0, 24), (x - 2, 1.8, 2), 44), x)


def sh_v3(u, t):        # donusturme tesisi, genis; tir gelir
    x = tx(u + 2.0)
    return donusum_sahne(t, cam_at((x - 70 + 6 * u, 46 + 2 * u, 90), (x + 40, 4, -40), 48), x)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.05, sh_a2), (Z["hikaye"] - 0.15, sh_m1), (Z["kamyonlar"] - 0.2, sh_m2),
         (Z["isleme"] - 0.6, sh_m3), (Z["cevher"] - 0.9, sh_m4), (Z["cevher"] + 0.4, sh_k1), (Z["kucuk"] - 0.1, sh_k2),
         (Z["sonra"] - 0.1, sh_l1), (Z["asit"] - 0.15, sh_l2), (Z["doksan"] - 0.3, sh_l3), (Z["cozelti"] - 0.1, sh_d1),
         (Z["kurutulur"] - 0.6, sh_d2), (Z["geriye"] + 0.6, sh_p1), (Z["sarimsi"] - 0.1, sh_p2), (Z["ama2"] - 0.1, sh_r1),
         (Z["saridan"] - 0.1, sh_r2), (Z["sicaklik"] + 0.6, sh_r3), (Z["henuz"] - 0.5, sh_v1), (Z["once"] - 0.1, sh_v2),
         (Z["yakit2"] - 0.2, sh_v3)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def kutu_satir(img, t, a0, a1, rows, size, y0=420, x0=120, x1=960, r=0.25):
    k = win(t, a0, a1, r)
    n = len(rows)
    koyu_kutu(img, x0, y0 - 70, x1, y0 - 70 + int(size * 1.18 * n) + 60, k)
    lines(img, rows, y0, k, size)


def yazilar(img, t):
    a = (1.0 - fade(t, Z["hikaye"] - 0.3, Z["hikaye"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 690, a)
    lines(img, [("ADI SARI PASTA", AMBER)], 400, a, 100)
    lines(img, [("AMA NE PASTA,", WHITE), ("NE DE HER ZAMAN SARI", WHITE)], 530,
          a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2), 72)
    kutu_satir(img, t, Z["hikaye"] + 0.05, Z["kamyonlar"] - 0.1, [("HİKÂYE", WHITE), ("MADENDE BAŞLAR", AMBER)], 88)
    kutu_satir(img, t, Z["kamyonlar"], Z["cevher"] - 0.1, [("CEVHER", WHITE), ("İŞLEME TESİSİNE", AMBER)], 84)
    kutu_satir(img, t, Z["cevher"], Z["sonra"] - 0.1, [("1. KIRMA", AMBER), ("KÜÇÜK TANELER", WHITE)], 86)
    kutu_satir(img, t, Z["sonra"], Z["doksan"] - 0.4, [("2. SÜLFÜRİK ASİTLE", CYAN), ("YIKAMA (LİÇ)", WHITE)], 80)
    cardl(img, ["%90-95", "uranyum çözülür"], 540, 500, win(t, Z["doksan"] - 0.3, Z["cozelti"] - 0.1, 0.3), 90, amber=True)
    kutu_satir(img, t, Z["cozelti"], Z["geriye"] - 0.1, [("3. DERİŞTİR", WHITE), ("VE KURUT", AMBER)], 92)
    kutu_satir(img, t, Z["geriye"], Z["sarimsi"] - 0.1, [("KATI", WHITE), ("URANYUM OKSİT", AMBER), ("KARIŞIMI", WHITE)], 82)
    k = win(t, Z["sarimsi"], Z["ama2"] - 0.1, 0.25)
    koyu_kutu(img, 160, 380, 920, 560, k)
    label(img, "SARI PASTA", 540, 470, k, 118, AMBER, F_XB)
    kutu_satir(img, t, Z["ama2"], Z["saridan"] - 0.1, [("RENK", WHITE), ("KURUTMA SICAKLIĞINA", CYAN), ("BAĞLI", WHITE)], 76)
    k = win(t, Z["saridan"], Z["sicaklik"] - 0.1, 0.25)
    koyu_kutu(img, 100, 350, 980, 600, k)
    label(img, "SARI", 540, 410, k * fade(t, Z["saridan"] - 0.1, Z["saridan"] + 0.2), 76, (255, 214, 72), F_XB)
    label(img, "TURUNCU", 540, 480, k * fade(t, Z["turuncu"] - 0.1, Z["turuncu"] + 0.2), 76, (255, 150, 60), F_XB)
    label(img, "KOYU YEŞİL", 540, 550, k * fade(t, Z["koyu"] - 0.1, Z["koyu"] + 0.2), 76, (150, 200, 120), F_XB)
    kutu_satir(img, t, Z["sicaklik"], Z["henuz"] - 0.3, [("SICAKLIK ARTTIKÇA", WHITE), ("RENK KOYULAŞIR", AMBER)], 80)
    kutu_satir(img, t, Z["henuz"] - 0.2, Z["once"] - 0.1, [("HENÜZ", WHITE), ("YAKIT DEĞİL", AMBER)], 96)
    kutu_satir(img, t, Z["once"], Z["yakit2"] - 0.1, [("ÖNCE", WHITE), ("DÖNÜŞTÜRME TESİSİ", CYAN)], 84)
    kutu_satir(img, t, Z["yakit2"], END0, [("YAKIT", WHITE), ("ANCAK SONRA", AMBER)], 96)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.4)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 430, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Conventional Uranium Mills;", "Glossary: Yellowcake"]
    for i, r in enumerate(rows):
        label(img, r, 540, 520 + i * 56, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 36,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 4 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [119.8, 122.1, 124.6, 127.6, 130.3, 114.3, 114.4, 115.0, 115.5, 117.2, 124.9, 142.4, 152.1, 154.4, 167.3, 161.9, 150.5, 132.0, 120.7, 113.7, 109.8, 102.8, 90.2, 90.1, 90.1, 90.1, 95.9, 109.3, 116.5, 124.1, 128.4, 127.4, 133.0, 132.0, 131.9, 150.4, 149.6, 147.2, 145.1, 140.1, 130.4, 114.4, 102.9, 96.6, 90.6, 79.5, 77.2, 75.3, 79.7, 74.2, 74.2, 78.5, 84.7, 96.5, 103.7, 111.1, 118.9, 124.3, 114.6, 114.7, 114.8, 115.0, 122.9, 140.1, 140.0, 136.8, 133.7, 120.4, 109.8, 101.1, 88.7, 77.8, 73.4, 71.8, 81.8, 85.4, 87.7, 93.4, 106.5, 113.4, 115.2, 123.9, 125.6, 125.3, 124.7, 124.2, 115.2, 104.7, 95.7, 88.9, 79.3, 69.6]


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    mr.rk.HEDEF = HEDEF
    return mr.rk.esitle(img, t)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "."), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", mr.rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_sari_pasta_3d", frame, NFRAMES, NAME)
