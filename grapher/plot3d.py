"""Vue 3D : surfaces z = f(x, y) rendues en OpenGL (rotation à la souris)."""

from __future__ import annotations

import warnings
from html import escape

import numpy as np
import pyqtgraph as pg
import pyqtgraph.opengl as gl
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel

from grapher.document import FunctionDef

# Aux pôles d'une surface sphérique, des triangles aplatis n'ont pas de normale : pyqtgraph
# le signale à chaque image, sans conséquence sur le dessin.
warnings.filterwarnings("ignore", category=RuntimeWarning, module=r"pyqtgraph\.opengl\.MeshData")

RANGE = 5.0   # domaine affiché : [-RANGE, RANGE]²
SAMPLES = 150
# Surfaces sphériques R(θ, φ) : finesse du maillage, taille (la plus grande distance au
# centre est ramenée à SPHERE_SIZE, comme un zoom), couleurs des valeurs positives/négatives.
SPHERE_THETA, SPHERE_PHI = 90, 180
SPHERE_SIZE = 4.0
# Nuages ψ(r, θ, φ) : nombre de points tirés, finesse de la grille de tirage, distance
# jusqu'où l'on cherche l'électron, part de la probabilité montrée (le reste est trop loin).
CLOUD_POINTS = 40000
CLOUD_GRID = (160, 90, 120)   # r, θ, φ
CLOUD_SEARCH = 80.0
CLOUD_SHOWN = 0.99
CLOUD_SLICE = 0.06   # coupe: oui : épaisseur de la tranche (de part et d'autre), part de la portée
POSITIVE = (0.35, 0.65, 0.95, 1.0)
NEGATIVE = (0.98, 0.40, 0.38, 1.0)
CLOUD_POSITIVE = (0.12, 0.47, 0.71, 0.55)
CLOUD_NEGATIVE = (0.84, 0.15, 0.16, 0.55)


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

        # Légende en surimpression (en haut à gauche), comme dans la vue 2D.
        self.legend = QLabel(self)
        self.legend.setStyleSheet(
            "background: rgba(255, 255, 255, 215); border: 1px solid #ccc;"
            "padding: 4px 8px; color: black;"
        )
        self.legend.move(10, 10)
        self.legend.hide()

    def reset_view(self) -> None:
        """La caméra du départ : toute la surface en vue."""
        self.setCameraPosition(pos=pg.Vector(0, 0, 0), distance=25, elevation=30, azimuth=45)

    def set_functions(self, functions: list[FunctionDef]) -> None:
        for item in self._surfaces:
            self.removeItem(item)
        self._surfaces = [self._make_surface(f) for f in functions]
        for item in self._surfaces:
            self.addItem(item)
        self._update_legend(functions)

    def _update_legend(self, functions: list[FunctionDef]) -> None:
        rows = []
        for func in functions:
            if func.style.color:
                swatch = func.style.color
            else:   # palette : on montre sa teinte dominante
                swatch = pg.colormap.get(func.style.palette).map(0.7, mode="qcolor").name()
            label = escape(func.display_label)
            if func.expression.coords == "nuage":
                swatch = func.style.color or "#1f77b4"
                # Une case de la grille vaut 1/scale unités de r (des rayons de Bohr pour l'atome).
                label += (f" <span style='color:#666'>(1 case = r de "
                          f"{1 / func.style.sphere_scale:.3g})</span>")
                if not func.style.color:
                    label += (" <span style='color:#1f77b4'>● +</span>"
                              " <span style='color:#d62728'>● −</span>")
            if func.expression.coords == "spherique":
                swatch = func.style.color or "#1f77b4"
                scale = getattr(func.style, "sphere_scale", 1.0)
                if abs(scale - 1) > 1e-3:
                    label += f" <span style='color:#666'>(agrandi ×{scale:.3g})</span>"
                if not func.style.color:
                    label += (" <span style='color:#1f77b4'>■ +</span>"
                              " <span style='color:#d62728'>■ −</span>")
            rows.append(f'<span style="color:{swatch}; font-size:14pt">■</span>&nbsp;{label}')
        self.legend.setText("<br>".join(rows))
        self.legend.adjustSize()
        self.legend.setVisible(bool(rows))

    @staticmethod
    def _make_surface(func: FunctionDef):
        if func.expression.coords == "spherique":
            return Plot3D._make_spherical(func)
        if func.expression.coords == "nuage":
            return Plot3D._make_cloud(func)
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

    @staticmethod
    def _make_spherical(func: FunctionDef) -> gl.GLMeshItem:
        """R(θ, φ) : dans chaque direction (θ depuis l'axe vertical, φ autour de lui), un point
        à la distance |R|. Bleu là où R est positive, rouge là où elle est négative (le signe
        des lobes d'une orbitale) ; pour un complexe, la teinte suit l'angle."""
        theta = np.linspace(0, np.pi, SPHERE_THETA)
        phi = np.linspace(0, 2 * np.pi, SPHERE_PHI)
        tt, pp = np.meshgrid(theta, phi, indexing="ij")
        with np.errstate(all="ignore"):
            values = np.broadcast_to(func.expression.evaluate_complex(tt, pp)
                                     if hasattr(func.expression, "evaluate_complex")
                                     else func.expression.evaluate(tt, pp), tt.shape)
        values = np.nan_to_num(np.asarray(values, dtype=complex))
        radius = np.abs(values)
        biggest = radius.max()
        scale = SPHERE_SIZE / biggest if biggest > 0 else 1.0
        func.style.sphere_scale = scale   # rappelé dans la légende
        r = radius * scale
        vertices = np.stack([r * np.sin(tt) * np.cos(pp), r * np.sin(tt) * np.sin(pp),
                             r * np.cos(tt)], axis=-1).reshape(-1, 3)
        rows, cols = tt.shape
        index = np.arange(rows * cols).reshape(rows, cols)
        a, b = index[:-1, :-1].ravel(), index[1:, :-1].ravel()
        c, d = index[1:, 1:].ravel(), index[:-1, 1:].ravel()
        faces = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        if func.style.color:
            colors = np.tile(QColor(func.style.color).getRgbF(), (len(vertices), 1))
        elif np.abs(values.imag).max() > 1e-9 * max(biggest, 1e-300):
            hue = (np.angle(values) / (2 * np.pi)) % 1.0
            colors = np.array([QColor.fromHsvF(h, 0.75, 0.95).getRgbF()
                               for h in hue.ravel()])
        else:
            positive = (values.real >= 0).ravel()
            colors = np.where(positive[:, None], POSITIVE, NEGATIVE)
        mesh = gl.MeshData(vertexes=vertices, faces=faces, vertexColors=colors)
        return gl.GLMeshItem(meshdata=mesh, smooth=True, shader="edgeHilight",
                             glOptions="opaque")

    @staticmethod
    def _cloud_points(func: FunctionDef, count: int = CLOUD_POINTS, seed: int = 0):
        """Tire ``count`` positions de l'électron selon la densité |ψ|² : (points (n, 3),
        valeurs de ψ en ces points, distance qui contient CLOUD_SHOWN de la probabilité).
        Chaque case de la grille (r, θ, φ) pèse |ψ|² × son volume, r² sin θ dr dθ dφ."""
        expression = func.expression
        rng = np.random.default_rng(seed)

        def psi(r, theta, phi):
            with np.errstate(all="ignore"):
                values = np.broadcast_to(expression.evaluate_complex(r, theta, phi),
                                         np.broadcast(r, theta, phi).shape)
            return np.nan_to_num(np.asarray(values, dtype=complex))

        # 1. Jusqu'où va l'électron ? La probabilité selon r, sur une grille grossière.
        nr, nt, nphi = CLOUD_GRID
        r = np.linspace(0, CLOUD_SEARCH, 4 * nr + 1)[1:]
        theta = np.linspace(0, np.pi, 24)
        phi = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        rr, tt, pp = np.meshgrid(r, theta, phi, indexing="ij")
        radial = (np.abs(psi(rr, tt, pp)) ** 2 * np.sin(tt)).sum(axis=(1, 2)) * r ** 2
        if not np.isfinite(radial).all() or radial.sum() <= 0:
            return np.zeros((0, 3)), np.zeros(0), 1.0
        cumulative = np.cumsum(radial) / radial.sum()
        reach = r[min(np.searchsorted(cumulative, CLOUD_SHOWN), len(r) - 1)]

        # 2. Le tirage, sur une grille fine jusqu'à cette distance.
        dr, dt, dp = reach / nr, np.pi / nt, 2 * np.pi / nphi
        r = (np.arange(nr) + 0.5) * dr
        theta = (np.arange(nt) + 0.5) * dt
        phi = (np.arange(nphi) + 0.5) * dp
        rr, tt, pp = np.meshgrid(r, theta, phi, indexing="ij")
        weights = (np.abs(psi(rr, tt, pp)) ** 2 * rr ** 2 * np.sin(tt)).ravel()
        if weights.sum() <= 0:
            return np.zeros((0, 3)), np.zeros(0), reach
        cells = rng.choice(weights.size, size=count, p=weights / weights.sum())
        ir, it, ip = np.unravel_index(cells, rr.shape)
        # Une position au hasard dans la case, pour ne pas voir la grille.
        r_ = (ir + rng.random(count)) * dr
        t_ = (it + rng.random(count)) * dt
        p_ = (ip + rng.random(count)) * dp
        points = np.column_stack([r_ * np.sin(t_) * np.cos(p_), r_ * np.sin(t_) * np.sin(p_),
                                  r_ * np.cos(t_)])
        return points, psi(r_, t_, p_), reach

    @staticmethod
    def _make_cloud(func: FunctionDef) -> gl.GLScatterPlotItem:
        """ψ(r, θ, φ) : un nuage de points, serré là où |ψ|² est grand (là où l'électron a le
        plus de chances d'être). Bleu où ψ est positive, rouge où elle est négative."""
        if func.style.cut:
            # Une tranche fine (|y| petit) : l'intérieur du nuage et ses nœuds se voient.
            points, values, reach = Plot3D._cloud_points(func, count=8 * CLOUD_POINTS)
            keep = np.abs(points[:, 1]) < CLOUD_SLICE * reach
            points, values = points[keep], values[keep]
        else:
            points, values, reach = Plot3D._cloud_points(func)
        scale = SPHERE_SIZE / reach if reach > 0 else 1.0
        func.style.sphere_scale = scale
        if func.style.color:
            colors = np.tile(QColor(func.style.color).getRgbF(), (len(points), 1))
        elif len(values) and np.abs(values.imag).max() > 1e-9 * max(np.abs(values).max(), 1e-300):
            hue = (np.angle(values) / (2 * np.pi)) % 1.0
            colors = np.array([QColor.fromHsvF(h, 0.75, 0.9).getRgbF() for h in hue])
        else:
            colors = np.where((values.real >= 0)[:, None], CLOUD_POSITIVE, CLOUD_NEGATIVE)
        item = gl.GLScatterPlotItem(pos=points * scale, color=colors, size=3, pxMode=True)
        item.setGLOptions("translucent")   # « additive » par défaut : blanc sur fond blanc
        return item

