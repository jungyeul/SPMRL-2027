"""Construction checks anchored in original annotations, not converter decisions.

Flags are review candidates, not adjudicated linguistic errors. Exceptions and
missing evidence remain in the denominator. This module never edits input trees.
"""
from dataclasses import dataclass
from .trees import Index,CLAUSES,ROOTS,contains,punct

RULES={
 'verbal_projection':'Overt verbal projection',
 'surface_subject':'Surface-subject placement',
 'complement_domain':'Predicate–complement domain',
 'embedded_clause':'Embedded clause boundaries',
 'coordination':'Coordination level and category',
 'nonverbal_predication':'Nonverbal predicate representation'}
STATUSES=('conforming','flagged','exception','unresolved')
NONVERBAL={'NP','NML','NX','ADJP','ADVP','PP','WHNP','WHADJP','WHADVP','WHPP'}
SOURCE_NONVERBAL=NONVERBAL|{'PREDP','ZVLP','SN','SP','SA','AP','AVP','fno','fpt','fps','fpm','fpmpt'}
@dataclass
class Candidate:
 rule:str
 span:tuple
 dependent:int|None=None
 governor:int|None=None
 role:str=''
 evidence:str=''
 relation:str=''

def profile_sets(p):return {k:set(v) if isinstance(v,list) else v for k,v in p.items()}
def verbal(n,p):return bool(n.components&(p['verbs']|p['copulas']))
def finite(n,p):
 f=n.features
 if f.get('verbform') in {'INF','SUP'} or f.get('VerbForm') in {'Inf','Part','Ger'} or 'INFINITIVE' in f.get('tense','').upper() or f.get('m') in {'inf','part'}:return False
 if n.components&p['nonfinite']:return False
 if n.components&p['finite']:return True
 f=n.features
 if f.get('verbform') in {'PRS','PST'}:return True
 if f.get('verbform') in {'INF','SUP'}:return False
 if n.components&{'pvg','pvd','xsv'}:
  if n.components&{'etm','etn'}:return False
  if n.components&{'ef','ecs','ecc','ecx'}:return True
 return None

def predicate_projections(leaf):
 """A matrix projection cannot license a head inside an intervening phrase."""
 result=[]
 for a in leaf.ancestors():
  if a.base in CLAUSES:break
  if a.base=='VP':result.append(a)
  elif a.base=='ADJP':result.append(a);break
  elif a.base in NONVERBAL:break
 return result

def nonverbal_mwe(leaf,p):
 marker=leaf.features.get('mwehead','').split('+',1)[0]
 if marker and marker not in {'V','VN','VP','VINF','VPP','VPR'}:return True
 for a in leaf.ancestors():
  if a.base in p['clauses']:break
  if a.base in p.get('nonverbal_mwe',set()):return True
 return False

def coordination_domain(leaf,p):
 for a in leaf.ancestors():
  if a.base in ROOTS:break
  child=next((x for x in a.children if not isinstance(x,str) and contains(x,leaf.span)),None)
  if child is None:continue
  i=a.children.index(child)
  before=[x for x in a.children[:i] if not punct(x) and not (x.preterminal and x.components&p['coordinators'])]
  after=[x for x in a.children[i+1:] if not punct(x) and not (x.preterminal and x.components&p['coordinators'])]
  if before and after:return a,before[-1],after[0]
 return None,None,None

def boundary_exception(index,span,governor,clause,p):
 if clause and clause.base in {'SQ','SINV','FRAG'}:return 'inversion_or_fragment'
 covers=index.covers(span)
 if any(n.base.startswith('WH') or 'TPC' in n.roles for n in covers if n.span==span):return 'fronted_or_wh_argument'
 lo=min(span[0],governor);hi=max(span[1],governor+1)
 disjoint=lambda n:n.end<=span[0] or span[1]<=n.start
 if any('SBJ' in n.roles and lo<=n.start and n.end<=hi and disjoint(n) and index.clause(n) is clause for n in index.nodes if not n.preterminal):return 'intervening_surface_subject'
 if any(n.base=='PRN' and lo<=n.start and n.end<=hi and disjoint(n) and index.clause(n) is clause for n in index.nodes):return 'parenthetical_interruption'
 for n in index.leaves[lo:hi]:
  if n.components&p['coordinators'] and disjoint(n):
   domain,_,_=coordination_domain(n,p)
   if domain and domain.base in {'VP','S','SQ','SINV','UCP'} and (domain is clause or index.clause(domain) is clause):return 'coordination_scope_requires_review'
 return None

