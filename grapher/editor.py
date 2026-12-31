"""Éditeur de texte : coloration syntaxique, numéros de ligne, lignes en erreur."""

from __future__ import annotations

import re
from typing import Callable

from PySide6.QtCore import QEvent, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QPainter,
    QSyntaxHighlighter,
    QTextBlock,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtWidgets import (
    QPlainTextDocumentLayout,
    QPlainTextEdit,
    QTextEdit,
    QToolTip,
    QWidget,
)

from grapher.document import (
    DISPLAY,
    ANIMATION_LINE,
    FORMAT_LINE,
    PROPERTY,
    HEADER,
    LETTERS,
    PLACE,
    TRACE,
    VARDEF,
    WRITE,
    comment_start,
    normalize,
    resolve_color,
)
from grapher.expression import CONSTANTS, FUNCTIONS, SPECIAL_FUNCTIONS, VARIABLES
from grapher.bases import BASE_FUNCTIONS
from grapher.units import UNIT_FUNCTIONS, unit_spans
from grapher.greek import SHORTCUTS
from grapher.mathview import MathFormula
from grapher.symboles import MOTS, RACCOURCIS

_TOKEN = re.compile(r"(?P<num>\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+)|(?P<id>[^\W\d]\w*'*)")
_BRACE_PROPERTY = re.compile(   # dans trace : « {clé: valeur, légende: "texte, libre"} »
    r'[{,]\s*(?P<key>[^\W\d]\w*)(?P<colon>\s*:)\s*(?P<value>"[^"]*"?|«[^»]*»?|[^,}]*)'
)
_QUOTED = re.compile(r'"[^"]*"?|«[^»]*»?')   # texte entre guillemets
_GREEK_SHORTCUT = re.compile(r"\\([A-Za-z]+)$")   # « \lambda » juste avant le curseur
_WORD = re.compile(r"[^\W\d]\w*'*")   # nom éventuellement suivi de primes : f, f', f''


# Style de chaque catégorie : (couleur, gras, italique). Partagé par l'éditeur
# et par l'aide, pour que les exemples aient la même coloration.
STYLES: dict[str, tuple[str, bool, bool]] = {
    "function": ("#0033b3", True, False),    # sin, cos, sqrt…
    "constant": ("#871094", True, False),    # pi, e
    "number": ("#b35c00", False, False),     # 2, 3.14, 1e-3
    "variable": ("#c41a16", False, True),    # x, y
    "user": ("#00897b", True, False),        # vos fonctions : f dans f(x) = … et h(x) = f(x)
    "uservar": ("#6a3fb5", False, False),    # vos variables : a dans a = 2 et f(x) = a x
    "property": ("#067d17", False, False),   # couleur:, épaisseur:…
    "keyword": ("#c2185b", True, False),     # trace, place
    "string": ("#8b4513", False, False),     # texte libre : légende: "compteur de vitesse"
    "unit": ("#00796b", False, True),        # km, mL… dans convertir(3.5, km, m)
    "comment": ("#8c8c8c", False, True),
}
# Fond coloré, en plus : les variables ressortent comme des étiquettes.
BACKGROUNDS: dict[str, str] = {"uservar": "#efe6ff"}


