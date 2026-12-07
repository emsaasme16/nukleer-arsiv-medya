#!/usr/bin/env python3
"""Gercekci 3D Short: 14 tonluk uranyum silindiri patlar mi? (uranyum-silindiri-patlar-mi.mp4), 1080x1920, KALITE=2 (60 fps).
2026-12-07 yerel Shorts gorevi (Bolum 4: Madenden yakita, "Mit mi, gercek mi? Uranyum fabrikada patlayabilir mi?").

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/uranyum-silindiri-patlar-mi.words.json.
Kaynak (2026-12-07 acilip okundu): ABD NRC, "Uranium Conversion":
  "it is packaged in 55 gallon drums and sent to the uranium conversion plant"; "the yellow cake is processed and is then
  reacted with fluorine to create uranium hexafluoride (UF6)"; "The UF6 exits the process as a gas which is then cooled
  to a liquid and drained into 14-ton storage and transport cylinders. As the UF6 cools over the course of five days,
  it transitions from a liquid to a solid."; "the primary risks associated with conversion are more chemical than
  radiological"; "fluorine, hydrofluoric acid, and uranyl fluoride ... risks associated with inhalation if a release
  occurred"; "hydrogen gas (a gas that is flammable and could create an explosion hazard)"; "Nuclear criticality is not
  a hazard at these facilities because the nuclear material consists of natural uranium throughout the process.
  Therefore, criticality is not possible."
Gorsel: belirli bir tesis taklit edilmez (logo, marka yok); silindir sahasi, proses binalari, flor tepkime kulesi,
kondenser, dolum istasyonu (kesitli silindirde sivi -> kati), sizinti bulutu, hidrojen tup grubu, silindirli tir.
Silindir olculeri kaynakta yok (modeller/cevrim.py tipik ~1,2 m cap); ekranda kaynakta olmayan sayi yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_uranyum_silindiri_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_mikroreaktor_3d as mr
import render_sari_pasta_3d as sp
import santral
import cevrim as CV
if Q2:
    import cevre
from altyazi_kelime import Altyazi

NAME = "uranyum-silindiri-patlar-mi"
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


Z = dict(ama=zt("ama"), hikaye=zt("Hikaye"), variller=zt("Variller"), burada=zt("Burada"), uranyum=zt("uranyum"),
         madde=zt("madde"), sogutulup=zt("Soğutulup"), on4=zt("14", 2), bes=zt("Beş"), peki=zt("Peki"),
         nukleer=zt("Nükleer"), radyolojik=zt("radyolojik"), flor=zt("Flor", 2), solunursa=zt("solunursa"),
         hidrojen=zt("Hidrojen"), patlama=zt("Patlama"), ama2=zt("ama", 2), cunku=zt("Çünkü"), dogal=zt("doğal"),
         yani=zt("Yani"), atomda=zt("atomda"), kimyada=zt("kimyada"),
         devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

DEGISTIR = {("imkansız.",): "imkânsız.", ("Hikaye",): "Hikâye", ("heksaflorüre",): "hekzaflorüre",
            ("Kuruluna",): "Kurulu'na", ("asit",): "asit,", ("yanıcıdır.",): "yanıcıdır,", ("Patlama",): "patlama",
            ("yaratabilir",): "yaratabilir.", ("ama",): "Ama", ("uranyum", "süreç"): "uranyum, süreç",
            ("halindedir.",): "hâlindedir.", ("değil",): "değil,"}
VURGU = ["14", "imkânsız", "pastayla", "dönüştürme", "hekzaflorüre", "gaz", ("sıvılaştırılır", "14"), ("Beş", "katıya"),
         "tehlike", "kimyasal", "solunursa", ("yanıcıdır", "patlama"), "olmaz", "doğal", ("atomda", "kimyada"),
         "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, DEGISTIR, son=END0)

# ----------------------------------------------------------------- malzemeler (hepsi mat; parlama yok)
PAD = Mat(srgb((112, 110, 104)), 1.0, pat="beton", scale=0.3)
SILINDIR = CV.GRI_BOYA.but(col=srgb((178, 180, 178)), rough=0.62)
TANK_B = Mat(srgb((176, 180, 184)), 0.62, 0.25, pat="boya", scale=0.6)
CELIK_M = Mat(srgb((140, 144, 148)), 0.6, 0.5, pat="fircali", scale=1.2)       # puruzlu (spekuler dusuk)
KOYU_C = Mat(srgb((70, 72, 76)), 0.7, 0.4)
SARI_B = sp.SARI_B
H2_TUP = Mat(srgb((196, 198, 196)), 0.6, 0.15, pat="boya", scale=0.5)
H2_CER = Mat(srgb((60, 64, 70)), 0.7, 0.4, pat="boya", scale=0.5)
KONI = ("koni40", lambda: m_lathe([(1.0, 0.0), (0.0, 1.0)], 40))
UYARI = Mat(srgb((230, 150, 40)), 0.5, 0.0, emi=(2.2, 1.1, 0.15))              # kucuk uyari lambasi (tek bloom)
TULUM = (0.88, 0.89, 0.9)


# ----------------------------------------------------------------- modeller
def silindir_semer(S, x, z, y0=0.0, kesit=0.0, kati=1.0):
    """iki beton semer uzerinde yatay UF6 silindiri (eksen x)."""
    for sx in (-1, 1):
        S.add(BOX, TRS((x + sx * 1.15, y0 + 0.2, z), s=(0.5, 0.4, 1.4)), CV.BETON)
    CV.uf6_silindir(S, TRS((x, y0 + 0.36, z)), kesit=kesit, kati=kati, col=SILINDIR)


def h2_grubu(S, T):
    """hidrojen tup grubu: celik cerceve icinde 2 x 4 uzun yatay tup + toplama manifoldu (yazisiz)."""
    S.add(BOX, T @ TRS((0, 0.1, 0), s=(11.0, 0.2, 4.0)), PAD)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.add(BOX, T @ TRS((sx * 4.4, 1.5, sz * 1.5), s=(0.18, 3.0, 0.18)), H2_CER)
        S.add(BOX, T @ TRS((sx * 4.4, 2.95, 0), s=(0.18, 0.16, 3.2)), H2_CER)
    for j in range(2):
        for i in range(4):
            z = -1.2 + i * 0.8
            y = 0.85 + j * 1.0
            S.add(("h2tup", lambda: m_cyl(32)), T @ TRS((0, y, z), rz(math.pi / 2), (0.36, 9.6, 0.36)), H2_TUP)
            S.add(SPH, T @ TRS((4.8, y, z), s=(0.12, 0.36, 0.36)), H2_TUP)
            S.add(SPH, T @ TRS((-4.8, y, z), s=(0.12, 0.36, 0.36)), H2_TUP)
            S.add(CYL_LO, T @ align((4.9, y, z), (5.25, y, z), 0.05), CELIK_M)
    S.add(CYL_LO, T @ align((5.3, 0.6, -1.4), (5.3, 2.1, -1.4), 0.07), CELIK_M)          # manifold
    S.add(CYL_LO, T @ align((5.3, 0.6, -1.4), (5.3, 0.6, 1.4), 0.07), CELIK_M)
    S.add(BOX, T @ TRS((5.3, 1.2, 1.6), s=(0.3, 0.5, 0.3)), H2_CER)
    S.add(CYL_LO, T @ TRS((-5.6, 1.2, 0), s=(0.06, 2.4, 0.06)), SARI_B)                 # carpma direkleri
    for sz in (-2.3, 2.3):
        S.add(CYL_LO, T @ TRS((0, 0.6, sz), s=(0.1, 1.2, 0.1)), SARI_B)


def silindirli_tir(S, x, z, t):
    CV.romork(S, TRS((x, 0, z)), wheel=-x / 0.5)
    CV.uf6_silindir(S, TRS((x - 1.0, 1.35, z)), col=SILINDIR)
    for sx in (-1, 1):
        S.add(BOX, TRS((x - 1.0 + sx * 1.1, 1.5, z), s=(0.4, 0.3, 1.5)), KOYU_C)


# ----------------------------------------------------------------- dis sahne: donusturme tesisi + silindir sahasi
SIRA_Z = (22.0, 27.0, 32.0)
SIRA_X = tuple(-24.0 + 5.0 * k for k in range(9))
H2_C = (56.0, 0.0, 27.0)


def saha_sahne(t, cam, tir_x=None):
    S = Sahne()
    sp.ortam(S)
    CVA = Q2 and cevre.ACIK
    if not CVA:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), mr.CIM_MAT)
    S.add(BOX, TRS((10, 0.06, 2), s=(170, 0.12, 100)), PAD)
    santral.building(S, TRS((-32, 0, -34)), 40, 18, 26, santral.PANEL, doors=1, windows=4)
    santral.building(S, TRS((26, 0, -38)), 30, 24, 22, santral.PANEL_BEJ, doors=1, windows=3)
    santral.building(S, TRS((-62, 0, 4)), 16, 9, 14, santral.PANEL_BEJ, doors=1, windows=2)
    for x in (-6.0, 4.0, 14.0):                                             # kule bicimli proses yapilari
        S.add(CYL, TRS((x, 13, -12), s=(2.4, 26, 2.4)), CV.BEYAZ_BOYA)
        S.add(CYL, TRS((x, 26.5, -12), s=(2.7, 1.0, 2.7)), CV.GRI_BOYA)
        for y in (8.0, 16.0, 24.0):
            S.add(CYL_LO, TRS((x, y, -12), s=(2.9, 0.12, 2.9)), SARI_B)      # platform bilezikleri
    S.add(CYL_LO, TRS((38, 22, -42), s=(1.2, 44, 1.2)), Mat(srgb((160, 160, 160)), 0.7, 0.3))  # baca
    for x in (44.0, 56.0):
        santral.tank(S, TRS((x, 0, -6)), 4.5, 9.0)
    CV.boru_koprusu(S, (-55, 0, 4), (66, 0, 4), n=4, h=7.0, r=0.3)
    CV.boru_koprusu(S, (4, 0, -30), (4, 0, 4), n=3, h=9.0, r=0.25)
    for z in SIRA_Z:                                                        # silindir sahasi
        for x in SIRA_X:
            silindir_semer(S, x, z)
    h2_grubu(S, TRS(H2_C))
    santral.fence(S, TRS((10, 0, 46)), 170)
    S.add(BOX, TRS((0, 0.05, 53), s=(3000, 0.1, 12)), mr.ASFALT)
    for k in range(-150, 150):
        S.add(BOX, TRS((k * 10.0, 0.11, 53), s=(4.0, 0.02, 0.18)), mr.SERIT)
    if tir_x is not None:
        silindirli_tir(S, tir_x, 51.0, t)
    for k, (x, z, a) in enumerate(((-28, 36, 1.0), (12, 18.5, -0.5), (50, 30, 2.2), (-8, 9, 0.4))):
        santral.human(S, TRS((x, 0.12, z), ry(a)), col=TULUM, walk=t * 2.0 * (k == 3))
    if CVA:
        bos = tuple((x, 53.0, 10.0) for x in range(-300, 301, 30))
        cevre.cevre_doldur(S, (10.0, 0.0, 0.0), 100.0, 61, "bina_gunduz", goz=cam.eye, t=t, bos=bos, gorus=())
    S.shadow_box = ((cam.tgt[0], 0, cam.tgt[2]), 170)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- ic sahne: proses salonu
DOLUM = (12.0, 4.0)          # dolum istasyonu (x, z)
FLANS = (2.0, 3.0, 9.0)      # sizinti yapan flans


def salon_sahne(t, cam, kati=None, dolum=0.0, sizinti=0.0, isci_x=4.5):
    S = Sahne()
    sp.ic_ortam(S, 0.95)
    sp.hol(S, 64, 36, 16)
    # flor tepkime kulesi (dikey reaktor) + platform + besleme hunisi (sari pasta)
    rx_, rz_ = -18.0, -8.0
    S.add(("reak", lambda: m_cyl(48)), TRS((rx_, 7.0, rz_), s=(1.8, 10.0, 1.8)), TANK_B)
    S.add(KONI, TRS((rx_, 2.0, rz_), rx(math.pi), (1.8, 1.4, 1.8)), TANK_B)
    S.add(SPH, TRS((rx_, 12.0, rz_), s=(1.8, 0.7, 1.8)), TANK_B)
    for a in range(4):
        S.add(BOX, TRS((rx_ + 1.5 * math.cos(a * 1.571 + 0.78), 1.3, rz_ + 1.5 * math.sin(a * 1.571 + 0.78)), s=(0.25, 2.6, 0.25)), KOYU_C)
    S.add(BOX, TRS((rx_, 8.0, rz_), s=(6.0, 0.2, 6.0)), CELIK_M)                       # platform
    for sz in (-3, 3):
        S.add(BOX, TRS((rx_, 9.0, rz_ + sz), s=(6.0, 0.08, 0.08)), SARI_B)
        S.add(BOX, TRS((rx_ + sz, 9.0, rz_), s=(0.08, 0.08, 6.0)), SARI_B)
    for k in range(-3, 4):
        for sz in (-3, 3):
            S.add(BOX, TRS((rx_ + k, 8.5, rz_ + sz), s=(0.06, 1.0, 0.06)), SARI_B)
    S.add(KONI, TRS((rx_ + 2.2, 10.9, rz_ + 1.2), rx(math.pi), (0.9, 1.0, 0.9)), CELIK_M)  # besleme hunisi
    S.add(("pasta_d", lambda: m_lathe([(1.0, 0.0), (0.6, 0.1), (0.0, 0.16)], 36)),
          TRS((rx_ + 2.2, 10.84, rz_ + 1.2), s=(0.82, 1.0, 0.82)), CV.SARI_PASTA)
    S.add(CYL_LO, align((rx_ + 2.2, 9.2, rz_ + 1.2), (rx_ + 1.2, 9.6, rz_ + 0.6), 0.15), CELIK_M)
    for k in range(3):                                                                  # yan flor tanklari
        S.add(("ftank", lambda: m_cyl(32)), TRS((rx_ - 7 + k * 2.4, 2.2, rz_ - 6), s=(0.9, 4.4, 0.9)), TANK_B)
        S.add(SPH, TRS((rx_ - 7 + k * 2.4, 4.4, rz_ - 6), s=(0.9, 0.35, 0.9)), TANK_B)
        S.add(BOX, TRS((rx_ - 7 + k * 2.4, 2.8, rz_ - 5.1), s=(0.9, 0.12, 0.02)), SARI_B)      # yazisiz uyari seridi
    # kondenser (yatay, kanatli) + borular
    cx, cy, cz = -4.0, 4.6, -10.0
    S.add(("kond", lambda: m_cyl(40)), TRS((cx, cy, cz), rz(math.pi / 2), (1.1, 8.0, 1.1)), TANK_B)
    for k in range(13):
        S.add(CYL_LO, TRS((cx - 3.6 + k * 0.6, cy, cz), rz(math.pi / 2), (1.2, 0.1, 1.2)), CELIK_M)
    for sx in (-3.0, 3.0):
        S.add(BOX, TRS((cx + sx, cy / 2 - 0.3, cz), s=(0.3, cy - 0.6, 1.6)), KOYU_C)
    S.add(CYL_LO, align((rx_, 12.6, rz_), (rx_, 13.4, rz_), 0.3), CELIK_M)
    S.add(CYL_LO, align((rx_, 13.4, rz_), (cx - 4.6, 13.4, cz), 0.3), CELIK_M)
    S.add(CYL_LO, align((cx - 4.6, 13.4, cz), (cx - 4.6, cy, cz), 0.3), CELIK_M)
    S.add(CYL_LO, align((cx + 4.2, cy, cz), (DOLUM[0], cy, cz), 0.2), CELIK_M)
    S.add(CYL_LO, align((DOLUM[0], cy, cz), (DOLUM[0], cy, DOLUM[1]), 0.2), CELIK_M)
    S.add(CYL_LO, align((DOLUM[0], cy, DOLUM[1]), (DOLUM[0] + 1.9, cy, DOLUM[1]), 0.12), CELIK_M)
    S.add(CYL_LO, align((DOLUM[0] + 1.9, cy, DOLUM[1]), (DOLUM[0] + 1.9, 2.1, DOLUM[1]), 0.08), CELIK_M)
    S.add(BOX, TRS((DOLUM[0] + 1.9, 3.0, DOLUM[1]), s=(0.26, 0.3, 0.26)), SARI_B)          # dolum vanasi
    CV.boru_koprusu(S, (-30, 0, 12), (30, 0, 12), n=4, h=9.0, r=0.22)
    # sizinti flansi: tavana giden hat uzerinde
    fx, fy, fz = FLANS
    S.add(CYL_LO, align((fx - 6, fy, fz), (fx + 6, fy, fz), 0.18), CELIK_M)
    S.add(CYL_LO, TRS((fx, fy, fz), rz(math.pi / 2), (0.34, 0.12, 0.34)), KOYU_C)
    for sx in (-6, 6):
        S.add(BOX, TRS((fx + sx, fy / 2, fz), s=(0.2, fy, 0.2)), KOYU_C)
    S.add(BOX, TRS((fx + 2.5, fy + 0.45, fz), s=(0.3, 0.5, 0.3)), SARI_B)                  # vana
    # dolum istasyonu: tarti platformu + silindir
    S.add(BOX, TRS((DOLUM[0], 0.15, DOLUM[1]), s=(5.4, 0.3, 2.2)), KOYU_C)
    x0, z0 = DOLUM
    for sx in (-1, 1):
        S.add(BOX, TRS((x0 + sx * 1.15, 0.5, z0), s=(0.5, 0.4, 1.4)), CV.BETON)
    CV.uf6_silindir(S, TRS((x0, 0.66, z0)), kesit=1.0 if kati is not None else 0.0, kati=1.0 if kati is None else kati,
                    col=SILINDIR)
    if dolum > 0:
        for i in range(14):
            ph = (t * 0.8 + i / 14) % 1.0
            S.particle((x0 + 1.9 - 0.02 * math.sin(i), 2.0 - ph * 0.5, z0), 0.05, (0.75, 0.82, 0.9, 0.45 * dolum), add=True)
    for k in range(3):                                                                  # soguma sirasi (duvar onu)
        silindir_semer(S, -6.0 + k * 5.0, 13.5 + 2.6)
    # isciler (beyaz tulum)
    santral.human(S, TRS((x0 - 3.0, 0.0, z0 + 2.2), ry(-0.6)), col=TULUM)
    santral.human(S, TRS((rx_ + 4.0, 0.0, rz_ + 4.0), ry(2.2)), col=TULUM)
    santral.human(S, TRS((isci_x, 0.0, fz + 2.5), ry(-2.6 + 0.6 * sizinti)), col=TULUM, walk=t * 2.2 * (sizinti > 0))
    if sizinti > 0:                                                                     # sizinti: soluk, buyuyen bulut
        rng = np.random.default_rng(9)
        for k in range(46):
            ph = (k / 46 + t * 0.35) % 1.0
            d = rng.normal(size=3)
            d[1] = abs(d[1]) * 0.6 + 0.2
            p = np.array([fx, fy, fz]) + d * (0.3 + 2.6 * ph) * min(1.0, sizinti)
            S.particle(tuple(p), 0.5 + 1.8 * ph, (0.86, 0.88, 0.78, 0.24 * (1 - ph) * min(1.0, sizinti)), kind=1,
                       seed=k * 0.7, rot=k)
        S.add(SPH, TRS((fx - 4.0, 6.0, fz - 0.4), s=0.16), UYARI)                       # donen uyari lambasi
        S.lights.append(((fx - 4.0, 6.0, fz), 6, (1.0, 0.6, 0.15), 0.6 + 0.4 * math.sin(t * 8.0)))
    S.lights.append(((x0, 6.0, z0 + 1.0), 12, (1.0, 0.98, 0.94), 0.9))
    S.shadow_box = ((0, 0, 0), 40)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- atom olcegi: UF6 molekulu / gaz
def molekul_sahne(t, cam, gaz=0.0):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.03, 0.055, 0.13)                                  # lacivert zemin (parlaklik sicramasi az)
    S.sky_zen, S.sky_hor = (0.08, 0.13, 0.28), (0.12, 0.18, 0.34)
    R = ry(t * 0.35) @ rx(0.5 + 0.1 * math.sin(t * 0.3))
    if gaz < 1.0:
        CV.uf6_molekul(S, (0, 0, 0), s=1.0, R=R)
    rng = np.random.default_rng(5)
    n = 10 + int(26 * gaz)
    for i in range(n):
        c0 = rng.uniform([-14, -16, -22], [14, 16, -4])
        v = rng.normal(size=3) * (0.3 + 3.2 * gaz)
        c = c0 + v * t
        c = (c - np.array([-14, -16, -22])) % np.array([28, 32, 18]) + np.array([-14, -16, -22])
        CV.uf6_molekul(S, tuple(c), s=0.55 + 0.15 * gaz, R=ry(t * (0.5 + gaz) + i) @ rx(i), alpha=1.0)
    atom.dust(S, t, n=100, R=30, a=0.12)
    return ciz(S, cam, t), R


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
cam_at = mr.cam_at


def sh_a1(u, t):        # acilis: tek silindir, sahada
    return saha_sahne(t, cam_at((5.0 - 0.6 * u, 2.6, 43.0 - 0.6 * u), (-4.0, 0.9, 32.0), 42))


def sh_a1b(u, t):       # geri cekilip yukselen: silindir siralari
    return saha_sahne(t, cam_at((16.0 + 2 * u, 6.0 + 1.6 * u, 50.0 + u), (-2.0, 0.8, 26.0), 44))


def sh_a2(u, t):        # ama zincirleme tepkime imkansiz: sira boyunca yan kayma
    return saha_sahne(t, cam_at((-22.0 + 2.2 * u, 2.2, 40.0), (-14.0 + 2.2 * u, 0.8, 29.0), 44))


def sh_s1(u, t):        # sari pasta: tepsi yakin
    return sp.kurutma_sahne(t, cam_at((16.0 - 0.6 * u, 3.8, 7.5), (8.5, 0.8, -0.5), 44), dolu=0.9)


def sh_s2(u, t):        # variller tirla donusturme tesisine
    x = sp.tx(u + 2.0)
    return sp.donusum_sahne(t, cam_at((x - 70 + 6 * u, 46 + 2 * u, 90), (x + 40, 4, -40), 48), x)


def sh_r1(u, t):        # flor tepkime kulesi
    return salon_sahne(t, cam_at((-5.0 - 0.8 * u, 6.0 + 0.4 * u, 13.0), (-17.0, 6.2, -8.0), 44))


def sh_m1(u, t):        # UF6 molekulu
    img, R = molekul_sahne(t, cam_at((0.0, 1.5, 15.0 - 1.2 * u), (0, -0.6, 0), 40))
    return img


def sh_g1(u, t):        # gaz olarak cikar: molekuller serbestce ucusur
    img, R = molekul_sahne(t, cam_at((0.0, 0.0, 20.0 - 1.0 * u), (0, 0, -10), 44), gaz=1.0)
    return img


def sh_g2(u, t):        # kondenser: sogutulur, sivilastirilir
    return salon_sahne(t, cam_at((8.0 + 1.0 * u, 7.2, 8.0), (-4.0, 4.2, -10.0), 44))


def sh_d1(u, t):        # dolum: 14 tonluk silindire
    return salon_sahne(t, cam_at((21.0 - 1.0 * u, 3.6, 14.0), (12.5, 1.4, 4.0), 44), dolum=1.0)


def gun_k(t):
    return sm(clamp01((t - Z["bes"] - 0.2) / 2.6))


def sh_d2(u, t):        # kesit: sivi -> kati (5 gun)
    return salon_sahne(t, cam_at((17.5 + 0.4 * u, 2.6, 12.4), (12.0, 1.2, 4.0), 46), kati=gun_k(t))


def sh_k1(u, t):        # peki tehlike nerede: tesis havadan
    a = 0.95 + 0.04 * u
    return saha_sahne(t, cam_at((10 + math.cos(a) * 150, 72 - 3 * u, 4 + math.sin(a) * 150), (8, 4, 4), 46))


def sh_k2(u, t):        # NRC: risk kimyasal (tepkime kulesi + flor tanklari, isci)
    return salon_sahne(t, cam_at((-3.0, 3.4, 12.0 - 0.8 * u), (-17.0, 3.2, -10.0), 44))


def sh_k3(u, t):        # radyolojikten cok kimyasal: yukaridan salon
    return salon_sahne(t, cam_at((-30.0 + 2 * u, 11.0, 8.0), (-12.0, 3.0, -6.0), 46))


def sh_l1(u, t):        # flor, hidroflorik asit: flanstan sizinti
    return salon_sahne(t, cam_at((7.0 - 0.4 * u, 3.8, 15.0), (2.0, 3.0, 9.0), 42), sizinti=0.4 + 0.6 * u)


def sh_l2(u, t):        # solunursa zararli: isci geri cekilir
    return salon_sahne(t, cam_at((12.0, 4.6, 16.5), (3.0, 2.4, 8.5), 46), sizinti=1.0, isci_x=4.5 + 2.2 * u)


def sh_h1(u, t):        # hidrojen tup grubu
    c = H2_C
    return saha_sahne(t, cam_at((c[0] + 19 - 1.0 * u, 6.0, c[2] + 21), (c[0], 1.6, c[2]), 44))


def sh_h2(u, t):        # patlama tehlikesi: tupler yakin (yan)
    c = H2_C
    return saha_sahne(t, cam_at((c[0] - 15.0 + 0.8 * u, 4.0, c[2] + 11.0), (c[0] + 1, 1.5, c[2]), 42))


def sh_z1(u, t):        # ama zincirleme tepkime olmaz: siralar yukaridan
    return saha_sahne(t, cam_at((-30.0 + 4 * u, 15.0, 46.0), (0.0, 0.8, 26.0), 44))


def tir_x(t):
    return -20.0 + 3.5 * (t - Z["cunku"])


def sh_z2(u, t):        # dogal uranyum: silindirli tir zenginlestirme tesisine
    x = tir_x(t)
    return saha_sahne(t, cam_at((x + 19.0, 6.0, 68.0), (x, 1.8, 51.0), 44), tir_x=x)


def sh_y1(u, t):        # tehlike atomda degil, kimyada: genis, yukselen kamera
    x = tir_x(t)
    return saha_sahne(t, cam_at((-58 + 5 * u, 22 + 8 * u, 96), (6, 5, 12), 46), tir_x=x)


SHOTS = [(-1.0, sh_a1), (2.6, sh_a1b), (Z["ama"] - 0.1, sh_a2), (Z["hikaye"] - 0.1, sh_s1), (Z["variller"] - 0.1, sh_s2),
         (Z["burada"] - 0.1, sh_r1), (Z["uranyum"] - 0.2, sh_m1), (Z["madde"] - 0.1, sh_g1),
         (Z["sogutulup"] - 0.1, sh_g2), (Z["on4"] - 0.1, sh_d1), (Z["bes"] - 0.1, sh_d2), (Z["peki"] - 0.1, sh_k1),
         (Z["nukleer"] - 0.1, sh_k2), (Z["radyolojik"] - 0.1, sh_k3), (Z["flor"] - 0.1, sh_l1),
         (Z["solunursa"] - 0.1, sh_l2), (Z["hidrojen"] - 0.1, sh_h1), (Z["patlama"] - 0.1, sh_h2),
         (Z["ama2"] - 0.1, sh_z1), (Z["cunku"] - 0.1, sh_z2), (Z["yani"] - 0.1, sh_y1)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
koyu_kutu = sp.koyu_kutu
kutu_satir = sp.kutu_satir


def yazilar(img, t):
    a = (1.0 - fade(t, Z["hikaye"] - 0.3, Z["hikaye"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 720, a)
    lines(img, [("14 TONLUK SİLİNDİR", AMBER)], 400, a * (1.0 - fade(t, Z["ama"] - 0.25, Z["ama"])), 92)
    lines(img, [("İÇİ URANYUM DOLU", WHITE)], 520, a * (1.0 - fade(t, Z["ama"] - 0.25, Z["ama"])), 80)
    k = a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2)
    lines(img, [("AMA", WHITE), ("ZİNCİRLEME TEPKİME", CYAN), ("İMKÂNSIZ", AMBER)], 400, k, 82)
    kutu_satir(img, t, Z["hikaye"] + 0.05, Z["variller"] - 0.1, [("HİKÂYE", WHITE), ("SARI PASTAYLA BAŞLAR", AMBER)], 80)
    kutu_satir(img, t, Z["variller"], Z["burada"] - 0.1, [("VARİLLERLE", WHITE), ("DÖNÜŞTÜRME TESİSİNE", AMBER)], 80)
    kutu_satir(img, t, Z["burada"], Z["uranyum"] - 0.3, [("SARI PASTA", AMBER), ("+ FLOR", CYAN)], 96)
    k = win(t, Z["uranyum"] - 0.2, Z["madde"] - 0.1, 0.25)
    koyu_kutu(img, 140, 350, 940, 600, k)
    label(img, "UF6", 540, 430, k, 128, AMBER, F_XB)
    label(img, "URANYUM HEKZAFLORÜR", 540, 540, k, 60, WHITE, F_B)
    kutu_satir(img, t, Z["madde"], Z["sogutulup"] - 0.1, [("GAZ OLARAK", WHITE), ("ÇIKAR", CYAN)], 96)
    kutu_satir(img, t, Z["sogutulup"], Z["on4"] - 0.1, [("SOĞUTULUR", WHITE), ("SIVILAŞTIRILIR", CYAN)], 92)
    kutu_satir(img, t, Z["on4"], Z["bes"] - 0.1, [("14 TONLUK", AMBER), ("SİLİNDİRLERE", WHITE)], 96)
    k = win(t, Z["bes"], Z["peki"] - 0.1, 0.25)
    koyu_kutu(img, 120, 330, 960, 700, k)
    lines(img, [("5 GÜNDE", AMBER), ("SIVIDAN KATIYA", WHITE)], 400, k, 90)
    gun = min(5, int(gun_k(t) * 5.0) + 1)
    label(img, "%d. GÜN" % gun, 540, 640, k, 64, CYAN, F_XB)
    kutu_satir(img, t, Z["peki"], Z["nukleer"] - 0.1, [("PEKİ", WHITE), ("TEHLİKE NEREDE?", AMBER)], 96)
    kutu_satir(img, t, Z["nukleer"], Z["radyolojik"] - 0.1, [("NRC'YE GÖRE", WHITE), ("BAŞLICA RİSK", AMBER)], 92)
    kutu_satir(img, t, Z["radyolojik"], Z["flor"] - 0.1, [("RADYOLOJİKTEN ÇOK", WHITE), ("KİMYASAL", AMBER)], 88)
    kutu_satir(img, t, Z["flor"], Z["solunursa"] - 0.1, [("FLOR", CYAN), ("HİDROFLORİK ASİT", CYAN)], 88)
    kutu_satir(img, t, Z["solunursa"], Z["hidrojen"] - 0.1, [("SIZINTIDA", WHITE), ("SOLUNURSA ZARARLI", AMBER)], 80)
    kutu_satir(img, t, Z["hidrojen"], Z["patlama"] - 0.1, [("HİDROJEN GAZI", WHITE), ("YANICI", AMBER)], 96)
    kutu_satir(img, t, Z["patlama"], Z["ama2"] - 0.1, [("PATLAMA", AMBER), ("TEHLİKESİ", WHITE)], 100)
    kutu_satir(img, t, Z["ama2"], Z["cunku"] - 0.1, [("AMA", WHITE), ("ZİNCİRLEME TEPKİME", CYAN), ("YOK", AMBER)], 82)
    kutu_satir(img, t, Z["cunku"], Z["yani"] - 0.1, [("SÜREÇ BOYUNCA", WHITE), ("DOĞAL URANYUM", AMBER)], 86)
    k = win(t, Z["yani"], END0, 0.25)
    koyu_kutu(img, 100, 330, 980, 640, k)
    lines(img, [("TEHLİKE", WHITE), ("ATOMDA DEĞİL", CYAN)], 400, k * fade(t, Z["yani"], Z["yani"] + 0.3), 90)
    label(img, "KİMYADA", 540, 590, k * fade(t, Z["kimyada"] - 0.1, Z["kimyada"] + 0.2), 104, AMBER, F_XB)


def molekul_etiket(img, t):
    k = win(t, Z["uranyum"] + 0.3, Z["madde"] - 0.2, 0.25)
    if k <= 0:
        return
    cam = cam_at((0.0, 1.5, 15.0 - 1.2 * clamp01((t - Z["uranyum"] + 0.2) / 2.2)), (0, -0.6, 0), 40)
    x, y = proj(cam, (0, 0, 0))
    label(img, "uranyum", int(x), int(y) + 140, k, 44, WHITE, F_B)
    R = ry(t * 0.35) @ rx(0.5 + 0.1 * math.sin(t * 0.3))
    q = R @ np.array([0, -1.9, 0])
    x, y = proj(cam, tuple(q))
    label(img, "flor", int(x), int(y) + 90, k, 44, (200, 230, 110), F_B)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.4)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 430, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Uranium Conversion"]
    for i, r in enumerate(rows):
        label(img, r, 540, 520 + i * 56, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 36,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 4 yayinlandi (yayin-kaydi.md: '## Bölüm 4 uzun video (2026-12-07)')
    label(img, "DEVAMI KANALDA · BÖLÜM 4", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 960)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [143.1, 143.0, 143.0, 143.0, 142.9, 142.5, 141.8, 141.5, 141.5, 142.9, 142.1, 133.3, 126.1, 118.1, 110.3, 96.7, 96.2, 96.2, 96.2, 109.7, 119.6, 125.0, 116.8, 109.2, 95.7, 94.7, 94.7, 95.5, 93.3, 81.8, 81.0, 82.3, 84.1, 85.5, 75.0, 74.3, 75.0, 79.1, 88.5, 100.9, 104.7, 104.2, 93.5, 97.9, 98.6, 99.6, 100.4, 104.0, 103.5, 102.9, 102.1, 102.3, 109.1, 124.3, 132.7, 130.1, 114.3, 100.3, 96.1, 95.5, 93.8, 92.5, 97.4, 97.1, 96.5, 95.7, 104.7, 119.4, 123.5, 123.3, 120.5, 105.7, 108.0, 116.5, 132.8, 141.6, 150.4, 147.2, 139.5, 139.8, 140.0, 136.6, 136.6, 137.8, 135.9, 119.2, 117.1, 117.0, 116.8, 116.8, 117.0, 132.3, 132.1, 131.6, 131.3, 132.8, 134.4, 133.3, 122.1, 111.6, 102.8, 93.6, 83.3, 73.3]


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
    molekul_etiket(img, t)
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
        cli("render_uranyum_silindiri_3d", frame, NFRAMES, NAME)
