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
from PySide6.QtWidgets import QSizePolicy, QWidget

FONT_SIZE = 20       # taille du texte mathématique (pixels)
PADDING = 8
MAX_HEIGHT = 170     # au-delà, la formule est réduite pour tenir


@lru_cache(maxsize=256)
def render_svg(latex: str) -> bytes | None:
    """Le SVG de la formule, ou None si ziamath ne sait pas la dessiner."""
    try:
        import ziamath
        ziamath.config.svg2 = False   # SVG 1.1 : ce que QtSvg sait afficher
        return ziamath.Latex(latex, size=FONT_SIZE).svg().encode()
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
