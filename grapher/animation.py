"""Barre d'animation : fait avancer le temps t des courbes animées « f(x, t) ».

t va de 0 à la durée puis recommence. 1 seconde réelle = 1 unité de t à la
vitesse ×1. La barre n'apparaît que lorsqu'une courbe animée est tracée.
"""

from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, Qt, QTimer, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QSlider, QToolButton, QWidget

SPEEDS = [0.25, 0.5, 1.0, 2.0, 4.0]
FRAME_MS = 30           # ~33 images par seconde
SLIDER_STEPS = 1000     # précision du curseur


def wrap_time(t: float, duration: float) -> float:
    """Ramène t dans [0, durée[ : l'animation boucle."""
    return t % duration if duration > 0 else 0.0


class AnimationBar(QWidget):
    timeChanged = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.duration: float | None = None
        self.time = 0.0
        self.speed = 1.0

        self.play_button = QToolButton()
        self.play_button.setToolTip("Lecture / pause")
        self.play_button.clicked.connect(self.toggle)
        self.reset_button = QToolButton()
        self.reset_button.setText("⏮")
        self.reset_button.setToolTip("Revenir à t = 0")
        self.reset_button.clicked.connect(lambda: self.set_time(0.0))

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, SLIDER_STEPS)
        self.slider.setToolTip("Faire glisser pour choisir l'instant t")
        self.slider.valueChanged.connect(self._on_slider)

        self.label = QLabel()
        self.label.setMinimumWidth(130)
        self.label.setStyleSheet("font-family: Consolas, monospace;")

        self.speed_box = QComboBox()
        self.speed_box.setToolTip("Vitesse de l'animation")
        for speed in SPEEDS:
            self.speed_box.addItem(f"×{speed:g}", speed)
        self.speed_box.setCurrentIndex(SPEEDS.index(1.0))
        self.speed_box.currentIndexChanged.connect(
            lambda i: setattr(self, "speed", self.speed_box.itemData(i)))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 2)
        layout.addWidget(self.play_button)
        layout.addWidget(self.reset_button)
        layout.addWidget(self.slider, stretch=1)
        layout.addWidget(self.label)
        layout.addWidget(QLabel("Vitesse"))
        layout.addWidget(self.speed_box)

        self._timer = QTimer(self, interval=FRAME_MS)
        self._timer.timeout.connect(self._tick)
        self._clock = QElapsedTimer()
        self._updating_slider = False
        self._show_state()
        self.hide()

    # --- état ---------------------------------------------------------------

    @property
    def playing(self) -> bool:
        return self._timer.isActive()

    def set_duration(self, duration: float | None) -> None:
        """Durée de la boucle ; None : rien à animer, la barre se cache.

        Quand une animation apparaît, elle démarre toute seule ; ensuite, le
        texte peut être modifié sans perdre l'instant ni l'état lecture/pause.
        """
        if duration is None:
            self._timer.stop()
            self.duration = None
            self.hide()
            return
        appearing = self.duration is None
        self.duration = duration
        self.show()
        self.set_time(wrap_time(self.time, duration) if not appearing else 0.0)
        if appearing:
            self.play()

    def play(self) -> None:
        if self.duration is None:
            return
        self._clock.restart()
        self._timer.start()
        self._show_state()

    def pause(self) -> None:
        self._timer.stop()
        self._show_state()

    def toggle(self) -> None:
        self.pause() if self.playing else self.play()

    def set_time(self, t: float) -> None:
        if self.duration is None:
            return
        self.time = min(max(t, 0.0), self.duration)
        self._show_state()
        self.timeChanged.emit(self.time)

    # --- interne ------------------------------------------------------------

    def _tick(self) -> None:
        elapsed = self._clock.restart() / 1000.0
        self.set_time(wrap_time(self.time + elapsed * self.speed, self.duration))

    def _on_slider(self, value: int) -> None:
        if not self._updating_slider and self.duration:
            self.set_time(value / SLIDER_STEPS * self.duration)

    def _show_state(self) -> None:
        self.play_button.setText("⏸" if self.playing else "▶")
        if self.duration:
            self._updating_slider = True
            self.slider.setValue(round(self.time / self.duration * SLIDER_STEPS))
            self._updating_slider = False
            self.label.setText(f"t = {self.time:6.2f} / {self.duration:g}")
