"""Walking distance table (vertical). Horizontal = same table on transposed board.
State: counts[r][g] = number of tiles in row r whose goal row is g (3 bits each),
plus blank row (2 bits). BFS from goal; each blank/tile swap between adjacent
rows costs 1 (one vertical tile move in the relaxed WD metric)."""
import lzma, base64, json, time
from collections import deque

t0 = time.time()
# key: pack 16 counts 3 bits + blank row
def pack(c, br):
    k = br
    for r in range(4):
        for g in range(4):
            k |= c[r][g] << (2 + 3*(4*r + g))
    return k

goal_c = [[4 if r == g else 0 for g in range(4)] for r in range(4)]
goal_c[3][3] = 3
goal = pack(goal_c, 3)
dist = {goal: 0}
dq = deque([goal])
while dq:
    k = dq.popleft()
    d = dist[k]
    br = k & 3
    c = [[(k >> (2 + 3*(4*r + g))) & 7 for g in range(4)] for r in range(4)]
    for nr in (br - 1, br + 1):
        if 0 <= nr <= 3:
            for g in range(4):
                if c[nr][g]:
                    c2 = [row[:] for row in c]
                    c2[nr][g] -= 1
                    c2[br][g] += 1
                    nk = pack(c2, nr)
                    if nk not in dist:
                        dist[nk] = d + 1
                        dq.append(nk)
print('wd states', len(dist), round(time.time() - t0), 's', flush=True)
mx = max(dist.values())
print('max dist', mx)
# serialize: sorted keys -> 8-byte each; values 1 byte
keys = sorted(dist)
kb = b''.join(k.to_bytes(8, 'little') for k in keys)
vb = bytes(dist[k] for k in keys)
kblob = base64.b64encode(lzma.compress(kb, preset=9)).decode()
vblob = base64.b64encode(lzma.compress(vb, preset=9)).decode()
print('kblob', len(kblob), 'vblob', len(vblob), round(time.time() - t0), 's')
json.dump({'wk': kblob, 'wv': vblob}, open('/tmp/wd.txt', 'w'), separators=(',', ':'))

def wd(board):
    # vertical: rows 0..3
    c = [[0]*4 for _ in range(4)]
    for p, t in enumerate(board):
        if t:
            r, g = divmod(p, 4)
            gr, _ = divmod(t - 1, 4)
            c[r][gr] += 1
    br = board.index(0) // 4
    return dist[pack(c, br)]

if __name__ == '__main__':
    tests = {
        'goal': list(range(1, 16)) + [0],
        'p1b3': [2, 13, 5, 0, 3, 8, 15, 12, 6, 9, 14, 11, 10, 7, 1, 4],
        'p3b4': [0, 13, 9, 1, 10, 15, 6, 11, 2, 3, 8, 5, 14, 12, 7, 4],
    }
    for name, b in tests.items():
        v = wd(b)
        bt = [b[i % 4 * 4 + i // 4] for i in range(16)]
        h = wd(bt)
        print(name, 'wd_v', v, 'wd_h', h, 'sum', v + h)
