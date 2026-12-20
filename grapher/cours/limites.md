---
titre: Les limites
theme: Analyse
mots: limite
resume: vers quoi se dirige f(x) quand x s'approche d'un nombre ou de l'infini ; le trou dans la courbe, la gauche et la droite, les asymptotes, les courses vers l'infini
voir: fonction, fonctions-par-morceaux, derivee, exponentielle, integrales-infinies
ordre: 10
---

# Les limites

## L'idée en une phrase

**La limite répond à la question : « vers quoi se dirige f(x) quand x s'approche de a ? ». Peu
importe ce qui se passe en a lui-même : c'est l'endroit où mène la route, même s'il manque un
pavé à l'arrivée.**

On l'écrit

lim f(x) quand x → a   (on lit : « limite de f(x) quand x tend vers a »)

et dans Grapher : `limite(f(x), x, a)`. Le bandeau de notation mathématique l'affiche comme au
tableau, avec le « lim » et la flèche en dessous.

## Le trou dans la courbe

Prenons `f(x) = (x² − 1) / (x − 1)`. En x = 1, le calcul donne 0 / 0 : la fonction n'y a **pas
de valeur**. Mais regardons ce qui se passe **tout près** de 1 :

| x | 0,9 | 0,99 | 0,999 | 1 | 1,001 | 1,01 | 1,1 |
|---|---|---|---|---|---|---|---|
| f(x) | 1,9 | 1,99 | 1,999 | **?** | 2,001 | 2,01 | 2,1 |

Des deux côtés, f(x) se rapproche de **2**, aussi près qu'on veut : il suffit de prendre x assez
près de 1. On dit que **la limite de f en 1 vaut 2**. La courbe est une droite avec un seul
point manquant, un trou invisible à l'œil.

```grapher
f(x) = (x^2 - 1) / (x - 1)
affiche("tout près de 1 :", f(999/1000), "et", f(1001/1000))
affiche("la limite en 1 :", limite(f(x), x, 1))
trace(f {couleur: bleu})
```

