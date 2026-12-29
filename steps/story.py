"""Puts the English pages into the 3DS scripts. Page k of a script starts at Index[k]; Log[k] holds the picture and sound state there."""
import re,struct
import font,kag
from kag import CLICK
# script -> (0: PC version, 1: July Society patch, file)
FILES={'pro':(0,'scenario/pro.ks'),'ichi':(0,'scenario/ichi.ks'),'ni':(0,'scenario/ni.ks'),'san':(0,'scenario/san.ks'),'break':(0,'scenario/break.ks'),'yon':(0,'scenario/yon.ks'),
 'go':(0,'scenario/go.ks'),'roku':(0,'scenario/roku.ks'),'nana1':(0,'scenario/nana1.ks'),'nana2':(0,'scenario/nana2.ks'),'last':(0,'scenario/last.ks'),'omake':(1,'another.ks'),
 'staffComment0':(1,'staff1.ks'),'staffComment1':(1,'staff2.ks'),'staffComment2':(1,'staff3.ks'),'staffComment3':(1,'staff4.ks')}
NAMES={'クロメ':'Blackiris','ラ':'La','少女':'Girl','マール':'Mar','キョウ':'Rook','青年':'Young Man','少年':'Boy','マルシェロ':'Marcello','イーリャ':'Ilya','イリーナ':'Irina','女性':'Girl','リップス':'Lips','教官':'Professor','ミギテ':'Dexter',
 '老婦人':'Old Lady','医師':'Doctor','看護師':'Nurse','男性':'Man','店員':'Sales Clerk','アナライ':'Analye','背広の男':'Suited Man','老人':'Old Man','運転手':'Driver','軽い声':'Faint voice'}
SAME={'Woman':'Girl'}
WIDTH=274;ROWS=8;BYTES=360;REC=332
LEN={0:1,1:1,6:3,7:4,8:1,9:1,0xa:1,0xc:1,0xd:5,0x10:2,0x11:2,0x12:14,0x13:3,0x14:1,0x15:4,0x16:4,0x17:3,0x18:2,0x19:2,0x1a:2,0x1b:8,0x1c:3,0x1d:2,0x1e:2,0x1f:2,0xed:2,0xef:1,0xf0:1,0xf1:3,0xf2:2,0xf3:1,0xf4:1,0xfa:3,0xfb:3,0xfc:2,0xfd:1}
def tokens(d):
  """[(offset, kind, bytes)]: kind is a command number, 't' for a letter, 'r' for a reading (furigana)"""
  i=0;o=[]
  while i<len(d):
    c=d[i]
    if c==0xff:k,n='r',2+d[i+1]
    elif 0x20<=c<0x80:k,n='t',1
    elif 0x81<=c<=0xea:k,n='t',2
    elif c==0xee:k,n=c,7+5*d[i+6]
    elif c==0x12 and d[i+3]==0xff:k,n=c,12
    elif c in LEN:k,n=c,LEN[c]
    else:raise ValueError(f'unknown command {c:02x} at {i:x}')
    o.append((i,k,d[i:i+n]));i+=n
  return o
def split(d,starts):
  T=tokens(d);P=[];k=0
  for b in [*starts[1:],len(d)]:
    p=[]
    while k<len(T) and T[k][0]<b:p.append(T[k][1:]);k+=1
    P.append(p)
  return P
TEXTY=('t','r',0x18)
def parts(p):
  """-> commands before the text, {number of clicks before it: commands inside the text}, commands after it, Japanese text, does it end with a click"""
  ix=[i for i,(k,_) in enumerate(p) if k in TEXTY and not (k=='t' and p[i][1]==b'\x81\x40')]
  if not ix:return b''.join(v for _,v in p),{},b'','',False
  a,b=ix[0],ix[-1]
  while a and p[a-1][0]=='t':a-=1
  end=False;j=b+1
  if j<len(p) and p[j][0]==0x14:end=True;j+=1
  pre=b''.join(v for _,v in p[:a]);mid={};n=0;t=b''
  for k,v in p[a:b+1]:
    if k==0x14:n+=1;t+=v
    elif k=='t':t+=v
    elif k=='r' or k in(0x18,0x0a,0x08,0x09):pass
    else:mid[n]=mid.get(n,b'')+v
  return pre,mid,b''.join(v for k,v in p[j:] if k!=0x08),t.decode('cp932','replace')+(CLICK if end else ''),end
