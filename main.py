import gc
from os import _exit, getenv, listdir, makedirs
gc.disable()
# Skyscrapers: bitset GAC + cell MRV. bucket(n,a,b): per
# position/value mask of line permutations with end clues a,b
# (0=wildcard), built by smallest-element insertion; reversal swaps
# clues; impossible pairs rejected early; clue-1/clue-n built
# directly. Emission is derived from masks lazily and cached in
# the bucket record [full, masks, emission, support]; root row
# supports come from the static SUPPORT table below (derived from
# these same masks: for n=1..8, ordered clue pairs a,b in 0..n,
# one support byte per position; SUPBASE[n] is the block offset).
# The permutation count is full.bit_length(). Propagation:
# per-line feasible masks + per-cell domains, eager crossing
# filtering by removing lost values, deduplicated FIFO queue.
# Source is token-lean on purpose: the scorer compiles it fresh
# for every file, and compile time is roughly a third of net
# per-file time.
BUCKETS = [None] * 900
VALBITS = [()]
for _v in range(8):
    _t = ((1 << _v, _v),)
    VALBITS += [x + _t for x in VALBITS]
# MRV priority per domain mask, as exact ranks (14 distinct values)
# of 2*(8-popcount) + max_value, 0 for singleton/empty domains.
# The weak popcount weight lets a slightly larger domain holding a
# tall candidate branch first: tall values are the most
# constrained by the visibility clues, and this ordering cuts
# search nodes sharply on hard 8x8 puzzles (round69 measurement:
# unique8 nodes 1699 -> 699, synth 462 -> 410, dev unchanged).
PRIORITY = list(b'\x00\x00\x00\x07\x00\x08\x08\x06\x00\t\t\x07\t\x07\x07\x05\x00\n\n\x08\n\x08\x08\x06\n\x08\x08\x06\x08\x06\x06\x04\x00\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03'
            b'\x00\x0c\x0c\n\x0c\n\n\x08\x0c\n\n\x08\n\x08\x08\x06\x0c\n\n\x08\n\x08\x08\x06\n\x08\x08\x06\x08\x06\x06\x04\x0c\n\n\x08\n\x08\x08\x06\n\x08\x08\x06\x08\x06\x06\x04\n\x08\x08\x06\x08\x06\x06\x04\x08\x06\x06\x04\x06\x04\x04\x02'
            b'\x00\r\r\x0b\r\x0b\x0b\t\r\x0b\x0b\t\x0b\t\t\x07\r\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\r\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03'
            b'\r\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03\t\x07\x07\x05\x07\x05\x05\x03\x07\x05\x05\x03\x05\x03\x03\x01')

def bucket(n, a, b, BUCKETS=BUCKETS):
    key = n * 100 + a * 10 + b
    got = BUCKETS[key]
    if got is not None:
        return got
    if a > b:
        full, masks, _, _ = bucket(n, b, a)
        masks = masks[::-1]
    elif b > n or a + b > n + 1 or (n > 1 and a == b == 1):
        full, masks = 0, [[0] * n] * n
    elif n == 1:
        full, masks = 1, [[1]]
    elif a == 1 or b == 1 or b == n:
        # n fixed at one end (a==1 or b==n: first; b==1: last),
        # rest unshifted with the far clue reduced by one.
        full, pm, _, _ = bucket(n - 1, 0, b - 1)
        row = [0] * (n - 1) + [full]
        rest = [r + [0] for r in pm]
        masks = [row] + rest if a or b == n else rest + [row]
    else:
        mid = bucket(n - 1, a, b)
        left = mid if not a else bucket(n - 1, a - 1, b)
        right = mid if not b else bucket(n - 1, a, b - 1)
        masks = [[left[0]] + [0] * (n - 1)] + [[0] + r for r in left[1]]
        offset, dest = left[0].bit_length(), masks[1:]
        for j in range(1, n):
            dest[j - 1] = masks[j - 1]
            parent = right if j == n - 1 else mid
            if parent[0]:
                masks[j][0] = parent[0] << offset
                em = parent[2]
                if em is None:
                    em = parent[2] = [(p, v + 1, m)
                                      for p, row in enumerate(parent[1])
                                      for v, m in enumerate(row) if m]
                for p, v, m in em:
                    dest[p][v] |= m << offset
                offset += parent[0].bit_length()
        full = (1 << offset) - 1
    got = BUCKETS[key] = [full, masks, None, None]
    return got

