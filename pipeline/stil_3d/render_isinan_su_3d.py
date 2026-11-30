#!/usr/bin/env python3
"""Gercekci 3D Short: 60 saniyede: Isinan su reaktoru nasil frenler? (isinan-su-reaktoru-nasil-frenler.mp4),
1080x1920, KALITE=2 (60 fps). 2026-11-29 gunluk Shorts gorevi (Bolum 3: Zincirleme tepkime ve kritiklik).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=5.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/isinan-su-reaktoru-nasil-frenler.words.json (kapanis 5 kelimesi eklenen V1 kaydindan).
Kaynaklar:
- ABD NRC, Glossary "Moderator temperature coefficient of reactivity": "As the moderator (water) increases in
  temperature, it becomes less dense and slows down fewer neutrons, which results in a negative change of reactivity.
  This negative temperature coefficient acts to stabilize atomic power reactor operations."
- ABD NRC, Reactor Concepts Manual, bolum 2 "The Fission Process and Heat Production": "U-235 does have a high
  probability of absorbing a neutron. However, the probability increases even more if the neutron is moving slower."
  "First, the water carries the heat from the reactor core ... Second, the water is used to control the fission process
  by slowing the neutrons down"; "If the reactor coolant temperature increases, the water becomes less dense. This means
  that the water becomes less effective at slowing the neutrons down and more will leak out of the core. Conversely, if
  the coolant temperature decreases, the water becomes a better moderator, and the number of neutrons available for
  fission will increase." Tablo: Moderator Temperature artar -> Density azalir -> Neutron Leakage artar -> Power azalir.
Gorsel: su alti 17x17 demet ve cekirdek ustu (render_kontrol_cubugu_3d.py), atom olceginde su molekulleri arasinda
sekerek yavaslayan notron (soguk) ve seyreklesen, titresen molekullerin arasindan dumduz kacan notronlar (sicak),
zincir (render_reaktor_kritik_3d.py), santral dis plani (KALITE=2'de cevre dolu).
Kullanim: WORK=/tmp/isu KALITE=2 FPS=60 python3 render_isinan_su_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
from altyazi_kelime import Altyazi

NAME = "isinan-su-reaktoru-nasil-frenler"
TOTAL = 50.67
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


Z = dict(cevap=zt("Cevap"), reaktor=zt("Reaktör"), cekirdekteki=zt("Çekirdekteki"), isiyi=zt("Isıyı"),
         notronlari=zt("nötronları"), uranyum=zt("Uranyum"), yutar=zt("yutar"), abd=zt("ABD"), isininca=zt("ısınınca"),
         seyrek=zt("seyrek") - 0.3, cok=zt("çok"), kacar=zt("kaçar"), boylece=zt("Böylece"), duser=zt("düşer"),
         sogursa=zt("soğursa") - 0.2, iyi=zt("iyi"), artar=zt("artar"), kurul=zt("Kurul"), eksi=zt("eksi"),
         bunun=zt("bunun"), kararli=zt("kararlı"), yani=zt("Yani"), isinan=zt("Isınan"), devami=zt("Devamı"),
         takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["ısınırsa", "şaşırtıcı", "frenler", ("taşır", "yavaşlatır"), "yavaş", "azalır", ("seyrek", "kaçar"), "düşer",
         "tersi", "iyi", "artar", ("eksi", "kararlı"), "ısınır", "geri", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na", ("Uranyum", "235"): "U-235"}, son=END0)

# ----------------------------------------------------------------- atom olcegi: su molekulleri ve notronlar
SICAK = (1.0, 0.55, 0.25)


def _mols(n=46, seed=11):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        c = rng.uniform([-10, -15, -8], [10, 15, 5])
        R = ry(rng.uniform(0, 6.28)) @ rx(rng.uniform(0, 6.28))
        out.append((c, R, rng.uniform(0, 6.28, 3)))
    return out


MOLS = _mols()
ANG = math.radians(104.5) / 2


def molekuller(S, t, heat):
    """heat 0: soguk, sik; 1: sicak, seyrek (aralar acilir), hizli titresen, sicak tonlu."""
    O_ = Mat(srgb((205, 62, 58)), 0.35, emi=(0.05 + 0.22 * heat, 0.01 + 0.05 * heat, 0.01))
    H_ = Mat(srgb((228, 230, 236)), 0.35, emi=(0.035 + 0.09 * heat, 0.035 + 0.05 * heat, 0.045))
    spread = 1.0 + 0.55 * heat
    amp = 0.10 + 0.35 * heat
    w = 1.4 + 2.4 * heat
    for i, (c, R, ph) in enumerate(MOLS):
        jit = np.array([math.sin(t * w + ph[0]), math.sin(t * w * 1.13 + ph[1]), math.sin(t * w * 0.91 + ph[2])]) * amp
        cc = c * np.array([spread, spread, 1.0]) + jit
        Rt = R @ ry(t * (0.2 + 0.6 * heat) + ph[0])
        S.add(SPH, TRS(tuple(cc), s=0.9), O_)
        for sgn in (-1, 1):
            d = Rt @ np.array([math.sin(sgn * ANG), math.cos(ANG), 0]) * 1.05
            S.add(SPH, TRS(tuple(cc + d), s=0.55), H_)


def _yavas_yol(Lk, ncol=14, seed=3):
    """yukaridan asagi, her carpismada kisalan adimlar (yavaslayan notron)."""
    tk = np.cumsum([0.0] + [0.3 * 1.14 ** i for i in range(ncol)])
    tk = tk / tk[-1] * Lk
    rng = np.random.default_rng(seed)
    pts = [np.array([2.0, 17.0, 0.0])]
    for i in range(ncol):
        step = rng.normal(0, 1, 3) * np.array([3.2, 1.0, 1.6]) + np.array([0, -3.2, 0])
        pts.append(pts[-1] + step * (1.0 - i / (ncol + 4)))
    pts = np.array(pts)
    pts[:, 0] = np.clip(pts[:, 0], -7, 7)
    pts[:, 2] = np.clip(pts[:, 2], -4, 3)
    return tk, pts


def _yol(tk, pts, v):
    n = len(pts) - 1
    i = max(0, min(int(np.searchsorted(tk, v) - 1), n - 1))
    f = clamp01((v - tk[i]) / max(tk[i + 1] - tk[i], 1e-3))
    return pts[i] * (1 - f) + pts[i + 1] * f, i


def su_sahne(t, u, cam, heat=0.0, mod="akis", Lk=2.6, n_akis=7, U235=False):
    """mod 'yavas': tek notron molekullere carpip yavaslar (u: notron saati), carpisma noktalarinda kisa parilti.
    mod 'akis': n_akis notron yukaridan asagi akar; soguk: zikzak, yavas, kisa iz; sicak: dumduz, hizli, uzun iz,
    kadrajdan cikar (kacar)."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.6
    S.bloom_th = 1.2
    molekuller(S, t, heat)
    if mod == "yavas":
        tk, pts = _yavas_yol(Lk)
        pos, i = _yol(tk, pts, u)
        tr = [_yol(tk, pts, u - k * 0.035)[0] for k in range(1, 16)]
        atom.neutron(S, pos, 0.5, glow=1.4, trail=tr)
        for j in range(1, len(pts) - 1):
            if u > tk[j]:
                a = 0.4 * math.exp(-(u - tk[j]) * 3.0)
                if a > 0.01:
                    S.particle(tuple(pts[j]), 1.1, (0.55, 0.85, 1.0, a), add=True)
        if U235:                                    # yolun sonunda U-235: yavas notronu yutar
            Uc = atom.get("U235")
            atom.draw(S, Uc.P, Uc.isp, tuple(pts[-1] + np.array([0, -2.2, 0])), 0.2, R=ry(t * 0.3))
    else:
        rng = np.random.default_rng(17)
        for j in range(n_akis):
            x0 = rng.uniform(-7, 7)
            z0 = rng.uniform(-3, 3)
            ph0 = rng.uniform()
            v = 9.0 + 26.0 * heat                    # birim/sn
            span = 40.0
            yy = 20.0 - ((u * v / span + ph0) % 1.0) * span
            wig = (1.0 - heat) * 2.2
            def P(y):
                return np.array([x0 + math.sin(y * 0.55 + j) * wig, y, z0 + math.cos(y * 0.43 + j) * wig * 0.6])
            trl = 0.25 + 0.75 * heat
            tr = [P(yy + trl * k * 0.9) for k in range(1, 14)]
            atom.neutron(S, P(yy), 0.45, glow=1.3, trail=tr)
    atom.dust(S, t, n=110, R=40, a=0.12)
    return ciz(S, cam, t)


