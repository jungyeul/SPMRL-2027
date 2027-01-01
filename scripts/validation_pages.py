#!/usr/bin/env python3
"""Render the read-only structural audit as anonymous, static HTML pages.

Counts are read directly from the preserved audit JSON. No corpora or converter
are loaded, and neither audit reports nor parsing results are rewritten.
"""
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json
import re

LANGUAGES = ('Basque', 'French', 'German', 'Hebrew', 'Hungarian', 'Korean', 'Polish', 'Swedish')
RULES = ('verbal_projection', 'surface_subject', 'complement_domain', 'embedded_clause', 'coordination', 'nonverbal_predication')
SHORT = ('Verbal projection', 'Subject', 'Complement', 'Clause', 'Coordination', 'Nonverbal predicate')
PAGES = ['validation.html', 'validation-reports.html'] + ['validation-'+name.lower()+'.html' for name in (*LANGUAGES, 'English')]
NOTICE = ('These are linguistically motivated automatic checks. Flags identify candidates for review, not confirmed linguistic errors. '
          'Human linguistic validation remains future work, including adjudication of flagged and unresolved cases and sampling of automatically conforming cases. '
          'Independent annotator agreement has not been measured. Datasets, patches and existing parsing scores are unchanged.')


def number(value):
    return format(value, ',')


def percentage(value):
    return '—' if value is None else f'{value:.2f}%'


def link(url, label, download=False):
    return '<a href="'+escape(url, quote=True)+'"'+(' download' if download else '')+'>'+escape(label)+'</a>'


def table(headers, rows, label, ident=None):
    attrs = ' id="'+escape(ident, quote=True)+'"' if ident else ''
    return ('<div class="table-frame" tabindex="0" role="region" aria-label="'+escape(label, quote=True)+'"'+attrs+'><table><thead><tr>'
            +''.join('<th scope="col">'+escape(h)+'</th>' for h in headers)+'</tr></thead><tbody>'
            +''.join('<tr><th scope="row">'+row[0]+'</th>'+''.join('<td>'+cell+'</td>' for cell in row[1:])+'</tr>' for row in rows)
            +'</tbody></table></div>')


def sidebar(headings):
    return ('<aside class="contents"><nav aria-label="On this page"><p class="eyebrow">Structural validation</p><h2>On this page</h2><ol>'
            +''.join('<li>'+link('#'+ident, title)+'</li>' for ident,title in headings)
            +'</ol>'+link('validation-reports.html', 'All language reports')+'</nav></aside>')


def navigation():
    return ('<nav class="audit-navigation" aria-label="Validation reports">'
            +link('validation.html', 'Method')+' · '+link('validation-reports.html', 'Overview')+' · '
            +' · '.join(link('validation-'+name.lower()+'.html', name) for name in (*LANGUAGES, 'English'))+'</nav>')


def download_link(relative, label):
    return link('../validation/'+relative, label, True)


def title_block(title, subtitle):
    return '<div class="entry-title"><p class="eyebrow">Read-only audit · structural release v0.4</p><h1>'+escape(title)+'</h1><p class="subtitle">'+escape(subtitle)+'</p></div>'


def notice():
    return '<aside class="release-note" aria-label="Interpretation"><p>'+escape(NOTICE)+'</p></aside>'


def method_link(url):
    if urlsplit(url).scheme or urlsplit(url).netloc:
        return url
    if url == 'reports/summary.md': return 'validation-reports.html'
    for name in (*LANGUAGES, 'English'):
        if url == 'reports/'+name.lower()+'.md': return 'validation-'+name.lower()+'.html'
    return '../validation/'+url


def inline(text):
    parts, last = [], 0
    pattern = r'`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)|\*\*([^*]+)\*\*|\*([^*]+)\*'
    for match in re.finditer(pattern, text):
        parts.append(escape(text[last:match.start()]))
        if match[1] is not None: parts.append('<code>'+escape(match[1])+'</code>')
        elif match[2] is not None: parts.append(link(method_link(match[3]), match[2], match[3].endswith(('.json','.csv'))))
        elif match[4] is not None: parts.append('<strong>'+escape(match[4])+'</strong>')
        else: parts.append('<em>'+escape(match[5])+'</em>')
        last=match.end()
    return ''.join(parts)+escape(text[last:])


