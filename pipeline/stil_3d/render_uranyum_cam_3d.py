#!/usr/bin/env python3
"""Gercekci 3D Short: Uranyumlu bardak neden yesil parlar (uranyumlu-bardak-neden-yesil-parlar.mp4), 1080x1920, KALITE=2, 60 fps.
Kaynak (2026-12-20 acildi ve okundu): EPA RadTown, "Radioactivity in Antiques" https://www.epa.gov/radtown/radioactivity-antiques
Kullanim: WORK=.. KALITE=2 FPS=60 python render_uranyum_cam_3d.py still 0 3 ... | render | olc | bilgi
"""
from short_kit import *
import bardak as B
import doz

NAME = "uranyumlu-bardak-neden-yesil-parlar"
K = Kisa(NAME,
         vurgu=["uranyum", "radyasyon", "sıradan", ("morötesi", "yeşile"), ("görmediği", "yeşil"), "biter.", ("yüzlerce", "az"), "renkti.", "zararlı", "düşük.", "Sağlam",
                "su", "parçacıkları", "rakamları", ("radyum", "kendiliğinden"), ("ödünç", "kendi"), "kanalda", "takip"],
         kaynak=[("ABD Çevre Koruma Ajansı (EPA):", WHITE, F_SB), ("RadTown, Radioactivity in Antiques", MUTED, F_M)])
zt = K.zt
END0 = K.son
Z = dict(ama=zt("Ama"), gun=zt("Gündüz"), sira=zt("sıradan"), kar=zt("Karanlıkta"), ura=zt("Uranyum", 2), yes=zt("yeşil", 2), lam=zt("Lambayı"), amer=zt("Amerikan"), usta=zt("cam", 2),
         yuz=zt("yüzlerce"), cama=zt("cama"), amac=zt("Amaç"), peki=zt("Peki"), yay=zt("Yaydığı"), sag=zt("Sağlam"), gen=zt("genellikle"), yine=zt("Yine"), cam=zt("Cam", 3),
         eski=zt("Eski"), onl=zt("Onlarda"), kk=zt("kendiliğinden"), yani=zt("Yani"), saat=zt("saat"))
LAM = TRS((-0.95, 2.95, 0.55), rz(0.50) @ ry(-0.15))


def ms(u, t, e0, e1, g0, g1=None, uv=0.0, gun=1.0, lam=True, kur=None, fov=44, dur=3.0, kadeh=True):
    S = Sahne()
    B.ortam(S, gun)
    B.oda(S)
    if kadeh:
        B.kadeh(S, TRS((0.25, 0, 0)), uv)
    if lam:
        B.lamba(S, LAM, uv)
    if uv > 0.01:
        S.light((0.25, 1.4, 0.9), 3.2, (0.16, 1.0, 0.2), 0.9 * uv)
    if kur:
        kur(S)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur), t)


def arka(S, uv=0.0):
    B.vazo(S, TRS((-1.75, 0, -1.6)), uv)
    B.kase(S, TRS((1.75, 0, -1.2)), uv)


def sh_a1(u, t): return ms(u, t, (0.5, 2.5, 7.6), (0.3, 2.2, 6.6), (0.05, 1.35, 0), uv=1.0, gun=0.10, kur=lambda S: arka(S, 0.55))
def sh_a2(u, t): return ms(u, t, (-1.9, 1.9, 3.7), (-1.2, 2.1, 3.5), (0.2, 1.35, 0), uv=1.0, gun=0.10, kur=lambda S: arka(S, 0.55))


def sh_d1(u, t):
    return ms(u, t, (1.9, 2.5, 7.0), (1.0, 2.3, 6.6), (0.1, 1.2, 0), lam=False, kur=arka)


def sh_d2(u, t): return ms(u, t, (-1.2, 2.0, 4.2), (-0.5, 1.9, 4.0), (0.2, 1.25, 0), lam=False, kur=arka)


def sh_k(u, t):
    g = 1 - sm(u / 1.3)
    k = sm((u - 1.2) / 1.0)
    return ms(u, t, (0.9, 2.5, 7.4), (0.2, 2.2, 6.2), (0.05, 1.35, 0), uv=k, gun=0.10 + 0.9 * g, dur=4.0, kur=lambda S: arka(S, 0.55 * k))


