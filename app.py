"""Chat web con login (Supabase Auth), conversaciones por usuario y agente RAG."""
import html

import streamlit as st
from supabase import create_client

import config
import db
import agent_core

st.set_page_config(
    page_title="Asistente IA · RAG",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

TOOL_LABELS = {
    "buscar_documentos": "📚 Base de conocimiento",
    "busqueda_web": "🌐 Búsqueda web",
}

SUGGESTIONS = [
    "¿Qué problema resuelve RAG según el paper original?",
    "¿Qué es la deuda técnica en sistemas de machine learning?",
    "¿Cuáles son las funciones principales del NIST AI RMF?",
]

LIGHT = {
    "--bg": "#F8FAFC", "--card": "#FFFFFF", "--text": "#0F172A", "--muted": "#64748B",
    "--border": "#E2E8F0", "--input": "#FFFFFF", "--chip": "#F1F5F9", "--chip-text": "#334155",
    "--badge": "#EEF2FF", "--badge-text": "#4338CA", "--badge-border": "#E0E7FF",
    "--shadow": "rgba(15,23,42,.06)", "--link": "#4F46E5",
}
DARK = {
    "--bg": "#0B1220", "--card": "#111B2E", "--text": "#E5E7EB", "--muted": "#94A3B8",
    "--border": "#26344D", "--input": "#0F1A2D", "--chip": "#1A2740", "--chip-text": "#CBD5E1",
    "--badge": "#1E1B4B", "--badge-text": "#A5B4FC", "--badge-border": "#312E81",
    "--shadow": "rgba(0,0,0,.35)", "--link": "#A5B4FC",
}

STATIC_CSS = """
#MainMenu, footer {visibility: hidden;}
header[data-testid="stHeader"] {background: transparent;}
.stApp, [data-testid="stAppViewContainer"] {background: var(--bg) !important;}
.block-container {padding-top: 2.2rem; padding-bottom: 5rem; max-width: 980px;}

/* Texto nativo de Streamlit en el area principal */
[data-testid="stMain"] [data-testid="stMarkdownContainer"] :is(p, li, h1, h2, h3, h4, strong, em) {
        color: var(--text) !important;}
[data-testid="stMain"] button[data-baseweb="tab"] p {color: var(--muted) !important;}
[data-testid="stMain"] button[data-baseweb="tab"][aria-selected="true"] p {color: var(--text) !important;}
[data-testid="stSpinner"] * {color: var(--muted) !important;}

/* Campos de texto */
[data-testid="stMain"] [data-baseweb="input"],
[data-testid="stMain"] [data-baseweb="input"] > div,
[data-testid="stMain"] [data-baseweb="base-input"],
[data-testid="stMain"] [data-testid="stTextInputRootElement"],
[data-testid="stMain"] [data-testid="stTextInputRootElement"] > div {
        background: var(--input) !important; background-color: var(--input) !important;
        border-color: var(--border) !important;}
[data-testid="stMain"] [data-testid="stTextInputRootElement"] {
        border: 1px solid var(--border) !important; border-radius: 10px !important;}
[data-testid="stMain"] input {color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important; caret-color: var(--text);
        background: transparent !important;}
[data-testid="stMain"] input::placeholder {color: var(--muted) !important;
        -webkit-text-fill-color: var(--muted) !important; opacity: .8;}
[data-testid="stMain"] input:-webkit-autofill,
[data-testid="stMain"] input:-webkit-autofill:hover,
[data-testid="stMain"] input:-webkit-autofill:focus {
        -webkit-text-fill-color: var(--text) !important;
        -webkit-box-shadow: 0 0 0 1000px var(--input) inset !important;
        box-shadow: 0 0 0 1000px var(--input) inset !important;
        caret-color: var(--text);}
[data-testid="stMain"] [data-testid="stTextInputRootElement"] button svg {
        color: var(--muted) !important; fill: currentColor !important;}
[data-testid="InputInstructions"], [data-testid="InputInstructions"] * {color: var(--muted) !important;}
[data-testid="stChatInput"],
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] [data-baseweb="textarea"],
[data-testid="stChatInput"] [data-baseweb="base-input"],
[data-testid="stChatInput"] [data-baseweb="textarea"] > div {
        background: var(--input) !important; background-color: var(--input) !important;
        border-color: var(--border) !important;}
[data-testid="stChatInput"] {border: 1px solid var(--border) !important; border-radius: 14px !important;}
[data-testid="stChatInput"] textarea {color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important; caret-color: var(--text);
        background: transparent !important;}
[data-testid="stChatInput"] textarea::placeholder {color: var(--muted) !important;
        -webkit-text-fill-color: var(--muted) !important; opacity: .85;}
[data-testid="stChatInputSubmitButton"] {background: transparent !important; color: var(--muted) !important;}
[data-testid="stChatInputSubmitButton"] svg {fill: currentColor !important;}
[data-testid="stBottom"], [data-testid="stBottom"] > div {background: var(--bg) !important;}

/* Marca */
.brand {display: flex; align-items: center; gap: .7rem; font-weight: 700;
        font-size: 1.2rem; letter-spacing: -.01em; color: var(--text);}
.brand .logo {width: 38px; height: 38px; border-radius: 11px; color: #fff;
        background: linear-gradient(135deg, #4F46E5, #7C3AED);
        display: flex; align-items: center; justify-content: center; font-size: 1.2rem;
        box-shadow: 0 6px 16px rgba(79, 70, 229, .35);}

/* Login */
.hero {text-align: center; margin: 1.2rem 0 1.6rem 0;}
.hero .hero-title {font-size: 2.1rem; line-height: 1.15; margin: .9rem 0 .6rem 0;
        letter-spacing: -.02em; font-weight: 800; color: var(--text);}
.hero .lead {color: var(--muted); font-size: 1.02rem; margin: 0 auto; max-width: 440px;}
.badges {display: flex; flex-wrap: wrap; gap: .45rem; justify-content: center; margin-top: 1rem;}
.badge {background: var(--badge); color: var(--badge-text); border: 1px solid var(--badge-border);
        padding: .22rem .7rem; border-radius: 999px; font-size: .78rem; font-weight: 600;}
[data-testid="stForm"] {border: 1px solid var(--border); border-radius: 16px; background: var(--card);
        padding: 1.4rem 1.4rem .8rem 1.4rem; box-shadow: 0 8px 30px var(--shadow);}
.legal {text-align: center; color: var(--muted); font-size: .78rem; margin-top: 1.2rem;}

/* Botones */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
        border-radius: 10px; font-weight: 600; transition: all .15s ease;}
[data-testid="stFormSubmitButton"] > button {width: 100%;}
[data-testid="stFormSubmitButton"] button p {color: #fff !important;}
[data-testid="stMain"] .stButton > button {background: var(--card); border: 1px solid var(--border);}
[data-testid="stMain"] .stButton > button p {color: var(--text) !important;}
[data-testid="stMain"] .stButton > button:hover {border-color: #6366F1;}

/* Barra lateral (siempre oscura) */
[data-testid="stSidebar"] {background: #0F172A;}
[data-testid="stSidebar"] * {color: #E2E8F0 !important;}
[data-testid="stSidebar"] .brand {color: #fff !important;}
[data-testid="stSidebar"] .stButton > button {
        background: #1E293B; border: 1px solid #334155;
        justify-content: flex-start; text-align: left; font-weight: 500;}
[data-testid="stSidebar"] .stButton > button:hover {border-color: #6366F1;}
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
        background: #4F46E5; border: none; justify-content: center; font-weight: 600;}
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover,
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"]:hover {background: #4338CA;}
.side-label {font-size: .7rem; letter-spacing: .12em; color: #64748B !important;
        font-weight: 700; margin: 1.2rem 0 .4rem 0;}
.user-pill {display: flex; align-items: center; gap: .6rem; background: #1E293B;
        border: 1px solid #334155; border-radius: 12px; padding: .55rem .7rem; margin-top: 1rem;}
.user-pill .avatar {width: 30px; height: 30px; border-radius: 50%; background: #4F46E5;
        color: #fff !important; display: flex; align-items: center; justify-content: center;
        font-weight: 700; font-size: .85rem; flex-shrink: 0;}
.user-pill .mail {font-size: .8rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}

/* Chat: texto de los mensajes */
[data-testid="stChatMessage"], [data-testid="stChatMessage"] * {color: var(--text) !important;}
[data-testid="stChatMessage"] a {color: var(--link) !important; text-decoration: underline;}
[data-testid="stChatMessage"] code {background: var(--chip) !important; color: var(--text) !important;
        border-radius: 6px; padding: .1rem .35rem;}
[data-testid="stChatMessage"] pre {background: var(--chip) !important; border: 1px solid var(--border);
        border-radius: 10px;}
[data-testid="stChatMessage"] table, [data-testid="stChatMessage"] th, [data-testid="stChatMessage"] td {
        border-color: var(--border) !important;}
[data-testid="stChatMessage"] [data-testid="stAlert"] * {color: inherit !important;}
/* Chat */
.page-title {font-size: 1.6rem; font-weight: 700; letter-spacing: -.02em; color: var(--text);}
.page-sub {color: var(--muted); margin: .2rem 0 1.2rem 0;}
[data-testid="stChatMessage"] {background: var(--card); border: 1px solid var(--border);
        border-radius: 14px; padding: 1rem 1.1rem; margin-bottom: .7rem;
        box-shadow: 0 1px 2px var(--shadow);}
.chips {margin-top: .5rem; display: flex; gap: .4rem; flex-wrap: wrap;}
.chip {background: var(--chip); color: var(--chip-text); border: 1px solid var(--border);
        padding: .15rem .65rem; border-radius: 999px; font-size: .75rem; font-weight: 600;}
.empty {border: 1px dashed var(--border); border-radius: 16px; padding: 1.6rem;
        background: var(--card); text-align: center; margin: .5rem 0 1rem 0;}
.empty .empty-title {font-size: 1.15rem; font-weight: 700; color: var(--text); margin-bottom: .3rem;}
.empty .sub {color: var(--muted);}
"""


def build_css(dark: bool) -> str:
    palette = DARK if dark else LIGHT
    root = ":root{" + ";".join(f"{k}:{v}" for k, v in palette.items()) + "}"
    return "<style>" + root + STATIC_CSS + "</style>"


@st.cache_resource
def supabase_client():
    return create_client(config.get("SUPABASE_URL"), config.get("SUPABASE_ANON_KEY"))


def brand_html():
    return '<div class="brand"><div class="logo">🧠</div><div>Asistente IA</div></div>'


def friendly_auth_error(e: Exception, signup: bool) -> str:
    msg = str(e)
    low = msg.lower()
    if "email not confirmed" in low:
        return "Debes confirmar tu correo antes de iniciar sesión."
    if "invalid login credentials" in low:
        return "Correo o contraseña incorrectos."
    if "already registered" in low or "database error saving new user" in low:
        return "Ese correo ya está registrado. Inicia sesión en la otra pestaña."
    if "password" in low and "6" in low:
        return "La contraseña debe tener al menos 6 caracteres."
    return ("No se pudo registrar: " if signup else "No se pudo iniciar sesión: ") + msg


def tool_chips(tools):
    if not tools:
        return
    chips = "".join(f'<span class="chip">{TOOL_LABELS.get(t, html.escape(t))}</span>' for t in tools)
    st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)


