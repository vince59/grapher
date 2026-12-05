---
titre: Les fonctions hyperboliques
theme: Fonctions
mots: sinh, cosh, tanh
resume: des cousines de l'exponentielle : la forme d'un câble suspendu (cosh), une vitesse qui plafonne (tanh)
voir: exponentielle, trigonometrie, derivee, complexes
ordre: 6
---

# Les fonctions hyperboliques

## L'idée en une phrase

`cosh`, `sinh` et `tanh` (cosinus, sinus et tangente **hyperboliques**) ne sont pas des
fonctions qui tournent ou oscillent : ce sont des **mélanges de deux exponentielles**, l'une
qui monte (`exp(x)`) et l'autre qui descend (`exp(-x)`).

`cosh(x) = (exp(x) + exp(-x)) / 2` et `sinh(x) = (exp(x) - exp(-x)) / 2`

## Dans la vie de tous les jours

### Le câble électrique entre deux poteaux

Un câble, une chaîne ou un collier tenu par ses deux bouts pend en formant une courbe en U
très particulière, la **chaînette**. Ce n'est pas une parabole, contrairement à ce que pensait
Galilée : c'est un **cosh**. Il a fallu attendre 1691 pour que Leibniz, Huygens et Jean
Bernoulli le démontrent.

Pourquoi un cosh ? Chaque morceau du câble est tiré par son propre poids et par les morceaux
voisins ; l'équilibre de ces forces donne exactement le mélange des deux exponentielles : le
câble « remonte » de chaque côté de son point le plus bas, symétriquement.

Les deux courbes ci-dessous partent des mêmes poteaux et ont le même point le plus bas :
la chaînette (le vrai câble) est un peu plus plate au fond et plus raide près des poteaux
que la parabole.

```grapher
# Un câble entre deux poteaux placés en x = -5 et x = 5 (mètres)
câble(x) = 1 + 4 (cosh(x / 4) - 1)              # point le plus bas : 1 m
parabole(x) = 1 + (câble(5) - 1) * (x / 5)^2    # mêmes poteaux, même fond
affiche("hauteur aux poteaux : ", format(câble(5) {décimales: 2}), " m")
trace(câble {couleur: noir, épaisseur: 3, légende: "le vrai câble : une chaînette (cosh)"})
trace(parabole {couleur: orange, style: tirets, légende: "une parabole, pour comparer"})
```

L'arche de Saint-Louis, aux États-Unis, est une chaînette **retournée** : c'est la forme
d'arche la plus solide, car elle ne travaille qu'en compression, comme le câble ne travaille
qu'en tension.

### Le parachutiste et la vitesse limite

Un parachutiste qui saute accélère d'abord comme une pierre. Mais plus il va vite, plus l'air
le freine, et sa vitesse finit par **plafonner** à une vitesse limite (environ 55 m/s, soit
200 km/h, avant l'ouverture du parachute). Sa vitesse suit une **tangente hyperbolique** :
`tanh` part de 0, monte presque en ligne droite, puis s'aplatit et ne dépasse jamais 1.

```grapher
# Vitesse d'un parachutiste en chute libre (m/s), x en secondes
vlim = 55                                   # vitesse limite, m/s
vitesse(x) = vlim tanh(9.81 x / vlim)
affiche("après 2 s : ", format(vitesse(2) * 3.6 {décimales: 0}), " km/h")
affiche("après 5 s : ", format(vitesse(5) * 3.6 {décimales: 0}), " km/h")
affiche("après 20 s : ", format(vitesse(20) * 3.6 {décimales: 0}), " km/h")
trace(vitesse {couleur: bleu, légende: "vitesse (m/s) : elle plafonne à 55 m/s"})
```

La même forme en S décrit tout ce qui **sature** : un muscle qui ne peut pas se contracter
plus, un amplificateur de guitare qui « écrête » le son, un neurone artificiel qui s'active.

## Pourquoi « hyperbolique » ?

Pour cos et sin, le point (cos x, sin x) parcourt un **cercle** : `cos² + sin² = 1`. Pour cosh
et sinh, le point (cosh x, sinh x) parcourt une **hyperbole** : `cosh² - sinh² = 1`. Un seul
signe change, et les formules se ressemblent beaucoup, d'où les noms. Mais les courbes n'ont
rien à voir : cos oscille, cosh grandit sans fin.

```grapher
affiche("cosh(1) = ", cosh(1))
affiche("(exp(1) + exp(-1)) / 2 = ", (exp(1) + exp(-1)) / 2)
affiche("cosh² - sinh² pour x = 2 : ", format(cosh(2)^2 - sinh(2)^2 {décimales: 6}))
ch(x) = cosh(x)
sh(x) = sinh(x)
th(x) = tanh(x)
trace(ch {couleur: rouge, légende: "cosh : un U, jamais sous 1"})
trace(sh {couleur: bleu, légende: "sinh : monte de -∞ à +∞"})
trace(th {couleur: vert, légende: "tanh : un S, entre -1 et 1"})
```

## Le lien caché : cos et cosh sont la même fonction

La ressemblance des formules n'est pas un hasard. Avec les nombres complexes (le nombre `i` tel
que i² = -1), le sinus et le sinus hyperbolique deviennent **la même fonction, vue sous deux
angles** :

