"""English versions of the pictures with Japanese text: PC art for chapter cards and floating lines, redrawn labels for the buttons."""
import io,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import archive,font,lz
SC=.56                       # PC (640 wide) -> 3DS texture
KAN=dict(zip('1234567','一二三四五六七'))
def openpc(d):return np.asarray(Image.open(io.BytesIO(d)).convert('RGBA')).astype(float)
def light(a):
  """white text on black -> white with transparency"""
  o=np.full_like(a,255);o[...,3]=a[...,:3].max(2)*a[...,3]/255;return o
def rows_of(al,gap=3):
  """[(top, bottom)] of the text rows"""
  y=(al>60).any(1);r=[];s=None;last=0
  for i,v in enumerate(y):
    if v:
      if s is None:s=i
      last=i
    elif s is not None and i-last>gap:r.append((s,last+1));s=None
  if s is not None:r.append((s,last+1))
  return r
def cut(a,al,limit):
  """one row of text -> one or two pieces, cut at the space nearest to the middle; (x0, x1) of each"""
  x=np.where((al>60).any(0))[0];l,r=x[0],x[-1]+1
  if (r-l)*SC<=limit:return [(l,r)]
  g=[(p+1,q) for p,q in zip(x,x[1:]) if q-p>5];p,q=min(g,key=lambda t:abs((t[0]+t[1])/2-(l+r)/2));return [(l,p),(q,r)]
def small(a,x0,x1,y0,y1,m=5):
  """crop with its glow, scaled down"""
  H,W=a.shape[:2];x0,x1,y0,y1=max(0,x0-m),min(W,x1+m),max(0,y0-m),min(H,y1+m);c=a[y0:y1,x0:x1].copy();pm=c[...,:3]*c[...,3:]/255
  im=[Image.fromarray(ch.astype(np.float32)).resize((round((x1-x0)*SC),round((y1-y0)*SC)),Image.LANCZOS) for ch in(*np.moveaxis(pm,2,0),c[...,3])]
  z=np.stack([np.asarray(i) for i in im],2);al=np.clip(z[...,3:],0,255);rgb=np.where(al>1,z[...,:3]*255/np.maximum(al,1),255);return np.clip(np.concatenate([rgb,np.clip(al*1.15,0,255)],2),0,255)
def over(dst,src,x,y):
  h,w=src.shape[:2];x,y=int(round(x)),int(round(y));X0,Y0=max(0,x),max(0,y);X1,Y1=min(dst.shape[1],x+w),min(dst.shape[0],y+h);s=src[Y0-y:Y1-y,X0-x:X1-x];d=dst[Y0:Y1,X0:X1];a=s[...,3:]/255;b=d[...,3:]/255;o=a+b*(1-a)
  dst[Y0:Y1,X0:X1]=np.concatenate([np.where(o>0,(s[...,:3]*a+d[...,:3]*b*(1-a))/np.maximum(o,1e-6),255),o*255],2)
def words(old,a,mask,limit,left,pitch):
  """puts the PC text (picture a, letters found in mask) where the Japanese was"""
  y,x=np.where(old[...,3]>40);H,W=old.shape[:2];o=np.zeros((H,W,4));o[...,:3]=255;P=[]
  for t,b in rows_of(mask):P+=[(l,r,t,b) for l,r in cut(a[t:b],mask[t:b],limit)]
  S=[small(a,*p) for p in P];m=round(5*SC);cx=(x.min()+x.max())/2 if len(x) else 88;cy=(y.min()+y.max())/2 if len(y) else H/2;n=len(S);w=max(s.shape[1] for s in S)
  for i,s in enumerate(S):
    X=left-m if left is not None else min(max(cx-s.shape[1]/2,0),max(0,205-s.shape[1]))
    Y=cy-pitch*(n-1)/2+i*pitch-s.shape[0]/2;over(o,s,X,min(max(Y,-m),H-s.shape[0]+m))
  return o
