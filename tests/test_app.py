"""Gestion des fichiers de la fenêtre : sauvegarde auto, brouillon, historique."""

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QFileDialog

from grapher.app import EXAMPLE, MAX_RECENT, MainWindow


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def make_window(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    draft = tmp_path / "appdata" / "brouillon.graph"
    windows = []

    def make():
        window = MainWindow(settings=settings, draft_path=draft)
        windows.append(window)
        return window

    yield make
    for window in windows:
        window.deleteLater()


def _type(window, text):
    """Le document devient une seule cellule contenant ``text`` (à enregistrer)."""
    if len(window.notebook.blocks) != 1:
        window._set_blocks([("code", "")], window.path)
    window.editor.setPlainText(text)


def test_premier_lancement_affiche_l_exemple(make_window):
    window = make_window()
    window.restore_session()
    assert window.path is None
    # Un texte de bienvenue, puis l'exemple dans une cellule.
    assert [kind for kind, _ in window.notebook.blocks_value()] == ["texte", "code"]
    assert window.editor.toPlainText() + "\n" == EXAMPLE


def test_sauvegarde_automatique_du_fichier(make_window, tmp_path):
    file = tmp_path / "a.graph"
    file.write_text("f(x) = x\n", encoding="utf-8")
    window = make_window()
    window.restore_session(file)

    _type(window, "f(x) = 2x\n")
    window.autosave()
    assert file.read_text(encoding="utf-8") == "f(x) = 2x\n"
    assert not window.modified


def test_brouillon_retrouve_au_lancement_suivant(make_window, tmp_path):
    window = make_window()
    window.restore_session()
    _type(window, "g(x) = cos(x)\n")
    window.close()
    assert (tmp_path / "appdata" / "brouillon.graph").is_file()

    again = make_window()
    again.restore_session()
    assert again.path is None
    assert again.text() == "g(x) = cos(x)\n"


def test_dernier_fichier_rouvert(make_window, tmp_path):
    a, b = tmp_path / "a.graph", tmp_path / "b.graph"
    a.write_text("a(x) = 1\n", encoding="utf-8")
    b.write_text("b(x) = 2\n", encoding="utf-8")

    window = make_window()
    window.restore_session(a)
    window.open_path(b)
    window.close()

    again = make_window()
    again.restore_session()
    assert again.path == b
    assert again.text() == "b(x) = 2\n"


def test_dernier_fichier_disparu(make_window, tmp_path):
    gone = tmp_path / "parti.graph"
    gone.write_text("x\n", encoding="utf-8")
    window = make_window()
    window.restore_session(gone)
    window.close()
    gone.unlink()

    again = make_window()
    again.restore_session()
    assert again.path is None
    assert "introuvable" in again.statusBar().currentMessage()


def test_historique(make_window, tmp_path):
    window = make_window()
    window.restore_session()
    window.editor.clear()  # brouillon vide : pas de question en changeant de fichier
    window._set_text("", None)
    files = []
    for i in range(MAX_RECENT + 2):
        f = tmp_path / f"f{i}.graph"
        f.write_text(f"f(x) = {i}\n", encoding="utf-8")
        files.append(f)
        window.open_path(f)
    window.open_path(files[3])  # rouvrir remonte le fichier en tête, sans doublon

    recent = [Path(p) for p in window.recent_files()]
    assert len(recent) == MAX_RECENT
    assert recent[0] == files[3]
    assert recent[1] == files[-1]
    assert len(set(recent)) == MAX_RECENT


def test_historique_d_un_seul_fichier(make_window, tmp_path):
    f = tmp_path / "seul.graph"
    f.write_text("x\n", encoding="utf-8")
    window = make_window()
    window.restore_session(f)
    window.settings.sync()
    assert window.recent_files() == [str(f)]


def test_enregistrer_sous_nomme_le_brouillon(make_window, tmp_path, monkeypatch):
    target = tmp_path / "nomme.graph"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    window = make_window()
    window.restore_session()
    _type(window, "h(x) = x^3\n")
    window.autosave()
    assert (tmp_path / "appdata" / "brouillon.graph").is_file()

    assert window.save_as()
    assert window.path == target
    assert target.read_text(encoding="utf-8") == "h(x) = x^3\n"
    assert not (tmp_path / "appdata" / "brouillon.graph").exists()
    assert window.recent_files()[0] == str(target)
