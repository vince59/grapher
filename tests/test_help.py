"""L'aide doit rester fidèle au langage réel."""

import re

import pytest

from grapher.document import parse_document
from grapher.expression import FUNCTIONS
from grapher.help import EXAMPLES, FUNCTION_HELP, OPERATORS, PROPERTIES, code_html, help_html


def test_toutes_les_fonctions_sont_documentees():
    assert FUNCTION_HELP.keys() == FUNCTIONS.keys()


def test_toutes_les_proprietes_sont_documentees():
    # Une propriété inconnue donne un message listant les propriétés acceptées.
    message = dict(parse_document("f(x) = x\ntrace(f {inconnue: 1})\n").errors)[2]
    accepted = re.search(r"\((.*)\)", message).group(1).split(", ")
    assert [name for name, *_ in PROPERTIES] == accepted


@pytest.mark.parametrize("title,text", EXAMPLES, ids=[t for t, _ in EXAMPLES])
def test_exemples_valides(title, text):
    doc = parse_document(text)
    assert doc.errors == []
    assert doc.displayed(), "l'exemple doit dessiner quelque chose (trace manquant ?)"


def _as_function(formula: str) -> str:
    """Les tableaux montrent des morceaux de formule : on en fait une fonction."""
    if "θ" in formula:   # harmonique(1, 0, θ, φ) : une fonction des angles
        return f"f(θ, φ) = {formula}"
    params = "x, y" if re.search(r"\by\b", formula) else "x"
    return f"f({params}) = {formula}"


@pytest.mark.parametrize("_,__,example", OPERATORS)
def test_exemples_d_operateurs_valides(_, __, example):
    assert parse_document(_as_function(example)).errors == []


@pytest.mark.parametrize("name", FUNCTION_HELP)
def test_exemples_de_fonctions_valides(name):
    assert parse_document(_as_function(FUNCTION_HELP[name][1])).errors == []


def test_blocs_de_syntaxe_valides():
    # Les blocs de code de l'aide (hors exemples) doivent aussi être corrects.
    from html import unescape

    html = help_html()
    for block in re.findall(r"<pre>(.*?)</pre>", html, flags=re.S):
        text = unescape(re.sub(r"<[^>]+>", "", block))
        assert parse_document(text).errors == [], text


def test_une_couleur_par_nom_de_la_definition_a_l_usage():
    from grapher.editor import classify_line

    def kinds(line):
        return {line[s:s + n]: k for s, n, k in classify_line(line, {"f"}, {"a"})}

    assert kinds("a = 2")["a"] == "uservar"
    assert kinds("f(x) = a x")["f"] == "user"
    assert kinds("f(x) = a x")["a"] == "uservar"
    assert kinds("g(x) = f(x) + a")["f"] == "user"
    assert kinds("trace(f)")["f"] == "user"


def test_coloration_des_exemples():
    html = code_html("h(x) = f(x) + sin(pi x)\n")
    assert "font-weight:bold" in html            # nom h, fonction sin
    assert "#c41a16" in html                     # variable x
    assert "#871094" in html                     # constante pi
    assert "&lt;" not in code_html("x")          # pas d'échappement parasite
