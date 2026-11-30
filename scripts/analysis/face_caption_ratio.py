"""Measure caption placement/size RELATIVE TO THE FACE on reference videos.

Usage: python -X utf8 face_caption_ratio.py <ref_dir | one_video.mp4> [step_s]   (a single file = check an edit)
For each sampled frame with exactly one face (YuNet raw box + 5 landmarks) and a 1-3 line chest caption, prints and
summarises (all in units of the RAW face-box height fh, y measured downward):
  gap_mouth  = caption top - mouth y (mean of mouth corners)
  gap_chin   = caption top - raw box bottom (YuNet box bottom ~ chin)
  cap/fh     = main (largest) line cap height / fh
  width/fw   = widest line / face-box width
"""
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from caption_audit import lines_of, text_mask  # noqa: E402

MODEL = os.path.join(HERE, "..", "..", "assets", "models", "face_detection_yunet_2023mar.onnx")


def frames(video, step, W=720, H=1280):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={1 / step},scale={W}:{H}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k = 0
    while True:
        raw = p.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            return
        yield k * step, np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        k += 1


def measure(img, det):
    _, faces = det.detect(cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    if faces is None or len(faces) != 1:
        return None
    x, y, fw, fh = faces[0][:4]
    lm = faces[0][4:14].reshape(5, 2)          # r-eye, l-eye, nose, r-mouth, l-mouth
    mouth = lm[3:5, 1].mean()
    H = img.shape[0]
    band = (int(y + fh * 0.6), int(H * 0.85))  # captions sit under the mouth in this style
    m = text_mask(img, band, (0, img.shape[1]))
    segs = [s for s in lines_of(m) if 22 <= s[1] - s[0] <= H * 0.125]
    if not 1 <= len(segs) <= 3:
        return None
    widths = []
    for a, b in segs:
        xs = np.where(m[a:b].any(0))[0]
        widths.append(xs.max() - xs.min())
    if max(widths) < 120 or segs[-1][1] - segs[0][0] > H * 0.35:
        return None
    caps = [b - a for a, b in segs]
    top = segs[0][0]
    return dict(gap_mouth=(top - mouth) / fh, gap_chin=(top - (y + fh)) / fh, cap=max(caps) / fh,
                width=max(widths) / fw, fh=fh / H, top=top / H, mouth=mouth / H, cy=(segs[0][0] + segs[-1][1]) / 2 / H)


def main():
    ref = sys.argv[1]
    step = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    det = cv2.FaceDetectorYN.create(MODEL, "", (720, 1280), 0.7, 0.3, 5)
    rows = []
    vids = [ref] if os.path.isfile(ref) else [f"{ref}/{v}" for v in ["1.mp4", "2.mp4", "3.mp4", "4.mp4"]]
    for v in vids:
        r = [dict(measure(f, det) or {}, v=v, t=t) for t, f in frames(v, step)]
        r = [x for x in r if "cap" in x]
        rows += r
        if r:
            md = {k: np.median([x[k] for x in r]) for k in ["gap_mouth", "gap_chin", "cap", "width", "fh", "top", "mouth", "cy"]}
            print(os.path.basename(v), len(r), "frames |", " ".join(f"{k} {val:.3f}" for k, val in md.items()))
    print("ALL", len(rows))
    for k in ["gap_mouth", "gap_chin", "cap", "width", "fh", "cy"]:
        a = np.array([x[k] for x in rows])
        print(f"  {k:9s} p10 {np.percentile(a, 10):.3f}  median {np.median(a):.3f}  p90 {np.percentile(a, 90):.3f}")


if __name__ == "__main__":
    main()
