"""Cahiers : du texte et des cellules de code, chacune avec ses résultats et son dessin.

Deux usages :
- le document de la fenêtre principale (``Notebook``) : un cahier qu'on écrit, enregistré dans
  un fichier .graph. Ses cellules partagent leurs définitions, comme dans Jupyter : une
  cellule voit tout ce qui est défini dans les cellules au-dessus (une redéfinition remplace
  l'ancienne) ;
- une fiche Comprendre (``LivePage``) : son texte, et ses exemples en cellules indépendantes
  qu'on modifie sur place.

Les cellules ne sont calculées qu'en arrivant à l'écran (un calcul peut prendre plusieurs
secondes). La molette fait défiler la page ; Ctrl+molette zoome dans un dessin ; « Agrandir »
ouvre le dessin dans une grande fenêtre.

Fichier : du Markdown, les cellules dans des blocs ```grapher. Un document d'une seule
cellule, sans texte, s'enregistre comme du code seul (les anciens fichiers .graph).
"""

from __future__ import annotations

import re
from math import ceil
from typing import Callable

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QKeySequence,
    QPixmap,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
    QTextListFormat,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTextBrowser,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from grapher.document import HEADER, Document, comment_start, parse_document, strip_comment
from grapher.editor import Editor
from grapher.mathview import MathFormula, ResultsPanel, aligned_widgets, formula_widget

PLOT_HEIGHT = 320
PLOT3D_HEIGHT = 400
CAMERA_DISTANCE = 16
CELL_MATH_SIZE = 18   # taille des formules d'une cellule hors écriture
EDIT_DELAY_MS = 400   # recalcul après la dernière frappe
PRELOAD = 300         # une cellule est calculée quand elle arrive à moins de 300 px de l'écran
CELL_STYLE = ("#cell { background: #f6f8fa; border: 1px solid #d8dee4; border-radius: 6px; }")
CURRENT_STYLE = ("#cell { background: #f6f8fa; border: 1px solid #6e9fd0; border-radius: 6px; }")
# Cahier, hors écriture : ni cadre ni fond (le bord garde sa place : rien ne bouge au clic).
QUIET_STYLE = "#cell { background: transparent; border: 1px solid transparent; }"
BUTTON_STYLE = "QPushButton { padding: 2px 10px; }"
TOOL_STYLE = ("QToolButton { border: none; color: #8c959f; padding: 1px 4px; }"
              "QToolButton:hover { color: #1f3b57; background: #e6ebf0; border-radius: 3px; }")
FORMAT_STYLE = ("QToolButton { border: 1px solid #d8dee4; background: #f6f8fa; padding: 1px 6px;"
                " border-radius: 3px; color: #1f2328; }"
                "QToolButton:hover { background: #e6ebf0; }"
                "QToolButton:checked { background: #dbe7f3; border-color: #6e9fd0; }")
NOTE_STYLE = "color: #8c959f; border: none; font-size: 9pt;"


class _WheelToPage(QObject):
    """La molette fait défiler la page plutôt que zoomer (Ctrl+molette : zoom du dessin)."""

    def __init__(self, scroll: QScrollArea):
        super().__init__(scroll)
        self.scroll = scroll

    def eventFilter(self, obj, event) -> bool:
        if (event.type() == QEvent.Type.Wheel
                and not event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            bar = self.scroll.verticalScrollBar()
            bar.setValue(bar.value() - event.angleDelta().y())
            return True
        return False


# --- fichier : Markdown et blocs ```grapher -----------------------------------------------

def split_cahier(text: str) -> list[tuple[str, str]]:
    """Un cahier (du Markdown) en blocs : ("texte", markdown) et ("code", code) pour chaque
    bloc ```grapher."""
    blocks: list[tuple[str, str]] = []
    lines = text.splitlines()
    buffer: list[str] = []

    def flush() -> None:
        if "\n".join(buffer).strip():
            blocks.append(("texte", "\n".join(buffer).strip("\n")))
        buffer.clear()

    i = 0
    while i < len(lines):
        if lines[i].strip() == "```grapher":
            flush()
            code = []
            i += 1
            while i < len(lines) and lines[i].strip() != "```":
                code.append(lines[i])
                i += 1
            blocks.append(("code", "\n".join(code) + "\n"))
        else:
            buffer.append(lines[i])
        i += 1
    flush()
    return blocks


def join_cahier(blocks: list[tuple[str, str]]) -> str:
    parts = []
    for kind, content in blocks:
        if kind == "texte":
            parts.append(content.strip("\n"))
        else:
            parts.append("```grapher\n" + content.rstrip("\n") + "\n```")
    return "\n\n".join(parts) + "\n"


def document_blocks(text: str) -> list[tuple[str, str]]:
    """Le contenu d'un fichier : un cahier (avec des blocs ```grapher), sinon du code seul (une
    seule cellule, comme les anciens fichiers .graph)."""
    if re.search(r"^\s*```grapher\s*$", text, flags=re.M):
        return split_cahier(text)
    return [("code", text)]


def document_text(blocks: list[tuple[str, str]]) -> str:
    """Le fichier : une seule cellule sans texte reste du code seul (lisible par les anciennes
    versions) ; sinon du Markdown."""
    if len(blocks) == 1 and blocks[0][0] == "code":
        code = blocks[0][1]
        return code if code.endswith("\n") or not code else code + "\n"
    return join_cahier(blocks)


def fiche_as_cahier(body: str, codes: list[str]) -> str:
    """Le texte d'une fiche en cahier ; ``codes`` remplace ses exemples, dans l'ordre (les
    exemples tels que modifiés dans la page)."""
    blocks, codes = split_cahier(body), list(codes)
    blocks = [(kind, codes.pop(0) if kind == "code" and codes else content)
              for kind, content in blocks]
    return join_cahier(blocks)


# --- définitions partagées entre cellules -----------------------------------------------

_DISPLAY = re.compile(r"\s*(?:(?:trace|affiche|print|écris|ecris|animation)\b"
                      r"|(?:place|segment)\s*\((?![\w\s,]*\)\s*=(?!=)))")   # pas place(x) = …
_APOSTROPHE = re.compile(r"\s*['’]")   # 'x = 2 : écris, sur une seule ligne


def _without_displays(lines: list[str]) -> list[str]:
    """Les lignes d'une cellule du dessus, sans ce qu'elle montre (trace, affiche, animation) :
    remplacées par des lignes vides (les numéros de ligne ne bougent pas)."""
    kept, depth, skipping = [], 0, False
    for line in lines:
        code = strip_comment(line)
        if not skipping and _APOSTROPHE.match(code):
            kept.append("")
            continue
        if not skipping and _DISPLAY.match(code):
            skipping, depth = True, 0
        if skipping:
            depth += code.count("(") - code.count(")")
            kept.append("")
            skipping = depth > 0   # trace(… sur plusieurs lignes
        else:
            kept.append(line)
    return kept


def evaluate_shared(previous: list[str], code: str) -> tuple[Document, int]:
    """Calcule ``code`` avec les définitions des cellules du dessus (``previous``, dans
    l'ordre). Rend le document, ramené à la cellule : ses lignes, ses erreurs, ses résultats et
    ses dessins seulement ; et le nombre de lignes du dessus."""
    lines: list[str] = []
    spans: list[tuple[int, int, int]] = []   # (numéro de cellule, première ligne, nombre)
    for number, previous_code in enumerate(previous, 1):
        cell_lines = _without_displays(previous_code.rstrip("\n").split("\n"))
        spans.append((number, len(lines) + 1, len(cell_lines)))
        lines.extend(cell_lines)
    offset = len(lines)
    doc = parse_document("\n".join(lines + [code]), redefine=True)

    def where(line: int) -> str:
        if line > offset:
            return f"ligne {line - offset}"
        for number, first, count in spans:
            if first <= line < first + count:
                return f"cellule {number}, ligne {line - first + 1}"
        return f"ligne {line}"

    mine = lambda line: line > offset   # noqa: E731
    doc.outputs = [(n - offset, text) for n, text in doc.outputs if mine(n)]
    doc.output_parts = {n - offset: v for n, v in doc.output_parts.items() if mine(n)}
    doc.output_latex = {n - offset: v for n, v in doc.output_latex.items() if mine(n)}
    doc.errors = [(n - offset, re.sub(r"\(ligne (\d+)\)",
                                      lambda m: f"({where(int(m.group(1)))})", message))
                  for n, message in doc.errors if mine(n)]
    doc.error_spans = [(n - offset, a, b) for n, a, b in doc.error_spans if mine(n)]
    return doc, offset


# --- morceaux de page --------------------------------------------------------------------

class TextPart(QTextBrowser):
    """Un morceau de texte mis en forme, à sa hauteur exacte (pas de barre de défilement)."""

    def __init__(self, html: str, on_link: Callable[[QUrl], None], parent=None):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.anchorClicked.connect(on_link)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet("background: transparent;")
        font = self.font()
        font.setPointSize(font.pointSize() + 1)
        self.setFont(font)
        self.setHtml(html)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        self.document().setTextWidth(self.viewport().width())
        height = int(self.document().size().height()) + 4
        if height != self.height():
            self.setFixedHeight(height)


class CellEditor(Editor):
    """L'éditeur d'une cellule : il prend la hauteur de son code."""

    focused = Signal()
    left = Signal()   # le curseur quitte la cellule (pas pour un menu ou une autre fenêtre)

    def __init__(self, code: str, parent=None):
        super().__init__(parent)
        self.setPlainText(code.rstrip("\n"))
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.blockCountChanged.connect(self._fit)
        self.textChanged.connect(self._fit)
        self._fit()

    def _fit(self, *_) -> None:
        spacing, lines = self.fontMetrics().lineSpacing(), 0
        block = self.document().firstBlock()
        while block.isValid():
            lines += max(spacing, ceil(self._formula_height(block)))
            block = block.next()
        height = (lines + 2 * int(self.document().documentMargin()) + 2 * self.frameWidth() + 4)
        bar = self.horizontalScrollBar()
        if bar.maximum() > 0:   # une ligne trop longue : la barre horizontale en plus
            height += bar.sizeHint().height()
        if height != self.height():
            self.setFixedHeight(height)

    def _relayout(self) -> None:
        super()._relayout()
        self._fit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self._fit)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self.focused.emit()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        if event.reason() not in (Qt.FocusReason.PopupFocusReason,
                                  Qt.FocusReason.ActiveWindowFocusReason):
            self.left.emit()


