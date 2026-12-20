---
titre: L'atome d'hydrogène
theme: Physique
mots: laguerre
resume: l'équation de Schrödinger d'un électron autour d'un noyau ; séparer direction et distance, les niveaux d'énergie −13,6/n² eV trouvés par une matrice, les polynômes de Laguerre, les orbitales et la lumière des étoiles
voir: schrodinger, harmoniques, laplacien, coordonnees, valeurs-propres, hermite, polynomes
ordre: 38
---

# L'atome d'hydrogène

## L'idée en une phrase

**L'atome d'hydrogène est une corde vibrante en trois dimensions : un électron tenu par un
noyau, qui ne peut « vibrer » que selon certains modes, chacun avec son énergie. Ces énergies
permises sont la signature de l'hydrogène, lisible dans la lumière des étoiles.**

C'est le seul atome dont on sait résoudre l'équation de Schrödinger exactement. Toutes les
fiches précédentes y servent.

## L'équation

L'électron est attiré par le proton : son énergie potentielle est **V(r) = −1/r**, où r est la
distance au noyau. On compte les distances en **rayons de Bohr** (0,053 nanomètre, la taille de
l'atome) et les énergies en **hartrees** (27,2 électronvolts) : toutes les constantes valent
alors 1, comme dans la fiche « L'équation de Schrödinger ».

Le potentiel ne dépend que de la distance, pas de la direction : il a la symétrie d'une sphère.
On écrit donc l'onde en coordonnées sphériques, et elle se sépare en deux morceaux :

**ψ(r, θ, φ) = R(r) × Y(l, m)(θ, φ)**

- la **direction** est une harmonique sphérique (fiche « Les harmoniques sphériques ») ;
- la **distance** obéit à une équation à une seule variable. En posant u(r) = r R(r), elle
  ressemble à celle de la fiche Schrödinger (le calcul est dans la fiche « Le gradient et le
  laplacien ») :

**−u''/2 + (−1/r + l(l + 1)/(2r²)) u = E u**

Le terme l(l + 1)/(2r²) vient de la note de l'harmonique : c'est la **force centrifuge**. Un
électron qui tourne (l > 0) est repoussé loin du noyau.

## Les énergies, par la matrice

Exactement la méthode de la fiche Schrödinger : on découpe r de 0 à 40 en 300 points, et on
cherche les valeurs propres de H = −D/2 + diagonale(V). Commençons par l = 0 :

```grapher
n = 300
D = derivee_seconde(n, 0, 40)
V = diagonale(echantillon(-1/x, x, 0, 40, n))
H = -D/2 + V
E = valeurs_propres(H)
affiche(format(E[1] {décimales: 3}), format(E[2] {décimales: 3}), format(E[3] {décimales: 3}))
u = vecteur_propre(H, 2)
trace(u {intervalle: 0 à 40})
```

On trouve −0,498, −0,125, −0,056 : presque exactement **−1/2, −1/8, −1/18**, c'est-à-dire
**−1/(2n²)** pour n = 1, 2, 3. En électronvolts (× 27,2) : **Eₙ = −13,6/n² eV**. Le nombre n
s'appelle le **nombre quantique principal**.

Essayez l = 1 : remplacez −1/x par `-1/x + 1/x^2` (c'est l(l + 1)/(2x²) avec l = 1). Les
énergies deviennent −1/8, −1/18… : les **mêmes** niveaux, sauf le premier. Pour un niveau n, l
peut aller de 0 à n − 1. Cette coïncidence est propre au potentiel en 1/r.

## Les polynômes de Laguerre

Comme les polynômes d'Hermite pour le ressort, une famille de polynômes donne les solutions
exactes : les **polynômes de Laguerre**. `laguerre(n, x)` donne les polynômes ordinaires et
`laguerre(n, a, x)` les polynômes généralisés, ceux de l'atome :

```grapher
affiche(laguerre(1, x), "  ", laguerre(2, x))
affiche(laguerre(1, 1, x), "  ", laguerre(1, 3, x))
```

La partie radiale de l'état (n, l) s'écrit, à un facteur près :

**u(r) = r^(l+1) e^(−r/n) × laguerre(n − l − 1, 2l + 1, 2r/n)**

```grapher
u10(x) = x exp(-x)
u20(x) = x exp(-x/2) laguerre(1, 1, x)
u21(x) = x^2 exp(-x/2)
u30(x) = x exp(-x/3) laguerre(2, 1, 2x/3)
trace(u10 {légende: "1s", intervalle: 0 à 20}, u20 {légende: "2s", intervalle: 0 à 20}, u21 {légende: "2p", intervalle: 0 à 20}, u30 {légende: "3s", intervalle: 0 à 20})
```

Comparez u20 à la courbe de la matrice : la même forme (au signe et à la taille près). Le
polynôme de Laguerre a n − l − 1 racines : ce sont les **nœuds**, les distances où l'électron
n'est jamais. 1s n'en a pas, 2s en a un (en r = 2), 3s en a deux.

## Où est l'électron ?

La probabilité de trouver l'électron à la distance r est **u(r)²**. Pour l'état fondamental :

```grapher
P(x) = 4 x^2 exp(-2x)
trace(P {légende: "probabilité selon la distance, état 1s", intervalle: 0 à 8})
```

Le maximum est en r = 1 : la distance la plus probable est le rayon de Bohr, celui de l'ancien
modèle « planétaire » de Bohr (1913). Mais l'électron n'est pas sur une orbite : il est partout
à la fois, plus ou moins probablement. C'est un **nuage**, et sa forme selon la direction est
l'harmonique Y(l, m) : sphérique pour s, deux lobes pour p…

## Le nuage de l'électron

Assemblons tout : la distance (Laguerre) et la direction (l'harmonique) donnent l'onde complète
**ψ(r, θ, φ)**. Une fonction de r, θ et φ se dessine dans l'onglet 3D comme un **nuage** : Grapher
tire 40 000 positions de l'électron au hasard, selon la probabilité |ψ|². Là où le nuage est
dense, l'électron a beaucoup de chances d'être. Bleu où ψ est positive, rouge où elle est
négative :

```grapher
psi1s(r, θ, φ) = exp(-r)
psi2s(r, θ, φ) = (2 - r) exp(-r/2)
psi2p(r, θ, φ) = r exp(-r/2) harmonique(1, 0, θ, φ)
psi3d(r, θ, φ) = r^2 exp(-r/3) harmonique(2, 0, θ, φ)
trace(psi2p)
```

Remplacez `trace(psi2p)` par `trace(psi1s)`, `trace(psi3d)`… Faites tourner le nuage à la
souris. Chaque photo d'orbitale dans un livre de chimie est un dessin de ce genre.

Le nuage 2s cache son secret à l'intérieur : `coupe: oui` ne garde qu'une tranche fine qui
passe par le noyau, comme si on coupait le nuage au couteau :

```grapher
psi2s(r, θ, φ) = (2 - r) exp(-r/2)
trace(psi2s {coupe: oui})
```

Un cœur bleu, une coquille vide en r = 2 (le nœud : l'électron n'y est jamais), puis un grand
nuage rouge. Même chose pour 3s, avec deux coquilles vides :
`psi3s(r, θ, φ) = exp(-r/3) laguerre(2, 1, 2r/3)`.

La légende donne l'échelle : « 1 case = r de 3,19 » veut dire qu'un carreau de la grille vaut
3,19 rayons de Bohr.

## La lumière de l'hydrogène

Quand l'électron descend d'un niveau à un autre, il émet un grain de lumière (un photon) qui
emporte la différence d'énergie. La longueur d'onde en nanomètres vaut 1240 divisé par
l'énergie en électronvolts :

```grapher
E(x) = -13.6/x^2
affiche(E(1), E(2), E(3))
affiche("de 3 à 2 :", 1240/(E(3) - E(2)), "nm")
```

656 nanomètres : une lumière **rouge**, la raie H-alpha. On la voit dans toutes les nébuleuses
roses des photos d'astronomie : c'est l'hydrogène qui brille. Les descentes vers n = 2 forment la
série de Balmer (visible), celles vers n = 1 la série de Lyman (ultraviolet).

## À retenir

- Potentiel en −1/r, symétrie sphérique : ψ = R(r) × Y(l, m)(θ, φ).
- La partie radiale est une équation de Schrödinger à une variable, avec la force centrifuge
  l(l + 1)/(2r²).
- Niveaux : Eₙ = −1/(2n²) hartree = −13,6/n² eV, avec l de 0 à n − 1.
- Solutions exactes : r^(l+1) e^(−r/n) × un polynôme de Laguerre, qui a n − l − 1 nœuds.
- ψ(r, θ, φ) se dessine en nuage : dense là où l'électron a des chances d'être ; `coupe: oui`
  montre l'intérieur et ses nœuds.
- Les sauts entre niveaux donnent les raies du spectre (656 nm pour 3 → 2).

## Les pièges classiques

**Prendre l'électron pour une planète.** Le rayon de Bohr est la distance la plus probable,
pas une orbite : l'électron est un nuage de probabilité.

**Oublier le r de u = r R.** La matrice calcule u ; la probabilité selon la distance est u², qui
contient déjà le r² de la surface des sphères de rayon r.

**Croire la matrice parfaite.** Avec 300 points, on trouve −0,498 au lieu de −0,5 : près du noyau,
−1/r varie trop vite pour la grille. Plus de points, ou une boîte plus petite, corrigent le
premier niveau ; une boîte trop petite écrase les niveaux élevés, qui s'étalent loin.
