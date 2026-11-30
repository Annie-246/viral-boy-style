---
name: viral-boy-style
description: Reverse-engineered "Viral Boy" short-form edit style (9:16 dark-studio talking head, creator-education reels). It covers ALL-CAPS chest captions with a metal finish (Saira 900 expanded, tinted white line plus an accent line with a measured 8-stop gradient, thin dark rim and bevel, no glow, hard-swapped per phrase), automatic face detection that keeps captions and overlays off the face, a title-card hook that loops back seamlessly, CRT white-flash cuts with scanlines, glitch transitions, recreated Instagram/Docs/editor UI that literally shows each spoken noun, ticking counters, phone-in-hand mockups, numbered framework graphics, doodle stickers, and a lo-fi beat that drops out and re-enters on "for example". This skill should be used when the user says "viral boy style", "style viral boy", "edit theo style viral boy", "dựng như video viral boy", gives a raw talking-head video plus a script and asks for this look, or asks to analyse more references or refine this style.
---

# Viral Boy Style

Built from a frame-by-frame study of `<reference-videos>/1-4.mp4`; raw analysis in its `analysis/`.

Tags: **[V]** measured · **[O]** observed frame-by-frame · **[A]** inferred · **[T]** reproduced in code and checked against a reference · **[S]** spec only.
Never claim an [S] effect is reproduced until it has been rendered and compared.

## Read before working
1. `references/style-bible.md`: set, colour, fonts, caption anatomy, UI recreations, layer order.
2. `references/techniques-signature.md`: S1-S12, the techniques that define the style.
3. `references/techniques-oneoff.md`: O1-O17. Use 1-3 per video, and only when the script has that exact moment.
4. `references/script-to-visual.md`: section map, phrase→technique lookup, caption writing, pacing budget, loop construction.
5. `references/sound-design.md`: the Viral Boy SFX/music preset on top of the house SFX doc. Reading it is mandatory.
6. `references/measurements.md`: all raw numbers.
7. `references/analyses-v1-v2.md` and `analyses-v3-v4.md`: second-by-second worked examples.

## The style in 10 rules
1. **Chest captions.**
   - POSITION by the face (299 ref frames): block top = mouth + 0.48 fh (fh = face height); `face_guard.py fix` applies it.
   - SIZE by the frame: main cap ≈0.058 W (never scale by the face: close-ups gave 2x too-big text). Saira 900 wdth 125, tracking −0.02.
   - Each block is a condensed phrase of 2-5 words.
   - Blocks hard-swap with no entry animation.
2. **One accent line per block.**
   - The accent line uses an 8-stop gradient from `vbfx.PALETTES`: deep at both ends, pale band at 0.44-0.56 of the width.
   - Metal finish (measured by edge distance): thin dark rim 1 px outside in a dark saturated shade of the fill, top-edge bevel highlight, NO glow/halo.
   - White line is ~#FFFDFB tinted 5 % toward the accent; the hook may use `shade: "silver"` (diagonal 250→206 luma).
3. **Colour code.** Hook = red, benefit = green, topic = the video's colour (yellow or purple). The bigger or italic line carries the punch.
4. **Title-card hook and loop ending.**
   - The first 2.5 s show a title card with a brand icon, and the camera punches in 1.0→1.25.
   - The ending loops into that card with an identical frame.
5. **CRT flash cut.**
   - Settings: white a0 0.9, tau 0.085 s, scanlines 0.0062 W.
   - Use it on every return from an insert and on every "for example" or pivot.
   - Pair each one with an impact or whoosh.
6. **Say it → show it.** Every platform noun, number or action becomes recreated UI, a counter or literal b-roll, placed AT that word.
7. **Counters tick every frame** (views, comments, saves, timers). Crash counters show failure.
8. **Frames inside frames.** Shrink the shot into a phone, grid or card. Expand out of thumbnails. Swipe reels. Slide up sheets.
9. **Numbered framework.**
   - Use a chrome numeral with a yellow bar, "?" orbs, or 3 diagonal bands.
   - Show the overview first, then the active item.
10. **Living camera and humour.**
    - No shot stays static: drift 3-8 %.
    - Add doodles, meme props and B&W asides.
    - Run a lo-fi beat at 78-92 BPM, 10-16 dB under the voice, with silences for emphasis.

