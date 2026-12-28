# Changelog

## 0.3.0
- Roman Urdu as a language (Urdu in English letters), in the app and on the command line (`python -m linguaflow`).
- Checks in code on every translation, following this repository's own studies: every number in the source must
  be in the translation (any digit script), with one targeted fix and a "check by a person" flag if it still fails;
  the output script must match the target language.
- Self-review is off by default (it did not help in the v0.2 evaluation); a review step runs only with a different
  review model. The evaluation code and its results are unchanged.

## 0.2.0 (in development)
- Agent steps (`translate`, `review`, `revise`) are separate functions shared by the app and the evaluation.
- The reviewer replies "NO ISSUES" or lists concrete errors; the reviser runs only when errors are listed.
- The app shows the first draft next to the final translation.
- Paired FLORES+ English ↔ Urdu evaluation of the review step (`linguaflow.evaluation`, `scripts/fetch_flores.py`).

## 0.1.0
- Streamlit app with translation, context, grammar, tutoring and review agents on a local Ollama model.
