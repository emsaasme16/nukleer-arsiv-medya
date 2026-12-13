#!/usr/bin/env python3
"""Bolum 5: Reaktorun ici  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-05'
  python bolum05.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum05.py render_aralik K0 K1 cikis.mp4
  python bolum05.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-05/cizim/cues.json.
Senaryo: bolum-05/senaryo.md · modeller: modeller/birincil.py (kap ic donanimi, buhar ureteci, pompa, basinclandirici,
dort dongulu yerlesim), modeller/sehir.py (gece caddesi, hiz tumsegi, trafik polisi), yakit.py, kontrol.py, santral.py, atom.py
"""
import os, sys, json, math, re, subprocess, time
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "modeller"))
from gercekci import *
import gercekci as G
import santral, yakit, atom, kontrol, arac, sehir
import birincil as B
from common3d import T, pill, blit, F_XB, F_B, F_SB, F_M, CYAN, AMBER, WHITE, MUTED, RED, GREEN
from render_kit import card, corner_tag

FPS = 60
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b5"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-05", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 5"
SENARYO = os.path.join(ROOT, "bolum-05", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-05", "cizim", "kelimeler.json")) if os.path.exists(c)]
KEL = json.load(open(_KC[0], encoding="utf-8")) if _KC else None


def _nrm(w):
    w = w.replace("İ", "i").replace("I", "ı").lower()
    w = re.sub(r"[^0-9a-zçğıöşü%]", "", w)
    return w.replace("üretic", "üretec")          # transkript "üretici" yaziyor (ses dogru: "üreteci")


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


# ----------------------------------------------------------------- sehir caddesi (benzetme)
TUMSEK = (40.0, 62.0, 84.0, 106.0)
KAVSAK = 150.0


def _hiz_tablosu(v0=13.0, vmin=3.2, k=0.62, dt=0.02, T_=60.0):
    """tumseklerden gectikce yavaslayan arac: (zaman, x, hiz) tablosu (tumsek arasinda hafif hizlanma yok)."""
    xs, vs = [], []
    x, v = -30.0, v0
    gecti = set()
    n = int(T_ / dt)
    for i in range(n):
        xs.append(x)
        vs.append(v)
        for j, tx in enumerate(TUMSEK):
            if j not in gecti and x > tx - 3.0:
                gecti.add(j)
        hedef = max(vmin, v0 * (k ** len(gecti)))
        v += (hedef - v) * min(1.0, dt * 1.6)
        x += v * dt
    return np.array(xs), np.array(vs), dt


_HX, _HV, _HDT = _hiz_tablosu()


def arac_tumsek(u):
    i = int(max(0, min(len(_HX) - 1, u / _HDT)))
    return _HX[i], _HV[i]


def sehir_sahne(u, carx, cary_hiz=1.0, polis_el=0.0, kavsak=True, ek_arac=True):
    S = Sahne()
    gece(S)
    S.exposure = 1.9
    S.fog = (0.004, 0.02, 0.0, 0.7)
    sehir.cadde(S, x0=-60.0, x1=230.0, tumsekler=TUMSEK, kavsak=KAVSAK if kavsak else None, lamba=1.0)
    sehir.arac_ciz(S, carx, z=-2.2, col=(0.62, 0.64, 0.68), tumsek_x=TUMSEK)
    if ek_arac:
        sehir.arac_ciz(S, 190.0 - u * 6.0, z=2.2, col=(0.12, 0.16, 0.3), yon=-1, tumsek_x=TUMSEK)
    if kavsak:
        sehir.polis(S, TRS((KAVSAK - 3.0, 0.0, -1.2), ry(math.pi)), el=polis_el, t=u)
        S.light((KAVSAK - 3.0, 6.5, -1.2), 9.0, (1.0, 0.9, 0.75), 1.4)
    S.shadow_box = ((carx + 20, 2, 0), 40)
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


# ================================================================= SAHNE 1 · Kubbenin altinda
D1 = DURS[0]
S1 = dict(ama=at(0, "Ama kubbenin"), abd=at(0, "Amerikan Enerji"), asil=at(0, "Reaktörün asıl"),
          nrc=at(0, "Nükleer Düzenleme Kurulu'na göre ısıyı"), bu=at(0, "Bu ısıyı"), orada=at(0, "Orada ikinci"),
          gecen=at(0, "Geçen bölümün"), bugun=at(0, "Bugün o kabın"), soru=at(0, "Sorumuz şu"), sehir=at(0, "Bunu bir şehir"),
          notron=at(0, "Nötronlar caddelerdeki"), su=at(0, "Su, araçları"), kontrol=at(0, "Kontrol çubukları ise"),
          bir=at(0, "Bir de bu şehrin"), hepsi=at(0, "Hepsini sırayla"))


def s1_yol(v, u):
    cx = car_x(u)
    k = sm(u / max(1.0, S1["ama"] - 1.0))
    e = np.array([cx - 9 - 7 * k, 1.6 + 1.9 * k, ROAD_Z + 9 + 7 * k])
    g = np.array([cx + 6 + 4 * k, 1.2 + 1.8 * k, ROAD_Z - 2 - 4 * k])
    w = fade(u, S1["ama"] - 2.5, S1["ama"] + 3.0)
    e = e * (1 - w) + np.array([-120, 22, 130]) * w
    g = g * (1 - w) + np.array([0, 30, -10]) * w
    cam = Cam(tuple(e), tuple(g), fov=38 + 2 * w, far=8000, aperture=0.12)
    S = santral_gece(u, cam, carx=cx)
    return ciz(S, cam, u)


def s1_kubbe(v, u):
    cut = fade(u, S1["ama"] + 2.0, S1["ama"] + 6.0) * 0.85
    keys = [(S1["ama"], (-120, 22, 130), (0, 30, -10), 40), (S1["abd"] + 2.0, (-70, 46, 70), (0, 22, 0), 40),
            (S1["bu"] + 1.0, (-42, 40, 40), (0, 18, 0), 40)]
    cam = path(u, keys, far=8000, aperture=0.12)
    S = santral_gece(u, cam, carx=car_x(u), cut=cut)
    img = ciz(S, cam, u)
    cardl(img, ["Reaktör: santralin kalbi"], 960, 150, win(u, S1["abd"] + 0.5, S1["nrc"] + 0.2), 54, amber=True)
    cardl(img, ["Isı: kabın içindeki çekirdekte"], 960, 150, win(u, S1["nrc"] + 0.4, S1["bu"] + 0.2), 52)
    cardl(img, ["Birincil su → buhar üreteci → ikincil su buhar olur"], 960, 150, fade(u, S1["bu"] + 0.4, S1["bu"] + 1.0), 46)
    return img


def kap_kesit_sahne(u, glow=0.05, head=True, head_lift=0.0, crdm=True, core=True, fici_y=0.0, ust=True, numune_kalk=0.0,
                    rcca_ins=None, ust_hl=0.0, n_core=None, kaplama_hl=0.0, zem=True, fici_on=True, numune_ek=None):
    """kesitli reaktor kabi (+z yarisi acik) ve ic donanimi; bina ici isik."""
    S = Sahne()
    ortam_ic(S, r=9.0, c=(0, 5, 0))
    mat_kap(S, np.eye(4), cut=1.0, head=head, head_lift=head_lift, nozul_kes=True)
    kaplama(S, np.eye(4), kaplama_hl)
    if crdm and head:
        kontrol.crdm(S, np.eye(4), hy=9.0 + head_lift)
    if fici_on:
        B.fici(S, TRS((0, fici_y, 0)), cut=1.0, numune_kalk=numune_kalk)
    if numune_ek is not None:                 # kesit duzlemine yakin, gorunen numune tutucusu (yukari cekilir)
        a = math.pi * 1.035
        p = (math.cos(a) * (B.FICI_R + 0.08), 3.6 + fici_y + numune_ek, math.sin(a) * (B.FICI_R + 0.08))
        S.add(BOX, TRS(p, ry(-a), (0.07, 1.1, 0.16)), B.CELIK.but(emi=(0.12, 0.09, 0.02)))
        S.add(BOX, TRS((p[0], p[1] + 0.6, p[2]), ry(-a), (0.09, 0.08, 0.2)), B.CELIK)
        for k in range(3):
            S.add(CYL_LO, TRS((p[0], p[1] - 0.35 + k * 0.32, p[2] + 0.02), rx(math.pi / 2), (0.028, 0.1, 0.028)), KAPLAMA)
    if core:
        if n_core is None:
            for (x, z) in yakit.core_positions():
                if z < 0.12:                   # kesit: on yari acik (akis parcaciklari gorunsun)
                    yakit.assembly(S, TRS((x, B.CORE_Y + fici_y, z)), lod=1, glow=glow)
        else:
            for k, (x, z) in enumerate(yakit.core_positions()):
                if k < n_core and z < 0.12:
                    yakit.assembly(S, TRS((x, B.CORE_Y + fici_y, z)), lod=1, glow=glow)
    if ust:
        B.ust_ic(S, TRS((0, fici_y, 0)), cut=1.0, hl=ust_hl)
    if rcca_ins is not None:
        top = B.CORE_Y + 0.07 + yakit.ROD_L
        for (x, z) in yakit.core_positions(0.43):
            if x * x + z * z > 1.55 ** 2 or z > 0.05:
                continue
            yb = top + 0.15 - rcca_ins * yakit.ROD_L
            S.add(BOX, TRS((x, yb + 0.55, z), s=(0.17, 0.05, 0.17)), kontrol.ORUMCEK)
            S.add(CYL_LO, TRS((x, yb + 0.55 + (B.UST_DESTEK_Y + 1.2 - yb - 0.55) / 2, z), s=(0.025, B.UST_DESTEK_Y + 1.2 - yb - 0.55, 0.025)), kontrol.ORUMCEK)
            S.add(BOX, TRS((x, yb + 0.55 - 0.5 * rcca_ins * yakit.ROD_L, z), s=(0.15, max(0.02, rcca_ins * yakit.ROD_L), 0.15)),
                  kontrol.ABSORBAN.but(alpha=0.95))
    if zem:
        zemin(S, -2.65)
    S.light((0, 6.0, 3.0), 7.0, (0.6, 0.8, 1.0), 0.9)
    return S


def s1_kap(v, u):
    S = kap_kesit_sahne(u, glow=0.12)
    cam = path(u, [(S1["gecen"] - 1, (10.0, 10.5, 17.0), (0, 4.8, 0), 40), (S1["sehir"], (8.0, 8.5, 14.5), (0, 4.4, 0), 40)], aperture=0.1)
    img = ciz(S, cam, u)
    cardl(img, ["Çekirdekte kim ne iş yapar?"], 960, 150, fade(u, S1["soru"] + 0.3, S1["soru"] + 1.0), 56, amber=True)
    return img


def s1_sehir(v, u):
    x, vv = arac_tumsek(v + 2.0)
    cam = Cam((x - 13.0, 2.9, 6.6), (x + 8.0, 1.0, -1.6), fov=46, far=2000, aperture=0.15)
    S = sehir_sahne(u, x)
    img = ciz(S, cam, u)
    kutu(img, 330, 70, 1590, 230, win(u, S1["notron"] - 0.2, S1["bir"] + 0.1), op=0.6)
    label(img, "Nötronlar = araçlar", 960, 110, win(u, S1["notron"], S1["bir"] + 0.1), 44, WHITE, F_B, 1400)
    label(img, "Su = hız tümsekleri · Kontrol çubukları = trafik polisi", 960, 180,
          win(u, S1["su"], S1["bir"] + 0.1) * (0.5 + 0.5 * fade(u, S1["kontrol"], S1["kontrol"] + 0.6)), 40, AMBER, F_SB, 1500)
    return img


OYUNCU = ["Yakıt", "Su", "Kontrol çubukları", "Pompalar ve basınçlandırıcı"]


def s1_devre(v, u):
    S = devre_sahne(u, akis=fade(v, 0.5, 2.0))
    cam = path(v, [(0, (30.0, 30.0, 36.0), (0, 8.0, 0), 42), (D1, (24.0, 27.0, 40.0), (0, 8.0, 0), 42)], far=400, aperture=0.05)
    img = ciz(S, cam, u)
    a = fade(u, S1["bir"] + 1.0, S1["bir"] + 1.6)
    kutu(img, 260, 880, 1660, 980, a, op=0.6)
    label(img, "Yakıt · Su · Kontrol çubukları · Pompalar ve basınçlandırıcı", 960, 930, a, 42, WHITE, F_B, 1500)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_yol), (S1["ama"] - 0.3, s1_kubbe), (S1["gecen"] - 0.3, s1_kap), (S1["sehir"] - 0.3, s1_sehir),
                     (S1["bir"] - 0.3, s1_devre)], xf=1.0)


