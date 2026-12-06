#!/usr/bin/env python3
"""Bolum 4: Yakit: madenden peletlere  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-04'
  python bolum04.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum04.py render_aralik K0 K1 cikis.mp4
  python bolum04.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-04/cizim/cues.json.
Senaryo: bolum-04/senaryo.md · modeller: modeller/cevrim.py (yeni), yakit.py, atom.py, santral.py
"""
import os, sys, json, math, re, subprocess, time
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "modeller"))
from gercekci import *
import gercekci as G
import santral, yakit, atom, cevrim as CV
from cevrim import ctr, mesh
from common3d import T, pill, blit, F_XB, F_B, F_SB, F_M, CYAN, AMBER, WHITE, MUTED, RED, GREEN
from render_kit import card, corner_tag

FPS = 60
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b4"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-04", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 4"
SENARYO = os.path.join(ROOT, "bolum-04", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-04", "cizim", "kelimeler.json")) if os.path.exists(c)]
KEL = json.load(open(_KC[0], encoding="utf-8")) if _KC else None


def _nrm(w):
    w = w.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"[^0-9a-zçğıöşü%]", "", w)


def at(k, phrase):
    """k. sahnede ifadenin baslangic saniyesi (sahne sesine gore): bagimsiz transkriptin kelime zamani
    (karakter orani tahminine en yakin eslesme), yoksa karakter orani."""
    s = TEXTS[k]
    i = s.find(phrase)
    if i < 0:
        raise KeyError(phrase)
    est = _clean_len(s[:i]) / _clean_len(s) * DURS[k]
    if KEL is None:
        return est
    q = [_nrm(w) for w in phrase.split()[:2]]
    q = [w for w in q if w]
    ws = KEL[k]
    best = None
    for j in range(len(ws) - len(q) + 1):
        if all(_nrm(ws[j + m][0]) == q[m] for m in range(len(q))):
            if best is None or abs(ws[j][1] - est) < abs(best - est):
                best = ws[j][1]
    return best if best is not None and abs(best - est) < 12.0 else est


# ----------------------------------------------------------------- yardimcilar
def clamp01(x):
    return max(0.0, min(1.0, x))


def sm(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def fade(t, a, b):
    return sm((t - a) / (b - a)) if b != a else float(t >= a)


def win(t, a, b, r=0.6):
    return fade(t, a, a + r) * (1 - fade(t, b - r, b))


def cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def path(u, keys, **kw):
    ts = [k[0] for k in keys]
    if u <= ts[0]:
        k = keys[0]
        return Cam(k[1], k[2], fov=k[3], **kw)
    if u >= ts[-1]:
        k = keys[-1]
        return Cam(k[1], k[2], fov=k[3], **kw)
    i = max(j for j in range(len(ts) - 1) if ts[j] <= u)
    s = sm((u - ts[i]) / (ts[i + 1] - ts[i])) * 0.35 + (u - ts[i]) / (ts[i + 1] - ts[i]) * 0.65
    P = [np.asarray(keys[max(0, min(len(keys) - 1, j))][1], float) for j in (i - 1, i, i + 1, i + 2)]
    Q = [np.asarray(keys[max(0, min(len(keys) - 1, j))][2], float) for j in (i - 1, i, i + 1, i + 2)]
    fov = keys[i][3] + (keys[i + 1][3] - keys[i][3]) * sm(s)
    return Cam(cr(*P, s), cr(*Q, s), fov=fov, **kw)


def blend(a, b, w):
    if w <= 0:
        return a
    if w >= 1:
        return b
    return cv2.addWeighted(a, 1 - w, b, w, 0)


OL = 1.0       # yazi duzeni (1920x1080) -> cikis olcegi; KALITE_CIKIS=1440'ta 4/3


def keskin(a):
    """yazi gecisini kisaltir: 0,5-1 sn'lik yumusak gecislerde yari saydam yazi <= 0,4 sn kalir."""
    return clamp01((a - 0.3) / 0.4)


def label(img, txt, x, y, a, size=46, col=WHITE, font=F_B, maxw=900):
    a = keskin(a)
    if a > 0.003:
        blit(img, T(txt, font, int(round(size * OL)), col, maxw=int(maxw * OL)), x * OL, y * OL, op=a)


def cardl(img, lines, x, y, a, size=50, amber=False, scale=1.0):
    a = keskin(a)
    if a > 0.003:
        blit(img, card(lines, int(round(size * OL)), amber), x * OL, y * OL, op=a, scale=scale)


def proj(cam, p):
    r = cam.project(p)
    return (r[0] / OL, r[1] / OL) if r else (-999, -999)


def shots(u, lst, xf=0.8):
    i = max([j for j in range(len(lst)) if lst[j][0] <= u] or [0])
    img = lst[i][1](u - lst[i][0], u)
    if i + 1 < len(lst):
        nxt = lst[i + 1][0]
        if u > nxt - xf:
            w = sm((u - (nxt - xf)) / xf)
            img = blend(img, lst[i + 1][1](u - nxt, u), w)
    return img


def dim(img, a, blur=0):
    if a <= 0:
        return img
    d = (img.astype(np.float32) * (1 - 0.6 * a)).astype(np.uint8)
    if blur:
        d = cv2.GaussianBlur(d, (0, 0), blur * OL)
    return d


def kutu(img, x0, y0, x1, y1, a, col=(8, 14, 26), op=0.72):
    """yazi arkasi koyu yari saydam kutu (parlak zeminde okunaklilik)."""
    if a <= 0.003:
        return
    X0, Y0, X1, Y1 = int(x0 * OL), int(y0 * OL), int(x1 * OL), int(y1 * OL)
    o = img.copy()
    cv2.rectangle(o, (X0, Y0), (X1, Y1), col, -1)
    cv2.addWeighted(o, op * a, img, 1 - op * a, 0, img)


def etiket(img, txt, x, y, a, size=40, col=WHITE, font=F_SB, maxw=900, pad=18):
    """okunakli etiket: koyu kutu + yazi."""
    a = keskin(a)
    if a <= 0.003:
        return
    sp = T(txt, font, int(round(size * OL)), col, maxw=int(maxw * OL))
    h, w = sp[1].shape[:2] if isinstance(sp, tuple) else sp.shape[:2]
    w, h = w / OL, h / OL
    kutu(img, x - w / 2 - pad, y - h / 2 - pad * 0.6, x + w / 2 + pad, y + h / 2 + pad * 0.6, a)
    blit(img, sp, x * OL, y * OL, op=a)


# ----------------------------------------------------------------- ortamlar
def ortam_kurak(S):
    """kurak gunduz: yumusak gunes, acik gok, hafif pus (sepya degil: mavi gok, notr pus)."""
    gunduz(S)
    S.sun_dir = norm((0.55, 0.62, 0.3))
    S.sun_col = (2.7, 2.6, 2.4)
    S.sky_zen = (0.17, 0.33, 0.7)
    S.sky_hor = (0.6, 0.7, 0.84)
    S.gnd = (0.24, 0.21, 0.18)
    S.clouds = 0.45
    S.fog = (0.00004, 0.003, 0.0, 0.22)
    S.fog_col = (0.62, 0.7, 0.82)
    S.amb = 0.95
    S.env = 0.9
    S.exposure = 1.0
    S.bloom = 0.25
    S.bloom_th = 2.0


def ortam_salon(S, sicak=False):
    ic_mekan(S, warm=sicak)
    S.bg = (0.02, 0.022, 0.026)
    S.sun_dir = norm((0.3, 0.9, 0.25))
    S.sun_col = (1.3, 1.3, 1.25)
    S.amb, S.env = 0.9, 0.7
    S.exposure = 1.05
    S.bloom = 0.3
    S.bloom_th = 1.8


def ortam_masa(S):
    ic_mekan(S, warm=True)
    S.bg = (0.012, 0.011, 0.01)
    S.sun_dir = norm((-0.55, 0.55, 0.6))
    S.sun_col = (2.4, 2.15, 1.85)
    S.amb, S.env = 0.55, 0.6
    S.exposure = 1.05
    S.shadow_bias = 0.0004
    S.ssao_r = 0.01
    S.bloom = 0.25
    S.bloom_th = 2.0


def masa(S, w=1.6, d=1.0):
    S.add(BOX, TRS((0, -0.02, 0), s=(w, 0.04, d)), CV.AHSAP)
    S.add(BOX, TRS((0, 0.3, -1.2), s=(4, 3, 0.05)), Mat(srgb((62, 58, 54)), 0.95, pat="boya", scale=1.0))


# ================================================================= SAHNE 1 · Avuctaki pelet
D1 = DURS[0]
S1 = dict(bu=at(0, "Bu bir uranyum"), abd=at(0, "Amerikan Enerji"), gecen=at(0, "Geçen bölümün"), yol=at(0, "Bu yolculuk"),
          bes=at(0, "Enerji Bakanlığı yolun"), her=at(0, "Her adımda"), zor=at(0, "En zor adım"), bir=at(0, "Bir tepsi"),
          ama=at(0, "Ama işine"), bugun=at(0, "Bugün o tepsiye"))
ADIMLAR = ["Madencilik", "Öğütme", "Dönüştürme", "Zenginleştirme", "Yakıt üretimi"]
PEL_P = (0.035, 0.0, 0.0)
YUK_P = (0.0, 0.0, 0.004)


def masa_sahnesi(u, cam, tepsi=False, n_amber=7, glow=0.0, toplu=0.0):
    S = Sahne()
    ortam_masa(S)
    S.shadow_box = ((0.03, 0.01, 0.0), 0.25)
    masa(S)
    CV.yuksuk(S, TRS(YUK_P))
    yakit.pellet(S, (PEL_P[0], yakit.PEL_H / 2 + 0.0002, PEL_P[2]), mat=CV.SERAMIK_PEL)
    S.add(SPH_LO, TRS((PEL_P[0], 0.0001, PEL_P[2]), s=(0.004, 0.0001, 0.004)), Mat((0.02, 0.02, 0.02), 1.0, cast=False))
    if tepsi:
        CV.pirinc_tepsi(S, TRS((0.27, 0.0, -0.05)), n_amber=n_amber, glow=glow, toplu=toplu)
    S.light((-0.25, 0.35, 0.3), 0.9, (1.0, 0.85, 0.65), 0.8)
    return ciz(S, cam, u)


def s1_masa(v, u):
    keys = [(0, (0.16, 0.045, 0.2), (0.02, 0.008, 0.0), 30), (S1["abd"] + 2, (0.11, 0.035, 0.13), (0.025, 0.008, 0.0), 30),
            (S1["yol"], (0.13, 0.12, 0.17), (0.03, 0.0, 0.0), 34), (S1["zor"], (0.22, 0.24, 0.28), (0.07, 0.0, -0.02), 38)]
    cam = path(u, keys, near=0.004, far=20, aperture=0.5)
    img = masa_sahnesi(u, cam, tepsi=u > S1["her"] - 1)
    cardl(img, ["Yüksük büyüklüğünde bir pelet ≈ 1 ton kömür"], 960, 150, win(u, S1["abd"] + 0.6, S1["gecen"] + 0.3), 50, amber=True)
    x, y = proj(cam, (PEL_P[0], 0.017, 0.0))
    etiket(img, "uranyum yakıt peleti", x, y - 40, win(u, S1["bu"] + 0.3, S1["abd"] + 0.4), 36)
    x, y = proj(cam, (0.0, 0.026, 0.004))
    etiket(img, "dikiş yüksüğü", x, y - 40, win(u, S1["bu"] + 0.8, S1["abd"] + 0.4), 36)
    a = win(u, S1["bes"] + 2.3, S1["zor"] + 0.2)
    if a > 0:
        kutu(img, 150, 850, 1770, 960, a)
        for i, s in enumerate(ADIMLAR):
            ai = a * fade(u, S1["bes"] + 2.6 + i * 0.9, S1["bes"] + 3.2 + i * 0.9)
            label(img, ("%d · " % (i + 1)) + s, 290 + i * 335, 905, ai, 38, AMBER if i == 3 else WHITE, F_B, 330)
    b = win(u, S1["her"] + 0.4, S1["zor"] + 0.2)
    if b > 0:
        for i, s in enumerate(["taş", "sarı toz", "gaz", "toz", "seramik"]):
            label(img, s, 290 + i * 335, 790, b * fade(u, S1["her"] + 2.0 + i * 0.6, S1["her"] + 2.5 + i * 0.6), 34, CYAN, F_SB)
    return img


def s1_tepsi(v, u):
    keys = [(0, (0.42, 0.3, 0.22), (0.27, 0.0, -0.05), 34), (D1 - S1["zor"], (0.36, 0.2, 0.14), (0.27, 0.0, -0.05), 32)]
    cam = path(v, keys, near=0.004, far=20, aperture=0.35)
    g = 0.5 * fade(u, S1["ama"], S1["ama"] + 1.0)
    img = masa_sahnesi(u, cam, tepsi=True, glow=g)
    cardl(img, ["Pirinç ayıklama"], 960, 150, win(u, S1["zor"] + 1.5, S1["bir"] + 3.0), 54)
    cardl(img, ["1.000 tanede 7"], 960, 150, fade(u, S1["ama"] + 0.4, S1["ama"] + 1.1), 56, amber=True)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_masa), (S1["zor"] - 0.3, s1_tepsi)], xf=1.0)


