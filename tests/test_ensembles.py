"""Ensembles et logique dans écris(…) : les mots français, les symboles et leur fenêtre."""
import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from grapher.document import parse_document
from grapher.editor import Editor, classify_line
from grapher.greek import SHORTCUTS
from grapher.greek_window import MEANING, SIGN, WORDS, SymbolWindow
from grapher.mathview import render_svg
from grapher.notation import line_latex
from grapher.symboles import NOMBRES, RACCOURCIS, SYMBOLES


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize("words, signs, expected", [
    ("z dans C", "z ∈ ℂ", r"z \in \mathbb{C}"),
    ("x pas dans Q", "x ∉ ℚ", r"x \notin \mathbb{Q}"),
    ("pour tout x dans R, x^2 >= 0", "∀ x ∈ ℝ, x^2 ≥ 0",
     r"\forall x \in \mathbb{R}, \; {x}^{2} \geq 0"),
    ("il existe n dans N, n > 10", "∃ n ∈ ℕ, n > 10",
     r"\exists n \in \mathbb{N}, \; n > 10"),
    ("il existe un unique x dans R, 2x = 3", "∃! x ∈ ℝ, 2x = 3",
     r"\text{∃!}\, x \in \mathbb{R}, \; 2x = 3"),
    ("A union B inter C", "A ∪ B ∩ C", r"A \; \cup \; B \; \cap \; C"),
    ("A inclus dans B", "A ⊂ B", r"A \; \subset \; B"),
    ("A pas inclus dans B", "A ⊄ B", r"A \; \not\subset \; B"),
    ("N inclus dans Z inclus dans Q", "ℕ ⊂ ℤ ⊂ ℚ",
     r"\mathbb{N} \; \subset \; \mathbb{Z} \; \subset \; \mathbb{Q}"),
    ("x = 2 implique x^2 = 4", "x = 2 => x^2 = 4", r"x = 2 \; \Rightarrow \; {x}^{2} = 4"),
    ("2x = 6 équivaut à x = 3", "2x = 6 <=> x = 3", r"2x = 6 \; \Leftrightarrow \; x = 3"),
    ("S = vide", "S = ∅", r"S = \varnothing"),
    ("b = plus ou moins 1", "b = ±1", r"b = {\pm}1"),
    ("z = (-b plus ou moins racine(Δ))/(2a)", "z = (-b ± racine(Δ))/(2a)",
     r"z = \frac{{-}b \pm \sqrt{Δ}}{2a}"),
    ("x dans R privé de {0}", "x ∈ ℝ \\ {0}", r"x \in \mathbb{R} \; \setminus \; \{0\}"),
])
def test_mots_et_symboles(words, signs, expected):
    for source in (words, signs):
        assert line_latex(f"écris({source})") == expected
        doc = parse_document(f"écris({source})")
        assert doc.errors == [] and doc.outputs == []
    assert render_svg(expected, 20) is not None


@pytest.mark.parametrize("source, expected", [
    ("S = {1; 2}", r"S = \{1 \,; \, 2\}"),
    ("{x dans R tel que x > 0}", r"\{x \in \mathbb{R} \; \mid \; x > 0\}"),
    ("x dans R*+", r"x \in \mathbb{R}_{+}^{*}"),
    ("x dans R* et x > 0", r"x \in \mathbb{R}^{*} \; \text{et} \; x > 0"),
    ("R* = R privé de {0}", r"\mathbb{R}^{*} = \mathbb{R} \; \setminus \; \{0\}"),
    ("(x, y) dans R^2", r"(x, \; y) \in {\mathbb{R}}^{2}"),
    ("x = 1 ou x = -1", r"x = 1 \; \text{ou} \; x = {-}1"),
    ("ou(1, 0) = 1", r"\operatorname{ou}(1, 0) = 1"),            # la fonction reste une fonction
    # intervalles, et vecteurs quand rien n'annonce un ensemble
    ("x dans [0; 1]", r"x \in \left[0 \,;\, 1\right]"),
    ("x dans ]a; b[", r"x \in \left]a \,;\, b\right["),
    ("I = [a; b[", r"I = \left[a \,;\, b\right["),
    ("[0; 2] inter [1; 5] = [1; 2]", r"\left[0 \,;\, 2\right] \; \cap \; \left[1 \,;\, 5\right]"
                                     r" = \left[1 \,;\, 2\right]"),
    ("u = [1; 2]", r"u = \begin{pmatrix} 1 \\ 2 \end{pmatrix}"),
    # N, R… restent des lettres ailleurs
    ("P = R + C", "P = R + C"),
    ("P = R * 2 + C", r"P = R \times 2 + C"),
    ("f(R) inclus dans [0; R]", r"f(R) \; \subset \; \left[0 \,;\, R\right]"),
    ("x dans {R; C}", r"x \in \{R \,; \, C\}"),
])
def test_ensembles_et_lettres(source, expected):
    assert line_latex(f"écris({source})") == expected
    assert parse_document(f"écris({source})").errors == []
    assert render_svg(expected, 20) is not None


@pytest.mark.parametrize("source", ["x dans", "{1; 2", "union B", "]0; 1", "pour tout", "x tel que"])
def test_formule_incomplete(source):
    assert "illisible" in parse_document(f"écris({source})").errors[0][1]


def test_les_mots_n_existent_que_dans_ecris():
    """Une variable « union » ou « dans » reste possible ailleurs."""
    doc = parse_document("union = 2\ndans = 3\naffiche(union + dans)")
    assert doc.errors == [] and doc.outputs == [(3, "5")]


def test_crochet_ouvert_ne_mange_pas_la_ligne_suivante():
    doc = parse_document("écris(x dans [0; 1[)\nécris(x dans [0; 1[)\nformat {décimales: 1}")
    assert doc.errors == [] and doc.segments == {}


def test_coloration():
    line = "écris(pour tout x dans R)"
    spans = classify_line(line)
    assert (line.index("pour"), 9, "keyword") in spans
    assert (line.index("dans"), 4, "keyword") in spans


def test_table_des_symboles():
    assert len(RACCOURCIS) == len(SYMBOLES) and not RACCOURCIS.keys() & SHORTCUTS.keys()
    for symbol in SYMBOLES:
        assert symbol.key.isascii() and symbol.key.isalpha()
        assert render_svg(symbol.latex, 20) is not None, symbol.sign
    assert set(NOMBRES.values()) <= {s.sign for s in SYMBOLES}


def test_raccourcis_au_clavier(qapp):
    editor = Editor()
    QTest.keyClicks(editor, "z \\dans \\CC, \\lambda ")
    assert editor.toPlainText() == "z ∈ ℂ, λ "


def test_fenetre(qapp):
    inserted = []
    window = SymbolWindow(inserted.append)
    row = next(i for i, s in enumerate(SYMBOLES) if s.sign == "∈")
    window._on_click(row, SIGN)
    window._on_click(row, WORDS)
    window._on_click(row, MEANING)   # la signification n'insère rien
    assert inserted == ["∈", " dans "]
    window._filter("communs")
    assert [s.sign for i, s in enumerate(SYMBOLES) if not window.table.isRowHidden(i)] == ["∩"]
    window.deleteLater()
