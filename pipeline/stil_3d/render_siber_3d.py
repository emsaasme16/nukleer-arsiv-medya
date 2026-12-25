#!/usr/bin/env python3
"""Gercekci 3D Short: Nukleer santral internete bagli mi?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, "Backgrounder on Cyber Security"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-cyber-security
Ag, ekranlar ve kisiler temsili; gercek bir tesisin sistem duzeni gosterilmez.
"""
from maket2 import *
import render_sahte_saldiri_3d as ss
import render_mufettis_3d as mf
import render_tmi_kontrol_3d as tm
import acil as AC
import guvenlik as gv

NAME = "nukleer-santral-internete-bagli-mi"
K = Kisa(NAME, vurgu=[('korsanı', 'internetten'), ('kritik', 'ayrı'), 'engelliyor', 'yeterli', ('siber', 'planı'), ('koruma', 'haberleşmesini'), "2010'da", 'denetliyor', ('özel', 'ekibi'), 'kanalda', 'takip'],
         kaynak=YAV + [("Cyber Security bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(san=zt("santrale"), amer=zt("Amerika'da"), dij=zt("dijital"), ayr=zt("ayrım"), ama=zt("Ama"), her=zt("Her"), plan=zt("Plan;"), kor=zt("koruma"), acil=zt("acil"), cal=zt("Çalışan"), muf=zt("Müfettişler"), uyg=zt("uygulanmadığını"),
         olay=zt("olay"), kurul=zt("Kurulu'nun"))
MAVI, KIRM = r((34, 104, 178), 0.15), r((196, 52, 34), 0.3)


def sh_a1(u, t):
    """karanlik odada dizustu basinda biri, arkada santral maketi."""
    S = ko.hol(((0, 0, 0), 3.6), 0.55)
    S.add(BOX, TRS((0, -0.42, 0.25), s=(2.6, 0.08, 1.0)), L.AHSAP)
    for x in (-1.2, 1.2):
        S.add(BOX, TRS((x, -0.82, 0.25), s=(0.08, 0.76, 0.8)), L.AHSAP)
    dizustu(S, TRS((0.12, -0.38, 0.30), ry(-0.06), 0.80), t, True)
    doz.insan(S, TRS((-0.02, -1.42, 1.02), ry(math.pi - 0.05)), ust=srgb((40, 44, 54)), alt=srgb((26, 28, 36)), uzun_kol=True, eller=((-0.17, 1.10, 0.52), (0.17, 1.10, 0.52)))
    S.add(SPH, TRS((-0.02, -1.42 + 1.66, 1.05), s=(0.150, 0.185, 0.165)), r((40, 44, 54)))
    S.light((0.12, 0.10, 0.45), 2.6, (1.0, 0.35, 0.25), 1.6)
    S.add(BOX, TRS((0, -0.95, -2.2), s=(3.4, 0.5, 1.6)), r((52, 62, 78)))
    maket(S, TRS((0.60, -0.70, -2.2), s=0.85))
    return ciz(S, kc(u, (1.9, 1.3, 4.6), (1.4, 1.2, 4.1), (0.10, 0.02, 0), fov=48), t)


def ada(S, x, z, ad, m):
    S.add(BOX, TRS((x, -1.05, z), s=(1.75, 0.30, 1.7)), r((66, 78, 94)))
    tabela(S, x, -1.02, z + 0.86, ad, 0.20, 1.65, m)


def ayrik(u, t, e0, e1, g0, fov=46):
    """iki ada: internet ve kontrol sistemi; aradaki kablo yok, kirmizi paketler bosluga duser."""
    S = ko.hol(((0, 0.1, 0), 4.2), 1.0)
    ada(S, -1.12, 0, "İNTERNET", KIRM)
    ada(S, 1.12, 0, "KONTROL", MAVI)
    for i in range(3):
        S.add(BOX, TRS((-1.55 + 0.43 * i, -0.38, -0.45), s=(0.36, 1.04, 0.5)), KOYU_)
        for q in range(6):
            S.add(BOX, TRS((-1.55 + 0.43 * i, -0.78 + 0.16 * q, -0.195), s=(0.28, 0.035, 0.01)), r((235, 80, 50), 0.4 + 0.6 * ((q + i + int(t * 6)) % 3 == 0)))
    maket(S, TRS((1.10, -0.90, -0.15), s=0.72), kule=False)
    S.add(CYL, align((-0.62, -0.45, 0.15), (-0.27, -0.45, 0.15), 0.055), KOYU_)
    S.add(BOX, TRS((-0.22, -0.45, 0.15), s=(0.14, 0.16, 0.16)), r((214, 160, 40)))
    S.add(CYL, align((0.27, -0.45, 0.15), (0.62, -0.45, 0.15), 0.055), KOYU_)
    S.add(BOX, TRS((0.22, -0.45, 0.15), s=(0.14, 0.16, 0.16)), r((214, 160, 40)))
    for i in range(6):
        f = (t * 0.55 + i / 6) % 1.0
        x = -0.75 + 1.0 * f
        y = -0.20 + 0.35 * math.sin(min(1.0, f * 1.6) * math.pi / 2) - (max(0, f - 0.42) ** 2) * 4.6
        if y > -1.15:
            S.add(BOX, TRS((min(x, 0.02 + 0.05 * f), y, 0.25 + 0.05 * (i % 3)), ry(t * 2 + i) @ rx(t * 3), 0.13), r((240, 60, 40), 0.8))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_k1(u, t): return ayrik(u, t, (-1.0, 1.5, 9.4), (-0.6, 1.4, 8.8), (0, -0.05, 0))
def sh_k2(u, t): return ayrik(u, t, (1.5, 1.1, 8.6), (1.1, 1.0, 8.0), (0, -0.12, 0), 46)


def sh_paket(u, t):
    """internetten santrale uzanan saldiri: soru."""
    S = ko.hol(((0, 0.1, 0), 4.0), 0.75)
    S.add(CYL, TRS((0.2, -1.12, -0.4), s=(1.75, 0.16, 1.4)), r((66, 78, 94)))
    maket(S, TRS((0.2, -1.04, -0.5), s=1.05))
    rng = np.random.default_rng(7)
    for i in range(46):
        f = (rng.uniform() + t * 0.38) % 1.0
        p0 = np.array((rng.uniform(-2.0, 2.0), rng.uniform(0.6, 2.4), 4.5))
        p1 = np.array((0.2 + rng.uniform(-0.3, 0.3), -0.2 + rng.uniform(-0.2, 0.3), 0.3))
        p = p0 + (p1 - p0) * f
        S.add(BOX, TRS(tuple(p), ry(t * 2 + i) @ rx(t + i), 0.075), r((240, 60, 40), 0.9))
    return ciz(S, kc(u, (-1.2, 1.4, 8.6), (-0.8, 1.2, 7.8), (0.05, 0.10, 0), fov=46), t)


def sh_tel(u, t):
    """acil durum haberlesmesi: telsiz ahize, telefon ve anten."""
    S = ko.hol(((0, 0.1, 0), 3.4), 1.0)
    S.add(BOX, TRS((0, -0.72, 0.2), s=(3.0, 0.10, 1.4)), L.AHSAP)
    for x in (-1.35, 1.35):
        for z in (-0.4, 0.8):
            S.add(BOX, TRS((x, -0.98, z), s=(0.09, 0.46, 0.09)), L.AHSAP)
    P = TRS((-0.55, -0.66, 0.35), ry(0.25))
    S.add(L.YASTIK, P @ TRS((0, 0.14, 0), rx(0.16), (0.48, 0.15, 0.40)), r((186, 40, 32), 0.05))
    S.add(CYL, P @ TRS((0.0, 0.29, 0.10), rx(0.16), (0.19, 0.03, 0.19)), r((230, 226, 214)))
    for i in range(10):
        a = i * 0.55
        S.add(CYL, P @ TRS((0.13 * math.cos(a), 0.31, 0.10 + 0.13 * math.sin(a)), rx(0.16), (0.026, 0.02, 0.026)), KOYU_)
    kal = 0.05 * abs(math.sin(t * 26)) * (1 if (t * 1.2) % 1.0 < 0.6 else 0)
    A = P @ TRS((0, 0.45 + kal, -0.20), rz(0.03 * math.sin(t * 40) * (kal > 0)))
    S.add(CYL, A @ TRS((0, 0, 0), rz(math.pi / 2), (0.055, 0.74, 0.055)), r((186, 40, 32), 0.05))
    for s in (-1, 1):
        S.add(SPH, A @ TRS((0.37 * s, -0.04, 0), s=(0.13, 0.11, 0.12)), r((186, 40, 32), 0.05))
    Q = TRS((0.80, -0.67, -0.05))
    for s in (-1, 1):
        for z in (-1, 1):
            S.add(CYL, Q @ align((0.26 * s, 0, 0.26 * z), (0.05 * s, 1.75, 0.05 * z), 0.022), L.CEL)
    for j in range(6):
        w = 0.26 - 0.036 * j
        for s in (-1, 1):
            S.add(CYL, Q @ align((-w, 0.30 * j, w * s), (w, 0.30 * j, w * s), 0.014), L.CEL)
            S.add(CYL, Q @ align((-w, 0.30 * j, w * s), (w * 0.9, 0.30 * (j + 1), w * 0.9 * s), 0.011), L.CEL)
    S.add(SPH, Q @ TRS((0, 1.80, 0), s=0.07), r((255, 70, 40), 1.0))
    for q in range(3):
        f = (t * 0.7 + q / 3) % 1.0
        S.add(("mk_dlg2", lambda: m_torus(1.0, 0.030, 72, 10)), Q @ TRS((0, 1.80, 0), rx(math.pi / 2), 0.10 + 0.55 * f), r((90, 200, 255), 0.9).but(alpha=max(0.02, 0.9 * (1 - f)), cast=False))
    return ciz(S, kc(u, (-0.8, 1.0, 6.9), (-0.5, 0.9, 6.4), (0.08, 0.15, 0), fov=46), t)


def sh_ekip(u, t):
    """ozel ekip: ekranlarin onunde uc uzman."""
    S = ko.hol(((0, 0.2, 0), 4.0), 1.0)
    for x in (-0.98, 0.98):
        S.add(BOX, TRS((x, 0.75, -1.5), s=(1.85, 1.10, 0.08)), KOYU_)
        S.add(BOX, TRS((x, 0.75, -1.455), s=(1.74, 0.99, 0.01)), r((20, 40, 58), 0.4))
    for i in range(9):
        w = 0.3 + 0.12 * ((i * 5 + int(t * 4)) % 8)
        S.add(BOX, TRS((-1.75 + w / 2, 1.14 - i * 0.095, -1.445), s=(w, 0.035, 0.004)), r((70, 220, 120), 0.8))
    a = 0.5 + 0.5 * math.sin(t * 6)
    maket(S, TRS((0.98, 0.32, -1.42), s=(0.62, 0.62, 0.10)), kule=False)
    S.add(("sb_hal", lambda: m_torus(0.46, 0.022, 90, 10)), TRS((1.05, 0.72, -1.38), rx(math.pi / 2)), r((255, 110, 40), 0.3 + 0.7 * a))
    S.add(BOX, TRS((0, -0.45, -0.25), s=(3.3, 0.08, 0.8)), L.AHSAP)
    for x in (-1.5, 1.5):
        S.add(BOX, TRS((x, -0.83, -0.25), s=(0.08, 0.74, 0.7)), L.AHSAP)
    for x, c in ((-0.98, (34, 74, 120)), (0.0, (60, 60, 76)), (0.98, (34, 74, 120))):
        dizustu(S, TRS((x, -0.41, -0.22), s=0.62), t + x)
        doz.insan(S, TRS((x + 0.03, -1.2, 0.45), ry(math.pi)), ust=srgb(c), alt=srgb((36, 40, 56)), uzun_kol=True, eller=((-0.16, 0.90, 0.46), (0.16, 0.90, 0.46)))
    return ciz(S, kc(u, (-1.9, 1.3, 8.0), (-1.4, 1.25, 7.4), (0, 0.10, 0), fov=46), t)


def sh_guv(u, t): return ciz(AC.pompa_odasi(t), kc(u, (3.0, 2.9, 11.6), (2.5, 2.7, 10.8), (-0.4, 1.6, 2.2), fov=54), t)


def sh_kor(u, t):
    def ek(S):
        ss.koruma(S, TRS((ss.AX - 0.55, 0.05, ss.AZ + 0.6), ry(0.35)))
        ss.koruma(S, TRS((ss.AX + 0.55, 0.05, ss.AZ + 0.2), ry(-0.25)))
        S.shadow_box = ((ss.AX, 1.0, ss.AZ), 5.0)
    return dis(u, t, (ss.AX + 0.9, 1.6, ss.AZ + 6.6), (ss.AX + 0.7, 1.55, ss.AZ + 6.0), (ss.AX, 1.35, ss.AZ), ek, 42)


def sh_alarm(u, t): return ciz(gv.kontrol_odasi(t, 1.0, 0.75), kc(u, (-1.6, 1.9, 4.4), (-1.1, 1.8, 3.6), (0.2, 1.5, -2.2), fov=56), t)


SHOTS = [(-1.0, sh_a1), (Z["san"] - 0.1, sh_paket), (Z["amer"] - 0.1, tm.sh_o3), (Z["dij"] - 0.1, sh_k1), (Z["ayr"] - 0.3, sh_k2), (Z["ama"] - 0.1, tm.sh_o2), (Z["her"] - 0.1, ds("SİBER GÜVENLİK", "PLAN", "HER SANTRALDE ZORUNLU", 1, 0.150)),
         (Z["plan"] - 0.1, sh_guv), (Z["kor"] - 0.1, sh_kor), (Z["acil"] - 0.1, sh_tel), (Z["cal"] - 0.1, ds("PLANLAR ONAYLANDI", "2010", "ÇALIŞAN SANTRALLER", -1, 0.150)), (Z["muf"] - 0.1, mf.sh_a1), (Z["uyg"] - 0.4, mf.sh_oda),
         (Z["olay"] - 0.5, sh_alarm), (Z["kurul"] - 0.5, sh_ekip), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["amer"] - 0.1, [("BİLGİSAYAR KORSANI", WHITE, 76, None), ("SANTRALE GİREBİLİR Mİ?", AMBER, 68, None)])
    kutu(img, t, Z["amer"], Z["ayr"] - 0.3, [("KRİTİK SİSTEMLER", WHITE, 80, None), ("İNTERNETTEN AYRI", YES, 80, Z["dij"])])
    kutu(img, t, Z["ayr"] - 0.2, Z["ama"] - 0.1, [("PEK ÇOK TEHDİT", WHITE, 82, None), ("ENGELLENİYOR", YES, 88, Z["ayr"] + 0.6)])
    kutu(img, t, Z["ama"], Z["her"] - 0.1, [("TEK BAŞINA", WHITE, 86, None), ("YETERLİ DEĞİL", AMBER, 88, Z["ama"] + 0.7)])
    kutu(img, t, Z["her"], Z["plan"] - 0.1, [("SİBER GÜVENLİK PLANI", WHITE, 70, None), ("ZORUNLU", AMBER, 96, Z["her"] + 1.2)])
    kutu(img, t, Z["plan"], Z["kor"] - 0.1, [("PLANIN KAPSAMI", WHITE, 72, None), ("GÜVENLİK SİSTEMLERİ", CYAN, 72, None)])
    kutu(img, t, Z["kor"], Z["acil"] - 0.1, [("PLANIN KAPSAMI", WHITE, 72, None), ("KORUMA SİSTEMLERİ", CYAN, 72, None)])
    kutu(img, t, Z["acil"], Z["cal"] - 0.1, [("PLANIN KAPSAMI", WHITE, 72, None), ("ACİL HABERLEŞME", CYAN, 78, None)])
    kutu(img, t, Z["cal"], Z["muf"] - 0.1, [("2010'DA İNCELENDİ", WHITE, 78, None), ("VE ONAYLANDI", YES, 86, Z["cal"] + 1.5)])
    kutu(img, t, Z["muf"], Z["olay"] - 0.5, [("MÜFETTİŞLER DENETLİYOR", CYAN, 64, None)])
    kutu(img, t, Z["olay"] - 0.4, END0, [("SİBER OLAY OLURSA", WHITE, 76, None), ("ÖZEL EKİP DEVREDE", AMBER, 76, Z["kurul"])])


K.kur("render_siber_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
