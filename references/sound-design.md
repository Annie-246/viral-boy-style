# Sound design: Viral Boy preset

## Mandatory first step (user's global rule)
Read `<author-docs, not included>/am-thanh/sound-design-training-claude.md` (short-video doc).
- From it, take: pass order (A5), cues.json (B2), placement precision (B3), measuring candidates (B4), voice margin ≥6 dB (A3), delivery checks (B7).
- SFX sources: myinstants first, ElevenLabs second.
- After the edit, list every SFX with time + L-code.

## Override with Viral Boy measurements (like the Kallaway preset 0.3)
| Point | House doc | Viral Boy (measured on 4 refs) |
|---|---|---|
| Music under graphics | never | YES: the beat runs under UI inserts and slides (V1, V2, V4) |
| Music level | −19 dB | bed 10-16.5 dB under the voice, no ducking (V1 16.5, V2 9.8, V3 12.5) |
| Music shape | — | lo-fi/trap beat 78-92 BPM. Soft tonal pad during the hook. The full beat enters on the flash cut at "for example". Dead silence for "stay with me"-type lines. Silence at the very end for the loop |
| Whoosh/impact | every movement | on every flash cut, glitch, sheet slide, shrink/expand. Captions swap SILENTLY |
| Texture | every non-slide event | pops on icon pops (bookmark, badge), UI clicks/typing on recreated UI, ticks or a rising tone under counters |
| Riser | ≥2+2 | 1-2 per video: into the loop end (V3) and into a mood/colour change (V4 17.5-19.5) |
| Comedy | — | music switch to a dramatic sting under a B&W aside (O7) |

Labels like "whoosh/impact" are inferred from spectrogram shape (broadband bursts 0.2-0.7 s), not confirmed by ear. Verify by listening to the reference before finalising.

## Event → sound → L-code mapping
- Map each event to the L1–L23 table in `sound-effects-guide.md` for the cue-sheet code.
- Each SFX must point at a visible event. Plain jump cuts stay silent (L23).

## Tools
- `scripts/analysis/audio_stats.py <demucs_dir>` measures the bed level, tempo and onsets of a new reference.
- `scripts/analysis/spec.py` draws a spectrogram with event markers so SFX can be placed against visuals.
- Split a reference first: `python -m demucs --two-stems=vocals -n htdemucs -o sep x.wav`.
