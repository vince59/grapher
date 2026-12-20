---
titre: Les séries de Fourier
theme: Physique
mots:
resume: tout signal périodique est une somme de sinus purs ; les fabriquer (synthèse), trouver la recette par des intégrales (analyse), le spectre, le phénomène de Gibbs, et le paquet d'ondes de la mécanique quantique
voir: sommes, ondes, fonctions-vecteurs, primitive, schrodinger
ordre: 34
---

# Les séries de Fourier

## L'idée en une phrase

**Tout son est un accord : une somme de notes pures, chacune jouée plus ou moins fort. La série
de Fourier donne la recette de l'accord, c'est-à-dire combien de chaque note il faut pour
reconstruire le son.**

Une « note pure », c'est une sinusoïde : sin(x), sin(2x), sin(3x)… (deux fois, trois fois plus
aiguë). Joseph Fourier l'a affirmé en 1807 pour étudier la chaleur : presque toute courbe qui se
répète est une somme de sinus.

## Fabriquer un signal : la synthèse

La fiche sur les sommes l'annonçait : en additionnant sin(x) + sin(3x)/3 + sin(5x)/5 + …
(multipliés par 4/π), on obtient un **signal carré**, le créneau des horloges électroniques.

```grapher
carre(x) = si(sin(x) >= 0, 1, -1)
un(x) = 4/pi sin(x)
trois(x) = 4/pi somme(sin((2k + 1) x)/(2k + 1), k, 0, 2)
vingt(x) = 4/pi somme(sin((2k + 1) x)/(2k + 1), k, 0, 19)
trace(carre {couleur: gris}, un {légende: "1 note"}, trois {légende: "3 notes"}, vingt {légende: "20 notes"})
```

Regardez le signal se construire note après note (lancez l'animation : une note de plus à chaque
seconde) :

```grapher
carre(x) = si(sin(x) >= 0, 1, -1)
partielle(x, t) = 4/pi somme(si(k <= t, 1, 0) sin((2k + 1) x)/(2k + 1), k, 0, 30)
trace(carre {couleur: gris}, partielle {couleur: rouge, durée: 30})
```

Les notes aiguës servent aux détails : plus le signal a des angles vifs, plus il lui faut de
notes aiguës.

## Trouver la recette : l'analyse

Dans l'autre sens : on a un signal, et on veut savoir combien de chaque note il contient. Le
secret vient de la fiche « Les fonctions comme des vecteurs » : sin(x), sin(2x), sin(3x)… sont
**perpendiculaires** entre elles, comme les axes d'un repère.

Pour trouver la coordonnée d'une flèche sur un axe, on fait le produit scalaire avec cet axe. Pour
une fonction, le produit scalaire est une intégrale. La quantité de la note n dans le signal f
est donc :

**bₙ = (1/π) ∫ f(x) sin(n x) dx**, de −π à π

```grapher
carre(x) = si(sin(x) >= 0, 1, -1)
affiche("note 1 :", integrale(carre(x) sin(x), x, -pi, pi) / pi)
affiche("note 2 :", integrale(carre(x) sin(2x), x, -pi, pi) / pi)
affiche("note 3 :", integrale(carre(x) sin(3x), x, -pi, pi) / pi)
```

On retrouve 4/π, puis 0 (le carré ne contient aucune note paire), puis 4/(3π) : exactement la
recette de la synthèse. Essayons sur une autre forme, la **dent de scie** f(x) = x entre −π et π :

```grapher
scie(x) = x
affiche("notes 1, 2, 3 :", integrale(x sin(x), x, -pi, pi) / pi, integrale(x sin(2x), x, -pi, pi) / pi, integrale(x sin(3x), x, -pi, pi) / pi)
approx(x) = somme(2 (-1)^(n + 1) sin(n x) / n, n, 1, 10)
trace(scie {couleur: gris, intervalle: -pi à pi}, approx {couleur: rouge, légende: "10 notes"})
```

La recette est 2, −1, 2/3, −1/2… soit 2 (−1)ⁿ⁺¹ / n, et 10 notes suffisent déjà à dessiner la
scie. (Pour une forme qui n'est pas symétrique comme celles-ci, il faut aussi des cosinus, avec
la même méthode.)

