#!/usr/bin/env python3
"""Bolum 12: Cernobil (1986)  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-12'
  python bolum12.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum12.py render_aralik K0 K1 cikis.mp4
  python bolum12.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-12/cizim/cues.json.
Senaryo: bolum-12/senaryo.md. Yeni modeller: modeller/turler.py (kaynar su kabi, agir su tanki, grafit, kure yatak, sodyum kabi, kucuk modul, yuzer santral, motor, kamyon). Eski: modeller/yakit_yolu.py (kamp atesi, havuz, kuru kap, saha, derin depo). Eski: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b12"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-12", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 12"
SENARYO = os.path.join(ROOT, "bolum-12", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-12", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


# ================================================================= Bolum 12 ortak
import tmi as TM
import uc_mil as UM
import lisans as LI
import uc_cer as UC
import cernobil as CE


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


def cer(u, cam, gece_=False, aksam=0.0, isik=0.0, **kw):
    """santral; isik: hasarli unitenin sicak isigi."""
    if gece_:
        S = Sahne()
        gece(S)
        S.exposure = 1.9
        S.shadow_box = ((0, 20, 0), 300)
    else:
        S = gun_sahne(aksam=aksam)
    UC.santral2(S, u, tuple(cam.eye), gece_=gece_, **kw)
    if gece_:
        for x in range(-170, 131, 30):
            S.light((x, 14, 100), 46, (1.0, 0.72, 0.42), 1.1)
            S.add(SPH_LO, TRS((x, 12, 97), s=0.7), Mat((0.5, 0.4, 0.25), 0.5, emi=(1.0, 0.72, 0.4)))
    if isik > 0:
        S.light((75, 62, 0), 70, (1.0, 0.42, 0.14), 1.5 * isik)
    return S


def yokus_sahne(u, x, fren=0.0):
    S = gun_sahne(0.80, ((x, float(UC.yol_y(x)), 0), 60), 0.0005)
    UC.yokus(S, x, fren=fren)
    return S


def takip(u, x, a, b, d0, d1, g=(16, -1.0, 0), fov=46):
    """arabayla giden kamera; d0->d1 arabaya gore konum."""
    s = sm(clamp01((u - a) / max(0.1, b - a)))
    y = float(UC.yol_y(x))
    e = np.asarray(d0, float) * (1 - s) + np.asarray(d1, float) * s
    e[1] = max(e[1], float(UC._arazi(np.array(x + e[0]), np.array(e[2]))) + 2.6 - y)      # kamera araziye girmesin
    return Cam((x + e[0], y + e[1], e[2]), (x + g[0], y + g[1], g[2]), fov=fov, near=0.1, far=4000)


def pedal_sahne(u, k):
    S = Sahne()
    ic_mekan(S)
    S.shadow_box = ((0, 0.3, -0.2), 1.0)
    S.sun_dir, S.sun_col = norm((0.3, 0.8, 0.5)), (1.0, 0.95, 0.88)
    S.amb, S.env, S.exposure = 0.55, 0.4, 1.2
    UC.pedal(S, k)
    S.light((0.5, 0.9, 0.4), 2.0, (1.0, 0.96, 0.9), 1.0)
    return S


def dugme_sahne(u, k):
    S = TM.gosterge(u, "yok", 0.3)
    S.items = [q for q in S.items if not (abs(q[2][0, 3]) < 0.6 and 1.15 < q[2][1, 3] < 1.95 and q[2][2, 3] > 0.0)]
    UC.dugme(S, k, u)
    return S


def kalp_sahne(u, poz=1.0, **kw):
    S = Sahne()
    RB.salon(S)
    S.exposure = poz
    UC.cubuklu_kalp(S, u, **kw)
    return S


def kanal_sahne(u, k, parla=0.0, yeni=False, iki=None):
    S = studyo(u)
    if iki is None:
        UC.kanal(S, k, u, parla=parla, yeni=yeni)
    else:
        UC.kanal(S, iki[0], u, x=-1.9)
        UC.kanal(S, iki[1], u, x=1.9, yeni=True)
    S.light((0.5, 4.5, 6.0), 12, (0.95, 0.97, 1.0), 0.5)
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


# ================================================================= SAHNE 1 · yokusun basi
S1 = dict(cer=at(0, "Çernobil santralinin"), oda=at(0, "Kontrol odasında"), konu=at(0, "Konusu da"), elek=at(0, "Elektrik tamamen"), den=at(0, "Deneme otuz"), gost=at(0, "Göstergeler"), son=at(0, "Sonra biri"),
          uc=at(0, "Üç saniye"), fir=at(0, "Fırlıyor"), fren=at(0, "Freni tutmayan"), ama=at(0, "Ama bu arabanın"), ped=at(0, "Pedala bastığın"), hiz=at(0, "hızlanıyor"), ulus=at(0, "Uluslararası Atom"), ilk=at(0, "İlk raporda"),
          yil=at(0, "Yıllar sonra"), peki=at(0, "Peki tasarım"), bas=at(0, "Yokuşun en başına"))


def s1_gece(v, u):
    cam = kc(u, -1, S1["oda"] + 1, (-330, 96, 420), (-210, 72, 360), (10, 40, 0), fov=42, far=9000)
    img = ciz(cer(u, cam, True), cam, u)
    cardl(img, ["26 Nisan 1986 · 01.23"], 960, 210, win(u, 1.0, S1["cer"] + 0.2), 60, amber=True)
    ad(img, "Çernobil · 4. ünite", win(u, S1["cer"] + 0.4, S1["oda"] + 0.3), 200, 50)
    return img


def s1_oda(v, u):
    cam = kc(u, S1["oda"] - 1, S1["elek"] + 1, (3.2, 2.0, 4.6), (1.0, 1.8, 3.2), (0, 1.4, -2.2), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u), cam, u)
    ad(img, "Denemenin konusu: güvenlik", win(u, S1["konu"], S1["elek"] + 0.2), 190, 46)
    return img


def _don(u, t0, sure, w=2.4):
    """hizi t0'dan sonra sure icinde sifira inen donme acisi (integral)."""
    x = max(0.0, min(u - t0, sure))
    return w * (min(u, t0) + x - x * x / (2 * sure))


def s1_turbin(v, u):
    t0 = S1["elek"]
    cam = kc(u, t0 - 1, S1["den"] + 1, (-58, 24, 58), (-34, 17, 48), (-8, -2, 0), (4, -4, 0), far=600)
    S = salon_sahne(_don(u, t0 + 1.0, 9.0, 1.0), buhar=1 - fade(u, t0 + 0.4, t0 + 2.4), kesit=1.0)
    img = ciz(S, cam, u)
    ad(img, "Yavaşlayan türbin pompaları çevirebilir mi?", win(u, t0 + 1.4, S1["den"] + 0.2), 180, 46)
    return img


def s1_dugme(v, u):
    t0 = S1["den"]
    k = sm((u - S1["son"] - 1.6) / 0.35)
    cam = path(u, [(t0 - 1, (1.5, 2.0, 3.6), (0.4, 1.55, 0), 46), (S1["son"], (0.8, 1.75, 2.3), (0.1, 1.5, 0), 44), (S1["fren"] + 1, (0.4, 1.68, 1.9), (0.05, 1.5, 0), 44)], near=0.05, far=30)
    img = ciz(dugme_sahne(u, k), cam, u)
    q = fade(u, S1["uc"], S1["fir"]) * 0.03 + 0.92 * sm((u - S1["fir"] + 0.2) / 0.9)
    guc(img, u, 0.06 + q, win(u, t0 + 0.6, S1["fren"] + 0.2))
    ad(img, "Durdurma düğmesi", win(u, S1["son"] + 1.0, S1["uc"] + 0.2), 180, 46)
    ad(img, "Güç düşmüyor, fırlıyor", win(u, S1["fir"] - 0.2, S1["fren"] + 0.2), 180, 50)
    return img


def _x1(u):
    t = max(0.0, u - S1["fren"] + 1)
    return 18 + 7.0 * t + 0.32 * t * t


def s1_yokus(v, u):
    x = _x1(u)
    cam = takip(u, x, S1["fren"] - 1, S1["ped"] + 1, (-19, 6.2, 7.5), (-13, 4.4, 9.0), (12, -1.6, 0))
    img = ciz(yokus_sahne(u, x, 0.0), cam, u)
    ad(img, "Freni tutmayan araba", win(u, S1["fren"] + 0.6, S1["ama"] + 0.2), 190, 46)
    return img


def s1_pedal(v, u):
    t0 = S1["ped"]
    cam = kc(u, t0 - 1, S1["ulus"] + 1, (0.62, 0.66, 0.52), (0.44, 0.56, 0.34), (-0.02, 0.22, -0.36), fov=46, near=0.03, far=20)
    k = sm((u - t0 - 0.5) / 0.8)
    img = ciz(pedal_sahne(u, k), cam, u)
    ad(img, "Frene bas: önce hızlan", win(u, S1["hiz"] - 0.8, S1["ulus"] + 0.2), 190, 50)
    return img


