"""Vue 2D : courbes y = f(x), recalculées à chaque zoom / déplacement, et courbes
paramétrées c(t) = [x, y], avec leur point mobile et ses ombres sur les axes."""

from __future__ import annotations

import math

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QApplication

from grapher.document import FunctionDef

SAMPLES = 2000
AUTO_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
               "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"]
PEN_STYLES = {
    "plein": Qt.PenStyle.SolidLine,
    "tirets": Qt.PenStyle.DashLine,
    "pointilles": Qt.PenStyle.DotLine,
}


def format_coord(value: float, pixel: float) -> str:
    """Arrondit à la précision d'un pixel : 1.2345678 -> « 1.23 » si un pixel vaut 0,01."""
    decimals = max(0, math.ceil(-math.log10(pixel))) if pixel > 0 else 3
    text = f"{value:.{min(decimals, 10)}f}"
    return "0" if text.lstrip("-").strip("0.") == "" else text


def nearest_point(
    curves: list[tuple[np.ndarray, np.ndarray]], x: float, y: float, px: float, py: float
) -> tuple[int, float, float] | None:
    """Point de courbe le plus proche de (x, y), distance mesurée en pixels.

    ``px`` / ``py`` : taille d'un pixel en unités du graphique. Renvoie
    (indice de la courbe, x, y) ou None si aucune courbe n'a de point défini.
    """
    best = None
    for index, (xs, ys) in enumerate(curves):
        if xs is None or len(xs) == 0:
            continue
        d2 = ((xs - x) / px) ** 2 + ((ys - y) / py) ** 2
        if np.all(np.isnan(d2)):
            continue
        i = int(np.nanargmin(d2))
        if best is None or d2[i] < best[0]:
            best = (d2[i], index, float(xs[i]), float(ys[i]))
    return None if best is None else best[1:]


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
        # Courbes paramétrées mobiles : (fonction, point, ombres [verticale, horizontale,
        # points sur les axes] ou None).
        self._mobiles: list[tuple[FunctionDef, pg.ScatterPlotItem, list | None]] = []
        self._parametric_names: tuple[str, ...] = ()   # pour cadrer la vue à leur arrivée
        self.time = 0.0   # instant t des courbes animées
        self.getViewBox().sigRangeChanged.connect(self._refresh)

        # Réticule et coordonnées sous la souris (le pointeur est masqué).
        # Maj enfoncée : mode aimant, le réticule colle à la courbe la plus proche.
        cross_pen = pg.mkPen((120, 120, 120), width=1, style=Qt.PenStyle.DashLine)
        self._vline = pg.InfiniteLine(angle=90, pen=cross_pen, movable=False)
        self._hline = pg.InfiniteLine(angle=0, pen=cross_pen, movable=False)
        self._coords = pg.TextItem(color="k", fill=(255, 255, 255, 230))
        self._marker = pg.ScatterPlotItem(size=10, pen=pg.mkPen("w", width=1.5))
        for item in (self._vline, self._hline, self._marker, self._coords):
            item.setZValue(100)
            self.addItem(item, ignoreBounds=True)
        self._show_cursor(False)
        self._last_scene_pos = None
        self.scene().sigMouseMoved.connect(self._on_mouse_moved)
        # Maj appuyée / relâchée sans bouger la souris : on met à jour quand même.
        QApplication.instance().installEventFilter(self)

    def set_functions(self, functions: list[FunctionDef]) -> None:
        for _, item in self._curves:
            self.removeItem(item)  # retire aussi l'entrée de la légende
        for _, point, shadows in self._mobiles:
            for extra in [point, *(shadows or [])]:
                self.removeItem(extra)
        self._curves, self._mobiles = [], []
        for i, func in enumerate(functions):
            color = func.style.color or AUTO_COLORS[i % len(AUTO_COLORS)]
            pen = pg.mkPen(color, width=func.style.width, style=PEN_STYLES[func.style.line])
            item = self.plot(pen=pen, name=func.display_label, connect="finite")
            self._curves.append((func, item))
            if func.expression.is_parametric:
                self._add_parametric(func, item, color)
        self._frame_parametric()
        self._refresh()

    # --- courbes paramétrées ----------------------------------------------

    def _add_parametric(self, func: FunctionDef, item: pg.PlotDataItem, color: str) -> None:
        """La courbe entière (t de début à fin), puis son point mobile et ses ombres."""
        t = np.linspace(func.style.start, func.style.end, SAMPLES)
        item.setData(*func.expression.evaluate_xy(t))
        if not func.style.mobile:
            return
        point = pg.ScatterPlotItem(size=12, brush=pg.mkBrush(color), pen=pg.mkPen("w", width=2))
        point.setZValue(50)
        self.addItem(point, ignoreBounds=True)
        shadows = None
        if func.style.shadows:
            dashed = pg.mkPen(color, width=1.5, style=Qt.PenStyle.DashLine)
            shadows = [pg.PlotDataItem(pen=dashed), pg.PlotDataItem(pen=dashed),
                       pg.ScatterPlotItem(size=8, brush=pg.mkBrush(color), pen=None)]
            for extra in shadows:
                extra.setZValue(40)
                self.addItem(extra, ignoreBounds=True)
        self._mobiles.append((func, point, shadows))

    def mobile_position(self, func: FunctionDef) -> tuple[float, float, float]:
        """(t, x, y) du point mobile à l'instant de l'animation : il parcourt t de début
        à fin, puis recommence."""
        start, end = func.style.start, func.style.end
        t = start + math.fmod(self.time, end - start)
        xs, ys = func.expression.evaluate_xy(np.array([t]))
        return t, float(xs[0]), float(ys[0])

    def _update_mobiles(self) -> None:
        for func, point, shadows in self._mobiles:
            _, x, y = self.mobile_position(func)
            defined = np.isfinite(x) and np.isfinite(y)
            point.setData([x] if defined else [], [y] if defined else [])
            if shadows:
                vertical, horizontal, feet = shadows
                if defined:   # ombre sur l'axe horizontal (x) et sur l'axe vertical (y)
                    vertical.setData([x, x], [0, y])
                    horizontal.setData([0, x], [y, y])
                    feet.setData([x, 0], [0, y])
                else:
                    for extra in shadows:
                        extra.setData([], [])

    def _frame_parametric(self) -> None:
        """Repère orthonormé (un cercle reste rond) dès qu'une courbe paramétrée est
        tracée ; la vue est cadrée sur elles quand elles apparaissent."""
        parametric = [(f, item) for f, item in self._curves if f.expression.is_parametric]
        names = tuple(sorted(f.name for f, _ in parametric))
        self.getViewBox().setAspectLocked(bool(parametric), ratio=1)
        if names and names != self._parametric_names:
            xs = np.concatenate([item.getData()[0] for _, item in parametric])
            ys = np.concatenate([item.getData()[1] for _, item in parametric])
            if np.isfinite(xs).any() and np.isfinite(ys).any():
                # On garde l'origine en vue : les ombres tombent sur les axes.
                left, right = min(np.nanmin(xs), 0), max(np.nanmax(xs), 0)
                bottom, top = min(np.nanmin(ys), 0), max(np.nanmax(ys), 0)
                self.getViewBox().setRange(xRange=(left, right), yRange=(bottom, top),
                                           padding=0.15)
        self._parametric_names = names

    def set_time(self, t: float) -> None:
        """Nouvel instant de l'animation : seules les courbes animées sont recalculées."""
        self.time = t
        self._refresh(only_animated=True)
        self._update_mobiles()
        if self._last_scene_pos is not None:   # l'étiquette suit la courbe qui bouge
            self._on_mouse_moved(self._last_scene_pos)

    # --- coordonnées sous la souris -----------------------------------------

    def _show_cursor(self, visible: bool) -> None:
        for item in (self._vline, self._hline, self._coords):
            item.setVisible(visible)
        if not visible:
            self._marker.setVisible(False)
        # Au-dessus du graphique, seul le réticule sert de pointeur.
        if visible:
            self.viewport().setCursor(Qt.CursorShape.BlankCursor)
        else:
            self.viewport().unsetCursor()

    def leaveEvent(self, event) -> None:
        self._last_scene_pos = None
        self._show_cursor(False)
        super().leaveEvent(event)

    def eventFilter(self, obj, event) -> bool:
        if (event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)
                and event.key() == Qt.Key.Key_Shift
                and self._last_scene_pos is not None):
            self._on_mouse_moved(self._last_scene_pos)
        return False

    @staticmethod
    def _magnet_on() -> bool:
        return bool(QApplication.queryKeyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)

    def _on_mouse_moved(self, scene_pos) -> None:
        vb = self.getViewBox()
        if not vb.sceneBoundingRect().contains(scene_pos):
            self._last_scene_pos = None
            self._show_cursor(False)
            return
        self._last_scene_pos = scene_pos
        point = vb.mapSceneToView(scene_pos)
        x, y = point.x(), point.y()
        (xmin, xmax), (ymin, ymax) = vb.viewRange()
        px = (xmax - xmin) / (vb.width() or 1)
        py = (ymax - ymin) / (vb.height() or 1)

        snapped = None
        if self._magnet_on():
            snapped = nearest_point(
                [item.getData() for _, item in self._curves], x, y, px, py
            )

        if snapped is None:
            text = f"x = {format_coord(x, px)} ; y = {format_coord(y, py)}"
            border = pg.mkPen((160, 160, 160))
            self._marker.setVisible(False)
        else:
            index, x, y = snapped
            func, item = self._curves[index]
            color = item.opts["pen"].color()
            if func.expression.is_parametric:
                text = f"{func.name} : x = {format_coord(x, px / 10)} ; y = {format_coord(y, py / 10)}"
            else:
                at = (f"{format_coord(x, px)}, t = {self.time:.2f}" if func.expression.is_animated
                      else format_coord(x, px))
                text = f"{func.name}({at}) = {format_coord(y, py / 10)}"
            border = pg.mkPen(color, width=2)
            self._marker.setData([x], [y], brush=pg.mkBrush(color))
            self._marker.setVisible(True)

        self._vline.setPos(x)
        self._hline.setPos(y)
        self._coords.border = border
        self._coords.setText(text)
        self._coords.update()
        # Étiquette en haut à droite du point, basculée près des bords.
        right = (x - xmin) / (xmax - xmin) > 0.75
        top = (y - ymin) / (ymax - ymin) > 0.9
        self._coords.setAnchor((1.05 if right else -0.05, -0.1 if top else 1.1))
        self._coords.setPos(x, y)
        self._show_cursor(True)

    def _refresh(self, *_, only_animated: bool = False):
        (xmin, xmax), (ymin, ymax) = self.getViewBox().viewRange()
        x = np.linspace(xmin, xmax, SAMPLES)
        for func, item in self._curves:
            if func.expression.is_parametric:
                continue   # calculée une fois pour toutes (ne dépend pas de la vue)
            if only_animated and not func.expression.is_animated:
                continue
            y = func.expression.evaluate(x, t=self.time)
            # Coupe la courbe aux asymptotes (tan(x), 1/x…) : entre deux points
            # voisins, elle change de signe en traversant tout l'écran.
            with np.errstate(invalid="ignore"):
                jumps = (y[:-1] * y[1:] < 0) & (np.abs(np.diff(y)) > ymax - ymin)
            y[1:][jumps] = np.nan
            item.setData(x, y)
