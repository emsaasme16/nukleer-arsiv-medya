#!/usr/bin/env python3
"""Gercekci 3D Short: Santralin cevresindeki iki daire ne? (santral-cevresindeki-iki-daire-ne.mp4), 1080x1920,
KALITE=2 (60 fps). 2026-12-05 gunluk Shorts gorevi; izleyici onerisi 2 ("kubbe de hasar gorurse ne olur?").

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/santral-cevresindeki-iki-daire-ne.words.json (kapanis bagli V1 kaydindan eklendi).
Kaynak: ABD NRC, "Backgrounder on Emergency Preparedness at Nuclear Power Plants"
(https://www.nrc.gov/reading-rm/doc-collections/fact-sheets/emerg-plan-prep-nuc-power.html):
- "The plume exposure pathway EPZ extends about 10 miles in radius around a plant. Its primary concern is the exposure
  of the public to, and the inhalation of, airborne radioactive contamination." (10 mi = 16,1 km)
- "The ingestion pathway EPZ extends about 50 miles in radius around a plant. Its primary concern is the ingestion of
  food and liquid that is contaminated by radioactivity." (50 mi = 80,5 km)
- "the release of radioactive material from a plant during a major incident would move with the wind, not in all
  directions surrounding the plant. The release would also expand and become less concentrated as it travels away"
- "Generally as a minimum, in the event of a General Emergency, a two-mile ring around the plant is evacuated, along
  with people living in the 5-mile zone directly downwind and slightly to either side of the projected path of the
  release. This "keyhole" pattern" (2 mi = 3,2 km; 5 mi = 8 km)
- "people living in the remainder of the 10-mile zone will most likely be advised to go indoors"
- "Each plant operator is required to exercise its emergency plan with offsite authorities at least once every two years"
Gorsel: santral dis planlari render_sogutma_kulesi_3d.dis_sahne (cevre_doldur ile); harita olcegi icin bu betikteki
genis arazi (tarla/orman/cayir yamalari, kasabalar, yollar, nehir, goller; 260 x 260 km) ve uzerine izdusurulen daireler;
sizinti: ruzgar yonunde ilerleyen, genisleyip seyrelen parcacik bulutu. Halka ve sektor olcekleri kaynaktaki millerden.
Kullanim: WORK=/tmp/ad KALITE=2 FPS=60 python3 render_acil_durum_bolgeleri_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import santral
import cevre as CV
from altyazi_kelime import Altyazi

NAME = "santral-cevresindeki-iki-daire-ne"
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0
WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(cizilir=zt("çizilir"), amerikan=zt("Amerikan"), ilk=zt("ilk"), on=zt("on"), buradaki=zt("Buradaki"),
         solumak=zt("solumak"), ikinci=zt("İkinci"), seksen=zt("seksen"), burada=zt("Burada"),
         kirlenmis=zt("kirlenmiş"), peki=zt("Peki"), herkes=zt("herkes"), hayir=zt("Hayır"), sizinti=zt("Sızıntı"),
         ruzgarla=zt("Rüzgarla"), uzak=zt("uzaklaştıkça"), bu=zt("Bu"), alarmda=zt("alarmda"), en_az=zt("en", 2),
         uc=zt("üç"), halka=zt("halka"), ruzgarin=zt("Rüzgarın"), sekiz=zt("sekiz"), haritada=zt("Haritada", 2),
         anahtar=zt("anahtar"), dairenin=zt("Dairenin"), iceride=zt("içeride"), plan=zt("plan"), iki=zt("iki", 2),
         tatbikat=zt("tatbikatta"), yani=zt("Yani"), kubbenin=zt("kubbenin"), onceden=zt("Önceden"),
         harita=zt("harita"), devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

VURGU = ["iki daire", "16 km", "solumak", "80 km", "su", "herkes", "", "yayılmaz", "seyrelir", "3 km'lik", "8 km'ye",
         "anahtar", "içeride", "2 yılda", "savunma", "harita", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na", ("on", "altı", "kilometre."): "16 km.",
                               ("seksen", "kilometre."): "80 km.", ("üç", "kilometrelik"): "3 km'lik",
                               ("sekiz", "kilometreye"): "8 km'ye", ("iki", "yılda"): "2 yılda",
                               ("Rüzgarla",): "Rüzgârla", ("Rüzgarın",): "Rüzgârın", ("seyre", "bilir."): "seyrelir.",
                               ("iki", "daire"): "iki daire"}, son=END0)

# ----------------------------------------------------------------- olcekler (kaynak: mil -> m)
MI = 1609.34
R_DUMAN = 10 * MI          # plume exposure pathway EPZ
R_GIDA = 50 * MI           # ingestion pathway EPZ
R_HALKA = 2 * MI           # genel acil durumda en az bosaltilan halka
R_ANAHTAR = 5 * MI         # ruzgar yonundeki bolge
YARI_ACI = math.radians(34)                     # "directly downwind and slightly to either side" (temsili genislik)
RUZGAR = np.array([math.sin(0.62), -math.cos(0.62)])   # xz: kuzeydogu (ekranda sag-ust)

# ----------------------------------------------------------------- genis arazi (harita olcegi, metre)
H_ZEMIN = Mat(srgb((40, 52, 34)), 1.0, 0.0)        # cit/yesil sinir (yamalar arasi)
PALET = {
    "orman": [Mat(srgb(c), 1.0, 0.0) for c in ((30, 46, 30), (34, 50, 32), (28, 42, 30))],
    "cayir": [Mat(srgb(c), 1.0, 0.0) for c in ((70, 88, 50), (78, 94, 52), (64, 82, 46))],
    "tarla": [Mat(srgb(c), 1.0, 0.0) for c in ((112, 100, 74), (126, 116, 82), (98, 90, 66), (132, 124, 90))],
    "ekin": [Mat(srgb(c), 1.0, 0.0) for c in ((96, 104, 58), (108, 112, 64))],
    "kasaba": [Mat(srgb(c), 1.0, 0.0) for c in ((104, 100, 96), (92, 90, 88))],
}
SU_H = Mat(srgb((30, 48, 66)), 0.85, 0.0)
YOL_H = Mat(srgb((88, 86, 84)), 1.0, 0.0)
KASABALAR = [(-21000, -9000, 2600), (14000, 23000, 2000), (36000, -40000, 3800), (-52000, 31000, 4200),
             (6000, -27000, 1500), (-30000, -58000, 3000), (63000, 12000, 3500), (-8000, 56000, 2600),
             (27000, 7000, 1300), (-44000, -22000, 1700), (88000, -70000, 4500), (-90000, 80000, 4000)]
GOLLER = [(-34000, 14000, 5200, 2600, 0.5), (48000, 30000, 3800, 2100, -0.4), (-62000, -46000, 6000, 3000, 0.2)]


def _nehir():
    pts = []
    for k in range(80):
        s = -130000 + k * 3300
        pts.append((s, 9000 * math.sin(s / 21000.0) + 4000 * math.sin(s / 7300.0 + 1.0) + 6000))
    return pts


NEHIR = _nehir()


def _tur(x, z):
    """hucre turu: kasaba > orman/cayir/tarla (gurultu)."""
    for (cx, cz, r) in KASABALAR:
        d = math.hypot(x - cx, z - cz)
        if d < r * (0.7 + 0.5 * CV.vnoise(x / 900.0, z / 900.0, 9)):
            return "kasaba"
    n = float(CV.fbm(x / 9000.0, z / 9000.0, 4, oct=4))
    m = float(CV.vnoise(x / 2500.0, z / 2500.0, 6))
    if n > 0.62:
        return "orman"
    if n > 0.55:
        return "cayir"
    return "ekin" if m > 0.62 else ("tarla" if m > 0.3 else "cayir")


def _quad(x0, z0, x1, z1, y):
    p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    return [(*p[i], 0.0, 1.0, 0.0) for i in (0, 2, 1, 0, 3, 2)]


_ARAZI = {}


def _parseller(rng, x0, z0, c, tur):
    """bir hucreyi duzensiz tarla parsellerine boler (orman/kasaba bolunmez)."""
    if tur in ("orman", "kasaba"):
        return [(x0, z0, x0 + c, z0 + c, tur)]
    out = []
    if rng.random() < 0.5:                                  # x yonunde seritler
        n = int(rng.integers(1, 4))
        cuts = np.sort(rng.uniform(0.15, 0.85, n - 1)) if n > 1 else []
        e = [0.0, *cuts, 1.0]
        for k in range(n):
            out.append((x0 + e[k] * c, z0, x0 + e[k + 1] * c, z0 + c, tur if k == 0 else _yan_tur(rng, tur)))
    else:
        n = int(rng.integers(1, 4))
        cuts = np.sort(rng.uniform(0.15, 0.85, n - 1)) if n > 1 else []
        e = [0.0, *cuts, 1.0]
        for k in range(n):
            out.append((x0, z0 + e[k] * c, x0 + c, z0 + e[k + 1] * c, tur if k == 0 else _yan_tur(rng, tur)))
    return out


def _yan_tur(rng, tur):
    return ["tarla", "ekin", "cayir"][int(rng.integers(3))] if rng.random() < 0.6 else tur


def _arazi():
    if _ARAZI:
        return _ARAZI
    rng = np.random.default_rng(11)
    groups = {}

    def ekle(x, z, c):
        tur = _tur(x, z)
        for (a0, b0, a1, b1, tt) in _parseller(rng, x - c / 2, z - c / 2, c, tur):
            k = (tt, int(rng.integers(len(PALET[tt]))))
            g = 0.0 if tt in ("orman", "kasaba") else min(10.0, c * 0.012)
            groups.setdefault(k, []).extend(_quad(a0 + g, b0 + g, a1 - g, b1 - g, 0.0))

    c = 700.0                                            # ic bolge: 700 m hucre, 1-3 parsel (+- 28 km)
    n = int(28000 / c)
    for i in range(-n, n):
        for j in range(-n, n):
            if abs(i * c + c / 2) < 900 and abs(j * c + c / 2) < 900:
                continue                                 # santral sahasi ayri
            ekle(i * c + c / 2, j * c + c / 2, c)
    c2 = 2800.0                                          # dis bolge (+- 134 km)
    m = int(134400 / c2)
    for i in range(-m, m):
        for j in range(-m, m):
            x, z = i * c2 + c2 / 2, j * c2 + c2 / 2
            if abs(x) < 28000 and abs(z) < 28000:
                continue
            ekle(x, z, c2)
    for k, tri in groups.items():
        arr = np.array(tri, np.float32)
        _ARAZI[k] = (("harita2_%s_%d" % k, lambda a=arr: a), PALET[k[0]][k[1]])

    def serit(pts, w, y):
        out = []
        for (a, b) in zip(pts[:-1], pts[1:]):
            a, b = np.array(a, float), np.array(b, float)
            d = b - a
            nrm = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-6) * w / 2
            q = [a + nrm, b + nrm, b - nrm, a - nrm]
            for i in (0, 2, 1, 0, 3, 2):
                out.append((q[i][0], y, q[i][1], 0.0, 1.0, 0.0))
        return out

    def kivrik(p, q, amp, seed):
        """p -> q arasinda gurultuyle kivrilan yol."""
        pts = []
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        nrm = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-6)
        for s in np.linspace(0, 1, 40):
            off = amp * math.sin(math.pi * s) * (float(CV.fbm(s * 3.0, seed, 5, oct=3)) - 0.5) * 2
            pts.append(tuple(p + d * s + nrm * off))
        return pts

    _ARAZI["nehir"] = (("harita2_nehir", lambda: np.array(serit(NEHIR, 380, 2.0), np.float32)), SU_H)
    yollar = []
    K = KASABALAR
    ciftler = [(0, 4), (0, 9), (4, 1), (1, 8), (8, 6), (5, 9), (2, 4), (3, 0), (7, 1), (6, 10), (3, 11), (5, 2)]
    for n_, (i, j) in enumerate(ciftler):
        yollar += serit(kivrik(K[i][:2], K[j][:2], 0.12 * math.hypot(K[i][0] - K[j][0], K[i][1] - K[j][1]), n_ * 3.7),
                        70, 3.0)
    yollar += serit(kivrik((0, 300), (27000 * 0.5, 7000 * 0.5 + 2600), 1500, 9.1) + kivrik((13500, 6100), K[8][:2], 800, 2.2),
                    60, 3.0)                                                         # santral giris yolu
    yollar += serit(kivrik((-134000, -15000), (134000, 26000), 9000, 4.4), 90, 3.0)  # otoyol
    _ARAZI["yol"] = (("harita2_yol", lambda a=np.array(yollar, np.float32): a), YOL_H)
    return _ARAZI


DISK = ("disk64", lambda: m_lathe([(0.0, 0.0), (1.0, 0.0)], 64))


def harita_sahne(t, cam, duman=0.0, duman_t0=0.0):
    S = Sahne()
    gunduz(S)
    S.sun_dir = norm((0.55, 0.6, 0.3))
    S.sun_col = (2.2, 2.05, 1.85)
    S.sky_zen = (0.10, 0.20, 0.46)
    S.sky_hor = (0.42, 0.50, 0.62)
    S.clouds = 0.0
    S.sun_disk = 0.0
    S.amb = 0.95
    S.exposure = 0.9
    S.bloom, S.bloom_th = 0.15, 3.0
    S.fog = (2.5e-6, 0.0, 0.0, 0.35)
    S.fog_col = (0.46, 0.54, 0.66)
    S.shadow = False
    S.ssao = 0.0
    S.add(BOX, TRS((0, -6, 0), s=(270000, 2, 270000)), H_ZEMIN)
    for k, (mesh, mat) in _arazi().items():
        S.add(mesh, np.eye(4), mat)
    for (cx, cz, a, b, r) in GOLLER:
        S.add(DISK, TRS((cx, 1.5, cz), ry(r), s=(a, 1, b)), SU_H)
    S.add(DISK, TRS((-330, 1.5, -120), s=(210, 1, 320)), SU_H)                         # santral sogutma golu
    # santral sahasi (kucuk olcekte gorunur: kubbe, kule, binalar, saha zemini)
    S.add(DISK, TRS((0, 0.5, 0), s=(900, 1, 900)), H_ZEMIN.but(col=srgb((58, 70, 44))))
    S.add(BOX, TRS((15, 0.6, 0), s=(300, 0.4, 220)), ZEMIN_MAT)
    santral.containment_pwr(S, np.eye(4))
    santral.building(S, TRS((52, 0, -2)), 58, 34, 38, santral.PANEL)
    santral.building(S, TRS((0, 0, -34)), 40, 22, 24, santral.PANEL_BEJ)
    Tt = TRS(sk.TOWER)
    S.add(sk.KULE, Tt @ TRS((0, 12.0, 0)), sk.KULE_BETON)
    if duman > 0:
        sizinti(S, t - duman_t0, duman)
    return ciz(S, cam, t)


def sizinti(S, u, a):
    """ruzgarla giden, genisleyip seyrelen sizinti bulutu (parcacik). u: baslangictan beri sn."""
    rng = np.random.default_rng(21)
    n = 900 if Q2 else 380
    L = min(1.0, 0.25 + u / 4.0) * 20000.0                 # bulutun ucu (m), zamanla uzar
    d3 = np.array([RUZGAR[0], 0.0, RUZGAR[1]])
    yan = np.array([-RUZGAR[1], 0.0, RUZGAR[0]])
    for k in range(n):
        ph = (k / n + u * 0.05) % 1.0
        s = ph * L
        w = 200 + 0.16 * s
        p = d3 * s + yan * rng.normal(0, 0.45) * w + np.array([0, 120 + 0.02 * s * rng.uniform(0.3, 1.0), 0])
        size = 260 + 0.13 * s
        al = a * 0.16 * (1 - ph) ** 2.6 * min(1.0, ph * 12)
        S.particle(tuple(p), size * (0.8 if Q2 else 1.0), (0.96, 0.9, 0.78, al), kind=1, seed=k * 0.37, rot=k * 1.3)


def hcam(dist, yaw, pitch, fov=40, tgt=(0, 0, 0)):
    """harita kamerasi: tgt cevresinde yaw (0: guneyden kuzeye bakar), pitch (yere gore egim)."""
    c = np.array(tgt, float)
    eye = c + np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)]) * dist
    return Cam(tuple(eye), tuple(c), fov=fov, near=max(20.0, dist * 0.01), far=max(400000.0, dist * 3))


def hyol(u, d0, d1, y0, y1, p0, p1, tgt0=(0, 0, 0), tgt1=None, dur=3.0, fov=40):
    k = sm(u / dur) * 0.7 + (u / dur) * 0.3
    tgt1 = tgt0 if tgt1 is None else tgt1
    tg = np.array(tgt0, float) * (1 - k) + np.array(tgt1, float) * k
    return hcam(d0 * (d1 / d0) ** k, y0 + (y1 - y0) * k, p0 + (p1 - p0) * k, fov, tuple(tg))


# ----------------------------------------------------------------- 2D izdusum: halka, alan, etiket
_CAM = {}


def _pts(cam, poly):
    out = []
    for (x, z) in poly:
        r = cam.project((x, 0.0, z))
        if r is None or r[2] <= 0:
            return None
        out.append((r[0], r[1]))
    return np.array(out, np.float32)


def daire_noktalari(R, k=1.0, n=240, a0=-math.pi / 2):
    m = max(2, int(n * k))
    return [(math.cos(a0 + 2 * math.pi * k * i / (m - 1)) * R, math.sin(a0 + 2 * math.pi * k * i / (m - 1)) * R)
            for i in range(m)]


def anahtar_noktalari(n=200):
    """3,2 km halka + ruzgar yonunde 8 km'lik dilim (anahtar deligi) sinir cizgisi."""
    phi = math.atan2(RUZGAR[1], RUZGAR[0])
    a1, a2 = phi - YARI_ACI, phi + YARI_ACI
    pts = []
    for i in range(n):                                           # buyuk dilimin yayi
        a = a1 + (a2 - a1) * i / (n - 1)
        pts.append((math.cos(a) * R_ANAHTAR, math.sin(a) * R_ANAHTAR))
    for i in range(n):                                           # halkanin geri kalani
        a = a2 + (2 * math.pi - (a2 - a1)) * i / (n - 1)
        pts.append((math.cos(a) * R_HALKA, math.sin(a) * R_HALKA))
    return pts


