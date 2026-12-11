"""Reviewed text/control repairs applied to the user's own translation locally."""
import re

QUOTE_REPAIRS={
 ('Data/Events/Beach','739330/t 600 1710/*n spring_2_1'):{0:'Chào cháu trai.$u^Chào cháu gái.$u#$b#Nghe nói có người mới đến thị trấn... Cuối cùng cũng gặp được cháu.$u'},
 ('Data/Events/Forest','choseInternet'):{8:'Anh ta vẫn ổn... nhưng làm vậy hơi bạo lực đấy, @.^Cô ta vẫn ổn... nhưng làm vậy hơi bạo lực đấy, @.'},
 ('Data/Events/Forest','3910979/f Vincent 2000/f Jas 2000/t 600 1700/z summer/z fall/z winter/w sunny'):{12:'Anh @ ơi? Xin anh thả lũ bọ về bãi cỏ để chúng được sống bình yên.^Chị @ ơi? Xin chị thả lũ bọ về bãi cỏ để chúng được sống bình yên.'},
 ('Data/Events/JoshHouse','5837189/n georgeGifts'):{5:'Cảm ơn cháu trai.$h^Cảm ơn cháu gái.$h#$b#Cháu khiến ông già này vui cả ngày.$h'},
 ('Data/Events/Saloon','3917590/n saloonSportsRoom/O Alex'):{15:'Cảm ơn @ lần nữa về số tiền. Anh làm dự án này rất vui, mà mọi người đều có vẻ hài lòng!'},
 ('Data/Events/Town','choseToBeKnown'):{4:'Đừng cảm ơn tôi! Đây là ý của @... Cậu ấy còn trả toàn bộ chi phí nữa!^Đừng cảm ơn tôi! Đây là ý của @... Cô ấy còn trả toàn bộ chi phí nữa!'},
}

