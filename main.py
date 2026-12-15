import gc
from os import _exit, getenv, listdir, makedirs
gc.disable()
BUCKETS = [None] * 900
VALBITS = [()]
for _v in range(8):
    _t = ((1 << _v, _v),)
    VALBITS += [x + _t for x in VALBITS]
PRIORITY = list(b'\x00\x00\x00\x07\x00\x08\x08\x06\x00\t\t\x07\t\x07\x07\x05\x00\n\n\x08\n\x08\x08\x06\n\x08\x08\x06\x08\x06\x06\x04\x00\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03'
            b'\x00\x0c\x0c\n\x0c\n\n\x08\x0c\n\n\x08\n\x08\x08\x06\x0c\n\n\x08\n\x08\x08\x06\n\x08\x08\x06\x08\x06\x06\x04\x0c\n\n\x08\n\x08\x08\x06\n\x08\x08\x06\x08\x06\x06\x04\n\x08\x08\x06\x08\x06\x06\x04\x08\x06\x06\x04\x06\x04\x04\x02'
            b'\x00\r\r\x0b\r\x0b\x0b\t\r\x0b\x0b\t\x0b\t\t\x07\r\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\r\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03'
            b'\r\x0b\x0b\t\x0b\t\t\x07\x0b\t\t\x07\t\x07\x07\x05\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03\x0b\t\t\x07\t\x07\x07\x05\t\x07\x07\x05\x07\x05\x05\x03\t\x07\x07\x05\x07\x05\x05\x03\x07\x05\x05\x03\x05\x03\x03\x01')
SUPPORT = bytes.fromhex("010101010303010202010201000002010102010200000707070303040705030402010403030000000401020402010305070201040304030000000102040102040000000000000f0f0f0f070707080f0f0b070f0f0703080402010807070700000000080303040807050308040201070b0f0f04030308070b0b07070806030000000003070f0f0305070803060807000000000000000001020408010204080000000000000000000000001f1f1f1f1f0f0f0f0f101f1f1f170f1f1f1f0f071f1f0f07031008040201100f0f0f0f00000000001007070708100f0f0b07100f0f070310080402010f171f1f1f08070707100f1717170f0f171f0f070f100c06030000000000070f1f1f1f070b0f0f10070f1f170f070e100e070000000000000000000003070f1f1f03070f0f1003060c100f0000000000000000000000000000000102040810010204081000000000000000000000000000000000000000003f3f3f3f3f3f1f1f1f1f1f203f3f3f3f2f1f3f3f3f3f1f0f3f3f3f1f0f073f3f1f0f0703201008040201201f1f1f1f1f000000000000200f0f0f0f10201f1f1f170f201f1f1f0f07201f1f0f07032010080402011f2f3f3f3f3f100f0f0f0f201f2f2f2f2f1f1f2f3f3f1f0f1f2f3f1f0f071f20180c06030000000000000f1f3f3f3f3f0f171f1f1f200f1f3f3f2f1f0f1f3f3f1f0f0f1e201c0e07000000000000000000000000070f1f3f3f3f070f1f1f1f20070f1f3f2f1f070e1c201e0f00000000000000000000000000000000000003070f1f3f3f03070f1f1f2003060c18201f0000000000000000000000000000000000000000000000000102040810200102040810200000000000000000000000000000000000000000000000000000000000007f7f7f7f7f7f7f3f3f3f3f3f3f407f7f7f7f7f5f3f7f7f7f7f7f3f1f7f7f7f7f3f1f0f7f7f7f3f1f0f077f7f3f1f0f070340201008040201403f3f3f3f3f3f00000000000000401f1f1f1f1f20403f3f3f3f2f1f403f3f3f3f1f0f403f3f3f1f0f07403f3f1f0f0703402010080402013f5f7f7f7f7f7f201f1f1f1f1f403f5f5f5f5f5f3f3f5f7f7f7f3f1f3f5f7f7f3f1f0f3f5f7f3f1f0f073f4030180c0603000000000000001f3f7f7f7f7f7f1f2f3f3f3f3f401f3f7f7f7f5f3f1f3f7f7f7f3f1f1f3f7f7f3f1f0f1f3e40381c0e0700000000000000000000000000000f1f3f7f7f7f7f0f1f3f3f3f3f400f1f3f7f7f5f3f0f1f3f7f7f3f1f0f1e3c403c1e0f000000000000000000000000000000000000000000070f1f3f7f7f7f070f1f3f3f3f40070f1f3f7f5f3f070e1c38403e1f0000000000000000000000000000000000000000000000000000000003070f1f3f7f7f03070f1f3f3f4003060c1830403f00000000000000000000000000000000000000000000000000000000000000000000000102040810204001020408102040000000000000000000000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff7f7f7f7f7f7f7f80ffffffffffffbf7fffffffffffff7f3fffffffffff7f3f1fffffffff7f3f1f0fffffff7f3f1f0f07ffff7f3f1f0f07038040201008040201807f7f7f7f7f7f7f0000000000000000803f3f3f3f3f3f40807f7f7f7f7f5f3f807f7f7f7f7f3f1f807f7f7f7f3f1f0f807f7f7f3f1f0f07807f7f3f1f0f070380402010080402017fbfffffffffffff403f3f3f3f3f3f807fbfbfbfbfbfbf7f7fbfffffffff7f3f7fbfffffff7f3f1f7fbfffff7f3f1f0f7fbfff7f3f1f0f077f806030180c060300000000000000003f7fffffffffffff3f5f7f7f7f7f7f803f7fffffffffbf7f3f7fffffffff7f3f3f7fffffff7f3f1f3f7fffff7f3f1f0f3f7e8070381c0e07000000000000000000000000000000001f3f7fffffffffff1f3f7f7f7f7f7f801f3f7fffffffbf7f1f3f7fffffff7f3f1f3f7fffff7f3f1f1f3e7c80783c1e0f0000000000000000000000000000000000000000000000000f1f3f7fffffffff0f1f3f7f7f7f7f800f1f3f7fffffbf7f0f1f3f7fffff7f3f0f1e3c78807c3e1f0000000000000000000000000000000000000000000000000000000000000000070f1f3f7fffffff070f1f3f7f7f7f80070f1f3f7fffbf7f070e1c3870807e3f0000000000000000000000000000000000000000000000000000000000000000000000000000000003070f1f3f7fffff03070f1f3f7f7f8003060c183060807f000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010204081020408001020408102040800000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000")
SUPBASE = (0, 0, 4, 22, 70, 170, 350, 644, 1092)
def bucket(n, a, b, B=BUCKETS):
    k = n * 100 + a * 10 + b
    g = B[k]
    if g is not None:
        return g
    if a > b:
        f, m, _, _ = bucket(n, b, a)
        m = m[::-1]
    elif b > n or a + b > n + 1 or a == b == 1 < n:
        f, m = 0, [[0] * n] * n
    elif n == 1:
        f, m = 1, [[1]]
    elif a == 1 or b in (1, n):
        f, p, _, _ = bucket(n - 1, 0, b - 1)
        r = [0] * (n - 1) + [f]
        e = [x + [0] for x in p]
        m = [r] + e if a or b == n else e + [r]
    else:
        mi = bucket(n - 1, a, b)
        le = mi if not a else bucket(n - 1, a - 1, b)
        ri = mi if not b else bucket(n - 1, a, b - 1)
        m = [[le[0]] + [0] * (n - 1)] + [[0] + r for r in le[1]]
        o, d = le[0].bit_length(), m[1:]
        for j in range(1, n):
            d[j - 1] = m[j - 1]
            p = ri if j == n - 1 else mi
            if p[0]:
                m[j][0] = p[0] << o
                e = p[2]
                if e is None:
                    e = p[2] = [(x, v + 1, z) for x, r in enumerate(p[1])
                                for v, z in enumerate(r) if z]
                for x, v, z in e:
                    d[x][v] |= z << o
                o += p[0].bit_length()
        f = (1 << o) - 1
    g = B[k] = [f, m, None, None]
    return g
