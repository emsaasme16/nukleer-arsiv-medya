#!/usr/bin/env python3
"""Bolum 11: Three Mile Island (1979)  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-11'
  python bolum11.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum11.py render_aralik K0 K1 cikis.mp4
  python bolum11.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-11/cizim/cues.json.
Senaryo: bolum-11/senaryo.md. Yeni modeller: modeller/turler.py (kaynar su kabi, agir su tanki, grafit, kure yatak, sodyum kabi, kucuk modul, yuzer santral, motor, kamyon). Eski: modeller/yakit_yolu.py (kamp atesi, havuz, kuru kap, saha, derin depo). Eski: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b11"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-11", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 11"
SENARYO = os.path.join(ROOT, "bolum-11", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-11", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


# ================================================================= Bolum 11 ortak
import tmi as TM
import uc_mil as UM
import lisans as LI


def kap_su2(*a, **k):
    return UM.kesik_dip(TM.kap_su(*a, **k))


def kc(u, a, b, e0, e1, g0, g1=None, fov=46, **kw):
    """a..b arasinda e0'dan e1'e yavas, surekli kamera."""
    s = clamp01((u - a) / max(0.1, b - a))
    s = 0.6 * s + 0.4 * sm(s)
    g1 = g0 if g1 is None else g1
    m = lambda p, q: tuple(np.asarray(p, float) * (1 - s) + np.asarray(q, float) * s)
    return Cam(m(e0, e1), m(g0, g1), fov=fov, **kw)


def ada_sahne(u, gunduz_=False, evler=True, buhar=(1, 1), aksam=0.0):
    S = Sahne()
    if gunduz_:
        gunduz(S)
        S.sun_dir = norm((-0.55, 0.42, 0.55))
        S.exposure = 0.78
        if aksam > 0:
            S.sun_dir = norm((0.80, 0.16, -0.42))
            S.sun_col = (2.3, 1.45, 0.88)
            S.sky_hor = (0.86, 0.62, 0.46)
            S.exposure = 0.88
    else:
        gece(S)
        S.exposure = 1.7
    UM.ada(S, u, gece_=not gunduz_, lit=0.0 if gunduz_ else 1.0, evler=evler, buhar=buhar)
    S.shadow_box = ((0, 15, 40), 300)
    return S


def oda_sahne(u, alarm=0.0, isik=1.0):
    return GV.kontrol_odasi(u, alarm, isik)


def pwr_kap(u, ins=0.0, g=0.12, poz=1.3):
    S = kab_sahne(u, ins=ins, g=g)
    S.exposure = poz
    return S


def pzr_sahne(u, seviye, kaynama=0.5):
    S = ic_sahne(9, (0, 5, 0), -4.0)
    B.basinclandirici_kesit(S, E4, t=u, seviye=seviye, kaynama=kaynama)
    S.add(("pzr_etek11", lambda: m_lathe([(1.0, -4.0), (1.0, -0.6)], 48)), E4, TU.CELIK_K)
    m_isik(S, ((-4, 9, 8), 20, 0.95), ((4, 2, 7), 14, 0.6))
    return S


def mutfak_sahne(u, su=0.6, kopuk=0.0, kapak=0.0, alev=1.0, buhar=0.4, kayna=1.0):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.02, 0.018, 0.02)
    S.sun_dir = norm((-0.42, 0.78, 0.46))
    S.sun_col = (1.05, 0.80, 0.56)
    S.amb, S.env = 0.42, 0.34
    S.exposure = 1.05
    S.shadow_box = ((0.0, 1.0, 0), 0.8)
    S.bloom, S.bloom_th = 0.22, 1.6
    S.parca_maskesiz = True
    MKT.mutfak(S, pencere=0.10)
    S.light((0.45, 1.75, 0.55), 2.2, (1.0, 0.84, 0.62), 0.9)
    MKT.ocak(S, TRS((0, 0.9, 0)), alev=0.0)
    if alev > 0:                                              # tencere tabaninin altinda kalan alcak alev halkasi
        S.add(("b11_alev", lambda: m_torus(1.0, 0.09, 64, 8)), TRS((0, 0.926, 0), s=(0.086, 0.085, 0.086)), MKT.ALEV.but(emi=tuple(c * 0.8 * alev for c in MKT.ALEV.emi)))
        S.light((0, 0.94, 0.16), 0.42, (0.45, 0.6, 1.0), 0.45 * alev)
    UM.tencere_cam(S, TRS((0.0, 0.949, 0.0)), u, su, kopuk, kapak, kayna)
    if buhar > 0:
        GV.buhar_yumusak(S, (0.02, 1.085, 0.0), u, buhar, r=0.05 + 0.05 * kapak)
    return S


def ad(img, txt, a, y=190, size=46, col=AMBER):
    etiket(img, txt, 960, y, a, size, col)


# ================================================================= SAHNE 1 · Sabahin dordu
D1_ = DURS[0]
S1 = dict(ulke=at(0, "Amerika'nın Pensilvanya"), oda=at(0, "Kontrol odasında"), iki=at(0, "İkinci ünite"), alarm=at(0, "Sonra bir"), tur=at(0, "Santralin nükleer"), ilk=at(0, "İlk bakışta"),
          oysa=at(0, "Oysa birkaç"), burasi=at(0, "Burası Tri"), amer=at(0, "Amerikan Nükleer"), ama=at(0, "Ama aynı"), disari=at(0, "Dışarı çıkan"), yan=at(0, "Bir yanda"), obur=at(0, "Öbür yanda"),
          cevap=at(0, "Cevap için"), her=at(0, "Ve her"))


def s1_gece(v, u):
    cam = path(u, [(-2, (-70, 26, 330), (-10, 26, 0), 44), (S1["ulke"], (-52, 21, 312), (-4, 27, 0), 43), (S1["oda"] + 1, (-10, 30, 282), (6, 28, 0), 42)], far=9000)
    img = ciz(ada_sahne(u), cam, u)
    cardl(img, ["28 Mart 1979 · 04.00"], 960, 210, win(u, 0.8, S1["ulke"] + 2.2), 58, amber=True)
    ad(img, "Pensilvanya, ABD", win(u, S1["ulke"] + 2.4, S1["oda"] + 0.2), 200, 44, WHITE)
    return img


def s1_oda(v, u):
    al = fade(u, S1["alarm"], S1["alarm"] + 0.5) * (0.5 + 0.5 * fade(u, S1["alarm"] + 2.0, S1["alarm"] + 2.6))
    if u < S1["alarm"] - 0.3:
        cam = kc(u, S1["oda"] - 1, S1["alarm"] + 1, (3.2, 2.0, 4.6), (1.4, 1.8, 3.6), (0, 1.4, -2.2), fov=54, near=0.05, far=80)
    else:
        cam = kc(u, S1["alarm"] - 1, S1["tur"] + 1, (-2.4, 1.8, 1.6), (-1.8, 1.75, 0.6), (0.7, 1.55, -3.2), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u, al), cam, u)
    ad(img, "2. ünite · yaklaşık 1 yaşında", win(u, S1["iki"], S1["alarm"] - 0.2), 190, 42, WHITE)
    return img


T_DUR = S1["tur"] + 2.6


def _don(u, t0, sure, w=2.4):
    """hizi t0'dan sonra sure icinde sifira inen donme acisi (integral)."""
    x = max(0.0, min(u - t0, sure))
    return w * (min(u, t0) + x - x * x / (2 * sure))


def s1_pompa(v, u):
    k = 1 - fade(u, T_DUR, T_DUR + 3.0)
    S = AC.pompa_odasi(_don(u, T_DUR, 3.0, 1.0), iki_calisir=True)
    cam = kc(u, S1["tur"] - 1, S1["oysa"] + 1, (9.2, 5.0, 10.8), (6.2, 3.4, 8.6), (0.4, 1.8, 0.2), fov=46, near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "Santralin nükleer olmayan tarafı", win(u, S1["tur"] + 0.2, T_DUR + 0.4), 190, 44)
    ad(img, "Su pompaları durdu", win(u, T_DUR + 1.0, S1["oysa"] + 0.1), 190, 50)
    return img


def s1_kalp(v, u):
    t0 = S1["oysa"]
    cam = kc(u, t0 - 1, S1["burasi"] + 1, (2.6, 6.8, 13.6), (1.4, 5.6, 10.6), (0, 4.2, 0), fov=46, near=0.05, far=120)
    k = sm((u - t0 - 0.8) / 4.0)
    return ciz(kap_su2(u, 1.0 - 0.75 * k, 0.75 * k, 0.8 * sm((u - t0 - 2.4) / 3.0)), cam, u)


def s1_ada(v, u):
    t0 = S1["burasi"]
    cam = kc(u, t0 - 1, S1["ama"] + 1, (150, 60, 250), (60, 74, 262), (30, 24, -20), (10, 26, -20), fov=42, far=9000)
    img = ciz(ada_sahne(u), cam, u)
    cardl(img, ["Three Mile Island · 2. ünite"], 960, 210, win(u, t0 + 0.4, S1["amer"] + 0.4), 56, amber=True)
    ad(img, "ABD ticari santral tarihinin en ciddi kazası", win(u, S1["amer"] + 1.2, S1["ama"] + 0.2), 200, 44)
    return img


def s1_gun(v, u):
    t0 = S1["ama"]
    cam = kc(u, t0 - 1, S1["yan"] + 1, (-190, 34, 300), (-120, 26, 290), (0, 26, -10), fov=42, far=9000)
    img = ciz(ada_sahne(u, True), cam, u)
    ad(img, "Saptanabilir sağlık etkisi yok", win(u, S1["disari"] + 2.0, S1["yan"]), 200, 48)
    etiket(img, "Kaynak: ABD Nükleer Düzenleme Kurulu (NRC)", 960, 322, win(u, S1["disari"] + 2.6, S1["yan"]), 32)
    return img


