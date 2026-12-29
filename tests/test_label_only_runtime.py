"""Exercise the multi-child-root dead end through native greedy decoding."""
import unittest
import torch
from baseline.paths import verify_runtime_source
from stanza.models.constituency.base_model import SimpleModel
from stanza.models.constituency.lstm_model import LSTMModel
from stanza.models.constituency.parse_transitions import Shift, Reduce, TransitionScheme
from stanza.models.constituency.tree_reader import read_trees
from stanza.models.constituency.transition_sequence import build_sequence
from revisions.label_only_runtime import preserve_root_reachability

class RootReachabilityTests(unittest.TestCase):
    def model(self, root_arity):
        m=SimpleModel(transition_scheme=TransitionScheme.BOTTOM_UP,unary_limit=3,root_labels={'TOP'})
        m.transitions=[Reduce('NP',2),Reduce('NP',1),Reduce('TOP',root_arity),Shift()]
        m.forward=lambda states:torch.tensor([[4.,3.,2.,1.]]*len(states))
        return m

    def test_blocks_the_polish_overcollapse(self):
        m=self.model(2);s=m.initial_state_from_words([[('a','subst'),('.','interp')]])
        s=m.bulk_apply(s,[Shift()]);s=m.bulk_apply(s,[Shift()])
        self.assertTrue(Reduce('NP',2).is_legal(s[0],m))
        with preserve_root_reachability():
            self.assertFalse(Reduce('NP',2).is_legal(s[0],m))
            self.assertTrue(Reduce('TOP',2).is_legal(s[0],m))

    def test_native_greedy_decoder_completes_every_word(self):
        for root_arity in (1,2,3):
            for length in range(root_arity,8):
                m=self.model(root_arity);words=[(str(i),'subst') for i in range(length)]
                states=m.initial_state_from_words([words])
                with preserve_root_reachability():
                    for _ in range(200):
                        if states[0].finished(m):break
                        _,actions,_=LSTMModel.predict(m,states)
                        self.assertTrue(all(a is not None for a in actions))
                        states=m.bulk_apply(states,actions,fail=True)
                    self.assertTrue(states[0].finished(m))
                t=states[0].get_tree(m)
                self.assertEqual(t.label,'TOP');self.assertEqual(len(t.children),root_arity)
                self.assertEqual(t.leaf_labels(),[w for w,_ in words])
                self.assertEqual([p.label for p in t.yield_preterminals()],['subst']*length)

    def test_native_unary_root_decoding_is_identical(self):
        m=self.model(1);words=[[('a','NN'),('b','NN'),('.','PUNC')]]
        def decode():
            s=m.initial_state_from_words(words)
            while not s[0].finished(m):
                _,actions,_=LSTMModel.predict(m,s);s=m.bulk_apply(s,actions,fail=True)
            return str(s[0].get_tree(m))
        expected=decode()
        with preserve_root_reachability():self.assertEqual(decode(),expected)

    def test_gold_sequences_stay_legal(self):
        for text in ('(TOP (S (NP (subst a)) (VP (fin b))) (interp .))',
                     '(TOP (S (subst a)) (interp ,) (S (subst b)))'):
            t=read_trees(text,use_tqdm=False)[0];seq=build_sequence(t,TransitionScheme.BOTTOM_UP)
            m=self.model(2);m.transitions=list(set(seq));states=m.initial_state_from_gold_trees([t])
            with preserve_root_reachability():
                for action in seq:
                    self.assertTrue(action.is_legal(states[0],m));states=m.bulk_apply(states,[action],fail=True)
            self.assertEqual(str(states[0].get_tree(m)),str(t))

    def test_native_source_remains_pinned(self):verify_runtime_source()

if __name__=='__main__':unittest.main()
