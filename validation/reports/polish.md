# Polish structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 12109 | 12109 | 12103 | 6 | 0 | 0 | 100.00 |
| Surface-subject placement | 5930 | 5928 | 5904 | 24 | 0 | 2 | 99.97 |
| Predicate–complement domain | 28953 | 10135 | 8064 | 2071 | 18798 | 20 | 35.01 |
| Embedded clause boundaries | 5981 | 5960 | 5960 | 0 | 0 | 21 | 99.65 |
| Coordination level and category | 2116 | 1677 | 1676 | 1 | 336 | 103 | 79.25 |
| Nonverbal predicate representation | 2003 | 0 | 0 | 0 | 0 | 2003 | 0.00 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 8,221 sentences and 83,491 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 6,578/6,578 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- dev: 814/821 original trees aligned exactly with native dependencies; 7 tree sentences and 7 dependency sentences lack an unambiguous exact match.
- test: 822/822 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `flagged:finite_verbal_head_without_local_VP` | 6 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:surface_subject_function_not_represented` | 24 |
| `unresolved:native_dependency_sentence_unaligned` | 2 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `exception:native_nonverbal_governor` | 10883 |
| `exception:nonverbal_or_root_predication` | 7602 |
| `flagged:complement_outside_governing_projection` | 2060 |
| `exception:intervening_surface_subject` | 310 |
| `unresolved:native_dependency_sentence_unaligned` | 20 |
| `flagged:complement_and_governor_in_different_clauses` | 11 |
| `exception:coordination_scope_requires_review` | 3 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `unresolved:reduced_or_nonfinite_SBAR_requires_review` | 21 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `exception:discourse_initial_coordinator` | 336 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 52 |
| `unresolved:two_conjunct_domains_not_identified` | 49 |
| `unresolved:conjunct_categories_not_established` | 2 |
| `flagged:coordination_mother_category_mismatch` | 1 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:nonverbal_predicative_function_not_explicit` | 1323 |
| `unresolved:predicative_span_restructured` | 680 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
