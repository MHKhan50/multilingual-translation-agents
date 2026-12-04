# LinguaFlow: Multilingual Translation Agents

A local-first, multi-agent translation, communication and language-learning workspace.

## Features
- Translation with explicit source/target language selection (including Urdu).
- Separate agents for register/cultural context, grammar improvement, language tutoring and independent quality review.
- Local Ollama inference; no cloud LLM API configured.
- Markdown report export.

## Setup
1. Install Python 3.11+ and [Ollama](https://ollama.com/).
2. Pull a model: `ollama pull qwen2.5:7b`
3. Install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
4. Start Ollama and run `streamlit run app.py`.
5. Run tests: `pytest -q`.

## Agent workflow
Translation → Register & Context → Grammar Coach → Language Tutor → Independent Quality Reviewer.

## Reliability
Model output is not certified translation. Review numbers, names, negation, dates and ambiguous phrases. For legal, medical, immigration, financial or safety-critical use, use a qualified human translator. Cultural notes are cautious suggestions, not universal rules.

## Status

Version 0.1.0, prototype. Tests pass without a running model; translation needs a local Ollama model. Output quality has not been formally evaluated.
