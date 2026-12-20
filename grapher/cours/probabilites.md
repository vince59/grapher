---
titre: Probabilités et densité
theme: Probabilités
resume: une probabilité est une part d'un gâteau qui vaut 1 en tout ; du dé à la courbe en cloche, la densité, l'aire qui donne la probabilité, la normalisation et la moyenne
voir: combinaison, integrales-infinies, sommes, primitive
ordre: 19
---

# Probabilités et densité

## L'idée en une phrase

**Une probabilité, c'est une part d'un gâteau qui pèse 1 en tout. Pour un dé, on coupe le
gâteau en 6 parts égales. Pour une quantité qui varie sans à-coups (une taille, une durée, la
position d'une particule), on étale le gâteau le long d'un axe : la densité dit où il est épais,
et la probabilité d'un intervalle est le poids de la tranche, c'est-à-dire une aire.**

## Le dé : compter les parts

Un dé bien équilibré a 6 faces, toutes aussi probables : chacune a une probabilité de **1/6**.
Les six parts réunies font tout le gâteau : 6 × 1/6 = **1**. Une probabilité est toujours un
nombre entre 0 (impossible) et 1 (certain).

Avec **deux dés**, on additionne les faces. Il y a 6 × 6 = 36 lancers possibles, tous aussi
probables, mais les sommes ne le sont pas : 7 s'obtient de 6 façons (1 + 6, 2 + 5, …, 6 + 1),
2 d'une seule (1 + 1). La probabilité d'une somme est donc **le nombre de façons de l'obtenir,
divisé par 36**. On compte les cas, comme dans la fiche sur les combinaisons.

```grapher
deux(x) = (6 - abs(x - 7)) / 36       # probabilité que deux dés fassent x (de 2 à 12)
affiche("P(somme = 7) =", deux(7), " ; P(somme = 2) =", deux(2))
affiche("toutes les sommes ensemble :", somme(deux(s), s, 2, 12))
```

![Trois diagrammes en barres : un dé (six barres égales), la somme de deux dés (un triangle), la somme de dix dés (une cloche, avec la courbe en cloche par-dessus)](images/probabilites.png)

En additionnant de plus en plus de dés, les barres se resserrent et dessinent une **cloche** :
c'est la même cloche que celle de la fiche sur les intégrales sur un intervalle infini. Elle
apparaît chaque fois que beaucoup de petits hasards s'additionnent.

## Du dé à la densité

Mesurons maintenant la **taille** d'un adulte pris au hasard. Elle ne prend pas 6 valeurs, mais
une infinité : 172 cm, 172,4 cm, 172,41 cm… La probabilité de mesurer **exactement**
172,41000… cm est nulle, comme la chance de tomber pile sur un point précis d'une règle. Ce qui
a un sens, c'est la probabilité d'un **intervalle** : « entre 170 et 180 cm ».

On décrit alors le hasard par une **densité** : une courbe f(x), positive, telle que

**probabilité d'être entre a et b = l'aire sous f, de a à b**

Là où la courbe est haute, les valeurs sont fréquentes ; là où elle est basse, elles sont rares.
Et comme le gâteau entier pèse 1, **l'aire totale sous la densité vaut 1**.

Pour les tailles, c'est une cloche centrée sur 175 cm, de largeur 7 cm environ :

```grapher
taille(x) = exp(-(x - 175)^2 / (2 * 7^2)) / (7 sqrt(2 pi))
affiche("aire totale :", integrale(taille(x), x, -infini, infini))
affiche("P(entre 170 et 180 cm) :", integrale(taille(x), x, 170, 180))
affiche("P(plus de 190 cm) :", integrale(taille(x), x, 190, infini))
trace(taille {couleur: bleu, aire: 170 à 180})
```

Un adulte sur deux environ mesure entre 170 et 180 cm, et moins de deux sur cent dépassent
190 cm.

## Normaliser : rendre l'aire égale à 1

Souvent, on connaît la **forme** de la courbe mais pas sa bonne hauteur. Par exemple, le temps
d'attente d'un bus a une forme `x^2 exp(-x)` (x en dizaines de minutes) : rare d'attendre très
peu, rare d'attendre très longtemps. Mais l'aire sous cette forme vaut 2, pas 1 : ce n'est pas
encore une densité.

**Normaliser**, c'est diviser par l'aire totale. La forme ne change pas, seule l'échelle change,
et l'aire devient 1 :

```grapher
forme(x) = x^2 exp(-x)
total = integrale(forme(x), x, 0, infini)
densite(x) = forme(x) / total
affiche("aire de la forme :", total, " ; aire de la densité :", integrale(densite(x), x, 0, infini))
trace(forme {couleur: gris, style: tirets, intervalle: 0 à 12}, densite {couleur: vert, épaisseur: 3, intervalle: 0 à 12})
```

La cloche de la fiche précédente se normalise de la même façon : `exp(-x²)` a une aire de √π,
donc `exp(-x²) / √π` est une densité.

## La moyenne : le point d'équilibre

Découpez la forme de la densité dans du carton : la **moyenne** est l'endroit où il faut poser
le doigt pour qu'elle tienne en équilibre. Pour la calculer, on additionne chaque valeur
multipliée par sa probabilité :

- pour un dé ou deux dés, avec une somme : Σ s × P(s) ;
- pour une densité, avec une intégrale : ∫ x f(x) dx.

```grapher
deux(x) = (6 - abs(x - 7)) / 36
affiche("somme moyenne de deux dés :", somme(s deux(s), s, 2, 12))
taille(x) = exp(-(x - 175)^2 / (2 * 7^2)) / (7 sqrt(2 pi))
affiche("taille moyenne :", integrale(x taille(x), x, -infini, infini), "cm")
```

## Dans la vie de tous les jours

- **La météo** : « 70 % de risque de pluie » veut dire que, dans 100 situations semblables, il
  a plu environ 70 fois.
- **Les bouteilles d'eau** : une machine ne remplit jamais exactement 1 L. Le fabricant connaît
  la densité des volumes et calcule l'aire au-dessous de 0,99 L : la part des bouteilles qu'il
  devra jeter.
- **L'attente aux urgences, la durée de vie d'une ampoule** : on ne peut pas prédire un cas,
  mais la densité dit très précisément ce qui arrivera sur des milliers de cas.

## Et la physique quantique ?

En physique quantique, on ne peut pas dire où **est** une particule, seulement où on a des
chances de la **trouver**. La fonction d'onde ψ sert à cela : **|ψ(x)|² est une densité de
probabilité**. La probabilité de trouver la particule entre a et b est l'aire sous |ψ|², et la
particule étant forcément quelque part, l'aire totale doit valoir 1 : on dit que ψ est
**normalisée**.

```grapher
psi(x) = pi^(-1/4) exp(-x^2 / 2)        # une fonction d'onde normalisée
affiche("aire totale sous |ψ|² :", integrale(psi(x)^2, x, -infini, infini))
affiche("chance de la trouver entre 0 et 1 :", integrale(psi(x)^2, x, 0, 1))
densite(x) = psi(x)^2
trace(psi {couleur: bleu}, densite {couleur: violet, aire: 0 à 1})
```

## À retenir

- Une probabilité est un nombre entre 0 et 1 ; toutes les possibilités ensemble font **1**.
- Pour un nombre fini de cas : on compte les façons (cas favorables / cas possibles).
- Pour une quantité continue : une **densité** f, et **P(entre a et b) = aire sous f de a à b** :
  `integrale(f(x), x, a, b)`. L'aire totale vaut 1.
- **Normaliser** : diviser une forme par son aire totale, pour que cette aire vaille 1.
- **Moyenne** : Σ s P(s), ou `integrale(x f(x), x, -infini, infini)`.
- En quantique, |ψ|² est une densité, et ψ doit être normalisée.

## Les pièges classiques

**Croire qu'une densité est une probabilité.** La hauteur d'une densité n'est pas une
probabilité, et elle peut **dépasser 1** ! Une cloche très étroite est très haute : son aire
reste 1 parce qu'elle est fine. Seule l'**aire** est une probabilité.

```grapher
l = 1/10                                          # largeur de la cloche : 0,1
etroite(x) = exp(-x^2 / (2 l^2)) / (l sqrt(2 pi))
affiche("hauteur au sommet :", etroite(0), " ; aire totale :", integrale(etroite(x), x, -infini, infini))
trace(etroite {couleur: rouge, intervalle: -1 à 1})
```

**Chercher la probabilité d'une valeur exacte.** Pour une quantité continue, P(taille =
175 cm pile) vaut 0 : une tranche de largeur nulle n'a pas d'aire. On demande toujours un
intervalle.
