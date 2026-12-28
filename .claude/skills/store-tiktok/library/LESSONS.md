# Lessons (read this at the start of every task)

Rules learned while making posts for SR Sneakers and KICKSOR. Add to it with
`python3 -I scripts/learn.py lesson "..." [--section "..."]` whenever the user corrects something or a trick works,
then commit and push (see SKILL.md, step 7).

## What the user wants (their own words in brackets)
- Reply in Moroccan Darija. Short report per post: what it became, which real boots/prices, which sound, what could not match.
- Stickers and memes are NEVER drawn or generated ("ma tersmhoumch rask… hit gha katkhourhom"). Use the same one from
  the web (Noto / Apple emoji, Know Your Meme, Wikimedia) or cut it cleanly out of the reference.
- Videos keep the reference's own dimensions. A landscape YouTube video stays 16:9 ("khewarti ab3ad ta3 post, maxi
  bdarora tkhalih btol"). Only make it vertical if the user asks.
- When the store is not named (e.g. an unboxing link alone), make one version per store (KICKSOR and SR) — cheap, the
  footage is the same and only the end card changes.
- When several links come with "these for SR / these for KICKSOR", follow the split exactly; if it is ambiguous, the
  user's correction wins ("ta la, 2 zidhom l KICKSOR w 4 dyal SR" = first 2 KICKSOR, last 4 SR).
- "Dir ga3 les posts li hna" + a profile link = recreate every post that can be reached on that profile.
- Delivery always to Telegram: album, the same files as documents (uncompressed), the sound, then the caption.
  Token and chat id come from the user each session (env TG_TOKEN / TG_CHAT); never write them into the skill.
- The user wants posts that look real and premium; realistic AI video is OK when they ask, with TikTok's AI label.

## Products and prices
- Only real store products and prices. Boots are mostly €94,99 (SR also €79,99 / €74,99); KICKSOR shirts €49,99.
  Never invent a % OFF; compare-at prices exist only where the catalog has them.
- Catalog indexes change when the store changes (KICKSOR 554 was the red Predator on 2026-12-23, gloves on 2026-12-26).
  Store products by Shopify HANDLE in specs and learn.py records (`handles(cat, ks)`, `prod(cat, handle)`); index lists
  in old records are only a hint. Always pick from a contact sheet of the current catalog.
- Auto colour ranking is often wrong for pink / yellow / black / white and lets in white boots for "blue": check the
  contact sheet and hand-pick. Turf / indoor boots slip in (lime soleplate, small rubber studs): remove them.
- KICKSOR has no Copa, Mizuno or New Balance boots and no Brazil shirt: drop those pages (or use the closest shirts)
  and say so. SR has no product_type, so boots() filters by title only.
- SR and KICKSOR share many product photos: a post made for both stores will look alike; mention it.
- Both stores mostly share handles: Predator Elite FT FG black/mint = `predator-elite-ft-fg-copia`, red/coral =
  `predator-elite-ft-fg` in KICKSOR and SR. Use the same handle for both stores' end cards.
- When the reference is one of SR's own posts with SR's own boots (GOLD / PINK BOOTS), re-making it as is would be a
  duplicate: change the colour (BLACK / BLUE BOOTS) and tell the user.

## Getting references
- tikwm needs a browser User-Agent (403 otherwise). fetch_post.py does it.
- A TikTok profile's full post list is blocked (tikwm user/posts = Cloudflare, tiktok.com = "Something went wrong").
  The creator embed gives the latest ~7 posts: fetch_profile.py. Tell the user and ask for links to older posts.
- YouTube may answer "Sign in to confirm you're not a bot": retry with another player client (fetch_video.py).
- YouTube videos carry sponsor / end-screen slides: look at the timestamped sheet and skip them.
- Footage from someone else's YouTube channel can get a copyright claim on TikTok: say so and suggest filming their own.

## Building
- Look at a preview (scripts/preview.py, or the unboxing prev.jpg) before every send. Check text never covers the boot.
- Grid posts: keep the reference's header band (series logo) and background colour; products under it with UPPERCASE
  name + real price (grid_post.py). header_end() finds the logo band automatically.