# ================================================================= SAHNE 2 · Tasi yerinden cikarmak
D2 = DURS[1]
S2 = dict(enerji=at(1, "Enerji Bakanlığı'na göre uranyum"), yakin=at(1, "Cevher yüzeye"), derin=at(1, "Cevher derindeyse"),
          ama=at(1, "Ama yeraltı"), hava=at(1, "Havadaki radon"), ucuncu=at(1, "Üçüncü yolda"), oks=at(1, "Oksijenle"),
          sonra=at(1, "Sonra bu su"), nrc=at(1, "Nükleer Düzenleme"), ondort=at(1, "Kurula göre Amerika'da"),
          bozar=at(1, "Bakanlığa göre bu yöntem toprağı"), hangi=at(1, "Hangi yol"))
_OCAK_RAMPA = None


def kamyon_yol(s, inis=True):
    """spiral rampada konum (s 0: kenar, 1: taban) ve yon (inis: tabana dogru)."""
    s = clamp01(s)
    p = CV.rampa(s)
    q = CV.rampa(min(1.0, s + 0.004)) if inis else CV.rampa(max(0.0, s - 0.004))
    d = q - p if np.linalg.norm(q - p) > 1e-6 else CV.rampa(s) - CV.rampa(max(0.0, s - 0.004))
    return p, math.atan2(d[0], d[2])


def ocak_sahnesi(u, cam, kamyon=True, bulut=True):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, -40, 0), 330)
    S.shadow_bias = 0.002
    p0, p1 = CV.ocak(S, np.eye(4), t=u)
    import cevre
    for i, (R, h0, h1) in enumerate(((2600, 120, 340), (3600, 200, 520))):
        S.add(("ocak_dag_%d" % i, lambda R=R, h0=h0, h1=h1, i=i: cevre.m_ridge(R, h0, h1, 21 + i, 360, 420)), np.eye(4),
              Mat(tuple(c * (0.55 + 0.2 * i) for c in srgb((150, 132, 112))), 1.0, pat="toprak", scale=0.004, cast=False))
    if kamyon:
        for k, (s0, sp, yuk) in enumerate(((0.15, 0.012, 1.0), (0.55, 0.012, 1.0), (0.8, -0.01, 0.0))):
            s = (s0 + abs(sp) * u) % 1.0
            p, yaw = kamyon_yol(1 - s, inis=False) if yuk > 0 else kamyon_yol(s, inis=True)
            CV.damperli(S, TRS(tuple(p + np.array([0, 0.2, 0])), ry(yaw)), yuk=yuk, wheel=u * 1.2)
            if bulut:
                CV.toz_bulutu(S, p + np.array([0, 2, 0]), u, n=6, seed=k, a=0.08, R=7)
        # tabanda ekskavatorun yanindaki kamyon (sade): yukleme
        CV.damperli(S, TRS((30, -OCAK_D_() + 0.2, -10), ry(1.2)), yuk=sm((u % 20) / 20), wheel=0)
    return ciz(S, cam, u)


def OCAK_D_():
    return CV.OCAK_D


def s2_ocak(v, u):
    keys = [(0, (-150, 125, 560), (0, -25, -60), 42), (S2["yakin"], (-430, 190, 470), (0, -35, -40), 44),
            (S2["derin"], (-560, 160, 300), (0, -35, 0), 44)]
    cam = path(u, keys, far=12000, aperture=0.05)
    img = ocak_sahnesi(u, cam)
    cardl(img, ["Uranyum cevheri: 3 yol"], 960, 150, win(u, S2["enerji"] + 0.4, S2["yakin"] + 0.2), 52)
    for i, s in enumerate(["1 · Açık ocak", "2 · Yeraltı madeni", "3 · Yerinde çözme (ISR)"]):
        etiket(img, s, 960, 262 + i * 92, win(u, S2["enerji"] + 3.0 + i * 1.0, S2["yakin"] + 0.2), 38, AMBER if i == 0 else WHITE)
    cardl(img, ["1 · Açık ocak"], 520, 150, fade(u, S2["yakin"] + 0.4, S2["yakin"] + 1.0), 50, amber=True)
    etiket(img, "üstteki kaya kaldırılır", 520, 245, fade(u, S2["yakin"] + 1.5, S2["yakin"] + 2.2), 36)
    return img


def yeralti_sahnesi(u, cam, akis=1.0):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, -40, 0), 160)
    W, Dp = 260.0, 80.0
    T0 = TRS((0, 0, -Dp / 2))
    bands = CV.katman_blok(S, T0, W=W, D=Dp, katmanlar=[(16, CV.KAYA_ACIK), (34, CV.KAYA), (12, CV.CEVHER), (40, CV.KAYA_KOYU)])
    S.add(PLANE_HI, TRS((0, 0.02, -Dp - 400), s=(4000, 1, 800)), CV.ARAZI)
    S.add(PLANE_HI, TRS((0, 0.01, -Dp / 2), s=(W, 1, Dp)), CV.ARAZI)
    # kuyu (dusey) ve galeri (yatay): on yuzde koyu acikliklar + ic derinlik
    ore_top, ore_bot = bands[2]
    gy = (ore_top + ore_bot) / 2
    koyu = Mat((0.015, 0.014, 0.013), 0.95, cast=False)
    S.add(BOX, TRS((-60, (0 + ore_bot) / 2, 0.06), s=(7, -ore_bot, 0.1)), koyu)
    S.add(BOX, TRS((10, gy - 1.0, 0.06), s=(140, 7, 0.1)), koyu)
    # galeri ici: tavan destekleri ve havalandirma kanali
    for k in range(12):
        x = -56 + k * 12
        S.add(BOX, TRS((x, gy - 1.0, 0.2), s=(0.5, 7, 0.3)), Mat(srgb((110, 84, 60)), 0.8, pat="ahsap", scale=1.0))
    duct = Mat(srgb((214, 170, 40)), 0.6, 0.1, pat="boya")
    S.add(CYL_LO, align((-60, gy + 1.9, 0.6), (78, gy + 1.9, 0.6), 0.7), duct)
    S.add(CYL_LO, align((-60, gy + 1.9, 0.6), (-60, 12, 0.6), 0.7), duct)
    S.add(CYL_LO, align((-60, 12, 0.6), (-48, 12, 0.6), 0.7), duct)
    CV.kafes_kule(S, TRS((-60, 0, -8)))
    santral.building(S, TRS((-28, 0, -26)), 18, 9, 12, santral.PANEL_BEJ, windows=2)
    S.add(CYL, TRS((-44, 4.0, -4), rz(math.pi / 2), (2.6, 3, 2.6)), CV.GRI_BOYA)            # yuzey fani
    # hava akisi: kanalda iceri, galeride boyunca
    for i in range(40):
        ph = (u * 0.18 + i / 40) % 1.0
        if ph < 0.3:
            p = np.array([-48 - ph / 0.3 * 12, 12, 0.9])
        elif ph < 0.55:
            p = np.array([-60, 12 - (ph - 0.3) / 0.25 * (12 - gy - 1.9), 0.9])
        else:
            p = np.array([-60 + (ph - 0.55) / 0.45 * 138, gy + 1.9 - 3.2 * ((i % 3) / 2), 1.0])
        S.particle(tuple(p), 1.3, (0.55, 0.8, 1.0, 0.55 * akis), add=True)
    for k in range(4):
        santral.human(S, TRS((-20 + k * 22, gy - 4.5, 0.8), ry(math.pi / 2)), col=(0.85, 0.5, 0.1), walk=u * 2 + k)
        S.light((-20 + k * 22, gy + 1.0, 1.5), 6, (1.0, 0.9, 0.7), 1.2)
    return ciz(S, cam, u), gy


def s2_yeralti(v, u):
    keys = [(0, (-20, 30, 235), (-5, -32, 0), 44), (14, (10, 0, 175), (0, -45, 0), 42)]
    cam = path(v, keys, far=9000, aperture=0.04)
    img, gy = yeralti_sahnesi(u, cam)
    cardl(img, ["2 · Yeraltı madeni"], 1400, 150, fade(v, 0.4, 1.0), 50, amber=True)
    etiket(img, "daha az yüzey bozulması · daha az malzeme", 1400, 245, win(u, S2["derin"] + 2.0, S2["ucuncu"] + 0.2), 34, WHITE, F_SB, 900)
    etiket(img, "Radona karşı güçlü havalandırma", 960, 960, fade(u, S2["ama"] + 0.6, S2["ama"] + 1.3), 42, CYAN, F_B, 1400)
    x, y = proj(cam, (95, gy - 3, 0))
    etiket(img, "cevher katmanı", x, y, win(u, S2["derin"] + 1.2, S2["ucuncu"] + 0.2), 34, AMBER)
    return img


def isr_sahnesi(u, cam, akis=1.0):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, -20, -40), 150)
    W, Dp = 220.0, 70.0
    T0 = TRS((0, 0, -Dp / 2))
    bands = CV.katman_blok(S, T0, W=W, D=Dp, katmanlar=[(2, CV.KAYA_ACIK), (36, CV.KAYA), (14, CV.KUMTASI), (30, CV.KAYA_KOYU)])
    S.add(PLANE_HI, TRS((0, 0.03, -Dp / 2), s=(W, 1, Dp)), CV.CIM_K)
    S.add(PLANE_HI, TRS((0, 0.02, -Dp - 600), s=(5000, 1, 1200)), CV.CIM_K.but(col=srgb((118, 116, 80))))
    ore_top, ore_bot = bands[2]
    gy = (ore_top + ore_bot) / 2
    xs_inj = [-70, -10, 50]
    xs_rec = [-40, 20, 80]
    for x in xs_inj + xs_rec:
        S.add(CYL_LO, TRS((x, (0 + ore_bot) / 2, 0.4), s=(0.6, -ore_bot, 0.6)), CV.CELIK.but(col=srgb((120, 124, 128))))
        CV.kuyu_basi(S, TRS((x, 0, 0.4)))
    # arka sahada sira sira kuyu baslari ve boru hatlari
    for j in range(1, 6):
        for x in range(-90, 100, 18):
            CV.kuyu_basi(S, TRS((x + (j % 2) * 9, 0, -j * 11)))
        S.add(CYL_LO, align((-95, 0.35, -j * 11 + 1.2), (100, 0.35, -j * 11 + 1.2), 0.2), CV.GRI_BOYA)
    santral.building(S, TRS((10, 0, -110)), 40, 12, 22, santral.PANEL_BEJ, windows=4)
    santral.tank(S, TRS((50, 0, -112)), 5, 9)
    santral.tank(S, TRS((-30, 0, -112)), 5, 9)
    # akis: enjeksiyonda mavi asagi, cevherde yatay, toplamada sarimsi yukari
    for i in range(70):
        ph = (u * 0.12 + i / 70) % 1.0
        k = i % 3
        xi, xr = xs_inj[k], xs_rec[k]
        if ph < 0.35:
            p = np.array([xi, -(ph / 0.35) * (-gy), 1.4]); col = (0.45, 0.7, 1.0)
        elif ph < 0.65:
            f = (ph - 0.35) / 0.3
            p = np.array([xi + (xr - xi) * f, gy + 2.5 * math.sin(i * 1.7), 1.4]); col = (0.45 + 0.5 * f, 0.7 + 0.05 * f, 1.0 - 0.7 * f)
        else:
            f = (ph - 0.65) / 0.35
            p = np.array([xr, gy + f * (-gy), 1.4]); col = (0.95, 0.75, 0.3)
        S.particle(tuple(p), 1.5, (*col, 0.75 * akis), add=True)
    return ciz(S, cam, u), gy, xs_inj, xs_rec


