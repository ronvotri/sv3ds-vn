"""Private CP-style overlays for opening scenes/menu. No map/gameplay edits."""
from pathlib import Path
import io,json,struct,hashlib,argparse
from PIL import Image
from xnb_text import Reader,texture_rgba
from project_paths import root as project_root
from title_credit import add_credit

def read_texture(path):
 b=path.read_bytes()
 if b[:3]!=b'XNB' or b[5]&0xc0:raise ValueError('Use a decompressed XNB')
 if struct.unpack_from('<I',b,6)[0]!=len(b):raise ValueError('XNB size mismatch')
 r=Reader(b);r.offset=10;readers=[]
 for _ in range(r.varint()):readers.append(r.string());r.integer()
 if r.varint()!=0:raise ValueError('Shared texture resources unsupported')
 index=r.varint()
 if not 1<=index<=len(readers) or 'Texture2DReader' not in readers[index-1]:raise ValueError('Not a texture')
 fmt,w,h,mips,n=[r.integer() for _ in range(5)];data=r.take(n)
 if mips!=1:raise ValueError('Multiple mip levels need explicit review')
 if r.offset!=len(b):raise ValueError('Trailing texture data')
 if fmt==0:
  if len(data)!=w*h*4:raise ValueError('Invalid Color texture size')
  return Image.frombytes('RGBA',(w,h),data)
 fourcc={4:b'DXT1',5:b'DXT3',6:b'DXT5'}.get(fmt)
 if not fourcc:raise ValueError('Unsupported texture format '+str(fmt))
 # DDS uses the same BC-compressed blocks as the XNA DXT surface formats.
 header=struct.pack('<7I',124,0x81007,h,w,len(data),0,1)+bytes(44)
 header+=struct.pack('<2I4s5I',32,4,fourcc,0,0,0,0,0)
 header+=struct.pack('<5I',0x1000,0,0,0,0)
 image=Image.open(io.BytesIO(b'DDS '+header+data));image.load()
 return image.convert('RGBA')

def straight(image):
 result=bytearray(image.tobytes())
 for i in range(0,len(result),4):
  alpha=result[i+3]
  if alpha:
   for c in range(3):result[i+c]=min(255,round(result[i+c]*255/alpha))
 return Image.frombytes('RGBA',image.size,bytes(result))

def premultiply(image):
 result=bytearray(image.tobytes())
 for i in range(0,len(result),4):
  for c in range(3):result[i+c]=round(result[i+c]*result[i+3]/255)
 return bytes(result)

def main():
 a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--font-dir',type=Path);args=a.parse_args()
 root=project_root();work=root/'work'
 lock=json.loads((root/'metadata/graphics-input-lock.json').read_text())
 inputs=[]
 for row in lock:
  f=work/row['file']
  if hashlib.sha256(f.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Graphics input changed: '+row['file'])
 if args.output.exists():raise ValueError('Use a fresh graphics output')
 for name in ['Intro','jojacorps','TitleButtons']:
  base=read_texture(work/(name+'-original-raw.xnb'))
  vi=read_texture(work/'raw-mod-assets/Minigames'/(name+'_vi.xnb'))
  if base.size!=vi.size:raise ValueError('Overlay dimensions differ: '+name)
  # Content Patcher EditImage default/explicit mode is alpha overlay. The
  # complete original scene is retained below the provided translated areas.
  merged=Image.alpha_composite(straight(base),straight(vi))
  if name=='TitleButtons' and args.font_dir:merged=add_credit(merged,args.font_dir)
  out=args.output/'Minigames'/(name+'.ru-RU.xnb')
  out.parent.mkdir(parents=True,exist_ok=True);data=texture_rgba(*merged.size,premultiply(merged));out.write_bytes(data)
  inputs.append(dict(asset=name,dimensions=list(base.size),sha256=hashlib.sha256(data).hexdigest()))
 (args.output/'GRAPHICS-REPORT.json').write_text(json.dumps(dict(experimental=True,runtime_verified=False,files=inputs),indent=2))
 print(json.dumps(inputs))

if __name__=='__main__':main()
