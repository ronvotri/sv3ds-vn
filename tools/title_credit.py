"""Render requested title credit locally using the user's supplied bitmap font."""
import xml.etree.ElementTree as ET
from PIL import Image,ImageFilter

CREDIT='Việt hóa bởi Votri Valley'
def add_credit(atlas,font_dir):
 root=ET.parse(font_dir/'NewFont.fnt').getroot()
 source=Image.open(font_dir/'NewFont_0.png').convert('RGBA')
 glyphs={int(g.get('id')):g for g in root.findall('.//char')}
 text=Image.new('L',(1800,int(root.find('common').get('lineHeight'))+30))
 x=0
 for c in CREDIT:
  g=glyphs[ord(c)];gx,gy,w,h=[int(g.get(k)) for k in ['x','y','width','height']]
  ink=source.crop((gx,gy,gx+w,gy+h)).getchannel('A')
  text.paste(ink,(x+int(g.get('xoffset')),int(g.get('yoffset'))));x+=int(g.get('xadvance'))
 bbox=text.getbbox()
 if bbox is None:raise ValueError('Empty title credit')
 text=text.crop(bbox);width=round(text.width*17/text.height)
 text=text.resize((width,17),Image.Resampling.LANCZOS)
 out=atlas.copy();out.paste((0,0,0,0),(0,0,400,187))
 logo=atlas.crop((0,0,400,187)).resize((350,164),Image.Resampling.NEAREST)
 out.alpha_composite(logo,(25,0))
 mask=Image.new('L',(width+4,21));mask.paste(text,(2,2))
 caption=Image.new('RGBA',mask.size,(0,0,0,0))
 caption.paste((36,20,9,255),(0,0),mask.filter(ImageFilter.MaxFilter(3)))
 caption.paste((255,242,195,255),(0,0),mask)
 out.alpha_composite(caption,((400-caption.width)//2,165))
 return out
