"""Draft Penn-style SPMRL harmonisation. Private derived data, no training changes.

This creates review candidates, not a validated universal gold standard.
Native lexical POS is retained as XPOS; UPOS is deliberately not inferred.
"""
import argparse
from collections import Counter
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re

VERSION = '0.3-paper-aligned-review-candidate'
HERE = Path(__file__).resolve().parent
DEFAULT_SOURCE = Path('spmrl-original')
LANGUAGES = ('basque', 'french', 'german', 'hebrew', 'hungarian', 'korean', 'polish', 'swedish')
CORE = set('S SBAR SBARQ SINV SQ NP NX NML VP PP ADJP ADVP QP PRN INTJ CONJP UCP FRAG RRC WHADJP WHADVP WHNP WHPP LST X'.split())
ROOTS = {'TOP', 'ROOT', 'VROOT', 'SPMRLROOT', 'PSEUDO'}
CATEGORIES = {
 'basque': {'SN':'NP','GRUP.NOM':'NML','GV':'VP','SP':'NP','SA':'ADJP','SADV':'ADVP','INTERJECCIO':'INTJ','COORD':'X','NEG':'ADVP'},
 'french': {'SENT':'S','Sint':'S','Ssub':'SBAR','Srel':'SBAR','VN':'VP','VPinf':'VP','VPpart':'VP','AP':'ADJP','AdP':'ADVP','COORD':'X'},
 'german': {'AP':'ADJP','AVP':'ADVP','PN':'NP','CNP':'NP','CAP':'ADJP','CAVP':'ADVP','CPP':'PP','CVP':'VP','CS':'S','CVZ':'VP','VZ':'VP','NM':'QP','AA':'ADJP','MTA':'ADJP','CO':'X','CCP':'X','CAC':'X','DL':'FRAG','CH':'FRAG','ISU':'X'},
 'hebrew': {'NNPP':'NP','NPP':'NP','ADJX':'ADJP','INP':'PP','PREDP':'X','ZVLP':'X','CDP':'QP','CDTP':'QP','CC':'CONJP','SQBAR':'SBARQ','FRAGQ':'FRAG','ADVOP':'ADVP'},
 'hungarian': {'CP':'S','V':'VP','V0':'VP','INF':'VP','INF0':'VP','PA':'VP','PA0':'VP','C0':'CONJP','PREVERB':'PRT','NEG':'ADVP','XP':'X'},
 'korean': {'AUXP':'VP','MODP':'ADJP','IP':'INTJ'},
 'polish': {'wypowiedzenie':'S','zdanie':'S','fno':'NP','fwe':'VP','fpt':'ADJP','fps':'ADVP','fpm':'PP','fpmpt':'PP','flicz':'QP','fzd':'SBAR','fw':'X','fl':'X','ff':'VP'},
 'swedish': {'AP':'ADJP','AVP':'ADVP','XP':'X'},
}
# PRT is an attested Penn phrase category, distinct from the UPOS tag PART.
CORE.add('PRT')
FUNCTIONS = {
 'basque': {'SUJ':'SBJ','CD':'OBJ','CI':'IOBJ','ATR':'PRD','CC':'MOD'},
 'french': {'SUJ':'SBJ','OBJ':'OBJ','A_OBJ':'OBL','DE_OBJ':'OBL','P_OBJ':'OBL','MOD':'MOD','ATS':'PRD','ATO':'PRD'},
 'german': {'SB':'SBJ','OA':'OBJ','OA2':'OBJ','DA':'IOBJ','PD':'PRD','MO':'MOD','MNR':'MOD','OP':'OBL','OC':'COMP','AG':'GEN','SBP':'LGS','RC':'REL','PAR':'PRN','APP':'APP','VO':'VOC','CJ':'CONJ'},
 'hebrew': {'SUBJ':'SBJ','OBJ':'OBJ','POBJ':'OBL','GOBJ':'OBL','PRD':'PRD','AMOD':'MOD','ADVMOD':'MOD','TMOD':'TMP','NEG':'NEG','APPOS':'APP','RCMOD':'REL','CONJ':'CONJ','CCOMP':'COMP','XCOMP':'COMP','RELCOMP':'COMP','COMP':'COMP','PARATAXIS':'PAR','QUOTE':'QUOTE'},
 'hungarian': {'PRED':'PRD','GOAL':'DIR','FROM':'DIR','TO':'DIR','LOCY':'LOC','locy':'LOC','TLOCY':'TMP','TFROM':'TMP','TTO':'TMP','MODE':'MNR','CAU':'CAU','QUE':'WH'},
 'korean': {'PRN':'PRN'},
 'polish': {},
 'swedish': {'SS':'SBJ','FS':'SBJ','ES':'SBJ','OO':'OBJ','IO':'IOBJ','SP':'PRD','AA':'MOD','TA':'TMP','AT':'MOD','AN':'APP','CJ':'CONJ'},
}
TRANSPARENT = {
 'basque': {'ESPEC'},
 'polish': {'fw','fl','ff','formarzecz','formaczas','formaprzym','formaprzys','formalicz','przyimek','spójnik','przec','zaimos','modpart','partykuła','zaimrzecz','zaimprzym','condaglt','przyzlo','posiłk','pauza','znakkonca','cudz','nawias','korelat','modjaki'},
 'hungarian': {'V0','INF0','PA0','C0'},
}


