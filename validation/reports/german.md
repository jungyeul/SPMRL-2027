# German structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 106860 | 106238 | 106227 | 11 | 9 | 613 | 99.42 |
| Surface-subject placement | 64416 | 60392 | 54539 | 5853 | 0 | 4024 | 93.75 |
| Predicate–complement domain | 92700 | 63887 | 51891 | 11996 | 21009 | 7804 | 68.92 |
| Embedded clause boundaries | 8164 | 8164 | 8164 | 0 | 0 | 0 | 100.00 |
| Coordination level and category | 22044 | 13408 | 11332 | 2076 | 1632 | 7004 | 60.82 |
| Nonverbal predicate representation | 8879 | 5419 | 5415 | 4 | 0 | 3460 | 61.03 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 50,472 sentences and 888,238 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.

- train: 40,472/40,472 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- dev: 5,000/5,000 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.
- test: 5,000/5,000 original trees aligned exactly with native dependencies; 0 tree sentences and 0 dependency sentences lack an unambiguous exact match.

## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `unresolved:verbal_use_or_finiteness_not_established` | 613 |
| `flagged:finite_verbal_head_without_local_VP` | 11 |
| `exception:nonfinite_nominal_or_modifier_use` | 9 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:surface_subject_function_not_represented` | 5850 |
| `unresolved:subject_clause_not_identified` | 4024 |
| `flagged:ordinary_surface_subject_inside_VP` | 3 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `exception:intervening_surface_subject` | 15610 |
| `flagged:complement_and_governor_in_different_clauses` | 9961 |
| `unresolved:governor_clause_not_identified` | 7804 |
| `exception:native_nonverbal_governor` | 5260 |
| `flagged:complement_outside_governing_projection` | 2035 |
| `exception:coordination_scope_requires_review` | 139 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `unresolved:two_conjunct_domains_not_identified` | 4561 |
| `unresolved:conjunct_categories_not_established` | 2010 |
| `exception:discourse_initial_coordinator` | 1632 |
| `flagged:mixed_word_and_phrase_coordination_level` | 1389 |
| `flagged:coordination_mother_category_mismatch` | 687 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 277 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 156 |

### Nonverbal predicate representation

| Classification and reason | Instances |
|---|---:|
| `unresolved:predicative_span_restructured` | 3319 |
| `unresolved:nonverbal_predicative_function_not_explicit` | 114 |
| `unresolved:predicative_category_requires_language_review` | 27 |
| `flagged:nonverbal_predicate_forced_into_verbal_category` | 4 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
