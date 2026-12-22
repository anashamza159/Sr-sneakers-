---
name: kicksor-tiktok-post
description: Make TikTok content for the KICKSOR store (kicksor.com, TikTok @kicksor_) - recreate a competitor's TikTok post or video with real Kicksor boots and prices, or build ready trend videos - then deliver it to Telegram. Same workflow as the SR Sneakers skill; only the brand name, logo and store change. Use when the user sends TikTok links or asks for posts/videos for KICKSOR. Args - TikTok link(s) or "trends", optionally a Telegram bot token and chat id.
---

# KICKSOR TikTok posts & videos

Same work as the SR Sneakers skill, with KICKSOR's name, logo and store. Everything brand-specific is in `brand.json` and `assets/`; the scripts read it from there. Reply to the user in Moroccan Darija.

- Brand: **KICKSOR** · kicksor.com · TikTok **@kicksor_** · bio "Football boots for every player".
- Logo (from the TikTok avatar): a black italic **K** with a swoosh. `assets/`:
  - `logo_dark.png` / `logo_light.png`: K + KICKSOR wordmark, for light / dark backgrounds.
  - `mark_dark.png` / `mark_light.png`: the K alone.
  - `badge.png`: the white circle with the K, the same as the TikTok avatar.
- Use `logo(cv, cx, cy, width, light=..., kind="logo"|"mark"|"badge")` from `scripts/common.py`.
- Fonts: `assets/TikTokSans.ttf` (captions) and `assets/Montserrat.ttf` (product labels); Inter is in /usr/share/fonts/opentype/inter.

## Setup
```bash
SK=<this skill folder>; export WORK=<an empty work folder>   # cache, catalog, outputs
export TG_TOKEN=<bot token from the user> TG_CHAT=<chat id from the user>
pip install rembg onnxruntime 2>/dev/null   # if missing
```
Run every script with `python3 -I $SK/scripts/<script>.py`. Each script adds its own folder to `sys.path`. For your own build script, put `sys.path.insert(0, "$SK/scripts")` at the top, then `from picks import *` (this brings in common too) and `from video import *`.

## A. Recreate a competitor post (photo carousel or video)
1. Fetch it: `python3 -I $SK/scripts/fetch_post.py <tiktok link> $WORK/dlN`. This saves imgN.jpg or v.mp4 + fr/ frames, music.mp3, info.json and sheet.jpg. Look at sheet.jpg and note the layout, text, stickers and sound.
2. Pick products:
   - `cat = catalog()` returns all Kicksor products (Football Boots, GK gloves, shirts).
   - `boots(cat, ["mercurial"])` filters boots by title keyword.
   - `by_colour(cat, ks, "pink")` ranks boots by colour.
   - `diverse(cat, ks, n)` keeps picks visually different.
   - **Always** check a `contact_sheet(cat, ks, path)` and hand-pick when auto colour is wrong (pink/yellow/black/white often are).
3. Build it in a script in $WORK (not in the download folder):
   - Keep the reference layout, colours, emoji and silhouettes; replace only the products and store parts.
   - Cutouts: `cut(p)` (rembg, cached); `vertical(p)` for toe-up grids.
   - Placement: `fit`, `paste_c`; captions with `tt_text` (TikTok style, auto-shrinks).
   - Store slide: `node $SK/scripts/shoot.js https://kicksor.com $WORK/shots /search?q=elite\&type=product` takes a real screenshot. Crop it and add the reference overlay text (e.g. "LINK IN BIO 🤫", "The shop you need 💆‍♂️🔥").
   - Put the Kicksor logo where the reference had the competitor's.
4. Video references:
   - Rebuild the background as one PNG.
   - `overlay_from_reference(bg, v.mp4, region, out)` keeps the animated lyric text in sync and keeps the original audio.
   - Other helpers: `slideshow`, `kenburns`, `scroll_video`, `concat`, `add_audio`, `end_card` in `scripts/video.py`. Output is 1080×1920, 30 fps, H.264.
5. Before sending, preview with `python3 -I $SK/scripts/preview.py <outdir> <out.jpg>` and look at it.

## B. Ready trend videos (no reference needed)
`WORK=$WORK python3 -I $SK/scripts/trends.py [size]` builds five videos in `$WORK/trends/`, each with real Kicksor boots and prices and the logo:
- `dear_santa.mp4`: "Dear Santa, I'm a size 42…" → 3 boots → Kicksor shop.
- `full_price.mp4`: "he wanna pay full price 😭" → biggest real compare-at discount (e.g. €299 → €94,99).
- `whos_that.mp4`: silhouette "wait hold on… who's that? 👀" → reveal.
- `its_time.mp4`: "IT'S TIME 🎄" Christmas boots.
- `pov.mp4`: "POV: you found Elite boots for €94,99" scrolling the real store.

They are silent on purpose: tell the user which trend sound to add inside TikTok, so the video counts for the trend. Check current trends on the web first and adapt the texts if a newer trend fits better.

## Rules
- **Stickers and memes are never drawn or generated.** Use the same one from the web, or the closest similar one:
  - Noto emoji: `emoji("1f525", size)`.
  - Apple emoji: em-content.zobj.net.
  - Templates and logos: Know Your Meme, Wikimedia.
  - Or cut it cleanly out of the reference (`sticker.silhouette`).
- Prices, discounts and products must be real Kicksor ones (most boots are €94,99; compare-at prices up to €299). Never invent a % OFF.
- Leave the competitor's own name and logo off; KICKSOR's go in their place.

## Delivery to Telegram
`python3 -I $SK/scripts/send.py <outdir> <music.mp3|-> "<sound name>" "KICKSOR n/N — <post name>" "<caption + hashtags + kicksor.com>"`
This sends the photo/video album, the same files as documents (uncompressed), the sound, then the caption. Token and chat id come from the user (TG_TOKEN / TG_CHAT); never write them into this skill.

## Tell the user (Darija)
For each post or video, tell them:
- what it became;
- which real boots and prices you used;
- which sound to pick in TikTok;
- anything you could not match.
