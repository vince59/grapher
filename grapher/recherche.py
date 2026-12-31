"""Chercher une notion dans les fiches « Comprendre », ou dans l'aide du langage.

La recherche ignore les majuscules, les accents et le pluriel, et trouve un mot par son début :
« Discriminants » trouve « discriminant », « tracer » trouve « trace ». Elle porte sur le texte tel qu'il est affiché (les mêmes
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
from typing import Callable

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
    """Un endroit d'une page : morceau de la page, paragraphe (ou ligne de code), colonnes."""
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


@dataclass(frozen=True)
class Source:
    """Ce qu'on ouvre : une fiche, ou une rubrique de l'aide."""
    id: str
    title: str
    words: tuple[str, ...]
    order: int
    passages: list[Passage] = field(hash=False, compare=False, repr=False)
    level: int = 1        # le niveau de son titre dans la page


Corpus = Callable[[], list[Source]]   # fiches ou aide


@dataclass
class Result:
    source: Source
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
def fiches() -> list[Source]:
    """Les paragraphes, titres, cases de tableau et lignes de code de chaque fiche."""
    return [Source(f.id, f.title, tuple(f.words), f.order, _fiche_passages(f))
            for f in load_fiches().values()]


@lru_cache(maxsize=1)
def aide() -> list[Source]:
    """L'aide du langage, une page découpée en rubriques (ses titres de niveau 2)."""
    from grapher.help import help_html

    passages = _html_passages(help_html(), 0, 2)
    starts = [i for i, p in enumerate(passages) if p.level == 2]   # avant : le sommaire
    return [Source(str(n), passages[a].text, (), n, passages[a:b], 2)
            for n, (a, b) in enumerate(zip(starts, [*starts[1:], len(passages)]))]


def _fiche_passages(fiche: Fiche) -> list[Passage]:
    found: list[Passage] = []
    section = ""
    for number, part in enumerate(fiche_parts(fiche)):
        if part[0] == "example":
            found += [Passage(number, i, line, section=section, code=True)
                      for i, line in enumerate(part[1].rstrip("\n").split("\n")) if line.strip()]
            continue
        if part[1].startswith("<h2>Voir aussi</h2>"):   # des titres d'autres fiches
            continue
        found += _html_passages(STYLE + part[1], number, 1, section)
        section = next((p.text if p.level > 1 else "" for p in reversed(found) if p.level), section)
    return found


def _html_passages(html: str, number: int, top: int, section: str = "") -> list[Passage]:
    """Les passages d'un texte mis en forme ; ``top`` : le niveau du titre de la page, qui n'est
    pas répété au-dessus de chaque extrait."""
    found: list[Passage] = []
    document = QTextDocument()
    document.setHtml(html)
    block = document.begin()
    while block.isValid():
        text = block.text()
        if text.strip():
            level = block.blockFormat().headingLevel()
            passage = Passage(number, block.blockNumber(), text, level, section,
                              code=block.blockFormat().nonBreakableLines())
            if level:
                section = text if level > top else ""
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
        if len(word) > 4 and word.endswith("er"):       # tracer, trace, tracé
            stem = re.escape(word[:-1])
        elif len(word) > 4 and word.endswith("aux"):      # orthogonaux, orthogonal
            stem = re.escape(word[:-3]) + "a(?:l|ux)"
        else:
            stem = re.escape(word[:-1] if len(word) > 3 and word[-1] in "sx" else word)
        patterns.append(rf"(?<!\w){stem}\w*")
    return [re.compile(p) for p in patterns]


def _hits(patterns: list[re.Pattern], text: str) -> list[tuple[int, int]]:
    return sorted({m.span() for pattern in patterns for m in pattern.finditer(text)})


def search(query: str, corpus: Corpus = fiches) -> list[Result]:
    """Les fiches (ou les rubriques de l'aide) qui parlent de ``query``, la plus utile d'abord. Avec plusieurs mots, on garde
    celles qui en contiennent le plus, et leurs passages qui les réunissent s'il y en a."""
    patterns = _patterns(query)
    if not patterns:
        return []
    ranked = []
    for source in corpus():
        rows = []   # (passage, positions, mots présents)
        for passage in source.passages:
            text = plain(passage.text)
            present = {i for i, pattern in enumerate(patterns) if pattern.search(text)}
            if present:
                rows.append((passage, _hits(patterns, text), present))
        named = {i for i, p in enumerate(patterns)
                 if p.search(plain(" ".join([source.title, *source.words])))}
        covered = named.union(*(present for *_, present in rows))
        if not rows:
            continue
        together = max(len(present) for *_, present in rows)
        rows = [row for row in rows if len(row[2]) == together]
        titles = [p for p in rows if p[0].level]
        score = (50 * sum(1 for p in patterns if p.search(plain(source.title)))
                 + 20 * len(named) + 10 * together + 8 * len(titles)
                 + min(sum(len(hits) for _, hits, _ in rows), 20))
        ranked.append((len(covered), Result(source, score, [(p, h) for p, h, _ in rows])))
    best = max((covered for covered, _ in ranked), default=0)
    results = [result for covered, result in ranked if covered == best]
    return sorted(results, key=lambda r: (-r.score, r.source.order))