def scam(u, d0, d1, yaw0, dyaw, pitch=0.05, fov=44, tgt=(0, 0, 0), dur=3.0, ap=0.18):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    d = d0 + (d1 - d0) * k
    yaw = yaw0 + dyaw * k
    c = np.array(tgt, float)
    eye = c + np.array([math.sin(yaw) * d, math.sin(pitch) * d, math.cos(yaw) * d])
    return Cam(tuple(eye), tuple(c), fov=fov, aperture=ap)


def heat_f(t):
    """sicaklik zaman cizelgesi: ABD cumlesinde isinir, 'soğursa'da sogur, 'Yani'den sonra tekrar isinir."""
    h = fade(t, Z["isininca"] - 0.4, Z["isininca"] + 1.2)
    h *= 1.0 - fade(t, Z["sogursa"] + 0.2, Z["iyi"] + 0.4)
    h = max(h, fade(t, Z["yani"] + 0.6, Z["isinan"] + 0.2))
    return h


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: su alti demet ustu, mavi su
    return kc.cubuk_sahne(t, kc.ccam(u, (0.7, 4.75, 0.95), (0.6, 4.55, 0.82), (0, 4.0, 0), (0, 3.92, 0), 46, ap=0.2), 0.3,
                          komsu_ins=0.3)


