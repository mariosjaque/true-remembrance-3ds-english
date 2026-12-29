"""Reads and writes MOFLEX containers laid out like the videos of this game (4096-byte blocks, no padding).
Only the pictures change; sound, order and times stay those of the original."""
import struct
BS=4096
def header(d,p):
  q=p+14
  while 1:
    t,s=d[q],d[q+1];q+=2+s
    if t==0:return int.from_bytes(d[p+4:p+12],'big'),q
def blocks(d):
  """[(offset, sync time or None, counter, [(stream, last piece, (v1, time) or None, size, offset)])]"""
  p=0;B=[]
  while p<len(d):
    b0=p;ts=None
    if d[p:p+2]==b'L2':ts,p=header(d,p)
    c=d[p]>>2;assert d[p]&3==1,'other block layout';p+=1;ch=[]
    while p<b0+BS and p<len(d):
      if d[p]==0:p+=1;break
      v=int.from_bytes(d[p:p+20].ljust(20,b'\0'),'big');n=160
      def rb(k):
        nonlocal n;n-=k;return v>>n&(1<<k)-1
      def un():
        k=1
        while not rb(1):k+=1
        return k
      st=rb(un());e=rb(1);inf=None
      if e:v1=rb(un());sg=rb(1);t=rb(2*un()+26);inf=(v1,-t if sg else t)
      z=rb(13)+1;p+=(160-n+7)//8;ch.append((st,e,inf,z,p));p+=z
    B.append((b0,ts,c,ch))
  return B
def packets(d,B=None):
  """[(stream, data, absolute time)] in file order"""
  o=[];part={};seg=0
  for _,ts,_,ch in B or blocks(d):
    if ts is not None:seg=ts
    for st,e,inf,z,p in ch:
      part.setdefault(st,bytearray()).extend(d[p:p+z])
      if e:o.append((st,bytes(part.pop(st)),seg+inf[1]))
  return o
def chunk(st,end,v1,rel,size):
  v=n=0
  def w(x,k):
    nonlocal v,n;v=v<<k|x;n+=k
  k=max(1,st.bit_length());w(1,k);w(st,k);w(int(end),1)
  if end:
    k=max(1,v1.bit_length());w(1,k);w(v1,k);w(int(rel<0),1);c=1
    while abs(rel)>=1<<(2*c+26):c+=1
    w(1,c);w(abs(rel),2*c+26)
  w(size-1,13);w(0,-n%8);return v.to_bytes(n//8,'big')
def mux(P,desc,total,dur,small=1):
  # a key frame starts a segment and ends its block; 90 frames without one start one too, dated 3 s after the last
  """P: packets() without the seek table"""
  nxt=lambda c:c%63+1
  def run(tab,cnt):
    o=bytearray();start=0;closed=False;seg=1
    def begin(sync=None):
      nonlocal start,closed,seg;start=len(o);closed=False
      if sync is not None:seg=sync;c=(sync^sync>>16^sync>>32^sync>>48)&0xffff^0xaaaa;o.extend(b'L2'+c.to_bytes(2,'big')+sync.to_bytes(8,'big')+(BS-1).to_bytes(2,'big')+desc)
      o.append(cnt<<2|1)
    def stop():
      nonlocal closed
      if not closed and len(o)<start+BS:o.append(0)
      closed=True
    def put(st,data,rel,v1):
      off=0
      if closed:begin()
      M=len(chunk(st,0,0,0,1))
      while 1:
        R=start+BS-len(o);r=len(data)-off
        if R<=0:begin();continue
        h=chunk(st,1,v1,rel,min(r,8192))
        if len(h)+r<=R and r<=8192:o.extend(h+data[off:]);return
        n=min(R-M,8192,r-1)
        if n>=small:o.extend(chunk(st,0,0,0,n)+data[off:off+n]);off+=n
        else:o.append(0);begin()
    begin(1);put(2,tab,0,0);stop();S=[];f=0
    last=0;key=lambda p:p[0]==0 and p[1][1]&0x80
    for i,p in enumerate(P):
      st,data,t=p;k=key(p);sync=k or st==0 and f-last==90
      if sync:
        if i:stop()
        cnt=nxt(cnt);last=f
        if k:S.append((f,t,len(o)))
        begin(t if k else seg+3000000)
      put(st,data,t-seg,int(st==0 and not k))
      if k:stop()
      f+=st==0
    stop();return o,struct.pack('<4I',len(S),total,dur,0)+b''.join(struct.pack('<3Q',*x) for x in S)
  o,tab=run(bytes(16+24*sum(p[0]==0 and p[1][1]>>7 for p in P)),FIRST);o,again=run(tab,FIRST);assert tab==again;return bytes(o)
FIRST=2
def rebuild(d,new=None):
  global FIRST
  B=blocks(d);P=packets(d,B);FIRST=B[0][2];desc=d[14:header(d,0)[1]];_,total,dur,_=struct.unpack_from('<4I',P[0][1]);P=P[1:]
  if new is not None:
    it=iter(new);P=[(0,next(it),p[2]) if p[0]==0 else p for p in P];assert next(it,None) is None
  return mux(P,desc,total,dur)
