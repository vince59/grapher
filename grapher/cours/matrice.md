---
titre: Les matrices
theme: Matrices
mots: transpose, identite, norme
resume: un tableau de nombres rangés en lignes et en colonnes, qu'on peut additionner et multiplier
voir: produit-matriciel, determinant, inverse
ordre: 11
---

# Les matrices

## L'idée en une phrase

Une matrice est **un tableau de nombres** rangés en **lignes** et en **colonnes**. On la
manipule d'un seul bloc : on l'additionne, on la multiplie, on la retourne.

## Dans la vie de tous les jours

### Les ventes de deux boulangeries

Deux boulangeries notent leurs ventes de la journée : croissants, pains au chocolat, baguettes.

| | croissants | pains au chocolat | baguettes |
|---|---|---|---|
| boulangerie 1 | 120 | 80 | 300 |
| boulangerie 2 | 90 | 110 | 250 |

Ce tableau est une matrice de **2 lignes et 3 colonnes** (on dit « 2×3 »). Dans Grapher, la
virgule sépare les colonnes et le point-virgule les lignes :

`V = [120, 80, 300; 90, 110, 250]`

`V[2, 1]` désigne l'élément de la **ligne 2, colonne 1** : 90 croissants vendus par la
boulangerie 2.

```grapher
V = [120,  80, 300;
      90, 110, 250]
affiche("croissants de la boulangerie 2 : ", V[2, 1])
affiche("baguettes en tout : ", V[1, 3] + V[2, 3])
```

### Additionner deux semaines, doubler une commande

Les ventes de lundi et de mardi s'additionnent **case par case** : les croissants avec les
croissants, les baguettes avec les baguettes. Il faut donc deux tableaux de **même taille**.
Multiplier par un nombre agit aussi sur chaque case : `2 V`, c'est une journée où l'on vend
tout en double.

```grapher
lundi = [120, 80, 300; 90, 110, 250]
mardi = [100, 95, 280; 85, 120, 260]
affiche("deux jours : ", lundi + mardi)
affiche("une journée en double : ", 2 lundi)
```

### Tourner le tableau

Échanger les lignes et les colonnes, c'est la **transposée** : les boulangeries deviennent les
colonnes, les produits deviennent les lignes. Les nombres ne changent pas, seule la
présentation change.

```grapher
V = [120, 80, 300; 90, 110, 250]
affiche("produits en lignes : ", transpose(V))
```

## Vecteurs et matrice identité

- Une matrice d'une seule colonne est un **vecteur** : `[3; 4]`. Il peut représenter une
  flèche, un déplacement, une liste de prix… Sa **norme** est sa longueur (voir ci-dessous).
- La **matrice identité** a des 1 sur la diagonale et des 0 ailleurs. Elle joue le rôle du
  nombre 1 : multiplier par elle ne change rien.

```grapher
v = [3; 4]
affiche("identité 3×3 : ", identite(3))
affiche("identité × v : ", identite(2) * v)
```

### La norme : la longueur d'une flèche

Le vecteur `[3; 4]` est un déplacement : **3 pas vers la droite, puis 4 pas vers le haut**. Sa
norme est la distance à vol d'oiseau entre le départ et l'arrivée : la longueur de la flèche.

Les deux déplacements et la flèche forment un **triangle rectangle** : l'angle droit est au coin
où l'on tourne. La flèche est le grand côté (l'hypoténuse), et **Pythagore** dit :

`longueur² = 3² + 4² = 9 + 16 = 25`, donc `longueur = sqrt(25) = 5`

En général, pour un vecteur `[a; b]` : **norme = sqrt(a² + b²)**. On met chaque coordonnée au
carré, on additionne, on prend la racine carrée. Les signes ne comptent pas (un carré est
toujours positif) : `[-3; 4]` a aussi une norme de 5, c'est la même flèche tournée vers la gauche.

```grapher
fleche(t) = [3t, 4t]            # de (0, 0) à (3, 4)
droite(t) = [3t, 0]             # 3 pas vers la droite
haut(t) = [3, 4t]               # puis 4 pas vers le haut
trace(droite {début: 0, fin: 1, couleur: gris, style: tirets, légende: "3"})
trace(haut {début: 0, fin: 1, couleur: gris, style: tirets, légende: "4"})
trace(fleche {début: 0, fin: 1, épaisseur: 3, couleur: rouge, légende: "la flèche : sqrt(3² + 4²) = 5"})
affiche("norme([3; 4]) = ", norme([3; 4]), " = sqrt(3^2 + 4^2) = ", sqrt(3^2 + 4^2))
affiche("norme([-3; 4]) = ", norme([-3; 4]))
```

**Dans la vie de tous les jours** : en ville, vous marchez 300 m vers l'est puis 400 m vers le
nord. Vous avez marché 700 m, mais vous n'êtes qu'à **500 m** de votre point de départ à vol
d'oiseau : c'est la norme du déplacement `[300; 400]`. La différence, c'est le détour.

**Avec plus de coordonnées**, la règle est la même : on ajoute les carrés de toutes les
coordonnées. Dans l'espace, `[2; 3; 6]` (2 vers l'avant, 3 vers la droite, 6 vers le haut) a pour
longueur `sqrt(4 + 9 + 36) = sqrt(49) = 7`. Pour une matrice entière, `norme` fait de même avec
tous ses nombres.

```grapher
affiche("le détour en ville : ", norme([300; 400]), " m à vol d'oiseau pour 700 m de marche")
affiche("dans l'espace : norme([2; 3; 6]) = ", norme([2; 3; 6]))
```

## À quoi ça sert ?

Les matrices rangent des données (tableaux de ventes, pixels d'une image), décrivent des
**transformations** du plan ou de l'espace (rotations, agrandissements, miroirs : tout ce que
fait une carte graphique dans un jeu vidéo), et résolvent des **systèmes d'équations** comme
le problème des tickets de boulangerie de la fiche sur le déterminant.

## À retenir

- Taille : **lignes × colonnes**, toujours dans cet ordre.
- `A[i, j]` : ligne i, colonne j ; les indices commencent à 1.
- Addition et multiplication par un nombre : **case par case**, entre matrices de même taille.
- La transposée échange lignes et colonnes ; l'identité ne change rien.

## Le piège classique

**Inverser ligne et colonne.** `V[1, 2]` (ligne 1, colonne 2) et `V[2, 1]` (ligne 2, colonne 1)
ne sont pas la même case : ici 80 et 90.

```grapher
V = [120, 80, 300; 90, 110, 250]
affiche("V[1, 2] = ", V[1, 2], " ; V[2, 1] = ", V[2, 1])
```
