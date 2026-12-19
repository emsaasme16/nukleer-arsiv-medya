#!/usr/bin/env python3
"""Bolum 8: Guvenlik katmanlari  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-08'
  python bolum08.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum08.py render_aralik K0 K1 cikis.mp4
  python bolum08.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-08/cizim/cues.json.
Senaryo: bolum-08/senaryo.md. Modeller: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b8"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-08", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 8"
SENARYO = os.path.join(ROOT, "bolum-08", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-08", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


DUZEY = ["1 · Önle", "2 · Yakala", "3 · Soğut", "4 · Yönet", "5 · Hazırlıklı ol"]


def duzey_serit(img, aktif, a):
    """ustte ince serit: bes savunma duzeyi, etkin olan yanar."""
    a = keskin(a)
    if a <= 0.003:
        return
    x0, w, y = 520, 262, 52
    kutu(img, x0 - 14, y - 34, x0 + 5 * w + 14, y + 34, a, op=0.7)
    for i, d in enumerate(DUZEY):
        on = i + 1 == aktif
        if on:
            kutu(img, x0 + i * w + 4, y - 27, x0 + (i + 1) * w - 4, y + 27, a, col=(120, 82, 20), op=0.95)
        label(img, d, x0 + (i + 0.5) * w, y, a * (1.0 if on else (0.75 if i + 1 < aktif else 0.45)), 28, WHITE, F_B if on else F_SB, 250)


def halkalar_2b(img, cx, cy, u, ts, a, R=300, tik=None):
    """dort engelin ust uste halka cizimi: pelet, kilif, celik kap, beton kabuk."""
    if a <= 0.003:
        return
    o = img.copy()
    C = (int(cx * OL), int(cy * OL))
    cols = [(236, 150, 60), (150, 190, 210), (110, 130, 150), (196, 188, 170)]
    r_ = [0.20, 0.36, 0.62, 1.0]
    for i in (3, 2, 1, 0):
        k = fade(u, ts[i] - 0.1, ts[i] + 0.7)
        if k <= 0.003:
            continue
        r = R * r_[i] * (0.86 + 0.14 * k)
        c = tuple(int(v * (0.35 + 0.65 * k)) for v in cols[i])
        if i == 0:
            cv2.circle(o, C, int(r * OL), c, -1, cv2.LINE_AA)
        else:
            cv2.circle(o, C, int(r * OL), (14, 22, 36), -1, cv2.LINE_AA)
            cv2.circle(o, C, int(r * OL), c, int((14 + 8 * (i == 3)) * OL), cv2.LINE_AA)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)


def basinc_yazi(img, val, a, x=1640, y=330):
    kutu(img, x - 190, y - 190, x + 190, y + 175, a, op=0.6)
    gosterge(img, x, y, 140, val, a, "BASINÇ")


# ================================================================= SAHNE 1 · Tezgahtaki sogan
S1 = dict(tez=at(0, "Tezgâhın"), kabuk=at(0, "Kabuğunu soyuyorsun"), onu=at(0, "Onu da ayırıyorsun"), enic=at(0, "En içteki"), uzak=at(0, "Uzakta"),
          tasar=at(0, "Onu tasarlayanlar"), tek=at(0, "tek bir duvara"), gecen=at(0, "Geçen bölümde"), bir=at(0, "Bir şey ters"),
          nrc=at(0, "Amerikan Nükleer"), bag=at(0, "Birbirinden bağımsız"), amac=at(0, "Amaç, insan"), boyle=at(0, "Böylece hiçbir"), iki=at(0, "İki basamaklı"),
          once=at(0, "Önce kazayı"), onle=at(0, "Önleyemezsen"), bu=at(0, "Bu gece"), orada=at(0, "Orada işler"), boru=at(0, "Önce bir boru"),
          sonra=at(0, "sonra elektrik"), her=at(0, "Her adımda"))


def s1_sogan(v, u):
    ac = (fade(u, S1["kabuk"], S1["kabuk"] + 2.4), fade(u, S1["onu"], S1["onu"] + 2.2), fade(u, S1["enic"] - 0.2, S1["enic"] + 2.0),
          fade(u, S1["enic"] + 1.6, S1["enic"] + 3.8))
    cam = path(u, [(-1, (0.62, 1.34, 1.25), (0.28, 0.99, 0.0), 36), (S1["kabuk"], (0.46, 1.24, 0.95), (0.30, 0.96, 0.0), 33),
                   (S1["uzak"] + 1, (0.22, 1.27, 0.82), (0.30, 0.945, 0.0), 33)], near=0.05, far=60, aperture=0.004)
    return ciz(gece_mutfagi(u, ac, parla=fade(u, S1["enic"] + 3.0, S1["enic"] + 4.5)), cam, u)


def s1_gece(v, u):
    t0 = S1["uzak"]
    cam = path(u, [(t0 - 1, (-200, 24, 170), (0, 30, -20), 40), (S1["nrc"] + 1, (-120, 22, 130), (0, 30, -10), 40)], far=4000)
    img = ciz(santral_gece(u, cam), cam, u)
    cardl(img, ["Bir şey ters giderse", "ne olur?"], 960, 200, win(u, S1["bir"] - 0.1, S1["nrc"] + 0.1), 56, amber=True)
    return img


def s1_kesit(v, u):
    t0 = S1["nrc"]
    cam = path(u, [(t0 - 1, (6.0, 23.0, 31.0), (0, 8.0, 0), 46), (S1["bu"] + 1, (15.0, 18.0, 26.0), (0, 7.0, 0), 44)])
    img = ciz(devre_sahne(u, akis=0.8), cam, u)
    cardl(img, ["Derinliğine savunma"], 960, 130, win(u, S1["nrc"] + 1.6, S1["amac"]), 54, amber=True)
    etiket(img, "Bağımsız + yedekli katmanlar", 960, 254, win(u, S1["bag"], S1["amac"]), 42)
    etiket(img, "İnsan hatasına ve makine arızasına karşı", 960, 130, win(u, S1["amac"], S1["iki"] - 0.1), 44)
    a = win(u, S1["iki"] + 0.2, S1["bu"] + 0.2)
    liste(img, ["1. Kazayı önle", "2. Büyümesini durdur"], 1500, 260, 84, [S1["once"], S1["onle"]], u, 46, 560, kutu_a=a)
    return img


def s1_yol(v, u):
    t0 = S1["bu"]
    cam = path(u, [(t0 - 1, (-110, 10, 62), (10, 18, -4), 42), (D1_ + 2, (-60, 3, 55), (14, 20, 0), 42)], far=4000)
    img = ciz(santral_gece(u, cam), cam, u)
    a = win(u, S1["orada"] + 0.2, D1_ + 1.0)
    liste(img, ["1. Boru yırtılır", "2. Elektrik kesilir"], 1500, 200, 84, [S1["boru"], S1["sonra"]], u, 46, 560, kutu_a=a)
    cardl(img, ["Sırada hangi katman var?"], 960, 420, fade(u, S1["her"] + 0.8, S1["her"] + 1.5), 52, amber=True)
    return img


D1_ = DURS[0]


def scene1(t, u):
    return shots(u, [(-2, s1_sogan), (S1["uzak"] - 0.4, s1_gece), (S1["nrc"] - 0.4, s1_kesit), (S1["bu"] - 0.4, s1_yol)], xf=1.0)


# ================================================================= SAHNE 2 · Ic ice dort engel
D2_ = DURS[1]
S2 = dict(burada=at(1, "Burada parmak"), reak=at(1, "Reaktörün bütün"), uran=at(1, "Uranyum bölündüğünde"), ulus=at(1, "Uluslararası Atom"), iki=at(1, "İkinci engel"),
          her=at(1, "Her tüp"), tup=at(1, "Tüpler demetlere"), uc=at(1, "Üçüncü engel"), dort=at(1, "Dördüncü engel"), sant=at(1, "Santrale uzaktan"), beton=at(1, "Betonarmedir"),
          pelet=at(1, "Pelet, kılıf"), kilif=at(1, "kılıf, çelik"), celik=at(1, "çelik kap"), kabuk=at(1, "beton kabuk"), biri=at(1, "Biri aşılırsa"), nrc=at(1, "Nükleer Düzenleme"),
          buyuk=at(1, "büyük bir salımın"), ama=at(1, "Ama soğanın"), bunun=at(1, "Bunun için"), guc=at(1, "Gücü denetle"), yak=at(1, "Yakıtı soğut"), rad=at(1, "Radyoaktif maddeyi"),
          simdi=at(1, "Şimdi gece"))


def s2_pelet(v, u):
    cam = path(u, [(-1, (0.055, 0.045, 0.125), (0.0, 0.010, 0.016), 24), (S2["ulus"], (0.030, 0.036, 0.105), (0.0, 0.014, 0.008), 24),
                   (S2["iki"] + 1, (-0.020, 0.050, 0.120), (0.0, 0.040, -0.010), 26)], near=0.004, far=6, aperture=0.0009)
    img = ciz(pelet_karanlik(u), cam, u)
    etiket(img, "1 · Yakıt peleti", 480, 250, win(u, S2["uran"], S2["iki"]), 48, AMBER)
    etiket(img, "Uluslararası Atom Enerjisi Ajansı: birinci engel", 620, 376, win(u, S2["ulus"], S2["iki"]), 34)
    return img


def s2_kilif(v, u):
    t0 = S2["iki"]
    cam = path(u, [(t0 - 1, (0.05, 0.10, 0.13), (0, 0.09, 0), 30), (S2["tup"] + 1, (0.075, 0.22, 0.10), (0, 0.17, 0), 32)], near=0.004, far=20)
    img = ciz(pelet_su(u, 0.25), cam, u)
    etiket(img, "2 · Yakıt kılıfı", 480, 250, win(u, S2["iki"] + 0.2, S2["tup"]), 48, AMBER)
    etiket(img, "Her tüp kapalı bir kutu", 480, 378, win(u, S2["her"], S2["tup"]), 38)
    return img


def s2_kab(v, u):
    t0 = S2["tup"]
    cam = path(u, [(t0 - 1, (2.2, 4.6, 6.4), (0, 3.6, 0), 44), (S2["uc"], (3.6, 5.6, 10.5), (0, 4.4, 0), 46), (S2["dort"] + 1, (6.2, 7.2, 15.0), (0, 5.2, 0), 46)])
    img = ciz(kab_sahne(u, 0.0, 0.10), cam, u)
    etiket(img, "3 · Çelik kap ve soğutma devresi", 480, 250, win(u, S2["uc"] + 0.1, S2["dort"]), 44, AMBER)
    return img


def s2_koruma(v, u):
    t0 = S2["dort"]
    cam = path(u, [(t0 - 1, (8.0, 20.0, 27.0), (0, 8.0, 0), 46), (S2["sant"] + 1, (14.0, 24.0, 36.0), (0, 10.0, 0), 48)])
    img = ciz(devre_sahne(u, akis=0.8), cam, u)
    etiket(img, "4 · Koruma kabı", 480, 250, win(u, S2["dort"] + 0.1, S2["sant"] + 0.2), 48, AMBER)
    return img


def s2_dis(v, u):
    t0 = S2["sant"]
    cam = path(u, [(t0 - 1, (-160, 30, 140), (0, 30, -10), 40), (S2["pelet"] + 1, (-118, 34, 112), (2, 28, -4), 38)], far=12000)
    img = ciz(santral_gun(u, cam), cam, u)
    etiket(img, "4 · Koruma kabı", 480, 250, win(u, S2["sant"] + 0.2, S2["pelet"]), 48, AMBER)
    etiket(img, "Betonarme + içi çelik kaplı", 480, 378, win(u, S2["beton"], S2["pelet"]), 38)
    return img


def s2_ozet(v, u):
    t0 = S2["pelet"]
    cam = path(u, [(t0 - 1, (19.0, 22.0, 33.0), (0, 8.0, 0), 46), (D2_ + 2, (8.0, 25.0, 36.0), (0, 8.0, 0), 46)])
    img = ciz(devre_sahne(u, akis=0.6), cam, u)
    img = dim(img, 0.75, 5)
    ts = [S2["pelet"], S2["kilif"], S2["celik"], S2["kabuk"]]
    k = fade(u, S2["ama"], S2["ama"] + 1.0)
    halkalar_2b(img, 560, 560, u, ts, 1.0, 330)
    a = 1 - fade(u, S2["bunun"] - 0.8, S2["bunun"] - 0.2)
    for i, n in enumerate(("Yakıt peleti", "Yakıt kılıfı", "Çelik kap ve devre", "Beton koruma kabı")):
        b = fade(u, ts[i], ts[i] + 0.5) * a
        say = win(u, S2["nrc"] + 1.5, S2["bunun"]) if i else 0.0
        yazi_sol(img, "%d · %s" % (i + 1, n), 1060, 300 + i * 100, b, 50, AMBER if say > 0.5 else WHITE, F_B)
    etiket(img, "Büyük salım için üçü de aşılmalı", 1400, 740, win(u, S2["buyuk"], S2["ama"] + 0.2), 42, AMBER)
    b = fade(u, S2["bunun"], S2["bunun"] + 0.6)
    yazi_sol(img, "ÜÇ TEMEL GÖREV", 1060, 300, b, 40, CYAN, F_XB)
    for i, (n, kk) in enumerate((("Gücü denetle", "guc"), ("Yakıtı soğut", "yak"), ("Radyoaktif maddeyi tut", "rad"))):
        yazi_sol(img, "%d. %s" % (i + 1, n), 1060, 400 + i * 100, fade(u, S2[kk], S2[kk] + 0.5), 46, WHITE, F_B)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_pelet), (S2["iki"] - 0.4, s2_kilif), (S2["tup"] - 0.4, s2_kab), (S2["dort"] - 0.4, s2_koruma), (S2["sant"] - 0.4, s2_dis),
                     (S2["pelet"] - 0.5, s2_ozet)], xf=0.9)


# ================================================================= SAHNE 3 · Once bozulmasin
D3_ = DURS[2]
S3 = dict(kont=at(2, "Kontrol odasında"), asil=at(2, "Aslında en"), ulus=at(2, "Uluslararası Atom"), bir=at(2, "Birinci düzey"), pay=at(2, "Payı bol"), boru=at(2, "Borular görüntülenir"),
          cunku=at(2, "Çünkü hiç"), iki=at(2, "İkinci düzey"), sic=at(2, "Sıcaklık, basınç"), deger=at(2, "Bir değer"), amac=at(2, "Amaç, küçük"), ve=at(2, "Ve şimdi"), buyuk=at(2, "Büyük bir"),
          bas=at(2, "Basınç hızla"), kor=at(2, "Koruma sistemi"), cub=at(2, "Kontrol çubukları"), zin=at(2, "zincirleme tepkime"), buna=at(2, "Buna reaktörün"), ajans=at(2, "Ajans burada"),
          gor=at(2, "Görevliler o"), gorev=at(2, "Birinci görev"), peki=at(2, "Peki tehlike"))
T_YIRT = S3["buyuk"] + 0.9


def s3_oda(v, u):
    cam = path(u, [(-1, (3.4, 2.0, 4.8), (0.0, 1.35, -2.0), 52), (S3["ulus"] + 1, (1.0, 1.8, 3.4), (-0.4, 1.4, -2.6), 50), (S3["boru"] + 1, (-1.6, 1.75, 2.8), (0.4, 1.5, -3.0), 50)], near=0.05, far=80)
    img = ciz(GV.kontrol_odasi(u, 0.0), cam, u)
    etiket(img, "Saat 03.00", 960, 200, win(u, 0.4, S3["asil"]), 44)
    k = win(u, S3["ulus"] + 0.2, S3["boru"] + 0.3)
    img = dim(img, 0.5 * k)
    a = win(u, S3["ulus"] + 1.2, S3["bir"] - 0.1)
    cardl(img, ["Beş düzeyli savunma"], 960, 260, a, 60, amber=True)
    kutu(img, 690, 340, 1230, 790, a, op=0.74)
    for i, d in enumerate(DUZEY):
        label(img, d, 960, 395 + i * 84, a * fade(u, S3["ulus"] + 1.6 + 0.25 * i, S3["ulus"] + 2.1 + 0.25 * i), 46, WHITE, F_B)
    duzey_serit(img, 1, fade(u, S3["bir"], S3["bir"] + 0.5))
    b = win(u, S3["bir"] + 0.2, S3["boru"] + 0.2)
    cardl(img, ["1. düzey: önle"], 960, 260, b, 58, amber=True)
    etiket(img, "Payı bol tasarım · kaliteli yapım · düzenli denetim", 960, 370, win(u, S3["pay"], S3["boru"] + 0.2), 42)
    return img


def s3_denetim(v, u):
    t0 = S3["boru"]
    cam = path(u, [(t0 - 1, (9.5, 5.4, 11.5), (0.6, 1.8, 0.2), 46), (S3["iki"] + 1, (6.5, 3.6, 9.5), (0.2, 1.8, 0.2), 46)], near=0.05, far=120)
    img = ciz(AC.pompa_odasi(u), cam, u)
    duzey_serit(img, 1, 1.0)
    etiket(img, "Görüntüle · dene · aç, kapat", 960, 190, win(u, S3["boru"] + 0.2, S3["cunku"] + 0.4), 42)
    etiket(img, "Hiç başlamayan arıza, yönetilmesi en kolay olandır", 960, 190, win(u, S3["cunku"] + 0.5, S3["iki"]), 42)
    return img


def s3_pano(v, u):
    t0 = S3["iki"]
    cam = path(u, [(t0 - 1, (-1.3, 1.72, -0.6), (0.5, 1.72, -3.4), 46), (S3["ve"] + 1, (1.4, 1.75, -0.9), (0.3, 1.72, -3.4), 46)], near=0.05, far=80)
    img = ciz(GV.kontrol_odasi(u, 0.0), cam, u)
    duzey_serit(img, 2, 1.0)
    etiket(img, "Sıcaklık · basınç · akış sürekli izlenir", 960, 190, win(u, S3["sic"], S3["deger"]), 42)
    etiket(img, "Sınıra yaklaşan değer geri çekilir", 960, 190, win(u, S3["deger"] + 0.1, S3["ve"]), 42)
    return img


KA = B.DONGU_A[AC.KIRIK_K] + 0.45


def _kirik_hedef():
    p = AC.kirik_nokta()
    return p + np.array([math.cos(KA), 0.0, math.sin(KA)]) * 2.2 + np.array([0, 1.0, 0])


def s3_kirik(v, u):
    t0 = S3["ve"]
    g = tuple(_kirik_hedef())
    k = fade(u, T_YIRT, T_YIRT + 0.5)
    cam = path(u, [(t0 - 1, pol(KA + 1.02, 17.6, 19.0), g, 52), (S3["kor"] + 1, pol(KA + 0.80, 17.0, 14.5), g, 50)], near=0.1, far=200)
    img = ciz(AC.kabin(u, hiz=1.0 - 0.5 * k, akis_on=1.0 - 0.7 * k, kirik=k), cam, u)
    etiket(img, "Büyük soğutma borusu yırtıldı", 960, 200, win(u, T_YIRT + 0.3, S3["kor"] + 0.2), 48, AMBER)
    basinc_yazi(img, 0.85 - 0.62 * sm((u - T_YIRT - 0.3) / 3.5), win(u, S3["ve"] + 0.3, S3["kor"] + 0.3), 1650, 420)
    return img


def s3_alarm(v, u):
    t0 = S3["kor"]
    cam = path(u, [(t0 - 1, (2.9, 1.9, 2.6), (-0.2, 1.5, -3.0), 50), (S3["cub"] + 1, (2.0, 1.8, 1.8), (-0.2, 1.6, -3.0), 48)], near=0.05, far=80)
    img = ciz(GV.kontrol_odasi(u, 1.0, 0.8), cam, u)
    etiket(img, "Koruma sistemi kendiliğinden harekete geçer", 960, 200, win(u, S3["kor"] + 0.3, S3["cub"]), 44)
    return img


def demet_sahne(u, ins):
    """dort yakit demeti ustten yakin; ortadakine kontrol cubugu demeti iner (ins: m)."""
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.8, 0), 0.6)
    S.shadow_bias = 0.0006
    yakit.assembly(S, E4, lod=-1)
    for (x, z) in ((-0.217, 0), (0.217, 0), (0, -0.217), (-0.217, -0.217), (0.217, -0.217)):
        yakit.assembly(S, TRS((x, 0, z)), lod=-1, grids=8)
    kontrol.rcca(S, E4, ins=ins)
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=30, size=0.002, speed=0.04)
    S.light((0.45, 4.9, 0.7), 1.6, (0.75, 0.92, 1.0), 4.2)
    S.light((-0.5, 4.5, 0.6), 1.2, (0.75, 0.92, 1.0), 2.0)
    return S


def s3_demet(v, u):
    t0 = S3["cub"]
    ins = -1.35 + 1.62 * clamp01((u - t0 - 0.5) / 2.8) ** 1.4
    cam = path(u, [(t0 - 1, (0.66, 4.72, 0.86), (0, 4.02, 0), 40), (S3["zin"] + 1, (0.52, 4.50, 0.70), (0, 3.92, 0), 40)], near=0.01, aperture=0.3)
    img = ciz(demet_sahne(u, ins), cam, u)
    etiket(img, "Kontrol çubukları nötronları yutar", 960, 200, win(u, t0 + 0.3, S3["zin"]), 44)
    guc_cubugu(img, 1650, 330, 360, 1.0 - 0.93 * sm((u - t0 - 0.9) / 2.2), win(u, t0, S3["zin"] + 2), "GÜÇ")
    return img


def s3_cubuk(v, u):
    t0 = S3["cub"]
    ins = sm((u - t0 - 0.3) / 2.6)
    cam = path(u, [(t0 - 1, (3.4, 6.8, 9.6), (0, 4.8, 0), 44), (S3["ajans"] + 1, (1.8, 5.4, 7.4), (0, 4.2, 0), 44)])
    img = ciz(kab_sahne(u, ins, 0.16 * (1 - 0.85 * sm((u - t0 - 1.0) / 2.5))), cam, u)
    etiket(img, "Zincirleme tepkime durdu", 960, 200, win(u, S3["zin"] + 0.5, S3["buna"]), 44)
    cardl(img, ["Ani durdurma (SCRAM)"], 960, 200, win(u, S3["buna"], S3["ajans"]), 54, amber=True)
    guc_cubugu(img, 1650, 330, 360, 1.0 - 0.93 * sm((u - t0 - 0.9) / 2.2), win(u, t0, S3["ajans"]), "GÜÇ")
    return img


def s3_gorevli(v, u):
    t0 = S3["ajans"]
    cam = path(u, [(t0 - 1, (-3.0, 1.9, 2.4), (0.8, 1.35, -1.2), 50), (S3["gorev"] + 1, (-1.4, 1.75, 2.9), (0.9, 1.3, -1.2), 48)], near=0.05, far=80)
    img = ciz(GV.kontrol_odasi(u, 0.8, 0.85), cam, u)
    etiket(img, "Otomasyon: ilk anlarda insan hatasına yer bırakma", 960, 200, win(u, S3["ajans"] + 0.3, S3["gor"]), 42)
    etiket(img, "Ekranı oku · yordamı aç · ne olduğunu anla", 960, 200, win(u, S3["gor"] + 0.2, S3["gorev"]), 42)
    return img


def s3_tamam(v, u):
    t0 = S3["gorev"]
    cam = path(u, [(t0 - 1, (-2.8, 5.0, 8.4), (0, 4.0, 0), 44), (D3_ + 2, (-1.4, 4.2, 6.4), (0, 3.4, 0), 44)])
    img = ciz(kab_sahne(u, 1.0, 0.035), cam, u)
    cardl(img, ["Güç denetim altında"], 960, 200, win(u, S3["gorev"] + 0.3, S3["peki"]), 54)
    cardl(img, ["Tehlike bitti mi?"], 960, 200, fade(u, S3["peki"] + 0.1, S3["peki"] + 0.8), 58, amber=True)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_oda), (S3["boru"] - 0.3, s3_denetim), (S3["iki"] - 0.3, s3_pano), (S3["ve"] - 0.4, s3_kirik), (S3["kor"] - 0.3, s3_alarm),
                     (S3["cub"] - 0.3, s3_demet), (S3["zin"] - 0.3, s3_cubuk), (S3["ajans"] - 0.3, s3_gorevli), (S3["gorev"] - 0.4, s3_tamam)], xf=0.8)


# ================================================================= SAHNE 4 · Duran reaktor neden isinir?
D4_ = DURS[3]
S4 = dict(ama=at(3, "Ama reaktörde"), cunku=at(3, "Çünkü içerideki"), ten=at(3, "Tencerenin içinde"), uran=at(3, "Uranyum bölünürken"), bun=at(3, "Bunlar radyoaktiftir"), buna=at(3, "Buna bozunma"),
          ne=at(3, "Ne kadar"), dur=at(3, "durdurmanın hemen"), kucuk=at(3, "Küçük görünüyor"), bin=at(3, "Bin megavat"), dur2=at(3, "durduktan hemen"), ilk=at(3, "İlk saatin"),
          gun=at(3, "İlk günün"), yani=at(3, "Yani bir"), sonra=at(3, "Sonra azalma"), hafta=at(3, "haftalar, hatta"), her=at(3, "Her reaktör"), bu=at(3, "Bu ısı uzaklaştırılmazsa"),
          yak=at(3, "Yakıt eriyebilir"), yaris=at(3, "Yani reaktörü"), ust=at(3, "Üstelik bizim"), simdi=at(3, "Şimdi o"))


def s4_mutfak(v, u):
    cam = path(u, [(-1, (0.62, 1.42, 1.05), (0.0, 1.06, 0.0), 36), (S4["uran"] + 1, (0.30, 1.32, 0.80), (0.0, 1.04, 0.0), 36)], near=0.05, far=60, aperture=0.004)
    alev = 1 - fade(u, 0.2, 0.9)
    ic = win(u, S4["ten"] + 0.5, S4["uran"] + 0.6)
    S = gece_mutfagi(u, tencere=0.9, alev=alev)
    if ic > 0:
        S.light((0.0, 1.045, 0.0), 0.16, (1.0, 0.5, 0.18), 1.3 * ic)
        S.particle((0.0, 1.04, 0.0), 0.10, (1.0, 0.5, 0.18, 0.30 * ic), kind=0, add=True)
    img = ciz(S, cam, u)
    etiket(img, "Ocak kapalı, ısı sürüyor", 960, 200, win(u, S4["cunku"], S4["ten"]), 42)
    etiket(img, "Kapatamadığın küçücük bir ocak", 960, 200, win(u, S4["ten"] + 0.3, S4["uran"]), 44, AMBER)
    return img


def s4_atom(v, u):
    t0 = S4["uran"]
    cam = path(u, [(t0 - 1, (10, 4, 150), (0, 0, -20), 42), (S4["ne"] + 1, (-14, 8, 118), (0, 0, -10), 42)], near=1.0, far=1200)
    img = ciz(bozunma(v + 1.0), cam, u)
    etiket(img, "Fisyon ürünleri", 960, 200, win(u, S4["uran"] + 0.6, S4["bun"] + 0.3), 46)
    etiket(img, "Bölünme dursa da enerji yaymayı sürdürür", 960, 200, win(u, S4["bun"] + 0.5, S4["buna"]), 42)
    cardl(img, ["Bozunma ısısı"], 960, 200, win(u, S4["buna"], S4["ne"]), 60, amber=True)
    return img


def s4_egri(v, u):
    t0 = S4["ne"]
    cam = path(u, [(t0 - 1, (-5.4, 4.6, 8.6), (2.6, 3.9, 0), 46), (S4["her"] + 1, (-3.6, 4.2, 7.0), (2.4, 3.6, 0), 46)])
    img = ciz(kab_sahne(u, 1.0, 0.05 + 0.03 * math.sin(u * 0.8)), cam, u)
    etiket(img, "Durdurmanın hemen ardından: gücün ≈ %7'si", 1330, 190, win(u, S4["dur"], S4["kucuk"] + 0.8), 42, AMBER)
    a = win(u, S4["bin"] - 0.2, S4["her"] + 0.2)
    if a > 0:
        kutu(img, 900, 130, 1850, 760, a, op=0.74)
        yazi_sol(img, "Isı gücü · 1.000 MW'lık örnek", 940, 185, a, 36, CYAN, F_B)
        for i, (ad, de, v_, kk) in enumerate((("Çalışırken", "1.000 MW", 1.0, "bin"), ("Durunca, hemen (≈ %7)", "70 MW", 0.07, "dur2"),
                                              ("İlk saat içinde (≈ %2)", "20 MW", 0.02, "ilk"), ("İlk gün içinde (≈ %1)", "10 MW", 0.01, "gun"))):
            b = a * fade(u, S4[kk], S4[kk] + 0.5)
            y = 255 + i * 126
            yazi_sol(img, ad, 940, y, b, 36, WHITE, F_SB)
            yazi_sol(img, de, 1590, y, b, 42, AMBER, F_XB)
            yatay(img, 962, y + 34, 840, 30, v_ * sm((u - S4[kk]) / 0.9), b, (236, 150, 60))
    etiket(img, "Haftalar, aylar sonra bile önemli", 1375, 820, win(u, S4["hafta"], S4["her"]), 40)
    return img


def s4_pelet(v, u):
    t0 = S4["her"]
    isi = 0.25 + 1.0 * sm((u - S4["bu"]) / 5.0)
    cam = path(u, [(t0 - 1, (0.07, 0.16, 0.13), (0, 0.13, 0), 32), (S4["yaris"] + 1, (-0.04, 0.17, 0.10), (0, 0.14, 0), 30)], near=0.004, far=20)
    img = ciz(pelet_su(u, isi), cam, u)
    etiket(img, "Her tasarım ısıyı çekecek bir yol bulmalı", 960, 200, win(u, S4["her"] + 0.3, S4["bu"]), 42)
    etiket(img, "Isı uzaklaştırılmazsa yakıt eriyebilir", 960, 200, win(u, S4["bu"] + 0.2, S4["yaris"]), 46, AMBER)
    return img


def s4_son(v, u):
    t0 = S4["yaris"]
    g = tuple(_kirik_hedef())
    cam = path(u, [(t0 - 1, pol(KA + 0.95, 17.4, 21.0), (g[0] * 0.6, g[1], g[2] * 0.6), 54), (D4_ + 2, pol(KA + 0.74, 17.0, 14.0), g, 50)], near=0.1, far=200)
    img = ciz(AC.kabin(u, hiz=0.3, akis_on=0.0, kirik=0.8, su_h=0.1), cam, u)
    cardl(img, ["Durdurmak son değil,", "ikinci tur"], 960, 220, win(u, S4["yaris"] + 0.8, S4["ust"]), 52, amber=True)
    etiket(img, "Soğutma suyu yırtıktan kaçıyor", 960, 200, win(u, S4["ust"] + 0.2, S4["simdi"]), 44)
    cardl(img, ["Suyu yerine koy"], 960, 200, fade(u, S4["simdi"] + 0.1, S4["simdi"] + 0.8), 56, amber=True)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_mutfak), (S4["uran"] - 0.4, s4_atom), (S4["ne"] - 0.4, s4_egri), (S4["her"] - 0.3, s4_pelet), (S4["yaris"] - 0.4, s4_son)], xf=0.9)


# ================================================================= SAHNE 5 · Suyu geri getir
D5_ = DURS[4]
S5 = dict(tek=at(4, "Tek bir"), ilk=at(4, "İlk yanıt"), yan=at(4, "Reaktörün yanında"), ic=at(4, "İçlerinde borlu"), bor=at(4, "Bor nötronları"), bas=at(4, "Reaktördeki basınç"), dug=at(4, "Düğme yok"),
          yal=at(4, "Yalnızca basınç"), ard=at(4, "Ardından pompalar"), yuk=at(4, "Yüksek, orta"), bsu=at(4, "Borlu suyu"), nrc=at(4, "Nükleer Düzenleme"), biri=at(4, "Biri tek"), depo=at(4, "Depo boşalırsa"),
          yir=at(4, "Yırtıktan akan"), sis=at(4, "Sistem onu"), ayni=at(4, "Aynı su"), ve=at(4, "Ve şimdi"), isik=at(4, "Işıklar sönüyor"), acil=at(4, "Acil durum"), pomp=at(4, "Pompalar yeniden"),
          muh=at(4, "Mühendisler burada"), aynı=at(4, "Aynı yangın"), yuz=at(4, "Bu yüzden"), fark=at(4, "Farklı yöntemlerle"), azot=at(4, "Azotla itilen"), takil=at(4, "Biri takılırsa"),
          gorev=at(4, "İkinci görev"))
AAk = lambda k: B.DONGU_A[k] + AC.AK_DA


def s5_tank(v, u):
    c = AC.AKC(0)
    if u < S5["ilk"] - 0.2:
        cam = path(u, [(-1, (4.0, 35.0, 17.0), (-1.0, 6.0, -1.0), 56), (S5["ilk"] + 1, (0.5, 35.0, 16.5), (-1.0, 6.0, -1.0), 54)], near=0.1, far=200)
    else:
        cam = path(u, [(S5["ilk"] - 1, pol(AAk(0) + 1.02, 17.6, 11.5), tuple(c * 0.85), 54), (S5["ic"] + 1, pol(AAk(0) + 0.90, 17.2, 9.0), tuple(c), 48)], near=0.1, far=200)
    img = ciz(AC.kabin(u, hiz=0.3, akis_on=0.0, kirik=0.5, su_h=0.1, hl=0.5 * win(u, S5["yan"] - 0.4, S5["ic"] + 2.0)), cam, u)
    duzey_serit(img, 3, fade(u, 0.6, 1.1))
    cardl(img, ["Acil çekirdek soğutma"], 960, 200, win(u, 2.0, S5["ilk"]), 54, amber=True)
    etiket(img, "4 ayrı sistem", 960, 300, win(u, S5["tek"] + 1.0, S5["ilk"]), 42)
    etiket(img, "Elektrik istemeyen tanklar", 960, 190, win(u, S5["ilk"] + 1.0, S5["ic"]), 44)
    return img


def s5_kesit(v, u):
    t0 = S5["ic"]
    lev = 0.64 - 0.36 * sm((u - S5["bas"] - 1.5) / 6.0)
    ak = win(u, S5["bas"] + 1.2, S5["ard"] + 1.0)
    cam = path(u, [(t0 - 1, (4.6, 5.6, 12.6), (1.2, 4.3, 0), 44), (S5["ard"] + 1, (2.6, 4.6, 13.8), (1.8, 4.0, 0), 44)], near=0.05, far=120)
    img = ciz(AC.ak_odasi(u, lev=lev, akis_k=ak), cam, u)
    duzey_serit(img, 3, 1.0)
    T4 = AC.AK_KESIT_T
    p = proj(cam, tuple((T4 @ np.array([1.5, 6.1, 0, 1.0]))[:3]))
    q = proj(cam, tuple((T4 @ np.array([1.5, 1.2, 0, 1.0]))[:3]))
    a = win(u, S5["ic"] + 0.3, S5["ard"])
    for (pt, tx, yy) in ((p, "Basınçlı azot", 330), (q, "Borlu su", 620)):
        cizgi(img, (pt[0], pt[1]), (1360, yy), a * 0.8)
        etiket(img, tx, 1500, yy, a, 42)
    etiket(img, "Bor nötronu yutar · su ısıyı taşır", 1440, 760, win(u, S5["bor"], S5["bas"]), 36)
    etiket(img, "Azot iter · elektrik gerekmez", 1440, 760, win(u, S5["dug"], S5["ard"]), 40, AMBER)
    return img


def s5_pompa(v, u):
    t0 = S5["ard"]
    cam = path(u, [(t0 - 1, (10.0, 5.8, 12.0), (0.4, 1.9, 0.0), 46), (S5["depo"] + 1, (8.0, 4.2, 9.6), (0.6, 1.7, 0.0), 46)], near=0.05, far=120)
    img = ciz(AC.pompa_odasi(u), cam, u)
    duzey_serit(img, 3, 1.0)
    etiket(img, "Yüksek · orta · düşük basınç pompaları", 960, 190, win(u, S5["yuk"], S5["nrc"]), 42)
    cardl(img, ["Her sistemde 2 pompa", "1'i tek başına yeterli"], 960, 225, win(u, S5["nrc"] + 1.2, S5["depo"]), 48, amber=True)
    return img


def s5_taban(v, u):
    t0 = S5["depo"]
    sa = B.DONGU_A[3] + 0.9
    g = pol(sa + 0.25, 10.5, B.ZEMIN_Y + 1.4)
    cam = path(u, [(t0 - 1, pol(sa + 1.10, 17.4, 14.0), g, 54), (S5["ve"] + 1, pol(sa + 0.86, 17.0, 11.5), g, 52)], near=0.1, far=200)
    img = ciz(AC.kabin(u, hiz=0.3, akis_on=0.0, kirik=0.5, su_h=0.3, sump=1.0, donus=fade(u, S5["sis"], S5["sis"] + 0.8)), cam, u)
    duzey_serit(img, 3, 1.0)
    etiket(img, "Akan su tabanda birikir", 960, 190, win(u, S5["yir"], S5["sis"]), 42)
    etiket(img, "Çek · soğut · yeniden çekirdeğe yolla", 960, 190, win(u, S5["sis"], S5["ve"]), 42)
    return img


T_SON = S5["isik"] - 0.5


def s5_kesinti(v, u):
    t0 = S5["ve"]
    k = fade(u, T_SON, T_SON + 0.35)
    tit = 0.10 * math.sin(u * 31) * (u > T_SON - 0.7) * (1 - k)
    cam = path(u, [(t0 - 1, (8.8, 3.4, 8.2), (0.2, 1.8, 0.0), 46), (S5["acil"] + 1, (7.6, 3.2, 7.2), (0.2, 1.8, 0.0), 46)], near=0.05, far=120)
    S = AC.pompa_odasi(u if u < T_SON else T_SON, iki_calisir=k < 0.5, calisir=k < 0.5, poz=0.8 * (1 - 0.80 * k) + tit)
    img = ciz(S, cam, u)
    etiket(img, "İkinci arıza: dış elektrik kesildi", 960, 190, win(u, S5["ve"] + 1.8, S5["acil"] + 0.1), 46, AMBER)
    return img


def s5_dizel(v, u):
    t0 = S5["acil"]
    c = fade(u, t0 + 0.4, t0 + 1.4)
    cam = path(u, [(t0 - 1, (10.5, 5.2, 11.5), (0.6, 2.2, 0), 46), (S5["muh"] + 1, (6.8, 4.2, 9.4), (0.2, 2.1, 0), 46)], near=0.05, far=120)
    img = ciz(AC.dizel_odasi(u, calisiyor=1.0 if c > 0.3 else 0.0, poz=0.22 + 0.58 * c), cam, u)
    duzey_serit(img, 3, 1.0)
    cardl(img, ["Dizel jeneratör devrede"], 960, 200, win(u, S5["acil"] + 0.8, S5["muh"]), 52)
    return img


def s5_ayri(v, u):
    t0 = S5["muh"]
    su = sm((u - S5["aynı"]) / 4.0)
    cam = path(u, [(t0 - 1, (-5.5, 6.8, 17.0), (-0.6, 2.4, -0.5), 50), (S5["azot"] + 1, (4.0, 6.2, 18.0), (0.2, 2.4, -0.5), 50)], near=0.05, far=160)
    img = ciz(GV.ayri_odalar(u, su, sol_durur=su > 0.35), cam, u)
    duzey_serit(img, 3, 1.0)
    etiket(img, "Aynı olay iki yedeği birden durdurmasın", 960, 190, win(u, S5["aynı"], S5["yuz"]), 42)
    cardl(img, ["Ayrı yer · farklı yöntem"], 960, 200, win(u, S5["yuz"] + 0.3, S5["azot"]), 50, amber=True)
    return img


def s5_son(v, u):
    t0 = S5["azot"]
    cam = path(u, [(t0 - 1, pol(AAk(1) - 1.15, 17.6, 12.0), (2.0, 4.5, 1.0), 54), (S5["gorev"], pol(AAk(1) - 0.85, 17.2, 15.0), (0.0, 4.5, 0.0), 54),
                   (D5_ + 2, pol(AAk(1) - 0.70, 16.8, 17.0), (0.0, 5.0, 0.0), 54)], near=0.1, far=200)
    img = ciz(AC.kabin(u, hiz=0.4, akis_on=0.6, kirik=0.35, su_h=0.3, enj=1.0, hl=0.25), cam, u)
    duzey_serit(img, 3, 1 - fade(u, S5["gorev"] - 0.3, S5["gorev"]))
    etiket(img, "Azotlu tank + motorlu pompa: iki ayrı yol", 960, 190, win(u, S5["azot"] + 0.4, S5["gorev"]), 42)
    cardl(img, ["Yakıt soğuyor"], 960, 200, fade(u, S5["gorev"] + 0.2, S5["gorev"] + 0.9), 56)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_tank), (S5["ic"] - 0.4, s5_kesit), (S5["ard"] - 0.3, s5_pompa), (S5["depo"] - 0.3, s5_taban), (S5["ve"] - 0.3, s5_kesinti), (S5["acil"] - 0.3, s5_dizel),
                     (S5["muh"] - 0.3, s5_ayri), (S5["azot"] - 0.4, s5_son)], xf=0.8)


# ================================================================= SAHNE 6 · Son duvarin icinde
D6_ = DURS[5]
S6 = dict(bas=at(5, "Basınç yükseliyor"), beton=at(5, "Beton kabuk"), ic=at(5, "İçindeki çelik"), sonra=at(5, "Sonra tavandan"), kub=at(5, "Kubbenin altındaki"), dam=at(5, "Damlalar buhardan"), isi=at(5, "Buharın ısısını"),
          dus=at(5, "Basınç düşer"), bu=at(5, "Bu sistem"), yan=at(5, "Yanında büyük"), peki=at(5, "Peki ya"), nrc=at(5, "Nükleer Düzenleme"), but=at(5, "Bütün alternatif"), saat=at(5, "Saat işliyor"),
          art=at(5, "Artık dördüncü"), amac=at(5, "Burada amaç"), insan=at(5, "İnsan da"), atom=at(5, "Atom Enerjisi"), baz=at(5, "Bazı santrallere"), am=at(5, "Amerika'da Nükleer"), dur=at(5, "Dürüst olalım"),
          ajans=at(5, "Ajans da"), kat=at(5, "Katmanların üst"))


def _buhar(u):
    return (0.35 + 0.65 * sm(u / 6.0)) * (1 - 0.82 * sm((u - S6["dam"]) / (S6["bu"] + 2 - S6["dam"])))


def s6_dolus(v, u):
    cam = path(u, [(-1, pol(KA + 1.00, 17.4, 16.5), tuple(_kirik_hedef()), 52), (S6["ic"] + 1, pol(KA + 1.04, 17.2, 20.5), tuple(_kirik_hedef() + np.array([0, 4.0, 0])), 54)], near=0.1, far=200)
    img = ciz(AC.kabin2(u, kirik=0.9, buhar=_buhar(u), su_h=0.3, hiz=0.4), cam, u)
    basinc_yazi(img, 0.30 + 0.5 * sm((u - 1.0) / 8.0), win(u, S6["bas"] - 0.3, S6["ic"] + 0.2), 1640, 350)
    return img


def s6_duvar(v, u):
    t0 = S6["ic"]
    cam = path(u, [(t0 - 1, (-6.5, 5.2, 11.0), (1.2, 3.6, 0.5), 44), (S6["sonra"] + 1, (-5.0, 4.8, 9.6), (1.0, 3.8, 0.8), 44)], near=0.05, far=120)
    img = ciz(AC.duvar_sahne(u), cam, u)
    etiket(img, "Çelik kaplama gazı içeride tutar", 960, 190, win(u, t0 + 0.2, S6["sonra"]), 44)
    return img


def s6_yagmur(v, u):
    t0 = S6["sonra"]
    s = fade(u, t0 + 0.2, t0 + 1.4)
    cam = path(u, [(t0 - 1, pol(-1.57, 16.4, 23.0), (0.0, 27.0, 0.0), 56), (S6["dam"], pol(-1.30, 16.8, 18.0), (0.0, 22.0, 0.0), 56), (S6["bu"], pol(-1.22, 17.0, 13.5), (0.0, 15.0, 0.0), 58),
                   (S6["peki"] + 1, pol(-1.30, 17.0, 16.0), (0.0, 14.0, 0.0), 58)], near=0.1, far=200)
    img = ciz(AC.kabin2(u, sprey=s, kirik=0.3, buhar=_buhar(u), su_h=0.3), cam, u)
    cardl(img, ["Kubbenin altından yağmur"], 960, 200, win(u, S6["sonra"] + 0.6, S6["dam"]), 50, amber=True)
    etiket(img, "Duş: buhar yeniden suya döner", 960, 190, win(u, S6["isi"], S6["bu"]), 44)
    basinc_yazi(img, 0.80 - 0.5 * sm((u - S6["dam"] - 1.0) / (S6["bu"] + 1.0 - S6["dam"])), win(u, S6["dam"], S6["bu"] + 1.5), 1640, 420)
    etiket(img, "Kendiliğinden çalışır", 960, 190, win(u, S6["bu"] + 0.2, S6["yan"]), 42)
    etiket(img, "Fanlar havayı soğutucudan geçirir", 960, 190, win(u, S6["yan"] + 0.1, S6["peki"]), 42)
    return img


def s6_karanlik(v, u):
    t0 = S6["peki"]
    k = fade(u, t0 + 0.8, t0 + 1.5)
    cam = path(u, [(t0 - 1, (-120, 22, 130), (0, 30, -10), 40), (S6["but"] + 1, (-95, 18, 108), (0, 28, -8), 40)], far=4000)
    img = ciz(karanlik_santral(u, cam, lit=1.0 if k < 0.5 else 0.0, poz=1.7 - 0.2 * k), cam, u)
    etiket(img, "Dizeller de susarsa?", 960, 200, win(u, t0 + 0.2, S6["nrc"] + 0.2), 50, AMBER)
    return img


def s6_batarya(v, u):
    t0 = S6["but"]
    cam = path(u, [(t0 - 1, (6.6, 2.6, 5.6), (-0.4, 1.1, -1.2), 46), (S6["art"] + 1, (3.6, 2.1, 4.9), (-1.0, 1.1, -1.2), 46)], near=0.05, far=80)
    img = ciz(GV.batarya_odasi(u), cam, u)
    etiket(img, "Bütün alternatif akım kayboldu", 960, 190, win(u, t0 + 0.2, t0 + 3.2), 44)
    a = win(u, t0 + 3.3, S6["art"])
    if a > 0:
        kal = 240 - 235 * sm((u - S6["saat"] + 1.0) / (S6["art"] - S6["saat"] + 0.8))
        kutu(img, 1400, 150, 1840, 400, a, op=0.74)
        label(img, "BATARYA SÜRESİ", 1620, 195, a, 32, CYAN, F_B)
        label(img, "%d:%02d" % (int(kal) // 60, int(kal) % 60), 1620, 285, a, 92, AMBER if kal > 60 else RED, F_XB)
        label(img, "yaklaşık 4 saat (incelenen senaryo)", 1620, 365, a, 25, WHITE, F_SB, 430)
    return img


def s6_safak(v, u):
    t0 = S6["art"]
    z = ROAD_Z
    cam = path(u, [(t0 - 1, (-46.0, 4.6, z + 20.0), (-20.0, 6.5, z - 14.0), 46), (S6["insan"], (-38.0, 3.2, z + 14.0), (-25.0, 3.6, z - 2.0), 46),
                   (S6["baz"] + 1, (-19.0, 2.6, z + 13.5), (-29.0, 2.0, z + 2.0), 46)], far=12000)
    img = ciz(safak_saha(u, cam), cam, u)
    duzey_serit(img, 4, fade(u, t0 + 0.3, t0 + 0.8))
    cardl(img, ["4. düzey: kazayı yönet"], 960, 200, win(u, t0 + 0.6, S6["amac"] + 0.4), 50, amber=True)
    etiket(img, "Amaç: koruma kabını ayakta tut", 960, 190, win(u, S6["amac"] + 0.6, S6["insan"]), 42)
    etiket(img, "İnsan: plan dışı duruma çözüm bulur", 960, 190, win(u, S6["insan"] + 0.3, S6["atom"]), 42)
    etiket(img, "Her tatlı su kaynağı kullanılabilir", 960, 190, win(u, S6["atom"] + 0.5, S6["baz"]), 42)
    return img


def s6_kab(v, u):
    t0 = S6["baz"]
    cam = path(u, [(t0 - 1, (-96, 26, 84), (4, 30, -4), 40), (S6["dur"] + 1, (-72, 40, 78), (4, 30, -4), 40)], far=12000)
    img = ciz(santral_gun(u, cam, steam=0.0, aksam=0.75), cam, u)
    duzey_serit(img, 4, 1.0)
    etiket(img, "Süzgeçli havalandırma: basıncı süzerek boşaltır", 960, 190, win(u, t0 + 0.4, S6["am"]), 40)
    etiket(img, "2001'den beri: ek donanım ve yöntemler", 960, 190, win(u, S6["am"] + 0.4, S6["dur"]), 42)
    return img


def s6_durust(v, u):
    t0 = S6["dur"]
    cam = path(u, [(t0 - 1, (12.0, 20.0, 30.0), (0, 8.0, 0), 46), (D6_ + 2, (4.0, 24.0, 36.0), (0, 9.0, 0), 46)])
    img = dim(ciz(devre_sahne(u, akis=0.5), cam, u), 0.35)
    cardl(img, ["Hiçbir katman kusursuz değildir"], 960, 220, win(u, t0 + 0.8, S6["kat"]), 54, amber=True)
    cardl(img, ["Bu yüzden üst üste konurlar"], 960, 220, fade(u, S6["kat"] + 0.2, S6["kat"] + 0.9), 54)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_dolus), (S6["ic"] - 0.3, s6_duvar), (S6["sonra"] - 0.4, s6_yagmur), (S6["peki"] - 0.4, s6_karanlik), (S6["but"] - 0.4, s6_batarya), (S6["art"] - 0.4, s6_safak),
                     (S6["baz"] - 0.4, s6_kab), (S6["dur"] - 0.4, s6_durust)], xf=0.9)


# ================================================================= SAHNE 7 · Soganin en dis kati
D7_ = DURS[6]
S7 = dict(am=at(6, "Amerika'da her"), bur=at(6, "Burada halkın"), kar=at(6, "Karar rüzgâra"), sek=at(6, "Yaklaşık seksen"), kir=at(6, "kirlenmiş yiyecek"), ol=at(6, "Olaylar ağırlığına"), haf=at(6, "En hafifi"), agir=at(6, "en ağırı"),
          plan=at(6, "Bu planlar"), sog=at(6, "Soğanı yeniden"), orta=at(6, "Ortada yakıt"), kilif=at(6, "kılıf, çelik"), celik=at(6, "çelik kap"), beton=at(6, "beton kabuk"), onl=at(6, "Onları ayakta"), l1=at(6, "önle, yakala"), l2=at(6, "yakala, soğut"), l3=at(6, "soğut, yönet"),
          l4=at(6, "yönet, hazırlıklı"), l5=at(6, "hazırlıklı ol"), soru=at(6, "Sorumuza dönelim"), sira=at(6, "Sıradaki katman"), boru=at(6, "Boru yırtılınca"), su=at(6, "Su kaçınca"),
          el=at(6, "Elektrik gidince"), buh=at(6, "Buhar yükselince"), kat=at(6, "Katmanlar gerçekten"), ama=at(6, "Ama tarihte"), tri=at(6, "Tri Maayl"), bu=at(6, "Bu hikâyeleri"), once=at(6, "Önce cevaplamamız"),
          yak=at(6, "Yakıt işini"), son=at(6, "Bir sonraki"), sence=at(6, "Sence en"))


def s7_hava(v, u):
    cam = path(u, [(-1, (-260, 60, 260), (0, 24, -40), 40), (S7["am"] + 2, (-300, 190, 330), (0, 10, -40), 42)], far=14000)
    img = ciz(santral_gun(u, cam, aksam=0.6), cam, u)
    duzey_serit(img, 5, fade(u, 0.8, 1.3))
    cardl(img, ["5. düzey: acil durum planı"], 960, 200, win(u, 1.6, S7["am"] + 0.6), 52, amber=True)
    return img


def _halka(img, cam, R, k, a, col):
    if a <= 0.003 or k <= 0.003:
        return
    P = []
    for j in range(241):
        an = -math.pi / 2 + 2 * math.pi * k * j / 240
        r = cam.project((math.cos(an) * R, 0.0, math.sin(an) * R))
        if r is None or r[2] <= 0:
            return
        P.append((r[0], r[1]))
    q = (np.array(P) * 4).astype(np.int32).reshape(-1, 1, 2)
    o = img.copy()
    if k > 0.98:
        cv2.fillPoly(o, [q], col, cv2.LINE_AA, shift=2)
        cv2.addWeighted(o, 0.12 * a, img, 1 - 0.12 * a, 0, img)
        o = img.copy()
    cv2.polylines(o, [q], False, (8, 14, 26), int(11 * OL), cv2.LINE_AA, shift=2)
    cv2.polylines(o, [q], False, col, int(6 * OL), cv2.LINE_AA, shift=2)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)


def s7_harita(v, u):
    t0 = S7["am"] + 1.4
    ks = [(t0 - 1, 30000.0, 0.10, 0.75), (t0 + 3, 46000.0, 0.16, 0.85), (S7["sek"] - 0.5, 52000.0, 0.30, 0.88), (S7["sek"] + 4, 188000.0, 0.10, 1.10), (S7["sog"] + 1, 206000.0, 0.03, 1.12)]
    i = max([j for j in range(len(ks)) if ks[j][0] <= u] or [0])
    if i >= len(ks) - 1:
        d, yw, pt = ks[-1][1:]
    else:
        s = sm((u - ks[i][0]) / (ks[i + 1][0] - ks[i][0]))
        d = ks[i][1] * (ks[i + 1][1] / ks[i][1]) ** s
        yw, pt = (ks[i][m] * (1 - s) + ks[i + 1][m] * s for m in (2, 3))
    cam = AC.hcam(d, yw, pt, 40, (0, 0, 9000.0 * clamp01((d - 52000) / 130000)))
    img = ciz(AC.harita_sahne(u), cam, u)
    _halka(img, cam, AC.R_DUMAN, sm((u - t0 - 0.4) / 2.0), 1.0, (236, 150, 60))
    _halka(img, cam, AC.R_GIDA, sm((u - S7["sek"] - 1.0) / 2.5), 1.0, (80, 200, 220))
    duzey_serit(img, 5, 1.0)
    etiket(img, "≈ 16 km: tahliye ya da evde kalma planı", 960, 190, win(u, S7["bur"] - 0.6, S7["kar"] + 0.2), 42, AMBER)
    etiket(img, "Karar: rüzgâr · hava · olayın hızı", 960, 190, win(u, S7["kar"] + 0.4, S7["sek"]), 42)
    etiket(img, "≈ 80 km: yiyecek ve su", 960, 190, win(u, S7["sek"] + 1.4, S7["ol"]), 44, CYAN)
    a = win(u, S7["ol"], S7["plan"] + 0.2)
    if a > 0:
        kutu(img, 1230, 150, 1860, 580, a, op=0.80)
        yazi_sol(img, "DÖRT SINIF", 1270, 200, a, 34, CYAN, F_XB)
        for j, n in enumerate(("Olağan dışı olay bildirimi", "Alarm", "Saha acil durumu", "Genel acil durum")):
            h = win(u, S7["haf"], S7["agir"]) if j == 0 else (fade(u, S7["agir"], S7["agir"] + 0.4) if j == 3 else 0.0)
            yazi_sol(img, "%d. %s" % (j + 1, n), 1270, 285 + j * 78, a, 38, AMBER if h > 0.5 else WHITE, F_B, 570)
    etiket(img, "Tatbikatlarla düzenli sınanır", 960, 190, win(u, S7["plan"] + 0.2, S7["sog"]), 42)
    return img


def s7_sogan(v, u):
    t0 = S7["sog"]
    k = 1 - sm((u - t0 - 0.2) / 3.6)
    ac = tuple(clamp01(k * 1.9 - 0.3 * j) for j in (2.4, 1.6, 0.8, 0.0))
    cam = path(u, [(t0 - 1, (0.10, 1.30, 0.92), (0.30, 0.95, 0.0), 34), (S7["soru"] + 1, (0.40, 1.22, 0.86), (0.42, 0.97, 0.0), 32)], near=0.05, far=60, aperture=0.004)
    img = ciz(gece_mutfagi(u, ac), cam, u)
    a = fade(u, S7["orta"] - 0.6, S7["orta"])
    img = dim(img, 0.8 * a, 4 * a if a > 0.01 else 0)
    halkalar_2b(img, 520, 560, u, [S7["orta"], S7["kilif"], S7["celik"], S7["beton"]], a, 320)
    b = fade(u, S7["onl"], S7["onl"] + 0.6)
    yazi_sol(img, "BEŞ DÜZEY", 1060, 270, b, 40, CYAN, F_XB)
    for i, kk in enumerate(("l1", "l2", "l3", "l4", "l5")):
        yazi_sol(img, DUZEY[i], 1060, 365 + i * 96, fade(u, S7[kk] - 0.1, S7[kk] + 0.4), 52, WHITE, F_B)
    return img


def s7_soru(v, u):
    t0 = S7["soru"]
    cam = path(u, [(t0 - 1, (14.0, 18.0, 26.0), (0, 7.0, 0), 46), (S7["boru"] + 1, (9.0, 20.0, 29.0), (0, 7.5, 0), 46)])
    img = ciz(devre_sahne(u, akis=0.8), cam, u)
    cardl(img, ["Sıradaki katman devreye girer"], 960, 200, win(u, S7["sira"], S7["boru"]), 54, amber=True)
    return img


def _adim(img, txt, a):
    etiket(img, txt, 960, 190, a, 46, AMBER)
    return img


def s7_a(v, u):
    t0 = S7["boru"]
    cam = path(u, [(t0 - 1, (0.62, 4.66, 0.82), (0, 4.0, 0), 40), (S7["su"] + 1, (0.54, 4.54, 0.72), (0, 3.94, 0), 40)], near=0.01, aperture=0.3)
    return _adim(ciz(demet_sahne(u, -1.1 + 1.37 * clamp01((u - t0) / 1.7) ** 1.4), cam, u), "Boru yırtıldı: çubuklar indi", win(u, t0 + 0.1, S7["su"]))


def s7_b(v, u):
    t0 = S7["su"]
    c = AC.AKC(1)
    cam = path(u, [(t0 - 1, pol(AAk(1) - 1.05, 17.6, 10.0), tuple(c * 0.8), 52), (S7["el"] + 1, pol(AAk(1) - 0.92, 17.3, 9.2), tuple(c * 0.8), 50)], near=0.1, far=200)
    return _adim(ciz(AC.kabin(u, hiz=0.4, akis_on=0.3, enj=1.0, hl=0.3, su_h=0.2), cam, u), "Su kaçtı: tanklar açıldı", win(u, t0 + 0.1, S7["el"]))


def s7_c(v, u):
    t0 = S7["el"]
    cam = path(u, [(t0 - 1, (8.4, 4.2, 10.0), (0.4, 2.1, 0), 46), (S7["buh"] + 1, (7.4, 3.8, 9.0), (0.4, 2.1, 0), 46)], near=0.05, far=120)
    return _adim(ciz(AC.dizel_odasi(u), cam, u), "Elektrik gitti: dizeller çalıştı", win(u, t0 + 0.1, S7["buh"]))


def s7_d(v, u):
    t0 = S7["buh"]
    cam = path(u, [(t0 - 1, pol(-1.50, 16.6, 22.0), (0.0, 26.0, 0.0), 56), (S7["ama"] + 1, pol(-1.32, 16.8, 18.5), (0.0, 22.0, 0.0), 56)], near=0.1, far=200)
    img = ciz(AC.kabin2(u, sprey=1.0, buhar=0.30, su_h=0.3), cam, u)
    _adim(img, "Buhar yükseldi: yağmur başladı", win(u, t0 + 0.1, S7["kat"]))
    cardl(img, ["Bağımsız katmanlar:", "tek hata yolun sonuna varamaz"], 960, 225, win(u, S7["kat"] + 0.6, S7["ama"]), 48, amber=True)
    return img


def s7_tarih(v, u):
    t0 = S7["ama"]
    cam = path(u, [(t0 - 1, (-240, 20, 220), (0, 34, -30), 40), (S7["once"] + 1, (-200, 24, 170), (0, 30, -20), 40)], far=4000)
    img = ciz(karanlik_santral(u, cam, lit=1.0, poz=1.6), cam, u)
    a = win(u, S7["tri"] - 0.2, S7["once"])
    if a > 0:
        kutu(img, 560, 130, 1360, 440, a, op=0.6)
    for i, n in enumerate(("Three Mile Island", "Çernobil", "Fukuşima Daiichi")):
        label(img, n, 960, 190 + i * 88, a * fade(u, S7["tri"] + i * 1.1, S7["tri"] + i * 1.1 + 0.5), 50, WHITE, F_B)
    etiket(img, "2. sezonda, dakika dakika", 960, 510, win(u, S7["bu"] + 0.3, S7["once"]), 42, AMBER)
    return img


def s7_yakit(v, u):
    t0 = S7["once"]
    cam = path(u, [(t0 - 1, (0.07, 0.14, 0.12), (0, 0.12, 0), 32), (S7["son"] + 9, (-0.05, 0.19, 0.11), (0, 0.15, 0), 30)], near=0.004, far=20)
    img = ciz(pelet_su(u, 0.30 + 0.25 * fade(u, S7["son"] + 2, S7["son"] + 6)), cam, u)
    cardl(img, ["Yakıt işini bitirdiğinde", "nereye gider?"], 960, 220, win(u, S7["yak"], S7["son"] + 0.3), 52, amber=True)
    etiket(img, "Sıradaki: kullanılmış yakıt", 960, 190, win(u, S7["son"] + 4.5, S7["sence"] - 0.5), 46)
    return img


def s7_aksam(v, u):
    t0 = S7["sence"]
    cam = path(u, [(t0 - 2, (-200, 24, 170), (0, 30, -20), 40), (D7_ + 14, (-300, 110, 280), (0, 24, -50), 42)], far=14000)
    return ciz(santral_gun(u, cam, aksam=1.0), cam, u)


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
    label(img, "BÖLÜM 9: KULLANILMIŞ YAKIT", X, 285, a * fade(q, 0.3, 0.9), 50, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Yakıt işini bitirdiğinde nereye gider?", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cizgi(img, (X - 300, 490), (X + 300, 490), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Nükleer Düzenleme Kurulu (NRC)", "Uluslararası Atom Enerjisi Ajansı (IAEA)", "ABD Enerji Bakanlığı (DOE)")):
        label(img, r, X, 618 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Sence en önemli katman hangisi?", X, 785, a * fade(q, 1.6, 2.2), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 870 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_hava), (S7["am"] + 1.4, s7_harita), (S7["sog"] - 0.4, s7_sogan), (S7["soru"] - 0.4, s7_soru), (S7["boru"] - 0.3, s7_a), (S7["su"] - 0.3, s7_b),
                    (S7["el"] - 0.3, s7_c), (S7["buh"] - 0.3, s7_d), (S7["ama"] - 0.4, s7_tarih), (S7["once"] - 0.4, s7_yakit), (S7["sence"] - 0.6, s7_aksam)], xf=0.8)
    return end_card(img, u, S7["sence"] - 0.2)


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
    m = importlib.import_module("bolum07")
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
