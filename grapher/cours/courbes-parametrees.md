---
titre: Les courbes paramétrées
theme: Fonctions
mots:
resume: suivre un point qui se déplace : à chaque instant t, sa position (x, y)
voir: fonction, cercle-trigonometrique, derivee
ordre: 6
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

### La valve de la roue de vélo

Collez une gommette sur le bord d'une roue de vélo et faites-la rouler. La gommette ne décrit
pas un cercle : elle trace une suite d'arches, la **cycloïde**. Pour une roue de rayon 1 :

`valve(t) = [t - sin(t), 1 - cos(t)]`

- `t` : la roue avance de t (elle roule sans glisser) ;
- `- sin(t)` et `- cos(t)` : la gommette tourne autour du centre de la roue.

Au moment où la gommette touche le sol, elle est **immobile** pendant un instant : c'est le
point d'appui de la roue. Le point mobile le montre : il s'arrête presque en bas de chaque arche,
et file à toute vitesse en haut.

```grapher
valve(t) = [t - sin(t), 1 - cos(t)]
trace(valve {début: 0, fin: 4π, mobile: oui, couleur: violet, légende: "la valve d'une roue qui roule"})
```

### Le pendule de sable

Un pendule qui laisse couler du sable en se balançant dans deux directions à des rythmes
différents dessine des figures appelées **courbes de Lissajous**. On les voit aussi sur l'écran
d'un oscilloscope, quand on compare deux sons.

```grapher
sable(t) = [sin(3t), sin(2t)]       # 3 allers-retours d'un côté pour 2 de l'autre
trace(sable {couleur: marron, mobile: oui, légende: "courbe de Lissajous"})
```

## La vitesse du point

La dérivée `c'(t)` d'une courbe paramétrée est un vecteur : **la vitesse du point**, avec sa
direction et son intensité. Pour la balle, `balle'(t) = [5, 10 - 9.8 t]` : elle avance toujours
à 5 m/s, et sa vitesse verticale diminue de 9,8 m/s chaque seconde (c'est la pesanteur).

```grapher
balle(t) = [5t, 10t - 4.9 t^2]
affiche("vitesse au départ : ", balle'(0))
affiche("vitesse au sommet (t = 1,02 s) : ", format(balle'(10 / 9.8) {décimales: 2}))
affiche("norme de la vitesse au départ : ", format(norme(balle'(0)) {décimales: 2}), " m/s")
```

## À retenir

- `c(t) = [x, y]` : un point dont les deux coordonnées dépendent de t.
- La courbe est son chemin ; elle peut boucler, se croiser, revenir en arrière.
- `début` et `fin` disent quelle partie du chemin tracer ; `mobile: oui` montre le point qui avance.
- La dérivée `c'(t)` est le vecteur vitesse du point.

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