def s1_iki(v, u):
    """solda eriyen kalp, sagda sessiz kasaba: iki goruntu yan yana."""
    t0 = S1["yan"]
    c1 = kc(u, t0 - 1, S1["cevap"] + 1, (0.6, 5.0, 11.5), (0.2, 4.6, 10.2), (0, 3.6, 0), fov=50, near=0.05, far=120)
    a = ciz(kap_su2(u, 0.25, 0.75, 0.9), c1, u)
    c2 = kc(u, t0 - 1, S1["cevap"] + 1, (-20, 12, 296), (-6, 13, 290), (0, 22, 0), fov=50, far=9000)
    b = ciz(ada_sahne(u, True), c2, u)
    W = a.shape[1]
    q = W // 4
    img = a.copy()
    img[:, :W // 2] = a[:, q:q + W // 2]
    k = fade(u, S1["obur"] - 0.3, S1["obur"] + 0.4)
    r = b[:, q:q + W // 2].astype(np.float32) * (0.25 + 0.75 * k)
    img[:, W // 2:] = r.astype(np.uint8)
    img[:, W // 2 - 4:W // 2 + 4] = (12, 18, 28)
    etiket(img, "Kalbi eriyen reaktör", 480, 880, win(u, t0 + 0.3, S1["cevap"]), 42, AMBER)
    etiket(img, "Saptanamayan etki", 1440, 880, win(u, S1["obur"] + 0.3, S1["cevap"]), 42, AMBER)
    return img


def s1_vana(v, u):
    t0 = S1["cevap"]
    cam = kc(u, t0 - 1, D1_ + 1.5, (3.4, 2.4, 11.0), (0.8, 1.6, 7.6), (0.9, 1.1, 0), fov=48, near=0.05, far=80)
    img = ciz(TM.vana_sahne(u, 0.9, 1.0), cam, u)
    cardl(img, ["Bir vana açık kalınca", "ne oldu?"], 960, 225, fade(u, S1["her"] + 1.6, S1["her"] + 2.2), 54, amber=True)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_gece), (S1["oda"] - 0.4, s1_oda), (S1["tur"] - 0.4, s1_pompa), (S1["oysa"] - 0.4, s1_kalp), (S1["burasi"] - 0.4, s1_ada), (S1["ama"] - 0.4, s1_gun),
                     (S1["yan"] - 0.4, s1_iki), (S1["cevap"] - 0.4, s1_vana)], xf=0.8)


# ================================================================= SAHNE 2 · Ilk dokuz saniye
D2_ = DURS[1]
S2 = dict(bas=at(1, "Basınçlı su"), bir=at(1, "Birincisi reaktörün"), iki=at(1, "İkincisi bu"), osabah=at(1, "O sabah"), yedek=at(1, "Yedek pompalar"), ama=at(1, "Ama onların"), ust=at(1, "Üstelik bu"),
          isi=at(1, "Isıyı alacak"), isinan=at(1, "Isınan su"), bunun=at(1, "Bunun için"), onu=at(1, "Onu ocaktaki"), ice=at(1, "İçeride basınç"), sonra=at(1, "sonra kapak"), vana=at(1, "Vana dört"),
          dok=at(1, "Dokuzuncu saniyede"), zin=at(1, "zincirleme tepkime"), dik=at(1, "Dikkat et"), bdus=at(1, "Basınç da"), hik=at(1, "Hikaye burada"), simdi=at(1, "Şimdi vananın"), kapan=at(1, "Kapanmadı"))


def s2_devre(v, u):
    S = devre_sahne(u, akis=0.0, kap_cut=1.0)
    devre_akis_b(S, u)
    cam = path(u, [(-2, (10, 14, 34), (0, 8.0, 0), 44), (S2["bir"], (-3, 13, 30), (0, 7.4, 0), 44), (S2["iki"] + 1, (-9, 14, 29), (0, 7.2, 0), 44)], far=300)
    img = ciz(S, cam, u)
    ad(img, "1. devre: ısıyı kalpten alır", win(u, S2["bir"] + 0.2, S2["iki"] + 0.1), 200, 46)
    return img


def _uretec(u, akis_=1.0, kayna=1.0):
    S = Sahne()
    ortam_ic(S, r=13.0, c=(0, 9, 0))
    B.buhar_ureteci_kesit(S, E4, t=u, akis=akis_, kaynama=kayna, ayirici_don=1.0, sicak=1.0, ust=True)
    zemin(S, -6.0)
    m_isik(S, ((0, 5.0, 4.0), 9.0, 1.0), ((0, 15.0, 4.0), 9.0, 0.9))
    return S


def s2_uretec(v, u):
    cam = kc(u, S2["iki"] - 1, S2["osabah"] + 1, (3.2, 6.4, 10.4), (4.6, 10.6, 15.0), (0.4, 5.0, -0.5), (0.4, 8.4, -0.5), fov=43, near=0.05, far=200)
    img = ciz(_uretec(u), cam, u)
    ad(img, "2. devre: buhar olur, türbini çevirir", win(u, S2["iki"] + 0.2, S2["osabah"] + 0.2), 200, 46)
    return img


def s2_pompa(v, u):
    cam = kc(u, S2["osabah"] - 1, S2["yedek"] + 1.4, (-7.4, 3.6, 9.2), (-5.6, 3.0, 7.6), (0.2, 1.7, 0.2), fov=46, near=0.05, far=120)
    img = ciz(AC.pompa_odasi(0.0, iki_calisir=True), cam, u)
    ad(img, "2. devreye su basan pompalar: durdu", win(u, S2["osabah"] + 0.2, S2["yedek"] + 0.1), 190, 44)
    return img


def s2_yedek(v, u):
    cam = kc(u, S2["yedek"] - 1, S2["ust"] + 1, (3.6, 3.8, 10.4), (1.0, 3.2, 8.0), (0.0, 1.3, 0), fov=50, near=0.05, far=60)
    img = ciz(TM.su_hatti(0.3 + 0.02 * u, -0.14, 0.4), cam, u)
    ad(img, "Yedek hat", win(u, S2["yedek"] + 0.2, S2["ama"] + 0.1), 190, 46)
    ad(img, "Yedek hat: vanası kapalı kalmıştı", win(u, S2["ama"] + 0.6, S2["ust"] + 0.1), 190, 46)
    return img


def s2_kuru(v, u):
    k = 1 - 0.95 * sm((u - S2["ust"] - 1.0) / 6.0)
    cam = kc(u, S2["ust"] - 1, S2["isi"] + 1, (-3.6, 7.4, 11.6), (-2.4, 6.2, 9.6), (0.2, 5.6, -0.5), fov=44, near=0.05, far=200)
    img = ciz(_uretec(u, 1.0, k), cam, u)
    ad(img, "Az su tutan buhar üreteci çabuk kurur", win(u, S2["ust"] + 1.0, S2["isi"] + 0.1), 200, 44)
    return img


def s2_isinma(v, u):
    t0 = S2["isi"]
    cam = kc(u, t0 - 1, S2["bunun"] + 1, (3.4, 6.4, 13.4), (1.6, 5.4, 11.0), (0.3, 4.6, 0), fov=46, near=0.05, far=200)
    img = ciz(pwr_kap(u, g=0.12 + 0.05 * sm((u - t0) / 5)), cam, u)
    k = sm((u - S2["isinan"]) / 3.4)
    a = win(u, t0 + 0.4, S2["bunun"] + 0.1)
    guc_cubugu(img, 1500, 330, 380, 0.45 + 0.15 * sm((u - t0) / 4), a, "SICAKLIK")
    guc_cubugu(img, 1690, 330, 380, 0.45 + 0.42 * k, a, "BASINÇ")
    return img


def s2_tepe(v, u):
    """birincil devrede basinclandirici ve tepesindeki vana hatti."""
    t0 = S2["bunun"]
    P0 = np.array(B.PZR_P)
    S = devre_sahne(u, akis=0.4)
    c = P0 + np.array([0, 9.5, 0])
    e = P0 + np.array([2.0, 17.0, 17.0])
    cam = kc(u, t0 - 1, S2["onu"] + 1, tuple(e + np.array([3, 3, 7])), tuple(e), tuple(P0 + np.array([0, 6, 0])), tuple(c), fov=46, near=0.1, far=300)
    img = ciz(S, cam, u)
    p = proj(cam, tuple(P0 + np.array([0, 12.4, 0])))
    a = win(u, t0 + 2.6, S2["onu"] + 0.1)
    if 0 < p[0] < 1920:
        cizgi(img, p, (p[0] + 230, p[1] - 90), a, AMBER, 4)
        etiket(img, "Tahliye vanası", p[0] + 400, p[1] - 100, a, 42, AMBER)
    q = proj(cam, tuple(P0 + np.array([1.2, 4.5, 0])))
    etiket(img, "Basınçlandırıcı", q[0] + 250, q[1], win(u, t0 + 1.4, S2["onu"] + 0.1), 40)
    return img


def s2_tencere(v, u):
    k = sm((u - S2["ice"] - 0.8) / 1.0) * (1 - sm((u - S2["sonra"] - 0.2) / 0.8))
    cam = kc(u, S2["onu"] - 1, S2["vana"] + 1, (0.34, 1.32, 0.92), (0.20, 1.20, 0.72), (0.0, 1.04, 0), fov=34, near=0.03, far=20, aperture=0.003)
    img = ciz(mutfak_sahne(u, 0.55, 0.0, k * (0.85 + 0.15 * math.sin(u * 17)), 1.0, 0.15 + 0.9 * k), cam, u)
    ad(img, "Basınç artar: kapak aralanır", win(u, S2["ice"] + 0.4, S2["sonra"] + 0.1), 170, 42)
    ad(img, "Basınç düşer: kapak oturur", win(u, S2["sonra"] + 0.3, S2["vana"] + 0.2), 170, 42)
    return img


def s2_ac(v, u):
    t0 = S2["vana"]
    k = sm((u - t0 - 0.9) / 0.7)
    cam = kc(u, t0 - 1, S2["dok"] + 1, (-1.4, 1.8, 9.4), (0.4, 1.5, 7.6), (0.6, 1.0, 0), fov=48, near=0.05, far=80)
    img = ciz(TM.vana_sahne(u, k, 0.35 + 0.65 * k), cam, u)
    cardl(img, ["4. saniye: vana açıldı"], 960, 190, win(u, t0 + 0.9, S2["dok"] + 0.1), 54, amber=True)
    return img


def s2_cubuk(v, u):
    t0 = S2["dok"]
    ins = sm((u - t0 - 0.8) / 1.6)
    cam = kc(u, t0 - 1, S2["dik"] + 1, (3.6, 8.4, 13.6), (2.2, 6.6, 11.4), (0.2, 5.6, 0), (0.2, 4.6, 0), fov=46, near=0.05, far=200)
    img = ciz(pwr_kap(u, ins=ins, g=0.14 * (1 - 0.75 * sm((u - t0 - 1.6) / 2.0))), cam, u)
    cardl(img, ["9. saniye: reaktör durdu"], 960, 190, win(u, t0 + 1.0, S2["dik"] + 0.1), 54, amber=True)
    return img


def s2_dikkat(v, u):
    t0 = S2["dik"]
    cam = kc(u, t0 - 1, S2["hik"] + 1, (2.6, 1.9, 3.8), (0.6, 1.8, 2.8), (-0.2, 1.5, -2.8), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u, 0.7), cam, u)
    a = win(u, t0 + 1.0, S2["hik"] + 0.1)
    kutu(img, 640, 170, 1280, 420, a * fade(u, t0 + 2.4, t0 + 2.8), op=0.76)
    for i, (s, tt) in enumerate((("Reaktör: kapandı", t0 + 2.8), ("Basınç: düşüyor", S2["bdus"]))):
        yazi_sol(img, s, 700, 245 + i * 95, a * fade(u, tt, tt + 0.4), 50, WHITE, F_B)
    return img


