# Web guidelines

The HTML guideline is published at **https://jungyeul.github.io/SPMRL-2027/** once GitHub Pages is enabled and these changes are pushed. It follows the reading/navigation approach of [Korean treebanks](https://jungyeul.github.io/korean-treebanks/), with English pages for all eight SPMRL languages.

The preserved source is [source/guidelines.tex](source/guidelines.tex). This is the supplied structural **v0.4-predicate-domains-v1** guide, with 30 complete original/harmonised sentence pairs, 86 mapping/inventory/decision tables and 49 construction or inventory sections. The website does not change conversion rules, dataset contents or experimental results. The alternative v2 condition remains separate.

## Update the website

1. Revise `docs/source/guidelines.tex`, preserving its citation keys and native XPOS conventions.
2. If a Forest figure changes, run `python3 scripts/render_guideline_trees.py`. This uses `latex` and `dvisvgm`, with koTeX and Forest installed. SVGs contain outlined glyphs and need no web fonts. The original LaTeX template remains unchanged; only the separate rendering wrapper selects the SVG driver and resolves panel letters.
3. Run `python3 scripts/build_guidelines.py` and `python3 scripts/check_guidelines.py`.
4. Commit the source, generated HTML, SVGs and any relevant changes together.

HTML generation and validation use Python's standard library only. TeX is required only when changing diagrams. Every figure is linked to its exact source Forest hash. Web bracket transcriptions follow the displayed diagrams, including their romanisation and omission of inline features. No complete treebank files or trained models are included.

## Preview locally

From the repository root:

```sh
python3 -m http.server 8000 --directory docs
```

Open `http://localhost:8000/`. The site also works by opening `docs/index.html` directly. Search, scrolling, SVG downloads and fit-to-width controls run locally; there are no analytics, external scripts or browser-side API calls. Without JavaScript, the full text, tables, tree figures and navigation remain available.

## Enable GitHub Pages

In the repository's **Settings → Pages**, choose **GitHub Actions** as the build and deployment source. Push the changes to `main`, or run **Publish harmonisation guidelines** from the Actions tab. The workflow validates the committed pages before publishing `docs/` to the project URL. It does not train parsers or access dataset folders.

If the existing Pages setting uses **Deploy from a branch** instead, select `main` and `/docs`; the committed site is also directly usable in that configuration. Use only one deployment method.

## If the homepage shows the repository README

The guidelines are `docs/index.html`. Publishing the repository root through Jekyll without a homepage can display the README and its development or experiment summaries. Those summaries are not part of the supplied guidelines.

Publish `docs/` using the workflow above, or select **Deploy from a branch → main → /docs** in Pages settings. For an existing `main → /(root)` configuration, the root `index.html` opens `docs/` directly and `.nojekyll` keeps the files static. This entry point does not change the repository README, conversion rules, results or history.
