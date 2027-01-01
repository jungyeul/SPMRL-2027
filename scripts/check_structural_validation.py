#!/usr/bin/env python3
"""Verify published structural-audit identities and counts without corpus access."""
from pathlib import Path
import csv,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from validation.checks import RULES,STATUSES

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 reports=ROOT/'validation/reports';manifest=json.loads((reports/'manifest.json').read_text());release=json.loads((ROOT/'configs/predicate-domains-v1.json').read_text())
 assert manifest['target_release']==release['version']=='0.4-predicate-domains-v1'
 assert manifest['existing_parsing_results_unchanged'] and manifest['all_input_hashes_preserved']
 for name,value in manifest['audit_source_sha256'].items():assert digest(ROOT/name)==value,('Audit source differs',name)
 withdrawn={'results/full.json','results/full-table.tex','results/verification.json'}
 for name,value in manifest['existing_parsing_results_sha256'].items():
  if (ROOT/name).is_file():assert digest(ROOT/name)==value,('Retained comparison results differ',name)
  else:assert name in withdrawn,('Unexpected missing result record',name)
 total=0;csv_rows={}
 for language in ['english']+manifest['languages']:
  report=json.loads((reports/(language+'.json')).read_text());assert set(report['checks'])==set(RULES)
  assert (reports/(language+'.md')).is_file()
  assert report['sentences']==sum(r['sentences'] for r in report['splits'].values())
  assert report['tokens']==sum(r['tokens'] for r in report['splits'].values())
  for split,data in report['splits'].items():
   assert not data['root_errors']
   if language!='english':
    row=release['files'][language+'/'+split];assert data['sentences']==row['sentences'] and data['target_sha256']==row['sha256']
   else:assert data['target_sha256']==manifest['english_reference']['splits'][split]['normalized_sha256']
  for rule,row in report['checks'].items():
   assert row['candidates']==sum(row[k] for k in STATUSES)
   assert row['automatically_assessed']==row['conforming']+row['flagged']
   for field in ('candidates','automatically_assessed')+STATUSES:assert row[field]==sum(s['checks'][rule][field] for s in report['splits'].values())
   expected=round(100*row['automatically_assessed']/row['candidates'],4) if row['candidates'] else None
   assert row['assessed_percent']==expected
   csv_rows[(language,rule)]=row
  if language!='english':total+=report['sentences']
  else:
   assert report['sentences']==43947
   for control in report['controlled_perturbations']['constructions'].values():
    assert control['selected']==100 and control['lexical_input_preserved']==100
    assert control['positive_conforming']==100 and control['perturbed_flagged']==100
 assert total==136644
 with (reports/'summary.csv').open() as f:
  rows=list(csv.DictReader(f));assert len(rows)==len(csv_rows)
  for row in rows:
   expected=csv_rows[(row['language'],row['construction'])]
   for field in ('candidates','automatically_assessed')+STATUSES:assert int(row[field])==expected[field]
 print('Verified eight v0.4 treebanks (136,644 sentences), English PTB Revised (43,947 sentences), 600 yield-preserving controls, report denominators, audit-source identities and retained comparison-result identities.')
if __name__=='__main__':main()
