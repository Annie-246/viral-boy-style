"""Tests for vbfx on real reference frames (no mocks). Run: python -X utf8 -m pytest tests -q
Set VB_REF_DIR to the folder with 1.mp4..4.mp4 (default: the 26.11.14 reference folder)."""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import vbfx  # noqa: E402
import fidelity  # noqa: E402
import face_guard  # noqa: E402

REF = os.environ.get("VB_REF_DIR", "reference-videos")
need_ref = pytest.mark.skipif(not os.path.exists(f"{REF}/3.mp4"), reason="reference videos not found")


def test_vietnamese_caption_renders_all_glyphs():
    lay = vbfx.caption_layer(1080, 1920, [{"text": "Đừng bỏ qua"}, {"text": "kịch bản ưu tiên", "kind": "accent", "palette": "purple"}])
    a = np.asarray(lay)[..., 3]
    ys = np.where(a.max(1) > 0)[0]
    assert 0.40 * 1920 < ys.mean() < 0.60 * 1920          # chest band
    assert a.max() == 255


def test_accent_line_has_pale_sheen_band():
    img = vbfx.text_line("LEFT TESTICLE", 60, "accent", "yellow")
    rgb = np.asarray(img)[..., :3].astype(int)
    al = np.asarray(img)[..., 3] > 200
    sat = rgb.max(2) - rgb.min(2)
    cols = [sat[:, x][al[:, x]].mean() for x in range(img.width) if al[:, x].sum() > 3]
    xmin = int(np.argmin(np.convolve(cols, np.ones(9) / 9, "same")[5:-5])) + 5
    assert 0.35 < xmin / len(cols) < 0.62                   # measured palest bins 0.44-0.56 (caption_audit)


def test_flash_decays_to_nothing():
    f = np.full((64, 36, 3), 40, np.uint8)
    assert vbfx.flash_cut(f, 0).mean() > 180
    assert abs(vbfx.flash_cut(f, 0.5).mean() - 40) < 2


def test_counter_format():
    assert vbfx.counter_text(578) == "578" and vbfx.counter_text(1151) == "1,151" and vbfx.counter_text(26400) == "26k"


@need_ref
def test_flash_matches_reference_curve():
    base = fidelity.grab(f"{REF}/3.mp4", 10.40)
    lum = np.array([vbfx.flash_cut(base, k / 30).mean() for k in range(10)])
    assert np.abs(lum - np.array(fidelity.REF_FLASH_V3_10_03)).mean() < 8


@need_ref
def test_caption_width_matches_reference(tmp_path):
    assert fidelity.check_caption(REF, str(tmp_path))


def test_glitch_and_zoom_keep_shape():
    f = (np.random.default_rng(1).random((320, 180, 3)) * 255).astype(np.uint8)
    assert vbfx.glitch(f, 1.0).shape == f.shape and vbfx.zoom_frame(f, 1.2).shape == f.shape
    assert vbfx.punch_scale(0.6, 3, "punch") > 1.2 and abs(vbfx.punch_scale(3, 3, "punch") - 1) < 0.01


def test_caption_has_dark_rim_not_bright_halo():
    """Refs: luma 1-2 px outside the glyph is DARKER than the background (no glow)."""
    W, H = 720, 1280
    bg = np.full((H, W, 3), 60, np.uint8)
    lay = vbfx.caption_layer(W, H, [{"text": "STOP USING"}])  # accent rims are coloured (ref purple rim is not darker in luma)
    from PIL import Image
    im = Image.fromarray(bg).convert("RGBA")
    im.alpha_composite(lay)
    out = np.asarray(im.convert("RGB")).astype(float)
    a = out.max(2) > 180                       # the glyphs themselves (the rim is dark, so it is outside this mask)
    import cv2
    ring = (cv2.dilate(a.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~a  # first px outside (AA + rim)
    far = (cv2.dilate(a.astype(np.uint8), np.ones((21, 21), np.uint8)) > 0) & ~(cv2.dilate(a.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0)
    assert out[ring].mean() < 60 - 3           # dark rim (on real bg the audit gives -10 luma vs ref -9)
    assert abs(out[far].mean() - 60) < 1.5     # nothing (no glow) further out


@need_ref
def test_face_guard_detects_face_above_reference_captions():
    """On the refs the face sits above the chest captions; the tracker must find it there."""
    import subprocess
    clip = os.path.join(HERE, "_face_clip.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2", "-t", "3", "-i", f"{REF}/1.mp4", "-an", clip], check=True)
    try:
        faces = face_guard.track(clip, step=0.5)
    finally:
        os.remove(clip)
    boxes = [r["box"] for r in faces if r["box"]]
    assert len(boxes) >= len(faces) - 1
    assert max(b[3] for b in boxes) < 0.50     # chin above the caption band (block centre 0.49-0.51 H)


def test_face_guard_places_caption_by_face_standard():
    """Ref standard: caption top = mouth + 0.48 fh; size untouched (frame-based)."""
    edl = {"captions": [{"t0": 0, "t1": 2, "lines": [{"text": "HELLO"}, {"text": "WORLD", "kind": "accent"}], "center_y": 0.30}],
           "overlays": []}
    raw = [0.30, 0.20, 0.70, 0.40]  # fh = 0.20 H, mouth at 0.35
    faces = [{"t": t / 10, "raw": raw, "mouth": 0.35, "box": [0.25, 0.13, 0.75, 0.41]} for t in range(20)]
    edl, log, bad = face_guard.fix(edl, faces, 1080, 1920)
    box = face_guard.caption_box(edl["captions"][0], 1080, 1920)
    assert bad == 0
    top = face_guard.caption_box(edl["captions"][0], 1080, 1920, cap_top=True)[1]
    assert abs(top - (0.35 + 0.48 * 0.20)) < 0.01
    assert edl["captions"][0]["lines"][0].get("size", 1.0) == 1.0   # size stays frame-based
