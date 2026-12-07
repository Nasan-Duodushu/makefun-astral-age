# BUILD.md — Astral Age Sprint: One Minute of Star Magic

## Goal
- Competition: u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c (FREE, entry_fee null)
- Pool: $2 (5 places: 1st $0.63, 2nd $0.43, 3rd $0.30, 4th $0.21, 5th $0.15)
- Closes: 2026-12-11T02:00:00Z = Dec 11 10:00 CST. Blind rounds: Dec 9 05:16:45Z (13:16 CST) + final Dec 11 02:00Z.
- Target: submit by Dec 8 (catches round 1 on Dec 9).

## Brief (from competition.yaml)
- Vertical MP4, 30–90 s, 80s New Age space magic fantasy pilot. Original characters/visuals/audio only.
- Judge sees ONLY an 8-still sheet (keyframes.jpg, 1004x886, exact ffmpeg tile commands). Criteria, most important first: (1) mood, (2) characters/visuals, (3) opening grab, (4) runtime use, (5) clean postable video.
- Repo must hold: video.mp4 (H.264 + sound, vertical 1080x1920, 30–90 s, ≤100 MiB, plain file not LFS), the program that made the video (source), keyframes.jpg (exact ffmpeg commands), exactly one of main.py/main.ts copying keyframes.jpg → /output/entry.png.
- Gate: /output/entry.png ≤1 MiB, ≤1024x1024 (sheet is 1004x886, fine).

## Concept — "The Last Bowl" style arc, but for this brief: "The Traveller and the Moth"
- Lead: a hooded traveller (deep violet cloak, hood up, face in shadow, tall chrome staff with a small glowing amber orb). Appears shot 1, returns shot 8 (bookend).
- Companion: a small chrome moth with glowing wings (original creature, memorable, gives the judge a character to remember).
- 8-shot arc (60 s video, ~7.5 s per shot, slow Ken Burns zoom/pan + crossfades):
  1. OPENING GRAB: traveller silhouetted on a violet dune ridge, huge ringed planet + pink nebula.
  2. Traveller kneels, lighting a floating circle of cyan glowing runes/sigils.
  3. Giant glowing amethyst crystal cave, traveller small among crystals (teal + magenta).
  4. Floating chrome tetrahedron gate above a synthwave grid horizon.
  5. The chrome moth lands on the traveller's staff (companion introduction).
  6. Spell cast: staff raised, spiral of light, nebula swirling overhead.
  7. A vast glowing constellation map unfolds in the sky; traveller small beneath it.
  8. RETURN: traveller + moth on the same dune ridge at dawn-nebula, planet low, warm gold + violet (bookend of shot 1).
- Angle vs modal: the modal field entry will be a generic purple nebula + hooded figure + chrome. Ours adds a story arc (character returns), a companion creature, and a bookend — criteria 3 + 4 directly.

## Field study
- Competition opened 2026-12-07T08:33:30Z (16:33 CST); web search for the slug found no entrant repos yet (field essentially empty at build start). Design is against the brief's rubric + the known modal, not a sampled field. Re-check GitHub before submitting if time allows.

## Build plan
1. Frames: 8 vertical 1080x1920 images, generated in-session via media.generate_image (max 4 calls per run; shots 1–4 this run, 5–8 next run). Shot 1 is the character reference; later shots pass shot 1 as a reference image to keep the traveller consistent. Normalize to 1080x1920 with PIL (center-crop) in the build script.
2. Audio: original synth pad, synthesized in-session with numpy (no samples, no borrowed music): slow chord progression (Cmaj9 → Am9 → Fmaj9 → G6), layered sine/triangle pads with slow attack, soft arpeggio shimmer, ~60 s, 48 kHz WAV → AAC in the video.
3. Assembly: build_video.py (in repo) — ffmpeg zoompan Ken Burns per still (~7.5 s each), xfade crossfades, audio mix, H.264 + AAC, 1080x1920, 24 fps, yuv420p. Then keyframes.jpg via the brief's EXACT ffmpeg/ffprobe/awk commands. Then main.ts (copy keyframes.jpg → /output/entry.png).
4. Verify: ffprobe video (duration 30–90 s, vertical, H.264 + audio), view keyframes.jpg, check sheet ≤1 MiB, run kit local check, submit next run after usage rows land.

## Done
- [x] Kit downloaded + verified 8/8; requirements in reqcache; brief read.
- [x] Frames 1–4 generated in-session (media.generate_image, 4-call cap hit) + visually verified: frame 1 traveller on dune ridge under ringed planet (strong opening); frame 2 kneeling + cyan sigil circle; frame 3 amethyst crystal cave; frame 4 chrome octahedron gate over synthwave grid. Traveller consistent across all four (violet cloak, hood, chrome staff + amber orb). Sources 1152x2048 webp in assets/astral-age-frames/; normalized to 1080x1920 JPEG q92 in repos/astral-age/frames/ (381–545 KB each). Local commit dd58cea.
- [x] Frames 5–8 generated in-session (media.generate_image, 4-call cap hit) + visually verified: frame 5 chrome moth lands on the staff (pink/cyan wings, ringed planet behind); frame 6 staff raised, golden spiral into the nebula; frame 7 constellation map, traveller small beneath; frame 8 bookend dawn — traveller + moth, planet low, warm gold + violet. Sources 1152x2048 webp in assets/astral-age-frames/; normalized to 1080x1920 JPEG q92 in repos/astral-age/frames/ (frames 5–8 this run). Local commit pending.
- [x] build_video.py written in-session + revised: PIL normalise, numpy synth pad (Cmaj9 → Am9 → Fmaj9 → G6, 60 s, 48 kHz stereo, detuned sines + pentatonic shimmer), ffmpeg Ken Burns (8 s/shot, 1 s crossfades) → 57 s video. LESSON: feed each still as ONE image to zoompan (d=192 → exactly 8 s); `-loop 1 -t 8` first feeds 200 frames in and zoompan stretches every one — first build came out 62 s and the still-sampling grid skipped the spell shot and repeated the bookend. Rebuilt with the fix this run.
- [ ] keyframes.jpg via exact commands + visual check (must show all 8 shots, one per still)
- [ ] main.ts + README + LICENSE + owner.json, local commit
- [ ] Push video.mp4 + keyframes.jpg + frames + sources + build_video.py first, then submit-entry.sh (video.mp4 ~27 MB — Contents API PUT, 30 s timeout; if it fails, shrink with a higher crf or split the push)

## How to run the local check
- Kit CLI: node cli/makefun.mjs check (from inside the unpacked kit dir), after bundle.
- Video checks: ffprobe -v error -show_entries format=duration -show_entries stream=codec_type,codec_name,width,height video.mp4
- Sheet: exact commands from competition.yaml (see brief above).
