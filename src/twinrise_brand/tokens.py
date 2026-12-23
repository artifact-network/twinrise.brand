"""Colour tokens for the web (CSS, JSON), LaTeX and Office."""

import json
import zipfile
from urllib.parse import quote_plus

from .contrast import ratio
from .docx import FAMILY

OFFICE_DOC = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
)
THMX = {
    "[Content_Types].xml": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types"><Default Extension="rels" ContentType='
        '"application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/theme/theme/themeManager.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.themeManager+xml"'
        '/><Override PartName="/theme/theme/theme1.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.theme+xml"/>'
        "</Types>"
    ),
    "_rels/.rels": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/'
        '2006/relationships"><Relationship Id="rId1" Type='
        f'"{OFFICE_DOC}/officeDocument" '
        'Target="theme/theme/themeManager.xml"/></Relationships>'
    ),
    "theme/theme/themeManager.xml": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<a:themeManager xmlns:a="http://schemas.openxmlformats.org/'
        'drawingml/2006/main"/>'
    ),
    "theme/theme/_rels/themeManager.xml.rels": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/'
        '2006/relationships"><Relationship Id="rId1" Type='
        f'"{OFFICE_DOC}/theme" Target="theme1.xml"/></Relationships>'
    ),
}


def tokens(brand):
    """Palette and text elements, with their measured contrast."""
    return {
        "font": FAMILY,
        "palette": {k: f"#{v}" for k, v in brand.palette.items()},
        "text": {
            k: {
                **e,
                "hex": f"#{brand.hex(e['color'])}",
                "contrast": round(
                    ratio(brand.hex(e["color"]), brand.hex(e["ground"])), 2
                ),
            }
            for k, e in brand.text.items()
        },
        "grant": brand.grant,
        "disclaimer": brand.disclaimer,
    }


def css(brand):
    """Return the CSS custom properties on :root."""
    lines = [f"  --twinrise-{k}: #{v};" for k, v in brand.palette.items()]
    lines += [
        f"  --twinrise-text-{k}: var(--twinrise-{e['color']});"
        for k, e in brand.text.items()
    ]
    lines.append(f'  --twinrise-font: "{FAMILY}", Arial, sans-serif;')
    return (
        "/* TwinRISE colours, generated from brand.yml and "
        "project.yml. */\n:root {\n" + "\n".join(lines) + "\n}\n"
    )


def indico(brand, rules):
    """Indico event CSS: font import, colour tokens, then rules."""
    weights = ";".join(str(w) for w in brand.weights)
    url = (
        "https://fonts.googleapis.com/css2?family="
        f"{quote_plus(FAMILY)}:wght@{weights}&display=swap"
    )
    return f"@import url('{url}');\n\n{css(brand)}\n{rules}"


def latex_escape(s):
    """Escape the LaTeX special characters of plain text."""
    for a, b in (
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ):
        s = s.replace(a, b)
    return s


def sty(brand):
    """twinrise-brand.sty: colours, text sizes and project facts."""
    out = [
        r"\NeedsTeXFormat{LaTeX2e}",
        r"\ProvidesPackage{twinrise-brand}"
        "[generated from brand.yml and project.yml]",
        r"\RequirePackage{xcolor}",
    ]
    out += [
        rf"\definecolor{{tr-{k}}}{{HTML}}{{{v}}}"
        for k, v in brand.palette.items()
    ]
    for k, e in brand.text.items():
        out.append(rf"\colorlet{{tr-text-{k}}}{{tr-{e['color']}}}")
        out.append(rf"\@namedef{{tr@pt@{k}}}{{{e['pt']}}}")
    for k, e in brand.graphics.items():
        out.append(rf"\colorlet{{tr-graphics-{k}}}{{tr-{e['color']}}}")
    out.append(rf"\newcommand\TRgrant{{{latex_escape(brand.grant)}}}")
    out.append(
        rf"\newcommand\TRdisclaimer{{"
        rf"{latex_escape(brand.disclaimer)}}}"
    )
    out.append(r"\endinput")
    return "\n".join(out) + "\n"


def thmx(theme_xml, path):
    """Office theme file (.thmx) around a theme1.xml."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in THMX.items():
            z.writestr(name, data)
        z.writestr("theme/theme/theme1.xml", theme_xml)


def write(brand, out, theme_xml):
    """Write every token file into out/tokens."""
    d = out / "tokens"
    d.mkdir(parents=True, exist_ok=True)
    (d / "twinrise.css").write_text(css(brand))
    (d / "twinrise.json").write_text(
        json.dumps(tokens(brand), indent=2, ensure_ascii=False) + "\n"
    )
    (d / "twinrise-brand.sty").write_text(sty(brand))
    thmx(theme_xml, d / "TwinRISE.thmx")
    return d
