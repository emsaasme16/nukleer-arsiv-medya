"""Kozmik isin hava saganagi: atmosfer yan kesiti (2026-11-29, ucak Short'u gorsel iyilestirme).

Birim km, y = irtifa (0 = yer), sahne z = 0 duzleminde; kamera +z'den bakar.
- Saganak benzetimi (CPU, deterministik): birincil proton (enerji kuvvet yasasi) atmosfer tepesinden girer;
  atmosfer derinligi X(y) = 1030 exp(-y / 7,2) g/cm2. Hadron etkilesimi (lambda ~ 90-120 g/cm2): yuklu + notr pionlar,
  dusuk enerjili cekirdek parcalari (notron/proton, genis aci, kisa menzil), onde giden hadron. Notr pion -> iki foton
  -> elektromanyetik cig (her X0 = 37 g/cm2'de ikiye bolunme, kritik enerjinin altinda sonumlenme). Yuklu pion:
  dusuk enerjide muona bozunur, muon iyonlasma kaybiyla (2 MeV / g cm-2) yere kadar gidebilir. Sonuc: parcacik
  yogunlugu ~10-20 km'de en fazla, yere dogru seyrekleşir (ucak irtifasinda yogun, yerde seyrek).
- Cizim: izler ekran uzayinda sabit genislikli serit (GPU), kafada parlak, kisa kuyruk (soguk renk: elektromanyetik
  mavi, hadron mor, muon camgobegi). Bloom yalniz izlerde (arka plan esigin altinda kalir).
- Arka plan: irtifaya gore atmosfer yogunlugu (uzay siyah-lacivert + yildiz -> koyu mavi -> yere yakin acik mavi pus),
  ince alcak bulut bandi, yer kesiti (toprak katmanlari).

Kullanim:
    import kozmik
    S = Sahne(); kozmik.kesit(S, t, hiz=1.0, oran=5.0, x_yari=11.0)
    ucak.ucak(S, TRS((3, 11, 1), s=60.0))               # olcekli ucak simgesi (istege bagli)
    cam = kozmik.kamera(alt=-1.5, ust=40.0)              # dikey kadraj (0-40 km)
    img = ciz(S, cam, t)
    kozmik.olcek_ciz(img, cam, yaz=lambda im, s, x, y: label(im, s, x, y, 1.0, 40, WHITE, F_B))
"""
import math
import numpy as np
import arka

H_ATM = 7.2           # km, olcek yuksekligi
X0_YER = 1030.0       # g/cm2
Y_TEPE = 46.0         # km, giris
V = 16.0              # gorsel hiz, km/sn (40 km ~ 2,5 sn)
KUYRUK = 1.3          # km
TUR = {"birincil": 0, "hadron": 1, "pion": 2, "em": 3, "muon": 4, "notron": 5}
RENK = {0: (0.85, 0.9, 1.0), 1: (0.62, 0.42, 1.0), 2: (0.55, 0.45, 1.0), 3: (0.32, 0.55, 1.0), 4: (0.35, 0.92, 1.0),
        5: (0.7, 0.5, 1.0)}


def X_of(y):
    return X0_YER * math.exp(-max(y, 0.0) / H_ATM)


def y_of(X):
    if X >= X0_YER:
        return 0.0
    return -H_ATM * math.log(X / X0_YER)


def _ilerle(p, d, dX):
    """p'den d yonunde (asagi) dX g/cm2 kadar ilerle -> (bitis, yere carpti mi)."""
    cy = max(-d[1], 0.05)
    X1 = X_of(p[1]) + dX * cy
    y1 = y_of(X1)
    hit = X1 >= X0_YER
    L = (p[1] - y1) / cy
    return p + d * L, hit


def _rot(d, aci, rng):
    """d'yi rastgele azimutta 'aci' kadar sap."""
    a = np.array((1.0, 0, 0)) if abs(d[0]) < 0.9 else np.array((0, 0, 1.0))
    u = np.cross(d, a)
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    ph = rng.uniform(0, 2 * math.pi)
    return d * math.cos(aci) + (u * math.cos(ph) + w * math.sin(ph)) * math.sin(aci)


