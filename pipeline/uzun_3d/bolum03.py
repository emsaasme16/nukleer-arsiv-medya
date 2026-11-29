#!/usr/bin/env python3
"""Bolum 3: Zincirleme tepkime ve kritiklik  (gercekci 3D, gercekci.py + modeller/; KALITE=2, 2560x1440, 60 fps)

Kullanim:
  KALITE=2 KALITE_CIKIS=1440 python3 bolum03.py still 10 70 200          # kareler -> $WORK/kareler
  KALITE=2 KALITE_CIKIS=1440 python3 bolum03.py render_aralik K0 K1 cikis.mp4
        [K0, K1) karelerini (kare = sn x 60) sessiz video olarak VENC ile kodlar, WORKERS surecle dilimler.
  python3 bolum03.py zaman                                              # ifade zamanlari
Sahne sureleri cues.json'dan (sesler.py) gelir: $CUES, yoksa $WORK/cues.json, yoksa bolum-03/cizim/cues.json.
Senaryo: bolum-03/senaryo.md
"""
import os, sys, json, math, re, subprocess, time
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "modeller"))
from gercekci import *
import gercekci as G
import santral, yakit, kapan, atom, kontrol, arac
from common3d import T, pill, blit, F_XB, F_B, F_SB, F_M, CYAN, AMBER, WHITE, MUTED, RED, GREEN
from render_kit import card, corner_tag

FPS = 60
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("WORK", "/tmp/b3")
_cands = [os.environ.get("CUES", ""), os.path.join(WORK, "cues.json"), os.path.join(ROOT, "bolum-03", "cizim", "cues.json")]
CUES = json.load(open([c for c in _cands if c and os.path.exists(c)][0]))
STARTS, DURS = CUES["starts"], CUES["durations"]
TOTAL = CUES["duration"]
NFRAMES = int(round(TOTAL * FPS))
GAP = CUES["gap"]
TAG = "NÜKLEER ARŞİV · BÖLÜM 3"
SENARYO = os.path.join(ROOT, "bolum-03", "senaryo.md")


# ----------------------------------------------------------------- metin zamanlamasi
def _scene_texts():
    t = open(SENARYO, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*Altyazı metni", t, re.S)]


TEXTS = _scene_texts()
PAUSE_CH = 12


def _clean_len(s):
    n_p = s.count("[pause]")
    return len(re.sub(r"\[[a-z]+\]\s*", "", s)) + n_p * PAUSE_CH


_KC = [c for c in (os.path.join(WORK, "kelimeler.json"), os.path.join(ROOT, "bolum-03", "cizim", "kelimeler.json")) if os.path.exists(c)]
KEL = json.load(open(_KC[0])) if _KC else None      # bagimsiz transkriptin kelime zamanlari (sahne sesine gore sn)


def _nrm(w):
    w = w.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"[^0-9a-zçğıöşü%]", "", w)


def at(k, phrase):
    """k. sahnede ifadenin baslangic saniyesi (sahne sesine gore). Transkript kelime zamani varsa ondan
    (karakter orani tahminine en yakin eslesme), yoksa karakter oranindan."""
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


def label(img, txt, x, y, a, size=46, col=WHITE, font=F_B, maxw=900):
    if a > 0.003:
        blit(img, T(txt, font, int(round(size * OL)), col, maxw=int(maxw * OL)), x * OL, y * OL, op=a)


def cardl(img, lines, x, y, a, size=50, amber=False, scale=1.0):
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


# ----------------------------------------------------------------- 2D gostergeler (yazi katmani)
def gosterge(img, cx, cy, r, val, a, txt="HIZ"):
    """sade hiz gostergesi: yay, cizgiler, ibre (val 0..1). Sayi yok."""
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
    ang = math.radians(a0 + (a1 - a0) * val)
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


def trail_line(S, a, b, n, col, size, alpha):
    a, b = np.asarray(a, float), np.asarray(b, float)
    for i in range(n):
        f = i / max(n - 1, 1)
        S.particle(tuple(a + (b - a) * f), size, (col[0], col[1], col[2], alpha * (0.25 + 0.75 * f)), add=True)


# ----------------------------------------------------------------- santral + arac (gece)
ROAD_Z = 38.6
GORUS = [((-110, 2, 48), (140, 2, 48)), ((-110, 2, 48), (0, 20, 0)), ((-60, 3, 55), (60, 3, 30)),
         ((-120, 22, 130), (0, 30, -10)), ((-42, 40, 40), (0, 18, 0)), ((-260, 30, 240), (0, 30, -40)),
         ((-200, 24, 170), (0, 30, -20)), ((-160, 30, 140), (0, 34, -10)), ((-240, 20, 220), (0, 34, -30))]


def car_x(u, x0=-100.0, v=7.0, acc=0.0, t_acc=0.0):
    x = x0 + v * u
    if acc and u > t_acc:
        x += 0.5 * acc * (u - t_acc) ** 2
    return x


def santral_gece(u, cam_keys_or_cam, carx=None, cut=0.0, steam=0.03, crdm_vis=False, far=8000):
    S = Sahne()
    gece(S)
    S.exposure = 1.7
    if isinstance(cam_keys_or_cam, Cam):
        cam = cam_keys_or_cam
    else:
        cam = path(u, cam_keys_or_cam, far=far, aperture=0.12)
    # bakis cizgileri SABIT (cevre onbellegi bunlara gore kurulur; kareye gore degisirse her alt ornekte yeniden
    # kurulur: bellek sizintisi ve yavaslik). Bolumdeki tum dis cekimleri kapsar.
    santral.plant_pwr(S, t=u, night=True, cut=cut, steam=steam, goz=cam.eye if G.Q2 else None,
                      gorus=GORUS if G.Q2 else (), arac=False)
    if carx is not None:
        T0 = TRS((carx, 0, ROAD_Z), ry(math.pi / 2))
        arac.binek(S, T0, col=(0.62, 0.64, 0.68), lights=1.0, wheel_rot=-carx / 0.34)
        S.light((carx + 9.0, 0.6, ROAD_Z), 9.0, (1.0, 0.92, 0.8), 1.1)       # far isigi yolda (yumusak, kucuk)
    if cut > 0.01:
        yakit.vessel(S, TRS((0, 6, 0), s=1.0), cut=0.0, head=True)
        kontrol.crdm(S, TRS((0, 6, 0)), alpha=1.0)
        S.add(CYL, TRS((0, 3, 0), s=(9, 6, 9)), santral.BETON_KOYU)
        S.light((0, 22, 0), 9, (1.0, 0.85, 0.65), 5.0 * cut)
    if not (G.Q2 and getattr(santral, "_cevre_acik", lambda: False)()):
        S.shadow_box = ((0, 20, -40), 170)
    return S, cam


# ================================================================= SAHNE 1
D1 = DURS[0]
S1 = dict(yol=at(0, "Yolun sonundaki"), nrc=at(0, "Nükleer Düzenleme Kurulu'na göre elektrik"), masa=at(0, "Geçen bölümde"),
          reak=at(0, "Reaktörde ise"), arac=at(0, "Bunu sabit hızda"), ibre=at(0, "Hız göstergesinin"),
          soru=at(0, "Bugünün sorusu"), cevap=at(0, "Cevap üç parçadan"))


def s1_yol(v, u):
    """gece giris yolu: farlari yanan arac sabit hizla; kamera yaninda, sonra geri cekilip yukselir."""
    cx = car_x(u)
    k = sm(u / max(1.0, S1["yol"] - 1.0))
    e = np.array([cx - 9 - 7 * k, 1.6 + 1.9 * k, ROAD_Z + 9 + 7 * k])
    g = np.array([cx + 6 + 4 * k, 1.2 + 1.8 * k, ROAD_Z - 2 - 4 * k])
    w = fade(u, S1["yol"] - 1.0, S1["yol"] + 4.0)
    e = e * (1 - w) + np.array([-120, 22, 130]) * w
    g = g * (1 - w) + np.array([0, 30, -10]) * w
    cam = Cam(tuple(e), tuple(g), fov=38 + 2 * w, far=8000, aperture=0.12)
    S, cam = santral_gece(u, cam, carx=cx)
    return ciz(S, cam, u)


def s1_kubbe(v, u):
    cut = fade(u, S1["yol"] + 3.5, S1["yol"] + 7.5) * 0.85
    keys = [(S1["yol"], (-120, 22, 130), (0, 30, -10), 40), (S1["nrc"] + 2.0, (-70, 46, 70), (0, 22, 0), 40),
            (S1["masa"] + 0.5, (-42, 40, 40), (0, 18, 0), 40)]
    cam = path(u, keys, far=8000, aperture=0.12)
    S, cam = santral_gece(u, cam, carx=car_x(u), cut=cut)
    img = ciz(S, cam, u)
    cardl(img, ["Saniyede trilyonlarca fisyon"], 960, 150, win(u, S1["nrc"] + 1.5, S1["masa"] + 0.2), 54, amber=True)
    label(img, "Sabit güç", 960, 240, win(u, S1["yol"] + 4.0, S1["masa"] + 0.2), 44, WHITE, F_SB)
    return img


