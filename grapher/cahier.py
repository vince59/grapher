"""Page vivante : une fiche dont chaque exemple est une cellule qu'on modifie sur place.

Le texte de la fiche alterne avec des cellules : un petit éditeur (le code de l'exemple), ses
erreurs, ses résultats (affiche) et son dessin, recalculés pendant la frappe, comme dans
l'éditeur principal. Les cellules ne sont calculées qu'en arrivant à l'écran (une fiche peut
contenir des calculs de plusieurs secondes). La molette fait défiler la page ; Ctrl+molette
zoome dans un dessin.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from grapher.document import Document, parse_document
from grapher.editor import Editor
from grapher.mathview import ResultsPanel

PLOT_HEIGHT = 320
PLOT3D_HEIGHT = 400
CAMERA_DISTANCE = 16
EDIT_DELAY_MS = 400   # recalcul après la dernière frappe
PRELOAD = 300         # une cellule est calculée quand elle arrive à moins de 300 px de l'écran
CELL_STYLE = ("#cell { background: #f6f8fa; border: 1px solid #d8dee4; border-radius: 6px; }")
BUTTON_STYLE = "QPushButton { padding: 2px 10px; }"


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


class TextPart(QTextBrowser):
    """Un morceau de texte de la fiche, à sa hauteur exacte (pas de barre de défilement)."""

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

    def __init__(self, code: str, parent=None):
        super().__init__(parent)
        self.setPlainText(code.rstrip("\n"))
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.blockCountChanged.connect(self._fit)
        self.textChanged.connect(self._fit)
        self._fit()

    def _fit(self, *_) -> None:
        lines = max(self.blockCount(), 1)
        height = (lines * self.fontMetrics().lineSpacing()
                  + 2 * int(self.document().documentMargin()) + 2 * self.frameWidth() + 4)
        bar = self.horizontalScrollBar()
        if bar.maximum() > 0:   # une ligne trop longue : la barre horizontale en plus
            height += bar.sizeHint().height()
        if height != self.height():
            self.setFixedHeight(height)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self._fit)


class Cell(QWidget):
    """Une cellule : le code, ses erreurs, ses résultats et son dessin."""

    changed = Signal()

    def __init__(self, code: str, open_in_editor: Callable[[str], None],
                 wheel: _WheelToPage, parent=None, resettable: bool = True,
                 title: str = "Exemple à modifier : le dessin suit"):
        super().__init__(parent)
        # resettable=False (cahier) : le code est le vôtre, pas de « Rétablir ».
        self.resettable = resettable
        self.original = code
        self.open_in_editor = open_in_editor
        self.wheel = wheel
        self.doc: Document | None = None
        self.evaluated = False
        self.plot2d = None
        self.animation = None
        self.plot3d = None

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
        self.bar = bar
        bar.addStretch(1)
        self.reset_button = QPushButton("↺ Rétablir")
        self.reset_button.setToolTip("Revenir au code de la fiche")
        self.reset_button.setStyleSheet(BUTTON_STYLE)
        self.reset_button.clicked.connect(self.reset)
        self.reset_button.hide()
        bar.addWidget(self.reset_button)
        editor_button = QPushButton("Ouvrir dans l'éditeur")
        editor_button.setToolTip("Copier ce code (avec vos changements) dans l'éditeur principal")
        editor_button.setStyleSheet(BUTTON_STYLE)
        editor_button.clicked.connect(lambda: self.open_in_editor(self.code()))
        bar.addWidget(editor_button)
        layout.addLayout(bar)

        self.editor = CellEditor(code)
        self.editor.viewport().installEventFilter(wheel)
        layout.addWidget(self.editor)

        self.errors = QLabel()
        self.errors.setStyleSheet("color: #c62828; border: none;")
        self.errors.setWordWrap(True)
        self.errors.hide()
        layout.addWidget(self.errors)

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

        self.zoom_hint = QLabel("Ctrl+molette : zoomer dans le dessin")
        self.zoom_hint.setStyleSheet("color: #8c959f; border: none; font-size: 9pt;")
        self.zoom_hint.hide()
        layout.addWidget(self.zoom_hint)

        self._timer = QTimer(self, singleShot=True, interval=EDIT_DELAY_MS)
        self._timer.timeout.connect(self.evaluate)
        self.editor.textChanged.connect(self._on_edit)

    def code(self) -> str:
        return self.editor.toPlainText() + "\n"

    def reset(self) -> None:
        self.editor.setPlainText(self.original.rstrip("\n"))
        self.evaluate()

    def _on_edit(self) -> None:
        self.reset_button.setVisible(self.resettable
                                     and self.code().strip() != self.original.strip())
        self._timer.start()

    # --- calcul et dessin ----------------------------------------------------

    def evaluate(self) -> None:
        from grapher.app import results_text   # import tardif : app importe ce module

        self.evaluated = True
        doc = self.doc = parse_document(self.code())
        self.editor.highlighter.set_user_names(
            {f.name for f in doc.functions}, set(doc.constants))
        self.editor.mark_errors([n for n, _ in doc.errors], doc.error_spans)
        self.editor.set_annotations(doc.outputs, doc.output_parts)
        self.errors.setText("\n".join(f"Ligne {n} : {msg}" for n, msg in doc.errors))
        self.errors.setVisible(bool(doc.errors))
        rows = [(n, text, doc.output_latex.get(n)) for n, text in doc.outputs]
        self.results.show_results(results_text(doc), rows, True)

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
        self.zoom_hint.setVisible(bool(curves) or (bool(surfaces) and self.plot3d is not None))
        self.changed.emit()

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
        self.graphs.addWidget(self.plot2d)
        self.graphs.addWidget(self.animation)

    def _show_3d(self) -> None:
        """La vue 3D n'est créée qu'à la demande : une fiche en compte plusieurs, et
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


