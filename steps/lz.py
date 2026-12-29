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
    if d>=l:o+=o[s:s+l]
    else:
      for k in range(l):o.append(o[s+k])
  return bytes(o),i
def enc(d):
  f=[0]*256
  for c in d:f[c]+=1
  e=min(range(256),key=lambda k:f[k]);o=bytearray([e]);i=0;n=len(d);last={}
  while i<n:
    best=0;bd=0
    if i+4<=n:
      k=d[i:i+4]
      for p in reversed(last.get(k,())):
        q=i-p
        if q>254:break
        l=4;m=min(255,n-i)
        while l<m and d[p+l]==d[i+l]:l+=1
        if l>best:best,bd=l,q
        if best>=m:break
    if best>=4:o+=bytes([e,bd+1 if bd>=e else bd,best]);j=i+best
    else:
      o+=bytes([e,e]) if d[i]==e else d[i:i+1];j=i+1
    while i<j:
      if i+4<=n:
        L=last.setdefault(d[i:i+4],[]);L.append(i)
        if len(L)>40:del L[:20]
      i+=1
  return bytes(o)
def load(d):
  """a data/*.LzSS.BIN file"""
  z,u,c=struct.unpack_from('<III',d);return dec(d[12:12+c],u)[0]
def save(d):x=enc(d);return struct.pack('<III',0,len(d),len(x))+x
