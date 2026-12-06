#!/usr/bin/env python3
"""Gercekci 3D Short: Evdeki radon neden disaridakinin 3 kati? (evdeki-radon-neden-3-kati.mp4), 1080x1920,
KALITE=2 (60 fps). 2026-12-06 yerel Shorts gorevi (Bolum 7: Radyasyon ve doz).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/evdeki-radon-neden-3-kati.words.json.
Kaynaklar (2026-12-06 acilip okundu):
- ABD EPA, "Radionuclides" (Radon bolumu): "Radon (chemical symbol Rn) is an odorless, colorless, radioactive gas. It
  comes from the natural decay of uranium and radium found in nearly all rocks and soils. Radon can move up from the
  ground into buildings through openings in floors or walls that are in contact with the ground."; "The national
  average for radon in outdoor air is 14.8 becquerel/m3 (Bq/m3), or 0.4 picocuries per liter (pCi/L), while the
  average for indoor air is 48.1 Bq/m3 (1.3 pCi/L)."; "Cracks in solid floors and walls ... Gaps around service pipes
  ... Cavities inside walls"; "Testing is the only way to know if your home has elevated radon levels."; "Testing is
  inexpensive and easy"; "radon reduction systems work"; "Exposure to radon is the second leading cause of lung cancer
  after smoking."; "For most people, radon is the single greatest environmental source of radiation exposure."
- ABD EPA, "Health Risk of Radon": "Overall, radon is the second leading cause of lung cancer."
Hesap: 1,3 / 0,4 = 3,25 -> "3 katindan fazla".
Gorsel: belirli bir ev taklit edilmez; on yarisi kesik iki katli bodrumlu ev + zemin kesiti (toprak, kil, kaya; kayada
uranyum/radyum noktaciklari), radon parcaciklari (radon renksizdir: gorunur kilmak icin soluk mor isik noktalari),
zemin catlagi, boru cevresi boslugu, duvar araligi, olcum kiti (kucuk silindir), azaltma sistemi (dokme alti emis borusu
+ fan, catidan atis). Dis planlarda cevre_doldur (ev cevresi: agac, cim, yol). Logo yok.
Kullanim: WORK=... KALITE=2 FPS=60 python render_radon_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_mikroreaktor_3d as mr
import render_reaktor_kritik_3d as rk
import santral
if Q2:
    import cevre
from altyazi_kelime import Altyazi

NAME = "evdeki-radon-neden-3-kati"
O = 1.0
NOTXT = os.environ.get("NOTXT") == "1"
WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS, encoding="utf-8"))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(ama=zt("Ama"), amerikan=zt("Amerikan"), kaya=zt("kayalarda"), uranyum=zt("uranyum"),
         radyoaktif=zt("radyoaktif"), topraktan=zt("Topraktan"), zemin=zt("Zemindeki"), boru=zt("boru"),
         duvar=zt("duvar"), iceride=zt("içeride"), ajansa=zt("Ajansa"), cevreden=zt("çevreden"), kaynagi=zt("kaynağı"),
         sigara=zt("Sigaradan"), ikinci=zt("ikinci"), peki=zt("Peki"), bunu=zt("Bunu"), ajansa2=zt("Ajansa", 2),
         seviye=zt("Seviye"), azaltma=zt("azaltma"), gorunmeyen=zt("Görünmeyen"), olculunce=zt("ölçülünce"),
         devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15
TOTAL = float(os.environ.get("TOTAL_SN", "%.2f" % (END0 + 3.9)))
NFRAMES = int(round(TOTAL * FPS))

VURGU = ["3", ("kokusu", "rengi"), "radyoaktif", "yükselir", ("çatlaklardan", "birikir"), "büyük", "ikinci", "kadar",
         "ölçmek", "ucuz", "azaltma", "ölçülünce", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("üç",): "3"}, son=END0)

# ----------------------------------------------------------------- malzemeler (hepsi mat; parlama yok)
TOPRAK = Mat(srgb((112, 86, 62)), 1.0, pat="toprak", scale=0.5)
KIL = Mat(srgb((138, 104, 72)), 1.0, pat="toprak", scale=0.6)
KAYA = Mat(srgb((112, 106, 98)), 0.97, pat="toprak", scale=0.35)
TAS = Mat(srgb((84, 80, 76)), 0.95, pat="toprak", scale=1.0)
CIM = mr.CIM_MAT
BETON = Mat(srgb((150, 148, 142)), 0.95, pat="beton", scale=0.6)
SIVA = Mat(srgb((214, 204, 186)), 0.9, pat="boya", scale=0.6)           # dis duvar (krem)
IC_DUVAR = Mat(srgb((200, 196, 188)), 0.92, pat="boya", scale=0.6)
DOSEME = Mat(srgb((132, 98, 66)), 0.85, pat="ahsap", scale=2.0)          # parke: mat
KIREMIT = Mat(srgb((128, 62, 46)), 0.9, pat="beton", scale=1.2)
CAM = mr.CAMM
KASA = Mat(srgb((236, 234, 228)), 0.7, pat="boya", scale=0.6)
KANEPE = Mat(srgb((60, 84, 110)), 0.95, pat="duz")
MASA = Mat(srgb((110, 78, 52)), 0.85, pat="ahsap", scale=3.0)
PVC = Mat(srgb((226, 226, 220)), 0.7, 0.0, pat="boya", scale=0.6)
FAN = Mat(srgb((70, 74, 80)), 0.7, 0.3)
KIT = Mat(srgb((236, 236, 232)), 0.7, 0.0)
KIT_K = Mat(srgb((40, 120, 160)), 0.6, 0.0)
KAZAN = Mat(srgb((180, 182, 184)), 0.7, 0.3, pat="fircali")
URAN_N = Mat(srgb((200, 170, 90)), 0.7, emi=(0.25, 0.18, 0.05))         # kayadaki uranyum/radyum noktaciklari
YOL = ZEMIN_MAT.but(pat="asfalt", scale=1.0)
RN = (0.72, 0.56, 1.0)                                                    # radon parcacigi (soluk mor)

W, D = 8.0, 7.0            # ev: x -4..4, z -3.5..3.5
HB, H1 = 2.6, 2.8          # bodrum yuksekligi, kat yuksekligi
ZC = D / 2                 # kesit duzlemi (on duvar kaldirilir)


# ----------------------------------------------------------------- yardimci meshler
def _tri(P, inside):
    """ucgen listesi -> (konum, normal); normal disari bakacak bicimde siralanir."""
    out = []
    c = np.asarray(inside, float)
    for a, b, d in P:
        a, b, d = (np.asarray(v, float) for v in (a, b, d))
        n = np.cross(b - a, d - a)
        n /= np.linalg.norm(n) + 1e-12
        if np.dot(n, (a + b + d) / 3 - c) < 0:
            b, d = d, b
            n = -n
        for v in (a, b, d):
            out.append((*v, *n))
    return out


def m_prizma():
    """ucgen prizma: taban y=0 (x -0.5..0.5), tepe (0, 1), z -0.5..0.5 boyunca."""
    A, B, C = (-0.5, 0.0), (0.5, 0.0), (0.0, 1.0)
    f = lambda p, z: (p[0], p[1], z)
    T = [(f(A, .5), f(B, .5), f(C, .5)), (f(A, -.5), f(B, -.5), f(C, -.5))]
    for p, q in ((A, B), (B, C), (C, A)):
        T += [(f(p, .5), f(q, .5), f(q, -.5)), (f(p, .5), f(q, -.5), f(p, -.5))]
    return np.array(_tri(T, (0, 0.33, 0)), np.float32)


PRIZMA = ("prizma", m_prizma)


# ----------------------------------------------------------------- ev
def pencere(S, T, w=1.2, h=1.3):
    S.add(BOX, T @ TRS((0, 0, 0), s=(w + 0.16, h + 0.16, 0.06)), KASA)
    S.add(BOX, T @ TRS((0, 0, 0.02), s=(w, h, 0.06)), CAM)
    S.add(BOX, T @ TRS((0, 0, 0.05), s=(0.05, h, 0.04)), KASA)


def ev(S, T, kesik=False, ic=True, t=0.0, renk=SIVA, cati=KIREMIT):
    """iki katli bodrumlu ev. kesik: on duvar (z+) yok, ic gorunur."""
    # bodrum (beton): taban dokme + yan/arka duvarlar
    S.add(BOX, T @ TRS((0, -HB - 0.15, 0), s=(W, 0.3, D)), BETON)
    for sx in (-1, 1):
        S.add(BOX, T @ TRS((sx * (W / 2 - 0.15), -HB / 2, 0), s=(0.3, HB, D)), BETON)
    S.add(BOX, T @ TRS((0, -HB / 2, -D / 2 + 0.15), s=(W, HB, 0.3)), BETON)
    if not kesik:
        S.add(BOX, T @ TRS((0, -HB / 2, D / 2 - 0.15), s=(W, HB, 0.3)), BETON)
    # katlar
    for k in range(2):
        y0 = k * H1
        S.add(BOX, T @ TRS((0, y0 + 0.1, 0), s=(W, 0.2, D)), DOSEME if ic else SIVA)
        for sx in (-1, 1):
            S.add(BOX, T @ TRS((sx * (W / 2 - 0.12), y0 + H1 / 2, 0), s=(0.24, H1, D)), renk)
            if ic:
                S.add(BOX, T @ TRS((sx * (W / 2 - 0.25), y0 + H1 / 2, 0), s=(0.02, H1 - 0.2, D - 0.5)), IC_DUVAR)
            for z in (-1.6, 1.6):
                pencere(S, T @ TRS((sx * (W / 2 + 0.005), y0 + 1.5, z), ry(sx * math.pi / 2)))
        S.add(BOX, T @ TRS((0, y0 + H1 / 2, -D / 2 + 0.12), s=(W, H1, 0.24)), renk)
        if ic:
            S.add(BOX, T @ TRS((0, y0 + H1 / 2, -D / 2 + 0.25), s=(W - 0.5, H1 - 0.2, 0.02)), IC_DUVAR)
        if not kesik:
            S.add(BOX, T @ TRS((0, y0 + H1 / 2, D / 2 - 0.12), s=(W, H1, 0.24)), renk)
            for x in ((-2.2, 2.2) if k == 1 else (-2.4,)):
                pencere(S, T @ TRS((x, y0 + 1.5, D / 2 + 0.005)))
            if k == 0:
                S.add(BOX, T @ TRS((1.6, 1.1, D / 2 + 0.01), s=(1.0, 2.1, 0.06)), Mat(srgb((92, 62, 44)), 0.8, pat="ahsap", scale=3))
    S.add(BOX, T @ TRS((0, 2 * H1 + 0.1, 0), s=(W + 0.1, 0.2, D + 0.1)), SIVA)                  # tavan
    S.add(PRIZMA, T @ TRS((0, 2 * H1 + 0.2, 0), ry(math.pi / 2), (D + 0.7, 2.2, W + 0.6)), cati)  # cati
    S.add(BOX, T @ TRS((2.2, 2 * H1 + 1.6, -1.0), s=(0.6, 1.6, 0.6)), Mat(srgb((150, 120, 100)), 0.9, pat="beton"))  # baca
    if ic:
        # bodrum: kazan, raf, merdiven; zemin kat: kanepe, masa, iki kisi, lamba; ust kat: yatak
        S.add(BOX, T @ TRS((-3.0, -HB + 0.8, -2.6), s=(0.9, 1.6, 0.8)), KAZAN)
        S.add(BOX, T @ TRS((2.8, -HB + 0.9, -3.0), s=(1.6, 1.8, 0.45)), MASA)
        for k in range(8):
            S.add(BOX, T @ TRS((3.3, -HB + 0.16 + k * 0.33, 1.6 - k * 0.3), s=(1.0, 0.06, 0.3)), MASA)
        S.add(BOX, T @ TRS((-1.6, 0.45, -2.4), s=(2.4, 0.5, 0.9)), KANEPE)
        S.add(BOX, T @ TRS((-1.6, 0.85, -2.85), s=(2.4, 0.6, 0.25)), KANEPE)
        S.add(BOX, T @ TRS((-1.4, 0.45, -0.9), s=(1.2, 0.06, 0.7)), MASA)
        for x in (-2.2, -1.0):
            santral.human(S, T @ TRS((x, 0.2, -1.5), ry(0.0)), col=(0.55, 0.3, 0.25), helmet=(0.16, 0.11, 0.08))
        S.add(CYL_LO, T @ TRS((2.6, 1.0, -2.6), s=(0.04, 1.6, 0.04)), FAN)
        S.add(CYL_LO, T @ TRS((2.6, 1.9, -2.6), s=(0.25, 0.3, 0.25)), Mat((1, 0.95, 0.85), 0.5, emi=(1.6, 1.4, 1.0), cast=False))
        S.light((2.6, 1.9, -2.4), 4.0, (1.0, 0.9, 0.75), 0.9)
        S.add(BOX, T @ TRS((1.0, H1 + 0.45, -2.0), s=(2.0, 0.5, 2.2)), Mat(srgb((180, 186, 196)), 0.95, pat="duz"))
        S.light((0, -0.6, 0.5), 5.0, (0.95, 0.95, 1.0), 0.7)


def zemin_kesit(S, uranyum=1.0):
    """kesik zemin: on yuzu z=ZC'de; bodrum hacmi bos. toprak / kil / kaya katmanlari, cim ust yuzey."""
    X, ZB, YB = 26.0, -22.0, -9.0
    hx, hz = W / 2 + 0.02, D / 2 + 0.02
    katman = [(0.0, -1.2, TOPRAK), (-1.2, -4.6, KIL), (-4.6, YB, KAYA)]
    for y0, y1, m in katman:
        h, yc = y0 - y1, (y0 + y1) / 2
        S.add(BOX, TRS(((-X - hx) / 2, yc, (ZB + ZC) / 2), s=(X - hx, h, ZC - ZB)), m)       # sol
        S.add(BOX, TRS(((X + hx) / 2, yc, (ZB + ZC) / 2), s=(X - hx, h, ZC - ZB)), m)        # sag
        S.add(BOX, TRS((0, yc, (ZB - hz) / 2), s=(2 * hx, h, -hz - ZB)), m)                   # arka
        if y1 < -HB - 0.3:                                                                   # bodrum alti
            top = min(y0, -HB - 0.3)
            S.add(BOX, TRS((0, (top + y1) / 2, 0), s=(2 * hx, top - y1, 2 * hz)), m)
    S.add(BOX, TRS(((-X - hx) / 2, 0.0, (ZB + ZC) / 2), s=(X - hx, 0.04, ZC - ZB)), CIM)
    S.add(BOX, TRS(((X + hx) / 2, 0.0, (ZB + ZC) / 2), s=(X - hx, 0.04, ZC - ZB)), CIM)
    S.add(BOX, TRS((0, 0.0, (ZB - hz) / 2), s=(2 * hx, 0.04, -hz - ZB)), CIM)
    S.add(BOX, TRS((0, YB - 0.1, 30), s=(90, 0.1, 54)), ZEMIN_MAT)                            # kesitin onu: diorama tabani
    rng = np.random.default_rng(5)
    for k in range(46):                                                                      # kaya bloklari + uranyum
        x, y = rng.uniform(-14, 14), rng.uniform(-8.6, -4.8)
        s = rng.uniform(0.35, 0.8)
        S.add(ROCKS[k % 6], TRS((x, y, ZC - 0.25), ry(k) @ rx(k * 0.7), (s, s * 0.8, s)), TAS)
    for k in range(70):
        x, y = rng.uniform(-14, 14), rng.uniform(-8.8, -1.4)
        if abs(x) < W / 2 + 0.3 and y > -HB - 0.4:
            continue
        S.add(SPH_LO, TRS((x, y, ZC + 0.01), s=0.05), URAN_N.but(emi=tuple(e * uranyum for e in URAN_N.emi)))
    for k in range(18):                                                                      # toprakta cakil
        x, y = rng.uniform(-14, 14), rng.uniform(-4.4, -0.3)
        s = rng.uniform(0.12, 0.3)
        if abs(x) < W / 2 + 0.6 and y > -HB - 0.6:
            continue
        S.add(ROCKS[k % 6], TRS((x, y, ZC - 0.1), ry(k), (s, s * 0.7, s)), TAS)


