#!/usr/bin/env python3
"""Gercekci 3D Short: 60 saniyede: Reaktordeki zehir ne? Notron zehirleri (reaktordeki-zehir-ne.mp4),
1080x1920, KALITE=2 (60 fps). 2026-11-30 gunluk Shorts gorevi (Bolum 3).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=4.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktordeki-zehir-ne.words.json (kapanis kelimeleri eklenen kaydin zamanlarina kaydirildi).
Kaynaklar:
- ABD NRC, Reactor Concepts Manual, bolum 2: "The materials that absorbed neutrons and do not fission are called 'neutron
  poisons.'" / "Neutron Poisons: Control Rods, Soluble Boron, Fission Products, Uranium-238, Structural Components" /
  "Any material that absorbs neutrons and does not fission is a 'poison' to the fission process. The reactor vessel,
  structural components, and the reactor coolant all absorb neutrons. Several fission products ... absorb neutrons (for
  example, xenon-135 and samarium-149). Uranium-238 will sometimes fission after absorbing a fast neutron. When it does
  not, it acts as a neutron poison. These neutron poisons are uncontrollable by the operator." / "Reactor operators can
  manipulate the total amount of poisons in the reactor by adjusting the position of the control rods. Also, in a
  pressurized water reactor, the operator can adjust the amount of boron that is dissolved in the reactor coolant." /
  "enough neutrons must be produced to overcome the losses and to maintain the 'critical' balance".
- ABD NRC, Glossary "Poison, neutron": "a substance (other than fissionable material) that has a large capacity for
  absorbing neutrons in the vicinity of the reactor core."
Gorsel: su alti demet + kontrol cubugu kumesi (render_kontrol_cubugu_3d.py), atom olceginde notron yutan cekirdekler
(B-10, U-238, Xe-135, Sm-149), su molekulleri arasinda cozunmus bor (render_isinan_su_3d.py), dengede zincir.
Kullanim: WORK=/tmp/rz KALITE=2 FPS=60 python3 render_zehir_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_isinan_su_3d as isu
from altyazi_kelime import Altyazi

NAME = "reaktordeki-zehir-ne"
TOTAL = float(os.environ.get("TOTAL_SN", "52.9"))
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


Z = dict(ama=zt("Ama"), abd=zt("ABD"), notron=zt("nötron"), kontrol=zt("Kontrol"), basincli=zt("Basınçlı"),
         bor=zt("bor"), operator=zt("Operatör", 2), borun=zt("borun"), ama2=zt("Ama", 3), uranyum=zt("Uranyum-238"),
         bazen=zt("bazen"), bolunmediginde=zt("Bölünmediğinde"), bolunmeden=zt("Bölünmeden"), ksenon=zt("Ksenon-135"),
         samaryum=zt("Samaryum-149"), reaktor=zt("Reaktör"), su=zt("su", 2), yani=zt("Yani"), dengede=zt("dengede"),
         devami=zt("Devamı"), takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["zehir", "nötronlar", "zehirdir", "kontrol", "bor", "toplam", "edemez", "bölünür", "zehir", "yutar", "su",
         "dengede", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Uranyum-238",): "U-238", ("Ksenon-135",): "ksenon-135",
                               ("Samaryum-149",): "samaryum-149"}, son=END0)

# ----------------------------------------------------------------- atom olcegi: notron yutan cekirdek
_CK = {}


def cekirdek(ad):
    if ad not in _CK:
        if ad == "B10":
            _CK[ad] = kc.b10()
        elif ad == "XE135":
            _CK[ad] = atom.Cekirdek(54, 81, 17)
        elif ad == "SM149":
            _CK[ad] = atom.Cekirdek(62, 87, 19)
        else:
            _CK[ad] = atom.get(ad)
    return _CK[ad]


def yutan_sahne(t, u, cam, ad="U238", t_hit=1.0, yon=(1.0, 0.15, 0.2), olcek=None, cevre=("U235",), n_cevre=4):
    """ortada notron yutan cekirdek (ad); soldan gelen notron t_hit'te carpar, icine gomulur, kisa yesil parilti.
    Cevrede birkac baska cekirdek."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.6
    S.bloom_th = 1.2
    C = cekirdek(ad)
    sc = olcek if olcek is not None else (rk.NS if C.A > 60 else 1.0)
    pos_c = [(-75, 45, -70), (80, -55, -95), (-50, -85, -140), (95, 70, -60), (30, 110, -120), (-90, -20, -40)]
    for k, p in enumerate(pos_c[:n_cevre]):
        P = cekirdek(cevre[k % len(cevre)])
        atom.draw(S, P.P, P.isp, p, rk.NS if P.A > 60 else 1.0, R=ry(0.3 * t + k))
    hit = u >= t_hit
    gl = 0.0
    if hit:
        v = u - t_hit
        gl = 0.25 * math.exp(-v * 3.0)
        if v < 0.4:
            S.particle((0, 0, 0), (4 + 14 * v) * (2.2 if C.A > 60 else 1.0), (0.6, 1.0, 0.8, 0.25 * (1 - v / 0.4)), add=True)
    atom.draw(S, C.P, C.isp, (0, 0, 0), sc, R=ry(0.25 * t), glow=gl)
    rr = 2.6 if C.A < 30 else 6.0
    d = np.array(norm(yon))
    if not hit:
        f = clamp01(u / t_hit)
        pos = -d * (70 * (1 - f)) - d * rr
        tr = [-d * (70 * (1 - max(0.0, f - 0.025 * i))) - d * rr for i in range(1, 10)]
        atom.neutron(S, pos, 0.9, glow=1.5, trail=tr)
    else:
        atom.neutron(S, tuple(ry(0.25 * t) @ (-d * (rr - 0.2))), 0.95, glow=0.4 + gl)
    atom.dust(S, t, n=90, R=70, a=0.1)
    return ciz(S, cam, t)


