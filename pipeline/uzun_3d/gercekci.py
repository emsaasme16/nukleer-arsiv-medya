"""Gercekci 3D motor (moderngl, EGL, yazilim GL'de de calisir). Bolum 2 ile eklendi.

Dunya koordinati METRE, y YUKARI. Kamera look-at. Ozellikler:
  - PBR benzeri malzeme (GGX speküler + Lambert, metal/purluluk), prosedurel dokular (beton, ahsap,
    fircalanmis metal, boyali panel, toprak/cim, seramik, su), emisyon
  - analitik gokyuzu (gunduz/alacakaranlik/gece; gunes, ay, yildiz, bulut), yarim kure ortam isigi,
    gokyuzunden spekuler yansima
  - yonlu isik golge haritasi (PCF), 4 nokta isik
  - ustel yukseklik sisi, su alti kostik deseni
  - SSAO (yarim cozunurluk), alan derinligi, bloom, ACES ton esleme, vinyet, gren (cv2 ile)
  - yumusak parcaciklar (buhar, duman, toz, kabarcik, isik noktalari)
Kullanim: S = Sahne(); S.add(mesh, M, Mat(...)); S.particles(...); img = render(S, cam)
"""
import math
import os
import numpy as np
import cv2

W, H = 1920, 1080
# KALITE=2 (2026-11-28 kalite testi): yalnizca ortam degiskeniyle acilir; yoksa her sey eskisiyle bire bir ayni.
KALITE = int(os.environ.get("KALITE", "1") or "1")
Q2 = KALITE >= 2
SHADOW = 4096 if Q2 else 2048
SS = float(os.environ.get("KALITE_SS", "1.0")) if Q2 else 1.0     # ic cozunurluk carpani (Lanczos ile kucultulur)
ALT = int(os.environ.get("KALITE_ALT", "4")) if Q2 else 1        # kare basina alt ornek (hareket bulanikligi + TAA)
_JIT = [0.0, 0.0]        # alt piksel kaydirma (cikis pikseli), yalnizca birikim() icinde sifirdan farkli
_SEED = [0.0]


def Q(a, b):
    """KALITE=2 ise b, degilse a."""
    return b if Q2 else a

# ----------------------------------------------------------------- matematik
def norm(v):
    v = np.asarray(v, np.float64)
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float64)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float64)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float64)


def TRS(pos=(0, 0, 0), R=None, s=1.0):
    if np.isscalar(s):
        s = (s, s, s)
    M = np.eye(4)
    M[:3, :3] = (R if R is not None else np.eye(3)) @ np.diag(s)
    M[:3, 3] = pos
    return M


