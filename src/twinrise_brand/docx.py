"""Bring the designer's Word report template in line with the brand.

Body text indigo, headings numbered, brand theme, Schibsted Grotesk
(Arial when not installed) embedded in the file, one-line footer.
Colours and sizes come from brand.yml and project.yml.
"""

import re
import uuid
import zipfile

from fontTools.ttLib import TTFont
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W, "r": R}
REL_FONT = R + "/font"
ODTTF = "application/vnd.openxmlformats-officedocument.obfuscatedFont"
FAMILY = "Schibsted Grotesk"
# right edge of the text block on A4 with 22 mm margins, in twips
TEXT_RIGHT = 9412
EMBED = {
    "embedRegular": "Regular",
    "embedBold": "Bold",
    "embedItalic": "Italic",
    "embedBoldItalic": "BoldItalic",
}
# Word default text colours of the designer's file (blues, greys,
# accent blue) become indigo.
WORD_TEXT = (
    "2B2B2B",
    "1F4D78",
    "2E74B5",
    "4472C4",
    "5A5A5A",
    "404040",
    "0563C1",
    "954F72",
)


def q(tag):
    """Clark name of a w: tag."""
    return f"{{{W}}}{tag.split(':')[1]}"


def frag(xml):
    """One element parsed from a WordprocessingML fragment."""
    return etree.fromstring(f'<w:x xmlns:w="{W}">{xml}</w:x>')[0]


def half_points(pt):
    """Word size unit."""
    return round(pt * 2)


def style_id(styles, name):
    """Style id from its built-in name (ids are localised)."""
    for s in styles.getroot().iter(q("w:style")):
        n = s.find(q("w:name"))
        if n is not None and n.get(q("w:val")).lower() == name:
            return s.get(q("w:styleId"))
    return None


