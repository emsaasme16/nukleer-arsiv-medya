#!/usr/bin/env python3
"""Bolum 13: Fukusima (2011)  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-13'
  python bolum13.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum13.py render_aralik K0 K1 cikis.mp4
  python bolum13.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-13/cizim/cues.json.
Senaryo: bolum-13/senaryo.md. Yeni modeller: modeller/turler.py (kaynar su kabi, agir su tanki, grafit, kure yatak, sodyum kabi, kucuk modul, yuzer santral, motor, kamyon). Eski: modeller/yakit_yolu.py (kamp atesi, havuz, kuru kap, saha, derin depo). Eski: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
(sogan, kontrol odasi, batarya, itfaiye), birincil.py, santral.py, mutfak.py. Ortak govde bolum07.py'den.
"""
import os, sys, json, math, re, subprocess, time
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "modeller"))
from gercekci import *
import gercekci as G
import santral, yakit, atom, kontrol, arac
import birincil as B
from common3d import T, pill, blit, F_XB, F_B, F_SB, F_M, CYAN, AMBER, WHITE, MUTED, RED, GREEN
from render_kit import card, corner_tag

FPS = 60
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b13"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-13", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 13"
SENARYO = os.path.join(ROOT, "bolum-13", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-13", "cizim", "kelimeler.json")) if os.path.exists(c)]
KEL = json.load(open(_KC[0], encoding="utf-8")) if _KC else None


def _nrm(w):
    w = w.replace("İ", "i").replace("I", "ı").lower()
    w = re.sub(r"[^0-9a-zçğıöşü%]", "", w)
    w = w.replace("üretic", "üretec")          # transkript "üretici" yaziyor (ses dogru: "üreteci")
    return w.replace("youş", "yoğuş").replace("kağıt", "kâğıt").replace("rüzgar", "rüzgâr")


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


def cizgi(img, p0, p1, a, col=CYAN, th=3):
    """ince isaret cizgisi (1920 duzeninde)."""
    if a <= 0.01:
        return
    o = img.copy()
    cv2.line(o, (int(p0[0] * OL), int(p0[1] * OL)), (int(p1[0] * OL), int(p1[1] * OL)), col, max(2, int(th * OL)), cv2.LINE_AA)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)


def gosterge(img, cx, cy, r, val, a, txt="HIZ"):
    """sade gosterge: yay, cizgiler, ibre (val 0..1). Sayi yok."""
    if a <= 0.003:
        return
    o = img.copy()
    C = (int(cx * OL), int(cy * OL))
    R = int(r * OL)
    a0, a1 = 210, -30
    cv2.circle(o, C, R + int(14 * OL), (8, 16, 30), -1, cv2.LINE_AA)
    cv2.ellipse(o, C, (R, R), 0, -a0, -a1, (120, 140, 160), max(2, int(4 * OL)), cv2.LINE_AA)
    for k in range(11):
        ang = math.radians(a0 + (a1 - a0) * k / 10)
        p0 = (int(C[0] + math.cos(ang) * R * 0.86), int(C[1] - math.sin(ang) * R * 0.86))
        p1 = (int(C[0] + math.cos(ang) * R * 0.98), int(C[1] - math.sin(ang) * R * 0.98))
        cv2.line(o, p0, p1, (200, 215, 230), max(2, int(3 * OL)), cv2.LINE_AA)
    ang = math.radians(a0 + (a1 - a0) * clamp01(val))
    p1 = (int(C[0] + math.cos(ang) * R * 0.8), int(C[1] - math.sin(ang) * R * 0.8))
    cv2.line(o, C, p1, AMBER, max(3, int(6 * OL)), cv2.LINE_AA)
    cv2.circle(o, C, int(10 * OL), AMBER, -1, cv2.LINE_AA)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)
    label(img, txt, cx, cy + r * 0.55, a, 30, MUTED, F_SB)


def guc_cubugu(img, x, y, h, val, a, txt="GÜÇ"):
    """dikey guc gostergesi (val 0..1)."""
    if a <= 0.003:
        return
    o = img.copy()
    w = 34
    X0, Y0, X1, Y1 = int((x - w / 2) * OL), int(y * OL), int((x + w / 2) * OL), int((y + h) * OL)
    cv2.rectangle(o, (X0 - int(8 * OL), Y0 - int(8 * OL)), (X1 + int(8 * OL), Y1 + int(8 * OL)), (8, 16, 30), -1)
    cv2.rectangle(o, (X0, Y0), (X1, Y1), (90, 110, 130), max(2, int(2 * OL)))
    yv = int(Y1 - (Y1 - Y0) * clamp01(val))
    cv2.rectangle(o, (X0 + 3, yv), (X1 - 3, Y1 - 3), AMBER, -1)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)
    label(img, txt, x, y + h + 40, a, 32, WHITE, F_SB)


# ----------------------------------------------------------------- ortamlar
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


def ortam_ic(S, r=8.0, c=(0, 4, 0)):
    """reaktor binasi ici: serin beyaz tavan isigi, koyu fon, mat zemin."""
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.55, 0.75, 0.38))
    S.sun_col = (1.15, 1.15, 1.2)
    S.amb, S.env = 0.75, 0.55
    S.exposure = 1.0
    S.shadow_box = (c, r)
    S.bloom = 0.3
    S.bloom_th = 1.8


def zemin(S, y, mat=None):
    S.add(BOX, TRS((0, y - 0.05, 0), s=(80, 0.1, 80)), mat or Mat(srgb((92, 92, 90)), 0.95, 0.0, pat="beton", scale=0.4))


MAT_CELIK = yakit.REAKTOR_CELIK.but(rough=0.78)


def mat_kap(S, Tm, **kw):
    """yakit.vessel, PARLAMA YOK icin daha mat celikle."""
    old = yakit.REAKTOR_CELIK
    yakit.REAKTOR_CELIK = MAT_CELIK
    try:
        yakit.vessel(S, Tm, **kw)
    finally:
        yakit.REAKTOR_CELIK = old


KAPLAMA = Mat(srgb((196, 198, 202)), 0.5, 1.0, pat="fircali", scale=1.5)


def kaplama(S, Tm, hl=0.0):
    """kesitli kabin ic yuzundeki paslanmaz celik kaplama (acik renkli ince katman)."""
    m = KAPLAMA if hl <= 0 else KAPLAMA.but(emi=(0.35 * hl, 0.45 * hl, 0.55 * hl))
    S.add(("kaplama", lambda: yakit.m_arc_tube(2.205, 2.17, 0, math.pi, 72)), Tm @ TRS((0, 4.5, 0), ry(math.pi), (1, 8.96, 1)), m)


def su_kabarcik(S, t, center, R, n=60, seed=2, size=0.004, speed=0.08, ymin=None):
    rng = np.random.default_rng(seed)
    b = rng.uniform(-1, 1, (n, 3)) * R
    sp = rng.uniform(0.5, 1.5, n)
    for i in range(n):
        p = b[i].copy()
        p[1] = (b[i][1] + t * speed * sp[i] + R) % (2 * R) - R
        if ymin is not None and p[1] < ymin:
            continue
        p[0] += math.sin(t * 2 + i) * R * 0.02
        S.particle(tuple(np.asarray(center) + p), size * (0.6 + sp[i] * 0.5), (0.7, 0.9, 1.0, 0.35), kind=2)


def renk_su(h):
    """h 0 (soguk, mavi) .. 1 (sicak, turuncu)."""
    c0, c1 = np.array([0.35, 0.65, 1.0]), np.array([1.0, 0.5, 0.15])
    return c0 * (1 - h) + c1 * h


# ----------------------------------------------------------------- santral (gece) — bolum03 ile ayni bakis cizgileri
ROAD_Z = 38.6
GORUS = [((-110, 2, 48), (140, 2, 48)), ((-110, 2, 48), (0, 20, 0)), ((-60, 3, 55), (60, 3, 30)),
         ((-120, 22, 130), (0, 30, -10)), ((-42, 40, 40), (0, 18, 0)), ((-260, 30, 240), (0, 30, -40)),
         ((-200, 24, 170), (0, 30, -20)), ((-160, 30, 140), (0, 34, -10)), ((-240, 20, 220), (0, 34, -30))]


def car_x(u, x0=-100.0, v=7.0):
    return x0 + v * u


def santral_gece(u, cam, carx=None, cut=0.0, steam=0.03):
    S = Sahne()
    gece(S)
    S.exposure = 1.7
    santral.plant_pwr(S, t=u, night=True, cut=cut, steam=steam, goz=cam.eye if G.Q2 else None,
                      gorus=GORUS if G.Q2 else (), arac=False)
    if carx is not None:
        T0 = TRS((carx, 0, ROAD_Z), ry(math.pi / 2))
        arac.binek(S, T0, col=(0.62, 0.64, 0.68), lights=1.0, wheel_rot=-carx / 0.34)
        S.light((carx + 9.0, 0.6, ROAD_Z), 9.0, (1.0, 0.92, 0.8), 1.1)
    if cut > 0.01:
        mat_kap(S, TRS((0, 6, 0)), cut=0.0, head=True)
        kontrol.crdm(S, TRS((0, 6, 0)), alpha=1.0)
        S.add(CYL, TRS((0, 3, 0), s=(9, 6, 9)), santral.BETON_KOYU)
        S.light((0, 22, 0), 9, (1.0, 0.85, 0.65), 5.0 * cut)
    if not (G.Q2 and getattr(santral, "_cevre_acik", lambda: False)()):
        S.shadow_box = ((0, 20, -40), 170)
    return S


# ----------------------------------------------------------------- birincil devre (koruma kabi ici)
def devre_sahne(u, hl=None, akis=0.0, kap_cut=0.0, crdm=True, isik=1.0):
    S = Sahne()
    ortam_ic(S, r=26.0, c=(0, 10, 0))
    S.exposure = 0.95
    S.sun_col = (0.9, 0.9, 0.95)
    B.birincil_devre(S, t=u, hl=hl, pzr=True, kap=False)
    mat_kap(S, np.eye(4), cut=kap_cut, head=True)
    if crdm:
        kontrol.crdm(S, np.eye(4))
    B.kaideler(S)
    B.kabin_ici_zemin(S, duvar=False)
    # koruma kabi: kameraya bakan yarisi kesik (kesit gorunum); arka yari duvar + kirisler
    a0, a1 = math.radians(150), math.radians(330)
    S.add(("kabin_yari", lambda: B.m_kabuk([(22.2, -3.0), (22.2, 34.0)], 1.3, a0, a1, 96)), np.eye(4), B.BETON.but(col=srgb((128, 126, 120))))
    S.add(("kabin_taban", lambda: m_lathe([(0.0, 0.0), (22.2, 0.0)], 96, smooth=False)), TRS((0, -3.0, 0)), B.BETON_KOYU)
    for k in range(13):
        a = a0 + (a1 - a0) * k / 12
        S.add(BOX, TRS((math.cos(a) * 20.6, 15.5, math.sin(a) * 20.6), ry(-a), (0.5, 37.0, 0.7)), B.BETON_KOYU)
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        S.light((math.cos(a) * 15, 30.0, math.sin(a) * 15), 28.0, (0.95, 0.97, 1.0), 0.8 * isik)
    S.light((0, 14, 0), 10.0, (1.0, 0.95, 0.85), 0.8 * isik)
    if akis > 0:
        devre_akis(S, u, akis)
    return S


_YOLLAR = None


def _yollar():
    global _YOLLAR
    if _YOLLAR is None:
        out = []
        for k in range(4):
            hp = B.yumusak_yol(B.sicak_bacak(k), 0.8)
            g, b = B.soguk_bacak(k)
            out.append((hp, B.yumusak_yol(g, 1.2), B.yumusak_yol(b, 1.2)))
        _YOLLAR = out
    return _YOLLAR


def devre_akis(S, u, a):
    """borularin ust yuzeyinde akis isiklari: sicak bacak turuncu, soguk bacak mavi."""
    for k, (hp, g, b) in enumerate(_yollar()):
        for (pth, h, r, n) in ((hp, 1.0, 0.42, 10), (g, 0.15, 0.4, 12), (b, 0.0, 0.36, 9)):
            for j in range(n):
                s = (u * 0.09 + j / n + k * 0.07) % 1.0
                p = B.yol_noktasi(pth, s) + np.array([0, r + 0.06, 0])
                c = renk_su(h)
                S.particle(tuple(p), 0.16, (c[0], c[1], c[2], 0.85 * a), add=True)




# ================================================================= ortak
import mutfak as MK
import turbin as TB


def look_R(axis):
    z = norm(np.asarray(axis, float))
    x = norm(np.cross((0, 1, 0), z))
    y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def akis(S, pts, u, n, col, size, hiz=0.08, a=1.0, faz=0.0, add=True, jit=0.0, seed=0):
    """yol boyunca akan isikli parcaciklar (buhar/su akisi)."""
    if a <= 0.003:
        return
    rng = np.random.default_rng(seed)
    off = rng.normal(0, 1, (n, 3)) * jit
    for j in range(n):
        s = (u * hiz + j / n + faz) % 1.0
        p = TB.yol_noktasi(pts, s) + off[j]
        S.particle(tuple(p), size, (col[0], col[1], col[2], a), add=add)


BUHAR_C = (1.0, 0.78, 0.55)          # sicak buhar (beyaz-turuncu)
SU_C = (0.35, 0.65, 1.0)             # yogusan / besleme suyu (mavi)
SOGUTMA_C = (0.3, 0.85, 0.8)         # dolasim (sogutma) suyu (yesilimsi mavi)


def ortam_salon(S, sh=((0, -2, 0), 60)):
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.45, 0.8, 0.35))
    S.sun_col = (0.9, 0.9, 0.95)
    S.amb, S.env = 0.8, 0.55
    S.exposure = 1.0
    S.shadow_box = sh
    S.bloom, S.bloom_th = 0.3, 1.8


def salon_sahne(u, sh=((0, -2, 0), 60), buhar=0.0, su=0.0, sogutma=0.0, elektron=0.0, jen_kesit=0.0, **kw):
    S = Sahne()
    ortam_salon(S, sh)
    TB.turbin_salonu(S, t=u, elektron=elektron, jen_kesit=jen_kesit, **kw)
    if buhar > 0:
        akis(S, TB.yol_buhar_hp(), u, 40, BUHAR_C, 0.35, 0.06, 0.8 * buhar, add=True)
        for z in (-7.5, 7.5):
            akis(S, TB.yol_msr(z), u, 24, BUHAR_C, 0.32, 0.05, 0.7 * buhar, faz=0.3)
            for i in range(3):
                akis(S, TB.yol_lp(i, z), u, 18, (0.9, 0.9, 0.95), 0.32, 0.05, 0.6 * buhar, faz=0.1 * i)
    if su > 0:
        for i in range(3):
            x0, x1 = TB.LP_X[i]
            cx = (x0 + x1) / 2
            akis(S, np.array([(cx, -14.6, 0.0), (cx, -14.6, 6.5), (cx - 2, -14.6, 9.0), (-18.0, -12.5, 11.0), (-30.0, -14.0, 9.0),
                              (-44.0, -12.5, 9.0), (-52.0, -10.0, 4.0), (-60.0, 4.0, 0.0)]), u, 30, SU_C, 0.3, 0.035, 0.8 * su, faz=0.13 * i)
    if sogutma > 0:
        for i in range(3):
            x0, x1 = TB.LP_X[i]
            cx = (x0 + x1) / 2
            akis(S, np.array([(cx - 3, -13.0, -9.0), (cx - 3, -13.0, -5.2), (cx + 3, -11.0, -5.2), (cx + 3, -11.0, -9.0)]), u, 14,
                 SOGUTMA_C, 0.35, 0.06, 0.8 * sogutma, faz=0.2 * i)
    return S


GORUS6 = [((-200, 24, 170), (0, 30, -20)), ((-160, 30, 140), (0, 34, -10)), ((-120, 60, 160), (10, 20, -20)),
          ((-260, 90, 260), (0, 20, -40)), ((-280, 10, 40), (0, 25, -10)), ((-150, 6, 60), (-40, 60, -190)),
          ((60, 120, 260), (20, 20, -60)), ((-240, 20, 220), (0, 34, -30)), ((-300, 20, 140), (-40, 150, -190)),
          ((-320, 24, 160), (-40, 160, -190)), ((-280, 24, 120), (-40, 165, -190))]


def kule_bulutu(S, u, T=None, h=150.0, a=0.55):
    """kulenin tepesinde beyaz, yavas yukselen ve dagilan bulut (ilik su buhari)."""
    T = TRS((-40, 0, -190)) if T is None else T
    rtop = 0.29 * h * 0.62
    rng = np.random.default_rng(21)
    N = 90
    for k in range(N):
        ph = (k / N + u * 0.025) % 1.0
        ang = rng.uniform(0, 6.28)
        rr = rng.uniform(0, 0.7) * rtop
        pos = np.array([math.cos(ang) * rr + ph * 60.0, h + 4 + ph * 95.0, math.sin(ang) * rr + ph * 18.0, 1.0])
        size = rtop * (0.7 + 1.3 * ph)
        al = a * min(1.0, ph * 6) * (1 - ph) ** 1.5
        S.particle(tuple((T @ pos)[:3]), size, (0.96, 0.96, 0.97, al), kind=1, seed=k * 0.53, rot=k * 1.3)


def santral_gun(u, cam, steam=0.05, aksam=0.0):
    S = Sahne()
    gunduz(S)
    if aksam > 0:
        S.sun_dir = norm((-0.75, 0.16 + 0.3 * (1 - aksam), -0.55))
        S.sun_col = tuple(np.array(S.sun_col) * (1 - aksam) + np.array((2.6, 1.6, 0.9)) * aksam)
        S.sky_hor = tuple(np.array(S.sky_hor) * (1 - aksam) + np.array((0.95, 0.62, 0.4)) * aksam)
    santral.plant_pwr(S, t=u, night=False, steam=steam, goz=cam.eye if G.Q2 else None, gorus=GORUS6 if G.Q2 else (), arac=False)
    kule_bulutu(S, u)
    if not (G.Q2 and getattr(santral, "_cevre_acik", lambda: False)()):
        S.shadow_box = ((0, 20, -40), 200)
    return S


def liste(img, items, x, y0, dy, ts, u, size=40, w=760, kutu_a=None, y_kutu=None):
    a0 = fade(u, ts[0] - 0.6, ts[0])
    if kutu_a is not None:
        a0 = kutu_a
    kutu(img, x - w / 2 - 30, y0 - 60, x + w / 2 + 30, y0 + dy * (len(items) - 1) + 50, a0, op=0.62)
    for i, it in enumerate(items):
        a = fade(u, ts[i] - 0.2, ts[i] + 0.5) * (a0 if kutu_a is not None else 1.0)
        h = win(u, ts[i] - 0.2, ts[i + 1] + 0.2) if i + 1 < len(ts) else fade(u, ts[i] - 0.2, ts[i] + 0.5)
        label(img, it, x, y0 + i * dy, a * (0.6 + 0.4 * h), size, AMBER if h > 0.5 else WHITE, F_B, w)


def cubuk_grafik(img, x0, y0, w, h, vals, cols, labels, a, maxv=None):
    """yatay yigilmis cubuk (sayi etiketli)."""
    if a <= 0.003:
        return
    maxv = maxv or sum(vals)
    o = img.copy()
    xx = x0
    for v, c in zip(vals, cols):
        ww = w * v / maxv
        cv2.rectangle(o, (int(xx * OL), int(y0 * OL)), (int((xx + ww) * OL), int((y0 + h) * OL)), c, -1)
        xx += ww
    cv2.addWeighted(o, a, img, 1 - a, 0, img)
    xx = x0
    for v, lb in zip(vals, labels):
        ww = w * v / maxv
        label(img, lb, xx + ww / 2, y0 + h / 2, a, 34, (12, 14, 20), F_XB, max(120, ww))
        xx += ww


