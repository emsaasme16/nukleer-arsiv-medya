#!/usr/bin/env python3
"""Gercekci 3D Short: Yeni reaktor kurmadan guc nasil artti?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, "Backgrounder on Power Uprates for Nuclear Plants"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-power-uprates-for-nuclear-plants
Gosterge, boru ve belgeler temsili; %2 ve %20 bloklari gercek orandadir.
"""
from maket2 import *
import render_yakit_demeti_3d as yd
import render_turbin_hiz_3d as tb
import render_pompa_3d as pm
import render_santral_elektrik_3d as se

NAME = "yeni-reaktor-kurmadan-guc-nasil-artti"
K = Kisa(NAME, vurgu=['sekiz', 'Nasıl', 'gücünü', ('izin', 'yüksek'), 'onaylamadan', '171', "%2'den", ('hassas', 'belirsizlik'), "%20'ye", ('türbin', 'jeneratör'), ('taze', 'yakıt'), ('ısı', 'buhar', 'elektrik'), 'kanalda', 'takip'],
         kaynak=YAV + [("Power Uprates notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(nas=zt("Nasıl"), var=zt("Var"), her=zt("Her"), kur=zt("Kurul"), y22=zt("2022'nin"), kuc=zt("küçük"), suy=zt("Suyun"), hes=zt("hesaptaki"), buy=zt("büyük"), yir=zt("%20'ye"), bun=zt("Bunun"), pom=zt("pompa"),
         jen=zt("jeneratör"), rea=zt("Reaktöre"), isi=zt("ısı"), buh=zt("buhar"), ele=zt("elektrik"))


def sekiz(u, t, e0, e1, g0, fov=46):
    S = ko.hol(((0, 0.0, 0), 5.0), 1.0)
    n = 0
    for z in (1.5, 0.25, -1.0, -2.25):
        for x in (-0.95, 0.95):
            k = sm(clamp01((u - 0.16 * n) / 0.35))
            n += 1
            S.add(CYL, TRS((x, -1.14, z), s=(0.80, 0.12, 0.62)), r((66, 78, 94)))
            if k > 0.02:
                maket(S, TRS((x + 0.08, -1.08, z), s=0.60 * k))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return sekiz(u, t, (1.4, 4.4, 11.0), (1.0, 4.0, 10.2), (0.0, -0.25, -0.2))
def sh_a2(u, t): return sekiz(u + 5, t, (-2.4, 2.6, 10.4), (-1.9, 2.4, 9.7), (0.0, -0.05, -0.2), 46)


def gost(u, t, e0, e1, g0, q0, q1, fov=46, titre=0.0):
    S = ko.hol(((0, 0.6, 0), 4.0), 1.0)
    q = q0 + (q1 - q0) * sm(clamp01(u / 1.8)) + titre * math.sin(t * 9)
    kadran(S, TRS((0, 0.72, 0), s=1.12), q)
    S.add(CYL, TRS((0, -0.95, -0.15), s=(0.12, 0.6, 0.12)), L.CEL)
    S.add(CYL, TRS((0, -1.16, -0.1), s=(0.7, 0.08, 0.5)), r((66, 78, 94)))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_k1(u, t): return gost(u, t, (-1.4, 1.3, 9.2), (-1.0, 1.2, 8.6), (0, 0.98, 0), 0.38, 0.62)
def sh_k2(u, t): return gost(u, t, (1.7, 1.0, 7.9), (1.3, 1.0, 7.4), (0.02, 1.10, 0), 0.55, 0.705, titre=0.004)


def sh_kucuk(u, t):
    """%2: uste eklenen ince dilim (gercek oran)."""
    S = ko.hol(((0, 0.6, 0), 4.6), 1.0)
    S.add(BOX, TRS((-0.35, -1.13, 0), s=(2.0, 0.16, 1.5)), ko.KP.CELIK_KESIT)
    h = 2.9
    S.add(BOX, TRS((-0.35, -1.05 + h / 2, 0), s=(1.6, h, 1.2)), r((40, 92, 170), 0.2))
    L.yazi(S, TRS((-0.35, 0.65, 0.62)), "MEVCUT", 0.30, L.KREM, font=XB)
    L.yazi(S, TRS((-0.35, 0.25, 0.62)), "GÜÇ", 0.30, L.KREM, font=XB)
    k = sm(clamp01((u - 0.3) / 0.6))
    S.add(BOX, TRS((-0.35, -1.05 + h + 0.029 + 0.5 * (1 - k), 0), s=(1.6, 0.058, 1.2)), r((255, 150, 40), 0.7))
    tabela(S, 1.12, 1.62, 0.2, "+%2", 0.34, 1.05, r((196, 100, 24), 0.2))
    return ciz(S, kc(u, (1.3, 2.3, 9.4), (0.9, 2.1, 8.8), (0.12, 0.55, 0), fov=46), t)


def debi(u, t, e0, e1, g0, dar):
    """saydam boruda su akisi, olcum halkasi ve belirsizlik bandi."""
    S = ko.hol(((0, 0.2, 0), 4.0), 1.0)
    S.add(CYL, TRS((0, 0.1, 0), rz(math.pi / 2), (0.62, 5.6, 0.62)), Mat(srgb((190, 214, 226)), 0.3, alpha=0.20, cast=False))
    for x in (-2.0, 2.0):
        S.add(CYL, TRS((x, 0.1, 0), rz(math.pi / 2), (0.80, 0.16, 0.80)), L.CEL)
        S.add(BOX, TRS((x, -0.75, 0), s=(0.22, 0.9, 0.5)), L.CEL)
    rng = np.random.default_rng(3)
    for i in range(110):
        q = 0.52 * math.sqrt(rng.uniform())
        a = rng.uniform(0, 6.28)
        x = -2.8 + 5.6 * ((rng.uniform() + t * 0.42 * (1.15 - 0.5 * q)) % 1.0)
        S.add(SPH, TRS((x, 0.1 + q * math.sin(a), q * math.cos(a)), s=(0.075, 0.034, 0.034)), r((60, 150, 235), 0.6))
    S.add(("gc_olc", lambda: m_torus(0.72, 0.10, 72, 16)), TRS((0, 0.1, 0), rz(math.pi / 2)), Mat(srgb((214, 110, 34)), 0.5, 0.1))
    S.add(CYL, TRS((0, 0.95, 0), s=(0.06, 0.4, 0.06)), L.CEL)
    S.add(BOX, TRS((0, 1.55, 0), s=(2.5, 0.86, 0.16)), KOYU_)
    b = 1.05 * (1 - 0.78 * sm(clamp01((u - 0.2) / 1.2))) if dar else 1.05
    S.add(BOX, TRS((0, 1.55, 0.085), s=(2.3, 0.05, 0.01)), r((120, 134, 150), 0.3))
    S.add(BOX, TRS((0, 1.55, 0.092), s=(2 * b, 0.34, 0.01)), r((255, 168, 52), 0.55))
    S.add(BOX, TRS((0.03 * math.sin(t * 5) * b, 1.55, 0.10), s=(0.045, 0.62, 0.012)), r((250, 250, 250), 0.9))
    return ciz(S, kc(u, e0, e1, g0, fov=46), t)


def sh_d1(u, t): return debi(u, t, (-1.6, 1.0, 9.0), (-1.1, 0.95, 8.4), (0, 0.55, 0), False)
def sh_d2(u, t): return debi(u, t, (0.9, 1.7, 6.9), (0.6, 1.6, 6.4), (0, 0.95, 0), True)


def sh_buyuk(u, t):
    S = ko.hol(((0, 0.8, 0), 4.8), 1.0)
    S.add(BOX, TRS((-1.0, -1.13, 0), s=(1.7, 0.16, 1.5)), ko.KP.CELIK_KESIT)
    S.add(BOX, TRS((-1.0, -0.90, 0), s=(1.42, 0.30, 1.2)), r((40, 92, 170), 0.2))
    tabela(S, -1.0, -0.42, 0.3, "%2", 0.30, 1.0)
    sutun(S, 1.0, 3.0, clamp01((t - Z["buy"]) / 1.6), (214, 110, 30), "%20", None, hs=0.62)
    return ciz(S, kc(u, (-1.4, 1.9, 10.8), (-0.9, 1.7, 10.2), (0, 0.75, 0), fov=46), t)


SHOTS = [(-1.0, sh_a1), (2.0, sh_a2), (Z["nas"] - 0.1, sh_k1), (Z["her"] - 0.1, sh_k2), (Z["kur"] - 0.1, ds("GÜÇ SINIRI", "ONAY ŞART", "NÜKLEER DÜZENLEME KURULU", 1, 0.072)),
         (Z["y22"] - 0.1, ds("ONAYLANAN GÜÇ ARTIŞI", "171", "2022 BAŞINA KADAR", -1, 0.170)), (Z["kuc"] - 0.4, sh_kucuk), (Z["suy"] - 0.1, sh_d1), (Z["hes"] - 0.1, sh_d2), (Z["buy"] - 0.5, sh_buyuk),
         (Z["bun"] - 0.1, tb.sh_hp), (Z["pom"] - 0.1, pm.sh_m3), (Z["jen"] + 0.45, tb.sh_jen), (Z["rea"] - 0.1, yd.sh_c1), (Z["isi"] - 0.7, rk.sh_ic1), (Z["buh"] - 0.4, tb.sh_h1), (Z["ele"] - 0.4, se.sh_a2), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["nas"] - 0.1, [("+8 REAKTÖRLÜK ELEKTRİK", AMBER, 66, None), ("YENİ REAKTÖR YOK", WHITE, 80, None)])
    kutu(img, t, Z["nas"], Z["her"] - 0.1, [("VAR OLAN SANTRALLERİN", WHITE, 66, None), ("GÜCÜ ARTTI", AMBER, 94, Z["var"])])
    kutu(img, t, Z["her"], Z["y22"] - 0.1, [("EN YÜKSEK GÜÇ SINIRI", WHITE, 70, None), ("KURUL ONAYI ŞART", CYAN, 76, Z["kur"])])
    kutu(img, t, Z["y22"], Z["kuc"] - 0.4, [("2022 BAŞINA KADAR", WHITE, 74, None), ("171 ARTIŞ", AMBER, 98, Z["y22"] + 1.2)])
    kutu(img, t, Z["kuc"] - 0.3, Z["suy"] - 0.1, [("EN KÜÇÜK ADIM", WHITE, 80, None), ("%2'DEN AZ", AMBER, 94, Z["kuc"] + 0.7)])
    kutu(img, t, Z["suy"], Z["buy"] - 0.5, [("DAHA HASSAS ÖLÇÜM", WHITE, 74, None), ("BELİRSİZLİK AZALIR", YES, 74, Z["hes"])])
    kutu(img, t, Z["buy"] - 0.4, Z["bun"] - 0.1, [("EN BÜYÜK ADIM", WHITE, 80, None), ("%20'YE KADAR", AMBER, 88, Z["yir"])])
    kutu(img, t, Z["bun"], Z["rea"] - 0.1, [("BÜYÜK PARÇALAR", WHITE, 80, None), ("DEĞİŞEBİLİYOR", CYAN, 86, Z["bun"] + 0.6)])
    kutu(img, t, Z["rea"], Z["isi"] - 0.4, [("DAHA ÇOK TAZE YAKIT", AMBER, 72, None)])
    kutu(img, t, Z["isi"] - 0.3, END0, [("DAHA ÇOK ISI, BUHAR", WHITE, 72, None), ("VE ELEKTRİK", AMBER, 92, Z["ele"] - 0.2)])


K.kur("render_guc_artisi_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
