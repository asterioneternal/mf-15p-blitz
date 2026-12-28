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

def build(part):
    n=len(part); t0=time.time()
    sh=4*n
    size=16**(n+1)
    dist=bytearray(b'\xff'*size)
    goal=sum((t-1)<<(4*k) for k,t in enumerate(part)) | (15<<sh)
    dist[goal]=0
    dq=deque([goal])
    POW=[1<<(4*k) for k in range(n)]
    while dq:
        key=dq.popleft()
        d=dist[key]
        blank=key>>sh
        for q in NEI[blank]:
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
    deltas=bytearray(size); mx=0
    for key in range(size):
        pos=[(key>>4*k)&15 for k in range(n)]
        if len(set(pos))<n: continue
        blank=key>>sh
        if blank in pos: continue
        md=sum(MD[part[k]*16+pos[k]] for k in range(n))
        dv=dist[key]-md
        if dv<0: dv=0
        if dv>mx: mx=dv
        deltas[key]=dv if dv<16 else 15
    packed=bytearray((size+1)//2)
    for key in range(0,size,2):
        packed[key>>1]=deltas[key] | (deltas[key+1]<<4)
    blob=lzma.compress(bytes(packed), preset=9|lzma.PRESET_EXTREME)
    print(part, 'max', mx, 'packed', len(blob), round(time.time()-t0), flush=True)
    return blob

which=sys.argv[1]
if which=='443':
    PARTS=[(1,2,3,4),(5,6,7,8),(9,10,11,12),(13,14,15)]
elif which=='4533':
    PARTS=[(1,2,3,4,5),(6,7,8,9),(10,11,12),(13,14,15)]
out={}
for gi,part in enumerate(PARTS):
    blob=build(part)
    out[f'a{gi}']=base64.b64encode(blob).decode()
    out[f'a{gi}_nib']=True
json.dump(out, open(f'/tmp/ba_{which}.json','w'))
print('ALLDONE', which, flush=True)
