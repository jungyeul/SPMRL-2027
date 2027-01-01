#!/usr/bin/env python3
"""Check generated guideline coverage, links, anchors, SVG provenance and HTML."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import xml.etree.ElementTree as ET
from build_guidelines import SITE, SOURCE, LANGUAGES, source_body, environments, figure_key, forest_content, root_entry

class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids=[]; self.links=[]; self.images=[]; self.tags=Counter(); self.classes=Counter(); self.text=[]; self.rows=0; self.downloads=set(); self.feed(text)
    def handle_starttag(self, tag, attrs):
        a=dict(attrs); self.tags[tag]+=1; self.classes.update(a.get('class','').split())
        if 'id' in a:self.ids.append(a['id'])
        if tag in {'a','link','script','img'}:
            url=a.get('href',a.get('src'))
            if url:self.links.append(url)
            if url and "download" in a:self.downloads.add(url)
        if tag=='img':self.images.append(a)
        assert not any(k.startswith('on') for k in a), 'Inline event handler'
    def handle_data(self, data): self.text.append(data)


def main():
    root_index = (SITE.parent/'index.html').read_text()
    assert 'http-equiv="refresh" content="0; url=docs/"' in root_index
    assert 'README' not in root_index and (SITE.parent/'.nojekyll').is_file()
    manifest=json.loads((SITE/'guidelines-manifest.json').read_text())
    for filename in manifest['pages']:
        assert (SITE.parent/filename).read_text() == root_entry(filename), ('Root URL entry',filename)
        target = 'docs/' if filename == 'index.html' else 'docs/' + filename
        entry = Document(root_entry(filename))
        assert target in entry.links
        assert 'location.search + location.hash' in root_entry(filename)
    assert manifest['source_sha256']==sha256(SOURCE.read_bytes()).hexdigest()
    assert manifest['languages']==LANGUAGES
    documents={name:Document((SITE/name).read_text()) for name in manifest['pages']}
    assert len(documents)==23
    assert manifest['paired_figures']==30 and manifest['comparison_figures']==8 and manifest['comparison_images']==24
    assert len(manifest['figures'])==38
    for name, doc in documents.items():
        assert len(doc.ids)==len(set(doc.ids)), ('Duplicate ID',name)
        assert doc.tags['h1']==1 and doc.tags['main']==1
        assert not re.search(r'\\(?:begin|end|texttt|textit|citep|ref)\b',''.join(doc.text)), ('Raw LaTeX',name)
        for link in doc.links:
            url=urlsplit(link)
            if url.scheme or url.netloc:continue
            path=SITE / unquote(url.path or name)
            assert path.is_file(), ('Missing file',name,link)
            boundary = SITE.parent if name == 'baseline.html' or name.startswith('validation') else SITE
            assert path.resolve().is_relative_to(boundary.resolve()), ('Site escape',name,link)
            if url.fragment:
                assert path.suffix=='.html'
                target=documents[path.name]
                assert unquote(url.fragment) in target.ids, ('Missing anchor',name,link)
        for img in doc.images:
            assert img.get('alt') and float(img['width'])>0 and float(img['height'])>0
    baseline = documents['baseline.html']
    source = (SITE/'baseline.md').read_text()
    assert manifest['baseline_source_sha256'] == sha256(source.encode()).hexdigest()
    assert baseline.tags['pre'] == source.count('```') // 2
    assert baseline.tags['table'] == len(re.findall(r'^\|(?:[ :\-]+\|)+\s*$', source, re.M))
    for title in re.findall(r'^## (.+)$', source, re.M):
        ident = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
        assert ident in baseline.ids and title in baseline.text
    for name,doc in documents.items():
        assert 'baseline.html' in doc.links, ('Baseline navigation',name)
        assert 'validation.html' in doc.links and 'validation-reports.html' in doc.links, ('Validation navigation', name)
        for link in doc.links:
            if urlsplit(link).path == 'baseline.md':
                assert name == 'baseline.html' and link in doc.downloads, ('Markdown navigation',name,link)
    counts=Counter()
    for name,doc in documents.items():
        if name in {language.lower()+'.html' for language in LANGUAGES}:
            for tag in ['figure','table','img']:counts[tag]+=doc.tags[tag]
            counts['examples']+=sum(i.startswith('ex:') for i in doc.ids)
            counts['three_way']+=doc.classes['structural-contrast']
            counts['comparison_panels']+=doc.classes['contrast-panel']
            assert doc.classes['structural-contrast']==1, ('One direct comparison per language',name)
            assert 'fig:contrast-'+name[:-5] in doc.ids
            assert 'source/structural-contrasts.json' not in doc.links
    assert counts=={'figure':38,'table':86,'img':54,'examples':30,'three_way':8,'comparison_panels':24}, counts
    figures=environments(source_body(),'figure')
    assert len(figures)==38
    records=json.loads((SITE/'source/structural-contrasts.json').read_text())
    bylanguage={r['language'].lower():r for r in records}
    assert set(bylanguage)=={l.lower() for l in LANGUAGES}
    notes=json.loads((SITE/'source/structural-contrast-notes.json').read_text())
    NS='{http://www.w3.org/2000/svg}'
    expected_assets={}
    for match in figures:
        fig=match.group(); key=figure_key(fig)
        definition=manifest['figures'][key]
        if key.startswith('contrast-'):
            language=key.removeprefix('contrast-')
            item=bylanguage[language]
            assert definition['kind']=='three-way'
            assert item['key'] in notes
            assert item['changed_nodes'], ('Missing structural focus',item['key'])
            for node in item['changed_nodes']:
                assert node['label'] and node['kind'] in {'new_span','new_projection','reattachment'}
                assert 1<=node['span'][0]<=node['span'][1]<=len(item['words'])
            forests=[m.group(1).strip() for m in re.finditer(r'\\begin\{forest\}(.*?)\\end\{forest\}',fig,re.S)]
            assert len(forests)==3
            assert [p['condition'] for p in item['panels']]==['original','alt_v2','penn']
            for panel,forest in zip(item['panels'],forests,strict=True):
                asset=panel['asset']
                assert asset.startswith('assets/contrasts/')
                expected_assets[asset]=sha256(forest.encode()).hexdigest()
                assert panel['forest_sha256']==expected_assets[asset]
                condition=panel['condition']
                assert item['displays'][condition]
                assert item[{'original':'source_original','alt_v2':'source_alt_v2','penn':'source_penn'}[condition]]
            assert len(definition['display_brackets'])==3
        else:
            assert definition['kind']=='paired'
            expected_assets[f'assets/trees/{key}.svg']=sha256(forest_content(fig).encode()).hexdigest()
            assert len(definition['display_brackets'])==2
    for asset,expected in expected_assets.items():
        svg=ET.parse(SITE/asset).getroot()
        meta=json.loads(svg.find(NS+'metadata').text)
        assert meta['forest_sha256']==expected, ('SVG source mismatch',asset)
        assert svg.find(NS+'title') is not None and svg.find(NS+'desc') is not None
        assert not svg.findall('.//'+NS+'text'), 'Unoutlined SVG text'
        assert float(svg.get('width'))>0 and float(svg.get('height'))>0
        for element in svg.iter():
            assert element.tag not in {NS+'script',NS+'foreignObject',NS+'image'}
            for key,value in element.attrib.items():
                if key.endswith('href'):assert value.startswith('#'), ('External SVG dependency',value)
    assert len(expected_assets)==54
    assert len(list((SITE/'assets/trees').glob('*.svg')))==30
    assert len(list((SITE/'assets/contrasts').glob('*.svg')))==24
    print(f'Checked {len(documents)} pages and root entries, including HTML baseline, validation reports and data patches; 8 direct three-way comparisons; 30 complete paired examples; {counts["table"]} tables; 54 source-linked Forest SVGs; all links and anchors. Source SHA256: {manifest["source_sha256"]}')

if __name__=='__main__':main()
