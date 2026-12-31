"""Vue 2D : courbes y = f(x), recalculées à chaque zoom / déplacement, et courbes
paramétrées c(t) = [x, y], avec leur point mobile et ses ombres sur les axes."""

from __future__ import annotations

import math
import re
from html import escape

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QApplication, QToolButton

from grapher.complexview import expand, phase_colors, view_of
from grapher.document import FunctionDef

SAMPLES = 2000
PHASE_BARS = 400   # bandes colorées sous |ψ|² (vue phase) : assez fin, et rapide à animer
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


def point_label(name: str) -> str:
    """Le nom d'un point, en HTML : z_K -> z avec K en indice."""
    match = re.fullmatch(r"([^\W\d_]+)_(\w+)('*)", name)
    if not match:
        return escape(name)
    head, index, primes = match.groups()
    return f"{escape(head)}{primes}<sub>{escape(index)}</sub>"


def arrow_points(x0: float, y0: float, x1: float, y1: float,
                 head: float) -> tuple[list[float], list[float]]:
    """Une flèche de (x0, y0) à (x1, y1) : le trait, puis les deux branches de la
    pointe (longueur ``head``), séparés par NaN (connect="finite")."""
    length = math.hypot(x1 - x0, y1 - y0)
    if length == 0:
        return [x0], [y0]
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    branches = []
    for angle in (math.radians(25), -math.radians(25)):
        cos, sin = math.cos(angle), math.sin(angle)
        bx, by = ux * cos - uy * sin, ux * sin + uy * cos
        branches.append((x1 - head * bx, y1 - head * by))
    (ax, ay), (bx, by) = branches
    return [x0, x1, np.nan, ax, x1, bx], [y0, y1, np.nan, ay, y1, by]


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


def readable_heights(y: np.ndarray, width: float) -> tuple[float, float] | None:
    """Les hauteurs (bas, haut) à montrer pour lire une courbe sans bornes, tracée sur
    une largeur ``width`` ; None si elle n'est définie nulle part.

    En général, tout ce qu'elle atteint (sans les pics des asymptotes). Mais x⁴ - 5x² + 4
    monte à 9504 en x = 10 : ses creux et sa bosse, entre -2,25 et 4, seraient écrasés
    sur l'axe. On cadre alors sur eux, et la courbe sort par le haut."""
    values = y[np.isfinite(y)]
    if not values.size:
        return None
    bottom, low, middle, high, top = (float(v) for v in np.percentile(values, [1, 25, 50, 75, 99]))
    full = top - bottom
    # Creux et bosses : là où la courbe change de sens (les écarts d'arrondi ne comptent pas).
    with np.errstate(invalid="ignore"):
        steps = np.diff(y)
        # Les paliers sont sautés : un sommet peut tomber entre deux points de même hauteur.
        moving = np.flatnonzero(~(np.abs(steps) <= 1e-12 * np.abs(values).max()))
        turns = y[moving[1:]][steps[moving[:-1]] * steps[moving[1:]] < 0]
    if turns.size:
        lowest, highest = float(turns.min()), float(turns.max())
        relief = highest - lowest
        if 1e-6 * full < relief < 0.1 * full:
            return lowest - 0.4 * relief, highest + 0.4 * relief
    elif full > width and high - low < 0.05 * full:
        # Sans relief, mais presque partout collée à l'axe (e^x) : autant d'unités en
        # hauteur qu'en largeur, autour de la valeur la plus courante.
        return max(bottom, middle - width / 2), min(top, middle + width / 2)
    return bottom, top


DOTS_MAX = 60   # au-delà, les points d'un vecteur tracé se fondent dans la courbe

