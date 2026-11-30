#!/usr/bin/env python3
"""Gercekci 3D Short: Mit mi, gercek mi? Reaktor durunca isi da biter mi? (reaktor-durunca-isi-biter-mi.mp4),
1080x1920, KALITE=2 (60 fps). 2026-11-30 gunluk Shorts gorevi (Bolum 3).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=5.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktor-durunca-isi-biter-mi.words.json (kapanis kelimeleri eklenen kaydin zamanlarina kaydirildi).
Kaynaklar:
- ABD NRC, Reactor Concepts Manual, bolum 2: "A reactor 'scram' (or 'trip') is the rapid (two to four seconds) insertion
  of the control rods into the core to stop the fission chain reaction. Even though all of the fissioning in the core is
  not stopped, the chain reaction is broken down, which causes a significant decrease in reactor power in just a few
  seconds." / "The fission products are usually very highly radioactive." / "Another problem with the fission products
  is the generation of decay heat. When an atom decays, it gives off energy or particles to become more stable. The
  energy or particles then interact with the surroundings to generate heat. This heat will be collected inside the fuel
  pellet area. If this heat (decay heat) is not removed, it could possibly cause damage to the fuel pellets ...
  Therefore, we have systems designed to remove this heat after the plant is shut down (residual heat removal system)."
- ABD NRC, Glossary "Decay heat": "The heat produced by the decay of radioactive fission products after a reactor has
  been shut down."
Gorsel: su alti demet + inen kontrol cubugu kumesi ve cekirdek ustu skram (render_kontrol_cubugu_3d.py), sonen zincir
(render_reaktor_kritik_3d.py), atom olceginde bozunan fisyon urunleri (Rb-93, Cs-140; beta/gama izleri), su icinde
kesitli yakit cubugu (peletler isinir), santral dis plani (KALITE=2'de cevre dolu).
Kullanim: WORK=/tmp/rdi KALITE=2 FPS=60 python3 render_reaktor_durunca_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
from altyazi_kelime import Altyazi

NAME = "reaktor-durunca-isi-biter-mi"
TOTAL = float(os.environ.get("TOTAL_SN", "51.4"))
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


Z = dict(peki=zt("Peki"), mit=zt("Mit"), reaktor=zt("Reaktör"), abd=zt("ABD"), acil=zt("acil"), iki=zt("iki"),
         zincirleme=zt("Zincirleme"), guc=zt("güç"), ama=zt("Ama"), ustelik=zt("Üstelik"), yani=zt("yani"),
         genellikle=zt("genellikle"), atomlar=zt("atomlar"), enerji=zt("enerji"), yakitin=zt("yakıtın"), buna=zt("Buna"),
         bozunma=zt("bozunma"), kurula=zt("Kurula"), alinmazsa=zt("alınmazsa"), peletlerine=zt("peletlerine"),
         yuzden=zt("yüzden"), sistemler=zt("sistemler"), yani2=zt("Yani", 2), mit2=zt("mit", 2), devami=zt("Devamı"),
         takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["dört", "ısı", "mit", "biter", ("acil", "dört"), "kırılır", "durmaz", "radyoaktiftir", "ısı", "bozunma", "zarar",
         "sonra", "bitmez", "mit", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na"}, son=END0)

# ----------------------------------------------------------------- su icinde kesitli yakit cubugu (isinan peletler)
NPEL = 30


def pelet_sahne(t, cam, isi=0.5):
    S = Sahne()
    rk.ortam_su(S, dens=0.9, caus=0.4, cscale=40)
    S.shadow = False
    g = isi * (0.85 + 0.15 * math.sin(t * 1.7))
    yakit.fuel_rod_cut(S, np.eye(4), n_pel=NPEL, cut=0.55, glow=0.5 * g, show_spring=False)
    for k, (x, z) in enumerate([(-yakit.PITCH, -yakit.PITCH), (yakit.PITCH, -yakit.PITCH), (0.0, -2 * yakit.PITCH),
                                (-2 * yakit.PITCH, -2 * yakit.PITCH), (2 * yakit.PITCH, -2 * yakit.PITCH), (-yakit.PITCH, -3 * yakit.PITCH), (yakit.PITCH, -3 * yakit.PITCH)]):
        L = NPEL * yakit.PEL_H + 0.2
        S.add(CYL, TRS((x, L / 2, z), s=(yakit.ROD_R, L, yakit.ROD_R)), yakit.ZIRK)
    rng = np.random.default_rng(4)
    for k in range(int(16 + 30 * isi)):                 # isinan cubuk yuzeyinden yukselen kucuk kabarciklar
        ph = (t * rng.uniform(0.15, 0.3) + rng.uniform()) % 1.0
        a = rng.uniform(0, 6.28)
        p = (math.cos(a) * yakit.ROD_R * 1.25, 0.02 + ph * 0.3, math.sin(a) * yakit.ROD_R * 1.25 + 0.001)
        S.particle(p, 0.0009, (0.8, 0.92, 1.0, 0.35 * math.sin(ph * math.pi)), kind=0)
    S.particle((0, 0.15, 0.004), 0.06, (1.0, 0.5, 0.2, 0.08 * g), kind=0, add=True)
    S.light((0.03, 0.32, 0.06), 0.35, (0.6, 0.9, 1.0), 1.2)
    return ciz(S, cam, t)


def pcam(u, e0, e1, g0, g1, fov=36, dur=3.0, ap=0.35):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return Cam(tuple(e), tuple(g), fov=fov, near=0.002, aperture=ap)


# ----------------------------------------------------------------- atom olcegi: bozunan fisyon urunleri
def _fr():
    return rk._frag()


FR_POS = [(-34, 52, -10), (30, 30, -30), (-20, -8, 8), (36, -40, -6), (-40, -58, -24), (6, 78, -50), (10, -86, -30)]
FR_T = [(0.6, 2.6, 5.1), (1.4, 3.9), (0.3, 2.0, 4.4), (1.0, 3.2, 5.6), (2.3, 4.8), (1.8, 4.1), (0.9, 3.5)]


def bozunma_sahne(t, u, cam, aktif=1.0, isi=0.0, bolunme=False, yakin=False):
    """u: olay saati. Rb-93 / Cs-140 parcaciklari durur; aktif>0 ise belirli anlarda bozunur: kisa amber parilti,
    disari kacan beta (amber iz) ve gama (camgobegi uzun iz). isi: ortamda sicak tonlu yumusak parilti.
    bolunme: u < 1,2'de ortadaki U-235 bolunur ve iki parca ayrilir."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.6
    S.bloom_th = 1.2
    rb, cs = _fr()
    sx, sn = (np.array([0.4, 0.5, 0.5]), 1.7) if yakin else (1.0, 1.0)
    for k, p in enumerate(FR_POS):
        if bolunme and k == 2:
            continue
        p = tuple(np.array(p) * sx)
        P = rb if k % 2 == 0 else cs
        gl = 0.0
        for td in FR_T[k]:
            for rep in (0.0, 6.2):
                v = u - td - rep
                if aktif > 0 and 0 <= v < 1.4:
                    gl = max(gl, 0.6 * math.exp(-v * 4.0) * aktif)
                    rng = np.random.default_rng(k * 31 + int(td * 10))
                    d1 = np.array(norm(rng.normal(0, 1, 3)))
                    d2 = np.array(norm(rng.normal(0, 1, 3)))
                    pe = np.array(p) + d1 * (6 * sn + v * 60)
                    S.add(SPH, TRS(tuple(pe), s=0.9 * sn), atom.PROTON_GLOW.but(emi=(1.2, 0.6, 0.15), alpha=1 - v / 1.4))
                    for i in range(1, 9):
                        q = np.array(p) + d1 * (6 * sn + max(0.0, v - 0.03 * i) * 60)
                        S.particle(tuple(q), 1.2 * sn, (1.0, 0.62, 0.22, 0.25 * (1 - i / 9) * (1 - v / 1.4)), add=True)
                    if v < 0.5:
                        for i in range(14):
                            q = np.array(p) + d2 * (5 + v * 200 - i * 3)
                            if np.linalg.norm(q - np.array(p)) > 4:
                                S.particle(tuple(q), 0.9 * sn, (0.45, 0.85, 1.0, 0.3 * (1 - v / 0.5)), add=True)
                    if v < 0.35:
                        S.particle(tuple(p), (8 + 20 * v) * sn, (1.0, 0.7, 0.35, 0.45 * (1 - v / 0.35)), add=True)
        atom.draw(S, P.P, P.isp, p, rk.NS * sn, R=ry(0.2 * t + k), glow=gl)
    if bolunme:
        c = np.array(FR_POS[2], float)
        U = atom.get("U235")
        if u < 0.9:
            atom.draw(S, U.P, U.isp, tuple(c), rk.NS, R=ry(0.3 * t))
            f = clamp01(u / 0.9)
            pos = c + np.array([-70.0, 20.0, 0.0]) * (1 - f)
            atom.neutron(S, tuple(pos), 0.9, glow=1.4, trail=[c + np.array([-70.0, 20.0, 0]) * (1 - max(0.0, f - 0.03 * i)) for i in range(1, 9)])
        else:
            v = u - 0.9
            d = np.array(norm((0.8, 0.5, 0.3)))
            g = sm(min(1.0, v / 0.8)) * 14
            atom.draw(S, rb.P, rb.isp, tuple(c + d * g), rk.NS, R=ry(t))
            atom.draw(S, cs.P, cs.isp, tuple(c - d * g * 0.8), rk.NS, R=rx(t))
            if v < 0.5:
                S.particle(tuple(c), 6 + 26 * v, (1.0, 0.8, 0.5, 0.55 * (1 - v / 0.5)), add=True)
    if isi > 0:
        S.particle((0, 0, -40), 150, (1.0, 0.45, 0.15, 0.06 * isi), kind=0, add=True)
    atom.dust(S, t, n=90, R=70, a=0.1)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