def dilim_noktalari(k=1.0, n=120):
    phi = math.atan2(RUZGAR[1], RUZGAR[0])
    R = R_HALKA + (R_ANAHTAR - R_HALKA) * k
    pts = [(0.0, 0.0)]
    for i in range(n):
        a = phi - YARI_ACI + 2 * YARI_ACI * i / (n - 1)
        pts.append((math.cos(a) * R, math.sin(a) * R))
    return pts


def cizgi(img, P, col, a, kal=6, kapali=False):
    if P is None or a <= 0.003:
        return
    lay = img.copy()
    q = (P * 4).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(lay, [q], kapali, (6, 12, 26), kal + 6, cv2.LINE_AA, shift=2)
    cv2.polylines(lay, [q], kapali, col, kal, cv2.LINE_AA, shift=2)
    img[:] = blend(img, lay, a)


def alan(img, P, col, a):
    if P is None or a <= 0.003:
        return
    lay = img.copy()
    cv2.fillPoly(lay, [(P * 4).astype(np.int32).reshape(-1, 1, 2)], col, cv2.LINE_AA, shift=2)
    img[:] = blend(img, lay, a)


def halka_alani(img, cam, R_dis, R_ic, col, a):
    """R_ic..R_dis arasini boya (ic kisim bos)."""
    P1 = _pts(cam, daire_noktalari(R_dis))
    if P1 is None or a <= 0.003:
        return
    lay = img.copy()
    cv2.fillPoly(lay, [(P1 * 4).astype(np.int32).reshape(-1, 1, 2)], col, cv2.LINE_AA, shift=2)
    m = np.zeros(img.shape[:2], np.uint8)
    P2 = _pts(cam, anahtar_noktalari()) if R_ic == "anahtar" else _pts(cam, daire_noktalari(R_ic))
    if P2 is not None:
        cv2.fillPoly(m, [(P2 * 4).astype(np.int32).reshape(-1, 1, 2)], 255, cv2.LINE_AA, shift=2)
        lay[m > 127] = img[m > 127]
    img[:] = blend(img, lay, a)


