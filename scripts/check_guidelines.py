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
        self.ids=[]; self.links=[]; self.images=[]; self.tags=Counter(); self.text=[]; self.rows=0; self.feed(text)
    def handle_starttag(self, tag, attrs):
        a=dict(attrs); self.tags[tag]+=1
        if 'id' in a:self.ids.append(a['id'])
        if tag in {'a','link','script','img'}:
            url=a.get('href',a.get('src'))
            if url:self.links.append(url)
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
    assert len(documents)==10
    for name, doc in documents.items():
        assert len(doc.ids)==len(set(doc.ids)), ('Duplicate ID',name)
        assert doc.tags['h1']==1 and doc.tags['main']==1
        assert not re.search(r'\\(?:begin|end|texttt|textit|citep|ref)\b',''.join(doc.text)), ('Raw LaTeX',name)
        for link in doc.links:
            url=urlsplit(link)
            if url.scheme or url.netloc:continue
            path=SITE / unquote(url.path or name)
            assert path.is_file(), ('Missing file',name,link)
            assert path.resolve().is_relative_to(SITE.resolve()), ('Site escape',name,link)
            if url.fragment:
                assert path.suffix=='.html'
                target=documents[path.name]
                assert unquote(url.fragment) in target.ids, ('Missing anchor',name,link)
        for img in doc.images:
            assert img.get('alt') and float(img['width'])>0 and float(img['height'])>0
    counts=Counter()
    for name,doc in documents.items():
        if name not in {'index.html','references.html'}:
            for tag in ['figure','table','img']:counts[tag]+=doc.tags[tag]
            counts['examples']+=sum(i.startswith('ex:') for i in doc.ids)
    assert counts=={'figure':30,'table':86,'img':30,'examples':30}, counts
    figures=environments(source_body(),'figure')
    NS='{http://www.w3.org/2000/svg}'
    for match in figures:
        fig=match.group(); key=figure_key(fig)
        svg=ET.parse(SITE/'assets/trees'/f'{key}.svg').getroot()
        meta=json.loads(svg.find(NS+'metadata').text)
        assert meta['forest_sha256']==sha256(forest_content(fig).encode()).hexdigest()
        assert svg.find(NS+'title') is not None and svg.find(NS+'desc') is not None
        assert not svg.findall('.//'+NS+'text'), 'Unoutlined SVG text'
        for element in svg.iter():
            assert element.tag not in {NS+'script',NS+'foreignObject',NS+'image'}
            for key,value in element.attrib.items():
                if key.endswith('href'):assert value.startswith('#'), ('External SVG dependency',value)
    assert len(list((SITE/'assets/trees').glob('*.svg')))==30
    assert all(len(v['display_brackets'])==2 for v in manifest['figures'].values())
    print(f'Checked 10 guideline pages and all 10 root URL entries; all internal links and anchors; {counts["table"]} tables; 30 sentence pairs and outlined Forest SVGs. Source SHA256: {manifest["source_sha256"]}')

if __name__=='__main__':main()
