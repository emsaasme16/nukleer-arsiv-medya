#!/usr/bin/env python3
"""Bolum 6: Isidan elektrige  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim (Windows, yerel GPU):
  $env:KALITE='2'; $env:KALITE_CIKIS='1440'; $env:WORK='C:\\NukleerArsiv\\uzun-bolum\\bolum-06'
  python bolum06.py still 10 70 200          # kareler -> $WORK/kareler
  python bolum06.py render_aralik K0 K1 cikis.mp4
  python bolum06.py zaman                    # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py): $CUES, yoksa $WORK/cues.json, yoksa bolum-06/cizim/cues.json.
Senaryo: bolum-06/senaryo.md · modeller: modeller/turbin.py (turbin salonu, jenerator, yogusturucu, besleme, kuleler),
modeller/mutfak.py (caydanlik ve firildak), modeller/birincil.py (kap ic donanimi, buhar ureteci, pompa, basinclandirici,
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
WORK = os.environ.get("WORK", os.path.join(os.environ.get("TEMP", "/tmp"), "b6"))
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-06", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 6"
SENARYO = os.path.join(ROOT, "bolum-06", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-06", "cizim", "kelimeler.json")) if os.path.exists(c)]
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




# ================================================================= Bolum 6 ortak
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


def mutfak_sahne(u, donus=1.0, buhar=1.0):
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.05, 0.04, 0.035)
    S.sun_dir = norm((-0.6, 0.55, 0.6))
    S.sun_col = (1.1, 0.85, 0.6)
    S.amb, S.env = 0.7, 0.5
    S.exposure = 1.05
    S.shadow_box = ((0, 1.0, 0), 1.6)
    S.bloom, S.bloom_th = 0.35, 1.6
    MK.mutfak(S)
    MK.ocak(S, TRS((0, 0.9, 0)))
    MK.caydanlik(S, TRS((0, 0.925, 0)))
    MK.buhar(S, TRS((0, 0.925, 0)), u, guc=buhar)
    ax = norm(np.array([-0.55, -0.85, 0.0]) * 0.6 + np.array([0, 0, 1.0]))
    MK.firildak(S, TRS((0.34, 1.33, 0.0), look_R(ax)), aci=donus)
    S.light((0.6, 1.9, 0.9), 3.0, (1.0, 0.85, 0.65), 1.2)
    return S


def firildak_aci(u, t0):
    """t0'dan sonra hizlanan donus acisi."""
    q = max(0.0, u - t0)
    return 0.15 * math.sin(u * 0.7) + (q * q * 1.2 if q < 2.5 else 7.5 + (q - 2.5) * 6.0)


def liste(img, items, x, y0, dy, ts, u, size=40, w=760, kutu_a=None, y_kutu=None):
    a0 = fade(u, ts[0] - 0.6, ts[0])
    if kutu_a is not None:
        a0 = kutu_a
    kutu(img, x - w / 2 - 30, y0 - 60, x + w / 2 + 30, y0 + dy * (len(items) - 1) + 50, a0, op=0.62)
    for i, it in enumerate(items):
        a = fade(u, ts[i] - 0.2, ts[i] + 0.5)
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


# ================================================================= SAHNE 1 · Caydanlik ve firildak
D1 = DURS[0]
S1 = dict(firil=at(0, "Fırıldak dönmeye"), iste=at(0, "İşte bu bölümün"), kaynayan=at(0, "Kaynayan su buhar"),
          nrc=at(0, "Nükleer Düzenleme Kurulu'nun öğretmen"), gunes=at(0, "Güneş, rüzgâr"), bu=at(0, "Bu buhar, pervaneye"),
          turbin=at(0, "Türbin de bir"), kurul=at(0, "Kurulun el kitabı"), amac=at(0, "Bir nükleer santralin amacı"),
          gecen=at(0, "Geçen bölümde"), orada=at(0, "Orada ikinci"), birincil=at(0, "Birincil devrenin suyu ise"),
          tencere=at(0, "Kurulun kılavuzu bunu"), simdi=at(0, "Şimdi o buharın"), soru=at(0, "Sorumuz şu"),
          dort=at(0, "Yolumuzda dört"), sonunda=at(0, "Sonunda da"))


def s1_mutfak(v, u):
    cam = path(u, [(0, (0.45, 1.35, 1.9), (0.12, 1.18, 0.0), 38), (S1["firil"], (0.3, 1.28, 1.3), (0.2, 1.22, 0.0), 38),
                   (S1["nrc"], (0.5, 1.42, 0.8), (0.3, 1.3, 0.0), 34)], far=40, aperture=0.04)
    S = mutfak_sahne(u, firildak_aci(u, S1["firil"]))
    img = ciz(S, cam, u)
    cardl(img, ["Kaynayan su → buhar → pervane döner"], 960, 140, win(u, S1["kaynayan"] - 0.2, S1["nrc"] + 1.0), 50, amber=True)
    return img


SAHA_K = [(-200, 24, 170), (0, 30, -20), 40]


def s1_santral(v, u):
    keys = [(S1["nrc"] - 1, (-260, 90, 260), (0, 20, -40), 40), (S1["gecen"] + 1, (-200, 24, 170), (0, 30, -20), 40)]
    cam = path(u, keys, far=9000, aperture=0.1)
    S = santral_gun(u, cam)
    img = ciz(S, cam, u)
    cardl(img, ["Buhar → türbin → jeneratör"], 960, 140, win(u, S1["bu"] - 0.2, S1["kurul"] + 0.3), 52, amber=True)
    cardl(img, ["Amaç: elektrik üretmek"], 960, 140, win(u, S1["amac"] - 0.2, S1["gecen"] + 0.6), 56, amber=True)
    return img


