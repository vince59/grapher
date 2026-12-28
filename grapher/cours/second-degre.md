---
titre: Les équations du second degré
theme: Fonctions
mots: racines_complexes
resume: résoudre a x² + b x + c = 0 : le discriminant Δ dit combien de solutions il y a, réelles ou complexes
voir: polynomes, complexes, ensembles
ordre: 43
---

# Les équations du second degré

## L'idée en une phrase

**Le discriminant est un éclaireur : il dit combien de fois la parabole coupe l'axe, avant
même qu'on cherche où.**

Une équation du second degré s'écrit a x² + b x + c = 0, avec a ≠ 0. Les nombres a, b et c sont
ses **coefficients**. Pour x² − 4x + 3 = 0, ce sont a = 1, b = −4 et c = 3.

Son discriminant se note Δ (la lettre grecque delta majuscule) :

**Δ = b² − 4ac**

## Trois paraboles, trois cas

Voici trois équations qui ne diffèrent que par le dernier nombre. Leur parabole est la même,
simplement remontée d'un cran à chaque fois :

```grapher
deux(x) = x^2 - 4x + 3
une(x) = x^2 - 4x + 4
aucune(x) = x^2 - 4x + 5
affiche("Δ = ", (-4)^2 - 4 * 1 * 3, " puis ", (-4)^2 - 4 * 1 * 4, " puis ", (-4)^2 - 4 * 1 * 5)
trace(deux {couleur: bleu, légende: "Δ = 4 : deux points"})
trace(une {couleur: vert, légende: "Δ = 0 : un seul"})
trace(aucune {couleur: rouge, légende: "Δ = -4 : aucun"})
```

| Δ | La parabole | Les solutions |
|---|---|---|
| Δ > 0 | coupe l'axe en deux points | deux réelles : (−b − √Δ)/(2a) et (−b + √Δ)/(2a) |
| Δ = 0 | touche l'axe en un point | une réelle : −b/(2a) |
| Δ < 0 | ne touche pas l'axe | deux complexes : (−b − i√(−Δ))/(2a) et (−b + i√(−Δ))/(2a) |

Le signe ± évite d'écrire deux fois la même chose : il veut dire « une fois avec +, une fois
avec − ».

```grapher
écris(a x^2 + b x + c = 0, " avec ", Δ = b^2 - 4a c)

écris("Si ", Δ > 0, " : ", x = (-b ± racine(Δ))/(2a))
écris("Si ", Δ = 0, " : ", x = -b/(2a))
écris("Si ", Δ < 0, " : ", x = (-b ± i racine(-Δ))/(2a))
```

## D'où vient la formule ?

**On complète un carré auquel il manque un coin.** Prenons x² + 6x − 7 = 0, c'est-à-dire
x² + 6x = 7.

x² est un carré de côté x. On coupe 6x en deux bandes de largeur 3, et on les colle sur deux
côtés. On obtient presque un grand carré de côté x + 3 : il manque un coin de 3 × 3 = 9.

![Un carré de côté x, deux bandes de largeur 3 collées à droite et en dessous, et un coin en pointillés de 3 sur 3 qui complète le grand carré](images/carre-complete.png)

On ajoute ce coin des deux côtés de l'égalité, et l'inconnue n'apparaît plus qu'une fois :

```grapher
'x^2 + 6x = 7
'équivaut x^2 + 6x + 9 = 7 + 9
'équivaut (x + 3)^2 = 16
'équivaut x + 3 = 4 ou x + 3 = -4
'équivaut x = 1 ou x = -7

affiche("vérification : ", racines(x^2 + 6x - 7, x))
```

Faire le même travail avec des lettres donne la formule une fois pour toutes. Le grand carré
devient (x + b/(2a))², et Δ apparaît à droite :

```grapher
'a x^2 + b x + c = 0
'équivaut (x + b/(2a))^2 = (b^2 - 4a c)/(4a^2)

lettres a, b, c
affiche(developpe(a ((x + b/(2a))^2 - (b^2 - 4a c)/(4a^2))))
```

La dernière ligne remonte le chemin : en développant, on retrouve a x² + b x + c.

On comprend alors les trois cas. À gauche, il y a un carré ; à droite, un nombre qui a le signe
de Δ. Un nombre réel au carré n'est jamais négatif : si Δ < 0, aucun réel ne convient.

## Quand Δ est négatif : sortir de la droite

