"""English ending video. usage: ending.py <original.moflex> <July Society's movie_ending.mpg> <SourceSans3.ttf> <out.mkv>
The narration is lifted from the July Society's video; the credits are drawn anew."""
import sys,numpy as np
from common import *
JP=read(sys.argv[1]);N=len(JP);assert N==5935,N
EN=read(sys.argv[2],640,384,('-t','52'),'fps=30,crop=640:384:0:48');OUT=Frames()
med=lambda a,r:np.median(a[r[0]:r[1]],0).astype(np.float32)
# ---- narration: (first, last frame), clean frames before and after, rows of the lines, frames of the English video: full, clean; its rows
SEC=[((105,452),(60,100),(456,484),(45,69,115,139,162),(496,506),(140,150),(77,107,159,189,219)),
     ((486,794),(456,484),(794,803),(45,69,92,115),(842,850),(860,868),(77,107,137,167)),
     ((803,1112),(794,803),(1112,1115),(45,69,92,115),(1140,1150),(860,868),(77,107,137,167)),
     ((1168,1320),(1162,1167),None,(45,92),(1340,1350),(1226,1234),(77,147))]
def lift(full,clean,sepia):
  F=med(EN,full);C=med(EN,clean);r=(np.abs(F-C).max(2)>45).astype(float);r=shrink(shrink(grow(r,5),5),3);v=np.clip((F.min(2)-120)/108,0,1)*r
  if sepia:      # the clouds showing between the outlines are cream, the letters are neutral white
    s=(v*np.clip((36-(F.max(2)-F.min(2)))/14,0,1)>.3).astype(float)
    for _ in range(5):s=grow(s,3)*(v>.05)
    v=v*s
  else:v[:,:300]=0;v[110:,:380]=0
  return v**.75
def scaled(v,y,Y,S=.75,X=378):     # one line, right edge 595 -> X
  h=13;im=Image.fromarray(v[y-h-2:y+h+2].astype(np.float32));o=np.zeros((240,400),np.float32);W=round(640*S);H=round((2*h+4)*S)
  a=np.clip(np.asarray(im.resize((W,H),Image.LANCZOS))*1.1,0,1);x0=round(X-595*S);y0=Y-H//2;s=max(0,-x0);w=min(400-max(0,x0),W-s);o[y0:y0+H,max(0,x0):max(0,x0)+w]=a[:,s:s+w];return o
BX=np.zeros((240,400),np.float32);BX[30:176,6:394]=1;BX=blur(BX,3)
for (a,b),ca,cb,rows,full,clean,erows in SEC:
  A=med(JP,ca);B=med(JP,cb) if cb else A;v=lift(full,clean,cb is not None);L=[scaled(v,y,Y) for y,Y in zip(erows,rows)]
  if cb is None:L[1]=scaled(v,erows[1],rows[1],X=378)
  P=[];U=np.ones((240,400),bool);U[28:178,4:]=False
  for i in range(a,b):
    f=JP[i].astype(np.float32);k=(i-a)/(b-a);p=A*(1-k)+B*k
    for c in range(3):      # follow slow changes of light
      x=p[...,c][U];g=f[...,c][U]
      if abs(g.mean()-x.mean())>.7:s=((x-x.mean())*(g-g.mean())).sum()/((x-x.mean())**2).sum();p[...,c]=(p[...,c]-x.mean())*s+g.mean()
    P.append(p)
  D=[]
  for y in rows:
    q=np.stack([(JP[i][y-9:y+10].astype(np.float32)-P[i-a][y-9:y+10]).mean(2) for i in range(a,b)]);e=np.abs(q).mean((1,2));t=np.median(q[e>e.max()*.9],0);al=(q*t).sum((1,2))/(t*t).sum()
    al=np.convolve(np.pad(al,1,'edge'),[.25,.5,.25],'valid');D.append(np.clip((al-.05)/.88,0,1))
  col=(40,22,6) if cb else (8,16,70)
  O=[np.clip(blur(grow(l,5),.8)*1.15,0,1) for l in L]
  for i in range(a,b):
    f=mix(JP[i].astype(np.float32),P[i-a],BX)
    dim=min(1,JP[i][200:,:].mean()/max(1,JP[b-40][200:,:].mean())) if cb is None else 1
    for l,o,al in zip(L,O,D):f=mix(mix(f,np.multiply(col,dim),o*al[i-a]*.92),(255*dim,)*3,l*al[i-a])
    OUT[i]=f
