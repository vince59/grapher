---
titre: L'affixe et le plan complexe
theme: Nombres complexes
mots:
resume: l'affixe d'un point est le nombre complexe qui dit où il est ; ce que veut dire un repère orthonormé direct, et comment calculer une distance, un milieu ou un vecteur avec des affixes
voir: complexes, vecteurs, cercle-trigonometrique, sinus-exponentielle
ordre: 44
---

# L'affixe et le plan complexe

## L'idée en une phrase

**L'affixe d'un point, c'est son adresse écrite en un seul nombre.** Pour dire où se trouve un
point, on donne d'habitude deux nombres, ses coordonnées (2, 1). Avec les complexes, un seul
suffit : `2 + i`.

Cette fiche utilise le nombre i et les mots « partie réelle » et « partie imaginaire » : voir
d'abord [Les nombres complexes](fiche:complexes).

## L'affixe d'un point

Le point A de coordonnées (2, 1) a pour affixe `2 + i`. On note cette affixe **z** avec le nom du
point en indice : z_A = 2 + i. Le premier nombre dit de combien on se déplace horizontalement, le
nombre devant i de combien on se déplace verticalement.

| Point | Coordonnées | Affixe |
|---|---|---|
| A | (2, 1) | 2 + i |
| B | (-1, 3) | -1 + 3i |
| C, sur l'axe horizontal | (3, 0) | 3 |
| D, sur l'axe vertical | (0, -2) | -2i |
| O, l'origine | (0, 0) | 0 |

En général, **le point de coordonnées (a, b) a pour affixe a + bi**. Dans l'autre sens, on dit que
A est l'**image** du nombre 2 + i. Le mot est féminin : *une* affixe.

A et z_A ne sont pas la même chose : A est un point, qu'on dessine ; z_A est un nombre, avec lequel
on calcule. Dans Grapher, `place` marque le point à partir de son affixe :

```grapher
z_A = 2 + i
z_B = -1 + 3i
z_C = 3
z_D = -2i
place(z_A {nom: "A"}, z_B {nom: "B"}, z_C {nom: "C"}, z_D {nom: "D"}, 0 {nom: "O", couleur: noir})
```

## Le repère : d'où l'on part, et avec quels pas

**Un repère, c'est un point de départ et deux pas : un pas de côté, un pas vers le haut.** Le point
de départ est l'origine O. Les deux pas sont des flèches, des **vecteurs** (voir la fiche
[Les vecteurs](fiche:vecteurs)), qu'on appelle souvent e₁ et e₂, ou u et v. L'ensemble se note :

```grapher
écris((O, vecteur(e_1), vecteur(e_2)))
```

Aller au point d'affixe `2 + i`, c'est partir de O, faire 2 fois le pas e₁, puis 1 fois le pas e₂.
Le vecteur e₁ a pour affixe **1**, le vecteur e₂ a pour affixe **i** :

```grapher
écris(vecteur(OA) = 2 vecteur(e_1) + vecteur(e_2))
e_1 = 1
e_2 = i
z_A = 2 + i
trace(e_1 {couleur: rouge, épaisseur: 3, légende: "le pas de côté"})
trace(e_2 {couleur: bleu, épaisseur: 3, légende: "le pas vers le haut"})
place(z_A {nom: "A"})
segment(0, 2 {couleur: gris, style: tirets})
segment(2, z_A {couleur: gris, style: tirets})
```

## Orthonormé direct : trois mots, trois conditions

**Deux pas à angle droit, de la même longueur, et rangés dans le bon sens.** Chaque morceau du mot
pose une condition :

| Mot | Condition | Sans elle |
|---|---|---|
| **ortho** | les deux pas sont perpendiculaires | un carré devient un losange penché |
| **normé** | les deux pas ont pour longueur 1, la même unité sur les deux axes | un cercle devient ovale |
| **direct** | de e₁ à e₂, on tourne d'un quart de tour dans le sens inverse des aiguilles d'une montre | la figure est vue dans un miroir |

On dit aussi « orthonormal » : c'est le même mot. Le sens inverse des aiguilles d'une montre
s'appelle le **sens direct**, ou sens trigonométrique : c'est celui dans lequel on compte les
angles sur le [cercle trigonométrique](fiche:cercle-trigonometrique).

Voici un repère qui n'est pas direct. Les deux pas sont perpendiculaires et de longueur 1, mais
pour aller de e₁ à e₂, on tourne dans le sens des aiguilles d'une montre. Il est dit **indirect** :

```grapher
e_1 = 1
e_2 = -i
affiche("longueurs : ", abs(e_1), " et ", abs(e_2))
trace(e_1 {couleur: rouge, légende: "le premier pas"})
trace(e_2 {couleur: bleu, légende: "le second pas, du mauvais côté"})
```

## Pourquoi les complexes en ont besoin

**Le repère est choisi pour que les calculs sur les nombres se voient sur le dessin.** Chaque
condition sert à quelque chose :

