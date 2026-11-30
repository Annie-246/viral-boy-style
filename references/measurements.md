# Measurements (raw numbers)

Refs: `<reference-videos>/1-4.mp4`, all 720x1280. V1/V4 23.976 fps, V2/V3 30 fps.
Durations: V1 62.7 s, V2 79.2 s, V3 38.4 s, V4 98.8 s. Analysis artefacts (sheets, strips, spectrograms, notes_v1-4.md) in `analysis/`.
Px values are @720 wide; fractions of W in brackets. Tags: [V] measured numerically, [O] seen frame-by-frame, [A] inferred.

## Captions
- Block centre y = 0.494-0.513 H (chest, below chin, above desk) [V]. Centred x [V].
- FACE STANDARD (`analysis/face_caption_ratio.py`, 299 frames V1-V4, fh = raw YuNet face height ≈0.165 H) [V]:
  caption top − mouth = 0.48 fh (per video 0.46-0.50, p10-p90 0.30-0.69); top − chin = 0.20 fh;
  main-line cap = 0.225 fh (0.19-0.24) ONLY because refs are medium shots — do not scale text by the face (close-up → 2x too big,
  user-rejected 2026-11-15). Position rule used by `face_guard.py fix` [T]; size stays 0.058 W.
- Cap height 40-47 px (0.056-0.065 W) for the main line [V]. Secondary line 31-36 px (ratio 0.66-0.77) [V].
  Equal-size lines also common (V1 "I'D BET MY / LEFT TESTICLE" 40/40) [V].
