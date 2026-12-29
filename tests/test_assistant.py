"""L'assistant, sans jamais appeler l'API : un faux client rend des messages préparés."""

import threading
import time
from types import SimpleNamespace as NS

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from grapher import assistant
from grapher.app import MainWindow
from grapher.assistant import (
    MODES, AssistantError, Cancelled, Conversation, MissingKey, Question, consigne,
    evaluate_cells, notebook_context, question_markdown,
)
from grapher.cahier import Notebook, evaluate_shared, join_cahier, split_cahier
from grapher.cours import load_fiches
from grapher.document import parse_document
from grapher.expression import FUNCTIONS


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def text(content):
    return NS(type="text", text=content)


def tool(name, **data):
    return NS(type="tool_use", id=f"t_{name}_{id(data)}", name=name, input=data)


def message(*content, stop=None):
    calls = any(b.type == "tool_use" for b in content)
    return NS(content=list(content), stop_reason=stop or ("tool_use" if calls else "end_turn"))


class FakeClient:
    """Rend les messages prévus, dans l'ordre, et garde les demandes reçues."""

    def __init__(self, *messages):
        self.replies = list(messages)
        self.requests = []
        self.beta = NS(messages=self)

    def stream(self, **request):
        self.requests.append({**request, "messages": list(request["messages"])})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply

        class Stream:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def __iter__(self):
                return iter([])

            def get_final_message(self):
                return reply

        return Stream()


def converse(tmp_path, client, question=None, history=(), **options):
    question = question or Question("aire ?", "expert", "(cahier vide)")
    return Conversation(client, list(history), question, tmp_path / "suggestions.md", **options)


# --- la consigne et le contexte -------------------------------------------------------------

def test_la_consigne_couvre_le_langage_les_fiches_et_les_modes():
    prompt = consigne()
    assert prompt == consigne()   # identique d'une question à l'autre (cache)
    for name in FUNCTIONS:
        assert name in prompt
    for fiche in load_fiches():
        assert f"- {fiche} (" in prompt
    for mode in MODES.values():
        assert mode.instructions in prompt
    assert "<td>" not in prompt and "&nbsp;" not in prompt


def test_les_exemples_de_l_aide_restent_valides_en_texte():
    codes = [c for kind, c in split_cahier(assistant.help_text()) if kind == "code"]
    assert len(codes) > 10
    for code in codes:
        assert parse_document(code).errors == [], code


def test_contexte_du_cahier():
    code = "a = 2\naffiche(a^2)\nb = c\n"
    doc, _ = evaluate_shared([], code)
    context = notebook_context([("texte", "Mon essai"), ("code", code)], [doc], current=1)
    assert "[texte]\nMon essai" in context
    assert "[cellule 1 : le curseur est ici]" in context
    assert "ligne 2 affiche : 4" in context
    assert "ERREUR ligne 3" in context
    assert notebook_context([("code", "\n")], [None]) == "(cahier vide)"


def test_question_sans_mise_en_forme(qapp):
    from PySide6.QtGui import QTextDocument

    asked = "2*x*3 et a_b_c ?\n# pas un titre\n1. un\n- deux ```grapher"
    document = QTextDocument()
    document.setMarkdown(question_markdown("expert", asked))
    assert document.toPlainText().split("\n") == ["Question (Expert)", *asked.split("\n")]


def test_calcul_trop_long_abandonne(monkeypatch):
    monkeypatch.setattr(assistant, "evaluate_shared", lambda *_: time.sleep(1))
    with pytest.raises(TimeoutError, match="cellule 1"):
        evaluate_cells([], ["a = 1"], timeout=0.05)


# --- la conversation ---------------------------------------------------------------------------

