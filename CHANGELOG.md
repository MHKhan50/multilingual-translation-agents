# Changelog

## 0.2.0 (in development)
- Agent steps (`translate`, `review`, `revise`) are separate functions shared by the app and the evaluation.
- The reviewer replies "NO ISSUES" or lists concrete errors; the reviser runs only when errors are listed.
- The app shows the first draft next to the final translation.
- Paired FLORES+ English ↔ Urdu evaluation of the review step (`linguaflow.evaluation`, `scripts/fetch_flores.py`).

## 0.1.0
- Streamlit app with translation, context, grammar, tutoring and review agents on a local Ollama model.
