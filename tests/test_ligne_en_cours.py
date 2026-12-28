"""Pendant qu'on écrit dans une cellule : le code de la ligne en cours, le reste en formules."""
import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow

CODE = "écris(x^2/3 + 4x + 1 = 7)\nécris(x^2 = 6)   # suite\na = 1/2\ntrace(f)\naffiche(a)\nf(x) = x"


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def editor(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text(f"```grapher\n{CODE}\n```\n", None)
    window.show()
    cell = window.cell
    cell.evaluate()
    cell.start_editing(0)
    cell.editor.window_ = window
    cell.editor.cell_ = cell
    yield cell.editor
    window.close()


def _block(editor, number):
    return editor.document().findBlockByNumber(number)


def _drawn(editor) -> list[int]:
    return [n for n in range(editor.blockCount()) if editor.formula_at(_block(editor, n))]


def _go(editor, number):
    cursor = editor.textCursor()
    cursor.setPosition(_block(editor, number).position())
    editor.setTextCursor(cursor)


def test_seule_la_ligne_du_curseur_est_en_code(editor):
    assert _drawn(editor) == [1, 2, 4, 5]          # trace(…) n'a pas de formule : du code
    assert editor.formula_at(_block(editor, 1))[1] == "suite"
    _go(editor, 1)
    assert _drawn(editor) == [0, 2, 4, 5]
    editor.selectAll()                             # une sélection montre tout son code
    assert _drawn(editor) == []


def test_hauteur_des_lignes_et_de_la_cellule(editor):
    _go(editor, 1)
    fraction = editor.blockBoundingRect(_block(editor, 0)).height()
    assert fraction > 1.5 * editor.blockBoundingRect(_block(editor, 1)).height()
    last = editor.blockBoundingGeometry(_block(editor, editor.blockCount() - 1))
    assert last.translated(editor.contentOffset()).bottom() <= editor.viewport().height() + 1
    assert editor.verticalScrollBar().maximum() == 0   # tout tient, rien à faire défiler
    editor.grab()                                       # se dessine sans erreur


def test_fleches_et_clic(editor):
    QTest.keyClick(editor, Qt.Key.Key_Down)
    assert editor.textCursor().blockNumber() == 1 and _drawn(editor) == [0, 2, 4, 5]
    box = editor.blockBoundingGeometry(_block(editor, 4)).translated(editor.contentOffset())
    point = QPoint(20, round(box.center().y()))
    QTest.mousePress(editor.viewport(), Qt.MouseButton.LeftButton, pos=point)
    assert _drawn(editor) == [0, 2, 4, 5]          # rien ne bouge sous la souris
    QTest.mouseRelease(editor.viewport(), Qt.MouseButton.LeftButton, pos=point)
    assert editor.textCursor().blockNumber() == 4 and _drawn(editor) == [0, 1, 2, 5]


def test_frappe_et_nouvelle_ligne(editor):
    """Une ligne insérée décale les autres : elles restent des formules sans attendre."""
    editor.moveCursor(editor.textCursor().MoveOperation.EndOfBlock)
    QTest.keyClick(editor, Qt.Key.Key_Return)
    QTest.keyClicks(editor, "b = 3")
    assert _drawn(editor) == [0, 2, 3, 5, 6]
    assert editor.toPlainText().split("\n")[1] == "b = 3"   # le texte est bien le code
    editor.undo()
    editor.cell_.evaluate()
    assert editor.cell_.doc.errors == []


def test_ligne_en_erreur_reste_en_code(editor):
    QTest.keyClick(editor, Qt.Key.Key_End)
    editor.insertPlainText("\ng(x) = h(x)")
    editor.cell_.evaluate()
    _go(editor, 0)
    assert [n for n, _ in editor.cell_.doc.errors] == [2]
    assert _drawn(editor) == [2, 3, 5, 6]


def test_sans_notation_mathematique(editor):
    editor.window_.toggle_math(False)
    assert _drawn(editor) == []
    editor.window_.toggle_math(True)
    assert _drawn(editor) == [1, 2, 4, 5]