def saganak(seed, x0=0.0, E0=None, sinir=2600):
    """tek saganak -> segment dizisi (N, 11): p0(3), p1(3), t0, t1, tur, parlaklik, bitis_parlama.
    Zaman saganak baslangicina gore (sn)."""
    rng = np.random.default_rng(seed)
    if E0 is None:                                   # entegral kuvvet yasasi E^-1.7, 20 GeV .. 2e5 GeV
        u = rng.random()
        E0 = 20.0 * (1 - u * (1 - (2e5 / 20.0) ** -1.7)) ** (-1 / 1.7)
    segs = []
    th = rng.normal(0, 0.22)
    d0 = np.array((math.sin(th), -math.cos(th), 0.0))
    d0[2] = rng.normal(0, 0.08)
    d0 /= np.linalg.norm(d0)
    p0 = np.array((x0 - d0[0] / max(-d0[1], 0.3) * 0.0, Y_TEPE, rng.uniform(-1.5, 1.5)))
    q = [("hadron", p0, d0, E0, 0.0, True)]          # (tur, konum, yon, enerji GeV, zaman, birincil)
    while q and len(segs) < sinir:
        tur, p, d, E, t, bir = q.pop()
        if tur == "hadron":
            lam = 90.0 if bir else 110.0
            p1, hit = _ilerle(p, d, rng.exponential(lam) + (0.0 if not bir else 0.0))
            L = np.linalg.norm(p1 - p)
            t1 = t + L / V
            segs.append((*p, *p1, t, t1, 0 if bir else 1, 1.0 if bir else min(1.0, 0.35 + 0.12 * math.log10(E + 1)),
                         1.0 if bir else 0.0))
            if hit or E < 3.0:
                continue
            n = int(min(26, max(2, round(2.2 * E ** 0.25 + rng.normal(0, 1)))))
            kalan = E * rng.uniform(0.35, 0.6)               # onde giden hadron
            q.append(("hadron", p1, _rot(d, rng.uniform(0.0, 0.04), rng), kalan, t1, False))
            pay = rng.dirichlet(np.ones(n)) * (E - kalan) * 0.85
            for k in range(n):
                e = pay[k]
                aci = min(0.6, 0.25 / math.sqrt(max(e, 0.05)) * rng.uniform(0.3, 1.0))
                dd = _rot(d, aci, rng)
                if k % 3 == 0:                                 # notr pion -> iki foton (EM)
                    for s in (-1, 1):
                        q.append(("em", p1.copy(), _rot(dd, 0.01, rng), e / 2, t1, False))
                else:
                    q.append(("pion", p1.copy(), dd, e, t1, False))
            for k in range(rng.poisson(2.0 + 0.6 * math.log10(E + 1))):   # dusuk enerjili cekirdek parcalari
                q.append(("notron", p1.copy(), _rot(d, rng.uniform(0.4, 1.3), rng), rng.uniform(0.05, 0.8), t1, False))
        elif tur == "pion":
            # yuksek enerjide yeniden etkilesir, dusukte bozunur (muon)
            if E > 25.0 and rng.random() < 0.6:
                q.append(("hadron", p, d, E, t, False))
                continue
            L = rng.uniform(0.25, 1.2) * min(3.0, 1.0 + E / 20.0)
            p1 = p + d * L
            if p1[1] <= 0:
                p1 = p + d * (p[1] / max(-d[1], 0.05))
            t1 = t + L / V
            segs.append((*p, *p1, t, t1, 2, 0.5, 0.0))
            if p1[1] > 0:
                q.append(("muon", p1, _rot(d, 0.02, rng), E * 0.8, t1, False))
        elif tur == "muon":
            dX_maks = E / 0.002                             # iyonlasma kaybi ile menzil (g/cm2)
            if rng.random() < 0.35:                          # bir kismi yolda bozunur
                dX_maks *= rng.uniform(0.2, 0.9)
            p1, hit = _ilerle(p, d, dX_maks)
            L = np.linalg.norm(p1 - p)
            segs.append((*p, *p1, t, t + L / V, 4, 0.55, 0.0))
        elif tur == "notron":
            p1, hit = _ilerle(p, d, rng.exponential(60.0) + 10.0)
            if d[1] > 0:                                     # yukari sacilan: kisa
                p1 = p + d * rng.uniform(0.3, 1.5)
            L = np.linalg.norm(p1 - p)
            segs.append((*p, *p1, t, t + L / V, 5, 0.32, 0.0))
        else:   # em: E > Ec ise X0 sonra ikiye bolun
            Ec = 0.16
            if E < Ec:
                p1, hit = _ilerle(p, d, rng.uniform(15, 50))
                L = np.linalg.norm(p1 - p)
                segs.append((*p, *p1, t, t + L / V, 3, 0.22, 0.0))
                continue
            p1, hit = _ilerle(p, d, 37.0 * rng.uniform(0.6, 1.4))
            L = np.linalg.norm(p1 - p)
            segs.append((*p, *p1, t, t + L / V, 3, min(0.75, 0.25 + 0.1 * math.log10(E * 100 + 1)), 0.0))
            if hit:
                continue
            f = rng.uniform(0.25, 0.75)
            for e in (E * f, E * (1 - f)):
                aci = min(0.55, 0.045 / max(e, 1e-3) ** 0.5 * rng.uniform(0.3, 1.0))
                q.append(("em", p1.copy(), _rot(d, aci, rng), e, t + L / V, False))
    return np.array(segs, np.float32) if segs else np.zeros((0, 11), np.float32)


