#!/usr/bin/env python3
"""Gercekci 3D Short: Kontrol odasi acik vanayi neden gormedi? (kontrol-odasi-acik-vanayi-neden-gormedi.mp4), 1080x1920,
KALITE=2, 60 fps. Sezon 2 Bolum 11 (Three Mile Island). 2026-12-20.

Kaynak (2026-12-20 acildi ve okundu): ABD NRC, "Backgrounder on the Three Mile Island Accident": "The valve should have
closed when the pressure fell to proper levels, but it became stuck open. Instruments in the control room, however,
indicated to the plant staff that the valve was closed."
Kullanim: WORK=.. KALITE=2 FPS=60 python render_tmi_kontrol_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_santral_elektrik_3d as se
import render_kontrol_cubugu_3d as kcub
import render_kaynar_su_3d as bwr
import render_basinc_kaynama_3d as rb
import acil as AC
import guvenlik as gv
import tmi

NAME = "kontrol-odasi-acik-vanayi-neden-gormedi"
K = Kisa(NAME,
         vurgu=["dördü", "kapalı", "açık", "1979.", "durdu", "kapandı", "açıldı", "takılı", "kapalı", "dışarı", "yoktu", "kıstı",
                "eridi", "yenilendi", "göstermedi", "kanalda", "takip"],
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on the Three Mile", MUTED, F_M),
                 ("Island Accident", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(kont=zt("Kontrol"), gost=zt("gösterge"), ama=zt("Ama"), yirmi=zt("28"), three=zt("Three"), besleme=zt("besleme"), turbin=zt("Türbin"),
         reaktor=zt("reaktör"), basinc=zt("Basınç"), tepe=zt("tepesindeki"), basinc2=zt("Basınç", 2), ama2=zt("ama", 2),
         amerikan=zt("Amerikan"), gostergeler=zt("göstergeler"), sogutma=zt("Soğutma"), kalpteki=zt("Kalpteki"),
         gorev=zt("Görevliler"), sandi=zt("sandı"), acil=zt("acil"), su=zt("Su", 2), kalp=zt("kalp"), kismen=zt("kısmen"),
         kaza=zt("Kazadan"), gost2=zt("göstergeler", 2), yani=zt("Yani"), ama3=zt("ama", 3))


def oda(t, cam, alarm=1.0, isik=1.0): return ciz(gv.kontrol_odasi(t, alarm, isik), cam, t)


def sh_o1(u, t): return oda(t, kc(u, (0.3, 1.9, 4.6), (0.15, 1.75, 3.5), (0, 1.45, -2.2), fov=58, dur=3.5))
def sh_o2(u, t): return oda(t, kc(u, (-2.6, 1.8, 1.6), (-2.0, 1.75, 1.2), (0.8, 1.5, -3.2), fov=56))
def sh_o3(u, t): return oda(t, kc(u, (2.9, 1.75, 2.2), (2.4, 1.7, 1.9), (-0.8, 1.45, -2.2), fov=54))
def sh_o4(u, t): return oda(t, kc(u, (-2.2, 2.2, 3.6), (-1.6, 2.1, 3.2), (0.2, 1.4, -2.0), fov=56), alarm=0.0, isik=1.5)
def sh_o5(u, t): return oda(t, kc(u, (1.4, 1.7, 1.0), (1.0, 1.65, 0.5), (-0.6, 1.6, -3.3), fov=54))


GC = {}


def _gost(u, t, e0, e1, **kw):
    cam = kc(u, e0, e1, (0, 1.42, 0), fov=44)
    GC["cam"] = cam
    return ciz(tmi.gosterge(t, **kw), cam, t)


def sh_g1(u, t): return _gost(u, t, (0.35, 1.55, 2.5), (0.12, 1.5, 1.95), alarm=1.0)
def sh_g2(u, t): return _gost(u, t, (-0.6, 1.6, 2.3), (-0.3, 1.5, 2.0), alarm=1.0)
def sh_g3(u, t): return _gost(u, t, (0.6, 1.6, 2.5), (0.35, 1.52, 2.2), yanan="acik", seviye=0.7 + 0.04 * math.sin(t * 1.5))


def _vana(u, t, e0, e1, g, acik, titre=0.0, fov=50):
    cam = kc(u, e0, e1, g, fov=fov)
    GC["vcam"] = cam
    return ciz(tmi.vana_sahne(t, acik, 1.0, titre), cam, t)


def sh_v1(u, t): return _vana(u, t, (1.2, 1.9, 8.4), (0.9, 1.6, 7.2), (0.5, 1.0, 0), 1.0)
def sh_v2(u, t): return _vana(u, t, (-1.4, 1.6, 8.2), (-0.9, 1.5, 7.4), (0.4, 1.0, 0), sm((u - 0.35) / 0.6))
def sh_v3(u, t): return _vana(u, t, (0.6, 1.3, 7.0), (0.4, 1.2, 6.2), (0.2, 0.9, 0), 1.0 - 0.28 * sm((u - 0.3) / 0.7))
def sh_v4(u, t): return _vana(u, t, (0.3, 1.1, 6.0), (0.2, 1.0, 5.2), (0.2, 0.8, 0), 0.72, 1.0)
def sh_v5(u, t): return _vana(u, t, (4.6, 2.0, 7.6), (4.0, 1.8, 7.0), (1.8, 1.1, 0), 0.8)
def sh_v6(u, t): return _vana(u, t, (-0.8, 1.5, 8.0), (-0.4, 1.3, 7.0), (0.5, 1.0, 0), 0.8, 0.5)


def sh_pompa(u, t):
    S = Sahne()
    tmi._ic(S, 1.0)
    S.add(BOX, TRS((0, -0.1, 0), s=(40, 0.2, 40)), tmi.ZEM)
    S.add(BOX, TRS((0, 5, -7), s=(40, 14, 0.4)), tmi.DUVAR)
    S.shadow_box = ((0, 1.5, 0), 7.0)
    d = clamp01(u / 1.1)
    tt = d - d * d / 2                              # yavaslayip durur
    for i, z in enumerate((-2.6, 0.6)):
        AC.yatay_pompa(S, TRS((0, 0.0, z)), 1.1 * tt, calisiyor=u < 0.5)
    S.light((1.5, 5.0, 5.0), 11.0, (1.0, 0.97, 0.92), 1.2)
    return ciz(S, kc(u, (3.2, 3.2, 7.2), (2.6, 2.9, 6.6), (0.1, 1.0, -0.6), fov=50), t)


def sh_turbin(u, t):
    d = clamp01(u / 1.6)
    return bwr.turbin_sahne(20 + 1.6 * (d - d * d / 2), bwr.kcam(u, (15.0, 7.5, 12.0), (14.0, 7.0, 11.0), (2.5, 3.0, 0), (3.5, 3.0, 0), 48), buhar_k=1 - d)


def sh_cubuk(u, t):
    return kcub.cubuk_sahne(t, kcub.ccam(u, (0.95, 4.3, 0.75), (0.85, 4.15, 0.68), (0, 4.0, 0), (0, 3.9, 0), 42), sm(u / 0.9), notron=1 - sm(u / 0.9))


def sh_kap1(u, t): return _kap(u, t, (2.4, 7.0, 13.5), (1.8, 6.6, 12.6), 1.0)
def sh_kap2(u, t): return _kap(u, t, (-2.0, 6.6, 12.8), (-1.5, 6.2, 11.8), 1 - 0.85 * sm(u / 1.5), isi=0.25 * sm(u / 1.5))
def sh_kap3(u, t): return _kap(u, t, (1.6, 6.8, 9.6), (1.2, 6.3, 8.4), 0.15, isi=0.25 + 0.6 * sm(u / 1.6), erime=sm((t - Z["kismen"]) / 1.0), g=4.0)


def _kap(u, t, e0, e1, sev, isi=0.0, erime=0.0, g=4.6):
    cam = kc(u, e0, e1, (0, g, 0), fov=50)
    GC["kcam"] = cam
    return ciz(tmi.kap_su(t, sev, isi, erime), cam, t)


def sh_hat(u, t): return ciz(tmi.su_hatti(t, 1 - 0.85 * sm(u / 1.3), 3.2 * sm(u / 1.3)), kc(u, (1.4, 3.6, 8.6), (1.0, 3.3, 7.8), (0.4, 1.3, 0), fov=52), t)


SHOTS = [(-1.0, sh_o1), (Z["kont"] - 0.1, sh_o5), (Z["gost"] - 0.3, sh_g1), (Z["ama"] - 0.1, sh_v1),
         (Z["yirmi"] - 0.1, sk.sh_son1), (Z["three"] - 0.1, sk.sh_dongu1), (Z["besleme"] - 0.1, sh_pompa),
         (Z["turbin"] - 0.1, sh_turbin), (Z["reaktor"] - 0.1, sh_cubuk),
         (Z["basinc"] - 0.1, rb.sh_e1), (Z["tepe"] - 0.3, sh_v2), (Z["basinc2"] - 0.1, sh_v3), (Z["ama2"] - 0.1, sh_v4),
         (Z["amerikan"] - 0.1, sh_o2), (Z["gostergeler"] - 0.1, sh_g2), (Z["sogutma"] - 0.1, sh_v5),
         (Z["kalpteki"] - 0.1, sh_kap1), (Z["gorev"] - 0.1, sh_o3), (Z["acil"] - 0.1, sh_hat),
         (Z["su"] - 0.1, sh_kap2), (Z["kalp"] - 0.1, sh_kap3),
         (Z["kaza"] - 0.1, sh_o4), (Z["gost2"] - 0.1, sh_g3),
         (Z["yani"] - 0.1, sh_o5), (Z["ama3"] - 0.1, sh_v6), (END0, sk.sh_son3)]


def _lambalar(img, t, a0, a1, yanan="kapali"):
    k = win(t, a0, a1, 0.15)
    if k > 0.003 and "cam" in GC:
        for p, s, c in ((tmi.P_KAPALI, "KAPALI", (70, 220, 120)), (tmi.P_ACIK, "AÇIK", (255, 120, 80))):
            on = (s == "KAPALI") == (yanan == "kapali")
            etiket(img, GC["cam"], (p[0], p[1] - 0.2, p[2]), s, k * (1.0 if on else 0.55), c if on else (150, 156, 166), 46)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["yirmi"] - 0.1, [("GÖSTERGE: KAPALI", (70, 220, 120), 88, None), ("VANA: AÇIK", AMBER, 116, None)])
    _lambalar(img, t, Z["gost"] - 0.2, Z["ama"] - 0.15)
    kutu(img, t, Z["yirmi"], Z["turbin"] - 0.1, [("28 MART 1979", CYAN, 80, None), ("THREE MILE ISLAND", WHITE, 74, None),
                                                 ("POMPALAR DURDU", AMBER, 78, Z["besleme"])])
    kutu(img, t, Z["turbin"], Z["basinc"] - 0.1, [("TÜRBİN KAPANDI", WHITE, 78, None), ("REAKTÖR KAPANDI", WHITE, 78, Z["reaktor"])])
    kutu(img, t, Z["basinc"], Z["basinc2"] - 0.1, [("BASINÇ YÜKSELDİ", AMBER, 80, None), ("VANA AÇILDI", WHITE, 88, Z["tepe"])])
    kutu(img, t, Z["basinc2"], Z["amerikan"] - 0.1, [("KAPANMALIYDI", WHITE, 84, None), ("AÇIK TAKILI KALDI", AMBER, 84, Z["ama2"])])
    kutu(img, t, Z["amerikan"], Z["kalpteki"] - 0.1, [("NRC'YE GÖRE", CYAN, 66, None), ("GÖSTERGE: KAPALI", (70, 220, 120), 80, None),
                                                      ("BUHAR DIŞARI AKIYOR", AMBER, 72, Z["sogutma"])])
    _lambalar(img, t, Z["gostergeler"], Z["sogutma"] - 0.15)
    kutu(img, t, Z["kalpteki"], Z["gorev"] - 0.1, [("KALPTE SU VAR MI?", WHITE, 80, None), ("GÖSTEREN CİHAZ YOK", AMBER, 78, None)])
    kutu(img, t, Z["gorev"], Z["su"] - 0.1, [("SANDILAR: KALP SUDA", WHITE, 74, None), ("ACİL SUYU KISTILAR", AMBER, 80, Z["acil"])])
    kutu(img, t, Z["su"], Z["kaza"] - 0.1, [("SU SEVİYESİ DÜŞTÜ", WHITE, 78, None), ("KALP KISMEN ERİDİ", AMBER, 84, Z["kalp"])])
    kutu(img, t, Z["kaza"], Z["yani"] - 0.1, [("KAZADAN SONRA", WHITE, 70, None), ("EĞİTİM YENİLENDİ", CYAN, 78, None),
                                              ("GÖSTERGELER İYİLEŞTİ", CYAN, 72, Z["gost2"])])
    _lambalar(img, t, Z["gost2"], Z["yani"] - 0.15, "acik")
    kutu(img, t, Z["yani"], END0, [("PANELE BAKTILAR", WHITE, 80, None), ("PANEL GÖSTERMEDİ", AMBER, 84, Z["ama3"])])


K.kur("render_tmi_kontrol_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
