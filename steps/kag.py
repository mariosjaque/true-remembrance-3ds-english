"""Reads the PC scripts (KAG .ks): a list of pages, each with the speaker and the text. A click inside a page is '\\x14'."""
import re
TAG=re.compile(r'\[((?:"[^"]*"|[^\]"])*)\]')
CLICK='\x14'
def text(b):return b.decode('utf-16') if b[:2]==b'\xff\xfe' else b.decode('utf-8-sig') if b[:3]==b'\xef\xbb\xbf' else b.decode('cp932')
def unkana(t):
  """insani's font shows italic letters where Japanese ones would be: U+3041.. is the italic 0x20.., U+30C0.. goes on from 'e'. -> *italic*"""
  o='';on=False
  for c in t:
    k=ord(c);i=0x20+k-0x3041 if 0x3041<=k<=0x3085 else 0x65+k-0x30c0 if 0x30c0<=k<=0x30d9 else 0
    if bool(i)!=on:o+='*';on=bool(i)
    o+=chr(i) if i else c
  return o+('*' if on else '')
def pages(b):
  P=[];cur=''
  for L in text(b).replace('\r','').split('\n'):
    if L.startswith((';','*','@')):continue
    nl=not L.endswith('\\');L=L if nl else L[:-1];i=0
    for m in TAG.finditer(L):
      cur+=L[i:m.start()];i=m.end();w=(m[1].split() or [''])[0]
      if w=='l':cur+=CLICK
      elif w=='r':cur+='\n'
      elif w=='p':P.append(cur);cur='';nl=False
    cur+=L[i:]
    if nl and L.strip():cur+='\n'
  P.append(cur);return [p for p in map(clean,P) if any(x[1] for x in p)]
def clean(t):
  """-> [(speaker, paragraph), ...]"""
  t=unkana(t).replace('\xa0',' ').strip('\n');o=[];name='';cur=''
  def flush():
    nonlocal cur
    c=re.sub(r'[ \u3000]+',' ',cur);c=re.sub(r' ?\x14 ?',lambda m:CLICK+(' ' if ' ' in m[0] else ''),c).strip(' ')
    if c.strip(CLICK+' '):o.append((name,c))
    elif c and o:o[-1]=(o[-1][0],o[-1][1]+CLICK)
    cur=''
  for l in t.split('\n'):
    m=re.match(r'^[\s\u3000\x14]*＜(.+?)＞(.*)$',l,re.S)
    if m:flush();name=m[1];cur=m[2];continue
    if cur and (cur.endswith(CLICK) or l.startswith('\u3000')):flush()
    cur+=(' ' if cur else '')+l
  flush();return o
