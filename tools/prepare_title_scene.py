"""Preserve the native background/logo atlas, replace only its menu sprite row."""
from pathlib import Path
import argparse,hashlib,json
from sdvt_rgba import decode,encode
from prepare_graphics import read_texture

def build(original_scene,original_buttons,merged_buttons):
 scene,size,_=decode(original_scene)
 original=read_texture(original_buttons)
 # Verified native-converter atlas placement on 0.1.212; unrelated pixels
 # must match the original converter's output, not guessed image positions.
 source_box=(0,187,296,245);dest_box=(200,491,496,549)
 if scene.crop(dest_box).tobytes()!=original.crop(source_box).tobytes():raise ValueError('Title atlas placement changed')
 merged=read_texture(merged_buttons)
 if merged.size!=original.size:raise ValueError('Menu dimensions changed')
 updated=scene.copy();updated.paste(merged.crop(source_box),dest_box[:2]);result=encode(updated,size)
 check,newsize,_=decode(result)
 assert newsize==size and check.tobytes()==updated.tobytes()
 outside=check.copy();outside.paste(scene.crop(dest_box),dest_box[:2]);assert outside.tobytes()==scene.tobytes()
 return result

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('original_scene',type=Path);a.add_argument('original_buttons',type=Path);a.add_argument('merged_buttons',type=Path);a.add_argument('out',type=Path);p=a.parse_args()
 if p.out.exists():raise ValueError('Use a fresh output')
 result=build(p.original_scene.read_bytes(),p.original_buttons,p.merged_buttons);p.out.write_bytes(result)
 print(json.dumps(dict(sha256=hashlib.sha256(result).hexdigest(),background_logo_preserved=True,menu_row_only=True)))
