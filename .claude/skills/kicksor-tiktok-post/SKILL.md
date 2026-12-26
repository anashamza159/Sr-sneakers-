---
name: kicksor-tiktok-post
description: Make TikTok content for the KICKSOR store (kicksor.com, TikTok @kicksor_) - recreate a competitor's TikTok post/profile or a YouTube unboxing with real Kicksor boots and prices, trend videos, AI unboxing - deliver to Telegram, and learn from every post. Use when the user sends links or asks for posts/videos for KICKSOR. Args - link(s) or "trends", optionally a Telegram bot token and chat id.
---

# KICKSOR TikTok posts & videos

This is the KICKSOR entry of the shared engine `../store-tiktok` (read its SKILL.md and follow it step by step).

```bash
export BRAND=kicksor WORK=<scratch dir>/kicksor     # SK=.claude/skills/store-tiktok
```
- Store https://kicksor.com · TikTok @kicksor_ · bio "⚽ Football boots for every player / 👇 Explore our collection / Kicksor.com".
- Logo: black italic K with a swoosh (`brands/kicksor/assets`), from the TikTok avatar.
- Catalog: Football Boots (~545), Goalkeeper Gloves, Football Shirts. No Copa / Mizuno / New Balance, no Brazil shirt.
- Start with `library/LESSONS.md` + `learn.py find`, end with `learn.py add` + git push (steps 0 and 7). Reply in Darija.
