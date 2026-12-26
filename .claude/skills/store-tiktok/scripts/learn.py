"""The skill's memory: every post made, how it was made, what the user said, and the lessons learned.
Lives in ../library (posts.jsonl, LESSONS.md, recipes/) and is committed + pushed to GitHub after each post,
so a new session or a new container starts with everything learned so far.

usage (python3 -I learn.py ...):
  find <words...>                 search past posts (reference url, author, format, products, notes) before starting one
  show <id>                       full record
  last [n]                        the n latest posts (default 10)
  add --brand kicksor --ref <url> --author <tiktok user> --format <grid|colour|ranking|meme|jerseys|unboxing|ai-video|summer|battle|...>
      --slides 5 --products "554,710" --sound "original sound - x" --caption "..." --recipe <build script path>
      --spec <spec.json path> --notes "what was changed / what could not match"
                                  -> prints the new id; the build script and spec are copied into recipes/<id>/
  feedback <id|last> "<what the user said>" [--good | --bad]
  lesson "<rule learned>" [--section "<heading>"]   adds a rule to LESSONS.md (read it at the start of every task)
  stats"""
import sys, os, json, shutil, argparse, datetime
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library")
POSTS = os.path.join(LIB, "posts.jsonl"); LESSONS = os.path.join(LIB, "LESSONS.md"); REC = os.path.join(LIB, "recipes")
os.makedirs(REC, exist_ok=True)

def load():
    return [json.loads(l) for l in open(POSTS, encoding="utf-8") if l.strip()] if os.path.exists(POSTS) else []
def save(rows):
    with open(POSTS, "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
def short(r):
    fb = " | fb: " + r["feedback"][-1]["text"][:60] if r.get("feedback") else ""
    return f"{r['id']}  {r.get('date','')}  {r.get('brand','')}  {r.get('format','')}  {r.get('author','') or ''}  {r.get('ref','') or ''}  — {r.get('title','')[:60]}{fb}"

def main():
    if len(sys.argv) < 2: print(__doc__); return
    cmd, rest = sys.argv[1], sys.argv[2:]; rows = load()
    if cmd == "find":
        ws = [w.lower() for w in rest]
        hits = [r for r in rows if all(w in json.dumps(r, ensure_ascii=False).lower() for w in ws)]
        print("\n".join(short(r) for r in hits) or "no past post matches")
    elif cmd == "show":
        print(json.dumps(next((r for r in rows if r["id"] == rest[0]), {}), ensure_ascii=False, indent=1))
    elif cmd == "last":
        print("\n".join(short(r) for r in rows[-int(rest[0] if rest else 10):]))
    elif cmd == "add":
        ap = argparse.ArgumentParser()
        for k in ("brand", "ref", "author", "format", "title", "products", "sound", "caption", "recipe", "spec", "notes", "date"): ap.add_argument("--" + k, default="")
        ap.add_argument("--slides", type=int, default=0); a = ap.parse_args(rest)
        n = 1 + max([int(r["id"][1:]) for r in rows if r["id"][1:].isdigit()] or [0]); pid = f"p{n:04d}"
        r = {"id": pid, "date": a.date or datetime.date.today().isoformat(), **{k: v for k, v in vars(a).items() if k not in ("date", "recipe", "spec") and v}}
        if a.products: r["products"] = [x.strip() for x in a.products.split(",") if x.strip()]
        for k in ("recipe", "spec"):
            p = getattr(a, k)
            if p and os.path.exists(p):
                d = os.path.join(REC, pid); os.makedirs(d, exist_ok=True); shutil.copy(p, d); r[k] = f"recipes/{pid}/{os.path.basename(p)}"
        rows.append(r); save(rows); print(pid)
    elif cmd == "feedback":
        pid = rows[-1]["id"] if rest[0] == "last" else rest[0]; good = "--good" in rest; bad = "--bad" in rest
        text = " ".join(x for x in rest[1:] if x not in ("--good", "--bad"))
        for r in rows:
            if r["id"] == pid:
                r.setdefault("feedback", []).append({"date": datetime.date.today().isoformat(), "text": text, **({"verdict": "good"} if good else {"verdict": "bad"} if bad else {})})
        save(rows); print("feedback saved on", pid)
    elif cmd == "lesson":
        sec = "Learned from feedback"
        if "--section" in rest: i = rest.index("--section"); sec = rest[i + 1]; rest = rest[:i] + rest[i + 2:]
        txt = open(LESSONS, encoding="utf-8").read() if os.path.exists(LESSONS) else "# Lessons\n"
        line = f"- {' '.join(rest)} _({datetime.date.today().isoformat()})_\n"
        if f"## {sec}\n" in txt:
            head, tail = txt.split(f"## {sec}\n", 1); nxt = tail.find("\n## ")
            tail = (tail.rstrip("\n") + "\n" + line) if nxt < 0 else (tail[:nxt].rstrip("\n") + "\n" + line + tail[nxt:])
            txt = head + f"## {sec}\n" + tail
        else: txt = txt.rstrip("\n") + f"\n\n## {sec}\n{line}"
        open(LESSONS, "w", encoding="utf-8").write(txt); print("lesson added under", sec)
    elif cmd == "stats":
        from collections import Counter
        print(len(rows), "posts"); print(Counter(r.get("brand") for r in rows)); print(Counter(r.get("format") for r in rows))
    else: print(__doc__)

if __name__ == "__main__": main()
