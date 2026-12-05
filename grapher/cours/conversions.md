---
titre: Les conversions d'unités
theme: Mesures
mots: convertir, tableau
resume: passer des km aux m, des L aux mL : décaler la virgule dans le tableau de conversion
voir: fonction
ordre: 15
---

# Les conversions d'unités

## L'idée en une phrase

Une même grandeur peut s'écrire dans plusieurs unités : 3,5 km et 3 500 m sont **la même
distance**. Convertir, c'est **changer d'unité sans changer la grandeur** : le nombre change,
la chose mesurée reste la même.

## Pourquoi c'est simple : tout va de 10 en 10

Les préfixes disent par combien multiplier l'unité de base (le mètre, le litre, le gramme) :

| préfixe | kilo (k) | hecto (h) | déca (da) | — | déci (d) | centi (c) | milli (m) |
|---|---|---|---|---|---|---|---|
| vaut | 1 000 | 100 | 10 | 1 | 1/10 | 1/100 | 1/1 000 |
| longueur | km | hm | dam | m | dm | cm | mm |
| contenance | kL | hL | daL | L | dL | cL | mL |
| masse | kg | hg | dag | g | dg | cg | mg |

Passer d'une colonne à sa voisine, c'est multiplier ou diviser par 10 : **la virgule se décale
d'un rang**. C'est ce que montre le tableau de conversion de l'école.

```grapher
affiche(tableau(3.5, km))
affiche(tableau(1.25, L))
affiche(tableau(3.2, kg))
```

Lisez la dernière ligne de chaque résultat : la même valeur, unité par unité. Dans le tableau,
les chiffres ne bougent pas : seule la virgule change de place selon l'unité choisie.

## Dans la vie de tous les jours

### La recette

La recette demande 25 cL de lait, mais le verre doseur est gradué en mL. Le c (centi) et le m
(milli) sont voisins dans le tableau : 25 cL = 250 mL. Et pour la bouteille d'1,5 L, combien de
recettes ?

```grapher
format {milliers: oui}       # 3 500 et 0,25 plutôt que 3500 et 0.25
affiche("25 cL = ", convertir(25, cL, mL), " mL")
affiche("une bouteille de 1,5 L = ", convertir(1.5, L, cL), " cL, soit ", convertir(1.5, L, cL) / 25, " recettes")
```

### La randonnée

Le panneau indique 4,2 km jusqu'au refuge, et vous faites des pas de 70 cm. Pour compter les pas,
il faut **la même unité des deux côtés** : on met tout en cm.

```grapher
format {milliers: oui}       # 3 500 et 0,25 plutôt que 3500 et 0.25
distance = convertir(4.2, km, cm)
affiche("4,2 km = ", distance, " cm")
affiche("nombre de pas : ", format(distance / 70 {décimales: 0, milliers: oui}))
```

### Le terrain et le jardin

Un terrain de 15 m sur 40 m a une aire de 600 m². Le notaire parle en **ares** (a) et le
paysan en **hectares** (ha) : 1 a = 100 m² (un carré de 10 m de côté), 1 ha = 10 000 m² (un
carré de 100 m de côté, à peu près un terrain de football).

```grapher
format {milliers: oui}       # 3 500 et 0,25 plutôt que 3500 et 0.25
aire = 15 * 40
affiche("aire : ", aire, " m² = ", convertir(aire, m2, a), " a = ", convertir(aire, m2, ha), " ha")
affiche(tableau(600, m2))
```

## Le piège des aires et des volumes

Pour les aires, **chaque colonne du tableau a deux chiffres** : 1 m² = 100 dm², pas 10. Un carré
de 1 m de côté contient 10 rangées de 10 carrés de 1 dm : 10 × 10 = 100.

Pour les volumes, **trois chiffres par colonne** : 1 m³ = 1 000 dm³. Un cube de 1 m de côté
contient 10 × 10 × 10 = 1 000 petits cubes de 1 dm.

```grapher
format {milliers: oui}       # 3 500 et 0,25 plutôt que 3500 et 0.25
affiche("1 m = ", convertir(1, m, dm), " dm")
affiche("1 m² = ", convertir(1, m2, dm2), " dm²")
affiche("1 m³ = ", convertir(1, m3, dm3), " dm³")
affiche(tableau(2.5, m2))
```

## Le pont entre volumes et contenances

Un litre, c'est **le volume d'un cube de 1 dm de côté** : **1 L = 1 dm³**, et donc
**1 mL = 1 cm³** (le petit cube de 1 cm de côté). C'est ce qui permet de passer de la taille
d'un récipient à ce qu'il contient.

Un aquarium de 80 cm × 30 cm × 40 cm : son volume en cm³ est le nombre de mL qu'il contient.

```grapher
format {milliers: oui}       # 3 500 et 0,25 plutôt que 3500 et 0.25
volume = 80 * 30 * 40
affiche("volume : ", format(volume {milliers: oui}), " cm³ = ", convertir(volume, cm3, L), " L")
affiche("une piscine de 50 m³ contient ", format(convertir(50, m3, L) {milliers: oui}), " L")
```

## À retenir

- Convertir change le nombre, pas la grandeur : `convertir(3.5, km, m)` donne 3 500.
- Longueurs, contenances, masses : un rang de tableau = ×10.
- Aires : un rang = ×100 (deux chiffres par colonne) ; volumes : un rang = ×1 000.
- 1 L = 1 dm³ ; 1 mL = 1 cm³ ; 1 m³ = 1 000 L.
- Avant de calculer avec deux mesures, mettez-les **dans la même unité**.

## Le piège classique

**Croire que 1 m³ = 100 L.** Un mètre cube, c'est un cube de 1 m de côté : 10 dm de long,
10 dm de large, 10 dm de haut, soit 1 000 dm³, donc **1 000 litres**. Une baignoire pleine
contient environ 200 L : un mètre cube, c'est cinq baignoires.

```grapher
format {milliers: oui}       # 3 500 et 0,25 plutôt que 3500 et 0.25
affiche("1 m³ = ", convertir(1, m3, L), " L")
affiche("une baignoire de 200 L = ", convertir(200, L, m3), " m³")
```