import mutfak as MKT


def yatay(img, x0, y, w, h, oran, a, col, zemin_c=(40, 50, 64)):
    """tek yatay cubuk: zemin + dolgu (oran 0..1)."""
    if a <= 0.003:
        return
    o = img.copy()
    cv2.rectangle(o, (int(x0 * OL), int(y * OL)), (int((x0 + w) * OL), int((y + h) * OL)), zemin_c, -1)
    cv2.rectangle(o, (int(x0 * OL), int(y * OL)), (int((x0 + max(3.0, w * clamp01(oran))) * OL), int((y + h) * OL)), col, -1)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)


def yazi_sol(img, txt, x, y, a, size=38, col=WHITE, font=F_B, maxw=900):
    """x sol kenara dayali yazi."""
    a = keskin(a)
    if a <= 0.003:
        return
    sp = T(txt, font, int(round(size * OL)), col, maxw=int(maxw * OL))
    blit(img, sp, x * OL + sp[1].shape[1] / 2, y * OL, op=a)


# ================================================================= Bolum 8 ortak
import acil as AC
import guvenlik as GV
import doz as DZ
from atom import PROTON_GLOW


def pol(a, r, y):
    return (math.cos(a) * r, y, math.sin(a) * r)


E4 = np.eye(4)
SOG = TRS((0.30, 0.922, 0.02))


def gece_mutfagi(u, ac=(0, 0, 0, 0), parla=0.0, tencere=0.0, alev=0.0):
    """gece mutfagi: tek sicak lamba; tezgahta sogan ya da ocakta tencere."""
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.02, 0.018, 0.02)
    S.sun_dir = norm((-0.42, 0.78, 0.46))
    S.sun_col = (0.95, 0.70, 0.46)
    S.amb, S.env = 0.34, 0.30
    S.exposure = 1.05
    S.shadow_box = ((0.3, 1.0, 0), 0.9)
    S.bloom, S.bloom_th = 0.25, 1.6
    MKT.mutfak(S, pencere=0.10)
    S.light((0.45, 1.75, 0.45), 2.2, (1.0, 0.80, 0.55), 0.85)
    if tencere > 0:
        MKT.ocak(S, TRS((0, 0.9, 0)), alev=alev)
        GV.tencere(S, TRS((0.0, 0.94, 0.0)))
        GV.buhar_yumusak(S, (0.0, 1.05, 0.0), u, tencere)
    else:
        GV.dograma(S, TRS((0.30, 0.9, 0.02)))
        GV.sogan(S, SOG, ac, parla)
    return S


def kab_sahne(u, ins=0.0, g=0.05, su=True, crdm=True):
    """kesitli reaktor kabi: cekirdek, ust donanim, kontrol cubugu kumeleri (ins 0..1)."""
    S = Sahne()
    ortam_ic(S, r=8.5, c=(0, 4.5, 0))
    S.exposure = 0.95
    S.sun_col = (0.85, 0.85, 0.9)
    mat_kap(S, E4, cut=1.0, head=True)
    B.kab_ici(S, E4, cut=1.0, core_glow=g, rcca_ins=ins)
    if crdm:
        kontrol.crdm(S, E4)
    zemin(S, -3.0)
    S.light((-7.0, 7.5, 9.0), 20.0, (0.95, 0.97, 1.0), 0.95)
    if g > 0.02:
        S.light((0, 3.2, 1.2), 4.5, (1.0, 0.62, 0.3), min(1.6, 6.0 * g))
    if su:
        su_kabarcik(S, u, (0, 3.6, 0.6), 1.5, n=50, seed=3, size=0.018, speed=0.25)
    return S


def pelet_su(u, isi=0.5, n_pel=30):
    S = Sahne()
    ortam_su(S, dens=0.9, caus=0.4, cscale=40)
    S.shadow = False
    g = isi * (0.9 + 0.1 * math.sin(u * 1.7))
    yakit.fuel_rod_cut(S, E4, n_pel=n_pel, cut=0.55, glow=0.5 * g, show_spring=False)
    P = yakit.PITCH
    L = n_pel * yakit.PEL_H + 0.2
    for (x, z) in ((-P, -P), (P, -P), (0.0, -2 * P), (-2 * P, -2 * P), (2 * P, -2 * P), (-P, -3 * P), (P, -3 * P)):
        S.add(CYL, TRS((x, L / 2, z), s=(yakit.ROD_R, L, yakit.ROD_R)), yakit.ZIRK)
    rng = np.random.default_rng(4)
    for k in range(int(16 + 30 * isi)):
        ph = (u * rng.uniform(0.15, 0.3) + rng.uniform()) % 1.0
        a = rng.uniform(0, 6.28)
        S.particle((math.cos(a) * yakit.ROD_R * 1.25, 0.02 + ph * 0.3, math.sin(a) * yakit.ROD_R * 1.25), 0.0009,
                   (0.8, 0.92, 1.0, 0.35 * math.sin(ph * math.pi)), kind=0)
    S.light((0.03, 0.32, 0.06), 0.35, (0.6, 0.9, 1.0), 1.2)
    return S


def pelet_karanlik(u):
    """karanlikta tek pelet onde, arkada kesitli yakit cubugu."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.024)
    S.sun_dir = norm((-0.5, 0.7, 0.55))
    S.sun_col = (1.2, 1.15, 1.05)
    S.amb, S.env = 0.5, 0.4
    S.shadow_box = ((0, 0.02, 0), 0.09)
    S.bloom, S.bloom_th = 0.3, 1.6
    S.add(BOX, TRS((0, -0.0115, 0), s=(1.2, 0.01, 0.8)), Mat(srgb((54, 58, 66)), 0.85, 0.0, pat="fircali", scale=20.0))
    yakit.pellet(S, (0.0, 0.0, 0.028), glow=0.10)
    for (x, z) in ((0.018, 0.016), (-0.016, 0.012)):
        yakit.pellet(S, (x, 0.0, z))
    yakit.fuel_rod_cut(S, TRS((0.0, 0.0, -0.016)), n_pel=14, cut=1.0, glow=0.10, show_spring=True)
    S.light((0.05, 0.12, 0.10), 0.4, (0.8, 0.9, 1.0), 0.7)
    return S


_FRP = [(-34, 52, -10), (30, 30, -30), (-20, -8, 8), (36, -40, -6), (-40, -58, -24), (6, 78, -50), (74, 10, -40), (-84, 6, -40)]
_FRT = [(0.6, 2.6, 5.1), (1.4, 3.9), (0.3, 2.0, 4.4), (1.0, 3.2, 5.6), (2.3, 4.8), (1.8, 4.1), (0.9, 3.5), (2.9, 5.4)]


def bozunma(u):
    """fisyon urunleri: belirli anlarda bozunur, beta (amber iz) ve gama (camgobegi) salar."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb, S.bloom, S.bloom_th = 1.3, 0.6, 1.2
    rb, cs = atom.get("RB93"), atom.get("CS140")
    for k, p in enumerate(_FRP):
        P = rb if k % 2 == 0 else cs
        gl = 0.0
        for td in _FRT[k]:
            v = (u - td) % 6.2
            if v < 1.4:
                gl = max(gl, 0.6 * math.exp(-v * 4.0))
                rng = np.random.default_rng(k * 31 + int(td * 10))
                d1, d2 = np.array(norm(rng.normal(0, 1, 3))), np.array(norm(rng.normal(0, 1, 3)))
                S.add(SPH, TRS(tuple(np.array(p) + d1 * (6 + v * 60)), s=0.9), PROTON_GLOW.but(emi=(1.2, 0.6, 0.15), alpha=1 - v / 1.4))
                for i in range(1, 9):
                    q = np.array(p) + d1 * (6 + max(0.0, v - 0.03 * i) * 60)
                    S.particle(tuple(q), 1.2, (1.0, 0.62, 0.22, 0.25 * (1 - i / 9) * (1 - v / 1.4)), add=True)
                if v < 0.5:
                    for i in range(14):
                        L = 5 + v * 200 - i * 3
                        if L > 4:
                            S.particle(tuple(np.array(p) + d2 * L), 0.9, (0.45, 0.85, 1.0, 0.3 * (1 - v / 0.5)), add=True)
                if v < 0.35:
                    S.particle(tuple(p), 8 + 20 * v, (1.0, 0.7, 0.35, 0.45 * (1 - v / 0.35)), add=True)
        atom.draw(S, P.P, P.isp, p, 0.42, R=ry(0.2 * u + k), glow=gl)
    atom.dust(S, u, n=90, R=70, a=0.1)
    return S


def karanlik_santral(u, cam, lit=1.0, poz=1.7):
    S = Sahne()
    gece(S)
    S.exposure = poz
    santral.plant_pwr(S, t=u, night=lit > 0, cut=0.0, steam=0.03 * lit, lit=lit, goz=cam.eye if G.Q2 else None, gorus=GORUS if G.Q2 else (), arac=False)
    return S


def safak_saha(u, cam, hortum=1.0):
    """gun agarirken saha: itfaiye araci, tasinabilir pompa, hortumlar, gorevliler."""
    S = santral_gun(u, cam, steam=0.0, aksam=0.85)
    S.exposure *= 0.92
    z = ROAD_Z
    GV.itfaiye(S, TRS((-34.0, 0.02, z)), u, 1.0)
    GV.seyyar_pompa(S, TRS((-25.5, 0.02, z + 4.6), ry(0.25)), u)
    GV.hortum(S, "a", [(-24.6, 0.75, z + 5.0), (-24.4, 0.12, z + 7.6), (-30.0, 0.12, z + 10.5), (-44.0, 0.12, z + 9.0), (-60.0, 0.12, z + 12.0)])
    GV.hortum(S, "b", [(-24.2, 0.85, z + 4.3), (-21.5, 0.12, z + 2.6), (-18.5, 0.12, z - 5.0), (-16.5, 0.12, z - 14.0), (-20.5, 0.12, z - 22.0), (-23.5, 0.12, z - 32.0)])
    santral.human(S, TRS((-27.6, 0, z + 6.0), ry(1.3)), col=srgb((170, 120, 40)))
    santral.human(S, TRS((-21.8, 0, z + 5.2), ry(-1.9)), col=srgb((170, 120, 40)), walk=u * 0.0)
    santral.human(S, TRS((-28.6, 0, z + 2.6), ry(0.4)), col=srgb((60, 90, 140)))
    S.shadow_box = ((-27, 1, z + 2), 20.0)
    return S



# ================================================================= Bolum 9 ortak
import yakit_yolu as YY


def olcu(img, cam, p0, p1, txt, a, x_off=0, col=AMBER, size=36, sag=True):
    """iki 3D nokta arasinda dikey olcu cizgisi (uclarda kisa cizgiler) + yazi."""
    a = keskin(a)
    if a <= 0.003:
        return
    q0, q1 = proj(cam, p0), proj(cam, p1)
    if q0[0] < -900 or q1[0] < -900:
        return
    x = (q0[0] + q1[0]) / 2 + x_off
    cizgi(img, (x, q0[1]), (x, q1[1]), a, col, 4)
    for q in (q0, q1):
        cizgi(img, (x - 18, q[1]), (x + 18, q[1]), a, col, 4)
    etiket(img, txt, x + (150 if sag else -150), (q0[1] + q1[1]) / 2, a, size, col)


def kamp_sahne(u, **kw):
    S = Sahne()
    gunduz(S)
    S.clouds = 0.25
    S.sun_dir = norm((0.62, 0.10, -0.75))
    S.sun_col = (1.9, 1.25, 0.82)
    S.sky_zen = (0.10, 0.17, 0.34)
    S.sky_hor = (0.72, 0.56, 0.44)
    S.gnd = (0.10, 0.09, 0.08)
    S.amb, S.env = 0.85, 0.6
    S.fog = (0.02, 0.0, 0.0, 0.55)
    S.fog_col = (0.46, 0.40, 0.38)
    S.exposure = 1.0
    S.shadow_box = ((0, 0.1, 0), 1.6)
    S.bloom, S.bloom_th = 0.35, 1.5
    S.add(CYL, TRS((-1.6, 0.18, 0.9), ry(0.4) @ rz(math.pi / 2), (0.18, 1.6, 0.18)), YY.ODUN)
    YY.kamp(S, u, **kw)
    return S


def havuz_ust(u, poz=1.0, salon=True, insan=False, **kw):
    S = Sahne()
    ortam_ic(S, r=16.0, c=(0, 0, 0))
    S.sun_dir = norm((-0.3, 0.9, 0.25))
    S.sun_col = (0.95, 0.97, 1.0)
    S.amb, S.env = 0.8, 0.5
    S.exposure = 1.0 * poz
    S.bloom, S.bloom_th = 0.25, 1.8
    YY.havuz(S, u, yuzey=True, salon=salon, **kw)
    if insan:
        santral.human(S, TRS((-8.5, 0, 6.0), ry(0.6)), col=srgb((60, 90, 140)))
        santral.human(S, TRS((-9.4, 0, 5.2), ry(2.2)), col=srgb((170, 120, 40)))
        santral.human(S, TRS((8.0, 0, -6.0), ry(-1.0)), col=srgb((60, 90, 140)))
    return S


def havuz_alt(u, dens=0.05, **kw):
    S = Sahne()
    ortam_su(S, dens=dens, caus=0.35, cscale=0.25)
    S.sun_dir = norm((-0.2, 1.0, 0.2))
    S.sun_col = (0.7, 0.95, 1.1)
    S.amb, S.env = 1.0, 0.5
    S.exposure = 1.25
    S.shadow = False
    kw.setdefault("raf_isik", 1.0)
    YY.havuz(S, u, yuzey=False, salon=False, **kw)
    return S


def kesit_havuz(u, **kw):
    """havuzun on duvari kaldirilmis kesit gorunumu: su kolonu acik mavi saydam hacim."""
    S = havuz_ust(u, salon=False, **kw)
    S.exposure = 1.05
    S.items = [it for it in S.items if not _on_duvar(it)]
    S.add(BOX, TRS((0, (YY.SU_Y + YY.PY0) / 2, 0.02), s=(YY.PX1 - YY.PX0 - 0.1, YY.SU_Y - YY.PY0 - 0.05, YY.PZ1 - YY.PZ0 - 0.1)),
          Mat(srgb((40, 120, 150)), 0.9, 0.0, alpha=0.30))
    return S


def _on_duvar(it):
    M = it[2]
    return M[2, 3] > YY.PZ1 - 0.1 and M[1, 3] < 3.0


def su_alti(u, dens=0.18):
    S = Sahne()
    ortam_su(S, dens=dens, caus=0.35, cscale=0.6)
    S.amb, S.env = 1.0, 0.5
    S.exposure = 1.25
    S.shadow = False
    return S


def disari(u, aksam=0.0, plant=True):
    S = Sahne()
    gunduz(S)
    if aksam > 0:
        S.sun_dir = norm((-0.75, 0.10 + 0.35 * (1 - aksam), -0.55))
        S.sun_col = tuple(np.array(S.sun_col) * (1 - aksam) + np.array((2.5, 1.5, 0.85)) * aksam)
        S.sky_hor = tuple(np.array(S.sky_hor) * (1 - aksam) + np.array((0.92, 0.6, 0.42)) * aksam)
    S.add(BOX, TRS((0, -0.65, 0), s=(3000, 0.1, 3000)), Mat(srgb((74, 82, 56)), 1.0, 0.0, pat="cim", scale=0.05))
    if plant:
        santral.cooling_tower(S, TRS((-150, 0, -260)), h=150.0, steam=True, t=u, steam_a=0.45)
        santral.containment_pwr(S, TRS((40, 0, -170)))
        santral.building(S, TRS((95, 0, -170)), 60, 28, 34)
    S.shadow_box = ((0, 2, 0), 40)
    S.exposure = 0.85
    return S


def studyo(u, poz=1.0):
    S = Sahne()
    ortam_ic(S, r=6.0, c=(0, 2.5, 0))
    S.exposure = 0.95 * poz
    zemin(S, 0.0)
    S.light((-5.0, 6.5, 7.0), 16.0, (0.95, 0.97, 1.0), 0.9)
    return S


def demet_karanlik(u, glow=0.0):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.024)
    S.sun_dir = norm((-0.5, 0.7, 0.55))
    S.sun_col = (1.1, 1.08, 1.02)
    S.amb, S.env = 0.5, 0.4
    S.shadow_box = ((0, 2, 0), 2.6)
    S.bloom, S.bloom_th = 0.3, 1.6
    S.add(BOX, TRS((0, -0.05, 0), s=(6, 0.1, 6)), Mat(srgb((54, 58, 66)), 0.9, 0.0, pat="beton", scale=1.0))
    yakit.assembly(S, TRS((0, 0, 0)), lod=0, glow=glow)
    S.light((0.6, 2.5, 1.0), 3.0, (0.8, 0.9, 1.0), 0.6)
    return S


def cekirdek_ust(u, hl=0.0, kalk=0.0):
    S = su_alti(u, dens=0.10)
    YY.yakit_makinesi_su(S, u, kalk=kalk)
    if hl > 0:
        for k, (x, z) in enumerate(yakit.core_positions()):
            if k % 3 == 0 and k != 96:
                S.add(BOX, TRS((x, 3.98, z), s=(yakit.ASSY * 0.9, 0.02, yakit.ASSY * 0.9)), Mat(srgb((60, 50, 30)), 1.0, 0.0, emi=(0.9 * hl, 0.55 * hl, 0.12 * hl)))
    return S


# ================================================================= Bolum 10 ortak
import turler as TU
import sehir
import rbmk as RB

# SSAO duzeltmesi (yalniz bu bolum): kamera ufka paralel/yukari bakinca zemin normali yanlis cevriliyor, zemin aniden karariyordu
_AO = "vec3 p = viewPos(uv); vec3 n = normalize(g.xyz);"
if _AO in G.FS_SSAO:
    G.FS_SSAO = G.FS_SSAO.replace(_AO, _AO + " if (dot(n, p) > 0.0) n = -n;")

FIS = None


def m_isik(S, *L):
    for (p, r, k) in L:
        S.light(p, r, (0.95, 0.97, 1.0), k)


def mat_yumusat(S, n0, k=0.55):
    """n0'dan sonra eklenen parlak metal parcalari matlastirir (cekirdek parlamasin)."""
    for i in range(n0, len(S.items)):
        a, b, M, m = S.items[i]
        if max(m.emi) < 0.02 and m.alpha > 0.9 and sum(m.col) > 0.75:
            S.items[i] = (a, b, M, m.but(col=tuple(c * k for c in m.col), rough=max(m.rough, 0.72), metal=min(m.metal, 0.25)))


def kab_ici_m(S, T, **kw):
    n0 = len(S.items)
    B.kab_ici(S, T, **kw)
    mat_yumusat(S, n0)


