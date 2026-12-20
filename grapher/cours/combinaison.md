---
titre: Les combinaisons
theme: Dénombrement
mots: combinaison
resume: choisir k objets parmi n sans les ranger : une grille de loto, une équipe, une main de cartes
voir: factorielle, arrangement
ordre: 10
---

# Les combinaisons

## L'idée en une phrase

Une **combinaison** consiste à choisir k objets parmi n **sans tenir compte de l'ordre** : seul
compte **qui** est choisi. `combinaison(n, k)` compte de combien de façons on peut le faire.

## Du podium à l'équipe

**Une combinaison, c'est un arrangement dont on oublie l'ordre : chaque groupe y a été compté
k! fois, une fois par façon de le ranger, alors on divise par k!.**

Parmi 10 coureurs, il y a 720 podiums (voir les **arrangements**) : l'or, l'argent et le bronze
sont des places différentes. Mais si l'on choisit simplement **3 coureurs pour une équipe de
relais**, l'équipe {Ana, Bruno, Chloé} est la même, dans quelque ordre qu'on les appelle.

Chaque équipe de 3 apparaît dans les 720 podiums sous 3! = 6 ordres différents. Il y a donc
720 / 6 = 120 équipes possibles = `combinaison(10, 3)`.

C'est la règle générale : on compte les choix **dans l'ordre**, puis on divise par les k!
façons de ranger les k objets choisis.

combinaison(n, k) = arrangement(n, k) / k! = n! / (k! (n - k)!)

## Dans la vie de tous les jours

- **Les poignées de main** : à une réunion de 10 personnes, chacun serre la main de tous les
  autres. Une poignée de main, c'est une paire de personnes : `combinaison(10, 2)` = 45.
- **La pizza** : choisir 3 garnitures parmi 8 donne `combinaison(8, 3)` = 56 pizzas
  différentes.
- **Le loto** : 5 numéros parmi 49, soit `combinaison(49, 5)` = 1 906 884 grilles. Une seule
  est gagnante : jouer une grille, c'est avoir une chance sur près de 2 millions.
- **Le poker** : une main de 5 cartes prises dans un jeu de 52 peut être formée de
  `combinaison(52, 5)` = 2 598 960 façons.

```grapher
affiche("poignées de main (10 personnes) : ", combinaison(10, 2))
affiche("pizzas (3 garnitures parmi 8) : ", combinaison(8, 3))
affiche("grilles de loto (5 parmi 49) : ", format(combinaison(49, 5) {milliers: oui}))
affiche("mains de poker (5 cartes parmi 52) : ", format(combinaison(52, 5) {milliers: oui}))
affiche("équipes de relais (3 parmi 10) : ", combinaison(10, 3), " = 720 podiums / 3! = ", arrangement(10, 3) / 3!)
```

## Pile ou face et la courbe en cloche

On lance 10 fois une pièce. De combien de façons peut-on obtenir **exactement 3 piles** ? Il
suffit de choisir **lesquels** des 10 lancers donnent pile : `combinaison(10, 3)` = 120.
Sur les 2^10 = 1 024 suites de lancers possibles, toutes aussi probables, 120 donnent 3 piles.

La courbe de `combinaison(10, x)` a une forme de **cloche** : obtenir 5 piles sur 10 est le plus
fréquent (252 façons), et 0 ou 10 piles n'arrive que d'une seule façon chacun.

```grapher
piles(x) = combinaison(10, x)       # façons d'obtenir x piles en 10 lancers
affiche("3 piles : ", piles(3), " façons ; 5 piles : ", piles(5), " façons ; 10 piles : ", piles(10))
affiche("chance d'obtenir exactement 5 piles : ", format(100 piles(5) / 2^10 {décimales: 1}), " %")
trace(piles {couleur: violet, légende: "façons d'obtenir x piles en 10 lancers"})
```

## Le triangle de Pascal

Rangeons les combinaisons dans un tableau : la ligne n contient `combinaison(n, 0)`,
`combinaison(n, 1)`, … jusqu'à `combinaison(n, n)`.

**Chaque nombre est la somme de deux nombres de la ligne précédente : celui juste au-dessus de
lui, et celui à gauche de ce dernier.**

| | k = 0 | k = 1 | k = 2 | k = 3 | k = 4 | k = 5 |
|---|---|---|---|---|---|---|
| n = 0 | 1 | | | | | |
| n = 1 | 1 | 1 | | | | |
| n = 2 | 1 | 2 | 1 | | | |
| n = 3 | 1 | **3** | **3** | 1 | | |
| n = 4 | 1 | 4 | **6** | 4 | 1 | |
| n = 5 | 1 | 5 | 10 | 10 | 5 | 1 |

Prenons le **6** de la ligne 4. Juste au-dessus de lui, il y a un **3** ; à gauche de ce 3, un
autre **3** : 3 + 3 = 6. De même sur la ligne 5 : 10 = 4 + 6, et 5 = 1 + 4. Une case vide
compte pour 0 : le 1 au bout de chaque ligne vaut 1 + 0.

