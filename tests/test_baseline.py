"""Exercise paired-input static BU derivations and external-output safeguards."""
from pathlib import Path
import unittest
from baseline.paths import ROOT,outside_repository,verify_runtime_source
from stanza.models.constituency.tree_reader import read_trees
from stanza.models.constituency.transition_sequence import build_sequence
from stanza.models.constituency.parse_transitions import Shift,Reduce,TransitionScheme
from stanza.models.constituency.utils import verify_transitions

class StaticBUTest(unittest.TestCase):
 def test_reconstructs_functions_composite_pos_and_nonunary_root(self):
  texts=[
   '(TOP (S (NP-SBJ (PM Eva)) (VP (VB sover)) (MAD .)))',
   '(TOP (S (NP-SBJ (nq+jcs a)) (VP (pvg+ef b))) (sf .))',
   '(TOP (S (NP-SBJ (NN a)) (ADJP-PRD (JJ b)) (PUNC .)))',
   '(TOP (NP (NN a) (NN b) (NN c) (NN d) (NN e)))']
  trees=[read_trees(x,use_tqdm=False)[0] for x in texts]
  seq=[build_sequence(x,TransitionScheme.BOTTOM_UP) for x in trees]
  verify_transitions(trees,seq,TransitionScheme.BOTTOM_UP,8,False,'synthetic regression',['TOP'])
  for t,actions in zip(trees,seq):
   self.assertEqual(sum(isinstance(a,Shift) for a in actions),len(t.leaf_labels()))
   self.assertTrue(all(isinstance(a,(Shift,Reduce)) for a in actions))
  self.assertTrue(any(isinstance(a,Reduce) and a.arity==5 for a in seq[-1]))
  self.assertFalse(any(isinstance(a,Reduce) and a.label[0] in {'nq+jcs','pvg+ef'} for a in seq[1]))

 def test_generated_data_cannot_be_written_in_repository(self):
  with self.assertRaises(ValueError):outside_repository(ROOT/'outputs')
  with self.assertRaises(ValueError):outside_repository(ROOT)

 def test_exact_model_source(self):verify_runtime_source()

if __name__=='__main__':unittest.main()