@lru_cache(maxsize=2)
def _vocabulary(corpus: Corpus) -> dict[str, str]:
    """Les mots des textes (sans le code) : sans accents -> tel qu'écrit."""
    words: dict[str, str] = {}
    for source in corpus():
        for passage in source.passages:
            if not passage.code:
                for word in _WORD.findall(passage.text):
                    if len(word) > 3 and word.isalpha():
                        words.setdefault(plain(word), word.lower())
    return words


def suggestion(query: str, corpus: Corpus = fiches) -> str | None:
    """« discriminent » -> « discriminant » : la question avec le mot connu le plus proche."""
    changed = False
    vocabulary = _vocabulary(corpus)

    def nearest(match: re.Match) -> str:
        nonlocal changed
        close = difflib.get_close_matches(plain(match.group()), vocabulary, 1, 0.75)
        if len(match.group()) < 4 or not close or close[0] == plain(match.group()):
            return match.group()
        changed = True
        return vocabulary[close[0]]

    text = _WORD.sub(nearest, query.strip())
    return text if changed and search(text, corpus) else None


def find_target(query: str, target: str, corpus: Corpus = fiches):
    """Le lien d'un extrait, « second-degre/3/12/40 » -> (source, (morceau, paragraphe, colonne),
    tous les passages trouvés dans cette source)."""
    source_id, *numbers = target.split("/")
    places = next((r.places for r in search(query, corpus) if r.source.id == source_id), [])
    return source_id, tuple(map(int, numbers)), places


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


def _link(source: Source, place: Place, html: str, style: str = "") -> str:
    style = f' style="{style}"' if style else ""
    return (f'<a href="passage:{source.id}/{place.part}/{place.block}/{place.start}"{style}>'
            f"{html}</a>")


def results_html(query: str, expanded: frozenset[str] = frozenset(),
                 corpus: Corpus = fiches) -> str:
    """Les fiches trouvées et leurs extraits ; chaque extrait ouvre sa fiche à cet endroit.
    ``expanded`` : les sources dont on montre tous les passages."""
    results = search(query, corpus)
    what = "fiche" if corpus is fiches else "rubrique de l'aide"
    asked = escape(query.strip())
    if not results:
        html = f"{STYLE}<h1>Chercher</h1><p>Aucune {what} ne parle de « {asked} ».</p>"
        if other := suggestion(query, corpus):
            html += (f'<p>Vouliez-vous dire <a href="chercher:{escape(other)}">{escape(other)}'
                     "</a> ?</p>")
        return html
    count = len(results)
    html = [STYLE, f"<h1>« {asked} »</h1><p>{count} "
            f"{what.replace(' ', 's ', 1) if count > 1 and ' ' in what else what + 's' * (count > 1)}"
            ". Cliquez sur un extrait pour l'ouvrir à cet endroit.</p>"]
    for result in results:
        source = result.source
        html.append(f"<h2>{_link(source, result.places[0], escape(source.title))}</h2>")
        # Le titre de la source est déjà écrit au-dessus ; les autres titres d'abord, le code après.
        passages = [p for p in result.passages if p[0].level != source.level] or result.passages
        if source.id not in expanded:
            shown = sorted(passages, key=lambda p: (not p[0].level, p[0].code))[:SHOWN]
        else:
            shown = passages
        for passage, hits in shown:
            place = Place(passage.part, passage.block, *hits[0])
            if passage.section:
                html.append(f'<p style="color:#7a8a99; margin-bottom:0">{escape(passage.section)}'
                            "</p>")
            font = "; font-family:Consolas,monospace" if passage.code else ""
            html.append('<p style="margin-top:0">' + _link(
                source, place, _excerpt(passage, hits),
                f"color:#1f2328; text-decoration:none{font}") + "</p>")
        if others := len(passages) - len(shown):
            html.append(f'<p><a href="plus:{source.id}">▸ {others} autre{"s" if others > 1 else ""} '
                        f'passage{"s" if others > 1 else ""}</a></p>')
    return "".join(html)
