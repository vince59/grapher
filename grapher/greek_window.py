"""Fenêtre « Lettres grecques » : cliquer sur une lettre l'insère dans l'éditeur."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from grapher.document import normalize
from grapher.greek import GREEK, upper_text

LOWER, UPPER, NAME, SHORTCUT, MEANING = range(5)


class GreekWindow(QWidget):
    """Tableau des lettres grecques ; ``insert`` reçoit le texte à insérer."""

    def __init__(self, insert: Callable[[str], None], parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle("Lettres grecques — Grapher")
        self.resize(920, 680)
        self.insert = insert

        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher : nom (lambda), sens (onde, angle, fréquence)…")
        self.search.textChanged.connect(self._filter)

        intro = QLabel(
            "Cliquez sur une minuscule ou une majuscule pour l'insérer dans l'éditeur. "
            "Au clavier : tapez le raccourci (ex. <b>\\lambda</b>) puis espace."
        )
        intro.setWordWrap(True)

        self.table = QTableWidget(len(GREEK), 5)
        self.table.setHorizontalHeaderLabels(
            ["Minuscule", "Majuscule", "Nom", "Raccourci", "Signification usuelle"]
        )
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setWordWrap(True)
        self.table.cellClicked.connect(self._on_click)

        letter_font = QFont("Cambria Math", 18)
        for row, letter in enumerate(GREEK):
            lower = self._item(letter.lower, letter_font, f"Insérer {letter.lower}")
            if letter.latin_upper:
                tip = (f"{letter.upper} s'écrit comme la lettre latine {letter.latin_upper} : "
                       f"c'est {letter.latin_upper} qui est inséré")
            else:
                tip = f"Insérer {letter.upper}"
            upper = self._item(letter.upper, letter_font, tip)
            if letter.lower == "π":
                lower.setToolTip("π est prédéfini (≈ 3,14159), comme pi")
            shortcut = QTableWidgetItem(f"\\{letter.key}   \\{letter.key.capitalize()}")
            shortcut.setFont(QFont("Consolas", 10))
            for column, item in ((LOWER, lower), (UPPER, upper),
                                 (NAME, QTableWidgetItem(letter.name)),
                                 (SHORTCUT, shortcut),
                                 (MEANING, QTableWidgetItem(letter.meaning))):
                self.table.setItem(row, column, item)

        # Largeur fixée d'après le contenu (+ marge) : pas de « gam… » tronqué.
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        header = self.table.horizontalHeader()
        for column in (LOWER, UPPER, NAME, SHORTCUT):
            self.table.resizeColumnToContents(column)
            self.table.setColumnWidth(column, self.table.columnWidth(column) + 18)
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(MEANING, QHeaderView.ResizeMode.Stretch)
        self.table.resizeRowsToContents()

        self.status = QLabel()
        self.status.setStyleSheet("color: #067d17; padding: 2px 6px;")

        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.search)
        layout.addWidget(self.table, stretch=1)
        layout.addWidget(self.status)

        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self.close)

    @staticmethod
    def _item(text: str, font: QFont, tip: str) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFont(font)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item.setToolTip(tip)
        return item

    def _on_click(self, row: int, column: int) -> None:
        letter = GREEK[row]
        if column == LOWER:
            text = letter.lower
        elif column == UPPER:
            text = upper_text(letter)
        else:
            return
        self.insert(text)
        self.status.setText(f"« {text} » ({letter.name}) inséré dans l'éditeur.")

    def _filter(self, query: str) -> None:
        words = normalize(query).split()
        for row, letter in enumerate(GREEK):
            haystack = normalize(f"{letter.key} {letter.name} {letter.meaning}")
            self.table.setRowHidden(row, not all(w in haystack for w in words))