## Scripts (`$SK` = this folder; `pip install -r requirements.txt`)
- `scripts/vbfx.py`: caption_layer, text_line, flash_cut, glitch, list_badge, counter_text/values, punch_scale, zoom_frame.
- `scripts/compose.py <aroll> <edl.json> <out.mp4>`
  - Renders captions, flashes, glitches, zooms, PNG overlays (fade, pop, slide_up, dim) and B&W over the A-roll, keeping its audio. EDL schema in the docstring.
- `scripts/face_guard.py track <aroll> <faces.json>` then `fix <edl.json> <faces.json> <edl_out.json>`
  - YuNet face + mouth every 0.1 s. Each group of graphics on screen together is sized and moved as ONE unit by the face
    standard (shrinks to ≥0.55 if it overflows, else above the head). Exit 1 = on the face or unresolved → redesign.
- `scripts/fidelity.py <ref_dir> <out_dir>`
  - Re-checks caption width and the flash curve against the references (exit 1 on fail).
- `scripts/caption_audit.py <ref_dir> <out_dir>`: per-line audit against the references on an inpainted background.
  - Measures width, cap height, gap, 8-bin colour, 3x8 luma map, rim (dark ring) and bevel; writes 3x pixel zooms. Run after ANY caption change.
- `tests/`: run `python -X utf8 -m pytest tests -q`. The 10 tests use the real reference videos.
- `scripts/analysis/` (for NEW references): `edge_profile.py`/`fill_map.py` caption finish · `sheets.py` contact sheets · `strip.py`/`cstrip.py` native-fps strips · `meas.py` cuts and flashes · `zoom_drift.py` · `audio_stats.py`/`spec.py` after demucs.

## Workflow (new video). Follow the project CLAUDE.md for naming and storage.
1. **Set up.**
   - Create `<projects-dir>/yy.mm.dd - <name>/` with `source/` (never modified), `work/`, `assets/` and `out/`.
   - Run ffprobe. Crop landscape footage to 9:16.
2. **Clean cut.** Remove flubs and dead air longer than 0.7 s, working from a faster-whisper word transcript.
3. **Plan.**
   - Use script-to-visual §1-§2 to write `work/plan.md`, a table of t / speech / visual / technique id / SFX code.
   - Pick the video colour and write the loop linking phrase. Show the plan to the user before building assets.
4. **Assets.**
   - Build UI cards as PNGs (Pillow or HTML screenshots) following the style-bible "UI recreations".
   - Use only real logos and screenshots. Never invent stats or fake real people's posts; ask the user for numbers.
5. **Compose.**
   - Write `work/edl.json`, run `face_guard.py track` + `fix`, check `face_check` frames, then `compose.py` on the fixed edl.
   - Close-ups leave ~0.2 H under the chin: stacks as grids/rows, not 4-row columns.
   - Render effects that compose.py lacks (S7 shrink, O1 bands, counter animation, etc.) as PNG sequences or extra ffmpeg passes.
   - Compare each new effect with its reference strip before using it.
6. **Sound.** Follow `references/sound-design.md`. Write `out/sfx_list.txt` with time, file, L-code and event.
7. **Deliver.**
   - Outputs: `out/yy.mm.dd - <name>.mp4` (revisions as `(v2)`), `out/bang-phan-canh.md` and `sfx_list.txt`.
   - Check that the last frame matches frame 0 (loop).
   - `face_guard.py fix` reports no collision (no caption/overlay on the face).
   - Check that loudness is about −14 LUFS.

## Vietnamese
Saira, Archivo and Unbounded cover all diacritics (tested). Keep lines to ≤4 words or use size 0.8. Chunk by meaning unit; never split compound words.

## Known gaps
- Caption font unidentified (commercial squarish grotesk). Saira 900 wdth125 is the closest free shape (square O, flat S/C/G
  terminals); ref is a touch heavier, A has a flat apex. Width error 5 % mean; italic lines ~16 % too wide (shear, not a true italic).
- `list_badge` is approximate: the numeral is smaller than in the reference and the chrome is simplified.
- The glitch was checked visually only.
- SFX types are inferred from spectrograms, not by ear.
- V4's backlight recolour may be practical lighting.
- Zoom-drift numbers are noisy.
- Most S/O techniques are spec only. Build and compare each one before claiming fidelity.
