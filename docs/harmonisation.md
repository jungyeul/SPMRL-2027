# Harmonisation rules

Version 0.3 provides a shared Penn-style surface annotation over the released SPMRL terminals. Phrase category, grammatical function, and lexical POS are distinct: `NP-SBJ` is a nominal phrase in subject function, while its lexical daughter retains the language's native XPOS. Shared categories express comparative annotation choices with language-specific application criteria.

| Language | Principal original phrase labels | Target correspondences and structural choices |
| --- | --- | --- |
| Basque | `SN`, `GRUP.NOM`, `GV`, `SP`, `SA`, `SADV`, `COORD` | `NP`, `NML`, `VP`, nominal `NP`, `ADJP`, `ADVP`; coordinator-only `CONJP`, unresolved groups `X`. |
| French | `SENT`, `Sint`, `Ssub`, `Srel`, `VN`, `AP`, `AdP`, `COORD` | `S`, `S`, `SBAR`, `SBAR`, `VP`, `ADJP`, `ADVP`; explicit coordination and predicate-domain rules. |
| German | `AP`, `AVP`, `PN`, coordinated categories, `CO` | `ADJP`, `ADVP`, `NP`; coordinated mothers retain known phrase type, known unlike categories use `UCP`, unresolved scope uses `X`. |
| Hebrew | `NNPP`, `NPP`, `ADJX`, `INP`, `SYN_*`, `PREDP` | `NP`, `NP`, `ADJP`, `PP`; unary SYN omission, scope-sensitive multiword mapping, predicative function transfer. |
| Hungarian | `CP`, `V`, `V0`, `INF`, `INF0`, `PA`, `PA0`, `C0` | Broad `S`, verbal `VP`; selected unary intermediate layers omitted; clausal ambiguity reviewed. |
| Korean | `AUXP`, `MODP`, `IP` | `VP`; determiner-only MODP omission or `ADJP`; discourse `ADVP` versus `INTJ` by declared lexical evidence. |
| Polish | `wypowiedzenie`, `zdanie`, `fno`, `fwe`, `fpt`, `fps`, `fpm`, form layers | `S`, `S`, `NP`, `VP`, `ADJP`, `ADVP`, `PP`; selective unary omission and eligible utterance-shell collapse. |
| Swedish | `AP`, `AVP`, `XP` | `ADJP`, `ADVP`, `X`; source-supported function mapping and continuous predicate domains. |

This summary is not a universal string-replacement table. Conditions, ambiguities, and review policies are executable in [the converter](../harmonise_ptb.py), enumerated in [the configuration](../configs/harmonisation.json), and described in [the complete rule notes](conversion-rules.txt). Native lexical tags are not translated by these phrase-category mappings.

## Structural principles

A phrase's span changes only through an explicit construction rule. Overt finite predicates receive minimal VPs when wider grouping is blocked. Larger VP scope requires an eligible continuous domain and does not cross an explicit subject or unresolved coordination boundary. Complete coordination is typed from established phrasal conjuncts; `UCP` requires known unlike categories. Unary omission targets identified source annotation layers, not every unary branch.

No terminal is reordered, merged, or resegmented. Only `-NONE-` terminals would be removed, pruning newly empty ancestors; none occur in these source split files. Native XPOS, including Korean composite tags, is preserved. UPOS is not inferred. New OBJ/OBL functions and later Penn-style NML annotation are explicit choices of this multilingual target rather than claims of identity with the original English Penn inventory.

## Review and validation

The output is a conversion candidate, with unresolved source distinctions represented by declared broad categories and sentence-level review reasons. A review flag identifies a linguistic decision to inspect; it is not an error count. Mechanical checks establish balanced brackets, preserved ordered lexical-POS/terminal pairs, root consistency, file coverage, and matching hashes. They do not measure expert agreement.

The exact converter is identified in [data-release.json](../configs/data-release.json). The original 32 regression tests cover the paper's construction rules. All original treebanks remain external and unchanged.