def s1_rapor(v, u):
    t0 = S1["ulus"]
    S = studyo(u)
    e = -0.8 * fade(u, S1["ilk"] + 0.6, S1["ilk"] + 2.0) + 1.6 * fade(u, S1["yil"] + 1.6, S1["yil"] + 4.0)
    p = UC.terazi(S, u, e)
    if u > S1["ilk"] - 0.2:
        q = sm((u - S1["ilk"] + 0.2) / 0.9)
        UC.dosya(S, TRS((p[0][0], p[0][1] + 0.06 + 0.9 * (1 - q), 0), s=1.8), (176, 142, 92), 5)
    if u > S1["yil"]:
        q = sm((u - S1["yil"]) / 1.4)
        UC.dosya(S, TRS((p[1][0], p[1][1] + 0.06 + 0.9 * (1 - q), 0), s=1.8), (92, 116, 138), 8)
    cam = kc(u, t0 - 1, S1["peki"] + 1, (1.6, 2.3, 6.4), (0.3, 2.1, 5.3), (0, 1.45, 0), fov=42, near=0.05, far=60)
    img = ciz(S, cam, u)
    for i, (s, t) in enumerate((("İlk rapor: operatörler", S1["ilk"]), ("İkinci rapor: tasarım", S1["yil"]))):
        q = proj(cam, (p[i][0], p[i][1] - 0.28, 0))
        etiket(img, s, q[0], q[1] + 20, fade(u, t + 0.4, t + 0.9), 36, AMBER)
    ad(img, "Atom Enerjisi Ajansı güvenlik grubu: iki inceleme", win(u, t0 + 0.6, S1["ilk"] + 0.1), 170, 42, WHITE)
    return img


def s1_soru(v, u):
    t0 = S1["peki"]
    cam = kc(u, t0 - 1, DURS[0] + 2, (270, 74, 300), (330, 96, 330), (30, 40, 0), fov=42, far=9000)
    img = ciz(cer(u, cam, False, aksam=1.0), cam, u)
    cardl(img, ["Tasarım ve kararlar", "kazayı nasıl büyüttü?"], 960, 230, win(u, t0 + 0.5, S1["bas"] + 0.1), 56, amber=True)
    ad(img, "Bir gün öncesi", win(u, S1["bas"] + 0.4, DURS[0] + 1.5), 200, 50, WHITE)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_gece), (S1["oda"] - 0.4, s1_oda), (S1["elek"] - 0.4, s1_turbin), (S1["den"] - 0.4, s1_dugme), (S1["fren"] - 0.4, s1_yokus), (S1["ped"] - 0.4, s1_pedal),
                     (S1["ulus"] - 0.4, s1_rapor), (S1["peki"] - 0.4, s1_soru)], xf=0.7)


# ================================================================= SAHNE 2 · iki huy
S2 = dict(bu=at(1, "Bu, Çernobil tipi"), yedi=at(1, "Yedi metre"), icin=at(1, "İçinden geçen"), su=at(1, "Su bu boruların"), iste=at(1, "İşte birinci"), bazi=at(1, "Bazı reaktör"), bur=at(1, "Bu reaktörde ise"), sub=at(1, "Su buhara dönünce"),
          ogece=at(1, "O gecenin"), dcb=at(1, "Daha çok buhar"), dcg=at(1, "Daha çok güç"), ol=at(1, "Olağan çalışmada"), amay=at(1, "Ama yakıt"), yani=at(1, "Yani yokuş"), iki=at(1, "İkinci huyu"), kon=at(1, "Kontrol çubukları en"),
          ara=at(1, "Araba için"), ust=at(1, "Üstelik çubukların"), cub=at(1, "Çubuk tamamen"), bird=at(1, "Birazdan"))


def s2_yigin(v, u):
    cam = kc(u, -1, S2["icin"] + 1, (4.6, 7.8, 18.4), (1.2, 6.2, 17.0), (0, 3.7, 0), fov=46, near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=0.0, buhar=0.15, kor=0.10), cam, u)
    ad(img, "Çernobil tipi reaktör (RBMK)", win(u, S2["bu"], S2["yedi"] + 0.1), 170, 46)
    a = win(u, S2["yedi"] + 0.2, S2["icin"] + 0.2)
    olcu(img, cam, (6.5, 0, 0.3), (6.5, 7.0, 0.3), "7 m", a, 40)
    q0, q1 = proj(cam, (-6, -0.15, 0.4)), proj(cam, (6, -0.15, 0.4))
    cizgi(img, (q0[0], q0[1] + 22), (q1[0], q1[1] + 22), a, AMBER, 4)
    etiket(img, "≈ 12 m", (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2 + 64, a, 40, AMBER)
    return img


def s2_boru(v, u):
    t0 = S2["icin"]
    cam = path(u, [(t0 - 1, (1.8, 2.2, 7.4), (0.2, 2.0, 0), 44), (S2["su"] + 1, (1.4, 2.0, 5.6), (0.1, 2.2, 0), 44), (S2["iste"] + 1, (1.2, 5.2, 5.8), (0.1, 5.0, 0), 44)], near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=0.0, buhar=0.35, kor=0.18), cam, u)
    ad(img, "Su alttan girer", win(u, S2["su"] + 0.2, S2["su"] + 2.6), 180, 44)
    ad(img, "Yukarı çıkarken kaynar", win(u, S2["su"] + 2.8, S2["iste"] + 0.2), 180, 44)
    return img


def s2_dongu(v, u):
    t0 = S2["iste"]
    b = 0.25 + 0.55 * fade(u, S2["sub"], S2["ogece"]) + 0.2 * fade(u, S2["dcb"], S2["ol"])
    k = 0.15 + 0.45 * fade(u, S2["bur"], S2["ol"])
    cam = kc(u, t0 - 1, S2["ol"] + 1, (-3.4, 5.4, 13.0), (0.6, 4.6, 11.2), (0, 3.7, 0), fov=46, near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=0.0, buhar=b, kor=k, alt=0.35 * fade(u, S2["dcb"], S2["ol"])), cam, u)
    ad(img, "Birinci huy: buhar", win(u, t0 + 0.4, S2["bazi"] + 0.1), 170, 48)
    ad(img, "Bazı tasarımlar: buhar artar, tepkime zayıflar", win(u, S2["bazi"] + 0.4, S2["bur"] + 0.1), 170, 42, WHITE)
    ad(img, "Burada: grafit tepkimeyi sürdürür", win(u, S2["bur"] + 0.3, S2["ogece"] + 0.1), 170, 44)
    ad(img, "Daha çok buhar → daha çok güç", win(u, S2["dcb"], S2["ol"] + 0.2), 170, 52)
    guc(img, u, 0.18 + 0.7 * fade(u, S2["dcb"], S2["ol"] - 0.3), win(u, S2["ogece"], S2["ol"] + 0.2))
    return img


def s2_yokus(v, u):
    t0 = S2["ol"]
    t = max(0.0, u - t0 + 1)
    x = 40 + 6.0 * t + 0.5 * t * t
    cam = takip(u, x, t0 - 1, S2["iki"] + 1, (-10, 5.0, 15), (-24, 11.0, 13), (16, -3.4, 0), 48)
    img = ciz(yokus_sahne(u, x), cam, u)
    ad(img, "Olağan çalışmada dengeleniyordu", win(u, t0 + 0.2, S2["amay"] + 0.1), 180, 42, WHITE)
    ad(img, "Yokuş, indikçe dikleşiyordu", win(u, S2["yani"], S2["iki"] + 0.2), 180, 50)
    return img


def s2_fren(v, u):
    t0 = S2["iki"]
    q = clamp01((u - S2["kon"] - 0.4) / max(1.0, S2["ust"] - S2["kon"] - 0.8))
    cam = kc(u, t0 - 1, S2["ust"] + 1, (3.6, 7.6, 18.8), (0.8, 6.6, 18.0), (0, 5.4, 0), fov=48, near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=7.0 * q, buhar=0.2, kor=0.25 * (1 - 0.7 * q)), cam, u)
    ad(img, "İkinci huy: fren", win(u, t0 + 0.2, S2["kon"] + 0.3), 170, 48)
    a = win(u, S2["kon"] + 0.4, S2["ust"] + 0.2)
    ad(img, "Tam iniş: 18 saniye", a, 170, 48)
    kutu(img, 1580, 420, 1820, 560, a)
    label(img, "%d sn" % int(round(18 * q)), 1700, 490, a, 64, AMBER, F_XB)
    return img


def cub_etiket(img, cam, u, k, a, x=0.0, sag=1, yeni=False):
    ab = 7.0 - k
    for s, y0, y1, c in (("Emici", ab, 7.6, (150, 220, 180)), ("Grafit uç", ab - UC.Y_SU - UC.Y_UC, ab - UC.Y_SU, (206, 210, 220)), ("Su", max(0.0, 0.0), ab - UC.Y_SU - UC.Y_UC, (130, 196, 240))):
        y0, y1 = max(0.0, y0), min(7.6, y1)
        if y1 - y0 < 0.18:
            continue
        ym = (y0 + y1) / 2 if s != "Emici" else min(ab + 0.35, 7.2)
        p, q = proj(cam, (x + sag * 0.26, ym, 0.25)), proj(cam, (x + sag * 1.75, ym, 0.25))
        if not (170 < q[1] < 960):
            continue
        cizgi(img, p, q, a, c, 3)
        etiket(img, s, q[0] + sag * 110, q[1], a, 36, c)


def s2_uc(v, u):
    t0 = S2["ust"]
    cam = path(u, [(t0 - 1, (1.8, 6.4, 9.0), (0.6, 5.2, 0), 46), (S2["cub"], (1.4, 4.0, 9.6), (0.6, 3.5, 0), 48), (S2["bird"], (1.0, 1.9, 5.4), (0.5, 1.3, 0), 46), (DURS[1] + 2, (0.8, 1.7, 4.8), (0.45, 1.2, 0), 46)], near=0.05, far=80)
    img = ciz(kanal_sahne(u, 0.0), cam, u)
    cub_etiket(img, cam, u, 0.0, fade(u, t0 + 0.8, t0 + 1.3))
    a = win(u, S2["cub"] + 1.6, DURS[1] + 1.5)
    olcu(img, cam, (-1.6, 0.0, 0.6), (-1.6, UC.Y_SU, 0.6), "1,25 m su", a, -20, sag=False)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_yigin), (S2["icin"] - 0.4, s2_boru), (S2["iste"] - 0.4, s2_dongu), (S2["ol"] - 0.4, s2_yokus), (S2["iki"] - 0.4, s2_fren), (S2["ust"] - 0.4, s2_uc)], xf=0.7)