SUPPORT = bytes.fromhex("010101010303010202010201000002010102010200000707070303040705030402010403030000000401020402010305070201040304030000000102040102040000000000000f0f0f0f070707080f0f0b070f0f0703080402010807070700000000080303040807050308040201070b0f0f04030308070b0b07070806030000000003070f0f0305070803060807000000000000000001020408010204080000000000000000000000001f1f1f1f1f0f0f0f0f101f1f1f170f1f1f1f0f071f1f0f07031008040201100f0f0f0f00000000001007070708100f0f0b07100f0f070310080402010f171f1f1f08070707100f1717170f0f171f0f070f100c06030000000000070f1f1f1f070b0f0f10070f1f170f070e100e070000000000000000000003070f1f1f03070f0f1003060c100f0000000000000000000000000000000102040810010204081000000000000000000000000000000000000000003f3f3f3f3f3f1f1f1f1f1f203f3f3f3f2f1f3f3f3f3f1f0f3f3f3f1f0f073f3f1f0f0703201008040201201f1f1f1f1f000000000000200f0f0f0f10201f1f1f170f201f1f1f0f07201f1f0f07032010080402011f2f3f3f3f3f100f0f0f0f201f2f2f2f2f1f1f2f3f3f1f0f1f2f3f1f0f071f20180c06030000000000000f1f3f3f3f3f0f171f1f1f200f1f3f3f2f1f0f1f3f3f1f0f0f1e201c0e07000000000000000000000000070f1f3f3f3f070f1f1f1f20070f1f3f2f1f070e1c201e0f00000000000000000000000000000000000003070f1f3f3f03070f1f1f2003060c18201f0000000000000000000000000000000000000000000000000102040810200102040810200000000000000000000000000000000000000000000000000000000000007f7f7f7f7f7f7f3f3f3f3f3f3f407f7f7f7f7f5f3f7f7f7f7f7f3f1f7f7f7f7f3f1f0f7f7f7f3f1f0f077f7f3f1f0f070340201008040201403f3f3f3f3f3f00000000000000401f1f1f1f1f20403f3f3f3f2f1f403f3f3f3f1f0f403f3f3f1f0f07403f3f1f0f0703402010080402013f5f7f7f7f7f7f201f1f1f1f1f403f5f5f5f5f5f3f3f5f7f7f7f3f1f3f5f7f7f3f1f0f3f5f7f3f1f0f073f4030180c0603000000000000001f3f7f7f7f7f7f1f2f3f3f3f3f401f3f7f7f7f5f3f1f3f7f7f7f3f1f1f3f7f7f3f1f0f1f3e40381c0e0700000000000000000000000000000f1f3f7f7f7f7f0f1f3f3f3f3f400f1f3f7f7f5f3f0f1f3f7f7f3f1f0f1e3c403c1e0f000000000000000000000000000000000000000000070f1f3f7f7f7f070f1f3f3f3f40070f1f3f7f5f3f070e1c38403e1f0000000000000000000000000000000000000000000000000000000003070f1f3f7f7f03070f1f3f3f4003060c1830403f00000000000000000000000000000000000000000000000000000000000000000000000102040810204001020408102040000000000000000000000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff7f7f7f7f7f7f7f80ffffffffffffbf7fffffffffffff7f3fffffffffff7f3f1fffffffff7f3f1f0fffffff7f3f1f0f07ffff7f3f1f0f07038040201008040201807f7f7f7f7f7f7f0000000000000000803f3f3f3f3f3f40807f7f7f7f7f5f3f807f7f7f7f7f3f1f807f7f7f7f3f1f0f807f7f7f3f1f0f07807f7f3f1f0f070380402010080402017fbfffffffffffff403f3f3f3f3f3f807fbfbfbfbfbfbf7f7fbfffffffff7f3f7fbfffffff7f3f1f7fbfffff7f3f1f0f7fbfff7f3f1f0f077f806030180c060300000000000000003f7fffffffffffff3f5f7f7f7f7f7f803f7fffffffffbf7f3f7fffffffff7f3f3f7fffffff7f3f1f3f7fffff7f3f1f0f3f7e8070381c0e07000000000000000000000000000000001f3f7fffffffffff1f3f7f7f7f7f7f801f3f7fffffffbf7f1f3f7fffffff7f3f1f3f7fffff7f3f1f1f3e7c80783c1e0f0000000000000000000000000000000000000000000000000f1f3f7fffffffff0f1f3f7f7f7f7f800f1f3f7fffffbf7f0f1f3f7fffff7f3f0f1e3c78807c3e1f0000000000000000000000000000000000000000000000000000000000000000070f1f3f7fffffff070f1f3f7f7f7f80070f1f3f7fffbf7f070e1c3870807e3f0000000000000000000000000000000000000000000000000000000000000000000000000000000003070f1f3f7fffff03070f1f3f7f7f8003060c183060807f000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010204081020408001020408102040800000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000")
SUPBASE = (0, 0, 4, 22, 70, 170, 350, 644, 1092)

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
    active = [bk[0] for bk in buckets]
    line_masks = [bk[1] for bk in buckets]
    # Asymmetric root: domains come from row supports only; each
    # column's active mask is filtered once by the cumulative union
    # of masks for values the row domains exclude, then all columns
    # are queued. Row actives already respect the seeded domains,
    # so ordinary crossing propagation reaches the same GAC closure.
    domains, full_dom = [], (1 << n) - 1
    for i in range(n):
        off = SUPBASE[n] + (c[i - n] * (n + 1) + c[n + i]) * n
        domains += SUPPORT[off:off + n]
    # Directed crossing descriptors per line, zipped in C from the
    # line's own value masks, its cell ids, crossing line ids and
    # the crossing lines' value masks (transposed with zip), bound
    # once per puzzle and shared by all search nodes. Propagation
    # then does no geometry arithmetic and no two-level indexing;
    # the dirty skip certificate is the sole changed cell id. The
    # root column filter and branching read the same descriptors.
    rows, cols = range(n), range(n, 2 * n)
    desc = [tuple(zip(line_masks[i], range(i * n, (i + 1) * n),
                     cols, cm))
            for i, cm in enumerate(zip(*line_masks[n:]))]
    desc += [tuple(zip(line_masks[n + j], range(j, n * n, n),
                      rows, cm))
             for j, cm in enumerate(zip(*line_masks[:n]))]
    for j in cols:
        remove = None
        for row, cell, _, _ in desc[j]:
            for _, v in VALBITS[full_dom ^ domains[cell]]:
                remove = row[v] if remove is None else remove | row[v]
        if remove is not None:
            active[j] ^= remove
    if not all(active):
        return None
    return search(n, desc, domains, active, list(cols))

