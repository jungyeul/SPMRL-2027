# Baseline and reproduction

The reported system is a static-oracle, canonical arity-specific non-binary BU parser in the bundled Stanza fork. A separate frozen Stanza XPOS tagger supplies word/POS pairs. Sentence/token boundaries are supplied for parser training and development selection, and are predicted by the frozen tokenizer for the end-to-end test condition.

## Parsing and input policy

`SHIFT` pushes the next POS-tagged terminal. `REDUCE(X, k)` combines the top k completed stack items into a phrase labeled X. The action introduces and completes the nonterminal in one step. Training uses gold postorder action sequences and teacher forcing. The inventory includes only training-observed label/arity pairs; no development or test actions are added and no binarisation or arbitrary arity cap is imposed.

Function tags are retained in training/output labels. The reported phrase F1 removes functional suffixes, so these are not category-only training experiments. POS is external to parser actions. Unknown supplied input tags use the ordinary unknown-tag embedding; supplied preterminals remain in the output. There is no bare-word experiment in this repository.

## Training arities

The largest observed reduction arity in each full training split is:

| Language | Maximum training arity |
| --- | ---: |
| Basque | 23 |
| French | 34 |
| German | 54 |
| Hebrew | 48 |
| Hungarian | 45 |
| Korean | 23 |
| Polish | 13 |
| Swedish | 31 |

These are observed maxima, not manually selected caps; each label has its own training-observed arity inventory. See [arity.json](../configs/arity.json).

## Training budget and model settings

| Setting | Reported value |
| --- | --- |
| Seed | 1111 |
| Budget | 10 complete passes, `epoch_size=0`, duplicate trees retained |
| Parser encoder | Two width-512 BiLSTM layers |
| Learned lexical/POS dimensions | 100 / 20 |
| Composition | Stanza `MAX` |
| Word vectors | Frozen Stanza `conll17` |
| Character LMs | Frozen released forward/backward models where available |
| Transformer | Learned mixture of final four layers; frozen BF16 base |
| LoRA | FP32; rank 64, alpha 128, dropout 0.1 |
| LoRA targets | `query`, `value`, `output.dense`, `intermediate.dense` |
| Optimizer | AdamW, parser LR 0.001, adapter LR 0.00002 |
| Rates / weight decay | Constant / 0 |
| Loss / batch size | Mean action cross-entropy / 16 |
| Gradient clipping | Global norm 5 |
| Disabled | Multistage training, dynamic-oracle sampling, forced errors, duplicate removal |
| Checkpoint selection | Highest development JP constituent F1; earliest tie |

The native CLI's transformer LR value is a multiplier; the shared optimizer explicitly sets the effective adapter LR to 0.00002. Gradient checks establish nonzero adapter gradients/updates and no gradients in the frozen base. Frozen upstream POS uses in-sample training predictions from its final full-condition tagger, rather than jackknifed tags. Its own training schedule is separate from the ten-pass parser budget; no upstream training is repeated by these commands.

Language-specific transformer identities, revisions, character-LM choices, and all numerical settings are in [experiment.json](../configs/experiment.json). [runtime-source.json](../configs/runtime-source.json) pins every selected Stanza source file byte-for-byte. The compact package contains only source dependencies required by the task-specific runtime; it contains no datasets, weights, or scheduling tools.

## Environment

Use Python 3.12. The reported GPU runtime is PyTorch 2.6.0+cu124. Install a compatible PyTorch build first, then the other pinned dependencies:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
python -m pip install -r requirements.txt
python -m baseline.check_sources
```

Conversion and its 32 synthetic regression tests need only the standard library. Neural baseline commands require the model dependencies. No CoreNLP or Java scorer is used.

## Convert and prepare

The commands below use the retained v0.4 target reconstructed by the [structural patches](data-patches.html). Keep the original data, reconstructed trees, declared frozen upstream models, work folder and outputs outside Git. Preparation checks every selected split against the exact release hashes before loading models.

```sh
python3 docs/data-patches/apply_patches.py \
  --original /path/to/original-spmrl --output /outside-repository/penn-v04
python -m baseline.prepare --data /outside-repository/penn-v04 \
  --upstream /path/to/shared-spmrl-upstream --work /path/to/new-experiment
```

The patch application verifies original and target hashes and refuses to overwrite different files. Preparation verifies retained v0.4 release hashes, selects the largest training split, reuses unambiguous cached POS predictions, and runs only frozen POS inference for additional sentences or ambiguous cache entries. No supplied gold POS enters that inference. The full sets include three Hungarian and one Swedish training sentences absent from the earlier aligned upstream training corpus.

## Train and evaluate all eight languages

Defaults use seed 1111 internally; a different explicit `--seed` requires matching declared upstream artifacts. Each parser trains for ten full passes and can resume compatible saved state. Run languages sequentially or manage resources externally; scheduling is intentionally outside this repository.

```sh
for language in basque french german hebrew hungarian korean polish swedish; do
  python -m baseline.train --work /path/to/experiment \
    --upstream /path/to/shared-spmrl-upstream --language "$language" --device cuda:0
  python -m baseline.evaluate --work /path/to/experiment \
    --upstream /path/to/shared-spmrl-upstream --language "$language" \
    --output /path/to/evaluation --device cuda:0
done
```

Training writes selected and final-state checkpoints under the external work folder, then gold-boundary development/test predictions. Evaluation adds raw-text and supplied-gold-POS test predictions and rescores the cached predicted-POS condition. The same selected checkpoint is used for all three conditions. Outputs include CoNLL-U Plus, bracketed trees, score counts, and alignment records. Model hashes and complete test coverage are checked; gold-boundary rescoring must reproduce the saved counts exactly.

## Evaluation

| Measure | Evaluator and matching rule |
| --- | --- |
| Sentence F1 | `jp-preprocessing`, aligned sentence boundaries |
| Token F1 | `jp-preprocessing`, aligned terminal boundaries |
| POS F1 | `jp-evalb` terminals, one-to-one alignment and identical XPOS |
| Constituency F1 | `jp-evalb`, labeled aligned spans, multiset matching |

Precision divides matches by system items; recall divides by gold items. POS includes all terminals, including punctuation. Sentence/token splits and merges remain in the evaluation through a shared passage-level alignment. Constituent scoring excludes the technical root and POS preterminals, preserves repeated bracket counts, strips function suffixes, and retains punctuation in the terminal sequence. Sources and integration changes are documented in [evaluation/README.md](../evaluation/README.md).

The raw condition uses reconstructed SPMRL passages and their frozen tokenizer/POS caches, not newly recovered original documents. Different annotation schemes have different scored bracket inventories; original-versus-harmonised F1 is not an identical-target accuracy comparison.

## Checks

```sh
python -m unittest discover -s tests -v
python -m baseline.check_sources
```

The main-paper scores are in [full-v04.json](../results/full-v04.json), with the [table](../results/full-v04-table.tex) and [verification record](../results/full-v04-verification.json). The manifest contains measured score counts and checkpoint identities for all eight languages. Recorded parser-input byte hashes and released file hashes are both preserved; their complete tree identities were verified under terminal NFC and PTB bracket-alias normalization without changing phrase labels, functions, POS or structure. No training is launched by the checks.
