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

## Themed styles (Dec 21, 2026)
Sean: match the music to the topic (a Marvel card should feel like a Marvel movie, a Boston player should get Boston-flavored music).
We never use the real themes or songs (Marvel, Star Wars, team anthems): they are copyrighted, YouTube Content ID would claim or mute the video and block ad revenue. Instead `music.py` has original styles in the FEEL of a topic. Melodies are generated, never copied; never try to imitate a specific theme.

| `music_style` | Feel | Use for |
|---|---|---|
| `hero` | superhero blockbuster: brass, driving strings, timpani | Marvel, DC, superhero cards |
| `space` | space opera: choir, low strings, timpani | Star Wars, sci-fi |
| `celtic` | Celtic punk / pub: fiddle, tin whistle, bodhran, fast drums | Boston teams (Celtics, Red Sox, Patriots, Bruins), Notre Dame, Celtic FC, Irish players |
| `westcoast` | West Coast G-funk: laid-back drums, deep bass, sliding lead | LA teams (Lakers, Clippers, Dodgers, Rams, Chargers), Bay Area, West Coast players |
| `latin` | reggaeton / dembow with timbales and piano | Miami teams, Inter Miami, La Liga, Liga MX, Latin American players |
| `brassband` | New Orleans second line: tuba, horn stabs, snare rolls | Saints, Pelicans, New Orleans players |
| `soul` | Motown / Philly soul: tambourine, warm keys, strings | Detroit and Philadelphia teams, vintage / throwback cards |
| `house` | | Chicago teams (Chicago house) |
| `trap` | | Atlanta, Houston, Memphis |
| `lofi` | boom-bap | New York / Brooklyn |
| `cinematic` | | records, historic sales, Premier League / Champions League drama |

Pick the theme when the card has a clear one (franchise, team city, league, era); otherwise use the general styles. Variety still wins: never the same style as the previous video, even if the theme matches; use the next-closest style instead.

## Opening scene (Dec 21, 2026) - required first scene of every video
Sean's rule: motion and shock in the first 0.5 s, 3-5 huge centred words at second 0, stats about 2 s later. Never open on a still card over a dark background.
First scene: `{"dur": 3.5, "hook": {"src": "img/x.png", "text": "ONLY ONE EXISTS", "lines": ["ONLY ONE", "EXISTS"], "red": [0], "stat": "Doctor Doom 1-of-1", "focus": [0.5, 0.21]}}`
The card fills the screen and zooms fast onto `focus` (face, number or patch, as fractions of the image) while the words punch in; `stat` appears at 1.9 s (`stat_at`). More than 5 words raises an error.
Set `"bg": "card"` at the top level so later scenes use a blurred, colourful background made from the card instead of flat black.
PNG cut-outs with transparency (e.g. a pack) keep their outline. Always look at the frames at 0, 0.5 and 2 s and at every price before uploading.

## Player photos and credits (Dec 22, 2026)
- `"credit"` on a hook prints the photographer line at the top of the opening. `"source"` on a scene overrides the script-wide source line. CC BY photos need both, plus the credit and license link in the caption.
- `"over"` on a hook lays a full-frame cut-out PNG in front of the moving background, rising in over the first half second.
- `"layers"` + `"panels"` on a hook builds a collage opening from cut-outs.

## Upbeat by default (Dec 22, 2026)
Sean: slow, sad music makes viewers move on. Champions, awards and rookies get high-energy tracks. Never use `lofi` for a player or hype video.

- `anthem` (124-129 bpm, major, horns, claps, piano): titles, MVPs, awards.
- `vegas` (128 bpm club drop, build, second drop): Raiders, Las Vegas, young-crowd party energy.
- `alien` (146 bpm, dark 808s, stalking strings, theremin lead): Wembanyama, revenge and villain stories.
- `philly` (97 bpm, early-2000s hip-hop drums and plucks + new-school R&B keys and pads): LeBron as a 76er, Philadelphia.
- `swing50s` (176 bpm post-war big band: walking bass, ride, sax riff, trumpet shouts): vintage baseball, 1940s-50s legends.

## Story-first format: use `story.py` for every Short (Dec 22, 2026)
Sean: the hooks were not holding viewers past 5-10 seconds. YouTube Studio agreed: Doom 61% swiped away / 41.8% viewed, Jordan 61% / 83%, Flagg 79% / 54%.
Ask Studio's diagnosis: static card template, website address and slow-fading text in the first 3 seconds; the story came too late.

    python3 story.py examples/story.json out.mp4            # add --stills for a contact sheet (out = .jpg)

Rules:
- Open on the person or subject, full screen, no card template and no website address. First line = tension or stakes, 3-6 words, complete on frame 0.
- By about 3-8 seconds say why it matters now (game day, release day, recent sale).
- About 10 seconds of story before the first clear card. A blurred card can tease it. End the story on a question the card answers.
- New picture and new line every 1.5-2.5 seconds, a whole number of music beats (`unit`, `n`). Transitions rotate: whip, punch, flash, up.
- After the reveal keep the pace: label close-up, price, detail, then one easy question. Website address on the last beat only.
- Length 31-35 seconds until the channel holds viewers (Sean wants 31-60; Ask Studio advised under 30 for now). Never pad.
- Use Topps NOW photos cropped out of the card for story beats (`box`), whole cards (`card: true`) after the reveal.
- Every claim still needs a source; sold prices only. Photo credits on screen and in captions.
- Use our own track on Instagram too (audio null): the cuts are timed to it.
- Review each Short's "Stayed to watch" and "Average percentage viewed" in YouTube Studio a day later and adjust.
