"""Fenêtre principale : le document est un cahier (du texte et des cellules de code, chacune
avec son dessin) ; à droite, à la demande, les fiches Comprendre, l'aide et l'assistant.

Fichiers :
- le fichier en cours est enregistré automatiquement (1 s après la dernière frappe) ;
- un document sans nom est gardé dans un brouillon, retrouvé au prochain lancement ;
- au démarrage, le dernier fichier ouvert est rechargé ;
- Fichier > Récents garde l'historique des fichiers ouverts ;
- la gomme (« Effacer le cahier ») met le fichier (ou le brouillon) à la corbeille.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from html import escape
from pathlib import Path

from PySide6.QtCore import QFile, QSettings, QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from grapher.document import (
    HEADER,
    PLACE,
    TRACE,
    VARDEF,
    Document,
    parse_document,
    split_top_level,
    strip_comment,
)
from grapher.cours import CoursWindow, fiche_for_word, ordered_fiches
from grapher.assistant_panel import AssistantPanel
from grapher.cahier import Notebook, document_blocks, document_text
from grapher.icones import icone
from grapher.mathview import MathBanner
from grapher.memoire import WindowThreadCollector
from grapher.notation import line_latex, with_result
from grapher.greek_window import GreekWindow, SymbolWindow
from grapher.help import HelpWindow

FILE_FILTER = ("Documents Grapher (*.graph *.cahier);;Texte (*.txt);;Tous les fichiers (*)")
MAX_RECENT = 10
AUTOSAVE_DELAY_MS = 1000

# Le document du premier lancement : un peu de texte, puis une cellule de code.
INTRODUCTION = """\
# Bienvenue dans Grapher

Un document mélange du **texte**, qui s'écrit comme dans un traitement de texte (gras,
couleurs, titres, listes : la barre apparaît en écrivant), et des **cellules de code** : chaque cellule a ses résultats et son dessin, juste en dessous, recalculés pendant la
frappe. Une cellule voit tout ce qui est défini dans les cellules au-dessus.
Les boutons à droite d'un bloc le déplacent, le suppriment ou ajoutent un bloc en dessous.
"""

EXAMPLE = """\
# Définitions : nom(x) = formule (deux variables : surface 3D)
f(x) = sin(x)
g(x) = x^2 / 4 - 2
h(x, y) = sin(x) * cos(y)