# ----------------------------------------------------------------- radon parcaciklari
def _rn(S, p, a, s=0.09):
    S.particle(tuple(p), s, RN + (a,), kind=0, add=True)


def gaz_yer(S, t, n=120, a=0.7):
    """kayadan yukselen radon: bodrum altinda dokmeye takilir ve catlaga (x 0,6) dogru suzulur."""
    rng = np.random.default_rng(11)
    for k in range(n):
        x0, ph0, v = rng.uniform(-13, 13), rng.uniform(0, 1), rng.uniform(0.05, 0.09)
        ph = (ph0 + t * v) % 1.0
        y = -8.8 + ph * 9.0
        x = x0 + 0.25 * math.sin(t * 0.7 + k)
        if abs(x0) < W / 2 + 0.3 and y > -HB - 0.45:
            y = -HB - 0.45 + 0.05 * math.sin(t + k)
            x = x0 + (0.6 - x0) * clamp01((ph - 0.7) * 3.0)
        if y > -0.05:
            continue
        _rn(S, (x, y, ZC + 0.05), a * min(1.0, ph * 4.0))


def gaz_ic(S, t, n=150, a=0.65, sizinti=1.0, cekis=0.0):
    """ev icinde dolasan radon (bodrum + zemin kat + ust kat). cekis: azaltma sisteminde parcaciklar azalir."""
    rng = np.random.default_rng(23)
    for k in range(n):
        if rng.uniform(0, 1) < cekis:
            continue
        fl = (0, 0, 0, 1, 1, 2)[k % 6]
        ylo, yhi = ((-HB + 0.2, -0.2), (0.3, H1 - 0.2), (H1 + 0.3, 2 * H1 - 0.2))[fl]
        x = rng.uniform(-W / 2 + 0.5, W / 2 - 0.5) + 0.3 * math.sin(t * 0.4 + k)
        z = rng.uniform(-D / 2 + 0.5, D / 2 - 0.3)
        y = rng.uniform(ylo, yhi) + 0.15 * math.sin(t * 0.5 + k * 1.7)
        _rn(S, (x, y, z), a * sizinti * (0.6 + 0.4 * math.sin(t * 0.8 + k) ** 2))
    for k in range(int(14 * sizinti)):                                                       # catlaktan giris
        ph = (k / 14 + t * 0.35) % 1.0
        _rn(S, (0.6 + 0.3 * math.sin(k), -HB - 0.3 + ph * 1.2, 0.6 + 0.2 * math.cos(k)), a * (1 - ph))


