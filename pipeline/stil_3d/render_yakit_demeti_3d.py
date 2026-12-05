#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktorun kalbinde kac yakit demeti var? (reaktorun-kalbinde-kac-yakit-demeti-var.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-02 gunluk Shorts gorevi (Bolum 5: Reaktorun ici).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktorun-kalbinde-kac-yakit-demeti-var.words.json (kapanis V2 kaydindan eklendi; +-0,1 sn).
Kaynaklar:
- ABD NRC, Reactor Concepts Manual, bolum 1: "The pellets are stacked into 12-foot long, slender metal tubes, generally
  made of a zirconium alloy. ... When a tube is filled with the uranium pellets, it is pressurized with helium gas, and
  plugs are installed and welded to seal the tube. The filled rod is called a "fuel rod." The fuel rods are bundled
  together into "fuel assemblies"" ; "These rods are arranged in a square matrix ranging from 17 x 17 for pressurized
  water reactors" ; "The spacer grids separate the individual rods ... allows the coolant to flow freely up through the
  assemblies and around the fuel rods."
- Ayni el kitabi, bolum 4: "Each of these plants has 193 fuel assemblies arranged inside a reactor vessel that has an
  internal diameter of 173 inches" (dort donguluk santraller; 173 in = 4,39 m; 12 ft = 3,66 m).
Gorsel: fabrikada kesitli kilif icine dizilen seramik peletler, insan figuruyle 3,66 m'lik cubuk, uc tapasi kaynagi,
17x17 duzenin satir satir dolmasi, izgarali demet (yakit.assembly), su alti demet (render_kontrol_cubugu_3d), 193 demetin
tek tek yerine oturdugu cekirdek, kesitli reaktor kabi (render_bariyer_3d.kab_sahne), cekirdek ustu yakit ormani.
Kullanim: WORK=/tmp/yd KALITE=2 FPS=60 python3 render_yakit_demeti_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_bariyer_3d as bk
import santral
from altyazi_kelime import Altyazi

NAME = "reaktorun-kalbinde-kac-yakit-demeti-var"
TOTAL = float(os.environ.get("TOTAL_SN", "49.4"))
NFRAMES = int(round(TOTAL * FPS))
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS))["words"]


def zt(txt, n=1):
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(once=zt("Önce"), seramik=zt("Seramik"), borunun=zt("borunun"), bu=zt("Bu"), fit=zt("fit"),
         ici=zt("İçi"), helyum=zt("helyum"), uclari=zt("uçları"), artik=zt("Artık"), cubuklar=zt("Çubuklar"),
         aradaki=zt("Aradaki"), sogutma=zt("Soğutma"), iste=zt("İşte"), peki=zt("Peki"), amerikan=zt("Amerikan"),
         dort=zt("dört"), yuz=zt("yüz"), hepsi=zt("Hepsi"), dort2=zt("dört", 2), yani2=zt("Yani", 2), yuz2=zt("yüz", 2),
         devami=zt("Devamı") - 0.04, takip=zt("Takip") + 0.08)
END0 = Z["devami"] - 0.15

VURGU = ["demeti", "çubuğa", "peletleri", "3,5 metreden", "helyum", "çubuğu", "17'ye 17'lik", "ızgaralar", "suyu",
         "demeti", "kaç", "193 demet", "4 metreyi", "ormanıdır", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na", ("on", "iki", "fit,"): "12 fit",
                               ("üç", "buçuk", "metreden"): "3,5 metreden", ("on", "yediye", "on", "yedilik"): "17'ye 17'lik",
                               ("yüz", "doksan", "üç", "demet."): "193 demet", ("yüz", "doksan", "üç", "demetten"): "193 demetten",
                               ("dört", "metreyi"): "4 metreyi"}, son=END0)

# ----------------------------------------------------------------- fabrika ortami (mat zemin, yumusak isik)
TEZGAH = Mat(srgb((62, 66, 72)), 0.92, 0.0, pat="boya", scale=0.4)


