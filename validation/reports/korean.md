# Korean structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 76379 | 74304 | 74167 | 137 | 2036 | 39 | 97.28 |
| Surface-subject placement | 17626 | 17626 | 16657 | 969 | 0 | 0 | 100.00 |
| Predicate–complement domain | 43713 | 23796 | 23439 | 357 | 1065 | 18852 | 54.44 |
| Embedded clause boundaries | 0 | 0 | 0 | 0 | 0 | 0 | — |
| Coordination level and category | 5486 | 113 | 85 | 28 | 499 | 4874 | 2.06 |
| Nonverbal predicate representation | 0 | 0 | 0 | 0 | 0 | 0 | — |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 27,363 sentences and 350,090 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 23,010/23,010 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- dev: 2,066/2,066 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 2,287/2,287 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `exception:bound_or_nonverbal_copular_realisation` | 1540 |
| `exception:nonfinite_nominal_or_modifier_use` | 458 |
| `flagged:finite_verbal_head_without_local_VP` | 137 |
| `unresolved:verbal_use_or_finiteness_not_established` | 39 |
| `exception:fragment_or_parenthetical_use` | 38 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:ordinary_surface_subject_inside_VP` | 807 |
| `flagged:surface_subject_function_not_represented` | 162 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `unresolved:source_relation_does_not_establish_selection` | 18852 |
| `exception:native_nonverbal_governor` | 986 |
| `flagged:complement_and_governor_in_different_clauses` | 245 |
| `flagged:complement_outside_governing_projection` | 112 |
| `exception:intervening_surface_subject` | 79 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:two_conjunct_domains_not_identified` | 4805 |
| `exception:discourse_initial_coordinator` | 499 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 49 |
| `flagged:mixed_word_and_phrase_coordination_level` | 23 |
| `unresolved:conjunct_categories_not_established` | 20 |
| `flagged:coordination_mother_category_mismatch` | 5 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
