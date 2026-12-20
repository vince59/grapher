---
titre: La dérivée
theme: Analyse
mots: derive
resume: la vitesse à laquelle une fonction change, à un instant précis : la pente de sa courbe
voir: limites, fonction, primitive, courbes-parametrees, exponentielle
ordre: 12
---

# La dérivée

## L'idée en une phrase

La dérivée dit **à quelle vitesse une quantité change, à un instant précis**. Sur la courbe,
c'est **la pente** : la courbe monte vite, la dérivée est grande ; elle est plate, la dérivée
vaut 0 ; elle descend, la dérivée est négative.

## Dans la vie de tous les jours

### Le compteur kilométrique et le compteur de vitesse

Dans une voiture, deux compteurs racontent le même trajet :

- le **compteur kilométrique** dit *quelle distance* on a parcourue : c'est la fonction ;
- le **compteur de vitesse** dit *à quel rythme* cette distance augmente, à cet instant :
  c'est la dérivée.

Une voiture qui démarre parcourt `d(x) = x^2` mètres en x secondes. Sa vitesse est la dérivée,
`d'(x) = 2x` : au bout de 3 secondes, elle roule à 6 m/s. Dans Grapher, il suffit d'écrire
`d'` : la dérivée est calculée pour vous.

```grapher
# Une voiture qui démarre : distance en m, x en secondes
d(x) = x^2
affiche("après 3 s : ", d(3), " m parcourus, à ", d'(3), " m/s")
trace(d {couleur: bleu, légende: "distance (compteur kilométrique)"})
trace(d' {couleur: rouge, légende: "vitesse (compteur de vitesse)"})
```

### La pente d'une route

Sur un profil de montagne, la dérivée est la pente de la route sous vos roues : forte dans la
montée, nulle au col, négative dans la descente. La droite qui « touche » la courbe en un
point, sans la traverser, s'appelle la **tangente** : sa pente est la dérivée en ce point.
C'est une **limite** (voir la fiche « Les limites ») : la pente d'une corde entre deux points
de la courbe, quand le second point se rapproche du premier jusqu'à se confondre avec lui.

Dans l'animation ci-dessous, la tangente glisse le long de la courbe : regardez-la
s'aplatir en haut de la bosse, là où la dérivée vaut 0.

```grapher
h(x) = 3 sin(x / 2)
tg(x, t) = h(t) + h'(t) * (x - t)     # la tangente au point d'abscisse t
trace(h {couleur: bleu, épaisseur: 3, légende: "le profil de la route"})
trace(tg {couleur: rouge, durée: 12, légende: "la tangente : sa pente est la dérivée"})
```

### La balle lancée en l'air

Une balle lancée vers le haut est à `h(x) = 10x - 5x^2` mètres au bout de x secondes. Elle
monte de moins en moins vite, s'arrête un instant, puis redescend. **Au sommet, sa vitesse
est nulle** : c'est là que la dérivée vaut 0. Trouver où la dérivée s'annule, c'est trouver
le maximum (ou le minimum) d'une fonction.

```grapher
h(x) = 10x - 5x^2               # hauteur en m, x en secondes
affiche("vitesse au départ : ", h'(0), " m/s")
affiche("vitesse à 1 s : ", h'(1), " m/s, hauteur : ", h(1), " m (le sommet)")
affiche("vitesse à 2 s : ", h'(2), " m/s (elle redescend)")
trace(h {couleur: bleu, légende: "hauteur"}, h' {couleur: rouge, style: tirets, légende: "vitesse"})
```

## Comment on la calcule

La pente entre deux points proches est « ce qui a changé, divisé par le temps écoulé ». La
dérivée est cette pente quand les deux points se rapprochent jusqu'à se confondre.

Quelques résultats à connaître : la dérivée de `x^2` est `2x`, celle de `x^3` est `3x^2`, celle
d'un nombre seul est 0 (il ne change pas), celle de `sin(x)` est `cos(x)`. Grapher les calcule
avec `f'` ou `derive(formule, x)` ; `affiche(f')` ou `affiche(derive(x^3, x))` montre la formule
obtenue.

## Et pour un point qui se déplace dans le plan ?

Pour une courbe paramétrée `c(t) = [x(t), y(t)]` (un point qui bouge en deux dimensions), on
dérive **chaque coordonnée séparément** : `c'(t) = [x'(t), y'(t)]`. Le résultat est une
flèche, le **vecteur vitesse** : sa direction dit où va le point, sa longueur à quelle vitesse.
Voir la fiche « Les courbes paramétrées ».

```grapher
balle(t) = [5t, 10t - 4.9 t^2]
affiche("vitesse au départ : ", balle'(0), " (5 vers l'avant, 10 vers le haut)")
trace(balle {début: 0, fin: 10 / 4.9, vitesse: 0.3, couleur: orange})
```

## À retenir

- La dérivée mesure **la vitesse de changement** : le compteur de vitesse d'une fonction.
- Sur la courbe, c'est **la pente de la tangente**.
- Dérivée **positive** : la fonction monte ; **négative** : elle descend ; **nulle** : sommet,
  creux ou palier.
- La dérivée de la dérivée (`f''`) dit si la vitesse elle-même augmente : c'est l'accélération.

## Le piège classique

**Confondre la valeur et la vitesse.** Une voiture peut être loin (grande distance) et arrêtée
(vitesse nulle), ou tout près du départ et rouler vite. f(x) et f'(x) répondent à deux
questions différentes : *où en est-on ?* et *à quelle vitesse ça change ?*
