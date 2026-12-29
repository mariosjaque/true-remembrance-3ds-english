"""python -m unittest discover tests"""
import subprocess,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R/'steps'))
sys.path.insert(1,str(R/"steps/video"));import ctr,kag,lz,moflex,sources,story
class Repo(unittest.TestCase):
  def test_no_game_files(self):
    f=[x for x in subprocess.run(['git','ls-files'],cwd=R,capture_output=True,text=True).stdout.split('\n') if x]
    self.assertEqual([x for x in f if Path(x).suffix not in('.py','.md','.txt','.json','.ttf','') and Path(x).name!='.gitignore'],[])
    for x in f:self.assertLess((R/x).stat().st_size,700_000,x)
class Compression(unittest.TestCase):
  def test_round_trip(self):
    for d in(b'',b'a',b'abcabcabcabcabc'*50,bytes(range(256))*3,b'\0'*5000):self.assertEqual(lz.load(lz.save(d)) if d else b'',d)
  def test_no_overlap(self):
    # copies longer than their distance come out broken on the console
    b=lz.enc(b'\1'*3000+b'\2\3'*900);e=b[0];i=1
    while i<len(b):
      if b[i]!=e or b[i+1]==e:i+=1+(b[i]==e);continue
      self.assertLessEqual(b[i+2],b[i+1]-(b[i+1]>e));i+=3
class Program(unittest.TestCase):
  def test_room_for_luma(self):
    # Luma3DS writes its LayeredFS routine right after the code (0x1b5c54) and a path after the read-only data (0x1de42c)
    import json
    J=json.loads((R/'steps/hooks.json').read_text());P=[(int(a,16),int(a,16)+len(h)//2) for a,h in J['code']]+[(int(a,16),int(b,16)) for a,b in J['room']]
    for a,b in((0x1b5c54,0x1b5c54+400),(0x1de42c,0x1de42c+64)):
      for x,y in P:self.assertTrue(y<=a or x>=b,hex(x))
  def test_old_processor(self):
    # vmov.f32 with a number is VFPv3; the 3DS stops there
    import json,struct
    for a,h in json.loads((R/'steps/hooks.json').read_text())['code']:
      for w in struct.unpack(f'<{len(h)//8}I',bytes.fromhex(h)):self.assertFalse(w>>28==14 and w&0x0fb00ef0==0x0eb00a00 or w&0x0ff00000==0x03000000,a)
class Script(unittest.TestCase):
  def test_italics(self):self.assertEqual(kag.unkana('x ドダパダネ y'),'x *never* y')
  def test_pages(self):
    b='[nowait]\\\n[wrap text="＜A＞"]＜A＞\n[endnowait]\\\n“One.[l]  Two.”[p]\n\u3000Three.[p]\n'.encode('utf-16');self.assertEqual(kag.pages(b),[[('A','“One.\x14 Two.”')],[('','Three.')]])
  def test_rows_fit(self):
    S=story.Setter({'ASCII':bytes([4]+[8]*95),'ITALIC':bytes([8]*86)});r,named=S.page([('Someone','word '*40)]);self.assertTrue(named)
    self.assertTrue(all(sum(w for _,w in x)<=story.WIDTH for x in r));self.assertGreater(len(r),3)
class Video(unittest.TestCase):
  def test_container(self):
    P=[];key=lambda i:i in(0,40)
    for i in range(200):P+=[(0,bytes([0,128*key(i)])+bytes([i])*(9000 if key(i) else 300),1+i*33366),(1,bytes([7])*1544,1+i*33366)]
    desc=bytes([0,0]);d=moflex.mux(P,desc,200,6673200);self.assertEqual(moflex.packets(d)[1:],P);self.assertEqual(moflex.rebuild(d),d)
class Rows(unittest.TestCase):
  def test_dots_stay(self):
    S=story.Setter({'ASCII':bytes([4]+[8]*95),'ITALIC':bytes([8]*86)})
    for n in range(20,40):
      for row in S.lines('a'*n+' bb ... cc',274,274)[1:]:self.assertFalse(b''.join(b for b,_ in row).startswith(b'.'),n)
class Inputs(unittest.TestCase):
  def test_rejects_other_files(self):
    with self.assertRaises(ctr.DumpError):ctr.Dump(R/'README.md')
    with self.assertRaises(sources.SourceError):sources.pc_version(R/'README.md')
if __name__=='__main__':unittest.main()
