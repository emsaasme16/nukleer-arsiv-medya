#!/usr/bin/env python3
"""Gercekci 3D Short: Three Mile Island cevresi kac milirem aldi? (three-mile-island-cevresi-kac-milirem-aldi.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-19 yerel Shorts gorevi (Sezon 2, Bolum 11: Three Mile Island; "Mit mi: TMI cevreye
buyuk radyasyon yaydi" fikri, haftalik ders kalibi: somut + kaynakli sayi + "ama").
Kaynak (2026-12-19 nrc.gov'dan tarayicida acildi ve okundu): ABD NRC, "Backgrounder on the Three Mile Island Accident":
- "The Three Mile Island Unit 2 reactor, near Middletown, Pa., partially melted down on March 28, 1979. This was the most
  serious accident in U.S. commercial nuclear power plant operating history, although its small radioactive releases had
  no detectable health effects on plant workers or the public."
- "The approximately 2 million people around TMI-2 during the accident are estimated to have received an average
  radiation dose of only about 1 millirem above the usual background dose. To put this into context, exposure from a
  chest X ray is about 6 millirem and the area's natural radioactive background dose is about 100-125 millirem per year
  for the area. The accident's maximum dose to a person at the site boundary would have been less than 100 millirem
  above background."
Gorsel: kum saati kuleli santral sahasi (render_sogutma_kulesi_3d), reaktor kabi ve basinclandirici
(render_santral_elektrik_3d), gogus rontgeni odasi ve mahalle evleri (render_doz_3d / render_radon_3d), tesis siniri:
cit ve insanlar (sk.sh_nrc1); ekranda dogrusal doz cubuklari (125 mrem = tam). Logo/marka yok.
Ses: birlesik mp3 (ana kayit + V1 kapanis). Kullanim: WORK=... KALITE=2 FPS=60 python render_tmi_doz_3d.py still 0 5 ... |
render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_santral_elektrik_3d as se
import render_doz_3d as dz

NAME = "three-mile-island-cevresi-kac-milirem-aldi"
K = Kisa(NAME,
         vurgu=["2 milyon", "röntgenden", "1979", "eridi", "ciddi", "radyasyon", "2 milyon", "1 milirem", "6 milirem", "doğal",
                "altında", "görülmedi", "küçüktü", "kanalda", "takip"],
         degistir={("iki", "milyon"): "2 milyon", ("bir", "milirem."): "1 milirem.", ("altı", "milirem."): "6 milirem."},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Backgrounder on the Three Mile", MUTED, F_M),
                 ("Island Accident", MUTED, F_M)])
zt = K.zt
END0 = K.son

Z = dict(ama=zt("Ama"), y1979=zt("1979."), three=zt("Three"), kismen=zt("kısmen"), amerikan=zt("Amerikan"),
         ticari=zt("ticari"), en=zt("en"), peki=zt("Peki"), santralin=zt("Santralin"), kisi=zt("Kişi", 3),
         bir=zt("Bir", 2), gogus=zt("göğüs"), bolgenin=zt("Bölgenin"), yilda=zt("yılda"), tesis=zt("Tesis"),
         calisan=zt("Çalışanlarda"), yani=zt("Yani"), ama2=zt("ama", 2))


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
SHOTS = [(-1.0, sk.sh_a1), (Z["ama"] - 0.1, dz.sh_r1),
         (Z["y1979"] - 0.1, sk.sh_dongu1), (Z["three"] - 0.1, sk.sh_reaktor), (Z["kismen"] - 0.1, se.sh_n3),
         (Z["amerikan"] - 0.1, se.sh_n4), (Z["ticari"] - 0.1, sk.sh_boy2),
         (Z["peki"] - 0.1, sk.sh_duman), (Z["santralin"] - 0.1, dz.sh_e1), (Z["santralin"] + 1.7, sk.sh_son1),
         (Z["kisi"] - 0.1, dz.sh_e2), (Z["gogus"] - 0.3, dz.sh_r2),
         (Z["bolgenin"] - 0.1, dz.sh_g1), (Z["yilda"] - 0.1, dz.sh_t1),
         (Z["tesis"] - 0.1, sk.sh_nrc1), (Z["tesis"] + 2.2, sk.sh_nrc2),
         (Z["calisan"] - 0.1, sk.sh_nrc3), (Z["calisan"] + 2.0, dz.sh_e1),
         (Z["yani"] - 0.1, sk.sh_dongu3), (Z["ama2"] - 0.1, sk.sh_son1), (END0, sk.sh_son3)]


def cubuklar(img, t):
    """dogrusal doz olcegi (125 mrem = tam): TMI ort. ek doz 1, gogus rontgeni 6, dogal yillik 100-125, sinir < 100."""
    a = win(t, Z["kisi"], Z["calisan"] - 0.1, 0.3)
    if a <= 0.003:
        return
    X0, WF = 110, 860.0
    rows = [("TMI: ortalama ek doz · ≈ 1", 1, None, AMBER, Z["kisi"]),
            ("Göğüs röntgeni · ≈ 6", 6, None, WHITE, Z["bir"]),
            ("Bölgenin doğal radyasyonu · yılda 100-125", 100, 125, CYAN, Z["bolgenin"]),
            ("Tesis sınırı, en yüksek ek doz · < 100", 100, None, AMBER, Z["tesis"])]
    n = sum(sm(clamp01((t - r[4] + 0.15) / 0.4)) for r in rows)
    koyu_kutu(img, 60, 320, 1020, int(420 + n * 118 + 30), a)
    label(img, "DOZ (milirem)", 540, 375, a, 48, CYAN, F_B)
    for i, (ad, v0, v1, col, tg) in enumerate(rows):
        k = a * fade(t, tg - 0.15, tg + 0.25)
        y = 450 + i * 118
        label(img, ad, 540, y, k, 38, WHITE, F_SB, 900)
        g = sm(clamp01((t - tg + 0.1) / 0.8))
        bar(img, X0, y + 52, max(6.0, WF * v0 / 125.0), g, col, h=34, a=k)
        if v1:
            bar(img, X0 + WF * v0 / 125.0, y + 52, WF * (v1 - v0) / 125.0, g, col, h=34, a=k * 0.45)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["ama"] - 0.1, [("2 MİLYON KİŞİ", AMBER, 104, None), ("KAZANIN YANINDA", WHITE, 74, None)])
    kutu(img, t, Z["ama"], Z["y1979"] - 0.1, [("ORTALAMA DOZ:", WHITE, 74, None), ("BİR RÖNTGENDEN AZ", CYAN, 84, None)])
    kutu(img, t, Z["y1979"], Z["amerikan"] - 0.1, [("28 MART 1979", CYAN, 72, None), ("THREE MILE ISLAND", WHITE, 70, None),
                                                   ("2. ÜNİTE KISMEN ERİDİ", AMBER, 74, None)])
    kutu(img, t, Z["amerikan"], Z["peki"] - 0.1, [("ABD NÜKLEER DÜZENLEME", CYAN, 58, None), ("KURULU (NRC):", CYAN, 58, None),
                                                  ("ABD TİCARİ SANTRALLERİNİN", WHITE, 56, None),
                                                  ("EN CİDDİ KAZASI", AMBER, 88, None)])
    kutu(img, t, Z["peki"], Z["santralin"] - 0.1, [("DIŞARI NE KADAR", WHITE, 72, None), ("RADYASYON ÇIKTI?", WHITE, 80, None)])
    kutu(img, t, Z["santralin"], Z["kisi"] - 0.1, [("ÇEVREDE", WHITE, 70, None), ("≈ 2 MİLYON KİŞİ", AMBER, 96, None)])
    cubuklar(img, t)
    kutu(img, t, Z["calisan"], Z["yani"] - 0.1, [("SAPTANABİLİR SAĞLIK", WHITE, 66, None), ("ETKİSİ GÖRÜLMEDİ", AMBER, 80, None),
                                                 ("ÇALIŞANLARDA VE HALKTA", WHITE, 52, None)])
    kutu(img, t, Z["yani"], END0, [("KAZA BÜYÜKTÜ", WHITE, 90, None), ("ÇIKAN DOZ KÜÇÜKTÜ", AMBER, 80, None)])


K.kur("render_tmi_doz_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
