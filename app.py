import streamlit as st

from linguaflow.core import LANGUAGES, chat_available, run_pipeline

st.set_page_config(page_title="LinguaFlow AI", page_icon="🌍", layout="wide")
st.title("🌍 LinguaFlow AI")
st.caption("A multi-agent language workspace for translation, tone, learning and quality checks.")
with st.sidebar:
    model = st.text_input("Ollama model", "qwen2.5:7b")
    review_model = st.text_input("Review model (a different one, or empty)", "llama3.1:8b")
    st.write("Ollama:", "Connected" if chat_available() else "Not detected")
    st.caption("Local-first: text is sent to your local Ollama server.")
c1, c2 = st.columns(2)
with c1:
    source_lang = st.selectbox("Source language", ["Auto-detect"] + LANGUAGES, index=0)
with c2:
    target_lang = st.selectbox("Target language", LANGUAGES, index=1)
text = st.text_area(
    "Text to translate or improve", height=220, placeholder="Enter a sentence, email, document excerpt or dialogue…"
)
goal = st.selectbox(
    "Communication goal",
    [
        "Natural everyday communication",
        "Professional / workplace",
        "Academic",
        "Travel",
        "Healthcare communication",
        "Customer support",
    ],
)
level = st.selectbox("Learning level", ["Beginner", "Intermediate", "Advanced"])
if st.button("Run language agents", type="primary"):
    if not text.strip():
        st.error("Enter some text first.")
        st.stop()
    with st.spinner("Translation, context, grammar, tutoring and review agents are working…"):
        result = run_pipeline(text, source_lang, target_lang, goal, level, model, review_model.strip() or None)
    for title, body in result.items():
        with st.expander(title, expanded=True):
            st.markdown(body)
    st.download_button(
        "Download language report (.md)", "\n\n".join(f"# {k}\n{v}" for k, v in result.items()), "linguaflow_report.md"
    )
st.divider()
st.caption(
    "For legal, medical, immigration or other high-stakes communication, have a qualified human translator review the result."
)
