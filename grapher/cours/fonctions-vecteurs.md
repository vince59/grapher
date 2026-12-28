---
titre: Les fonctions comme des vecteurs
theme: Matrices
mots: echantillon, derivee_seconde, diagonale
resume: mesurer une fonction en n points en fait un vecteur de n nombres ; le produit scalaire devient une intégrale, la dérivée seconde une matrice, et la corde de guitare se calcule avec des valeurs propres
voir: vecteurs, valeurs-propres, produit-matriciel, primitive, derivee
ordre: 29
---

# Les fonctions comme des vecteurs

## L'idée en une phrase

**Une fonction, c'est un vecteur qui aurait une coordonnée pour chaque valeur de x : une
infinité de coordonnées. On ne peut pas les écrire toutes, alors on en garde quelques-unes, comme
un photographe qui prend une image en pixels.**

Cette idée simple est l'une des plus puissantes des mathématiques : tout ce qu'on sait faire avec
des vecteurs et des matrices (additionner, mesurer un angle, trouver des valeurs propres) devient
possible avec des fonctions.

## Mesurer une fonction en quelques points

Prenons x² entre 0 et 1, et mesurons-la en 4 points régulièrement espacés : 0,2 ; 0,4 ; 0,6 ;
0,8. On obtient 4 nombres :

| x | 0,2 | 0,4 | 0,6 | 0,8 |
|---|---|---|---|---|
| x² | 0,04 | 0,16 | 0,36 | 0,64 |

Ces 4 nombres forment un **vecteur** : [0,04 ; 0,16 ; 0,36 ; 0,64]. C'est un portrait grossier de
la fonction. Avec 40 points, le portrait devient fidèle. Dans Grapher : `echantillon(f(x), x, a,
b, n)` mesure f en n points à l'intérieur de [a, b].

Un long vecteur se trace comme une courbe : on dit sur quel intervalle répartir ses points, et
Grapher les relie.

```grapher
grossier = echantillon(x^2, x, 0, 1, 4)
fin = echantillon(x^2, x, 0, 1, 40)
affiche(grossier)
trace(grossier {intervalle: 0 à 1, couleur: rouge, légende: "4 points"})
trace(fin {intervalle: 0 à 1, couleur: bleu, légende: "40 points"})
```

Plus il y a de points, plus le vecteur est long, et plus il ressemble à la vraie fonction. La
fonction elle-même, c'est ce qu'on obtiendrait avec une infinité de points.

## Additionner, étirer : comme des flèches

Deux vecteurs s'additionnent coordonnée par coordonnée. Pour deux fonctions mesurées aux mêmes
points, cela revient à additionner leurs valeurs en chaque x : c'est exactement f + g. Et
multiplier par 2, c'est doubler chaque valeur : la courbe s'étire en hauteur.

```grapher
f = echantillon(sin(x), x, 0, 2pi, 30)
g = echantillon(cos(x), x, 0, 2pi, 30)
total = f + g
double = 2 f
trace(f {intervalle: 0 à 2pi, couleur: gris})
trace(total {intervalle: 0 à 2pi, couleur: bleu, légende: "sin + cos"})
trace(double {intervalle: 0 à 2pi, couleur: rouge, légende: "2 sin"})
```

Rien de nouveau : c'est l'arithmétique des vecteurs (voir la fiche « Les vecteurs »), avec
beaucoup de coordonnées.

## Le produit scalaire devient une intégrale

Le produit scalaire de deux vecteurs multiplie les coordonnées deux à deux et additionne tout.
Pour deux fonctions mesurées tous les h (le pas entre deux points) :

scalaire(f, g) × h = f(x₁) g(x₁) h + f(x₂) g(x₂) h + …

C'est une somme de rectangles de largeur h et de hauteur f(x) g(x) : **l'aire sous f × g**.
Quand les points se resserrent, elle devient l'intégrale de f g. Voilà le produit scalaire des
fonctions :

⟨f, g⟩ = ∫ f(x) g(x) dx

Et il garde son sens : **nul quand les fonctions sont « perpendiculaires »**. Sur un tour complet,
sin et cos sont perpendiculaires, comme deux flèches à angle droit.

```grapher
n = 200
h = 2pi / (n + 1)
f = echantillon(sin(x), x, 0, 2pi, n)
g = echantillon(cos(x), x, 0, 2pi, n)
affiche("sin · cos :", format(scalaire(f, g) h {décimales: 4}), "  (l'intégrale :", integrale(sin(x) cos(x), x, 0, 2pi), ")")
affiche("sin · sin :", format(scalaire(f, f) h {décimales: 4}), "  (l'intégrale :", integrale(sin(x)^2, x, 0, 2pi), ")")
```

Cette perpendicularité de sin et cos (et de sin(2x), sin(3x)…) est le secret des **séries de
Fourier** : on y reviendra dans une fiche à part.

## La dérivée seconde est une matrice

Comment calculer la dérivée seconde d'une fonction dont on ne connaît que les valeurs aux
points ? On regarde chaque point et ses deux voisins, à distance h :

f''(x) ≈ ( f(x − h) − 2 f(x) + f(x + h) ) / h²

Autrement dit : la moyenne des deux voisins, comparée au point du milieu. Si le point est plus
bas que ses voisins, la courbe est en creux et f'' est positive ; s'il est plus haut, elle est
en bosse et f'' est négative.

Chaque nouvelle valeur est une combinaison des anciennes (1, −2, 1) : c'est **un produit
matriciel**. Avec 5 points espacés de 1, la matrice est :

```grapher
affiche(derivee_seconde(5, 0, 6))
```

