"""Face guard: place captions/overlays BY THE SPEAKER'S FACE, the way the references do, and never on it.

Reference standard (analysis/face_caption_ratio.py, 299 frames of V1-V4, units = raw YuNet face-box height fh):
  caption top    = mouth + 0.48 fh   (per video 0.46-0.50)  == chin + 0.20 fh
  SIZE is frame-based, not face-based (main cap 0.058 W = vbfx size 1.0): face-scaled text was 2x too big in close-ups.
1) track:  python -X utf8 face_guard.py track <aroll.mp4> <faces.json> [--step 0.1]
   YuNet face every `step` s (largest face): raw box, mouth y (landmarks) and a hair/chin-padded box; gaps <=0.5 s filled.
   All values are fractions of the frame, so they hold for any output size with the same aspect.
2) fix:    python -X utf8 face_guard.py fix <edl.json> <faces.json> <edl_out.json> [--W 1080 --H 1920]
   Graphics on screen together form a group and move as ONE unit (designed stacking kept). Per group, using the face
   over its time span after the edl zoom (compose.zoom_frame scales around cx=0.5, cy=0.42):
   - the group top is set to mouth + GAP_MOUTH x fh (never above the lowest chin in the span (punch zooms, nods)),
   - if it overflows SAFE it shrinks (>= MIN_SCALE), else goes above the head, else it is reported.
   Full-frame decorations (w >= 0.95) are skipped. Exit 1 if anything still touches the face or is unresolved.
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vbfx  # noqa: E402

MODEL = os.path.join(HERE, "..", "assets", "models", "face_detection_yunet_2023mar.onnx")
PAD = dict(top=0.35, bottom=0.05, side=0.12)   # padded box (x fh/fw) used only for the collision check
GAP_MOUTH, CHIN_CLEAR = 0.48, 0.05  # clear = PAD bottom
SAFE = (0.10, 0.84)                            # usable vertical band (platform UI covers the rest)
MIN_SCALE = 0.55


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    return int(out[0]), int(out[1])


def track(video, step=0.1, work_w=480):
    W, H = probe(video)
    w, h = work_w, int(round(H * work_w / W / 2) * 2)
    det = cv2.FaceDetectorYN.create(MODEL, "", (w, h), 0.6, 0.3, 5)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={1 / step},scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    out, k = [], 0
    while True:
        raw = p.stdout.read(w * h * 3)
        if len(raw) < w * h * 3:
            break
        f = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        _, faces = det.detect(f)
        rec = {"t": round(k * step, 3), "raw": None, "mouth": None, "box": None}
        if faces is not None and len(faces):
            r = max(faces, key=lambda q: q[2] * q[3])
            x, y, bw, bh = (float(v) for v in r[:4])
            r4 = lambda v: round(float(v), 4)  # noqa: E731
            rec["raw"] = [r4(x / w), r4(y / h), r4((x + bw) / w), r4((y + bh) / h)]
            rec["mouth"] = r4((r[10 + 1] + r[12 + 1]) / 2 / h)  # landmarks: 4,5 eyes 6,7 nose 8..11 mouth corners
            rec["box"] = [r4(max(0, x - PAD["side"] * bw) / w), r4(max(0, y - PAD["top"] * bh) / h),
                          r4(min(w, x + bw * (1 + PAD["side"])) / w), r4(min(h, y + bh * (1 + PAD["bottom"])) / h)]
        out.append(rec)
        k += 1
    have = [i for i, r in enumerate(out) if r["raw"]]
    for i, r in enumerate(out):  # fill short gaps (blinks, motion blur) by the nearest detection
        if not r["raw"] and have:
            j = min(have, key=lambda a: abs(a - i))
            if abs(j - i) * step <= 0.5:
                r.update({k_: out[j][k_] for k_ in ("raw", "mouth", "box")})
    return out


def zoom_at(edl, t):
    for z in edl.get("zooms", []):
        if z["t0"] <= t < z["t1"]:
            return vbfx.punch_scale(t - z["t0"], z["t1"] - z["t0"], z.get("mode", "push"), z.get("amount", 0.06))
    return 1.0


def face_stats(faces, edl, t0, t1, cx=0.5, cy=0.42):
    """Face over [t0, t1) in OUTPUT-frame fractions (zoom applied): median fh / mouth, lowest chin, padded union."""
    fh, mouth, chin, u = [], [], [], None
    for r in faces:
        if not (t0 <= r["t"] < t1) or not r.get("raw"):
            continue
        s = zoom_at(edl, r["t"])
        zy = lambda v: cy + (v - cy) * s  # noqa: E731
        fh.append((r["raw"][3] - r["raw"][1]) * s)
        mouth.append(zy(r["mouth"]))
        chin.append(zy(r["raw"][3]))
        x0, y0, x1, y1 = r["box"]
        b = [cx + (x0 - cx) * s, zy(y0), cx + (x1 - cx) * s, zy(y1)]
        u = b if u is None else [min(u[0], b[0]), min(u[1], b[1]), max(u[2], b[2]), max(u[3], b[3])]
    if not fh:
        return None
    return dict(fh=float(np.median(fh)), mouth=float(np.median(mouth)), chin=float(np.max(chin)), box=u)


def caption_box(c, W, H, cap_top=False):
    """Alpha bbox of the caption block. cap_top=True: top = first row of the letter bodies (Vietnamese marks above the
    caps are sparse rows and are skipped), which is what the reference standard measures."""
    a = np.asarray(vbfx.caption_layer(W, H, c["lines"], c.get("center_y", 0.5)))[..., 3]
    ys, xs = np.where(a > 20)
    top = ys.min()
    if cap_top:
        rows = (a > 128).sum(1)
        top = int(np.argmax(rows > rows.max() * 0.25))
    return [xs.min() / W, top / H, (xs.max() + 1) / W, (ys.max() + 1) / H]


def overlay_box(ov, W, H):
    im = Image.open(ov["png"])
    w = ov.get("w", 0.8)
    h = im.height * w * W / im.width / H
    s = 1.1 if ov.get("anim") == "pop" else 1.0   # pop overshoots to 1.1
    return [ov.get("x", 0.5) - w * s / 2, ov.get("y", 0.5) - h * s / 2, ov.get("x", 0.5) + w * s / 2, ov.get("y", 0.5) + h * s / 2]


def hits(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def groups_of(items):
    """Items overlapping in time form one group (they are on screen together, so they move together)."""
    parent = list(range(len(items)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i, a in enumerate(items):
        for j in range(i):
            b = items[j]
            if a["it"]["t0"] < b["it"]["t1"] and b["it"]["t0"] < a["it"]["t1"]:
                parent[root(i)] = root(j)
    g = {}
    for i in range(len(items)):
        g.setdefault(root(i), []).append(items[i])
    return list(g.values())


def _label(m):
    return " / ".join(l["text"] for l in m["it"]["lines"]) if m["kind"] == "caption" else os.path.basename(m["it"]["png"])


def _box(m, W, H, cap_top=False):
    return caption_box(m["it"], W, H, cap_top) if m["kind"] == "caption" else overlay_box(m["it"], W, H)


def fix(edl, faces, W, H):
    """Place every group by the face (reference standard). Returns (edl, log, problem_count)."""
    items = [dict(kind="caption", it=c, key="center_y") for c in edl.get("captions", [])]
    items += [dict(kind="overlay", it=o, key="y") for o in edl.get("overlays", []) if o.get("w", 0.8) < 0.95]
    log, bad = [], 0
    for g in groups_of(items):
        t0, t1 = min(m["it"]["t0"] for m in g), max(m["it"]["t1"] for m in g)
        fs = face_stats(faces, edl, t0, t1)
        if not fs:
            continue
        # size is NOT taken from the face: refs are medium shots (fh ~0.165 H); in a close-up a face-scaled caption is
        # ~2x too big for the frame (user check 2026-11-15). Size stays frame-based (size 1.0 = cap 0.058 W).
        boxes = [_box(m, W, H, cap_top=True) for m in g]
        top, bot = min(b[1] for b in boxes), max(b[3] for b in boxes)
        gh = bot - top
        want = max(fs["mouth"] + GAP_MOUTH * fs["fh"], fs["chin"] + CHIN_CLEAR * fs["fh"])
        k, new_top = 1.0, None
        if want + gh <= SAFE[1]:
            new_top = want
        elif (SAFE[1] - want) / gh >= MIN_SCALE:
            k, new_top = (SAFE[1] - want) / gh, want
        elif fs["box"][1] - gh >= SAFE[0]:
            new_top = fs["box"][1] - gh - 0.01
        names = ", ".join(_label(m) for m in g)
        if new_top is None:
            bad += 1
            log.append(f"UNRESOLVED {t0:.2f}-{t1:.2f} group h {gh:.2f} vs room {SAFE[1] - want:.2f}: {names} -> fewer rows/smaller")
            continue
        for m, b in zip(g, boxes):
            it = m["it"]
            c_old = (b[1] + b[3]) / 2
            c_new = new_top + (c_old - top) * k
            it[m["key"]] = round(it.get(m["key"], 0.5) + (c_new - c_old), 4)
            if k < 1:
                if m["kind"] == "caption":
                    for ln in it["lines"]:
                        ln["size"] = round(ln["size"] * k, 3)
                else:
                    it["w"] = round(it.get("w", 0.8) * k, 4)
        if any(hits(_box(m, W, H, cap_top=True), fs["box"]) for m in g):  # marks may enter the chin pad
            bad += 1
            log.append(f"ON FACE {t0:.2f}-{t1:.2f}: {names}")
        log.append(f"{t0:6.2f}-{t1:6.2f} fh {fs['fh']:.3f} top {new_top:.3f} (mouth {fs['mouth']:.3f})"
                   f"{f' shrunk x{k:.2f}' if k < 1 else ''}: {names}")
    return edl, log, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["track", "fix"])
    ap.add_argument("a"), ap.add_argument("b"), ap.add_argument("c", nargs="?")
    ap.add_argument("--step", type=float, default=0.1)
    ap.add_argument("--W", type=int, default=1080), ap.add_argument("--H", type=int, default=1920)
    a = ap.parse_args()
    if a.cmd == "track":
        res = track(a.a, a.step)
        json.dump(res, open(a.b, "w"), indent=0)
        print(f"{a.b}: {sum(1 for r in res if r['raw'])}/{len(res)} samples with a face")
        return
    edl = json.load(open(a.a, encoding="utf-8"))
    edl, log, bad = fix(edl, json.load(open(a.b)), a.W, a.H)
    json.dump(edl, open(a.c, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(log) or "no faces")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
