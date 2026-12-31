"""Fenêtre d'aide : syntaxe, fonctions, propriétés et exemples.

Les listes (fonctions, couleurs, styles, palettes) viennent du code lui-même ;
tests/test_help.py vérifie que l'aide couvre tout et que les exemples sont valides.
"""

from __future__ import annotations

from html import escape

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QGuiApplication, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (QLabel, QStackedWidget, QTextBrowser, QTextEdit, QVBoxLayout,
                               QWidget)

from grapher.barre_recherche import SearchBar
from grapher.document import COLORS, LINE_STYLES, PALETTES, parse_document
from grapher.editor import BACKGROUNDS, STYLES, classify_line
from grapher.expression import FUNCTIONS
from grapher.greek import GREEK
from grapher.symboles import SYMBOLES

# Description et exemple de chaque fonction prédéfinie.
FUNCTION_HELP: dict[str, tuple[str, str]] = {
    "sin": ("sinus (x en radians)", "sin(x)"),
    "cos": ("cosinus", "cos(2x)"),
    "tan": ("tangente", "tan(x)"),
    "asin": ("arc sinus, défini sur [-1 ; 1]", "asin(x)"),
    "acos": ("arc cosinus, défini sur [-1 ; 1]", "acos(x)"),
    "atan": ("arc tangente", "atan(x)"),
    "sinh": ("sinus hyperbolique", "sinh(x)"),
    "cosh": ("cosinus hyperbolique", "cosh(x)"),
    "tanh": ("tangente hyperbolique", "tanh(x)"),
    "exp": ("exponentielle eˣ", "exp(-x^2)"),
    "log": ("logarithme népérien (base e)", "log(x)"),
    "ln": ("logarithme népérien, comme log", "ln(x)"),
    "racine": ("racine carrée ; racine(x, 3) : racine cubique, racine(x, n) : racine n-ième "
               "(avec un s, racines donne les valeurs où un polynôme s'annule)", "racine(x, 3)"),
    "sqrt": ("racine carrée, comme racine", "sqrt(x^2 + y^2)"),
    "abs": ("valeur absolue ; pour un complexe, son module (sa longueur)", "abs(x)"),
    "plancher": ("partie entière (arrondi vers le bas)", "plancher(x)"),
    "plafond": ("arrondi vers le haut", "plafond(x)"),
    "floor": ("partie entière, comme plancher", "floor(x)"),
    "ceil": ("arrondi vers le haut, comme plafond", "ceil(x)"),
    "re": ("partie réelle d'un complexe : re(3 + 4i) = 3", "re(3 + 4i) x"),
    "im": ("partie imaginaire d'un complexe : im(3 + 4i) = 4", "im(3 + 4i) x"),
    "arg": ("argument d'un complexe : son angle en radians, entre -π et π", "arg(1 + i) x"),
    "factorielle": ("factorielle : factorielle(5) = 5! = 1·2·3·4·5 = 120", "factorielle(5) x"),
    "arrangement": ("arrangement(n, k) : façons de ranger k objets pris parmi n, l'ordre compte "
                    "(podiums de 3 parmi 10 coureurs : arrangement(10, 3) = 720)", "arrangement(x, 3)"),
    "combinaison": ("combinaison(n, k) : façons de choisir k objets parmi n, l'ordre ne compte pas "
                    "(grilles de loto : combinaison(49, 5) = 1 906 884)", "combinaison(10, x)"),
    "si": ("fonction par morceaux : si(condition, valeur si vrai, valeur sinon) ; plusieurs cas "
           "s'enchaînent, si(x < 0, 0, x < 1, 5, 0) ; sans « sinon », la courbe n'est pas tracée "
           "ailleurs", "si(x < 0, -x, x)"),
    "et": ("ET chiffre binaire par chiffre binaire : 1 seulement là où les deux ont 1 ; "
           "et(12, 10) = 8 (1100 ET 1010 = 1000) ; sur 0 et 1 : le ET logique", "et(12, 10) x"),
    "ou": ("OU chiffre binaire par chiffre binaire : 1 là où au moins l'un a 1 ; "
           "ou(12, 10) = 14 (1110)", "ou(12, 10) x"),
    "oux": ("OU exclusif : 1 là où un seul des deux a 1 ; oux(12, 10) = 6 (0110)",
            "oux(12, 10) x"),
    "non": ("NON logique : non(0) = 1 (faux devient vrai), non(1) = 0", "non(1) + x"),
    "conj": ("conjugué : conj(3 + 4i) = 3 - 4i (le symétrique par rapport à l'axe réel)",
             "re(conj(2 + i)) x"),
    "det": ("déterminant d'une matrice carrée", "det([1, 2; 3, 4])"),
    "inv": ("inverse d'une matrice carrée (comme A^-1)", "inv([2, 0; 0, 4])"),
    "transpose": ("transposée : les lignes deviennent les colonnes", "transpose([1, 2, 3])"),
    "identite": ("matrice identité n×n", "identite(3)"),
    "scalaire": ("produit scalaire de deux vecteurs : u1 v1 + u2 v2 + … ; nul quand ils sont "
                 "perpendiculaires ; scalaire([1; 2], [3; -1]) = 1", "scalaire([1; 2], [3; -1])"),
    "etape_qr": ("une étape de l'algorithme QR : A = Q R, puis R Q ; répétée, la diagonale "
                 "tend vers les valeurs propres", "etape_qr([2, 1; 1, 2])"),
    "valeurs_propres": ("valeurs propres d'une matrice carrée, de la plus petite à la plus "
                        "grande : de combien la matrice étire ses directions propres ; "
                        "valeurs_propres([2, 1; 1, 2]) = [1, 3]", "valeurs_propres([2, 1; 1, 2])"),
    "vecteur_propre": ("vecteur propre de la k-ième valeur propre : une direction que la matrice "
                       "ne fait pas tourner ; vecteur_propre([2, 1; 1, 2], 2) = [1; 1]",
                       "vecteur_propre([2, 1; 1, 2], 2)"),
    "derivee_seconde": ("matrice n×n de la dérivée seconde, pour des fonctions mesurées en n points "
                        "entre a et b (et nulles aux bords) : D v ≈ les valeurs de f''",
                        "derivee_seconde(5, 0, 6)"),
    "diagonale": ("matrice avec ces nombres sur la diagonale, 0 ailleurs ; diagonale([1; 2]) = "
                  "[1, 0; 0, 2]", "diagonale([1; 2; 3])"),
    "developpe": ("développe : distribue tous les produits ; developpe((x + 1)^2) = x^2 + 2x + 1",
                  "developpe((x + 1)^3)"),
    "factorise": ("factorise : écrit en produit de facteurs ; factorise(x^2 - 1) = (x - 1)(x + 1)",
                  "factorise(x^2 - 1)"),
    "simplifie": ("simplifie : la forme la plus courte trouvée ; "
                  "simplifie(sin(x)^2 + cos(x)^2) = 1", "simplifie(sin(x)^2 + cos(x)^2)"),
    "hermite": ("polynôme d'Hermite de degré n : H0 = 1, H1 = 2x, H2 = 4x^2 - 2… ; "
                "H(n+1) = 2x Hn - 2n H(n-1)", "hermite(3, x)"),
    "harmonique": ("harmonique sphérique réelle Y(l, m) : la forme d'une orbitale (s, p, d…) "
                   "selon la direction (θ, φ) ; l de 0 à 8, m de -l à l",
                   "harmonique(1, 0, θ, φ)"),
    "laguerre": ("polynôme de Laguerre : laguerre(n, x) ; généralisé : laguerre(n, a, x), "
                 "celui de l'atome d'hydrogène", "laguerre(2, x)"),
    "norme": ("longueur d'un vecteur : racine carrée de la somme des carrés, norme([3; 4]) = sqrt(3^2 + 4^2) = 5", "norme([3, 4])"),
}

OPERATORS: list[tuple[str, str, str]] = [
    ("+  -", "addition, soustraction", "x + 1"),
    ("*  /", "multiplication, division", "x * (x - 1) / 2"),
    ("^", "puissance (** marche aussi)", "x^3"),
    ("( )", "parenthèses", "(x + 1)^2"),
    ("!", "factorielle : 5! = 1·2·3·4·5 = 120 ; x! se trace (fonction Gamma) ; "
          "« !! » est refusé, écrivez (3!)!", "5! / (2! 3!)"),
    ("<  >  <=  >=  ==  !=", "comparaison : vaut 1 si c'est vrai, 0 sinon ; 0 < x < 1 "
                              "s'enchaîne ; un seul = sert à définir", "5 (x > 0)"),
    ("<<  >>", "décalage des chiffres binaires de n crans : a << n = a × 2^n, a >> n = partie "
               "entière de a / 2^n (mettez des parenthèses : << passe après + et -)", "(x << 1) + 1"),
    ("2x", "multiplication implicite : 2x, 2 sin(x), x(x+1)", "3x^2 - 2x + 1"),
    ("sin x", "les parenthèses peuvent être omises avec une seule variable", "2 sin x"),
]