def s2_isr(v, u):
    keys = [(0, (-30, 30, 190), (0, -25, -20), 44), (S2["nrc"] - S2["ucuncu"], (10, 18, 160), (5, -30, -10), 42),
            (S2["hangi"] - S2["ucuncu"], (60, 40, 170), (5, -20, -40), 44)]
    cam = path(v, keys, far=9000, aperture=0.04)
    img, gy, xi, xr = isr_sahnesi(u, cam)
    cardl(img, ["3 · Yerinde çözme (ISR)"], 560, 150, fade(v, 0.4, 1.0), 50, amber=True)
    etiket(img, "Kaya çıkarılmaz · dünyada daha sık", 560, 245, win(u, S2["ucuncu"] + 1.5, S2["oks"] + 0.4), 34)
    etiket(img, "oksijenli yeraltı suyu uranyum oksidi çözer", 560, 245, win(u, S2["oks"] + 0.6, S2["nrc"] + 0.2), 34, CYAN, F_SB, 900)
    etiket(img, "Enjeksiyon kuyusu → cevher katmanı → toplama kuyusu", 960, 960, fade(u, S2["nrc"] + 0.6, S2["nrc"] + 1.3), 38, WHITE, F_B, 1600)
    etiket(img, "ABD'de ≈ 14 ISR tesisi", 1460, 245, fade(u, S2["ondort"] + 0.3, S2["ondort"] + 1.0), 38, AMBER, F_B)
    x, y = proj(cam, (xi[0], 4, 1))
    etiket(img, "enjeksiyon", x, y - 40, win(u, S2["nrc"] + 1.5, S2["hangi"]), 30, (140, 190, 255))
    x, y = proj(cam, (xr[1], 4, 1))
    etiket(img, "toplama", x, y - 40, win(u, S2["nrc"] + 2.5, S2["hangi"]), 30, AMBER)
    x, y = proj(cam, (-95, gy, 1))
    etiket(img, "gözenekli cevher katmanı", x + 150, y, win(u, S2["oks"] + 1.5, S2["hangi"]), 30, WHITE)
    return img


def s2_kamyon(v, u):
    """ocak kenarinda yuklu kamyon, alcak aci; kamera yanindan gecer."""
    S = Sahne()
    ortam_kurak(S)
    import cevre
    S.shadow_box = ((0, 0, 0), 60)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CV.ARAZI)
    for i, (R, h0, h1) in enumerate(((1800, 90, 260), (3200, 180, 480))):
        S.add(("kmy_dag_%d" % i, lambda R=R, h0=h0, h1=h1, i=i: cevre.m_ridge(R, h0, h1, 31 + i, 360, 420)), np.eye(4),
              Mat(tuple(c * (0.55 + 0.2 * i) for c in srgb((150, 132, 112))), 1.0, pat="toprak", scale=0.004, cast=False))
    S.add(BOX, TRS((0, 0.05, 0), s=(14, 0.1, 400)), CV.KAYA_KOYU)
    z = -40 + 6.0 * v
    CV.damperli(S, TRS((0, 0.2, z)), yuk=1.0, wheel=v * 3.4)
    CV.toz_bulutu(S, (0, 1.5, z - 7), u, n=10, seed=3, a=0.1, R=5)
    for k in range(6):
        S.add(mesh_kaya(k), TRS((12 + k * 7, 0, -60 + k * 23), ry(k)), CV.KAYA)
    cam = Cam((16, 3.0, z + 26 - 3 * v), (0, 3.5, z), fov=40, far=9000, aperture=0.05)
    img = ciz(S, cam, u)
    cardl(img, ["Henüz yakıt değil: önce uranyumu kayadan ayır"], 960, 150, fade(v, 0.6, 1.4), 46, amber=True)
    return img


def mesh_kaya(k):
    def f():
        rng = np.random.default_rng(k)
        pr = [(0.0, 1.0)] + [(rng.uniform(0.6, 1.0) * math.sin(a), math.cos(a)) for a in np.linspace(0.3, 2.8, 6)] + [(0.0, -1.0)]
        return m_lathe(pr[::-1], 7, smooth=False)
    return ("kaya_%d" % k, f)


def scene2(t, u):
    return shots(u, [(-2, s2_ocak), (S2["derin"] - 0.3, s2_yeralti), (S2["ucuncu"] - 0.3, s2_isr), (S2["hangi"] - 0.3, s2_kamyon)], xf=1.0)


# ================================================================= SAHNE 3 · Sari pasta
D3 = DURS[2]
S3 = dict(nrc=at(2, "Nükleer Düzenleme Kurulu, geleneksel"), deg=at(2, "Bu değirmenler"), once=at(2, "Önce cevher"),
          sonra=at(2, "Sonra uranyum"), yuzde=at(2, "Kurula göre bu işlem"), asit=at(2, "Asit, uranyumla"),
          cokt=at(2, "Çözeltideki"), ortaya=at(2, "Ortaya çıkan"), varil=at(2, "Kurula göre sarı"), litre=at(2, "Bu da yaklaşık"),
          peki=at(2, "Peki taşın"), atik=at(2, "Bu atık, düşük"), radyum=at(2, "Kurula göre atığın"), havuz=at(2, "Bu yüzden atık"),
          yola=at(2, "Variller artık"))


def degirmen_saha(S, u, kamyon_x=None):
    S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CV.ARAZI)
    S.add(BOX, TRS((0, 0.04, 0), s=(160, 0.08, 110)), Mat(srgb((132, 126, 116)), 0.95, pat="beton", scale=0.2))
    santral.building(S, TRS((-40, 0, -20)), 24, 22, 20, santral.PANEL_BEJ, windows=3)          # kirici binasi
    santral.building(S, TRS((30, 0, -30)), 50, 16, 26, santral.PANEL, windows=5, doors=1)       # cozme / cöktürme
    santral.building(S, TRS((10, 0, 20)), 28, 10, 16, santral.PANEL_BEJ, windows=3, doors=1)    # kurutma / paketleme
    for i, x in enumerate((0, 16, 32, 48)):
        santral.tank(S, TRS((x, 0, 4)), 6, 9)
    CV.konveyor(S, (-70, 2, 10), (-46, 21, -12))
    CV.konveyor(S, (-28, 18, -20), (4, 13, -24))
    S.add(mesh("cevher_yigin", lambda: m_lathe([(1.0, 0.0), (0.0, 1.0)], 40)), TRS((-74, 0, 14), s=(16, 9, 14)), CV.CEVHER)
    import cevre
    S.add(("dg_dag", lambda: cevre.m_ridge(2400, 110, 320, 41, 360, 420)), np.eye(4),
          Mat(tuple(c * 0.6 for c in srgb((150, 132, 112))), 1.0, pat="toprak", scale=0.004, cast=False))
    if kamyon_x is not None:
        CV.damperli(S, TRS((kamyon_x, 0.2, 24), ry(-math.pi / 2)), yuk=1.0, wheel=-kamyon_x / 1.75)


def s3_degirmen(v, u):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, 0, 0), 110)
    degirmen_saha(S, u, kamyon_x=-20 - 3.5 * u)
    cam = path(u, [(0, (140, 70, 160), (-10, 8, 0), 40), (S3["once"], (100, 46, 130), (-20, 8, 0), 40)], far=9000, aperture=0.04)
    img = ciz(S, cam, u)
    cardl(img, ["Değirmen: kimyasal bir tesis"], 960, 150, win(u, S3["nrc"] + 0.5, S3["deg"] + 0.2), 52)
    cardl(img, ["≈ 160 km çevredeki madenlerden cevher"], 960, 150, fade(u, S3["deg"] + 0.4, S3["deg"] + 1.0), 48, amber=True)
    etiket(img, "nüfusun seyrek olduğu yerler", 960, 250, fade(u, S3["deg"] + 1.6, S3["deg"] + 2.3), 34)
    return img


def s3_tank(v, u):
    """cözme tanki: yukaridan, iri kaya parcalari kirilip bulanik cozeltiye karisir."""
    S = Sahne()
    ortam_salon(S, sicak=True)
    S.shadow_box = ((0, 2, 0), 9)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(60, 1, 60)), CV.ZEMIN_EPOKSI)
    S.add(("tank_ic", lambda: m_lathe([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (1.03, 1.0), (1.03, 0.0)], 64, smooth=False)),
          TRS((0, 0, 0), s=(4.0, 3.0, 4.0)), CV.CELIK.but(rough=0.7))
    ang = u * 0.5
    S.add(CYL, TRS((0, 2.35, 0), ry(ang), (3.97, 0.1, 3.97)), Mat(srgb((112, 98, 72)), 0.6, 0.0, pat="su", scale=0.6, cast=False))
    S.add(CYL, TRS((0, 3.6, 0), s=(0.12, 3.0, 0.12)), CV.CELIK)                                    # karistirici mili
    S.add(BOX, TRS((0, 5.2, 0), s=(9.5, 0.4, 0.8)), CV.SARI_BOYA)                                  # kopru
    rng = np.random.default_rng(2)
    for i in range(46):
        a = rng.uniform(0, 6.28) + ang * (0.4 + 0.6 * (i % 3))
        r = rng.uniform(0.6, 3.3)
        p = (math.cos(a) * r, 2.42 + rng.uniform(-0.03, 0.05), math.sin(a) * r)
        S.add(mesh_kaya(i % 6), TRS(p, ry(i + ang), s=0.06 + 0.12 * rng.uniform()), CV.CEVHER)
    for i in range(30):
        a = rng.uniform(0, 6.28) + ang * 1.3
        r = rng.uniform(0.3, 3.5)
        S.particle((math.cos(a) * r, 2.46, math.sin(a) * r), 0.18, (0.85, 0.8, 0.6, 0.25), kind=2)
    # kirici cikisi: dusen parcalar
    for i in range(10):
        ph = (u * 0.6 + i / 10) % 1.0
        S.add(mesh_kaya(i % 6), TRS((3.2 - ph * 0.6, 6.0 - ph * 3.6, -1.0 + 0.2 * math.sin(i)), ry(i), s=0.1), CV.CEVHER)
    S.add(BOX, TRS((4.2, 6.3, -1.0), rz(-0.35), (2.6, 0.2, 1.0)), CV.GRI_BOYA)
    S.light((0, 7, 3), 12, (1.0, 0.95, 0.85), 1.6)
    cam = path(v, [(0, (7.5, 9.5, 8.5), (0, 2.2, 0), 42), (S3["cokt"] - S3["once"], (6.0, 8.0, 7.0), (0, 2.2, 0), 40)], far=200, aperture=0.12)
    img = ciz(S, cam, u)
    steps = ["Kırma", "asitle çözme", "çöktürme", "kurutma"]
    ts = [S3["once"], S3["sonra"], S3["cokt"] - 0.5, S3["cokt"] + 0.6]
    a0 = fade(u, S3["once"] + 0.2, S3["once"] + 0.8)
    if a0 > 0:
        kutu(img, 260, 110, 1660, 190, a0)
        for i, s in enumerate(steps):
            label(img, s + (" →" if i < 3 else ""), 420 + i * 360, 150, a0 * fade(u, ts[i] + 0.2, ts[i] + 0.8), 40, AMBER if i == 1 else WHITE, F_B)
    cardl(img, ["Uranyumun %90-95'i alınır"], 960, 930, win(u, S3["yuzde"] + 0.4, S3["cokt"] + 0.2), 50, amber=True)
    etiket(img, "çoğunlukla sülfürik asit", 960, 260, win(u, S3["sonra"] + 1.2, S3["yuzde"] + 0.3), 34, CYAN)
    etiket(img, "+ molibden, vanadyum, demir, kurşun…", 960, 260, win(u, S3["asit"] + 0.5, S3["cokt"] + 0.2), 34, WHITE)
    return img


