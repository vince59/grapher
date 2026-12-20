---
titre: Le déterminant
theme: Matrices
mots: det
resume: un seul nombre qui dit à quel point une matrice étire, écrase ou retourne le plan ; il vaut 0 quand elle aplatit tout, et elle n'a alors pas d'inverse
voir: matrice, produit-matriciel, inverse, systeme
ordre: 24
---

# Le déterminant

## L'idée en une phrase

**Le déterminant est un seul nombre qui dit à quel point une matrice étire, écrase ou retourne
le plan, et il vaut 0 quand elle aplatit tout.**

## Une feuille de caoutchouc

Imaginez le plan comme une **feuille de caoutchouc quadrillée**. Une matrice 2×2 est une
machine qui attrape chaque point de la feuille et le déplace : elle peut l'étirer, la
rétrécir, la pencher, la tourner ou la retourner. Les carrés du quadrillage deviennent alors
des parallélogrammes, tous de la même taille.

Le déterminant dit **par combien la surface de chaque morceau de la feuille a été multipliée** :

- **plus grand que 1** : la feuille est étirée (det = 4 : chaque carré devient 4 fois plus grand) ;
- **entre 0 et 1** : elle est rétrécie (det = 0,5 : deux fois plus petite) ;
- **négatif** : elle a été **retournée**, comme vue dans un miroir (det = -1 : même taille, mais
  à l'envers) ;
- **0** : elle a été **aplatie** sur une ligne, comme une crêpe vue de profil. Il ne reste plus
  aucune surface.

Sur l'image, le quadrillage gris clair est la feuille de départ, le bleu la feuille déformée.
Le carré bleu a une surface de 1 au départ ; le **F** rouge montre si la feuille a été
retournée.

![Une feuille quadrillée déformée par 4 matrices : au départ, étirée (det = 4), retournée (det = -1), aplatie sur une ligne (det = 0)](images/determinant.png)

```grapher
# Les 4 feuilles de l'image
affiche("au départ : ", det([1, 0; 0, 1]))
affiche("étirée : ", det([2, 0; 0, 2]))
affiche("retournée : ", det([-1, 0; 0, 1]))
affiche("aplatie : ", det([1, 1; 0.5, 0.5]))
```

Ce dernier cas est le plus important. Une fois la feuille aplatie, plusieurs points différents
sont arrivés au même endroit : impossible de savoir d'où chacun venait, donc **impossible de
revenir en arrière**. C'est pourquoi une matrice de déterminant 0 n'a pas d'inverse.

## Dans la vie de tous les jours

### Les tickets de boulangerie

Vous ne connaissez pas le prix d'un croissant ni celui d'un pain au chocolat, mais vous avez deux tickets :

- ticket 1 : 2 croissants + 3 pains au chocolat = 7,10 €
- ticket 2 : 1 croissant + 2 pains au chocolat = 4,30 €

Les quantités forment une matrice : `[2, 3; 1, 2]`. Son déterminant vaut **1**, il n'est pas nul.
Les deux tickets apportent deux informations **différentes**, et on retrouve les prix :
1,30 € le croissant, 1,50 € le pain au chocolat.

Prenez maintenant ces deux tickets :

- ticket 1 : 1 croissant + 2 pains au chocolat = 4,30 €
- ticket 2 : 2 croissants + 4 pains au chocolat = 8,60 €

Le second ticket, c'est **le premier en double** : il n'apprend rien de nouveau. Avec une seule
information pour deux inconnues, impossible de trouver les prix : 1 croissant à 0,30 € et
2 pains à 2 € collent aussi bien que 1,30 € et 1,50 €. La matrice `[1, 2; 2, 4]` a un
**déterminant nul**. Le déterminant détecte ce genre de redondance, même quand elle se voit moins.

```grapher
# Deux tickets différents : on trouve les prix
A = [2, 3;
     1, 2]
total = [7.10; 4.30]
affiche("det = ", det(A))
affiche("prix (croissant ; pain) : ", format(inv(A) * total {décimales: 2}))

# Le second ticket est le double du premier : déterminant nul
B = [1, 2;
     2, 4]
affiche("det = ", det(B))
# affiche(inv(B))    # enlevez le # : « matrice non inversible »
```

### La photo agrandie

Vous imprimez une photo en doublant sa largeur **et** sa hauteur. Faut-il deux fois plus
d'encre ? Non, **quatre fois plus** : la surface est multipliée par 2 × 2 = 4. L'agrandissement
s'écrit `[2, 0; 0, 2]`, et son déterminant vaut 4.

Si on double seulement la largeur, `[2, 0; 0, 1]`, le déterminant vaut 2 : deux fois plus de surface.

### La photo écrasée

Pressez maintenant la photo de haut en bas jusqu'à ce qu'elle devienne **un simple trait
horizontal** : `[1, 0; 0, 0]` garde la largeur mais réduit toute hauteur à 0. Plus d'épaisseur,
plus de surface : le déterminant vaut **0**. Et impossible de retrouver la photo à partir du
trait : tous les points d'une même colonne ont fini au même endroit.

### Le paquet de cartes poussé de biais

Posez un paquet de cartes et poussez-le de biais : il penche, sa forme change… mais il occupe
**la même surface** sur la table, car la base et la hauteur n'ont pas bougé. Ce cisaillement
s'écrit `[1, 1; 0, 1]`, et son déterminant vaut **1** : surface inchangée.

### Le miroir

Un miroir inverse la gauche et la droite sans changer la taille : `[-1, 0; 0, 1]`. Le
déterminant vaut **-1**. La surface est la même (on regarde la valeur sans le signe), et le
**signe moins** dit que la figure a été **retournée**.

```grapher
# Par combien chaque transformation multiplie-t-elle les surfaces ?
affiche("photo ×2 dans les deux sens : ", det([2, 0; 0, 2]))
affiche("largeur seulement : ", det([2, 0; 0, 1]))
affiche("photo écrasée en un trait : ", det([1, 0; 0, 0]))
affiche("cartes poussées de biais : ", det([1, 1; 0, 1]))
affiche("miroir : ", det([-1, 0; 0, 1]))
R(x) = [cos(x), -sin(x); sin(x), cos(x)]
affiche("rotation (n'importe quel angle) : ", det(R(0.7)))
```

## Comment on le calcule

Pour une matrice 2×2, on multiplie **en croix** et on soustrait :

`det([a, b; c, d]) = a d - b c`

Pour les tickets : `det([2, 3; 1, 2])` = 2 × 2 - 3 × 1 = 4 - 3 = **1**.
Pour les tickets en double : `det([1, 2; 2, 4])` = 1 × 4 - 2 × 2 = **0**.

Pourquoi en croix ? Les deux colonnes de la matrice sont deux flèches qui forment un
parallélogramme, et `a d - b c` en est l'aire. Quand les deux flèches vont dans la même
direction, le parallélogramme est tout plat et son aire est nulle : c'est le cas des tickets
en double, où la colonne 2 est le double de la colonne 1.

Pour une matrice 3×3, le déterminant dit par combien les **volumes** sont multipliés. Le
calcul est plus long, Grapher le fait pour vous : `det(M)`. Imaginez un **dé en mousse** :

- vous tirez dessus pour doubler sa longueur, sans toucher au reste : son volume double
  (det = 2) ;
- vous l'écrasez sous une presse jusqu'à en faire une feuille plate : plus de volume (det = 0) ;
- vous le regardez dans un miroir : même volume, mais à l'envers, comme un gant droit qui
  devient un gant gauche (det = -1).

```grapher
# Le dé en mousse : matrices 3×3, une ligne par direction (longueur, largeur, hauteur)
affiche("longueur doublée : ", det([2, 0, 0; 0, 1, 0; 0, 0, 1]))
affiche("écrasé sous une presse : ", det([1, 0, 0; 0, 1, 0; 0, 0, 0]))
affiche("dans un miroir : ", det([-1, 0, 0; 0, 1, 0; 0, 0, 1]))
```

## À essayer

Le second ticket contient **x croissants** et 4 pains au chocolat. Pour quelle valeur de x
les deux tickets deviennent-ils redondants ? La courbe du déterminant répond : elle coupe
l'axe en **x = 2**, c'est-à-dire quand le second ticket est exactement le double du premier.

```grapher
# Ticket 1 : 1 croissant + 2 pains ; ticket 2 : x croissants + 4 pains
d(x) = det([1, 2; x, 4])
trace(d {couleur: rouge, légende: "déterminant : nul quand x = 2"})
affiche("pour x = 2 : ", d(2))
affiche("pour x = 3 : ", d(3))
```

## À retenir

- Le déterminant ne concerne que les matrices **carrées** (2×2, 3×3…).
- Il dit **par combien les surfaces** (en 3D : les volumes) sont multipliées.
- **det = 0** : informations redondantes, la matrice écrase le plan sur une ligne, **pas
  d'inverse**, et le système n'a pas de solution unique.
- **det négatif** : la figure est retournée, comme dans un miroir.

## Le piège classique

**Croire que doubler la matrice double le déterminant.** Doubler une matrice 2×2, c'est doubler
la largeur *et* la hauteur, comme pour la photo : le déterminant est multiplié par **4**.

```grapher
A = [2, 3; 1, 2]
affiche("det(A) = ", det(A))
affiche("det(2A) = ", det(2 A), " (et non 2)")
```

Autre piège : **un déterminant négatif n'est pas une erreur**. Il signale un retournement.
