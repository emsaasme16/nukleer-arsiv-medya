#!/usr/bin/env python3
"""Gercekci 3D Short: Buhar uretecinde kac boru var? (buhar-uretecinde-kac-boru-var.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Steam Generator Tube Issues"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-steam-generator-tube-issues
("They can be up to 70 feet tall and weigh as much as 800 tons"; "Steam generators hold from 3,000 to 16,000 tubes, each about three-quarters of
an inch in diameter"; "The original wall thickness limit for most PWRs was 60 percent of the original tube wall; tubes with walls thinner than
that are removed from service or repaired"; "removed from use by plugging"). 70 ft = 21,3 m; 3/4 inc = 1,9 cm.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_sg_borulari_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz
import birincil as B
import render_kapak_oyugu_3d as ko
import render_buhar_ureteci_3d as bu

NAME = "buhar-uretecinde-kac-boru-var"
K = Kisa(NAME,
         vurgu=["16.000'e", "2", "buhar", "21", "sıcak", "buhara", "karışmıyor.", "ince", "incelirse?", "denetleniyor.", "%60'ından", "devreden", "parmak", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Steam Generator Tube Issues notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), adi=zt("Adı"), boyu=zt("Boyu"), reak=zt("Reaktörden"), dis=zt("Dışarıdaki"), tur=zt("türbini"), iki=zt("İki"), ara=zt("Aralarında"),
         peki=zt("Peki"), amer=zt("Amerikan"), duz=zt("düzenli"), cogu=zt("Çoğu"), duv=zt("duvarın"), alt=zt("%60'ından"), onar=zt("onarılır"), tik=zt("Tıkanan"),
         dig=zt("diğerleri"), dev=zt("Dev", 2), baz=zt("bazen"))
TURN, MAV = (255, 160, 72), (110, 190, 255)
YES = (126, 232, 110)
METAL = Mat(srgb((184, 178, 166)), 0.42, 0.85, pat="fircali", scale=2.0)
METAL_K = Mat(srgb((206, 176, 128)), 0.6, 0.5)
AYNA = Mat(srgb((150, 152, 156)), 0.55, 0.75, pat="fircali", scale=0.8)
DELIK = Mat(srgb((20, 22, 26)), 0.95)


# ----------------------------------------------------------------- tup aynasi: binlerce boru agzi
ADIM, RT = 0.165, 0.052
_AY = [(i * ADIM + (j % 2) * ADIM / 2, j * ADIM * 0.866) for i in range(-26, 27) for j in range(-30, 31)]
_AY = np.array([(x, z) for x, z in _AY if math.hypot(x, z) < 3.85 and abs(z) > 0.12])


def _cogalt(tri, P):
    tri = np.asarray(tri, np.float32)
    out = np.repeat(tri[None], len(P), 0)
    out[:, :, 0] += P[:, None, 0]
    out[:, :, 2] += P[:, None, 1]
    return out.reshape(-1, 6)


def m_agiz(): return _cogalt(m_lathe([(RT * 0.72, 0.0), (RT * 0.72, 0.071), (RT * 0.78, 0.075), (RT * 0.94, 0.075), (RT, 0.071), (RT, 0.0)][::-1], 36, smooth=False), _AY)
def m_delik(): return _cogalt(m_lathe([(0.0, 0.004), (RT * 0.74, 0.004)], 20), _AY)


TIK = sorted(range(len(_AY)), key=lambda i: math.hypot(_AY[i][0] - 0.42, _AY[i][1] - 0.95))[:1][0]
TP = np.array([_AY[TIK][0], 0.0, _AY[TIK][1]])


def ayna(u, t, e0, e1, g0, g1=None, fov=46, sonda=None, tapa=None, dur=3.0):
    """yatay tup aynasi, ustten; sonda: 0..1 inen olcum ucu; tapa: 0..1 takilan tapa."""
    S = ko.hol(((0, 0, 0), 5.5), 0.95)
    S.add(("sg_disk", lambda: m_lathe([(0, 0), (4.1, 0), (4.1, -0.7), (0, -0.7)], 120, smooth=False)), np.eye(4), AYNA)
    S.add(("sg_kenar", lambda: m_lathe([(4.1, -0.9), (4.5, -0.9), (4.5, 0.55), (4.1, 0.55), (4.1, -0.9)], 120, smooth=False)), np.eye(4), ko.KP.CELIK_K)
    S.add(("sg_agiz", m_agiz), np.eye(4), METAL)
    S.add(("sg_delik", m_delik), TRS((0, 0.002, 0)), DELIK)
    S.add(BOX, TRS((0, 0.25, 0), s=(8.2, 0.5, 0.07)), ko.KP.CELIK_KESIT)
    if sonda is not None:
        y = 0.55 - 0.62 * sm(clamp01(sonda))
        S.add(CYL, TRS(tuple(TP + [0, y + 0.10, 0]), s=(0.030, 0.20, 0.030)), Mat(srgb((70, 210, 240)), 0.4, emi=(0.05, 0.5, 0.7)))
        S.add(("sg_kablo", lambda: m_tube(np.array([(0, 0.2, 0), (0, 0.7, 0), (0.05, 1.3, -0.05), (0.35, 2.0, -0.25), (1.2, 2.7, -0.7), (2.6, 3.0, -1.4)]), 0.020, 10)), TRS(tuple(TP + [0, y, 0])), Mat(srgb((226, 150, 40)), 0.6))
        S.light(tuple(TP + [0, 0.35, 0.2]), 0.9, (0.3, 0.85, 1.0), 0.9)
    if tapa is not None:
        y = 0.078 + 0.55 * (1 - sm(clamp01(tapa)))
        S.add(("sg_tapa", lambda: m_lathe([(0.0, -0.10), (RT * 0.55, -0.10), (RT * 0.72, 0.0), (RT * 1.02, 0.0), (RT * 1.02, 0.03), (RT * 0.8, 0.045), (0, 0.045)], 32, smooth=False)),
              TRS(tuple(TP + [0, y, 0])), Mat(srgb((214, 70, 48)), 0.45, 0.3, emi=(0.10, 0.02, 0.01)))
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, near=0.02, dur=dur), t)


def tp(d): return tuple(TP + np.array(d))


def sh_a1(u, t): return ayna(u, t, (1.2, 2.6, 5.4), (0.8, 4.2, 6.2), (0, 0.55, 0.6), (0, 0.3, 0.1), 50)
def sh_a2(u, t): return ayna(u, t, tp((0.35, 0.75, 1.05)), tp((0.20, 0.65, 0.85)), tp((0, 0.10, 0)), fov=42)
def sh_a3(u, t): return ayna(u, t, tp((0.70, 1.15, 1.75)), tp((0.50, 1.00, 1.45)), tp((0, 0.30, 0)), fov=42, sonda=u / 1.6)
def sh_a4(u, t): return ayna(u, t, tp((-0.55, 0.85, 1.05)), tp((-0.40, 0.75, 0.88)), tp((0, 0.14, 0)), fov=42, tapa=u / 0.9)
def sh_a5(u, t): return ayna(u, t, tp((-0.8, 1.2, 1.8)), (-0.6, 3.6, 5.6), tp((0, 0.25, 0)), (0, 0.4, 0.2), fov=48, tapa=1.0)


# ----------------------------------------------------------------- tek boru, buyutulmus kesit
YB = 3.4


def _kab(k):
    Y = np.linspace(-YB, YB, 90)
    ic, dis = 0.78, 1.0
    r = dis - (dis - ic) * 0.52 * k * np.exp(-((Y - 0.1) / 0.95) ** 4) * (1 + 0.10 * np.sin(9 * Y))
    A = np.linspace(math.pi, 2 * math.pi, 57)
    out, yuz = [], []
    dr = np.gradient(r, Y)
    for i in range(len(Y) - 1):
        for j in range(len(A) - 1):
            for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)):
                c, s = math.cos(A[q]), math.sin(A[q])
                out.append((r[p] * c, Y[p], r[p] * s, *norm((c, -dr[p], s))))
            for p, q in ((i, j), (i + 1, j + 1), (i + 1, j), (i, j), (i, j + 1), (i + 1, j + 1)):
                c, s = math.cos(A[q]), math.sin(A[q])
                out.append((ic * c, Y[p], ic * s, -c, 0, -s))
        for sg in (-1, 1):
            a, b, c_, d = (sg * ic, Y[i]), (sg * r[i], Y[i]), (sg * r[i + 1], Y[i + 1]), (sg * ic, Y[i + 1])
            for x, y in (a, b, c_, a, c_, d):
                yuz.append((x, y, 0.0, 0, 0, 1))
    return np.array(out, np.float32), np.array(yuz, np.float32)


_KB = {}
_RN = np.random.default_rng(5)
_P = _RN.uniform(0, 1, (150, 4))


def boru(u, t, e0, e1, g0, k=0.0, fov=44, sonda=None, isi=1.0):
    kk = int(round(50 * clamp01(k)))
    if kk not in _KB:
        _KB[kk] = _kab(kk / 50.0)
    S = ko.hol(((0, 0.4, 0), 4.6), 0.95)
    S.items = []                                             # hol yerine su alti fon
    S.bg = (0.030, 0.085, 0.140)
    S.add(BOX, TRS((0, 0, -5.5), s=(40, 30, 0.3)), Mat(srgb((30, 74, 112)), 0.95, emi=(0.004, 0.020, 0.036)))
    for x in (-3.1, 3.1, -5.9, 5.9):
        S.add(CYL, TRS((x, 0, -2.4), s=(1.0, 14, 1.0)), METAL)
    S.add(("sb_k%d" % kk, lambda kk=kk: _KB[kk][0]), np.eye(4), METAL)
    S.add(("sb_y%d" % kk, lambda kk=kk: _KB[kk][1]), np.eye(4), METAL_K.but(emi=(0.10, 0.07, 0.03)))
    for i in range(70):                                      # icte sicak su (kati isikli tanecik)
        q = _P[i]
        y = -YB + ((q[0] * 2 * YB + t * 1.5) % (2 * YB))
        r = 0.66 * math.sqrt(q[1])
        a = math.pi + math.pi * q[2]
        S.add(SPH, TRS((r * math.cos(a), y, r * math.sin(a) - 0.02), s=0.035 + 0.030 * q[3]), Mat((0.5, 0.2, 0.05), 0.5, emi=(1.0 * isi, 0.40 * isi, 0.08 * isi), cast=False))
    for i in range(90):                                      # dista kabarciklar
        q = _P[i + 60] if i + 60 < 150 else _P[i]
        x = (1.12 + 1.5 * q[1]) * (1 if i % 2 else -1)
        S.particle((x, -YB + ((q[0] * 2 * YB + t * 1.1 * (0.6 + q[2])) % (2 * YB)), 0.1 - 1.2 * q[3]), 0.05 + 0.09 * q[2], (0.80, 0.93, 1.0, 0.55), kind=2)
    if sonda is not None:
        y = 2.6 - 4.6 * sm(clamp01(sonda))
        S.add(CYL, TRS((0, y, -0.05), s=(0.52, 0.70, 0.52)), Mat(srgb((60, 66, 78)), 0.5, 0.4))
        for dy in (-0.18, 0.0, 0.18):
            S.add(CYL, TRS((0, y + dy, -0.05), s=(0.60, 0.07, 0.60)), Mat(srgb((70, 210, 240)), 0.4, emi=(0.08, 0.65, 0.90)))
        S.add(CYL, TRS((0, y + 5.4, -0.05), s=(0.10, 10.0, 0.10)), Mat(srgb((226, 150, 40)), 0.6))
        S.light((0, y, 0.6), 1.6, (0.3, 0.85, 1.0), 0.9)
    S.light((0, 0, 1.2), 3.0, (1.0, 0.65, 0.35), 0.45 * isi)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_b1(u, t): return boru(u, t, (1.6, 0.8, 7.8), (1.1, 0.5, 6.9), (0, 0.35, 0))
def sh_b2(u, t): return boru(u, t, (1.9, 0.9, 6.4), (1.5, 0.6, 5.6), (0.35, 0.40, 0), k=sm(clamp01((u - 0.3) / 1.6)))
def sh_b3(u, t): return boru(u, t, (-1.5, 0.8, 7.4), (-1.1, 0.6, 6.8), (0, 0.45, 0), sonda=u / 2.4)


def sh_b4(u, t):
    e0, e1, g = (1.5, 0.7, 5.6), (1.25, 0.55, 5.0), (0.55, 0.40, 0)
    img = boru(u, t, e0, e1, g, k=0.95)
    if NOTXT:
        return img
    cam = kc(u, e0, e1, g, fov=44)                           # duvar kalinligi olcusu
    for (a, b, y, txt, c, t0) in ((0.78, 1.0, -1.38, "%100", MAV, Z["duv"]), (0.78, 0.89, 0.12, "< %60", TURN, Z["alt"])):
        k = fade(t, t0 - 0.1, t0 + 0.2)
        if k > 0.01:
            P, Q = proj(cam, (a, y, 0.03)), proj(cam, (b, y, 0.03))
            ov = img.copy()
            for col, w in (((10, 16, 30), 14), (c, 7)):
                cv2.line(ov, (int(P[0]), int(P[1])), (int(Q[0]), int(Q[1])), col, w, cv2.LINE_AA)
                for R in (P, Q):
                    cv2.line(ov, (int(R[0]), int(R[1]) - 26), (int(R[0]), int(R[1]) + 26), col, w, cv2.LINE_AA)
            img = np.ascontiguousarray(blend(img, ov, k))
            blit(img, pill(txt, F_XB, 56, NAVYTXT, c, padx=26, pady=10, fill=c, fill_a=0.96), int(min(900, Q[0] + 150)), int(Q[1]), op=k)
    return img


# ----------------------------------------------------------------- boy karsilastirmasi (21 m)
_YAKIN = False


def sh_boy(u, t):
    S = ko.hol(((0, 9, 0), 15.0), 1.0)
    S.items = [it for it in S.items]
    S.add(BOX, TRS((0, 10, -9.2), s=(60, 40, 0.5)), ko.DUV)
    B.buhar_ureteci(S, TRS((0, 0.75, 0)), mat=Mat(srgb((176, 182, 190)), 0.7, 0.2, pat="boya", scale=0.6), ayrinti=False)
    for x in (-4.4,):                                        # 21 m cetvel
        S.add(BOX, TRS((x, 9.45, 0.6), s=(0.16, 21.3, 0.16)), Mat(srgb((240, 176, 60)), 0.6, emi=(0.16, 0.10, 0.02)))
        for i in range(0, 22):
            S.add(BOX, TRS((x + 0.35, -1.2 + i, 0.6), s=(0.75 if i % 5 == 0 else 0.4, 0.07, 0.10)), Mat(srgb((240, 200, 120)), 0.6, emi=(0.10, 0.07, 0.02)))
    doz.insan(S, TRS((3.2, -1.2, 2.6), ry(-2.6)), ust=srgb((214, 128, 40)), alt=srgb((52, 60, 78)), uzun_kol=True)
    if _YAKIN:
        return ciz(S, kc(u, (10.5, 3.0, 23.0), (9.5, 4.5, 21.5), (0.2, 11.5, 0), fov=54, far=400), t)
    return ciz(S, kc(u, (5.0, 6.0, 37.0), (4.0, 7.0, 35.0), (-0.4, 12.0, 0), fov=50, far=400), t)


def sh_boy0(u, t):
    global _YAKIN
    _YAKIN = True
    try:
        return sh_boy(u, t)
    finally:
        _YAKIN = False


SHOTS = [(-1.0, bu.sh_a1), (1.7, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["adi"] - 0.1, sh_boy0), (Z["boyu"] - 0.1, sh_boy), (Z["reak"] - 0.1, bu.sh_t1),
         (Z["dis"] - 0.1, bu.sh_t2), (Z["tur"] - 0.1, bu.sh_tb1), (Z["iki"] - 0.1, bu.sh_t3), (Z["ara"] - 0.1, sh_b1), (Z["peki"] - 0.1, sh_b2),
         (Z["amer"] - 0.1, sh_a3), (Z["duz"] - 0.3, sh_b3), (Z["cogu"] - 0.1, sh_a2), (Z["duv"] - 0.1, sh_b4), (Z["onar"] - 0.2, sh_a4), (Z["dig"] - 0.1, sh_a5),
         (Z["dev"] - 0.1, bu.sh_x1), (Z["baz"] - 0.1, sh_a2), (END0 - 0.1, bu.sh_r1)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU KABIN İÇİNDE", WHITE, 80, None), ("16.000 BORU", AMBER, 116, None), ("OLABİLİR", WHITE, 74, None)])
    kutu(img, t, Z["ama"], Z["adi"] - 0.1, [("AMA HER BİRİ", WHITE, 84, None), ("2 CM'DEN İNCE", AMBER, 104, Z["ama"] + 0.5)])
    kutu(img, t, Z["adi"], Z["reak"] - 0.1, [("BUHAR ÜRETECİ", CYAN, 92, None), ("BOYU 21 METREYE KADAR", WHITE, 64, Z["boyu"])])
    kutu(img, t, Z["reak"], Z["dis"] - 0.1, [("BORUNUN İÇİ:", WHITE, 80, None), ("REAKTÖR SUYU", TURN, 104, None)])
    kutu(img, t, Z["dis"], Z["iki"] - 0.1, [("BORUNUN DIŞI: TEMİZ SU", MAV, 66, None), ("BUHAR, TÜRBİNİ ÇEVİRİR", WHITE, 64, Z["tur"] - 0.2)])
    kutu(img, t, Z["iki"], Z["peki"] - 0.1, [("İKİ SU KARIŞMAZ", WHITE, 84, None), ("ARADA İNCE DUVAR VAR", AMBER, 68, Z["ara"])])
    kutu(img, t, Z["peki"], Z["amer"] - 0.1, [("YA DUVAR", WHITE, 84, None), ("İNCELİRSE?", (255, 96, 78), 116, Z["peki"] + 1.1)])
    kutu(img, t, Z["amer"], Z["cogu"] - 0.1, [("NRC'YE GÖRE", CYAN, 70, None), ("DÜZENLİ DENETİM ŞART", WHITE, 72, Z["duz"] - 0.3)])
    kutu(img, t, Z["cogu"], Z["tik"] - 0.1, [("SINIR: DUVARIN %60'I", WHITE, 72, None), ("ALTINDA: ONAR YA DA TIKA", AMBER, 60, Z["onar"] - 0.2)])
    kutu(img, t, Z["tik"], Z["dev"] - 0.1, [("TIKANAN BORU DURUR", (255, 96, 78), 70, None), ("DİĞERLERİ ÇALIŞIR", YES, 78, Z["dig"])])
    kutu(img, t, Z["dev"], END0, [("DEV SANTRAL", WHITE, 88, None), ("İNCE BORULARA GÜVENİR", AMBER, 66, Z["baz"])])


K.kur("render_sg_borulari_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
