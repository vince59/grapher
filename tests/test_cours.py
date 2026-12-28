"""Fiches « Comprendre » : contenu valide, exemples qui tournent, fenêtre et éditeur."""

import pytest
from PySide6.QtCore import QSettings, QUrl
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow
from grapher.cours import (
    CoursWindow,
    fiche_for_word,
    fiche_html,
    load_fiches,
    markdown_html,
    parse_fiche,
)
from grapher.document import KEYWORDS, parse_document
from grapher.expression import CONSTANTS, FUNCTIONS, SPECIAL_FUNCTIONS

FICHES = load_fiches()
from grapher.bases import BASE_FUNCTIONS
from grapher.units import UNIT_FUNCTIONS


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_il_y_a_des_fiches():
    assert "determinant" in FICHES


@pytest.mark.parametrize("fiche", FICHES.values(), ids=list(FICHES))
def test_entete_complet(fiche):
    assert fiche.title and fiche.theme and fiche.summary
    language = (FUNCTIONS.keys() | SPECIAL_FUNCTIONS.keys() | CONSTANTS.keys() | KEYWORDS
                | UNIT_FUNCTIONS | BASE_FUNCTIONS)
    assert set(fiche.words) <= language, "mots inconnus du langage"


@pytest.mark.parametrize("fiche", FICHES.values(), ids=list(FICHES))
def test_exemples_valides(fiche):
    assert fiche.examples, "une fiche doit avoir au moins un exemple à lancer"
    for code in fiche.examples:
        doc = parse_document(code)
        assert doc.errors == [], (code, doc.errors)
        assert doc.outputs or doc.traced or "écris(" in code, "un exemple doit montrer quelque chose"


def test_un_mot_n_a_qu_une_fiche():
    words = [w for f in FICHES.values() for w in f.words]
    assert len(words) == len(set(words))


def test_resultats_de_la_fiche_determinant():
    examples = FICHES["determinant"].examples

    def outputs(marker: str) -> list[str]:
        code = next(e for e in examples if marker in e)
        return list(dict(parse_document(code).outputs).values())

    assert outputs("total = [7.10") == ["det = 1", "prix (croissant ; pain) : [1,30; 1,50]",
                                        "det = 0"]
    photos = outputs("photo ×2")
    assert [s.rsplit(" ", 1)[-1] for s in photos] == ["4", "2", "0", "1", "-1", "1"]
    sheets = outputs("Les 4 feuilles")
    assert [s.rsplit(" ", 1)[-1] for s in sheets] == ["1", "4", "-1", "0"]


def test_mot_vers_fiche():
    assert fiche_for_word("det").id == "determinant"
    assert fiche_for_word("sin") is None or fiche_for_word("sin").id != "determinant"
    assert fiche_for_word(None) is None


def test_entete_manquant():
    with pytest.raises(ValueError, match="en-tête"):
        parse_fiche("x", "# sans en-tête\n")
    with pytest.raises(ValueError, match="resume"):
        parse_fiche("x", "---\ntitre: T\ntheme: M\n---\ntexte\n")


def test_markdown():
    html = markdown_html(
        "# Titre\n\nUn **gras** et *italique*, du `det(A)`.\n\n- un\n- deux\n  suite\n\n"
        "```grapher\nA = 2\naffiche(A)\n```\n"
    )
    assert "<h1>Titre</h1>" in html and "<b>gras</b>" in html and "<i>italique</i>" in html
    assert "<li>deux suite</li>" in html
    assert 'href="essayer:0"' in html and "affiche" in html
    page = fiche_html(FICHES["determinant"])
    assert "Voir aussi" in page and "(à venir)" in page


