# Soporte y Asistencia OptiABI (Streamlit + Supabase + pgvector)

MVP: chat con RAG sobre tu KB (CSV) y creacion de tickets.

## 0) Requisitos
- Cuenta en Supabase.
- Cuenta en OpenAI.
- (Opcional) Streamlit Community Cloud para desplegar.

## 1) Supabase
1. Crea proyecto en https://supabase.com/
2. En SQL Editor, pega y ejecuta `schema.sql`.
3. (Opcional para produccion) Aplica `rls.sql` cuando tengas auth por organizacion.

## 2) Credenciales
En Settings -> API copia:
- Project URL -> SUPABASE_URL
- service_role key -> SUPABASE_SERVICE_KEY (mantener secreta)

## 3) Local
```
pip install -r requirements.txt
mkdir -p .streamlit
copy .streamlit/secrets.toml.example .streamlit/secrets.toml  # edita con tus claves
streamlit run app.py
```

## 4) Streamlit Cloud
- Sube el proyecto a GitHub (sin secretos).
- Conecta el repo en https://share.streamlit.io/
- Pega los Secrets (OPENAI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY).

## 5) Probar
- En la app, sube `kb_template.csv` y pulsa "Ingerir a la KB".
- Haz una pregunta en el chat.
- Crea un ticket desde el expandible.

## 6) Siguientes pasos
- Autenticacion y RLS por organizacion.
- Macros y playbooks por modulo.
- KPIs (TMR, TME), exportaciones.
- Integrar WhatsApp/Email para entrada de tickets.