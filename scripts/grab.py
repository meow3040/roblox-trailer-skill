# Copy one Studio video_capture into a segment folder and report where the magenta sync frames are.
# Usage: python grab.py <capture_dir (holds *.mp4 + pts.json)> <work_dir>/<segment_name>
# Prints: total frames and runs [(is_magenta, first, last, pts_first, pts_last)].
# A good segment looks like: magenta run, one long non-magenta run, (magenta run). No magenta at the start = sync lost: re-record.
import sys, os, json, glob, shutil, subprocess

def magenta_runs(seg):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(seg, "v.mp4"), "-fps_mode", "passthrough",
                    "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "rgb24", os.path.join(seg, "small.rgb")], check=True)
    d = open(os.path.join(seg, "small.rgb"), "rb").read(); n = len(d) // 6912
    pts = [x["pts"] / 90000 for x in json.load(open(os.path.join(seg, "pts.json")))]
    runs = []
    for i in range(n):
        o = i * 6912 + 18 * 192 + 96; c = d[o:o + 3]  # centre pixel
        m = c[0] > 200 and c[1] < 80 and c[2] > 200
        if runs and runs[-1][0] == m: runs[-1][2] = i
        else: runs.append([m, i, i])
    return n, pts, runs

if __name__ == "__main__":
    src, seg = sys.argv[1], sys.argv[2]
    os.makedirs(seg, exist_ok=True)
    shutil.copy(glob.glob(os.path.join(src, "*.mp4"))[0], os.path.join(seg, "v.mp4"))
    shutil.copy(os.path.join(src, "pts.json"), os.path.join(seg, "pts.json"))
    n, pts, runs = magenta_runs(seg)
    print(n, [(r[0], r[1], r[2], round(pts[min(r[1], len(pts) - 1)], 2), round(pts[min(r[2], len(pts) - 1)], 2)) for r in runs])
    if not runs or not runs[0][0]: print("WARNING: no magenta at the start - arm() before starting the capture and re-record")
