"""Chercher une notion dans les fiches, et ouvrir la fiche au bon endroit."""
import time

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication

from grapher.cahier import Cell
from grapher.cours import CoursWindow, load_fiches
from grapher.recherche import index, plain, results_html, search, suggestion


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp):
    window = CoursWindow(lambda code: None)
    window.resize(980, 700)
    window.show()
    yield window
    window.close()


def _ids(query):
    return [r.fiche.id for r in search(query)]


@pytest.mark.parametrize("query, first", [
    ("discriminants", "second-degre"), ("DISCRIMINANT", "second-degre"),
    ("affixe", "plan-complexe"), ("déterminant", "determinant"), ("determinants", "determinant"),
    ("valeurs propres", "valeurs-propres"), ("det", "determinant"),
])
def test_la_fiche_attendue_d_abord(qapp, query, first):
    assert _ids(query)[0] == first


def test_accents_pluriel_et_mots_vides(qapp):
    assert _ids("intégrales") == _ids("integrale")
    assert _ids("infos sur les discriminants") == _ids("discriminant")
    assert search("") == [] and search("  ?! ") == []
    assert len(plain("Élève Œuvre ≠ é²")) == len("Élève Œuvre ≠ é²")


def test_rien_trouve(qapp):
    assert search("zzzz") == [] and suggestion("zzzz") is None
    assert suggestion("discriminent") == "discriminant"
    assert 'href="chercher:discriminant"' in results_html("discriminent")
    assert "&lt;b&gt;" in results_html("<b>zzzz")


def test_extraits(qapp):
    html = results_html("discriminant")
    assert "background-color" in html and 'href="passage:second-degre/' in html
    short, full = results_html("affixe"), results_html("affixe", frozenset({"plan-complexe"}))
    assert 'href="plus:plan-complexe"' in short and 'href="plus:plan-complexe"' not in full
    assert full.count("passage:plan-complexe") > short.count("passage:plan-complexe")


def _text_at(live, place):
    return live._cursor(place).selectedText()


def test_chaque_passage_garde_sa_place(qapp, window):
    """Dans toutes les fiches, la place trouvée est bien celle du mot dans la page ouverte."""
    results = {r.fiche.id: r for r in search("point")}
    assert len(results) > 5
    for fiche_id, result in list(results.items())[:6]:
        window.show_fiche(fiche_id)
        for place in result.places:
            assert plain(_text_at(window.live, place)).startswith("point"), (fiche_id, place)
    assert index().keys() == load_fiches().keys()


def _wait(qapp, seconds):
    end = time.time() + seconds
    while time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)


def _visible_y(live, place):
    editor = live._editor(place.part)
    rect = editor.cursorRect(live._cursor(place))
    return editor.viewport().mapTo(live.viewport(), rect.topLeft()).y()


def test_ouvre_la_fiche_sur_le_mot(qapp, window):
    window.search("discriminant")
    result = search("discriminant")[0]
    last = result.places[-1]
    window._on_link(QUrl(f"passage:{result.fiche.id}/{last.part}/{last.block}/{last.start}"))
    _wait(qapp, 2.5)   # les exemples au-dessus se calculent et grandissent : le mot reste là
    live = window.live
    assert window.current.id == "second-degre" and not window.found_bar.isHidden()
    assert window.found_label.text() == f"{len(result.places)} / {len(result.places)}"
    assert 0 <= _visible_y(live, last) < live.viewport().height()
    assert live.widgets[last.part].extraSelections()

    window._go_to_found(window._at + 1)   # après le dernier : le premier
    assert window.found_label.text().startswith("1 /")
    assert 0 <= _visible_y(live, result.places[0]) < live.viewport().height()

    live.verticalScrollBar().setValue(live.verticalScrollBar().maximum())
    assert live._target is None   # on fait défiler : la page ne revient pas en arrière

    window._search()              # ← Résultats
    assert window.pages.currentWidget() is window.browser and window.found_bar.isHidden()
    assert "discriminant" in window.browser.toPlainText()


def test_passage_dans_un_exemple(qapp, window):
    window.search("z_B")
    result = next(r for r in search("z_B") if r.fiche.id == "plan-complexe")
    window.show_fiche("plan-complexe")
    place = next(p for p in result.places if isinstance(window.live.widgets[p.part], Cell))
    window._on_link(QUrl(f"passage:plan-complexe/{place.part}/{place.block}/{place.start}"))
    editor = window.live.widgets[place.part].editor
    assert plain(editor.textCursor().selectedText()).startswith("z_b")


def test_frappe_puis_champ_vide(qapp, window):
    window.search_field.setFocus()
    window.search_field.setText("affixe")
    window._search()
    assert "affixe" in window.browser.toPlainText()
    window.search_field.clear()
    _wait(qapp, 0.4)
    assert "Comprendre" in window.browser.toPlainText()
    window._on_link(QUrl("chercher:d%C3%A9riv%C3%A9e"))
    assert window.search_field.text() == "dérivée" and "« dérivée »" in window.browser.toPlainText()
    window.show_fiche("derivee")   # ouverte par la liste : pas de barre de recherche
    assert window.found_bar.isHidden()