def line_formulas(code_lines: list[str], doc: Document) -> dict[int, MathFormula]:
    """Les lignes de code qui se traduisent en notation mathématique : numéro -> formule."""
    from grapher.notation import line_latex, with_result

    functions = doc.odes.keys()
    formulas = _written(code_lines, doc)
    for number, line in enumerate(code_lines):
        statement = strip_comment(line).strip()
        if number in formulas or not statement:
            continue
        latex = line_latex(line, doc.vectors, functions)
        if latex and (definition := HEADER.match(statement)):
            latex = with_result(latex, statement, doc.describe(definition.group(1)),
                                doc.vectors, functions)
        if latex and (formula := formula_widget(latex, CELL_MATH_SIZE)) is not None:
            formulas[number] = formula
    return formulas


def _written(code_lines: list[str], doc: Document) -> dict[int, MathFormula]:
    """Les écris(…) qui se suivent, alignés sur leur signe = : numéro de ligne -> formule.
    Une ligne vide, un commentaire seul ou une autre instruction arrête l'alignement."""
    from grapher.notation import write_parts

    formulas: dict[int, MathFormula] = {}
    group: list[tuple[int, tuple]] = []
    for number, line in enumerate([*code_lines, ""]):
        parts = write_parts(line, doc.vectors, doc.odes.keys())
        if parts is not None:
            group.append((number, parts))
        elif group:
            aligned = aligned_widgets([p for _, p in group], CELL_MATH_SIZE)
            formulas.update((n, w) for (n, _), w in zip(group, aligned) if w is not None)
            group = []
    return formulas


def _comment(line: str) -> str:
    cut = comment_start(line)
    return line[cut:].lstrip("#").strip() if cut is not None else ""


class RenderedCode(QWidget):
    """Le code d'une cellule en notation mathématique, comme au tableau (hors écriture) :
    une formule par ligne ; les commentaires en texte ; ce qui ne se traduit pas (trace,
    propriétés…) en code gris. Un clic repasse au code, le curseur sur la ligne cliquée."""

    def __init__(self, on_click: Callable[[int], None], parent=None):
        super().__init__(parent)
        self.on_click = on_click
        self.key = None
        self.rows: list[tuple[QWidget, int]] = []
        self.setObjectName("rendered")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("#rendered { background: white; border: none; }")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Cliquer pour modifier le code")
        self.lines = QVBoxLayout(self)
        self.lines.setContentsMargins(10, 6, 10, 6)
        self.lines.setSpacing(7)

    def set_code(self, code: str, doc: Document) -> None:
        key = (code, id(doc))
        if key == self.key:
            return
        self.key = key
        while self.lines.count():
            item = self.lines.takeAt(0)
            if item.widget() is not None:
                item.widget().setParent(None)   # retiré tout de suite
                item.widget().deleteLater()
        self.rows = []
        outputs = dict(doc.outputs)
        blank = False
        code_lines = code.rstrip("\n").split("\n")
        formulas = line_formulas(code_lines, doc)
        for number, line in enumerate(code_lines):
            statement = strip_comment(line).strip()
            comment = _comment(line)
            if not statement and not comment:
                if not blank and self.rows:   # une ligne vide : un petit espace
                    self.lines.addSpacing(6)
                blank = True
                continue
            blank = False
            row = QWidget()
            row.setStyleSheet("border: none;")
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(12)
            if statement:
                if (formula := formulas.get(number)) is not None:
                    formula.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
                    layout.addWidget(formula)
                else:
                    raw = QLabel(statement)
                    raw.setStyleSheet("color: #6e7781; font-family: Consolas, monospace;")
                    layout.addWidget(raw)
                # affiche(…) : son résultat au bout de la ligne.
                if (output := outputs.get(number + 1)) is not None:
                    arrow = QLabel("⟶")
                    arrow.setStyleSheet("color: #8c959f;")
                    layout.addWidget(arrow)
                    result = formula_widget(doc.output_latex.get(number + 1), CELL_MATH_SIZE)
                    if result is not None:
                        result.setSizePolicy(QSizePolicy.Policy.Maximum,
                                             QSizePolicy.Policy.Fixed)
                    else:
                        result = QLabel(output)
                        result.setStyleSheet("color: #33475b; font-family: Consolas, monospace;")
                    layout.addWidget(result)
            if comment:
                note = QLabel(comment)
                note.setWordWrap(True)
                note.setStyleSheet("color: #57606a;" + ("" if statement else "font-style: italic;"))
                layout.addWidget(note, 1 if not statement else 0)
            layout.addStretch(1)
            self.lines.addWidget(row)
            self.rows.append((row, number))

    def mousePressEvent(self, event) -> None:
        y = event.position().toPoint().y()
        line = 0
        for row, number in self.rows:
            if row.geometry().top() <= y + self.lines.spacing():
                line = number
        self.on_click(line)


