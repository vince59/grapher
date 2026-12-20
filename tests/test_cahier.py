"""Cahiers : du texte et des cellules de code dans un fichier .cahier (du Markdown)."""

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow
from grapher.cahier import join_cahier, split_cahier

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


def test_cahier_brouillon_blocs_et_reouverture(qapp, tmp_path):
    window = _window(tmp_path)
    notebook = window.notebook
    assert [b.kind for b in notebook.blocks] == ["texte", "code"]   # le cahier d'exemple

    notebook.load_text(TEXTE, None)
    code = notebook.insert(len(notebook.blocks), "code")
    code.content.editor.setPlainText("g(x) = 2x\naffiche(g(3))")
    code.content.evaluate()
    assert code.content.doc.outputs == [(2, "6")]
    notebook.move(code, -1)
    assert notebook.blocks.index(code) == len(notebook.blocks) - 2
    empty = notebook.insert(0, "texte")
    notebook.remove(empty)   # vide : supprimé sans question
    assert empty not in notebook.blocks

    notebook.autosave()
    draft = tmp_path / "brouillon.cahier"
    assert draft.is_file() and "g(x) = 2x" in draft.read_text(encoding="utf-8")

    # Au lancement suivant, le brouillon revient.
    again = _window(tmp_path)
    assert again.notebook.text() == notebook.text()


def test_cahier_nomme_et_ctrl_s(qapp, tmp_path):
    window = _window(tmp_path)
    path = tmp_path / "cours.cahier"
    path.write_text(TEXTE, encoding="utf-8")
    assert window.notebook.open_path(path)
    assert window.notebook.path == path
    window.notebook.blocks[1].content.editor.setPlainText("f(x) = 3x\ntrace(f)")
    window.tabs.setCurrentWidget(window.notebook)
    assert window.save()   # Ctrl+S dans l'onglet Cahier enregistre le cahier
    assert "f(x) = 3x" in path.read_text(encoding="utf-8")
    assert window.settings.value("last_cahier") == str(path)


def test_copier_une_fiche_dans_un_cahier(qapp, tmp_path):
    from grapher.cours import load_fiches

    window = _window(tmp_path)
    window.notebook.load_text("", None)   # cahier vide : rien à proposer d'enregistrer
    window.show_cours("determinant")
    page = window._cours.live
    page.evaluate_all()
    page.cells[0].editor.setPlainText("A = [5, 0; 0, 2]\naffiche(det(A))")
    window._cours._copy()
    assert window.tabs.currentWidget() is window.notebook
    blocks = [b.value() for b in window.notebook.blocks]
    codes = [content for kind, content in blocks if kind == "code"]
    assert codes[0].startswith("A = [5, 0; 0, 2]")   # l'exemple modifié
    assert codes[1:] == load_fiches()["determinant"].examples[1:]
    assert blocks[0][1].startswith("# Le déterminant")
    assert window.notebook.path is None
