---
titre: Les équations différentielles
theme: Analyse
resume: on ne connaît pas la courbe, seulement la règle qui dit comment elle change ; avec le point de départ, on la reconstruit pas à pas : le café qui refroidit, la population, le ressort
voir: derivee, primitive, exponentielle, trigonometrie
ordre: 19
---

# Les équations différentielles

## L'idée en une phrase

**Une équation différentielle ne dit pas où est la courbe : elle dit comment elle bouge. Comme
un randonneur qui ne connaît que la règle « à chaque pas, suis la pente que t'indique la
boussole », on retrouve tout le chemin dès qu'on sait d'où l'on part.**

## Le café qui refroidit

Un café servi à 90 °C, dans une pièce à 20 °C. On ne connaît pas de formule pour sa température,
mais on connaît une **règle** : plus le café est chaud par rapport à la pièce, plus il refroidit
vite. À 90 °C (70 degrés de trop), il perd vite de la chaleur ; à 25 °C (5 degrés de trop),
presque plus.

En notant T(x) la température après x minutes, la vitesse de refroidissement est la dérivée
T'(x) (voir la fiche « La dérivée »), et la règle s'écrit :

`T'(x) = -0.1 (T(x) - 20)`

| Morceau | Ce qu'il dit |
|---|---|
| `T'(x)` | la vitesse à laquelle la température change |
| `T(x) - 20` | de combien le café est plus chaud que la pièce |
| `-0.1` | il perd chaque minute 10 % de cet écart (le signe − : il refroidit) |

C'est une **équation différentielle** : une équation dont l'inconnue est une **fonction**, et
qui relie cette fonction à ses dérivées. Il lui manque une information pour fixer la courbe :
**d'où l'on part**. C'est la **condition de départ** `T(0) = 90`.

```grapher
T'(x) = -0.1 (T(x) - 20)     # la règle
T(0) = 90                    # le départ : 90 °C à la minute 0
piece(x) = 20
trace(T {couleur: rouge, épaisseur: 3, intervalle: 0 à 40}, piece {couleur: gris, style: tirets})
affiche("après 10 minutes :", T(10), "°C ; après 30 minutes :", T(30), "°C")
```

Ici, x joue le rôle du temps : dans Grapher, la lettre t est réservée aux animations.

## Pas à pas

Comment trouver la courbe sans formule ? Exactement comme le randonneur :

1. Au départ, T = 90. La règle donne la pente : -0.1 × (90 − 20) = **-7** degrés par minute.
2. On avance un peu dans cette direction : une minute plus tard, environ 90 − 7 = **83 °C**.
3. Là, la règle donne une nouvelle pente : -0.1 × (83 − 20) = **-6.3**. On avance encore : 76.7 °C.
4. Et ainsi de suite.

Avec des pas d'une minute, l'approximation est grossière (la pente change pendant la minute).
Grapher fait des pas bien plus petits, ajustés à la courbe, et une moyenne habile de plusieurs
pentes à chaque pas (la méthode de **Runge-Kutta**) : le résultat est juste à huit chiffres
près.

![Le champ de pentes du café : à chaque point, un petit trait indique la pente donnée par la règle ; le café à 90 °C et un jus à 5 °C suivent ces traits et tendent tous deux vers 20 °C](images/equations-differentielles.png)

L'image montre ce que « voit » la règle : à chaque point (instant, température), un petit trait
indique la pente à suivre. La courbe n'a pas le choix, elle suit les traits. **Changer le
départ change la courbe**, mais pas la règle : un jus sorti du frigo à 5 °C se **réchauffe**
en suivant la même équation, et finit lui aussi à 20 °C.

```grapher
T'(x) = -0.1 (T(x) - 20)
T(0) = 90
J'(x) = -0.1 (J(x) - 20)     # même règle…
J(0) = 5                     # … autre départ
trace(T {couleur: rouge, légende: "café"}, J {couleur: bleu, légende: "jus"})
```

Ici, les mathématiciens savent écrire la solution : T(x) = 20 + 70 exp(-x/10) (une
exponentielle, voir la fiche « Exponentielle et logarithme »). Grapher la cherche aussi, avec
les mêmes recettes que dans un cours (séparer les variables, deviner une exponentielle…) :
`affiche(T)` la montre quand il la trouve.

```grapher
T'(x) = -0.1 (T(x) - 20)
T(0) = 90
affiche(T)
formule(x) = 20 + 70 exp(-x/10)
affiche("pas à pas :", T(10), " ; formule :", formule(10))
```

