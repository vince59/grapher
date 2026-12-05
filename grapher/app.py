"""Fenêtre principale : éditeur à gauche, tracés 2D / 3D à droite."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt, QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from grapher.document import parse_document
from grapher.editor import Editor
from grapher.plot2d import Plot2D
from grapher.plot3d import Plot3D

FILE_FILTER = "Graphes (*.graph);;Texte (*.txt);;Tous les fichiers (*)"

EXAMPLE = """\
# Une fonction : nom(x) = formule
# puis ses propriétés (facultatives).

f(x) = sin(x)
    couleur: bleu
    épaisseur: 3

g(x) = x^2 / 4 - 2
    couleur: orange
    style: tirets

# Deux variables : surface 3D.
h(x, y) = sin(x) * cos(y)
    palette: viridis
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.resize(1300, 800)
        self.path: Path | None = None

        self.editor = Editor()
        self.errors = QLabel()
        self.errors.setStyleSheet("color: #c00;")
        self.errors.setWordWrap(True)

        left = QWidget()
        layout = QVBoxLayout(left)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor, stretch=1)
        layout.addWidget(self.errors)

        self.plot2d = Plot2D()
        self.plot3d = Plot3D()
        self.tabs = QTabWidget()
        self.tabs.addTab(self.plot2d, "2D")
        self.tabs.addTab(self.plot3d, "3D")

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.tabs)
        splitter.setSizes([420, 880])
        self.setCentralWidget(splitter)

        self._build_menu()

        # Retrace 300 ms après la dernière frappe.
        self._redraw_timer = QTimer(self, singleShot=True, interval=300)
        self._redraw_timer.timeout.connect(self.redraw)
        self.editor.textChanged.connect(self._redraw_timer.start)
        self.editor.document().modificationChanged.connect(self.setWindowModified)

        self._set_text(EXAMPLE, path=None)

    # --- menu et fichiers -------------------------------------------------

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("&Fichier")
        menu.addAction("&Nouveau", QKeySequence.StandardKey.New, self.new_file)
        menu.addAction("&Ouvrir…", QKeySequence.StandardKey.Open, self.open_file)
        menu.addAction("&Enregistrer", QKeySequence.StandardKey.Save, self.save)
        menu.addAction("Enregistrer &sous…", QKeySequence.StandardKey.SaveAs, self.save_as)
        menu.addSeparator()
        menu.addAction("&Quitter", QKeySequence.StandardKey.Quit, self.close)

    def _set_text(self, text: str, path: Path | None) -> None:
        self.path = path
        self.editor.setPlainText(text)
        self.editor.document().setModified(False)
        self.setWindowModified(False)
        self.setWindowTitle(f"{path.name if path else 'Sans titre'}[*] — Grapher")
        self.redraw()

    def _dialog_dir(self) -> str:
        if self.path:
            return str(self.path.parent)
        return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)

    def new_file(self) -> None:
        if self._confirm_discard():
            self._set_text("", path=None)

    def open_file(self) -> None:
        if not self._confirm_discard():
            return
        name, _ = QFileDialog.getOpenFileName(self, "Ouvrir", self._dialog_dir(), FILE_FILTER)
        if name:
            self.load(Path(name))

    def load(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.critical(self, "Ouvrir", f"Impossible de lire {path} :\n{exc}")
            return
        self._set_text(text, path)

    def save(self) -> bool:
        if self.path is None:
            return self.save_as()
        try:
            self.path.write_text(self.editor.toPlainText(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Enregistrer", f"Impossible d'écrire {self.path} :\n{exc}")
            return False
        self.editor.document().setModified(False)
        return True

    def save_as(self) -> bool:
        start = str(self.path) if self.path else str(Path(self._dialog_dir()) / "sans titre.graph")
        name, _ = QFileDialog.getSaveFileName(self, "Enregistrer sous", start, FILE_FILTER)
        if not name:
            return False
        self.path = Path(name)
        self.setWindowTitle(f"{self.path.name}[*] — Grapher")
        return self.save()

    def _confirm_discard(self) -> bool:
        """True si on peut abandonner le texte actuel (enregistré ou non)."""
        if not self.editor.document().isModified():
            return True
        answer = QMessageBox.question(
            self, "Grapher", "Enregistrer les modifications ?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save()
        return answer == QMessageBox.StandardButton.Discard

    def closeEvent(self, event) -> None:
        if self._confirm_discard():
            event.accept()
        else:
            event.ignore()

    # --- tracé ------------------------------------------------------------

    def redraw(self) -> None:
        doc = parse_document(self.editor.toPlainText())

        self.errors.setText("\n".join(f"Ligne {n} : {msg}" for n, msg in doc.errors))
        self.editor.mark_errors([n for n, _ in doc.errors])
        self.editor.highlighter.set_user_functions(doc.names)

        curves, surfaces = doc.curves, doc.surfaces
        self.plot2d.set_functions(curves)
        self.plot3d.set_functions(surfaces)
        self.tabs.setTabText(0, f"2D ({len(curves)})")
        self.tabs.setTabText(1, f"3D ({len(surfaces)})")

        # Bascule seule sur l'onglet qui a du contenu si l'autre est vide.
        if surfaces and not curves:
            self.tabs.setCurrentWidget(self.plot3d)
        elif curves and not surfaces:
            self.tabs.setCurrentWidget(self.plot2d)


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    if len(sys.argv) > 1:
        window.load(Path(sys.argv[1]))
    window.show()
    sys.exit(app.exec())
