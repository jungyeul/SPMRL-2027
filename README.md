# Harmonised Penn-style SPMRL

**[Read the complete harmonisation guidelines](docs/index.html)** · **[Reconstruct the data](docs/data-patches.html)** · **[Run the baseline](docs/baseline.html)** · **[Validation and language reports](docs/validation-reports.html)**

This review repository contains the complete eight-language guidelines, 54 tree figures, word-free structural patches, conversion methods, a task-specific Stanza parser, the bundled evaluation framework, exact configurations and reported result records. Full treebanks, model weights, complete predictions and machine-specific experiment records are excluded.

## Reconstruct the data

Obtain the original SPMRL release separately under its applicable terms, then run from this repository's root:

```sh
python3 docs/data-patches/apply_patches.py --original /path/to/original-spmrl --output /path/to/penn-style-spmrl
```

Python 3.10 or later is sufficient. Add `--language korean`, for example, for one language. The eight patches reconstruct 24 largest train/development/test files: 136,644 sentences. Hebrew and Swedish use their largest supplied 5,000-sentence training files. Each target has one TOP root and native XPOS preterminals, including Korean composite XPOS. Words come exclusively from the supplied original files. The script checks source and output hashes and refuses to overwrite different files. See the [patch instructions](docs/data-patches/README.md).

## Guidelines and annotation scope

The [guidelines](docs/index.html) and patches describe structural release v0.4 for all eight languages. Patch metadata is pinned to `0.4-predicate-domains-v1`, and the release checker verifies the exact output hashes against that retained release. The chapters compare original SPMRL, structure-preserving SPMRL and Penn-style structural harmonisation through eight direct three-way comparisons, 30 complete sentence pairs and 86 tables. The patch payload reconstructs the primary Penn-style target; it does not reconstruct the separate structure-preserving comparison. Selected example sentences remain in the explanatory documentation. Exact source and output hashes identify the datasets.

## Baseline and results

The [baseline instructions](docs/baseline.html) document a separate frozen Stanza POS tagger followed by a word/predicted-POS-pair, static, arity-specific non-binary bottom-up parser. The ordinary parser budget is seed 1111 and ten complete passes. Sentence, token, POS and constituency scores use the bundled `jp-preprocessing` and `jp-evalb` evaluation framework with shared alignment and punctuation retained.

| Record | Scope |
| --- | --- |
| [Full v0.4 baseline results](results/full-v04.json), [table](results/full-v04-table.tex) and [verification](results/full-v04-verification.json) | Main-paper Penn-style target, pinned to retained v0.4 |
| [Structure-preserving results](results/alt-v2.json) and [table](results/alt-v2-table.tex) | Shared-label, source-structure comparison |
| [Current structural patches](docs/data-patches/README.md) | Documented v0.4 Penn-style target |

The primary result manifest contains the measured counts for all 56 main-table cells, selected checkpoint hashes, and the identities of all 24 released and recorded input files. Where byte hashes differ, complete trees were verified identical after terminal NFC and PTB bracket-alias normalization; phrase labels, functions, POS and structure are preserved. Recorded results remain tied to their dataset and checkpoint hashes. Changing packaging or supplying a different dataset does not establish a new score. Reproduction commands preserve each recorded condition's input-hash checks.

## Automatic structural validation

The [validation process](docs/validation.html) audits all eight retained v0.4 treebanks against declared Penn-style principles, using English PTB Revised (LDC2015T13) as the reference. [Per-language HTML reports](docs/validation-reports.html) provide construction-level counts, assessed coverage, flags, exceptions and unresolved cases. Controlled structural faults and behavioural tests check the implementation. The audit covers 136,644 SPMRL sentences and a 43,947-sentence English reference. All 600 controlled faults were detected; this is a check of those faults, not a linguistic accuracy estimate. Datasets and existing parsing scores are unchanged. Human linguistic validation remains future work, including adjudication of flagged and unresolved cases and sampling of automatically conforming cases; independent annotator agreement has not been measured.

Read the reports for [Basque](docs/validation-basque.html), [French](docs/validation-french.html), [German](docs/validation-german.html), [Hebrew](docs/validation-hebrew.html), [Hungarian](docs/validation-hungarian.html), [Korean](docs/validation-korean.html), [Polish](docs/validation-polish.html), [Swedish](docs/validation-swedish.html), and the [English reference and controls](docs/validation-english.html). [Machine-readable counts](validation/reports/summary.csv) and [input/source identities](validation/reports/manifest.json) accompany the HTML pages.

## Repository contents

| Location | Purpose |
| --- | --- |
| `docs/` | Guidelines, source document, figures and the single patch payload |
| `harmonise_ptb.py`, `predicate_domains.py`, `harmonise_phrase_labels.py` | Conversion methods |
| `baseline/`, `revisions/` | Preparation, parser training and evaluation |
| `evaluation/`, `vendor/stanza/` | Bundled evaluators and task-specific Stanza source |
| `configs/`, `results/`, `tests/` | Exact settings, recorded scores and checks |
| `validation/` | Independent structural checks, language profiles and word-free audit reports |
| `scripts/` | Reproducible site generation and validation |

## Website and rights

The root `index.html` opens the static guidelines in `docs/`. All guideline and patch links are relative. [Website instructions](docs/github-pages.md) explain previewing, rebuilding and publishing through an anonymous mirror. The repository/file view and the rendered website have different service URLs.

Scientific citations, exact bibliography keys and required third-party notices are retained. See [licensing and attribution](LICENSING.md) and the [patch terms note](docs/data-patches/LICENSING.md). The patches supply derived annotations and do not grant additional rights in the source corpora.
