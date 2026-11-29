"""Hacimsel bulut denizi + irtifaya gore gokyuzu (2026-11-29, ucak Short'u gorsel iyilestirme).

Ray-marching: yatay bir bulut tabakasi (taban..tepe, metre) 128^3 Perlin-Worley / Worley dokusundan (arka.py) yogunluk
alir: kaplama haritasi (2B, cok olcekli) x yukseklik profili (kumulus: yuvarlak tepe, duz taban; stratokumulus: ince,
yayvan) x sekil gurultusu, kenarlarda ince ayrinti erozyonu (tepe kabarik, taban lifli). Isik: gunese 6 adimli isik
yuruyusu, Beer + "powder" (kenar karartma), 3 oktavli coklu sacilma yaklasimi, cift loblu Henyey-Greenstein (gunese
karsi gumus kenar), yukseklige gore gok ortam isigi (ust aydinlik, alt mavi-gri golge). Bulut boşluklarından irtifa
kadar asagida pusla soluklasan yer (okyanus/kara) ve uzerinde bulut golgesi gorunur. Hava perspektifi (uzakta ufuk
pusuna karisma). Sprite / disk yok: yuvarlak sinir hic olusmaz. Renkler notr beyaz-gri-mavi (sepya/kahverengi yok).

Kullanim (gercekci.Sahne ile):
    import bulut
    S = Sahne(); bulut.bulut_denizi(S, irtifa=11000, taban=6500, tepe=8300, kaplama=0.62, t=t)
    ... ucak ekle ...;  img = ciz(S, cam, t)
Alcakta (kalkis / inis): bulut.bulut_denizi(S, irtifa=30, taban=1600, tepe=2600, kaplama=0.45, tip=1.0, yer=False)
    yer=False: yer duzlemini motorun nesneleri (pist, cevre) cizer; shader yalniz gok + bulut.
Parametreler: `olcek` (ic cozunurluge gore bulut tamponu; 1.0 varsayilan = dogrudan ana tampona; < 1 ise ara doku + bikubik buyutme), `adim` (ana adim),
`parlaklik` (beyaz tepe sinirini PARLAMA YOK kuralinin altinda tutar), `gunes` (yon), `ruzgar` (m/sn, x/z).
"""
import math
import numpy as np
import arka

