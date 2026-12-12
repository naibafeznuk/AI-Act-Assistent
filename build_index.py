"""Liest chunks.jsonl, berechnet BGE-M3-Embeddings und speichert alles in der lokalen Chroma-Datenbank.

Aufruf:  python build_index.py
Dauert auf einem normalen Laptop ca. 10-30 Minuten (einmalig).
"""
import json

from rag_core import CHUNKS_DATEI, einbetten, lade_embedding_modell, oeffne_sammlung


def flache_metadaten(c: dict) -> dict:
    """Chroma erlaubt nur einfache Werte (Text/Zahl) als Metadaten."""
    m = {"type": c["type"], "context_header": c["context_header"]}
    for k, v in c["metadata"].items():
        if v is None:
            continue
        if isinstance(v, list):
            v = "\n".join(v)
        m[k] = v
    return m


def main():
    chunks = [json.loads(z) for z in open(CHUNKS_DATEI, encoding="utf-8")]
    print(f"{len(chunks)} Abschnitte geladen. Lade Embedding-Modell ...")
    modell = lade_embedding_modell()
    sammlung = oeffne_sammlung(neu=True)
    vektoren = einbetten(modell, [c["embed_text"] for c in chunks])
    for i in range(0, len(chunks), 200):
        teil = chunks[i:i + 200]
        sammlung.add(
            ids=[c["id"] for c in teil],
            documents=[c["text"] for c in teil],
            embeddings=vektoren[i:i + 200],
            metadatas=[flache_metadaten(c) for c in teil],
        )
    print(f"Fertig: {sammlung.count()} Abschnitte in der Datenbank.")


if __name__ == "__main__":
    main()