def etiket(img, cam, xz, txt, a, col=WHITE, size=54, dx=0, dy=-60):
    r = cam.project((xz[0], 0.0, xz[1]))
    if r is None or a <= 0.003:
        return
    x, y = int(r[0] + dx), int(r[1] + dy)
    x = min(max(x, 220), 860)
    y = min(max(y, 260), 1180)
    blit(img, pill(txt, F_XB, size, NAVYTXT if col != WHITE else WHITE, col, padx=26, pady=12,
                   fill=col if col != WHITE else (8, 16, 38), fill_a=0.92), x, y, op=a)


def isaret(img, cam, a):
    """santral konumu: kucuk halka + nokta (yuksek irtifada santral birkac pikseldir)."""
    r = cam.project((0.0, 0.0, 0.0))
    if r is None or a <= 0.003:
        return
    lay = img.copy()
    c = (int(r[0] * 4), int(r[1] * 4))
    cv2.circle(lay, c, 4 * 20, (6, 12, 26), 12, cv2.LINE_AA, shift=2)
    cv2.circle(lay, c, 4 * 20, AMBER, 6, cv2.LINE_AA, shift=2)
    cv2.circle(lay, c, 4 * 7, AMBER, -1, cv2.LINE_AA, shift=2)
    img[:] = blend(img, lay, a)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def dis(u, t, cam, poz=0.85, sis=0.45):
    """sk.dis_sahne gibi; havadan planlarda pus azaltilir (gri-soluk goruntu olmasin)."""
    S = Sahne()
    sk.ortam(S)
    sk.santral_sahne(S, t, goz=cam.eye)
    sk.buhar(S, t)
    S.exposure *= poz
    f = S.fog
    S.fog = (f[0] * sis, f[1], f[2], f[3] * 0.8)
    return ciz(S, cam, t)


