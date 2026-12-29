"""Le ramasse-miettes ne détruit d'objets Qt que dans le fil de la fenêtre."""

import gc
import os
import threading
import time
import weakref

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QWidget

from grapher.memoire import WindowThreadCollector


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def collector(qapp):
    collector = WindowThreadCollector()
    yield collector
    collector.stop()


def abandoned_widget(threads: list) -> None:
    """Un widget pris dans une boucle de références : seul le ramasse-miettes le détruit."""
    widget = QWidget()
    widget.me = widget
    weakref.finalize(widget, lambda: threads.append(threading.current_thread()))


def allocate() -> None:
    """De quoi déclencher le ramasse-miettes de Python, s'il était actif."""
    kept = [[i] for i in range(200_000)]
    del kept


def test_un_autre_fil_ne_detruit_pas_les_widgets(qapp, collector):
    threads: list = []
    abandoned_widget(threads)
    worker = threading.Thread(target=allocate)
    worker.start()
    worker.join()
    assert threads == []
    end = time.time() + 10
    while not threads and time.time() < end:   # la minuterie de la fenêtre s'en charge
        qapp.processEvents()
        time.sleep(0.01)
    assert threads == [threading.main_thread()]


def test_arret(qapp):
    collector = WindowThreadCollector()
    assert not gc.isenabled()
    collector.stop()
    assert gc.isenabled()
