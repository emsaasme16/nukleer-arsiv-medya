#!/usr/bin/env python3
"""Gercekci 3D Short: Santralin yaninda yasayan kac milirem alir? (santralin-yaninda-yasayan-kac-milirem-alir.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 17: santral yaninda yasamak; acilis kalibi: beklenmedik karsilastirma).
Kaynaklar (2026-12-19 nrc.gov'dan indirilip okundu):
- ABD NRC, "Backgrounder on Tritium, Radiation Protection Limits, and Drinking Water Standards": "12 times lower than the dose from a
  round-trip cross-country airplane flight (e.g., 4 mrem from Washington, D.C. to Los Angeles and back)"; "For liquid releases, such as
  diluted tritium, the ALARA annual offsite dose objective is 3 mrem to the whole body ... of someone living close to the plant boundary.";
  "the average U.S. citizen receives about 310 mrem annually from natural sources, mostly radon gas"; "Doses from tritium and nuclear power
  plant releases account for less than 0.1 percent of the total background dose".
Kullanim: WORK=... KALITE=2 FPS=60 python render_komsu_doz_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_radon_3d as rd
import render_denize_donen_su_3d as dz
import santral
import doz
import cevre
import ucak
import bulut

NAME = "santralin-yaninda-yasayan-kac-milirem-alir"
K = Kisa(NAME,
         vurgu=[("uçak", "santralin"), "4 milirem", "hedef", "3 miliremi", "310 milirem", "radon", "payı", "binde", "doğadan", "kanalda", "takip"],
         degistir={("dört", "milirem."): "4 milirem.", ("üç", "miliremi"): "3 miliremi", ("üç", "yüz", "on", "milirem."): "310 milirem."},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on Tritium, Radiation", MUTED, F_M),
                 ("Protection Limits, and Drinking Water", MUTED, F_M), ("Standards", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(bir=zt("bir"), bir2=zt("bir", 2), amerika=zt("Amerika'da"), gidis=zt("gidiş"), dort=zt("dört"), amer=zt("Amerikan"), sinir=zt("sınırında"), sant=zt("Santralin", 2), uc=zt("üç"), dog=zt("Doğadan"),
         uc2=zt("üç", 2), bunun=zt("Bunun"), peki=zt("Peki"), dogal=zt("Doğal"), binde=zt("binde"), yani=zt("Yani"), encok=zt("en"))


# ----------------------------------------------------------------- ucak: bulut denizinin ustunde
def ucus(t, e, g, fov=42):
    P = np.array((0.0, 11000.0, 0.0))
    S = Sahne()
    bulut.bulut_denizi(S, irtifa=11000, t=t, gunes=(-0.45, 0.42, 0.75), ruzgar=(230, 0, 6), adim=110)
    S.exposure, S.bloom, S.bloom_th, S.shadow_box = 0.56, 0.18, 2.6, (tuple(P), 42)
    ucak.ucak(S, TRS(tuple(P + (0, 0.5 * math.sin(t * 0.7), 0)), rx(0.02 * math.sin(t * 0.5))), t=t)
    return ciz(S, Cam(tuple(P + np.asarray(e, float)), tuple(P + np.asarray(g, float)), fov=fov, near=0.3, far=250000), t)


def uc_k(u, e0, e1, g, fov=42, dur=3.0):
    k = u / dur
    return lerp(e0, e1, k), g, fov


# ----------------------------------------------------------------- santral komsusu: cit disinda evler
EV = [((-62, 0, 128), 0.25, None, None), ((-84, 0, 136), -0.1, (188, 196, 204), (70, 74, 80)), ((-40, 0, 138), 0.1, (206, 186, 160), None), ((-100, 0, 122), 0.4, (214, 206, 190), (96, 70, 58))]
KCAM = dict(
    a1=((-86, 8.5, 172), (-80, 8.0, 166), (-40, 24, 30), None, 52, 3.0),
    a2=((-24, 4.6, 182), (-28, 4.6, 178), (-52, 15, 80), None, 50, 3.0),
    b1=((-150, 46, 210), (-140, 44, 200), (-40, 22, 40), None, 50, 3.0),
    c1=((-128, 5.0, 178), (-122, 4.8, 174), (-58, 17, 70), None, 52, 3.0),
    d1=((30, 60, 230), (18, 58, 220), (-40, 20, 20), None, 50, 3.0),
    son=((-170, 60, 240), (-160, 58, 230), (-40, 30, 20), None, 50, 4.0),
)
_GORUS = []
for e0, e1, g0, g1, fov, dur in KCAM.values():
    for k in (0.0, 1.0):
        _GORUS.append((tuple(lerp(e0, e1, k)), tuple(g0)))


def komsu(t, nm, u):
    e0, e1, g0, g1, fov, dur = KCAM[nm]
    cam = kc(u, e0, e1, g0, None, fov=fov, dur=dur, near=0.5, far=9000)
    S = Sahne()
    sk.ortam(S)
    S.ssao = 0.0
    S.parca_maskesiz = True
    I = np.eye(4)
    S.add(BOX, TRS((10, 0.05, 40), s=(260, 0.1, 9)), santral.ASFALT)
    S.add(BOX, TRS((15, 0.04, 0), s=(150, 0.08, 90)), ZEMIN_MAT)
    santral.containment_pwr(S, I)
    santral.building(S, TRS((52, 0, -2)), 58, 34, 38, santral.PANEL, doors=2, windows=6)
    santral.building(S, TRS((0, 0, -34)), 40, 22, 24, santral.PANEL_BEJ, windows=5)
    santral.building(S, TRS((-36, 0, 6)), 22, 18, 30, santral.BETON, windows=3)
    santral.cooling_tower(S, TRS((-40, 0, -190)), 150, steam=0.04, t=t, steam_col=(0.92, 0.93, 0.95), steam_a=0.6)
    santral.tank(S, TRS((95, 0, 30)), 7, 12)
    santral.fence(S, TRS((-10, 0, 66)), 220)
    for p, r, sv, ct in EV:
        kw = {}
        if sv:
            kw["renk"] = Mat(srgb(sv), 0.9, pat="boya")
        if ct:
            kw["cati"] = Mat(srgb(ct), 0.9, pat="beton")
        rd.ev(S, TRS(p, ry(r)), kesik=False, ic=False, t=t, **kw)
        S.add(BOX, TRS((p[0] + 1.5, 0.08, p[2] + 9), s=(1.3, 0.06, 10)), Mat(srgb((142, 138, 130)), 1.0, pat="beton"))
    S.add(BOX, TRS((-70, 0.07, 148.5), s=(320, 0.10, 6)), rd.YOL)
    doz.insan(S, TRS((-66.5, 0.1, 143.5), ry(2.4)), ust=srgb((150, 84, 66)), alt=srgb((52, 60, 78)), yuru=t * 4.5)
    doz.insan(S, TRS((-65.6, 0.1, 144.2), ry(2.4)), ust=srgb((72, 104, 92)), alt=srgb((70, 66, 62)), yuru=t * 4.5 + 1.2)
    bos = tuple((p[0], p[2], 13.0) for p, *_ in EV) + tuple((x, 148.5, 6.0) for x in range(-230, 91, 8)) + ((-66.0, 144.0, 8.0),)
    cevre.cevre_doldur(S, (0, 0, 0), 240.0, 5, "bina_gunduz", goz=cam.eye, t=t, gorus=_GORUS, bos=bos)
    S.shadow_box = ((-55, 8, 100), 95.0)
    return ciz(S, cam, t)


def sh_u1(u, t): return ucus(t, *uc_k(u, (-110, 24, 118), (-96, 22, 112), (2, -4, 0), 40))
def sh_u2(u, t): return ucus(t, *uc_k(u, (96, 16, 112), (86, 14, 112), (0, -3, 0), 42))
def sh_u3(u, t): return ucus(t, *uc_k(u, (-150, 46, -70), (-138, 42, -66), (6, -8, 0), 42))
def sh_u4(u, t): return ucus(t, *uc_k(u, (100, -10, 92), (90, -10, 92), (-2, 4, 0), 42))
def sh_k1(u, t): return komsu(t, "a1", u)
def sh_k2(u, t): return komsu(t, "a2", u)
def sh_k3(u, t): return komsu(t, "b1", u)
def sh_k4(u, t): return komsu(t, "c1", u)
def sh_k5(u, t): return komsu(t, "d1", u)
def sh_son(u, t): return komsu(t, "son", u)
def sh_w1(u, t): return dz.deniz_sahne(t, dz.dcam(u, (-250, 22, 30), (-240, 20, 20), (-175, 2, -40), fov=50), ilik=0.0)
def sh_w2(u, t): return dz.deniz_sahne(t, dz.dcam(u, (-330, 120, 120), (-310, 115, 100), (-60, 10, -30), fov=50), ilik=0.0)
def sh_r1(u, t): return rd.sh_k1(u, t)
def sh_r2(u, t): return rd.sh_y4(u, t)
def sh_r3(u, t): return rd.sh_e3(u, t)


SHOTS = [(-1.0, sh_u1), (Z["bir"] - 0.1, sh_u4), (Z["bir2"] - 0.1, sh_k1), (Z["amerika"] - 0.4, sh_u2), (Z["gidis"] + 0.2, sh_u3), (Z["amer"] - 0.1, sh_k3), (Z["sinir"] - 0.5, sh_k4), (Z["sant"] - 0.1, sh_w1), (Z["uc"] - 0.6, sh_w2),
         (Z["dog"] - 0.1, sh_r3), (Z["uc2"] - 0.3, sh_r1), (Z["bunun"] + 0.5, sh_r2), (Z["peki"] - 0.1, sh_k5), (Z["dogal"] - 0.1, sh_k2), (Z["yani"] - 0.1, sh_k1), (Z["encok"] - 0.1, sh_r3), (END0, sh_son)]


def cubuklar(img, t):
    """dogrusal doz olcegi (310 mrem = tam cubuk)."""
    a = win(t, Z["dort"] - 0.3, Z["yani"] - 0.1, 0.3)
    if a <= 0.003:
        return
    X0, WF = 110, 860.0
    rows = [("Kıyıdan kıyıya uçuş (gidiş dönüş) · ≈ 4", 4, WHITE, Z["dort"]),
            ("Santral sınırı, sudan gelen doz hedefi · 3 / yıl", 3, AMBER, Z["uc"]),
            ("Doğadan gelen doz · ≈ 310 / yıl", 310, CYAN, Z["uc2"])]
    n = sum(sm(clamp01((t - r[3] + 0.15) / 0.4)) for r in rows)
    ek = sm(clamp01((t - Z["binde"] + 0.2) / 0.3))
    koyu_kutu(img, 60, 320, 1020, int(420 + n * 118 + 30 + 118 * ek), a)
    label(img, "DOZ (milirem)", 540, 375, a, 48, CYAN, F_B)
    for i, (ad, v, col, tg) in enumerate(rows):
        k = a * fade(t, tg - 0.15, tg + 0.25)
        y = 450 + i * 118
        label(img, ad, 540, y, k, 38, WHITE, F_SB, 900)
        bar(img, X0, y + 52, max(6.0, WF * v / 310.0), sm(clamp01((t - tg + 0.1) / 0.8)), col, h=34, a=k)
    if ek > 0:
        label(img, "SANTRALLERİN PAYI: %0,1'DEN AZ", 540, 450 + 3 * 118 + 30, a * ek, 52, AMBER, F_B, 900)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["amerika"] - 0.4, [("HANGİSİ DAHA ÇOK", WHITE, 72, None), ("RADYASYON VERİR?", WHITE, 72, None), ("UÇAK MI, SANTRAL KOMŞULUĞU MU?", AMBER, 48, None)])
    kutu(img, t, Z["amerika"] - 0.3, Z["dort"] - 0.45, [("ABD'DE KIYIDAN KIYIYA", WHITE, 62, None), ("GİDİŞ DÖNÜŞ UÇUŞ", CYAN, 76, None)])
    cubuklar(img, t)
    kutu(img, t, Z["yani"], END0, [("SANTRAL KOMŞUSU BİLE", WHITE, 64, None), ("EN ÇOK DOZU", WHITE, 76, None), ("DOĞADAN ALIR", AMBER, 84, None)])


K.kur("render_komsu_doz_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
