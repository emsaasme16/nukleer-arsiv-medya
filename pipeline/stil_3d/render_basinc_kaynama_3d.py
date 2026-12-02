#!/usr/bin/env python3
"""Gercekci 3D Short: Reaktorun suyu 300 dereceyi gecer ama neden kaynamaz? (reaktor-suyu-neden-kaynamaz.mp4),
1080x1920, KALITE=2 (60 fps). 2026-12-02 gunluk Shorts gorevi; izleyici onerisi 1 (Instagram, basinc sorusu).

Ses: $WORK/mix.wav (../uzun_3d/sesler.py, TAIL=1.6). Zamanlar bagimsiz transkriptin kelime zamanlarindan (+1,0 sn):
metinler/reaktor-suyu-neden-kaynamaz.words.json (kapanis V2 kaydindan eklendi; kelime zamanlari +-0,05 sn).
Kaynaklar:
- ABD NRC, Reactor Concepts Manual, bolum 1 "Nuclear Power for Electrical Generation": "The pressurizer keeps the
  water that is flowing through the reactor vessel under very high pressure (more than 2,200 pounds per square inch)
  to prevent it from boiling, even at operating temperatures of more than 600EF." (600 F = 315,6 C; 2.200 psi = 151,7 bar)
- Ayni el kitabi, bolum 4 "Pressurized Water Reactor Systems", s. 4-17: "The pressurizer operates with a mixture of
  steam and water in equilibrium." "if pressure starts to increase above the desired setpoint, the spray line will
  allow relatively cold water ... to be sprayed into the steam space. The cold water will condense the steam into
  water, which will reduce pressure" "If pressure starts to decrease, the electrical heaters will be energized to boil
  more water into steam, and therefore increase pressure."
Gorsel: koruma kabi icinde reaktor kabi ve borular (render_bariyer_3d.kab_sahne) + yeni basinclandirici (uzun dik tank,
yarim kuresel basliklar, alttan ElEKTRIKLI ISITICI cubuklari, tepede puskurtme nozulu, kesitli gorunumde altta su ustte
buhar), atom olceginde sicak ama sikisik su molekulleri ve ustten bastiran basinc, su alti demet, santral dis plani.
Kullanim: WORK=/tmp/rsk KALITE=2 FPS=60 python3 render_basinc_kaynama_3d.py still 0 3 6 ... | render | olc
"""
import os
from dikey_kit import *
import render_sogutma_kulesi_3d as sk
import render_reaktor_kritik_3d as rk
import render_kontrol_cubugu_3d as kc
import render_bariyer_3d as bk
import kontrol
from altyazi_kelime import Altyazi

NAME = "reaktor-suyu-neden-kaynamaz"
TOTAL = float(os.environ.get("TOTAL_SN", "49.1"))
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


Z = dict(ama=zt("ama"), neden=zt("Neden"), burasi=zt("Burası"), su=zt("Su", 3), sirri=zt("Sırrı"), basinc=zt("basınç"),
         amerikan=zt("Amerikan"), inc=zt("inç"), libre=zt("2200"), yani=zt("Yani"), bar=zt("150"), bu=zt("Bu", 3),
         kaynamaz=zt("kaynamaz"), basinci=zt("Basıncı"), tank=zt("tank"), icinde=zt("İçinde"), dusers=zt("düşerse"),
         isitici=zt("ısıtıcılar"), biraz=zt("Biraz"), yukselir=zt("yükselir"), artarsa=zt("artarsa"),
         tepeden=zt("tepeden"), buhar2=zt("Buhar", 2), duser=zt("düşer"), yani2=zt("Yani", 2), ustundeki=zt("üstündeki"),
         devami=zt("Devamı") - 0.05, takip=zt("Takip"))
END0 = Z["devami"] - 0.15

VURGU = ["kaynamıyor", "", "basınçlı", "ısıyı", "basınç", "2.200", "150", "kaynamaz", "basınçlandırıcı", "dengede",
         "ısıtıcılar", "yükselir", "püskürtülür", "düşer", "basınç", "kanalda", "takip"]
AY = Altyazi(WORDS, O, VURGU, {("Kuruluna",): "Kurulu'na", ("2200",): "2.200", ("300", "santigrat", "dereceyi"): "300 °C'yi"},
             son=END0)

# ----------------------------------------------------------------- basinclandirici (koruma kabi ici)
PZ = np.array((-12.5, 0.0, 1.5))       # taban merkezi (yer y=-2.65)
PZ_R = 1.3
PZ_Y0, PZ_Y1 = -0.6, 11.5              # silindir govde
W_LVL = 6.2                            # su seviyesi (alt %55'i su)
KAB_CELIK = yakit.REAKTOR_CELIK.but(rough=0.7)
IC_CELIK = Mat(srgb((150, 146, 140)), 0.6, 0.85, pat="fircali", scale=0.6)
KESIT_Y = Mat(srgb((170, 168, 164)), 0.55, 0.9)
SU = Mat(srgb((18, 70, 110)), 0.5, 0.0, pat="su", scale=2.0, alpha=0.45)
SU_YUZ = Mat(srgb((40, 110, 150)), 0.6, 0.0, pat="su", scale=1.5, alpha=0.7)
YALITIM = Mat(srgb((200, 202, 205)), 0.8, 0.2, pat="boya", scale=0.4)