# ================================================================= SAHNE 3 · yirmi dort saat
S3 = dict(un=at(2, "Ünite bakım"), den=at(2, "Deneme de bu"), ogl=at(2, "Öğleden sonra"), ele=at(2, "Elektriğe ihtiyaç"), rea=at(2, "Reaktör, yaklaşık"), gece=at(2, "Gece çöktüğünde"), yir=at(2, "Gece yarısını"), denet=at(2, "Denetim sistemi"), otuz=at(2, "Otuz megavata"),
          bu=at(2, "Bu reaktör tam"), plan=at(2, "Plan, denemeyi"), ama=at(2, "Ama düşük"), ks=at(2, "Ksenon, nötronları"), can=at(2, "Reaktörü canlandırmak"), op=at(2, "Operatörler gücü"), saat=at(2, "Saat biri üç"), kar=at(2, "Burada bir karar"), ekip=at(2, "Ekip bunun"),
          ard=at(2, "Ardından yedek"), sek=at(2, "Sekiz pompanın"), art=at(2, "Artık küçük"), kalp=at(2, "Kalpte, en az"), sonra=at(2, "Sonradan yapılan"), ve=at(2, "Ve bu bilgi"), hes=at(2, "Hesabı yapan"))


def s3_santral(v, u):
    cam = kc(u, -1, S3["ele"] + 1, (-300, 80, 380), (-120, 60, 360), (10, 40, 0), fov=42, far=9000)
    img = ciz(cer(u, cam), cam, u)
    cardl(img, ["25 Nisan 1986"], 960, 200, win(u, 0.4, S3["un"] + 1.2), 58, amber=True)
    guc(img, u, 1.0 - 0.5 * fade(u, S3["un"], S3["ogl"]), win(u, S3["un"], S3["ele"] + 0.2))
    ad(img, "14.00 · Deneme ertelendi", win(u, S3["ogl"] + 0.4, S3["ele"] + 0.3), 190, 48)
    return img


def s3_sehir(v, u):
    t0 = S3["ele"]
    cam = kc(u, t0 - 1, S3["yir"] + 1, (4, 11, 112), (1, 15, 88), (0, 13, -60), fov=46, far=4000)
    k = fade(u, S3["rea"], S3["gece"] + 1.0)
    S = gun_sahne(0.82, ((0, 10, 0), 160))
    if k > 0.02:
        Z = Sahne()
        gece(Z)
        w = k
        S.sun_col = tuple((1 - w) * a + w * b for a, b in zip(S.sun_col, Z.sun_col))
        S.sky_zen = tuple((1 - w) * a + w * b for a, b in zip(S.sky_zen, Z.sky_zen))
        S.sky_hor = tuple((1 - w) * a + w * b for a, b in zip(S.sky_hor, Z.sky_hor))
        S.exposure = 0.82 + 0.9 * w
    UC.pripyat(S, u, 0.45 * fade(u, S3["rea"] + 1, S3["gece"]))
    img = ciz(S, cam, u)
    ad(img, "Şebeke elektrik istiyor", win(u, t0 + 0.2, S3["rea"] + 0.1), 180, 46)
    ad(img, "≈ 11 saat yarım güçte", win(u, S3["rea"] + 0.4, S3["gece"] + 0.2), 180, 48)
    ad(img, "Deneme hâlâ yapılmadı", win(u, S3["gece"] + 0.5, S3["yir"] + 0.2), 180, 46, WHITE)
    return img


def s3_cokus(v, u):
    t0 = S3["yir"]
    cam = kc(u, t0 - 1, S3["plan"] + 1, (-2.4, 1.9, 2.4), (-0.8, 1.75, 1.0), (0.5, 1.5, -3.0), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u, 0.25 * fade(u, S3["otuz"], S3["otuz"] + 0.5)), cam, u)
    v_ = 0.5 - 0.49 * sm((u - S3["denet"] - 1.0) / max(1.0, S3["otuz"] - S3["denet"]))
    guc(img, u, v_, win(u, t0 + 0.4, S3["plan"] + 0.2))
    ad(img, "00.28 · 30 MW", win(u, S3["otuz"] - 0.1, S3["bu"] + 0.2), 190, 60)
    ad(img, "Tam güç: 3.200 MW (ısı)", win(u, S3["bu"] + 0.4, S3["plan"] + 0.2), 190, 46, WHITE)
    return img


def s3_ksenon(v, u):
    t0 = S3["plan"]
    S = kalp_sahne(u, k=5.0, buhar=0.05, kor=0.06)
    rng = np.random.default_rng(4)
    n = int(150 * fade(u, S3["ama"], S3["can"]))
    for i in range(n):
        x = rng.uniform(-5.6, 5.6)
        y = rng.uniform(0.5, 6.6)
        S.particle((x + 0.10 * math.sin(u * 0.8 + i), y + 0.10 * math.cos(u * 0.7 + i * 2), 0.62), 0.13, (0.66, 0.48, 0.92, 0.75), kind=2)
    cam = kc(u, t0 - 1, S3["op"] + 1, (3.4, 5.0, 14.5), (0.8, 4.2, 11.5), (0, 3.6, 0), fov=46, near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "Plan: 700 MW", win(u, t0 + 0.2, S3["ama"] + 0.1), 180, 50)
    ad(img, "Ksenon: nötron yutan gaz", win(u, S3["ks"] - 1.0, S3["can"] + 0.2), 180, 46, (200, 176, 245))
    ad(img, "El freni çekili", win(u, S3["can"] + 0.6, S3["op"] + 0.2), 180, 46, WHITE)
    return img


def s3_cubuk(v, u):
    t0 = S3["op"]
    ks = [5.0 * (1 - sm((u - t0 - 0.2 - i * 0.75) / 1.6)) for i in (0, 3, 1, 5, 2, 4)]
    g = fade(u, t0, S3["saat"] + 1.5)
    cam = kc(u, t0 - 1, S3["ard"] + 1, (-3.4, 7.4, 18.8), (2.0, 6.8, 18.2), (0, 5.4, 0), fov=48, near=0.05, far=120)
    img = ciz(kalp_sahne(u, ks=ks, buhar=0.08 + 0.1 * g, kor=0.06 + 0.1 * g), cam, u)
    guc(img, u, 0.01 + 0.054 * g, win(u, t0 + 0.2, S3["ard"] + 0.2))
    ad(img, "Çubuklar yukarı çekiliyor", win(u, t0 + 0.4, S3["saat"] + 0.1), 170, 46)
    ad(img, "Plan 700 MW · Gerçek 200 MW", win(u, S3["saat"] + 1.0, S3["kar"] + 0.8), 170, 50)
    ad(img, "Karar: plan o anda değişti", win(u, S3["ekip"], S3["ard"] + 0.2), 170, 46, WHITE)
    return img


def s3_pompa(v, u):
    t0 = S3["ard"]
    cam = kc(u, t0 - 1, S3["art"] + 0.6, (12.5, 8.6, 15.5), (9.0, 7.0, 14.0), (0.0, 1.6, 0.0), fov=48, near=0.05, far=120)
    img = ciz(UC.pompa_salonu(u), cam, u)
    ad(img, "Sekiz pompa birden çalışıyor", win(u, t0 + 0.6, S3["art"] + 0.1), 180, 48)
    return img


def s3_esik(v, u):
    t0 = S3["art"]
    cam = kc(u, t0 - 1, S3["kalp"] + 1, (1.4, 2.4, 6.4), (0.6, 2.6, 5.4), (0, 2.6, 0), fov=46, near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=0.0, buhar=0.12 + 0.75 * fade(u, t0 + 0.6, S3["kalp"]), kor=0.2), cam, u)
    ad(img, "Küçük güç artışı → bol buhar", win(u, t0 + 0.4, S3["kalp"] + 0.2), 180, 48)
    return img


def s3_pay(v, u):
    """15 cubuk payi: raf uzerinde 15 cubuk, yedisi kaybolur."""
    t0 = S3["kalp"]
    S = studyo(u)
    S.add(BOX, TRS((0, 0.12, 0), s=(9.4, 0.24, 1.4)), UC.KOYU)
    for i in range(15):
        k = 1.0 if i < 8 else 1 - sm((u - S3["sonra"] - 0.6 - (i - 8) * 0.18) / 0.6)
        T = TRS((-4.2 + i * 0.6, 0.24 + 3.4 * (1 - k), 0))
        if k > 0.03:
            S.add(CYL, T @ TRS((0, 1.25, 0), s=(0.13, 2.5, 0.13)), UC.EMICI.but(alpha=k) if k < 0.99 else UC.EMICI)
        S.add(CYL, TRS((-4.2 + i * 0.6, 0.25, 0), s=(0.17, 0.03, 0.17)), UC.CELIK)
    cam = kc(u, t0 - 1, S3["ve"] + 1, (1.8, 2.8, 9.8), (-0.8, 2.4, 8.6), (0, 1.5, 0), fov=46, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "En az 15 çubukluk pay gerekli", win(u, t0 + 0.4, S3["sonra"] + 1.4), 180, 46)
    ad(img, "En az 15 · Kalan 8", win(u, S3["sonra"] + 1.6, S3["ve"] + 0.2), 180, 56)
    return img


