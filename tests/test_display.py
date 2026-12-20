"""affiche(…) / print(…) : valeurs calculées, montrées au bout de la ligne."""

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow
from grapher.document import parse_document
from grapher.mathview import MathFormula

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def outputs(text: str) -> dict[int, str]:
    return dict(parse_document(text).outputs)


def test_textes_et_valeurs():
    result = outputs(
        "a = 10\n"
        "f(x) = x^2 / 4\n"
        'affiche("a = ", a)\n'
        'print("a=",a)\n'
        "affiche(\"pente en 2 : \", f'(2))\n"
        'affiche("aire du disque : ", π * a^2)\n'
        'affiche(a, " m, soit ", a / 1000, " km")\n'
        "affiche(cos(2))\n"
        'affiche(« texte, avec virgule », a)\n'
    )
    assert result == {
        3: "a = 10",
        4: "a= 10",                    # comme print en Python : une espace entre morceaux
        5: "pente en 2 : 1",
        6: "aire du disque : 100pi ≈ 314.159",
        7: "10 m, soit 0.01 km",
        8: "cos(2) ≈ -0.416147",
        9: "texte, avec virgule 10",
    }


def test_noms_definis_plus_bas_et_derivees():
    result = outputs('affiche("v = ", v(3), " ; v\' = ", v\'(3))\nv(x) = x^3\n')
    assert result == {1: "v = 27 ; v' = 27"}


def test_erreurs_soulignees():
    text = (
        "f(x) = x\n"
        'affiche("valeur : ", format(f(x) {décimales: 2}))\n'   # 2 : dépend de x
        'affiche("k : ", k)\n'              # 3 : nom inconnu
        'affiche("pas fermé, 1)\n'          # 4 : guillemet
        "affiche()\n"                       # 5 : vide
        'print("r : ", log(0))\n'           # 6 : pas de valeur (infinie)
        "g(x) = sin(\n"                     # 7
        "affiche(g(1))\n"                   # 8 : g en erreur
    )
    doc = parse_document(text)
    messages = dict(doc.errors)
    lines = text.splitlines()
    marks = {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}
    assert "dépend de x" in messages[2] and marks[2] == "x"
    assert "variable inconnue : k" in messages[3] and marks[3] == "k"
    assert "guillemet" in messages[4] and marks[4] == '"'
    assert "indiquez quoi afficher" in messages[5]
    assert messages[6].startswith("print :") and marks[6] == "log(0)"
    assert "en erreur (ligne 7)" in messages[8] and marks[8] == "g"
    assert doc.outputs == []


def test_mots_reserves():
    messages = dict(parse_document("affiche = 2\nprint(x) = x\n").errors)
    assert "mot du langage" in messages[1] and "mot du langage" in messages[2]


def test_exemple_trajet_voiture():
    text = (ROOT / "example" / "trajet_voiture.graph").read_text(encoding="utf-8")
    assert list(outputs(text).values()) == [
        "à 2,5 min : 1.25 km parcourus, à 60 km/h",
        "au feu rouge (5 min) : 2.5 km, à 0 km/h",
        "à l'arrivée : 5 km en 10 minutes",
    ]


def test_fractions_decimales():
    result = outputs('affiche(5/2)\naffiche(1/3)\naffiche(3/8)\naffiche(1/1024)\n')
    assert result == {1: "2.5", 2: "1/3 ≈ 0.333333", 3: "0.375", 4: "1/1024 ≈ 0.000976562"}


def test_fenetre_annotations_et_panneau(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text('a = 3\naffiche("a = ", a)\n', None)
    assert window.editor.annotations == {2: "a = 3"}
    assert window.results.text() == "L2 ⟶ a = 3"
    assert window.results.isHidden()   # hors écriture : le résultat est au bout de sa ligne
    window.cell.start_editing()
    assert not window.results.isHidden()
    window._set_text("a = 3\n", None)
    assert window.editor.annotations == {} and window.results.isHidden()
    window.deleteLater()


def test_affiche_formules_et_fonctions():
    doc = parse_document("f(x) = (x + 1)^3\naffiche(developpe(f(x)))\naffiche(f)\naffiche(f')\n"
                         "affiche(\"dérivée :\", derive(x^3, x))\n")
    assert doc.errors == []
    assert dict(doc.outputs) == {2: "x^3 + 3x^2 + 3x + 1", 3: "f(x) = (x + 1)^3",
                                 4: "f'(x) = 3(x + 1)^2", 5: "dérivée : 3x^2"}
    assert doc.output_latex[2] == r"{x}^{3} + 3 {x}^{2} + 3x + 1"
    assert doc.output_latex[3] == r"f(x) = {(x + 1)}^{3}"
    assert doc.output_latex[5] == r"\text{dérivée :} \; 3 {x}^{2}"


def test_affiche_en_notation_mathematique():
    doc = parse_document('affiche("r :", racines(x^2 - 2, x))\n'
                         'affiche(format(pi {décimales: 2, couleur: rouge}))\n'
                         "affiche(limite(1/x, x, 0, droite))\naffiche(tableau(3.5, km))\n"
                         "affiche(identite(20))\n")
    latex = doc.output_latex
    assert latex[1] == (r"\text{r :} \; \begin{pmatrix} {-}\sqrt{2} \\ \sqrt{2} \end{pmatrix}"
                        r" \approx \begin{pmatrix} {-}1{,}41421 \\ 1{,}41421 \end{pmatrix}")
    assert latex[2] == r"\color{#d62728}{\text{3,14}}"
    assert latex[3] == r"+\infty"
    assert latex[4] is None                     # le tableau reste en texte
    assert r"\ddots" in latex[5] and r"\text{(matrice 20×20)}" in latex[5]


def test_panneau_en_maths_puis_texte(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text("affiche(sqrt(2))\n", None)
    window.redraw()
    assert window.results.findChildren(MathFormula)
    window.toggle_math(False)
    assert not window.results.findChildren(MathFormula)
    assert window.results.text() == "L1 ⟶ sqrt(2) ≈ 1.41421"
    window.deleteLater()