T_S0 = 0.9                                   # acilista cubuklarin birakildigi an


def sh_a1(u, t):        # acilis: cubuklar iner (skram)
    ins = 0.02 + 0.98 * kc.ins_scram(t, T_S0, dur=2.0)
    return kc.cubuk_sahne(t, kc.ccam(u, (0.85, 4.9, 0.95), (0.8, 4.8, 0.9), (0, 4.1, 0), (0, 3.95, 0), 48), ins,
                          komsu_ins=ins)


def sh_a2(u, t):        # "isi da biter mi?": peletler, sicak
    return pelet_sahne(t, pcam(u, (0.03, 0.21, 0.115), (0.024, 0.195, 0.1), (0, 0.15, 0), (0, 0.145, 0), 34), isi=0.8)


def sh_a3(u, t):        # mit mi gercek mi: cekirdek ustu, cubuklar iceride
    return kc.cubuk_sahne(t, kc.ccam(u, (0.3, 5.3, 0.9), (0.28, 5.2, 0.82), (0, 4.4, 0), (0, 4.35, 0), 50), 1.0,
                          komsu_ins=1.0, notron=0.2)


def sh_d1(u, t):        # santral dis plan
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50), poz=0.8)


def sh_d2(u, t):        # NRC: demet, cubuk kumesi yukarida (hazir)
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.62, 4.55, 0.8), (-0.56, 4.45, 0.74), (0, 3.95, 0), (0, 3.9, 0), 46), 0.05,
                          komsu_ins=0.05)