def s3_oda(v, u):
    t0 = S3["ve"]
    cam = kc(u, t0 - 1, S3["hes"] + 1, (2.6, 1.9, 3.8), (1.2, 1.8, 2.6), (-0.2, 1.4, -2.4), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u), cam, u)
    ad(img, "Kontrol masasında bu bilgi yok", win(u, t0 + 0.6, S3["hes"] + 0.2), 190, 46)
    return img


def s3_bilgi(v, u):
    t0 = S3["hes"]
    S = Sahne()
    ic_mekan(S)
    S.shadow_box = ((0, 1, 0), 6)
    S.sun_dir, S.sun_col = norm((0.3, 0.8, 0.6)), (0.9, 0.9, 0.88)
    S.amb, S.env, S.exposure = 0.5, 0.35, 1.0
    UC.bilgisayar(S, u)
    cam = kc(u, t0 - 1, DURS[2] + 2, (4.4, 2.0, 4.6), (2.6, 1.7, 3.6), (0.4, 1.1, -1.0), fov=48, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "≈ 50 m ötede", win(u, t0 + 0.8, t0 + 3.4), 180, 50)
    ad(img, "Sonuç dakikalar sonra", win(u, t0 + 3.6, DURS[2] + 1.5), 180, 46, WHITE)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_santral), (S3["ele"] - 0.4, s3_sehir), (S3["yir"] - 0.4, s3_cokus), (S3["plan"] - 0.4, s3_ksenon), (S3["op"] - 0.4, s3_cubuk), (S3["ard"] - 0.4, s3_pompa), (S3["art"] - 0.4, s3_esik),
                     (S3["kalp"] - 0.4, s3_pay), (S3["ve"] - 0.4, s3_oda), (S3["hes"] - 0.4, s3_bilgi)], xf=0.7)


# ================================================================= SAHNE 4 · kirk bes saniye
S4 = dict(den=at(3, "Deneme başlıyor"), tur=at(3, "Türbine giden"), yav=at(3, "Türbin yavaşlıyor"), kal=at(3, "Kalbe giden su"), otuz=at(3, "Otuz altı saniye"), kirk=at(3, "Kırkıncı saniyede"), ned=at(3, "Neden basıldığını"), cub=at(3, "Çubuklar aşağı"),
          ve=at(3, "Ve pedalın"), once=at(3, "Çubuk inerken"), su=at(3, "Su nötron"), ust=at(3, "Kalbin üstü"), bir=at(3, "Bir çubukta"), ama=at(3, "Ama o gece"), guc=at(3, "Güç artıyor"), hes=at(3, "Hesaplara göre"), frenin=at(3, "Frenin sonuna"), sic=at(3, "Sıçramayı"),
          aja=at(3, "Ama ajansın"), yak=at(3, "Yakıt boruları"), yuk=at(3, "Yükselen basınç"), nob=at(3, "Nöbet defterinde"), sid=at(3, "Şiddetli"), dur=at(3, "Çubuklar yolun"))


def s4_turbin(v, u):
    cam = kc(u, -1, S4["kal"] + 1, (-30, 12, 34), (-52, 20, 50), (-14, -1, 0), (-6, -3, 0), far=600)
    img = ciz(salon_sahne(_don(u, S4["tur"] + 1.0, 14.0, 1.0), buhar=1 - fade(u, S4["tur"], S4["tur"] + 1.6), kesit=1.0), cam, u)
    saat(img, "01.23.04", win(u, 0.6, S4["tur"] + 0.2))
    ad(img, "Deneme başladı", win(u, S4["den"], S4["tur"] + 0.2), 340, 44, WHITE)
    ad(img, "Türbine giden buhar kesildi", win(u, S4["tur"] + 0.5, S4["yav"] + 0.6), 180, 46)
    ad(img, "Türbinle birlikte 4 pompa da yavaşlıyor", win(u, S4["yav"] + 0.9, S4["kal"] + 0.2), 180, 44)
    return img


def s4_sakin(v, u):
    t0 = S4["kal"]
    cam = kc(u, t0 - 1, S4["kirk"] + 1, (-1.6, 1.9, 3.4), (0.4, 1.8, 2.0), (0.2, 1.5, -2.6), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u), cam, u)
    s = int(4 + 36 * clamp01((u - S4["otuz"]) / max(1, S4["kirk"] - S4["otuz"] - 1.0)))
    ad(img, "Kalbe giden su azalıyor", win(u, t0 + 0.1, S4["otuz"] + 0.1), 190, 46)
    saat(img, "01.23.%02d" % s, win(u, S4["otuz"] + 0.2, S4["kirk"] + 0.1))
    ad(img, "Kayıtlarda alarm işareti yok", win(u, S4["otuz"] + 1.2, S4["kirk"] + 0.1), 340, 42, WHITE)
    return img


def s4_dugme(v, u):
    t0 = S4["kirk"]
    k = sm((u - t0 - 1.0) / 0.35)
    cam = kc(u, t0 - 1, S4["cub"] + 1, (0.9, 1.8, 2.5), (0.3, 1.62, 1.7), (0.05, 1.5, 0), fov=44, near=0.05, far=30)
    img = ciz(dugme_sahne(u, k), cam, u)
    saat(img, "01.23.40", win(u, t0 + 0.8, S4["ned"] + 0.2), y=170)
    ad(img, "Neden basıldığı belirlenemedi", win(u, S4["ned"] + 0.4, S4["cub"] + 0.2), 180, 46, WHITE)
    return img


def s4_inis(v, u):
    t0 = S4["cub"]
    q = 0.5 * sm((u - t0) / 4.0)
    cam = kc(u, t0 - 1, S4["once"] + 1, (2.6, 7.8, 18.8), (0.8, 6.8, 17), (0, 5.4, 0), fov=48, near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=q, buhar=0.2, kor=0.15), cam, u)
    ad(img, "Çubuklar inmeye başlıyor", win(u, t0 + 0.2, S4["ve"] + 0.3), 170, 46)
    ad(img, "Pedalın tuhaflığı", win(u, S4["ve"] + 0.6, S4["once"] + 0.2), 170, 48)
    return img


def s4_uc(v, u):
    t0 = S4["once"]
    k = 1.25 * sm((u - t0 - 0.6) / 5.0)
    p = fade(u, S4["su"] + 0.8, S4["ust"] + 1.0)
    cam = path(u, [(t0 - 1, (1.0, 2.0, 5.6), (0.5, 1.5, 0), 46), (S4["ust"] - 0.5, (0.9, 1.9, 5.0), (0.45, 1.35, 0), 46), (S4["ust"] + 1.4, (1.4, 4.0, 9.8), (0.5, 3.5, 0), 48), (S4["bir"] + 1, (1.2, 4.0, 9.4), (0.5, 3.5, 0), 48)], near=0.05, far=80)
    img = ciz(kanal_sahne(u, k, parla=p), cam, u)
    cub_etiket(img, cam, u, k, win(u, t0 + 0.2, S4["ust"] + 0.4))
    ad(img, "Grafit uç suyu itiyor", win(u, t0 + 1.2, S4["su"] + 0.2), 150, 46)
    a = win(u, S4["ust"] + 1.4, S4["bir"] + 0.3)
    for s, y, c in (("Üst: yavaşlıyor", 6.3, (150, 220, 180)), ("Alt: hızlanıyor", 0.8, AMBER)):
        q = proj(cam, (-1.7, y, 0.3))
        etiket(img, s, q[0] - 190, q[1], a, 38, c)
    return img


def s4_hepsi(v, u):
    t0 = S4["bir"]
    k = 0.5 + 0.9 * sm((u - S4["ama"]) / 6.0)
    al = 0.25 * fade(u, S4["ama"] + 1, S4["guc"]) + 0.75 * fade(u, S4["guc"], S4["hes"] + 1.5)
    bh = 0.2 + 0.8 * fade(u, S4["guc"] + 0.6, S4["hes"])
    cam = path(u, [(t0 - 1, (4.4, 6.6, 17), (0, 4.6, 0), 48), (S4["guc"], (1.0, 4.6, 12.5), (0, 3.6, 0), 46), (S4["frenin"], (-1.0, 3.8, 10.5), (0, 2.8, 0), 46), (S4["sic"] + 1, (-2.2, 5.0, 13.5), (0, 3.8, 0), 46)], near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=k, buhar=bh, kor=0.15 + 0.35 * al, alt=al), cam, u)
    guc(img, u, 0.05 + 0.10 * fade(u, S4["guc"], S4["hes"]) + 0.8 * sm((u - S4["hes"] - 0.6) / 2.6), win(u, S4["ama"], S4["sic"] + 0.2))
    ad(img, "Neredeyse bütün çubuklar birden", win(u, S4["ama"] + 0.4, S4["guc"] + 0.1), 170, 46)
    ad(img, "Güç → buhar → daha çok güç", win(u, S4["guc"] + 0.4, S4["hes"] + 0.1), 170, 48)
    ad(img, "≈ 5 saniyede onlarca kat", win(u, S4["hes"] + 1.0, S4["frenin"] + 0.2), 170, 54)
    ad(img, "Frenin tam inişi: 18 saniye", win(u, S4["frenin"] + 0.4, S4["sic"] + 0.2), 170, 48, WHITE)
    return img