# ================================================================= SAHNE 2 · Celik kap ve cekirdek
D2 = DURS[1]
S2 = dict(nrc=at(1, "Nükleer Düzenleme Kurulu'nun el"), alti=at(1, "Altı, yarım"), ust=at(1, "Üstteki yarım"),
          kap=at(1, "Kap, manganlı"), sogutma=at(1, "Soğutma suyuna"), fici=at(1, "Kabın içine"), alt=at(1, "Fıçının alt"),
          dis=at(1, "Fıçının dışında"), belli=at(1, "Belli aralıklarla"), peki=at(1, "Peki içeride"),
          el=at(1, "El kitabına göre dört"), kucuk=at(1, "Daha küçük"), kurul=at(1, "Kurula göre basınçlı"),
          enerji=at(1, "Enerji Bakanlığı'na göre bir demette"), iste=at(1, "İşte ilk"), ama=at(1, "Ama yakıt"))


def s2_kapak(v, u):
    lift = 3.2 * fade(u, S2["ust"] + 1.0, S2["ust"] + 5.0)
    S = Sahne()
    ortam_ic(S, r=10.0, c=(0, 5, 0))
    mat_kap(S, np.eye(4), cut=0.0, head=True, head_lift=lift)
    kontrol.crdm(S, np.eye(4), hy=9.0 + lift)
    zemin(S, -2.65)
    for k in range(4):                         # kap nozullarindan tasinir: nozul altinda celik destek ayaklari
        a = math.pi / 4 + k * math.pi / 2
        S.add(BOX, TRS((math.cos(a) * 3.1, (-2.65 + 7.1) / 2, math.sin(a) * 3.1), ry(-a), (0.7, 9.75, 0.7)), B.VANA_M)
    santral.human(S, TRS((4.2, -2.6, 2.5), ry(-0.6)))
    S.light((4, 8, 6), 12, (0.8, 0.9, 1.0), 0.8)
    cam = path(u, [(0, (12.0, 5.0, 20.0), (0, 4.5, 0), 40), (S2["ust"], (11.0, 6.5, 20.5), (0, 6.0, 0), 42),
                   (S2["kap"], (10.0, 8.0, 20.0), (0, 7.5, 0), 44)], aperture=0.08)
    img = ciz(S, cam, u)
    cardl(img, ["Reaktör kabı"], 960, 150, win(u, S2["nrc"] + 0.4, S2["ust"] + 0.2), 54)
    x, y = proj(cam, (2.42, 0.0, 0.6))
    etiket(img, "yarım küre alt başlık", x + 170, y + 40, win(u, S2["alti"] + 0.3, S2["ust"] + 0.2), 36)
    cardl(img, ["Sökülebilir kapak → yakıt değişimi"], 960, 150, fade(u, S2["ust"] + 0.4, S2["ust"] + 1.0), 50, amber=True)
    return img


def s2_duvar(v, u):
    S = kap_kesit_sahne(u, glow=0.0, head=False, core=False, ust=False, crdm=False, fici_on=False,
                        kaplama_hl=0.6 * win(u, S2["sogutma"] + 0.3, S2["fici"] + 0.2, 1.0))
    S.light((-1.6, 5.0, 1.6), 3.0, (0.85, 0.9, 1.0), 1.2)
    cam = path(v, [(0, (2.5, 7.0, 7.5), (-1.6, 4.5, -0.3), 40), (2.5, (0.2, 5.8, 4.0), (-2.2, 4.5, -0.1), 38), (7, (-1.55, 4.95, 1.45), (-2.3, 4.5, 0.0), 34)], near=0.02, aperture=0.12)
    img = ciz(S, cam, u)
    x, y = proj(cam, (-2.36, 4.75, 0.0))
    cizgi(img, (x, y), (x - 160, y - 160), win(u, S2["kap"] + 0.4, S2["fici"] + 0.2), WHITE, 3)
    etiket(img, "Mangan-molibden çeliği", x - 300, y - 200, win(u, S2["kap"] + 0.4, S2["fici"] + 0.2), 40, WHITE)
    x, y = proj(cam, (-2.19, 4.3, 0.0))
    cizgi(img, (x, y), (x + 170, y + 150), win(u, S2["sogutma"] + 0.4, S2["fici"] + 0.2), CYAN, 3)
    etiket(img, "İç yüz: paslanmaz çelik kaplama", x + 330, y + 190, win(u, S2["sogutma"] + 0.4, S2["fici"] + 0.2), 40, CYAN)
    return img


def s2_fici(v, u):
    drop = 9.5 * (1 - fade(u, S2["fici"] + 0.2, S2["fici"] + 4.5))
    n = int(193 * fade(u, S2["alt"] + 1.5, S2["alt"] + 6.0))
    kalk = 1.2 * fade(u, S2["belli"] + 0.5, S2["belli"] + 3.5)
    S = kap_kesit_sahne(u, glow=0.0, head=False, crdm=False, fici_y=drop, ust=False, n_core=n, numune_ek=kalk)
    cam = path(u, [(S2["fici"], (6.5, 11.0, 12.5), (0, 5.5, 0), 42), (S2["alt"] + 1, (6.0, 8.0, 11.5), (0, 3.6, 0), 40),
                   (S2["dis"], (-0.2, 5.8, 4.6), (-2.0, 4.2, -0.1), 38), (S2["peki"], (0.0, 6.4, 4.4), (-2.0, 4.8, -0.1), 38)],
               aperture=0.12)
    img = ciz(S, cam, u)
    x, y = proj(cam, (1.98, 7.0 + drop, -0.3))
    etiket(img, "Çekirdek fıçısı", x + 120, y, win(u, S2["fici"] + 0.6, S2["dis"] + 0.2), 38)
    x, y = proj(cam, (0.0, B.ALT_PLAKA_Y, 0.9))
    etiket(img, "Alt destek plakası", x, y + 60, win(u, S2["alt"] + 0.5, S2["dis"] + 0.2), 38, CYAN)
    a = math.pi * 1.035
    x, y = proj(cam, (math.cos(a) * 2.06, 4.3 + kalk, math.sin(a) * 2.06))
    cizgi(img, (x, y), (x - 170, y - 90), win(u, S2["dis"] + 0.5, S2["peki"] + 0.2), AMBER, 3)
    etiket(img, "Numune tutucuları", x - 330, y - 120, win(u, S2["dis"] + 0.5, S2["peki"] + 0.2), 38, AMBER)
    return img


