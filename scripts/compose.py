"""Minimal Viral Boy compositor: A-roll + edl.json -> MP4 (frames piped through ffmpeg, audio copied from A-roll).

Usage: python -X utf8 compose.py <aroll.mp4> <edl.json> <out.mp4> [--W 1080 --H 1920 --fps 30 --start 0 --dur 0]

edl.json:
{
  "captions": [{"t0": 0.0, "t1": 1.4, "lines": [{"text": "STOP USING"}, {"text": "CALL TO ACTIONS", "kind": "accent",
                "palette": "red_hook", "size": 0.78}], "center_y": 0.5}],
  "flashes":  [{"t": 4.85, "a0": 0.9, "tau": 0.085}],            # t = first frame of the new shot
  "glitches": [{"t": 34.12}],                                     # t = cut point (ramp 6f before, 2f peak, 2f after)
  "zooms":    [{"t0": 0, "t1": 2.4, "mode": "punch", "amount": 0.08}],
  "overlays": [{"png": "assets/card.png", "t0": 11.0, "t1": 13.5, "x": 0.5, "y": 0.62, "w": 0.8,
                "anim": "slide_up|pop|fade|none", "dim_bg": 0.3}],
  "bw":       [{"t0": 25.7, "t1": 26.8}]
}
Times are seconds in OUTPUT time (output starts at --start in the A-roll). Overlay x,y = centre as fractions; w = width fraction.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vbfx  # noqa: E402


def ease_out(u):
    return vbfx.ease_out_cubic(u)


def overlay_frame(base, ov, t, W, H, cache):
    u = (t - ov["t0"]) / 0.33  # entry animation length 0.33 s (8-10 frames, measured for sheets/pops)
    img = cache.setdefault(ov["png"], Image.open(ov["png"]).convert("RGBA"))
    w = int(ov.get("w", 0.8) * W)
    h = int(img.height * w / img.width)
    anim = ov.get("anim", "fade")
    s, dy, alpha = 1.0, 0.0, 1.0
    if anim == "pop":
        s = 0.5 + 0.6 * ease_out(min(u * 1.6, 1)) - 0.1 * max(0, min((u - 0.6) * 2.5, 1))  # 0.5 -> 1.1 -> 1.0
    elif anim == "slide_up":
        dy = (1 - ease_out(min(u, 1))) * H * 0.6
    elif anim == "fade":
        alpha = min(max(u * 1.6, 0), 1)
    out_u = (ov["t1"] - t) / 0.2  # quick fade out over the last 0.2 s
    alpha *= min(max(out_u, 0), 1)
    if ov.get("dim_bg"):
        base = (base.astype(np.float32) * (1 - ov["dim_bg"] * min(max(u, 0), 1))).astype(np.uint8)
    pic = img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
    if alpha < 1:
        pic.putalpha(Image.fromarray((np.asarray(pic)[..., 3] * alpha).astype(np.uint8)))
    canvas = Image.fromarray(base).convert("RGBA")
    canvas.alpha_composite(pic, (int(ov.get("x", 0.5) * W - pic.width / 2), int(ov.get("y", 0.5) * H - pic.height / 2 + dy)))
    return np.asarray(canvas.convert("RGB"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("aroll"), ap.add_argument("edl"), ap.add_argument("out")
    ap.add_argument("--W", type=int, default=1080), ap.add_argument("--H", type=int, default=1920)
    ap.add_argument("--fps", type=float, default=30), ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float, default=0)
    a = ap.parse_args()
    edl = json.load(open(a.edl, encoding="utf-8"))
    W, H, fps = a.W, a.H, a.fps
    cut = ["-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else [])
    src = subprocess.Popen(["ffmpeg", "-v", "error", *cut, "-i", a.aroll, "-vf",
                            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    dst = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", *cut, "-i", a.aroll, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", a.out], stdin=subprocess.PIPE)
    caps = {}
    cache = {}
    n = 0
    while True:
        raw = src.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        t = n / fps
        f = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        for z in edl.get("zooms", []):
            if z["t0"] <= t < z["t1"]:
                f = vbfx.zoom_frame(f, vbfx.punch_scale(t - z["t0"], z["t1"] - z["t0"], z.get("mode", "push"), z.get("amount", 0.06)))
        for b in edl.get("bw", []):
            if b["t0"] <= t < b["t1"]:
                f = np.repeat(f.mean(2, keepdims=True), 3, 2).astype(np.uint8)
        for ov in edl.get("overlays", []):
            if ov["t0"] <= t < ov["t1"]:
                f = overlay_frame(f, ov, t, W, H, cache)
        for i, c in enumerate(edl.get("captions", [])):
            if c["t0"] <= t < c["t1"]:
                if i not in caps:
                    caps[i] = vbfx.caption_layer(W, H, c["lines"], c.get("center_y", 0.5))
                im = Image.fromarray(f).convert("RGBA")
                im.alpha_composite(caps[i])
                f = np.asarray(im.convert("RGB"))
        for g in edl.get("glitches", []):
            k = {-6: .15, -5: .3, -4: .5, -3: .7, -2: .85, -1: 1, 0: 1, 1: .5, 2: .25}.get(round((t - g["t"]) * fps), 0)
            f = vbfx.glitch(f, k, seed=n)
        for fl in edl.get("flashes", []):
            if 0 <= t - fl["t"] < 0.6:
                f = vbfx.flash_cut(f, t - fl["t"], fl.get("a0", 0.9), fl.get("tau", 0.085))
        dst.stdin.write(np.ascontiguousarray(f).tobytes())
        n += 1
    dst.stdin.close()
    dst.wait()
    print(a.out, n, "frames")


if __name__ == "__main__":
    main()
