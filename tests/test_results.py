"""Validate the published full-only JP score counts and rounded table values."""
from pathlib import Path
import json,re,unittest
ROOT=Path(__file__).resolve().parents[1]

class ResultsTest(unittest.TestCase):
 def test_counts_and_table(self):
  data=json.loads((ROOT/'results/full.json').read_text());table=(ROOT/'results/full-table.tex').read_text()
  self.assertEqual(len(data['languages']),8)
  self.assertEqual((data['seed'],data['complete_passes']),(1111,10))
  order=[('raw','sentence'),('raw','token'),('raw','pos'),('raw','constituency'),('reference','pos'),('reference','constituency'),('goldpos','constituency')]
  for language,record in data['languages'].items():
   values=[]
   for condition,metric in order:
    c=record['counts'][condition][metric]
    self.assertLessEqual(c['matched'],min(c['gold'],c['system']))
    f=2*c['matched']/(c['gold']+c['system'])
    self.assertAlmostEqual(c['f1'],f)
    values.append(f'{100*f:.2f}')
   self.assertIn(language.title()+' & '+' & '.join(values),table)
   self.assertEqual(record['counts']['goldpos']['pos']['f1'],1)
   self.assertEqual(set(record['checkpoints_sha256']),{'parser','pos','tokenizer'})

 def test_no_corpora_or_weights(self):
  forbidden={'.mrg','.ptb','.conllu','.conllup','.conll','.pt','.pth','.bin','.safetensors','.zip'}
  files=[p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.parts]
  self.assertFalse([str(p.relative_to(ROOT)) for p in files if p.suffix in forbidden])

if __name__=='__main__':unittest.main()
