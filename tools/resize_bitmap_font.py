"""Private font derivative at the port's native 15-pixel line height."""
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image
from xnb_text import texture_rgba

def resize(source_fnt,source_png,out,line_height=15,required=None,trim=False):
 tree=ET.parse(source_fnt);root=tree.getroot();common=root.find('common')
 factor=line_height/int(common.get('lineHeight'))
 # The native SDVB record stores atlas x/y in eight bits. An atlas above
 # 256 wraps coordinates even if the XNB converter accepts the texture.
 atlas=Image.open(source_png).convert('RGBA');dest=Image.new('RGBA',(256,256))
 x=y=rowheight=1;prepared=[]
 for g in root.findall('.//char'):
  if required is not None and int(g.get('id')) not in required:
   root.find('chars').remove(g);continue
  a,b,w,h=[int(g.get(k)) for k in ('x','y','width','height')]
  nw,nh=[max(1,round(n*factor)) for n in (w,h)]
  image=atlas.crop((a,b,a+w,b+h)).resize((nw,nh),Image.Resampling.LANCZOS) if w and h else Image.new('RGBA',(1,1))
  bx=by=0
  if trim:
   # Remove the very faint resampling halo from the packing bounds. The
   # actual alpha inside the retained ink rectangle remains antialiased.
   box=image.getchannel('A').point(lambda a:255 if a>=64 else 0).getbbox()
   if box:bx,by=box[:2];image=image.crop(box)
   else:image=Image.new('RGBA',(1,1))
  nw,nh=image.size
  for k in ('xoffset','yoffset','xadvance'):g.set(k,str(round(int(g.get(k))*factor)))
  g.set('xoffset',str(int(g.get('xoffset'))+bx));g.set('yoffset',str(int(g.get('yoffset'))+by))
  prepared.append((g,image))
 # MaxRects: crop transparent borders first, then fit the selected character
 # repertoire into the native renderer's eight-bit coordinate range.
 free=[(0,0,256,256)]
 for g,image in sorted(prepared,key=lambda v:max(v[1].size),reverse=True):
  nw,nh=image.size;rw,rh=nw+1,nh+1
  choices=[(min(w-rw,h-rh),max(w-rw,h-rh),x,y) for x,y,w,h in free if w>=rw and h>=rh]
  if not choices:raise ValueError('Selected font repertoire does not fit native atlas')
  _,_,x,y=min(choices);dest.paste(image,(x,y));new=[]
  for fx,fy,fw,fh in free:
   if x>=fx+fw or x+rw<=fx or y>=fy+fh or y+rh<=fy:new.append((fx,fy,fw,fh));continue
   if x>fx:new.append((fx,fy,x-fx,fh))
   if x+rw<fx+fw:new.append((x+rw,fy,fx+fw-x-rw,fh))
   if y>fy:new.append((fx,fy,fw,y-fy))
   if y+rh<fy+fh:new.append((fx,y+rh,fw,fy+fh-y-rh))
  unique=list(dict.fromkeys(new))
  free=[r for r in unique if not any(r!=s and r[0]>=s[0] and r[1]>=s[1] and r[0]+r[2]<=s[0]+s[2] and r[1]+r[3]<=s[1]+s[3] for s in unique)]
  for k,n in [('x',x),('y',y),('width',nw),('height',nh),('page',0)]:g.set(k,str(n))
 root.find('chars').set('count',str(len(prepared)))
 for g in root.findall('.//kerning'):g.set('amount',str(round(int(g.get('amount'))*factor)))
 common.set('lineHeight',str(line_height));common.set('base',str(round(int(common.get('base'))*factor)))
 common.set('scaleW','256');common.set('scaleH','256');common.set('pages','1')
 root.find('info').set('size',str(line_height));root.find('pages/page').set('file','Russian_0')
 out.mkdir(parents=True,exist_ok=True);tree.write(out/'Russian.fnt',encoding='utf-8',xml_declaration=True)
 dest.save(out/'Russian_0.png');(out/'Russian_0.xnb').write_bytes(texture_rgba(256,256,dest.tobytes()))

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('fnt',type=Path);p.add_argument('png',type=Path);p.add_argument('out',type=Path)
 p.add_argument('--line-height',type=int,default=15);p.add_argument('--trim',action='store_true');p.add_argument('--required-codepoints',type=Path)
 a=p.parse_args()
 import json
 required=set(json.loads(a.required_codepoints.read_text())) if a.required_codepoints else None
 resize(a.fnt,a.png,a.out,a.line_height,required,a.trim)
