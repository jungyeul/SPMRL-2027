# Structure-preserving label harmonisation

**Structure-preserving label harmonisation** produces **structure-preserving SPMRL**; its stable dataset identity is `shared-phrase-labels-v2`. Source phrasal attachments are preserved after the declared annotation-layer projection and compatible redundant-unary normalisation. Every retained phrase uses the declared Penn-style base inventory. Native terminals and lexical XPOS remain unchanged, including atomic Korean combinations. The eight largest training splits and their development/test splits are retained. Source files and previous v0.4/v1 conditions remain unchanged.

## The distinction between phrase and annotation

Preserving an original phrasal analysis does not require retaining every grammar-annotation node as a parser constituent. Hebrew's supplied README explicitly separates lexical POS, syntactic POS, and phrase categories. Składnica's authors distinguish syntactic forms, constituent phrases, valency projections, and clauses. This conversion removes the declared non-phrasal layers by promoting their children in order. Arity is not the decision criterion: a multi-token syntactic form is still a form layer, while a genuine unary NP remains a phrase.

The corresponding original labels and functions remain in sentence-level provenance. Functions on omitted layers are transferred only to compatible existing phrase nodes with exactly the same span. Head functions are not assigned to a larger phrase merely because it contains the head.

| Language | Annotation normalisation and category decisions |
| --- | --- |
| Basque | Promote daughters of `ESPEC`; retain nominal `NP`/`NML` distinctions and existing coordinator groups. |
| French | Retain existing phrase and multiword spans. Verbal nuclei become `VP` without absorbing sibling arguments. Subject-clitic groups `CLS` become `NP`; multiword `DET+` groups receive `QP`. |
| German | Preserve the continuous SPMRL phrasal analysis and its existing groups; map all retained categories into the shared inventory. |
| Hebrew | Remove the syntactic-POS `SYN_*` layer, including branching instances. Retain lexical XPOS and all existing phrase spans. Predicative wrappers take the distributional category licensed by their existing children; overt copular groups receive `VP`. |
| Hungarian | Promote daughters of `V0`, `INF0`, `PA0`, and `C0`. Adverbial-participial `PA -> PA0 -> R` receives `ADVP`. |
| Korean | Promote determiner-headed `MODP` daughters, keeping existing embedded adverbial spans. Existing coordinated verbal modifiers receive `VP`; other modifier groups use `ADJP`. Eojeol terminals and composite XPOS remain unchanged. |
| Polish | Promote the listed syntactic-form and valency-layer daughters, including `fw`, `fl`, and `ff`; retain constituent categories such as `fno`, `fwe`, `fpt`, `fps`, `fpm`, and `fzd` under their shared labels. |
| Swedish | Preserve `PSEUDO` groupings as `S` when they contain a clause, and as `FRAG` otherwise. Clauses, punctuation, and other daughters keep their order and attachment. |

The shared residual label `X` is explicitly declared for source categories whose more specific correspondence is unresolved. These occurrences are counted by source category in the manifest; no unmapped native internal label is retained or silently passed through. Original category information remains recoverable from provenance. This is an explicit annotation profile, not a claim that category renaming proves cross-language equivalence.

## Unary rules and roots

After mapping, merge adjacent same-category unary projections when their function annotations are identical, absent, or compatible by inclusion. Preserve the fullest compatible function set. A chain with genuinely distinct function annotations is retained and recorded; those functions are not silently dropped or combined into an unsupported role. Different-category unary rules such as `NP -> PP` remain. Lexical preterminals are never collapsed, even if a native XPOS happens to equal a phrase label.

Technical `TOP`, `ROOT`, `VROOT`, and `SPMRLROOT` shells are normalised to one `TOP`. A genuine source phrase root, including a direct German `S` or `NP`, remains under that root. No VP expansion, subject lifting, punctuation relocation, new clause domain, or coordination regrouping is applied.

## Complete data and checks

