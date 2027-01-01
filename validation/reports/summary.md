# Penn-style structural audit

All eight treebanks are pinned to `0.4-predicate-domains-v1`. English PTB supplies a separately checked reference. The checks do not import the converter, learn acceptance thresholds from converted trees, or change the data.

| Language | Sentences | Verbal projection flags | Subject flags | Complement flags | Clause flags | Coordination flags | Nonverbal predicate flags |
|---|---:|---:|---:|---:|---:|---:|---:|
| [English](english.md) | 43947 | 88 | 31 | 0 | 0 | 101 | 0 |
| [Basque](basque.md) | 9471 | 0 | 1552 | 2845 | 4314 | 346 | 0 |
| [French](french.md) | 18535 | 291 | 971 | 3057 | 43 | 375 | 1 |
| [German](german.md) | 50472 | 11 | 5853 | 11996 | 0 | 2076 | 4 |
| [Hebrew](hebrew.md) | 6216 | 404 | 3 | 415 | 15 | 18 | 5 |
| [Hungarian](hungarian.md) | 10206 | 0 | 199 | 1248 | 3 | 1037 | 0 |
| [Korean](korean.md) | 27363 | 137 | 969 | 357 | 0 | 28 | 0 |
| [Polish](polish.md) | 8221 | 6 | 24 | 2071 | 0 | 1 | 0 |
| [Swedish](swedish.md) | 6160 | 116 | 7 | 110 | 237 | 43 | 0 |

These are counts of review candidates, not errors or parser scores. Consult the per-language tables for denominators, assessed coverage, exceptions and unresolved cases. A language with fewer candidates or less source evidence can have fewer flags without being more consistent.

See [the protocol and commands](../README.md), [machine-readable counts](summary.csv), and [input/source identities](manifest.json).
