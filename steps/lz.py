"""The game's byte compression: an escape byte, then distance and length (escape twice = the byte itself)."""
import struct
def dec(b,n=None):
  e=b[0];i=1;o=bytearray();z=len(b)
  while i<z and (n is None or len(o)<n):
    c=b[i];i+=1
    if c!=e:o.append(c);continue
    d=b[i];i+=1
    if d==e:o.append(e);continue
    if d>e:d-=1
    l=b[i];i+=1;s=len(o)-d
    if s<0:raise ValueError('bad compressed data')
    if d<l:raise ValueError('a copy overlaps its source: the game cannot read this')
    o+=o[s:s+l]
  return bytes(o),i
def enc(d):
  """The console copies in blocks, so a copy must never overlap its source: length <= distance. The game's own files keep to that too."""
  f=[0]*256
  for c in d:f[c]+=1
  e=min(range(256),key=lambda k:f[k]);o=bytearray([e]);i=0;n=len(d);last={}
  while i<n:
    best=0;bd=0;L=last.get(d[i:i+4])
    if L and i+4<=n:
      k=0
      while L[k:k+1] and i-L[k]>254:k+=1
      del L[:k]
      for p in L:      # farthest first: only those can be long
        q=min(i-p,240,n-i)
        if q<=best:break
        if d[p:p+q]==d[i:i+q]:best,bd=q,i-p;break
        if best and d[p:p+best+1]!=d[i:i+best+1]:continue
        l=best
        while l<q and d[p+l]==d[i+l]:l+=1
        if l>best:best,bd=l,i-p
    if best>=4:o+=bytes([e,bd+1 if bd>=e else bd,best]);j=i+best
    else:
      o+=bytes([e,e]) if d[i]==e else d[i:i+1];j=i+1
    for i in range(i,j):last.setdefault(d[i:i+4],[]).append(i)
    i+=1
  return bytes(o)
def load(d):
  """a data/*.LzSS.BIN file"""
  z,u,c=struct.unpack_from('<III',d);return dec(d[12:12+c],u)[0]
def save(d):x=enc(d);return struct.pack('<III',0,len(d),len(x))+x