def fabrika(S, isik=1.0):
    ic_mekan(S, warm=False)
    S.bg = (0.02, 0.025, 0.032)
    S.sun_dir = norm((-0.4, 0.8, 0.45))
    S.sun_col = (1.6, 1.6, 1.65)
    S.sky_zen, S.sky_hor, S.gnd = (0.34, 0.36, 0.4), (0.42, 0.44, 0.47), (0.12, 0.12, 0.13)
    S.amb, S.env = 0.5, 0.75
    S.exposure = 0.85
    S.bloom, S.bloom_th = 0.3, 2.2
    S.add(BOX, TRS((0, -0.05, 0), s=(40, 0.1, 40)), ZEMIN_MAT)
    for k in range(3):                                                    # arka duvar ve kolonlar
        S.add(BOX, TRS((-6 + k * 6, 4, -6), s=(0.5, 8, 0.5)), santral.CELIK_KOYU)
    S.add(BOX, TRS((0, 4, -6.4), s=(30, 8, 0.3)), santral.PANEL.but(rough=0.8))
    for k in range(4):
        p = (-6 + k * 4, 6.5, -2)
        S.add(BOX, TRS(p, s=(1.6, 0.08, 0.3)), Mat((0.9, 0.9, 0.9), 0.5, emi=(2.2, 2.2, 2.1)))
        S.light(p, 9.0, (1.0, 1.0, 0.97), 0.8 * isik)


def pelet_dizme(t, u, cam, n0=20, hiz=4.0):
    """kesitli kilif dik durur; peletler ustten birer birer duser ve uste dizilir (u: saat)."""
    S = Sahne()
    fabrika(S)
    S.shadow_box = ((0, 0.9, 0), 0.4)
    T = TRS((0, 0.9, 0))
    S.add(BOX, TRS((0, 0.88, 0), s=(0.5, 0.04, 0.3)), TEZGAH)
    S.add(BOX, TRS((0, 0.44, 0), s=(0.46, 0.86, 0.26)), santral.CELIK_KOYU)
    n = n0 + int(u * hiz)
    yakit.fuel_rod_cut(S, T, n_pel=min(n, 40), cut=0.55, show_spring=False)
    f = (u * hiz) % 1.0                                                   # dusen pelet
    ytop = 0.9 + 0.002 + min(n, 40) * yakit.PEL_H
    yy = ytop + yakit.PEL_H * 0.5 + (1 - f * f) * 0.06
    yakit.pellet(S, (0, yy, 0))
    for k in range(10):                                                   # tepside bekleyen peletler
        for j in range(3):
            yakit.pellet(S, (0.05 + k * 0.0088, 0.9 + yakit.PEL_H * 0.5 + 0.02, -0.04 + j * 0.0088), R=rz(math.pi / 2))
    S.add(BOX, TRS((0.09, 0.91, -0.03), s=(0.11, 0.01, 0.04)), santral.CELIK)
    return ciz(S, cam, t)


