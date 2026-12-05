"""Vue 3D : surfaces z = f(x, y) rendues en OpenGL (rotation à la souris)."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
import pyqtgraph.opengl as gl
from PySide6.QtGui import QColor

from grapher.document import FunctionDef

RANGE = 5.0   # domaine affiché : [-RANGE, RANGE]²
SAMPLES = 150


class Plot3D(gl.GLViewWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackgroundColor("w")
        self.setCameraPosition(distance=25, elevation=30, azimuth=45)

        grid = gl.GLGridItem(color=(0, 0, 0, 60))
        grid.setSize(2 * RANGE, 2 * RANGE)
        grid.setSpacing(1, 1)
        self.addItem(grid)

        axes = gl.GLAxisItem()
        axes.setSize(RANGE, RANGE, RANGE)
        self.addItem(axes)

        self._surfaces: list[gl.GLSurfacePlotItem] = []

    def set_functions(self, functions: list[FunctionDef]) -> None:
        for item in self._surfaces:
            self.removeItem(item)
        self._surfaces = [self._make_surface(f) for f in functions]
        for item in self._surfaces:
            self.addItem(item)

    @staticmethod
    def _make_surface(func: FunctionDef) -> gl.GLSurfacePlotItem:
        axis = np.linspace(-RANGE, RANGE, SAMPLES)
        xx, yy = np.meshgrid(axis, axis, indexing="ij")
        z = func.expression.evaluate(xx, yy)

        finite = z[np.isfinite(z)]
        if finite.size == 0:
            z = np.zeros_like(z)
            lo, hi = 0.0, 1.0
        else:
            # Écarte les valeurs extrêmes (pôles) pour garder une surface lisible.
            lo, hi = np.percentile(finite, [1, 99])
            if hi - lo < 1e-9:
                lo, hi = lo - 1, hi + 1
            z = np.clip(np.nan_to_num(z, nan=lo), lo, hi)

        if func.style.color:
            # Couleur unie, ombrée par l'éclairage pour garder le relief lisible.
            color = QColor(func.style.color).getRgbF()
            return gl.GLSurfacePlotItem(x=axis, y=axis, z=z, color=color,
                                        shader="shaded", computeNormals=True)

        colors = pg.colormap.get(func.style.palette).map((z - lo) / (hi - lo), mode="float")
        # Une couleur RGBA par sommet, à plat : pyqtgraph indexe les sommets
        # du maillage en 1D (sa doc annonce (w, h, 4), mais ça plante).
        return gl.GLSurfacePlotItem(x=axis, y=axis, z=z, colors=colors.reshape(-1, 4),
                                    smooth=False)