def sh_a1(u, t):        # acilis: santral, alcak genis (gol ve kule)
    return dis(u, t, sk.orbit(u, 0.95, 0.08, 560, 520, 40, 48, (0, 40, -60), 50), 0.8)


def sh_a2(u, t):        # yukselen kamera: saha ve cevresi
    return dis(u, t, sk.orbit(u, 0.75, 0.12, 820, 1200, 300, 850, (-60, 0, -80), 50, dur=2.4), 0.85)


H_PL = []               # harita planlarinin kameralari (2D cizimler ayni kamerayla)


def _hp(fn):
    H_PL.append(fn)
    return fn


def m_16a(u):           # ilk daire cizilir (yukselerek)
    return hyol(u, 26000, 52000, 0.70, 0.62, 0.95, 1.05)


def m_16b(u):
    return hyol(u, 52000, 56000, 0.62, 0.45, 1.05, 1.12, tgt0=(0, 0, 0), tgt1=(2000, 0, -3000))


def m_sol(u):           # alcak, ruzgar yonune bakis (sizinti havada)
    return hyol(u, 22000, 19000, 3.45, 3.62, 0.42, 0.38, tgt0=(4000, 0, -5000), tgt1=(6000, 0, -7000))


def m_80(u):            # ikinci daire: yuksege cikis
    return hyol(u, 70000, 290000, 0.45, 0.30, 1.12, 1.30, dur=3.4)


