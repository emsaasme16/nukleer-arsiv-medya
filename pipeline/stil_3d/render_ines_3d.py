#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer kaza olceginde bir basamak kac kat? (nukleer-kaza-olceginde-bir-basamak-kac-kat.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 15: kazalar nasil derecelendirilir; acilis: olcek soku).
Kaynak (2026-12-19 iaea.org'dan indirilip okundu): IAEA, "INES: The international nuclear and radiological event scale" (08-26941):
- "Events are classified on the scale at seven levels: Levels 1-3 are called "incidents" and Levels 4-7 "accidents". The scale is
  designed so that the severity of an event is about ten times greater for each increase in level on the scale."
- "Just like information on earthquakes or temperature would be difficult to understand without the Richter or Celsius scales, the INES
  Scale explains the significance of events from a range of activities"
- Ornekler: "Chernobyl, 1986" seviye 7; "Three Mile Island, USA, 1979 -- Severe damage to the reactor core." seviye 5.
- 5 ile 7 arasi iki basamak: 10 x 10 = yaklasik 100 kat (hesap).
Kullanim: WORK=... KALITE=2 FPS=60 python render_ines_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_cernobil_tahliye_3d as cr
import render_santral_elektrik_3d as se
import santral
import doz
import cevre

NAME = "nukleer-kaza-olceginde-bir-basamak-kac-kat"
K = Kisa(NAME,
         vurgu=["7 basamak", "10 katı", "Olay", "ciddi", "olay", "kaza", "beşinci", "yedinci", "iki", "100 kat", "basamağını", "kanalda", "takip"],
         degistir={("yedi", "basamak"): "7 basamak", ("on", "katı."): "10 katı.", ("yüz", "kat"): "100 kat"},
         kaynak=[("Uluslararası Atom Enerjisi Ajansı (IAEA):", WHITE, F_SB), ("INES: The International Nuclear and", MUTED, F_M),
                 ("Radiological Event Scale", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), adi=zt("Adı"), dep=zt("Depremdeki"), gibi=zt("gibi"), ilk=zt("İlk"), dort=zt("Dörtten"), ajans=zt("Uluslararası", 2), y79=zt("1979'daki"), besinci=zt("beşinci"),
         y86=zt("1986'daki"), yedinci=zt("yedinci"), arada=zt("Arada"), ama2=zt("Ama", 2), yuz=zt("yüz"), yani=zt("Yani", 2))

# ----------------------------------------------------------------- merdiven
RH, TD, SW = 0.95, 1.75, 5.2
RENK = [(54, 98, 116), (54, 98, 116), (54, 98, 116), (138, 112, 60), (142, 92, 50), (134, 66, 42), (116, 42, 38)]
BAS_M = [Mat(srgb(c), 0.92, 0.0, pat="beton", scale=0.8) for c in RENK]
UST_M = Mat(srgb((132, 130, 126)), 0.95, 0.0, pat="beton", scale=0.6)
YAN_M = Mat(srgb((150, 148, 142)), 0.95, 0.0, pat="beton", scale=0.35)
_GOR = []


def on_yuz(i):
    """i. basamagin (1..7) on yuz merkezi."""
    return np.array([0.0, (i - 0.5) * RH, -(i - 1) * TD + TD / 2 + 0.02])


def merdiven_sahne(t, cam, yak=(), kisi=1, poz=0.80):
    """yedi basamakli anit merdiven (meydan): 1-3 mavi, 4-7 sicak renkler; yak: parlatilan basamaklar {i: 0..1}."""
    S = Sahne()
    gunduz(S)
    S.exposure = poz
    S.bloom, S.bloom_th = 0.2, 2.5
    S.sun_dir = norm((0.45, 0.62, 0.70))
    S.sun_col = (2.5, 2.4, 2.2)
    S.shadow_box = ((0, 2, -4), 17.0)
    S.ssao = 0.0                                                          # alcak kamerada yere yalanci koyu leke veriyordu
    S.add(BOX, TRS((0, -0.10, 0), s=(46, 0.5, 46)), ZEMIN_MAT.but(col=srgb((72, 72, 72))))       # ust yuz y = 0,15 (arazinin ustunde)
    for k in range(-11, 12):                                              # doseme derzleri
        S.add(BOX, TRS((k * 2.0, 0.153, 4), s=(0.03, 0.008, 36)), Mat(srgb((34, 34, 36)), 1.0))
        S.add(BOX, TRS((0, 0.153, 4 + k * 1.6), s=(46, 0.008, 0.03)), Mat(srgb((34, 34, 36)), 1.0))
    yak = dict(yak)
    for i in range(1, 8):
        z = -(i - 1) * TD
        e = yak.get(i, 0.0)
        c = BAS_M[i - 1].col
        S.add(BOX, TRS((0, i * RH / 2, z), s=(SW, i * RH, TD)), BAS_M[i - 1].but(emi=tuple(1.0 * e * q for q in c)))
        S.add(BOX, TRS((0, i * RH + 0.03, z + 0.03), s=(SW + 0.06, 0.06, TD + 0.06)), UST_M)
    L = 7 * TD
    for s in (-1, 1):                                                     # yan duvarlar (egimli korkuluk)
        for i in range(1, 8):
            S.add(BOX, TRS((s * (SW / 2 + 0.35), (i * RH + 0.55) / 2, -(i - 1) * TD), s=(0.6, i * RH + 0.55, TD)), YAN_M)
    S.add(BOX, TRS((0, 7 * RH / 2, -L - 1.5), s=(SW + 1.3, 7 * RH, 4.5)), YAN_M)                     # ust sahanlik
    if kisi:
        yk = 0.15
        doz.insan(S, TRS((1.55, yk, 2.5 - 0.35 * min(t, 3.0)), ry(math.pi)), ust=srgb((60, 74, 98)), alt=srgb((48, 46, 50)), yuru=t * 3.2 if t < 3 else 0.0)
        if kisi > 1:
            doz.insan(S, TRS((-1.5, 0.15, 3.4), ry(math.pi - 0.2)), ust=srgb((150, 96, 70)), alt=srgb((60, 64, 72)))
    cevre.cevre_doldur(S, (0, 0, -4), 24.0, 33, "bina_gunduz", goz=cam.eye, t=t, gorus=_GOR, bos=((0.0, -4.0, 16.0), (0.0, 12.0, 12.0)))
    return ciz(S, cam, t)


MC = dict(
    a1=((1.6, 1.7, 10.5), (1.2, 2.0, 9.6), (0.0, 3.1, -4.0), (0.0, 3.3, -4.0), 54, 3.0),
    a2=((-6.6, 3.6, 10.2), (-5.8, 3.9, 9.8), (0.0, 2.9, -4.5), None, 54, 3.0),
    b1=((7.4, 6.0, 13.4), (6.6, 6.0, 13.4), (0.0, 4.3, -4.0), None, 52, 3.0),
    c1=((0.4, 3.4, 8.2), (0.2, 3.4, 7.6), (0.0, 2.55, -1.8), None, 50, 3.0),
    c2=((0.6, 6.6, 5.0), (0.2, 6.8, 4.4), (0.0, 5.5, -8.2), None, 50, 3.0),
    d1=((-1.6, 5.6, 4.6), (-1.2, 5.6, 4.0), (0.0, 4.6, -7.6), None, 50, 3.0),
    d2=((1.4, 7.4, 1.6), (1.0, 7.4, 1.0), (0.0, 6.2, -10.5), None, 50, 3.0),
    e1=((0.0, 5.8, 4.4), (0.0, 6.0, 3.8), (0.0, 5.1, -9.0), None, 48, 3.0),
    f1=((3.6, 1.6, 9.4), (3.2, 1.6, 8.9), (0.0, 3.5, -4.0), None, 58, 3.0),
    son=((0.8, 3.4, 13.0), (0.6, 3.6, 12.4), (0.0, 3.2, -4.0), None, 52, 4.0),
)
for e0, e1, g0, g1, fov, dur in MC.values():
    for k in (0.0, 1.0):
        _GOR.append((tuple(lerp(e0, e1, k)), tuple(g0 if g1 is None else g1)))


def mc(nm, u):
    e0, e1, g0, g1, fov, dur = MC[nm]
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.1, far=6000)


def yk(i0, i1, t, t0, adim=0.18, g=0.55):
    """i0..i1 basamaklari t0'dan itibaren sirayla parlar."""
    return {i: g * sm(clamp01((t - t0 - (i - i0) * adim) / 0.25)) for i in range(i0, i1 + 1)}


def sh_a1(u, t): return merdiven_sahne(t, mc("a1", u), yak=yk(1, 7, t, 0.3, 0.16, 0.4))
def sh_a2(u, t): return merdiven_sahne(t, mc("a2", u), yak=yk(1, 7, t, Z["adi"], 0.10, 0.25), kisi=2)
def sh_b1(u, t): return merdiven_sahne(t, mc("b1", u), kisi=2)
def sh_c1(u, t): return merdiven_sahne(t, mc("c1", u), yak=yk(1, 3, t, Z["ilk"] + 0.1), kisi=0)
def sh_c2(u, t): return merdiven_sahne(t, mc("c2", u), yak=yk(4, 7, t, Z["dort"] + 0.1), kisi=0)
def sh_d1(u, t): return merdiven_sahne(t, mc("d1", u), yak={5: 0.8 * sm(u / 0.4)}, kisi=0)
def sh_d2(u, t): return merdiven_sahne(t, mc("d2", u), yak={7: 0.9 * sm(u / 0.4)}, kisi=0)
def sh_e1(u, t): return merdiven_sahne(t, mc("e1", u), yak=yk(5, 7, t, Z["arada"], 0.35, 0.7), kisi=0)
def sh_f1(u, t): return merdiven_sahne(t, mc("f1", u), yak=yk(1, 7, t, Z["yani"], 0.12, 0.35))
def sh_son(u, t): return merdiven_sahne(t, mc("son", u), kisi=2)


# ----------------------------------------------------------------- on kat: kupler
KUP = [Mat(srgb((64, 150, 182)), 0.75, 0.0, pat="seramik", scale=1.5), Mat(srgb((206, 132, 58)), 0.75, 0.0, pat="seramik", scale=1.5),
       Mat(srgb((176, 60, 48)), 0.75, 0.0, pat="seramik", scale=1.5)]


def kup_sahne(t, cam, n1, n2, m1, m2, t0, hiz=0.9):
    """solda n1, sagda n2 kup (10'lu sutunlar); sagdakiler t0'dan itibaren yukaridan yerine iner."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.030, 0.036, 0.050)
    S.sun_dir = norm((0.5, 0.8, 0.7))
    S.sun_col = (1.6, 1.55, 1.45)
    S.amb, S.env, S.exposure = 0.75, 0.55, 0.95
    S.bloom, S.bloom_th = 0.2, 2.0
    S.shadow_box = ((0, 2.5, 0), 8.5)
    S.ssao_r = 0.3
    S.add(BOX, TRS((0, -0.1, 0), s=(60, 0.2, 60)), ZEMIN_MAT)
    S.add(BOX, TRS((0, 8, -9), s=(60, 18, 0.3)), Mat(srgb((74, 84, 98)), 0.97, pat="beton", scale=0.25))
    a = 0.52
    for q in range(n1):
        S.add(("kup", lambda: santral.m_chamfer_box(1, 1, 1, 0.05)), TRS((-2.1, 0.02 + a / 2 + q * a, 0.6), s=a * 0.94), m1)
    for q in range(n2):
        sut, kat = q // 10, q % 10
        k = sm(clamp01((t - t0 - hiz * q / n2) / 0.28))
        if k <= 0:
            continue
        x = (1.2 if n2 <= 10 else -1.25 + sut * a) 
        S.add(("kup", lambda: santral.m_chamfer_box(1, 1, 1, 0.05)), TRS((x, 0.02 + a / 2 + kat * a + (1 - k) * 1.6, 0.0), s=a * 0.94), m2)
    S.light((-3, 5, 5), 14.0, (1.0, 0.97, 0.92), 0.8)
    return ciz(S, cam, t)


def sh_q1(u, t): return kup_sahne(t, kc(u, (0.8, 3.6, 16.0), (0.2, 3.4, 15.0), (-0.45, 3.35, 0), fov=44, far=200), 1, 10, KUP[0], KUP[0], Z["ama"] - 0.1, 1.2)
def sh_q2(u, t): return kup_sahne(t, kc(u, (-0.8, 3.8, 18.2), (0.8, 3.6, 17.4), (0.62, 3.5, 0), fov=46, far=200), 1, 100, KUP[1], KUP[2], Z["ama2"] - 0.1, 1.5)


# ----------------------------------------------------------------- sismograf
KAGIT = Mat(srgb((206, 202, 188)), 0.95, 0.0, pat="kagit", scale=8.0)
MUREK = Mat(srgb((24, 32, 60)), 0.9)
GOV = Mat(srgb((70, 74, 80)), 0.7, 0.4, pat="fircali", scale=5.0)
PIR = Mat(srgb((176, 140, 80)), 0.5, 0.8, pat="fircali", scale=8.0)
AHS = Mat(srgb((96, 66, 44)), 0.8, 0.0, pat="ahsap", scale=3.0)


def genlik(a):
    """kayit: genelde sakin, belirli aci araliginda deprem dalgasi."""
    d = (a - 2.2) % (2 * math.pi)
    g = 0.0012 + 0.015 * math.exp(-d * 1.6) * (1 - math.exp(-d * 14))
    return g * (math.sin(a * 61) * 0.6 + math.sin(a * 97 + 1) * 0.4)


def m_iz(sat):
    x0 = -0.15 + sat * 0.05
    pts = []
    for j in range(721):
        a = 2 * math.pi * j / 720
        x = x0 + (genlik(a) if sat == 3 else 0.0012 * math.sin(a * 47 + sat) * math.sin(a * 5 + sat))
        pts.append((x, 0.1212 * math.sin(a), 0.1212 * math.cos(a)))
    return m_tube(np.array(pts), 0.0007, 5)


def sismo_sahne(t, cam):
    """tambur sismograf: donen kagitli silindir, ince igne; igne deprem dalgasini cizer."""
    S = Sahne()
    ic_mekan(S, warm=True)
    S.bg = (0.03, 0.03, 0.032)
    S.sun_dir = norm((0.5, 0.8, 0.55))
    S.sun_col = (1.5, 1.42, 1.3)
    S.amb, S.env, S.exposure = 0.65, 0.5, 0.9
    S.bloom, S.bloom_th = 0.15, 2.0
    S.shadow_box = ((0, 0.1, 0), 0.7)
    S.ssao_r = 0.03
    S.add(BOX, TRS((0, -0.03, 0), s=(4, 0.06, 2)), AHS)
    S.add(BOX, TRS((0, 0.8, -1.1), s=(5, 2.4, 0.05)), Mat(srgb((84, 92, 96)), 0.97, pat="boya", scale=0.6))
    S.add(BOX, TRS((0, 0.015, 0), s=(0.62, 0.03, 0.40)), GOV)
    for s in (-1, 1):
        S.add(BOX, TRS((s * 0.255, 0.12, 0), s=(0.022, 0.20, 0.10)), GOV)
        S.add(CYL, TRS((s * 0.272, 0.19, 0), rz(math.pi / 2), (0.022, 0.03, 0.022)), PIR)
    w = -0.9 * t                                                          # tambur donusu
    C = TRS((0, 0.19, 0), rx(w))
    S.add(CYL, C @ TRS((0, 0, 0), rz(math.pi / 2), (0.120, 0.47, 0.120)), KAGIT)
    for sat in range(7):
        S.add(("iz%d" % sat, lambda sat=sat: m_iz(sat)), C, MUREK)
    # igne: kagidin ustunde (a acisi sabit), altindaki izin genligiyle oynar
    a_ig = 1.05
    xi = -0.15 + 3 * 0.05 + genlik(a_ig + w)
    uc = np.array([xi, 0.19 + 0.1225 * math.sin(a_ig), 0.1225 * math.cos(a_ig)])
    S.add(CYL, TRS((0.20, 0.14, 0.17), s=(0.009, 0.26, 0.009)), PIR)
    S.add(CYL_LO, align((0.20, 0.275, 0.17), tuple(uc + np.array([0, 0.012, 0.004])), 0.0026), PIR)
    S.add(CYL_LO, align(tuple(uc + np.array([0, 0.012, 0.004])), tuple(uc), 0.0016), MUREK)
    S.add(SPH, TRS((0.20, 0.275, 0.17), s=0.011), PIR)
    S.light((0.5, 0.7, 0.6), 1.6, (1.0, 0.92, 0.8), 0.7)
    return ciz(S, cam, t)


def sh_s1(u, t): return sismo_sahne(t, kc(u, (-0.50, 0.60, 1.05), (-0.36, 0.54, 0.92), (0.0, 0.22, 0.0), fov=42, near=0.02, far=30))
def sh_s2(u, t): return sismo_sahne(t, kc(u, (-0.14, 0.50, 0.62), (-0.06, 0.48, 0.56), (0.0, 0.265, 0.03), fov=40, near=0.02, far=30))
def sh_tmi(u, t): return sk.sh_dongu1(u, t)
def sh_tmi2(u, t): return se.sh_n3(u, t)
def sh_cer(u, t): return cr.sh_p2(u, t)


SHOTS = [(-1.0, sh_a1), (zt("yalnızca") + 0.2, sh_a2), (Z["ama"] - 0.1, sh_q1), (Z["adi"] - 0.1, sh_b1), (Z["dep"] - 0.1, sh_s1), (Z["gibi"] - 0.1, sh_s2), (Z["ilk"] - 0.1, sh_c1),
         (Z["dort"] - 0.1, sh_c2), (Z["ajans"] - 0.1, sh_a2), (Z["y79"] - 0.1, sh_tmi), (Z["besinci"] - 0.3, sh_d1), (Z["y86"] - 0.1, sh_cer), (Z["yedinci"] - 0.3, sh_d2),
         (Z["arada"] - 0.1, sh_e1), (Z["ama2"] - 0.1, sh_q2), (Z["yani"] - 0.1, sh_f1), (END0, sh_son)]
KAM = {sh_a1: "a1", sh_a2: "a2", sh_b1: "b1", sh_c1: "c1", sh_c2: "c2", sh_d1: "d1", sh_d2: "d2", sh_e1: "e1", sh_f1: "f1"}


def basamak_no(img, t):
    """basamak numaralari: on yuze oturan 2B rakamlar (uzakliga gore boyut)."""
    if t >= END0:
        return
    i = max([j for j in range(len(SHOTS)) if SHOTS[j][0] <= t] or [0])
    t0, fn = SHOTS[i]
    if fn not in KAM:
        return
    t1 = SHOTS[i + 1][0]
    a = min(1.0, clamp01((t - t0) / 0.15) if i else 1.0, clamp01((t1 - 0.30 - t) / 0.12) if i + 1 < len(SHOTS) and SHOTS[i + 1][1] not in KAM else clamp01((t1 - 0.15 - t) / 0.15))
    if a <= 0:
        return
    cam = mc(KAM[fn], t - t0)
    for n in range(1, 8):
        p = on_yuz(n)
        x, yu = proj(cam, p + np.array([0, 0.5 * RH, 0]))
        _, ya = proj(cam, p - np.array([0, 0.5 * RH, 0]))
        if n > 1:                                                         # alt kenari onceki basamagin ucu ortebilir
            ya = min(ya, proj(cam, on_yuz(n - 1) + np.array([0, 0.5 * RH + 0.06, 0]))[1])
        h, y = ya - yu, 0.5 * (ya + yu)
        if h < 22 or not (0 < x < 1080) or y < 665 or 1290 < y < 1475 or y > 1880:
            continue
        blit(img, T(str(n), F_XB, 120, WHITE), int(x), int(y), op=a * 0.96, scale=min(1.6, h * 0.66 / 120))


def yazilar(img, t):
    basamak_no(img, t)
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("7 BASAMAK", AMBER, 120, None)])
    kutu(img, t, Z["ama"], Z["adi"] - 0.1, [("HER BASAMAK", WHITE, 80, None), ("≈ 10 KAT", AMBER, 130, None)])
    kutu(img, t, Z["adi"], Z["ilk"] - 0.1, [("ULUSLARARASI NÜKLEER", WHITE, 60, None), ("OLAY ÖLÇEĞİ (INES)", CYAN, 70, None), ("DEPREMDEKİ RICHTER GİBİ", AMBER, 54, Z["dep"])])
    kutu(img, t, Z["ilk"], Z["dort"] - 0.1, [("1 · 2 · 3", CYAN, 100, None), ("OLAY", WHITE, 96, None)])
    kutu(img, t, Z["dort"], Z["ajans"] - 0.1, [("4 · 5 · 6 · 7", AMBER, 100, None), ("KAZA", WHITE, 96, None)])
    kutu(img, t, Z["ajans"], Z["y79"] - 0.1, [("IAEA'NIN", CYAN, 80, None), ("ÖRNEKLERİ", WHITE, 80, None)])
    kutu(img, t, Z["y79"], Z["y86"] - 0.1, [("THREE MILE ISLAND · 1979", WHITE, 54, None), ("5. BASAMAK", AMBER, 100, Z["besinci"] - 0.2)])
    kutu(img, t, Z["y86"], Z["arada"] - 0.1, [("ÇERNOBİL · 1986", WHITE, 70, None), ("7. BASAMAK", (255, 110, 84), 100, Z["yedinci"] - 0.2)])
    kutu(img, t, Z["arada"], Z["ama2"] - 0.1, [("ARADA 2 BASAMAK", WHITE, 76, None)])
    kutu(img, t, Z["ama2"], Z["yani"] - 0.1, [("10 × 10", WHITE, 84, None), ("≈ 100 KAT", AMBER, 130, None)])
    kutu(img, t, Z["yani"], END0, [("ÖNCE SOR:", WHITE, 84, None), ("KAÇINCI BASAMAK?", AMBER, 76, None)])


K.kur("render_ines_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
