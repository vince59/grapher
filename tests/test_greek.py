"""Lettres grecques : noms, π, raccourcis \\lambda, fenêtre d'insertion."""

import numpy as np
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from grapher.document import parse_document
from grapher.editor import Editor
from grapher.greek import GREEK, SHORTCUTS
from grapher.greek_window import LOWER, UPPER, GreekWindow


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_sinusoide_de_l_utilisateur():
    doc = parse_document(
        "A = 2\nλ = 3\nφ = π / 4\nB = 1\n"
        "onde(x) = A * sin(2π * x / λ + φ) + B\n"
        "trace(onde)\n"
    )
    assert doc.errors == []
    x = np.array([0.0, 0.7])
    expected = 2 * np.sin(2 * np.pi * x / 3 + np.pi / 4) + 1
    np.testing.assert_allclose(doc.curves[0].expression.evaluate(x), expected)
    assert doc.describe("λ") == "λ = 3"
    assert doc.describe("φ") == "φ = pi/4 ≈ 0.785398"


def test_fonctions_et_derivees_en_grec():
    doc = parse_document("ω = 2\nψ(x) = sin(ω x)\ndψ(x) = ψ'(x)\ntrace(ψ, ψ')\n")
    assert doc.errors == []
    assert [f.label for f in doc.curves] == ["ψ(x)", "ψ'(x)"]
    np.testing.assert_allclose(doc.curves[1].expression.evaluate(np.array([0.0])), [2.0])


def test_pi_grec_est_reserve():
    assert "constante prédéfinie" in dict(parse_document("π = 3\n").errors)[1]


def test_mots_reserves_de_python():
    doc = parse_document("lambda = 3\nin = 2\n")
    messages = dict(doc.errors)
    assert "mot réservé de Python" in messages[1] and "écrivez λ" in messages[1]
    assert "\\lambda" in messages[1]
    assert "choisissez un autre nom" in messages[2]


def test_raccourcis():
    assert SHORTCUTS["lambda"] == "λ" and SHORTCUTS["Lambda"] == "Λ"
    assert SHORTCUTS["Delta"] == "Δ" and SHORTCUTS["omega"] == "ω"
    assert SHORTCUTS["Alpha"] == "A"      # identique au A latin : on insère le A latin
    assert len(GREEK) == 24 and all(g.meaning and g.name for g in GREEK)


@pytest.mark.parametrize(("keys", "expected"), [
    ("A = \\lambda ", "A = λ "),
    ("\\Delta(", "Δ("),
    ("f(x) = sin(\\omega*x)", "f(x) = sin(ω*x)"),
    ("\\phix", "\\phix"),            # pas de séparateur : rien ne change
    ("\\inconnu ", "\\inconnu "),    # raccourci inconnu : rien ne change
])
def test_saisie_des_raccourcis(qapp, keys, expected):
    editor = Editor()
    QTest.keyClicks(editor, keys)
    assert editor.toPlainText() == expected


def test_tab_valide_le_raccourci_sans_espace(qapp):
    editor = Editor()
    QTest.keyClicks(editor, "\\theta")
    QTest.keyClick(editor, Qt.Key.Key_Tab)
    assert editor.toPlainText() == "θ"


def test_retour_arriere_ne_convertit_pas(qapp):
    editor = Editor()
    QTest.keyClicks(editor, "\\pix")
    QTest.keyClick(editor, Qt.Key.Key_Backspace)
    assert editor.toPlainText() == "\\pi"


def test_fenetre_insere_la_lettre(qapp):
    inserted = []
    window = GreekWindow(inserted.append)
    row = next(i for i, g in enumerate(GREEK) if g.key == "lambda")
    window._on_click(row, LOWER)
    window._on_click(row, UPPER)
    alpha = next(i for i, g in enumerate(GREEK) if g.key == "alpha")
    window._on_click(alpha, UPPER)
    assert inserted == ["λ", "Λ", "A"]
    assert window.status.text() == "« A » (alpha) inséré dans l'éditeur."

    window._filter("longueur onde")
    visible = [g.key for i, g in enumerate(GREEK) if not window.table.isRowHidden(i)]
    assert visible == ["lambda"]
    window.deleteLater()
