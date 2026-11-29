#!/usr/bin/env python3
"""Gercekci 3D Short: 60 saniyede: Kontrol cubugu reaktoru nasil durdurur? (kontrol-cubugu-reaktoru-nasil-durdurur.mp4),
1080x1920, KALITE=2 (60 fps). 2026-11-29 gunluk Shorts gorevi (Bolum 5: Reaktorun ici).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=5.0). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/kontrol-cubugu-reaktoru-nasil-durdurur.words.json (kapanis 5 kelimesi eklenen V1 kaydinin sessizlik sinirlarindan).
Kaynaklar:
- ABD NRC, Glossary "Control rod": "A rod, plate, or tube containing a material such as hafnium, boron, etc., used to
  control the power of a nuclear reactor. By absorbing neutrons, a control rod prevents the neutrons from causing
  further fissions."
- ABD NRC, Glossary "Scram": "The sudden shutting down of a nuclear reactor, usually by rapid insertion of control rods,
  either automatically or manually by the reactor operator. Also known as a 'reactor trip'."
- ABD DOE, DOE-HDBK-1019/2-93 Reactor Theory (Nuclear Parameters), "Control Rods" s. 48-50: rods "able to be moved into
  or out of the reactor core and typically contain elements such as silver, indium, cadmium, boron, or hafnium";
  "Regulating rods - used for fine adjustments"; "Safety rods - provide a means for very fast shutdown in the event of
  an unsafe condition ... rapidly inserting the safety rods is referred to as a 'scram' or 'trip.'"
Gorsel: su alti 17x17 demet (yakit.py) ve ustune kilavuz tuplere giren 24 cubuklu kontrol cubugu kumesi (orumcek
baslik + kanatlar + cubukcuklar); cekirdek ustu genis plan (193 demet, kumeler farkli yukseklikte); atom olcegi:
zincirleme tepkime ve bor-10 cekirdeginin notron yutmasi; santral dis planlari render_sogutma_kulesi_3d.py'den
(KALITE=2'de cevre dolu).
Kullanim: WORK=/tmp/k1 KALITE=2 FPS=60 python3 render_kontrol_cubugu_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
from altyazi_kelime import Altyazi

NAME = "kontrol-cubugu-reaktoru-nasil-durdurur"
TOTAL = 57.77
NFRAMES = int(round(TOTAL * FPS))
BOLUM = 5
NOTXT = os.environ.get("NOTXT") == "1"
O = 1.0

WORDS = os.path.join(HERE, "metinler", NAME + ".words.json")
_W = json.load(open(WORDS))["words"]


def zt(txt, n=1):
    """n. kez gecen kelimenin baslangici (video saniyesi)."""
    k = 0
    for w in _W:
        if w["text"].rstrip(".,;:!?").lower() == txt.lower():
            k += 1
            if k == n:
                return w["start"] + O
    raise KeyError(txt)


Z = dict(cevap=zt("Cevap"), cekirdegin=zt("Çekirdeğin"), reaktorde=zt("Reaktörde"), bu=zt("Bu"),
         kontrol=zt("Kontrol"), iclerinde=zt("İçlerinde"), bor=zt("bor"), hafniyum=zt("hafniyum"),
         kadmiyum=zt("kadmiyum"), abd=zt("ABD"), yutar=zt("yutar"), cubuklar=zt("Çubuklar"), enerji=zt("Enerji"),
         bazi=zt("bazı"), guvenlik=zt("Güvenlik"), tehlikeli=zt("Tehlikeli"), buna=zt("Buna"), scram=zt("scram"),
         sistem=zt("Sistem"), operator=zt("operatör"), yani=zt("Yani"), freni=zt("freni"), devami=zt("Devamı"),
         takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["durdurur", "çubuklarda", "nötronlar", "bölünmeler", "dizginler", ("bor", "hafniyum", "kadmiyum"), "yutar",
         "gücünü", "ince", "hızlı", "hızla", "scram", ("kendiliğinden", "elle"), "freni", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na"}, son=END0)

# ----------------------------------------------------------------- kontrol cubugu kumesi (RCCA)
ABS = Mat(srgb((92, 94, 100)), 0.42, 1.0, pat="fircali", scale=1.0)          # paslanmaz kilifli sogurucu cubukcuk
ORUMCEK = Mat(srgb((150, 152, 158)), 0.36, 1.0, pat="fircali", scale=1.0)
HB, HT = 0.07, 0.09
Y_UST = HB + yakit.ROD_L + HT                    # demetin ust basligi ustu (~3,82 m)
CL = yakit.ROD_L * 0.96                          # cubukcuk boyu
GTL = sorted(p for p in yakit.GT if p != (8, 8))  # 24 kilavuz tup (orta: olcum tupu)
RODLET = ("rodlet_hi", lambda: m_cyl(32)) if Q2 else CYL


def kume(S, T, ins, lod=0, mat=ABS):
    """ins 0: tamamen disarida (cubukcuklar demetin ustunde), 1: tamamen iceride. T: demetin alt merkezi."""
    off = -8 * yakit.PITCH
    yb = Y_UST - ins * CL * 0.985 + 0.02            # cubukcuk alt ucu
    yh = yb + CL                                     # orumcek baslik
    if lod >= 1:                                     # uzak gorunum: baslik + birkac cubukcuk
        S.add(CYL, T @ TRS((0, yh + 0.08, 0), s=(0.03, 0.16, 0.03)), ORUMCEK)
        for (i, j) in GTL[::3]:
            x, z = off + i * yakit.PITCH, off + j * yakit.PITCH
            if yh > Y_UST + 0.02:
                L = yh - max(yb, Y_UST)
                S.add(CYL_LO, T @ TRS((x, max(yb, Y_UST) + L / 2, z), s=(0.0045, L, 0.0045)), mat)
        return
    for (i, j) in GTL:
        x, z = off + i * yakit.PITCH, off + j * yakit.PITCH
        y0 = max(yb, Y_UST - 0.05)                   # kilavuz tupun icinde kalan kisim cizilmez
        L = yh - y0
        if L > 0.002:
            S.add(RODLET, T @ TRS((x, y0 + L / 2, z), s=(0.0043, L, 0.0043)), mat)
        # ust tutucu (cubukcugun basligi)
        S.add(CYL, T @ TRS((x, yh + 0.012, z), s=(0.0052, 0.024, 0.0052)), ORUMCEK)
        # kanat: merkezden cubukcuga ince plaka
        d = math.hypot(x, z)
        if d > 0.01:
            a = math.atan2(z, x)
            S.add(BOX, T @ TRS((x / 2, yh + 0.035, z / 2), ry(-a), (d, 0.03, 0.0026)), ORUMCEK)
    S.add(CYL, T @ TRS((0, yh + 0.05, 0), s=(0.024, 0.12, 0.024)), ORUMCEK)          # orumcek gobegi
    S.add(CYL, T @ TRS((0, yh + 0.2, 0), s=(0.012, 0.22, 0.012)), ORUMCEK)          # tahrik mili baglantisi


def komsu(S, T):
    """komsu demet (arka plan): ust baslik, baski yaylari, kilavuz tup uclari ve kisa cubuk uclari. Cubuk ormaninin
    tamami MSAA kenarlari yuzunden llvmpipe'ta kare basina ~10 sn ekliyordu; su ici sis altta zaten kapatir."""
    off = -8 * yakit.PITCH
    S.add(BOX, T @ TRS((0, HB + yakit.ROD_L + HT / 2, 0), s=(yakit.ASSY, HT, yakit.ASSY)),
          yakit.PASLANMAZ.but(pat="kafes", scale=1 / yakit.ASSY))
    for (i, j) in yakit.GT:
        x, z = off + i * yakit.PITCH, off + j * yakit.PITCH
        S.add(CYL_LO, T @ TRS((x, HB + yakit.ROD_L + HT + 0.004, z), s=(0.0061, 0.008, 0.0061)), yakit.PASLANMAZ)
    for sx, sz in ((-1, -1), (1, 1), (-1, 1), (1, -1)):
        S.add(BOX, T @ TRS((sx * yakit.ASSY * 0.36, HB + yakit.ROD_L + HT + 0.015, sz * yakit.ASSY * 0.36), s=(0.03, 0.03, 0.03)),
              yakit.PASLANMAZ)
    S.add(BOX, T @ TRS((0, HB + yakit.ROD_L - 0.35, 0), s=(yakit.ASSY * 0.985, 0.7, yakit.ASSY * 0.985)),
          yakit.ZIRK.but(pat="kafes", scale=1 / yakit.PITCH, rough=0.5))


