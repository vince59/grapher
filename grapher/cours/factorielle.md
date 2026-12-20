---
titre: La factorielle
theme: Dénombrement
mots: factorielle
resume: le nombre de façons de ranger des objets les uns derrière les autres : 5! = 1 × 2 × 3 × 4 × 5 = 120
voir: arrangement, combinaison, fonction, exponentielle
ordre: 17
---

# La factorielle

## L'idée en une phrase

La **factorielle** de n, notée **n!** (« factorielle n »), est le produit de tous les entiers de
1 à n : 5! = 1 × 2 × 3 × 4 × 5 = 120. Elle compte **de combien de façons on peut ranger n objets**
les uns derrière les autres.

## Pourquoi un produit ?

Rangeons trois livres A, B et C sur une étagère. Pour la première place, on a **3** choix. Une
fois ce livre posé, il en reste **2** pour la deuxième place, puis **1** seul pour la dernière.
En tout : 3 × 2 × 1 = 6 rangements.

L'arbre ci-dessous montre tous les choix : **3 branches** au départ (le livre de la première
place), puis **2** au bout de chacune, puis **1**. Chaque chemin, de gauche à droite, est un
rangement.

![L'arbre des choix pour ranger 3 livres A, B et C : 3 choix pour la 1re place, 2 pour la 2e, 1 pour la 3e, soit 6 rangements](images/factorielle.png)

ABC, ACB, BAC, BCA, CAB, CBA : on les retrouve tous. Avec un livre de plus, chacun de ces 6
rangements peut commencer par 4 livres différents : 4 × 6 = 24 = 4!.

Dans Grapher, on écrit `5!` ou `factorielle(5)`.

## Dans la vie de tous les jours

### L'arrivée d'une course

Dix coureurs prennent le départ. L'ordre d'arrivée peut se produire de 10! façons : plus de
3 millions et demi. Pour le **podium** seulement, on s'arrête après trois places :
10 × 9 × 8 = 720 podiums possibles, c'est-à-dire 10! / 7! (on retire les 7 places qui ne
comptent pas). Grapher le calcule directement avec `arrangement(10, 3)` : voir la fiche sur
les **arrangements**.

### Le jeu de cartes

Un jeu de 52 cartes bien mélangé est rangé dans l'un des **52!** ordres possibles : un nombre à
68 chiffres. Si chaque humain avait mélangé un jeu par seconde depuis le big bang, on serait
encore très loin de les avoir tous vus : chaque mélange sérieux produit, très
probablement, un ordre que personne n'a jamais tenu en main.

### Le loto

Au loto, on coche 5 numéros parmi 49. Ici l'**ordre ne compte pas** : cocher 3 puis 7, c'est
comme cocher 7 puis 3. On compte d'abord les tirages dans l'ordre (49 × 48 × 47 × 46 × 45),
puis on divise par les 5! façons de ranger les 5 numéros cochés. Cela donne la formule des
**combinaisons** : 49! / (5! × 44!), que Grapher calcule directement avec
`combinaison(49, 5)` : voir la fiche sur les **combinaisons**.

```grapher
affiche("rangements de 3 livres : ", 3!)
affiche("ordres d'arrivée de 10 coureurs : ", format(10! {milliers: oui}))
affiche("podiums possibles : ", 10! / 7!, " = ", arrangement(10, 3))
affiche("mélanges d'un jeu de 52 cartes : ", 52!)
affiche("grilles de loto (5 numéros parmi 49) : ", format(combinaison(49, 5) {milliers: oui}))
```

## Une croissance foudroyante

La factorielle grandit encore plus vite que l'exponentielle : 2^n multiplie toujours par 2,
alors que n! multiplie par des nombres de plus en plus grands (×10, puis ×11, puis ×12…).
`10!` dépasse 3 millions, `20!` dépasse 2 milliards de milliards, et `70!` a plus de 100
chiffres.

```grapher
f(x) = x!
puissance(x) = 2^x
carre(x) = x^2
affiche("10! = ", format(10! {milliers: oui}), " ; 2^10 = ", 2^10, " ; 10^2 = ", 10^2)
affiche("20! = ", format(20! {milliers: oui}))
trace(f {couleur: rouge, légende: "x! : on multiplie par de plus en plus"})
trace(puissance {couleur: vert, légende: "2^x : on multiplie toujours par 2"})
trace(carre {couleur: gris, style: tirets, légende: "x^2"})
```

## Pour les curieux : la factorielle entre les entiers

Ranger 2,5 livres n'a pas de sens, et pourtant la courbe de `x!` est continue : entre les
entiers, Grapher utilise la **fonction Gamma**, qui prolonge la factorielle de façon naturelle
(x! = Γ(x + 1)). Par exemple, (1/2)! vaut `sqrt(pi)/2` ≈ 0,886 : π apparaît là où on ne
l'attendait pas ! Aux entiers négatifs (-1, -2…), la factorielle n'existe pas : la courbe y
part vers l'infini.

```grapher
affiche("(1/2)! = ", format((1/2)! {décimales: 4}), " et sqrt(pi)/2 = ", format(sqrt(pi)/2 {décimales: 4}))
```

## À retenir

- n! = 1 × 2 × … × n : le nombre de façons de ranger n objets.
- Pour ranger seulement k objets parmi n : n! / (n - k)! = `arrangement(n, k)`. Si l'ordre ne
  compte pas, on divise encore par k! : n! / (k! (n - k)!) = `combinaison(n, k)`.
- La factorielle grandit plus vite que n'importe quelle exponentielle.
- `5!` et `factorielle(5)` s'écrivent indifféremment.

## Les pièges classiques

**0! vaut 1, et non 0.** Il y a exactement une façon de ranger zéro objet : ne rien faire. Et
la règle n! = n × (n - 1)! l'impose : 1! = 1 × 0!, donc 0! = 1.

**Le ! ne porte que sur ce qui le précède immédiatement.** `2*3!` vaut 2 × 6 = 12, alors que
`(2*3)!` vaut 6! = 720. Comme pour `^`, mettez des parenthèses en cas de doute.

**Pas de `!!`.** Pour la factorielle d'une factorielle, écrivez `(3!)!` = 6! = 720. Grapher
refuse `3!!`, car en mathématiques cette écriture désigne autre chose (la « double
factorielle », 3 × 1).

```grapher
affiche("0! = ", 0!)
affiche("2*3! = ", 2*3!, " mais (2*3)! = ", (2*3)!)
affiche("(3!)! = ", (3!)!)
```
