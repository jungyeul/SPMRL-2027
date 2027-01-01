# Basque structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 32767 | 32767 | 32767 | 0 | 0 | 0 | 100.00 |
| Surface-subject placement | 9476 | 9475 | 7923 | 1552 | 1 | 0 | 99.99 |
| Predicate–complement domain | 13625 | 12982 | 10137 | 2845 | 642 | 1 | 95.28 |
| Embedded clause boundaries | 15064 | 15064 | 10750 | 4314 | 0 | 0 | 100.00 |
| Coordination level and category | 6463 | 3944 | 3598 | 346 | 556 | 1963 | 61.02 |
| Nonverbal predicate representation | 2612 | 2287 | 2287 | 0 | 0 | 325 | 87.56 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 9,471 sentences and 121,676 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 7,577/7,577 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- dev: 948/948 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 946/946 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:surface_subject_function_not_represented` | 1494 |
| `flagged:ordinary_surface_subject_inside_VP` | 58 |
| `exception:postverbal_subject_continuity_policy` | 1 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `flagged:complement_outside_governing_projection` | 1954 |
| `flagged:complement_and_governor_in_different_clauses` | 891 |
| `exception:native_nonverbal_governor` | 373 |
| `exception:intervening_surface_subject` | 229 |
| `exception:coordination_scope_requires_review` | 40 |
| `unresolved:participial_or_adjectival_governor_requires_review` | 1 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `flagged:source_clause_boundary_not_represented` | 4314 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 906 |
| `unresolved:two_conjunct_domains_not_identified` | 831 |
| `exception:discourse_initial_coordinator` | 556 |
| `flagged:coordination_mother_category_mismatch` | 263 |
| `unresolved:conjunct_categories_not_established` | 224 |
| `flagged:mixed_word_and_phrase_coordination_level` | 83 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 2 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:predicative_span_restructured` | 325 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
