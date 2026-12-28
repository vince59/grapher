---
titre: Racine, valeur absolue et arrondis
theme: Fonctions
mots: racine, sqrt, abs, plancher, floor, plafond, ceil
resume: la racine carrée (le côté d'un carré), les racines vues comme des puissances 1/2, 1/3…, la valeur absolue (un écart sans signe), les arrondis (compter par paquets entiers)
voir: fonction, exponentielle
ordre: 3
---

# Racine, valeur absolue et arrondis

## La racine carrée : racine

### L'idée

La racine carrée d'un nombre répond à la question : **quel nombre, multiplié par lui-même,
donne celui-ci ?** `racine(25) = 5`, car 5 × 5 = 25. C'est **le côté d'un carré** dont on connaît
l'aire.

On peut aussi écrire `sqrt(25)`, de l'anglais *square root* : c'est la même fonction.

### Dans la vie de tous les jours

- **Le carrelage** : une pièce carrée de 25 m² mesure 5 m de côté.
- **La diagonale d'un écran** : un écran de 120 cm de large et 68 cm de haut a une diagonale de
  `racine(120^2 + 68^2)`, soit environ 138 cm, c'est-à-dire 54 pouces. C'est le théorème de
  Pythagore : la racine sert à chaque fois qu'on calcule une distance.
- **La pierre dans le puits** : une pierre lâchée tombe de h mètres en `racine(2h / 9.81)`
  secondes. Pour un puits 4 fois plus profond, la chute ne dure que 2 fois plus longtemps.

```grapher
affiche("côté d'une pièce de 25 m² : ", racine(25), " m")
affiche("diagonale de l'écran : ", format(racine(120^2 + 68^2) {décimales: 1}), " cm")
chute(x) = racine(2x / 9.81)        # durée de chute (s) pour une hauteur x (m)
affiche("puits de 20 m : ", format(chute(20) {décimales: 2}), " s")
affiche("puits de 80 m : ", format(chute(80) {décimales: 2}), " s")
trace(chute {couleur: bleu, légende: "durée de chute (s) selon la hauteur (m)"})
```

### Le piège

**`racine(a + b)` n'est pas `racine(a) + racine(b)`.** La diagonale de l'écran n'est pas 120 + 68 cm !
Et la racine d'un nombre négatif n'existe pas parmi les nombres réels : aucun nombre multiplié
par lui-même ne donne -4. Grapher laisse alors la courbe vide.

**`racine` n'est pas `racines`.** Avec un « s », `racines(x^2 - 9, x)` donne les nombres où un
polynôme vaut 0 (voir la fiche sur les polynômes) : ici −3 et 3. Sans « s », `racine(9)` est la
racine carrée : 3.

## Une racine est une puissance

### L'idée

**Une racine carrée est une demi-puissance : il en faut deux, multipliées, pour retrouver le
nombre entier.** On l'écrit `x^(1/2)`.

Pourquoi 1/2 ? Quand on multiplie des puissances d'un même nombre, les exposants s'ajoutent :

- 9² × 9³ = (9 × 9) × (9 × 9 × 9) = 9⁵, car 2 + 3 = 5 ;
- de même, 9^(1/2) × 9^(1/2) = 9^(1/2 + 1/2) = 9¹ = 9.

Le nombre qui, multiplié par lui-même, donne 9, c'est la racine carrée de 9. Donc
`9^(1/2) = racine(9) = 3`.

### Racine cubique, racine n-ième

**La racine cubique est le côté d'un cube dont on connaît le volume.** Une cuve cubique de 8 m³
mesure 2 m de côté, car 2 × 2 × 2 = 8. Il faut trois facteurs égaux : c'est la puissance 1/3.

En mathématiques, on écrit un petit chiffre dans le creux du signe √ :

- **³√8** = 8^(1/3) = 2 : la racine cubique ;
- **⁴√16** = 16^(1/4) = 2 : la racine quatrième, car 2 × 2 × 2 × 2 = 16 ;
- **ⁿ√x** = x^(1/n) : la racine n-ième, le nombre qu'il faut multiplier n fois pour obtenir x.

Pour la racine carrée, on n'écrit pas le 2 : √9.

Dans Grapher, ce petit chiffre est le second nombre de `racine` : `racine(8, 3)` s'affiche avec
le signe ³√ et vaut 2.

Et 2/3 ? C'est 1/3, deux fois : 27^(2/3) = (³√27)² = 3² = 9. Le bas de la fraction dit quelle
racine prendre, le haut dit à quelle puissance l'élever.

```grapher
affiche("9^(1/2) = ", 9^(1/2), " et racine(9) = ", racine(9))
affiche("côté d'une cuve de 8 m³ : ", 8^(1/3), " m")
affiche("la même, avec racine : ", racine(8, 3), " m")
affiche("racine quatrième de 16 : ", racine(16, 4))
affiche("27^(2/3) = ", 27^(2/3))
```

### Le dessin : un reflet dans un miroir

Le carré et la racine carrée font le chemin inverse l'un de l'autre : 3 donne 9, et 9 redonne 3.
Sur le dessin, on échange donc x et y : **chaque courbe est le reflet de l'autre dans la droite
y = x**.

```grapher
carré(x) = x^2
demi(x) = x^(1/2)
miroir(t) = [t, t]
trace(carré {couleur: bleu, intervalle: 0 à 2, légende: "x² : le carré"})
trace(demi {couleur: rouge, intervalle: 0 à 4, légende: "x^(1/2) : la racine carrée"})
trace(miroir {couleur: gris, style: tirets, début: 0, fin: 4, légende: "y = x : le miroir"})
```

### Les pièges

**Oublier les parenthèses autour de la fraction.** `9^1/2` se lit (9¹)/2 = 4,5. Il faut écrire
`9^(1/2)`.

**Attendre −2 pour `(-8)^(1/3)`.** On a bien (−2)³ = −8, mais Grapher répond 1 + √3 i. Parmi les
nombres complexes, trois nombres différents ont −8 pour cube, et `^` en choisit un qui n'est pas
le réel. Pour obtenir −2, écrivez `racine(-8, 3)` : quand n est impair, `racine` donne toujours le
nombre réel.

```grapher
affiche("9^1/2 = ", 9^1/2, " mais 9^(1/2) = ", 9^(1/2))
affiche("(-8)^(1/3) = ", (-8)^(1/3))
affiche("racine(-8, 3) = ", racine(-8, 3))
affiche("(1 + racine(3) i)^3 = ", developpe((1 + racine(3) i)^3))
```

La différence se voit sur la courbe : `racine(x, 3)` existe aussi à gauche de 0, `x^(1/3)` non.

```grapher
cubique(x) = racine(x, 3)
puissance(x) = x^(1/3)
trace(cubique {couleur: bleu, épaisseur: 5})
trace(puissance {couleur: orange})
```

## La valeur absolue : abs

### L'idée

La valeur absolue **efface le signe** : `abs(-7) = 7` et `abs(7) = 7`. Elle mesure un **écart**,
une **distance**, sans dire dans quel sens.

### Dans la vie de tous les jours

- **L'écart au thermostat** : le chauffage est réglé sur 20 °C. Qu'il fasse 17 ou 23 °C, l'écart
  est de 3 °C : `abs(17 - 20) = abs(23 - 20) = 3`.
- **La distance entre deux bornes** sur l'autoroute : entre la borne 120 et la borne 85, il y a
  `abs(85 - 120) = 35` km, dans quelque sens qu'on roule.

```grapher
écart(x) = abs(x - 20)               # écart (°C) entre la température x et 20 °C
affiche("à 17 °C : ", écart(17), " ; à 23 °C : ", écart(23))
affiche("entre les bornes 120 et 85 : ", abs(85 - 120), " km")
trace(écart {couleur: rouge, légende: "écart à 20 °C : un V"})
```

La courbe de la valeur absolue a la forme d'un **V** : elle descend jusqu'à 0, là où l'écart est
nul, puis remonte.

## Les arrondis : plancher et plafond

### L'idée

- `plancher` arrondit **vers le bas** : `plancher(3.7) = 3`. C'est la partie entière.
- `plafond` arrondit **vers le haut** : `plafond(3.2) = 4`.

On peut aussi écrire `floor` et `ceil`, les mêmes mots en anglais (*ceiling* pour le second).

On s'en sert dès qu'on compte **par paquets entiers** : on ne peut pas louer 2,6 bus.

### Dans la vie de tous les jours

- **L'âge** : on a 37 ans jusqu'à la veille de ses 38 ans, même à 37,9 ans. C'est un `plancher`.
- **Les bus de la sortie scolaire** : 130 élèves, 50 places par bus. 130 / 50 = 2,6, il faut donc
  `plafond(2.6) = 3` bus. Arrondir vers le bas laisserait 30 élèves sur le trottoir.
- **Le parking** : 2 € par heure **entamée**. Pour 2 h 10, on paie 3 heures : `plafond`. La courbe du
  prix est un **escalier**.

```grapher
affiche("âge à 37,9 ans : ", plancher(37.9), " ans")
affiche("bus pour 130 élèves : ", plafond(130 / 50))
parking(x) = 2 plafond(x)           # prix (€) pour x heures, chaque heure entamée est due
affiche("2 h 10 de parking : ", parking(2 + 10/60), " €")
trace(parking {couleur: violet, légende: "prix du parking : un escalier"})
```

## À retenir

- `racine(x)` : le nombre qui, multiplié par lui-même, donne x. Seulement pour x ≥ 0.
- Une racine est une puissance : √x = `x^(1/2)`, ³√x = `x^(1/3)`, ⁿ√x = `x^(1/n)`, ou `racine(x, n)`.
- `abs(x)` : x sans son signe ; `abs(a - b)` est la distance entre a et b.
- `plancher` arrondit vers le bas, `plafond` vers le haut ; leurs courbes sont des escaliers.

## Le piège classique

**Arrondir dans le mauvais sens.** Pour savoir combien de bus, de boîtes ou de pots de peinture
acheter, il faut arrondir **vers le haut** (`plafond`) : arrondir au plus proche ou vers le bas en
laisse toujours un peu de côté.
