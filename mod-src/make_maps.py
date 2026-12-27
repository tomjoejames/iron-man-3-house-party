"""Prepares the game's six maps so they can all be loaded in one run.
Many pieces of different maps share the same id; every repeated id gets a new, unused one.
usage: make_maps.py folder_with_levels.pak_contents out_folder"""
import os, re, struct, sys
ORDER = ['SantaMonica', 'NewYork', 'China', 'Desert', 'Yellowstone', 'Space']
# fields that hold the id of another record, by record type (-n: counted from the record's end)
LINKS = {50006: (69,), 2: (58, 62), 200000: (90,), 50020: (86,), 11: (-33,)}
BLOCK, EMPTY = 11, 0x80000000      # EMPTY: a group with nothing in it
SHIFT = 1000000     # the game adds this to the ids in aerial_enemy_waypoints.lvc when it loads them
def u32(d, o): return struct.unpack_from('<I', d, o)[0]
def records(d):
    """(start, type, id, end, where the id is) of every record; nested groups give exact lengths"""
    end, out = u32(d, 4), []
    def transform(o):
        v = struct.unpack_from('<9f', d, o)
        return all(x == x and abs(x) < 1e6 and (x == 0 or abs(x) > 1e-12) for x in v) and all(1e-4 < abs(x) < 1e4 for x in v[6:])
    def head(p):
        if p + 56 > len(d) or not 0 < u32(d, p) < 3000000: return 0
        if 1000 < u32(d, p+4) < 3000000 and transform(p+8): return p + 4
        if u32(d, p+4) < 2000 and u32(d, p+8) < 2000 and u32(d, p+12) == 0 and 1000 < u32(d, p+16) < 3000000 and transform(p+20): return p + 16
        return 0
    def boundary(p, e):
        if p == e: return True
        if p + 44 > e + 4: return p + 4 == e and u32(d, p) == 0xffffffff
        x = u32(d, p)
        if x == 0xffffffff: return p + 4 == e or p + 4 >= end - 8
        if x == EMPTY: return boundary(p + 4, e)
        if x >> 31: return 40 < x & 0x7fffffff <= e - p - 4 and head(p+4) > 0
        return head(p) > 0
    def group(p, e):
        while p < e and u32(d, p) != 0xffffffff:
            q = next(q for q in range(p+44, min(e, p+6000) + 1) if boundary(q, e))
            at = head(p); out.append((p, u32(d, p), u32(d, at), q, at))
            while q < e and u32(d, q) == EMPTY: q += 4
            if q < e and u32(d, q) >> 31 and u32(d, q) != 0xffffffff:
                size = u32(d, q) & 0x7fffffff; group(q+4, q+4+size); p = q + 4 + size
            else: p = q
    group(17, end)
    assert len(out) == u32(d, 13), 'record count'
    return out
def links(d, rs):
    """position and value of every field that names another record"""
    for p, t, i, q, at in rs:
        for o in LINKS.get(t, ()):
            o = p + o if o > 0 else q + o
            if o + 4 <= q: yield o, u32(d, o)
def names(d):
    """the list of names behind the records, which the records refer to by number"""
    o = u32(d, 4); out, o = [None] * u32(d, o), o + 4
    for i in range(len(out)):
        size = u32(d, o); out[i] = d[o+4:o+4+size].decode('latin1').lower(); o += 4 + size
    return out
# models that are caves, tunnels and halls, loose pieces that make one of an open block, and sounds that are only heard in one
ROOF = re.compile(r'tunnel|desert_cave_[ab]\.|hangar|stark_factory|stark_building|beach_to_stark|beachb3tobj|underbridge|space_harbor_')
PIECES = {'space_y_tunnel_straight.bdae', 'sequoia_tunnel.bdae'}
SOUNDS = {'ev_sfx_amb_in_hangar', 'ev_sfx_amb_in_traffic_tunnel', 'ev_sfx_amb_in_train_rail_traffic_tunnel', 'ev_sfx_amb_cave'}
def indoors(d, rs):
    """ids of the blocks that are not under the open sky"""
    text, out, block = names(d), set(), 0
    for p, t, i, q, at in rs:
        used = {text[v] for o in range(at + 4, q - 3) if 0 < (v := u32(d, o)) < len(text)}
        if t == BLOCK:
            block = i; model = u32(d, p + 58)
            if model >= len(text) or ROOF.search(text[model]) or used & SOUNDS: out.add(i)
        elif used & PIECES: out.add(block)
    return out
