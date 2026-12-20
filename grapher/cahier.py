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
                 wheel: _WheelToPage, parent=None):
        super().__init__(parent)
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
        title = QLabel("Exemple à modifier : le dessin suit")
        title.setStyleSheet("color: #57606a; border: none;")
        bar.addWidget(title)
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
        self.reset_button.setVisible(self.code().strip() != self.original.strip())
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
                 open_in_editor: Callable[[str], None], parent=None):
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
