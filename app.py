
import os, json
import streamlit as st
import pandas as pd
from supabase import create_client, Client

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

st.set_page_config(page_title="Soporte & Asistencia - OptiABI", layout="wide")
st.title("Soporte y Asistencia - OptiABI")

# Secrets
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", None) or st.secrets.get("OPENAI_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL", None) or st.secrets.get("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", None) or st.secrets.get("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
    st.warning("Configura SUPABASE_URL y SUPABASE_SERVICE_KEY en los Secrets antes de continuar.")
    st.stop()

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

client = None
if OpenAI and OPENAI_API_KEY:
    client = OpenAI(api_key=OPENAI_API_KEY)

with st.sidebar:
    st.header("Base de conocimiento (KB)")
    st.markdown("Sube un CSV con columnas: title, content, tags (tags separadas por ;).")
    kb_file = st.file_uploader("Subir CSV KB", type=["csv"])
    ingest = st.button("Ingerir a la KB")
    st.caption("Tip: Empieza con kb_template.csv.")

    st.divider()
    st.header("Ajustes de busqueda")
    k = st.slider("N fragmentos (k)", 1, 10, 5)
    min_sim = st.slider("Similitud minima", 0.0, 1.0, 0.45, 0.05)

def ensure_openai():
    if not client:
        st.error("Configura OPENAI_API_KEY en Secrets para que el bot pueda redactar respuestas.")
        return False
    return True

def ingest_kb_from_csv(file):
    df = pd.read_csv(file)
    missing = [c for c in ["title", "content"] if c not in df.columns]
    if missing:
        st.error(f"Faltan columnas en el CSV: {missing}")
        return
    if not ensure_openai():
        return

    with st.spinner("Ingeriendo articulos y generando embeddings..."):
        for _, row in df.iterrows():
            title = str(row["title"]).strip()
            content = str(row["content"]).strip()
            tags = None
            if "tags" in df.columns and not pd.isna(row["tags"]):
                tags = [t.strip() for t in str(row["tags"]).split(";") if t.strip()]

            exists = supabase.table("kb_articles").select("id").eq("title", title).limit(1).execute().data
            if exists:
                article_id = exists[0]["id"]
            else:
                article = supabase.table("kb_articles").insert({"title": title, "tags": tags}).execute().data[0]
                article_id = article["id"]

            text = content[:10000]
            emb = client.embeddings.create(model="text-embedding-3-large", input=text).data[0].embedding
            supabase.table("kb_chunks").insert({
                "article_id": article_id,
                "content": text,
                "embedding": emb
            }).execute()

    st.success("KB ingerida correctamente.")

if ingest and kb_file is not None:
    ingest_kb_from_csv(kb_file)

def search_kb(query: str, match_count=5, min_similarity=0.45):
    if not ensure_openai():
        return []
    qemb = client.embeddings.create(model="text-embedding-3-large", input=query).data[0].embedding
    rows = supabase.rpc("match_kb_chunks", {
        "query_embedding": qemb,
        "match_count": match_count,
        "min_sim": min_similarity
    }).execute().data or []
    return rows

def format_matches(matches):
    ctx = []
    for m in matches:
        frag = m.get("content", "")[:800]
        aid = m.get("article_id", "")
        sim = round(m.get("similarity", 0), 3)
        ctx.append(f"[{aid} | sim={sim}] {frag}")
    return "\n\n".join(ctx)

SYSTEM = ("Eres un asistente de soporte de OptiABI. "
          "- Da pasos claros y numerados. "
          "- Cita siempre fragmentos del contexto como [article_id]. "
          "- Si falta informacion (modulo, version, pasos) pidela. "
          "- Si no hay evidencia en el contexto, dilo y sugiere crear un ticket.")

if "chat" not in st.session_state:
    st.session_state["chat"] = []

for m in st.session_state["chat"]:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

user_q = st.chat_input("Describe tu problema (modulo, version, error, pasos)")
if user_q:
    st.session_state["chat"].append({"role": "user", "content": user_q})
    with st.chat_message("user"):
        st.markdown(user_q)

    matches = search_kb(user_q, match_count=k, min_similarity=min_sim) if client else []
    context = format_matches(matches) if matches else "(sin resultados relevantes)"

    prompt = f"""{SYSTEM}

# CONTEXTO
{context}

# PREGUNTA
{user_q}

# INSTRUCCIONES
- Responde en espanol.
- Pasos concretos (1-2 lineas cada uno).
- Al final, sugiere crear ticket si el usuario no puede resolverlo.
"""
    with st.chat_message("assistant"):
        if not ensure_openai():
            st.info("Configura OpenAI para que el bot redacte las respuestas.")
        else:
            with st.spinner("Pensando..."):
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role":"system","content":SYSTEM},
                              {"role":"user","content":prompt}],
                    temperature=0.2
                )
                answer = resp.choices[0].message.content
            st.markdown(answer)
            st.session_state["chat"].append({"role":"assistant","content":answer})

    with st.expander("Crear ticket con esta conversacion"):
        priority = st.selectbox("Prioridad", ["low","normal","high","urgent"], index=1)
        module = st.text_input("Modulo (ventas, inventario, reportes...)")
        severity = st.selectbox("Severidad", ["S4","S3","S2","S1"], index=2)
        if st.button("Crear ticket"):
            t = supabase.table("tickets").insert({
                "priority": priority, "module": module, "severity": severity
            }).execute().data[0]
            for m in st.session_state["chat"]:
                supabase.table("ticket_messages").insert({
                    "ticket_id": t["id"], "sender": m["role"], "message": m["content"]
                }).execute()
            st.success(f"Ticket creado: {t['id']}")

st.divider()
st.caption("MVP: KB + Chat RAG + Tickets. Mejora: RLS por organizacion, macros/playbooks, KPIs y canal WhatsApp.")
