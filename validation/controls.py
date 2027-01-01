"""Held-source English controls with yield-preserving structural perturbations."""
from collections import Counter
from .trees import Index,CLAUSES
from .checks import Candidate,assess,verbal


def location(node):
 path=[]
 while node.parent is not None:path.append(node.parent.children.index(node));node=node.parent
 return tuple(reversed(path))
def at(root,path):
 for i in path:root=root.children[i]
 return root

def probes(source,p):
 """Select explicit canonical source patterns, without querying audit outcomes."""
 for n in source.nodes:
  if n.preterminal:continue
  parent=n.parent
  direct=[c for c in n.children if c.preterminal and c.base in {'VBD','VBP','VBZ'}]
  if n.base=='VP' and parent is not None and parent.base=='S' and len(direct)==1:
   root=source.root.clone();vp=at(root,location(n));par=at(root,location(parent));i=par.children.index(vp);par.children[i:i+1]=vp.children
   leaf=direct[0]
   yield 'verbal_projection',root,Candidate('verbal_projection',leaf.span,leaf.start,evidence='controlled_reference_head')
  if n.base=='NP' and 'SBJ' in n.roles and parent is not None and parent.base=='S':
   i=parent.children.index(n)
   if i+1<len(parent.children) and parent.children[i+1].base=='VP':
    root=source.root.clone();par=at(root,location(parent));subject=par.children[i];vp=par.children[i+1];par.children.pop(i);vp.children.insert(0,subject)
    yield 'surface_subject',root,Candidate('surface_subject',n.span,role='SBJ',evidence='controlled_reference_function')
  if n.base=='NP' and not n.roles and parent is not None and parent.base=='VP' and parent.children[-1] is n:
   grand=parent.parent;heads=[c for c in parent.children if c.preterminal and c.base in {'VBD','VBP','VBZ'}]
   if grand is not None and grand.base=='S' and len(heads)==1 and len(parent.children)==2 and parent.children[0] is heads[0]:
    root=source.root.clone();vp=at(root,location(parent));s=at(root,location(grand));obj=vp.children.pop();i=s.children.index(vp);s.children.insert(i+1,obj)
    yield 'complement_domain',root,Candidate('complement_domain',n.span,governor=heads[0].start,role='OBJ',evidence='controlled_reference_attachment')
  if n.base=='S' and parent is not None and parent.base=='SBAR' and any(v.base in {'VBD','VBP','VBZ'} for v in source.leaves[n.start:n.end]):
   root=source.root.clone();clause=at(root,location(n));sbar=at(root,location(parent));i=sbar.children.index(clause);sbar.children[i:i+1]=clause.children
   yield 'embedded_clause',root,Candidate('embedded_clause',n.span,evidence='native_clause_boundary')
  if n.base in {'NP','VP'} and len(n.children)==3 and n.children[1].preterminal and n.children[1].base=='CC' and all(not n.children[i].preterminal and n.children[i].base==n.base for i in (0,2)):
   root=source.root.clone();mother=at(root,location(n));mother.label='ADJP'+('-'+'-'.join(n.roles) if n.roles else '');coordinator=n.children[1]
   yield 'coordination',root,Candidate('coordination',coordinator.span,coordinator.start,evidence='controlled_reference_conjuncts')
  if n.base in {'NP','ADJP'} and 'PRD' in n.roles and not any(verbal(v,p) for v in source.leaves[n.start:n.end]):
   root=source.root.clone();pred=at(root,location(n));pred.label='VP-PRD'
   yield 'nonverbal_predication',root,Candidate('nonverbal_predication',n.span,role='PRD',evidence='controlled_reference_predication')


def calibrate(path,p,limit):
 from .audit import indices
 from .checks import RULES
 counts={r:Counter() for r in RULES};examples={r:[] for r in RULES}
 for sentence,source in enumerate(indices(path),1):
  for rule,root,candidate in probes(source,p):
   if counts[rule]['selected']>=limit:continue
   target=Index(root)
   if source.words!=target.words or source.tags!=target.tags:raise AssertionError('A structural control changed lexical input')
   baseline,baseline_reason=assess(candidate,source,source,p);changed,changed_reason=assess(candidate,source,target,p)
   row=counts[rule];row['selected']+=1;row['lexical_input_preserved']+=1;row['positive_'+baseline]+=1;row['perturbed_'+changed]+=1
   if len(examples[rule])<3:examples[rule].append({'sentence':sentence,'span':candidate.span,'positive_status':baseline,'perturbed_status':changed,'perturbed_reason':changed_reason})
  if all(r['selected']>=limit for r in counts.values()):break
 result={r:{**dict(c),'detection_fraction':c['perturbed_flagged']/c['selected'] if c['selected'] else None,'examples':examples[r]} for r,c in counts.items()}
 if not all(c['selected'] and c['lexical_input_preserved']==c['selected'] for c in counts.values()):raise AssertionError('Insufficient controls or lexical preservation failure')
 return {'selection':'First canonical source patterns per construction in English training order; no audit-outcome filtering.','interpretation':'Controlled fault detection, not sensitivity to all naturally occurring linguistic errors.','limit_per_construction':limit,'constructions':result}
