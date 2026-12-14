import os
import gc

gc.disable()

# Skyscrapers solver: bitset generalized arc consistency with cell-MRV
# branching.
#
# For each (n, clue_a, clue_b) bucket we store, for every position p and
# value v, a Python-int bitmask of the bucket's permutations that place
# value v+1 at p.  Buckets are built by smallest-element insertion: a
# permutation of 1..n is a permutation of 2..n (relabeled 1..n-1) with
# the smallest building 1 inserted at some position j.  The smallest
# building is invisible unless it sits at an edge, so inserting it at the
# left edge raises the left clue by one, at the right edge raises the
# right clue, and in the middle changes neither.  Hence bucket(n, a, b)
# is the concatenation of n blocks drawn from bucket(n-1, a-1, b),
# bucket(n-1, a, b) (the middle blocks) and bucket(n-1, a, b-1), and its
# masks are the parent masks shifted by the block offset.  No permutation
# is ever enumerated.  Clue 0 is a wildcard and stays a wildcard in the
# parent; an edge clue of 1 makes the corresponding parent impossible.
# Reversing a line swaps its clues, so bucket(n, b, a) reuses the masks
# of bucket(n, a, b) with the position rows reversed.
#
# Search maintains, per line (row/column), the bitmask of still-feasible
# permutations and, per cell, a domain bitmask.  Projecting a line
# narrows each cell domain to the values some feasible permutation
# supports; every narrowing immediately filters the crossing line's
# bitmask, so active sets always respect the current domains.  Branching
# picks the cell with the smallest domain larger than one (for n = 8,
# ties go to the cell whose row and column domains are largest).
BUCKETS = {}
GEOMETRY = {}
# VALBITS[domain] = ((value_bit, value_index), ...) for the set bits.
VALBITS = [tuple((1 << v, v) for v in range(8) if dom >> v & 1)
           for dom in range(256)]


def bucket(n, a, b):
    """(count, full_mask, masks, support) for lines of size n with end
    clues a and b (0 = no clue).  masks[p][v] is the bitmask of the
    bucket's permutations placing value v+1 at position p; support[p]
    is the domain bitmask of values occurring at p."""
    if a > b:
        count, full, masks, support = bucket(n, b, a)
        return count, full, masks[::-1], support[::-1]
    key = (n, a, b)
    got = BUCKETS.get(key)
    if got is not None:
        return got
    if n == 1:
        got = (1, 1, [[1]], [1]) if a <= 1 and b <= 1 else (0, 0, [[0]], [0])
        BUCKETS[key] = got
        return got
    parents = []
    for pa, pb in ((a - 1 if a > 1 else -a, b),
                   (a, b),
                   (a, b - 1 if b > 1 else -b)):
        parents.append(None if pa < 0 or pb < 0 else bucket(n - 1, pa, pb))
    masks = [[0] * n for _ in range(n)]
    offset = 0
    for j in range(n):
        parent = parents[0] if j == 0 else parents[2] if j == n - 1 else parents[1]
        if parent is None or not parent[0]:
            continue
        count, full, pmasks, _ = parent
        masks[j][0] |= full << offset
        for p in range(n - 1):
            dest = masks[p if p < j else p + 1]
            src = pmasks[p]
            for v in range(n - 1):
                m = src[v]
                if m:
                    dest[v + 1] |= m << offset
        offset += count
    support = []
    for p in range(n):
        s = 0
        row = masks[p]
        for v in range(n):
            if row[v]:
                s |= 1 << v
        support.append(s)
    got = (offset, (1 << offset) - 1, masks, support)
    BUCKETS[key] = got
    return got


def geometry(n):
    """Per line: its cells, the crossing line through each cell, and the
    position of each cell within its crossing line.  Lines 0..n-1 are
    rows, n..2n-1 are columns."""
    geo = GEOMETRY.get(n)
    if geo is not None:
        return geo
    line_cells, crossing, cross_pos = [], [], []
    for i in range(n):
        line_cells.append(tuple(i * n + j for j in range(n)))
        crossing.append(tuple(n + j for j in range(n)))
        cross_pos.append(tuple(i for _ in range(n)))
    for j in range(n):
        line_cells.append(tuple(i * n + j for i in range(n)))
        crossing.append(tuple(i for i in range(n)))
        cross_pos.append(tuple(j for _ in range(n)))
    geo = (line_cells, crossing, cross_pos)
    GEOMETRY[n] = geo
    return geo


