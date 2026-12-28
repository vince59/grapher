"""Notation mathématique : la ligne tapée traduite en LaTeX, dans l'ordre de la saisie."""
from pathlib import Path

import pytest

from grapher.cours import load_fiches
from grapher.expression import FUNCTIONS, SPECIAL_FUNCTIONS
from grapher.mathview import render_svg
from grapher.notation import formula_latex, line_latex


@pytest.mark.parametrize("source, expected", [
    # l'ordre tapé est gardé (SymPy écrirait 4 somme(…)/pi)
    ("4/pi somme(sin((2k-1) x)/(2k-1), k, 1, 20)",
     r"\frac{4}{\pi} \, \sum_{k=1}^{20} \frac{\sin((2k - 1) \, x)}{2k - 1}"),
    ("sqrt(x^2 + 1) / (x - 3)", r"\frac{\sqrt{{x}^{2} + 1}}{x - 3}"),
    ("-x^2", r"{-}{x}^{2}"),                       # -(x²), pas (-x)²
    ("2^3^2", r"{2}^{{3}^{2}}"),                   # puissance à droite
    ("2^-x * 3", r"{2}^{{-}x} \times 3"),
    ("1/2x", r"\frac{1}{2} \, x"),                 # comme le langage : (1/2) x
    ("2pi x", r"2\pi \, x"),
    ("(x + 1)(x - 1)", r"(x + 1) \, (x - 1)"),
    ("(3!)! + x!", r"(3!)! + x!"),
    ("0.5^5", r"{0{,}5}^{5}"),                     # virgule décimale
    ("1e3", r"1 \times 10^{3}"),
    ("0 < x <= 1", r"0 < x \leq 1"),
    ("x != 2", r"x \neq 2"),
    ("abs(x - 1)", r"\left|x - 1\right|"),
    ("exp(-x^2)", r"e^{{-}{x}^{2}}"),
    ("log(x) + ln(x)", r"\ln(x) + \ln(x)"),        # log est le logarithme népérien
    ("sin x", r"\sin(x)"),
    ("combinaison(5, 2)", r"\binom{5}{2}"),
    ("arrangement(10, 3)", r"A_{10}^{3}"),
    ("si(x < 0, -x, x)", r"\begin{cases} {-}x & \text{si } x < 0 \\ x & \text{sinon} \end{cases}"),
    ("integrale(x^2, x, 0, 3)", r"\int_{0}^{3} {x}^{2} \, dx"),
    ("somme(n + 1, n, 1, 5)", r"\sum_{n=1}^{5} (n + 1)"),
    ("derive(f(x), x, 2)", r"\frac{d^{2}}{dx^{2}} f(x)"),
    ("[1, 2; 3, 4]", r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}"),
    ("inv(M) + transpose(M) + A[1, 2]", r"{M}^{-1} + {M}^{\mathsf{T}} + {A}_{1, 2}"),
    ("0xFF + depuis_base(\"101\", 2)", r"\mathrm{FF}_{16} + \mathrm{101}_{2}"),
    ("alpha_0 + v_max + vitesse_max", r"\alpha_{0} + v_{\mathrm{max}} + \mathrm{vitesse\_max}"),
])
def test_traduction(source, expected):
    assert formula_latex(source) == expected


@pytest.mark.parametrize("line, expected", [
    ("f(x) = x^2  # parabole", r"f(x) = {x}^{2}"),
    ("vitesse = 3", r"\mathrm{vitesse} = 3"),
    ('affiche("aire :", a, format(1/3 {décimales: 2}))', r"\text{aire :} \; a \; \frac{1}{3}"),
    ("trace(f, g)", None), ("# commentaire", None), ("", None),
    ("f(x) = x +", None),          # en cours de frappe : rien plutôt qu'un rendu faux
    ("f(x) = (x + 1", None),
])
def test_lignes(line, expected):
    assert line_latex(line) == expected


@pytest.mark.parametrize("name", sorted(FUNCTIONS.keys() | SPECIAL_FUNCTIONS.keys()))
def test_chaque_fonction_se_dessine(name):
    args = {"somme": "n, n, 1, 3", "integrale": "x, x, 0, 1", "primitive": "x, x",
            "derive": "x^2, x", "combinaison": "5, 2", "arrangement": "5, 2",
            "et": "1, 0", "ou": "1, 0", "oux": "1, 0", "si": "x < 0, 1, 2",
            "limite": "1/x, x, 0, droite"}.get(name, "x")
    latex = line_latex(f"f(x) = {name}({args})")
    assert latex and render_svg(latex) is not None


