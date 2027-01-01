"""Behavioural checks for order, scope, evidence gaps and controlled faults."""
import json
from pathlib import Path
import unittest
from validation.trees import Index,parse
from validation.checks import Candidate,assess,profile_sets,dependency_candidates
from validation.audit import audit_pair,Collector

PROFILES=json.loads((Path(__file__).resolve().parents[1]/'validation/profiles.json').read_text())['profiles']
def tree(s):return Index(parse(s))
def judge(rule,source,target,span,language='english',**kwargs):
 return assess(Candidate(rule,span,**kwargs),tree(source),tree(target),profile_sets(PROFILES[language]))
EN='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ sees) (NP (NNP Lee)))))'

class StructuralValidationTests(unittest.TestCase):
 def test_valid_english(self):
  t=tree(EN);records=audit_pair(t,tree(EN),profile_sets(PROFILES['english']),english=True)
  self.assertFalse([x for x in records if x[1]=='flagged'])
 def test_subject_inside_predicate_is_flagged(self):
  bad='(TOP (S (VP (NP-SBJ (NNP Kim)) (VBZ sees) (NP (NNP Lee)))))'
  self.assertEqual(judge('surface_subject',EN,bad,(0,1),role='SBJ')[0],'flagged')
 def test_object_outside_predicate_is_flagged(self):
  bad='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ sees)) (NP (NNP Lee))))'
  self.assertEqual(judge('complement_domain',EN,bad,(2,3),role='OBJ',governor=1)[0],'flagged')
 def test_source_evidence_survives_lost_target_function(self):
  bad=EN.replace('NP-SBJ','NP')
  self.assertEqual(judge('surface_subject',EN,bad,(0,1),role='SBJ')[1],'surface_subject_function_not_represented')
 def test_fronting_remains_an_exception(self):
  s='(TOP (S (NP-TPC (NNP Lee)) (NP-SBJ (NNP Kim)) (VP (VBZ sees))))'
  self.assertEqual(judge('complement_domain',s,s,(0,1),role='OBJ',governor=2)[0],'exception')
 def test_inversion_does_not_require_low_auxiliary(self):
  s='(TOP (SINV (VBZ Is) (NP-SBJ (NNP Kim)) (ADJP-PRD (JJ ready))))'
  self.assertEqual(judge('verbal_projection',s,s,(0,1),dependent=0)[0],'exception')
 def test_gerund_nominal_is_not_finite_clause_error(self):
  s='(TOP (NP (VBG Running)))'
  self.assertEqual(judge('verbal_projection',s,s,(0,1),dependent=0)[0],'exception')
 def test_copulaless_predicate(self):
  s='(TOP (S (NP-SBJ (NNP Kim)) (ADJP-PRD (JJ ready))))'
  self.assertEqual(judge('nonverbal_predication',s,s,(1,2))[0],'conforming')
 def test_adjectival_predicate_cannot_become_bare_verbal_category(self):
  s='(TOP (S (NP-SBJ (NNP Kim)) (ADJP-PRD (JJ ready))))'
  self.assertEqual(judge('nonverbal_predication',s,s.replace('ADJP-PRD','VP-PRD'),(1,2))[0],'flagged')
 def test_cross_clause_complement_is_flagged(self):
  source='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ says) (S (NP-SBJ (NNP Pat)) (VP (VBZ reads) (NP (NNS books)))))))'
  target='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ says) (S (NP-SBJ (NNP Pat)) (VP (VBZ reads))) (NP (NNS books)))))'
  self.assertEqual(judge('complement_domain',source,target,(4,5),role='OBJ',governor=3)[1],'complement_and_governor_in_different_clauses')
 def test_phrase_coordination_category(self):
  s='(TOP (NP (NP (NNP Kim)) (CC and) (NP (NNP Pat))))'
  self.assertEqual(judge('coordination',s,s,(1,2),dependent=1)[0],'conforming')
  bad=s.replace('(TOP (NP ','(TOP (VP ',1)
  self.assertEqual(judge('coordination',s,bad,(1,2),dependent=1)[0],'flagged')
 def test_mixed_coordination_level(self):
  s='(TOP (NP (NP (NNP Kim)) (CC and) (NP (NNP Pat))))'
  bad='(TOP (NP (NNP Kim) (CC and) (NP (NNP Pat))))'
  self.assertEqual(judge('coordination',s,bad,(1,2),dependent=1)[1],'mixed_word_and_phrase_coordination_level')
 def test_subordinate_clause_shell(self):
  s='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ says) (SBAR (IN that) (S (NP-SBJ (NNP Pat)) (VP (VBZ reads)))))))'
  bad='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ says) (SBAR (IN that) (NP-SBJ (NNP Pat)) (VP (VBZ reads))))))'
  self.assertEqual(judge('embedded_clause',s,bad,(3,5),evidence='native_clause_boundary')[0],'flagged')
 def test_korean_sov_is_supported_with_native_xpos(self):
  source='(TOP (S (NP (ncn+jcs A)) (NP (ncn+jco B)) (VP (pvg+ef V))))'
  target='(TOP (S (NP-SBJ (ncn+jcs A)) (VP (NP-OBJ (ncn+jco B)) (pvg+ef V))))'
  rows=[['1','A','_','n','ncn+jcs','_','3','sbj','_','_'],['2','B','_','n','ncn+jco','_','3','obj','_','_'],['3','V','_','p','pvg+ef','_','0','root','_','_']]
  records=audit_pair(tree(source),tree(target),profile_sets(PROFILES['korean']),rows=rows)
  self.assertFalse([x for x in records if x[1]=='flagged'])
  self.assertEqual([x[1] for x in records if x[0].rule=='complement_domain'],['conforming'])
 def test_ambiguous_oblique_is_not_counted_as_a_pass(self):
  self.assertEqual(judge('complement_domain',EN,EN,(2,3),role='UNCERTAIN_OBLIQUE',governor=1)[0],'unresolved')
 def test_denominators_include_all_statuses(self):
  c=Collector()
  for status in ('conforming','flagged','exception','unresolved'):c.add(Candidate('surface_subject',(0,1)),status,status,'test',1)
  row=c.result()['surface_subject'];self.assertEqual(row['candidates'],4);self.assertEqual(row['automatically_assessed'],2)
 def test_parenthetical_full_clause_still_requires_verbal_projection(self):
  s='(TOP (PRN (S (NP-SBJ (NNP Pat)) (VBZ runs))))'
  self.assertEqual(judge('verbal_projection',s,s,(1,2),dependent=1)[0],'flagged')
 def test_multiword_coordinator_is_not_a_bad_phrase_mother(self):
  s='(TOP (CONJP (RB as) (CC and) (RB also)))'
  self.assertEqual(judge('coordination',s,s,(1,2),dependent=1)[0],'exception')
 def test_ucp_needs_full_conjunct_inventory(self):
  s='(TOP (NP (UCP (JJ local) (CC and) (JJ national)) (NNS teams)))'
  self.assertEqual(judge('coordination',s,s,(1,2),dependent=1)[0],'unresolved')
 def test_embedded_nominal_word_cannot_borrow_matrix_verbal_projection(self):
  s='(TOP (S (NP-SBJ (NNP Kim)) (VP (VBZ dislikes) (NP (VBZ reads) (NP (NNS books))))))'
  self.assertEqual(judge('verbal_projection',s,s,(2,3),dependent=2)[0],'flagged')
  self.assertEqual(judge('complement_domain',s,s,(3,4),role='OBJ',governor=2)[0],'flagged')
 def test_pronominal_copula_has_nonverbal_realisation(self):
  s='(TOP (S (NP-SBJ (NNP A)) (COP C) (NP-PRD (NN B))))'
  self.assertEqual(judge('verbal_projection',s,s,(1,2),language='hebrew',dependent=1)[0],'exception')
 def test_french_nominal_mwe_component_is_not_finite_clause(self):
  source='(TOP (S (NP-SBJ (MWN (V##mwehead=NC+## A) (NC B))) (VP (V C))))'
  target='(TOP (S (NP-SBJ (NML (V A) (NC B))) (VP (V C))))'
  self.assertEqual(judge('verbal_projection',source,target,(0,1),language='french',dependent=0)[0],'exception')
 def test_explicit_infinitive_feature_overrides_ambiguous_verb_tag(self):
  source='(TOP (NP (VB##tense=TOINFINITIVE## A)))';target='(TOP (NP (VB A)))'
  self.assertEqual(judge('verbal_projection',source,target,(0,1),language='hebrew',dependent=0)[0],'exception')
 def test_embedded_adjectival_head_cannot_borrow_matrix_adjective_projection(self):
  s='(TOP (S (ADJP (NP (pvd+ef V) (NP (ncn+jco B))))))'
  self.assertEqual(judge('verbal_projection',s,s,(0,1),language='korean',dependent=0)[0],'flagged')
  self.assertEqual(judge('complement_domain',s,s,(1,2),language='korean',governor=0,role='OBJ')[0],'flagged')
 def test_pronominal_copula_complement_is_not_forced_into_vp(self):
  s='(TOP (S (NP-SBJ (NNP A)) (COP C) (NP-PRD (NN B))))'
  self.assertEqual(judge('complement_domain',s,s,(2,3),language='hebrew',governor=1,role='PRD')[0],'exception')
 def test_unbalanced_tree_rejected(self):
  with self.assertRaises(ValueError):parse('(TOP (S (NN word))')

if __name__=='__main__':unittest.main()
