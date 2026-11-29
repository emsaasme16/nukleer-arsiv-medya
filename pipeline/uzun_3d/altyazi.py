#!/usr/bin/env python3
"""Seslendirme metninden (yonerge etiketleri cikarilmis) Turkce SRT.
Zaman: her sahne cues.json'daki gercek baslangic/sureye yayilir; sahne icinde cumle zamani karakter
oranindan, her [pause] etiketi ~PAUSE_CH karakterlik sure sayilarak hesaplanir.
Satir <= 42 karakter, altyazi basina en cok 2 satir.
Kullanim: python3 altyazi.py senaryo.md cues.json cikti.srt [kelimeler.json]
(Bolum 3+: kelimeler.json = bagimsiz transkriptin sahne basina kelime zamanlari; cumle baslangiclari ondan)"""
import re, sys, json

PAUSE_CH = 12
MAXL = 42


def scenes(md):
    t = open(md, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Seslendirme:\*\*\n\n(.+?)\n\n\*\*(?:3D görsel|Altyazı metni)", t, re.S)]


def subtitle_texts(md):
    """Bolum 3+: 'Altyazi metni' bloklari (normal yazim). Yoksa bos liste."""
    t = open(md, encoding="utf-8").read()
    return [p.strip() for p in re.findall(r"\*\*Altyazı metni:\*\*\n\n(.+?)\n\n\*\*3D görsel", t, re.S)]


def sentences(s):
    return [x.strip() for x in re.split(r"(?<=[.?!])\s+", s.strip()) if x.strip()]


def wrap(words):
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= MAXL:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def chunks(sentence):
    """Cumleyi <= 2 satirlik parcalara bol."""
    lines = wrap(sentence.split())
    out = []
    for i in range(0, len(lines), 2):
        out.append(lines[i:i + 2])
    return out


def ts(x):
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def _nrm(w):
    w = w.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"[^0-9a-zçğıöşü%]", "", w)


def _word_time(words, phrase, est):
    """cumlenin ilk iki kelimesinin transkriptteki baslangici (tahmine en yakin, 6 sn icinde) ya da None."""
    q = [w for w in (_nrm(x) for x in re.sub(r"\[[a-z ]+\]", " ", phrase).split()[:2]) if w]
    best = None
    for j in range(len(words) - len(q) + 1):
        if q and all(_nrm(words[j + m][0]) == q[m] for m in range(len(q))):
            if best is None or abs(words[j][1] - est) < abs(best - est):
                best = words[j][1]
    return best if best is not None and abs(best - est) < 6.0 else None


def main(md, cues, out, kel=None):
    C = json.load(open(cues))
    KEL = json.load(open(kel)) if kel else None
    cues_out = []
    SUB = subtitle_texts(md)
    for k, txt in enumerate(scenes(md)):
        if SUB:
            # zaman seslendirme cumlelerinden (karakter orani + [pause]); metin Altyazi metninden (ayni cumle sayisi)
            vs = re.split(r"(?<=[.?!])\s+", txt.strip())
            w = []
            for v in vs:
                w.append(len(re.sub(r"\[[a-z ]+\]\s*", "", v)) + v.count("[pause]") * PAUSE_CH)
            subs = sentences(SUB[k])
            assert len(subs) == len(vs), ("cumle sayisi farkli", k + 1, len(subs), len(vs))
            total = sum(w)
            t0, D = C["starts"][k], C["durations"][k]
            acc = 0
            bnd = []
            for v, u in zip(vs, w):
                lead = v.count("[pause]") * PAUSE_CH if v.lstrip().startswith("[") else 0
                a = D * (acc + lead) / total
                if KEL is not None:
                    wt = _word_time(KEL[k], v, a)
                    a = wt if wt is not None else a
                acc += u
                bnd.append(a)
            if KEL is not None and KEL[k]:
                end_s = KEL[k][-1][2]
            else:
                end_s = D
            for i, (v, sub) in enumerate(zip(vs, subs)):
                a = t0 + bnd[i]
                b = t0 + (bnd[i + 1] if i + 1 < len(bnd) else end_s)
                parts = chunks(sub)
                L = [sum(len(l) for l in ch) for ch in parts]
                x = a
                for ch, l in zip(parts, L):
                    y = x + (b - a) * l / sum(L)
                    cues_out.append((x, y - 0.05, ch))
                    x = y
            continue
        # birimler: (metin parcasi | None=pause)
        toks = re.split(r"(\[[a-z ]+\])", txt)
        items = []
        for tk in toks:
            if not tk.strip():
                continue
            if tk.startswith("["):
                if tk == "[pause]":
                    items.append((None, PAUSE_CH))
                continue
            for s in re.findall(r"[^.?!:;]+[.?!:;]*", tk):
                s = " ".join(s.split())
                if s:
                    for ch in chunks(s):
                        L = sum(len(l) for l in ch)
                        items.append((ch, L))
        total = sum(u for _, u in items)
        t0, D = C["starts"][k], C["durations"][k]
        acc = 0
        for ch, u in items:
            a = t0 + D * acc / total
            acc += u
            b = t0 + D * acc / total
            if ch is not None:
                cues_out.append((a, b - 0.05, ch))
    with open(out, "w", encoding="utf-8") as f:
        for i, (a, b, ch) in enumerate(cues_out, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, ts(a), ts(b), "\n".join(ch)))
    print(len(cues_out), "altyazi", out)


if __name__ == "__main__":
    main(*sys.argv[1:5])
