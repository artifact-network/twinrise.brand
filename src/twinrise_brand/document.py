"""Write a short TwinRISE document (policy, charter, note) in Word.

The layout comes from the brand-aligned report template (docx.py):
header and footer on every page, styles, embedded font. The large
cover banner stays for deliverables only. The text comes from a
Markdown file:

    # Title
    Kicker: CONSORTIUM ETHICAL CHARTER
    Version: Version 1.0, 22 December 2026

    ## Section            (numbered Heading 1)
    ### Sub-section       (numbered Heading 2)
    paragraphs, - bullets, 1. numbered items, > boxed quote,
    **bold**, *italic*, <https://url> and [text](https://url).
"""

import html
import re
import zipfile

from lxml import etree

from .docx import half_points

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W, "r": R}
REL_LINK = R + "/hyperlink"
INLINE = re.compile(
    r"\*\*(.+?)\*\*|\*(.+?)\*|<(https?://[^>]+)>"
    r"|\[([^\]]+)\]\((https?://[^)]+)\)"
)


def q(tag):
    """Clark name of a w: tag."""
    return f"{{{W}}}{tag.split(':')[1]}"


def frag(xml):
    """One element parsed from a WordprocessingML fragment."""
    return etree.fromstring(f'<w:x xmlns:w="{W}" xmlns:r="{R}">{xml}</w:x>')[0]


def style_id(styles, name):
    """Style id from its built-in name (ids are localised)."""
    for s in styles.iter(q("w:style")):
        n = s.find(q("w:name"))
        if n is not None and n.get(q("w:val")).lower() == name:
            return s.get(q("w:styleId"))
    raise KeyError(name)