class Brander:
    """Apply one Brand to a Word package."""

    def __init__(self, brand, fonts):
        """Brand values and the folder of the static fonts."""
        self.b = brand
        self.fonts = fonts
        ind = brand.hex("indigo")
        self.recolour_map = {
            c: ind for c in WORD_TEXT + (brand.hex("indigo-60"),)
        }

    def heading(self, lvl):
        """Paragraph properties, colour and size of heading lvl."""
        t = self.b.text[f"heading-{lvl}"]
        ppr = {
            1: (
                "<w:keepNext/><w:pageBreakBefore/><w:pBdr><w:bottom "
                'w:val="single" w:sz="6" w:space="4" w:color='
                f'"{self.b.hex(self.b.graphics["rule"]["color"])}"/>'
                '</w:pBdr><w:spacing w:before="240" w:after="200"/>'
            ),
            2: '<w:keepNext/><w:spacing w:before="280" w:after="120"/>',
            3: '<w:keepNext/><w:spacing w:before="200" w:after="80"/>',
        }[lvl]
        return ppr, self.b.hex(t["color"]), half_points(t["pt"])

    def recolour(self, root):
        """Brand colours on every text colour; theme tints dropped."""
        for e in root.iter(q("w:color")):
            v = (e.get(q("w:val")) or "").upper()
            tinted = any(e.get(q(a)) for a in ("w:themeTint", "w:themeShade"))
            if v in self.recolour_map or tinted:
                e.set(
                    q("w:val"), self.recolour_map.get(v, self.b.hex("indigo"))
                )
                for a in ("w:themeColor", "w:themeTint", "w:themeShade"):
                    e.attrib.pop(q(a), None)

    def fix_styles(self, styles, num_id):
        """Headings, caption and colours of the style sheet."""
        root = styles.getroot()
        rpr = root.find("w:docDefaults/w:rPrDefault/w:rPr", NS)
        rpr.find(q("w:lang")).set(q("w:val"), "en-GB")
        for lvl in (1, 2, 3):
            ppr, colour, size = self.heading(lvl)
            sid = style_id(styles, f"heading {lvl}")
            s = root.find(f"w:style[@w:styleId='{sid}']", NS)
            for tag in ("w:semiHidden", "w:pPr", "w:rPr"):
                for e in s.findall(q(tag)):
                    s.remove(e)
            num = (
                f'<w:numPr><w:ilvl w:val="{lvl - 1}"/>'
                f'<w:numId w:val="{num_id}"/></w:numPr>'
            )
            s.append(
                frag(
                    f"<w:pPr>{ppr}{num}"
                    f'<w:outlineLvl w:val="{lvl - 1}"/></w:pPr>'
                )
            )
            s.append(
                frag(
                    f'<w:rPr><w:b/><w:bCs/><w:color w:val="{colour}"/>'
                    f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
                    "</w:rPr>"
                )
            )
        web = root.find(
            f"w:style[@w:styleId='{style_id(styles, 'normal (web)')}']/w:rPr",
            NS,
        )
        for tag in ("w:rFonts", "w:color", "w:sz", "w:szCs"):
            for e in web.findall(q(tag)):
                web.remove(e)
        cap = self.b.text["caption"]
        cap_rpr = (
            f'<w:rPr><w:color w:val="{self.b.hex(cap["color"])}"/>'
            f'<w:sz w:val="{half_points(cap["pt"])}"/>'
            f'<w:szCs w:val="{half_points(cap["pt"])}"/></w:rPr>'
        )
        sid = style_id(styles, "caption")
        if sid is None:
            root.append(
                frag(
                    '<w:style w:type="paragraph" w:styleId="Caption">'
                    '<w:name w:val="caption"/><w:basedOn w:val="Normal"/>'
                    '<w:next w:val="Normal"/><w:qFormat/>'
                    '<w:pPr><w:spacing w:before="80" w:after="120"/></w:pPr>'
                    f"{cap_rpr}</w:style>"
                )
            )
        else:
            s = root.find(f"w:style[@w:styleId='{sid}']", NS)
            for e in s.findall(q("w:rPr")):
                s.remove(e)
            s.append(frag(cap_rpr))
        self.recolour(root)

    def fix_document(self, doc, styles):
        """Restyle headings, captions and the cover kicker."""
        h = {lvl: style_id(styles, f"heading {lvl}") for lvl in (1, 2, 3)}
        cap = style_id(styles, "caption")
        front = style_id(styles, "front heading")
        in_front = True
        for p in doc.getroot().iter(q("w:p")):
            ps = p.find("w:pPr/w:pStyle", NS)
            if (
                in_front
                and ps is not None
                and front
                and ps.get(q("w:val")) in h.values()
            ):
                # Headings of the front matter stay unnumbered.
                set_style(p, front)
                continue
            lvl = p.find("w:pPr/w:outlineLvl", NS)
            instr = " ".join(i.text or "" for i in p.iter(q("w:instrText")))
            if lvl is not None and p.find("w:pPr/w:pStyle", NS) is None:
                level = int(lvl.get(q("w:val"))) + 1
                in_front = False
                appendix = text(p).startswith("Appendix")
                if not appendix:
                    strip_number(p)
                set_style(p, h[level], keep_numbering=not appendix)
            elif instr.strip().startswith("SEQ"):
                set_style(p, cap)
            elif text(p).startswith("DELIVERABLE"):
                # cover kicker: sunrise is large text only (14 pt bold)
                size = half_points(self.b.text["kicker"]["pt"])
                for rpr in p.iter(q("w:rPr")):
                    if rpr.getparent().tag == q("w:r"):
                        set_size(rpr, size)
        self.recolour(doc.getroot())

    def light_footer(self, root):
        """Footer of one line: EU emblem, grant number, page number.

        MGA Art. 17.2 asks for the emblem and funding statement, 17.3
        for the disclaimer, with no rule per page: the disclaimer is
        written once in the document (deliverables: Disclaimer page;
        short documents: end box, document.py).
        """
        paras = list(root.iter(q("w:p")))
        emblem = next(
            (p for p in paras if p.find(".//w:drawing", NS) is not None), None
        )
        if emblem is None:
            return
        page = next(
            (
                p
                for p in paras
                if "PAGE"
                in " ".join(i.text or "" for i in p.iter(q("w:instrText")))
            ),
            None,
        )
        for p in paras:
            if p is not emblem and (
                p is page or "Views and opinions" in text(p)
            ):
                p.getparent().remove(p)
        ppr = emblem.find(q("w:pPr"))
        for e in ppr.findall(q("w:jc")) + ppr.findall(q("w:tabs")):
            ppr.remove(e)
        ppr.insert(
            1,
            frag(
                f'<w:tabs><w:tab w:val="center" w:pos="{TEXT_RIGHT // 2}"/>'
                f'<w:tab w:val="right" w:pos="{TEXT_RIGHT}"/></w:tabs>'
            ),
        )
        f = self.b.text["footer"]
        size = half_points(f["pt"])
        rpr = (
            f'<w:rPr><w:color w:val="{self.b.hex(f["color"])}"/>'
            f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>'
        )
        emblem.append(
            frag(f"<w:r>{rpr}<w:tab/><w:t>{self.b.grant}</w:t></w:r>")
        )
        if page is not None:
            emblem.append(frag(f"<w:r>{rpr}<w:tab/></w:r>"))
            for xml in (
                '<w:fldChar w:fldCharType="begin"/>',
                '<w:instrText xml:space="preserve"> PAGE </w:instrText>',
                '<w:fldChar w:fldCharType="separate"/>',
                "<w:t>1</w:t>",
                '<w:fldChar w:fldCharType="end"/>',
            ):
                emblem.append(frag(f"<w:r>{rpr}{xml}</w:r>"))

    def fix_fonts(self, font_table, parts, rels):
        """Arial fallback for Schibsted Grotesk, and the font embedded."""
        root = font_table.getroot()
        f = root.find(f"w:font[@w:name='{FAMILY}']", NS)
        if f is None:
            f = frag(f'<w:font w:name="{FAMILY}"/>')
            root.append(f)
        for e in list(f):
            f.remove(e)
        regular = TTFont(self.fonts / "SchibstedGrotesk-Regular.ttf")
        panose = regular["OS/2"].panose
        hexp = "".join(
            f"{getattr(panose, a):02X}"
            for a in (
                "bFamilyType",
                "bSerifStyle",
                "bWeight",
                "bProportion",
                "bContrast",
                "bStrokeVariation",
                "bArmStyle",
                "bLetterForm",
                "bMidline",
                "bXHeight",
            )
        )
        for xml in (
            '<w:altName w:val="Arial"/>',
            f'<w:panose1 w:val="{hexp}"/>',
            '<w:charset w:val="00"/>',
            '<w:family w:val="swiss"/>',
            '<w:pitch w:val="variable"/>',
        ):
            f.append(frag(xml))
        rel_root = etree.fromstring(
            '<Relationships xmlns="http://schemas.openxmlformats.org/'
            'package/2006/relationships"/>'
        )
        for i, (tag, cut) in enumerate(EMBED.items(), 1):
            key = f"{{{str(uuid.uuid4()).upper()}}}"
            name = f"fonts/font{i}.odttf"
            data = (self.fonts / f"SchibstedGrotesk-{cut}.ttf").read_bytes()
            parts["word/" + name] = obfuscate(data, key)
            etree.SubElement(
                rel_root,
                "Relationship",
                Id=f"rIdF{i}",
                Type=REL_FONT,
                Target=name,
            )
            f.append(
                frag(
                    f'<w:{tag} xmlns:r="{R}" r:id="rIdF{i}" '
                    f'w:fontKey="{key}"/>'
                )
            )
        rels["word/_rels/fontTable.xml.rels"] = etree.tostring(
            rel_root, xml_declaration=True, encoding="UTF-8", standalone=True
        )