@dataclass
class Node:
    label: str
    children: list = field(default_factory=list)
    source: str = ''


def parse(text):
    tokens = re.findall(r'\(|\)|[^\s()]+', text)
    stack, roots, i = [], [], 0
    while i < len(tokens):
        token = tokens[i]
        if token == '(':
            if i + 1 >= len(tokens):
                raise ValueError('Missing label')
            if tokens[i + 1] == '(':
                label = 'TOP'
            else:
                label = tokens[i + 1]
                i += 1
            node = Node(label, source=label)
            if stack:
                stack[-1].children.append(node)
            else:
                roots.append(node)
            stack.append(node)
        elif token == ')':
            if not stack:
                raise ValueError('Extra closing bracket')
            stack.pop()
        else:
            if not stack:
                raise ValueError('Unattached terminal')
            stack[-1].children.append(token)
        i += 1
    if stack or len(roots) != 1:
        raise ValueError('Unbalanced or multiple trees')
    return roots[0]


def preterminal(node):
    return len(node.children) == 1 and isinstance(node.children[0], str)


def render(node):
    return '(' + node.label + ' ' + ' '.join(c if isinstance(c, str) else render(c) for c in node.children) + ')'


def yield_words(node, omit_null=False):
    if preterminal(node):
        return [] if omit_null and node.label.split('##')[0] == '-NONE-' else node.children[:]
    return [word for child in node.children for word in yield_words(child, omit_null)]


def atoms(label):
    label = label.split('##', 1)[0]
    if label == '-NONE-' or (label.startswith('-') and label.endswith('-')):
        return label, ''
    return tuple(label.split('-', 1)) if '-' in label else (label, '')


def base(node):
    return node.label.split('-', 1)[0]


def shared_function(language, source_function, changes, reviews):
    source_function = re.sub(r'-?\d+$', '', source_function).split(':', 1)[0]
    values = []
    for value in source_function.split(','):
        if not value:
            continue
        mapped = FUNCTIONS[language].get(value)
        if mapped:
            if mapped not in values:
                values.append(mapped)
        elif value not in {'ROOT','HD','NK','PNC','PUNCT','--'}:
            reviews['unmapped_function:' + value] += 1
    return '-'.join(values)


def is_punctuation(node):
    if not preterminal(node):
        return False
    return node.label in {'PUNC','PUNCT','PUNT','PONCT','interp','MAD','MID','PAD','sf','sp','sl','sr','.',',',':','-LRB-','-RRB-','$LRB','$.','$,'} or node.label.startswith('yy')



