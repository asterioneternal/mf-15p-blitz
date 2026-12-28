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
        raw = lzma.decompress(base64.b64decode(j[f'g{gi}']))
        tabs.append((bool(j.get(f'g{gi}_nib')), raw))
    for pre in ('r', 'c'):
        for gi in range(4):
            raw = lzma.decompress(base64.b64decode(j[f'{pre}{gi}']))
            tabs.append((bool(j.get(f'{pre}{gi}_nib')), raw))
    return tabs

# division 1: additive 6-6-3 relaxed
GROUP_OF = [0]*16
SLOT = [0]*16
for t in range(1, 7):
    GROUP_OF[t] = 0; SLOT[t] = t-1
for t in range(7, 13):
    GROUP_OF[t] = 1; SLOT[t] = t-7
for t in range(13, 16):
    GROUP_OF[t] = 2; SLOT[t] = t-13
POW = ((1, 16, 256, 4096, 65536, 1048576),
       (1, 16, 256, 4096, 65536, 1048576),
       (1, 16, 256))
# divisions 2/3: blank-aware 4-4-4-3 on rows (r0..r3) and columns (c0..c3);
# table key = blank<<(4*n) | sum pos(tile_k)<<(4*k), value = md + delta
RGROUP = [0]*16; RSLOT = [0]*16
for t in range(1, 5):
    RGROUP[t] = 0; RSLOT[t] = t-1
for t in range(5, 9):
    RGROUP[t] = 1; RSLOT[t] = t-5
for t in range(9, 13):
    RGROUP[t] = 2; RSLOT[t] = t-9
for t in range(13, 16):
    RGROUP[t] = 3; RSLOT[t] = t-13
CGROUP = [0]*16; CSLOT = [0]*16
for t in (1, 5, 9, 13):
    CGROUP[t] = 0; CSLOT[t] = (t-1) // 4
for t in (2, 6, 10, 14):
    CGROUP[t] = 1; CSLOT[t] = (t-2) // 4
for t in (3, 7, 11, 15):
    CGROUP[t] = 2; CSLOT[t] = (t-3) // 4
for t in (4, 8, 12):
    CGROUP[t] = 3; CSLOT[t] = (t-4) // 4
BPOW = ((1, 16, 256, 4096), (1, 16, 256, 4096), (1, 16, 256, 4096), (1, 16, 256))
RNSHIFT = (16, 16, 16, 12)
CNSHIFT = (16, 16, 16, 12)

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
    """returns pos, k6, gv6, kr, gvr, kc, gvc, skey, par"""
    pos = [0]*16
    for p, t in enumerate(board):
        if t: pos[t] = p
    pos[0] = board.index(0)
    k6 = [0, 0, 0]; md6 = [0, 0, 0]
    kr = [0, 0, 0, 0]; mdr = [0, 0, 0, 0]
    kc = [0, 0, 0, 0]; mdc = [0, 0, 0, 0]
    for t in range(1, 16):
        p = pos[t]
        gi = GROUP_OF[t]
        k6[gi] += p * POW[gi][SLOT[t]]
        md6[gi] += MD[t*16+p]
        gi2 = RGROUP[t]
        kr[gi2] += p * BPOW[gi2][RSLOT[t]]
        mdr[gi2] += MD[t*16+p]
        gi3 = CGROUP[t]
        kc[gi3] += p * BPOW[gi3][CSLOT[t]]
        mdc[gi3] += MD[t*16+p]
    for gi in range(3):
        k6[gi] = k6[gi]  # keys only; md kept separately
    for gi in range(4):
        kr[gi] = kr[gi]  # tile part only; blank added at lookup time
        kc[gi] = kc[gi]
    gv6 = [md6[gi] + nibval(tabs[gi][0], tabs[gi][1], k6[gi]) for gi in range(3)]
    bl = pos[0]
    gvr = [mdr[gi] + nibval(tabs[3+gi][0], tabs[3+gi][1], kr[gi] + (bl << RNSHIFT[gi])) for gi in range(4)]
    gvc = [mdc[gi] + nibval(tabs[7+gi][0], tabs[7+gi][1], kc[gi] + (bl << CNSHIFT[gi])) for gi in range(4)]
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
    return pos, k6, md6, gv6, kr, gvr, kc, gvc, skey, par

