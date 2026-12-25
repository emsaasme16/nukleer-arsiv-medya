#!/usr/bin/env python3
"""Gercekci 3D Short: Trityum sudan neden filtreyle ayrilmaz?, 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-25 acildi ve okundu): ABD NRC, https://www.nrc.gov/regulations-legislation/fact-sheets-brochures/backgrounder-on-tritium-radiation-protection-limits-and-drinking-water-standards
Modeller, renkler ve kisiler temsili.
"""
from maket3 import *
import render_duman_dedektoru_3d as dd
import render_sut_olcumu_3d as so

NAME = "trityum-sudan-neden-filtreyle-ayrilmaz"
K = Kisa(NAME, vurgu=['su', ('hiçbir', 'filtre'), 'trityum', 'radyoaktif', ('suyun', 'kendisi'), 'ayrılamıyor', 'doğada', 'Uzaydan', ('bor', 'nötron'), 'deriyi', ('yarısı', '10'), ('seyrelterek', 'ölçerek'), 'kanalda', 'takip'],
         kaynak=YAV + [("Tritium bilgi notu", ACC, F_M)])
zt, END0 = K.zt, K.son
Z = dict(ama=zt("Ama"), cun=zt("Çünkü"), hid=zt("hidrojenin"), oks=zt("Oksijenle"), suy=zt("suyun"), buy=zt("yüzden"), dog=zt("doğada"), uz=zt("Uzaydan"), sant=zt("Santrallerde"), bor=zt("bor"), yut=zt("yutunca"),
         yay=zt("Yaydığı"), der=zt("deriyi"), vuc=zt("Vücuda"), yar=zt("yarısı"), san=zt("Santraller"), olc=zt("ölçerek"))


def bar(u, t, e0, e1, g0, k, fov=44):
    S = hol(3.2)
    S.add(BOX, TRS((0, -0.92, 0), s=(3.3, 0.50, 1.6)), L.AHSAP)
    bardak(S, TRS((-0.72, -0.67, 0), s=1.15), t)
    bardak(S, TRS((0.72, -0.67, 0), s=1.15), t, k)
    return ciz(S, kc(u, e0, e1, g0, fov=fov), t)


def sh_a1(u, t): return bar(u, t, (0.9, 1.3, 7.4), (0.6, 1.1, 6.8), (0, 0.10, 0), 0.0)
def sh_a2(u, t): return bar(u, t, (0.2, 1.1, 6.6), (0.5, 0.9, 5.6), (0.35, 0.05, 0), sm(clamp01(u / 0.6)))


def filtre(u, t, e0, e1, fov=46):
    """huni ve filtre kagidi: turuncu tanecikler suyla birlikte gecer."""
    S = hol(3.4)
    S.add(BOX, TRS((0, -1.02, 0), s=(2.6, 0.30, 1.6)), L.AHSAP)
    S.add(CYL, TRS((-1.05, 0.15, -0.35), s=(0.035, 2.1, 0.035)), L.CEL)
    S.add(CYL, align((-1.05, 0.62, -0.35), (-0.24, 0.62, -0.05), 0.026), L.CEL)
    S.add(("m3_hlk", lambda: m_torus(0.27, 0.022, 64, 10)), TRS((0, 0.62, 0)), L.CEL)
    S.add(("m3_hsu", lambda: m_lathe([(0.0, 0.03), (0.50, 0.55), (0, 0.55)], 64)), TRS((0, 0.42, 0)), Mat(srgb((96, 170, 210)), 0.2, alpha=0.55, cast=False))
    S.add(("m3_kag", lambda: m_lathe([(0.05, 0.0), (0.66, 0.70), (0.645, 0.70), (0.04, 0.02)], 64)), TRS((0, 0.42, 0)), r((236, 232, 220), 0.03, 0.95).but(alpha=0.62, cast=False))
    S.add(("m3_huni", lambda: m_lathe([(0.045, -0.42), (0.06, 0.0), (0.74, 0.76), (0.72, 0.77), (0.045, 0.02), (0.03, -0.42)], 72)), TRS((0, 0.42, 0)), CAMM)
    bardak(S, TRS((0, -0.87, 0), s=0.86), t, 1.0)
    for i in range(22):
        f = (t * 0.42 + i / 22) % 1.0
        c = TUR if i % 3 == 0 else r((80, 170, 220), 0.35)
        if f < 0.45:
            q = f / 0.45
            a = i * 2.4
            p = (0.42 * (1 - q) * math.cos(a), 0.94 - 0.50 * q, 0.42 * (1 - q) * math.sin(a))
        else:
            q = (f - 0.45) / 0.55
            p = (0.0, 0.42 - 0.42 * q - 0.22 * q * q, 0)
        S.add(SPH, TRS(p, s=0.036), c)
    return ciz(S, kc(u, e0, e1, (0, 0.18, 0), fov=fov), t)