def auth_screen():
    _, col, _ = st.columns([1, 1.7, 1])
    with col:
        st.toggle("🌙 Modo oscuro", key="dark")
        st.markdown(
            """
            <div class="hero">
              <div style="display:flex;justify-content:center;">""" + brand_html() + """</div>
              <div class="hero-title">Tu asistente de conocimiento, con fuentes verificables</div>
              <div class="lead">Consulta documentos especializados en inteligencia artificial e
              ingeniería de software y recibe respuestas con citas.</div>
              <div class="badges">
                <span class="badge">RAG con pgvector</span>
                <span class="badge">Búsqueda web</span>
                <span class="badge">Memoria por conversación</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        tab_in, tab_up = st.tabs(["Iniciar sesión", "Crear cuenta"])
        sb = supabase_client()
        with tab_in:
            with st.form("login"):
                email = st.text_input("Correo electrónico", placeholder="nombre@empresa.com")
                password = st.text_input("Contraseña", type="password")
                if st.form_submit_button("Entrar", type="primary"):
                    try:
                        res = sb.auth.sign_in_with_password({"email": email, "password": password})
                        st.session_state.user = {"id": res.user.id, "email": res.user.email}
                        st.rerun()
                    except Exception as e:
                        st.error(friendly_auth_error(e, signup=False))
        with tab_up:
            with st.form("signup"):
                email = st.text_input("Correo electrónico", key="su_email", placeholder="nombre@empresa.com")
                password = st.text_input("Contraseña (mínimo 6 caracteres)", type="password", key="su_pw")
                if st.form_submit_button("Crear cuenta", type="primary"):
                    try:
                        res = sb.auth.sign_up({"email": email, "password": password})
                        if res.session:
                            st.session_state.user = {"id": res.user.id, "email": res.user.email}
                            st.rerun()
                        else:
                            st.success("Cuenta creada. Revisa tu correo para confirmarla e inicia sesión.")
                    except Exception as e:
                        st.error(friendly_auth_error(e, signup=True))
        st.markdown('<div class="legal">Tus conversaciones son privadas: cada usuario ve solo las suyas.</div>',
                    unsafe_allow_html=True)


def chat_screen():
    user = st.session_state.user
    db.get_checkpointer()  # asegura tablas

    with st.sidebar:
        st.markdown(brand_html(), unsafe_allow_html=True)
        st.write("")
        if st.button("＋  Nueva conversación", type="primary", use_container_width=True):
            st.session_state.thread_id = db.create_conversation(user["id"])
            st.rerun()
        st.markdown('<div class="side-label">CONVERSACIONES</div>', unsafe_allow_html=True)
        for c in db.list_conversations(user["id"]):
            active = c["thread_id"] == st.session_state.get("thread_id")
            title = c["title"] if len(c["title"]) <= 30 else c["title"][:29] + "…"
            label = ("●  " if active else "💬  ") + title
            if st.button(label, key=c["thread_id"], use_container_width=True):
                st.session_state.thread_id = c["thread_id"]
                st.rerun()
        st.markdown('<div class="side-label">APARIENCIA</div>', unsafe_allow_html=True)
        st.toggle("🌙 Modo oscuro", key="dark")
        initial = html.escape(user["email"][:1].upper())
        st.markdown(
            f'<div class="user-pill"><div class="avatar">{initial}</div>'
            f'<div class="mail">{html.escape(user["email"])}</div></div>',
            unsafe_allow_html=True,
        )
        st.write("")
        if st.button("Cerrar sesión", use_container_width=True):
            try:
                supabase_client().auth.sign_out()
            except Exception:
                pass
            dark = st.session_state.get("dark", False)
            st.session_state.clear()
            st.session_state["dark"] = dark
            st.rerun()

    if "thread_id" not in st.session_state:
        convs = db.list_conversations(user["id"])
        st.session_state.thread_id = convs[0]["thread_id"] if convs else db.create_conversation(user["id"])

    thread_id = st.session_state.thread_id
    # seguridad: un usuario solo puede abrir sus propios hilos
    if not db.owns_conversation(user["id"], thread_id):
        st.error("No tienes acceso a esta conversación.")
        st.session_state.pop("thread_id")
        st.stop()

    st.markdown(
        '<div class="page-title">Asistente de IA e Ingeniería de Software</div>'
        '<div class="page-sub">Responde con citas de tus documentos y consulta la web '
        'cuando necesita información actual.</div>',
        unsafe_allow_html=True,
    )

    history = agent_core.get_history(thread_id)
    for role, text, tools in history:
        with st.chat_message(role, avatar="🧑‍💻" if role == "user" else "🤖"):
            st.markdown(text)
            tool_chips(tools)

    if not history:
        st.markdown(
            '<div class="empty"><div class="empty-title">¿En qué te puedo ayudar hoy?</div>'
            '<div class="sub">Haz una pregunta sobre los documentos o elige una sugerencia.</div></div>',
            unsafe_allow_html=True,
        )
        cols = st.columns(len(SUGGESTIONS))
        for i, (col, s) in enumerate(zip(cols, SUGGESTIONS)):
            if col.button(s, key=f"sug_{i}", use_container_width=True):
                st.session_state.pending = s
                st.rerun()

    typed = st.chat_input("Escribe tu pregunta...")
    prompt = typed or st.session_state.pop("pending", None)
    if prompt:
        with st.chat_message("user", avatar="🧑‍💻"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🤖"):
            failed = False
            with st.spinner("Consultando fuentes..."):
                try:
                    answer, tools = agent_core.ask(thread_id, prompt)
                except Exception as e:
                    failed = True
                    if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                        answer = ("Se alcanzó el límite de uso gratuito del modelo. "
                                  "Espera un minuto e inténtalo de nuevo.")
                    else:
                        answer = f"Ocurrió un error: {e}"
                    tools = []
            if failed:
                st.error(answer)
            else:
                st.markdown(answer)
            tool_chips(tools)
        if not history:
            db.set_title(thread_id, prompt)
            st.rerun()  # refresca los títulos de la barra lateral


st.markdown(build_css(bool(st.session_state.get("dark", False))), unsafe_allow_html=True)
if "user" not in st.session_state:
    auth_screen()
else:
    chat_screen()