class BigView(QWidget):
    """« Agrandir » : le dessin d'une cellule dans une grande fenêtre, qui suit la cellule."""

    def __init__(self, cell: "Cell"):
        super().__init__(cell.window(), Qt.WindowType.Window)
        self.cell = cell
        self.setWindowTitle("Dessin — Grapher")
        self.resize(1000, 720)
        from grapher.animation import AnimationBar
        from grapher.plot2d import Plot2D
        from grapher.plot3d import Plot3D

        self.plot2d = Plot2D()
        self.animation = AnimationBar()
        self.animation.timeChanged.connect(self.plot2d.set_time)
        left = QWidget()
        column = QVBoxLayout(left)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.plot2d, 1)
        column.addWidget(self.animation)
        self.left = left
        self.plot3d = Plot3D()
        splitter = QSplitter()
        splitter.addWidget(left)
        splitter.addWidget(self.plot3d)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)
        self.update_from(cell.doc)

    def update_from(self, doc: Document | None) -> None:
        if doc is None:
            return
        curves, surfaces = doc.curves, doc.surfaces
        self.plot2d.set_functions(curves)
        self.animation.set_duration(doc.animation_duration)
        self.plot2d.set_time(self.animation.time if doc.animation_duration else 0.0)
        self.plot3d.set_functions(surfaces)
        self.left.setVisible(bool(curves))
        self.animation.setVisible(bool(doc.animation_duration))
        self.plot3d.setVisible(bool(surfaces))

    def closeEvent(self, event) -> None:
        if self in self.cell.big_views:
            self.cell.big_views.remove(self)
        super().closeEvent(event)


