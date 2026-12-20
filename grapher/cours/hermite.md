---
titre: Les polynômes d'Hermite
theme: Fonctions spéciales
mots: hermite
resume: une famille de polynômes qui se fabriquent l'un après l'autre, perpendiculaires à travers une cloche de Gauss ; ils sortent tout seuls du calcul d'une corde posée dans une cuvette
voir: polynomes, fonctions-vecteurs, probabilites, integrales-infinies, valeurs-propres
ordre: 30
---

# Les polynômes d'Hermite

## L'idée en une phrase

**Les polynômes d'Hermite sont une famille où chaque membre a une ondulation de plus que le
précédent, comme les modes d'une corde de guitare. Mais au lieu d'une corde attachée entre deux
clous, c'est une corde posée au fond d'une cuvette : elle s'étale au milieu et s'éteint sur les
bords, sous la forme d'une cloche de Gauss.**

On les note H₀, H₁, H₂… (H comme Charles Hermite, mathématicien français du XIXᵉ siècle). Dans
Grapher : `hermite(n, x)`.

## La famille, l'un après l'autre

Les deux premiers sont donnés :

H₀(x) = 1  et  H₁(x) = 2x

Ensuite, chacun se fabrique à partir des deux précédents, avec toujours la même recette :

**H₍ₙ₊₁₎(x) = 2x · Hₙ(x) − 2n · H₍ₙ₋₁₎(x)**

Faisons-le à la main pour n = 1 : H₂(x) = 2x · H₁(x) − 2 · H₀(x) = 2x · 2x − 2 = 4x² − 2.

| n | Hₙ(x) | Degré | Racines |
|---|---|---|---|
| 0 | 1 | 0 | aucune |
| 1 | 2x | 1 | 1 |
| 2 | 4x² − 2 | 2 | 2 |
| 3 | 8x³ − 12x | 3 | 3 |
| 4 | 16x⁴ − 48x² + 12 | 4 | 4 |

Vérifions la recette avec Grapher :

```grapher
recette(x) = 2x hermite(1, x) - 2 hermite(0, x)
H2(x) = hermite(2, x)
affiche("la recette en x = 3 :", recette(3), " ; H2(3) :", H2(3))
H3(x) = hermite(3, x)
affiche("racines de H3 :", racines(H3(x), x))
affiche("racines de H5 :", racines(hermite(5, x), x))
```

Hₙ est un polynôme de degré n (voir la fiche « Les polynômes »), et il a toujours **exactement n
racines**, toutes réelles, bien rangées autour de 0 : son maximum permis.

## Avec la cloche : des ondulations qui s'éteignent

Tracés seuls, les Hₙ s'envolent vite : 16x⁴ vaut déjà 10 000 en x = 5. Multiplions-les par une
cloche de Gauss, exp(−x²/2) (voir la fiche « Probabilités et densité ») : la cloche écrase tout
loin du centre, et il reste des ondulations sages.

```grapher
onde0(x) = hermite(0, x) exp(-x^2/2)
onde1(x) = hermite(1, x) exp(-x^2/2)
onde2(x) = hermite(2, x) exp(-x^2/2) / 2
onde3(x) = hermite(3, x) exp(-x^2/2) / 6
trace(onde0, onde1, onde2, onde3)
```

