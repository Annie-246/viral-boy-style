"""Interior fill colour map (x bins x y bins), edge px (dist<3) excluded. Shows vertical shading / diagonal sheen.
Usage: python -X utf8 fill_map.py <video> <t> <y0> <y1> <x0> <x1> [nx ny]"""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from fidelity import grab
from analysis.edge_profile import ref_mask

def fill_map(img, mask, nx=8, ny=5, inset=3):
    din = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    ys, xs = np.where(mask > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    M = np.zeros((ny, nx, 3))
    for j in range(ny):
        for i in range(nx):
            a, b = y0 + (y1 - y0) * j // ny, y0 + (y1 - y0) * (j + 1) // ny
            c, d = x0 + (x1 - x0) * i // nx, x0 + (x1 - x0) * (i + 1) // nx
            sel = din[a:b, c:d] >= inset
            px = img[a:b, c:d][sel]
            M[j, i] = np.median(px, 0) if len(px) else np.nan
    return M

if __name__ == "__main__":
    v, t, y0, y1, x0, x1 = sys.argv[1], float(sys.argv[2]), *map(int, sys.argv[3:7])
    nx, ny = (int(sys.argv[7]), int(sys.argv[8])) if len(sys.argv) > 8 else (8, 5)
    im = grab(v, t)[y0:y1, x0:x1]
    M = fill_map(im, ref_mask(im), nx, ny)
    for row in M:
        print(" ".join("#%02X%02X%02X" % tuple(int(c) for c in px) if not np.isnan(px).any() else "-------" for px in row),
              "| luma", " ".join(f"{px.mean():3.0f}" if not np.isnan(px).any() else "  -" for px in row))