# ---------- pairing
def _bare(t):return re.sub(r'[\s\u3000\x14*]','',t)
def _feat_j(t):
  m=re.match(r'^[\s\u3000\x14]*＜(.+?)＞(.*)',t,re.S);n,x=(NAMES.get(m[1],m[1]),m[2]) if m else ('',t);b=_bare(x)
  return n,len(b)*2.3,x.count(CLICK),b.count('？'),b.count('！'),bool(re.match('[「『“]',b))
def _feat_e(p):
  n=SAME.get(p[0][0],p[0][0]);x=CLICK.join(t for _,t in p);b=_bare(x);return n,len(b),x.count(CLICK)+1,b.count('?'),b.count('!'),b[:1] in '“‘"'
def _cost(a,b):
  n=0 if a[0]==b[0] else 40 if a[0] and b[0] else 14
  return n+abs(a[1]-b[1])/(a[1]+b[1]+20)*14+min(4,abs(a[2]-b[2]))*1.5+min(2,abs(a[3]-b[3]))*3+min(2,abs(a[4]-b[4]))*1.5+(0 if a[0] or a[5]==b[5] else 3)
def _sum(L):return (L[0][0],*(sum(x[i] for x in L) for i in(1,2,3,4)),L[0][5])
def align(J,E):
  """dynamic programming over [(3DS pages, PC pages)]; speakers, lengths, clicks and ? ! decide"""
  A=[_feat_j(t) for t in J];B=[_feat_e(p) for p in E];n,m=len(A),len(B);I=1e9;S=[[I]*(m+1) for _ in range(n+1)];R=[[None]*(m+1) for _ in range(n+1)];S[0][0]=0
  for i in range(n+1):
    for j in range(max(0,i-30),min(m,i+30)+1):
      if S[i][j]>=I:continue
      for a,b,p in((1,1,0),(1,2,9),(2,1,9),(1,0,16),(0,1,16),(1,3,20),(2,2,30)):
        if i+a>n or j+b>m:continue
        c=S[i][j]+p
        if a and b:x,y=A[i:i+a],B[j:j+b];c+=_cost(_sum(x),_sum(y))+sum(25 for z in x[1:] if z[0]!=x[0][0])+sum(12 for z in y[1:] if z[0]!=y[0][0])
        if c<S[i+a][j+b]:S[i+a][j+b]=c;R[i+a][j+b]=(a,b)
  o=[];i,j=n,m
  while i or j:a,b=R[i][j];o.append((list(range(i-a,i)),list(range(j-b,j))));i-=a;j-=b
  return o[::-1]