def is_coordinator(node, language):
    if base(node)=='CONJP' and not preterminal(node):
        return True
    tags={'basque':{'LOT'},'french':{'CC'},'german':{'KON'}}
    return preterminal(node) and node.label in tags.get(language,set())


def conjunct_category(node):
    # A lexical POS is not sufficient evidence for a phrase's distribution.
    if preterminal(node) or base(node) in {'X','CONJP','UCP'}:
        return None
    return base(node)


def typed_coordination(node, language, changes, reviews):
    """Classify a complete source group, never an uncompleted French tail."""
    if language=='basque' and node.source=='COORD':
        if all(preterminal(c) and c.label in {'LOT','PUNT','BEREIZ'} for c in node.children) and any(c.label=='LOT' for c in node.children):
            node.label='CONJP'+node.label[1:]
            changes['coordinator_group_to_CONJP']+=1
        else:
            reviews['unresolved_coordinator_group']+=1
    elif language=='german' and node.source in {'CO','CAC','CCP'}:
        payload=[c for c in node.children if not is_punctuation(c) and not is_coordinator(c,language)]
        cats=[conjunct_category(c) for c in payload]
        if len(cats)>=2 and all(cats):
            category=cats[0] if len(set(cats))==1 else 'UCP'
            node.label=category+node.label[1:]
            changes['coordination_category_from_explicit_conjuncts']+=1
        else:
            reviews['coordination_category_or_extent_unresolved']+=1
    return node


def french_coordination(node, changes, reviews):
    """Recover only explicitly delimited conjuncts; retain ambiguous tails as X."""
    children=node.children
    i=0
    while i<len(children):
        tail=children[i]
        if preterminal(tail) or tail.source!='COORD':
            i+=1;continue
        payload=[c for c in tail.children if not is_punctuation(c) and not is_coordinator(c,'french')]
        marked=any(is_punctuation(c) or is_coordinator(c,'french') for c in tail.children)
        if len(payload)!=1 or not marked or conjunct_category(payload[0]) is None:
            reviews['french_coordination_extent_unresolved']+=1
            i+=1;continue
        right=payload[0]
        j=i-1
        while j>=0 and is_punctuation(children[j]):j-=1
        if j<0:
            reviews['french_coordination_first_conjunct_unavailable']+=1
            i+=1;continue
        left=children[j]
        lc,rc=conjunct_category(left),conjunct_category(right)
        prefix=[c for c in children[:i] if not is_punctuation(c)]
        suffix=[c for c in children[i+1:] if not is_punctuation(c)]
        whole=len(prefix)==1 and not suffix
        lexical=False
        if lc is None and preterminal(left) and whole and base(node)==rc:
            allowed={'NP':{'NC','NPP','PRO','CLS','CLO','CLR'},'ADJP':{'ADJ'},'ADVP':{'ADV'},'VP':{'V','VINF','VPP','VPR','VS','VIMP'}}
            if left.label in allowed.get(rc,set()):lc=rc;lexical=True
        if lc is None or (lc!=rc and not whole):
            reviews['french_coordination_first_conjunct_scope_unresolved']+=1
            i+=1;continue
        functions=[]
        for c in [left,right,tail]:
            functions.extend(f for f in c.label.split('-')[1:] if f!='CONJ')
        if len(set(functions))>1:
            reviews['coordination_incoming_function_conflict']+=1
            i+=1;continue
        function=functions[0] if functions else ''
        category=lc if lc==rc else 'UCP'
        if lexical:
            left=Node(lc,[left],'lexical_conjunct_projection')
            changes['lexical_conjunct_projected']+=1
        # Only a function supported on the coordinated expression is lifted;
        # a native CONJ relation on a daughter is not an external argument role.
        for c in [left,right]:
            if function in c.label.split('-')[1:]:
                c.label='-'.join([base(c)]+[f for f in c.label.split('-')[1:] if f!=function])
                changes['conjunct_function_transferred_to_mother']+=1
        content=(left.children[:] if left.source=='resolved_french_coordination' else [left])+children[j+1:i]+tail.children
        group=Node(category+('-'+function if function else ''),content,'resolved_french_coordination')
        children=children[:j]+[group]+children[i+1:]
        changes['french_coordination_tail_resolved']+=1
        i=j+1
    node.children=children
    # Reuse an existing mother spanning exactly this coordination. Its function
    # applies to the whole expression, without copying it to each conjunct.
    content=[c for c in children if not is_punctuation(c)]
    if len(content)==1 and content[0].source=='resolved_french_coordination' and base(node)==base(content[0]):
        group=content[0]
        nf=node.label.split('-')[1:];gf=group.label.split('-')[1:]
        if not nf or not gf or nf==gf:
            node.label=base(node)+('-'+'-'.join(nf or gf) if nf or gf else '')
            node.children=[g for c in children for g in (group.children if c is group else [c])]
            changes['coordination_mother_reused']+=1
    return node


