#!/usr/bin/env python3
"""Build the static eight-language guidelines from the preserved LaTeX source.

Uses only the standard library. Tree graphics are committed SVGs, generated
separately by render_guideline_trees.py using the exact Forest environments.
"""
from collections import Counter
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import argparse
import gzip
import json
import re
import shutil
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'docs'
SOURCE = SITE / 'source/guidelines.tex'
TITLE = 'Harmonised Penn-style SPMRL'
REPO = 'baseline.html'
LANGUAGES = ['Basque', 'French', 'German', 'Hebrew', 'Hungarian', 'Korean', 'Polish', 'Swedish']
CITATIONS = {
 'seddah-etal-2013-SPMRL': ('Seddah et al.', '2013'),
 'seddah-etal-2014-SPMRL': ('Seddah et al.', '2014'),
 'marcus-etal-1993-building': ('Marcus et al.', '1993'),
 'bies-EtAl:1995': ('Bies et al.', '1995'),
 'vadas-curran-2007-adding': ('Vadas and Curran', '2007'),
 'abeille-clement-toussenel:2003': ('Abeillé et al.', '2003'),
}


def uncomment(text):
    return re.sub(r'(?<!\\)%[^\n]*', '', text)


def group(s, pos):
    while pos < len(s) and s[pos].isspace(): pos += 1
    assert s[pos] == '{', s[pos:pos+100]
    start = pos + 1
    depth = 1
    pos += 1
    while pos < len(s):
        if s[pos] == '\\':
            pos += 2
            continue
        if s[pos] == '{': depth += 1
        elif s[pos] == '}':
            depth -= 1
            if depth == 0: return s[start:pos], pos + 1
        pos += 1
    raise ValueError('Unclosed LaTeX group')


def argument(s, command):
    m = re.search(r'\\' + command + r'\b', s)
    assert m, command
    return group(s, m.end())[0]


def environments(s, env):
    pattern = r'\\begin\{' + env + r'\}(?:\[[^\]]*\])?.*?\\end\{' + env + r'\}'
    return list(re.finditer(pattern, s, re.S))


def source_body():
    return uncomment(SOURCE.read_text()).split(r'\begin{document}', 1)[1].split(r'\end{document}', 1)[0]


def forest_content(figure):
    return re.search(r'\\begin\{forest\}(.*?)\\end\{forest\}', figure, re.S).group(1).strip()


def figure_key(figure):
    return re.findall(r'\\label\{([^}]+)\}', figure)[-1].removeprefix('fig:')


def split_outer(s, delimiter):
    out, start, depth, i = [], 0, 0, 0
    while i < len(s):
        if depth == 0 and s.startswith(delimiter, i):
            out.append(s[start:i].strip()); i += len(delimiter); start = i; continue
        if s[i] == '\\': i += 2; continue
        if s[i] == '{': depth += 1
        elif s[i] == '}': depth -= 1
        assert depth >= 0
        i += 1
    out.append(s[start:].strip())
    return out


class Plain(HTMLParser):
    def __init__(self, s):
        super().__init__(); self.parts = []; self.feed(s)
    def handle_data(self, s): self.parts.append(s)
    @property
    def text(self): return ''.join(self.parts)


