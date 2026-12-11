"""Small personal 1.0 -> 1.0.1 overlay; no saves or readiness bypass."""
from pathlib import Path
import argparse
from package_personal_release import make_zip

def main():
 p=argparse.ArgumentParser();p.add_argument('build',type=Path);a=p.parse_args()
 root=Path(__file__).resolve().parents[1]
 names=['3ds/sdv3ds.3dsx','3ds/sdv3ds/Content/Minigames/TitleButtons.ru-RU.xnb','3ds/sdv3ds/data/lang.txt','3ds/sdv3ds/data/version.txt']
 files={name:a.build/name for name in names};files['LOG_CAP_NHAT_1.0.1.txt']=root/'LOG_CAP_NHAT_1.0.1.txt'
 guide=('HOTFIX 1.0 -> 1.0.1: CRASH MÁY THẬT Ở 99% + GHI CÔNG DƯỚI LOGO\n\n'
 '1. Giải nén, chép đè thư mục 3ds vào gốc thẻ SD.\n'
 '2. Mở Homebrew Launcher -> sdv3ds; cho game chuyển đổi lại một lần.\n'
 'Giữ nguyên Content và save*.bin. Không xóa thư mục data.\n'
 'Chỉ dùng cho bộ Việt hóa 1.0 của Votri Valley / port 0.1.212.\n'
 'Đã sửa lệnh trong dump và kiểm bằng mô hình ARM11; cần máy thật xác nhận.\n')
 print(make_zip(root/'DELIVERY/Stardew-3DS-VN-1.0-len-1.0.1-HOTFIX.zip',files,guide))
if __name__=='__main__':main()