class LivePage(QScrollArea):
    """Une fiche en page vivante : ``parts`` vient de cours.fiche_parts."""

    def __init__(self, parts: list[tuple], on_link: Callable[[QUrl], None],
                 open_in_editor: Callable[[str], None], parent=None,
                 on_copy: Callable[[], None] | None = None):
        super().__init__(parent)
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
            copy = QPushButton("Copier dans un cahier")
            copy.setToolTip("Un nouveau cahier avec cette fiche (et vos changements dans les "
                            "exemples), pour l'annoter et la garder")
            copy.setStyleSheet(BUTTON_STYLE)
            copy.clicked.connect(on_copy)
            row.addWidget(copy)
            layout.addLayout(row)
        self.cells: list[Cell] = []
        for part in parts:
            if part[0] == "html":
                from grapher.cours import STYLE
                layout.addWidget(TextPart(STYLE + part[1], on_link))
            else:
                cell = Cell(part[1], open_in_editor, wheel)
                self.cells.append(cell)
                layout.addWidget(cell)
        layout.addStretch(1)
        self.setWidget(page)

        # Les cellules visibles sont calculées une à une, sans bloquer l'affichage de la page.
        self._pending = QTimer(self, singleShot=True, interval=0)
        self._pending.timeout.connect(self._evaluate_visible)
        self.verticalScrollBar().valueChanged.connect(lambda *_: self._pending.start())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._pending.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._pending.start()

    def _evaluate_visible(self) -> None:
        top = self.verticalScrollBar().value() - PRELOAD
        bottom = top + self.viewport().height() + 2 * PRELOAD
        for cell in self.cells:
            if cell.evaluated:
                continue
            y = cell.mapTo(self.widget(), cell.rect().topLeft()).y()
            if y + cell.height() >= top and y <= bottom:
                cell.evaluate()
                self._pending.start()   # la suivante au prochain tour : l'écran se met à jour
                return

    def evaluate_all(self) -> None:
        """Toutes les cellules (pour les tests)."""
        for cell in self.cells:
            if not cell.evaluated:
                cell.evaluate()


# --- cahiers personnels -----------------------------------------------------------------