def gaz_dis(S, t, n=50, a=0.6):
    """disaridaki havada seyrek radon (ic ortalamanin ~1/3'u yogunlukta)."""
    rng = np.random.default_rng(31)
    for k in range(n):
        x = rng.uniform(-14, 14)
        if abs(x) < W / 2 + 0.4:
            x += math.copysign(W / 2 + 0.6, x)
        y = rng.uniform(0.3, 8.0) + 0.2 * math.sin(t * 0.5 + k)
        z = rng.uniform(-10, ZC + 2.0)
        _rn(S, (x + 0.4 * math.sin(t * 0.3 + k), y, z), a)


# ----------------------------------------------------------------- olcum kiti, azaltma sistemi, catlaklar
def kit(S, T, kapak=1.0):
    S.add(CYL, T @ TRS((0, 0.06, 0), s=(0.07, 0.12, 0.07)), KIT)
    S.add(CYL, T @ TRS((0, 0.125, 0), s=(0.072, 0.012, 0.072)), KIT_K)
    S.add(BOX, T @ TRS((0, 0.07, 0.071), s=(0.07, 0.05, 0.004)), Mat(srgb((250, 250, 245)), 0.8))  # etiket (yazisiz)


def azaltma(S, t, acik=0.0):
    """dokme alti emis: bodrum tabanindan cikan boru sol duvardan disari, dis cephede catinin ustune; fan disarida."""
    xL = -W / 2 - 0.25
    S.add(CYL_LO, align((-3.2, -HB - 0.3, -2.6), (-3.2, -1.6, -2.6), 0.055), PVC)
    S.add(CYL_LO, align((-3.2, -1.6, -2.6), (xL, -1.6, -2.6), 0.055), PVC)
    S.add(CYL_LO, align((xL, -1.6, -2.6), (xL, 2 * H1 + 2.6, -2.6), 0.055), PVC)
    S.add(CYL, TRS((xL, 1.6, -2.6), s=(0.16, 0.36, 0.16)), FAN)
    if acik > 0:
        for k in range(18):
            ph = (k / 18 + t * 0.5) % 1.0
            y = -HB - 0.2 + ph * (2 * H1 + 2.8 + HB)
            x = -3.2 if y < -1.6 else xL
            _rn(S, (x, y, -2.6 + 0.08), 0.8 * acik, 0.07)
        for k in range(10):                                                                  # catinin ustunde seyrelir
            ph = (k / 10 + t * 0.4) % 1.0
            _rn(S, (xL + 0.6 * math.sin(k * 2.1) * ph, 2 * H1 + 2.7 + ph * 2.5, -2.6 + 0.5 * math.cos(k) * ph), 0.6 * acik * (1 - ph))


