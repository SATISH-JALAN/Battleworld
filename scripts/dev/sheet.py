"""Puts pictures side by side to look at them together: python scripts/dev/sheet.py out.jpg columns a.png b.png ..."""
import sys
from PIL import Image
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
im = [Image.open(f).convert("RGB") for f in files]
w, h = max(i.width for i in im), max(i.height for i in im)
o = Image.new("RGB", (w * min(cols, len(im)), h * -(-len(im) // cols)))
for i, p in enumerate(im):
    o.paste(p, (i % cols * w, i // cols * h))
o.save(out, quality=88)
