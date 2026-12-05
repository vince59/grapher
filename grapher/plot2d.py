"""Vue 2D : courbes y = f(x), recalculées à chaque zoom / déplacement."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt

from grapher.document import FunctionDef

SAMPLES = 2000
AUTO_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
               "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"]
PEN_STYLES = {
    "plein": Qt.PenStyle.SolidLine,
    "tirets": Qt.PenStyle.DashLine,
    "pointilles": Qt.PenStyle.DotLine,
}


class Plot2D(pg.PlotWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackground("w")
        self.plotItem.hideButtons()
        self.showGrid(x=True, y=True, alpha=0.3)
        self.setLabel("bottom", "x")
        self.setLabel("left", "y")
        self.addLine(x=0, pen=pg.mkPen("k", width=1))
        self.addLine(y=0, pen=pg.mkPen("k", width=1))
        self.setXRange(-10, 10)
        self.setYRange(-5, 5)
        self.addLegend(offset=(10, 10), labelTextColor="k", brush=(255, 255, 255, 200))

        self._curves: list[tuple[FunctionDef, pg.PlotDataItem]] = []
        self.getViewBox().sigRangeChanged.connect(self._refresh)

    def set_functions(self, functions: list[FunctionDef]) -> None:
        for _, item in self._curves:
            self.removeItem(item)  # retire aussi l'entrée de la légende
        self._curves = []
        for i, func in enumerate(functions):
            color = func.style.color or AUTO_COLORS[i % len(AUTO_COLORS)]
            pen = pg.mkPen(color, width=func.style.width, style=PEN_STYLES[func.style.line])
            item = self.plot(pen=pen, name=func.label, connect="finite")
            self._curves.append((func, item))
        self._refresh()

    def _refresh(self, *_):
        (xmin, xmax), (ymin, ymax) = self.getViewBox().viewRange()
        x = np.linspace(xmin, xmax, SAMPLES)
        for func, item in self._curves:
            y = func.expression.evaluate(x)
            # Coupe la courbe aux asymptotes (tan(x), 1/x…) : entre deux points
            # voisins, elle change de signe en traversant tout l'écran.
            with np.errstate(invalid="ignore"):
                jumps = (y[:-1] * y[1:] < 0) & (np.abs(np.diff(y)) > ymax - ymin)
            y[1:][jumps] = np.nan
            item.setData(x, y)
