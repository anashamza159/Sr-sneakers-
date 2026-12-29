---
name: store-tiktok
description: Multi-store TikTok content engine (SR Sneakers srsneakers00.com @sr.sneakers.00, KICKSOR kicksor.com @kicksor_, or any Shopify store added under brands/). Recreates competitor TikTok posts/videos and YouTube unboxings with the store's real boots and prices, builds trend videos and AI unboxing videos, delivers to Telegram, and LEARNS after every post (library of past posts + lessons, pushed to GitHub). Use for any TikTok post/video request for these stores; /kicksor-tiktok-post and /sr-tiktok-post call it with the brand set.
---

# Store TikTok engine (self-learning, multi-brand)

One engine, many stores. Everything brand-specific lives in `brands/<id>/` (brand.json + logos); the scripts read
the brand from env `BRAND`. Everything learned lives in `library/` and is pushed to GitHub after each post, so a new
session or container starts with all past posts and lessons. Reply to the user in Moroccan Darija.

| BRAND | Store | TikTok | Logo |
|---|---|---|---|
| `kicksor` | https://kicksor.com | @kicksor_ | black italic K with swoosh + KICKSOR |
| `srsneakers` | https://srsneakers00.com | @sr.sneakers.00 | wordmark SR.SNEAKERS.00 (Poppins Bold, as on the site) |

The store is the one the user names (or the skill they called). Unclear and it is a generic video (unboxing, trend):
make one version per store. New store: copy a `brands/` folder, edit brand.json (store_url must be a Shopify store:
`/products.json` works), put logos in its assets, add a line in `library/LESSONS.md`.

## 0. Start of every task (the learning loop, read side)
```bash
SK=<this folder>; export BRAND=kicksor|srsneakers WORK=<scratch dir>/$BRAND
export TG_TOKEN=<from the user> TG_CHAT=<from the user>          # never write them into files
bash $SK/setup.sh                                                 # once per container
cat $SK/library/LESSONS.md                                        # ALWAYS: rules learned from the user
python3 -I $SK/scripts/learn.py find <author or format or link>   # was this (or something like it) made before?
python3 -I $SK/scripts/learn.py last 8
```
If a past post matches, open its record (`learn.py show <id>`) and its recipe/spec in `library/recipes/` and start
from it: same layout choices, same fixes, and NOT the same products (pick fresh ones unless asked). If the reference
was already made for the other store, say so and keep the two versions different.

## 1. Get the reference
- TikTok post (photos or video): `python3 -I $SK/scripts/fetch_post.py <link> $WORK/dlN` → imgN.jpg or v.mp4 + fr/,
  music.mp3, info.json, sheet.jpg.
- TikTok profile ("dir ga3 les posts li hna"): `python3 -I $SK/scripts/fetch_profile.py <@user|link> $WORK/prof/p`
  (latest ~7 posts only; tell the user, ask for links to older ones).
- YouTube / other video: `python3 -I $SK/scripts/fetch_video.py <link> $WORK/yt [sheet_every_s]` → v.*, info.json
  (width/height), sheet.jpg with second labels. Pick moments from the sheet; skip sponsor slides.
- Music from a TikTok link the user gives for a video: fetch_post.py on that link, use its music.mp3.
Look at sheet.jpg and note: format, text, emoji/stickers, layout, sound, slide count.

## 2. Pick products (real ones only)
```python
import sys; sys.path.insert(0, "$SK/scripts"); from picks import *
cat = catalog()                       # cached in WORK/catalog.json; refresh=True after the store changes
ks = boots(cat, ["mercurial"])        # title keywords; excludes TF/IC/kids. price="94.99" to filter exact price
ks = by_colour(cat, ks, "blue")       # rough; ALWAYS check:
contact_sheet(cat, ks, "$WORK/cs.jpg")  # look at it, hand-pick, remove turf/indoor/white strays
ks = diverse(cat, ks, 8)              # visually different picks
handles(cat, ks)                      # put HANDLES (not indexes) in specs/records: indexes change; prod(cat, h) reads both
```
Cutouts `cut(p, j)` (rembg, cached), toe-up `vertical(p)`, place with `fit` + `paste_c`, captions `tt_text`,
emoji `emoji("1f525", size)`, brand logo `logo(cv, cx, cy, w, light=False, kind="logo"|"mark"|"badge")`,
fonts `inter("Black", 80)`, `var_font("Montserrat"|"Jost", size, weight)`, and in assets/: Anton (condensed titles), Poppins SemiBold/Bold/LightItalic, TikTokSans.
Languages: every on-slide text and the caption can be any language (colour_post.py takes `title`, `wallet`, `store_text`).

