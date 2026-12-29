"""Le ramasse-miettes de Python, réservé au fil de la fenêtre.

Python le lance de lui-même, dans le fil qui se trouve créer des objets à ce moment-là : celui de
l'assistant, d'une intégrale… S'il y détruit un objet Qt pendant que la fenêtre en détruit un
autre, chacun garde ce que l'autre attend (le verrou de Python, un verrou de Qt), et Grapher se
bloque pour toujours. On l'arrête donc, et une minuterie de la fenêtre fait le même travail.
"""

from __future__ import annotations

import gc

from PySide6.QtCore import QObject, QTimer

PERIOD_MS = 500


class WindowThreadCollector(QObject):
    """À créer dans le fil de la fenêtre, et à garder tant que l'application tourne."""

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        gc.disable()   # les objets restent comptés, mais plus rien ne se déclenche seul
        self.timer = QTimer(self, interval=PERIOD_MS)
        self.timer.timeout.connect(self.collect)
        self.timer.start()

    def collect(self) -> None:
        """La plus vieille génération qui a dépassé son seuil, comme le fait Python."""
        counts, thresholds = gc.get_count(), gc.get_threshold()
        for generation in (2, 1, 0):
            if counts[generation] > thresholds[generation]:
                gc.collect(generation)
                return

    def stop(self) -> None:
        self.timer.stop()
        gc.enable()
