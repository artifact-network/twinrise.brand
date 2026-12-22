"""Logo exports: PNG and PDF from the master SVG, EU emblem in PDF."""

import shutil
import subprocess

PNG_HEIGHT = 1024


def run(*cmd):
    """Run an external tool, fail loudly."""
    subprocess.run(cmd, check=True)


def build(src, out):
    """Write out/png, out/pdf, out/svg and out/eu."""
    for kind in ("png", "pdf", "svg", "eu"):
        (out / kind).mkdir(parents=True, exist_ok=True)
    for svg in sorted(src.glob("*.svg")):
        shutil.copy2(svg, out / "svg" / svg.name)
        run(
            "rsvg-convert",
            "-h",
            str(PNG_HEIGHT),
            "-o",
            str(out / "png" / f"{svg.stem}.png"),
            str(svg),
        )
        run(
            "rsvg-convert",
            "-f",
            "pdf",
            "-o",
            str(out / "pdf" / f"{svg.stem}.pdf"),
            str(svg),
        )
    for f in sorted((src / "eu").iterdir()):
        if f.suffix == ".eps":
            run("epstopdf", f"--outfile={out / 'eu' / f.stem}.pdf", str(f))
        shutil.copy2(f, out / "eu" / f.name)
    return out
