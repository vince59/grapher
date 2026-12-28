"""Ensembles et logique : les symboles de écris(…), et les mots français qui les remplacent.

« écris(pour tout x dans R, x^2 >= 0) » s'affiche ∀ x ∈ ℝ, x² ≥ 0. Le symbole tapé tel quel, ou
par son raccourci (« \\dans » suivi d'une espace devient « ∈ »), donne la même chose. Rien n'est
calculé : ces symboles ne servent qu'à écrire.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Symbole:
    sign: str               # ∈
    phrases: tuple[str, ...]   # mots reconnus dans écris ; le premier est celui qu'on montre
    key: str                # raccourci : \dans
    latex: str
    spoken: str             # comment on le lit
    meaning: str


SYMBOLES: list[Symbole] = [
    Symbole("∈", ("dans", "appartient à", "appartient a"), "dans", "\\in",
            "appartient à", "l'élément est dans l'ensemble"),
    Symbole("∉", ("pas dans",), "pasdans", "\\notin",
            "n'appartient pas à", "l'élément n'est pas dans l'ensemble"),
    Symbole("⊂", ("inclus dans",), "inclus", "\\subset",
            "est inclus dans", "tous les éléments du premier ensemble sont dans le second"),
    Symbole("⊄", ("pas inclus dans",), "pasinclus", "\\not\\subset",
            "n'est pas inclus dans", "un élément au moins du premier n'est pas dans le second"),
    Symbole("∪", ("union",), "union", "\\cup",
            "union", "les éléments de l'un ou de l'autre, ou des deux"),
    Symbole("∩", ("inter",), "inter", "\\cap",
            "inter (intersection)", "les éléments communs aux deux"),
    Symbole("∖", ("privé de", "prive de"), "prive", "\\setminus",
            "privé de", "les éléments du premier, sans ceux du second"),
    Symbole("∅", ("vide",), "vide", "\\varnothing",
            "l'ensemble vide", "l'ensemble qui n'a aucun élément"),
    Symbole("∀", ("pour tout", "pour tous", "pour toute", "quel que soit"), "pourtout",
            "\\forall", "pour tout", "ce qui suit est vrai pour chacun, sans exception"),
    Symbole("∃", ("il existe",), "existe", "\\exists",
            "il existe", "il y en a au moins un"),
    Symbole("∃!", ("il existe un unique",), "unique", "\\text{∃!}\\,",
            "il existe un unique", "il y en a un, et un seul"),
    Symbole("⇒", ("implique",), "implique", "\\Rightarrow",
            "implique", "si la gauche est vraie, alors la droite aussi"),
    Symbole("⇔", ("équivaut à", "équivaut", "equivaut a", "equivaut"), "equivaut",
            "\\Leftrightarrow", "équivaut à", "vraies ensemble ou fausses ensemble"),
    Symbole("±", ("plus ou moins",), "pm", "\\pm",
            "plus ou moins", "une fois avec +, une fois avec - : deux valeurs d'un coup"),
    Symbole("ℕ", ("dans N",), "NN", "\\mathbb{N}",
            "N, les entiers naturels", "0, 1, 2, 3… : pour compter"),
    Symbole("ℤ", ("dans Z",), "ZZ", "\\mathbb{Z}",
            "Z, les entiers relatifs", "… -2, -1, 0, 1, 2… : avec les négatifs"),
    Symbole("𝔻", ("dans D",), "DD", "\\mathbb{D}",
            "D, les nombres décimaux", "un nombre fini de chiffres après la virgule : 2,75"),
    Symbole("ℚ", ("dans Q",), "QQ", "\\mathbb{Q}",
            "Q, les nombres rationnels", "les fractions d'entiers : 1/3"),
    Symbole("ℝ", ("dans R",), "RR", "\\mathbb{R}",
            "R, les nombres réels", "tous les points d'une droite : √2, π"),
    Symbole("ℂ", ("dans C",), "CC", "\\mathbb{C}",
            "C, les nombres complexes", "tous les points du plan : 3 + 2i"),
]

LATEX = {s.sign: s.latex for s in SYMBOLES}
# N, Z, D, Q, R, C écrits après « dans » : les ensembles de nombres.
NOMBRES = {"N": "ℕ", "Z": "ℤ", "D": "𝔻", "Q": "ℚ", "R": "ℝ", "C": "ℂ"}
RACCOURCIS = {s.key: s.sign for s in SYMBOLES}

# « pas inclus dans » avant « inclus dans », avant « dans ».
PHRASES: list[tuple[tuple[str, ...], str]] = sorted(
    ((tuple(phrase.split()), s.sign) for s in SYMBOLES if s.sign not in NOMBRES.values()
     for phrase in s.phrases),
    key=lambda pair: -len(pair[0]))
PHRASES.insert(0, (("tel", "que"), "|"))
PHRASES.insert(0, (("tels", "que"), "|"))

# Les mêmes mots dans le texte, pour les colorer.
MOTS = re.compile(r"(?<!\w)(?:" + "|".join(
    r"\s+".join(map(re.escape, words)) for words, _ in PHRASES) + r")(?!\w)")