def root_entry(filename):
    """Support root URLs when Pages serves the repository rather than docs/."""
    target = 'docs/' if filename == 'index.html' else 'docs/' + filename
    if filename == 'index.html':
        title = TITLE
    elif filename == 'data-patches.html':
        title = 'Data patches'
    elif filename == 'baseline.html':
        title = 'Baseline and reproduction'
    elif filename == 'validation.html':
        title = 'Automatic structural validation'
    elif filename == 'validation-reports.html':
        title = 'Structural validation reports'
    elif filename.startswith('validation-'):
        title = filename.removeprefix('validation-').removesuffix('.html').capitalize()+' structural validation'
    else:
        title = filename[:-5].capitalize()+' guidelines'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>location.replace({json.dumps(target)} + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={target}">
<title>{escape(title)}</title>
</head>
<body>
<p><a href="{target}">Read the {escape(title)}.</a></p>
</body>
</html>
'''


def markdown_inline(text):
    """Render the code and links used by the baseline's Markdown source."""
    parts, last = [], 0
    for token in re.finditer(r'`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)', text):
        parts.append(escape(text[last:token.start()]))
        if token[1] is not None:
            parts.append('<code>'+escape(token[1])+'</code>')
        else:
            parts.append('<a href="'+escape(token[3], quote=True)+'">'+escape(token[2])+'</a>')
        last = token.end()
    return ''.join(parts)+escape(text[last:])


def baseline_content():
    """Build static HTML from the existing baseline text without extra packages."""
    lines = (SITE/'baseline.md').read_text().splitlines()
    assert lines[0] == '# Baseline and reproduction'
    parts, headings, index, section = [], [], 1, 'Baseline'
    def cells(line):
        return [cell.strip() for cell in line.strip().strip('|').split('|')]
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if line.startswith('```'):
            language = line[3:].strip()
            assert re.fullmatch(r'[a-z0-9_-]*', language)
            index += 1
            code = []
            while index < len(lines) and lines[index] != '```':
                code.append(lines[index]); index += 1
            assert index < len(lines), 'Unclosed baseline code fence'
            parts.append('<pre><code'+(' class="language-'+language+'"' if language else '')+'>'+escape('\n'.join(code)+'\n')+'</code></pre>')
            index += 1
            continue
        if line.startswith('## '):
            section = line[3:].strip()
            anchor = re.sub(r'[^a-z0-9]+', '-', section.lower()).strip('-')
            assert anchor not in [ident for ident, title in headings]
            headings.append((anchor, section))
            parts.append('<h2 id="'+anchor+'">'+escape(section)+'</h2>')
            index += 1
            continue
        if line.startswith('|'):
            header = cells(line)
            assert index+1 < len(lines)
            separator = cells(lines[index+1])
            assert len(separator) == len(header) and all(re.fullmatch(r':?-+:?', c) for c in separator)
            index += 2
            rows = []
            while index < len(lines) and lines[index].startswith('|'):
                row = cells(lines[index]); assert len(row) == len(header)
                rows.append('<tr><th scope="row">'+markdown_inline(row[0])+'</th>'+''.join('<td>'+markdown_inline(c)+'</td>' for c in row[1:])+'</tr>')
                index += 1
            parts.append('<div class="table-frame" tabindex="0" role="region" aria-label="'+escape(section, quote=True)+'"><table><thead><tr>'+''.join('<th scope="col">'+markdown_inline(c)+'</th>' for c in header)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')
            continue
        paragraph = []
        while index < len(lines) and lines[index].strip() and not lines[index].startswith(('## ', '```', '|')):
            paragraph.append(lines[index]); index += 1
        parts.append('<p>'+markdown_inline(' '.join(paragraph))+'</p>')
    return '\n'.join(parts), headings


def baseline_dependencies():
    """Include the linked configuration records in a standalone site export."""
    paths = {SITE/'baseline.md'}
    for match in re.finditer(r'\[[^\]]+\]\(([^)]+)\)', (SITE/'baseline.md').read_text()):
        url = urlsplit(match[1])
        if url.scheme or url.netloc:
            continue
        path = (SITE/unquote(url.path)).resolve()
        assert path.is_relative_to(ROOT.resolve()) and path.is_file(), match[1]
        if not path.is_relative_to(SITE.resolve()):
            paths.add(path)
    return sorted(paths)


class Builder:
    def __init__(self):
        self.body = source_body()
        self.refs = {}
        self.tables = environments(self.body, 'table')
        self.figures = environments(self.body, 'figure')
        self.examples = environments(self.body, 'exe')
        self.tokens = Counter()
        self.outputs = {}
        self.search = []
        self.section_number = ''
        self.subsection_number = 0
        self.current_page = 'index.html'
        self.figure_data = {}
        contrast_path = SITE/'source/structural-contrasts.json'
        notes_path = SITE/'source/structural-contrast-notes.json'
        self.contrasts = {}
        self.contrast_notes = json.loads(notes_path.read_text()) if notes_path.exists() else {}
        if contrast_path.exists():
            records = json.loads(contrast_path.read_text())
            assert isinstance(records, list), 'Structural contrast records must be a list'
            self.contrasts = {item['language'].lower(): item for item in records}
            assert len(self.contrasts) == len(records), 'Duplicate contrast language'
        for env, items, prefix in [('table', self.tables, 'Table'), ('figure', self.figures, 'Figure'), ('exe', self.examples, 'Example')]:
            for n, match in enumerate(items, 1):
                text = match.group()
                labels = re.findall(r'\\label\{([^}]+)\}', text)
                lang = next(m.group(1).lower() for m in reversed(list(re.finditer(r'\\section\{([^}]+)\}', self.body[:match.start()]))))
                for label in labels:
                    suffix = ''
                    if env == 'figure' and label != labels[-1]:
                        if figure_key(text).startswith('contrast-'):
                            suffix = 'a' if label.endswith('-original') else 'b' if label.endswith(('-alt-v2', '-alt_v2', '-alt')) else 'c'
                        else:
                            suffix = 'a' if label.endswith('-harm') else 'b'
                    self.refs[label] = (f'{lang}.html#{label}', f'{n}{suffix}', prefix)
        for n, lang in enumerate(LANGUAGES, 1):
            self.refs[f'sec:{lang.lower()}'] = (f'{lang.lower()}.html', str(n), 'Section')

    def inline(self, s, code=False):
        out, at = [], 0
        while at < len(s):
            c = s[at]
            if c == '{':
                value, at = group(s, at); out.append(self.inline(value, code)); continue
            if c == '}': raise ValueError('Unexpected group end: ' + s)
            if c == '~': out.append(' '); at += 1; continue
            if c != '\\':
                out.append(escape(c)); at += 1; continue
            at += 1
            if at < len(s) and not s[at].isalpha():
                out.append('<br>' if s[at] == '\\' else escape(s[at])); at += 1; continue
            m = re.match(r'[A-Za-z]+', s[at:]); assert m
            cmd = m[0]; at += len(cmd)
            if cmd in {'texttt', 'textbf', 'textit', 'textsf', 'shortstack'}:
                value, at = group(s, at)
                tag = {'texttt':'code','textbf':'strong','textit':'em','textsf':'span','shortstack':'span'}[cmd]
                out.append(f'<{tag}>' + self.inline(value, cmd == 'texttt') + f'</{tag}>')
            elif cmd == 'citep':
                value, at = group(s, at)
                cites = []
                for key in value.split(','):
                    key = key.strip(); author, year = CITATIONS[key]
                    cites.append(f'<a href="references.html#{escape(key, quote=True)}">{escape(author)}, {year}</a>')
                out.append('(' + '; '.join(cites) + ')')
            elif cmd in {'ref', 'subref'}:
                key, at = group(s, at); href, number, _ = self.refs[key]
                out.append(f'<a href="{escape(href, quote=True)}">{number}</a>')
            elif cmd == 'url':
                value, at = group(s, at)
                assert value.startswith('https://')
                out.append(f'<a href="{escape(value, quote=True)}">{escape(value)}</a>')
            elif cmd == 'footnote':
                value, at = group(s, at); out.append('<span class="footnote"> (' + self.inline(value) + ')</span>')
            elif cmd == 'label':
                _, at = group(s, at)
            elif cmd == 'textbackslash': out.append('\\')
            elif cmd in {'noindent', 'par', 'smallskip', 'medskip', 'footnotesize', 'normalsize', 'singlespacing'}: pass
            else: raise ValueError('Unsupported prose command: ' + cmd + ' in ' + s[:120])
        text = ''.join(out)
        return text if code else text.replace('---', '—').replace('--', '–')

    def plain(self, s): return Plain(self.inline(s)).text

    def table(self, text):
        label = re.findall(r'\\label\{([^}]+)\}', text)[-1]
        _, number, _ = self.refs[label]
        caption = self.inline(argument(text, 'caption'))
        tab = re.search(r'\\begin\{tabular\}(.*?)\\end\{tabular\}', text, re.S).group(1)
        _, pos = group(tab, 0)
        tab = tab[pos:]
        head, tail = tab.split(r'\midrule', 1)
        head = head.replace(r'\toprule', '').strip()
        tail = tail.replace(r'\bottomrule', '').strip()
        def rows(part):
            return [[self.inline(c.strip()) for c in split_outer(row, '&')] for row in split_outer(part, r'\\') if row.strip()]
        headers, body = rows(head), rows(tail)
        width = len(headers[0])
        assert all(len(row) == width for row in headers + body), label
        self.tokens['table_rows'] += len(body)
        h = ''.join('<tr>' + ''.join('<th scope="col">'+v+'</th>' for v in row) + '</tr>' for row in headers)
        b = ''.join('<tr><th scope="row">'+row[0]+'</th>'+''.join('<td>'+v+'</td>' for v in row[1:])+'</tr>' for row in body)
        return f'<div class="table-frame" tabindex="0" role="region" aria-labelledby="caption-{label}"><table id="{label}"><caption id="caption-{label}"><span>Table {number}.</span> {caption}</caption><thead>{h}</thead><tbody>{b}</tbody></table></div>'

    def example(self, text):
        label = re.findall(r'\\label\{([^}]+)\}', text)[0]
        _, number, _ = self.refs[label]
        blocks = []
        for m in re.finditer(r'\\(glll|gll)\s+(.*?)(?=\\glll?\b|\\trans\b)', text, re.S):
            tiers = 3 if m[1] == 'glll' else 2
            lines = split_outer(m[2], r'\\')[:tiers]
            assert len(lines) == tiers
            words = [re.findall(r'\\textit\{[^}]*\}|[^\s]+', line.strip()) for line in lines]
            assert len({len(t) for t in words}) == 1, (label, words)
            cols = []
            for col in zip(*words):
                cols.append('<li>' + ''.join('<span class="'+('form' if i == 0 else 'romanisation' if tiers == 3 and i == 1 else 'gloss')+'">'+self.inline(cell)+'</span>' for i, cell in enumerate(col)) + '</li>')
            blocks.append('<ol class="gloss-line" aria-label="Word-aligned sentence and gloss">'+''.join(cols)+'</ol>')
        translation = text.split(r'\trans', 1)[1].split(r'\end{exe}')[0].strip()
        translation = translation.removeprefix('`').removesuffix("'")
        return f'<div class="example" id="{label}"><p class="example-number">Example {number}</p>'+''.join(blocks)+'<p class="translation">“'+self.inline(translation)+'”</p></div>'

    def brackets(self, forest):
        roots, stack = [], []
        for line in forest.splitlines():
            m = re.match(r'(\s*)\[\{(\\(?:textsf|textit|shortstack)\b.*)', line)
            if not m: continue
            depth = len(m[1]); value, _ = group(line, line.index('{'))
            html = self.inline(value)
            label = Plain(html.replace('<br>', '')).text
            node = [label, []]
            while stack and stack[-1][0] >= depth: stack.pop()
            if stack: stack[-1][1][1].append(node)
            else: roots.append(node)
            stack.append((depth, node))
        assert len(roots) == 2, len(roots)
        def tree(n):
            label, children = n
            return '(' + label + ' ' + ' '.join(tree(c) if c[1] else c[0] for c in children) + ')' if children else label
        return [tree(n) for n in roots]

    def figure(self, text):
        label = re.findall(r'\\label\{([^}]+)\}', text)[-1]
        _, number, _ = self.refs[label]
        key = figure_key(text)
        if key.startswith('contrast-'):
            return self.contrast(text)
        asset = f'assets/trees/{key}.svg'
        svg = ET.parse(SITE / asset).getroot()
        meta = json.loads(svg.find('{http://www.w3.org/2000/svg}metadata').text)
        forest = forest_content(text)
        assert meta['forest_sha256'] == sha256(forest.encode()).hexdigest(), 'Regenerate SVG: ' + key
        caption = self.inline(argument(text, 'caption'))
        trees = self.brackets(forest)
        caption_plain = self.plain(argument(text, 'caption'))
        self.figure_data[key] = {'kind':'paired','number':int(number),'forest_sha256':meta['forest_sha256'],'display_brackets':trees}
        return f'''<figure class="paired-tree" id="{label}"><div class="figure-toolbar"><span>Harmonised above · original below</span><div><button type="button" data-fit="tree-{key}" aria-pressed="false">Fit to width</button><a href="{asset}" download>Download SVG</a></div></div><div class="tree-frame" id="tree-{key}" tabindex="0" role="region" aria-label="Scrollable aligned trees"><img src="{asset}" width="{svg.get('width')}" height="{svg.get('height')}" loading="lazy" alt="{escape(caption_plain,quote=True)} Harmonised tree above; original tree below; dashed lines align terminals."></div><figcaption><strong>Figure {number}.</strong> {caption}</figcaption><details><summary>Read the displayed trees in bracket notation</summary><p>These transcriptions retain the figure's labels and display forms; inline feature bundles are omitted and Hebrew/Korean forms are romanised.</p><h4 id="{label}-harm">Penn-style</h4><pre><code>{escape(trees[0])}</code></pre><h4 id="{label}-original">Original</h4><pre><code>{escape(trees[1])}</code></pre></details></figure>'''

    def contrast(self, text):
        label = re.findall(r'\\label\{([^}]+)\}', text)[-1]
        _, number, _ = self.refs[label]
        language = figure_key(text).removeprefix('contrast-')
        if language not in self.contrasts:
            raise SystemExit('Missing structural contrast record for ' + language + '. Create docs/source/structural-contrasts.json before building.')
        data = self.contrasts[language]
        key = data['key']
        if key not in self.contrast_notes:
            raise SystemExit('Missing editorial contrast notes for ' + key)
        notes = self.contrast_notes[key]
        forests = [m.group(1).strip() for m in re.finditer(r'\\begin\{forest\}(.*?)\\end\{forest\}', text, re.S)]
        panels = data['panels']
        assert len(forests) == len(panels) == 3, language
        assert [p['condition'] for p in panels] == ['original', 'alt_v2', 'penn'], language
        legend = '<ul class="contrast-legend" aria-label="How structural changes are marked"><li><span class="legend-key context" aria-hidden="true"></span><strong>Context</strong> — source and shared structure</li><li><span class="legend-key domain" aria-hidden="true"></span><strong>New or regrouped domain</strong> — highlighted predicate or clause projection</li><li><span class="legend-key attachment" aria-hidden="true"></span><strong>Changed attachment</strong> — a dependent has a different parent</li></ul>'
        rendered = []
        panel_records = []
        conditions = {'original':'Source analysis', 'alt_v2':'Source phrasal groupings after normalisation', 'penn':'Structural changes highlighted'}
        NS = '{http://www.w3.org/2000/svg}'
        for panel, forest in zip(panels, forests, strict=True):
            condition = panel['condition']
            expected = sha256(forest.encode()).hexdigest()
            assert panel['forest_sha256'] == expected, ('Contrast Forest changed; regenerate', key, condition)
            asset = panel['asset']
            assert asset.startswith('assets/contrasts/') and asset.endswith('.svg'), asset
            path = SITE/asset
            if not path.is_file():
                raise SystemExit('Missing structural contrast SVG: ' + str(path.relative_to(ROOT)))
            svg = ET.parse(path).getroot()
            meta = json.loads(svg.find(NS+'metadata').text)
            assert meta['forest_sha256'] == expected, ('Contrast SVG does not match Forest', key, condition)
            width, height = svg.get('width'), svg.get('height')
            assert float(width) > 0 and float(height) > 0
            assert abs(float(width)-float(panel['width'])) < .02 and abs(float(height)-float(panel['height'])) < .02
            frame = f'contrast-tree-{key}-{condition}'
            accessible = f"{panel['title']} analysis of {language.capitalize()}, {data['split']} sentence {data['sentence_index']}. All three panels use the same reading direction. {notes['headline']}"
            rendered.append(f'<section class="contrast-panel {condition}" aria-labelledby="{frame}-heading"><div class="contrast-panel-heading"><div><h3 id="{frame}-heading">{escape(panel["title"])}</h3><p>{conditions[condition]}</p></div><div class="figure-controls"><button type="button" data-fit="{frame}" aria-pressed="false">Fit to width</button><a href="{asset}" download>Download SVG</a></div></div><div class="tree-frame" id="{frame}" tabindex="0" role="region" aria-label="Scrollable {escape(panel["title"],quote=True)} tree"><img src="{asset}" width="{width}" height="{height}" loading="lazy" alt="{escape(accessible,quote=True)}"></div></section>')
            panel_records.append({'condition':condition,'asset':asset,'forest_sha256':expected})
        caption = self.inline(argument(text, 'caption'))
        shown = []
        native = []
        for panel in panels:
            condition = panel['condition']
            shown.append('<h4>'+escape(panel['title'])+'</h4><pre><code>'+escape(data['displays'][condition])+'</code></pre>')
            source_key = {'original':'source_original','alt_v2':'source_alt_v2','penn':'source_penn'}[condition]
            native.append('<h4>'+escape(panel['title'])+'</h4><pre dir="ltr"><code>'+escape(data[source_key])+'</code></pre>')
        self.figure_data[figure_key(text)] = {'kind':'three-way','number':int(number),'language':language,'example_key':key,'panels':panel_records,'display_brackets':[data['displays'][p['condition']] for p in panels],'changed_nodes':data['changed_nodes'],'changed_attachments':data.get('changed_attachments',[])}
        example_ref = self.refs['ex:'+key][0]
        return f'<figure class="structural-contrast" id="{label}"><div class="contrast-intro"><p class="eyebrow">Original → structure-preserving SPMRL → Penn-style</p><p>Read all three trees in the same direction. Compare constituent membership and parent–child attachment, alongside the category names.</p><p class="metadata">{language.capitalize()} · {escape(data["split"])} sentence {data["sentence_index"]} · <a href="{example_ref}">Full sentence, gloss and translation</a></p>{legend}</div><div class="contrast-panels">'+''.join(rendered)+f'</div><figcaption><strong>Figure {number}.</strong> {caption}</figcaption><details class="contrast-brackets"><summary>Read the displayed analyses in bracket notation</summary><p>The display uses the same selected sentence and the registered romanisation where applicable. Any collapsed context is identified in the diagram.</p>'+''.join(shown)+'</details><details class="contrast-brackets native-brackets"><summary>Inspect the complete released trees with native words and XPOS</summary><p>These are the original, structure-preserving SPMRL and Penn-style trees for the same sentence. Source feature bundles remain in this transcription; the diagrams use the documented display simplification.</p>'+''.join(native)+'</details></figure>'

    def blocks(self, s):
        parts = []
        while s.strip():
            s = s.lstrip()
            if s.startswith('{'):
                value, pos = group(s, 0)
                parts.append(self.blocks(value))
                s = s[pos:]; continue
            if s.startswith(r'\begin{'):
                env = re.match(r'\\begin\{([^}]+)\}', s)[1]
                assert env in {'table', 'figure', 'exe'}, env
                match = environments(s, env)[0]
                assert match.start() == 0
                parts.append(getattr(self, env if env != 'exe' else 'example')(match.group()))
                s = s[match.end():]; continue
            if s.startswith(r'\subsection'):
                title, pos = group(s, len(r'\subsection'))
                self.subsection_number += 1
                ident = 'section-' + str(self.subsection_number)
                full = f'{self.section_number}.{self.subsection_number}'
                parts.append(f'<h2 id="{ident}"><span class="section-number">{full}</span> {self.inline(title)}</h2>')
                self.search.append({'title': self.plain(title), 'url':self.current_page+'#'+ident, 'language':LANGUAGES[int(self.section_number)-1], 'number':full})
                s = s[pos:]; continue
            m = re.match(r'\\(?:label\{[^}]+\}|maketitle|tableofcontents|doublespacing|clearpage|footnotesize|singlespacing)\s*',s)
            if m: s = s[m.end():]; continue
            if s.startswith(r'\bibliographystyle'): break
            end = re.search(r'\n\s*\n', s)
            text = s[:end.start()] if end else s
            assert not re.search(r'\\(?:begin|subsection)\b', text), text[:180]
            parts.append('<p>'+self.inline(re.sub(r'\s*\n\s*',' ',text.strip()))+'</p>')
            s = s[end.end():] if end else ''
        return '\n'.join(parts)

    def page(self, filename, title, content, sidebar=''):
        language_nav = ''.join(f'<a href="{l.lower()}.html"'+(' aria-current="page"' if filename == l.lower()+'.html' else '')+'>'+l+'</a>' for l in LANGUAGES)
        html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)} | SPMRL harmonisation</title><meta name="description" content="Penn-style SPMRL harmonisation guidelines, structural release v0.4. Original and harmonised analyses, label mappings, predicate–argument structures and sentence examples."><meta name="color-scheme" content="light"><link rel="stylesheet" href="assets/guidelines.css"><script src="assets/guidelines.js" defer></script></head>
