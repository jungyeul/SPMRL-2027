# Automatic structural validation

This package provides an independent, read-only audit of declared Penn-style structural principles for all eight `0.4-predicate-domains-v1` SPMRL treebanks. It covers the largest supplied training split, development and test data for each language. Hebrew and Swedish therefore use their supplied 5,000-sentence training sets. The audit imports neither the conversion code nor Stanza, and uses only Python's standard library. It does not train models, alter trees, change patches, or update parsing scores.

Read the [summary](reports/summary.md), [English reference report](reports/english.md), and the individual reports for [Basque](reports/basque.md), [French](reports/french.md), [German](reports/german.md), [Hebrew](reports/hebrew.md), [Hungarian](reports/hungarian.md), [Korean](reports/korean.md), [Polish](reports/polish.md), and [Swedish](reports/swedish.md). [CSV counts](reports/summary.csv) and [input/source identities](reports/manifest.json) support reproduction.

## Reference and scope

The structural reference is **English News Text Treebank: Penn Treebank Revised, LDC2015T13**. The audit uses WSJ sections 02–21 for training, 22 for development and 23 for test: 39,831, 1,700 and 2,416 trees, respectively. These 43,947 trees are a reference corpus for the checks, not training data for a classifier. Their annotation version must not be conflated with earlier function-stripped PTB parsing exports.

The reference view removes `-NONE-` terminals and resulting empty branches, standardizes one `TOP` wrapper, and preserves overt terminal order, POS, grammatical functions and all remaining phrase structure. Coindices are ignored when interpreting labels. The original LDC files are never rewritten. The reference manifest records their ordered relative file names and SHA-256 values, the release README identity, and the supplemental guideline identity. Neither the English data nor the reference manual is included in this repository.

