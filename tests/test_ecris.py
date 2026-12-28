"""écris(…) : la formule est montrée en notation mathématique, jamais calculée."""
import pytest

from grapher.cahier import evaluate_shared
from grapher.document import parse_document
from grapher.editor import classify_line
from grapher.mathview import render_svg
from grapher.notation import line_latex


@pytest.mark.parametrize("line, expected", [
    ("écris(2z^2 + 1 = 7)", r"2 {z}^{2} + 1 = 7"),
    ("ecris(2x + 1 = 7)   # énoncé", r"2x + 1 = 7"),
    ("écris(3x - 2 <= 10)", r"3x - 2 \leq 10"),
    ("écris(x != 0)", r"x \neq 0"),
    ("écris(x == 0)", "x = 0"),
    ("écris(f(x) = x + 1)", "f(x) = x + 1"),            # pas une définition de « écris »
    ("écris((x + 1)(x - 1) = x^2 - 1)", r"(x + 1) \, (x - 1) = {x}^{2} - 1"),
    ("écris(racine(x, 3))", r"\sqrt[3]{x}"),
    ('écris("a = b : ", u = 3v)', r"\text{a = b : } \; u = 3v"),
])
def test_notation_sans_calcul(line, expected):
    assert line_latex(line) == expected
    assert render_svg(expected, 20) is not None
    doc = parse_document(line)
    assert doc.errors == [] and doc.outputs == []       # rien n'est calculé
    assert doc.functions == [] and doc.constants == {}  # rien n'est défini


def test_equation_differentielle():
    line = "écris(y'' + y'(0) = 0)"
    assert line_latex(line) and parse_document(line).errors == []
    assert not parse_document(line).odes


@pytest.mark.parametrize("line, message", [
    ("écris()", "indiquez quoi écrire"),
    ("écris(2x + = 7)", "formule illisible"),
    ("écris((x + 1 = 7)", "formule illisible"),
])
def test_erreurs(line, message):
    (number, error), = parse_document(line).errors
    assert number == 1 and message in error


def test_nom_reserve():
    assert parse_document("écris(x) = x + 1").errors
    assert parse_document("ecris = 2").errors


def test_affiche_calcule_toujours():
    doc = parse_document("a = 2\nécris(a = 5)\naffiche(a)")
    assert doc.errors == [] and doc.outputs == [(3, "2")]


def test_cellule_du_dessus():
    """Un écris mal écrit plus haut ne gêne pas la cellule suivante."""
    doc, _ = evaluate_shared(["a = 1\nécris(2x + = 7)\n"], "affiche(a)\n")
    assert doc.errors == [] and doc.outputs == [(1, "1")]


def test_coloration():
    assert (0, 5, "keyword") in classify_line("écris(f(x) = 2)")