def catlaklar(S):
    S.add(BOX, TRS((0.6, -HB + 0.002, 0.6), ry(0.5), (1.6, 0.004, 0.025)), Mat((0.02, 0.02, 0.02), 1.0))
    S.add(BOX, TRS((1.1, -HB + 0.002, 0.95), ry(-0.4), (0.7, 0.004, 0.02)), Mat((0.02, 0.02, 0.02), 1.0))
    S.add(CYL_LO, align((2.4, -HB - 0.4, -1.0), (2.4, 0.2, -1.0), 0.05), Mat(srgb((120, 100, 70)), 0.6, 0.6))  # su borusu
    S.add(CYL_LO, TRS((2.4, -HB + 0.01, -1.0), s=(0.11, 0.01, 0.11)), Mat((0.02, 0.02, 0.02), 1.0))          # boru cevresi bosluk
    S.add(BOX, TRS((-W / 2 + 0.31, -HB + 0.006, 0.2), s=(0.035, 0.012, D - 0.9)), Mat((0.02, 0.02, 0.02), 1.0))  # duvar-taban derzi


# ----------------------------------------------------------------- sahneler
def kesit_sahne(t, cam, ic=1.0, dis=1.0, yer=1.0, sizinti=1.0, kit_var=False, sistem=0.0, kisi_kit=False):
    S = Sahne()
    mr.ortam(S)
    S.exposure = 0.85
    S.shadow_box = ((0, 0, 0), 16)
    S.bg = (0.42, 0.5, 0.62)
    zemin_kesit(S)
    ev(S, TRS((0, 0, 0)), kesik=True, t=t)
    catlaklar(S)
    if kit_var:
        kit(S, TRS((1.5, -HB, 1.4)))
    if kisi_kit:
        santral.human(S, TRS((2.1, -HB, 1.9), ry(-2.4)), col=(0.3, 0.42, 0.55), helmet=(0.16, 0.11, 0.08))
    azaltma(S, t, sistem)
    if yer > 0:
        gaz_yer(S, t, a=0.7 * yer)
    if ic > 0:
        gaz_ic(S, t, n=int(150 * ic), sizinti=sizinti, cekis=0.75 * sistem)
    if dis > 0:
        gaz_dis(S, t, a=0.6 * dis)
    for x in (-11.0, 10.5):                                                                  # yan bahceler: cali
        S.add(SPH_LO, TRS((x, 0.7, -2.0), s=(1.4, 1.0, 1.2)), Mat(srgb((54, 78, 40)), 0.95, pat="cim", scale=0.3))
    return ciz(S, cam, t)


