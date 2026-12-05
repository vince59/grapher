# grapher

Traceur de fonctions mathématiques : courbes 2D `y = f(x)` et surfaces 3D `z = f(x, y)`.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

## Lancer

Double-cliquez sur `grapher.bat`, ou :

```powershell
.\.venv\Scripts\python -m grapher [fichier.graph]
```

## Écrire ses fonctions

L'éditeur de gauche décrit les fonctions ; le tracé se met à jour pendant la frappe.
Menu **Fichier** pour enregistrer / ouvrir (fichiers texte `.graph`, Ctrl+S / Ctrl+O).

```
# commentaire
f(x) = sin(x)
    couleur: rouge
    épaisseur: 3
    style: tirets

h(x, y) = sin(x) * cos(y)
    palette: plasma

x^2 - 1        # une formule seule marche aussi
```

- `nom(x) = …` : courbe 2D ; `nom(x, y) = …` : surface 3D.
- Les lignes `propriété: valeur` s'appliquent à la fonction au-dessus.
- Une fonction peut utiliser celles définies **plus haut** :

  ```
  f(x) = sin(x)
  g(x) = cos(x)
  h(x) = f(x) + g(x)
  k(x) = 2 f(3x)             # n'importe quel argument
  s(x, y) = f(x) * g(y)      # des courbes vers une surface
  ```

| Propriété | Pour | Valeurs |
|---|---|---|
| `couleur` | 2D et 3D | `rouge bleu vert orange violet rose marron gris noir jaune cyan blanc`, noms anglais, ou `#rrggbb` |
| `épaisseur` | 2D | nombre (défaut 2) |
| `style` | 2D | `plein`, `tirets`, `pointillés` |
| `palette` | 3D | `viridis plasma inferno magma cividis turbo` (ignorée si `couleur` est donnée) |
| `visible` | 2D et 3D | `oui` / `non` : `non` masque une fonction intermédiaire sans l'empêcher d'être utilisée |

Fonctions : `sin cos tan asin acos atan sinh cosh tanh exp log ln sqrt abs floor ceil`,
constantes `pi` et `e`. `^` = puissance, `2x` = `2*x`.

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

## Structure

- `grapher/expression.py` : formule → fonction NumPy (via SymPy)
- `grapher/document.py` : lecture du texte (fonctions nommées, propriétés, erreurs)
- `grapher/editor.py` : éditeur avec coloration syntaxique
- `grapher/plot2d.py` / `plot3d.py` : vues 2D (PyQtGraph) et 3D (OpenGL)
- `grapher/app.py` : fenêtre, menu Fichier
