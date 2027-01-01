# French structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 60583 | 59654 | 59363 | 291 | 850 | 79 | 98.47 |
| Surface-subject placement | 30069 | 29584 | 28613 | 971 | 485 | 0 | 98.39 |
| Predicate–complement domain | 47741 | 40344 | 37287 | 3057 | 7393 | 4 | 84.51 |
| Embedded clause boundaries | 19538 | 17860 | 17817 | 43 | 0 | 1678 | 91.41 |
| Coordination level and category | 11973 | 2295 | 1920 | 375 | 963 | 8715 | 19.17 |
| Nonverbal predicate representation | 5246 | 5036 | 5035 | 1 | 0 | 210 | 96.00 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 18,535 sentences and 557,149 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 14,759/14,759 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- dev: 1,235/1,235 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 2,541/2,541 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `exception:nonfinite_nominal_or_modifier_use` | 615 |
| `flagged:finite_verbal_head_without_local_VP` | 291 |
| `exception:verbal_component_of_nonverbal_MWE` | 233 |
| `unresolved:verbal_use_or_finiteness_not_established` | 79 |
| `exception:fragment_or_parenthetical_use` | 2 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:ordinary_surface_subject_inside_VP` | 925 |
| `exception:postverbal_subject_continuity_policy` | 478 |
| `flagged:surface_subject_function_not_represented` | 46 |
| `exception:subject_internal_to_nonverbal_MWE` | 7 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `exception:native_nonverbal_governor` | 5229 |
| `flagged:complement_outside_governing_projection` | 3045 |
| `exception:intervening_surface_subject` | 1127 |
| `exception:nonverbal_MWE_governor` | 985 |
| `exception:coordination_scope_requires_review` | 52 |
| `flagged:complement_and_governor_in_different_clauses` | 12 |
| `unresolved:participial_or_adjectival_governor_requires_review` | 4 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `unresolved:reduced_or_nonfinite_SBAR_requires_review` | 1678 |
| `flagged:source_clause_boundary_not_represented` | 23 |
| `flagged:finite_SBAR_predication_without_inner_clause` | 20 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:two_conjunct_domains_not_identified` | 5589 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 2692 |
| `exception:discourse_initial_coordinator` | 963 |
| `flagged:coordination_mother_category_mismatch` | 298 |
| `unresolved:conjunct_categories_not_established` | 298 |
| `flagged:mixed_word_and_phrase_coordination_level` | 77 |
| `unresolved:full_UCP_conjunct_inventory_requires_review` | 76 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 60 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:predicative_span_restructured` | 203 |
| `unresolved:nonverbal_predicative_function_not_explicit` | 7 |
| `flagged:nonverbal_predicate_forced_into_verbal_category` | 1 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