def m_80b(u):
    return hyol(u, 290000, 300000, 0.30, 0.18, 1.30, 1.33)


def m_herkes(u):
    return hyol(u, 50000, 46000, 0.10, 0.02, 1.0, 1.05)


def m_hayir(u):
    return hyol(u, 46000, 44000, -0.35, -0.45, 1.05, 1.08)


def m_ruz1(u):          # sizinti ruzgarla gider: yan bakis
    return hyol(u, 30000, 27000, -0.5, -0.35, 0.55, 0.6, tgt0=(4000, 0, -5000), tgt1=(6000, 0, -7000))


def m_ruz2(u):
    return hyol(u, 34000, 38000, 0.9, 0.75, 0.85, 0.9, tgt0=(6000, 0, -8000), tgt1=(7000, 0, -9000))


def m_k1(u):            # 3 km halka (yakindan)
    return hyol(u, 24000, 21000, 0.30, 0.20, 1.0, 1.05, tgt0=(0, 0, 1200))


def m_k2(u):
    return hyol(u, 21000, 23000, -0.25, -0.40, 0.92, 0.98, tgt0=(200, 0, 1000))


def m_k3(u):            # ruzgar yonunde 8 km
    return hyol(u, 26000, 28000, 0.05, 0.12, 1.05, 1.1, tgt0=(1500, 0, -1500))


def m_k4(u):            # tepeden anahtar deligi
    return hyol(u, 27000, 28500, 0.0, 0.08, 1.45, 1.5, tgt0=(1800, 0, -2200))


def m_ic1(u):           # dairenin geri kalani: iceride kal
    return hyol(u, 44000, 40000, 0.35, 0.28, 0.95, 1.0)


def m_ic2(u):
    return hyol(u, 30000, 27000, -0.6, -0.7, 0.62, 0.66, tgt0=(-3000, 0, 2000))


def m_son(u):           # her sey bir arada; kapanis
    return hyol(u, 60000, 76000, 0.25, 0.4, 1.0, 1.08, dur=6.5)


def harita_plani(camfn, duman=0.0, d0=0.0):
    def fn(u, t):
        return harita_sahne(t, camfn(u), duman=duman, duman_t0=d0)
    fn.cam = camfn
    return fn


def sh_gida1(u, t):     # gol ve tarlalar (havadan)
    eye = (-900 + 160 * sm(u / 2.6), 260 - 30 * sm(u / 2.6), 520)
    return dis(u, t, sk.cam_at(eye, (-330, 0, -150), 50), 0.85)


def sh_gida2(u, t):     # tarlalar ve orman, santral uzakta
    return dis(u, t, sk.orbit(u, 2.4, 0.1, 1300, 1250, 230, 220, (-200, 0, -200), 46), 0.85)


def sh_t1(u, t):        # tatbikat: saha girisi ve otopark
    return dis(u, t, sk.cam_at((140 - 25 * sm(u / 2.5), 22, 160), (0, 18, 20), 50), 0.85)


def sh_t2(u, t):
    return dis(u, t, sk.orbit(u, -0.5, 0.1, 330, 300, 60, 70, (0, 30, 0), 46), 0.85)


def sh_kubbe(u, t):     # kubbe -> yukselis
    return dis(u, t, sk.orbit(u, 0.3, 0.15, 160, 520, 40, 380, (0, 40, 0), 48, dur=2.2), 0.85)


