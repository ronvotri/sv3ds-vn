"""Pinned fractional NPC font, without changing shared menu font/atlas.

Only NPC drawing and page measurement receive a private sentinel scale.
Three hooks replace its quantized bitmap factor with the requested factor.
Hooks occupy previously unmapped padding in the last original code page;
all original virtual segment addresses, relocations and assets stay intact.
"""
from pathlib import Path
import struct,json,argparse
from ctr_binary import Binary,sha
from patch_dialogue_size import SITES
from prepare_native_ui import PIN

SENTINEL=3.75
HOOKS=[(0x1c70c0,'cmp r0, r4','width'),(0x1c7d60,'vadd.f32 s0,s0,s0','height'),(0x1c74f0,'cmp r2,#0','draw')]

def assemble_hooks(start,factor):
 # Preassembled ARM/VFP templates; the Windows end-user tool needs no
 # assembler, compiler or Keystone DLL. Only B displacements and the final
 # local float literal depend on this build. ARM execution tests cover them.
 templates={
  'width':('040050e1','026b2ded0e6ab0ee460ab4ee10faf1ee027a9f0d026bbdec040050e1038afbeacdcccc3f'),
  'height':('000a30ee','026b2ded0e6ab0ee467ab4ee10faf1ee036a9f0d060a200e000a301e026bbdec218dfbeacdcccc3f'),
  'draw':('000052e3','027b2ded0e7ab0ee476af4ee10faf1ee028adf0d027bbdec000052e3fc8afbeacdcccc3f')}
 def branch(source,target):
  delta=target-source-8
  if delta%4 or not -(1<<25)<=delta<(1<<25):raise ValueError('ARM branch out of range')
  return struct.pack('<I',0xea000000|((delta//4)&0xffffff))
 rows=[]
 for site,original,kind in HOOKS:
  expected,hexcode=templates[kind];payload=bytearray.fromhex(hexcode)
  payload[-8:-4]=branch(start+len(payload)-8,site+4);payload[-4:]=struct.pack('<f',factor)
  rows.append(dict(site=site,start=start,kind=kind,expected=bytes.fromhex(expected),branch=branch(site,start),payload=bytes(payload)));start+=len(payload)
 return rows,bytes.fromhex('0e1ab0ee')

def patch(binary,report,factor=1.6):
 if not .6<=factor<=2:raise ValueError('Unsupported experimental factor')
 if report['source_sha256']!=PIN or report['target_sha256']!=sha(binary):raise ValueError('Unverified source build')
 b=Binary(binary);rows,sentinel=assemble_hooks(b.cs,factor);tail=b''.join(r['payload'] for r in rows)
 if (b.cs+len(tail)+4095)&~4095 != b.va[1]:raise ValueError('Hooks exceed existing code-page padding')
 if b.cs%4 or len(tail)%4:raise ValueError('Unaligned ARM code')
 out=bytearray(binary[:b.fo[1]])+tail+binary[b.fo[1]:]
 struct.pack_into('<I',out,16,b.cs+len(tail))
 for field in (32,40):
  value=struct.unpack_from('<I',binary,field)[0]
  if value:struct.pack_into('<I',out,field,value+len(tail))
 changes=[]
 for address,expected,reason in SITES:
  pos=b.fo[0]+address
  if binary[pos:pos+4]!=bytes.fromhex(expected):raise ValueError('NPC callsite changed')
  out[pos:pos+4]=sentinel;changes.append(dict(offset=hex(address),purpose=reason))
 for row in rows:
  pos=b.fo[0]+row['site']
  if binary[pos:pos+4]!=row['expected']:raise ValueError('Font quantizer changed: '+row['kind'])
  out[pos:pos+4]=row['branch'];changes.append(dict(offset=hex(row['site']),purpose='sentinel-only '+row['kind']))
 check=Binary(out)
 assert check.va==b.va and check.ds==b.ds and check.bs==b.bs
 assert out[check.fo[1]:check.end]==binary[b.fo[1]:b.end]
 assert out[check.end:check.reloc_end]==binary[b.end:b.reloc_end]
 assert out[check.icon_off:check.icon_off+check.icon_size]==binary[b.icon_off:b.icon_off+b.icon_size]
 allowed={b.fo[0]+a+i for a in [r['site'] for r in rows]+[s[0] for s in SITES] for i in range(4)}
 assert all(x==y or i in allowed for i,(x,y) in enumerate(zip(binary[b.fo[0]:b.fo[1]],out[b.fo[0]:b.fo[1]]),start=b.fo[0]))
 result=dict(source_sha256=sha(binary),official_source_sha256=PIN,target_sha256=sha(out),
             bitmap_factor=factor,ratio_of_prior_chat2=factor/2,private_sentinel=SENTINEL,
             code_padding_bytes_used=len(tail),original_segment_addresses_preserved=True,
             shared_font_assets_changed=False,changes=changes,runtime_verified=False,release_ready=False)
 return bytes(out),result,rows

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('report',type=Path);p.add_argument('out',type=Path);p.add_argument('--factor',type=float,default=1.6);a=p.parse_args()
 if a.out.exists():raise ValueError('Use a fresh output')
 out,report,_=patch(a.binary.read_bytes(),json.loads(a.report.read_text()),a.factor)
 a.out.write_bytes(out);a.out.with_suffix('.report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
