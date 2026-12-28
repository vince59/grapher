"""Fenêtres « Lettres grecques » et « Symboles » : cliquer sur un signe l'insère dans l'éditeur."""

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
from grapher.symboles import SYMBOLES

LOWER, UPPER, NAME, SHORTCUT, MEANING = range(5)
SIGN, WORDS = range(2)   # fenêtre « Symboles » ; les colonnes suivantes sont les mêmes


class InsertWindow(QWidget):
    """Tableau de signes à insérer : ``insert`` reçoit le texte de la case cliquée."""

    TITLE = PLACEHOLDER = INTRO = ""
    HEADERS: list[str] = []

    def __init__(self, insert: Callable[[str], None], parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle(f"{self.TITLE} — Grapher")
        self.resize(920, 680)
        self.insert = insert

        self.search = QLineEdit()
        self.search.setPlaceholderText(self.PLACEHOLDER)
        self.search.textChanged.connect(self._filter)

        intro = QLabel(self.INTRO)
        intro.setWordWrap(True)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setWordWrap(True)
        self.table.cellClicked.connect(self._on_click)

        self.haystacks: list[str] = []   # par ligne : où la recherche regarde
        self._fill()

        # Largeur fixée d'après le contenu (+ marge) : pas de « gam… » tronqué.
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        header = self.table.horizontalHeader()
        for column in range(MEANING):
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

    def _fill(self) -> None:
        raise NotImplementedError

    def _insertion(self, row: int, column: int) -> tuple[str, str] | None:
        """(texte à insérer, nom du signe) pour la case cliquée, None si elle n'insère rien."""
        raise NotImplementedError

    def _add_row(self, items: list[QTableWidgetItem], haystack: str) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        for column, item in enumerate(items):
            self.table.setItem(row, column, item)
        self.haystacks.append(normalize(haystack))

    @staticmethod
    def _item(text: str, font: QFont, tip: str) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFont(font)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item.setToolTip(tip)
        return item

    @staticmethod
    def _code(text: str) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFont(QFont("Consolas", 10))
        return item

    def _on_click(self, row: int, column: int) -> None:
        if (found := self._insertion(row, column)) is not None:
            text, name = found
            self.insert(text)
            self.status.setText(f"« {text} » ({name}) inséré dans l'éditeur.")

    def _filter(self, query: str) -> None:
        words = normalize(query).split()
        for row, haystack in enumerate(self.haystacks):
            self.table.setRowHidden(row, not all(w in haystack for w in words))


class GreekWindow(InsertWindow):
    TITLE = "Lettres grecques"
    PLACEHOLDER = "Rechercher : nom (lambda), sens (onde, angle, fréquence)…"
    INTRO = ("Cliquez sur une minuscule ou une majuscule pour l'insérer dans l'éditeur. "
             "Au clavier : tapez le raccourci (ex. <b>\\lambda</b>) puis espace.")
    HEADERS = ["Minuscule", "Majuscule", "Nom", "Raccourci", "Signification usuelle"]

    def _fill(self) -> None:
        letter_font = QFont("Cambria Math", 18)
        for letter in GREEK:
            lower = self._item(letter.lower, letter_font, f"Insérer {letter.lower}")
            if letter.latin_upper:
                tip = (f"{letter.upper} s'écrit comme la lettre latine {letter.latin_upper} : "
                       f"c'est {letter.latin_upper} qui est inséré")
            else:
                tip = f"Insérer {letter.upper}"
            if letter.lower == "π":
                lower.setToolTip("π est prédéfini (≈ 3,14159), comme pi")
            self._add_row([lower, self._item(letter.upper, letter_font, tip),
                           QTableWidgetItem(letter.name),
                           self._code(f"\\{letter.key}   \\{letter.key.capitalize()}"),
                           QTableWidgetItem(letter.meaning)],
                          f"{letter.key} {letter.name} {letter.meaning}")

    def _insertion(self, row: int, column: int) -> tuple[str, str] | None:
        letter = GREEK[row]
        if column == LOWER:
            return letter.lower, letter.name
        if column == UPPER:
            return upper_text(letter), letter.name
        return None


class SymbolWindow(InsertWindow):
    TITLE = "Symboles"
    PLACEHOLDER = "Rechercher : nom (union, réels), sens (commun, sans exception)…"
    INTRO = ("Ces symboles s'utilisent dans <b>écris(…)</b>, qui montre une formule sans la "
             "calculer. Cliquez sur un symbole, ou sur les mots qui le remplacent, pour "
             "l'insérer. Au clavier : tapez le raccourci (ex. <b>\\dans</b>) puis espace.")
    HEADERS = ["Symbole", "Mots", "Se lit", "Raccourci", "Signification"]

    def _fill(self) -> None:
        sign_font = QFont("Cambria Math", 18)
        for symbol in SYMBOLES:
            words = self._code(symbol.phrases[0])
            words.setToolTip(f"Insérer « {symbol.phrases[0]} »")
            self._add_row([self._item(symbol.sign, sign_font, f"Insérer {symbol.sign}"), words,
                           QTableWidgetItem(symbol.spoken), self._code(f"\\{symbol.key}"),
                           QTableWidgetItem(symbol.meaning)],
                          f"{' '.join(symbol.phrases)} {symbol.spoken} {symbol.meaning}")

    def _insertion(self, row: int, column: int) -> tuple[str, str] | None:
        symbol = SYMBOLES[row]
        if column == SIGN:
            return symbol.sign, symbol.spoken
        if column == WORDS:   # des espaces autour : « x dans  »
            return f" {symbol.phrases[0]} ", symbol.spoken
        return None