def at(u, t, fz):
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.012, 0.016, 0.022)
    S.bloom, S.bloom_th = 0.45, 1.1
    S.parca_maskesiz = True
    MOR = Mat((0.4, 0.2, 0.9), 0.4, emi=(0.62, 0.24, 1.5), cast=False)
    YES = Mat((0.2, 0.9, 0.2), 0.4, emi=(0.12, 1.05, 0.18), cast=False)
    if fz == 0:
        par = 0.15 + 0.85 * sm((u - 0.9) / 0.5)
        for i in range(3):
            d = -11 + 8.5 * u - 5.5 * i
            if -16 < d < -1.2:
                yon = -0.25
                B.paket(S, "mor", (d * math.cos(yon), d * math.sin(yon), 2.2), yon, 1.15, MOR)
        e = kc(u, (2.5, 2, 17), (1.0, 1.2, 14.5), (-0.8, 0.3, 0), fov=50)
    else:
        par = 0.75 + 0.25 * math.sin(t * 9)
        for i, yon in enumerate((0.45, -0.55, 2.5, 3.75)):
            d = (u * 6.5 + 1.0 + 3.1 * i) % 13.0
            if d > 2.6:
                B.paket(S, "yes", (d * math.cos(yon), d * math.sin(yon), 2.2), yon, 1.75, YES)
        e = kc(u, (1.0, 1.0, 14.5), (-1.0, 0.6, 16.5), (0, 0.2, 0), fov=50)
    B.kafes(S, t, par)
    return ciz(S, e, t)


def sh_m1(u, t): return at(u, t, 0)
def sh_m2(u, t): return at(u, t, 1)


def sh_l(u, t):
    k = 1 - sm((t - Z["lam"] - 0.35) / 0.55)
    return ms(u, t, (0.9, 2.3, 6.2), (0.5, 2.2, 5.8), (0.0, 1.4, 0), uv=k, gun=0.10 + 0.30 * (1 - k), kur=lambda S: arka(S, 0.55 * k))


def wk(u, t, e0, e1, g0, g1, fov, s0, s1, dur=3.0):
    S = Sahne()
    s = s0 + (s1 - s0) * (0.5 - 0.5 * math.cos(min(u / dur, 1) * math.pi))
    B.atolye(S, t)
    B.usta(S, 1.95, -1.15, 0.35, t, s)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov, dur=dur, near=0.05), t)


def sh_w1(u, t): return wk(u, t, (3.0, 1.9, 6.0), (2.7, 1.7, 5.3), (1.35, 1.22, 0), (1.55, 1.2, 0), 48, 0.1, 0.6)
def sh_w2(u, t): return wk(u, t, (3.7, 1.35, 1.9), (3.5, 1.30, 1.6), (2.2, 1.18, 0.05), (2.3, 1.15, 0.1), 46, 0.5, 1.0)


def sh_w3(u, t):                                          # pota: cama az miktarda uranyum katilir
    S = Sahne()
    B.atolye(S, t)
    S.shadow_box = ((4.0, 0.8, 1.5), 1.2)
    T = TRS((3.0, 0.455, 0.2))
    S.add(("ub_pota", lambda: m_lathe([(0, 0), (0.13, 0), (0.18, 0.10), (0.20, 0.27), (0.175, 0.27), (0.155, 0.10), (0.1, 0.03), (0, 0.03)], 64)), T, Mat(srgb((120, 104, 90)), 0.95, pat="seramik", scale=4))
    S.add(CYL, T @ TRS((0, 0.215, 0), s=(0.172, 0.01, 0.172)), Mat((0.9, 0.4, 0.1), 0.6, emi=(0.80 + 0.05 * math.sin(t * 5), 0.24, 0.03), cast=False))
    S.light((3.0, 0.95, 0.35), 1.3, (1.0, 0.5, 0.18), 1.2)
    a = 0.55 + 0.45 * sm((u - 0.1) / 0.7)
    R = TRS((3.02, 0.94, 0.22), rz(a))                       # kasik
    S.add(("ub_kas", lambda: m_lathe([(0, 0), (0.035, 0.006), (0.055, 0.028), (0.051, 0.028), (0.032, 0.011), (0, 0.006)], 40)), R, B.PIRINC)
    S.add(CYL, R @ TRS((0.20, 0.027, 0), rz(math.pi / 2), (0.006, 0.30, 0.006)), B.PIRINC)
    S.add(SPH, R @ TRS((0, 0.018, 0), s=(0.042, 0.014 * (1.2 - 0.6 * sm(u / 2)), 0.042)), Mat(srgb((206, 178, 44)), 0.98))
    rng = np.random.default_rng(4)
    for i in range(70):
        f = (u * 1.5 + i / 70.0 + rng.uniform(0, 0.01)) % 1.0
        x, z = rng.normal(0, 0.010), rng.normal(0, 0.010)
        if u > 0.35:
            S.add(SPH_LO, TRS((2.965 + x * (1 + f), 0.94 - 0.25 * f * f - 0.02 * f, 0.22 + z * (1 + f)), s=rng.uniform(0.003, 0.006)), Mat(srgb((210, 182, 46)), 0.95))
    return ciz(S, kc(u, (3.35, 1.30, 1.75), (3.25, 1.22, 1.45), (2.99, 0.79, 0.2), (2.98, 0.77, 0.2), fov=40, near=0.02), t)


