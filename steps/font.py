"""Draws the English letters into the game's two fonts and works out their widths."""
import struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import lz
F=Path(__file__).resolve().parent.parent/'fonts'
BIG,SMALL=0x1b6074,0x1bafa0;N=1689   # glyph tables in the program: ?, character, x0, y0, x1, y1
B=0x100000
# story text uses these spare keys for typographic marks
KEYS={'\u201c':'[','\u201d':']','\u2018':'`','\u2019':"'",'\u2014':'_','\u2015':'_','\u2500':'_'}
SHOW={v:k for k,v in KEYS.items() if k in '\u201c\u201d\u2018\u2019\u2014'}
ITAL="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'!?.,-:;"     # drawn over katakana, in order from U+30A1
def italic(c):return chr(0x30a1+ITAL.index(c))
def face(name,size,w):
  f=ImageFont.truetype(str(F/name),size);f.set_variation_by_axes([w]);return f
def glyph(f,c,h,base):
  """-> (image, width); the game copies whole boxes, so nothing may stick out of one"""
  a=f.getlength(c);l,_,r,_=f.getbbox(c,anchor='ls');x=max(0,-l);w=max(round(a),r+x) if c!=' ' else round(a);w=max(w,1)
  m=Image.new('L',(w,h));ImageDraw.Draw(m).text((x,base),c,font=f,fill=255,anchor='ls')
  g=Image.new('RGBA',(w,h),(255,255,255,0));g.putalpha(m);return g,w
def tex(d):
  w,h=struct.unpack_from('<HH',d);return Image.frombytes('RGBA',(w,h),lz.dec(d[6:],w*h*4)[0]).transpose(1)
def untex(im,d):x=lz.enc(im.transpose(1).tobytes());return d[:6]+x
def put(T,base,code,im,glyphs,y):
  """glyphs: [(character shown in the table, image)]; -> next free row"""
  have={}
  for i in range(N):have.setdefault(struct.unpack_from('<H',code,base-B+i*12+2)[0],i)
  spare=iter(range(N-1,0,-1));x=0;W=im.width-4;h=0
  for u,g in glyphs:
    if x+g.width>W:x=0;y+=h+1;h=0
    if u in have:i=have[u]
    else:i=next(spare)
    im.paste(g,(x,y));struct.pack_into('<HHhhhh',code,base-B+i*12,0,u,x,y,x+g.width,y+g.height);x+=g.width+1;h=max(h,g.height)
  return y+h+1
def build(romfs,code):
  """romfs(name)->bytes; code: bytearray, its glyph tables are changed. -> ({file: bytes}, widths)"""
  out={};W={}
  n='debugImage/FontTex_00.bin';d=romfs(n);im=tex(d);r=face('SourceSans3.ttf',16,460);it=face('SourceSans3-Italic.ttf',16,460);a=[];w=[]
  for k in range(0x20,0x80):
    c=SHOW.get(chr(k),chr(k));g,x=glyph(r,c,19,14) if k<0x7f else (None,0);w.append(x+(k==32))   # 3 px between words is too little on the screen
    if 0x20<k<0x7f:a.append((k,g))
  W['ASCII']=bytes(w);w=[]
  for i in range(86):
    if i<len(ITAL):g,x=glyph(it,ITAL[i],19,14);a.append((0x30a1+i,g))
    else:x=15
    w.append(x)
  W['ITALIC']=bytes(w);put(None,BIG,code,im,a,560);out[n]=untex(im,d)
  n='debugImage/FontTex_00_size8.bin';d=romfs(n);im=tex(d);r=face('SourceSans3.ttf',13,480);a=[];w=[]
  for k in range(0x20,0x80):
    g,x=glyph(r,chr(k),17,12) if k<0x7f else (None,0);w.append(x)
    if 0x20<k<0x7f:a.append((k,g))
  W['SMALL']=bytes(w);put(None,SMALL,code,im,a,560);out[n]=untex(im,d);return out,W
