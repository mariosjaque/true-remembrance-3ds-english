"""data/imageArcive.arc: a count, then name (64 bytes), size, compressed texture. Textures are ETC1A4 behind a 36-byte header."""
import struct
import numpy as np
import lz
START=0x80
def read(d):
  n=struct.unpack_from('<I',d,START)[0];p=START+4;r=[]
  for _ in range(n):z=struct.unpack_from('<I',d,p+64)[0];r.append([d[p:p+64],d[p+68:p+68+z]]);p+=68+z
  if p!=len(d):raise ValueError('unexpected archive layout')
  return r
def name(h):return h.split(b'\0')[0].decode('cp932').removeprefix('/temp/')
def write(d,r):return d[:START]+struct.pack('<I',len(r))+b''.join(h+struct.pack('<I',len(b))+b for h,b in r)
MOD=[[2,8],[5,17],[9,29],[13,42],[18,60],[24,80],[33,106],[47,183]]
P=[(x*4+y,x,y) for x in range(4) for y in range(4)]
def _colour(c):
  hi=c>>32;lo=c&0xffffffff;d=hi>>1&1;fl=hi&1;t=(hi>>5&7,hi>>2&7);b=[];o=np.zeros((4,4,3),np.uint8)
  for s in(24,16,8):
    x=hi>>s&255
    if d:a=x>>3;q=x&7;q=q-8 if q>3 else q;e=a+q&31;b.append((a<<3|a>>2,e<<3|e>>2))
    else:b.append(((x>>4)*17,(x&15)*17))
  for i,x,y in P:
    s=(y>=2) if fl else (x>=2);m=MOD[t[s]][lo>>i&1];m=-m if lo>>16+i&1 else m
    for k in range(3):o[y,x,k]=min(255,max(0,b[k][s]+m))
  return o
def _blocks(W,H):
  o=36
  for ty in range(0,H,8):
    for tx in range(0,W,8):
      for j in range(4):yield tx+(j&1)*4,ty+(j>>1)*4,o;o+=16
def decode(x):
  W,H=struct.unpack_from('<HH',x,20)
  if x[:4]!=b'CTPK' or x[4+12]!=13 or len(x)!=36+W*H:raise ValueError('unexpected texture')
  a=np.zeros((H,W,4),np.uint8);mem={}
  for X,Y,o in _blocks(W,H):
    b=x[o:o+16]
    if b not in mem:
      r=np.zeros((4,4,4),np.uint8);v=int.from_bytes(b[:8],'little')
      for i,xx,yy in P:r[yy,xx,3]=(v>>4*i&15)*17
      r[...,:3]=_colour(int.from_bytes(b[8:],'little'));mem[b]=r
    a[Y:Y+4,X:X+4]=mem[b]
  return a
def _half(px,wt,bases):
  best=None
  for q in bases:
    b=np.array(q,float)*17
    for t,(a,c) in enumerate(MOD):
      cand=np.clip(b[None]+np.array([a,c,-a,-c],float)[:,None],0,255);e=((px[:,None]-cand[None])**2).sum(2)*wt[:,None];i=e.argmin(1);s=e[np.arange(8),i].sum()
      if best is None or s<best[0]:best=(s,q,t,i)
  return best
def _enc(c,al):
  wt4=al/255+.004;best=None
  for fl in(0,1):
    H=[]
    for s in(0,1):
      pts=[(i,x,y) for i,x,y in P if ((y>=2) if fl else (x>=2))==bool(s)];px=np.array([c[y,x] for _,x,y in pts],float);wt=np.array([wt4[y,x] for _,x,y in pts]);m=(px*wt[:,None]).sum(0)/wt.sum();mid=(px.max(0)+px.min(0))/2
      H.append((pts,_half(px,wt,sorted({tuple(int(z) for z in np.clip(np.round((v+d)/17),0,15)) for v in(m,mid) for d in(-34,-17,0,17,34)}))))
    e=H[0][1][0]+H[1][1][0]
    if best is None or e<best[0]:best=(e,fl,H)
  _,fl,H=best;q0,q1=H[0][1][1],H[1][1][1];hi=0;lo=0
  for k,s in enumerate((24,16,8)):hi|=(q0[k]<<4|q1[k])<<s
  hi|=H[0][1][2]<<5|H[1][1][2]<<2|fl
  for pts,(_,_,_,ix) in H:
    for (i,_,_),z in zip(pts,ix):lo|=(int(z)&1)<<i|(int(z)>>1)<<16+i
  return hi<<32|lo
def encode(x,old,new):
  """writes only the 4x4 blocks that changed"""
  H,W=new.shape[:2];o=bytearray(x);mem={}
  for X,Y,p in _blocks(W,H):
    a=new[Y:Y+4,X:X+4]
    if (a==old[Y:Y+4,X:X+4]).all():continue
    k=a.tobytes()
    if k not in mem:
      A=0
      for i,xx,yy in P:A|=int(round(a[yy,xx,3]/17))<<4*i
      mem[k]=A.to_bytes(8,'little')+_enc(a[...,:3].astype(float),a[...,3].astype(float)).to_bytes(8,'little')
    o[p:p+16]=mem[k]
  return bytes(o)
