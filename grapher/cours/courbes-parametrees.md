---
titre: Les courbes paramétrées
theme: Fonctions
mots:
resume: suivre un point qui se déplace : à chaque instant t, sa position (x, y)
voir: fonction, cercle-trigonometrique, derivee
ordre: 7
---

# Les courbes paramétrées

## L'idée en une phrase

Au lieu de donner une hauteur pour chaque x, on **suit un point qui se déplace** : à chaque
instant t, on donne sa position, **x et y à la fois**. La courbe est le chemin qu'il laisse
derrière lui.

`c(t) = [x(t), y(t)]`

## Dans la vie de tous les jours

### Le GPS

Pendant une randonnée, un GPS enregistre votre position toutes les secondes : à l'instant t,
vous étiez en (x, y). La trace sur la carte est une courbe paramétrée. Elle peut faire des
boucles, revenir en arrière, se croiser : impossible avec une courbe `y = f(x)`, qui ne donne
qu'une seule hauteur pour chaque x.

### La balle lancée

Une balle lancée vers l'avant à 5 m/s et vers le haut à 10 m/s avance de **5t** mètres en
t secondes, et sa hauteur vaut **10t - 4,9t²** (la pesanteur la ramène vers le sol). Les deux
coordonnées dépendent du **même temps t**. Regardez le point mobile : il ralentit en montant,
semble flotter au sommet, puis accélère en redescendant.

```grapher
# Balle lancée : x et y en mètres, t en secondes
balle(t) = [5t, 10t - 4.9 t^2]
affiche("elle retombe après ", format(10 / 4.9 {décimales: 2}), " s, à ", format(5 * 10 / 4.9 {décimales: 1}), " m")
trace(balle {début: 0, fin: 10 / 4.9, mobile: oui, couleur: orange, légende: "trajectoire de la balle"})
```

### La gommette sur le pneu du vélo

Collez une gommette **sur le pneu**, à l'endroit qui touche le sol, puis poussez le vélo. Restez
immobile sur le trottoir et regardez la roue de côté : la gommette part du sol, monte en
avançant, passe tout en haut de la roue, redescend et retouche le sol un tour plus loin. Elle ne
décrit pas un cercle, car la roue avance pendant qu'elle tourne : elle trace une suite
d'**arches** posées sur le sol, la **cycloïde**. (Assis sur le vélo, qui avance avec la roue, on
verrait au contraire la gommette tourner en rond.)

Pour une roue de rayon 1, t étant l'angle dont la roue a tourné :

`gommette(t) = [t - sin(t), 1 - cos(t)]`

- `[t, 1]` : le **centre de la roue**. Elle roule sans glisser, donc quand elle a tourné de t,
  elle a avancé de t (la longueur de pneu qui a touché le sol) ;
- `[- sin(t), - cos(t)]` : la gommette **tourne autour du centre**, en partant d'en bas ;
- la position de la gommette est la somme des deux.

