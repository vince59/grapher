"""Fiches « Comprendre » : des cours courts qui expliquent les mathématiques.

Chaque fiche est un fichier Markdown de ``grapher/cours/`` :

    ---
    titre: Le déterminant
    theme: Matrices
    mots: det                   # mots du langage qui mènent à la fiche (Ctrl+clic, F1)
    resume: une phrase, montrée au survol du mot
    voir: matrice, inverse      # fiches liées (une fiche pas encore écrite est « à venir »)
    ordre: 8                    # rang dans l'ordre de lecture (menus, sommaire)
    ---
    # Titre
    texte… et des exemples à lancer :

    ```grapher
    A = [2, 3; 1, 2]
    affiche(det(A))
    ```

Chaque bloc ``grapher`` reçoit un lien « Ajouter à mon cahier ».
Une ligne ``![description](images/nom.png)`` affiche une image de ``grapher/cours/images/``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QImageReader, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSplitter,
    QStackedWidget,
    QTextBrowser,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

COURS_DIR = Path(__file__).resolve().parent / "cours"
EXAMPLE_LANGUAGE = "grapher"
# ![description](images/pascal.png) : une image de grapher/cours/, seule sur sa ligne. Les images
# sont dessinées en double résolution (nettes sur les écrans haute densité) : affichées à 50 %.
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")


@dataclass
class Fiche:
    id: str                       # nom du fichier sans .md : « determinant »
    title: str
    theme: str
    words: list[str]
    summary: str
    see: list[str]
    body: str                     # Markdown, sans l'en-tête
    examples: list[str] = field(default_factory=list)   # blocs ```grapher, dans l'ordre
    order: int = 999              # ordre de lecture conseillé


def parse_fiche(fiche_id: str, text: str) -> Fiche:
    """Lit l'en-tête (entre deux lignes « --- ») et le corps d'une fiche."""
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", text, re.S)
    if not match:
        raise ValueError(f"{fiche_id} : en-tête --- … --- manquant")
    header: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if line.strip():
            key, _, value = line.partition(":")
            header[key.strip()] = value.strip()
    missing = {"titre", "theme", "resume"} - header.keys()
    if missing:
        raise ValueError(f"{fiche_id} : il manque {', '.join(sorted(missing))}")

    def listing(key: str) -> list[str]:
        return [item.strip() for item in header.get(key, "").split(",") if item.strip()]

    body = match.group(2)
    examples = re.findall(rf"^```{EXAMPLE_LANGUAGE}\s*\n(.*?)^```\s*$", body, re.S | re.M)
    order = int(header["ordre"]) if header.get("ordre", "").isdigit() else 999
    return Fiche(fiche_id, header["titre"], header["theme"], listing("mots"),
                 header["resume"], listing("voir"), body, examples, order)


@lru_cache(maxsize=1)
def load_fiches() -> dict[str, Fiche]:
    """Toutes les fiches, par identifiant (chargées une fois)."""
    return {path.stem: parse_fiche(path.stem, path.read_text(encoding="utf-8"))
            for path in sorted(COURS_DIR.glob("*.md"))}


def ordered_fiches() -> list[Fiche]:
    """Les fiches dans l'ordre de lecture : par thème (le thème de la première fiche
    à lire d'abord), puis par rang."""
    fiches = list(load_fiches().values())
    first = {}
    for fiche in fiches:
        first[fiche.theme] = min(first.get(fiche.theme, fiche.order), fiche.order)
    return sorted(fiches, key=lambda f: (first[f.theme], f.theme, f.order, f.title))


def fiche_for_word(word: str | None) -> Fiche | None:
    """La fiche d'un mot du langage (« det »), None s'il n'en a pas."""
    if not word:
        return None
    word = word.rstrip("'")
    return next((f for f in load_fiches().values() if word in f.words), None)


# --- Markdown -> HTML ---------------------------------------------------------

