"""Side-by-side preview of <folder>/slide*.jpg -> <out.jpg> (height arg optional). Look at it before sending."""
import sys, glob
from PIL import Image
fs = sorted(glob.glob(sys.argv[1] + "/slide*.jpg")); h = int(sys.argv[3]) if len(sys.argv) > 3 else 800
ims = [Image.open(f).convert("RGB") for f in fs]; ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
s = Image.new("RGB", (sum(i.width for i in ims) + 10 * len(ims), h), "red"); x = 0
for i in ims: s.paste(i, (x, 0)); x += i.width + 10
s.save(sys.argv[2], quality=85)