Au moment où la gommette touche le sol, elle est **immobile** pendant un instant : c'est le
point d'appui de la roue. Le point mobile le montre : il s'arrête en bas de chaque arche, et
file en haut, **deux fois plus vite que le vélo** (le centre avance, et la gommette tourne
vers l'avant en plus).

### La valve, elle, ne touche jamais le sol

La valve n'est pas au bord : elle sort de la **jante**, un peu à l'intérieur du pneu, disons
aux 85 % du rayon. Même calcul, avec un cercle plus petit autour du centre :

`valve(t) = [t - 0.85 sin(t), 1 - 0.85 cos(t)]`

Le centre avance pareil (c'est toute la roue qui roule), mais la valve tourne moins loin du
centre. Ses arches ne descendent donc pas jusqu'au sol (elle reste à 0,15 au-dessus) et
s'arrondissent en bas. Et elle ne s'arrête **jamais** : en bas, elle recule un peu par
rapport au centre, mais le centre avance plus vite. Comparez les deux points mobiles.

```grapher
gommette(t) = [t - sin(t), 1 - cos(t)]
valve(t) = [t - 0.85 sin(t), 1 - 0.85 cos(t)]
format {décimales: 2}
affiche("vitesse de la gommette en bas : ", norme(gommette'(0)), " ; en haut : ", norme(gommette'(π)))
affiche("vitesse de la valve en bas : ", norme(valve'(0)), " ; en haut : ", norme(valve'(π)))
trace(gommette {début: 0, fin: 4π, mobile: oui, couleur: violet, légende: "la gommette sur le pneu"})
trace(valve {début: 0, fin: 4π, mobile: oui, couleur: vert, légende: "la valve sur la jante"})
```

### Le pendule de sable

Un pendule qui laisse couler du sable en se balançant dans deux directions à des rythmes
différents dessine des figures appelées **courbes de Lissajous**. On les voit aussi sur l'écran
d'un oscilloscope, quand on compare deux sons.

```grapher
sable(t) = [sin(3t), sin(2t)]       # 3 allers-retours d'un côté pour 2 de l'autre
trace(sable {couleur: marron, mobile: oui, légende: "courbe de Lissajous"})
```

## La vitesse du point : dériver une courbe paramétrée

### Le principe : on dérive chaque coordonnée

Le point a deux coordonnées qui changent avec le temps. On regarde **à quelle vitesse change
chacune**, séparément : c'est la dérivée de x(t), puis la dérivée de y(t).

`c(t) = [x(t), y(t)]` donne `c'(t) = [x'(t), y'(t)]`

Le résultat n'est plus une position : c'est un **vecteur**, une flèche, **la vitesse du point**.

- Sa **direction** est celle où le point s'en va : la flèche est **tangente** à la courbe, elle
  la frôle sans la couper.
- Sa **longueur** (sa norme, `norme(c'(t))`) est la vitesse au sens du compteur : combien de
  chemin le point parcourt par unité de temps.

Pour la balle, on dérive chaque coordonnée comme une fonction ordinaire de t :

- `5t` donne `5` : elle avance toujours à 5 m/s vers l'avant ;
- `10t - 4.9 t^2` donne `10 - 9.8 t` : sa vitesse verticale diminue de 9,8 m/s chaque
  seconde (c'est la pesanteur), s'annule au sommet, puis devient négative quand elle retombe.

`balle'(t) = [5, 10 - 9.8 t]`

### La voir : la flèche vitesse

`vitesse: oui` accroche la flèche `c'(t)` au point mobile. Elle va là où serait le point **une
unité de temps plus tard s'il continuait tout droit**, à la même vitesse. Un nombre à la place
de `oui` change l'échelle de la flèche : `vitesse: 0.3` la rend trois fois plus courte (utile
quand elle sort de l'écran).

Regardez la balle : la flèche penche vers le haut au départ, devient **horizontale au sommet**
(la vitesse verticale est nulle) et plonge vers le bas en retombant. Sa longueur est la plus
petite au sommet : la balle y est la plus lente.

```grapher
balle(t) = [5t, 10t - 4.9 t^2]
affiche("vitesse au départ : ", balle'(0))
affiche("vitesse au sommet (t = 1,02 s) : ", format(balle'(10 / 9.8) {décimales: 2}))
affiche("norme de la vitesse au départ : ", format(norme(balle'(0)) {décimales: 2}), " m/s")
trace(balle {début: 0, fin: 10 / 4.9, vitesse: 0.3, couleur: orange, légende: "la balle"})
```

### Sur le cercle

`c(t) = [cos(t), sin(t)]` donne `c'(t) = [-sin(t), cos(t)]`. Cette flèche est toujours
**perpendiculaire au rayon** et toujours de **longueur 1** : le point tourne à vitesse
constante, mais sa direction change sans arrêt. Une voiture dans un rond-point à vitesse
constante tourne quand même son volant : la vitesse est la même, la direction non.

```grapher
c(t) = [2cos(t), 2sin(t)]
trace(c {vitesse: oui, couleur: bleu, légende: "le point qui tourne"})
format {décimales: 2}
affiche("longueur de la flèche : ", norme(c'(1)), " ; plus tard : ", norme(c'(2)), " : toujours la même")
```

### Le lien avec la pente

Pour une courbe `y = f(x)`, la dérivée est la **pente**. Pour une courbe paramétrée, la pente
au point se lit sur la flèche : elle monte de y'(t) quand elle avance de x'(t), donc

`pente = y'(t) / x'(t)`

Pour la balle au départ : 10 / 5 = 2. Au sommet : 0 / 5 = 0, la tangente est horizontale.

```grapher
balle(t) = [5t, 10t - 4.9 t^2]
depart = balle'(0)              # [x', y'] au départ
sommet = balle'(10 / 9.8)
format {décimales: 2}
affiche("pente au départ : ", depart[2] / depart[1])
affiche("pente au sommet : ", sommet[2] / sommet[1], " : la tangente est horizontale")
```

## À retenir

- `c(t) = [x, y]` : un point dont les deux coordonnées dépendent de t.
- La courbe est son chemin ; elle peut boucler, se croiser, revenir en arrière.
- `début` et `fin` disent quelle partie du chemin tracer ; `mobile: oui` montre le point qui avance.
- La dérivée se calcule **coordonnée par coordonnée** : `c'(t) = [x'(t), y'(t)]`.
- C'est le **vecteur vitesse** : tangent à la courbe, sa longueur est la vitesse du point.
- `vitesse: oui` le dessine, accroché au point mobile.

## Le piège classique

**Croire que la courbe montre la vitesse.** Le même chemin peut être parcouru lentement ou vite :
`[cos(t), sin(t)]` et `[cos(2t), sin(2t)]` dessinent le même cercle, mais le second point fait
deux tours dans le même temps. Seul le point mobile le révèle.

```grapher
lent(t) = [cos(t), sin(t)]
rapide(t) = [1.3 cos(2t), 1.3 sin(2t)]
trace(lent {mobile: oui, couleur: bleu, légende: "un tour"})
trace(rapide {mobile: oui, couleur: rouge, légende: "deux tours dans le même temps"})
```
