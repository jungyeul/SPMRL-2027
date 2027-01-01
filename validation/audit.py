"""Read-only, version-pinned structural audits of English PTB and SPMRL v0.4."""
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from pathlib import Path
import argparse,csv,gzip,hashlib,json,re,sys
from .trees import Index,Node,parse_many,overt,sha,word,ROOTS
from .checks import (RULES,STATUSES,Candidate,profile_sets,intrinsic_candidates,
                    dependency_candidates,english_candidates,assess,verbal,SOURCE_NONVERBAL)

REPO=Path(__file__).resolve().parents[1]
VERSION='penn-principles-audit-1'
LANGUAGES=('basque','french','german','hebrew','hungarian','korean','polish','swedish')

def indices(path):
 for root in parse_many(Path(path).read_text(encoding='utf-8-sig')):
  root=overt(root)
  if root is not None:yield Index(root)
def key(words):return hashlib.sha256(json.dumps(words,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def read_conll(path):
 sentences=[];rows=[]
 for line in Path(path).read_text(encoding='utf-8-sig').splitlines()+['']:
  if not line.strip():
   if rows:
    if [r[0] for r in rows]!=[str(i+1) for i in range(len(rows))]:raise ValueError('Nonsequential native gold dependency IDs')
    sentences.append(rows);rows=[]
  elif not line.startswith('#'):
   row=line.split('\t')
   if len(row)!=10:raise ValueError('Expected native ten-column gold dependencies')
   rows.append(row)
 return sentences

def align_keys(a,b):
 if len(a)==len(b) and a==b:return dict(enumerate(range(len(b)))),set(),set(),'identical_sentence_order'
 matching={}
 counts_a=Counter(a);counts_b=Counter(b)
 for block in SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
  for offset in range(block.size):
   i,j=block.a+offset,block.b+offset
   # Do not silently disambiguate repeated yields after source splits differ.
   if counts_a[a[i]]==counts_b[b[j]]==1:matching[i]=j
 return matching,set(range(len(a)))-set(matching),set(range(len(b)))-set(matching.values()),'monotonic_exact_unique_yields'

class Collector:
 def __init__(self):
  self.rules={r:{'counts':Counter(),'reasons':Counter(),'evidence':Counter(),'flag_examples':[]} for r in RULES}
 def add(self,c,status,reason,split,sentence):
  assert status in STATUSES
  r=self.rules[c.rule];r['counts'][status]+=1;r['reasons'][status+':'+reason]+=1;r['evidence'][c.evidence]+=1
  if status=='flagged' and len(r['flag_examples'])<5:r['flag_examples'].append({'split':split,'sentence':sentence,'span':list(c.span),'governor':c.governor,'role':c.role,'source_relation':c.relation,'reason':reason})
 def merge(self,other):
  for rule,row in other.rules.items():
   dest=self.rules[rule]
   for field in ('counts','reasons','evidence'):dest[field].update(row[field])
   dest['flag_examples']=(dest['flag_examples']+row['flag_examples'])[:5]
 def result(self):
  result={}
  for rule,row in self.rules.items():
   counts={s:row['counts'][s] for s in STATUSES};total=sum(counts.values());assessed=counts['conforming']+counts['flagged']
   result[rule]={'description':RULES[rule],'candidates':total,'automatically_assessed':assessed,**counts,
                 'assessed_percent':round(100*assessed/total,4) if total else None,
                 'flagged_percent_of_assessed':round(100*counts['flagged']/assessed,4) if assessed else None,
                 'reasons':dict(sorted(row['reasons'].items())),'evidence':dict(sorted(row['evidence'].items())),'flag_examples':row['flag_examples']}
   assert total==result[rule]['candidates']
  return result

def add_predicate_candidates(candidates,source,rows,p):
 """Use native PRD dependency evidence where phrase functions are unavailable."""
 known={c.span for c in candidates if c.rule=='nonverbal_predication'}
 for edge in dependency_candidates(source,rows,p):
  if edge.role!='PRD' or edge.dependent is None:continue
  leaf=source.leaves[edge.dependent]
  if leaf.components&(p['verbs']-p['adjectival']):continue
  choices=[n for n in leaf.ancestors() if n.base in SOURCE_NONVERBAL and (edge.governor is None or not n.start<=edge.governor<n.end)]
  span=choices[-1].span if choices else leaf.span
  if span not in known:
   candidates.append(Candidate('nonverbal_predication',span,edge.dependent,edge.governor,'PRD','native_gold_dependency',edge.relation));known.add(span)


def audit_pair(source,target,p,rows=None,english=False):
 if source.words!=target.words:raise ValueError('Source and target overt terminals differ')
 if source.tags!=target.tags:raise ValueError('Native XPOS changed')
 candidates=intrinsic_candidates(source,target,p)
 if english:candidates+=english_candidates(source)
 elif rows is not None:
  assert source.words==tuple(word(r[1]) for r in rows)
  candidates+=dependency_candidates(source,rows,p);add_predicate_candidates(candidates,source,rows,p)
 return [(c,*assess(c,source,target,p)) for c in candidates]


def audit_split(language,split,source_path,target_path,p,conll_path=None,english=False,detail=None):
 source_hash,target_hash=sha(source_path),sha(target_path)
 aligned={};native_rows=None;unmatched_native=set();alignment={}
 if not english:
  native_rows=read_conll(conll_path);source_keys=[key(t.words) for t in indices(source_path)];dep_keys=[key(tuple(word(r[1]) for r in rows)) for rows in native_rows]
  aligned,unmatched_trees,unmatched_native,method=align_keys(source_keys,dep_keys)
  alignment={'method':method,'source_trees':len(source_keys),'native_dependency_sentences':len(native_rows),'aligned':len(aligned),'unaligned_source_trees':len(unmatched_trees),'unaligned_dependency_sentences':len(unmatched_native),'unmatched_source_ordinals_1based':[i+1 for i in sorted(unmatched_trees)[:20]],'unmatched_dependency_ordinals_1based':[i+1 for i in sorted(unmatched_native)[:20]],'native_dependency_sha256':sha(conll_path)}
 collector=Collector();n=0;tokens=0;source_nodes=target_nodes=matched_nodes=changed_shapes=0;root_errors=Counter();category_inventory=Counter();source_predicates=0
 sources=indices(source_path);targets=indices(target_path)
 from itertools import zip_longest
 for i,pair in enumerate(zip_longest(sources,targets),1):
  source,target=pair
  if source is None or target is None:raise ValueError('Source/target sentence counts differ')
  if not english:
   if target.root.label!='TOP':root_errors['outer_root_not_TOP']+=1
   root_errors['nested_technical_roots']+=sum(n.base in ROOTS for n in target.nodes if n is not target.root and not n.preterminal)
  rows=native_rows[aligned[i-1]] if native_rows is not None and i-1 in aligned else None
  records=audit_pair(source,target,p,rows,english)
  for c,status,reason in records:
   collector.add(c,status,reason,split,i)
   if detail is not None and status in {'flagged','unresolved'}:
    detail.write(json.dumps({'language':language,'split':split,'sentence':i,'rule':c.rule,'status':status,'reason':reason,'span':c.span,'governor':c.governor,'role':c.role,'evidence':c.evidence,'source_relation':c.relation},ensure_ascii=False)+'\n')
  a,b=source.brackets(),target.brackets();source_nodes+=sum(a.values());target_nodes+=sum(b.values());matched_nodes+=sum((a&b).values());changed_shapes+=a!=b
  category_inventory.update(node.base for node in target.nodes if not node.preterminal)
  n+=1;tokens+=len(target.leaves)
 # Keep all native role edges in the inventory, even if a sentence cannot align.
 for j in sorted(unmatched_native):
  for row in native_rows[j]:
   relation=row[7];role=p['relations'].get(relation)
   if role is None and relation.startswith(('VAN-','ELL-')):role=p['relations'].get(relation.rsplit('-',1)[-1])
   if role:
    c=Candidate('surface_subject' if role=='SBJ' else 'complement_domain',(0,0),role=role,evidence='unaligned_native_gold_dependency',relation=relation)
    collector.add(c,'unresolved','native_dependency_sentence_unaligned',split,None)
 if sha(source_path)!=source_hash or sha(target_path)!=target_hash:raise RuntimeError('Input tree file changed during audit')
 if conll_path is not None and sha(conll_path)!=alignment['native_dependency_sha256']:raise RuntimeError('Native dependency file changed during audit')
 row={'sentences':n,'tokens':tokens,'source_sha256':source_hash,'target_sha256':target_hash,'checks':collector.result(),
      'root_errors':{k:v for k,v in root_errors.items() if v},'category_inventory':dict(sorted(category_inventory.items())),
      'structure_change':{'source_internal_nodes':source_nodes,'target_internal_nodes':target_nodes,'matched_unlabelled_spans_with_multiplicity':matched_nodes,'changed_tree_shapes':changed_shapes,'unlabelled_bracket_f1':2*matched_nodes/(source_nodes+target_nodes) if source_nodes+target_nodes else 1.0},
      'source_evidence_alignment':alignment}
 if not english and row['root_errors']:raise ValueError('Technical root invariants failed')
 return row,collector


def reference_identity(english_paths,manifest):
 report=json.loads(Path(manifest).read_text())
 if report['catalogue_id']!='LDC2015T13':raise ValueError('Reference release identity differs')
 for split,path in english_paths.items():
  if sha(path)!=report['splits'][split]['normalized_sha256']:raise ValueError('English reference view checksum differs')
 return report


def write_reports(report,destination):
 destination.mkdir(parents=True,exist_ok=True)
 (destination/(report['language']+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 title='English PTB reference' if report['language']=='english' else report['language'].capitalize()
 lines=['# '+title+' structural audit','','This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.','','| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |','|---|---:|---:|---:|---:|---:|---:|---:|']
 for rule,row in report['checks'].items():
  percent='—' if row['assessed_percent'] is None else f"{row['assessed_percent']:.2f}"
  lines.append('| '+RULES[rule]+' | '+' | '.join(str(row[k]) for k in ('candidates','automatically_assessed','conforming','flagged','exception','unresolved'))+' | '+percent+' |')
 lines+=['','Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.','','## Corpus and evidence coverage','',f"Audited {report['sentences']:,} sentences and {report['tokens']:,} overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.",'']
 for split,row in report['splits'].items():
  a=row['source_evidence_alignment']
  if a:lines.append(f"- {split}: {a['aligned']:,}/{a['source_trees']:,} original trees aligned exactly with native dependencies; {a['unaligned_source_trees']:,} tree sentences and {a['unaligned_dependency_sentences']:,} dependency sentences lack an unambiguous exact match.")
 lines+=['','## Flag and uncertainty reasons','']
 for rule,row in report['checks'].items():
  reasons=[(k,v) for k,v in row['reasons'].items() if not k.startswith('conforming:')]
  if reasons:
   lines+=['### '+RULES[rule],'','| Classification and reason | Instances |','|---|---:|']
   lines+=['| `'+k+'` | '+str(v)+' |' for k,v in sorted(reasons,key=lambda x:(-x[1],x[0]))]
   lines+=['']
 lines+=['## Interpretation','','Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.','','This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.','']
 (destination/(report['language']+'.md')).write_text('\n'.join(lines))


def summary(reports,destination,metadata):
 entries=[]
 for report in reports:
  for rule,row in report['checks'].items():entries.append({'language':report['language'],'construction':rule,**{k:row[k] for k in ('candidates','automatically_assessed','conforming','flagged','exception','unresolved','assessed_percent')}})
 with (destination/'summary.csv').open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(entries[0]));writer.writeheader();writer.writerows(entries)
 (destination/'manifest.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
 lines=['# Penn-style structural audit','','All eight treebanks are pinned to `0.4-predicate-domains-v1`. English PTB supplies a separately checked reference. The checks do not import the converter, learn acceptance thresholds from converted trees, or change the data.','','| Language | Sentences | Verbal projection flags | Subject flags | Complement flags | Clause flags | Coordination flags | Nonverbal predicate flags |','|---|---:|---:|---:|---:|---:|---:|---:|']
 for r in reports:lines.append('| ['+r['language'].capitalize()+']('+r['language']+'.md) | '+str(r['sentences'])+' | '+' | '.join(str(r['checks'][k]['flagged']) for k in RULES)+' |')
 lines+=['','These are counts of review candidates, not errors or parser scores. Consult the per-language tables for denominators, assessed coverage, exceptions and unresolved cases. A language with fewer candidates or less source evidence can have fewer flags without being more consistent.','','See [the protocol and commands](../README.md), [machine-readable counts](summary.csv), and [input/source identities](manifest.json).','']
 (destination/'summary.md').write_text('\n'.join(lines))


def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--original',type=Path,required=True);ap.add_argument('--harmonised',type=Path,required=True)
 for split in ('train','dev','test'):ap.add_argument('--english-'+split,type=Path,required=True)
 ap.add_argument('--english-manifest',type=Path,required=True,help='reference.json produced from the separately obtained PTB Revised release')
 ap.add_argument('--reports',type=Path,required=True);ap.add_argument('--details',type=Path,help='Optional external gzip JSONL of flags/unresolved locations, without words')
 ap.add_argument('--control-limit',type=int,default=100)
 args=ap.parse_args();original=args.original.resolve();data=args.harmonised.resolve();destination=args.reports.resolve()
 for parent in (original,data,args.english_train.resolve().parent,args.english_dev.resolve().parent,args.english_test.resolve().parent):
  if destination==parent or destination.is_relative_to(parent):raise ValueError('Reports must be separate from input corpora')
 if args.details and args.details.resolve().is_relative_to(REPO):raise ValueError('Detailed candidate logs belong outside the repository')
 config_path=REPO/'validation/profiles.json';config=json.loads(config_path.read_text());release=json.loads((REPO/'configs/predicate-domains-v1.json').read_text())
 assert config['version']==VERSION and config['target_release']==release['version']=='0.4-predicate-domains-v1'
 protected_results={str(p.relative_to(REPO)):sha(p) for p in (REPO/'results').glob('*') if p.is_file()}
 source_identity={str(p.relative_to(REPO)):sha(p) for p in sorted((REPO/'validation').glob('*.py'))};source_identity['validation/profiles.json']=sha(config_path)
 english_paths={s:getattr(args,'english_'+s).resolve() for s in ('train','dev','test')}
 for language in LANGUAGES:
  with gzip.open(REPO/'docs/data-patches/patches'/(language+'.json.gz'),'rt') as f:patch=json.load(f)
  assert patch['dataset_version']==release['version']
  for item in patch['splits']:
   if sha(original/item['source'])!=item['source_sha256'] or sha(data/item['target'])!=release['files'][language+'/'+item['split']]['sha256']:raise ValueError('Input is not the pinned original/v0.4 target: '+language+'/'+item['split'])
 identity=reference_identity(english_paths,args.english_manifest.resolve())
 from .controls import calibrate
 controls=calibrate(english_paths['train'],profile_sets(config['profiles']['english']),args.control_limit)
 detail=None
 if args.details:args.details.parent.mkdir(parents=True,exist_ok=True);detail=gzip.open(args.details,'wt',encoding='utf-8')
 reports=[]
 try:
  for language in ('english',)+LANGUAGES:
   p=profile_sets(config['profiles'][language]);total=Collector();splits={};inputs={}
   patch=None
   if language!='english':
    with gzip.open(REPO/'docs/data-patches/patches'/(language+'.json.gz'),'rt') as f:patch=json.load(f)
    assert patch['dataset_version']==release['version']
   for split in ('train','dev','test'):
    conll=None
    if language=='english':source=target=english_paths[split]
    else:
     item=next(r for r in patch['splits'] if r['split']==split);source=original/item['source'];target=data/item['target'];expected=release['files'][language+'/'+split]
     if sha(source)!=item['source_sha256'] or sha(target)!=expected['sha256']:raise ValueError('Source or v0.4 target checksum differs: '+language+'/'+split)
     conll=source.parent.parent.parent/'conll'/source.parent.name/(source.name.replace('.ptb','.conll'))
     assert conll.is_file(),str(conll)
    row,collector=audit_split(language,split,source,target,p,conll,language=='english',detail);splits[split]=row;total.merge(collector)
    if language!='english':assert row['sentences']==expected['sentences']
    inputs[split]={'source_file':source.name,'source_sha256':row['source_sha256'],'target_sha256':row['target_sha256']}
    print(json.dumps({'language':language,'split':split,'sentences':row['sentences'],'flags':{k:v['flagged'] for k,v in row['checks'].items()}},ensure_ascii=False),flush=True)
   report={'protocol':VERSION,'language':language,'target_release':release['version'] if language!='english' else 'Penn Treebank Revised (LDC2015T13), overt-terminal reference','sentences':sum(x['sentences'] for x in splits.values()),'tokens':sum(x['tokens'] for x in splits.values()),'profile_note':p['evidence_note'],'checks':total.result(),'splits':splits,'input_files':inputs,'audit_source_sha256':source_identity}
   if language=='english':report['reference_identity']={k:v for k,v in identity.items() if k!='source_files'};report['controlled_perturbations']=controls
   write_reports(report,destination);reports.append(report)
 finally:
  if detail:detail.close()
 assert protected_results=={str(p.relative_to(REPO)):sha(p) for p in (REPO/'results').glob('*') if p.is_file()},'Existing parsing results changed'
 for rel,h in source_identity.items():assert sha(REPO/rel)==h,'Audit implementation changed during the run'
 metadata={'protocol':VERSION,'target_release':release['version'],'languages':list(LANGUAGES),'english_reference':identity,'controlled_perturbations':controls,'audit_source_sha256':source_identity,'existing_parsing_results_sha256':protected_results,'existing_parsing_results_unchanged':True,'all_input_hashes_preserved':True,'report_policy':'No lexical sentences, trees, model weights, server paths or operational records are included.'}
 summary(reports,destination,metadata)
 print(json.dumps({'status':'complete','languages':8,'spmrl_sentences':sum(r['sentences'] for r in reports if r['language']!='english'),'english_sentences':reports[0]['sentences'],'datasets_and_parsing_results_unchanged':True}),flush=True)

if __name__=='__main__':main()
