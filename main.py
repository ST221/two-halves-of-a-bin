"""Exact bin packing, a batch a run: /input/<id>.in -> /output/<id>.out, the fewest bins a line.

An instance whose total fills its bins to the last unit is settled by exact(): the bin of the
heaviest item left must hit the capacity exactly, and all sums of two items are in a set, so
three or four partners cost one or two loops. Every other instance gets a greedy packing and
lower bounds, and search() closes what gap is left.
"""
import os


class Long(Exception):
    """too many ways to list"""


MANY = 100
ALL = 800
DEEP = 6000


class Dead(set):
    """item lists known to fail; seen: ways listed so far"""
    seen = calls = 0


def count(dead, ways):
    dead.seen += len(ways)
    if dead.seen > ALL:
        raise Long


def exact(left, C, pairs, dead):
    """Can the items in left (heaviest first) fill bins of C with nothing to spare?"""
    a = left[0]
    r = C - a
    rest = left[1:]
    if not r:
        return not rest or exact(rest, C, pairs, dead)
    if left in dead:
        return False
    low = left[-1]
    if low * 12 < r:
        raise Long
    have = set(rest)
    ways = []
    if r in have:
        ways.append((r,))
    if r >= 2 * low:
        ways += [(b, r - b) for b in have if r - b <= b and r - b in have]
    if r >= 3 * low:
        some = sorted(have, reverse=True)
        for i, b in enumerate(some):
            if b * (r // low) < r:
                break
            t = r - b
            if t < 2 * low:
                continue
            if t <= 2 * b and t in pairs:
                ways += [(b, c, t - c) for c in some[i:] if t - c <= c and t - c in have]
            if len(ways) > MANY:
                raise Long
            if t >= 3 * low:
                for c in some[i:]:
                    if c * (t // low) < t:
                        break
                    u = t - c
                    if u in pairs and u <= 2 * c:
                        ways += [(b, c, d, u - d) for d in some if u - d <= d <= c and u - d in have]
                    if u >= 3 * low:
                        ways += deep((b, c), u, c, some, low, have, pairs, dead)
    count(dead, ways)
    for way in ways:
        now = list(rest)
        try:
            for x in way:
                now.remove(x)
        except ValueError:
            continue
        if not now or exact(tuple(now), C, pairs, dead):
            return True
    dead.add(left)
    return False


def deep(head, r, top, some, low, have, pairs, dead):
    """All ways to go on from head with three or more items up to top that add up to r."""
    ways = []
    dead.calls += 1
    if dead.calls > DEEP:
        raise Long
    for d in some:
        if d <= top:
            if d * (r // low) < r:
                break
            u = r - d
            if u in pairs and u <= 2 * d:
                ways += [head + (d, e, u - e) for e in some if u - e <= e <= d and u - e in have]
            if len(ways) > MANY:
                raise Long
            if u >= 3 * low:
                ways += deep(head + (d,), u, d, some, low, have, pairs, dead)
    return ways


def search(left, bins, spare, C, dead):
    """Can the items in left (heaviest first) go into so many bins, spare units left over in all?"""
    if not left:
        return True
    if left in dead:
        return False
    a = left[0]
    rest = left[1:]
    r = C - a
    n = len(rest)
    tail = [0]
    for x in rest[::-1]:
        tail.append(tail[-1] + x)
    tail.reverse()
    ways = []

    def fill(k, room, way, skip, gap):
        # skip: smallest item passed over so far; gap: more room than this at the end and a
        # chosen item could give way to a larger one that was passed over
        while k < n and room - tail[k] <= spare:
            x = rest[k]
            if x <= room:
                fill(k + 1, room - x, way + (x,), skip, min(gap, skip - x))
                skip = x
                k += 1
                while k < n and rest[k] == x:
                    k += 1
            else:
                k += 1
        if k == n and room <= spare and room < gap and room < skip:
            ways.append((room, way))
            if len(ways) > MANY:
                raise Long

    fill(0, r, (), C + 1, C + 1)
    count(dead, ways)
    ways.sort(key=lambda w: (w[0], len(w[1])))
    for room, way in ways:
        now = list(rest)
        for x in way:
            now.remove(x)
        if search(tuple(now), bins - 1, spare - room, C, dead):
            return True
    dead.add(left)
    return False


def plain(left, spare, C, dead):
    """search() without lists, for instances with too many ways: each bin found is followed at once."""
    if not left:
        return True
    if left in dead:
        return False
    rest = left[1:]
    n = len(rest)
    tail = [0]
    for x in rest[::-1]:
        tail.append(tail[-1] + x)
    tail.reverse()

    def fill(k, room, kept, skip, gap):
        while k < n and room - tail[k] <= spare:
            x = rest[k]
            if x <= room:
                if fill(k + 1, room - x, kept, skip, min(gap, skip - x)):
                    return True
                skip = x
                while k < n and rest[k] == x:
                    kept += x,
                    k += 1
            else:
                kept += x,
                k += 1
        return k == n and room <= spare and room < gap and room < skip and plain(kept, spare - room, C, dead)

    if fill(0, C - left[0], (), C + 1, C + 1):
        return True
    dead.add(left)
    return False


def fewest(C, w):
    w.sort(reverse=True)
    total = sum(w)
    low = -(-total // C)
    if low * C == total:
        try:
            fits = exact(tuple(w), C, {a + b for i, a in enumerate(w) for b in w[:i]}, Dead())
        except Long:
            fits = plain(tuple(w), 0, C, set())
        if fits:
            return low
        low += 1
    # first fit and best fit, heaviest first
    best = len(w)
    if low < best:
        rooms = []
        for x in w:
            for i, r in enumerate(rooms):
                if r >= x:
                    rooms[i] = r - x
                    break
            else:
                rooms.append(C - x)
        best = len(rooms)
        if low < best:
            rooms = []
            for x in w:
                i = min([r for r in rooms if r >= x], default=-1)
                if i < 0:
                    rooms.append(C - x)
                else:
                    rooms[rooms.index(i)] = i - x
            best = min(best, len(rooms))
    if low < best:
        # items over C - k go alone, those over C / 2 take one bin each, the rest down to k fill up
        for k in {x for x in w if 2 * x <= C}:
            big = [x for x in w if 2 * x > C]
            mid = [x for x in big if x <= C - k]
            over = sum([x for x in w if k <= x and 2 * x <= C]) + sum(mid) - len(mid) * C
            n = len(big) - (-over // C if over > 0 else 0)
            if n > low:
                low = n
        big = sum([2 * x > C for x in w])
        if big > low:
            low = big
    while low < best:
        try:
            fits = search(tuple(w), low, low * C - total, C, Dead())
        except Long:
            fits = plain(tuple(w), low * C - total, C, set())
        if fits:
            break
        low += 1
    return low


def main():
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    target = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = [f for f in os.listdir(source) if f.endswith('.in')][0]
    with open(source + '/' + name, 'rb') as f:
        lines = f.read().split(b'\n')
    out = []
    for i in range(int(lines[0])):
        out.append(b'%d\n' % fewest(int(lines[2 * i + 1].split()[1]), list(map(int, lines[2 * i + 2].split()))))
    with open(target + '/' + name[:-3] + '.out', 'wb') as f:
        f.write(b''.join(out))


if __name__ == '__main__':
    main()
    os._exit(0)
