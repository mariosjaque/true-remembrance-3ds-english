"""English opening video: the subtitle of the logo and the name of the song.
usage: opening.py <original.moflex> <July Society's movie_ending.mpg (for the subtitle)> <serif.ttf> <out.mkv>"""
import sys,numpy as np
from common import *
import logo
JP=read(sys.argv[1]);N=len(JP);assert N==3955,N
EN=read(sys.argv[2],640,384,('-t','48'),'fps=30,crop=640:384:0:48');OUT=Frames()
flat=lambda a:(lambda g:g-blur(g,5))(a.astype(np.float32).mean(2))
def redraw(a,b,sample,box,rim,letters,glow,color,strength):
  """box: (rows, columns) around the Japanese letters, which stand still. They are filled in and `letters` drawn with their strength over time"""
  H=np.stack([flat(JP[i][box]) for i in range(*sample)]);k=np.percentile(H,15,axis=0)>18;w=np.median(H,0)*k;m=grow(k.astype(float),rim)>0
  al=np.array([(flat(JP[i][box])*w).sum()/(w*w).sum() for i in range(a,b)]);al=np.clip(al/.97,0,1);al[al<.04]=0
  g=np.clip(blur(grow(letters,3),1.1)*1.25,0,1)*strength
  for i,l in zip(range(a,b),al):
    if l==0:continue
    f=JP[i].astype(np.float32);f[box]=fill(f[box],m);OUT[i]=mix(mix(f,glow,g*l),color,letters*l)
redraw(1095,1285,(1150,1230,6),(slice(60,82),slice(246,350)),3,logo.put(logo.words(EN,97),352,64),(104,96,214),(255,)*3,.9)
F=font(sys.argv[3],13)
redraw(1966,2292,(2010,2140,8),(slice(72,104),slice(48,180)),5,np.clip(text([('“Snow of Memories”',F,114,94)])*1.15,0,1),(62,42,40),(255,250,240),.95)
write(sys.argv[4],(OUT.get(i,JP[i]) for i in range(N)))