def solve(board, tabs):
    pos, k6, md6, gv6, kr, gvr, kc, gvc, skey, par = init_state(board, tabs)
    mdr = [0, 0, 0, 0]
    mdc = [0, 0, 0, 0]
    for t in range(1, 16):
        gi2 = RGROUP[t]; gi3 = CGROUP[t]
        mdr[gi2] += MD[t*16+pos[t]]
        mdc[gi3] += MD[t*16+pos[t]]
    h6 = gv6[0] + gv6[1] + gv6[2]
    hr = gvr[0] + gvr[1] + gvr[2] + gvr[3]
    hc = gvc[0] + gvc[1] + gvc[2] + gvc[3]
    start = h6 if h6 >= hr and h6 >= hc else (hr if hr >= hc else hc)
    if start == 0:
        return 0
    if (start ^ par) & 1:
        start += 1

    def dfs(pb, g, bound, h6, hr, hc, last, skey, b0):
        min_over = INF
        for p in NEI[pb]:
            if p == last:
                continue
            t = board[p]
            dmd = MD[t*16+pb] - MD[t*16+p]
            # division 1
            gi = GROUP_OF[t]
            kind, raw = tabs[gi]
            pw = POW[gi][SLOT[t]]
            k0 = k6[gi]; m0 = md6[gi]; v0 = gv6[gi]
            nk = k0 + (pb - p) * pw
            nm = m0 + dmd
            n6v = nm + nibval(kind, raw, nk)
            n6 = h6 - v0 + n6v
            # division 2 (rows): tile p->pb, blank b0->p
            gi2 = RGROUP[t]
            kind2, raw2 = tabs[3+gi2]
            pw2 = BPOW[gi2][RSLOT[t]]
            sh2 = RNSHIFT[gi2]
            k20 = kr[gi2]; v20 = gvr[gi2]; mdr0 = mdr[gi2]
            nk2 = k20 - p * pw2 + pb * pw2 + (p << sh2)
            nm2 = mdr[gi2] + dmd
            n2v = nm2 + nibval(kind2, raw2, nk2)
            n2 = hr - v20 + n2v
            # division 3 (cols)
            gi3 = CGROUP[t]
            kind3, raw3 = tabs[7+gi3]
            pw3 = BPOW[gi3][CSLOT[t]]
            sh3 = CNSHIFT[gi3]
            k30 = kc[gi3]; v30 = gvc[gi3]; mdc0 = mdc[gi3]
            nk3 = k30 - p * pw3 + pb * pw3 + (p << sh3)
            nm3 = mdc[gi3] + dmd
            n3v = nm3 + nibval(kind3, raw3, nk3)
            n3 = hc - v30 + n3v
            if n6 >= n2 and n6 >= n3:
                nh = n6
            elif n2 >= n3:
                nh = n2
            else:
                nh = n3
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
                k6[gi] = nk; md6[gi] = nm; gv6[gi] = n6v
                kr[gi2] = nk2 - (p << sh2); mdr[gi2] = nm2; gvr[gi2] = n2v
                kc[gi3] = nk3 - (p << sh3); mdc[gi3] = nm3; gvc[gi3] = n3v
                r = dfs(p, ng, bound, n6, n2, n3, pb, sk, p)
                pos[t] = p
                board[p] = t
                board[pb] = 0
                k6[gi] = k0; md6[gi] = m0; gv6[gi] = v0
                kr[gi2] = k20; mdr[gi2] = mdr0; gvr[gi2] = v20
                kc[gi3] = k30; mdc[gi3] = mdc0; gvc[gi3] = v30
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
        r = dfs(pos[0], 0, bound, h6, hr, hc, -1, skey, pos[0])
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
