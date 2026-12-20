---
titre: Les vecteurs
theme: Matrices
mots: norme, scalaire
resume: une flèche qu'on peut faire glisser, mettre bout à bout, étirer ou retourner ; sa longueur, et le produit scalaire qui dit si deux flèches sont perpendiculaires
voir: matrice, produit-matriciel, valeurs-propres, complexes
ordre: 18
---

# Les vecteurs

## L'idée en une phrase

**Un vecteur est un déplacement : « 3 pas à droite, 4 pas vers le haut ». On le dessine comme
une flèche, qu'on peut faire glisser où l'on veut sans changer de vecteur, mettre bout à bout
avec une autre, étirer ou retourner.**

## Une flèche, deux nombres

Le vecteur `u = [3; 4]` dit : **3 vers la droite, 4 vers le haut**. Ses deux nombres sont ses
**coordonnées**, écrites l'une sous l'autre (on lit u₁ = 3, u₂ = 4 ; dans Grapher, `u[1]` et
`u[2]`). Dans la notation mathématique, on met une petite flèche sur son nom : u⃗.

Ce qui compte, c'est le déplacement, pas l'endroit d'où l'on part : « 3 pas à droite, 4 vers le
haut » est le même ordre, qu'on soit sur la place du village ou devant la boulangerie. Une
flèche qu'on fait glisser sans la tourner reste donc **le même vecteur**. `trace(u)` la dessine
partant de l'origine ; la propriété `départ` la fait partir d'ailleurs.

```grapher
u = [3; 4]
trace(u {couleur: rouge, légende: "u depuis l'origine"})
ailleurs = u
trace(ailleurs {départ: [-5; -2], couleur: rouge, style: tirets, légende: "le même u, ailleurs"})
affiche("u[1] =", u[1], " u[2] =", u[2])
```

## Additionner : bout à bout

**Ajouter deux vecteurs, c'est faire un déplacement puis l'autre.** On pose la seconde flèche au
bout de la première ; la somme va du départ de la première au bout de la seconde. Le calcul se
fait coordonnée par coordonnée :

`[1; 2] + [3; -1] = [1 + 3; 2 + (-1)] = [4; 1]`

```grapher
u = [1; 2]
v = [3; -1]
s = u + v
trace(u {couleur: rouge, légende: "u"})
trace(v {départ: u, couleur: bleu, légende: "v, posé au bout de u"})
trace(s {couleur: vert, épaisseur: 3, légende: "u + v"})
affiche("u + v =", s)
```

Faire v puis u mène au même endroit : **u + v = v + u**. Les deux chemins forment un
parallélogramme, dont u + v est la diagonale.

Soustraire, c'est ajouter l'opposé : **u − v** est la flèche qui va **du bout de v au bout de
u**. Sa longueur est donc la distance entre les deux pointes.

## Multiplier par un nombre : étirer, retourner

**Multiplier un vecteur par un nombre, c'est l'étirer sans le faire tourner.** Chaque
coordonnée est multipliée : `2 [1; 2] = [2; 4]`.

| Le nombre | La flèche |
|---|---|
| 2 | deux fois plus longue, même sens |
| 0,5 | deux fois plus courte |
| −1 | même longueur, **sens opposé** |
| −2 | deux fois plus longue, et retournée |
| 0 | réduite à un point : le **vecteur nul** [0; 0] |

Dans tous les cas, la flèche reste sur **la même droite**. Deux vecteurs dont l'un est un
multiple de l'autre ont **la même direction** (on dit qu'ils sont **colinéaires**) : [1; 2],
[2; 4] et [−3; −6] sont tous sur la même droite. C'est l'idée qui servira pour les valeurs
propres : une matrice qui ne fait qu'étirer une flèche la laisse sur sa droite.

```grapher
u = [1; 2]
double = 2 u
moitie = u / 2
oppose = -u
trace(double {couleur: gris, légende: "2u"}, u {couleur: rouge, épaisseur: 3, légende: "u"})
trace(moitie {couleur: vert, épaisseur: 3, légende: "u / 2"}, oppose {couleur: bleu, légende: "-u"})
```

On ne peut pas, en revanche, ajouter un nombre à un vecteur (`u + 1` n'a pas de sens : ajouter
1 à quoi, à droite ou en haut ?) ni multiplier deux vecteurs entre eux comme deux nombres :
`u v` est refusé. Pour « multiplier » deux flèches, il y a le produit scalaire, plus bas.