def on_kabarcik(S, u, x, y0, h, w, z, n=18, seed=0, r=0.03):
    """saydam suyun on yuzunde yukselen kabarciklar. w < 0: yaricapi -w olan silindirin on yuzu."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        f = (u * rng.uniform(0.06, 0.12) + rng.uniform()) % 1.0
        a = rng.uniform(-1, 1)
        zz = z if w > 0 else -w * 1.02 * math.cos(a)
        xx = a * w if w > 0 else -w * 1.02 * math.sin(a)
        S.particle((x + xx, y0 + h * f, zz), r, (0.75, 0.92, 1.0, 0.5 * math.sin(math.pi * f)), kind=2)


def devre_akis_b(S, u):
    """birincil devrede belirgin akis isiklari (borularin ustunde)."""
    for k, (hp, g, b) in enumerate(_yollar()):
        for (pth, h, rr, n) in ((hp, 1.0, 0.42, 9), (g, 0.15, 0.4, 11), (b, 0.0, 0.36, 8)):
            c = renk_su(h)
            for j in range(n):
                p = B.yol_noktasi(pth, (u * 0.09 + j / n + k * 0.07) % 1.0) + np.array([0, rr + 0.10, 0])
                S.particle(tuple(p), 0.42, (c[0], c[1], c[2], 0.9), add=True)


def ic_sahne(r=14.0, c=(0, 6, 0), z0=-3.5, poz=1.0):
    """serin isikli hol: beton zemin, koyu fon."""
    S = Sahne()
    ortam_ic(S, r=r, c=c)
    S.exposure = 0.95 * poz
    zemin(S, z0)
    return S


def sabah_yolu(u, araclar, sehirli=True, golge=((0, 1, 0), 30)):
    """sehir cikisi, sabahin erken isigi. araclar: [(tur, x, z)] burun +x."""
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((0.70, 0.30, 0.62))
    S.sun_col = (1.95, 1.62, 1.28)
    S.sky_hor = (0.68, 0.66, 0.66)
    S.sky_zen = (0.16, 0.26, 0.46)
    S.exposure = 0.80
    S.fog = (0.0022, 0.0, 0.0, 0.6)
    S.fog_col = (0.58, 0.59, 0.62)
    S.add(BOX, TRS((0, -0.16, 0), s=(3000, 0.1, 3000)), Mat(srgb((78, 84, 58)), 1.0, 0.0, pat="cim", scale=0.05))
    if sehirli:
        sehir.cadde(S, x0=-300.0, x1=-150.0, lamba=0.25)
    S.add(BOX, TRS((225, -0.05, 0), s=(750, 0.1, sehir.YOL_W)), sehir.ASFALT)
    for k in range(76):
        S.add(BOX, TRS((-150 + 7.0 * k, 0.003, 0), s=(3.0, 0.01, 0.15)), sehir.CIZGI)
    for sz in (-1, 1):
        S.add(BOX, TRS((225, 0.002, sz * 4.2), s=(750, 0.01, 0.12)), sehir.CIZGI)
        for k in range(38):                         # kenar direkleri + bariyer
            S.add(BOX, TRS((-140 + 8.0 * k, 0.42, sz * 5.6), s=(0.10, 0.9, 0.10)), TU.CELIK_K)
        S.add(BOX, TRS((9, 0.68, sz * 5.55), s=(298, 0.28, 0.05)), TU.CELIK_A)
    for (tur, x, z) in araclar:
        arac_koy(S, tur, x, z)
    S.shadow_box = golge
    return S


def arac_koy(S, tur, x, z, T0=E4):
    T = T0 @ TRS((x, 0, z))
    if tur == "oto":
        arac.binek(S, T @ TRS((0, 0, 0), ry(math.pi / 2)), col=(0.42, 0.45, 0.50), lights=0.6, wheel_rot=-x / 0.34)
    elif tur == "itfaiye":
        GV.itfaiye(S, T, x * 0.1, 1.0)
    else:
        TU.kamyon(S, T, don=-x / 0.5, yuk={"kamyon": "kasa"}.get(tur, tur))


# --- fisyon: gelen notron, sikisip uzayan ve bolunen cekirdek (tau 0: carpma ani)
def fisyon(S, tau, c=(0, 0, 0), s=0.62, R=None, yon=(1.0, 0.12, 0.2), gelen=True, hiz=20.0, yay=1.0):
    global FIS
    if FIS is None:
        FIS = atom.compound_split()
    src, dst, grp, isp, cap = FIS
    c = np.asarray(c, float)
    R = np.eye(3) if R is None else R
    ex = fade(tau, 0.0, 0.25)
    st = fade(tau, 0.15, 0.9)
    sep = clamp01((tau - 0.8) / 2.6)
    Q = src * np.array([1 + 0.95 * st, 1 - 0.22 * st, 1 - 0.22 * st])
    pin = 1 - 0.62 * st * np.exp(-(Q[:, 0] / 2.6) ** 2)
    Q[:, 1] *= pin
    Q[:, 2] *= pin
    if sep > 0:
        cen = np.array([[-9.5, 0, 0], [12.5, 0, 0]])
        k = sm(clamp01(sep * 2.2))
        for i in range(len(Q)):
            if grp[i] < 2:
                Q[i] = Q[i] * (1 - k) + (dst[i] + cen[grp[i]]) * k + cen[grp[i]] * sep * 1.5 * yay
    P = (Q @ R.T) * s + c
    d = norm(np.asarray(yon, float))
    if gelen and tau < 0:
        pos = c + d * (6.2 * s - tau * hiz)
        atom.neutron(S, pos, s, glow=1.3, trail=[pos + d * (0.9 * s * j) for j in range(1, 14)])
    e = ex * (1 - 0.7 * sep) * 0.6
    if sep < 1:
        for i in range(len(P)):
            if grp[i] == 2:
                if sep <= 0:
                    S.add(SPH, TRS(tuple(P[i]), s=s), atom.NEUTRON)
                continue
            m = atom.PROTON if isp[i] else atom.NEUTRON
            if e > 0.02:
                m = m.but(emi=tuple(a + b for a, b in zip(m.emi, (0.5 * e, 0.22 * e, 0.05 * e))))
            S.add(SPH, TRS(tuple(P[i]), s=s), m)
    if 0 < tau < 2.2:
        S.particle(tuple(c), (9 + 12 * clamp01(tau)) * s, (1.0, 0.6, 0.22, 0.26 * ex * (1 - clamp01((tau - 0.9) / 1.3))), add=True)
    if sep > 0:
        for j, v in enumerate(((0.25, 1.0, 0.3), (0.55, -0.85, 0.35), (-0.35, 0.45, 0.95))):
            w = norm(np.asarray(v))
            L = sep * 2.6 * hiz
            if L < 95 * s:
                atom.neutron(S, c + w * L, s, glow=1.3, trail=[c + w * max(0.0, L - 0.9 * s * q) for q in range(1, 14)])


def atom_sahne(u):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb, S.bloom, S.bloom_th = 1.2, 0.55, 1.2
    atom.dust(S, u, n=90, R=60, a=0.1)
    return S


def fisyon_kare(u, cam, per=5.2, faz=0.0, R=None):
    S = atom_sahne(u)
    tau = (u - faz) % per - 1.4
    fisyon(S, tau, R=ry(0.25) if R is None else R)
    return ciz(S, cam, u)


# --- reaktor otoparki
OTO_X = dict(pwr=-30.0, bwr=-15.0, kandu=0.0, gaz=15.0, kure=30.0, sodyum=45.0)
OTO_AD = dict(pwr="Basınçlı su", bwr="Kaynar su", kandu="Ağır su", gaz="Grafit + gaz", kure="Küre yakıt", sodyum="Hızlı · sodyum")


def otopark(u, tek=None):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((-0.35, 0.55, 0.75))
    S.sun_col = (1.7, 1.55, 1.35)
    S.exposure = 0.74
    S.fog = (0.0012, 0.0, 0.0, 0.5)
    S.add(BOX, TRS((0, -0.2, 0), s=(3000, 0.1, 3000)), Mat(srgb((78, 84, 58)), 1.0, 0.0, pat="cim", scale=0.05))
    TU.cizgili_zemin(S, -37.5, 52.5, 15.0, -9.0, 11.0)
    for x in (-37.5, -7.5, 22.5, 52.5):
        santral.lamp_post(S, TRS((x, 0, -10.5), ry(-math.pi / 2)), h=11.0, on=0.0)
    for k in range(9):
        S.add(BOX, TRS((-34 + 11 * k, 1.6, -16.0), s=(10.8, 3.2, 0.4)), TU.BETON)
    ox = OTO_X
    if tek is None or "pwr" in tek:
        T = TRS((ox["pwr"], 3.0, 0))
        mat_kap(S, T, cut=1.0, head=True)
        kab_ici_m(S, T, cut=1.0, core_glow=0.05, rcca_ins=0.0)
        S.add(CYL, TRS((ox["pwr"], 0.2, 0), s=(3.6, 0.4, 3.6)), TU.BETON)
    if tek is None or "bwr" in tek:
        TU.bwr_kap(S, TRS((ox["bwr"], 4.2, 0)), u, boru=False, kaynama=0.5)
        S.add(CYL, TRS((ox["bwr"], 0.2, 0), s=(3.9, 0.4, 3.9)), TU.BETON)
    if tek is None or "kandu" in tek:
        T = TRS((ox["kandu"], 4.6, -0.5), ry(-0.95))
        TU.kandu(S, T)
        TU.ayak(S, T, -4.6)
    if tek is None or "gaz" in tek:
        T = TRS((ox["gaz"], 0.7, 0))
        TU.grafit_gaz(S, T, u, n=4, akis=0.7)
        S.add(BOX, T @ TRS((0, -0.35, -0.9), s=(8.6, 0.7, 3.4)), TU.BETON)
    if tek is None or "kure" in tek:
        T = TRS((ox["kure"], 1.9, 0), s=1.3)
        TU.kure_yatak(S, T, u, akis=0.5)
        S.add(CYL, TRS((ox["kure"], 0.2, 0), s=(2.6, 0.4, 2.6)), TU.BETON)
        for a in (3.6, 4.7, 5.8):
            S.add(CYL, TRS((ox["kure"] + 2.2 * math.cos(a), 1.0, 2.2 * math.sin(a)), s=(0.16, 2.0, 0.16)), TU.CELIK_K)
    if tek is None or "sodyum" in tek:
        TU.sodyum_kap(S, TRS((ox["sodyum"], 0.35, 0)), u, akis=0.8)
    santral.human(S, TRS((-22.5, 0, 6.0), ry(0.5)), col=srgb((60, 90, 140)))
    santral.human(S, TRS((8.0, 0, 7.0), ry(-0.4)), col=srgb((170, 120, 40)))
    S.shadow_box = ((7, 6, 0), 48)
    S.light((ox["pwr"], 9, 11), 18, (1, 0.97, 0.92), 0.5)
    S.light((ox["bwr"], 13, 13), 22, (1, 0.97, 0.92), 0.5)
    S.light((ox["sodyum"], 8, 13), 20, (1, 0.97, 0.92), 0.45)
    return S


def oto_etiket(img, cam, adlar, a, y=-1.6, size=30):
    for k in adlar:
        p = proj(cam, (OTO_X[k], y if y > 0 else 0.2, 10.0))
        if 150 < p[0] < 1770:
            etiket(img, OTO_AD[k], p[0], min(p[1] + 34, 985), a, size)


def bwr_sahne(u, insan=False, **kw):
    S = ic_sahne(16, (0, 9, 0), -4.2)
    TU.bwr_kap(S, E4, u, **kw)
    S.add(CYL, TRS((0, -4.0, 0), s=(4.4, 0.4, 4.4)), TU.BETON)
    if insan:
        santral.human(S, TRS((6.5, -4.2, 5.0), ry(-0.6)))
    m_isik(S, ((-8, 16, 16), 34, 0.95), ((5, 4, 13), 22, 0.6))
    return S


def kandu_sahne(u, makine=None, **kw):
    S = ic_sahne(9, (0, 0, 0), -4.6)
    TU.kandu(S, E4, u, **kw)
    TU.ayak(S, E4, -4.6)
    m_isik(S, ((9, 6, 9), 24, 0.9), ((-5, 5, 9), 22, 0.75))
    if makine is not None:
        for (dx, yon) in ((-makine, 1.0), (makine, -1.0)):
            sx = -1 if yon > 0 else 1
            TU.yakit_makinesi(S, TRS((sx * 3.72 + dx * 0 + sx * makine, 0.0, 0.0)), yon=yon)
            S.add(BOX, TRS((sx * (5.4 + makine), -2.7, 0), s=(0.45, 3.8, 0.45)), TU.CELIK_K)
            S.add(BOX, TRS((sx * (5.4 + makine), -4.4, 0), s=(3.0, 0.35, 2.0)), TU.SARI)
    return S


def demet_kay(S, f, a=1.0):
    """orta kanalda (y=0) demet dizisi: f 0..1 yeni demet soldan girer, sagdan eskisi cikar."""
    X = rz(math.pi / 2)
    for k in range(-1, 12):
        x = -3.0 + 0.25 + 0.5 * (k + f)
        yeni, eski = k == -1, k == 11
        m = Mat(srgb((70, 170, 120)), 0.6, 0.1, emi=(0.02, 0.22 * a, 0.10 * a)) if yeni else (
            Mat(srgb((220, 120, 50)), 0.6, 0.1, emi=(0.45 * a, 0.17 * a, 0.03 * a)) if eski else Mat(srgb((196, 170, 120)), 0.6, 0.2, emi=(0.16 * a, 0.10 * a, 0.03 * a)))
        S.add(CYL, TRS((x, 0, 0.03), X, (0.085, 0.45, 0.085)), m)


def sodyum_sahne(u, insan=True, **kw):
    S = ic_sahne(12, (0, 6, 0), -0.6)
    TU.sodyum_kap(S, E4, u, **kw)
    if insan:
        santral.human(S, TRS((8.6, -0.6, 3.2), ry(-0.6)))
    m_isik(S, ((-6, 12, 12), 30, 0.95), ((3, 3, 9), 16, 0.5))
    return S


def rbmk_sahne(u, **kw):
    S = Sahne()
    RB.salon(S)
    RB.kalp(S, u, **kw)
    return S


def grafit_sahne(u, n=6, akis=1.0):
    S = ic_sahne(7, (0, 2, 0), -0.7)
    TU.grafit_gaz(S, E4, u, n=n, akis=akis)
    S.add(BOX, TRS((0, -0.36, -0.9), s=((2 * n + 1) * 0.9 + 0.6, 0.68, 3.6)), TU.BETON)
    m_isik(S, ((-4, 5, 8), 20, 0.95), ((5, 3, 7), 14, 0.5))
    return S


def kure_sahne(u, **kw):
    S = ic_sahne(5, (0, 2, 0), -2.2)
    TU.kure_yatak(S, E4, u, **kw)
    for a in (3.4, 4.7, 6.0):
        S.add(CYL, TRS((1.75 * math.cos(a), -1.1, 1.75 * math.sin(a)), s=(0.12, 2.2, 0.12)), TU.CELIK_K)
    m_isik(S, ((-3, 5, 6), 16, 0.95), ((3, 1.5, 5), 10, 0.5))
    return S


def molekul_alani(S, u, agir=0.0, n=34, R=(34, 13, 16), seed=4, s=0.62, bos=None):
    rng = np.random.default_rng(seed)
    k = 0
    while k < n:
        p = rng.uniform(-1, 1, 3) * R
        if bos is not None and np.min(np.linalg.norm(bos - p, axis=1)) < 2.6:
            continue
        q = p + 0.35 * np.array([math.sin(u * 0.7 + k), math.cos(u * 0.6 + 2 * k), math.sin(u * 0.5 + 3 * k)])
        TU.molekul(S, tuple(q), agir, u + k * 1.7, s)
        k += 1


# --- notron yavaslamasi: kirik yol, her carpismada daha yavas
_YP = np.array([(-34, 3, 4), (-20, -5, 0), (-10, 5, 3), (-3, -4, -2), (3, 3, 2), (7, -2, 0), (10.5, 2, 1), (13.5, 0, 0)], float)
_YH = np.array([24.0, 18.0, 13.0, 9.0, 6.5, 5.0, 4.0])
_YT = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_YP, axis=0), axis=1) / _YH)])


def yavaslama(u, v):
    S = atom_sahne(u)
    c = np.array([18.0, 0, 0])
    per = _YT[-1] + 5.0
    w = v % per
    molekul_alani(S, u, bos=np.vstack([_YP, (_YP[1:] + _YP[:-1]) / 2, [c, c + (4, 0, 0), c + (0, 4, 0), c - (0, 4, 0)]]), n=30, seed=7)
    for p in _YP[1:-1]:
        TU.molekul(S, tuple(p + np.array([0, 1.9 * np.sign(p[1]), 0])), 0.0, u, 0.62)
    hz = 0.0
    if w < _YT[-1]:
        def kon(t):
            t = max(0.0, t)
            i = min(len(_YH) - 1, int(np.searchsorted(_YT, t, "right")) - 1)
            f = (t - _YT[i]) / (_YT[i + 1] - _YT[i])
            return _YP[i] * (1 - f) + _YP[i + 1] * f, i
        p, i = kon(w)
        hz = _YH[i] / _YH[0]
        atom.neutron(S, p, 0.5, glow=1.4, trail=[kon(w - 0.025 * k)[0] for k in range(1, 18)])
    fisyon(S, w - _YT[-1] if w > _YT[-1] else -99.0, c=c, s=0.36, gelen=False, hiz=14.0, R=ry(0.5))
    return S, hz


# --- iki tank: su notronun bir kismini yutar, agir su neredeyse hic yutmaz
def iki_tank(u):
    S = ic_sahne(7, (0, 2, 0), 0.0)
    for (cx, agir, seed) in ((-3.6, 0, 3), (3.6, 1, 8)):
        S.add(BOX, TRS((cx, 0.15, 0), s=(5.6, 0.3, 2.6)), TU.CELIK_K)
        S.add(BOX, TRS((cx, 1.95, 0), s=(5.2, 3.2, 2.2)), Mat(srgb((40, 120, 160) if not agir else (44, 140, 140)), 0.9, 0.0, alpha=0.30))
        for sx in (-1, 1):
            for sz in (-1, 1):
                S.add(BOX, TRS((cx + sx * 2.65, 1.95, sz * 1.15), s=(0.10, 3.3, 0.10)), TU.CELIK_A)
        for sz in (-1, 1):
            S.add(BOX, TRS((cx, 3.6, sz * 1.15), s=(5.4, 0.10, 0.10)), TU.CELIK_A)
        rng = np.random.default_rng(seed)
        for k in range(16):
            y0, z0 = rng.uniform(0.7, 3.2), rng.uniform(-0.5, 0.9)
            f = (u * 0.16 + k / 16 + rng.uniform(0, 0.02)) % 1.0
            dur = 0.30 + 0.45 * rng.uniform() if (not agir and k % 3 == 0) else 2.0       # sudaki her uc notrondan biri yolda yutulur (temsili)
            am = rng.uniform(0.15, 0.30)

            def kn(q):
                b = clamp01((q - 0.12) / 0.3)
                return np.array([cx - 3.6 + 7.2 * q, y0 + am * b * math.sin(q * 26 + k), 1.24 + 0.02 * (k % 4)])
            if f < dur:
                for j in range(10):
                    q = f - 0.006 * j
                    if q > 0:
                        S.particle(tuple(kn(q)), 0.13 * (1 - 0.07 * j), (0.45, 0.75, 1.0, 0.85 * (1 - j / 10)), add=True)
            elif f < dur + 0.10:
                g = 1 - (f - dur) / 0.10
                S.particle(tuple(kn(dur)), 0.18 + 0.30 * (1 - g), (1.0, 0.45, 0.2, 0.8 * g), add=True)
    m_isik(S, ((-4, 6, 7), 18, 0.8), ((4, 6, 7), 18, 0.8))
    return S


# --- uc sogutucu: su, gaz, sivi metal (yari saydam borular)
def uc_boru(u):
    S = ic_sahne(5, (0, 1.6, 0), 0.0)
    X = rz(math.pi / 2)
    for i, (y, col, al) in enumerate(((3.1, (50, 130, 180), 0.34), (1.95, (150, 160, 170), 0.10), (0.8, (112, 118, 128), 0.85))):
        S.add(CYL, TRS((0, y, 0), X, (0.36, 9.0, 0.36)), Mat(srgb(col), 0.62 if i == 2 else 0.9, 0.5 if i == 2 else 0.0, alpha=al))
        for x in (-4.5, -1.5, 1.5, 4.5):
            S.add(("ub_h", lambda: m_torus(0.40, 0.05, 48, 10)), TRS((x, y, 0), X), TU.CELIK_K)
            S.add(BOX, TRS((x, 1.8, -0.62), s=(0.12, 3.6, 0.12)), TU.CELIK_K)
            S.add(BOX, TRS((x, y, -0.5), s=(0.10, 0.10, 0.24)), TU.CELIK_K)
        rng = np.random.default_rng(i)
        n = (90, 60, 90)[i]
        for k in range(n):
            f = (u * (0.10, 0.22, 0.08)[i] * rng.uniform(0.85, 1.15) + rng.uniform()) % 1.0
            a, r = rng.uniform(0, 6.28), 0.30 * math.sqrt(rng.uniform())
            c = renk_su(f)
            z = 0.40
            S.particle((-4.5 + 9 * f, y + r * math.cos(a), z), (0.045, 0.075, 0.05)[i], (c[0], c[1], c[2], (0.75, 0.35, 0.8)[i]), add=True)
    m_isik(S, ((-3, 4, 6), 14, 0.9), ((3, 3, 5), 12, 0.6))
    return S


# --- masada kalem ve grafit
def kalem_masa(u):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.03, 0.026, 0.024)
    S.sun_dir = norm((-0.5, 0.62, 0.5))
    S.sun_col = (1.25, 1.1, 0.92)
    S.amb, S.env = 0.5, 0.4
    S.exposure = 0.95
    S.shadow_box = ((0, 0.01, 0), 0.14)
    S.add(BOX, TRS((0, -0.01, 0), s=(1.6, 0.02, 1.0)), Mat(srgb((116, 84, 58)), 0.88, 0.0, pat="ahsap", scale=3.0))
    S.add(BOX, TRS((0.0, 0.0008, 0.02), ry(0.12), (0.21, 0.0012, 0.148)), Mat(srgb((176, 172, 162)), 0.95))
    TU.kalem(S, TRS((0.035, 0.0062, 0.030), ry(0.42) @ rz(-0.045)))
    for k in range(26):                                   # kagitta grafit cizgi
        x = -0.045 + k * 0.0034
        S.add(BOX, TRS((x, 0.0017, -0.022 + 0.010 * math.sin(k * 0.55)), ry(-0.5 * math.cos(k * 0.55)), (0.0042, 0.0003, 0.0011)), Mat(srgb((62, 64, 70)), 0.8))
    S.add(("km_blok", lambda: santral.m_chamfer_box(0.05, 0.035, 0.05, 0.002)), TRS((0.098, 0.0185, -0.045), ry(0.5)), Mat(srgb((62, 64, 70)), 0.75, 0.1, pat="beton", scale=14.0))
    S.light((0.10, 0.22, 0.12), 0.5, (1.0, 0.86, 0.66), 0.6)
    return S


# --- hizli notron zinciri
_HC = [np.array((-20.0, 1.0, 0.0)), np.array((6.0, 9.0, -3.0)), np.array((9.0, -9.0, 3.0))]


def hizli(u, v, per=6.4):
    S = atom_sahne(u)
    w = v % per
    yol = [(np.array((-52.0, 2.0, 4.0)), 0, 0.0, 0.8), (_HC[0], 1, 1.6, 2.5), (_HC[0], 2, 1.6, 2.6)]
    for (p0, h, t0, t1) in yol:
        if t0 <= w < t1:
            def kn(t):
                f = clamp01((t - t0) / (t1 - t0))
                return p0 * (1 - f) + _HC[h] * f
            p = kn(w)
            atom.neutron(S, p, 0.5, glow=1.5, trail=[kn(w - 0.012 * k) for k in range(1, 22)])
    for h, t in enumerate((0.8, 2.5, 2.6)):
        fisyon(S, w - t if w > t else -99.0, c=_HC[h], s=0.42, gelen=False, hiz=17.0, R=ry(0.6 + h) @ rz(0.5 * h), yay=0.7)
    return S


# --- U-238 yigini: 140'a 1
def oran_alani(u, ac=1.0):
    S = ic_sahne(4, (0, 1, 0), -0.02)
    N = 141
    GR = Mat(srgb((92, 108, 128)), 0.7, 0.1)
    AM = Mat(srgb((228, 150, 50)), 0.6, 0.05, emi=(0.30, 0.14, 0.03))
    k = 0
    for i in range(12):
        for j in range(12):
            if k >= N:
                break
            m = AM if (i, j) == (6, 6) else GR
            y = 0.16 + (0.22 + 0.05 * math.sin(u * 2.0) if (i, j) == (6, 6) else 0.0) * ac
            S.add(SPH, TRS(((i - 5.5) * 0.40, y, (j - 5.5) * 0.40), s=0.16), m)
            k += 1
    m_isik(S, ((-3, 4, 4), 12, 0.8),)
    return S


def donusum(u, v):
    """U-238 bir notron yutar, sonunda plutonyuma donusur (renk degisimi)."""
    S = atom_sahne(u)
    c238 = atom.get("U238")
    w = v % 8.0
    k = fade(w, 1.7, 2.7)
    if w < 1.4:
        p = np.array([5.0 + (1.4 - w) * 26, 2.0, 3.0])
        atom.neutron(S, p, 0.62, glow=1.4, trail=[p + np.array([0.6 * q, 0.02 * q, 0.03 * q]) for q in range(1, 14)])
    g = win(w, 1.35, 2.6, 0.4)
    R = ry(0.25 * u) @ rx(0.2)
    P = (c238.P @ R.T) * 0.62
    for i in range(len(P)):
        m = atom.PROTON if c238.isp[i] else atom.NEUTRON
        m = m.but(emi=tuple(a + b for a, b in zip(m.emi, (0.35 * g + 0.02 * k, 0.16 * g + 0.20 * k, 0.05 * g + 0.10 * k))))
        S.add(SPH, TRS(tuple(P[i]), s=0.62), m)
    for t0, d in ((1.8, (0.5, 0.8, 0.3)), (2.4, (-0.7, 0.5, 0.5))):       # iki beta bozunmasi
        q = w - t0
        if 0 < q < 1.3:
            for j in range(10):
                L = 5 + max(0.0, q - 0.012 * j) * 45
                S.particle(tuple(np.array(norm(np.array(d))) * L), 0.7, (1.0, 0.66, 0.25, 0.6 * (1 - j / 10) * (1 - q / 1.3)), add=True)
    return S, k


# --- fabrika: uretim hattinda moduller
def fabrika(u):
    S = ic_sahne(20, (0, 4, 0), 0.0)
    S.sun_dir = norm((-0.3, 0.9, 0.4))
    DUV = Mat(srgb((96, 104, 112)), 0.9, 0.0, pat="boya", scale=0.2)
    S.add(BOX, TRS((0, 9, -16), s=(110, 18, 0.5)), DUV)
    for k in range(13):
        x = -48 + 8 * k
        S.add(BOX, TRS((x, 9, -15.4), s=(0.6, 18, 0.7)), TU.CELIK_K)
        S.add(BOX, TRS((x + 4, 12.5, -15.7), s=(5.0, 3.4, 0.1)), Mat(srgb((90, 110, 126)), 0.7, emi=(0.16, 0.20, 0.24)))
    for z in (-12.5, 9.5):
        S.add(BOX, TRS((0, 13.5, z), s=(110, 0.9, 0.6)), TU.SARI)
    vx = -6.0 + 5.0 * math.sin(u * 0.12)
    for dz in (-1.2, 1.2):
        S.add(BOX, TRS((vx + dz, 14.6, -1.5), s=(0.7, 1.1, 22.5)), TU.SARI)
    S.add(BOX, TRS((vx, 14.0, -3.0), s=(2.4, 1.0, 2.0)), TU.CELIK_K)
    kan = 8.2 + 0.5 * math.sin(u * 0.4)
    S.add(CYL_LO, align((vx, 14, -3.0), (vx, kan, -3.0), 0.06), TU.CELIK_K)
    TU.modul(S, TRS((vx, kan - 2.0, -3.0), s=0.9))
    for z, x0 in ((-9.5, -24.0), (3.6, -16.0)):
        for k in range(4):
            x = x0 + 18.0 * k
            for dx in (-4.0, 4.0):
                S.add(BOX, TRS((x + dx, 0.55, z), s=(0.8, 1.1, 3.2)), TU.SARI)
            TU.modul(S, TRS((x, 2.25, z), s=0.9))
    for (x, z, r) in ((-7.0, 6.6, 2.6), (5.0, 6.9, 3.4), (12.5, -1.0, 1.0), (-20, 0.0, 0.4)):
        santral.human(S, TRS((x, 0, z), ry(r)), col=srgb((60, 90, 140)))
    rng = np.random.default_rng(int(u * 30) % 97)
    if (u * 0.8) % 1.0 < 0.55:                              # kaynak kivilcimi
        for k in range(22):
            q = rng.uniform()
            S.particle((4.2 + rng.normal(0, 0.35) * q, 3.3 - 1.6 * q * q + 0.3 * q, 5.2 + 0.4 * q), 0.035, (1.0, 0.75, 0.4, 0.9 * (1 - q)), add=True)
    m_isik(S, ((-14, 11, 6), 30, 0.7), ((12, 11, 6), 30, 0.7), ((0, 6, 12), 20, 0.5))
    return S


def saha_kurulum(u, k):
    """hazir modul vincle betondan yuvasina iner. k 0..1."""
    S = disari(u, 0.25, plant=False)
    S.add(BOX, TRS((0, -0.55, 0), s=(120, 0.1, 90)), Mat(srgb((120, 112, 98)), 1.0, 0.0, pat="toprak", scale=0.2))
    TU.portal_vinc(S, TRS((0, 0, 0)), w=26.0, h=24.0, kanca=21.5 - 10.5 * k)
    S.add(("yuva", lambda: B.m_kabuk([(3.6, -0.5), (3.6, 2.2)], 1.3, 0, 2 * math.pi, 64)), E4, TU.BETON)
    S.add(CYL, TRS((0, -0.45, 0), s=(2.3, 0.1, 2.3)), Mat(srgb((18, 18, 20)), 1.0))
    TU.modul(S, TRS((0, 13.2 - 10.5 * k, 0)), dik=True)
    S.add(CYL, TRS((9.5, 0.85, -2), s=(3.6, 2.7, 3.6)), TU.BETON)
    S.add(CYL, TRS((9.5, 2.3, -2), s=(3.2, 0.3, 3.2)), TU.CELIK_K)
    TU.kamyon(S, TRS((-24.0, -0.5, -12.0)), yuk="modul")
    santral.building(S, TRS((30, -0.5, -40)), 44, 14, 22)
    santral.building(S, TRS((-24, -0.5, -48)), 30, 9, 16)
    for (x, z, r) in ((-6.5, 6.0, 1.0), (6.0, 7.0, -0.8), (-8.0, 4.5, 1.3)):
        santral.human(S, TRS((x, -0.5, z), ry(r)), col=srgb((170, 120, 40)))
    S.shadow_box = ((0, 8, 0), 34)
    return S


def deniz(u, cam=None):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((0.5, 0.42, 0.6))
    S.exposure = 0.78
    S.add(BOX, TRS((0, -0.55, 0), s=(9000, 0.1, 9000)), Mat(srgb((20, 48, 62)), 0.42, 0.0, pat="su", scale=0.06))
    rng = np.random.default_rng(2)
    for k in range(26):                                      # ufukta kiyi tepeleri
        S.add(SPH_LO, TRS((-1500 + 120 * k + rng.uniform(-40, 40), -40, -1700 + rng.uniform(-120, 120)), s=(260, rng.uniform(80, 170), 160)), Mat(srgb((70, 78, 76)), 1.0, 0.0, pat="toprak", scale=0.01))
    S.shadow_box = ((0, 15, 0), 90)
    return S


def tuz_sahne(u):
    S = ic_sahne(8, (2, 2.5, 0), -1.4)
    TU.tuz_dongusu(S, E4, u)
    S.add(CYL, TRS((0, -1.1, 0), s=(2.2, 0.6, 2.2)), TU.BETON)
    S.add(CYL, TRS((5.0, -1.1, 0), s=(1.1, 0.6, 1.1)), TU.BETON)
    m_isik(S, ((-3, 6, 7), 18, 0.8),)
    S.light((0, 2.5, 2.5), 6, (1.0, 0.6, 0.28), 0.7)
    return S


def kiyi_santral(u):
    """deniz kiyisinda dort uniteli santral (genel, temsili)."""
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((-0.5, 0.42, 0.62))
    S.exposure = 0.78
    S.add(BOX, TRS((0, -2.1, 0), s=(9000, 0.1, 9000)), Mat(srgb((22, 54, 68)), 0.45, 0.0, pat="su", scale=0.06))
    S.add(BOX, TRS((0, -1.5, -196), s=(640, 3.4, 380)), Mat(srgb((116, 108, 94)), 1.0, 0.0, pat="toprak", scale=0.08))
    S.add(BOX, TRS((0, 0.1, -3.0), s=(640, 1.6, 5.0)), TU.BETON)
    S.add(BOX, TRS((0, 0.23, -26), s=(600, 0.1, 9.0)), sehir.ASFALT)
    rng = np.random.default_rng(3)
    for k in range(20):
        S.add(SPH_LO, TRS((-900 + 95 * k, -30, -620 + rng.uniform(-70, 40)), s=(190, rng.uniform(110, 210), 170)), Mat(srgb((84, 92, 68)), 1.0, 0.0, pat="cim", scale=0.02))
    for k in range(4):
        x = -165 + 110 * k
        santral.containment_pwr(S, TRS((x, 0.2, -110)))
        santral.building(S, TRS((x + 4, 0.2, -62)), 52, 22, 30)
        santral.building(S, TRS((x + 38, 0.2, -108)), 20, 16, 26)
    S.shadow_box = ((0, 15, -80), 220)
    return S


def basinc_karsi(img, a):
    kutu(img, 1300, 640, 1880, 900, a, op=0.66)
    yazi_sol(img, "Basınç", 1340, 685, a, 34, MUTED, F_SB)
    yazi_sol(img, "Basınçlı su", 1340, 745, a, 32, WHITE, F_B)
    yatay(img, 1560, 727, 270, 34, 1.0, keskin(a), AMBER)
    yazi_sol(img, "Kaynar su", 1340, 825, a, 32, WHITE, F_B)
    yatay(img, 1560, 807, 270, 34, 0.5, keskin(a), CYAN)


# ================================================================= Bolum 13 ortak
import uc_cer as UC
import uc_fuk as FK
import doz as DZ


def kc(u, a, b, e0, e1, g0, g1=None, fov=46, **kw):
    """a..b arasinda e0'dan e1'e yavas, surekli kamera."""
    s = clamp01((u - a) / max(0.1, b - a))
    s = 0.6 * s + 0.4 * sm(s)
    g1 = g0 if g1 is None else g1
    m = lambda p, q: tuple(np.asarray(p, float) * (1 - s) + np.asarray(q, float) * s)
    return Cam(m(e0, e1), m(g0, g1), fov=fov, **kw)


def ad(img, txt, a, y=190, size=46, col=AMBER):
    etiket(img, txt, 960, y, a, size, col)


def gun_sahne(poz=0.82, golge=((0, 20, 0), 300), sis=0.00045, aksam=0.0):
    S = Sahne()
    gunduz(S)
    S.exposure = poz
    S.fog = (sis, 0.004, 0.0, 0.7)
    S.shadow_box = golge
    if aksam > 0:
        S.sun_dir = norm((0.80, 0.18, 0.42))
        S.sun_col = (2.3, 1.5, 0.95)
        S.sky_hor = (0.80, 0.62, 0.50)
        S.exposure = 0.9
    return S


def masa_sahne(fn, *a):
    S = Sahne()
    ic_mekan(S)
    S.shadow_box = ((0, 0.1, 0), 1.0)
    S.sun_dir, S.sun_col = norm((-0.4, 0.7, 0.5)), (1.1, 1.0, 0.86)
    S.amb, S.env, S.exposure = 0.5, 0.4, 0.95
    fn(S, *a)
    S.light((-0.6, 0.8, 0.3), 2.0, (1.0, 0.88, 0.7), 0.7)
    return S


def oda_sahne(u, alarm=0.0, isik=1.0):
    return GV.kontrol_odasi(u, alarm, isik)


def guc(img, u, val, a, x=1770):
    guc_cubugu(img, x, 300, 420, val, a, "GÜÇ")


def saat(img, txt, a, x=960, y=200, size=84):
    """buyuk sayisal saat."""
    kutu(img, x - 260, y - 70, x + 260, y + 66, a, op=0.72)
    label(img, txt, x, y, a, size, AMBER, F_XB)


def _don(u, t0, sure, w=2.4):
    """hizi t0'dan sonra sure icinde sifira inen donme acisi (integral)."""
    x = max(0.0, min(u - t0, sure))
    return w * (min(u, t0) + x - x * x / (2 * sure))


