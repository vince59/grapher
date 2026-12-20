---
titre: Les ondes
theme: Physique
mots:
resume: une forme qui voyage sans que la matière voyage ; longueur d'onde, superposition, ondes stationnaires, l'onde complexe exp(i k x), et la matière qui est aussi une onde
voir: trigonometrie, complexes, derivee, fonctions-vecteurs, energie
ordre: 31
---

# Les ondes

## L'idée en une phrase

**Une onde est une forme qui voyage, sans que la matière voyage avec elle : dans une ola au
stade, chaque spectateur se lève et se rassoit sur place, et pourtant la vague fait le tour des
tribunes.**

Les vagues de la mer, le son, la lumière, le wifi, la corde de guitare : tous sont des ondes. Et,
on le verra à la fin, la matière aussi.

## Une onde qui avance

La forme la plus simple est une sinusoïde (voir la fiche « Sinus, cosinus et tangente ») qui se
décale avec le temps t :

onde(x, t) = sin(k x − ω t)

- **k** dit à quelle vitesse l'onde ondule dans l'espace. La distance entre deux crêtes est la
  **longueur d'onde** : λ = 2π / k.
- **ω** (oméga) dit à quelle vitesse elle ondule dans le temps, en un point fixe. Le temps entre
  deux crêtes qui passent est la **période** : T = 2π / ω.
- La crête avance à la vitesse ω / k.

Lancez l'animation : la forme glisse vers la droite.

```grapher
onde(x, t) = sin(2x - 3t)      # k = 2 : λ = π ; ω = 3 : vitesse 3/2
trace(onde {durée: 2pi/3})
```

## Additionner des ondes : la superposition

Deux ondes au même endroit **s'additionnent** simplement. Là où deux crêtes se rencontrent, elles
se renforcent ; là où une crête rencontre un creux, elles s'annulent. C'est l'**interférence**,
qui produit les reflets irisés d'une bulle de savon ou le silence au centre d'un casque
antibruit.

Un cas célèbre : deux ondes identiques qui vont **en sens contraires**, comme sur une corde
pincée dont les vagues rebondissent aux deux bouts. Leur somme ne voyage plus : elle monte et
descend sur place, avec des points qui ne bougent jamais (les **nœuds**). C'est une **onde
stationnaire** : exactement les modes de la corde de guitare (voir la fiche « Les fonctions
comme des vecteurs »).

```grapher
aller(x, t) = sin(2x - 3t)
retour(x, t) = sin(2x + 3t)
total(x, t) = aller(x, t) + retour(x, t)
trace(aller {couleur: gris, durée: 2pi/3}, retour {couleur: gris}, total {couleur: rouge, épaisseur: 3})
```

## L'onde complexe

Les physiciens préfèrent souvent une onde **complexe** :

ψ(x) = e^(i k x) = cos(k x) + i sin(k x)

(voir la fiche « Les nombres complexes »). En chaque point, c'est une flèche de longueur 1 qui
tourne avec x. Sa partie réelle est un cosinus, sa partie imaginaire un sinus, **décalé d'un
quart de longueur d'onde**. Et sa longueur, |ψ|, vaut 1 partout : l'onde est la même partout,
seul l'angle de la flèche change.

```grapher
psi(x) = exp(2i x)
trace(psi)
affiche("|psi(1)|² =", abs(psi(1))^2, " ; |psi(5)|² =", abs(psi(5))^2)
```

## Dériver une onde : multiplier par i k

Voici la propriété qui rend l'onde complexe si précieuse. Dérivons-la :

(e^(i k x))′ = i k · e^(i k x)

**Dériver l'onde revient à la multiplier par le nombre i k** : elle garde exactement sa forme.
Autrement dit, l'onde complexe est un **vecteur propre de la dérivée**, avec la valeur propre
i k. Et en dérivant deux fois : ψ″ = (i k)² ψ = −k² ψ.

```grapher
psi(x) = exp(2i x)
affiche(psi')
affiche("psi'' / psi =", psi''(x) / psi(x))
```

Le nombre k se lit donc directement **en dérivant** : une onde qui ondule vite (grand k, petite
longueur d'onde) a une grande dérivée.

## La matière est aussi une onde

En 1924, Louis de Broglie propose une idée folle : un électron, une balle, n'importe quelle
particule est aussi une onde. Sa longueur d'onde est liée à son **élan** p (voir la fiche
« L'énergie et le hamiltonien ») :

**p = ħ k**   (soit λ = h / p)

où ħ (« h barre ») est une toute petite constante de la nature, ħ ≈ 1,05 × 10⁻³⁴. Pour une balle
de tennis, la longueur d'onde est si minuscule qu'on ne la voit jamais. Pour un électron, elle
est de la taille d'un atome : et en 1927, on a observé des électrons **interférer** comme des
vagues.

Rapprochez les deux dernières parties : l'élan est ħ k, et dériver l'onde la multiplie par i k.
Donc, pour une onde, **mesurer l'élan revient à dériver** (et à multiplier par ħ / i). C'est la
clé de la fiche suivante, sur l'équation de Schrödinger.

## Dans la vie de tous les jours

- **Le son** : des ondes de pression dans l'air. La hauteur d'une note est sa fréquence ; le la du
  diapason vibre 440 fois par seconde.
- **La lumière** : une onde électromagnétique ; sa longueur d'onde fait sa couleur (environ
  0,4 millième de millimètre pour le violet, 0,7 pour le rouge).
- **Le casque antibruit** : il produit l'onde opposée au bruit, et la somme s'annule.
- **Le microscope électronique** : les électrons ont une longueur d'onde bien plus petite que la
  lumière, et montrent donc des détails bien plus fins, jusqu'aux atomes.

## À retenir

- Une onde : une forme qui voyage ; sin(k x − ω t), longueur d'onde 2π / k, période 2π / ω.
- Les ondes s'additionnent : interférences ; deux ondes opposées font une onde stationnaire.
- L'onde complexe e^(i k x) : partie réelle et imaginaire décalées d'un quart d'onde, |ψ| = 1.
- Dériver e^(i k x), c'est multiplier par i k : l'onde est un vecteur propre de la dérivée.
- La matière est une onde, d'élan p = ħ k : l'élan se mesure en dérivant.

## Le piège classique

**Croire que la matière de l'onde voyage.** Dans une vague, l'eau monte et descend presque sur
place ; un bouchon posé dessus ne part pas avec la vague. C'est l'énergie et la forme qui
voyagent.