def convert(node, language, changes, reviews):
    original, source_function = atoms(node.label)
    if preterminal(node):
        if original == '-NONE-':
            changes['null_preterminal_removed'] += 1
            return []
        native_pos = original
        changes['lexical_metadata_removed'] += int('##' in node.label or bool(source_function))
        result = Node(native_pos, node.children[:], original)
        role = FUNCTIONS[language].get(source_function)
        if role in {'SBJ','OBJ','IOBJ'}:
            changes['explicit_nominal_function_projected'] += 1
            return [Node('NP-' + role, [result], original)]
        return [result]
    children = [new for child in node.children for new in convert(child, language, changes, reviews)]
    if not children:
        changes['empty_ancestor_pruned'] += 1
        return []
    if original in ROOTS:
        changes['root_wrapper_removed'] += 1
        return children
    if language == 'hebrew' and original.startswith('SYN_'):
        if len(children) == 1:
            changes['syntactic_pos_layer_removed'] += 1
            return children
        reviews['multiword_syntactic_pos_projection'] += 1
        syn = original[4:]
        category = 'NP' if syn.startswith(('NN','PRP')) else 'ADVP' if syn in {'RB','RBR'} else 'PP' if syn=='IN' else 'X'
    elif language == 'hebrew' and original == 'PREDP' and len(children)==1 and base(children[0]) in {'NP','ADJP','PP','ADVP'}:
        child=children[0]
        role=shared_function(language,source_function,changes,reviews)
        if role=='PRD':
            child.label=base(child)+'-PRD'
            changes['predicate_wrapper_category_preserved']+=1
            return [child]
        category='X'
    elif original in TRANSPARENT.get(language, set()) and len(children) == 1:
        changes['unary_annotation_layer_removed'] += 1
        return children
    elif language == 'korean' and original == 'MODP' and all(preterminal(c) and c.label.split('+')[0].startswith('mm') for c in children):
        changes['determiner_projection_removed'] += 1
        return children
    elif language == 'french' and original.endswith('+'):
        tag = original[:-1]
        category = {'NC':'NML','NPP':'NML','PRO':'NP','PROREL':'WHNP','ADV':'ADVP','ADVWH':'WHADVP','ADJ':'ADJP','ADJWH':'WHADJP','P':'PP','P+D':'PP','P+PRO':'PP','V':'VP','VINF':'VP','VPP':'VP','VPR':'VP','VS':'VP','CC':'CONJP','CS':'SBAR','I':'INTJ'}.get(tag, 'X')
        reviews['mwe_projection_policy'] += 1
    else:
        category = CATEGORIES[language].get(original, original if original in CORE else 'X')
    if language == 'korean' and original == 'IP' and all(preterminal(c) and c.label.split('+')[0] in {'maj','mag'} for c in children):
        category = 'ADVP'
    if category == 'X' and not (language in {'basque','french'} and original=='COORD') and not (language=='german' and original in {'CO','CAC','CCP'}):
        reviews['category_requires_review:' + original] += 1
    if language == 'basque' and original == 'SP':
        reviews['case_marked_nominal_SP_to_NP'] += 1
    if language == 'hungarian' and original == 'CP':
        reviews['clause_type_S_or_SBAR'] += 1
    if language == 'korean' and original == 'IP':
        reviews['discourse_or_interjection_IP'] += 1
    function = shared_function(language, source_function, changes, reviews)
    label = category + ('-' + function if function else '')
    if original != category or source_function != function:
        changes['category_or_function_normalised'] += 1
    out = typed_coordination(Node(label, children, original),language,changes,reviews)
    if language=='french':
        out=french_coordination(out,changes,reviews)
    if language == 'korean' and category == 'NP' and not function:
        tags = []
        def collect(current):
            if preterminal(current):
                tags.append(current.label)
            else:
                for c in current.children:
                    collect(c)
        collect(out)
        marker = set(tags[-1].split('+')) if tags else set()
        role = 'SBJ' if 'jcs' in marker else 'OBJ' if 'jco' in marker else 'TPC' if 'jxt' in marker else None
        if role:
            out.label += '-' + role
            changes['korean_head_particle_function'] += 1
            reviews['particle_based_function_candidate'] += 1
    return [out]