Si l'on centre chaque ligne, le tableau prend la forme d'un **triangle**. Les deux nombres à
additionner sont alors les deux voisins juste au-dessus, en diagonale, l'un à gauche et l'autre
à droite :

![Triangle de Pascal : 2 = 1 + 1, 6 = 3 + 3 et 5 = 1 + 4, chaque somme montrée par deux flèches](images/pascal.png)

Pourquoi ? Pour choisir k objets parmi n, mettons un objet de côté. Soit on le prend, et il reste
k - 1 objets à choisir parmi les n - 1 autres ; soit on ne le prend pas, et il faut choisir les
k objets parmi les n - 1 autres. Donc combinaison(n, k) = combinaison(n - 1, k - 1) +
combinaison(n - 1, k).

```grapher
affiche("ligne 5 : ", [combinaison(5, 0), combinaison(5, 1), combinaison(5, 2), combinaison(5, 3), combinaison(5, 4), combinaison(5, 5)])
affiche("ligne 4 : 6 = 3 + 3 ; combinaison(4, 2) = ", combinaison(4, 2), " et combinaison(3, 1) + combinaison(3, 2) = ", combinaison(3, 1) + combinaison(3, 2))
affiche("combinaison(5, 2) = ", combinaison(5, 2), " = combinaison(4, 1) + combinaison(4, 2) = ", combinaison(4, 1) + combinaison(4, 2))
```

## À retenir

- `combinaison(n, k)` : on choisit k objets parmi n et **l'ordre ne compte pas**.
- combinaison(n, k) = arrangement(n, k) / k! = n! / (k! (n - k)!).
- Choisir les k objets qu'on prend, c'est choisir les n - k qu'on laisse :
  combinaison(n, k) = combinaison(n, n - k).
- Dans le triangle de Pascal, chaque nombre est la somme de celui juste au-dessus de lui et
  de celui à gauche de ce dernier : 6 = 3 + 3.

## Les pièges classiques

**Combinaison ou arrangement ?** Posez-vous la question : si j'échange deux objets choisis,
est-ce que j'obtiens un résultat différent ? Pour un podium ou un code, oui : c'est un
**arrangement**. Pour une équipe, une main de cartes ou une grille de loto, non : c'est une
**combinaison**, toujours plus petite (k! fois moins).

**Choisir 5 joueurs parmi 12, c'est aussi en laisser 7.** `combinaison(12, 5)` et
`combinaison(12, 7)` valent toutes deux 792 : inutile de chercher la plus difficile des deux.

**La « combinaison » d'un cadenas n'en est pas une.** Dans la vie courante, on appelle ainsi le
code d'un cadenas, mais en mathématiques c'est tout le contraire : l'ordre compte (123 n'ouvre
pas un cadenas réglé sur 321) et un chiffre peut revenir (112, 777). Un cadenas à 3 molettes
offre 10 choix sur **chaque** molette : 10 × 10 × 10 = 10^3 = 1 000 codes, de 000 à 999. Et non
`combinaison(10, 3)` = 120, qui ne compte que les groupes de 3 chiffres différents, sans ordre.

Sur un cadenas, « l'ordre compte » veut dire que **chaque chiffre doit être sur la bonne
molette** : pour le code 123, il faut 1 sur la première, 2 sur la deuxième, 3 sur la troisième.
Partons du vrai cadenas et changeons une seule règle à la fois :

| Ce qu'on compte | Calcul | Résultat |
|---|---|---|
| Le vrai cadenas : chaque chiffre sur sa molette, répétitions permises | `10^3` | 1 000 |
| Si les 3 chiffres devaient être différents | `arrangement(10, 3)` | 720 |
| Si en plus l'ordre ne comptait pas (serrure à boutons poussoirs) | `combinaison(10, 3)` | 120 |

Interdire les répétitions retire les 280 codes comme 112 ou 777. Ne plus compter l'ordre
regroupe les 3! = 6 ordres des mêmes chiffres (123, 132, 213, 231, 312, 321) en un seul
code : 720 / 6 = 120. Certaines serrures à boutons poussoirs marchent ainsi : elles s'ouvrent
quand on enfonce les bons boutons, dans n'importe quel ordre, et sont bien moins sûres.

```grapher
affiche("combinaison(12, 5) = ", combinaison(12, 5), " ; combinaison(12, 7) = ", combinaison(12, 7))
affiche("podiums : ", arrangement(10, 3), " ; équipes de 3 : ", combinaison(10, 3))
affiche("cadenas à 3 molettes : ", format(10^3 {milliers: oui}), " codes, et non ", combinaison(10, 3))
affiche("codes qui répètent un chiffre : ", 10^3 - arrangement(10, 3), " ; ordres de 3 chiffres : ", 3!, " ; ", arrangement(10, 3), " / ", 3!, " = ", arrangement(10, 3) / 3!)
```
