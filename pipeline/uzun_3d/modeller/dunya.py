"""Prosedurel gercekci Dunya (2026-11-29, ucak Short'u gorsel iyilestirme). Uydu fotografi KULLANILMAZ.

CPU'da bir kez (onbellek: ~/.cache/nukleer_arsiv/) 4096x2048 esdikdortgen haritalar uretilir:
  - yuzey (RGB): kitalar (alan bukumlu cok oktavli gurultu, kara ~%29), enlem + ic bolge nemine gore biyom
    (tropik koyu yesil, cop kusagi kum/kahve, iliman yesil-zeytin, tayga koyu yesil, tundra gri-kahve, buz),
    okyanus derinlige gore (kiyida acik camgobegi sig sahanlik -> derinde koyu lacivert), kutup buzu.
  - ek (RGBA): R su maskesi, G sehir isigi, B yukselti (kabartma), A deniz buzu.
  - bulut (R): enlem kuşaklari (ITCZ, subtropikal acik bolge, orta enlem firtina kusaklari) x sarmal siklonlar
    (merkez etrafinda Gauss agirlikli donme) x ince lifli ayrinti.
GPU (tam ekran, analitik kure): yuzey + kabartma normali, okyanusta golu gozu almayan GGX parlama, bulut katmani
ayri doner ve yuzeye golge dusurur, atmosfer Rayleigh + Mie tek sacilma (8 + 4 adim): kenarda mavi parlama (limb),
terminatorde kizilimsi yumusak gecis, gece tarafinda sehir isiklari, arka planda yildizlar. Gezegen icin gl_FragDepth
yazilir: sonradan eklenen nesneler (manyetik alan cizgileri) Dunya'nin arkasinda dogru gizlenir.

Kullanim:
    import dunya
    S = Sahne(); dunya.dunya(S, merkez=(0, 0, 0), R=6371.0, t=t, donme=0.02, gunes=(0.8, 0.25, 0.5))
    dunya.alan_cizgileri(S, R=6371.0, gorunurluk=0.6)      # istege bagli manyetik alan
    img = ciz(S, Cam(goz, (0, 0, 0), fov=40, near=50, far=400000), t)
Birim serbest (km onerilir); atmosfer olcegi R'ye gore (gercek 6371 km'ye oranla).
"""
import math
import numpy as np
import arka

HW, HH = 4096, 2048


def _yonler(w, h):
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
    lat = ((np.arange(h) + 0.5) / h - 0.5) * np.pi            # satir 0 = guney (v = 0)
    LON, LAT = np.meshgrid(lon, lat)
    d = np.stack([np.cos(LAT) * np.cos(LON), np.sin(LAT), np.cos(LAT) * np.sin(LON)], -1).astype(np.float32)
    return d, LAT.astype(np.float32), LON.astype(np.float32)


def _ornekle(vol, p):
    """vol (n,n,n) periyodik, p (...,3) hacim birimi (1 = bir doku boyu) -> trilinear."""
    from scipy.ndimage import map_coordinates
    n = vol.shape[0]
    q = p.reshape(-1, 3).T * n
    return map_coordinates(vol, q, order=1, mode="grid-wrap").reshape(p.shape[:-1]).astype(np.float32)


def _fbm(vol, p, oktav, kazanc=0.5, lak=2.03):
    s, a, tot = 0.0, 1.0, 0.0
    for k in range(oktav):
        s = s + a * _ornekle(vol, p * (lak ** k) + np.float32(k * 0.173))
        tot += a
        a *= kazanc
    return s / tot


