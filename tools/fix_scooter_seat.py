"""Scooter seat showed a psychedelic stretched pattern in game.

The GLB has no texture/UV at all: one vcolor primitive, seat vertices are
near-black vertex colour. The pattern appears game-side on that big flat
upward face. Fix on the asset side: split the seat triangles into their own
primitive with a plain dark material and NO COLOR_0, so nothing can tint or
texture-sample them. Idempotent: a second run finds no seat triangles left
in the vcolor primitive and leaves the file unchanged.

Usage: python3 tools/fix_scooter_seat.py [path/to/scooter.glb]
"""
import json, struct, sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "styles/taiwan/lowpoly/vehicles/scooter.glb"
# seat box from tools/vehicles/rides/rides_more.py scooter(): z .06..-.62, top y~.67-.81
BOX = dict(x=0.17, y0=0.62, y1=0.82, z0=-0.65, z1=0.08)
DARK = 0.05  # normalised vertex colour ceiling for the black seat (ivory piping excluded)

def read_glb(path):
    d = open(path, "rb").read()
    assert d[:4] == b"glTF", "not a GLB"
    ln = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + ln])
    off = 20 + ln
    bln = struct.unpack("<I", d[off:off + 4])[0]
    return j, bytearray(d[off + 8:off + 8 + bln])

def write_glb(path, j, bin_):
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    bin_ += b"\0" * (-len(bin_) % 4)
    out = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(bin_))
    out += struct.pack("<I4s", len(js), b"JSON") + js
    out += struct.pack("<I4s", len(bin_), b"BIN\0") + bytes(bin_)
    open(path, "wb").write(out)

def accessor(j, bin_, i):
    a = j["accessors"][i]; bv = j["bufferViews"][a["bufferView"]]
    o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    comp = {5126: "f", 5123: "H", 5125: "I", 5121: "B", 5120: "b"}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    stride = bv.get("byteStride", struct.calcsize(comp) * n)
    vals = [struct.unpack_from("<" + comp * n, bin_, o + k * stride) for k in range(a["count"])]
    if a.get("normalized"):
        mx = {"H": 65535, "B": 255, "b": 127}[comp]
        vals = [tuple(max(-1.0, v / mx) for v in t) for t in vals]
    return vals

def main():
    j, bin_ = read_glb(PATH)
    prim = j["meshes"][0]["primitives"][0]
    if "COLOR_0" not in prim["attributes"]:
        print("already fixed: main primitive has no COLOR_0"); return
    pos = accessor(j, bin_, prim["attributes"]["POSITION"])
    col = accessor(j, bin_, prim["attributes"]["COLOR_0"])
    idx = [t[0] for t in accessor(j, bin_, prim["indices"])]
    def is_seat(v):
        x, y, z = pos[v]
        return (abs(x) < BOX["x"] and BOX["y0"] < y < BOX["y1"]
                and BOX["z0"] < z < BOX["z1"] and max(col[v][:3]) < DARK)
    seat, rest = [], []
    for t in range(0, len(idx), 3):
        tri = idx[t:t + 3]
        (seat if all(is_seat(v) for v in tri) else rest).extend(tri)
    print(f"seat triangles: {len(seat)//3}, rest: {len(rest)//3}")
    if not seat:
        print("no seat triangles found; unchanged"); return
    # append two index buffers; POSITION/NORMAL accessors are shared
    def add_indices(vals):
        off = len(bin_) + (-len(bin_) % 4)
        bin_.extend(b"\0" * (off - len(bin_)))
        bin_.extend(struct.pack("<%dI" % len(vals), *vals))
        j["bufferViews"].append({"buffer": 0, "byteOffset": off, "byteLength": 4 * len(vals)})
        j["accessors"].append({"bufferView": len(j["bufferViews"]) - 1, "componentType": 5125,
                                "count": len(vals), "type": "SCALAR",
                                "min": [min(vals)], "max": [max(vals)]})
        return len(j["accessors"]) - 1
    prim["indices"] = add_indices(rest)
    j["materials"].append({"name": "seat_dark",
                            "pbrMetallicRoughness": {"baseColorFactor": [0.015, 0.015, 0.02, 1.0],
                                                     "roughnessFactor": 0.85, "metallicFactor": 0.0}})
    j["meshes"][0]["primitives"].append({
        "attributes": {k: prim["attributes"][k] for k in ("POSITION", "NORMAL")},
        "indices": add_indices(seat),
        "material": len(j["materials"]) - 1})
    j["buffers"][0]["byteLength"] = len(bin_)
    write_glb(PATH, j, bin_)
    print(f"wrote {PATH}: seat primitive with plain seat_dark material, no COLOR_0")

if __name__ == "__main__":
    main()
