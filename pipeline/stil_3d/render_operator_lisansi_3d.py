#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktor operatoru lisansi kac yil gecerli? (reaktor-operatoru-lisansi-kac-yil-gecerli.mp4), 1080x1920,
KALITE=2, 60 fps. 2026-12-24 yerel Shorts gorevi (acilis kalibi: somut nesne + kaynakli sayi + "ama").
Kaynak (2026-12-24 acildi ve okundu): ABD NRC, "Backgrounder on Reactor Operator Licensing" (Mayis 2022)
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-reactor-operator-licensing
Belge, sinav kagidi ve kisiler temsili; kurum adi/logo yok.
Kullanim: WORK=.. KALITE=2 FPS=60 python render_operator_lisansi_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_kaynar_su_3d as bwr
import acil as AC
import doz as DZ
import guvenlik as gv
import lisans as L

NAME = "reaktor-operatoru-lisansi-kac-yil-gecerli"
K = Kisa(NAME,
         vurgu=[("6", "yıl"), "tek", "kumandasına", "deneyimi", "simülatörde", "2", "yazılı:", "uygulamalı.", ("gezerek", "simülatörün"), "lisansını",
                "bitmiyor.", ("Her", "yıl"), "hekim", "sona", "kazanılmıyor.", "hak", "kanalda", "takip"],
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on Reactor", (206, 218, 234), F_M),
                 ("Operator Licensing", (206, 218, 234), F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), bir=zt("Bir", 2), kum=zt("kumandasına"), amer=zt("Amerikan"), aday=zt("adayın"), den=zt("deneyimi"), sonra=zt("Sonra"),
         simu=zt("simülatörde"), isb=zt("iş"), sinav=zt("Sınav"), ilki=zt("İlki"), teo=zt("teorisi"), ikin=zt("İkincisi"), aday2=zt("Aday"),
         gez=zt("gezerek"), sonra2=zt("Sonra", 2), gec=zt("Geçerse"), ama2=zt("Ama", 2), her=zt("Her"), iki=zt("2", 2), hek=zt("hekim"), isten=zt("İşten"),
         sona=zt("sona"), yani=zt("Yani"), tekrar=zt("Tekrar"))


def sh_b1(u, t): return ciz(L.masa_belge(t), kc(u, (-0.52, 1.20, 1.78), (-0.62, 1.12, 1.50), (-0.78, 0.97, 0.25), fov=42, dur=2.5), t)
def sh_b2(u, t): return ciz(L.masa_belge(t), kc(u, (-1.28, 1.16, 1.50), (-1.12, 1.12, 1.40), (-0.78, 0.96, 0.25), fov=42), t)
def sh_b3(u, t): return ciz(L.masa_belge(t, sm((t - Z["sona"] + 0.1) / 0.35)), kc(u, (-0.50, 1.18, 1.62), (-0.60, 1.12, 1.46), (-0.78, 0.96, 0.25), fov=42), t)
def sh_k1(u, t): return ciz(L.oda_koltuk(t, don=0.5 * (1 - sm(u / 1.6))), kc(u, (-1.5, 1.75, 1.0), (-1.15, 1.6, 0.55), (-0.2, 1.05, -2.2), fov=56), t)
def sh_k2(u, t): return ciz(L.oda_koltuk(t), kc(u, (1.7, 1.5, 0.2), (1.35, 1.4, -0.1), (-0.5, 0.95, -2.0), fov=56), t)
def sh_k3(u, t): return ciz(L.oda_koltuk(t, don=0.35 * math.sin(u * 0.9)), kc(u, (0.25, 2.0, 0.75), (0.0, 1.85, 0.30), (-0.35, 0.95, -1.8), fov=54), t)
def sh_sim(u, t): return ciz(L.oda_koltuk(t, 0.0, 1.0, dolu=True, gz=True), kc(u, (2.5, 1.85, 0.2), (2.2, 1.8, 0.0), (-0.4, 1.05, -1.9), fov=58), t)
def sh_sim2(u, t): return ciz(L.oda_koltuk(t, 1.0, 0.9, dolu=True, gz=True), kc(u, (-0.5, 2.05, 0.95), (-0.3, 1.95, 0.6), (0.2, 1.15, -2.2), fov=60), t)
def sh_s1(u, t): return ciz(L.sinif(t), kc(u, (2.4, 2.1, 3.6), (1.9, 1.95, 3.0), (-0.2, 1.15, -1.4), fov=58), t)
def sh_s2(u, t): return ciz(L.sinif(t), kc(u, (-3.1, 1.7, 1.6), (-2.8, 1.65, 1.2), (0.3, 1.35, -2.6), fov=58), t)
def sh_kagit(u, t): return ciz(L.kagit_yakin(t, 4.0 * clamp01((t - Z["ilki"] - 0.2) / (Z["ikin"] - Z["ilki"] - 0.7))),
                               kc(u, (0.06, 1.02, 0.32), (0.03, 0.95, 0.26), (0, 0, -0.048), fov=42), t)