ZN = None


def zincir():
    global ZN
    if ZN is None:
        ZN = kapan.Zincir(t0=0.0)
    return ZN


def masa_sahnesi(u, s, cam):
    Z = zincir()
    S = Sahne()
    ic_mekan(S)
    S.sun_dir = norm((0.25, 0.5, 1.0))
    S.sun_col = (2.2, 1.9, 1.5)
    S.amb = 0.5
    S.shadow_box = ((0, 0.8, 0), 2.2)
    S.shadow_bias = 0.0006
    S.ssao_r = 0.08
    kapan.room(S)
    kapan.table(S, TRS((0, 0, 0)))
    for j in range(len(Z.traps)):
        kapan.trap(S, TRS(tuple(Z.traps[j])), Z.theta(j, s) if s >= 0 else 0.0)
    for bi in list(range(len(Z.rest))) + [-1]:
        p = Z.ball_pos(bi, s) if s >= 0 else (None if bi == -1 else Z.ball_pos(bi, -1.0))
        if p is not None:
            S.add(SPH_LO, TRS(tuple(p), s=kapan.BALL_R), kapan.TOP)
    return ciz(S, cam, u)


def s1_masa(v, u):
    cam = path(v, [(0, (2.2, 1.4, 1.6), (0, 0.78, 0), 40), (10, (1.6, 1.2, 2.2), (-0.2, 0.78, 0), 40)], aperture=0.35, near=0.02)
    img = masa_sahnesi(u, 99.0, cam)
    cardl(img, ["birkaç saniyede biter"], 960, 140, win(u, S1["masa"] + 1.5, S1["reak"] + 0.3), 50)
    cardl(img, ["Reaktörde zincir ne söner ne büyür"], 960, 140, fade(u, S1["reak"] + 0.6, S1["reak"] + 1.4), 50, amber=True)
    return img


def s1_arac(v, u):
    """aracin yaninda alcak takip cekimi (hareket bulanikligi), sabit ibre; sonra soru."""
    cx = car_x(u)
    cam = Cam((cx - 2.5, 1.15, ROAD_Z + 4.8), (cx + 3.0, 0.9, ROAD_Z - 1.0), fov=46, far=8000, aperture=0.18)
    S, cam = santral_gece(u, cam, carx=cx)
    img = ciz(S, cam, u)
    q = fade(u, S1["soru"] - 0.4, S1["soru"] + 0.8)
    img = dim(img, q, blur=6)
    gosterge(img, 1580, 790, 150, 0.52 + 0.004 * math.sin(u * 3), win(u, S1["ibre"] - 1.0, S1["soru"] + 0.4), "HIZ")
    label(img, "sabit hız", 1580, 560, win(u, S1["ibre"] + 0.5, S1["soru"] + 0.4), 44, AMBER, F_B)
    label(img, "Tepkime neden kontrolden", 960, 400, q, 76, WHITE, F_XB, 1700)
    label(img, "çıkmadan sürer?", 960, 495, q, 76, WHITE, F_XB, 1700)
    items = ["1 · Nötron sayımı", "2 · Yutan çubuklar", "3 · Geç kalan nötronlar"]
    for i, it in enumerate(items):
        label(img, it, 960, 640 + i * 70, fade(u, S1["cevap"] + 1.5 + i * 1.2, S1["cevap"] + 2.2 + i * 1.2), 46,
              (CYAN, WHITE, AMBER)[i], F_B)
    return img


def scene1(t, u):
    return shots(u, [(-2.0, s1_yol), (S1["yol"], s1_kubbe), (S1["masa"] + 0.2, s1_masa), (S1["arac"] - 0.2, s1_arac)], xf=1.0)


# ================================================================= SAHNE 2
D2 = DURS[1]
S2 = dict(oran=at(1, "Enerji Bakanlığı'nın el kitabı bu"), bin=at(1, "Bin nötronla"), kritik=at(1, "El kitabı bu duruma"),
          alt=at(1, "Ka birden küçükse"), ust=at(1, "Ka birden büyükse"), guc=at(1, "Nötron nüfusu"),
          tehl=at(1, "Kritik kelimesi"), nrc=at(1, "Ama Nükleer Düzenleme"), soru=at(1, "Geçen bölümün sorusunu"),
          her=at(1, "Her kuşak bir öncekinden"))

_CL = {}


def kume_noktalar(n, seed):
    k = (n, seed)
    if k not in _CL:
        rng = np.random.default_rng(seed)
        P = []
        while len(P) < n:
            v = rng.uniform(-1, 1, 3)
            if v @ v < 1:
                P.append(v * 2.3)
        _CL[k] = np.array(P)
    return _CL[k]


LANES = [("k = 1 · KRİTİK", (40, 40, 40), ("1.000", "1.000", "1.000"), CYAN, (0.55, 0.85, 1.0)),
         ("k = 0,9 · KRİTİK ALTI", (40, 36, 32), ("1.000", "900", "810"), (170, 185, 200), (0.45, 0.55, 0.7)),
         ("k = 1,1 · KRİTİK ÜSTÜ", (40, 44, 48), ("1.000", "1.100", "1.210"), AMBER, (1.0, 0.65, 0.25))]