def search(n, desc, domains, active, queue,
           VALBITS=VALBITS, PRIORITY=PRIORITY):
    # Dirty state starts idle for every line. The seed lines (root
    # columns, or the branch row+column) are queued first and cannot
    # schedule each other: root columns only cross rows, and the
    # branch row/column cross only at the fixed singleton cell,
    # which propagation skips. Later crossings set the usual
    # sole-changed-position skip certificate. Actives are nonempty
    # by invariant: solve() rejects empty roots, propagation checks
    # each filtered crossing, and branch values have support on
    # both lines at the GAC closure. Crossing filtering is uniform:
    # the accumulated deletion union already covers singleton
    # narrowing, since the crossing active respects the old domain.
    dirty = [-2] * (2 * n)
    for line in queue:
        act = active[line]
        skip = dirty[line]
        for row, cell, cline, cmasks in desc[line]:
            if cell == skip:
                continue
            dom = domains[cell]
            if not PRIORITY[dom]:
                continue
            narrowed, remove = dom, None
            for bit, v in VALBITS[dom]:
                if not act & row[v]:
                    narrowed ^= bit
                    remove = cmasks[v] if remove is None else remove | cmasks[v]
            if remove is None:
                continue
            domains[cell] = narrowed
            old = active[cline]
            new = old ^ (old & remove)
            if not new:
                return None
            active[cline] = new
            if dirty[cline] == -2:
                queue.append(cline)
                dirty[cline] = cell
            else:
                dirty[cline] = -1
        dirty[line] = -2
    # MRV with the weak-popcount tall-candidate priority above.
    bdom = max(domains, key=PRIORITY.__getitem__)
    if not PRIORITY[bdom]:
        return domains
    bcell = domains.index(bdom)
    i, j = divmod(bcell, n)
    row_masks, _, cline, col_masks = desc[i][j]
    for bit, v in (VALBITS[bdom][::-1] if bdom & 128 else VALBITS[bdom]):
        nd, na = domains[:], active[:]
        nd[bcell] = bit
        na[i] &= row_masks[v]
        na[cline] &= col_masks[v]
        result = search(n, desc, nd, na, [i, cline])
        if result is not None:
            return result
    return None

def run(data):
    digits, out = [x - 48 for x in data[::2]], bytearray()
    while digits:
        n = digits[0]
        c, digits = digits[1:1 + 4 * n], digits[1 + 4 * n:]
        domains = solve(n, c)
        for i in range(n):
            out += bytes([48 + d.bit_length()
                          for d in domains[i * n:(i + 1) * n]])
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
    _exit(0)  # output already closed; skip interpreter shutdown
