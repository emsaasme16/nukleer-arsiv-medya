#!/usr/bin/env python3
"""Gercekci 3D Short: Santralden denize donen su kac derece isinir? (denize-donen-su-kac-derece-isinir.mp4),
1080x1920, KALITE=2, 60 fps. 2026-12-15 yerel Shorts gorevi (Bolum 6: Isidan elektrige; yogusturucu ve dolasim suyu).
Kaynak (2026-12-15 nrc.gov'dan tarayicida acildi; SHA-256 ced3abb0...6970 yerel kopyayla ayni, metni okundu):
ABD NRC, Reactor Concepts Manual, bolum 1 "Nuclear Power for Electrical Generation":
- "all steam plants, whether nuclear or fossil-fueled, need a circulating water system to remove excess heat from the
  steam system in order to condense the steam, and transfer that heat to the environment."
- "The circulating water system pumps water from the environment (river, lake, ocean) through thousands of metal tubes
  in the plant's condenser. Steam exiting the plant's turbine is very rapidly cooled and condensed into water when it
  comes in contact with the much cooler tubes. Since the tubes provide a barrier between the steam and the environment,
  there is no physical contact between the plant's steam and the cooling water. Because a condenser operates at a
  vacuum, any tube leakage in this system will produce an 'inflow' of water into the condenser rather than an 'outflow'
  of water to the environment."
- "Power plants located on the ocean (or other large bodies of water) will often discharge their circulating water
  directly back to the ocean under strict environmental protection regulations. ... The expected temperature increase
  from circulating water inlet to outlet is about 5 to 10 degrees Fahrenheit."  (5-10 °F fark = 2,8-5,6 °C ≈ 3-6 °C)
Gorsel: kiyi santrali ve desarj agzindan yayilan ilik su, turbin salonu, kesitli ana yogusturucu ve tup demeti
(../uzun_3d/bolum06.py: salon_sahne, kond_parcaciklar, santral_gun; dikey kadraja yeni kameralar).
Kullanim: WORK=... KALITE=2 FPS=60 python3 render_denize_donen_su_3d.py still 0 5 ... | render | olc | bilgi
"""
from short_kit import *
# bolum06 sahne surelerini once $CUES, sonra $WORK/cues.json'dan okur; render WORK'unde bu Short'un tek sahnelik cues.json'u var
os.environ["CUES"] = os.path.join(HERE, "..", "..", "bolum-06", "cizim", "cues.json")
import bolum06 as b6

NAME = "denize-donen-su-kac-derece-isinir"
K = Kisa(NAME,
         vurgu=["denizden", ("3-6 derece", "ısınmış"), "dolaşım", "suya", "binlerce", "yoğuşur", "karışır", "hayır",
                "duvar", "vakumda", "içeri", "çevre", "3-6 °C'dir", "dokunmaz", "kanalda", "takip"],
         degistir={("üç", "ila", "altı", "derece"): "3-6 derece", ("üç", "ila", "altı", "santigrat", "derecedir"): "3-6 °C'dir"},
         kaynak=[("ABD Nükleer Düzenleme Kurulu (NRC):", WHITE, F_SB), ("Reactor Concepts Manual, bölüm 1", MUTED, F_M)])
zt = K.zt
END0 = K.son

Z = dict(ama=zt("Ama"), amerikan=zt("Amerikan"), bu=zt("Bu", 2), deniz=zt("Deniz"), binlerce=zt("binlerce"), buhar=zt("Buhar"),
         peki=zt("Peki"), hayir=zt("Hayır"), borular=zt("Borular"), ustelik=zt("Üstelik"), bir=zt("Bir", 3), su=zt("Su", 4),
         girisle=zt("Girişle"), yani=zt("Yani"))

CX = 6.0                                   # 2. alcak basinc turbininin altindaki yogusturucu (bolum06.kond_parcaciklar)


def dcam(u, e0, e1, g0, g1=None, fov=50, dur=3.0, far=9000, ap=0.0):
    return kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.1, far=far, ap=ap)


