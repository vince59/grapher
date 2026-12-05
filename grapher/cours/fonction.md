---
titre: Qu'est-ce qu'une fonction ?
theme: Fonctions
mots:
resume: une machine qui, à chaque nombre qu'on lui donne, associe un seul résultat
voir: fonctions-usuelles, derivee, courbes-parametrees, exponentielle, trigonometrie
ordre: 1
---

# Qu'est-ce qu'une fonction ?

## L'idée en une phrase

Une fonction est **une machine** : on lui donne un nombre, elle rend **un seul** résultat,
toujours le même pour le même nombre. On écrit `f(x)` : « ce que la machine f rend quand on
lui donne x ».

## Dans la vie de tous les jours

### Le prix d'une course en taxi

Un taxi facture 4 € de prise en charge, puis 1,50 € par kilomètre. Le prix dépend de la
distance, et d'elle seule : pour 10 km, c'est toujours 4 + 1,50 × 10 = 19 €.

C'est une fonction : on lui donne la distance x, elle rend le prix.

`prix(x) = 4 + 1.5 x`

- **x** est ce qu'on donne : la distance, en km. On l'appelle la *variable*.
- **prix(x)** est ce qu'on obtient : le prix, en €.
- La **courbe** montre tous les résultats d'un coup : pour chaque distance en bas, le prix en
  hauteur.

```grapher
# Prix d'une course : 4 € + 1,50 € par km
prix(x) = 4 + 1.5 x
affiche("10 km : ", prix(10), " €")
affiche("25 km : ", prix(25), " €")
trace(prix {couleur: orange, légende: "prix en € selon la distance en km"})
```

### Des machines qui s'enchaînent

Le chauffeur ajoute 10 % de pourboire au prix. On branche une deuxième machine à la sortie
de la première : on calcule le prix, puis le prix avec pourboire. C'est une **composition** :
`total(x) = 1.1 prix(x)`.

### Une recette qui ne donne pas une fonction

« Quel jour sommes-nous si la température est de 15 °C ? » n'a pas de réponse unique :
beaucoup de jours font 15 °C. Une fonction exige **un seul** résultat par entrée. En
revanche, « quelle température faisait-il tel jour ? » est bien une fonction du jour.

```grapher
prix(x) = 4 + 1.5 x
total(x) = 1.1 prix(x)        # le prix, puis le pourboire
affiche("10 km avec pourboire : ", format(total(10) {décimales: 2}), " €")
trace(prix {couleur: orange}, total {couleur: vert, légende: "avec 10 % de pourboire"})
```

## À essayer

Changez la prise en charge (le 4) ou le prix au kilomètre (le 1.5) : la droite monte, descend
ou pivote. Le nombre seul (4) est la **hauteur au départ**. Le nombre devant x (1.5) est la
**pente** : de combien le prix monte quand on fait un kilomètre de plus.

```grapher
prise = 4
tarif = 1.5
prix(x) = prise + tarif x
trace(prix {légende: "modifiez prise et tarif"})
affiche("pour 0 km : ", prix(0), " €  (la prise en charge)")
affiche("1 km de plus coûte : ", prix(11) - prix(10), " €  (le tarif)")
```

## À retenir

- Une fonction associe à chaque x **un seul** résultat f(x).
- Sa courbe montre tous les résultats : x se lit en bas, f(x) en hauteur.
- On peut **enchaîner** des fonctions : la sortie de l'une devient l'entrée de l'autre.
- Le nom de la variable n'a pas d'importance : `prix(x)` et `prix(d)` décrivent la même machine.

## Le piège classique

**Croire que f(2x) = 2 f(x).** Doubler la distance ne double pas le prix du taxi, à cause de la
prise en charge : 10 km coûtent 19 €, mais 20 km coûtent 34 €, pas 38 €.

```grapher
prix(x) = 4 + 1.5 x
affiche("prix(20) = ", prix(20), " ; 2 prix(10) = ", 2 prix(10))
```
