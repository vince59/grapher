"""Fenêtre principale."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from grapher.expression import ExpressionError, parse
from grapher.plot2d import Plot2D
from grapher.plot3d import Plot3D


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Grapher")
        self.resize(1000, 700)

        self.input = QLineEdit("sin(x)")
        self.input.setPlaceholderText("ex. : y = sin(x)   ou   z = sin(x) * cos(y)")
        self.input.returnPressed.connect(self.draw)
        button = QPushButton("Tracer")
        button.clicked.connect(self.draw)

        self.error = QLabel()
        self.error.setStyleSheet("color: #c00;")

        self.plot2d = Plot2D()
        self.plot3d = Plot3D()
        self.views = QStackedWidget()
        self.views.addWidget(self.plot2d)
        self.views.addWidget(self.plot3d)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("f :"))
        bar.addWidget(self.input, stretch=1)
        bar.addWidget(button)

        layout = QVBoxLayout()
        layout.addLayout(bar)
        layout.addWidget(self.error)
        layout.addWidget(self.views, stretch=1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.draw()

    def draw(self) -> None:
        try:
            expression = parse(self.input.text())
        except ExpressionError as exc:
            self.error.setText(str(exc))
            return
        self.error.clear()

        view = self.plot3d if expression.is_surface else self.plot2d
        view.set_expression(expression)
        self.views.setCurrentWidget(view)


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