def cubuk_sahne(t, cam, ins, notron=1.0, komsu_ins=None, isik=1.0):
    """su alti: ortada tam demet + kontrol cubugu kumesi; komsu demetler (lod -1). Notron isiklari cubuk icerdeyken
    seyrelir (gorsel: cubuk notron yutar)."""
    S = Sahne()
    rk.ortam_su(S, dens=0.9, caus=0.45, cscale=14)
    S.shadow = False
    yakit.assembly(S, np.eye(4))
    kume(S, np.eye(4), ins)
    P = yakit.ASSY + 0.002
    for k, (x, z) in enumerate([(-P, 0), (0, -P), (-P, -P), (P, -P), (P, 0)]):
        komsu(S, TRS((x, 0, z)))
        if komsu_ins is not None and k in (1, 3):
            kume(S, TRS((x, 0, z)), komsu_ins, lod=0)
    rk.su_kabarcik(S, t, (0.05, 3.6, 0.2), 0.4, n=40, size=0.002, speed=0.05)
    dens = notron * (1.0 - 0.85 * clamp01(ins))
    if dens > 0.01:
        rng = np.random.default_rng(5)
        for k in range(int(80 * dens)):
            p0 = rng.uniform([-0.3, 2.6, -0.3], [0.35, 3.8, 0.35])
            ph = (t * rng.uniform(0.3, 0.8) + rng.uniform()) % 1.0
            d = np.array(norm(rng.normal(0, 1, 3)))
            p = p0 + d * ph * 0.06
            S.particle(tuple(p), 0.0035, (0.45, 0.7, 1.0, 0.6 * math.sin(ph * math.pi)), kind=0, add=True)
    S.light((0.4, 4.4, 0.7), 1.2, (0.6, 0.9, 1.0), 3.0 * isik)
    return ciz(S, cam, t)