The release contains 136,644 trees: 110,542 train, 12,115 dev, and 13,987 test. Hebrew and Swedish use their largest supplied 5,000-sentence training splits. Across the release, 324,185 source annotation layers are projected out and 16,523 redundant unary nodes are merged. Every original phrasal node has a provenance identity and a checked terminal span; identities are retained together when unary nodes merge. Every resulting non-root phrase has a source identity, so no unsupported new phrase span can be introduced. Node labels are checked against the shared inventory, and native word/XPOS pairs are checked sentence by sentence.

Official pipeline copies use twelve-column CoNLL-U Plus. Their first ten columns, metadata, passage text, tokenizer targets, and terminal/POS supervision match the shared upstream condition. Only constituency brackets and labels change. Frozen tokenizer/POS models and tagged caches remain reusable.

```sh
python harmonise_phrase_labels.py --source /path/to/spmrl-original --reference-manifest /path/to/label-only-v1/manifest.json --output /path/to/shared-phrase-labels-v2
python -m revisions.prepare_label_only --bundle /path/to/shared-phrase-labels-v2 --base /path/to/label-only-v1/pipeline --output /path/to/shared-phrase-labels-v2/pipeline
python -m unittest discover -s tests -p test_phrase_labels.py
```

The manifest records all 24 file identities, source mappings, omissions, unary merges, remaining function-sensitive unary cases, output labels, and primary documentation. No datasets or model weights belong in Git. Exact release identities are in `configs/shared-phrase-labels-v2.json`.

## Results belong to their dataset version

The completed node-preserving alternative scores belong to `label-only-original-structure-v1`. Structural-harmonisation scores belong to `0.4-predicate-domains-v1`. Neither set evaluates the structure-preserving dataset. The structure-preserving SPMRL baseline trains the parser with the same pretrained/LoRA protocol, seed 1111 and ten complete passes. Upstream tokenization and POS models remain shared. All three test conditions use one development-selected checkpoint; upstream score counts are checked against the frozen reference.

## Source documentation

- The Hebrew, Basque, and Hungarian descriptions supplied with SPMRL are recorded by relative path in the manifest.
- [Składnica's annotation layers](https://link.springer.com/article/10.1007/s10579-020-09511-7), section 3, distinguish syntactic forms, constituent phrases and valency projections.
- [Talbanken05](https://jnivre.github.io/files/talbanken05/index.html) describes the source phrase-structure and grammatical-function representations.

## Train and evaluate structure-preserving SPMRL

Use the validated structure-preserving pipeline directory and the existing shared study containing frozen tokenizer/POS checkpoints, readiness records and tagged caches.

```sh
python -m revisions.run_alt_v2 --work /path/to/shared-study --revision /path/to/shared-phrase-labels-v2/pipeline --upstream /path/to/shared-resource-bundle --language swedish --stage parser --device cuda:0
python -m revisions.run_alt_v2 --work /path/to/shared-study --revision /path/to/shared-phrase-labels-v2/pipeline --upstream /path/to/shared-resource-bundle --language swedish --stage evaluate --device cuda:0
```

Repeat independently for all eight languages. Hebrew and Swedish also require new structure-preserving SPMRL parsers because their phrase targets have changed.

The runner rejects an incorrect dataset identity or a preparation record that no longer matches its validated hashes. It preserves the pinned native model source, shared resource configuration, full functional labels, duplicate trees, static oracle, and complete-pass budget. Adapter updates and the frozen transformer base are checked. Raw evaluation reuses the exact cached sentence boundaries, tokens, spans, and predicted POS. The jp-preprocessing/jp-evalb framework supplies all four F1 measures and gold-boundary/gold-POS diagnostics.

Models use saved_models/LANGUAGE/1111/parser-alt-v2; results use results/alt-v2. Both directories remain outside Git. Result records retain their original machine-readable condition and dataset-version fields for compatibility; the dataset version is `shared-phrase-labels-v2`. Earlier conditions are not overwritten. Structure-preserving SPMRL test scores are reported only after the corresponding training and evaluation complete.

Current verified structure-preserving SPMRL results cover seven completed ten-pass parsers and all three test conditions; German remains pending. See [unrounded scores and counts](../results/alt-v2.json) and the [LaTeX table](../results/alt-v2-table.tex). Earlier v1 scores have not been substituted for missing structure-preserving results.