def s2_son(v, u):
    t0 = S2["hik"]
    if u < S2["simdi"] - 0.3:
        cam = kc(u, t0 - 1, S2["simdi"] + 1, (-150, 44, 270), (-90, 36, 256), (0, 26, -10), fov=42, far=9000)
        return ciz(ada_sahne(u), cam, u)
    cam = kc(u, S2["simdi"] - 1, D2_ + 1.5, (0.8, 1.6, 7.8), (0.3, 1.1, 5.6), (0.5, 1.0, 0), (0.3, 0.75, 0), fov=46, near=0.05, far=80)
    k = 1.0 - 0.22 * sm((u - S2["simdi"] - 0.6) / 0.8)
    img = ciz(TM.vana_sahne(u, k, 1.0, titre=fade(u, S2["simdi"] + 1.0, S2["simdi"] + 1.4) * (1 - fade(u, S2["kapan"] - 0.4, S2["kapan"]))), cam, u)
    cardl(img, ["Vana kapanmadı"], 960, 190, fade(u, S2["kapan"] - 0.1, S2["kapan"] + 0.4), 60, amber=True)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_devre), (S2["iki"] - 0.4, s2_uretec), (S2["osabah"] - 0.4, s2_pompa), (S2["yedek"] - 0.4, s2_yedek), (S2["ust"] - 0.4, s2_kuru), (S2["isi"] - 0.4, s2_isinma), (S2["bunun"] - 0.4, s2_tepe),
                     (S2["onu"] - 0.4, s2_tencere), (S2["vana"] - 0.3, s2_ac), (S2["dok"] - 0.3, s2_cubuk), (S2["dik"] - 0.4, s2_dikkat), (S2["hik"] - 0.4, s2_son), (S2["simdi"] - 0.3, s2_son)], xf=0.7)


# ================================================================= SAHNE 3 · Yaniltan gosterge
D3_ = DURS[2]
S3 = dict(tah=at(2, "Tahliye vanasının"), kap=at(2, "Kapalı."), oysa=at(2, "Oysa vana"), kacan=at(2, "Kaçan su"), tas=at(2, "Tank taşıyor"), su=at(2, "binanın tabanına"), yani=at(2, "Yani reaktör"), peki=at(2, "Peki suyun"),
          kabin=at(2, "Reaktör kabındaki"), cunku=at(2, "Çünkü normal"), oper=at(2, "Operatörler bunun"), orada=at(2, "Orada yeterince"), veo=at(2, "Ve o gösterge"), kay=at(2, "Kaynayıp kabaran"),
          kopuk=at(2, "Köpük kapağa"), amai=at(2, "Ama içindeki"), osabah=at(2, "O sabah"), bas=at(2, "Basınç düşünce"), gos=at(2, "Gösterge, su"), kalp=at(2, "Kalp ise"))


def s3_oda(v, u):
    cam = path(u, [(-2, (3.4, 2.0, 4.8), (0, 1.4, -2.0), 54), (S3["tah"] + 1, (0.4, 1.75, 1.0), (0.2, 1.6, -3.2), 52)], near=0.05, far=80)
    return ciz(oda_sahne(u, 1.0), cam, u)


def s3_gost(v, u):
    t0 = S3["tah"]
    cam = kc(u, t0 - 1, S3["oysa"] + 1, (0.7, 1.7, 3.0), (0.15, 1.55, 2.2), (0.0, 1.55, 0), fov=44, near=0.05, far=40)
    img = ciz(TM.gosterge(u, "kapali", 1.0), cam, u)
    _lamba_ad(img, cam, fade(u, t0 + 0.8, t0 + 1.2), "kapali")
    cardl(img, ["Gösterge: KAPALI"], 960, 880, win(u, S3["kap"], S3["oysa"] + 0.2), 56, amber=True)
    return img


def _lamba_ad(img, cam, a, yanan):
    for p, s, k in ((TM.P_KAPALI, "KAPALI", "kapali"), (TM.P_ACIK, "AÇIK", "acik")):
        q = proj(cam, (p[0], 1.32, 0.07))
        label(img, s, q[0], q[1], a, 40, WHITE if k == yanan else MUTED, F_XB)


def s3_gercek(v, u):
    t0 = S3["oysa"]
    cam = kc(u, t0 - 1, S3["kacan"] + 1, (3.8, 2.2, 9.8), (1.8, 1.6, 7.8), (1.2, 1.1, 0), fov=48, near=0.05, far=80)
    img = ciz(TM.vana_sahne(u, 0.8, 1.0), cam, u)
    cardl(img, ["Gerçek: AÇIK"], 960, 190, win(u, t0 + 0.2, S3["kacan"] + 0.1), 56, amber=True)
    return img


def tank_sahne(u, dol=0.0, patla=0.0, su_h=0.0):
    """koruma kabi ici: tahliye tanki, dolan ve tasan su, tabanda biriken su."""
    S = AC.kabin(u, hiz=0.3, akis_on=0.0, su_h=su_h)
    T0 = np.array(B.TANK_P)
    yol = np.array(B.yumusak_yol(np.array(B.tahliye_yolu()), 1.0))
    for i in range(26):
        S.particle(tuple(B.yol_noktasi(yol, (u * 0.16 + i / 26) % 1.0) + np.array([0.0, 0.0, 0.0])), 0.42, (0.92, 0.95, 1.0, 0.5), kind=1, seed=i, rot=i)
    if patla > 0.01:
        rng = np.random.default_rng(6)
        yon = norm(np.array([-T0[0], 0, -T0[2]]))
        for i in range(190):
            f = (u * rng.uniform(0.55, 0.9) + rng.uniform()) % 1.0
            d = yon * (1.4 + 3.6 * f) + np.array([rng.normal(0, 0.55) * f, 0.9 + 3.4 * f - 6.2 * f * f, rng.normal(0, 0.55) * f])
            S.particle(tuple(T0 + d), 0.10 + 0.32 * f, (0.80, 0.90, 1.0, 0.38 * patla * (1 - f) ** 0.6), kind=1, seed=i, rot=i + u)
    S.light(tuple(T0 + np.array([-2.0, 5.0, 3.0])), 12.0, (0.95, 0.97, 1.0), 1.0)
    return S


def _tank_cam(u, a, b):
    T0 = np.array(B.TANK_P)
    ang = math.atan2(T0[2], T0[0])
    R = float(np.hypot(T0[0], T0[2]))
    e = lambda da, r, y: (math.cos(ang + da) * r, y, math.sin(ang + da) * r)
    return kc(u, a, b, e(0.62, R + 4.4, T0[1] + 6.0), e(0.42, R + 4.6, T0[1] + 4.2), tuple(T0 * np.array([0.9, 1, 0.9])), tuple(T0 * np.array([0.82, 0.9, 0.82])), fov=54, near=0.1, far=200)


def s3_tank(v, u):
    t0 = S3["kacan"]
    p = sm((u - S3["tas"] - 1.0) / 0.6)
    img = ciz(tank_sahne(u, 0, p, 0.32 * sm((u - S3["su"]) / 5.0)), _tank_cam(u, t0 - 1, S3["yani"] + 1), u)
    ad(img, "Toplama tankı doluyor", win(u, t0 + 0.4, S3["tas"] + 0.2), 190, 44)
    ad(img, "Emniyet diski patlıyor", win(u, S3["tas"] + 0.8, S3["su"] + 0.2), 190, 44)
    ad(img, "Su, binanın tabanına akıyor", win(u, S3["su"] + 0.4, S3["yani"] + 0.1), 190, 44)
    return img


def s3_farkinda(v, u):
    t0 = S3["yani"]
    cam = kc(u, t0 - 1, S3["kabin"] + 1, (-3.0, 1.8, 2.4), (-1.6, 1.7, 1.2), (0.8, 1.5, -2.8), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u, 0.9), cam, u)
    ad(img, "Su azalıyor. Odadaki kimse bilmiyor.", win(u, t0 + 0.6, S3["peki"] + 0.1), 190, 44)
    return img


def s3_kap(v, u):
    t0 = S3["kabin"]
    k = 0.0
    cam = kc(u, t0 - 1, S3["oper"] + 1, (3.2, 7.4, 13.8), (1.4, 6.2, 11.6), (0.8, 4.6, 0), fov=46, near=0.05, far=120)
    img = ciz(kap_su2(u, 1.0, 0.0), cam, u)
    ad(img, "Kabın su seviyesi göstergesi yok", win(u, t0 + 0.6, S3["cunku"] + 0.2), 170, 46)
    ad(img, "Normalde hep dolu: gerek duyulmamıştı", win(u, S3["cunku"] + 0.4, S3["oper"] + 0.1), 170, 44)
    return img


def s3_pzr(v, u):
    t0 = S3["oper"]
    k = sm((u - S3["veo"] + 0.8) / 3.5)
    lev = 0.52 + 0.34 * k
    cam = kc(u, t0 - 1, S3["kay"] + 1, (4.4, 7.0, 15.4), (2.6, 6.6, 12.8), (1.6, 5.4, 0), fov=46, near=0.05, far=120)
    img = ciz(pzr_sahne(u, lev, 0.35 + 0.65 * k), cam, u)
    ad(img, "Bakılan yer: basınçlandırıcıdaki seviye", win(u, t0 + 0.4, S3["orada"] + 0.1), 170, 44)
    ad(img, "Varsayım: burada su varsa kalp de suyla kaplı", win(u, S3["orada"] + 0.4, S3["veo"] + 0.1), 170, 42)
    guc_cubugu(img, 1600, 330, 400, lev, win(u, t0 + 0.8, S3["kay"] + 0.1), "SEVİYE")
    return img


def s3_kopuk(v, u):
    t0 = S3["kay"]
    k = sm((u - t0 - 0.8) / 2.6)
    su = 0.62 - 0.38 * sm((u - S3["kopuk"] - 0.6) / (S3["osabah"] - S3["kopuk"]))
    cam = kc(u, t0 - 1, S3["osabah"] + 1, (0.30, 1.18, 0.82), (0.12, 1.10, 0.62), (0.0, 1.02, 0), fov=32, near=0.03, far=20, aperture=0.002)
    img = ciz(mutfak_sahne(u, su, k, 0.12, 1.0, 0.35), cam, u)
    ad(img, "Tencere dolu görünüyor", win(u, S3["kopuk"], S3["amai"] + 0.1), 170, 44)
    ad(img, "Oysa içindeki su azalıyor", win(u, S3["amai"] + 0.3, S3["osabah"] + 0.1), 170, 44)
    return img


