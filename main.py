"""Exact bin packing, a batch a run: /input/<id>.in -> /output/<id>.out, the fewest bins a line.

Everything here fills one bin at a time around the heaviest item left; the weights are sorted
with the lightest first. A total that fills its bins to the last unit is settled by exact().
Then first fit gives a number of bins, and SEARCH tries one bin fewer until that fails. SEARCH is
text, compiled when first needed: many batches do without it, and Python compiles this file on
every run.
"""
import os


def fills(items, room, chosen):
    # the ways to fill room to the last unit with items, the lightest first, after the items chosen:
    # two items (at the top only), or three and more. Pairs holds the sums of two items (0 where no
    # bin holds four); used items are still in Have and Pairs, so the caller checks each way
    next(Steps)
    if not chosen and (not Pairs or room in Pairs):
        for x in items:
            if x + x > room:
                break
            if room - x in Have:
                yield x, room - x
    if Pairs:
        i = 0
        for x in items:
            i += 1
            left = room - x
            if left < x + x:
                break
            if left in Pairs:
                for y in items[i:]:
                    if y + y > left:
                        break
                    if left - y in Have:
                        yield x, y, left - y, *chosen
            if left >= x * 3:
                yield from fills(items[i:], left, (x, *chosen))


def exact(items, bins):
    # do the items, bins * C in all, fill the bins? Uses items up
    while bins > 1:
        bins -= 1
        room = C - items.pop()
        if room:
            if room in Have and room in items:
                items.remove(room)          # nothing is lost by taking the one item that fits exactly
            else:
                for way in fills(items, room, ()):
                    rest = items[:]
                    try:
                        for x in way:
                            rest.remove(x)
                    except ValueError:      # an item taken twice, or used up before
                        continue
                    key = *rest,
                    if not (Dead and key in Dead):
                        if bins < 2 or exact(rest, bins):
                            return 1
                        Dead.add(key)
                return
    return 1


SEARCH = '''
def search(items, spare):
    # do the items go into bins with spare units left over in all?
    # Dead: item lists that failed -> units to spare then
    if not items:
        return 1
    if Dead.get(items, -1) >= spare:
        return
    n = len(items) - 1
    least = items[0]

    def fill(i, room, way, most):
        # the bin holds the items at the places way; go on with items[:i], leaving most at the end
        k = room // least
        skipped = C + C                     # the lightest item passed over so far
        while i and k and most >= 0:
            i -= 1
            x = items[i]
            if x <= room and x < skipped:
                if x * k < room - most:
                    return
                if fill(i, room - x, (*way, i), min(most, skipped - x - 1)):
                    return 1
                # without x: what comes now must weigh more than x, and x must not fit in the
                # place of a lighter item, or the two could change places
                most = min(most, room - x - 1)
                skipped = x
        if share < room <= most:
            later.append((room, way))
        elif room <= most:
            return go(room, way)

    def go(room, way):
        rest = [*items]
        for i in way:
            del rest[i]
        return search((*rest,), spare - room)

    # a bin that wastes more than twice its share waits until the others have failed
    share = spare * 6 // (n + 1)
    later = []
    # of the bins with an item as heavy as the heaviest, the one that wastes least may come first
    top = items[n]
    if fill(n, C - top, (n,), spare // -(-items.count(top) // (C // top))):
        return 1
    for one in later:
        if go(*one):
            return 1
    if len(Dead) < 99999:
        Dead[items] = spare
'''


def fewest(capacity, items):
    global C, Pairs, Have, Dead, Steps
    C = capacity
    items.sort()
    total = sum(items)
    low = -(-total // C)
    if total == low * C:
        Pairs = 0
        if items[0] * 4 <= C:
            room = C - items[0]
            some = [x for x in items if x + x <= room]
            Pairs = {x + y for i, x in enumerate(some) for y in some[i:]}
        Have = {*items}
        Dead = set()
        Steps = iter(range(2000))
        try:
            if exact(items[:], low):
                return low
            low += 1
        except RuntimeError:                # the steps ran out: what follows decides
            pass
    # first fit, heaviest first, bin by bin; items[:fit] go beside the heaviest.
    # hard: the items left when a bin first has a real choice, early: the bins before that one
    fit = bins = early = 0
    hard = ()
    while items:
        top = items.pop()
        room = C - top
        n = len(items)
        if fit > n:
            fit = n
        while fit < n and items[fit] <= room:
            fit += 1
        if not hard and fit > 1 and items[0] + items[1] <= room != items[fit - 1]:
            hard = *items, top
            early = bins
        bins += 1
        i = fit
        while i and items[0] <= room:
            i -= 1
            if items[i] <= room:
                room -= items.pop(i)
                fit -= 1
    if hard:
        total = sum(hard)
        while low < bins > early - (-total // C):
            if 'search' not in globals():
                exec(SEARCH, globals())
            Dead = {}
            if not search(hard, (bins - 1 - early) * C - total):
                break
            bins -= 1
    return bins


if __name__ == '__main__':
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input') + '/'
    name = [f for f in os.listdir(source) if f.endswith('.in')][0]
    with open(source + name, 'rb', 0) as f:
        numbers = [*map(int, f.read().split())]
    out = b''
    i = 1
    while i < len(numbers):
        j = i + 2 + numbers[i]
        out += b'%d\n' % fewest(numbers[i + 1], numbers[i + 2:j])
        i = j
    with open(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output') + '/' + name[:-3] + '.out', 'wb', 0) as f:
        f.write(out)
    os._exit(0)
