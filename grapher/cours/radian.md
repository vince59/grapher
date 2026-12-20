---
titre: Le radian
theme: Trigonométrie
mots: pi, π
resume: mesurer un angle par la longueur d'arc qu'il découpe sur un cercle de rayon 1 ; un tour = 2π
voir: cercle-trigonometrique, trigonometrie
ordre: 4
---

# Le radian

## L'idée en une phrase

Un radian mesure un angle **par la longueur de l'arc** qu'il découpe sur un cercle de rayon 1.
Un tour complet vaut donc **2π radians** (la circonférence d'un cercle de rayon 1), soit 360°.

## Dans la vie de tous les jours

### La part de pizza

Coupez une part de pizza dont **la croûte est aussi longue que le rayon**. Son angle vaut
exactement **1 radian**, environ 57°. Une part d'angle 2 radians a une croûte de deux rayons,
et ainsi de suite : longueur de croûte = rayon × angle en radians. C'est toute l'idée : le
radian relie directement l'angle et la longueur parcourue.

Sur une pizza de 15 cm de rayon, combien de parts « de 1 radian » peut-on couper ? Un tour
fait 2π ≈ 6,28 radians : **6 parts**, plus un petit reste.

![À gauche, une part de pizza dont la croûte est aussi longue que le rayon : son angle vaut 1 radian. À droite, la pizza entière contient 6 parts de 1 radian et un petit reste de 0,28 radian](images/radian.png)

```grapher
affiche("1 radian = ", format(180 / π {décimales: 2}), "°")
affiche("un tour complet = ", 2π, " radians")
affiche("croûte d'une part de 1 radian (rayon 15 cm) : ", 15 * 1, " cm")
affiche("parts de 1 radian dans une pizza : ", format(2π {décimales: 2}))
```

### La roue de vélo

Une roue de vélo de 35 cm de rayon qui tourne d'un angle x (en radians) fait avancer le vélo
de 35 x cm. En degrés, il faudrait écrire `35 × x × π / 180` : les radians évitent ce π / 180
qui traîne partout. C'est pour cette raison que les mathématiques, et les fonctions sin, cos
et tan, utilisent les radians.

```grapher
avance(x) = 35 x          # x : angle de la roue en radians, résultat en cm
affiche("un tour de roue : ", format(avance(2π) {décimales: 1}), " cm")
trace(avance {couleur: vert, légende: "distance (cm) selon l'angle de la roue (rad)"})
```

## Convertir

| | degrés | radians |
|---|---|---|
| tour complet | 360° | 2π |
| demi-tour | 180° | π |
| angle droit | 90° | π/2 |
| | 60° | π/3 |
| | 45° | π/4 |
| | 30° | π/6 |

- degrés → radians : multiplier par `π / 180` ;
- radians → degrés : multiplier par `180 / π`.

```grapher
rad(x) = x * π / 180       # degrés -> radians
deg(x) = x * 180 / π       # radians -> degrés
affiche("90° = ", rad(90), " rad")
affiche("π/3 rad = ", deg(π/3), "°")
affiche("sin(30°) = ", sin(rad(30)))
```

## À retenir

- 1 radian ≈ 57,3° : l'angle dont l'arc est aussi long que le rayon.
- Un tour = **2π** rad, un demi-tour = **π** rad, un angle droit = **π/2** rad.
- Longueur d'arc = rayon × angle en radians.
- sin, cos et tan attendent des radians.

## Le piège classique

**Écrire `sin(30)` en pensant à 30°.** Grapher calcule alors le sinus de 30 radians, c'est-à-dire
près de 5 tours de cercle, et le résultat n'a rien à voir avec 1/2.

```grapher
affiche("sin(30), en radians : ", sin(30))
affiche("sin(30°) : ", sin(30 * π / 180))
```
