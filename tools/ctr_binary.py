"""3DSX relocation-aware text catalogs. Input binaries are always read-only.

Append UTF-8 translations after the original BSS, materialize that BSS as zeroes,
and redirect only actual relocation entries. No instruction/address guessing.
"""
from pathlib import Path
from collections import Counter
import struct,hashlib,json,re,unicodedata,argparse

def text_id(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
TOKENS=re.compile(r'%(?:\d+\$)?[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?(?:hh|ll|[hljztL])?[diuoxXfFeEgGaAcspn%]')

def format_matches(s):
 for m in TOKENS.finditer(s):
  # Natural labels such as "30 % against Ghost" are not printf formats.
  if re.search(r'\d\s*$',s[:m.start()]) and re.match(r'%\s+(?:[^\W\d_]{2,}|a\b)',s[m.start():]):continue
  yield m

def format_tokens(s):return [m.group() for m in format_matches(s)]

def numeric_tokens(s):
 parts=[];last=0
 for m in format_matches(s):parts.append(s[last:m.start()]);last=m.end()
 parts.append(s[last:]);return re.findall(r'\d+(?:[.,]\d+)*',''.join(parts))

class Binary:
 def __init__(self,b):
  self.b=bytes(b)
  if b[:4]!=b'3DSX' or len(b)<44:raise ValueError('Not an extended 3DSX')
  self.hdr,self.rh=struct.unpack_from('<HH',b,4)
  if self.hdr<44 or self.rh%4 or self.rh<8:raise ValueError('Unsupported 3DSX header')
  self.cs,self.rs,self.ds,self.bs=struct.unpack_from('<4I',b,16)
  if self.bs>self.ds:raise ValueError('Invalid BSS')
  self.nt=self.rh//4
  self.counts=struct.unpack_from('<'+str(3*self.nt)+'I',b,self.hdr)
  a=self.hdr+3*self.rh;self.fo=[a,a+self.cs,a+self.cs+self.rs]
  self.va=[0,(self.cs+4095)&~4095,((self.cs+4095)&~4095)+((self.rs+4095)&~4095)]
  self.end=self.fo[2]+self.ds-self.bs
  if self.end>len(b):raise ValueError('Truncated segments')
  cur=self.end;self.relocations=[]
  for seg in range(3):
   for kind in range(self.nt):
    pos=0
    for _ in range(self.counts[seg*self.nt+kind]):
     skip,patch=struct.unpack_from('<HH',b,cur);cur+=4;pos+=skip*4
     for _ in range(patch):
      if pos+4>[self.cs,self.rs,self.ds-self.bs][seg]:raise ValueError('Relocation outside loaded segment')
      loc=self.fo[seg]+pos;v=struct.unpack_from('<I',b,loc)[0]
      if kind<2:self.relocations.append((loc,v&0x0fffffff,v>>28,kind))
      pos+=4
  self.reloc_end=cur
  self.icon_off,self.icon_size,self.romfs_off=struct.unpack_from('<3I',b,32)
  self.has_romfs=bool(self.romfs_off)
  if not self.has_romfs:self.romfs_off=len(b)  # Extended 3DSX may legitimately omit ROMFS.
  if cur>self.icon_off or self.icon_off+self.icon_size>self.romfs_off or self.romfs_off>len(b):raise ValueError('Invalid trailing asset offsets')
 def read_string(self,target):
  if not self.va[1]<=target<self.va[1]+self.rs:return None
  p=self.fo[1]+target-self.va[1];end=self.b.find(b'\0',p,min(p+8192,self.fo[2]))
  if end<0:return None
  try:s=self.b[p:end].decode('utf-8')
  except UnicodeDecodeError:return None
  return s if len(s)>=2 and all(c.isprintable() or c in '\n\r\t' for c in s) else None
 def strings(self):
  rows={}
  for loc,target,sub,kind in self.relocations:
   s=self.read_string(target)
   if s is not None and any(c.isalpha() for c in s):
    row=rows.setdefault(text_id(s),dict(id=text_id(s),source=s,targets=[],references=0));row['references']+=1
    if target not in row['targets']:row['targets'].append(target)
  return rows
 def apply(self,catalog):
  if catalog.get('source_sha256')!=sha(self.b):raise ValueError('Source SHA256 does not match catalog; review this version first')
  rows=self.strings();mapping={};pool=bytearray();pool_offsets={};missing=[];applied=[]
  for entry in catalog['strings']:
   if entry.get('status') not in ('translated','reviewed','fallback'):continue
   ident=entry['id'];s=entry['translation']
   if ident not in rows:missing.append(ident);continue
   original=rows[ident]['source']
   if original.startswith(('RO3DS','sdmc:','romfs:','https://','http://')):raise ValueError('Protected technical identifier: '+original)
   if not s or '\0' in s or unicodedata.normalize('NFC',s)!=s:raise ValueError('Invalid NFC translation '+ident)
   if format_tokens(s)!=format_tokens(original):raise ValueError('Printf placeholders changed: '+original)
   if Counter(re.findall(r'\{\d+(?:[^{}]*)\}',s))!=Counter(re.findall(r'\{\d+(?:[^{}]*)\}',original)):raise ValueError('Indexed placeholders changed: '+original)
   if Counter(numeric_tokens(s))!=Counter(numeric_tokens(original)):raise ValueError('Numeric constants changed: '+original)
   if s==original:continue
   if s not in pool_offsets:
    pool_offsets[s]=len(pool);pool.extend(s.encode('utf-8')+b'\0')
   dest=self.va[2]+self.ds+pool_offsets[s]
   if dest>=0x10000000:raise ValueError('3DSX text pool exceeds address range')
   for target in rows[ident]['targets']:mapping[target]=dest
   applied.append(ident)
  if not applied:raise ValueError('No matching translations; refusing to create an unlocalized output')
  # Preserve each original instruction, segment address and BSS byte. The new
  # pool begins after __bss_end__, beyond the original runtime BSS clear range.
  delta=self.bs+len(pool);out=bytearray(self.b[:self.end])+bytearray(self.bs)+pool+self.b[self.end:]
  struct.pack_into('<II',out,24,self.ds+len(pool),0)
  for off in (32,40):
   old=struct.unpack_from('<I',self.b,off)[0]
   if old:struct.pack_into('<I',out,off,old+delta)
  patched=0
  for loc,target,sub,kind in self.relocations:
   if target in mapping:
    if (kind==0 and sub!=0) or (kind==1 and sub not in (0,1)):raise ValueError('Unsupported relocation subtype')
    struct.pack_into('<I',out,loc,(sub<<28)|mapping[target]);patched+=1
  check=Binary(out)
  assert out[check.romfs_off:]==self.b[self.romfs_off:]
  assert out[check.icon_off:check.icon_off+check.icon_size]==self.b[self.icon_off:self.icon_off+self.icon_size]
  assert out[self.end:self.end+self.bs]==bytes(self.bs)
  report=dict(source_sha256=sha(self.b),target_sha256=sha(out),translated_strings=len(applied),redirected_references=patched,missing_catalog_ids=missing,pool_bytes=len(pool),original_bss_bytes=self.bs,romfs_unchanged=True,icon_unchanged=True,relocation_strategy='materialize original BSS, append pool beyond original BSS end, redirect only typed relocation entries',hardware_tested=False)
  return bytes(out),report

def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=['extract','apply']);p.add_argument('binary',type=Path);p.add_argument('--catalog',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();b=Binary(a.binary.read_bytes())
 if a.command=='extract':
  a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(dict(source_sha256=sha(b.b),strings=list(b.strings().values())),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 else:
  if a.out.resolve()==a.binary.resolve() or a.out.exists():raise ValueError('Use a fresh output; never overwrite source or existing output')
  result,report=b.apply(json.loads(a.catalog.read_text(encoding='utf-8')));a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(result);a.out.with_suffix('.report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
