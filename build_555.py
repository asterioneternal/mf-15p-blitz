import lzma, base64, json, time, sys
from collections import deque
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
PARTS=[(1,2,3,4,5),(6,7,8,9,10),(11,12,13,14,15)]
gi=int(sys.argv[1])
part=PARTS[gi]
t0=time.time()
n=len(part)
sh=4*n
size=16**(n+1)
dist=bytearray(b'\xff'*size)
goal=sum((t-1)<<(4*k) for k,t in enumerate(part)) | (15<<sh)
dist[goal]=0
dq=deque([goal])
POW=[1<<(4*k) for k in range(n)]
NEIB=NEI
while dq:
    key=dq.popleft()
    d=dist[key]
    blank=key>>sh
    for q in NEIB[blank]:
        found=-1
        for k in range(n):
            if ((key>>4*k)&15)==q:
                found=k; break
        if found>=0:
            nk=key - q*POW[found] + blank*POW[found] + ((q-blank)<<sh)
            if dist[nk]==255:
                dist[nk]=d+1
                dq.append(nk)
        else:
            nk=key+((q-blank)<<sh)
            if dist[nk]==255:
                dist[nk]=d
                dq.appendleft(nk)
print('bfs done', part, round(time.time()-t0), flush=True)
deltas=bytearray(size); bad=0; mx=0
for key in range(size):
    pos=[(key>>4*k)&15 for k in range(n)]
    if len(set(pos))<n: continue
    blank=key>>sh
    if blank in pos: continue
    md=sum(MD[part[k]*16+pos[k]] for k in range(n))
    dv=dist[key]-md
    if dv<0: bad+=1; dv=0
    if dv>mx: mx=dv
    deltas[key]=dv if dv<16 else 15
print('deltas done max', mx, 'bad', bad, round(time.time()-t0), flush=True)
packed=bytearray((size+1)//2)
for key in range(0,size,2):
    packed[key>>1]=deltas[key] | (deltas[key+1]<<4)
blob=lzma.compress(bytes(packed), preset=9|lzma.PRESET_EXTREME)
print('packed', len(blob), 'bytes', round(time.time()-t0), flush=True)
with open(f'/tmp/t555_a{gi}.b64','w') as f:
    f.write(base64.b64encode(blob).decode())
print('DONE', part, round(time.time()-t0), flush=True)
