---
titre: Le sinus et l'exponentielle
theme: Nombres complexes
mots:
resume: le sinus et le cosinus viennent d'une exponentielle qui tourne ; d'où sin(i) = i sinh(1), les oscillations qui s'éteignent et les formules de trigonométrie
voir: complexes, trigonometrie, exponentielle, hyperbolique, equations-differentielles, ondes
ordre: 44
---

# Le sinus et l'exponentielle

## L'idée en une phrase

**Le sinus est l'ombre d'une exponentielle qui tourne.** `exp(x)` s'envole, `sin(x)` va et vient :
rien ne semble les rapprocher. C'est un **i** dans l'exposant qui fait passer de l'une à l'autre :
`exp(i x)` ne grandit plus, elle tourne en rond, et sa hauteur est le sinus.

Cette fiche utilise le nombre i (i² = -1) : voir d'abord
[Les nombres complexes](fiche:complexes).

## Pourquoi un i fait tourner

**L'exponentielle avance dans le sens où elle pointe ; avec un i, elle avance sur le côté.** La
dérivée est la vitesse, et c'est là que tout se joue :

| Fonction | Sa vitesse | Ce qui se passe |
|---|---|---|
| exp(x) | exp(x), dans le même sens qu'elle | elle s'éloigne de plus en plus vite |
| exp(-x) | -exp(-x), vers le centre | elle se rapproche de 0 |
| exp(i x) | i exp(i x), tournée d'un quart de tour | elle tourne, à la distance 1 du centre |

Le point `exp(i x)` est donc sur le cercle de rayon 1, à l'angle x. Sa position horizontale est
cos(x), sa hauteur sin(x). C'est la formule d'Euler : `exp(i x) = cos(x) + i sin(x)`.

```grapher
u(t) = exp(i t)
trace(u {ombres: oui, vitesse: oui, couleur: bleu, légende: "exp(i t) : son ombre verticale est sin(t)"})
```

## Le sinus écrit avec des exponentielles

**Deux flèches qui tournent en sens contraire : ce qu'elles ont en commun est le cosinus, ce qui
les sépare est le sinus.** `exp(i x)` tourne dans un sens, `exp(-i x)` dans l'autre. À chaque
instant, l'une est le reflet de l'autre dans l'axe horizontal.

Prenons l'angle x = 1. Les deux flèches sont à la même position horizontale, cos(1) ≈ 0,54, et à
des hauteurs opposées, 0,84 et -0,84 :

```grapher
p = exp(i)
m = exp(-i)
affiche("exp(i)  = ", format(p {décimales: 2}))
affiche("exp(-i) = ", format(m {décimales: 2}))
affiche("leur somme : ", format(p + m {décimales: 2}), "   (deux fois cos(1))")
affiche("leur différence : ", format(p - m {décimales: 2}), "   (2i fois sin(1))")
trace(p {couleur: bleu, légende: "exp(i)"})
trace(m {couleur: orange, légende: "exp(-i)"})
```

En lettres, on écrit la formule d'Euler pour x et pour -x, puis on ajoute ou on retranche :

- en **ajoutant**, les sinus disparaissent : il reste 2 cos(x) ;
- en **retranchant**, les cosinus disparaissent : il reste 2i sin(x).

```grapher
écris(exp(i x) = cos(x) + i sin(x))
écris(exp(-i x) = cos(x) - i sin(x))

écris(cos(x) = (exp(i x) + exp(-i x)) / 2)
écris(sin(x) = (exp(i x) - exp(-i x)) / (2i))
```

Ces formules rappellent celles de cosh et sinh, sans les i :

```grapher
écris(cosh(x) = (exp(x) + exp(-x)) / 2)
écris(sinh(x) = (exp(x) - exp(-x)) / 2)
```

## Le sinus d'un nombre imaginaire

**Un i dans l'exposant fait tourner ; un deuxième i arrête la rotation.** Sur le cercle, « un angle
de i radians » n'a pas de sens. Mais la formule du sinus, elle, accepte n'importe quel nombre :
c'est elle qui dit ce que vaut sin(i).

On remplace x par i. Deux faits servent :

- i × i = -1 : les exposants deviennent -1 et 1, et il n'y a plus de i ;
- 1/i = -i, car i × (-i) = 1.

```grapher
écris(sin(i) = (exp(i * i) - exp(-i * i)) / (2i))
écris(sin(i) = (exp(-1) - exp(1)) / (2i))
écris(sin(i) = -i * (exp(-1) - exp(1)) / 2)
écris(sin(i) = i * (exp(1) - exp(-1)) / 2)
écris(sin(i) = i * sinh(1))

affiche("sin(i) = ", format(sin(i) {décimales: 5}))
affiche("i sinh(1) = ", format(i sinh(1) {décimales: 5}))
```

**Pour le cosinus, la logique est la même : on ajoute au lieu de retrancher.** Et comme on divise
par 2, et non par 2i, il ne reste plus aucun i : cos(i) est un nombre réel.

