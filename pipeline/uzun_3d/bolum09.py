#!/usr/bin/env python3
"""Bolum 9: Kullanilmis yakit nereye gider?  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-09'
  python bolum09.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum09.py render_aralik K0 K1 cikis.mp4
  python bolum09.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-09/cizim/cues.json.
Senaryo: bolum-09/senaryo.md. Yeni modeller: modeller/yakit_yolu.py (kamp atesi, havuz, kuru kap, saha, derin depo). Eski: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b9"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-09", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 9"
SENARYO = os.path.join(ROOT, "bolum-09", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-09", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


# ================================================================= SAHNE 1 · Kuldeki koz
D1_ = DURS[0]
S1 = dict(duman=at(0, "Duman yok"), dal=at(0, "Bir dalla"), alt=at(0, "Altından turuncu"), el=at(0, "Elini yaklaştırınca"), ufle=at(0, "Hafifçe üflüyorsun"),
          ates=at(0, "Ateş sönmüş"), gecen=at(0, "Geçen bölümde"), yakit=at(0, "Yakıt işini"), bugun=at(0, "Bugünkü hikâyemizin"), reak=at(0, "Reaktörde yaklaşık"),
          bu=at(0, "Bu sürede"), nrc=at(0, "Amerikan Nükleer"), bizim=at(0, "Bizim demetimizin"), artik=at(0, "Artık ona"), ama=at(0, "Ama tıpkı"),
          bolum=at(0, "Bu bölümde"), soru=at(0, "Ve şu soruyu"))


def _kamp_kw(u, t_dal, t_alt, t_ufle):
    return dict(acik=fade(u, t_dal + 0.5, t_alt + 1.2), ufle=win(u, t_ufle, t_ufle + 3.2, 0.5), dal=fade(u, t_dal - 0.5, t_dal + 0.6))


def s1_kamp(v, u):
    cam = path(u, [(-1, (2.6, 1.25, 3.4), (0.0, 0.15, 0.0), 40), (S1["dal"], (1.3, 0.8, 1.6), (0.04, 0.06, 0.03), 38),
                   (S1["ufle"], (0.80, 0.52, 0.95), (0.06, 0.08, 0.05), 36), (S1["gecen"] + 1, (0.70, 0.46, 0.84), (0.07, 0.09, 0.05), 34)],
               near=0.03, far=200, aperture=0.002)
    img = ciz(kamp_sahne(u, **_kamp_kw(u, S1["dal"], S1["alt"], S1["ufle"])), cam, u)
    return img


def s1_santral(v, u):
    t0 = S1["gecen"]
    cam = path(u, [(t0 - 1, (-200, 24, 170), (0, 30, -20), 40), (S1["bugun"] + 1, (-150, 30, 140), (0, 28, -10), 38)], far=14000)
    img = ciz(santral_gun(u, cam, aksam=0.55), cam, u)
    cardl(img, ["Yakıt işini bitirdiğinde", "nereye gider?"], 960, 210, win(u, S1["yakit"] - 0.1, S1["bugun"] + 0.2), 56, amber=True)
    return img


def s1_demet(v, u):
    t0 = S1["bugun"]
    cam = path(u, [(t0 - 1, (1.1, 0.6, 1.5), (0, 1.2, 0), 34), (S1["bu"] + 1, (0.7, 3.4, 1.1), (0, 2.6, 0), 32)], near=0.02, far=40, aperture=0.001)
    img = ciz(demet_karanlik(u), cam, u)
    etiket(img, "Bir yakıt demeti", 480, 250, win(u, t0 + 0.3, S1["reak"] + 0.2), 46, AMBER)
    etiket(img, "≈ 5 yıl reaktörde", 480, 250, win(u, S1["reak"], S1["nrc"] + 0.3), 46, AMBER)
    return img


def s1_cekirdek(v, u):
    t0 = S1["bu"]
    cam = path(u, [(t0 - 1, (4.2, 8.0, 5.0), (0, 3.6, 0), 40), (S1["bizim"] + 1, (2.6, 7.4, 3.6), (0, 3.8, 0), 40)], near=0.05, far=80)
    hl = fade(u, S1["nrc"] + 1.0, S1["nrc"] + 2.0)
    img = ciz(cekirdek_ust(u, hl=hl), cam, u)
    cardl(img, ["Her 12-18 ayda:", "yakıtın 1/4-1/3'ü değişir"], 1440, 230, win(u, S1["nrc"] + 0.5, S1["bizim"] + 0.2), 48, amber=True)
    return img


def s1_cikis(v, u):
    t0 = S1["bizim"]
    k = fade(u, t0, S1["ama"])
    cam = path(u, [(t0 - 1, (3.0, 4.6, 4.6), (0.4, 3.8, -0.4), 42), (S1["ama"] + 1, (3.4, 7.6, 5.0), (0.4, 6.0, -0.4), 42)], near=0.05, far=80)
    img = ciz(cekirdek_ust(u, kalk=k, hl=0.0), cam, u)
    etiket(img, "Kullanılmış yakıt", 480, 250, win(u, S1["artik"], S1["ama"] + 0.3), 50, AMBER)
    return img


def s1_koz(v, u):
    t0 = S1["ama"]
    cam = path(u, [(t0 - 1, (0.70, 0.46, 0.84), (0.07, 0.09, 0.05), 34), (D1_ + 2, (1.1, 0.66, 1.3), (0.06, 0.09, 0.05), 36)],
               near=0.03, far=200, aperture=0.002)
    img = ciz(kamp_sahne(u, acik=1.0, ufle=0.25 + 0.2 * math.sin(u * 1.3), dal=0.0), cam, u)
    cardl(img, ["Kullanılmış yakıt", "nereye gider?"], 960, 210, fade(u, S1["soru"] + 0.4, S1["soru"] + 1.0), 58, amber=True)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_kamp), (S1["gecen"] - 0.4, s1_santral), (S1["bugun"] - 0.4, s1_demet), (S1["bu"] - 0.4, s1_cekirdek),
                     (S1["bizim"] - 0.4, s1_cikis), (S1["ama"] - 0.4, s1_koz)], xf=1.0)


# ================================================================= SAHNE 2 · Koz neden hala sicak
D2_ = DURS[1]
S2 = dict(reak=at(1, "Reaktöre girmeden"), nrc=at(1, "Nükleer Düzenleme"), ama=at(1, "Ama beş yıl"), bolunen=at(1, "Bölünen her"), bu=at(1, "Bu parçalara"),
          dis=at(1, "Dışarıdan bakınca"), cogu=at(1, "Çoğu kararsızdır"), kurul=at(1, "Kurul'a göre kullanılmış"), iste=at(1, "İşte közümüz"),
          zin=at(1, "Zincirleme tepkime"), peki=at(1, "Peki bu ışınım"), ornek=at(1, "Kurul'un verdiği"), on=at(1, "Reaktörden çıkarıldıktan"),
          kars=at(1, "Karşılaştırma için"), buy=at(1, "Bu yüzden kullanılmış"), uzak=at(1, "Uzaktan kumandayla"), ozaman=at(1, "O zaman ilk"),
          cevap=at(1, "Cevap şaşırtıcı"))


def s2_pelet(v, u):
    cam = path(u, [(-1, (0.055, 0.045, 0.125), (0.0, 0.010, 0.016), 24), (S2["ama"] + 1, (0.030, 0.040, 0.100), (0.0, 0.016, 0.006), 24)],
               near=0.004, far=6, aperture=0.0009)
    img = ciz(pelet_karanlik(u), cam, u)
    etiket(img, "Taze yakıt: hafif radyoaktif", 520, 250, win(u, S2["reak"], S2["ama"] + 0.3), 44, AMBER)
    etiket(img, "Kalkansız elle taşınabilir", 520, 370, win(u, S2["nrc"] + 0.4, S2["ama"] + 0.3), 36)
    return img


def s2_bozunma(v, u):
    cam = path(u, [(-1, (0, 0, 260), (0, 0, 0), 40), (40, (30, 10, 200), (0, 0, 0), 40)], far=4000)
    img = ciz(bozunma(u), cam, u)
    etiket(img, "Fisyon ürünleri", 480, 250, win(u, S2["bu"], S2["dis"] + 0.2), 48, AMBER)
    etiket(img, "Fisyon ürünleri: ısı + ışınım", 560, 250, win(u, S2["kurul"], S2["iste"] + 0.2), 46, AMBER)
    etiket(img, "Zincirleme tepkime durur · bozunma sürer", 960, 900, win(u, S2["zin"], S2["peki"] + 0.2), 42)
    return img


def s2_demet(v, u):
    t0 = S2["dis"]
    cam = path(u, [(t0 - 1, (0.5, 3.9, 0.7), (0, 3.6, 0), 34), (S2["cogu"] + 1, (0.9, 2.8, 1.3), (0, 2.2, 0), 36)], near=0.02, far=40, aperture=0.001)
    img = ciz(demet_karanlik(u), cam, u)
    etiket(img, "Dışarıdan: aynı tüpler, aynı ızgaralar", 620, 250, win(u, t0 + 0.4, S2["cogu"] + 0.2), 40)
    return img


def s2_doz(v, u):
    t0 = S2["peki"]
    cam = path(u, [(t0 - 1, (1.6, 2.2, 2.4), (0, 1.9, 0), 34), (S2["buy"] + 1, (1.9, 2.4, 2.9), (0, 2.0, 0), 34)], near=0.02, far=40)
    img = ciz(demet_karanlik(u), cam, u)
    img = dim(img, fade(u, S2["on"] - 0.5, S2["on"] + 0.3), 4)
    a1 = fade(u, S2["on"], S2["on"] + 0.6) * (1 - fade(u, S2["buy"] - 0.6, S2["buy"]))
    a2 = fade(u, S2["kars"], S2["kars"] + 0.6) * (1 - fade(u, S2["buy"] - 0.6, S2["buy"]))
    kutu(img, 260, 300, 1660, 820, max(a1, a2), op=0.6)
    yazi_sol(img, "10 yıl sonra, demet yüzeyinde", 330, 370, a1, 40, WHITE, F_B)
    yatay(img, 330, 420, 1260 * clamp01((u - S2["on"]) / 1.6), 80, 1.0, a1, AMBER)
    yazi_sol(img, "> 10.000 rem / saat", 330, 560, a1, 50, AMBER, F_XB)
    yazi_sol(img, "Öldürücü doz (bir anda, tüm vücut)", 330, 650, a2, 40, WHITE, F_B)
    yatay(img, 330, 690, 63 * clamp01((u - S2["kars"]) / 0.8), 80, 1.0, a2, CYAN)
    yazi_sol(img, "≈ 500 rem", 430, 730, a2, 46, CYAN, F_XB)
    return img


def s2_uzak(v, u):
    t0 = S2["buy"]
    cam = path(u, [(t0 - 1, (-12.0, 5.0, 10.0), (-2.0, -2.0, 0.0), 44), (S2["ozaman"] + 1, (-9.0, 3.6, 8.5), (-1.0, -3.0, 0.0), 44)], near=0.05, far=200)
    img = ciz(havuz_ust(u, kopru_x=-1.0, kanca_y=-3.0 + 0.6 * math.sin(u * 0.2), kanca_demet=True), cam, u)
    etiket(img, "Uzaktan taşıma + kalkan", 520, 250, win(u, S2["uzak"], S2["ozaman"] + 0.3), 46, AMBER)
    return img


def s2_su(v, u):
    t0 = S2["ozaman"]
    cam = path(u, [(t0 - 1, (-3.5, -6.2, 2.8), (-1.2, -9.5, 0.0), 50), (D2_ + 2, (-2.6, -6.8, 1.6), (-1.0, -9.8, 0.0), 50)], near=0.05, far=200)
    img = ciz(havuz_alt(u, cerenkov=1.0), cam, u)
    cardl(img, ["Cevap: su"], 960, 220, fade(u, S2["cevap"] + 0.3, S2["cevap"] + 0.9), 62, amber=True)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_pelet), (S2["ama"] - 0.4, s2_bozunma), (S2["dis"] - 0.4, s2_demet), (S2["cogu"] - 0.4, s2_bozunma),
                     (S2["peki"] - 0.4, s2_doz), (S2["buy"] - 0.4, s2_uzak), (S2["ozaman"] - 0.4, s2_su)], xf=0.9)


# ================================================================= SAHNE 3 · Suyun altindaki yolculuk
D3_ = DURS[2]
S3 = dict(reak=at(2, "Reaktör kabının"), vinc=at(2, "Vinç, demeti"), ama=at(2, "Ama onu"), demet=at(2, "Demet, suyla"), nrc=at(2, "Nükleer Düzenleme"),
          ve=at(2, "Ve havuza"), burasi=at(2, "Burası derin"), kurul=at(2, "Kurul'a göre su"), kalin=at(2, "Havuzun kalın"), raf=at(2, "Demetler havuzun"),
          ust=at(2, "Üstlerinde en"), bu=at(2, "Kurul'a göre bu su"), su=at(2, "Su burada"), hem=at(2, "Hem ışınımı"), aras=at(2, "Rafların arasında"),
          bor=at(2, "Demetlerin arasına"), boyle=at(2, "Böylece demetler"), dinlen=at(2, "Demetimiz burada"), har=at(2, "Közün harı"), sinir=at(2, "Ama her havuzun"))


def s3_kab(v, u):
    cam = path(u, [(-1, (2.2, 6.0, 7.4), (0, 5.0, 0), 44), (S3["vinc"] + 1, (3.2, 7.4, 9.5), (0, 5.6, 0), 46)])
    img = ciz(kab_sahne(u, 1.0, 0.0), cam, u)
    etiket(img, "Yakıt değişimi", 480, 250, win(u, 0.3, S3["vinc"] + 0.3), 50, AMBER)
    etiket(img, "Kapak açılır · üstü suyla dolar", 520, 370, win(u, S3["reak"] + 0.8, S3["vinc"] + 0.3), 38)
    return img


def s3_kaldir(v, u):
    t0 = S3["vinc"]
    k = fade(u, t0 + 0.3, S3["demet"] - 0.5)
    cam = path(u, [(t0 - 1, (2.4, 4.6, 3.8), (0.3, 4.0, -0.4), 42), (S3["demet"] + 1, (3.2, 8.4, 4.6), (0.3, 6.4, -0.4), 44)], near=0.05, far=80)
    img = ciz(cekirdek_ust(u, kalk=k), cam, u)
    etiket(img, "Demet hiç sudan çıkmaz", 520, 250, win(u, S3["ama"], S3["demet"] + 0.3), 46, AMBER)
    return img


def s3_kanal(v, u):
    t0 = S3["demet"]
    S = su_alti(u, dens=0.09)
    YY.kanal(S, u, ilerle=fade(u, t0, S3["ve"] + 0.5))
    cx = -8.0 + 16.0 * fade(u, t0, S3["ve"] + 0.5)
    cam = Cam((cx - 6.5 + 1.5 * fade(u, t0 - 1, S3["ve"] + 1), 2.6, 1.05), (cx, 0.7, 0.0), fov=46, near=0.05, far=80)
    img = ciz(S, cam, u)
    etiket(img, "Su dolu kanal: reaktörden havuza", 560, 250, win(u, t0 + 0.4, S3["ve"] + 0.3), 42, AMBER)
    etiket(img, "Yol boyunca kalkan altında", 560, 370, win(u, S3["nrc"], S3["ve"] + 0.3), 36)
    return img


def s3_kesit(v, u):
    t0 = S3["ve"]
    cam = path(u, [(t0 - 1, (6.0, 6.0, 34.0), (0.0, -4.0, 0.0), 40), (S3["su"] + 1, (3.0, 2.0, 29.0), (0.0, -5.8, 0.0), 40)], near=0.1, far=300)
    img = ciz(kesit_havuz(u, kopru_x=None), cam, u)
    olcu(img, cam, (YY.PX1 + 0.6, YY.SU_Y, YY.PZ1), (YY.PX1 + 0.6, YY.PY0, YY.PZ1), "≈ 12 m", win(u, S3["kurul"], S3["raf"] + 0.3), x_off=40)
    olcu(img, cam, (YY.PX0 - 0.6, YY.SU_Y, YY.PZ1), (YY.PX0 - 0.6, YY.RAF_Y0 + YY.RAF_H, YY.PZ1), "≥ 6 m su", win(u, S3["ust"], S3["su"] + 0.3),
         x_off=-40, sag=False)
    etiket(img, "Havuz ≈ 12 m derin", 960, 160, win(u, S3["kurul"], S3["kalin"] + 0.2), 46, AMBER)
    etiket(img, "Betonarme duvar + çelik astar", 960, 160, win(u, S3["kalin"], S3["raf"] + 0.2), 44, AMBER)
    etiket(img, "Yakıtın üstünde ≥ 6 m su", 960, 160, win(u, S3["ust"], S3["su"] + 0.3), 46, AMBER)
    return img


def s3_alt(v, u):
    t0 = S3["su"]
    cam = path(u, [(t0 - 1, (-3.8, -5.4, 3.0), (-1.4, -8.6, 0.2), 50), (S3["aras"] + 1, (-2.4, -6.6, 2.0), (-1.0, -8.6, 0.2), 50)], near=0.05, far=200)
    S = havuz_alt(u, cerenkov=0.8)
    rng = np.random.default_rng(6)
    for k in range(60):                 # isinan suyun yavas yukselisi (soguk-sicak karisimi): ince kabarciklar
        ph = (u * 0.08 + k / 60) % 1.0
        x, z = YY.raf_hucre(int(rng.integers(1, 12)), int(rng.integers(1, 12)))
        S.particle((x + 0.05 * math.sin(k + u), YY.RAF_Y0 + YY.RAF_H + ph * 4.5, z), 0.012, (0.8, 0.92, 1.0, 0.35 * math.sin(ph * math.pi)), kind=0)
    img = ciz(S, cam, u)
    etiket(img, "Su: kalkan + soğutma", 520, 250, win(u, t0 + 0.3, S3["aras"] + 0.3), 46, AMBER)
    return img


def s3_bor(v, u):
    t0 = S3["aras"]
    cam = path(u, [(t0 - 1, (-3.2, -5.6, 1.4), (-2.2, -7.9, 0.4), 46), (S3["dinlen"] + 1, (-2.7, -6.6, 1.0), (-2.0, -7.9, 0.4), 44)], near=0.03, far=200)
    img = ciz(havuz_alt(u, bor_hl=win(u, S3["bor"], S3["dinlen"], 0.8)), cam, u)
    etiket(img, "Bor levhalar: nötron yutar", 540, 250, win(u, S3["bor"], S3["dinlen"] + 0.3), 46, AMBER)
    etiket(img, "Zincirleme tepkime başlamaz", 540, 370, win(u, S3["boyle"], S3["dinlen"] + 0.3), 38)
    return img


def s3_dinlen(v, u):
    t0 = S3["dinlen"]
    cam = path(u, [(t0 - 1, (-14.0, 6.0, 11.0), (-1.0, -3.0, 0.0), 46), (D3_ + 2, (-16.0, 8.5, 14.0), (0.0, -3.0, 0.0), 46)], near=0.1, far=300)
    return ciz(havuz_ust(u, kopru_x=4.5, insan=True), cam, u)


def scene3(t, u):
    return shots(u, [(-2, s3_kab), (S3["vinc"] - 0.4, s3_kaldir), (S3["demet"] - 0.4, s3_kanal), (S3["ve"] - 0.4, s3_kesit), (S3["su"] - 0.4, s3_alt),
                     (S3["aras"] - 0.4, s3_bor), (S3["dinlen"] - 0.4, s3_dinlen)], xf=0.9)


# ================================================================= SAHNE 4 · Havuzdan kuru kaba
D4_ = DURS[3]
S4 = dict(yeni=at(3, "Yeni bir"), cevap=at(3, "Cevap, kuru"), kurul=at(3, "Kurul'a göre yakıt"), izin=at(3, "Kurul bir yıl"), akt=at(3, "Aktarma günü"),
          demet=at(3, "Demetler su"), tas=at(3, "Tasarıma göre"), sil=at(3, "Silindir yukarı"), ic=at(3, "İçindeki su"), kapak=at(3, "Sonra kapağı"),
          celik=at(3, "Çelik silindir"), cevre=at(3, "Çevresindeki beton"), kaplar=at(3, "Kurul'a göre bu kaplar"), kapan=at(3, "Santral kapandıktan"),
          dik=at(3, "Bazı tasarımlarda"), yatay=at(3, "Bazılarında ise"), ilk=at(3, "Amerika'daki ilk"), onay=at(3, "Kurul, kap"), hem=at(3, "Kurul'a göre hem"),
          artik=at(3, "Demetimiz artık"), peki=at(3, "Peki onun"))


def s4_dolu(v, u):
    cam = path(u, [(-1, (-10.0, 9.0, 9.0), (-1.0, -6.0, 0.0), 46), (S4["cevap"] + 1, (-6.0, 10.0, 6.0), (-1.0, -6.0, 0.0), 44)], near=0.1, far=300)
    img = ciz(havuz_ust(u, kopru_x=3.5, dolu_k=0.98, insan=True), cam, u)
    etiket(img, "1970'lerin sonu: havuzlar doluyor", 560, 250, win(u, 0.3, S4["cevap"] + 0.3), 42, AMBER)
    return img


def _saha_sahne(u, aksam=0.0, cut=None, plant=True):
    S = disari(u, aksam, plant)
    YY.kap_sahasi(S, TRS((0, 0, 0)), cut=cut)
    return S


def s4_saha_tanit(v, u):
    t0 = S4["cevap"]
    cam = path(u, [(t0 - 1, (34, 14, 40), (0, 2, 0), 40), (S4["akt"] + 1, (24, 9, 30), (0, 2.5, 0), 40)], far=3000)
    img = ciz(_saha_sahne(u), cam, u)
    etiket(img, "Kuru depolama kabı", 480, 250, win(u, t0 + 0.2, S4["kurul"] + 0.2), 48, AMBER)
    etiket(img, "Havuzda ≥ 5 yıl", 480, 250, win(u, S4["kurul"], S4["akt"] + 0.3), 48, AMBER)
    etiket(img, "İzin: 1 yıl · alışılan: ≈ 10 yıl", 560, 370, win(u, S4["izin"], S4["akt"] + 0.3), 38)
    return img


def s4_yukle(v, u):
    t0 = S4["akt"]
    n = int(32 * fade(u, S4["demet"], S4["sil"] - 1.0))
    cam = path(u, [(t0 - 1, (0.5, -6.0, 3.6), (4.3, -9.5, 0.0), 50), (S4["sil"] + 1, (1.2, -5.0, 2.8), (4.3, -8.2, 0.0), 48)], near=0.05, far=200)
    hang = fade(u, S4["demet"] - 0.5, S4["demet"] + 1.0)
    img = ciz(havuz_alt(u, kap=1.0, kap_dolu=n, kopru_x=4.3, kanca_y=-1.0 - 3.0 * hang, kanca_demet=n < 32), cam, u)
    etiket(img, "Çelik silindir havuzun dibinde", 560, 250, win(u, t0 + 0.3, S4["tas"] + 0.2), 42, AMBER)
    etiket(img, "Silindir: ≈ 2-6 düzine demet", 560, 250, win(u, S4["tas"], S4["sil"] + 0.3), 44, AMBER)
    return img


def s4_kapak(v, u):
    t0 = S4["sil"]
    S = studyo(u)
    kk = fade(u, S4["kapak"] - 1.0, S4["kapak"] + 0.6)
    YY.kanister(S, TRS((0, 0, 0)), kapak=kk, kaynak=win(u, S4["kapak"] + 0.8, S4["celik"], 0.4))
    cam = path(u, [(t0 - 1, (4.6, 5.4, 6.6), (0, 3.2, 0), 40), (S4["celik"] + 1, (3.4, 5.6, 5.0), (0, 3.8, 0), 40)], near=0.05, far=60)
    img = ciz(S, cam, u)
    etiket(img, "Su + hava çıkar · asal gaz", 520, 250, win(u, S4["ic"], S4["kapak"] + 0.3), 44, AMBER)
    etiket(img, "Kapak: kaynak ya da cıvata", 520, 250, win(u, S4["kapak"], S4["celik"] + 0.3), 44, AMBER)
    return img


def s4_kesit(v, u):
    t0 = S4["celik"]
    S = studyo(u)
    YY.dik_kap(S, TRS((0, 0, 0)), cut=1.0)
    cam = path(u, [(t0 - 1, (5.0, 5.0, 8.0), (0, 2.8, 0), 40), (S4["kaplar"] + 1, (3.6, 4.2, 7.4), (0, 2.8, 0), 40)], near=0.05, far=60)
    img = ciz(S, cam, u)
    etiket(img, "Çelik: sızdırmaz", 480, 250, win(u, t0 + 0.2, S4["kaplar"] + 0.3), 46, CYAN)
    etiket(img, "Beton: kalkan", 480, 370, win(u, S4["cevre"], S4["kaplar"] + 0.3), 46, AMBER)
    return img


def s4_saha(v, u):
    t0 = S4["kaplar"]
    cam = path(u, [(t0 - 1, (60, 30, 70), (0, 3, -40), 40), (S4["dik"] + 1, (40, 22, 60), (0, 5, -60), 42)], far=4000)
    img = ciz(_saha_sahne(u), cam, u)
    liste(img, ["Santral sahasında", "Santral kapandıktan sonra da", "Saha dışı ara depoda"], 1400, 220, 80,
          [t0 + 0.3, S4["kapan"], S4["kapan"] + 2.2], u, 40, 620, kutu_a=win(u, t0 + 0.1, S4["dik"] + 0.2))
    return img


def s4_dik(v, u):
    t0 = S4["dik"]
    cam = path(u, [(t0 - 1, (12, 3.0, 16), (0, 3, 0), 40), (S4["yatay"] + 1, (9, 2.4, 12), (-4, 3, 0), 40)], far=3000)
    img = ciz(_saha_sahne(u), cam, u)
    etiket(img, "Dik beton kap", 480, 250, win(u, t0 + 0.2, S4["yatay"] + 0.2), 46, AMBER)
    return img


def s4_yatay(v, u):
    t0 = S4["yatay"]
    S = disari(u, 0.2)
    S.add(BOX, TRS((0, -0.3, 0), s=(40, 0.6, 24)), YY.BETON_A)
    YY.yatay_siginak(S, TRS((0, 0, 0)), n=6, cut_k=1)
    arac.binek(S, TRS((7.5, 0.0, 6.0), ry(0.3)), col=(0.55, 0.58, 0.62), lights=0.0)
    cam = path(u, [(t0 - 1, (14, 4.5, 18), (0, 2.4, 0), 40), (S4["ilk"] + 1, (10, 3.6, 15), (-2, 2.4, 0), 40)], far=3000)
    img = ciz(S, cam, u)
    etiket(img, "Yatay beton sığınak", 480, 250, win(u, t0 + 0.2, S4["ilk"] + 0.3), 46, AMBER)
    etiket(img, "Her biri tek araçlık garaj boyu", 560, 370, win(u, t0 + 1.6, S4["ilk"] + 0.3), 38)
    return img


def s4_ilk(v, u):
    t0 = S4["ilk"]
    cam = path(u, [(t0 - 1, (-50, 26, 60), (0, 2, 0), 40), (S4["artik"] + 1, (-36, 18, 48), (0, 2, 0), 40)], far=4000)
    img = ciz(_saha_sahne(u, aksam=0.4), cam, u)
    etiket(img, "İlk tesis: 1986 · Virjinya", 480, 250, win(u, t0 + 0.2, S4["onay"] + 0.2), 44, AMBER)
    etiket(img, "Onay: 40 yıla kadar, yenilenebilir", 560, 250, win(u, S4["onay"], S4["hem"] + 0.2), 44, AMBER)
    etiket(img, "Havuz ve kuru kap: yeterli koruma", 560, 250, win(u, S4["hem"], S4["artik"] + 0.3), 44, AMBER)
    return img


def s4_son(v, u):
    t0 = S4["artik"]
    cam = path(u, [(t0 - 1, (24, 2.6, 21), (0, 3.4, 0), 38), (D4_ + 2, (30, 6.5, 27), (0, 3.0, 0), 40)], far=3000)
    img = ciz(_saha_sahne(u, aksam=0.75), cam, u)
    cardl(img, ["Onun gibi kaç demet var?"], 960, 220, fade(u, S4["peki"] + 0.2, S4["peki"] + 0.8), 54, amber=True)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_dolu), (S4["cevap"] - 0.4, s4_saha_tanit), (S4["akt"] - 0.4, s4_yukle), (S4["sil"] - 0.4, s4_kapak), (S4["celik"] - 0.4, s4_kesit),
                     (S4["kaplar"] - 0.4, s4_saha), (S4["dik"] - 0.4, s4_dik), (S4["yatay"] - 0.4, s4_yatay), (S4["ilk"] - 0.4, s4_ilk),
                     (S4["artik"] - 0.4, s4_son)], xf=0.9)


# ================================================================= SAHNE 5 · Ne kadar yer kaplar
D5_ = DURS[4]
S5 = dict(kulak=at(4, "Kulağa çok"), ama=at(4, "Ama yakıt"), hacim=at(4, "Bakanlığa göre bu miktarın"), bin=at(4, "Bin dokuz"), hepsi=at(4, "Hepsini tek"),
          yig=at(4, "Yığının yüksekliği"), bugun=at(4, "Bugün bu"), once=at(4, "Bakanlığa göre önce"), vurgu=at(4, "Bakanlığın vurguladığı"),
          kati=at(4, "Yakıt reaktöre"), asil=at(4, "Ve asıl"), enerji=at(4, "Bakanlığa göre reaktörde"), yani=at(4, "Yani közün"), insan=at(4, "İnsanın aklına"))


def s5_havuz(v, u):
    S = disari(u, 0.0, plant=False)
    YY.olimpik_havuz(S, TRS((0, 2.0, 0)), dolu=fade(u, S5["hacim"], S5["hacim"] + 2.0))
    for k in range(5):
        santral.human(S, TRS((-20 + k * 7.0, 2.0, 15.5), ry(0.3 * k)), col=srgb((60 + 20 * k, 90, 140)))
    cam = path(u, [(-1, (-48, 32, 52), (0, 1, 0), 42), (S5["bin"] + 1, (-36, 26, 42), (-4, 1, 0), 42)], far=3000)
    img = ciz(S, cam, u)
    etiket(img, "ABD: yılda ≈ 2.000 ton", 480, 250, win(u, 0.3, S5["bin"] + 0.3), 46, AMBER)
    etiket(img, "Hacmi: olimpik havuzun yarısından az", 600, 370, win(u, S5["hacim"], S5["bin"] + 0.3), 40)
    return img


def s5_saha(v, u):
    t0 = S5["bin"]
    S = disari(u, 0.0, plant=False)
    h = 8.6 * fade(u, S5["hepsi"], S5["yig"] + 0.5)
    YY.futbol_sahasi(S, TRS((0, 0, 0)), yigin_h=h)
    for k in range(6):
        santral.human(S, TRS((-30 + k * 9.0, 0, 27.0), ry(0.2 * k)), col=srgb((150, 120, 60)))
    cam = path(u, [(t0 - 1, (-90, 46, 92), (0, 0, 0), 42), (S5["bugun"] + 1, (-70, 26, 78), (0, 3, 0), 42)], far=3000)
    img = ciz(S, cam, u)
    etiket(img, "1950'lerden beri ≈ 90.000 ton", 520, 250, win(u, t0 + 0.2, S5["hepsi"] + 0.3), 44, AMBER)
    etiket(img, "Tek futbol sahası", 480, 250, win(u, S5["hepsi"], S5["bugun"] + 0.3), 46, AMBER)
    L = 50 * YY.YARD
    olcu(img, cam, (-L, 0, 24.0), (-L, h, 24.0), "< 10 yarda (≈ 9 m)", win(u, S5["yig"], S5["bugun"] + 0.3) * (h > 1.0), x_off=-30, sag=False, size=34)
    return img


def s5_yer(v, u):
    t0 = S5["bugun"]
    cam = path(u, [(t0 - 1, (80, 50, 90), (0, 0, -30), 40), (S5["vurgu"] + 1, (60, 40, 80), (0, 0, -40), 40)], far=4000)
    img = ciz(_saha_sahne(u, 0.1), cam, u)
    etiket(img, "35 eyalet · 70'ten fazla yer", 520, 250, win(u, t0 + 0.2, S5["vurgu"] + 0.3), 46, AMBER)
    etiket(img, "Önce havuz, sonra kuru kap", 520, 370, win(u, S5["once"], S5["vurgu"] + 0.3), 38)
    return img


def s5_kati(v, u):
    t0 = S5["vurgu"]
    cam = path(u, [(t0 - 1, (0.055, 0.045, 0.125), (0.0, 0.010, 0.016), 24), (S5["asil"] + 1, (0.070, 0.060, 0.140), (0.0, 0.014, 0.0), 26)],
               near=0.004, far=6, aperture=0.0009)
    img = ciz(pelet_karanlik(u), cam, u)
    etiket(img, "Katı girer · katı çıkar", 520, 250, win(u, S5["kati"], S5["asil"] + 0.3), 46, AMBER)
    return img


def s5_enerji(v, u):
    t0 = S5["asil"]
    cam = path(u, [(t0 - 1, (0.85, 0.52, 1.0), (0.07, 0.09, 0.05), 34), (D5_ + 2, (0.72, 0.46, 0.86), (0.07, 0.09, 0.05), 34)], near=0.03, far=200, aperture=0.002)
    img = ciz(kamp_sahne(u, acik=1.0, ufle=0.5 + 0.4 * win(u, S5["yani"], S5["yani"] + 3.0), dal=0.0), cam, u)
    a = win(u, S5["enerji"], S5["insan"] + 0.4)
    kutu(img, 1080, 700, 1840, 920, a, op=0.65)
    yazi_sol(img, "5 yıl sonra yakıtın içinde kalan enerji", 1110, 745, a, 34, WHITE, F_B)
    yatay(img, 1110, 790, 700, 46, 0.9 * clamp01((u - S5["enerji"]) / 1.4), a, AMBER)
    yazi_sol(img, "> %90", 1110, 875, a, 46, AMBER, F_XB)
    cardl(img, ["Neden yeniden", "kullanmıyoruz?"], 960, 220, fade(u, S5["insan"] + 0.6, S5["insan"] + 1.2), 54, amber=True)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_havuz), (S5["bin"] - 0.4, s5_saha), (S5["bugun"] - 0.4, s5_yer), (S5["vurgu"] - 0.4, s5_kati), (S5["asil"] - 0.4, s5_enerji)], xf=0.9)


# ================================================================= SAHNE 6 · Koz zamanla soner
D6_ = DURS[5]
S6 = dict(enerji=at(5, "Enerji Bakanlığı'na"), abd=at(5, "Amerika bugün"), ulus=at(5, "Uluslararası Atom"), icin=at(5, "İçindeki plütonyum"),
          geri=at(5, "Geri kalanın"), bekle=at(5, "Beklemek de"), cunku=at(5, "Çünkü köz"), rad=at(5, "Radyoaktif bir"), kull=at(5, "Kullanılmış yakıttaki"),
          yani=at(5, "Yani otuz"), altmis=at(5, "Altmış yılda"), ama=at(5, "Ama her şey"), pu=at(5, "Plütonyum iki"), nrc=at(5, "Nükleer Düzenleme"),
          koz=at(5, "Köz önce"), iste=at(5, "İşte bu yüzden"))


def s6_kesit(v, u):
    S = studyo(u)
    YY.dik_kap(S, TRS((0, 0, 0)), cut=1.0)
    cam = path(u, [(-1, (3.0, 6.6, 5.0), (0, 4.2, 0), 38), (S6["ulus"] + 1, (2.2, 5.8, 4.2), (0, 3.8, 0), 36)], near=0.05, far=60)
    img = ciz(S, cam, u)
    etiket(img, "Yeniden işleme", 480, 250, win(u, 0.2, S6["ulus"] + 0.3), 48, AMBER)
    etiket(img, "Fransa: evet · ABD: hayır", 520, 370, win(u, S6["abd"], S6["ulus"] + 0.3), 42)
    return img


def s6_mox(v, u):
    t0 = S6["ulus"]
    cam = path(u, [(t0 - 1, (0.050, 0.040, 0.118), (0.0, 0.012, 0.014), 24), (S6["geri"] + 1, (0.026, 0.038, 0.098), (0.0, 0.016, 0.004), 24)],
               near=0.004, far=6, aperture=0.0009)
    img = ciz(pelet_karanlik(u), cam, u)
    etiket(img, "Dünyada 1/3'ü yeniden işleniyor", 520, 250, win(u, t0 + 0.2, S6["geri"] + 0.3), 44, AMBER)
    etiket(img, "U + Pu → karışık oksit (MOX) yakıt", 600, 370, win(u, S6["icin"], S6["geri"] + 0.3), 40)
    return img


def s6_bekle(v, u):
    t0 = S6["geri"]
    cam = path(u, [(t0 - 1, (1.2, 0.7, 1.45), (0.05, 0.08, 0.04), 36), (S6["rad"] + 1, (0.8, 0.5, 0.95), (0.07, 0.09, 0.05), 34)], near=0.03, far=200, aperture=0.002)
    img = ciz(kamp_sahne(u, acik=1.0, sonme=0.15 + 0.45 * fade(u, S6["cunku"], S6["rad"] + 0.5)), cam, u)
    etiket(img, "Kalanın çoğu depoda bekliyor", 560, 250, win(u, t0 + 0.2, S6["bekle"] + 0.2), 42, AMBER)
    cardl(img, ["Köz zamanla söner"], 960, 220, win(u, S6["cunku"], S6["rad"] + 0.3), 56, amber=True)
    return img


def s6_bozunma(v, u):
    t0 = S6["rad"]
    cam = path(u, [(t0 - 1, (0, 0, 240), (0, 0, 0), 40), (S6["yani"] + 1, (-26, 8, 200), (0, 0, 0), 40)], far=4000)
    img = ciz(bozunma(u), cam, u)
    etiket(img, "Yarı ömür: yarısının bozunduğu süre", 620, 250, win(u, t0 + 0.2, S6["kull"] + 0.2), 42, AMBER)
    etiket(img, "Sr-90 · Cs-137: yarı ömür ≈ 30 yıl", 620, 250, win(u, S6["kull"], S6["yani"] + 0.3), 42, AMBER)
    return img


def s6_egri(v, u):
    t0 = S6["yani"]
    cam = path(u, [(t0 - 1, (3.0, 6.0, 5.0), (0, 4.0, 0), 38), (S6["ama"] + 1, (3.4, 6.2, 5.6), (0, 4.0, 0), 38)], near=0.05, far=60)
    S = studyo(u)
    YY.dik_kap(S, TRS((0, 0, 0)), cut=1.0)
    img = dim(ciz(S, cam, u), 0.8, 5)
    a = win(u, t0 - 0.3, S6["ama"] + 0.2)
    kutu(img, 360, 230, 1560, 880, a, op=0.55)
    label(img, "Sr-90 · Cs-137: kalan ışınım", 960, 290, a, 40, WHITE, F_B)
    ts = [t0 - 0.2, t0 + 0.8, S6["altmis"], S6["altmis"] + 1.6]
    for i, (yil, oran, txt) in enumerate(((0, 1.0, "1"), (30, 0.5, "½"), (60, 0.25, "¼"), (90, 0.125, "1/8"))):
        b = fade(u, ts[i], ts[i] + 0.5) * a
        x = 520 + i * 270
        h = 460 * oran
        o = img.copy()
        if b > 0.003:
            cv2.rectangle(o, (int((x - 70) * OL), int((800 - h) * OL)), (int((x + 70) * OL), int(800 * OL)), AMBER if i else (170, 180, 190), -1)
            cv2.addWeighted(o, b, img, 1 - b, 0, img)
        label(img, txt, x, 800 - h - 40, b, 44, AMBER, F_XB)
        label(img, "%d yıl" % yil, x, 845, b, 34, WHITE, F_SB)
    return img


def s6_pu(v, u):
    t0 = S6["ama"]
    cam = path(u, [(t0 - 1, (0, 0, 300), (0, 0, 0), 40), (S6["koz"] + 1, (20, -10, 260), (0, 0, 0), 40)], far=4000)
    img = ciz(bozunma(u * 0.35), cam, u)
    etiket(img, "Pu-239: yarı ömür 24.000 yıl", 560, 250, win(u, S6["pu"], S6["koz"] + 0.3), 44, AMBER)
    etiket(img, "1.000 yıl sonra: tehlikenin çoğu", 600, 370, win(u, S6["nrc"], S6["koz"] + 0.3), 40)
    etiket(img, "uranyumdan ağır elementlerden", 600, 450, win(u, S6["nrc"], S6["koz"] + 0.3), 40)
    return img


def s6_kamp(v, u):
    t0 = S6["koz"]
    cam = path(u, [(t0 - 1, (0.75, 0.48, 0.9), (0.07, 0.09, 0.05), 34), (D6_ + 2, (1.5, 0.85, 1.8), (0.05, 0.08, 0.04), 38)], near=0.03, far=200, aperture=0.002)
    img = ciz(kamp_sahne(u, acik=1.0, sonme=0.72), cam, u)
    cardl(img, ["Önce hızla soğur,", "sonra çok uzun süre ılık kalır"], 960, 220, win(u, t0 + 0.2, S6["iste"] + 0.2), 50, amber=True)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_kesit), (S6["ulus"] - 0.4, s6_mox), (S6["geri"] - 0.4, s6_bekle), (S6["rad"] - 0.4, s6_bozunma), (S6["yani"] - 0.4, s6_egri),
                     (S6["ama"] - 0.4, s6_pu), (S6["koz"] - 0.4, s6_kamp)], xf=0.9)


# ================================================================= SAHNE 7 · Son durak
D7_ = DURS[6]
S7 = dict(saha=at(6, "Santral sahalarındaki"), teks=at(6, "Kurul, Teksas"), bu=at(6, "Bu tesisler"), ulus=at(6, "Uluslararası Atom"), yuz=at(6, "Bu yüzden depolama"),
          derin=at(6, "Derin jeolojik"), yeri=at(6, "Yeri, binlerce"), dunya=at(6, "Dünyanın ilk"), ajans=at(6, "Ajansın iki"), kanada=at(6, "Kanada da"),
          yol=at(6, "Demetimizin yolculuğunu"), reak=at(6, "Reaktörde beş"), su=at(6, "Su altından"), celik=at(6, "Sonra çelik"), gun=at(6, "Bir gün"),
          sor=at(6, "Sorumuza dönelim"), once=at(6, "Önce suya"), koz=at(6, "Közü söndürmüyoruz"), sezon=at(6, "Bu sezon"), ama=at(6, "Ama bu fikri"),
          sonraki=at(6, "Bir sonraki"), sence=at(6, "Sence kullanılmış"))


def s7_saha(v, u):
    cam = path(u, [(-1, (40, 6, 50), (0, 3, 0), 40), (S7["ulus"] + 1, (62, 30, 80), (0, 0, -20), 42)], far=4000)
    img = ciz(_saha_sahne(u, aksam=0.8), cam, u)
    etiket(img, "ABD: kalıcı bertaraf tesisi yok", 520, 250, win(u, 0.3, S7["saha"] + 0.2), 44, AMBER)
    etiket(img, "Saha depolaması geçici", 520, 250, win(u, S7["saha"], S7["teks"] + 0.2), 44, AMBER)
    etiket(img, "Teksas + Yeni Meksika: 2 özel ara depo lisansı", 680, 250, win(u, S7["teks"], S7["ulus"] + 0.3), 40, AMBER)
    return img


def s7_uzun(v, u):
    t0 = S7["ulus"]
    cam = path(u, [(t0 - 1, (26, 2.5, 22), (0, 3.6, 0), 38), (S7["derin"] + 1, (32, 5.0, 28), (0, 3.2, 0), 40)], far=3000)
    img = ciz(_saha_sahne(u, aksam=0.9), cam, u)
    etiket(img, "Depolama 100 yıldan uzun sürebilir", 600, 250, win(u, S7["yuz"], S7["derin"] + 0.3), 44, AMBER)
    return img


def _kesit_zemin(S):
    """disari() zemin plakasini kaldir (kesitin onunu kapatiyordu); yalniz kaya blogunun arkasina koy."""
    S.items = [it for it in S.items if not (abs(it[2][0, 0]) >= 2999.0)]
    S.add(BOX, TRS((0, -0.65, -1800), s=(3000, 0.1, 3000)), Mat(srgb((74, 82, 56)), 1.0, 0.0, pat="cim", scale=0.05))


def s7_kesit(v, u):
    t0 = S7["derin"]
    S = disari(u, 0.0, plant=False)
    S.fog = (0.0002, 0.0, 0.0, 0.4)
    S.shadow_box = ((-40, -200, 0), 400)
    _kesit_zemin(S)
    YY.kaya_kesiti(S, TRS((0, 0, 0)), sahne_genis=1600.0)
    cam = path(u, [(t0 - 1, (-40, 120, 820), (-20, -120, 0), 42), (S7["dunya"] + 1, (20, -120, 700), (0, -300, 0), 44)], far=8000)
    img = ciz(S, cam, u)
    olcu(img, cam, (190, 0, 0), (190, YY.DEP_Y, 0), "yüzlerce metre", win(u, t0 + 0.6, S7["dunya"] + 0.3), x_off=20, size=38)
    etiket(img, "Derin jeolojik depo", 480, 250, win(u, t0 + 0.2, S7["dunya"] + 0.3), 48, AMBER)
    etiket(img, "Kararlı kaya: binlerce-milyonlarca yıl", 620, 370, win(u, S7["yeri"], S7["dunya"] + 0.3), 38)
    return img


def _tunel_sahne(u, indir=0.0):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.01, 0.01, 0.012)
    S.sun_dir = norm((0.2, 1.0, 0.1))
    S.sun_col = (0.25, 0.24, 0.22)
    S.amb, S.env = 0.35, 0.3
    S.exposure = 1.1
    S.shadow_box = ((0, 2.5, -10), 16.0)
    S.fog = (0.02, 0.0, 0.0, 0.6)
    S.fog_col = (0.03, 0.028, 0.026)
    YY.tunel(S, u, indir=indir)
    return S


def s7_tunel(v, u):
    t0 = S7["dunya"]
    cam = path(u, [(t0 - 1, (1.5, 3.6, 8.0), (-0.2, 0.6, -10.0), 50), (S7["yol"] + 1, (1.3, 3.4, 5.0), (-0.2, 0.2, -6.0), 48)], near=0.05, far=200)
    img = ciz(_tunel_sahne(u, fade(u, t0 + 1.0, S7["yol"] - 1.0)), cam, u)
    etiket(img, "Dünyanın ilk kullanılmış yakıt deposu", 640, 250, win(u, t0 + 0.2, S7["ajans"] + 0.2), 42, AMBER)
    etiket(img, "Onkalo, Finlandiya · 2026 (beklenen)", 640, 250, win(u, S7["ajans"], S7["kanada"] + 0.2), 44, AMBER)
    etiket(img, "Kanada: yer seçildi (2024)", 560, 250, win(u, S7["kanada"], S7["yol"] + 0.3), 44, AMBER)
    return img


def _adim(img, i, a):
    ad = ("1 · Reaktör", "2 · Havuz", "3 · Kuru kap", "4 · Kayanın derinliği")
    kutu(img, 300, 70, 1620, 150, a, op=0.7)
    for k, t in enumerate(ad):
        label(img, t, 465 + k * 330, 110, a * (1.0 if k == i else (0.75 if k < i else 0.35)), 34, AMBER if k == i else WHITE, F_B if k == i else F_SB, 320)


def s7_a(v, u):
    cam = path(u, [(S7["reak"] - 1, (3.0, 4.6, 4.6), (0.4, 3.8, -0.4), 42), (S7["su"] + 1, (3.2, 5.6, 4.8), (0.4, 4.6, -0.4), 42)], near=0.05, far=80)
    img = ciz(cekirdek_ust(u, kalk=0.0), cam, u)
    _adim(img, 0, fade(u, S7["reak"] - 0.3, S7["reak"] + 0.3))
    return img


def s7_b(v, u):
    cam = path(u, [(S7["su"] - 1, (-3.6, -5.6, 2.8), (-1.2, -9.0, 0.0), 50), (S7["celik"] + 1, (-2.8, -6.2, 2.0), (-1.0, -9.2, 0.0), 50)], near=0.05, far=200)
    img = ciz(havuz_alt(u, cerenkov=0.6), cam, u)
    _adim(img, 1, 1.0)
    return img


def s7_c(v, u):
    cam = path(u, [(S7["celik"] - 1, (12, 3.0, 16), (0, 3, 0), 40), (S7["gun"] + 1, (10, 2.8, 13), (-2, 3, 0), 40)], far=3000)
    img = ciz(_saha_sahne(u, aksam=0.3), cam, u)
    _adim(img, 2, 1.0)
    return img


def s7_d(v, u):
    cam = path(u, [(S7["gun"] - 1, (1.4, 3.4, 6.0), (-0.2, 0.4, -6.0), 50), (S7["sor"] + 1, (1.2, 3.2, 4.0), (-0.2, 0.0, -4.0), 50)], near=0.05, far=200)
    img = ciz(_tunel_sahne(u, fade(u, S7["gun"], S7["sor"])), cam, u)
    _adim(img, 3, 1.0 - fade(u, S7["sor"] - 0.6, S7["sor"]))
    return img


def s7_cevap(v, u):
    t0 = S7["sor"]
    S = disari(u, 0.0, plant=False)
    S.fog = (0.0002, 0.0, 0.0, 0.4)
    S.shadow_box = ((-40, -200, 0), 400)
    _kesit_zemin(S)
    YY.kaya_kesiti(S, TRS((0, 0, 0)), sahne_genis=1600.0)
    cam = path(u, [(t0 - 1, (60, -160, 620), (40, -330, 0), 44), (S7["koz"] + 1, (80, -200, 560), (40, -380, 0), 44)], far=8000)
    img = ciz(S, cam, u)
    img = dim(img, 0.5, 2)
    cardl(img, ["Kullanılmış yakıt nereye gider?"], 960, 210, win(u, t0 + 0.3, S7["once"] + 0.2), 52, amber=True)
    a = fade(u, S7["once"], S7["once"] + 0.5) * (1 - fade(u, S7["koz"] - 0.5, S7["koz"]))
    kutu(img, 260, 440, 1660, 640, a, op=0.6)
    for i, t in enumerate(("Su", "Kuru kap", "Kayanın derinliği")):
        b = fade(u, S7["once"] + i * 1.0, S7["once"] + i * 1.0 + 0.5) * a
        label(img, t, 470 + i * 490, 540, b, 54, AMBER, F_XB, 460)
        if i:
            label(img, "→", 225 + i * 490, 540, b, 54, WHITE, F_XB)
    return img


def s7_kamp(v, u):
    t0 = S7["koz"]
    cam = path(u, [(t0 - 1, (0.8, 0.5, 0.95), (0.07, 0.09, 0.05), 34), (S7["sezon"] + 1, (1.4, 0.8, 1.7), (0.05, 0.08, 0.04), 36)], near=0.03, far=200, aperture=0.002)
    img = ciz(kamp_sahne(u, acik=1.0, sonme=0.55), cam, u)
    cardl(img, ["Közü söndürmüyoruz,", "sönene kadar güvenle bekletiyoruz"], 960, 220, win(u, t0 + 0.2, S7["sezon"] + 0.2), 48, amber=True)
    return img


def s7_aksam(v, u):
    t0 = S7["sezon"]
    cam = path(u, [(t0 - 2, (-200, 24, 170), (0, 30, -20), 40), (D7_ + 14, (-300, 110, 280), (0, 24, -50), 42)], far=14000)
    img = ciz(santral_gun(u, cam, aksam=1.0), cam, u)
    etiket(img, "Bölüm 10: aynı motor, farklı araba", 960, 220, win(u, S7["sonraki"], S7["sence"] - 0.3), 44, AMBER)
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
    label(img, "BÖLÜM 10: REAKTÖR TÜRLERİ", X, 285, a * fade(q, 0.3, 0.9), 50, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Aynı motor, farklı arabalar", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cizgi(img, (X - 300, 490), (X + 300, 490), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Nükleer Düzenleme Kurulu (NRC)", "ABD Enerji Bakanlığı (DOE)", "Uluslararası Atom Enerjisi Ajansı (IAEA)")):
        label(img, r, X, 618 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Yeniden işlemek mi, derine yerleştirmek mi?", X, 785, a * fade(q, 1.6, 2.2), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 870 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_saha), (S7["ulus"] - 0.4, s7_uzun), (S7["derin"] - 0.4, s7_kesit), (S7["dunya"] - 0.4, s7_tunel), (S7["reak"] - 0.3, s7_a),
                    (S7["su"] - 0.3, s7_b), (S7["celik"] - 0.3, s7_c), (S7["gun"] - 0.3, s7_d), (S7["sor"] - 0.4, s7_cevap), (S7["koz"] - 0.4, s7_kamp),
                    (S7["sezon"] - 0.6, s7_aksam)], xf=0.8)
    return end_card(img, u, S7["sence"] + 0.8)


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
    m = importlib.import_module("bolum09")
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
