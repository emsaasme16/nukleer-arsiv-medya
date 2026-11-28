#!/usr/bin/env python3
"""KALITE=2 araligi render surucusu (2026-11-28 kalite testi). Uretim betiklerine dokunmaz.

Bir modulun frame(t) fonksiyonunu [T0, T1) araliginda, verilen kare hizinda cok surecli dilimlerle kodlar,
concat -c copy ile birlestirir, kaynak videonun ayni araligindaki sesi AAC 192k olarak ekler.

  KALITE=2 KALITE_CIKIS=1440 WORK=/tmp/b2 python3 kalite_test.py bolum02 1.0 41.0 30 \\
      ../../bolum-02/bolum-02-fisyon.mp4 /tmp/cikis.mp4

Ortam: WORKERS (4), VENC (libx264 ayarlari), LP_NUM_THREADS (1). Var olan dilimler atlanir (kaldigi yerden devam).
Kare suresi olcumu: her dilim kare basina ortalama saniyeyi `zaman.txt`'ye yazar.
"""
import os, sys, time, subprocess, importlib
import numpy as np

VENC = os.environ.get("VENC", "-c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -g 60").split()


def _worker(args):
    mod, i0, i1, t0, fps, pth = args
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    m = importlib.import_module(mod)
    import gercekci as G
    first = np.ascontiguousarray(m.frame(t0 + i0 / fps))
    h, w = first.shape[:2]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h),
           "-r", str(fps), "-i", "-", "-an"] + VENC + ["-threads", "1", pth + ".tmp.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p.stdin.write(first.tobytes())
    ts = time.time()
    for i in range(i0 + 1, i1):
        p.stdin.write(np.ascontiguousarray(m.frame(t0 + i / fps)).tobytes())
    dt = (time.time() - ts) / max(1, i1 - i0 - 1)
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg hata")
    os.rename(pth + ".tmp.mp4", pth)
    with open(pth + ".zaman", "w") as f:
        f.write("%.3f %d\n" % (dt, i1 - i0))
    return pth, dt


def main():
    mod, t0, t1, fps, src, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
    work = os.environ.get("KT_WORK", "/tmp/kt_aralik")
    workers = int(os.environ.get("WORKERS", "4"))
    os.environ.setdefault("LP_NUM_THREADS", "1")
    n = int(round((t1 - t0) * fps))
    nch = int(os.environ.get("NCHUNKS", str(workers * 6)))
    cdir = os.path.join(work, "dilimler")
    os.makedirs(cdir, exist_ok=True)
    b = [round(n * k / nch) for k in range(nch + 1)]
    jobs = [(mod, b[k], b[k + 1], t0, fps, os.path.join(cdir, "c%03d.mp4" % k)) for k in range(nch)]
    todo = [j for j in jobs if not os.path.exists(j[5])]
    import multiprocessing as mp
    T = time.time()
    with mp.get_context("spawn").Pool(workers) as pool:
        for pth, dt in pool.imap_unordered(_worker, todo, chunksize=1):
            print("tamam", pth, "%.2f s/kare" % dt, flush=True)
    wall = time.time() - T
    lst = os.path.join(work, "list.txt")
    with open(lst, "w") as f:
        for j in jobs:
            f.write("file '%s'\n" % j[5])
    silent = os.path.join(work, "sessiz.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-ss", "%.3f" % t0, "-t", "%.3f" % (t1 - t0),
                           "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", out])
    print("final", out, "kare", n, "duvar suresi %.0f s (bu oturumda render edilen dilimler)" % wall, flush=True)


if __name__ == "__main__":
    main()
