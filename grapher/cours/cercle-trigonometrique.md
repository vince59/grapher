---
titre: Le cercle trigonométrique
theme: Trigonométrie
mots:
resume: un point qui tourne sur un cercle de rayon 1 : son ombre horizontale est le cosinus, sa hauteur le sinus
voir: radian, trigonometrie, courbes-parametrees
ordre: 8
---

# Le cercle trigonométrique

## L'idée en une phrase

Un point tourne sur un cercle de **rayon 1**, centré au milieu du repère. Après avoir parcouru
un arc de longueur t (l'angle, en radians), **son ombre sur l'axe horizontal est cos(t), son
ombre sur l'axe vertical est sin(t)**. Tout le reste en découle.

## Le voir bouger

Lancez cet exemple : le point bleu tourne, et ses deux ombres glissent sur les axes. L'ombre
horizontale va et vient entre -1 et 1 : c'est le cosinus. L'ombre verticale monte et descend :
c'est le sinus.

Le point rouge avance vers la droite à la même vitesse que l'angle, à **la même hauteur** que le
point bleu. Il dessine la courbe du sinus : **la courbe du sinus, c'est la hauteur du point qui
tourne, déroulée dans le temps**.

```grapher
cercle(t) = [cos(t), sin(t)]
onde(t) = [t, sin(t)]           # avance de t, à la hauteur du point qui tourne
trace(cercle {ombres: oui, couleur: bleu, légende: "le point qui tourne"})
trace(onde {mobile: oui, couleur: rouge, légende: "sa hauteur, déroulée : sin(t)"})
```

## Dans la vie de tous les jours

### Le manège vu de côté

Un cheval de bois tourne sur un manège. Vu de très loin, **de côté**, on ne voit plus le cercle :
le cheval semble simplement aller et venir, de gauche à droite, ralentir aux extrémités et
filer au milieu. C'est l'ombre horizontale du point : un **cosinus**.

### Le piston du moteur

Dans un moteur, la roue (le vilebrequin) tourne et pousse le piston, qui monte et descend en
ligne droite. Le mouvement du piston est, en première approximation, l'ombre verticale du point
qui tourne : un **sinus**. Le cercle transforme une rotation en va-et-vient, et inversement.

## Lire les valeurs sur le cercle

Le point part de **(1, 0)**, à droite, et tourne dans le **sens inverse des aiguilles d'une
montre**.

| angle | position | cos | sin |
|---|---|---|---|
| 0 | à droite | 1 | 0 |
| π/2 (quart de tour) | en haut | 0 | 1 |
| π (demi-tour) | à gauche | -1 | 0 |
| 3π/2 | en bas | 0 | -1 |
| 2π (tour complet) | retour à droite | 1 | 0 |

Les **signes** se lisent directement : dans le quart en haut à droite, les deux ombres sont
positives ; en haut à gauche, cos est négatif et sin positif ; en bas à gauche, les deux sont
négatifs ; en bas à droite, cos est positif et sin négatif.

Pour un angle de **π/6** (30°), le point est monté à **mi-hauteur** : sin(π/6) = 1/2. L'arc tracé
en épais ci-dessous montre le chemin parcouru depuis le départ.

```grapher
cercle(t) = [cos(t), sin(t)]
arc(t) = [cos(t), sin(t)]
trace(cercle {couleur: gris})
trace(arc {début: 0, fin: π/6, épaisseur: 5, couleur: rouge, légende: "un arc de longueur π/6"})
affiche("cos(π/6) = ", cos(π/6))
affiche("sin(π/6) = ", sin(π/6))
```

## Ce que le cercle explique d'un coup

- **cos et sin restent entre -1 et 1** : les ombres ne sortent jamais du cercle de rayon 1.
- **cos² + sin² = 1** : le point est toujours à la distance 1 du centre (Pythagore).
- **Ils se répètent tous les 2π** : après un tour, le point est revenu au même endroit,
  `sin(t + 2π) = sin(t)`.
- **sin(-t) = -sin(t)** : tourner dans l'autre sens donne la même position, en miroir par rapport
  à l'axe horizontal.

```grapher
affiche("sin(1 + 2π) - sin(1) = ", sin(1 + 2π) - sin(1))
affiche("sin(-1) + sin(1) = ", sin(-1) + sin(1))
affiche("cos(3π/4) : ", cos(3π/4), " (en haut à gauche : négatif)")
```

## À retenir

- Cercle de rayon 1, départ à droite, rotation dans le sens inverse des aiguilles d'une montre.
- L'angle t se mesure par la longueur de l'arc parcouru : c'est le radian.
- cos(t) = ombre horizontale, sin(t) = ombre verticale.
- La courbe du sinus est la hauteur du point, déroulée dans le temps.

## Le piège classique

**Penser comme une horloge.** Une aiguille part du haut et tourne vers la droite. Le point du
cercle trigonométrique part de **la droite** et tourne **vers le haut**, dans l'autre sens.
Un quart de tour amène donc le point en haut, et non à droite.