T_S1 = Z["iki"] - 0.6


def sh_s1(u, t):        # acil durdurma: kume iner (yakin)
    ins = 0.02 + 0.98 * kc.ins_scram(t, Z["acil"] + 0.5, dur=1.8)
    return kc.cubuk_sahne(t, kc.ccam(u, (0.35, 4.3, 0.5), (0.33, 4.2, 0.46), (0, 3.95, 0), (0, 3.85, 0), 44), ins,
                          komsu_ins=ins)


def sh_s2(u, t):        # "2-4 saniyede cekirdege girer": genis, butun kumeler iner
    ins = 0.02 + 0.98 * kc.ins_scram(t, T_S1, dur=2.2)
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.9, 5.0, 1.0), (-0.85, 4.9, 0.95), (0, 4.1, 0), (0, 4.0, 0), 50), ins,
                          komsu_ins=ins)


T_Z = Z["zincirleme"] - 0.4


def sh_z1(u, t):        # zincir kirilir
    return rk.zincir_sahne(t, t - T_Z, "alt", lambda ev, uu: rk.zcam(ev, uu, 110, 0.3 + 0.05 * u, 0.15))


def sh_z2(u, t):        # guc birkac saniyede duser (genis)
    return rk.zincir_sahne(t, t - T_Z, "alt", lambda ev, uu: rk.zcam(ev, uu, 170, -0.6 + 0.05 * u, 0.25, 50, 0.0))