def s3_yan(v, u):
    """solda yukselen basinclandirici, sagda su kaybeden kap."""
    t0 = S3["osabah"]
    k = sm((u - S3["bas"]) / 6.0)
    c1 = kc(u, t0 - 1, D3_ + 1, (2.6, 6.6, 16.6), (1.8, 6.4, 15.4), (0, 5.4, 0), fov=48, near=0.05, far=120)
    a = ciz(pzr_sahne(u, 0.60 + 0.30 * k, 1.0), c1, u)
    c2 = kc(u, t0 - 1, D3_ + 1, (0.8, 6.0, 14.8), (0.4, 5.6, 13.6), (0, 4.2, 0), fov=48, near=0.05, far=120)
    lv = 1.0 - 0.42 * k - 0.20 * sm((u - S3["kalp"]) / 3.0)
    b = ciz(kap_su2(u, lv, 0.10 * fade(u, S3["kalp"], S3["kalp"] + 2)), c2, u)
    W = a.shape[1]
    q = W // 4
    img = np.concatenate([a[:, q:q + W // 2], b[:, q:q + W // 2]], 1)
    img[:, W // 2 - 4:W // 2 + 4] = (12, 18, 28)
    etiket(img, "Basınçlandırıcı: yükseliyor", 480, 190, fade(u, S3["bas"] + 1.0, S3["bas"] + 1.4), 42, AMBER)
    etiket(img, "Kap: azalıyor", 1440, 190, fade(u, S3["bas"] + 2.0, S3["bas"] + 2.4), 42, AMBER)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_oda), (S3["tah"] - 0.4, s3_gost), (S3["oysa"] - 0.3, s3_gercek), (S3["kacan"] - 0.4, s3_tank), (S3["yani"] - 0.4, s3_farkinda), (S3["kabin"] - 0.4, s3_kap), (S3["oper"] - 0.4, s3_pzr),
                     (S3["kay"] - 0.4, s3_kopuk), (S3["osabah"] - 0.4, s3_yan)], xf=0.7)


# ================================================================= SAHNE 4 · Kisilan su
D4_ = DURS[3]
S4 = dict(bas=at(3, "Basınç düşünce"), ama=at(3, "Ama operatörler"), bu=at(3, "Bu istenmeyen"), cunku=at(3, "Çünkü basıncı"), boyle=at(3, "Böylece acil"), simdi=at(3, "Şimdi kendini"), elin=at(3, "Elindeki bilgiye"),
          suyu=at(3, "Suyu kısmak"), sorun=at(3, "Sorun, bilginin"), ust=at(3, "Üstelik santralin"), oper=at(3, "Operatörler bu"), oysa=at(3, "Oysa bu"), obilgi=at(3, "O bilgi"), dak=at(3, "Dakikalar geçti"),
          yak=at(3, "Yaklaşık yüzüncü"), artik=at(3, "Artık kalbin"), peki=at(3, "Peki reaktör"), durm=at(3, "Durmuştu"), ama2=at(3, "Ama yakıttaki"), buna=at(3, "Buna bozunma"), ocak=at(3, "Ocağı kapatmışsın"), icin=at(3, "İçindeki su"))


def s4_acil(v, u):
    s0 = 0.25
    cam = kc(u, -1, S4["ama"] + 1, (4.4, 4.2, 10.6), (1.4, 3.4, 8.4), (0.2, 1.3, 0), fov=50, near=0.05, far=60)
    k = 0.15 + 0.85 * sm((u - S4["bas"] - 0.6) / 1.6)
    img = ciz(TM.su_hatti(u, k, 0.0), cam, u)
    ad(img, "Acil soğutma: kendiliğinden çalıştı", win(u, S4["bas"] + 1.2, S4["ama"] + 0.1), 190, 46)
    return img


def s4_pzr(v, u):
    t0 = S4["ama"]
    lev = 0.86 + 0.09 * sm((u - t0) / 6.0)
    cam = kc(u, t0 - 1, S4["boyle"] + 1, (3.6, 11.0, 13.0), (2.4, 10.6, 10.0), (1.2, 8.6, 0), (0.9, 9.4, 0), fov=44, near=0.05, far=120)
    img = ciz(pzr_sahne(u, lev, 0.9), cam, u)
    ad(img, "Basınçlandırıcı dolmak üzere", win(u, t0 + 1.0, S4["cunku"] + 0.1), 170, 44)
    p = proj(cam, (0, 10.9, 0.0))
    a = win(u, S4["cunku"] + 0.8, S4["boyle"] + 0.1)
    if a > 0:
        cizgi(img, p, (1330, 300), a, AMBER, 4)
        etiket(img, "Buhar boşluğu kalmalı", 1500, 300, a, 40, AMBER)
    return img


def s4_kis(v, u):
    t0 = S4["boyle"]
    k = sm((u - t0 - 0.6) / 2.2)
    cam = kc(u, t0 - 1, S4["simdi"] + 1, (-1.6, 3.9, 8.8), (0.4, 3.5, 7.2), (0.4, 1.6, 0), fov=48, near=0.05, far=60)
    img = ciz(TM.su_hatti(u, 1 - 0.8 * k, 3.4 * k), cam, u)
    ad(img, "Acil soğutma: kısıldı", win(u, t0 + 0.8, S4["simdi"] + 0.1), 190, 48)
    return img


def s4_yer(v, u):
    """izleyicinin gozunden pano: vana kapali, seviye yuksek."""
    t0 = S4["simdi"]
    cam = kc(u, t0 - 1, S4["ust"] + 1, (0.3, 1.68, 3.5), (0.18, 1.60, 2.5), (0.18, 1.62, 0), fov=46, near=0.05, far=40)
    img = ciz(TM.gosterge(u, "kapali", 0.8, seviye=0.86 + 0.02 * math.sin(u * 1.3)), cam, u)
    _lamba_ad(img, cam, fade(u, t0 + 0.6, t0 + 1.0), "kapali")
    q = proj(cam, (0.78, 1.10, 0.05))
    label(img, "SU", q[0], q[1], fade(u, t0 + 0.6, t0 + 1.0), 36, WHITE, F_XB)
    a = win(u, S4["elin"] + 0.6, S4["sorun"] + 0.2)
    ad(img, "Vana kapalı + seviye yüksek → suyu kıs", a, 890, 46)
    cardl(img, ["Sorun: bilgi yanlış"], 960, 880, win(u, S4["sorun"] + 0.2, S4["ust"] + 0.1), 56, amber=True)
    return img


def s4_sinif(v, u):
    t0 = S4["ust"]
    cam = kc(u, t0 - 1, S4["oysa"] + 1, (-3.4, 2.0, 3.4), (-1.6, 1.7, 2.6), (0.4, 1.2, -1.6), fov=52, near=0.05, far=60)
    img = ciz(LI.sinif(u), cam, u)
    ad(img, "Güvenlik incelemesinde yoktu: küçük kaçak", win(u, t0 + 0.6, S4["oper"] + 0.1), 170, 42)
    ad(img, "Bu duruma doğru tepki öğretilmemişti", win(u, S4["oper"] + 0.3, S4["oysa"] + 0.1), 170, 42)
    return img


def sekiz_vana(u, n):
    """raf uzerinde sekiz kucuk vana; sirayla isiklanir (acik kalanlar)."""
    S = ic_sahne(8, (0, 1.5, 0), 0.0)
    S.add(BOX, TRS((0, 1.6, -1.6), s=(13, 3.9, 0.2)), Mat(srgb((74, 82, 90)), 0.9))
    for k in range(8):
        x = -3.9 + 2.6 * (k % 4)
        y = 0.52 if k >= 4 else 2.10
        if k < 4:
            pass
        e = clamp01(n - k)
        B.vana(S, TRS((x, y, -0.6)), s=0.9)
        S.add(SPH, TRS((x + 0.62, y + 0.42, -0.35), s=0.09), Mat((0.12, 0.05, 0.03), 0.5, emi=(1.3 * e, 0.35 * e, 0.06 * e)))
    for y in (0.36, 1.94):
        S.add(BOX, TRS((0, y - 0.12, -0.7), s=(10.6, 0.10, 1.3)), TU.CELIK_K)
    m_isik(S, ((-3, 4.5, 6), 16, 0.9), ((4, 3, 5), 12, 0.6))
    return S


def s4_sekiz(v, u):
    t0 = S4["oysa"]
    cam = kc(u, t0 - 1, S4["dak"] + 1, (2.6, 2.5, 7.9), (0.4, 2.0, 6.9), (0, 1.75, -0.6), fov=48, near=0.05, far=60)
    img = ciz(sekiz_vana(u, (u - t0 - 1.0) / 0.42), cam, u)
    ad(img, "Başka tesislerde en az 8 kez açık kalmıştı", win(u, t0 + 1.0, S4["obilgi"] + 0.1), 170, 44)
    ad(img, "Bu bilgi kontrol odasına ulaşmamıştı", win(u, S4["obilgi"] + 0.3, S4["dak"] + 0.1), 170, 44)
    return img


def s4_pompa(v, u):
    t0 = S4["dak"]
    td = S4["yak"] + 1.4
    k = 1 - fade(u, td, td + 3.0)
    tit = fade(u, t0 + 2.0, t0 + 3.4) * k
    S = ic_sahne(8, (0, 2.5, 0), -1.9)
    T = TRS((0.030 * tit * math.sin(u * 41), 0.018 * tit * math.sin(u * 57 + 1), 0.022 * tit * math.sin(u * 47 + 2)))
    B.pompa(S, T, t=_don(u, td, 3.0, 1.0), hiz=1.0, kesit=1.0)
    rng = np.random.default_rng(4)
    for i in range(120):                                      # suya karisan buhar kabarciklari
        a0 = rng.uniform(0, 6.28) + _don(u, td, 3.0, 2.2)
        r = 0.35 + 0.75 * rng.uniform()
        S.particle((math.cos(a0) * r, rng.uniform(-0.40, 0.45), math.sin(a0) * r * 0.9), 0.035 + 0.05 * rng.uniform(), (0.86, 0.94, 1.0, 0.55 * fade(u, t0 + 0.6, t0 + 2.4)), kind=2)
    m_isik(S, ((-4, 5, 7), 16, 0.95), ((3, 0.5, 5), 9, 0.8))
    cam = kc(u, t0 - 1, S4["artik"] + 1, (3.4, 2.8, 9.4), (1.8, 1.4, 6.6), (0, 2.0, 0), (0, 1.0, 0), fov=46, near=0.05, far=60)
    img = ciz(S, cam, u)
    ad(img, "Suya buhar karıştı: pompalar titriyor", win(u, t0 + 1.6, S4["yak"] + 0.1), 170, 44)
    cardl(img, ["≈ 100. dakika: pompalar kapatıldı"], 960, 180, win(u, S4["yak"] + 0.6, S4["artik"] + 0.1), 50, amber=True)
    return img


def s4_durgun(v, u):
    t0 = S4["artik"]
    cam = kc(u, t0 - 1, S4["ama2"] + 1, (-3.0, 6.6, 12.8), (-1.4, 5.6, 10.4), (0, 4.2, 0), fov=46, near=0.05, far=120)
    img = ciz(kap_su2(u, 0.72, 0.10 + 0.05 * sm((u - t0) / 8)), cam, u)
    ad(img, "Kalpte su akışı durdu", win(u, t0 + 0.4, S4["peki"] + 0.1), 170, 46)
    ad(img, "Zincirleme tepkime: 9. saniyede bitmişti", win(u, S4["durm"] + 0.2, S4["ama2"] + 0.1), 170, 44)
    return img


def s4_atom(v, u):
    t0 = S4["ama2"]
    cam = kc(u, t0 - 1, S4["ocak"] + 1, (20, 16, 150), (4, 8, 118), (0, 4, -20), fov=46, far=900)
    img = ciz(bozunma(u), cam, u)
    ad(img, "Bozunan atomlar ısı verir", win(u, t0 + 0.8, S4["buna"] + 0.1), 180, 44)
    cardl(img, ["Bozunma ısısı"], 960, 190, win(u, S4["buna"] + 0.2, S4["ocak"] + 0.1), 58, amber=True)
    return img


def s4_ocak(v, u):
    t0 = S4["ocak"]
    su = 0.60 - 0.30 * sm((u - S4["icin"] + 1.5) / 6.0)
    al = 1 - fade(u, t0 + 0.3, t0 + 1.0)
    cam = kc(u, t0 - 1, D4_ + 1.5, (-0.36, 1.24, 0.86), (-0.16, 1.12, 0.62), (0.0, 1.00, 0), fov=33, near=0.03, far=20, aperture=0.002)
    S = mutfak_sahne(u, su, 0.0, 0.10, al, 0.7)
    S.add(CYL, TRS((0, 0.9500, 0), s=(0.114, 0.006, 0.114)), Mat((0.12, 0.05, 0.03), 0.6, emi=(1.0, 0.24, 0.05)))
    S.light((0, 0.95, 0.16), 0.35, (1.0, 0.4, 0.12), 0.5)
    img = ciz(S, cam, u)
    ad(img, "Ocak kapalı, dip hâlâ ısınıyor", win(u, t0 + 0.8, S4["icin"] + 0.4), 170, 44)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_acil), (S4["ama"] - 0.4, s4_pzr), (S4["boyle"] - 0.4, s4_kis), (S4["simdi"] - 0.4, s4_yer), (S4["ust"] - 0.4, s4_sinif), (S4["oysa"] - 0.4, s4_sekiz), (S4["dak"] - 0.4, s4_pompa),
                     (S4["artik"] - 0.4, s4_durgun), (S4["ama2"] - 0.4, s4_atom), (S4["ocak"] - 0.4, s4_ocak)], xf=0.7)


