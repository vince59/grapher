---
titre: Sinus, cosinus et tangente
theme: Trigonométrie
mots: sin, cos, tan, asin, acos, atan
resume: les coordonnées d'un point qui tourne sur un cercle : tout ce qui tourne ou oscille
voir: cercle-trigonometrique, radian, fonction, derivee, hyperbolique, sinus-exponentielle, produit-matriciel
ordre: 7
---

# Sinus, cosinus et tangente

## L'idée en une phrase

Un point tourne sur un cercle de rayon 1. Après avoir tourné d'un angle x, **le cosinus est
sa position horizontale, le sinus sa hauteur**. C'est pourquoi sinus et cosinus décrivent
tout ce qui **tourne** ou **oscille** : roues, vagues, marées, sons, saisons.

## Dans la vie de tous les jours

### La grande roue

Une nacelle de grande roue tourne à vitesse constante. Sa hauteur monte, redescend,
remonte… sans fin, toujours de la même façon. Une roue de 18 m de rayon, dont l'axe est à
20 m du sol et qui fait un tour en 10 minutes, met la nacelle à cette hauteur au bout de
x minutes (départ en bas) :

`hauteur(x) = 20 - 18 cos(2π x / 10)`

- **20** : la hauteur de l'axe, autour de laquelle on oscille ;
- **18** : le rayon, c'est-à-dire l'*amplitude* de l'oscillation ;
- **10** : la *période*, le temps d'un tour.

```grapher
# Grande roue : axe à 20 m, rayon 18 m, un tour en 10 min
hauteur(x) = 20 - 18 cos(2π x / 10)
affiche("au départ : ", hauteur(0), " m")
affiche("après 5 min (en haut) : ", hauteur(5), " m")
affiche("après 2,5 min (un quart de tour) : ", hauteur(2.5), " m")
trace(hauteur {couleur: bleu, légende: "hauteur de la nacelle (m), x en minutes"})
```

### Les marées

La mer monte et descend environ toutes les 12 h 25 min (12,4 h). Une marée de 2 m d'amplitude
autour d'un niveau moyen de 3 m suit la même forme : `niveau(x) = 3 + 2 cos(2π x / 12.4)`.
Le même modèle sert pour la durée du jour au fil de l'année, ou pour la vibration d'une
corde de guitare.

### La pente d'une route

Un panneau « 10 % » signifie que la route monte de 10 m pour 100 m parcourus à l'horizontale.
La **tangente** de l'angle de la route est justement ce rapport : hauteur ÷ distance
horizontale. Pour retrouver l'angle à partir de la pente, on utilise la fonction inverse,
`atan` : une pente de 10 % fait un angle d'environ 5,7°, bien moins que ce qu'on imagine.

```grapher
affiche("angle d'une pente de 10 % : ", format(atan(0.1) * 180 / π {décimales: 1}), "°")
affiche("angle d'une pente de 100 % : ", format(atan(1) * 180 / π {décimales: 1}), "°")
s(x) = sin(x)
c(x) = cos(x)
trace(s {couleur: rouge, légende: "sinus : la hauteur"}, c {couleur: bleu, légende: "cosinus : la position horizontale"})
```

## Les valeurs à connaître

Sur le cercle de rayon 1, en partant de la droite (angle 0) et en tournant vers le haut :

- angle 0 : cos = 1, sin = 0 (le point est à droite) ;
- un quart de tour (`π/2`) : cos = 0, sin = 1 (en haut) ;
- un demi-tour (`π`) : cos = -1, sin = 0 (à gauche) ;
- un sixième de demi-tour (`π/6`, soit 30°) : sin = 1/2.

Le point reste sur le cercle de rayon 1, donc, d'après Pythagore,
`cos(x)^2 + sin(x)^2 = 1`, quel que soit x.

```grapher
affiche("sin(π/6) = ", sin(π/6))
affiche("cos(π) = ", cos(π))
affiche("cos² + sin² pour x = 1 : ", format(cos(1)^2 + sin(1)^2 {décimales: 6}))
```

## À retenir

- cos = position horizontale, sin = hauteur, pour un point qui tourne sur un cercle de rayon 1.
- Elles se répètent à chaque tour : **période** 2π (un tour complet).
- `A sin(…)` : A règle l'**amplitude** ; ce qui est dans la parenthèse règle la **période**.
- tan = sin ÷ cos = la **pente**. `asin`, `acos`, `atan` retrouvent l'angle.
- Avec les nombres complexes, le sinus s'écrit avec des exponentielles : voir
  [Le sinus et l'exponentielle](fiche:sinus-exponentielle).

## Le piège classique

**Donner l'angle en degrés.** Les fonctions sin, cos et tan attendent des **radians** : `sin(30)`
n'est pas le sinus de 30°. Voir la fiche sur les radians.

```grapher
affiche("sin(30) en radians : ", sin(30))
affiche("sin(30°) : ", sin(30 * π / 180))
```
