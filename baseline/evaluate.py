"""Evaluate selected harmonised word/POS BU checkpoints; performs no training."""
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime,timezone
import argparse,gc,json,sys,traceback,unicodedata

from baseline.paths import ROOT,outside_repository,assets as load_assets,preparation_file,verify_runtime_source,upstream_paths
from pretrained_common import read,write,digest,source_signature,runtime_versions,parser_runtime,seed_everything
from stanza.models.constituency import tree_reader
from stanza.models.constituency.trainer import Trainer
from spmrl_data import HEADER,read_passages,passage_input,tree_brackets,write_predictions
from score import score_files,evaluation_metadata
import torch

def canonical(word):
 return unicodedata.normalize('NFC',{'-LRB-':'(','-RRB-':')','-LSB-':'[','-RSB-':']','-LCB-':'{','-RCB-':'}'}.get(word,word))

def skeleton(words,spans):
 return SimpleNamespace(words=[SimpleNamespace(text=w) for w in words],spans=spans,constituency=None)


def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--language',required=True)
 ap.add_argument('--work',type=Path,required=True);ap.add_argument('--upstream',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
 ap.add_argument('--seed',type=int,default=1111);ap.add_argument('--device',default='cuda:0')
 args=ap.parse_args();language=args.language;BASE=outside_repository(args.work);SHARED=args.upstream.expanduser().resolve()
 output=outside_repository(args.output)/language;output.mkdir(parents=True,exist_ok=True)
 run=BASE/'saved_models'/language/str(args.seed);trained=read(run/'run.json')
 assert trained['status']=='complete' and trained['training']['epochs']==10
 assert trained['settings']['system']=='BOTTOM_UP' and trained['settings']['seed']==args.seed
 verify_runtime_source(trained)
 assert trained['settings']['runtime']==runtime_versions()
 prepared=read(preparation_file(BASE))
 assert prepared['dataset_version']=='0.4-predicate-domains-v1','Prepared inputs are not retained v0.4'
 assert trained['settings']['dataset_version']==prepared['dataset_version'],'Checkpoint uses a different annotation target'
 preflight=prepared['languages'][language]
 frozen={str(p):digest(p) for p in [run/'models/best.pt',SHARED/'models/pos'/language/str(args.seed)/'best.pt',SHARED/'models/tokenize'/language/str(args.seed)/'tokenizer.pt']}
 assert frozen[str(SHARED/'models/pos'/language/str(args.seed)/'best.pt')]==preflight['pos_checkpoint_sha256']
 assert frozen[str(SHARED/'models/tokenize'/language/str(args.seed)/'tokenizer.pt')]==preflight['tokenizer_checkpoint_sha256']
 settings=dict(language=language,seed=args.seed,parser_passes=10,new_training_updates=0,dataset_version=trained['settings']['dataset_version'],checkpoint_hashes=frozen,driver_sha256=digest(__file__),runtime=runtime_versions(),conditions=['raw','reference','goldpos'],function_labels='retained in parser; suffixes normalized only in phrase scoring',evaluator=evaluation_metadata())
 statepath=output/'run.json'
 if statepath.exists() and read(statepath).get('status')=='complete':
  assert read(statepath)['settings']==settings
  print('REUSED_COMPLETE_EVALUATION',language,flush=True);return
 write(statepath,dict(status='running',settings=settings))
 torch.set_num_threads(3);seed_everything(args.device,args.seed)
 if args.device.startswith('cuda') and not torch.cuda.is_available():raise RuntimeError('CUDA is not available')
 try:
  original=list(read_passages(SHARED/'data/full'/language/'test.conllup'))
  target=BASE/'data/full'/language/'test.mrg'
  assert digest(target)==preflight['splits']['test']['gold_sha256']
  goldtrees=tree_reader.read_tree_file(str(target));offset=0;surface_spellings=[]
  gold=output/'test.gold.conllup'
  with gold.open('w') as out:
   out.write(HEADER+'\n')
   for ident,refs in original:
    out.write('# newdoc id = '+ident+'\n')
    for sentence in refs:
     tree=goldtrees[offset];offset+=1
     assert [canonical(w) for w in tree.leaf_labels()]==sentence.words
     surface_spellings.extend({'sentence':sentence.ident,'native':a,'surface':c} for a,c in zip(tree.leaf_labels(),sentence.words,strict=True) if a!=c)
     out.write('# sent_id = '+sentence.ident+'\n# text = '+sentence.text+'\n')
     for row,brackets,pt in zip(sentence.rows,tree_brackets(tree),tree.yield_preterminals(),strict=True):
      fields=row[:];fields[4]=pt.label;fields[10],fields[11]=brackets
      out.write('\t'.join(fields)+'\n')
     out.write('\n')
  assert offset==len(goldtrees)==preflight['splits']['test']['sentences']
  refs=list(read_passages(gold))
  reference_predictions=tree_reader.read_tree_file(str(run/'predictions/test.pred.mrg'))
  tagged=tree_reader.read_tree_file(str(BASE/'inputs'/language/'test.predicted.mrg'))
  assert len(reference_predictions)==len(tagged)==len(goldtrees)
  documents={};gold_docs=[];ref_docs=[];gold_words=[];offset=0
  for ident,sentences in refs:
   text=passage_input(sentences)[0];gs=[];rs=[]
   for sentence in sentences:
    g=skeleton(sentence.words,sentence.spans);r=skeleton(sentence.words,sentence.spans)
    pred=reference_predictions[offset];supplied=tagged[offset];offset+=1
    assert [canonical(w) for w in pred.leaf_labels()]==sentence.words
    assert [p.label for p in pred.yield_preterminals()]==[p.label for p in supplied.yield_preterminals()]
    r.constituency=pred.replace_words(sentence.words);gs.append(g);rs.append(r);gold_words.append(list(zip(goldtrees[offset-1].leaf_labels(),sentence.tags,strict=True)))
   gold_docs.append((ident,text,gs));ref_docs.append((ident,text,rs))
  documents['reference']=ref_docs;documents['goldpos']=gold_docs
  boundaries=[json.loads(x) for x in (SHARED/'boundaries/predicted'/language/'test.jsonl').read_text().splitlines()]
  raw_tags=[json.loads(x) for x in (SHARED/'inputs/predicted-boundaries'/language/'test.predicted.jsonl').read_text().splitlines()]
  assert len(boundaries)==len(refs)
  raw_docs=[];raw_words=[];offset=0
  for (ident,sentences),passage in zip(refs,boundaries,strict=True):
   text=passage_input(sentences)[0]
   assert passage['id']==ident and passage['text']==text
   ss=[];last=0
   for sentence in passage['sentences']:
    words=[t['text'] for t in sentence['tokens']];spans=[(t['start_char'],t['end_char']) for t in sentence['tokens']]
    row=raw_tags[offset];offset+=1
    assert row['id']==sentence['id'] and row['passage_id']==ident
    assert [w for w,t in row['tokens']]==words and [tuple(x) for x in row['spans']]==spans
    for word,(start,end) in zip(words,spans,strict=True):
     assert last<=start<end<=len(text) and text[start:end]==word and not text[last:start].strip();last=end
    ss.append(skeleton(words,spans));raw_words.append([tuple(x) for x in row['tokens']])
   assert not text[last:].strip();raw_docs.append((ident,text,ss))
  assert offset==len(raw_tags);documents['raw']=raw_docs
  print(json.dumps(dict(stage='inputs_validated',language=language,gold_sentences=len(gold_words),raw_sentences=len(raw_words),passages=len(refs))),flush=True)
  assets=load_assets(SHARED,language)
  with upstream_paths(SHARED),parser_runtime():
   trainer=Trainer.load(str(run/'models/best.pt'),args={'device':args.device,'wordvec_pretrain_file':assets['pretrain']['path'],'charlm_forward_file':assets.get('forward_charlm',{}).get('path'),'charlm_backward_file':assets.get('backward_charlm',{}).get('path')})
   model=trainer.model;model.eval()
   assert model.transition_scheme.name=='BOTTOM_UP' and not model.predicts_pos and model.tag_embedding_dim==20
   for condition,words in [('raw',raw_words),('goldpos',gold_words)]:
    print(json.dumps(dict(stage='parsing',condition=condition,language=language,sentences=len(words))),flush=True)
    order=sorted(range(len(words)),key=lambda i:len(words[i]),reverse=True)
    with torch.no_grad():parses=model.parse_tagged_words([words[i] for i in order],16)
    assert len(parses)==len(words);trees=[None]*len(words)
    for index,tree in zip(order,parses,strict=True):trees[index]=tree
    for sentence,tree,pairs in zip([s for _,_,ss in documents[condition] for s in ss],trees,words,strict=True):
     assert tree.leaf_labels()==[w for w,t in pairs]
     assert [p.label for p in tree.yield_preterminals()]==[t for w,t in pairs]
     assert [canonical(w) for w in tree.leaf_labels()]==[w.text for w in sentence.words]
     sentence.constituency=tree.replace_words([w.text for w in sentence.words])
   del trainer,model
  gc.collect();torch.cuda.empty_cache()
  results={};predictions={}
  for condition in ('raw','reference','goldpos'):
   path=output/('test.'+condition+'.conllup');mrg=path.with_suffix('.mrg')
   with path.open('w') as joint,mrg.open('w') as treeout:
    joint.write(HEADER+'\n')
    for ident,text,sentences in documents[condition]:write_predictions(joint,ident,text,[(s,s.spans) for s in sentences],1,treeout)
   results[condition]=score_files(gold,path,path.with_suffix('.alignment.jsonl'))
   write(path.with_suffix('.scores.json'),results[condition]);predictions[condition]=dict(joint_sha256=digest(path),tree_sha256=digest(mrg))
  expected=trained['results']['test']['metrics']
  for measure in expected:
   for count in ('gold','system','matched'):assert results['reference'][measure][count]==expected[measure][count],(language,measure,count)
  assert results['goldpos']['pos']['f1']==1
  for path,sha in frozen.items():assert digest(path)==sha
  write(statepath,dict(status='complete',settings=settings,results=results,predictions=predictions,gold_sha256=digest(gold),all_checkpoints_unchanged=True,completed_utc=datetime.now(timezone.utc).isoformat(),reference_score_reproduced=True,surface_spelling_correspondences=surface_spellings))
  print(json.dumps(dict(status='complete',language=language,results={c:{m:100*x['f1'] for m,x in v.items()} for c,v in results.items()})),flush=True)
 except BaseException as exc:
  write(statepath,dict(status='failed',settings=settings,error=repr(exc),traceback=traceback.format_exc()));raise

if __name__=='__main__':main()
