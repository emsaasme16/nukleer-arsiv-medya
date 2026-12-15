"""Shorts betiklerinin ortak govdesi (2026-12-14): kelime zamanlari, kutulu yazi, kapanis karti, parlaklik esitleme,
olcum ve komut satiri. Konu betigi sahneleri, SHOTS listesini ve yazilar(img, t) fonksiyonunu verir.

    from short_kit import *
    K = Kisa(NAME, vurgu=[...], degistir={...}, kaynak=[(metin, renk, font), ...], bolum=None, sure=4.0)
    Z = dict(x=K.zt("kelime"), ...)
    K.kur("render_x_3d", SHOTS, yazilar);  frame = K.frame
    if __name__ == "__main__": K.calistir()
Parlaklik hedefi: metinler/<ad>.hedef.json (NORM=0 ... olc komutu yazar; yoksa esitleme kapali).
"""
from dikey_kit import *
import render_reaktor_kritik_3d as rk
from altyazi_kelime import Altyazi

O = 1.0
NOTXT = os.environ.get("NOTXT") == "1"
NORM = os.environ.get("NORM", "1") == "1"


def _tr(x):
    return x.replace("İ", "i").replace("I", "ı").lower().rstrip(".,;:!?")


def kc(u, e0, e1, g0, g1=None, fov=46, dur=3.0, near=0.05, far=5000, ap=0.0):
    """dogrusal + yumusak kamera kaymasi."""
    g1 = g0 if g1 is None else g1
    k = sm(u / dur) * 0.6 + (u / dur) * 0.4
    return Cam(tuple(lerp(e0, e1, k)), tuple(lerp(g0, g1, k)), fov=fov, near=near, far=far, aperture=ap)


def koyu_kutu(img, x0, y0, x1, y1, a):
    if a <= 0.003:
        return
    sub = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (sub * (1 - 0.58 * a) + np.array([6, 12, 30], np.float32) * 0.58 * a).astype(np.uint8)


def kutu(img, t, a0, a1, rows, r=0.25, y0=400):
    """rows: [(metin, renk, boyut, gelis_zamani ya da None)]; kutu a0-a1 arasinda."""
    k = win(t, a0, a1, r)
    if k <= 0.003:
        return
    ys, y = [], y0 + rows[0][2] * 0.1
    for i, r_ in enumerate(rows):
        if i:
            y += 0.5 * (rows[i - 1][2] + r_[2]) * 1.25
        ys.append(int(y))
    koyu_kutu(img, 60, y0 - 70, 1020, int(ys[-1] + rows[-1][2] * 0.5 + 45), k)
    for (txt, col, s, tg), yy in zip(rows, ys):
        label(img, txt, 540, yy, k * (1.0 if tg is None else fade(t, tg - 0.1, tg + 0.2)), s, col, F_XB if s >= 70 else F_B, 900)


def etiket(img, cam, p, txt, a, col=WHITE, size=44, dx=0, dy=0):
    """3B noktaya bagli hap etiket."""
    if a <= 0.003:
        return
    x, y = proj(cam, p)
    x, y = x + dx, y + dy
    if 80 < x < 1000 and 640 < y < 1290:
        blit(img, pill(txt, F_B, size, NAVYTXT, col, padx=24, pady=10, fill=col, fill_a=0.94), int(x), int(y), op=a)


_NT = np.random.default_rng(77).uniform(-1, 1, (32, 32, 32))


def g3(P, f=1.0, oct=4, kes=0.5):
    """3B deger gurultusu (fbm), yaklasik -1..1; tekrar eden sinus deseni gorunmesin diye."""
    P = np.asarray(P, float) * f
    out, a, top = np.zeros(P.shape[:-1]), 1.0, 0.0
    for o in range(oct):
        q = P + 13.7 * o
        i = np.floor(q).astype(int)
        w = q - i
        w = w * w * (3 - 2 * w)
        v = 0.0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    c = _NT[(i[..., 0] + dx) % 32, (i[..., 1] + dy) % 32, (i[..., 2] + dz) % 32]
                    v = v + c * (w[..., 0] if dx else 1 - w[..., 0]) * (w[..., 1] if dy else 1 - w[..., 1]) * (w[..., 2] if dz else 1 - w[..., 2])
        out += a * v
        top += a
        a *= kes
        P = P * 2.03
    return out / top


