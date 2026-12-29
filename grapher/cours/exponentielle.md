---
titre: Exponentielle et logarithme
theme: Analyse
mots: exp, log, ln, e
resume: une croissance où l'on multiplie au lieu d'ajouter ; le logarithme répond à « combien de temps pour… »
voir: limites, fonction, derivee, hyperbolique, sinus-exponentielle, factorielle
ordre: 13
---

# Exponentielle et logarithme

## L'idée en une phrase

Une croissance **exponentielle** est une croissance où, à chaque étape, on **multiplie** par le
même nombre au lieu d'**ajouter** la même quantité. Le **logarithme** fait le chemin inverse :
il répond à « combien d'étapes faut-il pour atteindre telle valeur ? ».

## Dans la vie de tous les jours

### L'épargne

Vous placez 1 000 € à 3 % par an. La première année, vous gagnez 30 €. La deuxième, vous gagnez
3 % de 1 030 €, donc un peu plus : les intérêts rapportent à leur tour des intérêts. Chaque
année, le capital est **multiplié** par 1,03 :

`capital(x) = 1000 * 1.03^x`

Une tirelire où l'on glisserait 30 € par an **ajoute** toujours la même chose : c'est une
croissance linéaire, `1000 + 30 x`. Au début, les deux se ressemblent ; avec le temps,
l'exponentielle s'envole.

```grapher
capital(x) = 1000 * 1.03^x          # placement à 3 %, x en années
tirelire(x) = 1000 + 30 x           # 30 € ajoutés chaque année
affiche("après 10 ans : ", format(capital(10) {décimales: 2}), " € contre ", tirelire(10), " €")
affiche("après 50 ans : ", format(capital(50) {décimales: 2}), " € contre ", tirelire(50), " €")
trace(capital {couleur: vert, légende: "on multiplie : exponentielle"})
trace(tirelire {couleur: gris, style: tirets, légende: "on ajoute : linéaire"})
```

### La feuille pliée

Une feuille de papier fait 0,1 mm d'épaisseur. Chaque pliage **double** l'épaisseur. Après 10
pliages, elle fait 10 cm ; après 42 pliages, si c'était possible, elle atteindrait… **la Lune**.
C'est la force de la multiplication répétée, et c'est pourquoi une épidémie ou une rumeur qui
double chaque jour devient vite incontrôlable.

```grapher
épaisseur(x) = 0.0001 * 2^x          # en mètres, après x pliages
affiche("10 pliages : ", format(épaisseur(10) {décimales: 2}), " m")
affiche("42 pliages : ", format(épaisseur(42) / 1000 {décimales: 0, milliers: oui}), " km")
```

### Le café qui refroidit

Un café à 90 °C dans une pièce à 20 °C refroidit vite au début, puis de plus en plus
lentement : l'écart avec la pièce est **multiplié** par le même nombre (plus petit que 1)
à chaque minute. C'est une **décroissance exponentielle**, comme la radioactivité ou un
médicament éliminé par le corps.

```grapher
café(x) = 20 + 70 exp(-x / 10)       # température en °C, x en minutes
affiche("après 10 min : ", format(café(10) {décimales: 1}), " °C")
affiche("après 30 min : ", format(café(30) {décimales: 1}), " °C")
trace(café {couleur: marron, légende: "température du café (°C), x en minutes"})
```

## Le nombre e et la fonction exp

### D'où vient e ?

Reprenons l'épargne, avec un taux (irréaliste) de 100 % par an : 1 € devient 2 € en un an.
Et si la banque versait les intérêts **deux fois** par an, 50 % à chaque fois ? On obtient
1,5 × 1,5 = 2,25 €. **Douze fois** par an, 1/12 de 100 % chaque mois : (1 + 1/12)^12 ≈ 2,61 €.
Chaque jour : (1 + 1/365)^365 ≈ 2,71 €. Plus on découpe, plus on gagne, mais de moins en
moins : le résultat ne dépasse jamais un certain nombre, **e ≈ 2,71828**, le **nombre d'Euler**.
C'est la **limite** de (1 + 1/x)^x quand x tend vers l'infini (voir la fiche « Les limites »).
C'est ce que donnerait un placement dont les intérêts tombent à chaque instant.