<body><a class="skip" href="#main">Skip to content</a><header class="mast"><nav class="shell" aria-label="Main navigation"><a class="brand" href="index.html">SPMRL harmonisation</a><div class="nav-links"><a href="index.html#languages">Languages</a><a href="index.html#principles">Conversion principles</a><a href="index.html#search">Find a construction</a><a href="data-patches.html">Data patches</a><a href="references.html">References</a><a href="{REPO}">Baseline</a><a href="validation.html">Validation</a><a href="validation-reports.html">Language reports</a></div></nav></header>
<div class="shell layout">{sidebar}<main id="main">{content}</main></div>
<footer><div class="shell"><p>{TITLE} · Structural release v0.4</p><nav aria-label="Language guidelines">{language_nav}</nav><div class="footer-links"><a href="source/guidelines.tex" download>LaTeX source</a><a href="source/references.bib" download>BibTeX</a><a href="data-patches.html">Reconstruct the data</a><a href="{REPO}">Code and reproduction</a><a href="validation.html">Validation process</a><a href="validation-reports.html">Language reports</a></div></div></footer></body></html>'''
        self.outputs[SITE/filename] = html

    def build(self):
        sections = list(re.finditer(r'\\section\{([^}]+)\}', self.body))
        assert [m[1] for m in sections] == LANGUAGES
        intro = self.blocks(self.body[:sections[0].start()])
        for n, start in enumerate(sections, 1):
            lang = start[1]; slug = lang.lower()
            self.current_page = slug+'.html'; self.section_number = str(n); self.subsection_number = 0
            text = self.body[start.end():sections[n].start() if n < len(sections) else len(self.body)]
            first = len(self.search)
            content = self.blocks(text)
            topics = self.search[first:]
            for i, topic in enumerate(topics):
                a = content.find('<h2 id="section-'+str(i+1)+'"')
                b = content.find('<h2 id="section-'+str(i+2)+'"', a+1)
                plain = Plain(content[a:b if b >= 0 else len(content)]).text
                topic['text'] = re.sub(r'\s+', ' ', plain)
            toc = ''.join(f'<li><a href="#{t["url"].split("#")[1]}">{escape(t["title"])}</a></li>' for t in topics)
            sidebar = f'<aside class="contents"><nav aria-label="On this page"><p class="eyebrow">{lang}</p><h2>On this page</h2><ol>{toc}</ol><a class="source-link" href="index.html">All eight languages</a></nav></aside>'
            prev = LANGUAGES[n-2] if n > 1 else None
            nxt = LANGUAGES[n] if n < 8 else None
            neighbors = ''.join(f'<a href="{l.lower()}.html"><small>{direction}</small>{l}</a>' for l,direction in [(prev,'Previous language'),(nxt,'Next language')] if l)
            self.page(slug+'.html', lang+' conversion guidelines', f'<div class="entry-title"><p class="eyebrow">Language {n} / 8 · v0.4</p><h1>{lang}</h1><p class="subtitle">Original analyses and Penn-style conversion</p><p class="contrast-jump"><a href="#fig:contrast-{slug}">Compare original, structure-preserving SPMRL and Penn-style structure</a> · <a href="validation-{slug}.html">Structural validation report</a></p></div><article class="guideline">{content}</article><nav class="neighbors" aria-label="Other languages">{neighbors}</nav>', sidebar)
        cards = []
        for n,l in enumerate(LANGUAGES,1):
            count = sum(1 for f in self.figures if figure_key(f.group()).startswith(l.lower()+'-'))
            cards.append(f'<li><a href="{l.lower()}.html"><span class="language-number">0{n}</span><h3>{l}</h3><span>{count} complete paired examples<br>+ a three-way structural comparison</span></a></li>')
        items = ''.join(f'<li data-search="{escape(t["language"]+" "+t["title"]+" "+t["text"],quote=True)}"><a href="{t["url"]}"><span>{t["language"]} · {t["number"]}</span><strong>{escape(t["title"])}</strong></a></li>' for t in self.search)
        home = f'''<section class="hero"><p class="eyebrow">Eight languages · Penn-style constituency harmonisation</p><h1>{TITLE}</h1><p class="lead">How source-specific phrase structures become a shared Penn-style representation, explained through their categories, grammatical functions and predicate–argument relations.</p><p class="release">Structural release <code>0.4-predicate-domains-v1</code></p><div class="hero-links"><a href="#languages">Read the language guidelines</a><a href="data-patches.html">Reconstruct the data</a><a href="source/guidelines.tex" download>Download the LaTeX source</a></div></section>
