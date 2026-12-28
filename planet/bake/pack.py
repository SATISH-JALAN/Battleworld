"""Turns the baker's raw maps into web textures. Usage: pack.py WIDTH RAWDIR OUTDIR"""
import sys,cv2,numpy as np
from pathlib import Path
W=int(sys.argv[1]);raw=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)
def load(n,c):
    a=np.fromfile(raw/f"{n}.raw",np.uint8)
    return a.reshape(W//2,W,c)[:,:,::-1] if c==3 else a.reshape(W//2,W)
J=lambda q,s444:[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444 if s444 else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420]
for size in(4096,2048):
    if size>W: continue
    for n,q,s in(("color",84,0),("relief",82,1),("masks",80,1),("lights",82,0)):
        a=load(n,3)
        if size!=W:a=cv2.resize(a,(size,size//2),interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(out/f"{n}_{size//1024}k.jpg"),a,J(q,s))
cv2.imwrite(str(out/"ids.png"),cv2.resize(load("ids",1),(2048,1024),interpolation=cv2.INTER_NEAREST),[cv2.IMWRITE_PNG_COMPRESSION,9])
