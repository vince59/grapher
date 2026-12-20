---
titre: Primitives et intégrales
theme: Fonctions
mots: primitive, integrale
resume: le chemin inverse de la dérivée : de la vitesse, retrouver la distance ; l'intégrale est l'aire sous la courbe
voir: derivee, fonction, exponentielle
ordre: 4
---

# Primitives et intégrales

## L'idée en une phrase

La dérivée passe de la distance à la vitesse. La **primitive fait le chemin inverse** : à
partir de la vitesse, elle retrouve la distance parcourue. Et cette distance se voit sur le
dessin : c'est **l'aire sous la courbe de la vitesse**. Ce nombre s'appelle l'**intégrale**.

## Dans la vie de tous les jours

### Le compteur de vitesse et le compteur kilométrique

Imaginez que le compteur kilométrique de la voiture soit en panne, mais que le compteur de
vitesse marche. Pouvez-vous savoir combien de kilomètres vous avez faits ?

Oui. Si vous roulez à 60 km/h pendant 2 heures, vous faites 60 × 2 = 120 km. Sur le dessin de
la vitesse, c'est **l'aire d'un rectangle** de hauteur 60 et de largeur 2. Quand la vitesse
change sans arrêt, on découpe le temps en tout petits morceaux pendant lesquels elle ne change
presque pas, et on additionne les petits rectangles : on obtient **l'aire sous la courbe**.

Voici la vitesse de la voiture ci-dessous, découpée en 6 puis en 24 rectangles. Chacun a pour
hauteur la vitesse du moment et pour largeur une durée : son aire est la distance parcourue
pendant ce moment. **Plus les rectangles sont fins, plus leur somme approche l'aire exacte :
72 m.**

![La courbe de vitesse découpée en 6 rectangles (somme 73 m) puis en 24 rectangles (somme 72,06 m)](images/primitive.png)

Une voiture démarre, accélère, roule, puis ralentit. Sa vitesse en m/s au bout de x secondes :

```grapher
v(x) = 3x - x^2 / 4                # vitesse en m/s, x en secondes (de 0 à 12 s)
d(x) = primitive(v(x), x)          # la distance parcourue depuis le départ, en m
affiche("distance parcourue en 12 s : ", integrale(v(x), x, 0, 12), " m")
affiche("vérification avec la primitive : d(12) - d(0) = ", d(12) - d(0), " m")
trace(v {couleur: rouge, aire: 0 à 12, légende: "vitesse (m/s)"})
trace(d {couleur: bleu, légende: "distance (m) : la primitive"})
```

Regardez la légende : l'aire colorée sous la vitesse vaut 72, exactement la distance d(12).
**La courbe bleue monte vite quand la rouge est haute** : quand on roule vite, la distance
augmente vite. Et la dérivée de la courbe bleue redonne la rouge.

### Le robinet et la baignoire

Le robinet a un **débit** (des litres par minute) ; la baignoire contient un **volume** (des
litres). Le volume est la primitive du débit : si le débit est fort, le niveau monte vite. Un
débit négatif, c'est la bonde ouverte : le volume baisse. **L'aire sous l'axe compte en
négatif** (elle est hachurée) : ce qui sort se retranche de ce qui est entré.

```grapher
debit(x) = 12 - 3x                 # litres par minute, x en minutes
affiche("dans la baignoire après 6 min : ", integrale(debit(x), x, 0, 6), " L")
affiche("entré pendant les 4 premières minutes : ", integrale(debit(x), x, 0, 4), " L")
affiche("puis la bonde : ", integrale(debit(x), x, 4, 6), " L")
trace(debit {couleur: bleu, aire: 0 à 6, légende: "débit (L/min)"})
```

### Le compteur électrique

Un radiateur a une **puissance** (en kW) ; le compteur mesure une **énergie** (en kWh). Un
radiateur de 2 kW allumé 3 heures consomme 2 × 3 = 6 kWh : encore l'aire d'un rectangle.
L'énergie consommée est l'intégrale de la puissance.

## À une constante près

La dérivée de x³ est 3x², mais celle de x³ + 1 aussi, et celle de x³ − 5 aussi : une constante
ne bouge pas, sa dérivée est nulle. Une fonction a donc **une infinité de primitives**, toutes
décalées vers le haut ou vers le bas.

Pour la voiture, c'est le kilométrage au départ : le compteur peut afficher 0 km ou 5 000 km,
la distance parcourue est la même. `primitive(f(x), x)` donne celle qui vaut 0 en x = 0 ;
`primitive(f(x), x, 0, 5)` celle qui vaut 5 en x = 0.