_SG = {}


def _saganak_c(seed, x0):
    k = (seed, round(x0, 3))
    if k not in _SG:
        if len(_SG) > 400:
            _SG.clear()
        _SG[k] = saganak(seed, x0)
    return _SG[k]


def yagmur(t, oran=5.0, x_yari=11.0, seed=7, pencere=4.5, sabit=()):
    """t aninda gorunur saganaklar: Poisson ile her 1/oran sn'de bir birincil (deterministik).
    sabit: [(baslangic_sn, x_km, E_GeV)] elle yerlestirilen buyuk saganaklar."""
    out = []
    dt = 1.0 / oran
    k0 = int(math.floor((t - pencere) / dt))
    for k in range(k0, int(math.floor(t / dt)) + 1):
        rng = np.random.default_rng((seed * 1000003 + k) & 0x7FFFFFFF)
        ts = k * dt + rng.uniform(0, dt)
        if ts > t or ts < t - pencere:
            continue
        x0 = rng.uniform(-x_yari, x_yari)
        sg = _saganak_c(int(rng.integers(1 << 30)), x0)
        out.append((ts, sg))
    for i, (ts, x0, E) in enumerate(sabit):
        if t - pencere <= ts <= t:
            k = ("sabit", i, ts, x0, E)
            if k not in _SG:
                _SG[k] = saganak(9000 + i, x0, E0=E, sinir=5000)
            out.append((ts, _SG[k]))
    return out


def seritler(t, saganaklar, kuyruk=KUYRUK, isik=1.0):
    """gorunur iz parcalari -> (A, B, fa, fb, renk*parlaklik) dizileri."""
    A, B, FA, FB, C = [], [], [], [], []
    for ts, sg in saganaklar:
        if len(sg) == 0:
            continue
        u = t - ts
        p0, p1 = sg[:, 0:3], sg[:, 3:6]
        t0, t1 = sg[:, 6], sg[:, 7]
        tur, par, flash = sg[:, 8].astype(int), sg[:, 9], sg[:, 10]
        dur = np.maximum(t1 - t0, 1e-4)
        L = np.linalg.norm(p1 - p0, axis=1)
        kq = kuyruk / V                                   # kuyruk suresi
        bas = np.clip((u - t0) / dur, 0, 1)               # kafa (0..1 segment uzunlugu)
        son = np.clip((u - kq - t0) / dur, 0, 1)          # kuyruk ucu
        vis = (u >= t0) & (bas > son + 1e-4)
        if not vis.any():
            continue
        a = p0 + (p1 - p0) * son[:, None]
        b = p0 + (p1 - p0) * bas[:, None]
        # parlaklik kuyrukta 0; kafa segmentin icindeyse 1, segment bitmisse kafa da sonuyor
        kafa_canli = (u - t0) <= dur
        kalan = np.clip(1.0 - (u - t1) / kq, 0, 1)
        fb = np.where(kafa_canli, 1.0, kalan)
        fa = np.zeros_like(fb)
        col = np.array([RENK[k] for k in tur], np.float32) * (par * isik)[:, None]
        m = vis
        A.append(a[m]); B.append(b[m]); FA.append(fa[m]); FB.append(fb[m]); C.append(col[m])
    if not A:
        return None
    return (np.concatenate(A).astype(np.float32), np.concatenate(B).astype(np.float32),
            np.concatenate(FA).astype(np.float32), np.concatenate(FB).astype(np.float32),
            np.concatenate(C).astype(np.float32))


