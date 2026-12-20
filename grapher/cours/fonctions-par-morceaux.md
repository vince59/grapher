---
titre: Les fonctions par morceaux
theme: Fonctions
mots: si
resume: une règle différente selon l'endroit : un tarif par tranche, une marche, un puits ; les comparaisons valent 1 (vrai) ou 0 (faux)
voir: fonction, fonctions-usuelles, algebre-de-boole
ordre: 22
---

# Les fonctions par morceaux

## L'idée en une phrase

**Une fonction par morceaux, c'est un tarif avec des tranches : on regarde d'abord dans quelle
tranche on est, puis on applique la règle de cette tranche.**

## Un tarif par tranches

Envoyer un colis coûte 5 € jusqu'à 1 kg, 9 € jusqu'à 5 kg, et 15 € au-delà. Pour un colis de
3 kg, on se pose les questions **dans l'ordre** :

1. 3 ≤ 1 ? Non, on passe à la suite.
2. 3 ≤ 5 ? Oui : le prix est **9 €**, on s'arrête là.

C'est exactement ce que fait `si` : `si(condition, valeur, condition, valeur, …, sinon)`. Il
essaie les conditions dans l'ordre et prend la valeur de **la première qui est vraie** ; si
aucune ne l'est, il prend la dernière valeur, le « sinon ».

```grapher
prix(x) = si(x <= 1, 5, x <= 5, 9, 15)     # x : le poids en kg
affiche("0,5 kg :", prix(0.5), "€ ; 3 kg :", prix(3), "€ ; 12 kg :", prix(12), "€")
trace(prix {légende: "prix du colis selon son poids"})
```

## Les comparaisons : vrai vaut 1, faux vaut 0

Une comparaison répond par oui ou non : `3 < 5` est vrai, `3 > 5` est faux. Comme en algèbre
de Boole, **vrai vaut 1 et faux vaut 0**, et on peut calculer avec :

| Écriture | Se lit | Exemple vrai |
|---|---|---|
| `a < b` | a est plus petit que b | `2 < 3` |
| `a <= b` | a est plus petit que b, ou égal | `3 <= 3` |
| `a > b`, `a >= b` | plus grand (ou égal) | `5 > 1` |
| `a == b` | a est égal à b | `2 + 2 == 4` |
| `a != b` | a est différent de b | `1 != 2` |

**Pourquoi `==` et pas `=` ?** Le `=` seul sert déjà à **définir** : `a = 3` donne la valeur 3
à a. Pour **demander** si deux nombres sont égaux, on double le signe.

`0 < x < 1` s'écrit comme en mathématiques : vrai quand x est entre 0 et 1.

```grapher
affiche("3 < 5 vaut", 3 < 5, "; 3 > 5 vaut", 3 > 5, "; 2 + 2 == 4 vaut", 2 + 2 == 4)
affiche("0 < 0.5 < 1 vaut", 0 < 0.5 < 1, "; 0 < 2 < 1 vaut", 0 < 2 < 1)
```

## La marche : un interrupteur qu'on allume

Puisqu'une comparaison vaut 0 ou 1, `(x > 0)` est une **marche** : 0 à gauche, 1 à droite. On
l'appelle la **fonction de Heaviside**. Multipliée par 5, c'est une marche de hauteur 5 :
comme une lampe qu'on allume à l'instant 0, et qui reste allumée.

Deux marches qui se suivent font une **porte** : `(0 < x < 2)` vaut 1 seulement entre 0 et 2.

```grapher
marche(x) = 5 (x > 0)
porte(x) = 3 (0 < x < 2)
trace(marche {couleur: bleu, légende: "5 (x > 0)"}, porte {couleur: orange, légende: "3 (0 < x < 2)"})
```

## Des fonctions bien connues, par morceaux

La **valeur absolue** est une fonction par morceaux : à gauche de 0 on enlève le signe moins
(-x), à droite on ne change rien (x).

```grapher
v(x) = si(x < 0, -x, x)
affiche("v(-3) =", v(-3), "; abs(-3) =", abs(-3))
trace(v {couleur: violet, légende: "si(x < 0, -x, x)"})
```

## En physique : le puits de potentiel

Une bille roule dans une cuvette au fond **plat**, entourée de **murs** de hauteur 5. Son
énergie de position (le **potentiel**) vaut 0 au fond, entre -1 et 1, et 5 sur les murs :

`V(x) = si(abs(x) < 1, 0, 5)`

Ce dessin en créneau est le point de départ de l'étude des particules en physique quantique
(l'équation de Schrödinger) : une particule enfermée dans une boîte.

```grapher
V(x) = si(abs(x) < 1, 0, 5)
trace(V {couleur: gris, épaisseur: 3, légende: "puits de potentiel"})
```

## Sans « sinon » : une fonction qui n'existe que par endroits

Sans valeur « sinon », la fonction **n'est pas définie** en dehors des cas prévus, et la courbe
n'y est pas tracée : `si(x > 0, sqrt(x))` n'existe que pour x > 0.

```grapher
demi(x) = si(x > 0, sqrt(x))
trace(demi {couleur: vert})
```

## À retenir

- `si(condition, valeur, sinon)` : la valeur si la condition est vraie, sinon l'autre.
- Plusieurs cas s'enchaînent, `si(c1, v1, c2, v2, sinon)` : c'est **le premier cas vrai** qui
  compte.
- Une comparaison vaut 1 (vrai) ou 0 (faux) : `5 (x > 0)` est une marche de hauteur 5.
- Dérivées et intégrales fonctionnent morceau par morceau.

## Les pièges classiques

**Écrire `=` au lieu de `==`.** `si(x = 0, …)` est refusé : un seul `=` sert à définir.

**L'ordre des cas compte.** `si(x <= 5, 9, x <= 1, 5, 15)` donne 9 € même pour un colis de
0,5 kg : la première condition, x ≤ 5, est déjà vraie, et on ne regarde jamais la suivante.
On range les tranches de la plus petite à la plus grande.

```grapher
affiche("bon ordre :", si(0.5 <= 1, 5, 0.5 <= 5, 9, 15), "€ ; mauvais ordre :", si(0.5 <= 5, 9, 0.5 <= 1, 5, 15), "€")
```