def s1_devre(v, u):
    S = devre_sahne(u, hl={"sg": 0.3 * win(u, S1["orada"] - 0.3, S1["birincil"]), "pzr": 0.35 * win(u, S1["birincil"], S1["simdi"]),
                           "pmp": 0.0, "boru": 0.0}, akis=1.0, kap_cut=0.0)
    cam = path(v, [(0, (30.0, 30.0, 34.0), (-2.0, 8.0, 0), 42), (S1["simdi"] - S1["gecen"] + 1, (22.0, 26.0, 40.0), (-4.0, 9.0, 0), 42)],
               far=400, aperture=0.05)
    img = ciz(S, cam, u)
    etiket(img, "Birincil su: çekirdek → buhar üreteci", 960, 140, win(u, S1["gecen"] + 1.0, S1["orada"]), 42)
    etiket(img, "İkincil su: buhar üretecinde kaynar", 960, 140, win(u, S1["orada"], S1["birincil"]), 42)
    etiket(img, "Birincil su kaynamaz: yüksek basınç (düdüklü tencere gibi)", 960, 140, win(u, S1["birincil"], S1["simdi"] + 0.5), 42,
           maxw=1500)
    return img


def s1_dort(v, u):
    cam = path(u, [(S1["simdi"] - 1, (-58, 26, 64), (-8, -2, 0), 46), (D1 + 1, (-30, 18, 52), (6, -4, 0), 46)], far=600, aperture=0.04)
    S = salon_sahne(u, buhar=fade(u, S1["simdi"], S1["simdi"] + 2), kesit=1.0)
    img = ciz(S, cam, u)
    cardl(img, ["Isı elektriğe nasıl dönüşür?"], 960, 140, win(u, S1["soru"] - 0.2, S1["dort"] + 0.4), 58, amber=True)
    ts = [S1["dort"] + 1.0 + 0.6 * i for i in range(4)] + [D1 + 5]
    liste(img, ["Türbin", "Jeneratör", "Yoğuşturucu", "Soğutma kulesi"], 1560, 300, 72, ts, u, 44, 600, kutu_a=fade(u, S1["dort"], S1["dort"] + 0.6) * (1 - fade(u, S1["sonunda"] + 2.0, S1["sonunda"] + 2.6)))
    cardl(img, ["Ne kadar enerji kaybolur?"], 960, 140, fade(u, S1["sonunda"] + 2.2, S1["sonunda"] + 2.8), 52, amber=True)
    return img


def scene1(t, u):
    return shots(u, [(-2, s1_mutfak), (S1["nrc"] - 0.3, s1_santral), (S1["gecen"] - 0.3, s1_devre), (S1["simdi"] - 0.3, s1_dort)], xf=1.0)


# ================================================================= SAHNE 2 · Buhar hatti ve turbin
D2 = DURS[1]
S2 = dict(ana=at(1, "Nükleer Düzenleme Kurulu'nun el kitabına göre ana"), gecen=at(1, "Geçen bölümde"), once=at(1, "Buhar önce yüksek"),
          firil=at(1, "Fırıldağı hatırla"), el=at(1, "El kitabına göre buharın"), yuksek=at(1, "Yüksek basınç türbininden"),
          burada=at(1, "El kitabına göre burada"), buradan=at(1, "Buradan çıkan"), turbin=at(1, "Türbin, elektrik"),
          bir=at(1, "Bir not daha"), kaynar=at(1, "Kaynar su reaktöründe"), yani=at(1, "Yani iki"), peki=at(1, "Peki dönen"))


def s2_hat(v, u):
    cam = path(u, [(0, (-66, 8, 12), (-40, 3, -1), 44), (S2["once"], (-50, 7, 10), (-32, 2, 0), 44)], far=600, aperture=0.05)
    S = salon_sahne(u, sh=((-40, 0, 0), 30), buhar=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "Ana buhar hattı", 960, 140, win(u, 0.8, S2["gecen"]), 46)
    etiket(img, "Kurutulmuş buhar: türbin kanatlarını korur", 960, 140, win(u, S2["gecen"], S2["once"] + 0.3), 42, maxw=1400)
    return img


def s2_hp(v, u):
    cam = path(u, [(S2["once"] - 1, (-22, 7, 11), (-29, 0, 0), 44), (S2["yuksek"] + 1, (-25, 4.5, 8), (-29.5, 0, 0), 40)], far=600,
               aperture=0.05)
    S = salon_sahne(u, sh=((-29, 0, 0), 14), buhar=0.0, kesit=1.0)
    # kanatlarin arasindan gecen buhar: ortadan iki yana
    x0, x1 = TB.HP_X
    cx = (x0 + x1) / 2
    for side in (-1, 1):
        for k in range(60):
            s = (u * 0.25 + k / 60) % 1.0
            a = k * 2.399
            r = 0.9 + 0.35 * ((k * 0.37) % 1.0)
            S.particle((cx + side * s * (x1 - x0) / 2, math.cos(a) * r, abs(math.sin(a)) * r * 0.6 + 0.2), 0.16,
                       (*BUHAR_C, 0.75 * (1 - s * 0.6)), add=True)
    img = ciz(S, cam, u)
    etiket(img, "1 · Yüksek basınç türbini", 960, 140, win(u, S2["once"] + 0.3, S2["firil"] + 0.5), 46)
    etiket(img, "Buhar kanatları iter → türbin döner", 960, 140, win(u, S2["el"] - 0.3, S2["yuksek"] + 0.3), 44)
    return img


