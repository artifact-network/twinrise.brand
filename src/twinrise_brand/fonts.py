"""Static Schibsted Grotesk instances cut from the variable fonts.

Word embeds one font per style (regular, bold, italic, bold italic)
and LaTeX loads static files, so the Google Fonts variable files are
cut at weights 400 and 700.
"""

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FAMILY = "Schibsted Grotesk"
CUTS = {
    "Regular": ("SchibstedGrotesk[wght].ttf", 400, False, False),
    "Bold": ("SchibstedGrotesk[wght].ttf", 700, True, False),
    "Italic": ("SchibstedGrotesk-Italic[wght].ttf", 400, False, True),
    "Bold Italic": ("SchibstedGrotesk-Italic[wght].ttf", 700, True, True),
}


def cut(src_dir, out_dir, style, src, wght, bold, italic):
    """Write one static instance with RIBBI names and flags."""
    font = instancer.instantiateVariableFont(
        TTFont(src_dir / src), {"wght": wght}
    )
    ps = f"SchibstedGrotesk-{style.replace(' ', '')}"
    names = font["name"]
    for rec in list(names.names):
        if rec.nameID in (16, 17, 21, 22, 25):
            names.removeNames(nameID=rec.nameID)
    for nid, val in {
        1: FAMILY,
        2: style,
        4: f"{FAMILY} {style}",
        6: ps,
        3: f"{ps};static",
    }.items():
        names.setName(val, nid, 3, 1, 0x409)
        names.setName(val, nid, 1, 0, 0)
    os2 = font["OS/2"]
    os2.usWeightClass = wght
    os2.fsSelection = (0x20 if bold else 0) | (0x01 if italic else 0) or 0x40
    font["head"].macStyle = (1 if bold else 0) | (2 if italic else 0)
    out = out_dir / f"{ps}.ttf"
    # keep the source dates: the same input gives the same file
    font.recalcTimestamp = False
    font.save(out)
    return out


def build(src_dir, out_dir):
    """Cut the four static styles into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    return [
        cut(src_dir, out_dir, style, *args) for style, args in CUTS.items()
    ]