def _haritalar():
    rng = np.random.default_rng(71)
    v1 = arka.spektral(128, 1.9, 1.0, 20.0, rng)           # yumusak kita gurultusu (std 1)
    v2 = arka.spektral(128, 1.4, 2.0, 40.0, rng)
    d, LAT, LON = _yonler(HW, HH)
    alat = np.abs(LAT)
    # --- kitalar: alan bukumu + oktavlar
    v0 = arka.spektral(128, 2.6, 1.0, 5.0, rng)           # cok dusuk frekans: buyuk, butun kitalar
    w = np.stack([_fbm(v1, d * 0.6 + o, 2) for o in (0.11, 0.37, 0.71)], -1)
    p = d * 0.5 + w * 0.06
    e = _ornekle(v0, p) + 0.33 * _fbm(v1, d * 1.1 + w * 0.05 + 0.5, 4, 0.5) + 0.10 * _fbm(v2, d * 3.5 + 0.2, 4, 0.5)
    e = (e - e.mean()) / e.std()
    deniz = np.quantile(e, 0.745)                            # kara ~%30
    e = e - deniz
    antarktika = np.clip((-LAT - np.radians(66) + np.radians(5) * _fbm(v1, d * 2.0 + 1.7, 3)) / np.radians(5), 0, 1)
    e = np.where(antarktika > 0, np.maximum(e, 0.2 * antarktika + e * (1 - antarktika)), e)
    kara = e > 0
    # daglar: kara icinde sirt gurultusu
    sirt = 1.0 - np.abs(_fbm(v2, d * 3.1 + 0.9, 4, 0.5) * 2 - 0)       # ~0..1
    sirt = np.clip(sirt, 0, 1) ** 3
    yuk = np.where(kara, np.clip(e * 0.6, 0, 1) + sirt * np.clip(e * 3, 0, 1) * 0.6, 0.0).astype(np.float32)
    # --- nem: kiyiya yakinlik (bulanik kara maskesi) + enlem kusaklari + gurultu
    import cv2
    km = kara.astype(np.float32)
    icb = cv2.GaussianBlur(np.pad(km, ((0, 0), (256, 256)), mode="wrap"), (0, 0), 70)[:, 256:-256]
    lat_d = np.degrees(alat)
    kusak = (np.exp(-(lat_d / 11) ** 2) * 1.0 + np.exp(-((lat_d - 52) / 14) ** 2) * 0.75
             - np.exp(-((lat_d - 24) / 9) ** 2) * 0.85)
    gur = _fbm(v1, d * 1.6 + 2.0, 4)
    nem = np.clip(0.66 + 0.45 * kusak - 0.38 * (icb - 0.5) + 0.35 * gur, 0, 1)
    # --- renkler (sRGB 0-1)
    def c(r, g, b):
        return np.array((r, g, b), np.float32) / 255.0
    col = np.zeros(d.shape, np.float32)
    col[:] = c(40, 70, 30)
    cop = c(196, 168, 120)
    bozkir = c(150, 128, 82)
    tropik = c(28, 62, 26)
    iliman = c(66, 92, 44)
    tayga = c(34, 56, 36)
    tundra = c(112, 106, 88)
    kaya = c(110, 96, 80)
    buz = c(238, 242, 248)
    # biyom karisimi: nem ve enlem
    k_trop = np.clip(1 - lat_d / 30, 0, 1)[..., None]
    yesil = tropik * k_trop + iliman * (1 - k_trop)
    k_tay = np.clip((lat_d - 48) / 12, 0, 1)[..., None]
    yesil = yesil * (1 - k_tay) + tayga * k_tay
    k_tun = np.clip((lat_d - 62) / 8, 0, 1)[..., None]
    yesil = yesil * (1 - k_tun) + tundra * k_tun
    kuru = cop * np.clip(1 - (lat_d - 38) / 12, 0, 1)[..., None] + bozkir * (1 - np.clip(1 - (lat_d - 38) / 12, 0, 1))[..., None]
    nk = np.clip((nem - 0.32) / 0.26, 0, 1)[..., None]
    renk = kuru * (1 - nk) + yesil * nk
    renk *= (0.92 + 0.16 * _fbm(v1, d * 5.0 + 1.3, 3))[..., None]            # ince ton cesitliligi
    kw = (np.clip(sirt * 0.7, 0, 0.55) * np.clip((yuk - 0.2) / 0.35, 0, 1))[..., None]
    renk = renk * (1 - kw) + kaya * kw
    kar = np.clip((yuk - 0.95) / 0.2, 0, 1) * np.clip((lat_d - 25) / 30, 0.15, 1)
    buzk = np.clip(np.maximum((lat_d - 70) / 6, antarktika * 1.2), 0, 1)
    renk = renk * (1 - kar[..., None]) + buz * kar[..., None]
    renk = renk * (1 - buzk[..., None]) + buz * buzk[..., None]
    # okyanus: derinlik
    der = np.clip(-e / 1.2, 0, 1)
    sig = c(32, 92, 120)
    orta = c(10, 40, 82)
    derin = c(5, 20, 52)
    kiyi_k = np.exp(-der * 22)[..., None]
    okn = sig * kiyi_k + (orta * np.clip(1 - der * 2, 0, 1)[..., None] + derin * np.clip(der * 2, 0, 1)[..., None]) * (1 - kiyi_k)
    deniz_buzu = np.clip((lat_d - 76) / 5, 0, 1) * (LAT > 0) * np.clip(0.6 + 0.6 * _fbm(v2, d * 6 + 0.2, 3) - 0.3, 0, 1)
    okn = okn * (1 - deniz_buzu[..., None]) + c(220, 228, 238) * deniz_buzu[..., None]
    yuzey = np.where(kara[..., None], renk, okn)
    # --- sehir isiklari: iliman/tropik kiyilar ve vadiler, kumeler + noktalar
    ns = _fbm(v2, d * 18.0 + 3.3, 3)
    nd = _ornekle(v1, d * 60.0 + 0.7)
    yer = (kara & (buzk < 0.1) & (kar < 0.3)).astype(np.float32)
    kiyi = np.clip(1.4 - icb * 1.6, 0, 1)
    uygun = yer * np.clip(nem * 1.6 - 0.3, 0, 1) * np.clip(1 - (lat_d - 58) / 10, 0, 1) * (0.35 + 0.65 * kiyi)
    ns = (ns - ns.mean()) / ns.std()
    sehir = uygun * (np.clip((ns - 1.4) / 0.5, 0, 1) * 0.9 + np.clip((nd - 2.6) / 0.4, 0, 1) * 0.35)                   # kucuk kasabalar
    sehir = np.clip(sehir, 0, 1).astype(np.float32)
    ek = np.stack([(~kara).astype(np.float32) * (1 - deniz_buzu), sehir, yuk, deniz_buzu], -1)
    # --- bulutlar
    bul = _bulut_haritasi(v1, v2, d, LAT, LON, rng)
    to8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    return np.concatenate([to8(yuzey), to8(ek), to8(bul)[..., None]], -1)