def s4_belirsiz(v, u):
    t0 = S4["sic"]
    t = max(0.0, u - t0 + 1)
    x = 110 + 12 * t
    cam = takip(u, x, t0 - 1, S4["yak"] + 1, (-13, 9.0, 8), (-17, 11.5, 10), (12, -5.0, 0), 48)
    img = ciz(yokus_sahne(u, x, 1.0), cam, u)
    ad(img, "Sıçramayı başlatan: kesin bilinmiyor", win(u, t0 + 0.3, S4["aja"] + 0.2), 180, 44, WHITE)
    ad(img, "Fren: belirleyici etkenlerden biri", win(u, S4["aja"] + 0.6, S4["yak"] + 0.2), 180, 46)
    return img


def s4_kapak(v, u):
    t0 = S4["yak"]
    h = sm((u - S4["yuk"] - 1.2) / 2.2)
    S = Sahne()
    RB.salon(S)
    UC.cubuklu_kalp(S, u, k=1.6, buhar=1.0, kor=0.45 * (1 - 0.5 * h), alt=1.0 - 0.5 * h, plaka=False)
    UC.ust_kapak(S, u, h=2.8 * h, egik=0.17 * h, buhar=max(0.35 * fade(u, t0, t0 + 1), h))
    tit = 0.05 * fade(u, t0, t0 + 0.6) * (1 - fade(u, S4["nob"] - 1.5, S4["nob"]))
    cam = kc(u, t0 - 1, S4["nob"] + 1, (3.0, 8.4, 17), (1.0, 9.4, 18.8), (0, 6.2, 0), (0, 7.2, 0), fov=52, near=0.05, far=120)
    cam = Cam(tuple(np.asarray(cam.eye) + tit * np.array([math.sin(u * 23), math.sin(u * 29), 0])), tuple(cam.tgt), fov=52, near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "Yakıt boruları patladı", win(u, t0 + 0.2, S4["yuk"] + 0.4), 170, 48)
    ad(img, "Kapak: 2.000 ton", win(u, S4["yuk"] + 1.2, S4["nob"] + 0.2), 170, 56)
    return img


def s4_defter(v, u):
    t0 = S4["nob"]
    cam = kc(u, t0 - 1, DURS[3] + 2, (0.34, 0.62, 0.66), (0.16, 0.50, 0.50), (0.03, 0.02, -0.02), fov=42, near=0.02, far=20)
    img = ciz(masa_sahne(UC.defter, u), cam, u)
    cardl(img, ["01.24 · Şiddetli sarsıntılar"], 960, 210, win(u, S4["sid"] - 1.4, S4["dur"] + 0.4), 56, amber=True)
    ad(img, "Çubuklar yolun sonuna varmadan durdu", win(u, S4["dur"] + 0.6, DURS[3] + 1.5), 200, 46, WHITE)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_turbin), (S4["kal"] - 0.4, s4_sakin), (S4["kirk"] - 0.4, s4_dugme), (S4["cub"] - 0.4, s4_inis), (S4["once"] - 0.4, s4_uc), (S4["bir"] - 0.4, s4_hepsi), (S4["sic"] - 0.4, s4_belirsiz),
                     (S4["yak"] - 0.4, s4_kapak), (S4["nob"] - 0.4, s4_defter)], xf=0.7)


# ================================================================= SAHNE 5 · eksik katman
S5 = dict(tri=at(4, "Tri Maayl"), ama=at(4, "Ama en dıştaki"), bur=at(4, "Burada ne oldu"), bu=at(4, "Bu reaktörün çevresinde"), kor=at(4, "Korunaklı bölmeler"), ayn=at(4, "Aynı anda"), bir=at(4, "Bir koruma kabı sonucu"), sov=at(4, "Sovyet inceleme"), bed=at(4, "Ama eksik"),
          kap=at(4, "Kapak kalkınca"), hava=at(4, "Hava içeri"), yan=at(4, "Yangın günlerce"), hel=at(4, "Helikopterler"), kum=at(4, "Kum yangını"), bor=at(4, "Bor ise"), san=at(4, "Santralden üç"), yak=at(4, "Yaklaşık elli bin"), otuz=at(4, "Otuz altı saat"), ger=at(4, "Geride boş"),
          son=at(4, "Sonra santralin"), bin=at(4, "Bin dokuz yüz"), ruz=at(4, "Rüzgar ise"))


def _iki_kap(u, k1, k2):
    """solda koruma kabinin icinde reaktor, sagda kapsiz reaktor (sade kesitler)."""
    S = ic_sahne(11, (0, 3, 0), -0.1)
    for x, kabli in ((-6.2, True), (6.2, False)):
        S.add(CYL, TRS((x, 0.15, 0), s=(4.6, 0.3, 4.6)), TU.BETON)
        if kabli:
            import yakit
            KB = Mat(srgb((150, 146, 136)), 0.9, 0.0, pat="beton", scale=0.6)
            S.add(("uc_kabduvar", lambda: yakit.m_arc_tube(1.0, 0.91, math.pi * 0.98, math.pi * 2.02, 72)), TRS((x, 2.7, 0), s=(4.3, 4.8, 4.3)), KB)
            S.add(("uc_kubbe", lambda: UM_kubbe()), TRS((x, 5.1, 0), s=(4.3, 3.1, 4.3)), KB)
            S.add(CYL, TRS((x, 2.0, 0), s=(1.15, 3.0, 1.15)), TU.CELIK_K)
            S.add(SPH, TRS((x, 3.5, 0), s=(1.15, 0.7, 1.15)), TU.CELIK_K)
            for s in (-1, 1):
                S.add(CYL, TRS((x + s * 2.4, 3.0, -0.4), s=(0.5, 3.6, 0.5)), UC.CELIK)
                S.add(CYL, align((x + s * 1.0, 2.6, 0), (x + s * 2.4, 2.2, -0.3), 0.18), UC.CELIK)
        else:
            S.add(BOX, TRS((x, 1.9, -0.3), s=(4.4, 3.2, 3.0)), UC.GRAF)
            for i in range(9):
                S.add(CYL, TRS((x - 1.9 + i * 0.475, 2.1, 1.25), s=(0.07, 3.7, 0.07)), UC.CELIK)
            S.add(BOX, TRS((x, 3.95, -0.1), s=(5.0, 0.35, 3.4)), UC.KOYU)
            for s in (-1, 1):
                S.add(BOX, TRS((x + s * 3.5, 2.6, -0.8), s=(0.35, 5.0, 4.4)), Mat(srgb((132, 134, 134)), 0.9, 0.0, pat="beton", scale=0.6))
            S.add(BOX, TRS((x, 2.6, -3.0), s=(7.3, 5.0, 0.3)), Mat(srgb((132, 134, 134)), 0.9, 0.0, pat="beton", scale=0.6))
            for i in range(7):
                S.add(BOX, TRS((x - 3.3 + i * 1.1, 5.3, -0.8), s=(0.16, 0.3, 4.4)), UC.CELIK)
    m_isik(S, ((-6, 7, 10), 22, 0.8), ((6, 7, 10), 22, 0.8))
    return S


def UM_kubbe(n=40, m=14):
    """arka yarim kubbe (z<0), dis ve ic yuz."""
    tris = []
    for (r, sg) in ((1.0, 1), (0.91, -1)):
        for i in range(n):
            for j in range(m):
                q = []
                for (a, b) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    A = math.pi * (0.98 + 1.04 * a / n)
                    B = math.pi / 2 * b / m
                    d = (math.cos(A) * math.cos(B), math.sin(B), math.sin(A) * math.cos(B))
                    q.append((r * d[0], r * d[1], r * d[2], sg * d[0], sg * d[1], sg * d[2]))
                for k in ((0, 2, 1, 0, 3, 2) if sg > 0 else (0, 1, 2, 0, 2, 3)):
                    tris.append(q[k])
    return np.array(tris, np.float32)


def s5_iki(v, u):
    cam = path(u, [(-1, (-8.4, 4.2, 13.5), (-6.0, 3.8, 0), 46), (S5["bur"] - 0.3, (-5.4, 4.2, 13.5), (-5.0, 3.8, 0), 46), (S5["bu"] + 1.4, (4.6, 4.4, 14.0), (5.2, 3.4, 0), 46), (S5["bir"], (3.0, 5.0, 18), (2.0, 3.4, 0), 46), (S5["bir"] + 3, (0.6, 5.6, 23.5), (0, 3.5, 0), 44), (S5["kap"] + 1, (-0.8, 5.4, 22), (0, 3.5, 0), 44)], near=0.05, far=140)
    img = ciz(_iki_kap(u, 1, 1), cam, u)
    a = win(u, S5["bir"] + 2.0, S5["kap"] + 0.2)
    ad(img, "Three Mile Island: koruma kabı dayandı", win(u, S5["ama"] + 0.2, S5["bur"] + 0.2), 170, 44, (150, 230, 190))
    ad(img, "Burada öyle bir kap yoktu", win(u, S5["bu"] + 0.6, S5["kor"] + 0.2), 170, 48)
    ad(img, "Hesap: bir iki boru · Olan: pek çok boru", win(u, S5["kor"] + 0.6, S5["bir"] + 0.2), 170, 42, WHITE)
    cardl(img, ["Koruma kabı: var · yok"], 960, 170, a, 50, amber=True)
    return img


def s5_acik(v, u):
    t0 = S5["kap"]
    cam = kc(u, t0 - 1, S5["hel"] + 1, (230, 150, 210), (170, 130, 190), (72, 58, 0), fov=42, far=9000)
    img = ciz(cer(u, cam, hasar=True, duman=1.0), cam, u)
    ad(img, "Kalp gökyüzüne açıldı", win(u, t0 + 0.6, S5["hava"] + 0.2), 180, 48)
    ad(img, "Sıcak grafit tutuştu", win(u, S5["hava"] + 0.8, S5["yan"] + 0.2), 180, 46)
    ad(img, "Yangın günlerce sürdü", win(u, S5["yan"] + 0.4, S5["hel"] + 0.2), 180, 46, WHITE)
    return img


