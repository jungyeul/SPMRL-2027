"""Run alt v2, original phrasal structure with shared phrase labels and frozen upstream caches."""
import argparse
from datetime import datetime,timezone
import gc,json,sys
from pathlib import Path
from types import SimpleNamespace
SOURCE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(SOURCE),str(SOURCE/'baseline'),str(SOURCE/'vendor/stanza'),str(Path(__file__).resolve().parent)]
ROOT=REV=SHARED=None
DEVICE='cuda:0'
def now():return datetime.now(timezone.utc).isoformat()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)

from revisions.label_only_runtime import preserve_root_reachability, POLICY as ROOT_POLICY

def parser(language):
    import torch
    from baseline.train import commands
    from pretrained_common import parser_runtime,digest,load_corpus,write as atomic_write
    from stanza.models import constituency_parser
    from stanza.models.constituency import tree_reader
    from stanza.models.constituency.trainer import Trainer
    from score import score_trees
    preparation=read(REV/'preparation.json')
    manifest=read(REV.parent/'manifest.json')
    if preparation['condition_version']!='shared-phrase-labels-v2' or manifest['version']!='shared-phrase-labels-v2':raise RuntimeError('alt v2 requires the validated shared-phrase-labels-v2 dataset')
    if digest(REV.parent/'manifest.json')!=preparation['source_manifest_sha256']:raise RuntimeError('alt v2 source manifest changed')
    preflight=read(REV/'preflight.json')
    if preflight['status']!='ready' or preflight['preparation_sha256']!=digest(REV/'preparation.json'):raise RuntimeError('alt v2 validation no longer matches the data')
    for split,item in preparation['languages'][language]['splits'].items():
        if digest(REV/'data/constituency'/language/(split+'.mrg'))!=item['model_input_sha256']:raise RuntimeError('alt v2 tree file changed after validation')
    data=REV/'data/constituency'/language;frozen=ROOT/'saved_models'/language/'1111/pos'
    tagged=REV/'inputs'/language;tagged.mkdir(parents=True,exist_ok=True)
    output=ROOT/'saved_models'/language/'1111/parser-alt-v2';output.mkdir(parents=True,exist_ok=True)
    for name in ('models','predictions'):(output/name).mkdir(exist_ok=True)
    ready=read(frozen/'ready.json')
    if ready['status']!='complete':raise RuntimeError('POS is not frozen/ready')
    for name,expected in ready['artifacts'].items():
        if digest(frozen/name)!=expected:raise RuntimeError('Frozen POS/cache changed')
    from revisions.prepare_revised_inputs import reattach
    input_record=reattach(ROOT,REV,language,dataset_version="shared-phrase-labels-v2")
    for split in ('train','dev','test'):
        if digest(ROOT/'data/constituency'/language/(split+'.mrg'))!=ready['settings']['data'][split]:
            raise RuntimeError('Frozen POS source data changed')
    assets=read(SHARED/'resources'/(language+'.json'))
    args=SimpleNamespace(language=language,system='bu',output=output,pos=tagged,device=DEVICE,smoke=False)
    train,predictions=commands(args,assets)
    assert train[train.index('--epochs')+1]=='10' and train[train.index('--epoch_size')+1]=='0'
    assert train[train.index('--transition_scheme')+1]=='BOTTOM_UP' and '--no_retag' in train
    settings={'condition_name':'alt v2','language':language,'system':'BOTTOM_UP','oracle':'static','seed':1111,'passes':10,
              'pos_ready_sha256':digest(frozen/'ready.json'),'data':{s:digest(data/(s+'.mrg')) for s in ('train','dev','test')},
              'dataset_version':'shared-phrase-labels-v2','input_projection':input_record,
              'source_manifest_sha256':digest(REV.parent/'manifest.json'),
              'converter_sha256':manifest['converter_sha256'],
              'source':'frozen native paired BU, 20-dimensional input POS embeddings',
              'preparation_sha256':digest(REV/'preparation.json'),
              'representations':'Same pretrained/LoRA protocol as full-data baseline',
              'train_command':train,'prediction_commands':predictions}
    settings['root_reachability_policy']={'name':ROOT_POLICY,'sha256':digest(SOURCE/'revisions/label_only_runtime.py')}
    if (output/'run.json').exists():
        previous=read(output/'run.json')
        if previous['settings']!=settings:raise RuntimeError('Existing alternative run has different settings')
        if previous['status']=='complete':return previous
    write(output/'run.json',{'status':'running','settings':settings})
    with parser_runtime(output/'adapter-validation.json'),preserve_root_reachability():
        constituency_parser.main(train)
        saved=torch.load(output/'models/checkpoint.pt',map_location='cpu',weights_only=True)
        if saved['epochs_trained']!=10:raise RuntimeError('Parser did not complete ten full passes')
        training={'epochs':saved['epochs_trained'],'best_epoch':saved['best_epoch'],
                  'best_dev_f1':saved['best_f1'],'train_sentences':read(REV/'preparation.json')['languages'][language]['splits']['train']['sentences']}
        training['tree_presentations']=10*training['train_sentences'];del saved
        results={}
        for split,command in predictions.items():
            for suffix in ('pred','orig'):(output/'predictions'/(split+'.'+suffix+'.mrg')).unlink(missing_ok=True)
            constituency_parser.main(command)
            predicted=tree_reader.read_tree_file(str(output/'predictions'/(split+'.pred.mrg')))
            gold=tree_reader.read_tree_file(str(data/(split+'.mrg')))
            supplied=tree_reader.read_tree_file(str(tagged/(split+'.predicted.mrg')))
            if len(predicted)!=len(gold) or len(supplied)!=len(gold):raise RuntimeError('Incomplete boundary-supplied prediction')
            for g,p,s in zip(gold,predicted,supplied,strict=True):
                if p.label!='TOP':raise RuntimeError('Prediction did not use the harmonised TOP root')
                if p.leaf_labels()!=g.leaf_labels() or [n.label for n in p.yield_preterminals()]!=[n.label for n in s.yield_preterminals()]:
                    raise RuntimeError('Parser changed supplied words/POS')
            results[split]=score_trees(gold,predicted)[0]
            write(output/'predictions'/(split+'.scores.json'),results[split])
        restored=Trainer.load(str(output/'models/best.pt'),args={'device':DEVICE})
        if restored.model.predicts_pos or restored.model.transition_scheme.name!='BOTTOM_UP' or restored.model.tag_embedding_dim!=20:
            raise RuntimeError('Wrong parser variant: expected canonical arity-specific paired BU')
        del restored
    validation=read(output/'adapter-validation.json')
    if not validation['nonzero_adapter_gradient'] or not validation['adapter_updated'] or validation['frozen_base_has_gradient']:
        raise RuntimeError('Invalid transformer adapter training')
    record={'status':'complete','settings':settings,'training':training,'results':results,
            'checkpoint_sha256':digest(output/'models/best.pt'),'adapter_checks':validation}
    write(output/'run.json',record)
    return record