def s2_msr(v, u):
    cam = path(u, [(S2["yuksek"] - 1, (-22, 12, 22), (-18, 1, 6), 46), (S2["buradan"] + 1, (-12, 11, 22), (-14, 1, 6), 46)], far=600,
               aperture=0.05)
    S = salon_sahne(u, sh=((-18, 0, 4), 22), buhar=1.0, kesit=1.0)
    rng = np.random.default_rng(4)
    for k in range(50):                    # ayrilan damlalar asagi suzulur
        x = rng.uniform(-28, -8)
        ph = (k / 50 + u * 0.4) % 1.0
        S.particle((x, 0.0 - ph * 1.6, 7.5 + rng.uniform(-0.6, 0.6)), 0.1, (*SU_C, 0.8 * (1 - ph)), add=True)
    img = ciz(S, cam, u)
    etiket(img, "Nem ayırıcı / yeniden ısıtıcı", 960, 140, win(u, S2["yuksek"] + 0.5, S2["burada"] + 0.3), 46)
    etiket(img, "Önce kurutur, sonra ısıtır", 960, 140, win(u, S2["burada"] + 0.3, S2["buradan"] + 0.3), 44)
    return img


def s2_lp(v, u):
    keys = [(S2["buradan"] - 1, (4, 7, 17), (2, -1, 0), 48), (S2["turbin"], (18, 6, 16), (16, -1, 0), 48),
            (S2["bir"] + 1, (34, 5, 14), (36, 0, 0), 46)]
    cam = path(u, keys, far=600, aperture=0.05)
    S = salon_sahne(u, sh=((18, 0, 0), 30), buhar=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "Alçak basınç türbinleri", 960, 140, win(u, S2["buradan"] + 0.3, S2["turbin"] + 0.2), 46)
    etiket(img, "Türbin → jeneratör", 960, 140, win(u, S2["turbin"] + 0.2, S2["bir"] + 0.3), 48)
    return img


def s2_bwr(v, u):
    cam = path(u, [(S2["bir"] - 1, (-40, 34, 70), (2, -4, 0), 46), (D2 + 1, (-10, 30, 72), (10, -4, 0), 46)], far=600, aperture=0.04)
    S = salon_sahne(u, buhar=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    cardl(img, ["Kaynar su reaktörü:", "buhar doğrudan reaktör kabında"], 960, 170, win(u, S2["kaynar"] - 0.2, S2["yani"] + 0.2), 46, amber=True)
    cardl(img, ["İki türde de türbin aynı işi görür"], 960, 150, win(u, S2["yani"] - 0.1, S2["peki"] + 0.2), 46, amber=True)
    cardl(img, ["Dönen mil elektriği nasıl üretir?"], 960, 150, fade(u, S2["peki"], S2["peki"] + 0.6), 50, amber=True)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_hat), (S2["once"] - 0.3, s2_hp), (S2["yuksek"] - 0.3, s2_msr), (S2["buradan"] - 0.3, s2_lp),
                     (S2["bir"] - 0.3, s2_bwr)], xf=1.0)


# ================================================================= SAHNE 3 · Jenerator
D3 = DURS[2]
S3 = dict(nrc=at(2, "Nükleer Düzenleme Kurulu'nun el"), icinde=at(2, "Jeneratörün içinde"), rotor=at(2, "Rotor, sabit"),
          mikn=at(2, "Mıknatıs döndükçe"), iste=at(2, "İşte bu elektron"), fikir=at(2, "Bu fikir yalnızca"),
          el=at(2, "El kitabına göre rotoru"), baraj=at(2, "Barajda bu"), parca=at(2, "El kitabına göre nükleer santralin"),
          fark=at(2, "Fark, buhar"), uretilen=at(2, "Üretilen elektrik"), kurula=at(2, "Kurula göre Amerika'daki"),
          deyis=at(2, "Kurulun deyişiyle"))


def s3_dis(v, u):
    cam = path(u, [(0, (52, 8, 18), (40, 0, 0), 46), (S3["icinde"] + 1, (46, 4, 10), (39, 0, 0), 44)], far=600, aperture=0.05)
    S = salon_sahne(u, sh=((40, 0, 0), 16), kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "2 · Jeneratör", 960, 140, win(u, 0.6, S3["icinde"] + 0.3), 48)
    etiket(img, "Büyük ölçekte en pratik yol", 960, 225, win(u, S3["nrc"] + 1.5, S3["icinde"] + 0.3), 38)
    return img


def s3_kesit(v, u):
    cam = path(u, [(S3["icinde"] - 1, (47, 4.5, 13.5), (39, 0, 0), 44), (S3["mikn"], (44.5, 3.4, 11.0), (39, 0, 0), 44),
                   (S3["fikir"] + 1, (35.0, 3.4, 11.0), (39.5, 0, 0), 44)], far=600, aperture=0.05)
    el = fade(u, S3["mikn"], S3["mikn"] + 1.5)
    S = salon_sahne(u, sh=((39, 0, 0), 10), kesit=1.0, jen_kesit=2.0, elektron=el)
    img = ciz(S, cam, u)
    etiket(img, "Rotor: dönen mıknatıs", 960, 140, win(u, S3["icinde"] + 0.3, S3["rotor"] + 0.2), 46)
    etiket(img, "Stator: sabit tel bobin", 960, 140, win(u, S3["rotor"] + 0.2, S3["mikn"]), 46)
    etiket(img, "Elektron akışı = elektrik", 960, 140, win(u, S3["mikn"] + 0.2, S3["fikir"] + 0.3), 48)
    return img


