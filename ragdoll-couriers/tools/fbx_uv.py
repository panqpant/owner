"""Lists (or fixes) the UV layers in binary FBX files.

Roblox's importer uses the first UV layer in the file. The Blender exports put an empty "UVMap" layer
(every vertex on one point) before the palette UVs ("Float2"), so every face sampled one corner of the
palette: flat magenta/pink in Studio.

    python tools/fbx_uv.py list art/export/Street_Tree.fbx
    python tools/fbx_uv.py fix art/export/import/*.fbx art/export/*.fbx

`fix` moves the palette layer (the one not named "UVMap") first in every mesh that has two, and makes it
TypedIndex 0. It swaps the two neighbouring records in place and shifts their offsets, so the file
keeps its size and nothing outside those records changes.
"""

import struct
import sys
import zlib


def _props(buf, off, count):
    out = []
    for _ in range(count):
        t = chr(buf[off])
        off += 1
        if t in "YCILFD":
            fmt = {"Y": "<h", "C": "<?", "I": "<i", "L": "<q", "F": "<f", "D": "<d"}[t]
            out.append((t, off, struct.unpack_from(fmt, buf, off)[0]))
            off += struct.calcsize(fmt)
        elif t in "fdlib":
            n, enc, clen = struct.unpack_from("<III", buf, off)
            off += 12
            raw = bytes(buf[off : off + clen])
            off += clen
            if enc == 1:
                raw = zlib.decompress(raw)
            fmt = {"f": "f", "d": "d", "l": "q", "i": "i", "b": "?"}[t]
            out.append((t, None, struct.unpack("<%d%s" % (n, fmt), raw)))
        elif t in "SR":
            (n,) = struct.unpack_from("<I", buf, off)
            off += 4
            out.append((t, None, bytes(buf[off : off + n])))
            off += n
        else:
            raise ValueError("unknown FBX property type %r" % t)
    return out


def _nodes(buf, off, end, wide):
    """Yields (name, props, record start, children start, record end) for each node in [off, end)."""
    hdr = "<QQQB" if wide else "<IIIB"
    hsize = struct.calcsize(hdr)
    while off < end:
        node_end, nprops, plen, nlen = struct.unpack_from(hdr, buf, off)
        if node_end == 0:
            break
        name = bytes(buf[off + hsize : off + hsize + nlen]).decode("ascii", "replace")
        poff = off + hsize + nlen
        yield name, _props(buf, poff, nprops), off, poff + plen, node_end
        off = node_end


def _shift(buf, start, end, delta, wide):
    """Adds delta to the stored end offset of every node record in [start, end), children included."""
    fmt = "<Q" if wide else "<I"
    for _, _, rec, children, node_end in list(_nodes(buf, start, end, wide)):
        _shift(buf, children, node_end, delta, wide)
        struct.pack_into(fmt, buf, rec, node_end + delta)


def uv_layers(buf):
    """[(geometry name, [(typed index, offset of that int, layer name, distinct uvs, start, end)])]"""
    (version,) = struct.unpack_from("<I", buf, 23)
    wide = version >= 7500
    result = []
    for name, _, _, cstart, cend in _nodes(buf, 27, len(buf), wide):
        if name != "Objects":
            continue
        for gname, gprops, _, gstart, gend in _nodes(buf, cstart, cend, wide):
            if gname != "Geometry":
                continue
            label = gprops[1][2].split(b"\x00")[0].decode("utf-8", "replace") if len(gprops) > 1 else "?"
            layers = []
            for lname, lprops, rec, lstart, lend in _nodes(buf, gstart, gend, wide):
                if lname != "LayerElementUV":
                    continue
                uvname, uv = "", ()
                for cname, cprops, _, _, _ in _nodes(buf, lstart, lend, wide):
                    if cname == "Name":
                        uvname = cprops[0][2].decode("utf-8", "replace")
                    elif cname == "UV":
                        uv = cprops[0][2]
                pairs = {(round(uv[i], 4), round(uv[i + 1], 4)) for i in range(0, len(uv) - 1, 2)}
                layers.append((lprops[0][2], lprops[0][1], uvname, len(pairs), rec, lend))
            result.append((label, layers))
    return wide, result


def fix(buf):
    """Puts the real UV layer first in every two-layer mesh. Returns how many meshes changed."""
    changed = 0
    while True:
        wide, geoms = uv_layers(buf)
        todo = None
        for _, layers in geoms:
            if len(layers) == 2:
                first, second = layers  # file order
                # the empty one is Blender's "UVMap"; the palette UVs are the other (single-colour meshes have
                # one distinct UV in both, so go by name, not count). Already-fixed files are left alone.
                if first[2] == "UVMap" and second[2] != "UVMap" and first[5] == second[4]:
                    todo = (first, second)
                    break
        if not todo:
            return changed
        (i0, o0, _, _, a0, a1), (i1, o1, _, _, _, b1) = todo
        # TypedIndex: the real layer becomes 0
        struct.pack_into("<i", buf, o0, max(i0, i1))
        struct.pack_into("<i", buf, o1, min(i0, i1))
        # swap the records [a0, a1) and [a1, b1), fixing their absolute end offsets
        _shift(buf, a0, a1, b1 - a1, wide)
        _shift(buf, a1, b1, -(a1 - a0), wide)
        first, second = bytes(buf[a0:a1]), bytes(buf[a1:b1])
        buf[a0 : a0 + len(second)] = second
        buf[a0 + len(second) : b1] = first
        changed += 1


def main():
    mode, paths = sys.argv[1], sys.argv[2:]
    for path in paths:
        buf = bytearray(open(path, "rb").read())
        if mode == "list":
            for label, layers in uv_layers(buf)[1]:
                print(path, label, [(i, n, d) for i, _, n, d, _, _ in layers])
        elif mode == "fix":
            size = len(buf)
            n = fix(buf)
            assert len(buf) == size
            if n:
                open(path, "wb").write(buf)
            print(f"{path}: {n} meshes fixed")


if __name__ == "__main__":
    main()
