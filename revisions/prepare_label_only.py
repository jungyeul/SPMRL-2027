"""Prepare original-topology trees using unchanged upstream surfaces and rows."""
import argparse,copy,hashlib,importlib.util,json,shutil,sys
from pathlib import Path

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('bundle','base','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();bundle=a.bundle.resolve();base=a.base.resolve();out=a.output.resolve()
    if out.exists():p.error('Choose a new preparation output')
    sys.path.insert(0,str(bundle/'code'))
    import harmonise_ptb as h
    from label_only import topology,lexical
    spec=importlib.util.spec_from_file_location('label_only_surface_tools',Path(__file__).with_name('prepare_data.py'));surface=importlib.util.module_from_spec(spec);spec.loader.exec_module(surface)
    manifest=json.loads((bundle/'manifest.json').read_text());VERSION=manifest['version'];previous=json.loads((base/'preparation.json').read_text());report=copy.deepcopy(previous)
    report.update(dataset=manifest['bundle_version'],condition_version=VERSION,source_manifest_sha256=digest(bundle/'manifest.json'),language_versions=manifest['language_versions'],upstream_training_repeated=False,topology=manifest.get('structural_policy',manifest.get('topology','source bundle topology')),languages={})
    out.mkdir(parents=True)
    for lang in manifest['languages']:
        details=copy.deepcopy(previous['languages'][lang]);details['splits']={}
        for split in ('train','dev','test'):
            item=manifest['files'][lang+'/'+split];native=bundle/item['path'];assert digest(native)==item['sha256']
            source=[h.parse(x) for x in native.read_text().splitlines() if x.strip()]
            oldfile=base/'data/constituency'/lang/(split+'.mrg');oldtrees=[h.parse(x) for x in oldfile.read_text().splitlines() if x.strip()]
            assert len(source)==len(oldtrees)==item['sentences']
            canon=[];rows=[]
            for tree,old in zip(source,oldtrees,strict=True):
                def convert(n):
                    if h.preterminal(n):n.children=[surface.canonical(n.children[0])]
                    else:
                        for c in n.children:convert(c)
                signature=topology(tree);convert(tree)
                expected=[(tag,surface.canonical(word)) for tag,word in lexical(old)]
                assert lexical(tree)==expected,(lang,split,'upstream word/POS changed')
                assert topology(tree)==signature
                canon.append(surface.render(h,tree));rows.extend(surface.bracket_rows(h,tree))
            modeldir=out/'data/constituency'/lang;modeldir.mkdir(parents=True,exist_ok=True);model=modeldir/(split+'.mrg');model.write_text(''.join(x+'\n' for x in canon))
            golddir=out/'data/full'/lang;golddir.mkdir(parents=True,exist_ok=True);joint=golddir/(split+'.conllup');oldjoint=base/'data/full'/lang/(split+'.conllup');at=0
            with joint.open('w') as stream:
                for line in oldjoint.read_text().splitlines():
                    if not line or line.startswith('#'):stream.write(line+'\n');continue
                    fields=line.split('\t');assert len(fields)==12
                    opens,closes,tag,word=rows[at];at+=1
                    assert fields[1]==word and fields[4]==tag,(lang,split,'joint word/POS mismatch')
                    stream.write('\t'.join(fields[:10]+[opens,closes])+'\n')
            assert at==len(rows)
            oldrows=[line.split('\t')[:10] for line in oldjoint.read_text().splitlines() if line and not line.startswith('#')]
            newrows=[line.split('\t')[:10] for line in joint.read_text().splitlines() if line and not line.startswith('#')]
            assert oldrows==newrows
            prep=out/'prepared'/lang;prep.mkdir(parents=True,exist_ok=True)
            for suffix in ('raw.txt','toklabels'):
                src=base/'prepared'/lang/(split+'.'+suffix);dst=prep/(split+'.'+suffix);shutil.copyfile(src,dst);assert digest(src)==digest(dst)
            detail=copy.deepcopy(previous['languages'][lang]['splits'][split]);detail.update(release_sha256=item['sha256'],model_input_sha256=digest(model),joint_sha256=digest(joint),source_bundle_topology_preserved=True,first_ten_joint_columns_unchanged=True,upstream_native_words_xpos_unchanged=True)
            details['splits'][split]=detail
            print(lang,split,len(source),'trees; identical upstream supervision',flush=True)
        report['languages'][lang]=details
    report['status']='ready';(out/'preparation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