def _inline(text: str) -> str:
    """**gras**, *italique*, `code`, [texte](fiche:id)."""
    from grapher.help import code_html   # import tardif : help importe l'éditeur

    # Le code est mis de côté (marques \x00n\x00) : le gras peut ainsi l'entourer.
    codes: list[str] = []

    def keep(match: re.Match) -> str:
        html = code_html(match.group(1)).replace("<pre>", "<code>").replace("</pre>", "</code>")
        codes.append(html)
        return f"\x00{len(codes) - 1}\x00"

    text = escape(re.sub(r"`([^`]+)`", keep, text), quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<i>\1</i>", text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
    return re.sub("\x00(\\d+)\x00", lambda m: codes[int(m.group(1))], text)


def _image_html(description: str, relative: str) -> str:
    path = COURS_DIR / relative
    size = QImageReader(str(path)).size()
    if not size.isValid():
        return f'<p><i>image introuvable : {escape(relative)}</i></p>'
    return (f'<p align="center"><img src="{QUrl.fromLocalFile(str(path)).toString()}" '
            f'width="{size.width() // 2}" height="{size.height() // 2}" '
            f'alt="{escape(description)}"></p>')


def markdown_html(body: str) -> str:
    """Le petit Markdown des fiches : titres, paragraphes, listes, code, exemples, images."""
    from grapher.help import code_html

    html = []
    for part in markdown_parts(body):
        if part[0] == "html":
            html.append(part[1])
        else:
            _, code, example = part
            html.append(f'<div class="example">{code_html(code)}</div>')
            html.append(f'<p class="try"><a href="essayer:{example}">'
                        "▶ Ajouter à mon cahier</a></p>")
    return "\n".join(html)


def markdown_parts(body: str) -> list[tuple]:
    """La fiche en morceaux : ("html", texte mis en forme) et ("example", code, rang) pour
    chaque bloc grapher (dans la page vivante, il devient une cellule qu'on modifie)."""
    from grapher.help import code_html

    html: list = []
    paragraph: list[str] = []
    items: list[str] = []
    ordered = False   # la liste en cours est numérotée (1. 2. 3.)
    example = 0

    def flush() -> None:
        if paragraph:
            html.append(f"<p>{_inline(' '.join(paragraph))}</p>")
            paragraph.clear()
        if items:
            tag = "ol" if ordered else "ul"
            html.append(f"<{tag}>" + "".join(f"<li>{_inline(i)}</li>" for i in items)
                        + f"</{tag}>")
            items.clear()

    lines = body.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if image := IMAGE.fullmatch(stripped):
            flush()
            html.append(_image_html(*image.groups()))
        elif stripped.startswith("```"):
            flush()
            language = stripped[3:].strip()
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            code = "\n".join(block) + "\n"
            if language == EXAMPLE_LANGUAGE:
                html.append(("example", code, example))
                example += 1
            else:
                html.append(f'<div class="example">{code_html(code)}</div>')
        elif stripped.startswith("|"):   # tableau : | a | b |, la 2e ligne est |---|---|
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                # \| : une barre dans la cellule (le module |ψ|), pas un séparateur.
                row = lines[i].strip().removeprefix("|")
                row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
                cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row)]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            table = ['<table cellspacing="0" cellpadding="5" border="1" '
                     'style="border-style: solid; border-color: #c8d3dd">']
            for number, cells in enumerate(rows):
                tag = "th" if number == 0 else "td"
                table.append("<tr>" + "".join(f"<{tag}>{_inline(c)}</{tag}>" for c in cells)
                             + "</tr>")
            html.append("".join(table) + "</table>")
        elif heading := re.match(r"(#{1,3})\s+(.*)", stripped):
            flush()
            level = len(heading.group(1))
            html.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
        elif stripped.startswith("- "):
            if paragraph or ordered:
                flush()
            ordered = False
            items.append(stripped[2:])
        elif not paragraph and (numbered := re.match(r"\d{1,2}\.\s+(.*)", stripped)):
            if not ordered:
                flush()
            ordered = True
            items.append(numbered.group(1))
        elif items and stripped and line.startswith("  "):   # suite d'un élément de liste
            items[-1] += " " + stripped
        elif not stripped:
            flush()
        else:
            if items:
                flush()
            paragraph.append(stripped)
        i += 1
    flush()
    # Les morceaux de texte consécutifs n'en font qu'un.
    parts: list[tuple] = []
    for piece in html:
        if isinstance(piece, tuple):
            parts.append(piece)
        elif parts and parts[-1][0] == "html":
            parts[-1] = ("html", parts[-1][1] + "\n" + piece)
        else:
            parts.append(("html", piece))
    return parts


