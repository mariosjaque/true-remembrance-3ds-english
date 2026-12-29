"""Program changes: the assembled hooks, the letter widths and the menu and system messages. Output: code.ips"""
import json,struct
from pathlib import Path
B=0x100000
# in place: address, English
MSG=[
 *[(a,'Text speed') for a in(0x124238,0x124c88,0x172180)],*[(a,'Reset data') for a in(0x124248,0x124c98,0x172190)],
 (0x1247bc,'     Reset all save data?'),
 (0x1249e4,'        Save complete.'),(0x143554,'        Save complete.'),(0x144e90,'        Save complete.'),(0x14004c,'        Load complete.'),
 (0x124a08,'     Save data erased.'),(0x144f70,'     Saving...'),(0x144eb0,'Not enough free space\nfor the save data.'),
 (0x144a78,'      Save here?'),(0x144a94,' Yes'),(0x144aa0,'   No'),
 *[(a,'  The game could not be saved.\n  Turn the system off, reinsert\n  the SD card and try again.') for a in(0x1c04a0,0x1c052c,0x1c0618)],
 (0x1c042c,'  The save could not be loaded.\n  Turn the system off, reinsert\n  the SD card and try again.'),
 (0x1c059c,'  The save could not be erased.\n  Turn the system off, reinsert\n  the SD card and try again.'),
 (0x171a40,'Instant'),(0x171a54,'Fast'),(0x171a5c,'Normal'),(0x171a64,'Slow'),
 (0x1db57c,'Changes the volume\nof the music.'),(0x1db530,'Changes the volume\nof the sounds.'),(0x1db554,'Shows or hides\nreadings.'),
 (0x1db5a0,'Sets how fast the\ntext appears.'),(0x1db5c4,'Erases all of the\nsave data.'),(0x1db50c,'Returns to the\ntitle screen.'),(0x1db4e8,'Returns to the\nmenu.'),
 # the options opened from the title screen have their own copies
 (0x15bf34,'Changes the volume\nof the music.'),(0x15bf58,'Changes the volume\nof the sounds.'),(0x15bf7c,'Sets how fast the\ntext appears.'),
 (0x15bfa0,'Erases all of the\nsave data.'),(0x15bfc4,'Returns to the\ntitle screen.'),(0x15bfe8,'Returns to the\nmenu.')]
# chapter names on the save slots. They are longer than the Japanese ones, so they move within the space of all of them
TITLE={0x1dbab2:'Prologue: The Girl and the Snow',0x1db69e:'I: of a town where it snows ...',0x1dbac6:'II: the self-deceived',0x1dbaa0:'III: zero sum',0x1dbb0e:'Interlude: bring your A game',
 0x1dbada:'IV: ohne worte',0x1dbafa:'V: good girls say goodbye ...',0x1dbaf2:'VI: La',0x1db67c:'VII: of a cat in the rain ...',0x1db5e8:'Epilogue: true remembrance',0x1db5fe:'Afterstory: Capriccio'}
POOL=[(0x1db5e8,0x1db6ba),(0x1dbaa0,0x1dbb1e)]
def build(code,widths):
  """code: bytearray (glyph tables already changed)"""
  J=json.loads((Path(__file__).parent/'hooks.json').read_text());T={k:int(v,16) for k,v in J['tables'].items()}
  for a,b in J['room']:assert not any(code[int(a,16)-B:int(b,16)-B]),'the spare room in the program is not empty'
  for k,v in widths.items():code[T[k]-B:T[k]-B+len(v)]=v
  for a,h in J['code']:h=bytes.fromhex(h);a=int(a,16);code[a-B:a-B+len(h)]=h
  for a,s in MSG:
    n=code.index(0,a-B)-(a-B)+1;assert code[a-B]>=0x80,hex(a);s=s.encode('ascii');assert len(s)<n,(hex(a),n,s);code[a-B:a-B+n]=s.ljust(n,b'\0')
  where={};free=[list(p) for p in POOL]
  for a,b in POOL:code[a-B:b-B]=bytes(b-a)
  for old,s in sorted(TITLE.items(),key=lambda t:-len(t[1])):
    s=s.encode('ascii')+b'\0';p=next(p for p in free if p[1]-p[0]>=len(s));code[p[0]-B:p[0]-B+len(s)]=s;where[old]=p[0];p[0]+=len(s)
  n=0
  for i in range(0x1df000-B,len(code)-3,4):
    v=struct.unpack_from('<I',code,i)[0]
    if v in where:struct.pack_into('<I',code,i,where[v]);n+=1
  assert n>=11*5,n
def ips(a,b):
  assert len(a)==len(b);o=bytearray(b'PATCH');i=0;n=len(a)
  while i<n:
    if a[i:i+4096]==b[i:i+4096]:i+=4096;continue
    if a[i]==b[i]:i+=1;continue
    j=i;last=i
    while j<n and j-last<8 and j-i<0xfff0:
      if a[j]!=b[j]:last=j
      j+=1
    e=last+1;s=i-1 if i==0x454f46 else i
    o+=s.to_bytes(3,'big')+(e-s).to_bytes(2,'big')+b[s:e];i=e
  return bytes(o+b'EOF')
def apply(a,p):
  a=bytearray(a);i=5
  while p[i:i+3]!=b'EOF':o=int.from_bytes(p[i:i+3],'big');n=int.from_bytes(p[i+3:i+5],'big');a[o:o+n]=p[i+5:i+5+n];i+=5+n
  return bytes(a)
