#!/usr/bin/env python3
"""Verify static validation pages against the preserved machine-readable audit."""
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
from check_guidelines import Document
from validation_pages import LANGUAGES, PAGES, RULES, COUNT_HEADERS, check_rows, table

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'docs'


def main():
    manifest=json.loads((SITE/'guidelines-manifest.json').read_text())
    metadata=manifest['validation']
    assert metadata['pages']==PAGES
    assert metadata['protocol']=='penn-principles-audit-1'
    assert metadata['target_release']=='0.4-predicate-domains-v1'
    for path,digest in metadata['source_sha256'].items():
        assert sha256((ROOT/path).read_bytes()).hexdigest()==digest, ('Changed audit source',path)
    pages={name:(SITE/name).read_text() for name in PAGES}
    for name,html in pages.items():
        doc=Document(html)
        assert doc.tags['h1']==1 and doc.tags['main']==1
        text=' '.join(doc.text)
        assert 'Human linguistic validation remains future work' in text
        assert 'Independent annotator agreement has not been measured' in text
        assert not re.search(r'(?:/Users/|/home/|[\w.+-]+@[\w.-]+\.[a-z]{2,}|https?://(?:github\.com|[^/]*github\.io)/)',html,re.I), ('Identifying path or owner link',name)
        assert not re.search(r'<meta\b[^>]*name=[\"\x27]author',html,re.I), name
        for url in doc.links:
            if urlsplit(url).path.endswith('.md'):
                assert url in doc.downloads, ('Markdown reading link',name,url)
        assert all(not urlsplit(url).scheme and not urlsplit(url).netloc for url in re.findall(r'(?:src|href)="([^"]+)"',html) if url.endswith(('.js','.css'))), name
    summary=pages['validation-reports.html']
    for name in (*LANGUAGES,'English'):
        slug=name.lower(); data=json.loads((ROOT/'validation/reports'/f'{slug}.json').read_text())
        html=pages[f'validation-{slug}.html']; doc=Document(html)
        assert table(COUNT_HEADERS,check_rows(data['checks']),name+' construction coverage','audit-counts') in html
        for split,s in data['splits'].items():
            assert table(COUNT_HEADERS,check_rows(s['checks']),name+' '+split+' construction coverage') in html
            assert s['source_sha256'] in html and s['target_sha256'] in html
        assert '../validation/reports/'+slug+'.json' in doc.downloads
        assert f'validation-{slug}.html' in Document(summary).links
        for rule in RULES:
            check=data['checks'][rule]
            for reason in check['reasons']: assert reason.split(':',1)[1] in html
    protocol=(ROOT/'validation/README.md').read_text()
    method=Document(pages['validation.html'])
    assert method.tags['pre']==protocol.count('```')//2
    for heading in re.findall(r'^## (.+)$',protocol,re.M): assert heading in method.text
    controls=pages['validation-english.html']
    assert 'audit-controls' in Document(controls).ids
    assert 'LDC2015T13' in controls
    print('Verified 11 validation HTML pages, all aggregate and split count tables, reason codes, hashes, local navigation, source downloads and anonymous page metadata. No audit or parsing scores were changed.')


if __name__=='__main__':main()
