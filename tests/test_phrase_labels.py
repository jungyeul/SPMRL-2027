"""Check annotation projection, shared labels and lossless unary normalisation."""
import unittest
from harmonise_ptb import parse,render,preterminal,CORE
from harmonise_phrase_labels import harmonise
from label_only import lexical

class SharedPhraseTests(unittest.TestCase):
    def convert(self,text,language):
        original=parse(text);before=render(original);target,record=harmonise(original,language)
        self.assertEqual(render(original),before)
        self.assertEqual(lexical(original),lexical(target))
        todo=[target]
        while todo:
            n=todo.pop()
            if not preterminal(n):
                self.assertIn(n.label.split('-')[0],CORE|{'TOP'})
                todo.extend(n.children)
        return render(target),record

    def test_hebrew_syntactic_pos_removed_even_when_branching(self):
        t,r=self.convert('(TOP (PP (SYN_IN (PREPOSITION a) (NNT b)) (NP (SYN_NN (NN c)))))','hebrew')
        self.assertEqual(t,'(TOP (PP (PREPOSITION a) (NNT b) (NP (NN c))))')
        self.assertEqual(r['changes']['syntactic_pos_layer_removed'],2)

    def test_polish_keeps_original_phrase_arguments_outside_vp(self):
        t,r=self.convert('(wypowiedzenie (zdanie (fw (fno (formarzecz (subst a)))) (ff (fwe (formaczas (fin b)))) (fw (fno (formarzecz (subst c))))) (znakkonca (interp .)))','polish')
        self.assertEqual(t,'(TOP (S (S (NP (subst a)) (VP (fin b)) (NP (subst c))) (interp .)))')

    def test_branching_syntactic_forms_promote_children_in_order(self):
        t,_=self.convert('(TOP (fwe (formaczas (praet a) (condaglt (qub b) (aglt c)))) (znakkonca (interp .) (interp !)))','polish')
        self.assertEqual(t,'(TOP (VP (praet a) (qub b) (aglt c)) (interp .) (interp !))')

    def test_repeated_categories_collapsed_without_losing_outer_function(self):
        t,r=self.convert('(TOP (NP-SB (NP (NP (NN a)))))','german')
        self.assertEqual(t,'(TOP (NP-SBJ (NN a)))')
        self.assertEqual(r['changes']['redundant_same_category_unary_collapsed'],2)

    def test_inner_function_preserved(self):
        t,_=self.convert('(TOP (NP (NP-OA (NN a))))','german')
        self.assertEqual(t,'(TOP (NP-OBJ (NN a)))')

    def test_distinct_functions_not_silently_dropped(self):
        t,r=self.convert('(TOP (NP-SB (NP-APP (NN a))))','german')
        self.assertEqual(t,'(TOP (NP-SBJ (NP-APP (NN a))))')
        self.assertEqual(r['remaining_distinct_function_unaries'],1)

    def test_unary_different_categories_preserved(self):
        t,_=self.convert('(TOP (NP (PP (IN a))))','german')
        self.assertEqual(t,'(TOP (NP (PP (IN a))))')

    def test_native_preterminal_not_collapsed_even_if_name_matches_phrase(self):
        t,_=self.convert('(TOP (NP (NP a)))','german')
        self.assertEqual(t,'(TOP (NP (NP a)))')

    def test_direct_source_phrase_root_retained_under_top(self):
        t,_=self.convert('(S (NP (NN a)) (VVFIN b))','german')
        self.assertEqual(t,'(TOP (S (NP (NN a)) (VVFIN b)))')

    def test_single_tagged_word_and_nested_roots(self):
        self.assertEqual(self.convert('(NN a)','german')[0],'(TOP (NN a))')
        self.assertEqual(self.convert('(ROOT (VROOT (TOP (S (NN a)))))','german')[0],'(TOP (S (NN a)))')

    def test_swedish_pseudo_mapped_without_flattening_clauses(self):
        t,_=self.convert('(TOP (PSEUDO (S (VB a)) (MID ;) (S (VB b)) (MAD .)))','swedish')
        self.assertEqual(t,'(TOP (S (S (VB a)) (MID ;) (S (VB b)) (MAD .)))')

    def test_basque_specifier_removed_but_np_nml_distinction_kept(self):
        t,_=self.convert('(TOP (SN (ESPEC (PUNT ,) (DET a)) (GRUP.NOM (IZE b))))','basque')
        self.assertEqual(t,'(TOP (NP (PUNT ,) (DET a) (NML (IZE b))))')

    def test_hungarian_zero_projection_removed_and_participle_adverbial(self):
        t,_=self.convert('(ROOT (CP (V (V0 (V a) (V b))) (PA (PA0 (R c)))))','hungarian')
        self.assertEqual(t,'(TOP (S (VP (V a) (V b)) (ADVP (R c))))')

    def test_korean_determiner_projection_removed_while_adverb_span_kept(self):
        t,_=self.convert('(TOP (NP (MODP (ADVP (mag a)) (mmd b)) (ncn+jcs c)))','korean')
        self.assertEqual(t,'(TOP (NP (ADVP (mag a)) (mmd b) (ncn+jcs c)))')

    def test_korean_original_coordinated_verbal_modifier_preserved(self):
        t,_=self.convert('(TOP (NP (MODP (VP (pvg+etm a)) (maj b) (VP (pvg+etm c))) (ncn d)))','korean')
        self.assertEqual(t,'(TOP (NP (VP (VP (pvg+etm a)) (maj b) (VP (pvg+etm c))) (ncn d)))')

    def test_french_no_new_verb_object_domain(self):
        t,_=self.convert('(TOP (SENT (CLS-SUJ (DET a) (CLS b)) (VN (V c)) (NP-OBJ (NC d))))','french')
        self.assertEqual(t,'(TOP (S (NP-SBJ (DET a) (CLS b)) (VP (V c)) (NP-OBJ (NC d))))')

    def test_hebrew_predicative_wrapper_adopts_existing_category(self):
        t,_=self.convert('(TOP (S (PREDP-PRD (ADJP (SYN_JJ (JJ a))))))','hebrew')
        self.assertEqual(t,'(TOP (S (ADJP-PRD (JJ a))))')

    def test_source_function_transferred_only_to_same_span(self):
        t,_=self.convert('(TOP (NP (SYN_NN-SUBJ (NN a))))','hebrew')
        self.assertEqual(t,'(TOP (NP-SBJ (NN a)))')
        t,r=self.convert('(TOP (NP (DEF a) (SYN_NN-SUBJ (NN b))))','hebrew')
        self.assertEqual(t,'(TOP (NP (DEF a) (NN b)))')
        self.assertEqual(r['changes']['removed_layer_function_retained_in_audit'],1)

    def test_idempotence(self):
        original=parse('(TOP (NP-SB (NP (NN a))))')
        once,_=harmonise(original,'german');twice,_=harmonise(parse(render(once)),'german')
        self.assertEqual(render(once),render(twice))

    def test_unknown_phrase_category_rejected(self):
        with self.assertRaisesRegex(ValueError,'Undeclared internal source category'):
            self.convert('(TOP (UNKNOWN (NN a)))','german')

if __name__=='__main__':unittest.main()