FS_BULUT = """
#version 330
""" + arka.GLSL_ISIN + """
uniform sampler3D gur;
uniform vec4 katman;      // taban, tepe, kaplama, tip (0 strato .. 1 kumulus)
uniform vec4 olc;         // kaplama olcegi (m), sekil olcegi (m), ayrinti olcegi (m), sonum (1/m)
uniform vec3 ruzgar;      // gurultu ofseti (m)
uniform vec3 sunDir; uniform vec3 sunCol;
uniform vec3 gokZen; uniform vec3 gokUfuk; uniform vec3 pusRenk;
uniform vec4 yerP;        // y, acik(1)/kapali(0), pus yogunlugu (1/m), su orani
uniform vec4 ayar;        // ana adim sayisi, en uzak mesafe (m), parlaklik, ortam
uniform float seed; uniform float gunesDisk;
in vec2 uv; out vec4 frag;

float remap(float x, float a, float b, float c, float d){ return c + (x - a)/(b - a)*(d - c); }
// duz trilinear ornek (Hermite texel yumusatmasi denendi: texel merkezlerinde duzluk -> kare teras; kullanilmaz)
vec4 T3(vec3 p){ return texture(gur, p); }

float kaplamaAl(vec2 xz){
  vec2 q = (xz + ruzgar.xz)/olc.x;
  float a = T3(vec3(q, 0.37)).r;
  float b = T3(vec3(q*2.7 + 0.31, 0.71)).r;
  float c = texture(gur, vec3(q*7.3 + 0.77, 0.13)).g;
  float w = a*0.55 + b*0.3 + c*0.15;                 // ~0.3..0.8
  float k = katman.z;
  return smoothstep(0.86 - k*0.62, 1.02 - k*0.52, w);
}

float profil(float h, float tip, float cov){
  // tepe yuksekligi kaplamaya bagli: kaplamanin yuksek oldugu cekirdekler daha uzun (kubbe), kenarlar alcak
  float tepe = mix(mix(0.30, 0.55, tip), mix(0.55, 1.0, tip), clamp(cov*1.15, 0.0, 1.0));
  float alt = smoothstep(0.0, mix(0.14, 0.06, tip), h);
  float x = clamp(h/tepe, 0.0, 1.0);
  float ust = 1.0 - smoothstep(0.35, 1.0, x);
  return alt*ust*step(h, tepe);
}

float yogunluk(vec3 p, bool ayrinti){
  float H = katman.y - katman.x;
  float h = (p.y - katman.x)/H;
  if (h <= 0.0 || h >= 1.0) return 0.0;
  float cov = kaplamaAl(p.xz);
  if (cov <= 0.002) return 0.0;
  vec3 q = (p + ruzgar)/olc.y;
  vec4 s = T3(q*vec3(1.0, 1.6, 1.0));
  float lf = s.g*0.625 + s.b*0.25 + s.a*0.125;
  float base = remap(s.r, lf - 1.0, 1.0, 0.0, 1.0);
  float pr = profil(h, katman.w, cov);
  // Nubis: yukseklik egimi kaplama esigine girer -> yuvarlak kubbe, dikey duvar yok
  float c = cov*pr;
  float d = clamp(remap(base, 1.0 - c, 1.0, 0.0, 1.0), 0.0, 1.0) * c;
  if (d <= 0.0) return 0.0;
  if (ayrinti){
    vec3 r = (p + ruzgar*1.3 + vec3(0.0, -ruzgar.x*0.08, 0.0))/olc.z;
    // iki donuk / olcekli ornek: doku izgarasi eksen hizali basamak olarak gorunmesin
    const mat3 D1 = mat3(0.788, -0.407, 0.462,  0.564, 0.774, -0.287,  -0.241, 0.485, 0.840);
    const mat3 D2 = mat3(0.36, 0.48, -0.80,  -0.80, 0.60, 0.0,  0.48, 0.64, 0.60);
    vec4 e = T3(D1*r)*0.62 + T3(D2*r*1.73 + 0.37)*0.38;
    // yalniz yumusak kanallar (4 / 8 hucreli Worley fbm): 16-32 hucreli kanal texel olceginde kiriklar uretiyordu
    float hf = e.g*0.7 + e.b*0.3;
    hf = mix(1.0 - hf, hf, clamp(h*4.0, 0.0, 1.0));          // taban lifli, tepe kabarik
    d = clamp(remap(d, hf*0.5, 1.0, 0.0, 1.0), 0.0, 1.0);
  }
  return d;
}

float HG(float c, float g){ float g2 = g*g; return (1.0 - g2)/(12.566371*pow(max(1.0 + g2 - 2.0*g*c, 1e-4), 1.5)); }
float faz(float c, float s){ return mix(HG(c, 0.6*s), HG(c, -0.2*s), 0.45) + 0.02; }

vec3 gok(vec3 d){
  float h = d.y;
  float u = pow(clamp(h, 0.0, 1.0), 0.42);
  vec3 c = mix(gokUfuk, gokZen, u);
  c = mix(c, pusRenk, smoothstep(0.05, -0.04, h));               // ufkun altinda pus bandi
  float sd = max(dot(d, sunDir), 0.0);
  c += sunCol * (0.018*pow(sd, 6.0) + 0.06*pow(sd, 90.0));
  c += sunCol * smoothstep(0.99985, 0.99993, sd) * gunesDisk;
  return c;
}

vec3 yerRenk(vec3 p){
  vec2 q = p.xz/42000.0;
  float a = texture(gur, vec3(q, 0.55)).r*0.6 + texture(gur, vec3(q*3.3, 0.21)).r*0.4;
  float kara = smoothstep(yerP.w - 0.03, yerP.w + 0.03, a);
  float t2 = texture(gur, vec3(q*11.0, 0.9)).r;
  vec3 su = mix(vec3(0.010, 0.026, 0.055), vec3(0.016, 0.04, 0.07), t2);
  vec3 kr = mix(vec3(0.035, 0.05, 0.025), vec3(0.075, 0.07, 0.05), smoothstep(0.35, 0.75, t2));
  return mix(su, kr, kara);
}

void main(){
  vec3 d = isin(uv);
  vec2 fc = gl_FragCoord.xy + vec2(5.588238, 3.7)*floor(seed*3.0);      // alt ornek basina kayik IGN
  float jit = fract(52.9829189*fract(dot(fc, vec2(0.06711056, 0.00583715))));
  vec3 bg = gok(d);
  float yerMes = -1.0;
  if (yerP.y > 0.5 && d.y < -1e-4){
    yerMes = (yerP.x - eye.y)/d.y;
    vec3 gp = eye + d*yerMes;
    float t = (0.5*(katman.x + katman.y) - gp.y)/max(sunDir.y, 0.05);
    float golge = 1.0 - 0.75*kaplamaAl(gp.xz + sunDir.xz*t);
    vec3 g = yerRenk(gp) * sunCol * max(sunDir.y, 0.0) * golge * 0.32 + yerRenk(gp)*gokZen*0.6;
    float pus = 1.0 - exp(-yerMes*yerP.z);
    bg = mix(g, pusRenk, pus);
  }
  // bulut tabakasi araligi
  float t0, t1;
  float ty0 = (katman.x - eye.y)/d.y, ty1 = (katman.y - eye.y)/d.y;
  if (abs(d.y) < 1e-5){ if (eye.y > katman.x && eye.y < katman.y){ t0 = 0.0; t1 = ayar.y; } else { t0 = 1.0; t1 = 0.0; } }
  else { t0 = max(min(ty0, ty1), 0.0); t1 = min(max(ty0, ty1), ayar.y); }
  if (yerMes > 0.0) t1 = min(t1, yerMes);
  vec3 col = vec3(0.0); float T = 1.0; float tw = 0.0, ww = 0.0;
  if (t1 > t0){
    float mu = dot(d, sunDir);
    float sig = olc.w;
    float N = ayar.x;
    float span = t1 - t0;
    float ds = clamp(span/N, 15.0, 160.0);
    float t = t0 + ds*jit;
    float H = katman.y - katman.x;
    int bos = 0;
    for (int i = 0; i < 400; i++){
      if (t >= t1 || T < 0.006) break;
      float dd = ds*(1.0 + clamp((t - 20000.0)/40000.0, 0.0, 3.0)); // uzakta seyrek
      vec3 p = eye + d*t;
      float r = yogunluk(p, false);
      if (r <= 0.0){ t += dd*1.6; continue; }
      float rho = yogunluk(p, true);
      if (rho > 0.003){
        // isik yuruyusu (ucuz yogunluk)
        float od = 0.0; float lt = 0.0; float st = 40.0;
        for (int k = 0; k < 6; k++){
          lt += st*(0.75 + 0.25*jit);
          od += yogunluk(p + sunDir*lt, k < 2) * st;
          st *= 1.9;
        }
        od *= sig;
        float h = (p.y - katman.x)/H;
        vec3 Ls = vec3(0.0); float a = 1.0, b = 1.0, c = 1.0;
        for (int o = 0; o < 3; o++){ Ls += a*exp(-b*od)*faz(mu, c); a *= 0.42; b *= 0.3; c *= 0.55; }
        float powder = 1.0 - 0.6*exp(-rho*sig*260.0);
        vec3 amb = mix(vec3(0.33, 0.38, 0.47), vec3(0.78, 0.86, 1.0), smoothstep(0.0, 1.0, h)) * (0.12 + gokZen.b*0.9) * ayar.w;
        vec3 S = (sunCol*Ls*12.566*0.62*powder + amb) * ayar.z;
        float se = rho*sig;
        float tr = exp(-se*dd);
        float hava = exp(-t*yerP.z*0.55);
        vec3 Sint = S*(1.0 - tr);
        col += T*hava*Sint;
        float w = T*(1.0 - tr);
        tw += t*w; ww += w;
        T *= tr;
      }
      t += dd;
    }
  }
  float teff = ww > 1e-5 ? tw/ww : 0.0;
  float airl = 1.0 - exp(-teff*yerP.z*0.55);
  col += (1.0 - T)*pusRenk*airl;
  frag = vec4(col + T*bg, 1.0);
}
"""