def test_reponse_sans_outil_devient_le_cahier(tmp_path):
    client = FakeClient(message(text("Voici :\n\n```grapher\naffiche(2 + 2)\n```\n")))
    talk = converse(tmp_path, client)
    answer = talk.run()
    assert answer.message == ""
    assert talk.blocks == [("texte", "### Question (Expert)\n\naire ?"), ("texte", "Voici :"),
                           ("code", "affiche(2 + 2)\n")]
    user, system, reply = answer.messages
    assert (user["role"], system["role"], reply["role"]) == ("user", "system", "assistant")
    assert "Expert" in system["content"][-1]["text"]


def test_les_outils_ecrivent_dans_le_cahier(tmp_path):
    client = FakeClient(
        message(tool("ajouter_bloc", genre="texte", contenu="Une idée"),
                tool("ajouter_bloc", genre="code", contenu="affiche(pas_defini)")),
        message(tool("modifier_bloc", numero=3, contenu="affiche(6 * 7)")),
        message(tool("ajouter_bloc", genre="texte", contenu="Avant", apres=1)),
        message(tool("supprimer_bloc", numero=3)),
        message(text("C'est écrit.")))
    seen = []
    talk = converse(tmp_path, client, written=lambda blocks, title: seen.append((blocks, title)))
    answer = talk.run()
    assert answer.message == "C'est écrit."
    assert talk.blocks[1:] == [("texte", "Avant"), ("code", "affiche(6 * 7)\n")]
    assert seen[-1] == (talk.blocks, None) and len(seen) == 6

    # Claude voit les erreurs, puis le résultat corrigé ; un résultat par appel, ensemble.
    results = client.requests[1]["messages"][-1]["content"]
    assert len(results) == 2 and "ERREUR ligne 1" in results[1]["content"]
    assert "affiche : 42" in client.requests[2]["messages"][-1]["content"][0]["content"]


def test_l_historique_ne_fait_que_s_allonger(tmp_path):
    client = FakeClient(message(tool("essayer", cellules=["affiche(1)"])), message(text("Un.")),
                        message(text("Deux.")))
    first = converse(tmp_path, client).run()
    history = list(first.messages)
    second = converse(tmp_path, client, Question("et après ?", "professeur", "(cahier vide)"),
                      history=history).run()
    assert history == first.messages == second.messages[:len(history)]
    for before, after in zip(client.requests, client.requests[1:]):
        assert after["messages"][:len(before["messages"])] == before["messages"]
        assert (after["system"], after["tools"]) == (before["system"], before["tools"])


def web_changes(request):
    return [b["type"] for m in request["messages"] if m["role"] == "system"
            for b in m["content"] if b["type"] != "text"]


def test_la_recherche_s_ajoute_et_se_retire_sans_changer_les_outils(tmp_path):
    client = FakeClient(*(message(text("Oui.")) for _ in range(5)))
    history = []
    for web in (False, True, True, False, True):
        history = converse(tmp_path, client, Question("?", "expert", "", web=web),
                           history=history).run().messages
    assert [web_changes(r) for r in client.requests] == [
        [], ["tool_addition"], ["tool_addition"], ["tool_addition", "tool_removal"],
        ["tool_addition", "tool_removal", "tool_addition"]]
    assert all(r["tools"] == assistant.TOOLS for r in client.requests)
    assert "web_search" not in [t["name"] for t in assistant.TOOLS]


def cited(content, url="https://exemple.fr/g_(physique)", title="La [gravité]"):
    return NS(type="text", text=content, citations=[NS(url=url, title=title)] * 2)


def search(number=1, done=True):
    call = NS(type="server_tool_use", id=f"s{number}", name="web_search", input={"query": "g"})
    result = NS(type="web_search_tool_result", tool_use_id=f"s{number}", content=[])
    return [call, result] if done else [call]


def test_recherche_en_pause_puis_sources(tmp_path):
    client = FakeClient(message(*search(), text("Début, "), stop="pause_turn"),
                        message(cited("g vaut 9,81.")))
    talk = converse(tmp_path, client)
    answer = talk.run()
    assert talk.blocks[1:] == [
        ("texte", "Début, g vaut 9,81."),
        ("texte", "**Sources :** [La gravité](https://exemple.fr/g_%28physique%29)")]
    # La pause se reprend en renvoyant le tour tel quel, sans rien ajouter.
    assert client.requests[1]["messages"][-1]["role"] == "assistant"
    assert [m["role"] for m in answer.messages] == ["user", "system", "assistant", "assistant"]