CAHIER_SUFFIX = ".cahier"
CAHIER_FILTER = "Cahiers (*.cahier);;Tous les fichiers (*)"
CAHIER_EXAMPLE = """# Mon cahier

Un cahier mélange du texte et des cellules de code. **Double-cliquez sur un texte** pour
l'écrire : *italique*, **gras**, `code`, # titres, - listes. Les boutons à droite de chaque
bloc le déplacent, le suppriment ou ajoutent un bloc en dessous.

```grapher
f(x) = sin(x)
trace(f)
```
"""
AUTOSAVE_MS = 1000
TOOL_STYLE = ("QToolButton { border: none; color: #8c959f; padding: 1px 4px; }"
              "QToolButton:hover { color: #1f3b57; background: #e6ebf0; border-radius: 3px; }")


def split_cahier(text: str) -> list[tuple[str, str]]:
    """Le fichier d'un cahier (du Markdown) en blocs : ("texte", markdown) et
    ("code", code) pour chaque bloc ```grapher."""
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


def fiche_as_cahier(body: str, codes: list[str]) -> str:
    """Le texte d'une fiche en cahier ; ``codes`` remplace ses exemples, dans l'ordre (les
    exemples tels que modifiés dans la page)."""
    blocks, codes = split_cahier(body), list(codes)
    blocks = [(kind, codes.pop(0) if kind == "code" and codes else content)
              for kind, content in blocks]
    return join_cahier(blocks)


def join_cahier(blocks: list[tuple[str, str]]) -> str:
    parts = []
    for kind, content in blocks:
        if kind == "texte":
            parts.append(content.strip("\n"))
        else:
            parts.append("```grapher\n" + content.rstrip("\n") + "\n```")
    return "\n\n".join(parts) + "\n"


class _RenderedText(TextPart):
    """Le texte mis en forme : un double-clic passe à l'écriture."""

    def __init__(self, on_link, on_double_click, parent=None):
        super().__init__("", on_link, parent)
        self.on_double_click = on_double_click
        self.setToolTip("Double-clic : modifier le texte")

    def mouseDoubleClickEvent(self, event) -> None:
        self.on_double_click()


class _MarkdownEditor(QPlainTextEdit):
    """L'écriture d'un texte (Markdown), à la hauteur de son contenu."""

    def __init__(self, on_leave, parent=None):
        super().__init__(parent)
        self.on_leave = on_leave
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setPlaceholderText("Écrivez ici (Markdown : **gras**, *italique*, # titre, - liste)."
                                " Échap ou clic ailleurs : terminer.")
        font = self.font()
        font.setPointSize(font.pointSize() + 1)
        self.setFont(font)
        self.document().documentLayout().documentSizeChanged.connect(self._fit)
        self._fit()

    def _fit(self, *_) -> None:
        lines = max(int(self.document().size().height()), 2)
        height = (lines * self.fontMetrics().lineSpacing()
                  + 2 * int(self.document().documentMargin()) + 2 * self.frameWidth() + 6)
        if height != self.height():
            self.setFixedHeight(height)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.on_leave()
            return
        super().keyPressEvent(event)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.on_leave()