def m_lathe_arc(profile, a0, a1, seg=40, flip=False):
    pr = np.asarray(profile, float)
    n = len(pr)
    nr = np.zeros((n, 2))
    for i in range(n):
        d = pr[min(i + 1, n - 1)] - pr[max(i - 1, 0)]
        nn = np.array([d[1], -d[0]])
        nr[i] = nn / (np.linalg.norm(nn) + 1e-12) * (-1 if flip else 1)
    tris = []
    for j in range(seg):
        b0 = a0 + (a1 - a0) * j / seg
        b1 = a0 + (a1 - a0) * (j + 1) / seg
        for i in range(n - 1):
            q = []
            for (ii, aa) in ((i, b0), (i, b1), (i + 1, b1), (i + 1, b0)):
                r, y = pr[ii]
                c, s = math.cos(aa), math.sin(aa)
                q.append((r * c, y, r * s, nr[ii][0] * c, nr[ii][1], nr[ii][0] * s))
            order = (0, 1, 2, 0, 2, 3) if flip else (0, 2, 1, 0, 3, 2)
            for k in order:
                tris.append(q[k])
    return np.array(tris, np.float32)


def _bas(R, ust, n=14):
    """yarim kure basligi profili (r, y); ust: yukari bakan."""
    out = []
    for i in range(n + 1):
        f = (i / n) * math.pi / 2
        if ust:
            out.append((R * math.cos(f), R * math.sin(f)))
        else:
            out.append((R * math.sin(f), -R * math.cos(f)))
    return out


# kesit penceresi kameraya (+z) bakar: a in (A0, A1) disi acik
A0, A1 = math.radians(130), math.radians(410)
TH = 0.12


def _mesh(key, fn):
    return (key, fn)