def label(w,h,t,size,y,weight=700,shadow=True):
  f=font.face('SourceSans3.ttf',size*4,weight);L=Image.new('L',(w*4,h*4));ImageDraw.Draw(L).text((w*2,y*4),t,font=f,fill=255,anchor='ms');k=np.asarray(L.resize((w,h),Image.LANCZOS)).astype(float);o=np.zeros((h,w,4));o[...,:3]=255;o[...,3]=k
  if shadow:
    s=np.zeros((h,w,4));b=np.zeros((h+2,w+2))
    for dx in(0,1,2):
      for dy in(0,1,2):b[dy:dy+h,dx:dx+w]=np.maximum(b[dy:dy+h,dx:dx+w],k)
    s[...,3]=b[1:-1,1:-1]*.55;over(s,o,0,0);return s
  return o
def heal(a,hole):
  """fills the hole from its edges"""
  a=a.copy();m=hole.copy()
  while m.any():
    n=np.zeros(a.shape);c=np.zeros(m.shape)
    for dy,dx in((0,1),(1,0),(0,-1),(-1,0),(1,1),(-1,-1),(1,-1),(-1,1)):k=np.roll(~m,(dy,dx),(0,1));n+=np.roll(a,(dy,dx),(0,1))*k[...,None];c+=k
    e=m&(c>0);a[e]=n[e]/c[e][:,None];m&=~e
  return a