def cubuk_boy(t, cam, kaynak=0.0, tapa=1.0):
    """yatay yakit cubugu (3,66 m) sehpalarda, yaninda 1,75 m insan; kaynak > 0: sag uctaki tapada kaynak kivilcimi."""
    S = Sahne()
    fabrika(S)
    S.shadow_box = ((0, 1, 0), 3.5)
    L = yakit.ROD_L
    y = 1.0
    S.add(("cubuk_hi", lambda: m_cyl(48)), TRS((0, y, 0), rz(math.pi / 2), (yakit.ROD_R * 1.0, L, yakit.ROD_R * 1.0)),
          yakit.ZIRK)
    for x in (-1.5, -0.5, 0.5, 1.5):                                     # V destekli sehpalar
        S.add(BOX, TRS((x, y / 2, 0), s=(0.05, y, 0.05)), santral.CELIK_KOYU)
        S.add(BOX, TRS((x, y - 0.012, 0), s=(0.08, 0.02, 0.12)), santral.CELIK)
        S.add(BOX, TRS((x, 0.02, 0), s=(0.3, 0.04, 0.3)), santral.CELIK_KOYU)
    if tapa > 0:
        S.add(CYL, TRS((L / 2 + 0.006, y, 0), rz(math.pi / 2), (yakit.ROD_R * 0.98, 0.012, yakit.ROD_R * 0.98)), yakit.PASLANMAZ)
    santral.human(S, TRS((0.4, 0, -0.75), ry(0.25)), col=srgb((230, 232, 236)), helmet=(0.95, 0.95, 0.9))
    if kaynak > 0:                                                        # kucuk isik kaynagi: kaynak noktasi
        p = np.array((L / 2 + 0.002, y, 0.0))
        S.particle(tuple(p), 0.02 * kaynak, (1.0, 0.85, 0.55, 0.9 * kaynak), add=True)
        rng = np.random.default_rng(int(t * 30) % 1000)
        for k in range(16):
            ph = rng.uniform()
            d = norm(rng.normal(0, 1, 3) + np.array([0, 0.8, 0]))
            q = p + np.array(d) * ph * 0.08
            S.particle(tuple(q), 0.0025, (1.0, 0.7, 0.3, 0.8 * kaynak * (1 - ph)), add=True)
        S.light(tuple(p + (0, 0.05, 0.05)), 0.6, (1.0, 0.75, 0.45), 1.2 * kaynak)
        # kaynak torcu
        S.add(CYL, TRS(tuple(p + (0.05, 0.04, 0.02)), rz(0.9), (0.006, 0.09, 0.006)), santral.CELIK)
    return ciz(S, cam, t)


def izgara_dolma(t, cam, k):
    """17x17 duzen ustten: cubuk uclari satir satir belirir (k 0..1); kilavuz tup yuvalari farkli renkte."""
    S = Sahne()
    fabrika(S)
    S.shadow_box = ((0, 0.5, 0), 0.4)
    off = -8 * yakit.PITCH
    n = k * 17 * 17
    S.add(BOX, TRS((0, 0.035, 0), s=(yakit.ASSY, 0.07, yakit.ASSY)), yakit.PASLANMAZ.but(pat="kafes", scale=1 / yakit.ASSY))
    for i in range(17):
        for j in range(17):
            idx = i * 17 + j
            a = clamp01(n - idx)
            if a <= 0:
                continue
            x, z = off + j * yakit.PITCH, off + i * yakit.PITCH
            h = 0.12 * a
            if (i, j) in yakit.GT:
                S.add(CYL, TRS((x, 0.07 + h / 2, z), s=(0.0061, h, 0.0061)), yakit.PASLANMAZ)
            else:
                S.add(CYL, TRS((x, 0.07 + h / 2, z), s=(yakit.ROD_R, h, yakit.ROD_R)), yakit.ZIRK)
    gm = Mat(srgb((185, 186, 190)), 0.35, 1.0)
    if k > 0.98:
        for kk in range(18):
            c = off - yakit.PITCH / 2 + kk * yakit.PITCH
            S.add(BOX, TRS((c, 0.15, 0), s=(0.0005, 0.03, yakit.ASSY)), gm)
            S.add(BOX, TRS((0, 0.15, c), s=(yakit.ASSY, 0.03, 0.0005)), gm)
    return ciz(S, cam, t)


def demet_fabrika(t, cam):
    """tam demet dik duruyor (fabrika), yaninda insan figuru: olcek."""
    S = Sahne()
    fabrika(S)
    S.shadow_box = ((0, 2, 0), 3.0)
    yakit.assembly(S, TRS((0, 0.0, 0)))
    for x in (-0.25, 0.25):                                               # tutma cercevesi
        S.add(BOX, TRS((x, 2.2, -0.25), s=(0.05, 4.4, 0.05)), santral.CELIK_KOYU)
    S.add(BOX, TRS((0, 4.35, -0.25), s=(0.55, 0.05, 0.05)), santral.CELIK_KOYU)
    santral.human(S, TRS((0.75, 0, 0.35), ry(-0.4)), col=srgb((230, 232, 236)))
    return ciz(S, cam, t)


