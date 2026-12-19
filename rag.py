"""Vector store persistente (pgvector en Supabase) y herramienta de búsqueda."""
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector
from langchain_core.tools import tool

import config

COLLECTION = "documentos"
_store = None


def _conn_string() -> str:
    url = config.get("DATABASE_URL")
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


def get_store(reset: bool = False) -> PGVector:
    """reset=True borra la colección y la crea de nuevo (lo usa ingest.py)."""
    global _store
    if _store is None or reset:
        embeddings = GoogleGenerativeAIEmbeddings(model=config.get("GEMINI_EMBEDDING_MODEL"))
        _store = PGVector(
            embeddings=embeddings,
            collection_name=COLLECTION,
            connection=_conn_string(),
            use_jsonb=True,
            pre_delete_collection=reset,
        )
    return _store


@tool
def buscar_documentos(consulta: str) -> str:
    """Busca en la base de conocimiento (documentos cargados) y devuelve los pasajes
    más relevantes junto con su fuente. Úsala para cualquier pregunta sobre el
    contenido de los documentos."""
    docs = get_store().similarity_search(consulta, k=4)
    if not docs:
        return "No se encontraron pasajes relevantes en los documentos."
    partes = []
    for i, d in enumerate(docs, 1):
        fuente = d.metadata.get("source", "desconocida")
        pagina = d.metadata.get("page")
        ref = f"{fuente}" + (f", p. {int(pagina) + 1}" if pagina is not None else "")
        partes.append(f"[{i}] (Fuente: {ref})\n{d.page_content}")
    return "\n\n".join(partes)