class Plot2D(pg.PlotWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setBackground("w")
        self.plotItem.hideButtons()
        self.showGrid(x=True, y=True, alpha=0.3)
        self.setLabel("bottom", "x")
        self.setLabel("left", "y")
        for side in ("bottom", "left"):   # 0.2 reste 0.2, pas « 200 (x0.001) »
            self.getAxis(side).enableAutoSIPrefix(False)
        self.addLine(x=0, pen=pg.mkPen("k", width=1))
        self.addLine(y=0, pen=pg.mkPen("k", width=1))
        self.setXRange(-10, 10)
        self.setYRange(-5, 5)
        self.addLegend(offset=(10, 10), labelTextColor="k", brush=(255, 255, 255, 200))

        self._curves: list[tuple[FunctionDef, pg.PlotDataItem]] = []
        # Courbes paramétrées mobiles : (fonction, point, ombres [verticale, horizontale,
        # points sur les axes] ou None).
        self._mobiles: list[tuple[FunctionDef, pg.ScatterPlotItem, list | None,
                                  pg.PlotDataItem | None]] = []
        self._areas: list[pg.PlotDataItem] = []   # aires coloriées sous les courbes
        # Vue « phase » d'une fonction complexe : (fonction, bandes colorées sous |ψ|²).
        self._phases: list[tuple[FunctionDef, pg.BarGraphItem]] = []
        self._parametric_names: tuple[str, ...] = ()
        self._area_keys: tuple = ()   # aires et intervalles tracés, pour cadrer la vue à leur arrivée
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

        # Bouton en haut à droite : cadre la vue pour que les courbes tiennent dans l'écran.
        self.fit_button = QToolButton(self)
        self.fit_button.setText("⤢ Recentrer")
        self.fit_button.setToolTip("Recentrer : les courbes tiennent dans l'écran (Ctrl+0)")
        self.fit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fit_button.setStyleSheet(
            "QToolButton { background: rgba(255, 255, 255, 220); border: 1px solid #bbb;"
            " border-radius: 4px; padding: 3px 8px; color: black; }"
            "QToolButton:hover { background: #e8f0fe; border-color: #6a9be0; }")
        self.fit_button.clicked.connect(self.fit_curves)
        self.fit_button.adjustSize()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "fit_button"):   # appelé dès la construction, avant le bouton
            self.fit_button.move(self.width() - self.fit_button.width() - 10, 10)

    def fit_curves(self) -> None:
        """Cadre la vue sur les courbes tracées. En largeur : les intervalles, aires et
        courbes paramétrées s'il y en a (une courbe y = f(x) sans bornes n'a pas de fin),
        sinon la largeur actuelle ; en hauteur : tout ce que les courbes atteignent sur
        cette largeur (sans les pics des asymptotes, comme 1/x près de 0), ou, sans bornes,
        de quoi lire leur relief (voir ``readable_heights``)."""
        if not self._curves:
            self.getViewBox().setRange(xRange=(-10, 10), yRange=(-5, 5), padding=0)
            return
        ends: list[float] = []
        ys: list[np.ndarray] = []
        placed: list[float] = []   # abscisses des points et des segments
        for func, item in self._curves:
            if func.expression.is_parametric:
                xs, yp = item.getData()
                if xs is not None:
                    (placed if func.is_figure else ends).extend(
                        float(v) for v in xs[np.isfinite(xs)])
                    ys.append(np.asarray(yp, dtype=float))
            else:
                ends += [*(func.style.domain or ()), *(func.style.area or ())]
        if placed and (ends or all(f.is_figure for f, _ in self._curves)):
            ends += placed
            if len(ends) == len(placed):   # rien que des points : l'origine reste en vue
                ends.append(0.0)
                ys.append(np.zeros(1))
        if ends:
            left, right = min(ends), max(ends)
        else:   # une courbe sans bornes : la largeur actuelle, points compris
            left, right = self.getViewBox().viewRange()[0]
            left, right = min([left, *placed]), max([right, *placed])
        if right - left < 1e-9:
            left, right = left - 1, right + 1
        curve_ys = []
        for func, _ in self._curves:
            if func.expression.is_parametric:
                continue
            low_x, high_x = left, right
            if func.style.domain:
                low_x, high_x = max(left, func.style.domain[0]), min(right, func.style.domain[1])
                if low_x >= high_x:
                    continue
            x = np.linspace(low_x, high_x, SAMPLES)
            with np.errstate(all="ignore"):
                y = np.asarray(func.expression.evaluate(x, t=self.time), dtype=float)
            y = np.array(np.broadcast_to(y, x.shape))
            if ends:
                curve_ys.append(y)
            elif heights := readable_heights(y, right - left):
                ys.append(np.array(heights))
        bottom = top = None
        if curve_ys:
            values = np.concatenate(curve_ys)
            values = values[np.isfinite(values)]
            if values.size:
                bottom, top = (float(v) for v in np.percentile(values, [1, 99]))
        for yp in ys:   # courbes paramétrées, en entier, et hauteurs des courbes sans bornes
            yp = yp[np.isfinite(yp)]
            if yp.size:
                bottom = float(yp.min()) if bottom is None else min(bottom, float(yp.min()))
                top = float(yp.max()) if top is None else max(top, float(yp.max()))
        if bottom is None:
            bottom, top = -5.0, 5.0
        if top - bottom < 1e-9:
            bottom, top = bottom - 1, top + 1
        if ends:   # sinon la largeur ne change pas, même en recentrant plusieurs fois
            margin = 0.05 * (right - left)
            left, right = left - margin, right + margin
        margin = 0.05 * (top - bottom)
        self.getViewBox().setRange(xRange=(left, right), yRange=(bottom - margin, top + margin),
                                   padding=0)

    def set_functions(self, functions: list[FunctionDef]) -> None:
        for _, item in self._curves:
            self.removeItem(item)  # retire aussi l'entrée de la légende
        for _, point, shadows, arrow in self._mobiles:
            for extra in [point, *(shadows or []), *([arrow] if arrow else [])]:
                self.removeItem(extra)
        for item in self._areas:
            self.removeItem(item)
        for _, bars in self._phases:
            self.removeItem(bars)
        self._curves, self._mobiles, self._areas, self._phases = [], [], [], []
        for i, func in enumerate(functions):
            color = func.style.color or AUTO_COLORS[i % len(AUTO_COLORS)]
            # Une fonction complexe devient une ou deux courbes réelles (Re et Im, |ψ|²…).
            parts = expand(func, color)
            for part in parts:
                pen = pg.mkPen(color, width=part.style.width, style=PEN_STYLES[part.style.line])
                item = self.plot(pen=pen, connect="finite",
                                 name=None if part.style.point else part.style.legend
                                 if part.style.segment else part.display_label)
                self._curves.append((part, item))
                if part.expression.is_parametric:
                    self._add_parametric(part, item, color)
            if func.style.stems:   # style: bâtons : un trait de l'axe à chaque nombre
                xs, ys = func.style.samples
                bars = pg.PlotDataItem(np.repeat(xs, 2), np.column_stack([np.zeros_like(ys), ys])
                                       .ravel(), connect="pairs",
                                       pen=pg.mkPen(color, width=max(3.0, func.style.width)))
                self.addItem(bars)
                self._areas.append(bars)
            if func.style.samples is not None and len(func.style.samples[0]) <= DOTS_MAX:
                # Un vecteur tracé en courbe : ses nombres sont des points, qu'on montre.
                xs, ys = func.style.samples
                dots = pg.ScatterPlotItem(xs, ys, size=7, pen=None, brush=pg.mkBrush(color))
                self.addItem(dots)
                self._areas.append(dots)
            if func.style.area:
                self._add_area(parts[0], color)
            if view_of(func) == "phase":
                bars = pg.BarGraphItem(x=[], height=[], width=1, pen=None)
                bars.setZValue(-10)   # sous la courbe |ψ|²
                self.addItem(bars)
                self._phases.append((func, bars))
        self._frame_parametric()
        self._frame_areas()
        self._refresh()

    def _add_area(self, func: FunctionDef, color: str) -> None:
        """Aire sous la courbe entre les deux bornes : pleine au-dessus de l'axe,
        hachurée en dessous (comptée en négatif), avec sa valeur dans la légende."""
        a, b = sorted(func.style.area)
        x = np.linspace(a, b, SAMPLES)
        with np.errstate(all="ignore"):
            y = np.asarray(func.expression.evaluate(x), dtype=float) * np.ones_like(x)
        y = np.where(np.isfinite(y), y, 0.0)
        tint = QColor(color)
        tint.setAlpha(70)
        above = pg.PlotDataItem(x, np.maximum(y, 0), pen=None, fillLevel=0,
                                fillBrush=pg.mkBrush(tint), name=func.style.area_label)
        items = [above]
        if (y < 0).any():
            hatch = QColor(color)
            hatch.setAlpha(170)
            below = pg.PlotDataItem(x, np.minimum(y, 0), pen=None, fillLevel=0,
                                    fillBrush=QBrush(hatch, Qt.BrushStyle.BDiagPattern),
                                    name="hachuré : compté en négatif")
            items.append(below)
        for item in items:
            item.setZValue(-10)   # sous les courbes
            self.addItem(item)
            self._areas.append(item)

    # --- courbes paramétrées ----------------------------------------------

    def _add_parametric(self, func: FunctionDef, item: pg.PlotDataItem, color: str) -> None:
        """La courbe entière (t de début à fin), puis son point mobile et ses ombres."""
        if func.is_figure:
            ends = np.array([1.0]) if func.style.point else np.array([0.0, 1.0])
            item.setData(*func.expression.evaluate_xy(ends))
            if func.style.point:
                self._add_point(func, item, color)
            return
        if func.style.vector:   # trace(z) : une flèche de son départ (l'origine) à départ + z
            xs, ys = func.expression.evaluate_xy(np.array([1.0]))
            x, y = float(xs[0]), float(ys[0])
            x0, y0 = func.style.origin
            if np.isfinite(x) and np.isfinite(y):
                item.setData(*arrow_points(x0, y0, x0 + x, y0 + y, 0.15 * math.hypot(x, y)))
            return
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
        arrow = None
        if func.style.velocity:
            # Le vecteur vitesse : un trait et deux branches de pointe (NaN entre les morceaux).
            arrow = pg.PlotDataItem(pen=pg.mkPen(color, width=2.5), connect="finite",
                                    name=f"{func.name}'(t) : la vitesse")
            arrow.setZValue(45)
            self.addItem(arrow)
        self._mobiles.append((func, point, shadows, arrow))

    def _add_point(self, func: FunctionDef, item: pg.PlotDataItem, color: str) -> None:
        """place(A) : la marque du point, et son nom à côté : en haut à droite, ou à
        l'opposé des segments qui partent de ce point."""
        xs, ys = item.getData()
        cross = func.style.mark == "croix"
        mark = pg.ScatterPlotItem(xs, ys, size=11 if cross else 9, symbol="x" if cross else "o",
                                  pen=pg.mkPen(color if cross else "w", width=1),
                                  brush=pg.mkBrush(color), name=func.style.legend)
        mark.setZValue(30)
        self.addItem(mark, ignoreBounds=True)
        self._areas.append(mark)
        if func.style.name:
            label = pg.TextItem(html=f'<span style="color:{color}; font-size:12pt">'
                                     f'{point_label(func.style.name)}</span>',
                                anchor=self._label_anchor(float(xs[0]), float(ys[0])))
            label.setPos(float(xs[0]), float(ys[0]))
            label.setZValue(31)
            self.addItem(label, ignoreBounds=True)
            self._areas.append(label)

    def _label_anchor(self, x: float, y: float) -> tuple[int, int]:
        """Le coin du nom posé sur le point (0, 1 : le nom est en haut à droite)."""
        dx = dy = 0.0   # direction moyenne des segments qui partent du point
        for func, item in self._curves:   # les segments sont dessinés avant les points
            if not func.style.segment:
                continue
            xs, ys = item.getData()
            for here, there in ((0, 1), (1, 0)):
                length = math.hypot(xs[1] - xs[0], ys[1] - ys[0])
                if length and math.hypot(xs[here] - x, ys[here] - y) < 1e-9 * (1 + length):
                    dx += (xs[there] - x) / length
                    dy += (ys[there] - y) / length
        return (1 if dx > 1e-9 else 0), (0 if dy > 1e-9 else 1)

    def mobile_position(self, func: FunctionDef) -> tuple[float, float, float]:
        """(t, x, y) du point mobile à l'instant de l'animation : il parcourt t de début
        à fin, puis recommence."""
        start, end = func.style.start, func.style.end
        t = start + math.fmod(self.time, end - start)
        xs, ys = func.expression.evaluate_xy(np.array([t]))
        return t, float(xs[0]), float(ys[0])

    def _update_mobiles(self) -> None:
        for func, point, shadows, arrow in self._mobiles:
            t, x, y = self.mobile_position(func)
            if arrow is not None:
                self._draw_velocity(func, arrow, t, x, y)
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

    def _draw_velocity(self, func: FunctionDef, arrow: pg.PlotDataItem,
                       t: float, x: float, y: float) -> None:
        """La flèche c'(t) × échelle, partant du point (x, y)."""
        vxs, vys = func.expression.evaluate_velocity(np.array([t]))
        vx, vy = float(vxs[0]) * func.style.velocity, float(vys[0]) * func.style.velocity
        length = math.hypot(vx, vy)
        if not (np.isfinite(x) and np.isfinite(y) and math.isfinite(length)) or length == 0:
            arrow.setData([], [])   # point à l'arrêt (ou non défini) : pas de flèche
            return
        (xmin, xmax), _ = self.getViewBox().viewRange()
        head = min(0.3 * length, 0.035 * (xmax - xmin))
        arrow.setData(*arrow_points(x, y, x + vx, y + vy, head))

    def _frame_parametric(self) -> None:
        """Repère orthonormé (un cercle reste rond) dès qu'une courbe paramétrée est
        tracée ; la vue est cadrée sur elles quand elles apparaissent."""
        # Des points posés sur une courbe y = f(x) ne changent ni son repère ni son cadrage.
        alone = all(f.expression.is_parametric for f, _ in self._curves)
        parametric = [(f, item) for f, item in self._curves
                      if f.expression.is_parametric and (alone or not f.is_figure)]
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

    def _frame_areas(self) -> None:
        """Quand une aire ou un intervalle apparaît (ou change de bornes), la vue est cadrée
        dessus : de la plus petite à la plus grande borne, à la hauteur des courbes tracées
        sur cet intervalle (origine comprise). Rien si une courbe paramétrée impose son
        cadrage."""
        bounded = [f for f, _ in self._curves
                   if not f.expression.is_parametric and (f.style.area or f.style.domain)]
        keys = tuple((f.label, f.style.area, f.style.domain) for f in bounded)
        changed = keys != self._area_keys
        self._area_keys = keys
        if not bounded or not changed or self._parametric_names:
            return
        ends = [v for f in bounded for v in (*(f.style.area or ()), *(f.style.domain or ()))]
        left, right = min(ends), max(ends)
        ys = []
        for func, _ in self._curves:
            if func.expression.is_parametric:
                continue
            low_x, high_x = left, right
            if func.style.domain:
                low_x, high_x = max(left, func.style.domain[0]), min(right, func.style.domain[1])
                if low_x >= high_x:
                    continue
            x = np.linspace(low_x, high_x, SAMPLES)
            with np.errstate(all="ignore"):
                y = np.asarray(func.expression.evaluate(x, t=self.time), dtype=float)
            ys.append(np.broadcast_to(y, x.shape)[np.isfinite(np.broadcast_to(y, x.shape))])
        values = np.concatenate(ys) if ys else np.array([])
        if values.size:
            # Les asymptotes (1/x près de 0) ne doivent pas écraser le reste du dessin.
            low, high = np.percentile(values, [1, 99])
        else:
            low, high = 0.0, 1.0
        bottom, top = min(low, 0.0), max(high, 0.0)
        if top - bottom < 1e-9:
            bottom, top = bottom - 1, top + 1
        self.getViewBox().setRange(xRange=(min(left, 0.0), max(right, 0.0)),
                                   yRange=(bottom, top), padding=0.1)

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
        view_x = np.linspace(xmin, xmax, SAMPLES)
        for func, item in self._curves:
            if func.expression.is_parametric:
                continue   # calculée une fois pour toutes (ne dépend pas de la vue)
            if only_animated and not func.expression.is_animated:
                continue
            if func.style.stems:   # les bâtons remplacent la ligne brisée
                item.setData([], [])
                continue
            x = view_x
            if func.style.domain:   # intervalle: a à b : rien en dehors
                left, right = max(xmin, func.style.domain[0]), min(xmax, func.style.domain[1])
                if left >= right:
                    item.setData([], [])
                    continue
                x = np.linspace(left, right, SAMPLES)
            y = np.array(np.broadcast_to(func.expression.evaluate(x, t=self.time), x.shape),
                         dtype=float)
            # Coupe la courbe aux asymptotes (tan(x), 1/x…) : entre deux points
            # voisins, elle change de signe en traversant tout l'écran.
            with np.errstate(invalid="ignore"):
                jumps = (y[:-1] * y[1:] < 0) & (np.abs(np.diff(y)) > ymax - ymin)
            y[1:][jumps] = np.nan
            item.setData(x, y)
        self._refresh_phases(xmin, xmax, only_animated)

    def _refresh_phases(self, xmin: float, xmax: float, only_animated: bool) -> None:
        """Vue phase : sous |ψ|², des bandes verticales coloriées selon l'angle de ψ."""
        for func, bars in self._phases:
            if only_animated and not func.expression.is_animated:
                continue
            left, right = xmin, xmax
            if func.style.domain:
                left, right = max(xmin, func.style.domain[0]), min(xmax, func.style.domain[1])
            if left >= right:
                bars.setOpts(x=[], height=[])
                continue
            x = np.linspace(left, right, PHASE_BARS)
            z = func.expression.evaluate_complex(x, t=self.time)
            height = np.where(np.isfinite(z), np.abs(z) ** 2, 0.0)
            brushes = [pg.mkBrush(*c) for c in phase_colors(z)]
            bars.setOpts(x=x, height=height, width=(right - left) / (PHASE_BARS - 1),
                         brushes=brushes, pen=None)