def demet_cam(u, e0, e1, g0, g1, fov=40, dur=2.6, ap=0.05, near=0.01):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return Cam(tuple(e), tuple(g), fov=fov, near=near, far=200, aperture=ap)


def cekirdek_dolma(t, cam, n):
    """su alti cekirdek: 193 demetin ilk n tanesi yerinde, siradaki yukaridan iner."""
    S = Sahne()
    rk.ortam_su(S, dens=0.35, caus=0.4, cscale=4)
    S.shadow = False
    pos = yakit.core_positions()
    nn = int(n)
    f = n - nn
    for k, (x, z) in enumerate(pos[:min(nn, 193)]):
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    if nn < 193:
        x, z = pos[nn]
        yakit.assembly(S, TRS((x, (1 - sm(f)) * 1.2, z)), lod=1)
    S.add(("kab_ic", lambda: m_lathe([(1, 0), (1, 1)], 96)), TRS((0, -0.5, 0), s=(2.2, 6.0, 2.2)),
          yakit.REAKTOR_CELIK.but(rough=0.6))
    S.add(CYL, TRS((0, -0.03, 0), s=(2.19, 0.06, 2.19)), yakit.PASLANMAZ.but(pat="kafes", scale=4.0, rough=0.6))
    S.light((0.0, 5.5, 0.6), 4.0, (0.6, 0.9, 1.0), 4.0)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: cekirdek ustu, su alti, yukaridan alcalarak
    return kc.cekirdek_sahne(t, kc.ccam(u, (0.4, 7.8, 3.6), (0.3, 7.2, 3.2), (0, 3.8, 0), (0, 3.8, 0), 44, ap=0.03),
                             lambda k: 0.0)


def sh_a2(u, t):        # demet ustleri, alcak aci (orman)
    return kc.cekirdek_sahne(t, kc.ccam(u, (1.6, 4.6, 2.2), (1.3, 4.5, 1.8), (0, 3.9, 0), (-0.2, 3.9, -0.2), 46, ap=0.08),
                             lambda k: 0.0)


def sh_p1(u, t):        # tek cubuk: peletler kilifin icine dizilir (genis)
    return pelet_dizme(t, u, demet_cam(u, (0.16, 1.16, 0.3), (0.13, 1.14, 0.25), (0, 1.0, 0), (0, 1.02, 0), 38,
                                       ap=0.004, near=0.003), n0=6)


def sh_p2(u, t):        # yakin: pelet duser, uste oturur
    return pelet_dizme(t, u + 1.9, demet_cam(u, (0.06, 1.18, 0.11), (0.05, 1.17, 0.095), (0, 1.12, 0), (0, 1.13, 0), 36,
                                             ap=0.003, near=0.002), n0=6)


def sh_r1(u, t):        # 12 fit: cubuk ve insan, genis
    return cubuk_boy(t, demet_cam(u, (0.9, 1.35, 3.0), (0.7, 1.3, 2.7), (0, 1.0, 0), (0, 1.0, 0), 52, ap=0.02))


def sh_r2(u, t):        # cubuk boyunca kayan kamera
    return cubuk_boy(t, demet_cam(u, (-1.7, 1.35, 1.7), (0.2, 1.35, 1.8), (-1.3, 1.0, 0), (0.6, 1.0, 0), 44, ap=0.02))


def sh_w1(u, t):        # helyum + kaynak: uc tapasi yakin
    L2 = yakit.ROD_L / 2
    return cubuk_boy(t, demet_cam(u, (L2 + 0.12, 1.06, 0.16), (L2 + 0.1, 1.05, 0.13), (L2, 1.0, 0), (L2, 1.0, 0), 38,
                                  ap=0.004, near=0.005), kaynak=fade(u, 0.9, 1.2) * (1 - fade(u, 2.6, 2.9)))