VS_SERIT = """
#version 330
uniform mat4 VPm; uniform vec2 ekran; uniform float gen;
in vec3 a; in vec3 b; in vec2 s; in vec3 col; in vec2 f;
out float v_s; out float v_f; out vec3 v_c;
void main(){
  vec4 ca = VPm*vec4(a, 1.0), cb = VPm*vec4(b, 1.0);
  vec2 na = ca.xy/ca.w, nb = cb.xy/cb.w;
  vec2 dir = (nb - na)*ekran; float l = length(dir);
  dir = l > 1e-4 ? dir/l : vec2(1.0, 0.0);
  vec2 nrm = vec2(-dir.y, dir.x);
  vec4 c = s.x < 0.5 ? ca : cb;
  // uclari yarim genislik kadar uzat (yuvarlak bas)
  vec2 off = (nrm*s.y*gen*1.6 + dir*(s.x < 0.5 ? -1.0 : 1.0)*gen*0.8)/ekran*2.0;
  gl_Position = vec4(c.xy + off*c.w, c.z, c.w);
  v_s = s.y; v_f = s.x < 0.5 ? f.x : f.y; v_c = col;
}
"""
FS_SERIT = """
#version 330
in float v_s; in float v_f; in vec3 v_c; out vec4 frag;
uniform float guc;
void main(){
  float k = exp(-v_s*v_s*3.2);
  float f = v_f*v_f*(0.35 + 0.65*v_f);
  frag = vec4(v_c*k*f*guc, 0.0);
}
"""


def serit_ciz(R, cam, data, genislik=1.6, guc=6.0):
    """ek on plan: serit izler, toplamali (bloom yalniz bunlarda: arka plan esigin altinda)."""
    if data is None:
        return
    A, B, FA, FB, C = data
    n = len(A)
    s = np.array([(0, -1), (1, -1), (1, 1), (0, -1), (1, 1), (0, 1)], np.float32)
    v = np.zeros((n, 6, 13), np.float32)
    v[:, :, 0:3] = A[:, None]
    v[:, :, 3:6] = B[:, None]
    v[:, :, 6:8] = s[None]
    v[:, :, 8:11] = C[:, None]
    v[:, :, 11] = FA[:, None]
    v[:, :, 12] = FB[:, None]
    import gercekci as G
    prog, _ = arka.program(R, "kozmik_serit", FS_SERIT, vs=VS_SERIT)
    buf = R.ctx.buffer(v.tobytes())
    vao = R.ctx.vertex_array(prog, [(buf, "3f 3f 2f 3f 2f", "a", "b", "s", "col", "f")])
    arka.ayarla(prog, VPm=cam.VP, ekran=(float(R.RW), float(R.RH)), gen=float(genislik * G.SS), guc=float(guc))
    R.ctx.blend_func = (R.mgl.ONE, R.mgl.ONE)
    R.ctx.enable(R.mgl.BLEND)
    vao.render(R.mgl.TRIANGLES)
    vao.release()
    buf.release()