class Kisa:
    def __init__(self, ad, vurgu, degistir=None, kaynak=(), bolum=None, kapanis=4.0):
        self.ad, self.kaynak, self.bolum = ad, kaynak, bolum
        self.words = os.path.join(HERE, "metinler", ad + ".words.json")
        self.W = json.load(open(self.words, encoding="utf-8"))["words"]
        self.devami, self.takip = self.zt("Devamı") - 0.05, self.zt("Takip") + 0.04
        self.son = self.devami - 0.15
        self.total = float(os.environ.get("TOTAL_SN", "%.2f" % (self.son + kapanis)))
        self.nframes = int(round(self.total * FPS))
        self.ay = Altyazi(self.words, O, vurgu, degistir or {}, son=self.son)
        self.hedef_fn = os.path.join(HERE, "metinler", ad + ".hedef.json")
        self.hedef = json.load(open(self.hedef_fn)) if os.path.exists(self.hedef_fn) else None

    def zt(self, txt, n=1):
        k = 0
        for w in self.W:
            if _tr(w["text"]) == _tr(txt):
                k += 1
                if k == n:
                    return w["start"] + O
        raise KeyError(txt)

    def kur(self, mod, SHOTS, yazilar):
        self.mod, self.SHOTS, self.yazilar = mod, SHOTS, yazilar

    def esitle(self, img, t):
        if self.hedef is None or not NORM:
            return img
        rk.HEDEF = self.hedef
        return rk.esitle(img, t)

    def kapanis(self, img, t):
        E0 = self.son
        ec = clamp01((t - E0) / 4.0)
        if ec <= 0:
            return img
        dark = (img.astype(np.float32) * 0.40 + np.array([6, 12, 30], np.float32) * 0.60).astype(np.uint8)
        img = blend(img, cv2.GaussianBlur(dark, (0, 0), 3), ec)
        if NOTXT:
            return img
        kb = win(t, E0 + 0.05, 999, 0.4)
        koyu_kutu(img, 40, 400, 1040, 500 + 58 * len(self.kaynak) + 50, kb)
        label(img, "KAYNAKLAR" if sum(1 for r in self.kaynak if r[1] == WHITE) > 1 else "KAYNAK", 540, 450,
              fade(t, E0 + 0.1, E0 + 0.6), 50, CYAN, F_B)
        for i, (r, c, f) in enumerate(self.kaynak):
            label(img, r, 540, 535 + i * 56, fade(t, E0 + 0.2 + 0.1 * i, E0 + 0.7 + 0.1 * i), 37, c, f, 960)
        tk = self.takip
        k = fade(t, tk - 0.3, tk + 0.1)
        pulse = 1.0 + 0.04 * math.sin(max(0.0, t - tk) * 4.0)
        blit(img, pill("TAKİP ET", F_XB, 120, NAVYTXT, AMBER, padx=70, pady=30, fill=AMBER, fill_a=1.0), 540, 1060,
             op=k, scale=pulse * (1.0 + 0.25 * (1 - k)))
        alt = "DEVAMI KANALDA" + (" · BÖLÜM %d" % self.bolum if self.bolum else "")
        label(img, alt, 540, 1660, fade(t, self.devami, self.devami + 0.5), 56, AMBER, F_B, 900)
        return img

    def frame(self, t, yazi=None):
        yazi = (not NOTXT) if yazi is None else yazi
        img = self.esitle(shots(t, self.SHOTS, xf=0.3), t)
        if not yazi:
            return self.kapanis(img, t)
        img = np.ascontiguousarray(img)
        self.yazilar(img, t)
        img = self.kapanis(img, t)
        tag(img, t)
        self.ay.ciz(img, t)
        return img

    def olc(self):
        if os.environ.get("OLC_ALT", "1") == "1":
            G.ALT = 1
        res, prev = [], None
        for t in [x * 0.5 for x in range(int(self.total / 0.5) + 1)]:
            # HEDEF ham sahneden olculur (kapanis kararmasi sonra ayrica uygulandigi icin iki kez sayilmasin)
            im = self.frame(t, yazi=False) if NORM else shots(t, self.SHOTS, xf=0.3)
            lum = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
            oran, ort = float((lum >= 245).mean()), float(lum.mean())
            sic = abs(ort - prev) / max(prev, 1.0) if prev is not None else 0.0
            prev = ort
            res.append((t, oran, ort, sic))
        print(" ".join("%.1f:%.0f" % (r[0], r[2]) for r in res))
        if not NORM:
            json.dump(rk.hedef_hesapla([r[2] for r in res]), open(self.hedef_fn, "w"))
        a, b = max(res, key=lambda r: r[1]), max(res, key=lambda r: r[3])
        print("EN KOTU: oran %.3f%% (t=%.1f), sicrama %.1f%% (t=%.1f)" % (a[1] * 100, a[0], b[3] * 100, b[0]))

    def calistir(self):
        if len(sys.argv) > 1 and sys.argv[1] == "olc":
            self.olc()
        elif len(sys.argv) > 1 and sys.argv[1] == "bilgi":
            print("TOTAL", self.total, "son", self.son)
            for i, (a, f) in enumerate(self.SHOTS):
                b = self.SHOTS[i + 1][0] if i + 1 < len(self.SHOTS) else self.total
                print("%6.2f-%6.2f (%.1f) %s" % (a, b, b - a, f.__name__))
            for c in self.ay.cumleler:
                print(" ".join(("[%s]" % w["text"]) if w["vurgu"] else w["text"] for w in c))
        else:
            cli(self.mod, self.frame, self.nframes, self.ad)