# ---------- setting text
class Setter:
  def __init__(s,W):s.W=W
  def enc(s,t):
    """'*' switches italics -> [(bytes, width)]"""
    o=[];it=False
    for c in t:
      if c=='*':it=not it;continue
      if c==CLICK:o.append((b'\x14',0));continue
      if it and c in font.ITAL:i=font.ITAL.index(c);o.append((chr(0x30a1+i).encode('cp932'),s.W['ITALIC'][i]));continue
      c=font.KEYS.get(c,c)
      if not 0x20<=ord(c)<0x7f:raise ValueError(f'no letter for {c!r}')
      o.append((c.encode(),s.W['ASCII'][ord(c)-0x20]))
    return o
  def lines(s,t,first,rest):
    """breaks a paragraph into rows of [(bytes, width)]; a dash or a hyphen allows a break after it"""
    G=s.enc(t);u=[];w=[]
    for b,x in G:
      w.append((b,x))
      if b in(b' ',b'-',b'_'):u.append(w);w=[]
    if w:u.append(w)
    k=0
    while k<len(u):                                     # a word wider than a row
      x=0
      for i,(b,v) in enumerate(u[k]):
        x+=v
        if x>min(first,rest) and i:u[k:k+1]=[u[k][:i],u[k][i:]];break
      k+=1
    # dots and dashes on their own stay with the word before them
    k=1
    while k<len(u):
      v=b''.join(b for b,_ in u[k])
      if not v.strip(b' ._-\x14') and u[k-1] and sum(x for q in u[k-1:k+1] for _,x in q)<=min(first,rest):u[k-1]+=u.pop(k)
      else:k+=1
    # a click never starts a row
    for k in range(1,len(u)):
      while u[k] and u[k][0][0]==b'\x14' :u[k-1].append(u[k].pop(0))
    u=[x for x in u if x];R=[[]];used=0;lim=first
    for w in u:
      e=len(w)
      while e and w[e-1][0] in(b' ',b'\x14'):e-=1       # spaces at the end may hang over
      n=sum(x for _,x in w[:e])
      if used and used+n>lim:
        while R[-1] and R[-1][-1][0]==b' ':R[-1].pop()
        R.append([]);used=0;lim=rest
      R[-1]+=w;used+=sum(x for _,x in w)
    return R
  def page(s,P):
    """[(speaker, paragraph)] -> rows; every row but a speaker's is (bytes list)"""
    rows=[];who='';named=bool(P[0][0])
    for n,t in P:
      if n!=who and n:rows.append([(f'＜{n}＞'.encode('cp932'),0)])
      who=n;quote=n or t.lstrip('*')[:1] in '“‘"'
      if named:rows+=s.lines(t,WIDTH-(15 if len(rows)>1 else 0),WIDTH-15)            # the game indents every row after the first
      else:
        L=s.lines(t,WIDTH-(0 if quote else 15),WIDTH)
        if not quote:L[0]=[(b'\x81\x40',15)]+L[0]
        rows+=L
    return rows,named
  def fits(s,P):
    r,named=s.page(P);return len(r)-named<=ROWS and sum(len(b) for x in r for b,_ in x if b!=b'\x14')+3*len(r)+4<=BYTES
  def spread(s,P):
    """splits a page that is too full at a paragraph, else at a click, else at the end of a sentence, else at a dash or a comma"""
    if s.fits(P):return [P]
    if len(P)>1:cut=[(P[:k],P[k:]) for k in range(1,len(P))]
    else:
      n,t=P[0];c=[m.end() for m in re.finditer(r'\x14 ',t)] or [m.end() for m in re.finditer(r'[.!?]\*?[”’]? ',t)] or [m.end() for m in re.finditer('[\u2014\u2015;] ',t)] or [m.end() for m in re.finditer(', ',t)];assert c,t
      cut=[([(n,t[:k].strip())],[(n,t[k:])]) for k in c]
    a,b=min(cut,key=lambda x:abs(sum(len(t) for _,t in x[0])-sum(len(t) for _,t in x[1])));return s.spread(a)+s.spread(b)
  def emit(s,P,mid,last):
    """rows -> script bytes; mid: {clicks so far: commands}"""
    rows,named=s.page(P);o=bytearray();n=0;mid=dict(mid);r=0
    def put(n):
      for k in sorted(k for k in mid if k<=n):o.extend(mid.pop(k))
    if rows:put(0)
    for i,row in enumerate(rows):
      if i:o.append(0x0a)
      for b,_ in row:
        if b==b'\x14':
          n+=1;o.append(0x14);put(n)
        else:o+=b
    put(1<<30)
    return bytes(o)
def dressed(P,end):
  """every page waits for a click at its end, unless the 3DS page does not"""
  P=[(n,re.sub(r'(\x14 ?)+$','',t)) for n,t in P];return [(n,t+CLICK) for n,t in P[:-1]]+[(P[-1][0],P[-1][1]+(CLICK if end else ''))]