def solve(n, c, bucket=bucket, V=VALBITS):
    b = [bucket(n, c[i - n], c[n + i]) for i in range(2 * n)]
    active = [x[0] for x in b]
    lm = [x[1] for x in b]
    domains, full = [], (1 << n) - 1
    for i in range(n):
        o = SUPBASE[n] + (c[i - n] * (n + 1) + c[n + i]) * n
        domains += SUPPORT[o:o + n]
    rows, cols = range(n), range(n, 2 * n)
    desc = [tuple(zip(lm[i], range(i * n, (i + 1) * n), cols, cm))
            for i, cm in enumerate(zip(*lm[n:]))]
    desc += [tuple(zip(lm[n + j], range(j, n * n, n), rows, cm))
             for j, cm in enumerate(zip(*lm[:n]))]
    for j in cols:
        rm = None
        for row, cell, _, _ in desc[j]:
            for _, v in V[full ^ domains[cell]]:
                rm = row[v] if rm is None else rm | row[v]
        if rm is not None:
            active[j] ^= rm
    if not all(active):
        return None
    return search(n, desc, domains, active, list(cols))
def search(n, desc, domains, active, queue, V=VALBITS, P=PRIORITY):
    dirty = [-2] * (2 * n)
    for line in queue:
        act, skip = active[line], dirty[line]
        for row, cell, cl, cm in desc[line]:
            if cell == skip:
                continue
            dom = domains[cell]
            if not P[dom]:
                continue
            nw, rm = dom, None
            for bit, v in V[dom]:
                if not act & row[v]:
                    nw ^= bit
                    rm = cm[v] if rm is None else rm | cm[v]
            if rm is None:
                continue
            domains[cell] = nw
            old = active[cl]
            new = old ^ (old & rm)
            if not new:
                return None
            active[cl] = new
            if dirty[cl] == -2:
                queue.append(cl)
                dirty[cl] = cell
            else:
                dirty[cl] = -1
        dirty[line] = -2
    bd = max(domains, key=P.__getitem__)
    if not P[bd]:
        return domains
    bc = domains.index(bd)
    i, j = divmod(bc, n)
    rm, _, cl, cm = desc[i][j]
    for bit, v in V[bd][::-1] if bd & 128 else V[bd]:
        nd, na = domains[:], active[:]
        nd[bc] = bit
        na[i] &= rm[v]
        na[cl] &= cm[v]
        r = search(n, desc, nd, na, [i, cl])
        if r is not None:
            return r
    return None
i = getenv("MAKEFUN_INPUT_DIR", "/input")
o = getenv("MAKEFUN_OUTPUT_DIR", "/output")
name = listdir(i)[0]
digits = [x - 48 for x in open(i + "/" + name, "rb").read()[::2]]
makedirs(o, exist_ok=1)
out = bytearray()
while digits:
    n = digits[0]
    c, digits = digits[1:1 + 4 * n], digits[1 + 4 * n:]
    d = solve(n, c)
    for i in range(n):
        out += bytes([48 + x.bit_length() for x in d[i * n:(i + 1) * n]])
        out.append(10)
open(o + "/" + name[:-2] + "out", "wb").write(out)
_exit(0)
