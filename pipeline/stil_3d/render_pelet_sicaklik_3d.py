#!/usr/bin/env python3
"""Gercekci 3D Short: 60 saniyede: Yakit peletinin ortasi kac derece? (pelet-ortasi-kac-derece.mp4),
1080x1920, KALITE=2 (60 fps). 2026-11-30 gunluk Shorts gorevi (Bolum 4 konusu: yakit).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=2.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/pelet-ortasi-kac-derece.words.json (kapanis kelimeleri eklenen kaydin zamanlarina kaydirildi).
Kaynak: ABD NRC, Reactor Concepts Manual, bolum 2 (The Fission Process and Heat Production), "Fuel Rod and Coolant
Temperatures" sekli ve metni: "When a reactor is operating at full power, the approximate temperatures of the fuel
centerline, pellet surface, cladding surface, and coolant are shown above." (sekil: 1700 F fuel centerline, 750 F pellet
surface, 650 F cladding, 600 F coolant) / "The melting temperature of the ceramic fuel is approximately 5200 F. The fuel
cladding can be damaged by temperatures in excess of 1800 F." / "The plant systems, both normal operating and emergency,
must be designed to maintain the fuel temperature low enough to prevent fuel damage. For example, if conditions approach
an operating limit, the reactor protection system will rapidly insert the control rods ..."
Santigrat donusumu: (F - 32) * 5/9 -> 927 (~930), 399 (~400), 343 (~340), 316 (~315), 2871 (~2.870), 982 (~980).
Gorsel: su icinde kesitli yakit cubugu (render_reaktor_durunca_3d.pelet_sahne), yeni: kesilmis pelet yuzunde merkezden
kenara sicaklik renkleri + disari akan isi, su alti demet ve skram (render_kontrol_cubugu_3d), atom olceginde zincir
(render_reaktor_kritik_3d), santral dis plani (KALITE=2'de cevre dolu, render_sogutma_kulesi_3d).
Kullanim: WORK=/tmp/v1 KALITE=2 FPS=60 python3 render_pelet_sicaklik_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_reaktor_durunca_3d as rd
from altyazi_kelime import Altyazi

NAME = "pelet-ortasi-kac-derece"
TOTAL = float(os.environ.get("TOTAL_SN", "52.85"))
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


Z = dict(bu=zt("Bu"), abd=zt("ABD"), tam=zt("tam"), d930=zt("930", 2), yuzeyi=zt("Yüzeyi"), onu=zt("onu"),
         etraf=zt("etrafındaki"), isi=zt("Isı"), disari=zt("dışarı"), peki=zt("Peki"), seramik=zt("Seramik"),
         d2870=zt("2.870"), ama=zt("ama", 2), d980=zt("980"), buyuzden=zt("Bu", 2), santral=zt("santral"),
         sinira=zt("Sınıra"), kontrol=zt("kontrol"), hizla=zt("hızla"), yani=zt("Yani"), suyun=zt("suyun", 2),
         devami=zt("Devamı"), takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["930", "peleti", "930", ("400", "340", "315"), "düşer", "erimez", ("2.870", "980"), "altında", "hızla",
         "ortasıdır", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {}, son=END0)

# ----------------------------------------------------------------- kesilmis pelet (sicaklik profili)
NB = 24                       # yuzdeki renk halkasi sayisi
NPK = 5                       # ust uste kesik pelet
CLAD_I = yakit.ROD_R - 0.00057


def m_yarim_silindir(seg=40):
    """y -0.5..0.5, yaricap 1, arka yari (z <= 0) + duz kesit yuzu (z = 0, normal +z) + alt/ust kapaklar."""
    tris = []
    a = np.linspace(math.pi, 2 * math.pi, seg + 1)
    for i in range(seg):
        b0, b1 = a[i], a[i + 1]
        q = [(math.cos(b0), -0.5, math.sin(b0), math.cos(b0), 0, math.sin(b0)),
             (math.cos(b1), -0.5, math.sin(b1), math.cos(b1), 0, math.sin(b1)),
             (math.cos(b1), 0.5, math.sin(b1), math.cos(b1), 0, math.sin(b1)),
             (math.cos(b0), 0.5, math.sin(b0), math.cos(b0), 0, math.sin(b0))]
        tris += [q[0], q[1], q[2], q[0], q[2], q[3]]
        for y, ny in ((-0.5, -1), (0.5, 1)):
            tris += [(0, y, 0, 0, ny, 0), (math.cos(b0), y, math.sin(b0), 0, ny, 0), (math.cos(b1), y, math.sin(b1), 0, ny, 0)]
    q = [(-1, -0.5, 0), (1, -0.5, 0), (1, 0.5, 0), (-1, 0.5, 0)]
    tris += [(*q[0], 0, 0, 1), (*q[1], 0, 0, 1), (*q[2], 0, 0, 1), (*q[0], 0, 0, 1), (*q[2], 0, 0, 1), (*q[3], 0, 0, 1)]
    return np.array(tris, np.float32)


YARIM = ("yarim_sil", m_yarim_silindir)
KLF_Y = ("klf_yarim", lambda: yakit.m_arc_tube(yakit.ROD_R, CLAD_I, math.pi, 2 * math.pi, 48))


def renk_T(f):
    """f: 0 kenar (~400 C, koyu kizil) .. 1 merkez (~930 C, turuncu-sari). Isin parlakligi (HDR)."""
    r = 0.10 + 1.45 * f ** 1.3
    g = 0.01 + 0.62 * f ** 2.0
    b = 0.002 + 0.10 * f ** 3.5
    return (r, g, b)


def kesit_sahne(t, cam, isi_akis=0.0, sicak=1.0, kilif=1.0, su=1.0, komsu=1.0):
    """su icinde dik yakit cubugu, ust ucu yatay kesik: en ustteki peletin kesit yuzunde merkezden kenara sicaklik
    halkalari (merkez sari-turuncu, kenar koyu kizil), etrafinda kilif halkasi ve su. isi_akis: yuzde merkezden
    disari akan isi noktalari. Kesit yuzu y = 0'da."""
    S = Sahne()
    rk.ortam_su(S, dens=0.9 * su, caus=0.4, cscale=40)
    S.shadow = False
    S.bloom, S.bloom_th = 0.3, 1.6
    H0 = yakit.PEL_H
    for k in range(NPK):                                     # kesik yuzun altinda ust uste peletler
        y = -H0 * (k + 0.5) - 0.0001 * k
        g = 0.18 * sicak
        S.add(yakit.PELLET, TRS((0, y, 0), s=(yakit.PEL_R, H0 * 0.985, yakit.PEL_R)),
              yakit.SERAMIK.but(emi=(0.55 * g, 0.16 * g, 0.03 * g)))
    g = sicak * (0.95 + 0.05 * math.sin(t * 1.3))
    for i in range(NB):                                      # disdan ice: her halka bir oncekinin ustunde
        f = i / (NB - 1)
        rr = yakit.PEL_R * (1.0 - 0.93 * f)
        e = renk_T(f)
        S.add(CYL, TRS((0, 0.000004 * i, 0), s=(rr, 0.000004, rr)),
              yakit.SERAMIK.but(col=(0.05, 0.03, 0.02), emi=(e[0] * g, e[1] * g, e[2] * g), rough=0.9, pat="duz"))
    L = NPK * H0 + 0.002
    if kilif > 0:                                            # kilif: acik uclu boru, kesik yuzden biraz yukari tasar
        S.add(("klf_tam", lambda: yakit.m_arc_tube(yakit.ROD_R, CLAD_I, 0, 2 * math.pi, 64)),
              TRS((0, -L / 2 + 0.0006, 0), s=(1, L, 1)), yakit.ZIRK.but(alpha=kilif))
    if komsu > 0:
        for k, (x, z) in enumerate(((-yakit.PITCH, -yakit.PITCH), (yakit.PITCH, -yakit.PITCH), (0.0, -yakit.PITCH),
                                    (-yakit.PITCH, 0.0), (yakit.PITCH, 0.0), (-2 * yakit.PITCH, -yakit.PITCH),
                                    (2 * yakit.PITCH, -yakit.PITCH), (-yakit.PITCH, -2 * yakit.PITCH),
                                    (yakit.PITCH, -2 * yakit.PITCH), (0.0, -2 * yakit.PITCH))):
            top = -0.007 - 0.004 * (k % 3)                   # komsu cubuklar kesik yuzun altinda kalir (gorus acik)
            S.add(CYL, TRS((x, top - 0.1, z), s=(yakit.ROD_R, 0.2, yakit.ROD_R)), yakit.ZIRK)
    if isi_akis > 0:                                         # merkezden kenara akan isi: sicaktan soguga sonen noktalar
        rng = np.random.default_rng(9)
        for k in range(int(90 * isi_akis)):
            ph = (t * rng.uniform(0.35, 0.6) + rng.uniform()) % 1.0
            a = rng.uniform(0, 2 * math.pi)
            r = yakit.PEL_R * (0.05 + 1.35 * ph)
            f = clamp01(1 - ph)
            c = renk_T(f) if ph < 0.75 else (0.5, 0.75, 1.0)
            al = 0.7 * math.sin(min(1.0, ph) * math.pi) * isi_akis
            S.particle((math.cos(a) * r, 0.0003 + 0.0006 * max(0.0, ph - 0.75), math.sin(a) * r), 0.00022,
                       (min(1.0, c[0]), min(1.0, c[1] + 0.3), min(1.0, c[2] + 0.25), al), add=True)
    rng = np.random.default_rng(4)
    for k in range(30):                                      # kilif disinda yukselen kucuk kabarciklar
        ph = (t * rng.uniform(0.15, 0.3) + rng.uniform()) % 1.0
        a = rng.uniform(0, 2 * math.pi)
        p = (math.cos(a) * yakit.ROD_R * 1.35, -0.03 + ph * 0.045, math.sin(a) * yakit.ROD_R * 1.35)
        S.particle(p, 0.0003, (0.8, 0.92, 1.0, 0.3 * math.sin(ph * math.pi)), kind=0)
    S.particle((0, 0.001, 0), 0.01, (1.0, 0.5, 0.2, 0.05 * sicak), kind=0, add=True)
    S.light((0.0, 0.03, 0.02), 0.08, (0.6, 0.9, 1.0), 0.6)
    return ciz(S, cam, t)


