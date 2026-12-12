# KI-Verordnungs-Assistent – Anleitung zum Starten

Diese Anleitung ist für Einsteiger gedacht. Du brauchst etwa 30–60 Minuten, die meiste Zeit davon wartest du nur.

**Was passiert im Hintergrund?**
1. `chunks.jsonl` enthält die KI-Verordnung, zerlegt in 815 kurze Abschnitte.
2. `build_index.py` rechnet jeden Abschnitt mit dem Modell **BGE-M3** in einen Zahlenvektor um und speichert ihn in einer kleinen Datenbank (**Chroma**, Ordner `chroma_db`). Das passiert **einmal** und läuft komplett auf deinem Rechner.
3. `app.py` ist die Weboberfläche. Bei jeder Frage sucht sie die 8 passendsten Abschnitte heraus und gibt sie zusammen mit der Frage an ein Sprachmodell. Das antwortet dann mit Fundstellen wie [Art. 5 Abs. 1].

Als Sprachmodell nutzt die App standardmäßig **Gemma 4 (12B)** von Google. Es läuft über das Programm **Ollama** direkt auf deinem Rechner und ist **kostenlos**, auch pro Frage. Wahlweise kannst du in der Seitenleiste auf **Claude** umschalten. Das kostet pro Frage ein paar Cent, antwortet aber meist genauer (siehe Anhang am Ende).

**Was dein Rechner braucht:** mindestens 16 GB Arbeitsspeicher und etwa 15 GB freien Speicherplatz. Mit nur 8 GB Arbeitsspeicher nimmst du das kleinere Modell `gemma4:e4b` (siehe Schritt 4). Eine Grafikkarte (z. B. NVIDIA mit 8 GB oder mehr) oder ein Mac mit M-Chip macht die Antworten deutlich schneller. Ohne sie kann eine Antwort eine bis mehrere Minuten dauern.

---

## Schritt 1: Python installieren

Du brauchst **Python 3.10 oder neuer**.

- **Windows:** Lade Python von https://www.python.org/downloads/ herunter. Setz im Installer unbedingt das Häkchen bei **„Add python.exe to PATH“**.
- **Mac:** Lade Python ebenfalls von https://www.python.org/downloads/ herunter und installiere es.

Zur Kontrolle öffnest du ein Terminal. Unter Windows ist das die **„Eingabeaufforderung“** oder **„PowerShell“**, auf dem Mac das Programm **„Terminal“**. Gib dort ein:

```
python --version
```

Auf dem Mac heißt der Befehl eventuell `python3`. Dann verwendest du im Folgenden überall `python3` statt `python`.

## Schritt 2: Projektordner anlegen

