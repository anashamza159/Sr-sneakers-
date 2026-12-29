"""'Baby.. I.. Like.. Your.. Style 😍 (link in bio)': 4 slides of 2x5 boots + one word each, store slide."""
import sys, os, random; sys.path.insert(0, os.environ["SK"] + "/scripts")
from picks import *
O = sys.argv[1]; os.makedirs(O, exist_ok=True); cat = catalog(); W, H = 2156, 3836
groups = [(["f50"], "Baby.."), (["predator"], "I.."), (["mercurial vapor", "vapor 17", "air zoom mercurial vap"], "Like.."), (["phantom", "superfly"], "Your..")]
used = set()
for n, (kw, word) in enumerate(groups):
    ks = [k for k in boots(cat, kw, "94.99") if k not in used and cat[k]["t"].split()[-1].upper() != "AG"]
    random.Random(7 + n).shuffle(ks); ks = diverse(cat, ks[:60], 10); random.Random(3).shuffle(ks); used |= set(ks)
    cv = Image.new("RGB", (W, H), "white")
    for i, k in enumerate(ks):
        r, c = divmod(i, 2); paste_c(cv, fit(cut(cat[k]), 900, 520), (0.25, 0.75)[c] * W, (0.086, 0.27, 0.48, 0.69, 0.886)[r] * H, shadow=0)
    tt_text(cv, word, W // 2, int(0.495 * H), 120, sw=12); cv.save(f"{O}/slide{n + 1}.jpg", quality=93); print(word, [cat[k]["h"] for k in ks])
st = Image.open(sys.argv[2]).convert("RGB"); st = st.resize((1318, int(st.height * 1318 / st.width)), Image.LANCZOS)
st = st.crop((0, 0, 1318, 2346)) if st.height >= 2346 else st
tt_text(st, "Style", 659, 1110, 90, emos=("1f60d",), sw=9); tt_text(st, "(link in bio)", 659, 1215, 80, sw=9); st.save(f"{O}/slide5.jpg", quality=93)