def theme_colours(brand):
    """Office theme slots filled from the palette."""
    h = brand.hex
    return {
        "dk1": h("indigo"),
        "lt1": h("white"),
        "dk2": h("indigo"),
        "lt2": h("cream"),
        "accent1": h("indigo"),
        "accent2": h("sunrise"),
        "accent3": h("light-orange"),
        "accent4": h("indigo-60"),
        "accent5": h("indigo-15"),
        "accent6": h("orange-20"),
        "hlink": h("indigo"),
        "folHlink": h("indigo"),
    }


def fix_theme(theme, brand):
    """Theme XML with the brand colours and font."""
    data = theme.decode()
    for slot, hexv in theme_colours(brand).items():
        data = re.sub(
            rf"<a:{slot}>.*?</a:{slot}>",
            f'<a:{slot}><a:srgbClr val="{hexv}"/></a:{slot}>',
            data,
            flags=re.S,
        )
    data = re.sub(
        r'(<a:(major|minor)Font><a:latin typeface=")[^"]*"',
        rf'\1{FAMILY}"',
        data,
    )
    data = re.sub(r'(<a:theme [^>]*name=")[^"]*"', r'\1TwinRISE"', data)
    return data.encode()


# CT_RPr children that come after w:sz and w:szCs (ECMA-376 17.3.2)
AFTER_SZ = (
    "highlight",
    "u",
    "effect",
    "bdr",
    "shd",
    "fitText",
    "vertAlign",
    "rtl",
    "cs",
    "em",
    "lang",
    "eastAsianLayout",
    "specVanish",
    "oMath",
)


def set_size(rpr, size):
    """Set w:sz and w:szCs of rpr, in schema order."""
    for tag in ("w:sz", "w:szCs"):
        for e in rpr.findall(q(tag)):
            rpr.remove(e)
    after = next(
        (e for e in rpr if etree.QName(e).localname in AFTER_SZ), None
    )
    for xml in (f'<w:sz w:val="{size}"/>', f'<w:szCs w:val="{size}"/>'):
        if after is None:
            rpr.append(frag(xml))
        else:
            after.addprevious(frag(xml))


def text(p):
    """Plain text of a paragraph."""
    return "".join(t.text or "" for t in p.iter(q("w:t")))


def strip_number(p):
    """Drop a typed '1.' or '1.1' prefix: the style numbers it now."""
    for t in p.iter(q("w:t")):
        if t.text and t.text.strip():
            t.text = re.sub(r"^\s*\d+(\.\d+)*\.?\s+", "", t.text)
            return