def sh_w2(u, t):        # yakit cubugu tamam: uctan boyuna bakis
    L2 = yakit.ROD_L / 2
    return cubuk_boy(t, demet_cam(u, (L2 + 0.4, 1.12, 0.25), (L2 + 0.3, 1.1, 0.35), (-0.5, 1.0, 0), (-0.8, 1.0, 0), 40,
                                  ap=0.01, near=0.01))


T_G = Z["cubuklar"] - 0.1


def sh_g1(u, t):        # 17x17 ustten: satir satir dolar
    k = clamp01((t - T_G) / (Z["aradaki"] - 0.6 - T_G))
    return izgara_dolma(t, demet_cam(u, (0.04, 0.62, 0.22), (0.03, 0.58, 0.2), (0, 0.1, 0), (0, 0.1, 0), 40, ap=0.003), k)


def sh_g2(u, t):        # egik: dolan duzen, izgaralar
    k = clamp01((t - T_G) / (Z["aradaki"] - 0.6 - T_G))
    return izgara_dolma(t, demet_cam(u, (0.36, 0.42, 0.4), (0.32, 0.4, 0.36), (0, 0.1, 0), (0, 0.11, 0), 38, ap=0.004), k)


def sh_g3(u, t):        # izgaralar: tam demet, yan, yakin
    return demet_fabrika(t, demet_cam(u, (1.0, 2.3, 1.2), (0.9, 2.1, 1.1), (0, 2.1, 0), (0, 1.9, 0), 40, ap=0.01))


def sh_s1(u, t):        # sogutma suyu aralarindan akar: su alti demet
    return kc.cubuk_sahne(t, kc.ccam(u, (0.85, 3.45, 0.42), (0.8, 3.55, 0.4), (0, 3.8, 0), (0, 3.85, 0), 40), 0.0,
                          komsu_ins=0.0, notron=0.4)


def sh_d1(u, t):        # iste bir yakit demeti: insanla olcek
    return demet_fabrika(t, demet_cam(u, (2.6, 2.2, 5.0), (2.3, 2.1, 4.5), (0.2, 2.0, 0), (0.2, 2.0, 0), 44, ap=0.01))


def sh_c1(u, t):        # peki kalpte kac tane: cekirdek ustu, yuksekten
    return kc.cekirdek_sahne(t, kc.ccam(u, (0.2, 8.6, 2.2), (0.15, 8.2, 2.0), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.02),
                             lambda k: 0.0)


T_C = Z["amerikan"] - 0.4
T_C1 = Z["yuz"] + 0.9


def n_dolma(t):
    k = clamp01((t - T_C) / (T_C1 - T_C))
    return 1 + 192 * (k ** 1.4)


def sh_c2(u, t):        # NRC: 193 demet (sayac 2D), kamera cekirdek ustunde kayar
    return kc.cekirdek_sahne(t, kc.ccam(u, (-1.2, 7.0, 2.6), (-0.4, 6.8, 2.9), (0, 3.8, 0), (0.2, 3.8, 0), 44, ap=0.02),
                             lambda k: 0.0)


def sh_c3(u, t):
    return kc.cekirdek_sahne(t, kc.ccam(u, (1.4, 6.0, 2.4), (1.0, 6.4, 2.8), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.03),
                             lambda k: 0.0)


def sh_k1(u, t):        # reaktor kabinin icinde: kesitli kab
    return bk.kab_sahne(t, bk.kcam(u, (1.0, 8.0, 17.8), (0.8, 7.6, 16.8), (0, 4.4, 0), (0, 4.2, 0), 50), cut=1.0, kor=0.15)


def sh_k2(u, t):
    return bk.kab_sahne(t, bk.kcam(u, (-3.5, 5.0, 13.0), (-3.0, 4.6, 12.0), (0, 3.0, 0), (0, 3.0, 0), 50), cut=1.0, kor=0.15)


def sh_o1(u, t):        # yakit ormani: alcak, demet ustleri arasinda
    return kc.cekirdek_sahne(t, kc.ccam(u, (-1.2, 4.35, 1.6), (-0.8, 4.32, 1.2), (0.5, 4.0, -0.6), (0.7, 4.0, -0.8), 48,
                                        ap=0.1), lambda k: 0.0)