def s5_heli(v, u):
    t0 = S5["hel"]
    f = clamp01((u - t0 + 1) / max(1, S5["san"] - t0 + 2))
    p = (128 - 62 * sm(min(1.0, f * 2.2)) - 30 * max(0.0, f - 0.75), 112 + 1.2 * math.sin(u * 0.9), 22 - 18 * sm(min(1.0, f * 2.2)))
    cam = kc(u, t0 - 1, S5["san"] + 1, (24, 104, 92), (4, 106, 80), (70, 103, 6), (64, 101, 4), fov=54, far=9000)
    S = cer(u, cam, hasar=True, duman=0.8)
    UC.helikopter(S, TRS(p, ry(-2.0) @ rx(0.05)), u)
    d = fade(u, t0 + 2.4, t0 + 3.6) * (1 - fade(u, S5["san"] - 1.2, S5["san"]))
    if d > 0:
        UC.kum(S, (p[0], p[1] - 2.4, p[2]), u, h=58, a=d)
    img = ciz(S, cam, u)
    ad(img, "Kum + bor", win(u, t0 + 2.0, S5["kum"] + 0.1), 180, 52)
    ad(img, "Kum: yangını ve salımı bastırmak için", win(u, S5["kum"] + 0.3, S5["bor"] + 0.1), 180, 42, WHITE)
    ad(img, "Bor: yeni zincirleme tepkimeyi önlemek için", win(u, S5["bor"] + 0.3, S5["san"] + 0.2), 180, 42, WHITE)
    return img


def s5_pripyat(v, u):
    t0 = S5["san"]
    cam = kc(u, t0 - 1, S5["ger"] + 1, (10, 34, 120), (2, 12, 100), (0, 12, -60), fov=46, far=4000)
    S = gun_sahne(0.82, ((0, 10, 0), 160))
    UC.pripyat(S, u, 0.0)
    img = ciz(S, cam, u)
    ad(img, "Pripyat · 49.360 kişi", win(u, t0 + 1.2, S5["otuz"] + 0.1), 180, 50)
    ad(img, "36 saat sonra boşaltıldı", win(u, S5["otuz"] + 0.4, S5["ger"] + 0.3), 180, 50)
    return img


def s5_salincak(v, u):
    t0 = S5["ger"]
    cam = kc(u, t0 - 1, S5["son"] + 1, (-14.6, 1.9, 70), (-16.6, 1.7, 67.4), (-23, 1.5, 56), fov=46, near=0.05, far=4000)
    S = gun_sahne(0.80, ((-18, 2, 58), 30))
    UC.pripyat(S, u, 0.0)
    UC.salincak(S, TRS((-21, 0, 62), ry(0.5)), u)
    return ciz(S, cam, u)


def halka2d(img, cam, r, a, col=AMBER, c=(0, 0)):
    if a <= 0.01:
        return
    P = [proj(cam, (c[0] + r * math.cos(q), 60, c[1] + r * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 97)]
    P = np.array([(int(x * OL), int(y * OL)) for x, y in ((p[0], p[1]) for p in P)], np.int32)
    o = img.copy()
    cv2.fillPoly(o, [P], (170, 70, 40), cv2.LINE_AA)
    cv2.addWeighted(o, 0.20 * a, img, 1 - 0.20 * a, 0, img)
    o = img.copy()
    cv2.polylines(o, [P], True, col, max(2, int(5 * OL)), cv2.LINE_AA)
    cv2.addWeighted(o, a, img, 1 - a, 0, img)


def s5_harita(v, u):
    t0 = S5["son"]
    s = sm((u - S5["ruz"] + 0.5) / 5.0)
    cam = AC.hcam(110000 + 70000 * s, 0.15 - 0.1 * s, 0.95, 40, (0, 0, -20000 * s))
    img = ciz(AC.harita_sahne(u), cam, u)
    k = sm((u - t0 - 0.8) / 1.6)
    halka2d(img, cam, 30000 * max(0.02, k), fade(u, t0 + 0.6, t0 + 1.2))
    q = proj(cam, (0, 60, 0))
    etiket(img, "Santral", q[0], q[1] + 4, fade(u, t0 + 0.4, t0 + 0.9), 30, WHITE)
    q = proj(cam, (30000, 60, 0))
    etiket(img, "30 km", q[0] + 90, q[1], fade(u, t0 + 2.2, t0 + 2.7), 42, AMBER)
    ad(img, "1986: ≈ 115.000 kişi taşındı", win(u, S5["bin"] + 0.6, S5["ruz"] + 0.2), 160, 48)
    ar = fade(u, S5["ruz"] + 0.2, S5["ruz"] + 0.8)
    if ar > 0:                                               # kuzeye giden ruzgar cizgileri
        for i in range(13):
            f = ((u * 0.16 + i * 0.37) % 1.0)
            x0 = -40000 + i * 6700
            P = []
            for j in range(9):
                g = f + j * 0.022
                P.append(proj(cam, (x0 + 5200 * math.sin(g * 4 + i), 900, 6000 - 95000 * g)))
            for m, n in zip(P[:-1], P[1:]):
                if m[1] > 130:
                    cizgi(img, m, n, ar * 0.8 * math.sin(math.pi * min(1, f + 0.05)), (205, 226, 242), 8)
        ad(img, "Kuzeye: İsveç ve Finlandiya'ya kadar", win(u, S5["ruz"] + 0.8, DURS[4] + 1.5), 160, 46, WHITE)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_iki), (S5["kap"] - 0.4, s5_acik), (S5["hel"] - 0.4, s5_heli), (S5["san"] - 0.4, s5_pripyat), (S5["ger"] - 0.4, s5_salincak), (S5["son"] + 0.5, s5_harita)], xf=0.7)


# ================================================================= SAHNE 6 · sayilarin dili
S6 = dict(iki=at(5, "iki çalışan"), yuk=at(5, "Yüksek doz"), yuz=at(5, "Yüz altı"), ilk=at(5, "İlk aylarda"), en=at(5, "En belirgin"), rad=at(5, "Radyoaktif iyot"), inek=at(5, "inekler o otu"), coc=at(5, "çocuklar o sütü"), iyot=at(5, "İyot tiroit"), kur=at(5, "Kurul, bulaşmış"), doks=at(5, "Çocukların yüzde"),
          ikb=at(5, "İki bin beşe"), peki=at(5, "Peki uzun"), bir=at(5, "Birleşmiş"), say=at(5, "Bu bir sayım"), tir=at(5, "Tiroit dışındaki"), yine=at(5, "Yine de"), kir=at(5, "Kirlenen"), ort=at(5, "Ortak rapor, bölgedeki"), tem=at(5, "Temizlik için"), bet=at(5, "Beton ve"))


def itf_sahne(u):
    S = Sahne()
    ic_mekan(S)
    S.shadow_box = ((0, 0.6, 0), 1.4)
    S.sun_dir, S.sun_col = norm((-0.4, 0.7, 0.6)), (1.1, 1.0, 0.9)
    S.amb, S.env, S.exposure = 0.5, 0.4, 1.0
    UC.itfaiye_bank(S)
    S.light((-0.9, 1.6, 1.0), 3.0, (1.0, 0.92, 0.8), 0.9)
    return S


def s6_ilk(v, u):
    cam = path(u, [(-1, (-0.9, 1.25, 2.1), (0.02, 0.62, 0), 40), (S6["yuz"], (0.3, 1.05, 1.75), (0.02, 0.58, 0), 40), (S6["en"] + 1, (-0.3, 0.86, 1.15), (-0.24, 0.55, 0), 40)], near=0.03, far=30)
    img = ciz(itf_sahne(u), cam, u)
    ad(img, "Patlamadan sonraki saatler: 2 çalışan", win(u, S6["iki"] + 0.2, S6["yuk"] + 0.1), 170, 44)
    ad(img, "İlk 4 ay: 28 kişi", win(u, S6["yuk"] + 0.6, S6["yuz"] + 0.1), 170, 50)
    ad(img, "Akut radyasyon hastalığı: +106 çalışan", win(u, S6["yuz"] + 0.3, S6["ilk"] + 0.1), 170, 44)
    etiket(img, "Kaynak: ABD Nükleer Düzenleme Kurulu (NRC)", 960, 960, win(u, S6["iki"] + 0.6, S6["ilk"] + 0.1), 30)
    return img


def s6_inek(v, u):
    t0 = S6["en"]
    S = gun_sahne(0.80, ((0, 1, 0), 12))
    UC.cayir(S, u)
    UC.inek(S, TRS((0.5, 0.1, -2.4), ry(1.25)), u)
    a = fade(u, S6["rad"] - 0.3, S6["rad"] + 0.5)
    if a > 0:
        rng = np.random.default_rng(3)
        for i in range(170):
            y = 5.0 - ((u * 0.55 + rng.uniform(0, 5)) % 5.0)
            S.particle((rng.uniform(-5, 5) + 0.2 * math.sin(u + i), y + 0.1, rng.uniform(-5, 3)), 0.04, (0.98, 0.80, 0.30, 0.85 * a), kind=2)
    cam = path(u, [(t0 - 1, (-3.6, 1.9, 5.6), (0.2, 1.0, -2.0), 44), (S6["rad"], (-1.6, 1.4, 4.2), (0.5, 0.8, -2.0), 44), (S6["coc"] + 1, (0.6, 1.1, 2.7), (1.1, 0.62, -2.2), 44)], near=0.05, far=3000)
    img = ciz(S, cam, u)
    ad(img, "En belirgin etki: çocuklarda", win(u, t0 + 0.4, S6["rad"] + 0.1), 170, 46)
    ad(img, "Radyoaktif iyot → ot → inek", win(u, S6["rad"] + 0.5, S6["coc"] + 0.2), 170, 46)
    return img


