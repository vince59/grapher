"""Chercher une notion dans les fiches, et ouvrir la fiche au bon endroit."""
import time

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication

from grapher.cahier import Cell
from grapher.cours import CoursWindow, load_fiches
from grapher.recherche import aide, fiches, plain, results_html, search, suggestion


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
    return [r.source.id for r in search(query)]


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
    results = {r.source.id: r for r in search("point")}
    assert len(results) > 5
    for fiche_id, result in list(results.items())[:6]:
        window.show_fiche(fiche_id)
        for place in result.places:
            assert plain(_text_at(window.live, place)).startswith("point"), (fiche_id, place)
    assert {s.id for s in fiches()} == load_fiches().keys()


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
    window.search.search("discriminant")
    result = search("discriminant")[0]
    last = result.places[-1]
    window._on_link(QUrl(f"passage:{result.source.id}/{last.part}/{last.block}/{last.start}"))
    _wait(qapp, 2.5)   # les exemples au-dessus se calculent et grandissent : le mot reste là
    live = window.live
    assert window.current.id == "second-degre" and not window.search.found.isHidden()
    assert window.search.label.text() == f"{len(result.places)} / {len(result.places)}"
    assert 0 <= _visible_y(live, last) < live.viewport().height()
    assert live.widgets[last.part].extraSelections()

    window.search.go(window.search.at + 1)   # après le dernier : le premier
    assert window.search.label.text().startswith("1 /")
    assert 0 <= _visible_y(live, result.places[0]) < live.viewport().height()

    live.verticalScrollBar().setValue(live.verticalScrollBar().maximum())
    assert live._target is None   # on fait défiler : la page ne revient pas en arrière

    window.search.ask()              # ← Résultats
    assert window.pages.currentWidget() is window.browser and window.search.found.isHidden()
    assert "discriminant" in window.browser.toPlainText()


def test_passage_dans_un_exemple(qapp, window):
    window.search.search("z_B")
    result = next(r for r in search("z_B") if r.source.id == "plan-complexe")
    window.show_fiche("plan-complexe")
    place = next(p for p in result.places if isinstance(window.live.widgets[p.part], Cell))
    window._on_link(QUrl(f"passage:plan-complexe/{place.part}/{place.block}/{place.start}"))
    editor = window.live.widgets[place.part].editor
    assert plain(editor.textCursor().selectedText()).startswith("z_b")


def test_frappe_puis_champ_vide(qapp, window):
    window.search.field.setFocus()
    window.search.field.setText("affixe")
    window.search.ask()
    assert "affixe" in window.browser.toPlainText()
    window.search.field.clear()
    _wait(qapp, 0.4)
    assert "Comprendre" in window.browser.toPlainText()
    window._on_link(QUrl("chercher:d%C3%A9riv%C3%A9e"))
    assert window.search.field.text() == "dérivée" and "« dérivée »" in window.browser.toPlainText()
    window.show_fiche("derivee")   # ouverte par la liste : pas de barre de recherche
    assert window.search.found.isHidden()


# --- dans l'aide ---------------------------------------------------------------------------

@pytest.fixture
def help_window(qapp):
    from grapher.help import HelpWindow
    window = HelpWindow()
    window.show()
    yield window
    window.close()


@pytest.mark.parametrize("query", ["tracer un point", "placer des points", "point", "segment"])
def test_aide_comment_tracer_un_point(qapp, query):
    first = search(query, aide)[0]
    assert "place" in first.source.title
    assert "Placer ou tracer un point" in results_html(query, corpus=aide)


def test_aide_places_justes(qapp, help_window):
    count = 0
    for result in search("couleur", aide):
        for place in result.places:
            assert plain(help_window._cursor(place).selectedText()).startswith("couleur")
            count += 1
    assert count > 10


def test_aide_ouvre_au_bon_endroit(qapp, help_window):
    window = help_window
    window.search.search("segment")
    assert window.pages.currentWidget() is window.results
    result = search("segment", aide)[0]
    last = result.places[-1]
    window._on_link(QUrl(f"passage:{result.source.id}/{last.part}/{last.block}/{last.start}"))
    _wait(qapp, 0.3)
    assert window.pages.currentWidget() is window.browser and not window.search.found.isHidden()
    y = window.browser.cursorRect(window._cursor(last)).top()
    assert 0 <= y < window.browser.viewport().height()
    assert len(window.browser.extraSelections()) == len(result.places)
    window.search.ask()          # ← Résultats
    assert window.pages.currentWidget() is window.results
    window.search.search("")     # champ vidé : l'aide, sans surlignage
    assert window.pages.currentWidget() is window.browser
    assert window.browser.extraSelections() == []


def test_aide_faute_de_frappe(qapp, help_window):
    help_window.search.search("integrlae")
    assert "Aucune rubrique de l'aide" in help_window.results.toPlainText()
    help_window._on_link(QUrl("chercher:int%C3%A9grale"))
    assert "rubriques de l'aide" in help_window.results.toPlainText()
