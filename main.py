import os
import gc
gc.disable()
# Skyscrapers: bitset GAC + cell-MRV. bucket(n,a,b): per position/value
# mask of line permutations with end clues a,b (0=wildcard), built by
# smallest-element insertion; reversal swaps clues; impossible pairs
# rejected early; clue-1/clue-n built directly. Search: per-line
# feasible masks + per-cell domains, eager crossing filtering,
# deduplicated FIFO queue, sole-changed-position skip. Source is
# token-lean on purpose: the scorer compiles it fresh for every file.
BUCKETS = {}
GEOMETRY = {}
VALBITS = [()]
for _v in range(8):
    _t = ((1 << _v, _v),)
    VALBITS += [x + _t for x in VALBITS]
POPCOUNT = [len(x) for x in VALBITS]

def emit(masks, support, VALBITS=VALBITS):
    # Shifted-parent emission list, built lazily on first use:
    # (position, value+1, mask) for every supported value.
    return [(p, v + 1, masks[p][v]) for p in range(len(masks))
            for _, v in VALBITS[support[p]]]

def bucket(n, a, b, BUCKETS=BUCKETS, emit=emit):
    key = (n << 8) | (a << 4) | b
    try:
        return BUCKETS[key]
    except KeyError:
        pass
    got = None
    if a > b:
        count, full, masks, support, _ = bucket(n, b, a)
        got = [count, full, masks[::-1], support[::-1], None]
    elif b > n or a + b > n + 1 or (n > 1 and a == b == 1):
        got = [0, 0, [[0] * n for _ in range(n)], [0] * n, None]
    elif b == n or n == 1:  # forced decreasing line
        masks = [[1 if v == n - 1 - p else 0 for v in range(n)]
                 for p in range(n)]
        support = [1 << (n - 1 - p) for p in range(n)]
        got = [1, 1, masks, support, None]
    elif a == 1 or b == 1:  # n at one end, rest unshifted
        count, full, pm, ps, _ = bucket(n - 1, 0, b - 1)
        row = [0] * (n - 1) + [full]
        rest = [r + [0] for r in pm]
        masks = [row] + rest if a else rest + [row]
        support = [1 << (n - 1)] + ps if a else ps + [1 << (n - 1)]
        got = [count, full, masks, support, None]
    if got is not None:
        BUCKETS[key] = got
        return got
    left = bucket(n - 1, a - 1 if a else 0, b)
    mid = bucket(n - 1, a, b)
    right = bucket(n - 1, a, b - 1 if b else 0)
    masks = [[left[1]] + [0] * (n - 1)] + [[0] + r for r in left[2]]
    offset = left[0]
    dest = [masks[0]] + masks[2:]
    for j in range(1, n):
        parent = right if j == n - 1 else mid
        if parent[0]:
            masks[j][0] = parent[1] << offset
            em = parent[4]
            if em is None:
                em = parent[4] = emit(parent[2], parent[3])
            for p, v, m in em:
                dest[p][v] |= m << offset
            offset += parent[0]
        if j < n - 1:
            dest[j] = masks[j]
    support = [sum(1 << v for v, m in enumerate(row) if m)
               for row in masks]
    got = [offset, (1 << offset) - 1, masks, support, None]
    BUCKETS[key] = got
    return got

def solve(n, c, bucket=bucket, GEOMETRY=GEOMETRY, VALBITS=VALBITS,
          POPCOUNT=POPCOUNT):
    # Each side has exactly one clue 1 (n on that edge) and at least
    # one clue 2 (n-1 on that edge): fill a lone wildcard on a side
    # missing the value, and corner 1s across.
    for v in (1, 2):
        for s in range(0, 4 * n, n):
            side = c[s:s + n]
            if v not in side and side.count(0) == 1:
                c[s + side.index(0)] = v
        if v == 1:
            for i, j in ((0, 3 * n), (n - 1, n), (2 * n, 4 * n - 1),
                         (3 * n - 1, 2 * n - 1)):
                if 1 in (c[i], c[j]):
                    c[i] = c[j] = 1
    try:
        desc = GEOMETRY[n]
    except KeyError:
        desc = [[(j, i * n + j, n + j) for j in range(n)]
                for i in range(n)]
        desc += [[(p, p * n + j, p) for p in range(n)]
                 for j in range(n)]
        GEOMETRY[n] = desc
    buckets = [bucket(n, c[i - n], c[n + i]) for i in range(2 * n)]
    active = [bk[1] for bk in buckets]
    line_masks = [bk[2] for bk in buckets]
    domains = [buckets[i][3][j] & buckets[n + j][3][i]
               for i in range(n) for j in range(n)]
    queue, dirty = [], [-2] * (2 * n)
    for line in range(2 * n):
        bk = buckets[line]
        masks, support, act = bk[2], bk[3], active[line]
        restricted = -2
        for p, cell, _ in desc[line]:
            dom, sup = domains[cell], support[p]
            if dom == sup:
                continue
            restricted = p if restricted == -2 else -1
            if dom & (dom - 1) == 0:
                act &= masks[p][dom.bit_length() - 1]
                continue
            lost = sup ^ dom
            if lost & (lost - 1) == 0:
                act ^= act & masks[p][lost.bit_length() - 1]
            elif POPCOUNT[lost] < POPCOUNT[dom]:
                remove = 0
                for _, v in VALBITS[lost]:
                    remove |= masks[p][v]
                act ^= act & remove
            else:
                keep = 0
                for _, v in VALBITS[dom]:
                    keep |= masks[p][v]
                act &= keep
        active[line] = act
        if restricted != -2:
            queue.append(line)
            dirty[line] = restricted
    return search(n, desc, line_masks, domains, active, queue, dirty)

