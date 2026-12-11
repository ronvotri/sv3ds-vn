"""Private experimental native UI catalog, pinned to an audited official binary.

Reuse the user's PC translation only for exact, unambiguous matches. English
fallbacks remain explicitly marked and are never counted as Vietnamese coverage.
"""
from pathlib import Path
from collections import defaultdict, Counter
import json,re,unicodedata
from ctr_binary import Binary,sha,format_tokens,numeric_tokens
from native_supplement import EXTRA
from native_completion import COMPLETE
from project_paths import root as project_root

PIN='46cd74920b7ad58c546999ebe9e47e78f22af076a774708c178015bc6846c225'
CORE={
 'Farmer':'Nông dân',
 'Converting the game files':'Đang chuyển đổi dữ liệu game',
 "Making the game's data from your copy of Stardew Valley.\n\nThis takes a few minutes: keep the console on and plugged in. The sounds come later, while you play.\n\nNow: %s":'Đang tạo dữ liệu từ bản Stardew Valley của bạn.\n\nQuá trình mất vài phút. Giữ máy bật và cắm sạc. Âm thanh sẽ được xử lý sau khi vào game.\n\nHiện tại: %s',
 'Converting the sounds: %d%%':'Đang chuyển đổi âm thanh: %d%%',
 'Found your game files in\n%s\n\n%s\n\nLanguage: < English >\nSounds and music: %s (Y)':'Đã tìm thấy dữ liệu tại\n%s\n\n%s\n\nNgôn ngữ: < Tiếng Việt >\nÂm thanh và nhạc: %s (Y)',
 'The game files are missing':'Chưa tìm thấy dữ liệu game',
 'This version needs to convert the game files again':'Bản này cần chuyển đổi lại dữ liệu game',
 'The game data was made by an older version: it needs converting again.':'Dữ liệu được tạo bằng bản cũ, cần chuyển đổi lại.',
 'Wait until the sounds finish converting.':'Hãy chờ chuyển đổi âm thanh hoàn tất.',
 "Converting the sounds in the background: they'll come on by themselves.":'Âm thanh đang được xử lý và sẽ tự bật khi hoàn tất.',
 'A: convert   START: exit':'A: chuyển đổi   START: thoát',
 'A: play anyway   START: exit':'A: vẫn chơi   START: thoát',
 'A: play':'A: chơi', 'A: OK':'A: đồng ý', 'B: back':'B: quay lại',
 'START: continue   B: quit':'START: tiếp tục   B: thoát',
 'D-Pad / touch: choose    A: start':'Phím hướng / chạm: chọn   A: bắt đầu',
 'Choose a slot':'Chọn ô lưu', 'Load a farm':'Tải nông trại',
 'Loading...':'Đang tải...', 'Loading the valley...':'Đang tải thung lũng...',
 'Loading your farm...':'Đang tải nông trại...', 'Loading items...':'Đang tải vật phẩm...',
 'Loading sounds...':'Đang tải âm thanh...', 'Sounds ready!':'Âm thanh đã sẵn sàng!',
 "Don't turn off the console.":'Đừng tắt máy.',
 'Options':'Cài đặt', 'Controls':'Điều khiển', 'Buttons':'Nút bấm',
 'Menus':'Menu', 'Movement':'Di chuyển', 'Touch':'Cảm ứng',
 'Music volume':'Âm lượng nhạc', 'Sound volume':'Âm lượng hiệu ứng',
 'Footstep volume':'Âm lượng bước chân', 'Clock':'Đồng hồ',
 'Camera zoom':'Thu phóng', 'Swap screens':'Đổi màn hình',
 'Frame rate':'Tốc độ khung hình', 'Clock speed':'Xung nhịp',
 'No sound':'Tắt âm thanh', 'yes':'có', 'no (faster)':'không (nhanh hơn)',
 'Yes':'Có', 'No':'Không', 'Back':'Quay lại', 'Cancel':'Hủy',
 'Quit game':'Thoát game', 'Are you sure?':'Bạn chắc chứ?',
 'Saving':'Đang lưu', 'Your progress has been saved.':'Đã lưu tiến trình.',
 'Progress is saved when you sleep.':'Tiến trình được lưu khi bạn đi ngủ.',
 'The day ends and the game is saved.':'Kết thúc ngày và lưu game.',
 'Farm name':'Tên nông trại', "Farmer's name":'Tên nhân vật',
 'Name':'Tên', 'Animal Preference':'Thú cưng yêu thích',
 'Skin':'Da', 'Hair':'Tóc', 'Shirt':'Áo', 'Pants':'Quần',
 'Eye Color:':'Màu mắt:', 'Hair Color:':'Màu tóc:', 'Pants Color:':'Màu quần:',
 'Unofficial 3DS port':'Bản port 3DS không chính thức',
 'Stardew Valley by ConcernedApe':'Stardew Valley của ConcernedApe',
 'XX Years later':'Nhiều năm sau',
 'Cheats':'Gian lận', 'Infinite energy':'Thể lực vô hạn',
 'Infinite health':'Máu vô hạn', 'Freeze time':'Dừng thời gian',
 'Max luck':'May mắn tối đa', 'Max friendship':'Thân thiết tối đa',
 'Max level':'Cấp tối đa', 'Fast walk':'Đi nhanh',
 'Easy fishing':'Câu cá dễ', 'Instant catch':'Bắt cá ngay',
 'Sunny tomorrow.':'Ngày mai trời nắng.', 'Rain tomorrow.':'Ngày mai có mưa.',
 'Snow tomorrow.':'Ngày mai có tuyết.', 'Windy tomorrow.':'Ngày mai có gió.',
 'Storms tomorrow.':'Ngày mai có bão.',
}
RU_CORE={
 'Ясно':'Trời quang', 'Дождь':'Mưa', 'Снег':'Tuyết', 'Ветрено':'Có gió',
 'Улучшить дом':'Nâng cấp nhà', 'Купить животных':'Mua vật nuôi',
 'Любимая вещь':'Thứ yêu thích', '{0} дн.':'{0} ngày',
 'Нужно: %d %s.':'Cần: %d %s.',
 'Приходите после 17:00.':'Hãy quay lại sau 17:00.',
 'Открывается в 17:00.':'Mở cửa lúc 17:00.',
 'Торговец: Ночной рынок начинается в 17:00... загляни, угощу бесплатным кофе!':'Thương nhân: Chợ đêm mở lúc 17:00... ghé qua để nhận cà phê miễn phí nhé!',
 'Это улучшение дома стоит 65 000з и 100 твёрдой древесины. Приходи, когда всё будет!':'Nâng cấp nhà cần 65 000g và 100 gỗ cứng. Đủ rồi hãy quay lại nhé!',
 'Билет стоит 1 000з.':'Giá vé: 1 000g.',
 'Статуя собаки. В ней прорезь для монет и табличка: «Измени свой путь... за 10 000з.»':'Tượng một chú chó, có khe bỏ tiền và tấm biển: "Đổi hướng đi... với 10 000g."',
 'Ты выиграл приз: 1 000з!':'Bạn nhận được giải thưởng: 1 000g!',
 'Улучшить дом за 10 000з и 450 древесины?':'Nâng cấp nhà với 10 000g và 450 gỗ?',
 '+10 000з':'+10 000g', '+10 000 золота':'+10 000 vàng',
 'Моррис: "Членство стоит 5 000з. Возвращайся, когда будешь настроен серьёзно."':'Morris: "Phí thành viên là 5 000g. Khi nào quyết định rồi hãy quay lại."',
 'Подать на развод (50 000з)?':'Nộp đơn ly hôn (50 000g)?',
 'Подать на развод (50 000з)':'Nộp đơn ly hôn (50 000g)',
 'Улучшение дома стоит 10 000з и 450 древесины. Приходи, когда всё будет!':'Nâng cấp nhà cần 10 000g và 450 gỗ. Đủ rồi hãy quay lại nhé!',
 'Заново выбрать профессии навыка (10 000з)?':'Chọn lại nghề cho kỹ năng (10 000g)?',
 'Это улучшение дома стоит 100 000з. Приходи, когда соберёшь!':'Nâng cấp nhà cần 100 000g. Đủ tiền rồi hãy quay lại nhé!',
 'Нужен билет (касса, 1 000з).':'Cần mua vé tại quầy, giá 1 000g.',
 'Купить 100 монет (1 000з)':'Mua 100 xu (1 000g)',
 'Улучшить дом за 100 000з?':'Nâng cấp nhà với 100 000g?',
 'Чтобы подать на развод, нужно 50 000з.':'Cần 50 000g để nộp đơn ly hôn.',
 'Старый моряк: "Кулон русалки твой за 5 000з. Приходи, когда будут деньги."':'Thủy thủ già: "Dây chuyền tiên cá giá 5 000g. Đủ tiền rồi hãy quay lại."',
 'От вашего «Яичного рейтинга» зависит шанс нахождения яиц Калико.^^«Яичный рейтинг» повышается каждые пять уровней пещер, а также при каждой активации статуи Калико.^':'"Hạng Trứng" quyết định khả năng tìm thấy Trứng Calico.^^Hạng tăng sau mỗi năm tầng hang và mỗi lần kích hoạt tượng Calico.^',
 'Нужно 10 000з.':'Cần 10 000g.',
 'Рядом рыбное безумие. Виной тому — {0}!':'Đàn cá {0} đang tụ tập gần đây!',
 'Билет на Имбирный остров стоит 1 000з.':'Vé đi Đảo Gừng giá 1 000g.',
 'Вилли: "Лодка снова на плаву! Билет на Имбирный остров стоит 1 000з."':'Willy: "Thuyền lại ra khơi được rồi! Vé đi Đảo Gừng giá 1 000g."',
 'Вступить (5 000з)':'Đăng ký thành viên (5 000g)',
}
BOOT_KEYS={'Converting the game files','The game files are missing',
 'This version needs to convert the game files again',
 'A: convert   START: exit','A: play anyway   START: exit',
 'The game data was made by an older version: it needs converting again.'}
