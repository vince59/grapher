---
titre: Les arrangements
theme: Dénombrement
mots: arrangement
resume: choisir k objets parmi n et les ranger dans un ordre : le podium d'une course, un code aux chiffres tous différents
voir: factorielle, combinaison
ordre: 18
---

# Les arrangements

## L'idée en une phrase

Un **arrangement** consiste à choisir k objets parmi n **et à les ranger dans un ordre** : premier,
deuxième, troisième… `arrangement(n, k)` compte de combien de façons on peut le faire.

## Le podium

Dix coureurs prennent le départ, et seules les trois premières places comptent. Pour la
**médaille d'or**, 10 coureurs sont possibles. Une fois l'or attribué, il en reste **9** pour
l'argent, puis **8** pour le bronze :

10 × 9 × 8 = 720 podiums possibles = `arrangement(10, 3)`.

On multiplie autant de nombres qu'il y a de places (ici 3), en partant de n et en descendant de
1 à chaque fois : chaque place occupée retire un candidat pour les suivantes.

## Dans la vie de tous les jours

- **Le tiercé** : parier sur les 3 premiers chevaux d'une course de 20, **dans l'ordre**. Il y a
  `arrangement(20, 3)` = 6 840 tiercés possibles : un seul est gagnant dans l'ordre.
- **Le bureau d'une association** : dans un club de 30 membres, on élit un président, un
  trésorier et un secrétaire. Les rôles sont différents, donc l'ordre compte :
  `arrangement(30, 3)` = 24 360 bureaux possibles.
- **Un code aux chiffres tous différents** : 4 chiffres pris parmi les 10, sans en répéter
  aucun : `arrangement(10, 4)` = 5 040 codes.

```grapher
affiche("podiums (3 places, 10 coureurs) : ", arrangement(10, 3))
affiche("tiercés (20 chevaux) : ", format(arrangement(20, 3) {milliers: oui}))
affiche("bureaux (30 membres) : ", format(arrangement(30, 3) {milliers: oui}))
affiche("codes de 4 chiffres différents : ", format(arrangement(10, 4) {milliers: oui}))
podiums(x) = arrangement(x, 3)       # podiums possibles avec x coureurs
trace(podiums {couleur: orange, légende: "podiums possibles selon le nombre de coureurs"})
```

Sur la courbe, ajouter des coureurs fait vite grimper le nombre de podiums : avec 20 coureurs,
il y en a déjà 6 840.

## Le lien avec la factorielle

**Un arrangement, c'est le début d'une factorielle : on commence le même produit, mais on
s'arrête avant d'arriver à 1.**

Pour ranger les 10 coureurs, il faut aller jusqu'au bout :

10! = **10 × 9 × 8** × 7 × 6 × 5 × 4 × 3 × 2 × 1

Pour le podium, on garde les 3 premiers facteurs (10 × 9 × 8 = 720) et on laisse tomber le
reste : 7 × 6 × … × 1 = 7!, qui rangerait les 7 coureurs hors du podium. Laisser tomber ces
facteurs, c'est diviser par 7! :

arrangement(10, 3) = 10! / 7!, et en général arrangement(n, k) = n! / (n - k)!

Si l'on range **tous** les objets (k = n), on ne s'arrête pas en route et on retrouve la
factorielle entière : `arrangement(3, 3)` = 3 × 2 × 1 = 3! = 6. La formule le confirme, car
0! = 1 : 3! / 0! = 6.

```grapher
affiche("arrangement(3, 3) = ", arrangement(3, 3), " et 3! = ", 3!, " et 3! / 0! = ", 3! / 0!)
affiche("arrangement(10, 3) = ", arrangement(10, 3), " et 10! / 7! = ", 10! / 7!)
```

## À retenir

- `arrangement(n, k)` : on choisit k objets parmi n **et l'ordre compte**.
- C'est le produit n × (n - 1) × … avec k facteurs, ou encore n! / (n - k)!.
- `arrangement(n, n)` = n! : ranger tous les objets.

## Les pièges classiques

**Avec ou sans répétition ?** Un code de cadenas à 4 chiffres peut répéter un chiffre (1123) :
il y a alors 10 choix pour **chaque** chiffre, soit 10^4 = 10 000 codes. Ce n'est pas un
arrangement : `arrangement(10, 4)` = 5 040 ne compte que les codes aux 4 chiffres différents.

**L'ordre compte-t-il vraiment ?** Si les trois places sont identiques (trois billets gagnants
d'une même tombola, trois joueurs pour une même équipe), l'ordre de choix ne change rien : ce
n'est plus un arrangement mais une **combinaison**.

**Plus de places que d'objets.** On ne peut pas ranger 5 objets pris parmi 3 :
`arrangement(3, 5)` vaut 0.

```grapher
affiche("codes avec répétition : ", format(10^4 {milliers: oui}))
affiche("codes sans répétition : ", format(arrangement(10, 4) {milliers: oui}))
affiche("arrangement(3, 5) = ", arrangement(3, 5))
```
