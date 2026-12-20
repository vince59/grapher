---
titre: Comment trouver les valeurs propres
theme: Matrices
mots: etape_qr
resume: ce que fait valeurs_propres en coulisses ; le polynôme caractéristique pour les petites matrices, la méthode de la puissance (multiplier encore et encore), et l'algorithme QR qu'utilisent tous les ordinateurs
voir: valeurs-propres, determinant, produit-matriciel, polynomes, schrodinger
ordre: 28
---

# Comment trouver les valeurs propres

## L'idée en une phrase

**Multipliez une flèche par une matrice, encore et encore : à chaque fois, la direction la plus
étirée prend un peu plus le dessus, jusqu'à ce que la flèche ne tourne plus. Elle est alors
sur une direction propre.**

La fiche « Les valeurs propres » dit ce qu'elles sont (A v = λ v). Celle-ci dit comment
`valeurs_propres` les trouve. Il y a deux mondes : les petites matrices, qu'on résout comme une
équation, et les grandes, qu'on approche pas à pas.

## Petites matrices : une équation à résoudre

λ est une valeur propre quand A − λ I écrase une direction, c'est-à-dire quand son déterminant
est nul. Ce déterminant est un **polynôme en λ** (le polynôme caractéristique), et les valeurs
propres sont ses racines :

```grapher
A = [2, 1, 0; 1, 3, 1; 0, 1, 4]
p(x) = det(A - x identite(3))
affiche("polynôme :", developpe(p(x)))
affiche("racines :", racines(p(x), x))
affiche("valeurs_propres :", valeurs_propres(A))
```

C'est ce que fait Grapher quand la matrice est petite et contient des nombres exacts : il donne
alors des valeurs exactes, comme 3 − √3.

## Pourquoi ça ne marche plus en grand

Pour la matrice 300 × 300 de l'atome d'hydrogène, le polynôme serait de degré 300. Deux
obstacles :

- **Pas de formule.** On sait résoudre le degré 2 (Δ), 3 et 4 (formules de Cardan et Ferrari) ;
  à partir du degré 5, il n'existe **aucune** formule avec des racines (Abel et Galois, vers
  1830). Il faut approcher les racines numériquement.
- **Des racines très fragiles.** Pour un polynôme de grand degré, une erreur minuscule sur un
  coefficient (la 15ᵉ décimale) peut déplacer les racines énormément. Passer par le polynôme
  détruit la précision.

On ne calcule donc **jamais** le polynôme : on travaille directement sur la matrice.

## La méthode de la puissance

Prenez une flèche v quelconque et multipliez-la par A, puis encore par A… Écrivez v comme une
somme de vecteurs propres : chaque morceau est multiplié par sa valeur propre à chaque tour.
Après 20 tours, le morceau de la plus grande valeur propre a été multiplié par λ²⁰ : il écrase
tous les autres. La flèche s'aligne sur la direction propre de la plus grande valeur propre.

Pour lire la valeur propre, on compare w et A w (le quotient de Rayleigh, scalaire(w, A w) /
scalaire(w, w)) :

```grapher
A = [2, 1, 0; 1, 3, 1; 0, 1, 4]
v = [1; 0; 0]
w1 = A v
w5 = A^5 v
w20 = A^20 v
affiche("1 tour :", format(scalaire(w1, A w1)/scalaire(w1, w1) {décimales: 6}))
affiche("5 tours :", format(scalaire(w5, A w5)/scalaire(w5, w5) {décimales: 6}))
affiche("20 tours :", format(scalaire(w20, A w20)/scalaire(w20, w20) {décimales: 6}))
```

3, puis 4,606, puis 4,732051 : c'est 3 + √3 = 4,732051, la plus grande valeur propre. Plus
elle est loin de la suivante, plus ça va vite.

**Et la plus petite ?** La matrice inverse a les mêmes directions propres, avec les valeurs
1/λ : la plus petite valeur propre de A devient la plus grande de inv(A). C'est la **puissance
inverse**, et c'est exactement ce qu'il faut en physique, où l'état fondamental est la plus
petite énergie :