def s6_sut(v, u):
    t0 = S6["coc"]
    S = Sahne()
    ic_mekan(S)
    S.shadow_box = ((0, 0.2, 0), 1.0)
    S.sun_dir, S.sun_col = norm((-0.5, 0.6, 0.5)), (1.2, 1.08, 0.9)
    S.amb, S.env, S.exposure = 0.5, 0.4, 0.92
    S.add(BOX, TRS((0, -0.03, 0), s=(2.4, 0.06, 1.2)), UC.AHSAP)
    S.add(BOX, TRS((0, 0.8, -0.9), s=(5, 2.4, 0.05)), Mat(srgb((132, 146, 142)), 0.95, 0.0, pat="boya", scale=0.8))
    UM.sise(S, TRS((-0.16, 0, -0.02)), (228, 224, 212))
    CAM_ = Mat(srgb((170, 190, 200)), 0.3, 0.0, alpha=0.28)
    S.add(CYL, TRS((0.13, 0.055, 0.08), s=(0.036, 0.11, 0.036)), CAM_)
    S.add(CYL, TRS((0.13, 0.042, 0.08), s=(0.033, 0.080, 0.033)), Mat(srgb((226, 222, 210)), 0.7))
    rng = np.random.default_rng(7)
    for i in range(10):
        S.particle((0.13 + rng.uniform(-0.024, 0.024), 0.015 + rng.uniform(0, 0.06), 0.118), 0.004, (0.90, 0.62, 0.15, 0.9), kind=2)
    cam = kc(u, t0 - 1, S6["iyot"] + 1, (0.40, 0.34, 0.72), (0.28, 0.26, 0.56), (0.0, 0.10, 0), fov=40, near=0.02, far=20)
    img = ciz(S, cam, u)
    ad(img, "Radyoaktif iyot → süt", win(u, t0 - 0.3, S6["iyot"] + 1.0), 170, 50)
    return img


def s6_tiroit(v, u):
    t0 = S6["iyot"]
    S = studyo(u)
    UC.tiroit(S, u, 0.9 * sm((u - t0) / 7.0))
    cam = kc(u, t0 - 1, S6["peki"] + 1, (1.8, 2.8, 6.0), (0.0, 2.6, 4.9), (0, 2.4, 0), fov=40, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "Tiroit bezi iyot biriktirir", win(u, t0 + 1.6, S6["kur"] + 0.2), 160, 44)
    ad(img, "≈ 6.000 tiroit kanseri", win(u, S6["kur"] + 1.6, S6["doks"] + 0.2), 160, 50)
    ad(img, "%99 tedavi edildi", win(u, S6["doks"] + 0.6, S6["ikb"] + 0.2), 160, 50, (150, 230, 190))
    ad(img, "2005'e kadar 15 çocuk ve ergen öldü", win(u, S6["ikb"] + 0.4, S6["peki"] + 0.2), 160, 44, WHITE)
    return img


def s6_sayim(v, u):
    """sayim ile tahmin: solda dolu kucuk blok, sagda yalniz cerceve (hesap)."""
    t0 = S6["peki"]
    S = studyo(u)
    S.add(BOX, TRS((0, 0.05, -0.2), s=(9.6, 0.1, 2.6)), TU.CELIK_K)
    K = Mat(srgb((206, 150, 74)), 0.8)
    for i in range(28):
        k = sm((u - t0 - 0.2 - i * 0.03) / 0.5)
        if k > 0:
            S.add(CYL, TRS((-3.4 + (i % 7) * 0.32, 0.1 + 0.21 * k, 0.5 - (i // 7) * 0.40), s=(0.09, 0.42 * k, 0.09)), K)
    q = sm((u - S6["bir"] - 3.0) / 2.6)
    if q > 0.01:
        TL = Mat(srgb((120, 180, 214)), 0.6, 0.0)
        CM = Mat(srgb((110, 170, 206)), 0.5, 0.0, alpha=0.16)
        h = 2.7 * q
        S.add(BOX, TRS((2.4, 0.1 + h / 2, -0.2), s=(2.6, h, 1.6)), CM)
        for sx in (-1, 1):
            for sz in (-1, 1):
                S.add(BOX, TRS((2.4 + sx * 1.3, 0.1 + h / 2, -0.2 + sz * 0.8), s=(0.035, h, 0.035)), TL)
            for y in (0.1, 0.1 + h):
                S.add(BOX, TRS((2.4 + sx * 1.3, y, -0.2), s=(0.035, 0.035, 1.6)), TL)
        for sz in (-1, 1):
            for y in (0.1, 0.1 + h):
                S.add(BOX, TRS((2.4, y, -0.2 + sz * 0.8), s=(2.6, 0.035, 0.035)), TL)
    cam = kc(u, t0 - 1, S6["tir"] + 1, (-2.0, 2.4, 9.6), (0.8, 2.5, 9.0), (0, 1.35, 0), fov=44, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "Uzun vade?", win(u, t0 + 0.1, S6["bir"] + 0.6), 160, 50)
    ad(img, "BM ortak raporu · en çok etkilenen 600.000 kişi", win(u, S6["bir"] + 1.0, S6["say"] + 0.1), 160, 42, WHITE)
    ad(img, "Sayım değil, dozlara dayanan hesap", win(u, S6["say"] + 0.2, S6["tir"] + 0.2), 160, 44)
    p = proj(cam, (-2.4, 0.0, 1.2))
    etiket(img, "Sayım", p[0], p[1] + 50, fade(u, t0 + 1.0, t0 + 1.5), 38, AMBER)
    p = proj(cam, (2.4, 0.0, 1.2))
    etiket(img, "Tahmin: 4.000'e kadar", p[0], p[1] + 50, fade(u, S6["bir"] + 4.0, S6["bir"] + 4.6), 38, (150, 205, 235))
    return img


def s6_sokak(v, u):
    t0 = S6["tir"]
    cam = path(u, [(t0 - 1, (6, 5, 60), (0, 9, -60), 46), (S6["kir"], (4, 14, 40), (0, 10, -80), 46), (S6["tem"] + 1, (0, 24, 24), (0, 8, -90), 46)], far=4000)
    S = gun_sahne(0.86, ((0, 10, -20), 160), aksam=1.0)
    UC.pripyat(S, u, 0.0)
    img = ciz(S, cam, u)
    ad(img, "Diğer kanserler: güçlü bağ gösterilmedi", win(u, t0 + 0.6, S6["yine"] + 0.1), 170, 44)
    ad(img, "2015 çalışması: acil durum çalışanlarında artış", win(u, S6["yine"] + 0.4, S6["kir"] + 0.1), 170, 42)
    ad(img, "5 milyon kişinin çoğu: doğal düzeye yakın doz", win(u, S6["kir"] + 0.4, S6["ort"] + 0.1), 170, 42, WHITE)
    ad(img, "En büyük halk sağlığı sorunu: ruhsal etki", win(u, S6["ort"] + 0.6, S6["tem"] + 0.2), 170, 44)
    return img


def s6_ortu(v, u):
    t0 = S6["tem"]
    k = 0.15 + 0.85 * clamp01((u - t0) / max(1.0, DURS[5] - t0 - 0.5))
    cam = kc(u, t0 - 1, DURS[5] + 2, (300, 110, 330), (250, 96, 300), (80, 34, 0), fov=42, far=9000)
    img = ciz(cer(u, cam, hasar=True, ortu=k), cam, u)
    ad(img, "≈ 600.000 işçi", win(u, t0 + 0.8, S6["bet"] + 0.1), 180, 52)
    ad(img, "İlk örtü: 6 ayda", win(u, S6["bet"] + 0.4, DURS[5] + 1.5), 180, 50)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_ilk), (S6["en"] - 0.4, s6_inek), (S6["coc"] - 0.9, s6_sut), (S6["iyot"] + 1.2, s6_tiroit), (S6["peki"] - 0.4, s6_sayim), (S6["tir"] - 0.4, s6_sokak), (S6["tem"] - 0.4, s6_ortu)], xf=0.7)


# ================================================================= SAHNE 7 · fren yeniden yapildi
S7 = dict(tas=at(6, "Tasarım, buharla"), kar=at(6, "Kararlar, reaktörü"), aja=at(6, "Ajansın grubuna"), fiz=at(6, "reaktörün fiziği"), yap=at(6, "frenin yapısı"), kim=at(6, "kimsenin önceden"), ust=at(6, "Üstelik ekibi"), cun=at(6, "Çünkü frenin"), kaz=at(6, "Kazadan üç"), ote=at(6, "Öteki santrallere"),
          duz=at(6, "Ama düzeltme"), cek=at(6, "Çernobil'deki ekip"), son=at(6, "Kazadan sonra"), cub=at(6, "Çubuklar değişti"), inis=at(6, "İniş süresi"), yir=at(6, "Yirmi dört hızlı"), fre=at(6, "Frenleme payı"), yak=at(6, "Yakıt ve kalp"), sur=at(6, "Sürekli çalışma"), cer=at(6, "Çernobil'in son"),
          dor=at(6, "Dördüncü ünitenin"), ikb=at(6, "İki bin yirmi beşte"), rap=at(6, "Raporun altını"), yani=at(6, "Yani bir şey"), ogr=at(6, "Ve öğrendiğini"), peki=at(6, "Peki reaktör"), sira=at(6, "Sıradaki bölümde"), gor=at(6, "Görüşmek"))


def s7_araba(v, u):
    t = max(0.0, u + 1)
    x = 60 + 9 * t + 0.10 * t * t
    cam = takip(u, x, -1, S7["aja"] + 1, (-20, 8.5, 12), (-8, 5.0, 14), (9, -2.6, 0), 46)
    img = ciz(yokus_sahne(u, x, fade(u, S7["tas"] + 2, S7["tas"] + 2.4)), cam, u)
    ad(img, "Tasarım: buharla hızlanan reaktör, ters fren", win(u, S7["tas"] + 0.4, S7["kar"] + 0.1), 180, 44)
    ad(img, "Kararlar: ikisinin birleştiği köşe", win(u, S7["kar"] + 0.4, S7["aja"] + 0.2), 180, 44, WHITE)
    return img


def s7_uc(v, u):
    """uc etken: uc agirlik ayni kefede."""
    t0 = S7["aja"]
    S = studyo(u)
    ts = (S7["fiz"], S7["yap"], S7["kim"])
    e = 0.15 + 0.28 * sum(fade(u, t + 0.4, t + 1.0) for t in ts)
    p = UC.terazi(S, u, e)
    for i, (t, c) in enumerate(zip(ts, ((196, 120, 60), (92, 128, 156), (120, 112, 142)))):
        k = sm((u - t + 0.1) / 0.6)
        if k > 0:
            S.add(BOX, TRS((p[1][0], p[1][1] + 0.12 + i * 0.21 + 1.0 * (1 - k), 0), ry(0.3 * i), (0.52, 0.19, 0.42)), Mat(srgb(c), 0.7, 0.2, pat="fircali", scale=2.0))
    cam = kc(u, t0 - 1, S7["cun"] + 1, (-1.4, 2.2, 6.2), (-0.2, 2.2, 5.8), (-0.9, 1.5, 0), fov=44, near=0.05, far=60)
    img = ciz(S, cam, u)
    for i, (t, s) in enumerate(zip(ts, ("Reaktörün fiziği", "Frenin yapısı", "İncelenmemiş çalışma durumu"))):
        etiket(img, s, 360, 420 + i * 92, fade(u, t, t + 0.4), 34, AMBER)
    ad(img, "Uyaracak bilgi yolda kayboldu", win(u, S7["ust"] + 0.6, S7["cun"] + 0.2), 170, 46, WHITE)
    return img


def s7_mektup(v, u):
    t0 = S7["cun"]
    cam = path(u, [(t0 - 1, (0.10, 0.52, 0.50), (0, 0.01, 0), 40), (S7["ote"], (0.22, 0.46, 0.56), (0, 0.03, 0), 40), (S7["son"] + 1, (0.34, 0.46, 0.66), (-0.02, 0.10, 0), 40)], near=0.02, far=20)
    img = ciz(masa_sahne(UC.mektup, clamp01((u - S7["ote"] - 0.4) / max(1, S7["cek"] - S7["ote"]))), cam, u)
    ad(img, "1983 · Litvanya: fark edildi", win(u, S7["kaz"] + 0.4, S7["ote"] + 0.2), 170, 50)
    ad(img, "Düzeltme sözü verildi", win(u, S7["ote"] + 1.0, S7["duz"] + 0.1), 170, 46, WHITE)
    ad(img, "Düzeltme yapılmadı", win(u, S7["duz"] + 0.3, S7["cek"] + 0.2), 170, 48)
    ad(img, "Ekip tehlikenin boyutunu bilmiyordu", win(u, S7["cek"] + 0.6, S7["son"] + 0.2), 170, 44, WHITE)
    return img


def s7_cubuk(v, u):
    t0 = S7["son"]
    f = clamp01((u - S7["inis"] - 0.2) / max(2.0, S7["yir"] - S7["inis"] - 0.2))
    k1, k2 = 7.0 * min(1.0, f * 12 / 18), 7.0 * min(1.0, f)
    cam = kc(u, t0 - 1, S7["fre"] + 1, (1.4, 4.4, 12.4), (0.2, 4.2, 11.4), (0, 3.7, 0), fov=46, near=0.05, far=80)
    img = ciz(kanal_sahne(u, 0, iki=(k1, k2)), cam, u)
    a = fade(u, t0 + 0.8, t0 + 1.3)
    for x, s, c in ((-1.9, "Eski", (225, 170, 110)), (1.9, "Yeni", (150, 230, 190))):
        q = proj(cam, (x + (-1.9 if x < 0 else 1.9), 6.0, 0))
        etiket(img, s, q[0], q[1], a, 44, c)
    ad(img, "Alttaki su sütunu kaldırıldı", win(u, S7["cub"] + 0.6, S7["inis"] + 0.1), 150, 46)
    ad(img, "18 sn → 12 sn", win(u, S7["inis"] + 0.3, S7["yir"] + 0.1), 150, 56)
    ad(img, "+24 hızlı çubuk", win(u, S7["yir"] + 0.3, S7["fre"] + 0.2), 150, 54)
    return img


def s7_oda(v, u):
    t0 = S7["fre"]
    cam = kc(u, t0 - 1, S7["yak"] + 1, (2.4, 1.9, 3.6), (0.8, 1.75, 2.2), (0, 1.45, -2.4), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u), cam, u)
    ad(img, "Frenleme payı artık sayıyla ekranda", win(u, t0 + 0.3, S7["yak"] + 0.2), 180, 46)
    return img


