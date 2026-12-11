"""Make local personal full/overlay packages. Never upload these to GitHub."""
from pathlib import Path
import argparse,hashlib,json,zipfile

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def make_zip(destination,files,guide):
 if destination.exists():raise ValueError('Refuse to overwrite an existing release')
 manifest={name:dict(size=p.stat().st_size,sha256=sha(p)) for name,p in files.items()}
 assert not any(Path(n).name.startswith('save') and Path(n).suffix=='.bin' for n in files)
 with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for name,p in files.items():z.write(p,name)
  z.writestr('HUONG_DAN.txt',guide.encode('utf-8-sig'))
  z.writestr('DANH_SACH_FILE.json',json.dumps(manifest,ensure_ascii=False,indent=2))
 with zipfile.ZipFile(destination) as z:
  assert z.testzip() is None
  for name,info in manifest.items():
   assert z.getinfo(name).file_size==info['size']
   with z.open(name) as f:
    h=hashlib.sha256()
    for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    assert h.hexdigest()==info['sha256'],name
 return dict(file=destination.name,size=destination.stat().st_size,sha256=sha(destination),entries=len(manifest))

def main():
 p=argparse.ArgumentParser();p.add_argument('--full-tree',type=Path,required=True);p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 root=Path(__file__).resolve().parents[1];a.output.mkdir(parents=True,exist_ok=True)
 report=json.loads((a.full_tree/'THONG_TIN_BAN_TAO.json').read_text(encoding='utf-8'))
 version=report['tool_version']
 assert version in ('1.0','1.0.1') and report['native_ui']=={'translated':1373}
 assert sha(a.full_tree/'3ds/sdv3ds.3dsx')==report['chat_size']['target_sha256']
 assert (a.full_tree/'3ds/sdv3ds/data/version.txt').read_text().strip()=='0'
 common={'LOG_CAP_NHAT_1.0.txt':root/'LOG_CAP_NHAT_1.0.txt','GHI_CONG.txt':root/'NOTICE.txt'}
 for log in root.glob('LOG_CAP_NHAT_*.txt'):common[log.name]=log
 full={p.relative_to(a.full_tree).as_posix():p for p in (a.full_tree/'3ds').rglob('*') if p.is_file()}
 full.update(common)
 patch={'3ds/sdv3ds.3dsx':a.full_tree/'3ds/sdv3ds.3dsx'}
 for file in a.overlay.rglob('*'):
  if file.is_file() and file.suffix.lower() in ('.xnb','.fnt'):
   name='3ds/sdv3ds/Content/'+file.relative_to(a.overlay).as_posix()
   assert name in full and sha(file)==sha(full[name]),name
   patch[name]=file
 for name in ['lang.txt','version.txt']:patch['3ds/sdv3ds/data/'+name]=a.full_tree/'3ds/sdv3ds/data'/name
 patch.update(common)
 full_guide=(f'STARDEW 3DS VIỆT HÓA {version} — BỘ ĐẦY ĐỦ CÁ NHÂN\n\n'
 '1. Giải nén; chép thư mục 3ds vào gốc thẻ SD. Nếu đã cài, sao lưu save trước.\n'
 '2. Mở Homebrew Launcher -> sdv3ds. Chọn Tiếng Việt (ô Russian), bật âm thanh.\n'
 '3. Bấm A, cắm sạc và chờ chuyển đổi dữ liệu. Sau đó chơi bình thường.\n\n'
 'Đã ghép Việt hóa; lần mở đầu vẫn cần port chuyển đổi Content trên máy.\n'
 'Chừa ít nhất 2 GB trống. Dùng 3DSX, không cài bằng FBI.\n'
 'Không xóa save*.bin. Không cập nhật port tùy ý trong game.\n'
 'Gói chứa dữ liệu game và bản dịch riêng; chỉ dùng cá nhân, không đăng lại.\n')
 patch_guide=(f'STARDEW 3DS VIỆT HÓA {version} — PATCH BẢN ĐÃ CÀI\n\n'
 '1. Sao lưu save*.bin trong 3ds/sdv3ds.\n'
 '2. Chép đè thư mục 3ds của patch vào gốc thẻ SD.\n'
 '3. Mở Homebrew Launcher -> sdv3ds; bấm A và chờ chuyển đổi lại.\n\n'
 'Cần bản SV3DS 0.1.212 có nguyên thư mục 3ds/sdv3ds/Content từ PC 1.6.15.24356.\n'
 'Nếu đã xóa Content hoặc không rõ bản đang có, dùng gói FULL.\n'
 'Patch không chứa save; không xóa dữ liệu đang chơi. Không dùng cho port khác.\n'
 'Đây là overlay chép đè, không phải CIA hoặc bộ patch ROM. Chỉ dùng cá nhân.\n')
 out=[make_zip(a.output/f'Stardew-3DS-VN-{version}-PATCH-DA-CAI.zip',patch,patch_guide),make_zip(a.output/f'Stardew-3DS-VN-{version}-FULL-DA-PATCH.zip',full,full_guide)]
 (a.output/f'KIEM_TRA_GOI_CA_NHAN_{version}.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