Une bosse, puis deux, trois, quatre : exactement comme la corde de guitare, sauf que les bouts
ne sont pas attachés. Les ondes s'éteignent d'elles-mêmes. (On a divisé H₂ et H₃ par 2 et 6 pour
qu'elles tiennent sur le même dessin : seule la forme compte ici.)

## Perpendiculaires, à travers la cloche

La fiche « Les fonctions comme des vecteurs » montrait que deux fonctions sont
**perpendiculaires** quand l'intégrale de leur produit est nulle. Les polynômes d'Hermite le
sont tous entre eux, à condition de regarder à travers la cloche exp(−x²), et sur toute la droite
(voir la fiche « Les intégrales sur un intervalle infini ») :

∫ Hₘ(x) Hₙ(x) e^(−x²) dx = 0  quand m ≠ n

```grapher
affiche("H2 · H3 :", integrale(hermite(2, x) hermite(3, x) exp(-x^2), x, -infini, infini))
affiche("H1 · H3 :", integrale(hermite(1, x) hermite(3, x) exp(-x^2), x, -infini, infini))
affiche("H2 · H2 :", integrale(hermite(2, x)^2 exp(-x^2), x, -infini, infini))
affiche("sans la cloche, H1 · H3 entre -1 et 1 :", integrale(hermite(1, x) hermite(3, x), x, -1, 1))
```

Les Hermite forment comme des axes perpendiculaires dans l'espace des fonctions : n'importe quelle
forme raisonnable s'écrit comme une combinaison d'ondes d'Hermite, de même qu'une flèche s'écrit
avec ses coordonnées.

## D'où sortent-ils ? D'une corde dans une cuvette

Voici la vraie raison de leur célébrité. Reprenons la corde de la fiche « Les fonctions comme des
vecteurs », mais retenons chacun de ses points vers l'axe par un petit ressort, **d'autant plus
raide qu'on s'éloigne du centre** : raideur x². Au milieu, la corde est libre ; sur les côtés,
elle est plaquée vers l'axe, comme si elle était posée au fond d'une cuvette.

En matrices : la dérivée seconde donne −D (voir cette fiche), et les ressorts ajoutent la matrice
diagonale des x². On cherche les vecteurs propres de −D + X² :

```grapher
n = 200
D = derivee_seconde(n, -6, 6)
X2 = diagonale(echantillon(x^2, x, -6, 6, n))
M = -D + X2
valeurs = valeurs_propres(M)
affiche("valeurs propres :", format(valeurs[1] {décimales: 2}), format(valeurs[2] {décimales: 2}), format(valeurs[3] {décimales: 2}), format(valeurs[4] {décimales: 2}))
forme1 = vecteur_propre(M, 1)
forme2 = vecteur_propre(M, 2)
forme3 = vecteur_propre(M, 3)
trace(forme1 {intervalle: -6 à 6, légende: "1er vecteur propre"})
trace(forme2 {intervalle: -6 à 6, légende: "2e vecteur propre"})
trace(forme3 {intervalle: -6 à 6, légende: "3e vecteur propre"})
```

Personne n'a écrit « hermite » ni « exp » : la matrice retrouve seule les ondes Hₙ(x) e^(−x²/2)
(à la taille et au signe près). Et les valeurs propres sont **1, 3, 5, 7** : des nombres impairs,
**régulièrement espacés**, alors que la corde attachée donnait 1, 4, 9, 16.

Retenez ce résultat. Dans quelques fiches, cette matrice deviendra celle de l'**oscillateur
harmonique quantique** (une particule retenue par un ressort), et ces valeurs propres seront
ses niveaux d'énergie : une échelle aux barreaux parfaitement égaux.

## Dans la vie de tous les jours

- **Les molécules vibrent** : dans une molécule, les atomes sont reliés comme par des ressorts.
  Leurs vibrations suivent les ondes d'Hermite, et les énergies en échelle régulière expliquent
  quelles couleurs de lumière infrarouge elles absorbent. C'est ainsi que le CO₂ retient la
  chaleur dans l'atmosphère.
- **Les lasers** : la tache de lumière d'un faisceau laser a souvent la forme d'une cloche, et
  ses « modes » supérieurs (deux, trois taches) sont des ondes d'Hermite.
- **Le calcul numérique** : pour calculer vite une intégrale avec une cloche, on mesure la
  fonction exactement aux racines d'un Hermite (la méthode de Gauss-Hermite).

## À retenir

- H₀ = 1, H₁ = 2x, puis H₍ₙ₊₁₎ = 2x Hₙ − 2n H₍ₙ₋₁₎ ; `hermite(n, x)`.
- Hₙ est de degré n et a exactement n racines réelles.
- Avec la cloche, Hₙ(x) e^(−x²/2) est une onde à n + 1 bosses qui s'éteint sur les bords.
- Ils sont perpendiculaires à travers la cloche : ∫ Hₘ Hₙ e^(−x²) dx = 0 si m ≠ n.
- Ce sont les vecteurs propres de −D + x² (la corde dans une cuvette), avec les valeurs propres
  1, 3, 5, 7…

## Les pièges classiques

**Oublier la cloche.** Sans e^(−x²), les Hermite ne sont pas perpendiculaires (le dernier calcul
ci-dessus ne donne pas 0), et leurs courbes s'envolent.

**Mélanger les deux familles.** Les probabilistes utilisent une autre version, notée Heₙ, avec
la cloche e^(−x²/2) : He₂ = x² − 1 au lieu de 4x² − 2. Grapher donne celle des physiciens, celle
de l'oscillateur quantique.