# During first-time setup, the port has not loaded the converted font yet.
# Keep only bootstrap labels in Vietnamese without accents until that path
# can select a font before conversion. Normal game UI keeps its accents.
for _key in tuple(CORE):
 if _key in BOOT_KEYS or _key.startswith(("Making the game's data",'Found your game files in')):
  CORE[_key]=''.join(c for c in unicodedata.normalize('NFD',CORE[_key].replace('đ','d').replace('Đ','D')) if not unicodedata.combining(c))

def compatible(a,b):
 return (format_tokens(a)==format_tokens(b)
  and Counter(numeric_tokens(a))==Counter(numeric_tokens(b))
  and Counter(re.findall(r'\{\d+[^{}]*\}',a))==Counter(re.findall(r'\{\d+[^{}]*\}',b)))

def main():
 root=project_root();work=root/'work'
 binary=Binary((root/'reference/sdv3ds.3dsx').read_bytes())
 if sha(binary.b)!=PIN:raise ValueError('Unaudited upstream version')
 pairs=json.loads((work/'native-en-ru-pairs.json').read_text(encoding='utf-8'))
 exact={r['id']:r['translation'] for r in json.loads((work/'native-ui-exact-matches.json').read_text(encoding='utf-8'))}
 lookup=defaultdict(set)
 for r in json.loads((work/'audit/catalog-private.json').read_text(encoding='utf-8')):
  if not r['issues'] and r['state']=='reused_candidate':lookup[r['source']].add(r['translation'])
 rows=[];pending=[]
 for r in pairs:
  if not re.search('[\u0400-\u04ff]',r['ru']) or r['ru'] in ('д5','Э5','А='):continue
  original=r['ru'];choices=r['english_candidates'];s=None;status=None
  if original in RU_CORE:s=RU_CORE[original];status='translated'
  elif len(choices)==1:
   en=choices[0]
   if en in CORE:s=CORE[en];status='translated'
   elif len(lookup[en])==1:s=next(iter(lookup[en]));status='translated'
   elif en in EXTRA:s=EXTRA[en];status='translated'
   elif en in COMPLETE:s=COMPLETE[en];status='translated'
  if s is None and r['id'] in exact:s=exact[r['id']];status='translated'
  if s is None and len(choices)==1:s=choices[0];status='fallback'
  if s is not None:s=unicodedata.normalize('NFC',s)
  if s is None or not compatible(original,s):pending.append(r);continue
  rows.append(dict(id=r['id'],source=original,translation=s,status=status))
 out=dict(source_sha256=PIN,experimental=True,release_ready=False,strings=rows,
          counts=dict(Counter(r['status'] for r in rows)),pending=len(pending))
 (work/'native-ui-candidate.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
 (work/'native-ui-pending.json').write_text(json.dumps(pending,ensure_ascii=False,indent=2),encoding='utf-8')
 data,report=binary.apply(out)
 report['rewritten_strings']=report.pop('translated_strings');report['coverage']=out['counts'];report['pending']=len(pending)
 (work/'sdv3ds-vn-experimental.3dsx').write_bytes(data)
 (work/'native-ui-patch-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(report))

if __name__=='__main__':main()