def basinclandirici(S, t, kesit=0.0, isitici=0.0, puskurt=0.0, buhar_k=1.0, kabarcik=0.0, su_dalga=0.0):
    """kesit 0: kapali, yalitimli dis govde; 1: on pencere acik, altta su ustte buhar gorunur.
    isitici: alttaki elektrikli isiticilarin kizarmasi; puskurt: tepedeki nozuldan soguk su; kabarcik: isiticidan
    yukselen buhar kabarciklari; buhar_k: buhar boslugundaki buhar yogunlugu."""
    T0 = TRS(tuple(PZ))
    L = PZ_Y1 - PZ_Y0
    R, Ri = PZ_R, PZ_R - TH
    if kesit <= 0:
        S.add(CYL, T0 @ TRS((0, (PZ_Y0 + PZ_Y1) / 2, 0), s=(R, L, R)), YALITIM)
        S.add(SPH, T0 @ TRS((0, PZ_Y1, 0), s=R), YALITIM)
        S.add(SPH, T0 @ TRS((0, PZ_Y0, 0), s=R), KAB_CELIK)
        for k in range(7):                                   # yalitim bantlari
            S.add(CYL, T0 @ TRS((0, PZ_Y0 + 0.8 + k * 1.6, 0), s=(R + 0.02, 0.06, R + 0.02)), KAB_CELIK)
    else:
        S.add(_mesh("pz_govde", lambda: yakit.m_arc_tube(R, Ri, A0, A1, 64)), T0 @ TRS((0, (PZ_Y0 + PZ_Y1) / 2, 0), s=(1, L, 1)), KAB_CELIK)
        S.add(_mesh("pz_ust_d", lambda: m_lathe_arc(_bas(R, True), A0, A1)), T0 @ TRS((0, PZ_Y1, 0)), KAB_CELIK)
        S.add(_mesh("pz_ust_i", lambda: m_lathe_arc(_bas(Ri, True), A0, A1, flip=True)), T0 @ TRS((0, PZ_Y1, 0)), IC_CELIK)
        S.add(_mesh("pz_alt_d", lambda: m_lathe_arc(_bas(R, False), A0, A1)), T0 @ TRS((0, PZ_Y0, 0)), KAB_CELIK)
        S.add(_mesh("pz_alt_i", lambda: m_lathe_arc(_bas(Ri, False), A0, A1, flip=True)), T0 @ TRS((0, PZ_Y0, 0)), IC_CELIK)
        # su hacmi (govde ici, seviyeye kadar) ve yuzey
        lv = W_LVL + 0.06 * math.sin(t * 2.1) * (1 + su_dalga)
        hw = lv - PZ_Y0
        S.add(_mesh("pz_su", lambda: m_lathe_arc([(Ri - 0.02, -0.5), (Ri - 0.02, 0.5)], A0, A1, 48, flip=True)),
              T0 @ TRS((0, PZ_Y0 + hw / 2, 0), s=(1, hw, 1)), SU)
        S.add(_mesh("pz_suyuz", lambda: m_lathe_arc([(0.0, 0.0), (Ri - 0.03, 0.0)], A0, A1, 48)), T0 @ TRS((0, lv, 0)), SU_YUZ)
        S.add(_mesh("pz_sualt", lambda: m_lathe_arc(_bas(Ri - 0.03, False), A0, A1, flip=True)), T0 @ TRS((0, PZ_Y0, 0)), SU)
        # elektrikli isiticilar: alt basliktan yukari uzanan cubuklar
        hm = Mat(srgb((110, 104, 98)), 0.85, 0.3, emi=(1.5 * isitici, 0.42 * isitici, 0.07 * isitici))
        rng = np.random.default_rng(5)
        for i in range(19):
            a = i * 2.39996
            rr = 0.95 * math.sqrt((i + 0.5) / 19)
            x, z = rr * math.cos(a), rr * math.sin(a)
            S.add(CYL_LO, T0 @ TRS((x, PZ_Y0 + 0.4, z), s=(0.045, 2.6, 0.045)), hm)
            if kabarcik > 0:                                  # isiticidan yukselen kabarciklar
                for k in range(5):
                    ph = rng.uniform()
                    yy = ((t * 0.9 + ph) % 1.0)
                    py = PZ_Y0 + 1.7 + yy * (lv - PZ_Y0 - 1.6)
                    S.particle(tuple(PZ + (x + 0.05 * math.sin(t * 5 + k + i), py, z)), 0.07 + 0.06 * yy,
                               (0.85, 0.93, 1.0, 0.5 * kabarcik), kind=2)
        if isitici > 0.05:
            S.light(tuple(PZ + (0, PZ_Y0 + 1.0, 0.4)), 4.0, (1.0, 0.45, 0.15), 1.4 * isitici)
        # puskurtme nozulu ve hatti
        S.add(CYL, T0 @ TRS((0, PZ_Y1 + R - 0.15, 0), s=(0.16, 0.5, 0.16)), IC_CELIK)
        S.add(SPH, T0 @ TRS((0, PZ_Y1 + R - 0.45, 0), s=0.2), IC_CELIK)
        if puskurt > 0:                                       # koni seklinde dusen soguk su damlalari
            rng2 = np.random.default_rng(9)
            for k in range(140):
                ph = rng2.uniform()
                ang = rng2.uniform(0, 6.283)
                sp = rng2.uniform(0.2, 1.0)
                f = (t * 0.8 + ph) % 1.0
                yy = PZ_Y1 + R - 0.6 - f * (PZ_Y1 + R - 0.6 - lv)
                rr = min(Ri - 0.1, 0.1 + f * 1.6 * sp)
                S.particle(tuple(PZ + (rr * math.cos(ang), yy, rr * math.sin(ang))), 0.035,
                           (0.6, 0.8, 1.0, 1.0 * puskurt * (1 - f * 0.3)), kind=0)
        # buhar boslugu: yumusak, yavas donen buhar
        if buhar_k > 0:
            rng3 = np.random.default_rng(13)
            for k in range(70):
                a = rng3.uniform(0, 6.283)
                rr = rng3.uniform(0, Ri - 0.25)
                yy = rng3.uniform(lv + 0.3, PZ_Y1 + 0.6)
                a += t * 0.15
                S.particle(tuple(PZ + (rr * math.cos(a), yy + 0.15 * math.sin(t + k), rr * math.sin(a))),
                           0.9, (0.85, 0.88, 0.9, 0.10 * buhar_k), kind=1, seed=k * 1.7)
        S.light(tuple(PZ + (0, 8.5, 0.6)), 5.0, (0.95, 0.97, 1.0), 0.9)
        S.light(tuple(PZ + (0, 3.0, 0.6)), 5.0, (0.6, 0.85, 1.0), 0.8)
    # destek eteği ve dalgalanma hatti (surge line) reaktor bacagina
    S.add(CYL, T0 @ TRS((0, PZ_Y0 - R - 0.5, 0), s=(R * 0.8, 1.6, R * 0.8)), KAB_CELIK)
    yol = [PZ + (0, PZ_Y0 - R, 0), PZ + (0, -2.0, 0), PZ + (0.0, -2.1, 0.3), (-7.6, -2.1, 4.6), (-7.6, 0.0, 6.5),
           (-7.6, 5.5, 7.5)]
    S.add(_mesh("pz_surge", lambda: m_tube(np.array([np.array(p, float) for p in yol]), 0.17, 12)), np.eye(4), bk.BORU)
    # puskurtme hatti: tepeden asagi, duvar tarafinda
    yol2 = [PZ + (0, PZ_Y1 + R + 0.3, 0), PZ + (0, PZ_Y1 + R + 0.9, -0.2), PZ + (0, PZ_Y1 + R + 0.9, -1.9),
            PZ + (0, -1.5, -1.9)]
    S.add(_mesh("pz_sprayline", lambda: m_tube(np.array([np.array(p, float) for p in yol2]), 0.09, 10)), np.eye(4), bk.BORU)
    # etrafindaki beton bolme (arka) ve sahanlik
    S.add(BOX, TRS(tuple(PZ + (0, 5, -2.9)), s=(6.5, 18, 0.6)), Mat(srgb((92, 94, 96)), 0.93, 0.0, pat="beton", scale=0.3))
    S.add(BOX, TRS(tuple(PZ + (2.6, 4.0, 0)), s=(1.6, 0.15, 3.2)), santral_kafes())
    for k in range(3):
        S.add(BOX, TRS(tuple(PZ + (3.35, 4.55, -1.4 + k * 1.4)), s=(0.05, 1.1, 0.05)), bk.santral_celik())
    S.add(BOX, TRS(tuple(PZ + (3.35, 5.05, 0)), s=(0.05, 0.05, 3.2)), bk.santral_celik())


