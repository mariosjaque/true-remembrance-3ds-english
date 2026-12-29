#!/usr/bin/env python3
"""tools/hooks.s.txt -> steps/hooks.json. Only needed when the assembly changes."""
import json,re,struct
from pathlib import Path
from keystone import Ks,KS_ARCH_ARM,KS_MODE_ARM
H=Path(__file__).resolve().parent;CAVE=1;END=0x1b6000;ks=Ks(KS_ARCH_ARM,KS_MODE_ARM)
P=[]
for l in (H/'hooks.s.txt').read_text().split('\n'):
  l=l.split(';')[0].strip()
  if l.startswith('@'):P.append([CAVE if 'cave' in l else int(l[1:],16),[]])
  elif l:P[-1][1].append(l)
# The spare room after the code starts at 0x1b5c54, but Luma3DS writes its own LayeredFS routine there (280 bytes now) AFTER code.ips.
# So the hooks are pushed against the end of the page, and the tables (96 + 86 + 96 bytes of widths, filled in by the converter)
# go to the end of the read-only data. Luma3DS also puts a 39-byte path at 0x1de42c, right after that data.
TABLES=0x1dee00;T=dict(ASCII=TABLES,ITALIC=TABLES+96,SMALL=TABLES+96+88);code=0x1b5e00
sym={}
def asm(a,ls,final):
  out=b'';lit=[]
  # own literal pool: "ldr r2,=NAME" -> pc-relative load
  n=sum(not x.endswith(':') for x in ls);pool=a+4*n;i=0
  for x in ls:
    if x.endswith(':'):sym[x[:-1]]=a+4*i;continue
    p=a+4*i;m=re.match(r'(v?ldr \w+),=([\w.]+)$',x)
    if m:
      if m[2] not in lit:lit.append(m[2])
      x=f'{m[1]},[pc,#{pool+4*lit.index(m[2])-p-8}]'
    m=re.match(r'(bl?\w{0,2}) (\w+)$',x)
    if m and m[2] in sym:x=f'{m[1]} #{sym[m[2]]:#x}'
    elif m and m[2].startswith('0x'):x=f'{m[1]} #{m[2]}'
    elif m and m[1]!='bx' and not re.fullmatch(r'lr|r\d+',m[2]):
      if final:raise SystemExit('unknown label '+x)
      x='nop'
    e,_=ks.asm(x,p);assert len(e)==4,(x,e);out+=bytes(e);i+=1
  for k in lit:out+=T[k].to_bytes(4,'little') if k in T else struct.pack('<f',float(k))
  return out
for final in(0,0,1):
  R=[]
  for a,ls in P:
    cave=a==CAVE;a=code if cave else a;R.append((a,asm(a,ls,final)))
    if cave:size=len(R[-1][1])
  if not final:code=END-size&~15
assert code>=0x1b5c54+400,'too little room left for Luma3DS'
J=dict(tables={k:hex(v) for k,v in T.items()},room=[[hex(code),hex(END)],[hex(TABLES),hex(T['SMALL']+96)]],code=[[hex(a),b.hex()] for a,b in R]);assert code+size<=END
(H.parent/'steps/hooks.json').write_text(json.dumps(J,indent=0));print('hooks at',hex(code),'to',hex(code+size),'- room for Luma3DS:',code-0x1b5c54)
