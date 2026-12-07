"""Shared phrase labels over original SPMRL phrasal attachments.

Source annotation layers are projected out with ordered child promotion.
Every remaining nonterminal has a declared Penn-style base category.
Only redundant, function-compatible, same-category unary nodes are merged.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse, hashlib, json, re, shutil
from harmonise_ptb import Node, parse, render, preterminal, atoms, CATEGORIES, CORE, FUNCTIONS, TRANSPARENT, typed_coordination
from label_only import lexical, MWE, LANGUAGES

VERSION = 'shared-phrase-labels-v2'
BUNDLE = 'spmrl-original-phrase-structure-shared-labels-full-v2-20261205'
TECHNICAL = {'TOP','ROOT','VROOT','SPMRLROOT'}
SHARED_FUNCTIONS = {f for lang in FUNCTIONS.values() for f in lang.values()} | {'TPC'}
PRIMARY_SOURCES = {
    'hebrew': 'HEBREW_SPMRL/doc/README.orig',
    'basque': 'BASQUE_SPMRL/doc/README.Basque.orig',
    'hungarian': 'HUNGARIAN_SPMRL/doc/README_Hungarian.orig.rtf',
    'polish': 'https://link.springer.com/article/10.1007/s10579-020-09511-7',
    'swedish': 'https://jnivre.github.io/files/talbanken05/index.html',
}
MWE = dict(MWE, DET='QP', ET='X')

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def base(n):
    return n.label.split('-',1)[0]

def functions(label):
    return tuple(label.split('-')[1:])

def compatible(a,b):
    return not a or not b or set(a)<=set(b) or set(b)<=set(a)

def combine(a,b):
    assert compatible(a,b)
    return a if set(b)<=set(a) else b

def label(category, role):
    return category + ('-'+'-'.join(role) if role else '')

def native_role(language, raw, reviews):
    raw=re.sub(r'-?\d+$','',raw).split(':',1)[0]
    out=[]
    for item in raw.split(','):
        if not item:continue
        value=FUNCTIONS[language].get(item,item if item in SHARED_FUNCTIONS else None)
        if value and value not in out:out.append(value)
        elif value is None and item not in {'ROOT','HD','NK','PNC','PUNCT','--'}:
            reviews['unmapped_source_function:'+item]+=1
    return tuple(out)

def punct(n):
    return preterminal(n) and (n.label in {
        'PUNC','PUNCT','PUNT','PONCT','interp','MAD','MID','PAD',
        'sf','sp','sl','sr','su','.',',',':','-LRB-','-RRB-','BEREIZ','$.','$,'
    } or n.label.startswith('yy'))

def category_from_group(children, language):
    payload=[c for c in children if not punct(c)]
    phrasal=[c for c in payload if not preterminal(c)]
    if len(payload)==1 and phrasal:return base(phrasal[0])
    tags=[c.label for c in payload if preterminal(c)]
    if language=='hebrew':
        if set(tags)&{'VB','VB_TOINFINITIVE','BN','BNT','COP','MD','EX'}:return 'VP'
        if phrasal and len({base(c) for c in phrasal})==1:
            cat=base(phrasal[0])
            if cat in {'NP','ADJP','PP','ADVP','VP','S','SBAR','QP'}:return cat
        if tags and all(t in {'NN','NNP','NNT','NN_S_PP','PRP','S_PRN'} for t in tags):return 'NP'
        if tags and all(t in {'JJ','JJT'} for t in tags):return 'ADJP'
        if tags and tags[0] in {'IN','PREPOSITION'}:return 'PP'
        if tags and all(t in {'RB','RBR','ADVERB'} for t in tags):return 'ADVP'
        if tags and all(t in {'CD','CDT','DT','DTT'} for t in tags):return 'QP'
    return 'X'

def harmonise(source, language):
    changes,reviews,mappings=Counter(),Counter(),Counter()
    removed=[];expected={};serial=0;offset=0

    def stamp(n):
        nonlocal serial,offset
        serial+=1;n._id=serial;start=offset
        if preterminal(n):offset+=1
        else:
            for c in n.children:stamp(c)
        n._span=(start,offset)
    stamp(source)

    def drop(n,children,role,reason):
        changes[reason]+=1
        removed.append({'source_label':n.label,'span':list(n._span),'reason':reason,
                        'mapped_functions':list(role),'arity':len(n.children)})
        mappings[(atoms(n.label)[0],'<promote children>')]+=1
        return children

    def visit(n):
        b,raw=atoms(n.label)
        if preterminal(n):
            if b=='-NONE-':raise ValueError('Null terminals are outside this overt-terminal condition')
            out=Node(b,n.children[:],b);out._span=n._span;out._origins=set()
            return [out]
        children=[c for child in n.children for c in visit(child)]
        role=native_role(language,raw,reviews)
        if b.upper() in TECHNICAL:
            return drop(n,children,(),'technical_root_normalised')
        if language=='hebrew' and b.startswith('SYN_'):
            return drop(n,children,role,'syntactic_pos_layer_removed')
        if b in TRANSPARENT.get(language,set()):
            return drop(n,children,role,'source_form_or_function_layer_removed')
        if language=='hebrew' and b.startswith('yy'):
            if not all(punct(c) for c in children):
                raise ValueError('Unclassified non-punctuation content in '+b)
            return drop(n,children,role,'punctuation_annotation_layer_removed')
        if language=='korean' and b=='MODP':
            words=[p for c in children for p in terminals(c) if not punct(p)]
            if words and words[-1].label.split('+')[0].startswith('mm'):
                return drop(n,children,role,'determiner_function_layer_removed')

        if language=='french' and b.endswith('+'):
            if b[:-1] not in MWE:raise ValueError('Undeclared French multiword category: '+b)
            category=MWE[b[:-1]]
        elif language=='french' and b=='CLS':
            category='NP'  # Existing subject-clitic group, including l'on.
        elif language=='hebrew' and b=='ADVO':
            category='ADVP'
        elif language=='hebrew' and b=='PREDP':
            category=category_from_group(children,language)
            if category=='X':reviews['predicative_category_unresolved']+=1
        elif language=='hungarian' and b=='PA':
            category='ADVP'  # Attested PA -> PA0 -> R (adverbial participle).
        elif language=='swedish' and b=='PSEUDO':
            category='S' if any(not preterminal(c) and base(c) in {'S','SQ','SINV','SBAR','SBARQ'} for c in children) else 'FRAG'
        elif language=='korean' and b=='MODP':
            payload=[c for c in children if not punct(c) and not (preterminal(c) and c.label.split('+')[0]=='maj')]
            category='VP' if payload and all(not preterminal(c) and base(c)=='VP' for c in payload) else 'ADJP'
        else:
            if b not in CATEGORIES[language] and b not in CORE:
                raise ValueError('Undeclared internal source category: '+language+'/'+b)
            category=CATEGORIES[language].get(b,b)
        if language=='korean' and b=='IP' and all(preterminal(c) and c.label.split('+')[0] in {'maj','mag'} for c in children):
            category='ADVP'
        assert category in CORE,(language,b,category)
        out=Node(label(category,role),children,b)
        out=typed_coordination(out,language,changes,reviews)
        assert base(out) in CORE
        out._origins={n._id};out._span=n._span
        expected[n._id]=n._span
        mappings[(b,base(out))]+=1
        if base(out)=='X':reviews['declared_residual_category:'+b]+=1
        return [out]

    payload=visit(source)
    target=Node('TOP',payload,'single_technical_root')
    target._origins=set();target._span=(0,offset)
    # A removed layer's functions can be retained on an identical surviving
    # phrase span, without assigning a head function to a larger phrase.
    byspan=defaultdict(list)
    def index(n):
        if preterminal(n):return
        if n is not target:byspan[n._span].append(n)
        for c in n.children:index(c)
    index(target)
    for item in removed:
        incoming=tuple(item['mapped_functions'])
        if not incoming:continue
        candidates=byspan[tuple(item['span'])]
        if candidates:
            node=candidates[-1];old=functions(node.label)
            if compatible(old,incoming):
                node.label=label(base(node),combine(old,incoming))
                item['function_destination']='identical surviving phrase span'
                changes['removed_layer_function_preserved_on_same_span']+=1
                continue
        item['function_destination']='source audit only'
        changes['removed_layer_function_retained_in_audit']+=1

    def collapse(n):
        if preterminal(n):return n
        n.children=[collapse(c) for c in n.children]
        while n is not target and len(n.children)==1 and not preterminal(n.children[0]) and base(n)==base(n.children[0]):
            child=n.children[0];a,b=functions(n.label),functions(child.label)
            if not compatible(a,b):
                reviews['same_category_unary_with_distinct_functions:'+n.label+'>'+child.label]+=1
                break
            n.label=label(base(n),combine(a,b));n._origins|=child._origins;n.children=child.children
            changes['redundant_same_category_unary_collapsed']+=1
        return n
    target=collapse(target)

    seen={};unaries=0;inventory=Counter()
    def check(n,at=0):
        nonlocal unaries
        start=at
        if preterminal(n):
            assert n.label!='-NONE-'
            return at+1
        assert n is target or base(n) in CORE
        assert n is target or base(n) not in TECHNICAL
        for c in n.children:at=check(c,at)
        assert (start,at)==n._span,(n.label,n._span,(start,at))
        if n is not target:
            assert n._origins,'An unsupported new phrase node was introduced'
            for origin in n._origins:seen[origin]=(start,at)
        inventory[n.label]+=1
        if len(n.children)==1 and not preterminal(n.children[0]) and base(n)==base(n.children[0]):
            assert not compatible(functions(n.label),functions(n.children[0].label))
            unaries+=1
        return at
    assert check(target)==offset
    assert seen==expected,'Original phrasal spans were lost or changed'
    assert lexical(source)==lexical(target),'Native words/XPOS changed'
    assert lexical(parse(render(target)))==lexical(source),'Round-trip changed terminals'
    report={'changes':dict(changes),'reviews':dict(reviews),'omitted_layers':removed,
            'mappings':{a+' -> '+b:n for (a,b),n in mappings.items()},
            'source_phrase_origins_preserved':len(expected),'remaining_distinct_function_unaries':unaries,
            'output_labels':dict(inventory)}
    return target,report

def terminals(n):
    if preterminal(n):return [n]
    return [p for c in n.children for p in terminals(c)]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','reference-manifest','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();src=a.source.resolve();out=a.output.resolve();repo=Path(__file__).resolve().parent
    if out.exists():p.error('Use a fresh versioned output directory')
    if out.is_relative_to(src) or src.is_relative_to(out) or out.is_relative_to(repo):p.error('Keep derived data separate from originals and Git')
    reference=json.loads(a.reference_manifest.read_text())
    out.mkdir(parents=True)
    manifest={'version':VERSION,'bundle_version':BUNDLE,'languages':list(LANGUAGES),
              'language_versions':{l:VERSION for l in LANGUAGES},'regime':'full only',
              'shared_phrase_inventory':sorted(CORE),'root':'TOP','native_XPOS_preserved':True,
              'originals_unchanged':True,'upstream_training_required':False,
              'structural_policy':'Original phrasal spans and ordered daughters, modulo declared non-phrasal layer omission and redundant same-category unary collapse; no new predicate/coordination domains.',
              'root_policy':'One TOP outside preserved source phrase roots; technical wrappers promoted, no original S/NP root label discarded.',
              'primary_sources':PRIMARY_SOURCES,'converter_sha256':digest(__file__),'files':{}}
    totals=Counter()
    for lang in LANGUAGES:
        folder=out/'data'/lang;folder.mkdir(parents=True)
        for split in ('train','dev','test'):
            item=reference['files'][lang+'/'+split];original=src/item['original_source'];before=digest(original)
            assert before==item['original_source_sha256']
            path=folder/(split+'.mrg');audit=folder/(split+'.changes.jsonl')
            changes,reviews,mappings,labels=Counter(),Counter(),Counter(),Counter();sentences=tokens=origins=0;maximum=0
            with path.open('w') as trees,audit.open('w') as records:
                for line in original.read_text(encoding='utf-8-sig').splitlines():
                    if not line.strip():continue
                    source=parse(line);target,record=harmonise(source,lang);text=render(target)
                    sentences+=1;tokens+=len(lexical(source));origins+=record['source_phrase_origins_preserved']
                    stack=[target]
                    while stack:
                        n=stack.pop()
                        if not preterminal(n):maximum=max(maximum,len(n.children));stack.extend(n.children)
                    trees.write(text+'\n')
                    record.update(sentence=sentences,source_tree_sha256=hashlib.sha256(line.strip().encode()).hexdigest(),
                                  target_tree_sha256=hashlib.sha256(text.encode()).hexdigest(),
                                  native_word_xpos_preserved=True,original_phrasal_spans_preserved=True)
                    records.write(json.dumps(record,ensure_ascii=False)+'\n')
                    changes.update(record['changes']);reviews.update(record['reviews']);mappings.update(record['mappings']);labels.update(record['output_labels'])
            assert sentences==item['sentences'] and digest(original)==before
            manifest['files'][lang+'/'+split]=dict(path=str(path.relative_to(out)),audit_path=str(audit.relative_to(out)),
                sentences=sentences,tokens=tokens,sha256=digest(path),audit_sha256=digest(audit),
                original_source=item['original_source'],original_source_sha256=before,source_release_split=item['source_release_split'],
                max_arity=maximum,preserved_source_phrase_nodes_before_unary_merge=origins,
                changes=dict(changes),reviews=dict(reviews),mappings=dict(mappings),output_labels=dict(labels))
            totals[split]+=sentences;print(lang,split,sentences,'trees, shared labels; max arity',maximum,flush=True)
    totals['all_records']=sum(totals.values());assert totals['all_records']==136644
    manifest['totals']=dict(totals)
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    code=out/'code';code.mkdir()
    for filename in ('harmonise_phrase_labels.py','harmonise_ptb.py','label_only.py'):shutil.copyfile(repo/filename,code/filename)
    (out/'verification.json').write_text(json.dumps(dict(status='ready',all_24_splits=True,shared_labels_only=True,
        all_original_phrasal_spans_preserved_modulo_unary_merges=True,all_words_xpos_preserved=True,
        no_redundant_compatible_same_category_unaries=True,originals_unchanged=True,
        training_results='Not trained; earlier v1 scores remain versioned separately'),indent=2)+'\n')
    (out/'README.txt').write_text('SPMRL original phrasal structure with shared phrase labels\n'+VERSION+'\n\n'
        'All eight full train/dev/test datasets. Non-phrasal source layers are omitted with ordered child promotion. '
        'Every surviving phrase has a shared Penn-style base label; X is the declared residual category, never an unmapped native label. '
        'Redundant same-category unary chains are merged when function tags are compatible. Genuine unary distinctions and conflicting-function chains are preserved. '
        'Native terminals and lexical XPOS, including Korean combinations, are unchanged. Source S/NP roots are preserved under one technical TOP. '
        'No VP expansion, subject lifting, punctuation relocation, or coordination regrouping is performed. '
        'Every retained original phrase span is checked, including origins merged by unary collapse. '
        'Existing tokenizers, POS models, raw passages and tagged caches remain reusable. '
        'This is a new dataset condition; v1 and v0.4 scores do not describe it.\n')

if __name__=='__main__':main()
