"""Gemeinsame Bausteine: Embedding-Modell (BGE-M3) und Chroma-Datenbank."""
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

HIER = Path(__file__).resolve().parent
DB_ORDNER = HIER / "chroma_db"
CHUNKS_DATEI = HIER / "chunks.jsonl"
SAMMLUNG = "ki_verordnung"
EMBEDDING_MODELL = "BAAI/bge-m3"


def lade_embedding_modell() -> SentenceTransformer:
    # Beim ersten Start werden ca. 2,3 GB heruntergeladen und danach lokal zwischengespeichert.
    return SentenceTransformer(EMBEDDING_MODELL)


def oeffne_sammlung(neu: bool = False):
    client = chromadb.PersistentClient(path=str(DB_ORDNER))
    if neu:
        try:
            client.delete_collection(SAMMLUNG)
        except Exception:
            pass
    return client.get_or_create_collection(SAMMLUNG, metadata={"hnsw:space": "cosine"})


def einbetten(modell: SentenceTransformer, texte: list[str], batch_size: int = 16):
    return modell.encode(texte, batch_size=batch_size, normalize_embeddings=True,
                         show_progress_bar=len(texte) > 1).tolist()
