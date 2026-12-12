#!/usr/bin/env python3
"""Zerlegt die EUR-Lex-HTML der KI-Verordnung (EU) 2024/1689 in RAG-Chunks (JSONL).

Aufruf:  python build_chunks.py <eingabe.html> <ausgabe.jsonl>
Benötigt: beautifulsoup4, lxml

Granularität:
  - Erwägungsgrund: 1 Chunk je Erwägungsgrund
  - Artikel: 1 Chunk je Absatz; Artikel ohne Absätze = 1 Chunk
    Art. 3 (Begriffsbestimmungen): 1 Chunk je Begriff
    Zu lange Absätze (> MAX_CHARS) werden an Aufzählungspunkten geteilt,
    der Einleitungssatz wird jedem Teil vorangestellt.
  - Anhang: an Zwischenüberschriften / obersten Nummern geteilt, zu MAX_CHARS gepackt
Fußnotenmarker werden aus dem Text entfernt, die Fußnoten stehen in metadata.footnotes.
"""
import json, re, sys
import warnings
from bs4 import BeautifulSoup, NavigableString, Tag, XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

MAX_CHARS = 2500
DOC = "Verordnung (EU) 2024/1689 (KI-Verordnung)"
BASE_URL = "https://eur-lex.europa.eu/legal-content/DE/TXT/HTML/?uri=OJ:L_202401689#"
ROMAN = {"I":1,"II":2,"III":3,"IV":4,"V":5,"VI":6,"VII":7,"VIII":8,"IX":9,"X":10,"XI":11,"XII":12,"XIII":13}

def norm(t):
    t = t.replace("\xa0", " ")
    return re.sub(r"[ \t\r\f\v]+", " ", t).strip()

def inline_text(el):
    """Text eines Elements ohne Fußnotenmarker."""
    parts = []
    for d in el.descendants:
        if isinstance(d, NavigableString):
            if any(isinstance(p, Tag) and p.name == "a" and (p.get("id") or "").startswith("ntc") for p in d.parents):
                continue
            parts.append(str(d))
    return norm("".join(parts)).replace(" ,", ",").replace(" .", ".")

def footnote_ids(el):
    return [a["href"].lstrip("#") for a in el.find_all("a", id=re.compile(r"^ntc"))]

def render(el, depth=0):
    """Block-Rendering: Aufzählungstabellen werden zu 'a) Text'-Zeilen mit Einrückung."""
    lines = []
    for child in el.children:
        if not isinstance(child, Tag):
            if norm(str(child)):
                lines.append("  " * depth + norm(str(child)))
            continue
        if child.name == "table":
            for tr in child.find_all("tr", recursive=False) or child.select(":scope > tbody > tr"):
                tds = tr.find_all("td", recursive=False)
                tds = [td for td in tds if td.get_text(strip=True)]
                if len(tds) >= 2:
                    label = inline_text(tds[0])
                    body = render(tds[-1], depth + 1)
                    first, *rest = body.split("\n") if body else [""]
                    lines.append("  " * depth + f"{label} {first.strip()}")
                    lines.extend(rest)
                elif tds:
                    lines.append(render(tds[0], depth))
        elif child.name in ("p", "span") or (child.name == "div" and not child.find(["p", "table", "div"])):
            t = inline_text(child)
            if t:
                lines.append("  " * depth + t)
        elif child.name in ("div", "td", "tbody"):
            r = render(child, depth)
            if r:
                lines.append(r)
    return "\n".join(l for l in lines if l.strip())

def top_items(container):
    """Oberste Blöcke eines Containers als (text, element)-Liste."""
    items = []
    for child in container.children:
        if isinstance(child, Tag):
            wrapper = BeautifulSoup("<div></div>", "lxml").div
            wrapper.append(child.__copy__())
            t = render(wrapper)
            if t:
                items.append((t, child))
    return items

def pack(lead, items, max_chars=MAX_CHARS):
    """Packt Textblöcke bis max_chars; lead wird jedem Teil vorangestellt."""
    groups, cur = [], []
    for t in items:
        if cur and len("\n".join([lead] + cur + [t])) > max_chars:
            groups.append(cur); cur = []
        cur.append(t)
    if cur: groups.append(cur)
    return ["\n".join(([lead] if lead else []) + g) for g in groups]