def _gez(u, t, e0, e1, g):
    S = AC.pompa_odasi(t)
    S.exposure = 0.9
    y = 0.55 * u
    f = 7.0 * u
    DZ.insan(S, TRS((-1.9 + y, 0, 5.1), ry(math.pi / 2)), ust=srgb((70, 98, 128)), alt=srgb((44, 48, 60)), yuru=f)
    L.gozetmen(S, TRS((-2.9 + y, 0, 5.5), ry(math.pi / 2)), yuru=f + 1.0)
    return ciz(S, kc(u, e0, e1, g, fov=50), t)


def sh_g1(u, t): return _gez(u, t, (1.2, 2.1, 10.6), (0.9, 2.0, 9.9), (-1.7, 1.35, 3.6))
def sh_g2(u, t): return _gez(u + 1.5, t, (-5.6, 2.2, 8.8), (-5.0, 2.1, 8.3), (0.0, 1.4, 2.8))
def sh_turb(u, t): return bwr.turbin_sahne(t, bwr.kcam(u, (15.0, 7.5, 12.0), (14.0, 7.0, 11.0), (2.5, 3.0, 0), (3.5, 3.0, 0), 48))
def sh_h1(u, t): return ciz(L.hekim(t), kc(u, (0.8, 1.65, 1.9), (0.5, 1.6, 1.5), (-0.15, 1.28, -1.8), fov=52), t)
def _yl(t): return 6.0 * clamp01((t - Z["her"] - 0.05) / 1.6)
def sh_y1(u, t): return ciz(L.yillar(t, _yl(t)), kc(u, (0.40, 1.50, 4.45), (0.22, 1.42, 4.20), (0, 1.19, 1.6), fov=52), t)


SHOTS = [(-1.0, sh_b1), (Z["ama"] - 0.1, sk.sh_nrc1), (Z["bir"] - 0.1, sh_k1), (Z["amer"] - 0.1, sk.sh_dongu1), (Z["aday"] - 0.1, sh_turb),
         (Z["sonra"] - 0.1, sh_s2), (Z["simu"] - 0.1, sh_sim), (Z["isb"] - 0.1, sh_g2), (Z["sinav"] - 0.1, sh_s1), (Z["ilki"] - 0.1, sh_kagit),
         (Z["ikin"] - 0.1, sh_g1), (Z["sonra2"] - 0.1, sh_sim2), (Z["gec"] - 0.1, sh_b2), (Z["ama2"] - 0.1, sh_k2),
         (Z["her"] - 0.1, sh_y1), (Z["iki"] - 0.1, sh_h1), (Z["isten"] - 0.1, sh_b3), (Z["yani"] - 0.1, sh_k3), (END0, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["bir"] - 0.1, [("BU LİSANS 6 YIL GEÇERLİ", CYAN, 70, None), ("AMA TEK SANTRALDE", AMBER, 84, Z["ama"])])
    kutu(img, t, Z["bir"], Z["amer"] - 0.1, [("REAKTÖR KUMANDASINA", WHITE, 72, None), ("OTURMA LİSANSI", CYAN, 88, Z["kum"])])
    kutu(img, t, Z["amer"], Z["sonra"] - 0.1, [("NRC'YE GÖRE ÖNCE", WHITE, 70, None), ("YILLARCA DENEYİM", AMBER, 84, Z["aday"])])
    kutu(img, t, Z["sonra"], Z["sinav"] - 0.1, [("DERSLİK", WHITE, 74, None), ("SİMÜLATÖR", CYAN, 74, Z["simu"]), ("İŞ BAŞI", AMBER, 74, Z["isb"])])
    kutu(img, t, Z["sinav"], Z["ikin"] - 0.1, [("SINAV 2 PARÇA", WHITE, 84, None), ("1. YAZILI", CYAN, 88, Z["ilki"])])
    kutu(img, t, Z["ikin"], Z["gec"] - 0.1, [("2. UYGULAMALI", CYAN, 88, None), ("SANTRAL TURU", WHITE, 74, Z["aday2"]), ("SİMÜLATÖR", AMBER, 74, Z["sonra2"])])
    kutu(img, t, Z["gec"], Z["her"] - 0.1, [("LİSANSINI ALDI", CYAN, 84, None), ("SINAVLAR BİTMEDİ", AMBER, 84, Z["ama2"])])
    kutu(img, t, Z["her"], Z["isten"] - 0.1, [("HER YIL: SINAV", CYAN, 88, None), ("2 YILDA BİR: HEKİM", AMBER, 78, Z["iki"])])
    kutu(img, t, Z["isten"], Z["yani"] - 0.1, [("İŞTEN AYRILIRSA", WHITE, 78, None), ("LİSANS SONA ERER", AMBER, 82, Z["sona"])])
    kutu(img, t, Z["yani"], END0, [("BİR KEZ KAZANILMAZ", WHITE, 76, None), ("TEKRAR HAK EDİLİR", AMBER, 82, Z["tekrar"])])


K.kur("render_operator_lisansi_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