def _bulut_haritasi(v1, v2, d, LAT, LON, rng):
    lat_d = np.degrees(LAT)
    alat = np.abs(lat_d)
    kusak = (0.55 * np.exp(-(lat_d / 8) ** 2) + 0.75 * np.exp(-((alat - 55) / 13) ** 2)
             - 0.45 * np.exp(-((alat - 24) / 8) ** 2) + 0.15)
    # siklonlar: merkez etrafinda donme (sarmal)
    p = d.copy()
    merkezler = []
    for k in range(16):
        la = math.radians(rng.choice([-1, 1]) * rng.uniform(35, 65))
        lo = rng.uniform(-math.pi, math.pi)
        merkezler.append((la, lo, rng.uniform(0.09, 0.16), rng.uniform(1.6, 3.0) * (1 if la > 0 else -1)))
    for k in range(4):                                             # tropik firtinalar
        la = math.radians(rng.choice([-1, 1]) * rng.uniform(12, 22))
        merkezler.append((la, rng.uniform(-math.pi, math.pi), rng.uniform(0.04, 0.06), 4.0 * (1 if la > 0 else -1)))
    ek = np.zeros(d.shape[:2], np.float32)
    for (la, lo, s, guc) in merkezler:
        c = np.array((math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)), np.float32)
        r2 = ((d - c) ** 2).sum(-1)
        ag = np.exp(-r2 / (2 * s * s))
        ang = guc * ag * (1.2 - np.sqrt(r2) / (3 * s)).clip(0, 1.2)
        # c ekseni etrafinda Rodrigues donmesi (p'yi bukeriz)
        ca, sa = np.cos(ang)[..., None], np.sin(ang)[..., None]
        p = p * ca + np.cross(c, p) * sa + c * (p @ c)[..., None] * (1 - ca)
        ek += ag * 0.35
    v0 = arka.spektral(128, 2.4, 1.0, 7.0, rng)               # buyuk bulut sistemleri (cepheler)
    w = np.stack([_ornekle(v0, p * 0.8 + o) for o in (0.21, 0.53, 0.87)], -1)
    q = p + w * 0.07
    buyuk = _ornekle(v0, q * 0.9 + 0.4)
    orta = _fbm(v1, q * 1.6 + 0.1, 3, 0.5)
    ince = _fbm(v2, q * 5.0 + 0.3, 3, 0.55)
    bz = lambda a: (a - a.mean()) / a.std()
    taban = bz(0.62 * bz(buyuk) + 0.3 * bz(orta) + 0.08 * bz(ince))
    x = taban * 0.8 + kusak * 1.1 + ek * 1.6 + 0.12
    x = np.clip(x / 1.7, 0, 1)
    op = x * x * (3 - 2 * x)
    doku = np.clip(0.86 + 0.07 * bz(_fbm(v1, q * 4.0 + 0.7, 3, 0.5)) + 0.05 * bz(ince), 0.55, 1.0)
    return op * doku