def san(golge=((0, 10, 0), 300), poz=0.8, aksam=0.0, gece_=False, sis=0.0004):
    if gece_:
        S = Sahne()
        gece(S)
        S.exposure = 1.9
        S.shadow_box = golge
        return S
    return gun_sahne(poz, golge, sis, aksam=aksam)


def _nokta(img, cam, p, txt, a, dy=-40, size=34, col=WHITE):
    q = proj(cam, p)
    etiket(img, txt, q[0], q[1] + dy, a, size, col)


def karart(S, f):
    """elektriksiz oda: ekran, lamba ve gosterge isiklari f'ye kadar soner."""
    S.items = [(q[0], q[1], q[2], q[3].but(emi=tuple(f * c for c in q[3].emi))) for q in S.items]
    return S


def seviye_etiket(img, cam, y, a, txt="Su seviyesi", x=-3.3):
    q = proj(cam, (x, y, 0.3))
    cizgi(img, (q[0] - 70, q[1]), q, a, (130, 196, 240), 4)
    etiket(img, txt, q[0] - 210, q[1], a, 34, (170, 214, 245))


def ic20(u, c=(0, 8, 0), r=14, z0=-4.2, isik=((-8, 16, 16), 34, 0.85)):
    S = ic_sahne(r, c, z0)
    m_isik(S, isik)
    return S


def tava_sahne(u, alev, cizir, poz=1.0, yan=1.0):
    S = gece_mutfagi(u)
    S.items = []
    MKT.mutfak(S, pencere=0.10 * yan)
    MKT.ocak(S, TRS((0, 0.9, 0)), alev=0)
    FK.alev(S, TRS((0, 0.9, 0)), u, alev)
    FK.tava(S, TRS((0, 0.948, 0), ry(0.7)), u, cizir)
    S.exposure *= poz
    return S