def santral_kafes():
    return Mat(srgb((120, 118, 112)), 0.85, 0.5, pat="kafes", scale=1.0)


def pz_sahne(t, cam, **kw):
    """koruma kabi ici: reaktor kabi + borular (bk.kab_sahne ile ayni ortam) + basinclandirici."""
    S = Sahne()
    ic_mekan(S, warm=False)
    S.bg = (0.012, 0.016, 0.022)
    S.sun_dir = norm((-0.5, 0.65, 0.55))
    S.sun_col = (1.0, 1.0, 1.05)
    S.amb, S.env = 0.32, 0.25
    S.exposure = kw.pop("poz", 0.75)
    S.shadow_box = ((-6, 5, 0), 16.0)
    if kw.pop("kab", True):
        bk.mat_kap(S, TRS((0, 0, 0)), cut=0.0, head=True)
        kontrol.kalkan(S, np.eye(4), cut=0.6, ri=3.4, ro=5.2, h=9.5, y0=-2.6)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            d = np.array([math.cos(a), 0.0, math.sin(a)])
            r0, L = 2.42 + 1.25, 7.0
            c = d * (r0 + L / 2) + np.array([0, 7.6, 0])
            S.add(CYL, TRS(tuple(c), ry(-a) @ rz(math.pi / 2), (0.42, L, 0.42)), bk.BORU)
            e = d * (r0 + L) + np.array([0, 7.6, 0])
            S.add(SPH, TRS(tuple(e), s=0.5), bk.BORU)
            S.add(CYL, TRS(tuple(e - np.array([0, 4.0, 0])), s=(0.42, 8.0, 0.42)), bk.BORU)
    basinclandirici(S, t, **kw)
    S.add(BOX, TRS((0, -2.65, 0), s=(60, 0.1, 60)), ZEMIN_MAT)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        S.add(BOX, TRS((math.cos(a) * 22, 15, math.sin(a) * 22), ry(-a + math.pi / 2), (24, 40, 0.8)),
              Mat(srgb((96, 98, 100)), 0.92, 0.0, pat="beton", scale=0.3))
    for k in range(8):
        a = k * math.pi / 4
        p = (math.cos(a) * 12, 20, math.sin(a) * 12)
        S.add(SPH, TRS(p, s=0.25), Mat((0.9, 0.9, 0.85), 0.5, emi=(3.0, 2.9, 2.6)))
        S.light(p, 16.0, (1.0, 0.97, 0.9), 0.75)
    return ciz(S, cam, t)


kcam = bk.kcam


# ----------------------------------------------------------------- atom olcegi: sicak, sikisik su ve basinc
_rng = np.random.default_rng(21)
MOLS = [(np.array([_rng.uniform(-11, 11), _rng.uniform(-14, 9.5), _rng.uniform(-8, 5)]),
         ry(_rng.uniform(0, 6.28)) @ rx(_rng.uniform(0, 6.28)), _rng.uniform(0, 6.28, 3)) for _ in range(60)]
ANG = math.radians(104.5) / 2


