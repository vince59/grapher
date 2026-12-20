---
titre: Les coordonnées polaires et sphériques
theme: Physique
mots:
resume: repérer un point par une direction et une distance plutôt que par « à droite, en haut » ; les courbes polaires, les surfaces sphériques, et le sin θ qui apparaît quand on mesure une sphère
voir: cercle-trigonometrique, radian, courbes-parametrees, primitive, harmoniques, hydrogene
ordre: 35
---

# Les coordonnées polaires et sphériques

## L'idée en une phrase

**Un radar ne dit pas « 3 km à droite, 4 km en haut » : il dit « dans cette direction, à 5 km ».
Les coordonnées polaires repèrent un point comme un radar, par un angle et une distance.**

Les coordonnées habituelles (x, y) quadrillent le plan comme les rues d'une ville. Mais quand
tout tourne autour d'un centre (un phare, une planète autour du Soleil, un électron autour du
noyau), il est plus naturel de dire **où on regarde** et **à quelle distance**.

## Le plan : r et θ

Un point est repéré par :

- **θ** (thêta), l'angle depuis l'axe horizontal, en radians ;
- **r**, la distance au centre.

On repasse en (x, y) avec le cercle trigonométrique : **x = r cos θ** et **y = r sin θ**.

```grapher
r = 2
θ0 = pi/6
affiche("x =", r cos(θ0), " y =", r sin(θ0))
```

## Les courbes polaires

Une fonction r(θ) donne une distance pour chaque direction : en faisant tourner θ, le point
dessine une courbe. Le cercle de rayon 2, qui s'écrit x² + y² = 4, devient simplement r(θ) = 2.
Et des formes très simples en polaire seraient affreuses en (x, y) :

```grapher
cercle(θ) = 2
cardioide(θ) = 1 + cos(θ)
rose(θ) = 2 cos(3θ)
spirale(θ) = θ/4
trace(cercle {couleur: gris}, cardioide, rose, spirale {fin: 6π})
```

- La **cardioïde** a la forme d'un cœur : c'est aussi la forme du micro « cardioïde » qui
  capte le son devant lui et pas derrière.
- La **rose** a 3 pétales : quand cos(3θ) est négatif, le point passe de l'autre côté du centre.
- La **spirale** s'éloigne régulièrement : θ va ici jusqu'à 6π, trois tours.

Ajoutez `mobile: oui` pour voir le point tourner : `trace(cardioide {mobile: oui})`.

## L'espace : r, θ et φ

Dans l'espace, il faut deux angles pour choisir une direction, exactement comme sur un globe :

- **θ** se mesure depuis le pôle Nord : 0 au pôle Nord, π/2 sur l'équateur, π au pôle Sud
  (c'est la latitude, comptée depuis le pôle) ;
- **φ** (phi) tourne autour de l'axe des pôles, de 0 à 2π : c'est la longitude.

Le point est alors en x = r sin θ cos φ, y = r sin θ sin φ, z = r cos θ.

Une fonction R(θ, φ) donne une distance pour chaque direction : elle dessine une surface
autour du centre (onglet 3D). R = 1 est une sphère ; une formule qui dépend de θ la déforme :

```grapher
boule(θ, φ) = 1
ballon(θ, φ) = 1 + 0.5 cos(θ)^2
trace(ballon)
```

Le ballon est étiré vers les pôles, où cos(θ)² vaut 1, et reste de rayon 1 sur l'équateur.

## Mesurer une sphère : le sin θ

Découpez un globe en petits morceaux de 1° de latitude sur 1° de longitude. Sur l'équateur,
ce sont des carrés d'environ 111 km de côté. Près des pôles, les méridiens se rapprochent et
les morceaux deviennent de fines pointes. À l'angle θ du pôle, le cercle de latitude a un rayon
**sin θ** : un morceau y est sin θ fois plus étroit.

Pour faire une somme sur toute la sphère, il faut donc compter chaque direction avec le poids
**sin θ**. Vérification : l'aire de la sphère de rayon 1 vaut 4π.

```grapher
affiche(integrale(integrale(sin(x), x, 0, pi), y, 0, 2pi))
```

(Dans l'intégrale, x joue le rôle de θ, et y celui de φ.) Sans le sin θ, on trouverait 2π²,
une fausse aire, car les pôles compteraient autant que l'équateur.

## À quoi ça sert

- **Les radars, sonars, GPS** : une direction et une distance.
- **Les orbites** : Kepler décrit la trajectoire d'une planète par r(θ), une ellipse avec le
  Soleil en un foyer.
- **Le son d'un haut-parleur, la lumière d'une ampoule** : leur intensité selon la direction est
  une surface R(θ, φ).
- **L'atome** : l'électron est tenu par le noyau, au centre ; sa description naturelle est en
  sphériques (fiches suivantes).

## À retenir

- Polaires : (r, θ), avec x = r cos θ et y = r sin θ.
- Sphériques : (r, θ, φ), θ depuis le pôle Nord, φ autour de l'axe.
- r(θ) = … dessine une courbe ; R(θ, φ) = … une surface autour du centre.
- Sur une sphère, chaque direction compte avec le poids sin θ ; l'aire de la sphère vaut 4π.

## Les pièges classiques

**Les degrés.** θ est en radians : un demi-tour vaut π, pas 180.

**Le θ des sphériques n'est pas celui des polaires.** En polaires, θ part de l'axe horizontal ;
en sphériques, θ part du pôle Nord (vertical), et c'est φ qui tourne à l'horizontale.

**Oublier le sin θ.** Une moyenne ou une intégrale sur une sphère sans sin θ donne trop de poids
aux pôles.