def expand_predicate(node, language, changes, reviews):
    children = node.children
    # Move only an explicit subject/topic at the left edge of an existing VP.
    nonpunct = [c for c in children if not is_punctuation(c)]
    if language == 'korean' and len(nonpunct) == 1 and base(nonpunct[0]) == 'VP':
        vp = nonpunct[0]
        if len(vp.children) >= 2 and vp.children[0].label in {'NP-SBJ','NP-TPC'}:
            predicate = vp.children[1] if len(vp.children)==2 and base(vp.children[1])=='VP' else Node(vp.label, vp.children[1:], vp.source)
            index = children.index(vp)
            node.children = children[:index] + [vp.children[0], predicate] + children[index+1:]
            changes['subject_topic_lifted_from_VP'] += 1
        return node
    finite = {'french':{'V','VIMP','VS'}, 'german':{'VVFIN','VAFIN','VMFIN','VVIMP','VAIMP'},
        'hebrew':{'VB','BN','BNT','COP','MD','EX'},'hungarian':{'V'},
        'polish':{'fin','praet','bedzie','impt','winien','imps'},'swedish':{'VB'},'basque':{'ADI','ADL','ADT'}}
    if language not in finite:
        return node
    bare_finite=[i for i,c in enumerate(children) if preterminal(c) and c.label in finite[language]]
    heads = bare_finite if bare_finite else [i for i,c in enumerate(children) if base(c)=='VP']
    def minimal_predicates():
        for i in bare_finite:
            children[i]=Node('VP',[children[i]],'single_word_predicate')
            changes['single_word_predicate_projected']+=1
        return node
    if len(heads) != 1:
        if len(heads) > 1:
            reviews['multiple_predicate_groups'] += 1
        return minimal_predicates()
    head = heads[0]
    end = len(children)
    while end > head + 1 and is_punctuation(children[end-1]):
        end -= 1
    if any('SBJ' in c.label.split('-')[1:] for c in children[head+1:end]):
        reviews['subject_intervenes_in_predicate_span'] += 1
        return minimal_predicates()
    if any(base(c) in {'UCP','CONJP'} or c.source=='COORD' for c in children[head+1:end]):
        reviews['coordination_requires_review'] += 1
        return minimal_predicates()
    nucleus = children[head]
    if end == head + 1:
        if preterminal(nucleus):
            node.children=children[:head]+[Node('VP',[nucleus],'single_word_predicate')]+children[head+1:]
            changes['single_word_predicate_projected']+=1
        return node
    inside = nucleus.children[:] if base(nucleus)=='VP' else [nucleus]
    inside += children[head+1:end]
    node.children = children[:head] + [Node('VP', inside, 'synthesised_predicate_span')] + children[end:]
    changes['contiguous_predicate_expanded'] += 1
    reviews['new_VP_span_candidate'] += 1
    return node