# ---- logo
import logo
for i,f in logo.ending(JP,EN):OUT[i]=f
# ---- credits
G=[1808,1967,2128,2288,2447,2608,2767,2928,3088,3248,3407,3567,3727,3887,4047]
S,M,T=(font(sys.argv[3],z,w) for z,w in((16,500),(20,600),(15,500)))
R=[['Original Story','Shiba Satomi'],['Character Art / Event Art','VOFAN'],['Programmer','Asahi Kohinata'],['Designer','Masahiro Murakami'],['Movie','Nanako Arima'],['Director','Kou Seigai'],
  ['Background Photos','EnsiLumi','Yun (photo by © Tomo.Yun)','Photo Library'],['Sound','ito','♪Snow of Memories','♪Snow of Memories (Music Box ver.)','♪Blue Sky'],
  ['Sound','Rengoku Teien','♪Sunday','♪But...','♪Funya Funya','♪SiNoNeiro','♪Merry-Go-Round in Ruins'],['Sound','Otowa Yuki','♪BRIGIT','♪Waters of the Heart','♪Light of Peace'],['Sound','Solid Tune Inc.'],
  ['Special Thanks','Toki no Yado - Seiya Tokikaze','Fuhikii','MegaHouse Corporation','Othello is a registered trademark.'],['Producer','Kazunori Taguchi'],['Executive Producer','Minoru Kidooka']]
def shift(a,dx):
  x=np.arange(400)-dx;i=np.clip(np.floor(x).astype(int),0,398);k=np.clip(x-i,0,1)[None,:,None];return a[:,i]*(1-k)+a[:,i+1]*k
C=[np.median(JP[g-5:g+6:2],0).astype(np.float32) for g in G]
for n,r in enumerate(R):
  a,b=G[n],G[n+1];A,B=C[n],C[n+1];s=min(np.arange(-8,8.01,.1),key=lambda d:np.abs(shift(A,d)-B)[8:150,190:385].mean())
  P=[shift(A,s*k)*(1-k)+shift(B,-s*(1-k))*k for k in np.arange(b-a)/(b-a)];q=np.stack([JP[i].astype(np.float32)-P[i-a] for i in range(a,b)])[:,:196,150:]
  t=np.median(q[50:110],0);m=np.zeros((240,400));m[:196,150:]=np.abs(t).max(2)>5;m=blur(grow(blur(m,1)>.35,7),1.2)
  def alpha(y0,y1):
    w=t[y0:y1].mean(2);w=w*(np.abs(w)>12);return np.clip(((q[:,y0:y1].mean(3)*w).sum((1,2))/(w*w).sum()-.04)/.92,0,1)
  al=[alpha(32,55),alpha(60,88)];rows=[]
  ys=[49,81]+([107,127,147] if len(r)<=5 else [104,122,140,158,176])
  for j,x in enumerate(r):
    y=ys[j];f=S if j==0 else M if j==1 else T
    rows.append((x,f,268,y))
  g=[text(rows[:1]),text(rows[1:])]
  print(n,'drift',round(float(s),2),'residual',np.abs(q[50:110]-t).mean().round(2),flush=True)
  for i in range(a,b):
    f=mix(JP[i].astype(np.float32),P[i-a],m)
    for c,l in zip(g,al):f=mix(mix(f,(78,104,205),np.clip(blur(grow(c,3),2)*1.1,0,1)*.8*l[i-a]),(255,)*3,np.clip(c*1.1,0,1)*l[i-a])
    OUT[i]=f
write(sys.argv[4],(OUT.get(i,JP[i]) for i in range(N)))