def align(a, b, r):
    """a'dan b'ye uzanan, yaricapi r olan (birim silindir y -0.5..0.5) icin model matrisi."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    y = d / max(L, 1e-9)
    t = np.array([1.0, 0, 0]) if abs(y[0]) < 0.9 else np.array([0, 0, 1.0])
    x = norm(np.cross(y, t))
    z = np.cross(x, y)
    R = np.stack([x, y, z], 1)
    return TRS((a + b) / 2, R, (r, L, r))


def perspective(fovy, aspect, near, far):
    f = 1.0 / math.tan(fovy / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0],
                     [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
                     [0, 0, -1, 0]], np.float64)


def ortho(l, r, b, t, n, f):
    return np.array([[2 / (r - l), 0, 0, -(r + l) / (r - l)], [0, 2 / (t - b), 0, -(t + b) / (t - b)],
                     [0, 0, -2 / (f - n), -(f + n) / (f - n)], [0, 0, 0, 1]], np.float64)


def look_at(eye, tgt, up=(0, 1, 0)):
    f = norm(np.asarray(tgt, float) - np.asarray(eye, float))
    s = norm(np.cross(f, up))
    u = np.cross(s, f)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = s, u, -f
    M[:3, 3] = -M[:3, :3] @ np.asarray(eye, float)
    return M


class Cam:
    def __init__(self, eye, tgt, fov=40.0, near=0.05, far=5000.0, up=(0, 1, 0), roll=0.0,
                 focus=None, aperture=0.0):
        self.eye = np.asarray(eye, np.float64)
        self.tgt = np.asarray(tgt, np.float64)
        up = np.asarray(up, float)
        if roll:
            f = norm(self.tgt - self.eye)
            c, s = math.cos(roll), math.sin(roll)
            up = up * c + np.cross(f, up) * s
        self.fov = math.radians(fov)
        self.near, self.far = near, far
        self.V = look_at(self.eye, self.tgt, up)
        self.P = perspective(self.fov, W / H, near, far)
        if _JIT[0] or _JIT[1]:           # KALITE=2: alt piksel titretme (TAA birikimi)
            P = self.P.copy()
            P[0] += (2.0 * _JIT[0] / W) * P[3]
            P[1] += (-2.0 * _JIT[1] / H) * P[3]
            self.P = P
        self.VP = self.P @ self.V
        self.focus = focus if focus is not None else float(np.linalg.norm(self.tgt - self.eye))
        self.aperture = aperture          # 0: keskin; 1: belirgin alan derinligi
        self.right = self.V[0, :3].copy()
        self.upv = self.V[1, :3].copy()
        self.fwd = -self.V[2, :3].copy()

    def project(self, p):
        p = np.asarray(p, np.float64)
        c = self.VP @ np.append(p, 1.0)
        if c[3] <= 1e-6:
            return None
        return ((c[0] / c[3] * 0.5 + 0.5) * W, (1 - (c[1] / c[3] * 0.5 + 0.5)) * H, c[3])


def lerp(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def cam_lerp(c0, c1, t, **kw):
    """iki kamera arasinda (goz/hedef) yumusak gecis."""
    return Cam(lerp(c0[0], c1[0], t), lerp(c0[1], c1[1], t), fov=c0[2] * (1 - t) + c1[2] * t, **kw)


# ----------------------------------------------------------------- malzeme
PAT = {"duz": 0, "beton": 1, "ahsap": 2, "fircali": 3, "su": 4, "boya": 5, "toprak": 6, "seramik": 7,
       "kafes": 8, "cim": 9, "asfalt": 10, "plastik": 11, "kagit": 12, "karton": 13,
       # yalniz KALITE=2 golgelendiricisinde (cevre.py, 2026-11-29 agac / yesil alan): normal uzunlugu kodlu desenler
       "yaprak": 14, "igne": 15, "arazi": 16, "kiyi": 19, "su_sig": 20, "kabuk": 21, "ot2": 22, "orman": 23,
       "yolkenari": 24}


class Mat:
    __slots__ = ("col", "rough", "metal", "pat", "scale", "emi", "alpha", "add", "cast")

    def __init__(self, col=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, pat="duz", scale=1.0, emi=(0, 0, 0),
                 alpha=1.0, add=False, cast=True):
        self.col = tuple(col)
        self.rough, self.metal = rough, metal
        self.pat = PAT[pat] if isinstance(pat, str) else pat
        self.scale = scale
        self.emi = tuple(emi)
        self.alpha = alpha
        self.add = add
        self.cast = cast

    def but(self, **kw):
        m = Mat(self.col, self.rough, self.metal, self.pat, self.scale, self.emi, self.alpha, self.add, self.cast)
        for k, v in kw.items():
            if k == "pat" and isinstance(v, str):
                v = PAT[v]
            setattr(m, k, v)
        return m


def srgb(c):
    """0-255 sRGB -> dogrusal 0-1"""
    c = np.asarray(c, float) / 255.0
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


# ----------------------------------------------------------------- mesh uretimi (konum + normal)
def m_box():
    tris = []
    for ax in range(3):
        for sgn in (-1, 1):
            n = np.zeros(3)
            n[ax] = sgn
            u = np.zeros(3)
            u[(ax + 1) % 3] = 1
            v = np.cross(n, u)
            c = n * 0.5
            p = [c + (-u - v) * 0.5, c + (u - v) * 0.5, c + (u + v) * 0.5, c + (-u + v) * 0.5]
            for i in (0, 1, 2, 0, 2, 3):
                tris.append((*p[i], *n))
    return np.array(tris, np.float32)


def m_sphere(seg=32, rings=18):
    v = []
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(seg + 1):
            ph = 2 * math.pi * j / seg
            n = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            v.append(n + n)
    v = np.array(v, np.float32)
    idx = []
    for i in range(rings):
        for j in range(seg):
            a = i * (seg + 1) + j
            b = a + seg + 1
            idx += [a, a + 1, b, a + 1, b + 1, b]
    return v[np.array(idx)]


def m_lathe(profile, seg=48, smooth=True, cap0=False, cap1=False):
    """profile: [(r, y), ...] alttan uste. y ekseni etrafinda dondurulmus yuzey."""
    pr = np.asarray(profile, float)
    n = len(pr)
    # profil normalleri (2D)
    nr = np.zeros((n, 2))
    for i in range(n):
        a = pr[max(i - 1, 0)]
        b = pr[min(i + 1, n - 1)]
        d = b - a
        nn = np.array([d[1], -d[0]])
        nr[i] = nn / (np.linalg.norm(nn) + 1e-12)
    tris = []
    for j in range(seg):
        a0 = 2 * math.pi * j / seg
        a1 = 2 * math.pi * (j + 1) / seg
        for i in range(n - 1):
            quad = []
            for (ii, aa) in ((i, a0), (i, a1), (i + 1, a1), (i + 1, a0)):
                r, y = pr[ii]
                if smooth:
                    nx, ny = nr[ii]
                else:
                    d = pr[i + 1] - pr[i]
                    nn = np.array([d[1], -d[0]])
                    nn /= np.linalg.norm(nn) + 1e-12
                    nx, ny = nn
                c, s = math.cos(aa), math.sin(aa)
                quad.append((r * c, y, r * s, nx * c, ny, nx * s))
            for k in (0, 2, 1, 0, 3, 2):
                tris.append(quad[k])
        for cap, (r, y), ny in ((cap0, pr[0], -1.0), (cap1, pr[-1], 1.0)):
            if cap and r > 0:
                p0 = (0, y, 0, 0, ny, 0)
                p1 = (r * math.cos(a0), y, r * math.sin(a0), 0, ny, 0)
                p2 = (r * math.cos(a1), y, r * math.sin(a1), 0, ny, 0)
                tris += [p0, p1, p2] if ny > 0 else [p0, p2, p1]
    return np.array(tris, np.float32)


def m_cyl(seg=32, cap=True):
    return m_lathe([(1, -0.5), (1, 0.5)], seg, smooth=True, cap0=cap, cap1=cap)


def m_torus(R=1.0, r=0.2, seg=48, sides=16):
    tris = []

    def P(i, j):
        a = 2 * math.pi * i / seg
        b = 2 * math.pi * j / sides
        cx, cz = math.cos(a), math.sin(a)
        n = np.array([math.cos(b) * cx, math.sin(b), math.cos(b) * cz])
        p = np.array([cx * R, 0, cz * R]) + n * r
        return (*p, *n)
    for i in range(seg):
        for j in range(sides):
            a, b, c, d = P(i, j), P(i + 1, j), P(i, j + 1), P(i + 1, j + 1)
            tris += [a, c, b, b, c, d]
    return np.array(tris, np.float32)


def m_tube(path, r, sides=12):
    """path (N,3) boyunca sabit yaricapli boru (tel, yay)."""
    path = np.asarray(path, float)
    N = len(path)
    rings = []
    prev = None
    for i in range(N):
        tg = norm(path[min(i + 1, N - 1)] - path[max(i - 1, 0)])
        if prev is None:
            t = np.array([0, 1.0, 0]) if abs(tg[1]) < 0.9 else np.array([1.0, 0, 0])
            nx = norm(np.cross(tg, t))
        else:
            nx = norm(prev - tg * np.dot(prev, tg))
        prev = nx
        ny = np.cross(tg, nx)
        row = []
        for j in range(sides + 1):
            a = 2 * math.pi * j / sides
            nn = nx * math.cos(a) + ny * math.sin(a)
            row.append((*(path[i] + nn * r), *nn))
        rings.append(row)
    tris = []
    for i in range(N - 1):
        for j in range(sides):
            a, b, c, d = rings[i][j], rings[i + 1][j], rings[i][j + 1], rings[i + 1][j + 1]
            tris += [a, b, c, c, b, d]
    return np.array(tris, np.float32)


def m_plane(n=1):
    """xz duzlemi, -0.5..0.5, normal +y; n x n bolum."""
    tris = []
    for i in range(n):
        for j in range(n):
            x0, x1 = -0.5 + i / n, -0.5 + (i + 1) / n
            z0, z1 = -0.5 + j / n, -0.5 + (j + 1) / n
            p = [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
            for k in (0, 2, 1, 0, 3, 2):
                tris.append((*p[k], 0, 1, 0))
    return np.array(tris, np.float32)


def m_hyperboloid(r_base, r_throat, r_top, h, y_throat, seg=64, rows=40, wall=0.0):
    """dogal cekisli sogutma kulesi kabugu (dis yuzey; wall>0 ise ic yuzey de)."""
    prof = []
    for i in range(rows + 1):
        y = h * i / rows
        if y <= y_throat:
            k = y / y_throat
            r = r_throat + (r_base - r_throat) * (1 - k) ** 1.6
        else:
            k = (y - y_throat) / (h - y_throat)
            r = r_throat + (r_top - r_throat) * k ** 1.8
        prof.append((r, y))
    out = m_lathe(prof, seg)
    if wall > 0:
        inner = [(r - wall, y) for r, y in prof][::-1]
        out = np.concatenate([out, m_lathe(inner, seg)])
        # ust kenar
        rt = prof[-1][0]
        out = np.concatenate([out, m_lathe([(rt - wall, h), (rt, h)], seg)])
    return out


# ----------------------------------------------------------------- golgelendiriciler
_NOISE = """
float hash(vec3 p){ p = fract(p*0.3183099+.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float noise(vec3 x){ vec3 i=floor(x); vec3 f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(hash(i+vec3(0,0,0)),hash(i+vec3(1,0,0)),f.x), mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x), mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=0.5, s=0.0; for(int i=0;i<4;i++){ s+=a*noise(p); p=p*2.03+vec3(1.7,9.2,3.1); a*=0.5; } return s; }
"""

_SKY = """
uniform vec3 sunDir; uniform vec3 sunCol; uniform vec3 skyZen; uniform vec3 skyHor; uniform vec3 gndCol;
uniform vec4 skyMisc;   // x: yildiz, y: bulut, z: gunes diski, w: ay
uniform vec3 moonDir;
vec3 skyColor(vec3 d, float rough){
  float h = d.y;
  vec3 c = mix(skyHor, skyZen, pow(clamp(h,0.0,1.0), 0.45));
  c = mix(c, gndCol*0.6, smoothstep(0.0,-0.12,h));
  float sd = max(dot(d, sunDir), 0.0);
  c += sunCol * (pow(sd, 8.0)*0.08 + pow(sd, 64.0)*0.25) * (1.0-rough*0.5);
  return c;
}
"""

VS_MAIN = """
#version 330
uniform mat4 VP; uniform mat4 LVP;
in vec3 in_pos; in vec3 in_nrm;
in vec4 m0; in vec4 m1; in vec4 m2; in vec4 m3;
in vec4 i_col; in vec4 i_pbr; in vec4 i_emi;
out vec3 v_w; out vec3 v_n; out vec3 v_lp; out vec4 v_col; out vec4 v_pbr; out vec4 v_emi; out vec4 v_ls; out vec3 v_ln;
void main(){
  mat4 M = mat4(m0, m1, m2, m3);
  vec4 w = M * vec4(in_pos, 1.0);
  v_w = w.xyz; v_lp = in_pos; v_ln = in_nrm;
  v_n = transpose(inverse(mat3(M))) * in_nrm;
  v_col = i_col; v_pbr = i_pbr; v_emi = i_emi;
  v_ls = LVP * w;
  gl_Position = VP * w;
}
"""

FS_MAIN = """
#version 330
uniform vec3 eye; uniform float time;
uniform sampler2DShadow shadowMap; uniform float shadowOn; uniform float shadowBias;
uniform vec4 fogP; uniform vec3 fogCol;           // fogP: yogunluk, yukseklik azalmasi, taban y, en cok
uniform vec4 caus;                                // kostik: guc, olcek, hiz, su yuzeyi y
uniform int nPL; uniform vec4 plPos[6]; uniform vec4 plCol[6];
uniform float ambK; uniform float envK;
""" + _NOISE + _SKY + """
in vec3 v_w; in vec3 v_n; in vec3 v_lp; in vec4 v_col; in vec4 v_pbr; in vec4 v_emi; in vec4 v_ls; in vec3 v_ln;
out vec4 frag;
const float PI = 3.14159265;
float D_GGX(float NoH, float a){ NoH=clamp(NoH,0.0,1.0); float a2=a*a; float d=NoH*NoH*(a2-1.0)+1.0; return a2/(PI*d*d+1e-6); }
float G_S(float NoV, float NoL, float r){ float k=(r+1.0)*(r+1.0)/8.0; return (NoV/(NoV*(1.0-k)+k))*(NoL/(NoL*(1.0-k)+k)); }
vec3 F_S(float c, vec3 F0){ return F0 + (1.0-F0)*pow(clamp(1.0-c,0.0,1.0), 5.0); }
float shadowF(vec3 N, vec3 L){
  if (shadowOn < 0.5) return 1.0;
  vec3 p = v_ls.xyz / v_ls.w * 0.5 + 0.5;
  if (p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0||p.z>1.0) return 1.0;
  float b = shadowBias * (1.0 + 2.0*(1.0-max(dot(N,L),0.0)));
  float s = 0.0; float tx = 1.0/2048.0;
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) s += texture(shadowMap, vec3(p.xy+vec2(i,j)*tx*1.2, p.z-b));
  return s/9.0;
}
void main(){
  vec3 N = v_n; if (dot(N,N) < 1e-12) N = vec3(0.0,1.0,0.0); N = normalize(N);
  vec3 V = normalize(eye - v_w);
  if (dot(N, V) < 0.0) N = -N;
  vec3 base = v_col.rgb; float alpha = v_col.a;
  float rough = v_pbr.x, metal = v_pbr.y; int pat = int(v_pbr.z+0.5); float sc = v_pbr.w;
  vec3 P = v_w * sc; vec3 LP = v_lp * sc;
  float ao = 1.0;
  if (pat==1){ // beton
    float n1 = fbm(P*1.3), n2 = noise(P*9.0);
    base *= 0.78 + 0.32*n1 + 0.08*n2;
    base *= 1.0 - 0.18*smoothstep(0.55,0.8,fbm(P*0.35+vec3(0,v_w.y*0.4*sc,0)));   // lekeler
    rough = clamp(rough + 0.1*(n2-0.5), 0.05, 1.0);
  } else if (pat==2){ // ahsap (yerel x boyunca damar)
    float g = fbm(vec3(LP.x*0.6, LP.y*9.0, LP.z*9.0));
    float ring = sin((LP.y*14.0 + LP.z*6.0 + g*7.0))*0.5+0.5;
    base *= mix(0.72, 1.12, ring) * (0.9 + 0.2*noise(vec3(LP.x*30.0, LP.y*2.0, LP.z*2.0)));
    rough = clamp(rough + 0.15*(g-0.5), 0.1, 1.0);
  } else if (pat==3){ // fircalanmis metal (yerel y boyunca)
    float s = noise(vec3(LP.x*180.0, LP.y*1.5, LP.z*180.0));
    base *= 0.9 + 0.12*s; rough = clamp(rough + 0.12*(s-0.5), 0.05, 1.0);
  } else if (pat==5){ // boyali panel: yatay ek yerleri + kir
    float f = fract(LP.y*1.0);
    float seam = smoothstep(0.0,0.02,f)*(1.0-smoothstep(0.98,1.0,f));
    float fx = fract(LP.x*0.5 + LP.z*0.5);
    seam *= smoothstep(0.0,0.01,fx)*(1.0-smoothstep(0.99,1.0,fx));
    base *= (0.75 + 0.25*seam) * (0.9 + 0.15*fbm(P*0.8));
    base *= 1.0 - 0.15*smoothstep(0.5,0.9,fbm(vec3(P.x*0.3, P.y*2.0, P.z*0.3)));
  } else if (pat==6){ // toprak
    float n = fbm(P*0.7); base *= 0.7 + 0.5*n; rough = 0.95;
  } else if (pat==9){ // cim
    float n = fbm(P*0.5), m = noise(P*6.0);
    base = mix(base, base*vec3(1.25,1.1,0.6), n) * (0.8+0.3*m); rough = 0.95;
  } else if (pat==7){ // seramik (pelet): ince taneli
    float n = noise(P*400.0); base *= 0.85 + 0.3*n; rough = clamp(rough + 0.2*(n-0.5), 0.1, 1.0);
  } else if (pat==8){ // demet ust baslik: kare izgara delikleri (yerel xz)
    vec2 g = fract(LP.xz*17.0) - 0.5; float d = length(g);
    float hole = 1.0 - smoothstep(0.26, 0.32, d);
    if (abs(v_ln.y) > 0.5) { base *= 1.0 - 0.85*hole; ao *= 1.0 - 0.6*hole; }
  } else if (pat==10){ // asfalt
    float n = noise(P*30.0); base *= 0.8 + 0.4*n; rough = 0.9;
  } else if (pat==12){ // kagit
    base *= 0.95 + 0.06*noise(P*60.0);
  } else if (pat==13){ // karton
    base *= 0.85 + 0.2*fbm(P*3.0) + 0.05*noise(P*80.0);
  } else if (pat==4){ // su yuzeyi: dalgali normal
    float t = time;
    vec3 q = vec3(v_w.x, 0.0, v_w.z)*sc;
    float e = 0.02;
    float h0 = fbm(q*0.8 + vec3(t*0.15,0,t*0.11));
    float hx = fbm((q+vec3(e,0,0))*0.8 + vec3(t*0.15,0,t*0.11));
    float hz = fbm((q+vec3(0,0,e))*0.8 + vec3(t*0.15,0,t*0.11));
    N = normalize(N + vec3(-(hx-h0)/e, 0.0, -(hz-h0)/e)*0.35);
  }
  vec3 L = normalize(sunDir);
  float NoL = clamp(dot(N, L), 0.0, 1.0), NoV = clamp(dot(N, V), 1e-3, 1.0);
  vec3 Hh = normalize(L + V + vec3(0.0, 1e-5, 0.0));
  float NoH = clamp(dot(N, Hh), 0.0, 1.0), VoH = clamp(dot(V, Hh), 0.0, 1.0);
  float a = max(rough*rough, 0.002);
  vec3 F0 = mix(vec3(0.04), base, metal);
  vec3 F = F_S(VoH, F0);
  vec3 spec = D_GGX(NoH, a) * G_S(NoV, NoL, rough) * F / (4.0*NoV*max(NoL,1e-3)+1e-4);
  vec3 kd = (1.0 - F) * (1.0 - metal);
  float sh = shadowF(N, L);
  vec3 col = (kd*base/PI + spec) * sunCol * NoL * sh * PI;
  // nokta isiklar
  for (int i=0;i<6;i++){ if (i>=nPL) break;
    vec3 d = plPos[i].xyz - v_w; float dist = length(d); vec3 l = d/dist;
    float att = 1.0/(1.0 + dist*dist/(plPos[i].w*plPos[i].w));
    float nl = max(dot(N,l),0.0);
    vec3 hh = normalize(l+V+vec3(0.0,1e-5,0.0));
    vec3 sp = D_GGX(max(dot(N,hh),0.0), a)*G_S(NoV,nl,rough)*F_S(max(dot(V,hh),0.0),F0)/(4.0*NoV*max(nl,1e-3)+1e-4);
    col += (kd*base/PI + sp) * plCol[i].rgb * plCol[i].a * nl * att * PI;
  }
  // ortam: yarim kure + gokyuzu yansimasi
  float hemi = N.y*0.5+0.5;
  vec3 amb = mix(gndCol, mix(skyHor, skyZen, 0.5), hemi) * ambK;
  vec3 R = reflect(-V, N);
  vec3 Fr = F0 + (max(vec3(1.0-rough), F0) - F0) * pow(clamp(1.0-NoV,0.0,1.0), 5.0);
  vec3 env = skyColor(R, rough) * envK;
  float spAO = mix(1.0, 0.4, rough);
  col += (kd*base*amb + env*Fr*spAO) * ao;
  // su alti kostik
  if (caus.x > 0.0 && v_w.y < caus.w){
    vec3 q = v_w*caus.y + vec3(time*caus.z, 0, time*caus.z*0.7);
    float c1 = noise(q), c2 = noise(q*1.9+vec3(3.1));
    float cc = pow(clamp(1.0 - abs(c1-c2)*2.0, 0.0, 1.0), 8.0);
    col += base * cc * caus.x * max(N.y*0.6+0.4, 0.0);
  }
  col += v_emi.rgb * v_emi.a;
  // sis
  float dist = length(eye - v_w);
  float hf = exp(-max(v_w.y - fogP.z, 0.0)*fogP.y);
  float fog = clamp(1.0 - exp(-dist*fogP.x*hf), 0.0, fogP.w);
  vec3 fc = fogCol + sunCol*0.15*pow(max(dot(-V, L),0.0), 6.0);
  col = mix(col, fc, fog);
  frag = vec4(col*alpha, alpha);
}
"""

VS_SHADOW = """
#version 330
uniform mat4 LVP;
in vec3 in_pos;
in vec4 m0; in vec4 m1; in vec4 m2; in vec4 m3;
void main(){ mat4 M = mat4(m0,m1,m2,m3); gl_Position = LVP * M * vec4(in_pos,1.0); }
"""
FS_SHADOW = """
#version 330
void main(){}
"""

VS_GEO = """
#version 330
uniform mat4 VP; uniform mat4 V;
in vec3 in_pos; in vec3 in_nrm;
in vec4 m0; in vec4 m1; in vec4 m2; in vec4 m3;
out vec3 v_vn; out float v_d;
void main(){ mat4 M = mat4(m0,m1,m2,m3); vec4 w = M*vec4(in_pos,1.0);
  vec4 vp = V*w; v_d = -vp.z; v_vn = mat3(V)*(transpose(inverse(mat3(M)))*in_nrm);
  gl_Position = VP*w; }