def sh_a2(u, t):        # cekirdek ustu genis (cevap)
    cam = kc.ccam(u, (3.0, 7.4, 3.4), (2.75, 7.1, 3.05), (0, 3.8, 0), (0, 3.8, 0), 42, ap=0.05)
    return kc.cekirdek_sahne(t, cam, lambda k: kc.ince(k, t))


def sh_a3(u, t):        # "kendini frenler": demet yan aci
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.62, 4.5, 0.78), (-0.56, 4.4, 0.72), (0, 3.95, 0), (0, 3.9, 0), 46), 0.35,
                          komsu_ins=0.25)


def sh_b1(u, t):        # "su iki is yapar": demet ici, kabarciklar
    return kc.cubuk_sahne(t, kc.ccam(u, (0.24, 4.02, 0.3), (0.21, 3.97, 0.27), (0.0, 3.84, 0.0), (0.0, 3.82, 0.0), 38, ap=0.3),
                          0.5, notron=0.6)


def sh_b2(u, t):        # "isiyi tasir": demet, alcak yan bakis (yukari akan su)
    return kc.cubuk_sahne(t, kc.ccam(u, (0.85, 3.45, 0.42), (0.8, 3.55, 0.4), (0, 3.8, 0), (0, 3.85, 0), 40), 0.4,
                          komsu_ins=0.4, notron=0.7)


T_Y = Z["notronlari"] + 0.1


def sh_y1(u, t):        # "notronlari yavaslatir": tek notron sekerek yavaslar
    return su_sahne(t, t - T_Y, scam(u, 34, 31, 0.15, 0.2, 0.08, 46), heat=0.0, mod="yavas", Lk=Z["uranyum"] - T_Y + 0.4)


T_U = Z["uranyum"] - 0.5


def sh_u1(u, t):        # U-235 yavas notronu yutar ve bolunur (zincir, yakin)
    return rk.zincir_sahne(t, t - T_U, "denge", lambda ev, uu: rk.zcam(ev, uu, 80, 0.4 + 0.05 * u, 0.1))


def sh_u2(u, t):
    return rk.zincir_sahne(t, t - T_U, "denge", lambda ev, uu: rk.zcam(ev, uu, 110, -0.5 + 0.05 * u, 0.2, 48))


def sh_h1(u, t):        # NRC: su isininca yogunluk azalir (molekuller aralanir)
    return su_sahne(t, u, scam(u, 36, 34, -0.2, 0.18, 0.06, 46), heat=heat_f(t), mod="akis", n_akis=4)


def sh_h2(u, t):
    return su_sahne(t, u, scam(u, 30, 33, 0.9, -0.2, 0.15, 48), heat=heat_f(t), mod="akis", n_akis=4)


def sh_k1(u, t):        # "daha seyrek su daha az yavaslatir": dumduz notronlar
    return su_sahne(t, u, scam(u, 34, 32, 0.3, 0.15, 0.0, 46), heat=heat_f(t), mod="akis", n_akis=8)


def sh_k2(u, t):        # "cekirdekten kacar": genis, notronlar kadrajdan cikar
    return su_sahne(t, u, scam(u, 44, 50, -0.6, 0.2, 0.1, 48), heat=heat_f(t), mod="akis", n_akis=11)


T_D = Z["boylece"] - 0.5


def sh_d1(u, t):        # bolunmeler azalir, guc duser: zincir soner
    return rk.zincir_sahne(t, t - T_D, "alt", lambda ev, uu: rk.zcam(ev, uu, 120, 0.3 + 0.05 * u, 0.15))