def dependency_functions(tree, rows, language, changes, reviews):
    """Use explicit native dependencies for missing functions, never case alone."""
    if rows is None or language not in {'hungarian','polish'}:
        return
    words=yield_words(tree)
    def norm(word):
        return {'-LRB-':'(', '-RRB-':')', '-LSB-':'[', '-RSB-':']', '-LCB-':'{', '-RCB-':'}'}.get(word,word)
    if len(words)!=len(rows) or [norm(w) for w in words]!=[norm(r[1]) for r in rows]:
        reviews['dependency_token_alignment_unavailable'] += 1
        return
    heads=[int(r[6])-1 for r in rows]
    relations=[r[7] for r in rows]
    mappings={'hungarian':{'SUBJ':'SBJ','OBJ':'OBJ','OBL':'OBL'},
              'polish':{'subj':'SBJ','obj':'OBJ','iobj':'IOBJ'}}[language]
    if language=='hungarian':mappings['PRED']='PRD'
    offset=0
    def visit(node,parent=None):
        nonlocal offset
        start=offset
        if preterminal(node):
            offset+=1
        else:
            for child in node.children:
                visit(child,node)
        end=offset
        if preterminal(node) or base(node) not in {'NP','PP','SBAR','S'} or '-' in node.label:
            return
        # Do not put the same incoming function on every nested nominal layer.
        if parent is not None and base(node)=='NP' and base(parent)=='NP':
            return
        external=[i for i in range(start,end) if not start<=heads[i]<end]
        if len(external)==1:
            relation=relations[external[0]]
            if language=='hungarian':
                recovered=re.search(r'(?:^|-)(VAN|ELL)-(SUBJ|OBJ|OBL|PRED)$',relation)
                if recovered:
                    relation=recovered.group(2)
                    changes['function_recovered_from_deleted_node_label']+=1
            function=mappings.get(relation)
            if function:
                if function=='PRD' and base(node) in {'S','SBAR'}:
                    return
                if function=='PRD' and base(node)=='NP' and len(node.children)==1 and preterminal(node.children[0]) and node.children[0].label=='A':
                    reviews['predicative_NP_with_adjectival_XPOS']+=1
                node.label+='-'+function
                changes['function_from_explicit_native_dependency']+=1
    visit(tree)


