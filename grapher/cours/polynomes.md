---
titre: Les polynômes
theme: Fonctions
mots: racines, developpe, factorise, simplifie, lettres
resume: des fonctions construites avec des briques 1, x, x², x³… ; le degré, la forme de la courbe, les racines, développer et factoriser
voir: fonction, fonctions-usuelles, second-degre, limites, hermite
ordre: 2
---

# Les polynômes

## L'idée en une phrase

**Un polynôme est un jeu de construction : avec des briques 1, x, x², x³…, prises chacune en
autant d'exemplaires qu'on veut (même en négatif), on fabrique une fonction. Pas de division par
x, pas de racine carrée, pas de sinus : seulement des additions et des multiplications.**

Par exemple :

p(x) = 2x³ − 5x + 1

utilise deux briques x³, moins cinq briques x, et une brique 1.

## Le vocabulaire

- Les nombres devant les briques s'appellent les **coefficients** : ici 2, −5 et 1. (Il y a aussi
  zéro brique x², donc un coefficient 0.)
- La plus grande puissance est le **degré** : 2x³ − 5x + 1 est de degré 3.
- La brique de plus haut degré, 2x³, est le **terme dominant** : c'est elle qui commande quand x
  devient grand.

| Polynôme | Degré | Sa courbe |
|---|---|---|
| 3 | 0 | une droite horizontale |
| 2x + 1 | 1 | une droite qui monte |
| x² − 4 | 2 | une parabole, en U |
| x³ − 3x | 3 | un S, avec une bosse et un creux |
| x⁴ − 5x² + 4 | 4 | un W |

```grapher
droite(x) = 2x + 1
parabole(x) = x^2 - 4
cubique(x) = x^3 - 3x
quartique(x) = x^4 - 5x^2 + 4
trace(droite, parabole, cubique, quartique)
```

Plus le degré est grand, plus la courbe peut onduler : un polynôme de degré n a au plus n − 1
bosses et creux.

## Les racines : où la courbe coupe l'axe

Une **racine** d'un polynôme est un nombre x où il vaut 0 : la courbe y traverse (ou touche)
l'axe horizontal. Pour x² − 4, ce sont −2 et 2, puisque (−2)² − 4 = 0 et 2² − 4 = 0.

Dans Grapher : `racines(p(x), x)` les donne, de la plus petite à la plus grande.

```grapher
p(x) = x^4 - 5x^2 + 4
affiche("racines de x⁴ - 5x² + 4 :", racines(p(x), x))
affiche("racines de x² - 2 :", racines(x^2 - 2, x))
affiche("racines de x³ - x - 1 :", racines(x^3 - x - 1, x))
trace(p)
```

La règle d'or : **un polynôme de degré n a au plus n racines**. Une droite coupe l'axe une fois,
une parabole au plus deux fois, un W au plus quatre fois.

« Au plus », car il peut en avoir moins : x² + 1 vaut toujours au moins 1, sa parabole flotte
au-dessus de l'axe et ne le touche jamais. Essayez `racines(x^2 + 1, x)` : Grapher l'explique.

Pour trouver à la main les racines d'un polynôme de degré 2, on calcule son **discriminant** :
c'est la fiche [Les équations du second degré](fiche:second-degre).

## Développer et factoriser

Un même polynôme peut s'écrire de deux façons :

- **développé**, en briques : x² + x − 2 ;
- **factorisé**, en produit : (x − 1)(x + 2).

Développer, c'est distribuer chaque produit : (x − 1)(x + 2) = x·x + 2x − x − 2 = x² + x − 2.
Factoriser, c'est le chemin inverse.

La forme factorisée a un super-pouvoir : **elle montre les racines**. Un produit vaut 0 quand
l'un de ses facteurs vaut 0 : (x − 1)(x + 2) s'annule pour x = 1 et pour x = −2. On les lit sans
calcul.

