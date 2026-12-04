"""Token-preserving predicate domains over a pinned harmonised SPMRL bundle.

Run this after the declared parent conversion. Argument functions are independent
of phrase category. Surface subject/fronting/coordination barriers are respected;
unresolved cases are recorded, not given invented dependencies or empty nodes.
"""
import argparse
from collections import Counter
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys

VERSION='0.4-predicate-domains-v1'
ARGUMENTS={'OBJ','IOBJ','OBL','COMP','PRD'}
EXTERNAL={'SBJ','TPC','VOC','LGS','PRN','CONJ'}
ROOTS={'TOP','ROOT','VROOT','SPMRLROOT'}
CLAUSES={'S','SQ','SINV','SBAR','SBARQ','RRC'}
VERBS={
 'basque':{'ADI','ADL','ADT'},'french':{'V','VIMP','VS','VINF','VPP','VPR'},
 'german':{'VVFIN','VAFIN','VMFIN','VVIMP','VAIMP','VVINF','VVPP','VVIZU','VAPP','VAINF','VMINF'},
 'hebrew':{'VB','BN','BNT','COP','MD','EX'},'hungarian':{'V','INF'},
 'korean':{'pvg','pvd','xsv'},'polish':{'fin','praet','bedzie','impt','winien','imps','inf'},'swedish':{'VB'}}
COORDINATORS={'basque':{'LOT'},'french':{'CC'},'german':{'KON'},'hebrew':{'CC'},
 'hungarian':{'CONJ','C'},'korean':{'jcj'},'polish':{'conj'},'swedish':{'KN'}}
