"""Fenêtre principale : éditeur à gauche, tracés 2D / 3D à droite.

Fichiers :
- le fichier en cours est enregistré automatiquement (1 s après la dernière frappe) ;
- un document sans nom est gardé dans un brouillon, retrouvé au prochain lancement ;
- au démarrage, le dernier fichier ouvert est rechargé ;
- Fichier > Récents garde l'historique des fichiers ouverts.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from html import escape
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from grapher.document import (
    HEADER,
    TRACE,
    VARDEF,
    Document,
    parse_document,
    split_top_level,
    strip_comment,
)
from grapher.cours import CoursWindow, fiche_for_word, ordered_fiches
from grapher.editor import Editor
from grapher.mathview import MathBanner, ResultsPanel
from grapher.notation import line_latex, with_result
from grapher.greek_window import GreekWindow
from grapher.help import HelpWindow
from grapher.animation import AnimationBar
from grapher.plot2d import Plot2D
from grapher.plot3d import Plot3D

FILE_FILTER = "Graphes (*.graph);;Texte (*.txt);;Tous les fichiers (*)"
MAX_RECENT = 10
AUTOSAVE_DELAY_MS = 1000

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
        self._greek: GreekWindow | None = None

        self.doc = Document()
        self.editor = Editor()
        self.editor.describe = self.describe
        self.editor.open_word = self.open_fiche_for   # Ctrl+clic sur un mot

        # Formule calculée de la fonction sous le curseur (dérivées développées).
        self.formula = QLabel()
        self.formula.setStyleSheet(
            "color: #00627a; background: #eef6f8; padding: 3px 6px;"
            "font-family: Consolas, monospace; font-size: 10pt;"
        )
        self.formula.setWordWrap(True)
        self.formula.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.formula.hide()

        # La ligne du curseur en notation mathématique (fractions, Σ, racines…).
        self.math = MathBanner()
        self._math_enabled = self.settings.value("math_view", True, type=bool)

        # Résultats de tous les affiche(…), toujours visibles (même si la ligne est longue).
        # En notation mathématique (comme le bandeau), ou en texte si elle est désactivée.
        self.results = ResultsPanel()

        self.errors = QLabel()
        self.errors.setStyleSheet("color: #c00;")
        self.errors.setWordWrap(True)

        # Rappel quand aucune fonction n'est citée dans trace(…).
        self.hint = QLabel()
        self.hint.setStyleSheet("color: #8a5a00; background: #fff6e0; padding: 3px 6px;")
        self.hint.setWordWrap(True)
        self.hint.hide()

        left = QWidget()
        layout = QVBoxLayout(left)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor, stretch=1)
        layout.addWidget(self.math)
        layout.addWidget(self.results)
        layout.addWidget(self.formula)
        layout.addWidget(self.hint)
        layout.addWidget(self.errors)

        # Onglet 2D : le graphique et, dessous, la barre d'animation (cachée
        # tant qu'aucune courbe animée f(x, t) n'est tracée).
        self.plot2d = Plot2D()
        self.animation = AnimationBar()
        self.animation.timeChanged.connect(self.plot2d.set_time)
        self.view2d = QWidget()
        view2d_layout = QVBoxLayout(self.view2d)
        view2d_layout.setContentsMargins(0, 0, 0, 0)
        view2d_layout.setSpacing(0)
        view2d_layout.addWidget(self.plot2d, stretch=1)
        view2d_layout.addWidget(self.animation)

        self.plot3d = Plot3D()
        self.tabs = QTabWidget()
        self.tabs.addTab(self.view2d, "2D")
        self.tabs.addTab(self.plot3d, "3D")
        # Les fiches et l'aide du langage, en onglets à côté des dessins.
        self._cours = CoursWindow(self.open_example, window=False)
        self._help = HelpWindow(window=False)
        # Un cahier à soi : du texte et des cellules de code, enregistré automatiquement.
        from grapher.cahier import Notebook

        self.notebook = Notebook(self.open_example, self._notebook_link, self.settings,
                                 self.draft_path.with_name("brouillon.cahier"))
        self._cours.copy_to_notebook = self.copy_to_notebook
        self.tabs.addTab(self._cours, "Comprendre")
        self.tabs.addTab(self.notebook, "Cahier")
        self.tabs.addTab(self._help, "Aide")

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.tabs)
        splitter.setSizes([420, 880])
        self.setCentralWidget(splitter)

        self._build_menu()

        # Retrace 300 ms après la dernière frappe, enregistre 1 s après.
        self._redraw_timer = QTimer(self, singleShot=True, interval=300)
        self._redraw_timer.timeout.connect(self.redraw)
        self._autosave_timer = QTimer(self, singleShot=True, interval=AUTOSAVE_DELAY_MS)
        self._autosave_timer.timeout.connect(self.autosave)
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.cursorPositionChanged.connect(self._update_formula)
        self.editor.cursorPositionChanged.connect(self._update_math)
        self.editor.textChanged.connect(self._update_math)   # Suppr ne bouge pas le curseur
        self.editor.document().modificationChanged.connect(self.setWindowModified)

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
            text = EXAMPLE
            if self.draft_path.is_file():
                try:
                    text = self.draft_path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    pass
            self._set_text(text, path=None)

        self.notebook.restore()
        if missing:
            self.statusBar().showMessage(f"Fichier introuvable : {', '.join(missing)}", 10000)

    # --- menu -------------------------------------------------------------

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("&Fichier")
        menu.addAction("&Nouveau", QKeySequence.StandardKey.New, self.new_file)
        menu.addAction("&Ouvrir…", QKeySequence.StandardKey.Open, self.open_file)
        self.recent_menu = menu.addMenu("&Récents")
        self.recent_menu.aboutToShow.connect(self._fill_recent_menu)
        menu.addSeparator()
        menu.addAction("Nouveau &cahier", QKeySequence("Ctrl+Shift+N"), self.new_notebook)
        menu.addAction("Ouvrir un c&ahier…", self.open_notebook)
        menu.addSeparator()
        menu.addAction("&Enregistrer", QKeySequence.StandardKey.Save, self.save)
        menu.addAction("Enregistrer &sous…", QKeySequence.StandardKey.SaveAs, self.save_as)
        menu.addSeparator()
        menu.addAction("&Quitter", QKeySequence.StandardKey.Quit, self.close)

        insert_menu = self.menuBar().addMenu("&Insertion")
        insert_menu.addAction("Lettres &grecques…", QKeySequence("Ctrl+G"), self.show_greek)

        view_menu = self.menuBar().addMenu("A&ffichage")
        view_menu.addAction("&Recentrer les courbes", QKeySequence("Ctrl+0"), self.fit_view)
        math_action = view_menu.addAction("&Notation mathématique de la ligne",
                                          QKeySequence("Ctrl+M"), self.toggle_math)
        math_action.setCheckable(True)
        math_action.setChecked(self._math_enabled)

        cours_menu = self.menuBar().addMenu("&Comprendre")
        cours_menu.addAction("&Toutes les fiches…", QKeySequence("Ctrl+K"), self.show_cours)
        cours_menu.addSeparator()
        for fiche in ordered_fiches():
            cours_menu.addAction(f"{fiche.theme} › {fiche.title}",
                                 lambda f=fiche.id: self.show_cours(f))

        help_menu = self.menuBar().addMenu("&Aide")
        help_menu.addAction("&Aide du langage (F1 : fiche du mot sous le curseur)",
                            QKeySequence.StandardKey.HelpContents, self.contextual_help)

    def fit_view(self) -> None:
        """Ctrl+0 : les courbes tiennent dans l'écran (en 3D : la caméra du départ)."""
        if self.tabs.currentWidget() is self.plot3d:
            self.plot3d.reset_view()
        else:
            self.plot2d.fit_curves()

    def show_greek(self) -> None:
        if self._greek is None:
            self._greek = GreekWindow(self.insert_text, self)
        self._greek.show()
        self._greek.raise_()
        self._greek.activateWindow()

    def insert_text(self, text: str) -> None:
        """Insère au curseur de l'éditeur (depuis la fenêtre des lettres grecques)."""
        self.editor.insertPlainText(text)
        self.editor.setFocus()

    def describe(self, word: str) -> str | None:
        """Info-bulle d'un mot : sa valeur ou sa formule, et le sens de sa fiche."""
        lines = [text for text in [self.doc.describe(word)] if text]
        if fiche := fiche_for_word(word):
            name = word.rstrip("'")
            lines.append(f"{name} : {fiche.summary}")
            lines.append("Ctrl+clic : comprendre")
        return "\n".join(lines) or None

    def open_fiche_for(self, word: str | None) -> bool:
        """Ouvre la fiche du mot ; False s'il n'en a pas."""
        fiche = fiche_for_word(word)
        if fiche is None:
            return False
        self.show_cours(fiche.id)
        return True

    def contextual_help(self) -> None:
        """F1 : la fiche du mot sous le curseur, sinon l'aide du langage."""
        if not self.open_fiche_for(self.editor.word_at(self.editor.textCursor())):
            self.show_help()

    def show_cours(self, fiche_id: str | None = None) -> None:
        if fiche_id:
            self._cours.show_fiche(fiche_id)
        self.tabs.setCurrentWidget(self._cours)

    def open_example(self, code: str) -> None:
        """« Ouvrir dans l'éditeur » : l'exemple devient un nouveau brouillon
        (le document en cours est d'abord enregistré, comme pour Fichier › Nouveau)."""
        if not self._leave_current():
            return
        self._set_text(code, path=None)
        self.settings.setValue("last_file", "")
        self.editor.document().setModified(True)   # le brouillon sera enregistré
        self.autosave()
        # On quitte la fiche pour voir le dessin (l'onglet Comprendre la garde ouverte).
        self.redraw()
        surfaces_only = self.doc.surfaces and not self.doc.curves
        self.tabs.setCurrentWidget(self.plot3d if surfaces_only else self.view2d)

    def show_help(self) -> None:
        self.tabs.setCurrentWidget(self._help)

    def _fill_recent_menu(self) -> None:
        self.recent_menu.clear()
        files = self.recent_files()
        if not files:
            self.recent_menu.addAction("(aucun)").setEnabled(False)
            return
        for i, name in enumerate(files, start=1):
            path = Path(name)
            label = f"&{i % 10}  {path.name}    {path.parent}"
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

    def _set_text(self, text: str, path: Path | None) -> None:
        self.path = path
        self.editor.setPlainText(text)
        self._autosave_timer.stop()
        self.editor.document().setModified(False)
        self.setWindowModified(False)
        title = path.name if path else "Sans titre (brouillon)"
        self.setWindowTitle(f"{title}[*] — Grapher")
        self.statusBar().showMessage(str(path) if path else "Brouillon non nommé : "
                                     "Fichier > Enregistrer sous pour lui donner un nom")
        self.redraw()

    def _dialog_dir(self) -> str:
        if self.path:
            return str(self.path.parent)
        return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)

    def new_file(self) -> None:
        if self._leave_current():
            self._set_text("", path=None)
            self.settings.setValue("last_file", "")

    def open_file(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, "Ouvrir", self._dialog_dir(), FILE_FILTER)
        if name:
            self.open_path(Path(name))

    def open_path(self, path: Path) -> None:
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
            path.write_text(self.editor.toPlainText(), encoding="utf-8")
        except OSError as exc:
            self.statusBar().showMessage(f"Échec de l'enregistrement de {path} : {exc}")
            return False
        return True

    def autosave(self) -> None:
        """Enregistre le fichier en cours (ou le brouillon) s'il a changé."""
        self._autosave_timer.stop()
        if not self.editor.document().isModified():
            return
        target = self.path or self.draft_path
        if self._write(target):
            self.editor.document().setModified(False)
            what = self.path.name if self.path else "Brouillon"
            self.statusBar().showMessage(
                f"{what} enregistré automatiquement à {datetime.now():%H:%M:%S}", 5000
            )

    def _notebook_link(self, url) -> None:
        """Un lien dans un texte du cahier : une fiche (fiche:id) s'ouvre dans Comprendre."""
        scheme, _, target = url.toString().partition(":")
        if scheme == "fiche":
            from grapher.cours import load_fiches

            if target in load_fiches():
                self.show_cours(target)

    def copy_to_notebook(self, text: str) -> None:
        """« Copier dans un cahier » depuis une fiche : un nouveau cahier (brouillon)."""
        self.tabs.setCurrentWidget(self.notebook)
        if self.notebook.leave_current():
            self.notebook.load_text(text, None)
            self.notebook._changed()   # le brouillon est écrit
            self.settings.setValue("last_cahier", "")

    def new_notebook(self) -> None:
        self.tabs.setCurrentWidget(self.notebook)
        self.notebook.new()

    def open_notebook(self) -> None:
        self.tabs.setCurrentWidget(self.notebook)
        self.notebook.open_file()

    def save(self) -> bool:
        if self.tabs.currentWidget() is self.notebook:   # Ctrl+S dans l'onglet Cahier
            return self.notebook.save()
        if self.path is None:
            return self.save_as()
        self.editor.document().setModified(True)  # force l'écriture immédiate
        self.autosave()
        return not self.editor.document().isModified()

    def save_as(self) -> bool:
        if self.tabs.currentWidget() is self.notebook:
            return self.notebook.save_as()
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
        self.editor.document().setModified(False)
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
        if self.path is not None or not self.editor.toPlainText().strip():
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

    def closeEvent(self, event) -> None:
        # Rien à demander : le fichier (ou le brouillon) est enregistré,
        # et il sera rouvert au prochain lancement.
        self.autosave()
        self.notebook.autosave()
        self.settings.setValue("last_file", str(self.path) if self.path else "")
        self.settings.sync()
        event.accept()

    # --- tracé ------------------------------------------------------------

    def _on_text_changed(self) -> None:
        self._redraw_timer.start()
        if self.editor.document().isModified():
            self._autosave_timer.start()

    def toggle_math(self, enabled: bool) -> None:
        """Affichage › Notation mathématique : montre ou cache le bandeau (choix mémorisé)."""
        self._math_enabled = enabled
        self.settings.setValue("math_view", enabled)
        self._update_math()
        self._update_results()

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

    def _update_results(self) -> None:
        doc = self.doc
        rows = [(n, text, doc.output_latex.get(n)) for n, text in doc.outputs]
        self.results.show_results(results_text(doc), rows, self._math_enabled)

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
            elif trace := TRACE.match(line):
                # « f {couleur: rouge} » -> « f » : on ne garde que le nom de chaque argument.
                words = [p.split("{")[0].strip() for p, _ in split_top_level(trace.group(2))]
            else:
                words = []
            formulas = [f for f in map(self.doc.describe, words) if f]
        self.formula.setText("\n".join(formulas))
        self.formula.setVisible(bool(formulas))

    def redraw(self) -> None:
        doc = self.doc = parse_document(self.editor.toPlainText())
        self._update_formula()
        self._update_math()   # u vient de devenir un vecteur : sa flèche dans le bandeau

        drawable = [f for f in doc.functions
                    if not f.expression.is_matrix or f.expression.is_parametric]
        if doc.traced is None and drawable:
            names = ", ".join(f.name for f in drawable[:3])
            self.hint.setText(f"Rien n'est dessiné : citez les fonctions à afficher, "
                              f"par exemple  trace({names})")
        self.hint.setVisible(doc.traced is None and bool(drawable))

        self.errors.setText("\n".join(f"Ligne {n} : {msg}" for n, msg in doc.errors))
        self.editor.mark_errors([n for n, _ in doc.errors], doc.error_spans)
        self.editor.highlighter.set_user_names(doc.names, set(doc.constants))
        self.editor.set_annotations(doc.outputs, doc.output_parts)
        self._update_results()

        curves, surfaces = doc.curves, doc.surfaces
        self.plot2d.set_functions(curves)
        self.plot3d.set_functions(surfaces)
        self.animation.set_duration(doc.animation_duration)
        self.plot2d.set_time(self.animation.time if doc.animation_duration else 0.0)
        self.tabs.setTabText(0, f"2D ({len(curves)})")
        self.tabs.setTabText(1, f"3D ({len(surfaces)})")

        # Bascule seule sur l'onglet qui a du contenu si l'autre est vide (sauf si on lit
        # une fiche ou l'aide : la frappe ne doit pas les faire disparaître).
        if self.tabs.currentWidget() not in (self.view2d, self.plot3d):
            pass
        elif surfaces and not curves:
            self.tabs.setCurrentWidget(self.plot3d)
        elif curves and not surfaces:
            self.tabs.setCurrentWidget(self.view2d)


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
    app.setOrganizationName("Grapher")
    app.setApplicationName("Grapher")
    window = MainWindow()
    window.restore_session(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    window.show()
    sys.exit(app.exec())