def test_source_deja_dans_le_cahier(tmp_path):
    client = FakeClient(
        message(tool("ajouter_bloc", genre="texte", contenu="[NIST](https://nist.gov) : 9,81")),
        message(cited("Voilà.", url="https://nist.gov")))
    talk = converse(tmp_path, client)
    assert talk.run().message == "Voilà." and len(talk.blocks) == 2


def test_recherche_melee_a_un_outil_ou_coupee(tmp_path):
    # Recherche et outil ensemble : seuls les résultats d'outils sont renvoyés, l'API cherche après.
    client = FakeClient(message(*search(done=False), tool("essayer", cellules=["affiche(1)"])),
                        message(search()[1], text("Un.")))
    converse(tmp_path, client).run()
    mixed, results = client.requests[1]["messages"][-2:]
    assert [b.type for b in mixed["content"]] == ["server_tool_use", "tool_use"]
    assert [b["type"] for b in results["content"]] == ["tool_result"]
    # Réponse coupée pendant une recherche : l'appel sans résultat n'est pas gardé.
    client = FakeClient(message(text("Un."), *search(done=False), stop="max_tokens"))
    assert [b.type for b in converse(tmp_path, client).run().messages[-1]["content"]] == ["text"]


def test_creer_un_cahier(tmp_path):
    client = FakeClient(message(tool("creer_cahier", titre="Les limites")),
                        message(tool("ajouter_bloc", genre="texte", contenu="Une limite…")),
                        message(tool("creer_cahier", titre="Exercices")), message(text("Voilà.")))
    seen = []
    asked = Question("un cours", "professeur", "", answers=[("texte", "ancien")])
    talk = converse(tmp_path, client, asked, written=lambda *change: seen.append(change))
    talk.run()
    # La question quitte l'ancien cahier pour le nouveau ; ce qui est écrit reste ensuite en place.
    assert seen[1] == ([("texte", "ancien")], None)
    assert seen[2][1] == "Les limites"
    assert [content for _, content in seen[2][0]] == [
        "# Les limites", "### Question (Professeur)\n\nun cours"]
    assert seen[-1] == ([("texte", "# Exercices")], "Exercices")


def test_essayer_avec_le_cahier_de_la_personne(tmp_path):
    talk = converse(tmp_path, None, Question("", "expert", "", codes=["a = 5\n"]))
    result, failed = talk.run_tool("essayer", {"cellules": ["affiche(2a)"],
                                               "avec": "cahier_personne"})
    assert not failed and "10" in result
    assert "ERREUR" in talk.run_tool("essayer", {"cellules": ["affiche(2a)"]})[0]
    assert talk.blocks == []   # rien n'est montré


@pytest.mark.parametrize("name, data", [
    ("ajouter_bloc", {"genre": "code"}), ("ajouter_bloc", {"genre": "image", "contenu": "x"}),
    ("ajouter_bloc", {"genre": "texte", "contenu": "```grapher\na = 1\n```"}),
    ("ajouter_bloc", {"genre": "texte", "contenu": "x", "apres": 9}),
    ("modifier_bloc", {"numero": 1, "contenu": "x"}), ("supprimer_bloc", {"numero": 0}),
    ("essayer", {"cellules": "a = 1"}), ("lire_fiche", {"id": "../app"}), ("inconnu", {}),
])
def test_appels_d_outils_mal_formes(tmp_path, name, data):
    talk = converse(tmp_path, None)
    _, failed = talk.run_tool(name, data)
    assert failed and talk.blocks == []