"""
FS_GEO = """
#version 330
in vec3 v_vn; in float v_d;
out vec4 frag;
void main(){ vec3 n = normalize(v_vn); if (n.z < 0.0) n = -n; frag = vec4(n, v_d); }
"""

VS_FULL = """
#version 330
in vec2 in_xy; out vec2 uv;
void main(){ uv = in_xy*0.5+0.5; gl_Position = vec4(in_xy, 0.0, 1.0); }
"""
FS_SKY = """
#version 330
uniform mat4 invVP; uniform float time;
""" + _NOISE + _SKY + """
in vec2 uv; out vec4 frag;
void main(){
  vec4 a = invVP * vec4(uv*2.0-1.0, -1.0, 1.0); vec4 b = invVP * vec4(uv*2.0-1.0, 1.0, 1.0);
  vec3 d = normalize(b.xyz/b.w - a.xyz/a.w);
  vec3 c = skyColor(d, 0.0);
  float sd = max(dot(d, sunDir), 0.0);
  c += sunCol * smoothstep(0.9996, 0.99985, sd) * 30.0 * skyMisc.z;
  if (skyMisc.w > 0.0){
    float md = dot(d, normalize(moonDir));
    float disk = smoothstep(0.99965, 0.9998, md);
    float tex = 0.75 + 0.25*noise(d*900.0);
    c += vec3(0.9,0.92,1.0) * disk * tex * 3.0 * skyMisc.w;
    c += vec3(0.25,0.3,0.45) * pow(max(md,0.0), 400.0) * 0.5 * skyMisc.w;
  }
  if (skyMisc.x > 0.0 && d.y > 0.0){
    vec3 g = floor(d*420.0);
    float s = hash(g);
    float st = step(0.9986, s) * (0.5 + 0.5*sin(time*2.0 + s*90.0)) * smoothstep(0.0, 0.25, d.y);
    c += vec3(0.8,0.85,1.0) * st * skyMisc.x * 0.9;
  }
  if (skyMisc.y > 0.0 && d.y > 0.0){
    vec2 p = d.xz / (d.y + 0.15) * 1.2 + vec2(time*0.01, 0.0);
    float cl = smoothstep(0.45, 0.85, fbm(vec3(p*1.4, time*0.02)));
    vec3 cc = mix(skyHor*1.1, sunCol*0.25 + skyZen*0.6, 0.5);
    c = mix(c, cc, cl * skyMisc.y * smoothstep(0.0, 0.2, d.y));
  }
  frag = vec4(c, 1.0);
}
"""

FS_SSAO = """
#version 330
uniform sampler2D geo; uniform mat4 P; uniform float radius; uniform vec2 px;
in vec2 uv; out vec4 frag;
""" + _NOISE + """
vec3 viewPos(vec2 t){ vec4 g = texture(geo, t); float d = g.a; if (d <= 0.0) return vec3(0,0,-1e6);
  vec2 ndc = t*2.0-1.0; return vec3(ndc.x*d/P[0][0], ndc.y*d/P[1][1], -d); }
void main(){
  vec4 g = texture(geo, uv);
  if (g.a <= 0.0){ frag = vec4(1.0); return; }
  vec3 p = viewPos(uv); vec3 n = normalize(g.xyz);
  float occ = 0.0; float say = 0.0; float rr = radius * clamp(g.a*0.08, 0.15, 3.0);
  float ang = hash(vec3(gl_FragCoord.xy, 1.0))*6.2831;
  for (int i=0;i<12;i++){
    float fi = float(i);
    float th = ang + fi*2.39996; float rad = rr * (0.2 + 0.8*fract(fi*0.618+0.3));
    vec3 t = normalize(cross(n, vec3(0.0,0.0,1.0)+vec3(0.01,0.02,0.0)));
    vec3 bt = cross(n, t);
    vec3 dir = normalize(t*cos(th) + bt*sin(th) + n*(0.4+0.6*fract(fi*0.371)));
    vec3 s = p + dir*rad;
    vec4 c = P*vec4(s,1.0); vec2 st = c.xy/c.w*0.5+0.5;
    float ol = 1.0;                  // ekran disina dusen ornek atilmaz, ekrana girene dek kisaltilir (kenarda cerceve, yakinda benek olmasin)
    for (int k=0; k<7 && (st.x<0.0||st.x>1.0||st.y<0.0||st.y>1.0); k++){
      ol *= 0.6; s = p + dir*rad*ol; c = P*vec4(s,1.0); st = c.xy/c.w*0.5+0.5;
    }
    if (st.x<0.0||st.x>1.0||st.y<0.0||st.y>1.0) continue;
    say += 1.0;
    float sd = texture(geo, st).a; if (sd <= 0.0) continue;
    float diff = (-s.z) - sd;
    occ += step(0.02*rr*ol, diff) * smoothstep(0.0, 1.0, rr*ol/abs(diff));
  }
  frag = vec4(vec3(1.0 - occ/max(say, 3.0)), 1.0);
}
"""

VS_PART = """
#version 330
uniform mat4 VP; uniform vec3 camR; uniform vec3 camU;
in vec2 in_xy;
in vec4 p_pos; in vec4 p_col; in vec4 p_par;
out vec2 v_uv; out vec4 v_col; out vec4 v_par; out vec3 v_w;
void main(){
  float s = p_pos.w; float rot = p_par.z;
  vec2 q = vec2(in_xy.x*cos(rot)-in_xy.y*sin(rot), in_xy.x*sin(rot)+in_xy.y*cos(rot));
  vec3 w = p_pos.xyz + (camR*q.x + camU*q.y)*s;
  v_uv = in_xy; v_col = p_col; v_par = p_par; v_w = w;
  gl_Position = VP*vec4(w,1.0);
}
"""
FS_PART = """
#version 330
uniform vec3 eye; uniform vec4 fogP; uniform vec3 fogCol;
""" + _NOISE + """
in vec2 v_uv; in vec4 v_col; in vec4 v_par; in vec3 v_w;
out vec4 frag;
void main(){
  float r = length(v_uv);
  if (r > 1.0) discard;
  float a;
  int kind = int(v_par.x+0.5);
  if (kind == 1){       // duman/buhar: gurultulu yumusak
    float n = fbm(vec3(v_uv*1.6 + v_par.y, v_par.y*0.3));
    a = smoothstep(1.0, 0.1, r) * (0.35 + 0.9*n);
    a = clamp(a, 0.0, 1.0);
  } else if (kind == 2){ // kabarcik: halka
    a = smoothstep(1.0, 0.85, r) * smoothstep(0.55, 0.85, r) + 0.15*smoothstep(1.0,0.0,r);
  } else {               // isik noktasi / toz
    a = pow(max(1.0 - r, 0.0), 2.2);
  }
  float dist = length(eye - v_w);
  float fog = clamp(1.0 - exp(-dist*fogP.x), 0.0, fogP.w);
  vec3 c = mix(v_col.rgb, fogCol, fog*0.7);
  float al = a * v_col.a;
  frag = vec4(c*al, v_par.w > 0.5 ? 0.0 : al);
}
"""


# ----------------------------------------------------------------- KALITE=2 golgelendirici turevleri
# Varsayilan golgelendiriciler (yukarida) degismez; asagidakiler yalnizca Q2'de derlenir.
_POI = """
const vec2 POI[16] = vec2[](vec2(-0.942,-0.399), vec2(0.946,-0.769), vec2(-0.094,-0.929), vec2(0.345,0.294),
  vec2(-0.916,0.458), vec2(-0.815,-0.879), vec2(-0.383,0.277), vec2(0.975,0.756), vec2(0.443,-0.975),
  vec2(0.537,-0.474), vec2(-0.265,-0.419), vec2(0.792,0.191), vec2(-0.242,0.997), vec2(-0.814,0.914),
  vec2(0.200,0.786), vec2(0.144,-0.141));
"""

_YAPRAK = """
float yaprakN(vec3 lp, float f){ return noise(lp*f)*0.55 + noise(lp*f*2.71+vec3(3.1,1.7,5.3))*0.3 + noise(lp*f*6.3+vec3(7.7))*0.15; }
bool yaprakKes(int pat, vec3 lp, float fade){   // yaprak/igne karti: bosluklar (gokyuzu gorunur) alfa ile kesilir
  if (pat==14) return yaprakN(lp, 9.0) < 0.38*fade;
  if (pat==15) return yaprakN(lp, 14.0) < 0.4*fade;
  return false;
}
"""

# yalniz KALITE=2 (cevre.py): cok olcekli cim / tarla / saha cimi rengi. w: dunya, lq: saha merkezine gore (mesh yereli),
# R: saha yaricapi (m), lake: gole uzaklik carpani (0 kiyi .. 1 uzak), fw: piksel ayak izi (m), hb: kabartma yuksekligi
_ARAZI = """
uniform vec4 siteC;     // x, z: saha merkezi (dunya), z: saha yaricapi (m)  -- Sahne.site_c (cevre.py)
vec3 sl(float r, float g, float b){ return pow(vec3(r,g,b)/255.0, vec3(2.2)); }
float f2(vec2 q){ vec3 p = vec3(q.x, 0.37, q.y);       // 3 oktav (zemin icin yeterli, fbm'den ucuz)
  return (0.5*noise(p) + 0.25*noise(p*2.03 + vec3(1.7,9.2,3.1)) + 0.125*noise(p*4.12 + vec3(5.1,2.2,7.3)))*1.0714; }