def haritalar():
    return arka.onbellek("dunya_%dx%d_v8" % (HW, HH), _haritalar)


FS_DUNYA = """
#version 330
""" + arka.GLSL_ISIN + """
uniform sampler2D yuzeyT; uniform sampler2D ekT; uniform sampler2D bulutT; uniform sampler3D gur;
uniform vec3 merkez; uniform float Rp; uniform mat3 donme; uniform float bulutOfs;
uniform vec3 sunDir; uniform float gunes;      // gunes siddeti
uniform vec4 ayar;     // x: atmosfer olcegi (km basina birim), y: yildiz, z: sehir, w: okyanus parlamasi
uniform vec4 ayar2;    // x: bulut opakligi, y: pozlama, z: bulut yuksekligi (km), w: kabartma
uniform float seed;
in vec2 uv; out vec4 frag;

const vec3 bR = vec3(5.8e-3, 13.5e-3, 33.1e-3);   // 1/km
const float bM = 4.0e-3; const float HR = 8.0; const float HM = 1.2; const float ATM = 70.0;

vec2 kure(vec3 ro, vec3 rd, float r){
  vec3 oc = ro - merkez; float b = dot(oc, rd); float c = dot(oc, oc) - r*r; float h = b*b - c;
  if (h < 0.0) return vec2(1e30, -1e30); h = sqrt(h); return vec2(-b - h, -b + h);
}
vec2 enboy(vec3 n){ vec3 l = transpose(donme)*n;
  return vec2(atan(l.z, l.x)*0.15915494 + 0.5, asin(clamp(l.y, -1.0, 1.0))*0.31830989 + 0.5); }
// optik derinlik (km biriminde): nokta p'den yon d'ye atmosfer sinirina kadar, 4 adim
vec2 odIsik(vec3 p, vec3 d, float k){
  vec2 a = kure(p, d, Rp + ATM*k);
  float L = max(a.y, 0.0); float ds = L/4.0; vec2 od = vec2(0.0);
  for (int i = 0; i < 4; i++){ vec3 q = p + d*(ds*(float(i) + 0.5));
    float h = max(length(q - merkez) - Rp, 0.0)/k; od += vec2(exp(-h/HR), exp(-h/HM))*ds/k; }
  return od;
}
float HGm(float c){ float g = 0.76; float g2 = g*g; return 3.0/(8.0*3.14159)*((1.0 - g2)*(1.0 + c*c))/((2.0 + g2)*pow(1.0 + g2 - 2.0*g*c, 1.5)); }

vec3 yildizlar(vec3 d){
  float pa = length(fwidth(d)) + 1e-6;
  vec3 c = vec3(0.0);
  for (int L = 0; L < 2; L++){
    float K = L == 0 ? 220.0 : 520.0;
    vec3 g = d*K; vec3 ci = floor(g);
    for (int k = 0; k < 2; k++){
      vec3 cc = ci + vec3(k == 1 ? sign(fract(g.x) - 0.5) : 0.0, 0.0, 0.0);
      float h = hash13(cc + 11.0*float(L));
      if (h > (L == 0 ? 0.012 : 0.02)) continue;
      vec3 sp = normalize(cc + 0.25 + 0.5*hash33(cc));
      float a = acos(clamp(dot(sp, d), -1.0, 1.0));
      float s = 0.9*pa;
      float b = pow(hash13(cc*1.7 + 3.0), 6.0)*(L == 0 ? 1.2 : 0.35) + 0.03;
      vec3 tint = mix(vec3(1.0, 0.85, 0.7), vec3(0.75, 0.85, 1.0), hash13(cc + 5.0));
      c += tint*b*exp(-a*a/(2.0*s*s));
    }
  }
  return c*ayar.y;
}

void main(){
  vec3 rd = isin(uv);
  float k = ayar.x;                         // birim / km
  vec3 L = normalize(sunDir);
  vec2 hp = kure(eye, rd, Rp);
  vec2 ha = kure(eye, rd, Rp + ATM*k);
  vec3 col = vec3(0.0);
  float tEnd = ha.y;
  bool vur = hp.x > 0.0 && hp.x < 1e29;
  if (vur) tEnd = hp.x;
  vec3 T = vec3(1.0);
  vec3 ins = vec3(0.0);
  if (ha.y > 0.0 && ha.x < 1e29){
    float t0 = max(ha.x, 0.0); float ds = (tEnd - t0)/10.0;
    vec2 odv = vec2(0.0);
    float mu = dot(rd, L);
    float pR = 3.0/(16.0*3.14159)*(1.0 + mu*mu), pM = HGm(mu);
    for (int i = 0; i < 10; i++){
      vec3 q = eye + rd*(t0 + ds*(float(i) + 0.5));
      float h = max(length(q - merkez) - Rp, 0.0)/k;
      vec2 dd = vec2(exp(-h/HR), exp(-h/HM))*ds/k;
      odv += dd;
      vec2 ol = odIsik(q, L, k);
      vec3 tau = bR*(odv.x + ol.x) + bM*1.1*(odv.y + ol.y);
      // yer golgesi: gunes yonunde gezegen engeli
      vec2 sh = kure(q, L, Rp);
      float gol = (sh.x > 0.0 && sh.x < 1e29) ? 0.0 : 1.0;
      ins += exp(-tau)*(bR*pR*dd.x + bM*pM*dd.y)*gol;
    }
    T = exp(-(bR*odv.x + bM*1.1*odv.y));
    ins *= gunes*0.45;
  }
  float depth = 1.0;
  if (vur){
    vec3 p = eye + rd*hp.x;
    vec3 n = normalize(p - merkez);
    depth = derinlik(p);
    vec2 u = enboy(n);
    // dikis dostu turevler (boylam 0/1 sarmasi)
    vec2 ux = dFdx(u), uy = dFdy(u);
    if (abs(ux.x) > 0.5) ux.x -= sign(ux.x); if (abs(uy.x) > 0.5) uy.x -= sign(uy.x);
    vec3 alb = textureGrad(yuzeyT, u, ux, uy).rgb; alb = pow(alb, vec3(2.2));
    vec4 ek = textureGrad(ekT, u, ux, uy);
    // kabartma normali (yukselti gradyani, yalniz kara)
    vec3 l = transpose(donme)*n;
    vec3 east = normalize(cross(vec3(0.0, 1.0, 0.0), l) + 1e-5); vec3 north = cross(l, east);
    float e0 = ek.b;
    float ex = textureGrad(ekT, u + vec2(1.0/4096.0, 0.0), ux, uy).b - e0;
    float ey = textureGrad(ekT, u + vec2(0.0, 1.0/2048.0), ux, uy).b - e0;
    vec3 nl = normalize(l - (east*ex + north*ey)*ayar2.w);
    vec3 nB = donme*nl;
    float su = ek.r;
    // bulut
    vec2 cu = vec2(u.x + bulutOfs, u.y);
    float bl = textureGrad(bulutT, cu, ux, uy).r * ayar2.x;
    // bulut golgesi: gunese dogru kayik ornek
    vec3 Lt = transpose(donme)*L;
    float hb = ayar2.z*k/Rp;
    vec2 gofs = vec2(dot(Lt, east), dot(Lt, north))*hb/max(dot(nl, Lt), 0.15);
    float blg = textureGrad(bulutT, cu + vec2(gofs.x*0.15915494/max(cos((u.y - 0.5)*3.14159), 0.05), gofs.y*0.31830989), ux, uy).r * ayar2.x;
    vec2 olS = odIsik(p + n*0.2*k, L, k);
    vec3 Ts = exp(-(bR*olS.x + bM*1.1*olS.y));               // gunes isiginin yuzeye ulasan kismi (kizillasma)
    float ndl = dot(nB, L);
    float gun = smoothstep(-0.01, 0.1, dot(n, L));
    vec3 dif = alb*max(ndl, 0.0)*Ts*gunes*0.08*(1.0 - 0.75*blg);
    vec3 amb = alb*vec3(0.004, 0.006, 0.012)*gunes*gun;
    // okyanus parlamasi (GGX, puruzlu; goz almaz)
    vec3 V = -rd; vec3 Hh = normalize(L + V);
    float r = 0.32; float a2 = r*r*r*r; float nh = max(dot(n, Hh), 0.0);
    float D = a2/(3.14159*pow(nh*nh*(a2 - 1.0) + 1.0, 2.0));
    float F = 0.02 + 0.98*pow(1.0 - max(dot(V, Hh), 0.0), 5.0);
    vec3 spec = vec3(D*F*max(dot(n, L), 0.0)*0.25)*Ts*gunes*0.08*su*(1.0 - bl)*ayar.w;
    vec3 yuz = dif + amb + spec;
    // bulut katmani (yuzeyin ustunde): isik + yumusak terminator
    float bnl = max(dot(n, L)*0.9 + 0.1, 0.0)*smoothstep(-0.04, 0.07, dot(n, L));
    vec3 bc = vec3(0.92, 0.94, 0.97)*bnl*Ts*gunes*0.08 + vec3(0.006, 0.008, 0.014)*gunes*gun;
    yuz = mix(yuz, bc, bl);
    // gece: sehir isiklari
    float gece = smoothstep(0.02, -0.12, dot(n, L));
    // texel altinda ayrinti: sehir kumeleri 3B gurultuyle noktalara bolunur (yakinda kare piksel gorunmez)
    vec3 lp = l*Rp/k;                                   // km
    float g1 = texture(gur, lp/180.0).a, g2 = texture(gur, lp/37.0 + 0.3).a;
    float nokta = smoothstep(0.62, 0.9, g1*0.55 + g2*0.6);
    vec3 sehir = vec3(1.0, 0.62, 0.28)*ek.g*nokta*1.6*gece*(1.0 - 0.85*bl)*ayar.z;
    yuz += sehir;
    col = yuz*T + ins;
  } else {
    col = yildizlar(rd)*T + ins;
  }
  gl_FragDepth = depth;
  frag = vec4(col*ayar2.y, 1.0);
}
"""