def harmonise(source, language, dependencies=None):
    changes, reviews = Counter(), Counter()
    roots = convert(source, language, changes, reviews)
    if not roots:
        raise ValueError('Tree has no overt terminals')
    if roots[0].source == 'wypowiedzenie' and len(roots)==1 and base(roots[0])=='S':
        inner = roots[0].children
        if len([c for c in inner if not is_punctuation(c)]) == 1 and base(next(c for c in inner if not is_punctuation(c)))=='S':
            clause = next(c for c in inner if not is_punctuation(c))
            # Preserve punctuation on both sides, including opening quotes.
            merged=[grandchild for child in inner for grandchild in (clause.children if child is clause else [child])]
            roots = [Node(clause.label, merged, clause.source)]
            changes['utterance_shell_collapsed'] += 1
    target = Node('TOP', roots)
    dependency_functions(target,dependencies,language,changes,reviews)
    def predicates(current):
        if preterminal(current):
            return current
        current.children=[predicates(child) for child in current.children]
        return expand_predicate(current,language,changes,reviews) if base(current) in {'S','SQ','SINV'} else current
    target=predicates(target)
    # Explicit German auxiliaries/modals select the following overt verbal
    # projection. Preserve a supplied VP complement; introduce a missing VP
    # only for a contiguous suffix with an overt non-finite verb.
    if language=='german':
        def auxiliary(current):
            if preterminal(current):return
            for child in current.children:auxiliary(child)
            if base(current)!='VP' or len(current.children)<2:return
            first=current.children[0]
            if not preterminal(first) or first.label not in {'VMFIN','VAFIN'}:return
            rest=current.children[1:]
            if len(rest)==1 and base(rest[0])=='VP':return
            if any(preterminal(c) and c.label in {'VVINF','VVPP','VVIZU','VAPP'} for c in rest):
                current.children=[first,Node('VP',rest,'overt_nonfinite_complement')]
                changes['auxiliary_complement_VP_projected']+=1
                reviews['nonfinite_complement_scope_candidate']+=1
        auxiliary(target)
    # Standardise the common source convention of punctuation outside the
    # sentence node. Merge only when exactly one non-punctuation clause exists.
    clauses=[c for c in target.children if not is_punctuation(c)]
    if len(clauses)==1 and base(clauses[0]) in {'S','SQ','SINV','SBARQ','FRAG'} and len(target.children)>1:
        clause=clauses[0]
        merged=[inside for child in target.children for inside in (clause.children if child is clause else [child])]
        target.children=[Node(clause.label,merged,clause.source)]
        changes['root_punctuation_attached_to_clause']+=1
    if len(target.children)==1 and base(target.children[0]) in {'S','SQ','SINV','SBARQ','FRAG'}:
        clause=target.children[0]
        current=clause
        ancestors=[]
        while not preterminal(current):
            ancestors.append(current)
            current=current.children[-1]
        if is_punctuation(current) and current.children[0] in {'.','?','!'} and ancestors[-1] is not clause:
            parent=ancestors[-1]
            parent.children.pop()
            for outer,inner in reversed(list(zip(ancestors,ancestors[1:]))):
                if not inner.children:outer.children.remove(inner)
            clause.children.append(current)
            changes['sentence_final_punctuation_raised']+=1
    assert yield_words(source, omit_null=True) == yield_words(target), 'Overt terminal sequence changed'
    assert yield_words(parse(render(target))) == yield_words(target), 'PTB round-trip failed'
    todo = [target]
    while todo:
        n = todo.pop()
        if preterminal(n):
            assert n.label != '-NONE-'
        else:
            assert n.label=='TOP' or base(n) in CORE
            if base(n)=='UCP':
                cats=[conjunct_category(c) for c in n.children if not is_punctuation(c) and not is_coordinator(c,language)]
                assert len(cats)>=2 and all(cats) and len(set(cats))>1,'UCP without unlike explicit conjuncts'
            assert all(isinstance(c, Node) for c in n.children)
            todo.extend(n.children)
    return target, changes, reviews


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dependency_sentences(path):
    rows=[]
    with path.open() as source:
        for line in source:
            if line.strip() and not line.startswith('#'):
                row=line.rstrip('\r\n').split('\t')
                if len(row)<8:
                    raise ValueError('Invalid dependency row')
                rows.append(row)
            elif not line.strip() and rows:
                yield rows
                rows=[]
    if rows:yield rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=DEFAULT_SOURCE)
    parser.add_argument('--output',type=Path,default=Path('harmonised-ptb-v0.3'))
    args=parser.parse_args()
    args.source=args.source.resolve()
    args.output=args.output.resolve()
    if not args.source.is_dir():parser.error('Source root does not exist')
    if args.output.is_relative_to(args.source) or args.source.is_relative_to(args.output):
        parser.error('Output must be separate from the original treebank directory')
    if args.output.exists():parser.error('Output already exists; choose a new versioned directory')
    missing=[l for l in LANGUAGES if not (args.source/(l.upper()+'_SPMRL')/'gold/ptb').is_dir()]
    if missing:parser.error('Missing language sources: '+', '.join(missing))
    args.output.mkdir(parents=True)
    manifest=dict(version=VERSION, shared_phrase_labels=sorted(CORE),
        shared_functions=sorted({v for d in FUNCTIONS.values() for v in d.values()}|{'TPC'}),
        xpos='native lexical POS from the original PTB release, without inline morphology or incoming function labels',
        upos='not introduced', originals_unchanged=True, files={}, errors=[])
    for language in LANGUAGES:
        folder=args.source/(language.upper()+'_SPMRL')/'gold/ptb'
        dest=args.output/language;dest.mkdir(exist_ok=True)
        for split in ('train','train5k','dev','test'):
            sources=list((folder/split).glob('*.ptb'))
            if not sources:
                continue
            assert len(sources)==1
            source=sources[0];before=digest(source)
            dep_sources=list((args.source/(language.upper()+'_SPMRL')/'gold/conll'/split).glob('*.conll')) if language in {'hungarian','polish'} else []
            deps=iter(dependency_sentences(dep_sources[0])) if dep_sources else None
            target=dest/(split+'.mrg');audit=dest/(split+'.changes.jsonl')
            changes_total,reviews_total=Counter(),Counter()
            seen,with_reviews=0,0
            with source.open() as incoming,target.open('w') as output,audit.open('w') as logs:
                for line_index,line in enumerate(incoming,1):
                    if not line.strip():continue
                    try:
                        tree=parse(line)
                        dependency_rows=next(deps) if deps is not None else None
                        converted,changes,reviews=harmonise(tree,language,dependency_rows)
                    except Exception as exc:
                        manifest['errors'].append(dict(language=language,split=split,line=line_index,error=str(exc)))
                        raise ValueError(f'{source}:{line_index}: {exc}') from exc
                    sentence=render(converted)
                    output.write(sentence+'\n');seen+=1
                    changes_total.update(changes);reviews_total.update(reviews)
                    with_reviews+=bool(reviews)
                    logs.write(json.dumps(dict(sentence=seen,source_line=line_index,
                        source_tree_sha256=hashlib.sha256(line.rstrip('\r\n').encode()).hexdigest(),
                        target_tree_sha256=hashlib.sha256(sentence.encode()).hexdigest(),
                        changes=dict(changes),review=dict(reviews)),ensure_ascii=False)+'\n')
            assert digest(source)==before
            if deps is not None:
                assert next(deps,None) is None,'PTB/dependency sentence counts differ'
            key=language+'/'+split
            manifest['files'][key]=dict(source=str(source),source_sha256=before,target=str(target),
                target_sha256=digest(target),sentences=seen,sentences_requiring_review=with_reviews,
                changes=dict(changes_total),review_reasons=dict(reviews_total),
                dependency_source=str(dep_sources[0]) if dep_sources else None,
                dependency_source_sha256=digest(dep_sources[0]) if dep_sources else None)
            print(json.dumps(dict(language=language,split=split,sentences=seen,review=with_reviews)),flush=True)
    assert len(manifest['files'])==30,'Incomplete SPMRL split coverage'
    (args.output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    (args.output/'conversion-policy.json').write_text(json.dumps(dict(categories=CATEGORIES,functions=FUNCTIONS,
        unary_transparent={k:sorted(v) for k,v in TRANSPARENT.items()},
        status='Explicit draft rules, including flagged structural and semantic decisions; not expert-validated gold.',
        punctuation='retained',nulls='only -NONE- preterminals removed; empty ancestors pruned',
        branching='no binarisation',pos='native PTB lexical POS retained as XPOS',
        functional_uncertainty='unmapped functions retained in audit reasons; Hungarian/Polish roles additionally assigned from explicit native gold dependency labels when terminal alignment and the external head are unique; Korean head-particle candidates flagged',
        coordination='Basque coordinator-only groups become CONJP; French tails join only explicitly delimited conjuncts, with external functions on the mother; German complete groups are typed by explicit phrasal conjuncts; UCP requires known unlike categories; unresolved groupings retain X with source labels in the audit',
        finite_predicates='Blocked wider VP packing still projects the overt finite verb alone; no crossing of explicit subject or unresolved coordination boundaries',
        structural_uncertainty='new VP scope and coarse clause/MWE adaptations are flagged; paper-declared unresolved nominal, case and subordination decisions retain the stated source-preserving policy' ),ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()
