---
titre: Les ensembles
theme: Nombres
mots: écris, ecris
resume: ranger des nombres dans des ensembles (ℕ, ℤ, ℚ, ℝ, ℂ) et lire les symboles ∈, ⊂, ∪, ∩, ∀, ∃, ⇒
voir: complexes, algebre-de-boole, fonction
ordre: 42
---

# Les ensembles

## L'idée en une phrase

**Un ensemble est un sac : la seule question qu'on lui pose, c'est « est-ce que ceci est
dedans ? ».** La réponse est oui ou non.

L'ordre ne compte pas, et on ne compte pas deux fois la même chose : {1 ; 2} et {2 ; 1 ; 1}
sont le même ensemble.

On écrit ce qu'il contient entre accolades. Le symbole ∈ se lit « appartient à », et ∉
« n'appartient pas à ». Un sac vide est aussi un ensemble : on le note ∅.

```grapher
écris(S = {1; 2; 5})
écris(2 dans S)
écris(3 pas dans S)
écris({x dans N tel que x < 0} = vide)
```

`écris(…)` montre la formule sans rien calculer : Grapher ne vérifie pas si elle est vraie.

## Les ensembles de nombres

**Chaque ensemble de nombres est né d'une question à laquelle le précédent ne savait pas
répondre.**

| Ensemble | Ses nombres | La question qui l'a rendu nécessaire |
|---|---|---|
| ℕ, les naturels | 0, 1, 2, 3… | combien de moutons ? |
| ℤ, les relatifs | …, -2, -1, 0, 1, 2… | j'ai 3 €, j'en dois 5 : où j'en suis ? |
| 𝔻, les décimaux | 2,75 ; -0,1 | un prix, une longueur à la règle |
| ℚ, les rationnels | 1/3 ; -22/7 | un gâteau partagé en trois |
| ℝ, les réels | √2 ; π | la diagonale d'un carré de côté 1 |
| ℂ, les complexes | i ; 3 + 2i | quel nombre a pour carré -1 ? |

Ils s'emboîtent comme des poupées russes : un entier naturel est aussi un relatif, qui est aussi
un décimal, et ainsi de suite.

![Six boîtes emboîtées : ℕ dans ℤ dans 𝔻 dans ℚ dans ℝ dans ℂ, avec des exemples de nombres dans chacune](images/ensembles-nombres.png)

Le symbole ⊂ se lit « est inclus dans » : tout ce qui est dans le premier est aussi dans le
second. Une étoile retire 0, un petit + ne garde que les nombres positifs ou nuls.

```grapher
écris(N inclus dans Z inclus dans D inclus dans Q inclus dans R inclus dans C)
écris(1/3 dans Q, " mais ", 1/3 pas dans D)
écris(R* = R privé de {0})
écris(R+ = {x dans R tel que x >= 0})
```

## Les intervalles

**Un intervalle est un morceau de la droite des nombres, et ses crochets disent si les bouts
sont compris.** Un crochet tourné vers le nombre le garde, un crochet qui lui tourne le dos le
laisse dehors.

Un parc réservé aux enfants de 3 ans (compris) à 12 ans (non compris) : l'âge est dans
[3 ; 12[. L'infini n'est pas un nombre qu'on atteint, son crochet lui tourne toujours le dos.

```grapher
écris(x dans [3; 12[ équivaut 3 <= x < 12)
écris(R+ = [0; +infini[)
```

## Réunir, croiser, retirer

**Réunir, c'est verser deux sacs dans un seul ; croiser, c'est garder ce qui était dans les
deux.** Prenons les élèves du club de foot (F) et ceux du club d'échecs (E) :

- F ∪ E, l'**union** : ceux qui sont dans l'un des clubs, ou dans les deux ;
- F ∩ E, l'**intersection** : ceux qui sont dans les deux à la fois ;
- F ∖ E, « F **privé de** E » : ceux du foot qui ne font pas d'échecs.

![Trois dessins de deux cercles qui se croisent : tout est coloré pour l'union, la partie commune pour l'intersection, le premier cercle sans la partie commune pour « privé de »](images/ensembles-operations.png)

```grapher
écris({1; 2; 3} union {3; 4} = {1; 2; 3; 4})
écris({1; 2; 3} inter {3; 4} = {3})
écris({1; 2; 3} privé de {3; 4} = {1; 2})
écris([0; 2] inter [1; 5] = [1; 2])
```

C'est l'algèbre de Boole appliquée à des sacs : ∪ correspond au OU, ∩ au ET.

## Pour tout, il existe

**∀ est une promesse sans exception ; ∃ promet seulement qu'on en trouvera un.** ∀ est un A
renversé (*all*, « tous » en anglais et en allemand), ∃ un E retourné (*existe*).

- « Pour tout élève de la classe, il a rendu son devoir » : un seul oubli, et la phrase est
  fausse. C'est ce qu'on appelle un **contre-exemple**.
- « Il existe un élève qui a rendu son devoir » : un seul devoir rendu, et la phrase est vraie.
- ∃! ajoute « un seul » : il y en a un, et pas deux.

```grapher
écris(pour tout x dans R, x^2 >= 0)
écris(il existe n dans N, n > 1000)
écris(il existe un unique x dans R, 2x = 3)
écris(pour tout n dans N, il existe m dans N, m > n)
```

La dernière ligne se lit de gauche à droite : pour chaque entier, on peut en trouver un plus
grand. Autrement dit, les entiers ne s'arrêtent jamais.

## Implique, équivaut

**⇒ est une rue à sens unique, ⇔ une rue à double sens.** « Il pleut ⇒ le trottoir est
mouillé » : on ne peut pas repartir dans l'autre sens, car le trottoir peut être mouillé par un
arrosage.

```grapher
écris(x = 2 implique x^2 = 4)
écris(x^2 = 4 équivaut x = 2 ou x = -2)
```

Dans la première ligne, le retour est faux : si x² = 4, x peut aussi valoir -2. Résoudre une
équation, c'est avancer avec des ⇔ : à chaque ligne, les solutions restent les mêmes.

```grapher
écris(2x + 1 = 7)
écris(équivaut 2x = 6)
écris(équivaut x = 3)
```

## À retenir

| Symbole | Se lit | Dans `écris` |
|---|---|---|
| ∈, ∉ | appartient à, n'appartient pas à | `dans`, `pas dans` |
| ⊂ | est inclus dans | `inclus dans` |
| ∪, ∩, ∖ | union, inter, privé de | `union`, `inter`, `privé de` |
| ∅ | l'ensemble vide | `vide` |
| ∀, ∃, ∃! | pour tout, il existe, il existe un unique | les mêmes mots |
| ⇒, ⇔ | implique, équivaut à | `implique`, `équivaut` |

On trouve aussi ces symboles dans **Insertion › Symboles** (Ctrl+Maj+G).

## Les pièges classiques

**Confondre ∈ et ⊂.** ∈ relie un élément à un ensemble, ⊂ relie deux ensembles. 2 est dans le
sac {1 ; 2}, mais {2} est un autre sac, plus petit.

**Échanger ∀ et ∃.** « Pour tout élève, il existe une chaise » : chacun a la sienne. « Il existe
une chaise pour tous les élèves » : ils sont tous assis sur la même ! L'ordre change le sens.

**Prendre {0} pour ∅.** Un sac qui contient le nombre 0 n'est pas vide.

```grapher
écris(2 dans {1; 2}, " et ", {2} inclus dans {1; 2})
écris({0} != vide)
```
