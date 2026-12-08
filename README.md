# Penn-style harmonised SPMRL

**Eight SPMRL languages, a shared Penn-style constituency view, and a reproducible raw-text-to-constituency baseline.**

SPMRL-2027 harmonises the constituency annotations of **Basque, French, German, Hebrew, Hungarian, Korean, Polish, and Swedish**. The source treebanks provide linguistically motivated analyses. This project expresses selected phrase categories, grammatical functions, and constituent domains through a common Penn-style organisation, preserving each sentence's overt terminals, order, punctuation, and native lexical POS inventory.

The latest harmonisation is **v0.4, predicate-domains-v1**, with all eight full-data train/dev/test splits regenerated. It groups source-supported phrasal complements with their selecting predicate, preserves declared surface-order and scope exceptions, and uses exactly one `TOP` root. Native words and XPOS remain unchanged. See [the finalised rules and reproduction commands](docs/predicate-domains.md). Arabic is outside the current release.

The revised **original-phrase-structure alternative, v2**, maps every retained phrase to the shared inventory, removes declared non-phrasal annotation layers, and collapses redundant same-category unary chains while preserving native XPOS and original phrasal attachments. See [the rules and reproduction commands](docs/shared-phrase-labels.md). The **alt v2** baseline uses the same pretrained/LoRA static BU protocol, seed 1111, and ten complete passes; its results remain separate. The [earlier node-preserving v1 alternative](docs/label-only.md) and its trained results remain separate. Verified [alt v2 results](results/alt-v2.json) and the [LaTeX table](results/alt-v2-table.tex) currently cover seven completed languages; German remains pending.

**The results below remain the archived v0.3 baseline.** New v0.4 parser runs use the same seed-1111, ten-pass pretrained static BU condition and reuse the current tokenizer/POS training. Revised-data results will be added after training and JP evaluation finish; v0.3 scores are not relabelled as v0.4 scores.

**No datasets, trained weights, or complete predictions are stored in this repository.** Use the existing external dataset folders. This repository contains the converter, compact model-compatible Stanza source, JP evaluators, exact baseline settings, reproduction commands, and reported results.

## Online conversion guidelines

