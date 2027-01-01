# English PTB reference structural audit

This is an automatic audit of declared Penn-style structural principles. Flagged cases require review; they are not adjudicated annotation errors. Exceptions and unresolved evidence are retained in the candidate totals.

| Construction | Candidates | Assessed | Conforming | Flagged | Exceptions | Unresolved | Assessed % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overt verbal projection | 150613 | 141940 | 141852 | 88 | 8490 | 183 | 94.24 |
| Surface-subject placement | 75164 | 75152 | 75121 | 31 | 9 | 3 | 99.98 |
| Predicate–complement domain | 92882 | 91540 | 91540 | 0 | 63 | 1279 | 98.56 |
| Embedded clause boundaries | 88103 | 87712 | 87712 | 0 | 0 | 391 | 99.56 |
| Coordination level and category | 26455 | 21547 | 21446 | 101 | 2503 | 2405 | 81.45 |
| Nonverbal predicate representation | 16349 | 16349 | 16349 | 0 | 0 | 0 | 100.00 |

Each row counts construction instances, not distinct sentences. The subject/complement inventory uses native gold dependency edges for SPMRL and gold phrase/function evidence for English. Unmatched native dependency candidates remain unresolved.

## Corpus and evidence coverage

Audited 43,947 sentences and 1,073,783 overt terminals across all supplied splits. Native XPOS and terminal order are preserved. No input files or parsing results were changed.


## Flag and uncertainty reasons

### Overt verbal projection

| Classification and reason | Instances |
|---|---:|
| `exception:nonfinite_nominal_or_modifier_use` | 7875 |
| `exception:clause_level_inversion_head` | 573 |
| `unresolved:verbal_use_or_finiteness_not_established` | 183 |
| `flagged:finite_verbal_head_without_local_VP` | 88 |
| `exception:fragment_or_parenthetical_use` | 42 |

### Surface-subject placement

| Classification and reason | Instances |
|---|---:|
| `flagged:ordinary_surface_subject_inside_VP` | 31 |
| `exception:fragment_subject` | 8 |
| `unresolved:subject_clause_not_identified` | 3 |
| `exception:inverted_clause_subject` | 1 |

### Predicate–complement domain

| Classification and reason | Instances |
|---|---:|
| `unresolved:governing_predicate_not_identified` | 1045 |
| `unresolved:governor_clause_not_identified` | 234 |
| `exception:nonverbal_or_root_predication` | 63 |

### Embedded clause boundaries

| Classification and reason | Instances |
|---|---:|
| `unresolved:reduced_or_nonfinite_SBAR_requires_review` | 391 |

### Coordination level and category

| Classification and reason | Instances |
|---|---:|
| `exception:discourse_initial_coordinator` | 2503 |
| `unresolved:conjunct_categories_not_established` | 1131 |
| `unresolved:unlike_or_shared_head_coordination_requires_review` | 975 |
| `unresolved:two_conjunct_domains_not_identified` | 246 |
| `flagged:coordination_mother_category_mismatch` | 74 |
| `unresolved:full_UCP_conjunct_inventory_requires_review` | 43 |
| `flagged:mixed_word_and_phrase_coordination_level` | 27 |
| `unresolved:coordination_or_fragment_scope_underspecified` | 10 |

## Interpretation

Original and harmonised unlabelled bracket overlap measures how much structure changed; it is not a measure of linguistic correctness. Labels and source annotation-layer removal also require their documented interpretation. The JSON report records exact input hashes, evidence sources and a small set of word-free flagged locations.

This audit does not replace independent linguistic review. It does not certify unresolved cases, and English reference flags have not been manually adjudicated.
