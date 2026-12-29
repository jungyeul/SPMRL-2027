# Harmonised Penn-style SPMRL

**[Read the harmonisation guidelines](https://jungyeul.github.io/SPMRL-2027/)** · **[Get the data patches](https://jungyeul.github.io/SPMRL-2027/data-patches.html)**

This repository provides eight-language harmonisation guidelines, structural patches for independently obtained SPMRL data, and code for the static bottom-up parsing baseline and JP evaluation. Full treebanks, model weights, complete predictions and machine-specific experiment records stay outside Git.

## Reconstruct the data

Obtain the original SPMRL release under its applicable terms, then run:

```sh
python3 docs/data-patches/apply_patches.py --original /path/to/original-spmrl --output /path/to/penn-style-spmrl
```

Python 3.10 or later is sufficient. The patches reconstruct all 24 largest train/development/test files for Basque, French, German, Hebrew, Hungarian, Korean, Polish and Swedish: 136,644 sentences. Hebrew and Swedish use their largest supplied 5,000-sentence training files. Native XPOS, including Korean composite tags, and overt terminal order are retained under one `TOP` root.

Words come exclusively from the user's original files. The script checks source and output hashes and refuses to overwrite different files. The [patch instructions](docs/data-patches/README.md) describe single-language application and the exact scope. The current Korean patch includes the newer aligned KAIST structures. These are `.mrg` tree patches; they do not supply joint dependency/morphology files or models.

## Language guidelines

- [Basque](https://jungyeul.github.io/SPMRL-2027/basque.html)
- [French](https://jungyeul.github.io/SPMRL-2027/french.html)
- [German](https://jungyeul.github.io/SPMRL-2027/german.html)
- [Hebrew](https://jungyeul.github.io/SPMRL-2027/hebrew.html)
- [Hungarian](https://jungyeul.github.io/SPMRL-2027/hungarian.html)
- [Korean](https://jungyeul.github.io/SPMRL-2027/korean.html)
- [Polish](https://jungyeul.github.io/SPMRL-2027/polish.html)
- [Swedish](https://jungyeul.github.io/SPMRL-2027/swedish.html)

Each chapter compares original SPMRL, structure-preserving SPMRL and Penn-style structural harmonisation. The preserved v0.4 guideline contains eight three-way comparisons, 30 complete sentence pairs and 86 tables. [Version and reconstruction notes](https://jungyeul.github.io/SPMRL-2027/data-patches.html) distinguish that guideline snapshot from the newer Korean patch. Source analyses retain their own linguistic motivations.

## Baseline and results

[Baseline instructions](docs/baseline.md) document the separate Stanza POS tagger, word/predicted-POS-pair static non-binary BU parser, pretrained resources, seed 1111, ten full passes, and `jp-preprocessing`/`jp-evalb` evaluation. [Structure-preserving preparation and evaluation](docs/shared-phrase-labels.md) document the comparison target.

| Record | Annotation target |
| --- | --- |
| [Full baseline results](results/full.json) and [table](results/full-table.tex) | Historical v0.3 target identified in the result record |
| [Structure-preserving results](results/alt-v2.json) and [table](results/alt-v2-table.tex) | Shared-label, source-structure comparison; all eight languages complete |
| [Current data patches](docs/data-patches/README.md) | Penn-style target, including the revised KAIST Korean structures |

Patches do not update previously measured scores. A checkpoint and its evaluation remain tied to the exact recorded tree hashes. [Baseline preparation](docs/baseline.md#convert-and-prepare) retains its historical v0.3 input checks; the new patch outputs must not be passed off as that earlier release.

## Repository contents

| Location | Purpose |
| --- | --- |
| `docs/` | Static guidelines, outlined tree figures and the single patch download payload |
| `harmonise_ptb.py`, `predicate_domains.py`, `harmonise_phrase_labels.py` | Versioned conversion methods |
| `baseline/`, `revisions/` | Reproducible preparation, parser training and evaluation |
| `evaluation/`, `vendor/stanza/` | Pinned JP evaluators and task-specific Stanza source |
| `configs/`, `results/`, `tests/` | Exact settings, recorded scores and checks |
| `scripts/` | Static-site generation and validation |

## Rights and anonymous review

Original SPMRL data must be obtained separately. Patches contain derived structural annotations; omitting words does not automatically clear annotation-redistribution rights. See [licensing and attribution](LICENSING.md) and the [patch-specific terms note](docs/data-patches/LICENSING.md).

This public repository and its website are not anonymous. For anonymous review, share a separate export of `docs/data-patches/` without Git metadata through an anonymous channel. Required source attribution and licence notices must remain intact.

## Maintain the website

[Website instructions](docs/github-pages.md) explain the existing GitHub Pages deployment. The homepage, all eight language URLs, their `/docs/` counterparts and the data-patches page are preserved. No training runs during site deployment.
