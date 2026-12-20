---
titre: Les intégrales sur un intervalle infini
theme: Analyse
mots: infini, oo
resume: une courbe qui ne s'arrête jamais peut n'enfermer qu'une aire finie, si elle s'aplatit assez vite : 1/x² oui, 1/x non ; la cloche de Gauss et son aire √π
voir: limites, primitive, sommes, exponentielle
ordre: 15
---

# Les intégrales sur un intervalle infini

## L'idée en une phrase

**Une courbe peut s'étendre jusqu'à l'infini et n'enfermer pourtant qu'une aire finie : il
suffit qu'elle s'aplatisse assez vite. C'est comme marcher vers un mur en faisant chaque fois
la moitié du chemin qui reste : une infinité de pas, mais jamais plus de la distance au mur.**

## Une aire qui ne grandit plus

Prenons la courbe `exp(-x)` à partir de x = 0. Elle descend vers 0 sans jamais l'atteindre :
la zone sous la courbe s'étend vers la droite **sans fin**. Son aire est-elle infinie ?

Calculons l'aire de 0 jusqu'à une borne b, puis repoussons b de plus en plus loin :

| Jusqu'à b = | Aire de 0 à b |
|---|---|
| 1 | 0,632 |
| 5 | 0,993 |
| 10 | 0,99995 |
| 100 | 0,999999… (43 chiffres 9) |

L'aire grandit, mais de moins en moins, et **ne dépasse jamais 1** : la courbe est déjà si
basse que ce qu'on ajoute ne compte presque plus. L'aire jusqu'à l'infini est la **limite** de
l'aire jusqu'à b quand b tend vers l'infini (voir la fiche « Les limites ») : elle **vaut 1**,
et on l'écrit avec la borne `infini` :

```grapher
f(x) = exp(-x)
affiche("de 0 à 10 :", integrale(f(x), x, 0, 10))
affiche("de 0 à 100 :", integrale(f(x), x, 0, 100))
affiche("de 0 à l'infini :", integrale(f(x), x, 0, infini))
trace(f {couleur: bleu, aire: 0 à infini})
```

Grapher colorie l'aire jusqu'à l'endroit où la courbe ne se voit plus ; la valeur, dans la
légende, porte bien sur tout l'intervalle. On peut aussi écrire `oo` (deux « o », qui
ressemblent au symbole ∞) et `-infini` pour aller vers la gauche.

C'est la même idée que la somme 1/2 + 1/4 + 1/8 + … de la fiche sur les sommes : une infinité
de morceaux, de plus en plus petits, dont le total reste fini.

## Tendre vers 0 ne suffit pas : 1/x² et 1/x

Les courbes `1/x²` et `1/x` descendent toutes les deux vers 0 quand x grandit. Pourtant :

| Jusqu'à b = | Aire sous 1/x², de 1 à b | Aire sous 1/x, de 1 à b |
|---|---|---|
| 10 | 0,9 | 2,30 |
| 100 | 0,99 | 4,61 |
| 1 000 | 0,999 | 6,91 |
| 1 000 000 | 0,999999 | 13,8 |
| l'infini | **1** | **infinie** |

Sous `1/x²`, l'aire s'approche de 1. Sous `1/x`, elle grandit très lentement, mais **sans
jamais s'arrêter** : à chaque fois qu'on multiplie b par 10, on ajoute 2,3. Assez de fois, et
on dépasse n'importe quel nombre. La différence ? `1/x²` s'aplatit **plus vite** : en x = 100,
elle vaut 0,0001, quand `1/x` vaut encore 0,01.

```grapher
vite(x) = 1/x^2
lent(x) = 1/x
affiche("sous 1/x², de 1 à l'infini :", integrale(vite(x), x, 1, infini))
affiche("sous 1/x, de 1 à 1000 :", integrale(lent(x), x, 1, 1000))
trace(vite {couleur: vert, aire: 1 à infini}, lent {couleur: rouge, style: tirets})
```

Essayez `integrale(1/x, x, 1, infini)` : Grapher répond que l'aire est infinie.

## La cloche de Gauss

La courbe `exp(-x²)` est une **cloche** : haute en 0, elle retombe très vite des deux côtés.
On l'intègre de **moins l'infini à l'infini**, et le résultat a de quoi surprendre :

**aire = √π ≈ 1,77245**