def kcam(u, e0, e1, g0=(0, 0, 0), g1=(0, 0, 0), fov=36, dur=2.6, ap=0.2):
    return rd.pcam(u, e0, e1, g0, g1, fov=fov, dur=dur, ap=ap)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: su icinde kesitli cubuk, peletler sicak
    return rd.pelet_sahne(t, rd.pcam(u, (0.03, 0.21, 0.115), (0.025, 0.2, 0.1), (0, 0.15, 0), (0, 0.145, 0), 34), isi=0.8)


def sh_a2(u, t):        # "ortasi 930 derece": kesit yuzu
    return kesit_sahne(t, kcam(u, (0.01, 0.032, 0.04), (0.007, 0.028, 0.034)))


def sh_d1(u, t):        # "calisan bir reaktordeki": santral dis plan
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50), poz=0.8)


def sh_c1(u, t):        # NRC: su alti demet, reaktor calisiyor (cubuklar yukarida, notronlar)
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.62, 4.55, 0.8), (-0.56, 4.45, 0.74), (0, 3.95, 0), (0, 3.9, 0), 46), 0.05,
                          komsu_ins=0.05)


def sh_c2(u, t):        # "tam gucte": kesitli cubuk, yakinlasma
    return rd.pelet_sahne(t, rd.pcam(u, (-0.05, 0.12, 0.1), (-0.035, 0.13, 0.075), (0, 0.14, 0), (0, 0.14, 0), 34), isi=0.8)


