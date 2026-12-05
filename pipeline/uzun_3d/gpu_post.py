"""KALITE=2 son isleme (gercekci._post_q2 -> _post) ekran kartinda.

CPU zinciriyle ayni adimlar ve ayni cekirdekler:
- nan/inf temizligi, min 60; SSAO (ao: Gauss 1,5 yarim cozunurlukte + dogrusal buyutme)
- alan derinligi: coc (derinlik en yakin komsu buyutme) + Gauss 6; yarim cozunurluk kutu ortalamasi
  (INTER_AREA, tam bolum) + Gauss 2 / Gauss 6 + dogrusal buyutme, k1/k2 karisimi
- pozlama; isima: ceyrek cozunurluk kutu ortalamasi, esik, Gauss 3/10/28 (0,5/0,35/0,25), dogrusal buyutme
- renk tonu, ACES, 1/2,2 gama, vinyet, x255, [0,255] kirpma ve tamsayiya kesme (astype uint8 gibi)
Gauss cekirdekleri cv2.getGaussianKernel ile (ksize = round(8*sigma+1)|1, CV_32F), kenar BORDER_REFLECT_101;
INTER_LINEAR = yari piksel merkezli dogrusal (GL LINEAR + CLAMP_TO_EDGE). Yalniz SS = 1 ve W, H 4'e bolunurken
kullanilir; aksi halde gercekci.py CPU yoluna doner. GPU_SONISLEME=0 ile kapatilir.
"""
import cv2
import numpy as np

VS = """
#version 330
in vec2 in_xy; out vec2 uv;
void main(){ uv = in_xy*0.5+0.5; gl_Position = vec4(in_xy, 0.0, 1.0); }
"""

FS_BLUR = """
#version 330
uniform sampler2D src; uniform sampler2D ker; uniform int axis; uniform int r;
out vec4 frag;
int refl(int i, int n){
  if (n == 1) return 0;
  int p = 2*n - 2;                       // GLSL'de negatif % tanimsiz: yansitmayi dongüyle yap
  for (int it = 0; it < 8; it++){ if (i < 0) i = -i; if (i >= n) i = p - i; if (i >= 0 && i < n) break; }
  return i;
}
void main(){
  ivec2 sz = textureSize(src, 0); ivec2 c = ivec2(gl_FragCoord.xy);
  vec4 acc = vec4(0.0);
  for (int k = -r; k <= r; k++){
    ivec2 q = c;
    if (axis == 0) q.x = refl(c.x + k, sz.x); else q.y = refl(c.y + k, sz.y);
    acc += texelFetch(ker, ivec2(k + r, 0), 0).r * texelFetch(src, q, 0);
  }
  frag = acc;
}
"""

FS_BOX = """
#version 330
uniform sampler2D src; uniform int f; uniform float th;
out vec4 frag;
void main(){
  ivec2 c = ivec2(gl_FragCoord.xy) * f;
  vec4 acc = vec4(0.0);
  for (int y = 0; y < f; y++) for (int x = 0; x < f; x++) acc += texelFetch(src, c + ivec2(x, y), 0);
  acc /= float(f*f);
  if (th >= 0.0) acc = max(acc - vec4(th), vec4(0.0));
  frag = acc;
}
"""

FS_PREP = """
#version 330
uniform sampler2D img; uniform sampler2D aoB; uniform sampler2D geo;
uniform int useAO; uniform float ssao; uniform float aperture; uniform float focus; uniform float far;
in vec2 uv; out vec4 frag;
float temiz(float v){ if (isnan(v)) return 0.0; if (isinf(v)) return v > 0.0 ? 60.0 : 0.0; return min(v, 60.0); }
void main(){
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec3 h0 = texelFetch(img, c, 0).rgb;
  vec3 h = vec3(temiz(h0.r), temiz(h0.g), temiz(h0.b));
  if (useAO == 1){ float a = texture(aoB, uv).r; h *= (1.0 - ssao * (1.0 - a)); }
  float coc = 0.0;
  if (aperture > 0.0){
    float d = texelFetch(geo, c / 2, 0).a;
    if (d <= 0.0) d = far;
    coc = clamp(abs(1.0 / max(d, 1e-3) - 1.0 / focus) * focus * aperture, 0.0, 1.0);
  }
  frag = vec4(h, coc);
}
"""

