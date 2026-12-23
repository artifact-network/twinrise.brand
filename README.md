# TwinRISE brand kit

Logos, fonts, colours, document templates (Word, LaTeX, Quarto) and
the slides charter (PowerPoint, Beamer, revealjs) of TwinRISE, Horizon
Europe grant 101287548.

- Reference repository: `https://gitlab.in2p3.fr/artifact-network/twinrise/brand`
- Read-only mirrors: `https://gitlab.cern.ch/artifact-network/twinrise/brand`, `https://github.com/artifact-network/twinrise.brand`
- Brand reference: TwinRISE Brand System, https://brands.benjung.com/twinrise (communication team)

## Contents

| Source | Built into `dist/` |
|---|---|
| `brand.yml` (Quarto brand format) | palette, fonts, logos |
| `project.yml` | grant number, disclaimer, text colour per element (contrast-checked) |
| `logos/*.svg` (14 masters), `logos/eu/` (EU emblem, official EPS and PNG) | `logos/svg`, `logos/png` (1024 px high), `logos/pdf`, `logos/eu` |
| `fonts/` (Schibsted Grotesk variable, OFL) | `fonts/` Regular, Bold, Italic, Bold Italic |
| `word/designer_report_template.docx` | `word/TwinRISE - Report template.docx` (deliverables) |
| `word/document_template.md` | `word/TwinRISE - Document template.docx` (policies, charters, notes) |
| | `tokens/twinrise.css`, `twinrise.json`, `twinrise-brand.sty`, `TwinRISE.thmx` (Office theme) |
| `latex/twinrise.cls` | `latex/` class, style, fonts, logos, examples |
| `quarto/_extensions/twinrise` | `quarto/_extensions/twinrise` (formats `twinrise-pdf`, `twinrise-docx`) |
| `slides/` (designer's `TwinRISE-template.pptx`, `charter.yml`) | `slides/` charter, built extension in `slides/build/_extensions/TwinRISE` (formats `TwinRISE-pptx`, `TwinRISE-beamer`, `TwinRISE-revealjs`) |

Layout rules in every template: one footer line on every page (EU
emblem, grant number, page number); the MGA Art. 17.3 disclaimer once
(deliverables: Disclaimer page; short documents: at the end).

Colour use (`project.yml`, checked against WCAG 2.1 AA): text in
indigo; sunrise only for large text (14 pt bold and above: level-2
headings, kicker) and graphics; light orange only on indigo.

## Build

Needs uv, `rsvg-convert` (librsvg), TeX Live with LuaLaTeX and
`epstopdf`, and Quarto for the examples.

```sh
uv run twinrise-brand build      # dist/
uv run twinrise-brand check      # contrast of project.yml and dist/*.docx
uv run twinrise-brand examples   # LaTeX and Quarto examples
uv run twinrise-brand archive    # twinrise-brand-<version>.zip
```

Slides charter, after a change to `slides/` or `brand.yml` (needs
Microsoft PowerPoint on macOS and poppler; PowerPoint draws the
backgrounds, so `slides/build/` is committed):

```sh
uv run twinrise-brand slides <path to a charter-slides clone>
```

PDF of a Word file (updates fields and the table of contents; needs
Microsoft Word on macOS, screen unlocked):

```sh
scripts/word_export.sh "/abs/path/file.docx"
```

## Use

Short document from Markdown, after `build` (`# Title`, `Kicker:` and `Version:`
lines, `##` chapter, `###` section, `-` bullets, `1.` items, `>` box,
`**bold**`, `*italic*`, `<https://...>`):

```sh
uv run twinrise-brand document note.md note.docx
```

LaTeX (LuaLaTeX or XeLaTeX): copy the files of `latex/` (`dist/latex/` in a build) next to
the document.

```latex
\documentclass[note]{twinrise}   % or [deliverable]
\kicker{Policy}
\title{Travel policy}
\version{Version 1.0, 22 December 2026}
\begin{document}
\maketitle
...
\begin{trbox} Boxed statement. \end{trbox}
\end{document}
```

Quarto: copy `quarto/_extensions/` (`dist/quarto/_extensions/` in a build) into the project.

```yaml
title: Deliverable title
deliverable: D6.X
version: Version 1.0
format:
  twinrise-pdf:
    classoption: [deliverable]
  twinrise-docx: default
```

Slides: install the fonts of `fonts/` (`dist/fonts/` in a build), then
make a deck with [charter-slides](https://github.com/aghribi/charter-slides)
(Quarto and uv):

```sh
uv run <charter-slides>/tools/charter.py deck slides my-talk
cd my-talk && quarto render slides.qmd
```

Web: `tokens/twinrise.css` defines `--twinrise-<colour>` and
`--twinrise-text-<element>`.

## Develop

```sh
uv run pytest
uvx ruff check . && uvx ruff format --check . && uvx pycodestyle --max-doc-length=72 --exclude=.venv,.git,__pycache__,build,dist .
```

Work on a branch, open a merge request on the reference repository.
Release tags `vMAJOR.MINOR[.PATCH]` go on `main` only and match the
version in `pyproject.toml`; the CI then builds the archive.

## Licences

- Code (`src/`, `tests/`, `scripts/`, `latex/*.cls`, `quarto/`, `slides/charter.yml`, the generated files of `slides/build/`): MIT, see `LICENSE`.
- Fonts: Schibsted Grotesk, SIL Open Font License 1.1, see `fonts/OFL.txt`.
- TwinRISE logos, the Word templates and the PowerPoint template (`slides/TwinRISE-template.pptx`, its renderings in `slides/build/`): all rights reserved, TwinRISE consortium. Use them for TwinRISE work only.
- EU emblem: European Commission, under the EU emblem rules (https://commission.europa.eu/resources-partners/european-commission-visual-identity_en).

## Cite

See `CITATION.cff`.