def s3_dondur(v, u):
    cam = path(u, [(S3["fikir"] - 1, (60, 30, 60), (10, -4, 0), 46), (S3["uretilen"] + 1, (40, 36, 74), (-4, -4, 0), 46)], far=600,
               aperture=0.04)
    S = salon_sahne(u, buhar=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    cardl(img, ["Rotoru döndüren:", "rüzgâr · su · buhar · dizel"], 960, 170, win(u, S3["el"] - 0.2, S3["parca"] + 0.2), 48, amber=True)
    cardl(img, ["Nükleer buhar besleme sistemi", "= kazanın yerine"], 960, 170, win(u, S3["fark"] - 0.4, S3["uretilen"] + 0.4), 48, amber=True)
    return img


def s3_hat(v, u):
    keys = [(S3["uretilen"] - 1, (-200, 24, 170), (0, 30, -20), 40), (D3 + 1, (-160, 30, 140), (0, 34, -10), 40)]
    cam = path(u, keys, far=8000, aperture=0.12)
    S = santral_gece(u, cam, steam=0.045)
    img = ciz(S, cam, u)
    cardl(img, ["ABD elektriğinin ≈ %20'si nükleer"], 960, 140, win(u, S3["kurula"] - 0.2, D3 + 2), 52, amber=True)
    label(img, "Her 5 evden 1'i", 960, 235, win(u, S3["deyis"] + 0.3, D3 + 2), 44, WHITE, F_B)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_dis), (S3["icinde"] - 0.3, s3_kesit), (S3["fikir"] - 0.3, s3_dondur), (S3["uretilen"] - 0.3, s3_hat)], xf=1.0)


# ================================================================= SAHNE 4 · Yogusturucu
D4 = DURS[3]
S4 = dict(el=at(3, "El kitabına göre yoğuşturucunun"), tuplerin=at(3, "Tüplerin içinden"), turbinden=at(3, "Türbinden çıkan"),
          buhar=at(3, "Buhar ile soğutma"), vakum=at(3, "Yoğuşturucu vakum"), yarar=at(3, "Vakumun bir"),
          yogusan=at(3, "Yoğuşan su"), pompa=at(3, "Yoğuşum pompaları"), sart=at(3, "El kitabına göre bu şarttır"),
          su=at(3, "Su sonra besleme"), verim=at(3, "El kitabına göre besleme"), son=at(3, "Son olarak"), doner=at(3, "Su buhar üretecine döner"),
          cay=at(3, "Çaydanlığın aksine"))


def kond_parcaciklar(S, u, a=1.0, cx=6.0):
    """yogusturucu (2. LP) ustten giren buhar -> tup demetinde damla -> hotwell; tuplerin icinde sogutma suyu."""
    rng = np.random.default_rng(8)
    for k in range(110):
        x = cx + rng.uniform(-5.5, 5.5)
        z = rng.uniform(-4.0, 4.0)
        ph = (k / 110 + u * 0.18) % 1.0
        y = -5.2 - ph * 8.8
        if y > -8.6:
            S.particle((x, y, z), 0.3, (0.92, 0.93, 0.96, 0.14 * a * (1 - ph)), kind=1, seed=k, rot=k)
        else:
            S.particle((x, y, z), 0.07, (*SU_C, 0.85 * a), add=True)
    for k in range(70):                    # tuplerin icinde z boyunca akan sogutma suyu
        x = cx + rng.uniform(-5.0, 5.0)
        y = -13.1 + rng.integers(0, 22) * 0.2
        s = (u * 0.3 + k / 70) % 1.0
        S.particle((x, y, -4.5 + 9.0 * s), 0.08, (*SOGUTMA_C, 0.8 * a), add=True)


def s4_kond(v, u):
    cam = path(u, [(0, (20, -6.5, 24), (6, -10.5, 0), 50), (S4["buhar"] + 1, (14, -8.5, 17), (6, -10.5, 0), 48)], far=600, aperture=0.05)
    S = salon_sahne(u, sh=((6, -10, 0), 14), kesit=1.0)
    kond_parcaciklar(S, u)
    img = ciz(S, cam, u)
    etiket(img, "3 · Ana yoğuşturucu", 960, 140, win(u, 0.6, S4["el"] + 0.3), 48)
    etiket(img, "Binlerce metal tüp", 960, 140, win(u, S4["el"] + 0.3, S4["tuplerin"]), 46)
    etiket(img, "Tüplerin içinde: nehir, göl ya da deniz suyu", 960, 140, win(u, S4["tuplerin"], S4["turbinden"]), 42, maxw=1400)
    etiket(img, "Buhar tüplere değer → suya döner", 960, 140, win(u, S4["turbinden"], S4["buhar"] + 0.3), 44, maxw=1400)
    return img


def s4_tup(v, u):
    cam = path(u, [(S4["buhar"] - 1, (12.5, -8.8, 12.0), (5.5, -11.2, 0.0), 42), (S4["yogusan"] + 1, (10.5, -9.2, 10.5), (4.5, -11.4, 0.0), 40)],
               far=200, aperture=0.06)
    S = salon_sahne(u, sh=((6, -10, 0), 8), kesit=1.0)
    kond_parcaciklar(S, u)
    img = ciz(S, cam, u)
    etiket(img, "Buhar ve soğutma suyu karışmaz", 960, 140, win(u, S4["buhar"] + 0.2, S4["vakum"]), 46)
    etiket(img, "Vakum: türbinden en çok enerji", 960, 140, win(u, S4["vakum"], S4["yarar"] + 0.2), 46)
    etiket(img, "Sızıntı olursa su içeri akar", 960, 140, win(u, S4["yarar"] + 0.2, S4["yogusan"] + 0.3), 46)
    return img


