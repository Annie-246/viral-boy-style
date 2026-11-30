"""Fidelity check of vbfx against the reference videos (real frames, no mocks).

Usage: python -X utf8 fidelity.py <ref_dir_with_1-4.mp4> <out_dir>
Writes caption_compare.png, flash_compare.png and prints numeric comparisons. Exit code 1 if a check fails.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vbfx  # noqa: E402

# Reference numbers (measured 2026-11-14, see references/measurements.md)
REF_FLASH_V3_10_03 = [226, 151, 118, 97, 79, 68, 56, 50, 42, 40]   # mean luma per frame @30fps, base 37
REF_STOP_USING_W = 500                                             # px @720, cap 47


def grab(video, t, W=720, H=1280):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()


def check_caption(ref_dir, out):
    ref = grab(f"{ref_dir}/4.mp4", 0.5)
    clean = grab(f"{ref_dir}/4.mp4", 33.0)  # same set, no caption on screen (timeline strip faded to ~20%)
    lay = vbfx.caption_layer(720, 1280, [
        {"text": "STOP USING", "kind": "white", "size": 1.2, "tracking": 0.02, "shade": "silver"},  # V4 hook is set wider
        {"text": "CALL TO ACTIONS", "kind": "accent", "palette": "red_hook", "size": 0.78},
    ], center_y=0.496)
    ours = Image.fromarray(clean).convert("RGBA")
    ours.alpha_composite(lay)
    a = np.asarray(lay)[..., 3]
    line1 = a[560:640] > 128
    xs = np.where(line1.any(0))[0]
    w = xs.max() - xs.min()
    ok = abs(w - REF_STOP_USING_W) / REF_STOP_USING_W < 0.06
    print(f"caption: 'STOP USING' width {w}px vs ref {REF_STOP_USING_W}px -> {'OK' if ok else 'FAIL'}")
    crop = (40, 520, 680, 720)
    sheet = Image.new("RGB", (640, 400))
    sheet.paste(Image.fromarray(ref).crop(crop), (0, 0))
    sheet.paste(ours.convert("RGB").crop(crop), (0, 200))
    sheet.save(f"{out}/caption_compare.png")
    return ok


def check_flash(ref_dir, out):
    base = grab(f"{ref_dir}/3.mp4", 10.40)  # settled frame of the shot that starts with the flash at 10.03
    ours = [vbfx.flash_cut(base, k / 30) for k in range(10)]
    lum = [float(f.mean()) for f in ours]
    err = np.abs(np.array(lum) - np.array(REF_FLASH_V3_10_03)).mean()
    print("flash luma ours:", " ".join(f"{x:.0f}" for x in lum))
    print("flash luma ref :", " ".join(str(x) for x in REF_FLASH_V3_10_03), f"| mean abs err {err:.1f} -> {'OK' if err < 12 else 'FAIL'}")
    prof = ours[1][60:520, 20:220].mean(axis=(1, 2))
    prof = prof - np.convolve(prof, np.ones(9) / 9, "same")
    p = prof[10:-10]
    f = np.abs(np.fft.rfft(p))
    fr = np.fft.rfftfreq(len(p))
    k = np.argmax(f[5:]) + 5
    per = 1 / fr[k]
    okp = 4.0 <= per <= 5.0
    print(f"scanline period {per:.2f}px (ref 4.0-4.7) -> {'OK' if okp else 'FAIL'}")
    refs = [grab(f"{ref_dir}/3.mp4", 10.037 + k / 30) for k in range(5)]
    row = Image.new("RGB", (5 * 180, 2 * 320))
    for i in range(5):
        row.paste(Image.fromarray(refs[i]).resize((180, 320)), (i * 180, 0))
        row.paste(Image.fromarray(ours[i]).resize((180, 320)), (i * 180, 320))
    row.save(f"{out}/flash_compare.png")
    return err < 12 and okp


if __name__ == "__main__":
    ref_dir, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    ok = check_caption(ref_dir, out) & check_flash(ref_dir, out)
    sys.exit(0 if ok else 1)


def sheet_v1(ref_dir, out):
    """Visual-only comparison for yellow sheen caption, italic caption and list badge (V1). Top = ref, bottom = ours."""
    clean = grab(f"{ref_dir}/1.mp4", 56.6)  # caption-free talking head (between ring and comment card)
    cases = [
        (2.6, [{"text": "I'D BET MY", "size": 0.95}, {"text": "LEFT TESTICLE", "kind": "accent", "palette": "yellow", "size": 0.95}], None),
        (7.2, [{"text": "EASIEST", "italic": True, "size": 0.95}, {"text": "WAY", "kind": "accent", "palette": "yellow", "italic": True, "size": 1.6}], None),
        (46.0, None, (1, "+Comments")),
    ]
    sheet = Image.new("RGB", (3 * 360, 2 * 260))
    for i, (t, lines, badge) in enumerate(cases):
        ref = grab(f"{ref_dir}/1.mp4", t)
        ours = Image.fromarray(clean).convert("RGBA")
        if lines:
            ours.alpha_composite(vbfx.caption_layer(720, 1280, lines, center_y=0.513))
        else:
            b = vbfx.list_badge(720, *badge)
            ours.alpha_composite(b, (360 - b.width // 2, 640 - b.height // 2))
        sheet.paste(Image.fromarray(ref).crop((0, 520, 720, 780)).resize((360, 130)), (i * 360, 0))
        sheet.paste(ours.convert("RGB").crop((0, 520, 720, 780)).resize((360, 130)), (i * 360, 130))
    sheet = sheet.crop((0, 0, 1080, 260)).resize((1080 * 2 // 2, 260))
    sheet.save(f"{out}/v1_compare.png")
