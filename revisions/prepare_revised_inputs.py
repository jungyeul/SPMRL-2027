"""Reuse frozen predicted tags on revised phrase trees, without POS inference."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import shutil

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def reattach(work,revision,language,dataset_version="0.4-predicate-domains-v1"):
    from stanza.models.constituency import tree_reader
    from stanza.models.constituency.parse_transitions import TransitionScheme,Reduce
    from stanza.models.constituency.transition_sequence import build_sequence
    work,revision=Path(work),Path(revision)
    frozen=work/'saved_models'/language/'1111/pos';ready=json.loads((frozen/'ready.json').read_text())
    if ready['status']!='complete' or ready['settings']['seed']!=1111:raise ValueError('POS model is not frozen and ready')
    for filename,expected in ready['artifacts'].items():
        if digest(frozen/filename)!=expected:raise ValueError('Frozen POS/cache hash changed: '+filename)
    out=revision/'inputs'/language;out.mkdir(parents=True,exist_ok=True)
    report={'language':language,'seed':1111,'reused_pos_model_sha256':digest(frozen/'best.pt'),
        'new_pos_updates':0,'new_pos_inference':0,'dataset_version':dataset_version,'splits':{}}
    for split in ('train','dev','test'):
        old=work/'data/constituency'/language/(split+'.mrg');new=revision/'data/constituency'/language/(split+'.mrg')
        if digest(old)!=ready['settings']['data'][split]:raise ValueError('POS source supervision changed')
        oldtrees=tree_reader.read_tree_file(str(old));trees=tree_reader.read_tree_file(str(new))
        predicted=tree_reader.read_tree_file(str(frozen/(split+'.predicted.mrg')))
        if not len(oldtrees)==len(trees)==len(predicted):raise ValueError('Frozen cache sentence count changed')
        actions=Counter();maximum=0;tokens=0
        temporary=out/(split+'.predicted.mrg.tmp')
        with temporary.open('w') as stream:
            for previous,target,tagged in zip(oldtrees,trees,predicted,strict=True):
                oldpairs=[(p.children[0].label,p.label) for p in previous.yield_preterminals()]
                pairs=[(p.children[0].label,p.label) for p in target.yield_preterminals()]
                if oldpairs!=pairs or tagged.leaf_labels()!=target.leaf_labels():raise ValueError('Phrase revision changed word/POS supervision')
                tags=[p.label for p in tagged.yield_preterminals()];result=target.replace_tags(tags)
                if [p.label for p in result.yield_preterminals()]!=tags:raise ValueError('Frozen predicted tags changed')
                stream.write(str(result)+'\n');tokens+=len(tags)
                for action in build_sequence(result,TransitionScheme.BOTTOM_UP):
                    if isinstance(action,Reduce):maximum=max(maximum,action.arity);actions[str(action)]+=1
        temporary.replace(out/(split+'.predicted.mrg'))
        shutil.copyfile(frozen/(split+'.predicted.jsonl'),out/(split+'.predicted.jsonl'))
        report['splits'][split]={'sentences':len(trees),'tokens':tokens,'max_arity':maximum,'unique_reduce_actions':len(actions),
            'gold_sha256':digest(new),'frozen_pos_source_gold_sha256':digest(old),
            'frozen_tag_cache_sha256':digest(frozen/(split+'.predicted.jsonl')),
            'tagged_revision_sha256':digest(out/(split+'.predicted.mrg'))}
    (out/'projection.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True);p.add_argument('--revision',type=Path,required=True);p.add_argument('--language',required=True)
    a=p.parse_args();print(json.dumps(reattach(a.work,a.revision,a.language),indent=2))