def sh_o2(u, t):
    return kc.cekirdek_sahne(t, kc.ccam(u, (0.6, 6.2, 3.4), (0.2, 6.8, 3.8), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.03),
                             lambda k: 0.0)


def sh_son1(u, t):
    return kc.cekirdek_sahne(t, kc.ccam(u, (0.2, 7.2, 3.6), (-0.2, 7.4, 3.8), (0, 3.8, 0), (0, 3.8, 0), 46, ap=0.03, dur=4.0),
                             lambda k: 0.0)


SHOTS = [(-1.0, sh_a1), (2.3, sh_a2), (Z["once"] - 0.1, sh_p1), (Z["borunun"] - 0.1, sh_p2), (Z["bu"] - 0.1, sh_r1),
         (Z["fit"] + 0.3, sh_r2), (Z["ici"] - 0.1, sh_w1), (Z["artik"] - 0.1, sh_w2), (T_G, sh_g1),
         (Z["cubuklar"] + 2.2, sh_g2), (Z["aradaki"] - 0.1, sh_g3), (Z["sogutma"] - 0.1, sh_s1), (Z["iste"] - 0.1, sh_d1),
         (Z["peki"] - 0.1, sh_c1), (T_C, sh_c2), (Z["dort"] + 0.9, sh_c3), (Z["hepsi"] - 0.1, sh_k1),
         (Z["hepsi"] + 2.4, sh_k2), (Z["yani2"] - 0.1, sh_o1), (Z["yuz2"] + 1.3, sh_o2), (END0, sh_son1)]