def isinim_egrisi(img, x0, y0, w, h, k, a):
    """bozunma isisi: dururken %7, bir gun sonra %1."""
    if a <= 0.01:
        return
    kutu(img, x0 - 120, y0 - 90, x0 + w + 90, y0 + h + 110, a)
    label(img, "BOZUNMA ISISI", x0 + w / 2 - 10, y0 - 50, a, 34, CYAN, F_B)
    cizgi(img, (x0, y0), (x0, y0 + h), a * 0.7, WHITE, 3)
    cizgi(img, (x0, y0 + h), (x0 + w, y0 + h), a * 0.7, WHITE, 3)
    f = lambda t: 7.0 * (1 + 8640 * t) ** (-0.2147)
    P = [(x0 + w * t, y0 + h * (1 - f(t) / 7.6)) for t in np.concatenate([np.linspace(0, 0.02, 14) ** 1.0, np.linspace(0.025, 1, 50)]) if t <= k + 1e-6]
    for p, q in zip(P[:-1], P[1:]):
        cizgi(img, p, q, a, AMBER, 6)
    label(img, "%7", x0 + 74, y0 + 18, a, 50, AMBER, F_XB)
    if k > 0.97:
        label(img, "%1", x0 + w - 10, y0 + h * (1 - 1.0 / 7.6) - 44, a, 50, AMBER, F_XB)
    label(img, "Durduğu an", x0 + 70, y0 + h + 44, a, 30, WHITE, F_SB)
    label(img, "1 gün sonra", x0 + w - 60, y0 + h + 44, a, 30, WHITE, F_SB)


# ================================================================= SAHNE 1 · kapatilan ocak
S1 = dict(uc=at(0, "Üçü çalışıyor"), saat=at(0, "Saat ikiyi"), sar=at(0, "Sarsıntı iki"), buy=at(0, "Büyüklüğü"), alg=at(0, "Algılayıcılar"), kon=at(0, "Kontrol çubukları"), tam=at(0, "Tam tasarlandığı"), bun=at(0, "Buna rağmen"), sim=at(0, "Şimdi mutfağı"),
          kap=at(0, "Ocağı kapattın"), alev=at(0, "Alev yok"), rea=at(0, "Reaktör de böyledir"), bir=at(0, "biriken parçalanma"), boz=at(0, "Buna bozunma"), dur=at(0, "Durduğu anda"), gun=at(0, "Bir gün sonra"), ust=at(0, "Üstelik tava"),
          kalp=at(0, "Reaktör kalbi ise"), peki=at(0, "Peki o su"))


def s1_kiyi(v, u):
    cam = kc(u, -1, S1["saat"] + 1, (-400, 120, 390), (-300, 78, 300), (70, 5, -30), (40, 8, -30), fov=44, far=9000)
    S = san()
    FK.santral_kiyi(S, u)
    img = ciz(S, cam, u)
    cardl(img, ["11 Mart 2011"], 960, 190, win(u, 0.8, 5.2), 62, amber=True)
    a = win(u, S1["uc"], S1["saat"] + 0.2)
    for i in range(6):
        ac = i < 3
        _nokta(img, cam, (FK.UX[i], FK.UY[i] + 49, -45), "%d" % (i + 1), a, -34, 44, (150, 230, 190) if ac else (176, 186, 200))
    ad(img, "1-3: çalışıyor · 4-6: bakımda", a, 190, 46)
    return img


def s1_sarsinti(v, u):
    t0 = S1["saat"]
    g = fade(u, t0 + 1.2, t0 + 2.6) * (1 - 0.35 * fade(u, S1["buy"], S1["alg"]))
    cam = kc(u, t0 - 1, S1["alg"] + 1, (-270, 30, 150), (-250, 24, 118), (-130, 16, -30), fov=46, far=9000)
    e, tg = np.array(cam.eye, float), np.array(cam.tgt, float) if hasattr(cam, "tgt") else np.array((-130.0, 16.0, -30.0))
    d = g * np.array([0.55 * math.sin(u * 23) + 0.3 * math.sin(u * 37), 0.35 * math.sin(u * 29 + 1), 0.0])
    cam = Cam(tuple(e + d), tuple(tg - 1.4 * d), fov=46, far=9000)
    S = san()
    FK.santral_kiyi(S, u)
    img = ciz(S, cam, u)
    saat(img, "14.46", win(u, t0 + 0.3, S1["sar"] + 0.2))
    ad(img, "2 dakikadan uzun", win(u, S1["sar"] + 0.4, S1["buy"] + 0.1), 190, 48, WHITE)
    cardl(img, ["Büyüklük 9,0"], 960, 200, win(u, S1["buy"], S1["alg"] + 0.2), 66, amber=True)
    return img


def s1_cubuk(v, u):
    t0 = S1["alg"]
    q = sm((u - S1["kon"] - 0.2) / 2.2)
    S = ic20(u)
    FK.kap(S, E4, u, sev=12.2, isi=0.0, kaynama=0.9 * (1 - 0.7 * q), cubuk=q)
    S.light((0, 7.6, 3.2), 6, (0.5, 0.75, 1.0), 0.9 * (1 - q))
    cam = kc(u, t0 - 1, S1["bun"] + 1, (5.5, 9.5, 21), (2.5, 7.6, 17), (0, 7.6, 0), fov=44, near=0.05, far=200)
    img = ciz(S, cam, u)
    a = win(u, t0 + 0.2, S1["bun"] + 0.2)
    kutu(img, 110, 330, 610, 560, a)
    label(img, "SARSINTI ALGILAYICISI", 360, 374, a, 30, CYAN, F_B)
    P = []
    for i in range(110):
        w = i / 109
        tt = u - (1 - w) * 3.2
        z = fade(tt, t0 - 2.4, t0 - 0.6) * (1 - 0.5 * fade(tt, S1["kon"], S1["bun"]))
        P.append((140 + 440 * w, 470 + 62 * z * math.sin(tt * 21) * (0.55 + 0.45 * math.sin(tt * 5.3 + 1))))
    for p, r in zip(P[:-1], P[1:]):
        cizgi(img, p, r, a, AMBER, 3)
    ad(img, "Kontrol çubukları kalpte", win(u, S1["kon"] + 0.6, S1["tam"] + 0.1), 170, 46)
    ad(img, "Üç reaktör de durdu", win(u, S1["tam"] + 0.1, S1["bun"] + 0.2), 170, 50)
    guc(img, u, 0.92 * (1 - q) + 0.07 * q, a)
    return img


def s1_uc(v, u):
    t0 = S1["bun"]
    k = fade(u, t0 - 0.5, t0 + 1.1)
    S = ic20(u, r=20, isik=((-14, 18, 20), 44, 0.35))
    S.exposure *= 0.8
    FK.uc_kap(S, u, (k, k, k), (12.2 - 6.4 * k,) * 3, 0.3)
    cam = kc(u, t0 - 1, S1["sim"] + 1, (0, 9, 30), (0, 8.4, 25), (0, 7.8, 0), fov=46, near=0.05, far=200)
    img = ciz(S, cam, u)
    cardl(img, ["Durdular. Ama üçünün de kalbi eridi."], 960, 170, win(u, t0 - 0.2, S1["sim"] + 0.1), 54, amber=True)
    return img


def s1_tava(v, u):
    t0 = S1["sim"]
    al = 1 - fade(u, S1["kap"] + 0.2, S1["kap"] + 0.7)
    S = tava_sahne(u, al, 1.0)
    cam = kc(u, t0 - 1, S1["rea"] + 1, (0.50, 1.24, 0.72), (0.24, 1.26, 0.48), (0.02, 0.95, 0), (0.0, 0.955, 0.02), fov=40, near=0.02, far=30)
    img = ciz(S, cam, u)
    ad(img, "Ocak: KAPALI", win(u, S1["alev"] - 0.2, S1["alev"] + 3.4), 180, 50)
    ad(img, "Tava: hâlâ sıcak", win(u, S1["alev"] + 3.8, S1["rea"] + 0.2), 180, 50)
    return img


def s1_bozunma(v, u):
    t0 = S1["rea"]
    cam = kc(u, t0 - 1, S1["dur"] + 1, (9, 12, 92), (4, 6, 80), (0, 0, 0), fov=44, near=0.5, far=900)
    img = ciz(bozunma(u), cam, u)
    ad(img, "Tepkime durur, parçalanma ürünleri ısı vermeyi sürdürür", win(u, S1["bir"] - 0.6, S1["boz"] + 0.1), 180, 42, WHITE)
    cardl(img, ["Bozunma ısısı"], 960, 190, win(u, S1["boz"], S1["dur"] + 0.2), 64, amber=True)
    return img


def s1_egri(v, u):
    t0 = S1["dur"]
    S = ic20(u)
    FK.kap(S, E4, u, sev=12.2, isi=0.0, kaynama=0.6)
    S.light((0, 7.6, 3.2), 6, (1.0, 0.62, 0.32), 0.9 - 0.6 * fade(u, t0 + 1, S1["ust"]))
    cam = kc(u, t0 - 1, S1["ust"] + 1, (8.2, 9, 19), (7.6, 8, 17), (5.0, 7.6, 0), fov=44, near=0.05, far=200)
    img = ciz(S, cam, u)
    k = clamp01((u - t0 - 0.8) / max(2.0, S1["gun"] + 1.4 - t0 - 0.8))
    isinim_egrisi(img, 1130, 330, 560, 380, k ** 1.6, win(u, t0 + 0.2, S1["ust"] + 0.2))
    return img


def s1_su(v, u):
    t0 = S1["ust"]
    k = clamp01((u - S1["kalp"]) / max(2.0, S1["peki"] - S1["kalp"]))
    if u < S1["kalp"] - 0.35:
        pass
    S = ic20(u)
    FK.kap(S, E4, u, sev=12.2 - 3.4 * k, isi=0.5 * k, kaynama=1.0)
    cam = kc(u, t0 - 1, S1["peki"] + 1, (-3.5, 9.4, 18), (-1.5, 8.2, 15), (0, 7.8, 0), fov=44, near=0.05, far=200)
    img = ciz(S, cam, u)
    a = win(u, S1["kalp"] + 0.2, S1["peki"] + 0.2)
    seviye_etiket(img, cam, 12.2 - 3.4 * k, a)
    ad(img, "Kalp su ister, hem de günlerce", a, 170, 48)
    return img


def s1_soru(v, u):
    t0 = S1["peki"]
    cam = kc(u, t0 - 1, DURS[0] + 2, (-210, 34, 190), (-150, 40, 210), (10, 14, -20), fov=46, far=9000)
    S = san(aksam=0.0)
    FK.santral_kiyi(S, u)
    img = ciz(S, cam, u)
    cardl(img, ["Reaktörler durduğu halde", "neden ısındı?"], 960, 220, win(u, t0 + 0.3, DURS[0] + 1.5), 58, amber=True)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_kiyi), (S1["saat"] - 0.4, s1_sarsinti), (S1["alg"] - 0.4, s1_cubuk), (S1["bun"] - 0.4, s1_uc), (S1["sim"] - 0.4, s1_tava), (S1["rea"] - 0.4, s1_bozunma), (S1["dur"] - 0.4, s1_egri), (S1["ust"] - 0.4, s1_su), (S1["peki"] - 0.4, s1_soru)], xf=0.7)


# ================================================================= SAHNE 2 · ilk kirk dakika
S2 = dict(dis=at(1, "Dışarıdan gelen"), pan=at(1, "Panik yok"), diz=at(1, "Dizel jeneratörler"), sim=at(1, "Şimdi iş"), eski=at(1, "Birinci ünitede eski"), buh=at(1, "Reaktörden çıkan"), son=at(1, "Sonra kendi"), pom=at(1, "Pompa bile"), tan=at(1, "Tanklarda sekiz"),
          iki=at(1, "İkinci ve üçüncü"), rea=at(1, "Reaktörün kendi"), turb=at(1, "Türbin de"), yani=at(1, "Yani tava"), guc=at(1, "Birinci ünitenin soğutması"), ope=at(1, "Operatörler kurala"), celik=at(1, "Reaktörün çelik"), ulu=at(1, "Uluslararası Atom"), bu=at(1, "Bu ana kadar"), ama=at(1, "Ama deprem"), ve=at(1, "Ve deniz"))


def s2_hat(v, u):
    S = san(((-20, 10, 0), 170))
    k = 1.0 - math.exp(-max(0, u - 1.6) * 1.6)
    FK.hatlar(S, u, kop=k, sar=1 - fade(u, 4, 7))
    cam = kc(u, -1, S2["pan"] + 1, (-105, 7, 66), (-78, 11, 58), (-20, 17, 0), fov=46, far=5000)
    img = ciz(S, cam, u)
    ad(img, "Dış elektrik: YOK", win(u, S2["dis"], S2["pan"] + 0.2), 190, 54)
    return img


def bod_sahne(u, **kw):
    S = ic_sahne(24, (2, -1, 0), -9.9)
    FK.bodrum(S, u, **kw)
    return S


def s2_dizel(v, u):
    t0 = S2["pan"]
    c = fade(u, S2["diz"] - 0.3, S2["diz"] + 0.7)
    cam = kc(u, t0 - 1, S2["sim"] + 1, (3, 3.0, 31), (-2, -1.5, 23), (2, -1.8, 0), (-0.5, -4.6, 0), fov=44, far=300)
    img = ciz(bod_sahne(u, calisir=max(0.12, c)), cam, u)
    ad(img, "Yedek plan: dizel jeneratörler", win(u, t0 + 0.6, S2["diz"] + 0.3), 170, 46, WHITE)
    ad(img, "Altı ünite de elektrikli", win(u, S2["diz"] + 1.0, S2["sim"] + 0.2), 170, 50)
    return img


def yog_sahne(u, **kw):
    S = ic_sahne(20, (9, 13, 0), -4.2)
    FK.yogusturucu(S, u, **kw)
    m_isik(S, ((2, 16, 16), 36, 0.95), ((14, 26, 12), 26, 0.6))
    return S


def ads(img, txt, a, y=330, size=38, col=AMBER, x=1560):
    etiket(img, txt, x, y, a, size, col, F_SB, 640)


def s2_yog(v, u):
    t0 = S2["sim"]
    cam = path(u, [(t0 - 1, (16, 15, 43), (15, 13, 0), 44), (S2["buh"] + 1, (17, 19, 34), (15, 17, 0), 44), (S2["son"] + 1.5, (19, 15, 33), (17, 14, 0), 44), (S2["iki"] + 1, (17, 18, 36), (15.5, 15.5, 0), 44)], far=300)
    img = ciz(yog_sahne(u), cam, u)
    ads(img, "1. ünite: yalıtım yoğuşturucusu", win(u, S2["eski"] + 0.4, S2["buh"] + 0.1))
    a = win(u, S2["buh"], S2["tan"] + 0.1)
    _nokta(img, cam, (5.4, 21, 0), "Buhar", a, 0, 34, (240, 180, 120))
    _nokta(img, cam, (20.8, 17.6, 0), "Su", fade(u, S2["son"], S2["son"] + 0.5) * a, 0, 34, (150, 205, 245))
    ads(img, "Pompa gerekmez: yer çekimi yeter", win(u, S2["son"] + 1.0, S2["tan"] + 0.1))
    ads(img, "Tanklarda 8 saatlik su", win(u, S2["tan"] + 0.2, S2["iki"] + 0.2))
    return img


def pompa_sahne(u, hiz=1.0, faz=None):
    S = ic_sahne(9, (0, 3, 0), 0)
    FK.buhar_pompa(S, u, hiz, faz)
    m_isik(S, ((-4, 7, 8), 20, 0.95), ((5, 4, 8), 16, 0.6))
    return S


def s2_pompa(v, u):
    t0 = S2["iki"]
    cam = kc(u, t0 - 1, S2["guc"] + 1, (-4.8, 5.0, 14.0), (-1.4, 4.4, 12.2), (0, 3.7, 0), fov=46, near=0.05, far=100)
    img = ciz(pompa_sahne(u), cam, u)
    ad(img, "2. ve 3. ünite", win(u, t0 + 0.2, S2["rea"] + 0.1), 150, 50)
    a = win(u, S2["rea"] + 0.2, S2["yani"] + 0.2)
    _nokta(img, cam, (-2.4, 0.9, 1.8), "Türbin", a, 10, 36, (240, 180, 120))
    _nokta(img, cam, (3.0, 0.4, 1.8), "Pompa", fade(u, S2["turb"], S2["turb"] + 0.5) * a, 10, 36, (150, 205, 245))
    ad(img, "Kendi ısısıyla kendini soğutur", win(u, S2["yani"] + 0.1, S2["guc"] + 0.2), 150, 50)
    return img


def s2_vana(v, u):
    t0 = S2["guc"]
    per = 3.6
    w = u - S2["ope"]
    ac = 1.0 if w < 0.6 or int((w - 0.6) / per * 2) % 2 == 1 else 0.0
    cam = kc(u, t0 - 1, S2["ulu"] + 1, (22, 13, 25), (24, 12, 17), (14, 12, 0), (18.5, 11.4, 0), fov=46, far=300)
    img = ciz(yog_sahne(u, vana=ac, akis=ac), cam, u)
    ad(img, "Gereğinden hızlı soğuma", win(u, t0 + 0.3, S2["ope"] + 0.1), 150, 48)
    a = win(u, S2["ope"] + 0.3, S2["ulu"] + 0.2)
    ad(img, "Vana: AÇIK" if ac > 0.5 else "Vana: KAPALI", a, 150, 52, (150, 230, 190) if ac > 0.5 else AMBER)
    ad(img, "Amaç: çelik kabı ani soğumadan korumak", win(u, S2["celik"], S2["ulu"] + 0.2), 900, 40, WHITE)
    return img


def s2_rapor(v, u):
    t0 = S2["ulu"]
    cam = kc(u, t0 - 1, S2["ama"] + 1, (-330, 60, 250), (-240, 46, 230), (20, 10, -30), fov=44, far=9000)
    S = san()
    FK.santral_kiyi(S, u)
    img = ciz(S, cam, u)
    cardl(img, ["IAEA: sarsıntının temel güvenlik sistemlerine", "zarar verdiğini gösteren bir belirti yok"], 960, 200, win(u, t0 + 1.0, S2["bu"] + 0.1), 44)
    ad(img, "Bu ana kadar her şey yolunda", win(u, S2["bu"] + 0.2, S2["ama"] + 0.2), 190, 50)
    return img


def s2_taban(v, u):
    t0 = S2["ama"]
    k = clamp01((u - t0 - 0.8) / 6.0)
    S = ic_sahne(22, (0, -2, 0), -14)
    FK.deniz_tabani(S, u, k)
    m_isik(S, ((-10, 10, 18), 40, 0.9), ((12, 8, 18), 36, 0.7))
    cam = kc(u, t0 - 1, S2["ve"] + 1, (-5, 5.0, 31), (-1, 3.6, 25), (0, -2.8, 0), fov=46, far=200)
    img = ciz(S, cam, u)
    ad(img, "Deniz tabanı yerinden oynadı", win(u, t0 + 0.8, S2["ve"] + 0.2), 160, 50)
    return img


