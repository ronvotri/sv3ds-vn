"""Adjust a locally converted SDVB font's line step; back up before changing.

The source FNT's lineHeight is not propagated into this native format by the
pinned converter. Keep this separate from source XNB/font metrics generation.
"""
from pathlib import Path
import struct,argparse,os

def apply(path,height):
 b=path.read_bytes()
 if b[:4]!=b'SDVB' or len(b)<8:raise ValueError('Unknown bitmap font format')
 count=struct.unpack_from('<H',b,4)[0]
 if len(b)!=8+count*12:raise ValueError('Invalid bitmap glyph records')
 if not 1<=height<128:raise ValueError('Invalid line height')
 if b[6]==height:return
 if b[6]!=14:raise ValueError('Unexpected source line step, inspect first')
 backup=path.with_name(path.name+'.line14-backup')
 if backup.exists() and backup.read_bytes()!=b:raise ValueError('Different backup already exists')
 if not backup.exists():backup.write_bytes(b)
 changed=bytearray(b);changed[6]=height;tmp=path.with_name(path.name+'.new')
 tmp.write_bytes(changed);os.replace(tmp,path)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('height',type=int);a=p.parse_args();apply(a.font,a.height)
