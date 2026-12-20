---
titre: L'énergie et le hamiltonien
theme: Physique
mots:
resume: l'énergie se transforme sans se perdre ; énergie de mouvement et énergie de position, le diagramme d'énergie, l'espace des phases, et le hamiltonien, la recette qui donne l'énergie
voir: equations-differentielles, derivee, courbes-parametrees, hermite, valeurs-propres
ordre: 31
---

# L'énergie et le hamiltonien

## L'idée en une phrase

**L'énergie est une monnaie que la nature échange sans jamais en perdre un centime. Une bille
qui roule dans un bol troque sans cesse sa vitesse contre de la hauteur, puis sa hauteur contre
de la vitesse, mais la somme des deux reste toujours la même.**

## Deux formes d'énergie

**L'énergie de mouvement** (on dit **cinétique**) : tout ce qui bouge en possède. Pour une masse
m qui va à la vitesse v :

énergie cinétique = ½ m v²

Le carré compte beaucoup : une voiture deux fois plus rapide a **quatre fois** plus d'énergie, et
il lui faut quatre fois plus de distance pour freiner.

**L'énergie de position** (on dit **potentielle**) : celle qui est « en réserve » à cause de
l'endroit où l'on se trouve. Une bille en haut d'un toboggan en a beaucoup ; un ressort tendu
aussi. On la note V(x) : elle dépend de la position x. Sa courbe est un **paysage** : la bille
roule comme si elle glissait sur cette courbe.

- pour un objet en hauteur : V = m g h (g ≈ 9,8 sur Terre, h la hauteur) ;
- pour un ressort étiré de x : V(x) = ½ k x² (k : la raideur du ressort), une cuvette en U.

Dans toute la suite, on prend m = 1 et k = 1 pour alléger les calculs : V(x) = x²/2.

## La bille dans le bol

Lâchons une bille sans élan sur le bord d'une cuvette V(x) = x²/2, en x = −2. La pente du
paysage la pousse vers le fond : la force est l'opposée de la pente, −V'(x). Avec m = 1, la
règle du mouvement s'écrit (voir la fiche « Les équations différentielles », où x joue le rôle
du temps) :

y''(x) = −V'(y(x)) = −y(x)