**Les solutions n'ont pas disparu, elles ont quitté l'axe pour le plan.** Avec le nombre i, dont
le carré vaut −1, un nombre négatif a lui aussi des racines carrées : celles de −4 sont 2i et
−2i.

Pour x² − 4x + 5 = 0, Δ = −4 :

```grapher
'x = (4 ± 2i)/2
'équivaut x = 2 - i ou x = 2 + i

z1 = 2 - i
z2 = 2 + i
affiche("solutions : ", racines_complexes(x^2 - 4x + 5, x))
trace(z1 {couleur: rouge}, z2 {couleur: rouge})
```

Les deux solutions sont le reflet l'une de l'autre par rapport à l'axe horizontal : on dit
qu'elles sont **conjuguées**. C'est toujours le cas quand a, b et c sont réels, à cause du ±
devant i. Et elles sont à l'aplomb du bas de la parabole : même abscisse, 2.

`racines(p(x), x)` ne cherche que les solutions réelles ; `racines_complexes(p(x), x)` les donne
toutes.

## L'autre chemin : poser z = a + bi

**Une égalité entre complexes en vaut deux entre réels : les parties sans i d'un côté, les
parties avec i de l'autre.** C'est la méthode à prendre quand la formule ne s'applique pas, par
exemple si l'équation contient le conjugué de z, noté conj(z).

Cherchons z tel que z + 2 conj(z) = 9 + 2i. Ici, a et b ne sont plus des coefficients : ce sont
les deux morceaux de z.

```grapher
'"Je pose ", z = a + b i, " avec ", a dans R, " et ", b dans R

'(a + b i) + 2(a - b i) = 9 + 2i
'équivaut 3a - b i = 9 + 2i
'équivaut 3a = 9 et -b = 2
'équivaut a = 3 et b = -2

'"Conclusion : ", z = 3 - 2i

s = 3 - 2i
affiche("vérification : ", s + 2 conj(s))
```

## Dans la vie de tous les jours

- **Un ballon lancé** de 1,5 m de haut, à 10 m/s vers le haut : après x secondes, il est à
  −5x² + 10x + 1,5 mètres. Quand touche-t-il le sol ? Quand cette hauteur vaut 0. Le discriminant
  vaut 130, il y a deux solutions, et une seule est positive : l'autre serait avant le lancer.
- **Atteint-il 8 mètres ?** Il faudrait −5x² + 10x + 1,5 = 8. Cette fois Δ = −30 : non, jamais.

```grapher
hauteur(x) = -5x^2 + 10x + 1.5
affiche("Δ pour le sol : ", 10^2 - 4 * (-5) * 1.5)
affiche("Δ pour 8 m : ", 10^2 - 4 * (-5) * (1.5 - 8))
affiche("il touche le sol à : ", racines(hauteur(x), x))
trace(hauteur {intervalle: 0 à 2.2, légende: "hauteur du ballon"})
```

## À vous

Pour chaque équation, calculez Δ, dites combien il y a de solutions, puis trouvez-les :

1. x² − 5x + 6 = 0
2. x² + 10x + 25 = 0
3. x² + 9 = 0
4. 2x² − 2x + 5 = 0

Pour vérifier, changez le polynôme dans cette cellule :

```grapher
p(x) = x^2 - 7x + 10
affiche(racines_complexes(p(x), x))
trace(p)
```

## À retenir

- Δ = b² − 4ac. Son signe donne le nombre de solutions : deux réelles, une seule, ou deux
  complexes conjuguées.
- Les solutions sont (−b ± √Δ)/(2a), ou (−b ± i√(−Δ))/(2a) si Δ < 0.
- La formule vient d'un carré qu'on complète.
- Poser z = a + bi sert quand la formule ne s'applique pas.

## Les pièges classiques

**Oublier les parenthèses de b².** Si b = −4, alors b² = (−4)² = 16. Sans parenthèses, −4² vaut
−16.

**Mélanger les deux a et b.** Dans Δ = b² − 4ac, ce sont les coefficients de l'équation. Dans
z = a + bi, ce sont les parties réelle et imaginaire de la solution.

**Diviser par une inconnue.** De x² = 3x, on ne tire pas x = 3 : on a divisé par x, qui peut
valoir 0, et la solution 0 est perdue. On factorise : x(x − 3) = 0, donc x = 0 ou x = 3.

```grapher
affiche("(-4)^2 = ", (-4)^2, " mais -4^2 = ", -4^2)
'x^2 = 3x
'équivaut x(x - 3) = 0
'équivaut x = 0 ou x = 3
```