def evaluate(language):
    import torch
    from pretrained_common import digest,parser_runtime
    from stanza.models.constituency import tree_reader
    from stanza.models.constituency.trainer import Trainer
    from spmrl_data import HEADER,read_passages,passage_input,write_predictions
    from score import score_files,evaluation_metadata
    upstream=ROOT/'saved_models'/language/'1111'
    run=upstream/'parser-alt-v2';out=run/'evaluation';out.mkdir(exist_ok=True)
    preparation=read(REV/'preparation.json')
    if preparation['condition_version']!='shared-phrase-labels-v2':raise RuntimeError('Wrong alt v2 evaluation target')
    if read(run/'run.json')['settings']['dataset_version']!='shared-phrase-labels-v2':raise RuntimeError('Wrong parser checkpoint condition')
    gold=REV/'data/full'/language/'test.conllup'
    if digest(gold)!=preparation['languages'][language]['splits']['test']['joint_sha256']:raise RuntimeError('alt v2 evaluation gold changed')
    references=list(read_passages(gold));assets=read(SHARED/'resources'/(language+'.json'))
    models=[upstream/'tokenize/tokenizer.pt',upstream/'pos/best.pt',run/'models/best.pt']
    frozen={str(p):digest(p) for p in models}
    parent_result=read(ROOT/'results/predicate-v1'/(language+'.json'))
    if parent_result['status']!='complete':raise RuntimeError('Wait for the shared raw input cache')
    cached=upstream/'parser-predicate-v1/evaluation/test.raw.conllup'
    cached_hash=digest(cached)
    for path in models[:2]:
        if parent_result['checkpoints'][str(path)]!=frozen[str(path)]:raise RuntimeError('Upstream checkpoints differ across conditions')
    texts={ident:passage_input(sentences)[0] for ident,sentences in references}
    docs=[];raw_tagged=[]
    for ident,sentences in read_passages(cached):
        text=texts[ident];current=[];last=0
        for sentence in sentences:
            spans=sentence.spans;words=sentence.words;tags=sentence.tags
            for word,(start,end) in zip(words,spans,strict=True):
                if not last<=start<end<=len(text) or text[start:end]!=word or text[last:start].strip():raise RuntimeError('Cached token offsets changed')
                last=end
            current.append(SimpleNamespace(words=[SimpleNamespace(text=w) for w in words],spans=spans,constituency=None))
            raw_tagged.append(list(zip(words,tags,strict=True)))
        if text[last:].strip() or not current:raise RuntimeError('Cached tokens did not preserve the passage')
        docs.append((ident,text,current))
    if [ident for ident,_,_ in docs]!=[ident for ident,_ in references]:raise RuntimeError('Raw passage coverage changed')
    raw_rows=raw_tagged
    goldtrees=tree_reader.read_tree_file(str(REV/'data/constituency'/language/'test.mrg'))
    supplied=tree_reader.read_tree_file(str(REV/'inputs'/language/'test.predicted.mrg'))
    reference=tree_reader.read_tree_file(str(run/'predictions/test.pred.mrg'))
    goldpos=[[(pt.children[0].label,pt.label) for pt in tree.yield_preterminals()] for tree in goldtrees]
    outputs={'raw':docs,'reference':[],'goldpos':[]};offset=0
    for ident,sentences in references:
        text=passage_input(sentences)[0];rr=[];gg=[]
        for sentence in sentences:
            tree=reference[offset];g=goldtrees[offset];p=supplied[offset];offset+=1
            if g.leaf_labels()!=sentence.words or tree.leaf_labels()!=sentence.words:raise RuntimeError('Canonical neural and raw word forms differ')
            if [n.label for n in tree.yield_preterminals()]!=[n.label for n in p.yield_preterminals()]:raise RuntimeError('Boundary-supplied output POS was replaced')
            rr.append(SimpleNamespace(words=[SimpleNamespace(text=w) for w in sentence.words],spans=sentence.spans,constituency=tree))
            gg.append(SimpleNamespace(words=[SimpleNamespace(text=w) for w in sentence.words],spans=sentence.spans,constituency=None))
        outputs['reference'].append((ident,text,rr));outputs['goldpos'].append((ident,text,gg))
    if offset!=len(goldtrees):raise RuntimeError('Incomplete gold coverage')
    with parser_runtime(),preserve_root_reachability():
        trainer=Trainer.load(str(models[2]),args={'device':DEVICE,'wordvec_pretrain_file':assets['pretrain']['path'],
            'charlm_forward_file':assets.get('forward_charlm',{}).get('path'),
            'charlm_backward_file':assets.get('backward_charlm',{}).get('path')})
        model=trainer.model;model.eval()
        if model.predicts_pos or model.transition_scheme.name!='BOTTOM_UP':raise RuntimeError('Incorrect inference parser')
        for condition,rows in [('raw',raw_tagged),('goldpos',goldpos)]:
            order=sorted(range(len(rows)),key=lambda i:len(rows[i]),reverse=True)
            with torch.no_grad():parses=model.parse_tagged_words([rows[i] for i in order],16)
            trees=[None]*len(rows)
            for i,tree in zip(order,parses,strict=True):trees[i]=tree
            for sentence,tree,pairs in zip([s for _,_,ss in outputs[condition] for s in ss],trees,rows,strict=True):
                if tree.leaf_labels()!=[w for w,t in pairs] or [p.label for p in tree.yield_preterminals()]!=[t for w,t in pairs]:raise RuntimeError('Paired BU changed supplied terminals/POS')
                sentence.constituency=tree
        del trainer,model
    results={}
    for condition,documents in outputs.items():
        path=out/('test.'+condition+'.conllup')
        with path.open('w') as joint,path.with_suffix('.mrg').open('w') as trees:
            joint.write(HEADER+'\n')
            for ident,text,sentences in documents:write_predictions(joint,ident,text,[(s,s.spans) for s in sentences],1,trees)
        results[condition]=score_files(gold,path,path.with_suffix('.alignment.jsonl'))
        write(path.with_suffix('.scores.json'),results[condition])
    previous=read(run/'run.json')['results']['test']
    for measure,counts in previous.items():
        for name in ('gold','system','matched'):
            if results['reference'][measure][name]!=counts[name]:raise RuntimeError('Gold-boundary scores did not reproduce')
    if results['goldpos']['pos']['f1']!=1:raise RuntimeError('Gold POS diagnostic lost supplied tags')
    for p,expected in frozen.items():
        if digest(Path(p))!=expected:raise RuntimeError('Frozen final checkpoint changed')
    if digest(cached)!=cached_hash:raise RuntimeError('Shared raw cache changed')
    for measure in ('sentence','token','pos'):
        for name in ('gold','system','matched'):
            if results['raw'][measure][name]!=parent_result['results']['raw'][measure][name]:raise RuntimeError('Shared upstream raw scores changed')
    for name in ('gold','system','matched'):
        if results['reference']['pos'][name]!=parent_result['results']['reference']['pos'][name]:raise RuntimeError('Shared supplied-boundary POS changed')
    result={'condition_name':'alt v2','status':'complete','language':language,'seed':1111,'parser_passes':10,
            'device':DEVICE,'fresh_upstream_training':False,'upstream_models_reused':True,'new_pos_inference':False,'raw_tag_cache_sha256':cached_hash,'evaluators':evaluation_metadata(),
            'results':results,'checkpoints':frozen,'raw_passages':len(docs),
            'raw_predicted_sentences':len(raw_rows),'gold_sentences':len(goldtrees),
            'all_text_preserved':True,'completed_utc':now()}
    result['dataset_version']='shared-phrase-labels-v2'
    result['preparation_sha256']=digest(REV/'preparation.json')
    result['source_manifest_sha256']=digest(REV.parent/'manifest.json')
    result['root_reachability_policy']={'name':ROOT_POLICY,'sha256':digest(SOURCE/'revisions/label_only_runtime.py')}
    write(ROOT/'results/alt-v2'/(language+'.json'),result)
    return result



def main():
    global ROOT,REV,SHARED,DEVICE
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True,help='Upstream study with data/constituency and saved_models/LANGUAGE/1111/{tokenize,pos}')
    p.add_argument('--revision',type=Path,required=True,help='Validated shared-phrase-labels-v2 pipeline directory')
    p.add_argument('--upstream',type=Path,required=True,help='Pinned shared resource bundle with assets/ and resources/')
    p.add_argument('--language',required=True,choices=('basque','french','german','hebrew','hungarian','korean','polish','swedish'))
    p.add_argument('--stage',choices=('parser','evaluate'),required=True);p.add_argument('--device',default='cuda:0')
    a=p.parse_args();ROOT=a.work.expanduser().resolve();REV=a.revision.expanduser().resolve();SHARED=a.upstream.expanduser().resolve();DEVICE=a.device
    from baseline.paths import verify_runtime_source,upstream_paths,outside_repository
    from pretrained_common import seed_everything
    outside_repository(ROOT/'saved_models');outside_repository(REV);verify_runtime_source();seed_everything(DEVICE,1111)
    with upstream_paths(SHARED):result={'parser':parser,'evaluate':evaluate}[a.stage](a.language)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
