"""Agente LangChain con RAG + búsqueda web y memoria persistente."""
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_tavily import TavilySearch

import config
from db import get_checkpointer
from rag import buscar_documentos

SYSTEM_PROMPT = """Eres un asistente de estudio que responde en español, de forma clara y concisa.

Herramientas:
- buscar_documentos: úsala SIEMPRE que la pregunta trate sobre el contenido de los documentos cargados.
- busqueda_web: úsala solo para información actual o externa que no esté en los documentos (noticias, datos recientes).

Reglas:
- Cuando uses buscar_documentos, basa tu respuesta únicamente en los pasajes devueltos y cita la fuente al final de cada afirmación con el formato (Fuente: archivo, p. N).
- Si los pasajes no contienen la respuesta, dilo explícitamente; no inventes datos.
- Si usas la búsqueda web, indica las URLs de origen.
- No respondas sobre temas ajenos al estudio ni des asesoría médica, legal o financiera.
- Si la pregunta es un saludo o charla simple, responde directamente sin usar herramientas.
"""

_agent = None


def get_agent():
    global _agent
    if _agent is None:
        web = TavilySearch(max_results=3, name="busqueda_web",
                           description="Busca información actual en la web. Entrada: consulta de búsqueda.")
        # Gemini 3.x: Google recomienda no fijar temperature/top_p/top_k
        # timeout y pocos reintentos: si la API no responde, se muestra el error en vez de colgarse
        model = ChatGoogleGenerativeAI(model=config.get("GEMINI_MODEL"), timeout=120, max_retries=2)
        _agent = create_agent(
            model=model,
            tools=[buscar_documentos, web],
            system_prompt=SYSTEM_PROMPT,
            checkpointer=get_checkpointer(),
        )
    return _agent


def _text(content) -> str:
    """Gemini puede devolver la respuesta como lista de bloques; la unimos en texto."""
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)


def cfg(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def get_history(thread_id: str):
    """Devuelve [(rol, texto)] de la conversación guardada en el checkpointer."""
    state = get_agent().get_state(cfg(thread_id))
    msgs = (state.values or {}).get("messages", [])
    out = []
    turn_tools = []  # herramientas usadas desde el último mensaje del usuario
    for m in msgs:
        if m.type == "human":
            out.append(("user", _text(m.content), []))
            turn_tools = []
        elif m.type == "ai":
            calls = getattr(m, "tool_calls", None) or []
            for tc in calls:
                if tc["name"] not in turn_tools:
                    turn_tools.append(tc["name"])
            if not calls and m.content:
                txt = _text(m.content)
                if txt.strip():
                    out.append(("assistant", txt, list(turn_tools)))
    return out


def ask(thread_id: str, text: str):
    """Ejecuta el agente. Devuelve (respuesta, herramientas_usadas)."""
    result = get_agent().invoke({"messages": [{"role": "user", "content": text}]}, cfg(thread_id))
    msgs = result["messages"]
    # herramientas usadas en este turno (desde el último mensaje humano)
    last_human = max(i for i, m in enumerate(msgs) if m.type == "human")
    tools = []
    for m in msgs[last_human:]:
        if m.type == "ai":
            for tc in getattr(m, "tool_calls", []) or []:
                if tc["name"] not in tools:
                    tools.append(tc["name"])
    return _text(msgs[-1].content), tools