def depo_sahnesi(u, cam, acik_glow=0.0):
    S = Sahne()
    ortam_salon(S, sicak=True)
    S.shadow_box = ((0, 0.5, 0), 4.0)
    S.shadow_bias = 0.0008
    S.add(PLANE_HI, TRS((0, 0, 0), s=(40, 1, 40)), CV.ZEMIN_EPOKSI)
    CV.palet(S, TRS((0, 0, 0)))
    CV.varil(S, TRS((0, 0.14, 0)), acik=True, dolu=0.9)
    S.add(BOX, TRS((0.55, 0.15, 0.15), ry(0.4), (0.34, 0.012, 0.34)), CV.MAVI_BOYA)       # kapak yerde
    for j in range(3):
        for i in range(6):
            x = -1.6 + i * 1.35
            z = -1.6 - j * 1.5
            CV.palet(S, TRS((x, 0, z)))
            for (dx, dz) in ((-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)):
                CV.varil(S, TRS((x + dx, 0.14, z + dz)))
    S.light((0.4, 2.2, 1.2), 4.0, (1.0, 0.92, 0.8), 1.4)
    S.add(BOX, TRS((0, 3.2, -2), s=(14, 0.05, 0.4)), Mat((1, 1, 1), 0.5, emi=(1.4, 1.35, 1.25)))
    return ciz(S, cam, u)


def s3_varil(v, u):
    keys = [(0, (0.6, 1.55, 0.9), (0.0, 0.95, 0.0), 36), (S3["varil"] - S3["cokt"], (0.9, 1.45, 1.4), (0.0, 0.8, -0.3), 40),
            (S3["peki"] - S3["cokt"], (1.6, 1.8, 2.6), (-0.2, 0.7, -1.4), 44)]
    cam = path(v, keys, near=0.02, far=200, aperture=0.25)
    img = depo_sahnesi(u, cam)
    cardl(img, ["Sarı pasta (U3O8)"], 960, 150, fade(u, S3["ortaya"] + 0.8, S3["ortaya"] + 1.5), 56, amber=True)
    etiket(img, "sarımsı renkli uranyum oksit tozu", 960, 250, win(u, S3["ortaya"] + 1.6, S3["varil"] + 0.2), 36)
    etiket(img, "55 galonluk varil ≈ 208 L", 960, 250, fade(u, S3["varil"] + 0.5, S3["varil"] + 1.2), 40, WHITE, F_B)
    return img


def s3_atik(v, u):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, 0, 0), 150)
    at_ = sm((u - S3["peki"] - 1.0) / 5.0)
    tp = sm((u - S3["havuz"] - 3.0) / 3.0)
    su = sm((u - S3["havuz"] - 5.5) / 2.5)
    CV.atik_havuzu(S, np.eye(4), atik=at_, toprak=tp, su=su)
    import cevre
    S.add(("at_dag", lambda: cevre.m_ridge(2600, 120, 330, 51, 360, 420)), np.eye(4),
          Mat(tuple(c * 0.6 for c in srgb((150, 132, 112))), 1.0, pat="toprak", scale=0.004, cast=False))
    for k in range(2):
        CV.damperli(S, TRS((-60 + 50 * k + 3 * v, 0.2, -66), ry(math.pi / 2)), yuk=1.0 - k, wheel=v * 2)
    cam = path(v, [(0, (170, 85, 200), (0, -5, 0), 40), (D3, (130, 60, 165), (0, -5, 0), 40)], far=9000, aperture=0.04)
    img = ciz(S, cam, u)
    cardl(img, ["Atık: kaya malzemesinin neredeyse tamamı"], 960, 150, win(u, S3["peki"] + 2.0, S3["radyum"] + 0.2), 46)
    etiket(img, "uzun ömürlü radyoaktif maddeler (düşük yoğunluk) + ağır metaller", 960, 250, win(u, S3["atik"] + 0.5, S3["radyum"] + 0.2), 32, WHITE, F_SB, 1500)
    cardl(img, ["Atık: radyum → radon"], 960, 150, win(u, S3["radyum"] + 0.4, S3["yola"] + 0.2), 50, amber=True)
    etiket(img, "Astarlı havuz + toprak + su örtüsü", 960, 250, win(u, S3["havuz"] + 0.6, S3["yola"] + 0.2), 40, CYAN, F_B, 1400)
    for (p, s, t0) in (((-80, -2, 40), "plastik astar", S3["havuz"] + 1.0), ((10, -3, 0), "toprak tabakası", S3["havuz"] + 3.5),
                       ((40, -1, -20), "su", S3["havuz"] + 6.0)):
        x, y = proj(cam, p)
        etiket(img, s, x, y, win(u, t0, S3["yola"] + 0.2), 30)
    return img


def s3_yola(v, u):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, 0, 0), 30)
    degirmen_saha(S, u)
    x = -6 + 2.2 * max(0.0, v - 2.0)
    T0 = TRS((x, 0, 40))
    CV.romork(S, T0, wheel=-x / 0.5)
    for i in range(3):
        for (dz, dx) in ((-0.6, 0), (0.6, 0)):
            CV.palet(S, T0 @ TRS((-3.0 + i * 1.5 + dx, 1.35, dz)))
            for (a, b) in ((-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)):
                CV.varil(S, T0 @ TRS((-3.0 + i * 1.5 + a * 0.85, 1.49, dz + b * 0.85)))
    S.add(BOX, TRS((0, 0.05, 40), s=(400, 0.1, 9)), santral.ASFALT)
    cam = Cam((x - 14, 4.0, 58), (x, 2.0, 40), fov=42, far=9000, aperture=0.05)
    img = ciz(S, cam, u)
    cardl(img, ["Sıradaki durak: dönüştürme tesisi"], 960, 150, fade(v, 0.6, 1.3), 50, amber=True)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_degirmen), (S3["once"] - 0.3, s3_tank), (S3["cokt"] - 0.3, s3_varil), (S3["peki"] - 0.3, s3_atik),
                     (S3["yola"] - 0.3, s3_yola)], xf=1.0)


# ================================================================= SAHNE 4 · Donusturme
D4 = DURS[3]
S4 = dict(abd=at(3, "Enerji Bakanlığı'na göre Rusya"), burada=at(3, "Burada sarı"), neden=at(3, "Neden bu madde"),
          birinci=at(3, "Birincisi"), ikinci=at(3, "İkincisi"), gaz=at(3, "Kurula göre uranyum"), bes=at(3, "Beş gün"),
          sil=at(3, "Silindir, içindeki"), risk=at(3, "Kurula göre bu tesislerde"), krit=at(3, "Kritiklik ise"), ama=at(3, "Ama bu doğal"))


def donusum_saha(S, u):
    S.add(PLANE_HI, TRS((0, 0, 0), s=(6000, 1, 6000)), CV.CIM_K.but(col=srgb((110, 116, 78))))
    S.add(BOX, TRS((0, 0.04, 0), s=(180, 0.08, 120)), Mat(srgb((132, 128, 120)), 0.95, pat="beton", scale=0.2))
    santral.building(S, TRS((-40, 0, -30)), 40, 18, 26, santral.PANEL, windows=4, doors=1)
    santral.building(S, TRS((30, 0, -36)), 30, 26, 22, santral.PANEL_BEJ, windows=3)
    for i, x in enumerate((-10, 2, 14)):
        S.add(CYL, TRS((x, 14, -4), s=(2.6, 28, 2.6)), CV.BEYAZ_BOYA)                      # kule bicimli islem yapilari
        S.add(CYL, TRS((x, 28.6, -4), s=(2.9, 1.2, 2.9)), CV.GRI_BOYA)
    for i, x in enumerate((50, 64)):
        santral.tank(S, TRS((x, 0, 6)), 6, 10)
    CV.boru_koprusu(S, (-60, 0, 8), (70, 0, 8), n=4, h=7.0, r=0.3)
    CV.boru_koprusu(S, (-4, 0, -40), (-4, 0, 10), n=3, h=9.0, r=0.25)
    for k in range(6):
        CV.uf6_silindir(S, TRS((-60 + k * 5.5, 0.5, 34)))
        S.add(BOX, TRS((-60 + k * 5.5, 0.25, 34), s=(3.0, 0.5, 1.6)), CV.BETON)
    S.add(BOX, TRS((0, 0.05, 48), s=(400, 0.1, 9)), santral.ASFALT)


def s4_tesis(v, u):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, 0, 0), 110)
    donusum_saha(S, u)
    x = 40 - 4.0 * u
    CV.romork(S, TRS((x, 0, 48), ry(math.pi)), wheel=x / 0.5)
    cam = path(u, [(0, (150, 60, 170), (0, 8, 0), 40), (S4["burada"] + 1, (120, 40, 140), (0, 10, 0), 40)], far=9000, aperture=0.04)
    img = ciz(S, cam, u)
    cardl(img, ["Dönüştürme tesisi"], 960, 150, win(u, 0.5, S4["abd"] + 0.2), 54)
    cardl(img, ["Rusya ve Çin dışında 3 dönüştürme tesisi"], 960, 150, fade(u, S4["abd"] + 0.4, S4["abd"] + 1.0), 46, amber=True)
    etiket(img, "ABD · Kanada · Fransa", 960, 250, fade(u, S4["abd"] + 2.5, S4["abd"] + 3.2), 40, WHITE, F_B)
    return img


def s4_molekul(v, u):
    S = Sahne()
    atom_ortami(S)
    R = ry(u * 0.35) @ rx(0.5 + 0.1 * math.sin(u * 0.3))
    CV.uf6_molekul(S, (0, 0, 0), s=1.0, R=R)
    # ikinci plan: gaz halindeki baska molekuller (yavas suzulen)
    rng = np.random.default_rng(5)
    for i in range(10):
        c = rng.uniform([-14, -7, -18], [14, 7, -6])
        c = c + np.array([math.sin(u * 0.2 + i), math.cos(u * 0.17 + i * 2), 0]) * 1.2
        CV.uf6_molekul(S, tuple(c), s=0.55, R=ry(u * 0.5 + i) @ rx(i), alpha=1.0)
    atom.dust(S, u, n=100, R=30, a=0.12)
    cam = path(v, [(0, (0, 1.5, 11), (0, 0, 0), 40), (S4["gaz"] - S4["burada"], (2, 1, 9), (0, 0, 0), 40)], aperture=0.15, far=200)
    img = ciz(S, cam, u)
    cardl(img, ["Sarı pasta + flor → UF6"], 960, 150, fade(v, 0.6, 1.3), 52, amber=True)
    x, y = proj(cam, (0, 0, 0))
    etiket(img, "uranyum", x, y + 10, win(u, S4["burada"] + 2.0, S4["neden"] + 0.2), 32)
    x, y = proj(cam, tuple(R @ np.array([0, 1.9, 0])))
    etiket(img, "flor", x, y - 40, win(u, S4["burada"] + 2.6, S4["neden"] + 0.2), 32, (200, 230, 110))
    etiket(img, "Flor: tek izotop → ağırlık farkına karışmaz", 960, 930, win(u, S4["birinci"] + 0.4, S4["ikinci"] + 0.2), 40, WHITE, F_B, 1600)
    etiket(img, "UF6: uygun sıcaklıkta gaz", 960, 930, fade(u, S4["ikinci"] + 0.4, S4["ikinci"] + 1.0), 42, CYAN, F_B, 1600)
    return img