def sh_s1(u, t):        # su sogursa: molekuller toplanir, notronlar zikzak
    return su_sahne(t, u, scam(u, 33, 30, 1.2, 0.2, 0.08, 46), heat=heat_f(t), mod="akis", n_akis=6)


T_G = Z["artar"] - 0.6


def sh_g1(u, t):        # guc artar: zincir buyur
    return rk.zincir_sahne(t, (t - T_G) * 1.2, "ust", lambda ev, uu: rk.zcam(ev, uu, 140 + 15 * u, 0.6, 0.15, 50, 0.0))


def sh_e1(u, t):        # Kurul: eksi sicaklik katsayisi (santral dis plan)
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50), poz=0.8)


def sh_e2(u, t):        # kararli calisma: koruma kabi + kule
    return sk.dis_sahne(t, sk.orbit(u, -0.4, 0.06, 270, 255, 60, 66, (0, 40, 0), 36), poz=0.85)


T_E3 = Z["kararli"] + 0.5 - 1.2


def sh_e3(u, t):        # kararli calisma: dengede zincir (her bolunmeden bir yeni bolunme)
    return rk.zincir_sahne(t, t - T_E3, "denge", lambda ev, uu: rk.zcam(ev, uu, 100, -0.3 + 0.05 * u, 0.15, 46))


def sh_f1(u, t):        # "guc artinca su isinir": demet, notron yogunlugu artar
    return kc.cubuk_sahne(t, kc.ccam(u, (0.55, 4.3, 0.7), (0.5, 4.22, 0.64), (0, 3.9, 0), (0, 3.88, 0), 44), 0.3,
                          notron=1.0 + 0.4 * sm(u / 2.0))


def sh_f2(u, t):        # "isinan su gucu geri ceker": sicak molekuller, notronlar kacar
    return su_sahne(t, u, scam(u, 34, 31, -0.9, 0.2, 0.1, 46), heat=heat_f(t), mod="akis", n_akis=8)


def sh_son1(u, t):
    return su_sahne(t, u, scam(u, 40, 36, 0.2, 0.2, 0.1, 46), heat=0.0, mod="akis", n_akis=6)


def sh_son2(u, t):
    return rk.zincir_sahne(t, t - END0 - 2.6, "denge", lambda ev, uu: rk.zcam(ev, uu, 150, 1.0 + 0.05 * u, 0.3, 48))


def sh_son3(u, t):
    return su_sahne(t, u, scam(u, 44, 40, -1.0, 0.2, 0.1, 46), heat=0.5, mod="akis", n_akis=6)


