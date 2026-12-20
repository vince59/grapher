---
titre: Le gradient et le laplacien
theme: Physique
mots:
resume: dériver une fonction de plusieurs variables ; le gradient (la pente la plus forte), le laplacien (comparer un point à la moyenne de ses voisins), la chaleur, et le laplacien en coordonnées sphériques qui mène à l'atome
voir: derivee, coordonnees, schrodinger, harmoniques, hydrogene, ondes
ordre: 37
---

# Le gradient et le laplacien

## L'idée en une phrase

**Le laplacien compare un point à la moyenne de ses voisins : positif au fond d'un creux,
négatif au sommet d'une bosse. La chaleur, la lumière, les ondes et l'électron obéissent tous à
cette comparaison.**

Jusqu'ici, la dérivée seconde f'' jouait ce rôle pour une courbe. En deux ou trois dimensions,
il faut dériver dans chaque direction : c'est le **calcul vectoriel**.

## Dériver dans une direction

Pour une surface z = f(x, y), on peut dériver en faisant varier x seul (y fixé), ou y seul. Ce
sont les **dérivées partielles**, notées ∂f/∂x et ∂f/∂y. Dans Grapher, `derive(f(x, y), x)` :

```grapher
b(x, y) = exp(-(x^2 + y^2))
affiche("∂b/∂x =", derive(b(x, y), x))
affiche("∂b/∂y =", derive(b(x, y), y))
```

## Le gradient : la pente la plus forte

Rangées dans un vecteur, les dérivées partielles forment le **gradient** :
**grad f = [∂f/∂x ; ∂f/∂y]**. C'est une flèche qui indique, en chaque point, la direction de
la montée la plus raide, et sa longueur dit à quel point ça monte.

Sur une carte de randonnée, le gradient est perpendiculaire aux courbes de niveau. Une bille
roule dans la direction opposée (−grad), la chaleur va du chaud vers le froid (−grad de la
température), l'eau descend la pente.

## Le laplacien : comparer à la moyenne des voisins

Le **laplacien** additionne les dérivées secondes dans chaque direction :

**Δf = ∂²f/∂x² + ∂²f/∂y²** (et + ∂²f/∂z² dans l'espace)

Pourquoi « la moyenne des voisins » ? En une dimension, la dérivée seconde se calcule avec les
deux voisins à distance h :

f''(x) ≈ (f(x + h) + f(x − h) − 2 f(x)) / h² = 2 × (moyenne des voisins − f(x)) / h²

```grapher
h = 0.1
f(x) = x^3
affiche((f(1 + h) + f(1 - h) - 2 f(1))/h^2, "  ", f''(1))
```

C'est exactement la matrice `derivee_seconde`, avec ses 1, −2, 1. En deux dimensions, c'est
pareil avec les quatre voisins (gauche, droite, devant, derrière). Sur une bosse :

```grapher
b(x, y) = exp(-(x^2 + y^2))
L(x, y) = derive(b(x, y), x, 2) + derive(b(x, y), y, 2)
affiche("au sommet :", L(0, 0))
bosse(x) = b(x, 0)
laplacien(x) = L(x, 0)
trace(bosse, laplacien {couleur: rouge})
```

(On regarde une coupe le long de l'axe x ; `trace(b, L)` montre les deux surfaces dans
l'onglet 3D.) Le laplacien vaut −4 au sommet (le point est au-dessus de ses voisins) et devient
positif sur les bords de la bosse, là où la surface se creuse vers le haut.

## La chaleur, et tout le reste

**L'équation de la chaleur** dit que la température monte là où elle est plus basse que la
moyenne autour (Δ > 0), et baisse là où elle est plus haute : ∂T/∂t = D × ΔT. Une bosse de
chaleur s'aplatit. Le laplacien est aussi dans :

- **l'équation des ondes** (fiche « Les ondes ») : l'accélération d'une membrane est
  proportionnelle à son laplacien ;
- **l'équation de Schrödinger** en trois dimensions : −Δψ/2 + V ψ = E ψ, le −ψ''/2 de la fiche
  Schrödinger devient −Δψ/2 ;
- **l'électricité et la gravité** : le laplacien du potentiel est proportionnel aux charges (ou
  aux masses) présentes.

## Le laplacien en coordonnées sphériques

Pour l'atome, tout tourne autour du noyau : on veut le laplacien en (r, θ, φ) (fiche « Les
coordonnées polaires et sphériques »). Le calcul est long (il faut changer de variables dans
les dérivées partielles) ; le résultat se coupe en deux morceaux :

**Δψ = (partie selon r) + (1/r²) × (partie selon les angles)**

**La partie selon r.** Pour une fonction qui ne dépend que de la distance, elle vaut
f'' + 2f'/r. Cela s'écrit aussi (r f)''/r : c'est pour cela que la fiche sur l'hydrogène pose
u = r R. Vérifions que les deux écritures sont égales :

```grapher
f(x) = exp(-x)
affiche(simplifie(derive(x f(x), x, 2)/x - f''(x) - 2 f'(x)/x))
```

(x joue le rôle de r.) On trouve 0 : les deux écritures sont égales.

**La partie selon les angles.** Elle vaut
(1/sin θ) ∂/∂θ (sin θ ∂Y/∂θ) + (1/sin² θ) ∂²Y/∂φ². Appliquée à une harmonique sphérique
Y(l, m), elle redonne −l(l + 1) Y. Vérifions pour l = 2, m = 1 (x joue le rôle de θ, y celui de
φ) :

```grapher
g(x, y) = harmonique(2, 1, x, y)
A(x, y) = derive(sin(x) derive(g(x, y), x), x)/sin(x) + derive(g(x, y), y, 2)/sin(x)^2
affiche(simplifie(A(x, y)/g(x, y)))
```

−6 = −2 × 3 = −l(l + 1) : les harmoniques sont les « notes » de la partie angulaire, comme
sin(n x) est une note de la dérivée seconde (avec −n²).

**Assembler.** Avec ψ = (u(r)/r) × Y(l, m), le laplacien devient
(u'' − l(l + 1) u / r²) Y / r. Dans −Δψ/2 + V ψ = E ψ, on simplifie par Y/r et il reste
l'équation radiale de l'hydrogène :

**−u''/2 + (V(r) + l(l + 1)/(2r²)) u = E u**

## À retenir

- Dérivée partielle : dériver selon une variable, les autres fixées ; `derive(f(x, y), x)`.
- Gradient : la flèche de la pente la plus forte.
- Laplacien : la somme des dérivées secondes ; il compare un point à la moyenne de ses voisins.
- En sphériques : une partie selon r, (r f)''/r, et une partie selon les angles, dont les
  harmoniques sphériques sont les notes (−l(l + 1)).

## Les pièges classiques

**Confondre gradient et laplacien.** Le gradient est une flèche (une direction), le laplacien
un nombre en chaque point.

**Oublier le 2f'/r.** En sphériques, la partie radiale n'est pas f'' : la surface d'une sphère
grandit avec r, et ce terme en tient compte.

**Croire que le laplacien est nul au sommet.** La pente (le gradient) est nulle au sommet d'une
bosse ; le laplacien, lui, y est négatif.
