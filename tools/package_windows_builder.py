"""Explicit allowlist: never include Content, reference binaries or mod assets."""
from pathlib import Path
import hashlib,json,zipfile,sys,os,importlib.metadata
from windows_builder import VERSION

ROOT=Path(__file__).resolve().parents[1]
def main():
 stage=ROOT/'work/windows-builder'
 files={'TAO_GAME_VIET_HOA.exe':stage/'TAO_GAME_VIET_HOA.exe',
        'HUONG_DAN.txt':ROOT/'HUONG_DAN_1_NUT.txt',
        'LOG_CAP_NHAT_1.0.txt':ROOT/'LOG_CAP_NHAT_1.0.txt',
        'NOTICE.txt':ROOT/'NOTICE.txt',
        'Support/bridge/ContentBridge.exe':stage/'Support/bridge/ContentBridge.exe'}
 for p in sorted((stage/'Support/metadata').glob('*.json')):
  files['Support/metadata/'+p.name]=p
 for p in ROOT.glob('LOG_CAP_NHAT_*.txt'):files[p.name]=p
 dotnet=Path(os.environ.get('DOTNET_ROOT',str(Path(os.environ.get('ProgramFiles','C:/Program Files'))/'dotnet')))
 licenses=[Path(sys.base_prefix)/'LICENSE.txt',dotnet/'LICENSE.txt',dotnet/'ThirdPartyNotices.txt']
 for package in ['Pillow','pyinstaller']:
  dist=importlib.metadata.distribution(package)
  licenses.extend(Path(dist.locate_file(p)) for p in (dist.files or []) if 'licenses' in str(p).split('/'))
 for folder in [Path(sys.base_prefix)/'tcl/tcl8.6',Path(sys.base_prefix)/'tcl/tk8.6']:
  licenses.extend(folder.glob('license*'))
 for index,p in enumerate(p for p in licenses if p.is_file()):
  files[f'Support/Notices/{index:02d}-{p.parent.name}-{p.stem}.txt']=p
 manifest={name:hashlib.sha256(p.read_bytes()).hexdigest() for name,p in files.items()}
 dest=ROOT/f'DELIVERY/Stardew-3DS-VN-{VERSION}-WINDOWS-1-NUT.zip';dest.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,p in files.items():z.write(p,name)
  z.writestr('Support/CONTENTS-SHA256.json',json.dumps(manifest,indent=2,ensure_ascii=False))
 with zipfile.ZipFile(dest) as z:
  assert z.testzip() is None
  assert not any(Path(n).suffix.lower() in ['.xnb','.3dsx','.cia','.fnt','.dds','.png','.dll','.md'] for n in z.namelist())
 print(json.dumps({'zip':str(dest),'bytes':dest.stat().st_size,'files':len(files)+1}))
if __name__=='__main__':main()