def s2_deniz(v, u):
    t0 = S2["ve"]
    cam = kc(u, t0 - 1, DURS[1] + 2, (150, 46, 760), (120, 40, 700), (0, 0, 0), fov=42, far=9000)
    S = san(((60, 0, 300), 420))
    FK.santral_kiyi(S, u)
    FK.baskin(S, u, 520 - 26 * (u - t0 + 1), 4.2, gen=1.6)
    img = ciz(S, cam, u)
    ad(img, "Dalgalar yolda", win(u, t0 + 0.4, DURS[1] + 1.4), 190, 54)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_hat), (S2["pan"] - 0.4, s2_dizel), (S2["sim"] - 0.4, s2_yog), (S2["iki"] - 0.4, s2_pompa), (S2["guc"] - 0.4, s2_vana), (S2["ulu"] - 0.4, s2_rapor), (S2["ama"] - 0.4, s2_taban), (S2["ve"] - 0.4, s2_deniz)], xf=0.7)


# ================================================================= SAHNE 3 · duvari asan dalga
S3 = dict(dort=at(2, "Dört, beş metre"), san=at(2, "Santralin önündeki"), bu=at(2, "Bu duvarlar"), yak=at(2, "Yaklaşık on dakika"), kez=at(2, "Bu kez su"), dal=at(2, "Dalga duvarın"), kiy=at(2, "Kıyıdaki deniz"), son=at(2, "Sonra binalara"), diz=at(2, "Dizel jeneratörler"), onu=at(2, "On üç jeneratörden"),
          alt=at(2, "Altıncı ünitenin"), cun=at(2, "Çünkü o"), bir=at(2, "Birden beşe"), bun=at(2, "Bunun için de"), ama=at(2, "Ama su onlara"), bird=at(2, "Birinci, ikinci"), kon=at(2, "Kontrol odasında"), gos=at(2, "Göstergeler"), kal=at(2, "Kalpte ne"), kim=at(2, "Kimse göremiyor"),
          boy=at(2, "Böyle bir"), oca=at(2, "Ocağın üstündeki"), ve=at(2, "Ve mutfak"))


def s3_ilk(v, u):
    h = 0.6 + 4.0 * sm((u - 1.0) / 6.0)
    S = san(((0, 3, 5), 40))
    FK.duvar(S, u, h, 3.4 + 5 * (1 - sm((u - 1.0) / 6.0)))
    cam = kc(u, -1, S3["yak"] + 1, (-32, 12.5, 26), (-24, 10.5, 19), (8, 3.4, 0), fov=46, far=5000)
    img = ciz(S, cam, u)
    ad(img, "İlk dalga: 4-5 m", win(u, S3["dort"], S3["san"] + 0.3), 180, 50)
    ad(img, "Duvarlar dalgayı durduruyor", win(u, S3["san"] + 0.6, S3["bu"] + 0.1), 180, 46, WHITE)
    ad(img, "Tasarım: en çok 5,5 m", win(u, S3["bu"] + 0.3, S3["yak"] + 0.2), 180, 50)
    return img


def s3_ikinci(v, u):
    t0 = S3["yak"]
    k = clamp01((u - t0 + 1) / (S3["dal"] - t0 + 1.2))
    cam = kc(u, t0 - 1, S3["dal"] + 1, (-330, 70, 250), (-270, 48, 180), (40, 0, 60), (10, 4, 10), fov=46, far=9000)
    S = san()
    FK.santral_kiyi(S, u)
    FK.baskin(S, u, 330 - 246 * k, 14.5)
    img = ciz(S, cam, u)
    ad(img, "İkinci dalga", win(u, t0 + 0.3, S3["kez"] + 0.1), 180, 50, WHITE)
    cardl(img, ["14-15 metre"], 960, 190, win(u, S3["kez"] + 0.3, S3["dal"] + 0.2), 66, amber=True)
    return img


def s3_asma(v, u):
    t0 = S3["dal"]
    S = san(((0, 3, 5), 40))
    FK.duvar(S, u, 7.6 + 2.0 * sm((u - t0 + 1) / 4), -6)
    cam = kc(u, t0 - 1, S3["kiy"] + 1.2, (-40, 15, -40), (-30, 12, -34), (12, 3, -4), fov=50, far=5000)
    img = ciz(S, cam, u)
    ad(img, "Duvarın üstünden aşıyor", win(u, t0 + 0.2, S3["kiy"] + 0.4), 180, 50)
    return img


def s3_kiyi(v, u):
    t0 = S3["kiy"]
    k = clamp01((u - t0 + 0.6) / max(2.5, S3["son"] - t0 + 1.0))
    cam = kc(u, t0 - 1, S3["son"] + 1, (-250, 40, 170), (-215, 32, 140), (-90, 0, 40), fov=46, far=9000)
    S = san()
    FK.santral_kiyi(S, u)
    FK.baskin(S, u, 84 - 56 * k, 14.5)
    img = ciz(S, cam, u)
    ad(img, "Deniz suyu pompaları su altında", win(u, t0 + 0.6, S3["son"] + 0.2), 180, 48)
    return img


def s3_bodrum(v, u):
    t0 = S3["son"]
    k = clamp01((u - t0 - 0.2) / max(3.0, S3["onu"] - t0 - 0.6))
    su = 5.6 * k
    c = 1.0 if su < 1.7 else (0.12 if su > 2.1 or int(u * 9) % 2 else 0.8)
    cam = kc(u, t0 - 1, S3["onu"] + 1, (6, 3.4, 32), (6, 0.6, 26), (2, -1.8, 0), (4, -3.4, 0), fov=44, far=300)
    img = ciz(bod_sahne(u, su=su, calisir=c, akin=min(1, 0.3 + 2 * k)), cam, u)
    a = win(u, S3["diz"], S3["onu"] + 0.2)
    _nokta(img, cam, (-5.5, -9, 5.2), "Dizel jeneratör", a, 26, 36)
    _nokta(img, cam, (14.6, -9, 5.2), "Elektrik panoları", a, 26, 36)
    return img


def s3_onuc(v, u):
    t0 = S3["onu"]
    S = studyo(u)
    FK.on_uc(S, u, fade(u, t0 - 0.2, t0 + 2.4))
    z = sm((u - S3["alt"] + 0.4) / 1.6)
    cam = path(u, [(t0 - 1, (1.5, 7.6, 14.2), (0.3, 0.4, -0.4), 48), (S3["alt"], (2.0, 6.8, 13.0), (0.6, 0.4, -0.2), 48), (S3["cun"], (8.2, 3.0, 7.4), (6.6, 0.6, 1.2), 46), (S3["bir"] + 1, (9.4, 2.6, 6.6), (7.0, 0.7, 1.4), 46)], near=0.05, far=80)
    img = ciz(S, cam, u)
    cardl(img, ["13 jeneratörden 1'i çalışıyor"], 960, 170, win(u, t0 + 0.8, S3["alt"] + 0.2), 54, amber=True)
    ad(img, "6. ünite: hava soğutmalı, daha yüksekte", win(u, S3["alt"] + 0.5, S3["bir"] + 0.2), 170, 46)
    return img


def s3_aku(v, u):
    t0 = S3["bir"]
    k = fade(u, S3["ama"], S3["bird"] + 1.0)
    S = GV.batarya_odasi(u, 1 - 0.85 * fade(u, S3["bird"], S3["kon"]))
    if k > 0:
        S.add(BOX, TRS((1.0, 0.55 * k, 0.2), s=(14.1, 1.1 * k, 7.2)), Mat(srgb((60, 92, 96)), 0.6, 0.0, alpha=0.5))
    S.exposure *= 1 - 0.45 * fade(u, S3["bird"] + 2, S3["kon"])
    cam = kc(u, t0 - 1, S3["kon"] + 1, (4.6, 2.5, 6.4), (2.6, 2.1, 5.0), (0, 0.9, -0.6), fov=50, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "1-5. ünite: elektrik kesik", win(u, t0 + 0.4, S3["bun"] + 0.2), 170, 50)
    ad(img, "Son yedek: aküler", win(u, S3["bun"] + 0.6, S3["ama"] + 0.1), 170, 48, WHITE)
    ad(img, "1., 2. ve 4. ünite: 10-15 dakikada bitti", win(u, S3["bird"] + 0.4, S3["kon"] + 0.2), 170, 48)
    return img


def s3_oda(v, u):
    t0 = S3["kon"]
    f = 1 - fade(u, t0 + 0.6, S3["gos"] + 0.6)
    if 0.05 < f < 0.95 and int(u * 11) % 3 == 0:
        f *= 0.75
    g = 1 - fade(u, S3["gos"], S3["kal"] + 1.5)
    S = oda_sahne(u, 0.0, max(0.05, 0.55 * f + 0.45 * g))
    S.exposure *= 0.55 + 0.45 * max(f, 0.35 * g)
    karart(S, max(0.0, g) * (0.4 + 0.6 * f))
    S.light((-1.8, 1.9, -0.4), 2.2, (0.9, 0.95, 1.0), 0.8 * (1 - f))
    cam = kc(u, t0 - 1, S3["boy"] + 1, (3.0, 2.0, 4.4), (0.9, 1.8, 2.9), (0, 1.4, -2.3), fov=54, near=0.05, far=80)
    img = ciz(S, cam, u)
    for i, (t, s) in enumerate(((S3["kal"], "Kalpteki su: ?"), (S3["kal"] + 1.7, "Basınç: ?"), (S3["kal"] + 2.9, "Soğutma: ?"))):
        etiket(img, s, 480 + i * 480, 200, win(u, t, S3["boy"] + 0.2), 44, AMBER)
    return img


def s3_tava(v, u):
    t0 = S3["boy"]
    k = fade(u, S3["oca"] + 1.0, S3["ve"] + 1.2)
    S = tava_sahne(u, 0, 1.0, poz=1 - 0.86 * k)
    S.light((0.0, 1.02, 0.02), 0.35, (1.0, 0.5, 0.2), 0.7 * k)
    cam = kc(u, t0 - 1, DURS[2] + 2, (0.62, 1.42, 0.86), (0.36, 1.28, 0.60), (0.02, 0.95, 0), fov=42, near=0.02, far=30)
    img = ciz(S, cam, u)
    ad(img, "Bu an için yazılmış talimat yok", win(u, t0 + 0.3, S3["oca"] + 0.2), 180, 48)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_ilk), (S3["yak"] - 0.4, s3_ikinci), (S3["dal"] - 1.4, s3_asma), (S3["kiy"] - 0.4, s3_kiyi), (S3["son"] - 0.4, s3_bodrum), (S3["onu"] - 0.4, s3_onuc), (S3["bir"] - 0.4, s3_aku), (S3["kon"] - 0.4, s3_oda), (S3["boy"] - 0.4, s3_tava)], xf=0.7)


# ================================================================= SAHNE 4 · karanliktaki gece
S4 = dict(yen=at(3, "Yeniden açılacaktı"), ele=at(3, "Ama elektrik"), ope=at(3, "Operatörler bunu"), van=at(3, "Vanaları açmayı"), kal=at(3, "Kalpteki su"), aja=at(3, "Ajansın raporuna"), aks=at(3, "Akşam yediyi"), dok=at(3, "Dokuzu yirmi"), saa=at(3, "Saat ona"), kalb=at(3, "Kalbin susuz"), eki=at(3, "Ekibin elinde"), biry=at(3, "Bir önceki"),
          ama=at(3, "Ama ocak"), itf=at(3, "İtfaiye pompasının"), bas=at(3, "Basınç sabaha"), sad=at(3, "Saat dörtte"), tek=at(3, "Tek bir araç"), art=at(3, "Ama artık"), bute=at(3, "Bu tepkime"), haf=at(3, "Hafif, renksiz"))


def s4_vana(v, u):
    ac = 1 - fade(u, 2.4, 3.2)
    cam = path(u, [(-1, (13, 15, 41), (10, 13, 0), 44), (S4["yen"], (22, 13.5, 22), (17, 12, 0), 46), (S4["ope"] + 1, (24, 12.6, 14), (19.6, 11.6, 0), 46)], far=300)
    S = yog_sahne(u, vana=1.0 if ac > 0.5 else 0.0, akis=ac)
    S.exposure *= 1 - 0.35 * fade(u, S4["ele"], S4["ele"] + 0.6)
    img = ciz(S, cam, u)
    ad(img, "Kurala uygun olarak kapatılmıştı", win(u, 3.4, S4["ele"] + 0.1), 150, 46, WHITE)
    cardl(img, ["Vanalar: KAPALI"], 960, 170, win(u, S4["ele"] + 0.5, S4["ope"] + 0.2), 62, amber=True)
    return img


def s4_oda(v, u):
    t0 = S4["ope"]
    lam = fade(u, t0 + 1.6, t0 + 2.4)
    S = oda_sahne(u, 0.0, 0.06 + 0.10 * lam)
    S.exposure *= 0.75
    karart(S, 0.12 * lam)
    x = -2.2 + 2.6 * (0.5 + 0.5 * math.sin(u * 0.7))
    S.light((x, 1.7, -1.7), 1.5, (1.0, 0.96, 0.86), 2.0)
    S.light((1.4, 2.6, -1.2), 2.8, (1.0, 0.86, 0.62), 1.1 * lam)
    cam = kc(u, t0 - 1, S4["kal"] + 1, (-2.6, 1.9, 4.2), (-0.8, 1.75, 2.7), (0.2, 1.4, -2.3), fov=52, near=0.05, far=80)
    img = ciz(S, cam, u)
    ad(img, "≈ 2,5 saat sonra: vanaların kapalı olduğu görülüyor", win(u, t0 + 0.4, S4["van"] + 0.1), 180, 42, WHITE)
    ad(img, "Sistem çalışmıyor", win(u, S4["van"] + 1.2, S4["kal"] + 0.2), 180, 52)
    return img


def s4_su(v, u):
    t0 = S4["kal"]
    k = clamp01((u - t0) / max(3.0, S4["aks"] - t0 - 1.0))
    sev = 12.0 - 6.3 * k
    S = ic20(u)
    S.exposure *= 0.9
    FK.kap(S, E4, u, sev=sev, isi=clamp01((k - 0.35) / 0.5), kaynama=1.2, erime=0.55 * clamp01((k - 0.75) / 0.25))
    cam = kc(u, t0 - 1, S4["aks"] + 1, (-4, 9.4, 18.5), (-1.2, 7.8, 14.0), (0, 7.8, 0), (0, 7.4, 0), fov=44, near=0.05, far=200)
    img = ciz(S, cam, u)
    seviye_etiket(img, cam, sev, win(u, t0 + 0.4, S4["aks"] + 0.2))
    ad(img, "Kalp hasarı: tsunamiden ≈ 4-5 saat sonra", win(u, S4["aja"] + 0.4, S4["aks"] + 0.2), 160, 48)
    return img


def har_sahne(u, halka, gece_=False):
    S = san(((0, 0, 0), 260), 0.75)
    S.fog = (0, 0, 0, 0)
    if gece_:
        S.exposure = 0.42
        S.sun_col = (1.2, 1.5, 2.2)
    FK.harita(S, u, halka)
    return S


def s4_harita(v, u):
    t0 = S4["aks"]
    r = sm((u - S4["dok"] + 0.2) / 1.6)
    cam = AC.hcam(150 - 34 * sm((u - t0 + 1) / (S4["saa"] - t0 + 2)), -0.35, 0.92, tgt=(-6, 0, 0))
    img = ciz(har_sahne(u, ((3, r),), True), cam, u)
    ad(img, "19.03 · Nükleer acil durum", win(u, t0 + 0.4, S4["dok"] + 0.1), 180, 50)
    ad(img, "21.23 · Tahliye: 3 km", win(u, S4["dok"] + 0.2, S4["saa"] + 0.2), 180, 54)
    return img


def cark_sahne(u, aci, fener=0.0, ins=True):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.sun_col = (0.1, 0.1, 0.12)
    S.amb, S.env = 0.2 - 0.09 * fener, 0.18 - 0.08 * fener
    S.exposure = 1.15
    S.shadow_box = ((0, 1, 0), 4)
    FK.el_carki(S, u, aci, ins)
    S.light((-1.2 + 0.5 * fener * math.sin(u * 0.8), 2.0, 1.6), 4, (1, 0.93, 0.8), 2.0)
    return S


def s4_ekip(v, u):
    t0 = S4["saa"]
    cam = kc(u, t0 - 1, S4["eki"] + 1, (3.4, 1.7, 1.9), (2.6, 1.65, 1.8), (-0.6, 1.15, 0.1), fov=50, near=0.05, far=40)
    S = cark_sahne(u, 0.0, 1.0, False)
    y = min(1.0, max(0.0, (u - t0 + 0.6) / 4.2))
    for i, (dx, z) in enumerate(((0.0, 0.25), (-1.0, 0.65))):                # iki kisi koridorda ilerler
        T = TRS((-3.2 + 3.0 * y + dx, 0, z), ry(math.pi / 2))
        DZ.insan(S, T, ust=srgb((176, 172, 158)), alt=srgb((168, 164, 150)), uzun_kol=True, yuru=u * 5.0 + i if y < 1 else 0.0, eller=((-0.10, 1.12, 0.34), (0.16, 1.14, 0.34)) if i == 0 else None)
        FK.baret(S, T)
        if i == 0:
            DZ.dedektor(S, T @ TRS((0.03, 1.08, 0.38), s=0.9), 0.2 + 0.7 * fade(u, t0 + 1.4, t0 + 3.6))
    S.light((-1.4 + 3.0 * y, 1.6, 1.2), 2.6, (1.0, 0.95, 0.86), 1.2)
    img = ciz(S, cam, u)
    a = win(u, t0 + 0.6, S4["eki"] + 0.2)
    gosterge(img, 1590, 470, 150, 0.12 + 0.72 * fade(u, t0 + 1.4, t0 + 3.6) + 0.012 * math.sin(u * 13), a, "IŞINIM")
    ad(img, "İlk işaret: kalp susuz", win(u, S4["kalb"], S4["eki"] + 0.2), 180, 50)
    return img


def saha(u, araba=0.0, gece_=False, safak=0.0, hasar=(), **kw):
    if gece_:
        S = san(((-160, 2, 24), 26), gece_=True)
        S.light((-172, 7, 24), 16, (1.0, 0.86, 0.62), 1.6)
        S.light((-150, 7, 28), 18, (1.0, 0.86, 0.62), 1.3)
    else:
        S = san(((-160, 2, 24), 26), 0.85, aksam=safak)
    FK.santral_kiyi(S, u, enkaz=True, agac=False, hasar=hasar, gece_=gece_, isik=0.0)
    FK.saha_yakin(S, u, araba, **kw)
    return S


def s4_itf(v, u):
    t0 = S4["eki"]
    cam = kc(u, t0 - 1, S4["ama"] + 1, (-183, 4.2, 40), (-176, 3.4, 33), (-162, 1.8, 22), (-166, 1.4, 21), fov=48, far=5000)
    img = ciz(saha(u, gece_=True), cam, u)
    ad(img, "Fikir: itfaiye araçları", win(u, t0 + 0.4, S4["biry"] + 0.1), 180, 50)
    ad(img, "Bağlantı bir yıl önce, başka bir depremin dersiyle eklendi", win(u, S4["biry"] + 0.3, S4["ama"] + 0.2), 180, 40, WHITE)
    return img


def s4_basinc(v, u):
    t0 = S4["ama"]
    S = ic20(u)
    FK.kap(S, E4, u, sev=5.8, isi=1.0, kaynama=0.4, erime=0.6)
    cam = kc(u, t0 - 1, S4["bas"] + 1, (-1.5, 9.4, 19), (-0.5, 8.6, 17), (0, 8.2, 0), fov=44, near=0.05, far=200)
    img = ciz(S, cam, u)
    a = win(u, t0 + 0.2, S4["bas"] + 0.2)
    guc_cubugu(img, 1500, 300, 420, 0.86 + 0.01 * math.sin(u * 7), a, "REAKTÖR")
    guc_cubugu(img, 1740, 300, 420, 0.13, fade(u, S4["itf"], S4["itf"] + 0.5) * a, "POMPA")
    ad(img, "Basınç farkı: su içeri giremiyor", win(u, S4["itf"] + 0.6, S4["bas"] + 0.2), 160, 48)
    return img


