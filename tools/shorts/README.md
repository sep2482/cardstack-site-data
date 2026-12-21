# The Card Stack — Shorts renderer

Renders vertical 1080x1920 YouTube Shorts / Reels from a JSON script in the brand style
(black #0B0B0F, red #E10600, white; Archivo Black headlines, Montserrat body, Permanent Marker
hand-drawn notes; progress bar; real card photos with slow zoom; an original generated beat from music.py). No beeps or ticks, no AI voices, faces or AI images.

    pip install pillow
    python3 render.py examples/deal.json out.mp4   # needs ffmpeg

Script: {"tag": "...", "source": "Source: ...", "scenes": [{"dur": 2.6, "items": [
  {"type": "big|marker|body|bold", "text": "...", "size": 110, "red": true, "grey": true,
   "underline": true, "circle": true, "at": 0.3}]}]}

Fonts: Archivo Black, Montserrat, Permanent Marker (SIL Open Font License, via Fontsource).
Not used by the website; the site reads only data/*.json.

Every video must show the real card(s): item {"type":"image","src":"img/x.jpg","crop":[x0,y0,x1,y1],"rotate":90,
"w":900,"zoom":[1.0,1.06],"circle_at":[fx0,fy0,fx1,fy1],"red_border":true}. Put a photo in nearly every scene,
with close-ups (grade label, serial number, patch, corners) where they teach something. Credit the photo source in "source".
Images are not stored in this public repo (they belong to their photographers); capture them per run.

Music: set "music_seed" (an integer) in the script; music.py generates an original beat (tempo, key, chords vary
by seed). Use a different seed for each video.

Layout (Dec 21, 2026): everything important stays inside the YouTube Shorts safe area (x 70-930, y 300-1450; the
bottom ~460px is covered by the title/caption and the lower right by the like/comment rail). Images without a fixed
"w" are heroes: they get all the height the text leaves (a first, top image may run 980px wide). Text auto-shrinks to fit.

## Music styles (Dec 21, 2026)
Sean: if every video sounds the same, viewers stop watching. `music.py` now has seven original styles, each with its own drums, instruments, tempo and groove:
`lofi`, `trap`, `funk`, `house`, `cinematic`, `pop`, `afro`. Set `"music_style"` in the script (and a `"music_seed"`, which varies chords, melody and patterns inside the style).
Rotate: never the same style twice in a row, and no style more than once in any 4 videos in a row. Match the mood: big sales and records → cinematic or trap; birthdays, milestones and hype → trap, pop or house; buyer education and deal checks → funk, lofi or afro.
Preview a style: `python3 music.py 20 <seed> <style> out.wav`. Output is stereo; no beeps, square waves or retro computer tones.
