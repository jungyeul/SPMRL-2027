#!/usr/bin/env python3
"""Check patch integrity and the absence of lexical terminals without source data."""
from hashlib import sha256
from pathlib import Path
import gzip
import json
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = ROOT / 'docs/data-patches'
LANGUAGES = ('basque','french','german','hebrew','hungarian','korean','polish','swedish')


def main():
    expected = {}
    for line in (PAYLOAD/'CHECKSUMS.sha256').read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = (PAYLOAD/relative).resolve()
        assert path.is_relative_to(PAYLOAD.resolve()) and path.is_file(), relative
        assert re.fullmatch('[0-9a-f]{64}', digest)
        assert sha256(path.read_bytes()).hexdigest() == digest, relative
        expected[relative] = digest
    required = {'README.md','LICENSING.md','apply_patches.py'} | {'patches/'+language+'.json.gz' for language in LANGUAGES}
    assert set(expected) == required
    assert {path.relative_to(PAYLOAD).as_posix() for path in PAYLOAD.rglob('*') if path.is_file()} == required | {'CHECKSUMS.sha256'}
    application = runpy.run_path(str(PAYLOAD/'apply_patches.py'), run_name='patch_release_check')
    release = json.loads((ROOT/'configs/predicate-domains-v1.json').read_text())
    assert release['version'] == '0.4-predicate-domains-v1'
    total_sentences = 0
    total_terminals = 0
    for language in LANGUAGES:
        path = PAYLOAD/'patches'/(language+'.json.gz')
        assert path.read_bytes()[3:8] == b'\x00\x00\x00\x00\x00', 'Gzip stores an origin filename or timestamp'
        with gzip.open(path, 'rt', encoding='utf-8') as stream:
            patch = json.load(stream)
        assert patch['format'] == 'spmrl-structure-patch-1' and patch['language'] == language
        assert patch['dataset_version'] == release['version']
        assert patch['preterminals'] == 'native XPOS' and patch['root'] == 'TOP'
        assert [row['split'] for row in patch['splits']] == ['train','dev','test']
        for split in patch['splits']:
            assert split['sentences'] == len(split['annotations'])
            assert all(re.fullmatch('[0-9a-f]{64}', split[key]) for key in ['source_sha256','target_sha256'])
            assert split['target'] == language+'/'+split['split']+'.mrg'
            retained = release['files'][language+'/'+split['split']]
            assert split['target_sha256'] == retained['sha256'], ('Different annotation target',language,split['split'])
            assert split['sentences'] == retained['sentences']
            assert not Path(split['source']).is_absolute() and '..' not in Path(split['source']).parts
            for shape, variants in split['annotations']:
                tree = application['parse_tree'](shape)
                terminals = application['raw_words'](tree)
                assert tree[0] == 'TOP' and set(terminals) == {'_'}
                assert len(terminals) == len(variants) and set(variants) <= set('01234567')
                total_terminals += len(terminals)
            total_sentences += split['sentences']
    assert total_sentences == 136644 and total_terminals == 2473373
    forbidden = {'.mrg','.ptb','.conll','.conllu','.conllup','.conll9','.pt','.pth','.bin','.safetensors'}
    assert not [path for path in ROOT.rglob('*') if path.is_file() and not {'.git','.venv','__pycache__'}.intersection(path.parts) and path.suffix in forbidden]
    print(f'Checked eight patches, 24 files and {total_sentences:,} sentence annotations: {total_terminals:,} lexical positions contain placeholders only; all payload checksums match. No source data or models are included.')


if __name__ == '__main__':
    main()