def s2_cekirdek(v, u):
    S = kap_kesit_sahne(u, glow=0.03, head=False, crdm=False, ust=False, core=False)
    for (x, z) in yakit.core_positions():      # ustten bakista 193 demetin tamami
        yakit.assembly(S, TRS((x, B.CORE_Y, z)), lod=1, glow=0.03)
    cam = path(v, [(0, (0.6, 15.0, 5.0), (0, 4.0, 0.0), 40), (30, (0.4, 14.0, 4.0), (0, 4.0, 0.0), 40)], aperture=0.06)
    img = ciz(S, cam, u)
    a = win(u, S2["el"] + 0.4, S2["enerji"] + 0.2)
    p0, p1 = proj(cam, (-2.197, 5.55, 0.0)), proj(cam, (2.197, 5.55, 0.0))
    cizgi(img, p0, p1, a, AMBER, 4)
    for p in (p0, p1):
        cizgi(img, (p[0], p[1] - 22), (p[0], p[1] + 22), a, AMBER, 4)
    cardl(img, ["193 demet · iç çap 173 inç ≈ 4,4 m"], 960, 150, a, 50, amber=True)
    cardl(img, ["İki döngülü: 121 demet · PWR: 150-200 demet"], 960, 150, win(u, S2["kucuk"] + 0.4, S2["enerji"] + 0.2), 46)
    return img


def s2_demet(v, u):
    S = Sahne()
    ortam_ic(S, r=2.4, c=(0, 2.0, 0))
    S.add(PLANE_HI, TRS((0, 0, 0), s=(30, 1, 30)), Mat(srgb((72, 74, 76)), 0.95, 0.0, pat="beton", scale=0.6))
    yakit.assembly(S, np.eye(4))
    S.light((1, 3.5, 1.5), 6, (1, 0.97, 0.92), 0.9)
    S.light((0.8, 1.0, 1.2), 4, (1, 0.97, 0.92), 0.7)
    k = sm(v / 14.0)
    cam = Cam((0.95 - 0.2 * k, 3.2 + 0.9 * k, 1.35 - 0.1 * k), (0.0, 3.0 + 0.8 * k, 0.0), fov=42, near=0.01, far=200, aperture=0.15)
    img = ciz(S, cam, u)
    cardl(img, ["Bir demette 200'den fazla çubuk"], 960, 150, win(u, S2["enerji"] + 0.4, S2["iste"] + 0.2), 50, amber=True)
    cardl(img, ["1 · Yakıt: fisyonun olduğu yer"], 960, 150, fade(u, S2["iste"] + 0.3, S2["iste"] + 1.0), 54)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_kapak), (S2["kap"] - 0.3, s2_duvar), (S2["fici"] - 0.3, s2_fici), (S2["peki"] - 0.3, s2_cekirdek),
                     (S2["enerji"] - 0.3, s2_demet)], xf=1.0)


# ================================================================= SAHNE 3 · Hiz tumsegi: su
D3 = DURS[2]
S3 = dict(enerji=at(2, "Enerji Bakanlığı'na göre reaktör"), yav=at(2, "Yavaşlatıcı ne"), nrc=at(2, "Nükleer Düzenleme Kurulu, yavaşlatıcıyı"),
          sirad=at(2, "Sıradan su"), hiz=at(2, "Hız tümseklerini"), notron=at(2, "Nötron da"), yavasl=at(2, "Yavaşlayan nötronun"),
          eb=at(2, "Enerji Bakanlığı'na göre yavaşlatıcı"), ikinci=at(2, "Suyun ikinci"), sorun=at(2, "Burada bir sorun"),
          bas=at(2, "Basınçlı su reaktöründe buna"), eb2=at(2, "Enerji Bakanlığı'na göre bu reaktörler"), abd=at(2, "Amerika'daki ticari"),
          bak=at(2, "Bakanlığa göre bunların"), bu=at(2, "Bu bölümde"))


def su_alti_demetler(S, u, rcca=None, n_rcca=1, bor=0.0, akis=0.0):
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0.217, 0), (0, -0.217), (-0.217, -0.217), (0.217, -0.217), (-0.217, 0.217), (0, 0.217), (0.217, 0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=-1)
    if rcca is not None:
        for (x, z) in [(0, 0), (-0.217, -0.217), (0.217, -0.217)][:n_rcca]:
            kontrol.rcca(S, TRS((x, 0, z)), ins=rcca)
    if bor > 0:
        rng = np.random.default_rng(21)
        for i in range(160):
            p = rng.uniform([-0.3, 3.6, -0.3], [0.3, 4.3, 0.3])
            p[1] = 3.6 + (p[1] - 3.6 + u * 0.01 * (1 + i % 3)) % 0.7
            S.particle(tuple(p), 0.004, (0.85, 0.9, 1.0, 0.45 * bor), kind=0, add=True)
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=30, size=0.002, speed=0.04)
    S.light((0.3, 4.6, 0.5), 0.9, (0.6, 0.9, 1.0), 3.0)


def s3_su(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.25, cscale=10)
    S.shadow_box = ((0, 3.5, 0), 0.7)
    S.shadow_bias = 0.0006
    su_alti_demetler(S, u)
    cam = path(v, [(0, (0.62, 4.5, 0.82), (0, 3.8, -0.05), 42), (20, (0.5, 4.35, 0.72), (0, 3.75, -0.05), 40)], near=0.01, aperture=0.3)
    img = ciz(S, cam, u)
    cardl(img, ["2 · Su: soğutucu + yavaşlatıcı"], 960, 150, win(u, S3["enerji"] + 1.0, S3["yav"] + 0.2), 54, amber=True)
    return img


def water_mols(n=26, seed=9):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        c = rng.uniform([-14, -5, -6], [14, 5, 4])
        R = ry(rng.uniform(0, 6.28)) @ rx(rng.uniform(0, 6.28))
        out.append((c, R))
    return out


WM = water_mols()


def su_molekulleri(S):
    O = Mat(srgb((220, 60, 60)), 0.3, emi=(0.08, 0.01, 0.01))
    Hm = Mat(srgb((235, 235, 240)), 0.3, emi=(0.04, 0.04, 0.05))
    ang = math.radians(104.5) / 2
    for i, (c, R) in enumerate(WM):
        S.add(SPH, TRS(tuple(c), s=0.9), O)
        for sgn in (-1, 1):
            d = R @ np.array([math.sin(sgn * ang), math.cos(ang), 0]) * 1.05
            S.add(SPH, TRS(tuple(c + d), s=0.55), Hm)


def yavas_yol(Lk, ncol=19, seed=3):
    tk = np.cumsum([0.0] + [0.35 * 1.12 ** i for i in range(ncol)])
    tk = tk / tk[-1] * Lk
    rng = np.random.default_rng(seed)
    pts = [np.array([-16.0, 0.0, 0.0])]
    for i in range(ncol):
        step = rng.normal(0, 1, 3) * 2.0 + np.array([1.6, 0, 0])
        pts.append(pts[-1] + step * (1.0 - i / 26))
    pts = np.array(pts)
    pts[:, 1] = np.clip(pts[:, 1], -4, 4)
    pts[:, 2] = np.clip(pts[:, 2], -5, 3)
    return tk, pts


def yol_konum(tk, pts, v):
    ncol = len(pts) - 1
    i = max(0, min(int(np.searchsorted(tk, v) - 1), ncol - 1))
    f = clamp01((v - tk[i]) / max(tk[i + 1] - tk[i], 1e-3))
    return pts[i] * (1 - f) + pts[i + 1] * f, i


LK3 = None


