# cardstack-site-data

Live data for www.cardstackdeals.com (The Card Stack). The site's Google Sites embeds
(`embeds/*.html`) fetch these JSON files, so cloud scheduled tasks can update the site
by committing here, with no Google sign-in needed.

- `data/dotd.json` — home page Deal of the Day
- `data/news.json` — News page stories (embed shows at most 7, and hides anything older than ~5 days)
- `data/toppsnow.json` — Topps NOW page lineup
- `data/promo.json` — home page Fanatics banner (tag, headline, sub, optional code, buttons). After `expires`, the banner shows `fallback`. Update this whenever a Fanatics promo goes out on social.

Text fields are plain text (the embeds escape them); links must start with https://.
Changes show on the site within about 5 minutes (GitHub raw cache).
