# Finalised predicate domains

Version **0.4-predicate-domains-v1** revises the eight largest SPMRL train/dev/test splits: **136,644 sentences**, including **110,542 training sentences**. Hebrew and Swedish use their largest supplied 5,000-sentence training splits. Datasets remain outside Git. [Release identities](../configs/predicate-domains-v1.json) record every target hash and changed-sentence count.

The source analyses have their own linguistic motivations. These rules implement the declared Penn-style target while preserving words, native XPOS, surface order, punctuation, sentence identity and split membership. Korean preterminals remain single eojeol-level composite tags, including `ncn+jco` and `pvg+etn`.

## Predicate and complement structure

The realisation of an argument is independent of phrase category. A source-supported NP, PP, ADJP, ADVP, VP, S, SBAR, QP or other phrase can belong within its selecting VP. The revision groups contiguous arguments and the overt predicate, preserving the arguments' internal structure and incoming function labels. It applies before as well as after a verbal head and does not impose English word order.

Ordinary overt subjects belong to the clause. A leading explicit subject in a verbal nucleus is lifted to that clause without crossing a verb. Fronting, inverted subjects, coordination, punctuation-separated material, multiple possible matrix predicates and unclassified intervening phrases follow explicit retention rules. No traces are inserted. Adjuncts are not reclassified as arguments. Sentence-level ledgers record applied rules and retention decisions; these records are not automatically counted annotation errors.

A French subordinate domain with directly represented verbal predication receives an inner S, keeping separate introducers outside the predication. Existing clause boundaries and complement labels are preserved. This permits the same predicate-domain rule within subordinate clauses.

## Korean clauses and nominalisations

The parent is the pinned shared construction-v2 structure projected into unchanged native SPMRL XPOS. This revision corrects complement-domain changes caused by indiscriminate leading-S lifting. A quotative clause is restored within VP only with native-domain evidence and a declared selecting-predicate class. Causal -느라고, ambiguous concessive uses and unclassified selectors follow explicit retention policies.

```text
(S (S ... complement ...) (VP VERB))
→ (S (VP (S ... complement ...) VERB))
```

Multiword verbal nominalisations retain their NP distribution and expose the internal clause and predicate required by the shared clause policy:

```text
(NP (NP-OBJ (ncn+jco 동물을)) (pvg+etn 죽이기))
→ (NP (S (VP (NP-OBJ (ncn+jco 동물을)) (pvg+etn 죽이기))))
```

The rule applies to verbal nominalisations with etn and explicitly quotative verbal nominal domains with ef+jcr. It does not reinterpret every nominal phrase containing a verbal form. This is a versioned revision over construction-v2, not a claim of byte identity with that parent.

## One technical root

Every tree has exactly one outer **TOP**. Technical SPMRLROOT, ROOT, VROOT and nested TOP wrappers are removed without deleting their content. No technical root remains inside a tree. Training learns TOP as its root label; prediction checks require TOP.

## Validation and training

All 24 conversions preserve the ordered native (word, XPOS) sequence, sentence counts and source hashes. Conversion is idempotent. Construction tests cover complement categories, head-final grouping, modal complements, subjects, fronting, coordination, relatives, nominalisation, quotatives, causal endings and roots. Prepared files additionally verify unchanged raw text, tokenizer labels and the first ten CoNLL-U Plus fields. Only constituency fields change. Static BU oracles must reconstruct every revised tree; JP gold-against-gold checks must return 100% for all four measures.

Current tokenizer and POS training is reused because its supervision is unchanged. Cached predictions from each selected frozen tagger are attached to revised phrase trees sentence by sentence. Gold POS is not substituted for predicted parser inputs. The parser retains separate Stanza POS, (word, predicted POS) inputs, canonical arity-specific non-binary BU, static oracle, pretrained representations/LoRA, seed **1111** and **ten complete passes**, with epoch_size=0. The frozen neural source is unchanged. Archived v0.3 results retain their data identity; new results belong to v0.4.

## Reproduction

Regenerate the external revision from the pinned eight-language parent and original SPMRL sources:

```sh
python predicate_domains.py --bundle /path/to/pinned-eight-language-parent --original /path/to/spmrl-original --output /path/to/harmonised-predicate-v1
python -m unittest discover -s tests -p 'test_predicate_domains.py' -v
python revisions/prepare_data.py --bundle /path/to/harmonised-predicate-v1 --aligned /path/to/spmrl-full --output /path/to/revised-inputs
```

The upstream study has unchanged native supervision in data/constituency/LANGUAGE and current tokenizer/POS models in saved_models/LANGUAGE/1111/{tokenize,pos}. The resource bundle contains pinned vectors, character models and transformer assets. After that language's upstream training completes:

```sh
python revisions/run.py --work /path/to/upstream-study --revision /path/to/revised-inputs --upstream /path/to/resource-bundle --language korean --stage parser --device cuda:0
python revisions/run.py --work /path/to/upstream-study --revision /path/to/revised-inputs --upstream /path/to/resource-bundle --language korean --stage evaluate --device cuda:0
```

Repeat for all eight languages. The parser stage verifies frozen cache hashes and reattaches predicted tags. Outputs go to parser-predicate-v1 in each language's external model folder. Evaluation reports sentence/token F1 with jp-preprocessing and POS/constituency F1 with jp-evalb, plus gold-boundary and supplied-gold-POS diagnostics. No CoreNLP/Java scorer is required. GPU assignment and server queues remain external to Git.
