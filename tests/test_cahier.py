"""Le document : un cahier, du texte et des cellules de code qui partagent leurs définitions."""

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow
from grapher.cahier import (
    document_blocks, document_text, evaluate_shared, join_cahier, split_cahier,
)

TEXTE = """# Titre

Du texte.

```grapher
f(x) = x
trace(f)
```

Encore du texte, avec un bloc d'un autre langage :

```
pas du grapher
```

```grapher
affiche(1 + 1)
```
"""


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def test_decoupage_et_reecriture():
    blocks = split_cahier(TEXTE)
    assert [kind for kind, _ in blocks] == ["texte", "code", "texte", "code"]
    assert blocks[1][1] == "f(x) = x\ntrace(f)\n"
    assert "pas du grapher" in blocks[2][1]
    assert split_cahier(join_cahier(blocks)) == blocks


def _window(tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "brouillon.graph")
    window.restore_session()
    return window


def test_ancien_fichier_graph_une_seule_cellule():
    assert document_blocks("f(x) = x\ntrace(f)\n") == [("code", "f(x) = x\ntrace(f)\n")]
    assert document_text([("code", "f(x) = x\n")]) == "f(x) = x\n"   # reste du code seul
    assert document_text(split_cahier(TEXTE)) == join_cahier(split_cahier(TEXTE))


def test_definitions_partagees_et_redefinition():
    doc, offset = evaluate_shared(["f(x) = x\ntrace(f)\naffiche(f(2))\n"],
                                  "g(x) = f(x) + 1\naffiche(g(1))\n")
    assert offset == 3
    assert doc.outputs == [(2, "2")]           # seulement les résultats de la cellule
    assert [f.name for f in doc.curves] == []  # trace(f) du dessus n'est pas repris
    # Jupyter : une redéfinition remplace l'ancienne ; g garde l'ancienne f.
    doc, _ = evaluate_shared(["f(x) = x\n", "g(x) = f(x) + 1\n"],
                             "f(x) = 10x\naffiche(f(1), g(1))\n")
    assert doc.outputs == [(2, "10 2")]
    # Une erreur du dessus est signalée avec sa cellule.
    doc, _ = evaluate_shared(["f(x) = \n"], "affiche(f(1))\n")
    assert doc.errors and all(n == 1 for n, _ in doc.errors)


def test_brouillon_blocs_et_reouverture(qapp, tmp_path):
    window = _window(tmp_path)
    notebook = window.notebook
    assert [b.kind for b in notebook.blocks] == ["texte", "code"]   # le document d'accueil
    window._set_text(TEXTE, None)
    code = notebook.insert(len(notebook.blocks), "code")
    code.content.editor.setPlainText("g(x) = f(x) + 1\naffiche(g(1))")
    code.content.evaluate()
    assert code.content.doc.outputs == [(2, "2")]   # f vient de la première cellule
    notebook.move(code, -1)
    assert notebook.blocks.index(code) == len(notebook.blocks) - 2
    assert [c.title.text() for c in notebook.cells()] == ["[1]", "[2]", "[3]"]
    empty = notebook.insert(0, "texte")
    notebook.remove(empty)   # vide : supprimé sans question
    assert empty not in notebook.blocks
    assert window.modified
    window.autosave()
    assert (tmp_path / "brouillon.graph").read_text(encoding="utf-8") == window.text()

    again = _window(tmp_path)
    assert again.text() == window.text()


def test_modifier_une_cellule_recalcule_celles_du_dessous(qapp, tmp_path):
    window = _window(tmp_path)
    window._set_text("```grapher\na = 1\n```\n\n```grapher\naffiche(a + 1)\n```\n", None)
    first, second = window.notebook.cells()
    window.notebook.evaluate_all()
    assert second.doc.outputs == [(1, "2")]
    first.editor.setPlainText("a = 5")
    first.evaluate()
    assert not second.evaluated   # à recalculer en arrivant à l'écran
    window.notebook.evaluate_all()
    assert second.doc.outputs == [(1, "6")]


def test_ajouter_un_exemple_et_agrandir(qapp, tmp_path):
    window = _window(tmp_path)
    window.new_file()
    window.open_example("f(x, t) = sin(x - t)\ntrace(f)\nanimation(f {durée: 2})")
    cell = window.notebook.cells()[0]   # la cellule vide est remplie
    assert len(window.notebook.cells()) == 1 and cell.doc.curves
    view = cell.show_big()
    assert [f.name for f, _ in view.plot2d._curves] == ["f"]
    assert view.animation.isVisibleTo(view)   # l'animation aussi, en grand
    cell.editor.setPlainText("g(x, y) = x*y\ntrace(g)")
    cell.evaluate()
    assert view.plot3d.isVisibleTo(view) and not view.left.isVisibleTo(view)
    view.close()
    assert view not in cell.big_views


def test_copier_une_fiche_dans_un_nouveau_document(qapp, tmp_path):
    from grapher.cours import load_fiches

    window = _window(tmp_path)
    window._set_text("", None)   # document vide : rien à proposer d'enregistrer
    window.show_cours("determinant")
    page = window._cours.live
    page.evaluate_all()
    page.cells[0].editor.setPlainText("A = [5, 0; 0, 2]\naffiche(det(A))")
    window._cours._copy()
    blocks = window.notebook.blocks_value()
    codes = [content for kind, content in blocks if kind == "code"]
    assert codes[0].startswith("A = [5, 0; 0, 2]")   # l'exemple modifié
    assert codes[1:] == load_fiches()["determinant"].examples[1:]
    assert blocks[0][1].startswith("# Le déterminant")
    assert window.path is None
