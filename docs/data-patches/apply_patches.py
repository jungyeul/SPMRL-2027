"""Apply word-free constituency annotations to separately obtained SPMRL PTB files."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import unicodedata

DATASET_VERSION = '0.4-predicate-domains-v1'
LANGUAGES = ('basque', 'french', 'german', 'hebrew', 'hungarian', 'korean', 'polish', 'swedish')
ALIASES = {'-LRB-':'(', '-RRB-':')', '-LSB-':'[', '-RSB-':']', '-LCB-':'{', '-RCB-':'}'}
ESCAPES = {value:key for key,value in ALIASES.items()}


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def parse_tree(text):
    tokens = re.findall(r'\(|\)|[^\s()]+', text)
    index = 0
    def parse():
        nonlocal index
        if index >= len(tokens) or tokens[index] != '(':
            raise ValueError('Expected opening tree bracket')
        index += 1
        if tokens[index] == '(':
            label = 'TOP'  # The original French release has an unlabeled outer shell.
        else:
            label = tokens[index]
            index += 1
        children = []
        while index < len(tokens) and tokens[index] != ')':
            if tokens[index] == '(':
                children.append(parse())
            else:
                children.append(tokens[index])
                index += 1
        if index == len(tokens) or not children:
            raise ValueError('Unbalanced or empty tree')
        index += 1
        return [label, children]
    result = parse()
    if index != len(tokens):
        raise ValueError('Material outside the completed tree')
    return result


def raw_words(tree):
    children = tree[1]
    if len(children) == 1 and isinstance(children[0], str):
        return [children[0]]
    result = []
    for child in children:
        if isinstance(child, str):
            raise ValueError('Terminal without its own preterminal')
        result.extend(raw_words(child))
    return result


def spellings(word):
    literal = ALIASES.get(word, word)
    nfc_literal = unicodedata.normalize('NFC', literal)
    return [word, unicodedata.normalize('NFC', word), literal, nfc_literal,
            ESCAPES.get(literal, literal), ESCAPES.get(nfc_literal, nfc_literal),
            {'(':'-LRB-', ')':'-RRB-'}.get(literal, literal),
            {'(':'-LRB-', ')':'-RRB-'}.get(nfc_literal, nfc_literal)]


def render(tree):
    return '(' + tree[0] + ' ' + ' '.join(render(child) if isinstance(child, list) else child for child in tree[1]) + ')'


def skeleton(tree):
    if len(tree[1]) == 1 and isinstance(tree[1][0], str):
        return [tree[0], ['_']]
    return [tree[0], [skeleton(child) for child in tree[1]]]


def restore(tree, words, variants):
    index = 0
    def visit(node):
        nonlocal index
        if len(node[1]) == 1 and isinstance(node[1][0], str):
            if node[1][0] != '_' or index >= len(words):
                raise ValueError('Malformed annotation skeleton')
            node[1][0] = spellings(words[index])[int(variants[index])]
            index += 1
        else:
            for child in node[1]:
                visit(child)
    if len(words) != len(variants) or any(value not in '01234567' for value in variants):
        raise ValueError('Terminal count or surface-serialization policy differs')
    visit(tree)
    if index != len(words):
        raise ValueError('Patch omitted source terminals')
    return tree


def apply_language(patch_path, original, output):
    with gzip.open(patch_path, 'rt', encoding='utf-8') as stream:
        patch = json.load(stream)
    if patch['format'] != 'spmrl-structure-patch-1' or patch['language'] not in LANGUAGES:
        raise ValueError('Unsupported patch format or language')
    if patch.get('dataset_version') != DATASET_VERSION:
        raise ValueError('Patch annotation version differs; use the complete Penn-style v0.4 patch package')
    report = []
    for split in patch['splits']:
        source = (original / split['source']).resolve()
        target = (output / split['target']).resolve()
        if not source.is_relative_to(original) or not target.is_relative_to(output) or source == target:
            raise ValueError('Unsafe source/output path')
        if digest(source) != split['source_sha256']:
            raise ValueError('Original source checksum differs: ' + split['source'])
        if target.exists():
            if digest(target) == split['target_sha256']:
                report.append({'file':split['target'], 'status':'already correct'})
                continue
            raise FileExistsError('Refusing to overwrite a different file: ' + str(target))
        lines = [line for line in source.read_text(encoding='utf-8').splitlines() if line.strip()]
        if len(lines) != len(split['annotations']):
            raise ValueError('Sentence count differs: ' + split['source'])
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + '.tmp')
        try:
            with temporary.open('w', encoding='utf-8', newline='\n') as stream:
                for number, (line, annotation) in enumerate(zip(lines, split['annotations'], strict=True), 1):
                    shape, variants = annotation
                    words = raw_words(parse_tree(line))
                    tree = restore(parse_tree(shape), words, variants)
                    stream.write(render(tree) + '\n')
            if digest(temporary) != split['target_sha256']:
                raise ValueError('Reconstructed output checksum differs: ' + split['target'])
            if digest(source) != split['source_sha256']:
                raise ValueError('Source changed during conversion')
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        report.append({'file':split['target'], 'sentences':len(lines), 'status':'verified'})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, required=True, help='Root containing BASQUE_SPMRL, FRENCH_SPMRL, etc.')
    parser.add_argument('--output', type=Path, required=True, help='Separate output directory; original files are never overwritten')
    parser.add_argument('--patches', type=Path, default=Path(__file__).resolve().parent / 'patches')
    parser.add_argument('--language', choices=('all',) + LANGUAGES, default='all')
    args = parser.parse_args()
    original, output = args.original.expanduser().resolve(), args.output.expanduser().resolve()
    if output == original or output.is_relative_to(original):
        parser.error('Choose an output directory outside the original SPMRL folder')
    languages = LANGUAGES if args.language == 'all' else (args.language,)
    for language in languages:
        rows = apply_language(args.patches / (language + '.json.gz'), original, output)
        print(json.dumps({'language':language, 'files':rows}), flush=True)


if __name__ == '__main__':
    main()