- Line gap 8-12 px (≈0.25-0.3 x cap) → line pitch ≈1.28 x cap [V].
- Widest line ≤ 0.70-0.88 W ("STOP USING" 500 px = 0.69 W at cap 47) [V].
Re-audited 2026-11-15 with `scripts/caption_audit.py`: text mask = brightest channel >215, bg = inpainted ref, ours rendered on the same bg.
The first-pass values (luma>150 mask) were wrong for red/purple text.
- White line: luma 248-252 interior, tinted toward the accent (V1 cream #FEF9EF ends, V2 lavender #FDF7FC). V4 hook "STOP USING"
  is SILVER: 3x8 interior map top-left 248 → bottom-right 206, fit k = clip((u+v-1)/0.8) [V, T ±4 luma].
  White line UNDER a red accent (V2 "JUST SITTING THERE") is dimmer, 239 [V, one sample].
- Accent line: horizontal 8-stop gradient with deep ends and a PALE band at 0.44-0.56 of the width. Constant vertically, static over time [V].
  - Exact stops are in `vbfx.PALETTES` (yellow, yellow_hi, purple, red, red_hook, green, brush_red).
  - Red #F6191D → #F2ADAC (pale) → #F55457. Yellow #FAC036 → #FBFABA → #F5AA33. Purple #E37FFA → #F8DAF8 → #F38FFC [V].
- Edge finish (2026-11-15, `analysis/edge_profile.py`, mean colour by signed distance to the glyph edge) [V]:
  - NO bright halo: luma 2-8 px outside never rises above the background. The old "+5…+10 halo" came from a contaminated inpaint.
  - 1-2 px outside = darkest ring, a saturated dark shade of the fill: red #520F0B, yellow #4E3D13, purple #321534, white #170E0C
    (8-15 luma under the bg 4 px out). May partly be sharpening ringing; reproduced as RIM (0.03 cap, a 0.75) [T: white rim −10 vs ref −9].
  - Inner top edge +5…+16 luma brighter than the interior (bevel), bottom edge −2…−8 [V]; BEVEL (0.045 cap, 0.22, 0.03) [T ±5].
- Line gap = 0.15-0.33 x the smaller cap (mean ≈0.24). Word space ≈0.42 cap [V].
- Font: no free font is identical. Per-glyph sheet → Saira 900 wdth125 (square O, flat S/C/G terminals) closest in shape;
  tracking −0.02 cap → mean width error 5.3 % (V4 lines −6…−8 %, V1 +3…+7 %; V4 hook set wider, tracking +0.02). Italic WAY +16 % [T].
  Archivo 900 (old default) fits widths 3.9 % but is visibly rounder [V].
- Swap = hard cut, 0 frames of animation (V1 6.45 s, frame 155) [V]. Exceptions: captions riding a transition fade in over ~5 frames (V1 19.27 s) [O].
- Caption on-time = first word of the phrase −0.15…+0.05 s. It stays until the next phrase replaces it, with no gap [V from transcripts].
- Chunk length: 2-line blocks of 2-5 words last 1.0-1.6 s (V1, V2, V4). 1-line chunks of 1-3 words last 0.4-0.7 s (V3) [V].
- Captions are condensed paraphrases, not verbatim ("that you have not heard about it yet" → "YOU'VE NOT HEARD ABOUT IT") [V].

## Flash cut (CRT flash)
- First frame of the new shot: mean luma jumps from 20-45 to 165-232 [V]. Decays exponentially to base in 8-12 frames [V].
  - V3 10.03 (30 fps): 226 151 118 97 79 68 56 50 42 40. Fit: a0 0.90, tau 0.085 s [V, reproduced: err 4/255].
  - V1 (24 fps): peaks 119-200, decays more slowly, tau ≈0.17 s [V].
- Horizontal scanlines during the flash: period 4.0-4.7 px (0.0062 W). Line strength scales with flash opacity and is gone by ~0.25 s [V].
- No zoom during the flash: scale stays within 2 % of the settled frame [V].
- Count: V1 ×6, V3 ×7 (on nearly every cut back to the speaker), V2 mostly hard cuts to bright b-roll, V4 ×1 [V].

## Other transitions
- Glitch (V1 34.12, 39.79): 6 frames building up (RGB split + displaced slices), 2 frames of heavy horizontal smear,
  then 2 recovering frames on the new shot. Total ≈0.4 s [O].
- Eye-blink (V2 1.85-2.48): dip to black for 4 frames, back for 8 frames, black again, then a horizontal bright band opens vertically (eyelids) [O].
- Shrink-to-frame: shot scales 1.0→0.45-0.55 in 7-10 frames, ease-out, with motion blur (V2 8.37, V4 1.88) [O].
- Expand-from-frame: thumbnail → full screen in ≈0.7 s, ease-in-out (V1 18.9-19.6) [O].
- Swipe-up (V1 21.43): reel scrolls up in 6 frames, ease-in-out. The caption stays fixed on top during the swipe [O].
- Sheet slide-up (V1 11.0): IG comments sheet rises in 8 frames ease-out, then settles over 10 more frames. The background dims ~30 % [O].
- Punch into a screen recording (V4 37.4): ×1→×3 in 6 frames with motion blur, then a slow push [O].

## Camera (talking head)
- Within-shot digital zoom drift, measured with ECC [V-noisy]:
  - V3 hook 1.00→1.25 in 0.8 s, then back to 1.00 by 4 s.
  - V1 hook 1.00→0.87 in 1 s (pull-out).
  - Other segments drift ±3-8 %.

## Counters / graphics
- Counters change value EVERY frame, linearly (V1 22k→32k: +1k/frame @24 fps; views 304k→779k in 2.5 s) [V].
- Sequential light-ups 0.23-0.27 s apart (V2 "?" badges 6.75/7.02/7.25) [V].
- Bookmark pop: scale ≈0.5→1.1→1.0 over 3-4 frames, slight tilt, counter starts the same frame (V3 2.57) [O].

## Audio (demucs split: vocals vs rest)
- Bed + SFX sit 16.5 (V1) / 9.8 (V2) / 12.5 (V3) dB under the voice during speech. V4 6.7 is likely leakage [V].
- Tempo: V1 89, V2 92, V3 78, V4 81 BPM. Lo-fi/trap beat [V tempo, A genre].
- Music drops to silence: V1 13.9-14.6 ("STAY WITH ME"), V1 25-26 (before the example), V3 3-10 (hook explanation over b-roll) [V].
- The beat (re)enters on a flash cut at "FOR EXAMPLE" (V1 27.4, V3 10.0) [V].
- Broadband burst (whoosh/impact) on every flash cut and glitch [V spectro, A type].
- Tonal ding/rising tone under counters (V1 8.3-10.8, 45.5-47) [V spectro, A type].
- Riser into the loop point, then hard silence at the end (V3 35-37) [V].
