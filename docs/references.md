# Sources and attribution

The bibliography in [references.bib](../references.bib) reuses the exact preserved citation keys and entries.

- SPMRL data and shared-task setup: [Seddah et al. 2013](https://aclanthology.org/W13-4917/) (`seddah-etal-2013-SPMRL`) and [Seddah et al. 2014](https://aclanthology.org/W14-6111/) (`seddah-etal-2014-SPMRL`). Original per-language release documentation remains authoritative for native annotations and access terms.
- Penn annotation: [Marcus et al. 1993](https://aclanthology.org/J93-2004/) (`marcus-etal-1993-building`) and [Bies et al. 1995 guidelines](https://catalog.ldc.upenn.edu/docs/LDC99T42/prsguid1.pdf) (`bies-EtAl:1995`). The multilingual target makes selective, explicit extensions and preserves native XPOS.
- Stanza constituency architecture: [Bauer and Manning 2025](https://aclanthology.org/2025.iwpt-1.4/) (`bauer-manning-2025-high`). The task-specific Stanza source and [upstream license](../vendor/stanza/LICENSE) are retained.
- Non-binary bottom-up transition system: [Fernández-González and Gómez-Rodríguez 2019](https://doi.org/10.1016/j.artint.2019.07.006) (`gonzalez-rodriguez-2019-faster`). The bundled source supplies the static-oracle implementation used for these experiments.
- JP evaluation: [jp-preprocessing](https://github.com/jungyeul/jp-preprocessing) and [alignment-based PARSEVAL / jp-evalb](https://github.com/jungyeul/alignment-based-PARSEVAL). [UPSTREAM.json](../evaluation/UPSTREAM.json) pins their revisions and records integration changes.

The source treebanks and their authors retain their respective annotations and terms. No original or derived corpus files are distributed by this Git repository.