def mol_sahne(t, cam, heat=1.0, piston=0.0, kacis=0.0):
    """sicak su molekulleri sik dizili, hizli titresir. kacis: yuzeydeki molekuller yukari firlar (piston yoksa
    uzaklasir); piston: ustte celik plaka bastirir, firlayan molekuller geri doner."""
    S = Sahne()
    atom_ortami(S)
    S.bg = (0.022, 0.04, 0.085)
    S.amb = 1.3
    S.bloom = 0.55
    S.bloom_th = 1.3
    O_ = Mat(srgb((205, 62, 58)), 0.35, emi=(0.05 + 0.2 * heat, 0.01 + 0.05 * heat, 0.01))
    H_ = Mat(srgb((228, 230, 236)), 0.35, emi=(0.035 + 0.08 * heat, 0.035 + 0.05 * heat, 0.045))
    amp = 0.12 + 0.3 * heat
    w = 1.6 + 2.6 * heat
    for i, (c, R, ph) in enumerate(MOLS):
        jit = np.array([math.sin(t * w + ph[0]), math.sin(t * w * 1.13 + ph[1]), math.sin(t * w * 0.91 + ph[2])]) * amp
        cc = c + jit
        if c[1] > 6.5 and (kacis > 0 or piston > 0):        # yuzey molekulleri: yukari ziplar
            cyc = (t * 0.7 + ph[0] / 6.28) % 1.0
            up = math.sin(math.pi * cyc) * 6.0
            if piston > 0:
                up = min(up, max(0.0, 12.0 - piston * 4.0 - c[1]))
            cc = cc + np.array([0, up * max(kacis, piston), 0])
        Rt = R @ ry(t * (0.3 + 0.6 * heat) + ph[0])
        S.add(SPH, TRS(tuple(cc), s=0.9), O_)
        for sgn in (-1, 1):
            d = Rt @ np.array([math.sin(sgn * ANG), math.cos(ANG), 0]) * 1.05
            S.add(SPH, TRS(tuple(cc + d), s=0.55), H_)
    if piston > 0:                                            # ustten bastiran celik plaka (basinc)
        y = 14.5 - 1.2 * piston + 0.15 * math.sin(t * 3.0)
        S.add(BOX, TRS((0, y, -1.5), s=(30, 1.4, 16)),
              Mat(srgb((175, 180, 188)), 0.5, 0.6, pat="fircali", scale=0.5, emi=(0.05, 0.06, 0.08), alpha=piston))
        S.light((0, y + 4, 14), 26.0, (0.8, 0.9, 1.0), 1.2 * piston)
    atom.dust(S, t, n=90, R=40, a=0.1)
    return ciz(S, cam, t)


def mcam(u, d0, d1, yaw0, dyaw, pitch=0.1, fov=46, tgt=(0, 0, 0), dur=3.0):
    return rk.scam(u, d0, d1, yaw0, dyaw, pitch, fov, tgt, dur) if hasattr(rk, "scam") else _scam(u, d0, d1, yaw0, dyaw, pitch, fov, tgt, dur)


def _scam(u, d0, d1, yaw0, dyaw, pitch=0.1, fov=46, tgt=(0, 0, 0), dur=3.0):
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    d = d0 + (d1 - d0) * k
    yaw = yaw0 + dyaw * k
    c = np.array(tgt, float)
    eye = c + np.array([math.sin(yaw) * d, math.sin(pitch) * d, math.cos(yaw) * d])
    return Cam(tuple(eye), tuple(c), fov=fov, aperture=0.15)


mcam = _scam
PC = PZ + (0, 5.0, 0)                  # basinclandirici orta noktasi


def pc(dx, dy, dz):
    return tuple(PZ + (dx, dy, dz))


# ----------------------------------------------------------------- planlar (her biri <= 3 sn)
def sh_a1(u, t):        # acilis: koruma kabi icinde sicak bacak borulari (yakin, alcak)
    return pz_sahne(t, kcam(u, (3.0, 12.5, 15.5), (2.2, 11.8, 14.2), (-1.0, 6.0, 1.0), (-1.0, 6.2, 1.0), 48), kesit=0.0)


def sh_a2(u, t):        # "ama kaynamiyor": sicak su molekulleri titresir ama sivi kalir
    return mol_sahne(t, mcam(u, 36, 33, 0.25, 0.2, 0.08, 46, (0, -1, 0)), heat=1.0)


def sh_d0(u, t):        # "burasi basincli su reaktoru": santral dis plan
    return sk.dis_sahne(t, sk.orbit(u, 0.95, 0.07, 520, 490, 30, 38, (0, 40, -60), 50), poz=0.8)


def sh_b1(u, t):        # su yakit cubuklarinin arasindan gecer: su alti demet
    return kc.cubuk_sahne(t, kc.ccam(u, (0.7, 4.75, 0.95), (0.6, 4.55, 0.82), (0, 4.0, 0), (0, 3.92, 0), 46, ap=0.2), 0.3,
                          komsu_ins=0.3, notron=0.5)


def sh_s1(u, t):        # "sirri basinc": basinclandirici, alttan yukari
    return pz_sahne(t, kcam(u, (-9.5, -1.2, 12.5), (-10.0, -0.8, 11.5), pc(0, 6.0, 0), pc(0, 6.6, 0), 50), kesit=0.0)