- **ortho** et **normé** : la longueur de la flèche de O jusqu'au point d'affixe a + bi se calcule
  par Pythagore, sqrt(a² + b²). C'est le module. Avec des axes penchés ou des unités différentes,
  `abs(z)` ne serait plus la longueur mesurée sur la feuille.
- **direct** : multiplier par i fait tourner d'un quart de tour dans le sens direct. Le pas e₁
  (affixe 1) devient `i × 1 = i` : c'est le pas e₂. Dans un repère indirect, la même
  multiplication tournerait dans l'autre sens, et les arguments se compteraient à l'envers.

```grapher
z_A = 2 + i
z_B = i z_A
affiche("i × (2 + i) = ", z_B)
affiche("longueurs : ", abs(z_A), " et ", abs(z_B))
place(z_A {nom: "A"}, z_B {nom: "B", couleur: bleu}, 0 {nom: "O", couleur: noir})
segment(0, z_A)
segment(0, z_B)
```

## L'unité graphique

**L'unité graphique dit combien mesure un pas sur la feuille.** Un énoncé précise par exemple
« unité graphique : 4 cm » : le nombre 1 se place à 4 cm de O, et tout est agrandi 4 fois.

Pour placer le point d'affixe `1,5 - i`, on compte donc 1,5 × 4 = 6 cm vers la droite, et
1 × 4 = 4 cm vers le bas. Une racine se place avec sa valeur approchée : sqrt(3) ≈ 1,73, donc
1,73 × 4 ≈ 6,9 cm. À l'écran, la taille dépend du zoom : on lit les graduations.

```grapher
unite = 4
z = 1.5 - i
affiche("à droite : ", unite * re(z), " cm ; vers le haut : ", unite * im(z), " cm")
affiche("sqrt(3) : ", format(unite * sqrt(3) {décimales: 1}), " cm")
```

## Calculer avec des affixes

**Arrivée moins départ : une soustraction donne la flèche qui va d'un point à l'autre.** Pour aller
de A (2 + i) à B (-1 + 3i), on calcule `(-1 + 3i) - (2 + i) = -3 + 2i` : 3 pas vers la gauche, 2
vers le haut. C'est l'affixe du vecteur AB. Tout le reste en découle :

| On cherche | On calcule | Avec A et B |
|---|---|---|
| l'affixe du vecteur AB | z_B - z_A | -3 + 2i |
| la distance AB | le module de z_B - z_A | sqrt(9 + 4) = sqrt(13) |
| le milieu de [AB] | (z_A + z_B) / 2 | 0,5 + 2i |

```grapher
z_A = 2 + i
z_B = -1 + 3i
z_I = (z_A + z_B) / 2
affiche("vecteur AB : ", z_B - z_A)
affiche("distance AB : ", abs(z_B - z_A))
affiche("milieu I : ", z_I)
place(z_A {nom: "A"}, z_B {nom: "B"}, z_I {nom: "I", marque: croix, couleur: bleu})
segment(z_A, z_B)
```

## Dans la vie de tous les jours

### Le plan d'une ville

« Le cinéma est à 2 rues à l'est et 1 rue au nord de la gare » : la gare est l'origine, les deux
pas sont « une rue vers l'est » et « une rue vers le nord ». L'affixe du cinéma est 2 + i.
Si quelqu'un comprend « sud » au lieu de « nord », il se retrouve de l'autre côté : il a lu le plan
dans un repère indirect.

### L'écran d'un ordinateur

Sur un écran, l'origine est en haut à gauche et on compte les pixels **vers le bas**. Ce repère
est indirect : un programme qui fait tourner une image avec les formules du cours la voit
tourner dans l'autre sens, et doit changer un signe.

## À retenir

- L'affixe du point (a, b) est le nombre a + bi ; on la note z_A pour le point A.
- Un point de l'axe horizontal a une affixe réelle ; un point de l'axe vertical, une affixe de la
  forme bi.
- Orthonormé direct : deux vecteurs perpendiculaires, de longueur 1, et on passe du premier au
  second par un quart de tour dans le sens inverse des aiguilles d'une montre.
- Vecteur AB : z_B - z_A. Distance AB : son module. Milieu : (z_A + z_B) / 2.
- `place(z_A {nom: "A"})` marque un point, `segment(z_A, z_B)` relie deux points, `trace(z)`
  dessine une flèche depuis l'origine.

## Le piège classique

**Soustraire dans le mauvais sens.** L'affixe du vecteur AB est z_B - z_A : l'arrivée d'abord. Le
calcul z_A - z_B donne le vecteur BA, de la même longueur, mais qui pointe dans l'autre sens. La
distance n'y voit rien, le vecteur si :

```grapher
z_A = 2 + i
z_B = -1 + 3i
affiche("z_B - z_A = ", z_B - z_A, " ; longueur ", abs(z_B - z_A))
affiche("z_A - z_B = ", z_A - z_B, " ; longueur ", abs(z_A - z_B))
```

Autre piège : l'affixe de D (0, -2) est **-2i**, et non -2. Sans le i, le point se retrouve sur
l'axe horizontal.