# Ce qui est dessiné, et comment (propriétés facultatives entre accolades)
trace(f {couleur: bleu, épaisseur: 3})
trace(g {couleur: orange, style: tirets})
trace(h {palette: viridis})
"""


def results_text(doc: Document) -> str:
    """Contenu du panneau Résultats : texte simple, ou HTML si un nombre est coloré."""
    def row(number: int, text: str, newline: str = "\n") -> str:
        # tableau(…) : plusieurs lignes, sous « L5 ⟶ », toutes avec le même retrait
        # (la flèche n'a pas la largeur d'un caractère : les colonnes resteraient décalées).
        if "\n" not in text:
            return f"L{number} ⟶ {text}"
        return f"L{number} ⟶" + "".join(f"{newline}    {line}" for line in text.split("\n"))

    if not any(color for parts in doc.output_parts.values() for _, color in parts):
        return "\n".join(row(n, text) for n, text in doc.outputs)
    rows = []
    for number, _ in doc.outputs:
        cells = "".join(
            f'<span style="color:{color}">{escape(piece)}</span>' if color else escape(piece)
            for piece, color in doc.output_parts[number]
        )
        rows.append(row(number, cells, "<br>"))
    return f'<span style="white-space: pre-wrap">{"<br>".join(rows)}</span>'


def _same_file(a: str | Path, b: str | Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None, draft_path: Path | None = None):
        super().__init__()
        self.resize(1300, 800)
        self.settings = settings or QSettings()
        self.draft_path = draft_path or Path(
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
        ) / "brouillon.graph"
        self.path: Path | None = None   # None : document sans nom (brouillon)
        self.modified = False
        self._greek: GreekWindow | None = None
        self._symbols: SymbolWindow | None = None
        self._math_enabled = self.settings.value("math_view", True, type=bool)

        # Le document : un cahier.
        self.notebook = Notebook(self._on_link)
        self.notebook.describe = self.describe_in
        self.notebook.open_word = self.open_fiche_for
        self.notebook.math = self._math_enabled
        self.notebook.changed.connect(self._on_changed)
        self.notebook.cursor_moved.connect(self._update_line)
        self.notebook.evaluated.connect(
            lambda cell: self._update_line() if cell is self.notebook.current_cell() else None)

        # Sous le document : la ligne du curseur en notation mathématique, et la formule
        # calculée de la fonction de cette ligne.
        self.math = MathBanner()
        self.formula = QLabel()
        self.formula.setStyleSheet(
            "color: #00627a; background: #eef6f8; padding: 3px 6px;"
            "font-family: Consolas, monospace; font-size: 10pt;"
        )
        self.formula.setWordWrap(True)
        self.formula.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.formula.hide()
        left = QWidget()
        layout = QVBoxLayout(left)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.toolbar = QToolBar()   # remplie avec les menus
        layout.addWidget(self.toolbar)
        layout.addWidget(self.notebook, stretch=1)
        layout.addWidget(self.math)
        layout.addWidget(self.formula)

        # À droite, à la demande : les fiches, l'aide du langage et l'assistant.
        self._cours = CoursWindow(self.open_example, window=False)
        self._cours.copy_to_notebook = self.copy_to_notebook
        self._help = HelpWindow(window=False)
        self.side = QTabWidget()
        self.side.addTab(self._cours, "Comprendre")
        self.side.addTab(self._help, "Aide")
        self.assistant = AssistantPanel(self.notebook, self._on_link, self.copy_to_notebook,
                                        self.settings, self.draft_path.parent)
        self.assistant.notebook.describe = self.describe_in
        self.assistant.notebook.open_word = self.open_fiche_for
        self.assistant.notebook.math = self._math_enabled
        self.side.addTab(self.assistant, "Assistant")
        close = QToolButton()
        close.setText("✕")
        close.setToolTip("Fermer le panneau")
        close.setAutoRaise(True)
        close.clicked.connect(self.side.hide)
        self.side.setCornerWidget(close)
        self.side.hide()

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.side)
        splitter.setSizes([760, 540])
        self.setCentralWidget(splitter)

        self._build_menu()
        self._autosave_timer = QTimer(self, singleShot=True, interval=AUTOSAVE_DELAY_MS)
        self._autosave_timer.timeout.connect(self.autosave)

    # --- la cellule en cours (le curseur, la sélection) -----------------------

    @property
    def cell(self):
        return self.notebook.current_cell()

    @property
    def editor(self):
        """L'éditeur de la cellule en cours."""
        return self.cell.editor if self.cell is not None else None

    @property
    def doc(self) -> Document:
        cell = self.cell
        return cell.doc if cell is not None and cell.doc is not None else Document()

    @property
    def results(self):
        return self.cell.results

    @property
    def plot2d(self):
        return self.cell.plot2d

    @property
    def plot3d(self):
        return self.cell.plot3d

    @property
    def animation(self):
        return self.cell.animation

    # --- démarrage --------------------------------------------------------

    def restore_session(self, path: Path | None = None) -> None:
        """Ouvre ``path``, sinon le dernier fichier, sinon le brouillon, sinon l'exemple."""
        last = self.settings.value("last_file", "", type=str)
        missing = []
        for candidate in (path, Path(last) if last else None):
            if candidate is None:
                continue
            if candidate.is_file() and self._load_file(candidate):
                break
            missing.append(str(candidate))
        else:
            text = None
            if self.draft_path.is_file():
                try:
                    text = self.draft_path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    pass
            if text is None:
                self._set_blocks([("texte", INTRODUCTION), ("code", EXAMPLE)], path=None)
            else:
                self._set_text(text, path=None)

        if missing:
            self.statusBar().showMessage(f"Fichier introuvable : {', '.join(missing)}", 10000)

    # --- menu -------------------------------------------------------------

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("&Fichier")
        new = menu.addAction("&Nouveau", QKeySequence.StandardKey.New, self.new_file)
        open_ = menu.addAction("&Ouvrir…", QKeySequence.StandardKey.Open, self.open_file)
        self.recent_menu = menu.addMenu("&Récents")
        self.recent_menu.aboutToShow.connect(self._fill_recent_menu)
        menu.addSeparator()
        save = menu.addAction("&Enregistrer", QKeySequence.StandardKey.Save, self.save)
        menu.addAction("Enregistrer &sous…", QKeySequence.StandardKey.SaveAs, self.save_as)
        menu.addSeparator()
        erase = menu.addAction("E&ffacer le cahier…", self.delete_notebook)
        menu.addSeparator()
        menu.addAction("&Quitter", QKeySequence.StandardKey.Quit, self.close)

        insert_menu = self.menuBar().addMenu("&Insertion")
        text = insert_menu.addAction("&Texte sous la cellule", QKeySequence("Ctrl+Shift+T"),
                                     lambda: self.notebook.insert_after_current("texte"))
        code = insert_menu.addAction(
            "&Cellule de code sous la cellule", QKeySequence("Ctrl+Shift+C"),
            lambda: self.notebook.insert_after_current("code"))
        insert_menu.addSeparator()
        greek = insert_menu.addAction("Lettres &grecques…", QKeySequence("Ctrl+G"), self.show_greek)
        symbols = insert_menu.addAction("&Symboles (ensembles, logique)…",
                                        QKeySequence("Ctrl+Shift+G"), self.show_symbols)

        view_menu = self.menuBar().addMenu("A&ffichage")
        fit = view_menu.addAction("&Recentrer le dessin de la cellule", QKeySequence("Ctrl+0"),
                                  self.fit_view)
        enlarge = view_menu.addAction("&Agrandir le dessin de la cellule",
                                      QKeySequence("Ctrl+E"), self.enlarge)
        math_action = view_menu.addAction("&Notation mathématique",
                                          QKeySequence("Ctrl+M"), self.toggle_math)
        math_action.setCheckable(True)
        math_action.setChecked(self._math_enabled)

        cours_menu = self.menuBar().addMenu("&Comprendre")
        cours = cours_menu.addAction("&Toutes les fiches…", QKeySequence("Ctrl+K"),
                                     self.show_cours)
        cours_menu.addAction("&Chercher dans les fiches…", QKeySequence("Ctrl+Shift+K"),
                             self.search_cours)
        cours_menu.addSeparator()
        for fiche in ordered_fiches():
            cours_menu.addAction(f"{fiche.theme} › {fiche.title}",
                                 lambda f=fiche.id: self.show_cours(f))

        assistant_menu = self.menuBar().addMenu("A&ssistant")
        ask = assistant_menu.addAction("&Demander à Claude…", QKeySequence("Ctrl+J"),
                                       self.show_assistant)
        assistant_menu.addAction("&Vérifier le calcul de la cellule", QKeySequence("Ctrl+Shift+J"),
                                 self.check_cell)
        assistant_menu.addSeparator()
        self.answers_menu = assistant_menu.addMenu("&Réponses précédentes")
        self.answers_menu.aboutToShow.connect(self._fill_answers_menu)
        assistant_menu.addAction("&Suggestions d'amélioration…", self.assistant.show_suggestions)
        assistant_menu.addSeparator()
        assistant_menu.addAction("&Clé API…", self.assistant.edit_key)

        help_menu = self.menuBar().addMenu("&Aide")
        help_ = help_menu.addAction("&Aide du langage (F1 : fiche du mot sous le curseur)",
                                    QKeySequence.StandardKey.HelpContents, self.contextual_help)
        help_menu.addAction("&Chercher dans l'aide…", QKeySequence("Ctrl+Shift+H"),
                            self.search_help)

        self._build_toolbar([
            ("nouveau", "Nouveau cahier", new),
            ("ouvrir", "Ouvrir un cahier", open_),
            ("enregistrer", "Enregistrer le cahier", save),
            ("gomme", "Effacer tout le cahier (il est mis à la corbeille)", erase),
            None,
            ("texte", "Ajouter un texte sous la cellule", text),
            ("code", "Ajouter une cellule de code sous la cellule", code),
            ("grec", "Lettres grecques", greek),
            ("symboles", "Symboles : ensembles et logique", symbols),
            None,
            ("recentrer", "Recentrer le dessin de la cellule", fit),
            ("agrandir", "Agrandir le dessin de la cellule", enlarge),
            None,
            ("comprendre", "Comprendre : toutes les fiches", cours),
            ("assistant", "Demander à Claude", ask),
            ("aide", "Aide du langage, ou fiche du mot sous le curseur", help_),
        ])

    def _build_toolbar(self, items: list[tuple[str, str, QAction] | None]) -> None:
        """La barre d'icônes au-dessus du cahier : (icône, infobulle, action du menu) ou un trait."""
        self.toolbar.setIconSize(QSize(22, 22))
        self.tools: dict[str, QAction] = {}
        for item in items:
            if item is None:
                self.toolbar.addSeparator()
                continue
            name, tip, action = item
            tool = self.toolbar.addAction(icone(name), tip, action.trigger)
            keys = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
            tool.setToolTip(f"{tip} ({keys})" if keys else tip)
            self.tools[name] = tool

    def fit_view(self) -> None:
        """Ctrl+0 : le dessin de la cellule en cours recadré (en 3D : la caméra du départ)."""
        cell = self.cell
        if cell is None:
            return
        if cell.plot2d is not None and not cell.plot2d.isHidden():
            cell.plot2d.fit_curves()
        elif cell.plot3d is not None:
            cell.plot3d.reset_view()

    def enlarge(self) -> None:
        cell = self.cell
        if cell is not None and cell.doc is not None and (cell.doc.curves or cell.doc.surfaces):
            cell.show_big()

    def show_greek(self) -> None:
        if self._greek is None:
            self._greek = GreekWindow(self.insert_text, self)
        self._greek.show()
        self._greek.raise_()
        self._greek.activateWindow()

    def show_symbols(self) -> None:
        if self._symbols is None:
            self._symbols = SymbolWindow(self.insert_text, self)
        self._symbols.show()
        self._symbols.raise_()
        self._symbols.activateWindow()

    def insert_text(self, text: str) -> None:
        """Insère au curseur de la cellule en cours (depuis les fenêtres Lettres grecques et
        Symboles)."""
        if self.editor is not None:
            if self.editor.isHidden():   # la cellule montrait ses formules : on y écrit
                self.cell.start_editing(self.editor.textCursor().blockNumber())
            self.editor.insertPlainText(text)
            self.editor.setFocus()

    def describe_in(self, doc: Document | None, word: str) -> str | None:
        """Info-bulle d'un mot dans une cellule : sa valeur ou sa formule, et sa fiche."""
        lines = [text for text in [doc.describe(word) if doc else None] if text]
        if fiche := fiche_for_word(word):
            name = word.rstrip("'")
            lines.append(f"{name} : {fiche.summary}")
            lines.append("Ctrl+clic : comprendre")
        return "\n".join(lines) or None

    def describe(self, word: str) -> str | None:
        return self.describe_in(self.doc, word)

    def open_fiche_for(self, word: str | None) -> bool:
        """Ouvre la fiche du mot ; False s'il n'en a pas."""
        fiche = fiche_for_word(word)
        if fiche is None:
            return False
        self.show_cours(fiche.id)
        return True

    def contextual_help(self) -> None:
        """F1 : la fiche du mot sous le curseur, sinon l'aide du langage."""
        editor = self.editor
        if editor is None or not self.open_fiche_for(editor.word_at(editor.textCursor())):
            self.show_help()

    def show_cours(self, fiche_id: str | None = None) -> None:
        if fiche_id:
            self._cours.show_fiche(fiche_id)
        self.side.show()
        self.side.setCurrentWidget(self._cours)

    def search_cours(self) -> None:
        self.show_cours()
        self._cours.search.focus()

    def search_help(self) -> None:
        self.show_help()
        self._help.search.focus()

    def show_help(self) -> None:
        self.side.show()
        self.side.setCurrentWidget(self._help)

    def show_assistant(self) -> None:
        self.side.show()
        self.side.setCurrentWidget(self.assistant)
        self.assistant.prompt.setFocus()

    def check_cell(self) -> None:
        self.show_assistant()
        self.assistant.check_cell()

    def _fill_answers_menu(self) -> None:
        """Les réponses gardées ; en choisir une l'ouvre dans un nouveau cahier."""
        self.answers_menu.clear()
        files = self.assistant.previous_answers()
        if not files:
            self.answers_menu.addAction("(aucune)").setEnabled(False)
        for path in files:
            self.answers_menu.addAction(path.stem, lambda p=path: self._open_answer(p))

    def _open_answer(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.critical(self, "Ouvrir", f"Impossible de lire {path} :\n{exc}")
            return
        self.copy_to_notebook(text)

    def _on_link(self, url) -> None:
        """Un lien dans un texte du document : une fiche (fiche:id) s'ouvre dans Comprendre, une
        page web dans le navigateur (rien d'autre : ni fichier, ni programme)."""
        scheme, _, target = url.toString().partition(":")
        if scheme in ("http", "https"):
            QDesktopServices.openUrl(url)
        if scheme == "fiche":
            from grapher.cours import load_fiches

            if target in load_fiches():
                self.show_cours(target)

    def open_example(self, code: str) -> None:
        """« Ajouter à mon cahier » (depuis une fiche) : une cellule à la fin du document."""
        self.notebook.add_code(code)

    def copy_to_notebook(self, text: str) -> None:
        """« Copier dans un nouveau cahier » depuis une fiche : un nouveau document."""
        if self._leave_current():
            self._set_text(text, path=None)
            self.settings.setValue("last_file", "")
            self._on_changed()   # le brouillon est écrit

    def _fill_recent_menu(self) -> None:
        self.recent_menu.clear()
        files = self.recent_files()
        if not files:
            self.recent_menu.addAction("(aucun)").setEnabled(False)
            return
        for path in files:
            label = os.path.basename(path)
            self.recent_menu.addAction(label, lambda p=path: self.open_path(p))
        self.recent_menu.addSeparator()
        self.recent_menu.addAction("Effacer l'historique", self._clear_recent)

    # --- historique (QSettings) ---------------------------------------------

    def recent_files(self) -> list[str]:
        value = self.settings.value("recent_files", [])
        if isinstance(value, str):   # QSettings rend une chaîne s'il n'y a qu'un élément
            value = [value]
        return [v for v in (value or []) if v]

    def _add_recent(self, path: Path) -> None:
        files = [f for f in self.recent_files() if not _same_file(f, path)]
        self.settings.setValue("recent_files", [str(path)] + files[: MAX_RECENT - 1])
        self.settings.setValue("last_file", str(path))

    def _remove_recent(self, path: Path) -> None:
        files = [f for f in self.recent_files() if not _same_file(f, path)]
        self.settings.setValue("recent_files", files)

    def _clear_recent(self) -> None:
        self.settings.setValue("recent_files", [])

    # --- fichiers ---------------------------------------------------------

    def text(self) -> str:
        """Le document, tel qu'il est enregistré."""
        return document_text(self.notebook.blocks_value())

    def _set_text(self, text: str, path: Path | None) -> None:
        self._set_blocks(document_blocks(text), path)

    def _set_blocks(self, blocks, path: Path | None) -> None:
        self.path = path
        self.notebook.load(blocks)
        self._autosave_timer.stop()
        self.modified = False
        self.setWindowModified(False)
        title = path.name if path else "Sans titre (brouillon)"
        self.setWindowTitle(f"{title}[*] — Grapher")
        self.statusBar().showMessage(str(path) if path else "Brouillon non nommé : "
                                     "Fichier > Enregistrer sous pour lui donner un nom")
        self._update_line()

    def _dialog_dir(self) -> str:
        if self.path:
            return str(self.path.parent)
        return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)

    def new_file(self) -> None:
        if self._leave_current():
            self._set_blocks([("code", "")], path=None)
            self.settings.setValue("last_file", "")

    def open_file(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, "Ouvrir", self._dialog_dir(), FILE_FILTER)
        if name:
            self.open_path(Path(name))

    def open_path(self, path: Path) -> None:
        path = Path(path)
        if self.path is not None and _same_file(self.path, path):
            return
        if not path.is_file():
            QMessageBox.warning(self, "Ouvrir", f"Fichier introuvable :\n{path}")
            self._remove_recent(path)
            return
        if self._leave_current():
            self._load_file(path)

    def _load_file(self, path: Path) -> bool:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.critical(self, "Ouvrir", f"Impossible de lire {path} :\n{exc}")
            return False
        self._set_text(text, path)
        self._add_recent(path)
        return True

    def _write(self, path: Path) -> bool:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(self.text(), encoding="utf-8")
        except OSError as exc:
            self.statusBar().showMessage(f"Échec de l'enregistrement de {path} : {exc}")
            return False
        return True

    def _on_changed(self) -> None:
        self.modified = True
        self.setWindowModified(True)
        self._autosave_timer.start()

    def autosave(self) -> None:
        """Enregistre le fichier en cours (ou le brouillon) s'il a changé."""
        self._autosave_timer.stop()
        if not self.modified:
            return
        target = self.path or self.draft_path
        if self._write(target):
            self.modified = False
            self.setWindowModified(False)
            what = self.path.name if self.path else "Brouillon"
            self.statusBar().showMessage(
                f"{what} enregistré automatiquement à {datetime.now():%H:%M:%S}", 5000
            )

    def save(self) -> bool:
        if self.path is None:
            return self.save_as()
        self.modified = True   # force l'écriture immédiate
        self.autosave()
        return not self.modified

    def save_as(self) -> bool:
        start = str(self.path) if self.path else str(Path(self._dialog_dir()) / "sans titre.graph")
        name, _ = QFileDialog.getSaveFileName(self, "Enregistrer sous", start, FILE_FILTER)
        if not name:
            return False
        path = Path(name)
        if not self._write(path):
            QMessageBox.critical(self, "Enregistrer sous", f"Impossible d'écrire {path}")
            return False
        if self.path is None:
            self.draft_path.unlink(missing_ok=True)  # le brouillon a maintenant un nom
        self.path = path
        self.modified = False
        self.setWindowModified(False)
        self.setWindowTitle(f"{path.name}[*] — Grapher")
        self.statusBar().showMessage(str(path))
        self._add_recent(path)
        return True

    def _leave_current(self) -> bool:
        """Enregistre le document en cours avant d'en changer.

        Un fichier nommé est simplement enregistré. Un brouillon non vide
        serait écrasé par le document suivant : on propose de le nommer.
        """
        self.autosave()
        if self.path is not None or not self.text().strip():
            return True
        box = QMessageBox(
            QMessageBox.Icon.Question, "Grapher",
            "Ce brouillon n'a pas de nom. L'enregistrer avant de continuer ?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel, self,
        )
        # Textes explicites (la traduction de Qt dit « Ne pas tenir compte »).
        box.button(QMessageBox.StandardButton.Save).setText("Enregistrer…")
        box.button(QMessageBox.StandardButton.Discard).setText("Ne pas enregistrer")
        box.button(QMessageBox.StandardButton.Cancel).setText("Annuler")
        box.setDefaultButton(QMessageBox.StandardButton.Save)
        box.exec()
        answer = box.standardButton(box.clickedButton()) if box.clickedButton() else None
        if answer == QMessageBox.StandardButton.Save:
            return self.save_as()
        if answer == QMessageBox.StandardButton.Discard:
            self.draft_path.unlink(missing_ok=True)
            return True
        return False

    def _confirm_delete(self) -> bool:
        what = f"le cahier « {self.path.name} »" if self.path else "ce brouillon"
        box = QMessageBox(
            QMessageBox.Icon.Warning, "Effacer le cahier",
            f"Effacer {what} en entier ?\nIl sera mis à la corbeille.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, self,
        )
        box.button(QMessageBox.StandardButton.Yes).setText("Effacer")
        box.button(QMessageBox.StandardButton.Cancel).setText("Annuler")
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        return box.exec() == QMessageBox.StandardButton.Yes

    def delete_notebook(self) -> None:
        """Met le cahier en cours à la corbeille, puis repart d'un document vide."""
        if not self._confirm_delete():
            return
        self.autosave()   # la corbeille reçoit la dernière version
        path = self.path
        target = path or self.draft_path
        if target.exists() and not QFile(str(target)).moveToTrash():
            QMessageBox.critical(self, "Effacer le cahier",
                                 f"Impossible de mettre à la corbeille :\n{target}")
            return
        if path is not None:
            self._remove_recent(path)
        self._set_blocks([("code", "")], path=None)
        self.settings.setValue("last_file", "")
        self.statusBar().showMessage(
            f"{path.name if path else 'Brouillon'} mis à la corbeille", 10000)

    def closeEvent(self, event) -> None:
        # Rien à demander : le fichier (ou le brouillon) est enregistré,
        # et il sera rouvert au prochain lancement.
        self.autosave()
        self.settings.setValue("last_file", str(self.path) if self.path else "")
        self.settings.sync()
        for cell in self.notebook.cells():
            for view in list(cell.big_views):
                view.close()
        self.assistant.close()
        event.accept()

    # --- la ligne du curseur ------------------------------------------------

    def toggle_math(self, enabled: bool) -> None:
        """Affichage › Notation mathématique : le bandeau et les résultats (choix mémorisé)."""
        self._math_enabled = enabled
        self.settings.setValue("math_view", enabled)
        self.notebook.set_math(enabled)
        self.assistant.notebook.set_math(enabled)
        self._update_line()

    def redraw(self) -> None:
        """Recalcule la cellule en cours tout de suite."""
        if self.cell is not None:
            self.cell.evaluate()

    def _update_line(self) -> None:
        if self.editor is None:
            self.math.show_latex(None)
            self.formula.hide()
            return
        self._update_formula()
        self._update_math()

    def _update_math(self) -> None:
        """Le bandeau suit la ligne du curseur ; rien pour trace(…), une propriété, un
        commentaire, ou une ligne en cours de frappe que le traducteur ne sait pas lire."""
        latex = None
        if self._math_enabled:
            text = self.editor.textCursor().block().text()
            functions = self.doc.odes.keys()
            latex = line_latex(text, self.doc.vectors, functions)
            # p(x) = developpe(f(x)) : le résultat suit, « = x^2 + 2x + 1 ».
            if definition := HEADER.match(strip_comment(text)):
                latex = with_result(latex, strip_comment(text),
                                    self.doc.describe(definition.group(1)),
                                    self.doc.vectors, functions)
        self.math.show_latex(latex)

    def _update_formula(self) -> None:
        """Affiche la formule calculée de la fonction (ou la valeur de la variable)
        de la ligne courante ; sur une ligne trace(…), celles des fonctions citées
        (pratique pour voir f', f'') ; sur une ligne affiche(…), son résultat."""
        cursor = self.editor.textCursor()
        line = strip_comment(cursor.block().text())
        output = dict(self.doc.outputs).get(cursor.blockNumber() + 1)
        if output is not None:
            formulas = [f"⟶  {output}"]
        else:
            if definition := HEADER.match(line) or VARDEF.match(line):
                words = [definition.group(1)]
            elif trace := TRACE.match(line) or PLACE.match(line):
                # « f {couleur: rouge} » -> « f » : on ne garde que le nom de chaque argument.
                words = [p.split("{")[0].strip() for p, _ in split_top_level(trace.group(2))]
            else:
                words = []
            formulas = [f for f in map(self.doc.describe, words) if f]
        self.formula.setText("\n".join(formulas))
        self.formula.setVisible(bool(formulas))


def install_french(app: QApplication) -> None:
    """Les boutons et fenêtres standard de Qt (Enregistrer, Annuler, Ouvrir…) en français."""
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator

    QLocale.setDefault(QLocale(QLocale.Language.French, QLocale.Country.France))
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    app._translators = []   # gardés en vie aussi longtemps que l'application
    for name in ("qtbase_fr", "qt_fr"):
        translator = QTranslator(app)
        if translator.load(name, folder):
            app.installTranslator(translator)
            app._translators.append(translator)


def main() -> None:
    app = QApplication(sys.argv)
    install_french(app)
    app._collector = WindowThreadCollector(app)   # avant tout calcul dans un autre fil
    app.setOrganizationName("Grapher")
    app.setApplicationName("Grapher")
    window = MainWindow()
    window.restore_session(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    window.show()
    sys.exit(app.exec())