def s4_pompa(v, u):
    cam = path(u, [(S4["yogusan"] - 1, (14, -10, 26), (4, -13.5, 9), 46), (S4["su"] + 1, (2, -9.5, 26), (-4, -13.5, 10), 46)], far=600,
               aperture=0.05)
    S = salon_sahne(u, sh=((0, -12, 8), 16), su=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "Dipte toplanır", 960, 140, win(u, S4["yogusan"] + 0.2, S4["pompa"]), 46)
    etiket(img, "Yoğuşum pompası → temizleme", 960, 140, win(u, S4["pompa"], S4["su"] + 0.3), 46)
    return img


def s4_isitici(v, u):
    cam = path(u, [(S4["su"] - 1, (-12, -8, 26), (-20, -12.5, 11), 46), (S4["son"] + 1, (-24, -8, 27), (-30, -13, 9), 46)], far=600,
               aperture=0.05)
    S = salon_sahne(u, sh=((-24, -12, 9), 16), su=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "Besleme suyu ısıtıcıları", 960, 140, win(u, S4["su"] + 0.2, S4["verim"]), 46)
    etiket(img, "Türbinden alınan buharla → verim artar", 960, 140, win(u, S4["verim"], S4["son"] + 0.3), 44, maxw=1400)
    return img


def s4_dongu(v, u):
    cam = path(u, [(S4["son"] - 1, (-50, 8, 40), (-30, -8, 4), 48), (D4 + 1, (-30, 24, 66), (0, -6, 0), 48)], far=600, aperture=0.04)
    S = salon_sahne(u, buhar=1.0, su=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "Ana besleme pompası → buhar üreteci", 960, 140, win(u, S4["son"] + 0.2, S4["doner"]), 46, maxw=1400)
    cardl(img, ["Döngü kapanır: aynı su dönüp durur"], 960, 150, win(u, S4["doner"], D4 + 2), 48, amber=True)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_kond), (S4["buhar"] - 0.3, s4_tup), (S4["yogusan"] - 0.3, s4_pompa), (S4["su"] - 0.3, s4_isitici),
                     (S4["son"] - 0.3, s4_dongu)], xf=1.0)


# ================================================================= SAHNE 5 · Sogutma
D5 = DURS[4]
S5 = dict(el=at(4, "El kitabına göre nükleer ya da"), deniz=at(4, "Deniz kıyısındaki"), isinma=at(4, "El kitabına göre suyun"),
          bu=at(4, "Bu da yaklaşık"), uzak=at(4, "Denizden uzak"), bir=at(4, "Bir türünde"), tanidik=at(4, "Tanıdık kum saati"),
          sicak=at(4, "Sıcak su kulenin"), kuleler=at(4, "El kitabına göre bu kuleler"), peki=at(4, "Peki kulenin"),
          acik=at(4, "El kitabı açık"), icindeki=at(4, "Kulenin içindeki"), hatirla=at(4, "Hatırla"), ikinci=at(4, "İkinci devreyle"),
          su=at(4, "Su her aşamada"))


def s5_dolasim(v, u):
    cam = path(u, [(0, (2, -9, 26), (0, -12, 0), 50), (S5["deniz"] + 1, (-6, -8, 24), (-4, -12.5, -6), 50)], far=600, aperture=0.05)
    S = salon_sahne(u, sh=((0, -11, 0), 20), sogutma=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    etiket(img, "4 · Soğutma: fazla ısı çevreye", 960, 140, win(u, 0.6, S5["deniz"] + 0.3), 48)
    return img


def s5_deniz(v, u):
    keys = [(S5["deniz"] - 1, (-280, 10, 40), (0, 25, -10), 40), (S5["uzak"] + 1, (-250, 14, 20), (0, 25, -20), 40)]
    cam = path(u, keys, far=9000, aperture=0.1)
    S = santral_gun(u, cam)
    rng = np.random.default_rng(12)
    for k in range(70):                   # deşarj ağzından yayılan ılık su (hafif turuncu, mat)
        ph = (k / 70 + u * 0.02) % 1.0
        p = (-150.0 - ph * 60 + rng.uniform(-6, 6), 0.9, -40.0 + rng.uniform(-10, 10) * (0.4 + ph))
        S.particle(p, 6 + 10 * ph, (0.95, 0.62, 0.38, 0.16 * (1 - ph)), kind=1, seed=k, rot=k)
    img = ciz(S, cam, u)
    cardl(img, ["Kıyı santrali: denizden al, denize ver"], 960, 140, win(u, S5["deniz"] + 0.2, S5["isinma"]), 48, amber=True)
    cardl(img, ["Isınma ≈ 5-10 °F ≈ 3-6 °C"], 960, 140, win(u, S5["isinma"], S5["uzak"] + 0.3), 52, amber=True)
    return img


GORUS_KULE = [((-90, 18, 110), (0, 12, 0)), ((-60, 30, 95), (10, 16, 0)), ((-8, 70, 300), (0, 72, 0)),
              ((6, 60, 260), (0, 78, 0))]


def kule_ortam(u, cam):
    S = Sahne()
    gunduz(S)
    if G.Q2:
        import cevre
        if cevre.ACIK:
            cevre.cevre_doldur(S, (0, 0, 0), 160.0, 9, "kule_gunduz", goz=cam.eye, t=u, gorus=GORUS_KULE)
        else:
            S.add(PLANE_HI, TRS((0, 0, 0), s=(3000, 1, 3000)), santral.CIM)
    else:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(3000, 1, 3000)), santral.CIM)
    S.shadow_box = ((0, 20, 0), 140)
    return S


