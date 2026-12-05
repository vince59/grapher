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
  flèche, un déplacement, une liste de prix… Sa **norme** est sa longueur : `norme([3; 4])` = 5,
  par Pythagore.
- La **matrice identité** a des 1 sur la diagonale et des 0 ailleurs. Elle joue le rôle du
  nombre 1 : multiplier par elle ne change rien.

```grapher
v = [3; 4]
affiche("longueur de la flèche [3; 4] : ", norme(v))
affiche("identité 3×3 : ", identite(3))
affiche("identité × v : ", identite(2) * v)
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
