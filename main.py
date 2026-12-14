import os
import gc
gc.disable()
# Skyscrapers: bitset GAC + cell-MRV. bucket(n,a,b): per position/value
# mask of line permutations with end clues a,b (0=wildcard). Built by
# smallest-element insertion (1 affects a clue only at an edge), so it
# concatenates blocks from (n-1,a-1,b), (n-1,a,b), (n-1,a,b-1) with
# shifted masks; reversal swaps clues; impossible pairs rejected early;
# clue-1/clue-n built directly. Search: per-line feasible masks +
# per-cell domains, eager crossing filtering, smallest-active queue
# (n<8) / lowest-index queue (n=8), sole-changed-position skip.
BUCKETS = {}
GEOMETRY = {}
INF = 1 << 30
VALBITS = [()]
for _v in range(8):
    _t = ((1 << _v, _v),)
    VALBITS += [x + _t for x in VALBITS]
POPCOUNT = [len(x) for x in VALBITS]

def bucket(n, a, b):
    key = (n << 8) | (a << 4) | b
    got = BUCKETS.get(key)
    if got is not None:
        return got
    if a > b:
        count, full, masks, support, _ = bucket(n, b, a)
        masks, support = masks[::-1], support[::-1]
        got = (count, full, masks, support,
               [(p, v, masks[p][v]) for p in range(n)
                for _, v in VALBITS[support[p]]] if n < 8 else [])
        BUCKETS[key] = got
        return got
    if a > n or b > n or (a and b and a + b > n + 1) \
            or (n > 1 and a == b == 1):
        got = (0, 0, [[0] * n for _ in range(n)], [0] * n, [])
        BUCKETS[key] = got
        return got
    if n == 1:
        got = (1, 1, [[1]], [1], [(0, 0, 1)]) if a <= 1 and b <= 1 \
            else (0, 0, [[0]], [0], [])
        BUCKETS[key] = got
        return got
    if b == n:  # forced decreasing line
        masks = [[0] * n for _ in range(n)]
        for p in range(n):
            masks[p][n - 1 - p] = 1
        support = [1 << (n - 1 - p) for p in range(n)]
        got = (1, 1, masks, support,
               [(p, n - 1 - p, 1) for p in range(n)] if n < 8 else [])
        BUCKETS[key] = got
        return got
    if a == 1:  # first is n, rest unshifted
        count, full, pm, ps, _ = bucket(n - 1, 0, b - 1 if b > 1 else 0)
        masks = [[0] * (n - 1) + [full]] + [r + [0] for r in pm]
        support = [1 << (n - 1)] + ps
        got = (count, full, masks, support,
               [(p, v, masks[p][v]) for p in range(n)
                for _, v in VALBITS[support[p]]] if n < 8 else [])
        BUCKETS[key] = got
        return got
    if b == 1:  # a == 0, last is n, rest free
        count, full, pm, ps, _ = bucket(n - 1, 0, 0)
        masks = [r + [0] for r in pm] + [[0] * (n - 1) + [full]]
        support = ps + [1 << (n - 1)]
        got = (count, full, masks, support,
               [(p, v, masks[p][v]) for p in range(n)
                for _, v in VALBITS[support[p]]] if n < 8 else [])
        BUCKETS[key] = got
        return got
    left = bucket(n - 1, a - 1 if a else 0, b)
    mid = bucket(n - 1, a, b)
    right = bucket(n - 1, a, b - 1 if b else 0)
    masks = [[left[1]] + [0] * (n - 1)] + [[0] + r[:] for r in left[2]]
    offset = left[0]
    dest = [masks[0]] + masks[2:]
    for j in range(1, n):
        parent = right if j == n - 1 else mid
        if parent[0]:
            masks[j][0] = parent[1] << offset
            for p, v, m in parent[4]:
                dest[p][v + 1] |= m << offset
            offset += parent[0]
        if j < n - 1:
            dest[j] = masks[j]
    support = []
    for q in range(n):
        s = 1 if (left if q == 0 else right if q == n - 1 else mid)[0] else 0
        if q >= 1:
            s |= left[3][q - 1] << 1
        if mid[0]:
            if q <= n - 3:
                s |= mid[3][q] << 1
            if q >= 2:
                s |= mid[3][q - 1] << 1
        if q <= n - 2:
            s |= right[3][q] << 1
        support.append(s)
    got = (offset, (1 << offset) - 1, masks, support,
           [(p, v, masks[p][v]) for p in range(n)
            for _, v in VALBITS[support[p]]] if n < 8 else [])
    BUCKETS[key] = got
    return got