FS_KESIT = """
#version 330
""" + arka.GLSL_ISIN + """
uniform sampler3D gur; uniform float zaman; uniform vec3 sunDir; uniform float parl;
in vec2 uv; out vec4 frag;
vec3 yildiz(vec2 q){
  vec2 g = q*9.0; vec2 c = floor(g); float h = hash12(c);
  if (h > 0.06) return vec3(0.0);
  vec2 sp = c + 0.2 + 0.6*vec2(hash12(c + 7.1), hash12(c + 3.3));
  float pa = length(fwidth(g)) + 1e-5;
  float d = length(g - sp)/pa;
  return vec3(0.8, 0.86, 1.0)*exp(-d*d*0.9)*(0.25 + 1.2*pow(hash12(c + 1.9), 4.0));
}
void main(){
  vec3 rd = isin(uv);
  float t = -eye.z/rd.z;
  vec3 p = eye + rd*t;           // z = 0 kesit duzlemi
  float y = p.y;
  vec3 c;
  if (y >= 0.0){
    float rho = exp(-y/7.2);
    // atmosfer: yogunluga gore sacilan gok mavisi; uzayda koyu lacivert
    vec3 uzay = vec3(0.004, 0.006, 0.018);
    vec3 ust = vec3(0.012, 0.035, 0.12);
    vec3 orta = vec3(0.05, 0.13, 0.34);
    vec3 alt = vec3(0.20, 0.33, 0.55);
    c = mix(uzay, ust, smoothstep(0.0, 0.03, rho));
    c = mix(c, orta, smoothstep(0.03, 0.3, rho));
    c = mix(c, alt, smoothstep(0.3, 1.0, rho));
    // ince katmanlasma (stratosfer bulutsu degil: hafif yogunluk dalgalanmasi) ve gunes tarafi aydinlik
    float n = texture(gur, vec3(p.x/60.0 + zaman*0.002, y/14.0, 0.3)).r;
    c *= 0.93 + 0.12*n;
    c *= 0.9 + 0.2*smoothstep(-30.0, 30.0, p.x*sunDir.x);
    // alcak bulut bandi (1,2-2,6 km): yumusak, beyaz-gri
    float bb = smoothstep(1.0, 1.5, y)*(1.0 - smoothstep(2.0, 2.8, y));
    float bn = texture(gur, vec3(p.x/9.0 + zaman*0.01, y/2.5, 0.7)).r*0.6 + texture(gur, vec3(p.x/3.0, y/1.2, 0.2)).g*0.4;
    float bo = smoothstep(0.5, 0.75, bn)*bb;
    c = mix(c, vec3(0.62, 0.66, 0.72)*(0.75 + 0.35*smoothstep(1.3, 2.6, y)), bo*0.85);
    c += yildiz(p.xy/40.0)*smoothstep(0.08, 0.005, rho);
    // yer yuzeyi yakininda pus
    c = mix(c, vec3(0.30, 0.40, 0.55), exp(-y/0.6)*0.35);
  } else {
    // yer kesiti: ust ince yesil-kahve, altta toprak / kaya katmanlari
    float d = -y;
    float n = texture(gur, vec3(p.x/4.0, d/1.5, 0.5)).r;
    vec3 ust = vec3(0.05, 0.07, 0.035);
    vec3 top = mix(vec3(0.06, 0.045, 0.03), vec3(0.04, 0.035, 0.03), smoothstep(0.2, 1.5, d));
    c = mix(ust, top, smoothstep(0.02, 0.12, d))*(0.8 + 0.35*n);
    c *= 1.0 - 0.5*smoothstep(0.5, 3.0, d);
  }
  frag = vec4(c*parl, 1.0);
}
"""


def kamera(alt=-1.6, ust=40.0, x=0.0, fov=26.0, aspect=1080 / 1920.0):
    """dikey kadraj: [alt, ust] km yuksekligi kapsar; +z'den bakar."""
    from gercekci import Cam
    h = ust - alt
    dist = h / 2.0 / math.tan(math.radians(fov) / 2)
    yc = (ust + alt) / 2
    return Cam((x, yc, dist), (x, yc, 0.0), fov=fov, near=dist * 0.3, far=dist * 3)