T_B = Z["ama"] - 0.5


def sh_b1(u, t):        # bolunmelerin hepsi durmaz: tek tuk bolunme
    return bozunma_sahne(t, t - T_B, kc.gcam(u, 95, 85, 0.5, 0.2, 0.1, 46, tgt=(-20, -2, 8)), aktif=0.0, bolunme=True)


T_U = Z["ustelik"] - 0.3


def sh_b2(u, t):        # fisyon urunleri (parcalar)
    return bozunma_sahne(t, t - T_U, kc.gcam(u, 85, 78, -0.4, 0.2, 0.1, 46, tgt=(-20, 0, 8)), aktif=0.0, bolunme=True)


def sh_b3(u, t):        # "yani fisyon urunleri": parcalar yakin
    return bozunma_sahne(t, t - T_U, kc.gcam(u, 72, 64, 0.5, 0.15, 0.05, 44, tgt=(-2, 4, -8)), aktif=0.0, yakin=True)


T_R = Z["genellikle"] - 0.3


def sh_r1(u, t):        # cok radyoaktif: bozunmalar baslar
    return bozunma_sahne(t, t - T_R, kc.gcam(u, 76, 68, 0.1, 0.2, 0.1, 46, tgt=(0, 0, -8)), aktif=1.0, yakin=True)


def sh_r2(u, t):        # enerji ya da parcacik salar, isi uretir
    return bozunma_sahne(t, t - T_R, kc.gcam(u, 66, 60, -0.5, 0.2, 0.15, 46, tgt=(-2, 6, -8)), aktif=1.0, isi=fade(t, Z["enerji"], Z["yakitin"]), yakin=True)


def sh_p1(u, t):        # yakitin icinde isi: peletler
    return pelet_sahne(t, pcam(u, (0.045, 0.25, 0.12), (0.038, 0.23, 0.11), (0, 0.16, 0), (0, 0.15, 0), 36), isi=0.7)


def sh_p2(u, t):        # bozunma isisi: yan aci
    return pelet_sahne(t, pcam(u, (-0.06, 0.11, 0.1), (-0.052, 0.12, 0.092), (0, 0.14, 0), (0, 0.15, 0), 36), isi=0.8)


def sh_p3(u, t):        # alinmazsa zarar: peletler daha sicak
    return pelet_sahne(t, pcam(u, (0.028, 0.14, 0.1), (0.022, 0.135, 0.088), (0, 0.12, 0), (0, 0.12, 0), 34),
                       isi=0.8 + 0.4 * sm(u / 2.0))


def sh_p4(u, t):        # peletlerine: genis demet su altinda
    return kc.cubuk_sahne(t, kc.ccam(u, (0.9, 3.5, 0.4), (0.85, 3.6, 0.38), (0, 3.85, 0), (0, 3.86, 0), 40), 1.0,
                          komsu_ins=1.0, notron=0.2)


def sh_h1(u, t):        # isiyi alan sistemler: santral (kule buhari)
    return sk.dis_sahne(t, sk.orbit(u, -0.4, 0.06, 270, 255, 60, 66, (0, 40, 0), 36), poz=0.85)


