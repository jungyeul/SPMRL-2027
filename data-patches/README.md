# Penn-style SPMRL structural patches

This review package reconstructs the Penn-style constituency trees from the user's existing original SPMRL release. It contains eight compressed annotation patches, a standard-library Python application script, and checksums. The patch payload includes no sentence text, lexical terminal strings, corpus files, trained models, or author-linked URLs.

## Apply

Run the following command from this directory, or from the root of the extracted patches ZIP. From the guideline package root, use `python3 data-patches/apply_patches.py` with the same arguments.

Python 3.10 or later is sufficient. The original directory must contain the language folders such as `BASQUE_SPMRL`, `FRENCH_SPMRL`, and `KOREAN_SPMRL`, with their released `gold/ptb` paths intact.

```sh
python3 apply_patches.py --original /path/to/original-spmrl --output /path/to/penn-style-spmrl
```

To reconstruct one language, add `--language korean`, for example. All three largest train/development/test files are reconstructed for each language. Hebrew and Swedish use the supplied 5,000-sentence training files as their largest training conditions. Outputs are written as `LANGUAGE/train.mrg`, `LANGUAGE/dev.mrg`, and `LANGUAGE/test.mrg`.

The script verifies the exact original file hashes before applying a patch and verifies the final output hashes. It never overwrites original files or an existing different output. The original SPMRL files must be obtained separately under their applicable access and licence terms.

## Annotation content

Each patch records phrase/preterminal labels, ordered tree topology, sentence order, source and target checksums, and a small surface-serialization code for each source terminal. Its lexical positions are placeholders. At application, the words are taken exclusively from the supplied original file. The serialization codes handle documented PTB bracket aliases and Unicode normalization; they do not supply new words.

The target uses one outer `TOP`, retains overt terminal order and native XPOS preterminals, and includes the current aligned KAIST Korean phrase analyses with composite native XPOS. This package reconstructs the primary Penn-style target, not the structure-preserving comparison. It reconstructs the `.mrg` tree view; it does not supply the joint dependency, morphology, tokenizer-training files, or model weights.

All 24 reconstructed files were checked byte-for-byte against the corresponding target files: 136,644 sentences across the eight languages. Checksum identities distinguish these targets from earlier reported experiment versions. Results from older tree versions should retain their original dataset identities until new evaluations complete.

## Review and rights

This review copy contains no Git history, local machine paths, owner-linked navigation or owner-linked canonical URLs. Source citations and necessary rights notices are retained. The guideline examples contain selected sentences and trees; the patch payload itself contains lexical placeholders only.

Patches contain derived structural annotations. Omitting sentence text reduces source-text redistribution but does not automatically clear rights in the annotations. See `LICENSING.md`. Original data and generated outputs remain outside any source-code repository.
