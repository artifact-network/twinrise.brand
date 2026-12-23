"""twinrise-brand: build, check, render the examples, pack the kit.

Commands: build (everything into dist/), check (contrast of
project.yml and dist/), examples (LaTeX and Quarto), archive (dist/ as
twinrise-brand-<version>.zip), document IN.md OUT.docx, slides
CHARTER_SLIDES (rebuild the slides charter in slides/build/).
"""

import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from . import ROOT, __version__, contrast, document, fonts, load, logos, tokens
from .docx import brand_report

DIST = ROOT / "dist"
SLIDES = ROOT / "slides"
REPORT = "TwinRISE - Report template.docx"
SHORT = "TwinRISE - Document template.docx"
REFERENCE = "twinrise-reference.docx"
LATEX_FILES = (
    "twinrise_logo-light.pdf",
    "twinrise_logo-dark.pdf",
    "twinrise_symbol-light.pdf",
)


def build(dist=DIST):
    """Build the kit into dist."""
    brand = load()
    if dist.exists():
        shutil.rmtree(dist)
    font_files = fonts.build(ROOT / "fonts", dist / "fonts")
    shutil.copy2(ROOT / "fonts" / "OFL.txt", dist / "fonts")
    logos.build(ROOT / "logos", dist / "logos")

    word = dist / "word"
    word.mkdir()
    brand_report(
        ROOT / "word" / "designer_report_template.docx",
        word / REPORT,
        brand,
        dist / "fonts",
    )
    document.make(
        word / REPORT,
        ROOT / "word" / "document_template.md",
        word / SHORT,
        brand,
    )
    with zipfile.ZipFile(word / REPORT) as z:
        theme = z.read("word/theme/theme1.xml")
    sty = tokens.write(brand, dist, theme) / "twinrise-brand.sty"
    web = dist / "web"
    web.mkdir()
    (web / "indico.css").write_text(
        tokens.indico(brand, (ROOT / "web" / "indico.css").read_text())
    )

    latex = dist / "latex"
    latex.mkdir()
    resources = [
        ROOT / "latex" / "twinrise.cls",
        sty,
        *font_files,
        *(dist / "logos" / "pdf" / f for f in LATEX_FILES),
        dist / "logos" / "eu" / "eu_funded-pos.pdf",
    ]
    for f in resources:
        shutil.copy2(f, latex)
    shutil.copytree(ROOT / "latex" / "examples", latex / "examples")

    ext = dist / "quarto" / "_extensions" / "twinrise"
    shutil.copytree(ROOT / "quarto" / "_extensions" / "twinrise", ext)
    for f in resources:
        shutil.copy2(f, ext)
    document.reference(word / REPORT, ext / REFERENCE, brand)
    shutil.copytree(ROOT / "quarto" / "examples", dist / "quarto" / "examples")
    shutil.copytree(SLIDES, dist / "slides")
    for f in ("brand.yml", "project.yml"):
        shutil.copy2(ROOT / f, dist)
    return dist


def slides(charter_slides):
    """Rebuild the slides charter with charter-slides' charter.py.

    Needs Microsoft PowerPoint (macOS) and poppler: PowerPoint draws
    the backgrounds, so the build output is committed in slides/build/.
    """
    charter_slides = charter_slides.resolve()
    shutil.copy2(ROOT / "brand.yml", SLIDES / "_brand.yml")
    tool = charter_slides / "tools" / "charter.py"
    subprocess.run(["uv", "run", tool, "build", SLIDES], check=True)
    commit = subprocess.run(
        ["git", "-C", charter_slides, "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    (SLIDES / "build" / "charter-slides.txt").write_text(
        f"Built with https://github.com/aghribi/charter-slides {commit}\n"
    )
    return SLIDES / "build"


def check(dist=DIST):
    """Contrast failures of project.yml and of the built .docx files."""
    fails = [
        f"project.yml {name}: {r:.2f}:1 < {n}:1"
        for name, r, n in contrast.check_usage(load())
    ]
    for docx in sorted(dist.rglob("*.docx")):
        for part, colour, pt, r, n in contrast.check_docx(docx):
            fails.append(
                f"{docx.relative_to(dist)} {part}: #{colour} "
                f"at {pt} pt, {r}:1 < {n}:1"
            )
    return fails


def examples(dist=DIST):
    """Compile the LaTeX examples and render the Quarto examples."""
    latex = dist / "latex"
    env_dir = str(latex) + "//:"
    for tex in sorted((latex / "examples").glob("*.tex")):
        subprocess.run(
            [
                "latexmk",
                "-lualatex",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-outdir=out",
                tex.name,
            ],
            cwd=tex.parent,
            check=True,
            env={**os.environ, "TEXINPUTS": env_dir, "OSFONTDIR": str(latex)},
        )
    q = dist / "quarto" / "examples"
    shutil.copytree(dist / "quarto" / "_extensions", q / "_extensions")
    for qmd in sorted(q.glob("*.qmd")):
        subprocess.run(["quarto", "render", qmd.name], cwd=q, check=True)


def archive(dist=DIST):
    """Zip dist, README and LICENSE into twinrise-brand-<version>.zip."""
    name = f"twinrise-brand-{__version__}"
    out = dist.parent / f"{name}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ("README.md", "LICENSE"):
            z.write(ROOT / f, f"{name}/{f}")
        for f in sorted(dist.rglob("*")):
            if f.is_file() and "out" not in f.relative_to(dist).parts:
                z.write(f, f"{name}/{f.relative_to(dist)}")
    return out


def main(argv=None):
    """Command line entry point."""
    p = argparse.ArgumentParser(
        prog="twinrise-brand", description=__doc__.split("\n")[0]
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("build", "check", "examples", "archive"):
        sub.add_parser(name)
    d = sub.add_parser("document", help="short document from Markdown")
    d.add_argument("markdown")
    d.add_argument("docx")
    s = sub.add_parser("slides", help="rebuild the slides charter")
    s.add_argument("charter_slides", type=Path, help="charter-slides clone")
    a = p.parse_args(argv)
    if a.cmd == "build":
        print(build())
    elif a.cmd == "check":
        fails = check()
        print("\n".join(fails) or "contrast: all pass")
        return 1 if fails else 0
    elif a.cmd == "examples":
        examples()
    elif a.cmd == "archive":
        print(archive())
    elif a.cmd == "document":
        document.make(DIST / "word" / REPORT, a.markdown, a.docx, load())
        print(a.docx)
    elif a.cmd == "slides":
        print(slides(a.charter_slides))
    return 0


if __name__ == "__main__":
    sys.exit(main())
