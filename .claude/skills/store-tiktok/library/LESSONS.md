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
- Per-post language requests ('2 b espaniya, 2 b almaniya, 1 English'): translate every text on the slides + the caption; keep a song-lyric video in the song's language (lyrics must match the sound) and map the other languages to the posts that suit them (a reference already written in Spanish -> Spanish). Tell the user the mapping. _(2026-12-29)_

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
- SR's own old posts may be recreated for KICKSOR (other store, other boots) and vice versa; only a same-store repeat needs a new angle. _(2026-12-29)_

## Getting references
- tikwm needs a browser User-Agent (403 otherwise). fetch_post.py does it.
- A TikTok profile's full post list is blocked (tikwm user/posts = Cloudflare, tiktok.com = "Something went wrong").
  The creator embed gives the latest ~7 posts: fetch_profile.py. Tell the user and ask for links to older posts.
- YouTube may answer "Sign in to confirm you're not a bot": retry with another player client (fetch_video.py).
- YouTube videos carry sponsor / end-screen slides: look at the timestamped sheet and skip them.
- Footage from someone else's YouTube channel can get a copyright claim on TikTok: say so and suggest filming their own.
- kicksor.com was redesigned (2026-12-29: 'BUILT FOR THE GAME' hero, new header). Take fresh screenshots each time; the catalog grew to ~800 products. _(2026-12-29)_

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
- Replacing products inside a photo/video background (boots on a tree): rembg mask alone misses dark or patterned parts -> add a colour mask (not needle-green, not beige) touching it; fill with texture shifted from unmasked places of the same region (tree hull vs background), not a blur; place each new boot by the rembg geometry and pick flip/tilt by best IoU. Recipe: library/recipes/<id>/build1.py. _(2026-12-29)_
- Never leave a test or placeholder send line in a delivery command: one album went out with caption 'x' and had to be flagged. Send each post once, with its final caption. _(2026-12-29)_

## AI video (Canva connector)
- get-video-production-guide -> pick the guide (unboxing-faceless for hands-only) -> upload the real product photo with
  upload-asset-from-url and use it as the product reference (subject_kind real) -> create-video.
- For the non-H3 Max engine, give Canva's AI-limit heads-up word for word and wait for a new explicit yes. When the user
  picks another model ("dir xi wa7d khor"), use guide `generic` with engine h3max (15 s max, 768p) and pass
  offered_engine_options ["h3max"].
- Ask for no music in the AI clip; add the user's TikTok sound, caption and end card afterwards with unboxing.py.
- It cannot be guaranteed 100 % real; tell the user to switch on TikTok's "AI-generated content" label.

## Learned from feedback

## Pair shots / soles
- picks.sole_index guesses the soleplate photo (compact convex single piece, photo 2-5); always confirm on a sheet: some listings have a heel-pair shot at index 2-5. For video pairs prefer a hand-checked list. _(2026-12-29)_
- by_colour('red') returns grey/volt boots too: always check the red stack on a sheet (SR good reds: 575, 228, 542, 240, 536, 564). _(2027-01-02)_

## Editing reference images
- When blanking old boots in a reference slide, fill with the median background colour of that slide and check the rectangle does not cut a character's hair or leave a toe sliver; zoom-crop to check. _(2026-12-29)_
- Reference backgrounds are rarely pure white (often 245-251): fill blanked areas with the sampled bg colour and paste cut decor with a mask, never as a rectangle, or the edge shows. _(2026-12-30)_
- To remove a caption over a photo, fill only the stroke pixels (white fill + black outline, dilated) with a small-to-large normalised blur; filling the whole box or shifting texture leaves a visible patch. No cv2 here: scipy.ndimage. _(2026-12-30)_
- Coordinates read off sheet.jpg are scaled (sheet height 700): multiply by img_h/700 before editing, or grid the single image at a known scale first. _(2027-01-02)_

## Video recreation
- For cut-based videos: b/cuts.py style frame-diff on the product area gives the exact cut frames; merge segments under 8 frames (transitions); keep the reference audio by muxing -map 1:a from the original mp4. _(2026-12-29)_

## Sources
- Before building, grep library/posts.jsonl for the post id: SR often reposts our own outputs, and some links were already made (7719993483250896148 = p0003). Say so instead of making a duplicate. _(2027-01-01)_
- Language labels in a list of links ("link1 HADA B SPAIN link2 HADA B FRANCE link3"): a label glued to the next link belongs to THAT link; if unsure, ask or make the doubtful one in both languages. _(2027-01-02)_