T_DUMAN = Z["sizinti"] - 0.6
SHOTS = [(-1.0, sh_a1), (2.4, sh_a2), (Z["amerikan"] - 0.5, harita_plani(m_16a)),
         (Z["on"] - 0.4, harita_plani(m_16b)),
         (Z["buradaki"] - 0.2, harita_plani(m_sol, 1.0, Z["buradaki"] - 1.2)),
         (Z["ikinci"] - 0.5, harita_plani(m_80)), (Z["burada"] - 0.4, sh_gida1), (Z["kirlenmis"] + 0.8, sh_gida2),
         (Z["peki"] - 0.2, harita_plani(m_herkes)), (Z["hayir"] - 0.8, harita_plani(m_hayir)),
         (T_DUMAN, harita_plani(m_ruz1, 1.0, T_DUMAN)), (Z["uzak"] - 0.4, harita_plani(m_ruz2, 1.0, T_DUMAN)),
         (Z["bu"] - 0.2, harita_plani(m_k1)), (Z["uc"] - 1.3, harita_plani(m_k2)),
         (Z["ruzgarin"] - 0.3, harita_plani(m_k3, 0.6, Z["ruzgarin"] - 3.0)),
         (Z["haritada"] - 0.3, harita_plani(m_k4)), (Z["dairenin"] - 0.3, harita_plani(m_ic1)),
         (Z["iceride"] - 0.5, harita_plani(m_ic2)), (Z["plan"] - 0.4, sh_t1), (Z["iki"] - 0.3, sh_t2),
         (Z["yani"] - 0.3, sh_kubbe), (Z["onceden"] - 0.6, harita_plani(m_son))]


def aktif_kamera(t):
    """o andaki (gecis disindaki) harita planinin kamerasi; dis planlarda None."""
    i = max([j for j in range(len(SHOTS)) if SHOTS[j][0] <= t] or [0])
    fn = SHOTS[i][1]
    cam = getattr(fn, "cam", None)
    return (cam(t - SHOTS[i][0]) if cam else None), i


# ----------------------------------------------------------------- harita cizimleri (her harita planinda)
def harita_ciz(img, t):
    i_now = max([j for j in range(len(SHOTS)) if SHOTS[j][0] <= t] or [0])
    # gecislerde iki planin cizimi de kendi kamerasiyla karisir
    parts = [(i_now, 1.0)]
    if i_now + 1 < len(SHOTS) and t > SHOTS[i_now + 1][0] - 0.3:
        w = sm((t - (SHOTS[i_now + 1][0] - 0.3)) / 0.3)
        parts = [(i_now, 1 - w), (i_now + 1, w)]
    for (i, w) in parts:
        fn = SHOTS[i][1]
        if not hasattr(fn, "cam") or w <= 0.003:
            continue
        cam = fn.cam(max(0.0, t - SHOTS[i][0]))
        _harita_katman(img, cam, t, w)


def _harita_katman(img, cam, t, w):
    # 16 km halka: "ilk daire" ile cizilir
    k16 = clamp01((t - Z["ilk"]) / 1.6)
    a16 = w * (1.0 if t < END0 + 0.5 else 1 - fade(t, END0 + 0.5, END0 + 1.5))
    if k16 > 0:
        cizgi(img, _pts(cam, daire_noktalari(R_DUMAN, k16)), CYAN, a16, 7)
    if Z["ilk"] < t < Z["ikinci"] or Z["peki"] < t < Z["bu"] or t > Z["dairenin"]:
        etiket(img, cam, (-R_DUMAN * 0.71, R_DUMAN * 0.71), "≈ 16 km", a16 * fade(t, Z["ilk"] + 1.0, Z["ilk"] + 1.5),
               CYAN, 50, dy=40)
    # 80 km halka
    k80 = clamp01((t - Z["seksen"] + 0.2) / 1.3)
    if k80 > 0:
        cizgi(img, _pts(cam, daire_noktalari(R_GIDA, k80)), AMBER, a16, 7)
        if Z["seksen"] < t < Z["burada"] + 0.2:
            etiket(img, cam, (R_GIDA * 0.71, R_GIDA * 0.71), "≈ 80 km", a16 * fade(t, Z["seksen"] + 0.6,
                   Z["seksen"] + 1.1), AMBER, 50, dy=40)
    # herkes mi gider? ic daire hafif boyanir (soru)
    if Z["peki"] - 0.3 < t < Z["sizinti"]:
        a = w * fade(t, Z["herkes"] - 0.4, Z["herkes"]) * (1 - fade(t, Z["hayir"], Z["hayir"] + 0.4))
        alan(img, _pts(cam, daire_noktalari(R_DUMAN)), (230, 90, 70), 0.30 * a)
    # 3 km halka bosaltilir
    if t > Z["en_az"] - 0.2:
        a = w * fade(t, Z["uc"] - 0.4, Z["uc"] + 0.2) * (1 - fade(t, END0 + 0.5, END0 + 1.5))
        alan(img, _pts(cam, daire_noktalari(R_HALKA)), (235, 84, 64), 0.42 * a)
        cizgi(img, _pts(cam, daire_noktalari(R_HALKA)), (255, 120, 96), a, 5)
        if t < Z["ruzgarin"]:
            etiket(img, cam, (-R_HALKA * 0.7, R_HALKA * 0.7), "≈ 3 km", a, (255, 140, 110), 48, dy=70)
    # ruzgar yonunde 8 km dilim
    if t > Z["ruzgarin"]:
        kd = clamp01((t - Z["ruzgarin"]) / 1.8)
        a = w * (1 - fade(t, END0 + 0.5, END0 + 1.5))
        alan(img, _pts(cam, dilim_noktalari(kd)), (235, 84, 64), 0.42 * a)
        if kd >= 1.0:
            cizgi(img, _pts(cam, anahtar_noktalari()), (255, 120, 96), a, 5, kapali=True)
        if t < Z["haritada"] - 0.2:
            etiket(img, cam, (RUZGAR[0] * R_ANAHTAR * 1.06, RUZGAR[1] * R_ANAHTAR * 1.06), "≈ 8 km",
                   a * fade(t, Z["sekiz"], Z["sekiz"] + 0.4), (255, 140, 110), 48, dy=-50)
    # geri kalan: iceride kal
    if t > Z["dairenin"] - 0.2:
        a = w * fade(t, Z["dairenin"], Z["dairenin"] + 0.6) * (1 - fade(t, END0 + 0.5, END0 + 1.5))
        halka_alani(img, cam, R_DUMAN, "anahtar", (63, 208, 255), 0.22 * a)
    # ruzgar oku (sizinti sahneleri)
    if Z["sizinti"] - 0.6 < t < Z["bu"] + 0.2:
        a = w * fade(t, Z["ruzgarla"] - 0.3, Z["ruzgarla"] + 0.2) if t < Z["bu"] + 0.2 else w
        ok(img, cam, a)
    isaret(img, cam, w * (1 - fade(t, END0 + 0.5, END0 + 1.5)))