Mais pour beaucoup d'équations différentielles, **aucune formule n'existe** : c'est démontré
pour le pendule, par exemple. `affiche` le dit, et le calcul pas à pas est alors la seule façon
de connaître la courbe (c'est pour cela que Grapher trace toujours pas à pas).

```grapher
a''(x) = -sin(a(x))      # le pendule
a(0) = 0
a'(0) = 1.5
affiche(a)
trace(a {intervalle: 0 à 20})
```

## La population

**Des lapins sur une île.** Plus il y a de lapins, plus il naît de lapereaux : la population
grandit à une vitesse proportionnelle à sa taille.

`p'(x) = 0.3 p(x)` : chaque année, 30 % de lapins en plus.

La solution est une **exponentielle** : la population double tous les deux ans et quelques, sans
fin. Mais l'île est petite : l'herbe manque quand les lapins approchent de 1000. On corrige la
règle : la croissance ralentit quand on approche de cette limite.

`q'(x) = 0.3 q(x) (1 - q(x) / 1000)` : la **croissance logistique**.

```grapher
p'(x) = 0.3 p(x)                       # sans limite
p(0) = 10
q'(x) = 0.3 q(x) (1 - q(x) / 1000)     # l'île ne nourrit que 1000 lapins
q(0) = 10
trace(p {couleur: rouge, légende: "sans limite"}, q {couleur: vert, épaisseur: 3, légende: "sur l'île"})
affiche("après 30 ans : sans limite", p(30), "; sur l'île", q(30))
```

La courbe verte, en forme de **S**, se retrouve partout : une épidémie, une rumeur, les ventes
d'un nouveau téléphone… Lente au début, très rapide au milieu, elle plafonne à la fin.

## Le ressort : une équation en y''

Un poids accroché à un ressort. Plus on l'écarte de sa position de repos, plus le ressort le
ramène fort : son **accélération** (la dérivée de la vitesse, donc la dérivée seconde y'') est
opposée à l'écart.

`y''(x) = -y(x)`

Cette fois, il faut **deux** conditions de départ. Connaître la position ne suffit pas : un poids
lâché sans élan et un poids lancé vers le haut depuis le même endroit ne font pas le même
mouvement. Il faut aussi la **vitesse** de départ, y'(0).

```grapher
y''(x) = -y(x)       # le ressort ramène le poids
y(0) = 1             # écarté de 1
y'(0) = 0            # lâché sans élan
trace(y {couleur: bleu, épaisseur: 3, légende: "position"}, y' {couleur: orange, légende: "vitesse"})
affiche("y(π) =", y(pi), " ; comparez avec cos(π) =", cos(pi))
```

On retrouve le **cosinus** : le poids oscille sans fin, et sa vitesse (le −sinus) est en
retard d'un quart de tour. Ajoutons un frottement, qui freine d'autant plus que le poids va
vite (un terme en y') :

```grapher
y''(x) = -y(x) - 0.3 y'(x)     # le ressort, et l'air qui freine
y(0) = 1
y'(0) = 0
enveloppe(x) = exp(-0.15 x)
trace(y {couleur: bleu, épaisseur: 3, intervalle: 0 à 30}, enveloppe {couleur: gris, style: tirets, intervalle: 0 à 30})
```

Les oscillations s'amortissent : c'est l'amortisseur d'une voiture, ou une balançoire qu'on
arrête de pousser. (On ne trace qu'à partir de x = 0 : à gauche, la courbe remonterait le temps, et
les oscillations y grandiraient au lieu de s'amortir.)

**En général** : une équation en y' a besoin de y(départ) ; une équation en y'' a besoin de
y(départ) et de y'(départ) ; une équation en y''' de trois valeurs, et ainsi de suite.

## Et l'équation de Schrödinger ?

En physique quantique, l'électron est décrit par une fonction ψ (« psi ») qui vérifie une
équation du même genre que celle du ressort :

`psi''(x) = (V(x) - E) psi(x)`

Elle ressemble à y'' = -y, mais le nombre qui multiplie ψ change d'un endroit à l'autre. Ce
sera l'objet de la fiche sur l'équation de Schrödinger : on y verra que pour la plupart des
énergies E, la solution s'envole vers l'infini, et que seules quelques énergies donnent une
courbe raisonnable. Ce sont les seules énergies que l'électron peut avoir.

## À retenir

- Une équation différentielle relie une fonction inconnue à ses dérivées : c'est une **règle de
  changement**, pas une formule.
- Avec les **conditions de départ**, la courbe est entièrement déterminée : une pour une
  équation en y', deux (valeur et pente) pour une équation en y''.
- Grapher la calcule pas à pas (Runge-Kutta). On l'écrit comme au tableau :
  `y''(x) = -y(x)`, puis `y(0) = 1` et `y'(0) = 0`. La solution s'utilise ensuite comme une
  fonction : `y(2)`, `trace(y, y')`.
- `y' = k y` donne une exponentielle, `y'' = -y` un cosinus : deux familles qu'on retrouve
  partout.

## Les pièges classiques

**Oublier une condition de départ.** `y''(x) = -y(x)` avec seulement `y(0) = 1` ne suffit pas :
le poids peut partir avec n'importe quel élan. Grapher le signale : « il manque la condition de
départ : y'(0) = … ».

**Confondre l'équation et sa solution.** `y'' = -y` ne veut pas dire « y = -y » (ce qui
forcerait y = 0) : c'est l'**accélération** qui vaut l'opposé de la position. C'est la
dérivée seconde qui est reliée à la fonction.

**Croire qu'une condition se donne n'importe où.** Ici, toutes les conditions se donnent au même
point (la position et la vitesse au même instant). Donner y(0) = 0 et y(3) = 0, deux positions
à deux instants différents, est un autre problème, plus difficile, que Grapher ne résout pas
directement.
