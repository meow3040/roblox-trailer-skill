# Contact sheet for checking frames at a glance.
# Usage: python sheet.py <frames_dir> <out.png> <frame numbers comma-separated> [cols=4] [thumb_width=480]
# Finds f%04d.png or c%04d.png for each number.
import sys, os
from PIL import Image, ImageDraw
d, out, nums = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4; w = int(sys.argv[5]) if len(sys.argv) > 5 else 480; h = w * 9 // 16
ims = []
for n in nums:
    p = next((os.path.join(d, f"{pre}{n:04d}.png") for pre in ("f", "c") if os.path.exists(os.path.join(d, f"{pre}{n:04d}.png"))), None)
    if p: im = Image.open(p).convert("RGB").resize((w, h)); ImageDraw.Draw(im).text((6, 4), f"{n} ({n / 30:.1f}s)", fill=(255, 0, 255)); ims.append(im)
S = Image.new("RGB", (cols * w, ((len(ims) + cols - 1) // cols) * h))
for i, im in enumerate(ims): S.paste(im, ((i % cols) * w, (i // cols) * h))
S.save(out); print("sheet", len(ims), "frames ->", out)