def sh_f1(u, t): return filtre(u, t, (0.8, 1.2, 7.2), (0.5, 1.0, 6.6))
def sh_f2(u, t): return filtre(u, t, (-0.9, 1.0, 6.4), (-0.6, 0.9, 5.9))


def sh_atom(u, t):
    """hidrojen ve trityum yan yana."""
    S = hol(3.4)
    for x, n, ad, c in ((-1.0, 0, "HİDROJEN", (60, 84, 116)), (1.0, 2, "TRİTYUM", (206, 104, 24))):
        S.add(CYL, TRS((x, -1.10, 0), s=(0.80, 0.20, 0.80)), r((58, 72, 92)))
        elma_cekirdek(S, (x, 0.42, 0), n, t, 0.21, 0.35 + 0.25 * math.sin(t * 5) if n else 0.1)
        yorunge(S, (x, 0.42, 0), 0.80, t, x)
        gosterici(S, x, -0.62, 0.45, ad, 1.75, 0.25, c)
    return ciz(S, kc(u, (0.6, 1.2, 9.6), (0.3, 1.0, 9.1), (0, 0.05, 0), fov=46), t)


def sh_mol(u, t):
    """trityum oksijenle birlesir."""
    S = hol(3.2)
    S.add(CYL, TRS((0, -1.10, 0), s=(1.3, 0.20, 0.9)), r((58, 72, 92)))
    k = sm(clamp01(u / 0.9))
    T = TRS((0, 0.42, 0), ry(0.35 * math.sin(t * 0.9)), 1.12)
    S.add(SPH, T @ TRS(s=0.55), OKS)
    a = math.radians(-38)
    for s in (-1, 1):
        d = 0.72 + 1.1 * (1 - k)
        S.add(SPH, T @ TRS((d * s * math.cos(a), 0.72 * math.sin(a) + 0.5 * (1 - k), 0), s=0.33 if s < 0 else 0.37), HID if s < 0 else r((255, 150, 46), 0.65))
    return ciz(S, kc(u, (-0.8, 0.9, 7.0), (-0.5, 0.8, 6.4), (0, 0.22, 0), fov=44), t)