def main(src, dst):
    soup = BeautifulSoup(open(src, encoding="utf-8").read(), "lxml")

    # Fußnoten einsammeln
    notes = {}
    for p in soup.find_all("p", class_="oj-note"):
        a = p.find("a", id=re.compile(r"^ntr"))
        if a:
            notes[a["id"]] = inline_text(p)
    def fns(el):
        return [notes[i] for i in footnote_ids(el) if i in notes]

    chunks = []
    def add(cid, typ, text, header, anchor, footnotes=None, **meta):
        meta = {k: v for k, v in meta.items() if v is not None}
        chunks.append({
            "id": cid, "type": typ, "text": text,
            "context_header": header,
            "embed_text": f"{header}\n\n{text}",
            "metadata": {"source": DOC, "anchor": anchor, "url": BASE_URL + anchor,
                         **meta, "footnotes": footnotes or [], "char_len": len(text)},
        })

    # --- Erwägungsgründe
    for div in soup.find_all("div", id=re.compile(r"^rct_\d+$")):
        n = int(div["id"].split("_")[1])
        tds = div.find_all("td")
        text = render(tds[-1]) if tds else render(div)
        add(f"erwg-{n}", "erwaegungsgrund", text, f"{DOC}, Erwägungsgrund {n}", div["id"],
            fns(div), recital_number=n)

    # --- Artikel
    for art in soup.find_all("div", id=re.compile(r"^art_\d+$")):
        n = int(art["id"].split("_")[1])
        title = inline_text(art.find("p", class_="oj-sti-art"))
        cpt = art.find_parent("div", id=re.compile(r"^cpt_[IVX]+$"))
        sct = art.find_parent("div", id=re.compile(r"^cpt_[IVX]+\.sct_\d+$"))
        def heading(div):
            if not div: return None, None
            tit = div.find("div", id=div["id"] + ".tit_1")
            return inline_text(div.find("p", recursive=False)), (inline_text(tit) if tit else None)
        cpt_label, cpt_title = heading(cpt)
        sct_label, sct_title = heading(sct)
        base = dict(article_number=n, article_title=title,
                    chapter=cpt["id"].split("_")[1] if cpt else None,
                    chapter_number=ROMAN.get(cpt["id"].split("_")[1]) if cpt else None,
                    chapter_title=cpt_title,
                    section=int(sct["id"].split("_")[-1]) if sct else None,
                    section_title=sct_title)
        ctx = " | ".join(x for x in [
            f"Kapitel {base['chapter']}: {cpt_title}" if cpt else None,
            f"Abschnitt {base['section']}: {sct_title}" if sct else None] if x)
        def hdr(extra=""):
            return f"{DOC}, Artikel {n}{extra} – {title}" + (f" ({ctx})" if ctx else "")

        paras = art.find_all("div", id=re.compile(r"^\d{3}\.\d{3}$"), recursive=False)
        if paras:
            for p in paras:
                k = int(p["id"].split(".")[1])
                text = render(p)
                parts = [text]
                if len(text) > MAX_CHARS:
                    items = [t for t, _ in top_items(p)]
                    parts = pack(items[0], items[1:])
                for i, part in enumerate(parts, 1):
                    suf = f"-t{i}" if len(parts) > 1 else ""
                    add(f"art-{n}-abs-{k}{suf}", "artikel", part, hdr(f" Absatz {k}"), p["id"],
                        fns(p), paragraph=k, part=i if len(parts) > 1 else None, **base)
        else:
            body = [c for c in art.children if isinstance(c, Tag)
                    and "oj-ti-art" not in (c.get("class") or []) and not (c.get("id") or "").endswith(".tit_1")]
            items = []
            for c in body:
                w = BeautifulSoup("<div></div>", "lxml").div; w.append(c.__copy__())
                t = render(w)
                if t: items.append((t, c))
            full = "\n".join(t for t, _ in items)
            if n == 3:  # Begriffsbestimmungen: ein Chunk je Begriff
                lead = items[0][0]
                for t, c in items[1:]:
                    m = re.match(r"(\d+)\.\s*„([^“]+)“", t)
                    num = int(m.group(1)) if m else None
                    add(f"art-3-def-{num}", "begriffsbestimmung", f"{lead}\n{t}",
                        hdr(f" Nr. {num}"), art["id"], fns(c), definition_number=num,
                        definition_term=m.group(2) if m else None, **base)
            elif len(full) > MAX_CHARS:
                parts = pack(items[0][0], [t for t, _ in items[1:]])
                for i, part in enumerate(parts, 1):
                    add(f"art-{n}-t{i}", "artikel", part, hdr(), art["id"], fns(art), part=i, **base)
            else:
                add(f"art-{n}", "artikel", full, hdr(), art["id"], fns(art), **base)

    # --- Anhänge
    for anx in soup.find_all("div", id=re.compile(r"^anx_[IVX]+$")):
        roman = anx["id"].split("_")[1]
        tis = anx.find_all("p", class_="oj-doc-ti", recursive=False)
        title = inline_text(tis[1]) if len(tis) > 1 else ""
        header = f"{DOC}, Anhang {roman} – {title}"
        # Blöcke nach Zwischenüberschriften gruppieren
        sections, cur_head, cur = [], None, []
        for t, c in top_items(anx):
            if c.name == "p" and "oj-doc-ti" in (c.get("class") or []):
                continue
            if c.name == "p" and any(k.startswith("oj-ti-grseq") for k in c.get("class") or []):
                if cur: sections.append((cur_head, cur))
                cur_head, cur = t, []
                continue
            cur.append((t, c))
        if cur: sections.append((cur_head, cur))
        idx = 0
        for head, items in sections:
            texts = [t for t, _ in items]
            for part in pack(head or "", texts):
                idx += 1
                els = [c for _, c in items]
                add(f"anhang-{roman}-t{idx}", "anhang", part, header + (f" | {head}" if head else ""),
                    anx["id"], [n for c in els for n in fns(c)] if idx else [],
                    annex=roman, annex_number=ROMAN[roman], annex_title=title,
                    annex_section=head, part=idx)
        # Fußnoten nur grob je Abschnitt (siehe oben); ausreichend für V1

    with open(dst, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    from collections import Counter
    print(Counter(c["type"] for c in chunks), "gesamt:", len(chunks))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
