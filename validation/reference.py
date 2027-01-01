"""Prepare an audit view of a separately obtained English PTB Revised release."""
from pathlib import Path
import argparse,json
from .trees import Index,Node,parse_many,overt,sha,ROOTS

REPO=Path(__file__).resolve().parents[1]
SECTIONS={'train':range(2,22),'dev':range(22,23),'test':range(23,24)}

def prepare(release,output):
 release=Path(release).resolve();output=Path(output).resolve()
 if output.is_relative_to(REPO) or output==release or output.is_relative_to(release):raise ValueError('Keep the reference audit view outside Git and the source release')
 source=release/'data/penntree';assert source.is_dir(),source
 documentation=release/'docs/README';text=documentation.read_text()
 if 'Penn Treebank Revised' not in text:raise ValueError('Expected the documented Penn Treebank Revised release')
 report={'corpus':'English News Text Treebank: Penn Treebank Revised','catalogue_id':'LDC2015T13','documentation_sha256':sha(documentation),
  'normalization':'Remove -NONE- terminals and resulting empty branches; standardize one TOP wrapper; retain overt order, XPOS, phrase functions and all other brackets. Coindices are ignored only when interpreting labels.',
  'source_files':{},'splits':{}}
 supplement=release/'docs/EnglishTreebankSupplementalGuidelines.pdf'
 if supplement.exists():report['supplemental_guidelines_sha256']=sha(supplement)
 output.mkdir(parents=True,exist_ok=True)
 for split,sections in SECTIONS.items():
  files=sorted(p for section in sections for p in (source/f'{section:02d}').glob('*.tree'))
  if not files:raise FileNotFoundError('Missing WSJ sections for '+split)
  path=output/(split+'.mrg');temporary=path.with_suffix('.mrg.tmp');counts={'source_documents':len(files),'source_trees':0,'sentences':0,'empty_only_trees_omitted':0,'empty_terminals_removed':0,'overt_tokens':0}
  with temporary.open('w') as stream:
   for file in files:
    before=sha(file);report['source_files'][str(file.relative_to(source))]=before
    for root in parse_many(file.read_text(encoding='utf-8-sig')):
     counts['source_trees']+=1
     raw=Index(root);counts['empty_terminals_removed']+=sum(n.base=='-NONE-' for n in raw.leaves)
     normalized=overt(root)
     if normalized is None:counts['empty_only_trees_omitted']+=1;continue
     if normalized.base in ROOTS:normalized=Node('TOP',normalized.children)
     else:normalized=Node('TOP',[normalized])
     index=Index(normalized);counts['overt_tokens']+=len(index.leaves);counts['sentences']+=1
     stream.write(normalized.render()+'\n')
    if sha(file)!=before:raise RuntimeError('Original English PTB file changed')
  if path.exists() and path.read_bytes()!=temporary.read_bytes():
   temporary.unlink();raise FileExistsError('Refusing to overwrite a different English audit view')
  temporary.replace(path);counts['normalized_sha256']=sha(path);report['splits'][split]=counts
 report_path=output/'reference.json';report_path.write_text(json.dumps(report,indent=2)+'\n')
 if sha(documentation)!=report['documentation_sha256']:raise RuntimeError('Reference documentation changed')
 return report

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--release',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 r=prepare(args.release,args.output);print(json.dumps({'reference':r['catalogue_id'],'splits':r['splits']}))
if __name__=='__main__':main()