# ================================================================= SAHNE 5 · Kalp eriyor
D5_ = DURS[4]
S5 = dict(cub=at(4, "Yakıt çubuklarının"), suyun=at(4, "Suyun içindeki"), acik=at(4, "Açıkta kalan"), yak=at(4, "Yaklaşık iki"), metal=at(4, "Metal, sıcak"), bu=at(4, "Bu tepkime"), isi=at(4, "Isı, ısıyı"), erid=at(4, "Yakıt eridi"),
          ayni=at(4, "Aynı dakikalarda"), uret=at(4, "Üretici firmayla"), kapat=at(4, "ikinci vanayı"), kacak=at(4, "Kaçak durdu"), ama=at(4, "Ama hasar"), kalbi=at(4, "Kalbi soğutmak"), ani=at(4, "Ani gelen"),
          kir=at(4, "Kırılan parçalar"), yeni=at(4, "Kalbin yeniden"), sis=at(4, "Sistem ancak"), ice=at(4, "İçeride ne"), ilk=at(4, "İlk kamera"), hasar=at(4, "Hasar, beklenenden"), ust=at(4, "Kalbin üst"),
          alt=at(4, "Kalbin yaklaşık"), yuz=at(4, "Yüz yetmiş"), yirmi=at(4, "Yirmi ton"))


def s5_inis(v, u):
    k = sm((u + 0.5) / 5.0)
    cam = kc(u, -1, S5["yak"] + 1, (-2.6, 7.2, 13.6), (-1.0, 5.6, 9.2), (0, 4.6, 0), fov=46, near=0.05, far=120)
    img = ciz(kap_su2(u, 0.80 - 0.62 * k, 0.12 + 0.50 * sm((u - S5["cub"]) / 9.0)), cam, u)
    ad(img, "Su içinde: ısısını suya verir", win(u, S5["suyun"] + 0.2, S5["acik"] + 0.1), 170, 44)
    ad(img, "Açıkta: hızla ısınır", win(u, S5["acik"] + 0.3, S5["yak"] + 0.1), 170, 46)
    return img


