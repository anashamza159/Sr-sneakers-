# TikTok skills for SR Sneakers & KICKSOR

| Skill | What |
|---|---|
| `store-tiktok/` | The engine: scripts, fonts, brands (kicksor, srsneakers), and `library/` (every past post + LESSONS learned) |
| `kicksor-tiktok-post/` | `/kicksor-tiktok-post <links>` → engine with BRAND=kicksor |
| `sr-tiktok-post/` | `/sr-tiktok-post <links>` → engine with BRAND=srsneakers |

## Install in another project / session
Tell Claude: "install the skills from https://github.com/anashamza159/Sr-sneakers- (branch ccr-82a3cda6-6d1496)". It runs:
```bash
curl -sL https://raw.githubusercontent.com/anashamza159/Sr-sneakers-/ccr-82a3cda6-6d1496/.claude/skills/store-tiktok/install.sh \
  | bash -s https://github.com/anashamza159/Sr-sneakers- ccr-82a3cda6-6d1496
```
(or clone the repo and copy `.claude/skills/*` into the project's `.claude/skills/`, then `bash .claude/skills/store-tiktok/setup.sh`).
Opening a Claude Code session on this repo itself needs no install: the skills load from `.claude/skills`.

## How it learns
After every delivered post the skill runs `learn.py add` (reference, format, products, sound, recipe, notes), records
the user's feedback (`learn.py feedback`) and new rules (`learn.py lesson`), then commits and pushes. Each new task
starts by reading `library/LESSONS.md` and searching past posts, so it repeats what worked and never what the user
corrected. Telegram token and chat id are given per session, never stored.
