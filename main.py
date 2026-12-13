import os
import gc
from itertools import permutations
from functools import reduce
from operator import or_

gc.disable()

# Permutation tables per board size, built lazily for sizes present in the
# input file.  A permutation is encoded as one integer code: position p
# occupies bits [p*N, p*N+N), with bit (value-1) set for the value placed
# there.  With that encoding a line's candidate set is a list of codes,
# filtering against cell domains is one AND per candidate, and the OR of
# all surviving codes gives, per position, exactly the values that still
# occur in some surviving candidate (line-level arc consistency).
TABLES = {}


def table(n):
    """Map (left_clue, right_clue) -> list of permutation codes for size n."""
    tab = TABLES.get(n)
    if tab is not None:
        return tab
    tab = {}
    for perm in permutations(range(1, n + 1)):
        left = 0
        top = 0
        code = 0
        shift = 0
        for v in perm:
            if v > top:
                top = v
                left += 1
            code |= 1 << (shift + v - 1)
            shift += n
        right = 0
        top = 0
        for v in reversed(perm):
            if v > top:
                top = v
                right += 1
                if top == n:
                    break
        key = (left, right)
        bucket = tab.get(key)
        if bucket is None:
            tab[key] = [code]
        else:
            bucket.append(code)
    TABLES[n] = tab
    return tab


WILDCARD = {}


def line_candidates(n, clue_a, clue_b):
    """Codes whose visible counts match the two end clues (0 = no clue).

    Returned lists are shared and must never be mutated; filtering always
    builds a fresh list.
    """
    tab = table(n)
    if clue_a and clue_b:
        return tab.get((clue_a, clue_b), [])
    key = (n, clue_a, clue_b)
    out = WILDCARD.get(key)
    if out is None:
        out = []
        for (a, b), codes in tab.items():
            if (not clue_a or a == clue_a) and (not clue_b or b == clue_b):
                out += codes
        WILDCARD[key] = out
    return out


def solve(n, top, right, bottom, left):
    """Return the solved grid as a list of row codes, or None."""
    full = (1 << n) - 1
    # Lines 0..n-1 are rows, n..2n-1 are columns.  Each line lists its
    # cell indices (row-major) in clue order from its first end.
    line_cells = []
    cands = []
    for i in range(n):
        line_cells.append([i * n + j for j in range(n)])
        cands.append(line_candidates(n, left[i], right[i]))
    for j in range(n):
        line_cells.append([i * n + j for i in range(n)])
        cands.append(line_candidates(n, top[j], bottom[j]))
    domains = [full] * (n * n)
    supports = [None] * (2 * n)
    return search(n, full, line_cells, domains, cands, supports,
                  list(range(2 * n)))


def search(n, full, line_cells, domains, cands, supports, queue):
    # Propagate: filter each queued line's candidates against the cell
    # domains, then narrow domains to the values some candidate supports.
    in_queue = [False] * (2 * n)
    stack = []
    for line in queue:
        if not in_queue[line]:
            in_queue[line] = True
            stack.append(line)
    while stack:
        line = stack.pop()
        in_queue[line] = False
        cells = line_cells[line]
        allowed = 0
        shift = 0
        for cell in cells:
            allowed |= domains[cell] << shift
            shift += n
        old = cands[line]
        if allowed == (1 << (n * n)) - 1:
            if supports[line] is not None:
                continue
            kept = old
        else:
            blocked = ~allowed
            kept = [c for c in old if not c & blocked]
        if not kept:
            return None
        cands[line] = kept
        if len(kept) == len(old) and supports[line] is not None:
            support = supports[line]
        else:
            support = reduce(or_, kept, 0)
            supports[line] = support
        shift = 0
        for pos, cell in enumerate(cells):
            narrowed = domains[cell] & ((support >> shift) & full)
            shift += n
            if not narrowed:
                return None
            if narrowed != domains[cell]:
                domains[cell] = narrowed
                # Enqueue the crossing line through this cell.
                if line < n:
                    cross = n + (cell % n)
                else:
                    cross = cell // n
                if not in_queue[cross]:
                    in_queue[cross] = True
                    stack.append(cross)
    # Branch on the line with the fewest surviving candidates.
    best = -1
    best_len = 1 << 30
    for line in range(2 * n):
        size = len(cands[line])
        if 1 < size < best_len:
            best = line
            best_len = size
    if best < 0:
        return [c[0] for c in cands[:n]]
    cells = line_cells[best]
    for code in cands[best]:
        next_domains = domains[:]
        shift = 0
        for cell in cells:
            next_domains[cell] = (code >> shift) & full
            shift += n
        # Candidate lists are never mutated in place, so a shallow copy
        # of the outer list is enough (some lists hold tens of thousands
        # of codes).
        next_cands = cands[:]
        next_cands[best] = [code]
        next_supports = supports[:]
        next_supports[best] = code
        if best < n:
            crossing = [n + (cell % n) for cell in cells]
        else:
            crossing = [cell // n for cell in cells]
        result = search(n, full, line_cells, next_domains, next_cands,
                        next_supports, crossing)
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
        rows = solve(n, top, right, bottom, left)
        for code in rows:
            shift = 0
            for _ in range(n):
                chunk = (code >> shift) & ((1 << n) - 1)
                out.append(49 + chunk.bit_length() - 1)
                shift += n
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
