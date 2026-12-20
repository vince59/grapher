---
titre: Le produit de matrices
theme: Matrices
mots:
resume: combiner deux tableaux en associant chaque ligne de l'un à chaque colonne de l'autre
voir: matrice, determinant, inverse, trigonometrie
ordre: 12
---

# Le produit de matrices

## L'idée en une phrase

Multiplier deux matrices, c'est **associer chaque ligne de la première à chaque colonne de la
seconde** : on multiplie les nombres deux à deux, puis on additionne. C'est exactement le
calcul qu'on fait pour une note de courses.

## Dans la vie de tous les jours

### Le coût d'une recette

Pour des crêpes, il faut 0,25 kg de farine, 4 œufs et 0,5 L de lait. Pour un gâteau,
0,2 kg de farine, 3 œufs et 0,1 L de lait. La farine coûte 1,20 € le kg, un œuf 0,30 €,
le lait 1,10 € le litre.

Le coût des crêpes ? On associe chaque ingrédient à son prix, on multiplie, on additionne :

0,25 × 1,20 + 4 × 0,30 + 0,5 × 1,10 = 0,30 + 1,20 + 0,55 = **2,05 €**

C'est le produit de la **ligne** « crêpes » par la **colonne** des prix. Le produit de
matrices fait ce calcul pour toutes les recettes d'un coup :

- Q : une ligne par recette, une colonne par ingrédient ;
- P : une ligne par ingrédient (une seule colonne : les prix) ;
- `Q * P` : le coût de chaque recette.

Chaque nombre de la ligne « crêpes » retrouve son **partenaire de la même couleur** dans la
colonne des prix : on multiplie chaque paire, puis on additionne.

![La ligne crêpes (0,25 ; 4 ; 0,5) multipliée par la colonne des prix (1,20 ; 0,30 ; 1,10) : chaque paire de la même couleur, et la somme 2,05 € dans le résultat](images/produit-matriciel.png)

```grapher
#     farine  œufs  lait
Q = [ 0.25,   4,    0.5;     # crêpes
      0.2,    3,    0.1 ]    # gâteau
P = [1.20;    # € par kg de farine
     0.30;    # € par œuf
     1.10]    # € par litre de lait
affiche("coût (crêpes ; gâteau) : ", format(Q * P {décimales: 2}))
```

### La liste de courses

Vous faites 3 fois la recette des crêpes et 2 fois le gâteau. Quelle quantité de chaque
ingrédient acheter ? Cette fois, la commande `[3, 2]` est une **ligne** qu'on associe à chaque
**colonne** de Q (chaque ingrédient) :

`[3, 2] * Q` = farine 3 × 0,25 + 2 × 0,2 = 1,15 kg, œufs 3 × 4 + 2 × 3 = 18, lait 1,7 L.

```grapher
Q = [0.25, 4, 0.5; 0.2, 3, 0.1]
P = [1.20; 0.30; 1.10]
commande = [3, 2]                    # 3 crêpes, 2 gâteaux
affiche("à acheter (farine, œufs, lait) : ", commande * Q)
total = commande * Q * P            # une matrice 1×1 : un seul nombre
affiche("prix total : ", format(total[1] {décimales: 2}), " €")
```

## La règle des tailles

Pour multiplier A par B, **chaque élément d'une ligne de A doit trouver son partenaire dans une
colonne de B** : le nombre de **colonnes de A** doit égaler le nombre de **lignes de B**
(3 ingrédients d'un côté, 3 prix de l'autre).

Le résultat a autant de lignes que A et autant de colonnes que B :
(2×**3**) × (**3**×1) donne un résultat 2×1, le coût de chaque recette.

## Transformer le plan

Une matrice 2×2 multipliée par un vecteur `[x; y]` déplace le point (x, y). C'est ainsi qu'un
jeu vidéo fait tourner ou agrandit les objets. Enchaîner deux transformations, c'est
multiplier leurs matrices.

```grapher
R(x) = [cos(x), -sin(x); sin(x), cos(x)]     # rotation d'angle x
agrandir = [2, 0; 0, 2]
p = [1; 0]
affiche("quart de tour : ", R(π/2) * p)
affiche("quart de tour puis agrandissement : ", agrandir * R(π/2) * p)
```

## À retenir

- Chaque case du résultat = une **ligne** de A × une **colonne** de B : on multiplie deux à deux
  et on additionne.
- Colonnes de A = lignes de B, sinon le produit est impossible.
- Taille du résultat : lignes de A × colonnes de B.
- Multiplier des matrices de transformation, c'est **enchaîner** les transformations.

## Le piège classique

**Croire que A × B = B × A.** L'ordre compte, comme dans la vie : enfiler ses chaussettes puis
ses chaussures ne donne pas le même résultat que l'inverse. Tourner d'un quart de tour puis
passer dans un miroir ne donne pas la même chose que l'inverse.

```grapher
R = [0, -1; 1, 0]          # quart de tour
M = [-1, 0; 0, 1]          # miroir gauche-droite
affiche("miroir après rotation, M * R : ", M * R)
affiche("rotation après miroir, R * M : ", R * M)
```