def dis_sahne(t, cam, gaz=0.0, sistem=0.0):
    """mahalle: kesiksiz ev + iki komsu ev, yol; cevre_doldur ile agac ve cim."""
    S = Sahne()
    mr.ortam(S)
    CV = Q2 and cevre.ACIK
    if not CV:
        S.add(PLANE_HI, TRS((0, 0, 0), s=(3000, 1, 3000)), CIM)
    S.add(BOX, TRS((0, 0.02, 0), s=(70, 0.04, 34)), CIM)
    S.add(BOX, TRS((0, 0.05, 14), s=(400, 0.1, 6)), YOL)
    for k in range(-40, 40):
        S.add(BOX, TRS((k * 6.0, 0.11, 14), s=(2.5, 0.02, 0.15)), mr.SERIT)
    S.add(BOX, TRS((1.6, 0.06, 8), s=(1.2, 0.04, 9)), Mat(srgb((150, 146, 138)), 1.0, pat="beton"))   # bahce yolu
    ev(S, TRS((0, 0, 0)), kesik=False, ic=False, t=t)
    ev(S, TRS((-15, 0, -1), ry(0.15)), kesik=False, ic=False, renk=Mat(srgb((188, 196, 204)), 0.9, pat="boya"),
       cati=Mat(srgb((70, 74, 80)), 0.9, pat="beton"))
    ev(S, TRS((15, 0, 0.5), ry(-0.12)), kesik=False, ic=False, renk=Mat(srgb((206, 186, 160)), 0.9, pat="boya"))
    for x in (-7.5, 7.5):
        santral.fence(S, TRS((x, 0, 5.5), ry(math.pi / 2)), 6) if hasattr(santral, "fence") else None
    azaltma(S, t, sistem)
    if gaz > 0:
        gaz_dis(S, t, n=40, a=0.5 * gaz)
    if CV:
        bos = ((0.0, 0.0, 26.0),) + tuple((x, 14.0, 5.0) for x in range(-200, 201, 10))
        cevre.cevre_doldur(S, (0.0, 0.0, 0.0), 32.0, 17, "bina_gunduz", goz=cam.eye, t=t, bos=bos, gorus=())
    S.shadow_box = ((0, 0, 0), 30)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
