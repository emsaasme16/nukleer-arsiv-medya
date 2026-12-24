#!/usr/bin/env python3
"""Gercekci 3D Short: Bir nukleer santral 80 yil calisabilir mi? (nukleer-santral-80-yil-calisabilir-mi.mp4), 1080x1920, KALITE=2, 60 fps.
2026-12-24. Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Subsequent License Renewal"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-subsequent-license-renewal
("Almost every U.S. commercial nuclear power plant operates under a renewed license, valid for up to 60 years"; "potential operation of up to
80 years"; "Economic and antitrust considerations, not limitations of nuclear technology, determined the original 40-year term"; "reactor
parts, concrete containment structures, piping and electrical cables"; "within 18 months").
Kullanim: WORK=.. KALITE=2 FPS=60 python render_santral_80_yil_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import doz
import render_kapak_oyugu_3d as ko
import render_sogutma_kulesi_3d as sk
import render_bariyer_3d as rb
import render_operator_lisansi_3d as op
L = ko.L

NAME = "nukleer-santral-80-yil-calisabilir-mi"
K = Kisa(NAME,
         vurgu=["40", "80", "teknik", "ekonomi", "20", "80.", "60", "yaşlanan", "programlarla", "güvenlik", "18", "uzun", "kanalda", "takip"],
         kaynak=[("Nükleer Düzenleme Kurulu (NRC)", WHITE, F_SB), ("Subsequent License Renewal notu", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), kirk=zt("40", 2), tek=zt("teknik"), amer=zt("Amerikan"), eko=zt("ekonomi"), lis=zt("Lisans"), yir=zt("20"), k40=zt("40", 3), k60=zt("60"),
         k80=zt("80", 2), ad=zt("Amerika'daki"), alt=zt("60", 2), peki=zt("Peki"), reak=zt("Reaktör"), bet=zt("beton"), bor=zt("borular"), kab=zt("kablolar"),
         her=zt("Her", 2), cev=zt("çevre"), hed=zt("Hedef,"), yani=zt("Yani"), onu=zt("onu"))
YES = (126, 232, 110)


# ----------------------------------------------------------------- 40 / 60 / 80 yil sutunlari
def sutunlar(u, t, e0, e1, g0, ks, fov=48):
    S = ko.hol(((0, 3.0, -3.0), 15.0), 0.95)
    for i, (y, h, c) in enumerate(((40, 2.0, (0.10, 0.38, 0.85)), (60, 3.0, (0.10, 0.62, 0.70)), (80, 4.0, (0.95, 0.50, 0.12)))):
        k = max(0.02, sm(clamp01(ks[i])))
        x = (i - 1) * 1.75
        S.add(BOX, TRS((x, -1.13, 0), s=(1.62, 0.16, 1.5)), ko.KP.CELIK_KESIT)
        S.add(BOX, TRS((x, -1.05 + h * k / 2, 0), s=(1.42, h * k, 1.2)), Mat(tuple(0.35 * q for q in c), 0.7, 0.05, emi=tuple(0.20 * q for q in c)))
        if k > 0.5:
            q = (k - 0.5) * 2
            L.yazi(S, TRS((x, -1.05 + h * k - 0.62, 0.61), s=(q, q, 1)), str(y), 1.00, L.KREM, font="Poppins-ExtraBold.ttf")
            L.yazi(S, TRS((x, -1.05 + h * k - 1.22, 0.61), s=(q, q, 1)), "YIL", 0.46, L.KREM, font="Poppins-ExtraBold.ttf")
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_s1(u, t): return sutunlar(u, t, (2.4, 2.4, 12.6), (1.6, 2.1, 11.6), (0, 1.45, 0), (1, u / 0.7 - 0.1, u / 0.7 - 0.9))
def sh_s2(u, t): return sutunlar(u, t, (-2.0, 2.2, 12.4), (-1.2, 2.0, 11.6), (0, 1.45, 0), tuple((t - Z[k] + 0.12) / 0.45 for k in ("k40", "k60", "k80")))


# ----------------------------------------------------------------- lisans dosyasi
def dosya(u, t, bas, buyuk, alt, e0, e1, g0, h=0.15, fov=44):
    S = Sahne()
    L._ic(S, 1.0)
    S.ssao = 0.0
    S.sun_col = (1.3, 1.25, 1.18)
    S.shadow_box = ((0, 0.05, 0), 0.9)
    S.add(BOX, TRS((0, -0.02, 0), s=(5, 0.04, 4)), Mat(srgb((74, 84, 98)), 0.9, 0.0, pat="kagit", scale=3.0))
    S.light((-0.4, 0.8, 0.3), 2.0, (1.0, 0.96, 0.88), 0.6)
    n = 12
    S.add(BOX, TRS((0, 0.004 + (n - 1) * 0.00325, 0), s=(0.425, n * 0.0065 - 0.002, 0.565)), L.KAGIT)       # yigin ici dolu
    for i in range(12):
        S.add(BOX, TRS((0.004 * math.sin(i * 2.3), 0.004 + i * 0.0065, 0.004 * math.cos(i * 1.7)), ry(0.005 * math.sin(i * 3.1)), (0.44, 0.006, 0.58)),
              L.KAGIT.but(col=tuple(c * (0.84 + 0.16 * ((i * 5) % 7) / 6) for c in L.KAGIT.col)))
    P = TRS((0, 0.004 + 12 * 0.0065, 0), rx(-math.pi / 2))
    S.add(BOX, P @ TRS(s=(0.44, 0.58, 0.004)), L.KAGIT)
    S.add(BOX, P @ TRS((0, 0.225, 0.003), s=(0.44, 0.13, 0.003)), L.LACI)
    L.yazi(S, P @ TRS((0, 0.225, 0.006)), bas, min(0.062, 0.62 / len(bas)), L.KREM, font="Poppins-ExtraBold.ttf")
    q = sm(clamp01((u - 0.2) / 0.4))
    if q > 0.02:
        L.yazi(S, P @ TRS((0, 0.045, 0.004), s=(q, q, 1)), buyuk, h, L.MAVI_Y, font="Poppins-ExtraBold.ttf")
        L.yazi(S, P @ TRS((0, -0.075, 0.004), s=(q, q, 1)), alt, min(0.044, 0.60 / len(alt)), L.MUREK)
    for i in range(3):
        S.add(BOX, P @ TRS((0, -0.15 - i * 0.034, 0.003), s=(0.34 - 0.05 * i, 0.005, 0.001)), Mat(srgb((150, 148, 140)), 0.95, cast=False))
    return ciz(S, kc(u, e0, e1, g0, fov=fov, near=0.02), t)


def sh_d1(u, t): return dosya(u, t, "İLK LİSANS", "40 YIL", "TEKNİK SINIR DEĞİL", (0.30, 1.05, 0.84), (0.20, 0.98, 0.74), (0, 0.14, -0.06), 0.115)
def sh_d2(u, t): return dosya(u, t, "LİSANS UZATMA", "+20 YIL", "HER SEFERİNDE", (-0.30, 1.05, 0.84), (-0.20, 0.98, 0.74), (0, 0.14, -0.06), 0.100)
def sh_d3(u, t): return dosya(u, t, "İNCELEME HEDEFİ", "18 AY", "GÜVENLİK VE ÇEVRE", (0.26, 1.05, 0.84), (0.16, 0.98, 0.74), (0, 0.14, -0.06), 0.125)


# ----------------------------------------------------------------- kablo galerisi
_KC = [Mat(srgb(c), 0.75, 0.0) for c in ((34, 36, 42), (150, 48, 40), (44, 84, 140), (196, 150, 44), (58, 112, 74), (92, 96, 104))]


def sh_kablo(u, t):
    S = ko.hol(((0, 0.8, 0), 4.5), 0.95)
    CK = Mat(srgb((150, 156, 164)), 0.6, 0.5)
    for j, y in enumerate((0.05, 1.05, 2.05)):
        for z in (-1.35, -0.45):
            S.add(BOX, TRS((0, y, z), s=(24, 0.12, 0.05)), CK)
        for i in range(-12, 13):
            S.add(BOX, TRS((i * 0.9, y - 0.03, -0.9), s=(0.05, 0.04, 0.9)), CK)
        for i in range(9):
            pts = [(x, y + 0.045 + 0.025 * math.sin(x * 1.3 + i), -1.28 + i * 0.094 + 0.012 * math.sin(x * 0.9 + i * 2)) for x in np.linspace(-11, 11, 40)]
            S.add(("s80_kb%d_%d" % (j, i), lambda pts=pts: m_tube(np.array(pts), 0.036, 8)), np.eye(4), _KC[(i * 5 + j) % 6])
    for i in range(-3, 4):
        S.add(BOX, TRS((i * 3.0, 0.9, -1.45), s=(0.10, 4.4, 0.10)), ko.SARI_)
    doz.insan(S, TRS((-0.5, -1.2, 0.55), ry(math.pi - 0.15)), ust=srgb((214, 128, 40)), alt=srgb((52, 60, 78)), uzun_kol=True, eller=((-0.10, 1.42, 0.42), (0.14, 1.20, 0.34)))
    S.light((0.4, 2.0, 0.4), 2.6, (1.0, 0.95, 0.8), 0.7)
    return ciz(S, kc(u, (4.6, 3.6, 5.6), (3.9, 3.4, 5.0), (0.1, 1.25, -0.9), fov=48), t)


SHOTS = [(-1.0, sk.sh_a1), (1.6, sk.sh_reaktor), (Z["ama"] - 0.1, sh_s1), (Z["kirk"] - 0.1, sh_d1), (Z["amer"] - 0.1, sk.sh_dongu1), (Z["eko"] - 0.2, sk.sh_dongu3),
         (Z["lis"] - 0.1, sh_d2), (Z["k40"] - 0.15, sh_s2), (Z["ad"] - 0.1, sk.sh_nrc2), (Z["alt"] - 0.2, sk.sh_gol2), (Z["peki"] - 0.1, rb.sh_k1),
         (Z["reak"] - 0.1, rb.sh_k3), (Z["bet"] - 0.1, rb.sh_a3), (Z["bor"] - 0.1, rb.sh_k2), (Z["kab"] - 0.15, sh_kablo), (Z["her"] - 0.1, op.sh_g2),
         (Z["cev"] - 0.1, sk.sh_gol1), (Z["hed"] - 0.1, sh_d3), (Z["yani"] - 0.1, sk.sh_dongu2), (Z["onu"] - 0.1, sk.sh_nrc1), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("BU SANTRALİN İLK LİSANSI", WHITE, 62, None), ("40 YIL", CYAN, 128, None)])
    kutu(img, t, Z["ama"], Z["kirk"] - 0.1, [("AMA ÇALIŞABİLİR:", WHITE, 78, None), ("80 YILA KADAR", AMBER, 100, Z["ama"] + 0.4)])
    kutu(img, t, Z["kirk"], Z["amer"] - 0.1, [("40 YIL", CYAN, 100, None), ("TEKNİK SINIR DEĞİL", WHITE, 80, Z["tek"])])
    kutu(img, t, Z["amer"], Z["lis"] - 0.1, [("NRC: SÜREYİ BELİRLEYEN", CYAN, 62, None), ("EKONOMİ VE REKABET", AMBER, 80, Z["eko"])])
    kutu(img, t, Z["lis"], Z["k40"] - 0.15, [("HER UZATMA", WHITE, 84, None), ("+20 YIL", AMBER, 120, Z["yir"])])
    kutu(img, t, Z["k40"] - 0.05, Z["ad"] - 0.1, [("40 · 60 · 80", AMBER, 120, None)])
    kutu(img, t, Z["ad"], Z["peki"] - 0.1, [("ABD SANTRALLERİNİN", WHITE, 72, None), ("NEREDEYSE TAMAMI", CYAN, 82, Z["ad"] + 1.1), ("60 YILA KADAR LİSANSLI", AMBER, 66, Z["alt"])])
    kutu(img, t, Z["peki"], Z["reak"] - 0.1, [("YAŞLANAN PARÇALAR", WHITE, 78, None), ("NE OLACAK?", AMBER, 108, Z["peki"] + 1.2)])
    kutu(img, t, Z["reak"], Z["her"] - 0.1, [("ÖZEL PROGRAMLARLA", WHITE, 74, None), ("SÜREKLİ İZLENİYOR", YES, 82, None)])
    kutu(img, t, Z["her"], Z["yani"] - 0.1, [("HER UZATMADAN ÖNCE", WHITE, 72, None), ("GÜVENLİK + ÇEVRE", YES, 84, Z["her"] + 1.1), ("HEDEF: 18 AY", AMBER, 84, Z["hed"])])
    kutu(img, t, Z["yani"], END0, [("BUGÜNKÜ REAKTÖR", WHITE, 82, None), ("ONU KURANDAN UZUN ÇALIŞABİLİR", AMBER, 50, Z["onu"])])


K.kur("render_santral_80_yil_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
