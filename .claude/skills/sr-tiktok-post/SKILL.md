---
name: sr-tiktok-post
description: Make TikTok content for SR Sneakers (srsneakers00.com, TikTok @sr.sneakers.00) - recreate a competitor's TikTok post/profile or a YouTube unboxing with real SR boots and prices, trend videos, AI unboxing - deliver to Telegram, and learn from every post. Use when the user sends links or asks for posts/videos for SR Sneakers. Args - link(s) or "trends", optionally a Telegram bot token and chat id.
---

# SR Sneakers TikTok posts & videos

This is the SR Sneakers entry of the shared engine `../store-tiktok` (read its SKILL.md and follow it step by step).

```bash
export BRAND=srsneakers WORK=<scratch dir>/srsneakers     # SK=.claude/skills/store-tiktok
```
- Store https://srsneakers00.com · TikTok @sr.sneakers.00.
- Logo: the site's wordmark SR.SNEAKERS.00 (Poppins Bold) + round "SR" badge (`brands/srsneakers/assets`).
  If the user sends a real logo image, put it in that folder (logo_dark/light, mark_dark/light, badge) and push.
- Catalog: ~540 products, no product_type (boots filtered by title). Boots mostly €94,99 (some €79,99 / €74,99).
- SR's own old posts (e.g. GOLD / PINK BOOTS) are not recreated as is: change the angle (colour, products) and say so.
- Start with `library/LESSONS.md` + `learn.py find`, end with `learn.py add` + git push (steps 0 and 7). Reply in Darija.
