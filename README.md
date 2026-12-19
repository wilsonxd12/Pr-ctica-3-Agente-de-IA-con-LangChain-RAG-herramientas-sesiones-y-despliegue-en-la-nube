# Asistente RAG con LangChain

Agente conversacional con RAG sobre documentos propios, búsqueda web, memoria persistente por conversación y login por usuario.

## Arquitectura

```
Usuario ──► Streamlit (app.py) ──► Supabase Auth (registro / login)
                │
                ▼
         Agente LangChain (agent_core.py, create_agent)
          │            │                 │
          ▼            ▼                 ▼
   buscar_documentos  busqueda_web   PostgresSaver (checkpointer)
   (rag.py, pgvector)  (Tavily)       thread_id por conversación
          │                                   │
          └──────── Supabase Postgres ────────┘
              (vectores + checkpoints + tabla conversations)
```

- **Agente:** `create_agent` con system prompt propio (rol de asistente de estudio, límites: cita fuentes, no inventa, no da asesoría médica/legal/financiera).
- **RAG:** documentos de `./docs` (PDF/TXT/MD) → chunks → embeddings Gemini (`gemini-embedding-001`) → pgvector en Supabase. La tool `buscar_documentos` devuelve los pasajes con su fuente (archivo y página).
- **Herramienta externa:** Tavily (búsqueda web). El agente decide cuándo usarla.
- **Memoria y sesiones:** `PostgresSaver` con un `thread_id` por conversación. La tabla `conversations` asocia cada `thread_id` a un `user_id`, así cada usuario solo ve y abre sus propios hilos.
- **Usuarios:** Supabase Auth (email + contraseña).

## Decisiones de chunking

- `RecursiveCharacterTextSplitter`, **chunk_size = 1000 caracteres** (~200-250 palabras): suficiente para contener una idea completa sin diluir la similitud semántica del embedding.
- **chunk_overlap = 150 (15%)**: evita cortar definiciones o frases clave en el borde entre dos chunks.
- Separadores jerárquicos (`\n\n`, `\n`, `. `, ` `) para cortar preferentemente en párrafos y oraciones.
- Se guarda `source` y `page` en los metadatos para poder citar.

## Ejecutar en local

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # completa los valores
# coloque sus PDF/TXT en ./docs, igual yo dejé subidos unos pdfs de prueba que usé
python ingest.py            # una sola vez (o cuando cambien los documentos)
streamlit run app.py
```

## Variables de entorno (sin valores)

| Variable | Descripción |
|---|---|
| `GOOGLE_API_KEY` | Clave de Google AI Studio (Gemini: LLM y embeddings) |
| `GEMINI_MODEL` | Modelo de chat (por defecto `gemini-3.5-flash`) |
| `GEMINI_EMBEDDING_MODEL` | Modelo de embeddings (por defecto `gemini-embedding-001`) |
| `TAVILY_API_KEY` | Clave de Tavily para búsqueda web |
| `SUPABASE_URL` | URL del proyecto Supabase |
| `SUPABASE_ANON_KEY` | Clave `anon` pública de Supabase |
| `DATABASE_URL` | Cadena de conexión Postgres de Supabase |

## Configuración de Supabase

1. Crea un proyecto en supabase.com.
2. SQL Editor: `create extension if not exists vector;`
3. Authentication → Providers → Email: desactiva **Confirm email** (para que el usuario de prueba entre sin confirmar).
4. Project Settings → API: copia `URL` y `anon key`.
5. Project Settings → Database → Connection string: usa el *Session pooler* (puerto 5432) y pon tu contraseña.

## Despliegue (Streamlit Community Cloud)

1. Sube el repo a GitHub (sin `.env`).
2. share.streamlit.io → New app → selecciona el repo y `app.py`.
3. Advanced settings → Secrets: pega las variables en formato TOML (`GOOGLE_API_KEY = "..."`).
4. Deploy. Los documentos ya están en pgvector (ejecuta `python ingest.py` en local contra la misma base antes).

## Límites conocidos

- El LLM puede alucinar si los pasajes recuperados son parciales; el prompt exige citar y admitir cuando no hay respuesta.
- Latencia: cada turno con herramientas hace 2+ llamadas al LLM; la app gratuita puede tardar en "despertar".
- Costos y cuotas: se usa la capa gratuita de Gemini, que tiene límites de peticiones por minuto y por día (pueden aparecer errores 429 al cargar muchos documentos o con muchos usuarios simultáneos).
