import os, json, lzma, base64

INF = 1 << 30
SHIFT = [0]*16
for t in range(1, 16):
    SHIFT[t] = 4*(t-1)

BA = ()
BW = ()
APOW = ()
ASLOT = [0]*16
AGROUP = [0]*16

def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'tables.txt'), 'r') as f:
        j = json.loads(f.read())
    global BA, BW, APOW, ASLOT, AGROUP
    parts = j['groups']
    tabs = []
    APOW = tuple(tuple(1 << (4*k) for k in range(len(g))) for g in parts)
    BA = tuple(True for g in parts)
    BW = tuple(1 << (4*len(g)) for g in parts)
    ASLOT = [0]*16; AGROUP = [0]*16
    for gi, g in enumerate(parts):
        for k, t in enumerate(g):
            AGROUP[t] = gi; ASLOT[t] = k
    for gi in range(len(parts)):
        raw = lzma.decompress(base64.b64decode(j[f'a{gi}']))
        tabs.append(raw)
    wd = None
    if 'wk' in j:
        kraw = lzma.decompress(base64.b64decode(j['wk']))
        keys = [int.from_bytes(kraw[i*8:(i+1)*8], 'little') for i in range(len(kraw)//8)]
        vals = lzma.decompress(base64.b64decode(j['wv']))
        wd = dict(zip(keys, vals))
    return tabs, wd

def _wd_shift(r, g):
    return 2 + 3*(4*r + g)

WD_DELTA_V = [0]*(16*256)
WD_DELTA_H = [0]*(16*256)
for t in range(1, 16):
    gr, gc = divmod(t-1, 4)
    for p in range(16):
        pr, pc = divmod(p, 4)
        for pb in range(16):
            pbr, pbc = divmod(pb, 4)
            d = 0
            if pr != pbr:
                d += (1 << _wd_shift(pbr, gr)) - (1 << _wd_shift(pr, gr))
                d += p // 4 - pb // 4
            WD_DELTA_V[t*256 + p*16 + pb] = d
            d = 0
            if pc != pbc:
                d += (1 << _wd_shift(pbc, gc)) - (1 << _wd_shift(pc, gc))
                d += pc - pbc
            WD_DELTA_H[t*256 + p*16 + pb] = d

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

def init_state(board, tabs, wd):
    pos = [0]*16
    for p, t in enumerate(board):
        if t: pos[t] = p
    pos[0] = board.index(0)
    ng = len(tabs)
    ka = [0]*ng; mda = [0]*ng
    kv = 0; kh = 0
    for p, t in enumerate(board):
        r, c = divmod(p, 4)
        if t:
            gr, gc = divmod(t-1, 4)
            kv += 1 << _wd_shift(r, gr)
            kh += 1 << _wd_shift(c, gc)
            gi = AGROUP[t]
            ka[gi] += p * APOW[gi][ASLOT[t]]
            mda[gi] += MD[t*16+p]
    br = pos[0] // 4
    bc = pos[0] % 4
    kv += br; kh += bc
    bl = pos[0]
    gva = []
    blc = (bl >> 3) * 4 + (bl & 3)  # row-band x col code
    for gi in range(ng):
        key = ka[gi] + (blc * BW[gi])
        b = tabs[gi][key >> 1]
        gva.append(mda[gi] + ((b >> 4) if (key & 1) else (b & 15)))
    hw = (wd[kv] + wd[kh]) if wd is not None else 0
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
    return pos, ka, mda, gva, kv, kh, hw, skey, par

def solve(board, tabs, wd):
    pos, ka, mda, gva, kv, kh, hw, skey, par = init_state(board, tabs, wd)
    ha = sum(gva)
    start = ha if ha >= hw else hw
    if start == 0:
        return 0
    if (start ^ par) & 1:
        start += 1
    use_wd = wd is not None
    ng = len(tabs)

    seen = {}
    def dfs(pb, g, bound, ha, hw, kv, kh, last, skey, b0,
            board=board, tabs=tabs, wd=wd, ka=ka, mda=mda, gva=gva,
            MD=MD, SHIFT=SHIFT,
            seen=seen, NEI=NEI, INF=INF,
            DVT=WD_DELTA_V, DHT=WD_DELTA_H, use_wd=use_wd, ng=ng):
        min_over = INF
        kids = []
        for p in NEI[pb]:
            if p == last:
                continue
            t = board[p]
            dmd = MD[t*16+pb] - MD[t*16+p]
            gi = AGROUP[t]
            pw = APOW[gi][ASLOT[t]]
            k0 = ka[gi]; v0 = gva[gi]; m0 = mda[gi]
            nk = k0 - p * pw + pb * pw + (p >> 3) * 4 * BW[gi] + ((p & 3) << 20)
            nm = m0 + dmd
            b = tabs[gi][nk >> 1]
            nv = nm + ((b >> 4) if (nk & 1) else (b & 15))
            nha = ha - v0 + nv
            ng2 = g + 1
            if ng2 + nha > bound:
                if ng2 + nha - bound < min_over:
                    min_over = ng2 + nha - bound
                continue
            if use_wd:
                idx = t*256 + p*16 + pb
                nkv = kv + DVT[idx]
                nkh = kh + DHT[idx]
                nhw = wd[nkv] + wd[nkh]
                nh = nha if nha >= nhw else nhw
            else:
                nkv = kv; nkh = kh; nhw = 0
                nh = nha
            kids.append((nh, ng2, p, t, gi, nk, nm, nv, k0, v0, m0, nkv, nkh, nha, nhw))
        kids.sort()
        for nh, ng2, p, t, gi, nk, nm, nv, k0, v0, m0, nkv, nkh, nha, nhw in kids:
            if nh == 0:
                return 0
            if ng2 + nh > bound:
                ov = ng2 + nh - bound
                if ov < min_over:
                    min_over = ov
                continue
            sk = skey + ((pb - p) << SHIFT[t])
            og = seen.get(sk, 99)
            if og <= ng2:
                continue
            seen[sk] = ng2
            board[pb] = t
            board[p] = 0
            pos[t] = pb
            ka[gi] = nk - (p >> 3) * 4 * BW[gi] - ((p & 3) << 20); mda[gi] = nm; gva[gi] = nv
            r = dfs(p, ng2, bound, nha, nhw, nkv, nkh, pb, sk, p)
            pos[t] = p
            board[p] = t
            board[pb] = 0
            ka[gi] = k0; mda[gi] = m0; gva[gi] = v0
            if r == 0:
                return 0
            if r < min_over:
                min_over = r
        return min_over

    bound = start
    while True:
        seen.clear()
        r = dfs(pos[0], 0, bound, ha, hw, kv, kh, -1, skey, pos[0])
        if r == 0:
            return bound
        bound += (r + 1) & ~1

def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    fn = sorted(f for f in os.listdir(in_dir) if f.endswith('.in'))[0]
    tabs, wd = load_tables()
    with open(os.path.join(in_dir, fn), 'r') as f:
        toks = f.read().split()
    outs = []
    for i in range(0, len(toks), 16):
        board = [int(x) for x in toks[i:i+16]]
        outs.append(str(solve(board, tabs, wd)))
    out_name = fn[:-3] + '.out'
    with open(os.path.join(out_dir, out_name), 'w') as f:
        f.write('\n'.join(outs) + '\n')

main()