def sh_h2(u, t):        # su altinda demet, kabarcikli su akar
    return kc.cubuk_sahne(t, kc.ccam(u, (0.55, 4.3, 0.7), (0.5, 4.22, 0.64), (0, 3.9, 0), (0, 3.88, 0), 44), 1.0,
                          komsu_ins=1.0, notron=0.2)


def sh_y1(u, t):        # yani reaktor durur: cekirdek ustu, cubuklar iceride
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.62, 4.55, 0.8), (-0.56, 4.45, 0.74), (0, 3.95, 0), (0, 3.9, 0), 46), 1.0,
                          komsu_ins=1.0, notron=0.2)


def sh_y2(u, t):        # ama isi hemen bitmez: peletler
    return pelet_sahne(t, pcam(u, (-0.03, 0.2, 0.11), (-0.025, 0.19, 0.1), (0, 0.15, 0), (0, 0.15, 0), 34), isi=0.7)


def sh_son1(u, t):
    return bozunma_sahne(t, t - END0, kc.gcam(u, 150, 135, 0.4, 0.2, 0.1, 46), aktif=1.0)


def sh_son2(u, t):
    return bozunma_sahne(t, t - END0 - 2.0, kc.gcam(u, 130, 120, -1.0, 0.2, 0.1, 46), aktif=1.0)