The [web guideline](https://jungyeul.github.io/SPMRL-2027/) presents structural **v0.4** language by language, with 30 original/harmonised sentence pairs, scalable Forest diagrams, label mappings, construction inventories, glosses and references. Read the [local HTML version](docs/index.html) or see [website maintenance and GitHub Pages setup](docs/github-pages.md). The supplied [single-file LaTeX source](docs/source/guidelines.tex) is preserved. The website is documentation; datasets and trained models remain outside Git.

## What is harmonised

- Shared phrase categories include `S`, `NP`, `VP`, `PP`, `ADJP`, `ADVP`, `NML`, and coordination categories.
- Function suffixes include `SBJ`, `OBJ`, `OBL`, `PRD`, and source-supported modifier functions.
- Native POS tags remain lexical preterminals, serving as XPOS. Korean composite tags remain single tags. UPOS mapping is deferred.
- Selected source-specific unary layers are omitted; some predicate and coordination groupings are reorganised using language-specific rules.
- The output preserves terminal segmentation and order, introduces no null elements, and uses `TOP` as its technical root. It is not binarised.

An illustrative, constructed Swedish target tree for “Eva is sleeping”:

```text
(TOP (S (NP-SBJ (PM Eva)) (VP (VB sover)) (MAD .)))
```

The primary conversion output is one bracketed tree per line, with a parallel sentence-level change/review record. End-to-end evaluation uses CoNLL-U Plus with `CONST:OPEN` and `CONST:CLOSE` after the ten standard columns. See [harmonisation](docs/harmonisation.md) and [formats](docs/formats.md).

## Languages and full-data splits

| Language | Full train | Dev | Test |
| --- | ---: | ---: | ---: |
| Basque | 7,577 | 948 | 946 |
| French | 14,759 | 1,235 | 2,541 |
| German | 40,472 | 5,000 | 5,000 |
| Hebrew | 5,000 | 500 | 716 |
| Hungarian | 8,146 | 1,051 | 1,009 |
| Korean | 23,010 | 2,066 | 2,287 |
| Polish | 6,578 | 821 | 822 |
| Swedish | 5,000 | 494 | 666 |

“Full” means the largest supplied training split. Hebrew and Swedish use the release's 5,000-sentence files as their full condition; there is no separate Train5k experiment here. The harmonised release preserves all source sentences. The shared upstream taggers were trained on the earlier aligned corpus; three additional Hungarian and one Swedish training sentences are tagged with those same frozen models.

| Language | Source and main correspondence |
| --- | --- |
| Basque | Basque SPMRL treebank; `SN`/`GRUP.NOM` → `NP`/`NML`, with case-marked nominals retained as nominal phrases. |
| French | French Treebank; verbal nuclei and explicit coordination tails receive Penn-style predicate and conjunct organisation. |
| German | TIGER 2.2 via the **already continuous SPMRL PTB adaptation**; source functions support nominal projections and overt VP domains. |
| Hebrew | Modern Hebrew Treebank; native segmented terminals are retained while unary `SYN_*` layers and eligible predicative wrappers are simplified. |
| Hungarian | Szeged Treebank; clause and verbal projections are harmonised, with functions recovered only from explicit source evidence. |
| Korean | KAIST treebank; eojeol terminals and composite XPOS are preserved while phrase functions and selected predicate structure are harmonised. |
| Polish | Składnica; validated Świgra grammar derivations are expressed through common phrases with selected unary form layers omitted. |
| Swedish | Talbanken05; phrase categories and native functions are mapped while eligible overt predicate domains receive VP structure. |

[Dataset descriptions](docs/datasets.md) explain the source distinctions and the changes for each language. Our German data do **not** restore native TIGER discontinuities.

## Baseline parser

**Raw text → predicted sentence/token boundaries → predicted XPOS → Penn-style constituency tree.**

The baseline is our Stanza implementation of **canonical arity-specific non-binary bottom-up parsing with a static oracle**. `SHIFT` consumes a **(word, predicted POS)** pair. `REDUCE(label, arity)` combines completed children into a phrase. POS is predicted by a separate frozen Stanza tagger; it is not predicted by parser actions.

The reported full-data parsers use pretrained lexical/character/transformer representations with **LoRA fine-tuning**, seed **1111**, and **10 complete passes** (`epoch_size=0`). The earliest checkpoint with the best development constituent F1 is selected. All three test conditions use that same checkpoint. See [exact settings and commands](docs/baseline.md).

**Function tags are retained during training and in output trees; the reported constituent score strips function suffixes.** These are function-tagged training runs, not category-only training runs. No bare-word baseline is included.

## Results

All values are **test F1 percentages** on Penn-style harmonised SPMRL, using **jp-preprocessing** for sentence/token boundaries and **jp-evalb** for POS and constituency. Shared passage/sentence/terminal alignment retains segmentation mismatches and punctuation. Gold boundaries supply sentences and tokens; gold POS additionally supplies preterminal tags. No CoreNLP/Java scorer is required.

| Language | End-to-end sent. | Tok. | POS | Const. | Gold-boundary POS | Const. | Gold-POS const. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Basque | 100.00 | 100.00 | 96.82 | 88.39 | 96.82 | 88.39 | 90.12 |
| French | 93.69 | 99.93 | 98.25 | 86.45 | 98.29 | 86.90 | 87.07 |
| German | 89.16 | 99.97 | 98.75 | 91.97 | 98.78 | 92.88 | 93.00 |
| Hebrew | 99.09 | 99.94 | 97.31 | 89.89 | 97.37 | 89.99 | 90.52 |
| Hungarian | 98.06 | 99.93 | 98.14 | 91.84 | 98.21 | 92.00 | 92.70 |
| Korean | 99.93 | 99.93 | 83.42 | 86.30 | 83.47 | 86.32 | 87.12 |
| Polish | 98.42 | 99.98 | 98.70 | 96.01 | 98.73 | 96.28 | 96.47 |
| Swedish | 96.68 | 100.00 | 98.92 | 89.85 | 98.91 | 90.13 | 90.32 |

The raw condition uses the stored reconstructed SPMRL passages and frozen upstream predictions. Results on the original SPMRL annotations have different gold brackets and labels and are not an identical-target accuracy comparison.

[Unrounded scores and counts](results/full.json), [LaTeX table](results/full-table.tex), and [verification](results/verification.json) accompany the reported values. Every language completed all ten parser passes and all three test conditions. Gold-boundary rescoring reproduced the saved counts exactly; frozen model hashes were unchanged.

## Reproduce

The converter uses only Python's standard library:

```sh
python3.12 harmonise_ptb.py --source /path/to/spmrl-original --output /path/to/harmonised-v0.3
python3.12 -m unittest discover -s tests -p 'test_harmonise.py' -v
```

For the pretrained parser, install [the pinned environment](docs/baseline.md#environment), then use externally stored data and the shared tokenizer/POS bundle:

```sh
python -m baseline.prepare --data /path/to/harmonised-v0.3 --upstream /path/to/shared-spmrl-upstream --work /path/to/experiment
python -m baseline.train --work /path/to/experiment --upstream /path/to/shared-spmrl-upstream --language swedish --device cuda:0
python -m baseline.evaluate --work /path/to/experiment --upstream /path/to/shared-spmrl-upstream --language swedish --output /path/to/evaluation --device cuda:0
```

Seed 1111 is internal by default. `--seed` selects another seed when matching upstream artifacts are supplied. The parser always runs ten full passes in this baseline. Repeat training/evaluation for the eight languages as shown in [the reproduction guide](docs/baseline.md). All generated files must remain outside this repository; the commands reject repository-local output paths.

## Repository contents

- `harmonise_ptb.py`, `configs/harmonisation.json`: versioned linguistic conversion and policy.
- `baseline/`, `configs/experiment.json`: portable preparation, full-data static BU training, and evaluation.
- `vendor/stanza/`: compact, byte-identical source selection from the trained Stanza fork and its license.
- `score.py`, `spmrl_data.py`, `evaluation/`: shared JP scoring and CoNLL-U Plus handling.
- `docs/`, `results/`, `tests/`: descriptions, settings, scores, and regression checks.

No machine-specific job queues or server launch records are included. Original SPMRL data and derived resources remain subject to their source terms. Source attribution and preserved citation keys are in [references](docs/references.md).
