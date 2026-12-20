#!/usr/bin/env python3
"""Gercekci 3D Short: Cernobil'in reaktoru neden farkliydi? (cernobil-reaktoru-neden-farkliydi.mp4), 1080x1920, KALITE=2,
60 fps. Izleyici onerisi 3 (RBMK). 2026-12-20.

Kaynaklar (2026-12-20 acildi ve okundu):
- OECD-NEA, "Chernobyl: Chapter I. The site and accident sequence": kalp ~7 m yuksek, ~12 m capinda, grafit; pozitif
  bosluk katsayisi.
- Dunya Nukleer Birligi, "RBMK Reactors": ayri basinc borulari ~7 m; "as the moderator remains intact the nuclear chain
  reaction continues"; "excess steam generation reduces the slowing of neutrons ..." (Batili reaktorler).
- ABD NRC, "Backgrounder on Chernobyl Nuclear Power Plant Accident".
Gorsel: modeller/rbmk.py (grafit kutuk yigini + ayri borular) <-> tek kalin celik kap (render_bariyer_3d).
Kullanim: WORK=.. KALITE=2 FPS=60 python render_rbmk_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import render_bariyer_3d as bar
import render_kontrol_cubugu_3d as kcub
import render_kaynar_su_3d as bwr
import render_isinan_su_3d as isu
import render_cernobil_tahliye_3d as ct
import rbmk
import atom

NAME = "cernobil-reaktoru-neden-farkliydi"
K = Kisa(NAME,
         vurgu=["12 metre", "hızlanabiliyor", "tek", "Aynı", "zayıflar", "düşer", "yok", "ayrı", "7 metre.", "grafit", "sürer",
                "az", "güçlendirir", "değiştirildi", "sürdürür", "kanalda", "takip"],
         degistir={("12", "metre"): "12 metre", ("yedi", "metre."): "7 metre."},
         kaynak=[("Dünya Nükleer Birliği (WNA):", WHITE, F_SB), ("RBMK Reactors", MUTED, F_M),
                 ("OECD Nükleer Enerji Ajansı (NEA):", WHITE, F_SB), ("Chernobyl, Chapter I", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), yavas=zt("yavaşlamıyor"), bati=zt("Batı'daki"), kalin=zt("kalın"), ayni=zt("Aynı"), hemde=zt("hem", 2),
         notr=zt("Nötronlar"), yani=zt("Yani"), gucu=zt("gücü"), tip=zt("Çernobil"), yakit=zt("Yakıt"), her=zt("Her"),
         notr2=zt("Nötronları", 2), dunya=zt("Dünya"), yerinde=zt("yerinde"), ustelik=zt("Üstelik"), bosta=zt("Boşta"),
         kaza=zt("Kazadan"), tasarim=zt("tasarımı"), yani2=zt("Yani", 2), diger=zt("diğerinde"))


# ----------------------------------------------------------------- RBMK planlari
def rk_sahne(t, cam, **kw):
    S = Sahne()
    rbmk.salon(S)
    rbmk.kalp(S, t, **kw)
    return ciz(S, cam, t)


def sh_r1(u, t): return rk_sahne(t, kc(u, (9.5, 12.5, 17.0), (7.0, 11.4, 16.6), (0, 3.6, 0), fov=50), kesit=False)
def sh_r2(u, t): return rk_sahne(t, kc(u, (-6.5, 6.6, 15.0), (-4.5, 5.8, 13.4), (0, 3.6, 0), fov=48))
def sh_r3(u, t): return rk_sahne(t, kc(u, (1.6, 3.6, 5.2), (1.2, 4.4, 4.4), (0, 3.6, 0), (0, 4.4, 0), 44), buhar=sm((t - Z["ama"]) / 1.4))
def sh_r4(u, t): return rk_sahne(t, kc(u, (5.0, 8.2, 15.5), (3.4, 7.6, 14.4), (0, 3.6, 0), fov=50))
def sh_r5(u, t): return rk_sahne(t, kc(u, (-2.4, 5.4, 5.0), (-1.8, 4.6, 4.6), (0, 4.4, 0), (0, 3.6, 0), 44))
def sh_r6(u, t): return rk_sahne(t, kc(u, (2.0, 1.2, 8.5), (1.4, 5.8, 8.0), (0, 1.8, 0), (0, 5.2, 0), 46))
def sh_r7(u, t): return rk_sahne(t, kc(u, (-1.8, 2.6, 5.4), (-1.3, 4.0, 4.7), (0, 3.0, 0), (0, 4.2, 0), 44), buhar=1.0, kor=0.4)
def sh_r8(u, t): return rk_sahne(t, kc(u, (-5.0, 14.0, 10.5), (-3.8, 13.2, 9.6), (0, 6.6, -0.6), fov=48), kesit=False, cubuk=sm(u / 2.0))
def sh_r9(u, t): return rk_sahne(t, kc(u, (4.6, 6.0, 14.2), (3.4, 5.6, 13.0), (0, 3.6, 0), fov=48), buhar=1.0, kor=0.5)
def sh_son(u, t): return rk_sahne(t, kc(u, (-7.5, 9.5, 16.5), (-5.8, 9.0, 16.0), (0, 3.6, 0), fov=50, dur=4.0))


# ----------------------------------------------------------------- tek celik kap (Batili reaktor)
def sh_k1(u, t): return bar.kab_sahne(t, kc(u, (7.5, 12.5, 14.5), (6.2, 11.8, 13.6), (0, 5.4, 0), fov=50), cut=0.0, isik=1.5)
def sh_k2(u, t): return bar.kab_sahne(t, kc(u, (2.6, 7.6, 12.5), (1.8, 7.0, 11.0), (0, 4.6, 0), fov=48), cut=1.0, kor=0.6, isik=1.5, on=1.6)
def sh_k3(u, t): return bar.kab_sahne(t, kc(u, (-4.2, 8.6, 12.5), (-3.2, 8.0, 11.6), (0, 4.8, 0), fov=50), cut=1.0, kor=0.15, isik=1.5, on=1.3)


# ----------------------------------------------------------------- su, notron, zincir
def sh_s1(u, t): return kcub.cubuk_sahne(t, kcub.ccam(u, (0.85, 3.45, 0.42), (0.8, 3.55, 0.4), (0, 3.8, 0), (0, 3.85, 0), 40), 0.4, komsu_ins=0.4, notron=0.7)
def sh_s2(u, t): return isu.su_sahne(t, u + 0.2, isu.scam(u, 34, 31, 0.15, 0.2, 0.08, 46), heat=0.0, mod="yavas", Lk=3.2)
def sh_s3(u, t): return isu.su_sahne(t, u, isu.scam(u, 34, 31, 0.3, 0.15, 0.0, 46), heat=0.75, mod="akis", n_akis=8)
def sh_s4(u, t): return bwr.kaynayan_demet(t, kcub.ccam(u, (0.85, 3.45, 0.42), (0.8, 3.6, 0.4), (0, 3.8, 0), (0, 3.9, 0), 40))
def sh_z0(u, t): return rk.zincir_sahne(t, u + 1.0, "alt", lambda ev, uu: rk.zcam(ev, uu, 115, 0.3 + 0.05 * u, 0.15))
def sh_z1(u, t): return rk.zincir_sahne(t, u * 1.2 + 0.9, "ust", lambda ev, uu: rk.zcam(ev, uu, 130 + 12 * u, 0.6, 0.15, 50, 0.0))
def sh_z2(u, t): return rk.zincir_sahne(t, u * 1.2 + 1.2, "ust", lambda ev, uu: rk.zcam(ev, uu, 140 + 14 * u, -0.5, 0.2, 50, 0.0))


_YK, _YP = isu._yavas_yol(3.4, ncol=15, seed=5)


def grafit_sahne(t, u, cam, buhar=0.0, n=3):
    """karbon kafesi icinde sekerek yavaslayan notronlar; buhar=1: suyun yerinde yalniz birkac seyrek molekul."""
    S = Sahne()
    atom_ortami(S)
    S.bg, S.amb, S.bloom, S.bloom_th = (0.022, 0.04, 0.085), 1.3, 0.6, 1.2
    rbmk.karbon(S, t)
    for j in range(n):
        uu = (u + 1.3 * j) % 3.8
        of = np.array([(-7, 0, 2), (5, 2, 4), (0, -2, 7)][j], float)
        pos, i = isu._yol(_YK, _YP, uu)
        tr = [isu._yol(_YK, _YP, max(0, uu - k * 0.035))[0] + of for k in range(1, 16)]
        atom.neutron(S, pos + of, 0.5, glow=1.4, trail=tr)
        for q in range(1, len(_YP) - 1):
            if uu > _YK[q]:
                a = 0.4 * math.exp(-(uu - _YK[q]) * 3.0)
                if a > 0.01:
                    S.particle(tuple(_YP[q] + of), 1.1, (0.55, 0.85, 1.0, a), add=True)
    atom.dust(S, t, n=110, R=40, a=0.12)
    return ciz(S, cam, t)


def sh_g1(u, t): return grafit_sahne(t, u, isu.scam(u, 40, 36, 0.25, 0.18, 0.22, 46))
def sh_g2(u, t): return grafit_sahne(t, u + 1.0, isu.scam(u, 38, 35, -0.5, 0.2, 0.30, 46))


# ----------------------------------------------------------------- santral
def sh_p1(u, t): return ct.dis(t, ct.pc("son", u), duman=0.0, sis=0.0003)


SHOTS = [(-1.0, sh_r1), (2.95, sh_r2), (Z["ama"] - 0.1, sh_r3), (Z["yavas"] - 0.1, sh_z1),
         (Z["bati"] - 0.1, sh_k1), (Z["kalin"] - 0.1, sh_k2), (Z["ayni"] - 0.1, sh_s1), (Z["hemde"] - 0.1, sh_s2),
         (Z["notr"] - 0.1, sh_s3), (Z["yani"] - 0.1, sh_s4), (Z["gucu"] - 0.5, sh_z0),
         (Z["tip"] - 0.1, sh_r4), (Z["yakit"] - 0.1, sh_r5), (Z["her"] - 0.1, sh_r6), (Z["notr2"] - 0.1, sh_g1),
         (Z["dunya"] - 0.1, sh_r7), (Z["yerinde"] - 0.7, sh_g2), (Z["ustelik"] - 0.1, sh_s3), (Z["bosta"] - 0.1, sh_z2),
         (Z["kaza"] - 0.1, sh_p1), (Z["tasarim"] - 0.1, sh_r8),
         (Z["yani2"] - 0.1, sh_k3), (Z["diger"] - 0.2, sh_r9), (END0, sh_son)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("ÇERNOBİL'İN KALBİ", WHITE, 80, None), ("12 METRE GRAFİT", AMBER, 100, None)])
    kutu(img, t, Z["ama"], Z["bati"] - 0.1, [("SU AZALINCA", WHITE, 80, None), ("HIZLANABİLİYOR", AMBER, 98, Z["yavas"])])
    kutu(img, t, Z["bati"], Z["ayni"] - 0.1, [("BATI'DAKİ ÇOĞU REAKTÖR", CYAN, 60, None), ("TEK ÇELİK KAP", WHITE, 98, None)])
    kutu(img, t, Z["ayni"], Z["notr"] - 0.1, [("AYNI SU, İKİ İŞ", CYAN, 80, None), ("1. YAKITI SOĞUTUR", WHITE, 64, None),
                                              ("2. NÖTRONU YAVAŞLATIR", WHITE, 64, Z["hemde"])])
    kutu(img, t, Z["notr"], Z["tip"] - 0.1, [("SU BUHARLAŞIRSA", WHITE, 76, None), ("ZİNCİR ZAYIFLAR", CYAN, 88, None),
                                             ("GÜÇ DÜŞER", CYAN, 88, Z["gucu"])])
    kutu(img, t, Z["tip"], Z["notr2"] - 0.1, [("ÇERNOBİL TİPİ (RBMK)", AMBER, 68, None), ("TEK KAP YOK", WHITE, 92, None),
                                              ("AYRI BORULAR · ≈ 7 M", AMBER, 66, Z["yakit"])])
    kutu(img, t, Z["notr2"], Z["dunya"] - 0.1, [("NÖTRONU YAVAŞLATAN", WHITE, 70, None), ("SU DEĞİL, GRAFİT", AMBER, 88, None)])
    kutu(img, t, Z["dunya"], Z["ustelik"] - 0.1, [("SU BUHARA DÖNSE BİLE", WHITE, 66, None), ("GRAFİT YERİNDE KALIR", AMBER, 72, None),
                                                  ("ZİNCİR SÜRER", AMBER, 92, zt("zincir", 3))])
    kutu(img, t, Z["ustelik"], Z["kaza"] - 0.1, [("BUHAR DAHA AZ", WHITE, 74, None), ("NÖTRON YUTAR", WHITE, 80, None),
                                                 ("ZİNCİR GÜÇLENİR", AMBER, 88, Z["bosta"])])
    kutu(img, t, Z["kaza"], Z["yani2"] - 0.1, [("KAZADAN SONRA", WHITE, 74, None), ("TASARIM DEĞİŞTİRİLDİ", CYAN, 78, None)])
    kutu(img, t, Z["yani2"], END0, [("SU GİDERSE:", WHITE, 72, None), ("TEK KAP: ZAYIFLAR", CYAN, 76, None),
                                    ("GRAFİT: SÜRDÜRÜR", AMBER, 76, Z["diger"])])


K.kur("render_rbmk_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