<section class="home-section" id="languages"><h2>Language guidelines</h2><p>Each chapter compares original SPMRL, structure-preserving SPMRL and Penn-style structural harmonisation, with changed domains and attachments highlighted, followed by label mappings, full sentence examples and construction inventories.</p><ul class="language-grid">{''.join(cards)}</ul></section>
<section class="home-section" id="validation"><h2>Automatic structural validation</h2><p>An independent, read-only audit checks declared Penn-style principles across all eight retained v0.4 treebanks, using English PTB Revised as the reference. The reports distinguish conforming instances, review flags, recognized exceptions and unresolved cases, with assessed coverage for each construction. Human linguistic validation remains future work; flag counts are not linguistic error rates. Datasets and parsing scores are unchanged.</p><p><a href="validation.html">Read the validation process</a> · <a href="validation-reports.html">Open all eight language reports and the English reference</a></p></section>
<section class="home-section" id="principles"><h2>Scope and conversion principles</h2>{intro}</section>
<section class="home-section" id="search"><h2>Find a construction</h2><form role="search"><label for="search-input">Search languages, phrase labels, constructions or examples</label><div class="search-field"><input id="search-input" type="search" name="q" placeholder="For example, NP-OBJ, copula, nominalisation" autocomplete="off"><button type="reset">Clear</button></div></form><p id="search-count" class="metadata" aria-live="polite">{len(self.search)} construction and inventory entries</p><p id="no-results" hidden>No matching entry. Try another phrase label or construction.</p><ul class="search-results">{items}</ul></section>'''
        self.page('index.html', TITLE, home)
        self.references()
        self.data_patches()
        self.baseline()
        from validation_pages import build_validation_pages
        validation = build_validation_pages(self, ROOT)
        manifest = {'title':TITLE,'release':'0.4-predicate-domains-v1','source_sha256':sha256(SOURCE.read_bytes()).hexdigest(),'languages':LANGUAGES,'pages':['index.html']+[l.lower()+'.html' for l in LANGUAGES]+['references.html','data-patches.html','baseline.html']+validation['pages'],'validation':validation,'baseline_source_sha256':sha256((SITE/'baseline.md').read_bytes()).hexdigest(),'figures':self.figure_data,'tables':len(self.tables),'table_body_rows':self.tokens['table_rows'],'examples':len(self.examples),'construction_entries':len(self.search),'paired_figures':sum(v['kind']=='paired' for v in self.figure_data.values()),'comparison_figures':sum(v['kind']=='three-way' for v in self.figure_data.values()),'comparison_images':sum(len(v['panels']) for v in self.figure_data.values() if v['kind']=='three-way')}
        self.outputs[SITE/'guidelines-manifest.json'] = json.dumps(manifest, ensure_ascii=False, indent=2)+'\n'
        for filename in manifest['pages']:
            self.outputs[ROOT/filename] = root_entry(filename)
        return self.outputs

    def baseline(self):
        content, headings = baseline_content()
        toc = ''.join('<li><a href="#'+ident+'">'+escape(title)+'</a></li>' for ident,title in headings)
        sidebar = '<aside class="contents"><nav aria-label="On this page"><p class="eyebrow">Reproduction</p><h2>On this page</h2><ol>'+toc+'</ol><a class="source-link" href="index.html">All eight languages</a></nav></aside>'
        title = '<div class="entry-title"><p class="eyebrow">Parser, training and evaluation</p><h1>Baseline and reproduction</h1><p class="metadata"><a href="baseline.md" download>Download the Markdown source</a></p></div>'
        self.page('baseline.html', 'Baseline and reproduction', title+'<article class="guideline">'+content+'</article>', sidebar)

    def data_patches(self):
        payload = SITE/'data-patches'
        checksums = {}
        for line in (payload/'CHECKSUMS.sha256').read_text().splitlines():
            checksum, relative = line.split('  ', 1)
            path = (payload/relative).resolve()
            assert path.is_relative_to(payload.resolve()) and path.is_file(), relative
            assert sha256(path.read_bytes()).hexdigest() == checksum, relative
            checksums[relative] = checksum
        expected = {'README.md','LICENSING.md','apply_patches.py'} | {'patches/'+language.lower()+'.json.gz' for language in LANGUAGES}
        assert set(checksums) == expected, 'Unexpected patch payload'
        rows = []
        total = 0
        for language in LANGUAGES:
            relative = 'patches/'+language.lower()+'.json.gz'
            path = payload/relative
            with gzip.open(path, 'rt', encoding='utf-8') as stream:
                patch = json.load(stream)
            assert patch['format'] == 'spmrl-structure-patch-1' and patch['language'] == language.lower()
            assert [split['split'] for split in patch['splits']] == ['train','dev','test']
            counts = [split['sentences'] for split in patch['splits']]
            assert all(split['sentences'] == len(split['annotations']) for split in patch['splits'])
            total += sum(counts)
            rows.append('<tr><th scope="row">'+language+'</th>'+''.join('<td>'+format(value, ',')+'</td>' for value in counts)+'<td>'+format(path.stat().st_size/1_000_000, '.2f')+' MB</td><td><a href="data-patches/'+relative+'" download>Download patch</a></td></tr>')
        assert total == 136644
        body = f'''<div class="entry-title"><p class="eyebrow">Reconstruct from your existing SPMRL release</p><h1>Data patches</h1><p class="subtitle">Eight languages, 24 largest train/development/test files, 136,644 sentences</p></div>