def s2_kusak(v, u):
    S = Sahne()
    atom_ortami(S)
    S.fog = (0.01, 0.0, -1000, 0.85)
    t_lane = [S2["bin"], S2["alt"], S2["ust"]]
    ys = [7.0, 0.0, -7.0]
    xs = [-9.0, 4.0, 17.0]
    intro = 1 - fade(u, S2["bin"] - 0.5, S2["bin"] + 0.5)
    vis = []
    for li, (nm, ns, cnt, ucol, pcol) in enumerate(LANES):
        t0 = t_lane[li]
        # tanitim: tek serit (orta) kusaklar arasi akis
        for g in range(3):
            a_g = fade(u, t0 + 0.5 + g * 1.4, t0 + 1.2 + g * 1.4)
            if li == 1 and intro > 0:
                a_g = max(a_g, fade(u, 0.5 + g * 1.5, 1.5 + g * 1.5) * intro)
            vis.append(a_g)
            if a_g <= 0.01:
                continue
            P = kume_noktalar(ns[g], 10 * li + g)
            c = np.array([xs[g], ys[li], 0.0])
            for i, p in enumerate(P):
                q = c + p + 0.15 * np.array([math.sin(u * 1.3 + i), math.cos(u * 1.1 + i * 0.7), math.sin(u * 0.9 + i * 1.3)])
                S.add(SPH_LO, TRS(tuple(q), s=0.32 * a_g), atom.NEUTRON_GLOW.but(emi=tuple(x * 0.9 for x in pcol)))
            S.particle(tuple(c), 6.5, (pcol[0], pcol[1], pcol[2], 0.10 * a_g), add=True)
            # sonraki kusaga akis
            if g < 2:
                a_f = a_g * fade(u, t0 + 1.0 + g * 1.4, t0 + 1.6 + g * 1.4)
                for j in range(8):
                    ph = (u * 0.45 + j / 8.0) % 1.0
                    p0 = c + np.array([2.6, (j % 4 - 1.5) * 0.9, (j // 4 - 0.5) * 1.2])
                    p1 = np.array([xs[g + 1] - 2.6, ys[li], 0.0]) + np.array([0, (j % 4 - 1.5) * 0.9, (j // 4 - 0.5) * 1.2])
                    p = p0 + (p1 - p0) * ph
                    S.particle(tuple(p), 0.45, (pcol[0], pcol[1], pcol[2], 0.8 * a_f * math.sin(ph * math.pi)), add=True)
    atom.dust(S, u, n=140, R=40, a=0.16)
    cam = path(u, [(0, (4, 1.5, 34), (4, 0, 0), 44), (S2["bin"], (4, 6, 30), (4, 6, 0), 40),
                   (S2["alt"] - 0.5, (5, 5, 40), (4, 2, 0), 44), (S2["ust"] + 2, (2, 1, 48), (2, 0, 0), 46),
                   (S2["tehl"], (0, 0, 52), (2, 0, 0), 46)], aperture=0.15, far=500)
    img = ciz(S, cam, u)
    cardl(img, ["Etkin çoğalma katsayısı k"], 960, 140, win(u, S2["oran"] + 0.8, S2["bin"] - 0.2), 54)
    cardl(img, ["k = üretilen ÷ (yutulan + kaçan)"], 960, 950, win(u, S2["oran"] + 4.0, S2["bin"] + 2.0), 48, amber=True)
    k = 0
    for li, (nm, ns, cnt, ucol, pcol) in enumerate(LANES):
        t0 = t_lane[li]
        a_l = fade(u, t0 + 0.2, t0 + 1.0)
        x0, y0 = proj(cam, (xs[0], ys[li], 0))
        label(img, nm, max(230, x0 - 330), y0, a_l, 34, ucol, F_B, 420)
        for g in range(3):
            xg, yg = proj(cam, (xs[g], ys[li] - 3.4, 0))
            label(img, cnt[g], xg, yg, a_l * fade(u, t0 + 0.6 + g * 1.4, t0 + 1.2 + g * 1.4), 40, WHITE, F_XB)
    return img


def s2_santral(v, u):
    keys = [(0, (-260, 30, 240), (0, 30, -40), 40), (20, (-230, 40, 200), (0, 34, -40), 40)]
    S, cam = santral_gece(v, keys, carx=None)
    img = ciz(S, cam, u)
    cardl(img, ["Normal çalışma: kritik"], 960, 150, win(u, S2["nrc"] + 0.6, S2["soru"] + 0.3), 56, amber=True)
    label(img, "her fisyon zinciri sürdürecek kadar nötron salar", 960, 250, win(u, S2["nrc"] + 2.0, S2["soru"] + 0.3), 40, WHITE, F_SB, 1700)
    return img


def s2_masa(v, u):
    s = max(-1.0, (u - (S2["soru"] + 2.0)) * 0.5)
    cam = path(v, [(0, (1.5, 1.25, 1.2), (-0.1, 0.78, 0.0), 40), (14, (1.1, 1.05, 0.9), (-0.15, 0.78, 0.05), 36)], aperture=0.35, near=0.02)
    img = masa_sahnesi(u, s, cam)
    cardl(img, ["Hiçbir top kaçmasaydı?"], 960, 140, win(u, S2["soru"] + 0.6, S2["her"] + 0.3), 52)
    cardl(img, ["Kaçış yok → kritik üstü"], 960, 150, fade(u, S2["her"] + 0.4, S2["her"] + 1.2), 54, amber=True)
    return img


def scene2(t, u):
    return shots(u, [(-2, s2_kusak), (S2["tehl"] - 0.2, s2_santral), (S2["soru"] - 0.2, s2_masa)], xf=1.0)


# ================================================================= SAHNE 3
D3 = DURS[2]
S3 = dict(onunde=at(2, "Önünde üç yol"), kacis=at(2, "Birincisi kaçmak"), buyuk=at(2, "El kitabına göre genel"),
          ikinci=at(2, "İkincisi"), kurul=at(2, "Kurul bu maddelere"), ucuncu=at(2, "Üçüncüsü"), ornek=at(2, "El kitabındaki örneğe"),
          yansit=at(2, "Kurula göre su, kaçmaya"), yutar=at(2, "Sonunda bir çekirdek"), sabit=at(2, "Kurula göre sabit"),
          ka=at(2, "Ka, işte"), operator=at(2, "Bu kayıpların"), iki=at(2, "Ama iki zehri"))


def s3_dogum(v, u):
    """su altinda cubuklar arasinda: bir pelette fisyon parltisi, camgobegi izli hizli notron."""
    S = Sahne()
    ortam_su(S, dens=0.9, caus=0.4, cscale=14)
    S.shadow = False
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0, -0.217), (-0.217, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=-1, grids=0)
    off = -8 * yakit.PITCH
    rod = np.array([off + 6 * yakit.PITCH, 1.9, off + 9 * yakit.PITCH])
    fl = math.exp(-max(0.0, v - 2.0) * 3.0) if v > 2.0 else 0.0
    if v > 2.0:
        S.particle(tuple(rod), 0.03 + 0.03 * fl, (1.0, 0.75, 0.4, 0.9 * fl), add=True)
        S.light(tuple(rod), 0.25, (1.0, 0.6, 0.3), 4.0 * fl)
        d = norm((0.25, 0.1, 1.0))
        k = (v - 2.0) * 0.35
        p = rod + np.array(d) * min(k, 0.9)
        atom.neutron(S, p, 0.006, glow=1.5, trail=[rod + np.array(d) * max(0.0, min(k, 0.9) - 0.012 * i) for i in range(1, 25)])
    su_kabarcik(S, u, (0.0, 1.95, 0.1), 0.3, n=40, size=0.002, speed=0.04)
    S.light((0.3, 2.4, 0.6), 0.8, (0.6, 0.9, 1.0), 2.0)
    cam = path(v, [(0, (0.03, 1.93, 0.42), (-0.03, 1.9, 0.0), 44), (12, (0.05, 1.96, 0.36), (-0.02, 1.9, 0.0), 42)],
               near=0.005, aperture=0.35)
    img = ciz(S, cam, u)
    cardl(img, ["Fisyon nötronu ≈ 2 MeV"], 960, 150, win(v, 3.0, S3["onunde"] + 1.0), 54, amber=True)
    label(img, "Üç yol", 960, 250, fade(u, S3["onunde"] + 0.3, S3["onunde"] + 1.0), 56, WHITE, F_XB)
    return img


MAT_CELIK = yakit.REAKTOR_CELIK.but(rough=0.78) if hasattr(yakit.REAKTOR_CELIK, "but") else None


def mat_kap(S, T, **kw):
    """yakit.vessel, PARLAMA YOK icin daha mat celikle (kubbe ve kabukta gunes lekesi olmaz)."""
    old = yakit.REAKTOR_CELIK
    yakit.REAKTOR_CELIK = MAT_CELIK
    try:
        yakit.vessel(S, T, **kw)
    finally:
        yakit.REAKTOR_CELIK = old


def s3_kacis(v, u):
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.8, 0.5, 0.25))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env = 0.75, 0.5
    S.exposure = 1.0
    S.shadow_box = ((0, 4, 0), 7.0)
    mat_kap(S, TRS((0, 0, 0)), cut=1.0, head=True)
    yakit.core(S, TRS((0, 1.6, 0)), lod=1, glow=0.06)
    kontrol.kalkan(S, np.eye(4), cut=1.0)
    S.add(BOX, TRS((0, -2.65, 0), s=(30, 0.1, 30)), Mat(srgb((92, 92, 90)), 0.95, 0.0, pat="beton", scale=0.4))
    S.light((0, 3.0, 2.5), 3.0, (0.5, 0.8, 1.0), 0.6)
    # kacan notronlar: cekirdekten disari, betonda sonen izler
    rng = np.random.default_rng(5)
    for i in range(7):
        ang = rng.uniform(-1.2, 1.2) + math.pi / 2
        y = rng.uniform(2.0, 5.0)
        t0 = 1.0 + i * 1.3
        k = clamp01((v - t0) / 1.6)
        if k <= 0:
            continue
        a = np.array([0.0, y, 0.0])
        r = 0.5 + k * 4.0
        b = np.array([math.cos(ang) * r, y + (k * 0.3), math.sin(ang) * r])
        stop = r >= 4.2
        trail_line(S, a + (b - a) * 0.6, b, 12, (0.4, 0.9, 1.0), 0.06, 0.8 * (1 - fade(v, t0 + 2.5, t0 + 3.2)))
        if k >= 1:
            S.particle(tuple(b), 0.25, (1.0, 0.25, 0.15, 0.9 * (1 - fade(v, t0 + 1.6, t0 + 2.6))), add=True)
    cam = path(v, [(0, (5.0, 13.0, 17.0), (0, 3.6, 0), 40), (14, (8.0, 10.0, 17.5), (0, 3.4, 0), 42)], aperture=0.12)
    img = ciz(S, cam, u)
    cardl(img, ["1 · Kaçar → beton kalkan"], 560, 150, win(u, S3["kacis"] + 0.5, S3["ikinci"] + 0.2), 50)
    label(img, "Büyük reaktör → daha az kaçış", 560, 250, win(u, S3["buyuk"] + 0.6, S3["ikinci"] + 0.2), 40, CYAN, F_SB)
    x, y = proj(cam, (3.7, 6.6, 3.0))
    label(img, "beton kalkan", x, y, win(u, S3["kacis"] + 3.0, S3["ikinci"] + 0.2), 34, WHITE, F_SB)
    x, y = proj(cam, (0.0, 9.9, 1.6))
    label(img, "reaktör kabı", x, y, win(u, S3["kacis"] + 3.5, S3["ikinci"] + 0.2), 34, WHITE, F_SB)
    return img


def s3_zehir(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.8, 0), 0.6)
    S.shadow_bias = 0.0006
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0.217, 0), (0, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    kontrol.rcca(S, np.eye(4), ins=0.18)
    # notron gelir, bir absorbana carpar ve soner
    off = -8 * yakit.PITCH
    tgt = np.array([off + 5 * yakit.PITCH, 3.74, off + 8 * yakit.PITCH])
    st = np.array([0.35, 3.95, 0.25])
    k = clamp01((v - 1.0) / 2.2)
    p = st + (tgt - st) * k
    if k < 1:
        atom.neutron(S, p, 0.005, glow=1.5, trail=[st + (tgt - st) * max(0, k - 0.02 * i) for i in range(1, 20)])
    else:
        S.particle(tuple(tgt), 0.03, (1.0, 0.3, 0.15, 0.9 * (1 - fade(v, 3.4, 4.6))), add=True)
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=30, size=0.002, speed=0.04)
    S.light((0.3, 4.4, 0.5), 0.9, (0.6, 0.9, 1.0), 3.0)
    cam = path(v, [(0, (0.4, 4.2, 0.48), (0, 3.85, 0), 40), (16, (0.32, 4.05, 0.4), (0, 3.82, 0), 38)], near=0.01, aperture=0.45)
    img = ciz(S, cam, u)
    cardl(img, ["2 · Yutulur → nötron zehirleri"], 560, 150, win(u, S3["ikinci"] + 0.4, S3["ucuncu"] + 0.2), 50)
    lst = ["Kontrol çubukları", "Çözünmüş bor", "Fisyon ürünleri", "Yapı malzemesi", "U-238 (bölünmediğinde)"]
    for i, it in enumerate(lst):
        label(img, it, 1500, 330 + i * 72, win(u, S3["kurul"] + 1.5 + i * 1.1, S3["ucuncu"] + 0.2), 42, (WHITE, CYAN, AMBER, WHITE, MUTED)[i], F_SB)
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


def su_molekulleri(S, heat=0.0, spread=0.0):
    O = Mat(srgb((220, 60, 60)), 0.3, emi=(0.08 + 0.25 * heat, 0.01 + 0.04 * heat, 0.01))
    Hm = Mat(srgb((235, 235, 240)), 0.3, emi=(0.04 + 0.1 * heat, 0.04 + 0.05 * heat, 0.05))
    ang = math.radians(104.5) / 2
    for i, (c, R) in enumerate(WM):
        cc = c * (1 + spread) + np.array([math.sin(i * 1.7) * 0.2, math.cos(i * 2.3) * 0.2, 0]) * heat
        S.add(SPH, TRS(tuple(cc), s=0.9), O)
        for sgn in (-1, 1):
            d = R @ np.array([math.sin(sgn * ang), math.cos(ang), 0]) * 1.05
            S.add(SPH, TRS(tuple(cc + d), s=0.55), Hm)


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


def s3_yavas(v, u):
    S = Sahne()
    atom_ortami(S)
    su_molekulleri(S)
    Lk = max(6.0, S3["yutar"] - S3["ucuncu"] - 1.0)
    tk, pts = yavas_yol(Lk)
    pos, i = yol_konum(tk, pts, v)
    end = pts[-1]
    uc = atom.get("U235")
    cU = end + np.array([3.5, 0.0, 0.0])
    split = fade(u, S3["yutar"] + 0.6, S3["yutar"] + 1.2)
    if split < 1:
        atom.draw(S, uc.P, uc.isp, tuple(cU), 0.22, R=ry(u * 0.2))
    if v < Lk + 1.0:
        tr = [yol_konum(tk, pts, v - k * 0.04)[0] for k in range(1, 18)]
        if v > Lk:
            pos = end + (cU - end) * clamp01(v - Lk)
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
    ncount = min(int(np.searchsorted(tk, v)), 19)
    label(img, ("çarpışma: %d" % max(ncount - 1, 0)) if ncount < 19 else "≈ 19 çarpışma", 1560, 140, fade(v, 0.5, 1.2) * (1 - fade(u, S3["sabit"] - 0.8, S3["sabit"])), 54, AMBER, F_XB)
    cardl(img, ["3 · Yavaşlar → yeni fisyon"], 560, 150, win(u, S3["ucuncu"] + 0.4, S3["yansit"] + 0.2), 50)
    cardl(img, ["Su: yavaşlatır + geri yansıtır"], 560, 150, win(u, S3["yansit"] + 0.4, S3["yutar"] + 0.2), 48, amber=True)
    label(img, "Yeni bir kuşak", 960, 860, fade(u, S3["yutar"] + 1.6, S3["yutar"] + 2.4), 60, WHITE, F_XB)
    return img


def s3_ozet(v, u):
    """kesitli kap onunde, uc yol karti; sonra operatorun ayarlayabildigi iki zehir."""
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.4, cscale=10)
    S.shadow_box = ((0, 3.8, 0), 0.6)
    S.shadow_bias = 0.0006
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0.217, 0), (0, -0.217), (-0.217, -0.217), (0.217, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    kontrol.rcca(S, np.eye(4), ins=0.1 + 0.05 * math.sin(u * 0.4))
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=30, size=0.002, speed=0.04)
    S.light((0.3, 4.4, 0.5), 0.9, (0.6, 0.9, 1.0), 3.0)
    cam = path(v, [(0, (0.62, 4.6, 0.75), (0, 3.85, 0), 42), (25, (0.5, 4.45, 0.62), (0, 3.85, 0), 40)], near=0.01, aperture=0.4)
    img = ciz(S, cam, u)
    img = dim(img, 0.45)
    a = win(u, S3["sabit"] + 0.3, S3["operator"] + 0.3)
    for i, (t, c) in enumerate((("kaçar", (255, 120, 100)), ("yutulur", WHITE), ("böler", AMBER))):
        label(img, t, 560 + i * 400, 480, a * fade(u, S3["sabit"] + 0.3 + i * 0.6, S3["sabit"] + 0.9 + i * 0.6), 70, c, F_XB)
    label(img, "→ k", 960, 620, a * fade(u, S3["ka"] - 0.2, S3["ka"] + 0.6), 90, CYAN, F_XB)
    b = fade(u, S3["operator"] + 0.3, S3["operator"] + 1.0)
    label(img, "Operatör değiştiremez: yapı malzemesi, U-238, fisyon ürünleri", 960, 420, b * (1 - fade(u, S3["iki"] + 0.2, S3["iki"] + 0.8)), 40, MUTED, F_SB, 1700)
    cardl(img, ["Operatörün ayarlayabildiği:", "kontrol çubukları ve bor"], 960, 520, fade(u, S3["iki"] + 0.5, S3["iki"] + 1.2), 54, amber=True)
    return img