cam_at = mr.cam_at


def lc(u, e0, e1, g0, g1, fov=44, dur=3.0, near=0.05):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return cam_at(e, g, fov, near=near, far=3000)


def sh_e1(u, t):        # acilis: mahallede ev
    return dis_sahne(t, lc(u, (9, 5.5, 30), (7, 5.0, 26), (0, 3.0, 0), (0, 3.0, 0), 44))


def sh_k1(u, t):        # kesit: icerde yogun, disarida seyrek
    return kesit_sahne(t, lc(u, (5, 2.0, 34), (4, 1.8, 31), (0, -1.6, 0), (0, -1.6, 0), 46))


def sh_k2(u, t):        # ama ne kokusu ne rengi: oturma odasi
    return kesit_sahne(t, lc(u, (0.5, 2.2, 12.5), (0.0, 2.1, 11.5), (-1.2, 1.2, -1.4), (-1.2, 1.2, -1.4), 44), yer=0.0)


def sh_e2(u, t):        # EPA: ev, baska aci
    return dis_sahne(t, lc(u, (-12, 4.0, 22), (-10, 3.8, 20), (0, 3.0, 0), (0.5, 3.0, 0), 44))


def sh_y1(u, t):        # kayalarda uranyum ve radyum
    return kesit_sahne(t, lc(u, (-6, -5.5, 15), (-5, -5.6, 13.5), (-4, -6.6, 0), (-3.5, -6.6, 0), 44), ic=0.0, dis=0.0)


def sh_y2(u, t):        # dogal donusum: kaya yakin
    return kesit_sahne(t, lc(u, (3.5, -6.2, 11), (3.0, -6.0, 10), (6, -7.0, ZC), (6, -6.8, ZC), 42), ic=0.0, dis=0.0)


def sh_y3(u, t):        # radyoaktif gaz: toprak katmanlari
    return kesit_sahne(t, lc(u, (-9, -3.0, 15), (-8.5, -2.5, 14), (-8, -3.5, 0), (-8, -3.0, 0), 44), ic=0.0, dis=0.2)


def sh_y4(u, t):        # topraktan yukselir: yuzey + bodrum alti
    return kesit_sahne(t, lc(u, (7, -1.5, 18), (6, -1.0, 17), (2, -2.6, 0), (2, -2.4, 0), 44), ic=0.2, dis=0.5)


def sh_b1(u, t):        # zemindeki catlak
    return kesit_sahne(t, lc(u, (1.9, -1.1, 4.4), (1.7, -1.2, 4.0), (0.7, -HB, 0.6), (0.7, -HB, 0.6), 42), ic=0.5, dis=0.0)


def sh_b2(u, t):        # boru cevresindeki bosluk
    return kesit_sahne(t, lc(u, (0.9, -1.3, 1.4), (1.1, -1.4, 1.1), (2.4, -HB + 0.25, -1.0), (2.4, -HB + 0.25, -1.0), 42), ic=0.5, dis=0.0)


def sh_b3(u, t):        # duvar araligi: bodrum duvari ile zemin
    return kesit_sahne(t, lc(u, (-1.5, -1.4, 5.0), (-1.8, -1.5, 4.6), (-3.8, -2.0, -1.0), (-3.8, -2.0, -1.2), 42), ic=0.6, dis=0.0)


def sh_b4(u, t):        # iceride birikir: bodrum dolar
    return kesit_sahne(t, lc(u, (2.5, -0.2, 9.0), (2.0, -0.3, 8.0), (0, -1.3, -0.5), (0, -1.3, -0.5), 44), ic=0.4 + 0.6 * sm(u / 1.5))


def sh_k3(u, t):        # EPA: tum ev kesiti
    return kesit_sahne(t, lc(u, (-6, 2.0, 33), (-5, 1.8, 31), (0, -1.6, 0), (0, -1.6, 0), 46))


def sh_e3(u, t):        # cevresel radyasyonun en buyuk kaynagi: ev, genis
    return dis_sahne(t, lc(u, (14, 9, 28), (12, 8, 25), (0, 2.5, 0), (0, 2.5, 0), 46), gaz=1.0)


def sh_k4(u, t):        # zemin kat, kesit
    return kesit_sahne(t, lc(u, (1.5, 2.5, 13), (1.0, 2.4, 12), (-0.5, 1.2, -1.0), (-0.8, 1.2, -1.0), 44), yer=0.3)


def sh_k5(u, t):        # akciger kanseri: oturma odasi, iki kisi
    return kesit_sahne(t, lc(u, (-3.4, 2.0, 9.5), (-3.0, 2.0, 9.0), (-1.4, 1.2, -1.8), (-1.4, 1.2, -1.8), 42), yer=0.0)


def sh_e4(u, t):
    return dis_sahne(t, lc(u, (-6, 2.2, 16), (-5, 2.4, 15), (0, 3.2, 0), (0, 3.4, 0), 44))


