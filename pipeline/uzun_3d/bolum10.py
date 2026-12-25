#!/usr/bin/env python3
"""Bolum 10: Reaktor turleri ve siradaki adim  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-10'
  python bolum10.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum10.py render_aralik K0 K1 cikis.mp4
  python bolum10.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-10/cizim/cues.json.
Senaryo: bolum-10/senaryo.md. Yeni modeller: modeller/turler.py (kaynar su kabi, agir su tanki, grafit, kure yatak, sodyum kabi, kucuk modul, yuzer santral, motor, kamyon). Eski: modeller/yakit_yolu.py (kamp atesi, havuz, kuru kap, saha, derin depo). Eski: modeller/acil.py (akumulator, sprey, dizel, pompa, harita), modeller/guvenlik.py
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b10"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-10", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 10"
SENARYO = os.path.join(ROOT, "bolum-10", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-10", "cizim", "kelimeler.json")) if os.path.exists(c)]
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


# ================================================================= SAHNE 1 · Ayni motor, farkli araba
D1_ = DURS[0]
S1 = dict(sabah=at(0, "Sabahın erken"), oto=at(0, "Önünden küçük"), kamyon=at(0, "Ardından ağır"), itf=at(0, "Sonra kırmızı"), biri=at(0, "Biri aileyi"),
          ucu=at(0, "Üçü de"), kaput=at(0, "Ama kaputlarını"), yakit=at(0, "yakıt yanar"), motor=at(0, "Aynı motor"), nuk=at(0, "Nükleer reaktörler"),
          ulus=at(0, "Uluslararası Atom"), hep=at(0, "Hepsinin içinde"), sezon=at(0, "Bu sezon"), ama=at(0, "Ama çoğunlukla"), bugun=at(0, "Bugün otoparkın"),
          bazi=at(0, "Bazılarının içinde"), soru=at(0, "Ve şu"))


def _gecis_x(u, t):
    return (u - t) * 13.0


def s1_yol(v, u):
    A = [("oto", _gecis_x(u, S1["oto"] + 1.6), -2.2), ("kamyon", _gecis_x(u, S1["kamyon"] + 1.6), -2.2), ("itfaiye", _gecis_x(u, S1["itf"] + 1.6), -2.2)]
    A = [a for a in A if -120 < a[1] < 160]
    cam = path(u, [(-1, (9.0, 2.1, 8.0), (-40, 3.0, -4.0), 46), (S1["oto"], (8.0, 1.9, 7.6), (-22, 2.0, -3.0), 46), (S1["biri"] + 1, (6.0, 1.9, 8.4), (-10, 1.6, -3.0), 48)], far=4000)
    S = sabah_yolu(u, A, golge=((-8, 1, 0), 30))
    return ciz(S, cam, u)


def s1_yanyana(v, u):
    t0 = S1["biri"]
    x = 60 + (u - t0) * 12.0
    A = [("itfaiye", x + 1.0, -7.0), ("kamyon", x - 1.0, -2.4), ("oto", x + 3.0, 1.6)]
    S = sabah_yolu(u, [], sehirli=False, golge=((x, 2, -2), 20))
    S.add(BOX, TRS((300, -0.045, -7.5), s=(700, 0.1, 7.5)), sehir.ASFALT)
    S.items = [it for it in S.items if not (abs(it[2][2, 3] + 5.6) < 0.08)]
    for a in A:
        arac_koy(S, *a)
    cam = path(u, [(t0 - 1, (x + 17, 3.2, 13), (x + 1, 1.8, -2.5), 44), (S1["kaput"] + 1, (x + 19, 4.4, 9.0), (x + 1, 1.7, -3.0), 42)], far=4000)
    img = ciz(S, cam, u)
    for k, (t, (tur, xx, zz)) in enumerate(((S1["biri"], A[2]), (S1["biri"] + 1.1, A[1]), (S1["biri"] + 2.0, A[0]))):
        p = proj(cam, (xx, (1.9, 4.8, 3.9)[k], zz))
        etiket(img, ("aile", "yük", "su")[k], p[0], p[1] - 34, win(u, t, S1["kaput"] + 0.2), 34, AMBER)
    return img


def s1_motor(v, u):
    t0 = S1["kaput"]
    S = ic_sahne(0.7, (0, 0.15, 0), -0.16)
    TU.motor(S, E4, u)
    m_isik(S, ((-0.5, 0.7, 0.8), 2.0, 0.9), ((0.6, 0.3, 0.7), 1.4, 0.5))
    cam = path(u, [(t0 - 1, (0.62, 0.42, 1.05), (0.02, 0.13, 0), 34), (S1["nuk"] + 1, (-0.28, 0.32, 1.00), (0.0, 0.14, 0), 34)], near=0.02, far=60)
    img = ciz(S, cam, u)
    etiket(img, "yakıt yanar → ısı → hareket", 960, 900, win(u, S1["yakit"], S1["motor"] - 0.1), 46)
    cardl(img, ["Aynı motor, farklı araba"], 960, 190, fade(u, S1["motor"], S1["motor"] + 0.6), 58, amber=True)
    return img


def s1_santral(v, u):
    t0 = S1["nuk"]
    cam = path(u, [(t0 - 1, (-200, 24, 170), (0, 30, -20), 40), (S1["hep"] + 1, (-130, 34, 150), (0, 28, -14), 38)], far=14000)
    img = ciz(santral_gun(u, cam, aksam=0.35), cam, u)
    cardl(img, ["413 reaktör · 2025 sonu"], 960, 200, win(u, S1["ulus"] + 2.4, S1["hep"] + 0.2), 54, amber=True)
    return img


def s1_fisyon(v, u):
    t0 = S1["hep"]
    cam = path(u, [(t0 - 1, (0, 4, 44), (0, 0, 0), 40), (S1["sezon"] + 1, (10, 6, 40), (0, 0, 0), 40)], far=600)
    img = fisyon_kare(u, cam, per=5.0, faz=t0 - 1.35)
    etiket(img, "bölünme → ısı → elektrik", 960, 900, win(u, t0 + 1.6, S1["sezon"] + 0.2), 48, AMBER)
    return img


def s1_devre(v, u):
    t0 = S1["sezon"]
    cam = path(u, [(t0 - 1, (-14, 20, 38), (0, 8, 0), 44), (S1["bugun"] + 1, (-6, 16, 33), (0, 7.4, 0), 44)], far=300)
    S = devre_sahne(u, akis=0.0, kap_cut=1.0)
    devre_akis_b(S, u)
    img = ciz(S, cam, u)
    etiket(img, "Basınçlı su reaktörü", 480, 250, win(u, S1["ama"] + 0.6, S1["bugun"] + 0.2), 44, AMBER)
    return img


def s1_otopark(v, u):
    t0 = S1["bugun"]
    cam = path(u, [(t0 - 1, (-50, 8, 34), (-24, 7, 0), 46), (S1["soru"], (30, 10, 44), (18, 6.5, 0), 48), (D1_ + 2, (10, 17, 66), (7.5, 8, 0), 50)], far=5000)
    img = ciz(otopark(u), cam, u)
    cardl(img, ["Aynı fikir neden", "farklı tasarlanır?"], 960, 190, fade(u, S1["soru"] + 1.0, S1["soru"] + 1.6), 54, amber=True)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_yol), (S1["biri"] - 0.4, s1_yanyana), (S1["kaput"] - 0.4, s1_motor), (S1["nuk"] - 0.4, s1_santral), (S1["hep"] - 0.4, s1_fisyon),
                     (S1["sezon"] - 0.4, s1_devre), (S1["bugun"] - 0.4, s1_otopark)], xf=0.9)


# ================================================================= SAHNE 2 · Uc secim
D2_ = DURS[1]
S2 = dict(araba=at(1, "Bir araba"), hangi=at(1, "Hangi yakıt"), kac=at(1, "Kaç tekerlek"), nasil=at(1, "Nasıl soğutacaksın"), uc=at(1, "Reaktörde de"),
          bir=at(1, "Birincisi yakıt"), iki=at(1, "İkincisi yavaşlatıcı"), oysa=at(1, "Oysa yeni"), onlari=at(1, "Onları yavaşlatan"), ucyay=at(1, "Üç yaygın"),
          son=at(1, "Üçüncüsü soğutucu"), su=at(1, "Su olabilir"), puf=at(1, "İşin püf"), sira=at(1, "Sıradan su nötronu"), buy=at(1, "Bu yüzden"),
          agir=at(1, "Ağır su ise"), oz=at(1, "O zaman"), yani=at(1, "Yani bir"), dis=at(1, "Dışarıdan bakınca"), fark=at(1, "Farkı görmek"), simdi=at(1, "Şimdi otoparka"))


def s2_araba(v, u):
    S = ic_sahne(5, (0, 1, 0), 0.0)
    arac.binek(S, TRS((0, 0, 0), ry(0.6 + u * 0.12)), col=(0.42, 0.45, 0.50), lights=0.4)
    S.add(CYL, TRS((0, 0.005, 0), s=(3.4, 0.03, 3.4)), TU.CELIK_K)
    m_isik(S, ((-4, 5, 5), 14, 0.9), ((4, 3, 4), 10, 0.5))
    cam = path(u, [(-1, (4.6, 2.3, 7.4), (0.6, 0.8, 0), 38), (S2["uc"] + 1, (3.0, 2.0, 7.6), (0.6, 0.8, 0), 38)], near=0.05, far=100)
    img = ciz(S, cam, u)
    liste(img, ["Hangi yakıt?", "Kaç tekerlek?", "Nasıl soğuyacak?"], 1500, 330, 84, [S2["hangi"], S2["kac"], S2["nasil"]], u, 44, 480)
    return img


def s2_kab(v, u):
    t0 = S2["uc"]
    cam = path(u, [(t0 - 1, (4, 8, 17), (2.0, 4.6, 0), 42), (S2["bir"] + 1, (3, 6, 12), (1.6, 4.0, 0), 42)], near=0.05, far=200)
    S = kab_sahne(u, ins=0.0, g=0.12)
    S.exposure = 1.35
    img = ciz(S, cam, u)
    a0 = fade(u, t0 + 0.6, t0 + 1.0)
    kutu(img, 1230, 300, 1810, 640, a0, op=0.66)
    for i, s in enumerate(("1 · Yakıt", "2 · Yavaşlatıcı", "3 · Soğutucu")):
        yazi_sol(img, s, 1280, 370 + 100 * i, fade(u, t0 + 0.7 + 0.5 * i, t0 + 1.1 + 0.5 * i), 50, AMBER, F_XB)
    return img


def s2_yakit(v, u):
    t0 = S2["bir"]
    cam = path(u, [(t0 - 1, (0.055, 0.045, 0.125), (0.0, 0.012, 0.012), 24), (S2["iki"] + 1, (0.020, 0.050, 0.115), (0.0, 0.018, 0.002), 25)], near=0.004, far=6, aperture=0.0009)
    img = ciz(pelet_karanlik(u), cam, u)
    etiket(img, "1 · Yakıt", 400, 230, win(u, t0, S2["iki"] + 0.2), 50, AMBER)
    etiket(img, "Doğal uranyum mu, zenginleştirilmiş mi?", 960, 900, win(u, t0 + 1.2, S2["iki"] + 0.2), 42)
    return img


def s2_yavas(v, u):
    t0 = S2["iki"]
    S, hz = yavaslama(u, u - t0 + 0.4)
    cam = path(u, [(t0 - 1, (-12, 5, 40), (-6, 0, 0), 44), (t0 + 6, (6, 4, 36), (6, 0, 0), 44), (S2["ucyay"] + 1, (2, 7, 42), (3, 0, 0), 44)], far=600, aperture=0.1)
    img = ciz(S, cam, u)
    etiket(img, "2 · Yavaşlatıcı", 440, 230, win(u, t0, S2["onlari"]), 50, AMBER)
    etiket(img, "Yavaşlatıcı = moderatör", 520, 230, win(u, S2["onlari"], S2["ucyay"] + 0.2), 46, AMBER)
    GA = win(u, t0 + 0.2, S2["ucyay"] + 0.2)
    gosterge(img, 1690, 800, 120, hz, GA, " ")
    etiket(img, "nötron hızı", 1690, 985, GA, 32)
    return img


def s2_kup(v, u):
    t0 = S2["ucyay"]
    S = ic_sahne(5, (0, 1.2, 0), 0.0)
    for i, x in enumerate((-3.4, 0.0, 3.4)):
        S.add(CYL, TRS((x, 0.2, 0), s=(1.35, 0.4, 1.35)), TU.CELIK_K)
        if i < 2:
            S.add(BOX, TRS((x, 1.25, 0), s=(1.55, 1.55, 1.55)), Mat(srgb((44, 124, 164) if i == 0 else (46, 146, 150)), 0.9, 0.0, alpha=0.34))
            for sx in (-1, 1):
                for sz in (-1, 1):
                    S.add(BOX, TRS((x + sx * 0.8, 1.25, sz * 0.8), s=(0.05, 1.66, 0.05)), TU.CELIK_A)
            TU.molekul(S, (x, 1.35, 0.0), float(i), u + i, 0.26)
            on_kabarcik(S, u, x, 0.55, 1.4, 0.66, 0.80, n=20, seed=i, r=0.028)
        else:
            for k in range(8):
                S.add(BOX, TRS((x + (0.40 if k & 1 else -0.40), 0.86 + (0.80 if k & 2 else 0.0), 0.40 if k & 4 else -0.40), s=(0.78, 0.78, 0.78)), TU.GRAFIT[k % 3])
    m_isik(S, ((-4, 5, 5), 14, 0.85), ((4, 4, 5), 12, 0.6))
    cam = path(u, [(t0 - 1, (-3.0, 2.8, 9.0), (-0.4, 1.3, 0), 42), (S2["son"] + 1, (2.2, 2.6, 8.6), (0.3, 1.3, 0), 42)], near=0.05, far=100)
    img = ciz(S, cam, u)
    for i, (ad, dt) in enumerate((("su", 1.6), ("ağır su", 2.5), ("grafit", 3.2))):
        p = proj(cam, ((-3.4, 0, 3.4)[i], 2.35, 0))
        etiket(img, ad, p[0], p[1] - 46, win(u, t0 + dt, S2["son"] + 0.2), 42, AMBER)
    return img


def s2_boru(v, u):
    t0 = S2["son"]
    cam = path(u, [(t0 - 1, (-3.4, 2.4, 7.6), (-0.4, 1.95, 0), 44), (S2["puf"] + 1, (1.8, 2.2, 7.2), (0.2, 1.95, 0), 44)], near=0.05, far=100)
    img = ciz(uc_boru(u), cam, u)
    etiket(img, "3 · Soğutucu", 440, 150, win(u, t0, S2["puf"] + 0.2), 50, AMBER)
    for i, (ad, y, dt) in enumerate((("su", 3.1, 0.0), ("gaz", 1.95, 1.0), ("sıvı metal", 0.8, 2.2))):
        p = proj(cam, (3.0, y, 0.4))
        etiket(img, ad, p[0], p[1], win(u, S2["su"] + dt, S2["puf"] + 0.2), 40)
    return img


def s2_tank(v, u):
    t0 = S2["puf"]
    cam = path(u, [(t0 - 1, (-1.8, 3.6, 13.0), (0, 1.9, 0), 42), (S2["agir"], (-1.4, 3.0, 11.8), (-0.4, 1.9, 0), 42), (S2["yani"] + 1, (1.6, 3.2, 12.0), (0.2, 1.9, 0), 42)], near=0.05, far=100)
    img = ciz(iki_tank(u), cam, u)
    q = proj(cam, (-3.6, 4.0, 0)), proj(cam, (3.6, 4.0, 0))
    etiket(img, "Su: bir kısmını yutar", q[0][0], q[0][1] - 40, win(u, S2["sira"], S2["yani"] + 0.2), 36)
    etiket(img, "Ağır su: neredeyse hiç", q[1][0], q[1][1] - 40, win(u, S2["agir"], S2["yani"] + 0.2), 36)
    etiket(img, "→ zenginleştirilmiş uranyum", q[0][0], 890, win(u, S2["buy"] + 0.8, S2["yani"] + 0.2), 38, AMBER)
    etiket(img, "→ doğal uranyum yeter", q[1][0], 890, win(u, S2["oz"] + 0.3, S2["yani"] + 0.2), 38, AMBER)
    return img


def s2_makine(v, u):
    t0 = S2["yani"]
    cam = path(u, [(t0 - 1, (-24, 9, 26), (-14, 8, 0), 44), (S2["dis"] + 1, (24, 8, 27), (14, 5.5, 0), 44)], far=5000)
    return ciz(otopark(u), cam, u)


def s2_dis(v, u):
    t0 = S2["dis"]
    cam = path(u, [(t0 - 1, (-170, 26, 90), (-20, 24, -90), 42), (S2["fark"] + 1, (-90, 34, 100), (0, 22, -90), 42)], far=14000)
    return ciz(kiyi_santral(u), cam, u)


def s2_kapak(v, u):
    t0 = S2["fark"]
    S = Sahne()
    ortam_ic(S, r=9.0, c=(0, 6, 0))
    S.exposure = 0.95
    L = 3.4 * fade(u, t0, S2["simdi"] + 0.3)
    old = yakit.REAKTOR_CELIK
    yakit.REAKTOR_CELIK = MAT_CELIK
    try:
        yakit.vessel(S, E4, cut=1.0, head=True, head_lift=L)
    finally:
        yakit.REAKTOR_CELIK = old
    kab_ici_m(S, E4, cut=1.0, core_glow=0.05, rcca_ins=0.0)
    zemin(S, -3.0)
    m_isik(S, ((-7, 9, 10), 24, 0.95), ((5, 12, 8), 18, 0.5))
    cam = path(u, [(t0 - 1, (5, 11, 17), (0, 6.4, 0), 44), (S2["simdi"] + 1, (3.6, 13, 15), (0, 6.6, 0), 44)], near=0.05, far=200)
    return ciz(S, cam, u)


def s2_oto(v, u):
    t0 = S2["simdi"]
    cam = path(u, [(t0 - 1, (4, 12, 56), (4, 8, 0), 48), (D2_ + 2, (-18, 10, 34), (-21, 9, 0), 46)], far=5000)
    return ciz(otopark(u), cam, u)


def scene2(t, u):
    return shots(u, [(-2, s2_araba), (S2["uc"] - 0.4, s2_kab), (S2["bir"] - 0.4, s2_yakit), (S2["iki"] - 0.4, s2_yavas), (S2["ucyay"] - 0.4, s2_kup),
                     (S2["son"] - 0.4, s2_boru), (S2["puf"] - 0.4, s2_tank), (S2["yani"] - 0.4, s2_makine), (S2["dis"] - 0.4, s2_dis), (S2["fark"] - 0.4, s2_kapak),
                     (S2["simdi"] - 0.4, s2_oto)], xf=0.9)


# ================================================================= SAHNE 3 · Su: basincli ve kaynayan
D3_ = DURS[2]
S3 = dict(sira=at(2, "Bu sırada"), ilk=at(2, "İlki eski"), dunya=at(2, "Dünyadaki dört"), yani=at(2, "Yani yaklaşık"), ic=at(2, "İçindeki basınç"), bu=at(2, "Bu sıcak"),
          ajans=at(2, "Ajansın tablosunda"), iki=at(2, "İkincisi kaynar"), fikir=at(2, "Burada fikir"), su=at(2, "Su aşağıdan"), ust=at(2, "Kabın üst"),
          sonra=at(2, "Sonra doğrudan"), basinc=at(2, "Basınç, ötekinin"), ama=at(2, "Ama buharı"), ustt=at(2, "Üst taraf"), cubuk=at(2, "Burada çubuklar"),
          bedel=at(2, "Bu sadeliğin"), cek=at(2, "Çekirdekten geçen"), buy=at(2, "Bu yüzden"), biri=at(2, "Biri fazladan"))


def s3_iki(v, u):
    cam = path(u, [(-1, (-20, 10, 36), (-22, 9, 0), 44), (S3["ilk"], (-24, 9, 26), (-24, 8, 0), 44), (S3["ic"] + 1, (-28, 9, 18), (-28.0, 8, 0), 44)], far=5000)
    img = ciz(otopark(u), cam, u)
    etiket(img, "Basınçlı su: 306 / 413", 1180, 180, win(u, S3["dunya"], S3["ic"] + 0.2), 46, AMBER)
    a = win(u, S3["yani"], S3["ic"] + 0.2)
    etiket(img, "≈ 3/4", 1180, 280, a, 46)
    return img


def s3_devre(v, u):
    t0 = S3["ic"]
    S = devre_sahne(u, akis=0.0, kap_cut=1.0)
    devre_akis_b(S, u)
    cam = path(u, [(t0 - 1, (-7, 12, 27), (0, 7.0, 0), 44), (S3["bu"] + 1, (-9, 15, 31), (0, 7.4, 0), 44)], far=300)
    img = ciz(S, cam, u)
    etiket(img, "Su > 300 °C, ama kaynamaz", 540, 230, win(u, t0 + 0.8, S3["bu"] + 0.2), 44, AMBER)
    return img


def s3_uretec(v, u):
    """buhar ureteci kesiti: tuplerde sicak birincil su, disinda kaynayan ikinci devre."""
    t0 = S3["bu"]
    S = Sahne()
    ortam_ic(S, r=13.0, c=(0, 9, 0))
    S.exposure = 1.0
    B.buhar_ureteci_kesit(S, E4, t=u, akis=1.0, kaynama=1.0, ayirici_don=1.0, sicak=1.0, ust=True)
    zemin(S, -6.0)
    m_isik(S, ((0, 5.0, 4.0), 9.0, 1.0), ((0, 15.0, 4.0), 9.0, 0.9))
    cam = path(u, [(t0 - 1, (3.4, 6.2, 10.0), (0.4, 5.0, -0.5), 42), (S3["ajans"] + 1, (4.6, 11.0, 15.0), (0.4, 8.6, -0.5), 44)], near=0.05, far=200)
    img = ciz(S, cam, u)
    etiket(img, "Isı ikinci devreye geçer", 480, 200, win(u, S3["bu"] + 0.4, S3["ajans"] + 0.2), 44, AMBER)
    return img


def s3_kiyi(v, u):
    t0 = S3["ajans"]
    cam = path(u, [(t0 - 1, (-230, 40, 130), (0, 18, -90), 42), (S3["iki"] + 1, (-150, 52, 170), (10, 14, -90), 42)], far=14000)
    img = ciz(kiyi_santral(u), cam, u)
    etiket(img, "Akkuyu (Mersin): 4 reaktör, basınçlı su", 960, 200, win(u, t0 + 0.8, S3["iki"] + 0.2), 44, AMBER)
    return img


def s3_bwr(v, u):
    t0 = S3["iki"]
    cam = path(u, [(t0 - 1, (10, 13, 36), (0, 8.5, 0), 40), (S3["su"] + 1, (4, 9, 20), (0, 8.2, 0), 42)], near=0.05, far=200)
    img = ciz(bwr_sahne(u, insan=True), cam, u)
    etiket(img, "Kaynar su: 43 reaktör", 480, 230, win(u, t0 + 0.3, S3["fikir"] + 0.2), 46, AMBER)
    etiket(img, "Su, kabın içinde kaynar", 480, 230, win(u, S3["fikir"], S3["su"] + 0.2), 44, AMBER)
    return img


def s3_kayna(v, u):
    t0 = S3["su"]
    cam = path(u, [(t0 - 1, (1.8, 6.4, 9.6), (0, 7.2, 0), 44), (S3["ust"], (1.2, 11.0, 9.4), (0, 11.2, 0), 44), (S3["sonra"] + 0.5, (2.4, 16.6, 9.6), (0.8, 16.2, 0), 44),
                   (S3["basinc"] + 1, (9, 14.0, 17), (4.0, 13.0, 0), 44)], near=0.05, far=200)
    img = ciz(bwr_sahne(u), cam, u)
    etiket(img, "çekirdek", 300, 850, win(u, t0 + 0.6, S3["ust"] - 0.4), 38)
    etiket(img, "buhar burada damlalardan ayrılır", 430, 850, win(u, S3["ust"] + 0.3, S3["sonra"] + 0.2), 38)
    etiket(img, "buhar → türbin", 1500, 230, win(u, S3["sonra"], S3["basinc"] + 0.2), 44, AMBER)
    return img


def s3_boy(v, u):
    t0 = S3["basinc"]
    S = ic_sahne(16, (0, 8, 0), -4.2)
    T1 = TRS((-6.5, -1.2, 0))
    mat_kap(S, T1, cut=1.0, head=True)
    kab_ici_m(S, T1, cut=1.0, core_glow=0.05, rcca_ins=0.0)
    S.add(CYL, TRS((-6.5, -4.0, 0), s=(3.4, 0.4, 3.4)), TU.BETON)
    TU.bwr_kap(S, TRS((5.5, 0, 0)), u, boru=False)
    S.add(CYL, TRS((5.5, -4.0, 0), s=(3.9, 0.4, 3.9)), TU.BETON)
    santral.human(S, TRS((-0.6, -4.2, 3.0), ry(0.3)))
    m_isik(S, ((-8, 14, 16), 34, 0.9), ((8, 10, 14), 28, 0.6))
    cam = path(u, [(t0 - 1, (-5, 11, 47), (0.6, 8.8, 0), 42), (S3["ustt"] + 1, (3, 12.5, 45), (0.8, 8.8, 0), 42)], near=0.05, far=200)
    img = ciz(S, cam, u)
    basinc_karsi(img, win(u, t0 + 0.4, S3["ama"] - 0.1))
    a = win(u, S3["ama"] + 0.4, S3["ustt"] + 0.2)
    olcu(img, cam, (-9.6, -2.6, 0), (-9.6, 9.4, 0), "≈ 12 m", a, x_off=-30, sag=False)
    olcu(img, cam, (9.2, 0, 0), (9.2, 22, 0), "≈ 22 m", a, x_off=30)
    return img


def s3_cubuk(v, u):
    t0 = S3["ustt"]
    k = 0.02 + 0.93 * (0.5 - 0.5 * math.cos(2 * math.pi * clamp01((u - S3["cubuk"] + 0.4) / 9.0)))
    cam = path(u, [(t0 - 1, (3.0, 3.4, 15), (0, 4.6, 0), 44), (S3["bedel"] + 1, (-1.6, 2.4, 13.4), (0, 4.8, 0), 44)], near=0.05, far=200)
    img = ciz(bwr_sahne(u, cubuk=k, hl=0.7), cam, u)
    etiket(img, "Kontrol çubukları alttan girer", 540, 230, win(u, S3["cubuk"] - 0.3, S3["bedel"] + 0.2), 44, AMBER)
    return img


def s3_turbin(v, u):
    t0 = S3["bedel"]
    S = salon_sahne(u, sh=((0, 0, 0), 60), buhar=1.0)
    a = fade(u, S3["buy"] - 0.2, S3["buy"] + 2.2)
    if a > 0:                                                # kalkan duvari yukselir
        KD = TU.BETON.but(col=srgb((112, 111, 106)))
        for k in range(9):
            h = 7.0 * sm(clamp01(a * 1.8 - k * 0.09))
            if h > 0.05:
                S.add(BOX, TRS((-34 + 8.5 * k, h / 2, 13.5), s=(8.4, h, 1.6)), KD)
    cam = path(u, [(t0 - 1, (-34, 13, 34), (-4, 1, 0), 46), (S3["biri"] + 1, (-20, 17, 40), (0, 1, 0), 46)], far=400)
    img = ciz(S, cam, u)
    etiket(img, "Buhar radyoaktif", 480, 230, win(u, S3["cek"], S3["buy"] + 0.2), 46, AMBER)
    etiket(img, "→ türbin de kalkan ister", 520, 230, win(u, S3["buy"], S3["biri"] + 0.2), 46, AMBER)
    return img


def s3_son(v, u):
    t0 = S3["biri"]
    cam = path(u, [(t0 - 1, (-22.5, 9, 24), (-22.5, 9.4, 0), 50), (D3_ + 2, (-22.5, 12, 34), (-22.5, 9.0, 0), 48)], far=5000)
    img = ciz(otopark(u), cam, u)
    a = fade(u, t0 + 0.2, t0 + 0.8)
    etiket(img, "+1 devre", proj(cam, (OTO_X["pwr"], 0, 6))[0] - 130, 930, a, 46, AMBER)
    etiket(img, "+1 kalkan", proj(cam, (OTO_X["bwr"], 0, 6))[0] + 130, 930, fade(u, t0 + 1.6, t0 + 2.2), 46, AMBER)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_iki), (S3["ic"] - 0.4, s3_devre), (S3["bu"] - 0.4, s3_uretec), (S3["ajans"] - 0.4, s3_kiyi), (S3["iki"] - 0.4, s3_bwr), (S3["su"] - 0.4, s3_kayna),
                     (S3["basinc"] - 0.4, s3_boy), (S3["ustt"] - 0.4, s3_cubuk), (S3["bedel"] - 0.4, s3_turbin), (S3["biri"] - 0.4, s3_son)], xf=0.9)


# ================================================================= SAHNE 4 · Agir su
D4_ = DURS[3]
S4 = dict(simdi=at(3, "Şimdi bambaşka"), icin=at(3, "İçinden yüzlerce"), bu=at(3, "Bu, basınçlı"), dunya=at(3, "Dünyada bu"), peki=at(3, "Peki ağır"), ama=at(3, "Ama içindeki"),
          dot=at(3, "Bu hidrojene"), agir=at(3, "Ağır su nötronları"), asil=at(3, "Asıl hoş"), burada=at(3, "Burada dört"), yakit=at(3, "Yakıt, yaklaşık"),
          her=at(3, "Her basınç"), buyuk=at(3, "Büyük tanktaki"), yuksek=at(3, "Yüksek basınç"), bunun=at(3, "Bunun bir"), ustelik=at(3, "Üstelik reaktör"),
          yolda=at(3, "Yolda giderken"), tas=at(3, "Her tasarım"), pahali=at(3, "Ağır suyu"), demek=at(3, "Demek ki"), pekiy=at(3, "Peki yavaşlatıcı"))


def s4_tank(v, u):
    cam = path(u, [(-1, (-11, 4, 15), (-0.5, -0.4, 0), 42), (S4["icin"], (9, 3.6, 14), (0.6, -0.4, 0), 42), (S4["peki"] + 1, (15, 2.6, 8), (1.0, -0.4, 0), 40)], near=0.05, far=120)
    S = kandu_sahne(u)
    santral.human(S, TRS((6.0, -4.6, 3.6), ry(-1.1)))
    img = ciz(S, cam, u)
    etiket(img, "Ağır su reaktörü (CANDU)", 520, 230, win(u, S4["bu"], S4["dunya"] + 0.1), 44, AMBER)
    etiket(img, "Dünyada 46 reaktör", 460, 230, win(u, S4["dunya"], S4["peki"] + 0.2), 46, AMBER)
    return img


def s4_molekul(v, u):
    t0 = S4["peki"]
    S = atom_sahne(u)
    k = fade(u, S4["ama"] + 1.0, S4["ama"] + 2.4)
    TU.molekul(S, (-5.2, 0, 0), 0.0, u, 1.7)
    TU.molekul(S, (5.2, 0, 0), k, u + 2.0, 1.7)
    molekul_alani(S, u, 0.0, n=12, R=(26, 14, 6), seed=5, s=0.5)
    S.items = S.items
    cam = path(u, [(t0 - 1, (-3, 2, 25), (0, 0, 0), 40), (S4["agir"] + 1, (3, 2, 21), (0.6, 0, 0), 40)], far=300)
    img = ciz(S, cam, u)
    etiket(img, "su", proj(cam, (-5.2, 0, 0))[0], 880, win(u, t0 + 0.4, S4["agir"] + 0.2), 44)
    etiket(img, "ağır su", proj(cam, (5.2, 0, 0))[0], 880, win(u, t0 + 0.4, S4["agir"] + 0.2), 44, AMBER)
    etiket(img, "hidrojen + 1 nötron = döteryum", 960, 190, win(u, S4["ama"] + 1.4, S4["agir"] + 0.2), 44, AMBER)
    return img


def s4_dogal(v, u):
    t0 = S4["agir"]
    cam = path(u, [(t0 - 1, (3.6, 2.6, 6.4), (3.6, 1.9, 0), 46), (S4["asil"] + 1, (3.0, 3.2, 8.0), (3.0, 1.9, 0), 46)], near=0.05, far=100)
    img = ciz(iki_tank(u), cam, u)
    etiket(img, "Doğal uranyum yeter", 960, 200, win(u, t0 + 2.2, S4["asil"] + 0.2), 48, AMBER)
    return img


def s4_demet(v, u):
    t0 = S4["asil"]
    S = ic_sahne(0.8, (0, 0, 0), -0.05)
    TU.kandu_demet(S, TRS((0, 0.003, 0), ry(0.25 + 0.10 * (u - t0)) ), 0.12)
    m_isik(S, ((0.4, 0.6, 0.7), 1.8, 0.85), ((-0.5, 0.4, 0.5), 1.4, 0.5))
    cam = path(u, [(t0 - 1, (0.42, 0.26, 0.66), (0, 0, 0), 38), (S4["her"] + 1, (0.10, 0.24, 0.62), (0, 0, 0), 38)], near=0.02, far=30)
    img = ciz(S, cam, u)
    etiket(img, "Boy ≈ 0,5 m · çap ≈ 10 cm", 960, 880, win(u, S4["yakit"] + 0.6, S4["her"] + 0.2), 46, AMBER)
    return img


def s4_kesit(v, u):
    t0 = S4["her"]
    S = kandu_sahne(u, kesit=True, kor=0.3)
    rng = np.random.default_rng(11)
    for k in range(60):                                      # tanktaki agir suda yavas suzulen notron isiklari
        f = (u * 0.05 + rng.uniform()) % 1.0
        S.particle((-2.8 + 5.6 * ((rng.uniform() + f) % 1.0), rng.uniform(-3.3, 3.3), 0.14), 0.05, (0.4, 0.8, 1.0, 0.5), add=True)
    cam = path(u, [(t0 - 1, (-1.2, 1.4, 7.0), (0, 0.6, 0), 46), (S4["buyuk"], (0.6, 2.2, 10.0), (0, 0, 0), 46), (S4["bunun"] + 1, (1.8, 1.6, 9.4), (0, 0, 0), 46)], near=0.05, far=100)
    img = ciz(S, cam, u)
    etiket(img, "Boru içinde art arda demetler", 520, 200, win(u, t0 + 0.2, S4["buyuk"] + 0.1), 42, AMBER)
    etiket(img, "Tank: basınçsız ağır su", 480, 200, win(u, S4["buyuk"], S4["yuksek"] + 0.1), 42, AMBER)
    etiket(img, "Yüksek basınç: yalnız borularda", 520, 200, win(u, S4["yuksek"], S4["bunun"] + 0.2), 42, AMBER)
    return img


def s4_degis(v, u):
    t0 = S4["bunun"]
    S = kandu_sahne(u, makine=0.9 * (1 - fade(u, t0 + 0.2, t0 + 2.0)), kesit=True, kor=0.3)
    demet_kay(S, 0.02 + 0.96 * fade(u, t0 + 2.2, S4["yolda"] + 0.2))
    cam = path(u, [(t0 - 1, (-3.4, 1.8, 11.5), (-0.8, 0, 0), 46), (S4["yolda"] + 1, (3.0, 1.6, 10.6), (0.9, 0, 0), 46)], near=0.05, far=100)
    img = ciz(S, cam, u)
    etiket(img, "Yakıt, reaktör çalışırken değişir", 960, 170, win(u, S4["ustelik"] - 0.6, S4["yolda"] + 0.2), 46, AMBER)
    a = win(u, t0 + 1.6, S4["yolda"] + 0.2)
    etiket(img, "yeni demet", proj(cam, (-3.4, 0, 0))[0] - 40, 880, a, 36)
    etiket(img, "eski demet", proj(cam, (3.4, 0, 0))[0] + 40, 880, a, 36)
    return img


def s4_kamyon(v, u):
    t0 = S4["yolda"]
    x = 60 + (u - t0) * 12.0
    S = sabah_yolu(u, [("kamyon", x, 2.0), ("tanker", x + 1.5, -2.4)], sehirli=False, golge=((x, 2, 0), 18))
    pts = [(x - 1.0, 2.2, -1.2), (x - 1.0, 2.9 + 0.05 * math.sin(u * 6), -0.4), (x + 1.8, 2.3 + 0.04 * math.sin(u * 5), 0.2), (x + 4.4, 1.2, 0.85)]
    S.add(("hort_%d" % int(u * 240), lambda: m_tube(B.yumusak_yol(pts, 0.5), 0.07, 10)), E4, Mat(srgb((40, 42, 46)), 0.85))
    for k in range(10):
        f = (u * 0.9 + k / 10) % 1.0
        p = TB.yol_noktasi(np.array(pts, float), f)
        S.particle((p[0], p[1] + 0.08, p[2] + 0.06), 0.09, (1.0, 0.72, 0.3, 0.8), add=True)
    cam = path(u, [(t0 - 1, (x + 13, 5.2, 10), (x + 1.5, 1.9, 0), 42), (S4["tas"] + 1, (x + 10, 6.2, 11.5), (x + 1, 1.9, 0), 42)], far=4000)
    img = ciz(S, cam, u)
    return img


def s4_pahali(v, u):
    t0 = S4["tas"]
    S = ic_sahne(4, (0, 1.3, 0), 0.0)
    for i, x in enumerate((-2.1, 2.1)):
        S.add(CYL, TRS((x, 0.15, 0), s=(1.25, 0.3, 1.25)), TU.CELIK_K)
        lv = (0.92, 0.30 + 0.62 * fade(u, S4["pahali"] + 1.8, S4["demek"]))[i]
        S.add(CYL_OPEN, TRS((x, 1.55, 0), s=(1.0, 2.5, 1.0)), Mat(srgb((130, 160, 176)), 0.7, 0.0, alpha=0.12))
        S.add(CYL, TRS((x, 0.32 + 1.2 * lv, 0), s=(0.96, 2.4 * lv, 0.96)), Mat(srgb((46, 146, 150)), 0.9, 0.0, alpha=0.42))
        for y in (0.33, 2.8):
            S.add(("ph_h", lambda: m_torus(1.0, 0.05, 64, 10)), TRS((x, y, 0)), TU.CELIK_A)
        on_kabarcik(S, u, x, 0.4, 2.2 * lv, -1.0, 0, n=22, seed=i, r=0.03)
    if u > S4["pahali"] + 1.6:                               # eklenen damlalar
        for k in range(12):
            f = (u * 0.9 + k / 12) % 1.0
            S.particle((2.1, 3.5 - 1.9 * f * f, 0.0), 0.055, (0.45, 0.9, 0.92, 0.9), kind=2)
    S.add(BOX, TRS((2.1, 3.75, 0), s=(0.16, 0.5, 0.16)), TU.CELIK_K)
    S.add(BOX, TRS((2.1, 3.95, -1.0), s=(0.16, 0.16, 2.2)), TU.CELIK_K)
    S.add(BOX, TRS((2.1, 2.0, -2.0), s=(0.2, 4.0, 0.2)), TU.CELIK_K)
    m_isik(S, ((-3, 4, 5), 12, 0.8), ((3, 3, 5), 10, 0.5))
    cam = path(u, [(t0 - 1, (-2.4, 2.6, 7.6), (0, 1.7, 0), 42), (S4["demek"] + 1, (1.6, 2.4, 7.0), (0.3, 1.8, 0), 42)], near=0.05, far=80)
    img = ciz(S, cam, u)
    etiket(img, "Ağır su: üretimi pahalı", 520, 180, win(u, S4["pahali"], S4["demek"] + 0.2), 44, AMBER)
    etiket(img, "kaybı yerine konur", 1440, 180, win(u, S4["pahali"] + 1.8, S4["demek"] + 0.2), 40)
    return img


def s4_son(v, u):
    t0 = S4["demek"]
    cam = path(u, [(t0 - 1, (-6, 6, 22), (0, 4.6, 0), 44), (S4["pekiy"], (4, 6, 22), (6, 4.2, 0), 44), (D4_ + 2, (12, 4.6, 15), (14, 3.0, 0), 44)], far=5000)
    img = ciz(otopark(u), cam, u)
    etiket(img, "Yavaşlatıcı katı olursa?", 960, 190, fade(u, S4["pekiy"] + 0.3, S4["pekiy"] + 0.9), 48, AMBER)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_tank), (S4["peki"] - 0.4, s4_molekul), (S4["agir"] - 0.4, s4_dogal), (S4["asil"] - 0.4, s4_demet), (S4["her"] - 0.4, s4_kesit),
                     (S4["bunun"] - 0.4, s4_degis), (S4["yolda"] - 0.4, s4_kamyon), (S4["tas"] - 0.4, s4_pahali), (S4["demek"] - 0.4, s4_son)], xf=0.9)


# ================================================================= SAHNE 5 · Grafit
D5_ = DURS[4]
S5 = dict(kalem=at(4, "Kurşun kalemin"), karbon=at(4, "Karbonun bir"), ilk=at(4, "Dünyanın ilk"), kati=at(4, "Grafit katıdır"), isi=at(4, "Isıyı taşıması"),
          ing=at(4, "İngilizler gazı"), gaz=at(4, "Bu gaz"), sov=at(4, "Sovyetler Birliği"), cer=at(4, "Çernobil'deki reaktör"), atom=at(4, "Atom Enerjisi"),
          ajans=at(4, "Ajans bunu"), kaza=at(4, "Kazadan sonra"), yeni=at(4, "Yenisi artık"), ucun=at(4, "Grafitin üçüncü"), bil=at(4, "Bilardo topu"),
          has=at(4, "İçlerinde haşhaş"), hel=at(4, "Kürelerin arasından"), ayni=at(4, "Aynı malzeme"), peki=at(4, "Peki ya"))
S5["sekiz"] = S5["gaz"] + 0.45 * (S5["sov"] - S5["gaz"])
S5["yedi"] = S5["yeni"] + 0.30 * (S5["ucun"] - S5["yeni"])


def s5_kalem(v, u):
    cam = path(u, [(-1, (0.16, 0.13, 0.20), (0.02, 0.005, 0.0), 36), (S5["ilk"] + 1, (0.11, 0.085, 0.145), (0.035, 0.006, 0.008), 34)], near=0.01, far=20, aperture=0.0012)
    img = ciz(kalem_masa(u), cam, u)
    etiket(img, "grafit = karbon", 480, 230, win(u, S5["karbon"], S5["ilk"] + 0.2), 46, AMBER)
    return img


def s5_ilk(v, u):
    t0 = S5["ilk"]
    S = ic_sahne(10, (0, 2.5, 0), 0.0)
    S.sun_dir = norm((-0.5, 0.7, 0.5))
    TU.ilk_yigin(S, E4)
    for (x, z, r) in ((-8.0, 7.2, 0.6), (8.6, 5.0, -0.9), (-5.5, 7.8, 0.2)):
        santral.human(S, TRS((x, 0, z), ry(r)), col=srgb((70, 70, 76)), helmet=(0.25, 0.22, 0.2))
    S.add(BOX, TRS((0, 5, -11), s=(60, 14, 0.5)), Mat(srgb((92, 84, 76)), 0.95, 0.0, pat="beton", scale=0.4))
    m_isik(S, ((-6, 8, 9), 22, 0.8), ((7, 6, 8), 18, 0.5))
    cam = path(u, [(t0 - 1, (-12, 5, 15), (0, 2.4, 0), 44), (S5["kati"] + 1, (-2, 6.4, 16.5), (0, 2.3, 0), 44)], near=0.05, far=200)
    img = ciz(S, cam, u)
    etiket(img, "İlk reaktör, 1942: grafit", 960, 180, win(u, t0 + 0.8, S5["kati"] + 0.2), 46, AMBER)
    return img


def s5_kati(v, u):
    t0 = S5["kati"]
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.02, 0.03, 0.06)
    RB.karbon(S, u, nx=6, ny=2, nz=2)
    tau = (u - t0 + 0.4) % 5.0                               # notron grafit atomlarinda sekerek yavaslar
    P = np.array([(-40, 8, 9), (-12, 2.8, 5), (-2, 7.8, 6), (6, 2.8, 5), (11, 7.6, 6), (15, 3.2, 5), (17, 6.5, 5)], float)
    H = np.array([34.0, 18.0, 12.0, 8.5, 6.0, 4.5])
    tt = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) / H)])

    def kn(q):
        q = min(max(0.0, q), tt[-1] - 1e-3)
        i = int(np.searchsorted(tt, q, "right")) - 1
        f = (q - tt[i]) / (tt[i + 1] - tt[i])
        return P[i] * (1 - f) + P[i + 1] * f
    atom.neutron(S, kn(tau), 0.6, glow=1.5, trail=[kn(tau - 0.02 * k) for k in range(1, 18)])
    cam = path(u, [(t0 - 1, (-14, 13, 34), (0, 2, 0), 44), (S5["ing"] + 1, (10, 12, 32), (1, 2, 0), 44)], far=400)
    img = ciz(S, cam, u)
    etiket(img, "Yavaşlatıcı: grafit · soğutucu: ?", 960, 900, win(u, S5["isi"], S5["ing"] + 0.2), 44, AMBER)
    return img


def s5_gaz(v, u):
    t0 = S5["ing"]
    cam = path(u, [(t0 - 1, (-4.0, 3.0, 7.0), (-1.4, 2.2, 0), 44), (S5["sov"] + 1, (3.6, 3.4, 7.6), (1.0, 2.2, 0), 46)], near=0.05, far=100)
    img = ciz(grafit_sahne(u), cam, u)
    etiket(img, "Soğutucu: karbondioksit gazı", 520, 180, win(u, t0 + 1.0, S5["gaz"] + 0.1), 42, AMBER)
    etiket(img, "650 °C'ye kadar", 440, 180, win(u, S5["gaz"], S5["sekiz"] + 0.1), 46, AMBER)
    etiket(img, "Gaz soğutmalı: 8 · hepsi Birleşik Krallık'ta", 660, 180, win(u, S5["sekiz"], S5["sov"] + 0.2), 42, AMBER)
    return img


def s5_rbmk(v, u):
    t0 = S5["sov"]
    cam = path(u, [(t0 - 1, (7, 6, 15), (0, 3.6, 0), 44), (S5["cer"], (2.5, 4.4, 10.5), (0, 3.6, 0), 44), (S5["atom"] + 1, (-1.5, 4.0, 8.0), (-0.3, 3.4, 0), 44)], near=0.05, far=150)
    img = ciz(rbmk_sahne(u, buhar=0.30, kor=0.25), cam, u)
    etiket(img, "Grafit + içinde su kaynayan borular", 600, 180, win(u, t0 + 0.8, S5["cer"] + 0.1), 42, AMBER)
    etiket(img, "Çernobil'deki tür", 460, 180, win(u, S5["cer"], S5["atom"] + 0.2), 46, AMBER)
    return img


def s5_kararsiz(v, u):
    """dusuk guc: su -> buhar -> guc artisi dongusu; buhar ve parlaklik birlikte dalgalanir."""
    t0 = S5["atom"]
    f = 0.5 + 0.5 * math.sin((u - t0) * 1.15) * fade(u, t0 + 1.0, t0 + 3.0)
    cam = path(u, [(t0 - 1, (3.2, 3.4, 8.0), (0.6, 3.4, 0), 44), (S5["kaza"] + 1, (-3.4, 4.2, 9.4), (-0.2, 3.5, 0), 44)], near=0.05, far=150)
    img = ciz(rbmk_sahne(u, buhar=0.20 + 0.55 * f, kor=0.12 + 0.34 * f), cam, u)
    a = win(u, t0 + 2.2, S5["ajans"] + 0.1)
    etiket(img, "Düşük güçte kararsız", 500, 180, a, 46, AMBER)
    etiket(img, "+ güvenlik kültürü eksikliği → 1986", 640, 180, win(u, S5["ajans"], S5["kaza"] + 0.2), 42, AMBER)
    guc_cubugu(img, 1760, 300, 460, 0.10 + 0.55 * f, win(u, t0 + 1.0, S5["kaza"] + 0.2), "GÜÇ")
    return img


def s5_degisik(v, u):
    t0 = S5["kaza"]
    cam = path(u, [(t0 - 1, (9, 11.5, 13), (0, 5.4, 0), 44), (S5["ucun"] + 1, (3, 13.0, 15), (0, 5.4, 0), 44)], near=0.05, far=150)
    img = ciz(rbmk_sahne(u, buhar=0.2, kor=0.2, cubuk=fade(u, t0 + 0.3, S5["yeni"])), cam, u)
    etiket(img, "Kazadan sonra değişiklikler yapıldı", 600, 180, win(u, t0 + 0.2, S5["yeni"] + 0.1), 42, AMBER)
    etiket(img, "Yenisi kurulmuyor", 460, 180, win(u, S5["yeni"], S5["yedi"] + 0.1), 44, AMBER)
    etiket(img, "2025 sonu: 7 reaktör · hepsi Rusya'da", 620, 180, win(u, S5["yedi"], S5["ucun"] + 0.2), 42, AMBER)
    return img


def s5_kure(v, u):
    t0 = S5["ucun"]
    cam = path(u, [(t0 - 1, (3.6, 4.4, 10), (0, 2.0, 0), 42), (S5["bil"] + 1, (1.2, 3.0, 5.6), (0, 2.4, 0), 42)], near=0.05, far=100)
    img = ciz(kure_sahne(u), cam, u)
    etiket(img, "Çin · ticari işletme: Aralık 2023", 560, 180, win(u, t0 + 2.0, S5["bil"] + 0.2), 42, AMBER)
    return img


def s5_tek(v, u):
    """bilardo topu boyunda kure -> kesiti -> kapli parcacik."""
    t0 = S5["bil"]
    S = ic_sahne(3, (0, 0, 0), -1.02)
    TU.kure_kesit(S, TRS((0, 0, 0), ry(-0.25)))
    a = fade(u, S5["has"], S5["has"] + 1.2)
    S.add(SPH, TRS((-2.4, 0, -0.6)), TU.GRAFIT[2])
    if a > 0.02:
        TU.parcacik_kesit(S, TRS((2.5, 0.0, 0.0), ry(-0.25), 0.98 * sm(a)))
    m_isik(S, ((-2, 3, 5), 12, 0.85), ((3, 2, 4), 8, 0.4))
    cam = path(u, [(t0 - 1, (-1.6, 1.0, 6.0), (-0.9, 0.05, 0), 38), (S5["has"], (-0.4, 0.9, 6.0), (-0.3, 0.05, 0), 38), (S5["hel"] + 1, (1.0, 0.8, 5.9), (0.7, 0.05, 0), 38)], near=0.05, far=60)
    img = ciz(S, cam, u)
    etiket(img, "Küre: bilardo topu boyu", 520, 170, win(u, t0, S5["has"] + 0.1), 44, AMBER)
    etiket(img, "Kaplı parçacık: haşhaş tohumu kadar (büyütülmüş)", 960, 170, win(u, S5["has"] + 0.6, S5["hel"] + 0.2), 40, AMBER)
    return img


def s5_helyum(v, u):
    t0 = S5["hel"]
    cam = path(u, [(t0 - 1, (-1.0, 3.4, 4.4), (0, 3.0, 0), 44), (S5["ayni"] + 1, (0.8, 2.2, 5.0), (0, 2.0, 0), 44)], near=0.05, far=100)
    img = ciz(kure_sahne(u, akis=1.3), cam, u)
    etiket(img, "Soğutucu: helyum", 440, 180, win(u, t0, S5["ayni"] + 0.2), 46, AMBER)
    return img


def s5_son(v, u):
    t0 = S5["ayni"]
    cam = path(u, [(t0 - 1, (22, 6, 26), (21, 4, 0), 44), (S5["peki"], (26, 6, 24), (27, 4, 0), 44), (D5_ + 2, (40, 8, 22), (43, 6, 0), 44)], far=5000)
    img = ciz(otopark(u), cam, u)
    etiket(img, "Ya hiç yavaşlatmazsak?", 960, 180, fade(u, S5["peki"] + 0.2, S5["peki"] + 0.8), 48, AMBER)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_kalem), (S5["ilk"] - 0.4, s5_ilk), (S5["kati"] - 0.4, s5_kati), (S5["ing"] - 0.4, s5_gaz), (S5["sov"] - 0.4, s5_rbmk),
                     (S5["atom"] - 0.4, s5_kararsiz), (S5["kaza"] - 0.4, s5_degisik), (S5["ucun"] - 0.4, s5_kure), (S5["bil"] - 0.4, s5_tek), (S5["hel"] - 0.4, s5_helyum),
                     (S5["ayni"] - 0.4, s5_son)], xf=0.9)


# ================================================================= SAHNE 6 · Hizli reaktor
D6_ = DURS[5]
S6 = dict(butun=at(5, "Bütün gördüğümüz"), hizli=at(5, "Hızlı reaktörde"), notron=at(5, "Nötronlar doğdukları"), ozaman=at(5, "O zaman"), sog=at(5, "Soğutucu olarak"),
          sod=at(5, "Sodyum bir"), kay=at(5, "Kaynama noktası"), ama=at(5, "Ama sodyum"), isi=at(5, "Isısını önce"), suyu=at(5, "Suyu buhara"),
          neden=at(5, "Peki bunca"), dogal=at(5, "Doğal uranyumun"), sir=at(5, "Sıradan reaktörlerde"), yut=at(5, "Ama bir"), plu=at(5, "Plütonyum da"),
          tas=at(5, "Hızlı reaktör, harcadığından"), ajans=at(5, "Atom Enerjisi"), uzun=at(5, "Uzun ömürlü"), yine=at(5, "Yine de"), demek=at(5, "Demek ki"))
S6["kat"] = S6["dogal"] + 0.5 * (S6["sir"] - S6["dogal"])
S6["iki"] = S6["yine"] + 0.32 * (S6["demek"] - S6["yine"])


def s6_hizli(v, u):
    cam = path(u, [(-1, (-10, 6, 48), (-6, 0, 0), 44), (S6["ozaman"] + 1, (8, 8, 46), (-2, 0, 0), 44)], far=600)
    img = ciz(hizli(u, u + 0.2), cam, u)
    etiket(img, "Hızlı reaktör: yavaşlatıcı yok", 560, 180, win(u, S6["hizli"], S6["notron"] + 0.1), 46, AMBER)
    etiket(img, "Hızlı olan: nötronlar", 480, 180, win(u, S6["notron"], S6["ozaman"] + 0.2), 46, AMBER)
    return img


def s6_su(v, u):
    t0 = S6["ozaman"]
    S, hz = yavaslama(u, u - t0 + 0.6)
    cam = path(u, [(t0 - 1, (-10, 5, 38), (-8, 0, 0), 44), (S6["sog"] + 1, (0, 5, 36), (0, 0, 0), 44)], far=600, aperture=0.1)
    img = ciz(S, cam, u)
    etiket(img, "Su, nötronu yavaşlatır", 500, 180, win(u, t0, S6["sog"] + 0.2), 46, AMBER)
    GA = win(u, t0, S6["sog"] + 0.2)
    gosterge(img, 1690, 800, 120, hz, GA, " ")
    etiket(img, "nötron hızı", 1690, 985, GA, 32)
    return img


def s6_sodyum(v, u):
    t0 = S6["sog"]
    cam = path(u, [(t0 - 1, (8, 11, 26), (0.6, 6.8, 0), 42), (S6["kay"], (-2, 6, 14.5), (-0.4, 5.2, 0), 44), (S6["ama"] + 1, (-4.5, 7.4, 17), (-0.4, 5.8, 0), 44)], near=0.05, far=200)
    img = ciz(sodyum_sahne(u), cam, u)
    etiket(img, "Soğutucu: sıvı sodyum", 500, 180, win(u, t0 + 0.6, S6["kay"] + 0.1), 46, AMBER)
    etiket(img, "Normal basınçta çalışabilir", 520, 180, win(u, S6["kay"], S6["ama"] + 0.2), 44, AMBER)
    return img


def s6_devre(v, u):
    t0 = S6["ama"]
    S = sodyum_sahne(u, insan=False)
    # ikinci devre -> buhar ureteci (sagda): sodyum isiyi suya verir
    T = TRS((13.6, 9.6, -0.5))
    S.add(("bu_kab", lambda: B.m_kabuk([(0.3, -5.6), (1.7, -4.9), (1.9, -4.0), (1.9, 6.6), (1.6, 7.6), (0.3, 8.0)], 0.09, math.pi, 2 * math.pi, 56)), T, TU.CELIK)
    S.add(("bu_su", lambda: B.m_kabuk([(1.78, -4.4), (1.8, 3.4)], 1.76, math.pi, 2 * math.pi, 40)), T, TU.SU)
    S.add(("bu_tup", lambda: TU.cok(m_cyl(12), [TRS((x, 0.0, z), s=(0.06, 8.0, 0.06)) for (x, z) in TU._izgara_daire(0.36, 1.4) if z <= 0.02])), T, TU.TURUNCU)
    S.add(("bu_buhar", lambda: m_tube(B.yumusak_yol([(13.6, 17.4, -0.5), (13.6, 19.4, -0.5), (21, 19.4, -0.5)], 0.7), 0.3, 24)), E4, TU.CELIK_A)
    S.add(CYL, TRS((13.6, 1.7, -0.5), s=(1.3, 4.6, 1.3)), TU.BETON)
    for (nm, x1, y1, m) in (("bu_sicak", 14.3, 15.3, TU.TURUNCU), ("bu_soguk", 12.8, 14.4, TU.MAVI)):
        S.add((nm, lambda x1=x1, y1=y1: m_tube(B.yumusak_yol([(11.4, y1, -0.7), (x1, y1, -0.7), (x1, 13.4, -0.7)], 0.4), 0.24, 20)), E4, m)
    rng = np.random.default_rng(9)
    for k in range(90):
        f = (u * rng.uniform(0.10, 0.18) + rng.uniform()) % 1.0
        S.particle((13.6 + rng.uniform(-1.5, 1.5), 5.6 + 7.2 * f, -0.30), 0.06 + 0.05 * f, (0.86, 0.94, 1.0, 0.6 * math.sin(math.pi * f)))
    akis(S, np.array([(13.6, 15.9, -0.2), (13.6, 19.4, -0.15), (21, 19.4, -0.15)], float), u, 16, (0.95, 0.96, 1.0), 0.16, 0.12, 0.8)
    m_isik(S, ((14, 10, 11), 24, 0.7),)
    cam = path(u, [(t0 - 1, (3, 9, 24), (2.4, 7.4, 0), 44), (S6["isi"] + 0.6, (8, 10.5, 27), (6.4, 9.4, 0), 46), (S6["neden"] + 1, (11, 11.0, 27), (8.6, 9.6, 0), 46)], near=0.05, far=200)
    img = ciz(S, cam, u)
    a = win(u, S6["isi"] - 0.2, S6["neden"] + 0.2)
    for (x, s, t) in ((0.0, "1 · sodyum", S6["isi"]), (8.3, "2 · sodyum", S6["isi"] + 0.8), (13.6, "3 · su → buhar", S6["suyu"])):
        px, py = proj(cam, (x, 17.0, 0) if x == 8.3 else (x, 0, 2))
        etiket(img, s, px, py if x == 8.3 else 960, min(a, fade(u, t - 0.2, t + 0.3)), 36, AMBER)
    etiket(img, "Bu sodyum radyoaktif olur", 520, 180, win(u, t0, S6["isi"] - 0.1), 44, AMBER)
    return img


def s6_oran(v, u):
    t0 = S6["neden"]
    cam = path(u, [(t0 - 1, (2.8, 3.4, 5.4), (0.2, 0, 0), 42), (S6["yut"] + 1, (-1.2, 4.0, 5.2), (0.1, 0, 0.1), 42)], near=0.05, far=60)
    img = ciz(oran_alani(u, fade(u, S6["dogal"] + 1.5, S6["dogal"] + 2.5)), cam, u)
    a = win(u, S6["dogal"] + 0.6, S6["yut"] + 0.2)
    etiket(img, "U-238", 330, 830, a, 44)
    p = proj(cam, (0.2, 0.62, 0.2))
    etiket(img, "U-235", p[0], p[1] - 50, a, 38, AMBER)
    etiket(img, "U-238 ≈ 140 kat daha fazla", 960, 170, win(u, S6["kat"], S6["yut"] + 0.2), 48, AMBER)
    return img


def s6_plu(v, u):
    t0 = S6["yut"]
    S, k = donusum(u, u - t0 + 1.2)
    cam = path(u, [(t0 - 1, (6, 4, 30), (1, 0, 0), 40), (S6["plu"] + 1, (-4, 5, 27), (0, 0, 0), 40)], far=300)
    img = ciz(S, cam, u)
    etiket(img, "U-238 + nötron", 480, 880, win(u, t0, S6["plu"] + 0.6) * (1 - fade(k, 0.4, 0.6)), 46)
    etiket(img, "→ plütonyum", 960, 880, win(u, t0, S6["plu"] + 0.6) * fade(k, 0.6, 0.8), 50, GREEN)
    return img


def s6_bolun(v, u):
    t0 = S6["plu"]
    cam = path(u, [(t0 - 1, (2, 4, 42), (0, 0, 0), 40), (S6["ajans"] + 1, (-10, 7, 44), (0, 0, 0), 40)], far=600)
    img = fisyon_kare(u, cam, per=5.0, faz=t0 - 0.55)
    etiket(img, "Harcadığından çok yakıt üretebilir", 960, 180, win(u, S6["tas"] + 0.6, S6["ajans"] + 0.2), 46, AMBER)
    return img


def s6_verim(v, u):
    t0 = S6["ajans"]
    cam = path(u, [(t0 - 1, (-5, 6.5, 13), (0, 5.0, 0), 44), (S6["yine"] + 1, (3.4, 5.6, 11.5), (0.5, 4.6, 0), 44)], near=0.05, far=200)
    img = ciz(sodyum_sahne(u, kor=1.2), cam, u)
    etiket(img, "Aynı uranyumdan çok daha fazla enerji", 640, 180, win(u, t0 + 1.4, S6["uzun"] + 0.1), 42, AMBER)
    etiket(img, "Uzun ömürlü atığın bir kısmını azaltabilir", 660, 180, win(u, S6["uzun"], S6["yine"] + 0.2), 42, AMBER)
    return img


def s6_genis(v, u):
    t0 = S6["yine"]
    cam = path(u, [(t0 - 1, (12, 12, 26), (1.6, 7, 0), 42), (S6["demek"] + 1, (15, 15, 34), (1.6, 7, 0), 42)], near=0.05, far=200)
    img = ciz(sodyum_sahne(u), cam, u)
    etiket(img, "2025 sonu: 2 hızlı santral reaktörü · Rusya", 700, 180, win(u, S6["iki"], S6["demek"] + 0.2), 42, AMBER)
    return img


def s6_son(v, u):
    t0 = S6["demek"]
    cam = path(u, [(t0 - 1, (40, 9, 26), (40, 6, 0), 46), (D6_ + 2, (6, 18, 68), (7, 7, 0), 50)], far=5000)
    return ciz(otopark(u), cam, u)


def scene6(t, u):
    return shots(u, [(-2, s6_hizli), (S6["ozaman"] - 0.4, s6_su), (S6["sog"] - 0.4, s6_sodyum), (S6["ama"] - 0.4, s6_devre), (S6["neden"] - 0.4, s6_oran),
                     (S6["yut"] - 0.4, s6_plu), (S6["plu"] + 0.4, s6_bolun), (S6["ajans"] - 0.4, s6_verim), (S6["yine"] - 0.4, s6_genis), (S6["demek"] - 0.4, s6_son)], xf=0.9)


# ================================================================= SAHNE 7 · Siradaki adim
D7_ = DURS[6]
S7 = dict(bir=at(6, "Bir reaktör"), parca=at(6, "Parçaları fabrikada"), kamyon=at(6, "kamyonla sahaya"), saha=at(6, "Sahada sıfırdan"), kucuk=at(6, "Buna küçük"),
          ulus=at(6, "Uluslararası Atom"), alis=at(6, "Bu, alışılmış"), dunya=at(6, "Dünyada seksenden"), deniz=at(6, "Bazıları denize"), rus=at(6, "Rusya'daki yüzer"),
          tuz=at(6, "Bir başka"), ajans=at(6, "Ajans temkinli"), artik=at(6, "Artık sorumuzu"), cunku=at(6, "Çünkü her"), kaynar=at(6, "Kaynar su"),
          agir=at(6, "Ağır su"), grafit=at(6, "Grafit, hem"), hizli=at(6, "Hızlı reaktör"), tek=at(6, "Tek bir"), yol=at(6, "Gideceğin yola"), boyle=at(6, "Böylece ilk"),
          atom=at(6, "Bir atomun"), bol=at(6, "Çekirdeği böldük"), denge=at(6, "tepkimeyi dengede"), kayna=at(6, "suyu kaynattık"), turb=at(6, "türbini döndürdük"),
          yakit=at(6, "yakıtı son"), yolda=at(6, "Artık yolda"), isler=at(6, "Peki işler"), ikinci=at(6, "İkinci sezonda"), sen=at(6, "Sen olsan"))


def s7_fabrika(v, u):
    cam = path(u, [(-1, (-20, 6.4, 15), (0, 4.4, -3), 46), (S7["kamyon"] + 1, (-4, 7.0, 17), (4, 4.0, -3), 46)], near=0.1, far=300)
    img = ciz(fabrika(u), cam, u)
    etiket(img, "Fabrikada hazırlanır", 480, 180, win(u, S7["parca"], S7["kamyon"] + 0.2), 46, AMBER)
    return img


def s7_tasima(v, u):
    t0 = S7["kamyon"]
    x = 20 + (u - t0) * 11.0
    S = sabah_yolu(u, [("modul", x, -2.2)], golge=((x, 2, -2), 18))
    cam = path(u, [(t0 - 1, (x + 15, 3.0, 8.5), (x, 2.0, -2.2), 40), (S7["saha"] + 1, (x + 7, 3.6, 12.5), (x - 0.5, 2.0, -2.2), 40)], far=4000)
    img = ciz(S, cam, u)
    etiket(img, "Kamyonla taşınır", 460, 180, win(u, t0, S7["saha"] + 0.2), 46, AMBER)
    return img


def s7_saha(v, u):
    t0 = S7["saha"]
    cam = path(u, [(t0 - 1, (-20, 7, 30), (0, 9, 0), 46), (S7["ulus"] + 1, (14, 10, 30), (0, 7.5, 0), 46)], far=4000)
    img = ciz(saha_kurulum(u, fade(u, t0, S7["ulus"] - 0.3)), cam, u)
    etiket(img, "Sahada yerine oturtulur", 500, 180, win(u, t0 + 0.4, S7["kucuk"] + 0.1), 44, AMBER)
    etiket(img, "Küçük modüler reaktör", 500, 180, win(u, S7["kucuk"], S7["ulus"] + 0.2), 46, AMBER)
    return img


def s7_guc(v, u):
    t0 = S7["ulus"]
    S = ic_sahne(14, (0, 6, 0), 0.0)
    T1 = TRS((5.2, 3.0, 0))
    mat_kap(S, T1, cut=1.0, head=True)
    kab_ici_m(S, T1, cut=1.0, core_glow=0.05, rcca_ins=0.0)
    S.add(CYL, TRS((5.2, 0.2, 0), s=(3.4, 0.4, 3.4)), TU.BETON)
    TU.modul(S, TRS((-5.0, 5.4, 0), s=0.62), dik=True)
    S.add(CYL, TRS((-5.0, 0.2, 0), s=(1.6, 0.4, 1.6)), TU.BETON)
    santral.human(S, TRS((-1.6, 0, 3.0), ry(0.4)))
    m_isik(S, ((-7, 12, 13), 30, 0.9), ((7, 8, 12), 22, 0.5))
    cam = path(u, [(t0 - 1, (-6, 7, 25), (-0.4, 6.4, 0), 44), (S7["dunya"] + 1, (4, 8, 24), (0.4, 6.4, 0), 44)], near=0.05, far=200)
    img = ciz(S, cam, u)
    a = win(u, t0 + 1.6, S7["dunya"] + 0.2)
    kutu(img, 420, 830, 1500, 1010, a, op=0.7)
    yazi_sol(img, "Küçük modüler: en fazla 300 MW elektrik", 460, 868, a, 32, AMBER, F_B, 1000)
    b = win(u, S7["alis"], S7["dunya"] + 0.2)
    yatay(img, 460, 900, 1000, 26, 1 / 3 * clamp01((u - t0 - 1.6) / 1.2), keskin(a), AMBER, (40, 50, 64))
    yazi_sol(img, "Büyük reaktör: yaklaşık 3 katı", 460, 948, b, 32, WHITE, F_B, 1000)
    yatay(img, 460, 976, 1000, 26, clamp01((u - S7["alis"]) / 1.2), keskin(b), CYAN)
    return img


def s7_tasarim(v, u):
    t0 = S7["dunya"]
    cam = path(u, [(t0 - 1, (16, 7.5, 16), (4, 4.0, -4), 46), (S7["deniz"] + 1, (20, 9, 19), (3, 3.6, -4), 48)], near=0.1, far=300)
    img = ciz(fabrika(u), cam, u)
    etiket(img, "80'den fazla tasarım", 480, 180, win(u, t0, S7["deniz"] + 0.2), 48, AMBER)
    return img


def s7_deniz(v, u):
    t0 = S7["deniz"]
    S = deniz(u)
    TU.yuzer_santral(S, E4, u)
    cam = path(u, [(t0 - 1, (150, 20, 120), (0, 13, 0), 40), (S7["tuz"] + 1, (90, 42, 160), (0, 11, 0), 40)], far=9000)
    img = ciz(S, cam, u)
    etiket(img, "Yüzer santral (Rusya, 2020'den beri)", 640, 180, win(u, S7["rus"], S7["tuz"] + 0.2), 42, AMBER)
    etiket(img, "2 × 35 MW", 1500, 180, win(u, S7["rus"] + 1.2, S7["tuz"] + 0.2), 46)
    return img


def s7_tuz(v, u):
    t0 = S7["tuz"]
    cam = path(u, [(t0 - 1, (-2.0, 3.4, 11.5), (1.6, 2.5, 0), 44), (S7["ajans"] + 1, (3.6, 3.6, 11.0), (2.3, 2.6, 0), 44)], near=0.05, far=100)
    img = ciz(tuz_sahne(u), cam, u)
    etiket(img, "Erimiş tuz: yakıt sıvının içinde", 560, 170, win(u, t0 + 0.4, S7["ajans"] + 0.2), 44, AMBER)
    return img


def s7_not(v, u):
    t0 = S7["ajans"]
    cam = path(u, [(t0 - 1, (22, 12, 34), (0, 6, -4), 46), (S7["artik"] + 1, (30, 8, 26), (0, 6, -4), 46)], far=4000)
    img = ciz(saha_kurulum(u, 1.0), cam, u)
    etiket(img, "Ekonomik mi? Kurulup çalışınca görülecek", 700, 180, win(u, t0 + 0.6, S7["artik"] + 0.2), 42, AMBER)
    return img


def s7_cevap(v, u):
    t0 = S7["artik"]
    K = [("kaynar", "bwr", "Kaynar su: devre kısa · kalkan ister"), ("agir", "kandu", "Ağır su: doğal uranyum · pahalı"),
         ("grafit", "gaz", "Grafit: gaz ya da su · bütün tasarım önemli"), ("hizli", "sodyum", "Hızlı: yakıtı iyi kullanır · zor")]
    H = {"bwr": (11, 25), "kandu": (5, 19), "gaz": (3.6, 14), "sodyum": (7, 23)}
    keys = [(t0 - 1, (4, 20, 70), (6, 8, 0), 48), (S7["cunku"], (-4, 14, 50), (-4, 8, 0), 48)]
    for (n, r, _) in K:
        y, d = H[r]
        keys.append((S7[n] + 1.0, (OTO_X[r] + 3, y + 1, d), (OTO_X[r], y, 0), 46))
        son = dict(kaynar="agir", agir="grafit", grafit="hizli", hizli="tek")[n]
        keys.append((S7[son] - 0.6, (OTO_X[r] - 1, y + 1, d - 1.5), (OTO_X[r], y, 0), 46))
    keys += [(S7["tek"] + 1.6, (20, 16, 58), (12, 7, 0), 48), (S7["boyle"] + 1, (4, 20, 70), (7.5, 7, 0), 48)]
    cam = path(u, keys, far=5000)
    img = ciz(otopark(u), cam, u)
    cardl(img, ["Aynı fikir neden", "farklı tasarlanır?"], 960, 190, win(u, t0 + 1.6, S7["cunku"] + 0.2), 54, amber=True)
    etiket(img, "Her karar bir şey kazandırır, bir şey ister", 960, 180, win(u, S7["cunku"] + 0.3, S7["kaynar"] + 0.1), 44, AMBER)
    for i, (n, r, s) in enumerate(K):
        son = [S7["agir"], S7["grafit"], S7["hizli"], S7["tek"]][i]
        etiket(img, s, 960, 930, win(u, S7[n] + 0.2, son + 0.1), 42, AMBER)
    cardl(img, ["Tek bir “en iyi” yok;", "gideceğin yola uygun olan var"], 960, 190, win(u, S7["tek"] + 0.2, S7["boyle"] + 0.2), 50, amber=True)
    return img


def s7_cekirdek(v, u):
    t0 = S7["boyle"]
    cam = path(u, [(t0 - 1, (-8, 6, 58), (0, 0, 0), 40), (S7["denge"] + 0.8, (4, 4, 36), (0, 0, 0), 40)], far=600)
    S = atom_sahne(u)
    fisyon(S, u - S7["bol"] - 0.1, R=ry(0.25))
    img = ciz(S, cam, u)
    etiket(img, "Sezon 1", 960, 180, win(u, t0 + 0.2, S7["atom"] + 0.6), 60, AMBER)
    return img


def s7_denge(v, u):
    t0 = S7["denge"]
    cam = path(u, [(t0 - 1, (3, 8, 14), (0, 5, 0), 42), (S7["kayna"] + 1, (1, 7, 11), (0, 4.6, 0), 42)], near=0.05, far=200)
    S = kab_sahne(u, ins=0.55 * (0.5 - 0.5 * math.cos((u - t0) * 1.8)), g=0.12)
    S.exposure = 1.35
    return ciz(S, cam, u)


def s7_kayna(v, u):
    t0 = S7["kayna"]
    cam = path(u, [(t0 - 1, (1.8, 10, 10), (0, 10.5, 0), 44), (S7["turb"] + 1, (1.0, 13, 10), (0, 13.0, 0), 44)], near=0.05, far=200)
    return ciz(bwr_sahne(u), cam, u)


def s7_turbin(v, u):
    t0 = S7["turb"]
    cam = path(u, [(t0 - 1, (-30, 9, 24), (-6, 1, 0), 46), (S7["yakit"] + 1, (-22, 8, 25), (-2, 1, 0), 46)], far=400)
    return ciz(salon_sahne(u, sh=((0, 0, 0), 60), buhar=1.0), cam, u)


def s7_yakit(v, u):
    t0 = S7["yakit"]
    cam = path(u, [(t0 - 1, (-3.6, -5.6, 2.8), (-1.2, -9.0, 0.0), 50), (S7["yolda"] + 1, (-2.8, -6.2, 2.0), (-1.0, -9.2, 0.0), 50)], near=0.05, far=200)
    return ciz(havuz_alt(u, cerenkov=0.6), cam, u)


def s7_aksam(v, u):
    t0 = S7["yolda"]
    cam = path(u, [(t0 - 2, (-190, 20, 160), (0, 30, -20), 40), (S7["isler"], (-210, 40, 190), (0, 28, -24), 40), (D7_ + 14, (-300, 110, 280), (0, 24, -50), 42)], far=14000)
    img = ciz(santral_gun(u, cam, aksam=1.0), cam, u)
    etiket(img, "Peki işler ters gittiğinde ne oldu?", 960, 200, win(u, S7["isler"], S7["ikinci"] + 0.1), 46, AMBER)
    liste(img, ["Sezon 2", "Kazalar", "Mitler", "Türkiye"], 960, 230, 84, [S7["ikinci"], S7["ikinci"] + 1.0, S7["ikinci"] + 2.6, S7["ikinci"] + 4.4], u, 48, 520,
          kutu_a=win(u, S7["ikinci"] - 0.1, S7["sen"] - 0.1))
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
    label(img, "SEZON 2", X, 205, a * fade(q, 0.2, 0.8), 40, CYAN, F_B)
    label(img, "KAZALAR, MİTLER VE TÜRKİYE", X, 285, a * fade(q, 0.3, 0.9), 50, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 360, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    cizgi(img, (X - 300, 440), (X + 300, 440), a * 0.5, CYAN, 2)
    label(img, "KAYNAKLAR", X, 510, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("Uluslararası Atom Enerjisi Ajansı (IAEA)", "ABD Nükleer Düzenleme Kurulu (NRC)", "ABD Enerji Bakanlığı (DOE)")):
        label(img, r, X, 575 + i * 50, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 33, WHITE, F_M, 900)
    label(img, "Soru: Sen olsan hangi reaktörü seçerdin?", X, 755, a * fade(q, 1.6, 2.2), 32, WHITE, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 855 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_fabrika), (S7["kamyon"] - 0.4, s7_tasima), (S7["saha"] - 0.4, s7_saha), (S7["ulus"] - 0.4, s7_guc), (S7["dunya"] - 0.4, s7_tasarim),
                    (S7["deniz"] - 0.4, s7_deniz), (S7["tuz"] - 0.4, s7_tuz), (S7["ajans"] - 0.4, s7_not), (S7["artik"] - 0.4, s7_cevap), (S7["boyle"] - 0.4, s7_cekirdek),
                    (S7["denge"] - 0.3, s7_denge), (S7["kayna"] - 0.3, s7_kayna), (S7["turb"] - 0.3, s7_turbin), (S7["yakit"] - 0.3, s7_yakit), (S7["yolda"] - 0.5, s7_aksam)], xf=0.7)
    return end_card(img, u, S7["sen"] + 3.6)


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
    m = importlib.import_module("bolum10")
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
