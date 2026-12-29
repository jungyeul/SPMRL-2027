"""Harmonise phrase labels while preserving every original SPMRL tree edge.

Native annotation layers that are not phrase categories (SYN_*, ESPEC, V0,
Polish form/function layers, Swedish PSEUDO) are retained with their names.
No structural conversion function from harmonise_ptb is called.
"""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,shutil
from harmonise_ptb import Node,parse,render,preterminal,atoms,CATEGORIES,CORE,ROOTS,TRANSPARENT,shared_function,typed_coordination

VERSION='label-only-original-structure-v1'
LANGUAGES=('basque','french','german','hebrew','hungarian','korean','polish','swedish')
MWE={'NC':'NML','NPP':'NML','PRO':'NP','PROREL':'WHNP','ADV':'ADVP','ADVWH':'WHADVP','ADJ':'ADJP','ADJWH':'WHADJP','P':'PP','P+D':'PP','P+PRO':'PP','V':'VP','VINF':'VP','VPP':'VP','VPR':'VP','VS':'VP','CC':'CONJP','CS':'SBAR','I':'INTJ'}

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fingerprint(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def topology(n):return [1] if preterminal(n) else [len(n.children),*[topology(c) for c in n.children]]
def lexical(n):
    if preterminal(n):return [(atoms(n.label)[0],n.children[0])]
    return [pair for c in n.children for pair in lexical(c)]
def annotation_layer(language,base,node):
    if language=='hebrew' and base.startswith('SYN_'):return True
    if base in TRANSPARENT.get(language,set()):return True
    if language=='swedish' and base=='PSEUDO':return True
    if language=='korean' and base=='MODP':
        return all(preterminal(c) and atoms(c.label)[0].split('+')[0].startswith('mm') for c in node.children)
    return False

def harmonise_labels(source,language):
    changes,reviews=Counter(),Counter()
    def visit(n,outer=False):
        b,function=atoms(n.label)
        if preterminal(n):
            if b=='-NONE-':raise ValueError('A null terminal requires an explicit upstream policy; none are expected in these splits')
            changes['preterminal_metadata_separated']+=int(n.label!=b)
            return Node(b,n.children[:],b)
        children=[visit(c) for c in n.children]
        if outer:
            category='TOP';role=''
        else:
            role=shared_function(language,function,changes,reviews)
            if annotation_layer(language,b,n):
                category=b;reviews['native_annotation_layer_retained:'+b]+=1
            elif language=='french' and b.endswith('+'):
                category=MWE.get(b[:-1],'X')
            else:category=CATEGORIES[language].get(b,b if b in CORE else 'X')
            if language=='korean' and b=='IP' and all(preterminal(c) and atoms(c.label)[0].split('+')[0] in {'maj','mag'} for c in n.children):category='ADVP'
        out=Node(category+('-'+role if role else ''),children,b)
        # This helper classifies the category only; it does not regroup children.
        if not outer:out=typed_coordination(out,language,changes,reviews)
        changes['label:'+b+' -> '+out.label]+=1
        return out
    target=visit(source,True)
    bare=preterminal(source)
    if bare:
        target=Node('TOP',[target],'TOP')
        changes['technical_TOP_added_to_bare_preterminal']+=1
    preserved=target.children[0] if bare else target
    assert topology(source)==topology(preserved),'Original topology changed'
    assert lexical(source)==lexical(target),'Native words or XPOS changed'
    assert topology(parse(render(target)))==topology(target),'Serialisation changed topology'
    return target,changes,reviews

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--reference-manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();source=a.source.resolve();out=a.output.resolve();repo=Path(__file__).resolve().parent
    if out.exists():p.error('Use a new output directory; existing datasets are immutable')
    if out.is_relative_to(source) or source.is_relative_to(out) or out.is_relative_to(repo):p.error('Data output must be outside the originals and the reproduction repository')
    original=json.loads(a.reference_manifest.read_text());out.mkdir(parents=True)
    manifest={'version':VERSION,'bundle_version':'spmrl-original-structure-harmonised-labels-full-v1','languages':list(LANGUAGES),'regime':'full only','language_versions':{l:VERSION for l in LANGUAGES},'files':{},'topology':'Every original node, edge, ordered daughter, unary layer and punctuation attachment is retained. The existing phrasal outermost node is renamed TOP. Bare preterminal entries alone receive a technical TOP wrapper to preserve lexical XPOS; all original nodes and edges remain.','xpos':'Native innermost lexical XPOS, including atomic Korean combinations; inline features and incoming lexical-edge decorations are separated.','functions':'Known native function suffixes are renamed using the established mappings; no dependency-derived or particle-derived functions are added.','annotation_layers':'Source-specific non-phrasal annotation layers retain their native base labels; they are neither dropped nor treated as lexical preterminals.','upstream_training_required':False,'originals_unchanged':True}
    for language in LANGUAGES:
        for split in ('train','dev','test'):
            reference=original['files'][language+'/'+split];src=source/reference['original_source'];before=digest(src)
            assert before==reference['original_source_sha256'],src
            folder=out/'data'/language;folder.mkdir(parents=True,exist_ok=True)
            target=folder/(split+'.mrg');audit=folder/(split+'.changes.jsonl');count=0;tokens=0;nodes=0;maximum=0;unary=0;labelcounts=Counter();reviewcounts=Counter()
            with target.open('w') as trees,audit.open('w') as records:
                for line in src.read_text(encoding='utf-8-sig').splitlines():
                    if not line.strip():continue
                    native=parse(line);converted,changes,reviews=harmonise_labels(native,language);text=render(converted);count+=1;tokens+=len(lexical(native));stack=[native]
                    while stack:
                        n=stack.pop();nodes+=1
                        if not preterminal(n):maximum=max(maximum,len(n.children));unary+=len(n.children)==1;stack.extend(n.children)
                    trees.write(text+'\n');labelcounts.update(changes);reviewcounts.update(reviews)
                    record={'sentence':count,'source_tree_sha256':hashlib.sha256(line.strip().encode()).hexdigest(),'target_tree_sha256':hashlib.sha256(text.encode()).hexdigest(),'topology_sha256':fingerprint(topology(native)),'native_word_xpos_sha256':fingerprint(lexical(native)),'original_linguistic_topology_preserved':True,'exact_topology_preserved':not preterminal(native),'technical_root_added':preterminal(native),'native_word_xpos_preserved':True,'label_changes':sum(v for k,v in changes.items() if k.startswith('label:') and k.split(' -> ')[0][6:]!=k.split(' -> ')[1])}
                    records.write(json.dumps(record,ensure_ascii=False)+'\n')
            assert count==reference['sentences'];assert digest(src)==before
            manifest['files'][language+'/'+split]={'path':str(target.relative_to(out)),'audit_path':str(audit.relative_to(out)),'sentences':count,'tokens':tokens,'source_nodes_excluding_word_leaves':nodes,'technical_roots_added':labelcounts['technical_TOP_added_to_bare_preterminal'],'nodes_excluding_word_leaves':nodes+labelcounts['technical_TOP_added_to_bare_preterminal'],'unary_internal_nodes':unary,'max_arity':maximum,'sha256':digest(target),'audit_sha256':digest(audit),'source_release_split':reference['source_release_split'],'original_source':reference['original_source'],'original_source_sha256':before,'label_operations':dict(labelcounts),'retained_layers_and_unmapped_functions':dict(reviewcounts)}
            print(language,split,count,'sentences; topology preserved; max arity',maximum,flush=True)
    manifest['totals']={s:sum(x['sentences'] for k,x in manifest['files'].items() if k.endswith('/'+s)) for s in ('train','dev','test')};manifest['totals']['all_records']=sum(manifest['totals'].values());assert manifest['totals']['all_records']==136644
    manifest['totals']['technical_TOP_wrappers']=sum(x['technical_roots_added'] for x in manifest['files'].values())
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    code=out/'code';(code/'v0.3').mkdir(parents=True)
    shutil.copyfile(Path(__file__),code/'label_only.py');shutil.copyfile(repo/'harmonise_ptb.py',code/'harmonise_ptb.py');shutil.copyfile(repo/'harmonise_ptb.py',code/'v0.3/harmonise_ptb.py')
    (out/'verification.json').write_text(json.dumps({'all_24_splits':True,'all_original_linguistic_topologies_preserved':True,'exact_topologies_preserved':136644-manifest['totals']['technical_TOP_wrappers'],'native_words_and_xpos_preserved':True,'originals_unchanged':True,'removed_nodes':0,'new_linguistic_constituents':0,'new_technical_TOP_nodes':manifest['totals']['technical_TOP_wrappers'],'dependency_or_particle_role_inference':False},indent=2)+'\n')
    (out/'README.txt').write_text('Alternative SPMRL full data with original structure and harmonised phrase labels\n'+VERSION+'\n\nAll 136,644 original trees retain their linguistic topology, unary layers, daughter order, and punctuation attachment. An existing phrasal outermost node is renamed TOP. Bare German preterminal entries alone receive a technical TOP wrapper (1,007 train, 270 dev, 118 test), keeping their lexical XPOS unchanged. All original nodes, daughter relations, and punctuation attachments remain. Hebrew SYN layers, Polish form/function layers, Hungarian intermediate layers, Basque ESPEC, determiner-only Korean MODP, and Swedish PSEUDO remain with native annotation-layer names. Genuine phrase categories and supported incoming function suffixes use the established mappings. XPOS remains the native innermost lexical tag; Korean combinations remain atomic. No VP expansion, clause insertion, subject lifting, coordination regrouping, node omission, or dependency/particle-derived role assignment is performed. Original source files and the structurally harmonised version remain unchanged.\n\nFull train/dev/test splits only. Hebrew and Swedish use the largest supplied 5,000-sentence training splits. The manifest records every source/output hash and the training arity inventory. Parallel ledgers verify sentence-level topology and native word/XPOS identity. Frozen upstream tokenizer/POS models and cached tags can be reused; only the alternative parser is trained.\n')

if __name__=='__main__':main()