def s4_silindir(v, u):
    S = Sahne()
    ortam_salon(S)
    S.shadow_box = ((0, 1, 0), 4.0)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(40, 1, 40)), CV.ZEMIN_EPOKSI)
    t0 = S4["bes"] - S4["gaz"]
    kati = sm((v - t0) / 4.5)
    T0 = TRS((0, 0.45, 0))
    S.add(BOX, TRS((-1.2, 0.22, 0), s=(0.6, 0.44, 1.5)), CV.BETON)
    S.add(BOX, TRS((1.2, 0.22, 0), s=(0.6, 0.44, 1.5)), CV.BETON)
    CV.uf6_silindir(S, T0, kesit=1.0, kati=kati)
    # dolum hatti ve vana
    S.add(CYL_LO, align((2.05, 1.6, 0), (2.05, 3.5, 0), 0.06), CV.CELIK)
    S.add(CYL_LO, align((2.05, 3.5, 0), (4.5, 3.5, 0), 0.06), CV.CELIK)
    S.add(BOX, TRS((2.05, 2.3, 0), s=(0.2, 0.25, 0.2)), CV.SARI_BOYA)
    if v < t0:
        for i in range(14):
            ph = (u * 0.8 + i / 14) % 1.0
            S.particle((2.05 - 0.02 * math.sin(i), 3.4 - ph * 1.8, 0.0), 0.05, (0.75, 0.85, 1.0, 0.5 * (1 - fade(v, t0 - 1, t0))), add=True)
    S.light((0, 3, 2.5), 6, (1.0, 0.95, 0.9), 1.5)
    cam = path(v, [(0, (2.6, 2.6, 5.8), (0.0, 0.9, 0), 40), (D4, (1.8, 2.0, 5.0), (0, 0.9, 0), 38)], far=200, aperture=0.12)
    img = ciz(S, cam, u)
    a = fade(v, 0.4, 1.0)
    if a > 0:
        kutu(img, 330, 110, 1590, 190, a)
        for i, s in enumerate(["Gaz →", "sıvı →", "14 tonluk silindir"]):
            label(img, s, 530 + i * 380, 150, a * fade(v, 0.5 + i * 1.6, 1.1 + i * 1.6), 42, AMBER if i == 2 else WHITE, F_B)
    if v > t0 - 0.5:
        gun = min(5, int(max(0.0, v - t0) / 0.9) + 1)
        cardl(img, ["5 günde katılaşır"], 960, 930, win(u, S4["bes"] + 0.2, S4["sil"] + 0.3), 50, amber=True)
        etiket(img, "gün %d" % gun, 1500, 930, win(u, S4["bes"] + 0.2, S4["sil"] + 0.3), 44, WHITE, F_XB)
    return img


def s4_yol(v, u):
    S = Sahne()
    ortam_kurak(S)
    S.shadow_box = ((0, 0, 40), 60)
    donusum_saha(S, u)
    x = -30 + 2.4 * max(0.0, v - 1.5)
    T0 = TRS((x, 0, 48))
    CV.romork(S, T0, wheel=-x / 0.5)
    CV.uf6_silindir(S, T0 @ TRS((-1.0, 1.35, 0)))
    cam = path(v, [(0, (x - 4 - 16, 5, 66), (x - 2, 2, 48), 40), (D4, (x - 4, 9, 74), (x - 2, 2, 48), 42)], far=9000, aperture=0.05)
    img = ciz(S, cam, u)
    etiket(img, "Zenginleştirme tesisine", 960, 150, win(u, S4["sil"] + 0.4, S4["risk"] + 0.2), 44, WHITE, F_B)
    cardl(img, ["Risk: kimyasal (flor, hidroflorik asit)"], 960, 150, win(u, S4["risk"] + 0.4, S4["ama"] + 0.2), 46, amber=True)
    etiket(img, "Doğal uranyum → kritiklik yok", 960, 250, win(u, S4["krit"] + 0.4, S4["ama"] + 0.2), 40, CYAN, F_B)
    cardl(img, ["Önce: zenginleştirme"], 960, 150, fade(u, S4["ama"] + 0.6, S4["ama"] + 1.3), 50)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_tesis), (S4["burada"] - 0.3, s4_molekul), (S4["gaz"] - 0.3, s4_silindir), (S4["sil"] - 0.3, s4_yol)], xf=1.0)


# ================================================================= SAHNE 5 · Pirinc ayiklama: zenginlestirme
D5 = DURS[4]
S5 = dict(nrc=at(4, "Nükleer Düzenleme Kurulu'na göre madenden"), bin=at(4, "Bin tanelik"), iki=at(4, "İki tanenin"),
          ikisinde=at(4, "İkisinde de"), ama=at(4, "Ama uranyum"), fark=at(4, "Aradaki fark"), ticari=at(4, "Kurula göre ticari"),
          yani=at(4, "Yani bin"), renk=at(4, "Ama bu tanelerin"), kutle=at(4, "Enerji Bakanlığı'na göre iki"),
          ilk=at(4, "İlk ticari"), yuzler=at(4, "Kurula göre yüzlerce"), lazer=at(4, "Lazerle ayırma"),
          bugun=at(4, "Bugünkü yöntem"), agir=at(4, "Ağır moleküller"), biraz=at(4, "Biraz zenginleşen"),
          kaskad=at(4, "Santrifüjler hem"), on=at(4, "Bakanlığa göre santrifüj"), elek=at(4, "Aynı miktarda"),
          sonra=at(4, "Ayıklamadan sonra"), teh=at(4, "Kurula göre zenginleştirme"))


def s5_tepsi(v, u):
    keys = [(0, (0.5, 0.34, 0.26), (0.27, 0.0, -0.05), 32), (S5["iki"], (0.36, 0.17, 0.08), (0.27, 0.0, -0.05), 30)]
    cam = path(u, keys, near=0.004, far=20, aperture=0.4)
    img = masa_sahnesi(u, cam, tepsi=True, glow=0.45)
    a = win(u, S5["nrc"] + 1.0, S5["iki"] + 0.3)
    if a > 0:
        kutu(img, 420, 100, 1500, 200, a)
        label(img, "U-238 %99,3", 720, 150, a, 52, WHITE, F_XB)
        label(img, "U-235 %0,7", 1220, 150, a * fade(u, S5["nrc"] + 4.0, S5["nrc"] + 4.6), 52, AMBER, F_XB)
    cardl(img, ["1.000 tanede 7"], 960, 930, win(u, S5["bin"] + 0.3, S5["iki"] + 0.3), 56, amber=True)
    return img


def s5_cekirdek(v, u):
    S = Sahne()
    atom_ortami(S)
    a8, a5 = atom.get("U238"), atom.get("U235")
    atom.draw(S, a8.P, a8.isp, (-9, 0, 0), 0.85, R=ry(u * 0.2))
    atom.draw(S, a5.P, a5.isp, (9, 0, 0), 0.85, R=ry(-u * 0.2))
    atom.dust(S, u, n=120, R=40, a=0.14)
    cam = path(v, [(0, (0, 2, 42), (0, 0, 0), 40), (12, (0, 1, 36), (0, 0, 0), 40)], aperture=0.12, far=300)
    img = ciz(S, cam, u)
    x8, _ = proj(cam, (-9, 0, 0))
    x5, _ = proj(cam, (9, 0, 0))
    label(img, "U-238", x8, 160, fade(v, 0.4, 1.0), 64, WHITE, F_XB)
    label(img, "U-235", x5, 160, fade(v, 0.4, 1.0), 64, AMBER, F_XB)
    a = fade(u, S5["ikisinde"] + 0.3, S5["ikisinde"] + 0.9)
    etiket(img, "92 proton", x8, 860, a, 40, (255, 140, 100), F_B)
    etiket(img, "92 proton", x5, 860, a, 40, (255, 140, 100), F_B)
    b = fade(u, S5["ama"] + 0.6, S5["ama"] + 1.2)
    etiket(img, "146 nötron", x8, 940, b, 40, (170, 200, 240), F_B)
    etiket(img, "143 nötron", x5, 940, b * fade(u, S5["ama"] + 2.0, S5["ama"] + 2.6), 40, (170, 200, 240), F_B)
    cardl(img, ["fark: 3 nötron"], 960, 540, fade(u, S5["fark"] + 0.2, S5["fark"] + 0.8), 50, amber=True)
    return img


def s5_tepsi2(v, u):
    keys = [(0, (0.4, 0.28, 0.2), (0.27, 0.0, -0.05), 32), (S5["ilk"] - S5["ticari"], (0.34, 0.2, 0.12), (0.27, 0.0, -0.05), 30)]
    cam = path(v, keys, near=0.004, far=20, aperture=0.35)
    k = sm((u - S5["yani"] - 0.5) / 3.5)
    n = int(round(7 + (40 - 7) * k))
    img = masa_sahnesi(u, cam, tepsi=True, n_amber=n, glow=0.4)
    cardl(img, ["Yakıt: %3-5"], 960, 150, fade(v, 0.5, 1.2), 54, amber=True)
    etiket(img, "1.000 tanede 7 → 30-50", 960, 250, fade(u, S5["yani"] + 0.3, S5["yani"] + 1.0), 42, WHITE, F_B)
    etiket(img, "amber: %d" % n, 1500, 930, win(u, S5["yani"] + 0.3, S5["renk"] + 0.2), 40, AMBER, F_XB)
    cardl(img, ["Kütle farkı ≈ %1 · ayıklama: hafif / ağır"], 960, 930, fade(u, S5["kutle"] + 0.4, S5["kutle"] + 1.1), 44)
    return img


def s5_difuzyon(v, u):
    S = Sahne()
    atom_ortami(S)
    S.fog = (0.01, 0.0, -1000, 0.8)
    for k, x in enumerate((-6.0, 2.0, 10.0)):
        S.add(BOX, TRS((x, 0, 0), s=(0.25, 12, 12)), Mat(srgb((120, 130, 140)), 0.6, 0.3, pat="kafes", scale=6.0, alpha=0.55))
    rng = np.random.default_rng(8)
    for i in range(60):
        light = i % 7 == 0
        sp = (1.0 if not light else 1.15) * 0.9
        ph = (u * 0.12 * sp + rng.uniform()) % 1.0
        x = -14 + ph * 30
        y, z = rng.uniform(-5, 5), rng.uniform(-5, 5)
        y += math.sin(u * 2 + i) * 0.3
        for bx in (-6.0, 2.0, 10.0):
            if abs(x - bx) < 0.5:
                y *= 0.8
        S.add(SPH, TRS((x, y, z), s=0.38), CV.U235_MOL if light else CV.U238_MOL)
        S.particle((x - 0.6, y, z), 0.9, (1.0, 0.7, 0.3, 0.25) if light else (0.5, 0.7, 1.0, 0.18), add=True)
    atom.dust(S, u, n=80, R=30, a=0.1)
    cam = path(v, [(0, (-12, 6, 22), (2, 0, 0), 42), (16, (-6, 4, 18), (4, 0, 0), 42)], aperture=0.12, far=300)
    img = ciz(S, cam, u)
    cardl(img, ["Gaz difüzyonu"], 960, 150, fade(v, 0.4, 1.0), 54)
    etiket(img, "hafif moleküller zardan biraz daha hızlı geçer", 960, 250, win(u, S5["ilk"] + 2.0, S5["lazer"] + 0.2), 36, WHITE, F_SB, 1400)
    etiket(img, "yüzlerce zar · çok elektrik · eskidi", 960, 930, fade(u, S5["yuzler"] + 0.4, S5["yuzler"] + 1.1), 42, AMBER, F_B, 1400)
    etiket(img, "Lazerle ayırma: geliştiriliyor, ABD'de çalışan tesis yok", 960, 250, fade(u, S5["lazer"] + 0.4, S5["lazer"] + 1.1), 36, CYAN, F_SB, 1500)
    return img


