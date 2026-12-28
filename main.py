import os, sys, json, lzma, base64

INF = 1 << 30
SHIFT = [0]*16
for t in range(1, 16):
    SHIFT[t] = 4*(t-1)

def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'tables.txt'), 'r') as f:
        j = json.loads(f.read())
    tabs = []
    for gi in range(3):
        raw = lzma.decompress(base64.b64decode(j[f'a{gi}']))
        tabs.append((bool(j.get(f'a{gi}_nib')), raw))
    return tabs

# additive blank-aware 5-5-4-1: tiles (1-5) | (6-10) | (11-14) | (15 alone: MD only);
# 0-1 BFS: tile move costs 1, blank move costs 0 (relaxed, so additive bound holds);
# key = blank<<(4*n) | sum pos(tile_k)<<(4*k), table value = md(group) + delta
AGROUP = [3]*16; ASLOT = [0]*16
for t in range(1, 5):
    AGROUP[t] = 0; ASLOT[t] = t-1
for t in range(6, 11):
    AGROUP[t] = 1; ASLOT[t] = t-6
for t in range(11, 16):
    AGROUP[t] = 2; ASLOT[t] = t-11
APOW = ((1, 16, 256, 4096), (1, 16, 256, 4096, 65536),
        (1, 16, 256, 4096, 65536), (1,))
ANSHIFT = (16, 20, 20, 4)

MD = [0]*256
for tile in range(1, 16):
    gr, gc = divmod(tile-1, 4)
    for pos in range(16):
        r, c = divmod(pos, 4)
        MD[tile*16+pos] = abs(r-gr)+abs(c-gc)

NEI = []
for i in range(16):
    r, c = divmod(i, 4)
    m = []
    if r > 0: m.append(i-4)
    if r < 3: m.append(i+4)
    if c > 0: m.append(i-1)
    if c < 3: m.append(i+1)
    NEI.append(tuple(m))

def nibval(kind, raw, key):
    if kind:
        b = raw[key >> 1]
        return (b >> 4) if (key & 1) else (b & 15)
    return raw[key]

def init_state(board, tabs):
    pos = [0]*16
    for p, t in enumerate(board):
        if t: pos[t] = p
    pos[0] = board.index(0)
    ka = [0, 0, 0, 0]; mda = [0, 0, 0, 0]
    for t in range(1, 16):
        p = pos[t]
        gi = AGROUP[t]
        ka[gi] += p * APOW[gi][ASLOT[t]]
        mda[gi] += MD[t*16+p]
    bl = pos[0]
    gva = [mda[gi] + (nibval(tabs[gi][0], tabs[gi][1], ka[gi] + (bl << ANSHIFT[gi])) if gi < 3 else 0) for gi in range(4)]
    skey = 0
    for t in range(1, 16):
        skey += pos[t] << SHIFT[t]
    par = 0
    for i in range(16):
        vi = board[i]
        if vi:
            for j in range(i+1, 16):
                if board[j] and board[j] < vi:
                    par ^= 1
    par ^= (15 - pos[0]) & 1
    return pos, ka, mda, gva, skey, par

def solve(board, tabs):
    pos, ka, mda, gva, skey, par = init_state(board, tabs)
    ha = gva[0] + gva[1] + gva[2] + gva[3]
    start = ha
    if start == 0:
        return 0
    if (start ^ par) & 1:
        start += 1

    def dfs(pb, g, bound, ha, last, skey, b0):
        min_over = INF
        for p in NEI[pb]:
            if p == last:
                continue
            t = board[p]
            dmd = MD[t*16+pb] - MD[t*16+p]
            gi = AGROUP[t]
            pw = APOW[gi][ASLOT[t]]
            sh = ANSHIFT[gi]
            k0 = ka[gi]; v0 = gva[gi]; m0 = mda[gi]
            nk = k0 - p * pw + pb * pw + (p << sh)
            nm = m0 + dmd
            if gi < 3:
                b = tabs[gi][1][nk >> 1]
                nv = nm + ((b >> 4) if (nk & 1) else (b & 15))
            else:
                nv = nm
            nh = ha - v0 + nv
            ng = g + 1
            if ng + nh <= bound:
                if nh == 0:
                    return 0
                sk = skey + ((pb - p) << SHIFT[t])
                og = seen.get(sk, 99)
                if og <= ng:
                    continue
                seen[sk] = ng
                board[pb] = t
                board[p] = 0
                pos[t] = pb
                ka[gi] = nk - (p << sh); mda[gi] = nm; gva[gi] = nv
                r = dfs(p, ng, bound, nh, pb, sk, p)
                pos[t] = p
                board[p] = t
                board[pb] = 0
                ka[gi] = k0; mda[gi] = m0; gva[gi] = v0
                if r == 0:
                    return 0
                if r < min_over:
                    min_over = r
            else:
                ov = ng + nh - bound
                if ov < min_over:
                    min_over = ov
        return min_over

    bound = start
    while True:
        seen = {}
        r = dfs(pos[0], 0, bound, ha, -1, skey, pos[0])
        if r == 0:
            return bound
        bound += (r + 1) & ~1

def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    fn = os.listdir(in_dir)[0]
    tabs = load_tables()
    with open(os.path.join(in_dir, fn), 'r') as f:
        toks = f.read().split()
    outs = []
    for i in range(0, len(toks), 16):
        board = [int(x) for x in toks[i:i+16]]
        outs.append(str(solve(board, tabs)))
    out_name = fn[:-3] + '.out' if fn.endswith('.in') else fn
    with open(os.path.join(out_dir, out_name), 'w') as f:
        f.write('\n'.join(outs) + '\n')

main()
