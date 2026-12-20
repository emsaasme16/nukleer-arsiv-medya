#!/usr/bin/env python3
"""Gercekci 3D Short: Dunyada kac nukleer reaktor calisiyor? (dunyada-kac-nukleer-reaktor-calisiyor.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-20.

Kaynak (2026-12-20 acildi ve okundu): IAEA PRIS (pris-stats.iaea.org): "In Operation ... 419 reactors 31 countries",
"Under Construction ... 76 reactors 16 countries". World Nuclear Association: "about 9% of the world's electricity";
"Fourteen countries in 2025 produced at least one-quarter"; "Slovakia gets about two-thirds".
Kullanim: WORK=.. KALITE=2 FPS=60 python render_dunya_reaktor_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_santral_elektrik_3d as se
import render_santral_insaat_3d as ins
import render_kaynar_su_3d as bwr
import santral
import ova as OV

NAME = "dunyada-kac-nukleer-reaktor-calisiyor"
K = Kisa(NAME,
         vurgu=["419", "31", "tutuyor", "1969'dan", "inşaatı", ("76", "16"), "Türkiye", "elektrik", "%9'unu", "eşit",
                ("14", "dörtte"), "üçte", "çoğunu", "kanalda", "takip"],
         degistir={("dört", "yüz", "on", "dokuz"): "419", ("otuz", "bir"): "31", ("yetmiş", "altı"): "76", ("on", "altı"): "16",
                   ("on", "dört"): "14"},
         kaynak=[("IAEA PRIS: çalışan 419, inşaatta 76", WHITE, F_SB), ("World Nuclear Association: Nuclear", MUTED, F_M),
                 ("Power in the World Today", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ova=zt("ovaya"), dort=zt("dört"), ama=zt("Ama"), otuz=zt("otuz"), bu=zt("Bu"), ulus=zt("Uluslararası"), ajans=zt("Ajans,"),
         beri=zt("beri"), simdi=zt("Şimdi"), insa=zt("inşaatı"), yetmis=zt("Yetmiş"), onalti=zt("on", 2), turk=zt("Türkiye"),
         peki=zt("Peki"), dunya=zt("Dünya", 1), yakl=zt("yaklaşık"), dokuz=zt("%9'unu."), ama2=zt("Ama", 2), ondort=zt("On", 3),
         dortte=zt("dörtte"), slovak=zt("Slovakya'da"), ucte=zt("üçte"), yani=zt("Yani"), ama3=zt("ama", 3), isik=zt("ışıkların"))


def _ova(u, t, e0, e1, g0, g1=None, fov=50, ins_=False, dur=3.0):
    S = Sahne()
    sk.ortam(S)
    S.sky_zen, S.sky_hor = (0.14, 0.27, 0.55), (0.54, 0.64, 0.77)
    S.sun_dir = norm((0.62, 0.5, 0.38))
    S.ssao = 0.0
    S.exposure *= 0.95
    S.fog = (0.00032, 0.01, 0.0, 0.5)
    OV.ova(S, t, ins_)
    cam = kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=2.0, far=12000)
    c = np.array(g0, float)
    S.shadow_box = ((c[0], 0, c[2]), 620 if not ins_ else 560)
    return ciz(S, cam, t)


def sh_a1(u, t): return _ova(u, t, (-300, 150, 900), (-250, 165, 830), (-20, 0, 300), fov=52, dur=3.6)
def sh_a2(u, t): return _ova(u, t, (-120, 620, 1240), (-60, 720, 1330), (0, 0, 20), fov=50)
def sh_a3(u, t): return _ova(u, t, (-190, 46, 690), (-160, 48, 640), (40, 10, 300), fov=52)
def sh_i1(u, t): return _ova(u, t, (560, 170, 900), (620, 180, 840), (830, 10, 330), fov=52, ins_=True)
def sh_i2(u, t): return _ova(u, t, (700, 74, 700), (720, 78, 660), (850, 22, 380), fov=54, ins_=True)
def sh_i3(u, t): return _ova(u, t, (1500, 560, 1200), (1440, 590, 1230), (420, 0, 0), fov=52, ins_=True)
def sh_y1(u, t): return _ova(u, t, (430, 300, 1130), (330, 320, 1130), (0, 0, 180), fov=50)
def sh_son(u, t): return _ova(u, t, (-520, 240, 1000), (-480, 250, 980), (-60, 0, 150), fov=50, dur=4.0)


def _oda(S, p=1.0):
    ic_mekan(S, False)
    S.sky_zen, S.sky_hor = (0.26, 0.28, 0.33), (0.30, 0.32, 0.36)
    S.sun_dir = norm((0.4, 0.8, 0.5))
    S.sun_col = (1.5, 1.42, 1.28)
    S.exposure = 0.95 * p


def _kaide(u, t, e0, e1, g):
    S = Sahne()
    _oda(S)
    S.shadow_box = ((0, 0.5, 0), 11.0)
    OV.kaideler(S)
    return ciz(S, kc(u, e0, e1, g, fov=52), t)


def sh_k1(u, t): return _kaide(u, t, (1.5, 11.5, 19.0), (0.5, 12.5, 18.0), (0, 0, 0.4))
def sh_k2(u, t): return _kaide(u, t, (5.0, 3.4, 13.4), (3.4, 3.4, 13.6), (0.4, 0.8, 4.0))


def _arsiv(u, t, e0, e1, g0, g1):
    S = Sahne()
    _oda(S, 0.95)
    S.sun_col = (0.0, 0.0, 0.0)
    S.shadow_box = ((0, 1, -4), 8.0)
    OV.arsiv(S, t)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=58), t)


def sh_r1(u, t): return _arsiv(u, t, (0.5, 1.7, 5.0), (0.3, 1.65, 3.4), (-0.3, 1.45, -6), (-0.1, 1.45, -8))
def sh_r2(u, t): return _arsiv(u, t, (0.9, 1.6, 1.0), (0.9, 1.6, -0.8), (-1.6, 1.35, -1.4), (-1.6, 1.35, -3.2))


def _mah(u, t, yanan, e0, e1, g, p=1.0):
    S = Sahne()
    gece(S)
    S.exposure = 1.5
    S.ssao = 0.0
    S.amb = 1.8
    S.sun_dir = norm((-0.5, 0.6, 0.45))
    S.sun_col = (0.55, 0.64, 0.9)
    S.shadow_box = ((0, 0, 0), 190)
    OV.mahalle(S, t, yanan, p)
    return ciz(S, kc(u, e0, e1, g, fov=50, near=1.0, far=5000), t)


def sh_m1(u, t): return _mah(u, t, 9, (34, 190, 262), (24, 198, 256), (0, 0, 18), 0.25 + 0.75 * sm(u / 0.7))
def sh_m2(u, t): return _mah(u, t, 67, (-34, 62, 205), (-26, 68, 198), (0, 0, 70), 0.1 + 0.9 * sm(u / 0.9))
def sh_m3(u, t): return _mah(u, t, 67, (20, 190, 262), (10, 198, 256), (0, 0, 18))


SC = {}


def _sut(u, t, n, oran, e0, e1, g, fov=50, **kw):
    S = Sahne()
    _oda(S)
    S.shadow_box = ((0, 1.5, -1), 8.0)
    SC["P"] = OV.sutunlar(S, t, n, oran, **kw)
    SC["cam"] = cam = kc(u, e0, e1, g, fov=fov)
    return ciz(S, cam, t)


def sh_d1(u, t):      # esit degil: farkli doluluk (temsili)
    return _sut(u, t, 6, [0.67, 0.06, 0.30, 0.12, 0.42, 0.03], (2.4, 3.6, 9.6), (1.6, 3.4, 9.0), (0, 1.5, 0.4))


def sh_d2(u, t): return _sut(u, t, 14, 0.25 * sm(u / 0.9) + 0.001, (2.2, 7.0, 10.8), (1.4, 7.2, 10.4), (0, 0.9, -1.3), sol=4, aralik=1.4)
def sh_d3(u, t): return _sut(u, t, 14, 0.25, (-2.0, 3.6, 8.2), (-1.5, 3.4, 7.6), (0, 1.2, -0.6), sol=4, aralik=1.4)
def sh_d4(u, t): return _sut(u, t, 1, 0.667 * sm(u / 1.3) + 0.001, (0.9, 2.5, 7.4), (0.6, 2.3, 6.8), (0, 1.75, 1.5))


SHOTS = [(-1.0, sh_a1), (zt("nükleer") - 0.1, sh_y1), (Z["ova"] - 0.1, sh_a2), (Z["dort"] - 0.1, sh_a3), (Z["ama"] - 0.1, sh_k1), (Z["otuz"] - 0.2, sh_k2),
         (Z["bu"] - 0.1, sh_a3), (Z["ulus"] - 0.1, sh_r1), (Z["ajans"] - 0.1, sh_r2),
         (Z["beri"] - 0.5, sh_r1), (Z["simdi"] - 0.1, ins.sh_f1), (Z["insa"] + 0.5, sh_i1), (Z["yetmis"] - 0.1, sh_i2),
         (Z["onalti"] - 0.1, sh_i3), (Z["turk"] - 0.1, ins.sh_g2),
         (Z["peki"] - 0.1, (lambda u, t: bwr.turbin_sahne(t, bwr.kcam(u, (15.0, 7.5, 12.0), (14.0, 7.0, 11.0), (2.5, 3.0, 0), (3.5, 3.0, 0), 48)))),
         (Z["dunya"] - 0.1, se.sh_a2), (Z["yakl"] - 0.5, sh_m1),
         (Z["ama2"] - 0.1, sh_d1), (Z["ondort"] - 0.1, sh_d2), (Z["dortte"] - 0.2, sh_d3), (Z["slovak"] - 0.1, sh_d4),
         (Z["yani"] - 0.1, sh_y1), (Z["ama3"] - 0.1, sh_m2), (Z["isik"] + 0.8, sh_m3), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("419 REAKTÖR", AMBER, 128, None), ("TEK BİR OVADA", WHITE, 84, None)])
    kutu(img, t, Z["ama"], Z["bu"] - 0.1, [("AMA YALNIZ", WHITE, 78, None), ("31 ÜLKEDE", AMBER, 120, None)])
    kutu(img, t, Z["bu"], Z["simdi"] - 0.1, [("KAYITLARI TUTAN", WHITE, 70, None), ("ULUSLARARASI ATOM", CYAN, 74, Z["ulus"]), ("ENERJİSİ AJANSI", CYAN, 74, Z["ulus"])])
    kutu(img, t, Z["simdi"], Z["turk"] - 0.1, [("İNŞAATI SÜREN", WHITE, 76, None), ("76 REAKTÖR", AMBER, 112, Z["yetmis"]), ("16 ÜLKEDE", WHITE, 80, Z["onalti"])])
    kutu(img, t, Z["turk"], Z["peki"] - 0.1, [("TÜRKİYE", AMBER, 100, None), ("İLK SANTRALİNİ KURUYOR", WHITE, 64, None)])
    kutu(img, t, Z["peki"], Z["ama2"] - 0.1, [("DÜNYA ELEKTRİĞİNİN", WHITE, 74, None), ("YAKLAŞIK %9'U", AMBER, 104, Z["yakl"])])
    kutu(img, t, Z["ama2"], Z["ondort"] - 0.1, [("DAĞILIM", WHITE, 84, None), ("EŞİT DEĞİL", AMBER, 104, None)])
    kutu(img, t, Z["ondort"], Z["slovak"] - 0.1, [("14 ÜLKE", AMBER, 112, None), ("ELEKTRİĞİN EN AZ 1/4'Ü", WHITE, 68, Z["ondort"] + 0.8)])
    kutu(img, t, Z["slovak"], Z["yani"] - 0.1, [("SLOVAKYA", WHITE, 88, None), ("YAKLAŞIK 2/3", AMBER, 108, Z["ucte"])])
    kutu(img, t, Z["yani"], END0, [("REAKTÖR SAYISI AZ", WHITE, 78, None), ("AMA PAYI BÜYÜK", AMBER, 88, Z["ama3"])])


K.kur("render_dunya_reaktor_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