Des −2 sur la diagonale, des 1 juste à côté, des 0 partout ailleurs. `derivee_seconde(n, a, b)`
fabrique cette matrice pour n points entre a et b, en la divisant par h². (Aux bords, il manque
un voisin : on suppose la fonction **nulle aux deux bouts**, comme une corde attachée.)

Essayons sur sin : sa dérivée seconde est −sin. La matrice la retrouve presque exactement.

```grapher
v = echantillon(sin(x), x, 0, pi, 30)
D = derivee_seconde(30, 0, pi)
w = D v
trace(v {intervalle: 0 à pi, couleur: bleu, légende: "sin"})
trace(w {intervalle: 0 à pi, couleur: rouge, légende: "D × sin ≈ -sin"})
```

D × sin ≈ −1 × sin : la matrice ne fait que retourner sin, sans la déformer. Autrement dit,
**sin est un vecteur propre de la dérivée seconde**, avec la valeur propre −1.

## La corde de guitare, enfin calculée

La fiche sur les valeurs propres racontait qu'une corde de guitare vibre selon des **modes
propres** : une bosse, deux bosses, trois bosses… Nous pouvons maintenant les **calculer**.

La forme d'une corde attachée aux deux bouts est une fonction nulle aux bords. Sa raideur la
ramène d'autant plus fort qu'elle est courbée : la force est donnée par la dérivée seconde. Un
mode propre est une forme que cette force ne déforme pas : un **vecteur propre de la matrice
−D**. Demandons les premiers modes à Grapher :

```grapher
D = derivee_seconde(50, 0, pi)
valeurs = valeurs_propres(-D)
affiche("les trois premières valeurs propres :", format(valeurs[1] {décimales: 2}), format(valeurs[2] {décimales: 2}), format(valeurs[3] {décimales: 2}))
mode1 = vecteur_propre(-D, 1)
mode2 = vecteur_propre(-D, 2)
mode3 = vecteur_propre(-D, 3)
trace(mode1 {intervalle: 0 à pi, couleur: bleu, légende: "une bosse"})
trace(mode2 {intervalle: 0 à pi, couleur: rouge, légende: "deux bosses"})
trace(mode3 {intervalle: 0 à pi, couleur: vert, légende: "trois bosses"})
```

Les vecteurs propres sont bien une, deux, trois bosses : sin(x), sin(2x), sin(3x). Les valeurs
propres valent presque **1, 4, 9** : les carrés de 1, 2, 3. La fréquence d'un mode en est la
racine : 1, 2, 3 fois la note fondamentale. On entend la note, son octave, puis la quinte
au-dessus : c'est pour cela qu'une corde sonne juste.

Personne n'a écrit « sin » : il est **sorti du calcul**, uniquement à partir de la matrice. C'est
ainsi que les physiciens trouvent les formes de vibration de tout ce qui est trop compliqué pour
un calcul à la main : une aile d'avion, un pont, ou, plus tard, un électron.

(Un vecteur propre n'a pas de taille ni de sens imposés : Grapher le donne de longueur 1, et
parfois tête en bas. C'est la même forme.)

## Multiplier par une fonction : une matrice diagonale

Dernier outil. Multiplier une fonction par une autre, par exemple f(x) par x, multiplie chaque
valeur par le x de son point. Chaque coordonnée est multipliée par son propre nombre, sans se
mélanger aux autres : c'est une matrice **diagonale**, avec les valeurs de x sur la diagonale et
des 0 ailleurs.

```grapher
X = diagonale(echantillon(x, x, 0, 1, 4))
v = echantillon(x^2, x, 0, 1, 4)
affiche(X)
affiche("X v :", X v)
affiche("x³ :", echantillon(x^3, x, 0, 1, 4))
```

X × (x²) donne bien x³. En ajoutant une telle matrice à −D, on décrit une corde dont la raideur
change d'un endroit à l'autre. C'est exactement l'outil dont on aura besoin pour calculer les
énergies d'un électron, dans les fiches suivantes.

## Dans la vie de tous les jours

- **Le son numérique** : un CD mesure le son 44 100 fois par seconde. Une chanson de 3 minutes
  est un vecteur d'environ 8 millions de nombres (par oreille).
- **La photo numérique** : chaque pixel est une mesure de la lumière en un point. Une photo est
  une fonction de deux variables, rangée en millions de coordonnées.
- **La météo** : les prévisionnistes découpent l'atmosphère en une grille de points, et les
  équations de l'air deviennent d'immenses calculs de matrices.

## À retenir

- `echantillon(f(x), x, a, b, n)` : la fonction mesurée en n points, rangée dans un vecteur.
  `trace(v {intervalle: a à b})` la redessine.
- Additionner, étirer : comme des vecteurs.
- Produit scalaire × h ≈ ∫ f g : deux fonctions sont perpendiculaires quand cette intégrale est
  nulle (sin et cos sur un tour).
- La dérivée seconde est une matrice (1, −2, 1) / h² ; multiplier par une fonction est une
  matrice diagonale.
- Les modes d'une corde sont les vecteurs propres de −D : sin(x), sin(2x), sin(3x)…, avec les
  valeurs propres 1, 4, 9…

## Les pièges classiques

**Oublier le pas h dans le produit scalaire.** scalaire(f, g) seul dépend du nombre de points :
doublez-les, il double. C'est scalaire(f, g) × h qui s'approche de l'intégrale.

**Trop peu de points.** Avec 5 points, la matrice D donne une approximation grossière, et les
modes à nombreuses bosses sont faux : il faut plusieurs points par bosse. En pratique, on prend
des centaines de points, et Grapher calcule vite.

**Oublier les bords.** `derivee_seconde` suppose la fonction nulle aux deux bouts. Pour sin entre
0 et π, c'est vrai ; pour cos, non, et le résultat est faux près des bords.