def set_style(p, sid, keep_numbering=True):
    """Give p the style sid and drop its direct run formatting."""
    ppr = p.find(q("w:pPr"))
    sect = ppr.find(q("w:sectPr")) if ppr is not None else None
    if ppr is not None:
        p.remove(ppr)
    ppr = frag(f'<w:pPr><w:pStyle w:val="{sid}"/></w:pPr>')
    if not keep_numbering:
        ppr.append(
            frag('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>')
        )
    if sect is not None:
        ppr.append(sect)
    p.insert(0, ppr)
    for r in p.iter(q("w:r")):
        rpr = r.find(q("w:rPr"))
        if rpr is None:
            continue
        for tag in ("w:b", "w:bCs", "w:color", "w:sz", "w:szCs"):
            for e in rpr.findall(q(tag)):
                rpr.remove(e)


def add_heading_numbering(numbering):
    """Multilevel list 1. / 1.1 / 1.1.1 tied to the heading styles."""
    root = numbering.getroot()
    ids = [
        int(e.get(q("w:abstractNumId")))
        for e in root.findall(q("w:abstractNum"))
    ]
    nums = [int(e.get(q("w:numId"))) for e in root.findall(q("w:num"))]
    aid, nid = max(ids + [0]) + 1, max(nums + [0]) + 1
    lvls = "".join(
        f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/>'
        '<w:numFmt w:val="decimal"/>'
        f'<w:lvlText w:val="{".".join(f"%{k + 1}" for k in range(i + 1))}'
        f'{"." if i == 0 else ""}"/><w:lvlJc w:val="left"/>'
        f'<w:pPr><w:ind w:left="{567 + 142 * i}" w:hanging='
        f'"{567 + 142 * i}"/></w:pPr></w:lvl>'
        for i in range(3)
    )
    absn = frag(
        f'<w:abstractNum w:abstractNumId="{aid}">'
        f'<w:multiLevelType w:val="multilevel"/>{lvls}'
        "</w:abstractNum>"
    )
    first_num = root.find(q("w:num"))
    if first_num is not None:
        first_num.addprevious(absn)
    else:
        root.append(absn)
    root.append(
        frag(
            f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{aid}"/></w:num>'
        )
    )
    return nid


def obfuscate(data, key):
    """ECMA-376 font obfuscation: XOR the first 32 bytes with the key."""
    k = bytes.fromhex(key.strip("{}").replace("-", ""))[::-1]
    head = bytes(b ^ k[i % 16] for i, b in enumerate(data[:32]))
    return head + data[32:]


def fix_settings(settings):
    """Ask Word to keep the embedded fonts."""
    root = settings.getroot()
    if root.find(q("w:embedTrueTypeFonts")) is None:
        root.insert(1, frag("<w:embedTrueTypeFonts/>"))


def brand_report(src, dst, brand, fonts):
    """Write the brand-aligned report template dst from src."""
    b = Brander(brand, fonts)
    zin = zipfile.ZipFile(src)
    parts = {n: zin.read(n) for n in zin.namelist()}
    tree = {
        n: etree.ElementTree(etree.fromstring(parts[n]))
        for n in (
            "word/document.xml",
            "word/styles.xml",
            "word/numbering.xml",
            "word/fontTable.xml",
            "word/settings.xml",
        )
    }
    styles = tree["word/styles.xml"]
    num_id = add_heading_numbering(tree["word/numbering.xml"])
    b.fix_styles(styles, num_id)
    b.fix_document(tree["word/document.xml"], styles)
    for part in [
        n
        for n in parts
        if re.match(r"word/(header|footer)", n) and n.endswith(".xml")
    ]:
        t = etree.ElementTree(etree.fromstring(parts[part]))
        b.recolour(t.getroot())
        if "footer" in part:
            b.light_footer(t.getroot())
        parts[part] = etree.tostring(
            t, xml_declaration=True, encoding="UTF-8", standalone=True
        )
    rels = {}
    b.fix_fonts(tree["word/fontTable.xml"], parts, rels)
    fix_settings(tree["word/settings.xml"])
    parts["word/theme/theme1.xml"] = fix_theme(
        parts["word/theme/theme1.xml"], brand
    )
    for n, t in tree.items():
        parts[n] = etree.tostring(
            t, xml_declaration=True, encoding="UTF-8", standalone=True
        )
    parts.update(rels)
    ct = parts["[Content_Types].xml"].decode()
    if 'Extension="odttf"' not in ct:
        ct = ct.replace(
            "<Default ",
            f'<Default Extension="odttf" ContentType="{ODTTF}"/><Default ',
            1,
        )
    parts["[Content_Types].xml"] = ct.encode()
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for n, data in parts.items():
            zout.writestr(n, data)