def s5_salon(v, u):
    S = Sahne()
    ortam_salon(S)
    S.shadow_box = ((0, 2, -12), 22)
    CV.santrifuj_salonu(S, t=u)
    santral.human(S, TRS((1.0, 0, 1.9), ry(-0.4)), col=(0.9, 0.9, 0.92), helmet=(0.95, 0.85, 0.2), walk=0)
    cam = path(v, [(0, (-11, 1.7, 5.0), (6, 2.4, -6), 52), (S5["agir"] - S5["bugun"], (-6, 2.2, 4.6), (8, 2.4, -8), 50)], far=300, aperture=0.08)
    img = ciz(S, cam, u)
    cardl(img, ["Gaz santrifüjü"], 960, 150, fade(v, 0.4, 1.0), 56, amber=True)
    etiket(img, "UF6 gazı çok yüksek hızla döndürülür", 960, 250, fade(u, S5["bugun"] + 2.0, S5["bugun"] + 2.7), 38, WHITE, F_SB, 1400)
    return img


def s5_kesit(v, u):
    """tek santrifujun kesiti: donen rotor; agir (gri-mavi) duvara, hafif (amber) merkeze."""
    S = Sahne()
    ortam_salon(S)
    S.bg = (0.012, 0.016, 0.022)
    S.shadow = False
    Hr, Rr = 6.0, 1.3
    import yakit as Y
    S.add(("rotor_kes", lambda: Y.m_arc_tube(1.0, 0.97, 0, 2 * math.pi - math.pi * 0.9, 64)),
          TRS((0, Hr / 2, 0), ry(math.pi * 0.5 + math.pi * 0.45), (Rr, Hr, Rr)), CV.CELIK.but(rough=0.55))
    S.add(("rotor_kes2", lambda: Y.m_arc_tube(1.0, 0.985, 0, 2 * math.pi - math.pi * 0.9, 64)),
          TRS((0, Hr / 2, 0), ry(math.pi * 0.5 + math.pi * 0.45), (Rr * 1.25, Hr * 1.04, Rr * 1.25)), CV.BEYAZ_BOYA.but(alpha=1.0))
    S.add(CYL, TRS((0, -0.1, 0), s=(Rr * 1.3, 0.2, Rr * 1.3)), CV.CELIK_K)
    for (y, nm) in ((Hr * 0.88, 0), (Hr * 0.12, 1)):
        S.add(CYL_LO, align((0, y, 0), (Rr * 0.85, y, 0), 0.05), CV.CELIK)              # alma borulari (scoop)
    S.add(CYL_LO, align((0, Hr * 0.5, 0), (0, Hr + 1.2, 0), 0.05), CV.CELIK)              # besleme
    sep = fade(u, S5["agir"] - 0.5, S5["agir"] + 3.0)
    rng = np.random.default_rng(12)
    w = 4.0
    for i in range(170):
        light = i % 6 == 0
        r0 = rng.uniform(0.15, 0.95)
        r_t = (rng.uniform(0.15, 0.5) if light else rng.uniform(0.72, 0.96))
        r = (r0 * (1 - sep) + r_t * sep) * Rr
        a = rng.uniform(0, 6.28) + u * w
        y = rng.uniform(0.3, Hr - 0.3)
        p = (math.cos(a) * r, y, math.sin(a) * r)
        if math.sin(a) > 0.5 and math.cos(a) > -0.2:      # kesik bolgede (kameraya bakan yari) gosterme yok -> hepsini goster
            pass
        S.add(SPH_LO, TRS(p, s=0.05), CV.U235_MOL if light else CV.U238_MOL)
    S.light((2, Hr, 4), 8, (0.9, 0.95, 1.0), 1.4)
    cam = path(v, [(0, (2.6, 5.6, 7.8), (0, 3.0, 0), 42), (S5["biraz"] - S5["agir"], (3.0, 4.6, 7.0), (0, 3.0, 0), 42)], far=200, aperture=0.1)
    img = ciz(S, cam, u)
    a = fade(v, 0.5, 1.2)
    etiket(img, "ağır → duvara", 470, 420, a, 44, (170, 200, 240), F_B)
    etiket(img, "hafif → merkeze", 1450, 420, a * fade(v, 1.5, 2.1), 44, AMBER, F_B)
    return img


def s5_kaskad(v, u):
    """kademeler: soldan saga 5 kademe; zenginlesen akis bir ust kademeye (saga), fakirlesen bir alta (sola)."""
    S = Sahne()
    ortam_salon(S)
    S.shadow_box = ((0, 2, 0), 9)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(60, 1, 60)), CV.ZEMIN_EPOKSI)
    xs = [-6, -3, 0, 3, 6]
    for k, x in enumerate(xs):
        n = (2, 3, 4, 3, 2)[k]
        for j in range(n):
            CV.santrifuj(S, TRS((x, 0, (j - (n - 1) / 2) * 0.8)), isik=1.0)
        S.add(CYL_LO, align((x, 5.0, -2), (x, 5.0, 2), 0.06), CV.CELIK)
    for k in range(4):
        S.add(CYL_LO, align((xs[k], 5.5, 0.3), (xs[k + 1], 5.5, 0.3), 0.05), CV.SARI_BOYA)
        S.add(CYL_LO, align((xs[k + 1], 5.25, -0.3), (xs[k], 5.25, -0.3), 0.05), CV.GRI_BOYA)
        for i in range(8):
            ph = (u * 0.35 + i / 8 + k * 0.13) % 1.0
            p = np.array([xs[k] + 3 * ph, 5.5, 0.3])
            S.particle(tuple(p), 0.22, (1.0, 0.7, 0.25, 0.85), add=True)
            q = np.array([xs[k + 1] - 3 * ph, 5.25, -0.3])
            S.particle(tuple(q), 0.2, (0.5, 0.7, 1.0, 0.7), add=True)
    S.light((0, 7, 4), 14, (1, 1, 1), 1.0)
    cam = path(v, [(0, (0, 6.5, 13), (0, 3.6, 0), 46), (S5["sonra"] - S5["biraz"], (4, 5.5, 12), (0, 3.6, 0), 46)], far=300, aperture=0.08)
    img = ciz(S, cam, u)
    etiket(img, "Üst kademe: zenginleşen →", 1350, 150, fade(v, 0.5, 1.1), 40, AMBER, F_B, 900)
    etiket(img, "← alt kademe: fakirleşen", 570, 150, fade(v, 1.4, 2.0), 40, (170, 200, 240), F_B, 900)
    etiket(img, "Kaskad: seri + paralel", 960, 250, fade(u, S5["kaskad"] + 0.5, S5["kaskad"] + 1.2), 40, WHITE, F_B)
    cardl(img, ["10-20 kademe (difüzyonda 1.000+)"], 960, 930, win(u, S5["on"] + 0.4, S5["elek"] + 0.3), 48, amber=True)
    cardl(img, ["Elektrik: difüzyonun ≈ %5'i"], 960, 930, fade(u, S5["elek"] + 0.5, S5["elek"] + 1.2), 48, amber=True)
    return img


def s5_iki(v, u):
    keys = [(0, (0.4, 0.3, 0.22), (0.27, 0.0, -0.05), 32), (D5, (0.33, 0.22, 0.14), (0.27, 0.0, -0.05), 30)]
    cam = path(v, keys, near=0.004, far=20, aperture=0.35)
    tp = sm((v - 0.5) / 4.0)
    img = masa_sahnesi(u, cam, tepsi=True, n_amber=40, glow=0.35, toplu=tp)
    x, y = proj(cam, (0.27 + 0.06, 0.02, -0.05))
    etiket(img, "zenginleştirilmiş", x + 120, y - 150, fade(v, 3.5, 4.2), 38, AMBER, F_B)
    x, y = proj(cam, (0.27 - 0.035, 0.0, -0.05))
    etiket(img, "fakirleştirilmiş", x - 220, y - 250, fade(v, 4.2, 4.9), 38, (200, 210, 225), F_B)
    cardl(img, ["Tehlikeler: UF6 (kimyasal) · kritiklik"], 960, 150, fade(u, S5["teh"] + 0.4, S5["teh"] + 1.1), 46, amber=True)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_tepsi), (S5["iki"] - 0.3, s5_cekirdek), (S5["ticari"] - 0.3, s5_tepsi2), (S5["ilk"] - 0.3, s5_difuzyon),
                     (S5["bugun"] - 0.3, s5_salon), (S5["agir"] - 0.5, s5_kesit), (S5["biraz"] - 0.3, s5_kaskad),
                     (S5["sonra"] - 0.3, s5_iki)], xf=1.0)


# ================================================================= SAHNE 6 · Tozdan demete
D6 = DURS[5]
S6 = dict(nrc=at(5, "Nükleer Düzenleme Kurulu'na göre burada"), toz=at(5, "Toz preslenerek"), enerji=at(5, "Enerji Bakanlığı'na göre peletler"),
          bu=at(5, "Bu, yaklaşık"), pisen=at(5, "Pişen toz"), olcu=at(5, "Bakanlığa göre peletlerin"), kurul=at(5, "Kurulun el kitabına"),
          tupler=at(5, "Bu tüpler"), tup=at(5, "Tüp peletlerle"), artik=at(5, "Artık bu"), cubuk=at(5, "Çubuklar bir araya"),
          ara=at(5, "Ara ızgaralar"), iki64=at(5, "Kurula göre bir demette"), kesit=at(5, "Böyle bir demetin"),
          pwr=at(5, "Bakanlığa göre en yaygın"), dikkat=at(5, "Bu tesislerde"), krit=at(5, "Bakanlığa göre kritikliği"), halk=at(5, "Kurula göre bu tesislerin"))


def uretim_salonu(S, u, pres_z=0.0, pelet_kay=0.0):
    ortam_salon(S)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(60, 1, 60)), CV.ZEMIN_EPOKSI)
    S.add(BOX, TRS((0, 4.5, -6), s=(30, 9, 0.2)), CV.GRI_BOYA.but(rough=0.9))
    for x in (-6, 0, 6):
        S.add(BOX, TRS((x, 7.5, -1), s=(2.0, 0.06, 0.4)), Mat((1, 1, 1), 0.5, emi=(1.8, 1.8, 1.7)))


def s6_toz(v, u):
    S = Sahne()
    uretim_salonu(S, u)
    S.shadow_box = ((0, 1.5, 0), 6)
    CV.uf6_silindir(S, TRS((-3.2, 0.5, -1.5)))
    S.add(BOX, TRS((-3.2, 0.25, -1.5), s=(3.0, 0.5, 1.6)), CV.BETON)
    for (x, z) in ((-5.0, -2.5), (-1.4, -2.5), (-5.0, -0.5), (-1.4, -0.5)):              # isitma istasyonu cercevesi
        S.add(BOX, TRS((x, 1.2, z), s=(0.12, 2.4, 0.12)), CV.SARI_BOYA)
    for z in (-2.5, -0.5):
        S.add(BOX, TRS((-3.2, 2.4, z), s=(3.72, 0.12, 0.12)), CV.SARI_BOYA)
    S.add(CYL_LO, align((-1.2, 1.6, -1.5), (0.6, 3.2, -1.5), 0.08), CV.CELIK)
    # hazne (huni) ve dusen toz
    S.add(mesh("huni", lambda: m_lathe([(0.12, 0.0), (1.0, 1.0), (1.0, 1.6), (0.96, 1.6), (0.96, 1.0), (0.1, 0.0)], 40, smooth=False)),
          TRS((1.0, 1.4, 0), s=(0.7, 1.0, 0.7)), CV.CELIK)
    S.add(mesh("toz_yigin", lambda: m_lathe([(1.0, 0.0), (0.0, 0.6)], 40)), TRS((1.0, 2.3, 0), s=(0.62, 0.8, 0.62)), CV.UO2_TOZ)
    for i in range(30):
        ph = (u * 1.2 + i / 30) % 1.0
        S.particle((1.0 + 0.02 * math.sin(i * 3), 1.4 - ph * 0.9, 0.02 * math.cos(i * 5)), 0.03, (0.05, 0.05, 0.05, 0.7), kind=1, seed=i)
    S.add(CYL, TRS((1.0, 0.3, 0), s=(0.35, 0.6, 0.35)), CV.CELIK.but(rough=0.6))
    for (x, z) in ((0.5, 0.5), (1.5, 0.5), (0.5, -0.5), (1.5, -0.5)):
        S.add(CYL_LO, align((x, 0, z), (x * 0.9 + 0.1, 1.5, z * 0.8), 0.04), CV.CELIK_K)
    cam = path(v, [(0, (6.5, 3.4, 7.5), (-1.2, 1.4, -0.8), 42), (S6["toz"], (5.2, 2.8, 6.2), (-0.6, 1.3, -0.6), 40)], far=200, aperture=0.08)
    img = ciz(S, cam, u)
    a = fade(v, 0.5, 1.1)
    if a > 0:
        kutu(img, 450, 110, 1470, 190, a)
        for i, s in enumerate(["UF6 →", "gaz →", "UO2 tozu"]):
            label(img, s, 640 + i * 320, 150, a * fade(u, 0.5 + i * 1.5 + (S6["nrc"] if i else 0), 1.1 + i * 1.5 + (S6["nrc"] if i else 0)), 44, AMBER if i == 2 else WHITE, F_B)
    return img