def method_content(root):
    """Render the protocol's restricted Markdown with escaped text and local links."""
    lines=(root/'validation/README.md').read_text().splitlines()
    assert lines[0]=='# Automatic structural validation'
    parts, headings, i = [], [], 1
    while i<len(lines):
        line=lines[i]
        if not line.strip(): i+=1; continue
        if line.startswith('## '):
            heading=line[3:]; ident=re.sub(r'[^a-z0-9]+','-',heading.lower()).strip('-')
            assert ident not in [key for key,_ in headings]
            headings.append((ident,heading)); parts.append('<h2 id="'+ident+'">'+escape(heading)+'</h2>'); i+=1; continue
        if line.startswith('```'):
            language=line[3:]; assert re.fullmatch(r'[a-z0-9_-]*',language)
            i+=1; code=[]
            while i<len(lines) and lines[i]!='```': code.append(lines[i]); i+=1
            assert i<len(lines), 'Unclosed protocol code fence'
            parts.append('<pre><code'+(' class="language-'+language+'"' if language else '')+'>'+escape('\n'.join(code)+'\n')+'</code></pre>'); i+=1; continue
        if line.startswith('|'):
            cells=lambda s:[cell.strip() for cell in s.strip().strip('|').split('|')]
            headers=cells(line); i+=1
            assert all(re.fullmatch(r':?-+:?',cell) for cell in cells(lines[i])); i+=1
            rows=[]
            while i<len(lines) and lines[i].startswith('|'):
                row=cells(lines[i]); assert len(row)==len(headers)
                rows.append([inline(cell) for cell in row]); i+=1
            parts.append(table(headers,rows,'Structural checks')); continue
        if line.startswith('- '):
            items=[]
            while i<len(lines) and lines[i].startswith('- '): items.append('<li>'+inline(lines[i][2:])+'</li>'); i+=1
            parts.append('<ul>'+''.join(items)+'</ul>'); continue
        paragraph=[]
        while i<len(lines) and lines[i].strip() and not lines[i].startswith(('## ','```','|','- ')):
            paragraph.append(lines[i]); i+=1
        assert paragraph, line
        parts.append('<p>'+inline(' '.join(paragraph))+'</p>')
    return '\n'.join(parts), headings


def check_rows(checks):
    return [[escape(c['description'])]+[number(c[field]) for field in ('candidates','automatically_assessed','conforming','flagged','exception','unresolved')]+[percentage(c['assessed_percent'])] for c in checks.values()]


COUNT_HEADERS=('Construction','Candidates','Assessed','Conforming','Flagged','Exceptions','Unresolved','Assessed coverage')


def overview(builder, reports):
    total=sum(reports[name.lower()]['sentences'] for name in LANGUAGES)
    rows=[]; coverage=[]
    for name in (*LANGUAGES,'English'):
        d=reports[name.lower()]
        cells=[link('validation-'+name.lower()+'.html', name+(' reference' if name=='English' else '')),number(d['sentences'])]
        coverage_cells=cells[:]
        for rule in RULES:
            c=d['checks'][rule]
            cells.append(number(c['flagged'])+' / '+number(c['automatically_assessed']) if c['automatically_assessed'] else '—')
            coverage_cells.append(percentage(c['assessed_percent']))
        rows.append(cells); coverage.append(coverage_cells)
    content=title_block('Structural validation reports','All eight v0.4 treebanks and an English PTB Revised reference')+navigation()+notice()
    content+='<p>The audit covers '+number(total)+' SPMRL sentences across the largest supplied training, development and test splits. English PTB Revised (LDC2015T13) supplies '+number(reports['english']['sentences'])+' separately audited reference sentences. It supplies hierarchical principles rather than an English word-order template.</p>'
    content+='<h2 id="flags-and-denominators">Flags and assessed instances</h2><p>Each cell gives <strong>flags / assessed construction instances</strong>, pooled across all three splits. Assessed means conforming plus flagged. A dash means no instances were assessed, not that the construction was validated. These are construction counts, not counts of distinct sentences or a ranking of language quality.</p>'
    content+=table(('Language','Sentences',*SHORT),rows,'Flags and assessed instances','audit-summary')
    content+='<h2 id="coverage">Assessed coverage</h2><p>Coverage is assessed instances divided by all declared candidates, including exceptions and unresolved cases. Zero coverage and an absent candidate inventory must remain visible. Missing or underspecified source evidence can prevent a decision even when a construction is present.</p>'
    content+=table(('Language','Sentences',*SHORT),coverage,'Assessed coverage by language','audit-coverage')
    content+='<h2 id="interpretation">Reading the reports</h2><p>Each language report provides the full four-way classification, evidence-alignment coverage, per-split counts, reason codes and a small set of word-free flagged locations. Recognized exceptions are retained separately. The source inventories and alignment policy limit what can be assessed automatically.</p><p>The English reference also has flags. Its counts are not a false-positive estimate. The controlled evaluation detected all 600 constructed faults, with 100 examples per check and unchanged words, order and POS. This tests those faults; it does not establish accuracy on all naturally occurring linguistic errors. See the '+link('validation-english.html#controls','English controls')+' and '+link('validation.html','full validation process')+'.</p>'
    content+='<h2 id="downloads">Counts and exact identities</h2><p>'+download_link('reports/summary.csv','CSV counts')+' · '+download_link('reports/manifest.json','Input, reference and implementation identities')+' · '+download_link('reports/summary.md','Download the Markdown summary')+'</p>'
    builder.page('validation-reports.html','Structural validation reports','<div class="validation-audit">'+content+'</div>',sidebar([('flags-and-denominators','Flags and denominators'),('coverage','Assessed coverage'),('interpretation','Reading the reports'),('downloads','Downloads')]))