class TextBlock(QWidget):
    """Un bloc de texte du cahier : mis en forme, ou en écriture (double-clic)."""

    changed = Signal()

    def __init__(self, markdown: str, on_link, wheel: _WheelToPage, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.view = _RenderedText(on_link, self.edit)
        self.source = _MarkdownEditor(self.render)
        self.source.setPlainText(markdown)
        self.source.textChanged.connect(self.changed)
        self.source.viewport().installEventFilter(wheel)
        layout.addWidget(self.view)
        layout.addWidget(self.source)
        self.render()

    def markdown(self) -> str:
        return self.source.toPlainText()

    def render(self) -> None:
        from grapher.cours import STYLE, markdown_html

        text = self.markdown()
        html = (markdown_html(text) if text.strip() else
                '<p style="color:#8c959f"><i>Texte vide : double-cliquez pour écrire.</i></p>')
        self.view.setHtml(STYLE + html)
        self.view._fit()
        self.source.hide()
        self.view.show()

    def edit(self) -> None:
        self.view.hide()
        self.source.show()
        self.source.setFocus()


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
        from PySide6.QtWidgets import QToolButton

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
    """L'onglet Cahier : un document à soi, texte et cellules de code mélangés.

    Enregistré automatiquement (dans son fichier, ou dans un brouillon s'il n'a pas de nom),
    et rouvert au lancement suivant, comme l'éditeur principal."""

    def __init__(self, open_in_editor: Callable[[str], None], on_link: Callable[[QUrl], None],
                 settings, draft_path, parent=None):
        super().__init__(parent)
        self.open_in_editor = open_in_editor
        self.on_link = on_link
        self.settings = settings
        self.draft_path = draft_path
        self.path = None
        self.modified = False

        bar = QHBoxLayout()
        bar.setContentsMargins(8, 4, 8, 4)
        self.name = QLabel()
        self.name.setStyleSheet("color: #1f3b57; font-weight: bold;")
        bar.addWidget(self.name)
        bar.addStretch(1)
        for text, action in (("Nouveau", self.new), ("Ouvrir…", self.open_file),
                             ("Enregistrer", self.save), ("Enregistrer sous…", self.save_as)):
            button = QPushButton(text)
            button.setStyleSheet(BUTTON_STYLE)
            button.clicked.connect(action)
            bar.addWidget(button)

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
        layout.setSpacing(0)
        layout.addLayout(bar)
        layout.addWidget(self.scroll, 1)

        self._autosave = QTimer(self, singleShot=True, interval=AUTOSAVE_MS)
        self._autosave.timeout.connect(self.autosave)
        self._pending = QTimer(self, singleShot=True, interval=0)
        self._pending.timeout.connect(self._evaluate_visible)
        self.scroll.verticalScrollBar().valueChanged.connect(lambda *_: self._pending.start())
        self._update_name()

    # --- contenu -------------------------------------------------------------

    def text(self) -> str:
        return join_cahier([block.value() for block in self.blocks])

    def load_text(self, text: str, path) -> None:
        for block in self.blocks:
            self.blocks_layout.removeWidget(block)
            block.setParent(None)
            block.deleteLater()
        self.blocks = []
        for kind, content in split_cahier(text):
            self.insert(len(self.blocks), kind, content, mark=False)
        self.path = path
        self.modified = False
        self._update_name()
        self._pending.start()

    def _make(self, kind: str, content: str) -> Block:
        if kind == "texte":
            widget = TextBlock(content, self.on_link, self.wheel)
            widget.changed.connect(self._changed)
        else:
            widget = Cell(content, self.open_in_editor, self.wheel, resettable=False,
                          title="Code : le dessin suit")
            widget.editor.textChanged.connect(self._changed)
        return Block(self, kind, widget)

    def insert(self, index: int, kind: str, content: str = "", mark: bool = True) -> Block:
        block = self._make(kind, content)
        self.blocks.insert(index, block)
        self.blocks_layout.insertWidget(index, block)
        if mark:   # un bloc ajouté à la main : on l'écrit tout de suite
            self._changed()
            if kind == "texte":
                block.content.edit()
            else:
                block.content.editor.setFocus()
                block.content.evaluate()
            QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(block))
        return block

    def insert_after(self, block: Block, kind: str) -> None:
        self.insert(self.blocks.index(block) + 1, kind)

    def move(self, block: Block, delta: int) -> None:
        index = self.blocks.index(block)
        target = index + delta
        if not 0 <= target < len(self.blocks):
            return
        self.blocks.insert(target, self.blocks.pop(index))
        self.blocks_layout.removeWidget(block)
        self.blocks_layout.insertWidget(target, block)
        self._changed()
        QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(block))

    def remove(self, block: Block) -> None:
        if block.value()[1].strip():
            answer = QMessageBox.question(
                self, "Grapher", "Supprimer ce bloc ? (on ne peut pas revenir en arrière)")
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.blocks.remove(block)
        self.blocks_layout.removeWidget(block)
        block.setParent(None)
        block.deleteLater()
        self._changed()

    def _changed(self) -> None:
        self.modified = True
        self._update_name()
        self._autosave.start()

    def _update_name(self) -> None:
        name = self.path.name if self.path else "Cahier sans nom (brouillon)"
        self.name.setText(name + (" •" if self.modified else ""))

    # --- calcul des cellules visibles ----------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._pending.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._pending.start()

    def _evaluate_visible(self) -> None:
        top = self.scroll.verticalScrollBar().value() - PRELOAD
        bottom = top + self.scroll.viewport().height() + 2 * PRELOAD
        for block in self.blocks:
            cell = block.content
            if block.kind != "code" or cell.evaluated:
                continue
            y = block.mapTo(self.scroll.widget(), block.rect().topLeft()).y()
            if y + block.height() >= top and y <= bottom:
                cell.evaluate()
                self._pending.start()
                return

    # --- fichiers --------------------------------------------------------------

    def restore(self) -> None:
        """Le dernier cahier ouvert, sinon le brouillon, sinon l'exemple."""
        from pathlib import Path

        last = self.settings.value("last_cahier", "", type=str)
        for path in ([Path(last)] if last else []) + [None]:
            source = path or self.draft_path
            if source.is_file():
                try:
                    self.load_text(source.read_text(encoding="utf-8"), path)
                    return
                except (OSError, UnicodeDecodeError):
                    pass
        self.load_text(CAHIER_EXAMPLE, None)

    def autosave(self) -> None:
        self._autosave.stop()
        if not self.modified:
            return
        target = self.path or self.draft_path
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(self.text(), encoding="utf-8")
        except OSError:
            return
        self.modified = False
        self._update_name()

    def save(self) -> bool:
        if self.path is None:
            return self.save_as()
        self.modified = True
        self.autosave()
        return not self.modified

    def _dialog_dir(self) -> str:
        from PySide6.QtCore import QStandardPaths

        if self.path:
            return str(self.path.parent)
        return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)

    def save_as(self) -> bool:
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog

        start = str(self.path) if self.path else str(Path(self._dialog_dir())
                                                     / f"mon cahier{CAHIER_SUFFIX}")
        name, _ = QFileDialog.getSaveFileName(self, "Enregistrer le cahier sous", start,
                                              CAHIER_FILTER)
        if not name:
            return False
        path = Path(name)
        if path.suffix == "":
            path = path.with_suffix(CAHIER_SUFFIX)
        try:
            path.write_text(self.text(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Enregistrer sous", f"Impossible d'écrire {path} :\n{exc}")
            return False
        if self.path is None:
            self.draft_path.unlink(missing_ok=True)   # le brouillon a maintenant un nom
        self.path = path
        self.modified = False
        self.settings.setValue("last_cahier", str(path))
        self._update_name()
        return True

    def leave_current(self) -> bool:
        """Avant de remplacer le cahier : un brouillon non vide est proposé à l'enregistrement
        (un cahier nommé est simplement enregistré)."""
        self.autosave()
        if self.path is not None or not self.text().strip():
            return True
        box = QMessageBox(
            QMessageBox.Icon.Question, "Grapher",
            "Ce cahier n'a pas de nom. L'enregistrer avant de continuer ?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel, self)
        box.button(QMessageBox.StandardButton.Save).setText("Enregistrer…")
        box.button(QMessageBox.StandardButton.Discard).setText("Ne pas enregistrer")
        box.button(QMessageBox.StandardButton.Cancel).setText("Annuler")
        box.exec()
        answer = box.standardButton(box.clickedButton()) if box.clickedButton() else None
        if answer == QMessageBox.StandardButton.Save:
            return self.save_as()
        if answer == QMessageBox.StandardButton.Discard:
            self.draft_path.unlink(missing_ok=True)
            return True
        return False

    def new(self) -> None:
        if self.leave_current():
            self.load_text(CAHIER_EXAMPLE, None)
            self.settings.setValue("last_cahier", "")

    def open_file(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        name, _ = QFileDialog.getOpenFileName(self, "Ouvrir un cahier", self._dialog_dir(),
                                              CAHIER_FILTER)
        if name:
            self.open_path(name)

    def open_path(self, name) -> bool:
        from pathlib import Path

        path = Path(name)
        if not self.leave_current():
            return False
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.critical(self, "Ouvrir un cahier", f"Impossible de lire {path} :\n{exc}")
            return False
        self.load_text(text, path)
        self.settings.setValue("last_cahier", str(path))
        return True