OVERRIDES={
 ('Data/ExtraDialogue','Island_willy_rescue'):'Cháu ổn chứ? Chú thấy cháu bị sóng đánh dạt vào bờ, chàng trai ạ.$s^Cháu ổn chứ? Chú thấy cháu bị sóng đánh dạt vào bờ, cô gái ạ.$s#$b#Chú lo quá... Cứ tưởng cháu bỏ mạng rồi! Lần sau cẩn thận hơn nhé...$s#$b#Hòn đảo này có thể rất nguy hiểm.',
 ('Strings/FarmAnimals','MoodMessage_DisturbedByDog_Male'):'Hôm nay {0} trông căng thẳng và hoảng sợ. Có vẻ đêm qua đã xảy ra chuyện không hay.',
 ('Strings/Locations','FarmHouse_SpouseAttacked3'):'#!*#%*!',
 ('Strings/StringsFromCSFiles','Event.cs.1500'):'Không nhiều, nhưng mong là bạn thích.$h',
 ('Strings/StringsFromCSFiles','Event.cs.1501'):'Chào bạn. Tôi là người tặng quà bí mật năm nay đây.#$b#Nào, mở quà đi!',
 ('Strings/StringsFromCSFiles','Event.cs.1801'):'Ồ! Ra là bạn à?$h#$b#A... {1} {0}! Cảm ơn.',
 ('Strings/StringsFromCSFiles','ItemDeliveryQuest.cs.13539'):' Tôi rất biết ơn.',
 ('Strings/StringsFromCSFiles','ItemDeliveryQuest.cs.13542'):'$h#$b# Đây là một chút tiền công.',
 ('Strings/StringsFromCSFiles','ItemDeliveryQuest.cs.13544'):'$h#$b# ...Để xem nào. Đây là số tiền tôi nợ bạn.',
 ('Characters/Dialogue/Gus','Saloon4'):'Chào @. Cứ tự nhiên như ở nhà nhé.',
 ('Characters/Dialogue/Harvey','Tue8'):"$query PLAYER_NPC_RELATIONSHIP current any married roommate#Đừng làm việc quá sức, @. Lệnh của bác sĩ đấy!#$e#Nông dân mà ốm thì ai trồng thức ăn cho mọi người? Chúng tôi cần bạn!$h|Đừng làm việc quá sức, @. Lệnh của bác sĩ đấy!#$e#Sức khỏe của em rất quan trọng với anh.$l",
 ('Characters/Dialogue/Jas','Mon4'):'Chào anh @.^Chào chị @.#$e#Sống ở nông trại vui lắm.$h',
 ('Characters/Dialogue/Jodi','Thu'):'Cháu là nông dân à? Thú vị đấy.#$e#Cô chưa từng gặp nông dân nào cả.#$e#Biết đâu một ngày nào đó cháu dạy cô trồng rau nhé.$h',
 ('Characters/Dialogue/Leah','Mon_22'):'Đó cũng chính là lý do chị đến đây!$h#$b#Chị muốn gần gũi thiên nhiên hơn...',
 ('Characters/Dialogue/Marnie','Mon'):'Bác yêu động vật, cậu @ ạ. Nếu cháu chăm sóc chúng tốt, chắc chắn chúng ta sẽ thành bạn thân!^Bác yêu động vật, cô @ ạ. Hãy đối xử tử tế với chúng, rồi chúng ta sẽ thành bạn thân!',
 ('Characters/Dialogue/MarriageDialogueEmily','Rainy_Night_2'):'Hôm nay thế nào, @? Trông mình hơi ướt đấy.',
 ('Characters/Dialogue/MarriageDialogueEmily','Indoor_Night_1'):'Mừng mình về nhà, @. Mong là mình đã có một ngày thật vui.',
 ('Characters/Dialogue/Maru','event_robot1'):'Cảm ơn @. Điều đó rất có ý nghĩa với em.#$b#Em biết mấy món đồ điện tử không phải sở trường của mình... nhưng em rất vui vì mình quan tâm đến việc em làm.#$b#Ước gì em có thể đáp lại bằng cách nào đó.$l',
 ('Characters/Dialogue/Maru','summer_Tue8'):'@, hôm nay trông mình đẹp lắm.$h',
 ('Characters/Dialogue/Pam','MovieInvitation'):'Hẹn hò với bà cô Pam này à? Ha!$h^Buổi tối hội chị em với bà cô Pam này à? Ha!$h#$b#Được thôi, nhóc... Gặp cháu ở đó nhé.',
 ('Characters/Dialogue/Pam','summer_Tue2'):'Ồ, cậu @ đây mà.^Ồ, cô @ đây mà.#$e#Cháu cần ta giúp gì à?',
 ('Characters/Dialogue/Pierre','Introduction'):'Ồ, cậu @, nông dân mới đây mà! Chú là Pierre, chủ tiệm tạp hóa ở đây.^Ồ, cô @, nông dân mới đây mà! Chú là Pierre, chủ tiệm tạp hóa ở đây.#$b#Cần hạt giống thì cứ ghé tiệm chú. Chú cũng mua nông sản với giá tốt!#$e#Thêm chút nông nghiệp sẽ thổi sức sống mới vào kinh tế thị trấn!',
 ('Characters/Dialogue/Pierre','Thu2'):'Cảm ơn cậu @ đã ủng hộ tiệm chú. Dạo này kiếm được chút lãi khá khẩm ngày càng khó.^Cảm ơn cô @ đã ủng hộ tiệm chú. Dạo này kiếm được chút lãi khá khẩm ngày càng khó.',
 ('Characters/Dialogue/Vincent','Sun10'):'Chào chú @!^Chào cô @!#$e#Đừng mách mẹ... nhưng chú là người lớn cháu quý nhất.$h',
 ('Characters/Dialogue/Willy','fishCaught_163'):"Chà, không thể tin nổi... Cháu đã câu được cá 'Huyền Thoại'. Chú chưa từng nghĩ sẽ có ngày này...$h#$b#Cháu làm được rồi, chàng trai... Cháu là ngư dân giỏi nhất thung lũng trong suốt bao năm qua...$h^Cháu làm được rồi, cô gái... Cháu là ngư dân giỏi nhất thung lũng trong suốt bao năm qua...$h",
 ('Strings/schedules/Leah','marriage_Mon.000'):'Chào @. Tôi ra đây hít thở không khí một chút. Ở mãi trong nhà bắt đầu thấy ngột ngạt rồi.',
}

