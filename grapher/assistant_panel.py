"""L'onglet « Assistant » : la question en bas, et au-dessus le cahier des réponses de Claude.

La question est traitée dans un fil à part : la fenêtre reste utilisable, et « Arrêter »
l'abandonne. Chaque conversation est gardée dans un fichier du dossier « reponses », à côté du
brouillon, et se retrouve par Assistant › Réponses précédentes.
"""

from __future__ import annotations

import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject, QSettings, Qt, QTimer, QUrl, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from grapher import assistant
from grapher.assistant import DEFAULT_MODE, MODES, Answer, Cancelled, Conversation, Question
from grapher.cahier import Notebook, join_cahier

WELCOME = """\
### Posez une question à Claude

De mathématiques, de physique, ou sur Grapher lui-même (« comment tracer une tangente ? »).
La réponse s'écrit ici, dans un cahier à part : ses cellules se modifient comme les vôtres.
Votre propre cahier n'est jamais modifié.

""" + "\n".join(f"- **{m.name}** : {m.summary}" for m in MODES.values()) + """

Claude voit votre cahier : demandez-lui « pourquoi ma cellule 2 est-elle en erreur ? », ou de
vérifier un calcul que vous avez fait (bouton **Vérifier ma cellule**).
Il peut chercher sur internet si la case est cochée, et proposer des améliorations des fiches et
de Grapher.

*Votre question et le contenu de votre cahier sont envoyés à l'API d'Anthropic, et facturés au
compte de votre clé API.*
"""


class _Request(QObject):
    """Une question en cours, dans son fil. Les signaux arrivent dans le fil de la fenêtre."""

    status = Signal(str)
    written = Signal(object, object)   # blocs du cahier de réponse, titre s'il est nouveau
    answered = Signal(object)   # Answer
    failed = Signal(object)     # Exception

    def __init__(self, make_client: Callable, history: list, question: Question,
                 suggestions: Path, parent=None):
        super().__init__(parent)
        self.stop = threading.Event()
        self._args = make_client, history, question, suggestions
        self._thread = threading.Thread(target=self._run, daemon=True, name="assistant")

    def start(self) -> None:
        self._thread.start()

    def _run(self) -> None:
        make_client, history, question, suggestions = self._args
        try:
            conversation = Conversation(make_client(), history, question, suggestions,
                                        lambda text: self._emit(self.status, text),
                                        lambda *args: self._emit(self.written, *args), self.stop)
            self._emit(self.answered, conversation.run())
        except Cancelled:
            pass
        except Exception as exc:
            self._emit(self.failed, exc)

    def _emit(self, signal, *values) -> None:
        if self.stop.is_set():
            return
        try:
            signal.emit(*values)
        except RuntimeError:   # la fenêtre a été fermée entre-temps
            self.stop.set()