FS_DOF = """
#version 330
uniform sampler2D A; uniform sampler2D C; uniform sampler2D B1; uniform sampler2D B2;
uniform float aperture; uniform float exposure;
in vec2 uv; out vec4 frag;
void main(){
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec3 h = texelFetch(A, c, 0).rgb;
  if (aperture > 0.0){
    float coc = texelFetch(C, c, 0).a;
    float k1 = clamp(coc * 2.0, 0.0, 1.0); float k2 = clamp(coc * 2.0 - 1.0, 0.0, 1.0);
    h = h * (1.0 - k1) + texture(B1, uv).rgb * k1;
    h = h * (1.0 - k2) + texture(B2, uv).rgb * k2;
  }
  frag = vec4(h * exposure, 1.0);
}
"""

FS_SON = """
#version 330
uniform sampler2D D; uniform sampler2D Q3; uniform sampler2D Q10; uniform sampler2D Q28;
uniform float bloom; uniform vec3 tint; uniform float vig; uniform vec2 WH;
in vec2 uv; out vec4 frag;
void main(){
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec3 h = texelFetch(D, c, 0).rgb;
  if (bloom > 0.0){
    vec3 bl = texture(Q3, uv).rgb * 0.5 + texture(Q10, uv).rgb * 0.35 + texture(Q28, uv).rgb * 0.25;
    h += bl * bloom;
  }
  h *= tint;
  vec3 o = clamp((h * (2.51 * h + 0.03)) / (h * (2.43 * h + 0.59) + 0.14), 0.0, 1.0);
  o = pow(o, vec3(1.0 / 2.2));
  if (vig > 0.0){
    float x = gl_FragCoord.x - 0.5;
    float y = WH.y - 1.0 - (gl_FragCoord.y - 0.5);       // numpy satiri (ust = 0)
    float r = sqrt(pow((x - WH.x / 2.0) / (WH.x / 2.0), 2.0) + pow((y - WH.y / 2.0) / (WH.y / 2.0), 2.0)) / 1.414;
    o *= 1.0 - vig * pow(clamp(r - 0.3, 0.0, 1.0), 1.5);
  }
  o = floor(clamp(o * 255.0, 0.0, 255.0));
  frag = vec4(o / 255.0, 1.0);
}
"""


FS_LIN = """
#version 330
uniform sampler2D src;
out vec4 frag;
void main(){
  vec3 im = texelFetch(src, ivec2(gl_FragCoord.xy), 0).rgb;
  frag = vec4(im * im * (0.7 + 0.3 * im), 0.0);
}
"""

FS_BIR = """
#version 330
uniform sampler2D acc; uniform sampler2D grn; uniform float nn; uniform float grain;
out vec4 frag;
void main(){
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec3 lin = texelFetch(acc, c, 0).rgb / nn;
  vec3 x = sqrt(max(lin, vec3(0.0)));
  for (int i = 0; i < 3; i++){
    vec3 f = x * x * (0.7 + 0.3 * x) - lin;
    vec3 d = x * (1.4 + 0.9 * x) + 1e-6;
    x = clamp(x - f / d, 0.0, 1.0);
  }
  vec3 o = x * 255.0;
  if (grain > 0.0) o += texelFetch(grn, c, 0).r * grain;
  o = floor(clamp(o, 0.0, 255.0));
  frag = vec4(o / 255.0, 1.0);
}
"""