## 3. Build: ready templates (spec-driven; examples of each spec in library/recipes/specs/)
| Format | Script | When |
|---|---|---|
| Brand / series grid ("ADIDAS BOOTS", "BEST BLACK CLEATS") | `scripts/grid_post.py spec.json` | slides = series logo header + 2/3-col grid with name + price, store slide "LINK IN BIO 🤫" |
| "<COLOUR> BOOTS" (title + silhouette, adidas 2×4, Nike 2×4, wallet meme, store grid) | `scripts/colour_post.py spec.json` | |
| Emoji tier ranking (4 tiers × 6 toe-up boots) | `library/recipes/ranking.py` | |
| Meme faces + boot & soleplate pairs | `library/recipes/meme_pairs.py` | |
| "Top 5 Jerseys You Need" | `scripts/jerseys_post.py spec.json` | shirts: Kicksor only |
| Unboxing / product video + end card + music | `scripts/unboxing.py spec.json` | keeps the reference's dimensions |
| Trend videos (dear santa, full price, who's that, it's time, POV) | `scripts/trends.py [size]` | silent: user adds the trend sound |
| Video with animated lyric text over a rebuilt background | `video.overlay_from_reference` | |
| Pack carousel (cover + per pack: side, sole, top, angle) | `library/recipes/p0023/build2.py` | "VAPOR 17 packs" |
| Meme quotes over a 3×2 grid ("I don't like Pink 🤡") | `library/recipes/p0025/build4.py` | |
| Timeline (3×6 cover + slides of 3 with "\| name · price") | `library/recipes/p0026/build5.py` | |
| Video: swap products inside a static background, keep animated text + sound | `library/recipes/p0022/build1.py` | Christmas tree |
| Anything else | write `$WORK/buildN.py` from the helpers | then save it as a recipe (step 7) |

Rules (details and more in LESSONS.md):
- Keep the reference's layout, colours, emoji and silhouettes; replace products, prices, store parts, logo.
- Stickers / memes: never drawn or AI-generated. Same one from the web, or cut from the reference (`sticker.py`).
- Videos keep their own dimensions (landscape stays landscape).
- Store slide: `node $SK/scripts/shoot.js <store_url> $WORK/shots /search?q=elite\&type=product` (real screenshot).
- The competitor's name/logo never stays; the brand's goes in its place.

## 4. AI video (only when asked; Canva connector)
`get-video-production-guide` → upload the real product photo (`upload-asset-from-url`, product reference) →
`create-video`. Engine heads-up for non-H3 Max engines must be shown word for word and approved again. If the user
picks the other model, use guide `generic` with h3max (≤15 s, 768p). Then run unboxing.py on the clip for caption,
music and end card. Tell the user to turn on TikTok's AI-generated label.

## 5. Check
`python3 -I $SK/scripts/preview.py <outdir> <out.jpg>` (or unboxing prev.jpg) and LOOK at it: text over boots,
cut-off soles, wrong colours, turf boots, the competitor's logo, prices.

## 6. Deliver
`python3 -I $SK/scripts/send.py <outdir> <music.mp3|-> "<sound>" "<BRAND n/N — name>" "<caption + hashtags + domain>"`
(album → same files as documents → sound → caption). Videos: put the mp4 in the out dir.

## 7. Learn (after EVERY delivery, write side) — never skip
```bash
P=$(python3 -I $SK/scripts/learn.py add --brand $BRAND --ref "<link>" --author "<user>" --format <format> \
     --title "<what it is>" --slides N --products "<handle1,handle2,...>" --sound "<sound>" --caption "<caption>" \
     --recipe $WORK/buildN.py --spec $WORK/specN.json --notes "<what changed, what could not match, tricks>")
```
- When the user reacts ("zwin", "khewarti", a correction): `learn.py feedback $P "<their words>" --good|--bad`, and
  if it is a rule for the future: `learn.py lesson "<rule>"` (e.g. after "khewarti ab3ad": keep original dimensions).
- A new trick or failure fix (a blocked site, a better cutout, a layout that worked): `learn.py lesson "..." --section "Building"`.
- A new reusable format: make it a spec-driven script in `scripts/` (or `library/recipes/`), document it in the table.
- Then persist (the container is temporary):
```bash
cd <repo root> && git add .claude/skills && git commit -qm "store-tiktok: learn from $P" && git push -q origin HEAD
```
Never commit tokens, downloads or rendered media (only code, specs, notes).

## 8. Tell the user (Darija)
Per post: what it became, which real boots + prices, which sound to pick, what could not match. Say that the
skill saved the post and what it learned, in one line.
