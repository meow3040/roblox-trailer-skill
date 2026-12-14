# Retime slowed segment captures into exactly <frames> frames at 30 fps, 1920x1080 (scale to width, centre-crop height).
# Usage: python assemble.py <trailer.json> <work_dir>      -> <work_dir>/frames/f%04d.png
# trailer.json "capture": {"speed": 0.3, "segments": [[dir, content_start_s, switch_in_s], ...]}
#   dir            folder in work_dir made by grab.py
#   content_start  trailer time passed to T.seg(s, ...) for that recording
#   switch_in      trailer time from which this segment is used (put it on a shot cut when you can)
# A segment may appear twice (e.g. a re-shoot spliced into the middle of another).
import json, subprocess, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grab import magenta_runs

cfg = json.load(open(sys.argv[1])); WORK = sys.argv[2]
SPEED = cfg["capture"]["speed"]; SEGS = cfg["capture"]["segments"]; N = cfg["frames"]
OUT = os.path.join(WORK, "frames"); os.makedirs(OUT, exist_ok=True)
need, gaps = {}, 0
for j, (d, s, sw) in enumerate(SEGS):
    seg = os.path.join(WORK, d)
    n, pts, runs = magenta_runs(seg)
    live = next(r for r in runs if not r[0])          # first non-magenta run = the played part
    k0, k1 = live[1], live[2]
    tk = [(k, s + (pts[k] - pts[k0]) * SPEED) for k in range(k0, k1 + 1)]
    end = SEGS[j + 1][2] if j + 1 < len(SEGS) else 1e9
    for f in range(N):
        t = f / 30
        if sw <= t < end or (j == 0 and t < sw):
            k, tt = min(tk, key=lambda p: abs(p[1] - t))
            if abs(tt - t) > 0.08: gaps += 1; print("GAP", d, "frame", f, "off by", round(tt - t, 3), "s")
            need.setdefault(d, {}).setdefault(k, []).append(f)
for d, ks in need.items():
    seg = os.path.join(WORK, d)
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                             "-of", "csv=p=0", os.path.join(seg, "v.mp4")]).decode().strip().split(","))
    sh = round(h * 1920 / w); crop = (sh - 1080) // 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(seg, "v.mp4"), "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k = 0
    while True:
        b = p.stdout.read(w * h * 3)
        if len(b) < w * h * 3: break
        if k in ks:
            im = Image.frombuffer("RGB", (w, h), b).resize((1920, sh), Image.BICUBIC).crop((0, crop, 1920, crop + 1080))
            for f in ks[k]: im.save(os.path.join(OUT, "f%04d.png" % f), compress_level=1)
        k += 1
    p.wait()
missing = [f for f in range(N) if not os.path.exists(os.path.join(OUT, "f%04d.png" % f))]
print("frames", N - len(missing), "of", N, "| gaps", gaps, "| missing", missing[:10])
