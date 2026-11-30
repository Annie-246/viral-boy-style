# Style bible: look and layout

## Set and frame
- 9:16 static tripod medium shot. Speaker is centred, head top at ≈0.08-0.12 H, desk edge at ≈0.62-0.70 H.
- Dark, low-key room with a warm key light from the front-left. Practical lights in the background: city bokeh, an LED panel glow behind the head, small RGB LED bars at the frame edges.
- Black boom mic arm in frame (right side or in front of the chest). A desk prop (wood desk, glass tumbler) fills the lower third.
- Colour: warm skin, crushed blacks, no LUT gimmicks. In V4 the backlight colour follows the topic:
  red for "bad", yellow for "loop", purple for "script", yellow-green for "record".
  The colour change is a smooth 5-frame shift with no cut, timed to a graphic.
  Recreate in post: person matte (rembg) plus a hue-rotate of the background only [A].
- B-roll is staged acting in a bright, airy space (V2 white high-rise office): getting up, walking, typing, thinking.
  The contrast of a bright b-roll world against the dark A-roll is deliberate [O].

## Typography
Font files are in `assets/fonts/`.

| Role | Font | Notes |
|---|---|---|
| Main caption | **Saira 900 (wdth 125)**, tracking −0.02 cap, word space 0.42 cap, ALL CAPS | Closest free SHAPE by per-glyph sheet (`analysis/fidelity_v3/glyph_sheet.png`): square O, flat-terminal S/C/G. Original = unidentified commercial squarish grotesk (heavier, flat-apex A). Archivo (rounder) kept as `font: "archivo"`. Vietnamese OK |
| Italic emphasis | Same font sheared 0.21 (≈12°) | "EASIEST WAY", "HACK", "SAVE THIS VIDEO" |
| Tech/neon one-off | Black Ops One | V1 "OPTIMIZE" (green, notched) |
| Brush one-off | Sedgwick Ave Display (approx.) | V1 "DOUBLE FUCKING", red dry-brush |
| Quote caption | Inter SemiBold, sentence case | V4 karaoke quote, 5 left-aligned lines, curly quotes |
| Annotations | Patrick Hand (handwriting) | "slight pause", "watch time: 1:25", yellow or white |
| In-phone / native captions | Montserrat ExtraBold, small caps-lock | V3 "MAKE SURE TO SAVE THIS VIDEO \| FOR YOUR…", benefit part in green |
| UI recreations | Inter / SF-like | IG comment cards, Reels UI, Docs |

## Caption anatomy (signature, 4/4 videos)
- Lines: 1-2, occasionally 3 for quote marks.
  - One line is WHITE (#FFFDFB tinted ~5 % toward the accent: cream beside yellow, lavender beside purple). Hook may be silver (diagonal shade).
  - The other is ACCENT: an 8-stop horizontal gradient with a pale middle — the "chrome" sheen.
  - Metal finish on both: 1 px dark rim in a dark saturated shade of the fill + bright top inner edge. NO glow, the background stays crisp.
- Size hierarchy: the line carrying the punch is bigger and can be italic ("EASIEST" small / "WAY" ×1.6).
  The secondary line may be smaller with wider tracking ("CALL TO ACTIONS" 0.78, tracking 0.12).
- One accent colour family per video: V1 yellow (+ one green, one red), V2 purple (hook red), V3 white-only (purple keywords, red hook), V4 purple (red hook).
  Hooks favour RED. Positive or benefit words are GREEN. The topic keyword gets the video colour.
- Small icon partners sit beside or above a word: IG logo, neon bookmark, flexing-arms outline, ♥, doc icon, “ quote glyph.
- Never cover the face (run `face_guard.py`; in tight close-ups the block sits at ~0.68-0.72 H). Never the bottom-third TikTok position.

## UI recreations (built, not screen-captured)
- **IG comment card**: dark slate #2B3036 rounded (r≈0.03 W), avatar, username + "13h" grey, text.
  The reply thread expands below it. Stack variant: 2 ghost cards behind, cycling usernames every 0.5 s.
- **IG Comments sheet**: full-width bottom sheet with a grabber and the title "Comments".
- **Reels UI chrome**: "<" + "Reels" + camera icon, right rail ♥ 20k / 💬 358 / ➤ 2,882, @user + caption bottom-left.
  Shown at 25-35 % opacity over the speaker when "inside a reel", 100 % when the speaker IS the reel.
- **Composer pill**: avatar + grey rounded field + purple ↑ send (IG) or "Send" blue (DM). Text types per character.
- **Phone in hand**: iPhone with notch held by a hand from bottom-left, slow handheld drift. The screen shows the edited reel.
- **Google Docs**: real screen recording, white. Punch-ins to ×3 with a defocused periphery. Red/blue text typing with an I-beam cursor.
- **YT/IG analytics card**: dark glass "Audience Retention" with % (green good / red bad) and a red area chart.
- **Editor timeline (CapCut-like)**: grey UI, yellow clip blocks, razor cut, drag a piece.
- **Camera viewfinder**: thin white rounded rect inset 4 %, REC dot, timecode, "CAM 1", corner brackets.

## Layering order (bottom → top)
footage (+zoom) → background UI chrome (Reels) → b-roll windows/cards → icons/counters → caption → flash/glitch FX.
