"""Small audit-only bracket reader; no converter or neural-runtime imports."""
from dataclasses import dataclass,field
from collections import Counter
from pathlib import Path
import hashlib,re,unicodedata

ALIASES={'-LRB-':'(','-RRB-':')','-LSB-':'[','-RSB-':']','-LCB-':'{','-RCB-':'}'}
CLAUSES={'S','SQ','SINV','SBAR','SBARQ','RRC'}
ROOTS={'TOP','ROOT','VROOT','SPMRLROOT','PSEUDO'}
PUNCT={'PUNC','PUNCT','PUNT','PONCT','interp','MAD','MID','PAD','sf','sp','sl','sr','su','.',',',':','-LRB-','-RRB-','$LRB','$.','$,'}

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def word(value):return unicodedata.normalize('NFC',ALIASES.get(value,value))
def split_label(label):
 text=re.sub(r'=[0-9]+$', '',label.split('##',1)[0])
 if text.startswith('-') and text.endswith('-'):return text,()
 bits=text.split('-');return bits[0],tuple(x.split(':',1)[0] for x in bits[1:] if x and not x.isdigit())
@dataclass(eq=False)
class Node:
 label:str
 children:list=field(default_factory=list)
 parent:object=None
 start:int=0
 end:int=0
 depth:int=0
 @property
 def preterminal(self):return len(self.children)==1 and isinstance(self.children[0],str)
 @property
 def base(self):return split_label(self.label)[0]
 @property
 def roles(self):return set(split_label(self.label)[1])
 @property
 def span(self):return self.start,self.end
 @property
 def components(self):return set(self.base.split('+'))
 @property
 def features(self):
  bits=self.label.split('##');return dict(x.split('=',1) for x in bits[1].split('|') if '=' in x) if len(bits)>1 else {}
 def ancestors(self,include_self=False):
  n=self if include_self else self.parent
  while n is not None:yield n;n=n.parent
 def clone(self):return Node(self.label,[c if isinstance(c,str) else c.clone() for c in self.children])
 def render(self):return '('+self.label+' '+' '.join(c if isinstance(c,str) else c.render() for c in self.children)+')'

def parse_many(text):
 tokens=re.findall(r'\(|\)|[^\s()]+',text);stack=[];i=0
 while i<len(tokens):
  t=tokens[i]
  if t=='(':
   if i+1>=len(tokens):raise ValueError('Missing tree label')
   if tokens[i+1]=='(':n=Node('TOP')
   elif tokens[i+1]==')':raise ValueError('Empty tree node')
   else:i+=1;n=Node(tokens[i])
   if stack:stack[-1].children.append(n)
   stack.append(n)
  elif t==')':
   if not stack:raise ValueError('Unmatched closing bracket')
   n=stack.pop()
   if not n.children or (not n.preterminal and any(isinstance(c,str) for c in n.children)):raise ValueError('Empty node or mixed lexical/phrasal children')
   if not stack:yield n
  else:
   if not stack:raise ValueError('Material outside tree')
   stack[-1].children.append(t)
  i+=1
 if stack:raise ValueError('Unclosed tree')
def read(path):return list(parse_many(Path(path).read_text(encoding='utf-8-sig')))
def parse(text):
 trees=list(parse_many(text))
 if len(trees)!=1:raise ValueError('Expected one tree')
 return trees[0]
def overt(root):
 """Return a new tree without empty categories; keep overt words and functions."""
 def visit(n):
  if n.preterminal:return None if n.base=='-NONE-' else Node(n.label,n.children[:])
  children=[v for c in n.children if (v:=visit(c)) is not None]
  return Node(n.label,children) if children else None
 return visit(root)
class Index:
 def __init__(self,root):
  self.root=root;self.nodes=[];self.leaves=[]
  def visit(n,parent=None,depth=0):
   n.parent=parent;n.depth=depth;n.start=len(self.leaves)
   if n.preterminal:self.leaves.append(n)
   else:
    for c in n.children:visit(c,n,depth+1)
   n.end=len(self.leaves);self.nodes.append(n)
  visit(root);self.words=tuple(word(n.children[0]) for n in self.leaves)
  self.tags=tuple(n.base for n in self.leaves)
 def covers(self,span):
  a,b=span
  if not 0<=a<b<=len(self.leaves):return []
  return [n for n in self.leaves[a].ancestors(True) if n.end>=b]
 def at(self,span):return [n for n in self.covers(span) if not n.preterminal and n.span==span and n.base not in ROOTS]
 def clause(self,n):return next((a for a in n.ancestors() if a.base in CLAUSES),None)
 def attachment_clause(self,span):return next((n for n in self.covers(span) if n.base in CLAUSES and n.span!=span),None)
 def brackets(self,labelled=False):return Counter((n.start,n.end,n.base) if labelled else n.span for n in self.nodes if not n.preterminal and n.base not in ROOTS)

def punct(n):return n.preterminal and (n.base in PUNCT or n.base.startswith('yy'))
def contains(n,span):return n.start<=span[0] and span[1]<=n.end
