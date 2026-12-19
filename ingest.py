"""Carga documentos de ./docs, los divide en chunks y los guarda en pgvector.

Uso:  python ingest.py
Chunking: 1000 caracteres con solape de 150 (15%). Ver README para la justificación.

Cada ejecución borra la colección y la vuelve a crear, así que se puede repetir
sin duplicar fragmentos. Los embeddings se envían por lotes con pausas para
respetar el límite de la capa gratuita de Gemini (100 peticiones por minuto).
"""
import time
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag import get_store

DOCS_DIR = Path("docs")
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
BATCH_SIZE = 80      # chunks por lote (< 100 peticiones/minuto)
PAUSE_SECONDS = 62   # pausa entre lotes
RETRY_WAIT = 65      # espera si aun asi aparece un 429
MAX_RETRIES = 5


def load_all():
    docs = []
    for path in sorted(DOCS_DIR.glob("**/*")):
        if path.name.upper().startswith("LEEME"):
            continue
        if path.suffix.lower() == ".pdf":
            loaded = PyPDFLoader(str(path)).load()
        elif path.suffix.lower() in {".txt", ".md"}:
            loaded = TextLoader(str(path), encoding="utf-8").load()
        else:
            continue
        for d in loaded:
            d.metadata["source"] = path.name
        docs.extend(loaded)
        print(f"Cargado {path.name}: {len(loaded)} páginas/secciones")
    return docs


def add_in_batches(store, chunks):
    total_batches = (len(chunks) + BATCH_SIZE - 1) // BATCH_SIZE
    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i:i + BATCH_SIZE]
        n = i // BATCH_SIZE + 1
        for attempt in range(MAX_RETRIES):
            try:
                store.add_documents(batch)
                break
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    print(f"  Límite de la API alcanzado, esperando {RETRY_WAIT}s (intento {attempt + 1})...")
                    time.sleep(RETRY_WAIT)
                else:
                    raise
        else:
            raise RuntimeError("No se pudo completar un lote tras varios intentos.")
        print(f"Lote {n}/{total_batches}: {min(i + BATCH_SIZE, len(chunks))}/{len(chunks)} chunks guardados")
        if i + BATCH_SIZE < len(chunks):
            time.sleep(PAUSE_SECONDS)


def main():
    docs = load_all()
    if not docs:
        print("No hay documentos en ./docs (PDF, TXT o MD).")
        return
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    print(f"{len(docs)} documentos -> {len(chunks)} chunks")
    store = get_store(reset=True)  # recrea la colección para no duplicar
    add_in_batches(store, chunks)
    print("Listo: embeddings guardados en pgvector.")


if __name__ == "__main__":
    main()