def sh_r(u, t):                                           # renk: sira sira parcalar
    def kur(S):
        for i, f in enumerate((B.surahi, B.kadeh, B.kase, B.vazo)):
            f(S, TRS((-1.75 + 1.3 * i + (0.1 if i > 1 else 0), 0, 0.35 * (i % 2) - 0.2)), 0.0)
    return ms(u, t, (-1.8, 2.5, 6.8), (1.0, 2.2, 6.4), (0.1, 1.15, 0), lam=False, kadeh=False, kur=kur)


def sh_p(u, t): return ms(u, t, (0.9, 1.2, 3.9), (0.2, 1.5, 3.3), (0.25, 1.5, 0), lam=False, kur=arka)


def sh_y(u, t):                                           # olcer: ibre en altta
    return ms(u, t, (1.3, 2.5, 7.0), (0.8, 2.3, 6.4), (0.0, 0.98, 0.3), lam=False,
              kur=lambda S: (arka(S), doz.dedektor(S, TRS((-0.42, 0, 1.35), ry(0.25), 3.9) @ TRS((0.0, 0, 0)), 0.07 + 0.025 * math.sin(t * 6) * math.sin(t * 2.7))))


def dl(u, t, e0, e1, g0, g1, uv=0.0, fov=48):
    S = Sahne()
    B.ortam(S, 1.0, ((0, 4, 0), 8.5))
    S.sun_dir = norm((-0.35, 0.45, 0.9))
    S.light((0, 6, 6), 13.0, (1.0, 0.88, 0.70), 0.8)
    B.dolap(S, uv)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_s1(u, t): return dl(u, t, (-2.4, 5.0, 12.5), (-1.2, 4.6, 11.0), (-0.2, 4.4, 0), (0, 4.2, 0))
def sh_s2(u, t): return dl(u, t, (2.8, 4.7, 5.4), (1.4, 4.6, 5.2), (0.9, 4.1, 0), (-0.1, 4.1, 0), fov=44)


def sh_i(u, t):                                           # surahiden su dokulmez: bardak dolu, onu bir bant keser
    def kur(S):
        arka(S)
        S.add(("ub_su", lambda: m_lathe([(0, 1.02), (0.30, 1.04), (0.53, 1.27), (0.60, 1.62), (0.615, 1.85), (0, 1.85)], 72)), TRS((0.25, 0, 0)), Mat(srgb((120, 170, 190)), 0.2, alpha=0.45, cast=False))
        k = sm((u - 0.45) / 0.35)
        if k > 0.01:
            T = TRS((0.25, 1.25, 1.25), None, 0.6 + 0.4 * k)
            KZ = Mat(srgb((206, 44, 40)), 0.8, emi=(0.16, 0.02, 0.02), alpha=k, cast=False)
            S.add(("ub_yas", lambda: m_torus(1.15, 0.10, 96, 14)), T @ TRS(R=rx(math.pi / 2)), KZ)
            S.add(BOX, T @ TRS(R=rz(-math.pi / 4), s=(2.25, 0.17, 0.10)), KZ)
    return ms(u, t, (0.8, 2.0, 6.6), (0.4, 1.9, 6.1), (0.15, 1.3, 0), lam=False, kur=kur)