def s4_ilk(v, u):
    t0 = S4["bas"]
    tk = max(0.0, u - S4["tek"])
    ar = 0.5 - 0.5 * math.cos(tk * 0.75)
    cam = kc(u, t0 - 1, S4["art"] + 1, (-150, 5.0, 46), (-158, 6.0, 52), (-172, 2.2, 20), (-184, 2.0, 22), fov=50, far=5000)
    S = saha(u, araba=0.75 * ar, gece_=True, hort=u < S4["tek"] + 0.4)
    img = ciz(S, cam, u)
    ad(img, "04.00 · İlk su", win(u, S4["sad"], S4["tek"] + 0.1), 180, 56)
    ad(img, "Her seferinde 1 ton su", win(u, S4["tek"] + 0.4, S4["art"] + 0.2), 180, 48)
    return img


def s4_kilif(v, u):
    t0 = S4["art"]
    S = studyo(u)
    S.items = []
    FK.kilif(S, u, 0.95, 1.0)
    cam = kc(u, t0 - 1, DURS[3] + 2, (2.4, 1.6, 13), (-0.6, 1.4, 10.4), (0, -0.1, 0), (0, 0.6, 0), fov=44, near=0.05, far=80)
    img = ciz(S, cam, u)
    ad(img, "Kızgın metal kılıf + su buharı", win(u, t0 + 1.4, S4["bute"] + 0.1), 150, 46, WHITE)
    cardl(img, ["→ Hidrojen"], 960, 160, win(u, S4["bute"] + 0.6, S4["haf"] + 0.1), 60, amber=True)
    ad(img, "Hafif · renksiz · kolay tutuşur", win(u, S4["haf"] + 0.2, DURS[3] + 1.4), 150, 48)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_vana), (S4["ope"] - 0.4, s4_oda), (S4["kal"] - 0.4, s4_su), (S4["aks"] - 0.4, s4_harita), (S4["saa"] - 0.4, s4_ekip), (S4["eki"] - 0.4, s4_itf), (S4["ama"] - 0.4, s4_basinc), (S4["bas"] - 0.4, s4_ilk), (S4["art"] - 0.4, s4_kilif)], xf=0.7)


# ================================================================= SAHNE 5 · uc patlama
S5 = dict(kab=at(4, "Kabı kurtarmak"), van=at(4, "Vanalar elle"), haz=at(4, "Hazırlık emrinden"), ogl=at(4, "Öğleden sonra"), bir=at(4, "Birkaç dakika"), kat=at(4, "binanın üst"), pat=at(4, "Patlayan"), kap=at(4, "Kaptan sızıp"), ici=at(4, "Kabın içi"), dis=at(4, "Ama dışarıdaki"), yen=at(4, "Yeni çekilen"), oak=at(4, "O akşam"),
          ucu=at(4, "Üçüncü ünite"), buh=at(4, "Buharla dönen"), iki=at(4, "İkincisini"), yer=at(4, "Ama yerine"), eki=at(4, "Ekip basınç"), vac=at(4, "Vanalar açılıyor"), on=at(4, "On dört Mart"), orad=at(4, "orada da"), ayn=at(4, "Aynı gün"), ert=at(4, "Ertesi sabah"), oys=at(4, "Oysa"), hid=at(4, "Hidrojen, ortak"), osa=at(4, "O sabah"), elli=at(4, "Elli ile"))


def bina(u, **kw):
    S = ic_sahne(34, (0, 24, 0), -1)
    FK.bina_kesit(S, u, **kw)
    m_isik(S, ((-14, 34, 30), 70, 0.9), ((14, 44, 26), 50, 0.7))
    return S


def s5_basinc(v, u):
    cam = kc(u, -1, S5["van"] + 1, (20, 30, 76), (10, 24, 56), (3, 25, 0), (2, 20, 0), fov=42, far=400)
    img = ciz(bina(u, azot=1.0, kor=1.0), cam, u)
    ad(img, "12 Mart · 1. ünite", win(u, 0.4, 3.4), 160, 50, WHITE)
    a = win(u, 1.2, S5["van"] + 0.2)
    val = 0.55 + 0.32 * sm((u - 1.4) / 3.0)
    guc_cubugu(img, 1740, 300, 420, val, a, "BASINÇ")
    y = 300 + 420 * (1 - 0.70)
    cizgi(img, (1650, y), (1830, y), a, (255, 120, 90), 5)
    etiket(img, "Tasarım sınırı", 1500, y, a, 34, (255, 170, 140))
    ad(img, "Çözüm: gazı denetimli bırakmak", win(u, S5["kab"] + 0.4, S5["van"] + 0.2), 160, 46)
    return img


def s5_cark(v, u):
    t0 = S5["van"]
    cam = kc(u, t0 - 1, S5["ogl"] + 1, (2.6, 2.0, 3.0), (1.5, 1.8, 2.2), (0.05, 1.35, -0.3), (0.1, 1.42, -0.3), fov=46, near=0.05, far=40)
    img = ciz(cark_sahne(u, 0.42 * (u - t0), 0.4), cam, u)
    ad(img, "Elle açılacak · çevrede yüksek ışınım", win(u, t0 + 0.3, S5["haz"] + 0.1), 170, 46, WHITE)
    ad(img, "Emirden sonra: 14,5 saat", win(u, S5["haz"] + 0.4, S5["ogl"] + 0.2), 170, 54)
    return img


def s5_hort(v, u):
    t0 = S5["ogl"]
    cam = kc(u, t0 - 1, S5["bir"] + 1, (-186, 5.4, 36), (-178, 4.0, 34), (-164, 1.8, 22), fov=48, far=5000)
    img = ciz(saha(u), cam, u)
    ad(img, "Deniz suyu ve elektrik bağlandı", win(u, t0 + 0.8, S5["bir"] + 0.2), 180, 48)
    return img


def patla(img_t, u, tp, k, once, cam, sonra):
    S = san()
    FK.santral_kiyi(S, u, hasar=once if u < tp else sonra, enkaz=True)
    FK.patlama(S, u, k, u - tp)
    return ciz(S, cam, u)


def s5_patla(v, u):
    t0 = S5["bir"]
    tp = S5["kat"] - 0.3
    cam = kc(u, t0 - 1, S5["pat"] + 1, (-280, 56, 130), (-292, 66, 156), (-146, 44, -40), fov=46, far=9000)
    img = patla(None, u, tp, 1, (), cam, (1,))
    ad(img, "12 Mart · 15.36 · 1. ünite", win(u, t0 + 0.4, S5["pat"] + 0.2), 170, 52)
    return img


def s5_h2(v, u):
    t0 = S5["pat"]
    h = 0.45 + 0.55 * clamp01((u - S5["kap"] + 1) / max(2.0, S5["ici"] - S5["kap"]))
    cam = path(u, [(t0 - 1, (12, 28, 66), (0, 26, 0), 42), (S5["ici"], (8, 34, 58), (0, 34, 0), 42), (S5["dis"], (4, 22, 50), (0, 22, 0), 44), (S5["yen"] + 1, (6, 36, 56), (0, 36, 0), 44)], far=400)
    img = ciz(bina(u, h2=h, azot=1.0, kor=0.9), cam, u)
    ad(img, "Patlayan: çatının altındaki hidrojen", win(u, S5["kap"] - 0.6, S5["ici"] + 0.1), 150, 48)
    ad(img, "Kabın içi: azot", win(u, S5["ici"] + 0.2, S5["dis"] + 0.1), 150, 48, (160, 196, 255))
    ad(img, "Binada: hava ve hidrojen", win(u, S5["dis"] + 0.2, S5["yen"] + 0.2), 150, 48)
    return img


def s5_yikik(v, u):
    t0 = S5["yen"]
    S = saha(u, hasar=(1,), hort=False)
    P = ([(-157, 0.9, 25.4), (-156.4, -0.1, 23.6), (-160.4, -0.1, 22.0)], [(-168.5, -0.1, 21.4), (-170.5, -0.1, 20.8), (-172, 1.0, 17.6)])
    for i, p in enumerate(P):
        GV.hortum(S, "fkk%d" % i, p, 0.11)
    rng = np.random.default_rng(3)
    for i in range(46):
        w = rng.uniform(0.3, 1.8)
        S.add(BOX, TRS((rng.uniform(-184, -148), -0.05 + 0.1 * w, rng.uniform(18.5, 34)), ry(rng.uniform(0, 6)) @ rx(rng.uniform(-0.4, 0.4)), (w, 0.16, w * 0.7)), (FK.PAN2, FK.BET, FK.KIR)[i % 3])
    cam = kc(u, t0 - 1, S5["oak"] + 1, (-179, 4.8, 37), (-175, 3.4, 32), (-163, 1.2, 21), fov=48, far=5000)
    img = ciz(S, cam, u)
    ad(img, "Hortumlar ve kablolar parçalandı", win(u, t0 + 0.2, S5["oak"] + 0.2), 180, 48)
    return img


def s5_har(v, u):
    t0 = S5["oak"]
    r = sm((u - t0 - 0.6) / 1.8)
    s = sm((u - t0 + 1) / (S5["ucu"] - t0 + 2))
    cam = AC.hcam(170 + 290 * s, -0.35, 0.95, tgt=(-8 - 34 * s, 0, 0))
    img = ciz(har_sahne(u, ((3, 1.0), (20, r))), cam, u)
    ad(img, "Tahliye: 3 km → 20 km", win(u, t0 + 0.6, S5["ucu"] + 0.2), 180, 54)
    return img


def s5_pompa(v, u):
    t0 = S5["ucu"]
    d = S5["buh"] + 0.8
    f = _don(u, d, 2.4, 1.0)
    cam = kc(u, t0 - 1, S5["eki"] + 1, (-3.0, 4.8, 13.8), (1.0, 4.4, 12.4), (0, 3.7, 0), fov=46, near=0.05, far=100)
    img = ciz(pompa_sahne(u, 1 - 0.99 * fade(u, d, d + 2.4), f), cam, u)
    ad(img, "3. ünite: ilk pompa durdu", win(u, S5["buh"] + 0.6, S5["iki"] + 0.1), 150, 48)
    ad(img, "İkinci pompa kapatıldı", win(u, S5["iki"] + 0.4, S5["yer"] + 0.1), 150, 48)
    ad(img, "Basınç yüksek: yeni su giremiyor", win(u, S5["yer"] + 0.4, S5["eki"] + 0.2), 150, 48)
    return img


def s5_aku(v, u):
    t0 = S5["eki"]
    S = oda_sahne(u, 0.0, 0.05)
    karart(S, 0.0)
    FK.akuler(S, TRS((0, 0.8, 1.5)))
    S.light((-0.8 + 0.3 * math.sin(u * 0.8), 1.9, 2.6), 3, (1, 0.9, 0.7), 1.6)
    cam = kc(u, t0 - 1, S5["vac"] + 1, (-1.4, 1.95, 4.1), (-0.5, 1.75, 3.3), (0.2, 1.0, 0.8), fov=46, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "Araba aküleriyle vana açmak", win(u, t0 + 1.2, S5["vac"] + 0.2), 170, 50)
    return img


def s5_susuz(v, u):
    t0 = S5["vac"]
    S = ic20(u)
    FK.kap(S, E4, u, sev=5.7, isi=1.0, kaynama=0.3, erime=0.6)
    cam = kc(u, t0 - 1, S5["on"] + 1, (4, 8.4, 16.5), (2, 7.6, 14.0), (0, 7.2, 0), fov=44, near=0.05, far=200)
    img = ciz(S, cam, u)
    ad(img, "Kalp saatlerce susuz kaldı", win(u, t0 + 0.8, S5["on"] + 0.2), 160, 50)
    return img


def s5_patla3(v, u):
    t0 = S5["on"]
    tp = S5["orad"] + 0.3
    cam = kc(u, t0 - 1, S5["ayn"] + 1, (-78, 60, 140), (-90, 70, 166), (28, 44, -40), fov=46, far=9000)
    img = patla(None, u, tp, 3, (1,), cam, (1, 3))
    ad(img, "14 Mart · 11.01 · 3. ünite", win(u, t0 + 0.4, S5["ayn"] + 0.2), 170, 52)
    return img


def s5_iki(v, u):
    t0 = S5["ayn"]
    S = ic_sahne(34, (0, 12, 0), -0.4)
    FK.iki_bina(S, u, fade(u, S5["ert"], S5["hid"] + 2.4))
    m_isik(S, ((-14, 24, 30), 60, 0.9), ((18, 24, 26), 50, 0.7))
    cam = kc(u, t0 - 1, S5["osa"] + 1, (-8, 17, 62), (6, 16, 54), (0, 13, 0), fov=42, far=400)
    img = ciz(S, cam, u)
    a = win(u, S5["ert"], S5["osa"] + 0.2)
    _nokta(img, cam, (-19, 0, 5), "3. ünite", a, 44, 40)
    _nokta(img, cam, (19, 0, 5), "4. ünite: reaktör kapalı", a, 44, 40)
    ad(img, "2. ünite: pompa durdu", win(u, t0 + 0.3, S5["ert"] + 0.1), 130, 46, WHITE)
    ad(img, "15 Mart · 06.14 · 4. ünite", win(u, S5["ert"] + 0.4, S5["hid"] + 0.1), 130, 50)
    ad(img, "Hidrojen ortak borudan geldi", win(u, S5["hid"] + 0.2, S5["osa"] + 0.2), 130, 48)
    return img


def s5_tepe(v, u):
    t0 = S5["osa"]
    cam = kc(u, t0 - 1, DURS[4] + 2, (230, 74, -330), (170, 62, -292), (-10, 14, -60), (20, 22, -90), fov=48, far=9000)
    S = san(gece_=True)
    FK.santral_kiyi(S, u, hasar=(1, 3, 4), gece_=True, isik=0.0)
    img = ciz(S, cam, u)
    ad(img, "≈ 650 çalışan başka bir santrale çekildi", win(u, t0 + 0.4, S5["elli"] + 0.1), 180, 46, WHITE)
    cardl(img, ["50-70 kişi kaldı"], 960, 190, win(u, S5["elli"] + 0.2, DURS[4] + 1.5), 64, amber=True)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_basinc), (S5["van"] - 0.4, s5_cark), (S5["ogl"] - 0.4, s5_hort), (S5["bir"] - 0.4, s5_patla), (S5["pat"] - 0.4, s5_h2), (S5["yen"] - 0.4, s5_yikik), (S5["oak"] - 0.4, s5_har), (S5["ucu"] - 0.4, s5_pompa), (S5["eki"] - 0.4, s5_aku), (S5["vac"] - 0.4, s5_susuz),
                     (S5["on"] - 0.4, s5_patla3), (S5["ayn"] - 0.4, s5_iki), (S5["osa"] - 0.4, s5_tepe)], xf=0.7)


# ================================================================= SAHNE 6 · santralin disi
S6 = dict(san=at(5, "Santraldeki kaza"), yol=at(5, "Yollar bozuktu"), yay=at(5, "Santralden yayılan"), dort=at(5, "Dört yıl"), peki=at(5, "Peki sağlık"), aja=at(5, "Ajansın raporuna"), bir=at(5, "Birleşmiş"), rap=at(5, "Rapor şunu"), coc=at(5, "Çocukların"), bunu=at(5, "Bunun bir"), ayn=at(5, "Aynı kurula"), ruh=at(5, "ruh sağlığında"), evi=at(5, "Evini, işini"), burd=at(5, "Bir de her"), rea=at(5, "Reaktörler ise"),
          jap=at(5, "Japon hükümeti"), biro=at(5, "Bir öğleden"))


def s6_deniz(v, u):
    S = san(aksam=1.0)
    FK.santral_kiyi(S, u, hasar=(1, 3, 4), enkaz=True)
    cam = kc(u, -1, S6["yol"] + 1, (-420, 60, 330), (-360, 74, 360), (120, 6, 60), fov=44, far=9000)
    img = ciz(S, cam, u)
    cardl(img, ["Deprem ve tsunami:", "15.000'den fazla can kaybı"], 960, 210, win(u, 0.8, S6["san"] + 0.2), 52)
    return img


def kas_sahne(u, araclar=(), aksam=0.0, isik=0.0, golge=((0, 3, 0), 50), bis=True):
    S = san(golge, 0.82, aksam=aksam)
    FK.kasaba(S, u, araclar, isik=isik, bis=bis)
    return S


def s6_yol(v, u):
    t0 = S6["yol"]
    x = 5.0 * (u - t0)
    A = [("bus", x + 6, 1.8, 1), ("oto1", x - 8, 1.8, 1), ("bus", x + 24, 1.8, 1), ("oto0", x + 38, 1.8, 1), ("oto2", x - 18, 1.8, 1), ("bus", x - 34, 1.8, 1), ("oto1", x - 48, 1.8, 1)]
    cam = kc(u, t0 - 1, S6["dort"] + 1, (-16, 3.6, 8.6), (6, 3.2, 8.2), (14, 1.9, -3), (38, 1.9, -3), fov=50, far=4000)
    img = ciz(kas_sahne(u, A, golge=((14 + x * 0.3, 3, 0), 50)), cam, u)
    ad(img, "Hastaları taşımak çok güç oldu", win(u, t0 + 1.8, S6["yay"] + 0.1), 180, 46, WHITE)
    cardl(img, ["100.000'den fazla insan evinden ayrıldı"], 960, 190, win(u, S6["yay"] + 0.8, S6["dort"] + 0.2), 52, amber=True)
    return img


def s6_bis(v, u):
    t0 = S6["dort"]
    cam = kc(u, t0 - 1, S6["peki"] + 1, (0.0, 1.5, -1.0), (0.6, 1.3, -1.9), (2.2, 0.75, -5), fov=46, near=0.05, far=4000)
    img = ciz(kas_sahne(u, aksam=1.0, golge=((2, 1, -5), 9)), cam, u)
    ad(img, "4 yıl sonra: birçoğu hâlâ dönemedi", win(u, t0 + 0.3, S6["peki"] + 0.2), 180, 48)
    return img


def s6_saglik(v, u):
    t0 = S6["peki"]
    S = studyo(u)
    DZ.insan(S, TRS((-0.55, 0, 0), ry(0.35)), ust=srgb((92, 116, 140)), alt=srgb((52, 56, 66)), uzun_kol=True)
    DZ.insan(S, TRS((0.75, 0, 0.1), ry(-0.55)), ust=srgb((196, 196, 190)), alt=srgb((70, 74, 80)), uzun_kol=True, eller=((-0.10, 1.12, 0.34), (0.16, 1.14, 0.34)))
    DZ.dedektor(S, TRS((0.75, 0, 0.1), ry(-0.55)) @ TRS((0.03, 1.08, 0.36), s=0.9), 0.12)
    cam = kc(u, t0 - 1, S6["bir"] + 1, (1.2, 1.6, 3.9), (0.4, 1.5, 3.1), (0.1, 1.15, 0), fov=42, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "Kazaya bağlanabilecek erken ışınım etkisi: görülmedi", win(u, S6["aja"] + 1.4, S6["bir"] + 0.2), 160, 44)
    return img