```grapher
banque(x) = (1 + 1/x)^x              # 1 € à 100 %, intérêts versés x fois dans l'année
affiche("1 fois par an : ", banque(1), " €")
affiche("12 fois par an : ", format(banque(12) {décimales: 5}), " €")
affiche("365 fois par an : ", format(banque(365) {décimales: 5}), " €")
affiche("un million de fois : ", format(banque(1000000) {décimales: 5}), " €")
affiche("le nombre e : ", format(e {décimales: 5}))
affiche("la limite quand x tend vers l'infini : ", limite(banque(x), x, infini))
niveau(x) = e
trace(banque {couleur: vert, légende: "(1 + 1/x)^x"})
trace(niveau {couleur: gris, style: tirets, légende: "e ≈ 2,718"})
```

Comme π, e a une infinité de décimales sans motif qui se répète. Dans une formule, il s'écrit
simplement `e` : `2e`, `e^2`, `e^(-x)`.

### La fonction exp

Parmi toutes les exponentielles, une est spéciale : `exp(x)`, qui vaut e^x. `exp(x)` et
`e^x` sont deux écritures de la même fonction, et `exp(1) = e`.
Sa particularité : **sa dérivée est elle-même**. Plus elle est grande, plus elle grandit vite,
exactement en proportion. C'est le modèle naturel de tout ce qui grandit en proportion de ce
qu'il est déjà : population, intérêts, réaction en chaîne.

```grapher
affiche("exp(1) - e = ", exp(1) - e)
affiche("exp(2) - e^2 = ", exp(2) - e^2)
```

**Attention à l'écriture scientifique.** Collé entre deux nombres, `e` signifie « fois 10
puissance » : `1e3` vaut 1000 et `2e-3` vaut 0,002. Pour la constante, écrivez `2*e - 3`.

## Le logarithme

`ln` (ou `log`) est l'inverse de `exp` : si `exp(a) = b`, alors `ln(b) = a`. En pratique, il
répond à « combien de temps ? ». En particulier, `ln(e) = 1` et `ln(1) = 0`. Combien d'années pour doubler un placement à 3 % ? Il faut
résoudre 1,03^x = 2, et le logarithme donne x = ln(2) / ln(1,03), soit environ 23,4 ans.

```grapher
affiche("années pour doubler à 3 % : ", format(log(2) / log(1.03) {décimales: 1}))
affiche("années pour doubler à 7 % : ", format(log(2) / log(1.07) {décimales: 1}))
g(x) = exp(x)
affiche("la dérivée de exp est exp : g'(1) - g(1) = ", g'(1) - g(1))
```

## À retenir

- **Linéaire** : on ajoute la même quantité à chaque étape. **Exponentielle** : on multiplie par
  le même nombre.
- Multiplier par plus que 1 : croissance qui s'emballe. Par moins que 1 : décroissance qui
  ralentit sans jamais atteindre 0.
- e ≈ 2,718 est la limite de (1 + 1/n)^n ; `exp(x)` = `e^x` est sa propre dérivée.
- `ln` (ou `log`) inverse `exp` et répond à « combien de temps pour… ».
- Avec un i dans l'exposant, l'exponentielle ne grandit plus, elle tourne : voir
  [Le sinus et l'exponentielle](fiche:sinus-exponentielle).

## Le piège classique

**Juger une croissance exponentielle sur ses débuts.** Au début, elle ressemble à une
croissance lente et régulière, puis elle explose. Sur le graphique de l'épargne, réduisez la
vue aux 5 premières années : les deux courbes se confondent presque.