Regardez-la rouler (lancez l'animation), et calculons son énergie totale à plusieurs instants :

```grapher
V(x) = x^2/2
y''(x) = -y(x)
y(0) = -2
y'(0) = 0
bille(t) = [y(t), V(y(t))]
cinetique(x) = y'(x)^2/2
potentielle(x) = V(y(x))
totale(x) = cinetique(x) + potentielle(x)
trace(V {couleur: gris}, bille {début: 0, fin: 6.283, mobile: oui, couleur: rouge})
affiche("énergie totale au départ :", totale(0), " ; après 1 s :", format(totale(1) {décimales: 4}), " ; après 3 s :", format(totale(3) {décimales: 4}))
```

| Où est la bille ? | Vitesse | Énergie cinétique | Énergie potentielle | Total |
|---|---|---|---|---|
| au bord (x = −2) | 0 | 0 | 2 | **2** |
| au fond (x = 0) | 2 (la plus grande) | 2 | 0 | **2** |
| de l'autre côté (x = 2) | 0 | 0 | 2 | **2** |

C'est la **conservation de l'énergie**. Traçons les deux formes au cours du temps : quand l'une
monte, l'autre descend exactement d'autant.

```grapher
V(x) = x^2/2
y''(x) = -y(x)
y(0) = -2
y'(0) = 0
cinetique(x) = y'(x)^2/2
potentielle(x) = V(y(x))
totale(x) = cinetique(x) + potentielle(x)
trace(cinetique {couleur: orange, intervalle: 0 à 12}, potentielle {couleur: bleu, intervalle: 0 à 12}, totale {couleur: noir, épaisseur: 3, intervalle: 0 à 12})
```

## Le diagramme d'énergie

Voici l'outil favori des physiciens : tracer le paysage V(x) et, par-dessus, une ligne horizontale
à la hauteur de l'énergie totale E. La bille ne peut aller **que là où le paysage est sous la
ligne** : ailleurs, il lui faudrait une énergie cinétique négative, ce qui est impossible
(½ v² n'est jamais négatif).

Les points où le paysage touche la ligne (V(x) = E) sont les **points de demi-tour** : la bille
s'y arrête un instant, puis repart en arrière. Pour la cuvette et E = 2 :

```grapher
V(x) = x^2/2
E = 2
niveau(x) = E
affiche("demi-tour en :", racines(V(x) - E, x))
trace(V {couleur: bleu}, niveau {couleur: rouge, style: tirets, légende: "énergie E = 2"})
```

Un paysage plus intéressant : le **pendule**. Sa position est un angle x, et son paysage
V(x) = 1 − cos(x) est une suite de creux (le pendule en bas) et de bosses (le pendule à
l'envers, en équilibre instable, hauteur 2).

- Avec une énergie **plus petite que 2**, la ligne coupe le creux : le pendule se balance.
- Avec une énergie **plus grande que 2**, la ligne passe au-dessus des bosses : le pendule fait
  des tours complets, sans jamais s'arrêter.

```grapher
V(x) = 1 - cos(x)
basse(x) = 1.125
haute(x) = 3.125
trace(V {couleur: bleu, intervalle: -10 à 10}, basse {couleur: vert, style: tirets, légende: "se balance"}, haute {couleur: rouge, style: tirets, légende: "fait le tour"})
```

## L'espace des phases

Pour décrire complètement l'état de la bille à un instant, il faut **deux** nombres : sa
position et sa vitesse. Dessinons-les comme un point du plan : position en horizontal, vitesse en
vertical. Ce plan s'appelle l'**espace des phases**. Au fil du temps, le point trace une courbe.

Pour le pendule, les deux énergies précédentes donnent deux sortes de courbes : une boucle
fermée (il se balance et revient au même état), ou une vague qui file vers la droite (il tourne,
et son angle grandit sans fin).

```grapher
a''(x) = -sin(a(x))
a(0) = 0
a'(0) = 1.5
b''(x) = -sin(b(x))
b(0) = 0
b'(0) = 2.5
balance(t) = [a(t), a'(t)]
tour(t) = [b(t), b'(t)]
trace(balance {début: 0, fin: 20, mobile: oui, légende: "se balance"}, tour {début: 0, fin: 12, mobile: oui, légende: "fait le tour"})
```

Chaque courbe de l'espace des phases est une courbe **d'énergie constante**. Deux courbes
d'énergies différentes ne se croisent jamais : le présent détermine tout l'avenir.

## Le hamiltonien : la recette de l'énergie

Plutôt que la vitesse v, les physiciens préfèrent l'**élan**, ou **quantité de mouvement**,
p = m v (une balle de tennis et un camion à la même vitesse n'ont pas le même élan). Avec
lui, l'énergie cinétique ½ m v² s'écrit p²/(2m). L'énergie totale devient une fonction de la
position et de l'élan :

**H(x, p) = p²/(2m) + V(x)**

Cette recette porte le nom du mathématicien irlandais William Rowan Hamilton (1833) : c'est le
**hamiltonien**. Il ne contient que deux ingrédients, le mouvement (p²/2m) et le paysage (V), et
pourtant il dit tout :

- **combien vaut l'énergie** d'un état (x, p) ;
- **comment l'état évolue** : la position avance au rythme de p/m (la vitesse), et l'élan change
  au rythme de −V'(x) (la pente du paysage, comme pour la bille).

Pour le ressort (m = 1, k = 1), H = p²/2 + x²/2. Comme fonction de deux variables, c'est une
**surface** : un bol. Dans Grapher, la seconde variable s'appelle y ; ici, elle joue le rôle de p.

```grapher
H(x, y) = y^2/2 + x^2/2       # y joue le rôle de l'élan p
trace(H)
```

Le mouvement se fait **à altitude constante** sur ce bol : l'état (x, p) tourne en rond le long
d'une courbe de niveau, un cercle. C'est exactement ce que dit la conservation de l'énergie.

## Pourquoi le hamiltonien est si important

En mécanique classique, il est une façon élégante de réécrire les lois de Newton. Mais au
XXᵉ siècle, il est devenu la clé de la **mécanique quantique** : on y garde exactement la même
recette, p²/(2m) + V(x), mais la position et l'élan y deviennent des **matrices** (on verra
pourquoi dans la fiche suivante). Le hamiltonien devient alors une matrice, et **ses valeurs
propres sont les seules énergies permises** (voir la fiche « Valeurs propres et vecteurs
propres »).

Vous en avez déjà rencontré un sans le savoir : la matrice −D + X² de la fiche « Les polynômes
d'Hermite » est (au facteur 2 près) le hamiltonien quantique du ressort. Ses valeurs propres
1, 3, 5, 7… deviendront les niveaux d'énergie ½, 3/2, 5/2, 7/2… de l'oscillateur quantique.

## Dans la vie de tous les jours

- **Les montagnes russes** : le premier sommet est toujours le plus haut. Toute l'énergie du
  parcours vient de lui ; aucune bosse suivante ne peut le dépasser (diagramme d'énergie !).
- **Le saut à la perche** : l'athlète transforme sa vitesse de course en hauteur. Avec 10 m/s, ½ v²
  = g h donne h ≈ 5 m, à peu près le record du monde (plus la hauteur de son centre de gravité).
- **Le barrage** : l'eau en hauteur stocke une énergie potentielle, transformée en mouvement
  puis en électricité.
- **Le freinage** : l'énergie cinétique ne disparaît pas, elle devient de la chaleur dans les
  freins.

## À retenir

- Énergie cinétique ½ m v² (le mouvement), énergie potentielle V(x) (la position, le paysage).
- Sans frottement, leur somme est **conservée**.
- Diagramme d'énergie : la bille reste là où V(x) ≤ E ; demi-tour où V(x) = E.
- Espace des phases : (position, vitesse) ; chaque trajectoire est une courbe d'énergie
  constante.
- Le hamiltonien H(x, p) = p²/(2m) + V(x) donne l'énergie d'un état et dit comment il évolue. En
  mécanique quantique, il devient une matrice dont les valeurs propres sont les énergies
  permises.

## Les pièges classiques

**Croire que l'énergie se perd avec les frottements.** Elle se transforme en chaleur, que nos
formules ne comptent pas. Avec un frottement, l'énergie de mouvement et de position diminue, en
escalier, au rythme des oscillations :

```grapher
y''(x) = -y(x) - 0.2 y'(x)       # le ressort, et l'air qui freine
y(0) = 2
y'(0) = 0
E(x) = y'(x)^2/2 + y(x)^2/2
trace(E {couleur: rouge, intervalle: 0 à 30, légende: "énergie (sans la chaleur)"})
```

**Confondre vitesse et élan.** p = m v : pour une même vitesse, l'élan dépend de la masse. Avec
m = 1, ils ont la même valeur, ce qui cache la différence.
