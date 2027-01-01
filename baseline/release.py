"""Data identities for the retained v0.4 release; no neural dependencies."""
from hashlib import sha256
from pathlib import Path
import json
from validation.trees import read, word

ROOT=Path(__file__).resolve().parents[1]
VERSION='0.4-predicate-domains-v1'


def canonical_tree_sha256(path):
    """Normalize terminal NFC/bracket aliases while retaining every tree label."""
    def value(node):
        return [node.label,[word(child) if isinstance(child,str) else value(child) for child in node.children]]
    digest=sha256()
    for tree in read(path):
        digest.update((json.dumps(value(tree),ensure_ascii=False,separators=(',',':'))+'\n').encode())
    return digest.hexdigest()


def verify_release_inputs(data,languages):
    """Accept only exact reconstructed release files, before loading any models."""
    release=json.loads((ROOT/'configs/data-release.json').read_text())
    pinned=json.loads((ROOT/'configs/predicate-domains-v1.json').read_text())
    if release['version']!=pinned['version'] or release['version']!=VERSION:
        raise ValueError('The baseline requires retained Penn-style v0.4')
    for language in languages:
        for split in ('train','dev','test'):
            key=language+'/'+split;row=release['files'][key]
            if row['sha256']!=pinned['files'][key]['sha256']:
                raise ValueError('Release configurations disagree: '+key)
            path=Path(data)/row['target']
            if not path.is_file() or sha256(path.read_bytes()).hexdigest()!=row['sha256']:
                raise ValueError('Input differs from retained v0.4: '+key)
    return release
