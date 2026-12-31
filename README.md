# grapher

Traceur de fonctions mathématiques : courbes 2D `y = f(x)` et surfaces 3D `z = f(x, y)`.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

## Lancer

Double-cliquez sur `grapher.bat`, ou :

```powershell
.\.venv\Scripts\python -m grapher [fichier.graph]
```

## Exécutable Windows

```powershell
.\.venv\Scripts\Activate.ps1
.\build_exe.ps1
```

Produit `dist\Grapher.exe` : un seul fichier (~75 Mo), sans Python à installer. Le premier
lancement prend quelques secondes (décompression).

## Écrire ses fonctions

Le document est un **cahier** : du texte, écrit comme dans un traitement de texte (gras,
italique, couleurs, titres, listes ; **Source** montre le Markdown enregistré) et des
**cellules de code**, chacune avec ses résultats et son dessin (2D, 3D, animations) juste en
dessous, recalculés pendant la frappe. Hors écriture, une cellule montre son code en notation
mathématique (un clic repasse au code). Une cellule voit les définitions des cellules au-dessus ;
une nouvelle définition d'un nom remplace l'ancienne, comme dans Jupyter. Les blocs se
déplacent, se suppriment et s'ajoutent avec les boutons à leur droite (ou **Insertion**,
Ctrl+Maj+T / Ctrl+Maj+C). **⤢ Agrandir** (Ctrl+E) ouvre un dessin dans une grande fenêtre qui
suit la cellule ; **⤢ Recentrer** (Ctrl+0) recadre le dessin.

L'aide du langage (fonctions, opérateurs, propriétés, exemples à copier) s'ouvre avec **F1** ou
le menu **Aide**, dans un panneau à droite du document.

Le menu **Comprendre** (Ctrl+K) ouvre des fiches de cours dans ce même panneau : l'idée,
des situations de la vie de tous les jours, et des exemples **vivants** : chaque exemple est un
petit éditeur, avec ses résultats et son dessin sous le code, recalculés pendant qu'on le
modifie (« Rétablir » revient au code de la fiche, « Ajouter à mon cahier » l'emporte dans une
cellule du document ; la molette fait défiler la fiche, Ctrl+molette zoome dans un dessin).
**Ctrl+clic** ou **F1** sur un mot (`det`…) ouvre sa fiche. Les fiches sont des fichiers
Markdown dans `grapher/cours/`.

**Comprendre › Chercher dans les fiches** (Ctrl+Maj+K) montre les extraits qui parlent d'une notion ;
un clic ouvre la fiche à cet endroit, les mots surlignés. **Aide › Chercher dans l'aide**
(Ctrl+Maj+H) fait de même dans l'aide du langage.

En haut de chaque fiche, **Copier dans un nouveau cahier** en fait un document à soi, pour
l'annoter.

