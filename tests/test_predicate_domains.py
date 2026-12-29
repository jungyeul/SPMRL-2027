from pathlib import Path
import os
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import predicate_domains as rules
PARSER=Path(os.environ.get('SPMRL_PARENT_CONVERTER',str(HERE.parent/'harmonise_ptb.py')))
M=rules.load_parser(PARSER)

class PredicateDomains(unittest.TestCase):
    def convert(self,text,language='german',original=None):
        tree=M.parse(text);source=M.parse(original or text)
        result,events,reviews=rules.revise(M,tree,language,source)
        self.assertEqual(rules.lexical(M,tree),rules.lexical(M,result))
        again,twice,_=rules.revise(M,result,language,source)
        self.assertEqual(M.render(again),M.render(result));self.assertFalse(twice)
        return M.render(result),events,reviews
    def test_preverbal_object(self):
        result,_,_=self.convert('(TOP (S (NP-SBJ (NN Maria)) (NP-OBJ (NN Buch)) (VP (VVFIN liest))))')
        self.assertEqual(result,'(TOP (S (NP-SBJ (NN Maria)) (VP (NP-OBJ (NN Buch)) (VVFIN liest))))')
    def test_every_argument_phrase_category(self):
        for category in ('NP','PP','ADJP','ADVP','S','SBAR','VP','QP','X'):
            with self.subTest(category=category):
                result,events,_=self.convert(f'(TOP (S ({category}-COMP (NN complement)) (VP (VVFIN selects))))')
                self.assertIn(f'(VP ({category}-COMP ',result);self.assertTrue(events)
    def test_modal_selects_VP(self):
        result,_,_=self.convert('(TOP (S (VP-COMP (VVINF gehen)) (VP (VMFIN kann))))')
        self.assertEqual(result,'(TOP (S (VP (VP-COMP (VVINF gehen)) (VMFIN kann))))')
    def test_subject_is_not_swallowed(self):
        text='(TOP (S (NP-OBJ (NN Buch)) (NP-SBJ (NN Maria)) (VP (VVFIN liest))))'
        result,_,reviews=self.convert(text);self.assertEqual(result,text);self.assertTrue(reviews)
    def test_coordination_not_crossed(self):
        text='(TOP (S (NP-OBJ (NN Buch)) (KON und) (VP (VVFIN liest))))'
        result,_,reviews=self.convert(text);self.assertEqual(result,text);self.assertTrue(reviews)
    def test_relative_operator_fronting(self):
        text='(TOP (S (PP-OBL (PRELS dem)) (NP-SBJ (NN Maria)) (VP (VVFIN folgt))))'
        self.assertEqual(self.convert(text)[0],text)
    def test_nominal_relative_is_not_a_sibling_complement(self):
        text='(TOP (S (NP-SBJ (S (VP (VVINF gehen))) (NN Mensch)) (VP (VVFIN lacht))))'
        self.assertEqual(self.convert(text)[0],text)
    def test_french_subordinate_predication(self):
        result,_,_=self.convert('(TOP (SBAR (NP-SBJ (PROREL qui)) (VP (V demeure)) (ADJP-PRD (ADJ intangible))))','french')
        self.assertEqual(result,'(TOP (SBAR (S (NP-SBJ (PROREL qui)) (VP (V demeure) (ADJP-PRD (ADJ intangible))))))')
    def test_french_clitic_subject_remains_outside_predicate(self):
        result,_,_=self.convert('(TOP (S (VP (NP-SBJ (CLS ils)) (V cherchent)) (NP-OBJ (NC travail))))','french')
        self.assertEqual(result,'(TOP (S (NP-SBJ (CLS ils)) (VP (V cherchent) (NP-OBJ (NC travail)))))')
    def test_single_TOP(self):
        result,_,_=self.convert('(SPMRLROOT (ROOT (VROOT (S (VP (VVFIN kommt))))))')
        self.assertEqual(result,'(TOP (S (VP (VVFIN kommt))))')
    def test_korean_nominalised_clause(self):
        result,_,_=self.convert('(TOP (NP (NP-OBJ (ncn+jco 동물을)) (pvg+etn 죽이기)))','korean')
        self.assertEqual(result,'(TOP (NP (S (VP (NP-OBJ (ncn+jco 동물을)) (pvg+etn 죽이기)))))')
    def test_confirmed_korean_clausal_complement(self):
        text='(TOP (S (S (ADJP (paa+ecs 옳다고))) (VP (ncpa+xsv+etm 생각하는))))'
        source='(TOP (VP (ADJP (paa+ecs##lem=옳+다고## 옳다고)) (ncpa+xsv+etm##lem=생각+하+는## 생각하는)))'
        result,_,_=self.convert(text,'korean',source)
        self.assertEqual(result,'(TOP (S (VP (S (ADJP (paa+ecs 옳다고))) (ncpa+xsv+etm 생각하는))))')
    def test_korean_causal_neurago_is_not_quotative(self):
        text='(TOP (S (S (VP (pvg+ecs 버느라고))) (VP (ncpa+xsv+etm 일한))))'
        source='(TOP (VP (VP (pvg+ecs##lem=벌+느라고## 버느라고)) (ncpa+xsv+etm##lem=일+하+ㄴ## 일한)))'
        self.assertEqual(self.convert(text,'korean',source)[0],text)

if __name__=='__main__':unittest.main()