def classify_line(
    text: str,
    user_functions: set[str] = frozenset(),
    user_variables: set[str] = frozenset(),
) -> list[tuple[int, int, str]]:
    """Découpe une ligne en zones colorées : (début, longueur, catégorie).

    La catégorie est une clé de STYLES, ou « swatch:#rrggbb » pour la valeur
    d'une propriété couleur (surlignée dans sa propre teinte).
    """
    spans: list[tuple[int, int, str]] = []
    cut = comment_start(text)
    if cut is not None:
        spans.append((cut, len(text) - cut, "comment"))
        text = text[:cut]

    if prop := PROPERTY.match(text):
        spans.append((prop.start(1), prop.end(1) - prop.start(1) + 1, "property"))
        value = prop.group(2)
        if color := resolve_color(value):
            start = prop.start(2) + len(value) - len(value.lstrip())
            spans.append((start, len(value.strip()), f"swatch:{color}"))
        return spans

    def tokens(part: str, offset: int) -> None:
        # Noms d'unités dans convertir(…) / tableau(…) : « m » y est le mètre.
        units = unit_spans(part)
        for start, length in units:
            spans.append((offset + start, length, "unit"))
        for match in _TOKEN.finditer(part):
            if any(start <= match.start() < start + length for start, length in units):
                continue
            if match.lastgroup == "num":
                kind = "number"
            else:
                word = match.group().rstrip("'")   # f' est colorée comme f
                kind = ("function" if word in FUNCTIONS or word in SPECIAL_FUNCTIONS
                        or word in UNIT_FUNCTIONS or word in BASE_FUNCTIONS else
                        "user" if word in user_functions else
                        "uservar" if word in user_variables else
                        "constant" if word in CONSTANTS else
                        "variable" if word in VARIABLES else
                        "keyword" if word == "format" else None)
            if kind:
                spans.append((offset + match.start(), len(match.group()), kind))

    def brace_properties(part: str, offset: int) -> None:
        """Propriétés entre accolades : « {couleur: rouge, épaisseur: 2} »."""
        for prop in _BRACE_PROPERTY.finditer(part):
            spans.append((offset + prop.start("key"), prop.end("colon") - prop.start("key"),
                          "property"))
            value = prop.group("value").strip()
            if value[:1] in ('"', "«"):   # texte entre guillemets : une seule couleur
                spans.append((offset + prop.start("value"), len(value), "string"))
            elif normalize(prop.group("key")) in ("couleur", "color") and (color := resolve_color(value)):
                spans.append((offset + prop.start("value"), len(value), f"swatch:{color}"))

    if fmt := FORMAT_LINE.match(text) or ANIMATION_LINE.match(text):
        spans.append((fmt.start(1), len(fmt.group(1)), "keyword"))
        tokens(fmt.group(2), fmt.start(2))
        brace_properties("{" + fmt.group(2), fmt.start(2) - 1)
        return spans

    if display := DISPLAY.match(text) or WRITE.match(text):
        spans.append((display.start(1), len(display.group(1)), "keyword"))
        group = "content" if display.re is WRITE else 2
        content, start = display.group(group), display.start(group)
        tokens(content, start)
        if "{" in content:   # format(a {décimales: 2})
            brace_properties(content, start)
        if display.re is WRITE:   # écris(pour tout x dans R, …)
            for word in MOTS.finditer(content):
                spans.append((start + word.start(), len(word.group()), "keyword"))
        for quoted in _QUOTED.finditer(content):   # les textes, d'une seule couleur
            spans.append((start + quoted.start(), len(quoted.group()), "string"))
        return spans

    if letters := LETTERS.match(text):   # lettres a, b
        spans.append((letters.start(1), len(letters.group(1)), "keyword"))
        for name in _WORD.finditer(letters.group(2)):
            spans.append((letters.start(2) + name.start(), len(name.group()), "uservar"))
        return spans

    if trace := TRACE.match(text) or PLACE.match(text):
        spans.append((trace.start(1), len(trace.group(1)), "keyword"))
        tokens(trace.group(2), trace.start(2))
        brace_properties(trace.group(2), trace.start(2))
        return spans

    offset = 0
    # Le nom défini prend la même couleur que partout ailleurs : fonction ou variable.
    if header := HEADER.match(text):
        spans.append((header.start(1), len(header.group(1)), "user"))
        tokens(header.group(2), header.start(2))
        offset = header.start(3)
    elif vardef := VARDEF.match(text):
        spans.append((vardef.start(1), len(vardef.group(1)), "uservar"))
        offset = vardef.start(2)
    tokens(text[offset:], offset)
    return spans


