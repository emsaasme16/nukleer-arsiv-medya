"""Tam ekran arka plan gecisleri icin ortak parcalar (2026-11-29, dunya / bulut / kozmik).

`gercekci.Sahne` nesnesine `S.arka = fn(R, S, cam)` atanirsa motor gokyuzu yerine bunu cizer (self.ms bagli, derinlik
1.0 ile temizlenmis). `S.on_cizim = fn(R, S, cam)` saydam nesnelerden ve parcaciklardan sonra cagrilir (derinlik testi
acik, derinlik yazimi kapali). Atanmazsa motor bire bir eskisi gibi calisir.

- `gurultu_hacmi()`: 128^3 RGBA uint8 dosenebilir gurultu (R: Perlin-Worley, G/B/A: 4/8/16 hucreli Worley fbm).
  Ilk cagrida uretilir (~15 sn), `~/.cache/nukleer_arsiv/` altina yazilir (atomik), sonra dosyadan okunur.
- `doku3d(R)`, `program(R, ad, fs)`, `tam_ekran(R, prog)`, `ara_hedef(R, ad, olcek)`: moderngl yardimcilari.
- `GLSL_ISIN`: invVP'den goz isini (`isin(uv)`), `derinlik_yaz(p)` (dunya noktasindan gl_FragDepth).
"""
import os
import numpy as np

ONBELLEK = os.environ.get("NA_ONBELLEK", os.path.join(os.path.expanduser("~"), ".cache", "nukleer_arsiv"))

VS_TAM = """
#version 330
in vec2 in_xy; out vec2 uv;
void main(){ uv = in_xy*0.5+0.5; gl_Position = vec4(in_xy, 0.0, 1.0); }
"""

GLSL_ISIN = """
uniform mat4 invVP; uniform mat4 VPm; uniform vec3 eye; uniform mat4 invP; uniform mat3 kamR;
// goz isini: yakin duzlemdeki nokta goruntu uzayinda (kucuk sayilar) -> dunya yonu. invVP ile uzak duzlem
// uzerinden kurmak (yakin/uzak orani 1e6) float32'de yonleri nicemleyip ekranda kare bloklar uretiyordu.
vec3 isin(vec2 uv){
  vec4 a = invP * vec4(uv*2.0-1.0, -1.0, 1.0);
  return normalize(kamR * (a.xyz/a.w));
}
float derinlik(vec3 p){ vec4 c = VPm * vec4(p, 1.0); return clamp((c.z/c.w)*0.5 + 0.5, 0.0, 1.0); }
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float hash13(vec3 p3){ p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
vec3 hash33(vec3 p3){ p3 = fract(p3 * vec3(.1031, .1030, .0973)); p3 += dot(p3, p3.yxz+33.33);
  return fract((p3.xxy + p3.yxx)*p3.zyx); }
"""


def _atomik_kaydet(yol, arr):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    tmp = yol + ".%d.tmp.npy" % os.getpid()
    np.save(tmp, arr)
    os.replace(tmp, yol)


def onbellek(ad, uretici):
    """ad.npy onbellekte varsa oku, yoksa uret + atomik yaz (cok surecli render'da guvenli)."""
    yol = os.path.join(ONBELLEK, ad + ".npy")
    if os.path.exists(yol):
        try:
            return np.load(yol)
        except Exception:
            pass
    arr = uretici()
    _atomik_kaydet(yol, arr)
    return arr


# ----------------------------------------------------------------- dosenebilir gurultu (numpy)
def spektral(n, beta, kmin, kmax, rng):
    """periyodik (dosenebilir) gurultu: beyaz gurultu Fourier'de |k|^-beta ile suzulur, ortalama 0 std 1."""
    kx = np.fft.fftfreq(n) * n
    kz = np.fft.rfftfreq(n) * n
    K = np.sqrt(kx[:, None, None] ** 2 + kx[None, :, None] ** 2 + kz[None, None, :] ** 2)
    amp = np.where((K >= kmin) & (K <= kmax), np.maximum(K, 1e-6) ** (-beta), 0.0)
    amp *= np.exp(-(K / kmax) ** 2 * 0.5)
    ph = np.exp(2j * np.pi * rng.random(amp.shape))
    f = np.fft.irfftn(amp * ph, s=(n, n, n))
    return ((f - f.mean()) / (f.std() + 1e-9)).astype(np.float32)