def sh_c1(u, t):        # NRC: koruma kabi ici genis, reaktor kabi + borular + basinclandirici
    return pz_sahne(t, kcam(u, (1.0, 19.0, 15.5), (0.4, 18.4, 14.8), (-5.0, 3.0, 0), (-5.2, 3.2, 0), 52), kesit=0.0)


def sh_c2(u, t):        # 2.200 psi: borular yakin
    return pz_sahne(t, kcam(u, (6.5, 10.0, 14.0), (5.8, 9.6, 13.2), (2.0, 6.5, 2.0), (1.8, 6.6, 2.0), 46), kesit=0.0)


def sh_m1(u, t):        # "bu basincta": plaka bastirir, molekuller kacamaz
    return mol_sahne(t, mcam(u, 38, 35, -0.3, 0.2, 0.12, 48, (0, 0, 0)), heat=1.0, piston=sm(clamp01(u / 0.8)))


def sh_m2(u, t):
    return mol_sahne(t, mcam(u, 34, 31, 0.6, -0.2, 0.05, 46, (0, 2, 0)), heat=1.0, piston=1.0)


def sh_e1(u, t):        # "basinclandirici denen uzun bir tank": tam boy
    return pz_sahne(t, kcam(u, (-3.0, 4.0, 18.0), (-4.5, 4.4, 16.5), pc(0, 5.2, 0), pc(0, 5.4, 0), 46), kesit=0.0)


def sh_e2(u, t):        # icinde su ile buhar dengede: kesit
    return pz_sahne(t, kcam(u, (-9.0, 6.0, 19.0), (-9.8, 6.0, 17.2), pc(0, 5.6, 0), pc(0, 5.6, 0), 46), kesit=1.0)


def sh_f1(u, t):        # basinc duserse isiticilar calisir: alt kisim yakin
    return pz_sahne(t, kcam(u, (-10.0, 3.0, 10.5), (-10.6, 2.8, 9.6), pc(0, 1.2, 0), pc(0, 1.1, 0), 46), kesit=1.0,
                    isitici=sm(clamp01(u / 0.8)), kabarcik=sm(clamp01((u - 0.4) / 0.8)))


def sh_f2(u, t):        # su buhara doner, basinc yukselir: orta bolum
    return pz_sahne(t, kcam(u, (-9.0, 4.5, 15.0), (-9.6, 5.5, 13.8), pc(0, 4.0, 0), pc(0, 6.0, 0), 46), kesit=1.0,
                    isitici=1.0 - 0.3 * sm(clamp01((u - 1.8) / 0.8)), kabarcik=1.0, buhar_k=1.0 + 0.8 * sm(u / 2.5),
                    su_dalga=1.0)


def sh_g1(u, t):        # basinc artarsa tepeden soguk su puskurtulur: ust bolum yakin
    return pz_sahne(t, kcam(u, (-10.0, 11.0, 11.0), (-10.6, 11.4, 10.0), pc(0, 10.4, 0), pc(0, 10.6, 0), 46), kesit=1.0,
                    puskurt=sm(clamp01((u - 0.3) / 0.6)), buhar_k=1.6)


def sh_g2(u, t):        # buhar yogusur, basinc duser
    return pz_sahne(t, kcam(u, (-9.2, 8.5, 15.0), (-9.8, 8.0, 13.6), pc(0, 8.5, 0), pc(0, 7.6, 0), 46), kesit=1.0,
                    puskurt=1.0 - sm(clamp01((u - 1.8) / 0.6)), buhar_k=1.6 - 1.0 * sm(u / 2.0))


def sh_h1(u, t):        # yani: basinclandirici tam boy (2. analiz duzeltmesi: eski genis plan yari saydam gorunuyordu)
    return pz_sahne(t, kcam(u, (-2.6, 4.2, 18.0), (-3.8, 4.6, 16.8), pc(0, 5.4, 0), pc(0, 5.6, 0), 46), kesit=0.0)


def sh_h2(u, t):        # dev basinc: reaktor kabi ve borular (acilis plani gibi)
    return pz_sahne(t, kcam(u, (2.2, 11.8, 14.2), (1.6, 11.2, 13.2), (-1.0, 6.2, 1.0), (-1.0, 6.4, 1.0), 48), kesit=0.0)


def sh_son1(u, t):
    return pz_sahne(t, kcam(u, (-9.0, 6.0, 19.0), (-9.8, 6.0, 17.4), pc(0, 5.6, 0), pc(0, 5.6, 0), 46, dur=4.0), kesit=1.0,
                    buhar_k=1.0)