def _doku(R):
    h = haritalar()
    t1 = arka.doku2d(R, "dunya_yuzey", np.ascontiguousarray(h[..., 0:3]))
    t2 = arka.doku2d(R, "dunya_ek", np.ascontiguousarray(h[..., 3:7]))
    t3 = arka.doku2d(R, "dunya_bulut", np.ascontiguousarray(h[..., 7:8]))
    return t1, t2, t3


def dunya(S, merkez=(0.0, 0.0, 0.0), R=6371.0, t=0.0, donme=0.02, bulut_donme=0.026, faz=0.0, eksen_egim=0.41,
          gunes=(0.8, 0.25, 0.5), gunes_siddet=22.0, yildiz=1.0, sehir=1.6, parlama=1.0, bulut=1.0, poz=1.0,
          kabartma=4.0, atm_olcek=1.0):
    """S'e Dunya arka planini kurar. donme / bulut_donme: radyan/sn (bulutlar Dunya'dan biraz farkli hizda)."""
    from gercekci import norm, ry, rz
    S.sun_dir = norm(gunes)
    S.bg = (0.0, 0.0, 0.0)
    rot = (rz(eksen_egim) @ ry(-(faz + donme * t)))[:3, :3]
    km = R / 6371.0 * atm_olcek
    P = dict(merkez=tuple(float(x) for x in merkez), Rp=float(R), bulutOfs=float((bulut_donme - donme) * t / (2 * math.pi)),
             sunDir=tuple(S.sun_dir), gunes=float(gunes_siddet), ayar=(km, yildiz, sehir, parlama),
             ayar2=(bulut, poz, 3.0, kabartma))

    def ciz_arka(R_, S_, cam):
        import gercekci as G
        prog, vao = arka.program(R_, "dunya", FS_DUNYA)
        t1, t2, t3 = _doku(R_)
        R_.ctx.enable(R_.mgl.DEPTH_TEST)
        R_.ctx.depth_func = "<="
        R_.ctx.disable(R_.mgl.BLEND)
        t1.use(5); t2.use(6); t3.use(7); arka.doku3d(R_).use(8)
        arka.ayarla(prog, yuzeyT=5, ekT=6, bulutT=7, gur=8, seed=float(G._SEED[0]), **P)
        prog["donme"].write(np.ascontiguousarray(rot.T, np.float32).tobytes())
        arka.kamera(prog, cam)
        vao.render(R_.mgl.TRIANGLES, vertices=3)
        R_.ctx.depth_func = "<"
        R_.ctx.enable(R_.mgl.BLEND)

    S.arka = ciz_arka
    return S


