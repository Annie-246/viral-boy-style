"""Edge profile of caption text: mean colour (and delta vs inpainted bg) by signed distance to the glyph edge,
split by edge side (top / bottom / left / right). Reveals stroke, bevel, inner shading, shadow and glow.

Usage: python -X utf8 edge_profile.py <video> <t> <y0> <y1> <x0> <x1> [thr]
Or import edge_profile(img, mask, bg) for rendered captions."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def edge_profile(img, mask, bg, dmax=8):
    m = mask.astype(np.uint8)
    din = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    dout = cv2.distanceTransform(1 - m, cv2.DIST_L2, 3)
    sd = np.where(m > 0, np.ceil(din - 0.5), -np.ceil(dout - 0.5)).astype(int)  # +1 = first inside px, -1 first outside
    g = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)
    gy, gx = cv2.Sobel(g, cv2.CV_32F, 0, 1), cv2.Sobel(g, cv2.CV_32F, 1, 0)
    side = np.full(m.shape, "", object)
    vert = np.abs(gy) > np.abs(gx) * 1.5
    hor = np.abs(gx) > np.abs(gy) * 1.5
    side[vert & (gy > 0)] = "top"      # text lies below this pixel
    side[vert & (gy < 0)] = "bottom"
    side[hor & (gx > 0)] = "left"
    side[hor & (gx < 0)] = "right"
    out = {}
    for s in ["top", "bottom", "left", "right"]:
        rows = []
        for d in list(range(-dmax, 0)) + list(range(1, dmax + 1)):
            sel = (sd == d) & (side == s)
            if sel.sum() < 8:
                rows.append((d, None, None)); continue
            rows.append((d, img[sel].astype(float).mean(0), (img[sel].astype(float) - bg[sel]).mean(0)))
        out[s] = rows
    return out


def ref_mask(img, thr=200):
    m = (img.max(2) > thr).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    k = np.zeros_like(m)
    for i in range(1, n):
        if st[i, 4] >= 25:
            k[lab == i] = 1
    return k


def show(prof):
    for s, rows in prof.items():
        print(f"-- {s}")
        for d, c, dc in rows:
            if c is None:
                continue
            print(f"  d{d:+3d}  #{int(c[0]):02X}{int(c[1]):02X}{int(c[2]):02X}  luma {c.mean():5.1f}  dBg {dc.mean():+6.1f}")


if __name__ == "__main__":
    from fidelity import grab
    v, t, y0, y1, x0, x1 = sys.argv[1], float(sys.argv[2]), *map(int, sys.argv[3:7])
    thr = int(sys.argv[7]) if len(sys.argv) > 7 else 200
    im = grab(v, t)
    m = np.zeros(im.shape[:2], np.uint8)
    m[y0:y1, x0:x1] = ref_mask(im[y0:y1, x0:x1], thr)
    bg = cv2.inpaint(im, cv2.dilate(m, np.ones((31, 31), np.uint8)), 9, cv2.INPAINT_TELEA).astype(float)
    pad = 14
    sl = (slice(y0 - pad, y1 + pad), slice(x0 - pad, x1 + pad))
    show(edge_profile(im[sl], m[sl], bg[sl]))