def worley(n, cells, rng):
    """dosenebilir Worley F1 (0 hucre merkezinde, ~1 hucre kenarinda), ters cevrilmis: 1 - d."""
    pts = rng.random((cells, cells, cells, 3)).astype(np.float32)
    g = (np.arange(n, dtype=np.float32) + 0.5) * cells / n
    ci = np.floor(g).astype(np.int32)
    fr = g - ci
    best = np.full((n, n, n), 9.0, np.float32)
    for dx in (-1, 0, 1):
        ix = (ci + dx) % cells
        for dy in (-1, 0, 1):
            iy = (ci + dy) % cells
            for dz in (-1, 0, 1):
                iz = (ci + dz) % cells
                P = pts[ix[:, None, None], iy[None, :, None], iz[None, None, :]]
                ddx = dx + P[..., 0] - fr[:, None, None]
                ddy = dy + P[..., 1] - fr[None, :, None]
                ddz = dz + P[..., 2] - fr[None, None, :]
                np.minimum(best, ddx * ddx + ddy * ddy + ddz * ddz, out=best)
    return np.clip(1.0 - np.sqrt(best), 0.0, 1.0)


def _gurultu_uret(n=128):
    rng = np.random.default_rng(20261129)
    perlin = spektral(n, 1.6, 1.5, 24.0, rng)
    perlin = np.clip(0.5 + 0.2 * perlin, 0, 1)
    w = [worley(n, c, rng) for c in (4, 8, 16, 32)]
    wf = [w[0] * 0.625 + w[1] * 0.25 + w[2] * 0.125, w[1] * 0.625 + w[2] * 0.25 + w[3] * 0.125,
          w[2] * 0.75 + w[3] * 0.25]
    # Perlin-Worley: perlin'i worley fbm ile yeniden esle (kabarik kumulus taban sekli)
    pw = np.clip((perlin - (wf[0] - 1.0)) / (1.0 - (wf[0] - 1.0)), 0, 1)
    pw = (pw - pw.min()) / (pw.max() - pw.min() + 1e-9)
    out = np.stack([pw, wf[0], wf[1], wf[2]], -1)
    out = (out - out.min(axis=(0, 1, 2))) / (np.ptp(out, axis=(0, 1, 2)) + 1e-9)
    return (out * 255 + 0.5).astype(np.uint8)


def gurultu_hacmi():
    return onbellek("gurultu128_v1", _gurultu_uret)


# ----------------------------------------------------------------- moderngl yardimcilari
def doku3d(R):
    t = getattr(R, "_na_gurultu3d", None)
    if t is None:
        v = np.ascontiguousarray(gurultu_hacmi())
        # numpy (x, y, z, c) -> GL: x en hizli degisen; (z, y, x) siraya cevir
        v = np.ascontiguousarray(v.transpose(2, 1, 0, 3))
        t = R.ctx.texture3d((128, 128, 128), 4, v.tobytes())
        t.filter = (R.mgl.LINEAR, R.mgl.LINEAR)          # dongu icinde turev yok: mip kullanilmaz
        t.repeat_x = t.repeat_y = t.repeat_z = True
        R._na_gurultu3d = t
    return t


def doku2d(R, ad, arr, mip=True, tekrar_x=True, tekrar_y=False):
    """arr (h, w, c) uint8 ya da float32 -> onbellekli 2D doku (satir 0 = v 0)."""
    cache = R.__dict__.setdefault("_na_doku", {})
    t = cache.get(ad)
    if t is None:
        a = np.ascontiguousarray(arr)
        h, w, c = a.shape
        t = R.ctx.texture((w, h), c, a.tobytes(), dtype="f1" if a.dtype == np.uint8 else "f4")
        if mip:
            t.build_mipmaps()
            t.filter = (R.mgl.LINEAR_MIPMAP_LINEAR, R.mgl.LINEAR)
            t.anisotropy = 8.0
        else:
            t.filter = (R.mgl.LINEAR, R.mgl.LINEAR)
        t.repeat_x, t.repeat_y = tekrar_x, tekrar_y
        cache[ad] = t
    return t


