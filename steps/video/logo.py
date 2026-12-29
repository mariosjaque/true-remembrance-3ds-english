"""'Fragments of Memory' instead of the Japanese subtitle in the game's logo, lifted from the July Society's ending video"""
import numpy as np
from common import *
def words(EN,w=92):
  F=np.median(EN[1405:1420],0).mean(2)[76:97,366:530];F=np.clip((F-30)/200,0,1);xs=np.where(F.max(0)>.3)[0];F=F[:,xs[0]-2:xs[-1]+3];h=round(F.shape[0]*w/F.shape[1])
  return np.clip(np.asarray(Image.fromarray(F.astype(np.float32)).resize((w,h),Image.LANCZOS))*1.25,0,1)
def put(L,x1,y):o=np.zeros((240,400),np.float32);h,w=L.shape;o[y:y+h,x1-w:x1]=L;return o
def ending(JP,EN):
  a,b=1318,1716;ref=np.median(JP[1490:1520],0).astype(np.float32);BOX=(slice(74,102),slice(228,345));k=np.zeros((240,400));k[80:97,245:333]=ref[80:97,245:333].mean(2)>78
  m=grow(k,3)>0;m[:80]=False;L=put(words(EN),335,82);c=ref[k>0];c=c[c.mean(1)>170].mean(0);bg=fill(ref[BOX],m[BOX]);gl=np.clip(blur(grow(L,3),1.5),0,1);full=ref[80:97,245:333].mean()
  line=ref[88,150:220].mean()
  for i in range(a,b):
    f=JP[i].astype(np.float32)
    if f[70:105,120:340].mean()<1:continue
    f[BOX]=fill(f[BOX],m[BOX]);l=np.clip(JP[i][88,150:220].mean()/line,0,1)
    yield i,mix(mix(f,(60,26,16),gl*.55*l),c*l,L*l)