STYLE = """
<style>
h1 { color: #1f3b57; }
h2 { color: #1f3b57; margin-top: 18px; }
h3 { color: #2e5c8a; }
pre { background: #f6f8fa; padding: 8px; }
p.try { margin-top: 2px; }
td.resume { color: #4a5d70; font-style: italic; }
</style>
"""


def fiche_parts(fiche: Fiche) -> list[tuple]:
    """La fiche en morceaux pour la page vivante : comme fiche_html, mais chaque exemple
    reste un morceau ("example", code, rang)."""
    parts = markdown_parts(fiche.body)
    header = (f'<p style="color:#7a8a99">{escape(fiche.theme)} · '
              f'<i>{escape(fiche.summary)}</i></p>')
    if parts and parts[0][0] == "html":
        parts[0] = ("html", parts[0][1].replace("</h1>", "</h1>" + header, 1))
    if see := _see_html(fiche):
        parts.append(("html", see))
    return parts


def _see_html(fiche: Fiche) -> str:
    fiches = load_fiches()
    links = []
    for other in fiche.see:
        if other in fiches:
            links.append(f'<a href="fiche:{other}">{escape(fiches[other].title)}</a>')
        else:
            links.append(f"{escape(other.replace('-', ' '))} <i>(à venir)</i>")
    return f"<h2>Voir aussi</h2><p>{' · '.join(links)}</p>" if links else ""


def fiche_html(fiche: Fiche) -> str:
    fiches = load_fiches()
    links = []
    for other in fiche.see:
        if other in fiches:
            links.append(f'<a href="fiche:{other}">{escape(fiches[other].title)}</a>')
        else:
            links.append(f"{escape(other.replace('-', ' '))} <i>(à venir)</i>")
    see = f"<h2>Voir aussi</h2><p>{' · '.join(links)}</p>" if links else ""
    header = (f'<p style="color:#7a8a99">{escape(fiche.theme)} · '
              f'<i>{escape(fiche.summary)}</i></p>')
    body = markdown_html(fiche.body)
    # Le thème et le résumé juste sous le titre principal.
    body = body.replace("</h1>", "</h1>" + header, 1)
    return STYLE + body + see


def index_html() -> str:
    """Page d'accueil : les fiches, par thème."""
    by_theme: dict[str, list[Fiche]] = {}
    for fiche in ordered_fiches():
        by_theme.setdefault(fiche.theme, []).append(fiche)
    parts = [STYLE, "<h1>Comprendre</h1>",
             "<p>Des fiches courtes pour comprendre les notions mathématiques, avec des "
             "situations de la vie de tous les jours et des exemples à lancer dans "
             "l'éditeur.</p><p>Dans l'éditeur : <b>Ctrl+clic</b> ou <b>F1</b> sur un mot "
             "(par exemple <code>det</code>) ouvre sa fiche.</p>"]
    for theme in by_theme:
        parts.append(f"<h2>{escape(theme)}</h2><table>")
        for fiche in by_theme[theme]:
            parts.append(f'<tr><td><a href="fiche:{fiche.id}">{escape(fiche.title)}</a></td>'
                         f'<td class="resume">{escape(fiche.summary)}</td></tr>')
        parts.append("</table>")
    return "".join(parts)


# --- fenêtre ----------------------------------------------------------------

