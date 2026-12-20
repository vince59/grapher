---
titre: Valeurs propres et vecteurs propres
theme: Matrices
mots: valeurs_propres, vecteur_propre
resume: les rares directions qu'une matrice ne fait pas tourner, et de combien elle les étire : la corde de guitare, les niveaux d'énergie
voir: vecteurs, determinant, produit-matriciel, complexes, calcul-valeurs-propres, fonctions-vecteurs
ordre: 27
---

# Valeurs propres et vecteurs propres

## L'idée en une phrase

**Quand une matrice déforme le plan, presque toutes les flèches tournent. Les vecteurs propres
sont les rares directions qui ne tournent pas : la matrice ne fait que les étirer, les écraser
ou les retourner. La valeur propre dit de combien.**

## Les directions qui ne tournent pas

Il faut avoir en tête deux idées de la fiche « Les vecteurs » : un vecteur est une flèche, et
le multiplier par un nombre l'étire (ou la retourne) **sans la faire sortir de sa droite**.

Reprenons la **feuille de caoutchouc** de la fiche sur le déterminant : une matrice 2×2 l'étire
et la déforme. Avec la matrice `A = [2, 1; 1, 2]`, suivons quelques flèches :

| Flèche de départ | Après la matrice | Ce qui s'est passé |
|---|---|---|
| [1; 0] (vers la droite) | [2; 1] | elle a **tourné** (elle penche vers le haut) |
| [0; 1] (vers le haut) | [1; 2] | elle a **tourné** aussi |
| [1; 1] (en diagonale) | [3; 3] | même direction, **3 fois plus longue** |
| [-1; 1] (l'autre diagonale) | [-1; 1] | **inchangée** (étirée × 1) |

Les deux diagonales sont les **directions propres** de A : une flèche posée dessus y reste. Le
nombre par lequel elle est multipliée est la **valeur propre** : 3 pour la première, 1 pour la
seconde. En une formule : **A v = λ v** (lire « lambda ») : appliquer la matrice à v revient à
multiplier v par un simple nombre λ.

![Un cercle de flèches déformé par la matrice [2, 1 ; 1, 2] : les flèches grises tournent, la rouge et la bleue restent sur leur droite](images/valeurs-propres.png)

```grapher
A = [2, 1; 1, 2]
affiche("valeurs propres :", valeurs_propres(A))
rouge = vecteur_propre(A, 2)        # pour la valeur propre 3
bleue = vecteur_propre(A, 1)        # pour la valeur propre 1
affiche("A ×", rouge, "=", A rouge, ": 3 fois", rouge)
affiche("A ×", bleue, "=", A bleue, ": la même flèche")
affiche("A × [1; 0] =", A [1; 0], ": elle a tourné")
trace(rouge {couleur: rouge}, bleue {couleur: bleu})
```

`valeurs_propres(A)` les range de la plus petite à la plus grande ; `vecteur_propre(A, k)`
donne la direction qui va avec la k-ième.

## Ce que racontent les valeurs propres

| Valeur propre | La flèche, sur sa droite… |
|---|---|
| plus grande que 1 | est **étirée** |
| entre 0 et 1 | est **raccourcie** |
| égale à 1 | ne bouge pas |
| négative | est **retournée** (elle pointe à l'envers) |
| 0 | est **écrasée** en un point |

Et voici le lien avec le déterminant : **le déterminant est le produit des valeurs propres**.
Pour A, 1 × 3 = 3 : la feuille est étirée 3 fois dans une direction et laissée telle quelle
dans l'autre, donc les aires sont multipliées par 3. Si une valeur propre vaut 0, une direction
est écrasée, et le déterminant vaut 0 : c'est la crêpe de la fiche sur le déterminant.

```grapher
A = [2, 1; 1, 2]
affiche("1 × 3 =", 1 * 3, "et det(A) =", det(A))
B = [1, 2; 2, 4]
affiche("valeurs propres de B :", valeurs_propres(B), "; det(B) =", det(B), "(B écrase une direction)")
```

## Quand toutes les flèches tournent

Une **rotation** fait tourner toutes les flèches : aucune direction ne reste en place. Elle n'a
donc pas de valeur propre parmi les nombres réels… mais elle en a parmi les **complexes**. La
rotation d'un quart de tour a pour valeurs propres **-i et i** : et justement, multiplier par i,
c'est tourner d'un quart de tour (voir la fiche sur les nombres complexes).

```grapher
quart = [0, -1; 1, 0]
affiche("rotation d'un quart de tour :", valeurs_propres(quart))
```

## Dans la vie de tous les jours

### La corde de guitare

Pincez une corde de guitare : elle vibre selon quelques **formes privilégiées**, les **modes
propres**. Dans chacun, la corde garde sa forme et ne fait que grandir et rapetisser, comme un
vecteur propre qui garde sa direction. Le premier mode est une seule bosse (la note
fondamentale), le deuxième fait deux bosses (une octave plus haut), le troisième trois…

Surtout, la corde **ne peut pas vibrer à n'importe quelle fréquence** : seulement à celles de
ses modes propres. Ce sont, en quelque sorte, les valeurs propres de la corde.

### Les ponts et les immeubles

Un pont a lui aussi ses fréquences propres. Si on le secoue au rythme de l'une d'elles, ses
oscillations grandissent à chaque secousse : c'est la **résonance**. Les ingénieurs calculent
ces fréquences pour qu'aucun vent, aucun pas de foule, aucun séisme ne tombe dessus.

### Le moteur de recherche

Pour classer les pages du web, les créateurs de Google ont imaginé un internaute qui clique au
hasard de lien en lien. Le temps qu'il passe sur chaque page, au bout d'un très long moment,
est donné par un **vecteur propre** d'une immense matrice : celle des liens entre les pages.

### La physique quantique

Un électron dans un atome ne peut pas avoir n'importe quelle énergie, exactement comme la corde
ne peut pas vibrer à n'importe quelle fréquence. Ses énergies possibles sont les valeurs
propres d'une matrice, et ses états les vecteurs propres : c'est ce qu'on verra avec
l'équation de Schrödinger.

## Comment on les trouve (pour une matrice 2×2)

On cherche λ tel que la matrice **A − λ I** (A à laquelle on retire λ sur la diagonale) écrase
une direction, c'est-à-dire que son déterminant soit nul. Pour A = [2, 1; 1, 2] :

det([2 − λ, 1; 1, 2 − λ]) = (2 − λ)² − 1 = 0, donc 2 − λ = 1 ou 2 − λ = -1, soit **λ = 1 ou
λ = 3**.

Pour une grande matrice, on ne fait plus ce calcul à la main : `valeurs_propres` utilise une
méthode numérique, qui traite une matrice de 200 lignes en une fraction de seconde. Comment ?
C'est la fiche suivante, « Comment trouver les valeurs propres ».

## À retenir

- Un vecteur propre est une direction que la matrice **ne fait pas tourner** ; la valeur propre
  est le nombre par lequel elle l'étire : **A v = λ v**.
- `valeurs_propres(A)` les donne de la plus petite à la plus grande ; `vecteur_propre(A, k)`
  donne la direction de la k-ième.
- Le déterminant est le produit des valeurs propres.
- Une rotation n'a pas de valeur propre réelle, mais des valeurs propres complexes.

## Les pièges classiques

**Croire qu'il n'y a qu'un seul vecteur propre par direction.** [1; 1], [2; 2] ou [-5; -5]
sont tous sur la même droite : ils sont tous vecteurs propres pour la valeur 3. Grapher en donne
un, mais n'importe quel multiple convient.

**Chercher les valeurs propres d'une matrice qui n'est pas carrée.** Une matrice 2×3 envoie une
flèche à 3 composantes sur une flèche à 2 composantes : la flèche d'arrivée n'est pas dans le
même espace, la question « a-t-elle tourné ? » n'a pas de sens.

**Le cisaillement.** `[1, 1; 0, 1]` fait glisser la feuille comme un paquet de cartes qu'on
pousse. Sa valeur propre 1 est double, mais elle n'a qu'**une** direction propre (l'horizontale) :
toutes les autres flèches penchent.

```grapher
C = [1, 1; 0, 1]
affiche("cisaillement :", valeurs_propres(C), "; direction :", vecteur_propre(C, 1))
```