class Cell(QWidget):
    """Une cellule : le code, ses erreurs, ses résultats et son dessin.

    ``context`` (cahier) : rend le code des cellules du dessus, dont les définitions sont
    partagées ; None (fiche) : la cellule est indépendante. ``open_in_editor`` : None pour ne
    pas montrer ce bouton."""

    changed = Signal()   # après chaque calcul
    edited = Signal()    # le code vient de changer (avant le calcul)

    def __init__(self, code: str, open_in_editor: Callable[[str], None] | None,
                 wheel: _WheelToPage, parent=None, resettable: bool = True,
                 title: str = "Exemple à modifier : le dessin suit",
                 context: Callable[["Cell"], list[str]] | None = None,
                 open_label: str = "Ouvrir dans l'éditeur"):
        super().__init__(parent)
        self.resettable = resettable   # False (cahier) : le code est le vôtre
        self.original = code
        self.open_in_editor = open_in_editor
        self.context = context
        self.wheel = wheel
        self.math = True   # résultats en notation mathématique
        self.doc: Document | None = None
        self.offset = 0    # lignes des cellules du dessus, dans le calcul partagé
        self.evaluated = False
        self.plot2d = None
        self.animation = None
        self.plot3d = None
        self.big_views: list[BigView] = []

        self.setObjectName("cell")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(CELL_STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(4)

        bar = QHBoxLayout()
        self.title = QLabel(title)
        self.title.setStyleSheet("color: #57606a; border: none;")
        bar.addWidget(self.title)
        bar.addStretch(1)
        self.reset_button = QPushButton("↺ Rétablir")
        self.reset_button.setToolTip("Revenir au code de la fiche")
        self.reset_button.setStyleSheet(BUTTON_STYLE)
        self.reset_button.clicked.connect(self.reset)
        self.reset_button.hide()
        bar.addWidget(self.reset_button)
        if open_in_editor is not None:
            editor_button = QPushButton(open_label)
            editor_button.setStyleSheet(BUTTON_STYLE)
            editor_button.clicked.connect(lambda: self.open_in_editor(self.code()))
            bar.addWidget(editor_button)
        layout.addLayout(bar)

        self.editor = CellEditor(code)
        self.editor.viewport().installEventFilter(wheel)
        layout.addWidget(self.editor)
        # Hors écriture (cahier) : le code en notation mathématique.
        self.render_math = False
        self.rendered = RenderedCode(self.start_editing)
        self.rendered.installEventFilter(wheel)
        self.rendered.hide()
        layout.addWidget(self.rendered)
        self.editor.left.connect(self._on_left)

        self.errors = QLabel()
        self.errors.setStyleSheet("color: #c62828; border: none;")
        self.errors.setWordWrap(True)
        self.errors.hide()
        layout.addWidget(self.errors)

        # Fiche : le code reste affiché, les écris(…) sont donc montrés dessous.
        self.written = QWidget()
        self.written.setObjectName("written")
        self.written.setStyleSheet("#written { background: white; border: none; }")
        self.written.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        written = QVBoxLayout(self.written)
        written.setContentsMargins(8, 4, 8, 4)
        written.setSpacing(2)
        self.written.hide()
        layout.addWidget(self.written)

        self.results = ResultsPanel()
        layout.addWidget(self.results)

        self.graphs = QVBoxLayout()
        self.graphs.setSpacing(4)
        layout.addLayout(self.graphs)

        self.button3d = QPushButton("▶ Voir le dessin en 3D")
        self.button3d.setStyleSheet(BUTTON_STYLE)
        self.button3d.clicked.connect(self._show_3d)
        self.button3d.hide()
        layout.addWidget(self.button3d, 0, Qt.AlignmentFlag.AlignLeft)

        tools = QHBoxLayout()
        self.zoom_hint = QLabel("Ctrl+molette : zoomer dans le dessin")
        self.zoom_hint.setStyleSheet(NOTE_STYLE)
        tools.addWidget(self.zoom_hint)
        tools.addStretch(1)
        self.enlarge = QPushButton("⤢ Agrandir")
        self.enlarge.setToolTip("Le dessin dans une grande fenêtre (animations comprises)")
        self.enlarge.setStyleSheet(BUTTON_STYLE)
        self.enlarge.clicked.connect(self.show_big)
        tools.addWidget(self.enlarge)
        self.tools = QWidget()
        self.tools.setStyleSheet("border: none;")
        self.tools.setLayout(tools)
        tools.setContentsMargins(0, 0, 0, 0)
        self.tools.hide()
        layout.addWidget(self.tools)

        self._timer = QTimer(self, singleShot=True, interval=EDIT_DELAY_MS)
        self._timer.timeout.connect(self.evaluate)
        self.editor.textChanged.connect(self._on_edit)

    def code(self) -> str:
        return self.editor.toPlainText().rstrip("\n") + "\n"

    def reset(self) -> None:
        self.editor.setPlainText(self.original.rstrip("\n"))
        self.evaluate()

    def frame_only_when_editing(self) -> None:
        """Cahier : le cadre n'apparaît que pendant qu'on écrit dans la cellule."""
        self.editor.setFrameShape(QFrame.Shape.NoFrame)
        self.editor.setPlaceholderText("Cellule vide : cliquer pour écrire")
        self.editor._fit()   # la hauteur dépend du cadre
        self.editor.focused.connect(lambda: self.setStyleSheet(CURRENT_STYLE))
        self.editor.left.connect(lambda: self.setStyleSheet(QUIET_STYLE))
        self.setStyleSheet(QUIET_STYLE)

    def _on_edit(self) -> None:
        self.reset_button.setVisible(self.resettable
                                     and self.code().strip() != self.original.strip())
        self.edited.emit()
        self._timer.start()

    # --- calcul et dessin ----------------------------------------------------

    def evaluate(self) -> None:
        from grapher.app import results_text   # import tardif : app importe ce module

        self._timer.stop()
        self.evaluated = True
        if self.context is not None:
            doc, self.offset = evaluate_shared(self.context(self), self.code())
        else:
            doc, self.offset = parse_document(self.code()), 0
        self.doc = doc
        self.editor.highlighter.set_user_names(doc.names, set(doc.constants))
        self.editor.mark_errors([n for n, _ in doc.errors], doc.error_spans)
        self.editor.set_annotations(doc.outputs, doc.output_parts)
        self.errors.setText("\n".join(f"Ligne {n} : {msg}" for n, msg in doc.errors))
        self.errors.setVisible(bool(doc.errors))
        rows = [(n, text, doc.output_latex.get(n)) for n, text in doc.outputs]
        self.results.show_results(results_text(doc), rows, self.math)

        curves, surfaces = doc.curves, doc.surfaces
        if curves:
            self._ensure_2d()
            self.plot2d.set_functions(curves)
            self.animation.set_duration(doc.animation_duration)
            self.plot2d.set_time(self.animation.time if doc.animation_duration else 0.0)
        if self.plot2d is not None:
            self.plot2d.setVisible(bool(curves))
            self.animation.setVisible(bool(curves) and bool(doc.animation_duration))
        if self.plot3d is not None:
            self.plot3d.set_functions(surfaces)
            self.plot3d.setVisible(bool(surfaces))
        self.button3d.setVisible(bool(surfaces) and self.plot3d is None)
        self.tools.setVisible(bool(curves) or bool(surfaces))
        self.zoom_hint.setVisible(bool(curves) or self.plot3d is not None)
        for view in self.big_views:
            view.update_from(doc)
        self.refresh_view()
        self.changed.emit()

    # --- notation mathématique hors écriture ---------------------------------------

    def refresh_view(self) -> None:
        """Le code en notation mathématique quand on n'y écrit pas (et sans erreur : le code
        reste visible, avec ses soulignements) ; sinon le code."""
        show = (self.render_math and self.math and self.doc is not None
                and not self.doc.errors and bool(self.code().strip())
                and not self.editor.hasFocus())
        if show:
            self.rendered.set_code(self.code(), self.doc)
        self.editor.set_formulas(self._editor_formulas())
        self.rendered.setVisible(show)
        self.editor.setVisible(not show)
        # Les résultats sont alors au bout de leur ligne : le panneau ferait doublon.
        self.results.setVisible(not show and bool(self.doc and self.doc.outputs))
        if self.context is None:
            self._show_written()

    def _show_written(self) -> None:
        """Fiche : les formules des écris(…), sous le code ; une ligne vide sépare les groupes."""
        layout = self.written.layout()
        while layout.count():
            if widget := layout.takeAt(0).widget():
                widget.setParent(None)
                widget.deleteLater()
        formulas = {}
        if self.math and self.doc is not None:
            wrong = {number - 1 for number, _ in self.doc.errors}
            formulas = {number: formula for number, formula
                        in _written(self.code().rstrip("\n").split("\n"), self.doc).items()
                        if number not in wrong}
        previous = None
        for number, formula in sorted(formulas.items()):
            if previous is not None and number > previous + 1:
                layout.addSpacing(8)
            formula.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            layout.addWidget(formula)
            previous = number
        self.written.setVisible(bool(formulas))

    def _editor_formulas(self) -> dict[int, tuple[MathFormula, str]]:
        """Pendant qu'on écrit : les autres lignes en formules, sauf celles en erreur."""
        if not (self.render_math and self.math and self.doc is not None):
            return {}
        lines = self.code().rstrip("\n").split("\n")
        wrong = {number - 1 for number, _ in self.doc.errors}
        return {number: (formula, _comment(lines[number]))
                for number, formula in line_formulas(lines, self.doc).items()
                if number not in wrong}

    def _on_left(self) -> None:
        if self._timer.isActive():
            self.evaluate()   # le dernier changement, avant de montrer les formules
        else:
            self.refresh_view()

    def start_editing(self, line: int = 0) -> None:
        self.rendered.hide()
        self.editor.show()
        self.results.setVisible(bool(self.doc and self.doc.outputs))
        block = self.editor.document().findBlockByNumber(line)
        if block.isValid():
            cursor = self.editor.textCursor()
            cursor.setPosition(block.position() + block.length() - 1)
            self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    def _ensure_2d(self) -> None:
        if self.plot2d is not None:
            return
        from grapher.animation import AnimationBar
        from grapher.plot2d import Plot2D

        self.plot2d = Plot2D()
        self.plot2d.setFixedHeight(PLOT_HEIGHT)
        self.plot2d.viewport().installEventFilter(self.wheel)
        self.animation = AnimationBar()
        self.animation.timeChanged.connect(self.plot2d.set_time)
        self.graphs.insertWidget(0, self.plot2d)
        self.graphs.insertWidget(1, self.animation)

    def _show_3d(self) -> None:
        """La vue 3D n'est créée qu'à la demande : un document en compte parfois plusieurs, et
        chacune ouvre un contexte OpenGL."""
        from grapher.plot3d import Plot3D

        self.plot3d = Plot3D()
        self.plot3d.setFixedHeight(PLOT3D_HEIGHT)
        self.plot3d.setCameraPosition(distance=CAMERA_DISTANCE)   # vue plus petite : plus près
        self.plot3d.installEventFilter(self.wheel)
        self.graphs.addWidget(self.plot3d)
        self.button3d.hide()
        if self.doc is not None:
            self.plot3d.set_functions(self.doc.surfaces)
        self.zoom_hint.show()

    def show_big(self) -> BigView:
        view = BigView(self)
        self.big_views.append(view)
        view.show()
        view.raise_()
        return view


# --- fiche Comprendre -----------------------------------------------------------------------

class LivePage(QScrollArea):
    """Une fiche en page vivante : ``parts`` vient de cours.fiche_parts."""

    def __init__(self, parts: list[tuple], on_link: Callable[[QUrl], None],
                 open_in_editor: Callable[[str], None], parent=None,
                 on_copy: Callable[[], None] | None = None):
        super().__init__(parent)
        from grapher.cours import STYLE

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page = QWidget()
        page.setObjectName("page")
        page.setStyleSheet("#page { background: white; }")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 10, 16, 24)
        layout.setSpacing(6)
        wheel = _WheelToPage(self)
        if on_copy is not None:
            row = QHBoxLayout()
            row.addStretch(1)
            copy = QPushButton("Copier dans un nouveau cahier")
            copy.setToolTip("Un nouveau document avec cette fiche (et vos changements dans les "
                            "exemples), pour l'annoter et la garder")
            copy.setStyleSheet(BUTTON_STYLE)
            copy.clicked.connect(on_copy)
            row.addWidget(copy)
            layout.addLayout(row)
        self.cells: list[Cell] = []
        self.widgets: list[TextPart | Cell] = []   # un par morceau, dans l'ordre
        self._target = None      # le passage à garder à l'écran (voir go_to)
        self._places: list = []
        self._moving = False
        for part in parts:
            if part[0] == "html":
                layout.addWidget(TextPart(STYLE + part[1], on_link))
                self.widgets.append(layout.itemAt(layout.count() - 1).widget())
            else:
                cell = Cell(part[1], open_in_editor, wheel, open_label="Ajouter à mon cahier")
                cell.editor.setToolTip("")
                self.cells.append(cell)
                self.widgets.append(cell)
                layout.addWidget(cell)
        layout.addStretch(1)
        self.setWidget(page)
        self.verticalScrollBar().rangeChanged.connect(lambda *_: self._follow_target())
        self.verticalScrollBar().valueChanged.connect(self._on_scrolled)

        self._pending = QTimer(self, singleShot=True, interval=0)
        self._pending.timeout.connect(self._evaluate_visible)
        self.verticalScrollBar().valueChanged.connect(lambda *_: self._pending.start())

    # --- un passage trouvé par la recherche (recherche.Place) -----------------------

    def _editor(self, part: int) -> QTextEdit | QPlainTextEdit:
        widget = self.widgets[part]
        return widget.editor if isinstance(widget, Cell) else widget

    def _cursor(self, place) -> QTextCursor:
        document = self._editor(place.part).document()
        cursor = QTextCursor(document)
        start = document.findBlockByNumber(place.block).position()
        cursor.setPosition(start + place.start)
        cursor.setPosition(start + place.end, QTextCursor.MoveMode.KeepAnchor)
        return cursor

    def highlight(self, places: list, current=None) -> None:
        """Surligne les mots trouvés dans le texte, celui où l'on est plus fort."""
        self._places = places
        by_part: dict[int, list] = {}
        for place in places:
            if not isinstance(self.widgets[place.part], Cell):
                selection = QTextEdit.ExtraSelection()
                selection.cursor = self._cursor(place)
                selection.format.setBackground(QColor("#ffb74d" if place == current
                                                      else "#ffe58a"))
                by_part.setdefault(place.part, []).append(selection)
        for part, selections in by_part.items():
            self.widgets[part].setExtraSelections(selections)

    def go_to(self, place) -> None:
        """Amène ce passage à l'écran. Les exemples au-dessus se calculent ensuite et grandissent :
        la page suit le passage, jusqu'à ce qu'on la fasse défiler ou qu'on y clique."""
        self.highlight(self._places, place)
        for cell in self.cells:   # dans un exemple, le mot est sélectionné
            cursor = cell.editor.textCursor()
            if cursor.hasSelection():
                cursor.clearSelection()
                cell.editor.setTextCursor(cursor)
        if isinstance(self.widgets[place.part], Cell):
            self._editor(place.part).setTextCursor(self._cursor(place))
        focused = QApplication.focusWidget()
        if focused is not None and self.isAncestorOf(focused):
            focused.clearFocus()
        self._target = place
        self._follow_target()
        QTimer.singleShot(0, self, self._follow_target)

    def _follow_target(self) -> None:
        if self._target is None:
            return
        focused = QApplication.focusWidget()
        if focused is not None and self.widget().isAncestorOf(focused):
            self._target = None   # on lit ou on écrit ailleurs dans la page
            return
        editor = self._editor(self._target.part)
        rect = editor.cursorRect(self._cursor(self._target))
        y = editor.viewport().mapTo(self.widget(), rect.topLeft()).y()
        self._moving = True
        self.verticalScrollBar().setValue(y - self.viewport().height() // 3)
        self._moving = False

    def _on_scrolled(self, *_) -> None:
        if not self._moving:
            self._target = None

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._pending.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._pending.start()

    def _evaluate_visible(self) -> None:
        _evaluate_next_visible(self, self.cells, self._pending)

    def evaluate_all(self) -> None:
        """Toutes les cellules (pour les tests)."""
        for cell in self.cells:
            if not cell.evaluated:
                cell.evaluate()


def _evaluate_next_visible(scroll: QScrollArea, cells: list[Cell], timer: QTimer) -> None:
    """Calcule la première cellule pas encore calculée qui est à l'écran (ou presque), puis
    relance ``timer`` pour la suivante : l'écran se met à jour entre deux calculs."""
    top = scroll.verticalScrollBar().value() - PRELOAD
    bottom = top + scroll.viewport().height() + 2 * PRELOAD
    for cell in cells:
        if cell.evaluated:
            continue
        y = cell.mapTo(scroll.widget(), cell.rect().topLeft()).y()
        if y + cell.height() >= top and y <= bottom:
            cell.evaluate()
            timer.start()
            return


# --- le document : un cahier -----------------------------------------------------------------

# Le Markdown n'a pas de couleurs : un morceau coloré s'écrit <span style="color:#c62828">…</span>
# (Qt le relit). Pour l'écrire, chaque morceau coloré est entouré de marques dans une copie du
# texte, avant que Qt la traduise en Markdown ; les marques deviennent ensuite les balises.
_OPEN, _MID, _CLOSE = "\u0001", "\u0002", "\u0003"
TEXT_COLORS = [("Noir", None), ("Rouge", "#c62828"), ("Orange", "#e65100"),
               ("Vert", "#2e7d32"), ("Bleu", "#1565c0"), ("Violet", "#6a1b9a"),
               ("Gris", "#6e7781")]


def _color_of(fmt: QTextCharFormat) -> str | None:
    brush = fmt.foreground()
    if brush.style() == Qt.BrushStyle.NoBrush:
        return None
    name = brush.color().name()
    return None if name == "#000000" else name


def document_markdown(document) -> str:
    """Le texte en Markdown, couleurs comprises."""
    copy = document.clone()
    colored = []   # (début, fin, style) des morceaux colorés
    block = copy.begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            fragment = it.fragment()
            fmt = fragment.charFormat()
            if color := _color_of(fmt):
                style = f"color:{color}"
                if fmt.fontWeight() > QFont.Weight.Normal:
                    style += "; font-weight:bold"
                if fmt.fontItalic():
                    style += "; font-style:italic"
                colored.append((fragment.position(),
                                fragment.position() + fragment.length(), style))
            it += 1
        block = block.next()
    styles = []
    plain = QTextCharFormat()   # les marques, hors de tout gras ou italique
    for start, end, style in reversed(colored):   # de la fin : les positions restent justes
        cursor = QTextCursor(copy)
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        unstyled = QTextCharFormat()   # le gras et l'italique sont dans la balise
        unstyled.setFontWeight(QFont.Weight.Normal)
        unstyled.setFontItalic(False)
        cursor.mergeCharFormat(unstyled)
        cursor.setPosition(end)
        cursor.insertText(_CLOSE, plain)
        cursor.setPosition(start)
        cursor.insertText(_OPEN + str(len(styles)) + _MID, plain)
        styles.append(style)
    text = copy.toMarkdown().strip("\n")
    text = re.sub(f"{_OPEN}(\\d+){_MID}",
                  lambda m: f'<span style="{styles[int(m.group(1))]}">', text)
    return text.replace(_CLOSE, "</span>")


class _RichEditor(QTextEdit):
    """Le texte, modifié directement mis en forme (comme dans un traitement de texte), à la
    hauteur de son contenu. Ctrl+clic sur un lien l'ouvre."""

    def __init__(self, on_link, on_focus, parent=None):
        super().__init__(parent)
        self.on_link, self.on_focus = on_link, on_focus
        self.setAcceptRichText(False)   # un collage garde le texte, pas la mise en forme
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet("QTextEdit { background: transparent; }")
        self.setPlaceholderText("Écrivez ici…")
        font = self.font()
        font.setPointSize(font.pointSize() + 1)
        self.setFont(font)
        self.document().documentLayout().documentSizeChanged.connect(self._fit)

    def _fit(self, *_) -> None:
        height = int(self.document().size().height()) + 2 * self.frameWidth() + 4
        if height != self.height():
            self.setFixedHeight(height)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self.on_focus(True)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        if event.reason() != Qt.FocusReason.PopupFocusReason:
            self.on_focus(False)

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        link = self.anchorAt(event.position().toPoint())
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor
                                  if link and event.modifiers() & Qt.KeyboardModifier.ControlModifier
                                  else Qt.CursorShape.IBeamCursor)
        self.setToolTip("Ctrl+clic : ouvrir le lien" if link else "")

    def mouseReleaseEvent(self, event) -> None:
        link = self.anchorAt(event.position().toPoint())
        if link and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.on_link(QUrl(link))
            return
        super().mouseReleaseEvent(event)