def s3_yavas(v, u, bolme=False):
    """notron su molekulleri arasinda carpisarak yavaslar; bolme: sonunda U-235 cekirdegine ulasip boler."""
    S = Sahne()
    atom_ortami(S)
    su_molekulleri(S)
    Lk = max(6.0, S3["hiz"] - S3["yav"] - 0.5)
    tk, pts = yavas_yol(Lk)
    vv = (u - S3["yav"] + 0.3) if not bolme else Lk + (u - S3["yavasl"] + 0.3) * 0.8
    pos, i = yol_konum(tk, pts, min(vv, Lk))
    end = pts[-1]
    uc = atom.get("U235")
    cU = end + np.array([3.5, 0.0, 0.0])
    split = fade(u, S3["yavasl"] + 2.0, S3["yavasl"] + 2.6) if bolme else 0.0
    if split < 1:
        atom.draw(S, uc.P, uc.isp, tuple(cU), 0.22, R=ry(u * 0.2))
    if vv < Lk + 1.0:
        tr = [yol_konum(tk, pts, min(vv, Lk) - k * 0.04)[0] for k in range(1, 18)]
        if vv > Lk:
            pos = end + (cU - end) * clamp01(vv - Lk)
        atom.neutron(S, pos, 0.5, glow=1.4, trail=tr)
    if split > 0:
        S.particle(tuple(cU), 3 + 10 * split, (1.0, 0.75, 0.4, 0.7 * (1 - split * 0.7)), add=True)
        for j, d in enumerate([(1, 0.6, 0.2), (0.8, -0.7, -0.3), (0.3, 0.2, 1.0)]):
            p = cU + np.array(d) * (2 + 9 * split)
            atom.neutron(S, p, 0.45, glow=1.4, trail=[cU + np.array(d) * (2 + 9 * split) * (1 - 0.06 * k) for k in range(1, 10)])
        for s_, off in ((1, 2.0), (-1, -2.0)):
            S.add(SPH, TRS(tuple(cU + np.array([off * (1 + 2 * split), s_ * 0.6 * split, 0])), s=1.0), atom.PROTON_GLOW)
    atom.dust(S, u, n=120, R=40, a=0.15)
    cx = min(pos[0], end[0] + 2.0) if split <= 0 else cU[0] - 1
    cam = Cam((cx * 0.6 - 2, 6, 24), (cx * 0.6, 0, 0), fov=44, aperture=0.2)
    img = ciz(S, cam, u)
    if not bolme:
        ncount = min(int(np.searchsorted(tk, vv)), 19)
        label(img, "çarpışma: %d" % max(ncount - 1, 0), 1560, 140, fade(vv, 0.5, 1.2), 54, AMBER, F_XB)
        kutu(img, 160, 820, 1760, 990, win(u, S3["nrc"] + 0.3, S3["hiz"] + 0.6), op=0.6)
        label(img, "Yavaşlatıcı: hızlı nötronu yavaşlatır → fisyon olasılığı artar", 960, 870, win(u, S3["nrc"] + 0.4, S3["hiz"] + 0.6), 42, WHITE, F_B, 1550)
        label(img, "Sıradan su · ağır su · grafit", 960, 945, win(u, S3["sirad"] + 0.3, S3["hiz"] + 0.6), 38, CYAN, F_SB, 1500)
    else:
        cardl(img, ["Yavaş nötron → fisyon olasılığı artar"], 960, 150, win(u, S3["yavasl"] + 0.4, S3["ikinci"] + 0.2), 50, amber=True)
        label(img, "Yavaşlatıcı zincirleme tepkimenin sürmesine yardım eder", 960, 870, fade(u, S3["eb"] + 0.4, S3["eb"] + 1.0), 40, WHITE, F_SB, 1600)
    return img


def s3_cadde(v, u):
    x, vv = arac_tumsek(v + 1.0)
    cam = Cam((x - 11.0, 2.4, 7.5), (x + 6.0, 0.8, -1.5), fov=46, far=2000, aperture=0.15)
    S = sehir_sahne(u, x, kavsak=False)
    img = ciz(S, cam, u)
    etiket(img, "hız tümseği", 960, 150, fade(v, 0.8, 1.5), 50, AMBER, F_B)
    gosterge(img, 1680, 800, 130, vv / 14.0, fade(v, 1.0, 1.8), "HIZ")
    label(img, "Nötron da suda yavaşlar", 760, 930, fade(u, S3["notron"] + 0.3, S3["notron"] + 1.0), 46, WHITE, F_B, 1200)
    return img


def akis_parcaciklari(S, u, a, x0=-0.33, x1=0.33, z0=0.11, z1=0.2, y0=0.2, y1=4.0, n=160, sz=0.012, sicak=1.0, hiz=0.25):
    rng = np.random.default_rng(17)
    for i in range(n):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        y = y0 + ((rng.uniform(0, y1 - y0) + u * hiz * rng.uniform(0.8, 1.2)) % (y1 - y0))
        h = clamp01((y - y0) / (y1 - y0)) * sicak
        c = renk_su(h)
        S.particle((x, y, z), sz, (c[0], c[1], c[2], 0.9 * a), add=False)


def s3_akis(v, u):
    S = Sahne()
    ortam_su(S, dens=0.6, caus=0.2, cscale=10)
    S.shadow_box = ((0, 2.0, 0), 2.4)
    S.shadow_bias = 0.0008
    for (x, z) in [(-0.217, 0), (0, 0), (0.217, 0), (-0.217, -0.217), (0, -0.217), (0.217, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=-1, glow=0.02)
    akis_parcaciklari(S, u, 0.8 * fade(v, 0.3, 1.5), y0=0.1, y1=3.9, n=320, sz=0.012)
    S.light((0.4, 2.0, 1.2), 3.0, (0.6, 0.85, 1.0), 0.8)
    cam = path(v, [(0, (0.35, 1.2, 1.9), (0.0, 1.7, 0.0), 40), (14, (0.4, 2.5, 1.8), (0.0, 2.6, 0.0), 40)], near=0.01, aperture=0.2)
    img = ciz(S, cam, u)
    cardl(img, ["Su ısıyı alır"], 960, 150, fade(u, S3["ikinci"] + 2.0, S3["ikinci"] + 2.6), 54, amber=True)
    label(img, "soğuk", 300, 880, fade(v, 2.0, 2.6), 40, (120, 180, 255), F_B)
    label(img, "sıcak", 300, 230, fade(v, 2.6, 3.2), 40, (255, 150, 70), F_B)
    return img


def s3_basinc(v, u):
    S = kap_kesit_sahne(u, glow=0.08)
    akis_parcaciklari(S, u, 0.9, x0=-1.8, x1=1.8, z0=0.25, z1=0.4, y0=B.CORE_Y + 0.1, y1=B.CORE_Y + 3.8, n=220, sz=0.05, hiz=0.9)
    cam = path(v, [(0, (8.0, 9.0, 17.0), (0, 4.4, 0), 40), (30, (9.5, 7.5, 18.0), (0, 4.2, 0), 40)], aperture=0.1)
    img = ciz(S, cam, u)
    b = fade(u, S3["eb2"] + 0.3, S3["eb2"] + 3.0)
    gosterge(img, 1680, 800, 130, 0.35 + 0.5 * b, fade(u, S3["sorun"] + 0.5, S3["sorun"] + 1.2) * (1 - fade(u, S3["abd"], S3["abd"] + 0.6)), "BASINÇ")
    cardl(img, ["Yüksek basınç → su kaynamaz"], 960, 150, win(u, S3["eb2"] + 0.5, S3["abd"] + 0.2), 52, amber=True)
    cardl(img, ["ABD'deki ticari reaktörlerin hepsi: hafif su reaktörü"], 960, 150, win(u, S3["abd"] + 0.4, S3["bak"] + 0.2), 44)
    cardl(img, ["≈ üçte biri kaynar su reaktörü: buhar kabın içinde"], 960, 150, win(u, S3["bak"] + 0.4, S3["bu"] + 0.2), 44)
    cardl(img, ["Bu bölüm: basınçlı su reaktörü"], 960, 150, fade(u, S3["bu"] + 0.3, S3["bu"] + 1.0), 48, amber=True)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_su), (S3["yav"] - 0.3, s3_yavas), (S3["hiz"] - 0.3, s3_cadde),
                     (S3["yavasl"] - 0.3, lambda v, uu: s3_yavas(v, uu, bolme=True)), (S3["ikinci"] - 0.3, s3_akis),
                     (S3["sorun"] - 0.3, s3_basinc)], xf=1.0)


# ================================================================= SAHNE 4 · Trafik polisi: kontrol cubuklari
D4 = DURS[3]
S4 = dict(nrc=at(3, "Nükleer Düzenleme Kurulu'na göre kontrol"), notron=at(3, "Nötronları yutar"), trafik=at(3, "Trafik polisi elini"),
          kontrol=at(3, "Kontrol çubukları çekirdeğe"), eb=at(3, "Enerji Bakanlığı'na göre çubuklar"),
          bas=at(3, "Basınçlı su reaktöründe çubuklar"), el=at(3, "El kitabına göre bu yapının"), bu=at(3, "Bu yapının bir"),
          su=at(3, "Su, demetlerin"), ust=at(3, "Üst iç donanım, çekirdeğin"), acil=at(3, "Acil bir"), kurul=at(3, "Kurul bunu"),
          oto=at(3, "Bu, otomatik"), yavas=at(3, "Bir de yavaş"), el2=at(3, "El kitabına göre kimyasal"), ayni=at(3, "Aynı sistem"),
          boy=at(3, "Böylece soğutma"))


def polis_arac_x(u, t_dur):
    """kavsaga gelen arac: t_dur'dan sonra yavaslayip polisin onunde durur."""
    v0 = 9.0
    xs = KAVSAK - 70.0
    if u < t_dur:
        return xs + v0 * u
    d = u - t_dur
    tb = 3.2
    return xs + v0 * t_dur + v0 * (min(d, tb) - min(d, tb) ** 2 / (2 * tb))


def s4_polis(v, u):
    t_dur = S4["trafik"] - 2.0
    x = polis_arac_x(u, t_dur)
    el = fade(u, 0.8, 2.0) * (1 - fade(u, S4["nrc"] - 1.0, S4["nrc"])) + fade(u, S4["trafik"] - 0.2, S4["trafik"] + 0.8)
    S = sehir_sahne(u, x, polis_el=clamp01(el))
    cam = path(u, [(0, (KAVSAK - 19.0, 2.2, 6.6), (KAVSAK - 3.0, 1.3, -1.2), 42), (12, (KAVSAK - 16.0, 2.0, 6.4), (KAVSAK - 4.0, 1.2, -1.2), 42)],
               far=2000, aperture=0.15)
    img = ciz(S, cam, u)
    cardl(img, ["3 · Kontrol çubukları: trafik polisi"], 960, 150, win(u, 0.3, S4["nrc"] + 0.2), 54, amber=True)
    return img


