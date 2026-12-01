#!/usr/bin/env python3
"""Bir videonun yalniz [i0, i1) kare araligini yeniden cizer ve eski sessiz videoya yerlestirir (2026-11-30).
Kullanim: KALITE=2 FPS=60 VENC=... WORK=/tmp/v1 python3 kismi_render.py MODUL I0 I1 PARCA ESKI_SESSIZ.mp4 CIKTI.mp4
Parcalar $WORK/kismi/ altina yazilir (bitmisler atlanir); sonra eski videonun [0,I0) ve [I1,son) kareleri ile tek
geciste yeniden kodlanir (ayni VENC) ve $WORK/mix.wav ile AAC 192k + faststart eklenir."""
import os, sys, subprocess
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dikey_kit as dk

if __name__ == "__main__":
    mod, i0, i1, n, eski, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
    work = os.environ["WORK"]
    d = os.path.join(work, "kismi"); os.makedirs(d, exist_ok=True)
    b = [i0 + round((i1 - i0) * k / n) for k in range(n + 1)]
    jobs = [(mod, b[k], b[k + 1], os.path.join(d, "p%03d.mp4" % k)) for k in range(n)]
    todo = [j for j in jobs if not os.path.exists(j[3])]
    os.environ.setdefault("LP_NUM_THREADS", "1")
    with mp.get_context("spawn").Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for p in pool.imap_unordered(dk._worker, todo, chunksize=1):
            print("tamam", p, flush=True)
    lst = os.path.join(d, "list.txt")
    open(lst, "w").write("".join("file '%s'\n" % j[3] for j in jobs))
    orta = os.path.join(d, "orta.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", orta])
    fps = dk.FPS
    fc = ("[0:v]trim=start_frame=0:end_frame=%d,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];"
          "[0:v]trim=start_frame=%d,setpts=PTS-STARTPTS[c];[a][b][c]concat=n=3:v=1:a=0,fps=%d[v]" % (i0, i1, fps))
    sessiz = os.path.join(work, "sessiz2.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", eski, "-i", orta, "-filter_complex", fc,
                           "-map", "[v]"] + dk.VENC + [sessiz])
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", sessiz, "-i", os.path.join(work, "mix.wav"),
                           "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                           "-movflags", "+faststart", out])
    print("final", out, "LUFS/tepe", dk._lufs(out))