class GpuPost:
    def __init__(self, ctx):
        import moderngl
        self.mgl = moderngl
        self.ctx = ctx
        self.p_blur = ctx.program(vertex_shader=VS, fragment_shader=FS_BLUR)
        self.p_box = ctx.program(vertex_shader=VS, fragment_shader=FS_BOX)
        self.p_prep = ctx.program(vertex_shader=VS, fragment_shader=FS_PREP)
        self.p_dof = ctx.program(vertex_shader=VS, fragment_shader=FS_DOF)
        self.p_son = ctx.program(vertex_shader=VS, fragment_shader=FS_SON)
        self.p_lin = ctx.program(vertex_shader=VS, fragment_shader=FS_LIN)
        self.p_bir = ctx.program(vertex_shader=VS, fragment_shader=FS_BIR)
        buf = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes())
        self.vaos = {p: ctx.vertex_array(p, [(buf, "2f", "in_xy")])
                     for p in (self.p_blur, self.p_box, self.p_prep, self.p_dof, self.p_son, self.p_lin, self.p_bir)}
        self.tex = {}
        self.ker = {}
        self.fbos = {}
        self.grn = {}

    # -------------------------------------------------------------- KALITE=2 birikim (gercekci.birikim ile ayni)
    def bir_basla(self, w, h):
        acc = self._t("acc", w, h)
        self._fbo(acc).use()
        self.ctx.viewport = (0, 0, w, h)
        self.ctx.clear(0.0, 0.0, 0.0, 0.0)
        self._bir_wh = (w, h)

    def bir_ekle(self, im):
        """im: uint8 HxWx3 (numpy satir 0 = ust). Dogrusal isikta acc'ye eklenir (float32, ayni sira)."""
        w, h = self._bir_wh
        src = self._t("alt", w, h, 3, "f1")
        src.write(np.ascontiguousarray(im[::-1]).tobytes(), alignment=1)
        acc = self._t("acc", w, h)
        self.ctx.disable(self.mgl.DEPTH_TEST)
        self.ctx.enable(self.mgl.BLEND)
        self.ctx.blend_func = (self.mgl.ONE, self.mgl.ONE)
        try:
            self._run(self.p_lin, acc, [("src", src)], {})
        finally:
            self.ctx.disable(self.mgl.BLEND)
            self.ctx.blend_func = (self.mgl.ONE, self.mgl.ONE_MINUS_SRC_ALPHA)

    def bir_bitir(self, n, grn_arr, gkey, grain):
        w, h = self._bir_wh
        acc = self._t("acc", w, h)
        g = self._t("bos", 1, 1)
        if grain > 0 and grn_arr is not None:
            g = self.grn.get(gkey)
            if g is None:
                g = self.ctx.texture((w, h), 1, data=np.ascontiguousarray(grn_arr[::-1], np.float32).tobytes(), dtype="f4")
                g.filter = (self.mgl.NEAREST, self.mgl.NEAREST)
                self.grn[gkey] = g
        out = self._t("bir_son", w, h, 4, "f1")
        self.ctx.disable(self.mgl.BLEND)
        self._run(self.p_bir, out, [("acc", acc), ("grn", g)],
                  {"nn": float(n), "grain": float(grain)})
        raw = self._fbo(out).read(components=3, alignment=1)
        return np.frombuffer(raw, np.uint8).reshape(h, w, 3)[::-1].copy()

    # -------------------------------------------------------------- yardimcilar
    def _t(self, name, w, h, comps=4, dtype="f4"):
        k = (name, w, h, comps, dtype)
        t = self.tex.get(k)
        if t is None:
            t = self.ctx.texture((w, h), comps, dtype=dtype)
            t.filter = (self.mgl.LINEAR, self.mgl.LINEAR)
            t.repeat_x = t.repeat_y = False
            self.tex[k] = t
        return t

    def _fbo(self, t):
        f = self.fbos.get(id(t))
        if f is None:
            f = self.ctx.framebuffer(color_attachments=[t])
            self.fbos[id(t)] = f
        return f

    def _kernel(self, sigma):
        k = self.ker.get(sigma)
        if k is None:
            ks = int(round(sigma * 4 * 2 + 1)) | 1
            g = cv2.getGaussianKernel(ks, sigma, cv2.CV_32F).reshape(-1).astype(np.float32)
            t = self.ctx.texture((ks, 1), 1, data=g.tobytes(), dtype="f4")
            t.filter = (self.mgl.NEAREST, self.mgl.NEAREST)
            k = (t, ks // 2)
            self.ker[sigma] = k
        return k

    def _run(self, prog, dst, binds, uni):
        self._fbo(dst).use()
        self.ctx.viewport = (0, 0, dst.width, dst.height)
        for i, (name, tex) in enumerate(binds):
            tex.use(i)
            if name in prog:
                prog[name].value = i
        for k, v in uni.items():
            if k in prog:
                prog[k].value = v
        self.vaos[prog].render(self.mgl.TRIANGLES, vertices=3)

    def _blur(self, src, sigma, tag):
        w, h = src.width, src.height
        kt, r = self._kernel(sigma)
        tmp = self._t("tmp_" + tag, w, h)
        out = self._t("blur_" + tag, w, h)
        self._run(self.p_blur, tmp, [("src", src), ("ker", kt)], {"axis": 0, "r": r})
        self._run(self.p_blur, out, [("src", tmp), ("ker", kt)], {"axis": 1, "r": r})
        return out

    def _box(self, src, f, tag, th=-1.0):
        out = self._t("box_" + tag, src.width // f, src.height // f)
        self._run(self.p_box, out, [("src", src)], {"f": f, "th": float(th)})
        return out

    # -------------------------------------------------------------- zincir
    def run(self, S, cam, img_tex, geo_tex, ao_tex, ao_ok, W, H):
        ctx = self.ctx
        ctx.disable(self.mgl.DEPTH_TEST)
        ctx.disable(self.mgl.BLEND)
        use_ao = bool(ao_ok and S.ssao > 0)
        aoB = self._blur(ao_tex, 1.5, "ao") if use_ao else self._t("bos", 1, 1)
        A = self._t("A", W, H)
        ap = float(cam.aperture)
        self._run(self.p_prep, A, [("img", img_tex), ("aoB", aoB), ("geo", geo_tex)],
                  {"useAO": 1 if use_ao else 0, "ssao": float(S.ssao), "aperture": ap,
                   "focus": float(cam.focus) if ap > 0 else 1.0, "far": float(cam.far)})
        if ap > 0:
            Cb = self._blur(A, 6.0, "coc")
            small = self._box(A, 2, "yarim")
            B1 = self._blur(small, 2.0, "b1")
            B2 = self._blur(small, 6.0, "b2")
        else:
            Cb = B1 = B2 = A
        D = self._t("D", W, H)
        self._run(self.p_dof, D, [("A", A), ("C", Cb), ("B1", B1), ("B2", B2)],
                  {"aperture": ap, "exposure": float(S.exposure)})
        bl = float(S.bloom)
        if bl > 0:
            q = self._box(D, 4, "ceyrek", th=float(S.bloom_th))
            Q3, Q10, Q28 = self._blur(q, 3.0, "q3"), self._blur(q, 10.0, "q10"), self._blur(q, 28.0, "q28")
        else:
            Q3 = Q10 = Q28 = D
        out = self._t("son", W, H, 4, "f1")
        tint = tuple(float(x) for x in (S.tint if S.tint is not None else (1.0, 1.0, 1.0)))
        self._run(self.p_son, out, [("D", D), ("Q3", Q3), ("Q10", Q10), ("Q28", Q28)],
                  {"bloom": bl, "tint": tint, "vig": float(S.vignette), "WH": (float(W), float(H))})
        raw = self._fbo(out).read(components=3, alignment=1)
        return np.frombuffer(raw, np.uint8).reshape(H, W, 3)[::-1].copy()