class _MarkdownEditor(QPlainTextEdit):
    """Le Markdown du texte (bouton « Source »), à la hauteur de son contenu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.document().documentLayout().documentSizeChanged.connect(self._fit)
        self._fit()

    def _fit(self, *_) -> None:
        lines = max(int(self.document().size().height()), 2)
        height = (lines * self.fontMetrics().lineSpacing()
                  + 2 * int(self.document().documentMargin()) + 2 * self.frameWidth() + 6)
        if height != self.height():
            self.setFixedHeight(height)


class TextBlock(QWidget):
    """Un bloc de texte du cahier, modifié directement mis en forme. Une barre d'outils
    apparaît pendant l'écriture : gras, italique, code, titres, listes ; « Source » montre le
    Markdown enregistré dans le fichier."""

    changed = Signal()

    def __init__(self, markdown: str, on_link, wheel: _WheelToPage, parent=None):
        from grapher.cours import COURS_DIR

        super().__init__(parent)
        self._markdown = markdown   # le texte du fichier, gardé tel quel tant qu'on n'y touche pas
        self._dirty = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.toolbar = QWidget()
        bar = QHBoxLayout(self.toolbar)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(1)
        self.buttons: dict[str, QToolButton] = {}
        for key, text, tip, action in (
                ("gras", "G", "Gras (Ctrl+B)", self.toggle_bold),
                ("italique", "I", "Italique (Ctrl+I)", self.toggle_italic),
                ("code", "</>", "Code (police à chasse fixe)", self.toggle_code),
                ("couleur", "A ▾", "Couleur du texte", None),
                ("t1", "Titre 1", "Grand titre (cliquer à nouveau : texte normal)",
                 lambda: self.set_heading(1)),
                ("t2", "Titre 2", "Titre (cliquer à nouveau : texte normal)",
                 lambda: self.set_heading(2)),
                ("t3", "Titre 3", "Petit titre (cliquer à nouveau : texte normal)",
                 lambda: self.set_heading(3)),
                ("puces", "• Liste", "Liste à puces", lambda: self.toggle_list(False)),
                ("numeros", "1. Liste", "Liste numérotée", lambda: self.toggle_list(True)),
                ("source", "Source", "Voir et modifier le Markdown", self.toggle_source)):
            button = QToolButton()
            button.setText(text)
            button.setToolTip(tip)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)   # l'écriture garde le curseur
            button.setStyleSheet(FORMAT_STYLE)
            if action is not None:
                button.clicked.connect(action)
            bar.addWidget(button)
            self.buttons[key] = button
        font = self.buttons["gras"].font()
        font.setBold(True)
        self.buttons["gras"].setFont(font)
        font = self.buttons["italique"].font()
        font.setItalic(True)
        self.buttons["italique"].setFont(font)
        self.buttons["source"].setCheckable(True)
        colors = QMenu(self)
        for name, color in TEXT_COLORS:
            pixmap = QPixmap(14, 14)
            pixmap.fill(QColor(color or "#1f2328"))
            colors.addAction(QIcon(pixmap), name, lambda c=color: self.set_color(c))
        self.buttons["couleur"].setMenu(colors)
        self.buttons["couleur"].setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        bar.addStretch(1)
        self.toolbar.hide()
        layout.addWidget(self.toolbar)

        self.editor = _RichEditor(on_link, self._on_focus)
        self.editor.document().setBaseUrl(QUrl.fromLocalFile(str(COURS_DIR) + "/"))
        self.editor.viewport().installEventFilter(wheel)
        self._load(markdown)
        self.editor.textChanged.connect(self._on_edit)
        self.editor.addAction(self._shortcut("Ctrl+B", self.toggle_bold))
        self.editor.addAction(self._shortcut("Ctrl+I", self.toggle_italic))
        layout.addWidget(self.editor)

        self.source = _MarkdownEditor()
        self.source.textChanged.connect(self._on_source_edit)
        self.source.viewport().installEventFilter(wheel)
        self.source.hide()
        layout.addWidget(self.source)

        self._hide_timer = QTimer(self, singleShot=True, interval=150)
        self._hide_timer.timeout.connect(self._maybe_hide_toolbar)

    def _shortcut(self, keys: str, slot) -> QAction:
        action = QAction(self)
        action.setShortcut(QKeySequence(keys))
        action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        action.triggered.connect(slot)
        return action

    def _load(self, markdown: str) -> None:
        self.editor.blockSignals(True)
        self.editor.setMarkdown(markdown)
        self.editor.blockSignals(False)
        self.editor._fit()

    # --- contenu ---------------------------------------------------------------

    def markdown(self) -> str:
        if not self.source.isHidden():   # en mode Source : le Markdown tel qu'écrit
            return self.source.toPlainText()
        if self._dirty:
            self._markdown = document_markdown(self.editor.document())
            self._dirty = False
        return self._markdown

    def _on_edit(self) -> None:
        self._dirty = True
        self.changed.emit()

    def _on_source_edit(self) -> None:
        if not self.source.isHidden():
            self.changed.emit()

    def edit(self) -> None:
        """Pour écrire tout de suite (un bloc qu'on vient d'ajouter)."""
        (self.source if not self.source.isHidden() else self.editor).setFocus()

    # --- barre d'outils ------------------------------------------------------------

    def _on_focus(self, focused: bool) -> None:
        if focused:
            self._hide_timer.stop()
            self.toolbar.show()
        else:
            self._hide_timer.start()

    def _maybe_hide_toolbar(self) -> None:
        if not (self.editor.hasFocus() or self.source.hasFocus()):
            self.toolbar.hide()

    def _merge(self, fmt: QTextCharFormat) -> None:
        cursor = self.editor.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.mergeCharFormat(fmt)
        self.editor.mergeCurrentCharFormat(fmt)

    def toggle_bold(self) -> None:
        fmt = QTextCharFormat()
        bold = self.editor.fontWeight() > QFont.Weight.Normal
        fmt.setFontWeight(QFont.Weight.Normal if bold else QFont.Weight.Bold)
        self._merge(fmt)

    def toggle_italic(self) -> None:
        fmt = QTextCharFormat()
        fmt.setFontItalic(not self.editor.fontItalic())
        self._merge(fmt)

    def toggle_code(self) -> None:
        fmt = QTextCharFormat()
        code = self.editor.currentCharFormat().fontFixedPitch()
        fmt.setFontFixedPitch(not code)
        fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        fmt.setFontFamilies([self.editor.font().family()] if code else [fixed.family()])
        self._merge(fmt)

    def set_color(self, color: str | None) -> None:
        """La couleur du texte sélectionné (None : la couleur normale)."""
        if color is None:
            # mergeCharFormat ne sait pas retirer une couleur : caractère par caractère, en
            # gardant le reste de la mise en forme (gras, italique…).
            cursor = self.editor.textCursor()
            if not cursor.hasSelection():
                cursor.select(QTextCursor.SelectionType.WordUnderCursor)
            start, end = cursor.selectionStart(), cursor.selectionEnd()
            pieces = []   # (début, fin, format) des morceaux de la sélection
            block = self.editor.document().findBlock(start)
            while block.isValid() and block.position() <= end:
                it = block.begin()
                while not it.atEnd():
                    fragment = it.fragment()
                    a = max(start, fragment.position())
                    b = min(end, fragment.position() + fragment.length())
                    if a < b:
                        pieces.append((a, b, fragment.charFormat()))
                    it += 1
                block = block.next()
            cursor.beginEditBlock()
            for a, b, fmt in pieces:
                fmt.clearForeground()
                piece = QTextCursor(self.editor.document())
                piece.setPosition(a)
                piece.setPosition(b, QTextCursor.MoveMode.KeepAnchor)
                piece.setCharFormat(fmt)
            cursor.endEditBlock()
            if not self.editor.textCursor().hasSelection():   # la suite de la frappe aussi
                plain = self.editor.currentCharFormat()
                plain.clearForeground()
                self.editor.setCurrentCharFormat(plain)
            return
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        self._merge(fmt)

    def set_heading(self, level: int) -> None:
        """Le paragraphe du curseur devient un titre de ce niveau (ou redevient normal)."""
        cursor = self.editor.textCursor()
        if cursor.blockFormat().headingLevel() == level:
            level = 0
        cursor.beginEditBlock()
        block = cursor.blockFormat()
        block.setHeadingLevel(level)
        cursor.setBlockFormat(block)
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Weight.Bold if level else QFont.Weight.Normal)
        fmt.setProperty(QTextFormat.Property.FontSizeAdjustment, 4 - level if level else 0)
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        cursor.mergeCharFormat(fmt)
        cursor.endEditBlock()
        self.editor.mergeCurrentCharFormat(fmt)

    def toggle_list(self, numbered: bool) -> None:
        cursor = self.editor.textCursor()
        style = (QTextListFormat.Style.ListDecimal if numbered
                 else QTextListFormat.Style.ListDisc)
        current = cursor.currentList()
        cursor.beginEditBlock()
        if current is not None and current.format().style() == style:
            for block in [current.item(i) for i in range(current.count())]:
                if cursor.block() == block or cursor.selectionStart() <= block.position() <= cursor.selectionEnd():
                    current.remove(block)
                    fmt = block.blockFormat()
                    fmt.setIndent(0)
                    QTextCursor(block).setBlockFormat(fmt)
        elif current is not None:
            fmt = current.format()
            fmt.setStyle(style)
            current.setFormat(fmt)
        else:
            cursor.createList(style)
        cursor.endEditBlock()

    def toggle_source(self) -> None:
        """Le Markdown (bouton « Source ») ou le texte mis en forme."""
        if self.source.isHidden():
            text = self.markdown()
            self.source.blockSignals(True)
            self.source.setPlainText(text)
            self.source.blockSignals(False)
            self.editor.hide()
            self.source.show()
            self.source.setFocus()
            for key, button in self.buttons.items():
                button.setEnabled(key == "source")
        else:
            self._markdown = self.source.toPlainText()
            self._dirty = False
            self.source.hide()
            self._load(self._markdown)
            self.editor.show()
            self.editor.setFocus()
            for button in self.buttons.values():
                button.setEnabled(True)
        self.buttons["source"].setChecked(not self.source.isHidden())


class Block(QWidget):
    """Un bloc et ses boutons : monter, descendre, supprimer, ajouter en dessous."""

    def __init__(self, notebook: "Notebook", kind: str, content: QWidget):
        super().__init__()
        self.kind, self.content = kind, content
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(content, 1)
        tools = QVBoxLayout()
        tools.setSpacing(0)
        for text, tip, action in (
                ("↑", "Monter le bloc", lambda: notebook.move(self, -1)),
                ("↓", "Descendre le bloc", lambda: notebook.move(self, 1)),
                ("✕", "Supprimer le bloc", lambda: notebook.remove(self)),
                ("+T", "Ajouter un texte en dessous", lambda: notebook.insert_after(self, "texte")),
                ("+C", "Ajouter une cellule de code en dessous",
                 lambda: notebook.insert_after(self, "code"))):
            button = QToolButton()
            button.setText(text)
            button.setToolTip(tip)
            button.setStyleSheet(TOOL_STYLE)
            button.clicked.connect(action)
            tools.addWidget(button)
        tools.addStretch(1)
        layout.addLayout(tools)

    def value(self) -> tuple[str, str]:
        if self.kind == "texte":
            return ("texte", self.content.markdown())
        return ("code", self.content.code())


class Notebook(QWidget):
    """Le document de la fenêtre principale : du texte et des cellules de code qui partagent
    leurs définitions. La fenêtre s'occupe du fichier (``blocks_value`` / ``load``)."""

    changed = Signal()             # le contenu a changé (à enregistrer)
    cursor_moved = Signal()        # le curseur a bougé dans la cellule en cours
    evaluated = Signal(object)     # une cellule vient d'être calculée

    def __init__(self, on_link: Callable[[QUrl], None], parent=None):
        super().__init__(parent)
        self.on_link = on_link
        # Fournis par la fenêtre : l'info-bulle d'un mot, le Ctrl+clic (sa fiche).
        self.describe: Callable[[Document | None, str], str | None] = lambda doc, word: None
        self.open_word: Callable[[str | None], bool] = lambda word: False
        self.math = True
        self.current: Cell | None = None

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.wheel = _WheelToPage(self.scroll)
        page = QWidget()
        page.setObjectName("page")
        page.setStyleSheet("#page { background: white; }")
        self.blocks_layout = QVBoxLayout(page)
        self.blocks_layout.setContentsMargins(16, 10, 8, 24)
        self.blocks_layout.setSpacing(8)
        add = QHBoxLayout()
        for text, kind in (("+ Texte", "texte"), ("+ Code", "code")):
            button = QPushButton(text)
            button.setStyleSheet(BUTTON_STYLE)
            button.clicked.connect(lambda _=False, k=kind: self.insert(len(self.blocks), k))
            add.addWidget(button)
        add.addStretch(1)
        self.blocks_layout.addLayout(add)
        self.blocks_layout.addStretch(1)
        self.scroll.setWidget(page)
        self.blocks: list[Block] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.scroll)

        self._pending = QTimer(self, singleShot=True, interval=0)
        self._pending.timeout.connect(self._evaluate_visible)
        self.scroll.verticalScrollBar().valueChanged.connect(lambda *_: self._pending.start())

    # --- contenu -------------------------------------------------------------

    def cells(self) -> list[Cell]:
        return [block.content for block in self.blocks if block.kind == "code"]

    def blocks_value(self) -> list[tuple[str, str]]:
        return [block.value() for block in self.blocks]

    def load(self, blocks: list[tuple[str, str]]) -> None:
        """Remplace le contenu ; la première cellule est calculée tout de suite."""
        for block in self.blocks:
            self.blocks_layout.removeWidget(block)
            block.setParent(None)
            block.deleteLater()
        self.blocks = []
        self.current = None
        for kind, content in blocks or [("code", "")]:
            self.insert(len(self.blocks), kind, content, mark=False)
        cells = self.cells()
        if cells:
            self._set_current(cells[0])
            cells[0].evaluate()
        self._pending.start()

    def sync(self, blocks: list[tuple[str, str]]) -> None:
        """Le contenu devient ``blocks``, en ne touchant qu'aux blocs qui changent (les autres
        gardent leur dessin, leur animation) ; la page suit ce qui vient d'être écrit."""
        old = self.blocks_value()
        start = 0
        while start < min(len(old), len(blocks)) and old[start] == blocks[start]:
            start += 1
        end = 0   # blocs identiques à la fin
        while end < min(len(old), len(blocks)) - start and old[-1 - end] == blocks[-1 - end]:
            end += 1
        if start == len(old) == len(blocks):
            return
        for block in self.blocks[start:len(old) - end]:
            self._detach(block)
        for index in range(start, len(blocks) - end):
            self.insert(index, *blocks[index], mark=False)
        self._number_cells()
        self._invalidate_from(sum(kind == "code" for kind, _ in blocks[:start]))
        if start < len(blocks) - end:
            written = self.blocks[start]
            QTimer.singleShot(0, self, lambda: self.scroll.ensureWidgetVisible(written)
                              if written in self.blocks else None)
        self.changed.emit()

    def _detach(self, block: Block) -> None:
        self.blocks.remove(block)
        self.blocks_layout.removeWidget(block)
        if block.content is self.current:
            self.current = None
        for view in list(getattr(block.content, "big_views", [])):
            view.close()
        block.setParent(None)
        block.deleteLater()

    def _make(self, kind: str, content: str) -> Block:
        if kind == "texte":
            widget = TextBlock(content, self.on_link, self.wheel)
            widget.changed.connect(self.changed)
        else:
            widget = Cell(content, None, self.wheel, resettable=False, title="",
                          context=self._previous_codes)
            widget.math = self.math
            widget.render_math = True
            widget.frame_only_when_editing()
            widget.editor.describe = lambda word, c=widget: self.describe(c.doc, word)
            widget.editor.open_word = lambda word: self.open_word(word)
            widget.editor.focused.connect(lambda c=widget: self._set_current(c))
            widget.editor.cursorPositionChanged.connect(
                lambda c=widget: self.cursor_moved.emit() if c is self.current else None)
            widget.edited.connect(lambda c=widget: self._on_cell_edited(c))
            widget.changed.connect(lambda c=widget: self.evaluated.emit(c))
        return Block(self, kind, widget)

    def _number_cells(self) -> None:
        for number, cell in enumerate(self.cells(), 1):
            cell.title.setText(f"[{number}]")

    def insert(self, index: int, kind: str, content: str = "", mark: bool = True) -> Block:
        block = self._make(kind, content)
        self.blocks.insert(index, block)
        self.blocks_layout.insertWidget(index, block)
        self._number_cells()
        if mark:   # un bloc ajouté à la main : on l'écrit tout de suite
            self.changed.emit()
            if kind == "texte":
                block.content.edit()
            else:
                self._set_current(block.content)
                block.content.editor.setFocus()
                block.content.evaluate()
            QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(block))
        return block

    def insert_after(self, block: Block, kind: str) -> None:
        self.insert(self.blocks.index(block) + 1, kind)

    def insert_after_current(self, kind: str) -> None:
        """Insertion › Texte / Cellule : sous la cellule en cours (sinon à la fin)."""
        for block in self.blocks:
            if block.content is self.current:
                self.insert_after(block, kind)
                return
        self.insert(len(self.blocks), kind)

    def add_code(self, code: str) -> Cell:
        """« Ajouter à mon cahier » depuis une fiche : une cellule à la fin du document."""
        last = self.blocks[-1] if self.blocks else None
        if last is not None and last.kind == "code" and not last.content.code().strip():
            last.content.editor.setPlainText(code.rstrip("\n"))   # remplit la cellule vide
            cell = last.content
            self._set_current(cell)
            cell.evaluate()
            self.changed.emit()
            QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(last))
            return cell
        return self.insert(len(self.blocks), "code", code).content

    def move(self, block: Block, delta: int) -> None:
        index = self.blocks.index(block)
        target = index + delta
        if not 0 <= target < len(self.blocks):
            return
        self.blocks.insert(target, self.blocks.pop(index))
        self.blocks_layout.removeWidget(block)
        self.blocks_layout.insertWidget(target, block)
        self._number_cells()
        self._invalidate_from(0)
        self.changed.emit()
        QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(block))

    def remove(self, block: Block) -> None:
        if block.value()[1].strip():
            answer = QMessageBox.question(
                self, "Grapher", "Supprimer ce bloc ? (on ne peut pas revenir en arrière)")
            if answer != QMessageBox.StandardButton.Yes:
                return
        index = self.blocks.index(block)
        self._detach(block)
        self._number_cells()
        self._invalidate_from(index)
        self.changed.emit()

    # --- cellule en cours, calculs ---------------------------------------------

    def _set_current(self, cell: Cell) -> None:
        if cell is self.current:
            return
        self.current = cell
        self.cursor_moved.emit()

    def current_cell(self) -> Cell | None:
        if self.current is not None:
            return self.current
        cells = self.cells()
        return cells[0] if cells else None

    def _previous_codes(self, cell: Cell) -> list[str]:
        codes = []
        for other in self.cells():
            if other is cell:
                break
            codes.append(other.code())
        return codes

    def _on_cell_edited(self, cell: Cell) -> None:
        """Une cellule change : celles du dessous (qui voient ses définitions) seront
        recalculées en arrivant à l'écran."""
        self.changed.emit()
        cells = self.cells()
        if cell in cells:
            self._invalidate_from(cells.index(cell) + 1, wait=True)

    def _invalidate_from(self, index: int, wait: bool = False) -> None:
        for cell in self.cells()[index:]:
            cell.evaluated = False
        if wait:   # après le calcul de la cellule modifiée
            QTimer.singleShot(EDIT_DELAY_MS + 50, self._pending.start)
        else:
            self._pending.start()

    def set_math(self, enabled: bool) -> None:
        self.math = enabled
        for cell in self.cells():
            cell.math = enabled
            if cell.doc is not None:
                cell.evaluate()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._pending.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._pending.start()

    def _evaluate_visible(self) -> None:
        _evaluate_next_visible(self.scroll, self.cells(), self._pending)

    def evaluate_all(self) -> None:
        for cell in self.cells():
            if not cell.evaluated:
                cell.evaluate()