```grapher
A = [2, 1, 0; 1, 3, 1; 0, 1, 4]
w = inv(A)^20 [1; 0; 0]
affiche("plus petite :", format(scalaire(w, A w)/scalaire(w, w) {décimales: 6}))
affiche("sa direction :", format(w/norme(w) {décimales: 3}))
```

On trouve 1,267949 = 3 − √3. C'est l'idée du moteur de recherche de Google (PageRank) : la
direction propre principale d'une immense matrice de liens entre pages web, obtenue en
multipliant encore et encore.

## L'algorithme QR : toutes à la fois

La méthode de la puissance ne donne qu'une valeur propre. L'**algorithme QR** (Francis et
Kublanovskaya, 1961) les donne toutes. À chaque étape :

1. on écrit A = Q R, où **Q** est une rotation (elle ne déforme rien) et **R** une matrice
   triangulaire (des zéros sous la diagonale) ;
2. on remplace A par **R Q**.

R Q = Q⁻¹ A Q : c'est la même transformation, vue depuis un repère tourné, donc avec les
**mêmes valeurs propres**. Mais à chaque étape, le repère tourne vers les directions propres,
comme la méthode de la puissance appliquée à toutes les directions en même temps. Les nombres
sous la diagonale fondent, et les valeurs propres apparaissent sur la diagonale :

```grapher
A = [2, 1; 1, 2]
A1 = etape_qr(A)
A2 = etape_qr(A1)
A5 = etape_qr(etape_qr(etape_qr(A2)))
affiche(format(A1 {décimales: 4}))
affiche(format(A2 {décimales: 4}))
affiche(format(A5 {décimales: 4}))
```

Après 5 étapes, la diagonale vaut 3 et 1 (à 0,0001 près) : les valeurs propres. Les nombres
hors de la diagonale (−0,008) sont presque nuls.

## Ce que fait vraiment valeurs_propres

- **Petite matrice exacte** (au plus quelques lignes, sans décimales) : le polynôme
  caractéristique, pour des valeurs exactes.
- **Sinon** : la bibliothèque LAPACK (via NumPy), écrite dans les années 1990 et utilisée par
  presque tous les logiciels scientifiques. Elle commence par rendre la matrice presque
  triangulaire (pour une matrice symétrique : **tridiagonale**, trois diagonales non nulles),
  par des rotations qui ne changent pas les valeurs propres. Ensuite, l'algorithme QR avec des
  **décalages** (on retire une estimation de λ à la diagonale, ce qui accélère énormément la
  convergence) ; pour les matrices symétriques, une variante qui coupe la matrice en deux
  morceaux résolus séparément (« diviser pour régner »). Une matrice 300 × 300 est traitée en
  quelques centièmes de seconde.

Les matrices de Schrödinger sont symétriques : leurs valeurs propres sont réelles et leurs
directions perpendiculaires, et la méthode est alors particulièrement sûre.

## À retenir

- Petite matrice : les valeurs propres sont les racines du polynôme det(A − λ I).
- Au-delà du degré 4, pas de formule : on approche, sans jamais calculer le polynôme.
- Méthode de la puissance : multiplier encore et encore donne la plus grande valeur propre ;
  avec inv(A), la plus petite.
- Algorithme QR : A = Q R, puis R Q, répété ; la diagonale tend vers les valeurs propres. C'est
  ce que font les ordinateurs.

## Les pièges classiques

**Une flèche de départ mal choisie.** Si v n'a aucun morceau le long de la direction cherchée
(par exemple v déjà perpendiculaire à elle), la méthode de la puissance ne la trouvera jamais.
En pratique, une flèche au hasard suffit.

**Deux valeurs propres très proches.** La méthode de la puissance avance d'autant plus
lentement que les deux plus grandes valeurs propres se ressemblent.

**Les nombres qui explosent.** A²⁰ v peut devenir gigantesque (ou minuscule). Les programmes
divisent par la norme à chaque tour pour garder une flèche de longueur 1.
