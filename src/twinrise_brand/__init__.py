"""TwinRISE brand kit: tokens, logos, fonts, Word, LaTeX and Quarto."""

from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import yaml

__version__ = version("twinrise-brand")

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Brand:
    """Palette, text colours and project facts of the brand files."""

    palette: dict
    text: dict
    graphics: dict
    grant: str
    disclaimer: str
    weights: tuple

    def hex(self, name):
        """Six hex digits, upper case, no '#', of a palette name."""
        return self.palette[name]

    def colour(self, element):
        """Hex colour of a text element of project.yml."""
        return self.hex(self.text[element]["color"])


def load(root=ROOT):
    """Read brand.yml and project.yml from the repository root."""
    brand = yaml.safe_load((root / "brand.yml").read_text())
    project = yaml.safe_load((root / "project.yml").read_text())
    palette = {
        k: v.lstrip("#").upper() for k, v in brand["color"]["palette"].items()
    }
    return Brand(
        palette,
        project["text"],
        project["graphics"],
        project["grant"],
        " ".join(project["disclaimer"].split()),
        tuple(brand["typography"]["fonts"][0]["weight"]),
    )