def ins_scram(t, t0, dur=1.6):
    """t0'da birakilan cubuklarin konumu (yercekimiyle hizlanip sonda yavaslar)."""
    k = clamp01((t - t0) / dur)
    return k * k * (1.6 - 0.6 * k)


def cekirdek_sahne(t, cam, ins_f, isik=1.0):
    """cekirdek ustu genis plan: 193 demet (lod 1, ust baslik), her 3 demetten birinde kontrol cubugu kumesi.
    ins_f(k) -> o kumenin icerilik orani."""
    S = Sahne()
    rk.ortam_su(S, dens=0.35, caus=0.4, cscale=4)
    S.shadow = False
    pos = yakit.core_positions()
    for k, (x, z) in enumerate(pos):
        yakit.assembly(S, TRS((x, 0, z)), lod=1)
    rng = np.random.default_rng(21)
    for k, (x, z) in enumerate(pos):
        if k % 3 == 1:
            kume(S, TRS((x, 0, z)), ins_f(k), lod=1)
    # cekirdek cevresi: celik kabin ici (kesik silindir), zemin plakasi
    S.add(("kab_ic", lambda: m_lathe([(1, 0), (1, 1)], 96)), TRS((0, -0.5, 0), s=(2.2, 6.0, 2.2)),
          yakit.REAKTOR_CELIK.but(rough=0.6))
    S.light((0.0, 5.5, 0.6), 4.0, (0.6, 0.9, 1.0), 4.0 * isik)
    return ciz(S, cam, t)


# ----------------------------------------------------------------- atom olcegi: bor-10 notron yutar
_B10 = {}


def b10():
    if not _B10:
        _B10["c"] = atom.Cekirdek(5, 5, 13)
    return _B10["c"]


SOGURUCU = Mat(srgb((120, 200, 150)), 0.3, 0.0, emi=(0.03, 0.08, 0.05))      # bor cekirdegi (yesil vurgu): kucuk