def _alan_cizgisi(L, faz, R, n=120):
    """dipol alan cizgisi: r = L R cos^2(enlem), manyetik eksen y."""
    pts = []
    for lat in np.linspace(-1.35, 1.35, n):
        r = L * R * math.cos(lat) ** 2
        if r < R * 1.005:
            continue
        pts.append((r * math.cos(lat) * math.cos(faz), r * math.sin(lat), r * math.cos(lat) * math.sin(faz)))
    return np.array(pts)


def alan_cizgileri(S, merkez=(0.0, 0.0, 0.0), R=6371.0, gorunurluk=1.0, Lar=(2.0, 2.9, 4.1), n_boylam=6,
                   kalinlik=None, egim=0.18, t=0.0, renk=(0.25, 0.75, 1.0)):
    """manyetik alan cizgileri: ince, soluk camgobegi tuplar (mesh onbellekli; her karede yeniden uretilmez)."""
    from gercekci import Mat, TRS, rz, ry, m_tube
    if gorunurluk <= 0.003:
        return
    kal = kalinlik if kalinlik is not None else R * 0.0022
    M = TRS(tuple(merkez), (rz(egim) @ ry(0.03 * t))[:3, :3])
    for i, L in enumerate(Lar):
        for j in range(n_boylam):
            faz = j * 2 * math.pi / n_boylam + i * 0.31
            key = "na_alan_%d_%d_%.3f_%d" % (i, j, L, n_boylam)
            pts = _alan_cizgisi(L, faz, R)
            a = 0.32 * gorunurluk * (1.0 - 0.15 * i)
            S.add((key, lambda pts=pts: m_tube(pts, kal, 6)), M,
                  Mat(tuple(c * 0.2 for c in renk), 1.0, emi=tuple(c * 0.9 for c in renk), alpha=a, add=True, cast=False))