def report_page(builder, name, data):
    slug=name.lower(); checks=data['checks']; english=slug=='english'
    headings=[('coverage','Construction coverage'),('splits','Splits and source evidence'),('findings','Reasons and review locations'),('structure-change','Extent of structural change')]
    if english: headings.append(('controls','English reference and controls'))
    headings.append(('identities','Exact identities and downloads'))
    content=title_block(name+' structural validation',number(data['sentences'])+' sentences · '+number(data['tokens'])+' overt terminals · train, development and test')+navigation()+notice()
    content+='<p>'+escape(data['profile_note'])+'</p>'
    if not english: content+='<p>'+link(slug+'.html','Read the '+name+' conversion guidelines and tree examples')+'.</p>'
    content+='<h2 id="coverage">Construction coverage</h2><p>Every candidate is classified as conforming, flagged, exception or unresolved. Assessed instances are conforming plus flagged; coverage divides assessed instances by candidates. Counts refer to construction instances. A dash indicates an undefined percentage.</p>'
    content+=table(COUNT_HEADERS,check_rows(checks),name+' construction coverage','audit-counts')
    content+='<h2 id="splits">Splits and source evidence</h2><p>Intrinsic checks cover every tree. Subject and complement checks also depend on independently aligned original annotations; their availability is recorded below. A missing dependency alignment does not remove a tree from the intrinsic checks.</p>'
    rows=[]
    for split,s in data['splits'].items():
        a=s['source_evidence_alignment']
        values=[escape(split.title()),number(s['sentences']),number(s['tokens'])]
        values += [number(a['native_dependency_sentences']),number(a['aligned']),number(a['unaligned_source_trees']),number(a['unaligned_dependency_sentences'])] if a else ['Not used','Not applicable','Not applicable','Not applicable']
        rows.append(values)
    content+=table(('Split','Trees','Terminals','Native dependency sentences','Aligned trees','Unaligned trees','Unaligned dependency sentences'),rows,name+' source evidence')
    if english: content+='<p>English subject evidence comes from retained SBJ functions; complement candidates use retained gold VP attachments. No external dependency conversion is used for this reference.</p>'
    for split,s in data['splits'].items():
        content+='<details><summary>'+escape(split.title())+' construction counts</summary>'+table(COUNT_HEADERS,check_rows(s['checks']),name+' '+split+' construction coverage')+'</details>'
    content+='<h2 id="findings">Reasons and review locations</h2><p>Reasons below retain the validator’s exact codes. Flagged cases are concerns to inspect against the sentence and original analysis. They have not been adjudicated as errors. Locations are a small stored illustration, not a random sample or a complete list.</p><p>Sentence ordinals start at 1 within each split. Terminal spans and governor offsets start at 0; spans exclude their right boundary. No sentence text or full trees are distributed in these reports.</p>'
    for rule in RULES:
        c=checks[rule]; rows=[]
        for reason,count in c['reasons'].items():
            status,code=reason.split(':',1)
            rows.append([escape(status.title()),'<code>'+escape(code)+'</code>',number(count)])
        content+='<details id="check-'+rule.replace('_','-')+'"><summary>'+escape(c['description'])+' — '+number(c['flagged'])+' flags, '+number(c['unresolved'])+' unresolved</summary>'
        content+=table(('Status','Reason code','Instances'),rows,c['description']+' reasons') if rows else '<p>No candidates were emitted under the declared evidence inventory. This is not a claim that the language lacks the construction.</p>'
        if c['evidence']:
            content+='<p>Evidence inventories: '+', '.join('<code>'+escape(k)+'</code> ('+number(v)+')' for k,v in c['evidence'].items())+'.</p>'
        if c['flag_examples']:
            examples=[]
            for e in c['flag_examples']:
                examples.append([escape(e['split']),number(e['sentence']),'['+str(e['span'][0])+', '+str(e['span'][1])+')','—' if e['governor'] is None else str(e['governor']),escape(e['role'] or '—'),escape(e['source_relation'] or '—'),'<code>'+escape(e['reason'])+'</code>'])
            content+=table(('Split','Sentence','Terminal span','Governor','Role','Native relation','Reason'),examples,c['description']+' flagged locations')
        content+='</details>'
    content+='<h2 id="structure-change">Extent of structural change</h2><p>These counts compare original and target internal brackets, excluding technical roots and POS preterminals. Annotation-layer nodes remain part of the original counts. Unlabelled bracket overlap uses multiplicity. It describes conversion extent; it is not parser F1, linguistic agreement or evidence that one annotation is preferable.</p>'
    rows=[]
    for split,s in data['splits'].items():
        c=s['structure_change']
        rows.append([escape(split.title()),number(c['source_internal_nodes']),number(c['target_internal_nodes']),number(c['matched_unlabelled_spans_with_multiplicity']),number(c['changed_tree_shapes']),percentage(100*c['unlabelled_bracket_f1'])])
    content+=table(('Split','Source nodes','Target nodes','Shared brackets','Changed tree shapes','Unlabelled overlap F1'),rows,name+' conversion extent')
    if english:
        identity=data['reference_identity']; controls=data['controlled_perturbations']
        content+='<h2 id="controls">English reference and controls</h2><p>The reference is <em>'+escape(identity['corpus'])+'</em>, '+escape(identity['catalogue_id'])+'. WSJ sections 02–21 supply training, section 22 development and section 23 test. Empty terminals and newly empty branches are removed; one TOP wrapper, overt order, native POS, functions and remaining brackets are retained. The source corpus and manual are obtained separately.</p>'
        content+='<p>'+escape(controls['selection'])+' '+escape(controls['interpretation'])+' Each original and perturbed instance is scored; words, order and POS must remain identical.</p>'
        rows=[]
        for rule,c in controls['constructions'].items():
            rows.append([escape(checks[rule]['description'])]+[number(c[k]) for k in ('selected','lexical_input_preserved','positive_conforming','perturbed_flagged')])
        content+=table(('Construction','Selected','Lexical input preserved','Original conforming','Perturbed flagged'),rows,'Controlled structural faults','audit-controls')
        content+='<p>The 26 behavioural tests additionally cover clause scope, SOV order, inversion, nominal gerunds, ambiguous obliques, multiword coordinators and UCP uncertainty. English flags are retained. In particular, unmodified English complement containment is expected from its gold VP evidence; the perturbations test the response to altered structure.</p>'
    content+='<h2 id="identities">Exact identities and downloads</h2><p>Protocol <code>'+escape(data['protocol'])+'</code>; target <code>'+escape(data['target_release'])+'</code>. The JSON preserves full split counts, reason codes, root checks, category inventories, evidence coverage and source/target hashes. The global manifest pins original files, the English release, audit code, profiles and unchanged parsing results.</p>'
    rows=[]
    for split,s in data['splits'].items(): rows.append([escape(split.title()),'<code>'+escape(s['source_sha256'])+'</code>','<code>'+escape(s['target_sha256'])+'</code>'])
    content+=table(('Split','Source SHA-256','Target SHA-256'),rows,name+' exact tree identities')
    content+='<p>'+download_link('reports/'+slug+'.json','Download complete JSON report')+' · '+download_link('reports/'+slug+'.md','Download Markdown report')+' · '+download_link('reports/manifest.json','Download global identity manifest')+'</p>'
    builder.page('validation-'+slug+'.html',name+' structural validation','<div class="validation-audit">'+content+'</div>',sidebar(headings))


