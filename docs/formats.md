# Data and prediction formats

## Harmonised treebanks

The converter writes one Penn-style bracketed tree per line to each split's `.mrg` file. The technical root is `TOP`. Lexical preterminals are native XPOS, and phrases may carry shared function suffixes. A parallel `.changes.jsonl` record gives sentence index, source line, original/target hashes, applied changes, and review reasons.

The v0.3 release covers 30 original split files, including overlapping Train5k files. Baseline preparation selects only the largest training file per language and names it `train.mrg` in the external work folder. It never concatenates Train5k with full training.

## End-to-end evaluation

Evaluation uses CoNLL-U Plus with these declared columns:

```text
# global.columns = ID FORM LEMMA UPOS XPOS FEATS HEAD DEPREL DEPS MISC CONST:OPEN CONST:CLOSE
```

`ID` restarts at 1 per sentence. `FORM` is the actual surface token; XPOS is the supplied or predicted lexical tag. Missing annotation is `_`. `CONST:OPEN` lists opening brackets before a terminal and `CONST:CLOSE` closes them after that terminal. Sentence IDs, text, passage IDs, character offsets, and blank-line sentence boundaries preserve alignment with raw text.

The external joint reference retains the original aligned dependency fields; they are not converted to UD. Predictions mask those structural fields. Punctuation is included. PTB bracket aliases and canonically equivalent Unicode spellings are matched explicitly to surface FORM, preserving native neural input strings for the two supplied-boundary conditions.

## Frozen upstream bundle

The reported baseline reuses an externally stored bundle containing:

```text
READY.json
resources/LANGUAGE.json
configs/path-map.json
models/tokenize/LANGUAGE/SEED/tokenizer.pt
models/pos/LANGUAGE/SEED/best.pt
models/pos/LANGUAGE/SEED/ready.json
inputs/gold-boundaries/LANGUAGE/{train,dev,test}.predicted.jsonl
inputs/predicted-boundaries/LANGUAGE/test.predicted.jsonl
boundaries/predicted/LANGUAGE/test.jsonl
data/full/LANGUAGE/test.conllup
assets/stanza/...
assets/transformers/...
```

The bundle, datasets, resources, and weights are not included in Git. Baseline commands accept its location explicitly and resolve saved resource paths in memory without modifying checkpoint bytes.