def sh_c1(u, t):                                          # kirik cam ve tozu
    return ms(u, t, (1.2, 2.3, 4.6), (0.4, 1.8, 3.6), (0, 0.15, 0.2), (0, 0.10, 0.3), lam=False, kadeh=False, kur=lambda S: (B.kiriklar(S), arka(S)))


def sh_c2(u, t):
    def kur(S):
        B.kiriklar(S)
        rng = np.random.default_rng(3)
        for i in range(60):                               # havalanan tozcuklar
            f = (u * 0.35 + rng.uniform()) % 1
            p = (rng.uniform(-1.3, 1.3) + 0.2 * math.sin(t + i), 0.05 + 0.9 * f, rng.uniform(-0.3, 1.2))
            S.add(SPH_LO, TRS(p, s=rng.uniform(0.003, 0.007)), Mat(srgb((190, 206, 96)), 0.6, emi=(0.10, 0.13, 0.02)))
    return ms(u, t, (-1.3, 0.9, 2.9), (-0.7, 0.8, 2.6), (0, 0.22, 0.3), lam=False, kadeh=False, kur=kur)


def cs(u, t, e0, e1, g0, g1=None, gun=1.0, k=1.0, kur=None, fov=44):
    S = Sahne()
    B.ortam(S, gun)
    B.oda(S)
    B.saat(S, TRS((0, 1.36, 0), ry(0.12)), k, 10, 9 + 0.3, (t * 1.0) % 60)
    if k * (1 - gun) > 0.1:
        S.light((0.1, 1.5, 1.3), 2.6, (0.3, 1.0, 0.4), 0.5 * k * (1 - gun))
    if kur:
        kur(S)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def yan(S):
    for i, (w, c) in enumerate(((1.9, (110, 60, 50)), (1.7, (60, 84, 92)), (1.8, (120, 100, 60)))):    # kitaplar
        S.add(BOX, TRS((2.1, 0.17 + 0.32 * i, -1.2), ry(0.1 * i - 0.1), (w, 0.30, 1.3)), Mat(srgb(c), 0.9, pat="kagit", scale=2))
    B.vazo(S, TRS((-2.0, 0, -1.5)), 0.0)


def sh_e1(u, t): return cs(u, t, (1.5, 2.2, 7.0), (0.8, 1.9, 6.2), (0, 1.35, 0), gun=1.0, k=0.35, kur=yan)
def sh_e2(u, t): return cs(u, t, (0.6, 2.0, 6.4), (0.3, 1.8, 5.6), (0, 1.25, 0), gun=1 - 0.92 * sm((u - 0.2) / 1.4), k=0.35 + 0.65 * sm((u - 0.4) / 1.2), kur=yan)
def sh_e3(u, t): return cs(u, t, (-1.2, 2.0, 4.2), (-0.5, 1.9, 3.9), (0, 1.40, 0), (0, 1.40, 0), gun=0.08, k=1.0, kur=yan)


def iki(u, t, e0, e1, g0, g1, uv, gun, fov=44):
    S = Sahne()
    B.ortam(S, gun)
    B.oda(S)
    B.kadeh(S, TRS((-0.95, 0, 0.1)), uv)
    B.lamba(S, TRS((-1.0, 2.95, 0.4), rz(0.12)), uv)
    if uv > 0.01:
        S.light((-0.95, 1.4, 1.0), 2.8, (0.16, 1.0, 0.2), 0.9 * uv)
    B.saat(S, TRS((1.0, 1.03, 0), ry(-0.15), 0.76), 1.0, 10, 9.4, (t * 1.0) % 60)
    S.light((1.0, 1.2, 1.2), 2.0, (0.3, 1.0, 0.4), 0.4)
    return ciz(S, kc(u, e0, e1, g0, g1, fov=fov), t)