win2 = kc.win2


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def yazilar(img, t):
    a = 1.0 - fade(t, Z["once"] - 0.3, Z["once"])
    lines(img, [("REAKTÖRÜN KALBİNDE", WHITE), ("KAÇ YAKIT DEMETİ", AMBER), ("VAR?", AMBER)], 400, a * fade(t, -0.2, 0.15), 92)
    lines(img, [("ÖNCE", WHITE), ("TEK BİR ÇUBUK", AMBER)], 420, win(t, Z["once"] + 0.1, Z["seramik"] - 0.05, 0.25), 92)
    cardl(img, ["Seramik peletler"], 540, 470, win2(t, Z["seramik"] + 0.1, Z["bu"] - 0.1, 0.3, 0.3), 60, amber=True)
    cardl(img, ["Zirkonyum alaşımı boru"], 540, 600, win2(t, Z["borunun"], Z["bu"] - 0.1, 0.3, 0.3), 56)
    cardl(img, ["12 fit", "3,5 m'den uzun"], 540, 520, win2(t, Z["fit"] - 0.3, Z["ici"] - 0.1, 0.3, 0.3), 68, amber=True)
    lines(img, [("İÇİ HELYUM", CYAN), ("UÇLARI KAYNAKLI", WHITE)], 420, win(t, Z["helyum"] - 0.2, Z["artik"] - 0.1, 0.25), 86)
    lines(img, [("YAKIT ÇUBUĞU", AMBER)], 450, win(t, Z["artik"] + 0.1, Z["cubuklar"] - 0.2, 0.25), 100)
    ka = win(t, Z["cubuklar"] - 0.1, Z["aradaki"] - 0.1, 0.25)
    koyu_kutu(img, 140, 340, 940, 620, ka)
    lines(img, [("17 × 17", AMBER), ("KARE DÜZEN", WHITE)], 420, ka, 100)
    lines(img, [("IZGARALAR", WHITE), ("SABİT TUTAR", CYAN)], 420, win(t, Z["aradaki"] + 0.1, Z["sogutma"] - 0.1, 0.25), 92)
    lines(img, [("SU ARALARINDAN", WHITE), ("AKAR", CYAN)], 420, win(t, Z["sogutma"] + 0.1, Z["iste"] - 0.1, 0.25), 92)
    lines(img, [("BİR YAKIT", WHITE), ("DEMETİ", AMBER)], 420, win(t, Z["iste"] + 0.1, Z["peki"] - 0.1, 0.25), 100)
    lines(img, [("KALPTE", WHITE), ("KAÇ TANE?", AMBER)], 420, win(t, Z["peki"] + 0.05, Z["amerikan"] - 0.1, 0.25), 100)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["amerikan"], Z["hepsi"] - 0.1, 0.3, 0.3), 50)
    n = int(round(n_dolma(t))) if t < T_C1 + 0.5 else 193
    na = win2(t, Z["amerikan"] + 0.2, Z["hepsi"] - 0.1, 0.3, 0.3)
    koyu_kutu(img, 190, 470, 890, 760, na)
    label(img, "%d" % n, 540, 560, na, 170, AMBER if n >= 193 else WHITE, F_XB)
    label(img, "YAKIT DEMETİ", 540, 700, na, 52, WHITE, F_B)
    cardl(img, ["Reaktör kabı", "iç çapı 4 m'den fazla"], 540, 520, win2(t, Z["dort2"] - 0.2, Z["yani2"] - 0.1, 0.3, 0.3), 58)
    lines(img, [("193 DEMETLİK", AMBER), ("YAKIT ORMANI", WHITE)], 430, win(t, Z["yani2"] + 0.4, END0, 0.25), 96)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual,", "bölüm 1 ve bölüm 4"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i == 0 else MUTED, F_SB if i == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 5 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [53.4, 53.9, 54.6, 55.3, 56.0, 54.5, 54.5, 54.5, 54.5, 58.1, 66.2, 70.8, 75.6, 80.8, 86.4, 92.4, 98.7, 103.8, 100.5, 101.0, 105.9, 116.2, 132.4, 141.4, 139.4, 122.3, 128.7, 131.3, 121.0, 127.4, 127.3, 123.6, 126.2, 126.9, 127.4, 121.4, 113.3, 99.4, 99.4, 99.4, 113.3, 115.6, 113.7, 104.9, 93.8, 82.3, 81.1, 90.7, 103.4, 97.2, 90.6, 84.4, 74.0, 74.0, 74.0, 74.0, 84.4, 84.4, 84.4, 74.0, 71.1, 71.9, 67.8, 68.9, 67.6, 65.6, 60.2, 55.4, 51.3, 45.0, 42.5, 40.3, 42.4, 46.0, 52.5, 55.6, 55.2, 54.6, 50.9, 44.7, 44.4, 47.8, 54.5, 57.7, 65.0, 64.2, 58.9, 55.8, 49.0, 46.1, 43.5, 49.1, 46.3, 43.2, 44.7, 42.1, 38.0, 34.8]   # 2026-12-02 ham olcum (NORM=0 olc, KALITE'siz)


def esitle(img, t):
    if HEDEF is None or not NORM:
        return img
    rk.HEDEF = HEDEF
    return rk.esitle(img, t)


def frame(t, yazi=None):
    yazi = (not NOTXT) if yazi is None else yazi
    img = esitle(shots(t, SHOTS, xf=0.3), t)
    if not yazi:
        return kapanis(img, t)
    yazilar(img, t)
    img = kapanis(img, t)
    tag(img, t)
    AY.ciz(img, t)
    return img


def olc():
    if os.environ.get("OLC_ALT", "1") == "1":
        G.ALT = 1
    ts = [x * 0.5 for x in range(int(TOTAL / 0.5))]
    res, prev = [], None
    for t in ts:
        im = frame(t, yazi=False)
        lum = (0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2])
        oran = float((lum >= 245).mean())
        ort = float(lum.mean())
        sic = abs(ort - prev) / max(prev, 1.0) if prev is not None else 0.0
        prev = ort
        res.append((t, oran, ort, sic))
        print("%5.1f  >=245: %.3f%%  ort %.1f  sicrama %.1f%%" % (t, oran * 100, ort, sic * 100), flush=True)
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/yd"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_yakit_demeti_3d", frame, NFRAMES, NAME)