def pelet_bandi(S, u, x0, x1, z=0.0, y=0.9, n=26, hiz=0.12, mat=None, glow_fn=None):
    S.add(BOX, TRS(((x0 + x1) / 2, y - 0.03, z), s=(abs(x1 - x0), 0.04, 0.12)), Mat(srgb((40, 40, 42)), 0.85))
    for k in range(int(abs(x1 - x0) / 0.5) + 1):
        xx = min(x0, x1) + k * 0.5
        S.add(BOX, TRS((xx, (y - 0.05) / 2, z), s=(0.04, y - 0.05, 0.04)), CV.CELIK_K)
    S.add(BOX, TRS(((x0 + x1) / 2, y - 0.07, z), s=(abs(x1 - x0), 0.03, 0.16)), CV.CELIK_K)
    for i in range(n):
        f = (i / n + u * hiz) % 1.0
        x = x0 + (x1 - x0) * f
        m = mat or CV.SERAMIK_PEL
        if glow_fn is not None:
            g = glow_fn(x)
            if g > 0.01:
                m = m.but(emi=(1.0 * g, 0.36 * g, 0.07 * g))
        yakit.pellet(S, (x, y + yakit.PEL_H / 2, z), mat=m)


def s6_pres(v, u):
    S = Sahne()
    uretim_salonu(S, u)
    S.shadow_box = ((0, 0.8, 0), 1.5)
    S.shadow_bias = 0.0006
    ph = (u * 0.9) % 1.0
    z = sm(ph / 0.4) if ph < 0.4 else (1 - sm((ph - 0.4) / 0.3) if ph < 0.7 else 0.0)
    CV.pres(S, TRS((0, 0.48, 0)), zimba=z)
    S.add(BOX, TRS((0, 0.24, 0), s=(0.9, 0.48, 0.5)), CV.GRI_BOYA)
    pelet_bandi(S, u, 0.3, 1.6, y=0.92, mat=CV.YESIL_PEL)
    S.add(SPH_LO, TRS((0, 0.92, 0), s=(0.03, 0.01, 0.03)), CV.UO2_TOZ)
    cam = path(v, [(0, (2.9, 2.0, 3.3), (0.6, 0.8, 0), 38), (S6["enerji"] - S6["toz"], (2.4, 1.7, 2.7), (0.7, 0.85, 0), 36)], near=0.02, far=100, aperture=0.12)
    img = ciz(S, cam, u)
    cardl(img, ["Pres → pelet"], 960, 150, fade(v, 0.4, 1.0), 54, amber=True)
    etiket(img, "henüz pişmemiş (ham) peletler", 960, 930, fade(v, 1.6, 2.2), 36)
    return img


def s6_firin(v, u):
    S = Sahne()
    uretim_salonu(S, u)
    S.shadow_box = ((0, 0.8, 0), 3.0)
    CV.firin(S, TRS((0, 0, 0), ry(math.pi / 2)), L=3.2, sic=1.0)
    gl = lambda x: max(0.0, 1.0 - abs(x - 1.75) / 0.35) * 0.6 if x > 1.6 else 0.0
    pelet_bandi(S, u, -2.8, -1.7, y=0.62, mat=CV.YESIL_PEL, n=12, hiz=0.1)
    pelet_bandi(S, u, 1.62, 3.0, y=0.62, n=14, hiz=0.1, glow_fn=lambda x: max(0.0, 1 - (x - 1.62) / 0.4) * 0.5)
    S.light((1.75, 0.7, 0.2), 0.6, (1.0, 0.55, 0.2), 1.2)
    cam = path(v, [(0, (3.6, 1.6, 2.6), (0.5, 0.7, 0), 40), (S6["olcu"] - S6["enerji"], (3.0, 1.2, 1.6), (1.4, 0.65, 0), 36)], near=0.02, far=100, aperture=0.2)
    img = ciz(S, cam, u)
    cardl(img, ["Pişirme > 2.550 °F (≈ 1.400 °C)"], 960, 150, fade(v, 0.5, 1.2), 50, amber=True)
    etiket(img, "toz → sert seramik", 960, 930, fade(u, S6["pisen"] + 0.3, S6["pisen"] + 1.0), 42, WHITE, F_B)
    return img


def s6_olcum(v, u):
    S = Sahne()
    ortam_masa(S)
    S.bg = (0.02, 0.022, 0.026)
    S.shadow_box = ((0, 0.01, 0), 0.06)
    S.add(BOX, TRS((0, -0.01, 0), s=(0.4, 0.02, 0.3)), Mat(srgb((40, 44, 50)), 0.9))
    for i in range(5):
        yakit.pellet(S, (-0.03 + i * 0.012, yakit.PEL_H / 2, 0.01 * (i % 2)), mat=CV.SERAMIK_PEL)
    yakit.pellet(S, (0.0, yakit.PEL_H / 2, -0.03), mat=CV.SERAMIK_PEL)
    for sx in (-1, 1):                     # mastar cenesi
        S.add(BOX, TRS((sx * (yakit.PEL_R + 0.0015), 0.006, -0.03), s=(0.002, 0.012, 0.012)), CV.CELIK)
    S.add(BOX, TRS((0, 0.014, -0.03), s=(0.03, 0.002, 0.012)), CV.CELIK)
    cam = path(v, [(0, (0.05, 0.05, 0.06), (0.0, 0.004, -0.015), 34), (S6["kurul"] - S6["olcu"], (0.04, 0.035, 0.045), (0.0, 0.004, -0.02), 30)],
               near=0.002, far=5, aperture=0.4)
    img = ciz(S, cam, u)
    cardl(img, ["Ölçüler hassas denetlenir"], 960, 150, fade(v, 0.4, 1.0), 52, amber=True)
    x0, y0 = proj(cam, (-yakit.PEL_R, yakit.PEL_H + 0.002, -0.03))
    x1, y1 = proj(cam, (yakit.PEL_R, yakit.PEL_H + 0.002, -0.03))
    a = fade(v, 1.0, 1.6)
    if a > 0:
        o = img.copy()
        cv2.line(o, (int(x0 * OL), int(y0 * OL)), (int(x1 * OL), int(y1 * OL)), CYAN, max(2, int(3 * OL)), cv2.LINE_AA)
        for (xx, yy) in ((x0, y0), (x1, y1)):
            cv2.line(o, (int(xx * OL), int((yy - 14) * OL)), (int(xx * OL), int((yy + 14) * OL)), CYAN, max(2, int(3 * OL)), cv2.LINE_AA)
        cv2.addWeighted(o, a, img, 1 - a, 0, img)
    etiket(img, "tutarlı yakıt özellikleri", 960, 930, fade(v, 2.5, 3.1), 38)
    return img


def s6_cubuk(v, u):
    S = Sahne()
    ortam_salon(S)
    S.bg = (0.02, 0.022, 0.026)
    S.shadow_box = ((0, 0.12, 0), 0.25)
    S.shadow_bias = 0.0004
    S.add(BOX, TRS((0, -0.006, 0), s=(1.2, 0.012, 0.4)), Mat(srgb((48, 52, 58)), 0.9))
    R = rz(-math.pi / 2)                        # cubuk yatay: +x boyunca
    T0 = TRS((-0.12, yakit.ROD_R + 0.001, 0), R)
    n_in = int(clamp01((v - 0.5) / 7.0) * 22)
    yakit.fuel_rod_cut(S, T0, n_pel=n_in, cut=1.0, show_spring=v > 8.5)
    # bekleyen peletler (sirada, tupe dogru kayar)
    for i in range(22 - n_in):
        x = -0.12 - 0.012 - i * yakit.PEL_H * 1.05
        yakit.pellet(S, (x, yakit.ROD_R + 0.001, 0.0), R=R, mat=CV.SERAMIK_PEL)
    t_tapa = S6["tup"] - S6["kurul"] + 2.5
    plug = clamp01((v - t_tapa) / 1.0)
    L = 22 * yakit.PEL_H + 0.2
    S.add(CYL, TRS((-0.12 + L + 0.012 - 0.01 * (1 - plug) * 3, yakit.ROD_R + 0.001, 0), R, (yakit.ROD_R, 0.016, yakit.ROD_R)), yakit.ZIRK)
    w = win(v, t_tapa + 1.0, t_tapa + 2.6, 0.2)
    if w > 0:
        p = (-0.12 + L + 0.004, yakit.ROD_R + 0.001, 0.0)
        S.particle(p, 0.006, (0.75, 0.85, 1.0, 0.9 * w), add=True)
        S.light(p, 0.08, (0.7, 0.85, 1.0), 1.5 * w)
    cx = -0.06 + 0.12 * sm(v / max(1.0, S6["cubuk"] - S6["kurul"]))
    cam = Cam((cx + 0.05, 0.07, 0.13), (cx + 0.02, 0.004, 0.0), fov=34, near=0.003, far=10, aperture=0.35)
    img = ciz(S, cam, u)
    cardl(img, ["≈ 3,7 m zirkonyum alaşımı tüp"], 960, 150, fade(v, 0.4, 1.0), 50, amber=True)
    etiket(img, "yakıt kılıfı", 960, 250, win(u, S6["tupler"] + 0.4, S6["tup"] + 0.2), 38)
    etiket(img, "helyum · kaynaklı tapa", 960, 250, fade(u, S6["tup"] + 0.6, S6["tup"] + 1.2), 38, CYAN, F_B)
    etiket(img, "Yakıt çubuğu", 960, 930, fade(u, S6["artik"] + 0.3, S6["artik"] + 0.9), 46, WHITE, F_XB)
    return img


def s6_demet(v, u):
    S = Sahne()
    ortam_salon(S)
    S.bg = (0.02, 0.022, 0.026)
    S.shadow_box = ((0, 2.0, 0), 2.4)
    S.add(PLANE_HI, TRS((0, 0, 0), s=(30, 1, 30)), CV.ZEMIN_EPOKSI)
    yakit.assembly(S, np.eye(4))
    S.light((1, 3.5, 1.5), 6, (1, 0.97, 0.92), 0.9)
    S.light((0.8, 1.0, 1.2), 4, (1, 0.97, 0.92), 0.7)
    k = sm(v / max(1.0, S6["pwr"] - S6["cubuk"]))
    cam = Cam((0.9 - 0.2 * k, 0.6 + 3.2 * k, 1.35 - 0.1 * k), (0.0, 0.5 + 3.3 * k, 0.0), fov=42, near=0.01, far=200, aperture=0.15)
    img = ciz(S, cam, u)
    cardl(img, ["17 × 17 · en çok 264 çubuk"], 960, 150, win(u, S6["cubuk"] + 0.5, S6["pwr"] + 0.2), 50, amber=True)
    etiket(img, "ara ızgaralar: yaylı metal · su serbestçe akar", 960, 250, win(u, S6["ara"] + 0.4, S6["iki64"] + 0.3), 36, WHITE, F_SB, 1500)
    etiket(img, "Kesit ≈ 13-23 cm · boy ≈ 3,7-4,3 m", 960, 930, win(u, S6["kesit"] + 0.4, S6["pwr"] + 0.2), 40, CYAN, F_B, 1400)
    return img