def correct(asset,key,source,target):
 if not isinstance(target,str):return target
 if (asset,key) in OVERRIDES:return OVERRIDES[asset,key]
 if asset=='Characters/Dialogue/Alex':target=target.replace('#e#','#$e#')
 if (asset,key)==('Strings/1_6_Strings','Fizz_Intro_1'):target=target.replace('...$u#$b#','...#$b#',1)
 if (asset,key)==('Strings/MovieReactions','Clint_winter_movie_1_BeforeMovie'):target=target.replace('*thở dài*s','*thở dài*$s')
 if (asset,key)==('Characters/Dialogue/Emily','married_Shane'):target=target.replace('#$eVậy','#$e#Vậy')
 if (asset,key)==('Characters/Dialogue/Emily','winter_Sat'):target=target.replace('%revealtasteEmily207','%revealtaste:Emily:207')
 if (asset,key)==('Characters/Dialogue/Lewis','summer_Sun'):target=target.replace('%revealtasteLewis258','%revealtaste:Lewis:258')
 if (asset,key) in [('Characters/Dialogue/Leah','Sun8'),('Characters/Dialogue/rainy','Harvey')]:
  target=target.removesuffix('$l').removesuffix('$u')
 if (asset,key)==('Characters/Dialogue/Lewis','divorced_twice'):target+='$u'
 if (asset,key)==('Characters/Dialogue/MarriageDialogue','Outdoor_Haley'):target+='$h'
 if (asset,key)==('Characters/Dialogue/Maru','Thu10'):target=target.replace('#l','$l')
 if (asset,key)==('Characters/Dialogue/Penny','Tue4'):target+='$s'
 if asset=='Strings/UI' and key.startswith('Character_Farm') and '_' in target and target.startswith('Nông trại '):
  target=target.removeprefix('Nông trại ')
 if (asset,key)==('Strings/MovieReactions','Vincent_love_DuringMovie'):target='Vincent đang rất hào hứng!'
 if (asset,key)==('Strings/StringsFromMaps','Pirates5'):
  target=target.replace("Alright, I'm just kidding. I actually lost them while trying to fish an eggshell out of the blender.",'Thôi được, tao đùa đấy. Thật ra tao mất tay lúc cố moi vỏ trứng ra khỏi máy xay.')
  target=target.replace('Alas... me famous cake batter days are over...','Than ôi... thời đánh bột bánh lừng danh của tao hết rồi...')
 if asset=='Data/Events/Backwoods':
  target=target.replace("@... are you okay?$6",'@... có sao không?$6').replace("I... I've never taken a life before...$s",'Em... trước đây em chưa từng giết một sinh vật nào...$s')
 if (asset,key)==('Data/Events/ManorHouse','2123243/e 2111194'):target=target.replace('Welcome to clothing therapy!','Chào mừng đến buổi trị liệu bằng trang phục!')
 repairs=QUOTE_REPAIRS.get((asset,key))
 if repairs:
  index=iter(range(10000))
  def replace(m):
   i=next(index)
   return '"'+repairs[i]+'"' if i in repairs else m.group()
  target=re.sub(r'"(?:[^"\\]|\\.)*"',replace,target)
 return target

CREDIT_LABELS={
 'Stardew Valley created by:':'Stardew Valley được sáng tạo bởi:',
 'Update 1.6:':'Cập nhật 1.6:', 'Update 1.5:':'Cập nhật 1.5:',
 'Multiplayer Code:':'Lập trình nhiều người chơi:', 'Additional Code:':'Lập trình bổ sung:',
 'Translations:':'Biên dịch:', 'Translations Manager:':'Quản lý biên dịch:',
 'Mac, Linux, Xbox One, "PlayStation 4", "PS Vita" and Nintendo Switch ports:':'Chuyển thể Mac, Linux, Xbox One, "PlayStation 4", "PS Vita" và Nintendo Switch:',
 'Mobile ports:':'Chuyển thể thiết bị di động:', 'Console QA:':'Kiểm thử bản máy chơi game:',
 'Retail Distribution:':'Phân phối bán lẻ:', 'Retail QA:':'Kiểm thử bản bán lẻ:',
 'Links:':'Liên kết:', 'Thank you for playing <':'Cảm ơn bạn đã chơi <',
 'Official Website':'Trang web chính thức', 'Official Forums':'Diễn đàn chính thức',
 'News & Community':'Tin tức và cộng đồng',
}
def translate_credits(lines):
 result=[]
 for line in lines:
  for en,vi in CREDIT_LABELS.items():
   if line.endswith(en):line=line[:-len(en)]+vi;break
  result.append(line)
 return result

def checked_tokens(asset,key,source,target,tokenize):
 # These reviewed UI labels/help arguments are display text, not item IDs.
 if asset=='Strings/UI' and (key in ('Chat_ErrorMessageFormat','Chat_PrivateMessageFormat') or key.startswith('ChatCommands_')):
  return tokenize(re.sub(r'\[[^\]]*\]','',source))==tokenize(re.sub(r'\[[^\]]*\]','',target))
 return tokenize(source)==tokenize(target)