def scene3(t, u):
    return shots(u, [(-2, s3_dogum), (S3["kacis"] - 0.3, s3_kacis), (S3["ikinci"] - 0.2, s3_zehir), (S3["ucuncu"] - 0.2, s3_yavas),
                     (S3["sabit"] - 0.3, s3_ozet)], xf=1.0)


# ================================================================= SAHNE 4
D4 = DURS[3]
S4 = dict(nrc=at(3, "Nükleer Düzenleme Kurulu kontrol"), kural=at(3, "Kural basit"), cekilir=at(3, "Çubuklar çekilirse"),
          pwr=at(3, "Basınçlı su reaktöründe çubuklar"), bwr=at(3, "Kaynar su reaktöründe ise"), crdm=at(3, "Basınçlı su reaktörünün kapağının"),
          reak=at(3, "Kurul, bir reaktörün"), arti=at(3, "Artı reaktivite"), eksi=at(3, "Eksi reaktivite"),
          ust=at(3, "Kurulun tanımına göre"), gaz=at(3, "Yani sürücü"), bor=at(3, "Bir de yavaş ayar"))


def s4_yol(v, u):
    cx = car_x(u)
    cam = Cam((cx - 3.5, 1.5, ROAD_Z + 6.0), (cx + 2.0, 1.0, ROAD_Z), fov=44, far=8000, aperture=0.18)
    S, cam = santral_gece(u, cam, carx=cx)
    img = ciz(S, cam, u)
    label(img, "gaz ve fren → kontrol çubukları", 960, 140, fade(v, 1.0, 2.0), 54, WHITE, F_B, 1600)
    return img


def ins_kural(u):
    """kural bolumunde cubuk girisi (m): once iner, sonra cikar."""
    a = fade(u, S4["kural"] + 1.0, S4["kural"] + 4.0)
    b = fade(u, S4["cekilir"] + 0.3, S4["cekilir"] + 3.3)
    return 0.05 + 0.55 * a - 0.5 * b


