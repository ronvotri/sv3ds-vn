"""Compare local decoded assets; source/translation text stays in private work."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,re,unicodedata,xml.etree.ElementTree as ET

def tokens(text):
    # A capitalized word following '%' is narrated prose, not a command.
    # Keep command arguments too: losing ':Emily:207' changes revealed tastes.
    return Counter(re.findall(r'\{\d+(?:[^{}]*)\}|\{\{[^{}]+\}\}|\$[A-Za-z]+\d*|%revealtaste:[A-Za-z]+:\d+|%[a-z_][A-Za-z_]*|\[[A-Za-z][^\]]*\]|@',text))

def event_skeleton(text):
    # Preserve every command outside double-quoted dialogue, including branch IDs.
    masked=re.sub(r'"(?:[^"\\]|\\.)*"','"<TEXT>"',text)
    # quickQuestion's # separated labels are unquoted, before (break).
    # Only these labels are prose; every branch body/ID remains guarded.
    return re.sub(r'(\bquickQuestion\s+)[^/]*?(?=\(break\)|/|$)',r'\1<QUESTION_TEXT>',masked)

def compare(asset,key,source,target):
    issues=[]
    if not isinstance(source,str): return ['new_key_requires_review']
    if unicodedata.normalize('NFC',target)!=target: issues.append('non_nfc')
    if '\0' in target or '\ufffd' in target: issues.append('invalid_character')
    if tokens(source)!=tokens(target): issues.append('control_or_placeholder_difference')
    if asset.startswith('Data/Events/'):
        if event_skeleton(source)!=event_skeleton(target): issues.append('event_command_difference')
    # Legacy slash-delimited tables contain both prose and gameplay fields.
    fields={'Data/Quests':{1,2,3},'Data/Boots':{1,6},'Data/Monsters':{14},'Data/Achievements':{0,1},'Data/hats':{1,5}}
    if asset in fields:
        a=source.split('/');b=target.split('/')
        if len(a)!=len(b): issues.append('field_count_difference')
        elif any(x!=y for i,(x,y) in enumerate(zip(a,b)) if i not in fields[asset]): issues.append('non_text_field_difference')
    return issues

def main():
    p=argparse.ArgumentParser();p.add_argument('--original',type=Path,required=True);p.add_argument('--translation',type=Path,required=True);p.add_argument('--fonts',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);counts=Counter();categories=Counter();catalog=[];missing=[]
    reports=json.loads((a.translation/'export-report.json').read_text(encoding='utf-8'))
    for item in reports:
        if not item['success']: counts['decode_errors']+=1;continue
        name=item['asset'];asset=name.removesuffix('_vi');path=a.original/(asset+'.json')
        if not path.exists():counts['missing_original_assets']+=1;continue
        source=json.loads(path.read_text(encoding='utf-8'));target=json.loads((a.translation/(name+'.json')).read_text(encoding='utf-8'))
        if isinstance(source,list) and isinstance(target,list):
            counts['list_assets_deferred']+=1;continue
        if not isinstance(source,dict) or not isinstance(target,dict):counts['unsupported_root_types']+=1;continue
        for key in source.keys()-target.keys():missing.append(dict(asset=asset,key=key));counts['missing_translation_keys']+=1
        for key,value in target.items():
            if not isinstance(value,str):counts['non_string_values']+=1;continue
            original=source.get(key);issues=compare(asset,key,original,value)
            state='unchanged' if value==original else 'new_translation_key' if original is None else 'reused_candidate'
            counts[state]+=1
            if value!=original and issues:counts['changed_entries_requiring_review']+=1
            if value!=original and not issues:counts['changed_entries_without_static_flags']+=1
            for issue in issues:counts['issue_'+issue]+=1
            categories[asset.split('/')[0]]+=1
            ident=hashlib.sha256((asset+'\0'+str(key)+'\0'+(original or '')).encode('utf-8')).hexdigest()
            catalog.append(dict(id=ident,asset=asset,key=key,source=original,translation=value,state=state,issues=issues,author='Kou & Luxanna',screen_verified=False))
    chars={c for e in catalog for c in e['translation'] if c.isprintable() and not c.isspace()};fonts=[]
    for path in sorted(a.fonts.glob('*.fnt')):
        root=ET.parse(path).getroot();ids={int(e.get('id')) for e in root.findall('.//char')}
        fonts.append(dict(file=path.name,glyphs=len(ids),missing_codepoints=sorted(ord(c) for c in chars if ord(c) not in ids),pages=len(root.findall('.//page')),line_height=int(root.find('common').get('lineHeight'))))
    report=dict(counts=dict(counts),categories=dict(categories),fonts=fonts,scope='Static comparison only; candidate count is not validated on 3DS',native_port_ui_coverage='not yet mapped',list_credits_deferred=True,fully_translated=False,hardware_tested=False)
    for name,obj in [('audit.json',report),('catalog-private.json',catalog),('missing-keys.json',missing)]:
        (a.out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__': main()
