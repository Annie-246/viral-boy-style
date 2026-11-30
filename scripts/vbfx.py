"""Viral Boy Style FX library (Pillow + numpy). All sizes are fractions of frame width W.

Measured values come from references/measurements.md (720x1280 refs, scaled by W/720).
Main entry points:
  caption_layer(W, H, lines, ...)      -> RGBA chest-band caption (Saira 900 wdth125, tinted white + 8-stop accent, metal rim/bevel)
  flash_cut(frame_rgb, t, ...)         -> CRT white flash + scanlines applied to the FIRST frames of a new shot
  glitch(frame_rgb, k, seed)           -> datamosh/RGB-split glitch, k in 0..1
  list_badge(W, num, label, ...)       -> chrome italic numeral + slanted yellow bar ("1 +Comments")
  counter_text(value)                  -> "26k" / "304k" / "1,151" formatting used by counters
  punch_scale(t, ...)                  -> camera scale keyframes for talking-head segments
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "assets", "fonts")

# Accent gradients = 8 horizontal stops (left->right, at bin centres), MEDIAN text colour measured on the refs
# with caption_audit.py (2026-11-15). Pale band sits at ~0.4-0.55 of the line width.
PALETTES = {
    "yellow":    ["#FAC036", "#F9DB61", "#FBF781", "#FBFABA", "#F9FAC1", "#FCF68C", "#F8D160", "#F5AA33"],  # V1 LEFT TESTICLE
    "yellow_hi": ["#FCC43E", "#FCED74", "#FCFA8B", "#FAFBBF", "#FBFBB4", "#FCFAA9", "#FCFC9D", "#FCF8B2"],  # V1 italic WAY
    "purple":    ["#E37FFA", "#F9A7FA", "#F8CBF8", "#F8DAF8", "#F8BFFB", "#FBABF9", "#F797F9", "#F38FFC"],  # V2 AROUND
    "red":       ["#F6191D", "#F54144", "#F47F7E", "#F2ADAC", "#F48082", "#F55C5F", "#F55457", "#F6696D"],  # V2 INSTEAD OF
    "red_hook":  ["#FB0105", "#FB2024", "#F97977", "#FAAFAA", "#FA7F7D", "#FB6364", "#F97878", "#FAABA8"],  # V4 CALL TO ACTIONS
    "green":     ["#4BDD51", "#79EE71", "#A8FA97", "#E3FBC6", "#DCFAC1", "#A4FA94", "#70ED6C", "#50DB55"],  # V1 OPTIMIZE
    "brush_red": ["#F72B2F", "#F8676B", "#F4B5B6", "#FFEDEB", "#FCD8DD", "#F59A9E", "#F65C62", "#F43538"],  # V1 DOUBLE F*
}
# White lines: near-white tinted ~7 % toward the block's accent gradient (cream next to yellow, lavender next to purple).
# shade="silver": diagonal metal shading, top-left 250 -> bottom-right ~206 luma (V4 hook STOP USING).
WHITE, SILVER_DARK, WHITE_TINT = (255, 253, 251), (212, 204, 202), 0.05
# NO bright halo (re-measured 2026-11-15 by edge distance: luma just outside the glyph DROPS, it never rises).
# Metal look = thin dark rim in a dark shade of the fill + top-edge bevel highlight + bottom-edge shade.
RIM = (0.03, 0.75, 0.35)     # (width x cap, alpha, k): colour = fill_mean^2/255*k (saturated dark shade), white -> RIM_WHITE
RIM_WHITE = (18, 12, 10)     # ref 1 px outside: red #520F0B, yellow #4E3D13/#584613, purple #321534/#452445, white #170E0C
BEVEL = (0.045, 0.22, 0.03)  # (width x cap, top highlight mix->white, bottom shade): ref top inner edge +8..+20 luma, bottom -5..-14
GLOW = {"white": (0, 0.20, 0.0), "accent": (0, 0.20, 0.0)}  # opt-in only; refs show none
SHADOW = (0, 0.30, 0.06)
LINE_GAP = 0.24                                        # gap = LINE_GAP x smaller cap of the two lines (ref 0.15-0.33)
TRACKING = -0.04                                       # x cap, fallback; per-font values in FONT_FIT
FONT_FIT = {"saira": dict(width=125, tracking=-0.02), "archivo": dict(width=100, tracking=-0.04)}
DEFAULT_FONT = "saira"  # per-glyph match 2026-11-15: square O, flat-terminal S/C/G like the ref; Archivo is rounder


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def font(name="archivo", size=48, weight=900, width=100):
    files = {"saira": "Saira[wdth,wght].ttf", "archivo": "Archivo[wdth,wght].ttf", "unbounded": "Unbounded[wght].ttf", "montserrat": "Montserrat[wght].ttf", "inter": "Inter[opsz,wght].ttf",
             "blackops": "BlackOpsOne-Regular.ttf", "hand": "PatrickHand-Regular.ttf", "brush": "SedgwickAveDisplay-Regular.ttf"}
    f = ImageFont.truetype(os.path.join(FONTS, files[name]), max(4, int(size)))
    try:
        vals = []
        for a in f.get_variation_axes():
            n = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            vals.append(weight if n == "Weight" else (width if n == "Width" else a["default"]))
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f


def cap_height(f):
    b = f.getbbox("H")
    return b[3] - b[1]


def font_for_cap(name, cap_px, weight=900, width=None):
    width = width or FONT_FIT.get(name, {}).get("width", 100)
    f = font(name, 100, weight, width)
    return font(name, 100 * cap_px / cap_height(f), weight, width)


def _shear(img, k):
    """Italicise an RGBA image by horizontal shear (k=0.2 ~ 11 deg), keeping baseline."""
    if not k:
        return img
    w, h = img.size
    extra = int(abs(k) * h)
    return img.transform((w + extra, h), Image.AFFINE, (1, k, -extra if k > 0 else 0, 0, 1, 0), Image.BICUBIC)


def _grad(palette, w):
    stops = np.array([_hex(c) for c in PALETTES[palette]], float)
    pos = (np.arange(len(stops)) + 0.5) / len(stops)
    xs = np.linspace(0, 1, w)
    return np.stack([np.interp(xs, pos, stops[:, k]) for k in range(3)], 1)


def _fill(mask, kind, palette, shade="flat", tint=None):
    """kind 'accent': 8-stop horizontal gradient (constant vertically, as measured).
    kind 'white': WHITE tinted toward the `tint` palette; shade 'silver' adds the diagonal metal falloff."""
    w, h = mask.size
    if kind == "white":
        col = np.broadcast_to(np.array(WHITE, float), (h, w, 3)).copy()
        if tint:
            col = col * (1 - WHITE_TINT) + _grad(tint, w)[None] * WHITE_TINT
        if shade == "silver":
            u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
            k = np.clip((u + v - 1.0) / 0.8, 0, 1)[..., None]  # fitted on V4 3x8 interior luma map
            col = col * (1 - k) + np.array(SILVER_DARK) * k
    else:
        col = np.broadcast_to(_grad(palette, w)[None], (h, w, 3))
    return Image.fromarray(np.dstack([np.clip(col, 0, 255).astype(np.uint8), np.asarray(mask)]), "RGBA")


def text_line(text, cap_px, kind="white", palette="yellow", italic=False, fname=DEFAULT_FONT, weight=900, tracking=None,
              word_space=0.42, shade="flat", tint=None):
    """Render one caption line (no effects) -> tight RGBA image, plus cap height."""
    f = font_for_cap(fname, cap_px, weight)
    if tracking is None:
        tracking = FONT_FIT.get(fname, {}).get("tracking", TRACKING)
    pad = int(cap_px * 0.6)
    widths = [word_space * cap_px if ch == " " else f.getlength(ch) for ch in text]  # font space is only 0.3 cap
    tw = int(sum(widths) + tracking * cap_px * max(0, len(text) - 1)) + 2 * pad
    asc, desc = f.getmetrics()
    m = Image.new("L", (tw, asc + desc + 2 * pad), 0)
    d = ImageDraw.Draw(m)
    x = pad
    for ch, cw in zip(text, widths):
        d.text((x, pad), ch, font=f, fill=255)
        x += cw + tracking * cap_px
    m = m.crop(m.getbbox())
    img = _fill(m, kind, palette, shade, tint)
    return _shear(img, 0.21 if italic else 0)


def _shift(a, dy):
    out = np.zeros_like(a)
    if dy > 0:
        out[dy:] = a[:-dy]
    elif dy < 0:
        out[:dy] = a[-dy:]
    else:
        out = a.copy()
    return out


def _soft(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) / 255


def styled(img, cap_px, kind, palette, rim=RIM, bevel=BEVEL):
    """Metal finish measured on the refs: top-edge bevel highlight + bottom-edge shade inside the glyph,
    thin dark rim (dark shade of the fill) outside. Optional glow/shadow (off by default). Returns padded RGBA."""
    pad = int(cap_px * 0.9)
    w, h = img.size
    arr = np.asarray(img).astype(np.float32)
    a = arr[..., 3] / 255
    bw = max(1, round(cap_px * bevel[0]))
    top = _soft(a - _shift(a, bw), bw * 0.4) * a      # inside, with outside `bw` px above -> top edge
    bot = _soft(a - _shift(a, -bw), bw * 0.4) * a
    rgb = arr[..., :3]
    rgb = rgb + (255 - rgb) * (bevel[1] * top)[..., None]
    rgb = rgb * (1 - bevel[2] * bot)[..., None]
    img = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), arr[..., 3]]).astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    am = img.split()[3]
    sa, sr, so = SHADOW
    if sa:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, sa), (pad, pad + int(cap_px * so)), am)
        out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(cap_px * sr)))
    fill_mean = np.array([_hex(c) for c in PALETTES[palette]], float).mean(0) if kind == "accent" else np.array(WHITE, float)
    ga, gr, gs = GLOW["accent" if kind == "accent" else "white"]
    if ga:
        gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
        k = int(cap_px * gs) * 2 + 1
        gl.paste(tuple(int(c) for c in fill_mean) + (ga,), (pad, pad), am.filter(ImageFilter.MaxFilter(k)) if k >= 3 else am)
        out = Image.alpha_composite(out, gl.filter(ImageFilter.GaussianBlur(cap_px * gr)))
    rw, ra, rc = rim
    if ra:
        k = max(1, round(cap_px * rw)) * 2 + 1
        rm = am.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(0.4))
        rl = Image.new("RGBA", out.size, (0, 0, 0, 0))
        rcol = tuple(int(c) for c in fill_mean ** 2 / 255 * rc) if kind == "accent" else RIM_WHITE
        rl.paste(rcol + (int(255 * ra),), (pad, pad), rm)
        out = Image.alpha_composite(out, rl)
    out.alpha_composite(img, (pad, pad))
    return out, pad


def caption_layer(W, H, lines, center_y=0.50, max_w=0.88):  # refs: widest line <= 0.88 W
    """lines: list of dicts {text, kind:'white'|'accent', palette (see PALETTES), size:1.0, italic:False,
    font:'saira'|'archivo'|..., tracking (x cap, default per font), shade:'flat'|'silver' (white lines)}.
    White lines are tinted toward the block's accent palette.
    size 1.0 = cap height 0.058W (refs 34-51 px @720). Gap between lines = LINE_GAP x smaller cap."""
    base = 0.058 * W
    accents = [ln.get("palette", "yellow") for ln in lines if ln.get("kind") == "accent"]
    tint = accents[0] if accents else None
    rendered = []
    for ln in lines:
        cap = base * ln.get("size", 1.0)
        img = text_line(ln["text"].upper() if ln.get("upper", True) else ln["text"], cap, ln.get("kind", "white"),
                        ln.get("palette", "yellow"), ln.get("italic", False), ln.get("font", DEFAULT_FONT),
                        ln.get("weight", 900), ln.get("tracking"), shade=ln.get("shade", "flat"), tint=tint)
        if img.width > max_w * W:  # fit long lines
            s = max_w * W / img.width
            img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
            cap *= s
        rendered.append((img, cap, ln))
    gaps = [LINE_GAP * min(a[1], b[1]) for a, b in zip(rendered, rendered[1:])]
    total = sum(r[0].height for r in rendered) + sum(gaps)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = center_y * H - total / 2
    for i, (img, cap, ln) in enumerate(rendered):
        st, pad = styled(img, cap, ln.get("kind", "white"), ln.get("palette", "yellow"))
        layer.alpha_composite(st, (int(W / 2 - img.width / 2 - pad), int(y - pad)))
        y += img.height + (gaps[i] if i < len(gaps) else 0)
    return layer


# ---------------- transitions ----------------
def flash_alpha(t, a0=0.9, tau=0.085):
    """White overlay opacity on the new shot, t seconds after the cut (measured a0 0.58-0.89, tau 0.09-0.17 s)."""
    return 0.0 if t < 0 else a0 * float(np.exp(-t / tau))


def flash_cut(frame, t, a0=0.9, tau=0.085, line_period=0.0062, line_depth=0.18):
    """CRT flash: white wash + horizontal scanlines (period ~4.5px @720 = 0.0062W) fading together."""
    a = flash_alpha(t, a0, tau)
    if a < 0.004:
        return frame
    f = frame.astype(np.float32)
    H, W = f.shape[:2]
    out = f * (1 - a) + 255 * a
    per = max(2.0, line_period * W)
    rows = ((np.arange(H) % per) < per / 2).astype(np.float32)[:, None, None]
    out = out * (1 - line_depth * a * rows)
    return np.clip(out, 0, 255).astype(np.uint8)


def glitch(frame, k, seed=0):
    """Glitch transition frame. k ramps 0->1 over ~6 frames before cut, 1 for 2 frames, 0.5->0 over 2 frames after."""
    if k <= 0:
        return frame
    rng = np.random.default_rng(seed)
    f = frame.copy()
    H, W = f.shape[:2]
    for _ in range(int(4 + 26 * k)):  # displaced horizontal slices
        y = rng.integers(0, H - 8)
        h = int(rng.integers(4, max(6, int(H * 0.05 * k) + 6)))
        dx = int(rng.normal(0, W * 0.08 * k))
        f[y:y + h] = np.roll(f[y:y + h], dx, axis=1)
    s = int(W * 0.012 * k) + 1  # RGB split
    f[..., 0] = np.roll(f[..., 0], s, axis=1)
    f[..., 2] = np.roll(f[..., 2], -s, axis=1)
    if k > 0.8:  # peak frames: horizontal smear bands (pixel-sort look, ref V1 34.12), darkened
        small = Image.fromarray(f).resize((max(4, W // 60), max(8, H // 14)), Image.BILINEAR)
        f = (np.asarray(small.resize((W, H), Image.NEAREST)) * 0.6).astype(np.uint8)
    return f


# ---------------- graphics ----------------
def list_badge(W, num, label, active=True):
    """'1 [+Comments]' list item. Numeral: chrome italic Unbounded; bar: slanted yellow parallelogram, black italic label."""
    cap = 0.12 * W  # numeral cap height (V1: ~86px @720)
    numimg = text_line(str(num), cap, "white", italic=True)
    numimg, _ = styled(numimg, cap, "white", "yellow")
    bh, bw = int(0.066 * W), int(0.40 * W)
    bar = Image.new("RGBA", (bw + bh, bh), (0, 0, 0, 0))
    grad = np.linspace(0, 1, bw + bh)[None, :, None]
    c = np.array(_hex("#F2B90F")) * (1 - grad) + np.array(_hex("#FFE97A")) * grad
    fill = Image.fromarray(np.broadcast_to(c, (bh, bw + bh, 3)).astype(np.uint8))
    m = Image.new("L", bar.size, 0)
    ImageDraw.Draw(m).polygon([(bh * 0.35, 0), (bw + bh, 0), (bw + bh * 0.65, bh), (0, bh)], fill=255 if active else 140)
    bar.paste(fill, (0, 0), m)
    lab = text_line(label, bh * 0.50, "white", italic=True, fname="montserrat", weight=800, tracking=0)
    lab = Image.fromarray(np.dstack([np.zeros(lab.size[::-1] + (3,), np.uint8), np.asarray(lab)[..., 3]]), "RGBA")
    bar.alpha_composite(lab, (int(bh * 0.6), (bh - lab.height) // 2))
    out = Image.new("RGBA", (int(numimg.width * 0.62) + bar.width, max(numimg.height, bar.height)), (0, 0, 0, 0))
    out.alpha_composite(bar, (int(numimg.width * 0.62), int(out.height * 0.30)))
    out.alpha_composite(numimg, (0, 0))  # numeral overlaps the bar start
    return out


def counter_text(v):
    """Counters tick EVERY frame (V1 +1k/frame). Format like IG: <1000 '578' / '1,151'; >=10k '26k'."""
    v = int(round(v))
    if v >= 10000:
        return f"{v // 1000}k"
    return f"{v:,}"


def counter_values(v0, v1, n_frames):
    return [v0 + (v1 - v0) * i / max(1, n_frames - 1) for i in range(n_frames)]  # linear, no easing


# ---------------- camera ----------------
def ease_out_cubic(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def punch_scale(t, seg_len, mode="push", amount=0.08):
    """Talking-head scale keyframes. 'push': 1.0 -> 1+amount linearly over the segment (slow drift).
    'punch': 1+amount*3 hit at the first 0.5 s (ease-out) then settles back toward 1.0 (V3 hook 1.0->1.25->1.0)."""
    if mode == "push":
        return 1.0 + amount * min(max(t / max(seg_len, 1e-3), 0), 1)
    up = ease_out_cubic(t / 0.6)
    down = ease_out_cubic(max(0.0, t - 0.6) / max(seg_len - 0.6, 1e-3))
    return 1.0 + amount * 3 * up * (1 - down)


def zoom_frame(frame, s, cx=0.5, cy=0.42):
    if abs(s - 1) < 1e-4:
        return frame
    H, W = frame.shape[:2]
    im = Image.fromarray(frame)
    w, h = W / s, H / s
    x0, y0 = cx * W - w * cx, cy * H - h * cy
    return np.asarray(im.transform((W, H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BICUBIC))