def s4_kume(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.6, 0), 0.8)
    S.shadow_bias = 0.0006
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0.217, 0), (0, -0.217), (-0.217, -0.217), (0.217, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    ins = ins_kural(u)
    kontrol.rcca(S, np.eye(4), ins=ins)
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=30, size=0.002, speed=0.04)
    S.light((0.3, 4.6, 0.5), 0.9, (0.6, 0.9, 1.0), 3.0)
    cam = path(u, [(S4["nrc"], (0.5, 4.5, 0.6), (0, 3.95, 0), 40), (S4["kural"] + 1, (0.62, 4.2, 0.8), (0, 3.75, 0), 42),
                   (S4["pwr"], (0.5, 4.1, 0.65), (0, 3.75, 0), 42)], near=0.01, aperture=0.4)
    img = ciz(S, cam, u)
    cardl(img, ["Kontrol çubuğu: hafniyum, bor…"], 560, 150, win(u, S4["nrc"] + 0.8, S4["kural"] + 0.2), 50)
    label(img, "nötron yutar → yeni fisyon olmaz", 560, 250, win(u, S4["nrc"] + 4.0, S4["kural"] + 0.2), 40, CYAN, F_SB, 900)
    a = win(u, S4["kural"] + 0.5, S4["pwr"] + 0.3)
    p = 1.0 - (ins - 0.05) / 0.55 * 0.7
    guc_cubugu(img, 1700, 280, 420, 0.25 + 0.6 * p, a)
    label(img, "İçeri → daha az nötron → güç düşer", 760, 150, a * (1 - fade(u, S4["cekilir"] + 0.2, S4["cekilir"] + 0.8)), 46, WHITE, F_B, 1300)
    label(img, "Dışarı → daha çok nötron → güç artar", 760, 150, a * fade(u, S4["cekilir"] + 0.4, S4["cekilir"] + 1.0), 46, AMBER, F_B, 1300)
    return img


