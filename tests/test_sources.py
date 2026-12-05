"""Garde-fou : les fichiers source doivent rester en UTF-8 propre.

Un outil qui relit un fichier UTF-8 en cp1252 puis le réécrit transforme
« é » en « Ã© » et « « » en « Â« » ; ce test le détecte.
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCES = sorted(p for p in [*ROOT.glob("grapher/*.py"), *ROOT.glob("tests/*.py"),
                             ROOT / "README.md"] if p.name != "test_sources.py")


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_pas_de_double_encodage(path):
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "BOM UTF-8 en tête de fichier"
    text = raw.decode("utf-8")
    for marker in ("Ã", "Â«", "Â»", "â€"):
        assert marker not in text, f"texte mal encodé ({marker!r})"
