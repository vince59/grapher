"""Lettres grecques : nom français, raccourci clavier, signification usuelle.

Dans l'éditeur, « \\lambda » suivi d'une espace devient « λ », « \\Lambda » devient « Λ ».
Les majuscules qui s'écrivent comme une lettre latine (Α, Β, Ε…) sont remplacées
par la lettre latine : deux « A » d'aspect identique mais différents seraient un
piège (« variable inconnue » alors que le nom semble défini).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Greek:
    key: str          # nom du raccourci : \alpha, \Alpha
    name: str         # nom français
    lower: str
    upper: str
    latin_upper: str  # lettre latine identique à la majuscule (« A » pour Α), sinon ""
    meaning: str      # signification usuelle en mathématiques / physique


GREEK: list[Greek] = [
    Greek("alpha", "alpha", "α", "Α", "A", "angle ; coefficient ; accélération angulaire ; rayonnement α"),
    Greek("beta", "bêta", "β", "Β", "B", "angle ; coefficient ; rapport v/c ; rayonnement β"),
    Greek("gamma", "gamma", "γ", "Γ", "", "angle ; facteur de Lorentz ; photon ; Γ : fonction gamma"),
    Greek("delta", "delta", "δ", "Δ", "", "δ : petite variation, distribution de Dirac ; "
                                       "Δ : variation (Δx), discriminant, laplacien"),
    Greek("epsilon", "epsilon", "ε", "Ε", "E", "quantité très petite ; permittivité (ε₀)"),
    Greek("zeta", "zêta", "ζ", "Ζ", "Z", "fonction zêta de Riemann ; taux d'amortissement"),
    Greek("eta", "êta", "η", "Η", "H", "rendement ; viscosité dynamique"),
    Greek("theta", "thêta", "θ", "Θ", "", "angle ; température ; Θ : ordre de grandeur"),
    Greek("iota", "iota", "ι", "Ι", "I", "peu utilisé (injection, vecteur unitaire)"),
    Greek("kappa", "kappa", "κ", "Κ", "K", "courbure ; conductivité thermique ; raideur"),
    Greek("lambda", "lambda", "λ", "Λ", "", "longueur d'onde ; valeur propre ; constante de "
                                          "désintégration ; Λ : constante cosmologique"),
    Greek("mu", "mu", "μ", "Μ", "M", "moyenne ; micro (10⁻⁶) ; coefficient de frottement ; "
                                   "perméabilité (μ₀)"),
    Greek("nu", "nu", "ν", "Ν", "N", "fréquence ; viscosité cinématique"),
    Greek("xi", "xi (ksi)", "ξ", "Ξ", "", "variable aléatoire ; coordonnée ; taux d'amortissement"),
    Greek("omicron", "omicron", "ο", "Ο", "O", "quasi inutilisé (se confond avec o)"),
    Greek("pi", "pi", "π", "Π", "", "π ≈ 3,14159 (prédéfini, comme pi) ; Π : produit"),
    Greek("rho", "rhô", "ρ", "Ρ", "P", "masse volumique ; résistivité ; corrélation ; rayon"),
    Greek("sigma", "sigma", "σ", "Σ", "", "écart-type ; conductivité ; contrainte ; Σ : somme"),
    Greek("tau", "tau", "τ", "Τ", "T", "constante de temps ; couple ; période ; τ = 2π"),
    Greek("upsilon", "upsilon", "υ", "Υ", "Y", "rare (particule upsilon)"),
    Greek("phi", "phi", "φ", "Φ", "", "angle ; phase ; nombre d'or ; Φ : flux"),
    Greek("chi", "khi", "χ", "Χ", "X", "loi du χ² ; susceptibilité"),
    Greek("psi", "psi", "ψ", "Ψ", "", "fonction d'onde ; angle"),
    Greek("omega", "oméga", "ω", "Ω", "", "pulsation, vitesse angulaire (ω = 2πf) ; Ω : ohm"),
]


def upper_text(letter: Greek) -> str:
    """Ce qu'on insère pour la majuscule : la lettre latine si elles sont identiques."""
    return letter.latin_upper or letter.upper


# \alpha -> α, \Alpha -> A (latin, identique), \Delta -> Δ…
SHORTCUTS: dict[str, str] = {}
for _letter in GREEK:
    SHORTCUTS[_letter.key] = _letter.lower
    SHORTCUTS[_letter.key.capitalize()] = upper_text(_letter)

# Mots réservés de Python, le langage du programme : ils ne peuvent pas servir de nom.
PYTHON_KEYWORDS = frozenset({
    "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
    "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
    "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
    "return", "try", "while", "with", "yield",
})