def sh_k1(u, t):        # merkez 930
    return kesit_sahne(t, kcam(u, (-0.006, 0.03, 0.036), (-0.004, 0.026, 0.031)))


def sh_k2(u, t):        # yuzey 400
    return kesit_sahne(t, kcam(u, (0.018, 0.024, 0.032), (0.016, 0.022, 0.029), (0.001, -0.002, 0), (0.001, -0.002, 0)))


def sh_k3(u, t):        # kilif 340: biraz genis, kilif gorunur
    return kesit_sahne(t, kcam(u, (-0.022, 0.026, 0.038), (-0.02, 0.028, 0.044)))


def sh_k4(u, t):        # su 315: en genis, komsu cubuklar ve su
    return kesit_sahne(t, kcam(u, (0.02, 0.04, 0.055), (0.024, 0.044, 0.065), (0, 0.008, 0), (0, 0.008, 0), dur=3.2))


T_Z = Z["isi"] - 0.5


def sh_z1(u, t):        # isi peletin icinde dogar: bolunmeler (atom olcegi)
    return rk.zincir_sahne(t, t - T_Z + 1.0, "denge", lambda ev, uu: rk.zcam(ev, uu, 110, 0.3 + 0.05 * u, 0.15))


def sh_f1(u, t):        # disari dogru akarken duser: kesit yuzunde akan isi
    return kesit_sahne(t, kcam(u, (0.0, 0.04, 0.026), (0.0, 0.036, 0.023)), isi_akis=1.0)