float n2(vec2 q){ return noise(vec3(q.x, 0.37, q.y)); }
vec3 araziRenk(vec3 w, vec2 lq, float R, float lake, float fw, out float hb){
  vec2 x = w.xz;
  vec3 lush = sl(60.,84.,36.), mid = sl(78.,92.,44.), dry = sl(124.,118.,72.), dark = sl(42.,58.,28.), soil = sl(98.,82.,60.);
  float k1 = clamp(1.0 - fw/1.5, 0.0, 1.0), k2 = clamp(1.0 - fw/0.25, 0.0, 1.0);
  float dryness = smoothstep(0.42, 0.62, f2(x/320.0) + 0.2*(f2(x/55.0+7.0)-0.47));
  float damp = clamp(smoothstep(0.5, 0.7, f2(x/150.0+13.0)) + (1.0-lake)*0.7, 0.0, 1.0);
  vec3 c = mix(mid, lush, clamp(0.5 + (f2(x/38.0+3.0)-0.47)*2.2, 0.0, 1.0));
  c = mix(c, dry, dryness*0.62);
  c = mix(c, dark, damp*0.6*(1.0-dryness*0.5));
  c *= 0.84 + 0.32*f2(x/11.0+1.3);                                   // orta olcek yamalar
  float tn = n2(x*0.9);
  c *= mix(1.0, 0.82 + 0.36*tn, k1);                                 // tutamlar
  c = mix(c, c*vec3(1.2,1.1,0.66), k2*smoothstep(0.6,0.9,n2(x*3.7+2.0))*0.6);      // kuru ot uclari
  float so = smoothstep(0.71, 0.78, f2(x/21.0+9.0) + 0.12*dryness) * (0.4 + 0.6*lake);   // toprak acikligi
  c = mix(c, soil*(0.82 + 0.36*n2(x*2.0)), so);
  hb = 0.035*f2(x*1.3)*k1 + 0.012*tn*k2 - 0.02*so;
  float r = length(lq);
  float lawn = 1.0 - smoothstep(R*0.9, R + 70.0, r + 30.0*(f2(x/40.0)-0.47));
  if (lawn > 0.0){                                                   // saha cimi: bicilmis seritler (9 m)
    vec3 lc = mix(sl(70.,86.,44.), sl(86.,96.,52.), f2(x/30.0)) * (0.9 + 0.16*n2(x*0.8)*k1);
    lc = mix(lc, sl(110.,110.,64.), 0.35*smoothstep(0.55,0.75,f2(x/70.0+4.0)));     // kuruyan yamalar
    float st = smoothstep(0.35, 0.65, abs(fract(lq.x/9.0)-0.5)*2.0);
    lc *= 0.93 + 0.11*st;
    c = mix(c, lc, lawn);
    hb *= 1.0 - 0.6*lawn;
  }
  if (r > R + 180.0 && lake > 0.9){                                  // tarlalar: parselli, sirali
    float zone = smoothstep(0.47, 0.55, f2(x/520.0 + 21.0));
    if (zone > 0.0){
      float ang = 0.6 + 1.2*n2(floor(x/900.0));
      mat2 Rm = mat2(cos(ang), sin(ang), -sin(ang), cos(ang));
      vec2 q = Rm*x + 30.0*vec2(f2(x/260.0)-0.47, f2(x/260.0+5.0)-0.47);
      vec2 cs = vec2(170.0, 105.0);
      vec2 id = floor(q/cs); vec2 fq = q - id*cs;
      float h = hash(vec3(id, 3.7));
      float edge = min(min(fq.x, cs.x-fq.x), min(fq.y, cs.y-fq.y));
      float inF = smoothstep(2.0, 5.0, edge) * zone * step(0.16, h);
      float row = sin(fq.y*(6.2831/0.9))*0.5 + 0.5;
      float rk = clamp(1.0 - fw/0.6, 0.0, 1.0);
      vec3 fc;
      if (h < 0.42){ fc = sl(98.,76.,54.)*(0.88+0.24*n2(x/9.0)); fc *= mix(1.0, 0.76+0.4*row, rk); }        // surulmus
      else if (h < 0.62){ fc = mix(sl(94.,74.,52.), sl(70.,98.,40.), mix(0.55, row, rk)); }                 // filiz sirasi
      else if (h < 0.82){ fc = sl(166.,144.,86.)*(0.9+0.16*n2(x/14.0)); fc *= mix(1.0, 0.9+0.16*row, rk); }  // anız / ekin
      else { fc = mix(sl(80.,96.,46.), sl(98.,104.,54.), n2(x/20.0)); }                                     // nadas
      c = mix(c, fc, inF);
      hb = mix(hb, 0.02*row*rk + 0.01*f2(x*2.0), inF);
    }
  }
  return c;
}
"""

VS_SHADOW_Q2 = """
#version 330
uniform mat4 LVP;
in vec3 in_pos;
in vec4 m0; in vec4 m1; in vec4 m2; in vec4 m3; in vec4 i_pbr;
out vec3 v_lp; flat out int v_pat;
void main(){ mat4 M = mat4(m0,m1,m2,m3); v_lp = in_pos; v_pat = int(i_pbr.z+0.5); gl_Position = LVP * M * vec4(in_pos,1.0); }
"""
FS_SHADOW_Q2 = """
#version 330
""" + _NOISE + _YAPRAK + """
in vec3 v_lp; flat in int v_pat;
void main(){ if (v_pat==14 || v_pat==15){ if (yaprakKes(v_pat, v_lp, 0.85)) discard; } }
"""
VS_GEO_Q2 = """
#version 330
uniform mat4 VP; uniform mat4 V;
in vec3 in_pos; in vec3 in_nrm;
in vec4 m0; in vec4 m1; in vec4 m2; in vec4 m3; in vec4 i_pbr;
out vec3 v_vn; out float v_d; out vec3 v_lp; flat out int v_pat;
void main(){ mat4 M = mat4(m0,m1,m2,m3); vec4 w = M*vec4(in_pos,1.0);
  vec4 vp = V*w; v_d = -vp.z; v_vn = mat3(V)*(transpose(inverse(mat3(M)))*in_nrm);
  v_lp = in_pos; v_pat = int(i_pbr.z+0.5);
  gl_Position = VP*w; }
"""
FS_GEO_Q2 = """
#version 330
""" + _NOISE + _YAPRAK + """
in vec3 v_vn; in float v_d; in vec3 v_lp; flat in int v_pat;
out vec4 frag;
void main(){ if (v_pat==14 || v_pat==15){ if (yaprakKes(v_pat, v_lp, 0.85)) discard; }
  vec3 n = normalize(v_vn); if (n.z < 0.0) n = -n; frag = vec4(n, v_d); }
"""


def _fs_main_q2():
    s = FS_MAIN
    s = s.replace("uniform float ambK; uniform float envK;\n",
                  "uniform float ambK; uniform float envK;\n"
                  "uniform sampler2D shadowRaw; uniform vec4 shQ;   // x: texel, y: derinlik araligi (m), z: texel basina m, w: isik acisi tan\n"
                  "uniform sampler2D envMap; uniform sampler2D irrMap; uniform float envLod; uniform float seed;\n" + _POI)
    old_sh = """  float s = 0.0; float tx = 1.0/2048.0;
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) s += texture(shadowMap, vec3(p.xy+vec2(i,j)*tx*1.2, p.z-b));
  return s/9.0;"""
    new_sh = """  float tx = shQ.x;
  float ang = hash(vec3(gl_FragCoord.xy, seed))*6.2831; float ca = cos(ang), sa = sin(ang);
  mat2 rot = mat2(ca, sa, -sa, ca);
  float zb = 0.0, nb = 0.0;                         // PCSS 1: engelleyici arama
  for(int i=0;i<16;i+=2){ float d = texture(shadowRaw, p.xy + rot*POI[i]*tx*10.0).r; if (d < p.z - b){ zb += d; nb += 1.0; } }
  if (nb < 0.5) return 1.0;
  zb /= nb;
  float pen = clamp((p.z - zb) * shQ.y * shQ.w / shQ.z, 1.0, 12.0);    // yari golge genisligi (texel)
  float s = 0.0;                                    // PCSS 2: degisken yaricapli PCF
  for(int i=0;i<16;i++) s += texture(shadowMap, vec3(p.xy + rot*POI[i]*pen*tx, p.z - b*(1.0 + 0.12*pen)));
  return s/16.0;"""
    assert old_sh in s
    s = s.replace(old_sh, new_sh)
    s = s.replace("float D_GGX(", """vec3 envS(sampler2D m, vec3 d, float lod){ d = normalize(d);
  vec2 uv = vec2(atan(d.z, d.x)*0.15915494 + 0.5, 1.0 - acos(clamp(d.y, -1.0, 1.0))*0.31830989);
  return textureLod(m, uv, lod).rgb; }
vec3 bumpN(vec3 N, vec3 pos, float h){            // turev tabanli normal haritasi (Mikkelsen 2010)
  vec3 dpx = dFdx(pos), dpy = dFdy(pos); float dhx = dFdx(h), dhy = dFdy(h);
  vec3 r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
  if (abs(det) < 1e-12) return N;
  vec3 g = sign(det)*(dhx*r1 + dhy*r2);
  return normalize(abs(det)*N - g); }
