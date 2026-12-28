"""Lists every mesh in a .glb with its size and data channel range. python scripts/dev/glb.py file.glb"""
import json, struct, sys
import numpy as np

T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
W = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
for path in sys.argv[1:]:
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n]); d = b[28 + n :]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = W[a["type"]]
        return np.frombuffer(d, T[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    print(path)
    for o in j["nodes"]:
        if "mesh" not in o: continue
        for p in j["meshes"][o["mesh"]]["primitives"]:
            P = acc(p["attributes"]["POSITION"]); c = p["attributes"].get("COLOR_0")
            s = f"  {o['name']:16} {len(P):6} pts {P.min(0).round(1)} to {P.max(0).round(1)}"
            if c is not None:
                C = acc(c); s += f"  colour {C.dtype} mean {(C.mean(0) / (65535 if C.dtype == np.uint16 else 255 if C.dtype == np.uint8 else 1)).round(2)}"
            print(s, {k: v for k, v in o.items() if k in ("translation", "rotation", "scale")})