class Doc:
    """Body builder on top of the template parts."""

    def __init__(self, parts, brand):
        """Parse the template parts the builder edits."""
        self.b = brand
        self.parts = parts
        self.doc = etree.fromstring(parts["word/document.xml"])
        self.styles = etree.fromstring(parts["word/styles.xml"])
        self.numbering = etree.fromstring(parts["word/numbering.xml"])
        self.rels = etree.fromstring(parts["word/_rels/document.xml.rels"])
        self.body = self.doc.find(q("w:body"))
        self.sid = {
            k: style_id(self.styles, n)
            for k, n in {
                "h1": "heading 1",
                "h2": "heading 2",
                "title": "title",
                "link": "hyperlink",
                "list": "list paragraph",
            }.items()
        }
        self.bullets = self._bullet_num()
        self.link_ids = 0

    def _bullet_num(self):
        """Return the numId of the template's first bullet list."""
        for p in self.body.iter(q("w:p")):
            n = p.find("w:pPr/w:numPr/w:numId", NS)
            if n is not None and n.get(q("w:val")) != "0":
                return n.get(q("w:val"))
        raise ValueError("no bullet list in the template")

    def ordered_num(self):
        """Add a decimal list, so each numbered list starts at 1."""
        root = self.numbering
        aid = (
            max(
                int(e.get(q("w:abstractNumId")))
                for e in root.findall(q("w:abstractNum"))
            )
            + 1
        )
        nid = (
            max(int(e.get(q("w:numId"))) for e in root.findall(q("w:num"))) + 1
        )
        absn = frag(
            f'<w:abstractNum w:abstractNumId="{aid}"><w:multiLevelType '
            'w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/>'
            '<w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/>'
            '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="567" '
            'w:hanging="397"/></w:pPr><w:rPr><w:b/>'
            f'<w:color w:val="{self.b.colour("list-number")}"/></w:rPr>'
            "</w:lvl></w:abstractNum>"
        )
        root.find(q("w:num")).addprevious(absn)
        root.append(
            frag(
                f'<w:num w:numId="{nid}"><w:abstractNumId '
                f'w:val="{aid}"/></w:num>'
            )
        )
        return str(nid)

    def link(self, url):
        """Relationship id of an external hyperlink."""
        self.link_ids += 1
        rid = f"rIdL{self.link_ids}"
        etree.SubElement(
            self.rels,
            "Relationship",
            Id=rid,
            Type=REL_LINK,
            Target=url,
            TargetMode="External",
        )
        return rid

    def runs(self, text, rpr=""):
        """Return the runs of a line of Markdown inline markup."""
        out, pos = [], 0
        for m in INLINE.finditer(text):
            start = m.start()
            out.append(run(text[pos:start], rpr))
            bold, ital, url, label, href = m.groups()
            if bold:
                out.append(run(bold, rpr + "<w:b/><w:bCs/>"))
            elif ital:
                out.append(run(ital, rpr + "<w:i/><w:iCs/>"))
            else:
                target = url or href
                out.append(
                    f'<w:hyperlink r:id="{self.link(target)}">'
                    + run(
                        label or target,
                        f'<w:rStyle w:val="{self.sid["link"]}"/>',
                        url=True,
                    )
                    + "</w:hyperlink>"
                )
            pos = m.end()
        out.append(run(text[pos:], rpr))
        return "".join(out)

    def para(self, text, ppr="", rpr=""):
        """Append a paragraph before the final section properties."""
        xml = self.runs(text, rpr)
        self.add(f"<w:p><w:pPr>{ppr}</w:pPr>{xml}</w:p>")

    def add(self, xml):
        """Append raw body XML."""
        self.body.find(q("w:sectPr")).addprevious(frag(xml))

    def rpr(self, element, spacing=""):
        """Return run properties of a text element of project.yml.

        Schema order: bold, colour, letter spacing, size.
        """
        t = self.b.text[element]
        size = half_points(t["pt"])
        bold = "<w:b/><w:bCs/>" if t.get("bold") else ""
        spacing = f'<w:spacing w:val="{spacing}"/>' if spacing else ""
        return (
            f'{bold}<w:color w:val="{self.b.hex(t["color"])}"/>'
            f'{spacing}<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        )


def run(text, rpr="", url=False):
    """One run of escaped text."""
    if not text:
        return ""
    t = f'<w:t xml:space="preserve">{html.escape(text, quote=False)}</w:t>'
    if url:
        # A URL must not break at its hyphens.
        t = t.replace(
            "-", '</w:t><w:noBreakHyphen/><w:t xml:space="preserve">'
        )
    props = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
    return f"<w:r>{props}{t}</w:r>"


def blocks(md):
    """Split Markdown into (kind, text) blocks."""
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    out, para = [], []

    def flush():
        if para:
            out.append(("p", " ".join(para)))
            para.clear()

    for line in md.splitlines():
        s = line.strip()
        m = re.match(r"(#{1,3}) (.*)", s)
        if not s:
            flush()
        elif m:
            flush()
            out.append((f"h{len(m.group(1))}", m.group(2)))
        elif s.startswith("> ") and out and out[-1][0] == "quote" and not para:
            out[-1] = ("quote", out[-1][1] + " " + s[2:])
        elif re.match(r"(- |\d+\. |> )", s):
            flush()
            kind = {"-": "li", ">": "quote"}.get(s[0], "ol")
            out.append((kind, re.sub(r"^(- |\d+\. |> )", "", s)))
        elif (
            out
            and out[-1][0] in ("li", "ol", "quote")
            and not para
            and line.startswith(("  ", "   ", "> "))
        ):
            out[-1] = (out[-1][0], out[-1][1] + " " + s.lstrip("> "))
        else:
            para.append(s)
    flush()
    return out


def set_label(parts, xml):
    """Put xml in place of the template's 'D6.X ...' header label."""
    head = parts["word/header1.xml"].decode()
    new, n = re.subn(
        r"(<w:t[^>]*>)[^<]*D6\.X[^<]*(</w:t>)",
        lambda m: m.group(1) + xml + m.group(2),
        head,
    )
    if n != 1:
        raise ValueError("header label 'D6.X' not found in the template")
    parts["word/header1.xml"] = new.encode()


def reference(template, dst, brand):
    """Write the pandoc reference document.

    Short-document layout, empty body, header label from the document
    title (TITLE field, which pandoc fills from the metadata).
    """
    zin = zipfile.ZipFile(template)
    parts = {n: zin.read(n) for n in zin.namelist()}
    d = Doc(parts, brand)
    for el in list(d.body):
        if el.tag != q("w:sectPr"):
            d.body.remove(el)
    for e in d.body.find(q("w:sectPr")).findall(q("w:titlePg")):
        e.getparent().remove(e)
    h1 = d.styles.find(f"w:style[@w:styleId='{d.sid['h1']}']/w:pPr", NS)
    for e in h1.findall(q("w:pageBreakBefore")):
        h1.remove(e)
    # the label run becomes a simple TITLE field
    head = parts["word/header1.xml"].decode()
    new, n = re.subn(
        r"<w:r(?:\s[^>]*)?>((?:(?!</w:r>).)*?)<w:t[^>]*>[^<]*D6\.X"
        r"[^<]*</w:t></w:r>",
        r'<w:fldSimple w:instr=" TITLE "><w:r>\1<w:t>Title</w:t>'
        r"</w:r></w:fldSimple>",
        head,
        flags=re.S,
    )
    if n != 1:
        raise ValueError("header label 'D6.X' not found in the template")
    parts["word/header1.xml"] = new.encode()
    for name, tree in (
        ("word/document.xml", d.doc),
        ("word/styles.xml", d.styles),
    ):
        parts[name] = etree.tostring(
            tree, xml_declaration=True, encoding="UTF-8", standalone=True
        )
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for n, data in parts.items():
            zout.writestr(n, data)


def make(template, md_path, dst, brand):
    """Write dst from the Markdown md_path on the report template."""
    zin = zipfile.ZipFile(template)
    parts = {n: zin.read(n) for n in zin.namelist()}
    d = Doc(parts, brand)
    md = open(md_path, encoding="utf-8").read()
    meta = dict(re.findall(r"^(Kicker|Version): (.*)$", md, flags=re.M))
    md = re.sub(r"^(Kicker|Version): .*\n", "", md, flags=re.M)
    items = blocks(md)
    title = next(t for k, t in items if k == "h1")

    # Drop the deliverable cover and front matter; page 1 takes the
    # running header and footer like the other pages.
    for el in list(d.body):
        if el.tag != q("w:sectPr"):
            d.body.remove(el)
    for e in d.body.find(q("w:sectPr")).findall(q("w:titlePg")):
        e.getparent().remove(e)
    # Short documents: chapters do not start a new page.
    h1 = d.styles.find(f"w:style[@w:styleId='{d.sid['h1']}']/w:pPr", NS)
    for e in h1.findall(q("w:pageBreakBefore")):
        h1.remove(e)

    d.para(
        meta.get("Kicker", "").upper(),
        '<w:spacing w:before="240" w:after="120"/>',
        d.rpr("kicker", spacing=40),
    )
    d.para(
        title,
        f'<w:pStyle w:val="{d.sid["title"]}"/>'
        '<w:spacing w:after="160" w:line="240" w:lineRule="auto"/>',
        '<w:b/><w:bCs/><w:sz w:val="48"/><w:szCs w:val="48"/>',
    )
    if meta.get("Version"):
        d.para(
            meta["Version"], '<w:spacing w:after="360"/>', d.rpr("subtitle")
        )
    ol = None
    cream = brand.hex(brand.text["box"]["ground"])
    bar = brand.hex(brand.graphics["box-bar"]["color"])
    rule = brand.hex(brand.graphics["rule"]["color"])
    # Keep with the next paragraph: a lead-in with its list, the last
    # paragraph with the disclaimer (never alone on a page).
    keeps = {len(items) - 1} | {
        i for i in range(len(items) - 1) if items[i + 1][0] in ("li", "ol")
    }
    for i, (kind, text) in enumerate(items):
        if kind == "h1":
            continue
        keep = "<w:keepNext/>" if i in keeps else ""
        if kind != "ol":
            ol = None
        if kind in ("h2", "h3"):
            # "##" is a numbered chapter, "###" a numbered section.
            text = re.sub(r"^\d+(\.\d+)*\.?\s+", "", text)
            sid = d.sid["h1"] if kind == "h2" else d.sid["h2"]
            d.para(text, f'<w:pStyle w:val="{sid}"/>')
        elif kind == "li":
            d.para(
                text,
                f'<w:pStyle w:val="{d.sid["list"]}"/>{keep}<w:numPr>'
                f'<w:ilvl w:val="0"/><w:numId w:val="{d.bullets}"/>'
                '</w:numPr><w:spacing w:after="80"/>',
            )
        elif kind == "ol":
            ol = ol or d.ordered_num()
            d.para(
                text,
                f'<w:pStyle w:val="{d.sid["list"]}"/>{keep}<w:numPr>'
                f'<w:ilvl w:val="0"/><w:numId w:val="{ol}"/>'
                '</w:numPr><w:spacing w:after="80"/>',
            )
        elif kind == "quote":
            d.para(
                text,
                f'{keep}<w:pBdr><w:left w:val="single" w:sz="24" '
                f'w:space="8" w:color="{bar}"/></w:pBdr>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="{cream}"/>'
                '<w:spacing w:before="120" w:after="240"/>'
                '<w:ind w:left="170" w:right="170"/>',
            )
        else:
            d.para(text, f'{keep}<w:spacing w:after="140"/>')

    # MGA Art. 17.3 disclaimer, once, at the end (the footer carries
    # the emblem and the grant number on every page)
    d.para(
        brand.disclaimer,
        '<w:pBdr><w:top w:val="single" w:sz="4" '
        f'w:space="6" w:color="{rule}"/></w:pBdr>'
        '<w:spacing w:before="240"/><w:jc w:val="both"/>',
        d.rpr("disclaimer"),
    )
    label = f"{title} · {meta.get('Version', '').split(',')[0]}".strip(" ·")
    set_label(parts, html.escape(label))
    for name, tree in (
        ("word/document.xml", d.doc),
        ("word/styles.xml", d.styles),
        ("word/numbering.xml", d.numbering),
        ("word/_rels/document.xml.rels", d.rels),
    ):
        parts[name] = etree.tostring(
            tree, xml_declaration=True, encoding="UTF-8", standalone=True
        )
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for n, data in parts.items():
            zout.writestr(n, data)