def s6_cekirdek(v, u):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.8, 0.5, 0.25))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env = 0.75, 0.5
    S.exposure = 1.0
    S.shadow_box = ((0, 4, 0), 7.0)
    old = yakit.REAKTOR_CELIK
    yakit.REAKTOR_CELIK = yakit.REAKTOR_CELIK.but(rough=0.78)
    try:
        yakit.vessel(S, TRS((0, 0, 0)), cut=1.0, head=False)
    finally:
        yakit.REAKTOR_CELIK = old
    yakit.core(S, TRS((0, 1.6, 0)), lod=1, glow=0.0)
    S.add(BOX, TRS((0, -2.65, 0), s=(30, 0.1, 30)), Mat(srgb((92, 92, 90)), 0.95, 0.0, pat="beton", scale=0.4))
    S.light((0, 7.0, 2.5), 6.0, (0.6, 0.8, 1.0), 0.8)
    cam = path(v, [(0, (5.5, 14.0, 12.0), (0, 4.5, 0), 40), (D6, (7.5, 12.0, 13.0), (0, 4.0, 0), 42)], far=300, aperture=0.08)
    img = ciz(S, cam, u)
    cardl(img, ["PWR: 150-200 yakıt demeti"], 960, 150, win(u, S6["pwr"] + 0.4, S6["dikkat"] + 0.3), 50, amber=True)
    cardl(img, ["Kritiklik: kap boyutu ve biçimi özenle seçilir"], 960, 150, win(u, S6["krit"] + 0.3, D6 + 5), 44)
    etiket(img, "Halk için risk: genel olarak düşük", 960, 250, fade(u, S6["halk"] + 0.4, S6["halk"] + 1.1), 38, CYAN, F_B)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_toz), (S6["toz"] - 0.3, s6_pres), (S6["enerji"] - 0.3, s6_firin), (S6["olcu"] - 0.3, s6_olcum),
                     (S6["kurul"] - 0.3, s6_cubuk), (S6["cubuk"] - 0.3, s6_demet), (S6["pwr"] - 0.3, s6_cekirdek)], xf=1.0)


# ================================================================= SAHNE 7 · Ozet
D7 = DURS[6]
S7 = dict(bir=at(6, "Bir: uranyum"), iki=at(6, "İki: değirmende"), uc=at(6, "Üç: sarı"), dort=at(6, "Dört: santrifüj"),
          bes=at(6, "Beş: zenginleştirilmiş"), simdi=at(6, "Şimdi bu demetler"), sonraki=at(6, "Bir sonraki"), sence=at(6, "Sence pirinç"))
ITEMS = ["1 · Maden: açık ocak · yeraltı · yerinde çözme", "2 · Değirmen: sarı pasta", "3 · Dönüştürme: UF6",
         "4 · Zenginleştirme: %0,7 → %3-5", "5 · Yakıt üretimi: toz → pelet → çubuk → demet"]


def s7_ozet(v, u):
    keys = [(0, (0.2, 0.09, 0.22), (0.02, 0.006, 0.0), 32), (40, (0.16, 0.07, 0.18), (0.02, 0.006, 0.0), 30)]
    cam = path(v, keys, near=0.004, far=20, aperture=0.5)
    img = masa_sahnesi(u, cam)
    img = dim(img, fade(u, S7["bir"] - 1.0, S7["bir"]) * 0.8)
    ts = [S7["bir"], S7["iki"], S7["uc"], S7["dort"], S7["bes"]]
    kutu(img, 140, 230, 1780, 790, fade(u, S7["bir"] - 0.6, S7["bir"]), op=0.6)
    for i, it in enumerate(ITEMS):
        a = fade(u, ts[i] - 0.2, ts[i] + 0.5)
        hl = win(u, ts[i] - 0.2, (ts[i + 1] if i < 4 else S7["simdi"]) + 0.2)
        label(img, it, 960, 300 + i * 105, a * (0.55 + 0.45 * hl), 50, AMBER if hl > 0.5 else WHITE, F_B, 1600)
    return img


def ortam_su(S, dens=0.35, caus=0.5, cscale=6.0):
    S.bg = (0.0, 0.025, 0.045)
    S.sun_dir = norm((0.15, 1.0, 0.25))
    S.sun_col = (0.8, 1.05, 1.2)
    S.sky_zen = (0.05, 0.2, 0.3)
    S.sky_hor = (0.03, 0.12, 0.2)
    S.gnd = (0.01, 0.04, 0.06)
    S.sun_disk = 0.0
    S.fog = (dens, 0.0, -1000, 0.93)
    S.fog_col = (0.006, 0.05, 0.08)
    S.caus = (caus * 0.35, cscale * 1.8, 0.35, 100.0)
    S.amb = 0.8
    S.env = 0.45
    S.exposure = 1.1
    S.bloom = 0.35
    S.bloom_th = 1.6


def s7_su(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.2, cscale=10)
    S.shadow_box = ((0, 3.5, 0), 0.7)
    S.shadow_bias = 0.0006
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0, -0.217), (-0.217, -0.217), (0.217, -0.217), (0.217, 0)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=-1)
    rng = np.random.default_rng(2)
    for i in range(30):
        b = rng.uniform(-1, 1, 3) * 0.35
        p = np.array([b[0], 3.9 + ((b[1] + u * 0.04 + 0.35) % 0.7) - 0.35, b[2]])
        S.particle(tuple(p), 0.003, (0.7, 0.9, 1.0, 0.35), kind=2)
    S.light((0.3, 4.4, 0.5), 0.9, (0.6, 0.9, 1.0), 3.0)
    cam = path(v, [(0, (0.42, 3.55, 0.62), (0, 3.6, -0.05), 42), (25, (0.36, 3.75, 0.52), (0, 3.65, -0.05), 40)], near=0.01, aperture=0.3)
    img = ciz(S, cam, u)
    label(img, "Çekirdekte kim ne iş yapar?", 1380, 300, fade(u, S7["sonraki"] - 0.5, S7["sonraki"] + 0.4) * (1 - fade(u, S7["sence"] - 0.8, S7["sence"])), 50, AMBER, F_B)
    return img


def end_card(img, u, t0):
    q = u - t0
    a = fade(q, 0.0, 1.2)
    if a <= 0:
        return img
    dark = (img.astype(np.float32) * 0.25).astype(np.uint8)
    dark = cv2.GaussianBlur(dark, (0, 0), 12 * OL)
    img = blend(img, dark, a)
    X = 520
    label(img, "SIRADAKİ", X, 210, a * fade(q, 0.2, 0.8), 34, CYAN, F_SB)
    label(img, "BÖLÜM 5: REAKTÖRÜN İÇİ", X, 285, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Çekirdekte kim ne iş yapar?", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cv2.line(img, (int((X - 300) * OL), int(490 * OL)), (int((X + 300) * OL), int(490 * OL)), tuple(int(c * 0.5 * a) for c in CYAN), max(2, int(2 * OL)), cv2.LINE_AA)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Enerji Bakanlığı (DOE)", "ABD Nükleer Düzenleme Kurulu (NRC)")):
        label(img, r, X, 620 + i * 56, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 34, WHITE, F_M, 900)
    label(img, "Soru: Pirinç ayıklamanın en zor yanı ne?", X, 770, a * fade(q, 1.4, 2.0), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 860 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_ozet), (S7["simdi"] - 0.3, s7_su)], xf=1.0)
    return end_card(img, u, S7["sence"] - 0.4)


# ================================================================= kare
SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

if G.Q2 and os.environ.get("KALITE_CIKIS") == "1440":
    G.W, G.H = 2560, 1440
    OL = 2560 / 1920
    from common3d import pill as _pill

    def corner_tag(img, txt, a):
        if a <= 0:
            return
        sp = _pill(txt, F_SB, int(26 * OL), CYAN, CYAN, padx=int(22 * OL), pady=int(10 * OL), fill_a=0.55)
        blit(img, sp, 40 * OL + sp[1].shape[1] / 2, 52 * OL, op=a)


def frame(t):
    if G.Q2:
        return _yazi(G.birikim(_frame3d, t, FPS), t)
    return _yazi(_frame3d(t), t)


def _frame3d(t):
    bounds = [STARTS[k] - GAP / 2 for k in range(1, 7)]
    k = sum(1 for b in bounds if t >= b)
    XF = 0.55
    img = None
    for b_i, b in enumerate(bounds):
        if abs(t - b) < XF:
            w = sm((t - (b - XF)) / (2 * XF))
            a = SCENES[b_i](t, t - STARTS[b_i])
            c = SCENES[b_i + 1](t, t - STARTS[b_i + 1])
            img = blend(a, c, w)
            break
    if img is None:
        img = SCENES[k](t, t - STARTS[k])
    return np.ascontiguousarray(img)


def _yazi(img, t):
    img = np.ascontiguousarray(img)
    corner_tag(img, TAG, fade(t, 0.3, 1.2))
    img = (img.astype(np.float32) * (1 - fade(t, TOTAL - 0.8, TOTAL) * 0.85) * fade(t, 0.0, 0.6)).astype(np.uint8)
    return img


# ----------------------------------------------------------------- aralik render
VENC = os.environ.get("VENC", "-c:v libx264 -preset slow -crf 18 -maxrate 10M -bufsize 20M -profile:v high "
                              "-pix_fmt yuv420p -g 120").split()


def _worker(args):
    i0, i1, pth = args
    sys.path.insert(0, HERE)
    import importlib
    m = importlib.import_module("bolum04")
    first = np.ascontiguousarray(m.frame(i0 / FPS))
    h, w = first.shape[:2]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h),
           "-r", str(FPS), "-i", "-", "-an"] + VENC + ["-threads", "1", pth + ".tmp.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p.stdin.write(first.tobytes())
    ts = time.time()
    for i in range(i0 + 1, i1):
        p.stdin.write(np.ascontiguousarray(m.frame(i / FPS)).tobytes())
    dt = (time.time() - ts) / max(1, i1 - i0 - 1)
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg hata")
    os.replace(pth + ".tmp.mp4", pth)
    return pth, dt


def render_aralik(k0, k1, out):
    """[k0, k1) karelerini WORKERS surecle dilimleyip kodlar; var olan dilimler atlanir; concat -c copy."""
    import multiprocessing as mp
    k1 = min(k1, NFRAMES)
    workers = int(os.environ.get("WORKERS", "4"))
    os.environ.setdefault("LP_NUM_THREADS", "1")
    n = k1 - k0
    nch = int(os.environ.get("NCHUNKS", str(max(1, min(workers * 6, n // 30 or 1)))))
    cdir = os.path.join(os.environ.get("DILIM_DIR", os.path.join(WORK, "dilimler")))
    os.makedirs(cdir, exist_ok=True)
    b = [k0 + round(n * k / nch) for k in range(nch + 1)]
    jobs = [(b[k], b[k + 1], os.path.join(cdir, "c%03d.mp4" % k)) for k in range(nch) if b[k + 1] > b[k]]
    todo = [j for j in jobs if not os.path.exists(j[2])]
    T0 = time.time()
    with mp.get_context("spawn").Pool(workers) as pool:
        for pth, dt in pool.imap_unordered(_worker, todo, chunksize=1):
            print("tamam", pth, "%.2f s/kare" % dt, flush=True)
    lst = os.path.join(cdir, "list.txt")
    with open(lst, "w") as f:
        for j in jobs:
            f.write("file '%s'\n" % j[2].replace("\\", "/"))
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                           "-movflags", "+faststart", out])
    print("final", out, "kare", n, "duvar %.0f s" % (time.time() - T0), flush=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "zaman"
    if mode == "still":
        os.makedirs(os.path.join(WORK, "kareler"), exist_ok=True)
        for a in sys.argv[2:]:
            t0 = time.time()
            im = frame(float(a))
            cv2.imwrite(os.path.join(WORK, "kareler", "k_%06.2f.jpg" % float(a)), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
            print(a, "%.2fs" % (time.time() - t0), flush=True)
    elif mode == "zaman":
        for k, d in enumerate([S1, S2, S3, S4, S5, S6, S7]):
            print(k + 1, STARTS[k], {kk: round(STARTS[k] + vv, 1) for kk, vv in d.items()})
        print("kare", NFRAMES)
    elif mode == "render_aralik":
        render_aralik(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