def build(name,script,index,log,E,W):
  """-> new script, Index, Log, English pages, pairing. Every page starts with 0c (clear the text)."""
  S=Setter(W);cnt=struct.unpack_from('<I',log)[0];rec={}
  for k in range(cnt):r=log[4+REC*k:4+REC*(k+1)];rec[struct.unpack_from('<I',r,4)[0]]=r
  starts=[0]+[x for x in struct.unpack(f'<{len(index)//2}H',index) if x];assert starts==sorted(set(starts)),name
  # Log leaves out a page whose first letters repeat the page before (an oversight of the game, see hooks): take the state of the next one
  near=lambda o:next((rec[x] for x in sorted(rec) if x>=o),rec[max(rec)])
  Q=[parts(p) for p in split(script,starts)];R=[near(o) for o in starts];dead=False;out=[]     # out: [bytes, state, in Log?, English]
  Q=[list(q) for q in Q];live=[]
  for q in Q:dead|=has_end(q[0]);live.append(not dead and bool(_bare(q[3])));dead|=has_end(q[2])
  T_=[i for i,q in enumerate(Q) if _bare(q[3])];J=[Q[i][3] for i in T_];G=align(J,E);H=[]
  for a,b in G:
    if not a and H:H[-1][1].extend(b)
    else:H.append([[T_[i] for i in a],list(b)])
  if H and not H[0][0]:H[1][1]=H[0][1]+H[1][1];H.pop(0)
  got={}
  for a,b in H:
    T=[p for k in b for p in S.spread(E[k])]
    if len(a)>1 and len(T)==1:                           # one PC page over two 3DS pages: share it out if it has a place to cut
      n=T[0]
      if len(n)>1:T=[n[:1],n[1:]]
      elif re.search(r'\x14 ',n[0][1]):x,y=re.split(r'(?<=\x14) ',n[0][1],maxsplit=1);T=[[(n[0][0],x)],[(n[0][0],y)]]
    for z,i in enumerate(a):got[i]=T if z==len(a)-1 else T[:1];T=T[len(got[i]):]
  pend=b''
  for i,(pre,mid,suf,jt,end) in enumerate(Q):
    mine=got.get(i)
    if not mine:
      if _bare(jt):pend+=(pre[2:] if pend else pre)+b''.join(mid[k] for k in sorted(mid))+suf;continue      # no English for it: only its commands stay
      out.append([pend+pre+suf,R[i],False,None]);pend=b'';continue
    if pend:pre=pend+pre;pend=b''
    D=[dressed(p,True) for p in mine];jc=max(1,jt.count(CLICK));ec=[max(1,sum(t.count(CLICK) for _,t in p)) for p in D];tot=sum(ec);done=0
    for q,p in enumerate(mine):
      last=q==len(mine)-1;m={}
      for k,v in mid.items():
        at=k if jc==tot else round(k*tot/jc)
        if done<=at<done+ec[q] or (last and at>=done):m[at-done]=m.get(at-done,b'')+v
      body=S.emit(dressed(p,end or not last),m,last);out.append([(pre if q==0 else b'\x0c\x0a\x0c')+body+(suf if last else b''),R[i] if q==0 else R[min(i+1,len(R)-1)],live[i],p]);done+=ec[q]
  if pend:out[-1][0]+=pend
  # positions; the program compares only their low 16 bits, so those must differ
  s=bytearray();I=[];seen=set()
  for x in out:
    while len(s)&0xffff in seen:c=s.rindex(b'\x14',I[-1]);s[c:c]=b' '      # an unseen space at the end of the page before
    seen.add(len(s)&0xffff);I.append(len(s));s+=x[0]
  ix=struct.pack(f'<{len(I)}H',*(v&0xffff for v in I)).ljust(256,b'\0');K=[(o,x[1]) for o,x in zip(I,out) if x[2]]
  return bytes(s),ix,struct.pack('<I',len(K))+b''.join(r[:4]+struct.pack('<I',o)+r[8:] for o,r in K),[(o,x[2],x[3]) for o,x in zip(I,out)],H
def has_end(b):return any(k==0x1f for _,k,_ in tokens(b)) if b else False