## Le spectre

La liste des quantités de chaque note s'appelle le **spectre** du signal. On le dessine souvent
en bâtons : une note par position, sa quantité en hauteur. Voici celui du carré, notes 1 à 9 :

```grapher
spectre = [4/pi, 0, 4/(3pi), 0, 4/(5pi), 0, 4/(7pi), 0, 4/(9pi)]
trace(spectre {intervalle: 0 à 10, style: bâtons})
```

Le spectre est une **autre façon de voir le même signal** : au lieu de « la valeur à chaque
instant », on regarde « la quantité de chaque note ». Un égaliseur de musique agit directement
sur le spectre : monter les basses, c'est augmenter les premières notes.

## Le phénomène de Gibbs

Regardez de près la somme à 20 notes, juste à côté des sauts du carré : elle **dépasse** 1, d'à
peu près 18 %. On pourrait croire qu'avec plus de notes le dépassement disparaît. Non : il se
resserre contre le saut, mais garde la même hauteur.

```grapher
N = 50
approx(x) = 4/pi somme(sin((2k + 1) x)/(2k + 1), k, 0, N)
affiche("avec 51 notes, le maximum près du saut :", format(approx(pi/(2N + 2)) {décimales: 3}))
trace(approx {intervalle: -0.5 à 0.5})
```

Une somme de courbes lisses a du mal à imiter un saut brutal : elle « déborde ». C'est le
phénomène de Gibbs, visible par exemple comme un halo autour des contours nets dans une image
trop compressée.

## Le paquet d'ondes

Avec les ondes complexes e^(i k x) (voir la fiche « Les ondes »), la même idée devient : **toute
forme est une somme d'ondes de différents k**. Additionnons des ondes de k autour de 5, avec des
poids en cloche :

```grapher
paquet(x) = somme(exp(-(k - 5)^2 / 2) exp(i k x), k, 0, 10) / 3
trace(paquet {vue: densité, intervalle: -3 à 3})
```

Les ondes se renforcent près de 0 et s'annulent ailleurs : on obtient un **paquet d'ondes**,
une onde concentrée dans une petite région. C'est ainsi que la mécanique quantique décrit une
particule « à peu près ici » (voir la fiche « L'équation de Schrödinger »).

Et voici une conséquence profonde : pour obtenir un paquet **très étroit**, il faut mélanger
**beaucoup** de k différents. Or k, c'est l'élan (p = ħ k). Plus la position d'une particule est
précise, plus son élan est flou, et inversement : c'est le **principe d'incertitude** de
Heisenberg. Ce n'est pas un défaut de mesure, c'est une propriété des sommes d'ondes.

## Dans la vie de tous les jours

- **Le MP3** : il calcule le spectre du son et jette les notes que l'oreille n'entend pas. Le
  fichier est dix fois plus petit.
- **Le JPEG** : même idée pour les images, avec des « notes » en deux dimensions (des cosinus).
- **Shazam** reconnaît une chanson à son spectre, comme à une empreinte digitale.
- **L'accordeur de guitare** mesure la note la plus forte du spectre.
- **L'IRM** construit l'image du corps à partir de signaux mesurés note par note : une série de
  Fourier à l'envers.

## À retenir

- Un signal qui se répète = une somme de sinus (et de cosinus) : sin(x), sin(2x), sin(3x)…
- Synthèse : additionner les notes ; analyse : bₙ = (1/π) ∫ f(x) sin(n x) dx, grâce à la
  perpendicularité des sinus.
- Le spectre (les bₙ) est une autre façon de voir le même signal.
- Près d'un saut, la somme dépasse d'environ 18 % (Gibbs).
- Un paquet d'ondes étroit demande beaucoup de k : le principe d'incertitude.

## Les pièges classiques

**Oublier que la série se répète.** Une somme de sinus est périodique : la série de la dent de
scie f(x) = x ne ressemble à x qu'entre −π et π, puis recommence.

**Croire qu'il suffit de quelques notes.** Pour un signal doux, oui ; pour un signal avec des
sauts, les quantités ne diminuent que comme 1/n, et il en faut beaucoup.