def sh_cok(u, t):
    """su molekulleri arasinda birkac trityumlu olan."""
    S = hol(3.6)
    rng = np.random.default_rng(9)
    for i in range(15):
        x, y, z = (i % 5 - 2) * 0.68, (i // 5) * 0.78 - 0.45, rng.uniform(-0.4, 0.3)
        suyu(S, TRS((x, y + 0.05 * math.sin(t * 1.4 + i), z), rz(rng.uniform(-0.7, 0.7)) @ ry(rng.uniform(-0.5, 0.5)), 0.36), 1.0 if i in (3, 7, 11) else 0.0, t)
    return ciz(S, kc(u, (0.9, 0.9, 7.8), (0.5, 0.8, 7.2), (0, 0.22, 0), fov=46), t)


def sh_bor(u, t):
    """bor cekirdegi notron yutar."""
    S = Sahne()
    atom_ortami(S)
    C = atom.get("C12")
    BOR = np.setdiff1d(np.arange(12), [np.where(C.isp)[0][0], np.where(~C.isp.astype(bool))[0][0]])      # B-10: 5 proton, 5 notron
    v = t - Z["yut"]
    pos = np.array((-2.2, 1.6, 2.0))
    if v < 0:
        atom.draw(S, C.P[BOR], C.isp[BOR], (0, 0, 0), 1.7, ry(0.4 * t) @ rx(0.3), glow=0.0)
    p0 = np.array((-19.0, 11.0, 6.0))
    if v < 0:
        p = p0 + (pos - p0) * clamp01((v + 1.1) / 1.1)
        atom.neutron(S, p, 1.5, glow=1.3, trail=[p + (p0 - pos) * 0.03 * j for j in range(1, 9)])
    else:
        g_ = 0.30 + 0.70 * sm(clamp01(v / 1.2))
        for h_ in ((-4.6, -4.2, 0.0), (-1.2, 5.4, -1.0)):     # B-10 + n -> 2 He-4 + H-3
            for d, c in (((-0.75, -0.6, 0.3), 0), ((0.75, 0.6, 0.3), 0), ((0.75, -0.6, -0.4), 1), ((-0.75, 0.6, -0.4), 1)):
                S.add(SPH, TRS(tuple(np.array(h_) * g_ + np.array(d) * 1.35), s=1.45), r((255, 140, 50), 0.6) if c == 0 else atom.NEUTRON)
        q = np.array((4.9, -3.4, 2.0)) * g_
        for d, c in (((-0.9, -0.5, 0), 0), ((0.9, -0.5, 0), 1), ((0, 0.95, 0), 1)):
            S.add(SPH, TRS(tuple(q + np.array(d) * 1.35), s=1.45), r((255, 140, 50), 0.6) if c == 0 else atom.NEUTRON)
        S.particle((0, 0, 0), 9 + 9 * v, (0.45, 0.75, 1.0, 0.35 * math.exp(-v * 1.6)), kind=0, add=True)
    atom.dust(S, t, n=130, R=45, a=0.2)
    return ciz(S, kc(u, (2, 5, 40), (1, 4, 37), (0, 0.6, 0), fov=42), t)


def sh_deri(u, t): return deri(u, t, "beta")


def sh_vuc(u, t):
    """trityum tum vucuda dagilir; yarisi 10 gunde atilir."""
    n = 90 - 45 * sm(clamp01((t - Z["yar"]) / 1.6))

    def ek(S):
        for i, q in enumerate(NOK):
            k = clamp01(n - i)
            if k > 0.02:
                S.add(SPH, TRS((q[0], q[1] + 0.006 * math.sin(t * 2 + i), q[2]), s=0.0115 * k), TUR)
    return govde(u, t, (0.7, 2.05, 4.6), (0.4, 1.98, 4.3), (0, 1.16, 0), ek, 36)


def sh_sey(u, t):
    """az miktar trityumlu su buyuk tankta seyrelir."""
    S = hol(3.6)
    S.add(("m3_tsu", lambda: m_lathe([(0, 0.05), (1.22, 0.05), (1.22, 1.45), (0, 1.45)], 96)), TRS((0, -1.18, 0)), Mat(srgb((40, 120, 180)), 0.2, alpha=0.50, cast=False))
    S.add(("m3_tnk", lambda: m_lathe([(0, 0), (1.30, 0), (1.30, 1.75), (1.25, 1.75), (1.25, 0.05), (0, 0.05)], 96)), TRS((0, -1.18, 0)), CAMM)
    S.add(CYL, align((-2.1, 1.35, 0), (-0.45, 1.35, 0), 0.10), L.CEL)
    S.add(CYL, align((-0.45, 1.35, 0), (-0.45, 1.02, 0), 0.10), L.CEL)
    rng = np.random.default_rng(5)
    for i in range(26):
        f = clamp01((u + 0.6 - i * 0.05) / 1.2)
        if f <= 0:
            continue
        son = np.array((rng.uniform(-0.8, 0.8), rng.uniform(-0.95, 0.15), rng.uniform(-0.6, 0.7)))
        p = np.array((-0.45, 1.0, 0)) * (1 - f) + son * f
        S.add(SPH, TRS(tuple(p), s=0.036), TUR)
    return ciz(S, kc(u, (0.9, 1.6, 8.2), (0.6, 1.4, 7.7), (0, 0.02, 0), fov=46), t)


def sh_sahil(u, t):
    """doga: deniz kiyisi."""
    S = Sahne()
    sk.ortam(S)
    S.sun_dir, S.sun_col = norm((0.55, 0.62, 0.42)), (2.3, 2.15, 1.9)
    S.sky_zen, S.sky_hor = (0.10, 0.22, 0.50), (0.42, 0.52, 0.64)
    S.amb, S.exposure, S.ssao = 0.85, 0.82, 0.0
    S.bloom, S.bloom_th, S.sun_disk = 0.22, 2.5, 0.0
    S.fog, S.fog_col = (0.0003, 0.01, 0.0, 0.5), (0.42, 0.52, 0.64)
    S.shadow_box = ((0, 0, 0), 9.0)
    doz.kumsal(S, t, kisi=False)
    return ciz(S, kc(u, (4.2, 1.7, 7.6), (3.4, 1.6, 6.6), (-0.4, 1.0, -2.0), fov=54, far=12000), t)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_f1), (Z["cun"] - 0.1, sh_a2), (Z["hid"] - 0.6, sh_atom), (Z["oks"] - 0.1, sh_mol), (Z["suy"] - 0.1, sh_cok), (Z["buy"] - 0.2, sh_f2), (Z["dog"] - 0.5, sh_sahil), (Z["uz"] - 0.1, dd.sh_k1),
         (Z["sant"] - 0.1, so.sh_s1), (Z["bor"] - 0.1, sh_bor), (Z["yay"] - 0.1, sh_deri), (Z["vuc"] - 0.1, sh_vuc), (Z["san"] - 0.1, sh_sey), (Z["olc"] - 0.1, so.sh_lab), (END0 - 0.1, sk.sh_son3)]