def s4_kab(v, u):
    """kesitli reaktor kabi: kapak ustunde surucu mekanizmalari; cubuklar ustten (PWR); BWR notu."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.8, 0.5, 0.25))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env = 0.75, 0.5
    S.exposure = 1.0
    S.shadow_box = ((0, 6, 0), 8.0)
    mat_kap(S, TRS((0, 0, 0)), cut=1.0, head=True)
    kontrol.crdm(S, np.eye(4))
    yakit.core(S, TRS((0, 1.6, 0)), lod=1, glow=0.04)
    # ust kilavuz yapisi icinde surucu milleri (sade)
    for (x, z) in yakit.core_positions(0.36)[::7]:
        if x * x + z * z < 1.6 ** 2 and z > -0.2:
            S.add(CYL_LO, TRS((x, 7.3, z), s=(0.012, 3.0, 0.012)), kontrol.ORUMCEK)
    S.add(BOX, TRS((0, -2.65, 0), s=(30, 0.1, 30)), Mat(srgb((92, 92, 90)), 0.95, 0.0, pat="beton", scale=0.4))
    S.light((0, 4.0, 2.5), 3.0, (0.5, 0.8, 1.0), 1.0)
    cam = path(u, [(S4["pwr"], (5.5, 7.5, 10.5), (0, 5.0, 0), 42), (S4["crdm"], (4.0, 12.5, 8.0), (0, 10.5, 0), 40),
                   (S4["reak"] + 0.5, (3.0, 14.0, 6.5), (0, 11.5, 0), 38)], aperture=0.15)
    img = ciz(S, cam, u)
    cardl(img, ["PWR: üstten · BWR: alttan"], 560, 150, win(u, S4["pwr"] + 0.6, S4["crdm"] + 0.2), 50)
    x, y = proj(cam, (1.2, 13.3, 0.6))
    label(img, "Kontrol çubuğu sürücü mekanizması", x, y - 60, win(u, S4["crdm"] + 0.8, S4["reak"] + 0.4), 38, AMBER, F_B, 900)
    return img


def s4_reaktivite(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.6, 0), 0.8)
    S.shadow_bias = 0.0006
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0.217, 0), (0, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    a_ = fade(u, S4["arti"] + 0.5, S4["arti"] + 3.0)
    b_ = fade(u, S4["eksi"] + 0.3, S4["eksi"] + 3.0)
    ins = 0.35 - 0.2 * a_ + 0.25 * b_
    kontrol.rcca(S, np.eye(4), ins=ins)
    bor = fade(u, S4["bor"] + 0.5, S4["bor"] + 3.0)
    if bor > 0:
        rng = np.random.default_rng(21)
        for i in range(160):
            p = rng.uniform([-0.3, 3.6, -0.3], [0.3, 4.3, 0.3])
            p[1] = 3.6 + (p[1] - 3.6 + u * 0.01 * (1 + i % 3)) % 0.7
            S.particle(tuple(p), 0.004, (0.85, 0.9, 1.0, 0.45 * bor), kind=0, add=True)
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=24, size=0.002, speed=0.04)
    S.light((0.3, 4.6, 0.5), 0.9, (0.6, 0.9, 1.0), 3.0)
    cam = path(v, [(0, (-0.55, 4.25, 0.7), (0, 3.8, 0), 42), (30, (-0.45, 4.1, 0.85), (0, 3.75, 0), 40)], near=0.01, aperture=0.4)
    img = ciz(S, cam, u)
    cardl(img, ["Reaktivite: kritiklikten uzaklaşma"], 960, 150, win(u, S4["reak"] + 0.6, S4["ust"] + 0.2), 52)
    label(img, "+ reaktivite → güç artar", 620, 300, win(u, S4["arti"] + 0.5, S4["ust"] + 0.2), 46, AMBER, F_B)
    label(img, "− reaktivite → güç düşer", 1300, 300, win(u, S4["eksi"] + 0.3, S4["ust"] + 0.2), 46, CYAN, F_B)
    cardl(img, ["Gücü artırmak = kısa süre kritik üstü"], 960, 150, win(u, S4["ust"] + 0.4, S4["bor"] + 0.2), 52, amber=True)
    gosterge(img, 1650, 800, 130, 0.45 + 0.12 * fade(u, S4["gaz"] + 0.5, S4["gaz"] + 4.0), win(u, S4["gaz"], S4["bor"] + 0.2), "HIZ")
    cardl(img, ["PWR: suda çözünmüş bor"], 960, 150, fade(u, S4["bor"] + 0.6, S4["bor"] + 1.3), 52)
    label(img, "yavaş ayar", 960, 245, fade(u, S4["bor"] + 1.6, S4["bor"] + 2.3), 40, CYAN, F_SB)
    return img


def scene4(t, u):
    return shots(u, [(-2, s4_yol), (S4["nrc"] - 0.3, s4_kume), (S4["pwr"] - 0.2, s4_kab), (S4["reak"] - 0.2, s4_reaktivite)], xf=1.0)


# ================================================================= SAHNE 5
D5 = DURS[4]
S5 = dict(gecen=at(4, "Geçen bölümde gördük"), yuzde=at(4, "Enerji Bakanlığı'nın el kitabına göre fisyon"), anlik=at(4, "Bunlara anlık"),
          grup=at(4, "Ama küçük bir grup"), oncul=at(4, "El kitabı bu parçalara"), u235=at(4, "Uranyum iki yüz otuz beşte"),
          onbin=at(4, "Yani her on bin"), kesir=at(4, "Bu nötronlar, öncüllerin"), ort=at(4, "Ortalama gecikme"),
          hesap=at(4, "Şimdi hesap"), gecikmeli=at(4, "Gecikmeli nötronlar hesaba"), kat=at(4, "Bu, yaklaşık bin altı yüz"),
          olsaydi=at(4, "El kitabına göre yalnızca anlık"), sicrama=at(4, "El kitabına göre artı reaktivite"),
          arac=at(4, "Araç benzetmesine"), sinir=at(4, "El kitabı bir sınırı"), anlikkr=at(4, "Buna anlık kritik"),
          dolar=at(4, "Bu sınır o kadar"))

_BR = None


def br87():
    global _BR
    if _BR is None:
        _BR = atom.Cekirdek(35, 52, 12)
    return _BR


def s5_fisyon(v, u):
    S = Sahne()
    atom_ortami(S)
    rb, cs = atom.get("RB93"), atom.get("CS140")
    k = sm(v / 3.0)
    gap = 6 + 10 * k
    atom.draw(S, rb.P, rb.isp, (-gap, 0, 0), 0.6, R=ry(u * 0.3))
    atom.draw(S, cs.P, cs.isp, (gap * 1.1, 0, 0), 0.6, R=ry(-u * 0.25))
    for j, d in enumerate([(0.2, 1, 0.3), (0.1, -0.9, 0.6), (-0.3, 0.3, -1)]):
        p = np.array(d) * (4 + 30 * k)
        atom.neutron(S, p, 0.6, glow=1.3, trail=[p * (1 - 0.05 * i) for i in range(1, 14)])
        trail_line(S, np.array(d) * 4, p, 20, (0.35, 0.9, 1.0), 0.35, 0.5)
    if v < 2.5:
        S.particle((0, 0, 0), 4 + 40 * k, (0.75, 0.85, 1.0, 0.5 * (1 - k)), add=True)
    atom.dust(S, u, n=160, R=50, a=0.18)
    cam = path(v, [(0, (0, 6, 40), (0, 0, 0), 42), (25, (3, 9, 52), (2, 0, 0), 44)], aperture=0.2)
    img = ciz(S, cam, u)
    cardl(img, ["Anlık nötronlar: > %99"], 960, 150, win(u, S5["yuzde"] + 1.0, S5["grup"] + 0.2), 54, amber=True)
    label(img, "≈ 10⁻¹³ s içinde", 960, 250, win(u, S5["gecen"] + 1.0, S5["grup"] + 0.2), 48, CYAN, F_B)
    return img


def s5_oncul(v, u):
    """bir parca amber parlar (gecikmeli notron oncusu, Br-87): bekler, beta bozunur, gec bir notron firlatir."""
    S = Sahne()
    atom_ortami(S)
    br = br87()
    c = np.array([0.0, 0.0, 0.0])
    tb = S5["u235"] - S5["grup"] - 2.5          # beta anı (sahne icinde)
    glow = 0.6 + 0.3 * math.sin(u * 2.0)
    atom.draw(S, br.P, br.isp, tuple(c), 0.7, R=ry(u * 0.2) @ rx(0.3), glow=0.0)
    S.particle(tuple(c), 9.0, (1.0, 0.6, 0.2, 0.18 * glow), add=True)
    if v > tb:
        q = v - tb
        if q < 1.0:
            trail_line(S, c, c + np.array([-10, 7, 2]) * q, 18, (0.6, 0.8, 1.0), 0.4, 0.9 * (1 - q))
        if q > 0.6:
            k = (q - 0.6) * 6
            p = c + norm((1.0, 0.25, 0.3)) * (5 + k)
            atom.neutron(S, p, 0.6, glow=1.4, trail=[c + norm((1.0, 0.25, 0.3)) * (5 + max(0, k - 0.5 * i)) for i in range(1, 14)])
    atom.dust(S, u, n=140, R=40, a=0.16)
    cam = path(v, [(0, (0, 4, 22), (0, 0, 0), 40), (20, (5, 3, 26), (2, 0, 0), 42)], aperture=0.25)
    img = ciz(S, cam, u)
    cardl(img, ["Gecikmeli nötron öncülü: ör. Br-87"], 960, 150, win(u, S5["oncul"] + 0.6, S5["u235"] + 0.4), 52, amber=True)
    t_cnt = max(0.0, v - 0.5)
    label(img, "beta bozunması → nötron" if v > tb else "bekliyor…", 960, 880, win(v, 1.0, tb + 3.0), 46, WHITE if v > tb else MUTED, F_SB)
    return img


_GRID = None


def s5_tabaka(v, u):
    global _GRID
    S = Sahne()
    atom_ortami(S)
    if _GRID is None:
        g = (np.arange(100) - 49.5) * 0.4
        X, Z = np.meshgrid(g, g)
        _GRID = (np.stack([X.ravel(), np.zeros(10000), Z.ravel()], 1), set(int(i) for i in np.random.default_rng(65).choice(10000, 65, replace=False)))
    P, am = _GRID
    hl = fade(u, S5["onbin"] + 0.3, S5["onbin"] + 2.0)
    for i in range(10000):
        p = P[i]
        if i in am:
            S.particle(tuple(p + np.array([0, 0.05, 0])), 0.42 + 0.25 * hl, (1.0, 0.62, 0.22, 0.55 + 0.4 * hl), add=True)
        else:
            S.particle(tuple(p), 0.26, (0.45, 0.6, 0.85, 0.35), add=True)
    atom.dust(S, u, n=80, R=40, a=0.12)
    cam = path(v, [(0, (0, 30, 28), (0, 0, 0), 42), (30, (6, 22, 22), (0, 0, 0), 46)], aperture=0.1, far=500)
    img = ciz(S, cam, u)
    cardl(img, ["U-235: %0,65 gecikmeli"], 960, 140, win(u, S5["u235"] + 0.4, S5["hesap"] + 0.2), 56, amber=True)
    label(img, "10.000 nötrondan 65'i", 960, 240, win(u, S5["onbin"] + 0.4, S5["hesap"] + 0.2), 48, WHITE, F_B)
    label(img, "Gecikme: saniyenin kesirlerinden ≈ 1 dakikaya", 960, 900, win(u, S5["kesir"] + 0.5, S5["hesap"] + 0.2), 42, CYAN, F_SB, 1700)
    label(img, "ortalama 12,5 s", 960, 970, win(u, S5["ort"] + 0.3, S5["hesap"] + 0.2), 48, AMBER, F_XB)
    return img


def m_egri(n):
    """guc egrisi (anlik sicrama, sonra yavas artis) icin tup; n nokta."""
    xs = np.linspace(0, 1, 160)[:max(2, n)]
    pts = []
    for x in xs:
        t = x * 10
        if t < 2:
            p = 1.0
        else:
            p = 1.0 + 0.25 * (1 - math.exp(-(t - 2) / 0.06)) + 0.25 * (math.exp((t - 2) / 6.0) - 1)
        pts.append((x * 16 - 8, p * 3.0 - 4.5, 0.0))
    return m_tube(pts, 0.09, 10)


def s5_zaman(v, u):
    S = Sahne()
    atom_ortami(S)
    egri = u >= S5["sicrama"] - 0.3
    if not egri:
        a = fade(u, S5["hesap"] + 2.0, S5["hesap"] + 3.0)
        b = fade(u, S5["gecikmeli"] + 0.5, S5["gecikmeli"] + 3.0)
        S.add(BOX, TRS((-8 + 0.005, 2.0, 0), s=(0.0098 + 0.0, 0.5, 0.5)), Mat((0.5, 0.8, 1.0), 0.4, emi=(0.6 * a, 1.2 * a, 2.0 * a)))
        S.particle((-8, 2.0, 0), 0.3, (0.4, 0.8, 1.0, 0.8 * a), add=True)
        L = 16.0 * b
        if L > 0.01:
            S.add(BOX, TRS((-8 + L / 2, -1.5, 0), s=(L, 0.5, 0.5)), Mat((1.0, 0.65, 0.25), 0.4, emi=(1.6, 0.8, 0.2)))
        for i in range(17):
            S.add(BOX, TRS((-8 + i, -2.4, 0), s=(0.03, 0.25, 0.03)), Mat((0.5, 0.7, 0.9), 0.4, emi=(0.2, 0.4, 0.7)))
    else:
        n = int(clamp01((u - S5["sicrama"]) / 9.0) * 159) + 2
        S.add(("egri_%d" % n, lambda n=n: m_egri(n)), np.eye(4), Mat((1.0, 0.65, 0.25), 0.4, emi=(1.6, 0.8, 0.2)))
        S.add(BOX, TRS((0, -4.6, 0), s=(16.4, 0.05, 0.05)), Mat((0.5, 0.7, 0.9), 0.4, emi=(0.2, 0.4, 0.7)))
        S.add(BOX, TRS((-8.2, -1.5, 0), s=(0.05, 6.2, 0.05)), Mat((0.5, 0.7, 0.9), 0.4, emi=(0.2, 0.4, 0.7)))
    atom.dust(S, u, n=100, R=40, a=0.14)
    cam = Cam((0, 0.3, 21), (0, -0.4, 0), fov=40, aperture=0.1)
    img = ciz(S, cam, u)
    if not egri:
        label(img, "Yalnız anlık: 5 × 10⁻⁵ s", 960, 330, fade(u, S5["hesap"] + 2.2, S5["hesap"] + 3.0) * (1 - fade(u, S5["olsaydi"] + 0.3, S5["olsaydi"] + 1.0)), 50, CYAN, F_B)
        label(img, "Gecikmeli dahil: ≈ 0,08 s", 960, 820, fade(u, S5["gecikmeli"] + 1.0, S5["gecikmeli"] + 2.0) * (1 - fade(u, S5["olsaydi"] + 0.3, S5["olsaydi"] + 1.0)), 50, AMBER, F_B)
        label(img, "≈ 1.600 kat", 960, 150, win(u, S5["kat"] + 0.2, S5["olsaydi"] + 1.0), 84, WHITE, F_XB)
        cardl(img, ["Yalnız anlık nötronlarla", "kontrol mümkün olmazdı"], 960, 560, fade(u, S5["olsaydi"] + 0.8, S5["olsaydi"] + 1.6), 52, amber=True)
    else:
        label(img, "anlık sıçrama", 760, 470, fade(u, S5["sicrama"] + 2.5, S5["sicrama"] + 3.5), 42, CYAN, F_B)
        label(img, "sonra yavaş artış", 1380, 330, fade(u, S5["sicrama"] + 5.5, S5["sicrama"] + 6.5), 42, AMBER, F_B)
        label(img, "GÜÇ", 300, 300, fade(u, S5["sicrama"], S5["sicrama"] + 1.0), 34, MUTED, F_SB)
        label(img, "ZAMAN", 1680, 900, fade(u, S5["sicrama"], S5["sicrama"] + 1.0), 34, MUTED, F_SB)
    return img


def s5_arac(v, u):
    t0 = S5["arac"]
    cx = car_x(u - t0 + 4, v=7.0, acc=0.8, t_acc=5.5)
    cam = Cam((cx - 6.0, 2.2, ROAD_Z + 9.0), (cx + 3.0, 1.0, ROAD_Z), fov=44, far=8000, aperture=0.15)
    S, cam = santral_gece(u, cam, carx=cx)
    img = ciz(S, cam, u)
    sp = 0.45 + 0.25 * fade(v, 1.5, 9.0)
    gosterge(img, 1620, 800, 130, sp, fade(v, 0.6, 1.4), "HIZ")
    label(img, "yavaş yavaş hızlanır", 960, 140, fade(v, 1.0, 2.0), 54, WHITE, F_B)
    return img


def s5_sinir(v, u):
    S = Sahne()
    atom_ortami(S)
    uc = atom.get("U235")
    atom.draw(S, uc.P, uc.isp, (0, 0, 0), 0.5, R=ry(u * 0.15))
    S.particle((0, 0, 0), 9, (1.0, 0.55, 0.3, 0.12), add=True)
    for j in range(6):
        ph = (u * 0.15 + j / 6) % 1.0
        d = norm((math.cos(j * 1.1), math.sin(j * 1.7) * 0.6, math.sin(j * 1.1)))
        p = np.array(d) * (5 + ph * 20)
        atom.neutron(S, p, 0.5, glow=1.2, trail=[np.array(d) * (5 + max(0, ph * 20 - 0.6 * i)) for i in range(1, 10)])
    atom.dust(S, u, n=120, R=40, a=0.15)
    cam = path(v, [(0, (0, 5, 26), (0, 3.5, 0), 40), (30, (-6, 7, 28), (0, 3.5, 0), 42)], aperture=0.2)
    img = ciz(S, cam, u)
    img = dim(img, 0.35)
    cardl(img, ["Anlık kritik:", "+ reaktivite = gecikmeli nötron oranı"], 960, 190, fade(u, S5["sinir"] + 2.0, S5["sinir"] + 2.8), 50, amber=True)
    label(img, "yaklaşan reaktör hasar görebilir", 960, 330, fade(u, S5["anlikkr"] + 2.0, S5["anlikkr"] + 2.8), 44, (255, 140, 110), F_SB)
    cardl(img, ["1 dolar = gecikmeli nötron oranı"], 960, 860, fade(u, S5["dolar"] + 2.5, S5["dolar"] + 3.3), 50)
    return img


def scene5(t, u):
    return shots(u, [(-2, s5_fisyon), (S5["grup"] - 0.2, s5_oncul), (S5["u235"] - 0.2, s5_tabaka), (S5["hesap"] - 0.2, s5_zaman),
                     (S5["arac"] - 0.2, s5_arac), (S5["sinir"] - 0.2, s5_sinir)], xf=1.0)


# ================================================================= SAHNE 6
D6 = DURS[5]
S6 = dict(nrc=at(5, "Nükleer Düzenleme Kurulu'na göre soğutma"), daha=at(5, "Daha az yoğun"), soğur=at(5, "Su soğursa"),
          katsayi=at(5, "Kurul bunu suyun"), yokus=at(5, "Araç benzetmesinde"), bwr=at(5, "Kaynar su reaktöründe çekirdeğin"),
          pwr=at(5, "Basınçlı su reaktöründe ise"), sistem=at(5, "Kurula göre tesisin"), peki=at(5, "Peki bir şey"),
          skram=at(5, "Buna reaktör açması"), iki=at(5, "Kurula göre bu, iki"), zincir=at(5, "Zincir kırılır"),
          isi=at(5, "Ama ısı hemen"), bozun=at(5, "Kurula göre bu bozunma"))


def s6_su(v, u):
    S = Sahne()
    atom_ortami(S)
    heat = fade(u, S6["nrc"] + 1.0, S6["nrc"] + 4.0) * (1 - fade(u, S6["soğur"] + 0.3, S6["soğur"] + 2.5) * 0.9)
    su_molekulleri(S, heat=heat, spread=0.35 * heat)
    for j in range(6):
        ph = (u * 0.12 + j / 6) % 1.0
        y = (j - 2.5) * 1.6
        x = -18 + ph * 36
        wig = (1 - heat) * 1.2
        p = np.array([x, y + math.sin(x * 0.9 + j) * wig, math.cos(x * 0.7 + j) * wig])
        atom.neutron(S, p, 0.45, glow=1.3, trail=[np.array([x - 0.5 * i, y + math.sin((x - 0.5 * i) * 0.9 + j) * wig, math.cos((x - 0.5 * i) * 0.7 + j) * wig]) for i in range(1, 12)])
    atom.dust(S, u, n=120, R=40, a=0.15)
    cam = path(v, [(0, (0, 5, 30), (0, 0, 0), 44), (30, (3, 6, 33), (0, 0, 0), 46)], aperture=0.2)
    img = ciz(S, cam, u)
    chain = ["Su ısınır", "yoğunluk azalır", "yavaşlatma azalır", "güç düşer"]
    for i, c in enumerate(chain):
        label(img, c + ("  →" if i < 3 else ""), (300, 720, 1180, 1610)[i], 150, win(u, S6["nrc"] + 1.0 + i * 1.4, S6["katsayi"] + 0.2), 46, (AMBER, WHITE, WHITE, CYAN)[i], F_B, 420)
    cardl(img, ["Eksi sıcaklık katsayısı: kararlılık"], 960, 150, win(u, S6["katsayi"] + 0.5, S6["yokus"] + 0.2), 52, amber=True)
    return img


def s6_yokus(v, u):
    cx = car_x(u - S6["yokus"] + 12)
    cam = Cam((cx - 5.0, 1.8, ROAD_Z + 8.0), (cx + 3.0, 1.2, ROAD_Z), fov=44, far=8000, aperture=0.15, roll=-0.04 * fade(v, 1, 4))
    S, cam = santral_gece(u, cam, carx=cx)
    img = ciz(S, cam, u)
    label(img, "hız artınca yokuş dikleşir", 960, 140, fade(v, 0.8, 1.6), 54, WHITE, F_B)
    return img


def s6_bwr(v, u):
    S = Sahne()
    ortam_su(S, dens=0.9, caus=0.4, cscale=12)
    S.shadow = False
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0, -0.217), (-0.217, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=-1, grids=0)
    pwr = fade(u, S6["pwr"] + 0.2, S6["pwr"] + 1.5)
    n = int(220 * (1 - pwr)) + 6
    su_kabarcik(S, u, (-0.06, 3.0, -0.06), 0.32, n=n, size=0.0035, speed=0.3, seed=8, ymin=-0.1)
    S.light((0.3, 3.6, 0.6), 1.2, (0.6, 0.9, 1.0), 2.0)
    cam = path(v, [(0, (0.55, 3.4, 0.75), (0, 2.9, 0), 46), (20, (0.5, 3.1, 0.7), (0, 2.8, 0), 44)], near=0.01, aperture=0.3)
    img = ciz(S, cam, u)
    cardl(img, ["BWR: üstte buhar kabarcıkları"], 560, 150, win(u, S6["bwr"] + 0.4, S6["pwr"] + 0.6), 50)
    cardl(img, ["PWR: basınç kabarcığı önler"], 560, 150, win(u, S6["pwr"] + 0.8, S6["sistem"] + 0.2), 50, amber=True)
    return img


def s6_sistem(v, u):
    keys = [(0, (-200, 24, 170), (0, 30, -20), 40), (20, (-180, 30, 150), (0, 32, -20), 40)]
    S, cam = santral_gece(v, keys, carx=None)
    img = ciz(S, cam, u)
    cardl(img, ["Sistemler yakıtı hasar sınırının", "altında tutacak biçimde tasarlanır"], 960, 170, fade(v, 0.8, 1.6), 48)
    return img


def scram_ins(u):
    t0 = S6["iki"] + 0.6
    return 0.08 + (yakit.ROD_L * 0.9 - 0.08) * sm((u - t0) / 3.0) if u > t0 else 0.08


def s6_scram(v, u):
    S = Sahne()
    ortam_su(S, dens=0.8, caus=0.45, cscale=10)
    S.shadow_box = ((0, 3.0, 0), 1.6)
    S.shadow_bias = 0.0008
    yakit.assembly(S, np.eye(4), lod=-1)
    for (x, z) in [(-0.217, 0), (0.217, 0), (0, -0.217)]:
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    ins = scram_ins(u)
    kontrol.rcca(S, np.eye(4), ins=ins)
    su_kabarcik(S, u, (0, 3.9, 0), 0.35, n=24, size=0.002, speed=0.04)
    S.light((0.3, 4.6, 0.5), 1.2, (0.6, 0.9, 1.0), 3.0)
    cam = path(u, [(S6["peki"], (0.55, 4.25, 0.7), (0, 3.85, 0), 42), (S6["iki"] + 0.5, (0.6, 4.1, 0.85), (0, 3.7, 0), 44),
                   (S6["iki"] + 4.0, (0.75, 3.9, 1.1), (0, 3.55, 0), 46)], near=0.01, aperture=0.35)
    img = ciz(S, cam, u)
    t0 = S6["iki"] + 0.6
    k = clamp01((u - t0) / 3.0)
    guc_cubugu(img, 1720, 300, 420, 0.85 * (1 - 0.88 * sm(k * 1.3)), win(u, S6["peki"] + 1.0, S6["isi"] + 0.3))
    label(img, "SCRAM", 560, 150, win(u, S6["skram"] + 0.3, S6["isi"] + 0.3), 90, (255, 120, 100), F_XB)
    label(img, "çubuklar 2-4 saniyede içeride", 560, 250, win(u, S6["iki"] + 0.4, S6["isi"] + 0.3), 44, WHITE, F_B, 900)
    label(img, ("%.1f s" % (k * 3.0)).replace(".", ",") if u > t0 else "0,0 s", 560, 330, win(u, t0, S6["isi"] + 0.3), 50, AMBER, F_XB)
    return img


def s6_bozunma(v, u):
    keys = [(0, (-160, 30, 140), (0, 34, -10), 40), (20, (-150, 36, 120), (0, 34, -10), 40)]
    S, cam = santral_gece(v, keys, carx=None, steam=0.03)
    img = ciz(S, cam, u)
    cardl(img, ["Bozunma ısısı sürer → soğutma gerekir"], 960, 160, fade(v, 0.8, 1.6), 50, amber=True)
    return img


def scene6(t, u):
    return shots(u, [(-2, s6_su), (S6["yokus"] - 0.2, s6_yokus), (S6["bwr"] - 0.2, s6_bwr), (S6["sistem"] - 0.2, s6_sistem),
                     (S6["peki"] - 0.2, s6_scram), (S6["isi"] - 0.2, s6_bozunma)], xf=1.0)


# ================================================================= SAHNE 7
D7 = DURS[6]
S7 = dict(bir=at(6, "Bir: zincirin"), iki=at(6, "İki: nötronlar"), uc=at(6, "Üç: kontrol"), dort=at(6, "Dört:"), bes=at(6, "Beş:"),
          yakit=at(6, "Bütün bu hesap"), sonraki=at(6, "Bir sonraki bölümün"), sence=at(6, "Sence bir araçta"))
ITEMS = ["1 · k = 1: kritik, güç sabit", "2 · Kaçar · yutulur · böler", "3 · Kontrol çubukları ve bor",
         "4 · Gecikmeli nötronlar: yavaş değişim", "5 · Isınan su frenler · SCRAM"]


def s7_ozet(v, u):
    keys = [(0, (-240, 20, 220), (0, 34, -30), 40), (40, (-200, 30, 180), (0, 34, -30), 40)]
    cx = car_x(u + 5, x0=-110.0, v=5.0)
    S, cam = santral_gece(v, keys, carx=cx)
    img = ciz(S, cam, u)
    img = dim(img, fade(u, S7["bir"] - 1.0, S7["bir"]) * 0.8)
    ts = [S7["bir"], S7["iki"], S7["uc"], S7["dort"], S7["bes"]]
    for i, it in enumerate(ITEMS):
        a = fade(u, ts[i] - 0.2, ts[i] + 0.5)
        hl = win(u, ts[i] - 0.2, (ts[i + 1] if i < 4 else S7["yakit"]) + 0.2)
        label(img, it, 960, 300 + i * 105, a * (0.55 + 0.45 * hl), 52, AMBER if hl > 0.5 else WHITE, F_B, 1500)
    return img


def s7_pelet(v, u):
    S = Sahne()
    S.bg = (0.006, 0.014, 0.022)
    S.sun_dir = norm((0.6, 0.5, 0.8))
    S.sun_col = (2.2, 2.1, 2.0)
    S.sky_zen, S.sky_hor, S.gnd = (0.12, 0.2, 0.3), (0.12, 0.18, 0.26), (0.03, 0.04, 0.05)
    S.sun_disk = 0
    S.amb, S.env = 1.0, 1.0
    S.shadow_box = ((0, 0.12, 0), 0.16)
    S.shadow_bias = 0.0004
    S.fog = (2.0, 0.0, -100, 0.6)
    S.fog_col = (0.006, 0.03, 0.05)
    yakit.fuel_rod_cut(S, np.eye(4), n_pel=22, cut=0.5, glow=0.25)
    S.light((-0.03, 0.2, 0.05), 0.12, (0.7, 0.85, 1.0), 2.5)
    cam = path(v, [(0, (0.05, 0.25, 0.07), (0, 0.215, 0), 26), (14, (0.035, 0.13, 0.05), (0, 0.11, 0), 26)], near=0.002, aperture=0.25)
    img = ciz(S, cam, u)
    label(img, "Madenden peletlere?", 1380, 300, fade(u, S7["sonraki"] - 0.5, S7["sonraki"] + 0.4) * (1 - fade(u, S7["sence"] - 0.8, S7["sence"])), 54, AMBER, F_B)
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
    label(img, "BÖLÜM 4: YAKIT: MADENDEN", X, 285, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "PELETLERE · YAKINDA", X, 350, a * fade(q, 0.3, 0.9), 54, AMBER, F_XB, 900)
    label(img, "Uranyum reaktöre nasıl girer?", X, 425, a * fade(q, 0.5, 1.1), 36, WHITE, F_M, 900)
    cv2.line(img, (int((X - 300) * OL), int(490 * OL)), (int((X + 300) * OL), int(490 * OL)), tuple(int(c * 0.5 * a) for c in CYAN), max(2, int(2 * OL)), cv2.LINE_AA)
    label(img, "KAYNAKLAR", X, 555, a * fade(q, 0.8, 1.4), 38, CYAN, F_B)
    for i, r in enumerate(("ABD Enerji Bakanlığı (DOE)", "ABD Nükleer Düzenleme Kurulu (NRC)")):
        label(img, r, X, 620 + i * 56, a * fade(q, 1.0 + 0.2 * i, 1.6 + 0.2 * i), 34, WHITE, F_M, 900)
    label(img, "Soru: Bir araçta gecikmeli nötronların karşılığı ne?", X, 770, a * fade(q, 1.4, 2.0), 30, MUTED, F_SB, 900)
    blit(img, pill("ABONE OL", F_B, int(34 * OL), WHITE, AMBER, padx=int(34 * OL), pady=int(14 * OL), fill=(150, 40, 30), fill_a=0.9),
         X * OL, 860 * OL, op=a * fade(q, 2.0, 2.6), scale=1 + 0.04 * math.sin(u * 4) * fade(q, 3, 4))
    return img


def scene7(t, u):
    img = shots(u, [(-2, s7_ozet), (S7["yakit"] - 0.2, s7_pelet)], xf=1.0)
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


# Yazilar birikimden sonra keskin kalsin diye: sahne fonksiyonlari 3D + yaziyi birlikte uretir; birikimde
# alt ornekler ayni yaziyi icerdigi icin (yazilar zamana gore yavas degisir) keskinlik korunur.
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


# ----------------------------------------------------------------- aralik render (bulut dilim rutinleri)
VENC = os.environ.get("VENC", "-c:v libx264 -preset slow -crf 18 -maxrate 10M -bufsize 20M -profile:v high "
                              "-pix_fmt yuv420p -g 120").split()


def _worker(args):
    i0, i1, pth = args
    sys.path.insert(0, HERE)
    import importlib
    m = importlib.import_module("bolum03")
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
    cdir = os.path.join(os.environ.get("DILIM_DIR", os.path.join(WORK, "aralik_%06d_%06d" % (k0, k1))))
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
            f.write("file '%s'\n" % j[2])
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