def build(romfs,PC,JS):
  """-> ({archive picture: RGBA}, log)"""
  arc=romfs('data/imageArcive.arc');R=archive.read(arc);at={archive.name(h):i for i,(h,_) in enumerate(R)};X={};A={}
  def old(n):
    n+='.bin'
    if n not in A:X[n]=lz.dec(R[at[n]][1])[0];A[n]=archive.decode(X[n]).astype(float)
    return A[n]
  new={}
  # chapter cards: a sharp and a blurred one (2), cut at the same places
  cards=[(f'bgimage/{k}watitle',f'bgimage/{v}話タイトル',PC) for k,v in KAN.items()]+[('bgimage/kanwatitle','bgimage/閑話タイトル',PC),('bgimage/tuiwatitle','after話タイトル',JS),('bgimage_ather/addStoryTitle','after話タイトル',JS)]
  for t,p,S in cards:
    a=openpc(S[p+'1.png']);ref=old(t+'1');lim=min(218,ref.shape[1]-12)
    for k in '12':new[t+k]=words(ref,openpc(S[f'{p}{k}.png']),a[...,3],lim,8,17)
  a=light(openpc(PC['image/終話タイトル.jpg']));new['image/syuuwatitle']=words(old('image/syuuwatitle'),a,a[...,3],250,None,16);new['image/syuuwatitle2']=words(old('image/syuuwatitle'),light(openpc(PC['image/終話タイトル2.jpg'])),a[...,3],250,None,16)
  a=light(openpc(PC['image/ぼかし文字.jpg']));new['image/bokashimoji']=words(old('image/bokashimoji'),a,a[...,3],250,4,14)
  # lines that float over the scenes
  for k in range(1,17):
    a=openpc(PC[f'image/part{k}.png'])
    if 7<=k<=9:
      for q in range(4):b=a[:,q*445:(q+1)*445];new[f'image/part{k}_{q}']=words(old(f'image/part{k}_{q}'),b,b[...,3],240,None,13)
    else:new[f'image/part{k}']=words(old(f'image/part{k}'),a,a[...,3],200,None,13)
  # buttons: the wood under the letters comes from the other buttons of the same kind
  names={1:'Save',2:'Load',3:'Auto',4:'Options',5:'Quit'};lit=[f'obj/B_InGame00_obj0{i}' for i in range(1,6)]+['obj/B_InGame01_obj03','obj/B_InGame01_obj04'];dim=[f'obj/B_InGame00_obj{i:02}' for i in range(6,11)]+['obj/B_InGame01_obj01','obj/B_InGame01_obj02'];txt=[*names.values(),'Yes','No']
  for G in(lit,dim):
    T=np.stack([old(n) for n in G]);lum=T[...,:3].sum(3);clean=np.take_along_axis(T,lum.argsort(0)[0][None,...,None],0)[0]
    for n,t in zip(G,txt):b=old(n).copy();b[5:19,6:54]=clean[5:19,6:54];over(b,label(60,24,t,12 if len(t)>5 else 14,16 if len(t)>5 else 16.5),0,0);new[n]=b
  b=old('obj/B_InGame01_obj00').copy();b[4:20,5:175]=[0,0,0,255];over(b,label(180,24,'Quit the game?',14,16.5,600,False),0,0);new['obj/B_InGame01_obj00']=b
  b=old('obj/B_InGame02_obj05').copy();b[16:28]=0;over(b,label(24,28,'LOG',11,26,700),-1,0);new['obj/B_InGame02_obj05']=b
  for n,t in [(f'obj/{k}watitle1log','I II III IV V VI VII'.split()[int(k)-1]) for k in KAN]+[('obj/prologlog','Prologue'),('obj/kanwatitle1log','Intl.'),('obj/syuuwatitlelog','Epil.'),('obj/tuiwatitle1log','After')]:
    r=old(n);w=r.shape[1];l=label(w,r.shape[0],t,12,11,700,False)
    if n=='obj/prologlog' or 'wa' in n:x=np.where(l[...,3]>40)[1].min();l=np.roll(l,1-x,1)
    new[n]=l
  # title screen
  n='debugImage/T_menu_bg00';b=old(n).copy();y0,y1,x0,x1=84,112,264,392;z=b[y0:y1,x0:x1];d=255-z[...,:3].min(2);hole=d>45
  for _ in range(2):hole=hole|np.roll(hole,1,0)|np.roll(hole,-1,0)|np.roll(hole,1,1)|np.roll(hole,-1,1)
  hole[0]=hole[-1]=False;hole[:,0]=hole[:,-1]=False;b[y0:y1,x0:x1]=heal(z,hole)
  c=openpc(JS['title-fore.png'])[48:77,364:554];k=np.clip((255-c[...,:3].min(2)-14)/107,0,1)*255;im=Image.fromarray(k.astype(np.float32)).resize((round(190*.66),round(29*.66)),Image.LANCZOS);k=np.clip(np.asarray(im),0,255);s=np.zeros((*k.shape,4));s[...,:3]=(134,148,190);s[...,3]=np.clip(k*1.1,0,255);over(b,s,388-k.shape[1],90);new[n]=b
  out={}
  for n,a in new.items():
    old(n);a=np.clip(np.round(a),0,255).astype(np.uint8);a[...,3]=np.round(a[...,3]/17)*17;f=n+'.bin';i=at[f];R[i][1]=lz.enc(archive.encode(X[f],A[f].astype(np.uint8),a));out[n]=a
  files={'data/imageArcive.arc':archive.write(arc,R)}
  # some of them also lie loose in the RomFS, uncompressed colours and upside down
  for n,a in out.items():
    f=n+'.bin';d=romfs(f)
    if d is None or len(d)<8:continue
    w,h=struct.unpack_from('<HH',d);c=Image.fromarray(a[:h,:w]).transpose(1).tobytes()
    if len(d)==4+w*h*4:files[f]=d[:4]+c
    else:files[f]=d[:6]+lz.enc(c)
  # two that lie only there: the Auto icon, and a copy of the lit Quit button
  a=out['obj/B_InGame02_obj05'].astype(float);a[16:]=0;over(a,label(24,28,'Auto',11,26,700),0,0)
  for n,a in(('obj/B_InGame02_obj08.bin',a),('obj/B_InGame02_episode_another.bin',out['obj/B_InGame00_obj05'].astype(float))):
    d=romfs(n);w,h=struct.unpack_from('<HH',d);files[n]=d[:6]+lz.enc(Image.fromarray(np.clip(np.round(a[:h,:w]),0,255).astype(np.uint8)).transpose(1).tobytes())
  return files,out