- Detect a divider line by rows dark across >90 % of the width, not by one column (a column can run through a face).
- paste_c shadows must be padded or they get clipped into a visible box (fixed in common.py).
- Background rebuild over removed text/boots: normalized-convolution fill with a large sigma first (tiny den threshold),
  a quadratic/cubic least-squares fit for smooth studio greys, or per-row edge colour interpolation (skip saturated rows).
- rembg isnet-general-use with alpha remap (0 if v<110 else (v-110)*255/100) gives clean boot cutouts; product galleries
  often hold a photo with the boot above its sole (index 2 or 3): great for soleplate slides.
- Captions: TikTokSans white with black stroke (tt_text auto-shrinks). Store labels: Montserrat / Jost like the reference.
- Supplier photos are often mirrored (PREDATOR / HYPERFAST read backwards on predator-elite-ft-fg, -copia, f50-hyperfast-elite-ll-ag-1 image 0): zoom in on the text and mirror them back (packs_post.py index "0m"). _(2026-12-26)_
- White boots on white photos can lose the upper in rembg: check the cutout, try other gallery images or the same boot under another handle (nike-tiempo-13 is 1400 px, nike-tiempo-5 only 155 px). _(2026-12-26)_
- shoot.js: kicksor.com never reaches networkidle, wait for domcontentloaded. _(2026-12-26)_
- When the reference uses campaign photos, do not paste cutouts on gradients (user: looks like photoshop): make AI scenes from the real product photos. Canva generate-image made 1 image then errored (probably the AI allowance); Hugging Face Spaces anonymous quota was exhausted. Free fallback: give the user 5 ready 2x2 layouts + prompts for the Gemini app. scripts/ai_scene.py (spec ai_scenes_packs.json) is written but has NOT produced an image yet: needs HF_TOKEN. _(2026-12-26)_
- Canva generate-image works for AI campaign photos with ONE 2x2 layout of real cutouts as reference (ai_scene.make_input), so one generation = one full slide. It gives one image, then errors (missing jobId) if asked again at once; it worked again after about 2 to 5 min, so generate one, export/build it meanwhile, then retry (do not wait 45 min). Only a thumbnail is returned: for full size, add_image to a holder design and export PNG. Then packs_post.py {"ai": file} adds caption + price (spec packs_2026_ai.json). Free Gemini API keys cannot make images (free-tier limit 0). _(2026-12-26)_
- KICKSOR's own colour column post (silhouette + 2x4 boots, no text) got about 110k views: scripts/colour_column.py makes new parts of it. When the link is the store's own post, make a part 2 with other boots, not a copy. _(2026-12-27)_
- Zoom in on the finished slide: when the lettering reads backwards on a side view, swap the boot (mirroring turns the toe the other way in the grid). Mirrored here: f50-fg-9, predator-elite-ft-fg-l-tech; blurry: nike-tiempo-9; bad cutout: phantom-gx-fg-10. _(2026-12-27)_
- Photo posts end with a store slide even when the reference has none. The user wants it like SR Sneakers' own posts: white page, brand logo, 4x3 boots with name + price in Jost, caption 'no problem 😎' between rows (colour_column.py store_grid, spec key "store"). _(2026-12-28)_

## AI video (Canva connector)
- get-video-production-guide -> pick the guide (unboxing-faceless for hands-only) -> upload the real product photo with
  upload-asset-from-url and use it as the product reference (subject_kind real) -> create-video.
- For the non-H3 Max engine, give Canva's AI-limit heads-up word for word and wait for a new explicit yes. When the user
  picks another model ("dir xi wa7d khor"), use guide `generic` with engine h3max (15 s max, 768p) and pass
  offered_engine_options ["h3max"].
- Ask for no music in the AI clip; add the user's TikTok sound, caption and end card afterwards with unboxing.py.
- It cannot be guaranteed 100 % real; tell the user to switch on TikTok's "AI-generated content" label.

## Learned from feedback