def build_validation_pages(builder, root):
    reports={name.lower():json.loads((root/'validation/reports'/f'{name.lower()}.json').read_text()) for name in (*LANGUAGES,'English')}
    body,headings=method_content(root)
    intro=title_block('Automatic structural validation','Penn-style principles, English reference, independent evidence and reproducible checks')+navigation()+notice()
    intro+='<p class="metadata">'+download_link('README.md','Download protocol source')+' · '+link('validation-reports.html','Open the per-language reports')+'</p>'
    builder.page('validation.html','Automatic structural validation','<div class="validation-audit">'+intro+'<article class="guideline">'+body+'</article></div>',sidebar(headings))
    overview(builder,reports)
    for name in (*LANGUAGES,'English'): report_page(builder,name,reports[name.lower()])
    sources=[root/'validation/README.md']+sorted((root/'validation/reports').glob('*'))
    return {'pages':PAGES,'protocol':reports['english']['protocol'],'target_release':reports['basque']['target_release'],
            'source_sha256':{str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest() for p in sources if p.is_file()}}


def validation_dependencies(root):
    """Keep downloads and data-free checks usable in the standalone site export."""
    paths={root/'validation/README.md',root/'configs/predicate-domains-v1.json',root/'scripts/check_structural_validation.py',root/'tests/test_structural_validation.py'}
    paths.update((root/'validation').glob('*.py'))
    paths.add(root/'validation/profiles.json')
    paths.update(p for p in (root/'validation/reports').glob('*') if p.is_file())
    manifest=json.loads((root/'validation/reports/manifest.json').read_text())
    paths.update(root/p for p in manifest['existing_parsing_results_sha256'] if (root/p).is_file())
    paths.update((root/'results').glob('full-v04*'))
    return sorted(paths)
