---
name: kicksor-tiktok-post
description: Recreate a TikTok post (photo carousel or video) for the KICKSOR store (kicksor.com) using real Kicksor products and prices, then deliver it to Telegram. Use when the user sends TikTok links and asks for posts for KICKSOR. Args - TikTok link(s), optionally a Telegram bot token and chat id.
---

# KICKSOR TikTok post

Same workflow as the SR Sneakers posts, but every product, price, screenshot and link comes from **kicksor.com**.
Reply to the user in Moroccan Darija.

## 1. Get the reference post
- `curl -sL "https://www.tikwm.com/api/?url=<tiktok link>"` → `data.images[]` (photo post) or `data.play` (video), `data.music`, `data.title`.
- yt-dlp does not handle photo posts; use tikwm. Save each post in its own empty folder.
- Look at every slide (make a contact sheet) and note: layout, text, stickers, sound.

## 2. Get Kicksor products
- `https://kicksor.com/products.json?limit=250&page=1..5` (≈750 products).
- Keep `product_type == "Football Boots"` (there are also "Football Shirts" and "Goalkeeper Gloves").
- Fields: title, handle, `variants[0].price`, `variants[0].compare_at_price`, `images[].src` (append `?width=` to resize).
- Most boots are €94,99; compare-at prices are real (e.g. €259 → €94,99), so any "% OFF" claim must be computed from them.
- Pick by model keyword (mercurial, phantom, predator, f50, tiempo, puma ultra) or by colour (classify thumbnails by hue), keep picks visually diverse, and check them on a contact sheet before building.

## 3. Rebuild the post
- Cut boots out with rembg `new_session("isnet-general-use")`; threshold alpha (<110 → 0) and crop to bbox. Cache cutouts.
- Keep the reference's layout, colours, fonts style, emoji tiles and silhouettes; replace only the products / store parts.
- **Stickers and memes are never drawn or generated.** Use the same sticker from the web (Noto emoji `https://fonts.gstatic.com/s/e/notoemoji/latest/<code>/512.png`, Apple emoji from em-content.zobj.net, KYM, Wikimedia logos), or cut it cleanly out of the reference itself.
- Store slides: real Playwright screenshot of kicksor.com (e.g. `/search?q=elite&type=product`, viewport 820 wide, scale 2, close popups), with the reference's overlay text (e.g. "The shop you need 💆‍♂️🔥", "LINK IN BIO 🤫").
- Video posts: rebuild the background, keep animated lyric text by copying it frame by frame from the original, keep the original audio.

## 4. Deliver to Telegram
- `sendMediaGroup` as photos (first item captioned "KICKSOR n/3 — <post name>"), then the same files as documents (uncompressed), `sendAudio` with the original sound, and `sendMessage` with the caption + hashtags + `kicksor.com`.
- Send untrusted values with `--form-string`. Bot token and chat id come from the user's message (same bot as SR Sneakers).

## 5. Tell the user (Darija)
What each slide became, which real boots/prices were used, which sound to pick in TikTok, and anything that could not be matched.
