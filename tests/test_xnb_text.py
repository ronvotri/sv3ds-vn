from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xnb_text import encode,decode
from audit_translation import compare

class XnbSafety(unittest.TestCase):
    def test_utf8_keys_and_long_gendered_dialogue(self):
        value={'summer_1':'Chào @!$h#$b#Bạn khỏe chứ?','long':'Ắ ặ Ễ ộ Ứ ỳ Đ '*400}
        self.assertEqual(decode(encode(value)),value)
    def test_int_keys_and_list_preserved(self):
        self.assertEqual(decode(encode({'-1':'Không','203':'Cảm ơn'},True)),{'-1':'Không','203':'Cảm ơn'})
        self.assertEqual(decode(encode(['Kou','Luxanna'])),['Kou','Luxanna'])
    def test_truncation_and_invalid_size_rejected(self):
        raw=encode({'a':'b'})
        for n in (0,5,10,len(raw)-1):
            with self.assertRaises(ValueError):decode(raw[:n])
    def test_controls_and_event_commands_guarded(self):
        self.assertIn('control_or_placeholder_difference',compare('Characters/Dialogue/Abigail','x','Hi @!$h','Chào bạn!'))
        self.assertIn('event_command_difference',compare('Data/Events/Town','x','speak Lewis "Hi"/money 10','speak Lewis "Chào"/money 100'))
        self.assertNotIn('event_command_difference',compare('Data/Events/Town','x','speak Lewis "Hi"/money 10','speak Lewis "Chào"/money 10'))
    def test_quest_gameplay_fields_guarded(self):
        self.assertIn('non_text_field_difference',compare('Data/Quests','1','Location/Name/Description/Goal/Farm/-1','Location/Tên/Mô tả/Mục tiêu/Town/-1'))
        self.assertEqual(compare('Data/Quests','1','Location/Name/Description/Goal/Farm/-1','Location/Tên/Mô tả/Mục tiêu/Farm/-1'),[])

if __name__=='__main__':unittest.main()
