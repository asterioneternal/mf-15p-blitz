import os, json, lzma, base64

INF = 1 << 30
SHIFT = [0] * 16
for t in range(1, 16):
    SHIFT[t] = 4 * (t - 1)

APOW = ()
BW = ()
ASLOT = [0] * 16
AGROUP = [0] * 16
MD = [0] * 256
for tile in range(1, 16):
    gr, gc = divmod(tile - 1, 4)
    for pos in range(16):
        r, c = divmod(pos, 4)
        MD[tile * 16 + pos] = abs(r - gr) + abs(c - gc)

NEI = []
for i in range(16):
    r, c = divmod(i, 4)
    m = []
    if r > 0: m.append(i - 4)
    if r < 3: m.append(i + 4)
    if c > 0: m.append(i - 1)
    if c < 3: m.append(i + 1)
    NEI.append(tuple(m))


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'tables.txt'), 'r') as f:
        j = json.loads(f.read())
    global APOW, BW, ASLOT, AGROUP
    parts = j['groups']
    tabs = []
    APOW = tuple(tuple(1 << (4 * k) for k in range(len(g))) for g in parts)
    BW = tuple(1 << (4 * len(g)) for g in parts)
    ASLOT = [0] * 16; AGROUP = [0] * 16
    for gi, g in enumerate(parts):
        for k, t in enumerate(g):
            AGROUP[t] = gi; ASLOT[t] = k
    for gi in range(len(parts)):
        raw = lzma.decompress(base64.b64decode(j[f'a{gi}']))
        tabs.append(raw)
    return tabs


# Precompute per-(tile, from p, blank pb) move record.
def build_move_records():
    MOVE = [None] * (16 * 256)
    for t in range(1, 16):
        gi = AGROUP[t]
        pw = APOW[gi][ASLOT[t]]
        bw = BW[gi]
        dmd_base = MD[t * 16]
        for p in range(16):
            for pb in range(16):
                if p == pb:
                    continue
                i = (t << 8) | (p << 4) | pb
                dmd = MD[t * 16 + pb] - MD[t * 16 + p]
                # new blank is p; blank code = (p>>3)*4*bw + (p&3)*bw (bw==1<<20)
                bcode = (p >> 3) * 4 * bw + ((p & 3) * bw)
                tt = pb * pw - p * pw
                MOVE[i] = (gi, dmd, tt + bcode, tt, (pb - p) << SHIFT[t])
    return MOVE

MOVE = None


def init_state(board, tabs):
    pos = [0] * 16
    for p, t in enumerate(board):
        if t: pos[t] = p
    pos[0] = board.index(0)
    ng = len(tabs)
    ka = [0] * ng; mda = [0] * ng
    for p, t in enumerate(board):
        if t:
            gi = AGROUP[t]
            ka[gi] += p * APOW[gi][ASLOT[t]]
            mda[gi] += MD[t * 16 + p]
    bl = pos[0]
    blc = (bl >> 3) * 4 + (bl & 3)
    gva = []
    for gi in range(ng):
        key = ka[gi] + (blc * BW[gi])
        b = tabs[gi][key >> 1]
        gva.append(mda[gi] + ((b >> 4) if (key & 1) else (b & 15)))
    skey = 0
    for t in range(1, 16):
        skey += pos[t] << SHIFT[t]
    par = 0
    for i in range(16):
        vi = board[i]
        if vi:
            for j in range(i + 1, 16):
                if board[j] and board[j] < vi:
                    par ^= 1
    par ^= (15 - pos[0]) & 1
    return pos, ka, mda, gva, skey, par


def solve(board, tabs):
    global MOVE
    if MOVE is None:
        MOVE = build_move_records()
    pos, ka, mda, gva, skey, par = init_state(board, tabs)
    ha = sum(gva)
    start = ha
    if start == 0:
        return 0
    if (start ^ par) & 1:
        start += 1
    ng = len(tabs)
    board = board  # local alias
    tabs0, tabs1, tabs2 = tabs[0], tabs[1], tabs[2]
    BW0, BW1, BW2 = BW[0], BW[1], BW[2]

    seen = {}

    def dfs(pb, g, bound, ha, last, skey,
            board=board, tabs0=tabs0, tabs1=tabs1, tabs2=tabs2,
            ka=ka, mda=mda, gva=gva,
            MD=MD, SHIFT=SHIFT, MOVE=MOVE,
            seen=seen, NEI=NEI, INF=INF):
        min_over = INF
        kids = []
        ka0, ka1, ka2 = ka[0], ka[1], ka[2]
        v0a, v1a, v2a = gva[0], gva[1], gva[2]
        for p in NEI[pb]:
            if p == last:
                continue
            t = board[p]
            i = (t << 8) | (p << 4) | pb
            gi, dmd, kk, tt, skd = MOVE[i]
            if gi == 0:
                nm = mda[0]
                tab = tabs0
            elif gi == 1:
                nm = mda[1]
                tab = tabs1
            else:
                nm = mda[2]
                tab = tabs2
            nm += dmd
            nk = ka[gi] + kk
            b = tab[nk >> 1]
            nv = nm + ((b >> 4) if (nk & 1) else (b & 15))
            if gi == 0:
                nha = ha - v0a + nv
            elif gi == 1:
                nha = ha - v1a + nv
            else:
                nha = ha - v2a + nv
            ng2 = g + 1
            if ng2 + nha > bound:
                if ng2 + nha - bound < min_over:
                    min_over = ng2 + nha - bound
                continue
            if nha == 0:
                return 0
            kids.append((nha, p, t, gi, nm, nv, nk, tt, skd))
        if len(kids) > 1:
            kids.sort()
        for nha, p, t, gi, nm, nv, nk, tt, skd in kids:
            ng2 = g + 1
            if nha == 0:
                return 0
            if ng2 + nha > bound:
                ov = ng2 + nha - bound
                if ov < min_over:
                    min_over = ov
                continue
            sk = skey + skd
            v = seen.get(sk, 63)
            og = v & 63
            if og <= ng2 and ((v >> 6) - og) >= (bound - ng2):
                continue
            seen[sk] = ng2 + (bound << 6)
            k0 = ka[gi]
            board[pb] = t
            board[p] = 0
            ka[gi] = k0 + tt
            m0 = mda[gi]; v0 = gva[gi]
            mda[gi] = nm; gva[gi] = nv
            r = dfs(p, ng2, bound, nha, pb, sk)
            ka[gi] = k0
            mda[gi] = m0; gva[gi] = v0
            board[p] = t
            board[pb] = 0
            if r == 0:
                return 0
            if r < min_over:
                min_over = r
        return min_over

    bound = start
    while True:
        seen.clear()
        r = dfs(pos[0], 0, bound, ha, -1, skey)
        if r == 0:
            return bound
        bound += (r + 1) & ~1


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    fn = sorted(f for f in os.listdir(in_dir) if f.endswith('.in'))[0]
    tabs = load_tables()
    with open(os.path.join(in_dir, fn), 'r') as f:
        toks = f.read().split()
    outs = []
    for i in range(0, len(toks), 16):
        board = [int(x) for x in toks[i:i + 16]]
        outs.append(str(solve(board, tabs)))
    out_name = fn[:-3] + '.out'
    with open(os.path.join(out_dir, out_name), 'w') as f:
        f.write('\n'.join(outs) + '\n')


main()
