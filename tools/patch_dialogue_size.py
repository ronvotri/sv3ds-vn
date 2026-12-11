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
def patch(binary,report):
 # Keep the old command usable without reintroducing its VFPv3-only VMOV.
 from patch_dialogue_fraction import patch as compatible_patch
 result,details,_=compatible_patch(binary,report,2.0)
 return result,details

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('report',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise ValueError('Use a fresh output')
 result,report=patch(a.binary.read_bytes(),json.loads(a.report.read_text()))
 a.out.write_bytes(result);a.out.with_suffix('.report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