def yazilar(img, t):
    kutu(img, t, -1.0, Z["cun"] - 0.1, [("İKİSİ DE SU", WHITE, 86, None), ("BİRİ FİLTREYLE TEMİZLENMEZ", AMBER, 58, Z["ama"])])
    kutu(img, t, Z["cun"], Z["oks"] - 0.1, [("TRİTYUM", AMBER, 96, None), ("RADYOAKTİF HİDROJEN", WHITE, 72, Z["hid"])])
    kutu(img, t, Z["oks"], Z["dog"] - 0.6, [("SUYUN KENDİSİ OLUYOR", CYAN, 68, None), ("SÜZÜLEREK AYRILMAZ", AMBER, 72, Z["buy"])])
    kutu(img, t, Z["dog"], Z["sant"] - 0.1, [("DOĞADA DA OLUŞUR", WHITE, 80, None), ("UZAY IŞINLARIYLA", CYAN, 78, Z["uz"])])
    kutu(img, t, Z["sant"], Z["yay"] - 0.1, [("SANTRALDE ÇOĞU", WHITE, 80, None), ("BOR + NÖTRON", AMBER, 90, Z["bor"])])
    kutu(img, t, Z["yay"], Z["vuc"] - 0.1, [("IŞINI ÇOK ZAYIF", WHITE, 84, None), ("DERİYİ GEÇEMEZ", YES, 84, Z["der"])])
    kutu(img, t, Z["vuc"], Z["san"] - 0.1, [("VÜCUTTAN YARISI", WHITE, 80, None), ("YAKLAŞIK 10 GÜNDE ÇIKAR", AMBER, 62, Z["yar"])])
    kutu(img, t, Z["san"], END0, [("SEYRELTİLİYOR", CYAN, 86, None), ("VE ÖLÇÜLÜYOR", WHITE, 84, Z["olc"])])


K.kur("render_trityum_su_3d", SHOTS, yazilar)


frame = K.frame
if __name__ == "__main__":
    K.calistir()