def test_fenetre_et_ajout_au_cahier(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text("", None)

    # Info-bulle : la valeur, puis le sens et l'invitation à la fiche.
    window._set_text("A = [1, 2; 3, 4]\n", None)
    assert "Ctrl+clic" in window.describe("det") and window.describe("A") == "A = [1, 2; 3, 4]"

    assert window.open_fiche_for("det")
    cours = window._cours
    assert isinstance(cours, CoursWindow) and cours.current.id == "determinant"
    assert not window.open_fiche_for("zzz")

    # Un brouillon non vide demanderait confirmation : on part d'un document vide.
    window._set_text("", None)
    cours._on_link(QUrl("essayer:0"))
    assert window.text() == FICHES["determinant"].examples[0]
    window.autosave()
    assert window.path is None and (tmp_path / "draft.graph").read_text(encoding="utf-8")
    assert window.doc.outputs[0][1] == "au départ : 1"
    cours.close()
    window.deleteLater()


def test_ordre_de_lecture():
    from grapher.cours import ordered_fiches
    orders = [f.order for f in FICHES.values()]
    assert 999 not in orders and len(orders) == len(set(orders)), "ordre: unique dans chaque fiche"
    assert ordered_fiches()[0].id == "fonction"


def test_gras_autour_du_code():
    html = markdown_html("**Écrire `sin(30)` ici.**\n")
    assert html.startswith("<p><b>Écrire <code>") and html.endswith("ici.</b></p>")


def test_chaque_fonction_a_sa_fiche():
    sans_fiche = sorted(name for name in FUNCTIONS.keys() | UNIT_FUNCTIONS | BASE_FUNCTIONS
                        if fiche_for_word(name) is None)
    assert sans_fiche == [], f"fonctions sans fiche Comprendre : {sans_fiche}"


def test_liens_voir_aussi():
    # Seule la fiche « systeme » reste à écrire.
    manquantes = {other for f in FICHES.values() for other in f.see if other not in FICHES}
    assert manquantes <= {"systeme"}, manquantes


def test_images_des_fiches_presentes():
    for fiche in FICHES.values():
        assert "image introuvable" not in markdown_html(fiche.body), fiche.id


def test_image_affichee_a_demi_taille():
    html = markdown_html("![le triangle](images/pascal.png)\n")
    assert '<img src="file:' in html and 'width="620"' in html and 'alt="le triangle"' in html


def test_barre_echappee_dans_un_tableau():
    """\\| écrit une barre dans une cellule (le module |ψ|) au lieu de séparer les colonnes."""
    from grapher.cours import markdown_html
    html = markdown_html("| a | b |\n|---|---|\n| \\|ψ\\|² | x |\n")
    assert "<td>|ψ|²</td><td>x</td>" in html


def test_comprendre_et_aide_en_onglets(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text("f(x) = x\ntrace(f)\n", None)
    window.show_cours("hydrogene")
    assert not window.side.isHidden() and window.side.currentWidget() is window._cours
    window.redraw()   # la frappe retrace, mais ne quitte pas la fiche
    assert window.side.currentWidget() is window._cours
    window.show_help()
    assert window.side.currentWidget() is window._help
    # Ajouter un exemple au document : une cellule, avec son dessin (3D à la demande).
    window.open_example("s(x, y) = x y\ntrace(s)")
    cell = window.notebook.cells()[-1]
    assert cell.doc.surfaces and not cell.button3d.isHidden()


def test_page_vivante(qapp, tmp_path):
    from grapher.cours import fiche_parts

    parts = fiche_parts(FICHES["fourier"])
    examples = [p for p in parts if p[0] == "example"]
    assert [p[1] for p in examples] == FICHES["fourier"].examples
    assert "Voir aussi" in parts[-1][1]

    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text("", None)
    window.show_cours("determinant")
    page = window._cours.live
    assert len(page.cells) == len(FICHES["determinant"].examples)
    page.evaluate_all()
    cell = page.cells[0]
    assert cell.doc.errors == [] and cell.reset_button.isHidden()

    # Modifier le code recalcule la cellule ; « Rétablir » revient au code de la fiche.
    cell.editor.setPlainText("A = [1, 2; 3, 4]\naffiche(det(A))")
    cell.evaluate()
    assert cell.doc.outputs == [(2, "-2")] and not cell.reset_button.isHidden()
    cell.reset()
    assert cell.code().strip() == FICHES["determinant"].examples[0].strip()

    # « Ajouter à mon cahier » emporte le code modifié.
    cell.editor.setPlainText("f(x) = x^2\ntrace(f)")
    window._set_text("", None)
    cell.open_in_editor(cell.code())
    assert window.text().startswith("f(x) = x^2")
    assert window.cell.doc.curves


def test_liste_numerotee():
    from grapher.cours import markdown_html

    html = markdown_html("Avant :\n\n1. un\n   suite\n2. deux\n\n- puce\n")
    assert "<ol><li>un suite</li><li>deux</li></ol>" in html
    assert "<ul><li>puce</li></ul>" in html


def test_ecris_montre_ses_formules_dans_une_fiche(qapp):
    """Une fiche garde le code affiché : les formules de écris viennent dessous."""
    from grapher.cahier import Cell, _WheelToPage
    from PySide6.QtWidgets import QScrollArea

    page = QScrollArea()
    cell = Cell("'x = ±1\n\nécris(y = 2)\na = 3\n", None, _WheelToPage(page))
    cell.evaluate()
    assert not cell.written.isHidden() and not cell.editor.isHidden()
    count = lambda: sum(cell.written.layout().itemAt(i).widget() is not None
                        for i in range(cell.written.layout().count()))
    assert count() == 2
    cell.editor.setPlainText("a = 3")
    cell.evaluate()
    assert cell.written.isHidden() and count() == 0
