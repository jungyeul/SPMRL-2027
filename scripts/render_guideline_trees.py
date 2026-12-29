#!/usr/bin/env python3
"""Render exact paired and three-way Forest figures as portable outlined SVGs.

Requires latex, dvisvgm, Forest and koTeX. Unchanged graphic assets are reused
when their source Forest hash matches. Native words/XPOS and datasets are never
modified. Normal HTML generation uses the committed graphics directly.
"""
from hashlib import sha256
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from build_guidelines import SITE, source_body, environments, forest_content, figure_key

NS='http://www.w3.org/2000/svg'
ET.register_namespace('',NS)
ET.register_namespace('xlink','http://www.w3.org/1999/xlink')
PREAMBLE=r'''\documentclass[letterpaper]{article}
\usepackage[paperwidth=80cm,paperheight=80cm,margin=2cm]{geometry}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[cjk]{kotex}
\def\pgfsysdriver{pgfsys-dvisvgm.def}
\usepackage[dvisvgm]{graphicx}
\usepackage[dvisvgm,table]{xcolor}
\usepackage[linguistics]{forest}
\pagestyle{empty}
\begin{document}
'''


def dimensions(path):
    svg=ET.parse(path).getroot()
    return float(svg.get('width')),float(svg.get('height'))


def main():
    for tool in ['latex','dvisvgm']:
        if not shutil.which(tool):raise SystemExit('Missing TeX tool: '+tool)
    record_path=SITE/'source/structural-contrasts.json'
    records=json.loads(record_path.read_text()) if record_path.exists() else []
    bylang={r['language']:r for r in records}
    tasks=[];reused=0
    for n,match in enumerate(environments(source_body(),'figure'),1):
        fig=match.group();key=figure_key(fig)
        forests=re.findall(r'\\begin\{forest\}(.*?)\\end\{forest\}',fig,re.S)
        if key.startswith('contrast-'):
            record=bylang[key.removeprefix('contrast-')]
            assert len(forests)==len(record['panels'])==3
            sources=[]
            for forest,panel in zip(forests,record['panels'],strict=True):
                forest=forest.strip();digest=sha256(forest.encode()).hexdigest()
                assert digest==panel['forest_sha256'],(key,panel['condition'])
                sources.append({'forest':forest,'asset':panel['asset'],'panel':panel,'key':record['key'],'title':panel['title']+' — '+record['title'],'condition':panel['condition'],'tree_sha256':record['provenance'][panel['condition']]['tree_sha256']})
        else:
            assert len(forests)==1
            sources=[{'forest':forest_content(fig),'asset':'assets/trees/'+key+'.svg','key':key,'title':key+' — harmonised and original constituency trees','condition':'paired'}]
        for item in sources:
            item['forest_sha256']=sha256(item['forest'].encode()).hexdigest();item['figure']=n
            path=SITE/item['asset']
            if path.exists():
                svg=ET.parse(path).getroot();meta=json.loads(svg.find('{'+NS+'}metadata').text)
                if meta['forest_sha256']==item['forest_sha256']:
                    if 'panel' in item:item['panel']['width'],item['panel']['height']=dimensions(path)
                    reused+=1;continue
            tasks.append(item)
    if tasks:
        sections=[PREAMBLE]
        for item in tasks:
            forest=re.sub(r'\\subref\{[^}]+-harm\}','a',item['forest'])
            forest=re.sub(r'\\subref\{[^}]+-original\}','b',forest)
            sections.append('\\noindent\\begin{forest}\n'+forest+'\n\\end{forest}\\clearpage\n')
        sections.append('\\end{document}\n')
        with tempfile.TemporaryDirectory(prefix='spmrl-guideline-svg-') as directory:
            temp=Path(directory);(temp/'trees.tex').write_text(''.join(sections))
            commands=[['latex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','trees.tex'],['dvisvgm','--no-fonts','--exact-bbox','--bbox=min','--scale=2','--page=1-'+str(len(tasks)),'--output=tree-%p.svg','trees.dvi']]
            for command in commands:
                result=subprocess.run(command,cwd=temp,capture_output=True,text=True,timeout=300)
                if result.returncode:raise RuntimeError((result.stdout+result.stderr)[-4000:])
            assert 'Missing character:' not in (temp/'trees.log').read_text()
            for i,item in enumerate(tasks,1):
                svg=ET.parse(next(p for p in temp.glob('tree-*.svg') if int(p.stem.split('-')[-1])==i)).getroot()
                vb=[float(x) for x in svg.get('viewBox').split()]
                svg.set('width',str(round(vb[2],3)));svg.set('height',str(round(vb[3],3)))
                svg.set('role','img');svg.set('aria-labelledby','title description')
                title=ET.Element('{'+NS+'}title',id='title');title.text=item['title']
                desc=ET.Element('{'+NS+'}desc',id='description')
                desc.text=('Root-to-terminal tree with common token numbering. Teal boxed labels mark new or regrouped projections; dashed amber edges/outlines mark changed incoming attachment. Grey branches supply retained context. Full native bracket notation and an explanation accompany the diagram.' if item['condition']!='paired' else 'Penn-style harmonised tree above, original analysis below. Dashed lines align the unchanged terminal positions. Words are italicised; native lexical tags and phrase labels are retained as displayed in the source guideline.')
                meta=ET.Element('{'+NS+'}metadata');meta.text=json.dumps({'renderer':'latex-forest-dvisvgm','forest_sha256':item['forest_sha256'],'key':item['key'],'source':'source/guidelines.tex','figure':item['figure'],'condition':item['condition'],**({'tree_sha256':item['tree_sha256']} if 'tree_sha256' in item else {})},sort_keys=True)
                for element in reversed([title,desc,meta]):svg.insert(0,element)
                assert not svg.findall('.//{'+NS+'}text')
                assert svg.findall('.//{'+NS+'}path')
                path=SITE/item['asset'];path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(ET.tostring(svg,encoding='unicode')+'\n')
                if 'panel' in item:item['panel']['width'],item['panel']['height']=dimensions(path)
    if records:record_path.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    print(f'Rendered {len(tasks)} graphics; reused {reused} unchanged Forest graphics.')

if __name__=='__main__':main()
