from collections import Counter
import unittest
from harmonise_ptb import harmonise,parse,render,yield_words


class HarmonisationTests(unittest.TestCase):
    def test_null_pruned_but_punctuation_preserved(self):
        src=parse('(TOP (S (NP-SBJ (-NONE- *pro*)) (VP (VB run)) (. .)))')
        tree,_,_=harmonise(src,'german')
        self.assertEqual(yield_words(tree),['run','.'])
        self.assertNotIn('-NONE-',render(tree))

    def test_hebrew_lexical_pos_kept_as_xpos(self):
        tree,c,_=harmonise(parse('(TOP (NP-SUBJ (SYN_NN (NN##num=s## x))))'),'hebrew')
        self.assertEqual(render(tree),'(TOP (NP-SBJ (NN x)))')
        self.assertEqual(c['syntactic_pos_layer_removed'],1)

    def test_french_verbal_nucleus_and_object_group(self):
        src=parse('(TOP (SENT (NP-SUJ (NPP Jean)) (VN (V voit)) (NP-OBJ (PRO elle)) (PONCT .)))')
        tree,_,reviews=harmonise(src,'french')
        self.assertEqual(render(tree),'(TOP (S (NP-SBJ (NPP Jean)) (VP (V voit) (NP-OBJ (PRO elle))) (PONCT .)))')
        self.assertIn('new_VP_span_candidate',reviews)

    def test_korean_combined_xpos_and_shared_subject(self):
        src=parse('(TOP (S (VP (NP (nq+jcs 철수가)) (VP (pvg+ef 달린다))) (sf .)))')
        tree,_,_=harmonise(src,'korean')
        self.assertEqual(render(tree),'(TOP (S (NP-SBJ (nq+jcs 철수가)) (VP (pvg+ef 달린다)) (sf .)))')
        self.assertEqual(yield_words(src),yield_words(tree))

    def test_hungarian_nominative_not_silently_subject(self):
        tree,_,reviews=harmonise(parse('(ROOT (CP (NP-NOM:V (N a)) (V (V0 (V b)))))'),'hungarian')
        self.assertNotIn('NP-SBJ',render(tree))
        self.assertIn('unmapped_function:NOM',reviews)

    def test_anonymous_penn_root_and_composite_tag(self):
        src=parse('( (S (NP (ncn+jco a)) (VP (pvg+ef b))))')
        target,_,_=harmonise(src,'korean')
        self.assertTrue(render(target).startswith('(TOP '))
        self.assertEqual(yield_words(src),yield_words(target))

    def test_polish_opening_punctuation_stays_before_sentence(self):
        source=parse('(wypowiedzenie (pauza (interp -)) (zdanie (ff (fwe (formaczas (fin idzie))))) (znakkonca (interp .)))')
        target,_,_=harmonise(source,'polish')
        self.assertEqual(yield_words(target),['-','idzie','.'])

    def test_explicit_hungarian_subject_dependency(self):
        source=parse('(ROOT (CP (NP-NOM:V (N John)) (V (V0 (V runs)))))')
        rows=[['1','John','_','_','N','_','2','SUBJ','_','_'],['2','runs','_','_','V','_','0','ROOT','_','_']]
        target,changes,_=harmonise(source,'hungarian',rows)
        self.assertIn('(NP-SBJ (N John))',render(target))
        self.assertEqual(changes['function_from_explicit_native_dependency'],1)

    def test_root_punctuation_is_inside_single_clause(self):
        source=parse('(VROOT ($LRB ``) (S (NP-SB (NE John)) (VVFIN runs)) ($. .))')
        target,changes,_=harmonise(source,'german')
        self.assertEqual(render(target),'(TOP (S ($LRB ``) (NP-SBJ (NE John)) (VP (VVFIN runs)) ($. .)))')
        self.assertEqual(changes['root_punctuation_attached_to_clause'],1)

    def test_hebrew_adjectival_predicate_without_copula(self):
        source=parse('(TOP (S (NP-SUBJ (NN x)) (PREDP-PRD (ADJP (SYN_JJ (JJ y))))))')
        target,changes,_=harmonise(source,'hebrew')
        self.assertEqual(render(target),'(TOP (S (NP-SBJ (NN x)) (ADJP-PRD (JJ y))))')
        self.assertEqual(changes['predicate_wrapper_category_preserved'],1)

    def test_hungarian_deleted_copula_roles(self):
        source=parse('(ROOT (CP (NP (P Ez)) (NP (A véletlen)) (PUNC .)))')
        rows=[['1','Ez','_','_','P','_','2','ROOT-VAN-SUBJ','_','_'],['2','véletlen','_','_','A','_','0','ROOT-VAN-PRED','_','_'],['3','.','_','_','PUNC','_','2','PUNCT','_','_']]
        target,_,_=harmonise(source,'hungarian',rows)
        self.assertEqual(render(target),'(TOP (S (NP-SBJ (P Ez)) (NP-PRD (A véletlen)) (PUNC .)))')

    def test_german_modal_selects_overt_nonfinite_vp(self):
        source=parse('(VROOT (S (ADJA-SB Weitere) (VMFIN-HD sollten) (VVINF-OC folgen)) ($. .))')
        target,_,_=harmonise(source,'german')
        self.assertEqual(render(target),'(TOP (S (NP-SBJ (ADJA Weitere)) (VP (VMFIN sollten) (VP (VVINF folgen))) ($. .)))')

    def test_korean_sentence_final_punctuation_raised_from_vp(self):
        source=parse('(TOP (S (VP (pvg+ef 달린다) (sf .))))')
        target,changes,_=harmonise(source,'korean')
        self.assertEqual(render(target),'(TOP (S (VP (pvg+ef 달린다)) (sf .)))')
        self.assertEqual(changes['sentence_final_punctuation_raised'],1)

    def test_basque_question_mark_raised_from_nominal_projection(self):
        source=parse('(TOP (S (GV (ADT dator)) (SN-SUJ (GRUP.NOM (IZE derbia) (PUNT ?)))))')
        target,_,_=harmonise(source,'basque')
        self.assertEqual(render(target),'(TOP (S (VP (ADT dator)) (NP-SBJ (NML (IZE derbia))) (PUNT ?)))')


