import atexit,os,subprocess,tempfile,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
def read(path,w=400,h=240,args=(),vf=None):
  """all frames of a video as uint8 (n,h,w,3)"""
  c=['ffmpeg','-v','error','-i',str(path),*args,*(['-vf',vf] if vf else []),'-an','-f','rawvideo','-pix_fmt','rgb24']
  t=os.path.join(tempfile.mkdtemp(dir='.'),'v.raw');subprocess.run([*c,t],check=True);a=np.memmap(t,np.uint8,'r').reshape(-1,h,w,3)   # too big for the memory of some PCs
  atexit.register(_drop,a,t);return a
def _drop(a,t):
  try:getattr(a,'_mmap',None) and a._mmap.close();os.unlink(t);os.rmdir(os.path.dirname(t))
  except (OSError,BufferError):pass
def write(path,frames):
  p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','400x240','-r','30000/1001','-i','-','-c:v','ffv1','-pix_fmt','bgr0',str(path)],stdin=subprocess.PIPE)
  for f in frames:p.stdin.write(np.asarray(f,np.uint8).tobytes())
  p.stdin.close();assert p.wait()==0
def blur(a,r):
  """Gaussian blur of a (h,w) array"""
  n=max(1,int(r*3+.5));k=np.exp(-np.arange(-n,n+1)**2/(2*r*r)).astype(np.float32);k/=k.sum();a=np.asarray(a,np.float32)
  for ax in(0,1):p=np.pad(a,[(n,n) if x==ax else (0,0) for x in(0,1)],'edge');a=sum(w*p.take(range(i,i+a.shape[ax]),ax) for i,w in enumerate(k))
  return a
def grow(a,n):return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(n)))/255
def shrink(a,n):return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.MinFilter(n)))/255
def font(p,z,w=None):
  f=ImageFont.truetype(str(p),z*4)
  if w:f.set_variation_by_axes([w])
  return f
def text(lines,box=(240,400),track=0):
  """coverage (0-1) of lines [(text,font,centre x,baseline y)], drawn at 4x"""
  im=Image.new('L',(box[1]*4,box[0]*4));d=ImageDraw.Draw(im)
  for t,f,x,y in lines:
    w=d.textlength(t,font=f)+track*4*(len(t)-1);X=x*4-w/2
    if track:
      for i,c in enumerate(t):d.text((X+d.textlength(t[:i],font=f)+track*4*i,y*4),c,font=f,fill=255,anchor='ls')
    else:d.text((X,y*4),t,font=f,fill=255,anchor='ls')
  return np.asarray(im.resize((box[1],box[0]),Image.BOX),np.float32)/255
def mix(a,b,k):return a+(np.asarray(b,np.float32)-a)*k[...,None]
def fill(a,m,it=60):
  """fills the pixels m of a (h,w,3) smoothly from their surroundings"""
  a=a.astype(np.float32).copy();known=(~m).astype(np.float32);v=a*known[...,None];ok=~m
  for r in(1,2,4,8,16):
    k=blur(known,r);z=(~ok)&(k>.08)
    if z.any():
      for c in range(3):a[...,c][z]=(blur(v[...,c],r)[z]/k[z])
      ok|=z
  for _ in range(it):
    p=np.pad(a,((1,1),(1,1),(0,0)),'edge');n=(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])/4;a[m]=n[m]
  return a

class Frames(dict):
  def __setitem__(s,k,f):dict.__setitem__(s,k,np.clip(f+.5,0,255).astype(np.uint8))
