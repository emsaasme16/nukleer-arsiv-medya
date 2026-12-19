"""Gunes ve tokamak plazmasi icin tam ekran golgelendiriciler (2026-12-19).

gunes(S, R, t): S.arka; hareketli granuller, kenar kararmasi, birkac leke, tac ve kenar fiskirmalari, yildizlar.
plazma(S, t, guc, ...): S.on_cizim; D kesitli simit icinde isin yuruyusu. Merkezi soluk, kenari parlak (gercek tokamak
goruntulerindeki gibi), alan cizgisi boyunca sarmal lifler. Derinlik: isinin simide ilk girisi (onundeki nesneler gizler),
merkezi solenoid silindirinde durur."""
import math
import numpy as np
import arka
from arka import GLSL_ISIN

FS_GUNES = """
#version 330
in vec2 uv; out vec4 frag;
uniform sampler3D gur; uniform float R, t, guc;
""" + GLSL_ISIN + """
float fb(vec3 p){ vec4 a = texture(gur, p), b = texture(gur, p*2.7+0.31); return a.r*0.5 + a.g*0.2 + b.g*0.2 + b.b*0.1; }
void main(){
  vec3 d = isin(uv);
  float b = dot(eye, d), c = dot(eye, eye) - R*R, h = b*b - c;
  vec3 col = vec3(0.0);
  vec2 q = floor(uv*vec2(540.0, 960.0)); float s = hash12(q);
  if (s > 0.9985) col += vec3(0.55,0.62,0.75) * (s-0.9985)/0.0015 * 0.8;
  if (h > 0.0 && -b > 0.0){
    vec3 p = (eye + d*(-b - sqrt(h)))/R;
    float ca = cos(t*0.05), sa = sin(t*0.05);
    vec3 r = vec3(p.x*ca + p.z*sa, p.y, -p.x*sa + p.z*ca);
    float mu = clamp(dot(p, -d), 0.0, 1.0);
    vec3 w = vec3(fb(r*0.9 + t*0.004), fb(r*0.9 + 0.4), fb(r*0.9 + 0.7 - t*0.004)) - 0.5;
    float g1 = texture(gur, r*3.1 + w*0.22 + vec3(0.0, t*0.010, 0.0)).b;        // ince granul
    float g2 = texture(gur, r*1.25 + w*0.35 - vec3(t*0.006, 0.0, 0.0)).g;       // ust granul
    float g3 = fb(r*0.42 + w*0.25 + vec3(0.0, 0.0, t*0.003));                   // etkin bolgeler
    float f = 0.42*g1 + 0.33*g2 + 0.45*g3;
    f = smoothstep(0.34, 0.95, f);
    float leke = smoothstep(0.10, 0.0, abs(r.y - 0.28) - 0.08) * smoothstep(0.60, 0.72, fb(r*0.75 + 0.2));
    vec3 k0 = vec3(0.42, 0.055, 0.004), k1 = vec3(1.02, 0.34, 0.035), k2 = vec3(1.25, 0.74, 0.22);
    vec3 s1 = f < 0.5 ? mix(k0, k1, f*2.0) : mix(k1, k2, f*2.0 - 1.0);
    s1 *= mix(1.0, 0.30, leke);
    float kar = 0.34 + 0.66*pow(mu, 0.55);
    s1 *= kar; s1.g *= 0.80 + 0.20*mu; 
    s1 += vec3(0.50, 0.13, 0.02) * pow(1.0 - mu, 5.0);
    col = s1 * guc;
  } else {
    vec3 p = eye - d*b; float rr = length(p)/R; vec3 n = p/(rr*R);
    float e = rr - 1.0;
    float tel = texture(gur, n*0.55 + vec3(0.0, t*0.004, 0.0)).r*0.6 + texture(gur, n*1.7 + t*0.003).g*0.4;
    col += vec3(1.0, 0.36, 0.07) * (0.50*exp(-e*22.0) + 0.20*exp(-e*5.0)*(0.35 + 1.1*tel)) * guc;
    float fis = smoothstep(0.60, 0.78, texture(gur, n*0.9 + vec3(0.2, t*0.002, 0.5)).r) ;
    float ince = texture(gur, n*3.0 + vec3(0.0, e*2.0 - t*0.02, 0.0)).g;
    col += vec3(1.0, 0.24, 0.05) * fis * smoothstep(0.16, 0.0, e) * smoothstep(0.30, 0.75, ince) * 0.85 * guc;
  }
  frag = vec4(col, 1.0);
  gl_FragDepth = 0.99999;
}
"""