def _char_format(kind: str) -> QTextCharFormat:
    fmt = QTextCharFormat()
    if kind.startswith("swatch:"):
        tint = QColor(kind.removeprefix("swatch:"))
        tint.setAlpha(90)
        fmt.setBackground(tint)
        return fmt
    color, bold, italic = STYLES[kind]
    fmt.setForeground(QColor(color))
    if bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    fmt.setFontItalic(italic)
    if kind in BACKGROUNDS:
        fmt.setBackground(QColor(BACKGROUNDS[kind]))
    return fmt


class Highlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.user_functions: set[str] = set()
        self.user_variables: set[str] = set()

    def set_user_names(self, functions: set[str], variables: set[str]) -> None:
        """Noms définis par l'utilisateur ; recolore seulement s'ils ont changé."""
        if set(functions) != self.user_functions or set(variables) != self.user_variables:
            self.user_functions, self.user_variables = set(functions), set(variables)
            self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        for start, length, kind in classify_line(text, self.user_functions, self.user_variables):
            self.setFormat(start, length, _char_format(kind))


class LineNumberArea(QWidget):
    """Marge de gauche affichant les numéros de ligne (dessinée par l'éditeur)."""

    def __init__(self, editor: Editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self.editor.line_number_width(), 0)

    def paintEvent(self, event) -> None:
        self.editor.paint_line_numbers(event)


class _LineLayout(QPlainTextDocumentLayout):
    """Des lignes de hauteurs différentes : une formule dessinée est plus haute que son code."""

    def __init__(self, document: QTextDocument):
        super().__init__(document)
        self.height_of: Callable[[QTextBlock], float] = lambda block: 0.0

    def blockBoundingRect(self, block: QTextBlock) -> QRectF:
        rect = super().blockBoundingRect(block)
        if height := self.height_of(block):
            if not block.next().isValid():
                height += self.document().documentMargin()
            rect.setHeight(max(rect.height(), height))
        return rect


