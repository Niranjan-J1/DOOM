#!/usr/bin/env python3
"""Compare two Doom WADs lump by lump (stdlib only).

Usage: python3 wad_compare.py <wad_a> <wad_b>

The "key" lumps decide whether frames rendered from the two WADs can match:
  PLAYPAL  - the palettes; agent_obs.c turns palette 0 into grayscale
  COLORMAP - the light-level tables the renderer uses to pick palette indices
  E1M1/*   - the 10 lumps that make up the map geometry and things
Exit code 0 = all key lumps identical, 1 = at least one differs or is missing.
"""
import hashlib
import struct
import sys

MAP_LUMPS = ["THINGS", "LINEDEFS", "SIDEDEFS", "VERTEXES", "SEGS",
             "SSECTORS", "NODES", "SECTORS", "REJECT", "BLOCKMAP"]
KEY = ["PLAYPAL", "COLORMAP"] + ["E1M1/" + n for n in MAP_LUMPS]


def read_wad(path):
    """Return (header, {key: sha256}) where map lumps are keyed 'ExMy/NAME'
    and repeated names elsewhere get a '#n' suffix so nothing is overwritten."""
    with open(path, "rb") as f:
        data = f.read()
    magic, count, dir_off = struct.unpack("<4sii", data[:12])
    lumps, seen, current_map, map_left = {}, {}, None, 0
    for i in range(count):
        pos, size, raw = struct.unpack("<ii8s", data[dir_off + 16 * i: dir_off + 16 * i + 16])
        name = raw.rstrip(b"\0").decode("ascii", "replace").upper()
        if map_left and name in MAP_LUMPS:
            key = f"{current_map}/{name}"
            map_left -= 1
        else:
            map_left = 0
            if len(name) == 4 and name[0] == "E" and name[2] == "M":
                current_map, map_left = name, len(MAP_LUMPS)
            n = seen.get(name, 0)
            seen[name] = n + 1
            key = name if n == 0 else f"{name}#{n}"
        lumps[key] = (size, hashlib.sha256(data[pos:pos + size]).hexdigest())
    return magic.decode("ascii", "replace"), lumps


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    (ha, a), (hb, b) = read_wad(sys.argv[1]), read_wad(sys.argv[2])
    print(f"A: {sys.argv[1]}  {ha}  {len(a)} lumps")
    print(f"B: {sys.argv[2]}  {hb}  {len(b)} lumps\n")

    ok = True
    print("Key lumps:")
    for k in KEY:
        if k not in a or k not in b:
            status, ok = "MISSING in " + ("A" if k not in a else "B"), False
        elif a[k] == b[k]:
            status = f"identical ({a[k][0]} bytes)"
        else:
            status, ok = f"DIFFERENT (A {a[k][0]} B, {b[k][0]} bytes)", False
        print(f"  {k:<16} {status}")

    shared = sorted(set(a) & set(b) - set(KEY))
    differ = [k for k in shared if a[k] != b[k]]
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    print(f"\nOther shared lumps: {len(shared)}, differing: {len(differ)}")
    if differ:
        print("  first differing:", ", ".join(differ[:20]))
    print(f"Only in A: {len(only_a)}  e.g. {', '.join(only_a[:12])}")
    print(f"Only in B: {len(only_b)}  e.g. {', '.join(only_b[:12])}")
    print("\nRESULT:", "KEY LUMPS MATCH" if ok else "KEY LUMPS DIFFER")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