FS_PLAZMA = """
#version 330
in vec2 uv; out vec4 frag;
uniform sampler3D gur; uniform float R0, A, KAP, DEL, t, guc, seed, rsol, cik; uniform vec3 renk;
""" + GLSL_ISIN + """
float yari(vec3 p){                       // D kesitte yaklasik kucuk yaricap (0 merkez, 1 plazma kenari)
  float r = length(p.xz) - R0, y = p.y/KAP;
  float s = sqrt(r*r + y*y) + 1e-5;
  return (s + DEL*y*y/ max(A, 0.1) * 0.55)/A;
}
void main(){
  vec3 d = isin(uv);
  // solenoid silindiri: isin orada durur
  float tmax = 60.0;
  { vec2 o = eye.xz, v = d.xz; float a = dot(v,v), b = dot(o,v), c = dot(o,o) - rsol*rsol, h = b*b - a*c;
    if (h > 0.0){ float q = (-b - sqrt(h))/a; if (q > 0.0 && abs(eye.y + d.y*q) < 2.6 && length(o) > rsol) tmax = q; } }
  // sinir kuresi
  float b = dot(eye, d), c = dot(eye, eye) - 4.6*4.6, h = b*b - c;
  if (h <= 0.0) discard;
  float s0 = max(-b - sqrt(h), 0.02), s1 = min(-b + sqrt(h), tmax);
  if (s1 <= s0) discard;
  const int N = 150;
  float ds = (s1 - s0)/float(N);
  float j = hash12(gl_FragCoord.xy + seed*61.0);
  vec3 col = vec3(0.0); float ilk = -1.0; bool ic = false;
  for (int i = 0; i < N; i++){
    float s = s0 + (float(i) + j)*ds; vec3 p = eye + d*s;
    float a = yari(p);
    if (a < 1.12){
      if (ilk < 0.0) ilk = s;
      ic = true;
      float ph = atan(p.x, p.z), th = atan(p.y/KAP, length(p.xz) - R0);
      float v = th - ph/2.6;                                   // alan cizgisi etiketi
      vec3 u = vec3(cos(v)*0.45, sin(v)*0.45, a*0.9 + ph*0.04 - t*0.05);
      float lif = texture(gur, u + vec3(t*0.03, 0.0, 0.0)).b;
      float lif2 = texture(gur, vec3(cos(v), sin(v), ph*0.10 - t*0.11)).g;
      float kenar = exp(-pow((a - 0.92)/0.085, 2.0));
      float gov = smoothstep(1.0, 0.2, a);
      float alt = 1.0 + 1.6*smoothstep(0.75, 1.05, -p.y/(KAP*A));                     // altta daha parlak (yonlendirici bolgesi)
      col += (renk*kenar*(0.40 + 1.5*lif*lif2*1.6)*alt*0.80 + vec3(0.50, 0.22, 1.0)*gov*(0.035 + 0.06*lif)) * ds;
    } else if (ic && a > cik) break;                                        // ilk kesintisiz parca
  }
  if (ilk < 0.0) discard;
  col *= guc * (1.0 + 0.04*sin(t*11.0) + 0.03*sin(t*27.0));
  frag = vec4(col, clamp(0.10*guc*length(col), 0.0, 0.25));
  gl_FragDepth = derinlik(eye + d*ilk);
}
"""


def gunes(S, R=10.0, t=0.0, guc=1.0):
    def ciz(R_, S_, cam):
        prog, vao = arka.program(R_, "gunes", FS_GUNES)
        R_.ctx.enable(R_.mgl.DEPTH_TEST)
        R_.ctx.depth_func = "<="
        R_.ctx.disable(R_.mgl.BLEND)
        arka.doku3d(R_).use(8)
        arka.ayarla(prog, gur=8, R=float(R), t=float(t), guc=float(guc))
        arka.kamera(prog, cam)
        vao.render(R_.mgl.TRIANGLES, vertices=3)
        R_.ctx.depth_func = "<"
        R_.ctx.enable(R_.mgl.BLEND)
    S.arka = ciz


def plazma(S, t, guc=1.0, R0=3.0, A=0.84, KAP=1.55, DEL=0.30, renk=(1.0, 0.17, 0.48), rsol=0.80, cik=1.0):
    if guc <= 0.002:
        return

    def ciz(R_, S_, cam):
        import gercekci as G
        prog, vao = arka.program(R_, "plazma", FS_PLAZMA)
        arka.doku3d(R_).use(8)
        arka.ayarla(prog, gur=8, R0=R0, A=A, KAP=KAP, DEL=DEL, t=float(t), guc=float(guc), renk=renk, rsol=rsol, cik=cik, seed=float(G._SEED[0]))
        arka.kamera(prog, cam)
        vao.render(R_.mgl.TRIANGLES, vertices=3)
    S.on_cizim = ciz