```grapher
f(x) = 3x^2
F(x) = primitive(f(x), x)
G(x) = primitive(f(x), x, 0, 2)    # celle qui vaut 2 en x = 0
H(x) = primitive(f(x), x, 0, -1)
trace(f {couleur: rouge, épaisseur: 3})
trace(F {couleur: bleu}, G {couleur: bleu, style: tirets}, H {couleur: bleu, style: pointillés})
```

Les trois courbes bleues ont la même forme, et la même pente en chaque x : leur dérivée est la
courbe rouge.

## Comment on la calcule

On cherche la fonction dont la dérivée est celle qu'on a : on lit le tableau des dérivées à
l'envers.

| fonction | une primitive |
|---|---|
| a (un nombre) | a x |
| x | x² / 2 |
| x^n | x^(n+1) / (n+1) |
| cos(x) | sin(x) |
| sin(x) | -cos(x) |
| exp(x) | exp(x) |
| 1/x | ln(x) (pour x > 0) |

Et l'intégrale entre a et b est la différence des valeurs d'une primitive : **F(b) − F(a)**.
La constante disparaît dans la soustraction : peu importe le kilométrage de départ.

```grapher
# Survolez P, Q, R avec la souris : leur formule s'affiche.
P(x) = primitive(x^3, x)          # x^4/4
Q(x) = primitive(cos(x), x)       # sin(x)
R(x) = primitive(1/x, x)          # ln(x)
affiche("P(2) = ", P(2), " : c'est bien 2^4 / 4")
affiche("aire sous x^2 de 0 à 3 : ", integrale(x^2, x, 0, 3), " = 3^3 / 3 - 0")
trace(P {couleur: bleu}, Q {couleur: vert}, R {couleur: violet})
```

## La variable muette : pourquoi x n'a pas besoin de valeur

**Dans une intégrale, x n'est pas une valeur : c'est le chemin sur lequel on avance pour
mesurer l'aire.** Dans `integrale(exp(-x^2), x, -10, 10)`, x parcourt toutes les valeurs de -10
à 10, l'une après l'autre. Une fois le trajet fini, il ne reste qu'**un nombre** : l'aire. Elle
ne dépend plus de x, comme la distance parcourue ne dépend plus de l'heure une fois le trajet
terminé.

C'est le rôle du **dx** dans la notation ∫ e^(-x²) dx : il dit quelle variable on fait varier.
On appelle x une **variable muette**, parce qu'on peut changer son nom sans rien changer au
résultat : ∫ e^(-t²) dt donne la même aire.

À l'inverse, `aire = exp(-x^2)` seul est refusé : sans intégrale, x n'a pas de valeur précise,
et ce n'est pas un nombre.

```grapher
aire = integrale(exp(-x^2), x, -10, 10)
affiche("avec x :", aire)
affiche("avec t :", integrale(exp(-t^2), t, -10, 10), "(la même aire)")
affiche("c'est très proche de √π :", sqrt(pi))
```

## À retenir

- La primitive fait l'inverse de la dérivée : de la vitesse, elle retrouve la distance.
- Elle est définie **à une constante près** (le point de départ).
- L'intégrale de a à b est **l'aire sous la courbe**, comptée en négatif sous l'axe.
- On la calcule avec une primitive : F(b) − F(a).
- Dans `integrale(f(x), x, a, b)`, x est une **variable muette** : elle parcourt l'intervalle,
  puis disparaît ; le résultat est un nombre.
- `trace(f {aire: 0 à 2})` la colorie et donne sa valeur dans la légende.

## Le piège classique

**Croire que l'intégrale est toujours positive.** L'aire sous l'axe compte en négatif : sur un
tour complet, les bosses et les creux de sin(x) s'annulent, et l'intégrale de 0 à 2π vaut 0.
Pour la voiture, c'est une marche arrière : la distance « nette » diminue.

```grapher
affiche("de 0 à π : ", integrale(sin(x), x, 0, π))
affiche("de π à 2π : ", integrale(sin(x), x, π, 2π))
affiche("de 0 à 2π : ", integrale(sin(x), x, 0, 2π))
s(x) = sin(x)
trace(s {aire: 0 à 2π, couleur: vert})
```

Et toutes les fonctions n'ont pas de primitive qui s'écrive avec les fonctions usuelles : celle
de `exp(-x^2)` (la courbe en cloche des statistiques) n'existe pas sous cette forme. Son
intégrale entre deux bornes se calcule quand même, en valeur approchée.

```grapher
cloche(x) = exp(-x^2)
affiche("aire de -1 à 1 : ", integrale(cloche(x), x, -1, 1))
trace(cloche {aire: -1 à 1, couleur: violet})
```