SHOTS = [(-1.0, sh_a1), (Z["cevap"] - 0.1, sh_a2), (Z["reaktor"] - 0.1, sh_a3), (Z["cekirdekteki"] - 0.1, sh_b1),
         (Z["isiyi"] - 0.1, sh_b2), (T_Y, sh_y1), (Z["uranyum"] - 0.1, sh_u1), (Z["yutar"] - 0.4, sh_u2),
         (Z["abd"] - 0.1, sh_h1), (Z["isininca"] + 0.3, sh_h2), (Z["seyrek"] - 0.1, sh_k1), (Z["cok"] - 0.1, sh_k2),
         (Z["boylece"] - 0.1, sh_d1), (Z["sogursa"] - 0.3, sh_s1), (Z["artar"] - 0.25, sh_g1), (Z["kurul"] - 0.1, sh_e1),
         (Z["bunun"] - 0.1, sh_e2), (Z["kararli"] + 0.5, sh_e3), (Z["yani"] - 0.1, sh_f1), (Z["isinan"] - 0.1, sh_f2),
         (END0, sh_son1), (END0 + 2.6, sh_son2), (END0 + 5.2, sh_son3)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
win2 = kc.win2


def yazilar(img, t):
    a = 1.0 - fade(t, Z["cevap"] - 0.3, Z["cevap"])
    lines(img, [("REAKTÖRÜN SUYU", WHITE), ("ISINIRSA", AMBER), ("NE OLUR?", AMBER)], 400, a, 100)
    lines(img, [("REAKTÖR", WHITE), ("KENDİNİ FRENLER", AMBER)], 430, win(t, Z["cevap"] + 0.3, Z["cekirdekteki"] - 0.1, 0.25), 92)
    label(img, "SUYUN İKİ İŞİ", 540, 390, win(t, Z["cekirdekteki"] + 0.1, Z["uranyum"] - 0.1, 0.25), 66, WHITE, F_XB)
    cardl(img, ["1 · Isıyı taşır"], 540, 510, win2(t, Z["isiyi"] - 0.1, Z["uranyum"] - 0.1, 0.3, 0.3), 60, amber=True)
    cardl(img, ["2 · Nötronu yavaşlatır"], 540, 630, win2(t, Z["notronlari"], Z["uranyum"] - 0.1, 0.3, 0.3), 60)
    lines(img, [("U-235", AMBER), ("YAVAŞ NÖTRONU", WHITE), ("DAHA KOLAY YUTAR", WHITE)], 400,
          win(t, Z["uranyum"] + 0.2, Z["abd"] - 0.1, 0.25), 78)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["abd"], Z["seyrek"] - 0.1, 0.3, 0.3), 50)
    cardl(img, ["Su ısınınca", "yoğunluğu azalır"], 540, 560, win2(t, Z["isininca"] - 0.2, Z["seyrek"] - 0.1, 0.3, 0.3), 60, amber=True)
    lines(img, [("SEYREK SU", AMBER), ("AZ YAVAŞLATIR", WHITE)], 430, win(t, Z["seyrek"] + 0.1, Z["cok"] - 0.1, 0.25), 90)
    lines(img, [("NÖTRONLAR", WHITE), ("ÇEKİRDEKTEN KAÇAR", AMBER)], 430, win(t, Z["cok"] + 0.1, Z["boylece"] - 0.1, 0.25), 84)
    lines(img, [("BÖLÜNME AZALIR", WHITE), ("GÜÇ DÜŞER", CYAN)], 430, win(t, Z["boylece"] + 0.1, Z["sogursa"] - 0.3, 0.25), 90)
    lines(img, [("SU SOĞURSA", CYAN), ("TERSİ OLUR", WHITE)], 430, win(t, Z["sogursa"] - 0.1, Z["artar"] - 0.3, 0.25), 90)
    lines(img, [("GÜÇ ARTAR", AMBER)], 470, win(t, Z["artar"] - 0.2, Z["kurul"] - 0.1, 0.2), 110)
    label(img, "NRC'YE GÖRE", 540, 380, win(t, Z["kurul"] + 0.05, Z["yani"] - 0.1, 0.3), 50, CYAN, F_B)
    cardl(img, ["Eksi sıcaklık", "katsayısı"], 540, 520, win2(t, Z["eksi"] - 0.1, Z["yani"] - 0.1, 0.4, 0.4), 66, amber=True)
    cardl(img, ["Reaktör kararlı", "çalışır"], 540, 700, win2(t, Z["kararli"] - 0.1, Z["yani"] - 0.1, 0.4, 0.4), 60)
    rows = [("GÜÇ ARTAR", AMBER, Z["yani"] + 0.5), ("SU ISINIR", WHITE, Z["yani"] + 1.3), ("NÖTRON KAÇAR", WHITE, Z["isinan"]),
            ("GÜÇ GERİ ÇEKİLİR", CYAN, Z["isinan"] + 0.8)]
    for i, (s, c, t0) in enumerate(rows):
        label(img, s, 540, 380 + i * 105, win(t, t0, END0, 0.25), 74, c, F_XB)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Glossary: Moderator temperature", "coefficient of reactivity",
            "NRC, Reactor Concepts Manual, bölüm 2"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i in (0, 3) else MUTED, F_SB if i in (0, 3) else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 3 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [44.1, 44.1, 44.0, 44.0, 43.9, 44.0, 44.0, 49.4, 49.2, 49.0, 43.6, 43.5, 43.5, 42.6, 39.0, 39.1, 40.0, 42.7, 48.7, 55.2, 62.9, 66.3, 63.8, 56.0, 52.9, 56.9, 52.5, 56.3, 52.5, 53.1, 57.0, 64.9, 69.2, 69.5, 69.2, 69.1, 69.6, 65.8, 63.4, 64.2, 62.1, 60.7, 63.4, 61.6, 62.9, 63.4, 66.2, 66.0, 65.9, 65.1, 58.6, 54.4, 58.2, 52.8, 54.7, 62.3, 62.8, 64.1, 62.6, 62.3, 62.8, 67.0, 67.0, 74.7, 85.2, 90.8, 91.2, 91.2, 91.2, 91.2, 86.8, 81.3, 76.2, 66.9, 62.1, 57.3, 54.7, 53.4, 50.1, 48.6, 48.6, 55.5, 63.2, 68.1, 66.6, 65.2, 61.8, 55.1, 49.0, 43.4, 38.3, 33.6, 30.3, 28.2, 27.4, 28.9, 32.9, 35.1, 35.4, 35.5, 34.9]   # 2026-11-29 ham olcum (NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/isu"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_isinan_su_3d", frame, NFRAMES, NAME)
