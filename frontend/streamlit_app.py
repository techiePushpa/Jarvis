"""
Minimal Jarvis front-end. Run with:
    streamlit run frontend/streamlit_app.py
Expects the FastAPI backend running at BACKEND_URL.
"""
import uuid
import requests
import streamlit as st

BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="Jarvis", page_icon="🤖", layout="centered")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_confirmation" not in st.session_state:
    st.session_state.pending_confirmation = None

st.title("🤖 Jarvis")

try:
    health = requests.get(f"{BACKEND_URL}/health", timeout=3).json()
    st.caption(f"Model: `{health['model']}` via `{health['provider']}`")
except Exception:
    st.error("Backend unreachable. Start it with: `uvicorn app.main:app --reload`")

with st.sidebar:
    st.header("Documents")
    uploaded = st.file_uploader("Upload a PDF / DOCX / TXT / MD to enable Q&A over it")
    if uploaded is not None:
        files = {"file": (uploaded.name, uploaded.getvalue())}
        resp = requests.post(f"{BACKEND_URL}/documents/upload", files=files)
        if resp.ok:
            st.success(f"Ingested {resp.json()['ingested_chunks']} chunks from {uploaded.name}")
        else:
            st.error(resp.json().get("detail", "Upload failed"))

    st.header("Session")
    if st.button("New conversation"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

if st.session_state.pending_confirmation:
    pc = st.session_state.pending_confirmation
    st.warning(pc["message"])
    col1, col2 = st.columns(2)
    if col1.button("✅ Confirm and run"):
        resp = requests.post(
            f"{BACKEND_URL}/chat/confirm",
            json={
                "session_id": st.session_state.session_id,
                "tool_name": pc["tool_name"],
                "arguments": pc["arguments"],
                "approve": True,
            },
        ).json()
        st.session_state.messages.append({"role": "assistant", "content": resp["reply"]})
        st.session_state.pending_confirmation = None
        st.rerun()
    if col2.button("❌ Cancel"):
        resp = requests.post(
            f"{BACKEND_URL}/chat/confirm",
            json={
                "session_id": st.session_state.session_id,
                "tool_name": pc["tool_name"],
                "arguments": pc["arguments"],
                "approve": False,
            },
        ).json()
        st.session_state.messages.append({"role": "assistant", "content": resp["reply"]})
        st.session_state.pending_confirmation = None
        st.rerun()

prompt = st.chat_input("Ask Jarvis anything...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.spinner("Thinking..."):
        try:
            resp = requests.post(
                f"{BACKEND_URL}/chat",
                json={"session_id": st.session_state.session_id, "message": prompt},
                timeout=120,
            ).json()
        except Exception as e:
            resp = {"reply": f"Error contacting backend: {e}", "needs_confirmation": False}

    with st.chat_message("assistant"):
        st.write(resp["reply"])
    st.session_state.messages.append({"role": "assistant", "content": resp["reply"]})

    if resp.get("needs_confirmation"):
        st.session_state.pending_confirmation = resp["pending_confirmation"]
        st.rerun()
