"""Chercher une notion dans les fiches « Comprendre ».

La recherche ignore les majuscules, les accents et le pluriel, et trouve un mot par son début :
« Discriminants » trouve « discriminant ». Elle porte sur le texte tel qu'il est affiché (les mêmes
morceaux que la page vivante, voir ``cours.fiche_parts``) : chaque passage trouvé garde sa place
exacte, pour ouvrir la fiche dessus.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from html import escape

from PySide6.QtGui import QTextCursor, QTextDocument

from grapher.cours import STYLE, Fiche, fiche_parts, load_fiches

SHOWN = 3        # passages montrés par fiche, les autres à la demande
AROUND = 110     # caractères gardés de chaque côté du mot trouvé
HIGHLIGHT = "#ffe58a"
_WORD = re.compile(r"\w+")
# Mots sans intérêt pour chercher, sauf si la question n'a que ceux-là.
_EMPTY = frozenset("le la les l un une des du de d et en a au aux sur dans pour par que qui quoi "
                   "est ce c s qu on je cherche info infos comment".split())


@dataclass(frozen=True)
class Place:
    """Un endroit d'une fiche : morceau de la page, paragraphe (ou ligne de code), colonnes."""
    part: int
    block: int
    start: int
    end: int


@dataclass
class Passage:
    part: int
    block: int
    text: str
    level: int = 0        # 1 à 3 pour un titre
    section: str = ""     # le titre au-dessus
    before: str = ""      # le reste de la ligne d'un tableau, la suite d'un titre
    after: str = ""
    code: bool = False


@dataclass
class Result:
    fiche: Fiche
    score: float
    passages: list[tuple[Passage, list[tuple[int, int]]]] = field(default_factory=list)

    @property
    def places(self) -> list[Place]:
        return [Place(p.part, p.block, a, b) for p, hits in self.passages for a, b in hits]


def plain(text: str) -> str:
    """Sans majuscules ni accents, à longueur égale : les positions restent justes."""
    out = []
    for char in text:
        base = unicodedata.normalize("NFD", char)[0].lower()
        out.append(base if len(base) == 1 else char)
    return "".join(out)


@lru_cache(maxsize=1)
def index() -> dict[str, list[Passage]]:
    """Les paragraphes, titres, cases de tableau et lignes de code de chaque fiche."""
    return {fiche.id: _passages(fiche) for fiche in load_fiches().values()}


def _passages(fiche: Fiche) -> list[Passage]:
    found: list[Passage] = []
    section = ""
    for number, part in enumerate(fiche_parts(fiche)):
        if part[0] == "example":
            found += [Passage(number, i, line, section=section, code=True)
                      for i, line in enumerate(part[1].rstrip("\n").split("\n")) if line.strip()]
            continue
        if part[1].startswith("<h2>Voir aussi</h2>"):   # des titres d'autres fiches
            continue
        document = QTextDocument()
        document.setHtml(STYLE + part[1])
        block = document.begin()
        while block.isValid():
            text = block.text()
            if text.strip():
                level = block.blockFormat().headingLevel()
                passage = Passage(number, block.blockNumber(), text, level, section)
                if level:
                    section = passage.text if level > 1 else ""
                    passage.section = ""
                elif table := QTextCursor(block).currentTable():
                    cell = table.cellAt(QTextCursor(block))
                    row = [table.cellAt(cell.row(), c).firstCursorPosition().block().text()
                           for c in range(table.columns())]
                    passage.before = "".join(f"{t} · " for t in row[:cell.column()])
                    passage.after = "".join(f" · {t}" for t in row[cell.column() + 1:])
                found.append(passage)
            block = block.next()
    for passage, following in zip(found, found[1:]):
        if passage.level and not following.level and not following.code:
            passage.after = f" — {following.text}"
    return found


def _patterns(query: str) -> list[re.Pattern]:
    """Un motif par mot de la question : son début, sans la marque du pluriel."""
    words = _WORD.findall(plain(query))
    words = [w for w in words if w not in _EMPTY] or words
    patterns = []
    for word in dict.fromkeys(words):
        if len(word) <= 2:        # « i », « pi » : le mot entier
            patterns.append(rf"(?<!\w){re.escape(word)}(?!\w)")
            continue
        if len(word) > 4 and word.endswith("aux"):      # orthogonaux, orthogonal
            stem = re.escape(word[:-3]) + "a(?:l|ux)"
        else:
            stem = re.escape(word[:-1] if len(word) > 3 and word[-1] in "sx" else word)
        patterns.append(rf"(?<!\w){stem}\w*")
    return [re.compile(p) for p in patterns]


def _hits(patterns: list[re.Pattern], text: str) -> list[tuple[int, int]]:
    return sorted({m.span() for pattern in patterns for m in pattern.finditer(text)})


