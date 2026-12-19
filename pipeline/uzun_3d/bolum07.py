#!/usr/bin/env python3
"""Bolum 7: Radyasyon ve doz  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-07'
  python bolum07.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum07.py render_aralik K0 K1 cikis.mp4
  python bolum07.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-07/cizim/cues.json.
Senaryo: bolum-07/senaryo.md. Modeller: modeller/doz.py (kumsal, laboratuvar, DNA, tomografi, meyveler), modeller/ev.py
(kesitli ev ve radon), modeller/cernobil.py, dunya.py, bulut.py, ucak.py, birincil.py, santral.py. Ortak govde bolum06.py'den.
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b7"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-07", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 7"
SENARYO = os.path.join(ROOT, "bolum-07", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-07", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


# ================================================================= Bolum 7 ortak
import doz as DZ
import ev as EV
import cernobil as CN
import dunya as DN
import bulut as BL
import ucak as UC
import mutfak as MKT


def ortam_kumsal(S, aksam=0.0):
    def kr(a, b):
        return tuple(np.array(a) * (1 - aksam) + np.array(b) * aksam)
    gunduz(S)
    S.sun_dir = norm(np.array(kr([0.55, 0.62, 0.42], [-0.62, 0.20, -0.72])))
    S.sun_col = kr([2.5, 2.3, 2.0], [1.9, 1.05, 0.55])
    S.sky_zen = kr([0.10, 0.22, 0.50], [0.10, 0.12, 0.26])
    S.sky_hor = kr([0.42, 0.52, 0.64], [0.70, 0.40, 0.24])
    S.clouds = 0.4
    S.sun_disk = 0.0
    S.amb = 0.85
    S.exposure = 0.82 + 0.18 * aksam
    S.bloom, S.bloom_th = 0.22, 2.5
    S.fog = (0.0003, 0.01, 0.0, 0.5)
    S.fog_col = kr([0.42, 0.52, 0.64], [0.60, 0.38, 0.26])
    S.shadow_box = ((0, 0, 0), 9.0)
    S.ssao = 0.0                           # kum dalgalarinda SSAO leke yapiyor


TAS_M = Mat(srgb((112, 104, 96)), 0.97, 0.0, pat="toprak", scale=2.2)


def kumsal_sahne(u, aksam=0.0, golgede=False, kaya=False, sh=None, **kw):
    S = Sahne()
    ortam_kumsal(S, aksam)
    DZ.kumsal(S, u, **kw)
    if golgede:
        DZ.insan(S, TRS((-0.35, 0.0, -0.35), ry(0.5)), ust=srgb((226, 220, 206)), alt=srgb((64, 98, 132)))
    if kaya:
        for k, (x, z, s) in enumerate(((3.0, 2.2, 0.28), (3.42, 1.95, 0.16), (2.66, 2.5, 0.12), (3.3, 2.62, 0.09))):
            S.add(("tas7_%d" % k, lambda k=k: EV.m_rock(300 + k, 220)), TRS((x, s * 0.35, z), ry(k * 1.3), (s, s * 0.75, s)), TAS_M)
    if sh is not None:
        S.shadow_box = sh
    return S


def lab_sahne(u, sh=((0, 1.0, 0), 2.6), w=5.0):
    S = Sahne()
    DZ.lab_ortam(S, sh)
    DZ.lab(S, w)
    return S


K0 = np.array([-1.75, 1.09, 0.0])            # kaynagin yeri (agzi +x)


def uzman(S, T, yuru=0.0):
    DZ.insan(S, T, ust=srgb((90, 120, 150)), alt=srgb((54, 60, 74)), onluk=True, yuru=yuru)


def saha_gun(u, cam, aksam=0.0):
    return santral_gun(u, cam, steam=0.05, aksam=aksam)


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


# ================================================================= SAHNE 1 · Kumsalda bir ogle
D1 = DURS[0]
S1 = dict(on=at(0, "On dakika"), butun=at(0, "Bütün öğleden"), gunes=at(0, "Güneş aynı"), iste=at(0, "İşte bu bölümün"),
          gecen=at(0, "Geçen bölümde"), rad=at(0, "Radyasyon ne zaman"), oysa=at(0, "Oysa radyasyon"), nrc=at(0, "Nükleer Düzenleme"),
          solu=at(0, "Soluduğumuz havada"), yani=at(0, "Yani soru"), dogru=at(0, "Doğru soru"), bu=at(0, "Bu yolculukta"),
          sonra=at(0, "Sonra onu"), ard=at(0, "Ardından günlük"), en=at(0, "En sonda"))


def s1_kumsal(v, u):
    cam = path(u, [(-1, (5.2, 1.15, 7.4), (-0.4, 1.0, -2.0), 44), (S1["gunes"] + 1, (3.4, 1.25, 5.6), (-0.5, 1.0, -2.0), 44)], far=12000,
               aperture=0.03)
    img = ciz(kumsal_sahne(u), cam, u)
    a = win(u, S1["on"] - 0.2, S1["gunes"] + 0.2)
    if a > 0:
        kutu(img, 1120, 110, 1840, 330, a, op=0.66)
        yazi_sol(img, "10 dakika", 1160, 165, a, 36)
        yatay(img, 1430, 147, 370, 36, 0.07 * sm((u - S1["on"]) / 1.5), a, (240, 200, 90))
        a2 = a * fade(u, S1["butun"] - 0.2, S1["butun"] + 0.3)
        yazi_sol(img, "Bütün öğleden sonra", 1160, 225, a2, 36)
        yatay(img, 1160, 258, 640, 36, sm((u - S1["butun"]) / 2.5), a2, (232, 110, 60))
    return img


def s1_golge(v, u):
    cam = path(u, [(S1["gunes"] - 1, (-3.6, 1.5, 4.6), (0.1, 1.05, -0.6), 42), (S1["gecen"] + 1, (-2.7, 1.45, 4.0), (0.1, 1.1, -0.6), 42)],
               far=12000, aperture=0.03)
    img = ciz(kumsal_sahne(u, golgede=True), cam, u)
    etiket(img, "Aynı güneş · farklı süre", 960, 140, win(u, S1["gunes"], S1["iste"]), 46)
    cardl(img, ["DOZ"], 960, 160, win(u, S1["iste"] + 2.4, S1["gecen"] + 0.3), 92, amber=True)
    return img


def s1_santral(v, u):
    cam = path(u, [(S1["gecen"] - 1, (-200, 24, 170), (0, 30, -20), 40), (S1["oysa"] + 1, (-160, 30, 140), (0, 34, -10), 40)], far=9000,
               aperture=0.1)
    img = ciz(saha_gun(u, cam, 0.55), cam, u)
    cardl(img, ["Radyasyon ne zaman tehlikeli olur?"], 960, 140, win(u, S1["rad"] - 0.1, S1["oysa"] + 0.2), 54, amber=True)
    return img


def kozmik_yagmur(S, u, n=70, a=1.0):
    rng = np.random.default_rng(6)
    d = norm(np.array([-0.75, -0.28, -0.45]))
    for k in range(n):
        p0 = np.array([rng.uniform(-4000, 22000), rng.uniform(-9000, 13000), rng.uniform(-3000, 16000)])
        f = (u * 0.16 + rng.uniform(0, 1)) % 1.0
        p = p0 + d * (f - 0.5) * 26000
        if np.linalg.norm(p) < 6700:
            continue
        for j in range(7):
            S.particle(tuple(p - d * j * 190), 85 * (1 - j / 8), (0.6, 0.78, 1.0, 0.6 * a * (1 - j / 7) * math.sin(math.pi * f)), add=True)


def s1_dunya(v, u):
    cam = path(v, [(0, (9500, 6500, 25500), (-1500, 0, 0), 40), (S1["solu"] - S1["oysa"] + 1, (7000, 5600, 23000), (-1800, 0, 0), 40)],
               near=50, far=400000)
    S = Sahne()
    DN.dunya(S, t=u, faz=2.4, gunes=(0.62, 0.3, 0.62), gunes_siddet=17)
    S.bloom, S.bloom_th = 0.25, 2.0
    kozmik_yagmur(S, u)
    img = ciz(S, cam, u)
    etiket(img, "Radyasyon Dünya oluştuğundan beri çevremizde", 960, 140, win(u, S1["oysa"] + 0.4, S1["nrc"] + 0.2), 42, maxw=1500)
    ts = [S1["nrc"] + 2.0, S1["nrc"] + 3.3, S1["nrc"] + 4.8, S1["solu"] + 5]
    liste(img, ["Uzaydan", "Yerden", "Bedenimizin içinden"], 1500, 300, 78, ts, u, 46, 620, kutu_a=win(u, ts[0] - 0.5, S1["solu"] + 0.3))
    return img


def ortam_ev(S):
    gunduz(S)
    S.sun_dir = norm((0.5, 0.45, 0.35))
    S.sun_col = (2.2, 2.05, 1.85)
    S.sky_zen, S.sky_hor = (0.10, 0.21, 0.48), (0.42, 0.5, 0.62)
    S.sun_disk, S.amb, S.exposure = 0.0, 0.85, 0.82
    S.bloom, S.bloom_th = 0.22, 2.5
    S.fog, S.fog_col = (0.0007, 0.01, 0.0, 0.55), (0.42, 0.5, 0.62)
    S.shadow_box = ((0, 0, 0), 16)
    S.bg = (0.30, 0.38, 0.50)


def ev_sahne(u, gaz=1.0):
    S = Sahne()
    ortam_ev(S)
    EV.zemin_kesit(S)
    EV.ev(S, TRS((0, 0, 0)), kesik=True, t=u)
    EV.catlaklar(S)
    EV.gaz_yer(S, u, a=0.75 * gaz)
    EV.gaz_ic(S, u, a=0.7 * gaz)
    EV.gaz_dis(S, u, a=0.5 * gaz)
    return S


def s1_ev(v, u):
    cam = path(u, [(S1["solu"] - 1, (7.0, 3.2, 21.0), (0.3, 1.4, 0), 42), (S1["yani"] + 1, (4.2, 2.8, 17.5), (0.0, 1.5, 0), 42)], far=400,
               aperture=0.03)
    img = ciz(ev_sahne(u), cam, u)
    etiket(img, "Hava · yemek · su · duvarlar", 960, 130, win(u, S1["solu"] + 0.2, S1["yani"] + 0.3), 46)
    return img


def s1_soru(v, u):
    cam = path(u, [(S1["yani"] - 1, (-6.5, 1.7, 6.5), (0.6, 0.9, -3.0), 46), (D1 + 1, (-4.2, 2.1, 7.6), (1.4, 0.9, -3.0), 46)], far=12000,
               aperture=0.03)
    img = ciz(kumsal_sahne(u, golgede=True), cam, u)
    cardl(img, ["Ne kadar? · Ne türden? · Ne sürede?"], 960, 140, win(u, S1["dogru"] + 0.4, S1["bu"] + 0.3), 54, amber=True)
    ts = [S1["bu"] + 0.8, S1["sonra"], S1["ard"], S1["en"], D1 + 6]
    liste(img, ["Işınım nedir?", "Nasıl ölçülür?", "Günlük dozlar", "Tehlike ve korunma"], 1480, 250, 76, ts, u, 44, 640,
          kutu_a=fade(u, S1["bu"] + 0.3, S1["bu"] + 0.9))
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_kumsal), (S1["gunes"] - 0.3, s1_golge), (S1["gecen"] - 0.3, s1_santral), (S1["oysa"] - 0.3, s1_dunya),
                     (S1["solu"] - 0.3, s1_ev), (S1["yani"] - 0.3, s1_soru)], xf=1.0)


# ================================================================= SAHNE 2 · Isinimin uc yolcusu
D2 = DURS[1]
S2 = dict(bazi=at(1, "Bazı çekirdekler"), fazla=at(1, "Fazla enerjilerini"), cevre=at(1, "Çevre Koruma"), her=at(1, "Her ışınım"),
          radyo=at(1, "Radyo dalgaları"), iyon=at(1, "İyonlaştırıcı ışınım"), cekir=at(1, "Çekirdekten üç"), bir=at(1, "Birincisi alfa"),
          ajansa=at(1, "Ajansa göre derinin"), ama=at(1, "Ama yutulur"), iki=at(1, "İkincisi beta"), onu=at(1, "Onu bir kat"),
          uc=at(1, "Üçüncüsü gama"), dur=at(1, "Onu durdurmak"), ront=at(1, "Röntgen ışını"), demek=at(1, "Demek ki"), isin=at(1, "Işınımın türü"))


def s2_tas(v, u):
    cam = path(u, [(-1, (4.5, 0.95, 4.2), (3.05, 0.12, 2.2), 36), (S2["bazi"] + 1, (3.45, 0.42, 2.85), (3.02, 0.12, 2.2), 30)], far=12000,
               aperture=0.05)
    img = ciz(kumsal_sahne(u, kaya=True, sh=((3, 0, 2.2), 2.5)), cam, u)
    z = fade(u, S2["bazi"] - 1.6, S2["bazi"] - 0.2)
    if z > 0:                              # tasin icine: kadraja dogru yakinlasma
        h, w = img.shape[:2]
        k = 1 + 2.4 * z * z
        M = np.float32([[k, 0, w / 2 * (1 - k)], [0, k, h * 0.5 * (1 - k)]])
        img = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    return img


_U = atom.get("U238")
_C = atom.get("C12")


def cekirdek_sahne(u, titrek=1.0, glow=0.0):
    S = Sahne()
    DZ.dna_ortam(S)
    R = (ry(u * 0.22) @ rx(0.35 + u * 0.05))[:3, :3]
    rng = np.random.default_rng(12)
    f = rng.uniform(3, 7, (_U.A, 3))
    P = _U.P * 0.92 + 0.10 * titrek * np.sin(u * f + np.arange(_U.A)[:, None])
    atom.draw(S, P, _U.isp, (0, 0, 0), 1.0, R, glow=glow)
    atom.dust(S, u, R=50, n=130)
    return S


def s2_cekirdek(v, u):
    cam = path(u, [(S2["bazi"] - 1, (4, 3, 34), (0, 0, 0), 40), (S2["her"] + 1, (-5, 4, 38), (1.5, 0, 0), 42)], far=600, aperture=0.04)
    g = 0.25 * max(0.0, math.sin(u * 2.2)) * win(u, S2["bazi"], S2["cevre"] + 1)
    S = cekirdek_sahne(u, 1.6, g)
    for t0 in (S2["fazla"] + 0.8, S2["fazla"] + 3.2, S2["cevre"] + 2.2):
        q = u - t0
        if 0 < q < 3.0:
            d = norm(np.array([1.0, 0.35 * math.sin(t0 * 3), 0.25]))
            DZ.alfa(S, d * (6.5 + q * 11), u, s=1.0, a=1 - fade(q, 2.2, 3.0))
    img = ciz(S, cam, u)
    etiket(img, "Kararsız çekirdek: fazla enerji", 960, 140, win(u, S2["bazi"] + 0.2, S2["cevre"]), 46)
    cardl(img, ["Radyoaktif bozunma"], 960, 140, win(u, S2["cevre"] + 0.4, S2["her"] + 0.3), 56, amber=True)
    return img


E_MAT = Mat(srgb((120, 180, 250)), 0.3, 0.0, emi=(0.35, 0.75, 1.5), cast=False)


def _yor(k, a):
    r = 5.2 if k < 2 else 10.5
    eg = 0.5 + k * 0.9
    return np.array([math.cos(a) * r, math.sin(a) * r * math.sin(eg), math.sin(a) * r * math.cos(eg)])


def s2_iyon(v, u):
    """karbon atomu: once zayif dalga titrestirir, sonra yuksek enerjili isin elektronu koparir."""
    cam = path(u, [(S2["her"] - 1, (0, 5, 40), (0, 0, 0), 42), (S2["cekir"] + 1, (6, 7, 37), (0, 0, 0), 42)], far=600, aperture=0.03)
    S = Sahne()
    DZ.dna_ortam(S)
    zay = win(u, S2["radyo"] - 0.2, S2["iyon"])
    kay = np.array([0.5 * zay * math.sin(u * 7), 0, 0])
    atom.draw(S, _C.P, _C.isp, tuple(kay), 0.7, ry(u * 0.4)[:3, :3])
    tk = S2["iyon"] + 2.2
    for k in range(6):
        hz, f0 = (1.7, k * math.pi) if k < 2 else (0.95, k * math.pi / 2)
        p = _yor(k, u * hz + f0) + kay
        if k == 5 and u > tk:
            p0 = _yor(k, tk * hz + f0)
            d = norm(p0 + np.array([6.0, 5.0, 0]))
            p = p0 + d * (u - tk) * 5.0
            for j in range(1, 10):
                S.particle(tuple(p - d * j * 0.7), 1.0 * (1 - j / 11), (0.4, 0.75, 1.0, 0.5 * (1 - j / 10)), add=True)
        S.add(SPH, TRS(tuple(p), s=0.55), E_MAT)
        S.particle(tuple(p), 1.9, (0.4, 0.7, 1.0, 0.45), add=True)
        for j in range(70):                # yorunge izi
            S.particle(tuple(_yor(k, j / 70 * 2 * math.pi) + kay), 0.13, (0.5, 0.7, 1.0, 0.30), add=True)
    if zay > 0:                            # radyo / isik / mikrodalga: uzun, yumusak dalga
        for i in range(150):
            x = -34 + 68 * i / 149
            S.particle((x, 2.6 * math.sin(x * 0.24 - u * 4.0) - 1.0, 5.0), 0.34, (1.0, 0.75, 0.35, 0.5 * zay), add=True)
    g = win(u, S2["iyon"] + 0.9, S2["iyon"] + 4.5, 0.5)
    if g > 0:
        L = 60 * clamp01((u - S2["iyon"] - 0.9) / 1.1)
        DZ.gama(S, (-36, -4.5, 3.0), (1, 0.16, -0.02), max(1.0, L), u, a=g, lam=2.2, amp=0.8, hiz=26, n=260, s=0.34)
    atom.dust(S, u, R=50, n=110)
    img = ciz(S, cam, u)
    etiket(img, "Radyo · ışık · mikrodalga: yalnızca titreştirir", 960, 140, win(u, S2["radyo"], S2["iyon"]), 42, maxw=1500)
    cardl(img, ["İyonlaştırıcı ışınım: elektron koparır"], 960, 140, win(u, S2["iyon"] + 0.2, S2["cekir"] + 0.3), 50, amber=True)
    return img


def s2_uclu(v, u):
    cam = path(u, [(S2["cekir"] - 1, (0, 3, 40), (5, 0, 0), 44), (S2["bir"] + 1, (-3, 4, 42), (7, 0, 0), 44)], far=600, aperture=0.03)
    S = cekirdek_sahne(u, 1.2)
    q = u - S2["cekir"]
    if q > 0.2:
        f = (q * 0.55) % 1.0
        d1, d2, d3 = norm(np.array([1.0, 0.42, 0.1])), norm(np.array([1.0, 0.0, 0.2])), norm(np.array([1.0, -0.42, 0.1]))
        DZ.alfa(S, d1 * (6.5 + 17 * f), u, s=1.0, a=1 - fade(f, 0.8, 1.0))
        DZ.beta(S, d2 * (6.5 + 26 * f), d2, s=0.55, a=1 - fade(f, 0.8, 1.0), adim=0.9)
        DZ.gama(S, d3 * 6.5, d3, 24, u, a=0.9, lam=2.2, amp=0.8, hiz=20, n=160, s=0.32)
    img = ciz(S, cam, u)
    etiket(img, "Üç yolcu: alfa · beta · gama", 960, 140, win(u, S2["cekir"], S2["bir"] + 0.3), 48)
    return img


XE = (-0.75, 0.35, 1.45)                   # engellerin x yerleri: kagit/deri, aluminyum, kursun
YY = 1.13
A_Y, B_Y, G_Y = (255, 170, 120), (150, 205, 255), (215, 180, 255)


def s2_engel(v, u):
    keys = [(S2["bir"] - 1, (-1.0, 1.72, 2.5), (-1.0, 1.1, 0), 40), (S2["iki"], (-0.75, 1.62, 2.25), (-0.75, 1.1, 0), 40),
            (S2["uc"], (0.1, 1.66, 2.5), (0.0, 1.1, 0), 42), (S2["ront"] + 1, (0.75, 1.75, 2.75), (0.55, 1.1, 0), 44)]
    cam = path(u, keys, far=60, aperture=0.05)
    S = lab_sahne(u, sh=((0, 1.0, 0), 2.4))
    f1, f2, f3 = win(u, S2["bir"] - 0.2, S2["iki"]), win(u, S2["iki"] - 0.2, S2["uc"]), fade(u, S2["uc"] - 0.2, S2["uc"] + 0.4)
    DZ.kaynak(S, TRS(tuple(K0 + (0, 0.04, 0))), u)
    for x, tur, hl in ((XE[0], "kagit", f1), (XE[1], "alu", f2), (XE[2], "kursun", f3)):
        DZ.engel(S, TRS((x, 0.905, 0)), tur, hl)
    xs = K0[0] + 0.08
    if f1 > 0:
        for k in range(3):                 # alfa: kagitta durur
            q = (u * 0.42 + k / 3) % 1.0
            y, z = YY + 0.05 * (k - 1), 0.06 * (k - 1)
            DZ.alfa(S, (xs + min(1.0, q * 1.25) * (XE[0] - 0.02 - xs), y, z), u + k, s=0.017, a=f1 * (1 - fade(q, 0.82, 0.98)))
            if q > 0.8:
                S.particle((XE[0] - 0.01, y, z), 0.09 * (1 + q), (*DZ.ALFA_C, 0.5 * f1 * (1 - q) * 5), add=True)
    if f2 > 0:
        for k in range(5):                 # beta: kagidi gecer, aluminyumda durur
            q = (u * 0.75 + k / 5) % 1.0
            y, z = YY + 0.035 * (k - 2), 0.05 * ((k * 2) % 5 - 2)
            DZ.beta(S, (xs + min(1.0, q * 1.15) * (XE[1] - 0.02 - xs), y, z), np.array([1.0, 0, 0]), s=0.011,
                    a=f2 * (1 - fade(q, 0.88, 1.0)), adim=0.022)
            if q > 0.86:
                S.particle((XE[1] - 0.015, y, z), 0.07, (*DZ.BETA_C, 0.8 * f2 * (1 - q) * 7), add=True)
    if f3 > 0:                             # gama: ikisini gecer, kursunda zayiflar
        for k in range(3):
            DZ.gama(S, (xs, YY + 0.07 * (k - 1), 0.07 * (k - 1)), (1, 0, 0), 4.0, u + k * 0.3, a=0.95 * f3, lam=0.17, amp=0.026, hiz=0.9,
                    n=430, sonum=(XE[2] - 0.08 - xs, 0.05), s=0.011)
    img = ciz(S, cam, u)
    etiket(img, "ALFA: 2 proton + 2 nötron", 960, 130, win(u, S2["bir"] + 0.2, S2["ajansa"]), 46, col=A_Y)
    etiket(img, "Deri durdurur", 960, 130, win(u, S2["ajansa"], S2["ama"]), 50, col=A_Y)
    etiket(img, "Bedenin içindeyse çok zararlı olabilir", 960, 130, win(u, S2["ama"], S2["iki"] + 0.2), 44, col=A_Y, maxw=1400)
    etiket(img, "BETA: küçük, hızlı, eksi yüklü", 960, 130, win(u, S2["iki"] + 0.2, S2["onu"]), 46, col=B_Y)
    etiket(img, "Giysi ya da ince alüminyum durdurur", 960, 130, win(u, S2["onu"], S2["uc"] + 0.2), 46, col=B_Y, maxw=1400)
    etiket(img, "GAMA: kütlesiz, saf enerji", 960, 130, win(u, S2["uc"] + 0.2, S2["dur"]), 46, col=G_Y)
    etiket(img, "Santimetrelerce kurşun ya da kalın beton", 960, 130, win(u, S2["dur"], S2["ront"] + 0.3), 46, col=G_Y, maxw=1500)
    for x, nm, aa in ((XE[0], "Deri / kâğıt", fade(u, S2["ajansa"] - 0.5, S2["ajansa"])), (XE[1], "Alüminyum", fade(u, S2["onu"], S2["onu"] + 0.5)),
                      (XE[2], "Kurşun", fade(u, S2["dur"], S2["dur"] + 0.5))):
        p = proj(cam, (x, 1.33, 0))
        if 120 < p[0] < 1800 and 240 < p[1] < 1000:
            etiket(img, nm, p[0], p[1] - 10, aa, 32, pad=12)
    return img


def s2_rontgen(v, u):
    cam = path(u, [(S2["ront"] - 1, (4.0, 2.0, 3.4), (0.0, 1.35, -1.0), 46), (S2["demek"] + 1, (3.3, 1.9, 3.1), (0.0, 1.35, -1.1), 46)], far=60,
               aperture=0.03)
    S = Sahne()
    DZ.hastane(S)
    DZ.rontgen(S, u, isin=win(u, S2["ront"] + 0.8, S2["demek"]))
    img = ciz(S, cam, u)
    etiket(img, "Röntgen: gamanın yakın akrabası", 960, 130, win(u, S2["ront"] + 0.2, S2["demek"] + 0.3), 46)
    return img


def s2_son(v, u):
    cam = path(u, [(S2["demek"] - 1, (2.9, 1.85, 3.0), (-0.2, 1.1, 0.1), 46), (D2 + 1, (2.2, 1.8, 3.3), (-0.1, 1.1, 0.1), 46)], far=60,
               aperture=0.04)
    S = lab_sahne(u)
    DZ.kaynak(S, TRS(tuple(K0 + (0.9, 0.04, 0))), u)
    for k in range(3):
        DZ.gama(S, K0 + (0.98, 0.04, 0), (1, 0.10 * (k - 1), 0.18), 1.6, u + k * 0.3, a=0.7, lam=0.17, amp=0.024, hiz=0.9, n=190, s=0.009)
    uzman(S, TRS((1.15, 0, 0.95), ry(-2.2)))
    DZ.dedektor(S, TRS((0.45, 0.905, 0.2), ry(0.2)), 0.45 + 0.05 * math.sin(u * 9))
    img = ciz(S, cam, u)
    cardl(img, ["Miktar · tür · içeride mi, dışarıda mı?"], 960, 140, fade(u, S2["isin"] - 0.4, S2["isin"] + 0.2), 50, amber=True)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_tas), (S2["bazi"] - 0.3, s2_cekirdek), (S2["her"] - 0.3, s2_iyon), (S2["cekir"] - 0.3, s2_uclu),
                     (S2["bir"] - 0.3, s2_engel), (S2["ront"] - 0.3, s2_rontgen), (S2["demek"] - 0.3, s2_son)], xf=1.0)


# ================================================================= SAHNE 3 · Dozu nasil olceriz?
D3 = DURS[2]
S3 = dict(nrc=at(2, "Nükleer Düzenleme"), bir=at(2, "Bir laboratuvar"), ilk=at(2, "İlk soru"), bunu=at(2, "Bunu bekerelle"),
          ikinci=at(2, "İkinci soru"), buna=at(2, "Buna doz"), once=at(2, "Önce dokunun"), sonra=at(2, "Sonra ışınımın"),
          sonuc=at(2, "Sonuç sivertle"), sv=at(2, "Bir sivert"), yuzden=at(2, "Bu yüzden"), msv=at(2, "Bir milisievert"),
          kum=at(2, "Kumsala dönelim"), parlak=at(2, "Güneşin parlaklığı"), ten=at(2, "Tenine ulaşan"), golge=at(2, "Parlak bir"),
          cevre=at(2, "Çevre Koruma"), sayi=at(2, "Bu sayı"))


def s3_dedektor(v, u):
    cam = path(u, [(-1, (0.9, 1.5, 1.7), (0.0, 1.0, 0.0), 36), (S3["bir"] + 1, (0.45, 1.32, 1.15), (-0.02, 1.0, 0.02), 36)], far=60,
               aperture=0.06)
    S = lab_sahne(u, sh=((0, 1.0, 0), 1.6))
    S.exposure = 0.8
    g = fade(u, S3["nrc"] + 2.0, S3["nrc"] + 4.0)
    DZ.dedektor(S, TRS((0.05, 0.905, 0.1), ry(0.12)), 0.06 + g * (0.55 + 0.07 * math.sin(u * 13) + 0.05 * math.sin(u * 7.1)))
    DZ.kaynak(S, TRS((-0.75, 1.015, 0.1)), u, parl=0.4 + 0.6 * g)
    img = ciz(S, cam, u)
    etiket(img, "Görünmez · kokusuz · sessiz", 960, 140, win(u, 0.4, S3["nrc"] + 0.3), 48)
    etiket(img, "Ancak dedektörle anlaşılır", 960, 140, win(u, S3["nrc"] + 1.0, S3["bir"] + 0.3), 48)
    return img


def s3_lab(v, u):
    keys = [(S3["bir"] - 1, (1.2, 2.0, 3.9), (0.0, 1.05, 0), 44), (S3["ikinci"], (0.2, 1.8, 3.4), (0.0, 1.1, 0), 44),
            (S3["sonuc"] + 1, (-0.4, 1.8, 3.7), (0.35, 1.15, 0), 44)]
    cam = path(u, keys, far=60, aperture=0.04)
    S = lab_sahne(u)
    P = np.array([-0.55, 0.976, 0.1])
    DZ.kaynak(S, TRS(tuple(P), rz(math.pi / 2)), u, ayak=False)
    a1 = fade(u, S3["ilk"], S3["ilk"] + 1.0)
    a2 = fade(u, S3["ikinci"], S3["ikinci"] + 1.0)
    rng = np.random.default_rng(8)
    for k in range(46):                    # her yone cikan isinim noktalari
        d = norm(rng.normal(0, 1, 3) * (1, 0.8, 0.8) + (0, 0.25, 0.1))
        f = (u * 0.6 + rng.uniform(0, 1)) % 1.0
        S.particle(tuple(P + (0, 0.07, 0) + d * f * 1.7), 0.017, (1.0, 0.72, 0.3, a1 * (0.75 - 0.45 * a2) * (1 - f)), add=True)
    uzman(S, TRS((1.5, 0, 0.74), ry(-1.95)))
    if a2 > 0:                             # bedene ulasan pay
        for k in range(9):
            tgt = np.array([1.46, 0.85 + 0.09 * k, 0.70])
            f = (u * 0.55 + k * 0.37) % 1.0
            p = P + (0, 0.07, 0) + (tgt - P) * f
            S.particle(tuple(p), 0.026, (1.0, 0.55, 0.25, 0.95 * a2 * math.sin(math.pi * min(1.0, f * 1.02))), add=True)
    img = ciz(S, cam, u)
    etiket(img, "1 · Kaynak ne kadar hareketli?", 960, 130, win(u, S3["ilk"], S3["bunu"]), 46)
    cardl(img, ["1 becquerel (Bq) = saniyede 1 bozunma"], 960, 140, win(u, S3["bunu"] + 0.4, S3["ikinci"] + 0.2), 50, amber=True)
    etiket(img, "2 · Bana ne kadar ulaştı?", 960, 130, win(u, S3["ikinci"] + 0.2, S3["buna"] + 0.2), 46)
    cardl(img, ["DOZ: bedene ulaşan"], 960, 140, win(u, S3["buna"], S3["once"] + 1.7), 56, amber=True)
    etiket(img, "Kilogram başına enerji", 960, 130, win(u, S3["once"] + 1.7, S3["sonra"]), 44)
    etiket(img, "+ ışınımın türü + organın duyarlılığı", 960, 130, win(u, S3["sonra"], S3["sonuc"] + 0.3), 44, maxw=1400)
    return img


def s3_birim(v, u):
    cam = path(u, [(S3["sonuc"] - 1, (-1.6, 1.7, 2.6), (0.0, 1.05, 0), 42), (S3["kum"] + 1, (-1.0, 1.6, 2.4), (0.1, 1.05, 0), 42)], far=60,
               aperture=0.05)
    S = lab_sahne(u)
    DZ.dedektor(S, TRS((0.1, 0.905, 0.15), ry(-0.3)), 0.4 + 0.05 * math.sin(u * 11))
    DZ.kaynak(S, TRS((-0.8, 1.015, 0.1)), u)
    img = dim(ciz(S, cam, u), fade(u, S3["sonuc"], S3["sonuc"] + 0.8) * 0.75)
    a = fade(u, S3["sonuc"] + 0.2, S3["sonuc"] + 0.8) * (1 - fade(u, S3["kum"] - 0.5, S3["kum"]))
    kutu(img, 430, 250, 1490, 800, a, op=0.72)
    rows = [("DOZ BİRİMLERİ", S3["sonuc"], CYAN, 40), ("sievert (Sv)  ·  rem", S3["sonuc"] + 0.8, WHITE, 52), ("1 Sv = 100 rem", S3["sv"], WHITE, 46),
            ("milisievert (mSv)  ·  milirem (mrem)", S3["yuzden"] + 1.6, WHITE, 46)]
    for i, (tx, t0, c, sz) in enumerate(rows):
        label(img, tx, 960, 320 + i * 100, a * fade(u, t0, t0 + 0.5), sz, c, F_B, 1000)
    cardl(img, ["1 mSv = 100 mrem"], 960, 718, a * fade(u, S3["msv"], S3["msv"] + 0.5), 60, amber=True)
    return img


def s3_kum(v, u):
    cam = path(u, [(S3["kum"] - 1, (4.0, 1.5, 4.4), (0.0, 1.05, -0.5), 42), (D3 + 1, (2.6, 1.45, 4.6), (-0.1, 1.1, -0.5), 42)], far=12000,
               aperture=0.03)
    img = ciz(kumsal_sahne(u, golgede=True), cam, u)
    etiket(img, "Güneşin parlaklığı = aktivite (Bq)", 960, 130, win(u, S3["parlak"], S3["ten"] + 0.1), 46, maxw=1400)
    etiket(img, "Tene ulaşan ışık = doz (mSv)", 960, 130, win(u, S3["ten"] + 0.1, S3["golge"] + 0.2), 46, maxw=1400)
    etiket(img, "Gölgede: az doz", 960, 130, win(u, S3["golge"] + 1.2, S3["cevre"] + 0.2), 48)
    cardl(img, ["Doz bir tahmindir: kişinin geleceğini söylemez"], 960, 140, fade(u, S3["sayi"] - 0.2, S3["sayi"] + 0.4), 46, amber=True)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_dedektor), (S3["bir"] - 0.3, s3_lab), (S3["sonuc"] - 0.3, s3_birim), (S3["kum"] - 0.3, s3_kum)], xf=1.0)


# ================================================================= SAHNE 4 · Bir yilin dozu
D4 = DURS[3]
S4 = dict(nrc=at(3, "Nükleer Düzenleme"), bunun=at(3, "Bunun yarısı"), en=at(3, "En büyük"), dogal=at(3, "Doğal dozun"), uzay=at(3, "Uzaydan da"),
          atm=at(3, "Atmosfer bizi"), cevre=at(3, "Çevre Koruma"), yedik=at(3, "Yediklerimiz de"), muz=at(3, "Muzda, patateste"), yiy=at(3, "Yiyecek ve"),
          oteki=at(3, "Öteki yarı"), gogus=at(3, "Bir göğüs"), tum=at(3, "Tüm vücut"), arada=at(3, "Arada yüz"), peki=at(3, "Peki nükleer"),
          kurula=at(3, "Kurula göre"), yan=at(3, "Yan yana"), orta=at(3, "Ortalama bir"))
MAVI_C, TUR_C = (120, 200, 240), (240, 170, 70)


def iki_cubuk(img, a, ad1, v1, o1, ad2, v2, o2, a2=1.0, c2=TUR_C):
    if a <= 0.003:
        return
    kutu(img, 330, 70, 1710, 270, a, op=0.76)
    yazi_sol(img, ad1, 370, 122, a, 34)
    yatay(img, 850, 102, 560, 40, o1, a, MAVI_C)
    yazi_sol(img, v1, 1440, 122, a, 34, maxw=260)
    yazi_sol(img, ad2, 370, 212, a * a2, 34)
    yatay(img, 850, 192, 560, 40, o2, a * a2, c2)
    yazi_sol(img, v2, 1440, 212, a * a2, 34, maxw=260)


def s4_ev(v, u):
    cam = path(u, [(-1, (9.0, 4.2, 24.0), (0, 1.2, 0), 42), (S4["bunun"], (5.0, 2.6, 21.0), (0, 0.4, 0), 42),
                   (S4["uzay"] + 1, (3.0, -0.6, 17.0), (0, -1.5, 0), 44)], far=400, aperture=0.03)
    img = ciz(ev_sahne(u, gaz=0.35 + 0.65 * fade(u, S4["en"], S4["en"] + 2)), cam, u)
    cardl(img, ["ABD ortalaması: yılda 620 mrem = 6,2 mSv"], 960, 130, win(u, S4["nrc"] + 2.0, S4["bunun"] + 0.2), 50, amber=True)
    a = win(u, S4["bunun"] + 0.2, S4["uzay"] + 0.3)
    if a > 0:
        kutu(img, 360, 70, 1560, 250, a, op=0.74)
        yatay(img, 400, 100, 556, 84, 1.0, a, (40, 120, 70))
        yatay(img, 964, 100, 556, 84, 1.0, a, (176, 104, 20))
        label(img, "Doğal 310 mrem", 680, 142, a, 34, WHITE, F_B, 500)
        label(img, "İnsan yapımı 310 mrem", 1240, 142, a, 34, WHITE, F_B, 540)
        label(img, "Doğal payın ≈ 2/3'ü: radon ve toron", 960, 220, a * fade(u, S4["dogal"], S4["dogal"] + 0.4), 34, WHITE, F_SB, 1100)
    return img


def s4_ucak(v, u):
    P = np.array([230.0 * u, 11000.0, 0.0])
    c0 = path(u, [(S4["uzay"] - 1, (30, 11, 62), (2, 0, 0), 40), (S4["yedik"] + 1, (46, 7, 52), (4, 1, 0), 40)])
    cam = Cam(c0.eye + P, c0.tgt + P, fov=40, near=0.5, far=200000)
    S = Sahne()
    BL.bulut_denizi(S, irtifa=11000, taban=6500, tepe=8300, kaplama=0.6, t=u, adim=96)
    S.shadow_box = (tuple(P), 40)
    UC.ucak(S, TRS(tuple(P)), t=u)
    rng = np.random.default_rng(14)
    d = norm(np.array([-0.25, -1.0, 0.1]))
    for k in range(34):                    # yukaridan gelen kozmik izler
        x, z = rng.uniform(-50, 50), rng.uniform(-40, 25)
        f = (u * 0.7 + rng.uniform(0, 1)) % 1.0
        p = P + np.array([x, 34 - 70 * f, z])
        for j in range(8):
            S.particle(tuple(p - d * j * 1.1), 0.30 * (1 - j / 9), (0.55, 0.75, 1.0, 0.7 * (1 - j / 8) * math.sin(math.pi * f)), add=True)
    img = ciz(S, cam, u)
    etiket(img, "Yükseldikçe atmosfer kalkanı incelir", 960, 130, win(u, S4["atm"] + 1.0, S4["cevre"] + 0.3), 44, maxw=1400)
    cardl(img, ["Kıtayı geçen bir uçuş: 2-5 mrem"], 960, 140, win(u, S4["cevre"] + 2.6, S4["yedik"] + 0.3), 52, amber=True)
    return img


def s4_meyve(v, u):
    cam = path(u, [(S4["yedik"] - 1, (0.55, 1.42, 1.25), (0.0, 0.97, 0.05), 36), (S4["oteki"] + 1, (-0.25, 1.36, 1.05), (0.0, 0.97, 0.05), 36)],
               far=40, aperture=0.05)
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.05, 0.04, 0.035)
    S.sun_dir, S.sun_col = norm((-0.6, 0.6, 0.6)), (1.5, 1.2, 0.9)
    S.amb, S.env, S.exposure = 0.8, 0.5, 1.05
    S.shadow_box = ((0, 1.0, 0), 1.2)
    S.bloom, S.bloom_th = 0.35, 1.6
    MKT.mutfak(S)
    M = TRS((0, 0.9, 0.08))
    DZ.meyveler(S, M)
    DZ.potasyum(S, M, u, a=fade(u, S4["muz"] + 1.5, S4["muz"] + 2.5))
    S.light((0.7, 1.9, 0.9), 3.0, (1.0, 0.88, 0.7), 1.3)
    img = ciz(S, cam, u)
    etiket(img, "Doğal potasyum-40", 960, 130, win(u, S4["muz"] + 1.6, S4["yiy"] + 0.1), 48)
    cardl(img, ["Yiyecek ve su: yılda ≈ 30 mrem"], 960, 140, win(u, S4["yiy"] + 0.3, S4["oteki"] + 0.3), 52, amber=True)
    return img


def s4_tomo(v, u):
    cam = path(u, [(S4["oteki"] - 1, (4.6, 2.3, 4.6), (0.5, 1.0, 0), 44), (S4["peki"] + 1, (2.7, 1.9, 4.2), (0.3, 1.0, 0), 44)], far=60,
               aperture=0.04)
    S = Sahne()
    DZ.hastane(S)
    DZ.tomografi(S, u, masa_x=-1.1 * sm((u - S4["gogus"]) / 7.0), isik=0.6 + 0.4 * math.sin(u * 2.5))
    DZ.insan(S, TRS((-1.6, 0, -1.6), ry(0.9)), ust=srgb((70, 130, 140)), alt=srgb((60, 110, 120)), onluk=True)
    img = ciz(S, cam, u)
    etiket(img, "İnsan yapımı payın %96'sı tıptan", 960, 130, win(u, S4["oteki"] + 1.2, S4["gogus"]), 46, maxw=1400)
    iki_cubuk(img, win(u, S4["gogus"], S4["peki"] + 0.2), "Göğüs röntgeni", "≈ 10 mrem", 0.01, "Tüm vücut tomografisi", "1.000 mrem",
              sm((u - S4["tum"]) / 1.4), fade(u, S4["tum"], S4["tum"] + 0.4))
    cardl(img, ["100 kat fark"], 960, 350, win(u, S4["arada"], S4["peki"] + 0.2), 46, amber=True)
    return img


def s4_santral(v, u):
    cam = path(u, [(S4["peki"] - 1, (-280, 24, 120), (-20, 34, -60), 44), (D4 + 1, (-200, 24, 170), (0, 30, -20), 42)], far=9000, aperture=0.1)
    img = ciz(saha_gun(u, cam, 0.15), cam, u)
    cardl(img, ["80 km çevresinde: yılda ≈ 0,01 mrem"], 960, 140, win(u, S4["kurula"] + 4.6, S4["yan"] + 0.2), 52, amber=True)
    iki_cubuk(img, fade(u, S4["yan"] + 0.2, S4["yan"] + 0.8), "Göğüs röntgeni", "≈ 10 mrem", 1.0, "Santral komşusu / yıl", "≈ 0,01 mrem", 0.001)
    cardl(img, ["≈ 1.000 kat"], 960, 350, fade(u, S4["orta"] + 4.5, S4["orta"] + 5.0), 46, amber=True)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_ev), (S4["uzay"] - 0.3, s4_ucak), (S4["yedik"] - 0.3, s4_meyve), (S4["oteki"] - 0.3, s4_tomo),
                     (S4["peki"] - 0.3, s4_santral)], xf=1.0)


# ================================================================= SAHNE 5 · Tehlike nerede baslar?
D5 = DURS[4]
S5 = dict(gen=at(4, "Genetik şifremizi"), nrc=at(4, "Nükleer Düzenleme"), onar=at(4, "Hücre kendini"), olur=at(4, "Ya da ölür"), yanlis=at(4, "Ya da kendini"),
          cevre=at(4, "Çevre Koruma"), ama=at(4, "Ama yanlış"), simdi=at(4, "Şimdi merdiveni"), alt=at(4, "Alt basamaklarda"), bu1=at(4, "Bu, yüz"),
          risk=at(4, "Bu, risk"), doz=at(4, "Doz arttıkça"), elli=at(4, "Elli bin"), cok=at(4, "Çok yüksek"), buna=at(4, "Buna akut"),
          duzey=at(4, "Bu düzey"), cern=at(4, "Bu, bin"), kurula=at(4, "Kurula göre santral"), bunlar=at(4, "Bunlardan yirmi"), sure=at(4, "Süre de"),
          ayni=at(4, "Aynı doz"), uzun=at(4, "Kurula göre uzun"), birog=at(4, "Bir öğleden"))


def dna_sahne(u, kopuk, vurgu, isin=0.0, t0=0.0):
    S = Sahne()
    DZ.dna_ortam(S)
    DZ.dna(S, u, kopuk=kopuk, vurgu=vurgu)
    if isin > 0:
        a = 2 * math.pi * 23 / 10.5 + u * 0.18
        h = np.array([math.cos(a) * 2.1, 0.0, math.sin(a) * 2.1])
        d = norm(np.array([1.0, -0.42, -0.35]))
        DZ.gama(S, h - d * 17, d, max(0.5, 34 * clamp01((u - t0) / 0.8)), u, a=isin, lam=1.1, amp=0.36, hiz=13, n=620, s=0.14)
        if u > t0 + 0.4:
            S.particle(tuple(h), 2.6, (1.0, 0.75, 0.4, 0.5 * isin), add=True)
    atom.dust(S, u, R=26, n=130, a=0.22)
    return S


def s5_dna(v, u):
    cam = path(u, [(-1, (2.0, 4.0, 22.0), (0, 1.0, 0), 42), (S5["nrc"], (4.5, 2.0, 15.5), (0, 0.2, 0), 40), (S5["simdi"] + 1, (-6.5, 1.2, 15.0), (0, 0.0, 0), 42)],
               far=400, aperture=0.03)
    tk = S5["gen"] + 1.8
    y = fade(u, S5["yanlis"] + 0.2, S5["yanlis"] + 1.0)
    kop = max(sm((u - tk - 0.3) / 1.2) * (1 - sm((u - S5["onar"] - 0.3) / 1.6)), 0.22 * y)
    vur = max(win(u, tk, S5["onar"] + 2.0), 0.8 * y)
    img = ciz(dna_sahne(u, kop, vur, win(u, tk - 0.4, tk + 2.2, 0.4), tk - 0.4), cam, u)
    etiket(img, "Işınım sarmaldan parça koparabilir", 960, 130, win(u, S5["gen"] + 0.4, S5["nrc"] + 0.2), 46, maxw=1400)
    ts = [S5["onar"], S5["olur"], S5["yanlis"], S5["simdi"] + 5]
    liste(img, ["1 · Onarır, iz kalmaz", "2 · Ölür, yenisi gelir", "3 · Yanlış onarır"], 1460, 260, 80, ts, u, 42, 640,
          kutu_a=win(u, S5["nrc"] + 1.6, S5["cevre"] + 0.6))
    etiket(img, "Hücreler onarımda son derece usta", 960, 130, win(u, S5["cevre"] + 0.8, S5["ama"] + 0.1), 44, maxw=1400)
    etiket(img, "Yanlış onarım yıllar sonra kansere dönüşebilir", 960, 130, win(u, S5["ama"] + 0.1, S5["simdi"] + 0.2), 44, maxw=1500)
    return img


BASAMAK = [(10, "10"), (100, "100"), (620, "620"), (1000, "1.000"), (10000, "10.000"), (50000, "50.000"), (80000, "80.000+")]
BAS_R = [(86, 150, 120), (96, 160, 118), (120, 166, 108), (150, 168, 96), (196, 164, 80), (206, 112, 60), (186, 62, 48)]


def bas_y(i):
    return (math.log10(BASAMAK[i][0]) - 0.4) * 0.92


def s5_merdiven(v, u):
    """3B basamaklar (log olcek): her basamak bir doz duzeyi."""
    ts = [S5["simdi"] + 0.2, S5["simdi"] + 0.7, S5["simdi"] + 1.2, S5["simdi"] + 1.7, S5["alt"] + 0.6, S5["elli"], S5["cern"] - 2.0]
    S = Sahne()
    DZ.lab_ortam(S, ((0, 1.5, 0), 8.5))
    S.bg = (0.010, 0.016, 0.028)
    S.add(BOX, TRS((0, -0.05, 0), s=(60, 0.1, 40)), Mat(srgb((44, 50, 58)), 1.0, 0.0, pat="beton", scale=0.4))
    cam = path(u, [(S5["simdi"] - 1, (-5.4, 3.0, 9.6), (-2.4, 1.75, 0), 44), (S5["risk"], (-1.6, 3.4, 11.6), (-0.4, 2.05, 0), 44),
                   (S5["elli"] + 1.5, (1.6, 4.2, 11.4), (1.5, 2.75, 0), 44), (S5["cern"] + 1, (3.4, 4.6, 11.0), (2.4, 2.9, 0), 44)], far=200, aperture=0.03)
    akt = 4 if u < S5["elli"] else 5
    for i in range(7):
        hh = max(0.06, bas_y(i) * (0.15 + 0.85 * sm((u - ts[i] + 0.4) / 0.9)))
        e = 0.22 if i == akt and u > S5["alt"] else 0.03
        c = srgb(BAS_R[i])
        S.add(BOX, TRS((-5.1 + i * 1.7, hh / 2, 0), s=(1.6, hh, 2.0)),
              Mat(c, 0.9, 0.0, pat="beton", scale=0.5, emi=tuple(e * x for x in c)))
    # tirmanan kisi: bulundugu basamak
    k = float(np.interp(u, [S5["simdi"], S5["alt"] + 1.0, S5["risk"], S5["elli"] - 0.5], [0, 2.0, 3.5, 4.0]))
    i0 = int(min(5, math.floor(k)))
    f = k - i0
    yy = bas_y(i0) + (bas_y(i0 + 1) - bas_y(i0)) * sm(clamp01((f - 0.35) / 0.3))
    DZ.insan(S, TRS((-5.1 + k * 1.7, yy, 0.1), ry(math.pi / 2)), ust=srgb((206, 204, 198)), alt=srgb((60, 84, 112)), yuru=k * 9.0 if 0 < k < 4 else 0.0)
    S.light((-3, 6, 6), 16.0, (1.0, 0.98, 0.94), 1.5)
    S.light((4, 7, 6), 16.0, (1.0, 0.96, 0.9), 1.5)
    img = ciz(S, cam, u)
    for i, (val, vs) in enumerate(BASAMAK):
        p = proj(cam, (-5.1 + i * 1.7, bas_y(i) * 0.5 + 0.12, 1.02))
        if 90 < p[0] < 1830 and 0 < p[1] < 1080:
            etiket(img, vs, p[0], p[1], fade(u, ts[i], ts[i] + 0.5), 30, pad=9)
    hl = [(S5["alt"] + 0.4, S5["bu1"], "10.000 mrem altında: kanserle kesin bağ gösteren veri yok"), (S5["bu1"], S5["risk"] + 0.1, "10.000 mrem = 100 mSv"),
          (S5["risk"] + 0.1, S5["doz"] + 0.1, "Ama risk sıfır sayılmaz: her doz küçük bir risk taşıyabilir"), (S5["doz"] + 0.1, S5["elli"], "Doz arttıkça risk artar"),
          (S5["elli"], S5["cok"], "50.000 mrem üstünde: hücreler ölmeye başlar"), (S5["cok"], S5["buna"], "Kısa sürede çok yüksek doz: saatler içinde bulantı, kusma"),
          (S5["buna"], S5["duzey"], "Akut radyasyon sendromu"), (S5["duzey"], S5["cern"] + 0.3, "Kısa sürede 18.000 göğüs röntgeni gibi")]
    for a0, a1, tx in hl:
        etiket(img, tx, 960, 120, win(u, a0, a1 + 0.1, 0.5), 42, maxw=1600)
    etiket(img, "Doz (milirem)", 960, 1000, win(u, S5["simdi"] + 1.0, S5["cern"] + 0.2), 30, maxw=1200)
    return img


def s5_cernobil(v, u):
    cam = path(u, [(S5["cern"] - 1, (-560, 200, 700), (10, 60, -20), 46), (S5["sure"] + 1, (-420, 170, 620), (40, 60, -10), 46)], far=9000, near=1.0)
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((-0.7, 0.2, 0.35))
    S.sun_col = (1.25, 0.95, 0.75)
    S.sky_zen, S.sky_hor = (0.07, 0.10, 0.19), (0.30, 0.27, 0.28)
    S.clouds, S.sun_disk, S.amb, S.exposure = 0.6, 0.0, 0.95, 1.25
    S.bloom, S.bloom_th = 0.2, 2.5
    S.fog, S.fog_col = (0.0006, 0.01, 0.0, 0.6), (0.28, 0.26, 0.28)
    CN.santral_sahne(S, u, cam.eye, duman=0.6)
    img = ciz(S, cam, u)
    etiket(img, "Çernobil · 1986", 960, 130, win(u, S5["cern"] + 0.4, S5["kurula"] + 0.3), 50)
    cardl(img, ["134 kişi: akut radyasyon hastası", "80.000 - 1.600.000 mrem"], 960, 170, win(u, S5["kurula"] + 3.0, S5["bunlar"] + 0.2), 46, amber=True)
    cardl(img, ["28'i ilk üç ayda yaşamını yitirdi"], 960, 140, win(u, S5["bunlar"] + 0.2, S5["sure"] + 0.3), 50)
    return img


def s5_aksam(v, u):
    cam = path(u, [(S5["sure"] - 1, (4.8, 1.5, 7.0), (-0.6, 1.1, -3.0), 44), (D5 + 1, (3.2, 1.5, 6.4), (-0.8, 1.2, -3.0), 44)], far=12000, aperture=0.03)
    img = ciz(kumsal_sahne(u, aksam=0.9, golgede=True), cam, u)
    etiket(img, "Süre de önemli: yayılan dozda beden onarır", 960, 130, win(u, S5["ayni"], S5["uzun"] + 0.2), 44, maxw=1500)
    etiket(img, "Uzun süreye yayılmış düşük doz: hemen sorun yok", 960, 130, win(u, S5["uzun"] + 0.2, S5["birog"] + 0.2), 44, maxw=1500)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_dna), (S5["simdi"] - 0.3, s5_merdiven), (S5["cern"] - 0.3, s5_cernobil), (S5["sure"] - 0.3, s5_aksam)], xf=1.0)


# ================================================================= SAHNE 6 · Uc kalkan
D6 = DURS[5]
S6 = dict(gun=at(5, "Güneşte az"), nrc=at(5, "Nükleer Düzenleme"), bir=at(5, "Birincisi süre"), kay=at(5, "Kaynağın yanında"), iki=at(5, "İkincisi uzaklık"),
          kamp=at(5, "Bir kamp"), uc=at(5, "Üçüncüsü engel"), dis=at(5, "Diş röntgeninde"), san=at(5, "Bir nükleer"), reak=at(5, "Reaktörün çevresinde"),
          kalan=at(5, "Kalanı, santralin"), ustune=at(5, "Üstüne bir"), kurul=at(5, "Kurul, santrallerin"), cal=at(5, "Radyasyonla çalışan"),
          olcer=at(5, "Çalışanların dozu"), ve=at(5, "Ve bir"), doz=at(5, "Doz, makul"), bua=at(5, "Bu arada"))


def doz_cubugu(img, a, ad, oran):
    if a <= 0.003:
        return
    kutu(img, 560, 190, 1360, 275, a, op=0.7)
    yazi_sol(img, ad, 590, 232, a, 34)
    yatay(img, 830, 214, 500, 36, oran, a, (240, 150, 70))


def s6_kum(v, u):
    cam = path(u, [(-1, (-4.6, 1.6, 5.4), (0.2, 1.0, -0.8), 44), (S6["bir"] + 1, (-3.0, 1.5, 5.2), (0.1, 1.1, -0.8), 44)], far=12000, aperture=0.03)
    img = ciz(kumsal_sahne(u, golgede=True), cam, u)
    ts = [S6["gun"], S6["gun"] + 1.6, S6["gun"] + 3.0, S6["bir"] + 9]
    liste(img, ["Az kal", "Gölgeye çekil", "Üstüne bir şey giy"], 1500, 260, 78, ts, u, 44, 560, kutu_a=win(u, S6["gun"] - 0.3, S6["nrc"] + 1.0))
    cardl(img, ["SÜRE · UZAKLIK · ENGEL"], 960, 140, win(u, S6["nrc"] + 4.6, S6["bir"] + 0.3), 60, amber=True)
    return img


def s6_sure(v, u):
    cam = path(u, [(S6["bir"] - 1, (2.4, 1.9, 3.7), (0.1, 1.05, 0), 44), (S6["iki"] + 1, (1.5, 1.8, 3.5), (0.1, 1.05, 0), 44)], far=60, aperture=0.04)
    S = lab_sahne(u)
    q = clamp01((u - S6["kay"]) / max(0.5, S6["iki"] - S6["kay"] - 0.6))
    P = np.array([-0.6, 0.976, 0.1])
    DZ.kaynak(S, TRS(tuple(P), rz(math.pi / 2)), u, ayak=False)
    rng = np.random.default_rng(8)
    for k in range(40):
        d = norm(rng.normal(0, 1, 3) + (0.3, 0.2, 0.1))
        f = (u * 0.6 + rng.uniform(0, 1)) % 1.0
        S.particle(tuple(P + (0, 0.07, 0) + d * f * 1.7), 0.017, (1.0, 0.7, 0.3, 0.75 * (1 - f)), add=True)
    uzman(S, TRS((0.55 + 2.4 * sm((q - 0.55) / 0.45), 0, 0.95), ry(-2.0 if q < 0.5 else 1.5)), yuru=u * 6 if 0.55 < q < 0.99 else 0.0)
    img = ciz(S, cam, u)
    etiket(img, "1 · Süre: kısa kal", 960, 120, win(u, S6["bir"] + 0.2, S6["iki"] + 0.3), 48)
    doz_cubugu(img, win(u, S6["kay"], S6["iki"] + 0.2), "Alınan doz", 0.42 * min(1.0, q / 0.6))
    return img


def s6_ates(v, u):
    """gece kumsalinda kamp atesi: kisi uzaklastikca dusen isik/doz."""
    S = Sahne()
    gece(S)
    S.exposure = 1.25
    S.sun_col = (0.16, 0.2, 0.32)
    S.shadow_box = ((1.5, 0, 0), 6)
    S.ssao = 0.0
    DZ.kumsal(S, u, kisi=False, semsiyeler=False)
    DZ.ates(S, TRS((-1.6, 0.02, 0)), u)
    q = sm((u - S6["kamp"] - 0.5) / max(1.0, S6["uc"] - S6["kamp"] - 1.2))
    x = -0.2 + 4.2 * q
    DZ.insan(S, TRS((x, 0.0, 0.25), ry(math.pi / 2)), ust=srgb((170, 120, 90)), alt=srgb((60, 70, 90)), yuru=u * 4 if 0.02 < q < 0.98 else 0.0)
    cam = path(u, [(S6["iki"] - 1, (0.6, 1.5, 6.4), (0.0, 0.8, 0), 42), (S6["uc"] + 1, (1.8, 1.7, 7.6), (1.0, 0.85, 0), 42)], far=12000, aperture=0.03)
    img = ciz(S, cam, u)
    etiket(img, "2 · Uzaklık: uzaklaştıkça doz hızla düşer", 960, 120, win(u, S6["iki"] + 0.2, S6["uc"] + 0.3), 46, maxw=1500)
    doz_cubugu(img, win(u, S6["kamp"], S6["uc"] + 0.2), "Doz hızı", (1.4 / (x + 1.6)) ** 2)
    return img


def s6_engel(v, u):
    cam = path(u, [(S6["uc"] - 1, (1.9, 1.9, 3.8), (0.2, 1.05, 0), 44), (S6["san"] + 1, (0.9, 1.75, 3.5), (0.3, 1.05, 0), 44)], far=60, aperture=0.04)
    S = lab_sahne(u)
    q = sm((u - S6["uc"] - 0.4) / 1.4)
    xs, xb = K0[0] + 0.5, 0.25
    DZ.kaynak(S, TRS((xs - 0.08, YY, 0)), u)
    S.add(BOX, TRS((xb, 1.175 + 1.2 * (1 - q), 0), s=(0.34, 0.54, 0.62)), DZ.BETON)
    for k in range(3):
        DZ.gama(S, (xs, YY + 0.07 * (k - 1), 0.07 * (k - 1)), (1, 0, 0), 3.2, u + k * 0.3, a=0.95, lam=0.17, amp=0.026, hiz=0.9, n=360,
                sonum=(xb - 0.17 - xs, 0.10) if q > 0.5 else None, s=0.011)
    uzman(S, TRS((1.6, 0, 0.74), ry(-1.85)))
    img = ciz(S, cam, u)
    etiket(img, "3 · Engel: kurşun · beton · su", 960, 120, win(u, S6["uc"] + 0.2, S6["dis"] + 0.1), 48)
    etiket(img, "Diş röntgenindeki kurşun önlük gibi", 960, 120, win(u, S6["dis"] + 0.1, S6["san"] + 0.3), 44, maxw=1400)
    return img


def s6_reaktor(v, u):
    cam = path(u, [(S6["san"] - 1, (30.0, 30.0, 34.0), (-2.0, 8.0, 0), 42), (S6["kalan"] + 1, (20.0, 22.0, 36.0), (-1.0, 7.5, 0), 42)], far=400, aperture=0.04)
    S = devre_sahne(u, hl=None, akis=0.8, kap_cut=0.0)
    a = fade(u, S6["reak"], S6["reak"] + 1.5)
    if a > 0:                              # cekirdekten yayilan isinim celik ve betonda tukenir
        rng = np.random.default_rng(15)
        for k in range(150):
            th = rng.uniform(0, 2 * math.pi)
            d = norm(np.array([math.cos(th), rng.uniform(-0.25, 0.5), math.sin(th)]))
            f = (u * 0.35 + rng.uniform(0, 1)) % 1.0
            S.particle(tuple(np.array([0, 5.0, 0]) + d * (2.6 + f * 8.5)), 0.55 * (1 - 0.5 * f), (*DZ.GAMA_C, 0.95 * a * (1 - f) ** 1.3), add=True)
    img = ciz(S, cam, u)
    etiket(img, "Santral bu üç ilkeyle kurulur", 960, 130, win(u, S6["san"] + 0.3, S6["reak"] + 0.2), 46)
    cardl(img, ["Çelik + kalın beton", "doğrudan ışınımın çoğunu durdurur"], 960, 165, win(u, S6["reak"] + 0.6, S6["kalan"] + 0.3), 46, amber=True)
    return img


def s6_saha(v, u):
    cam = path(u, [(S6["kalan"] - 1, (-260, 90, 260), (0, 20, -40), 40), (S6["olcer"] + 1, (-200, 120, 280), (10, 30, -60), 40)], far=9000, aperture=0.08)
    img = ciz(saha_gun(u, cam, 0.0), cam, u)
    etiket(img, "Kalanı denetimli boş alanda dağılır", 960, 130, win(u, S6["kalan"] + 0.2, S6["ustune"] + 0.2), 46, maxw=1400)
    cardl(img, ["Halk sınırı: yılda 100 mrem (1 mSv)", "doğal dozun üstüne"], 960, 170, win(u, S6["kurul"] + 0.6, S6["cal"] + 0.2), 48, amber=True)
    cardl(img, ["Çalışan sınırı: yılda 5.000 mrem (50 mSv)"], 960, 140, win(u, S6["cal"] + 0.6, S6["olcer"] + 0.3), 50, amber=True)
    return img


def s6_olcer(v, u):
    # yaka doz olceri tezgahta, dedektorun yaninda; arkada gorevli (sirti donuk)
    cam = path(u, [(S6["olcer"] - 1, (0.42, 1.26, 1.02), (-0.16, 0.985, 0.10), 35), (S6["bua"] + 1, (0.16, 1.20, 0.94), (-0.20, 0.985, 0.12), 34)], far=60, aperture=0.02)
    S = lab_sahne(u)
    uzman(S, TRS((-1.75, 0, 0.62), ry(2.5)))
    M = TRS((0.0, 0.905, 0.26), ry(0.28))
    S.add(BOX, M @ TRS((0, 0.006, 0.0), s=(0.085, 0.012, 0.055)), DZ.KOYU)                                            # ayaklik
    S.add(BOX, M @ TRS((0, 0.058, 0.0), rx(-0.16), (0.060, 0.092, 0.014)), Mat(srgb((214, 150, 40)), 0.7))            # yaka doz olceri
    S.add(BOX, M @ TRS((0, 0.072, 0.0065), rx(-0.16), (0.040, 0.030, 0.004)), Mat(srgb((40, 60, 70)), 0.6, emi=(0.10, 0.45, 0.35)))
    S.add(BOX, M @ TRS((0, 0.112, -0.008), rx(-0.16), (0.018, 0.034, 0.012)), DZ.KOYU)
    DZ.dedektor(S, TRS((-0.52, 0.905, 0.10), ry(0.3)), 0.2 + 0.03 * math.sin(u * 9))
    S.light((0.9, 1.9, 2.2), 3.0, (1.0, 0.98, 0.95), 0.8)
    img = ciz(S, cam, u)
    etiket(img, "Doz ölçer: çalışanın dozunu izler", 960, 120, win(u, S6["olcer"] + 0.3, S6["ve"] + 0.2), 46, maxw=1400)
    a = win(u, S6["olcer"] + 0.8, S6["ve"] + 0.2)
    if a > 0:
        p = proj(cam, (M @ np.array([0.0, 0.062, 0.01, 1.0]))[:3])
        o = img.copy()
        cv2.circle(o, (int(p[0] * OL), int(p[1] * OL)), int(150 * OL), AMBER, int(4 * OL), cv2.LINE_AA)
        cv2.addWeighted(o, a, img, 1 - a, 0, img)
    cardl(img, ["Doz, mümkün olan en düşük düzeyde tutulur"], 960, 140, win(u, S6["doz"] - 0.2, S6["bua"] + 0.3), 48, amber=True)
    return img


def s6_son(v, u):
    cam = path(u, [(S6["bua"] - 1, (4.8, 1.5, 7.0), (-0.6, 1.1, -3.0), 44), (D6 + 1, (3.6, 1.6, 6.6), (-0.7, 1.2, -3.0), 44)], far=12000, aperture=0.03)
    img = ciz(kumsal_sahne(u, aksam=0.9, golgede=True), cam, u)
    cardl(img, ["Işınım almak seni radyoaktif yapmaz"], 960, 140, fade(u, S6["bua"] + 0.5, S6["bua"] + 1.1), 52, amber=True)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_kum), (S6["bir"] - 0.3, s6_sure), (S6["iki"] - 0.3, s6_ates), (S6["uc"] - 0.3, s6_engel), (S6["san"] - 0.3, s6_reaktor),
                     (S6["kalan"] - 0.3, s6_saha), (S6["olcer"] - 0.3, s6_olcer), (S6["bua"] - 0.3, s6_son)], xf=1.0)


# ================================================================= SAHNE 7 · Ozet
D7 = DURS[6]
S7 = dict(rad=at(6, "Radyasyon enerjidir"), alfa=at(6, "Alfayı deri"), kay=at(6, "Kaynağın hareketini"), orta=at(6, "Ortalama yıllık"),
          teh=at(6, "Tehlikeyi kelimenin"), kor=at(6, "Korunmanın yolu"), soru=at(6, "Sorumuza dönelim"), doz=at(6, "Doz yükseldiğinde"),
          dusuk=at(6, "Düşük dozda"), kum=at(6, "Kumsaldaki güneş"), peki=at(6, "Peki bir"), sonraki=at(6, "Bir sonraki"), sence=at(6, "Sence günlük"))
ITEMS = ["Radyasyon: enerji, her zaman çevremizde", "Alfa: deri · Beta: ince metal · Gama: kurşun", "Kaynak: becquerel · Beden: sievert",
         "Yılda ≈ 620 mrem · yarısı doğal", "Tehlikeyi doz belirler", "Süre · Uzaklık · Engel"]


def s7_ozet(v, u):
    cam = path(u, [(-1, (5.4, 1.5, 7.4), (0.6, 1.1, -3.0), 46), (S7["soru"] + 1, (3.2, 1.7, 7.8), (1.2, 1.2, -3.0), 46)], far=12000, aperture=0.03)
    img = ciz(kumsal_sahne(u, aksam=0.8, golgede=True), cam, u)
    ts = [S7["rad"], S7["alfa"], S7["kay"], S7["orta"], S7["teh"], S7["kor"], S7["soru"] + 6]
    liste(img, ITEMS, 1340, 230, 88, ts, u, 36, 980, kutu_a=fade(u, S7["rad"] - 0.6, S7["rad"]) * (1 - fade(u, S7["soru"] - 0.2, S7["soru"] + 0.3)))
    return img


def s7_cevap(v, u):
    cam = path(u, [(S7["soru"] - 1, (-3.4, 1.4, 5.0), (0.1, 1.1, -0.8), 42), (S7["peki"] + 1, (-4.4, 2.0, 6.6), (0.2, 1.2, -1.6), 44)], far=12000, aperture=0.03)
    img = ciz(kumsal_sahne(u, aksam=0.35, golgede=True), cam, u)
    cardl(img, ["Yüksek doz + kısa süre = tehlike"], 960, 140, win(u, S7["doz"] - 0.1, S7["dusuk"] + 0.1), 54, amber=True)
    cardl(img, ["Düşük doz: risk küçük, ama yok sayılmaz"], 960, 140, win(u, S7["dusuk"] + 0.1, S7["kum"] + 0.2), 48, amber=True)
    etiket(img, "Korkmak yerine tanı ve ölç", 960, 130, win(u, S7["kum"] + 1.0, S7["peki"] + 0.2), 46)
    return img


def s7_santral(v, u):
    cam = path(u, [(S7["peki"] - 1, (-200, 24, 170), (0, 30, -20), 40), (D7 + 14, (-240, 20, 220), (0, 34, -30), 40)], far=9000, aperture=0.1)
    img = ciz(saha_gun(u, cam, 0.85), cam, u)
    cardl(img, ["Işınımı bizden uzak tutan ne?"], 960, 140, win(u, S7["peki"] + 1.6, S7["sonraki"] + 0.3), 52, amber=True)
    etiket(img, "Yakıttan koruma kabına: güvenlik katmanları", 960, 140, win(u, S7["sonraki"] + 2.6, S7["sence"] - 0.3), 44, maxw=1500)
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
    label(img, "BÖLÜM 8: GÜVENLİK KATMANLARI", X, 285, a * fade(q, 0.3, 0.9), 48, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Bir şey ters giderse ne olur?", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cizgi(img, (X - 300, 490), (X + 300, 490), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Nükleer Düzenleme Kurulu (NRC)", "ABD Çevre Koruma Ajansı (EPA)")):
        label(img, r, X, 620 + i * 56, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 34, WHITE, F_M, 900)
    label(img, "Soru: En şaşırtıcı doz hangisiydi?", X, 770, a * fade(q, 1.4, 2.0), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 860 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_ozet), (S7["soru"] - 0.3, s7_cevap), (S7["peki"] - 0.3, s7_santral)], xf=1.0)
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