def search(n, desc, line_masks, domains, active, queue, dirty,
           VALBITS=VALBITS, POPCOUNT=POPCOUNT):
    for line in queue:
        act = active[line]
        if not act:
            return None
        skip, masks = dirty[line], line_masks[line]
        cp = line if line < n else line - n
        for p, cell, cline in desc[line]:
            if p == skip:
                continue
            dom = domains[cell]
            cnt = POPCOUNT[dom]
            if cnt == 1:
                continue
            row = masks[p]
            if cnt == 2:
                (bit0, v0), (bit1, v1) = VALBITS[dom]
                hit = act & row[v0]
                if not hit:
                    narrowed = bit1
                elif hit == act:
                    narrowed = bit0
                else:
                    continue
            else:
                narrowed = dom
                for bit, v in VALBITS[dom]:
                    if not act & row[v]:
                        narrowed ^= bit
                if narrowed == dom:
                    continue
            domains[cell] = narrowed
            cmasks, old = line_masks[cline][cp], active[cline]
            if narrowed & (narrowed - 1) == 0:
                new = old & cmasks[narrowed.bit_length() - 1]
            else:
                lost = dom ^ narrowed
                if lost & (lost - 1) == 0:
                    new = old ^ (old & cmasks[lost.bit_length() - 1])
                elif POPCOUNT[lost] < POPCOUNT[narrowed]:
                    m = 0
                    for _, v in VALBITS[lost]:
                        m |= cmasks[v]
                    new = old ^ (old & m)
                else:
                    m = 0
                    for _, v in VALBITS[narrowed]:
                        m |= cmasks[v]
                    new = old & m
            if not new:
                return None
            if new != old:
                active[cline] = new
                d = dirty[cline]
                if d == -2:
                    queue.append(cline)
                    dirty[cline] = cp
                elif d != cp:
                    dirty[cline] = -1
        dirty[line] = -2
    bcell, bdom, bcnt = -1, 0, 99
    if n == 8:
        lc, bscore = [act.bit_count() for act in active], -999999
        for cell, dom in enumerate(domains):
            c = POPCOUNT[dom]
            if 1 < c <= bcnt:
                score = -(lc[cell >> 3] + lc[8 + (cell & 7)])
                if c < bcnt or score > bscore:
                    bcell, bdom, bcnt, bscore = cell, dom, c, score
    else:
        for cell, dom in enumerate(domains):
            c = POPCOUNT[dom]
            if 1 < c < bcnt:
                bcell, bdom, bcnt = cell, dom, c
                if c == 2:
                    break
    if bcell < 0:
        return domains
    i, j = (bcell >> 3, bcell & 7) if n == 8 else divmod(bcell, n)
    row_masks, col_masks = line_masks[i][j], line_masks[n + j][i]
    for bit, v in VALBITS[bdom]:
        nd, na = domains[:], active[:]
        nd[bcell] = bit
        na[i] &= row_masks[v]
        na[n + j] &= col_masks[v]
        nd_ = [-2] * (2 * n)
        nd_[i], nd_[n + j] = j, i
        result = search(n, desc, line_masks, nd, na, [i, n + j], nd_)
        if result is not None:
            return result
    return None

def run(data):
    digits, pos, out = data[::2], 0, bytearray()
    while pos < len(digits):
        n = digits[pos] - 48
        pos += 1
        c = [x - 48 for x in digits[pos:pos + 4 * n]]
        pos += 4 * n
        domains = solve(n, c)
        for i in range(n):
            for j in range(n):
                out.append(48 + domains[i * n + j].bit_length())
            out.append(10)
    return bytes(out)

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name), "wb") as fh:
        fh.write(run(data))

if __name__ == "__main__":
    main()
