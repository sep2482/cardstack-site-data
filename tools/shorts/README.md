# The Card Stack — Shorts renderer

Renders vertical 1080x1920 YouTube Shorts / Reels from a JSON script in the brand style
(black #0B0B0F, red #E10600, white; Archivo Black headlines, Montserrat body, Permanent Marker
hand-drawn notes; progress bar; soft tick on each cut). No AI voices, faces or AI images.

    pip install pillow
    python3 render.py examples/deal.json out.mp4   # needs ffmpeg

Script: {"tag": "...", "source": "Source: ...", "scenes": [{"dur": 2.6, "items": [
  {"type": "big|marker|body|bold", "text": "...", "size": 110, "red": true, "grey": true,
   "underline": true, "circle": true, "at": 0.3}]}]}

Fonts: Archivo Black, Montserrat, Permanent Marker (SIL Open Font License, via Fontsource).
Not used by the website; the site reads only data/*.json.