def yutma_sahne(t, u, cam, t_hit=1.1, n_b=5, yon=(1.0, 0.1, 0.2)):
    """u: olay saati. Ortada bor-10 (5p 5n); soldan gelen notron t_hit'te carpar ve icine gomulur (kisa parilti).
    Cevrede baska bor ve bolunmeyen U-235 cekirdekleri."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.6
    S.bloom_th = 1.2
    B = b10()
    U = atom.get("U235")
    for k, p in enumerate([(-75, 35, -70), (85, -45, -95), (-45, -75, -140), (100, 65, -60)]):
        atom.draw(S, U.P, U.isp, p, rk.NS, R=ry(0.3 * t + k))
    for k, p in enumerate([(40, 40, -40), (-60, -20, -30), (70, -10, 25), (-20, 55, 30)][:n_b - 1]):
        atom.draw(S, B.P, B.isp, p, 1.0, R=ry(0.4 * t + k) @ rx(0.2 * k))
    hit = u >= t_hit
    gl = 0.0
    if hit:
        v = u - t_hit
        gl = 0.25 * math.exp(-v * 3.0)
        if v < 0.4:
            S.particle((0, 0, 0), 4 + 14 * v, (0.6, 1.0, 0.8, 0.25 * (1 - v / 0.4)), kind=0, add=True)
    atom.draw(S, B.P, B.isp, (0, 0, 0), 1.0, R=ry(0.25 * t), glow=gl)
    d = np.array(norm(yon))
    if not hit:
        f = clamp01(u / t_hit)
        pos = -d * (70 * (1 - f)) - d * 2.6
        tr = [-d * (70 * (1 - max(0.0, f - 0.025 * i))) - d * 2.6 for i in range(1, 10)]
        atom.neutron(S, pos, 0.9, glow=1.5, trail=tr)
    else:                                            # yutulan notron: cekirdegin yuzeyinde kalir
        R0 = ry(0.25 * t)
        atom.neutron(S, tuple(R0 @ (-d * 2.4)), 0.95, glow=0.4 + gl)
    atom.dust(S, t, n=90, R=70, a=0.1)
    return ciz(S, cam, t)


def dizgin_sahne(t, u, cam_f):
    """zincir (rk 'alt' modu: kusaklar soner) + kaybolan notronlari yutan bor cekirdekleri."""
    ev, bos = rk.ZN["alt"]
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.6
    S.bloom_th = 1.2
    U = atom.get("U235")
    B = b10()
    rb, cs = rk._frag()
    for p in bos:
        atom.draw(S, U.P, U.isp, tuple(p), rk.NS, R=ry(0.3 * t + p[0]))
    for k, (p, tf, ch, lost) in enumerate(ev):
        for m, dvec in enumerate(lost):              # sogurucu: kayip notronun yolunda
            q = p + dvec * rk.SP * 0.85
            hv = u - (tf + 0.75)
            atom.draw(S, B.P, B.isp, tuple(q), 0.62, R=ry(0.3 * t + m), glow=0.8 * math.exp(-max(0.0, hv) * 3) * (hv > 0))
        if u < tf:
            atom.draw(S, U.P, U.isp, tuple(p), rk.NS, R=ry(0.25 * t + k))
            continue
        v = u - tf
        a = 1.0 - fade(v, 1.0, 1.6)
        if a > 0.02:
            d = np.array(norm((math.sin(k * 2.1), math.cos(k * 1.3), 0.4)))
            g = sm(min(1.0, v / 0.6)) * 9 + v * 2.0
            atom.draw(S, rb.P, rb.isp, tuple(p + d * g), rk.NS, R=ry(k), alpha=a)
            atom.draw(S, cs.P, cs.isp, tuple(p - d * g * 0.8), rk.NS, R=rx(k), alpha=a)
        if v < 0.5:
            S.particle(tuple(p), 6 + 26 * v, (1.0, 0.8, 0.5, 0.55 * (1 - v / 0.5)), kind=0, add=True)
        for j in ch:
            q, tj = ev[j][0], ev[j][1]
            if u < tj:
                f = clamp01(v / max(tj - tf, 1e-3))
                pos = p + (q - p) * f
                tr = [p + (q - p) * max(0.0, f - 0.03 * i) for i in range(1, 10)]
                atom.neutron(S, pos, 0.9, glow=1.4, trail=tr)
        for dvec in lost:                            # yutulana kadar uc
            if v < 0.75:
                ff = v / 0.75
                pos = p + dvec * ff * rk.SP * 0.85
                tr = [p + dvec * max(0.0, ff - 0.04 * i) * rk.SP * 0.85 for i in range(1, 8)]
                atom.neutron(S, pos, 0.9, glow=1.4, trail=tr)
    atom.dust(S, t, n=90, R=70, a=0.1)
    return ciz(S, cam_f(ev, u), t)


def gcam(u, d0, d1, yaw0, dyaw, pitch=0.12, fov=44, tgt=(0, 0, 0), dur=2.6):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    d = d0 + (d1 - d0) * k
    yaw = yaw0 + dyaw * k
    c = np.array(tgt, float)
    eye = c + np.array([math.sin(yaw) * d, math.sin(pitch) * d, math.cos(yaw) * d])
    return Cam(tuple(eye), tuple(c), fov=fov, aperture=0.12)


def ccam(u, e0, e1, g0, g1, fov=40, dur=3.0, ap=0.25):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    e = np.array(e0) * (1 - k) + np.array(e1) * k
    g = np.array(g0) * (1 - k) + np.array(g1) * k
    return Cam(tuple(e), tuple(g), fov=fov, near=0.01, aperture=ap)


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: santral genis
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 480, 30, 40, (0, 40, -60), 50), poz=0.8)


def sh_a2(u, t):        # koruma kabi yakin
    return sk.dis_sahne(t, sk.cam_at((70 - 20 * sm(u / 2.5), 14, 95), (0, 34, 0), 48), poz=0.85)


def sh_c1(u, t):        # "cekirdegin icine kayan cubuklar": kume demetin ustunde, yavasca iner
    ins = 0.05 + 0.25 * sm(u / 3.0)
    return cubuk_sahne(t, ccam(u, (0.62, 4.6, 0.85), (0.55, 4.45, 0.72), (0, 4.0, 0), (0, 3.9, 0), 46), ins)


T_Z = Z["reaktorde"] - 0.6


def sh_z1(u, t):        # her bolunme yeni notronlar
    return rk.zincir_sahne(t, t - T_Z, "denge", lambda ev, uu: rk.zcam(ev, uu, 90, 0.3 + 0.05 * u, 0.1))


def sh_z2(u, t):        # yeni bolunmeler: kritik ustu cig
    return rk.zincir_sahne(t, (t - Z["bu"] + 0.3) * 1.3, "ust", lambda ev, uu: rk.zcam(ev, uu, 150 + 20 * u, 0.6, 0.15, 50, 0.0))


T_C2 = Z["kontrol"] - 0.4


def sh_c2(u, t):        # "kontrol cubuklari zinciri dizginler": bor cekirdekleri kayip notronlari yutar, zincir soner
    return dizgin_sahne(t, t - T_C2, lambda ev, uu: rk.zcam(ev, uu, 130, -0.5 + 0.05 * u, 0.2, 48, 0.4))


def sh_m1(u, t):        # malzemeler: cubukcuklar yakin (kilavuz tuplere giriyor)
    ins = 0.55 + 0.06 * sm(u / 2.2)
    return cubuk_sahne(t, ccam(u, (0.2, 3.98, 0.24), (0.17, 3.93, 0.22), (0.0, 3.82, 0.0), (0.0, 3.8, 0.0), 36, ap=0.35),
                       ins, notron=0.5)


T_Y1 = Z["kadmiyum"] - 0.2


def sh_y1(u, t):        # "notron yutan maddeler": bor-10 notron yutar
    return yutma_sahne(t, t - T_Y1, gcam(u, 38, 30, -0.4, 0.3, 0.15), t_hit=1.4)


T_Y2 = Z["abd"] - 0.1


def sh_y2(u, t):        # NRC: notronu yutar
    return yutma_sahne(t, t - T_Y2, gcam(u, 46, 34, 0.7, 0.25, 0.05), t_hit=Z["yutar"] - T_Y2 + 0.2, yon=(0.9, -0.3, -0.3))


T_D = Z["yutar"] + 0.7


def sh_d1(u, t):        # yeni bolunmeleri onler: zincir soner
    return dizgin_sahne(t, t - T_D, lambda ev, uu: rk.zcam(ev, uu, 150, 0.2 + 0.05 * u, 0.25, 48, 0.4))


def sh_p1(u, t):        # "cekirdege girip cikar": kume yukari
    ins = 0.6 - 0.35 * sm(u / 1.8)
    return cubuk_sahne(t, ccam(u, (0.75, 4.2, 0.55), (0.7, 4.25, 0.5), (0, 3.95, 0), (0, 4.0, 0), 44), ins)


def sh_p2(u, t):        # "gucunu ayarlar": kume asagi, yan aci
    ins = 0.25 + 0.3 * sm(u / 1.6)
    return cubuk_sahne(t, ccam(u, (-0.55, 4.35, 0.7), (-0.5, 4.3, 0.66), (0, 3.95, 0), (0, 3.92, 0), 44), ins)


def ince(k, t):         # ayar cubuklari: farkli yuksekliklerde, yavas kucuk hareket
    return 0.35 + 0.25 * math.sin(k * 1.7) + 0.04 * math.sin(t * 0.9 + k)


def sh_e1(u, t):        # DOE: cekirdek ustu genis
    cam = ccam(u, (3.2, 7.6, 3.6), (2.9, 7.3, 3.2), (0, 3.8, 0), (0, 3.8, 0), 42, ap=0.05)
    return cekirdek_sahne(t, cam, lambda k: ince(k, t))


def sh_e2(u, t):        # "bazi cubuklar ince ayar": tek kume biraz oynar
    ins = 0.4 + 0.08 * math.sin(u * 2.2)
    return cubuk_sahne(t, ccam(u, (-0.62, 4.55, 0.8), (-0.56, 4.45, 0.74), (0, 3.95, 0), (0, 3.9, 0), 46), ins,
                       komsu_ins=0.2)


def sh_g1(u, t):        # guvenlik cubuklari: disarida, hazir (cekirdek ustu, alcak)
    cam = ccam(u, (-2.6, 5.6, 2.9), (-2.4, 5.4, 2.7), (0, 4.2, 0), (0, 4.2, 0), 46, ap=0.05)
    return cekirdek_sahne(t, cam, lambda k: 0.02 if k % 2 else ince(k, t))


def sh_g2(u, t):
    return cubuk_sahne(t, ccam(u, (0.3, 5.3, 0.9), (0.28, 5.2, 0.82), (0, 4.4, 0), (0, 4.35, 0), 50), 0.02,
                       komsu_ins=0.02)


T_S = Z["tehlikeli"] + 1.15                      # cubuklarin birakildigi an ("hizla")


def sh_s1(u, t):        # tehlikeli durum: cubuklar disarida, sonra birakilir
    ins = 0.02 + 0.98 * ins_scram(t, T_S)
    return cubuk_sahne(t, ccam(u, (0.85, 4.9, 0.95), (0.8, 4.8, 0.9), (0, 4.1, 0), (0, 3.95, 0), 48), ins,
                       komsu_ins=ins)


def sh_s2(u, t):        # skram: genis, butun kumeler iner
    cam = ccam(u, (2.6, 6.3, -3.0), (2.4, 6.1, -2.8), (0, 3.9, 0), (0, 3.9, 0), 44, ap=0.05)
    return cekirdek_sahne(t, cam, lambda k: 0.02 + 0.98 * ins_scram(t, T_S + 0.05 * (k % 5)), isik=0.9)


def sh_s3(u, t):        # skram tamam: yakin, cubuklar iceride, notron yok
    return cubuk_sahne(t, ccam(u, (0.35, 4.05, 0.42), (0.33, 4.0, 0.4), (0, 3.85, 0), (0, 3.83, 0), 40), 1.0,
                       komsu_ins=1.0, notron=0.4)


def sh_o1(u, t):        # "sistem kendiliginden": santral, kabin
    return sk.dis_sahne(t, sk.orbit(u, -0.4, 0.06, 260, 245, 70, 76, (0, 40, 0), 34), poz=0.9)


def sh_o2(u, t):        # "operator elle": koruma kabi alcak
    return sk.dis_sahne(t, sk.cam_at((-60 + 15 * sm(u / 2.5), 6, 110), (0, 30, 0), 52), poz=0.85)


T_F = Z["yani"] - 0.3


def sh_f1(u, t):        # "reaktorun freni": bor notron yutar, yakin
    return yutma_sahne(t, t - T_F, gcam(u, 34, 28, 1.3, 0.25, 0.2), t_hit=Z["freni"] - T_F + 0.9, yon=(-0.8, 0.2, 0.4))


def sh_f2(u, t):        # kume iceride, demet yan bakis
    return cubuk_sahne(t, ccam(u, (0.9, 3.5, 0.4), (0.85, 3.6, 0.38), (0, 3.85, 0), (0, 3.86, 0), 40), 1.0,
                       komsu_ins=1.0, notron=0.3)


def sh_son1(u, t):      # son kart arka plani (karartilir): notron yutan bor cekirdegi
    return yutma_sahne(t, t - END0, gcam(u, 40, 34, 0.2, 0.25, 0.2), t_hit=1.2, yon=(0.7, 0.3, -0.5))


def sh_son2(u, t):
    return dizgin_sahne(t, t - END0 - 2.6, lambda ev, uu: rk.zcam(ev, uu, 160, 1.0 + 0.05 * u, 0.3, 48, 0.4))


def sh_son3(u, t):
    return yutma_sahne(t, t - END0 - 5.2, gcam(u, 46, 40, -1.0, 0.2, 0.1), t_hit=1.0, yon=(-0.6, -0.2, 0.7))


SHOTS = [(-1.0, sh_a1), (Z["cevap"] - 0.1, sh_a2), (Z["cekirdegin"] - 0.1, sh_c1), (Z["reaktorde"] - 0.1, sh_z1),
         (Z["bu"] - 0.1, sh_z2), (Z["kontrol"] - 0.1, sh_c2), (Z["iclerinde"] - 0.1, sh_m1), (T_Y1, sh_y1),
         (T_Y2, sh_y2), (Z["yutar"] + 0.5, sh_d1), (Z["cubuklar"] - 0.1, sh_p1), (Z["cubuklar"] + 1.75, sh_p2),
         (Z["enerji"] - 0.1, sh_e1), (Z["bazi"] - 0.1, sh_e2), (Z["guvenlik"] - 0.1, sh_g1),
         (Z["guvenlik"] + 1.5, sh_g2), (Z["tehlikeli"] - 0.1, sh_s1), (T_S + 0.55, sh_s2), (Z["buna"] + 0.3, sh_s3),
         (Z["sistem"] - 0.1, sh_o1), (Z["operator"] - 0.1, sh_o2), (T_F, sh_f1), (Z["freni"] + 1.4, sh_f2),
         (END0, sh_son1), (END0 + 2.6, sh_son2), (END0 + 5.2, sh_son3)]


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
def win2(t, a, b, ri, ro):
    """ayri giris/cikis sureli pencere (parlak kartlarin yavas gecisi: 0,5 sn'de sicrama < %20)."""
    return fade(t, a, a + ri) * (1 - fade(t, b - ro, b))


def yazilar(img, t):
    a = 1.0 - fade(t, Z["cevap"] - 0.3, Z["cevap"])
    lines(img, [("REAKTÖRÜ BİR ANDA", WHITE), ("NE DURDURUR?", AMBER)], 430, a, 92)
    lines(img, [("ÇEKİRDEĞE KAYAN", WHITE), ("ÇUBUKLAR", CYAN)], 430, win(t, Z["cevap"] + 0.4, Z["reaktorde"] - 0.1, 0.25), 90)
    lines(img, [("HER BÖLÜNME", WHITE), ("YENİ NÖTRONLAR DOĞURUR", AMBER)], 430,
          win(t, Z["reaktorde"] + 0.1, Z["bu"] - 0.1, 0.25), 74)
    cardl(img, ["Her nötron", "yeni bölünme başlatır"], 540, 520, win2(t, Z["bu"] + 0.2, Z["kontrol"] - 0.1, 0.7, 0.25), 60, amber=True)
    lines(img, [("KONTROL ÇUBUKLARI", CYAN), ("ZİNCİRİ DİZGİNLER", WHITE)], 430,
          win(t, Z["kontrol"] + 0.1, Z["iclerinde"] - 0.1, 0.25), 80)
    label(img, "NÖTRON YUTAN MADDELER", 540, 380, win(t, Z["iclerinde"] + 0.1, Z["abd"] - 0.1, 0.25), 58, WHITE, F_XB)
    for i, (w, k) in enumerate((("Bor", "bor"), ("Hafniyum", "hafniyum"), ("Kadmiyum", "kadmiyum"))):
        cardl(img, [w], 540, 490 + i * 112, win(t, Z[k] - 0.1, Z["abd"] - 0.1, 0.2), 58, amber=(i % 2 == 1))
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["abd"], Z["cubuklar"] - 0.1, 0.3, 0.8), 50)
    cardl(img, ["Nötronu yutar,", "yeni bölünmeyi önler"], 540, 560, win2(t, Z["yutar"] - 0.1, Z["cubuklar"] - 0.1, 0.3, 0.8), 58)
    lines(img, [("ÇEKİRDEĞE GİRER, ÇIKAR", WHITE), ("GÜÇ AYARLANIR", AMBER)], 430,
          win(t, Z["cubuklar"] + 0.1, Z["enerji"] - 0.1, 0.25), 76)
    label(img, "ABD ENERJİ BAKANLIĞI (DOE)", 540, 380, win(t, Z["enerji"], Z["guvenlik"] - 0.1, 0.3), 46, CYAN, F_B)
    label(img, "EL KİTABI", 540, 440, win(t, Z["enerji"] + 0.2, Z["guvenlik"] - 0.1, 0.3), 40, MUTED, F_B)
    cardl(img, ["Ayar çubukları:", "ince ayar"], 540, 590, win(t, Z["bazi"], Z["guvenlik"] - 0.1, 0.3), 60)
    cardl(img, ["Güvenlik çubukları:", "çok hızlı durdurma"], 540, 500, win(t, Z["guvenlik"] + 0.1, Z["tehlikeli"] - 0.1, 0.3),
          60, amber=True)
    lines(img, [("TEHLİKELİ DURUMDA", WHITE), ("HIZLA İÇERİ", AMBER)], 430, win(t, Z["tehlikeli"] + 0.1, Z["buna"] - 0.05, 0.25), 86)
    stamp(img, "SCRAM", 540, 560, fade(t, Z["scram"] - 0.15, Z["scram"] + 0.1) * (1 - fade(t, Z["sistem"] - 0.3, Z["sistem"] - 0.05)),
          AMBER, 120, pop=0.3 * (1 - fade(t, Z["scram"] - 0.15, Z["scram"] + 0.3)))
    lines(img, [("OTOMATİK", CYAN)], 430, win(t, Z["sistem"] + 0.2, Z["yani"] - 0.1, 0.25), 100)
    lines(img, [("YA DA ELLE", AMBER)], 550, win(t, Z["operator"], Z["yani"] - 0.1, 0.25), 100)
    lines(img, [("REAKTÖRÜN FRENİ:", WHITE), ("NÖTRON YUTAN ÇUBUK", AMBER)], 430, win(t, Z["yani"] + 0.1, END0, 0.25), 80)