def ins_kural(u):
    a = fade(u, S4["kontrol"] + 0.3, S4["kontrol"] + 3.0)
    b = fade(u, S4["eb"] + 2.2, S4["eb"] + 4.8)
    return 0.05 + 0.55 * a - 0.5 * b


def s4_kume(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.6, 0), 0.8)
    S.shadow_bias = 0.0006
    ins = ins_kural(u)
    su_alti_demetler(S, u, rcca=ins)
    cam = path(u, [(S4["nrc"], (0.5, 4.5, 0.6), (0, 3.95, 0), 40), (S4["kontrol"] + 1, (0.62, 4.2, 0.8), (0, 3.75, 0), 42),
                   (S4["bas"], (0.5, 4.1, 0.65), (0, 3.75, 0), 42)], near=0.01, aperture=0.4)
    img = ciz(S, cam, u)
    cardl(img, ["Hafniyum, bor… nötron yutar"], 560, 150, win(u, S4["nrc"] + 0.8, S4["trafik"] + 0.2), 50)
    a = win(u, S4["trafik"] + 0.2, S4["bas"] + 0.3)
    p = 1.0 - (ins - 0.05) / 0.55 * 0.7
    guc_cubugu(img, 1700, 280, 420, 0.25 + 0.6 * p, a)
    label(img, "İçeri → tepkime yavaşlar", 700, 150, a * (1 - fade(u, S4["eb"] + 2.0, S4["eb"] + 2.6)), 50, WHITE, F_B, 1200)
    label(img, "Dışarı → tepkime hızlanır", 700, 150, a * fade(u, S4["eb"] + 2.2, S4["eb"] + 2.8), 50, AMBER, F_B, 1200)
    return img


def s4_ustic(v, u):
    hl = 0.3 * win(u, S4["bas"] + 2.5, S4["acil"] - 0.3, 1.0)
    S = kap_kesit_sahne(u, glow=0.06, ust_hl=hl, rcca_ins=0.15)
    itme = fade(u, S4["su"], S4["su"] + 1.5)
    if itme > 0:
        akis_parcaciklari(S, u, itme, x0=-1.8, x1=1.8, z0=0.25, z1=0.4, y0=B.CORE_Y + 0.1, y1=B.UST_PLAKA_Y, n=240, sz=0.05,
                          hiz=1.2, sicak=0.9)
    cam = path(u, [(S4["bas"], (8.0, 12.0, 16.5), (0, 6.5, 0), 40), (S4["el"], (5.5, 9.5, 11.5), (0, 6.6, 0), 40),
                   (S4["su"], (7.0, 8.0, 14.5), (0, 5.0, 0), 40)], aperture=0.12)
    img = ciz(S, cam, u)
    cardl(img, ["Çubuklar yukarıdan gelir"], 960, 150, win(u, S4["bas"] + 0.4, S4["el"] + 0.2), 50)
    x, y = proj(cam, (1.0, 6.8, -0.2))
    etiket(img, "Üst iç donanım: kılavuz sütunlar", x + 200, y - 40, win(u, S4["el"] - 1.5, S4["su"] + 0.2), 40, AMBER)
    cardl(img, ["Akış yukarı iter → üst iç donanım tutar"], 960, 150, win(u, S4["su"] + 0.6, S4["acil"] + 0.2), 48, amber=True)
    return img


def s4_scram(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.0, 0), 1.6)
    S.shadow_bias = 0.0008
    t0 = S4["kurul"] + 1.2
    k = clamp01((u - t0) / 3.0)
    ins = 0.08 + (yakit.ROD_L * 0.9 - 0.08) * sm(k)
    su_alti_demetler(S, u, rcca=ins, n_rcca=3)
    cam = path(u, [(S4["acil"], (0.6, 4.55, 0.85), (0, 3.85, -0.1), 44), (t0 + 0.5, (0.7, 4.4, 0.95), (0, 3.75, -0.1), 46),
                   (t0 + 4.0, (0.8, 4.2, 1.05), (0, 3.6, -0.1), 48)], near=0.01, aperture=0.3)
    img = ciz(S, cam, u)
    guc_cubugu(img, 1720, 300, 420, 0.85 * (1 - 0.88 * sm(k * 1.3)), win(u, S4["acil"] + 0.8, S4["yavas"] + 0.3))
    label(img, "SCRAM", 560, 150, win(u, S4["kurul"] + 0.3, S4["yavas"] + 0.3), 90, (255, 120, 100), F_XB)
    label(img, "çubuklar hızla girer", 560, 250, win(u, S4["kurul"] + 1.5, S4["yavas"] + 0.3), 44, WHITE, F_B, 900)
    label(img, "otomatik ya da operatör eliyle", 560, 320, win(u, S4["oto"] + 0.3, S4["yavas"] + 0.3), 40, CYAN, F_SB, 900)
    return img


def s4_bor(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.6, 0), 0.8)
    S.shadow_bias = 0.0006
    bor = fade(u, S4["el2"] + 0.5, S4["el2"] + 3.0)
    su_alti_demetler(S, u, rcca=0.12, bor=bor)
    cam = path(v, [(0, (-0.55, 4.25, 0.7), (0, 3.8, 0), 42), (30, (-0.45, 4.1, 0.85), (0, 3.75, 0), 40)], near=0.01, aperture=0.4)
    img = ciz(S, cam, u)
    cardl(img, ["Yavaş ayar: suda bor"], 960, 150, win(u, S4["yavas"] + 0.4, S4["ayni"] + 0.2), 52)
    label(img, "bor eklenir ya da çıkarılır", 960, 245, win(u, S4["el2"] + 0.6, S4["ayni"] + 0.2), 40, CYAN, F_SB)
    cardl(img, ["≈ 75 galon/dk sürekli temizlik"], 960, 150, fade(u, S4["ayni"] + 0.4, S4["ayni"] + 1.0), 50, amber=True)
    label(img, "filtreler ve mineral gidericiler", 960, 245, fade(u, S4["ayni"] + 1.5, S4["ayni"] + 2.1), 40, WHITE, F_SB)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_polis), (S4["nrc"] - 0.3, s4_kume), (S4["bas"] - 0.3, s4_ustic), (S4["acil"] - 0.3, s4_scram),
                     (S4["yavas"] - 0.3, s4_bor)], xf=1.0)


# ================================================================= SAHNE 5 · Su damlasinin yolculugu ve pompa
D5 = DURS[4]
S5 = dict(nrc=at(4, "Nükleer Düzenleme Kurulu'nun el"), su=at(4, "Su, kaba"), fici=at(4, "Fıçı, suyu"), dip=at(4, "Kabın dibine"),
          demet=at(4, "Demetlerin içinden"), artik=at(4, "Artık daha"), kim=at(4, "Bu suyu kim"), rcp=at(4, "Reaktör soğutma pompası."),
          el=at(4, "El kitabına göre pompa"), ama=at(4, "Ama reaktör güçte"), kapali=at(4, "Reaktör kapalıyken"),
          motor=at(4, "Pompanın motoru"), guc=at(4, "Gücü altı"), bu=at(4, "Bu güç"), litre=at(4, "Bu da dakikada"),
          cikis=at(4, "Pompa çıkışında"), conta=at(4, "Motor ile"), suyun=at(4, "Suyun mil"), dongu=at(4, "El kitabı bir pompayı"),
          gucune=at(4, "Gücüne göre"), asil=at(4, "El kitabına göre bu birincil"), ikinci=at(4, "İkinci görevi"))

A_GIR = B.DONGU_A[2]                 # giris nozulu (sol arka; boru kabin solunda gorunur)
A_CIK = B.DONGU_A[3]                 # gorunen cikis nozulu


def damla_yolu(phi, rc, a_cik):
    """kaba giris -> fici ile duvar arasinda asagi -> dipte don -> cekirdekten yukari -> cikis nozulu."""
    # phi: kesit kenarindaki halka acikligi (sol pi+0,05 / sag 2pi-0,05) -> inis kesitte gorunur; rc: cekirdek kesit
    # yuzunun onunde (z=0,2) yukari cikisin x konumu. Ara aci: giris nozulundan halka boyunca kenara.
    ra = 2.09
    am = (A_GIR + phi) / 2
    P = lambda r, y, a: np.array([r * math.cos(a), y, r * math.sin(a)])
    out = [P(4.2, 7.6, A_GIR), P(ra, 7.6, A_GIR), P(ra, 7.3, am), P(ra, 6.8, phi), P(ra, 0.6, phi), P(1.6, -0.9, phi),
           np.array([rc, -1.3, 0.32]), np.array([rc, 0.6, 0.32]), np.array([rc, B.CORE_Y, 0.32]), np.array([rc, B.CORE_Y + 3.8, 0.32]),
           np.array([rc, 6.6, 0.32]), np.array([rc * 0.5 + 0.6, 7.2, 0.15]), np.array([1.5, 7.6, -0.6]), P(2.6, 7.6, a_cik), P(4.2, 7.6, a_cik)]
    return B.yumusak_yol(out, 0.5)


_DAMLA = None


def damlalar():
    global _DAMLA
    if _DAMLA is None:
        rng = np.random.default_rng(5)
        out = []
        for i in range(70):
            phi = math.pi + rng.uniform(0.03, 0.08) if i % 2 == 0 else 2 * math.pi - rng.uniform(0.03, 0.08)
            rc = rng.uniform(-1.7, 1.7)
            P = damla_yolu(phi, rc, A_CIK)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            out.append((P, d / d[-1], rng.uniform(0, 1)))
        _DAMLA = out
    return _DAMLA