def s5_cebri(v, u):
    cam = path(u, [(S5["uzak"] - 1, (-90, 18, 110), (0, 12, 0), 40), (S5["tanidik"] + 1, (-60, 30, 95), (10, 16, 0), 40)], far=9000,
               aperture=0.08)
    S = kule_ortam(u, cam)
    TB.cebri_kule(S, TRS((0, 0, 0)), n=8, t=u)
    santral.human(S, TRS((-30, 0, 16), ry(0.4)), walk=u * 3.0)
    img = ciz(S, cam, u)
    cardl(img, ["Cebri çekişli kule: tepede fanlar"], 960, 140, win(u, S5["bir"] - 0.2, S5["tanidik"] + 0.3), 48, amber=True)
    return img


def s5_kule(v, u):
    cam = path(u, [(S5["tanidik"] - 1, (-8, 70, 300), (0, 72, 0), 48), (S5["peki"] + 1, (6, 60, 260), (0, 78, 0), 48)], far=9000,
               aperture=0.04)
    S = kule_ortam(u, cam)
    TB.kule_kesit(S, TRS((0, 0, 0)), 150, t=u, su=fade(u, S5["sicak"] - 0.5, S5["sicak"] + 1), hava=fade(u, S5["sicak"], S5["sicak"] + 2))
    for k in range(3):
        santral.human(S, TRS((-20 + k * 4, 0, 72), ry(0.3 * k)), walk=u * 3.0 + k)
    arac.binek(S, TRS((14, 0, 74), ry(math.pi / 2)), col=(0.6, 0.62, 0.66), lights=0.0, wheel_rot=0.0)
    img = ciz(S, cam, u)
    cardl(img, ["Kum saati kule: fan yok"], 960, 140, win(u, S5["tanidik"] + 0.2, S5["sicak"]), 48, amber=True)
    cardl(img, ["Su aşağı serpilir · ılık hava yükselir"], 960, 140, win(u, S5["sicak"], S5["kuleler"]), 46, amber=True)
    cardl(img, ["Birkaç yüz fit · 60 m'den yüksek"], 960, 140, win(u, S5["kuleler"], S5["peki"] + 0.3), 48, amber=True)
    return img


def s5_bulut(v, u):
    cam = path(u, [(S5["peki"] - 1, (-300, 20, 140), (-40, 150, -190), 48), (S5["hatirla"] + 1, (-280, 24, 120), (-40, 165, -190), 48)],
               far=9000, aperture=0.08)
    S = santral_gun(u, cam, steam=0.05, aksam=0.6)
    img = ciz(S, cam, u)
    cardl(img, ["Ilık su buharı · radyoaktif değil"], 960, 140, win(u, S5["acik"] - 0.2, S5["icindeki"] + 0.5), 50, amber=True)
    label(img, "Soğuk havanın tutamadığı su → görünür bulut", 960, 140, win(u, S5["icindeki"] + 0.5, S5["hatirla"] + 0.3), 42, WHITE,
          F_B, 1500)
    return img


def s5_duvar(v, u):
    cam = path(u, [(S5["hatirla"] - 1, (-40, 34, 70), (2, -4, 0), 46), (D5 + 1, (-20, 30, 72), (8, -4, 0), 46)], far=600, aperture=0.04)
    S = salon_sahne(u, buhar=1.0, su=1.0, sogutma=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    img = dim(img, fade(u, S5["hatirla"], S5["hatirla"] + 0.8) * 0.5)
    parts = [("Birincil", (40, 80, 170)), ("buhar üreteci tüpü", (60, 60, 60)), ("İkincil", (70, 100, 130)),
             ("yoğuşturucu tüpü", (60, 60, 60)), ("Soğutma suyu", (30, 120, 100))]
    ts = [S5["hatirla"] + 0.5, S5["hatirla"] + 1.5, S5["hatirla"] + 2.5, S5["ikinci"] + 0.6, S5["ikinci"] + 1.8]
    x = 960 - 4 * 170
    for i, (nm, col) in enumerate(parts):
        a = fade(u, ts[i], ts[i] + 0.5)
        xx = 960 + (i - 2) * 340
        duvar = "tüpü" in nm
        kutu(img, xx - 150, 470, xx + 150, 610, a, col=col, op=0.9)
        label(img, nm, xx, 540, a, 30 if duvar else 38, WHITE, F_B, 280)
    cardl(img, ["Su her aşamada bir duvarla ayrılır"], 960, 760, fade(u, S5["su"] - 0.2, S5["su"] + 0.4), 48, amber=True)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_dolasim), (S5["deniz"] - 0.3, s5_deniz), (S5["uzak"] - 0.3, s5_cebri), (S5["tanidik"] - 0.3, s5_kule),
                     (S5["peki"] - 0.3, s5_bulut), (S5["hatirla"] - 0.3, s5_duvar)], xf=1.0)


# ================================================================= SAHNE 6 · Enerji hesabi
D6 = DURS[5]
S6 = dict(ajans=at(5, "Uluslararası Atom"), yani=at(5, "Yani reaktörde"), rapor=at(5, "Rapordaki bir"), bin=at(5, "Bin megavat"),
          reaktor=at(5, "Bu santralin reaktörü"), isi=at(5, "Bu ısının"), ariza=at(5, "Bu bir arıza"), rapora=at(5, "Rapora göre buharla"),
          komur=at(5, "Kömür ya da gaz"), muh=at(5, "Mühendisler bu"), modern=at(5, "Ajansa göre modern"), eski=at(5, "Eski santrallerin"),
          atilan=at(5, "Atılan ısıyı"), haber=at(5, "Ajansın iki bin"), bu=at(5, "Bu ısı şehirleri"), olcek=at(5, "Bir ölçek"),
          dort=at(5, "Nükleer Düzenleme Kurulu'nun el kitabına göre dört"))

