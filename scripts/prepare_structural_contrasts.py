#!/usr/bin/env python3
"""Prepare eight exact three-way Forest comparisons from pinned example excerpts.

Only presentation is regenerated. The complete native trees and their release
identities are stored in docs/source/structural-contrasts.json; no datasets are
read or modified. The existing LaTeX preamble and 30 complete paired figures
are preserved. Run render_guideline_trees.py afterwards to update the SVGs.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from harmonise_ptb import parse,preterminal
SOURCE=ROOT/'docs/source/guidelines.tex'
RECORDS=ROOT/'docs/source/structural-contrasts.json'
NOTES=ROOT/'docs/source/structural-contrast-notes.json'
CONDITIONS=[('original','Original SPMRL'),('alt_v2','Structure-preserving SPMRL'),('penn','Penn-style structural harmonisation')]
ALIASES={'-LRB-':'(','-RRB-':')','-LSB-':'[','-RSB-':']','-LCB-':'{','-RCB-':'}'}


def esc(s):
    table={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','^':r'\textasciicircum{}','~':r'\textasciitilde{}'}
    return ''.join(table.get(c,c) for c in str(s))


def clean(s):return s.split('##',1)[0]
def base(s):return clean(s).split('-',1)[0]
def lines(s):
    s=clean(s)
    if s.startswith('SYN_'):
        core,sep,role=s.partition('-');return ['SYN_',core[4:]]+(['-'+role] if sep else [])
    if '+' in s:
        rows=[];value=s.split('+')[0]
        for part in s.split('+')[1:]:
            if len(value)+len(part)+1>9:rows.append(value);value='+'+part
            else:value+='+'+part
        return rows+[value]
    if s=='PREPOSITION':return ['PRE','POSITION']
    if '-' in s and not s.startswith('-') and len(s)>9:
        core,_,role=s.partition('-');return [core,'-'+role]
    return [s]


def label_tex(s,bold=False):
    values=[r'\textsf{'+esc(v)+'}' for v in lines(s)]
    result=values[0] if len(values)==1 else r'\shortstack{'+r'\\'.join(values)+'}'
    return r'\textbf{'+result+'}' if bold else result


def word_tex(word,i):return r'\shortstack{\textit{'+esc(word)+r'}\\{\scriptsize '+str(i)+r'}}'


def profile(tree):
    items=[];at=0
    def visit(n,parent=None):
        nonlocal at
        start=at
        if preterminal(n):at+=1
        else:
            for c in n.children:visit(c,n)
        items.append({'node':n,'parent':parent,'span':(start,at),'lexical':preterminal(n)})
    visit(tree)
    byid={id(x['node']):x for x in items}
    return items,byid


def prepare_records(records,notes):
    boxes=set()
    for r in records:
        trees={c:parse(r['source_'+c]) for c,_ in CONDITIONS}
        profiles={c:profile(t) for c,t in trees.items()}
        expected=r['native_words']
        for c in trees:
            actual=[ALIASES.get(x['node'].children[0],x['node'].children[0]) for x in profiles[c][0] if x['lexical']]
            assert actual==[ALIASES.get(w,w) for w in expected],(r['key'],c,'terminal mismatch')
            assert sha256(r['source_'+c].encode()).hexdigest()==r['provenance'][c]['tree_sha256']
        alt_items,alt_id=profiles['alt_v2'];penn_items,penn_id=profiles['penn']
        # Ignore punctuation only when identifying corresponding phrase nodes.
        # Punctuation remains present and numbered in all three diagrams.
        punct=set()
        for x in penn_items:
            if x['lexical'] and (clean(x['node'].label) in {'sf','sp','sl','sr','su','PUNT','PONCT','interp','MAD','MID','PAD','$.','$,'} or clean(x['node'].label).startswith('yy')):
                punct.add(x['span'][0])
        def signature(x):
            return base(x['node'].label),tuple(i for i in range(*x['span']) if i not in punct)
        alt_by=defaultdict(list)
        for x in alt_items:
            if not x['lexical']:alt_by[signature(x)].append(x)
        alt_spans={signature(x)[1] for x in alt_items if not x['lexical']}
        moved={};changes=[]
        for x in penn_items:
            if x['lexical'] or x['parent'] is None:continue
            matches=alt_by.get(signature(x),[])
            parent=penn_id[id(x['parent'])]
            if matches and all(y['parent'] is not None and signature(alt_id[id(y['parent'])])!=signature(parent) for y in matches):
                old=matches[-1];oldparent=alt_id[id(old['parent'])]
                moved[id(x['node'])]={'label':clean(x['node'].label),'span':[x['span'][0]+1,x['span'][1]],'old_parent':{'label':clean(oldparent['node'].label),'span':[oldparent['span'][0]+1,oldparent['span'][1]]},'new_parent':{'label':clean(parent['node'].label),'span':[parent['span'][0]+1,parent['span'][1]]}}
        highlights={}
        for focus in notes[r['key']]['focus_nodes']:
            matches=[x for x in penn_items if not x['lexical'] and clean(x['node'].label)==focus['label'] and [x['span'][0]+1,x['span'][1]]==focus['span']]
            assert matches,(r['key'],focus)
            # Postorder places the outermost member of an identical-label
            # unary chain last. Preserve the chain; highlight its outer scope.
            x=matches[-1]
            if not alt_by.get(signature(x)):kind='new_projection' if signature(x)[1] in alt_spans else 'new_span'
            else:
                assert id(x['node']) in moved,(r['key'],focus,'no structural change')
                kind='reattachment'
            highlights[id(x['node'])]=kind
            changes.append({'label':focus['label'],'span':focus['span'],'kind':kind})
        r['changed_nodes']=changes;r['changed_attachments']=list(moved.values())
        r['_trees']=trees;r['_profiles']=profiles;r['_highlights']=highlights;r['_moved']=moved
        for c in trees:
            for x in profiles[c][0]:boxes.add(label_tex(x['node'].label,c=='penn' and id(x['node']) in highlights))
        for i,w in enumerate(r['words'],1):boxes.add(word_tex(w,i))
        def display(n,at=0):
            if preterminal(n):return '('+clean(n.label)+' '+r['words'][at]+')',at+1
            children=[]
            for child in n.children:
                s,at=display(child,at);children.append(s)
            return '('+clean(n.label)+' '+' '.join(children)+')',at
        r['displays']={c:display(t)[0] for c,t in trees.items()}
    return boxes


def measurements(boxes,head):
    boxes=sorted(boxes)
    with tempfile.TemporaryDirectory(prefix='spmrl-contrast-measure-') as folder:
        p=Path(folder)
        source=[head,r'\begin{document}',r'\singlespacing\footnotesize']
        for i,box in enumerate(boxes):source.append(r'\setbox0=\hbox{{\footnotesize '+box+r'}}\typeout{CONTRASTBOX:'+str(i)+r':\the\wd0:\the\ht0:\the\dp0}')
        source.append(r'\end{document}')
        (p/'measure.tex').write_text('\n'.join(source))
        proc=subprocess.run(['latex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','measure.tex'],cwd=p,capture_output=True,text=True,timeout=120)
        if proc.returncode:raise RuntimeError(proc.stdout[-2500:])
        log=(p/'measure.log').read_text(errors='replace')
        found={int(i):(float(w)*25.4/72.27,(float(h)+float(d))*25.4/72.27) for i,w,h,d in re.findall(r'CONTRASTBOX:(\d+):([\d.]+)pt:([\d.]+)pt:([\d.]+)pt',log)}
        assert len(found)==len(boxes),(len(found),len(boxes))
    return {box:found[i] for i,box in enumerate(boxes)}


def forests(r,dims):
    widths=[max(8.,dims[word_tex(w,i+1)][0]+3.2) for i,w in enumerate(r['words'])]
    constraints=[]
    for cond,_ in CONDITIONS:
        for x in r['_profiles'][cond][0]:
            bold=cond=='penn' and id(x['node']) in r['_highlights']
            constraints.append((*x['span'],dims[label_tex(x['node'].label,bold)][0]+4.0))
    for a,b,w in sorted(constraints,key=lambda x:x[1]-x[0]):
        missing=w-sum(widths[a:b])
        if missing>0:
            for i in range(a,b):widths[i]+=missing/(b-a)
    boundaries=[0.]
    for w in widths:boundaries.append(boundaries[-1]+w)
    centers=[(a+b)/2 for a,b in zip(boundaries,boundaries[1:])]
    result=[]
    for cond,title in CONDITIONS:
        tree=r['_trees'][cond];items,byid=r['_profiles'][cond];points={}
        def rec(n):
            x=byid[id(n)];a,b=x['span'];bold=cond=='penn' and id(n) in r['_highlights']
            tex=label_tex(n.label,bold);bh=dims[tex][1]+1.0
            if preterminal(n):height=dims[word_tex(r['words'][a],a+1)][1]/2+bh/2+2.0
            else:height=max(rec(child)[1]+rec_box(child)/2 for child in n.children)+bh/2+2.0
            points[id(n)]=((boundaries[a]+boundaries[b])/2,height,bh)
            return points[id(n)]
        def rec_box(n):return points[id(n)][2]
        rec(tree)
        out=[r'for tree={font=\footnotesize,align=center,anchor=center,inner sep=1pt,outer sep=0pt,parent anchor=south,child anchor=north,text=black!75,edge={black!45,line width=.35pt},edge path={\noexpand\path[\forestoption{edge}] (!u.parent anchor) -- +(0,-.4mm) -| (.child anchor)\forestoption{edge label};}},']
        def emit(n,depth=0):
            x,h,bh=points[id(n)];data=byid[id(n)];a,b=data['span'];kind=r['_highlights'].get(id(n)) if cond=='penn' else None
            tex=label_tex(n.label,bool(kind));opts=f'before drawing tree={{x={x:.3f}mm,y={h:.3f}mm}}'
            if kind in {'new_span','new_projection'}:opts+=', draw=teal!80!black,fill=teal!8,rounded corners=1pt,line width=.8pt,text=teal!80!black,inner sep=1.6pt'
            elif kind=='reattachment':opts+=', draw=orange!60!black,fill=orange!6,densely dashed,line width=.8pt,text=orange!60!black,inner sep=1.6pt'
            if cond=='penn' and id(n) in r['_moved']:opts+=', edge={orange!60!black,densely dashed,line width=.85pt}'
            if n is tree:opts+=', no edge'
            lines=[' '*depth+'[{'+tex+'}, '+opts]
            if preterminal(n):lines.append(' '*(depth+1)+'[{'+word_tex(r['words'][a],a+1)+'}, text=black, '+f'before drawing tree={{x={centers[a]:.3f}mm,y=0mm}}'+']')
            else:
                for child in n.children:lines.extend(emit(child,depth+1))
            lines.append(' '*depth+']');return lines
        out.extend(emit(tree))
        result.append({'condition':cond,'title':title,'forest':'\n'.join(out),'height_mm':points[id(tree)][1]+dims[word_tex(r['words'][0],1)][1]+5,'width_mm':boundaries[-1]})
    return result


def prose(s):
    value=esc(s).replace('–','--').replace('—','---').replace('’',"'")
    words=['adierazi zioten','fonctionnent bien','fonctionnent','AEKri','diront','que','haben','kifejleszti','jaebeori','założono','är']
    rx=r'(?<!\w)('+ '|'.join(re.escape(w) for w in words)+r')(?!\w)'
    return re.sub(rx,lambda m:r'\textit{'+m[0]+'}',value)


def main():
    text=SOURCE.read_text();head=text.split(r'\begin{document}',1)[0]
    records=json.loads(RECORDS.read_text());notes=json.loads(NOTES.read_text())
    assert len(records)==8 and {r['key'] for r in records}==set(notes)
    boxes=prepare_records(records,notes);dims=measurements(boxes,head)
    for r in records:
        n=notes[r['key']];panels=forests(r,dims)
        scale=min(1.,140/max(p['width_mm'] for p in panels),172/(sum(p['height_mm'] for p in panels)+24))
        pieces=[r'\subsection{Structural contrast with structure-preserving SPMRL}',r'\textbf{'+esc(n['headline'])+r'}. '+prose(n['change']),prose(n['normalisation'])+' '+prose(n['preserved']),r'The three panels show the same complete '+esc(r['split'])+' sentence '+str(r['sentence_index'])+r' in the same orientation. Word numbers identify the same terminals in every panel. Example~\ref{ex:'+r['key']+r'} supplies the full interlinear gloss and translation.',r'\begin{figure}[!htbp]',r'\centering\singlespacing\footnotesize']
        r['panels']=[]
        for i,p in enumerate(panels):
            pieces.extend([r'\textbf{('+chr(97+i)+') '+esc(p['title'])+r'}\par',r'\scalebox{'+f'{scale:.3f}'+r'}{%',r'\begin{forest}',p['forest'],r'\end{forest}}',r'\par\smallskip'])
            r['panels'].append({'condition':p['condition'],'title':p['title'],'asset':'assets/contrasts/'+r['key']+'-'+p['condition']+'.svg','width':round(p['width_mm']*72/25.4*2,3),'height':round(p['height_mm']*72/25.4*2,3),'forest_sha256':sha256(p['forest'].strip().encode()).hexdigest()})
        caption=r['language'].capitalize()+', '+r['split']+' sentence '+str(r['sentence_index'])+'. Original, structure-preserving SPMRL and Penn-style trees. Teal boxes mark new or regrouped projections; dashed amber edges and outlines mark changed incoming attachment relative to structure-preserving SPMRL. Grey context is retained. These marks are explanatory, not additional tree labels. Inline features are omitted only from the display.'
        pieces.extend([r'\caption{'+esc(caption)+r'}',r'\label{fig:contrast-'+r['language']+r'}',r'\end{figure}'])
        block='\n\n'.join(pieces[:4])+'\n\n'+'\n'.join(pieces[4:])
        start='% BEGIN THREE-WAY CONTRAST '+r['language'];end='% END THREE-WAY CONTRAST '+r['language']
        wrapped=start+'\n'+block+'\n'+end+'\n\n'
        pattern=re.escape(start)+r'.*?'+re.escape(end)+r'\s*'
        if re.search(pattern,text,re.S):text=re.sub(pattern,lambda m:wrapped,text,count=1,flags=re.S)
        else:
            section=r'\section{'+r['language'].capitalize()+'}'
            begin=text.index(section)+len(section);at=text.index(r'\begin{table}',begin)
            text=text[:at]+wrapped+text[at:]
        for key in list(r):
            if key.startswith('_'):r.pop(key)
    old='Thirty complete sentence pairs make the conversion decisions inspectable.'
    new='Eight three-way comparisons foreground the difference between original SPMRL, structure-preserving SPMRL and Penn-style structural harmonisation. They use the same root-to-terminal orientation and terminal numbering in every panel. Teal boxes identify new or regrouped Penn-style projections, and dashed amber edges identify changed incoming attachments; new projections can also occupy an existing word span. Shared label normalisation and retained structure are distinguished from those changes. Thirty complete original--harmonised sentence pairs provide the additional construction examples.'
    if old in text:text=text.replace(old,new,1)
    assert text.split(r'\begin{document}',1)[0]==head
    SOURCE.write_text(text)
    RECORDS.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    print('Prepared eight three-way figures from 24 exact trees; preamble and existing 30 paired figures preserved.')

if __name__=='__main__':main()
