"""Quantitative caption audit: reference frame vs vbfx render on the SAME (inpainted) background.

Usage: python -X utf8 caption_audit.py <ref_dir> <out_dir>
For each case: detect ref text mask, inpaint text away -> bg, render ours with the measured cap heights and position,
then compare per line: width, cap height, x colour profile (8 bins), vertical luma profile, 3x8 interior luma map
(diagonal silver shading), and the metal finish by edge distance: rim (luma 2 px outside minus 5 px outside; negative =
dark rim), rim colour, top bevel (inner top edge minus interior) and bottom bevel. Writes audit_<case>.png and 3x zooms.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vbfx  # noqa: E402
from fidelity import grab  # noqa: E402
from analysis.edge_profile import edge_profile  # noqa: E402
from analysis.fill_map import fill_map  # noqa: E402

# (name, video, t, band y0-y1, x0-x1, line specs for OUR render; size/cap are taken from the ref)
CASES = [
    ("v4_hook", "4.mp4", 0.5, (560, 700), (20, 700), [dict(text="STOP USING", shade="silver"), dict(text="CALL TO ACTIONS", kind="accent", palette="red_hook")]),
    ("v1_yellow", "1.mp4", 2.6, (595, 715), (60, 700), [dict(text="I'D BET MY"), dict(text="LEFT TESTICLE", kind="accent", palette="yellow")]),
    ("v2_purple", "2.mp4", 50.0, (600, 705), (60, 660), [dict(text="EVERYTHING"), dict(text="AROUND", kind="accent", palette="purple")]),
    ("v2_red", "2.mp4", 0.8, (575, 695), (40, 700), [dict(text="INSTEAD OF", kind="accent", palette="red"), dict(text="JUST SITTING THERE")]),
    ("v1_italic", "1.mp4", 7.2, (585, 720), (120, 620), [dict(text="EASIEST", italic=True), dict(text="WAY", kind="accent", palette="yellow_hi", italic=True)]),
]
THR = 215


def text_mask(img, band, xr):
    y0, y1 = band
    x0, x1 = xr
    mx = img.max(2).astype(float)  # brightest channel: robust for saturated red/purple text
    m = np.zeros(mx.shape, np.uint8)
    m[y0:y1, x0:x1] = (mx[y0:y1, x0:x1] > THR).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 25:
            keep[lab == i] = 1
    return keep


def lines_of(mask):
    rows = mask.sum(1)
    on = rows > max(6, rows.max() * 0.08)
    segs, start = [], None
    for y, v in enumerate(on):
        if v and start is None:
            start = y
        if not v and start is not None:
            if y - start > 8:
                segs.append((start, y))
            start = None
    return segs


def line_metrics(img, mask, seg, bg):
    y0, y1 = seg
    sub = mask[y0:y1]
    xs = np.where(sub.any(0))[0]
    x0, x1 = xs.min(), xs.max()
    rgb = img.astype(float)
    # x colour profile: 8 bins, median of text pixels
    prof = []
    for b in range(8):
        a, c = x0 + (x1 - x0) * b // 8, x0 + (x1 - x0) * (b + 1) // 8
        px = rgb[y0:y1, a:c][sub[:, a:c] > 0]
        prof.append(np.median(px, 0) if len(px) else np.zeros(3))
    # vertical luma profile: 5 bands from top to bottom of the line
    vprof = []
    for b in range(5):
        a, c = y0 + (y1 - y0) * b // 5, y0 + (y1 - y0) * (b + 1) // 5
        px = rgb[a:c, x0:x1 + 1][mask[a:c, x0:x1 + 1] > 0]
        vprof.append(px.mean() if len(px) else 0)
    # halo rings (outside the text, inside this line's box +/- 14 px): luma minus bg luma
    lm = np.zeros_like(mask)
    lm[y0:y1, x0:x1 + 1] = mask[y0:y1, x0:x1 + 1]
    d4 = cv2.dilate(lm, np.ones((9, 9), np.uint8))
    d12 = cv2.dilate(lm, np.ones((25, 25), np.uint8))
    other = cv2.dilate(mask - lm, np.ones((15, 15), np.uint8))  # exclude the other caption line
    ring = (d12 > 0) & (d4 == 0) & (other == 0)
    lum, blum = rgb.mean(2), bg.astype(float).mean(2)
    cy = (y0 + y1) / 2
    yy = np.arange(mask.shape[0])[:, None] * np.ones((1, mask.shape[1]))
    above, below = ring & (yy < cy - (y1 - y0) * 0.3), ring & (yy > cy + (y1 - y0) * 0.3)
    sat = rgb.max(2) - rgb.min(2)
    # metal finish by signed edge distance, this line only (crop keeps the other line out of the outer rings)
    py = 7
    a0, a1 = max(0, y0 - py), min(img.shape[0], y1 + py)
    ep = edge_profile(img[a0:a1], lm[a0:a1], bg[a0:a1].astype(float))
    def at(sides, d):
        v = [c for s_ in sides for dd, c, _ in ep[s_] if dd == d and c is not None]
        return np.mean(v, 0) if v else np.full(3, np.nan)
    allside = ["top", "bottom", "left", "right"]
    interior = np.nanmean([at(allside, d) for d in (4, 5, 6)], 0)
    fm = fill_map(img[y0:y1], mask[y0:y1], 8, 3)
    return dict(x0=int(x0), x1=int(x1), y0=y0, y1=y1, w=int(x1 - x0), cap=y1 - y0, prof=np.array(prof), vprof=np.array(vprof),
                glow=float((lum[above] - blum[above]).mean()), shadow=float((lum[below] - blum[below]).mean()),
                ring_sat=float((sat[ring]).mean()),
                rim=float(at(allside, -2).mean() - at(allside, -5).mean()), rim_col=at(allside, -2),
                bev_top=float(np.nanmean([at(["top"], 1).mean(), at(["top"], 2).mean()]) - interior.mean()),
                bev_bot=float(at(["bottom"], 1).mean() - interior.mean()), fmap=fm.mean(2))


def run(ref_dir, out):
    os.makedirs(out, exist_ok=True)
    report = []
    for name, vid, t, band, xr, specs in CASES:
        ref = grab(f"{ref_dir}/{vid}", t)
        m = text_mask(ref, band, xr)
        bg = cv2.inpaint(ref, cv2.dilate(m, np.ones((31, 31), np.uint8)), 9, cv2.INPAINT_TELEA)
        segs = lines_of(m)
        R = [line_metrics(ref, m, s, bg) for s in segs]
        lines = []
        for sp, r in zip(specs, R):
            sp = dict(sp)
            sp["size"] = r["cap"] / (0.058 * 720) / (1.0 if sp.get("italic") is None else 1.0)
            lines.append(sp)
        cy = (R[0]["y0"] + R[-1]["y1"]) / 2 / 1280
        lay = vbfx.caption_layer(720, 1280, lines, center_y=cy, max_w=0.97)
        ours = Image.fromarray(bg).convert("RGBA")
        ours.alpha_composite(lay)
        ours = np.asarray(ours.convert("RGB"))
        mo = text_mask(ours, band, xr)
        O = [line_metrics(ours, mo, s, bg) for s in lines_of(mo)]
        pair = np.vstack([ref[band[0] - 30:band[1] + 30], ours[band[0] - 30:band[1] + 30]])
        Image.fromarray(pair).save(f"{out}/audit_{name}.png")
        xa, xb = R[0]["x0"] - 20, min(R[0]["x0"] + 300, 719)
        za, zb = ref[band[0] - 10:band[1] + 10, xa:xb], ours[band[0] - 10:band[1] + 10, xa:xb]
        z = np.vstack([za, np.zeros((3, za.shape[1], 3), np.uint8), zb])
        Image.fromarray(z).resize((z.shape[1] * 3, z.shape[0] * 3), Image.NEAREST).save(f"{out}/zoom_{name}.png")
        report.append((name, R, O))
    return report


def fmt(c):
    return "#------" if np.isnan(c).any() else "#%02X%02X%02X" % tuple(int(v) for v in c)


if __name__ == "__main__":
    for name, R, O in run(sys.argv[1], sys.argv[2]):
        print(f"=== {name}: ref lines {len(R)} / ours {len(O)}")
        for i, (r, o) in enumerate(zip(R, O)):
            print(f" L{i+1} width ref {r['w']} ours {o['w']} ({o['w']/r['w']*100-100:+.0f}%) | cap ref {r['cap']} ours {o['cap']} | "
                  f"rim ref {r['rim']:+.0f} {fmt(r['rim_col'])} ours {o['rim']:+.0f} {fmt(o['rim_col'])} | "
                  f"bevel top ref {r['bev_top']:+.0f} ours {o['bev_top']:+.0f} | bottom ref {r['bev_bot']:+.0f} ours {o['bev_bot']:+.0f}")
            print("   x-prof ref :", " ".join(fmt(c) for c in r["prof"]))
            print("   x-prof ours:", " ".join(fmt(c) for c in o["prof"]))
            print("   v-luma ref :", " ".join(f"{v:.0f}" for v in r["vprof"]), "| ours:", " ".join(f"{v:.0f}" for v in o["vprof"]))
            for k in range(3):
                print(f"   map row{k} ref:", " ".join(f"{v:3.0f}" for v in r["fmap"][k]), "| ours:", " ".join(f"{v:3.0f}" for v in o["fmap"][k]))
        if len(R) > 1 and len(O) > 1:
            print(f" gap ref {R[1]['y0']-R[0]['y1']} ours {O[1]['y0']-O[0]['y1']} | block centre ref {(R[0]['y0']+R[-1]['y1'])/2:.0f} ours {(O[0]['y0']+O[-1]['y1'])/2:.0f}")