<section><h2>Apply the patches</h2><p>Obtain the original SPMRL release under its applicable terms. The patches take words exclusively from those original files and supply the revised phrase structure and native XPOS preterminals. Full corpus files and trained models are not distributed here.</p><p>Obtain this review repository from the anonymous repository view, or download the patches and application script below while preserving their directory layout. From the repository root, run:</p><pre><code>python3 docs/data-patches/apply_patches.py --original /path/to/original-spmrl --output /path/to/penn-style-spmrl</code></pre><p>Python 3.10 or later is sufficient. Add <code>--language korean</code>, for example, to apply one language. Original files are never overwritten. Source and reconstructed output hashes are checked.</p><p><a href="data-patches/README.md">Full application instructions</a> · <a href="data-patches/apply_patches.py" download>Application script</a> · <a href="data-patches/CHECKSUMS.sha256" download>Checksums</a></p></section>
<section><h2>Language patches</h2><p>Hebrew and Swedish use their largest supplied 5,000-sentence training files. Each compressed patch contains labels, topology, placeholders and surface-serialization codes, without sentence strings or lexical terminals.</p><div class="table-frame" tabindex="0" role="region" aria-label="Patch downloads"><table><thead><tr><th>Language</th><th>Train</th><th>Dev</th><th>Test</th><th>Download size</th><th>Patch</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></section>
<section id="versions"><h2>Version scope</h2><p>The primary Penn-style target retains one outer TOP, overt terminal order and native XPOS. All eight patches reconstruct the documented structural v0.4 targets. Native composite XPOS is retained for Korean. These patches do not reconstruct the separate structure-preserving comparison.</p><p>The language guidelines and reconstruction patches describe the same structural v0.4 release. Exact source and target checksums identify all three splits of each language. The patches reconstruct MRG tree files and do not supply joint dependency/morphology records or tokenizer-training files.</p><p>Previously measured results remain tied to their recorded tree hashes. Applying a patch does not update a trained model or establish a new score.</p></section>
<section><h2>Rights and review copies</h2><p>Users must obtain the original corpora separately. Patches contain derived annotations; omitting words does not automatically settle redistribution rights. Read the <a href="data-patches/LICENSING.md">source-data terms note</a>.</p><p>This review copy uses local relative links for its guidelines, source code and reconstruction patches. Retain required source attribution and licence notices.</p></section>'''
        self.page('data-patches.html', 'Data patches', body)

    def references(self):
        bib = (SITE/'source/references.bib').read_text()
        entries = {}
        for m in re.finditer(r'@\w+\s*\{\s*([^,]+),', bib):
            full, _ = group(bib, bib.index('{',m.start()))
            fields = {}
            for field in ['author','title','year','booktitle','journal','url','institution','publisher']:
                match = re.search(r'\b'+field+r'\s*=\s*', full, re.I)
                if match: fields[field] = group(full, match.end())[0]
            entries[m[1]] = fields
        assert set(entries) == set(CITATIONS)
        refs = []
        for key, v in entries.items():
            title = self.inline(v['title'])
            if 'url' in v: title = f'<a href="{escape(v["url"],quote=True)}">{title}</a>'
            authors = self.inline(v['author'].replace(' and ', ', '))
            publication = self.inline(v.get('booktitle',v.get('journal',v.get('institution',''))))
            refs.append(f'<li id="{escape(key,quote=True)}">{authors}. {v["year"]}. <cite>{title}</cite>. {publication}. <code class="citation-key">{escape(key)}</code></li>')
        body = f'<div class="entry-title"><p class="eyebrow">Sources and documentation</p><h1>References</h1></div><p>These are the works cited in the supplied guideline. Bibliography keys are preserved exactly.</p><ol class="references">'+''.join(refs)+f'</ol><h2>Source document</h2><p><a href="source/guidelines.tex" download>Complete LaTeX guideline with all Forest figures</a> · <a href="source/references.bib" download>BibTeX references</a></p><h2>Code and reproduction</h2><p>The <a href="{REPO}">baseline instructions</a> describe the versioned conversion rules, static bottom-up parser and evaluation commands. Datasets and trained models are maintained separately.</p>'
        self.page('references.html','References',body)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--export', type=Path, help='Export the static guidelines and patch payload, preserving root and docs/ URLs')
    args = ap.parse_args()
    outputs = Builder().build()
    differences = []
    for p,text in outputs.items():
        if args.check or args.export:
            if not p.exists() or p.read_text() != text: differences.append(str(p.relative_to(ROOT)))
        else: p.write_text(text)
    if differences: raise SystemExit('Rebuild guidelines: '+', '.join(differences))
    if args.export:
        destination = args.export.resolve()
        if destination.is_relative_to(ROOT.resolve()) or ROOT.resolve().is_relative_to(destination):
            raise SystemExit('Export the generated site outside the repository.')
        destination.mkdir(parents=True, exist_ok=True)
        for path, text in outputs.items():
            target = destination/path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        from validation_pages import validation_dependencies
        for path in sorted(set(baseline_dependencies()) | set(validation_dependencies(ROOT))):
            target = destination/path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        for folder in ['assets', 'source', 'data-patches']:
            shutil.copytree(SITE/folder, destination/'docs'/folder, dirs_exist_ok=True)
        for marker in [destination/'.nojekyll', destination/'docs/.nojekyll']:
            marker.write_text('')
        print('Exported static guidelines, validation reports and data patches with both root and docs/ URLs.')
    manifest = json.loads(outputs[SITE/'guidelines-manifest.json'])
    print(('Checked' if args.check or args.export else 'Built')+f" {len(manifest['pages'])} guideline pages and root entries, {manifest['paired_figures']} paired figures, {manifest['comparison_figures']} three-way comparisons, {manifest['tables']} tables and {manifest['construction_entries']} construction entries.")

if __name__ == '__main__': main()
