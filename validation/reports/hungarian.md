# Hungarian structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 20744 | 20743 | 20743 | 0 | 0 | 1 | 100.00 |
| Surface-subject placement | 11935 | 11744 | 11545 | 199 | 3 | 188 | 98.40 |
| Predicate–complement domain | 27347 | 8223 | 6975 | 1248 | 1976 | 17148 | 30.07 |
| Embedded clause boundaries | 17115 | 17115 | 17112 | 3 | 0 | 0 | 100.00 |
| Coordination level and category | 13688 | 6052 | 5015 | 1037 | 830 | 6806 | 44.21 |
| Nonverbal predicate representation | 1025 | 1009 | 1009 | 0 | 0 | 16 | 98.44 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 10,206 sentences and 220,038 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 7,965/8,146 original trees aligned exactly with native dependencies; 181 tree sentences and 181 dependency sentences lack an unambiguous exact match.
- dev: 1,051/1,051 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 1,009/1,009 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `unresolved:verbal_use_or_finiteness_not_established` | 1 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:surface_subject_function_not_represented` | 197 |
| `unresolved:native_dependency_sentence_unaligned` | 188 |
| `exception:postverbal_subject_continuity_policy` | 3 |
| `flagged:ordinary_surface_subject_inside_VP` | 2 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `unresolved:source_relation_does_not_establish_selection` | 16725 |
| `flagged:complement_outside_governing_projection` | 1230 |
| `exception:native_nonverbal_governor` | 1010 |
| `exception:intervening_surface_subject` | 610 |
| `unresolved:native_dependency_sentence_unaligned` | 423 |
| `exception:coordination_scope_requires_review` | 356 |
| `flagged:complement_and_governor_in_different_clauses` | 18 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `flagged:source_clause_boundary_not_represented` | 3 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 5946 |
| `flagged:coordination_mother_category_mismatch` | 973 |
| `exception:discourse_initial_coordinator` | 830 |
| `unresolved:two_conjunct_domains_not_identified` | 612 |
| `unresolved:conjunct_categories_not_established` | 215 |
| `flagged:mixed_word_and_phrase_coordination_level` | 64 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 33 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:nonverbal_predicative_function_not_explicit` | 13 |
| `unresolved:predicative_span_restructured` | 3 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
