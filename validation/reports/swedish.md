# Swedish structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 14072 | 14027 | 13911 | 116 | 23 | 22 | 99.68 |
| Surface-subject placement | 9715 | 9616 | 9609 | 7 | 60 | 39 | 98.98 |
| Predicate–complement domain | 9773 | 6224 | 6114 | 110 | 1052 | 2497 | 63.69 |
| Embedded clause boundaries | 7540 | 7540 | 7303 | 237 | 0 | 0 | 100.00 |
| Coordination level and category | 4257 | 2581 | 2538 | 43 | 304 | 1372 | 60.63 |
| Nonverbal predicate representation | 2643 | 2492 | 2492 | 0 | 0 | 151 | 94.29 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 6,160 sentences and 96,346 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 4,952/5,000 original trees aligned exactly with native dependencies; 48 tree sentences and 48 dependency sentences lack an unambiguous exact match.
- dev: 494/494 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 666/666 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `flagged:finite_verbal_head_without_local_VP` | 116 |
| `exception:nonfinite_nominal_or_modifier_use` | 23 |
| `unresolved:verbal_use_or_finiteness_not_established` | 22 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `exception:postverbal_subject_continuity_policy` | 60 |
| `unresolved:native_dependency_sentence_unaligned` | 32 |
| `unresolved:subject_clause_not_identified` | 7 |
| `flagged:surface_subject_function_not_represented` | 5 |
| `flagged:ordinary_surface_subject_inside_VP` | 2 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `unresolved:source_relation_does_not_establish_selection` | 2429 |
| `exception:intervening_surface_subject` | 904 |
| `exception:native_nonverbal_governor` | 147 |
| `flagged:complement_outside_governing_projection` | 101 |
| `unresolved:governor_clause_not_identified` | 34 |
| `unresolved:native_dependency_sentence_unaligned` | 34 |
| `flagged:complement_and_governor_in_different_clauses` | 9 |
| `exception:coordination_scope_requires_review` | 1 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `flagged:source_clause_boundary_not_represented` | 237 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:two_conjunct_domains_not_identified` | 579 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 446 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 333 |
| `exception:discourse_initial_coordinator` | 304 |
| `flagged:coordination_mother_category_mismatch` | 35 |
| `unresolved:conjunct_categories_not_established` | 14 |
| `flagged:mixed_word_and_phrase_coordination_level` | 8 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:predicative_span_restructured` | 142 |
| `unresolved:nonverbal_predicative_function_not_explicit` | 9 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
