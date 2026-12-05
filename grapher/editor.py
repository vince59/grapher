"""Éditeur de texte avec coloration syntaxique et marquage des lignes en erreur."""

from __future__ import annotations

import re

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
)
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit

from grapher.document import HEADER, PROPERTY, comment_start, resolve_color
from grapher.expression import CONSTANTS, FUNCTIONS, VARIABLES

_TOKEN = re.compile(r"(?P<num>\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+)|(?P<id>[A-Za-z_]\w*)")


def _fmt(color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setForeground(QColor(color))
    if bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    fmt.setFontItalic(italic)
    return fmt


class Highlighter(QSyntaxHighlighter):
    FORMATS = {
        "function": _fmt("#0033b3", bold=True),    # sin, cos, sqrt…
        "constant": _fmt("#871094", bold=True),    # pi, e
        "number": _fmt("#b35c00"),                 # 2, 3.14, 1e-3
        "variable": _fmt("#c41a16", italic=True),  # x, y
        "name": _fmt("#000000", bold=True),        # f dans f(x) = …
        "user": _fmt("#00897b", bold=True),        # appel à f dans h(x) = f(x) + 1
        "property": _fmt("#067d17"),               # couleur:, épaisseur:…
        "comment": _fmt("#8c8c8c", italic=True),
    }

    def __init__(self, document):
        super().__init__(document)
        self.user_functions: set[str] = set()

    def set_user_functions(self, names: set[str]) -> None:
        if names != self.user_functions:
            self.user_functions = set(names)
            self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        cut = comment_start(text)
        if cut is not None:
            self.setFormat(cut, len(text) - cut, self.FORMATS["comment"])
            text = text[:cut]

        if prop := PROPERTY.match(text):
            self.setFormat(prop.start(1), prop.end(1) - prop.start(1) + 1,
                           self.FORMATS["property"])
            self._color_swatch(prop.group(2), prop.start(2))
            return

        offset = 0
        if header := HEADER.match(text):
            self.setFormat(header.start(1), len(header.group(1)), self.FORMATS["name"])
            self._tokens(header.group(2), header.start(2))
            offset = header.start(3)
        self._tokens(text[offset:], offset)

    def _tokens(self, text: str, offset: int) -> None:
        for match in _TOKEN.finditer(text):
            if match.lastgroup == "num":
                kind = "number"
            else:
                word = match.group()
                kind = ("function" if word in FUNCTIONS else
                        "user" if word in self.user_functions else
                        "constant" if word in CONSTANTS else
                        "variable" if word in VARIABLES else None)
            if kind:
                self.setFormat(offset + match.start(), len(match.group()), self.FORMATS[kind])

    def _color_swatch(self, value: str, offset: int) -> None:
        """Surligne la valeur d'une couleur avec cette couleur."""
        color = resolve_color(value)
        if color is None:
            return
        fmt = QTextCharFormat()
        tint = QColor(color)
        tint.setAlpha(90)
        fmt.setBackground(tint)
        start = offset + len(value) - len(value.lstrip())
        self.setFormat(start, len(value.strip()), fmt)


class Editor(QPlainTextEdit):
    INDENT = "    "

    def __init__(self, parent=None):
        super().__init__(parent)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(11)
        self.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.highlighter = Highlighter(self.document())

    def mark_errors(self, lines: list[int]) -> None:
        """Surligne en rouge pâle les lignes (numérotées à partir de 1)."""
        selections = []
        for number in lines:
            block = self.document().findBlockByNumber(number - 1)
            if not block.isValid():
                continue
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor("#fde2e2"))
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = QTextCursor(block)
            selections.append(sel)
        self.setExtraSelections(selections)

    def keyPressEvent(self, event) -> None:
        # Tab insère des espaces ; Entrée garde l'indentation, et indente
        # automatiquement après une ligne « f(x) = … ».
        if event.key() == Qt.Key.Key_Tab:
            self.insertPlainText(self.INDENT)
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            line = self.textCursor().block().text()
            indent = line[: len(line) - len(line.lstrip())]
            if HEADER.match(line):
                indent += self.INDENT
            super().keyPressEvent(event)
            self.insertPlainText(indent)
            return
        super().keyPressEvent(event)