def _corpus() -> list[str]:
    lines = []
    for fiche in load_fiches().values():
        for example in fiche.examples:
            lines += example.splitlines()
    for path in Path(__file__).resolve().parents[1].glob("example/*.graph"):
        lines += path.read_text(encoding="utf-8").splitlines()
    return lines


def test_fiches_et_exemples_se_dessinent():
    """Aucune ligne ne fait planter le traducteur, et tout ce qu'il traduit se dessine."""
    rendered = 0
    for line in _corpus():
        latex = line_latex(line)
        if latex is not None:
            assert render_svg(latex) is not None, (line, latex)
            rendered += 1
    assert rendered > 100


@pytest.mark.parametrize("line, expected", [
    ("u = [1; 2]", r"\vec{u} = \begin{pmatrix} 1 \\ 2 \end{pmatrix}"),   # vecteur : parenthèses
    ("w = 2 u + v", r"\vec{w} = 2\vec{u} + \vec{v}"),
    ("affiche(scalaire(u + v, w))", r"(\vec{u} + \vec{v}) \cdot \vec{w}"),
    ("affiche(norme(u - v))", r"\left\lVert \vec{u} - \vec{v} \right\rVert"),
    ("affiche(u * v)", r"\vec{u} \, \vec{v}"),     # pas de × : ce serait le produit vectoriel
    ("affiche(A u, u[1])", r"A \, \vec{u} \; u_{1}"),   # u[1] : la coordonnée u₁
    ("A = [1, 2; 3, 4]", r"A = \begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}"),
    ("vitesse = [3; 4]", r"\overrightarrow{\mathrm{vitesse}} = \begin{pmatrix} 3 \\ 4 \end{pmatrix}"),
])
def test_vecteurs_flechés(line, expected):
    assert line_latex(line, {"u", "v", "w"}) == expected


def test_vecteurs_du_document():
    from grapher.document import parse_document
    doc = parse_document("u = [1; 2]\nA = [1, 2; 3, 4]\nr = [1, 2]\nk = 3\nw = A u")
    assert doc.vectors == {"u", "w"}     # une colonne ; pas une ligne, pas une matrice


@pytest.mark.parametrize("line, described, expected", [
    ("p(x) = developpe(f(x))", "p(x) = x^3 + 3x^2 + 3x + 1",
     r"p(x) = \mathrm{developpe}(f(x)) = {x}^{3} + 3 {x}^{2} + 3x + 1"),
    ("g(x) = f'(x)", "g(x) = 3(x + 1)^2", r"g(x) = f'(x) = 3 {(x + 1)}^{2}"),
    ("d(x) = derive(x^3 sin(x), x)", "d(x) = x^3*cos(x) + 3x^2*sin(x)",
     r"d(x) = \frac{d}{dx} ({x}^{3} \, \sin(x)) = {x}^{3} \, \cos(x) + 3 {x}^{2} \, \sin(x)"),
    ("k(x) = (x + 1)/2", "k(x) = x/2 + 1/2", r"k(x) = \frac{x + 1}{2}"),   # rien de calculé
    ("h(x) = hermite(0, x)", "h(x) = 1", r"h(x) = H_{0}\left(x\right) = 1"),
])
def test_resultat_calcule_ajoute(line, described, expected):
    from grapher.notation import with_result
    assert with_result(line_latex(line), line, described) == expected


def test_pas_de_resultat_quand_rien_n_est_calcule():
    from grapher.notation import with_result
    line = "p(x) = somme(exp(i k x), k, 0, 3)"
    described = "p(x) = somme(exp(i k*x), k, 0, 3)"
    assert with_result(line_latex(line), line, described) == line_latex(line)


def test_texte_entre_guillemets_affiche_tel_quel():
    """« 9^(1/2) », « 50 % », « {a} »… : ces caractères s'affichaient avec des échappements en trop."""
    from html import unescape
    from xml.etree import ElementTree

    from latex2mathml.converter import convert

    from grapher.notation import _text

    text = "9^(1/2) a_b ~ 50 % $ # {c} \\ < > &"
    latex = _text(text)
    root = ElementTree.fromstring(convert(latex))
    shown = "".join(root.itertext()).replace("\xa0", " ")
    assert unescape(shown) == text
