"""Colour column carousel (KICKSOR's own 110k-view post): each slide = solid colour column with the jumping silhouette on the
left, 2x4 boots of that colour on white, black divider lines. No text, no prices, no store slide.

usage: BRAND=kicksor WORK=... python3 colour_column.py spec.json
spec = {"ref": "<dl dir of the reference, img0.jpg has the black silhouette>", "out": "<out dir>",
        "slides": [{"name": "RED", "c": [237,28,36], "sil": "black|white", "divider": false, "boots": [8 handles or [handle, image index]]}]}
Reference 1280x1262, drawn at 1.5x. "divider": black line after the column (needed for a white column)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from picks import *
S = 1.5; W, H = int(1280 * S), int(1262 * S); COL = int(400 * S)
LINES = [(312, 322), (638, 648), (960, 970)]; ROWS = [(0, 312), (323, 638), (649, 960), (971, 1262)]; CX = (620, 1060)

def sil_mask(ref):
    a = Image.open(f"{ref}/img0.jpg").convert("L").crop((100, 0, 330, 285)); a = a.resize((int(a.width * S), int(a.height * S)), Image.LANCZOS)
    return a.point(lambda v: 255 if v < 45 else 0 if v > 85 else int((85 - v) * 255 / 40))   # magenta column = 105 in grey

if __name__ == "__main__":
    J = json.load(open(sys.argv[1])); O = os.path.join(WORK, J["out"]); os.makedirs(O, exist_ok=True); cat = catalog(); m = sil_mask(J["ref"])
    for n, s in enumerate(J["slides"], 1):
        assert len(s["boots"]) == 8, s["name"]
        cv = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(cv); d.rectangle((0, 0, COL - 1, H), fill=tuple(s["c"]))
        cv.paste(Image.new("RGB", m.size, s.get("sil", "black")), (int(100 * S), 0), m)
        for a, b in LINES: d.rectangle((COL, int(a * S), W, int(b * S)), fill="black")
        if s.get("divider"): d.rectangle((COL - int(10 * S), 0, COL, H), fill="black")
        for i, b in enumerate(s["boots"]):
            h, j = b if isinstance(b, list) else (b, 0); r, c = divmod(i, 2)
            paste_c(cv, fit(cut(prod(cat, h), j), int(394 * S), int(215 * S)), CX[c] * S, sum(ROWS[r]) / 2 * S, shadow=0)
        cv.save(f"{O}/slide{n}.jpg", quality=95); print(s["name"], [prod(cat, b[0] if isinstance(b, list) else b)["price"] for b in s["boots"]])