def sh_t1(u, t):        # ne kadar var: bodrum, kit
    return kesit_sahne(t, lc(u, (3.5, -0.8, 6.5), (3.0, -0.9, 5.8), (1.3, -2.2, 1.0), (1.4, -2.3, 1.2), 42), kit_var=True, yer=0.4)


def sh_t2(u, t):        # tek yol olcmek: kit yakin
    return kesit_sahne(t, lc(u, (2.1, -2.05, 2.4), (1.95, -2.1, 2.2), (1.5, -2.5, 1.4), (1.5, -2.52, 1.4), 40), kit_var=True, yer=0.0)


def sh_t3(u, t):        # ucuz ve kolay: kisi kitin yaninda
    return kesit_sahne(t, lc(u, (4.0, -0.6, 6.0), (3.6, -0.7, 5.5), (1.7, -1.8, 1.4), (1.7, -1.8, 1.4), 42), kit_var=True,
                       kisi_kit=True, yer=0.0)


def sh_s1(u, t):        # azaltma sistemi: dis cephede boru + fan
    return dis_sahne(t, lc(u, (-10, 3.0, 6), (-9.5, 3.4, 5), (-4.2, 3.0, -2.6), (-4.2, 3.6, -2.6), 44), sistem=1.0)


def sh_s2(u, t):        # kesit: boru gazi cekiyor, ic azalir
    return kesit_sahne(t, lc(u, (-4, 1.5, 31), (-3, 1.4, 29), (-0.5, -1.0, 0), (-0.5, -1.0, 0), 46), sistem=sm(u / 1.2),
                       kit_var=True)


def sh_e5(u, t):        # gorunmeyen gaz: ev, son
    return dis_sahne(t, lc(u, (8, 4.5, 26), (6.5, 4.2, 23), (0, 3.0, 0), (0, 3.2, 0), 44), sistem=1.0)


def sh_t4(u, t):        # olculunce gorunur: kit
    return kesit_sahne(t, lc(u, (2.6, -1.6, 3.6), (2.3, -1.7, 3.2), (1.5, -2.5, 1.4), (1.5, -2.5, 1.4), 40), kit_var=True,
                       yer=0.0, sistem=1.0)


def sh_son(u, t):
    return dis_sahne(t, lc(u, (10, 6.5, 30), (9, 6.0, 28), (0, 3.0, 0), (0, 3.0, 0), 46), sistem=1.0)


