#!/usr/bin/env python3
"""Bolum 16: Santral bomba gibi patlar mi  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-16'
  python bolum16.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum16.py render_aralik K0 K1 cikis.mp4
  python bolum16.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-16/cizim/cues.json.
Senaryo: bolum-16/senaryo.md. Yeni modeller: modeller/turler.py (kaynar su kabi, agir su tanki, grafit, kure yatak, sodyum kabi, kucuk modul, yuzer santral, motor, kamyon). Eski: modeller/yakit_yolu.py (kamp atesi, havuz, kuru kap, saha, derin depo). Eski: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b16"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-16", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 16"
SENARYO = os.path.join(ROOT, "bolum-16", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-16", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


# ================================================================= Bolum 16 ortak
import uc_cer as UC, uc_mil as UM, uc_ders as UD, uc_olc as UO, uc_bom as UB, tmi as TM, lisans as LI, yakit_yolu as YY
import bolum11 as E11, bolum12 as E12, bolum13 as E13, bolum15 as E15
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


san, cek, ic_, konf, topl, kiyi, yok, n_et = E15.san, E15.cek, E15.ic_, E15.konf, E15.topl, E15.kiyi, E15.yok, E15.n_et
_kap = E15._kap


def _w(k, L):
    return {a: at(k, b) for a, b in L.items()}


def gun(u, fn, *a, golge=((0, 0, 0), 14), aksam=0.0, **k):
    S = gun_sahne(golge=golge, aksam=aksam)
    fn(S, *a, **k)
    return S


def masa(fn, *a):
    return masa_sahne(fn, *a)


ML = dict(yakin=0.02, uzak=20)


# ================================================================= SAHNE 1 · Akla ilk gelen goruntu
S1 = _w(0, dict(cog="Çoğu insanın", film="Filmlerde", bu="Bu korku", iki="İkisinin de", ura="İkisinde de", son="Üstelik son", cer="Çernobil'de çatı", fuk="Fukuşima'da üç", o="O zaman", bir="Bir nükleer santral", ulu="Uluslararası", cev="Cevap iki", kes="Kesinlikle", ust="Üstelik sebep", seb="Sebep, doğrudan", ama="Ama bu cevap", cun="Çünkü o", oyl="Öyleyse", ve="Ve bombada", bunu="Bunu anlamak", col="Sonra çölün", en="En sonda"))


def _safak(u, cam):
    return santral_gun(u, cam, steam=0.04, aksam=0.7)


s1_safak = cek("s1_safak", _safak, 0, S1["bu"], (-190, 60, 290), (-120, 46, 240), (10, 28, 0), fov=44, uzak=12000, yaz=(("Santral = bomba?", S1["cog"] + 1.0, S1["bu"] + 0.1, 170, 58),))
s1_ura = cek("s1_ura", lambda u, c: masa(UO.pelet, u), S1["bu"], S1["son"], (0.12, 0.12, 0.18), (0.02, 0.085, 0.13), (0, 0.012, 0), fov=38, yakin=0.01, uzak=20, yaz=(("Aynı kelime, aynı element", S1["ura"] - 0.8, S1["son"] + 0.1, 150, 50),))
s1_cer = cek("s1_cer", lambda u, c: E12.cer(u, c, hasar=True, duman=0.8), S1["son"], S1["fuk"], (230, 150, 210), (190, 134, 195), (72, 58, 0), fov=42, uzak=9000, yaz=(("Çernobil · 1986", S1["cer"] - 0.4, S1["fuk"] + 0.1, 170, 52),))
s1_kiyi = cek("s1_kiyi", lambda u, c: kiyi(u, (1, 3, 4)), S1["fuk"], S1["o"], (-300, 70, 160), (-270, 58, 140), (-80, 24, -40), fov=46, uzak=9000, yaz=(("Fukuşima · 2011", S1["fuk"] + 0.2, S1["o"] + 0.1, 170, 52),))
s1_soru = cek("s1_soru", lambda u, c: ic_(UB.uc_kutu, u, (0.0, 1, 1)), S1["o"], S1["ulu"], (3.4, 3.0, 7.0), (2.0, 2.6, 6.2), (1.5, 1.1, 0), fov=44, yaz=(("Bomba gibi patlayabilir mi?", S1["bir"] + 0.4, S1["ulu"] + 0.1, 130, 58),))
s1_der = cek("s1_dergi", lambda u, c: masa(E15._kitap, u), S1["ulu"], S1["ust"], (-0.14, 0.50, 0.46), (0.10, 0.36, 0.32), (0, 0.01, 0), (0.07, 0.01, 0.0), fov=40, yaz=(("IAEA · 1988", S1["ulu"] + 0.6, S1["cev"] + 0.1, 130, 54), ("“Kesinlikle hayır”", S1["kes"], S1["ust"] + 0.1, 130, 66)), **ML)
s1_fiz = cek("s1_fizik", lambda u, c: ic_(UB.agac, u, (u - S1["ust"]) * 1.1), S1["ust"], S1["ama"], (1.6, 3.0, 9.6), (-0.6, 2.6, 8.6), (0, 2.2, 0), fov=46, yaz=(("Sebep: doğrudan fizik", S1["seb"], S1["ama"] + 0.1, 130, 56),))


def _yik(u, cam):
    return kiyi(u, (1, 3, 4))


s1_yik = cek("s1_yikik", _yik, S1["ama"], S1["bunu"], (-250, 60, 60), (-222, 52, 38), (-140, 26, -40), fov=46, uzak=9000, yaz=(("Patlayan neydi?", S1["oyl"], S1["ve"] + 0.1, 160, 58), ("Bombada olup santralde olmayan ne?", S1["ve"] + 0.2, S1["bunu"] + 0.1, 160, 50)))
s1_tab = cek("s1_tablet", lambda u, c: masa(UO.pelet, u), S1["bunu"], S1["col"], (-0.04, 0.05, 0.10), (-0.01, 0.034, 0.07), (0.0, 0.012, 0), fov=36, yakin=0.01, uzak=20)
s1_col = cek("s1_col", lambda u, c: gun(u, UB.boraks, u, 0.0), S1["col"], S1["en"], (5.0, 3.4, 15), (3.6, 2.8, 12.6), (0, 1.0, 0), fov=46, uzak=2000)
s1_amp = cek("s1_ampul", lambda u, c: ic_(UB.ampuller, u, clamp01((u - S1["en"]) / 3.0)), S1["en"], DURS[0] + 2, (1.6, 2.0, 7.6), (0.4, 1.7, 6.8), (0, 1.7, 0), fov=46, yaz=(("Bombadan ampule", S1["en"] + 1.2, DURS[0] + 1, 130, 54),))


def scene1(t, u):
    return shots(u, [(-2, s1_safak), (S1["bu"] - 0.4, s1_ura), (S1["son"] - 0.4, s1_cer), (S1["fuk"] - 0.4, s1_kiyi), (S1["o"] - 0.4, s1_soru), (S1["ulu"] - 0.4, s1_der), (S1["ust"] - 0.4, s1_fiz), (S1["ama"] - 0.4, s1_yik), (S1["bunu"] - 0.4, s1_tab), (S1["col"] - 0.4, s1_col), (S1["en"] - 0.4, s1_amp)], xf=0.7)


# ================================================================= SAHNE 2 · Yuz atomdan besi
S2 = _w(1, dict(ici="İçinde iki", biri="Biri kolay", obur="Öbürü ise", dog="Doğadan", san="Santral için", yak="Yaklaşık yüzde", taze="Taze yakıtta", simdi="Şimdi karşı", sil="Silahlarda", goz="Gözünde", bir="Birinci meydanda haberi", iki="İkinci meydanda ise", an="Birinci meydanda haber bir", ikn="İkincisinde", iste="İşte reaktör", cub="Yakıt çubuklarının", ame="Amerikan", rea="Reaktör yakıtı", bom="Bomba gibi", yani="Yani düzeni", tam="Tam tersine", ama="Ama tek fark"))
s2_tab = cek("s2_tablet", lambda u, c: masa(UO.pelet, u), 0, S2["ici"], (0.10, 0.10, 0.15), (0.03, 0.06, 0.10), (0.0, 0.012, 0), fov=38, yakin=0.01, uzak=20, yaz=(("Yakıt tableti", 0.6, S2["ici"] + 0.1, 140, 50),))
s2_iki = cek("s2_iki", lambda u, c: ic_(UB.izgara, u, 0.0 + fade(u, S2["biri"], S2["biri"] + 0.8)), S2["ici"], S2["dog"], (-0.6, 1.2, 2.0), (-0.1, 1.5, 2.5), (-0.45, 0.1, -0.2), fov=42, yaz=(("Turuncu: uranyum-235, kolay bölünür", S2["biri"] + 0.4, S2["obur"] + 0.1, 130, 48), ("Gri: seyirci", S2["obur"] + 0.2, S2["dog"] + 0.1, 130, 48, WHITE)))
s2_izg = cek("s2_izgara", lambda u, c: ic_(UB.izgara, u, 1), S2["dog"], S2["san"], (0.4, 2.8, 4.0), (0.0, 6.0, 6.2), (0, 0, 0), fov=46, yaz=(("Doğada: 1.000 atomda 7", S2["dog"] + 0.8, S2["san"] + 0.1, 120, 54),))


def _ku(img, u, cam):
    son = S2["goz"] + 0.1
    for x, t, k in ((UB.KX[0], "Doğal: 1'den az", "san"), (UB.KX[1], "Santral: 5'ten az", "yak"), (UB.KX[2], "Silah: 90'dan çok", "sil")):
        n_et(img, cam, (x, 0.0, 1.2), t, win(u, S2[k] + 0.6, son), 70, 40)
    ad(img, "Her 100 atomda", win(u, S2["san"] + 0.4, son), 120, 46, WHITE)


s2_kut = cek("s2_kutu", lambda u, c: ic_(UB.uc_kutu, u, (1, (u - S2["san"] - 0.3) / 1.8, (u - S2["simdi"] - 0.2) / 2.0)), S2["san"], S2["goz"], (-2.6, 2.8, 8.6), (1.6, 3.0, 8.8), (-0.4, 0.95, 0), (0.2, 0.95, 0), fov=44, ek=_ku)


def _mey(u):
    a = clamp01((u - S2["bir"] - 0.4) / 2.6)
    if u > S2["an"] - 0.3:
        a = clamp01((u - S2["an"] + 0.2) / 1.3)
    b = clamp01((u - S2["iki"] - 0.6) / 3.0)
    return a, b


s2_mey = cek("s2_meydan", lambda u, c: ic_(UB.meydanlar, u, *_mey(u), r=9), S2["goz"], S2["iste"], (-2.2, 6.6, 10.6), (1.4, 6.0, 10.2), (-0.4, 0.2, 0.2), (0.6, 0.2, 0.2), fov=46, yaz=(("Herkes konuşuyor", S2["bir"] + 0.6, S2["iki"] + 0.1, 130, 50), ("100 kişiden 5'i konuşuyor", S2["iki"] + 1.2, S2["an"] + 0.1, 130, 50)))
s2_kalp = cek("s2_kalp", lambda u, c: _kap(u, 12.2, 0.0, 0, 0.7), S2["iste"], S2["ame"], (3.0, 9.4, 17), (1.0, 8.0, 12.5), (0, 7.6, 0), fov=44, uzak=200, yaz=(("Reaktör: haberi canlı tutan düzen", S2["iste"] + 0.6, S2["ame"] + 0.1, 130, 48),))
s2_kit = cek("s2_kitap", lambda u, c: masa(E15._kitap, u), S2["ame"], S2["yani"], (0.16, 0.48, 0.44), (0.04, 0.38, 0.36), (0.03, 0.01, 0), fov=40, yaz=(("“Tepkimeyi ancak sürdürecek kadar yoğun”", S2["rea"] + 0.4, S2["bom"] + 0.1, 130, 46), ("“Patlamak için fazla seyreltik”", S2["bom"] + 0.2, S2["yani"] + 0.1, 130, 50)), **ML)
s2_son = cek("s2_soner", lambda u, c: ic_(UB.meydanlar, u, 0.0, 1 - fade(u, S2["yani"] + 0.6, S2["tam"] + 0.8), r=9), S2["yani"], S2["ama"], (6.6, 3.0, 6.4), (5.4, 2.6, 5.4), (3.3, 0.4, 0), fov=44, yaz=(("Düzen bozulursa söner", S2["tam"] - 0.4, S2["ama"] + 0.1, 130, 52),))
s2_zam = cek("s2_zaman", lambda u, c: ic_(UB.agac, u, 0.4 + 2.2 * (u - S2["ama"])), S2["ama"], DURS[1] + 2, (-1.4, 3.2, 9.0), (0.4, 2.8, 8.4), (0, 2.2, 0), fov=46, yaz=(("2. fark: zaman", S2["ama"] + 1.0, DURS[1] + 1, 130, 56),))


def scene2(t, u):
    return shots(u, [(-2, s2_tab), (S2["ici"] - 0.4, s2_iki), (S2["dog"] - 0.4, s2_izg), (S2["san"] - 0.4, s2_kut), (S2["goz"] - 0.4, s2_mey), (S2["iste"] - 0.4, s2_kalp), (S2["ame"] - 0.4, s2_kit), (S2["yani"] - 0.4, s2_son), (S2["ama"] - 0.4, s2_zam)], xf=0.7)


# ================================================================= SAHNE 3 · Zaman farki
S3 = _w(2, dict(biratom="Bir atom", rea="Reaktörde kural", bire="Bire bir", faz="Fazla nötron", say="Sayı artmaz", cal="Çalıştırırken", bom="Bombada ise", hes="Bir hesap", n1="Bir nötron ikiye", her="Her adım", dol="Saniyenin binde", ama="Ama doğa", aci="Açığa çıkan ısı", par="Parçalar", boma="Bombada bu itmeye", but="Bütün iş", yok="Reaktörde böyle", buy="Bu yüzden", top="Açığa çıkan toplam", kis="Kısacası", reai="Reaktör ise", hat="Hatta"))
s3_atom = cek("s3_atom", lambda u, c: E13.fisyon_kare(u, c, per=4.4), 0, S3["rea"], (6, 4, 21), (3, 3, 17), (0, 0, 0), fov=44, uzak=200, yaz=(("1 atom bölünür, nötronlar saçılır", S3["biratom"] + 0.4, S3["rea"] + 0.1, 140, 48),))
s3_sira = cek("s3_sira", lambda u, c: ic_(UB.sira, u, clamp01((u - S3["rea"]) / (S3["bom"] - S3["rea"] + 1)), fade(u, S3["faz"], S3["faz"] + 1.0)), S3["rea"], S3["bom"], (-2.6, 3.2, 8.6), (2.2, 3.0, 8.6), (-0.6, 0.8, -0.2), (0.5, 0.8, -0.2), fov=46, yaz=(("1 → 1 → 1", S3["bire"], S3["faz"] + 0.1, 130, 72), ("Fazlasını kontrol çubuğu yutar", S3["faz"] + 0.3, S3["say"] + 0.1, 130, 48, WHITE), ("Güç aynı kalır", S3["say"] + 0.4, S3["cal"] + 0.1, 130, 52), ("Değişim: çok yavaş", S3["cal"] + 0.6, S3["bom"] + 0.1, 130, 50)))


def _ag(u):
    if u < S3["n1"]:
        return 1.0 * fade(u, S3["bom"], S3["bom"] + 0.6)
    return 1 + 3.0 * clamp01((u - S3["n1"]) / 3.0) + 2.4 * clamp01((u - S3["dol"]) / 1.6)


s3_agac = cek("s3_agac", lambda u, c: ic_(UB.agac, u, _ag(u)), S3["bom"], S3["ama"], (0.6, 3.6, 5.6), (-0.8, 3.0, 9.6), (0, 3.4, 0), (0, 2.2, 0), fov=46, yaz=(("1 → 2 → 4 → 8", S3["n1"] + 0.2, S3["her"] + 0.1, 130, 72), ("Her adım: saniyenin 1 milyonda 1'i", S3["her"] + 0.2, S3["dol"] + 0.1, 130, 48), ("Astronomik bir sayı", S3["dol"] + 1.4, S3["ama"] + 0.1, 130, 54)))
s3_par = cek("s3_parca", lambda u, c: ic_(UB.parcalar, u, (u - S3["aci"] - 0.6) / 3.4), S3["ama"], S3["boma"], (1.8, 2.8, 6.4), (2.4, 3.2, 8.4), (0, 1.6, 0), fov=44, yaz=(("Isı parçaları iter", S3["aci"] + 0.4, S3["par"] + 0.1, 130, 54), ("Ayrılınca tepkime durur", S3["par"] + 0.2, S3["boma"] + 0.1, 130, 52)))
s3_tut = cek("s3_tut", lambda u, c: ic_(UB.parcalar, u, 0.10 + 0.05 * math.sin(u * 5)), S3["boma"], S3["yok"], (-2.2, 2.4, 6.2), (-1.4, 2.1, 5.2), (0, 1.7, 0), fov=44, yaz=(("Bomba: bir an daha bir arada tut", S3["but"], S3["yok"] + 0.1, 130, 48),))
s3_rea = cek("s3_reaktor", lambda u, c: _kap(u, 12.2, 0.1, 0, 0.7), S3["yok"], S3["buy"], (-3.4, 9.6, 18), (-1.8, 8.6, 15.5), (0, 7.8, 0), fov=44, uzak=200, yaz=(("Reaktörde böyle bir düzenek yok", S3["yok"] + 0.4, S3["buy"] + 0.1, 130, 50),))
s3_dag = cek("s3_dagit", lambda u, c: ic_(UB.parcalar, u, (u - S3["buy"] - 1.4) / 7.0), S3["buy"], S3["kis"], (2.6, 2.2, 6.0), (3.6, 3.0, 8.0), (0, 1.5, 0), fov=44, yaz=(("Kendini hemen dağıtır", S3["buy"] + 1.6, S3["top"] + 0.1, 130, 50), ("Enerji: on binlerce kat az", S3["top"] + 0.6, S3["kis"] + 0.1, 130, 54)))
s3_kis = cek("s3_kisaca", lambda u, c: ic_(UB.sira, u, ((u - S3["kis"]) / 9.0) % 1.0, 1.0), S3["kis"], DURS[2] + 2, (3.4, 3.2, 8.4), (0.4, 2.8, 8.0), (0.5, 0.8, -0.2), (0, 0.8, -0.2), fov=46, yaz=(("Reaktör karşı koymayı yenmez, kullanır", S3["reai"] + 0.6, DURS[2] + 1, 130, 48),))


def scene3(t, u):
    return shots(u, [(-2, s3_atom), (S3["rea"] - 0.4, s3_sira), (S3["bom"] - 0.4, s3_agac), (S3["ama"] - 0.4, s3_par), (S3["boma"] - 0.4, s3_tut), (S3["yok"] - 0.4, s3_rea), (S3["buy"] - 0.4, s3_dag), (S3["kis"] - 0.4, s3_kis)], xf=0.7)


# ================================================================= SAHNE 4 · Fizigin freni
S4 = _w(3, dict(hiz="Hızlandıkça", sur="Sürücü", bug="Bugün yaygın", bir="Birincisi yakıtın", isi="Yakıt ısındıkça", bun="Bunun için", iki="İkincisi suda", not_="Nötronları", su="Su kaybolursa", kul="Kulağa", tep="Tepkimenin durması", yak="Yakıtın içindeki", fuk="Fukuşima'yı", yan="Bir de bu", ora="Orada su", son="Sonuç, gücün", peki="Peki bu", hay="Hayır. Açığa", sonra="Sonra kalp", yani="Yani tarihin", o="Ama o son", bunu="Bunun nasıl"))


def _bis(u, cam):
    q = clamp01((u + 1) / (S4["bug"] + 1))
    x = -5.5 + 9.0 * (1 - (1 - q) ** 1.8)
    return gun(u, UB.yokus, u, x, fade(u, S4["hiz"], S4["sur"]), golge=((x, 0, 0), 12))


s4_bis = cek("s4_bis", _bis, 0, S4["bug"], (-3.6, 2.6, 5.6), (4.4, 0.6, 5.0), (-4.0, 1.1, 0), (3.2, 0.0, 0), fov=48, uzak=900, yaz=(("Hızlandıkça kendiliğinden fren", S4["hiz"] + 0.3, S4["bug"] + 0.1, 160, 50),))
s4_kap = cek("s4_kap", lambda u, c: _kap(u, 12.2, 0.0, 0, 0.6), S4["bug"], S4["bir"], (4.4, 9.8, 20), (2.6, 9.0, 17), (0, 7.8, 0), fov=44, uzak=200, yaz=(("2 doğal fren", S4["bug"] + 1.2, S4["bir"] + 0.1, 130, 56),))


def _isn(u, cam):
    k = fade(u, S4["bir"] + 0.6, S4["iki"] - 0.8)
    S = _kap(u, 12.2, 0.75 * k, 0, 0.6 + 0.6 * k)
    return S


s4_isi = cek("s4_isi", _isn, S4["bir"], S4["iki"], (-1.8, 8.6, 11), (-0.6, 8.0, 9.2), (0, 7.8, 0), fov=44, uzak=200, yaz=(("1 · Yakıt ısınır → tepkime yavaşlar", S4["isi"], S4["iki"] + 0.1, 130, 50),))


def _sug(u):
    return clamp01((u - S4["su"]) / max(2.0, S4["fuk"] - S4["su"]))


s4_su = cek("s4_su", lambda u, c: _kap(u, 12.2 - 5.6 * _sug(u), 0.55 * _sug(u), 0, 1.0), S4["iki"], S4["fuk"], (-3.6, 9.8, 19), (-1.2, 8.4, 15.5), (0, 7.8, 0), fov=44, uzak=200, yaz=(("2 · Su nötronları yavaşlatır", S4["not_"], S4["su"] + 0.1, 130, 50), ("Su gider → tepkime durur", S4["su"] + 0.3, S4["kul"] + 0.1, 130, 54), ("Ama ısı kalır", S4["tep"] + 0.6, S4["fuk"] + 0.1, 130, 58)))
s4_fuk = cek("s4_fuk", lambda u, c: _kap(u, 5.8, 1.0, 0.6, 0.4), S4["fuk"], S4["yan"], (1.8, 9.0, 17), (0.8, 8.2, 15), (0, 7.6, 0), fov=44, uzak=200, yaz=(("Fukuşima: kalan ısı", S4["fuk"] + 0.3, S4["yan"] + 0.1, 130, 52),))


def _guc(img, u, cam):
    k = fade(u, S4["son"] + 0.4, S4["son"] + 4.0)
    guc_cubugu(img, 1700, 320, 440, 0.03 + 0.95 * k ** 2, win(u, S4["ora"], S4["hay"] + 0.1), "GÜÇ")


s4_cer = cek("s4_cerkalp", lambda u, c: E12.kalp_sahne(u, k=0.0, buhar=0.2 + 0.7 * fade(u, S4["ora"], S4["son"]), kor=0.15 + 0.8 * fade(u, S4["son"] + 0.4, S4["son"] + 4.0)), S4["yan"], S4["hay"], (-5, 6.6, 18), (-2.0, 5.4, 14.5), (0, 3.9, 0), fov=46, uzak=120, yaz=(("Çernobil: fren yanlış kurulmuştu", S4["yan"] + 0.8, S4["son"] + 0.1, 130, 50), ("4 saniyede × 1.000", S4["son"] + 0.6, S4["hay"] + 0.1, 130, 64)), ek=_guc)
s4_ener = cek("s4_enerji", lambda u, c: ic_(UB.parcalar, u, (u - S4["sonra"] + 0.4) / 2.4), S4["hay"], S4["yani"], (2.0, 2.6, 6.6), (3.0, 3.0, 8.0), (0, 1.6, 0), fov=44, yaz=(("Isı ≈ 2 dakikadan kısa üretim", S4["hay"] + 1.0, S4["sonra"] + 0.1, 130, 50), ("Kalp dağıldı, tepkime bitti", S4["sonra"] + 0.2, S4["yani"] + 0.1, 130, 50)))
s4_cati = cek("s4_cati", lambda u, c: E12.cer(u, c, hasar=True, duman=1.0), S4["yani"], S4["bunu"], (210, 140, 190), (150, 118, 160), (72, 60, 0), fov=42, uzak=9000, yaz=(("Son sözü fizik söyledi", S4["yani"] + 1.6, S4["o"] + 0.1, 170, 52), ("Ama bina çoktan yıkılmıştı", S4["o"] + 0.4, S4["bunu"] + 0.1, 170, 50, WHITE)))
s4_col = cek("s4_x", lambda u, c: gun(u, UB.boraks, u, 0.0), S4["bunu"], DURS[3] + 2, (9, 6.0, 26), (6.5, 4.6, 20), (0, 1.0, -1), fov=46, uzak=2000)


def scene4(t, u):
    return shots(u, [(-2, s4_bis), (S4["bug"] - 0.4, s4_kap), (S4["bir"] - 0.4, s4_isi), (S4["iki"] - 0.4, s4_su), (S4["fuk"] - 0.4, s4_fuk), (S4["yan"] - 0.4, s4_cer), (S4["hay"] - 0.4, s4_ener), (S4["yani"] - 0.4, s4_cati), (S4["bunu"] - 0.4, s4_col)], xf=0.7)


# ================================================================= SAHNE 5 · Bilerek yok edilen reaktor
S5 = _w(4, dict(ame="Amerika'nın", ort="Ortasında", adi="Adı", kuc="Küçük bir", gor="Görevini", kon="Kontrol çubuğunu", alan="Alan boşaltılıyor", yuk="Yüksek hızlı", tah="Tahmin şu", cub="Çubuk fırlıyor", guc="Güç, saniyenin", tav="Ve tavana", nuk="Nükleer kısım", ama="Ama yakıt erimiş", su="Su bir anda", pat="Ve tank", mek="Yaklaşık bir ton", yak="Yakıt parçaları", ene="Açığa çıkan enerji", kim="Kimse yaralanmıyor", top="Ama toprak", cak="Yaklaşık bir futbol", den="Deney iki", rea="Reaktör bir atom", ver="Verdiği", kiz="Ama kızgın", otz="Otuz iki"))


def _ova(u, cam):
    S = gun_sahne(golge=((0, 0, 0), 14), aksam=0.0)
    UB.boraks(S, u, 0.0)
    return S


s5_ova = cek("s5_ova", _ova, 0, S5["kuc"], (16, 7.5, 38), (7, 4.0, 19), (0, 3.4, -6), (0, 1.0, -1), fov=46, uzak=2000, yaz=(("22 Temmuz 1954 · Idaho", 0.8, S5["ort"] + 0.1, 170, 56), ("BORAX-I", S5["adi"], S5["kuc"] + 0.1, 170, 64)))
s5_kes = cek("s5_x", lambda u, c: gun(u, UB.boraks, u, 0.12 * fade(u, S5["kon"], S5["alan"])), S5["kuc"], S5["alan"], (3.2, 2.4, 11), (1.4, 0.8, 8.4), (0, 0.2, 0), (0, -0.7, 0), fov=46, uzak=2000, yaz=(("Çubuğu bir anda fırlatırsak?", S5["kon"] + 0.4, S5["alan"] + 0.1, 150, 52),))


def _krv(u, cam):
    S = gun_sahne(golge=((0, 1, -14), 14))
    UB.duzluk(S)
    UB.karavan(S, TRS((-1, 0, -14), ry(0.35)), u)
    return S


s5_kar = cek("s5_kar", _krv, S5["alan"], S5["cub"], (4.6, 2.4, -2.0), (3.4, 2.0, -5.4), (0.2, 1.4, -14), (1.6, 1.5, -13), fov=46, uzak=2000, yaz=(("Uzaktan yönetim", S5["alan"] + 0.6, S5["tah"] + 0.1, 160, 50), ("Tahmin: yakıtın %4'ü eriyecek", S5["tah"] + 0.3, S5["cub"] + 0.1, 160, 50)))
_ph = S5["pat"] - 0.2


def _gz(u):
    return fade(u, S5["guc"], S5["tav"]) * (1 - 0.8 * fade(u, S5["tav"], S5["tav"] + 0.6)) + 0.10


def _egri(img, u, cam):
    a = win(u, S5["guc"] - 0.2, S5["su"] + 0.1)
    if a <= 0:
        return
    x0, y0, w, h = 1330, 760, 440, 400
    kutu(img, x0 - 50, y0 - h - 90, x0 + w + 50, y0 + 60, a, op=0.72)
    etiket(img, "GÜÇ", x0 + w / 2, y0 - h - 46, a, 34, WHITE)
    cizgi(img, (x0, y0), (x0 + w, y0), a, WHITE, 3)
    cizgi(img, (x0, y0), (x0, y0 - h), a, WHITE, 3)
    f = clamp01((u - S5["guc"]) / max(2.0, S5["nuk"] - S5["guc"] + 0.6))
    q = lambda s: (x0 + w * s, y0 - h * 0.92 * (math.exp((s - 0.62) * 13) if s < 0.62 else math.exp(-(s - 0.62) * 22)) - 4)
    N = 90
    for i in range(int(N * f)):
        cizgi(img, q(i / N), q((i + 1) / N), a, AMBER, 5)


s5_cub = cek("s5_cub", lambda u, c: gun(u, UB.boraks, u, (u - S5["cub"]) / 0.35, None, _gz(u)), S5["cub"], S5["su"], (2.4, 1.4, 9.6), (2.0, 0.6, 8.2), (1.2, -0.2, 0), (1.2, -0.6, 0), fov=46, uzak=2000, yaz=(("Nükleer kısım burada bitti", S5["nuk"] + 0.1, S5["ama"] + 0.1, 130, 54), ("Erimiş yakıt + su", S5["ama"] + 0.2, S5["su"] + 0.1, 130, 54)), ek=_egri)


def _bpt(u, cam):
    S = gun_sahne(golge=((0, 4, 0), 18))
    y = u - _ph
    tp = 1.36 * (1 - math.exp(-max(0, y) / 1.6))                             # yuksek hizli kamera gibi: mekanizma tepede asili kalir
    UB.boraks(S, u, 1.0, tp if y > 0 else None, 0.25)
    return S


s5_pat = cek("s5_pat", _bpt, S5["su"], S5["kim"], (3.0, 3.0, 14), (6.5, 6.0, 29), (0, 1.4, 0), (0, 5.6, 0), fov=48, uzak=2000, yaz=(("Su bir anda buhar", S5["su"], _ph + 0.2, 940, 54), ("≈ 1 ton → 9 metre yukarı", S5["mek"] + 0.3, S5["yak"] + 0.1, 940, 54), ("Parçalar: 60 metre", S5["yak"] + 0.2, S5["ene"] + 0.1, 940, 52), ("Enerji: tahminin çok üstünde", S5["ene"] + 0.3, S5["kim"] + 0.1, 940, 50)))


def _cet(img, u, cam):
    son = S5["den"] + 0.1
    n_et(img, cam, (-6.3, 0, 5.2), "Çakılla örtülen alan", win(u, S5["top"] + 1.0, son), 50, 40, WHITE)
    n_et(img, cam, (6.3, 0, 3.6), "Futbol sahası", win(u, S5["cak"] + 0.2, son), 90, 40)


s5_cak = cek("s5_cakil", lambda u, c: gun(u, UB.cakil, u, (u - S5["kim"] - 1.2) / 3.0, golge=((0, 0, 0), 16)), S5["kim"], S5["den"], (0, 11, 15), (0.8, 16, 13), (0, 0, 0.8), fov=46, uzak=400, ek=_cet)
s5_sak = cek("s5_sandik", lambda u, c: ic_(UB.sandiklar, u, 0.0), S5["den"], S5["kiz"], (-1.0, 1.7, 5.6), (-2.2, 1.3, 4.6), (-3.2, 0.35, 2.2), fov=44, yaz=(("Bomba gibi davranmadı", S5["rea"] + 0.2, S5["ver"] + 0.1, 130, 54), ("Hasar: birkaç kg patlayıcı kadar", S5["ver"] + 0.3, S5["kiz"] + 0.1, 130, 50)))
s5_buh = cek("s5_y", lambda u, c: _bpt(_ph + 0.2 + 0.5 * (u - S5["kiz"]), c), S5["kiz"], S5["otz"], (2.4, 2.4, 11), (3.2, 3.0, 14), (0, 1.4, 0), (0, 2.8, 0), fov=46, uzak=2000, yaz=(("Kızgın yakıt + su = buhar patlaması", S5["kiz"] + 0.6, S5["otz"] + 0.1, 940, 50),))
s5_son = cek("s5_z", lambda u, c: E12.cer(u, c), S5["otz"], DURS[4] + 2, (-190, 90, 300), (-120, 70, 260), (20, 34, 0), fov=42, uzak=9000, yaz=(("32 yıl sonra", S5["otz"] + 0.2, DURS[4] + 1, 170, 56),))


def scene5(t, u):
    return shots(u, [(-2, s5_ova), (S5["kuc"] - 0.4, s5_kes), (S5["alan"] - 0.4, s5_kar), (S5["cub"] - 0.4, s5_cub), (S5["su"] - 0.4, s5_pat), (S5["kim"] - 0.4, s5_cak), (S5["den"] - 0.4, s5_sak), (S5["kiz"] - 0.4, s5_buh), (S5["otz"] - 0.4, s5_son)], xf=0.7)


# ================================================================= SAHNE 6 · O halde ne patladi
S6 = _w(5, dict(cer="Çernobil. Güç", bu="Bu parçalar", sok="Şok dalgası", yani="Yani ilk", mek="Mekanik gücü", kuc="Küçük bir atom", bkc="Birkaç yüz kilogram ile", biri="Biri bir binayı", fuk="Fukuşima. Orada", tep="Tepkime bitmişti", kil="Ama ısınan", gaz="Gaz binanın", evt="Evet, bu", simdi="Şimdi en", bom="Bomba gibi patlamaz", cun="Çünkü santral", ici="İçeridekinin", yik="Çernobil'de yıkım", dag="Ama dağılan", yir="Fukuşima'da yirmi", dem="Demek ki", dog="Doğru soru şu: İçin", kor="Koruma binaları", peki="Peki bombadaki", bul="Buluştu"))
s6_kal = cek("s6_kalp", lambda u, c: E12.kalp_sahne(u, k=0.0, buhar=0.3 + 0.6 * fade(u, S6["bu"], S6["sok"]), kor=0.3 + 0.65 * fade(u, S6["cer"], S6["bu"])), 0, S6["bu"], (4, 6.2, 17), (1.6, 5.2, 13), (0, 3.9, 0), fov=46, uzak=120, yaz=(("Çernobil", S6["cer"] - 0.2, S6["bu"] + 0.1, 130, 60),))
s6_cer = cek("s6_cer", lambda u, c: E12.cer(u, c, hasar=True, duman=1.0), S6["bu"], S6["mek"], (200, 140, 180), (150, 112, 150), (72, 60, 0), fov=42, uzak=9000, yaz=(("Su → buhar → şok dalgası", S6["bu"] + 0.6, S6["yani"] + 0.1, 170, 52), ("Patlayan: buhar", S6["yani"] + 0.2, S6["mek"] + 0.1, 170, 60)))
s6_san = cek("s6_sandik", lambda u, c: ic_(UB.sandiklar, u, (u - S6["kuc"]) / 1.6, r=20), S6["mek"], S6["fuk"], (-2.6, 1.6, 5.8), (-1.6, 4.4, 10.5), (-3.0, 0.4, 2.0), (3.0, 0.4, 0), fov=50, uzak=200, yaz=(("Çernobil: birkaç yüz kg", S6["mek"] + 0.4, S6["kuc"] + 0.1, 120, 52), ("Küçük bomba: on binlerce ton", S6["kuc"] + 0.6, S6["bkc"] + 0.1, 120, 52), ("Biri bina · öbürü şehir", S6["biri"], S6["fuk"] + 0.1, 120, 54)))


def _klf(u, cam):
    S = studyo(u)
    S.items = []
    FK.kilif(S, u, 0.95, 1.0)
    return S


s6_kil = cek("s6_kilif", _klf, S6["fuk"], S6["gaz"], (2.4, 1.6, 13), (-0.6, 1.4, 10.4), (0, -0.1, 0), (0, 0.6, 0), fov=44, yaz=(("Fukuşima: tepkime çoktan durmuştu", S6["fuk"] + 0.6, S6["kil"] + 0.1, 130, 48), ("Kızgın kılıf + su → hidrojen", S6["kil"] + 0.6, S6["gaz"] + 0.1, 130, 52)))
_th = S6["evt"] - 0.8


def _h2p(u, cam):
    S = san(((-146, 30, -40), 150), 0.8)
    FK.santral_kiyi(S, u, hasar=() if u < _th else (1,), enkaz=True)
    FK.patlama(S, u, 1, u - _th)
    return S


s6_h2 = cek("s6_h2", _h2p, S6["gaz"], S6["simdi"], (-280, 56, 130), (-292, 66, 156), (-146, 44, -40), fov=46, uzak=9000, yaz=(("Patlayan: hidrojen", S6["evt"], S6["simdi"] + 0.1, 170, 60),))
s6_bom = cek("s6_cumle", lambda u, c: _kap(u, 5.8, 1.0, 0.6, 0.4), S6["simdi"], S6["cun"], (-3.4, 9.6, 19), (-1.4, 8.6, 16), (0, 7.8, 0), fov=44, uzak=200, yaz=(("Bomba gibi patlamaz ≠ tehlikesiz", S6["bom"], S6["cun"] + 0.1, 130, 58),))


s6_har = cek("s6_har", lambda u, c: ic_(UB.yayilim, u, (u - S6["ici"]) / 6.0, r=10), S6["cun"], S6["yir"], (-5.6, 2.2, 4.6), (-0.6, 6.6, 8.4), (-4.2, 0.3, 0.8), (0, 0, 0.2), fov=46, yaz=(("Asıl sorun: içeridekinin dışarı çıkması", S6["ici"], S6["yik"] + 0.1, 120, 48), ("Yıkım dar, yayılım geniş", S6["yik"] + 0.4, S6["yir"] + 0.1, 120, 52)))
_g0, _g1 = AC.hcam(300, -0.35, 0.95, tgt=(-20, 0, 0)), AC.hcam(460, -0.35, 0.95, tgt=(-40, 0, 0))
s6_yir = cek("s6_yirmi", lambda u, c: E13.har_sahne(u, ((20, sm((u - S6["yir"] - 0.3) / 1.2)),)), S6["yir"], S6["dem"], _g0.eye, _g1.eye, (-20, 0, 0), (-40, 0, 0), fov=40, uzak=9000, yaz=(("Fukuşima: 20 km boşaltıldı", S6["yir"] + 0.4, S6["dem"] + 0.1, 140, 52),))
s6_kor = cek("s6_koruma", lambda u, c: E13.bina(u, azot=1.0, basinc=0.3, kor=0.5), S6["dem"], S6["peki"], (20, 34, 74), (10, 28, 60), (0, 23, 0), fov=44, uzak=400, yaz=(("“Bomba gibi patlar mı?” değil", S6["dem"] + 0.6, S6["dog"] + 0.1, 130, 48, WHITE), ("İçindekileri içeride tutabilir mi?", S6["dog"] + 0.4, S6["peki"] + 0.1, 130, 54)))
s6_bul = cek("s6_bulus", lambda u, c: ic_(UB.uc_kutu, u, (0, 1, 1)), S6["peki"], DURS[5] + 2, (4.2, 2.8, 6.6), (2.2, 2.4, 6.2), (1.5, 1.0, 0), fov=44, yaz=(("20 yıl boyunca buluştular", S6["bul"], DURS[5] + 1, 130, 52),))


def scene6(t, u):
    return shots(u, [(-2, s6_kal), (S6["bu"] - 0.4, s6_cer), (S6["mek"] - 0.4, s6_san), (S6["fuk"] - 0.4, s6_kil), (S6["gaz"] - 0.4, s6_h2), (S6["simdi"] - 0.4, s6_bom), (S6["cun"] - 0.4, s6_har), (S6["yir"] - 0.4, s6_yir), (S6["dem"] - 0.4, s6_kor), (S6["peki"] - 0.4, s6_bul)], xf=0.7)


# ================================================================= SAHNE 7 · Bombadan ampule
S7 = _w(6, dict(sok="Sökülen", sey="Seyreltmek", koy="Koyu bir", ama1="Ama şerbeti", yir="Yirmi yılda", bu="Bu, yaklaşık", bir="Bir dönem", yani="Yani bombanın", once="Ama önce", simdi="Şimdi baştaki", art="Artık neden", yak="Yakıt fazla", isi="Isınan parçalar", onl="Onları bir", ama="Ama şunu", hid="Hidrojen patlar", ve="Ve asıl", bel="Belki şimdi", hic="Hiç kaza", evin="Evin penceresinden", cev="Cevap, bir", sir="Sıradaki", gor="Görüşmek"))
s7_konf = cek("s7_konf", lambda u, c: konf(u), 0, S7["sok"], (3.8, 3.0, 6.8), (1.4, 2.4, 5.8), (0, 0.9, -0.3), fov=48, yaz=(("1993", 0.4, S7["sok"] + 0.1, 150, 76),))
s7_kil = cek("s7_kilif", lambda u, c: ic_(UB.kiliflar, u, (u - S7["sok"] + 0.4) / max(3.0, S7["sey"] - S7["sok"])), S7["sok"], S7["sey"], (3.4, 4.8, 8.6), (1.6, 4.2, 7.8), (0, 0.6, -0.6), fov=46, yaz=(("Sökülen başlıklar → santral yakıtı", S7["sok"] + 0.8, S7["sey"] + 0.1, 130, 50),))
s7_kap = cek("s7_kap", lambda u, c: masa(UB.iki_kap, u, (u - S7["sey"] - 0.4) / 6.5), S7["sey"], S7["yir"], (0.26, 0.42, 0.88), (0.06, 0.36, 0.78), (0.02, 0.20, 0), fov=40, yaz=(("Seyreltmek kolay", S7["sey"] + 0.8, S7["ama1"] + 0.1, 960, 52), ("Koyulaştırmak: uzun ve zor", S7["ama1"] + 0.3, S7["yir"] + 0.1, 960, 50)), **ML)
s7_500 = cek("s7_ton", lambda u, c: ic_(UB.kiliflar, u, 2.0), S7["yir"], S7["bir"], (-3.6, 3.4, 7.4), (-1.0, 4.4, 8.6), (0, 0.6, -0.6), fov=46, yaz=(("20 yılda 500 ton", S7["yir"] + 0.4, S7["bu"] + 0.1, 130, 58), ("≈ 20.000 savaş başlığı", S7["bu"] + 0.3, S7["bir"] + 0.1, 130, 58)))
s7_amp = cek("s7_ampul", lambda u, c: ic_(UB.ampuller, u, (u - S7["bir"]) / 3.5), S7["bir"], S7["yani"], (-1.8, 2.0, 7.8), (0.8, 1.7, 6.6), (0, 1.75, 0), fov=46, yaz=(("Her 10 ampulden 1'i", S7["bir"] + 1.6, S7["yani"] + 0.1, 130, 60),))
s7_don = cek("s7_kutu", lambda u, c: ic_(UB.uc_kutu, u, (0, 1, 1), fade(u, S7["once"], S7["once"] + 2.4)), S7["yani"], S7["simdi"], (4.4, 3.0, 6.8), (2.6, 2.6, 6.6), (1.5, 1.0, 0), fov=44, yaz=(("Önce bomba olma özelliği kayboldu", S7["once"] + 0.4, S7["simdi"] + 0.1, 130, 50),))
s7_saf = cek("s7_safak", _safak, S7["simdi"], S7["yak"], (-150, 50, 260), (-100, 42, 225), (10, 28, 0), fov=44, uzak=12000)
s7_ned = cek("s7_neden", lambda u, c: ic_(UB.parcalar, u, (u - S7["isi"]) / 3.0), S7["yak"], S7["ama"], (1.6, 2.6, 6.4), (2.8, 3.0, 8.0), (0, 1.6, 0), fov=44, yaz=(("Yakıt: fazla seyreltik", S7["yak"], S7["isi"] + 0.1, 130, 54), ("Isınan parçalar dağılır", S7["isi"] + 0.1, S7["onl"] + 0.1, 130, 54), ("Bir arada tutacak düzenek yok", S7["onl"] + 0.1, S7["ama"] + 0.1, 130, 52)))
s7_ic = cek("s7_iceri", lambda u, c: E13.bina(u, azot=1.0, basinc=0.3, kor=0.5), S7["ama"], S7["bel"], (-18, 32, 72), (-9, 27, 60), (0, 23, 0), fov=44, uzak=400, yaz=(("Buhar patlar · hidrojen patlar", S7["ama"] + 1.0, S7["ve"] + 0.1, 130, 50), ("Asıl mesele: içeride tutmak", S7["ve"] + 0.2, S7["bel"] + 0.1, 130, 54)))


def _pen(u, cam):
    S = gun_sahne(golge=((0, 1.4, 0), 5))
    UB.pencere(S, u)
    S.add(BOX, TRS((0, -1, -1500), s=(9000, 1, 3000)), UO.CIM)
    rng = np.random.default_rng(5)
    for i in range(34):
        x, z = rng.uniform(-90, 130), -40 - 120 * rng.uniform()
        UC.agac2(S, x, -0.5, z, rng.uniform(4, 7), i % 3, 1)
    santral.cooling_tower(S, TRS((70, -0.5, -640)), h=150)
    santral.containment_pwr(S, TRS((-30, -0.5, -600)))
    S.light((0, 2, 2.6), 6, (1.0, 0.9, 0.75), 0.8)
    return S


s7_pen = cek("s7_pen", _pen, S7["bel"], DURS[6] + 14, (0.9, 1.5, 3.6), (0.15, 1.6, 2.2), (0, 1.5, 0), (0.1, 1.62, 0), fov=50, uzak=9000, yaz=(("Yanında yaşasan ne olur?", S7["hic"] + 0.8, S7["evin"] + 0.1, 130, 52),))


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
    label(img, "BÖLÜM 17: YANINDA YAŞAMAK", X, 285, a * fade(q, 0.3, 0.9), 56, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 360, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    cizgi(img, (X - 300, 440), (X + 300, 440), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 510, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("IAEA Bulletin (1988) · IAEA Fukuşima raporu (2015)", "ABD Enerji Bakanlığı · The Harnessed Atom", "Los Alamos · Kritiklik kazaları incelemesi (2000)")):
        label(img, r, X, 575 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Santral yanında yaşar mıydın?", X, 755, a * fade(q, 1.6, 2.2), 32, WHITE, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 855 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_konf), (S7["sok"] - 0.4, s7_kil), (S7["sey"] - 0.4, s7_kap), (S7["yir"] - 0.4, s7_500), (S7["bir"] - 0.4, s7_amp), (S7["yani"] - 0.4, s7_don), (S7["simdi"] - 0.4, s7_saf), (S7["yak"] - 0.4, s7_ned), (S7["ama"] - 0.4, s7_ic), (S7["bel"] - 0.4, s7_pen)], xf=0.7)
    if u > S7["cev"] - 0.6:
        cardl(img, ["Sıradaki bölüm: Santral yanında yaşamak"], 960, 150, win(u, S7["sir"], S7["gor"] + 0.4), 52, amber=True)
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
    m = importlib.import_module("bolum16")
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
