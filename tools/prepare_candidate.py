"""Create an internal pre-conversion Russian-slot experiment from private exports.

Not a supported player patch. No input asset, PC installation, or save is modified.
"""
from pathlib import Path
from collections import Counter
import argparse,json,hashlib,re,copy,xml.etree.ElementTree as ET,shutil,tempfile
from PIL import Image,ImageDraw
from xnb_text import encode,texture_rgba
from audit_translation import tokens,event_skeleton
from verify_inputs import verify
from resize_bitmap_font import resize
from project_paths import root as project_root
from content_corrections import correct,checked_tokens,translate_credits

FIELDS={'Data/Quests':{1,2,3,9},'Data/Boots':{1,6},'Data/Monsters':{14},'Data/Achievements':{0,1},'Data/hats':{1,5},'Data/Bundles':{6}}
TEXT_DATA={'Data/ExtraDialogue','Data/EngagementDialogue','Data/mail','Data/SecretNotes','Data/TV/CookingChannel','Data/TV/TipChannel'}

def select(asset,key,source,target):
    if not isinstance(source,str) or not isinstance(target,str):return source,'unsupported'
    target=correct(asset,key,source,target)
    if source==target:return source,'unchanged'
    if not checked_tokens(asset,key,source,target,tokens):return source,'control_review'
    if asset.startswith('Data/Events/'):
        if event_skeleton(source)!=event_skeleton(target):return source,'event_review'
    elif asset in FIELDS:
        a=source.split('/');b=target.split('/')
        if asset=='Data/hats' and str(key)=='85' and len(b)==len(a)+1 and b[-2]=='':b.pop(-2)
        if len(a)!=len(b):return source,'field_review'
        for i in FIELDS[asset]:
            if i<len(a):a[i]=b[i]
        return '/'.join(a),'text_fields_reused'
    elif asset=='Data/NPCGiftTastes':
        if key.startswith('Universal_'):return source,'mechanics_preserved'
        a=source.split('/');b=target.split('/')
        if len(a)!=len(b):return source,'field_review'
        for i in (0,2,4,6,8):
            if i<len(a):a[i]=b[i]
        return '/'.join(a),'text_fields_reused'
    elif asset.startswith('Data/Festivals/'):
        if key in ('conditions','year','date'):return source,'mechanics_preserved'
        if key in ('set-up','mainEvent') and event_skeleton(source)!=event_skeleton(target):return source,'event_review'
    elif asset.startswith('Data/') and asset not in TEXT_DATA:return source,'unknown_data_deferred'
    return target,'text_reused'