def search(query: str) -> list[Result]:
    """Les fiches qui parlent de ``query``, la plus utile d'abord. Avec plusieurs mots, on garde
    celles qui en contiennent le plus, et leurs passages qui les réunissent s'il y en a."""
    patterns = _patterns(query)
    if not patterns:
        return []
    ranked = []
    for fiche in load_fiches().values():
        rows = []   # (passage, positions, mots présents)
        for passage in index()[fiche.id]:
            text = plain(passage.text)
            present = {i for i, pattern in enumerate(patterns) if pattern.search(text)}
            if present:
                rows.append((passage, _hits(patterns, text), present))
        named = {i for i, p in enumerate(patterns)
                 if p.search(plain(" ".join([fiche.title, *fiche.words])))}
        covered = named.union(*(present for *_, present in rows))
        if not rows:
            continue
        together = max(len(present) for *_, present in rows)
        rows = [row for row in rows if len(row[2]) == together]
        titles = [p for p in rows if p[0].level]
        score = (50 * sum(1 for p in patterns if p.search(plain(fiche.title)))
                 + 20 * len(named) + 10 * together + 8 * len(titles)
                 + min(sum(len(hits) for _, hits, _ in rows), 20))
        ranked.append((len(covered), Result(fiche, score, [(p, h) for p, h, _ in rows])))
    best = max((covered for covered, _ in ranked), default=0)
    results = [result for covered, result in ranked if covered == best]
    return sorted(results, key=lambda r: (-r.score, r.fiche.order))


@lru_cache(maxsize=1)
def _vocabulary() -> dict[str, str]:
    """Les mots des fiches (sans le code) : sans accents -> tel qu'écrit."""
    words: dict[str, str] = {}
    for passages in index().values():
        for passage in passages:
            if not passage.code:
                for word in _WORD.findall(passage.text):
                    if len(word) > 3 and word.isalpha():
                        words.setdefault(plain(word), word.lower())
    return words


def suggestion(query: str) -> str | None:
    """« discriminent » -> « discriminant » : la question avec le mot des fiches le plus proche."""
    changed = False

    def nearest(match: re.Match) -> str:
        nonlocal changed
        close = difflib.get_close_matches(plain(match.group()), _vocabulary(), 1, 0.75)
        if len(match.group()) < 4 or not close or close[0] == plain(match.group()):
            return match.group()
        changed = True
        return _vocabulary()[close[0]]

    text = _WORD.sub(nearest, query.strip())
    return text if changed and search(text) else None


# --- la page de résultats -------------------------------------------------------------------

def _excerpt(passage: Passage, hits: list[tuple[int, int]]) -> str:
    """Le passage autour des mots trouvés, qui sont surlignés."""
    text = passage.text
    start, end = max(hits[0][0] - AROUND, 0), min(hits[0][1] + AROUND, len(text))
    if start:      # coupé entre deux mots
        start = text.find(" ", start, hits[0][0]) + 1 or start
    if end < len(text):
        end = max(text.rfind(" ", hits[0][1], end), hits[0][1])
    before, after = passage.before[-AROUND:], passage.after[:AROUND]
    html = ["… " if start or before != passage.before else "", escape(before)]
    at = start
    for a, b in hits:
        if a < at or b > end:
            continue
        html += [escape(text[at:a]),
                 f'<span style="background-color:{HIGHLIGHT}">{escape(text[a:b])}</span>']
        at = b
    html += [escape(text[at:end]), escape(after) if end == len(text) else "",
             " …" if end < len(text) or after != passage.after else ""]
    return "".join(html)


def _link(fiche: Fiche, place: Place, html: str, style: str = "") -> str:
    style = f' style="{style}"' if style else ""
    return (f'<a href="passage:{fiche.id}/{place.part}/{place.block}/{place.start}"{style}>'
            f"{html}</a>")


def results_html(query: str, expanded: frozenset[str] = frozenset()) -> str:
    """Les fiches trouvées et leurs extraits ; chaque extrait ouvre sa fiche à cet endroit.
    ``expanded`` : les fiches dont on montre tous les passages."""
    results = search(query)
    asked = escape(query.strip())
    if not results:
        html = f"{STYLE}<h1>Chercher</h1><p>Aucune fiche ne parle de « {asked} ».</p>"
        if other := suggestion(query):
            html += (f'<p>Vouliez-vous dire <a href="chercher:{escape(other)}">{escape(other)}'
                     "</a> ?</p>")
        return html
    count = len(results)
    html = [STYLE, f"<h1>« {asked} »</h1><p>{count} fiche{'s' if count > 1 else ''}. Cliquez sur "
                   "un extrait pour ouvrir la fiche à cet endroit.</p>"]
    for result in results:
        fiche = result.fiche
        html.append(f"<h2>{_link(fiche, result.places[0], escape(fiche.title))}</h2>")
        # Le grand titre est déjà écrit au-dessus ; les textes passent avant le code.
        passages = [p for p in result.passages if p[0].level != 1] or result.passages
        if fiche.id not in expanded:
            shown = sorted(passages, key=lambda p: p[0].code)[:SHOWN]
        else:
            shown = passages
        for passage, hits in shown:
            place = Place(passage.part, passage.block, *hits[0])
            if passage.section:
                html.append(f'<p style="color:#7a8a99; margin-bottom:0">{escape(passage.section)}'
                            "</p>")
            font = "; font-family:Consolas,monospace" if passage.code else ""
            html.append('<p style="margin-top:0">' + _link(
                fiche, place, _excerpt(passage, hits),
                f"color:#1f2328; text-decoration:none{font}") + "</p>")
        if others := len(passages) - len(shown):
            html.append(f'<p><a href="plus:{fiche.id}">▸ {others} autre{"s" if others > 1 else ""} '
                        f'passage{"s" if others > 1 else ""}</a></p>')
    return "".join(html)
