"""Full Penn-style SPMRL, frozen predicted XPOS, canonical static non-binary BU."""
from pathlib import Path
from types import SimpleNamespace
import argparse, json, os, sys, traceback

from baseline.paths import ROOT,outside_repository,assets as load_assets,preparation_file,verify_runtime_source,upstream_paths
from pretrained_common import CONFIG,digest,read,write,seed_everything,source_signature,runtime_versions,parser_runtime

def commands(args, assets):
    code = assets['code']
    models = args.output / 'models'
    common = ['--lang', code, '--shorthand', code + '_spmrl', '--seed', '1111',
        '--device', args.device, '--save_dir', str(models), '--save_name', 'best.pt',
        '--transition_scheme', CONFIG['systems'][args.system], '--no_retag',
        '--tag_embedding_dim', '20', '--wordvec_pretrain_file', assets['pretrain']['path'],
        '--bert_model', assets['parser_transformer']['path'], '--bert_hidden_layers', '4',
        '--bert_finetune', '--use_peft', '--lora_rank', '64', '--lora_alpha', '128',
        '--lora_dropout', '0.1', '--lora_target_modules', 'query,value,output.dense,intermediate.dense',
        '--oracle_level', '0', '--oracle_frequency', '0', '--oracle_forced_errors', '0']
    if 'forward_charlm' in assets:
        common += ['--charlm_forward_file', assets['forward_charlm']['path'],
                   '--charlm_backward_file', assets['backward_charlm']['path']]
    train = common + ['--mode', 'train', '--train_file', str(args.pos / 'train.predicted.mrg'),
        '--eval_file', str(args.pos / 'dev.predicted.mrg'), '--epochs', str(1 if args.smoke else 10),
        '--epoch_size', '0', '--no_multistage', '--no_train_remove_duplicates', '--no_check_valid_states',
        '--hidden_size', '512', '--num_lstm_layers', '2', '--num_tree_lstm_layers', '1',
        '--delta_embedding_dim', '100', '--pattn_num_layers', '0', '--lattn_d_proj', '0',
        '--train_batch_size', '16', '--eval_batch_size', '16', '--loss', 'cross', '--optim', 'adamw',
        '--learning_rate', '.001', '--learning_weight_decay', '0', '--bert_learning_rate', '.02',
        '--checkpoint_save_name', str(models / 'checkpoint.pt')]
    predict = {split: common + ['--mode', 'predict', '--load_name', str(models / 'best.pt'),
        '--eval_batch_size', '16', '--eval_file', str(args.pos / (split + '.predicted.mrg')),
        '--predict_dir', str(args.output / 'predictions'), '--predict_file', split]
        for split in ('dev', 'test')}
    return train, predict


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--language',choices=CONFIG['spmrl']['languages'],required=True)
 p.add_argument('--work',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True)
 p.add_argument('--seed',type=int,default=1111);p.add_argument('--device',default='cuda:0')
 args=p.parse_args();lang=args.language;BASE=outside_repository(args.work);SHARED=args.upstream.expanduser().resolve();verify_runtime_source()
 preflight=read(preparation_file(BASE));assert preflight.get('seed',1111)==args.seed,'Prepared inputs use a different seed'
 assert preflight['dataset_version']=='0.4-predicate-domains-v1','Prepared inputs are not retained v0.4'
 assert lang in preflight['languages'],'Language preparation not complete'
 d=preflight['languages'][lang]
 for split,row in d['splits'].items():
  assert digest(BASE/'data/full'/lang/(split+'.mrg'))==row['gold_sha256']
  assert digest(BASE/'inputs'/lang/(split+'.predicted.mrg'))==row['predicted_mrg_sha256']
 assert digest(SHARED/'models/pos'/lang/str(args.seed)/'best.pt')==d['pos_checkpoint_sha256']
 assert digest(SHARED/'models/tokenize'/lang/str(args.seed)/'tokenizer.pt')==d['tokenizer_checkpoint_sha256']
 assets=load_assets(SHARED,lang)
 for name,resource in assets.items():
  if isinstance(resource,dict) and 'path' in resource:
   assert Path(resource['path']).exists(),(lang,name)
   if 'sha256' in resource:assert digest(resource['path'])==resource['sha256']
 output=BASE/'saved_models'/lang/str(args.seed)
 settings=dict(language=lang,seed=args.seed,epochs=10,epoch_size=0,system='BOTTOM_UP',oracle='static',dataset_version=preflight['dataset_version'],inputs=d,training=CONFIG['training'],representations=CONFIG['representations'],source=source_signature(),driver_sha256=digest(__file__),runtime=runtime_versions(),assets=assets,upstream_training_repeated=False,learns_full_function_labels=True,selection='highest development jp-evalb base-category labeled F1, earliest tie; punctuation included',train_data='all harmonised full sentences, including previously unaligned ones',pos_policy='shared frozen pretrained tagger; unchanged cache when words match, inference for additional sentences')
 record=output/'run.json'
 if record.exists():
  old=read(record);assert old['settings']==settings,'Existing run has different settings'
  if old['status']=='complete':return
 for name in ('models','predictions'):(output/name).mkdir(parents=True,exist_ok=True)
 params=SimpleNamespace(system='bu',language=lang,data=BASE/'data/full'/lang,resources=SHARED/'resources',pos=BASE/'inputs'/lang,output=output,device=args.device,smoke=False)
 train,predict=commands(params,assets)
 for command in [train,*predict.values()]:command[command.index('--seed')+1]=str(args.seed)
 write(record,dict(status='running',settings=settings,commands=dict(train=train,predictions=predict)))
 import torch
 from stanza.models import constituency_parser
 from stanza.models.constituency import tree_reader
 from stanza.models.constituency.trainer import Trainer
 from score import score_trees
 try:
  if args.device.startswith('cuda') and not torch.cuda.is_available():raise RuntimeError('CUDA is not available')
  seed_everything(args.device,args.seed)
  with upstream_paths(SHARED),parser_runtime(output/'adapter-validation.json'):
   constituency_parser.main(train)
   saved=torch.load(output/'models/checkpoint.pt',map_location='cpu',weights_only=True)
   assert saved['epochs_trained']==10,'Incomplete pass budget'
   report=dict(epochs=saved['epochs_trained'],best_epoch=saved['best_epoch'],best_dev_f1=saved['best_f1'],train_sentences=d['splits']['train']['sentences'],tree_presentations=10*d['splits']['train']['sentences'])
   del saved
   results={}
   for split,command in predict.items():
    for suffix in ('pred','orig'):(output/f'predictions/{split}.{suffix}.mrg').unlink(missing_ok=True)
    constituency_parser.main(command)
    path=output/f'predictions/{split}.pred.mrg'
    predicted=tree_reader.read_tree_file(str(path))
    gold=tree_reader.read_tree_file(str(params.data/(split+'.mrg')))
    supplied=tree_reader.read_tree_file(str(params.pos/(split+'.predicted.mrg')))
    assert len(predicted)==len(gold)==d['splits'][split]['sentences']
    for g,s,t in zip(gold,predicted,supplied,strict=True):
     assert g.leaf_labels()==s.leaf_labels()
     assert [x.label for x in s.yield_preterminals()]==[x.label for x in t.yield_preterminals()]
    metrics,_,_=score_trees(gold,predicted)
    results[split]=dict(sentences=len(gold),metrics=metrics,condition='gold sentence/token boundaries; frozen predicted POS',prediction_sha256=digest(path))
    write(output/f'predictions/{split}.scores.json',results[split])
   restored=Trainer.load(str(output/'models/best.pt'),args={'device':args.device})
   assert restored.model.transition_scheme.name=='BOTTOM_UP' and restored.model.tag_embedding_dim==20
   report['checkpoint_restore']=True
  assert digest(SHARED/'models/pos'/lang/str(args.seed)/'best.pt')==d['pos_checkpoint_sha256']
  assert digest(SHARED/'models/tokenize'/lang/str(args.seed)/'tokenizer.pt')==d['tokenizer_checkpoint_sha256']
  write(record,dict(status='complete',settings=settings,training=report,results=results))
  print(json.dumps(dict(event='harmonised_parser_complete',language=lang,training=report,results=results)),flush=True)
 except BaseException as exc:
  write(record,dict(status='failed',settings=settings,error=repr(exc),traceback=traceback.format_exc()))
  raise

if __name__=='__main__':main()
