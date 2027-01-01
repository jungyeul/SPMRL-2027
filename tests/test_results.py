"""Verify the current v0.4 score counts, release identity and main table."""
from pathlib import Path
from hashlib import sha256
import json,re,unittest
ROOT=Path(__file__).resolve().parents[1]

class ResultsTest(unittest.TestCase):
 def test_counts_and_table(self):
  path=ROOT/'results/full-v04.json';data=json.loads(path.read_text());table=(ROOT/'results/full-v04-table.tex').read_text()
  release=json.loads((ROOT/'configs/predicate-domains-v1.json').read_text())
  self.assertEqual(data['dataset_version'],release['version'])
  self.assertEqual(len(data['languages']),8)
  self.assertEqual((data['seed'],data['complete_passes']),(1111,10))
  order=[('raw','sentence'),('raw','token'),('raw','pos'),('raw','constituency'),('reference','pos'),('reference','constituency'),('goldpos','constituency')]
  comparison=json.loads((ROOT/'results/alt-v2.json').read_text())
  for language,record in data['languages'].items():
   values=[]
   for condition,metric in order:
    c=record['counts'][condition][metric]
    self.assertLessEqual(c['matched'],min(c['gold'],c['system']))
    f=2*c['matched']/(c['gold']+c['system'])
    self.assertAlmostEqual(c['f1'],f);values.append(f'{100*f:.2f}')
   line=next(row for row in table.splitlines() if row.startswith(language.title()+' &'))
   self.assertEqual(re.findall(r'\{([0-9]+\.[0-9]{2})\}',line),values)
   self.assertEqual(record['counts']['goldpos']['pos']['f1'],1)
   self.assertEqual(set(record['checkpoints_sha256']),{'parser','pos','tokenizer'})
   for role in ['tokenizer','pos']:
    self.assertEqual(record['checkpoints_sha256'][role],comparison['languages'][language]['checkpoints_sha256'][role])
   self.assertEqual(record['training']['epochs'],10)
   self.assertEqual(record['training']['tree_presentations'],10*release['files'][language+'/train']['sentences'])
   for split,identity in record['data_identity'].items():
    self.assertEqual(identity['released_sha256'],release['files'][language+'/'+split]['sha256'])
    if identity['equivalence']=='byte-identical':self.assertEqual(identity['released_sha256'],identity['recorded_input_sha256'])
    else:
     self.assertEqual(identity['equivalence'],'normalized-tree-identical')
     self.assertRegex(identity['released_and_recorded_canonical_sha256'],r'^[0-9a-f]{64}$')
  verification=json.loads((ROOT/'results/full-v04-verification.json').read_text())
  self.assertEqual(verification['manifest_sha256'],sha256(path.read_bytes()).hexdigest())
  self.assertEqual(verification['table_sha256'],sha256((ROOT/'results/full-v04-table.tex').read_bytes()).hexdigest())

 def test_only_current_primary_results(self):
  for name in ['full.json','full-table.tex','verification.json']:
   self.assertFalse((ROOT/'results'/name).exists())
  configured=json.loads((ROOT/'configs/data-release.json').read_text())
  pinned=json.loads((ROOT/'configs/predicate-domains-v1.json').read_text())
  self.assertEqual(configured['version'],pinned['version'])
  self.assertEqual(set(configured['files']),set(pinned['files']))
  for key,row in configured['files'].items():
   self.assertEqual(row['sha256'],pinned['files'][key]['sha256'])

 def test_no_corpora_or_weights(self):
  forbidden={'.mrg','.ptb','.conllu','.conllup','.conll','.pt','.pth','.bin','.safetensors','.zip'}
  files=[p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.parts]
  self.assertFalse([str(p.relative_to(ROOT)) for p in files if p.suffix in forbidden])

if __name__=='__main__':unittest.main()
