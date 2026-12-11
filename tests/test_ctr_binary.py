import unittest,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from ctr_binary import Binary,sha,text_id

def sample():
 header=struct.pack('<4sHH9I',b'3DSX',44,8,0,0,4,16,20,16,120,4,0)
 counts=struct.pack('<6I',1,0,0,0,0,0)
 return header+counts+struct.pack('<I',4096)+b'Hello %s!\0'.ljust(16,b'\0')+b'DATA'+struct.pack('<HH',0,1)+bytes(24)+b'ICON'

class Relocations(unittest.TestCase):
 def catalog(self,b,s='Xin chào %s!'):
  return dict(source_sha256=sha(b),strings=[dict(id=text_id('Hello %s!'),translation=s,status='translated')])
 def test_no_romfs_preserves_icon_bss_and_reference(self):
  b=sample();src=Binary(b);out,r=src.apply(self.catalog(b));dst=Binary(out)
  self.assertFalse(dst.has_romfs);self.assertEqual(out[40:44],bytes(4))
  self.assertEqual(out[dst.icon_off:dst.icon_off+4],b'ICON')
  self.assertEqual(out[src.end:src.end+16],bytes(16))
  ptr=struct.unpack_from('<I',out,src.fo[0])[0]
  self.assertEqual(ptr,src.va[2]+src.ds)
  off=dst.fo[2]+ptr-dst.va[2]
  self.assertEqual(out[off:out.index(0,off)].decode(),'Xin chào %s!')
 def test_wrong_version_rejected(self):
  b=sample();c=self.catalog(b);c['source_sha256']='0'*64
  with self.assertRaises(ValueError):Binary(b).apply(c)
 def test_changed_format_rejected(self):
  b=sample()
  with self.assertRaises(ValueError):Binary(b).apply(self.catalog(b,'Xin chào %d!'))

if __name__=='__main__':unittest.main()