## La norme : la longueur d'une flèche

Le vecteur `[3; 4]` est un déplacement : **3 pas vers la droite, puis 4 pas vers le haut**. Sa
**norme**, notée ‖u⃗‖, est la distance à vol d'oiseau entre le départ et l'arrivée : la longueur
de la flèche.

Les deux déplacements et la flèche forment un **triangle rectangle** : l'angle droit est au coin
où l'on tourne. La flèche est le grand côté (l'hypoténuse), et **Pythagore** dit :

`longueur² = 3² + 4² = 9 + 16 = 25`, donc `longueur = sqrt(25) = 5`

En général, pour un vecteur `[a; b]` : **norme = sqrt(a² + b²)**. On met chaque coordonnée au
carré, on additionne, on prend la racine carrée. Les signes ne comptent pas (un carré est
toujours positif) : `[-3; 4]` a aussi une norme de 5, c'est la même flèche tournée vers la gauche.

```grapher
fleche(t) = [3t, 4t]            # de (0, 0) à (3, 4)
droite(t) = [3t, 0]             # 3 pas vers la droite
haut(t) = [3, 4t]               # puis 4 pas vers le haut
trace(droite {début: 0, fin: 1, couleur: gris, style: tirets, légende: "3"})
trace(haut {début: 0, fin: 1, couleur: gris, style: tirets, légende: "4"})
trace(fleche {début: 0, fin: 1, épaisseur: 3, couleur: rouge, légende: "la flèche : sqrt(3² + 4²) = 5"})
affiche("norme([3; 4]) = ", norme([3; 4]), " = sqrt(3^2 + 4^2) = ", sqrt(3^2 + 4^2))
affiche("norme([-3; 4]) = ", norme([-3; 4]))
```

Un vecteur de norme 1 est dit **unitaire** : il ne sert qu'à indiquer une direction. Pour en
fabriquer un, on divise un vecteur par sa norme : `u / norme(u)`.

## Le produit scalaire : deux flèches vont-elles dans le même sens ?

**Le produit scalaire de deux flèches est un nombre qui dit à quel point elles vont dans le même
sens : grand et positif si elles vont ensemble, nul si elles sont perpendiculaires, négatif si
elles s'opposent.**

On multiplie les coordonnées deux à deux, puis on additionne :

`scalaire([a; b], [c; d]) = a c + b d`, noté u⃗ · v⃗.

| u | v | u · v | Les flèches |
|---|---|---|---|
| [1; 0] | [3; 0] | 3 | même sens |
| [1; 2] | [−2; 1] | 1 × (−2) + 2 × 1 = **0** | **perpendiculaires** |
| [1; 0] | [−2; 0] | −2 | sens opposés |

```grapher
u = [1; 2]
v = [-2; 1]
w = [3; 1]
trace(u {couleur: rouge, légende: "u"}, v {couleur: bleu, légende: "v (perpendiculaire)"})
trace(w {couleur: vert, légende: "w"})
affiche("u · v =", scalaire(u, v), " : perpendiculaires")
affiche("u · w =", scalaire(u, w), " : à peu près dans le même sens")
```

Deux propriétés utiles :

- **Le produit scalaire d'un vecteur avec lui-même est le carré de sa longueur** :
  u⃗ · u⃗ = a² + b² = ‖u⃗‖². C'est Pythagore à nouveau.
- **Il dit de combien une flèche avance dans une direction choisie.** Vous faites le
  déplacement `[3; 4]` : 3 pas vers l'est, 4 vers le nord. De combien vous êtes-vous rapproché
  de l'est ? On prend la flèche `[1; 0]`, qui pointe vers l'est et mesure 1 pas, et on calcule
  `scalaire([3; 4], [1; 0]) = 3 × 1 + 4 × 0 = 3` : les 4 pas vers le nord ne comptent pas,
  ils sont perpendiculaires à l'est. Vers le nord, avec `[0; 1]`, on trouve 4.

  La flèche de direction doit mesurer **1** (être unitaire) : avec `[2; 0]`, qui pointe aussi
  vers l'est, on trouverait 6, le double, car le résultat est multiplié par sa longueur.
  C'est ce calcul qui dit quelle part de l'effort fait avancer une valise (voir plus bas).

