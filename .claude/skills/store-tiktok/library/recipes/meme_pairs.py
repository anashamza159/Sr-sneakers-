"""Recipe: meme faces + boot and soleplate (dreamcleats 'shocked face vs happy face', 5 slides 2160x3240).
Top half: shocked face (kept from the reference) + boot side + sole; bottom half: happy face + another colourway.
The original compared a new remake with the OG classic; stores without retro boots use two colourways of one model.
Faces are cut from the reference (never drawn). The divider line is redrawn from rows that are dark across the width.
usage: BRAND=kicksor WORK=... python3 -I meme_pairs.py <ref_dir img0..img4> <out_dir> '<pairs json>'
pairs json: [[[554,0,3],[710,0,3]], [[388,2],[515,3]], ...]  [index, side_photo, sole_photo] or [index, photo_with_side_and_sole]
(many store galleries have a photo with the boot above its sole, often index 2 or 3: check a gallery sheet first)."""
import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
D, O, PAIRS = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]); os.makedirs(O, exist_ok=True); cat = catalog()
for i, pair in enumerate(PAIRS):
    cv = Image.open(f"{D}/img{i}.jpg").convert("RGB"); d = ImageDraw.Draw(cv)
    a = np.array(cv.convert("L")); r = np.where((a < 80).mean(1) > .9)[0]; ly0, ly1 = (r.min(), r.max()) if len(r) else (1581, 1619)
    for half, spec in enumerate(pair):
        y0, y1 = (0, ly0 - 1) if half == 0 else (ly1 + 1, cv.height); d.rectangle((880, y0, cv.width, y1), fill="white")
        cx, cy = 1500, (y0 + y1) // 2
        if len(spec) == 2: paste_c(cv, fit(cut(cat[spec[0]], spec[1]), 1080, 1000), cx, cy, shadow=0)
        else:
            k, s1, s2 = spec
            paste_c(cv, fit(cut(cat[k], s1), 1040, 430), cx, cy - 250, shadow=0); paste_c(cv, fit(cut(cat[k], s2), 1040, 430), cx, cy + 250, shadow=0)
    d.rectangle((0, ly0, cv.width, ly1), fill="black")
    cv.resize((1080, int(1080 * cv.height / cv.width)), Image.LANCZOS).save(f"{O}/slide{i + 1}.jpg", quality=95)
print("ok", O)