class CoursWindow(QWidget):
    """Fenêtre « Comprendre » : liste des fiches à gauche, fiche à droite.

    ``open_example(code)`` est appelée par « Ajouter à mon cahier ».
    """

    def __init__(self, open_example: Callable[[str], None], parent=None, window: bool = True):
        # window=False : dans le panneau de la fenêtre principale plutôt qu'une fenêtre à part.
        super().__init__(parent, Qt.WindowType.Window if window else Qt.WindowType.Widget)
        self.setWindowTitle("Comprendre — Grapher")
        self.resize(980, 760)
        self.open_example = open_example
        # « Copier dans un cahier » : la fenêtre principale reçoit le texte du cahier.
        self.copy_to_notebook: Callable[[str], None] | None = None
        self.current: Fiche | None = None

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemClicked.connect(self._on_item)

        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(self._on_link)
        font = self.browser.font()
        font.setPointSize(font.pointSize() + 1)
        self.browser.setFont(font)

        # L'accueil (une page de liens) ou la fiche ouverte, en page vivante.
        self.pages = QStackedWidget()
        self.pages.addWidget(self.browser)
        self.live = None
        splitter = QSplitter()
        splitter.addWidget(self.tree)
        splitter.addWidget(self.pages)
        splitter.setSizes([280, 700])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText("Chercher dans les fiches : discriminant, vecteur… (Ctrl+F)")
        self.search_field.setClearButtonEnabled(True)
        self._search_timer = QTimer(self, singleShot=True, interval=250)
        self._search_timer.timeout.connect(self._search)
        self.search_field.textEdited.connect(lambda *_: self._search_timer.start())
        self.search_field.textChanged.connect(   # la croix du champ
            lambda text: None if text else self._search_timer.start())
        self.search_field.returnPressed.connect(self._search)
        self._expanded: frozenset[str] = frozenset()   # fiches dont tous les passages sont montrés
        # Une fiche ouverte depuis la recherche : ses passages, et celui où l'on est.
        self._places: list = []
        self._at = 0
        self.found_bar = self._build_found_bar()
        layout.setSpacing(4)
        layout.addWidget(self.search_field)
        layout.addWidget(self.found_bar)
        layout.addWidget(splitter, 1)
        find = QShortcut(QKeySequence("Ctrl+F"), self, self.focus_search)
        find.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        if window:
            QShortcut(QKeySequence("Esc"), self, self.close)

        self._fill_tree()
        self.show_index()

    def _fill_tree(self) -> None:
        home = QTreeWidgetItem(["Accueil"])
        home.setData(0, Qt.ItemDataRole.UserRole, None)
        self.tree.addTopLevelItem(home)
        themes: dict[str, QTreeWidgetItem] = {}
        for fiche in ordered_fiches():
            if fiche.theme not in themes:
                themes[fiche.theme] = QTreeWidgetItem([fiche.theme])
                themes[fiche.theme].setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.tree.addTopLevelItem(themes[fiche.theme])
            item = QTreeWidgetItem([fiche.title])
            item.setData(0, Qt.ItemDataRole.UserRole, fiche.id)
            themes[fiche.theme].addChild(item)
        self.tree.expandAll()

    def _on_item(self, item: QTreeWidgetItem) -> None:
        fiche_id = item.data(0, Qt.ItemDataRole.UserRole)
        if fiche_id:
            self.show_fiche(fiche_id)
        elif item.text(0) == "Accueil":
            self.show_index()

    # --- recherche ----------------------------------------------------------------

    def _build_found_bar(self) -> QWidget:
        """« ← Résultats   2 / 7  ▲ ▼ », au-dessus d'une fiche ouverte depuis la recherche."""
        bar = QWidget()
        row = QHBoxLayout(bar)
        row.setContentsMargins(6, 0, 6, 0)
        self.found_label = QLabel()
        for text, tip, action in (
                ("← Résultats", "Revenir aux résultats de la recherche", self._search),
                ("▲", "Passage précédent", lambda: self._go_to_found(self._at - 1)),
                ("▼", "Passage suivant", lambda: self._go_to_found(self._at + 1))):
            button = QToolButton()
            button.setText(text)
            button.setToolTip(tip)
            button.setAutoRaise(True)
            button.clicked.connect(lambda _=False, a=action: a())
            row.addWidget(button)
            if action == self._search:
                row.addStretch(1)
                row.addWidget(self.found_label)
        bar.hide()
        return bar

    def focus_search(self) -> None:
        self.search_field.setFocus()
        self.search_field.selectAll()

    def search(self, query: str) -> None:
        self.search_field.setText(query)
        self._search()

    def _search(self) -> None:
        """Les résultats de ce qui est écrit dans le champ (vide : l'accueil)."""
        from grapher.recherche import results_html   # import tardif : il importe ce module

        self._search_timer.stop()
        query = self.search_field.text()
        if not query.strip():
            self.show_index()
            return
        if query != getattr(self, "_searched", None):
            self._searched, self._expanded = query, frozenset()
        self.current = None
        self.found_bar.hide()
        self.browser.setHtml(results_html(query, self._expanded))
        self.pages.setCurrentWidget(self.browser)

    def _open_found(self, target: str) -> None:
        """« second-degre/3/12/40 » : la fiche, sur ce passage, tous les mots trouvés surlignés."""
        from grapher.recherche import search

        fiche_id, *numbers = target.split("/")
        part, block, start = map(int, numbers)
        found = next((r for r in search(self.search_field.text()) if r.fiche.id == fiche_id), None)
        self.show_fiche(fiche_id)
        if found is None:
            return
        self._places = found.places
        self.live.highlight(self._places)
        self.found_bar.show()
        self._go_to_found(next((i for i, p in enumerate(self._places)
                                if (p.part, p.block, p.start) == (part, block, start)), 0))

    def _go_to_found(self, number: int) -> None:
        if self._places and self.live is not None:
            self._at = number % len(self._places)
            self.found_label.setText(f"{self._at + 1} / {len(self._places)}")
            self.live.go_to(self._places[self._at])

    def show_index(self) -> None:
        self.found_bar.hide()
        self.current = None
        self.browser.setHtml(index_html())
        self.pages.setCurrentWidget(self.browser)

    def show_fiche(self, fiche_id: str) -> None:
        fiche = load_fiches()[fiche_id]
        self.current = fiche
        self._search_timer.stop()
        self._places = []
        self.found_bar.hide()
        from grapher.cahier import LivePage   # import tardif : cahier importe l'éditeur

        if self.live is not None:
            self.pages.removeWidget(self.live)
            self.live.setParent(None)
            self.live.deleteLater()
        self.live = LivePage(fiche_parts(fiche), self._on_link, self.open_example,
                             on_copy=self._copy if self.copy_to_notebook else None)
        self.pages.addWidget(self.live)
        self.pages.setCurrentWidget(self.live)
        self.setWindowTitle(f"{fiche.title} — Comprendre — Grapher")
        self._select(fiche_id)

    def _copy(self) -> None:
        from grapher.cahier import fiche_as_cahier

        if self.current is not None and self.live is not None:
            codes = [cell.code() for cell in self.live.cells]
            self.copy_to_notebook(fiche_as_cahier(self.current.body, codes))

    def _select(self, fiche_id: str) -> None:
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            for j in range(top.childCount()):
                if top.child(j).data(0, Qt.ItemDataRole.UserRole) == fiche_id:
                    self.tree.setCurrentItem(top.child(j))

    def _on_link(self, url: QUrl) -> None:
        link = url.toString()
        scheme, _, target = link.partition(":")
        if scheme == "fiche" and target in load_fiches():
            self.show_fiche(target)
        elif scheme == "passage":
            self._open_found(target)
        elif scheme == "plus":
            self._expanded |= {target}
            at = self.browser.verticalScrollBar().value()
            self._search()
            self.browser.verticalScrollBar().setValue(at)
        elif scheme == "chercher":
            self.search(QUrl.fromPercentEncoding(target.encode()))
        elif scheme == "essayer" and self.current is not None:
            self.open_example(self.current.examples[int(target)])