SHOTS = [(-1.0, sh_a1), (Z["ama"] - 0.25, sh_a2), (Z["burasi"] - 0.1, sh_d0), (Z["su"] - 0.1, sh_b1),
         (Z["sirri"] - 0.1, sh_s1), (Z["amerikan"] - 0.1, sh_c1), (Z["libre"] - 0.6, sh_c2), (Z["bu"] - 0.9, sh_m1),
         (Z["bu"] + 1.6, sh_m2), (Z["basinci"] - 0.1, sh_e1), (Z["icinde"] - 0.1, sh_e2), (Z["dusers"] - 0.4, sh_f1),
         (Z["biraz"] - 0.1, sh_f2), (Z["artarsa"] - 0.4, sh_g1), (Z["buhar2"] - 0.1, sh_g2), (Z["yani2"] - 0.1, sh_h1),
         (Z["ustundeki"] - 0.3, sh_h2), (END0, sh_son1)]

win2 = kc.win2


# ----------------------------------------------------------------- ekran yazilari (ust bolge, y 360-800)
def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.55 * a) + np.array([6, 12, 30], np.float32) * 0.55 * a).astype(np.uint8)


def olcer(img, t, k, a):
    """basinc gostergesi: yatay cubuk (0..1)."""
    if a <= 0.003:
        return
    koyu_kutu(img, 190, 640, 890, 760, a)
    label(img, "BASINÇ", 540, 672, a, 44, WHITE, F_B)
    over = img.copy()
    cv2.rectangle(over, (240, 712), (840, 736), (40, 52, 80), -1, cv2.LINE_AA)
    cv2.rectangle(over, (240, 712), (int(240 + 600 * clamp01(k)), 736), AMBER, -1, cv2.LINE_AA)
    cv2.line(over, (540, 702), (540, 746), WHITE, 3, cv2.LINE_AA)
    cv2.addWeighted(over, a, img, 1 - a, 0, dst=img)


def ok_asagi(img, x, y, a, col=CYAN, L=90):
    if a <= 0.003:
        return
    over = img.copy()
    cv2.arrowedLine(over, (x, y), (x, y + L), (8, 16, 38), 18, cv2.LINE_AA, tipLength=0.35)
    cv2.arrowedLine(over, (x, y), (x, y + L), col, 10, cv2.LINE_AA, tipLength=0.35)
    cv2.addWeighted(over, a, img, 1 - a, 0, dst=img)


def etiket3d(img, cam, p, txt, a, col=WHITE, size=46):
    if a <= 0.003:
        return
    x, y = proj(cam, p)
    if 80 < x < 1000 and 300 < y < 1250:
        blit(img, pill(txt, F_B, size, NAVYTXT, col, padx=26, pady=12, fill=col, fill_a=0.92), int(x), int(y), op=a)


def yazilar(img, t):
    a = 1.0 - fade(t, Z["burasi"] - 0.3, Z["burasi"])
    lines(img, [("300 °C'Yİ GEÇİYOR", AMBER), ("AMA KAYNAMIYOR", WHITE)], 420, a * fade(t, -0.2, 0.15), 92)
    label(img, "NEDEN?", 540, 650, a * fade(t, Z["neden"] - 0.1, Z["neden"] + 0.2), 110, CYAN, F_XB)
    lines(img, [("BASINÇLI SU", WHITE), ("REAKTÖRÜ", CYAN)], 420, win(t, Z["burasi"] + 0.1, Z["su"] - 0.1, 0.25), 92)
    lines(img, [("SU ISIYI", WHITE), ("TAŞIR", AMBER)], 420, win(t, Z["su"] + 0.1, Z["sirri"] - 0.2, 0.25), 96)
    lines(img, [("SIRRI:", WHITE), ("BASINÇ", AMBER)], 420, win(t, Z["sirri"] - 0.05, Z["amerikan"] - 0.1, 0.2), 110)
    lines(img, [("ABD NÜKLEER DÜZENLEME", CYAN), ("KURULU (NRC):", CYAN)], 370, win2(t, Z["amerikan"], Z["bu"] - 0.9, 0.3, 0.3), 50)
    cardl(img, ["2.200 psi'den fazla"], 540, 530, win2(t, Z["inc"] - 0.1, Z["bu"] - 0.9, 0.35, 0.3), 66, amber=True)
    cardl(img, ["≈ 150 bar"], 540, 680, win2(t, Z["yani"] - 0.1, Z["bu"] - 0.9, 0.35, 0.3), 66)
    ka = win(t, Z["bu"] - 0.6, Z["basinci"] - 0.2, 0.3)
    koyu_kutu(img, 60, 330, 1020, 770, ka)
    lines(img, [("300 °C'Yİ GEÇSE BİLE", WHITE), ("KAYNAMAZ", AMBER)], 400, win(t, Z["bu"] - 0.2, Z["basinci"] - 0.2, 0.25), 84)
    pa = win(t, Z["bu"] - 0.6, Z["basinci"] - 0.2, 0.3)
    for x in (300, 540, 780):
        ok_asagi(img, x, 590, pa)
    label(img, "BASINÇ", 540, 720, pa, 56, CYAN, F_XB)
    lines(img, [("BASINÇLANDIRICI", AMBER)], 430, win(t, Z["basinci"] + 0.5, Z["icinde"] - 0.1, 0.25), 90)
    # basinc olcer: duserse isitici -> yukselir; artarsa puskurtme -> duser
    k = 0.5
    k -= 0.18 * fade(t, Z["dusers"] - 0.5, Z["dusers"] + 0.4)
    k += 0.18 * fade(t, Z["biraz"], Z["yukselir"] + 0.3)
    k += 0.18 * fade(t, Z["artarsa"] - 0.5, Z["artarsa"] + 0.4)
    k -= 0.18 * fade(t, Z["buhar2"], Z["duser"] + 0.3)
    ga = win2(t, Z["dusers"] - 0.6, Z["yani2"] - 0.1, 0.3, 0.3)
    olcer(img, t, k, ga)
    label(img, "ISITICI ÇALIŞIR", 540, 470, win(t, Z["isitici"] - 0.2, Z["biraz"] - 0.1, 0.25), 72, AMBER, F_XB)
    label(img, "BASINÇ YÜKSELİR", 540, 470, win(t, Z["biraz"] + 0.1, Z["artarsa"] - 0.5, 0.25), 72, AMBER, F_XB)
    label(img, "SOĞUK SU PÜSKÜRÜR", 540, 470, win(t, Z["tepeden"] - 0.2, Z["buhar2"] - 0.1, 0.25), 70, CYAN, F_XB)
    label(img, "BASINÇ DÜŞER", 540, 470, win(t, Z["buhar2"] + 0.1, Z["yani2"] - 0.1, 0.25), 72, CYAN, F_XB)
    lines(img, [("SUYU SIVI TUTAN:", WHITE), ("BASINÇ", AMBER)], 430, win(t, Z["yani2"] + 0.2, END0, 0.25), 96)