AKIS_R = np.array([(0, 34, 0), (20, 40, -2), (40, 40, -2), (52, 36, -2)], float)
AKIS_E = np.array([(52, 36, -2), (90, 40, -10), (140, 38, -30), (200, 34, -50)], float)
AKIS_K = np.array([(52, 36, -2), (30, 60, -60), (-10, 110, -150), (-40, 150, -190)], float)


def enerji_akisi(S, u, a, bol=1.0):
    if a <= 0:
        return
    akis(S, AKIS_R, u, 90, (1.0, 0.55, 0.18), 6.0, 0.05, 0.75 * a, jit=2.5, seed=1)
    akis(S, AKIS_E, u, 30, (1.0, 0.85, 0.25), 5.0, 0.05, 0.8 * a * bol, jit=1.2, seed=2)
    akis(S, AKIS_K, u, 60, (0.55, 0.7, 0.95), 6.0, 0.05, 0.7 * a * bol, jit=3.0, seed=3)


def s6_saha(v, u):
    cam = path(u, [(0, (-260, 90, 260), (0, 20, -40), 40), (S6["ariza"] + 1, (-200, 120, 280), (10, 30, -60), 40)], far=9000,
               aperture=0.08)
    S = santral_gun(u, cam)
    enerji_akisi(S, u, fade(u, 1.0, 3.0), bol=fade(u, S6["yani"], S6["yani"] + 1.5))
    img = ciz(S, cam, u)
    etiket(img, "5 · Enerji hesabı", 960, 120, win(u, 0.6, S6["ajans"] + 0.5), 48)
    cardl(img, ["Verim ≈ %33 → ısının ≈ 1/3'ü elektrik"], 960, 120, win(u, S6["ajans"] + 0.5, S6["rapor"] + 0.2), 48, amber=True)
    cardl(img, ["1000 MW elektrik · %33 verim"], 960, 120, win(u, S6["bin"] - 0.2, S6["ariza"] + 0.3), 48, amber=True)
    a = win(u, S6["reaktor"] - 0.4, S6["ariza"] + 0.3)
    if a > 0:
        kutu(img, 360, 820, 1560, 1010, a, op=0.75)
        label(img, "Isı ≈ 3030 MW", 960, 850, a * fade(u, S6["reaktor"], S6["reaktor"] + 0.5), 38, WHITE, F_B, 1100)
        cubuk_grafik(img, 400, 885, 1120, 90, [1000, 2030], [(240, 200, 60), (120, 150, 200)],
                     ["Elektrik 1000 MW", "Yoğuşturucuya ≈ 2030 MW"], a * fade(u, S6["isi"], S6["isi"] + 0.6))
    return img


def s6_kule(v, u):
    cam = path(u, [(S6["ariza"] - 1, (-300, 20, 140), (-40, 150, -190), 48), (S6["muh"] + 1, (-320, 24, 160), (-40, 160, -190), 48)],
               far=9000, aperture=0.08)
    S = santral_gun(u, cam, steam=0.05, aksam=0.3)
    img = ciz(S, cam, u)
    cardl(img, ["Her buhar santrali: ≈ 2/3 kayıp"], 960, 140, win(u, S6["rapora"] - 0.2, S6["muh"] + 0.3), 50, amber=True)
    label(img, "Kömür ve gaz buhar santralleri de", 960, 235, win(u, S6["komur"], S6["muh"] + 0.3), 40, WHITE, F_B, 1400)
    return img


def s6_verim(v, u):
    cam = path(u, [(S6["muh"] - 1, (-12, -8, 26), (-20, -12.5, 11), 46), (S6["atilan"] + 1, (-24, -8, 27), (-30, -13, 9), 46)], far=600,
               aperture=0.05)
    S = salon_sahne(u, sh=((-24, -12, 9), 16), su=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    img = dim(img, fade(u, S6["modern"] - 0.6, S6["modern"]) * 0.4)
    a = fade(u, S6["modern"] - 0.4, S6["modern"] + 0.3) * (1 - fade(u, S6["atilan"] - 0.4, S6["atilan"]))
    etiket(img, "Besleme suyunu ısıtmak verimi artırır", 960, 140, win(u, S6["muh"] + 0.3, S6["modern"]), 44, maxw=1400)
    if a > 0:
        kutu(img, 420, 300, 1500, 820, a, op=0.7)
        rows = [("Eski santraller", "%32-33", 0.33, fade(u, S6["eski"], S6["eski"] + 0.5)), ("Standart", "%33", 0.33, 1.0),
                ("Modern", "%36-39", 0.39, 1.0)]
        for i, (nm, tx, val, aa) in enumerate(rows):
            y = 400 + i * 150
            label(img, nm, 600, y, a * aa, 38, WHITE, F_B, 300)
            o = img.copy()
            cv2.rectangle(o, (int(780 * OL), int((y - 30) * OL)), (int((780 + 1600 * val) * OL), int((y + 30) * OL)),
                          (240, 200, 60) if i == 2 else (200, 200, 200), -1)
            cv2.addWeighted(o, a * aa, img, 1 - a * aa, 0, img)
            label(img, tx, 780 + 1600 * val - 90, y, a * aa, 36, (12, 14, 20), F_XB, 200)
    return img


def s6_isi(v, u):
    carx = 20.0 + u * 2.0
    cam = Cam((carx - 26, 6.5, 1.5), (carx + 40, 4.0, -1.0), fov=46, far=600, aperture=0.06)
    S = sehir_sahne(u, carx, kavsak=False, ek_arac=True)
    img = ciz(S, cam, u)
    cardl(img, ["70'ten fazla santral ısı da üretir"], 960, 140, win(u, S6["haber"] - 0.2, S6["olcek"] + 0.3), 50, amber=True)
    label(img, "Isıtma · tatlı su · hidrojen", 960, 235, win(u, S6["bu"], S6["olcek"] + 0.3), 44, WHITE, F_B, 1400)
    return img


def s6_olcek(v, u):
    cam = path(u, [(S6["olcek"] - 1, (60, 120, 260), (20, 20, -60), 40), (D6 + 1, (20, 110, 270), (10, 20, -60), 40)], far=9000,
               aperture=0.08)
    S = santral_gun(u, cam)
    img = ciz(S, cam, u)
    cardl(img, ["4 döngülü santral: 950-1250 MW elektrik"], 960, 140, fade(u, S6["dort"] + 1.0, S6["dort"] + 1.6), 50, amber=True)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_saha), (S6["ariza"] - 0.3, s6_kule), (S6["muh"] - 0.3, s6_verim), (S6["atilan"] - 0.3, s6_isi),
                     (S6["olcek"] - 0.3, s6_olcek)], xf=1.0)


