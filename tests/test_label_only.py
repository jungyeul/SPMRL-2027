import unittest
from harmonise_ptb import parse,render
from label_only import harmonise_labels,topology,lexical

class LabelOnlyTests(unittest.TestCase):
    def convert(self,text,lang):
        s=parse(text);t,_,_=harmonise_labels(s,lang)
        self.assertEqual(topology(s),topology(t));self.assertEqual(lexical(s),lexical(t));return render(t)
    def test_verbal_nucleus_object_remain_siblings(self):
        self.assertEqual(self.convert('(TOP (SENT (VN (V voit)) (NP-OBJ (NC livre)) (PONCT .)))','french'),'(TOP (S (VP (V voit)) (NP-OBJ (NC livre)) (PONCT .)))')
    def test_hebrew_syn_layer_retained(self):
        self.assertEqual(self.convert('(TOP (NP-SUBJ (SYN_NN (NN livre))))','hebrew'),'(TOP (NP-SBJ (SYN_NN (NN livre))))')
    def test_polish_projection_chain_retained(self):
        self.assertEqual(self.convert('(wypowiedzenie (zdanie (fw (fno (formarzecz (subst x))))))','polish'),'(TOP (S (fw (NP (formarzecz (subst x))))))')
    def test_korean_nominalisation_not_restructured(self):
        self.assertEqual(self.convert('(TOP (NP (NP (ncn+jco 일을)) (pvg+etn 하기)))','korean'),'(TOP (NP (NP (ncn+jco 일을)) (pvg+etn 하기)))')
    def test_korean_subject_not_lifted(self):
        self.assertEqual(self.convert('(TOP (S (VP (NP (nq+jcs 철수가)) (pvg+ef 간다))))','korean'),'(TOP (S (VP (NP (nq+jcs 철수가)) (pvg+ef 간다))))')
    def test_punctuation_not_raised(self):
        self.assertIn('(VP (pvg+ef 간다) (sf .))',self.convert('(TOP (S (VP (pvg+ef 간다) (sf .))))','korean'))
    def test_nominal_argument_not_projected_above_lexical(self):
        self.assertEqual(self.convert('(VROOT (S (ADJA-SB Weitere) (VMFIN-HD sollten)))','german'),'(TOP (S (ADJA Weitere) (VMFIN sollten)))')
    def test_bare_preterminal_gets_only_a_technical_root(self):
        source=parse('(NN Hobby-Kicker)');target,changes,_=harmonise_labels(source,'german')
        self.assertEqual(render(target),'(TOP (NN Hobby-Kicker))')
        self.assertEqual(lexical(source),lexical(target))
        self.assertEqual(topology(source),topology(target.children[0]))
        self.assertEqual(changes['technical_TOP_added_to_bare_preterminal'],1)
    def test_existing_root_only_renamed(self):
        self.assertEqual(self.convert('(S (NP-SB (NN x)) (VVFIN y))','german'),'(TOP (NP-SBJ (NN x)) (VVFIN y))')
    def test_swedish_pseudo_retained(self):
        self.assertEqual(self.convert('(TOP (PSEUDO (S (VB x))))','swedish'),'(TOP (PSEUDO (S (VB x))))')
    def test_hungarian_intermediate_retained(self):
        self.assertEqual(self.convert('(ROOT (CP (V (V0 (V x)))))','hungarian'),'(TOP (S (VP (V0 (V x)))))')
    def test_basque_specifier_retained(self):
        self.assertEqual(self.convert('(TOP (SN (ESPEC (DET bat))))','basque'),'(TOP (NP (ESPEC (DET bat))))')
    def test_coordination_tail_not_joined(self):
        self.assertIn('(ADJP (ADJ x) (X (CC et) (ADJP (ADJ y))))',self.convert('(TOP (AP (ADJ x) (COORD (CC et) (AP (ADJ y)))))','french'))
    def test_determiner_modp_retained(self):
        self.assertEqual(self.convert('(TOP (NP (MODP (mmd 이)) (ncn 책)))','korean'),'(TOP (NP (MODP (mmd 이)) (ncn 책)))')

if __name__=='__main__':unittest.main()