def sh_p1(u, t):        # "peki pelet neden erimez?": kesitli cubuk, yan aci
    return rd.pelet_sahne(t, rd.pcam(u, (0.045, 0.25, 0.12), (0.038, 0.23, 0.11), (0, 0.16, 0), (0, 0.15, 0), 36), isi=0.9)


def sh_g1(u, t):        # grafik arka plani: kesit, karartilmis (yazi kutusu ustte)
    return kesit_sahne(t, kcam(u, (0.012, 0.03, 0.05), (0.009, 0.028, 0.046), (0, 0.012, 0), (0, 0.012, 0)), isi_akis=0.4)


def sh_g2(u, t):
    return kesit_sahne(t, kcam(u, (-0.012, 0.045, 0.03), (-0.01, 0.042, 0.027), (0, 0.009, 0), (0, 0.009, 0)))


def sh_g3(u, t):        # kilif 980: kilif ve peletin kenari yakin
    return kesit_sahne(t, kcam(u, (0.024, 0.036, 0.022), (0.021, 0.034, 0.02), (0.002, 0.008, 0), (0.002, 0.008, 0)))


def sh_g4(u, t):        # kilif yan bakis (kesit disi)
    return rd.pelet_sahne(t, rd.pcam(u, (-0.03, 0.09, 0.09), (-0.026, 0.1, 0.082), (0, 0.12, 0), (0, 0.12, 0), 34), isi=0.7)


def sh_d2(u, t):        # santral sistemleri: dis plan (kule buhari)
    return sk.dis_sahne(t, sk.orbit(u, -0.4, 0.06, 270, 255, 60, 66, (0, 40, 0), 36), poz=0.85)


def sh_d3(u, t):        # koruma kabi yakin
    return sk.dis_sahne(t, sk.cam_at((70 - 20 * sm(u / 2.5), 14, 95), (0, 34, 0), 48), poz=0.85)


T_S = Z["hizla"] - 0.15


def sh_s1(u, t):        # sinira yaklasilirsa: cubuklar yukarida, sonra birakilir
    ins = 0.03 + 0.97 * kc.ins_scram(t, T_S, dur=1.8)
    return kc.cubuk_sahne(t, kc.ccam(u, (0.35, 4.3, 0.5), (0.33, 4.2, 0.46), (0, 3.95, 0), (0, 3.85, 0), 44), ins,
                          komsu_ins=ins)


def sh_s2(u, t):        # cubuklar iner: genis
    ins = 0.03 + 0.97 * kc.ins_scram(t, T_S, dur=1.8)
    return kc.cubuk_sahne(t, kc.ccam(u, (-0.9, 5.0, 1.0), (-0.85, 4.9, 0.95), (0, 4.1, 0), (0, 4.0, 0), 50), ins,
                          komsu_ins=ins)


def sh_y1(u, t):        # en sicak yer: kesit merkezine yaklasma
    return kesit_sahne(t, kcam(u, (0.0, 0.05, 0.045), (0.0, 0.032, 0.028), dur=2.2))


def sh_y2(u, t):        # suyun degil: kesitli cubuk su icinde
    return rd.pelet_sahne(t, rd.pcam(u, (-0.03, 0.2, 0.11), (-0.025, 0.19, 0.1), (0, 0.15, 0), (0, 0.15, 0), 34), isi=0.8)


def sh_son1(u, t):
    return kesit_sahne(t, kcam(u, (0.03, 0.045, 0.06), (0.024, 0.042, 0.062), (0, -0.004, 0), (0, -0.004, 0), dur=3.0), isi_akis=0.6)