# ================================================================= SAHNE 7 · Ozet
D7 = DURS[6]
S7 = dict(top=at(6, "Toparlayalım."), reaktor=at(6, "Reaktör suyu"), sg=at(6, "Buhar üreteci ikinci"), buhar=at(6, "Buhar, pervaneye"),
          turbin=at(6, "Türbin, jeneratörün"), yog=at(6, "Yoğuşturucu buharı"), fazla=at(6, "Fazla ısı"), isinin=at(6, "Isının yaklaşık"),
          el=at(6, "El kitabına göre bu iki"), mutfak=at(6, "Mutfaktaki"), uc=at(6, "Üç ayrı"), kule=at(6, "Kulenin tepesindeki"),
          peki=at(6, "Peki radyasyon"), sonraki=at(6, "Bir sonraki"), sence=at(6, "Sence bu"))
ITEMS = ["1 · Reaktör: suyu ısıtır", "2 · Buhar üreteci: ikincil su kaynar", "3 · Türbin: buhar kanatları iter",
         "4 · Jeneratör: mıknatıs + bobin = elektrik", "5 · Yoğuşturucu + pompalar: su geri döner", "6 · Soğutma: fazla ısı çevreye"]


def s7_ozet(v, u):
    cam = path(v, [(0, (-58, 30, 70), (-4, -2, 0), 46), (S7["mutfak"] + 1, (-20, 36, 76), (8, -3, 0), 46)], far=600, aperture=0.04)
    S = salon_sahne(u, buhar=1.0, su=1.0, sogutma=1.0, kesit=1.0)
    img = ciz(S, cam, u)
    img = dim(img, fade(u, S7["reaktor"] - 1.0, S7["reaktor"]) * 0.45)
    ts = [S7["reaktor"], S7["sg"], S7["buhar"], S7["turbin"], S7["yog"], S7["fazla"], S7["isinin"]]
    liste(img, ITEMS, 1380, 260, 92, ts, u, 34, 900)
    cardl(img, ["Isının ≈ 1/3'ü elektrik"], 1380, 900, win(u, S7["isinin"] - 0.2, S7["mutfak"] + 0.3), 44, amber=True)
    label(img, "≈ 100 destek sistemi · kazalar için ayrı sistemler", 640, 960, win(u, S7["el"], S7["mutfak"] + 0.3), 34, WHITE, F_SB, 1200)
    return img


def s7_mutfak(v, u):
    cam = path(u, [(S7["mutfak"] - 1, (0.3, 1.28, 1.3), (0.2, 1.22, 0.0), 38), (S7["kule"] + 1, (0.5, 1.4, 1.6), (0.15, 1.2, 0.0), 40)],
               far=40, aperture=0.04)
    S = mutfak_sahne(u, 7.5 + u * 6.0)
    img = ciz(S, cam, u)
    cardl(img, ["Aynı fikir · çok daha büyük ölçek"], 960, 140, win(u, S7["mutfak"] + 0.2, S7["kule"] + 0.2), 48, amber=True)
    return img


def s7_kule(v, u):
    keys = [(S7["kule"] - 1, (-200, 24, 170), (0, 30, -20), 40), (D7 + 14, (-240, 20, 220), (0, 34, -30), 40)]
    cam = path(u, keys, far=9000, aperture=0.1)
    S = santral_gun(u, cam, steam=0.05, aksam=0.85)
    img = ciz(S, cam, u)
    cardl(img, ["Radyasyon ne zaman tehlikeli olur?"], 960, 140, win(u, S7["peki"] - 0.2, S7["sence"] - 0.3), 50, amber=True)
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
    label(img, "BÖLÜM 7: RADYASYON VE DOZ", X, 285, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Radyasyon ne zaman tehlikeli olur?", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cv2.line(img, (int((X - 300) * OL), int(490 * OL)), (int((X + 300) * OL), int(490 * OL)), tuple(int(c * 0.5 * a) for c in CYAN), max(2, int(2 * OL)), cv2.LINE_AA)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Nükleer Düzenleme Kurulu (NRC)", "Uluslararası Atom Enerjisi Ajansı (IAEA)")):
        label(img, r, X, 620 + i * 56, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 34, WHITE, F_M, 900)
    label(img, "Soru: En şaşırtıcı durak hangisiydi?", X, 770, a * fade(q, 1.4, 2.0), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 860 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_ozet), (S7["mutfak"] - 0.3, s7_mutfak), (S7["kule"] - 0.3, s7_kule)], xf=1.0)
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
    m = importlib.import_module("bolum06")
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