class PaperAlignedRulesTests(unittest.TestCase):
    def check(self, text, language):
        original=parse(text)
        target,changes,reviews=harmonise(original,language)
        self.assertEqual(yield_words(original),yield_words(target))
        return render(target),changes,reviews

    def test_basque_coordinator_is_not_unlike_coordination(self):
        out,c,_=self.check('(TOP (SN-CD (SN (IZE hiztegiak)) (COORD (LOT eta)) (SN (IZE liburuak))))','basque')
        self.assertIn('(CONJP (LOT eta))',out)
        self.assertNotIn('UCP',out)
        self.assertEqual(c['coordinator_group_to_CONJP'],1)

    def test_basque_coordinator_with_parenthesis_keeps_every_terminal(self):
        out,_,_=self.check('(TOP (SN (SN (IZE arlo)) (COORD (BEREIZ -RRB-) (PUNT ,) (LOT eta)) (SN (IZE teknikak))))','basque')
        self.assertIn('(CONJP (BEREIZ -RRB-) (PUNT ,) (LOT eta))',out)

    def test_french_delimited_nominals_are_joined(self):
        out,_,_=self.check('(TOP (SENT (NP-SUJ (NPP Jean)) (VN (V lit)) (NP-OBJ (NC livres)) (COORD (CC et) (NP (NC journaux))) (PONCT .)))','french')
        self.assertIn('(NP-OBJ (NP (NC livres)) (CC et) (NP (NC journaux)))',out)
        self.assertNotIn('(NP-OBJ (NC livres))',out)
        self.assertNotIn('UCP',out)

    def test_french_existing_coordination_mother_retains_its_function(self):
        out,_,_=self.check('(TOP (NP-SUJ (NP (NPP Jean)) (COORD (CC et) (NP (NPP Marie)))))','french')
        self.assertEqual(out,'(TOP (NP-SBJ (NP (NPP Jean)) (CC et) (NP (NPP Marie))))')

    def test_french_shared_determiner_is_not_packed_into_a_conjunct(self):
        out,_,r=self.check('(TOP (NP (DET les) (NC banquiers) (COORD (CC et) (NP (NC courtiers)))))','french')
        self.assertIn('(X (CC et) (NP (NC courtiers)))',out)
        self.assertIn('french_coordination_first_conjunct_scope_unresolved',r)
        self.assertNotIn('UCP',out)

    def test_french_bare_adjective_is_projected_only_as_delimited_conjunct(self):
        out,_,_=self.check('(TOP (AP (ADJ claires) (COORD (CC et) (AP (ADJ acceptables)))))','french')
        self.assertEqual(out,'(TOP (ADJP (ADJP (ADJ claires)) (CC et) (ADJP (ADJ acceptables))))')

    def test_french_fragment_with_two_known_unlike_conjuncts(self):
        out,_,_=self.check('(TOP (FRAG (NP (NC médecin)) (COORD (CC et) (AP (ADJ disponible)))))','french')
        self.assertIn('(UCP (NP (NC médecin)) (CC et) (ADJP (ADJ disponible)))',out)

    def test_french_last_complement_is_not_mistaken_for_whole_first_clause(self):
        out,_,r=self.check('(TOP (SENT (NP-SUJ (PRO rien)) (VN (V dit)) (Ssub-OBJ (CS que) (Sint (VN (V vient)))) (COORD (CC mais) (Sint (VN (V part))))))','french')
        self.assertNotIn('UCP',out)
        self.assertIn('french_coordination_first_conjunct_scope_unresolved',r)

    def test_french_unlike_pair_does_not_claim_scope_over_a_third_tail(self):
        out,_,r=self.check('(TOP (FRAG (NP (NC médecin)) (COORD (CC et) (AP (ADJ disponible))) (COORD (CC et) (PP (P en) (NP (NC service))))))','french')
        self.assertNotIn('UCP',out)
        self.assertIn('french_coordination_first_conjunct_scope_unresolved',r)

    def test_french_missing_first_conjunct_is_preserved(self):
        out,_,r=self.check('(TOP (SENT (COORD (CC Mais) (Sint (VN (V vient)))) (PONCT .)))','french')
        self.assertIn('(X (CC Mais)',out)
        self.assertIn('french_coordination_first_conjunct_unavailable',r)

    def test_french_function_conflict_does_not_guess(self):
        out,_,r=self.check('(TOP (FRAG (NP-SUJ (NC un)) (COORD (CC et) (NP-OBJ (NC autre)))))','french')
        self.assertNotIn('UCP',out)
        self.assertIn('coordination_incoming_function_conflict',r)

    def test_french_three_conjuncts_preserve_order_and_one_external_function(self):
        out,_,_=self.check('(TOP (NP-SUJ (NP (NPP A)) (COORD (CC et) (NP (NPP B))) (COORD (CC et) (NP (NPP C)))))','french')
        self.assertEqual(out,'(TOP (NP-SBJ (NP (NPP A)) (CC et) (NP (NPP B)) (CC et) (NP (NPP C))))')

    def test_german_unlike_explicit_categories_license_ucp(self):
        out,_,_=self.check('(VROOT (CO-PD (NP-CJ (NN Arzt)) (KON-CD und) (AP-CJ (ADJD zuständig))))','german')
        self.assertIn('(UCP-PRD (NP-CONJ',out)
        self.assertIn('(ADJP-CONJ',out)

    def test_german_like_explicit_categories_do_not_license_ucp(self):
        out,_,_=self.check('(VROOT (CO (NP-CJ (NN A)) (KON-CD und) (NP-CJ (NN B))))','german')
        self.assertIn('(NP (NP-CONJ',out)
        self.assertNotIn('UCP',out)

    def test_german_shared_adpositional_complement_is_not_duplicated(self):
        out,_,r=self.check('(VROOT (PP (CAC-AC (APPR-CJ mit) (KON-CD und) (APPR-CJ ohne)) (NN Lohnausgleich)))','german')
        self.assertIn('(X (APPR mit) (KON und) (APPR ohne))',out)
        self.assertEqual(out.count('Lohnausgleich'),1)
        self.assertNotIn('UCP',out)
        self.assertIn('coordination_category_or_extent_unresolved',r)

    def test_postverbal_subject_blocks_wide_vp_but_not_minimal_projection(self):
        out,_,r=self.check('(VROOT (S (VVFIN-HD kommt) (NP-SB (NN Hans)) (PP-MO (APPR aus) (NN Bonn))))','german')
        self.assertIn('(S (VP (VVFIN kommt)) (NP-SBJ',out)
        self.assertIn('subject_intervenes_in_predicate_span',r)

    def test_clausal_subject_also_blocks_wide_vp(self):
        out,_,_=self.check('(TOP (S (ADT da) (S-SUJ (GV (ADI egitea))) (SN-CD (IZE zerbait))))','basque')
        self.assertIn('(S (VP (ADT da)) (S-SBJ',out)

    def test_multiple_finite_predicates_are_projected_without_inventing_scope(self):
        out,_,r=self.check('(VROOT (S (VVFIN-HD kommt) (KON-CD und) (VVFIN-HD geht)))','german')
        self.assertEqual(out,'(TOP (S (VP (VVFIN kommt)) (KON und) (VP (VVFIN geht))))')
        self.assertIn('multiple_predicate_groups',r)


if __name__=='__main__':
    unittest.main()