def source_projection(source,dependent,governor,heads):
 """Largest native subtree uniquely headed by this dependent, outside governor."""
 choices=[]
 for n in source.leaves[dependent].ancestors(True):
  if governor is not None and n.start<=governor<n.end:break
  external=[i for i in range(n.start,n.end) if heads[i] is None or not n.start<=heads[i]<n.end]
  if external==[dependent]:choices.append(n)
 return choices[-1].span if choices else source.leaves[dependent].span

def dependency_candidates(source,rows,p):
 heads=[int(r[6])-1 if r[6].isdigit() and 0<=int(r[6])<=len(rows) else None for r in rows]
 candidates=[]
 for d,row in enumerate(rows):
  relation=row[7];role=p['relations'].get(relation)
  if role is None and relation.startswith(('VAN-','ELL-')):role=p['relations'].get(relation.rsplit('-',1)[-1])
  if role is None:continue
  h=heads[d];h=h if h is not None and h>=0 else None
  span=source_projection(source,d,h,heads)
  candidates.append(Candidate('surface_subject' if role=='SBJ' else 'complement_domain',span,d,h,role,'native_gold_dependency',relation))
 return candidates

def english_candidates(source):
 candidates=[]
 for n in source.nodes:
  if n.preterminal:continue
  if 'SBJ' in n.roles:candidates.append(Candidate('surface_subject',n.span,role='SBJ',evidence='reference_function_tag'))
  parent=n.parent
  if parent is None or parent.base!='VP':continue
  if n.base not in {'NP','S','SBAR','ADJP','PP'}:continue
  if n.roles&{'TMP','ADV','LOC','MNR','DIR','PRP','VOC','TPC'}:continue
  if n.base=='PP' and not n.roles&{'CLR','DTV','PRD'}:continue
  heads=[c for c in parent.children if c.preterminal and c.base in {'VB','VBD','VBG','VBN','VBP','VBZ','MD'}]
  h=heads[0].start if len(heads)==1 else None
  role='PRD' if 'PRD' in n.roles else 'IOBJ' if 'DTV' in n.roles else 'OBJ' if n.base=='NP' else 'COMP'
  candidates.append(Candidate('complement_domain',n.span,governor=h,role=role,evidence='reference_gold_VP_attachment'))
 return candidates

def intrinsic_candidates(source,target,p):
 candidates=[]
 for n in source.leaves:
  if verbal(n,p):candidates.append(Candidate('verbal_projection',n.span,n.start,evidence='native_XPOS'))
  if n.components&p['coordinators']:candidates.append(Candidate('coordination',n.span,n.start,evidence='native_coordinator_XPOS'))
 source_clauses=set(p['clauses'])
 clause_spans=set()
 for n in source.nodes:
  if n.preterminal:continue
  if n.base in source_clauses and any(a.base in source_clauses for a in n.ancestors()) and n.span not in clause_spans:
   clause_spans.add(n.span);candidates.append(Candidate('embedded_clause',n.span,evidence='native_clause_boundary'))
 pred_spans=set()
 for n in source.nodes:
  if n.preterminal:continue
  if n.roles&p['source_predicates'] and n.base in SOURCE_NONVERBAL and n.span not in pred_spans:
   pred_spans.add(n.span);candidates.append(Candidate('nonverbal_predication',n.span,evidence='native_predicative_function'))
 # A target-only shell check does not supply independent argument evidence.
 for n in target.nodes:
  if not n.preterminal and n.base=='SBAR' and n.span not in clause_spans:
   candidates.append(Candidate('embedded_clause',n.span,evidence='target_SBAR_shell'))
 return candidates