```grapher
u = [3; 4]
affiche("u · u =", scalaire(u, u), " et norme(u)² =", norme(u)^2)
affiche("vers l'est :", scalaire(u, [1; 0]), "; vers le nord :", scalaire(u, [0; 1]))
affiche("avec [2; 0], trop longue :", scalaire(u, [2; 0]))
```

## Plus de deux coordonnées

Rien n'oblige à s'arrêter à deux nombres. `[1; 2; 3]` est un déplacement dans l'espace (largeur,
profondeur, hauteur). Un vecteur peut aussi avoir 200 coordonnées : on ne le dessine plus, mais
on l'additionne, on l'étire, on calcule sa norme et ses produits scalaires exactement de la
même façon.

```grapher
a = [1; 2; 3]
b = [4; 5; 6]
affiche("a + b =", a + b, " ; a · b =", scalaire(a, b), " ; ‖a‖ =", norme(a))
```

C'est ainsi qu'on représentera une fonction ψ(x) en physique : par la liste de ses valeurs en
200 points, c'est-à-dire un vecteur à 200 coordonnées.

## Dans la vie de tous les jours

- **La promenade** : en ville, vous marchez 300 m vers l'est puis 400 m vers le nord. Vous avez
  marché 700 m, mais vous n'êtes qu'à **500 m** de votre point de départ à vol d'oiseau : c'est
  la norme du déplacement `[300; 400]`. La différence, c'est le détour.
- **Le vent et l'avion** : un avion qui vole à 800 km/h vers l'est dans un vent de 100 km/h vers
  le nord avance selon la somme des deux flèches.

### La valise à roulettes

Vous tirez une valise par sa poignée. La poignée est penchée : votre main tire **vers l'avant
et vers le haut** à la fois. On peut découper cet effort en deux morceaux :

- un morceau **vers l'avant**, qui fait rouler la valise ;
- un morceau **vers le haut**, qui soulève un peu la valise mais ne la fait pas avancer d'un
  centimètre.

Disons que votre effort est la flèche `[30; 40]` : 30 vers l'avant, 40 vers le haut. Seuls les
30 « vers l'avant » servent à avancer. Le produit scalaire calcule justement ce morceau utile :
on le fait avec la flèche `[1; 0]`, qui indique le sens de la marche (une flèche de longueur 1,
tout droit vers l'avant).

`scalaire([30; 40], [1; 0]) = 30 × 1 + 40 × 0 = 30`

| Comment vous tirez | Votre effort | Ce qui fait avancer |
|---|---|---|
| poignée penchée | [30; 40] | 30 |
| tout droit vers l'avant | [50; 0] | 50 : tout l'effort sert |
| tout droit vers le haut | [0; 50] | **0** : vous soulevez la valise, elle ne roule pas |

Tirer vers le haut ne sert à rien pour avancer, parce que cet effort est **perpendiculaire** au
sens de la marche : c'est le produit scalaire nul.

```grapher
effort = [30; 40]
avant = [30; 0]
haut = [0; 40]
trace(effort {couleur: rouge, épaisseur: 3, légende: "votre effort [30; 40]"})
trace(avant {couleur: vert, légende: "ce qui fait avancer : 30"})
trace(haut {départ: avant, couleur: gris, style: tirets, légende: "ce qui soulève : 40"})
affiche("avance :", scalaire(effort, [1; 0]), "; en tirant vers le haut :", scalaire([0; 50], [1; 0]))
```

## À retenir

- Un vecteur est un déplacement : une flèche qu'on peut faire glisser. `[3; 4]` : 3 à droite,
  4 vers le haut.
- **Addition** : bout à bout, coordonnée par coordonnée. **Multiplication par un nombre** :
  étirer (et retourner si le nombre est négatif), sans changer de droite.
- **Norme** : la longueur, sqrt(a² + b²).
- **Produit scalaire** `scalaire(u, v)` : a c + b d ; nul quand les flèches sont
  perpendiculaires ; u · u = ‖u‖².

## Le piège classique

**Croire que le produit scalaire donne un vecteur.** Il donne un **nombre**. `scalaire([1; 2],
[3; 4])` vaut 11, pas [3; 8] : on additionne les produits.
