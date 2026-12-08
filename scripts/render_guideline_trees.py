#!/usr/bin/env python3
"""Render the guideline's exact Forest figures as outlined, portable SVGs.

Requires latex, dvisvgm, Forest and the source document's koTeX packages.
Uses the existing LaTeX/DVI workflow; no browser fonts, remote services,
model weights or treebank files are required.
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

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('',NS)
ET.register_namespace('xlink','http://www.w3.org/1999/xlink')
PREAMBLE = r'''\documentclass[letterpaper]{article}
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


def main():
    for tool in ['latex','dvisvgm']:
        if not shutil.which(tool): raise SystemExit('Missing TeX tool: '+tool)
    figures = [m.group() for m in environments(source_body(),'figure')]
    assert len(figures) == 30
    sections = [PREAMBLE]
    for fig in figures:
        forest = re.sub(r'\\subref\{[^}]+-harm\}', 'a', forest_content(fig))
        forest = re.sub(r'\\subref\{[^}]+-original\}', 'b', forest)
        sections.append('\\noindent\\begin{forest}\n'+forest+'\n\\end{forest}\\clearpage\n')
    sections.append('\\end{document}\n')
    with tempfile.TemporaryDirectory(prefix='spmrl-guideline-svg-') as directory:
        temp = Path(directory)
        (temp/'trees.tex').write_text(''.join(sections))
        commands = [
            ['latex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','trees.tex'],
            ['dvisvgm','--no-fonts','--exact-bbox','--bbox=min','--scale=2','--page=1-30','--output=tree-%p.svg','trees.dvi']
        ]
        for command in commands:
            result = subprocess.run(command,cwd=temp,capture_output=True,text=True,timeout=300)
            if result.returncode: raise RuntimeError((result.stdout+result.stderr)[-4000:])
        assert 'Missing character:' not in (temp/'trees.log').read_text()
        output = SITE/'assets/trees'; output.mkdir(exist_ok=True,parents=True)
        for n,fig in enumerate(figures,1):
            key = figure_key(fig)
            svg = ET.parse(next(p for p in temp.glob('tree-*.svg') if int(p.stem.split('-')[-1]) == n)).getroot()
            viewbox = [float(x) for x in svg.get('viewBox').split()]
            svg.set('width',str(round(viewbox[2],3)))
            svg.set('height',str(round(viewbox[3],3)))
            svg.set('role','img'); svg.set('aria-labelledby','title description')
            title = ET.Element(f'{{{NS}}}title',id='title'); title.text = key+' — harmonised and original constituency trees'
            desc = ET.Element(f'{{{NS}}}desc',id='description'); desc.text = 'Penn-style harmonised tree above, original analysis below. Dashed lines align the unchanged terminal positions. Words are italicised; native lexical tags and phrase labels are retained as displayed in the source guideline.'
            metadata = ET.Element(f'{{{NS}}}metadata')
            metadata.text = json.dumps({'renderer':'latex-forest-dvisvgm','forest_sha256':sha256(forest_content(fig).encode()).hexdigest(),'key':key,'source':'source/guidelines.tex','figure':n},sort_keys=True)
            for item in reversed([title,desc,metadata]): svg.insert(0,item)
            assert not svg.findall('.//{'+NS+'}text'), 'SVG should use outlined glyphs'
            assert svg.findall('.//{'+NS+'}path'), 'Empty tree graphic'
            (output/f'{key}.svg').write_text(ET.tostring(svg,encoding='unicode')+'\n')
    print('Rendered 30 paired Forest figures from the preserved source.')

if __name__ == '__main__': main()