def test_fiche_et_suggestion(tmp_path):
    talk = converse(tmp_path, None)
    assert talk.run_tool("lire_fiche", {"id": "determinant"}) == (
        load_fiches()["determinant"].body, False)
    for title in ("Tangente", "Asymptote"):
        talk.run_tool("suggerer_amelioration", {"sujet": "langage", "titre": title,
                                                "description": "`tangente(f, 2)`"})
    saved = (tmp_path / "suggestions.md").read_text(encoding="utf-8")
    assert "## Tangente" in saved and "## Asymptote" in saved


def test_cellule_restee_en_erreur_une_correction_demandee(tmp_path):
    client = FakeClient(message(text("```grapher\naffiche(pas_defini)\n```")),
                        message(tool("modifier_bloc", numero=2, contenu="affiche(3)")),
                        message(text("")))
    talk = converse(tmp_path, client)
    talk.run()
    assert "Bloc 2, ligne 1" in client.requests[1]["messages"][-1]["content"]
    assert talk.blocks[-1] == ("code", "affiche(3)\n")


def test_relais_d_un_autre_modele(tmp_path):
    before = [NS(type="thinking"), text("a"), tool("essayer", cellules=[])]
    after = [NS(type="fallback"), NS(type="thinking"), text("b")]
    kept = assistant._content_to_send_back(before + after)
    assert [b.type for b in kept] == ["text", "fallback", "thinking", "text"]
    kept = assistant._content_to_send_back([*search(1), *search(2, done=False), *after])
    assert [b.type for b in kept[:3]] == ["server_tool_use", "web_search_tool_result", "fallback"]


def test_refus_arret_et_cle_absente(tmp_path):
    with pytest.raises(AssistantError, match="refusé"):
        converse(tmp_path, FakeClient(message(stop="refusal"))).run()
    with pytest.raises(MissingKey):
        converse(tmp_path, FakeClient(TypeError("Could not resolve authentication method"))).run()
    stop = threading.Event()
    stop.set()
    with pytest.raises(Cancelled):
        converse(tmp_path, FakeClient(), stop=stop).run()


def test_reponse_coupee(tmp_path):
    talk = converse(tmp_path, FakeClient(message(text("Le début"), stop="max_tokens")))
    talk.run()
    assert "coupée" in talk.blocks[-1][1]


# --- le cahier de réponse et le panneau -----------------------------------------------------------

def test_sync_ne_touche_que_ce_qui_change(qapp):
    notebook = Notebook(lambda url: None)
    notebook.sync([("texte", "a"), ("code", "k = 1\n"), ("texte", "fin")])
    kept = notebook.blocks[0], notebook.blocks[2]
    notebook.sync([("texte", "a"), ("code", "k = 2\n"), ("code", "affiche(k)\n"), ("texte", "fin")])
    assert (notebook.blocks[0], notebook.blocks[3]) == kept
    assert notebook.blocks_value()[1:3] == [("code", "k = 2\n"), ("code", "affiche(k)\n")]
    notebook.evaluate_all()
    assert notebook.cells()[1].doc.outputs == [(1, "2")]
    notebook.sync([("texte", "fin")])
    assert notebook.blocks == [kept[1]]
    notebook.sync([])
    assert notebook.blocks == []
    notebook.deleteLater()


@pytest.fixture
def window(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "data" / "brouillon.graph")
    window._set_blocks([("code", "a = 3\naffiche(a^2)\n")], None)
    yield window
    window.assistant.close()
    window.deleteLater()


def wait(qapp, condition, seconds=10):
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "trop long"
        qapp.processEvents()
        time.sleep(0.005)


