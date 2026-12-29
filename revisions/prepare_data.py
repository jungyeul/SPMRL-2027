"""Prepare retained revised full-data sentences for end-to-end parsing.

The source bundle is immutable. PTB display escapes and canonical Unicode are
resolved in the experiment copies so all neural stages see the same surfaces.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import unicodedata

HEADER='# global.columns = ID FORM LEMMA UPOS XPOS FEATS HEAD DEPREL DEPS MISC CONST:OPEN CONST:CLOSE'
BRACKETS=dict(zip(('-LRB-','-RRB-','-LSB-','-RSB-','-LCB-','-RCB-'),'()[]{}'))
BRACKET_PATTERN=re.compile('|'.join(map(re.escape,BRACKETS)))
ATTACH_LEFT=set('.,!?;:%)]}»…。！？、')
ATTACH_RIGHT=set('([{«')
LANGUAGES=('basque','french','german','hebrew','hungarian','korean','polish','swedish')


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(word):return unicodedata.normalize('NFC',BRACKET_PATTERN.sub(lambda m:BRACKETS[m[0]],word))


def records(path):
    comments,rows={},[]
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('# '):
            key,sep,value=line[2:].partition(' = ')
            if sep:comments[key]=value
        elif line:
            row=line.split('\t')
            if len(row)!=12:raise ValueError('Expected aligned twelve-column source')
            rows.append(row)
        elif rows:
            yield comments,rows;comments,rows={},[]
    if rows:yield comments,rows


def detokenize(words):
    parts=[];spans=[];at=0;previous=''
    for word in words:
        if parts and word not in ATTACH_LEFT and previous not in ATTACH_RIGHT:
            parts.append(' ');at+=1
        start=at;parts.append(word);at+=len(word);spans.append((start,at));previous=word
    return ''.join(parts),spans


def bracket_rows(module,tree):
    rows=[];pending=[]
    def visit(node):
        pending.append('('+node.label)
        if module.preterminal(node):
            rows.append([' '.join(pending),0,node.label,node.children[0]])
            pending.clear()
        else:
            for child in node.children:visit(child)
        rows[-1][1]+=1
    visit(tree)
    return [(a,')'*b,t,w) for a,b,t,w in rows]


def render(module,node):
    if module.preterminal(node):
        word=node.children[0].replace('(','-LRB-').replace(')','-RRB-')
        return '('+node.label+' '+word+')'
    return '('+node.label+' '+' '.join(render(module,c) for c in node.children)+')'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('bundle','aligned','output'):ap.add_argument('--'+name,type=Path,required=True)
    args=ap.parse_args();bundle=args.bundle.resolve();out=args.output.resolve()
    if out.exists():raise ValueError('Choose a fresh preparation output')
    spec=importlib.util.spec_from_file_location('conversion_parser',bundle/'code/v0.3/harmonise_ptb.py')
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    sys.dont_write_bytecode=True;spec.loader.exec_module(module)
    source_manifest=json.loads((bundle/'manifest.json').read_text())
    report={'dataset':source_manifest['bundle_version'],'source_manifest_sha256':digest(bundle/'manifest.json'),
            'language_versions':source_manifest['language_versions'],'seed':1111,'parser_passes':10,
            'upstream_training_repeated':False,'passage_size':10,'languages':{},
            'surface_policy':'Reversible PTB aliases and NFC in experiment copies; source trees unchanged.',
            'dependency_policy':'Retain aligned source dependency columns where available; four previously unaligned training sentences retained with unavailable fields.'}
    out.mkdir(parents=True)
    for language in LANGUAGES:
        details={'splits':{},'surface_aliases':Counter(),'alias_examples':[]}
        for split in ('train','dev','test'):
            item=source_manifest['files'][language+'/'+split]
            source=bundle/item['path'];assert digest(source)==item['sha256']
            oldsplit=item['source_release_split']
            oldfile=args.aligned/language/(oldsplit+'.conllup')
            aligned={int(cm['sent_id'].rsplit('-',1)[1]):(cm,rows) for cm,rows in records(oldfile)}
            oldhash=digest(oldfile)
            native=[line for line in source.read_text().splitlines() if line.strip()]
            assert len(native)==item['sentences']
            current=[];alias=0;missing=[];tokens=0
            for index,line in enumerate(native,1):
                tree=module.parse(line)
                def convert(node):
                    nonlocal alias
                    if module.preterminal(node):
                        old=node.children[0];new=canonical(old)
                        if new!=old:
                            alias+=1;details['surface_aliases'][old+' -> '+new]+=1
                            if len(details['alias_examples'])<100:details['alias_examples'].append({'split':split,'sentence':index,'native':old,'surface':new})
                        node.children=[new]
                        if any(c.isspace() for c in new):raise ValueError('Whitespace inside a terminal')
                    else:
                        for child in node.children:convert(child)
                convert(tree)
                lexical=bracket_rows(module,tree);words=[r[3] for r in lexical]
                text,spans=detokenize(words)
                previous=aligned.get(index)
                if previous:
                    cm,oldrows=previous
                    if [canonical(row[1]) for row in oldrows]!=words:
                        raise ValueError(f'Incorrect original-sentence alignment: {language}/{split}/{index}')
                    if unicodedata.normalize('NFC',cm['text'])!=text:
                        raise ValueError(f'Detokenization policy changed: {language}/{split}/{index}')
                else:
                    missing.append(index);oldrows=None
                current.append((tree,lexical,text,spans,oldrows))
                tokens+=len(words)
            modeldir=out/'data/constituency'/language;modeldir.mkdir(parents=True,exist_ok=True)
            gold=out/'data/full'/language;gold.mkdir(parents=True,exist_ok=True)
            prepared=out/'prepared'/language;prepared.mkdir(parents=True,exist_ok=True)
            modelpath=modeldir/(split+'.mrg')
            modelpath.write_text(''.join(render(module,t)+'\n' for t,_,_,_,_ in current))
            maxsent=max(len(row[2]) for row in current)
            with (gold/(split+'.conllup')).open('w') as joint,(prepared/(split+'.raw.txt')).open('w') as raw,(prepared/(split+'.toklabels')).open('w') as labelout:
                joint.write(HEADER+'\n')
                for begin in range(0,len(current),10):
                    batch=current[begin:begin+10]
                    docid=f'{language}-{split}-reconstructed-{begin//10+1:05d}'
                    texts=[r[2] for r in batch];passage=' '.join(texts);labels=['0']*len(passage)
                    joint.write('# newdoc id = '+docid+'\n');offset=0
                    for j,(tree,lexical,text,spans,oldrows) in enumerate(batch,begin+1):
                        joint.write(f'# sent_id = {language}-{split}-{j:05d}\n# text = {text}\n')
                        for i,((opens,closes,tag,word),(start,end)) in enumerate(zip(lexical,spans,strict=True),1):
                            fields=oldrows[i-1][:10] if oldrows else [str(i),word,'_','_',tag,'_','_','_','_','_']
                            fields[0]=str(i);fields[1]=word;fields[4]=tag
                            extra=[v for v in fields[9].split('|') if v!='_' and not v.startswith(('StartChar=','EndChar=','SpaceAfter='))]
                            extra=[f'StartChar={offset+start}',f'EndChar={offset+end}']+extra
                            if i<len(spans) and end==spans[i][0]:extra.append('SpaceAfter=No')
                            fields[9]='|'.join(extra)
                            joint.write('\t'.join(fields+[opens,closes])+'\n')
                            labels[offset+end-1]='2' if i==len(spans) else '1'
                        joint.write('\n');offset+=len(text)+1
                    raw.write(passage+'\n\n');labelout.write(''.join(labels)+'\n\n')
            details['splits'][split]={'sentences':len(current),'tokens':tokens,'release_sha256':item['sha256'],
                'model_input_sha256':digest(modelpath),'joint_sha256':digest(gold/(split+'.conllup')),
                'raw_sha256':digest(prepared/(split+'.raw.txt')),'labels_sha256':digest(prepared/(split+'.toklabels')),
                'aligned_source_sha256':oldhash,'surface_alias_occurrences':alias,'restored_without_dependencies':missing,
                'longest_sentence_characters':maxsent,'reconstructed_passages':(len(current)+9)//10}
            assert digest(source)==item['sha256'] and digest(oldfile)==oldhash
            print(language,split,len(current),'sentences; missing dependency counterparts',missing,flush=True)
        details['surface_aliases']=dict(details['surface_aliases']);report['languages'][language]=details
    totals={s:sum(x['splits'][s]['sentences'] for x in report['languages'].values()) for s in ('train','dev','test')}
    assert totals=={'train':110542,'dev':12115,'test':13987}
    report['totals']=totals;report['status']='ready'
    (out/'preparation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