# obstacles that left no way through, or a gap too narrow to use: how far each is moved (along the piece, sideways)
OPEN = {
    'SantaMonica': {0x7f964: (0, -7), 0x7f965: (0, 2), 0x7f966: (0, 8), 0x7f989: (60, 0), 0x7f94d: (60, 0)},   # rows of tanks and a plane across the runway
    'China': {0x18ea2: (0, -20), 0x18ea3: (0, 20)},                    # two huge boats that part too late when flying fast
    'Desert': {0x30e40: (0, 3), 0x30ee1: (0, -4.5), 0x49556: (0, 3.5)},
    'Space': {0xf5451: (0, 7.3), 0xf539a: (0, -4)},                    # a cargo car that drives off too late, and one beside a crate
}
def make_way(name, d):
    """moves them in the map called name (d: its bytes, changed in place)"""
    todo = dict(OPEN.get(name, {}))
    for p, t, i, q, at in records(d):
        if t == 20010 and i in todo:
            x, y = struct.unpack_from('<2f', d, at + 4); dx, dy = todo.pop(i)
            struct.pack_into('<2f', d, at + 4, x + dx, y + dy)
    assert not todo, (name, todo)
    return d
def main(src, dst):
    """The location a run starts in is read from the game's own file, because other tables name its blocks.
    The files written here are for the other five, so they may not share any id with any original map."""
    maps = {n: bytearray(open(f'{src}/aerial_level_{n}.lvc', 'rb').read()) for n in ORDER}
    for n, d in maps.items(): make_way(n, d)
    recs = {n: records(d) for n, d in maps.items()}
    ids = {n: {r[2] for r in rs} for n, rs in recs.items()}
    paths = {r[2] for r in records(open(f'{src}/aerial_enemy_waypoints.lvc', 'rb').read())}
    shifted = {i + SHIFT for i in paths}
    used = paths.union(shifted, *ids.values())
    fresh = (i for i in range(2300000, 3000000) if i not in used)
    named = {n: {v for _, v in links(maps[n], recs[n])} for n in ORDER}
    nowhere = next(fresh); os.makedirs(dst, exist_ok=True); roofs = []
    for k, n in enumerate(ORDER):
        d, rs = maps[n], recs[n]
        others = paths.union(shifted, *(ids[m] | named[m] for m in ORDER if m != n))
        new = {i: next(fresh) for i in sorted(ids[n] & others)}
        changed = 0
        for o, v in list(links(d, rs)):
            # a link to something this map does not have must not find another map's piece
            # (but it may name an enemy path or group, which all maps share)
            to = nowhere if v > 1000 and v not in ids[n] and v not in paths and v in used else new.get(v, v)
            if to != v: struct.pack_into('<I', d, o, to); changed += 1
        for r in rs:                # a block that must be followed by one that does not exist would crash the game
            if r[1] == BLOCK: assert u32(d, r[3] - 33) in (0, *(new.get(i, i) for i in ids[n])), (n, r)
        for r in rs:
            if r[2] in new: struct.pack_into('<I', d, r[4], new[r[2]])
        assert not {r[2] for r in records(d)} & (paths | shifted), n
        for i in sorted(indoors(d, records(d))):        # 255: this id is only ever this block; else only if the run starts in map k
            roofs.append((255, i))
        back = {b: a for a, b in new.items()}
        roofs += [(k, back[i]) for m, i in roofs[:] if i in back]
        open(f'{dst}/map{k}.lvc', 'wb').write(d)
        print(f'{n}: {len(rs)} records, {sum(r[1] == BLOCK for r in rs)} blocks, {len(new)} ids and {changed} links renumbered')
    open(os.path.join(os.path.dirname(dst.rstrip('/')) or '.', 'indoor.txt'), 'w').write(''.join(f'{m} {i}\n' for m, i in roofs))
    print(len(roofs), 'ids of blocks with a roof')
if __name__ == '__main__': main(*sys.argv[1:3])
