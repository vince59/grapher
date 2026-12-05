"""Vue 2D : courbe y = f(x), recalculée à chaque zoom / déplacement."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg

from grapher.expression import Expression

SAMPLES = 2000


class Plot2D(pg.PlotWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackground("w")
        self.showGrid(x=True, y=True, alpha=0.3)
        self.setLabel("bottom", "x")
        self.setLabel("left", "y")
        self.addLine(x=0, pen=pg.mkPen("k", width=1))
        self.addLine(y=0, pen=pg.mkPen("k", width=1))
        self.setXRange(-10, 10)
        self.setYRange(-5, 5)

        self._curve = self.plot(pen=pg.mkPen("#1f77b4", width=2), connect="finite")
        self._expression: Expression | None = None
        self.getViewBox().sigXRangeChanged.connect(self._refresh)

    def set_expression(self, expression: Expression) -> None:
        self._expression = expression
        self._refresh()

    def _refresh(self, *_):
        if self._expression is None:
            return
        xmin, xmax = self.getViewBox().viewRange()[0]
        x = np.linspace(xmin, xmax, SAMPLES)
        y = self._expression.evaluate(x)
        # Coupe la courbe aux discontinuités brutales (ex. tan(x) aux asymptotes).
        jumps = np.abs(np.diff(y)) > 50 * (np.nanstd(y) or 1)
        y[1:][jumps] = np.nan
        self._curve.setData(x, y)
