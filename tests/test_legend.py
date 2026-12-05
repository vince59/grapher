"""Propriété légende : texte ajouté après le nom dans la légende du dessin."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from grapher.document import parse_document
from grapher.editor import classify_line
from grapher.plot2d import Plot2D
from grapher.plot3d import Plot3D

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_legende_simple_et_entre_guillemets():
    doc = parse_document(
        "f(x) = x\ng(x) = 2x\nh(x) = 3x\n"
        'trace(f {légende: vitesse}, g {couleur: rouge, légende: "vitesse, en km/h (1 = 60)"})\n'
        "trace(h {legende: « l'arrivée, enfin »})\n"
    )
    assert doc.errors == []
    f, g, h = doc.curves
    assert f.display_label == "f(x) — vitesse"
    assert g.display_label == "g(x) — vitesse, en km/h (1 = 60)"
    assert g.style.color == "#d62728"             # la propriété après la virgule du texte
    assert h.display_label == "h(x) — l'arrivée, enfin"


def test_sans_legende_le_nom_seul():
    doc = parse_document("f(x) = x\ntrace(f, f' {légende: pente})\n")
    assert [c.display_label for c in doc.curves] == ["f(x)", "f'(x) — pente"]


def test_texte_avec_accolades_et_parentheses():
    doc = parse_document('f(x) = x\ntrace(f {légende: "ensemble {a, b} (voir f)"})\n')
    assert doc.errors == []
    assert doc.curves[0].style.legend == "ensemble {a, b} (voir f)"


def test_erreurs_de_legende():
    text = 'f(x) = x\ng(x) = x\ntrace(f {légende: ""})\ntrace(g {légende: "pas fermé})\n'
    doc = parse_document(text)
    messages = dict(doc.errors)
    assert "légende vide" in messages[3]
    assert "guillemet \" jamais fermé" in messages[4]
    line = text.splitlines()[3]
    assert [line[s:e] for n, s, e in doc.error_spans if n == 4] == ['"']


def test_coloration_du_texte():
    line = 'trace(f {couleur: rouge, légende: "vitesse x, en km"})'
    spans = {line[s:s + n]: k for s, n, k in classify_line(line, {"f"})}
    assert spans['"vitesse x, en km"'] == "string"
    assert spans["légende:"] == "property"


def test_legendes_affichees_en_2d_et_3d(qapp):
    doc = parse_document(
        'f(x) = x\ns(x, y) = x y\ntrace(f {légende: "droite"}, s {légende: "selle"})\n'
    )
    plot2d = Plot2D()
    plot2d.set_functions(doc.curves)
    labels = [label.text for _, label in plot2d.plotItem.legend.items]
    assert labels == ["f(x) — droite"]

    plot3d = Plot3D()
    plot3d.set_functions(doc.surfaces)
    assert "s(x, y) — selle" in plot3d.legend.text()
    assert not plot3d.legend.isHidden()
    plot3d.set_functions([])
    assert plot3d.legend.isHidden()
    plot2d.deleteLater()
    plot3d.deleteLater()


def test_exemple_trajet_voiture():
    doc = parse_document((ROOT / "example" / "trajet_voiture.graph").read_text(encoding="utf-8"))
    assert doc.errors == []
    assert [c.display_label for c in doc.curves] == [
        "distance(x) — compteur kilométrique (km)",
        "distance'(x) — compteur de vitesse, sa dérivée (1 = 60 km/h)",
        "tangente(x, t) — si je gardais ma vitesse",
    ]