def prepare_fonts(mod,out):
    # Use the author's default NewFont. Fill its one missing catalog character (3/4)
    # with the matching-size glyph from the author's Style1, preserving existing glyphs.
    src=mod/'assets/Content/Fonts/Font-Vi';tree=ET.parse(src/'NewFont.fnt');root=tree.getroot()
    atlas=Image.open(src/'NewFont_0.png').convert('RGBA');glyphs=root.find('chars');ids={int(x.get('id')) for x in glyphs}
    additions=[]
    if 190 not in ids:
        other=ET.parse(src/'Style1.fnt').getroot();g=next(x for x in other.findall('.//char') if int(x.get('id'))==190)
        page=int(g.get('page'));page_name=next(x.get('file') for x in other.findall('.//page') if int(x.get('id'))==page)
        image=Image.open(src/(page_name+'.png')).convert('RGBA');x,y,w,h=[int(g.get(k)) for k in ('x','y','width','height')]
        glyph=image.crop((x,y,x+w,y+h));occupied=Image.new('1',atlas.size);draw=ImageDraw.Draw(occupied)
        for c in glyphs:
            a,b,cw,ch=[int(c.get(k)) for k in ('x','y','width','height')]
            draw.rectangle((a,b,a+cw,b+ch),fill=1)
        position=None
        for gy in range(0,atlas.height-h-1,2):
            for gx in range(0,atlas.width-w-1,2):
                box=(gx,gy,gx+w+1,gy+h+1)
                if occupied.crop(box).getbbox() is None and atlas.getchannel('A').crop(box).getbbox() is None:position=(gx,gy);break
            if position:break
        if not position:raise ValueError('No transparent space for fallback glyph')
        atlas.paste(glyph,position);new=copy.deepcopy(g);new.set('page','0');new.set('x',str(position[0]));new.set('y',str(position[1]));glyphs.append(new);glyphs.set('count',str(len(glyphs)));additions.append(190)
    root.find('pages/page').set('file','Russian_0')
    fonts=out/'Fonts';fonts.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);tree.write(temp/'Russian.fnt',encoding='utf-8',xml_declaration=True);atlas.save(temp/'Russian_0.png')
        resize(temp/'Russian.fnt',temp/'Russian_0.png',fonts)
    for name in ('SmallFont','SpriteFont1'):shutil.copy2(mod/('assets/Content/Fonts/'+name+'_vi1.xnb'),fonts/(name+'.ru-RU.xnb'))
    # Menu sprites are sparse overlays, not complete replacement textures.
    # prepare_graphics.py merges them with the original PC scene separately.
    return dict(bitmap='NewFont resized to native 15px, with Style1 fraction fallback',glyphs=len(glyphs),added_codepoints=additions,pages=1,atlas=[256,256],runtime_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--original',type=Path,required=True);p.add_argument('--translation',type=Path,required=True);p.add_argument('--mod',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    verify(a.original,a.mod,project_root()/'metadata/input-lock.json')
    out=a.output.resolve()
    if out.exists():raise ValueError('Use a fresh candidate output')
    out.mkdir(parents=True);counts=Counter();files=[];deferred=[]
    reports=json.loads((a.original/'export-report.json').read_text(encoding='utf-8'))
    for item in reports:
        if not item['success']:raise ValueError('Original decode failed')
        asset=item['asset'];tp=a.translation/(asset+'_vi.json')
        if not tp.exists():continue
        original=json.loads((a.original/(asset+'.json')).read_text(encoding='utf-8'));translated=json.loads(tp.read_text(encoding='utf-8'))
        if isinstance(original,list) and isinstance(translated,list):
            credits=translate_credits(original);counts['credits_labels_localized']+=sum(x!=y for x,y in zip(original,credits))
            path=out/(asset+'.ru-RU.xnb');path.parent.mkdir(parents=True,exist_ok=True);raw=encode(credits);path.write_bytes(raw)
            files.append(dict(file=path.relative_to(out).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),changed_keys=sum(x!=y for x,y in zip(original,credits))))
            continue
        if not isinstance(original,dict) or not isinstance(translated,dict):counts['non_dictionary_deferred']+=1;continue
        merged=original.copy()
        for key,value in original.items():
            result,status=select(asset,key,value,translated.get(key));counts[status]+=1;merged[key]=result
            if status.endswith(('review','deferred')):deferred.append(dict(asset=asset,key=key,reason=status))
        if asset=='Strings/Buildings':
            for key,source in [('Shed_GeneralName','Shed_Name'),('Coop_GeneralName','Coop_Name'),('Barn_GeneralName','Barn_Name')]:
                if key in merged and source in translated:merged[key]=translated[source];counts['missing_key_reused_same_glossary']+=1
        # Even a fully deferred asset must replace the RU locale with the
        # English original, otherwise unsupported Cyrillic leaks into fallback.
        if merged==original:counts['english_fallback_assets']+=1
        path=out/(asset+'.ru-RU.xnb');path.parent.mkdir(parents=True,exist_ok=True);raw=encode(merged,'System.Int32' in item['type']);path.write_bytes(raw)
        files.append(dict(file=path.relative_to(out).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),changed_keys=sum(merged[k]!=v for k,v in original.items())))
    font=prepare_fonts(a.mod,out)
    report=dict(experimental=True,release_ready=False,locale_slot='ru-RU',native_ui_still_untranslated=True,counts=dict(counts),files=files,font=font,source_assets_modified=False,gameplay_fields_rebased_from_original=True,deferred=deferred)
    (out/'EXPERIMENT-REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(files=len(files),counts=dict(counts),font=font),ensure_ascii=False))
if __name__=='__main__':main()