def damla_ciz(S, u, reveal, a=1.0):
    for (P, s, off) in damlalar():
        for j in range(3):
            q = (u * 0.035 + off + j / 3) % 1.0
            if q > reveal:
                continue
            i = max(0, min(int(np.searchsorted(s, q)) - 1, len(P) - 2))
            f = (q - s[i]) / max(s[i + 1] - s[i], 1e-6)
            p = P[i] * (1 - f) + P[i + 1] * f
            h = clamp01((p[1] - B.CORE_Y) / 3.8) if q > 0.45 else 0.0
            if q > 0.75:
                h = 1.0
            c = renk_su(h)
            S.particle(tuple(p), 0.085, (c[0] * 0.8, c[1] * 0.8, c[2] * 0.8, 0.9 * a), add=True)


def s5_kap(v, u):
    S = kap_kesit_sahne(u, glow=0.05)
    reveal = 0.08 + 0.3 * fade(u, S5["su"], S5["fici"] + 2.0) + 0.25 * fade(u, S5["dip"], S5["demet"] + 1.0) + \
        0.37 * fade(u, S5["artik"], S5["artik"] + 3.0)
    damla_ciz(S, u, reveal, fade(u, S5["su"] - 0.5, S5["su"] + 0.5))
    # gorunen giris ve cikis borulari (kaba yaklasan sade kesit borular)
    for a, col in ((A_GIR, YAL_SOGUK), (A_CIK, YAL_SICAK)):
        p0, p1 = np.array([math.cos(a) * 3.0, 7.6, math.sin(a) * 3.0]), np.array([math.cos(a) * 6.5, 7.6, math.sin(a) * 6.5])
        S.add(CYL, align(p0, p1, 0.42), col)
    cam = path(u, [(0, (2.0, 8.5, 16.5), (0, 4.6, -0.4), 44), (S5["su"] + 1.5, (1.0, 9.0, 13.0), (-1.2, 6.5, -1.0), 42),
                   (S5["dip"], (5.5, 3.0, 10.0), (0, 1.0, -0.5), 42), (S5["demet"] + 2, (6.0, 6.0, 11.0), (0, 4.0, -0.5), 42),
                   (S5["kim"], (7.0, 8.5, 12.0), (0, 6.0, -0.5), 44)], aperture=0.1)
    img = ciz(S, cam, u)
    a = math.cos(A_GIR), math.sin(A_GIR)
    x, y = proj(cam, (a[0] * 5.0, 8.1, a[1] * 5.0))
    etiket(img, "Giriş ağzı → fıçıya çarpar", x, y - 60, win(u, S5["su"] + 0.4, S5["fici"] + 0.4), 38, CYAN)
    cardl(img, ["Duvar ile fıçı arasından aşağı"], 960, 150, win(u, S5["fici"] + 0.4, S5["dip"] + 0.2), 50)
    cardl(img, ["Dipte yön değiştirir → çekirdekten yukarı"], 960, 150, win(u, S5["dip"] + 0.4, S5["demet"] + 0.2), 48)
    cardl(img, ["Isıyı alır"], 960, 150, win(u, S5["demet"] + 0.4, S5["artik"] + 0.2), 54, amber=True)
    b = math.cos(A_CIK), math.sin(A_CIK)
    x, y = proj(cam, (b[0] * 5.0, 8.1, b[1] * 5.0))
    etiket(img, "Çıkış ağzı → buhar üreteci", x, y - 60, win(u, S5["artik"] + 0.8, S5["kim"] + 0.2), 38, AMBER)
    return img


YAL_SOGUK = B.YALITIM
YAL_SICAK = B.YALITIM


def pompa_sahne(u, conta_hl=0.0, akis=1.0):
    S = Sahne()
    ortam_ic(S, r=6.0, c=(0, 2.0, 0))
    S.exposure = 1.05
    B.pompa(S, np.eye(4), t=u, hiz=1.0, kesit=1.0, conta_hl=conta_hl)
    zemin(S, -2.0)
    for b in (0.5, 2.6, 4.7):
        S.add(CYL_LO, TRS((math.cos(b) * 0.95, -1.35, math.sin(b) * 0.95), s=(0.12, 1.3, 0.12)), B.CELIK)
    # emis ve basma borulari
    S.add(CYL, align((0, -1.6, 0), (0, -1.95, 0), 0.5), B.YALITIM)
    S.add(CYL, align((1.8, 0, 0), (5.5, 0, 0), 0.46), B.YALITIM)
    santral.human(S, TRS((-2.2, -2.0, 1.4), ry(0.7)))
    if akis > 0:
        rng = np.random.default_rng(3)
        for i in range(140):
            q = (rng.uniform() + u * 0.6) % 1.0
            a0 = rng.uniform(math.pi, 2 * math.pi)
            if q < 0.35:                         # emisten yukari (merkez)
                p = (rng.uniform(-0.25, 0.25), -1.5 + q / 0.35 * 1.3, -0.2)
                h = 0.0
            else:                                # cark ile disa savrulup salyangozda doner
                k = (q - 0.35) / 0.65
                ang = a0 + k * 3.0 + u * 2.0
                r = 0.4 + 0.65 * k
                p = (math.cos(ang) * r, 0.0 + rng.uniform(-0.25, 0.25), min(-0.05, math.sin(ang) * r))
                h = 0.1
            c = renk_su(h)
            S.particle(p, 0.04, (c[0], c[1], c[2], 0.85 * akis), add=True)
    S.light((2.5, 3.0, 4.0), 8.0, (0.85, 0.92, 1.0), 1.1)
    S.light((0, 0.3, 1.8), 2.5, (0.6, 0.8, 1.0), 0.9)
    return S


def s5_pompa(v, u):
    hl = win(u, S5["conta"] + 0.3, S5["dongu"] + 0.2, 1.0)
    S = pompa_sahne(u, conta_hl=hl)
    cam = path(u, [(S5["kim"], (6.5, 3.0, 11.0), (0, 2.0, 0), 42), (S5["motor"], (5.5, 4.5, 10.0), (0, 3.2, 0), 42),
                   (S5["cikis"], (3.5, 0.6, 6.5), (0.3, 0.0, 0), 40), (S5["conta"] + 0.5, (2.6, 1.8, 5.5), (0, 1.4, 0), 38),
                   (S5["dongu"], (3.0, 2.2, 6.0), (0, 1.5, 0), 40)], aperture=0.12)
    img = ciz(S, cam, u)
    cardl(img, ["4 · Reaktör soğutma pompası"], 960, 150, win(u, S5["rcp"] - 0.2, S5["ama"] + 0.2), 54, amber=True)
    cardl(img, ["Güçte doğal dolaşım yetmez"], 960, 150, win(u, S5["ama"] + 0.4, S5["kapali"] + 0.2), 50)
    cardl(img, ["Kapalıyken doğal dolaşım yeter"], 960, 150, win(u, S5["kapali"] + 0.3, S5["motor"] + 0.2), 50)
    etiket(img, "Motor: 6.000-10.000 beygir", 1480, 420, win(u, S5["guc"] + 0.3, S5["cikis"] + 0.2), 40, AMBER)
    cardl(img, ["Pompa başına ≈ 100.000 galon/dk"], 960, 150, win(u, S5["bu"] + 0.4, S5["litre"] + 0.2), 50)
    cardl(img, ["≈ 380.000 L/dk"], 960, 150, win(u, S5["litre"] + 0.3, S5["cikis"] + 0.2), 56, amber=True)
    gosterge(img, 1680, 800, 130, 0.35 + 0.35 * fade(u, S5["cikis"] + 0.8, S5["cikis"] + 2.5), win(u, S5["cikis"] + 0.3, S5["conta"] + 0.3), "BASINÇ")
    cardl(img, ["Basınç artışı ≈ 90 psi ≈ 6 bar"], 960, 150, win(u, S5["cikis"] + 0.4, S5["conta"] + 0.2), 50, amber=True)
    x, y = proj(cam, (0.42, 1.37, 0.3))
    etiket(img, "Conta paketi", x + 200, y, win(u, S5["conta"] + 0.4, S5["dongu"] + 0.2), 40, AMBER)
    return img


def s5_devre(v, u):
    hl = {"sg": 0.0, "pmp": 0.0, "boru": 0.0}
    w = win(u, S5["dongu"] + 0.5, S5["gucune"] + 0.2, 0.8)
    S = devre_sahne(u, hl={"sg": 0.3 * w, "pmp": 0.3 * w, "boru": 0.3 * w} if w > 0 else None, akis=1.0)
    cam = path(v, [(0, (36.0, 26.0, 22.0), (0, 8.0, 0), 42), (D5, (30.0, 30.0, 32.0), (0, 8.0, 0), 42)], far=400, aperture=0.05)
    img = ciz(S, cam, u)
    cardl(img, ["Döngü = pompa + buhar üreteci + borular"], 960, 150, win(u, S5["dongu"] + 0.4, S5["gucune"] + 0.2), 48)
    cardl(img, ["2, 3 ya da 4 döngü"], 960, 150, win(u, S5["gucune"] + 0.3, S5["asil"] + 0.2), 54, amber=True)
    kutu(img, 260, 870, 1660, 990, fade(u, S5["asil"] + 0.3, S5["asil"] + 0.9), op=0.6)
    label(img, "Birincil devre: ısıyı taşır", 960, 905, fade(u, S5["asil"] + 0.4, S5["asil"] + 1.0), 44, AMBER, F_B, 1400)
    label(img, "+ fisyon ürünlerini içinde tutar", 960, 960, fade(u, S5["ikinci"] + 0.3, S5["ikinci"] + 0.9), 40, WHITE, F_SB, 1400)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_kap), (S5["kim"] - 0.3, s5_pompa), (S5["dongu"] - 0.3, s5_devre)], xf=1.0)


