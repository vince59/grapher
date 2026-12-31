---
titre: Les nombres complexes
theme: Nombres complexes
mots: i, re, im, arg, conj
resume: des nombres qui sont des points du plan ; multiplier par i, c'est tourner d'un quart de tour
voir: plan-complexe, sinus-exponentielle, second-degre, cercle-trigonometrique, courbes-parametrees, exponentielle, hyperbolique, matrice
ordre: 21
---

# Les nombres complexes

## L'idée en une phrase

Un nombre complexe est **un point du plan** : `3 + 4i` est le point (3, 4). On sait déjà
additionner des points (c'est mettre des flèches bout à bout) ; les complexes permettent aussi de
les **multiplier**, et multiplier, c'est **tourner et agrandir**.

## D'où vient i ?

Aucun nombre ordinaire n'a un carré négatif : 2² = 4, (-2)² = 4. L'équation x² = -1 n'a donc pas
de solution… sauf si on en invente une. On appelle **i** un nombre tel que **i² = -1**, et on
calcule avec lui comme avec une lettre, en remplaçant i² par -1 dès qu'il apparaît :

`(3 + 4i)(1 - 2i) = 3 - 6i + 4i - 8i² = 3 - 2i + 8 = 11 - 2i`

```grapher
affiche("i² = ", i^2)
affiche("(3 + 4i)(1 - 2i) = ", (3 + 4i) * (1 - 2i))
affiche("sqrt(-4) = ", sqrt(-4), "   car (2i)² = 4 i² = -4")
```

Avec i, une équation du second degré a toujours des solutions : voir la fiche
[Les équations du second degré](fiche:second-degre).

Au XVIᵉ siècle, des mathématiciens italiens les ont utilisés comme une astuce de calcul pour
résoudre des équations, sans y croire vraiment : d'où le nom malheureux d'« imaginaires ».

## Un nombre complexe, c'est un point

Dans `z = a + bi`, **a** est la partie réelle (`re(z)`) et **b** la partie imaginaire (`im(z)`).
On place z au point (a, b) : l'axe horizontal porte les nombres ordinaires (les réels), l'axe
vertical les multiples de i. C'est le **plan complexe**, et z s'appelle l'**affixe** du point : voir
la fiche [L'affixe et le plan complexe](fiche:plan-complexe).

Deux nombres décrivent aussi la flèche de l'origine jusqu'au point :

- son **module** `abs(z)` : sa longueur, par Pythagore, sqrt(a² + b²) ;
- son **argument** `arg(z)` : son angle avec l'axe horizontal, en radians.

```grapher
z = 3 + 4i
affiche("re = ", re(z), " ; im = ", im(z))
affiche("module : ", abs(z), "   (sqrt(3² + 4²))")
affiche("argument : ", format(arg(z) {décimales: 3}), " rad")
affiche("conjugué : ", conj(z), "   (le reflet dans l'axe horizontal)")
trace(z {couleur: bleu, légende: "3 + 4i"})
```

## Multiplier par i : un quart de tour

Prenez un nombre z et multipliez-le par i : la flèche **tourne d'un quart de tour**, sans changer
de longueur. Encore une fois par i : demi-tour, c'est -z. C'est exactement pour ça que
**i² = -1** : deux quarts de tour font un demi-tour, et un demi-tour retourne 1 en -1.

```grapher
z = 2 + i
trace(z {couleur: bleu, légende: "z"})
trace(z1 {couleur: rouge, légende: "i z : un quart de tour"})
trace(z2 {couleur: vert, légende: "i² z = -z : un demi-tour"})
z1 = i z
z2 = i^2 z
affiche("z = ", z, " ; i z = ", z1, " ; i² z = ", z2)
```

Plus généralement, **multiplier deux complexes, c'est multiplier leurs longueurs et ajouter
leurs angles**. Multiplier par `1 + i` (longueur sqrt(2), angle 45°) agrandit de 1,41 et tourne
d'un huitième de tour.

## De i à π : le chemin et l'arrivée

**π/2 dit de combien on tourne, i dit où l'on arrive.** Multiplier par i fait un quart de tour, et
un quart de tour, en radians, c'est π/2 : il y a donc un lien entre i et π. C'est l'exponentielle
qui le fait.

Faites partir un point de 1, avec une seule règle : **sa vitesse vaut toujours i fois sa position**.

- Multiplier par i fait un quart de tour : la vitesse est donc perpendiculaire à la flèche. Le
  point ne s'éloigne pas du centre et ne s'en rapproche pas, il tourne sur le cercle de rayon 1.
- La flèche a pour longueur 1, donc la vitesse aussi : au bout d'un temps t, le point a parcouru
  un arc de longueur t. Sur ce cercle, c'est l'angle en radians (fiche « Le radian »).

Or la fonction qui part de 1 et dont la dérivée vaut i fois elle-même, c'est `exp(i t)`. Au temps
t, elle est donc arrivée à l'angle t :

| Temps t | Trajet | Arrivée exp(i t) |
|---|---|---|
| π/2 | un quart de tour | i |
| π | un demi-tour | -1 |
| 3π/2 | trois quarts de tour | -i |
| 2π | un tour complet | 1 |

La première ligne est le lien cherché : **exp(i π/2) = i**. La deuxième redit que i² = -1 : deux
quarts de tour font un demi-tour. L'exponentielle change les additions en multiplications : on
ajoute les angles (π/2 + π/2 = π), on multiplie les complexes (i × i = -1).

On peut suivre la règle pas à pas : on coupe le temps π/2 en n petits pas, et chaque pas multiplie
la position par `1 + i π/(2n)`. Pour 10 pas, π/2 ≈ 1,5707963 donne `1 + 0.15707963 i`. Plus les
pas sont petits, plus on arrive près de i :

```grapher
affiche("10 pas : ", format((1 + 0.15707963 i)^10 {décimales: 4}))
affiche("100 pas : ", format((1 + 0.015707963 i)^100 {décimales: 4}))
affiche("1000 pas : ", format((1 + 0.0015707963 i)^1000 {décimales: 4}))
affiche("exp(i π/2) = ", exp(i π / 2))
```

## Le cercle et la formule d'Euler

`exp(i t)` est le point du cercle trigonométrique à l'angle t : **exp(i t) = cos(t) + i sin(t)**.
Une fonction de t qui rend un complexe se trace comme une courbe : le point (re, im). Le point
tourne sur le cercle, et pour t = π (un demi-tour), il arrive en -1 :

`exp(i π) = -1`, la célèbre **formule d'Euler**, qui relie e, i, π et -1.

```grapher
u(t) = exp(i t)
trace(u {ombres: oui, vitesse: oui, couleur: bleu, légende: "exp(i t)"})
affiche("exp(i π) = ", exp(i π))
affiche("exp(i π/2) = ", exp(i π / 2), "   (un quart de tour : i)")
```

Avec ça, faire tourner un objet devient une multiplication. Les **épicycles** (un cercle qui
tourne sur un cercle) s'écrivent en ajoutant deux rotations :

```grapher
epi(t) = 2 exp(i t) + 0.5 exp(-5 i t)
trace(epi {mobile: oui, couleur: violet, légende: "un cercle qui tourne sur un cercle"})
```

## Trigonométrie et fonctions hyperboliques : une seule famille

De la formule d'Euler, on tire le sinus et le cosinus avec des exponentielles :

`cos(z) = (exp(i z) + exp(-i z)) / 2` et `sin(z) = (exp(i z) - exp(-i z)) / (2i)`

La fiche [Le sinus et l'exponentielle](fiche:sinus-exponentielle) montre d'où viennent ces deux
formules, et ce qu'elles donnent quand l'angle est imaginaire, z = i x :

`cos(i x) = cosh(x)` et `sin(i x) = i sinh(x)`

Sur l'axe imaginaire, **le cosinus devient
le cosinus hyperbolique, et le sinus devient i fois le sinus hyperbolique** : les fonctions qui
oscillent (cos, sin) et celles qui grandissent sans fin (cosh, sinh) sont la même famille.

C'est pourquoi grapher affiche `f(x) = sin(i x) * i` sous la forme `f(x) = -sinh(x)` :
`sin(i x) × i = i sinh(x) × i = i² sinh(x) = -sinh(x)`. Les deux i se multiplient en -1, le
résultat est réel, et la courbe se dessine.

```grapher
affiche("cos(i) = ", format(cos(i) {décimales: 5}), "   cosh(1) = ", format(cosh(1) {décimales: 5}))
affiche("sin(2i) = ", format(sin(2i) {décimales: 5}), "   i sinh(2) = ", format(i sinh(2) {décimales: 5}))
f(x) = sin(i x) * i            # survolez f : -sinh(x)
trace(f {couleur: bleu, légende: "sin(i x) × i = -sinh(x)"})
```

Voir la fiche « Les fonctions hyperboliques ».

## Une fonction de x qui rend un complexe

**Pour chaque x, une fonction complexe donne une flèche, pas une hauteur : on ne peut pas la
poser sur un seul axe, alors on choisit ce qu'on en regarde.**

Prenons `psi(x) = exp(i x)` : à chaque x, c'est la flèche du cercle à l'angle x. On peut en
regarder :

| On regarde | Ce que c'est | Pour exp(i x) | Dans trace |
|---|---|---|---|
| ses deux ombres | partie réelle et partie imaginaire | cos(x) et sin(x) | par défaut |
| sa longueur | le module \|ψ\| | toujours 1 | `vue: module` |
| sa longueur au carré | \|ψ\|², la **densité** | toujours 1 | `vue: densité` |
| son angle | l'argument | x (ramené entre -π et π) | `vue: argument` |
| longueur et angle à la fois | \|ψ\|² rempli, colorié selon l'angle | une bande de couleurs qui tourne | `vue: phase` |

Par défaut, Grapher trace les **deux ombres** : la partie réelle en trait plein, la partie
imaginaire en tirets, de la même couleur. Pour exp(i x), on retrouve cos et sin : la formule
d'Euler, vue sur un graphique.

```grapher
psi(x) = exp(i x)
trace(psi {couleur: bleu})
```

La vue **phase** montre tout d'un coup : la hauteur est la longueur au carré, la couleur est
l'angle (rouge pour 0, puis jaune, vert, cyan pour π, bleu, magenta, et retour au rouge). Voici
un **paquet d'ondes** : une bosse qui porte une onde. La bosse dit *où* il y a quelque chose,
les couleurs qui défilent disent que la flèche tourne en avançant.

```grapher
paquet(x) = exp(-(x - 2)^2 / 2) exp(3i x)
trace(paquet {vue: phase})
```

En physique quantique, une particule est décrite par une telle fonction complexe ψ, et
**|ψ|² est la probabilité de la trouver à cet endroit** : c'est la vue `densité`.

## Dans la vie de tous les jours

### Le courant alternatif

Le courant de la prise oscille 50 fois par seconde. Les électriciens le représentent par une
flèche qui tourne, un complexe `exp(i ω t)` : son ombre sur l'axe horizontal est la tension réelle.
Une bobine ou un condensateur **décale** le courant par rapport à la tension, c'est-à-dire fait
tourner la flèche : le calcul devient une simple multiplication de complexes (l'**impédance**).
Les électriciens écrivent `j` au lieu de `i`, pour ne pas confondre avec l'intensité.

### Les jeux vidéo et les images

Faire tourner un personnage, un dessin, une photo : multiplier chaque point par `exp(i θ)`. Les
programmes de traitement du son et de l'image (compression MP3, JPEG) décomposent les signaux en
flèches qui tournent, grâce aux complexes.

## À retenir

- `i² = -1` ; un complexe s'écrit `a + bi`, c'est le point (a, b).
- `abs(z)` est sa longueur (module), `arg(z)` son angle (argument), `conj(z)` son reflet.
- Multiplier par i : un quart de tour. Multiplier deux complexes : longueurs multipliées, angles
  ajoutés.
- `exp(i t) = cos(t) + i sin(t)`, le point du cercle à l'angle t ; `exp(i π/2) = i` (un quart de
  tour), `exp(i π) = -1` (un demi-tour).
- `place(z)` marque le point, `trace(z)` dessine la flèche ; `z(t) = …` dessine une courbe.
- Une fonction de x à valeurs complexes se trace par ses parties réelle et imaginaire ; la
  propriété `vue` montre plutôt le module, la densité |ψ|², l'argument ou la phase en couleur.

## Le piège classique

**Croire que « imaginaire » veut dire « qui n'existe pas ».** Les complexes sont aussi réels que
les nombres négatifs, qu'on a longtemps trouvés absurdes eux aussi (« comment avoir moins que
rien ? »). Ce sont des points du plan, avec des règles de calcul précises, et ils servent tous
les jours dans l'électricité, la radio, la mécanique quantique.

Autre piège : **sqrt(a) sqrt(b) = sqrt(ab) n'est plus vrai** avec des nombres négatifs.

```grapher
affiche("sqrt(-1) sqrt(-1) = ", sqrt(-1) * sqrt(-1))
affiche("sqrt((-1)(-1)) = ", sqrt((-1) * (-1)))
```
