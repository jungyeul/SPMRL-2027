# Web guidelines

The [guidelines](index.html) contain all eight language chapters, 30 paired examples, eight three-way comparisons, 86 tables and 54 tree figures. Both the guidelines and the reconstruction patches describe structural release v0.4. The complete [LaTeX source](source/guidelines.tex) and [references](source/references.bib) retain their scientific content and exact citation keys.

## Rebuild and check

```sh
python3 scripts/check_patch_release.py
python3 scripts/build_guidelines.py
python3 scripts/check_guidelines.py
python3 scripts/check_structural_validation.py
python3 scripts/check_validation_pages.py
```

These commands use only the standard library and do not train models. The source generator uses relative navigation and no owner-linked canonical URLs. Tree SVGs are preserved byte-for-byte; changing their Forest source requires the existing `latex` and `dvisvgm` rendering workflow. Do not copy LaTeX logs or other local build records into a review release.

## Preview

From the repository root, run `python3 -m http.server 8000`, then open `http://localhost:8000/`. The root entry opens `docs/`. The [baseline page](baseline.html) is generated from `baseline.md`, with HTML navigation for both root and `docs/` URLs. The Markdown file remains available as a source download. All root language URLs and their `docs/` counterparts are supported.

## Validation pages

The [validation process](validation.html), [report overview](validation-reports.html), eight language reports and English reference are static HTML. Their counts come directly from the preserved JSON in `validation/reports/`; rebuilding the site does not re-audit or alter any dataset. JSON, CSV and Markdown files remain source downloads. The generator records their hashes and verifies the HTML counts against them. Human linguistic validation remains future work.

The workflow exports both root and `docs/` entry pages, report downloads and the data-free checks. Use `python3 scripts/build_guidelines.py --export /outside-repository/site` to prepare a standalone copy. The export contains no corpus files, weights or machine-specific records.

## Anonymous website

Upload this snapshot's files to the source repository used for review. In its GitHub Pages settings, use **Deploy from a branch**, **main**, **/(root)**. In Anonymous 4open, select the same branch and enable **GitHub Pages** and **Display images**. Refresh the mirror after updating its source. The `/r/` URL is the repository view; the `/w/` URL is the rendered website. Use the generated anonymous website address in the submission.

Published references and necessary third-party notices remain present. Before sharing an updated mirror, inspect its live HTML, source downloads and archives; the hostname alone does not anonymise identifying contents.