class _Prompt(QPlainTextEdit):
    """La question ; Ctrl+Entrée l'envoie."""

    submitted = Signal()

    def keyPressEvent(self, event) -> None:
        if (event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self.submitted.emit()
            return
        super().keyPressEvent(event)


class AssistantPanel(QWidget):
    """``user_notebook`` : le cahier de la fenêtre, lu au moment de l'envoi ;
    ``copy_to_notebook(texte)`` ouvre les réponses comme document principal."""

    def __init__(self, user_notebook: Notebook, on_link, copy_to_notebook,
                 settings: QSettings, folder: Path, parent=None):
        super().__init__(parent)
        self.user_notebook, self.copy_to_notebook = user_notebook, copy_to_notebook
        self.settings = settings
        self.answers_dir = folder / "reponses"
        self.suggestions_path = folder / "suggestions.md"
        self.history: list = []          # les messages échangés avec l'API
        self.file: Path | None = None    # où cette conversation est gardée
        self.request: _Request | None = None
        self._known: list | None = None  # le cahier de réponse tel que Claude l'a laissé
        self._title = ""                 # pour le nom du fichier
        # Remplacé dans les tests.
        self.make_client: Callable = lambda: assistant.make_client(assistant.saved_key())

        self.mode = QComboBox()
        for mode in MODES.values():
            self.mode.addItem(mode.name, mode.id)
        saved = self.mode.findData(settings.value("assistant_mode", DEFAULT_MODE, type=str))
        self.mode.setCurrentIndex(max(saved, 0))
        self.mode.currentIndexChanged.connect(self._on_mode)
        self.new_button = QPushButton("Nouvelle conversation")
        self.new_button.clicked.connect(self.new_conversation)
        self.copy_button = QPushButton("Copier dans un nouveau cahier")
        self.copy_button.clicked.connect(lambda: self.copy_to_notebook(self.text()))
        top = QHBoxLayout()
        top.addWidget(QLabel("Mode :"))
        top.addWidget(self.mode)
        top.addStretch(1)
        top.addWidget(self.copy_button)
        top.addWidget(self.new_button)
        self.mode_hint = QLabel()
        self.mode_hint.setWordWrap(True)
        self.mode_hint.setStyleSheet("color: #57606a;")
        self.web = QCheckBox("Recherche internet")
        self.web.setToolTip("Coché : Claude peut chercher sur internet quand il le juge nécessaire "
                            f"({assistant.MAX_SEARCHES} recherches au plus à la fois,\nfacturées en "
                            "plus sur votre clé API). Décoché : il n'a pas accès à internet.\n"
                            "Le changement vaut à partir de la question suivante.")
        self.web.setChecked(settings.value("assistant_web", True, type=bool))
        self.web.toggled.connect(lambda on: self.settings.setValue("assistant_web", on))
        options = QHBoxLayout()
        options.addWidget(self.mode_hint, stretch=1)
        options.addWidget(self.web, alignment=Qt.AlignmentFlag.AlignTop)

        self.welcome = QTextBrowser()
        self.welcome.setMarkdown(WELCOME)
        self.notebook = Notebook(on_link)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.welcome)
        self.pages.addWidget(self.notebook)

        # L'étape en cours, puis le message final de Claude, ou l'erreur.
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.MarkdownText)
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                            | Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.status.linkActivated.connect(lambda link: on_link(QUrl(link)))
        self.status.hide()
        self.prompt = _Prompt()
        self.prompt.setPlaceholderText("Votre question… (Ctrl+Entrée pour l'envoyer)")
        self.prompt.setFixedHeight(90)
        self.prompt.setTabChangesFocus(True)
        self.prompt.submitted.connect(self.ask)
        self.send_button = QPushButton("Envoyer")
        self.send_button.clicked.connect(self._on_button)
        bottom = QHBoxLayout()
        bottom.addWidget(self.prompt, stretch=1)
        self.check_button = QPushButton("Vérifier ma cellule")
        self.check_button.setToolTip("Demande à Claude de vérifier le calcul de la cellule de "
                                     "votre cahier où se trouve le curseur")
        self.check_button.clicked.connect(self.check_cell)
        buttons = QVBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.check_button)
        buttons.addWidget(self.send_button)
        bottom.addLayout(buttons)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addLayout(top)
        layout.addLayout(options)
        layout.addWidget(self.pages, stretch=1)
        layout.addWidget(self.status)
        layout.addLayout(bottom)

        # Une réponse annotée ou modifiée est réenregistrée, comme le document.
        self._save_timer = QTimer(self, singleShot=True, interval=1000)
        self._save_timer.timeout.connect(self.save)
        self.notebook.changed.connect(self._save_timer.start)
        self._on_mode()
        self._update_buttons()

    # --- état ------------------------------------------------------------------------

    def mode_id(self) -> str:
        return self.mode.currentData()

    def _on_mode(self) -> None:
        self.settings.setValue("assistant_mode", self.mode_id())
        self.mode_hint.setText(MODES[self.mode_id()].summary)

    def has_answers(self) -> bool:
        return self.pages.currentWidget() is self.notebook

    def text(self) -> str:
        """Le cahier des réponses, tel qu'il est enregistré."""
        return join_cahier(self.notebook.blocks_value())

    def _update_buttons(self) -> None:
        busy = self.request is not None
        self.send_button.setText("Arrêter" if busy else "Envoyer")
        self.prompt.setReadOnly(busy)
        self.copy_button.setEnabled(self.has_answers())
        self.new_button.setEnabled(self.has_answers() and not busy)
        self.check_button.setEnabled(not busy)
        # Pendant que Claude écrit, ses blocs se lisent mais ne se modifient pas.
        self.notebook.scroll.widget().setEnabled(not busy)

    def _show_status(self, text: str, error: bool = False) -> None:
        self.status.setStyleSheet("color: #c62828;" if error else "color: #00627a;")
        self.status.setText(text)
        self.status.setVisible(bool(text))

    # --- question et réponse -----------------------------------------------------------

    def _on_button(self) -> None:
        if self.request is not None:
            self.cancel()
        else:
            self.ask()

    def ask(self) -> None:
        text = self.prompt.toPlainText().strip()
        if text and self.request is None:
            self._send(text)

    def check_cell(self) -> None:
        """Fait vérifier le calcul de la cellule en cours ; ce qui est écrit dans la question
        (« je cherche l'aire… ») est joint."""
        cells = self.user_notebook.cells()
        cell = self.user_notebook.current_cell()
        if self.request is not None:
            return
        if cell is None or not cell.code().strip():
            self._show_status("La cellule en cours de votre cahier est vide.", error=True)
            return
        self._send(f"Vérifie le calcul de ma cellule {cells.index(cell) + 1}. "
                   + self.prompt.toPlainText().strip())

    def _context(self) -> str:
        """Le cahier de l'utilisateur et ce qu'il montre (cellules pas encore vues : calculées)."""
        self.user_notebook.evaluate_all()
        cells = self.user_notebook.cells()
        current = self.user_notebook.current_cell()
        return assistant.notebook_context(
            self.user_notebook.blocks_value(), [cell.doc for cell in cells],
            cells.index(current) + 1 if current in cells else None)

    def _send(self, text: str) -> None:
        answers = self.notebook.blocks_value() if self.has_answers() else []
        question = Question(text, self.mode_id(), self._context(),
                            [cell.code() for cell in self.user_notebook.cells()],
                            answers, bool(answers) and answers == self._known,
                            self.web.isChecked())
        self.request = _Request(self.make_client, self.history, question,
                                self.suggestions_path, self)
        self.request.status.connect(lambda step: self._show_status(f"Claude : {step}"))
        self.request.written.connect(self._on_written)
        self.request.answered.connect(self._on_answer)
        self.request.failed.connect(self._on_failure)
        self._title = self._title or text
        self._show_status("Claude : Réfléchit…")
        self._update_buttons()
        self.request.start()

    def cancel(self) -> None:
        """Abandonne la question ; elle reste écrite, pour la reprendre."""
        if self.request is not None:
            self._end_request()
            self._show_status("Question arrêtée.")

    def _end_request(self) -> None:
        request, self.request = self.request, None
        request.stop.set()
        for signal in (request.status, request.written, request.answered, request.failed):
            signal.disconnect()   # un message déjà en route ne doit plus arriver
        self._update_buttons()
        self.save()

    def _on_written(self, blocks: list, title: str | None) -> None:
        """Claude a écrit : le cahier de réponse suit. Un titre : il en a créé un nouveau."""
        if title is not None:
            self.save()   # le précédent est complet
            self.close_views()
            self.file, self._title = None, title
        self.pages.setCurrentWidget(self.notebook)
        self.notebook.sync(blocks)

    def _on_answer(self, answer: Answer) -> None:
        self.history = answer.messages
        self.prompt.clear()
        self._end_request()
        self._known = self.notebook.blocks_value()
        self._show_status(answer.message)

    def _on_failure(self, exc: Exception) -> None:
        self._end_request()
        known = isinstance(exc, assistant.AssistantError)
        self._show_status(str(exc) if known else f"Erreur inattendue : {exc}", error=True)
        if isinstance(exc, assistant.MissingKey) and self.edit_key():
            self._show_status("Clé enregistrée : vous pouvez envoyer la question.")

    def new_conversation(self) -> None:
        if self.request is not None:
            return
        self.save()
        self.close_views()
        self.history, self.file, self._known, self._title = [], None, None, ""
        self.notebook.sync([])
        self.pages.setCurrentWidget(self.welcome)
        self._show_status("")
        self._update_buttons()
        self.prompt.setFocus()

    def closeEvent(self, event) -> None:
        """La fenêtre se ferme : la question en cours est abandonnée, les réponses gardées."""
        if self.request is not None:
            self._end_request()
        self.save()
        self.close_views()
        super().closeEvent(event)

    def close_views(self) -> None:
        """Ferme les dessins agrandis des réponses."""
        for cell in self.notebook.cells():
            for view in list(cell.big_views):
                view.close()

    # --- fichiers ----------------------------------------------------------------------

    def save(self) -> None:
        self._save_timer.stop()
        if not self.has_answers() or not self.notebook.blocks:
            return
        if self.file is None:
            slug = re.sub(r"[^\w]+", " ", self._title).strip()[:50].strip()
            self.file = self.answers_dir / f"{datetime.now():%Y-%m-%d %Hh%Mm%S} {slug}.graph"
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(self.text(), encoding="utf-8")
        except OSError as exc:
            self._show_status(f"Réponse non enregistrée : {exc}", error=True)

    def previous_answers(self, count: int = 15) -> list[Path]:
        """Les conversations gardées, la plus récente d'abord."""
        return sorted(self.answers_dir.glob("*.graph"), reverse=True)[:count]

    def show_suggestions(self) -> None:
        try:
            text = self.suggestions_path.read_text(encoding="utf-8")
        except OSError:
            text = ("Pas encore de suggestion. Demandez-en une à Claude, par exemple : "
                    "« que manque-t-il à la fiche sur les limites ? »")
        dialog = QDialog(self)
        dialog.setWindowTitle("Suggestions d'amélioration — Grapher")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.resize(720, 600)
        browser = QTextBrowser()
        browser.setMarkdown(text)
        where = QLabel(f"Fichier : {self.suggestions_path}")
        where.setWordWrap(True)
        where.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout = QVBoxLayout(dialog)
        layout.addWidget(browser, stretch=1)
        layout.addWidget(where)
        dialog.show()

    def edit_key(self) -> bool:
        """Demande la clé API ; True si une clé a été enregistrée."""
        key, accepted = QInputDialog.getText(
            self, "Clé API — Grapher",
            "Clé API de Claude (elle se crée sur platform.claude.com, rubrique API keys).\n"
            "Elle est gardée dans le gestionnaire d'identifiants de Windows.\n"
            "Laissez vide pour utiliser celle de l'environnement (ANTHROPIC_API_KEY).",
            QLineEdit.EchoMode.Password)
        if not accepted:
            return False
        try:
            assistant.save_key(key.strip())
        except assistant.AssistantError as exc:
            self._show_status(str(exc), error=True)
            return False
        return bool(key.strip())
