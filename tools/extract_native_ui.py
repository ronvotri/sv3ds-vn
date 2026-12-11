"""Reconstruct private RU-value/EN-key pairs from typed rodata relocations."""
from pathlib import Path
from collections import defaultdict
import json,re,struct
from ctr_binary import Binary,sha
from prepare_native_ui import PIN
from project_paths import root as project_root

def main():
 root=project_root();work=root/'work'
 b=Binary((root/'reference/sdv3ds.3dsx').read_bytes())
 if sha(b.b)!=PIN:raise ValueError('Unknown binary; inspect new localization table first')
 strings=b.strings();pairs=[];matches=[];by_ru=defaultdict(set)
 for f in (work/'original-ru-export').rglob('*.ru-RU.json'):
  rel=f.relative_to(work/'original-ru-export').as_posix();base=rel.replace('.ru-RU.json','')
  translation=work/'translation-export'/(base+'_vi.json')
  if not translation.exists():continue
  ru=json.loads(f.read_text(encoding='utf-8'));vi=json.loads(translation.read_text(encoding='utf-8'))
  if isinstance(ru,dict) and isinstance(vi,dict):
   for key,value in ru.items():
    if isinstance(value,str) and isinstance(vi.get(key),str):by_ru[value].add(vi[key])
 for ident,row in strings.items():
  s=row['source']
  if not re.search('[\u0400-\u04ff]',s) or s in ('д5','Э5','А='):continue
  english=set()
  for loc,target,sub,kind in b.relocations:
   if target not in row['targets'] or not b.fo[1]+4<=loc<b.fo[2]:continue
   previous=struct.unpack_from('<I',b.b,loc-4)[0]&0x0fffffff
   en=b.read_string(previous)
   if en and en.isascii() and any(c.isalpha() for c in en):english.add(en)
  pairs.append(dict(id=ident,ru=s,english_candidates=sorted(english)))
  if len(by_ru[s])==1:matches.append(dict(id=ident,source=s,translation=next(iter(by_ru[s]))))
 for name,rows in [('native-en-ru-pairs.json',pairs),('native-ui-exact-matches.json',matches)]:
  (work/name).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(dict(native_values=len(pairs),unambiguous_pc_ru_matches=len(matches))))

if __name__=='__main__':main()