def sh_y1(u, t): return iki(u, t, (-0.9, 2.3, 9.0), (-0.4, 2.2, 8.4), (0.0, 1.30, 0), (0.05, 1.30, 0), 1.0, 0.12)
def sh_y2(u, t): return iki(u, t, (1.0, 2.1, 7.6), (0.7, 2.0, 8.2), (0.35, 1.30, 0), (0.1, 1.30, 0), 1 - sm((u - 0.2) / 0.6), 0.12)
def sh_son(u, t): return iki(u, t, (0.4, 2.4, 9.0), (-0.4, 2.3, 8.6), (0.05, 1.30, 0), (0.05, 1.30, 0), sm((u + 0.1) / 0.8), 0.14)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.1, sh_a2), (Z["gun"] - 0.1, sh_d1), (Z["sira"] - 0.1, sh_d2), (Z["kar"] - 0.1, sh_k), (Z["ura"] - 0.1, sh_m1), (Z["yes"] - 0.3, sh_m2), (Z["lam"] - 0.1, sh_l),
         (Z["amer"] - 0.1, sh_w1), (Z["yuz"] - 0.1, sh_w2), (Z["cama"] - 0.1, sh_w3), (Z["amac"] - 0.1, sh_r), (Z["peki"] - 0.1, sh_p), (Z["yay"] - 0.1, sh_y), (Z["sag"] - 0.1, sh_s1), (Z["gen"] - 0.1, sh_s2),
         (Z["yine"] - 0.1, sh_i), (Z["cam"] - 0.1, sh_c1), (Z["cam"] + 1.5, sh_c2), (Z["eski"] - 0.1, sh_e1), (Z["onl"] - 0.1, sh_e2), (Z["kk"] - 0.1, sh_e3), (Z["yani"] - 0.1, sh_y1), (Z["saat"] - 0.1, sh_y2), (END0, sh_son)]
YS, MR = (126, 232, 110), (196, 160, 255)


def yazilar(img, t):
    kutu(img, t, -1.0, Z["gun"] - 0.1, [("CAMINDA URANYUM VAR", WHITE, 72, None), ("AMA PARLATAN", YS, 92, None), ("RADYASYON DEĞİL", YS, 92, None)])
    kutu(img, t, Z["gun"], Z["kar"] - 0.1, [("GÜNDÜZ:", WHITE, 84, None), ("SIRADAN BİR CAM", AMBER, 88, Z["sira"] - 0.2)])
    kutu(img, t, Z["kar"], Z["ura"] - 0.1, [("KARANLIK + MORÖTESİ IŞIK", MR, 62, None), ("PARLAK YEŞİL", YS, 100, Z["kar"] + 1.6)])
    kutu(img, t, Z["ura"], Z["lam"] - 0.1, [("MORÖTESİ GİRER", MR, 88, None), ("YEŞİL ÇIKAR", YS, 98, Z["yes"] - 0.2)])
    kutu(img, t, Z["lam"], Z["amer"] - 0.1, [("LAMBA KAPALI", WHITE, 88, None), ("PARLAMA DA BİTER", AMBER, 82, Z["lam"] + 0.7)])
    kutu(img, t, Z["amer"], Z["amac"] - 0.1, [("EPA'YA GÖRE", CYAN, 62, None), ("YÜZLERCE YIL BOYUNCA", WHITE, 72, Z["yuz"] - 0.2), ("CAMA URANYUM KATILDI", AMBER, 72, Z["cama"])])
    kutu(img, t, Z["amac"], Z["peki"] - 0.1, [("AMAÇ:", WHITE, 84, None), ("YALNIZCA RENK", YS, 98, None)])
    kutu(img, t, Z["peki"], Z["yine"] - 0.1, [("ZARARLI MI?", WHITE, 94, None), ("RADYASYONU ÇOK DÜŞÜK", CYAN, 70, Z["yay"] + 0.3)])
    kutu(img, t, Z["yine"], Z["eski"] - 0.1, [("AMA SU İÇME", (255, 120, 104), 98, None), ("KIRINTISI YUTULABİLİR", WHITE, 72, Z["cam"] + 0.2)])
    kutu(img, t, Z["eski"], Z["yani"] - 0.1, [("ESKİ SAATLERDE", WHITE, 84, None), ("RADYUM VARDI", AMBER, 98, Z["onl"])])
    kutu(img, t, Z["yani"], END0, [("BARDAK: ÖDÜNÇ IŞIK", YS, 80, None), ("SAAT: KENDİ IŞIĞI", AMBER, 84, Z["saat"])])


K.kur("render_uranyum_cam_3d", SHOTS, yazilar)
frame = K.frame
if __name__ == "__main__":
    K.calistir()