def kapanis(img, t):
    ec = clamp01((t - END0) / 3.0)          # yavas karartma (0,5 sn'de parlaklik sicramasi < %20)
    if ec <= 0:
        return img
    dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
    img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
    if NOTXT:
        return img
    label(img, "KAYNAKLAR", 540, 470, fade(t, END0 + 0.1, END0 + 0.6), 50, CYAN, F_B)
    rows = ["ABD Nükleer Düzenleme Kurulu (NRC),", "Glossary: Control rod, Scram", "ABD Enerji Bakanlığı (DOE),",
            "DOE-HDBK-1019/2-93: Control Rods"]
    for i, r in enumerate(rows):
        label(img, r, 540, 560 + i * 58, fade(t, END0 + 0.2 + 0.1 * i, END0 + 0.8 + 0.1 * i), 38,
              WHITE if i % 2 == 0 else MUTED, F_SB if i % 2 == 0 else F_M, 990)
    k = fade(t, Z["takip"] - 0.3, Z["takip"] + 0.1)
    pulse = 1.0 + 0.04 * math.sin(max(0.0, t - Z["takip"]) * 4.0)
    blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1040,
         op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
    label(img, "DEVAMI KANALDA · BÖLÜM %d" % BOLUM, 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 52, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [109.6, 109.1, 109.0, 107.9, 107.9, 101.9, 95.4, 89.4, 85.5, 75.0, 65.8, 61.6, 57.7, 54.1, 54.0, 52.1, 54.8, 52.0, 55.3, 53.8, 51.0, 51.3, 53.4, 54.0, 51.4, 53.8, 61.3, 56.6, 58.6, 53.3, 48.7, 42.7, 40.4, 42.4, 48.4, 52.1, 53.7, 56.8, 55.2, 55.3, 51.3, 50.6, 51.0, 51.3, 51.6, 51.9, 52.0, 52.2, 54.6, 52.8, 55.2, 55.0, 52.1, 45.7, 42.8, 42.4, 42.2, 42.1, 42.0, 43.4, 49.5, 50.0, 49.7, 49.3, 43.3, 43.3, 43.4, 43.3, 40.0, 39.4, 38.4, 43.7, 44.2, 44.3, 43.7, 43.7, 44.5, 47.4, 49.6, 54.5, 61.0, 61.0, 63.8, 72.8, 83.0, 88.5, 94.2, 94.2, 94.2, 94.2, 90.8, 85.1, 74.7, 65.5, 61.5, 57.6, 53.9, 54.4, 47.7, 47.3, 51.7, 48.9, 46.5, 48.4, 44.4, 40.4, 38.2, 37.8, 37.7, 37.3, 37.5, 36.4, 36.7, 37.8, 36.8]   # 2026-11-29 ham olcum (NORM=0 olc, son plan duzeni)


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
    """parlama: yazisiz karelerde >=245 piksel orani ve 0,5 sn arayla ortalama parlaklik sicramasi.
    OLC_ALT=1 (varsayilan) hizli olcum: kare basina 1 alt ornek (parlaklik ayni, yalniz kenar yumusatma yok)."""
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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/k1"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_kontrol_cubugu_3d", frame, NFRAMES, NAME)
