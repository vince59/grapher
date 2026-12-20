---
titre: Les harmoniques sphériques
theme: Physique
mots: harmonique
resume: les « notes » d'une sphère, comme les sinus sont les notes d'une corde ; l et m, les formes s, p, d des orbitales, leur perpendicularité, et la série de Fourier sur une sphère
voir: coordonnees, fourier, ondes, fonctions-vecteurs, laplacien, hydrogene
ordre: 36
---

# Les harmoniques sphériques

## L'idée en une phrase

**Les sinus sont les notes d'une corde ; les harmoniques sphériques sont les notes d'une
sphère : les façons les plus simples qu'a une bulle de savon de vibrer.**

Une corde fixée aux deux bouts vibre en sin(x), sin(2x), sin(3x)… : 0, 1, 2 points immobiles
au milieu (voir « Les ondes »). Une sphère n'a pas de bouts, mais elle a aussi ses modes de
vibration. On les note **Y(l, m)**, et ils dépendent de la direction (θ, φ) (voir « Les
coordonnées polaires et sphériques »).

## Les deux nombres l et m

- **l = 0, 1, 2, 3…** dit combien de **lignes immobiles** (lignes nodales) partagent la
  sphère : plus l est grand, plus la note est aiguë, comme n pour la corde.
- **m**, entre −l et l, dit comment ces lignes sont tournées : combien passent par les pôles
  (des méridiens, |m| d'entre eux), les autres étant des cercles de latitude.

Il y a donc 1 harmonique pour l = 0, 3 pour l = 1, 5 pour l = 2… (2l + 1 à chaque fois).

## Les dessiner

Dans Grapher, `harmonique(l, m, θ, φ)`. La surface est à la distance |Y| du centre dans chaque
direction ; **bleu** où Y est positive, **rouge** où elle est négative (onglet 3D) :

```grapher
s(θ, φ) = harmonique(0, 0, θ, φ)
pz(θ, φ) = harmonique(1, 0, θ, φ)
px(θ, φ) = harmonique(1, 1, θ, φ)
dz2(θ, φ) = harmonique(2, 0, θ, φ)
dxz(θ, φ) = harmonique(2, 1, θ, φ)
affiche(s, pz, dz2)
trace(pz)
```

Remplacez `trace(pz)` par `trace(s)`, `trace(dz2)` ou `trace(dxz)` pour voir les autres.

- **l = 0** : une sphère, la même valeur dans toutes les directions. Les chimistes l'appellent
  l'orbitale **s**.
- **l = 1** : deux lobes de signes opposés, séparés par un plan immobile : les orbitales **p**
  (pz vers le haut, px et py à l'horizontale).
- **l = 2** : quatre lobes, ou deux lobes et un anneau : les orbitales **d**.

Ces lettres viennent des raies du spectre : *sharp, principal, diffuse, fundamental*.

## Elles sont perpendiculaires

Comme les sinus d'une série de Fourier, les harmoniques sont **perpendiculaires** entre elles :
le produit scalaire de deux harmoniques différentes est nul, et celui d'une harmonique avec
elle-même vaut 1. Le produit scalaire est ici une intégrale sur toute la sphère, avec le poids
sin θ (x joue le rôle de θ, y celui de φ) :

```grapher
s(θ, φ) = harmonique(0, 0, θ, φ)
pz(θ, φ) = harmonique(1, 0, θ, φ)
affiche(integrale(integrale(pz(x, y)^2 sin(x), x, 0, pi), y, 0, 2pi))
affiche(integrale(integrale(s(x, y) pz(x, y) sin(x), x, 0, pi), y, 0, 2pi))
```

On trouve 1, puis 0. Conséquence, exactement comme pour Fourier : **toute fonction sur une
sphère est une somme d'harmoniques**, et la quantité de chacune se trouve par une intégrale.
C'est la série de Fourier de la sphère.

```grapher
forme(θ, φ) = harmonique(0, 0, θ, φ) + harmonique(1, 0, θ, φ) + harmonique(2, 2, θ, φ)
trace(forme)
```

## La note d'une harmonique

Pour une corde, sin(n x) dérivée deux fois redonne −n² sin(n x) : la dérivée seconde
« mesure » la note. Sur la sphère, l'équivalent de la dérivée seconde est la partie angulaire du
**laplacien** (la somme des dérivées secondes dans toutes les directions de l'espace).
Appliquée à Y(l, m), elle redonne **−l(l + 1) Y(l, m)** : la fiche suivante, « Le gradient et
le laplacien », le vérifie.

Ce nombre l(l + 1) reviendra dans l'atome d'hydrogène : c'est la **force centrifuge** d'un
électron qui tourne, et il ne dépend pas de m.

## Où on les rencontre

- **Les orbitales des atomes** : la forme d'une orbitale est une harmonique (fiche suivante).
- **La Terre** : son champ de gravité et son champ magnétique sont décrits par des sommes
  d'harmoniques (les satellites mesurent leurs coefficients).
- **Le fond diffus cosmologique** : la carte de la plus vieille lumière de l'Univers est
  analysée en harmoniques ; son spectre en l raconte l'âge et la composition de l'Univers.
- **Le son 3D** (ambisonie) et **l'éclairage des jeux vidéo** : la lumière qui arrive de toutes
  les directions est résumée par quelques harmoniques.

## À retenir

- Y(l, m) : les notes d'une sphère ; l lignes immobiles, m pour leur orientation, −l ≤ m ≤ l.
- l = 0, 1, 2 : les formes s, p, d des orbitales.
- Elles sont perpendiculaires (intégrale sur la sphère, avec sin θ) : toute fonction sur une
  sphère est une somme d'harmoniques.
- La partie angulaire du laplacien donne −l(l + 1) Y.

## Les pièges classiques

**Croire que la surface dessinée est l'orbitale.** Elle montre seulement comment l'orbitale
varie selon la direction ; la distance au noyau est l'affaire de la partie radiale (fiche
suivante).

**Confondre les deux formes.** Les physiciens utilisent souvent des harmoniques complexes, en
exp(i m φ) ; Grapher dessine les harmoniques réelles des chimistes (cos(m φ) et sin(|m| φ)), qui
ont les mêmes formes, tournées.
