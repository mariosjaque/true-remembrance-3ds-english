"""Opens the user's own files: the 3DS dump, insani's PC version and the July Society's patch."""
import io,lzma,struct,zipfile,zlib
from pathlib import Path
class SourceError(Exception):pass
XP3=b'XP3\r\n \n\x1a\x8bg\x01'
def xp3(d):
  """bytes holding an XP3 archive (or an exe with one attached) -> {lower-case path: bytes}"""
  b=d.find(XP3)
  if b<0:raise SourceError('holds no game data (XP3 archive)')
  o=struct.unpack_from('<Q',d,b+11)[0];t=d[b+o]
  if t&0x80:o=struct.unpack_from('<Q',d,b+o+9)[0];t=d[b+o]
  if t&7==1:c,_=struct.unpack_from('<QQ',d,b+o+1);I=zlib.decompress(d[b+o+17:b+o+17+c])
  else:u=struct.unpack_from('<Q',d,b+o+1)[0];I=d[b+o+9:b+o+9+u]
  p=0;R={}
  while p<len(I):
    g=I[p:p+4];z=struct.unpack_from('<Q',I,p+4)[0];B=I[p+12:p+12+z];p+=12+z
    if g!=b'File':continue
    q=0;s=[];n=''
    while q<len(B):
      k=B[q:q+4];y=struct.unpack_from('<Q',B,q+4)[0];e=B[q+12:q+12+y];q+=12+y
      if k==b'info':_,_,_,nl=struct.unpack_from('<IQQH',e);n=e[22:22+nl*2].decode('utf-16le')
      elif k==b'segm':s=[struct.unpack_from('<IQQQ',e,i) for i in range(0,len(e)//28*28,28)]
    out=b''
    for F,a,_,cs in s:x=d[b+a:b+a+cs];out+=zlib.decompress(x) if F&1 else x
    R[n.replace('\\','/').lower()]=out
  return R
def nsis(d):
  """the biggest file inside a non-solid LZMA NSIS installer (that is true.exe)"""
  h=d.find(b'\xef\xbe\xad\xdeNullsoftInst')
  if h<0:return None
  hs=struct.unpack_from('<I',d,h+16)[0];p=h+24;sz=struct.unpack_from('<I',d,p)[0]&0x7fffffff;p+=4+sz;best=None
  while p+4<len(d):
    z=struct.unpack_from('<I',d,p)[0];c=z>>31;z&=0x7fffffff
    if not z or p+4+z>len(d):break
    if best is None or z>best[1]:best=(p+4,z,c)
    p+=4+z
  if not best:return None
  a,z,c=best;x=d[a:a+z]
  if not c:return x
  pr=x[0];lc=pr%9;lp=pr//9%5;pb=pr//45
  return lzma.LZMADecompressor(lzma.FORMAT_RAW,filters=[dict(id=lzma.FILTER_LZMA1,dict_size=struct.unpack_from('<I',x,1)[0],lc=lc,lp=lp,pb=pb)]).decompress(x[5:])
def pc_version(p):
  """installer, true.exe, or the folder it was installed to"""
  p=Path(p)
  if p.is_dir():p=p/'true.exe'
  if not p.exists():raise SourceError(f'{p} not found')
  d=p.read_bytes()
  if XP3 not in d:
    d=nsis(d)
    if not d:raise SourceError(f'{p.name} is neither the insani installer nor true.exe')
  R=xp3(d)
  if 'scenario/ichi.ks' not in R:raise SourceError(f'{p.name} is not True Remembrance for PC')
  if b'\xff\xfe'!=R['scenario/ichi.ks'][:2]:raise SourceError(f'{p.name} is the Japanese version. The English one from insani is needed.')
  return R
def july_patch(p):
  """the zip, or a patch.xp3 out of it"""
  p=Path(p)
  if not p.exists():raise SourceError(f'{p} not found')
  if p.suffix.lower()=='.zip':
    z=zipfile.ZipFile(p);n=[i for i in z.infolist() if i.filename.lower().endswith('patch.xp3')]
    if not n:raise SourceError(f'{p.name} holds no patch.xp3')
    n.sort(key=lambda i:('3ds_graphics' not in i.filename.lower(),i.file_size));d=z.read(n[0])
  else:d=p.read_bytes()
  R=xp3(d)
  if 'another.ks' not in R or 'staff1.ks' not in R:raise SourceError(f'{p.name} is not the "Fragments of Memory" patch')
  return R