# ----------------------------------------------------------------- kiyi santrali, desarj
def deniz_sahne(u, cam, ilik=1.0):
    S = b6.santral_gun(u, cam)
    rng = np.random.default_rng(12)
    for k in range(70):                   # desarj agzindan yayilan ilik su (hafif turuncu, mat)
        ph = (k / 70 + u * 0.02) % 1.0
        p = (-150.0 - ph * 60 + rng.uniform(-6, 6), 0.9, -40.0 + rng.uniform(-10, 10) * (0.4 + ph))
        S.particle(p, 6 + 10 * ph, (0.95, 0.62, 0.38, 0.16 * ilik * (1 - ph)), kind=1, seed=k, rot=k)
    return ciz(S, cam, u)


def sh_d1(u, t):        # acilis: denizden santrale, alcak
    return deniz_sahne(t, dcam(u, (-300, 9, 60), (-285, 10, 50), (0, 30, -10), fov=48, dur=4.0))


def sh_d2(u, t):        # desarj agzi ve ilik su
    return deniz_sahne(t, dcam(u, (-250, 22, 30), (-240, 20, 20), (-175, 2, -40), fov=50))


def sh_d3(u, t):        # havadan, kiyi ve santral
    return deniz_sahne(t, dcam(u, (-330, 120, 120), (-310, 115, 100), (-60, 10, -30), fov=50))


def sh_d4(u, t):        # su alma: santral arkada, deniz on planda
    return deniz_sahne(t, dcam(u, (-260, 14, 20), (-250, 16, 10), (0, 25, -20), fov=46))


def sh_d5(u, t):        # genis kapanis
    return deniz_sahne(t, dcam(u, (-380, 60, 180), (-360, 64, 160), (-20, 30, -30), fov=46, dur=5.0))


# ----------------------------------------------------------------- turbin salonu ve yogusturucu
def salon(u, cam, sh=((0, -2, 0), 60), kond=False, **kw):
    S = b6.salon_sahne(u, sh=sh, kesit=1.0, **kw)
    if kond:                               # kesitli yogusturucu yakin planlari: tup demeti okunsun (bolum06 ayari koyu)
        S.exposure *= 1.9
        S.light((CX + 6.0, -6.5, 9.0), 22.0, (0.95, 0.97, 1.0), 2.2)
    return S


def kp(S, t, buhar=1.0):
    b6.kond_parcaciklar(S, t, a=0.6, cx=CX, buhar=buhar)


def sh_s1(u, t):        # turbin salonu, dolasim suyu borulari
    return ciz(salon(t, None, sh=((0, -11, 0), 20), sogutma=1.0), dcam(u, (26, 6, 36), (22, 5, 34), (0, -8, 0), (-2, -8.5, 0), fov=56), t)


def sh_s2(u, t):        # turbinden cikan buhar yogusturucuya iner
    S = salon(t, None, buhar=1.0)
    kp(S, t)
    return ciz(S, dcam(u, (26, 2, 30), (22, 0, 27), (4, -6, 0), (5, -7, 0), fov=58), t)


def sh_k1(u, t):        # kesitli yogusturucu: tup demeti
    S = salon(t, None, sh=((6, -10, 0), 14), kond=True)
    kp(S, t)
    return ciz(S, dcam(u, (18, -6.0, 22), (15, -7.0, 18), (CX, -10.5, 0), fov=56, far=600, ap=0.04), t)


def sh_k2(u, t):        # binlerce kucuk metal boru: yakin
    S = salon(t, None, sh=((6, -10, 0), 14), kond=True)
    kp(S, t, buhar=0.0)
    return ciz(S, dcam(u, (15.0, -8.0, 14.5), (14.0, -8.3, 13.4), (CX - 0.5, -11.0, 0), fov=50, far=200, ap=0.05), t)


def sh_k3(u, t):        # buhar soguk borulara deger, yogusur
    S = salon(t, None, sh=((6, -10, 0), 14), kond=True)
    kp(S, t)
    return ciz(S, dcam(u, (16.0, -6.5, 15.5), (12.5, -7.6, 12.0), (CX, -9.6, 0), fov=54, far=600, ap=0.04), t)


def sh_k4(u, t):        # tuplerin icinde deniz suyu akar (karismaz)
    S = salon(t, None, sh=((6, -10, 0), 14), kond=True)
    kp(S, t, buhar=0.0)
    return ciz(S, dcam(u, (13.0, -9.8, 12.0), (12.2, -10.0, 11.0), (CX, -11.6, -1.0), fov=48, far=200, ap=0.05), t)


