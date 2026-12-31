"""Le champ « Chercher » des panneaux Comprendre et Aide, et la barre qui passe d'un passage trouvé
à l'autre. Le panneau s'occupe d'afficher (voir ``recherche``)."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QToolButton, QVBoxLayout, QWidget


class SearchBar(QWidget):
    asked = Signal(str)       # chercher ce texte (vide : le champ vient d'être vidé)
    moved = Signal(object)    # aller à ce passage (recherche.Place)

    def __init__(self, panel: QWidget, placeholder: str):
        super().__init__(panel)
        self.expanded: frozenset[str] = frozenset()   # résultats dont on montre tous les passages
        self.places: list = []
        self.at = 0
        self._last = ""

        self.field = QLineEdit()
        self.field.setPlaceholderText(f"{placeholder} (Ctrl+F)")
        self.field.setClearButtonEnabled(True)
        self.timer = QTimer(self, singleShot=True, interval=250)
        self.timer.timeout.connect(self.ask)
        self.field.textEdited.connect(lambda *_: self.timer.start())
        self.field.textChanged.connect(   # la croix du champ
            lambda text: None if text else self.timer.start())
        self.field.returnPressed.connect(self.ask)

        # « ← Résultats   2 / 7  ▲ ▼ »
        self.found = QWidget()
        self.label = QLabel()
        row = QHBoxLayout(self.found)
        row.setContentsMargins(6, 0, 6, 0)
        row.addWidget(self._button("← Résultats", "Revenir aux résultats de la recherche", self.ask))
        row.addStretch(1)
        row.addWidget(self.label)
        row.addWidget(self._button("▲", "Passage précédent", lambda: self.go(self.at - 1)))
        row.addWidget(self._button("▼", "Passage suivant", lambda: self.go(self.at + 1)))
        self.found.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.field)
        layout.addWidget(self.found)
        find = QShortcut(QKeySequence("Ctrl+F"), panel, self.focus)
        find.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)

    @staticmethod
    def _button(text: str, tip: str, action) -> QToolButton:
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tip)
        button.setAutoRaise(True)
        button.clicked.connect(lambda *_: action())
        return button

    @property
    def query(self) -> str:
        return self.field.text()

    def focus(self) -> None:
        self.field.setFocus()
        self.field.selectAll()

    def search(self, query: str) -> None:
        self.field.setText(query)
        self.ask()

    def ask(self) -> None:
        self.leave()
        if self.query != self._last:
            self._last, self.expanded = self.query, frozenset()
        self.asked.emit(self.query if self.query.strip() else "")

    def expand(self, source_id: str) -> None:
        self.expanded |= {source_id}
        self.ask()

    def leave(self) -> None:
        """On quitte les passages trouvés (une autre page s'affiche)."""
        self.timer.stop()
        self.places = []
        self.found.hide()

    def open(self, places: list, first) -> None:
        """Les passages trouvés dans la page ouverte, en commençant par ``first`` :
        (morceau, paragraphe, colonne)."""
        self.places = places
        self.found.show()
        self.go(next((i for i, p in enumerate(places) if (p.part, p.block, p.start) == first), 0))

    def go(self, number: int) -> None:
        if self.places:
            self.at = number % len(self.places)
            self.label.setText(f"{self.at + 1} / {len(self.places)}")
            self.moved.emit(self.places[self.at])
