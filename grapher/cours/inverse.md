---
titre: L'inverse d'une matrice
theme: Matrices
mots: inv
resume: la matrice qui défait ce qu'une autre a fait ; elle n'existe que si le déterminant n'est pas nul
voir: determinant, produit-matriciel, matrice
ordre: 21
---

# L'inverse d'une matrice

## L'idée en une phrase

L'inverse d'une matrice A, notée `inv(A)` ou `A^-1`, est **la matrice qui défait ce que A a
fait**. Faire A puis son inverse, c'est comme ne rien faire : `inv(A) * A` donne la matrice
identité. C'est l'équivalent de la **division** pour les matrices.

## Dans la vie de tous les jours

### Le message codé

Pour coder un message, on remplace chaque lettre par son rang dans l'alphabet (A = 1, B = 2…),
on range les nombres deux par deux dans un vecteur, et on le multiplie par une matrice secrète.
« HE » devient `[8; 5]`, et la matrice `[2, 3; 1, 2]` le transforme en `[31; 18]` :
illisible.

Pour décoder, le destinataire multiplie par **l'inverse** de la matrice secrète : il retrouve
`[8; 5]`, donc « HE ». Coder, c'est faire A ; décoder, c'est la défaire avec `inv(A)`.

```grapher
clé = [2, 3; 1, 2]               # la matrice secrète
message = [8; 5]                 # « HE » : H = 8, E = 5
codé = clé * message
affiche("message codé : ", codé)
affiche("décodé avec l'inverse : ", inv(clé) * codé)
affiche("la clé de décodage : ", inv(clé))
```

### Retrouver les prix à partir des tickets

C'est le problème des tickets de boulangerie de la fiche sur le déterminant. Les quantités
achetées forment une matrice A, les prix inconnus un vecteur, les totaux payés un autre
vecteur : `A * prix = total`. Pour « diviser par A », on multiplie par son inverse :
`prix = inv(A) * total`.

```grapher
A = [2, 3; 1, 2]                 # 2 croissants + 3 pains, puis 1 croissant + 2 pains
total = [7.10; 4.30]
affiche("prix (croissant ; pain) : ", format(inv(A) * total {décimales: 2}), " €")
```

### Défaire une rotation

Tourner d'un angle x, puis tourner de -x, ramène au point de départ : l'inverse d'une rotation
est la rotation en sens inverse.

```grapher
R(x) = [cos(x), -sin(x); sin(x), cos(x)]
affiche("inverse d'un quart de tour : ", inv(R(π/2)))
affiche("rotation d'un quart de tour en arrière : ", R(-π/2))
```

## Quand l'inverse n'existe pas

Une matrice dont le **déterminant est nul** n'a pas d'inverse. Elle a « écrasé » l'information :
deux points différents peuvent arriver au même endroit, et on ne peut plus savoir d'où ils
venaient. C'est le cas des tickets en double : avec une information redondante, aucun calcul ne
retrouvera les prix.

En haut, A déforme la feuille quadrillée et `inv(A)` la remet exactement en place. En bas, la
matrice des tickets en double, `[1, 2; 2, 4]`, aplatit la feuille sur une ligne : les points
P et Q arrivent **au même endroit**. Devant ce point, rien ne permet de savoir s'il venait de
P ou de Q : aucune matrice ne peut défaire l'aplatissement.

![En haut : la feuille déformée par A puis remise en place par inv(A). En bas : la matrice [1, 2; 2, 4] envoie P et Q au même endroit, impossible de revenir en arrière](images/inverse.png)

Pour une matrice 2×2, l'inverse s'obtient en échangeant les deux nombres de la diagonale, en
changeant le signe des deux autres, et en divisant tout par le déterminant :

`inv([a, b; c, d]) = [d, -b; -c, a] / (a d - b c)`

D'où l'impossibilité quand `a d - b c = 0` : on ne divise pas par zéro.

```grapher
A = [2, 3; 1, 2]
affiche("det(A) = ", det(A))
affiche("formule : ", [2, -3; -1, 2] / det(A), " = inv(A) : ", inv(A))
affiche("vérification inv(A) * A : ", inv(A) * A)
# affiche(inv([1, 2; 2, 4]))     # enlevez le # : déterminant nul, pas d'inverse
```

## À retenir

- `inv(A) * A = A * inv(A) =` identité : l'inverse défait A.
- Résoudre `A * x = b` : `x = inv(A) * b`.
- L'inverse existe seulement pour une matrice **carrée** de **déterminant non nul**.

## Le piège classique

**Défaire dans le mauvais ordre.** Le matin, on enfile ses chaussettes puis ses chaussures ; le
soir, on enlève d'abord les chaussures, puis les chaussettes. De même, l'inverse de « A puis B »
est « défaire B, puis défaire A » : `inv(B * A) = inv(A) * inv(B)`, et non `inv(B) * inv(A)`.

Autre piège : l'inverse d'une matrice **n'est pas** la matrice des inverses de chaque nombre.

```grapher
A = [2, 3; 1, 2]
B = [1, 1; 0, 1]
affiche("inv(B * A) = ", inv(B * A))
affiche("inv(A) * inv(B) = ", inv(A) * inv(B))
affiche("inv(B) * inv(A) = ", inv(B) * inv(A), " (différent)")
```
