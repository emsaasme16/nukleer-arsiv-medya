#!/usr/bin/env python3
"""Gercekci 3D Short: 3030 megavat isinin ne kadari elektrik olur? (santral-isisinin-ne-kadari-elektrik-olur.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-15 yerel Shorts gorevi (Bolum 6: Isidan elektrige; enerji hesabi).
Kaynaklar (2026-12-15 acilip okundu):
- IAEA, "Efficient Water Management in Water Cooled Reactors", Nuclear Energy Series NP-T-2.6 (2012),
  https://www-pub.iaea.org/MTCD/Publications/PDF/P1569_web.pdf: Table 3 "COMPARISON OF HEAT DISSIPATION FOR DIFFERENT
  EFFICIENCIES FOR A TYPICAL 1000 MW(e) POWER PLANT": Thermal power 3030 MW(th), Efficiency 33%, Dissipated heat via
  turbine condenser 2030 MW(th); "(In any steam cycle plant there is a loss of about two thirds of the energy due to the
  intrinsic limitations of turning heat into mechanical energy)"; "If the power plant is next to the sea, a big river or
  large inland water body the cooling may be achieved simply with a once-through cooling system"; "Modern reactors have
  moved from the 33% to 36-39% efficiency"; "Older ones are often only 32-33% efficient (Table 3)."
- IAEA haberi (28 Haziran 2018), "Nuclear Power beyond Electricity: towards Greater Efficiency in Energy Production and
  Water Management": "Currently there are more than 70 nuclear power plants operating in cogeneration mode";
  "otherwise wasted heat from electricity generation is put to productive use in district heating, desalination or
  hydrogen production."
Gorsel: santral sahasi + kum saati kule ve bulut (render_sogutma_kulesi_3d), priz ve iletim hatti, reaktor ve
basinclandirici, turbin salonu ve yogusturucu (render_santral_elektrik_3d / render_kaynar_su_3d), kazan ocagi
(her buhar santrali); ekranda enerji bolunmesi cubuklari (3030 -> 1000 + 2030 MW).
Ses: birlesik mp3 (ana kayit + V1 kapanis, 7 uzun duraklama 0,35 sn'ye kisaltildi).
Kullanim: WORK=... KALITE=2 FPS=60 python3 render_santral_verim_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
import render_sogutma_kulesi_3d as sk
import render_santral_elektrik_3d as se

NAME = "santral-isisinin-ne-kadari-elektrik-olur"
K = Kisa(NAME,
         vurgu=["3030 MW", "1000 MW'ı", "tablodan", "%33", "elektriğe", "2030 MW", "havaya", "arıza", "hayır", "ikisi",
                "sınırı", "%36", "70'ten", ("ısıtabilir", "tatlı"), "ısıdır", "kanalda", "takip"],
         degistir={("üç", "bin", "otuz", "megavat"): "3030 MW", ("bin", "megavatı"): "1000 MW'ı",
                   ("iki", "bin", "otuz", "megavat"): "2030 MW", ("yetmişten",): "70'ten"},
         kaynak=[("IAEA, Efficient Water Management", WHITE, F_SB), ("in Water Cooled Reactors (2012)", MUTED, F_M),
                 ("IAEA, Nuclear Power beyond", WHITE, F_SB), ("Electricity (2018)", MUTED, F_M)])
zt = K.zt
END0 = K.son

Z = dict(ama=zt("Ama"), bin=zt("bin", 2), rakam=zt("Rakamlar"), verim=zt("Verimi"), isinin=zt("Isının"), kalan=zt("Kalan"),
         oradan=zt("Oradan"), nehre=zt("nehre"), kule=zt("kulesiyle"), ariza=zt("arıza"), hayir=zt("Hayır"),
         rapora=zt("Rapora"), cunku=zt("Çünkü"), modern=zt("Modern"), ajansa=zt("Ajansa"), sehir=zt("şehirleri"),
         deniz=zt("deniz"), yani=zt("Yani"), elektrik=zt("elektrik"), isidir=zt("ısıdır"))
Z["bu2"] = Z["ariza"] - 0.4

TURUNCU = (255, 128, 48)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_ac1(u, t):       # acilis: santral, kule ve bulut, genis
    return sk.sh_a1(u, t)


def sh_ac2(u, t):       # koruma kabi on planda (reaktor binasi)
    return sk.sh_reaktor(u, t)


def sh_dongu1(u, t):
    return sk.sh_dongu1(u, t)


def sh_dongu3(u, t):
    return sk.sh_dongu3(u, t)


def sh_bulut(u, t):     # bulutun tepesi, tele (sk.sh_a2 ile ayni; gol planindan parlaklik sicramasin diye poz 0,8)
    return sk.dis_sahne(t, sk.orbit(u, 0.25, -0.05, 620, 590, 210, 230, sk.TOP + (40, 70, 0), 34), poz=0.8)


def sh_son2(u, t):      # sk.sh_son2, poz 0,9 (turbin salonundan gecis)
    return sk.dis_sahne(t, sk.orbit(u, 1.1, 0.06, 700, 680, 60, 70, (-40, 150, -230), 48), poz=0.9)


SHOTS = [(-1.0, sh_ac1), (2.6, sh_ac2), (Z["ama"] - 0.15, se.sh_a1), (Z["bin"] + 0.2, se.sh_a2),
         (Z["rakam"] - 0.1, se.sh_n3), (Z["rakam"] + 2.1, se.sh_n4),
         (Z["verim"] - 0.1, sh_dongu1), (Z["isinin"] - 0.1, se.sh_t2), (Z["isinin"] + 2.2, se.sh_k1),
         (Z["kalan"] - 0.1, se.sh_y1), (Z["kalan"] + 2.0, se.sh_y2),
         (Z["oradan"] - 0.1, sk.sh_gol1), (Z["kule"] - 0.1, sk.sh_tepe1),
         (Z["bu2"] - 0.1, sk.sh_duman), (Z["rapora"] - 0.1, se.sh_f1), (Z["rapora"] + 2.4, se.sh_f1b),
         (Z["cunku"] - 0.1, se.sh_t1), (Z["cunku"] + 1.6, se.sh_t2),
         (Z["modern"] - 0.1, sh_son2), (Z["modern"] + 2.1, sk.sh_dongu2),
         (Z["ajansa"] - 0.1, sk.sh_nrc2), (Z["ajansa"] + 2.2, sh_dongu3),
         (Z["sehir"] - 0.5, sk.sh_nrc3), (Z["deniz"] - 0.1, sk.sh_gol2),
         (Z["yani"] - 0.1, sh_bulut), (Z["yani"] + 2.1, sk.sh_son1), (END0, sk.sh_son3)]


def diyagram(img, t):
    """enerji bolunmesi: 3030 MW isi -> 1000 MW elektrik + 2030 MW sogutma suyu (IAEA Tablo 3)."""
    k = win(t, Z["verim"], Z["bu2"] - 0.1, 0.25)
    if k <= 0.003:
        return
    ek = fade(t, Z["oradan"], Z["oradan"] + 0.3)
    koyu_kutu(img, 60, 320, 1020, int(800 + 70 * ek), k)
    label(img, "VERİM ≈ %33", 540, 385, k, 64, CYAN, F_XB, 900)
    X0, WF = 110, 860.0
    a1 = k * fade(t, Z["verim"] + 0.2, Z["verim"] + 0.5)
    label(img, "REAKTÖR ISISI · 3030 MW", 540, 460, a1, 44, WHITE, F_B, 900)
    bar(img, X0, 515, WF, sm(clamp01((t - Z["verim"] - 0.2) / 0.8)), TURUNCU, h=40, a=a1)
    a2 = k * fade(t, Z["isinin"] - 0.1, Z["isinin"] + 0.2)
    label(img, "ELEKTRİK · 1000 MW (≈ 1/3)", 540, 585, a2, 44, AMBER, F_B, 900)
    bar(img, X0, 640, WF * 1000 / 3030, sm(clamp01((t - Z["isinin"]) / 0.7)), AMBER, h=40, a=a2)
    a3 = k * fade(t, Z["kalan"] - 0.1, Z["kalan"] + 0.2)
    label(img, "SOĞUTMA SUYUNA · 2030 MW (≈ 2/3)", 540, 705, a3, 44, CYAN, F_B, 900)
    bar(img, X0 + WF * 1000 / 3030, 760, WF * 2030 / 3030, sm(clamp01((t - Z["kalan"]) / 0.7)), CYAN, h=40, a=a3)
    label(img, "DENİZ · NEHİR · KULEYLE HAVA", 540, 832, k * ek, 42, WHITE, F_B, 900)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["rakam"] - 0.1, [("3030 MW ISI", AMBER, 104, None), ("PRİZE YALNIZCA", WHITE, 72, None),
                                           ("1000 MW", CYAN, 104, None)])
    kutu(img, t, Z["rakam"], Z["verim"] - 0.1, [("IAEA RAPORU, TABLO 3", CYAN, 64, None),
                                                ("TİPİK 1000 MW SANTRAL", WHITE, 58, None)])
    diyagram(img, t)
    kutu(img, t, Z["bu2"], Z["rapora"] - 0.1, [("BU BİR ARIZA MI?", WHITE, 84, None)])
    a = fade(t, Z["hayir"] - 0.05, Z["hayir"] + 0.15) * (1 - fade(t, Z["rapora"] - 0.35, Z["rapora"] - 0.1))
    stamp(img, "HAYIR", 540, 620, a, CYAN, 140, pop=0.3 * (1 - fade(t, Z["hayir"], Z["hayir"] + 0.35)))
    kutu(img, t, Z["rapora"], Z["modern"] - 0.1, [("HER BUHAR SANTRALİNDE", WHITE, 62, None),
                                                  ("ENERJİNİN ≈ 2/3'Ü KAYBOLUR", AMBER, 62, None),
                                                  ("ISIDAN HAREKETE: DOĞAL SINIR", WHITE, 50, Z["cunku"])])
    kutu(img, t, Z["modern"], Z["ajansa"] - 0.1, [("MODERN REAKTÖRLER", WHITE, 70, None), ("%33 YERİNE %36-39", AMBER, 92, None)])
    kutu(img, t, Z["ajansa"], Z["yani"] - 0.1, [("70'TEN FAZLA SANTRAL", AMBER, 72, None), ("ISI DA ÜRETİR", WHITE, 72, None),
                                                ("ŞEHİR ISITMA · TATLI SU", CYAN, 54, Z["sehir"])])
    kutu(img, t, Z["yani"], Z["elektrik"] - 0.1, [("EN BÜYÜK ÇIKTI?", WHITE, 84, None)])
    kutu(img, t, Z["elektrik"], END0, [("ELEKTRİK DEĞİL", WHITE, 74, None), ("ISI", AMBER, 130, Z["isidir"])])


K.kur("render_santral_verim_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
