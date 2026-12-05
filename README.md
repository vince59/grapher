# grapher

Traceur de fonctions mathématiques : courbes 2D `y = f(x)` et surfaces 3D `z = f(x, y)`.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

## Lancer

```powershell
.\.venv\Scripts\python -m grapher
```

Tapez une formule puis Entrée :

| Saisie | Résultat |
|---|---|
| `sin(x)`, `y = x^2 - 3x`, `2 sin x cos x` | courbe 2D (zoom molette, déplacement clic-glisser) |
| `z = sin(x) * cos(y)`, `sqrt(x^2 + y^2)` | surface 3D (rotation clic-glisser, zoom molette) |

Fonctions : `sin cos tan asin acos atan sinh cosh tanh exp log ln sqrt abs floor ceil`, constantes `pi` et `e`.

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

## Structure

- `grapher/expression.py` : texte → fonction NumPy (via SymPy), détection 2D / 3D
- `grapher/plot2d.py` : vue 2D (PyQtGraph)
- `grapher/plot3d.py` : vue 3D OpenGL (PyQtGraph.opengl)
- `grapher/app.py` : fenêtre principale (PySide6)
