"""Les icônes de la barre d'outils : des dessins SVG (24 × 24), nets à toutes les échelles."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_PAGE = '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>'
_CADRE = '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>'

DESSINS = {
    "nouveau": _PAGE + '<path d="M12 11v6M9 14h6" stroke="#2f7fc1"/>',
    "ouvrir": '<path d="M3 19V5h6l2 3h8v3"/><path d="M3 19l3-8h16l-3 8z" fill="#f6dfa4"/>',
    "enregistrer": '<path d="M4 4h13l3 3v13H4z"/><path d="M8 4v5h7V4"/>'
                   '<path d="M7 20v-7h10v7" fill="#cfe2f3"/>',
    # Une gomme penchée, son manchon bleu, et le trait qu'elle efface.
    "gomme": '<path d="M3.5 14.5L13 5l7 7-7.5 7.5h-4z" fill="#f4a9b4"/>'
             '<path d="M8.5 9.5L13 5l7 7-4.5 4.5z" fill="#8fbce6"/><path d="M12.5 19.5H21"/>',
    "texte": '<path d="M5 7V4h14v3M12 4v16M9 20h6"/>',
    "code": '<path d="M8 6l-6 6 6 6M16 6l6 6-6 6"/><path d="M14 4l-4 16" stroke="#2f7fc1"/>',
    "grec": '<path d="M19 5c-2 8-6 14-10 14-3 0-5-3-5-7s2-7 5-7c5 0 6 14 11 14"/>',
    # Le signe ∈.
    "symboles": '<path d="M18 5h-5a7 7 0 0 0 0 14h5"/><path d="M6 12h12" stroke="#2f7fc1"/>',
    "recentrer": _CADRE + '<circle cx="12" cy="12" r="2.5" stroke="#2f7fc1"/>',
    "agrandir": '<path d="M14 4h6v6M10 20H4v-6"/><path d="M20 4l-7 7M4 20l7-7" stroke="#2f7fc1"/>',
    "comprendre": '<path d="M12 6c-2-2-5-2-9-2v14c4 0 7 0 9 2 2-2 5-2 9-2V4c-4 0-7 0-9 2z"/>'
                  '<path d="M12 6v14"/>',
    # Une bulle de dialogue et une étincelle.
    "assistant": '<path d="M4 5h16v11h-9l-4 4v-4H4z"/>'
                 '<path d="M12 7.500l1 2 2 1-2 1-1 2-1-2-2-1 2-1z" stroke="#2f7fc1"/>',
    "aide": '<circle cx="12" cy="12" r="9"/>'
            '<path d="M9 9.5c0-4 6-4 6-.5 0 2.500-3 2.500-3 5M12 17v.3" stroke="#2f7fc1"/>',
}


def icone(nom: str) -> QIcon:
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           'stroke="#3b4754" stroke-width="1.7" stroke-linecap="round" '
           f'stroke-linejoin="round">{DESSINS[nom]}</svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    icon = QIcon()
    for size in (22, 33, 44, 66):   # écrans à 100, 150, 200 et 300 %
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        icon.addPixmap(pixmap)
    return icon