def kilif_sahne(u, k=0.0):
    """kizaran zirkonyum kilifin yuzeyi: su molekulleri gelir, hidrojen ciftleri ayrilir."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.030, 0.034, 0.060)
    S.amb, S.bloom, S.bloom_th = 1.1, 0.45, 1.3
    MK_ = Mat(srgb((150, 120, 104)), 0.7, 0.2, emi=(0.42, 0.10, 0.02))
    S.add(CYL, TRS((0, -26.0, -4), rz(math.pi / 2), (17.0, 160.0, 17.0)), MK_)
    rng = np.random.default_rng(8)
    ZR = Mat(srgb((168, 150, 140)), 0.5, 0.2, emi=(0.20, 0.05, 0.01))
    for i in range(26):                                       # yuzeydeki zirkonyum atomlari
        for j in range(5):
            a = -0.55 + 0.32 * j
            S.add(SPH, TRS((-40 + 3.2 * i + 1.6 * (j % 2), -26 + 17.6 * math.cos(a), -4 + 17.6 * math.sin(a)), s=1.5), ZR)
    OX = Mat(srgb((206, 70, 60)), 0.45, emi=(0.08, 0.02, 0.01))
    HI = Mat(srgb((236, 150, 84)), 0.4, emi=(0.25, 0.10, 0.03))
    for i in range(20):
        per = 5.0
        ph = ((u + i * per / 20 + rng.uniform(0, 1)) % per) / per
        x, z = rng.uniform(-30, 30), rng.uniform(-3, 11)
        ys = -7.2 - 0.03 * z * z
        if ph < 0.5:                                          # su molekulu iner
            y = 26 - (26 - ys - 2.2) * sm(ph / 0.5)
            TU.molekul(S, (x + 3 * math.sin(i), y, z), 0.0, u + i, 1.15)
        else:                                                 # oksijen yuzeyde kalir, hidrojen cifti yukselir
            q = (ph - 0.5) / 0.5
            S.add(SPH, TRS((x + 3 * math.sin(i), ys + 1.0, z), s=1.15), OX)
            yy = ys + 2.5 + 34 * q
            xx = x + 3 * math.sin(i) + 3 * math.sin(3 * q + i)
            for s in (-1, 1):
                S.add(SPH, TRS((xx + 0.55 * s, yy, z), s=0.8), HI)
            if q < 0.35:
                S.particle((x + 3 * math.sin(i), ys + 1.5, z + 1), 7.0, (1.0, 0.5, 0.15, 0.34 * (1 - q / 0.35)), add=True)
    S.light((0, 22, 26), 90, (0.95, 0.97, 1.0), 1.0)
    return S


def s5_kilif(v, u):
    t0 = S5["yak"]
    cam = kc(u, t0 - 1, S5["isi"] + 1, (-12, 12, 62), (6, 7, 50), (0, 2, 0), fov=44, near=0.5, far=400)
    img = ciz(kilif_sahne(u), cam, u)
    ad(img, "≈ 2,5 saat: kılıf bozuluyor", win(u, t0 + 0.6, S5["metal"] + 0.1), 180, 48)
    ad(img, "Zirkonyum + buhar → ısı + hidrojen", win(u, S5["metal"] + 0.3, S5["isi"] + 0.1), 180, 48)
    return img


def s5_erime(v, u):
    t0 = S5["isi"]
    k = sm((u - t0) / 4.0)
    S = kap_su2(u, 0.20, 0.55 + 0.40 * k, 1.1 * k)
    UM.eriyik(S, u, sm((u - S5["erid"] + 0.6) / 2.2))
    cam = kc(u, t0 - 1, S5["ayni"] + 1, (1.8, 4.8, 9.4), (0.8, 2.6, 8.8), (0, 3.2, 0), (0.1, 1.6, 0), fov=48, near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "Yakıt eriyor ve aşağı akıyor", win(u, S5["erid"], S5["ayni"] + 0.1), 170, 46)
    return img


def s5_oda(v, u):
    cam = kc(u, S5["ayni"] - 1, S5["kapat"] + 1, (1.8, 1.8, 1.6), (1.0, 1.7, 0.4), (-0.6, 1.55, -3.2), fov=54, near=0.05, far=80)
    img = ciz(oda_sahne(u, 0.6), cam, u)
    ad(img, "Anlaşıldı: vana açık kalmış", win(u, S5["uret"] + 1.6, S5["kapat"] + 0.1), 180, 46)
    return img


def s5_blok(v, u):
    t0 = S5["kapat"]
    k = sm((u - t0 - 0.3) / 1.8)
    S = TM.vana_sahne(u, 0.8, max(0.0, 1 - 1.15 * k))
    UM.blok_vana(S, k)
    cam = kc(u, t0 - 1.4, S5["kalbi"] + 1, (5.4, 3.0, 9.6), (3.8, 2.3, 8.2), (2.0, 1.4, 0), fov=48, near=0.05, far=80)
    img = ciz(S, cam, u)
    ad(img, "Arkadaki ikinci vana kapatıldı", win(u, t0 + 0.2, S5["kacak"] + 0.1), 180, 46)
    cardl(img, ["Kaçak durdu"], 960, 190, win(u, S5["kacak"], S5["ama"] + 0.6), 56, amber=True)
    ad(img, "Ama hasar başlamıştı", win(u, S5["ama"] + 0.8, S5["kalbi"] + 0.1), 180, 46)
    return img


def s5_kirilma(v, u):
    t0 = S5["kalbi"]
    k = sm((u - S5["ani"] - 0.4) / 3.0)
    s = 2.4 + 3.6 * sm((u - t0 - 0.8) / 4.5) + 1.4 * sm((u - S5["yeni"]) / 6.0)
    S = UM.kap_hasar(u, su=s, k=0.35 + 0.65 * k, dip=1.0, kor=0.9 * (1 - sm((u - S5["ani"]) / 7.0)))
    rng = np.random.default_rng(12)
    a = win(u, S5["ani"] - 1.5, S5["yeni"] + 3.0, 1.5)
    for i in range(150):                                      # kizgin cubuklara carpan sudan buhar + dusen parcalar
        f = (u * rng.uniform(0.3, 0.55) + rng.uniform()) % 1.0
        S.particle((rng.uniform(-1.3, 1.3), 3.0 + 5.0 * f, 1.0), 0.22 + 0.32 * f, (0.92, 0.95, 1.0, 0.16 * a * math.sin(f * math.pi)), kind=1, seed=i, rot=i + u * 0.4)
    if 0.02 < k < 0.99:
        for i in range(46):
            f = clamp01(k * 1.5 - rng.uniform(0, 0.5))
            x = rng.uniform(-1.2, 1.2)
            if 0 < f < 1:
                S.add(BOX, TRS((x, 5.1 - 2.3 * f * f, 0.55 + 0.3 * rng.uniform()), ry(i) @ rx(5 * f + i), (0.09, 0.22, 0.09)), UM.MOLOZ[i % 4])
    cam = kc(u, t0 - 1, S5["ice"] + 1, (2.2, 6.4, 11.4), (-0.8, 5.0, 9.6), (0, 3.8, 0), (0, 3.4, 0), fov=47, near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "Ani su: kızgın çubuklar parçalanıyor", win(u, S5["ani"] + 0.8, S5["yeni"] + 0.1), 170, 44)
    ad(img, "Kalp yeniden su altında: 3,5 saat", win(u, S5["yeni"] + 0.6, S5["sis"] + 0.1), 170, 46)
    ad(img, "Kararlı hale geldi: ≈ 16 saat", win(u, S5["sis"] + 0.4, S5["ice"] + 0.1), 170, 46)
    return img


def s5_kamera(v, u):
    t0 = S5["ice"]
    y = 8.6 - 4.6 * sm((u - S5["ilk"] - 0.2) / (S5["ust"] - S5["ilk"] + 1.0))
    ay = 0.10 + 0.10 * sm((u - S5["ilk"]) / 4.0) + 0.7 * sm((u - S5["ust"]) / 2.0)
    S = UM.kap_hasar(u, su=8.4, k=1.0, dip=1.0, kamera=y, isik=ay, poz=0.80 + 0.15 * sm((u - S5["ust"]) / 2.0))
    if u > S5["ust"] - 1.0:                                   # olcek: boslukta duran insan silueti
        q = sm((u - S5["ust"] - 1.2) / 0.8)
        if q > 0:
            T = TRS((-0.62, 3.42, 0.95), ry(0.2))
            n0 = len(S.items)
            santral.human(S, T, col=(0.30, 0.62, 0.70), helmet=(0.30, 0.62, 0.70))
            for i in range(n0, len(S.items)):
                a_, b_, M_, m_ = S.items[i]
                S.items[i] = (a_, b_, M_, m_.but(alpha=0.55 * q, emi=(0.05, 0.22, 0.28)))
    cam = path(u, [(t0 - 1, (1.8, 7.8, 10.8), (0, 6.0, 0), 46), (S5["ilk"] + 2, (1.2, 6.6, 9.6), (0, 5.2, 0), 46), (S5["alt"] + 1, (-0.8, 5.2, 8.6), (0, 4.1, 0), 46)], near=0.05, far=120)
    img = ciz(S, cam, u)
    ad(img, "İlk kamera: 3 yıl sonra (1982)", win(u, S5["ilk"] + 0.2, S5["hasar"] + 0.4), 170, 46)
    ad(img, "Kalbin üst ortasında dev bir boşluk", win(u, S5["ust"] + 0.4, S5["alt"] + 0.1), 170, 46)
    return img


def s5_harita(v, u):
    t0 = S5["alt"]
    S = ic_sahne(10, (0, 1, 0), -0.3)
    UM.harita(S, sm((u - t0 - 0.3) / 2.6))
    m_isik(S, ((-6, 9, 8), 24, 0.9), ((6, 7, 4), 18, 0.6))
    cam = kc(u, t0 - 1, S5["yirmi"] + 1, (3.4, 13.0, 12.0), (-2.8, 14.0, 10.0), (0, 0.4, 0), fov=46, near=0.1, far=100)
    img = ciz(S, cam, u)
    cardl(img, ["≈ 62 ton eridi"], 960, 170, win(u, t0 + 0.8, S5["yuz"] + 0.1), 56, amber=True)
    cardl(img, ["177 demetten 42'si sağlam"], 960, 170, win(u, S5["yuz"] + 0.8, S5["yirmi"] + 0.1), 54, amber=True)
    return img


def s5_dip(v, u):
    t0 = S5["yirmi"]
    cam = kc(u, t0 - 1, D5_ + 1.5, (1.8, 2.6, 8.8), (0.6, 0.9, 6.4), (0, 0.9, 0), (0, -0.35, 0), fov=46, near=0.05, far=120)
    img = ciz(UM.kap_hasar(u, su=8.4, poz=1.0), cam, u)
    ad(img, "≈ 20 ton kabın dibinde katılaştı", fade(u, t0 + 0.4, t0 + 0.8), 180, 48)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_inis), (S5["yak"] - 0.4, s5_kilif), (S5["isi"] - 0.4, s5_erime), (S5["ayni"] - 0.4, s5_oda), (S5["kapat"] - 0.5, s5_blok), (S5["kalbi"] - 0.4, s5_kirilma), (S5["ice"] - 0.4, s5_kamera),
                     (S5["alt"] - 0.4, s5_harita), (S5["yirmi"] - 0.4, s5_dip)], xf=0.7)


# ================================================================= SAHNE 6 · Ayakta kalan duvar
D6_ = DURS[5]
S6 = dict(gec=at(5, "Geçen sezondan"), bir=at(5, "Bir katman"), osabah=at(5, "O sabah"), iki=at(5, "İkinci katman"), ama=at(5, "Ama reaktör"), icer=at(5, "İçerideki su"), veen=at(5, "Ve en"), vanadan=at(5, "Vanadan kaçan"),
          bina=at(5, "Bina bir"), hid=at(5, "İçeride biriken"), dalga=at(5, "Dalga, binanın"), duvar=at(5, "Duvar yerindeydi"), yine=at(5, "Yine de"), nek=at(5, "Ne kadar"), cev=at(5, "Çevrede yaklaşık"), tah=at(5, "Tahminlere göre"),
          ront=at(5, "Bir göğüs"), sin=at(5, "Santral sınırındaki"), obol=at(5, "O bölgede"), bin=at(5, "Binlerce hava"), kaps=at(5, "Kapsamlı araştırmalar"))


def s6_kalan(v, u):
    cam = kc(u, -1, S6["gec"] + 1, (2.4, 3.2, 9.6), (0.6, 1.6, 7.6), (0, 1.6, 0), (0, 0.6, 0), fov=46, near=0.05, far=120)
    img = ciz(UM.kap_hasar(u, su=8.4, poz=1.0), cam, u)
    ad(img, "Neden dışarı çıkmadı?", win(u, 1.0, S6["gec"] + 0.1), 180, 50)
    return img


def s6_sogan(v, u):
    t0 = S6["gec"]
    q = (u - t0 - 0.8) / 5.0
    ac = (clamp01(q * 2.0), clamp01(q * 2.0 - 0.9), 0.0, 0.0)
    cam = kc(u, t0 - 1, S6["osabah"] + 1, (0.42, 1.34, 0.95), (0.34, 1.22, 0.78), (0.30, 0.95, 0.02), fov=36, near=0.03, far=20, aperture=0.003)
    return ciz(gece_mutfagi(u, ac), cam, u)


KAT3 = (("1 · Yakıt kılıfı", "aşıldı"), ("2 · Soğutma devresi", "su kaçırdı"), ("3 · Koruma kabı", "dayandı"))


def _kat3(img, u, a, son=True):
    if a <= 0.003:
        return
    kutu(img, 1130, 250, 1860, 610, a, op=0.78)
    for i, ((ad_, dr), tt) in enumerate(zip(KAT3, (S6["osabah"] + 1.4, S6["iki"] + 0.6, S6["veen"] + 0.8))):
        b = a * fade(u, tt, tt + 0.4)
        yazi_sol(img, ad_, 1170, 310 + i * 115, b, 42, WHITE, F_B, 700)
        yazi_sol(img, dr, 1230, 362 + i * 115, b, 34, (120, 220, 170) if i == 2 else AMBER, F_SB, 600)


def s6_katman(v, u):
    t0 = S6["osabah"]
    S = devre_sahne(u, akis=0.0, kap_cut=1.0)
    cam = kc(u, t0 - 1, S6["ama"] + 1, (3.0, 11.0, 24.0), (-1.0, 14.0, 32.0), (3.4, 6.4, 0), (5.0, 8.0, 0), fov=46, near=0.1, far=300)
    img = ciz(S, cam, u)
    _kat3(img, u, win(u, t0 + 1.0, S6["ama"] + 0.1))
    return img


def s6_celik(v, u):
    t0 = S6["ama"]
    cam = kc(u, t0 - 1, S6["veen"] + 1, (-2.2, 2.0, 8.2), (0.8, 0.8, 6.6), (0, 0.4, 0), (0, -0.4, 0), fov=46, near=0.05, far=120)
    img = ciz(UM.kap_hasar(u, su=8.4, poz=1.0), cam, u)
    ad(img, "Kabın çeliği dayandı", win(u, t0 + 0.4, S6["icer"] + 0.1), 180, 48)
    ad(img, "İçerideki su, duvarı erimekten korudu", win(u, S6["icer"] + 0.4, S6["veen"] + 0.1), 180, 44)
    return img


def s6_taban(v, u):
    t0 = S6["veen"]
    if u < S6["vanadan"] - 0.3:
        S = devre_sahne(u, akis=0.0, kap_cut=1.0)
        cam = kc(u, t0 - 1, S6["vanadan"] + 1, (-8, 17, 40), (-4, 19, 45), (4, 11, 0), fov=46, near=0.1, far=300)
        img = ciz(S, cam, u)
        _kat3(img, u, win(u, t0 + 0.3, S6["vanadan"] + 0.1))
        return img
    img = ciz(tank_sahne(u, 0, 0.0, 0.42), _tank_cam(u, S6["vanadan"] - 1, S6["bina"] + 1), u)
    ad(img, "Kaçan su binanın içinde kaldı", win(u, S6["vanadan"] + 0.4, S6["bina"] + 0.1), 190, 46)
    return img


def s6_alev(v, u):
    """hidrojenin kisa sureli yanmasi: ust hacimde yayilan sicak parilti (parlama siniri icinde)."""
    t0 = S6["bina"]
    f0 = S6["hid"] + 2.0
    S = AC.kabin(u, hiz=0.0, akis_on=0.0, su_h=0.42)
    rng = np.random.default_rng(31)
    q = clamp01((u - f0) / 3.4)
    for i in range(130):
        a, r, y = rng.uniform(0, 6.283), 17 * math.sqrt(rng.uniform()), rng.uniform(12, 31)
        d = math.hypot(r * math.cos(a) - 6, y - 18) / 24.0
        g = math.exp(-((q * 1.7 - d - 0.15) / 0.22) ** 2) if 0 < q < 1 else 0.0
        S.particle((math.cos(a) * r, y, math.sin(a) * r), 2.6, (1.0, 0.50, 0.18, 0.20 * g), kind=1, seed=i, rot=i + u)
        if q <= 0:
            S.particle((math.cos(a) * r, y + 0.4 * math.sin(u + i), math.sin(a) * r), 0.13, (1.0, 0.72, 0.40, 0.55 * fade(u, t0 + 0.4, t0 + 1.6)), kind=0)
    g = math.exp(-((q - 0.45) / 0.22) ** 2) if 0 < q < 1 else 0.0
    if g > 0.01:
        S.light((4, 20, 2), 32.0, (1.0, 0.52, 0.20), 1.1 * g)
    cam = kc(u, t0 - 1, S6["yine"] + 1, pol(1.9, 19.0, 13.0), pol(1.55, 18.6, 11.0), (0, 15.0, 0), (0, 16.5, 0), fov=62, near=0.1, far=200)
    img = ciz(S, cam, u)
    ad(img, "Biriken hidrojen tutuştu", win(u, S6["hid"] + 0.6, S6["dalga"] + 0.1), 180, 46)
    ad(img, "Basınç dalgası, tasarım basıncının epey altında", win(u, S6["dalga"] + 0.3, S6["duvar"] + 0.1), 180, 42)
    cardl(img, ["Duvar yerindeydi"], 960, 190, win(u, S6["duvar"] + 0.1, S6["yine"] + 0.1), 54, amber=True)
    return img


def s6_salim(v, u):
    t0 = S6["yine"]
    cam = kc(u, t0 - 1, S6["cev"] + 1, (170, 40, 290), (110, 34, 280), (10, 26, -10), fov=42, far=9000)
    img = ciz(ada_sahne(u, True), cam, u)
    ad(img, "Dışarı az miktarda radyoaktif madde çıktı", win(u, t0 + 0.6, S6["nek"] + 0.1), 190, 44)
    cardl(img, ["Ne kadar?"], 960, 200, win(u, S6["nek"], S6["cev"] + 0.1), 58, amber=True)
    return img


def s6_nufus(v, u):
    t0 = S6["cev"]
    s = sm((u - t0 + 1) / 6.0)
    cam = AC.hcam(60000 + 60000 * s, 0.2 - 0.1 * s, 0.86 + 0.12 * s, 40, (0, 0, 0))
    img = ciz(AC.harita_sahne(u), cam, u)
    ad(img, "Çevrede ≈ 2 milyon insan", win(u, t0 + 0.4, S6["tah"] + 0.2), 190, 50)
    return img


DOZ = ((-4.5, 1.0, "≈ 1", "Kaza: ortalama kişi", "tah", (210, 150, 70)), (-1.5, 6.0, "≈ 6", "Göğüs röntgeni", "ront", (130, 160, 190)),
       (1.5, 100.0, "< 100", "Sınırda en yüksek", "sin", (210, 150, 70)), (4.5, 125.0, "100-125", "Doğal doz, 1 yıl", "obol", (110, 170, 130)))


def s6_doz(v, u):
    t0 = S6["tah"]
    S = studyo(u)
    S.add(BOX, TRS((0, 0.05, -0.2), s=(12.4, 0.1, 2.6)), TU.CELIK_K)
    for (x, val, sy, ad_, kk, c) in DOZ:
        k = sm((u - S6[kk] - 0.5) / 1.4)
        if k <= 0.001:
            continue
        h = 0.02 + 3.3 * val / 125.0 * k
        S.add(BOX, TRS((x, 0.1 + h / 2, -0.2), s=(1.1, h, 1.1)), Mat(srgb(c), 0.8))
        if kk == "obol":                                      # 100-125 araligi: ust dilim daha acik
            S.add(BOX, TRS((x, 0.1 + h * 0.90, -0.2), s=(1.14, h * 0.2, 1.14)), Mat(srgb((158, 206, 172)), 0.8, alpha=0.9))
    cam = path(u, [(t0 - 1, (-4.4, 1.7, 5.4), (-3.9, 0.7, 0), 44), (S6["ront"] - 0.4, (-4.0, 1.6, 5.0), (-3.6, 0.7, 0), 44), (S6["ront"] + 2, (-2.8, 1.9, 7.4), (-2.6, 1.0, 0), 46), (S6["sin"] + 1.4, (0.4, 2.6, 12.0), (0, 1.8, 0), 46), (S6["bin"] + 1, (-0.6, 2.5, 11.4), (0, 1.8, 0), 46)], near=0.05, far=80)
    img = ciz(S, cam, u)
    for (x, val, sy, ad_, kk, c) in DOZ:
        a = fade(u, S6[kk] + 0.6, S6[kk] + 1.0)
        k = sm((u - S6[kk] - 0.5) / 1.4)
        p = proj(cam, (x, 0.1 + 3.3 * val / 125.0 * k, 0.4))
        q = proj(cam, (x, 0.0, 1.1))
        if 60 < p[0] < 1860:
            etiket(img, sy + " mrem", p[0], p[1] - 92, a, 40, AMBER)
            etiket(img, ad_, q[0], q[1] + 44, a, 30, WHITE)
    label(img, "mrem = milirem", 1720, 1010, fade(u, t0 + 1.0, t0 + 1.4), 28, MUTED, F_SB)
    return img


def s6_ornek(v, u):
    t0 = S6["bin"]
    S = ada_sahne(u, True, evler=False)
    T = TRS((-20, 0.17, 214))
    UM.ornek_masasi(S, T, u)
    santral.human(S, TRS((-21.7, 0.17, 213.2), ry(0.7)), col=srgb((196, 198, 200)))
    S.shadow_box = ((-20, 1, 213), 6)
    cam = kc(u, t0 - 1, S6["kaps"] + 0.8, (-19.0, 1.62, 217.0), (-19.7, 1.42, 216.0), (-20.1, 1.02, 213.8), fov=40, near=0.05, far=9000)
    img = ciz(S, cam, u)
    ad(img, "Hava · su · süt · toprak: binlerce örnek", win(u, t0 + 0.4, S6["kaps"] + 0.1), 170, 44)
    return img


def s6_sonuc(v, u):
    t0 = S6["kaps"]
    cam = kc(u, t0 - 1, D6_ + 1.5, (-60, 18, 300), (-110, 40, 330), (0, 24, 0), fov=44, far=9000)
    img = ciz(ada_sahne(u, True), cam, u)
    ad(img, "Sağlığa ve çevreye etkisi: ihmal edilebilir düzeyde", fade(u, t0 + 1.8, t0 + 2.2), 190, 44)
    etiket(img, "Kaynak: ABD Nükleer Düzenleme Kurulu (NRC)", 960, 312, fade(u, t0 + 2.2, t0 + 2.6), 32)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_kalan), (S6["gec"] - 0.4, s6_sogan), (S6["osabah"] - 0.4, s6_katman), (S6["ama"] - 0.4, s6_celik), (S6["veen"] - 0.4, s6_taban), (S6["vanadan"] - 0.3, s6_taban), (S6["bina"] - 0.4, s6_alev),
                     (S6["yine"] - 0.4, s6_salim), (S6["cev"] - 0.4, s6_nufus), (S6["tah"] - 0.4, s6_doz), (S6["bin"] - 0.4, s6_ornek), (S6["kaps"] - 0.4, s6_sonuc)], xf=0.7)


# ================================================================= SAHNE 7 · Zincirin halkalari
D7_ = DURS[6]
S7 = dict(tem=at(6, "Temizlik ise"), yakit=at(6, "Yakıtın çıkarılmasına"), top=at(6, "Toplanan parçalar"), bugun=at(6, "Bugün yakıtın"), yan=at(6, "Yanındaki birinci"), asil=at(6, "Asıl büyük"), kaza=at(6, "Kaza, halkın"),
          kural=at(6, "Kurallar da"), egit=at(6, "Operatör eğitimi"), gost=at(6, "Kontrol odalarındaki"), tah=at(6, "Tahliye vanaları"), acil=at(6, "Acil durum"), bild=at(6, "Santraller önemli"), denet=at(6, "Ve Amerika'daki"),
          soru=at(6, "Şimdi baştaki"), tek=at(6, "Tek başına"), h1=at(6, "Ama vana"), h2=at(6, "Gösterge yanılttı"), h3=at(6, "Eğitim bu"), h4=at(6, "Ve mantıklı"), halka=at(6, "Halkalar üst"), son=at(6, "Son halka"),
          ya=at(6, "Peki ya"), sira=at(6, "Sıradaki bölümde"), fren=at(6, "Freni tutmayan"), geceyi=at(6, "O geceyi"), gor=at(6, "Görüşmek üzere"))


def s7_giris(v, u):
    """el fenerleriyle koruma kabina giren iki gorevli."""
    S = AC.kabin(u, hiz=0.0, akis_on=0.0, su_h=0.05, poz=0.56)
    A0 = B.DONGU_A[3] + 1.05
    for k, da in enumerate((0.0, 0.10)):
        p = pol(A0 + 0.018 * u + da, 16.6 - 1.0 * k, B.ZEMIN_Y + 0.02)
        T = TRS(p, ry(-(A0 + 0.018 * u + da) + 0.25))
        santral.human(S, T, col=srgb((206, 206, 196)), helmet=(0.80, 0.80, 0.74), walk=u * 3.0 + k)
        S.light((p[0] * 0.90, p[1] + 1.6, p[2] * 0.90), 6.0, (1.0, 0.95, 0.80), 1.3)
    c = pol(A0 + 0.06, 15.9, B.ZEMIN_Y + 1.5)
    cam = kc(u, -1, S7["tem"] + 1, pol(A0 + 0.56, 17.6, B.ZEMIN_Y + 3.6), pol(A0 + 0.52, 17.4, B.ZEMIN_Y + 2.4), c, fov=50, near=0.1, far=200)
    img = ciz(S, cam, u)
    ad(img, "Koruma kabına ilk giriş: 1980 yazı", win(u, 0.8, S7["tem"] + 0.1), 180, 46)
    return img


def s7_toplama(v, u):
    t0 = S7["tem"]
    ind = 0.5 + 0.5 * math.cos((u - t0) * 0.55)
    cam = path(u, [(t0 - 1, (4.2, 10.6, 13.4), (0, 7.4, 0), 46), (S7["top"], (2.4, 7.4, 11.6), (0, 5.4, 0), 46), (S7["bugun"] + 1, (0.6, 6.6, 9.6), (-0.3, 5.2, 0), 46)], near=0.05, far=120)
    img = ciz(UM.toplama(u, ind), cam, u)
    cardl(img, ["Yakıt çıkarma: 1985-1990"], 960, 170, win(u, S7["yakit"] + 0.4, S7["top"] + 0.1), 52, amber=True)
    ad(img, "Parçalar özel kaplarda laboratuvara taşındı", win(u, S7["top"] + 0.4, S7["bugun"] + 0.1), 170, 42)
    return img


def s7_bugun(v, u):
    t0 = S7["bugun"]
    cam = kc(u, t0 - 1, S7["asil"] + 1, (210, 46, 270), (30, 52, 290), (30, 26, -20), (-10, 26, -20), fov=42, far=9000)
    img = ciz(ada_sahne(u, True, buhar=(0, 0)), cam, u)
    a = win(u, t0 + 0.6, S7["yan"] + 0.1)
    cardl(img, ["2. ünite: yakıtın %99'u çıkarıldı"], 960, 190, a, 50, amber=True)
    ad(img, "1. ünite: 2019'a kadar çalıştı", win(u, S7["yan"] + 0.4, S7["asil"] + 0.1), 190, 46)
    return img


MADDE = (("egit", "Eğitim"), ("gost", "Gösterge"), ("tah", "Vana"), ("acil", "Acil plan"), ("denet", "Denetçi"))


def _madde(img, u):
    a = win(u, S7["kural"], S7["soru"])
    if a <= 0.003:
        return
    kutu(img, 70, 880, 1850, 985, a, op=0.78)
    for i, (k, s) in enumerate(MADDE):
        b = fade(u, S7[k], S7[k] + 0.4)
        label(img, s, 260 + 350 * i, 932, a * b, 40, AMBER, F_XB, 330)


def s7_korku(v, u):
    t0 = S7["asil"]
    cam = kc(u, t0 - 1, S7["egit"] + 1, (-120, 14, 292), (-60, 16, 288), (0, 24, 0), fov=44, far=9000)
    img = ciz(ada_sahne(u, True, aksam=1.0), cam, u)
    ad(img, "Kurallar ve denetim sıkılaştı", win(u, S7["kural"], S7["egit"] + 0.1), 190, 46)
    _madde(img, u)
    return img


def s7_egitim(v, u):
    t0 = S7["egit"]
    cam = kc(u, t0 - 1, S7["gost"] + 1, (3.2, 2.0, 3.6), (1.2, 1.7, 2.6), (-0.4, 1.3, -2.4), fov=52, near=0.05, far=60)
    img = ciz(LI.sinif(u), cam, u)
    _madde(img, u)
    return img


def s7_pano(v, u):
    t0 = S7["gost"]
    cam = kc(u, t0 - 1, S7["tah"] + 1, (-0.7, 1.7, 3.0), (0.2, 1.6, 2.4), (0.15, 1.6, 0), fov=46, near=0.05, far=40)
    img = ciz(TM.gosterge(u, "acik", 0.0, seviye=0.70 + 0.02 * math.sin(u)), cam, u)
    _lamba_ad(img, cam, fade(u, t0, t0 + 0.4), "acik")
    q = proj(cam, (0.78, 1.10, 0.05))
    label(img, "SU", q[0], q[1], fade(u, t0, t0 + 0.4), 36, WHITE, F_XB)
    _madde(img, u)
    return img


def s7_vana(v, u):
    t0 = S7["tah"]
    k = 0.5 + 0.5 * math.cos((u - t0) * 2.0)
    cam = kc(u, t0 - 1, S7["acil"] + 1, (-1.8, 2.2, 9.4), (-0.4, 1.7, 8.0), (0.5, 1.2, 0), fov=48, near=0.05, far=80)
    img = ciz(TM.vana_sahne(u, sm(k), sm(k)), cam, u)
    _madde(img, u)
    return img


def s7_tatbikat(v, u):
    t0 = S7["acil"]
    cam = kc(u, t0 - 1, S7["bild"] + 1, (-52, 7.0, ROAD_Z + 24), (-44, 5.0, ROAD_Z + 19), (-27, 3.0, ROAD_Z - 2), fov=44, far=12000)
    img = ciz(safak_saha(u, cam), cam, u)
    ad(img, "Yılda birkaç kez tatbikat", win(u, t0 + 1.8, S7["bild"] + 0.1), 180, 46)
    _madde(img, u)
    return img


def s7_merkez(v, u):
    t0 = S7["bild"]
    cam = kc(u, t0 - 1, S7["denet"] + 1, (-2.6, 1.9, 3.6), (0.2, 1.75, 2.8), (0.3, 1.2, -1.4), fov=52, near=0.05, far=80)
    img = ciz(oda_sahne(u, 0.0, 1.35), cam, u)
    ad(img, "Olay merkezi: 24 saat nöbet", win(u, t0 + 2.4, S7["denet"] + 0.1), 180, 46)
    _madde(img, u)
    return img


def s7_denetci(v, u):
    t0 = S7["denet"]
    cam = kc(u, t0 - 1, S7["soru"] + 1, (3.8, 2.4, 9.2), (2.6, 2.1, 8.2), (-0.4, 1.4, 1.4), fov=46, near=0.05, far=120)
    S = AC.pompa_odasi(u)
    LI.gozetmen(S, TRS((-0.2, 0, 3.4), ry(math.pi + 0.35)))
    LI.gozetmen(S, TRS((-1.5, 0, 3.2), ry(math.pi - 0.3)))
    img = ciz(S, cam, u)
    ad(img, "Her santralde en az 2 yerleşik denetçi", win(u, t0 + 0.8, S7["soru"] + 0.1), 180, 44)
    _madde(img, u)
    return img


HALKA = ("Vana takıldı", "Gösterge yanılttı", "Eğitim eksikti", "Su kısıldı", "Koruma kabı")


def s7_soru(v, u):
    t0 = S7["soru"]
    cam = kc(u, t0 - 1, S7["tek"] + 1, (2.6, 2.0, 9.4), (1.0, 1.5, 7.4), (0.8, 1.1, 0), fov=48, near=0.05, far=80)
    img = ciz(TM.vana_sahne(u, 0.8, 1.0), cam, u)
    cardl(img, ["Bir vana açık kalınca", "ne oldu?"], 960, 220, win(u, t0 + 1.4, S7["tek"] + 0.1), 54, amber=True)
    return img


def s7_zincir(v, u):
    t0 = S7["tek"]
    S = studyo(u)
    ts = [S7["h1"], S7["h2"], S7["h3"], S7["h4"], S7["son"]]
    UM.zincir(S, 5, [0.8 * fade(u, x, x + 0.5) for x in ts])
    cam = path(u, [(t0 - 1, (-3.6, 2.2, 6.4), (-2.2, 1.6, 0), 44), (S7["h3"], (-1.4, 2.4, 8.4), (-0.6, 1.6, 0), 44), (S7["halka"] + 1, (0.6, 2.5, 9.8), (0, 1.6, 0), 44), (S7["ya"] + 1, (2.6, 2.1, 8.0), (1.4, 1.6, 0), 44)], near=0.05, far=80)
    img = ciz(S, cam, u)
    for i, s in enumerate(HALKA):
        p = proj(cam, ((i - 2) * 1.46, 1.6 + (0.95 if i % 2 == 0 else -1.0), 0))
        if 130 < p[0] < 1790:
            etiket(img, s, p[0], p[1], fade(u, ts[i], ts[i] + 0.4), 36, (150, 230, 190) if i == 4 else AMBER)
    ad(img, "Son halka kopmadı", win(u, S7["son"] + 1.6, S7["ya"] + 0.1), 170, 48, WHITE)
    return img


def s7_aksam(v, u):
    t0 = S7["ya"]
    cam = path(u, [(t0 - 1, (-90, 22, 292), (0, 26, 0), 42), (S7["sira"] + 2, (-130, 36, 310), (0, 26, -10), 42), (D7_ + 14, (-210, 80, 380), (0, 22, -30), 43)], far=9000)
    img = ciz(ada_sahne(u, True, aksam=1.0), cam, u)
    ad(img, "Ya tasarımın kendisi kazayı büyütürse?", win(u, t0 + 0.3, S7["sira"] + 0.1), 190, 46)
    cardl(img, ["Sıradaki bölüm: 1986, Çernobil"], 960, 200, win(u, S7["sira"] + 0.6, S7["geceyi"] + 0.6), 54, amber=True)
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
    label(img, "BÖLÜM 12: ÇERNOBİL", X, 285, a * fade(q, 0.3, 0.9), 56, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 360, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    cizgi(img, (X - 300, 440), (X + 300, 440), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 510, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Nükleer Düzenleme Kurulu (NRC)", "Idaho Ulusal Laboratuvarı (INL)", "ABD Enerji Bakanlığı (DOE)")):
        label(img, r, X, 575 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Sence en kritik halka hangisiydi?", X, 755, a * fade(q, 1.6, 2.2), 32, WHITE, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 855 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_giris), (S7["tem"] - 0.4, s7_toplama), (S7["bugun"] - 0.4, s7_bugun), (S7["asil"] - 0.4, s7_korku), (S7["egit"] - 0.4, s7_egitim), (S7["gost"] - 0.4, s7_pano), (S7["tah"] - 0.4, s7_vana),
                    (S7["acil"] - 0.4, s7_tatbikat), (S7["bild"] - 0.4, s7_merkez), (S7["denet"] - 0.4, s7_denetci), (S7["soru"] - 0.4, s7_soru), (S7["tek"] - 0.4, s7_zincir), (S7["ya"] - 0.4, s7_aksam)], xf=0.7)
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
    m = importlib.import_module("bolum11")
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