SHOTS = [(-1.0, sh_a1), (Z["peki"] - 0.1, sh_a2), (Z["mit"] - 0.1, sh_a3), (Z["reaktor"] - 0.1, sh_d1),
         (Z["abd"] - 0.1, sh_d2), (Z["acil"] - 0.1, sh_s1), (Z["iki"] - 0.1, sh_s2), (Z["zincirleme"] - 0.1, sh_z1),
         (Z["guc"] - 0.1, sh_z2), (Z["ama"] - 0.1, sh_b1), (Z["ustelik"] - 0.1, sh_b2), (Z["yani"] - 0.1, sh_b3),
         (Z["genellikle"] - 0.1, sh_r1), (Z["atomlar"] - 0.1, sh_r2), (Z["yakitin"] - 0.1, sh_p1), (Z["buna"] - 0.1, sh_p2),
         (Z["kurula"] - 0.1, sh_p3), (Z["peletlerine"] - 0.1, sh_p4), (Z["yuzden"] - 0.2, sh_h1),
         (Z["sistemler"] - 0.6, sh_h2), (Z["yani2"] - 0.1, sh_y1), (Z["mit2"] - 0.5, sh_y2), (END0, sh_son1),
         (END0 + 2.0, sh_son2)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
win2 = kc.win2


def yazilar(img, t):
    a = 1.0 - fade(t, Z["peki"] - 0.3, Z["peki"])
    lines(img, [("ÇUBUKLAR", WHITE), ("4 SANİYEDE İNER", AMBER)], 420, a, 96)
    lines(img, [("PEKİ ISI DA", WHITE), ("BİTER Mİ?", AMBER)], 420, win(t, Z["peki"], Z["mit"] - 0.1, 0.25), 100)
    lines(img, [("MİT Mİ, GERÇEK Mİ?", CYAN)], 400, win(t, Z["mit"], Z["abd"] - 0.1, 0.25), 84)
    cardl(img, ['"Reaktör durunca', 'ısı da biter."'], 540, 560, win2(t, Z["reaktor"] - 0.1, Z["abd"] - 0.1, 0.3, 0.3), 62, amber=True)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["abd"], Z["zincirleme"] - 0.1, 0.3, 0.3), 50)
    stamp(img, "ACİL DURDURMA", 540, 560, win(t, Z["acil"], Z["iki"] - 0.1, 0.2), AMBER, 88)
    cardl(img, ["Çubuklar 2-4 saniyede", "çekirdeğe girer"], 540, 560, win2(t, Z["iki"] - 0.1, Z["zincirleme"] - 0.1, 0.3, 0.3), 58)
    lines(img, [("ZİNCİR KIRILIR", WHITE)], 430, win(t, Z["zincirleme"] + 0.1, Z["guc"] - 0.1, 0.25), 96)
    lines(img, [("GÜÇ BİRKAÇ SANİYEDE", WHITE), ("BÜYÜK ÖLÇÜDE DÜŞER", CYAN)], 430, win(t, Z["guc"], Z["ama"] - 0.1, 0.25), 74)
    lines(img, [("AMA BÖLÜNMELERİN", WHITE), ("HEPSİ DURMAZ", AMBER)], 430, win(t, Z["ama"] + 0.05, Z["ustelik"] - 0.1, 0.25), 82)
    lines(img, [("FİSYON ÜRÜNLERİ", AMBER)], 430, win(t, Z["yani"], Z["genellikle"] - 0.1, 0.25), 90)
    lines(img, [("FİSYON ÜRÜNLERİ", AMBER), ("ÇOK RADYOAKTİFTİR", WHITE)], 430, win(t, Z["genellikle"] - 0.1, Z["atomlar"] - 0.1, 0.0), 90)
    cardl(img, ["Bozunurken enerji", "ya da parçacık salar"], 540, 500, win2(t, Z["atomlar"], Z["yakitin"] - 0.1, 0.3, 0.3), 58)
    lines(img, [("YAKITIN İÇİNDE", WHITE), ("ISI ÜRETİR", AMBER)], 430, win(t, Z["yakitin"], Z["buna"] - 0.1, 0.25), 90)
    stamp(img, "BOZUNMA ISISI", 540, 470, win(t, Z["bozunma"] - 0.1, Z["kurula"] - 0.1, 0.2), AMBER, 96)
    cardl(img, ["Alınmazsa yakıt", "peletlerine zarar verebilir"], 540, 520, win2(t, Z["alinmazsa"] - 0.2, Z["yuzden"] - 0.2, 0.3, 0.3), 56, amber=True)
    lines(img, [("DURDUKTAN SONRA DA", WHITE), ("ISIYI ALAN SİSTEMLER", CYAN)], 430, win(t, Z["yuzden"], Z["yani2"] - 0.1, 0.25), 74)
    lines(img, [("REAKTÖR DURUR", WHITE), ("ISI HEMEN BİTMEZ", AMBER)], 430, win(t, Z["yani2"] + 0.1, END0, 0.25), 86)
    stamp(img, "MİT", 540, 680, fade(t, Z["mit2"] - 0.1, Z["mit2"] + 0.1) * (1 - fade(t, END0 - 0.1, END0 + 0.3)), AMBER, 150,
          pop=0.3 * (1 - fade(t, Z["mit2"] - 0.1, Z["mit2"] + 0.3)))


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual, bölüm 2", "NRC Glossary: Decay heat"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i != 1 else MUTED, F_SB if i != 1 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 3 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [43.7, 43.6, 43.4, 43.3, 43.1, 43.1, 41.7, 47.6, 52.1, 55.5, 52.5, 52.5, 52.5, 59.9, 59.9, 59.9, 59.9, 59.9, 52.5, 49.2, 46.0, 43.3, 43.4, 41.8, 41.6, 41.3, 41.0, 41.0, 41.1, 41.2, 41.6, 44.3, 50.5, 52.0, 57.7, 52.6, 52.2, 51.2, 51.0, 50.8, 50.6, 49.3, 51.9, 49.3, 49.4, 49.5, 50.8, 49.7, 48.6, 48.5, 48.5, 49.0, 49.7, 49.3, 49.2, 50.6, 49.4, 49.4, 49.5, 53.7, 57.8, 50.7, 47.1, 45.9, 46.7, 53.2, 57.0, 59.0, 60.2, 59.3, 60.5, 60.9, 61.1, 57.2, 57.3, 61.3, 69.9, 69.9, 69.9, 69.9, 69.9, 69.9, 61.3, 57.4, 53.8, 50.5, 47.4, 43.8, 41.1, 41.0, 41.2, 41.4, 41.5, 44.3, 43.4, 46.6, 46.7, 42.6, 38.6, 35.0, 31.9, 28.0]   # 2026-11-30 ham olcum (NORM=0 olc)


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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/rdi"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_reaktor_durunca_3d", frame, NFRAMES, NAME)
