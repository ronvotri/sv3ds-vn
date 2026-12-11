"""Fail closed on source-pack or decoded-PC-input drift. No writes to inputs."""
from pathlib import Path
import hashlib,json

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(original,mod,lock):
 expected=json.loads(Path(lock).read_text(encoding='utf-8'))
 for group,base in [('translation',Path(mod)),('original_exports',Path(original))]:
  for row in expected[group]:
   relative=Path(row['file'])
   if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe input manifest path')
   f=base/relative
   if not f.is_file() or digest(f)!=row['sha256']:raise ValueError('Input version changed: '+group+'/'+row['file'])
 return expected
