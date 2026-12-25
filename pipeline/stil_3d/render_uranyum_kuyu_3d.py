#!/usr/bin/env python3
"""Gercekci 3D Short: Uranyum kazmadan nasil cikarilir?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-uranium-recovery
Modeller, renkler ve kisiler temsili.
"""
from maket3 import *
import render_sari_pasta_3d as sp
import render_uranyum_atigi_3d as ua

NAME = "uranyum-kazmadan-nasil-cikarilir"
K = Kisa(NAME, vurgu=[('Uranyum', 'kazmak'), 'su', 'kuyular', 'oksijen', 'çözüyor', 'yukarı', 'ayrılıyor', 'yayılmaz', ('daha', 'fazla'), 'izleniyor', ('kırılıyor', 'atık'), 'kanalda', 'takip'],
         kaynak=YAV + [("Uranium Recovery notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(baz=zt("Bazen"), once=zt("Önce"), son=zt("Sonra"), bu=zt("Bu"), coz=zt("çözüyor"), usu=zt("Uranyumlu", 2), tes=zt("Tesiste"), peki=zt("Peki"), bun=zt("Bunu"), faz=zt("fazla"), cev=zt("Çevredeki"), kla=zt("Klasik"), ger=zt("geriye"))


def _cukur_profil():
    p, r, y = [(196.0, 0.0), (166.0, 68.0), (150.0, 68.0)], 150.0, 68.0
    for i in range(5):
        r, y = r - 5.0, y - 10.0
        p.append((r, y))
        r = r - 17.0 if i < 4 else 0.0
        p.append((r, y))
    return p


CUKUR = ("ocak_cukur", lambda: sp.m_lathe(_cukur_profil(), 72, smooth=False))


def sh_ocak(u, t):
    """basamakli acik ocak: kazilmis cukur; damperler basamaklarda (R 135/114/93 -> y 58/48/38)."""
    c, eski, dmp = sp.OCAK_C, sp.OCAK, sp.damper

    def damper(S, T, *a, **k):
        T = np.array(T, float)
        R = math.hypot(T[0, 3] - c[0], T[2, 3] - c[2])
        T[1, 3] = 58.0 if R > 124 else 48.0 if R > 103 else 38.0
        return dmp(S, T, *a, **k)
    sp.OCAK, sp.damper = CUKUR, damper
    try:
        a = 0.7 + 0.05 * u
        return sp.dis_sahne(t, sp.cam_at((c[0] + math.cos(a) * 300, 345 - 8 * u, c[2] + math.sin(a) * 300), (c[0], 36, c[2]), 48), tesis=False)
    finally:
        sp.OCAK, sp.damper = eski, dmp


def sh_a2(u, t): return blok_sahne(u, t, (1.2, 1.4, 9.2), (0.8, 1.2, 8.6), (0, 0.02, 0), su=1.0)
def sh_k1(u, t): return blok_sahne(u, t, (-1.4, 1.6, 9.0), (-1.0, 1.3, 8.4), (0, 0.02, 0), kuyu=clamp01(u / 1.6))
def sh_s1(u, t): return blok_sahne(u, t, (-1.9, 0.9, 6.0), (-1.5, 0.6, 5.4), (-0.85, 0.05, 0.4), su=1.0)
def sh_c1(u, t): return blok_sahne(u, t, (0.5, 0.2, 5.6), (0.3, 0.0, 5.0), (0.0, -0.40, 0.5), su=1.0)
def sh_y1(u, t): return blok_sahne(u, t, (0.9, 1.0, 6.6), (0.6, 0.9, 6.0), (0, 0.15, 0.4), su=1.0, cek=1.0)
def sh_p1(u, t): return blok_sahne(u, t, (1.5, 1.3, 9.0), (1.1, 1.1, 8.5), (0, 0.02, 0), su=1.0, yay=1.0)
def sh_i1(u, t): return blok_sahne(u, t, (-0.9, 1.4, 9.9), (-0.6, 1.2, 9.4), (0, 0.02, 0), su=1.0, cek=1.0, izle=1.0)


def sh_faz(u, t):
    """basilan ve cekilen su: iki sutun (oran temsili)."""
    S = hol(4.4)
    sutun(S, -0.95, 1.80, clamp01((u + 0.6) / 0.7), (56, 120, 196), "BASILAN", None, hs=0.27)
    sutun(S, 0.95, 2.45, clamp01((u - 0.1) / 0.9), (214, 150, 40), "ÇEKİLEN", None, hs=0.27)
    return ciz(S, kc(u, (0.7, 1.0, 9.0), (0.4, 0.9, 8.5), (0, 0.30, 0), fov=46), t)


SHOTS = [(-1.0, sh_ocak), (Z["baz"] - 0.1, sh_a2), (Z["once"] - 0.1, sh_k1), (Z["son"] - 0.1, sh_s1), (Z["bu"] - 0.1, sh_c1), (Z["usu"] - 0.1, sh_y1), (Z["tes"] - 0.1, sp.sh_d1),
         (Z["peki"] - 0.1, sh_p1), (Z["bun"] - 0.1, sh_faz), (Z["cev"] - 0.1, sh_i1), (Z["kla"] - 0.1, sp.sh_k1), (Z["ger"] - 0.2, ua.sh_a2), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["once"] - 0.1, [("URANYUM İÇİN", WHITE, 84, None), ("KAZMAK ŞART DEĞİL", AMBER, 76, 0.9)])
    kutu(img, t, Z["once"], Z["bu"] - 0.1, [("1. KUYU AÇILIR", WHITE, 84, None), ("2. SU BASILIR", CYAN, 88, Z["son"])])
    kutu(img, t, Z["bu"], Z["usu"] - 0.1, [("URANYUM ÇÖZÜLÜYOR", AMBER, 74, None), ("YERİN ALTINDA", WHITE, 80, Z["coz"] - 0.9)])
    kutu(img, t, Z["usu"], Z["peki"] - 0.1, [("3. YUKARI ÇEKİLİR", CYAN, 78, None), ("4. SUDAN AYRILIR", AMBER, 80, Z["tes"])])
    kutu(img, t, Z["peki"], Z["cev"] - 0.1, [("ÇEVREYE YAYILMAZ MI?", WHITE, 70, None), ("DAHA FAZLASI ÇEKİLİYOR", YES, 62, Z["faz"] - 0.5)])
    kutu(img, t, Z["cev"], Z["kla"] - 0.1, [("ÇEVREDEKİ KUYULAR", WHITE, 74, None), ("İZLENİYOR", YES, 88, Z["cev"] + 1.2)])
    kutu(img, t, Z["kla"], END0, [("KLASİK YÖNTEMDE", WHITE, 80, None), ("KUM GİBİ ATIK KALIR", AMBER, 72, Z["ger"])])


K.kur("render_uranyum_kuyu_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