def gok_renkleri(irtifa):
    """irtifa (m) -> (zenit, ufuk, pus) dogrusal renkler. Yukarida koyu lacivert zenit, ufukta soluk mavi pus."""
    k = max(0.0, min(1.0, irtifa / 11000.0))
    zen = tuple(a * (1 - k) + b * k for a, b in zip((0.10, 0.24, 0.62), (0.020, 0.065, 0.26)))
    ufk = tuple(a * (1 - k) + b * k for a, b in zip((0.52, 0.62, 0.78), (0.36, 0.50, 0.74)))
    pus = tuple(a * (1 - k) + b * k for a, b in zip((0.56, 0.64, 0.76), (0.42, 0.54, 0.74)))
    return zen, ufk, pus


def bulut_denizi(S, irtifa=11000.0, taban=6200.0, tepe=8200.0, kaplama=0.6, tip=0.55, t=0.0, gunes=None,
                 ruzgar=(14.0, 0.0, 5.0), olcek=1.0, adim=200, parlaklik=1.0, ortam=1.0, yer=True, yer_y=0.0,
                 pus=None, su=0.55, kaplama_olcek=26000.0, sekil_olcek=5200.0, ayrinti_olcek=420.0, sonum=0.05,
                 gunes_col=(2.6, 2.5, 2.35), gunes_disk=0.0, uzak=160000.0):
    """S'e arka plan (gok + bulut + yer) ve uyumlu gok/sis/ortam isigi ayarlarini yazar."""
    from gercekci import norm
    zen, ufk, prs = gok_renkleri(irtifa)
    S.sun_dir = norm(gunes if gunes is not None else (0.55, 0.42, -0.30))
    S.sun_col = tuple(gunes_col)
    S.sky_zen, S.sky_hor = zen, ufk
    # IBL alt yarikure: ust tarafta bulut denizi varsa parlak beyaz-gri, yoksa koyu yer
    ust = irtifa > tepe
    S.gnd = (1.25, 1.3, 1.38) if ust else (0.22, 0.24, 0.22)
    S.clouds = 0.0
    S.sun_disk = 0.0
    S.fog = (0.0, 0.0, 0.0, 0.0) if ust else S.fog
    S.fog_col = prs
    pus_y = pus if pus is not None else (2.2e-5 if ust else 6e-5)
    w = np.asarray(ruzgar, float) * t
    P = dict(katman=(taban, tepe, kaplama, tip), olc=(kaplama_olcek, sekil_olcek, ayrinti_olcek, sonum),
             ruzgar=tuple(w), sunDir=tuple(S.sun_dir), sunCol=tuple(S.sun_col), gokZen=zen, gokUfuk=ufk, pusRenk=prs,
             yerP=(yer_y, 1.0 if yer else 0.0, pus_y, su), ayar=(float(adim), float(uzak), parlaklik, ortam),
             gunesDisk=float(gunes_disk))

    def ciz_arka(R, S_, cam):
        import gercekci as G
        prog, vao = arka.program(R, "bulut", FS_BULUT)
        tam = olcek >= 0.999                 # tam cozunurluk: dogrudan ana tampona (ara kopya yok)
        if not tam:
            tex, fbo, w_, h_ = arka.ara_hedef(R, "bulut", olcek)
            fbo.use()
            R.ctx.viewport = (0, 0, w_, h_)
        R.ctx.disable(R.mgl.DEPTH_TEST)
        R.ctx.disable(R.mgl.BLEND)
        arka.doku3d(R).use(5)
        arka.ayarla(prog, gur=5, seed=float(G._SEED[0]), **P)
        arka.kamera(prog, cam)
        vao.render(R.mgl.TRIANGLES, vertices=3)
        if not tam:
            arka.kopyala(R, tex, w_, h_)
        R.ctx.enable(R.mgl.DEPTH_TEST)
        R.ctx.enable(R.mgl.BLEND)

    S.arka = ciz_arka
    return S