SHOTS = [(-1.0, sh_a1), (Z["bu"] - 1.3, sh_a2), (Z["bu"] - 0.05, sh_d1), (Z["abd"] - 0.1, sh_c1), (Z["tam"] - 0.1, sh_c2),
         (Z["d930"] - 0.25, sh_k1), (Z["yuzeyi"] - 0.1, sh_k2), (Z["onu"] - 0.1, sh_k3), (Z["etraf"] - 0.1, sh_k4),
         (Z["isi"] - 0.1, sh_z1), (Z["disari"] - 0.3, sh_f1), (Z["peki"] - 0.1, sh_p1), (Z["seramik"] - 0.1, sh_g1),
         (Z["d2870"] - 0.3, sh_g2), (Z["ama"] - 0.1, sh_g3), (Z["d980"] + 1.1, sh_g4), (Z["buyuzden"] - 0.1, sh_d2),
         (Z["santral"] + 2.3, sh_d3), (Z["sinira"] - 0.1, sh_s1), (Z["hizla"] - 0.1, sh_s2), (Z["yani"] - 0.1, sh_y1),
         (Z["suyun"] - 0.1, sh_y2), (END0, sh_son1)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-820)
win2 = kc.win2
TROWS = [("MERKEZ", "≈ 930 °C", (255, 190, 90)), ("YÜZEY", "≈ 400 °C", (225, 95, 45)),
         ("KILIF", "≈ 340 °C", (200, 205, 215)), ("SU", "≈ 315 °C", (90, 185, 255))]


def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    over = img.copy()
    cv2.rectangle(over, (int(x0), int(y0)), (int(x1), int(y1)), (8, 14, 34), -1, cv2.LINE_AA)
    cv2.addWeighted(over, 0.72 * a, img, 1 - 0.72 * a, 0, dst=img)


def profil(img, t):
    """sicaklik profili tablosu: satirlar sesle birlikte gelir."""
    t0s = [Z["d930"] - 0.2, Z["yuzeyi"], Z["onu"] + 0.6, Z["etraf"] + 0.4]
    a = win(t, t0s[0] - 0.1, Z["isi"] - 0.1, 0.3)
    if a <= 0.003:
        return
    n = sum(1 for x in t0s if t >= x - 0.3)
    koyu_kutu(img, 150, 360, 930, 400 + 92 * max(n, 1) + 10, a)
    label(img, "TAM GÜÇTE (NRC)", 540, 395, a, 38, CYAN, F_B)
    for i, (ad, deg, col) in enumerate(TROWS):
        k = a * fade(t, t0s[i] - 0.25, t0s[i] + 0.1)
        if k <= 0.003:
            continue
        y = 470 + 92 * i
        cv2.circle(img, (215, y), 22, col, -1, cv2.LINE_AA) if k > 0.5 else None
        label(img, ad, 380, y, k, 56, WHITE, F_XB)
        label(img, deg, 735, y, k, 62, col if i != 2 else WHITE, F_XB)


def grafik(img, t):
    """erime / kilif sinir / merkez cubuklari (0-3000 C)."""
    a = win(t, Z["seramik"] - 0.2, Z["buyuzden"] - 0.1, 0.3)
    if a <= 0.003:
        return
    koyu_kutu(img, 90, 350, 990, 830, a)
    label(img, "SICAKLIK (°C)", 540, 392, a, 40, CYAN, F_B)
    X0, WF = 130, 820
    rows = [("Pelet merkezi ≈ 930", 930, (255, 181, 71), Z["seramik"] - 0.2),
            ("Yakıt erir ≈ 2.870", 2870, (235, 240, 250), Z["d2870"] - 0.3),
            ("Kılıf hasarı > 980", 980, (255, 92, 80), Z["d980"] - 0.3)]
    for i, (txt, v, col, t0) in enumerate(rows):
        k = a * fade(t, t0, t0 + 0.35)
        if k <= 0.003:
            continue
        y = 480 + 120 * i
        label(img, txt, X0 - 20 + T(txt, F_B, 52, WHITE)[0].shape[1] / 2, y - 38, k, 52, WHITE, F_B)
        bar(img, X0, y + 22, WF, (v / 3000.0) * sm((t - t0) / 0.8), col, h=46, a=k)
    # kilif siniri cizgisi (980) erime cubugu uzerinde
    k = a * fade(t, Z["d980"] - 0.3, Z["d980"] + 0.2)
    if k > 0.003:
        x = int(X0 + WF * 980 / 3000.0)
        over = img.copy()
        cv2.line(over, (x, 592), (x, 652), (255, 92, 80), 6, cv2.LINE_AA)
        cv2.addWeighted(over, k, img, 1 - k, 0, dst=img)


