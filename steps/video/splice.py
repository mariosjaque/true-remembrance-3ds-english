"""Encodes only the changed stretches of a video and keeps every other picture packet of the original.
usage: splice.py <drawn.mkv> <original.moflex> <other original.moflex> <out.moflex> <MoflexTool command...>
Each stretch gets the best quality whose 1-, 5-, 30- and 90-frame peaks stay under those of the game's two videos."""
import subprocess,sys,numpy as np
import moflex
from common import read,write
Q=[(12,13),(14,16),(17,19),(20,22),(24,27),(28,32),(33,38),(39,45),(46,54)]
mkv,ref,other,out,*tool=sys.argv[1:]
pic=lambda p:[x[1] for x in moflex.packets(open(p,'rb').read()) if x[0]==0]
V=pic(ref);N=len(V);WIN=(1,5,30,90);peak=lambda z,n:int(np.convolve(z,np.ones(n),'valid').max()) if len(z)>=n else 0
LIM={n:max(peak([len(x) for x in v],n) for v in(V,pic(other))) for n in WIN}
new=read(mkv);old=read(ref);assert len(new)==len(old)==N
key=[i for i,x in enumerate(V) if x[1]&0x80]+[N];S=[]
for a,b in zip(key,key[1:]):
  if any(not np.array_equal(new[i],old[i]) for i in range(a,b)):
    if S and S[-1][1]==a and min(b-a,S[-1][1]-S[-1][0])<60:S[-1][1]=b
    else:S.append([a,b])
print('peaks allowed',LIM,flush=True)
for a,b in S:
  write('part.mkv',(new[i] for i in range(a,b)))
  for q,pq in Q:
    r=subprocess.run([*tool,'encode','part.mkv','-o','part.moflex','--size','400x240','--stereo','none','--no-audio','--gop','300','-q',str(q),'--pq',str(pq)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if r.returncode:print(r.stdout.decode('utf-8','replace')[-1500:]);sys.exit(1)
    P=pic('part.moflex');assert len(P)==b-a and P[0][1]&0x80,(len(P),b-a);T=V[:a]+P+V[b:];z=[len(x) for x in T[max(0,a-90):b+90]]
    if all(peak(z,n)<=LIM[n] for n in WIN):break
  else:sys.exit(f'frames {a}-{b} do not fit')
  print(f'frames {a}-{b}: quality {q}/{pq}, {sum(map(len,V[a:b]))} -> {sum(map(len,P))} bytes',flush=True);V=T
import os
for f in('part.mkv','part.moflex'):os.unlink(f)
d=open(ref,'rb').read();assert moflex.rebuild(d)==d,'self-test: the original could not be rebuilt'
r=moflex.rebuild(d,V);open(out,'wb').write(r);print('wrote',len(r),'bytes, original',len(d))