BOR_MAT = Mat(srgb((120, 205, 150)), 0.3, 0.0, emi=(0.04, 0.12, 0.07))
BOR_POS = [(-6, 9, -2), (5, -4, 1), (-3, -12, -3), (7, 13, -4), (-8, -2, 2), (2, 4, -6), (6, -13, 0)]


def bor_su_sahne(t, u, cam, n_bor=7):
    """su molekulleri arasinda cozunmus bor (yesil atomlar) notronlari yakalar: arada bir notron bir bora carpar
    ve kaybolur (yesil parilti)."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.6
    S.bloom_th = 1.2
    isu.molekuller(S, t, 0.0)
    for k, p in enumerate(BOR_POS[:n_bor]):
        S.add(SPH, TRS(p, s=1.15), BOR_MAT)
    for j in range(4):                          # bora dogru giden ve yutulan notronlar (dongulu)
        per = 1.6
        ph = ((u + j * 0.45) % per) / per
        b = np.array(BOR_POS[(j * 2 + int((u + j * 0.45) // per)) % n_bor], float)
        st = b + np.array(norm((math.sin(j * 1.9), 1.0, math.cos(j * 2.7)))) * 22
        if ph < 0.7:
            f = ph / 0.7
            pos = st + (b - st) * f
            tr = [st + (b - st) * max(0.0, f - 0.04 * i) for i in range(1, 10)]
            atom.neutron(S, tuple(pos), 0.45, glow=1.3, trail=tr)
        else:
            v = (ph - 0.7) / 0.3
            S.particle(tuple(b), 1.5 + 3 * v, (0.55, 1.0, 0.7, 0.45 * (1 - v)), add=True)
    atom.dust(S, t, n=110, R=40, a=0.12)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: su alti demet, kontrol cubugu kumesi
    return kc.cubuk_sahne(t, kc.ccam(u, (0.7, 4.75, 0.95), (0.6, 4.55, 0.82), (0, 4.0, 0), (0, 3.92, 0), 46, ap=0.2), 0.35,
                          komsu_ins=0.3)


def sh_a1b(u, t):       # acilis 2. aci: kume ustu, yan
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.55, 4.35, 0.7), (-0.5, 4.3, 0.66), (0, 3.95, 0), (0, 3.92, 0), 44), 0.3,
                          komsu_ins=0.3)


def sh_a2(u, t):        # "notronlar icin": bor notronu yutar
    return yutan_sahne(t, t - (Z["ama"] - 0.3), kc.gcam(u, 36, 30, -0.4, 0.3, 0.15), ad="B10", t_hit=1.3)


T_N = Z["notron"] - 0.4


def sh_n1(u, t):        # NRC tanimi: yutar ama bolunmez (U-238 yakin)
    return yutan_sahne(t, t - T_N, kc.gcam(u, 70, 60, 0.6, 0.25, 0.1), ad="U238", t_hit=1.3, yon=(0.9, -0.3, -0.2))


def sh_n1b(u, t):       # ikinci aci: baska bir notron yutulur
    return yutan_sahne(t, t - (Z["notron"] - 0.3), kc.gcam(u, 58, 50, -0.9, 0.2, 0.15), ad="U238", t_hit=1.1,
                       yon=(-0.7, 0.4, 0.5), cevre=("U235", "U238"))


def sh_n2(u, t):        # zincire zehir: zincir sonuyor
    return rk.zincir_sahne(t, t - (Z["notron"] + 1.6), "alt", lambda ev, uu: rk.zcam(ev, uu, 120, 0.3 + 0.05 * u, 0.15))


def sh_k1(u, t):        # kontrol cubuklari
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.62, 4.5, 0.78), (-0.56, 4.4, 0.72), (0, 3.95, 0), (0, 3.9, 0), 46), 0.4,
                          komsu_ins=0.25)


def sh_b1(u, t):        # PWR: dis plan
    return sk.dis_sahne(t, sk.orbit(u, -0.4, 0.06, 270, 255, 60, 66, (0, 40, 0), 36), poz=0.85)


def sh_b2(u, t):        # cozunmus bor
    return bor_su_sahne(t, u, isu.scam(u, 34, 31, 0.2, 0.2, 0.08, 46))


def sh_o1(u, t):        # operator cubuklari oynatir
    ins = 0.25 + 0.3 * sm(u / 1.8)
    return kc.cubuk_sahne(t, kc.ccam(u, (0.75, 4.2, 0.55), (0.7, 4.25, 0.5), (0, 3.95, 0), (0, 4.0, 0), 44), ins)


def sh_o2(u, t):        # ve bor miktarini ayarlar
    return bor_su_sahne(t, u, isu.scam(u, 30, 34, -0.9, 0.2, 0.12, 46), n_bor=4 + int(3 * sm(u / 1.5)))


def sh_c1(u, t):        # kontrol edilemeyen zehirler
    return rk.zincir_sahne(t, t - (Z["ama2"] - 0.5), "denge", lambda ev, uu: rk.zcam(ev, uu, 140, -0.5 + 0.05 * u, 0.2, 48))


T_U8 = Z["uranyum"] - 0.3


def sh_u1(u, t):        # U-238 hizli notronu yutar, bazen bolunur
    return yutan_sahne(t, t - T_U8, kc.gcam(u, 72, 62, -0.5, 0.25, 0.1), ad="U238", t_hit=1.5, yon=(1.0, 0.2, -0.3))


def sh_u2(u, t):        # bazen bolunur: zincirde bir fisyon
    return rk.zincir_sahne(t, t - (Z["bazen"] - 0.6), "denge", lambda ev, uu: rk.zcam(ev, uu, 85, 0.6 + 0.05 * u, 0.1))


def sh_u3(u, t):        # bolunmediginde zehir: yutar
    return yutan_sahne(t, t - (Z["bolunmediginde"] - 0.6), kc.gcam(u, 66, 58, 1.0, 0.2, 0.15), ad="U238", t_hit=0.9,
                       yon=(-0.8, 0.3, 0.4))


def sh_x1(u, t):        # ksenon-135
    return yutan_sahne(t, t - (Z["ksenon"] - 0.4), kc.gcam(u, 62, 54, 0.3, 0.25, 0.1), ad="XE135", t_hit=1.0,
                       cevre=("RB93", "CS140"))


def sh_x2(u, t):        # samaryum-149
    return yutan_sahne(t, t - (Z["samaryum"] - 0.4), kc.gcam(u, 64, 56, -0.8, 0.25, 0.12), ad="SM149", t_hit=1.1,
                       yon=(0.7, -0.4, 0.5), cevre=("CS140", "RB93"))


def sh_r1(u, t):        # reaktor kabi ve su: su alti, cubuklar
    return kc.cubuk_sahne(t, kc.ccam(u, (0.9, 3.5, 0.4), (0.85, 3.6, 0.38), (0, 3.85, 0), (0, 3.86, 0), 40), 0.5,
                          komsu_ins=0.5, notron=0.6)


def sh_r2(u, t):        # su bile yutar: molekuller
    return isu.su_sahne(t, u, isu.scam(u, 34, 31, 0.6, 0.2, 0.08, 46), heat=0.0, mod="akis", n_akis=6)


T_D = Z["yani"] - 0.6


def sh_d1(u, t):        # dengede: zincir dengede
    return rk.zincir_sahne(t, t - T_D, "denge", lambda ev, uu: rk.zcam(ev, uu, 100, -0.3 + 0.05 * u, 0.15, 46))


def sh_d2(u, t):
    return rk.zincir_sahne(t, t - T_D, "denge", lambda ev, uu: rk.zcam(ev, uu, 150, 0.8 + 0.05 * u, 0.25, 50))


def sh_son1(u, t):
    return bor_su_sahne(t, u, isu.scam(u, 40, 36, 0.2, 0.2, 0.1, 46))


def sh_son2(u, t):
    return yutan_sahne(t, t - END0 - 2.0, kc.gcam(u, 46, 40, -1.0, 0.2, 0.1), ad="B10", t_hit=1.0, yon=(-0.6, -0.2, 0.7))


SHOTS = [(-1.0, sh_a1), (2.6, sh_a1b), (Z["ama"] - 0.1, sh_a2), (Z["abd"] - 0.1, sh_n1), (Z["notron"] - 0.2, sh_n1b), (Z["notron"] + 2.3, sh_n2),
         (Z["kontrol"] - 0.1, sh_k1), (Z["basincli"] - 0.1, sh_b1), (Z["bor"] - 0.9, sh_b2), (Z["operator"] - 0.1, sh_o1),
         (Z["borun"] - 0.2, sh_o2), (Z["ama2"] - 0.1, sh_c1), (Z["uranyum"] - 0.1, sh_u1), (Z["bazen"] - 0.2, sh_u2),
         (Z["bolunmediginde"] - 0.1, sh_u3), (Z["bolunmeden"] - 0.1, sh_x1), (Z["samaryum"] - 0.15, sh_x2),
         (Z["reaktor"] - 0.1, sh_r1), (Z["su"] - 0.3, sh_r2), (Z["yani"] - 0.1, sh_d1), (Z["dengede"] - 1.0, sh_d2),
         (END0, sh_son1), (END0 + 2.0, sh_son2)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
win2 = kc.win2


def yazilar(img, t):
    a = 1.0 - fade(t, Z["ama"] - 0.3, Z["ama"])
    lines(img, [("REAKTÖRÜN İÇİNDE", WHITE), ("ZEHİR VAR", AMBER)], 420, a, 100)
    lines(img, [("İNSANLARA DEĞİL", WHITE), ("NÖTRONLARA", CYAN)], 430, win(t, Z["ama"] + 0.1, Z["abd"] - 0.1, 0.25), 90)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["abd"], Z["kontrol"] - 0.1, 0.3, 0.3), 50)
    cardl(img, ["Nötron yutan ama", "bölünmeyen madde = zehir"], 540, 560, win2(t, Z["notron"] - 0.1, Z["kontrol"] - 0.1, 0.3, 0.3), 56, amber=True)
    label(img, "KONTROL EDİLEBİLEN ZEHİRLER", 540, 380, win(t, Z["kontrol"], Z["ama2"] - 0.1, 0.25), 52, CYAN, F_XB)
    cardl(img, ["1 · Kontrol çubukları"], 540, 500, win2(t, Z["kontrol"] + 0.1, Z["ama2"] - 0.1, 0.3, 0.3), 58)
    cardl(img, ["2 · Suda çözünmüş bor"], 540, 620, win2(t, Z["bor"] - 0.3, Z["ama2"] - 0.1, 0.3, 0.3), 58, amber=True)
    label(img, "KONTROL EDİLEMEYENLER", 540, 380, win(t, Z["ama2"] + 0.1, END0 - 4.6, 0.25), 56, AMBER, F_XB)
    cardl(img, ["U-238 (bölünmediğinde)"], 540, 500, win2(t, Z["uranyum"], Z["reaktor"] - 0.1, 0.3, 0.3), 56)
    cardl(img, ["Xe-135 · Sm-149"], 540, 620, win2(t, Z["ksenon"], Z["reaktor"] - 0.1, 0.3, 0.3), 60, amber=True)
    cardl(img, ["Reaktör kabı · su"], 540, 560, win2(t, Z["reaktor"], Z["yani"] - 0.1, 0.3, 0.3), 60)
    lines(img, [("YETECEK KADAR NÖTRON", WHITE), ("DENGE", CYAN)], 430, win(t, Z["yani"] + 0.1, END0, 0.25), 80)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual, bölüm 2", "NRC Glossary: Poison, neutron"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i != 1 else MUTED, F_SB if i != 1 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 3 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [44.1, 44.1, 44.0, 44.0, 43.9, 44.0, 44.0, 43.9, 43.9, 45.2, 51.6, 53.1, 55.7, 55.1, 55.2, 55.4, 50.3, 49.7, 49.7, 49.7, 49.7, 49.8, 49.8, 50.6, 50.8, 50.5, 54.3, 57.0, 52.8, 55.8, 58.6, 58.6, 60.7, 64.8, 69.1, 78.7, 78.7, 78.7, 78.7, 74.2, 74.3, 69.6, 64.9, 56.9, 56.9, 56.9, 57.5, 65.5, 70.4, 75.4, 79.7, 79.9, 74.2, 65.1, 57.1, 53.6, 52.0, 52.2, 50.8, 51.6, 50.2, 50.3, 53.8, 50.9, 50.9, 53.9, 51.3, 53.4, 50.2, 49.8, 49.6, 49.5, 49.6, 49.6, 49.6, 55.0, 50.3, 50.0, 53.9, 50.9, 50.9, 51.0, 53.1, 60.5, 67.2, 67.5, 65.7, 63.5, 55.7, 52.7, 54.3, 52.6, 53.4, 54.9, 50.0, 51.6, 50.8, 53.2, 60.7, 60.7, 54.4, 48.3, 42.4, 37.2, 32.8]   # 2026-11-30 ham olcum (NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/rz"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_zehir_3d", frame, NFRAMES, NAME)