`cos(i x) = cosh(x)` et `sin(i x) = i sinh(x)`

D'où vient le second ? Le sinus s'écrit avec des exponentielles (formule d'Euler) :

`sin(z) = (exp(i z) - exp(-i z)) / (2i)`

On remplace z par i x. Comme i × i = -1, on a i z = -x et -i z = x :

`sin(i x) = (exp(-x) - exp(x)) / (2i)`

Diviser par i, c'est multiplier par -i (car 1/i = -i), ce qui retourne la soustraction :

`sin(i x) = i (exp(x) - exp(-x)) / 2 = i sinh(x)`

Le même calcul donne `cos(i x) = (exp(-x) + exp(x)) / 2 = cosh(x)`. C'est pour cela que
cos² + sin² = 1 devient cosh² − sinh² = 1 : en remplaçant sin par i sinh, le carré fait
apparaître i² = -1, et le **+ devient un −**.

Grapher fait ces simplifications tout seul : écrivez `f(x) = sin(i x) * i`, il affiche
`f(x) = -sinh(x)` (i sinh(x) × i = i² sinh(x) = -sinh(x)).

```grapher
affiche("cos(i) = ", format(cos(i) {décimales: 5}), "   cosh(1) = ", format(cosh(1) {décimales: 5}))
affiche("sin(2i) = ", format(sin(2i) {décimales: 5}), "   i sinh(2) = ", format(i sinh(2) {décimales: 5}))
f(x) = sin(i x) * i            # survolez f : -sinh(x)
trace(f {couleur: bleu, légende: "sin(i x) × i = -sinh(x)"})
```

## À retenir

- `cosh(x) = (exp(x) + exp(-x)) / 2` : courbe en U, symétrique, toujours au moins 1.
  C'est la forme d'un **câble suspendu**.
- `sinh(x) = (exp(x) - exp(-x)) / 2` : monte de -∞ à +∞, vaut 0 en 0.
- `tanh(x) = sinh(x) / cosh(x)` : un S coincé entre -1 et 1. C'est la forme de ce qui
  **plafonne**.
- La dérivée de cosh est sinh, et la dérivée de sinh est cosh (sans signe moins, contrairement
  à cos et sin).

## Le piège classique

**Croire que cosh oscille comme cos.** Malgré le nom, cosh ne revient jamais en arrière : il ne
fait que grandir de chaque côté de 0. « Hyperbolique » parle de la forme de la courbe décrite
par (cosh, sinh), pas d'un mouvement circulaire.

```grapher
ch(x) = cosh(x)
affiche("la dérivée de cosh est sinh : ch'(1) - sinh(1) = ", ch'(1) - sinh(1))
affiche("cos(10) = ", format(cos(10) {décimales: 3}), " mais cosh(10) = ", format(cosh(10) {décimales: 0, milliers: oui}))
```
