# Task-specific Stanza source

This folder contains a compact source selection from the exact Stanza fork used by the reported harmonised SPMRL BU checkpoints. Every selected Python file is copied byte-for-byte; [runtime-source.json](../../configs/runtime-source.json) pins the hashes. The public baseline exposes word/POS-pair, static-oracle, arity-specific non-binary BU parsing.

The selected modules support constituency parsing, its neural layers, POS/tokenizer compatibility, and required interfaces. Unused corpus-conversion collections, test datasets, model weights, and server scheduling are excluded. The existence of legacy interface classes does not require a CoreNLP installation; the baseline uses the bundled Python JP evaluator.

Stanza attribution and Apache 2.0 terms are preserved in [LICENSE](LICENSE).
