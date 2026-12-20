"""Bandeau « notation mathématique » : la ligne du curseur, dessinée comme dans un manuel.

La traduction en LaTeX est faite par grapher.notation ; ziamath (Python pur, avec sa police
mathématique STIX) la dessine en SVG, que QtSvg affiche. ziamath n'est chargé qu'au premier
rendu : le démarrage n'en est pas ralenti.
"""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

FONT_SIZE = 20       # taille du texte mathématique (pixels)
PADDING = 8
MAX_HEIGHT = 170     # au-delà, la formule est réduite pour tenir


RESULT_SIZE = 16     # taille des résultats de affiche(…)


@lru_cache(maxsize=256)
def render_svg(latex: str, size: int = FONT_SIZE) -> bytes | None:
    """Le SVG de la formule, ou None si ziamath ne sait pas la dessiner."""
    try:
        import ziamath
        ziamath.config.svg2 = False   # SVG 1.1 : ce que QtSvg sait afficher
        return ziamath.Latex(latex, size=size).svg().encode()
    except Exception:   # formule que ziamath refuse : on n'affiche rien plutôt que planter
        return None


class MathBanner(QWidget):
    """Affiche une formule LaTeX ; caché quand il n'y a rien à montrer."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._latex: str | None = None
        self._renderer: QSvgRenderer | None = None
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setToolTip("La ligne du curseur en notation mathématique "
                        "(Affichage › Notation mathématique)")
        self.hide()

    @property
    def latex(self) -> str | None:
        return self._latex

    def show_latex(self, latex: str | None) -> None:
        if latex == self._latex:
            return
        self._latex = latex
        svg = render_svg(latex) if latex else None
        renderer = QSvgRenderer(QByteArray(svg)) if svg else None
        self._renderer = renderer if renderer is not None and renderer.isValid() else None
        self.setFixedHeight(self.sizeHint().height())
        self.setVisible(self._renderer is not None)
        self.update()

    def _formula_size(self) -> QSize:
        return self._renderer.defaultSize() if self._renderer else QSize(0, 0)

    def sizeHint(self) -> QSize:
        size = self._formula_size()
        return QSize(size.width() + 2 * PADDING, min(MAX_HEIGHT, size.height()) + 2 * PADDING)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#fbfcfd"))
        painter.setPen(QColor("#d5dde5"))
        painter.drawLine(0, 0, self.width(), 0)
        if self._renderer is None:
            return
        size = self._formula_size()
        if size.isEmpty():
            return
        # Réduite (jamais agrandie) pour tenir dans la largeur et la hauteur disponibles.
        scale = min(1.0, (self.width() - 2 * PADDING) / size.width(),
                    (self.height() - 2 * PADDING) / size.height())
        width, height = size.width() * scale, size.height() * scale
        top = (self.height() - height) / 2
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._renderer.render(painter, QRectF(PADDING, top, width, height))


class MathFormula(QWidget):
    """Une formule dessinée, réduite si la place manque (jamais agrandie)."""

    def __init__(self, renderer: QSvgRenderer, parent: QWidget | None = None):
        super().__init__(parent)
        self._renderer = renderer
        size = renderer.defaultSize()
        self.setFixedHeight(min(MAX_HEIGHT, size.height()))
        self.setMinimumWidth(1)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        size = self._renderer.defaultSize()
        return QSize(size.width(), min(MAX_HEIGHT, size.height()))

    def paintEvent(self, event) -> None:
        size = self._renderer.defaultSize()
        if size.isEmpty():
            return
        scale = min(1.0, self.width() / size.width(), self.height() / size.height())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._renderer.render(painter, QRectF(0, 0, size.width() * scale,
                                              size.height() * scale))


def formula_widget(latex: str | None, size: int = RESULT_SIZE) -> MathFormula | None:
    svg = render_svg(latex, size) if latex else None
    renderer = QSvgRenderer(QByteArray(svg)) if svg else None
    return MathFormula(renderer) if renderer is not None and renderer.isValid() else None


ROW_STYLE = "color: #33475b; font-family: Consolas, monospace; font-size: 10pt;"


class ResultsPanel(QWidget):
    """Résultats de tous les affiche(…) : une ligne par affiche, « L3 ⟶ » puis le résultat,
    en notation mathématique quand c'est possible, sinon en texte (tableaux de conversion,
    notation mathématique désactivée). ``text()`` : le contenu en texte, comme avant."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("results")
        self.setStyleSheet("#results { background: #eef3f7; }")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(6, 3, 6, 3)
        self._layout.setSpacing(2)
        self._text = ""
        self._key = None
        self.hide()

    def text(self) -> str:
        return self._text

    def show_results(self, text: str, rows: list[tuple[int, str, str | None]],
                     math: bool) -> None:
        """``text`` : tout en texte (HTML si coloré) ; ``rows`` : (ligne, texte, LaTeX)."""
        self._text = text
        key = (text, tuple(rows), math)
        if key == self._key:
            return
        self._key = key
        while self._layout.count():
            item = self._layout.takeAt(0)
            if widget := item.widget():
                widget.setParent(None)   # retiré tout de suite (deleteLater attend la boucle)
                widget.deleteLater()
        if not math:
            label = QLabel(text)
            label.setStyleSheet(ROW_STYLE)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self._layout.addWidget(label)
        else:
            for number, row_text, latex in rows:
                formula = formula_widget(latex)
                row = QWidget()
                line = QHBoxLayout(row)
                line.setContentsMargins(0, 0, 0, 0)
                arrow = QLabel(f"L{number} ⟶" if formula else
                               f"L{number} ⟶ " + row_text.replace("\n", "\n    "))
                arrow.setStyleSheet(ROW_STYLE)
                arrow.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                line.addWidget(arrow, 0, Qt.AlignmentFlag.AlignVCenter)
                if formula:
                    formula.setToolTip(row_text)   # le texte, pour le recopier
                    line.addWidget(formula, 1)
                else:
                    line.addStretch(1)
                self._layout.addWidget(row)
        self.setVisible(bool(rows))