def yazilar(img, t):
    a = 1.0 - fade(t, Z["bu"] - 0.45, Z["bu"] - 0.1)
    koyu_kutu(img, 90, 345, 990, 700, a * 0.6)
    lines(img, [("SUYUN İÇİNDE", WHITE), ("ORTASI", WHITE), ("≈ 930 °C", AMBER)], 420, a, 104)
    lines(img, [("ÇALIŞAN BİR REAKTÖRDE", WHITE), ("YAKIT PELETİ", AMBER)], 430, win(t, Z["bu"], Z["abd"] - 0.1, 0.25), 80)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 400, win2(t, Z["abd"], Z["tam"] - 0.1, 0.3, 0.3), 54)
    lines(img, [("TAM GÜÇTE", WHITE), ("PELETİN TAM ORTASI", AMBER)], 430, win(t, Z["tam"], Z["d930"] - 0.25, 0.25), 80)
    profil(img, t)
    lines(img, [("ISI PELETİN İÇİNDE", WHITE), ("DOĞAR", AMBER)], 430, win(t, Z["isi"], Z["disari"] - 0.3, 0.25), 84)
    koyu_kutu(img, 90, 360, 990, 610, win(t, Z["disari"] - 0.3, Z["peki"] - 0.1, 0.25) * 0.7)
    lines(img, [("DIŞARI AKARKEN", WHITE), ("DÜŞER", AMBER)], 430, win(t, Z["disari"] - 0.3, Z["peki"] - 0.1, 0.25), 90)
    lines(img, [("PEKİ PELET", WHITE), ("NEDEN ERİMEZ?", AMBER)], 430, win(t, Z["peki"], Z["seramik"] - 0.2, 0.25), 100)
    grafik(img, t)
    lines(img, [("SİSTEMLER YAKITI", WHITE), ("SINIRLARIN ALTINDA", CYAN), ("TUTAR", CYAN)], 410,
          win(t, Z["buyuzden"], Z["sinira"] - 0.1, 0.25), 74)
    lines(img, [("SINIRA YAKLAŞILIRSA", WHITE), ("ÇUBUKLAR HIZLA İNER", AMBER)], 430, win(t, Z["sinira"], Z["yani"] - 0.1, 0.25), 74)
    koyu_kutu(img, 90, 360, 990, 610, win(t, Z["yani"], END0, 0.25) * 0.7)
    lines(img, [("EN SICAK YER:", WHITE), ("PELETİN TAM ORTASI", AMBER)], 430, win(t, Z["yani"] + 0.05, END0, 0.25), 80)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAK", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Reactor Concepts Manual, bölüm 2"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i != 1 else MUTED, F_SB if i != 1 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    # Bolum 4 (yakit) henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [52.7, 55.3, 56.2, 55.5, 53.5, 51.9, 51.9, 54.0, 51.6, 51.6, 53.4, 60.8, 60.8, 60.8, 60.8, 60.8, 53.4, 50.0, 46.8, 43.9, 45.9, 52.4, 57.0, 60.6, 58.1, 54.4, 47.8, 44.6, 41.6, 40.1, 38.9, 39.9, 40.0, 38.0, 37.0, 36.1, 35.2, 35.3, 35.9, 35.0, 34.6, 34.7, 35.4, 37.7, 40.2, 45.8, 48.1, 51.1, 44.8, 44.0, 44.9, 45.3, 46.6, 49.9, 50.1, 48.6, 42.6, 37.4, 36.5, 36.8, 37.8, 43.1, 43.6, 43.7, 43.9, 44.7, 48.3, 51.5, 55.0, 59.4, 67.7, 77.1, 87.9, 100.2, 107.0, 108.4, 108.4, 107.5, 101.4, 95.1, 89.2, 84.0, 73.7, 65.4, 61.1, 57.0, 53.4, 50.0, 46.9, 42.1, 39.9, 39.5, 40.5, 46.1, 45.1, 46.3, 45.4, 43.7, 38.3, 36.3, 32.9, 35.4, 32.8, 29.9, 29.2]   # 2026-11-30 ham olcum (NORM=0 olc)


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
    rd.TOTAL, rd.frame = TOTAL, frame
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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/v1"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_pelet_sicaklik_3d", frame, NFRAMES, NAME)