def _rapor_masa(S, u, k, m):
    S.add(BOX, TRS((0, -0.03, 0), s=(2.8, 0.06, 1.6)), UC.AHSAP)
    KG = Mat(srgb((196, 192, 180)), 0.95, 0.0, pat="kagit", scale=4.0)
    for i in range(5):
        S.add(BOX, TRS((0, 0.002 + 0.0025 * i, 0), ry(0.03 * (i % 3 - 1)), (0.21, 0.002, 0.297)), KG)
    y = 0.0145
    MU = Mat(srgb((96, 100, 108)), 0.9)
    S.add(BOX, TRS((0, y, -0.115), s=(0.13, 0.0008, 0.008)), Mat(srgb((44, 84, 124)), 0.8))
    for i in range(9):
        L = 0.165 if i % 4 != 3 else 0.10
        S.add(BOX, TRS((-0.0825 + L / 2, y, -0.088 + i * 0.013), s=(L, 0.0006, 0.0028)), MU)
    S.add(BOX, TRS((-0.0825, y, 0.12), s=(0.0016, 0.0008, 0.16)) if False else TRS((0, y, 0.122), s=(0.17, 0.0008, 0.0014)), FK.KIR)
    S.add(BOX, TRS((-0.084, y, 0.078), s=(0.0014, 0.0008, 0.088)), FK.KIR)
    n = 40                                                                 # duz seyreden egri: ayirt edilebilir artis yok
    P = [(-0.08 + 0.16 * i / n, y + 0.001, 0.085 - 0.004 * math.sin(i * 0.9) - 0.003 * math.sin(i * 2.1)) for i in range(int(n * clamp01(k)) + 1)]
    for a, b in zip(P[:-1], P[1:]):
        S.add(CYL_LO, align(a, b, 0.0011), Mat(srgb((176, 62, 40)), 0.8))
    bx = 0.10 - 0.05 * m                                                   # buyutec
    T = TRS((0.05 + bx * 0.4, 0.055, 0.03 + 0.06 * m), rx(0.12))
    S.add(("b13_buy", lambda: m_torus(0.048, 0.004, 56, 10)), T, FK.KOYU)
    S.add(CYL, T @ TRS((0, 0, 0), s=(0.047, 0.002, 0.047)), Mat(srgb((180, 200, 210)), 0.15, 0.0, alpha=0.14))
    S.add(CYL, T @ align((0.034, 0, 0.034), (0.105, 0.0, 0.105), 0.007), UC.AHSAP)


def s6_dosya(v, u):
    t0 = S6["bir"]
    k = (u - t0) / max(3.0, S6["coc"] - t0)
    cam = kc(u, t0 - 1, S6["coc"] + 1, (0.06, 0.40, 0.42), (0.02, 0.34, 0.30), (0.0, 0.0, 0.0), (0, 0, 0.03), fov=40, near=0.02, far=20)
    img = ciz(masa_sahne(_rapor_masa, u, k * 1.2, sm(k)), cam, u)
    ad(img, "Ayırt edilebilir hastalık artışı beklenmiyor", win(u, t0 + 1.6, S6["rap"] + 0.1), 150, 46)
    ad(img, "Geç etkiler tümüyle dışlanamaz", win(u, S6["rap"] + 0.8, S6["coc"] + 0.2), 150, 46, WHITE)
    return img


def s6_yem(v, u):
    t0 = S6["coc"]
    cam = kc(u, t0 - 1, S6["ayn"] + 1, (-0.12, 0.40, 0.92), (0.10, 0.36, 0.76), (0.03, 0.09, 0), fov=42, near=0.02, far=20)
    img = ciz(masa_sahne(FK.yiyecek, u), cam, u)
    ad(img, "Çocuklarda tiroit dozu: düşük", win(u, t0 + 0.4, S6["bunu"] + 0.1), 150, 48)
    a = win(u, S6["bunu"] + 0.6, S6["ayn"] + 0.2)
    for p, s, d in (((-0.10, 0.0, 0.14), "Su", 0.7), ((-0.26, 0.0, 0.06), "Süt", 1.4), ((0.13, 0.0, 0.14), "Yapraklı sebze", 2.1)):
        _nokta(img, cam, p, s, a * fade(u, S6["bunu"] + d, S6["bunu"] + d + 0.4), 62, 36)
    ad(img, "Kısıtlama getirildi", a, 150, 50)
    return img


def s6_ev(v, u):
    t0 = S6["ayn"]
    S = kas_sahne(u, aksam=1.0, isik=1.0, golge=((4, 2, -10), 22), bis=False)
    UC.salincak(S, TRS((9.6, 0.0, -8.2), ry(0.25)), u, 0.14)
    cam = kc(u, t0 - 1, S6["rea"] + 1, (3.0, 2.3, 4.2), (6.2, 2.1, 0.6), (6.4, 1.7, -10), (8.6, 1.6, -11), fov=50, near=0.05, far=4000)
    img = ciz(S, cam, u)
    cardl(img, ["En önemli etki:", "ruh sağlığı ve toplumsal yaşam"], 960, 210, win(u, S6["ruh"] - 0.4, S6["evi"] + 0.3), 50, amber=True)
    ad(img, "“Burası güvenli mi?”", win(u, S6["burd"] + 1.6, S6["rea"] + 0.2), 190, 52)
    return img


def s6_kalp(v, u):
    t0 = S6["rea"]
    k = sm((u - t0) / max(4.0, S6["biro"] - t0))
    S = ic20(u, r=20, isik=((-14, 18, 20), 44, 0.6))
    FK.uc_kap(S, u, (1 - k,) * 3, (5.8 + 5.4 * k,) * 3, 0.3)
    cam = kc(u, t0 - 1, DURS[5] + 2, (-6, 9.5, 28), (5, 9, 26), (0, 7.6, 0), fov=46, near=0.05, far=200)
    img = ciz(S, cam, u)
    AY = ("MART", "NİSAN", "MAYIS", "HAZİRAN", "TEMMUZ", "AĞUSTOS", "EYLÜL", "EKİM", "KASIM", "ARALIK")
    a = win(u, t0 + 0.3, S6["jap"] + 0.4)
    ad(img, AY[min(9, int(9.99 * clamp01((u - t0 - 0.3) / max(2.0, S6["jap"] - t0 - 0.6))))] + " 2011", a, 160, 54)
    ad(img, "16 Aralık 2011 · Kararlı durum açıklandı", win(u, S6["jap"] + 0.8, S6["biro"] + 0.1), 160, 50)
    cardl(img, ["9 ay"], 960, 170, win(u, S6["biro"] + 1.0, DURS[5] + 1.5), 70, amber=True)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_deniz), (S6["yol"] - 0.4, s6_yol), (S6["dort"] - 0.4, s6_bis), (S6["peki"] - 0.4, s6_saglik), (S6["bir"] - 0.4, s6_dosya), (S6["coc"] - 0.4, s6_yem), (S6["ayn"] - 0.4, s6_ev), (S6["rea"] - 0.4, s6_kalp)], xf=0.7)


# ================================================================= SAHNE 7 · unutulan soru
S7 = dict(cun=at(6, "Çünkü durdurmak"), sog=at(6, "Soğutmak için elektrik"), den=at(6, "Deniz bunların"), kat=at(6, "Katmanlar vardı"), bun=at(6, "Bunun kanıtı"), ve=at(6, "Ve iki reaktör"), pek=at(6, "Peki bu dalga"), kaz=at(6, "Kazadan birkaç"), sonu=at(6, "Sonuç on beş"), icin=at(6, "Sonuçlar için"), ama=at(6, "Ama beklerken"), aja=at(6, "Ajansın başkanı"), ve2=at(6, "Ve kimse"),
          kas=at(6, "Kazadan sonra Japonya"), bas=at(6, "Başka ülkeler"), amer=at(6, "Amerika'da her"), fuk=at(6, "Fukuşima'da iş"), ucu=at(6, "Üçüncü ve dördüncü"), enz=at(6, "En zoru"), sb=at(6, "Santralde biriken"), busu=at(6, "Bu suyun"), ajp=at(6, "Ajans, planın"), oca=at(6, "Ocak söndü"), ucz=at(6, "Üç kaza"), ter=at(6, "ters çalışan"), duv=at(6, "duvarı aşan"), her=at(6, "Peki her birinden"), sir=at(6, "Sıradaki bölümde"), gor=at(6, "Görüşmek"))


def s7_tava(v, u):
    cam = kc(u, -1, S7["sog"] + 1, (0.58, 1.34, 0.80), (0.30, 1.28, 0.54), (0.02, 0.95, 0), fov=40, near=0.02, far=30)
    img = ciz(tava_sahne(u, 0, 0.9), cam, u)
    cardl(img, ["Durdurmak ≠ soğutmak"], 960, 180, win(u, S7["cun"], S7["sog"] + 0.2), 62, amber=True)
    return img


def s7_zincir(v, u):
    t0 = S7["sog"]
    q = clamp01((u - S7["den"]) / max(2.0, S7["bun"] - S7["den"] - 1.0))
    su = 2.3 * sm(q)
    son = [1.0 if q < e else 0.0 for e in (0.30, 0.42, 0.54, 0.66)]
    S = studyo(u)
    FK.zincir(S, u, son, su)
    cam = kc(u, t0 - 1, S7["bun"] + 1, (-1.6, 3.4, 12.6), (1.6, 3.0, 11.6), (0, 1.8, 0), fov=46, near=0.05, far=80)
    img = ciz(S, cam, u)
    a = win(u, t0 + 0.4, S7["bun"] + 0.2)
    for x, s in ((-6, "Jeneratör"), (-2, "Pano"), (2, "Pompa"), (6, "Kalp")):
        _nokta(img, cam, (x, 0, 1.6), s, a, 40, 36)
    ad(img, "Hepsi aynı suyun altında", win(u, S7["kat"] + 0.4, S7["bun"] + 0.2), 160, 52)
    return img


def s7_kablo(v, u):
    t0 = S7["bun"]
    S = san(((340, 15, 0), 110))
    FK.santral_kiyi(S, u)
    if u > t0 + 2.0:
        FK.kablo(S, u, fade(u, t0 + 2.0, t0 + 3.4))
    cam = kc(u, t0 - 1, S7["pek"] + 1, (236, 66, 150), (262, 56, 124), (348, 16, 0), fov=46, far=9000)
    img = ciz(S, cam, u)
    a = win(u, t0 + 0.6, S7["pek"] + 0.2)
    _nokta(img, cam, (300, 12, 18), "5. ünite", a, 0, 40)
    _nokta(img, cam, (392, 12, 18), "6. ünite", a, 0, 40)
    ad(img, "Tek jeneratör, iki reaktör: ikisi de güvende", win(u, S7["ve"], S7["pek"] + 0.2), 150, 48)
    return img


def s7_hesap(v, u):
    t0 = S7["pek"]
    k = clamp01((u - S7["kaz"]) / max(2.0, S7["sonu"] + 0.6 - S7["kaz"]))
    cam = kc(u, t0 - 1, S7["icin"] + 1, (0.16, 0.44, 0.44), (0.06, 0.37, 0.34), (0, 0, 0), fov=40, near=0.02, far=20)
    img = ciz(masa_sahne(FK.hesap, u, k), cam, u)
    ad(img, "Öngörülebilir miydi?", win(u, t0 + 0.2, S7["kaz"] + 0.1), 140, 50, WHITE)
    a = fade(u, S7["kaz"] + 0.4, S7["kaz"] + 1.0) * (1 - fade(u, S7["icin"] - 0.2, S7["icin"] + 0.2))
    c, s_ = math.cos(0.04), math.sin(0.04)
    q = proj(cam, (0.18 * c + 0.045 * s_, 0.006, 0.045 * c - 0.18 * s_))
    etiket(img, "Duvar: 5,5 m", q[0] + 130, q[1], a, 32, (150, 200, 240))
    cardl(img, ["Deneme hesabı: ≈ 15 m"], 960, 160, win(u, S7["sonu"] + 0.2, S7["icin"] + 0.2), 58, amber=True)
    return img


def s7_raf(v, u):
    t0 = S7["icin"]
    cam = kc(u, t0 - 1, S7["aja"] + 1, (0.44, 0.62, 1.02), (0.22, 0.54, 0.82), (0, 0.17, 0), fov=40, near=0.02, far=20)
    img = ciz(masa_sahne(FK.raf, clamp01((u - t0 - 0.2) / 1.6)), cam, u)
    ad(img, "Ek inceleme istendi", win(u, t0 + 0.4, S7["ama"] + 0.1), 150, 48, WHITE)
    ad(img, "Beklerken önlem alınmadı", win(u, S7["ama"] + 0.3, S7["aja"] + 0.2), 150, 50)
    return img


def s7_fanus(v, u):
    t0 = S7["aja"]
    cam = kc(u, t0 - 1, S7["kas"] + 1, (0.55, 0.50, 1.05), (-0.15, 0.44, 0.92), (0, 0.21, 0), fov=40, near=0.02, far=20)
    img = ciz(masa_sahne(FK.fanus, u), cam, u)
    ad(img, "İnanç: “böyle bir kaza düşünülemez”", win(u, t0 + 2.4, S7["ve2"] + 0.1), 150, 48)
    ad(img, "Kimse sorgulamıyordu", win(u, S7["ve2"] + 0.2, S7["kas"] + 0.2), 150, 50, WHITE)
    return img


def s7_tepe(v, u):
    t0 = S7["kas"]
    S = san(((60, 27, -165), 50))
    FK.santral_kiyi(S, u, tepe_ekip=True)
    cam = kc(u, t0 - 1, S7["fuk"] + 1, (4, 35, -122), (22, 32, -136), (66, 27, -172), fov=48, far=9000)
    img = ciz(S, cam, u)
    ad(img, "Japonya: yeni ve daha yetkili denetim kurumu", win(u, t0 + 0.6, S7["bas"] + 0.1), 180, 44, WHITE)
    ad(img, "Dünyada: aşırı doğa olaylarına karşı yeniden sınama", win(u, S7["bas"] + 0.3, S7["amer"] + 0.1), 180, 42, WHITE)
    ad(img, "ABD: taşınabilir pompalar ve jeneratörler hazır", win(u, S7["amer"] + 0.3, S7["fuk"] + 0.2), 180, 44)
    return img


def s7_havuz(v, u):
    t0 = S7["fuk"]
    y = -7.6 + 0.55 * max(0.0, u - t0)
    S = kesit_havuz(u, kanca_y=min(y, -4.6), kanca_demet=True)
    S.exposure *= 1.7
    cam = kc(u, t0 - 1, S7["enz"] + 1, (3.0, -2.0, 21.0), (0.6, -3.2, 17.0), (0, -5.0, 0), fov=46, near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "3. ve 4. ünite: havuzlar boşaltıldı", win(u, S7["ucu"] + 0.2, S7["enz"] + 0.2), 160, 48)
    return img


def s7_robot(v, u):
    t0 = S7["enz"]
    S = Sahne()
    ic_mekan(S, warm=False)
    S.sun_col = (0.2, 0.2, 0.24)
    S.amb, S.env, S.exposure = 0.22, 0.2, 1.1
    S.shadow_box = ((0, 1, 0), 6)
    FK.robot_kol(S, u)
    cam = kc(u, t0 - 1, S7["sb"] + 1, (2.6, 2.9, 6.8), (1.4, 2.2, 5.0), (-0.6, 1.0, -0.4), (0.2, 0.9, -0.4), fov=46, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "En zoru: erimiş yakıtı çıkarmak", win(u, t0 + 0.4, S7["sb"] + 0.2), 160, 50)
    return img


def s7_tank(v, u):
    t0 = S7["sb"]
    S = san(((-100, 27, -230), 160))
    FK.santral_kiyi(S, u, hasar=(1, 3), tank=True)
    cam = kc(u, t0 - 1, S7["oca"] + 1, (-350, 100, -350), (-270, 92, -330), (-60, 14, -100), (-20, 10, -80), fov=46, far=9000)
    img = ciz(S, cam, u)
    ad(img, "Biriken su arıtılıyor", win(u, t0 + 0.4, S7["busu"] + 0.1), 170, 48, WHITE)
    ad(img, "Denize bırakma: 2023'te başladı", win(u, S7["busu"] + 0.2, S7["ajp"] + 0.1), 170, 48)
    cardl(img, ["IAEA: uluslararası güvenlik standartlarına uygun,", "etkisi ihmal edilebilir"], 960, 190, win(u, S7["ajp"] + 0.6, S7["oca"] + 0.2), 44)
    return img


def s7_tava2(v, u):
    t0 = S7["oca"]
    cam = kc(u, t0 - 1, S7["ucz"] + 1, (0.34, 1.32, 0.60), (0.62, 1.46, 0.90), (0.0, 0.95, 0), fov=42, near=0.02, far=30)
    return ciz(tava_sahne(u, 0, 0.0), cam, u)


def s7_uc(v, u):
    t0 = S7["ucz"]
    S = studyo(u)
    FK.uc_kaide(S, u)
    cam = kc(u, t0 - 1, S7["her"] + 1, (-2.0, 2.8, 8.8), (1.6, 2.6, 8.2), (0, 1.5, 0), fov=44, near=0.05, far=80)
    img = ciz(S, cam, u)
    for x, s, t in ((-3.4, "1979", t0 + 0.8), (0, "1986", S7["ter"]), (3.4, "2011", S7["duv"])):
        _nokta(img, cam, (x, 0, 1.2), s, win(u, t, S7["her"] + 0.2), 40, 46, AMBER)
    return img


def s7_son(v, u):
    t0 = S7["her"]
    cam = kc(u, t0 - 1, DURS[6] + 14, (-330, 60, 280), (-250, 84, 330), (40, 4, 0), fov=44, far=9000)
    S = san(aksam=1.0)
    FK.santral_kiyi(S, u)
    img = ciz(S, cam, u)
    ad(img, "Her birinden sonra hangi kural değişti?", win(u, t0 + 0.4, S7["sir"] + 0.1), 190, 50)
    cardl(img, ["Sıradaki bölüm: Her kazadan sonra"], 960, 200, win(u, S7["sir"] + 0.3, S7["gor"] + 0.4), 54, amber=True)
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
    label(img, "SIRADAKİ BÖLÜM", X, 205, a * fade(q, 0.2, 0.8), 40, CYAN, F_B)
    label(img, "BÖLÜM 14: HER KAZADAN SONRA", X, 285, a * fade(q, 0.3, 0.9), 56, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 360, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    cizgi(img, (X - 300, 440), (X + 300, 440), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 510, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("IAEA Fukuşima raporu (2015)", "ABD Nükleer Düzenleme Kurulu (NRC)", "Uluslararası Atom Enerjisi Ajansı (IAEA)")):
        label(img, r, X, 575 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Sence en kritik an hangisiydi?", X, 755, a * fade(q, 1.6, 2.2), 32, WHITE, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 855 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_tava), (S7["sog"] - 0.4, s7_zincir), (S7["bun"] - 0.4, s7_kablo), (S7["pek"] - 0.4, s7_hesap), (S7["icin"] - 0.4, s7_raf), (S7["aja"] - 0.4, s7_fanus), (S7["kas"] - 0.4, s7_tepe), (S7["fuk"] - 0.4, s7_havuz), (S7["enz"] - 0.4, s7_robot), (S7["sb"] - 0.4, s7_tank),
                     (S7["oca"] - 0.4, s7_tava2), (S7["ucz"] - 0.4, s7_uc), (S7["her"] - 0.4, s7_son)], xf=0.7)
    return end_card(img, u, S7["gor"] + 1.6)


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
    m = importlib.import_module("bolum13")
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