SHOTS = [(-1.0, sh_e1), (2.9, sh_k1), (Z["ama"] - 0.1, sh_k2), (Z["amerikan"] - 0.1, sh_e2), (Z["kaya"] - 0.1, sh_y1),
         (Z["uranyum"] - 0.1, sh_y2), (Z["radyoaktif"] - 0.1, sh_y3), (Z["topraktan"] - 0.1, sh_y4),
         (Z["zemin"] - 0.1, sh_b1), (Z["boru"] - 0.1, sh_b2), (Z["duvar"] - 0.1, sh_b3), (Z["iceride"] - 0.1, sh_b4),
         (Z["ajansa"] - 0.1, sh_k3), (Z["cevreden"] - 0.1, sh_e3), (Z["kaynagi"] - 0.1, sh_k4), (Z["sigara"] - 0.1, sh_k5),
         (Z["ikinci"] + 0.1, sh_e4), (Z["peki"] - 0.1, sh_t1), (Z["bunu"] - 0.1, sh_t2), (Z["ajansa2"] - 0.1, sh_t3),
         (Z["seviye"] - 0.1, sh_s1), (Z["azaltma"] - 0.1, sh_s2), (Z["gorunmeyen"] - 0.1, sh_e5),
         (Z["olculunce"] - 0.1, sh_t4), (END0 + 1.6, sh_son)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def kutu_satir(img, t, a0, a1, rows, size, y0=420, x0=120, x1=960, r=0.25):
    k = win(t, a0, a1, r)
    koyu_kutu(img, x0, y0 - 70, x1, y0 - 70 + int(size * 1.18 * len(rows)) + 60, k)
    lines(img, rows, y0, k, size)


def yazilar(img, t):
    a = (1.0 - fade(t, Z["amerikan"] - 0.3, Z["amerikan"])) * fade(t, -0.2, 0.15)
    koyu_kutu(img, 80, 320, 1000, 720, a)
    lines(img, [("EVİN İÇİNDEKİ RADON", WHITE)], 400, a, 70)
    label(img, "DIŞARIDAKİNİN 3 KATI", 540, 515, a, 76, AMBER, F_XB)
    lines(img, [("KOKUSUZ · RENKSİZ", CYAN)], 640, a * fade(t, Z["ama"] - 0.1, Z["ama"] + 0.2), 66)
    k = win(t, 2.9, Z["amerikan"] - 0.1, 0.3) * (1 - fade(t, Z["ama"] - 0.2, Z["ama"] + 0.1))
    cardl(img, ["İç: 1,3 pCi/L · Dış: 0,4 pCi/L"], 540, 790, k, 44)
    kutu_satir(img, t, Z["amerikan"], Z["kaya"] - 0.1, [("ABD ÇEVRE KORUMA", CYAN), ("AJANSI (EPA)", CYAN)], 60)
    kutu_satir(img, t, Z["kaya"], Z["radyoaktif"] - 0.1, [("KAYA VE TOPRAKTAKİ", WHITE), ("URANYUM VE RADYUM", AMBER)], 70)
    kutu_satir(img, t, Z["radyoaktif"], Z["topraktan"] - 0.1, [("RADYOAKTİF", WHITE), ("BİR GAZ: RADON", AMBER)], 82)
    kutu_satir(img, t, Z["topraktan"], Z["zemin"] - 0.1, [("TOPRAKTAN", WHITE), ("YÜKSELİR", AMBER)], 96)
    kutu_satir(img, t, Z["zemin"], Z["boru"] - 0.1, [("1. ZEMİN", WHITE), ("ÇATLAKLARI", AMBER)], 92)
    kutu_satir(img, t, Z["boru"], Z["duvar"] - 0.1, [("2. BORU ÇEVRESİ", WHITE), ("BOŞLUKLAR", AMBER)], 84)
    kutu_satir(img, t, Z["duvar"], Z["iceride"] - 0.1, [("3. DUVAR", WHITE), ("ARALARI", AMBER)], 92)
    kutu_satir(img, t, Z["iceride"], Z["ajansa"] - 0.1, [("İÇERİDE", WHITE), ("BİRİKİR", AMBER)], 100)
    kutu_satir(img, t, Z["ajansa"], Z["sigara"] - 0.1, [("ÇEVREDEN ALINAN", WHITE), ("RADYASYONUN", WHITE),
                                                        ("EN BÜYÜK KAYNAĞI", AMBER)], 70)
    kutu_satir(img, t, Z["sigara"], Z["peki"] - 0.1, [("AKCİĞER KANSERİNİN", WHITE), ("2. NEDENİ", AMBER),
                                                     ("(SİGARADAN SONRA)", WHITE)], 66)
    kutu_satir(img, t, Z["peki"], Z["bunu"] - 0.1, [("EVDE", WHITE), ("NE KADAR VAR?", AMBER)], 92)
    kutu_satir(img, t, Z["bunu"], Z["ajansa2"] - 0.1, [("TEK YOL:", WHITE), ("ÖLÇMEK", AMBER)], 104)
    kutu_satir(img, t, Z["ajansa2"], Z["seviye"] - 0.1, [("ÖLÇÜM:", WHITE), ("UCUZ VE KOLAY", AMBER)], 92)
    kutu_satir(img, t, Z["seviye"], Z["gorunmeyen"] - 0.1, [("YÜKSEKSE:", WHITE), ("AZALTMA SİSTEMİ", AMBER)], 84)
    kutu_satir(img, t, Z["gorunmeyen"], END0 - 0.15, [("GÖRÜNMEYEN GAZ", WHITE), ("ÖLÇÜLÜNCE GÖRÜNÜR", AMBER)], 76, r=0.2)


def kapanis(img, t):
    ec = clamp01((t - END0) / 4.8)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    for _ in range(2):
        koyu_kutu(img, 60, 380, 1020, 760, fade(t, END0 - 1.4, END0 + 1.8))
        koyu_kutu(img, 250, 1615, 830, 1705, fade(t, Z["devami"] - 0.1, Z["devami"] + 0.3))
    label(img, "KAYNAKLAR", 540, 430, fade(t, END0 - 0.2, END0 + 0.1), 50, CYAN, F_B)
    rows = ["ABD Çevre Koruma Ajansı (EPA),", "Radionuclides: Radon", "EPA,", "Health Risk of Radon"]
    for i, r in enumerate(rows):
        label(img, r, 540, 520 + i * 56, fade(t, END0 - 0.1 + 0.08 * i, END0 + 0.25 + 0.08 * i), 36,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 7 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.3), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [129.6, 129.6, 129.8, 130.4, 131.1, 131.5, 131.0, 130.9, 130.7, 130.5, 130.3, 129.9, 126.8, 126.3, 125.6, 124.8, 124.0, 124.6, 126.4, 127.2, 128.1, 129.0, 127.9, 112.2, 110.7, 111.0, 113.8, 114.0, 114.4, 114.9, 115.3, 115.6, 125.1, 125.2, 125.5, 125.9, 125.1, 125.1, 130.4, 148.7, 150.9, 140.6, 123.4, 115.2, 115.0, 120.1, 126.2, 125.8, 125.2, 127.7, 134.0, 135.3, 129.6, 129.2, 129.2, 129.1, 119.6, 120.1, 120.8, 121.8, 128.7, 129.1, 128.7, 116.4, 116.1, 115.8, 115.5, 127.4, 134.8, 136.2, 138.1, 137.5, 138.8, 140.7, 142.9, 135.5, 137.1, 139.6, 136.2, 131.8, 123.0, 123.0, 122.9, 122.8, 114.9, 100.8, 100.8, 114.9, 126.7, 131.3, 131.2, 131.0, 131.4, 132.3, 133.6, 142.2, 142.0, 141.5, 130.5, 117.3, 106.2, 93.1, 85.7, 80.0, 74.6]   # 2026-12-06 ham olcum (NORM=0 olc, analiz turu 1 sonrasi)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.3), t)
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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "."), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_radon_3d", frame, NFRAMES, NAME)
