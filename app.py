"""Weboberfläche für den KI-Verordnungs-Assistenten.

Start:  streamlit run app.py
"""
import re

import anthropic
import httpx
import ollama
import streamlit as st

from rag_core import einbetten, lade_embedding_modell, oeffne_sammlung

# Lokales Modell über Ollama (kostenlos). Für schwächere Rechner: "gemma4:e4b".
LOKALES_MODELL = "gemma4:12b"
# Optional: Claude über die API (kostet pro Anfrage, Antworten meist besser).
CLAUDE_MODELL = "claude-opus-5-5"
ANZAHL_TREFFER = 8

SYSTEM_PROMPT = """Du bist ein Assistent für die Verordnung (EU) 2024/1689 (KI-Verordnung, „AI Act“).
Beantworte Fragen auf Deutsch und stütze dich nur auf die Auszüge, die dir in <quellen> mitgegeben werden.
- Nenne zu jeder Aussage die Fundstelle in eckigen Klammern, z. B. [Art. 5 Abs. 1] oder [Erwägungsgrund 12] oder [Anhang III].
- Verbindliche Pflichten stehen in den Artikeln und Anhängen. Erwägungsgründe dienen nur der Auslegung; kennzeichne sie so.
- Reichen die Auszüge nicht aus, sag das offen, statt zu raten, und nenne, wonach man suchen müsste.
- Antworte klar und verständlich, auch für Leser ohne juristische Ausbildung.
- Weise bei konkreten Einzelfällen kurz darauf hin, dass dies keine Rechtsberatung ist."""


@st.cache_resource(show_spinner="Lade Embedding-Modell (beim ersten Mal dauert das etwas) ...")
def ressourcen():
    return lade_embedding_modell(), oeffne_sammlung()


def fundstelle(meta: dict) -> str:
    t = meta.get("type")
    if t == "erwaegungsgrund":
        return f"Erwägungsgrund {meta['recital_number']}"
    if t == "anhang":
        return f"Anhang {meta['annex']}"
    s = f"Art. {meta['article_number']}"
    if "paragraph" in meta:
        s += f" Abs. {meta['paragraph']}"
    if "definition_number" in meta:
        s += f" Nr. {meta['definition_number']}"
    return s


def suche(frage: str):
    modell, sammlung = ressourcen()
    vektor = einbetten(modell, [frage])[0]
    erg = sammlung.query(query_embeddings=[vektor], n_results=ANZAHL_TREFFER)
    treffer = [
        {"id": i, "text": d, "meta": m, "abstand": a}
        for i, d, m, a in zip(erg["ids"][0], erg["documents"][0], erg["metadatas"][0], erg["distances"][0])
    ]
    # Wird ein Artikel ausdrücklich genannt ("Artikel 5", "Art. 50"), seine Absätze zusätzlich aufnehmen.
    bekannt = {t["id"] for t in treffer}
    for nr in {int(n) for n in re.findall(r"\bArt(?:ikel|\.)?\s*(\d{1,3})\b", frage)}:
        extra = sammlung.get(where={"article_number": nr}, limit=12)
        for i, d, m in zip(extra["ids"], extra["documents"], extra["metadatas"]):
            if i not in bekannt:
                treffer.append({"id": i, "text": d, "meta": m, "abstand": None})
                bekannt.add(i)
    return treffer


def quellen_block(treffer) -> str:
    teile = [
        f'<quelle fundstelle="{fundstelle(t["meta"])}">\n{t["meta"]["context_header"]}\n\n{t["text"]}\n</quelle>'
        for t in treffer
    ]
    return "<quellen>\n" + "\n\n".join(teile) + "\n</quellen>"


def nachrichten_bauen(verlauf, treffer):
    """Bisheriger Chat + neueste Frage mit den gefundenen Quellen davor."""
    return list(verlauf[:-1]) + [{
        "role": "user",
        "content": f"{quellen_block(treffer)}\n\nFrage: {verlauf[-1]['content']}",
    }]


