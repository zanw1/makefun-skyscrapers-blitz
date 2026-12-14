import gc
from os import getenv, listdir, makedirs
gc.disable()
# Skyscrapers: bitset GAC + cell MRV. bucket(n,a,b): per
# position/value mask of line permutations with end clues a,b
# (0=wildcard), built by smallest-element insertion; reversal swaps
# clues; impossible pairs rejected early; clue-1/clue-n built
# directly. Support/emission are derived from masks lazily and
# cached in the bucket record. Propagation: per-line feasible masks
# + per-cell domains, eager crossing filtering by removing lost
# values, deduplicated FIFO queue. Source is token-lean on purpose:
# the scorer compiles it fresh for every file, and compile time is
# roughly a third of net per-file time.
BUCKETS = {}
VALBITS = [()]
for _v in range(8):
    _t = ((1 << _v, _v),)
    VALBITS += [x + _t for x in VALBITS]
# MRV priority: 0 for singleton/empty domains, else smaller domain
# first and numerically larger domain on ties, encoded in one int.
PRIORITY = [256 * (8 - len(x)) + m if len(x) > 1 else 0
            for m, x in enumerate(VALBITS)]

def bucket(n, a, b, BUCKETS=BUCKETS):
    key = (n, a, b)
    got = BUCKETS.get(key)
    if got is not None:
        return got
    if a > b:
        count, full, masks, _, _ = bucket(n, b, a)
        masks = masks[::-1]
    elif b > n or a + b > n + 1 or (n > 1 and a == b == 1):
        count, full, masks = 0, 0, [[0] * n] * n
    elif b == n or n == 1:  # forced decreasing line
        count, full = 1, 1
        masks = [[0] * (n - 1 - p) + [1] + [0] * p for p in range(n)]
    elif a == 1 or b == 1:  # n at one end, rest unshifted
        count, full, pm, _, _ = bucket(n - 1, 0, b - 1)
        row = [0] * (n - 1) + [full]
        rest = [r + [0] for r in pm]
        masks = [row] + rest if a else rest + [row]
    else:
        left = bucket(n - 1, a - 1 if a else 0, b)
        mid = bucket(n - 1, a, b)
        right = bucket(n - 1, a, b - 1 if b else 0)
        masks = [[left[1]] + [0] * (n - 1)] + [[0] + r for r in left[2]]
        offset, dest = left[0], masks[1:]
        for j in range(1, n):
            dest[j - 1] = masks[j - 1]
            parent = right if j == n - 1 else mid
            if parent[0]:
                masks[j][0] = parent[1] << offset
                em = parent[3]
                if em is None:
                    em = parent[3] = [(p, v + 1, m)
                                      for p, row in enumerate(parent[2])
                                      for v, m in enumerate(row) if m]
                for p, v, m in em:
                    dest[p][v] |= m << offset
                offset += parent[0]
        count, full = offset, (1 << offset) - 1
    got = BUCKETS[key] = [count, full, masks, None, None]
    return got

def solve(n, c, bucket=bucket, VALBITS=VALBITS):
    # Each side has exactly one clue 1 (n on that edge) and at least
    # one clue 2 (n-1 on that edge): fill a lone wildcard on a side
    # missing the value. This shrinks wildcard buckets a lot.
    for s in range(0, 4 * n, n):
        side = c[s:s + n]
        if side.count(0) == 1:
            for v in (1, 2):
                if v not in side:
                    c[s + side.index(0)] = v
                    break
    buckets = [bucket(n, c[i - n], c[n + i]) for i in range(2 * n)]
    active = [bk[1] for bk in buckets]
    line_masks = [bk[2] for bk in buckets]
    # Asymmetric root: domains come from row supports only; each
    # column's active mask is filtered once by the cumulative union
    # of masks for values the row domains exclude, then all columns
    # are queued. Row actives already respect the seeded domains,
    # so ordinary crossing propagation reaches the same GAC closure.
    domains, full_dom = [], (1 << n) - 1
    for bk in buckets[:n]:
        sup = bk[4]
        if sup is None:
            sup = bk[4] = [full_dom if all(row) else
                           sum([1 << v for v, m in enumerate(row) if m])
                           for row in bk[2]]
        domains += sup
    for j in range(n):
        masks, remove = line_masks[n + j], 0
        for i in range(n):
            for _, v in VALBITS[full_dom ^ domains[i * n + j]]:
                remove |= masks[i][v]
        active[n + j] ^= remove
    return search(n, line_masks, domains, active,
                  list(range(n, 2 * n)))