```grapher
affiche("développé :", developpe((x - 1)(x + 2)))
affiche("factorisé :", factorise(x^3 - 7x + 6))
affiche("racines de x³ - 7x + 6 :", racines(x^3 - 7x + 6, x))
p(x) = x^3 - 7x + 6
trace(p)
```

### Avec des lettres : les identités remarquables

**Une lettre est une boîte fermée : on calcule avec elle sans savoir quel nombre est dedans.** Ce
qu'on trouve est alors vrai pour tous les nombres à la fois. La ligne `lettres a, b` déclare ces
boîtes ; sans elle, Grapher signale une variable inconnue.

```grapher
lettres a, b
affiche(developpe((a + b)^2))
affiche(developpe((a - b)^2))
affiche(developpe((a + b)(a - b)))
```

Le 2ab se voit sur un dessin : un carré de côté a + b contient un carré de côté a, un carré de
côté b, et **deux** rectangles de côtés a et b. Écrire ensuite `a = 3` met un nombre dans la
boîte.

Pour une formule quelconque (pas seulement un polynôme), `simplifie` cherche la forme la plus
courte :

```grapher
affiche(simplifie(sin(x)^2 + cos(x)^2), "  ", simplifie((x^2 - 1)/(x - 1)))
```

## Loin de l'origine, le terme dominant gagne

Pour x très grand, x³ écrase tout le reste : avec x = 1 000, 2x³ vaut deux milliards, alors que
−5x ne vaut que −5 000. La courbe de 2x³ − 5x + 1, vue de loin, ressemble à celle de 2x³ toute
seule.

```grapher
p(x) = 2x^3 - 5x + 1
dominant(x) = 2x^3
trace(p {couleur: bleu}, dominant {couleur: gris, style: tirets})
```

Dézoomez : les deux courbes se confondent. C'est pour cela qu'un polynôme de degré impair (x,
x³…) part d'un côté vers le bas et de l'autre vers le haut, alors qu'un degré pair (x², x⁴…) part
vers le haut des deux côtés (si son terme dominant est positif). La fiche « Les limites » dira
cela plus précisément.

## Dans la vie de tous les jours

- **Le ballon lancé** suit une parabole : sa hauteur est un polynôme de degré 2 du temps.
- **Les lettres de cet écran** sont dessinées avec des morceaux de polynômes de degré 2 ou 3
  (les courbes de Bézier) : c'est ce qui permet de les agrandir sans pixels.
- **La calculatrice** ne sait pas calculer un sinus directement : elle le remplace par un
  polynôme qui lui ressemble de très près, x − x³/6 + x⁵/120 − …

```grapher
sinus(x) = sin(x)
approche(x) = x - x^3/6 + x^5/120
trace(sinus {couleur: bleu}, approche {couleur: rouge, style: tirets, intervalle: -4 à 4})
```

## À retenir

- Un polynôme : une somme de puissances entières de x, chacune avec son coefficient.
- Le degré (la plus grande puissance) dit la forme : droite, parabole, S, W…
- Degré n : au plus n racines (points où la courbe coupe l'axe) ; `racines(p(x), x)`.
- `developpe` distribue, `factorise` regroupe ; la forme factorisée montre les racines.
- Loin de l'origine, le terme dominant commande.

## Les pièges classiques

**Prendre n'importe quelle formule pour un polynôme.** 1/x, √x, 2ˣ ou sin(x) n'en sont pas : pas
de division par x, pas de puissance fractionnaire (√x est x^(1/2), voir la fiche « Racine, valeur
absolue et arrondis »), pas de x en exposant.

**Croire que le degré de (x + 1)² est 1.** Il faut développer : x² + 2x + 1, degré 2.

**Compter deux fois une racine double.** (x − 1)² touche l'axe en 1 sans le traverser : c'est
une seule racine, dite double. `racines` ne la donne qu'une fois.

**Confondre `racines` et `racine`.** `racines(x^2 - 9, x)` donne les nombres où le polynôme vaut 0 :
−3 et 3. `racine(9)`, sans « s », est la racine carrée de 9 : 3.
