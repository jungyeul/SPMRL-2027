"""Prepare full harmonised targets with the same frozen upstream POS policy."""
from pathlib import Path
from collections import defaultdict,Counter
import argparse,shutil
from baseline.paths import ROOT,outside_repository,read,assets,upstream_paths,verify_runtime_source
from pretrained_common import LANGUAGES,digest,write,predict_pos,runtime_versions

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--data',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True)
 p.add_argument('--work',type=Path,required=True);p.add_argument('--languages',nargs='+',choices=LANGUAGES,default=list(LANGUAGES))
 p.add_argument('--seed',type=int,default=1111)
 args=p.parse_args();data=args.data.expanduser().resolve();up=args.upstream.expanduser().resolve();work=outside_repository(args.work)
 if work.exists():p.error('Work directory already exists; choose a new external directory')
 if work.is_relative_to(data) or data.is_relative_to(work):p.error('Work and source data must be separate')
 verify_runtime_source();manifest=read(data/'manifest.json')
 if manifest['version']!='0.3-paper-aligned-review-candidate':p.error('Reported baseline requires harmonised release v0.3')
 import torch
 from stanza.models.constituency import tree_reader
 from stanza.models.constituency.transition_sequence import build_sequence
 from stanza.models.constituency.parse_transitions import TransitionScheme,Reduce
 from stanza.models.pos.trainer import Trainer as POSTrainer
 from stanza.models.common.pretrain import Pretrain
 torch.set_num_threads(2);work.mkdir(parents=True)
 report=dict(status='preparing',dataset_version=manifest['version'],seed=args.seed,parser_passes=10,epoch_size=0,upstream_training_repeated=False,runtime=runtime_versions(),languages={})
 for language in args.languages:
  pos=up/'models/pos'/language/str(args.seed);tokenize=up/'models/tokenize'/language/str(args.seed)/'tokenizer.pt'
  ready=read(pos/'ready.json')
  if ready['settings']['seed']!=args.seed:raise ValueError('Upstream POS seed differs from the declared condition')
  d=dict(pos_checkpoint_sha256=digest(pos/'best.pt'),tokenizer_checkpoint_sha256=digest(tokenize),splits={})
  model=pretrain=None;a=assets(up,language)
  for split in ('train','dev','test'):
   release_split=split if language+'/'+split in manifest['files'] else 'train5k'
   r=manifest['files'][language+'/'+release_split];source=data/language/Path(r['target']).name
   if digest(source)!=r['target_sha256']:raise ValueError('Changed release file: '+str(source))
   gold=work/'data/full'/language/(split+'.mrg');gold.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,gold)
   trees=tree_reader.read_tree_file(str(gold));cache=defaultdict(set)
   cachepath=up/'inputs/gold-boundaries'/language/(split+'.predicted.jsonl')
   for row in cachepath.read_text().splitlines():
    import json
    row=json.loads(row);cache[tuple(w for w,t in row['tokens'])].add(tuple(t for w,t in row['tokens']))
   labels=[];missing=[]
   for i,t in enumerate(trees):
    options=cache.get(tuple(t.leaf_labels()),set())
    labels.append(list(next(iter(options))) if len(options)==1 else None)
    if labels[-1] is None:missing.append(i)
   if missing:
    if model is None:
     pretrain=Pretrain(a['pretrain']['path'])
     with upstream_paths(up):model=POSTrainer(model_file=str(pos/'best.pt'),pretrain=pretrain,args={'device':'cpu'},device='cpu')
     model.model.eval()
     for parameter in model.model.parameters():parameter.requires_grad_(False)
    predicted=predict_pos(model,[[(w,'_') for w in trees[i].leaf_labels()] for i in missing],pretrain)
    for i,tags in zip(missing,predicted,strict=True):labels[i]=tags
   dest=work/'inputs'/language;dest.mkdir(parents=True,exist_ok=True);actions=Counter();maxarity=0;tokens=0
   import json
   with (dest/(split+'.predicted.mrg')).open('w') as out,(dest/(split+'.predicted.jsonl')).open('w') as rows:
    for i,(tree,tags) in enumerate(zip(trees,labels,strict=True),1):
     tagged=tree.replace_tags(tags);assert tagged.leaf_labels()==tree.leaf_labels()
     for action in build_sequence(tagged,TransitionScheme.BOTTOM_UP):
      if isinstance(action,Reduce):actions[str(action)]+=1;maxarity=max(maxarity,action.arity)
     tokens+=len(tags);out.write(str(tagged)+'\n');rows.write(json.dumps(dict(id=f'{language}-{split}-{i:05d}',tokens=list(zip(tree.leaf_labels(),tags))),ensure_ascii=False)+'\n')
   d['splits'][split]=dict(sentences=len(trees),tokens=tokens,gold_sha256=digest(gold),release_sha256=r['target_sha256'],source_release_split=release_split,cached_pos_reused_sentences=len(trees)-len(missing),new_frozen_pos_predictions=len(missing),predicted_mrg_sha256=digest(dest/(split+'.predicted.mrg')),predicted_jsonl_sha256=digest(dest/(split+'.predicted.jsonl')),max_arity=maxarity,unique_reduce_actions=len(actions))
   print(language,split,len(trees),'sentences;',len(missing),'fresh frozen-POS predictions',flush=True)
  report['languages'][language]=d;write(work/'preparation.json',report)
  del model,pretrain
 report['status']='ready';write(work/'preparation.json',report)

if __name__=='__main__':main()
