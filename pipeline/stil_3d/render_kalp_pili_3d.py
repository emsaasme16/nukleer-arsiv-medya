#!/usr/bin/env python3
"""Gercekci 3D Short: Kalp pilinde neden plutonyum vardi?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, "Backgrounder on Plutonium"
https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-plutonium
Kalp pilinin ic duzeni temsilidir.
"""
from maket2 import *
import render_voyager_3d as vo
import render_yakit_demeti_3d as yd
import atom

NAME = "kalp-pilinde-neden-plutonyum-vardi"
K = Kisa(NAME, vurgu=['plütonyumla', 'nereden', ('insan', 'yapımı'), ('nötron', 'plütonyum'), 'plütonyum-238', 'uzay', 'alfa', 'kolayca', 'solunursa', ('yüzde', 'biri'), 'yeniden', 'kanalda', 'takip'],
         kaynak=YAV + [("Plutonium bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(peki=zt("Peki"), pl=zt("Plütonyumun"), rea=zt("Reaktörde"), yut=zt("yutunca"), kalp=zt("Kalp", 2), p238=zt("plütonyum-238"), ayni=zt("Aynı"), uz=zt("uzun"), yay=zt("Yaydığı"), kisa=zt("Kısa"),
         ama=zt("Ama"), amer=zt("Amerika'daki"), yuz=zt("yüzde"), baz=zt("Bazı", 2))


def pilsah(u, t, e0, e1, g0, kesik, fov=44, d=0.0):
    S = ko.hol(((0, 0, 0), 3.0), 1.0)
    S.add(CYL, TRS((0, -1.10, 0), s=(1.35, 0.20, 1.0)), r((58, 72, 92)))
    S.add(CYL, TRS((0, -0.97, 0), s=(0.30, 0.08, 0.30)), L.CEL)
    pil(S, TRS((0, -0.02, 0), ry(d + 0.10 * math.sin(t * 0.8)), 0.98), kesik, 0.9 + 0.1 * math.sin(t * 3))
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return pilsah(u, t, (1.2, 1.2, 8.2), (0.8, 1.0, 7.4), (0.08, 0.28, 0), 0.0, d=-0.35)
def sh_a2(u, t): return pilsah(u, t, (-1.0, 1.1, 7.6), (-0.6, 0.9, 6.8), (0.05, 0.28, 0), sm(clamp01(u / 0.8)), d=0.25)
def sh_a3(u, t): return pilsah(u, t, (-0.9, 0.7, 6.4), (-0.6, 0.6, 5.9), (0.0, 0.28, 0), 1.0, d=0.15)


def sh_yut(u, t):
    """U-238 cekirdegi notron yutar; bolunmez."""
    S = Sahne()
    atom_ortami(S)
    U = atom.get("U238")
    tv = Z["yut"]
    v = t - tv
    pos = np.array((-3.6, 2.6, 3.4))
    w = 1 + (0.06 * math.sin(v * 9) * math.exp(-v * 1.2) if v > 0 else 0)
    gl = 0.35 * math.exp(-v * 0.9) if v > 0 else 0.0
    atom.draw(S, U.P * w, U.isp, (0, 0, 0), 0.62, ry(0.3 * t) @ rx(0.3), glow=gl)
    if v < 0:
        k = clamp01((v + 1.7) / 1.7)
        p0 = np.array((-19.0, 12.0, 6.0))
        p = p0 + (pos - p0) * k
        atom.neutron(S, p, 0.62, glow=1.4, trail=[p + (p0 - pos) * 0.03 * j for j in range(1, 9)])
    else:
        S.particle((0, 0, 0), 15 + 12 * v, (0.45, 0.75, 1.0, 0.35 * math.exp(-v * 1.6)), kind=0, add=True)
    atom.dust(S, t, n=130, R=45, a=0.2)
    return ciz(S, kc(u, (2, 5, 43), (1, 4, 40), (0, 1.5, 0), fov=42), t)


def sh_kagit(u, t):
    """alfa parcaciklari kagitta durur."""
    S = Sahne()
    doz.lab_ortam(S)
    doz.lab(S)
    doz.kaynak(S, TRS((-0.42, 1.10, 0)), t)
    doz.engel(S, TRS((0.16, 0.905, 0)), "kagit", 0.6)
    for i in range(9):
        f = (t * 0.62 + i / 9) % 1.0
        y = 0.10 * math.sin(i * 2.4)
        p = np.array((-0.34 + 0.485 * f, 1.10 + y * f, 0.10 * math.cos(i * 1.9) * f))
        doz.alfa(S, p, t + i, s=0.0115, a=1.0 if f < 0.93 else (1 - f) / 0.07)
    return ciz(S, kc(u, (0.42, 1.45, 1.75), (0.28, 1.38, 1.55), (-0.10, 1.09, 0), fov=44, near=0.02), t)


def sh_kap(u, t): return yd.bk.kab_sahne(t, yd.bk.kcam(u, (1.0, 7.4, 18.4), (0.8, 7.0, 17.4), (0, 5.0, 0), (0, 4.8, 0), 50), cut=1.0, kor=0.5, on=1.0, isik=1.6)


def sh_akc(u, t):
    S = ko.hol(((0, 0.2, 0), 3.4), 1.0)
    akciger(S, TRS((0, 0.02, 0), ry(0.12 * math.sin(t * 0.7)), 1.08), t, 1.0, u + 0.3)
    return ciz(S, kc(u, (1.0, 0.8, 7.2), (0.6, 0.6, 6.5), (0, 0.20, 0), fov=46), t)


def sh_yuzde(u, t):
    """100 parcadan 1'i plutonyum."""
    S = ko.hol(((0, 0.4, 0), 4.0), 1.0)
    k = sm(clamp01((t - Z["yuz"] + 0.2) / 0.5))
    S.add(BOX, TRS((0, -0.98, 0), s=(3.7, 0.14, 1.3)), ko.KP.CELIK_KESIT)
    for i in range(10):
        for j in range(10):
            p = (i == 6 and j == 6)
            c = r((128, 134, 142), 0.06, 0.85) if not p else r(tuple(int(a + (b - a) * k) for a, b in zip((128, 134, 142), (255, 130, 30))), 0.7 * k)
            S.add(CYL, TRS((-1.35 + 0.30 * i, -0.76 + 0.30 * j, 0.22 * k if p else 0.0), rx(math.pi / 2), (0.132, 0.34, 0.132)), c)
    return ciz(S, kc(u, (-1.3, 1.1, 9.0), (-0.8, 0.95, 8.4), (0, 0.65, 0), fov=46, dur=4.0), t)


SHOTS = [(-1.0, sh_a1), (Z["peki"] - 0.1, sh_a2), (Z["pl"] - 0.1, sh_kap), (Z["rea"] - 0.1, sh_yut), (Z["kalp"] - 0.1, sh_a3), (Z["p238"] - 0.1, vo.sh_t1), (Z["ayni"] - 0.1, vo.sh_a1), (Z["uz"] - 0.1, vo.sh_r1),
         (Z["yay"] - 0.1, vo.sh_c1), (Z["kisa"] - 0.1, sh_kagit), (Z["ama"] - 0.1, sh_akc), (Z["amer"] - 0.1, yd.sh_o1), (Z["yuz"] - 0.6, sh_yuzde), (Z["baz"] - 0.1, yd.sh_p1), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["pl"] - 0.1, [("BU KALP PİLİNDE", WHITE, 80, None), ("PLÜTONYUM VARDI", AMBER, 86, None)])
    kutu(img, t, Z["pl"], Z["rea"] - 0.1, [("NEREDEYSE TAMAMI", WHITE, 80, None), ("İNSAN YAPIMI", AMBER, 96, Z["pl"] + 0.8)])
    kutu(img, t, Z["rea"], Z["kalp"] - 0.1, [("URANYUM + NÖTRON", CYAN, 82, None), ("= PLÜTONYUM", AMBER, 92, Z["yut"])])
    kutu(img, t, Z["kalp"], Z["ayni"] - 0.1, [("KALP PİLİNDEKİ TÜR", WHITE, 74, None), ("PLÜTONYUM-238", AMBER, 92, Z["p238"])])
    kutu(img, t, Z["ayni"], Z["yay"] - 0.1, [("UZAY ARAÇLARINA DA", WHITE, 74, None), ("ISI SAĞLIYOR", AMBER, 92, Z["uz"])])
    kutu(img, t, Z["yay"], Z["ama"] - 0.1, [("ÇOĞUNLUKLA ALFA IŞINI", WHITE, 68, None), ("KOLAYCA DURUR", YES, 90, Z["kisa"])])
    kutu(img, t, Z["ama"], Z["amer"] - 0.1, [("AMA SOLUNURSA", WHITE, 84, None), ("AKCİĞERE ZARAR VEREBİLİR", (255, 110, 86), 62, Z["ama"] + 1.0)])
    kutu(img, t, Z["amer"], Z["baz"] - 0.1, [("KULLANILMIŞ YAKITIN", WHITE, 74, None), ("%1'İ PLÜTONYUM", AMBER, 92, Z["yuz"])])
    kutu(img, t, Z["baz"], END0, [("BAZI ÜLKELERDE", WHITE, 80, None), ("YENİDEN YAKIT OLUYOR", CYAN, 72, None)])


K.kur("render_kalp_pili_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