def antwort_lokal(verlauf, treffer, modell):
    """Antwort vom lokalen Modell über Ollama, Stück für Stück."""
    nachrichten = [{"role": "system", "content": SYSTEM_PROMPT}] + nachrichten_bauen(verlauf, treffer)
    for teil in ollama.chat(
        model=modell,
        messages=nachrichten,
        stream=True,
        think=False,                    # kein langes "Nachdenken": schneller auf normalen PCs
        options={"num_ctx": 16384,      # genug Platz für Frage + 8 Quellen
                 "temperature": 0.2},   # sachlich statt kreativ
    ):
        yield teil["message"]["content"]


def antwort_claude(verlauf, treffer):
    """Antwort von Claude über die API, Stück für Stück."""
    client = anthropic.Anthropic()  # nutzt ANTHROPIC_API_KEY oder die Anmeldung per `ant auth login`
    with client.beta.messages.stream(
        model=CLAUDE_MODELL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=nachrichten_bauen(verlauf, treffer),
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        for text in stream.text_stream:
            yield text
        final = stream.get_final_message()
        if final.stop_reason == "refusal":
            yield "\n\n_Die Anfrage wurde vom Modell abgelehnt._"
        elif final.stop_reason == "max_tokens":
            yield "\n\n_(Antwort wurde wegen der Längenbegrenzung abgeschnitten.)_"


st.set_page_config(page_title="KI-Verordnung Assistent", page_icon="⚖️")
st.title("Assistent zur KI-Verordnung (EU) 2024/1689")
st.caption("Antworten basieren auf dem amtlichen Text. Keine Rechtsberatung.")

with st.sidebar:
    st.header("Einstellungen")
    quelle = st.radio("Sprachmodell", ["Lokal über Ollama (kostenlos)", "Claude über API (kostenpflichtig)"])
    lokal = quelle.startswith("Lokal")
    if lokal:
        lokales_modell = st.text_input("Ollama-Modell", LOKALES_MODELL,
                                       help="Muss vorher mit `ollama pull <name>` geladen sein.")
    if st.button("Neuen Chat beginnen"):
        st.session_state.verlauf = []

if "verlauf" not in st.session_state:
    st.session_state.verlauf = []  # nur Fragen und Antworten, ohne Quellen

for n in st.session_state.verlauf:
    with st.chat_message(n["role"]):
        st.markdown(n["content"])

if frage := st.chat_input("Frage zur KI-Verordnung stellen ..."):
    st.session_state.verlauf.append({"role": "user", "content": frage})
    with st.chat_message("user"):
        st.markdown(frage)
    with st.chat_message("assistant"):
        treffer = suche(frage)
        try:
            if lokal:
                text = st.write_stream(antwort_lokal(st.session_state.verlauf, treffer, lokales_modell))
            else:
                text = st.write_stream(antwort_claude(st.session_state.verlauf, treffer))
        except (ConnectionError, httpx.ConnectError):
            text = "Ollama läuft nicht. Bitte die Ollama-App starten (Anleitung, Schritt 4)."
            st.error(text)
        except ollama.ResponseError as e:
            if e.status_code == 404:
                text = f"Das Modell ist noch nicht geladen. Bitte im Terminal `ollama pull {lokales_modell}` ausführen."
            else:
                text = f"Fehler von Ollama: {e.error}"
            st.error(text)
        except anthropic.AuthenticationError:
            text = "Kein gültiger API-Schlüssel gefunden. Bitte den Abschnitt zu Claude in der Anleitung prüfen."
            st.error(text)
        except anthropic.RateLimitError:
            text = "Zu viele Anfragen in kurzer Zeit. Bitte kurz warten und erneut versuchen."
            st.error(text)
        except anthropic.APIStatusError as e:
            text = f"Fehler der Claude-API ({e.status_code}): {e.message}"
            st.error(text)
        except anthropic.APIConnectionError:
            text = "Keine Verbindung zur Claude-API. Bitte Internetverbindung prüfen."
            st.error(text)
        with st.expander(f"Verwendete Quellen ({len(treffer)})"):
            for t in treffer:
                st.markdown(f"**[{fundstelle(t['meta'])}]({t['meta']['url']})** – {t['meta']['context_header']}")
                st.text(t["text"][:600] + (" ..." if len(t["text"]) > 600 else ""))
    st.session_state.verlauf.append({"role": "assistant", "content": text})
