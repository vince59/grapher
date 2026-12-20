---
titre: L'algèbre de Boole
theme: Nombres
mots: et, ou, oux, non
resume: calculer avec vrai (1) et faux (0) : ET, OU, NON, et les mêmes opérations sur les chiffres binaires d'un nombre
voir: bases
ordre: 38
---

# L'algèbre de Boole

## L'idée en une phrase

**L'algèbre de Boole calcule avec seulement deux valeurs, vrai (1) et faux (0), et trois
opérations : ET, OU et NON. Un ordinateur fait absolument tout avec ça.**

## Vrai, faux et les trois opérations

**ET** est vrai seulement si **les deux** sont vrais. « Je sors si il fait beau ET si j'ai
fini mes devoirs » : il faut les deux.

**OU** est vrai si **au moins l'un des deux** est vrai. « Le parc est gratuit pour les enfants
OU les étudiants » : un étudiant de 10 ans entre aussi, les deux à la fois ça compte.

**NON** inverse : vrai devient faux, faux devient vrai.

On résume chaque opération dans une **table de vérité**, qui essaie tous les cas :

| a | b | et(a, b) | ou(a, b) | oux(a, b) |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 | 1 |
| 1 | 0 | 0 | 1 | 1 |
| 1 | 1 | **1** | 1 | **0** |

La dernière colonne est le **OU exclusif** (`oux`) : vrai si **un seul** des deux est vrai,
mais pas les deux. C'est le « fromage ou dessert » du menu : l'un ou l'autre, pas les deux.

```grapher
affiche("et : ", et(0, 0), et(0, 1), et(1, 0), et(1, 1))
affiche("ou : ", ou(0, 0), ou(0, 1), ou(1, 0), ou(1, 1))
affiche("oux : ", oux(0, 0), oux(0, 1), oux(1, 0), oux(1, 1))
affiche("non : ", non(0), non(1))
```

## Dans la vie de tous les jours : les interrupteurs

Un interrupteur fermé laisse passer le courant (1), ouvert il le coupe (0).

- **Deux interrupteurs l'un derrière l'autre** (en série) : la lampe ne s'allume que si les
  deux sont fermés. C'est un **ET**.
- **Deux interrupteurs côte à côte** (en parallèle) : un seul fermé suffit. C'est un **OU**.
- **Le va-et-vient de l'escalier** : un interrupteur en bas, un en haut, et chacun des deux
  allume ou éteint la lampe. Changer **un seul** interrupteur change toujours l'état de la
  lampe : c'est un **OU exclusif**.

![Trois circuits : deux interrupteurs en série (ET), en parallèle (OU), et le va-et-vient d'un escalier (OU exclusif)](images/boole.png)

## Sur des nombres : chiffre binaire par chiffre binaire

Écrits en binaire, les nombres sont des suites de 0 et de 1. `et`, `ou` et `oux` les traitent
**colonne par colonne**, comme une addition posée, mais sans retenue. Pour 12 (1100) et 10
(1010) :

| | 8 | 4 | 2 | 1 | valeur |
|---|---|---|---|---|---|
| 12 | 1 | 1 | 0 | 0 | |
| 10 | 1 | 0 | 1 | 0 | |
| et | **1** | 0 | 0 | 0 | 8 |
| ou | 1 | 1 | 1 | 0 | 14 |
| oux | 0 | 1 | 1 | 0 | 6 |

```grapher
affiche("12 =", en_base(12, 2), "et 10 =", en_base(10, 2))
affiche("et(12, 10) =", et(12, 10), "=", en_base(et(12, 10), 2))
affiche("ou(12, 10) =", ou(12, 10), "=", en_base(ou(12, 10), 2))
affiche("oux(12, 10) =", oux(12, 10), "=", en_base(oux(12, 10), 2))
```

### À quoi ça sert ?

- **Pair ou impair ?** Le dernier chiffre binaire dit tout : `et(n, 1)` vaut 1 si n est
  impair, 0 s'il est pair.
- **Extraire une couleur** : l'orange 0xFF8000 range rouge, vert et bleu côte à côte. Pour
  garder seulement le vert, on décale de 8 crans puis on garde les 8 derniers chiffres avec
  `et(…, 0xFF)` : c'est un **masque**, qui ne laisse passer que les colonnes où il a des 1.
- **Un code secret** : `oux` avec une clé brouille un message ; refaire `oux` avec **la même
  clé** le retrouve, car changer deux fois un chiffre le remet comme avant.

```grapher
affiche("7 est impair :", et(7, 1), "; 10 est impair :", et(10, 1))
affiche("vert de l'orange 0xFF8000 :", et(0xFF8000 >> 8, 0xFF))
message = 42
clé = 13
codé = oux(message, clé)
affiche("message codé :", codé, "; décodé :", oux(codé, clé))
```

## Les décalages : << et >>

**Décaler à gauche, c'est ajouter un 0 à droite.** En base 10, écrire un 0 au bout d'un nombre
le multiplie par 10. En binaire, il le multiplie par **2** : 3 s'écrit 11, et 11 suivi de deux
0, 1100, vaut 12. Ainsi `3 << 2` = 3 × 2 × 2 = 12.

Décaler à droite, `>>`, fait l'inverse : on enlève les derniers chiffres, ce qui divise par 2
à chaque cran, **sans garder de virgule** : `13 >> 2` = 3 (1101 devient 11).

Un décimal se décale aussi : 2,5 s'écrit 10,1 en binaire, et `2.5 << 1` = 101 = 5.

```grapher
affiche("3 =", en_base(3, 2), "; 3 << 2 =", 3 << 2, "=", en_base(3 << 2, 2))
affiche("13 =", en_base(13, 2), "; 13 >> 2 =", 13 >> 2, "=", en_base(13 >> 2, 2))
affiche("2,5 =", en_base(2.5, 2), "; 2.5 << 1 =", 2.5 << 1)
double(x) = x << 1
trace(double {couleur: bleu, légende: "x << 1 : x décalé d'un cran, soit 2x"})
```

## À retenir

- Deux valeurs : 1 (vrai) et 0 (faux). ET : les deux ; OU : au moins un ; OU exclusif : un
  seul ; NON : l'inverse.
- Sur des nombres, `et`, `ou`, `oux` travaillent sur les chiffres binaires, colonne par colonne.
- `a << n` multiplie par 2^n ; `a >> n` divise par 2^n en oubliant la partie après la virgule.

## Les pièges classiques

**Le OU des mathématiques n'est pas celui du menu.** ou(1, 1) vaut 1 : les deux à la fois,
c'est permis. Le « l'un ou l'autre, mais pas les deux » du restaurant, c'est `oux`.

**Les décalages passent après + et -.** `1 + 2 << 1` vaut (1 + 2) << 1 = 6, et non
1 + 4 = 5. Mettez des parenthèses : `1 + (2 << 1)`.

**`non` n'inverse que 0 et 1.** Sur un nombre, inverser tous les chiffres binaires n'aurait pas
de fin : devant 1100, il y a une infinité de 0 qui deviendraient des 1.

```grapher
affiche("ou(1, 1) =", ou(1, 1), "mais oux(1, 1) =", oux(1, 1))
affiche("1 + 2 << 1 =", 1 + 2 << 1, "; 1 + (2 << 1) =", 1 + (2 << 1))
```
