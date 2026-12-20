---
titre: L'équation de Schrödinger
theme: Physique
mots:
resume: la loi des ondes de matière ; le hamiltonien devient une matrice, ses valeurs propres sont les seules énergies permises ; la boîte, l'oscillateur, l'effet tunnel, et l'onde qui bouge dans le temps
voir: ondes, energie, valeurs-propres, fonctions-vecteurs, hermite, probabilites, equations-differentielles
ordre: 33
---

# L'équation de Schrödinger

## L'idée en une phrase

**L'équation de Schrödinger est la règle du jeu des ondes de matière : dans un paysage d'énergie
donné, elle ne laisse exister que certaines formes d'onde, comme une corde de guitare ne vibre
que sur certaines notes. Et chacune de ces formes a son énergie : les seules énergies permises.**

Toutes les briques sont prêtes : le hamiltonien (fiche « L'énergie et le hamiltonien »), les
ondes et leur élan (fiche « Les ondes »), la dérivée seconde en matrice (fiche « Les fonctions
comme des vecteurs ») et les valeurs propres. Il ne reste qu'à les assembler.

## De la recette classique à l'équation

Le hamiltonien classique donne l'énergie : H = p²/(2m) + V(x). En 1926, Erwin Schrödinger
applique cette recette à une **onde** ψ(x), la « fonction d'onde » de la particule.

Pour une onde, mesurer l'élan revient à dériver : p ψ = (ħ / i) ψ′ (fiche « Les ondes »). En
le faisant deux fois, p² devient −ħ² fois la dérivée seconde. La recette devient :

H ψ = −(ħ² / 2m) ψ″ + V(x) ψ

Les états où la particule a une énergie bien précise E sont ceux où H se contente de multiplier
l'onde par E :

**−(ħ² / 2m) ψ″(x) + V(x) ψ(x) = E ψ(x)**

C'est l'**équation de Schrödinger** (dite « stationnaire »). On reconnaît un problème de
**valeurs propres** : ψ est un vecteur propre de H, et E sa valeur propre. Dans toute la suite, on
choisit des unités où ħ = 1 et m = 1 : −½ ψ″ + V ψ = E ψ.

## Que signifie ψ ?

ψ n'est pas la particule, ni un objet qu'on peut voir. Son carré **|ψ(x)|²** est une **densité de
probabilité** (voir la fiche « Probabilités et densité ») : là où |ψ|² est grand, on a de bonnes
chances de trouver la particule si on la cherche ; là où il est nul, jamais.

## Première méthode : par tâtonnement

L'équation s'écrit aussi ψ″ = 2 (V(x) − E) ψ : une équation différentielle (voir la fiche « Les
équations différentielles »). Prenons le ressort, V(x) = x²/2, et partons du centre. Faisons
varier E avec le temps t, et regardons l'onde :

```grapher
V(x) = x^2/2
psi''(x) = 2 (V(x) - t) psi(x)     # t joue le rôle de l'énergie E
psi(0) = 1
psi'(0) = 0
animation {durée: 3}
trace(psi)
```

Pour presque toutes les énergies, l'onde **explose** sur les bords, vers le haut ou vers le bas :
une particule ne peut pas être « infiniment loin avec une probabilité infinie ». Mais pour
E = 0,5 exactement (mettez l'animation en pause près de t = 0,5), l'onde se pose gentiment sur
l'axe des deux côtés : c'est un état permis. Le suivant de cette famille est à E = 2,5.

Voilà pourquoi l'énergie est **quantifiée** : ce n'est pas une règle ajoutée, c'est la seule façon
pour l'onde de rester raisonnable.

## Deuxième méthode : la matrice

Tâtonner est long. Mieux : transformons H en matrice, comme dans la fiche « Les fonctions comme
des vecteurs ». La dérivée seconde devient la matrice D, et multiplier par V(x) devient une
matrice diagonale :

H = −D/2 + diagonale des V(x)

```grapher
n = 200
D = derivee_seconde(n, -6, 6)
V = diagonale(echantillon(x^2/2, x, -6, 6, n))
H = -D/2 + V
E = valeurs_propres(H)
affiche("énergies permises :", format(E[1] {décimales: 2}), format(E[2] {décimales: 2}), format(E[3] {décimales: 2}))
fond = vecteur_propre(H, 1)
excite = vecteur_propre(H, 2)
trace(fond {intervalle: -6 à 6, légende: "E = 0,5"}, excite {intervalle: -6 à 6, légende: "E = 1,5"})
```

Les énergies permises de l'**oscillateur quantique** sont **½, 3/2, 5/2…** : une échelle aux
barreaux parfaitement égaux, comme annoncé dans la fiche sur Hermite. Et les ondes sont
exactement les Hₙ(x) e^(−x²/2). Même au plus bas, l'énergie ne vaut pas 0 : la particule ne peut
jamais être parfaitement immobile au fond (c'est l'« énergie du point zéro »).

## La particule dans une boîte

Le cas le plus simple : une particule enfermée entre deux murs infranchissables, en x = 0 et
x = 1, libre entre les deux (V = 0). L'onde doit s'annuler sur les murs : c'est **exactement la
corde de guitare**. Les ondes permises sont sin(π x), sin(2π x), sin(3π x)…, et les énergies
valent n² π² / 2 :

```grapher
n = 150
H = -derivee_seconde(n, 0, 1)/2
E = valeurs_propres(H)
affiche("par la matrice :", format(E[1] {décimales: 3}), format(E[2] {décimales: 3}))
affiche("par la formule π²/2 et 4π²/2 :", format(pi^2/2 {décimales: 3}), format(4pi^2/2 {décimales: 3}))
etat2 = vecteur_propre(H, 2)
densite = diagonale(etat2) etat2      # chaque nombre au carré : la densité de présence
trace(densite {intervalle: 0 à 1, légende: "|ψ|² du 2e état"})
```

La densité du deuxième état a deux bosses et un **nœud** au milieu : la particule peut être à
gauche ou à droite, mais **jamais** au centre. Aucune bille classique ne se comporte ainsi.

(Comme vecteur_propre donne un vecteur de longueur 1, la somme des nombres de densite vaut 1 :
chacun est la probabilité de trouver la particule près de son point.)

## L'effet tunnel

Remplaçons les murs infranchissables par des murs de hauteur finie : V = 0 entre −1 et 1, V = 3
ailleurs. L'état le plus bas a une énergie d'environ 0,6, bien sous le haut des murs. Une bille
classique avec cette énergie resterait coincée entre −1 et 1 (voir le diagramme d'énergie de la
fiche « L'énergie et le hamiltonien »).

```grapher
n = 200
D = derivee_seconde(n, -4, 4)
V = diagonale(echantillon(si(abs(x) < 1, 0, 3), x, -4, 4, n))
H = -D/2 + V
E = valeurs_propres(H)
affiche("énergie la plus basse :", format(E[1] {décimales: 2}), " ; hauteur des murs : 3")
fond = vecteur_propre(H, 1)
murs(x) = si(abs(x) < 1, 0, 0.12)
trace(fond {intervalle: -4 à 4}, murs {couleur: gris, style: tirets, légende: "les murs"})
```

L'onde **déborde dans les murs** : elle ne tombe pas à zéro d'un coup, elle s'éteint
progressivement. Si le mur est mince, elle passe de l'autre côté : la particule peut traverser
un mur qu'elle n'a pas l'énergie de franchir. C'est l'**effet tunnel**.

## L'onde dans le temps

Un état d'énergie E ne reste pas figé : il tourne sur lui-même au rythme de E,
ψ(x, t) = φ(x) e^(−i E t). Mais sa densité |ψ|² ne change pas : c'est pour cela qu'on l'appelle
**stationnaire**.

Mélangeons deux états d'énergies différentes, le fond (E = ½) et le premier excité (E = 3/2) de
l'oscillateur. Ils tournent à des vitesses différentes, et leur somme n'est plus stationnaire :
la densité **se balance** de gauche à droite, comme la bille dans le bol.

```grapher
phi0(x) = exp(-x^2/2)
phi1(x) = sqrt(2) x exp(-x^2/2)
psi(x, t) = (phi0(x) exp(-i t/2) + phi1(x) exp(-3i t/2)) / sqrt(2)
trace(psi {vue: densité, durée: 2pi})
```

Le balancement a la période 2π / (E₂ − E₁) : c'est l'**écart** entre les énergies qui fixe le
rythme. C'est ainsi qu'un atome qui passe d'un niveau à un autre émet une lumière dont la couleur
est fixée par l'écart d'énergie.

## Dans la vie de tous les jours

- **Les couleurs des atomes** : le néon des enseignes, le jaune des lampadaires au sodium, les
  feux d'artifice. Chaque élément a ses niveaux d'énergie, donc ses couleurs, comme une empreinte.
- **Les LED et les lasers** : leur couleur est réglée en fabriquant exactement le bon écart
  d'énergie dans le matériau.
- **La clé USB** : la mémoire flash écrit les bits en faisant passer des électrons par effet
  tunnel à travers une fine couche isolante.
- **Le microscope à effet tunnel** : il « voit » les atomes un à un en mesurant le courant
  d'électrons qui traversent le vide entre une pointe et la surface.

## À retenir

- Équation de Schrödinger : −½ ψ″ + V ψ = E ψ (avec ħ = m = 1) : le hamiltonien appliqué à une
  onde, où l'élan devient une dérivée.
- C'est un problème de valeurs propres : les énergies permises sont les valeurs propres de
  H = −D/2 + diagonale(V).
- |ψ|² est la densité de probabilité de présence.
- Confinée, une particule n'a que des énergies précises : boîte n²π²/2, oscillateur n + ½.
- L'onde déborde là où une bille classique ne pourrait pas aller : effet tunnel.
- Mélanger deux états fait bouger la densité, au rythme de l'écart d'énergie.

## Les pièges classiques

**Croire que la particule est étalée comme l'onde.** Quand on la cherche, on la trouve toujours
en un seul endroit ; |ψ|² dit seulement où elle a des chances d'être.

**Croire que n'importe quelle énergie est possible.** Pour une particule libre, oui ; pour une
particule confinée (dans un atome, une boîte, un ressort), seulement les valeurs propres.

**Prendre ψ négative pour une probabilité négative.** Le signe de ψ (ou son angle, pour un
complexe) ne se voit pas dans |ψ|². Un vecteur propre « tête en bas » est le même état.