class Editor(QPlainTextEdit):
    INDENT = "    "
    FORMULA_GAP = 6   # espace vertical autour d'une formule dessinée

    def __init__(self, parent=None):
        super().__init__(parent)
        document = QTextDocument(self)
        layout = _LineLayout(document)
        document.setDocumentLayout(layout)
        self.setDocument(document)
        # Formules dessinées à la place du code, sauf sur la ligne où l'on écrit :
        # texte de la ligne -> [(numéro, formule, commentaire)].
        self._formulas: dict[str, list[tuple[int, MathFormula, str]]] = {}
        self._open = (0, 0)      # première et dernière lignes montrées en code
        self._pressed = False    # bouton de la souris enfoncé : les lignes ne bougent pas
        layout.height_of = self._formula_height
        self.cursorPositionChanged.connect(self._follow_cursor)
        self.selectionChanged.connect(self._follow_cursor)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(11)
        self.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.highlighter = Highlighter(self.document())

        self._error_lines: set[int] = set()
        self._numbers = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_margin)
        self.updateRequest.connect(self._scroll_numbers)
        self.cursorPositionChanged.connect(self._numbers.update)
        self._update_margin()

        # Infobulle au survol d'un nom : la fenêtre fournit la formule calculée.
        self.describe: Callable[[str], str | None] = lambda word: None
        # Ctrl+clic sur un mot : la fenêtre ouvre sa fiche (renvoie False s'il n'y en a pas).
        self.open_word: Callable[[str | None], bool] = lambda word: False

        # Résultats de affiche(…) : {numéro de ligne: texte}, dessinés au bout de la ligne.
        self.annotations: dict[int, str] = {}
        # Les mêmes, en morceaux (texte, couleur ou None) : nombres colorés par format.
        self.annotation_parts: dict[int, list[tuple[str, str | None]]] = {}

    # --- formules à la place du code -----------------------------------------

    def set_formulas(self, formulas: dict[int, tuple[MathFormula, str]]) -> None:
        """``formulas`` : numéro de ligne (à partir de 0) -> (formule, commentaire). Chacune
        remplace le code de sa ligne, tant que le curseur n'y est pas et que son texte reste
        le même (en cours de frappe, la ligne redevient du code)."""
        self._formulas = {}
        for number, (formula, comment) in formulas.items():
            text = self.document().findBlockByNumber(number).text()
            self._formulas.setdefault(text, []).append((number, formula, comment))
        self._relayout()

    def formula_at(self, block: QTextBlock) -> tuple[MathFormula, str] | None:
        """La formule dessinée sur cette ligne, None si elle montre son code."""
        number = block.blockNumber()
        if not self._formulas or self._open[0] <= number <= self._open[1]:
            return None
        found = self._formulas.get(block.text())
        if not found:
            return None
        # Une ligne ajoutée au-dessus décale les numéros : le texte suffit alors.
        _, formula, comment = next((f for f in found if f[0] == number), found[0])
        return formula, comment

    def _formula_height(self, block: QTextBlock) -> float:
        found = self.formula_at(block)
        return found[0].sizeHint().height() + self.FORMULA_GAP if found else 0.0

    def _follow_cursor(self) -> None:
        """Le code des lignes sélectionnées (ou de celle du curseur) ; le reste en formules."""
        if self._pressed:
            return
        cursor, document = self.textCursor(), self.document()
        lines = (document.findBlock(cursor.selectionStart()).blockNumber(),
                 document.findBlock(cursor.selectionEnd()).blockNumber())
        if lines != self._open:
            self._open = lines
            if self._formulas:
                self._relayout()

    def _relayout(self) -> None:
        self.document().documentLayout().requestUpdate()
        self.viewport().update()
        self._numbers.update()

    def _paint_formulas(self, event) -> None:
        painter = QPainter(self.viewport())
        cursor = self.textCursor()
        margin = self.document().documentMargin()
        block = self.firstVisibleBlock()
        while block.isValid():
            box = self.blockBoundingGeometry(block).translated(self.contentOffset())
            if box.top() > event.rect().bottom():
                break
            if found := self.formula_at(block):
                formula, comment = found
                size = formula.sizeHint()
                height = size.height() + self.FORMULA_GAP
                line = QRectF(0, box.top(), self.viewport().width(), height)
                selected = (cursor.hasSelection()
                            and cursor.selectionStart() < block.position() + block.length()
                            and cursor.selectionEnd() > block.position())
                painter.fillRect(line, QColor("#cfe3f7") if selected
                                 else self.palette().base().color())
                painter.save()
                painter.translate(box.left() + margin, box.top() + self.FORMULA_GAP / 2)
                formula.draw(painter, max(1.0, line.width() - 2 * margin), size.height())
                painter.restore()
                if comment:
                    painter.setPen(QColor("#57606a"))
                    line.setLeft(box.left() + margin + size.width() + 14)
                    painter.drawText(line, Qt.AlignmentFlag.AlignVCenter, comment)
            block = block.next()
        painter.end()

    # --- résultats de affiche(…) ---------------------------------------------

    def set_annotations(self, outputs: list[tuple[int, str]],
                        parts: dict[int, list[tuple[str, str | None]]] | None = None) -> None:
        annotations = dict(outputs)
        parts = parts or {}
        if annotations != self.annotations or parts != self.annotation_parts:
            self.annotations, self.annotation_parts = annotations, dict(parts)
            self.viewport().update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._formulas:
            self._paint_formulas(event)
        if not self.annotations:
            return
        painter = QPainter(self.viewport())
        font = self.font()
        font.setItalic(True)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        right_edge = self.viewport().width() - 6
        block = self.firstVisibleBlock()
        while block.isValid():
            top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
            if top > event.rect().bottom():
                break
            text = self.annotations.get(block.blockNumber() + 1)
            if text and block.isVisible():
                end = QTextCursor(block)
                end.movePosition(QTextCursor.MoveOperation.EndOfBlock)
                rect = self.cursorRect(end)
                if found := self.formula_at(block):   # au bout de la formule, à mi-hauteur
                    formula, comment = found
                    right = self.contentOffset().x() + self.document().documentMargin() \
                        + formula.sizeHint().width()
                    if comment:
                        right += 14 + self.fontMetrics().horizontalAdvance(comment)
                    middle = top + (formula.sizeHint().height() + self.FORMULA_GAP) / 2
                    rect = QRect(round(right), round(middle - rect.height() / 2),
                                 1, rect.height())
                # Le résultat ne cache jamais le code : s'il ne tient pas après la ligne,
                # un « ⟶ … » le signale (texte complet dans le panneau Résultats).
                left = rect.right() + 20
                number = block.blockNumber() + 1
                parts = self.annotation_parts.get(number, [(text, None)])
                if "\n" in text:   # tableau(…) : la ligne des égalités (tableau dans Résultats)
                    parts = [(text.rsplit("\n", 1)[1], None)]
                full = [("⟶  ", None), *parts]
                for pieces in (full, [("⟶ …", None)]):
                    label = "".join(piece for piece, _ in pieces)
                    width = metrics.horizontalAdvance(label) + 12
                    if left + width <= right_edge:
                        box = QRect(left, rect.top(), width, rect.height())
                        painter.fillRect(box, QColor(238, 243, 247))
                        x = box.left() + 6
                        for piece, color in pieces:   # chaque morceau dans sa couleur
                            painter.setPen(QColor(color or "#4a5d70"))
                            piece_box = QRect(x, box.top(), width, box.height())
                            painter.drawText(piece_box, Qt.AlignmentFlag.AlignVCenter, piece)
                            x += metrics.horizontalAdvance(piece)
                        break
            block = block.next()
        painter.end()

    # --- infobulle --------------------------------------------------------

    def word_at(self, cursor: QTextCursor) -> str | None:
        """Nom (avec ses primes) sous le curseur : « f' » dans « h(x) = f'(x) »."""
        text, column = cursor.block().text(), cursor.positionInBlock()
        for match in _WORD.finditer(text):
            if match.start() <= column <= match.end():
                return match.group()
        return None

    def mousePressEvent(self, event) -> None:
        self._pressed = True   # les lignes ne bougent pas sous la souris
        super().mousePressEvent(event)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self._pressed = False

    def mouseReleaseEvent(self, event) -> None:
        # Sur une formule, la colonne du code caché ne veut rien dire : pas de mot.
        clicked = self.cursorForPosition(event.position().toPoint())
        word = None if self.formula_at(clicked.block()) else self.word_at(clicked)
        self._pressed = False
        self._follow_cursor()
        if (event.button() == Qt.MouseButton.LeftButton
                and event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            if self.open_word(word):
                event.accept()
                return
        super().mouseReleaseEvent(event)

    def viewportEvent(self, event) -> bool:
        # Les infobulles du texte arrivent par la zone d'affichage (viewport).
        if event.type() == QEvent.Type.ToolTip:
            hovered = self.cursorForPosition(event.pos())
            word = None if self.formula_at(hovered.block()) else self.word_at(hovered)
            tip = self.describe(word) if word else None
            if tip:
                QToolTip.showText(event.globalPos(), tip, self.viewport())
            else:
                QToolTip.hideText()
            return True
        return super().viewportEvent(event)

    # --- numéros de ligne -------------------------------------------------

    def line_number_width(self) -> int:
        digits = max(2, len(str(self.blockCount())))
        return 12 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_margin(self, *_) -> None:
        self.setViewportMargins(self.line_number_width(), 0, 0, 0)

    def _scroll_numbers(self, rect, dy) -> None:
        if dy:
            self._numbers.scroll(0, dy)
        else:
            self._numbers.update(0, rect.y(), self._numbers.width(), rect.height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        area = self.contentsRect()
        self._numbers.setGeometry(QRect(area.left(), area.top(),
                                        self.line_number_width(), area.height()))

    def paint_line_numbers(self, event) -> None:
        painter = QPainter(self._numbers)
        painter.fillRect(event.rect(), QColor("#f3f3f3"))
        current = self.textCursor().blockNumber()
        width = self._numbers.width() - 6
        height = self.fontMetrics().height()

        block = self.firstVisibleBlock()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        while block.isValid() and top <= event.rect().bottom():
            bottom = top + round(self.blockBoundingRect(block).height())
            if block.isVisible() and bottom >= event.rect().top():
                number = block.blockNumber()
                font = painter.font()
                font.setBold(number == current)
                painter.setFont(font)
                painter.setPen(QColor("#c00000") if number + 1 in self._error_lines
                               else QColor("#202020") if number == current
                               else QColor("#9a9a9a"))
                line = round(self._formula_height(block)) or height
                painter.drawText(0, top, width, line,
                                 Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                                 str(number + 1))
            block = block.next()
            top = bottom

    # --- erreurs ----------------------------------------------------------

    def mark_errors(self, lines: list[int],
                    spans: list[tuple[int, int, int]] = ()) -> None:
        """Surligne en rouge pâle les lignes en erreur (numérotées à partir de 1) et
        souligne d'une vague rouge la partie fautive : (ligne, début, fin) en colonnes."""
        self._error_lines = set(lines)
        self._numbers.update()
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
        for number, start, end in spans:
            block = self.document().findBlockByNumber(number - 1)
            if not block.isValid():
                continue
            end = min(end, len(block.text()))
            if end <= start:
                continue
            cursor = QTextCursor(block)
            cursor.setPosition(block.position() + start)
            cursor.setPosition(block.position() + end, QTextCursor.MoveMode.KeepAnchor)
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor("#f7b6b6"))
            sel.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
            sel.format.setUnderlineColor(QColor("#d00000"))
            sel.cursor = cursor
            selections.append(sel)
        self.setExtraSelections(selections)

    def expand_greek_shortcut(self) -> bool:
        """Remplace « \\lambda » juste avant le curseur par « λ ». Vrai si remplacé."""
        cursor = self.textCursor()
        before = cursor.block().text()[: cursor.positionInBlock()]
        match = _GREEK_SHORTCUT.search(before)
        letter = match and (SHORTCUTS | RACCOURCIS).get(match.group(1))   # \lambda, \dans
        if not letter:
            return False
        cursor.movePosition(QTextCursor.MoveOperation.Left,
                            QTextCursor.MoveMode.KeepAnchor, len(match.group(0)))
        cursor.insertText(letter)
        self.setTextCursor(cursor)
        return True

    def keyPressEvent(self, event) -> None:
        # « \lambda » suivi d'une espace, d'une ponctuation, de Tab ou d'Entrée
        # devient « λ » ; le caractère tapé est ensuite inséré normalement
        # (sauf Tab, qui sert seulement à valider le raccourci).
        typed = event.text()
        validating_key = event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter)
        separator = typed.isprintable() and typed and not typed.isalnum() and typed != "\\"
        if validating_key or separator:
            if self.expand_greek_shortcut() and event.key() == Qt.Key.Key_Tab:
                return

        # Tab insère des espaces ; Entrée garde l'indentation de la ligne.
        if event.key() == Qt.Key.Key_Tab:
            self.insertPlainText(self.INDENT)
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            line = self.textCursor().block().text()
            indent = line[: len(line) - len(line.lstrip())]
            super().keyPressEvent(event)
            self.insertPlainText(indent)
            return
        super().keyPressEvent(event)