def s7_kalp(v, u):
    t0 = S7["yak"]
    cam = kc(u, t0 - 1, S7["cer"] + 1, (-5, 6.2, 17), (-1.4, 5.0, 13), (0, 3.9, 0), fov=46, near=0.05, far=120)
    img = ciz(kalp_sahne(u, k=2.6, buhar=0.3 - 0.12 * fade(u, t0, S7["sur"]), kor=0.2), cam, u)
    ad(img, "Buharın etkisi azaltıldı", win(u, t0 + 0.4, S7["sur"] + 0.1), 170, 46)
    ad(img, "Alt sınır: 700 MW", win(u, S7["sur"] + 0.4, S7["cer"] + 0.2), 170, 50)
    return img


def s7_kemer(v, u):
    t0 = S7["cer"]
    k = sm((u - t0 + 0.5) / max(2.0, S7["dor"] - t0 + 3.0))
    cam = kc(u, t0 - 1, S7["rap"] + 1, (-250, 140, 500), (-90, 96, 440), (60, 42, 0), fov=42, far=9000)
    img = ciz(cer(u, cam, kemer=max(0.02, k), baca=False, hasar=True, ortu=1.0), cam, u)
    ad(img, "Son reaktör: 2000'de kapandı", win(u, t0 + 0.4, S7["dor"] + 0.1), 180, 46)
    ad(img, "Bugün: çelik kemer", win(u, S7["dor"] + 0.6, S7["ikb"] + 0.1), 180, 50)
    ad(img, "2025: saldırıda hasar gördü · onarım gerekiyor", win(u, S7["ikb"] + 0.5, S7["rap"] + 0.2), 180, 42, WHITE)
    return img


def s7_kultur(v, u):
    t0 = S7["rap"]
    cam = kc(u, t0 - 1, S7["peki"] + 1, (3.6, 2.0, 5.0), (1.6, 1.8, 3.8), (0, 1.35, -2.0), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u), cam, u)
    cardl(img, ["Güvenlik kültürü"], 960, 200, win(u, t0 + 1.2, S7["yani"] + 0.1), 62, amber=True)
    ad(img, "Tuhaf görünüyorsa: dur", win(u, S7["yani"] + 0.4, S7["ogr"] + 0.1), 190, 50)
    ad(img, "Öğrendiğini herkese anlat", win(u, S7["ogr"] + 0.3, S7["peki"] + 0.2), 190, 50)
    return img


def s7_deniz(v, u):
    t0 = S7["peki"]
    cam = kc(u, t0 - 1, DURS[6] + 14, (60, 26, 190), (-60, 44, 260), (0, 14, -90), fov=44, far=9000)
    img = ciz(kiyi_santral(u), cam, u)
    ad(img, "Ya tehlike denizden gelirse?", win(u, t0 + 1.6, S7["sira"] + 0.1), 190, 50)
    cardl(img, ["Sıradaki bölüm: Fukuşima"], 960, 200, win(u, S7["sira"] + 0.4, S7["gor"] + 0.4), 56, amber=True)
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
    label(img, "BÖLÜM 13: FUKUŞİMA", X, 285, a * fade(q, 0.3, 0.9), 56, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 360, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    cizgi(img, (X - 300, 440), (X + 300, 440), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 510, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("IAEA INSAG-7 raporu", "ABD Nükleer Düzenleme Kurulu (NRC)", "Uluslararası Atom Enerjisi Ajansı (IAEA)")):
        label(img, r, X, 575 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Sence hangisi daha ağır bastı?", X, 755, a * fade(q, 1.6, 2.2), 32, WHITE, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 855 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_araba), (S7["aja"] - 0.4, s7_uc), (S7["cun"] - 0.4, s7_mektup), (S7["son"] - 0.4, s7_cubuk), (S7["fre"] - 0.4, s7_oda), (S7["yak"] - 0.4, s7_kalp), (S7["cer"] - 0.4, s7_kemer), (S7["rap"] - 0.4, s7_kultur), (S7["peki"] - 0.4, s7_deniz)], xf=0.7)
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
    m = importlib.import_module("bolum12")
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