Alle Dateien liegen im Projektordner `AI-Act-Assistent` (auch auf GitHub: https://github.com/naibafeznuk/AI-Act-Assistent). Diese Dateien gehören dazu:

```
app.py  build_index.py  rag_core.py  build_chunks.py  chunks.jsonl  requirements.txt  ANLEITUNG.md  quelle/
```

Wechsle dann im Terminal in diesen Ordner, zum Beispiel:

```
cd "E:\OneDrive\Dokumente\1 wichtige Dokumente\Arbeit\AI-Act-Assistent"
```

## Schritt 3: Benötigte Pakete installieren

Leg eine abgeschlossene Python-Umgebung an. Dann landet nichts davon in deinem System.

```
python -m venv .venv
```

Aktiviere die Umgebung:

- Windows: `.venv\Scripts\activate`
- Mac: `source .venv/bin/activate`

Danach steht `(.venv)` vor der Eingabezeile. **Diesen Aktivierungsbefehl musst du in jedem neuen Terminalfenster wiederholen.**

Installiere jetzt die Pakete. Das dauert ein paar Minuten:

```
pip install -r requirements.txt
```

## Schritt 4: Ollama und das Sprachmodell installieren

1. Lade Ollama von https://ollama.com/download herunter und installiere es wie ein normales Programm. Danach läuft Ollama im Hintergrund. Unter Windows siehst du ein kleines Lama-Symbol unten rechts in der Taskleiste, auf dem Mac oben in der Menüleiste.
2. Lade das Sprachmodell herunter, etwa 8 GB:
   ```
   ollama pull gemma4:12b
   ```
   Hat dein Rechner nur 8 GB Arbeitsspeicher, nimm stattdessen `ollama pull gemma4:e4b` und trag in der App links unter „Ollama-Modell“ `gemma4:e4b` ein.
3. Kurzer Test, ob alles läuft: `ollama run gemma4:12b "Sag Hallo auf Deutsch"`. Kommt eine Antwort, ist alles bereit.

## Schritt 5: Datenbank aufbauen (nur einmal)

```
python build_index.py
```

Beim ersten Mal lädt das Skript das Modell BGE-M3 herunter, etwa 2,3 GB. Danach berechnet es die Vektoren für alle 815 Abschnitte. Auf einem normalen Laptop dauert das etwa **10–30 Minuten**. Wenn alles geklappt hat, erscheint am Ende `Fertig: 815 Abschnitte in der Datenbank.`

## Schritt 6: App starten

```
streamlit run app.py
```

Im Browser öffnet sich http://localhost:8501. Links in der Seitenleiste ist „Lokal über Ollama (kostenlos)“ bereits ausgewählt. Stell deine Frage, zum Beispiel:
- „Welche KI-Praktiken sind verboten?“
- „Wann ist ein KI-System ein Hochrisiko-System?“
- „Welche Pflichten haben Betreiber von Hochrisiko-KI-Systemen?“
- „Ab wann gelten die Regeln für KI-Modelle mit allgemeinem Verwendungszweck?“

Unter jeder Antwort kannst du **„Verwendete Quellen“** aufklappen. Dort siehst du die gefundenen Abschnitte mit Links zu EUR-Lex.

Zum Beenden drückst du im Terminal `Strg + C`. Für den nächsten Start reichen diese Schritte: Prüfen, dass Ollama läuft, Terminal öffnen, in den Ordner wechseln, Umgebung aktivieren (Schritt 3) und `streamlit run app.py` eingeben.

---

## Häufige Probleme

| Meldung | Lösung |
|---|---|
| `python` wird nicht gefunden | Unter Windows Python neu installieren und dabei „Add to PATH“ anhaken. Auf dem Mac `python3` verwenden. |
| `No module named ...` | Die Umgebung ist nicht aktiviert. Wiederhole den Aktivierungsbefehl aus Schritt 3. |
| „Ollama läuft nicht“ | Ollama-App starten (Schritt 4). |
| „Das Modell ist noch nicht geladen“ | `ollama pull <modellname>` ausführen. Der Name muss genau dem in der Seitenleiste entsprechen. |
| Antworten dauern sehr lange | Kleineres Modell `gemma4:e4b` nehmen (Schritt 4) oder auf Claude umschalten. |
| „Kein gültiger API-Schlüssel gefunden“ (nur bei Claude) | Anhang unten: `ant auth login` erneut ausführen oder den Schlüssel im aktuellen Terminal setzen. |
| „credit balance is too low“ (nur bei Claude) | In der Console unter Billing Guthaben aufladen. |
| Die App findet nichts oder meldet einen Fehler bei der Datenbank | Schritt 5 wurde noch nicht ausgeführt oder ist abgebrochen. Führe ihn erneut aus. |

## Technische Details (für später)

- Lokales LLM: `gemma4:12b` über Ollama, Denkmodus aus, Temperatur 0,2, Kontext 16.384 Tokens. Voreinstellung oben in `app.py` (`LOKALES_MODELL`).
- Optionales LLM: `claude-opus-5-5` mit Effort „medium“. Lehnt das Modell eine Anfrage aus Sicherheitsgründen ab, springt automatisch ein Ersatzmodell ein (Fallback).
- Suche: BGE-M3 (dicht, Kosinus) liefert 8 Treffer. Nennt die Frage einen Artikel („Artikel 5“), kommen dessen Absätze zusätzlich dazu.
- Die Chunks lassen sich mit `python build_chunks.py <eur-lex.html> chunks.jsonl` neu erzeugen. Danach muss Schritt 5 wiederholt werden.
- Die Antworten sind keine Rechtsberatung.

## Anhang: Claude als Alternative einrichten (optional, kostenpflichtig)

Diesen Teil brauchst du nur, wenn du in der Seitenleiste auf „Claude über API“ umschalten willst. Die Claude-API ist **getrennt von deinem claude.ai-Abo**. Du brauchst dafür ein Konto in der **Claude Console** (https://platform.claude.com) und dort Guthaben unter **Billing**. Eine Frage kostet grob **3–6 Cent**.

> **Wichtig:** Gib deinen API-Schlüssel niemals in einen Chat ein, auch nicht hier im Projekt. Speichere ihn nirgends, wo andere ihn sehen können.

**Variante A (empfohlen): Anmeldung über den Browser, ganz ohne Schlüssel**
1. Installiere das Kommandozeilen-Werkzeug `ant`:
   - Mac: `brew install anthropics/tap/ant`
   - Windows und Linux: Folge der Anleitung unter https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
2. Gib im Terminal ein: `ant auth login`. Im Browser öffnet sich eine Seite. Dort meldest du dich an oder legst ein Konto an und bestätigst die Anmeldung.
3. Fertig. Die App findet die Anmeldung von selbst. Nach einigen Wochen läuft die Anmeldung ab, dann gibst du `ant auth login` einfach noch einmal ein.

**Variante B: API-Schlüssel**
1. Öffne https://platform.claude.com/settings/keys, klicke auf **„Create Key“** und kopiere den Schlüssel. Er beginnt mit `sk-ant-`.
2. Setz den Schlüssel im Terminal, im selben Fenster, in dem du die App startest:
   - Windows (PowerShell): `$env:ANTHROPIC_API_KEY="sk-ant-..."`
   - Windows (Eingabeaufforderung): `set ANTHROPIC_API_KEY=sk-ant-...`
   - Mac: `export ANTHROPIC_API_KEY="sk-ant-..."`

   Das gilt nur für dieses eine Terminalfenster. Öffnest du ein neues, setzt du den Schlüssel dort noch einmal.