def test_poser_une_question(window, qapp):
    panel = window.assistant
    client = FakeClient(message(tool("ajouter_bloc", genre="code", contenu="affiche(9)")),
                        message(text("Voilà.")), message(text("Encore.")))
    panel.make_client = lambda: client
    before = window.text()
    panel.prompt.setPlainText("Combien ?")
    panel.ask()
    assert panel.send_button.text() == "Arrêter"
    wait(qapp, lambda: panel.request is None)
    assert panel.notebook.blocks_value() == [("texte", "### Question (Expert)\n\nCombien ?"),
                                             ("code", "affiche(9)\n")]
    assert panel.status.text() == "Voilà." and panel.prompt.toPlainText() == ""
    assert window.text() == before   # le cahier de l'utilisateur n'est pas touché
    sent = client.requests[0]["messages"][0]["content"][0]["text"]
    assert "affiche : 9" in sent and "curseur" in sent

    # La suite de la conversation s'ajoute au même cahier et au même fichier.
    panel.prompt.setPlainText("Et après ?")
    panel.ask()
    wait(qapp, lambda: panel.request is None)
    assert "tel que tu l'as laissé" in client.requests[2]["messages"][-2]["content"][1]["text"]
    (saved,) = panel.previous_answers()
    assert saved.read_text(encoding="utf-8") == join_cahier(panel.notebook.blocks_value())

    panel.new_conversation()
    assert panel.history == [] and not panel.has_answers()
    assert panel.previous_answers() == [saved]


def test_case_recherche_internet(window, qapp):
    panel = window.assistant
    assert panel.web.isChecked()
    client = FakeClient(message(text("Un.")), message(text("Deux.")))
    panel.make_client = lambda: client
    for checked in (True, False):
        panel.web.setChecked(checked)
        panel.prompt.setPlainText("?")
        panel.ask()
        wait(qapp, lambda: panel.request is None)
    assert web_changes(client.requests[1]) == ["tool_addition", "tool_removal"]
    assert window.settings.value("assistant_web", type=bool) is False


def test_seuls_les_liens_web_s_ouvrent(window, monkeypatch):
    from PySide6.QtCore import QUrl

    opened = []
    monkeypatch.setattr("grapher.app.QDesktopServices.openUrl", opened.append)
    for link in ("https://nist.gov", "file:///C:/Windows/notepad.exe", "ms-settings:about"):
        window._on_link(QUrl(link))
    assert opened == [QUrl("https://nist.gov")]


def test_verifier_ma_cellule(window, qapp):
    client = FakeClient(message(text("C'est juste.")))
    window.assistant.make_client = lambda: client
    window.check_cell()
    wait(qapp, lambda: window.assistant.request is None)
    asked = client.requests[0]["messages"][0]["content"][2]["text"]
    assert "Vérifie le calcul de ma cellule 1." in asked


def test_arreter_garde_la_question(window, qapp):
    release = threading.Event()
    panel = window.assistant

    def slow_client():
        release.wait(5)
        return FakeClient(message(text("Trop tard.")))

    panel.make_client = slow_client
    panel.prompt.setPlainText("Combien ?")
    panel.ask()
    thread = panel.request._thread
    panel.cancel()
    release.set()
    thread.join(5)
    qapp.processEvents()
    assert panel.request is None and panel.prompt.toPlainText() == "Combien ?"
    assert panel.history == [] and not panel.has_answers()


def test_erreur_affichee(window, qapp):
    panel = window.assistant
    panel.make_client = lambda: FakeClient(message(stop="refusal"))
    panel.prompt.setPlainText("Combien ?")
    panel.ask()
    wait(qapp, lambda: panel.request is None)
    assert "refusé" in panel.status.text() and panel.prompt.toPlainText() == "Combien ?"


def test_deux_cahiers_deux_fichiers(window, qapp):
    panel = window.assistant
    panel.make_client = lambda: FakeClient(
        message(tool("ajouter_bloc", genre="texte", contenu="Un")),
        message(tool("creer_cahier", titre="Deuxième")), message(text("Fait.")))
    panel.prompt.setPlainText("Deux cahiers")
    panel.ask()
    wait(qapp, lambda: panel.request is None)
    assert panel.text() == "# Deuxième\n"
    assert sorted(p.stem.split(" ", 2)[2] for p in panel.previous_answers()) == [
        "Deux cahiers", "Deuxième"]
