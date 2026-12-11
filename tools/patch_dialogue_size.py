"""Pinned NPC-dialogue-only font selection and matching page measurements.

The engine draws small UI text through SpriteFont below scale 0.53, then
selects the BMFont route at 1x/2x. A requested scale of 2 selects the latter's
2x drawing, with the original 15px atlas. No shared font or menu scale changes.
"""
from pathlib import Path
import argparse,json,hashlib,struct
from ctr_binary import Binary,sha
from prepare_native_ui import PIN

SITES=[(0xe66b4,'2a1a1fed','NPC page full-text height'),
       (0xe674c,'501a1fed','NPC page word-boundary height'),
       (0xeb318,'691a9fed','NPC typewriter dialogue body')]
VMOV_S2_2=bytes.fromhex('001ab0ee')

def patch(binary,report):
 if report['source_sha256']!=PIN or report['target_sha256']!=sha(binary):raise ValueError('Unverified native UI build')
 parsed=Binary(binary);out=bytearray(binary);changes=[]
 for address,expected,reason in SITES:
  pos=parsed.fo[0]+address
  if binary[pos:pos+4]!=bytes.fromhex(expected):raise ValueError('Dialogue renderer changed at '+hex(address))
  out[pos:pos+4]=VMOV_S2_2;changes.append(dict(code_offset=hex(address),before=expected,after=VMOV_S2_2.hex(),reason=reason))
 changed={i for i,(a,b) in enumerate(zip(binary,out)) if a!=b}
 allowed={parsed.fo[0]+address+i for address,_,_ in SITES for i in range(4)}
 if not changed<=allowed:raise AssertionError('Unexpected binary changes')
 return bytes(out),dict(source_sha256=sha(binary),target_sha256=sha(out),changes=changes,
                       shared_fonts_changed=False,menu_scales_changed=False,
                       dialogue_runtime_verified=False,release_ready=False)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('report',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise ValueError('Use a fresh output')
 result,report=patch(a.binary.read_bytes(),json.loads(a.report.read_text()))
 a.out.write_bytes(result);a.out.with_suffix('.report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