Le menu **Assistant** (Ctrl+J) pose une question à Claude, de mathématiques, de physique ou sur
Grapher. Il reçoit la question, le cahier en cours et l'aide du langage, et écrit sa réponse dans
un cahier à part, bloc par bloc, en voyant les résultats et les erreurs de ses cellules. Trois
modes : **Expert** (la réponse aboutie), **Professeur** (explique, fait un cours), **Assistant
pédagogique** (aide sans donner la réponse). **Vérifier ma cellule** (Ctrl+Maj+J) fait contrôler un
calcul. La case **Recherche internet** lui permet de chercher sur le web quand c'est nécessaire,
avec ses sources en liens. Les réponses sont gardées dans `%APPDATA%\Grapher\Grapher\reponses`, les idées
d'amélioration de Grapher dans `suggestions.md`, à côté. Il faut une clé API d'Anthropic :
**Assistant › Clé API** (gardée dans le gestionnaire d'identifiants de Windows), ou la variable
`ANTHROPIC_API_KEY`, ou `ant auth login`
([ant CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)). La question et
le cahier sont envoyés à l'API d'Anthropic, et facturés au compte de la clé.

Fichiers (menu **Fichier**, fichiers `.graph` : du Markdown, les cellules dans des blocs
` ```grapher ` ; un document d'une seule cellule sans texte reste du code seul, comme avant) :
- **enregistrement automatique** du fichier en cours, une seconde après la dernière frappe ;
- un document sans nom est gardé dans un **brouillon** (`%APPDATA%\Grapher\Grapher\brouillon.graph`)
  et retrouvé au lancement suivant ; **Enregistrer sous** lui donne un nom ;
- au démarrage, le **dernier fichier ouvert** est rechargé ;
- **Fichier > Récents** : les 10 derniers fichiers ouverts ;
- la **gomme** de la barre d'icônes (ou **Fichier > Effacer le cahier**) : met tout le document à
  la corbeille, après confirmation.

```
# définitions : les mathématiques
f(x) = sin(x)
h(x, y) = sin(x) * cos(y)

# trace : ce qui est dessiné, et comment
trace(f {couleur: rouge, épaisseur: 3, style: tirets})
trace(h {palette: plasma})
```

- `nom(x) = …` : courbe 2D ; `nom(x, y) = …` : surface 3D ; `nom(x, t) = …` : courbe animée
  (t = le temps, barre de lecture sous le graphique, propriété `durée`). Toute fonction a un nom.
- `nom(t) = [x, y]` : courbe paramétrée (cercle `[cos(t), sin(t)]`, trajectoire…), tracée
  pour t de `début` à `fin` (0 à 2π par défaut) ; `mobile: oui` fait avancer un point dessus,
  `ombres: oui` ajoute ses ombres sur les axes, `vitesse: oui` la flèche du vecteur vitesse
  `c'(t) = [x'(t), y'(t)]` (chaque coordonnée dérivée). Repère orthonormé dès qu'il y en a une.
- `animation {durée: 50 * 12}` : longueur de la boucle de la barre de lecture pour tout le
  graphique (sinon la plus longue des durées des courbes).
- `nom = valeur` : une variable (un nombre, ex. `lgt = 2`, `a = 2 pi`), utilisable ensuite
  dans les fonctions et les autres variables.
- `lettres a, b` déclare des lettres sans valeur, pour le calcul formel :
  `affiche(developpe((a + b)^2))` donne a² + 2ab + b². Écrire ensuite `a = 2` leur donne une valeur
  (nécessaire pour dessiner).
- Lettres grecques autorisées dans les noms (`λ = 3`, `ω(x) = …`), `π` = `pi`.
  Saisie : `\lambda` puis espace → `λ`, ou **Insertion › Lettres grecques** (Ctrl+G).
- `trace(h, f)` : les fonctions à dessiner, dans cet ordre. **Sans `trace`, rien n'est dessiné** ;
  les fonctions non citées servent seulement à en définir d'autres.
  Il peut être placé n'importe où, en général à la fin ; plusieurs lignes `trace` s'additionnent.
- Le rendu se règle dans `trace`, entre accolades après le nom :
  `trace(f {couleur: rouge, épaisseur: 2.5}, f' {style: tirets})`.
  `légende: "texte"` ajoute une explication après le nom dans la légende (2D et 3D).
- `place(z_K {nom: "K"}, A)` marque des points (un complexe `a + bi` ou des coordonnées `[x; y]`),
  leur nom à côté ; propriétés `nom`, `marque` (`rond`, `croix`), `couleur`, `légende`.
  `segment(A, B {style: tirets})` relie deux points.
- `affiche("a = ", a, " m")` (ou `print`) calcule et montre des valeurs : au bout de la ligne
  et dans le panneau Résultats sous l'éditeur, en notation mathématique. Une formule est
  acceptée aussi : `affiche(developpe(f(x)))`, et `affiche(f)` / `affiche(f')` montrent la
  définition de la fonction.
- `écris(2x + 1 = 7)` (ou `ecris`, ou une ligne qui commence par une apostrophe :
  `'2x + 1 = 7`) montre une formule en notation mathématique **sans rien
  calculer** : équation, inéquation (`<=`, `!=`…), étape d'un calcul ; les lettres n'ont pas
  besoin d'être définies. Ensembles et logique s'y écrivent en français :
  `écris(pour tout x dans R, x^2 >= 0)` montre ∀ x ∈ ℝ, x² ≥ 0 (`union`, `inter`, `inclus dans`,
  `il existe`, `implique`, `équivaut`, intervalles `]0; 1]`, ensembles `{1; 2}`…). Les symboles
  s'insèrent aussi par **Insertion › Symboles** (Ctrl+Maj+G) ou `\dans` puis espace.
  Des lignes `écris` qui se suivent sont alignées sur leur signe `=` ; `écris(équivaut 2x = 6)`
  met un ⇔ dans la marge.
- `format(d {décimales: 2, milliers: oui, couleur: rouge})` présente un nombre dans `affiche`
  (`1 234 567,89`, virgule décimale par défaut, propriété `virgule: "."` sinon). Une ligne
  `format {décimales: 2}` seule fixe le format de tous les `affiche` qui suivent ;
  `format {}` revient à l'affichage exact.
- Unités : `convertir(3.5, km, m)` (→ 3500), `convertir(250, mL, L)`, `convertir(1, m3, L)`.
  Longueurs `km … mm`, aires `km2 … mm2 ha a ca`, volumes `km3 … mm3`, contenances `kL … mL`
  (1 L = 1 dm³), masses `t q kg … mg`. `affiche(tableau(3.5, km))` montre le tableau de
  conversion de l'école. Les unités ne sont reconnues que dans `convertir` et `tableau`
  (ailleurs, `m` reste une variable).
- Nombres complexes : `i` (i² = -1), `z = 3 + 4i`, calcul exact (`(3 + 4i)(1 - 2i)` → `11 - 2i`,
  `sqrt(-4)` → `2i`, `exp(i π)` → `-1`), `abs` (module) `arg` `re` `im` `conj`.
  `trace(z)` dessine z en flèche dans le plan complexe (de même un vecteur `[a; b]`) ;
  `z(t) = exp(i t)` est une courbe, avec les propriétés des courbes paramétrées.
- Matrices : `A = [1, 2; 3, 4]` (virgule : colonnes, point-virgule : lignes ; `[[1, 2], [3, 4]]`
  accepté), sur plusieurs lignes tant que le crochet est ouvert. `A + B`, `2 A`, `A * B`
  (produit matriciel), `A^-1`, `A[1, 2]` (indices à partir de 1), `det inv transpose identite
  norme scalaire valeurs_propres vecteur_propre` (valeurs propres rangées de la plus petite à la plus
  grande, exactes si lisibles, sinon numériques). Calcul exact ; une fonction peut rendre une matrice (`R(x) = [cos(x), -sin(x); …]`),
  utilisable dans `affiche` mais pas dans `trace`.
- Dérivées exactes : `f'(x)`, `f''(x)` (fonctions d'une variable, utilisables aussi dans
  `trace(f, f')`) et `derive(formule, x)`, `derive(s(x, y), x, y)`, `derive(f(x), x, 2)`.
  La formule développée s'affiche sous l'éditeur et au survol d'un nom.
- Primitives et intégrales exactes : `F(x) = primitive(f(x), x)` (celle qui vaut 0 en 0),
  `primitive(f(x), x, 0, 5)` (celle qui vaut 5 en 0), `integrale(f(x), x, 0, 2)` (l'aire
  sous la courbe ; valeur approchée quand il n'y a pas de primitive usuelle, comme pour
  `exp(-x^2)`). `trace(f {aire: 0 à 2})` colorie l'aire et donne sa valeur dans la légende.
  Bornes infinies : `integrale(exp(-x^2), x, -infini, infini)` (= √π ; `oo` accepté aussi),
  `aire: 1 à infini` ; une aire infinie ou qui oscille est signalée.
- Limites : `limite(sin(x)/x, x, 0)` = 1, `limite((1 + 1/x)^x, x, infini)` = e,
  `limite(1/x, x, 0, droite)` = +infini (`gauche` : -infini) ; quand il n'y en a pas, un message
  dit pourquoi (valeurs différentes à gauche et à droite, oscillation).
- Polynômes : `racines(x^3 - 7x + 6, x)` = [-3; 1; 2], `racines_complexes(x^2 + 1, x)` = [-i; i], `developpe((x + 1)^3)`,
  `factorise(x^2 - 1)` = (x - 1)(x + 1), `simplifie(sin(x)^2 + cos(x)^2)` = 1, et les
  polynômes d'Hermite `hermite(n, x)` et de Laguerre `laguerre(n, x)`, `laguerre(n, a, x)`.
- Coordonnées polaires et sphériques : `r(θ) = 1 + cos(θ)` dessine une courbe polaire (2D),
  `R(θ, φ) = harmonique(2, 0, θ, φ)` une surface autour du centre (3D, bleu positif, rouge
  négatif) ; `harmonique(l, m, θ, φ)` donne les harmoniques sphériques réelles (orbitales).
  `psi(r, θ, φ) = …` dessine un nuage de points selon |ψ|² (le nuage d'un électron),
  `trace(psi {coupe: oui})` une tranche passant par le centre.
- Fonctions vues comme des vecteurs : `echantillon(sin(x), x, 0, pi, 50)` (les valeurs en 50
  points), `trace(v {intervalle: 0 à pi})` pour redessiner un long vecteur en courbe,
  `derivee_seconde(50, 0, pi)` (la matrice de f''), `diagonale(v)` ; les modes d'une corde sont
  les vecteurs propres de `-derivee_seconde(…)`. `etape_qr(A)` fait une étape de l'algorithme
  QR, celui qui calcule les valeurs propres.
- Une fonction peut utiliser celles définies **plus haut** :

  ```
  f(x) = sin(x)
  g(x) = cos(x)
  h(x) = f(x) + g(x)
  k(x) = 2 f(3x)             # n'importe quel argument
  s(x, y) = f(x) * g(y)      # des courbes vers une surface
  ```

| Propriété | Pour | Valeurs |
|---|---|---|
| `couleur` | 2D et 3D | `rouge bleu vert orange violet rose marron gris noir jaune cyan blanc`, noms anglais, ou `#rrggbb` |
| `épaisseur` | 2D | nombre (défaut 2) |
| `style` | 2D | `plein`, `tirets`, `pointillés` ; `bâtons` pour un vecteur tracé (un spectre) |
| `palette` | 3D | `viridis plasma inferno magma cividis turbo` (ignorée si `couleur` est donnée) |
| `légende` | 2D et 3D | texte ajouté après le nom dans la légende, entre guillemets s'il contient des virgules |
| `aire` | courbes `y = f(x)` | `0 à 2` : aire coloriée sous la courbe (hachurée sous l'axe), valeur dans la légende |
| `intervalle` | courbes `y = f(x)` | `0 à 30` : la courbe n'est tracée que pour x entre ces bornes, la vue se cadre dessus |
| `durée` | courbes animées `(x, t)` | longueur de la boucle : t va de 0 à durée puis recommence (défaut 10) |
| `début`, `fin` | courbes paramétrées `(t)` | valeurs de t du tracé, nombre ou formule (défaut 0 et 2π) |
| `mobile` | courbes paramétrées `(t)` | `oui` : un point parcourt la courbe en `fin - début` secondes |
| `ombres` | courbes paramétrées `(t)` | `oui` : le point mobile et ses ombres sur les axes |
| `vitesse` | courbes paramétrées `(t)` | `oui` : flèche du vecteur vitesse `c'(t)` sur le point mobile ; un nombre : son échelle |

**Durée de l'animation.** La barre de lecture fait avancer t de 0 jusqu'à une durée, puis
tout recommence. Sans réglage, c'est la plus longue des durées des courbes (`durée` d'une
courbe `(x, t)`, `fin - début` d'un point mobile). Une ligne `animation {durée: 600}`
(un nombre ou une formule, jusqu'à 36000) fixe cette boucle pour tout le graphique :
chaque mouvement continue à son rythme jusqu'à la fin de la boucle.

Fonctions : `sin cos tan asin acos atan sinh cosh tanh exp log ln racine sqrt abs plancher floor plafond ceil factorielle arrangement combinaison et ou oux non si re im arg conj` (`racine(x, 3)` : racine cubique, `racine(x, n)` : n-ième),
constantes `pi`, `e` et `i`. Bases de numération : `en_base(255, 2)` écrit `11111111` (dans `affiche`),
`depuis_base("FF", 16)` vaut 255, et `0b101`, `0xFF` s'écrivent directement. Algèbre de Boole : `et`, `ou`, `oux` (ou exclusif) chiffre binaire par chiffre binaire,
`non` (0 ou 1), et les décalages `<<`, `>>`. Comparaisons `<`, `>`, `<=`, `>=`, `==`, `!=` (1 si vrai, 0 sinon)
et fonctions par morceaux : `si(x < 0, -x, x)`, `si(x < 0, 0, x < 1, 5, 0)`. Sommes Σ : `somme(n^2, n, 1, 10)`,
`somme(sin(n x)/n, n, 1, 20)` (une fonction de x, qui se trace). Équations différentielles, écrites comme au tableau : `y''(x) = -y(x)` puis
`y(0) = 1` et `y'(0) = 0` (une condition par dérivée, au même point) ; la solution est calculée
pas à pas (Runge-Kutta) et s'utilise comme une fonction (`y(2)`, `trace(y, y')`). `^` = puissance, `!` = factorielle (`5!`, `(3!)!` ; `!!` refusé), `2x` = `2*x`.

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

## Structure

- `grapher/expression.py` : formule → fonction NumPy (via SymPy)
- `grapher/document.py` : lecture du texte (fonctions nommées, propriétés, erreurs)
- `grapher/editor.py` : éditeur avec coloration syntaxique
- `grapher/plot2d.py` / `plot3d.py` : vues 2D (PyQtGraph) et 3D (OpenGL)
- `grapher/app.py` : fenêtre, menu Fichier
- `grapher/assistant.py` : consigne, outils et conversation avec Claude (sans interface)
- `grapher/assistant_panel.py` : l'onglet Assistant
