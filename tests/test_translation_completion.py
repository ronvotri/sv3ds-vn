from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from audit_translation import tokens,event_skeleton
from content_corrections import correct,OVERRIDES
from native_completion import COMPLETE
from prepare_native_ui import compatible

class CompletionSafety(unittest.TestCase):
 def test_printf_and_numbers_preserved_in_supplement(self):
  self.assertEqual(len(COMPLETE),563)
  for en,vi in COMPLETE.items():
   with self.subTest(source=en):self.assertTrue(compatible(en,vi))
 def test_quick_question_labels_do_not_mask_branches(self):
  a='quickQuestion Go?#Yes#No(break)money 100(break)end'
  b='quickQuestion Đi chứ?#Có#Không(break)money 100(break)end'
  self.assertEqual(event_skeleton(a),event_skeleton(b))
  self.assertNotEqual(event_skeleton(a),event_skeleton(b.replace('money 100','money 1000')))
 def test_reveal_taste_arguments_are_guarded(self):
  self.assertNotEqual(tokens('Hi%revealtaste:Emily:207'),tokens('Chào%revealtaste:Emily:208'))
  self.assertNotEqual(tokens('Hi%revealtaste:Emily:207'),tokens('Chào%revealtasteEmily207'))
 def test_harvey_keeps_relationship_condition_and_both_branches(self):
  v=OVERRIDES['Characters/Dialogue/Harvey','Tue8']
  self.assertTrue(v.startswith('$query PLAYER_NPC_RELATIONSHIP current any married roommate#'))
  self.assertEqual(v.count('|'),1);self.assertEqual(v.count('@'),2)

if __name__=='__main__':unittest.main()
