"""Exact bin packing, a batch a run: /input/<id>.in -> /output/<id>.out, the fewest bins a line.

An instance whose total fills its bins to the last unit is settled by exact(): the bin of the
heaviest item left must hit the capacity exactly, and the sums of two items are in a set, so
three or four partners cost one or two loops. Then a best fit packing. Where it uses more bins
than the total asks for, HARD decides: bounds and a search. It is kept as text and compiled when
first needed, because most batches do without it and Python compiles this file on every run.
"""
import os


Long = OverflowError                        # too much work for a search that lists its ways: plain() takes over


def exact(C, w, bins):
    """Can the items in w (heaviest first) fill the bins of C with nothing to spare?"""
    have = set(w)
    pairs = set()                           # the sums of two items, made when first needed
    dead = set()                            # item lists that failed
    work = 0

    def fill(left, bins):
        nonlocal work
        if bins < 2:
            return True
        if left in dead:
            return False
        r = C - left[0]
        rest = left[1:]
        for way in partners(r, rest) if r else [()]:
            now = list(rest)
            try:
                for x in way:
                    now.remove(x)
            except ValueError:              # an item taken twice, or used up before
                continue
            if fill(tuple(now), bins - 1):
                return True
            work += 8
            if work > 6400:
                raise Long
        dead.add(left)
        return False

    def partners(r, rest):
        # the ways to add up to r with items of rest, one after the other
        low = rest[-1]
        if r in have:
            yield r,
        if low * 12 < r:
            raise Long
        if 2 * low <= r <= 2 * rest[0]:
            for b in rest:
                if r - b <= b and r - b in have:
                    yield b, r - b
        if r >= 3 * low:
            if not pairs:
                pairs.update([a + b for i, a in enumerate(w) for b in w[:i]])
            some = rest if len(have) == len(w) else list(dict.fromkeys(rest))
            yield from more(r, some, [b for b in some if r - b in pairs], rest, low)

    def more(r, some, near, rest, low):
        # three or more of some (heaviest first, no weight twice), the last two by the set of
        # pairs; near: the items that leave the sum of a pair
        nonlocal work
        for b in near:
            u = r - b
            if u <= 2 * b:
                for c in some:
                    if c <= b:
                        if u > 2 * c:
                            break
                        if u - c in have and u - c in rest:
                            yield b, c, u - c
        work += 1
        if work > 6400:
            raise Long
        if r >= 4 * low:
            k = r // low
            for i, b in enumerate(some):
                if b * k < r:
                    break
                t = r - b
                if t >= 3 * low:
                    few = some[i:]
                    near = [c for c in few if t - c in pairs]
                    if near or t >= 4 * low:
                        for way in more(t, few, near, rest, low):
                            yield b, *way

    return fill(tuple(w), bins)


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
            fits = search(tuple(w), low, low * C - total, C, {None: 0})
        except Long:
            fits = plainly(tuple(w), low * C - total, C)
        if fits:
            break
        low += 1
    return low


def search(left, bins, spare, C, dead):
    """Can the items in left (heaviest first) go into so many bins, spare units left over in all?
    dead: item lists that failed -> units to spare"""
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
        dead[None] += 1                     # ways gone through so far
        if dead[None] > 800:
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
        try:
            fits = exact(C, w, low)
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
