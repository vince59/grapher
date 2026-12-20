---
titre: Les sommes : le symbole Σ
theme: Analyse
mots: somme
resume: additionner beaucoup de termes d'un coup : 1 + 2 + … + 100, des fractions qui approchent π, et des sinus qui dessinent un signal carré
voir: limites, fonctions-par-morceaux, primitive, trigonometrie, factorielle
ordre: 15
---

# Les sommes : le symbole Σ

## L'idée en une phrase

**Σ (la lettre grecque sigma, le S de « somme »), c'est une addition qui se répète : un
compteur avance d'une valeur de départ à une valeur d'arrivée, et on additionne tout ce qu'on
obtient à chaque pas.**

## Lire et écrire une somme

En mathématiques, on écrit :

Σ (de n = 1 à 5) n² = 1² + 2² + 3² + 4² + 5² = 55

Il y a quatre informations : **ce qu'on additionne** (n²), **le compteur** (n), **où il
commence** (1) et **où il s'arrête** (5). Grapher les écrit dans le même ordre :
`somme(n^2, n, 1, 5)`.

| n | 1 | 2 | 3 | 4 | 5 | total |
|---|---|---|---|---|---|---|
| n² | 1 | 4 | 9 | 16 | 25 | **55** |

```grapher
affiche("1² + 2² + 3² + 4² + 5² =", somme(n^2, n, 1, 5))
affiche("1 + 3 + 5 + … + 19 =", somme(2n - 1, n, 1, 10), "(les 10 premiers impairs : 10²)")
```

### Un compteur muet

**Le compteur n'a pas besoin d'être défini : il prend lui-même les valeurs 1, 2, 3, 4, 5,
puis disparaît.** Une fois l'addition faite, il ne reste qu'un nombre, 55, qui ne dépend plus
de n. On parle de **variable muette** : on peut changer son nom sans rien changer au résultat.
`somme(k^2, k, 1, 5)` vaut aussi 55. Le compteur s'appelle souvent n ou k, et il n'existe
**qu'à l'intérieur** de la somme : dehors, il ne veut rien dire.

C'est la même idée que le x d'une intégrale, qui parcourt l'intervalle puis disparaît : une
intégrale est une sorte de somme, d'une infinité de tranches très fines.

```grapher
affiche("avec n :", somme(n^2, n, 1, 5), "; avec k :", somme(k^2, k, 1, 5))
```

## L'astuce du jeune Gauss

On raconte qu'un instituteur, pour avoir la paix, demanda à sa classe d'additionner les nombres
de 1 à 100. Le petit Carl Friedrich Gauss, 9 ans, répondit presque aussitôt : **5050**.

Son astuce : écrire la somme à l'endroit et à l'envers, puis additionner **par paires** :

| 1 | 2 | 3 | … | 99 | 100 |
|---|---|---|---|---|---|
| 100 | 99 | 98 | … | 2 | 1 |
| **101** | **101** | **101** | … | **101** | **101** |

Il y a 100 paires qui valent chacune 101, soit 100 × 101 = 10 100. Mais chaque nombre a été
compté deux fois : la somme vaut 10 100 / 2 = **5050**.

```grapher
affiche("somme de 1 à 100 :", somme(n, n, 1, 100))
affiche("l'astuce de Gauss : 100 × 101 / 2 =", 100 * 101 / 2)
```

## Des sommes infinies qui s'arrêtent quelque part

Si on ajoute une moitié, puis un quart, puis un huitième… on s'approche de 1 sans jamais le
dépasser : comme une part de gâteau qu'on coupe en deux, puis encore en deux. Plus on ajoute de
termes, plus on est proche : 1 est la **limite** de la somme quand le nombre de termes tend vers
l'infini (voir la fiche « Les limites »).

Certaines sommes cachent des nombres célèbres :

- 1 + 1/4 + 1/9 + 1/16 + … (les inverses des carrés) s'approche de **π²/6**.
- 1 − 1/3 + 1/5 − 1/7 + … (formule de Leibniz) s'approche de **π/4**.
- 1 + 1/1 + 1/2 + 1/6 + 1/24 + … (les inverses des factorielles) s'approche de **e**.

```grapher
affiche("1/2 + 1/4 + … + 1/1024 =", somme(1/2^n, n, 1, 10))
affiche("inverses des carrés (un million de termes) :", somme(1/n^2, n, 1, 1000000))
affiche("π²/6 =", pi^2/6)
affiche("4 × (1 - 1/3 + 1/5 - …) =", 4 somme((-1)^n/(2n + 1), n, 0, 1000), "; π =", pi)
affiche("somme des 1/n! :", somme(1/n!, n, 0, 10), "; e =", e)
```

## Une somme qui grandit sans fin

À l'inverse, 1 + 1/2 + 1/3 + 1/4 + … (la **série harmonique**) n'a pas de limite : elle
grandit sans fin, même si chaque terme est de plus en plus petit. Mais elle grandit **très
lentement** : avec un million de termes, elle n'atteint même pas 15.

```grapher
affiche("100 termes :", somme(1/n, n, 1, 100))
affiche("un million de termes :", somme(1/n, n, 1, 1000000))
```

## Additionner des courbes : le signal carré

Une somme peut contenir x : c'est alors une **fonction**, qu'on peut tracer. En additionnant
des sinus de plus en plus rapides et de plus en plus petits, on fabrique un **signal carré**,
le signal en créneaux d'une horloge électronique :

sin(x) + sin(3x)/3 + sin(5x)/5 + …

Avec 2 termes, la courbe ondule ; avec 20, elle ressemble déjà à des créneaux. C'est l'idée des
**séries de Fourier** : presque toute forme périodique est une somme de sinus. C'est aussi
ainsi qu'un son se décompose en notes.

```grapher
deux(x) = 4/pi somme(sin((2k - 1) x)/(2k - 1), k, 1, 2)
vingt(x) = 4/pi somme(sin((2k - 1) x)/(2k - 1), k, 1, 20)
trace(deux {couleur: orange, légende: "2 sinus"}, vingt {couleur: bleu, légende: "20 sinus"})
```

## À retenir

- `somme(formule, n, a, b)` additionne la formule pour n = a, a + 1, …, b.
- Le compteur (n, k…) est une **variable muette** : il n'existe qu'à l'intérieur de la somme,
  et son nom ne change rien au résultat. Les bornes sont des entiers.
- Une somme de nombres donne un nombre ; une somme qui contient x est une fonction, qui se
  trace, se dérive et s'intègre.
- Une somme infinie peut s'approcher d'un nombre (π²/6, e…) ou grandir sans fin (1/n).

## Les pièges classiques

**Commencer au mauvais endroit.** `somme(1/n, n, 0, 10)` commence par 1/0, qui n'existe pas :
un message le signale. Les inverses commencent à n = 1.

**Prendre un compteur qui a déjà une valeur.** Après `n = 5`, n vaut 5 et ne peut plus servir
de compteur : écrivez `somme(k^2, k, 1, 10)`.

**Oublier que la dernière borne compte.** `somme(n, n, 1, 3)` vaut 1 + 2 + 3 = 6 : le 3 est
inclus.

```grapher
affiche("somme(n, n, 1, 3) =", somme(n, n, 1, 3))
```
