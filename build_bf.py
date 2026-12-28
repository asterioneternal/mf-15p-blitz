import lzma, base64, json, time, sys
from collections import deque
# blank-free additive PDB: state = positions of group tiles among 16 cells
# (standard relaxation: value = min moves for group to goal, blank ignored)
NEI=[]
for i in range(16):
    r,c=divmod(i,4); m=[]
    if r>0: m.append(i-4)
    if r<3: m.append(i+4)
    if c>0: m.append(i-1)
    if c<3: m.append(i+1)
    NEI.append(tuple(m))
MD=[0]*256
for tile in range(1,16):
    gr,gc=divmod(tile-1,4)
    for pos in range(16):
        r,c=divmod(pos,4); MD[tile*16+pos]=abs(r-gr)+abs(c-gc)

def bfs5(part):
    n=len(part); t0=time.time()
    size=16**n
    dist=bytearray(b'\xff'*size)
    goal=sum((t-1)<<(4*k) for k,t in enumerate(part))
    dist[goal]=0
    dq=deque([goal])
    POW=[1<<(4*k) for k in range(n)]
    while dq:
        key=dq.popleft()
        d=dist[key]
        for k in range(n):
            p=(key>>4*k)&15
            for q in NEI[p]:
                # target cell must be free of other group tiles (linear conflicts captured)
                occupied=False
                for j in range(n):
                    if j!=k and ((key>>4*j)&15)==q:
                        occupied=True; break
                if occupied: continue
                nk=key - p*POW[k] + q*POW[k]
                if dist[nk]==255:
                    dist[nk]=d+1
                    dq.append(nk)
    print('bfs done', part, round(time.time()-t0), flush=True)
    deltas=bytearray(size); bad=0; mx=0
    for key in range(size):
        pos=[(key>>4*k)&15 for k in range(n)]
        if len(set(pos))<n: continue
        md=sum(MD[part[k]*16+pos[k]] for k in range(n))
        dv=dist[key]-md
        if dv<0: bad+=1; dv=0
        if dv>mx: mx=dv
        deltas[key]=dv if dv<16 else 15
    print('deltas max', mx, 'bad', bad, flush=True)
    packed=bytearray((size+1)//2)
    for key in range(0,size,2):
        packed[key>>1]=deltas[key] | (deltas[key+1]<<4)
    blob=lzma.compress(bytes(packed), preset=9|lzma.PRESET_EXTREME)
    print('packed', len(blob), flush=True)
    return blob

which=sys.argv[1]
if which=='555':
    PARTS=[(1,2,3,4,5),(6,7,8,9,10),(11,12,13,14,15)]
else:
    PARTS=[(1,2,3,4,5,6),(7,8,9,10,11,12),(13,14,15)]
out={}
for gi,part in enumerate(PARTS):
    blob=bfs5(part)
    out[f'a{gi}']=base64.b64encode(blob).decode()
    out[f'a{gi}_nib']=True
json.dump(out, open(f'/tmp/bf_{which}.json','w'))
print('ALLDONE', which, flush=True)