def coarse(n,p):
 if n.components&p['coordinators']:return 'COORD'
 if verbal(n,p):return 'VP'
 if n.components&p['adpositions']:return 'PP'
 if n.components&p['nouns']:return 'NP'
 if n.components&p['adjectives']:return 'ADJP'
 return None

def assess(candidate,source,target,p):
 c=candidate;span=c.span;nodes=target.at(span);cover=target.covers(span)
 def result(status,reason):return status,reason
 if c.rule=='verbal_projection':
  leaf=target.leaves[c.dependent];native=source.leaves[c.dependent];anc=[]
  for a in leaf.ancestors():
   if a.base in CLAUSES:break
   anc.append(a)
  projection=predicate_projections(leaf)
  if nonverbal_mwe(native,p):return result('exception','verbal_component_of_nonverbal_MWE')
  if any(a.base=='VP' for a in projection):return result('conforming','local_VP_projection')
  if native.components&p['adjectival'] and any(a.base=='ADJP' for a in projection):return result('conforming','adjectival_predicate_projection')
  clause=target.clause(leaf)
  if clause is not None and clause.base in {'SQ','SINV'}:return result('exception','clause_level_inversion_head')
  if any(a.base in {'FRAG','INTJ','PRN'} for a in anc):return result('exception','fragment_or_parenthetical_use')
  if native.components&p['copulas']:
   if any(a.base in NONVERBAL for a in anc):return result('exception','bound_or_nonverbal_copular_realisation')
   if clause is not None and any(n.roles&{'PRD'} and n.base in NONVERBAL and target.clause(n) is clause for n in target.nodes):return result('exception','copular_marker_with_nonverbal_predicate')
  fin=finite(native,p)
  if fin is False and any(a.base in NONVERBAL for a in anc):return result('exception','nonfinite_nominal_or_modifier_use')
  if fin is True:return result('flagged','finite_verbal_head_without_local_VP')
  return result('unresolved','verbal_use_or_finiteness_not_established')
 if c.rule=='surface_subject':
  if c.governor is not None and nonverbal_mwe(source.leaves[c.governor],p):return result('exception','subject_internal_to_nonverbal_MWE')
  matches=[n for n in cover if not n.preterminal and 'SBJ' in n.roles and (n.span==span or n.base in {'NP','WHNP'}) and (c.governor is None or not n.start<=c.governor<n.end)]
  if not matches:return result('flagged','surface_subject_function_not_represented')
  node=matches[0];clause=target.clause(node)
  if clause is None:
   if any(a.base=='FRAG' for a in node.ancestors()):return result('exception','fragment_subject')
   return result('unresolved','subject_clause_not_identified')
  between=[]
  for a in node.ancestors():
   if a is clause:break
   between.append(a)
  if not any(a.base=='VP' for a in between):return result('conforming','subject_at_clause_level')
  if clause.base in {'SQ','SINV'}:return result('exception','inverted_clause_subject')
  if c.governor is not None and c.governor<span[0]:return result('exception','postverbal_subject_continuity_policy')
  return result('flagged','ordinary_surface_subject_inside_VP')
 if c.rule=='complement_domain':
  if c.role.startswith('UNCERTAIN_'):return result('unresolved','source_relation_does_not_establish_selection')
  if c.governor is None:
   if c.role=='PRD':return result('exception','nonverbal_or_root_predication')
   return result('unresolved','governing_predicate_not_identified')
  governor=target.leaves[c.governor]
  if nonverbal_mwe(source.leaves[c.governor],p):return result('exception','nonverbal_MWE_governor')
  if not verbal(source.leaves[c.governor],p):return result('exception','native_nonverbal_governor')
  clause=target.clause(governor);attachment=target.attachment_clause(span)
  if clause is None:return result('unresolved','governor_clause_not_identified')
  exception=boundary_exception(target,span,c.governor,clause,p)
  if attachment is not clause:
   if exception:return result('exception',exception)
   return result('flagged','complement_and_governor_in_different_clauses')
  projection=predicate_projections(governor)
  if any(a.base=='VP' and contains(a,span) for a in projection):return result('conforming','complement_in_governing_VP_chain')
  if source.leaves[c.governor].components&p['copulas'] and any(n.roles&{'PRD'} and n.base in NONVERBAL for n in nodes):return result('exception','copular_nonverbal_predication')
  if exception:return result('exception',exception)
  adjective_domain=any(a.base=='ADJP' and contains(a,span) for a in projection)
  if source.leaves[c.governor].components&p['adjectival'] and adjective_domain:return result('conforming','complement_in_adjectival_predicate')
  if adjective_domain and finite(source.leaves[c.governor],p) is False:return result('unresolved','participial_or_adjectival_governor_requires_review')
  return result('flagged','complement_outside_governing_projection')
 if c.rule=='embedded_clause':
  found=[n for n in nodes if n.base in CLAUSES]
  if not found:
   if c.evidence=='native_clause_boundary':return result('flagged','source_clause_boundary_not_represented')
   return result('unresolved','clause_type_not_identified')
  sbar=next((n for n in found if n.base=='SBAR'),None)
  if sbar is not None:
   if any(not x.preterminal and x.base in {'S','SQ','SINV','FRAG'} for x in sbar.children):return result('conforming','SBAR_has_clause_daughter')
   direct_verbs=[v for v in target.leaves[sbar.start:sbar.end] if verbal(v,p) and target.clause(v) is sbar]
   if any(finite(source.leaves[v.start],p) is True for v in direct_verbs):return result('flagged','finite_SBAR_predication_without_inner_clause')
   return result('unresolved','reduced_or_nonfinite_SBAR_requires_review')
  return result('conforming','embedded_clause_boundary_preserved')
 if c.rule=='coordination':
  leaf=target.leaves[c.dependent];domain,left,right=coordination_domain(leaf,p)
  if domain is None:
   if leaf.start==0 or all(punct(x) for x in target.leaves[:leaf.start]):return result('exception','discourse_initial_coordinator')
   return result('unresolved','two_conjunct_domains_not_identified')
  if domain.base=='CONJP':return result('exception','multiword_coordinator_internal_structure')
  if domain.base in {'FRAG','PRN','X'}:return result('unresolved','coordination_or_fragment_scope_underspecified')
  lc=coarse(left,p) if left.preterminal else left.base
  rc=coarse(right,p) if right.preterminal else right.base
  if lc is None or rc is None:return result('unresolved','conjunct_categories_not_established')
  # NML and NP are both nominal layers in the declared harmonisation.
  family=lambda x:'NP' if x in {'NML','NX','WHNP'} else x
  lc,rc,mother=map(family,(lc,rc,domain.base))
  if lc!=rc:
   if mother=='UCP' and not left.preterminal and not right.preterminal:return result('conforming','unlike_phrasal_conjuncts_in_UCP')
   return result('unresolved','unlike_or_shared_head_coordination_requires_review')
  if mother=='UCP':return result('unresolved','full_UCP_conjunct_inventory_requires_review')
  if left.preterminal!=right.preterminal:return result('flagged','mixed_word_and_phrase_coordination_level')
  if mother!=lc:return result('flagged','coordination_mother_category_mismatch')
  return result('conforming','matching_conjunct_level_and_category')
 if c.rule=='nonverbal_predication':
  if not nodes:return result('unresolved','predicative_span_restructured')
  native=source.leaves[span[0]:span[1]]
  if any(n.components&p['copulas'] for n in native):return result('exception','overt_or_bound_copular_realisation')
  predicates=[n for n in nodes if n.roles&{'PRD'}]
  if not predicates:return result('unresolved','nonverbal_predicative_function_not_explicit')
  n=predicates[0]
  if n.base in NONVERBAL:return result('conforming','nonverbal_predicate_category_retained')
  if n.base=='VP' and not any(verbal(x,p) for x in native):return result('flagged','nonverbal_predicate_forced_into_verbal_category')
  return result('unresolved','predicative_category_requires_language_review')
 raise ValueError('Unknown audit rule')