def program(R, ad, fs, vs=VS_TAM):
    cache = R.__dict__.setdefault("_na_prog", {})
    p = cache.get(ad)
    if p is None:
        prog = R.ctx.program(vertex_shader=vs, fragment_shader=fs)
        vao = None
        if vs is VS_TAM:
            buf = R.ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes())
            vao = R.ctx.vertex_array(prog, [(buf, "2f", "in_xy")])
        p = (prog, vao)
        cache[ad] = p
    return p


def ayarla(prog, **kw):
    for k, v in kw.items():
        if k not in prog:
            continue
        if isinstance(v, np.ndarray) and v.ndim == 2:
            prog[k].write(np.ascontiguousarray(v.T, np.float32).tobytes())
        elif isinstance(v, (tuple, list, np.ndarray)):
            prog[k].value = tuple(float(x) for x in v)
        else:
            prog[k].value = v


def kamera(prog, cam):
    ayarla(prog, invVP=np.linalg.inv(cam.VP), VPm=cam.VP, invP=np.linalg.inv(cam.P), eye=tuple(float(x) for x in cam.eye))
    if "kamR" in prog:
        prog["kamR"].write(np.ascontiguousarray(cam.V[:3, :3], np.float32).tobytes())   # sutun-oncelikli: V^T


def tam_ekran(R, p):
    p[1].render(R.mgl.TRIANGLES, vertices=3)


def ara_hedef(R, ad, olcek):
    """ic cozunurlugun `olcek` kati RGBA f4 doku + framebuffer (yarim cozunurluk bulut vb.)."""
    cache = R.__dict__.setdefault("_na_fbo", {})
    w, h = max(1, int(round(R.RW * olcek))), max(1, int(round(R.RH * olcek)))
    k = (ad, w, h)
    f = cache.get(k)
    if f is None:
        tex = R.ctx.texture((w, h), 4, dtype="f4")
        tex.filter = (R.mgl.LINEAR, R.mgl.LINEAR)
        tex.repeat_x = tex.repeat_y = False
        f = (tex, R.ctx.framebuffer(color_attachments=[tex]), w, h)
        cache[k] = f
    return f


FS_KOPYA = """
#version 330
uniform sampler2D src; uniform vec2 srcPx;
in vec2 uv; out vec4 frag;
// 4 noktali bikubik (Catmull-Rom yerine B-spline yumusak) buyutme: yarim cozunurluk bulut icin
vec4 cubic(float v){ vec4 n = vec4(1.0, 2.0, 3.0, 4.0) - v; vec4 s = n*n*n;
  float x = s.x; float y = s.y - 4.0*s.x; float z = s.z - 4.0*s.y + 6.0*s.x; float w = 6.0 - x - y - z;
  return vec4(x, y, z, w) * (1.0/6.0); }
vec4 bicubic(sampler2D t, vec2 tc){
  vec2 ts = 1.0/srcPx; tc = tc*srcPx - 0.5; vec2 fx = fract(tc); tc -= fx;
  vec4 xc = cubic(fx.x), yc = cubic(fx.y);
  vec4 c = tc.xxyy + vec2(-0.5, 1.5).xyxy; vec4 s = vec4(xc.xz + xc.yw, yc.xz + yc.yw);
  vec4 off = c + vec4(xc.yw, yc.yw)/s;
  off *= ts.xxyy;
  vec4 s0 = texture(t, off.xz), s1 = texture(t, off.yz), s2 = texture(t, off.xw), s3 = texture(t, off.yw);
  float sx = s.x/(s.x + s.y), sy = s.z/(s.z + s.w);
  return mix(mix(s3, s2, sx), mix(s1, s0, sx), sy); }
void main(){ vec4 c = bicubic(src, uv); frag = vec4(c.rgb, 1.0); }
"""


def kopyala(R, tex, w, h):
    """ara dokuyu ms'e (tam ekran, opak) bikubik buyutmeyle yazar."""
    p = program(R, "na_kopya", FS_KOPYA)
    R.ms.use()
    R.ctx.viewport = (0, 0, R.RW, R.RH)
    R.ctx.disable(R.mgl.DEPTH_TEST)
    R.ctx.disable(R.mgl.BLEND)
    tex.use(0)
    ayarla(p[0], src=0, srcPx=(float(w), float(h)))
    tam_ekran(R, p)