# ================================================================= SAHNE 6 · Buhar ureteci ve basinclandirici
D6 = DURS[5]
S6 = dict(el=at(5, "El kitabına göre burada"), besleme=at(5, "Besleme suyu"), yeter=at(5, "Yeterince ısınınca"), iki=at(5, "İki su"),
          el2=at(5, "El kitabına göre bu yüzden"), buhar=at(5, "Buhar, türbine"), once=at(5, "Önce döndürülerek"),
          el3=at(5, "El kitabına göre bu o kadar"), amac=at(5, "Amaç, türbin"), tup=at(5, "Tüplerde soğuyan"), son=at(5, "Son oyuncu"),
          icinde=at(5, "İçinde su ve"), reak=at(5, "Reaktör suyu ısınırsa"), ustteki=at(5, "Üstteki buhar"),
          bunu=at(5, "Bunu dengelemek"), buhar2=at(5, "Buhar yoğuşur"), yine=at(5, "Basınç yine"), o=at(5, "O da yetmezse"),
          tank=at(5, "Tahliye tankının"), dus=at(5, "Basınç düşerse"), sinir=at(5, "Basınç belirli"), akl=at(5, "Bu vanaları"))


def sg_sahne(u, kaynama=1.0, ayirici=1.0, ust=True):
    S = Sahne()
    ortam_ic(S, r=13.0, c=(0, 9, 0))
    S.exposure = 1.05
    B.buhar_ureteci_kesit(S, np.eye(4), t=u, akis=1.0, kaynama=kaynama, ayirici_don=ayirici, sicak=1.0, ust=ust)
    zemin(S, -6.0)
    S.light((0, 5.0, 4.0), 9.0, (0.85, 0.92, 1.0), 1.1)
    S.light((0, 15.0, 4.0), 9.0, (0.85, 0.92, 1.0), 1.0)
    return S


def s6_sg(v, u):
    S = sg_sahne(u)
    cam = path(u, [(0, (5.5, 12.0, 19.0), (0, 8.5, -0.5), 44), (S6["el"] + 1.0, (3.5, 6.0, 9.5), (0, 5.0, -0.6), 42),
                   (S6["yeter"], (3.0, 7.5, 8.5), (0, 6.0, -0.6), 42)], aperture=0.1)
    img = ciz(S, cam, u)
    cardl(img, ["5 · Buhar üreteci"], 960, 150, win(u, 0.3, S6["el"] + 0.2), 56, amber=True)
    x, y = proj(cam, (-0.8, 4.0, -0.04))
    etiket(img, "Birincil su: tüplerin içinde", x - 120, y, win(u, S6["el"] + 0.5, S6["iki"] + 0.2), 40, AMBER)
    x, y = proj(cam, (1.2, 6.5, -0.6))
    etiket(img, "İkincil su: dışında → kaynar", x + 140, y - 80, win(u, S6["besleme"] + 0.4, S6["iki"] + 0.2), 40, CYAN)
    return img


def s6_tup(v, u):
    """tek tupun yakin kesiti: icte turuncu birincil, dista mavi ikincil; aralarinda tup duvari."""
    S = Sahne()
    ortam_ic(S, r=0.3, c=(0, 0, 0))
    S.bg = (0.02, 0.03, 0.04)
    S.ssao_r = 0.02
    S.add(("tup_kesit", lambda: yakit.m_arc_tube(0.011, 0.0095, 0, math.pi, 48)), TRS((0, 0, 0), ry(math.pi), (1, 0.12, 1)),
          B.TUP_M)
    rng = np.random.default_rng(8)
    for i in range(70):
        y = -0.06 + ((rng.uniform(0, 0.12) + u * 0.03) % 0.12)
        a = rng.uniform(math.pi, 2 * math.pi)
        r = rng.uniform(0, 0.008)
        S.particle((math.cos(a) * r, y, math.sin(a) * r * 0.5), 0.0012, (1.0, 0.5, 0.15, 0.9), add=True)
    for i in range(120):
        y = -0.06 + ((rng.uniform(0, 0.12) + u * 0.02 * rng.uniform(0.6, 1.4)) % 0.12)
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.013, 0.03)
        p = (math.cos(a) * r, y, math.sin(a) * r)
        if p[2] > 0.012:
            continue
        S.particle(p, 0.0009 + 0.0006 * rng.uniform(), (0.75, 0.88, 1.0, 0.65), kind=2)
    S.light((0.02, 0.02, 0.05), 0.12, (0.85, 0.92, 1.0), 1.2)
    cam = path(v, [(0, (0.012, 0.008, 0.06), (0, 0.0, -0.004), 40), (12, (0.018, 0.012, 0.055), (0, 0.004, -0.004), 40)],
               near=0.001, far=5, aperture=0.2)
    img = ciz(S, cam, u)
    cardl(img, ["Karışmazlar"], 960, 150, win(u, S6["iki"] + 0.4, S6["el2"] + 0.2), 56, amber=True)
    label(img, "birincil (içeride)", 760, 880, fade(v, 0.8, 1.4), 40, (255, 150, 70), F_B)
    label(img, "ikincil (dışarıda)", 1460, 880, fade(v, 1.2, 1.8), 40, (140, 190, 255), F_B)
    cardl(img, ["İkincil suda radyoaktif madde: yok ya da çok az"], 960, 150, fade(u, S6["el2"] + 0.4, S6["el2"] + 1.0), 44)
    return img


def s6_ayirici(v, u):
    S = sg_sahne(u)
    cam = path(u, [(S6["buhar"], (4.5, 15.5, 9.0), (0, 15.5, -0.8), 44), (S6["el3"], (3.8, 17.0, 8.0), (0, 16.0, -0.8), 42),
                   (S6["tup"], (5.0, 11.0, 10.5), (0, 8.0, -0.6), 44)], aperture=0.1)
    img = ciz(S, cam, u)
    cardl(img, ["Buhar kurutulur: döndürme + ani yön değişimi"], 960, 150, win(u, S6["buhar"] + 0.5, S6["el3"] + 0.2), 44)
    cardl(img, ["100 kg buhar → < 0,25 kg su"], 960, 150, win(u, S6["el3"] + 0.4, S6["tup"] + 0.2), 54, amber=True)
    cardl(img, ["Soğuyan su → pompaya döner"], 960, 150, fade(u, S6["tup"] + 0.4, S6["tup"] + 1.0), 50)
    return img


def pzr_durum(u):
    """seviye, puskurtme, isitici, sikisma ve basinc (0..1) hikaye akisina gore."""
    yuksel = fade(u, S6["reak"] + 0.5, S6["reak"] + 4.0)
    pusk = win(u, S6["bunu"] + 0.6, S6["yine"] - 0.3, 0.8)
    yogus = fade(u, S6["buhar2"], S6["buhar2"] + 4.0)
    isit = win(u, S6["dus"] + 0.6, S6["akl"] + 2.0, 0.8)
    seviye = 0.55 + 0.15 * yuksel - 0.06 * yogus
    bas = 0.5 + 0.3 * yuksel - 0.28 * yogus - 0.25 * fade(u, S6["dus"], S6["dus"] + 1.5) + 0.18 * fade(u, S6["dus"] + 2.0, S6["dus"] + 6.0)
    return seviye, pusk, isit, yuksel * (1 - yogus), bas


def pzr_sahne(u):
    S = Sahne()
    ortam_ic(S, r=9.0, c=(0, 5.5, 0))
    S.exposure = 1.05
    sev, pusk, isit, sik, bas = pzr_durum(u)
    B.basinclandirici_kesit(S, np.eye(4), t=u, seviye=sev, puskurtme=pusk, isitici=isit, kaynama=0.0, sikisma=sik)
    S.add(("pzr_etek2", lambda: m_lathe([(1.0, -3.0), (1.0, -0.6)], 48)), np.eye(4), B.CELIK)
    zemin(S, -3.0)
    santral.human(S, TRS((2.4, -3.0, 1.6), ry(-0.4)))
    S.light((0, 4.0, 4.0), 9.0, (0.85, 0.92, 1.0), 1.0)
    S.light((0, 10.0, 4.0), 7.0, (0.85, 0.92, 1.0), 0.8)
    return S, bas