def ok(img, cam, a):
    if a <= 0.003:
        return
    p0 = np.array([-RUZGAR[1], RUZGAR[0]]) * 5200 + RUZGAR * 1500
    p1 = p0 + RUZGAR * 6000
    P = _pts(cam, [tuple(p0), tuple(p1)])
    if P is None:
        return
    lay = img.copy()
    a0, a1 = tuple(int(v) for v in P[0]), tuple(int(v) for v in P[1])
    cv2.arrowedLine(lay, a0, a1, (6, 12, 26), 22, cv2.LINE_AA, tipLength=0.3)
    cv2.arrowedLine(lay, a0, a1, WHITE, 12, cv2.LINE_AA, tipLength=0.3)
    img[:] = blend(img, lay, a)
    m = ((P[0] + P[1]) / 2).astype(int)
    blit(img, T("RÜZGÂR", F_XB, 40, WHITE), int(min(max(m[0] - 0, 200), 880)), int(min(max(m[1] + 60, 300), 1180)), op=a)


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 300-760)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def yazilar(img, t):
    a = 1.0 - fade(t, Z["amerikan"] - 0.4, Z["amerikan"] - 0.1)
    a0 = a * fade(t, -0.2, 0.15)
    koyu_kutu(img, 90, 300, 990, 640, a0)
    lines(img, [("HER SANTRALİN", WHITE), ("ÇEVRESİNE", WHITE), ("İKİ DAİRE", AMBER)], 380, a0, 96)
    an = win(t, Z["amerikan"], Z["buradaki"] - 0.2, 0.3)
    koyu_kutu(img, 120, 300, 960, int(440 + 160 * fade(t, Z["ilk"] - 0.3, Z["ilk"])), an)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 350, an, 50)
    lines(img, [("1. DAİRE", WHITE), ("≈ 16 km", CYAN)], 470, win(t, Z["ilk"], Z["buradaki"] - 0.2, 0.3), 86)
    sb = win(t, Z["buradaki"], Z["ikinci"] - 0.2, 0.3)
    koyu_kutu(img, 120, 330, 960, 600, sb)
    lines(img, [("KAYGI:", WHITE), ("HAVADAKİ MADDEYİ", CYAN), ("SOLUMAK", CYAN)], 380, sb, 70)
    ik = win(t, Z["ikinci"], Z["burada"] - 0.2, 0.3)
    koyu_kutu(img, 140, 330, 940, 600, ik)
    lines(img, [("2. DAİRE", WHITE), ("≈ 80 km", AMBER)], 400, ik, 92)
    gd = win(t, Z["burada"], Z["peki"] - 0.2, 0.3)
    koyu_kutu(img, 120, 330, 960, 600, gd)
    lines(img, [("KAYGI:", WHITE), ("KİRLENMİŞ", AMBER), ("YİYECEK VE SU", AMBER)], 380, gd, 72)
    hk = win(t, Z["peki"], Z["hayir"] - 0.1, 0.25)
    koyu_kutu(img, 120, 330, 960, 600, hk)
    lines(img, [("CİDDİ KAZADA", WHITE), ("HERKES Mİ GİDER?", AMBER)], 400, hk, 76)
    hy = win(t, Z["hayir"], Z["sizinti"] - 0.1, 0.2)
    koyu_kutu(img, 260, 360, 820, 560, hy)
    lines(img, [("HAYIR", AMBER)], 460, hy, 120)
    rz = win(t, Z["sizinti"], Z["bu"] - 0.2, 0.3)
    koyu_kutu(img, 120, 330, 960, 640, rz)
    lines(img, [("SIZINTI", WHITE), ("RÜZGÂRLA GİDER", CYAN)], 400, rz * (1 - fade(t, Z["uzak"] - 0.2, Z["uzak"])), 80)
    lines(img, [("UZAKLAŞTIKÇA", WHITE), ("SEYRELİR", CYAN)], 400, rz * fade(t, Z["uzak"] - 0.2, Z["uzak"]), 80)
    ea = win(t, Z["bu"], Z["ruzgarin"] - 0.2, 0.3)
    koyu_kutu(img, 100, 300, 980, 660, ea)
    lines(img, [("EN AĞIR ALARMDA", WHITE), ("EN AZ", WHITE)], 360, ea, 66)
    lines(img, [("≈ 3 km HALKA", (255, 140, 110)), ("BOŞALTILIR", WHITE)], 530, ea * fade(t, Z["uc"] - 0.2, Z["uc"] + 0.2), 66)
    rg = win(t, Z["ruzgarin"], Z["haritada"] - 0.2, 0.3)
    koyu_kutu(img, 100, 330, 980, 620, rg)
    lines(img, [("RÜZGÂR YÖNÜNDE", WHITE), ("≈ 8 km", (255, 140, 110))], 400, rg, 82)
    ad = win(t, Z["haritada"], Z["dairenin"] - 0.2, 0.3)
    koyu_kutu(img, 120, 330, 960, 600, ad)
    lines(img, [("ANAHTAR", (255, 140, 110)), ("DELİĞİ", (255, 140, 110))], 400, ad, 104)
    ic = win(t, Z["dairenin"], Z["plan"] - 0.2, 0.3)
    koyu_kutu(img, 100, 330, 980, 620, ic)
    lines(img, [("DAİRENİN GERİSİ:", WHITE), ("İÇERİDE KAL", CYAN)], 400, ic, 80)
    tb = win(t, Z["plan"], Z["yani"] - 0.2, 0.3)
    koyu_kutu(img, 100, 330, 980, 640, tb)
    lines(img, [("TATBİKAT", AMBER), ("EN AZ 2 YILDA BİR", WHITE)], 390, tb, 80)
    label(img, "yerel yetkililerle", 540, 580, tb * fade(t, Z["plan"] + 0.6, Z["plan"] + 1.0), 50, WHITE, F_B)
    yk = win(t, Z["yani"], END0, 0.3)
    koyu_kutu(img, 100, 330, 980, int(460 + 180 * fade(t, Z["onceden"] - 0.3, Z["onceden"])), yk)
    lines(img, [("KUBBENİN ÖTESİNDE", WHITE)], 390, yk, 72)
    lines(img, [("ÖNCEDEN ÇİZİLMİŞ", CYAN), ("BİR HARİTA", CYAN)], 480, yk * fade(t, Z["onceden"] - 0.2, Z["onceden"] + 0.2), 72)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.6)          # 3,0 sn'de 54,0 sn'de %20,3 parlaklik sicramasi olculdu
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.45 + np.array([6, 12, 30], np.float32) * 0.55).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Backgrounder on Emergency", "Preparedness at Nuclear Power Plants"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 56, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 36,
              WHITE if i == 0 else MUTED, F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 52, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [125.8, 125.6, 125.3, 125.1, 125.1, 124.9, 124.6, 126.4, 127.8, 130.9, 131.1, 130.3, 130.7, 132.5, 133.7, 134.5, 134.4, 134.8, 135.4, 134.4, 134.1, 135.6, 137.0, 138.1, 138.9, 139.1, 138.6, 140.7, 145.1, 151.2, 154.2, 144.2, 126.5, 118.4, 116.1, 115.8, 122.6, 121.6, 131.0, 131.1, 130.7, 130.2, 129.8, 126.8, 124.4, 124.3, 130.9, 132.7, 133.7, 133.6, 133.7, 134.6, 135.9, 135.8, 135.6, 135.5, 126.9, 126.9, 127.1, 127.4, 127.6, 127.1, 126.0, 125.7, 123.0, 122.2, 122.1, 122.0, 130.0, 129.7, 129.3, 128.8, 128.2, 128.1, 128.0, 126.2, 126.3, 126.5, 126.7, 129.0, 130.6, 138.2, 138.0, 137.6, 129.7, 129.8, 129.9, 129.9, 125.7, 125.7, 125.6, 125.3, 120.9, 121.0, 121.2, 121.5, 123.7, 127.1, 116.6, 116.5, 120.0, 136.9, 138.8, 139.1, 139.4, 139.8, 135.6, 123.3, 110.4, 101.7, 91.3, 80.4, 74.4]   # 2026-12-05 ham olcum (NORM=0 olc, KALITE=2 ALT=1)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.3), t)
    harita_ciz(img, t)
    if not yazi:
        return kapanis(img, t)
    yazilar(img, t)
    img = kapanis(img, t)
    tag(img, t)
    AY.ciz(img, t)
    return img


def olc():
    if os.environ.get("OLC_ALT", "1") == "1":
        G.ALT = 1
    ts = [x * 0.5 for x in range(int(TOTAL / 0.5))]
    res, prev = [], None
    for t in ts:
        im = frame(t, yazi=False)
        lum = (0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2])
        oran = float((lum >= 245).mean())
        ort = float(lum.mean())
        sic = abs(ort - prev) / max(prev, 1.0) if prev is not None else 0.0
        prev = ort
        res.append((t, oran, ort, sic))
        print("%5.1f  >=245: %.3f%%  ort %.1f  sicrama %.1f%%" % (t, oran * 100, ort, sic * 100), flush=True)
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/ad"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_acil_durum_bolgeleri_3d", frame, NFRAMES, NAME)
