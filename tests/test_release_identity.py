"""Check that identity normalization cannot hide annotation changes."""
from pathlib import Path
import tempfile,unittest
from baseline.release import canonical_tree_sha256,verify_release_inputs

class ReleaseIdentityTest(unittest.TestCase):
 def digest(self,text):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'tree.mrg';p.write_text(text)
   return canonical_tree_sha256(p)
 def test_unicode_terminal_equivalence(self):
  self.assertEqual(self.digest('(TOP (NP (NN café)))'),self.digest('(TOP (NP (NN cafe\u0301)))'))
 def test_functions_are_part_of_identity(self):
  self.assertNotEqual(self.digest('(TOP (NP-SBJ (NN cat)))'),self.digest('(TOP (NP-OBJ (NN cat)))'))
 def test_pos_is_part_of_identity(self):
  self.assertNotEqual(self.digest('(TOP (NP (NN cat)))'),self.digest('(TOP (NP (VB cat)))'))
 def test_structure_is_part_of_identity(self):
  self.assertNotEqual(self.digest('(TOP (NP (NN cat)))'),self.digest('(TOP (S (NP (NN cat))))'))
 def test_word_order_is_part_of_identity(self):
  self.assertNotEqual(self.digest('(TOP (NP (NN a) (NN b)))'),self.digest('(TOP (NP (NN b) (NN a)))'))
 def test_changed_release_file_rejected(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'korean';p.mkdir();(p/'train.mrg').write_text('(TOP (NP (NN changed)))')
   with self.assertRaisesRegex(ValueError,'Input differs from retained v0.4'):verify_release_inputs(Path(folder),['korean'])

if __name__=='__main__':unittest.main()