The principles come from *Bracketing Guidelines for Treebank II Style* (Bies et al., 1995; existing bibliography key `bies-EtAl:1995`), particularly sections 1, 7, 13 and 15, with the revised English release and its supplemental guidelines identified explicitly. [The 1995 manual is available here](https://svn.spraakdata.gu.se/repos/richard/pub/kl2013_web/penn-manual.pdf).

English supplies hierarchical reference configurations. An English production list, SVO order, category frequency or tree-shape likelihood is not used as a universal acceptability test. Language profiles supply native POS and dependency inventories solely for auditing. Native XPOS, including Korean composite XPOS, remains unchanged. The SOV regression case verifies that an object preceding its verb within VP is accepted.

## Checks and independent evidence

| Check | Candidate and criterion |
| --- | --- |
| Overt verbal projection | Every source terminal identified as verbal by its native XPOS is inspected for a local VP projection before its closest clause boundary. Declared adjectival-predicate realizations are recognized. Nonfinite nominal/modifier uses, clause-level inversion heads and fragment uses are reported separately. Unknown finiteness is not silently treated as a finite-clause violation. |
| Surface-subject placement | Original native gold subject relations identify candidates independently of target labels. The target must represent the subject function and place it at the relevant clause level. Inverted and postverbal subject cases are separated. English candidates use retained gold `SBJ` functions. |
| Predicate–complement domain | Original gold dependency edges identify the governor and dependent. The argument extent is the largest original subtree uniquely headed by that dependent and excluding its governor. The check examines the target's governing VP chain and clause attachment. Selected PP and clausal dependents are included. English candidates use gold VP attachments with a direct verbal head and retained functions. |
| Embedded clause boundaries | Source clause spans are compared with the target, and target SBAR shells are inspected for an inner clause when finite predication is present. A missing source boundary is a review flag, not proof that its restructuring was illegitimate. This distinguishes boundary retention from a complete semantic judgment of embedding. |
| Coordination | Native coordinator POS identifies candidates. The nearest structurally delimited left and right branches determine the observable coordination level and category. Word and phrase coordination are distinguished. Multiword coordinator expressions and underspecified UCP inventories are separated. Shared material, ellipsis and semantic conjunct scope still require review. |
| Nonverbal predicate representation | Source predicative functions, supplemented by native gold predicative dependencies, identify nominal, adjectival and adpositional predicate candidates. The check records overt/bound copular realizations and flags a nonverbal predicate forced into a bare verbal category. |

`profiles.json` declares the inventories and evidence limits. It contains no conversion actions or learned acceptance thresholds. Independence refers to separate code and original annotation evidence; this is not a blinded external linguistic assessment. The original dependency annotations provide a separate source of structural evidence; they do not supply a newly adjudicated semantic gold standard. Logical subjects, adposition-internal objects and ordinary modifiers must not automatically become surface subjects or selected verbal complements.

Bare Hungarian `OBL`, selection-uncertain Swedish `OA`, and Korean `sub` do not by themselves establish selected complementation. These candidates remain unresolved. Native relations with a nonverbal governor are recorded separately rather than forced into a verbal analysis. Explicit French nonverbal MWE annotations and Hebrew pronominal copulas with nonverbal predicates are also separated. A lexical item cannot borrow the VP of a surrounding matrix clause through an intervening nominal or adpositional projection. Clause-level grammatical functions are distinct from semantic agents.

## Coverage and classifications

Every emitted candidate receives exactly one classification:

- **Conforming:** the candidate satisfies the stated structural check with the available evidence.
- **Flagged:** the query identifies a structural concern for review. It is not an adjudicated linguistic error.
- **Exception:** an explicitly recognized realization lies outside the ordinary construction test. It is retained in the denominator and is not counted as conforming.
- **Unresolved:** selection, scope, lexical classification or source alignment is insufficient to decide automatically.

The candidate total is the sum of those four counts. Automatically assessed instances are conforming plus flagged instances. Assessed coverage divides that count by all candidates; a flag proportion divides flags by assessed instances. Counts refer to construction instances, not distinct sentences. The package does not produce a single linguistic accuracy score. Coverage is relative to the declared source inventories; underspecified or unrecognized relations can hide additional arguments that require linguistic review.

All original trees are audited. Native dependency sentences align by exact NFC-normalized overt yields, with the six standard PTB bracket aliases interpreted literally. Identical parallel order is used when available. Otherwise, monotonic exact matching accepts only unique yields; ambiguous repeated sentences are not guessed. Unmatched native subject/complement candidates remain unresolved in the inventory. Trees without an aligned dependency sentence still receive the intrinsic projection, clause, coordination and source-predication checks. The reports expose both kinds of missing coverage.

Fronting and wh-marking, an intervening surface subject, relevant clause/predicate coordination, inversion and parenthetical interruptions are distinguished where the available structure establishes them. The implementation does not fully analyze head movement, ellipsis, quotation, argument selection or discontinuous dependencies. These can generate flags that require language-specific adjudication. In particular, a source dependency and the source constituency analysis can encode different head or attachment conventions; a disagreement with that dependency is evidence to inspect, not a reason to rewrite the tree automatically.

## English calibration and controls

The full normalized English reference is audited, including its flags and unresolved cases. Its reference flag rate is not a manually established false-positive rate. No English flags are hidden to create a perfect positive control. English complement candidates are drawn from gold VP attachments, so their unmodified containment success is expected by construction; the held-source perturbations test the response to structural changes.

The controlled evaluation separately selects the first 100 explicit canonical source configurations for each of the six checks from English training order. Selection uses source configurations, not the validator's outcomes. It constructs six types of faults in memory: removing a finite verb's VP, placing an ordinary subject inside VP, lifting a simple VP object's NP to clause level, removing an SBAR's inner clause, changing a clear coordination mother's category, and replacing a nonverbal predicative category with VP. Every original and altered instance is scored. Overt words, order and POS must remain identical.

These 600 perturbations measure detection of those controlled faults. They do not establish sensitivity to all naturally occurring errors or linguistic validity across languages. The behavioural regression tests additionally cover clause scope, SOV order, inversion, nominal gerunds, ambiguous obliques, multiword coordinators and UCP uncertainty. The JSON English report gives the complete control counts.

## Reproduction

Use Python 3.10 or later; no neural dependencies, Java, external POS tagger or GPU are needed. Obtain the original SPMRL release and the English PTB Revised release separately. Keep every corpus and the detailed audit output outside Git.

Reconstruct the exact retained v0.4 targets, or use an existing matching reconstruction:

```sh
python3 docs/data-patches/apply_patches.py \
  --original /path/to/original-spmrl \
  --output /outside-repository/penn-v04
```

Prepare the English audit view directly from the release:

```sh
python3 -m validation.reference \
  --release /path/to/LDC2015T13-penntree \
  --output /outside-repository/english-reference
```

Run all eight treebanks and the reference:

```sh
python3 -m validation.audit \
  --original /path/to/original-spmrl \
  --harmonised /outside-repository/penn-v04 \
  --english-train /outside-repository/english-reference/train.mrg \
  --english-dev /outside-repository/english-reference/dev.mrg \
  --english-test /outside-repository/english-reference/test.mrg \
  --english-manifest /outside-repository/english-reference/reference.json \
  --reports validation/reports \
  --details /outside-repository/audit-locations.jsonl.gz
```

The source and target hashes are checked against the retained patch release before report generation. Any target whose hash differs from the retained v0.4 release is rejected. Native dependency files are taken from the corresponding original `gold/conll` splits, and their exact hashes are recorded and rechecked. Reports pin the audit implementation and profile hashes, and the runner checks that existing parsing-result files remain unchanged.

`--details` is optional and is refused inside the repository. It contains word-free candidate locations. Sentence ordinals are one-based within the normalized split; terminal spans are zero-based, with the right boundary excluded. Governor offsets are zero-based. The public reports contain aggregate counts and a small set of word-free flagged locations, not sentence strings or full trees.

Run the behavioural checks with:

```sh
python3 -m unittest discover -s tests -p test_structural_validation.py -v
python3 scripts/check_structural_validation.py
```

## Interpretation of structural change

The JSON reports also count source and target internal nodes, changed unlabelled tree shapes, and unlabelled bracket overlap with multiplicity. Technical roots and POS preterminals are excluded. Source annotation-layer nodes are included, so removing such layers also changes these counts. This describes the extent of conversion; it is not parser F1, linguistic agreement, or evidence that one annotation scheme is better.

The existing constituency-parsing scores remain results for their recorded data and model identities. This audit leaves them unchanged. Human linguistic validation remains future work, including adjudication of flagged and unresolved cases and sampling of automatically conforming cases. Independent annotator agreement has not been measured.
