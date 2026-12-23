import json
import zipfile

from twinrise_brand import cli, load


def test_build_and_contrast(tmp_path):
    dist = cli.build(tmp_path / "dist")
    assert cli.check(dist) == []
    brand = load()
    data = json.loads((dist / "tokens" / "twinrise.json").read_text())
    assert data["palette"]["indigo"] == "#" + brand.hex("indigo")
    assert brand.grant in (dist / "latex" / "twinrise-brand.sty").read_text()
    with zipfile.ZipFile(dist / "tokens" / "TwinRISE.thmx") as z:
        theme = z.read("theme/theme/theme1.xml").decode()
    assert brand.hex("sunrise") in theme
    word = dist / "word"
    for name in (cli.REPORT, cli.SHORT):
        with zipfile.ZipFile(word / name) as z:
            footer = "".join(
                z.read(n).decode()
                for n in z.namelist()
                if n.startswith("word/footer")
            )
        assert brand.grant in footer
    with zipfile.ZipFile(word / cli.SHORT) as z:
        body = z.read("word/document.xml").decode()
    assert "Views and opinions" in body
    # the paragraph before the first list item keeps with it
    lead = body[: body.index("<w:numPr>")].rsplit("<w:p>", 2)[1]
    assert "<w:keepNext/>" in lead
    assert len(list((dist / "logos" / "png").glob("*.png"))) == 14
    indico = (dist / "web" / "indico.css").read_text()
    assert indico.startswith("@import url('https://fonts.googleapis.com/")
    assert f"--twinrise-sunrise: #{brand.hex('sunrise')};" in indico
    # the slides charter reads the same brand file
    slides = dist / "slides"
    assert (slides / "_brand.yml").read_text() == (
        cli.ROOT / "brand.yml"
    ).read_text()
    ext = slides / "build" / "_extensions" / "TwinRISE"
    assert (ext / "_extension.yml").is_file()
    assert len(list((ext / "backgrounds").glob("*.png"))) >= 4


def test_archive(tmp_path):
    dist = cli.build(tmp_path / "dist")
    out = cli.archive(dist)
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
    assert any(n.endswith("twinrise.cls") for n in names)
    root = out.stem
    assert {f"{root}/README.md", f"{root}/LICENSE"} <= set(names)
