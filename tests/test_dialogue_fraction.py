"""Execute the real ARM hooks, including both sentinel and ordinary UI paths."""
import sys,unittest,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'work/python-tools'))
from patch_dialogue_fraction import assemble_hooks
from unicorn import Uc,UcError,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import *

def bits(value):return struct.unpack('<I',struct.pack('<f',value))[0]
def value(uc,reg):return struct.unpack('<f',struct.pack('<I',uc.reg_read(reg)))[0]

class DialogueFraction(unittest.TestCase):
 def test_vfpv3_immediate_rejected_by_real_target_cpu_model(self):
  uc=Uc(UC_ARCH_ARM,UC_MODE_ARM);uc.ctl_set_cpu_model(UC_CPU_ARM_11MPCORE)
  uc.mem_map(0x1000,0x1000);uc.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(UC_ARM_REG_FPEXC,0x40000000)
  uc.mem_write(0x1000,bytes.fromhex('0e6ab0ee'))
  with self.assertRaises(UcError):uc.emu_start(0x1000,0x1004)

 def test_npc_callsite_literals_on_arm11(self):
  _,sites=assemble_hooks(0x2e4894,1.6)
  for row in sites:
   uc=Uc(UC_ARCH_ARM,UC_MODE_ARM);uc.ctl_set_cpu_model(UC_CPU_ARM_11MPCORE)
   uc.mem_map(0,0x400000);uc.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(UC_ARM_REG_FPEXC,0x40000000)
   uc.mem_write(row['site'],row['branch']);uc.mem_write(row['start'],row['payload'])
   uc.reg_write(UC_ARM_REG_R12,123456);uc.emu_start(row['site'],row['site']+4,count=20)
   self.assertEqual(value(uc,UC_ARM_REG_S2),3.75)
   self.assertEqual(uc.reg_read(UC_ARM_REG_R12),123456)

 def test_arm_paths_and_register_preservation(self):
  rows,_=assemble_hooks(0x2e4894,1.6)
  for row in rows:
   for scale in [.4,.5,.6,1.0,2.0,3.75]:
    with self.subTest(kind=row['kind'],scale=scale):
     uc=Uc(UC_ARCH_ARM,UC_MODE_ARM);uc.ctl_set_cpu_model(UC_CPU_ARM_11MPCORE);uc.mem_map(0,0x400000);uc.mem_map(0x800000,0x10000)
     uc.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(UC_ARM_REG_FPEXC,0x40000000)
     uc.reg_write(UC_ARM_REG_SP,0x808000)
     uc.mem_write(row['site'],row['branch']);uc.mem_write(row['start'],row['payload'])
     for reg in [UC_ARM_REG_S12,UC_ARM_REG_S13,UC_ARM_REG_S14,UC_ARM_REG_S15]:uc.reg_write(reg,bits(7.25))
     uc.reg_write(UC_ARM_REG_R0,4);uc.reg_write(UC_ARM_REG_R4,9);uc.reg_write(UC_ARM_REG_R2,1)
     if row['kind']=='width':
      uc.reg_write(UC_ARM_REG_S0,bits(scale));uc.reg_write(UC_ARM_REG_S14,bits(2));result=UC_ARM_REG_S14;expected=1.6 if scale==3.75 else 2
      preserved=[UC_ARM_REG_S12,UC_ARM_REG_S13,UC_ARM_REG_S15]
     elif row['kind']=='height':
      uc.reg_write(UC_ARM_REG_S14,bits(scale));uc.reg_write(UC_ARM_REG_S0,bits(14));result=UC_ARM_REG_S0;expected=14*(1.6 if scale==3.75 else 2)
      preserved=[UC_ARM_REG_S12,UC_ARM_REG_S13,UC_ARM_REG_S15]
     else:
      uc.reg_write(UC_ARM_REG_S13,bits(scale));uc.reg_write(UC_ARM_REG_S17,bits(2));result=UC_ARM_REG_S17;expected=1.6 if scale==3.75 else 2
      preserved=[UC_ARM_REG_S12,UC_ARM_REG_S14,UC_ARM_REG_S15]
     uc.emu_start(row['site'],row['site']+4,count=100)
     self.assertAlmostEqual(value(uc,result),expected,places=5)
     for reg in preserved:self.assertEqual(value(uc,reg),7.25)
     self.assertEqual(uc.reg_read(UC_ARM_REG_SP),0x808000)

if __name__=='__main__':unittest.main()