def search(n, line_masks, domains, active, queue,
           VALBITS=VALBITS, PRIORITY=PRIORITY):
    # Dirty state starts idle for every line. The seed lines (root
    # columns, or the branch row+column) are queued first and cannot
    # schedule each other: root columns only cross rows, and the
    # branch row/column cross only at the fixed singleton cell,
    # which propagation skips. Later crossings set the usual
    # sole-changed-position skip certificate.
    dirty = [-2] * (2 * n)
    for line in queue:
        act = active[line]
        if not act:
            return None
        skip, masks = dirty[line], line_masks[line]
        if line < n:
            base, step, cbase, cp = line * n, 1, n, line
        else:
            base, step, cbase, cp = line - n, n, 0, line - n
        for p, row in enumerate(masks):
            if p == skip:
                continue
            cell = base + p * step
            dom = domains[cell]
            if not PRIORITY[dom]:
                continue
            narrowed = dom
            for bit, v in VALBITS[dom]:
                if not act & row[v]:
                    narrowed ^= bit
            if narrowed == dom:
                continue
            domains[cell] = narrowed
            cline = cbase + p
            cmasks, old = line_masks[cline][cp], active[cline]
            if narrowed & (narrowed - 1) == 0:
                new = old & cmasks[narrowed.bit_length() - 1]
            else:
                remove = 0
                for _, v in VALBITS[dom ^ narrowed]:
                    remove |= cmasks[v]
                new = old ^ (old & remove)
            if not new:
                return None
            active[cline] = new
            d = dirty[cline]
            if d == -2:
                queue.append(cline)
                dirty[cline] = cp
            elif d != cp:
                dirty[cline] = -1
        dirty[line] = -2
    # MRV; ties go to the numerically largest domain (taller values
    # are the visibility-relevant ones), which cut nodes on every
    # local family vs first-min and vs incident-active tie-breaks.
    bdom = max(domains, key=PRIORITY.__getitem__)
    if not PRIORITY[bdom]:
        return domains
    bcell = domains.index(bdom)
    i, j = divmod(bcell, n)
    row_masks, col_masks = line_masks[i][j], line_masks[n + j][i]
    for bit, v in VALBITS[bdom]:
        nd, na = domains[:], active[:]
        nd[bcell] = bit
        na[i] &= row_masks[v]
        na[n + j] &= col_masks[v]
        result = search(n, line_masks, nd, na, [i, n + j])
        if result is not None:
            return result
    return None

def run(data):
    digits, pos, out = [x - 48 for x in data[::2]], 0, bytearray()
    while pos < len(digits):
        n = digits[pos]
        c = digits[pos + 1:pos + 1 + 4 * n]
        pos += 1 + 4 * n
        domains = solve(n, c)
        for i in range(n):
            out += bytes(48 + d.bit_length()
                         for d in domains[i * n:(i + 1) * n])
            out.append(10)
    return bytes(out)

def main():
    in_dir = getenv("MAKEFUN_INPUT_DIR", "/input")
    out_dir = getenv("MAKEFUN_OUTPUT_DIR", "/output")
    name = listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as fh:
        data = fh.read()
    makedirs(out_dir, exist_ok=1)
    with open(out_dir + "/" + name[:-2] + "out", "wb") as fh:
        fh.write(run(data))

if __name__ == "__main__":
    main()