PROPERTIES: list[tuple[str, str, str, str]] = [
    ("couleur", "2D et 3D",
     ", ".join(COLORS) + ", noms anglais (red, navy…) ou code #rrggbb",
     "automatique"),
    ("épaisseur", "courbes 2D", "nombre entre 0 et 20 (3,5 accepté)", "2"),
    ("style", "courbes 2D", ", ".join(LINE_STYLES).replace("pointilles", "pointillés")
     + " ; bâtons pour un vecteur tracé (un trait par nombre, comme un spectre)", "plein"),
    ("palette", "surfaces 3D",
     ", ".join(PALETTES) + " (ignorée si une couleur est donnée)", "viridis"),
    ("durée", "courbes animées (x, t)",
     "durée d'une boucle : t va de 0 à durée puis recommence (la plus longue l'emporte ; "
     "une ligne animation {durée: …} fixe la boucle de tout le graphique)", "10"),
    ("légende", "2D et 3D",
     'texte ajouté après le nom dans la légende du dessin, entre guillemets "…" ou « … » '
     "s'il contient des virgules", "aucune"),
    ("aire", "courbes y = f(x)",
     "aire coloriée sous la courbe entre deux bornes : aire: 0 à 2 (hachurée sous l'axe, "
     "comptée en négatif) ; sa valeur s'affiche dans la légende", "aucune"),
    ("intervalle", "courbes y = f(x)",
     "la courbe n'est tracée que pour x entre deux bornes : intervalle: 0 à 30 (ex. des "
     "années, une durée qui ne peut pas être négative) ; la vue se cadre dessus",
     "tous les x"),
    ("vue", "courbes y = f(x) à valeurs complexes",
     "ce qu'on montre d'une fonction complexe : re et im (Re en trait plein, Im en tirets), "
     "re, im, module (|ψ|), densité (|ψ|², la probabilité de présence), argument (l'angle), "
     "phase (|ψ|² rempli, colorié selon l'angle)", "re et im"),
    ("départ", "flèches : trace(v) d'un vecteur ou d'un complexe",
     "point d'où part la flèche : départ: u met v au bout de u (addition bout à bout)",
     "l'origine"),
    ("début", "courbes paramétrées (t)", "première valeur de t (un nombre ou une formule : π/2)",
     "0"),
    ("fin", "courbes paramétrées (t)", "dernière valeur de t", "2π"),
    ("mobile", "courbes paramétrées (t)",
     "oui : un point parcourt la courbe, de début à fin, en fin - début secondes", "non"),
    ("ombres", "courbes paramétrées (t)",
     "oui : le point mobile et ses ombres sur les deux axes (pointillés)", "non"),
    ("vitesse", "courbes paramétrées (t)",
     "oui : la flèche du vecteur vitesse c'(t) accrochée au point mobile ; un nombre : son "
     "échelle (0.3 : trois fois plus courte)", "non"),
    ("coupe", "nuages ψ(r, θ, φ)",
     "oui : seulement une tranche fine passant par le centre (l'intérieur se voit)", "non"),
]

EXAMPLES: list[tuple[str, str]] = [
    ("Trigonométrie", """\
f(x) = sin(x)
g(x) = cos(x)
h(x) = f(x) + g(x)

trace(f {couleur: bleu}, g {couleur: orange})
trace(h {couleur: vert, épaisseur: 4})
"""),
    ("Sinusoïde avec lettres grecques", """\
# Tapez \\lambda puis espace pour λ, \\phi pour φ, \\pi pour π (ou menu Insertion, Ctrl+G)
A = 2            # amplitude
λ = 3            # longueur d'onde
φ = π / 4        # phase
B = 1            # décalage vertical

onde(x) = A * sin(2π * x / λ + φ) + B

trace(onde {épaisseur: 3})
"""),
    ("Onde progressive (animation)", """\
# t est le temps : p(x, t) est une courbe animée (barre de lecture sous le graphique)
A = 1            # amplitude
λ = 2π           # longueur d'onde
f = 0.5          # fréquence
φ = 0            # phase

p(x, t) = A * sin(2π * (x / λ - f * t) + φ)
base(x) = A * sin(2π * x / λ + φ)

trace(base {style: tirets})
trace(p {épaisseur: 3, durée: 4})     # t va de 0 à 4, puis recommence
"""),
    ("Variables : une onde réglable", """\
amplitude = 2
frequence = 3
phase = pi / 4

onde(x) = amplitude sin(frequence x + phase)

trace(onde {épaisseur: 3})
"""),
    ("Trajet en voiture : une fonction et sa dérivée", """\
# x = temps écoulé (minutes). Trajet en ville avec un feu rouge à 5 min.
vmax = 1        # vitesse maximale : 1 km/min = 60 km/h
cycle = 5       # minutes entre deux arrêts : départ (0), feu rouge (5), arrivée (10)

distance(x) = vmax / 2 * (x - cycle / (2π) * sin(2π * x / cycle))
tangente(x, t) = distance(t) + distance'(t) * (x - t)

trace(distance {épaisseur: 3, légende: "compteur kilométrique (km)"})
trace(distance' {couleur: rouge, légende: "compteur de vitesse, sa dérivée (1 = 60 km/h)"})
trace(tangente {couleur: gris, style: tirets, durée: 10, légende: "si je gardais ma vitesse"})

affiche("à 2,5 min : ", distance(2.5), " km parcourus, à ", distance'(2.5) * 60, " km/h")
affiche("au feu rouge (5 min) : ", distance'(5) * 60, " km/h")
"""),
    ("Polynôme, dérivée et tangente", """\
p(x) = x^3 / 4 - 3x
tg(x) = p(1) + p'(1) (x - 1)       # tangente en x = 1

# p' : dérivée calculée exactement, tracée directement
trace(p {épaisseur: 3}, p' {style: tirets}, tg {couleur: gris})
"""),
    ("Dérivées partielles", """\
s(x, y) = sin(x) * cos(y)
sx(x, y) = derive(s(x, y), x)      # ∂s/∂x

trace(sx {palette: plasma})
"""),
    ("Asymptotes", """\
f(x) = 1 / x
g(x) = tan(x)

trace(f {couleur: rouge}, g {couleur: violet, style: pointillés})
"""),
    ("Fonction intermédiaire", """\
# a sert à définir b et c, mais n'est pas citée dans trace : elle n'est pas dessinée
a(x) = exp(-x^2 / 4)
b(x) = a(x) * cos(4x)
c(x) = a(x)

trace(b, c {couleur: gris, style: tirets})
"""),
    ("Surfaces 3D", """\
selle(x, y) = (x^2 - y^2) / 5

trace(selle {palette: plasma})
"""),
    ("Ondes circulaires", """\
r(x, y) = sqrt(x^2 + y^2)          # distance au centre, sert seulement au calcul
onde(x, y) = sin(2 r(x, y)) / (1 + r(x, y))

trace(onde {palette: turbo})
"""),
    ("Des courbes vers une surface", """\
f(x) = sin(x)
g(x) = cos(x)
s(x, y) = f(x) * g(y)       # surface construite à partir de f et g

trace(f, s {couleur: orange})
"""),
]

SHORTCUTS: list[tuple[str, str]] = [
    ("Ctrl+N / Ctrl+O", "nouveau document / ouvrir un fichier"),
    ("Ctrl+S / Ctrl+Maj+S", "enregistrer tout de suite / enregistrer sous"),
    ("F1", "cette aide"),
    ("Ctrl+J / Ctrl+Maj+J", "demander à Claude / faire vérifier la cellule en cours"),
    ("Ctrl+G", "fenêtre des lettres grecques (cliquer pour insérer)"),
    ("Ctrl+Maj+G", "fenêtre des symboles : ensembles et logique (cliquer pour insérer)"),
    ("\\lambda puis espace", "insère λ (\\Lambda : Λ) ; de même \\phi, \\omega, \\Delta…"),
    ("Molette", "zoom (2D et 3D)"),
    ("Glisser", "2D : déplacer la vue — 3D : tourner autour de la surface"),
    ("Clic droit (2D)", "menu de la vue : recadrer, exporter une image…"),
    ("Maj (2D)", "mode aimant : le réticule colle à la courbe la plus proche"),
]


def code_html(text: str) -> str:
    """Bloc de code coloré comme dans l'éditeur."""
    doc = parse_document(text)
    names, variables = doc.names, set(doc.constants)
    lines = []
    for line in text.rstrip("\n").split("\n"):
        out, pos = [], 0
        for start, length, kind in sorted(classify_line(line, names, variables)):
            if start < pos:
                continue
            out.append(escape(line[pos:start]))
            out.append(_span(line[start:start + length], kind))
            pos = start + length
        out.append(escape(line[pos:]))
        lines.append("".join(out))
    return "<pre>" + "\n".join(lines) + "</pre>"


def _span(text: str, kind: str) -> str:
    if kind.startswith("swatch:"):
        # Teinte claire opaque (Qt lit « #rrggbbaa » de travers en HTML).
        color = QColor(kind.removeprefix("swatch:"))
        r, g, b = (round(0.35 * c + 0.65 * 246) for c in (color.red(), color.green(), color.blue()))
        return f'<span style="background-color:#{r:02x}{g:02x}{b:02x}">{escape(text)}</span>'
    color, bold, italic = STYLES[kind]
    style = f"color:{color};" + ("font-weight:bold;" if bold else "") + \
        ("font-style:italic;" if italic else "")
    if kind in BACKGROUNDS:
        style += f"background-color:{BACKGROUNDS[kind]};"
    return f'<span style="{style}">{escape(text)}</span>'


def _table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<table cellspacing="0" cellpadding="5"><tr>{head}</tr>{body}</table>'


def _code(text: str) -> str:
    return code_html(text).replace("<pre>", "<code>").replace("</pre>", "</code>")


# Propriétés de format(…) : (clé, valeurs, défaut).
FORMAT_PROPERTIES = [
    ("décimales", "chiffres après la virgule, de 0 à 15", "jusqu'à 6, sans zéros inutiles"),
    ("milliers", 'oui (espace), non, ou un séparateur entre guillemets : ".", "\'", "," (la virgule décimale devient alors un point)', "non"),
    ("virgule", 'séparateur décimal : "," ou "."', '","'),
    ("couleur", "comme dans trace : rouge, bleu… ou #rrggbb (colore le nombre seul)",
     "couleur du texte"),
]


