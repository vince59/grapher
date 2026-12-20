---
titre: Les bases de numération
theme: Nombres
mots: en_base, depuis_base
resume: compter par paquets de 10 (base 10), de 2 (binaire) ou de 16 (hexadécimal) : le même nombre, écrit autrement
voir: conversions, factorielle
ordre: 28
---

# Les bases de numération

## L'idée en une phrase

**En base 10, on range les unités par paquets de 10 ; en base 2, par paquets de 2. Chaque
chiffre dit combien de paquets de chaque taille il y a : c'est le même nombre, écrit
autrement.**

## Les paquets de 10, qu'on utilise sans y penser

Dans 255, chaque chiffre compte des paquets de taille différente, et chaque paquet est **10
fois plus gros** que le précédent :

| centaines (10 × 10) | dizaines (10) | unités (1) |
|---|---|---|
| 2 | 5 | 5 |

255 = 2 × 100 + 5 × 10 + 5 × 1. Avec 10 chiffres (0 à 9), on peut tout écrire : dès qu'on
atteint 10 dans une colonne, on forme un paquet de la colonne suivante.

## Les paquets de 2 : le binaire

En **base 2**, on n'a que deux chiffres, 0 et 1, et chaque paquet est **2 fois plus gros** que
le précédent : 1, 2, 4, 8, 16, 32… Pour écrire 13, on cherche les paquets qui le composent :
13 = 8 + 4 + 1.

| paquets de 8 | de 4 | de 2 | de 1 |
|---|---|---|---|
| 1 | 1 | 0 | 1 |

Donc 13 s'écrit **1101** en binaire. Dans Grapher : `en_base(13, 2)`. Et pour revenir en base
10 : `depuis_base("1101", 2)`, qui vaut 13.

**Attention : « 10 » ne veut pas toujours dire dix.** En binaire, « 10 » signifie un paquet de
2 et zéro unité : c'est **deux**. En base 3, c'est trois. On précise donc toujours la base.

```grapher
affiche("13 en binaire : ", en_base(13, 2))
affiche("1101 en base 10 : ", depuis_base("1101", 2))
affiche("« 10 » vaut", depuis_base("10", 2), "en base 2 et", depuis_base("10", 3), "en base 3")
affiche("10 en base 3 : ", en_base(10, 3), " (1 paquet de 9, 0 de 3, 1 unité)")
```

## Dans la vie de tous les jours

### L'ordinateur ne connaît que 0 et 1

Dans un ordinateur, chaque information est stockée dans des milliards de minuscules
interrupteurs : éteint (0) ou allumé (1). Tout y est écrit en binaire. Un **octet**, c'est 8
chiffres binaires : de 00000000 à 11111111, soit 2^8 = 256 valeurs, de 0 à 255.

### Compter jusqu'à 1 023 sur ses doigts

Avec les doigts levés (1) ou baissés (0), on compte normalement jusqu'à 10. En binaire, chaque
doigt vaut le double du précédent (1, 2, 4, 8… 512) : dix doigts comptent jusqu'à
1111111111 en binaire, soit **1 023** !

### Les couleurs en hexadécimal

Sur un écran, une couleur mélange du rouge, du vert et du bleu, chacun de 0 à 255. On l'écrit
souvent en **base 16** (hexadécimal), avec les chiffres 0 à 9 puis A = 10 … F = 15 : deux
chiffres suffisent pour aller jusqu'à 255 (FF). L'orange **#FF8000**, c'est FF de rouge (255),
80 de vert (128) et 00 de bleu.

```grapher
affiche("un octet va de 0 à", depuis_base("11111111", 2), ": soit", 2^8, "valeurs")
affiche("dix doigts en binaire : ", depuis_base("1111111111", 2))
affiche("orange #FF8000 : rouge", depuis_base("FF", 16), "; vert", depuis_base("80", 16), "; bleu", depuis_base("00", 16))
affiche("255 en hexadécimal : ", en_base(255, 16), " ; 0xFF vaut ", 0xFF)
```

## Les nombres à virgule

Après la virgule, les paquets deviennent des **parts** : en base 10, des dixièmes, des
centièmes… En base 2, des moitiés, des quarts, des huitièmes… Ainsi 0,5 (une moitié) s'écrit
**0,1** en binaire, et 0,75 = une moitié + un quart s'écrit **0,11**.

Mais **0,1 (un dixième) ne tombe jamais juste en binaire** : on ne peut pas le former avec des
moitiés, des quarts, des huitièmes… Son écriture **0,000110011001…** continue à l'infini, comme
1/3 = 0,333… en base 10. Un ordinateur doit la couper quelque part : c'est pourquoi il trouve
0,1 + 0,2 = 0,30000000000000004.

À l'inverse, 1/3 tombe juste en base 3 : un tiers, c'est **0,1**.

```grapher
affiche("0,5 en binaire : ", en_base(0.5, 2))
affiche("0,75 en binaire : ", en_base(0.75, 2))
affiche("0,1 en binaire : ", en_base(0.1, 2))
affiche("1/3 en base 10 : ", en_base(1/3, 10), " mais en base 3 : ", en_base(1/3, 3))
```

## Convertir à la main

Pour écrire un nombre en base 2, on le **divise par 2** encore et encore, en notant les
restes ; on lit ensuite les restes **de bas en haut**. Pour 13 :

- 13 ÷ 2 = 6, reste **1**
- 6 ÷ 2 = 3, reste **0**
- 3 ÷ 2 = 1, reste **1**
- 1 ÷ 2 = 0, reste **1**

De bas en haut : **1101**. Chaque reste dit s'il reste une unité qui ne rentre pas dans un
paquet de 2. La même méthode marche dans n'importe quelle base : on divise par 3 pour la base
3, par 16 pour l'hexadécimal.

## À retenir

- Une base, c'est la taille des paquets : 10 en base 10, 2 en binaire, 16 en hexadécimal.
- `en_base(nombre, base)` écrit le nombre dans la base (dans `affiche`) ;
  `depuis_base("chiffres", base)` fait l'inverse et donne un nombre utilisable partout.
- Au-delà de 9, les chiffres sont des lettres : A = 10, B = 11… F = 15 en hexadécimal.
- Un décimal peut tomber juste dans une base et pas dans une autre : 0,1 en base 2, 1/3 en
  base 10. Les « … » signalent une écriture qui ne s'arrête jamais.

## Le piège classique

**Lire un nombre sans connaître sa base.** « 101 » vaut cent un en base 10, mais cinq en
binaire et dix en base 3. Et `en_base(…)` donne une **écriture**, pas un nombre : pour
calculer avec, on repasse par `depuis_base(…)`.

```grapher
affiche("« 101 » vaut", depuis_base("101", 10), "en base 10 ;", depuis_base("101", 2), "en base 2 ;", depuis_base("101", 3), "en base 3")
```
