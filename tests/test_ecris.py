"""écris(…) : la formule est montrée en notation mathématique, jamais calculée."""
import pytest
from PySide6.QtWidgets import QApplication

from grapher.cahier import CELL_MATH_SIZE, RenderedCode, evaluate_shared
from grapher.document import parse_document
from grapher.editor import classify_line
from grapher.mathview import MathFormula, aligned_widgets, render_svg
from grapher.notation import line_latex, write_parts


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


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


# --- alignement sur le signe = ---------------------------------------------------------

def test_parties_a_aligner():
    assert write_parts("écris(2x + 1 = 7)") == (None, "2x + 1 = 7", "2x + 1 =")
    assert write_parts("écris(équivaut 2x <= 6)") == (r"\Leftrightarrow", r"2x \leq 6", r"2x \leq")
    assert write_parts("écris(implique x = 3 ou x = 4)")[0::2] == (r"\Rightarrow", "x =")
    assert write_parts("écris(x dans R)")[2] is None and write_parts('écris("donc")')[2] is None
    assert write_parts("x = 2") is None and write_parts("écris(2x + = 7)") is None
    assert line_latex("écris(équivaut 2x = 6)") == r"\Leftrightarrow \; 2x = 6"
    assert parse_document("écris(équivaut 2x = 6)").errors == []
    assert parse_document("écris(équivaut)").errors


def _formulas(code: str) -> list[MathFormula]:
    cell = RenderedCode(lambda line: None)
    cell.set_code(code, parse_document(code))
    formulas = [row.findChild(MathFormula) for row, _ in cell.rows]
    formulas[0].keep = cell   # la cellule vit autant que ses formules
    return formulas


def _sign(formula: MathFormula, start: str) -> float:
    """Le bord droit du signe = de la formule, dans sa cellule."""
    alone = aligned_widgets([(None, start, None)], CELL_MATH_SIZE)[0]
    return formula.shift + alone._renderer.viewBoxF().right()


def test_alignement_sur_le_signe(qapp):
    first, second, third = _formulas("écris(x^2 + 4x + 1 = 7)\nécris(x^2 = 6)\nécris(x/2 <= 3)")
    assert first.shift == 0 < second.shift
    assert _sign(first, "{x}^{2} + 4x + 1 =") == pytest.approx(_sign(second, "{x}^{2} ="), abs=0.1)
    assert _sign(first, "{x}^{2} + 4x + 1 =") == pytest.approx(
        _sign(third, r"\frac{x}{2} \leq"), abs=0.1)


@pytest.mark.parametrize("between", ["", "a = 2", "# puis"])
def test_alignement_arrete(qapp, between):
    formulas = _formulas(f"écris(x^2 + 4x + 1 = 7)\n{between}\nécris(x = 6)")
    assert formulas[-1].shift == 0


def test_equivaut_en_marge(qapp):
    first, second, text = _formulas('écris(2x + 1 = 7)\nécris(équivaut 2x = 6)\nécris("fini")')
    assert first.lead is None and second.lead is not None
    assert first.shift > second.lead.viewBoxF().width()     # la colonne du ⇔ est réservée
    assert second.shift > first.shift and text.shift == 0


# --- l'apostrophe, raccourci de écris ----------------------------------------------------

@pytest.mark.parametrize("content", [
    "2x + 1 = 7", "équivaut 2x = 6", "(a + b i)^2 - 2(a + b i) = -2", "y'' + y'(0) = 0",
    "pour tout x dans R, x^2 >= 0", "x dans [0; 1[", "f(x) = x + 1", 'x = 2, " donc ", y = 3',
])
@pytest.mark.parametrize("sign", ["'", "’", "  ' "])
def test_apostrophe_comme_ecris(sign, content):
    line = f"{sign}{content}   # note"
    assert line_latex(line) == line_latex(f"écris({content})") is not None
    assert write_parts(line) == write_parts(f"écris({content})")
    doc = parse_document(line)
    assert doc.errors == [] and doc.outputs == [] and doc.functions == [] and not doc.odes


def test_apostrophe_ne_touche_pas_aux_derivees():
    doc = parse_document("f(x) = x^2\naffiche(f'(3))\ny'(x) = -y(x)\ny(0) = 1\n'a = 5\ntrace(f')")
    assert doc.errors == [] and doc.outputs == [(2, "6")]
    assert "a" not in doc.constants and "y" in doc.odes


def test_apostrophe_erreurs():
    (_, empty), (_, wrong) = parse_document("'\n'(2x + 1 = 7").errors
    assert "indiquez quoi écrire, ex. '2x + 1 = 7" in empty
    assert "formule illisible" in wrong
    # Mal écrite dans une cellule du dessus, elle n'avale pas les lignes suivantes.
    doc, _ = evaluate_shared(["'(2x + 1 = 7\na = 1\n"], "affiche(a)\n")
    assert doc.errors == [] and doc.outputs == [(1, "1")]


def test_apostrophe_alignement_et_couleur(qapp):
    first, second = _formulas("'x^2 + 4x + 1 = 7\n'x^2 = 6")
    assert first.shift == 0 < second.shift
    spans = classify_line("'x dans R")
    assert (0, 1, "keyword") in spans and (3, 4, "keyword") in spans


# --- indices et vecteurs -------------------------------------------------------------------

@pytest.mark.parametrize("content, expected", [
    ("z_K = 1 + i ; z_M = -i sqrt(3)",
     r"z_{K} = 1 + i \,; \, z_{M} = {-}i \, \sqrt{3}"),
    ("(O, vecteur(e_1), vec(e_2))",
     r"(O, \; \overrightarrow{e_{1}}, \; \overrightarrow{e_{2}})"),
    ("vecteur(u) = 2 vecteur(AB)", r"\vec{u} = 2\overrightarrow{\mathrm{AB}}"),
    ("vecteur = 2", r"\mathrm{vecteur} = 2"),          # sans parenthèses, un nom ordinaire
])
def test_indices_et_vecteurs(content, expected):
    line = f"'{content}"
    assert line_latex(line) == expected
    assert render_svg(expected, 20) is not None
    assert parse_document(line).errors == []


def test_vecteur_deja_defini_une_seule_fleche():
    assert line_latex("'vecteur(u)", {"u"}) == r"\vec{u}"


def test_vecteur_incomplet():
    assert line_latex("'vecteur()") is None and line_latex("'vecteur(AB") is None