(Essayez `affiche(f(1))` : Grapher répond que f(1) n'a pas de valeur. La limite, elle, existe.)

Le plus célèbre de ces trous : `sin(x) / x` en 0. Là encore 0 / 0, et pourtant la courbe arrive
tranquillement à **1** des deux côtés.

```grapher
g(x) = sin(x) / x
affiche("sin(x)/x quand x tend vers 0 :", limite(g(x), x, 0))
trace(g {couleur: violet})
```

## À gauche, à droite

Parfois, la route ne mène pas au même endroit selon le côté d'où l'on arrive. Avec `1/x` près
de 0 :

| x | -0,1 | -0,01 | -0,001 | 0 | 0,001 | 0,01 | 0,1 |
|---|---|---|---|---|---|---|---|
| 1/x | -10 | -100 | -1 000 | **?** | 1 000 | 100 | 10 |

Par la droite (x positif qui rapetisse), 1/x grandit sans fin : sa limite est **+∞** (« plus
l'infini »). Par la gauche, elle plonge vers **−∞**. On précise le côté avec `droite` ou
`gauche` ; au tableau, on écrit x → 0⁺ (par la droite) ou x → 0⁻ (par la gauche).

```grapher
inverse(x) = 1/x
affiche("par la droite :", limite(inverse(x), x, 0, droite))
affiche("par la gauche :", limite(inverse(x), x, 0, gauche))
trace(inverse {couleur: rouge})
```

Sans préciser le côté, Grapher répond qu'il n'y a **pas de limite** : les deux côtés ne sont pas
d'accord.

Même chose, sans infini, avec un **saut** : le tarif d'une lettre passe de 1,29 € à 2,58 € au-delà
de 20 g. Juste avant 20 g, on paie 1,29 € ; juste après, 2,58 €.

```grapher
tarif(x) = si(x <= 20, 1.29, 2.58)       # x : le poids en grammes
affiche("juste avant 20 g :", limite(tarif(x), x, 20, gauche), "€")
affiche("juste après 20 g :", limite(tarif(x), x, 20, droite), "€")
trace(tarif {couleur: vert, intervalle: 0 à 40})
```

## Vers l'infini

On peut aussi demander ce que devient f(x) quand x **grandit sans fin** : `limite(f(x), x,
infini)`.

- `exp(-x)` descend vers **0** : la courbe se colle à l'axe sans jamais le toucher.
- `(2x + 1) / (x + 3)` se rapproche de **2** : pour x très grand, le + 1 et le + 3 ne comptent
  plus, il reste 2x / x = 2.

La droite horizontale y = 2, que la courbe frôle de plus en plus près, s'appelle une
**asymptote**. De même, la droite verticale x = 0, que la courbe de 1/x longe en filant vers
l'infini, est une asymptote verticale.

```grapher
h(x) = (2x + 1) / (x + 3)
asymptote(x) = 2
affiche("quand x tend vers l'infini :", limite(h(x), x, infini))
trace(h {couleur: bleu, intervalle: 0 à 60}, asymptote {couleur: gris, style: tirets})
```

## Les courses vers l'infini

Quand deux quantités filent toutes les deux vers l'infini, laquelle gagne ? On le voit avec
la limite de leur **quotient** : s'il tend vers 0, c'est le bas qui gagne.

| Le haut | Le bas | Limite du quotient | Le gagnant |
|---|---|---|---|
| log(x) | x | 0 | x |
| x¹⁰⁰ | exp(x) | 0 | exp(x), même contre x¹⁰⁰ ! |
| exp(x) | x¹⁰⁰ | +∞ | exp(x) |

Le classement, du plus lent au plus rapide : **les logarithmes, puis les puissances, puis les
exponentielles**. Une exponentielle finit toujours par dépasser n'importe quelle puissance, même
si elle est très en retard au début.

```grapher
affiche("log(x) / x :", limite(log(x) / x, x, infini))
affiche("x^100 / exp(x) :", limite(x^100 / exp(x), x, infini))
affiche("exp(x) / x^100 :", limite(exp(x) / x^100, x, infini))
```

## Quand il n'y a pas de limite

`sin(x)` ne se dirige nulle part quand x grandit : elle oscille éternellement entre −1 et 1.
Pas de limite. Plus étrange : `sin(1/x)` près de 0 oscille de plus en plus vite, une infinité de
fois, et n'a pas de limite non plus. Grapher explique pourquoi dans son message.

```grapher
ondule(x) = sin(1/x)
trace(ondule {couleur: orange, intervalle: -0.5 à 0.5})
affiche("essayez : limite(sin(1/x), x, 0)")
```

## À quoi ça sert ?

Les limites sont la fondation de toute l'analyse : on les retrouve dans les fiches suivantes.

- **La dérivée** : la pente en un point est la limite de la pente d'une corde de plus en plus
  courte. Avec un petit pas h : la pente de x² en x = 2 est la limite de ((2 + h)² − 2²) / h
  quand h tend vers 0, soit **4**.
- **Le nombre e** : la limite de (1 + 1/n)ⁿ quand n tend vers l'infini (voir la fiche sur
  l'exponentielle).
- **Les aires jusqu'à l'infini** : on calcule l'aire jusqu'à b, puis sa limite quand b tend vers
  l'infini (voir la fiche sur les intégrales sur un intervalle infini).

```grapher
affiche("pente de x² en 2 :", limite(((2 + h)^2 - 2^2) / h, h, 0))
affiche("le nombre e :", limite((1 + 1/n)^n, n, infini))
```

La variable de la limite peut porter n'importe quel nom : h pour un petit pas, n pour un
compteur.

## Dans la vie de tous les jours

- **Le compteur de vitesse** affiche une limite : la distance parcourue pendant un instant de
  plus en plus court, divisée par cet instant.
- **La perfusion** : un médicament injecté goutte à goutte voit sa concentration monter puis se
  stabiliser à un **plateau**, sa limite. Les médecins règlent le débit pour que ce plateau soit
  la bonne dose.
- **Le café qui refroidit** tend vers la température de la pièce (voir la fiche sur les
  équations différentielles).

```grapher
dose(x) = 10 (1 - exp(-x/3))      # mg/L, x en heures
plateau(x) = 10
affiche("le plateau :", limite(dose(x), x, infini), "mg/L")
trace(dose {couleur: rouge, intervalle: 0 à 20}, plateau {couleur: gris, style: tirets})
```

## À retenir

- `limite(f(x), x, a)` : la valeur dont f(x) s'approche quand x s'approche de a (un nombre,
  `infini` ou `-infini`).
- Elle peut exister même quand f(a) n'existe pas (0 / 0) : seul compte ce qui se passe **autour**
  de a.
- `droite` et `gauche` : en arrivant d'un seul côté. Si les deux côtés ne sont pas d'accord, il
  n'y a pas de limite.
- Une limite peut valoir +∞ ou −∞ (la courbe s'envole) ; une asymptote est une droite que la
  courbe frôle.
- Vers l'infini : logarithmes < puissances < exponentielles.

## Les pièges classiques

**Croire que la limite est la valeur au point.** Souvent elles sont égales, mais pas toujours.
Cette fonction vaut 5 en 0 et x² partout ailleurs : sa valeur en 0 est 5, mais sa limite en 0
est **0**, car autour de 0 elle vaut presque 0.

```grapher
bizarre(x) = si(x == 0, 5, x^2)
affiche("valeur en 0 :", bizarre(0), " ; limite en 0 :", limite(bizarre(x), x, 0))
```

**Traiter l'infini comme un nombre.** +∞ n'est pas un nombre qu'on peut ajouter ou diviser :
« ∞ − ∞ » ou « ∞ / ∞ » n'ont pas de valeur toute faite. Il faut regarder qui gagne la course,
comme plus haut avec x¹⁰⁰ / exp(x).
