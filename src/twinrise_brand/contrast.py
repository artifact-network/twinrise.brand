"""WCAG 2.1 contrast of the colour use in project.yml and in .docx files.

Text needs 4.5:1, large text (18 pt, or 14 pt bold) 3:1 (SC 1.4.3);
lines and fills 3:1 (SC 1.4.11).
"""

import zipfile

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def luminance(hexv):
    """Relative luminance of an sRGB colour (WCAG 2.1 definition)."""
    out = []
    for byte in bytes.fromhex(hexv):
        c = byte / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def ratio(fg, bg):
    """Contrast ratio of two hex colours."""
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def needed(pt, bold):
    """Minimum ratio for text of this size and weight."""
    return 3.0 if pt >= 18 or (bold and pt >= 14) else 4.5


def check_usage(brand):
    """(element, ratio, needed) for every failing entry of project.yml."""
    fails = []
    for name, e in brand.text.items():
        r = ratio(brand.hex(e["color"]), brand.hex(e["ground"]))
        n = needed(e["pt"], e.get("bold", False))
        if r < n:
            fails.append((name, r, n))
    for name, e in brand.graphics.items():
        r = ratio(brand.hex(e["color"]), brand.hex(e["ground"]))
        if r < 3.0:
            fails.append((name, r, 3.0))
    return fails


def _val(rpr, tag):
    e = rpr.find(f"{{{W}}}{tag}")
    return None if e is None else e.get(f"{{{W}}}val", "true")


def _ground(el, page):
    """Fill behind el: paragraph shading, else table cell, else page."""
    for a in el.iterancestors(f"{{{W}}}p", f"{{{W}}}tc"):
        tag = "pPr" if a.tag.endswith("}p") else "tcPr"
        shd = a.find(f"{{{W}}}{tag}/{{{W}}}shd")
        fill = None if shd is None else shd.get(f"{{{W}}}fill")
        if fill and fill != "auto":
            return fill
    return page


def check_docx(path, page="FFFFFF", body_pt=11):
    """(part, colour, pt, ratio, needed) for each failing text colour.

    Every run, style or list-level property with a colour is checked
    against its paragraph or cell shading, else the white page. A size
    or weight not set on the same element is taken as body text, the
    strict case. Bullet glyphs are graphics (3:1).
    """
    fails = []
    with zipfile.ZipFile(path) as z:
        for part in z.namelist():
            if not (part.startswith("word/") and part.endswith(".xml")):
                continue
            root = etree.fromstring(z.read(part))
            for rpr in root.iter(f"{{{W}}}rPr"):
                colour = _val(rpr, "color")
                if colour in (None, "auto"):
                    continue
                sz = _val(rpr, "sz")
                pt = int(sz) / 2 if sz else body_pt
                bold = _val(rpr, "b") not in (None, "0", "false")
                owner = rpr.getparent()
                bullet = (
                    owner.tag == f"{{{W}}}lvl"
                    and _val(owner, "numFmt") == "bullet"
                )
                r = ratio(colour, _ground(rpr, page))
                n = 3.0 if bullet else needed(pt, bold)
                if r < n:
                    fails.append((part, colour, pt, round(r, 2), n))
    return fails
