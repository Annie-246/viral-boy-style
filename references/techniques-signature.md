# Signature techniques (seen in ≥3 of 4 refs, or the backbone of a video)

Status:
- **[T]** reproduced in `scripts/vbfx.py` and checked against a reference by `fidelity.py`/tests.
- **[S]** spec only, not yet reproduced.

Times are reference examples.

## S1 Chest caption, phrase swap [T]
- Function `vbfx.caption_layer`. One phrase (2-5 words) per block, set at the first spoken word, hard-swapped by the next.
- Pick ONE line to be the accent: the word that carries the meaning (topic, emotion, result).
- Rewrite speech into a punchy condensed paraphrase. Keep slang and profanity only if the creator says it.
- Pacing: 2-line blocks every 1.0-1.6 s. Fast single-line mode for rapid lists (V3).

## S2 Hook title card (0-2.5 s) [S partly T]
- The first block is the video's TITLE, not the first sentence: "COMMENT STRATEGY", "NEVER SAY "SAVE THIS VIDEO"", "STOP USING CALL TO ACTIONS".
- Line 2 is RED (or yellow). A brand icon sits beside it: IG logo, neon outline bookmark.
- It may hold a living mini-UI under it, e.g. a comment card stack cycling celebrity usernames every 0.5 s.
- Camera: punch 1.0→1.25 in 0.6 s (`punch_scale(mode='punch')`) or a pull-out.

## S3 CRT flash cut [T]
- `vbfx.flash_cut(frame, t)` on the first ~10 frames of the new shot. Defaults a0 0.90, tau 0.085 s (V3). Use a0 0.65, tau 0.17 for softer V1 flashes.
- Where to use it:
  - cut back to the speaker after a b-roll/UI insert
  - section pivots ("SO FOR EXAMPLE", "NOW THIS IS GONNA DO")
  - the first frame of an example
- Always pair it with a whoosh/impact SFX. Never use it on plain jump cuts (those stay silent and clean).

## S4 Literal "say it → show it" [S]
- Every concrete noun or verb gets an on-screen object AT the word:
  - "comment section" → the IG comment sheet slides up
  - "scroll" → the reel swipes up
  - "authority" → white ring around the head + blue verified badge
  - "Stanford University" → logo lockup + article screenshot behind at 30 %
  - "walking" → b-roll of walking + pictogram
- Use real-looking UI the viewer recognises (IG, Docs, Reels, DM, editor). Build it as PNG layers so it can animate.

## S5 Ticking counters [T formatting / S graphics]
- Views 👁, comments 💬, saves 🔖, timers ◐ 00:00, % gauge.
- The value changes every frame, linearly (`counter_values`). The icon is an outline in the accent colour with the number below or beside it.
- Use it to prove "skyrocket", "absurd amount", "in 20 minutes". The drop version (42,739 → 175) shows failure.

## S6 Recreated platform UI layer [S]
- See style-bible "UI recreations". Animate like the real app:
  - sheet slides up (8 frames ease-out)
  - reply thread expands (card height grows 0.25 s)
  - text types per char (≈18 chars/s)
  - send click
- Dim the speaker behind a sheet by 30 %.

## S7 Shrink / expand through frames [S]
- Shrink the current shot into a card/phone/grid cell (1.0→0.5, 7-10 frames, ease-out, motion blur). Surround it with context: other reels, the hand + phone.
- Reverse: a framed thumbnail expands to full screen (0.7 s), then the UI chrome fades in.

## S8 Numbered framework graphic [T badge approx. / S rest]
- Steps or points are named and numbered:
  - chrome italic numeral + slanted yellow bar label (`list_badge`, V1)
  - glossy "?" orbs 1-2-3 lighting up purple one by one (V2)
  - full-screen 3-band diagonal slide with one active band (V2, see one-offs O1)
- The overview shows all items first, then each item alone while it is explained. The active item is bright, the others are dimmed to 40 %.

## S9 Seamless loop ending [S]
- The last sentence is cut mid-line so that it flows into the hook ("…which is why I say" → "This comment strategy…").
- The final 1-1.5 s re-shows the hook title card in the same state as frame 0, ending the cut on the comma.
- Audio: a riser or the beat runs into the end, then silence. That lets the replay start clean (V3 35-37 s).
- Method (V4 explains it): record "[linking phrase], [hook]" in one take with a slight pause at the comma. Split at the comma, move the first half to the end.

## S10 Living camera [S]
- No talking-head segment is static. Apply `punch_scale`:
  - hooks punch 1.0→1.25 then ease back
  - other segments drift 3-8 % (alternate push and pull across jump cuts)

## S11 Doodle and meme stickers [S]
- Hand-drawn white or yellow strokes: "?" bobbing over the head, lightbulb pop, a curved underline drawing on, a circle around a comma, arrows with "5/10".
- Also comedic props: a clown nose on "dumbass", a pixel mosaic censor.
- Annotation text uses Patrick Hand.

## S12 Topic-coloured world [S]
- One accent hue per video. V4 additionally recolours the backlight per section (see style-bible).
- B-roll inserts go bright and airy against the dark A-roll.