ETIKET = {"e2": True}


def etiketler(img, t):
    """kesit planlarinda SU / BUHAR etiketleri (3D noktalara iliskili)."""
    for t0, t1, fn, items in ((Z["icinde"] - 0.1, Z["dusers"] - 0.4, sh_e2, ((pc(0, 9.0, 1.4), "BUHAR", WHITE),
                                                                              (pc(0, 3.0, 1.4), "SU", CYAN))),):
        a = win(t, t0 + 0.5, t1 - 0.1, 0.25)
        if a > 0:
            u = t - t0
            cam = kcam(u, (-9.0, 6.0, 19.0), (-9.8, 6.0, 17.2), pc(0, 5.6, 0), pc(0, 5.6, 0), 46)
            for p, s, c in items:
                etiket3d(img, cam, p, s, a, c)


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
    # Bolum 4 henuz yayinlanmadi (yayin-kaydi.md): yalniz 'DEVAMI KANALDA'
    label(img, "DEVAMI KANALDA", 540, 1660, fade(t, Z["devami"], Z["devami"] + 0.5), 56, AMBER, F_B, 900)
    return img


# ----------------------------------------------------------------- parlaklik esitleme (PARLAMA YOK kurali)
NORM = os.environ.get("NORM", "1") == "1"
HEDEF = [71.9, 72.0, 72.0, 72.1, 72.1, 72.2, 72.2, 72.2, 72.3, 75.7, 76.4, 75.1, 76.9, 82.7, 83.7, 83.7, 79.6, 74.5, 65.4, 61.2, 58.9, 58.9, 58.9, 58.9, 67.1, 71.7, 72.7, 66.8, 58.6, 54.8, 53.8, 53.7, 55.0, 58.3, 66.5, 71.0, 73.0, 73.0, 73.0, 73.0, 73.0, 73.0, 76.6, 85.7, 91.0, 90.2, 88.9, 85.9, 86.4, 89.5, 87.3, 77.1, 77.3, 77.4, 77.7, 77.8, 77.9, 69.1, 69.1, 69.2, 69.6, 67.2, 59.0, 66.7, 68.7, 69.6, 70.5, 72.0, 73.0, 75.1, 76.4, 77.9, 82.3, 93.8, 96.0, 97.2, 98.3, 96.8, 84.9, 82.7, 81.8, 80.6, 75.8, 71.1, 70.8, 70.4, 62.5, 60.8, 62.1, 63.9, 66.4, 63.4, 56.0, 50.4, 46.1, 42.4, 42.2, 43.1]   # 2026-12-02 ham olcum (NORM=0 olc, KALITE'siz)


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
    etiketler(img, t)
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
    json.dump(res, open(os.path.join(os.environ.get("WORK", "/tmp/rsk"), "parlama%s.json" % ("" if NORM else "_ham")), "w"))
    if not NORM:
        print("HEDEF =", rk.hedef_hesapla([r[2] for r in res]))
    print("EN KOTU: oran %.3f%%, sicrama %.1f%%" % (max(r[1] for r in res) * 100, max(r[3] for r in res) * 100))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "olc":
        olc()
    else:
        cli("render_basinc_kaynama_3d", frame, NFRAMES, NAME)
