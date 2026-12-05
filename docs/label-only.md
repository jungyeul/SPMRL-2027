# Original structure with harmonised phrase labels

This alternative condition, `label-only-original-structure-v1`, separates label harmonisation from changes to constituent structure. It covers the full train/dev/test splits of all eight languages. Hebrew and Swedish use their largest supplied 5,000-sentence training splits. The original treebanks and the structurally harmonised v0.4 condition remain separate and unchanged.

## Annotation policy

The converter changes node labels in a one-to-one traversal. Every source bracket, parent–child relation, unary layer, daughter order, terminal, and punctuation attachment is retained. It does not insert VP or clause domains, regroup coordination, lift subjects, move punctuation, or remove intermediate projections. The existing outermost node is renamed `TOP`; no additional root is inserted for a tree that already has a phrase node. The 1,395 bare German preterminal entries alone receive a technical `TOP` wrapper (1,007 train, 270 dev, 118 test), preserving their lexical XPOS. This is the sole node addition and introduces no linguistic grouping. For source sentences with a clause as their outermost node, that same node becomes `TOP`.

Genuine phrase categories use the established language-specific category mappings. Existing, supported incoming phrase-function suffixes use the shared function mapping; new functions are not inferred from dependencies, terminal edge labels, case particles, or word order. Context-sensitive category decisions, including coordination typing, can change only the label of the existing node. All other unresolved mappings remain visible in the conversion manifest.

Innermost lexical preterminals retain native XPOS. Korean combinations remain atomic preterminal tags. Inline source metadata and incoming edge decorations are separated from the lexical tag using the same reader as the structural conversion. Hebrew `SYN_*` layers, Basque `ESPEC`, Hungarian intermediate projections, Polish form/function layers, Swedish `PSEUDO`, and determiner-only Korean `MODP` are retained with native annotation-layer names. They are not newly created phrases. Thus, the alternative shares phrase-category names without claiming that every internal source annotation is already a Penn phrase category.

## Data verification

For each sentence, the converter checks the complete recursive child-count topology and the native `(XPOS, terminal)` sequence against the source. Source hashes are checked before and after conversion. Parallel change records retain sentence identities, hashes, label-change counts, and topology checks. The release contains 136,644 trees across 24 splits, with zero removed nodes, zero added linguistic constituents, and the explicitly recorded technical root wrappers. Topology is exact for all other entries.

| Language | Train | Dev | Test | Maximum training arity |
| --- | ---: | ---: | ---: | ---: |
| Basque | 7,577 | 948 | 946 | 23 |
| French | 14,759 | 1,235 | 2,541 | 34 |
| German | 40,472 | 5,000 | 5,000 | 54 |
| Hebrew | 5,000 | 500 | 716 | 48 |
| Hungarian | 8,146 | 1,051 | 1,009 | 45 |
| Korean | 23,010 | 2,066 | 2,287 | 23 |
| Polish | 6,578 | 821 | 822 | 13 |
| Swedish | 5,000 | 494 | 666 | 31 |

Arity-specific actions are learned from training trees only. Development or test maxima do not add actions to the training inventory.

The model-input preparation applies the existing surface alias and Unicode policy without changing tree topology. CoNLL-U Plus retains the first ten columns and sentence/passage metadata byte for byte from the shared prepared corpus; only `CONST:OPEN` and `CONST:CLOSE` change. Reconstructed raw passages and tokenization labels are identical. Prepared-tree reconstruction and static-oracle checks validate the complete new trees, including retained unary layers and multi-child roots.

## Reproduce the conversion

All paths below are external folders chosen by the user. The reference manifest identifies the original release files and their established full-data split identities.

```sh
python label_only.py --source /path/to/spmrl-original --reference-manifest /path/to/structurally-harmonised/manifest.json --output /path/to/label-only-release
python -m revisions.prepare_label_only --bundle /path/to/label-only-release --base /path/to/prepared-structural-condition --output /path/to/prepared-label-only
python -m unittest discover -s tests -p test_label_only.py
```

## Parser-only training and evaluation

Reuse the frozen tokenizer and separate Stanza POS tagger from the corresponding structural experiment, with the same sentence splits, seed, and tagging policy. Preparation reattaches the exact cached predicted tags to the alternative gold brackets, checking words and native gold XPOS before replacement. No tokenizer or POS training, and no new POS inference, is required.

Each alternative parser uses `(word, predicted POS)` input, canonical arity-specific non-binary bottom-up actions, a static oracle, seed 1111, and ten complete passes with duplicate retention and `epoch_size=0`. Pretrained vectors, character language models where available, transformer representations, LoRA configuration, optimization, and development checkpoint selection are inherited unchanged from the full-data baseline. Function labels are retained during training; the constituent metric strips function suffixes.

```sh
python -m revisions.run_label_only --work /path/to/shared-study --revision /path/to/prepared-label-only --upstream /path/to/shared-resource-bundle --language swedish --stage parser --device cuda:0
python -m revisions.run_label_only --work /path/to/shared-study --revision /path/to/prepared-label-only --upstream /path/to/shared-resource-bundle --language swedish --stage evaluate --device cuda:0
```

Repeat for the eight languages. The shared study follows the existing end-to-end layout: frozen models and train/dev/test tagged caches under `saved_models/LANGUAGE/1111`, their readiness/hash records, and completed structural-condition raw predictions. New parser artifacts use the distinct `parser-label-only-v1` directory; results use `results/label-only-v1`. The runner verifies native model-source identities and that LoRA parameters update while the transformer base stays frozen.

Evaluation reuses the exact predicted sentence boundaries, tokens, character spans, and POS tags of the structural condition. It parses those cached inputs with the alternative parser, then reports sentence, token, POS, and constituent F1 through the shared jp-preprocessing/jp-evalb framework. It also evaluates gold boundaries with predicted POS and gold boundaries with supplied gold POS. Each language uses one selected parser checkpoint across conditions. Count-level checks require unchanged upstream sentence/token/POS scores, unchanged checkpoint hashes, and complete character/test coverage. No CoreNLP or Java scorer is used.

These are distinct gold annotation targets. Retaining intermediate layers changes the set of scored constituents, so a score difference from structural harmonisation is not an identical-gold accuracy comparison. Keep results and dataset-version identities separate; no alternative scores are available until the new runs finish.

## Multi-child root decoding

Polish retains original utterance roots whose learned arities are two, three, or four. A greedy non-root reduction must not leave fewer possible root children than the smallest learned root arity: the stack items remaining after the reduction plus unshifted terminals must still suffice. Otherwise the derivation can collapse to one tree with no available unary `TOP` action. `revisions/label_only_runtime.py` enforces this reachability condition during development and test decoding. It introduces no new actions, parameters, or annotation nodes, and preserves static gold derivations. For inventories containing unary `TOP`, the check leaves native legality unchanged. All current Polish train/dev/test and cached raw inputs have at least two terminals. The pinned native neural source remains unchanged.
