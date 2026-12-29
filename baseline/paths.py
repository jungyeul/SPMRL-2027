"""Portable external-data and pretrained-resource paths."""
from pathlib import Path
from contextlib import contextmanager
from unittest.mock import patch
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'baseline'),str(ROOT/'vendor/stanza')]

def outside_repository(path):
 path=Path(path).expanduser().resolve()
 if path==ROOT or path.is_relative_to(ROOT) or ROOT.is_relative_to(path):raise ValueError('Keep data, models, and generated outputs outside this Git repository')
 return path

def preparation_file(work):
 a=work/'preparation.json'
 return a if a.exists() else work/'operations/preflight.json'

def read(path):return json.loads(Path(path).read_text())

def assets(upstream,language):
 value=read(upstream/'resources'/(language+'.json'))
 oldroot=read(upstream/'READY.json').get('root',str(upstream))
 for item in value.values():
  if isinstance(item,dict) and 'path' in item:
   old=Path(item['path'])
   if old.is_relative_to(oldroot):item['path']=str(upstream/old.relative_to(oldroot))
   if not Path(item['path']).exists():raise FileNotFoundError(item['path'])
 return value

def verify_runtime_source(record=None):
 expected=read(ROOT/'configs/runtime-source.json')['files']
 recorded=(record or {}).get('settings',{}).get('source',{})
 for rel,checksum in expected.items():
  if hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=checksum:raise ValueError('Modified frozen model source: '+rel)
  if recorded and recorded.get(rel)!=checksum:raise ValueError('Checkpoint-incompatible model source: '+rel)

@contextmanager
def upstream_paths(upstream):
 """Resolve saved resource paths in memory, leaving checkpoint files unchanged."""
 import torch
 oldroot=read(upstream/'READY.json').get('root',str(upstream))
 def relocate(value):
  if value==oldroot or value.startswith(oldroot+'/'):return str(upstream)+value[len(oldroot):]
  return value
 mapping=[(before,relocate(after)) for before,after in read(upstream/'configs/path-map.json')]
 mapping.insert(0,(oldroot,str(upstream)));mapping.sort(key=lambda x:-len(x[0]))
 def rebase(value):
  if isinstance(value,str):
   for before,after in mapping:
    if value==before or value.startswith(before+'/'):return after+value[len(before):]
   return value
  if isinstance(value,dict):return {k:rebase(v) for k,v in value.items()}
  if isinstance(value,list):return [rebase(v) for v in value]
  if isinstance(value,tuple):return tuple(rebase(v) for v in value)
  return value
 original=torch.load
 def load(filename,*args,**kwargs):
  if isinstance(filename,(str,Path)):filename=rebase(str(filename))
  return rebase(original(filename,*args,**kwargs))
 with patch.object(torch,'load',load):yield