```grapher
écris(cos(i) = (exp(i * i) + exp(-i * i)) / 2)
écris(cos(i) = (exp(-1) + exp(1)) / 2)
écris(cos(i) = cosh(1))

affiche("cos(i) = ", format(cos(i) {décimales: 5}))
affiche("cosh(1) = ", format(cosh(1) {décimales: 5}))
```

Le même calcul marche pour tous les nombres, avec i x à la place de i :

**sin(i x) = i sinh(x)** et **cos(i x) = cosh(x)**

Le sinus qui oscille et le sinus hyperbolique qui s'envole sont donc la même fonction, regardée
dans deux directions. Ci-dessous, la partie imaginaire de sin(i x) et sinh(x) se superposent ; le
sinus ordinaire, en gris, reste entre -1 et 1.

```grapher
g(x) = sin(i x)
h(x) = sinh(x)
s(x) = sin(x)
trace(g {vue: im, couleur: orange, épaisseur: 6, intervalle: -3 à 3, légende: "partie imaginaire de sin(i x)"})
trace(h {couleur: bleu, style: tirets, intervalle: -3 à 3, légende: "sinh(x)"})
trace(s {couleur: gris, intervalle: -3 à 3, légende: "sin(x)"})
```

C'est aussi pour cela que cos² + sin² = 1 devient cosh² - sinh² = 1 : en remplaçant sin par
i sinh, le carré fait apparaître i² = -1, et le + devient un -.

## Dans la vie de tous les jours

### La voiture qui passe un dos d'âne

Après la bosse, la voiture monte et descend de moins en moins fort. **Une oscillation qui s'éteint,
c'est une seule exponentielle dont l'exposant est complexe** : sa partie réelle dit à quelle
vitesse le mouvement s'éteint, sa partie imaginaire à quelle vitesse il oscille.

`exp((-0.8 + 6i) x) = exp(-0.8 x) × exp(6i x)`

Le premier facteur rétrécit, le second tourne. On regarde la partie réelle :

```grapher
# Hauteur de la caisse (cm) après la bosse, x en secondes
amortisseur = 0.8        # plus grand : le mouvement s'éteint plus vite (3 : bon amortisseur)
ressort = 6              # plus grand : le rebond est plus rapide
hauteur(x) = re(5 exp((-amortisseur + ressort i) x))
enveloppe(x) = 5 exp(-amortisseur x)
trace(hauteur {couleur: bleu, intervalle: 0 à 5, légende: "hauteur de la caisse (cm)"})
trace(enveloppe {couleur: gris, style: tirets, intervalle: 0 à 5, légende: "l'exponentielle qui l'éteint"})
```

Une corde de guitare, une cloche, une balançoire qu'on ne pousse plus suivent la même forme.

### Retrouver les formules de trigonométrie

**Ajouter des angles, c'est multiplier des exponentielles.** Les formules de sin(a + b) et
cos(a + b) n'ont plus à être apprises par cœur : elles sortent d'une multiplication.

`exp(i (a + b)) = exp(i a) × exp(i b)`

À gauche, on lit cos(a + b) + i sin(a + b). À droite, on développe :

`(cos a + i sin a)(cos b + i sin b) = cos a cos b - sin a sin b + i (sin a cos b + cos a sin b)`

Les parties réelles sont égales entre elles, les parties imaginaires aussi :

```grapher
écris(cos(a + b) = cos(a) * cos(b) - sin(a) * sin(b))
écris(sin(a + b) = sin(a) * cos(b) + cos(a) * sin(b))

affiche("sin(0.5 + 0.7) = ", format(sin(0.5 + 0.7) {décimales: 6}))
affiche("par la formule : ", format(sin(0.5) * cos(0.7) + cos(0.5) * sin(0.7) {décimales: 6}))
```

## À retenir

- `exp(i x) = cos(x) + i sin(x)` : une exponentielle avec un i dans l'exposant tourne.
- `cos(x) = (exp(i x) + exp(-i x)) / 2` et `sin(x) = (exp(i x) - exp(-i x)) / (2i)`.
- `sin(i x) = i sinh(x)` et `cos(i x) = cosh(x)` ; pour x = 1, sin(i) = i sinh(1) ≈ 1,1752 i
  et cos(i) = cosh(1) ≈ 1,5431.
- Exposant réel : ça grandit ou ça s'éteint. Exposant imaginaire : ça tourne. Les deux ensemble :
  une oscillation qui grandit ou s'éteint.

## Le piège classique

**Oublier les i de la formule.** `(exp(x) - exp(-x)) / 2` n'est pas sin(x), c'est sinh(x) : sans
les i, plus rien n'oscille.

Autre piège : **croire que le sinus reste toujours entre -1 et 1**. C'est vrai pour les nombres
réels, pas pour les complexes : sin(3i) est à une distance de 10 du centre.

```grapher
affiche("sin(1) = ", format(sin(1) {décimales: 5}))
affiche("(exp(1) - exp(-1)) / 2 = ", format((exp(1) - exp(-1)) / 2 {décimales: 5}), "   (c'est sinh(1))")
affiche("module de sin(3i) : ", format(abs(sin(3i)) {décimales: 5}))
```