def help_html() -> str:
    functions = _table(
        ["Fonction", "Rôle", "Exemple"],
        [[_code(name), desc, _code(example)] for name, (desc, example) in FUNCTION_HELP.items()],
    )
    operators = _table(
        ["Écriture", "Rôle", "Exemple"],
        [[f"<code>{escape(op)}</code>", desc, _code(ex)] for op, desc, ex in OPERATORS],
    )
    properties = _table(
        ["Propriété", "Pour", "Valeurs", "Défaut"],
        [[f"<code>{name}</code>", target, values, default]
         for name, target, values, default in PROPERTIES],
    )
    shortcuts = _table(["Touche", "Action"], [[f"<b>{escape(k)}</b>", a] for k, a in SHORTCUTS])
    greek_table = _table(
        ["Lettre", "Nom", "Raccourci", "Signification usuelle"],
        [[f'<span style="font-size:14pt">{g.lower}&nbsp;&nbsp;{g.upper}</span>', g.name,
          f"<code>\\{g.key}</code> <code>\\{g.key.capitalize()}</code>", escape(g.meaning)]
         for g in GREEK],
    )
    symbol_table = _table(
        ["Symbole", "Mots", "Raccourci", "Se lit"],
        [[f'<span style="font-size:14pt">{s.sign}</span>', f"<code>{s.phrases[0]}</code>",
          f"<code>\\{s.key}</code>", escape(s.spoken)] for s in SYMBOLES],
    )
    examples = "".join(
        f'<h3>{escape(title)} <a href="copy:{i}">Copier</a></h3>{code_html(text)}'
        for i, (title, text) in enumerate(EXAMPLES)
    )

    return f"""
<style>
  body {{ font-family: 'Segoe UI'; font-size: 10.5pt; }}
  h1 {{ font-size: 18pt; }}
  h2 {{ font-size: 13pt; color: #1f4e79; margin-top: 18px; }}
  h3 {{ font-size: 11pt; margin-bottom: 2px; }}
  h3 a {{ font-size: 9pt; font-weight: normal; }}
  pre, code {{ font-family: Consolas, monospace; font-size: 10.5pt; }}
  pre {{ background: #f6f8fa; padding: 6px; }}
  th {{ background: #e8eef4; text-align: left; }}
  td, th {{ border-bottom: 1px solid #dde3ea; }}
</style>

<h1>Aide de Grapher</h1>
<p>Sommaire : <a href="#syntaxe">Syntaxe</a> · <a href="#operateurs">Opérateurs</a> ·
<a href="#fonctions">Fonctions</a> · <a href="#constantes">Constantes</a> ·
<a href="#variables">Variables</a> · <a href="#grec">Lettres grecques</a> ·
<a href="#composition">Utiliser ses fonctions</a> · <a href="#polynomes">Polynômes</a> · <a href="#limites">Limites</a> · <a href="#derivees">Dérivées</a> ·
<a href="#primitives">Primitives et intégrales</a> · <a href="#sommes">Sommes</a> · <a href="#equadiff">Équations différentielles</a> ·
<a href="#affiche">affiche</a> · <a href="#unites">Unités</a> · <a href="#bases">Bases</a> · <a href="#complexes">Complexes</a> · <a href="#matrices">Matrices</a> ·
<a href="#parametrees">Courbes paramétrées</a> ·
<a href="#angles">Polaires et sphériques</a> ·
<a href="#animation">Animation</a> ·
<a href="#trace">trace</a> · <a href="#place">Placer des points</a> ·
<a href="#proprietes">Propriétés</a> ·
<a href="#commentaires">Commentaires</a> · <a href="#exemples">Exemples</a> ·
<a href="#fichiers">Fichiers</a> · <a href="#cahiers">Cahiers</a> · <a href="#assistant">Assistant</a> ·
<a href="#raccourcis">Raccourcis</a></p>

<h2 id="syntaxe"><a name="syntaxe"></a>Syntaxe</h2>
<p>Un programme <b>définit</b> des variables et des fonctions, puis <b>choisit</b> celles
à dessiner avec <code>trace(…)</code>. Une variable s'écrit <code>nom = valeur</code>
(voir <a href="#variables">Variables</a>). Une fonction par ligne, sous la forme
<code>nom(variables) = formule</code>. Toute fonction doit avoir un nom.
<b>Les définitions décrivent les mathématiques ; <code>trace</code> décrit ce qu'on
montre et comment</b> (couleur, épaisseur… entre accolades).
Le tracé se met à jour pendant la frappe ; une ligne en erreur est surlignée en rose,
<b>la partie fautive est soulignée d'une vague rouge</b>, et l'erreur est expliquée
sous la cellule.</p>
{code_html('''f(x) = x^2 - 1          # courbe 2D
h(x, y) = x * y / 5      # surface 3D

trace(f {couleur: rouge}, h)   # sans trace, rien n'est dessiné
''')}
<ul>
<li>Variables : <b>(x)</b> pour une courbe, <b>(x, y)</b> pour une surface,
<b>(x, t)</b> pour une courbe animée dans le temps (voir <a href="#animation">Animation</a>),
<b>(t)</b> pour une courbe paramétrée (voir <a href="#parametrees">Courbes paramétrées</a>),
<b>(θ)</b> et <b>(θ, φ)</b> pour une distance selon une direction, <b>(r, θ, φ)</b> pour un
nuage
(voir <a href="#angles">Polaires et sphériques</a>).</li>
<li>Nom d'une fonction ou d'une variable : lettres, chiffres et _ (ex. <code>f</code>, <code>onde2</code>,
<code>vitesse_max</code>), sauf les noms réservés (<code>trace</code>, <code>affiche</code>, <code>print</code>, <code>écris</code>, <code>ecris</code>, <code>lettres</code>, <code>format</code>, <code>animation</code>, <code>convertir</code>, <code>tableau</code>, <code>en_base</code>, <code>depuis_base</code>, <code>derive</code>, <code>primitive</code>, <code>integrale</code>, <code>somme</code>, <code>det</code>,
fonctions et constantes ci-dessous).</li>
<li>Domaine affiché : en 2D, la zone visible (recalculée au zoom) ; en 3D, x et y entre -5 et 5.</li>
<li>Points non définis (<code>log(-1)</code>, <code>1/0</code>…) : simplement non tracés.</li>
</ul>

<h2 id="operateurs"><a name="operateurs"></a>Opérateurs</h2>
{operators}
<p>Priorités habituelles : <code>^</code> avant <code>* /</code> avant <code>+ -</code>.
Attention : <code>-x^2</code> vaut <code>-(x^2)</code>.</p>

<h2 id="fonctions"><a name="fonctions"></a>Fonctions prédéfinies</h2>
{functions}

<h2 id="constantes"><a name="constantes"></a>Constantes</h2>
{_table(["Nom", "Valeur"], [[_code("pi"), "π ≈ 3,14159"], [_code("e"), "e ≈ 2,71828"],
                            [_code("i"), "le nombre complexe tel que i² = -1 (voir "
                             '<a href="#complexes">Nombres complexes</a>)'],
                            [_code("infini") + ", " + _code("oo"),
                             "∞, pour les bornes d'une intégrale : integrale(f(x), x, 0, infini)"]])}
<p>Les nombres s'écrivent avec un point : <code>3.14</code>, <code>0.5</code>,
<code>1e-3</code> (= 0,001).</p>

<h2 id="variables"><a name="variables"></a>Variables</h2>
<p>Une ligne <code>nom = valeur</code> définit une variable, utilisable ensuite dans les
fonctions et les autres variables. Changer sa valeur met à jour tout ce qui l'utilise.</p>
{code_html('''lgt = 2
a = 2 pi
b = a^2 / lgt + 1         # calcul à partir d'autres variables
f(x) = sin(x) + lgt

trace(f)
''')}
<ul>
<li>La valeur est un nombre : elle peut utiliser les variables et les fonctions définies
plus haut (<code>c = f(1)</code>), mais pas <code>x</code> ni <code>y</code>
(pour cela, écrivez une fonction).</li>
<li>Pour les dérivées, une variable est une constante : avec <code>k = 3</code>,
la dérivée de <code>k x^2</code> est <code>6x</code>.</li>
<li>Une variable se définit avant d'être utilisée, n'a pas de propriétés de rendu
et ne se cite pas dans <code>trace</code>.</li>
<li>Une variable n'est jamais suivie d'une parenthèse, pour ne pas la confondre avec une
fonction : écrivez <code>a x</code> ou <code>a*(x + 1)</code>, pas <code>a(x + 1)</code>.
<code>x</code> et <code>y</code> ne peuvent pas recevoir de valeur.</li>
<li>Dans le code, <b>vos fonctions</b> sont en gras bleu-vert et <b>vos variables</b> en
violet sur fond violet pâle, de leur définition à chacune de leurs utilisations.</li>
<li>Sa valeur s'affiche en bas de la fenêtre (curseur sur sa ligne) et au survol de son nom.</li>
</ul>

<h3>Calculer avec des lettres : lettres</h3>
<p><code>lettres a, b</code> déclare des lettres <b>sans valeur</b> : chacune est un nombre réel
quelconque, et le calcul la garde telle quelle, comme <code>x</code>.</p>
{code_html('''lettres a, b, c
affiche(developpe((a + b)^2))          # ⟶ a^2 + 2ab + b^2
affiche(factorise(a^2 - b^2))          # ⟶ (a - b)(a + b)
f(x) = a x^2 + b x + c
affiche(f')                            # ⟶ f'(x) = 2ax + b
affiche(integrale(x, x, 0, a))         # ⟶ a^2/2
''')}
<ul>
<li>Sans cette ligne, une lettre inconnue reste une erreur : une faute de frappe ne passe pas
inaperçue.</li>
<li>Pour dessiner une fonction qui contient une lettre, donnez-lui une valeur :
<code>a = 2</code>. Ce qui a été défini avec <code>a</code> prend cette valeur ; les
<code>affiche</code> placés au-dessus gardent la lettre.</li>
<li>Dans un cahier, les lettres servent aussi dans les cellules du dessous.</li>
</ul>

<h2 id="grec"><a name="grec"></a>Lettres grecques</h2>
<p>Les lettres grecques peuvent nommer variables et fonctions (<code>λ = 3</code>,
<code>ω(x) = …</code>) ; <code>π</code> est prédéfini comme <code>pi</code>.
Pour les saisir : tapez le raccourci puis espace (<code>\\lambda</code> → λ,
<code>\\Lambda</code> → Λ), ou ouvrez <b>Insertion › Lettres grecques</b> (Ctrl+G)
et cliquez sur la lettre.</p>
{code_html('''A = 2
λ = 3
φ = π / 4
onde(x) = A * sin(2π * x / λ + φ)
trace(onde)
''')}
<p>Les majuscules identiques à une lettre latine (Α, Β, Ε, Ζ, Η, Ι, Κ, Μ, Ν, Ο, Ρ, Τ, Υ, Χ)
sont remplacées par la lettre latine, pour éviter deux noms d'aspect identique mais
différents. Le mot <code>lambda</code> ne peut pas servir de nom (mot réservé de Python) :
écrivez <code>λ</code>.</p>
{greek_table}

<h2 id="composition"><a name="composition"></a>Utiliser ses propres fonctions</h2>
<p>Une fonction peut appeler les fonctions définies <b>plus haut</b> dans le texte,
avec n'importe quel argument :</p>
{code_html('''f(x) = sin(x)
g(x) = cos(x)
h(x) = f(x) + g(x)
k(x) = 2 f(3x + 1)
s(x, y) = f(x) * g(y)     # surface à partir de deux courbes
d(x) = s(x, 2x)           # courbe à partir d'une surface
''')}
<p>Une fonction ne peut pas s'appeler elle-même, et doit être définie avant d'être utilisée.</p>

<h2 id="limites"><a name="limites"></a>Limites</h2>
<p><code>limite(formule, x, a)</code> : la valeur dont la formule s'approche quand x s'approche
de a (un nombre, <code>infini</code> ou <code>-infini</code>), même si la formule n'a pas de
sens en a.</p>
{code_html('''affiche(limite(sin(x)/x, x, 0))            # ⟶ 1, alors que sin(0)/0 n'a pas de sens
affiche(limite((1 + 1/x)^x, x, infini))     # ⟶ e
affiche(limite(1/x, x, 0, droite))          # ⟶ +infini (gauche : -infini)
''')}
<ul>
<li><code>droite</code> ou <code>gauche</code> en 4e position : en arrivant d'un seul côté.</li>
<li>Pas de limite : un message dit pourquoi (deux valeurs différentes à gauche et à droite, ou
une formule qui oscille, comme <code>sin(x)</code> vers l'infini).</li>
<li>Pour comprendre : menu <b>Comprendre › Les limites</b>.</li>
</ul>

<h2 id="polynomes"><a name="polynomes"></a>Polynômes</h2>
<p>Un polynôme est une somme de puissances entières de x, comme <code>x^3 - 2x + 1</code>.
<code>racines(p(x), x)</code> donne les nombres réels où il s'annule, du plus petit au plus
grand (sans s, <code>racine(9)</code> est la racine carrée) ; <code>developpe</code> et <code>factorise</code> le récrivent (<code>simplifie</code>
cherche la forme la plus courte, pour toute formule) (la forme obtenue
s'affiche en bas de la fenêtre).</p>
<p><code>racines_complexes(p(x), x)</code> donne toutes les solutions, réelles ou non.</p>
{code_html('''affiche(racines(x^2 - 2, x))       # ⟶ [-sqrt(2); sqrt(2)]
affiche(racines_complexes(x^2 + 1, x))   # ⟶ [-i; i]
p(x) = developpe((x + 1)^3)        # ⟶ x^3 + 3x^2 + 3x + 1
q(x) = factorise(x^2 - 1)          # ⟶ (x - 1)(x + 1)
r(x) = simplifie(sin(x)^2 + cos(x)^2)   # ⟶ 1
h(x) = hermite(3, x)               # ⟶ 8x^3 - 12x
''')}
<p>Pour comprendre : menu <b>Comprendre › Les polynômes</b>.</p>

<h2 id="derivees"><a name="derivees"></a>Dérivées</h2>
<p>Les dérivées sont calculées <b>exactement</b> (pas d'approximation numérique).
Deux écritures :</p>
<p><b>Notation prime</b>, pour une fonction d'une variable définie dans le texte :
<code>f'</code> (dérivée), <code>f''</code> (dérivée seconde)… Elle s'utilise comme
<code>f</code>, avec n'importe quel argument, et aussi dans <code>trace</code>.</p>
{code_html('''f(x) = x^3 / 4 - 3x
fp(x) = f'(x)
tg(x) = f(1) + f'(1) (x - 1)    # tangente en x = 1
trace(f, f', f'', tg)
''')}
<p><b><code>derive(formule, variable…)</code></b>, pour dériver n'importe quelle
formule, faire des dérivées partielles ou d'ordre supérieur :</p>
{_table(["Écriture", "Résultat"], [
    [_code("derive(x^2 sin(x), x)"), "dérivée de x² sin(x)"],
    [_code("derive(s(x, y), x)"), "dérivée partielle ∂s/∂x"],
    [_code("derive(s(x, y), x, y)"), "dérivée seconde croisée ∂²s/∂x∂y"],
    [_code("derive(f(x), x, 2)"), "dérivée seconde, comme f''(x)"],
])}
<ul>
<li><code>f'</code> n'existe que pour vos fonctions d'une variable : pour une surface,
écrivez <code>derive(s(x, y), x)</code> ; pour une fonction prédéfinie, <code>derive(sin(x), x)</code>.</li>
<li>Points sans dérivée : <code>abs'</code> vaut -1 ou 1 (0 en 0), la dérivée de
<code>plancher</code> ou <code>plafond</code> vaut 0 (les sauts ne sont pas tracés).</li>
<li><b>Voir la formule obtenue :</b> en bas de la fenêtre, une ligne affiche la formule
développée de la fonction où se trouve le curseur (sur une ligne <code>trace</code>,
celles des fonctions citées). Survoler un nom, par exemple <code>f'</code>, affiche
aussi sa formule.</li>
</ul>

<h2 id="primitives"><a name="primitives"></a>Primitives et intégrales</h2>
<p>Le chemin inverse de la dérivée, calculé exactement lui aussi.</p>
{code_html('''v(x) = 3x - x^2 / 4
d(x) = primitive(v(x), x)            # 3x^2/2 - x^3/12 : la dérivée de d est v
affiche(integrale(v(x), x, 0, 12))   # ⟶ 72 : l'aire sous v entre 0 et 12
trace(v {aire: 0 à 12}, d)           # l'aire coloriée, sa valeur dans la légende
''')}
{_table(["Écriture", "Résultat"], [
    [_code("primitive(f(x), x)"), "la primitive qui vaut 0 en x = 0 (si elle y est définie)"],
    [_code("primitive(f(x), x, 0, 5)"), "celle qui vaut 5 en x = 0 (toute autre valeur de départ)"],
    [_code("integrale(f(x), x, a, b)"), "l'aire sous la courbe de a à b, comptée en négatif sous l'axe"],
    [_code("trace(f {aire: a à b})"), "colorie cette aire (hachurée sous l'axe), sa valeur dans la légende"],
    [_code("integrale(exp(-x^2), x, -infini, infini)"),
     "une borne peut être infinie (<code>infini</code> ou <code>oo</code>) : ici √π ; "
     "<code>aire: 0 à infini</code> colorie jusqu'où la courbe se voit"],
])}
<ul>
<li>Une primitive n'existe qu'<b>à une constante près</b> : x³, x³ + 1 et x³ − 5 ont la même
dérivée. Les deux derniers nombres de <code>primitive</code> choisissent laquelle.</li>
<li>Certaines fonctions n'ont pas de primitive qui s'écrive avec les fonctions usuelles
(<code>exp(-x^2)</code>, <code>sin(x)/x</code>) : un message le signale.
<code>integrale</code> donne alors une <b>valeur approchée</b>.</li>
<li>Une aire infinie (<code>integrale(1/x, x, 0, 1)</code>, <code>integrale(1/x, x, 1,
infini)</code>) est signalée, comme une aire qui oscille sans se fixer
(<code>integrale(sin(x), x, 0, infini)</code>).</li>
<li>Pour comprendre les bornes infinies : menu <b>Comprendre › Les intégrales sur un intervalle
infini</b>.</li>
<li>Un calcul trop long (plus de 3 s) est arrêté avec un message, pour que l'éditeur
ne gèle pas ; il continue en arrière-plan et sert à la frappe suivante.</li>
<li>Pour comprendre : menu <b>Comprendre › Primitives et intégrales</b>.</li>
</ul>

<h2 id="sommes"><a name="sommes"></a>Sommes : le symbole Σ</h2>
<p><code>somme(formule, n, a, b)</code> additionne la formule pour n = a, a + 1, … jusqu'à b.
Le compteur (<code>n</code>, <code>k</code>…) est un nom libre, qui n'existe qu'à l'intérieur de
la somme. Les bornes sont des entiers.</p>
{code_html('''affiche(somme(n, n, 1, 100))                 # ⟶ 5050 : 1 + 2 + … + 100
affiche(somme(1/n^2, n, 1, 100000))         # ⟶ 1.64492… : proche de π²/6
carre(x) = 4/pi somme(sin((2k - 1) x)/(2k - 1), k, 1, 20)   # un signal carré en sinus
trace(carre)
''')}
<ul>
<li>Une somme de nombres est exacte jusqu'à 200 termes (<code>somme(1/n, n, 1, 10)</code> donne
7381/2520), approchée au-delà ; au plus un million de termes.</li>
<li>Une somme qui dépend de x se trace, se dérive et s'intègre (au plus 10 000 termes).</li>
<li>Pour comprendre : menu <b>Comprendre › Les sommes</b>.</li>
</ul>

<h2 id="equadiff"><a name="equadiff"></a>Équations différentielles</h2>
<p>Une équation différentielle donne la <b>règle de changement</b> d'une fonction ; Grapher
calcule la courbe qui la suit, pas à pas, à partir des <b>conditions de départ</b>. On l'écrit
comme au tableau : l'équation (avec <code>y'</code>, <code>y''</code>…), puis la valeur de
départ, et la pente de départ pour une équation en <code>y''</code>.</p>
{code_html('''y''(x) = -y(x)        # le ressort
y(0) = 1              # position de départ
y'(0) = 0             # vitesse de départ
trace(y, y')          # y = cos(x), y' = -sin(x)
affiche(y(pi))        # ⟶ -1
''')}
<ul>
<li>À droite du <code>=</code> : x, la fonction et ses dérivées plus petites que celle de gauche
(<code>y(x)</code> ou simplement <code>y</code>), vos variables et fonctions, et t pour une
animation (la courbe est recalculée à chaque image).</li>
<li>Une condition par dérivée plus petite que l'ordre (<code>y(0)</code>, <code>y'(0)</code>…),
toutes au même point ; la courbe part de ce point vers la gauche et vers la droite.</li>
<li>La solution s'utilise comme une fonction : <code>y(2)</code>, <code>y'(x)</code>,
<code>g(x) = 2 y(x)</code>. Calcul numérique (Runge-Kutta, environ 8 chiffres justes) ; la
courbe s'arrête si la solution devient infinie.</li>
<li><code>affiche(y)</code> montre la solution en formule quand Grapher la trouve
(<code>y(x) = cos(x)</code>), sinon il dit qu'elle est calculée pas à pas, sans formule (le
pendule). <code>affiche(y'')</code> rappelle la règle.</li>
<li>Pour comprendre : menu <b>Comprendre › Les équations différentielles</b>.</li>
</ul>

<h2 id="affiche"><a name="affiche"></a>Afficher des valeurs : affiche (ou print)</h2>
<p><code>affiche(…)</code> calcule et montre des valeurs : des textes entre guillemets et des
expressions, séparés par des virgules, comme le <code>print</code> de Python
(<code>print</code> est accepté aussi). Le résultat s'affiche <b>au bout de la ligne</b>,
en gris, et dans le panneau <b>Résultats</b> sous la cellule, <b>en notation mathématique</b>
(fractions, racines, matrices : comme au tableau ; en texte si
<b>Affichage › Notation mathématique</b> est décochée). Il se met à jour pendant la frappe.</p>
{code_html('''a = 10
f(x) = x^2 / 4
affiche("a = ", a)                       # ⟶ a = 10
affiche("pente en 2 : ", f'(2))          # ⟶ pente en 2 : 1
affiche("aire du disque : ", π * a^2)    # ⟶ aire du disque : 100pi ≈ 314.159
affiche(f)                               # ⟶ f(x) = x^2/4
affiche(f')                              # ⟶ f'(x) = x/2
affiche(developpe((x + 1)^3))            # ⟶ x^3 + 3x^2 + 3x + 1
''')}
<ul>
<li>Toute expression est acceptée : un nombre (variables, <code>f(2)</code>,
<code>f'(2)</code>, <code>π</code>…) ou une formule qui dépend encore de <code>x</code>
(<code>developpe(f(x))</code>, <code>derive(x^3, x)</code>), montrée telle que Grapher la
calcule. Le nom seul d'une fonction, <code>affiche(f)</code> ou <code>affiche(f')</code>, montre
sa définition.</li>
<li>La valeur exacte est suivie d'une valeur approchée quand c'est utile
(<code>100pi ≈ 314.159</code>).</li>
<li>Comme <code>trace</code>, <code>affiche</code> peut être placé n'importe où et utiliser des
noms définis plus bas.</li>
</ul>

<h3>Écrire une formule sans la calculer : écris</h3>
<p><code>écris(…)</code> (ou <code>ecris</code>) montre une formule en notation mathématique et
s'arrête là : rien n'est calculé, rien n'est résolu, et les lettres n'ont pas besoin d'être
définies. C'est l'instruction pour noter l'énoncé d'un exercice ou une étape d'un calcul.</p>
<p><b>Plus court :</b> une ligne qui commence par une apostrophe fait la même chose.</p>
{code_html("""'2x + 1 = 7                       # comme écris(2x + 1 = 7)
'pour tout x dans R, x^2 >= 0
""")}
<p>Des lignes <code>écris</code> qui se suivent sont <b>alignées sur leur signe =</b> (ou
&lt;, ≤…), comme dans un cahier ; une ligne vide arrête l'alignement. Une ligne peut commencer
par <code>équivaut</code> ou <code>implique</code> : le ⇔ ou le ⇒ se place à gauche.</p>
{code_html('''écris(2x + 1 = 7)
écris(équivaut 2x = 6)
écris(équivaut x = 3)
''')}
{code_html('''écris(2x + 1 = 7)                 # une équation
écris(3x - 2 <= 10)               # une inéquation : <=, >=, <, > ou !=
écris(y\'\' + y = 0)                # une équation différentielle
écris("Soit ", u = 3v, " et ", v != 0)
''')}

<h3>Indices et vecteurs dans écris</h3>
<p>Le tiret bas <code>_</code> place la suite du nom en indice : <code>z_K</code> s'affiche
z<sub>K</sub>. Il s'emploie partout, y compris dans une définition (<code>z_K = 1 + i</code>).
Dans <code>écris</code>, <code>vecteur(…)</code> (ou <code>vec(…)</code>) met une flèche
au-dessus d'un nom.</p>
{code_html('''écris(z_K = 1 + i ; z_L = 1 - i ; z_M = -i sqrt(3))
écris("repère ", (O, vecteur(e_1), vecteur(e_2)))
écris(vecteur(AB) = vecteur(OB) - vecteur(OA))
''')}

<h3>Ensembles et logique dans écris</h3>
<p>Dans <code>écris(…)</code>, des mots français deviennent des symboles : <code>x dans R</code>
s'affiche x ∈ ℝ. Les symboles eux-mêmes sont acceptés aussi : par leur raccourci puis espace, ou
par <b>Insertion › Symboles</b> (Ctrl+Maj+G).</p>
{code_html('''écris(pour tout x dans R, x^2 >= 0)     # ∀ x ∈ ℝ, x² ≥ 0
écris(il existe n dans N, n > 10)       # ∃ n ∈ ℕ, n > 10
écris(x = 2 implique x^2 = 4)           # x = 2 ⇒ x² = 4
écris(S = {1; 2} union [3; 5[)          # un ensemble et un intervalle
écris({x dans R* tel que 1/x < 2})      # R* : sans 0 ; R+ : positifs ; R*+ : les deux
écris(x < 0 ou x > 1)
''')}
<ul>
<li><code>N Z D Q R C</code> désignent les ensembles de nombres seulement après
<code>dans</code> ou <code>inclus dans</code>. Ailleurs, ce sont des lettres ordinaires.</li>
<li><code>[0; 1]</code> est un intervalle après <code>dans</code> ou à côté de
<code>union</code>, <code>inter</code>, <code>privé de</code> ; ailleurs, c'est un vecteur.</li>
</ul>
{symbol_table}

<h3>Présenter les nombres : format</h3>
<p><code>format(valeur {{…}})</code> arrondit et présente un nombre dans <code>affiche</code>.
Une ligne <code>format {{…}}</code> seule fixe le format de <b>tous</b> les nombres des
<code>affiche</code> qui la suivent ; <code>format {{}}</code> revient à l'affichage
automatique (valeur exacte).</p>
{code_html('''format {décimales: 2, milliers: oui}
d = 1234567.891
affiche("distance : ", d, " km")                       # ⟶ distance : 1 234 567,89 km
affiche("précis : ", format(d {décimales: 4, couleur: rouge}))   # ⟶ 1 234 567,8910
format {}
affiche(1/3)                                           # ⟶ 1/3 ≈ 0.333333
''')}
{_table(["Propriété", "Valeurs", "Défaut"],
         [[_code(key), values, default] for key, values, default in FORMAT_PROPERTIES])}
<p>Dans <code>format(…)</code>, les propriétés données remplacent celles du format par défaut,
les autres sont gardées.</p>

<h2 id="unites"><a name="unites"></a>Unités et conversions</h2>
<p><code>convertir(valeur, unité de départ, unité d'arrivée)</code> donne la même grandeur dans
une autre unité. Le résultat est un nombre, utilisable dans les calculs. Les noms d'unités ne
sont reconnus <b>qu'à l'intérieur</b> de <code>convertir</code> et <code>tableau</code> :
ailleurs, <code>m</code> reste une variable comme les autres.</p>
{code_html('''affiche(convertir(3.5, km, m))      # ⟶ 3500
affiche(convertir(250, mL, L))      # ⟶ 0.25
affiche(convertir(2, hL, L))        # ⟶ 200 (cent litres = un hectolitre)
d = convertir(12, cm, mm)           # une variable : 120
affiche(tableau(3.5, km))           # le tableau de conversion, dans Résultats
''')}
{_table(["Grandeur", "Unités"], [
    ["longueur", "km hm dam m dm cm mm"],
    ["aire", "km2 hm2 dam2 m2 dm2 cm2 mm2 (ou m², cm²…), ha (hectare) a (are) ca (centiare)"],
    ["volume", "km3 hm3 dam3 m3 dm3 cm3 mm3 (ou m³…)"],
    ["contenance", "kL hL daL L dL cL mL (ou l minuscule : ml, cl…) ; 1 L = 1 dm³"],
    ["masse", "t (tonne) q (quintal) kg hg dag g dg cg mg"],
])}
<ul>
<li>Volumes et contenances se convertissent entre eux : <code>convertir(1, m3, L)</code> donne
1000. Une longueur ne se convertit pas en litres : l'erreur le signale.</li>
<li><code>tableau(valeur, unité)</code> s'utilise seul dans <code>affiche</code>. Il place les
chiffres dans le tableau de conversion de l'école (un chiffre par colonne, deux pour les
aires, trois pour les volumes) et écrit la valeur dans chaque unité. Le tableau complet
s'affiche dans le panneau Résultats ; au bout de la ligne, seulement les égalités.</li>
<li>Pour comprendre : menu <b>Comprendre › Les conversions d'unités</b>.</li>
</ul>

<h2 id="bases"><a name="bases"></a>Bases de numération : binaire, hexadécimal…</h2>
<p><code>en_base(valeur, base)</code> écrit un nombre dans une autre base, de 2 à 36 (au-delà
de 9, les chiffres continuent avec les lettres : A = 10, B = 11… Z = 35). C'est une
<b>écriture</b>, pas un nombre : elle s'utilise dans <code>affiche</code>. Un décimal qui ne
tombe pas juste se termine par <b>…</b> : ses chiffres continuent à l'infini.</p>
<p><code>depuis_base("chiffres", base)</code> fait l'inverse : les chiffres, entre guillemets,
donnent un nombre, utilisable dans tous les calculs. <code>0b101</code> (binaire),
<code>0o17</code> (octal) et <code>0xFF</code> (hexadécimal) s'écrivent aussi directement.</p>
{code_html('''affiche(en_base(255, 2))            # ⟶ 11111111
affiche(en_base(255, 16))           # ⟶ FF
affiche(en_base(10, 3))             # ⟶ 101
affiche(en_base(0.5, 2))            # ⟶ 0,1
affiche(en_base(0.1, 2))            # ⟶ 0,000110011001… (ne s'arrête jamais)
affiche(depuis_base("FF", 16))      # ⟶ 255
affiche(depuis_base("0,1", 2))      # ⟶ 0.5
couleur = 0xFF8000                  # une couleur en hexadécimal : 16744448
''')}
<ul>
<li>Pour comprendre : menu <b>Comprendre › Les bases de numération</b>.</li>
</ul>

<h2 id="complexes"><a name="complexes"></a>Nombres complexes</h2>
<p><code>i</code> est le nombre tel que <b>i² = -1</b>. Un complexe s'écrit
<code>a + bi</code> : <code>3 + 4i</code>, <code>-2i</code>, <code>exp(i π/4)</code>. Les
calculs sont exacts, et <code>sqrt(-4)</code> donne <code>2i</code>.</p>
{code_html('''z = 3 + 4i
w = 1 - 2i
affiche(z * w)                        # ⟶ 11 - 2i
affiche(abs(z), " ", arg(z))          # module 5, argument (l'angle) ≈ 0.927 rad
affiche(re(z), " ", im(z), " ", conj(z))   # ⟶ 3 4 3 - 4i
affiche(exp(i π))                     # ⟶ -1 (formule d'Euler)
affiche(format(exp(i π/4) {décimales: 2}))   # ⟶ 0,71 + 0,71i
''')}
<p><b>Le plan complexe</b> : <code>a + bi</code> est le point (a, b).</p>
<ul>
<li><code>place(z)</code> marque le <b>point</b> et écrit son nom (voir
<a href="#place">Placer des points</a>).</li>
<li><code>trace(z)</code> dessine le nombre <code>z</code> en <b>flèche</b> depuis l'origine
(<code>couleur</code>, <code>épaisseur</code>, <code>style</code>, <code>légende</code>). Un
vecteur <code>[a; b]</code> se trace de la même façon. <code>départ: u</code> fait partir la
flèche du bout de <code>u</code> : <code>trace(u, v {{départ: u}})</code> montre l'addition
bout à bout.</li>
<li>Une fonction de t qui rend un complexe est une <b>courbe</b> : le point
(re z(t), im z(t)). Elle a les propriétés des courbes paramétrées (<code>début</code>,
<code>fin</code>, <code>mobile</code>, <code>ombres</code>, <code>vitesse</code>) :
<code>z(t) = exp(i t)</code> est le cercle trigonométrique.</li>
<li>Une fonction de x qui rend un complexe, comme <code>psi(x) = exp(3i x)</code>, se trace
avec sa <b>partie réelle</b> en trait plein et sa <b>partie imaginaire</b> en tirets. La
propriété <code>vue</code> choisit autre chose : <code>module</code>, <code>densité</code>
(|ψ|²), <code>argument</code>, ou <code>phase</code> (|ψ|² colorié selon l'angle : rouge pour
0, cyan pour π).</li>
<li>Une fonction sans <code>i</code>, comme <code>sqrt(x)</code>, reste réelle : sa courbe
s'arrête en 0, même si <code>sqrt(-4)</code> donne bien 2i dans un calcul.</li>
</ul>
{code_html('''psi(x) = exp(-(x - 2)^2 / 2) exp(3i x)   # un paquet d'ondes
trace(psi {vue: phase})               # |ψ|², colorié selon la phase
''')}
{code_html('''z = 2 + i
trace(z {couleur: bleu}, w {couleur: rouge})
w = i z                               # multiplier par i : un quart de tour
tour(t) = z exp(i t)                  # z qui tourne
trace(tour {mobile: oui, couleur: gris, style: tirets})
''')}
<p>Pour comprendre : menu <b>Comprendre › Les nombres complexes</b>.</p>

<h2 id="matrices"><a name="matrices"></a>Matrices et vecteurs</h2>
<p>Une matrice s'écrit entre crochets : <b>la virgule sépare les colonnes, le point-virgule
les lignes</b>. La forme Python <code>[[1, 2], [3, 4]]</code> est acceptée aussi. Une grande
matrice peut s'écrire sur plusieurs lignes : tant que le crochet n'est pas fermé, la ligne
suivante continue la matrice.</p>
{code_html('''A = [1, 2; 3, 4]
v = [1; 2]                     # vecteur colonne
M = [ 1,  2,  3;
      4,  5,  6;
      7,  8, 10]
affiche("det = ", det(A))      # ⟶ det = -2
affiche(inv(A))                # ⟶ [-2, 1; 1.5, -0.5]
affiche(A * v)                 # ⟶ [5; 11]
affiche(A[1, 2], v[2])         # ⟶ 2 2
''')}
{_table(["Écriture", "Sens"], [
    [_code("A + B"), "somme (deux matrices de même taille)"],
    [_code("2 A"), "multiplication par un nombre"],
    [_code("A * B") + ", " + _code("A * v"), "produit matriciel"],
    [_code("A^2") + ", " + _code("A^-1"), "puissance, inverse (matrice carrée)"],
    [_code("A[1, 2]") + ", " + _code("v[2]"),
     "élément ligne 1, colonne 2 ; élément d'un vecteur (indices à partir de 1)"],
    [_code("det(A)") + ", " + _code("inv(A)") + ", " + _code("transpose(A)"),
     "déterminant, inverse, transposée"],
    [_code("identite(3)") + ", " + _code("norme(v)"), "matrice identité, longueur d'un vecteur"],
])}
<p>Une fonction peut donner une matrice, par exemple une rotation d'angle x. Elle s'utilise
dans <code>affiche</code> mais ne se dessine pas :</p>
{code_html('''R(x) = [cos(x), -sin(x); sin(x), cos(x)]
affiche(R(π/2) * [1; 0])       # ⟶ [0; 1]
''')}
<p>Les calculs sont exacts (<code>1/3</code>, <code>sqrt(2)/2</code>) ; <code>format</code>
s'applique à chaque élément. La transposée s'écrit <code>transpose(A)</code> : <code>A'</code>
est réservé aux dérivées.</p>
<p><b>Une fonction vue comme un vecteur.</b> <code>echantillon(f(x), x, a, b, n)</code> mesure
f en n points régulièrement répartis à l'intérieur de [a, b] et donne le vecteur de ces n
valeurs. Un vecteur de plus de 3 nombres se trace comme une courbe, en disant où répartir ses
points ; <code>derivee_seconde(n, a, b)</code> est la matrice qui en fait la dérivée seconde
(fonctions nulles aux bords).</p>
{code_html('''v = echantillon(sin(x), x, 0, pi, 20)   # 20 nombres
D = derivee_seconde(20, 0, pi)
w = D v                                  # presque -sin : (sin)'' = -sin
trace(v {intervalle: 0 à pi}, w {intervalle: 0 à pi})
''')}
<p>Un grand vecteur s'affiche en abrégé : les premiers nombres, « … », les derniers.
Pour comprendre : menu <b>Comprendre › Les fonctions comme des vecteurs</b>.</p>

<h2 id="parametrees"><a name="parametrees"></a>Courbes paramétrées</h2>
<p>Une fonction de <b>t seul</b> qui rend un point <code>[x, y]</code> décrit une courbe
parcourue par ce point quand t avance : cercles, ellipses, spirales, trajectoires. Elle peut
faire ce qu'une courbe <code>y = f(x)</code> ne sait pas faire : revenir en arrière, se croiser,
boucler.</p>
{code_html('''c(t) = [cos(t), sin(t)]                 # un cercle de rayon 1
spirale(t) = [t cos(t), t sin(t)]
balle(t) = [5t, 10t - 4.9 t^2]           # une balle lancée : x et y selon le temps
trace(c {ombres: oui})                   # un point tourne, avec ses ombres sur les axes
trace(spirale {début: 0, fin: 6π})
trace(balle {début: 0, fin: 2.04, mobile: oui})
''')}
<ul>
<li>t va de <code>début</code> à <code>fin</code> (par défaut de 0 à 2π, un tour).</li>
<li><code>mobile: oui</code> : un point parcourt la courbe, de début à fin, en fin − début
secondes, puis recommence (barre de lecture sous le graphique). <code>ombres: oui</code> ajoute
ses ombres sur les deux axes : pour le cercle, le cosinus et le sinus.</li>
<li>Le repère devient orthonormé (un cercle reste rond) et la vue se cadre sur la courbe
quand elle apparaît.</li>
<li><b>Dérivée</b> : on dérive chaque coordonnée, <code>c'(t) = [x'(t), y'(t)]</code>. C'est le
<b>vecteur vitesse</b> du point : tangent à la courbe, sa longueur (<code>norme(c'(t))</code>)
est la vitesse. <code>vitesse: oui</code> le dessine en flèche accrochée au point mobile : elle va
là où serait le point une unité de t plus tard s'il continuait tout droit. Un nombre change
son échelle (<code>vitesse: 0.3</code> : trois fois plus courte). <code>trace(c')</code> dessine
le chemin de l'extrémité de ce vecteur.</li>
</ul>

<h2 id="angles"><a name="angles"></a>Coordonnées polaires et sphériques</h2>
<p>Une fonction de <b>θ</b> donne une distance au centre pour chaque direction : le point est
à la distance r(θ), dans la direction de l'angle θ (en radians, depuis l'axe horizontal).
Une fonction de <b>θ et φ</b> fait de même dans l'espace : θ est l'angle depuis l'axe
vertical (0 en haut, π en bas), φ l'angle autour de lui ; elle se dessine en 3D.</p>
{code_html('''r(θ) = 1 + cos(θ)                    # une cardioïde (2D)
s(θ, φ) = harmonique(2, 0, θ, φ)     # une orbitale d (3D)
trace(r, s)
''')}
<ul>
<li>θ et φ s'écrivent aussi <code>theta</code> et <code>phi</code>.</li>
<li>Une courbe polaire a les propriétés des courbes paramétrées (<code>début</code>,
<code>fin</code>, <code>mobile</code>…), avec θ à la place de t.</li>
<li>Une fonction de <b>r, θ et φ</b>, comme <code>psi(r, θ, φ) = r exp(-r/2)
harmonique(1, 0, θ, φ)</code>, se dessine en <b>nuage de points</b> (en 3D) : des positions
tirées au hasard selon |ψ|², serrées là où ψ est grande (le nuage d'un électron).
<code>coupe: oui</code> n'en garde qu'une tranche passant par le centre.</li>
<li>En 3D, la distance dessinée est |valeur| : <b>bleu</b> là où la fonction est positive,
<b>rouge</b> là où elle est négative. La plus grande distance est ramenée à 4 cases, la
légende indique l'agrandissement.</li>
</ul>
<p>Pour comprendre : menu <b>Comprendre › Les coordonnées polaires et sphériques</b>.</p>

<h2 id="animation"><a name="animation"></a>Animation : le temps t</h2>
<p>Une fonction de <code>(x, t)</code> est une <b>courbe animée</b> : <code>t</code> est le
temps. Elle se dessine en 2D, et une barre apparaît sous le graphique :
lecture / pause, retour à t = 0, curseur pour choisir l'instant, valeur de t et vitesse
(×0.25 à ×4). À vitesse ×1, une seconde réelle vaut une unité de t.</p>
{code_html('''λ = 2π
f = 0.5
p(x, t) = sin(2π * (x / λ - f * t))   # onde qui avance vers la droite
trace(p {durée: 4})                   # t va de 0 à 4, puis recommence
''')}
<h3>Régler la durée de la boucle</h3>
<p>La barre de lecture fait avancer t de 0 jusqu'à une <b>durée</b>, puis tout recommence
à 0. Cette durée se règle à trois endroits :</p>
<table>
<tr><th>Où</th><th>S'écrit</th><th>Effet</th></tr>
<tr><td>courbe animée <code>(x, t)</code></td><td><code>trace(p {{durée: 4}})</code></td>
<td>t va de 0 à 4 pour cette courbe (10 par défaut). Un nombre.</td></tr>
<tr><td>point mobile d'une courbe paramétrée</td>
<td><code>trace(c {{mobile: oui, début: 0, fin: 2π}})</code></td>
<td>le point parcourt t de début à fin, en <code>fin - début</code> secondes, puis
repart du début (pas de <code>durée</code> ici).</td></tr>
<tr><td><b>tout le graphique</b>, sur sa propre ligne</td>
<td><code>animation {{durée: 50 * 12}}</code></td>
<td>longueur de la boucle de la barre de lecture. Un nombre ou une formule
(jusqu'à 36000).</td></tr>
</table>
<p>Sans ligne <code>animation</code>, la boucle dure autant que la plus longue des durées
ci-dessus : avec un point qui fait un tour en 12 s et un autre en 22,6 s, tout recommence au
bout de 22,6 s, et le premier saute de là où il en était à son point de départ.
<code>animation {{durée: …}}</code> l'emporte sur toutes les durées des courbes. Choisissez
une durée longue pour laisser chaque mouvement continuer à son rythme : jusqu'à la fin de la
boucle, chaque courbe animée et chaque point mobile boucle sur son propre parcours, sans
à-coup.</p>
{code_html('''terre(t) = [cos(2π t / 12), sin(2π t / 12)]        # un tour en 12 s
mars(t) = [1.5 cos(2π t / 22.6), 1.5 sin(2π t / 22.6)]   # un tour en 22,6 s
animation {durée: 600}       # 10 minutes avant que tout recommence
trace(terre {mobile: oui, fin: 12}, mars {mobile: oui, fin: 22.6})
''')}
<h3>À savoir</h3>
<ul>
<li>Courbes fixes et animées se mélangent dans un même <code>trace</code>.</li>
<li><code>t</code> s'utilise partout : variables et fonctions définies plus haut, dérivées
(<code>derive(p(x, t), t)</code> donne la vitesse de chaque point).
<code>t</code> ne peut pas recevoir de valeur ni servir de nom.</li>
<li>En mode aimant (Maj), l'étiquette indique aussi l'instant : <code>p(1.2, t = 0.75) = …</code>.</li>
</ul>

<h2 id="trace"><a name="trace"></a>Choisir ce qui est dessiné : trace</h2>
<p><b>Seules les fonctions citées dans <code>trace(…)</code> sont dessinées</b>, et la
légende suit l'ordre de la liste. Sans <code>trace</code>, rien n'est dessiné.
Les fonctions non citées servent seulement à en définir d'autres.
Le rendu de chaque fonction se règle entre accolades, juste après son nom.</p>
{code_html('''f(x) = sin(x)
g(x) = cos(x)
s(x, y) = f(x) * g(y)

trace(f {épaisseur: 3}, f' {style: tirets})    # g n'est pas tracée
trace(s {couleur: orange})
''')}
<ul>
<li>On cite des noms, sans parenthèses ni variables : <code>trace(f, s)</code>,
pas <code>trace(f(x))</code>. Les dérivées s'y citent aussi, avec leur propre rendu :
<code>trace(f' {{style: tirets}})</code>.</li>
<li><code>trace</code> peut être placé n'importe où (en général à la fin) et peut citer des
fonctions définies plus bas. Plusieurs lignes <code>trace</code> s'additionnent : une ligne
par fonction reste lisible quand les propriétés sont nombreuses.</li>
</ul>

<h2 id="place"><a name="place"></a>Placer ou tracer un point, un segment : place et segment</h2>
<p><code>place(…)</code> marque des <b>points</b> et écrit leur nom à côté ;
<code>segment(A, B)</code> relie deux points. Un point est un nombre complexe
<code>a + bi</code> ou des coordonnées <code>[x; y]</code>. (<code>trace(z)</code> dessine, lui,
une flèche depuis l'origine.)</p>
{code_html('''z_K = 1 + i
z_L = 1 - i
A = [-1; 2]                              # par ses coordonnées
place(z_K {nom: "K"}, z_L {nom: "L", couleur: bleu}, A)
place(2 - i {nom: "M", marque: croix})   # une formule convient aussi
segment(z_K, z_L)
segment(z_L, A {couleur: vert, style: tirets})
''')}
<ul>
<li>Pour un point : <code>nom</code> (sinon, le nom de la variable ; <code>nom: ""</code> n'écrit
rien), <code>marque</code> (<code>rond</code> ou <code>croix</code>), <code>couleur</code>,
<code>légende</code>.</li>
<li>Pour un segment : <code>couleur</code>, <code>épaisseur</code>, <code>style</code>,
<code>légende</code>, après le deuxième point.</li>
<li>Le repère est orthonormé, sauf si une courbe <code>y = f(x)</code> est tracée dans le même
dessin. Un point de cette courbe s'écrit <code>[2; f(2)]</code>.</li>
</ul>

<h2 id="proprietes"><a name="proprietes"></a>Propriétés de rendu</h2>
<p>Entre accolades après le nom, dans <code>trace</code> :
<code>trace(f {{couleur: rouge, épaisseur: 2}})</code>. Chaque propriété s'écrit
<code>clé: valeur</code>, séparées par des virgules ; les décimales s'écrivent avec un point
(<code>épaisseur: 2.5</code>). Majuscules et accents sont facultatifs
(<code>epaisseur</code> = <code>Épaisseur</code>).</p>
<p><b>Légende</b> : un texte libre, ajouté après le nom dans la légende du dessin (2D et 3D)
pour expliquer ce que représente la courbe. Mettez-le entre guillemets s'il contient
des virgules :</p>
{code_html('''v(x) = 3x^2
trace(v {couleur: rouge, légende: "vitesse, en km/h"})    # affiche : v(x) — vitesse, en km/h
''')}
{properties}

<h2 id="commentaires"><a name="commentaires"></a>Commentaires</h2>
<p>Un commentaire commence par <code>#</code> en début de ligne, ou par <code>#</code>
suivi d'un espace en fin de ligne. <code>#ff0000</code> (sans espace) reste une couleur.</p>

<h2 id="exemples"><a name="exemples"></a>Exemples</h2>
<p>« Copier » met l'exemple dans le presse-papiers : collez-le dans une cellule avec Ctrl+V.</p>
{examples}

<h2 id="fichiers"><a name="fichiers"></a>Fichiers</h2>
<ul>
<li>Le fichier en cours est <b>enregistré automatiquement</b> une seconde après la dernière frappe.</li>
<li>Un document sans nom est gardé dans un brouillon, retrouvé au lancement suivant ;
<b>Fichier › Enregistrer sous</b> lui donne un nom.</li>
<li>Au démarrage, le dernier fichier ouvert est rechargé ;
<b>Fichier › Récents</b> liste les 10 derniers.</li>
<li>La <b>gomme</b> de la barre d'icônes (ou <b>Fichier › Effacer le cahier</b>) met tout le document
à la corbeille, après confirmation.</li>
</ul>

<h2 id="cahiers"><a name="cahiers"></a>Le document : texte et cellules</h2>
<p>Un document est un <b>cahier</b> : du texte et des cellules de code, comme les fiches de
Comprendre. Chaque cellule a ses résultats et son dessin juste en dessous, recalculés pendant
la frappe. <b>Une cellule voit tout ce qui est défini dans les cellules au-dessus</b> ; une
nouvelle définition d'un nom remplace l'ancienne (ce qui a été défini avant la garde). Ce
qu'une cellule dessine ou affiche reste dans cette cellule.</p>
<ul>
<li><b>Un texte s'écrit comme dans un traitement de texte</b> : cliquez dedans, une barre
apparaît au-dessus : <b>G</b> gras (Ctrl+B), <i>I</i> italique (Ctrl+I), &lt;/&gt; code,
<b>A</b> couleur du texte, Titre 1, 2, 3 (cliquer à nouveau : texte normal), listes à puces ou
numérotées. <b>Source</b> montre le Markdown enregistré dans le fichier, qu'on peut aussi
modifier directement. Ctrl+clic sur un lien l'ouvre.</li>
<li>À droite de chaque bloc : ↑ ↓ pour le déplacer, ✕ pour le supprimer, +T et +C pour ajouter
un texte ou une cellule de code en dessous. Les boutons « + Texte » et « + Code » en bas
ajoutent à la fin.</li>
<li><b>Hors écriture, une cellule montre son code en notation mathématique</b>, comme au
tableau : une formule par ligne, les commentaires en texte, le résultat d'un
<code>affiche</code> au bout de sa ligne. Un clic repasse au code, le curseur sur la ligne
cliquée. <b>Pendant qu'on écrit</b>, seule la ligne du curseur (ou les lignes sélectionnées)
montre son code, les autres restent en formules. Une ligne en erreur reste en code ; <b>Affichage › Notation
mathématique</b> (Ctrl+M) garde toujours le code.</li>
<li><b>⤢ Agrandir</b> (Ctrl+E pour la cellule en cours) ouvre le dessin dans une grande
fenêtre, animation comprise ; elle suit les changements de la cellule. Ctrl+molette zoome dans
un dessin, la molette seule fait défiler le document.</li>
<li><b>Insertion › Texte / Cellule de code</b> (Ctrl+Maj+T, Ctrl+Maj+C) ajoute sous la cellule
en cours.</li>
<li>Le fichier <code>.graph</code> est du Markdown, les cellules dans des blocs
<code>```grapher</code> ; un document d'une seule cellule, sans texte, reste du code seul
(comme les anciens fichiers).</li>
<li><b>Comprendre › Chercher dans les fiches</b> (Ctrl+Maj+K, ou le champ en haut des fiches)
trouve une notion : <code>discriminant</code> montre les extraits qui en parlent, fiche par fiche.
Un clic sur un extrait ouvre la fiche à cet endroit, les mots surlignés ; ▲ ▼ passent au passage
précédent ou suivant, <b>← Résultats</b> revient à la liste. Majuscules, accents et pluriel ne
comptent pas. <b>Aide › Chercher dans l'aide</b> (Ctrl+Maj+H) fait de même ici.</li>
<li>Dans une fiche, <b>Ajouter à mon cahier</b> met l'exemple dans une cellule à la fin du
document ; <b>Copier dans un nouveau cahier</b> fait de la fiche entière un nouveau document,
pour l'annoter et la garder.</li>
</ul>

<h2 id="assistant"><a name="assistant"></a>L'assistant</h2>
<p><b>Assistant › Demander à Claude</b> (Ctrl+J) ouvre un onglet à droite : on y pose une question
de mathématiques, de physique, ou sur Grapher. Claude reçoit la question, le cahier en cours avec
ses résultats, et cette aide ; il écrit sa réponse dans un <b>cahier à part</b>, sans jamais
modifier le vôtre.</p>
<ul>
<li><b>Expert</b> : la réponse la plus aboutie, sans explication sauf si on la demande.</li>
<li><b>Professeur</b> : explique, et peut faire un cours entier.</li>
<li><b>Assistant pédagogique</b> : aide à résoudre un exercice, sans donner la réponse.</li>
<li><b>Vérifier ma cellule</b> (Ctrl+Maj+J) fait vérifier le calcul de la cellule en cours ; ce
qui est écrit dans la question (« je cherche la hauteur maximale ») est joint.</li>
<li><b>Copier dans un nouveau cahier</b> fait de la réponse un document à soi. Les conversations
sont gardées dans <b>Assistant › Réponses précédentes</b>.</li>
<li><b>Recherche internet</b> : cochée, Claude cherche sur internet quand il le juge nécessaire
(donnée récente, valeur mesurée, source) et donne ses sources en liens (Ctrl+clic pour les ouvrir).
Décochée, il n'y a pas accès. Les recherches sont facturées en plus.</li>
<li>Claude peut noter des idées pour améliorer les fiches ou Grapher : <b>Assistant › Suggestions
d'amélioration</b>.</li>
<li>Il faut une clé API d'Anthropic (<b>Assistant › Clé API</b>) ; les questions sont facturées au
compte de cette clé.</li>
</ul>

<h2 id="raccourcis"><a name="raccourcis"></a>Raccourcis et souris</h2>
{shortcuts}
<p>En 2D, survoler le graphique affiche un réticule et les coordonnées du curseur.
En maintenant <b>Maj</b>, le réticule s'accroche à la courbe la plus proche et affiche
sa valeur exacte, par exemple <code>h(0.85) = 1.411</code>.</p>
"""