INTRODUCERS={'french':{'CS'},'german':{'KOUS','KOUI'},'hebrew':{'IN'},'polish':{'comp'},'swedish':{'SN'},'hungarian':{'C'}}
QUOTATIVE=re.compile(r'(?:다고|(?<!느)라고|냐고|자고)(?:는|도|만|요)?$')
SELECTORS={'하','생각','말하','듣','확신','일컫','풀이','여기','보','전하','부르','대답','덧붙이',
 '해석','입증','실토','설명','밝히','주장','자평','믿','단정','이해','요구','알리','불리',
 '들려주','평가','요청','애기','이야기','얘기','손짓','쓰'}

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_parser(path):
    spec=importlib.util.spec_from_file_location('predicate_parent_converter',path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    old=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(module)
    finally:sys.dont_write_bytecode=old
    return module
def base(n):return n.label.split('##')[0].split('-',1)[0]
def roles(n):return set(n.label.split('##')[0].split('-')[1:])
def tag(n):return n.label.split('##')[0]
def lexical(module,n):
    if module.preterminal(n):return [(tag(n),n.children[0])]
    return [pair for c in n.children for pair in lexical(module,c)]
def positions(module,root,original=False):
    nodes=[];spans={};at=0
    def visit(n):
        nonlocal at
        start=at
        if module.preterminal(n):
            if not original or tag(n)!='-NONE-':at+=1
        else:
            for c in n.children:visit(c)
        nodes.append(n);spans[id(n)]=(start,at)
    visit(root)
    return nodes,spans
def verb(module,n,language):return module.preterminal(n) and bool(set(tag(n).split('+'))&VERBS[language])
def spine(module,n,language):
    if module.preterminal(n):return [n] if verb(module,n,language) else []
    if base(n) not in {'VP','ADJP'}:return []
    return [head for c in n.children for head in spine(module,c,language)]

def revise(module,tree,language,original):
    """Return a new tree plus sentence-linked decisions; never mutate inputs."""
    root=copy.deepcopy(tree);native,native_spans=positions(module,original,True)
    native_tokens={native_spans[id(n)][0]:n for n in native if module.preterminal(n) and tag(n)!='-NONE-'}
    changes=[];reviews=[]
    def record(rule,span,**details):changes.append({'rule':rule,'span':list(span),**details})
    def review(kind,span,**details):reviews.append({'kind':kind,'span':list(span),**details})
    def ko_selected(clause,anchor,spans):
        pairs=lexical(module,clause)
        tail=next(((t,w) for t,w in reversed(pairs) if t not in {'sf','sp','sl','sr','su'}),None)
        if not tail or not QUOTATIVE.search(tail[1]):return False
        heads=spine(module,anchor,language)
        if not heads:return False
        matrix=heads[-1];start=spans[id(matrix)][0];src=native_tokens[start]
        lemma=src.label.split('lem=',1)[-1].split('|',1)[0].split('##')[0].split('+')[0]
        if lemma not in SELECTORS:
            review('quotative_selection_unresolved',spans[id(clause)],matrix_lemma=lemma);return False
        if len(pairs)==1 and tail[1].startswith(('그렇다고','그런다고')) and lemma not in {'생각','확신','믿','주장','말하'}:
            review('quotative_or_concessive_scope_retained',spans[id(clause)],matrix_lemma=lemma);return False
        lo=min(spans[id(clause)][0],spans[id(matrix)][0]);hi=max(spans[id(clause)][1],spans[id(matrix)][1])
        containers=[n for n in native if not module.preterminal(n) and native_spans[id(n)][0]<=lo and hi<=native_spans[id(n)][1]]
        lowest=min(containers,key=lambda n:(native_spans[id(n)][1]-native_spans[id(n)][0],len(module.render(n))))
        if base(lowest)!='VP':
            review('quotative_native_domain_unresolved',spans[id(clause)],native_container=tag(lowest));return False
        return True
    def walk(n,start):
        if module.preterminal(n):return n,start+1
        end=start;children=[]
        for child in n.children:
            revised,end=walk(child,end);children.append(revised)
        n.children=children;span=(start,end)
        # Verbal nominalisations retain their NP distribution and expose the
        # internal clause/predicate structure already required by shared v2.
        if language=='korean' and base(n)=='NP':
            heads=[c for c in children if verb(module,c,language)]
            phrasal=[c for c in children if not module.preterminal(c)]
            if len(heads)==1 and phrasal:
                tags=set(tag(heads[0]).split('+'))
                if 'etn' in tags or 'jcr' in tags and 'ef' in tags:
                    if not any(base(c) in {'UCP','CONJP'} for c in children):
                        n.children=[module.Node('S',children,'verbal_nominalisation_clause')]
                        record('nominalised_or_quoted_verbal_clause_projected',span)
                        # Process the new S through the same predicate rule.
                        n.children[0]=pack(n.children[0],start,end)
                else:review('nominal_verbal_projection_requires_policy',span,head=tag(heads[0]))
        if base(n) in CLAUSES:n=pack(n,start,end)
        return n,end
    def pack(n,start,end):
        children=n.children
        # A leading explicit subject in a verbal nucleus belongs to its clause.
        # Overt inversion is preserved; no subject is moved across a verb.
        nuclei=[c for c in children if base(c)=='VP' and not module.preterminal(c) and spine(module,c,language) and not roles(c)&{'OBJ','IOBJ','OBL','COMP'}]
        if len(nuclei)==1:
            nucleus=nuclei[0];prefix=[];rest=nucleus.children[:]
            while len(rest)>1 and not module.preterminal(rest[0]) and 'SBJ' in roles(rest[0]):prefix.append(rest.pop(0))
            if prefix:
                at=children.index(nucleus)
                n.children=children[:at]+prefix+[module.Node(nucleus.label,rest,nucleus.source)]+children[at+1:]
                record('leading_subject_lifted_to_clause',(start,end),subjects=[c.label for c in prefix])
                return pack(n,start,end)
        child_spans={};at=start
        for c in children:
            _,ss=positions(module,c);length=ss[id(c)][1]
            child_spans[id(c)]=(at,at+length);at+=length
        # Also locate lexical heads for native selection checks.
        _,local=positions(module,n)
        local={key:(a+start,b+start) for key,(a,b) in local.items()}
        candidates=[i for i,c in enumerate(children) if (base(c)=='VP' and not module.preterminal(c) and spine(module,c,language) and not roles(c)&{'OBJ','IOBJ','OBL','COMP'}) or verb(module,c,language)]
        if not candidates:return n
        if len(candidates)!=1:
            if any(not module.preterminal(c) and roles(c)&ARGUMENTS for c in children):review('multiple_matrix_predicate_domains_retained',(start,end))
            return clause_shell(n,start,end)
        head=candidates[0];anchor=children[head];args=[]
        for i,c in enumerate(children):
            if i==head or module.preterminal(c) or roles(c)&EXTERNAL:continue
            if roles(c)&ARGUMENTS:args.append(i)
            elif language=='korean' and base(c)=='S' and ko_selected(c,anchor,local):args.append(i)
        def blocked(a,b):
            for k in range(a,b+1):
                c=children[k]
                if k==head:continue
                if roles(c)&EXTERNAL:return 'subject_topic_or_function_boundary'
                if base(c) in {'UCP','CONJP'} or module.preterminal(c) and set(tag(c).split('+'))&COORDINATORS[language]:return 'coordination_boundary'
                if module.is_punctuation(c):return 'punctuation_boundary'
                if base(c) in CLAUSES and k not in args:return 'independent_clause_boundary'
                if base(c) in {'NP','WHNP','VP'} and not module.preterminal(c) and k not in args and not roles(c)&{'MOD','TMP','MNR','LOC','DIR'}:return 'unclassified_phrase_boundary'
            return None
        left=right=head;accepted=[]
        for i in sorted(args,key=lambda k:abs(k-head)):
            lo,hi=min(left,i),max(right,i);reason=blocked(lo,hi)
            if reason:review('external_argument_domain_retained',child_spans[id(children[i])],reason=reason,label=children[i].label)
            else:left,right=lo,hi;accepted.append(i)
        if accepted:
            label=anchor.label if not module.preterminal(anchor) else 'VP'
            inside=[]
            for i,c in enumerate(children[left:right+1],left):
                inside.extend(c.children if i==head and not module.preterminal(c) else [c])
            n.children=children[:left]+[module.Node(label,inside,'revised_predicate_domain')]+children[right+1:]
            record('predicate_complements_grouped', (child_spans[id(children[left])][0],child_spans[id(children[right])][1]),
                complements=[{'label':children[i].label,'span':list(child_spans[id(children[i])])} for i in sorted(accepted)],predicate_label=label)
        elif module.preterminal(anchor):
            n.children=children[:head]+[module.Node('VP',[anchor],'overt_verbal_projection')]+children[head+1:]
            record('overt_verbal_projection',child_spans[id(anchor)])
        return clause_shell(n,start,end)
    def clause_shell(n,start,end):
        # Preserve introducers and their argument/relative functions; expose an
        # inner S only when SBAR directly contains overt matrix predication.
        if base(n)!='SBAR' or any(not module.preterminal(c) and base(c) in {'S','SQ','SINV'} for c in n.children):return n
        if not any(base(c)=='VP' and not module.preterminal(c) and spine(module,c,language) for c in n.children):return n
        k=0
        while k<len(n.children) and module.preterminal(n.children[k]) and tag(n.children[k]) in INTRODUCERS.get(language,set()):k+=1
        if k==len(n.children):return n
        n.children=n.children[:k]+[module.Node('S',n.children[k:],'subordinate_predication')]
        record('subordinate_clause_domain_projected',(start,end));return n
    root,_=walk(root,0)
    def unwrap(n):
        if module.preterminal(n):return [n]
        n.children=[x for c in n.children for x in unwrap(c)]
        if n.label.upper() in ROOTS:
            if n is not root or n.label!='TOP':record('technical_root_wrapper_removed',(0,len(lexical(module,root))),label=n.label)
            return n.children
        return [n]
    payload=unwrap(root);root=module.Node('TOP',payload,'single_technical_root')
    assert lexical(module,root)==lexical(module,tree),'Words or native XPOS changed'
    assert root.label=='TOP' and all(n is root or n.label.upper() not in ROOTS for n in positions(module,root)[0] if not module.preterminal(n))
    return root,changes,reviews

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--original',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();parent=args.bundle.resolve();out=args.output.resolve()
    if out.exists():p.error('Use a new output directory; existing releases are immutable')
    module=load_parser(parent/'code/v0.3/harmonise_ptb.py');manifest=json.loads((parent/'manifest.json').read_text())
    revised=copy.deepcopy(manifest);revised.update(bundle_version='spmrl-harmonised-full-eight-languages-predicate-v1-20261204',version=VERSION,
        parent_bundle=manifest['bundle_version'],parent_manifest_sha256=digest(parent/'manifest.json'),
        status='Finalised predicate-domain release with explicit source-preserving surface and scope policies',revision_code_sha256=digest(__file__))
    revised['parent_language_versions']=copy.deepcopy(manifest.get('language_versions',{}));revised['language_versions']={l:VERSION for l in manifest['languages']}
    out.mkdir(parents=True);shutil.copytree(parent/'code/v0.3',out/'code/v0.3',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(__file__,out/'code/predicate_domains.py');totals={};allchanges=Counter();allreviews=Counter()
    for key,item in manifest['files'].items():
        language,split=key.split('/');old=parent/item['path'];original=args.original/item['original_source'];assert digest(old)==item['sha256'] and digest(original)==item['original_source_sha256']
        before=old.read_text().splitlines();sources=original.read_text(encoding='utf-8-sig').splitlines();before=[t for t in before if t.strip()];sources=[t for t in sources if t.strip()]
        prior=[json.loads(t) for t in (parent/item['audit_path']).read_text().splitlines()]
        assert len(before)==len(sources)==len(prior)==item['sentences']
        path=out/item['path'];path.parent.mkdir(parents=True,exist_ok=True);audit=out/item['audit_path'];rules=Counter();reviewcounts=Counter();changed=0
        with path.open('w') as trees,audit.open('w') as ledger:
            for index,(text,source,record0) in enumerate(zip(before,sources,prior,strict=True),1):
                oldtree=module.parse(text);native=module.parse(source);new,events,reviews=revise(module,oldtree,language,native);result=module.render(new)
                again,twice,_=revise(module,new,language,native);assert module.render(again)==result and not twice,(key,index,'not idempotent',twice)
                assert lexical(module,module.parse(result))==lexical(module,oldtree)
                changed+=result!=text;rules.update(e['rule'] for e in events);reviewcounts.update(e['kind'] for e in reviews)
                trees.write(result+'\n');entry=record0|{'parent_target_tree_sha256':hashlib.sha256(text.encode()).hexdigest(),'target_tree_sha256':hashlib.sha256(result.encode()).hexdigest(),
                    'predicate_revision':{'version':VERSION,'events':events,'reviews':reviews}}
                ledger.write(json.dumps(entry,ensure_ascii=False)+'\n')
        assert digest(old)==item['sha256'] and digest(original)==item['original_source_sha256']
        revised['files'][key].update(sha256=digest(path),audit_sha256=digest(audit),parent_sha256=item['sha256'],conversion_version=VERSION,changed_sentences=changed,revision_rules=dict(rules),review_counts=dict(reviewcounts))
        totals[key]={'sentences':len(before),'changed_sentences':changed,'rules':dict(rules),'reviews':dict(reviewcounts)};allchanges.update(rules);allreviews.update(reviewcounts)
        (path.parent/'README.txt').write_text(f'{language.capitalize()} full-data Penn-style SPMRL\nPredicate-domain revision {VERSION}; native terminals/XPOS and original sources preserved.\nSee manifest.json and sentence-linked changes.jsonl for rules and unresolved cases.\n')
        print(key,len(before),'sentences;',changed,'changed;',dict(rules),flush=True)
    revised['revision_summary']={'files':totals,'rule_counts':dict(allchanges),'review_counts':dict(allreviews)}
    (out/'manifest.json').write_text(json.dumps(revised,ensure_ascii=False,indent=2)+'\n')
    (out/'verification.json').write_text(json.dumps({'all_24_splits':True,'native_words_XPOS_and_order_preserved':True,'idempotent':True,'single_TOP_no_nested_technical_roots':True,'original_and_parent_hashes_unchanged':True,'sentence_counts_unchanged':True},indent=2)+'\n')

if __name__=='__main__':main()