float D_GGX(""", 1)
    # mikro ayrinti + kalip izleri: desen blogundan sonra, isiktan once
    old_l = "  vec3 L = normalize(sunDir);\n  float NoL"
    new_l = """  {                                                 // KALITE=2: prosedurel normal haritasi + mikro ayrinti
    float fw = length(fwidth(v_w)) + 1e-6;          // piksel ayak izi (m): ince ayrinti uzakta soner
    float hb = 0.0;
    vec3 wp = v_w;
    if (pat==1){
      float wv = 1.0 - abs(N.y);
      float lift = fract(wp.y/1.25);                // kalip (dokum) izleri: 1,25 m'de bir yatay ek
      float seamL = smoothstep(0.0, 0.04, lift)*(1.0 - smoothstep(0.96, 1.0, lift));
      base *= mix(1.0, 0.86 + 0.14*seamL, wv*clamp(1.0 - fw/0.6, 0.0, 1.0));
      float streak = fbm(vec3(wp.x*0.9, wp.y*0.06, wp.z*0.9));    // dikey akinti lekeleri
      base *= 1.0 - 0.16*wv*smoothstep(0.45, 0.85, streak);
      hb = 0.012*fbm(wp*2.2)*clamp(1.0 - fw*2.2/0.5, 0.0, 1.0) + 0.0025*noise(wp*24.0)*clamp(1.0 - fw*24.0/0.5, 0.0, 1.0)
         - 0.006*(1.0 - seamL)*wv;
    } else if (pat==3){
      // firca izi kabartmasi yok (ince cubuklarda kumlanma yapiyordu); yalniz yavas degisen puruzluluk
      float ff = clamp(1.0 - fw*7.0/0.5, 0.0, 1.0);
      rough = clamp(rough*(1.0 + ff*0.3*(noise(wp*7.0) - 0.5)), 0.05, 1.0);
    } else if (pat==5){
      float f = fract(LP.y*1.0); float fx = fract(LP.x*0.5 + LP.z*0.5);
      float seam = smoothstep(0.0,0.02,f)*(1.0-smoothstep(0.98,1.0,f))*smoothstep(0.0,0.01,fx)*(1.0-smoothstep(0.99,1.0,fx));
      float rib = sin(fract(LP.x*2.0 + LP.z*2.0)*6.2831)*0.5 + 0.5;        // trapez sac olugu
      hb = 0.01*seam + 0.008*rib*clamp(1.0 - fw*2.0/0.5, 0.0, 1.0) + 0.0004*noise(wp*60.0)*clamp(1.0 - fw*60.0/0.5, 0.0, 1.0);
    } else if (pat==9){
      hb = 0.03*fbm(wp*1.4)*clamp(1.0 - fw*1.4/0.5, 0.0, 1.0) + 0.012*noise(wp*11.0)*clamp(1.0 - fw*11.0/0.5, 0.0, 1.0);
      base *= 0.9 + 0.2*noise(wp*0.15);
    } else if (pat==10){
      hb = 0.006*fbm(wp*0.9) + 0.0015*noise(wp*45.0)*clamp(1.0 - fw*45.0/0.5, 0.0, 1.0);
      base *= 1.0 - 0.12*smoothstep(0.6, 0.9, fbm(wp*0.12));                // yag/lastik izleri
    } else if (pat==6){
      hb = 0.02*fbm(wp*2.0)*clamp(1.0 - fw*2.0/0.5, 0.0, 1.0);
    } else if (pat==7){
      vec3 ap = P*400.0; float fa = length(fwidth(ap));
      hb = 0.00002*noise(ap)*clamp(1.0 - fa/0.5, 0.0, 1.0);
    }
    N = bumpN(N, v_w, hb);
    if (dot(N, V) < 0.0) N = normalize(N + V*(0.01 - dot(N, V)));
  }
  vec3 L = normalize(sunDir);
  float NoL"""
    assert old_l in s
    s = s.replace(old_l, new_l)
    # su: ikinci dalga oktavi (ince dalgacik)
    old_w = "    N = normalize(N + vec3(-(hx-h0)/e, 0.0, -(hz-h0)/e)*0.35);"
    new_w = old_w + """
    vec3 q2 = q*4.3 + vec3(-t*0.37, 0, t*0.29);
    float g0 = noise(q2), gx = noise(q2 + vec3(0.05,0,0)), gz = noise(q2 + vec3(0,0,0.05));
    N = normalize(N + vec3(-(gx-g0)/0.05, 0.0, -(gz-g0)/0.05)*0.06);"""
    assert old_w in s
    s = s.replace(old_w, new_w)
    # ortam: on-filtrelenmis gokyuzu haritasi (IBL)
    old_a = "  float hemi = N.y*0.5+0.5;\n  vec3 amb = mix(gndCol, mix(skyHor, skyZen, 0.5), hemi) * ambK;"
    assert old_a in s
    s = s.replace(old_a, "  vec3 amb = envS(irrMap, N, 0.0) * ambK;")
    old_e = "  vec3 env = skyColor(R, rough) * envK;"
    assert old_e in s
    s = s.replace(old_e, "  vec3 env = envS(envMap, R, rough*envLod) * envK;")
    s = _fs_yesil(s)
    return s


def _fs_yesil(s):
    """KALITE=2: agac / yesil alan desenleri (cevre.py, 2026-11-29). Desen 14-24 yalniz cevre.py'de kullanilir;
    diger desenlerin ciktisi degismez. Normal vektorunun UZUNLUGU (enc) desene ozel bir sayi tasir:
    yaprak/igne: tac ici ortam ortusu, ot2: kok->uc, arazi: gol uzakligi, kiyi: kiyiya isaretli uzaklik, su_sig: derinlik,
    yolkenari: yol kenarindan uzaklik."""
    s = s.replace("void main(){\n  vec3 N = v_n;", _ARAZI + _YAPRAK + "void main(){\n  float enc = length(v_n); float hbX = 0.0;\n  vec3 N = v_n;", 1)
    assert "float enc" in s
    old = "  } else if (pat==4){ // su yuzeyi: dalgali normal"
    new = """  } else if (pat==14 || pat==15){ // yaprak / igne kumesi karti
    float fwl = length(fwidth(v_lp)) + 1e-6;
    float fade = 1.0 - smoothstep(0.08, 0.6, fwl);          // uzakta bosluklar soner (kumlanma yok)
    if (yaprakKes(pat, v_lp, fade)) discard;
    ao = clamp(0.22 + 0.78*enc, 0.2, 1.0);                 // normal uzunlugu = tac ici ortam ortusu
    float hv = noise(v_lp*0.23), hv2 = noise(v_lp*0.11 + vec3(4.1, 0.0, 7.3));     // agac / koru olcekli renk sapmasi
    vec3 tA = pat==14 ? vec3(0.78, 0.9, 1.02) : vec3(0.85, 0.95, 1.05);           // koyu, mavimsi yesil
    vec3 tB = pat==14 ? vec3(1.25, 1.12, 0.72) : vec3(1.08, 1.03, 0.85);          // sari-yesil
    base *= mix(tA, tB, smoothstep(0.25, 0.75, hv*0.6 + hv2*0.4)) * (0.82 + 0.36*noise(v_lp*(pat==14 ? 2.6 : 4.2)));
    rough = 0.82;
  } else if (pat==21){ // agac kabugu: dikey catlaklar
    float b = noise(vec3(LP.x*9.0, LP.y*0.9, LP.z*9.0));
    base *= 0.66 + 0.5*b; rough = 0.96; hbX = 0.004*b;
  } else if (pat==22){ // cim / saz demeti: kok koyu, uc acik-kuru
    float tip = clamp((enc - 0.3)/0.7, 0.0, 1.0);
    ao = mix(0.55, 1.0, tip);
    if (sc > 0.5){ float hbG; base = araziRenk(v_w, v_w.xz - siteC.xy, siteC.z, 1.0, 0.3, hbG) * (base/0.05)
                     * (0.7 + 0.5*noise(v_lp*0.35 + 9.0)); }   // scale>0,5: zemin rengini al
    base *= 0.78 + 0.44*noise(v_lp*1.7);
    base = mix(base, base*vec3(1.1, 1.06, 0.8), tip*tip*smoothstep(0.5, 0.9, noise(v_lp*0.7 + 2.0)));
    rough = 0.85;
  } else if (pat==16 || pat==19 || pat==23 || pat==24){ // arazi, kiyi, orman zemini, yol kenari
    float fwa = length(fwidth(v_w)) + 1e-6;
    float Rs = siteC.z;
    float hbA;
    if (pat==16){
      float lake = clamp((enc - 0.3)/0.7, 0.0, 1.0);
      base = araziRenk(v_w, v_w.xz - siteC.xy, Rs, lake, fwa, hbA); hbX = hbA;
      float fo = clamp(enc - 1.0, 0.0, 1.0);                 // enc > 1: orman tabani (uzaktan tac dokusu)
      if (fo > 0.0){
        vec2 x = v_w.xz;
        float cr = n2(x/4.5)*0.65 + n2(x/1.6)*0.35;
        vec3 fc = mix(sl(24.,36.,20.), sl(50.,62.,32.), smoothstep(0.3, 0.75, cr)) * (0.85 + 0.3*f2(x/40.0));
        base = mix(base, fc, fo);
        hbX = mix(hbX, 0.3*cr*clamp(1.0 - fwa/2.0, 0.0, 1.0), fo);
      }
    } else if (pat==23){
      vec2 x = v_w.xz;
      float cr = n2(x/4.5) * 0.65 + n2(x/1.6) * 0.35;      // uzaktan tac dokusu / yakindan orman tabani
      base = mix(sl(26.,38.,22.), sl(52.,64.,34.), smoothstep(0.3, 0.75, cr)) * (0.85 + 0.3*f2(x/40.0));
      hbX = 0.3*cr*clamp(1.0 - fwa/2.0, 0.0, 1.0);
    } else if (pat==19){
      float d = (enc - 0.2)/0.8*26.0 - 14.0;                // kiyiya isaretli uzaklik (m; <0 su tarafi)
      float lx = clamp(d/80.0, 0.0, 1.0); float lake = lx*lx*(3.0 - 2.0*lx);
      vec3 g = araziRenk(v_w, v_w.xz - siteC.xy, Rs, lake, fwa, hbA);
      vec2 x = v_w.xz;
      float dd = d + (f2(x/7.0) - 0.47)*6.0 + (n2(x*0.7) - 0.5)*1.4;
      float kk = clamp(1.0 - fwa/0.3, 0.0, 1.0);
      vec3 wet = sl(76.,68.,54.), sand = sl(148.,134.,102.)*(0.86 + 0.24*n2(x*1.5));
      vec3 peb = sl(120.,116.,106.)*(0.66 + 0.55*n2(x*5.0));
      vec3 cs = mix(wet, sand, smoothstep(-0.5, 1.8, dd));
      float pm = smoothstep(0.52, 0.72, n2(x*0.45 + 4.0)) * smoothstep(-0.5, 1.0, dd) * (1.0 - smoothstep(3.5, 5.5, dd));
      cs = mix(cs, peb, pm);
      float gk = smoothstep(2.8, 6.5 + 2.5*n2(x*0.3), dd);
      base = mix(cs, g, gk);
      hbX = mix(0.01*n2(x*7.0)*kk + 0.02*pm*n2(x*5.0)*kk, hbA, gk);
    } else {
      float o = (enc - 0.2)/0.8*4.0;                        // yol kenarindan uzaklik (0..4 m)
      vec2 x = v_w.xz;
      vec3 g = araziRenk(v_w, v_w.xz - siteC.xy, Rs, 1.0, fwa, hbA);
      float oo = o + (n2(x*0.8) - 0.5)*1.4;
      vec3 grav = sl(116.,110.,98.)*(0.72 + 0.5*n2(x*5.0)), soilc = sl(98.,82.,62.)*(0.84 + 0.32*n2(x*1.3));
      base = mix(grav, soilc, smoothstep(0.5, 1.5, oo));
      base = mix(base, g, smoothstep(1.4, 3.2, oo));
      hbX = mix(0.006*n2(x*9.0), hbA, smoothstep(1.4, 3.2, oo));
    }
    rough = 1.0;
  } else if (pat==4 || pat==20){ // su yuzeyi: dalgali normal"""
    assert old in s
    s = s.replace(old, new, 1)
    # sig su: kiyiya dogru renk gecisi (dalga normalinden sonra)
    old_w = "    N = normalize(N + vec3(-(gx-g0)/0.05, 0.0, -(gz-g0)/0.05)*0.06);"
    assert old_w in s
    s = s.replace(old_w, old_w + """
    if (pat==20){
      float dp = clamp((enc - 0.2)/0.8, 0.0, 1.0);          // 0 kiyi .. 1 derin (40 m)
      vec3 shallow = pow(vec3(96.0, 100.0, 80.0)/255.0, vec3(2.2));
      base = mix(shallow*0.8, base, pow(smoothstep(0.0, 1.0, dp), 0.6));
      rough = mix(0.92, rough, smoothstep(0.0, 0.5, dp));    // kiyida yansima daha da yumusak
    }""", 1)
    # kabartma: yeni desenler
    old_b = "    N = bumpN(N, v_w, hb);"
    assert old_b in s
    s = s.replace(old_b, "    if (pat==16 || pat==19 || pat==21 || pat==23 || pat==24) hb = hbX;\n" + old_b, 1)
    # yaprak isigi: sarma aydinlatma, tac ici ortu, gunes tarafi altin-yesil, gunese karsi gecirgenlik
    old_c = "  vec3 col = (kd*base/PI + spec) * sunCol * NoL * sh * PI;"
    assert old_c in s
    s = s.replace(old_c, old_c + """
  if (pat==14 || pat==15 || pat==22){
    float wrap = clamp((dot(N, L) + 0.45)/1.45, 0.0, 1.0);
    float dirAO = 0.45 + 0.55*smoothstep(0.2, 0.9, ao);
    vec3 bl = base * mix(vec3(1.0), vec3(1.14, 1.08, 0.66), smoothstep(0.6, 1.0, ao)*wrap*0.5);
    col = (kd*bl/PI) * sunCol * wrap * sh * PI * dirAO + spec * sunCol * NoL * sh * PI * 0.25;
    float tr = pow(clamp(dot(-V, L), 0.0, 1.0), 3.0);
    col += base*vec3(1.05, 1.2, 0.45) * sunCol * sh * tr * (0.2 + 0.4*(1.0 - 0.5*ao)) * (pat==22 ? 0.15 : 0.5);
  }""", 1)
    return s


FS_ENV = """
#version 330
uniform float time;
""" + _NOISE + _SKY + """
in vec2 uv; out vec4 frag;
void main(){
  float ph = (uv.x - 0.5)*6.2831853; float th = (1.0 - uv.y)*3.14159265;   // satir 0 = zenit
  vec3 d = vec3(sin(th)*cos(ph), cos(th), sin(th)*sin(ph));
  vec3 c = skyColor(d, 0.0);
  if (skyMisc.y > 0.0 && d.y > 0.0){
    vec2 p = d.xz / (d.y + 0.15) * 1.2 + vec2(time*0.01, 0.0);
    float cl = smoothstep(0.45, 0.85, fbm(vec3(p*1.4, time*0.02)));
    vec3 cc = mix(skyHor*1.1, sunCol*0.25 + skyZen*0.6, 0.5);
    c = mix(c, cc, cl * skyMisc.y * smoothstep(0.0, 0.2, d.y));
  }
  c = mix(c, gndCol, smoothstep(0.0, -0.12, d.y));
  frag = vec4(c, 1.0);
}
"""

VS_PART_Q2 = VS_PART.replace("out vec2 v_uv;", "out vec2 v_q; out vec2 v_uv;").replace(
    "v_uv = in_xy;", "v_uv = in_xy; v_q = q;")
FS_PART_Q2 = """
#version 330
uniform vec3 eye; uniform vec4 fogP; uniform vec3 fogCol;
uniform vec3 sunDir; uniform vec3 sunCol; uniform vec3 camR; uniform vec3 camU; uniform vec3 camF; uniform float partLit;
""" + _NOISE + """
in vec2 v_q; in vec2 v_uv; in vec4 v_col; in vec4 v_par; in vec3 v_w;
out vec4 frag;
void main(){
  float r = length(v_uv);
  if (r > 1.0) discard;
  float a; vec3 c = v_col.rgb;
  int kind = int(v_par.x+0.5);
  if (kind == 1){       // buhar/duman: alan bukumlu cok oktavli gurultu, isikla saçilma
    float n = fbm(vec3(v_uv*1.6 + v_par.y, v_par.y*0.3));
    float n2 = fbm(vec3(v_uv*4.3 + v_par.y*1.7, v_par.y*0.7 + 3.0));
    vec2 w = v_uv + 0.28*vec2(n - 0.5, n2 - 0.5);
    float rw = length(w);
    a = smoothstep(1.0, 0.12, rw) * (0.3 + 0.95*n) * (0.7 + 0.6*n2);
    a = clamp(a, 0.0, 1.0);
    if (partLit > 0.0){
      vec3 nr = normalize(camR*v_q.x + camU*v_q.y - camF*sqrt(max(1.0 - dot(v_q, v_q), 0.04)));
      float wrap = clamp(dot(nr, sunDir)*0.5 + 0.5, 0.0, 1.0);
      float ct = dot(normalize(v_w - eye), sunDir);
      float g = 0.55; float hg = (1.0 - g*g) / pow(1.0 + g*g - 2.0*g*ct, 1.5);   // Henyey-Greenstein (izotropige gore)
      float dens = clamp(a*1.4, 0.0, 1.0);
      vec3 tint = sunCol / max(max(sunCol.r, sunCol.g), max(sunCol.b, 1e-3));
      float lit = mix(0.72, 1.12, wrap) * mix(1.0, 0.82, dens*(1.0 - wrap));     // golgede kalan cekirdek koyu
      c = c * mix(vec3(1.0), tint, 0.35*wrap) * lit * partLit + c * (1.0 - partLit);
      c += c * clamp(hg - 1.0, 0.0, 3.0) * 0.18 * (1.0 - dens*0.6) * partLit;     // gunese karsi gumus kenar
    }
  } else if (kind == 2){
    a = smoothstep(1.0, 0.85, r) * smoothstep(0.55, 0.85, r) + 0.15*smoothstep(1.0,0.0,r);
  } else {
    a = pow(max(1.0 - r, 0.0), 2.2);
  }
  float dist = length(eye - v_w);
  float fog = clamp(1.0 - exp(-dist*fogP.x), 0.0, fogP.w);
  c = mix(c, fogCol, fog*0.7);
  float al = a * v_col.a;
  frag = vec4(c*al, v_par.w > 0.5 ? 0.0 : al);
}
"""


# ----------------------------------------------------------------- sahne
class Sahne:
    def __init__(self):
        self.items = []          # (key, builder, M, Mat)
        self.parts = []          # (pos3, size, rgba, kind, seed, rot, additive)
        self.sun_dir = norm((0.4, 0.8, 0.3))
        self.sun_col = (3.0, 2.85, 2.6)
        self.sky_zen = (0.18, 0.35, 0.75)
        self.sky_hor = (0.65, 0.75, 0.9)
        self.gnd = (0.25, 0.23, 0.2)
        self.stars = 0.0
        self.clouds = 0.0
        self.sun_disk = 1.0
        self.moon = 0.0
        self.moon_dir = norm((-0.3, 0.5, -0.8))
        self.fog = (0.0, 0.0, 0.0, 0.0)
        self.fog_col = (0.6, 0.7, 0.85)
        self.caus = (0.0, 1.0, 0.5, 0.0)
        self.lights = []         # (pos, radius, rgb, strength)
        self.amb = 1.0
        self.env = 1.0
        self.shadow = True
        self.shadow_box = ((0, 0, 0), 30.0)   # merkez, yaricap
        self.shadow_bias = 0.0015
        self.bg = None           # None: gokyuzu; aksi halde duz renk (dogrusal)
        self.exposure = 1.0
        self.ssao = 0.8
        self.ssao_r = 0.5
        self.bloom = 0.6
        self.bloom_th = 1.0
        self.vignette = 0.35
        self.grain = 1.0
        self.time = 0.0
        self.tint = None

    def add(self, mesh, M, mat):
        if mat.alpha <= 0.003:
            return
        self.items.append((mesh[0], mesh[1], M, mat))

    def particle(self, pos, size, rgba, kind=0, seed=0.0, rot=0.0, add=False):
        if rgba[3] <= 0.002:
            return
        self.parts.append((pos, size, rgba, kind, seed, rot, add))

    def light(self, pos, radius, rgb, k=1.0):
        self.lights.append((pos, radius, rgb, k))


# hazir mesh anahtarlari
BOX = ("box", m_box)
SPH = ("sph", m_sphere)
SPH_LO = ("sph_lo", lambda: m_sphere(14, 8))
CYL = ("cyl", m_cyl)
CYL_LO = ("cyl_lo", lambda: m_cyl(10))
CYL_OPEN = ("cyl_open", lambda: m_cyl(32, False))
PLANE = ("plane", m_plane)
PLANE_HI = ("plane_hi", lambda: m_plane(24))


def _eq_dirs(w, h):
    """esdikdortgen dokunun satir/sutun yonleri (satir 0 = v 0 = nadir; envS ile ayni)."""
    v = (np.arange(h) + 0.5) / h
    u = (np.arange(w) + 0.5) / w
    th = (1.0 - v) * math.pi
    ph = (u - 0.5) * 2 * math.pi
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    d = np.stack([np.sin(TH) * np.cos(PH), np.cos(TH), np.sin(TH) * np.sin(PH)], -1)
    dw = np.sin(TH) * (math.pi / h) * (2 * math.pi / w)
    return d, dw


def _sh9(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    return np.stack([0.282095 * np.ones_like(x), 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y,
                     1.092548 * y * z, 0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)], -1)


def _sh_irradiance(env, w, h):
    """daginik isinim / pi (kosinus agirlikli ortalama parlaklik), Ramamoorthi-Hanrahan 9 katsayi."""
    eh, ew = env.shape[:2]
    d, dw = _eq_dirs(ew, eh)
    Y = _sh9(d)
    L = np.einsum("hwk,hwc,hw->kc", Y, env, dw)
    A = np.array([math.pi, 2 * math.pi / 3, 2 * math.pi / 3, 2 * math.pi / 3, math.pi / 4, math.pi / 4, math.pi / 4,
                  math.pi / 4, math.pi / 4])
    d2, _ = _eq_dirs(w, h)
    E = np.einsum("hwk,kc->hwc", _sh9(d2), L * A[:, None]) / math.pi
    return np.ascontiguousarray(np.maximum(E, 0), np.float32)


class Renderer:
    def __init__(self, samples=4):
        import moderngl
        self.mgl = moderngl
        if os.name == "nt":  # Windows: WGL ile gercek ekran karti (NVIDIA)
            ctx = moderngl.create_standalone_context(require=330)
        else:
            ctx = moderngl.create_standalone_context(backend="egl")
        if os.environ.get("GL_BILGI"):
            print("GL:", ctx.info.get("GL_RENDERER"), flush=True)
        self.ctx = ctx
        if Q2:
            self.p_main = ctx.program(vertex_shader=VS_MAIN, fragment_shader=_fs_main_q2())
        else:
            self.p_main = ctx.program(vertex_shader=VS_MAIN, fragment_shader=FS_MAIN)
        if Q2:      # yaprak kartlari golge ve SSAO derinliginde de kesilir (desen 14/15); digerleri ayni
            self.p_shadow = ctx.program(vertex_shader=VS_SHADOW_Q2, fragment_shader=FS_SHADOW_Q2)
            self.p_geo = ctx.program(vertex_shader=VS_GEO_Q2, fragment_shader=FS_GEO_Q2)
        else:
            self.p_shadow = ctx.program(vertex_shader=VS_SHADOW, fragment_shader=FS_SHADOW)
            self.p_geo = ctx.program(vertex_shader=VS_GEO, fragment_shader=FS_GEO)
        self.p_sky = ctx.program(vertex_shader=VS_FULL, fragment_shader=FS_SKY)
        self.p_ssao = ctx.program(vertex_shader=VS_FULL, fragment_shader=FS_SSAO)
        if Q2:
            self.p_part = ctx.program(vertex_shader=VS_PART_Q2, fragment_shader=FS_PART_Q2)
            self.p_env = ctx.program(vertex_shader=VS_FULL, fragment_shader=FS_ENV)
        else:
            self.p_part = ctx.program(vertex_shader=VS_PART, fragment_shader=FS_PART)
        RW, RH = int(round(W * SS)), int(round(H * SS))
        self.RW, self.RH = RW, RH
        self.ms = ctx.framebuffer(color_attachments=[ctx.renderbuffer((RW, RH), 4, samples=samples, dtype="f2")],
                                  depth_attachment=ctx.depth_renderbuffer((RW, RH), samples=samples))
        self.res_tex = ctx.texture((RW, RH), 4, dtype="f2")     # doku: GPU son isleme dogrudan okur
        self.res = ctx.framebuffer(color_attachments=[self.res_tex])
        self.gpost = None
        self.shadow_tex = ctx.depth_texture((SHADOW, SHADOW))
        self.shadow_tex.compare_func = "<="
        self.shadow_tex.repeat_x = self.shadow_tex.repeat_y = False
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)
        if Q2:
            self.shadow_raw = ctx.sampler(texture=self.shadow_tex, compare_func="", repeat_x=False, repeat_y=False,
                                          filter=(moderngl.NEAREST, moderngl.NEAREST))
            self.env_key = None
            self.env_fbo = ctx.framebuffer(color_attachments=[ctx.texture((512, 256), 4, dtype="f4")])
            self.vao_env = ctx.vertex_array(self.p_env, [(ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes()),
                                                          "2f", "in_xy")])
        gw, gh = RW // 2, RH // 2
        self.gw, self.gh = gw, gh
        self.geo_tex = ctx.texture((gw, gh), 4, dtype="f4")
        self.geo_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.geo_fbo = ctx.framebuffer(color_attachments=[self.geo_tex], depth_attachment=ctx.depth_renderbuffer((gw, gh)))
        self.ao_tex = ctx.texture((gw, gh), 4, dtype="f1")
        self.ao_fbo = ctx.framebuffer(color_attachments=[self.ao_tex])
        quad = np.array([-1, -1, 3, -1, -1, 3], np.float32)
        self.full = ctx.buffer(quad.tobytes())
        self.vao_sky = ctx.vertex_array(self.p_sky, [(self.full, "2f", "in_xy")])
        self.vao_ssao = ctx.vertex_array(self.p_ssao, [(self.full, "2f", "in_xy")])
        pq = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], np.float32)
        self.pquad = ctx.buffer(pq.tobytes())
        self.meshes = {}

    def mesh(self, key, builder):
        m = self.meshes.get(key)
        if m is None:
            data = np.ascontiguousarray(builder(), np.float32)
            m = (self.ctx.buffer(data.tobytes()), len(data), float(np.linalg.norm(data[:, :3], axis=1).max()))
            self.meshes[key] = m
        return m

    def _set(self, prog, name, val):
        if name in prog:
            u = prog[name]
            if isinstance(val, np.ndarray) and val.ndim == 2:
                u.write(np.ascontiguousarray(val.T, np.float32).tobytes())
            else:
                u.value = val

    def _groups(self, items):
        g = {}
        for it in items:
            g.setdefault(it[0], []).append(it)
        return g

    def _inst(self, its, full=True):
        n = len(its)
        inst = np.zeros((n, 28 if full else (20 if Q2 else 16)), np.float32)
        for i, it in enumerate(its):
            inst[i, :16] = np.asarray(it[2], np.float32).T.reshape(-1)
            if Q2 and not full:
                m = it[3]
                inst[i, 16:20] = (m.rough, m.metal, m.pat, m.scale)
            if full:
                m = it[3]
                inst[i, 16:19] = m.col
                inst[i, 19] = m.alpha
                inst[i, 20:24] = (m.rough, m.metal, m.pat, m.scale)
                e = m.emi
                inst[i, 24:27] = e[:3]
                inst[i, 27] = 1.0
        return inst

    def _cull(self, its, bound, planes):
        Ms = np.stack([np.asarray(it[2], np.float64) for it in its])
        c = Ms[:, :3, 3]
        sc = np.sqrt((Ms[:, :3, :3] ** 2).sum(1)).max(1) * bound
        d = c @ planes[:, :3].T + planes[:, 3]
        ok = (d >= -sc[:, None]).all(1)
        return [it for it, k in zip(its, ok) if k]

    def _draw(self, prog, items, full=True, fmt_main=True, planes=None):
        for key, its in self._groups(items).items():
            vbo, n, bound = self.mesh(key, its[0][1])
            if planes is not None:
                its = self._cull(its, bound, planes)
                if not its:
                    continue
            inst = self._inst(its, full)
            ibo = self.ctx.buffer(inst.tobytes())
            if full:
                attrs = [(vbo, "3f 3f", "in_pos", "in_nrm"),
                         (ibo, "4f 4f 4f 4f 4f 4f 4f/i", "m0", "m1", "m2", "m3", "i_col", "i_pbr", "i_emi")]
            elif Q2 and fmt_main:
                attrs = [(vbo, "3f 3f", "in_pos", "in_nrm"), (ibo, "4f 4f 4f 4f 4f/i", "m0", "m1", "m2", "m3", "i_pbr")]
            elif Q2:
                attrs = [(vbo, "3f 12x", "in_pos"), (ibo, "4f 4f 4f 4f 4f/i", "m0", "m1", "m2", "m3", "i_pbr")]
            elif fmt_main:      # geo: konum + normal
                attrs = [(vbo, "3f 3f", "in_pos", "in_nrm"), (ibo, "4f 4f 4f 4f/i", "m0", "m1", "m2", "m3")]
            else:               # golge: yalniz konum
                attrs = [(vbo, "3f 12x", "in_pos"), (ibo, "4f 4f 4f 4f/i", "m0", "m1", "m2", "m3")]
            vao = self.ctx.vertex_array(prog, attrs)
            vao.render(instances=len(its))
            vao.release()
            ibo.release()

    def render(self, S, cam, gpu=False):
        """gpu=True: kareler ekran kartinda kalir (okuma yok); sonra gpu_son() cagrilir."""
        ctx, mgl = self.ctx, self.mgl
        self._ao_ok = False
        opaque = [it for it in S.items if it[3].alpha >= 0.999 and not it[3].add]
        trans = [it for it in S.items if not (it[3].alpha >= 0.999 and not it[3].add)]
        # --- golge
        c, r = S.shadow_box
        c = np.asarray(c, float)
        L = norm(S.sun_dir)
        LV = look_at(c + L * r * 2.0, c, (0, 1, 0) if abs(L[1]) < 0.99 else (1, 0, 0))
        LP = ortho(-r, r, -r, r, 0.1, r * 4.0)
        LVP = LP @ LV
        shadow_on = S.shadow and L[1] > 0.02
        if shadow_on:
            self.shadow_fbo.use()
            ctx.enable(mgl.DEPTH_TEST)
            ctx.disable(mgl.BLEND)
            ctx.clear(depth=1.0)
            ctx.viewport = (0, 0, SHADOW, SHADOW)
            self._set(self.p_shadow, "LVP", LVP)
            self._draw(self.p_shadow, [it for it in opaque if it[3].cast], full=False, fmt_main=False)
        # --- geometri (SSAO + alan derinligi icin, yarim cozunurluk)
        self.geo_fbo.use()
        ctx.viewport = (0, 0, self.gw, self.gh)
        ctx.enable(mgl.DEPTH_TEST)
        ctx.disable(mgl.BLEND)
        ctx.clear(0, 0, 0, 0, depth=1.0)
        self._set(self.p_geo, "VP", cam.VP)
        self._set(self.p_geo, "V", cam.V)
        VPm = cam.VP
        pl = np.array([VPm[3] + VPm[0], VPm[3] - VPm[0], VPm[3] + VPm[1], VPm[3] - VPm[1], VPm[3] + VPm[2], VPm[3] - VPm[2]])
        pl = pl / np.linalg.norm(pl[:, :3], axis=1, keepdims=True)
        self._draw(self.p_geo, opaque, full=False, fmt_main=True, planes=pl)
        geo = None if gpu else np.frombuffer(self.geo_tex.read(), np.float32).reshape(self.gh, self.gw, 4)[::-1].copy()
        ao = None
        if S.ssao > 0 and opaque:
            self.ao_fbo.use()
            ctx.disable(mgl.DEPTH_TEST)
            self.geo_tex.use(0)
            self._set(self.p_ssao, "geo", 0)
            self._set(self.p_ssao, "P", cam.P)
            self._set(self.p_ssao, "radius", float(S.ssao_r))
            self.vao_ssao.render(mgl.TRIANGLES, vertices=3)
            self._ao_ok = True
            if not gpu:
                ao = np.frombuffer(self.ao_tex.read(), np.uint8).reshape(self.gh, self.gw, 4)[::-1, :, 0].astype(np.float32) / 255.0
        # --- ana gecis
        if Q2:
            self._env(S)
        self.ms.use()
        ctx.viewport = (0, 0, self.RW, self.RH)
        arka = getattr(S, "arka", None)      # 2026-11-29: istege bagli arka plan cizicisi (modeller/arka.py)
        if arka is not None:
            ctx.clear(0, 0, 0, 1, depth=1.0)
            arka(self, S, cam)                # self.ms'e cizer; isterse gl_FragDepth yazar
            self.ms.use()
            ctx.viewport = (0, 0, self.RW, self.RH)
        elif S.bg is None:
            ctx.disable(mgl.DEPTH_TEST)
            ctx.clear(0, 0, 0, 1, depth=1.0)
            p = self.p_sky
            self._set(p, "invVP", np.linalg.inv(cam.VP))
            self._uni_sky(p, S)
            self.vao_sky.render(mgl.TRIANGLES, vertices=3)
        else:
            ctx.clear(*S.bg, 1.0, depth=1.0)
        ctx.enable(mgl.DEPTH_TEST)
        ctx.enable(mgl.BLEND)
        ctx.blend_func = (mgl.ONE, mgl.ONE_MINUS_SRC_ALPHA)
        p = self.p_main
        self._set(p, "VP", cam.VP)
        self._set(p, "LVP", LVP)
        self._set(p, "eye", tuple(float(x) for x in cam.eye))
        self._uni_sky(p, S)
        self._set(p, "shadowOn", 1.0 if shadow_on else 0.0)
        self._set(p, "shadowBias", float(S.shadow_bias))
        self.shadow_tex.use(1)
        self._set(p, "shadowMap", 1)
        if Q2:
            self.shadow_raw.use(2)
            self._set(p, "shadowRaw", 2)
            # x: texel; y: ortografik derinlik araligi (m); z: texel basina dunya (m); w: yari golge acisi (tan)
            self._set(p, "shQ", (1.0 / SHADOW, float(r * 4.0 - 0.1), float(2 * r / SHADOW), 0.012))
            self.env_tex.use(3)
            self.irr_tex.use(4)
            self._set(p, "envMap", 3)
            self._set(p, "irrMap", 4)
            self._set(p, "envLod", float(self.env_levels - 1))
            self._set(p, "seed", float(_SEED[0]))
            self._set(p, "siteC", tuple(float(v) for v in getattr(S, "site_c", (0.0, 0.0, 0.0, 0.0))))
        self._set(p, "fogP", tuple(float(x) for x in S.fog))
        self._set(p, "fogCol", tuple(float(x) for x in S.fog_col))
        self._set(p, "caus", tuple(float(x) for x in S.caus))
        self._set(p, "ambK", float(S.amb))
        self._set(p, "envK", float(S.env))
        nl = min(len(S.lights), 6)
        self._set(p, "nPL", nl)
        if nl:
            pp = np.zeros((6, 4), np.float32)
            pc = np.zeros((6, 4), np.float32)
            for i, (pos, rad, rgb, k) in enumerate(S.lights[:6]):
                pp[i] = (*pos, rad)
                pc[i] = (*rgb, k)
            p["plPos"].write(pp.tobytes())
            p["plCol"].write(pc.tobytes())
        ctx.depth_mask = True
        self._draw(p, opaque, planes=pl)
        if trans:
            ctx.depth_mask = False
            # 2026-12-25: ctx.depth_mask etkisiz; S.saydam_maskesiz=True olan sahnede saydam yuzey derinlik yazmaz (kure/cam cizgileri)
            maskesiz = getattr(S, "saydam_maskesiz", False)
            if maskesiz:
                self.ms.depth_mask = False
            trans.sort(key=lambda it: -np.linalg.norm(it[2][:3, 3] - cam.eye))
            for it in trans:
                if it[3].add:
                    ctx.blend_func = (mgl.ONE, mgl.ONE)
                if maskesiz:                          # once arka, sonra on yuz: kure icinde sira karismaz
                    ctx.enable(mgl.CULL_FACE)
                    for yuz in ("front", "back"):
                        ctx.cull_face = yuz
                        self._draw(p, [it])
                    ctx.disable(mgl.CULL_FACE)
                else:
                    self._draw(p, [it])
                ctx.blend_func = (mgl.ONE, mgl.ONE_MINUS_SRC_ALPHA)
            if maskesiz:
                self.ms.depth_mask = True
            ctx.depth_mask = True
        if S.parts:
            self._particles(S, cam)
        on = getattr(S, "on_cizim", None)     # 2026-11-29: istege bagli on plan cizicisi (ör. kozmik isin izleri)
        if on is not None:
            ctx.enable(mgl.DEPTH_TEST)
            ctx.depth_mask = False
            on(self, S, cam)
            self.ms.use()
            ctx.viewport = (0, 0, self.RW, self.RH)
            ctx.depth_mask = True
            ctx.blend_func = (mgl.ONE, mgl.ONE_MINUS_SRC_ALPHA)
        ctx.copy_framebuffer(self.res, self.ms)
        if gpu:
            if Q2:
                self.shadow_raw.clear(2)
            return None, None, None
        img = np.frombuffer(self.res.read(components=4, dtype="f2"), np.float16).reshape(self.RH, self.RW, 4)[::-1, :, :3].astype(np.float32)
        if Q2:
            self.shadow_raw.clear(2)
        return img, geo, ao

    # ------------------------------------------------------------- KALITE=2: gokyuzunden on-filtrelenmis ortam haritasi
    def _env(self, S):
        """HDRI indirilemedigi icin (polyhaven/ambientCG agda kapali) prosedurel gokyuzu (bulutlar dahil) 512x256
        esdikdortgen haritaya cizilir; puruzluluk seviyeleri icin 7 mip (yatayda sarmali Gauss), daginik isik icin
        9 katsayili kuresel harmonik isinim haritasi uretilir. Ayni gok ayarlari icin onbellekte tutulur."""
        key = (tuple(norm(S.sun_dir)), tuple(S.sun_col), tuple(S.sky_zen), tuple(S.sky_hor), tuple(S.gnd), float(S.clouds),
               round(float(S.time) / 2.0))
        if key == self.env_key:
            return
        ctx, mgl = self.ctx, self.mgl
        self.env_fbo.use()
        ctx.viewport = (0, 0, 512, 256)
        ctx.disable(mgl.DEPTH_TEST)
        ctx.disable(mgl.BLEND)
        self._uni_sky(self.p_env, S)
        self.vao_env.render(mgl.TRIANGLES, vertices=3)
        raw = np.frombuffer(self.env_fbo.color_attachments[0].read(), np.float32).reshape(256, 512, 4)[:, :, :3]
        # okunan satir 0 = uv.y 0 = alt (nadir); dokuya yazarken de satir 0 = v 0 -> envS ile ayni yon
        raw = np.nan_to_num(raw, nan=0.0, posinf=50.0)
        levels = []
        cur = raw.copy()
        n = 7
        for k in range(n):
            h, w = cur.shape[:2]
            if k > 0:
                rough = k / (n - 1)
                ang = 0.9 * rough * rough + 0.02                    # GGX lobu (yaklasik, radyan)
                sig = max(0.6, ang / (2 * math.pi / w))
                pad = int(min(w // 2, 3 * sig + 2))
                big = np.pad(cur, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
                big[:, :pad] = np.pad(cur, ((pad, pad), (0, 0), (0, 0)), mode="edge")[:, w - pad:]
                big[:, pad + w:] = np.pad(cur, ((pad, pad), (0, 0), (0, 0)), mode="edge")[:, :pad]
                cur = cv2.GaussianBlur(big, (0, 0), sig)[pad:pad + h, pad:pad + w]
            levels.append(np.ascontiguousarray(cur, np.float32))
            if k < n - 1:
                cur = cv2.resize(cur, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        if getattr(self, "env_tex", None) is None:
            self.env_tex = ctx.texture((512, 256), 3, dtype="f4")
            self.env_tex.build_mipmaps(0, n - 1)
            self.env_tex.filter = (mgl.LINEAR_MIPMAP_LINEAR, mgl.LINEAR)
            self.env_tex.repeat_y = False
            self.irr_tex = ctx.texture((64, 32), 3, dtype="f4")
            self.irr_tex.filter = (mgl.LINEAR, mgl.LINEAR)
            self.irr_tex.repeat_y = False
        for k, lv in enumerate(levels):
            self.env_tex.write(lv.tobytes(), level=k)
        self.env_levels = n
        self.irr_tex.write(_sh_irradiance(levels[3], 64, 32).tobytes())
        self.env_key = key

    def _uni_sky(self, p, S):
        self._set(p, "sunDir", tuple(float(x) for x in norm(S.sun_dir)))
        self._set(p, "sunCol", tuple(float(x) for x in S.sun_col))
        self._set(p, "skyZen", tuple(float(x) for x in S.sky_zen))
        self._set(p, "skyHor", tuple(float(x) for x in S.sky_hor))
        self._set(p, "gndCol", tuple(float(x) for x in S.gnd))
        self._set(p, "skyMisc", (float(S.stars), float(S.clouds), float(S.sun_disk), float(S.moon)))
        self._set(p, "moonDir", tuple(float(x) for x in norm(S.moon_dir)))
        self._set(p, "time", float(S.time))

    def _particles(self, S, cam):
        ctx, mgl = self.ctx, self.mgl
        parts = sorted(S.parts, key=lambda q: -np.linalg.norm(np.asarray(q[0]) - cam.eye))
        n = len(parts)
        arr = np.zeros((n, 12), np.float32)
        for i, (pos, size, rgba, kind, seed, rot, add) in enumerate(parts):
            arr[i, 0:3] = pos
            arr[i, 3] = size
            arr[i, 4:8] = rgba
            arr[i, 8:12] = (kind, seed, rot, 1.0 if add else 0.0)
        p = self.p_part
        self._set(p, "VP", cam.VP)
        self._set(p, "camR", tuple(float(x) for x in cam.right))
        self._set(p, "camU", tuple(float(x) for x in cam.upv))
        self._set(p, "eye", tuple(float(x) for x in cam.eye))
        self._set(p, "fogP", tuple(float(x) for x in S.fog))
        self._set(p, "fogCol", tuple(float(x) for x in S.fog_col))
        if Q2:
            self._set(p, "sunDir", tuple(float(x) for x in norm(S.sun_dir)))
            self._set(p, "sunCol", tuple(float(x) for x in S.sun_col))
            self._set(p, "camF", tuple(float(x) for x in cam.fwd))
            self._set(p, "partLit", 1.0)
        ibo = ctx.buffer(arr.tobytes())
        vao = ctx.vertex_array(p, [(self.pquad, "2f", "in_xy"), (ibo, "4f 4f 4f/i", "p_pos", "p_col", "p_par")])
        ctx.depth_mask = False
        # 2026-12-19: moderngl'de derinlik yazimi framebuffer'a aittir (ctx.depth_mask etkisiz); S.parca_maskesiz=True olan
        # sahnede gercekten kapatilir (ayni duzlemdeki parilti diskleri birbirini maskelemesin). Varsayilan degismez.
        mk = getattr(S, "parca_maskesiz", False)
        if mk:
            self.ms.depth_mask = False
        ctx.blend_func = (mgl.ONE, mgl.ONE_MINUS_SRC_ALPHA)
        vao.render(mgl.TRIANGLES, instances=n)
        if mk:
            self.ms.depth_mask = True
        ctx.depth_mask = True
        vao.release()
        ibo.release()


_R = None


def renderer():
    global _R
    if _R is None:
        _R = Renderer()
    return _R


# ----------------------------------------------------------------- son isleme (cv2)
_GRN = None


def _aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def post(S, cam, img, geo, ao, t=0.0):
    if Q2:
        return _post_q2(S, cam, img, geo, ao, t)
    return _post(S, cam, img, geo, ao, t)


def _post_q2(S, cam, img, geo, ao, t):
    """KALITE=2: ic cozunurlukte ayni zincir (ACES korunur), gren burada yok (birikim sonrasi cok hafif eklenir),
    keskinlestirme / kromatik sapma yok; SS > 1 ise Lanczos ile cikis boyutuna kucultulur."""
    global W, H
    ow, oh = W, H
    rh, rw = img.shape[:2]
    g0 = S.grain
    S.grain = 0.0
    try:
        W, H = rw, rh
        out = _post(S, cam, img, geo, ao, t, u8=False)
    finally:
        W, H = ow, oh
        S.grain = g0
    if (rh, rw) != (oh, ow):
        out = cv2.resize(out, (ow, oh), interpolation=cv2.INTER_LANCZOS4)
    return np.clip(out, 0, 255).astype(np.uint8)


def _post(S, cam, img, geo, ao, t=0.0, u8=True):
    global _GRN
    hdr = np.nan_to_num(img, nan=0.0, posinf=60.0, neginf=0.0)
    hdr = np.minimum(hdr, 60.0)
    depth = geo[..., 3]
    if ao is not None and S.ssao > 0:
        a = cv2.GaussianBlur(ao, (0, 0), 1.5)
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
        hdr = hdr * (1 - S.ssao * (1 - a))[..., None]
    # alan derinligi
    if cam.aperture > 0:
        d = cv2.resize(depth, (W, H), interpolation=cv2.INTER_NEAREST)
        d = np.where(d <= 0, cam.far, d)
        coc = np.clip(np.abs(1.0 / np.maximum(d, 1e-3) - 1.0 / cam.focus) * cam.focus * cam.aperture, 0, 1)
        coc = cv2.GaussianBlur(coc, (0, 0), 6)
        small = cv2.resize(hdr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        b1 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.0), (W, H), interpolation=cv2.INTER_LINEAR)
        b2 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6.0), (W, H), interpolation=cv2.INTER_LINEAR)
        k1 = np.clip(coc * 2, 0, 1)[..., None]
        k2 = np.clip(coc * 2 - 1, 0, 1)[..., None]
        hdr = hdr * (1 - k1) + b1 * k1
        hdr = hdr * (1 - k2) + b2 * k2
    hdr = hdr * S.exposure
    if S.bloom > 0:
        q = cv2.resize(hdr, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        br = np.maximum(q - S.bloom_th, 0)
        bl = cv2.GaussianBlur(br, (0, 0), 3) * 0.5 + cv2.GaussianBlur(br, (0, 0), 10) * 0.35 + \
            cv2.GaussianBlur(br, (0, 0), 28) * 0.25
        hdr = hdr + cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * S.bloom
    if S.tint is not None:
        hdr = hdr * np.asarray(S.tint, np.float32)
    out = _aces(hdr)
    out = np.power(out, 1 / 2.2)
    if S.vignette > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.414
        out = out * (1 - S.vignette * np.clip(r - 0.3, 0, 1) ** 1.5)[..., None]
    out = out * 255.0
    if S.grain > 0:
        if _GRN is None:
            rg = np.random.default_rng(5)
            _GRN = [cv2.resize(rg.normal(0, 1.6, (H // 2, W // 2)).astype(np.float32), (W, H)) for _ in range(6)]
        out = out + _GRN[int(t * 30) % 6][..., None] * S.grain
    if not u8:
        return out
    return np.clip(out, 0, 255).astype(np.uint8)


def ciz(S, cam, t=0.0):
    S.time = t
    R = renderer()
    if _gpu_son_uygun(R):
        R.render(S, cam, gpu=True)
        if R.gpost is None:
            from gpu_post import GpuPost
            R.gpost = GpuPost(R.ctx)
        return R.gpost.run(S, cam, R.res_tex, R.geo_tex, R.ao_tex, R._ao_ok, W, H)
    img, geo, ao = R.render(S, cam)
    return post(S, cam, img, geo, ao, t)


def _gpu_son_uygun(R):
    """GPU son isleme yalniz KALITE=2, SS = 1 (ic cozunurluk = cikis) ve 4'e bolunen boyutta (gpu_post.py)."""
    """Varsayilan: gercek ekran kartinda acik, yazilim GL'de (llvmpipe vb., bulut) kapali; GPU_SONISLEME=1/0 zorlar."""
    sec = os.environ.get("GPU_SONISLEME", "")
    if sec == "0" or not Q2:
        return False
    if sec != "1":
        if not hasattr(R, "_donanim"):
            ad = str(R.ctx.info.get("GL_RENDERER", "")).lower()
            R._donanim = not any(k in ad for k in ("llvmpipe", "softpipe", "swiftshader", "software"))
        if not R._donanim:
            return False
    return R.RW == W and R.RH == H and W % 4 == 0 and H % 4 == 0


# ----------------------------------------------------------------- KALITE=2: zaman icinde birikim
def _halton(i, b):
    f, r = 1.0, 0.0
    while i > 0:
        f /= b
        r += f * (i % b)
        i //= b
    return r


_GRN2 = {}


def birikim(fn, t, fps=30, n=None, grain=0.9):
    """fn(t) -> uint8 RGB (yalniz 3D katman). KALITE=2'de kare suresi icinde (t +- 0,5/fps) n alt ornek alinir;
    her alt ornekte kamera alt piksel kaydirilir (Halton 2,3 -> TAA benzeri kenar yumusatma) ve dogrusal isikta
    ortalanir (hareket bulanikligi). Sonra cok hafif gren. Q2 degilse dogrudan fn(t)."""
    n = ALT if n is None else n
    if not Q2 or n <= 1:
        return fn(t)
    R = renderer()
    if _gpu_son_uygun(R):
        return _birikim_gpu(R, fn, t, fps, n, grain)
    acc = None
    try:
        for k in range(n):
            _JIT[0], _JIT[1] = _halton(k + 1, 2) - 0.5, _halton(k + 1, 3) - 0.5
            _SEED[0] = (k * 7.13 + t * 3.1) % 97.0
            dt = ((k + 0.5) / n - 0.5) / fps
            im = fn(t + dt).astype(np.float32) * (1.0 / 255.0)
            lin = im * im * (0.7 + 0.3 * im)            # sRGB'ye yakin dogrusallastirma (hizli)
            acc = lin if acc is None else acc + lin
    finally:
        _JIT[0] = _JIT[1] = 0.0
        _SEED[0] = 0.0
    acc /= n
    out = _to_srgb(acc) * 255.0
    if grain > 0:
        h, w = out.shape[:2]
        key = (h, w)
        if key not in _GRN2:
            rg = np.random.default_rng(11)
            _GRN2[key] = [cv2.resize(rg.normal(0, 1.0, (h // 2, w // 2)).astype(np.float32), (w, h),
                                     interpolation=cv2.INTER_CUBIC) for _ in range(8)]
        out += _GRN2[key][int(round(t * fps)) % 8][..., None] * grain
    return np.clip(out, 0, 255).astype(np.uint8)


def _grn2(h, w):
    key = (h, w)
    if key not in _GRN2:
        rg = np.random.default_rng(11)
        _GRN2[key] = [cv2.resize(rg.normal(0, 1.0, (h // 2, w // 2)).astype(np.float32), (w, h),
                                 interpolation=cv2.INTER_CUBIC) for _ in range(8)]
    return _GRN2[key]


def _birikim_gpu(R, fn, t, fps, n, grain):
    """birikim() ile ayni hesap; dogrusallastirma, toplama, ters donusum ve gren ekran kartinda (gpu_post.py)."""
    if R.gpost is None:
        from gpu_post import GpuPost
        R.gpost = GpuPost(R.ctx)
    gp = R.gpost
    basladi = False
    try:
        for k in range(n):
            _JIT[0], _JIT[1] = _halton(k + 1, 2) - 0.5, _halton(k + 1, 3) - 0.5
            _SEED[0] = (k * 7.13 + t * 3.1) % 97.0
            dt = ((k + 0.5) / n - 0.5) / fps
            im = np.ascontiguousarray(fn(t + dt))
            if not basladi:
                h, w = im.shape[:2]
                gp.bir_basla(w, h)
                basladi = True
            gp.bir_ekle(im)
    finally:
        _JIT[0] = _JIT[1] = 0.0
        _SEED[0] = 0.0
    gi = int(round(t * fps)) % 8
    garr = _grn2(h, w)[gi] if grain > 0 else None
    return gp.bir_bitir(n, garr, (h, w, gi), grain)


def _to_srgb(lin):
    """lin = x^2 (0.7 + 0.3x) ifadesinin tersi (Newton, 3 adim)."""
    x = np.sqrt(np.maximum(lin, 0))
    for _ in range(3):
        f = x * x * (0.7 + 0.3 * x) - lin
        d = x * (1.4 + 0.9 * x) + 1e-6
        x = np.clip(x - f / d, 0, 1)
    return x


# ----------------------------------------------------------------- ortam hazir ayarlari
def gece(S, moon=0.8):
    S.sun_dir = norm((-0.35, 0.42, -0.6))        # ay isigi yonu (golge icin)
    S.sun_col = (0.32, 0.38, 0.55)
    S.sky_zen = (0.004, 0.008, 0.025)
    S.sky_hor = (0.03, 0.045, 0.08)
    S.gnd = (0.01, 0.012, 0.018)
    S.stars = 1.0
    S.sun_disk = 0.0
    S.moon = moon
    S.moon_dir = S.sun_dir
    S.amb = 1.2
    S.env = 0.8
    S.fog = (0.0016, 0.02, 0.0, 0.75)
    S.fog_col = (0.025, 0.035, 0.06)
    S.exposure = 1.4


def gunduz(S):
    S.sun_dir = norm((0.45, 0.55, 0.35))
    S.sun_col = (3.2, 3.0, 2.7)
    S.sky_zen = (0.16, 0.32, 0.72)
    S.sky_hor = (0.62, 0.72, 0.88)
    S.gnd = (0.22, 0.2, 0.17)
    S.clouds = 0.5
    S.amb = 1.0
    S.fog = (0.0006, 0.01, 0.0, 0.6)
    S.fog_col = (0.6, 0.7, 0.85)


def ic_mekan(S, warm=True):
    S.bg = (0.01, 0.01, 0.012)
    S.sun_disk = 0.0
    S.sky_zen = (0.12, 0.11, 0.1) if warm else (0.08, 0.1, 0.14)
    S.sky_hor = (0.16, 0.14, 0.12) if warm else (0.1, 0.12, 0.16)
    S.gnd = (0.06, 0.05, 0.045)
    S.amb = 0.6
    S.env = 0.5


def atom_ortami(S):
    """atom alti olcek: koyu, derin, hafif mavi sisli bosluk."""
    S.bg = (0.006, 0.01, 0.025)
    S.sun_dir = norm((-0.5, 0.7, 0.5))
    S.sun_col = (2.2, 2.1, 2.0)
    S.sky_zen = (0.05, 0.09, 0.2)
    S.sky_hor = (0.1, 0.14, 0.26)
    S.gnd = (0.02, 0.025, 0.05)
    S.sun_disk = 0.0
    S.shadow = False
    S.amb = 0.9
    S.env = 1.0
    S.ssao = 0.0
    S.fog = (0.0, 0.0, 0.0, 0.0)
    S.bloom = 0.9
    S.bloom_th = 0.8