def solve(n, top, right, bottom, left):
    line_cells, crossing, cross_pos = geometry(n)
    buckets, active = [], []
    for i in range(n):
        bk = bucket(n, left[i], right[i])
        buckets.append(bk)
        active.append(bk[1])
    for j in range(n):
        bk = bucket(n, top[j], bottom[j])
        buckets.append(bk)
        active.append(bk[1])
    # Initial domains: values supported by both the row and the column
    # bucket, then filter every line's active set by them.
    domains = [buckets[i][3][j] & buckets[n + j][3][i]
               for i in range(n) for j in range(n)]
    full_dom = (1 << n) - 1
    for line in range(2 * n):
        masks = buckets[line][2]
        act = active[line]
        for p, cell in enumerate(line_cells[line]):
            dom = domains[cell]
            if dom != full_dom:
                keep = 0
                for bit, v in VALBITS[dom]:
                    keep |= masks[p][v]
                act &= keep
        active[line] = act
    return search(n, line_cells, crossing, cross_pos, buckets, domains,
                  active, (1 << (2 * n)) - 1)


def search(n, line_cells, crossing, cross_pos, buckets, domains, active,
           queue):
    valbits = VALBITS
    small_first = n < 8
    while queue:
        if small_first:
            # Project the queued line with fewest feasible permutations.
            line, best_len, q = -1, 1 << 30, queue
            while q:
                lsb = q & -q
                q ^= lsb
                ln = lsb.bit_length() - 1
                size = active[ln].bit_count()
                if size < best_len:
                    best_len, line = size, ln
            queue ^= 1 << line
        else:
            lsb = queue & -queue
            line = lsb.bit_length() - 1
            queue ^= lsb
        act = active[line]
        if not act:
            return None
        masks = buckets[line][2]
        cells = line_cells[line]
        cross = crossing[line]
        cpos = cross_pos[line]
        for p in range(n):
            cell = cells[p]
            dom = domains[cell]
            if dom & (dom - 1) == 0:
                continue  # singleton; supported by the invariant
            row = masks[p]
            narrowed = dom
            for bit, v in valbits[dom]:
                if not act & row[v]:
                    narrowed ^= bit
            if not narrowed:
                return None
            if narrowed != dom:
                domains[cell] = narrowed
                cline = cross[p]
                cmasks = buckets[cline][2][cpos[p]]
                lost_dom = dom ^ narrowed
                if lost_dom.bit_count() < narrowed.bit_count():
                    lost = 0
                    for bit, v in valbits[lost_dom]:
                        lost |= cmasks[v]
                    new_act = active[cline] & ~lost
                else:
                    keep = 0
                    for bit, v in valbits[narrowed]:
                        keep |= cmasks[v]
                    new_act = active[cline] & keep
                if not new_act:
                    return None
                if new_act != active[cline]:
                    active[cline] = new_act
                    queue |= 1 << cline
    # Branch on the cell with the smallest domain larger than one.
    bcell, bdom, bcnt = -1, 0, 99
    if n == 8:
        row_sum = [0] * n
        col_sum = [0] * n
        for cell, dom in enumerate(domains):
            c = dom.bit_count()
            i, j = divmod(cell, n)
            row_sum[i] += c
            col_sum[j] += c
        bscore = -1
        for cell, dom in enumerate(domains):
            c = dom.bit_count()
            if 1 < c <= bcnt:
                i, j = divmod(cell, n)
                score = (row_sum[i] + col_sum[j]) / c
                if c < bcnt or score > bscore:
                    bcell, bdom, bcnt, bscore = cell, dom, c, score
    else:
        for cell, dom in enumerate(domains):
            c = dom.bit_count()
            if 1 < c < bcnt:
                bcell, bdom, bcnt = cell, dom, c
                if c == 2:
                    break
    if bcell < 0:
        return domains
    i, j = divmod(bcell, n)
    row_masks = buckets[i][2][j]
    col_masks = buckets[n + j][2][i]
    for bit, v in valbits[bdom]:
        next_domains = domains[:]
        next_active = active[:]
        next_domains[bcell] = bit
        next_active[i] &= row_masks[v]
        next_active[n + j] &= col_masks[v]
        if not next_active[i] or not next_active[n + j]:
            continue
        result = search(n, line_cells, crossing, cross_pos, buckets,
                        next_domains, next_active,
                        (1 << i) | (1 << (n + j)))
        if result is not None:
            return result
    return None


def run(data):
    # Exact layout: one digit per line, LF after each, so the digits sit
    # at even byte offsets.
    digits = data[::2]
    pos = 0
    out = bytearray()
    total = len(digits)
    while pos < total:
        n = digits[pos] - 48
        pos += 1
        clues = digits[pos:pos + 4 * n]
        pos += 4 * n
        top = [c - 48 for c in clues[:n]]
        right = [c - 48 for c in clues[n:2 * n]]
        bottom = [c - 48 for c in clues[2 * n:3 * n]]
        left = [c - 48 for c in clues[3 * n:4 * n]]
        domains = solve(n, top, right, bottom, left)
        for i in range(n):
            base = i * n
            for j in range(n):
                out.append(48 + domains[base + j].bit_length())
            out.append(10)
    return bytes(out)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    result = run(data)
    if name.endswith(".in"):
        name = name[:-3] + ".out"
    else:
        name = name + ".out"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name), "wb") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
