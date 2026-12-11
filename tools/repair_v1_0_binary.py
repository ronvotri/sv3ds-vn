"""Rebuild the exact released 1.0 binary with ARM11/VFPv2 font hooks."""
from pathlib import Path
import struct,json,argparse
from ctr_binary import Binary,sha
from patch_dialogue_fraction import patch,HOOKS
from patch_dialogue_size import SITES
from prepare_native_ui import PIN

OLD='b1281b6ab1b73680d71e73ea3369aebf042bb86223ab117007b74690ba8a4491'
UI='b847a94a9163529c8ae6a19ffd89228fc28ed1795ed4f0486090f3f13209cf99'
def repair(released,official):
 if sha(released)!=OLD or sha(official)!=PIN:raise ValueError('Unaudited input binary')
 b=Binary(released);o=Binary(official);delta=b.cs-o.cs
 if delta!=112 or b.va!=o.va:raise ValueError('Unexpected 1.0 layout')
 out=bytearray(released[:b.fo[0]+o.cs]+released[b.fo[1]:])
 struct.pack_into('<I',out,16,o.cs)
 for field in (32,40):
  v=struct.unpack_from('<I',released,field)[0]
  if v:struct.pack_into('<I',out,field,v-delta)
 for site,_,_ in SITES+HOOKS:out[o.fo[0]+site:o.fo[0]+site+4]=official[o.fo[0]+site:o.fo[0]+site+4]
 if sha(out)!=UI:raise ValueError('Restoring native UI build failed hash guard')
 result,report,_=patch(bytes(out),dict(source_sha256=PIN,target_sha256=UI),1.6)
 report['repairs_released_sha256']=OLD
 report['crash_pc']='0x003e4898'
 report['cause']='VFPv3 VMOV immediate unsupported by ARM11 MPCore/VFPv2'
 return result,report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('released',type=Path);p.add_argument('official',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise ValueError('Use a fresh output')
 result,report=repair(a.released.read_bytes(),a.official.read_bytes());a.out.write_bytes(result);a.out.with_suffix('.report.json').write_text(json.dumps(report,indent=2))
 print(json.dumps(report))