def sh_k5(u, t):        # vakum: yogusturucu genis, ters aci
    S = salon(t, None, sh=((6, -10, 0), 14), kond=True)
    kp(S, t)
    return ciz(S, dcam(u, (-6, 4.0, 22), (-4.5, 3.5, 20.5), (CX, -10.0, 0), fov=56, far=600, ap=0.04), t)


def sh_d6(u, t):        # desarj agzi, su seviyesinden
    return deniz_sahne(t, dcam(u, (-215, 3, -5), (-208, 3.2, -10), (-160, 4, -40), fov=52))


def sh_s3(u, t):        # turbin salonu, yukaridan genis
    return ciz(salon(t, None, sogutma=1.0, buhar=1.0), dcam(u, (-24, 22, 40), (-20, 20, 37), (2, -6, 0), fov=58), t)


SHOTS = [(-1.0, sh_d1), (2.6, sh_d2), (Z["ama"] + 1.4, sh_d6), (Z["amerikan"] - 0.1, sh_s1), (Z["amerikan"] + 2.4, sh_d4),
         (Z["amerikan"] + 4.6, sh_s3), (Z["bu"] - 0.1, sh_s2), (Z["bu"] + 2.0, sh_k5),
         (Z["deniz"] - 0.1, sh_k1), (Z["binlerce"] - 0.1, sh_k2), (Z["buhar"] - 0.1, sh_k3), (Z["peki"] - 0.1, sh_k4),
         (Z["borular"] - 0.1, sh_k2), (Z["borular"] + 2.0, sh_k3), (Z["ustelik"] - 0.1, sh_k5), (Z["bir"] - 0.1, sh_k4),
         (Z["su"] - 0.1, sh_d2), (Z["girisle"] - 0.1, sh_d3), (Z["girisle"] + 2.4, sh_d4), (Z["yani"] - 0.1, sh_d1),
         (Z["yani"] + 2.2, sh_d3), (END0, sh_d5)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["amerikan"] - 0.1, [("DENİZDEN ÇEKİLİR", WHITE, 76, None), ("DENİZE DÖNER", WHITE, 76, None),
                                              ("YALNIZCA +3-6 °C", AMBER, 96, None)])
    kutu(img, t, Z["amerikan"], Z["deniz"] - 0.1, [("ABD NÜKLEER DÜZENLEME", CYAN, 58, None), ("KURULU (NRC):", CYAN, 58, None),
                                                   ("DOLAŞIM SUYU SİSTEMİ", WHITE, 62, Z["amerikan"] + 2.6)])
    kutu(img, t, Z["deniz"], Z["peki"] - 0.1, [("YOĞUŞTURUCU", WHITE, 80, None), ("BİNLERCE METAL BORU", AMBER, 64, Z["binlerce"]),
                                               ("BUHAR DEĞER, SU OLUR", WHITE, 56, Z["buhar"])])
    kutu(img, t, Z["peki"], Z["ustelik"] - 0.1, [("DENİZ SUYU BUHARLA", WHITE, 66, None), ("KARIŞIR MI?", WHITE, 80, None)])
    a = fade(t, Z["hayir"] - 0.05, Z["hayir"] + 0.15) * (1 - fade(t, Z["ustelik"] - 0.35, Z["ustelik"] - 0.1))
    stamp(img, "HAYIR", 540, 760, a, CYAN, 140, pop=0.3 * (1 - fade(t, Z["hayir"], Z["hayir"] + 0.35)))
    kutu(img, t, Z["ustelik"], Z["su"] - 0.1, [("YOĞUŞTURUCU VAKUMDA", WHITE, 64, None), ("SIZINTI OLURSA", WHITE, 64, Z["bir"]),
                                               ("SU İÇERİ AKAR", AMBER, 84, Z["bir"] + 1.2)])
    kutu(img, t, Z["su"], Z["yani"] - 0.1, [("GİRİŞLE ÇIKIŞ ARASI", WHITE, 64, None), ("≈ 3-6 °C", AMBER, 120, None),
                                            ("(5-10 °F)", WHITE, 50, None)])
    kutu(img, t, Z["yani"], END0, [("DENİZ ISIYI TAŞIR", WHITE, 70, None), ("BUHARA DOKUNMAZ", AMBER, 74, None)])


K.kur("render_denize_donen_su_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
