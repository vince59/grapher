"""format : présentation des nombres de affiche(…)."""

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow
from grapher.document import NumberFormat, format_number, parse_document
from grapher.editor import classify_line
from grapher.help import help_html


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def outputs(text: str) -> dict[int, str]:
    return dict(parse_document(text).outputs)


@pytest.mark.parametrize("value, fmt, expected", [
    (1234567.891, NumberFormat(decimals=2, thousands=" "), "1 234 567,89"),
    (1234.5, NumberFormat(), "1234,5"),
    (1 / 3, NumberFormat(), "0,333333"),
    (2.0, NumberFormat(decimals=0), "2"),
    (999.996, NumberFormat(decimals=2, thousands=" "), "1 000,00"),
    (-1234.5, NumberFormat(decimals=1, thousands=".", point=","), "-1.234,5"),
    (-0.001, NumberFormat(decimals=2), "0,00"),          # pas de « -0,00 »
    (1234.5, NumberFormat(point="."), "1234.5"),
    (123, NumberFormat(thousands=" "), "123"),
])
def test_format_number(value, fmt, expected):
    assert format_number(value, fmt) == expected


def test_format_local():
    result = outputs(
        "d = 1234567.891\n"
        'affiche("distance : ", format(d {décimales: 2, milliers: oui}), " km")\n'
        "affiche(format(π {décimales: 3}))\n"
        "affiche(format(d))\n"
        "affiche(format(d {milliers: \"'\", virgule: \".\", décimales: 1}))\n"
        "affiche(d)\n"
        'affiche(format(d {milliers: ","}))\n'          # à l'anglaise : le point décimal suit
    )
    assert result == {
        2: "distance : 1 234 567,89 km",
        3: "3,142",
        4: "1234567,891",
        5: "1'234'567.9",
        6: "1234567.891",                     # sans format : inchangé
        7: "1,234,567.891",
    }


def test_format_par_defaut_vers_le_bas():
    result = outputs(
        "b = 1/3\n"
        "affiche(b)\n"
        "format {décimales: 2, milliers: oui}\n"
        "affiche(b, 1000000)\n"
        "affiche(format(b {décimales: 4}), format(12345 {décimales: 0}))\n"   # milliers gardé
        "format {}\n"
        "affiche(b)\n"
    )
    assert result == {
        2: "1/3 ≈ 0.333333",
        4: "0,33 1 000 000,00",
        5: "0,3333 12 345",
        7: "1/3 ≈ 0.333333",
    }


def test_couleur_du_nombre():
    doc = parse_document('format {couleur: rouge}\naffiche("a = ", format(2 {couleur: #00ff00}), 3)\n')
    assert doc.output_parts[2] == [("a = ", None), ("2", "#00ff00"), (" ", None), ("3", "#d62728")]
    assert doc.outputs == [(2, "a = 2 3")]


def test_erreurs():
    text = (
        "affiche(format(2 {pif: 2}))\n"            # 1 : propriété inconnue
        "affiche(format(2 {décimales: -1}))\n"     # 2
        "affiche(format(2 {milliers: peut-être}))\n"   # 3
        "affiche(format({décimales: 2}))\n"        # 4 : pas de valeur
        "f(x) = format(x)\n"                       # 5 : hors affiche
        "affiche(2 * format(3))\n"                 # 6 : dans un calcul
        "format(2)\n"                              # 7 : ligne seule
        "format {couleur: bof}\n"                  # 8
        'affiche(format(2 {milliers: ".", virgule: "."}))\n'   # 9 : même séparateur
        "format = 2\n"                             # 10 : réservé
    )
    doc = parse_document(text)
    messages = dict(doc.errors)
    lines = text.splitlines()
    marks = {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}
    assert "propriété inconnue : pif" in messages[1] and marks[1] == "pif"
    assert "décimales" in messages[2] and marks[2] == "-1"
    assert "milliers" in messages[3] and marks[3] == "peut-être"
    assert "indiquez la valeur" in messages[4] and marks[4] == "format"
    assert "seulement dans affiche" in messages[5] and marks[5] == "format"
    assert "seul dans affiche" in messages[6] and marks[6] == "format"
    assert "sur sa ligne" in messages[7]
    assert "couleur inconnue" in messages[8] and marks[8] == "bof"
    assert "même séparateur" in messages[9] and marks[9] == '"."'
    assert "mot du langage" in messages[10]
    # Une propriété fausse est ignorée : la valeur reste affichée.
    assert dict(doc.outputs)[1] == "2"


def test_coloration():
    kinds = {kind for _, _, kind in classify_line("format {décimales: 2, couleur: rouge}")}
    assert {"keyword", "property", "number"} <= kinds and any(k.startswith("swatch:") for k in kinds)
    line = 'affiche("a : ", format(a {décimales: 2}))'
    spans = {line[s:s + n]: kind for s, n, kind in classify_line(line)}
    assert spans["format"] == "keyword" and spans["décimales:"] == "property"
    assert spans['"a : "'] == "string"


def test_aide():
    html = help_html()
    assert "Présenter les nombres : format" in html and "virgule" in html


def test_panneau_resultats_colore(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text('affiche("a = ", format(1234.5 {couleur: rouge, milliers: oui}))\n', None)
    assert window.editor.annotations == {1: "a = 1 234,5"}
    assert window.editor.annotation_parts[1][1] == ("1 234,5", "#d62728")
    assert 'color:#d62728' in window.results.text() and "1 234,5" in window.results.text()
    window.grab()   # dessine les annotations colorées sans erreur
    window.deleteLater()