def s6_pzr(v, u):
    S, bas = pzr_sahne(u)
    cam = path(u, [(S6["son"], (8.0, 6.0, 19.0), (0, 5.0, -0.3), 42), (S6["reak"], (7.0, 6.0, 17.0), (0, 5.2, -0.3), 42),
                   (S6["bunu"], (5.0, 10.0, 13.5), (0, 8.6, -0.3), 42), (S6["yine"], (6.5, 8.0, 16.5), (0, 6.5, -0.3), 42)], aperture=0.08)
    img = ciz(S, cam, u)
    cardl(img, ["6 · Basınçlandırıcı: su + buhar dengede"], 960, 150, win(u, S6["son"] + 0.5, S6["reak"] + 0.2), 48, amber=True)
    gosterge(img, 1680, 800, 130, bas, fade(u, S6["icinde"] + 0.5, S6["icinde"] + 1.2), "BASINÇ")
    cardl(img, ["Isınır → genleşir → basınç artar"], 960, 150, win(u, S6["reak"] + 0.4, S6["bunu"] + 0.2), 48)
    cardl(img, ["Püskürtme → buhar yoğuşur → basınç düşer"], 960, 150, win(u, S6["bunu"] + 0.4, S6["buhar2"] + 2.4), 46)
    cardl(img, ["Buhar ≈ 6 kat yer kaplar"], 960, 150, win(u, S6["buhar2"] + 2.6, S6["yine"] + 0.2), 52, amber=True)
    x, y = proj(cam, (1.2, 2.5, -0.4))
    etiket(img, "su", x + 110, y, fade(u, S6["icinde"] + 0.4, S6["icinde"] + 1.0) * (1 - fade(u, S6["bunu"], S6["bunu"] + 0.5)), 38, CYAN)
    x, y = proj(cam, (1.2, 9.0, -0.4))
    etiket(img, "buhar", x + 140, y, fade(u, S6["icinde"] + 0.8, S6["icinde"] + 1.4) * (1 - fade(u, S6["bunu"], S6["bunu"] + 0.5)), 38, WHITE)
    return img


def s6_vana(v, u):
    S = devre_sahne(u, crdm=False)
    acik = fade(u, S6["yine"] + 0.8, S6["yine"] + 1.6)
    if acik > 0:
        P = B.yumusak_yol(B.tahliye_yolu(), 0.5)
        for j in range(40):
            s = (u * 0.25 + j / 40) % 1.0
            p = B.yol_noktasi(P, s)
            S.particle(tuple(p + np.array([0, 0.16, 0])), 0.1, (0.95, 0.96, 1.0, 0.55 * acik), kind=1)
    top = np.array(B.PZR_P) + np.array([0, 12.3, 0])
    if fade(u, S6["o"] + 0.6, S6["o"] + 1.2) > 0:
        for j in range(2):
            p = top + np.array([0.4 * (j * 2 - 1), 1.9, 0.0])
            S.particle(tuple(p + np.array([0, 0.3 * math.sin(u * 6 + j), 0])), 0.12, (1.0, 0.6, 0.25, 0.8), add=True)
    tp = B.TANK_P
    cam = path(u, [(S6["yine"], (5.0, 24.5, 16.5), (-1.5, 18.0, 10.0), 46), (S6["o"] + 1, (4.5, 21.0, 17.0), (-2.5, 14.0, 11.0), 48),
                   (S6["tank"] + 2, (4.0, 12.0, 16.8), (tp[0] * 0.6, 6.0, tp[2] * 0.85), 50)], far=300, aperture=0.08)
    img = ciz(S, cam, u)
    cardl(img, ["Tahliye vanası → tahliye tankı"], 960, 150, win(u, S6["yine"] + 0.5, S6["o"] + 0.2), 50, amber=True)
    cardl(img, ["Emniyet vanaları"], 960, 150, win(u, S6["o"] + 0.4, S6["tank"] + 0.2), 54)
    cardl(img, ["Tankta su: buharı yoğuşturur"], 960, 150, fade(u, S6["tank"] + 0.4, S6["tank"] + 1.0), 50)
    x, y = proj(cam, tuple(tp + np.array([0, 1.6, 0])))
    etiket(img, "tahliye tankı", x, y - 40, fade(u, S6["tank"] + 0.6, S6["tank"] + 1.2), 38, CYAN)
    return img


def s6_isitici(v, u):
    S, bas = pzr_sahne(u)
    cam = path(u, [(S6["dus"], (5.0, 2.5, 12.0), (0, 1.8, -0.3), 42), (S6["akl"], (6.5, 4.5, 15.5), (0, 3.8, -0.3), 42),
                   (S6["akl"] + 12, (8.0, 6.0, 19.0), (0, 5.0, -0.3), 42)], aperture=0.1)
    img = ciz(S, cam, u)
    gosterge(img, 1680, 800, 130, bas, win(u, S6["dus"] + 0.3, S6["akl"] + 0.3), "BASINÇ")
    cardl(img, ["Isıtıcılar → daha çok buhar"], 960, 150, win(u, S6["dus"] + 0.6, S6["sinir"] + 0.2), 52, amber=True)
    cardl(img, ["Sınırın altında: reaktör durdurulur"], 960, 150, win(u, S6["sinir"] + 0.4, S6["akl"] + 0.2), 48)
    cardl(img, ["Sezon 2: açık kalan bir vana"], 960, 150, fade(u, S6["akl"] + 1.2, S6["akl"] + 1.8), 50, amber=True)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_sg), (S6["iki"] - 0.3, s6_tup), (S6["buhar"] - 0.3, s6_ayirici), (S6["son"] - 0.3, s6_pzr),
                     (S6["yine"] - 0.3, s6_vana), (S6["dus"] - 0.3, s6_isitici)], xf=1.0)


# ================================================================= SAHNE 7 · Ozet
D7 = DURS[6]
S7 = dict(top=at(6, "Toparlayalım."), yakit=at(6, "Yakıt: fisyonun"), su=at(6, "Su: hem"), kontrol=at(6, "Kontrol çubukları: trafik"),
          pompa=at(6, "Pompalar: suyu"), sg=at(6, "Buhar üreteci: ısıyı"), bas=at(6, "Basınçlandırıcı: basıncı"),
          alti=at(6, "Altı oyuncu"), buhar=at(6, "Buhar üretecinden"), kurul=at(6, "Kurula göre buhar"), peki=at(6, "Peki bu ısı"),
          sonraki=at(6, "Bir sonraki"), sence=at(6, "Sence bu"))
ITEMS = ["1 · Yakıt: fisyonun yeri · 193 demet", "2 · Su: yavaşlatır + ısıyı taşır", "3 · Kontrol çubukları: nötron yutar",
         "4 · Pompalar: suyu döndürür", "5 · Buhar üreteci: ısıyı aktarır, karıştırmaz", "6 · Basınçlandırıcı: basıncı ayarlar"]


def s7_ozet(v, u):
    ts = [S7["yakit"], S7["su"], S7["kontrol"], S7["pompa"], S7["sg"], S7["bas"], S7["alti"]]
    hl = {"pmp": 0.35 * win(u, ts[3] - 0.2, ts[4] + 0.2), "sg": 0.35 * win(u, ts[4] - 0.2, ts[5] + 0.2),
          "pzr": 0.35 * win(u, ts[5] - 0.2, ts[6] + 0.2), "boru": 0.0}
    S = devre_sahne(u, hl=hl, akis=1.0, kap_cut=0.0)
    g = 0.5 * win(u, ts[0] - 0.2, ts[3] + 0.2)
    if g > 0:
        S.light((0, 11.5, 0), 6.0, (1.0, 0.7, 0.35), 2.0 * g)
    cam = path(v, [(0, (28.0, 34.0, 30.0), (-4.0, 8.0, 0), 42), (D7, (18.0, 30.0, 40.0), (-4.0, 8.0, 0), 42)], far=400, aperture=0.05)
    img = ciz(S, cam, u)
    img = dim(img, fade(u, ts[0] - 1.0, ts[0]) * 0.45)
    kutu(img, 1000, 230, 1860, 900, fade(u, ts[0] - 0.6, ts[0]), op=0.6)
    for i, it in enumerate(ITEMS):
        a = fade(u, ts[i] - 0.2, ts[i] + 0.5)
        h = win(u, ts[i] - 0.2, ts[i + 1] + 0.2)
        label(img, it, 1430, 300 + i * 105, a * (0.55 + 0.45 * h), 36, AMBER if h > 0.5 else WHITE, F_B, 820)
    return img


def s7_santral(v, u):
    keys = [(S7["buhar"] - 0.5, (-200, 24, 170), (0, 30, -20), 40), (S7["sence"] + 2, (-160, 30, 140), (0, 34, -10), 40)]
    cam = path(u, keys, far=8000, aperture=0.12)
    S = santral_gece(u, cam, steam=0.045)
    img = ciz(S, cam, u)
    cardl(img, ["Buhar → türbin → jeneratör"], 960, 150, win(u, S7["kurul"] + 0.4, S7["sonraki"] + 0.2), 54, amber=True)
    label(img, "Kullanılmayan buhar → yoğuşturucuda suya döner", 960, 245, win(u, S7["kurul"] + 3.0, S7["sonraki"] + 0.2), 38, WHITE, F_SB, 1500)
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
    label(img, "BÖLÜM 6: ISIDAN ELEKTRİĞE", X, 285, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Isı elektriğe nasıl dönüşür?", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cv2.line(img, (int((X - 300) * OL), int(490 * OL)), (int((X + 300) * OL), int(490 * OL)), tuple(int(c * 0.5 * a) for c in CYAN), max(2, int(2 * OL)), cv2.LINE_AA)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Enerji Bakanlığı (DOE)", "ABD Nükleer Düzenleme Kurulu (NRC)")):
        label(img, r, X, 620 + i * 56, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 34, WHITE, F_M, 900)
    label(img, "Soru: En zor işi hangi oyuncu yapıyor?", X, 770, a * fade(q, 1.4, 2.0), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 860 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_ozet), (S7["buhar"] - 0.3, s7_santral)], xf=1.0)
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
    m = importlib.import_module("bolum05")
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
