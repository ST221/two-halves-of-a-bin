"""Exact bin packing, a batch a run: /input/<id>.in -> /output/<id>.out, the fewest bins a line.

An instance whose total fills its bins to the last unit is settled by exact(): the bin of the
heaviest item left must hit the capacity exactly, and the sums of two items are in a set, so
three or four partners cost one or two loops. Then a best fit packing. Where it uses more bins
than the total asks for, HARD decides: bounds and a search. It is kept as text and compiled when
first needed, because most batches do without it and Python compiles this file on every run.
"""
import os


class Long(Exception):
    """too much work for a search that lists its ways: plain() in HARD takes over"""


class Dead(dict):
    """item lists that failed -> units to spare; seen, calls: work so far; pairs: sums of two"""
    seen = calls = 0
    pairs = None


def exact(left, bins, C, dead):
    """Can the items in left (heaviest first) fill the bins of C with nothing to spare?"""
    if bins < 2:
        return True
    if left in dead:
        return False
    r = C - left[0]
    rest = left[1:]
    if not r:
        return exact(rest, bins - 1, C, dead)
    for way in partners(r, rest, dead):
        now = list(rest)
        try:
            for x in way:
                now.remove(x)
        except ValueError:                  # an item taken twice, or used up before
            continue
        if exact(tuple(now), bins - 1, C, dead):
            return True
        dead.seen += 1
        if dead.seen > 800:
            raise Long
    dead[left] = 0
    return False


def partners(r, rest, dead):
    """The ways to add up to r with items of rest, one after the other."""
    have = dead.have
    low = rest[-1]
    if r in have:
        yield r,
    if low * 12 < r:
        raise Long
    if 2 * low <= r <= 2 * rest[0]:
        for b in rest:
            if r - b <= b and r - b in have:
                yield b, r - b
    if r < 3 * low:
        return
    pairs = dead.pairs
    if not pairs:
        w = dead.items
        pairs = dead.pairs = {a + b for i, a in enumerate(w) for b in w[:i]}

    def more(r, some):
        # three or more of some (heaviest first, no weight twice), the last two by the set of pairs
        for b in [b for b in some if r - b in pairs]:
            u = r - b
            if u <= 2 * b:
                for c in some:
                    if c <= b:
                        if u > 2 * c:
                            break
                        if u - c in have:
                            yield b, c, u - c
        if r >= 4 * low:
            dead.calls += 1
            if dead.calls > 6000:
                raise Long
            k = r // low
            for i, b in enumerate(some):
                if b * k < r:
                    break
                if r - b >= 3 * low:
                    for way in more(r - b, some[i:]):
                        yield b, *way

    yield from more(r, rest if dead.differ else list(dict.fromkeys(rest)))


HARD = '''
def hard(C, w, total, low, best):
    """The fewest bins, from low to best: bounds first, then a search for each number."""
    # items over C / 2 lie apart; those of them that leave room for k or more take in what they
    # can of the items from k up to C / 2, and the rest of these needs bins of its own
    n = i = sum([2 * x > C for x in w])
    over = most = 0
    for k in w[n:]:
        while i and w[i - 1] + k <= C:
            i -= 1
            over += w[i] - C
        over += k
        if over > most:
            most = over
    low = max(low, n - -most // C)
    # no more than C // k items of k or more share a bin
    for i, k in enumerate(w, 1):
        if low * (C // k) < i:
            low = -(-i // (C // k))
    while low < best:
        try:
            fits = search(tuple(w), low, low * C - total, C, Dead())
        except Long:
            fits = plainly(tuple(w), low * C - total, C)
        if fits:
            break
        low += 1
    return low


def search(left, bins, spare, C, dead):
    """Can the items in left (heaviest first) go into so many bins, spare units left over in all?"""
    if bins < 2 or not left:
        return True
    if dead.get(left, -1) >= spare:
        return False
    rest = left[1:]
    n = len(rest)

    def fill(k, room, more, way, skip, gap):
        # more: weight of rest[k:]; skip: smallest item passed over so far; gap: more room than this at the end and a
        # chosen item could give way to a larger one that was passed over
        while k < n and room - more <= spare:
            x = rest[k]
            k += 1
            more -= x
            if x <= room:
                yield from fill(k, room - x, more, way + (x,), skip, min(gap, skip - x))
                skip = x
                while k < n and rest[k] == x:
                    k += 1
                    more -= x
        if k == n and room <= spare and room < gap and room < skip:
            yield room, way

    def go(room, way):
        now = list(rest)
        for x in way:
            now.remove(x)
        return search(tuple(now), bins - 1, spare - room, C, dead)

    share = 2 * spare // bins
    ways = []
    for way in fill(0, C - left[0], bins * C - spare - left[0], (), C + 1, C + 1):
        dead.seen += 1
        if dead.seen > 800:
            raise Long
        if way[0] <= share:                 # tight enough: go on with it at once
            if go(*way):
                return True
        else:
            ways.append(way)
    ways.sort(key=lambda w: (w[0], len(w[1])))
    for way in ways:
        if go(*way):
            return True
    dead[left] = spare
    return False
'''

PLAIN = '''
def plain(left, spare, C, dead):
    """search() without lists, for instances with too many ways: each bin found is followed at once."""
    if not left:
        return True
    if dead.get(left, -1) >= spare:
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
    dead[left] = spare
    return False
'''


def plainly(left, spare, C):
    if 'plain' not in globals():
        exec(PLAIN, globals())
    return plain(left, spare, C, {})


def fewest(C, w):
    w.sort(reverse=True)
    total = sum(w)
    low = -(-total // C)
    if low * C == total:
        dead = Dead()
        dead.items = w
        dead.have = set(w)
        dead.differ = len(dead.have) == len(w)
        try:
            fits = exact(tuple(w), low, C, dead)
        except Long:
            fits = plainly(tuple(w), 0, C)
        if fits:
            return low
        low += 1
    # best fit, heaviest first
    n = 0
    rooms = []                              # tightest first, only those an item can still go into
    for x in w:
        for r in rooms:
            if r >= x:
                rooms.remove(r)
                break
        else:
            n += 1
            r = C
        r -= x
        if r >= w[-1]:
            rooms.append(r)
            rooms.sort()
    if n == low:
        return n
    if 'hard' not in globals():
        exec(HARD, globals())
    return hard(C, w, total, low, n)


if __name__ == '__main__':
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input') + '/'
    name = [f for f in os.listdir(source) if f.endswith('.in')][0]
    with open(source + name, 'rb') as f:
        lines = f.read().split(b'\n')
    out = [b'%d\n' % fewest(int(lines[i].split()[1]), list(map(int, lines[i + 1].split())))
           for i in range(1, 2 * int(lines[0]), 2)]
    with open(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output') + '/' + name[:-3] + '.out', 'wb') as f:
        f.write(b''.join(out))
    os._exit(0)
