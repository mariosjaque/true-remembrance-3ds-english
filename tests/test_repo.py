"""python -m unittest discover tests"""
import subprocess,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R/'steps'))
import ctr,kag,lz,sources,story
class Repo(unittest.TestCase):
  def test_no_game_files(self):
    f=[x for x in subprocess.run(['git','ls-files'],cwd=R,capture_output=True,text=True).stdout.split('\n') if x]
    self.assertEqual([x for x in f if Path(x).suffix not in('.py','.md','.txt','.json','.ttf','') and Path(x).name!='.gitignore'],[])
    for x in f:self.assertLess((R/x).stat().st_size,700_000,x)
class Compression(unittest.TestCase):
  def test_round_trip(self):
    for d in(b'',b'a',b'abcabcabcabcabc'*50,bytes(range(256))*3,b'\0'*5000):self.assertEqual(lz.load(lz.save(d)) if d else b'',d)
class Script(unittest.TestCase):
  def test_italics(self):self.assertEqual(kag.unkana('x ドダパダネ y'),'x *never* y')
  def test_pages(self):
    b='[nowait]\\\n[wrap text="＜A＞"]＜A＞\n[endnowait]\\\n“One.[l]  Two.”[p]\n\u3000Three.[p]\n'.encode('utf-16');self.assertEqual(kag.pages(b),[[('A','“One.\x14 Two.”')],[('','Three.')]])
  def test_rows_fit(self):
    S=story.Setter({'ASCII':bytes([4]+[8]*95),'ITALIC':bytes([8]*86)});r,named=S.page([('Someone','word '*40)]);self.assertTrue(named)
    self.assertTrue(all(sum(w for _,w in x)<=story.WIDTH for x in r));self.assertGreater(len(r),3)
class Inputs(unittest.TestCase):
  def test_rejects_other_files(self):
    with self.assertRaises(ctr.DumpError):ctr.Dump(R/'README.md')
    with self.assertRaises(sources.SourceError):sources.pc_version(R/'README.md')
if __name__=='__main__':unittest.main()
