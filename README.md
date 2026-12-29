# Harmonised Penn-style SPMRL guidelines

**[Read the complete harmonisation guidelines](index.html)** · **[Get the reconstruction patches](data-patches.html)**

This static review package contains all eight language chapters, 30 paired examples, eight three-way structural comparisons, 86 tables, 54 tree figures, the complete LaTeX guideline and its references. All guideline, figure and patch download links are relative to this package. The HTML pages can be opened locally through `index.html` or served by a static web host.

The language chapters distinguish original SPMRL, structure-preserving SPMRL and Penn-style structural harmonisation. Scientific references and their exact citation keys are retained.

## Reconstruct the data

Obtain the original SPMRL release separately under its applicable terms. From this package root, run:

```sh
python3 data-patches/apply_patches.py --original /path/to/original-spmrl --output /path/to/penn-style-spmrl
```

Python 3.10 or later is sufficient. Add `--language korean`, for example, for one language. The script verifies source and output hashes and refuses to overwrite different files. The [patch instructions](data-patches/README.md) document all eight largest train/development/test conditions, totalling 136,644 sentences. The [patch-only ZIP](data-patches.zip) is a convenient alternative download.

The eight annotation patches contain labels, topology, lexical placeholders and serialization codes. They contain no sentence strings or lexical terminals; words are recovered from the user's original files. Full datasets, trained models, complete predictions and parser source are not included. The selected example sentences in the guidelines are part of the explanatory documentation.

## Version scope

The guideline preserves the documented structural v0.4 examples and construction counts. The Korean patch includes newer aligned KAIST structures with native composite XPOS; the other seven patches retain the documented structural v0.4 targets. The [version notes](data-patches.html#versions) and exact output hashes distinguish these targets. This package does not reconstruct the separate structure-preserving comparison, and it does not change previously measured results.

## Integrity and rights

`CHECKSUMS.sha256` records this package's files. `data-patches/CHECKSUMS.sha256` independently records its patch payload. The [rights note](data-patches/LICENSING.md) is retained. No additional rights in the source corpora are granted by this review copy.