def geometry(n):
    geo = GEOMETRY.get(n)
    if geo is not None:
        return geo
    desc = [tuple((j, i * n + j, n + j, i) for j in range(n))
            for i in range(n)]
    desc += [tuple((i, i * n + j, i, j) for i in range(n))
             for j in range(n)]
    GEOMETRY[n] = desc
    return desc

def solve(n, top, right, bottom, left):
    # Each side has exactly one clue 1 (where n sits on that edge):
    # fill a lone wildcard on a side with no 1, and corner 1s across.
    for side in (top, right, bottom, left):
        if 1 not in side and side.count(0) == 1:
            side[side.index(0)] = 1
    if top[0] == 1:
        left[0] = 1
    if left[0] == 1:
        top[0] = 1
    if top[-1] == 1:
        right[0] = 1
    if right[0] == 1:
        top[-1] = 1
    if bottom[0] == 1:
        left[-1] = 1
    if left[-1] == 1:
        bottom[0] = 1
    if bottom[-1] == 1:
        right[-1] = 1
    if right[-1] == 1:
        bottom[-1] = 1
    desc = geometry(n)
    buckets = [bucket(n, left[i], right[i]) for i in range(n)]
    buckets += [bucket(n, top[j], bottom[j]) for j in range(n)]
    active = [bk[1] for bk in buckets]
    line_masks = [bk[2] for bk in buckets]
    domains = [buckets[i][3][j] & buckets[n + j][3][i]
               for i in range(n) for j in range(n)]
    small = n < 8
    priority = [INF] * (2 * n)
    dirty = [-2] * (2 * n)
    for line in range(2 * n):
        bk = buckets[line]
        masks, support = bk[2], bk[3]
        act = active[line]
        for p, cell, _, _ in desc[line]:
            dom, sup = domains[cell], support[p]
            if dom == sup:
                continue
            if dom & (dom - 1) == 0:
                act &= masks[p][dom.bit_length() - 1]
                continue
            lost = sup ^ dom
            if POPCOUNT[lost] < POPCOUNT[dom]:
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
        if act != bk[1]:
            priority[line] = act.bit_count() if small else line
            dirty[line] = -1
    return search(n, desc, line_masks, domains, active, priority, dirty)

def search(n, desc, line_masks, domains, active, priority, dirty):
    small = n < 8
    while True:
        size = min(priority)
        if size == INF:
            break
        line = priority.index(size) if small else size
        priority[line] = INF
        act = active[line]
        if not act:
            return None
        skip, masks = dirty[line], line_masks[line]
        for p, cell, cline, cp in desc[line]:
            if p == skip:
                continue
            dom = domains[cell]
            if dom & (dom - 1) == 0:
                continue
            row = masks[p]
            if POPCOUNT[dom] == 2:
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
                if not narrowed:
                    return None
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
                priority[cline] = new.bit_count() if small else cline
                d = dirty[cline]
                dirty[cline] = cp if d == -2 or d == cp else -1
        dirty[line] = -2
    bcell, bdom, bcnt = -1, 0, 99
    if n == 8:
        rs, cs = [0] * 8, [0] * 8
        for cell, dom in enumerate(domains):
            c = POPCOUNT[dom]
            rs[cell >> 3] += c
            cs[cell & 7] += c
        bscore = -1
        for cell, dom in enumerate(domains):
            c = POPCOUNT[dom]
            if 1 < c <= bcnt:
                score = rs[cell >> 3] + cs[cell & 7]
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
        if not na[i] or not na[n + j]:
            continue
        np_ = [INF] * (2 * n)
        nd_ = [-2] * (2 * n)
        np_[i] = na[i].bit_count() if small else i
        nd_[i] = j
        np_[n + j] = na[n + j].bit_count() if small else n + j
        nd_[n + j] = i
        result = search(n, desc, line_masks, nd, na, np_, nd_)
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
        domains = solve(n, c[:n], c[n:2 * n], c[2 * n:3 * n], c[3 * n:])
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