Le nombre π, celui du cercle, apparaît sous une courbe qui n'a rien d'un cercle. Il n'existe
pas de primitive de exp(-x²) qui s'écrive avec les fonctions usuelles (voir la fiche sur les
primitives) : on ne sait pas calculer l'aire de 0 à 1 exactement, mais on sait la calculer
exactement **sur tout l'axe**. C'est l'un des plus beaux résultats de l'analyse.

```grapher
cloche(x) = exp(-x^2)
affiche("aire sous la cloche :", integrale(cloche(x), x, -infini, infini))
affiche("de 0 à 1 seulement :", integrale(cloche(x), x, 0, 1), "(pas de formule exacte)")
trace(cloche {couleur: violet, aire: -infini à infini})
```

Cette cloche sert partout où le hasard s'accumule : la taille des gens, les erreurs de mesure,
les notes d'un examen. En la divisant par √π, on obtient une cloche d'aire **exactement 1** :
on dit qu'elle est **normalisée**. Ce sera le point de départ de la fiche sur les probabilités.

```grapher
normale(x) = exp(-x^2) / sqrt(pi)
affiche("aire de la cloche normalisée :", integrale(normale(x), x, -infini, infini))
```

## Quand il n'y a pas de valeur du tout

Pour que l'aire jusqu'à l'infini existe, il faut que les morceaux ajoutés deviennent
négligeables. Avec `sin(x)`, ce n'est jamais le cas : chaque bosse ajoute 2, chaque creux
retire 2, et l'aire oscille entre 0 et 2 sans jamais se fixer. Grapher le signale.

Mais `sin(x)/x`, dont les bosses rapetissent, a bien une aire de 0 à l'infini : exactement
**π/2**. Encore π !

```grapher
amortie(x) = sin(x)/x
affiche("sin(x)/x, de 0 à l'infini :", integrale(amortie(x), x, 0, infini))
trace(amortie {couleur: orange, aire: 0 à infini})
```

## Dans la vie de tous les jours

### Le médicament dans le sang

Après une piqûre, le corps élimine le médicament petit à petit : sa concentration suit une
courbe comme `c0 exp(-k x)`, qui ne revient jamais tout à fait à 0. Les pharmaciens mesurent
l'**aire sous cette courbe, jusqu'à l'infini** : elle dit combien de médicament le corps a
reçu au total. C'est un nombre fini, c0 / k, et il sert à régler les doses.

```grapher
c0 = 8        # mg/L juste après la piqûre
k = 0.2       # le corps en élimine 20 % par heure
sang(x) = c0 exp(-k x)
affiche("exposition totale :", integrale(sang(x), x, 0, infini), "mg·h/L, soit c0/k =", c0/k)
trace(sang {couleur: rouge, aire: 0 à infini})
```

### Échapper à la Terre

Pour envoyer une fusée « à l'infini », il faut vaincre l'attraction de la Terre, qui diminue
comme **1/x²** quand on s'éloigne (x : la distance au centre de la Terre). L'énergie
nécessaire est l'aire sous cette courbe, depuis le sol jusqu'à l'infini. Comme pour `1/x²`
plus haut, elle est **finie** : avec assez d'élan, on s'échappe pour de bon. C'est la **vitesse
de libération**, 11,2 km/s depuis le sol. Si l'attraction diminuait comme 1/x, l'aire serait
infinie, et rien ne pourrait jamais quitter la Terre.

## À retenir

- On intègre jusqu'à l'infini avec la borne `infini` (ou `oo`, ou `-infini`) :
  `integrale(exp(-x), x, 0, infini)` = 1.
- L'aire existe si la courbe s'aplatit **assez vite** : `1/x²` oui (aire 1 de 1 à l'infini),
  `1/x` non (aire infinie), `sin(x)` non (elle oscille).
- La cloche `exp(-x²)` a pour aire **√π** sur tout l'axe ; divisée par √π, son aire vaut 1.
- `trace(f {aire: 0 à infini})` colorie l'aire jusqu'où la courbe se voit.

## Le piège classique

**Croire qu'une courbe qui tend vers 0 a forcément une aire finie.** `1/x` tend vers 0, et
pourtant son aire de 1 à l'infini est infinie. Tendre vers 0 est nécessaire, mais pas
suffisant : tout dépend de la **vitesse** à laquelle elle s'aplatit.