def kesit(S, t, oran=7.0, x_yari=11.0, seed=7, sabit=(), genislik=1.5, guc=3.2, isik=1.0, flash=True, parl=1.0,
          iz_boyu=9.0, iz_guc=0.16):
    """S'i kozmik isin yan kesit sahnesi olarak kurar (arka plan + izler)."""
    from gercekci import norm
    S.sun_dir = norm((-0.5, 0.6, 0.6))
    S.sun_col = (2.6, 2.5, 2.35)
    S.sky_zen, S.sky_hor, S.gnd = (0.03, 0.08, 0.25), (0.2, 0.32, 0.55), (0.05, 0.05, 0.04)
    S.bg = (0.0, 0.0, 0.0)
    S.fog = (0.0, 0.0, 0.0, 0.0)
    S.ssao = 0.0
    S.shadow = False
    S.bloom = 0.9
    S.bloom_th = 0.9          # arka plan HDR'de <= 0,6: bloom yalniz izlerde ve isik noktalarinda
    S.exposure = 1.0
    S.vignette = 0.2
    sg = yagmur(t, oran, x_yari, seed, sabit=sabit)
    bas = seritler(t, sg, isik=isik)                              # parlak kisa kuyruk
    iz = seritler(t, sg, kuyruk=iz_boyu, isik=isik * iz_guc) if iz_boyu > 0 else None   # soluk dallanma izi
    data = bas if iz is None else (iz if bas is None else tuple(np.concatenate([a, b]) for a, b in zip(iz, bas)))
    if flash:                                    # birincil carpisma noktasinda kisa parlama
        for ts, s in sg:
            for row in s[s[:, 10] > 0.5]:
                u = t - ts - row[7]
                if 0 <= u < 0.35:
                    a = (1 - u / 0.35) ** 2
                    S.particle(tuple(row[3:6]), 0.35 + 0.5 * u, (0.45, 0.55, 1.0, 0.8 * a), kind=0, add=True)

    def ciz_arka(R, S_, cam):
        prog, vao = arka.program(R, "kozmik_kesit", FS_KESIT)
        R.ctx.disable(R.mgl.DEPTH_TEST)
        R.ctx.disable(R.mgl.BLEND)
        arka.doku3d(R).use(5)
        arka.ayarla(prog, gur=5, zaman=float(t), sunDir=tuple(S.sun_dir), parl=float(parl))
        arka.kamera(prog, cam)
        vao.render(R.mgl.TRIANGLES, vertices=3)
        R.ctx.enable(R.mgl.DEPTH_TEST)

    def ciz_on(R, S_, cam):
        serit_ciz(R, cam, data, genislik, guc)

    S.arka = ciz_arka
    S.on_cizim = ciz_on
    S._kozmik_veri = data
    return S


def yogunluk_profili(t0=0.0, t1=60.0, oran=5.0, x_yari=11.0, seed=7, kutu=1.0):
    """dogrulama: irtifa kutularinda (km) zaman ortalamali iz uzunlugu yogunlugu."""
    bins = np.zeros(int(46 / kutu) + 1)
    for t in np.arange(t0, t1, 0.25):
        d = seritler(t, yagmur(t, oran, x_yari, seed))
        if d is None:
            continue
        A, B = d[0], d[1]
        ym = 0.5 * (A[:, 1] + B[:, 1])
        L = np.linalg.norm(B - A, axis=1)
        np.add.at(bins, np.clip((ym / kutu).astype(int), 0, len(bins) - 1), L)
    return bins / max(bins.max(), 1e-9)


def olcek_ciz(img, cam, x=-9.8, isaretler=((0.0, "0 km"), (11.0, "≈ 11 km")), yaz=None, renk=(235, 240, 250),
              ucak_cizgi=11.0, ust=None):
    """irtifa olcegi: dikey cizgi + isaret cizgileri; ucak irtifasinda kesikli yatay cizgi. yaz(img, metin, x, y)."""
    import cv2
    from gercekci import W, H

    def P(xx, yy):
        r = cam.project((xx, yy, 0.0))
        return (int(round(r[0])), int(round(r[1])))
    top = ust if ust is not None else max(m[0] for m in isaretler)
    a, b = P(x, 0.0), P(x, top)
    cv2.line(img, a, b, renk, 3, cv2.LINE_AA)
    for (yk, s) in isaretler:
        p = P(x, yk)
        cv2.line(img, (p[0] - 16, p[1]), (p[0] + 16, p[1]), renk, 3, cv2.LINE_AA)
        if yaz is not None:
            yaz(img, s, p[0] + 34, p[1])
    if ucak_cizgi is not None:
        p, q = P(x + 0.6, ucak_cizgi), P(-x, ucak_cizgi)
        n = 40
        for i in range(0, n, 2):
            u0, u1 = i / n, (i + 1) / n
            cv2.line(img, (int(p[0] + (q[0] - p[0]) * u0), p[1]), (int(p[0] + (q[0] - p[0]) * u1), p[1]),
                     tuple(int(c * 0.7) for c in renk), 2, cv2.LINE_AA)
    return img
