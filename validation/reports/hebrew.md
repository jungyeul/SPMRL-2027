# Hebrew structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 16664 | 16009 | 15605 | 404 | 653 | 2 | 96.07 |
| Surface-subject placement | 9065 | 9063 | 9060 | 3 | 2 | 0 | 99.98 |
| Predicate–complement domain | 21941 | 10542 | 10127 | 415 | 8371 | 3028 | 48.05 |
| Embedded clause boundaries | 16224 | 16074 | 16059 | 15 | 0 | 150 | 99.08 |
| Coordination level and category | 2589 | 606 | 588 | 18 | 341 | 1642 | 23.41 |
| Nonverbal predicate representation | 3407 | 1635 | 1630 | 5 | 437 | 1335 | 47.99 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 6,216 sentences and 156,345 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 5,000/5,000 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- dev: 500/500 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 716/716 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `flagged:finite_verbal_head_without_local_VP` | 404 |
| `exception:bound_or_nonverbal_copular_realisation` | 316 |
| `exception:nonfinite_nominal_or_modifier_use` | 309 |
| `exception:fragment_or_parenthetical_use` | 26 |
| `exception:clause_level_inversion_head` | 2 |
| `unresolved:verbal_use_or_finiteness_not_established` | 2 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:surface_subject_function_not_represented` | 3 |
| `exception:postverbal_subject_continuity_policy` | 2 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `exception:nonverbal_or_root_predication` | 4121 |
| `exception:native_nonverbal_governor` | 3312 |
| `unresolved:source_relation_does_not_establish_selection` | 3005 |
| `exception:intervening_surface_subject` | 837 |
| `flagged:complement_outside_governing_projection` | 408 |
| `exception:copular_nonverbal_predication` | 60 |
| `exception:inversion_or_fragment` | 30 |
| `unresolved:governor_clause_not_identified` | 13 |
| `unresolved:governing_predicate_not_identified` | 10 |
| `exception:coordination_scope_requires_review` | 9 |
| `flagged:complement_and_governor_in_different_clauses` | 7 |
| `exception:parenthetical_interruption` | 2 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `unresolved:reduced_or_nonfinite_SBAR_requires_review` | 150 |
| `flagged:source_clause_boundary_not_represented` | 12 |
| `flagged:finite_SBAR_predication_without_inner_clause` | 3 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:two_conjunct_domains_not_identified` | 1386 |
| `exception:discourse_initial_coordinator` | 341 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 153 |
| `unresolved:conjunct_categories_not_established` | 85 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 18 |
| `flagged:coordination_mother_category_mismatch` | 11 |
| `flagged:mixed_word_and_phrase_coordination_level` | 7 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:predicative_span_restructured` | 912 |
| `exception:overt_or_bound_copular_realisation` | 437 |
| `unresolved:predicative_category_requires_language_review` | 339 |
| `unresolved:nonverbal_predicative_function_not_explicit` | 84 |
| `flagged:nonverbal_predicate_forced_into_verbal_category` | 5 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
