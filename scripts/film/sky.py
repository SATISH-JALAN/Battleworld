"""The same late-afternoon sky as the app (scripts/bake/sky.py), larger and with its full brightness kept, turned the way Blender reads a sky picture."""
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
src = (HERE.parent / "bake" / "sky.py").read_text(encoding="utf8").split("\nt = time.time()\nW = ")[0].replace("cache=True", "")
ns = {"__file__": str(HERE.parent / "bake" / "sky.py"), "__name__": "__main__"}
exec(compile(src, "sky", "exec"), ns)
t = time.time()
W = int(sys.argv[1]) if len(sys.argv) > 1 else 8192
img = np.zeros((W // 2, W, 3))
ns["paint"](W, W // 2, ns["SUN"], img)
# the app: column i looks toward azimuth 2 pi i / W - pi, with x = cos, z = sin. Blender: u = atan2(y, -x) / 2 pi + 1/2, and its y is our -z
i = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi  # Blender column's angle b, where y = sin b, -x = cos b
az = np.arctan2(-np.sin(i), -np.cos(i))  # our azimuth: z = -y, x = x
c = ((az + np.pi) / (2 * np.pi) * W).astype(int) % W
img = cv2.GaussianBlur(img[:, c].astype(np.float32), (0, 0), W / 4096 * 0.5)
cv2.imwrite(str(HERE / "raw" / "sky.hdr"), img[:, :, ::-1])
low = cv2.GaussianBlur(cv2.resize(img, (1024, 512), interpolation=cv2.INTER_AREA), (0, 0), 14, borderType=cv2.BORDER_REFLECT)
cv2.imwrite(str(HERE / "raw" / "sky_soft.hdr"), low[:, :, ::-1])
print("sky", W, round(time.time() - t, 1), "s")