class HelpWindow(QWidget):
    """Fenêtre indépendante : reste ouverte à côté de l'éditeur."""

    def __init__(self, parent=None, window: bool = True):
        # window=False : un onglet de la fenêtre principale plutôt qu'une fenêtre à part.
        super().__init__(parent, Qt.WindowType.Window if window else Qt.WindowType.Widget)
        self.setWindowTitle("Aide — Grapher")
        self.resize(780, 860)

        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(self._on_link)
        self.browser.setHtml(help_html())
        self.results = QTextBrowser()   # les résultats d'une recherche, à la place de l'aide
        self.results.setOpenLinks(False)
        self.results.anchorClicked.connect(self._on_link)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.browser)
        self.pages.addWidget(self.results)
        self.search = SearchBar(self, "Chercher dans l'aide : point, couleur, intégrale…")
        self.search.asked.connect(self._show_results)
        self.search.moved.connect(self._go_to)

        self.status = QLabel()
        self.status.setStyleSheet("color: #067d17; padding: 2px 6px;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.search)
        layout.addWidget(self.pages, stretch=1)
        layout.addWidget(self.status)

        if window:
            QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self.close)

    def _on_link(self, url: QUrl) -> None:
        if url.scheme() == "copy":
            title, text = EXAMPLES[int(url.path())]
            QGuiApplication.clipboard().setText(text)
            self.status.setText(f"Exemple « {title} » copié : collez-le dans l'éditeur (Ctrl+V).")
        elif url.scheme() == "passage":
            self._open_found(url.toString().partition(":")[2])
        elif url.scheme() == "plus":
            at = self.results.verticalScrollBar().value()
            self.search.expand(url.toString().partition(":")[2])
            self.results.verticalScrollBar().setValue(at)
        elif url.scheme() == "chercher":
            self.search.search(QUrl.fromPercentEncoding(
                url.toString().partition(":")[2].encode()))
        elif url.hasFragment():
            self.browser.scrollToAnchor(url.fragment())

    # --- recherche ----------------------------------------------------------------

    def _show_results(self, query: str) -> None:
        from grapher.recherche import aide, results_html   # import tardif : il importe ce module

        self.browser.setExtraSelections([])
        if query:
            self.results.setHtml(results_html(query, self.search.expanded, aide))
        self.pages.setCurrentWidget(self.results if query else self.browser)

    def _open_found(self, target: str) -> None:
        from grapher.recherche import aide, find_target

        _, first, places = find_target(self.search.query, target, aide)
        self.pages.setCurrentWidget(self.browser)
        self.search.open(places, first)

    def _cursor(self, place) -> QTextCursor:
        document = self.browser.document()
        cursor = QTextCursor(document)
        start = document.findBlockByNumber(place.block).position()
        cursor.setPosition(start + place.start)
        cursor.setPosition(start + place.end, QTextCursor.MoveMode.KeepAnchor)
        return cursor

    def _go_to(self, place) -> None:
        """L'aide sur ce passage ; tous les mots trouvés de la rubrique sont surlignés."""
        selections = []
        for other in self.search.places:
            selection = QTextEdit.ExtraSelection()
            selection.cursor = self._cursor(other)
            selection.format.setBackground(QColor("#ffb74d" if other == place else "#ffe58a"))
            selections.append(selection)
        self.browser.setExtraSelections(selections)

        def scroll() -> None:
            bar = self.browser.verticalScrollBar()
            y = self.browser.cursorRect(self._cursor(place)).top() + bar.value()
            bar.setValue(y - self.browser.viewport().height() // 3)

        scroll()
        QTimer.singleShot(0, self, scroll)   # la page vient de reprendre sa largeur
