#!/usr/bin/env python3
"""Builds an English patch for the 3DS version of True Remembrance from your own files. Nothing of the game or of the translations is
included here. See README.md."""
import argparse,hashlib,json,shutil,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'steps'))
TID='0004000000052E00';CODE='3b7230fe0e792be0bdfd6eb21e97b64a528259c07c7fc68680f47ad9d3c981b5'
def die(m):sys.exit('\nERROR: '+m)
def say(m):print('== '+m,flush=True)
def main():
  a=argparse.ArgumentParser(description=__doc__.split('\n')[0]);A=a.add_argument
  A('--dump',required=True,help='your decrypted .cia/.3ds/.cxi of the 3DS version');A('--pc',required=True,help="insani's English PC version: the installer, true.exe or its folder");A('--patch',required=True,help='the July Society patch: the zip or a patch.xp3')
  A('--out',default='output',help='where the luma folder goes (default: output)');o=a.parse_args()
  try:import numpy,PIL
  except ImportError as e:die(f'{e}: run  pip install -r requirements.txt')
  import ctr,font,kag,lz,pictures,program,sources,story
  t=time.time();say('reading the 3DS dump');p=Path(o.dump)
  if not p.exists():die(f'{p} not found')
  try:d=ctr.Dump(p)
  except ctr.DumpError as e:die(f'{p.name} {e}')
  if d.title!=TID:die(f'{p.name} is title {d.title}, not {TID} (True Remembrance)')
  if hashlib.sha256(d.code).hexdigest()!=CODE:die(f'the program in {p.name} is not the original one. The dump is modified or incomplete, and a patch made from it could crash. Dump the game again.')
  def rom(n):
    if '/'+n not in d.files:return None
    f,z=d.files['/'+n];return d.at(d.data+f,z)
  say('reading the PC version and the patch')
  try:P=sources.pc_version(o.pc);J=sources.july_patch(o.patch)
  except sources.SourceError as e:die(str(e))
  F={};say('font and program');C=bytearray(d.code);f,W=font.build(rom,C);F.update(f);program.build(C,W);ips=program.ips(d.code,bytes(C))
  say('story');n=0
  for s,(w,k) in story.FILES.items():
    N=[f'data/{s}{x}.bin.LzSS.BIN' for x in('','Index','Log')];r=story.build(s,*(lz.load(rom(x)) for x in N),kag.pages((P,J)[w][k]),W)
    for x,b in zip(N,r):F[x]=lz.save(b)
    n+=sum(l for _,l,_ in r[3])
  print(f'   {n} pages');say('pictures');F.update(pictures.build(rom,P,J)[0])
  out=Path(o.out)/'luma/titles'/TID;shutil.rmtree(out/'romfs',ignore_errors=True)
  for k,b in F.items():q=out/'romfs'/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
  (out/'code.ips').write_bytes(ips);ref=json.loads((HERE/'reference.json').read_text());H={q.relative_to(out).as_posix():hashlib.sha256(q.read_bytes()).hexdigest() for q in sorted(out.rglob('*')) if q.is_file()}
  same=sum(ref.get(k)==v for k,v in H.items());say(f'done in {time.time()-t:.0f} s: {len(H)} files, {same} identical to the reference build');diff=[k for k,v in H.items() if ref.get(k)!=v]
  if diff:print('   different:',', '.join(diff[:12]),'\n   Pictures and fonts can differ a little with other versions of Pillow. That is harmless.')
  print(f'\nCopy {Path(o.out)/"luma"} to the root of the SD card.');return H
if __name__=='__main__':main()
