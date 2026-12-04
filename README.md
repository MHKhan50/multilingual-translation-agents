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
5. Run tests: `python3 -m pytest -q`.

## Agent workflow
Translation draft → Independent Reviewer (lists concrete errors or replies "NO ISSUES") → Reviser (fixes only the
listed errors; skipped when there are none) → Register & Context → Grammar Coach → Language Tutor.
The app shows the first draft next to the final translation, so you can see what the review changed.

## Reliability
Model output is not certified translation. Review numbers, names, negation, dates and ambiguous phrases. For legal, medical, immigration, financial or safety-critical use, use a qualified human translator. Cultural notes are cautious suggestions, not universal rules.

## Evaluation: does the reviewer agent help? (v0.2, in progress)

Multi-agent translation tools often add a "reviewer" step, but it is rarely measured whether it improves the
translation or only rewrites it. v0.2 measures this for English ↔ Urdu with small local models.

- **Data:** FLORES+ devtest (openlanguagedata/flores_plus, CC BY-SA 4.0), 100 sentence pairs (the first 100 of one fixed
  shuffle), both directions. The sentences are downloaded locally and not redistributed here.
- **Design:** paired. Each sentence gets one first draft (temperature 0); the same draft is scored as it is
  (*direct*) and after review and revision (*reviewed*). Any difference comes from the review step alone.
- **Metrics:** corpus chrF++ (sacrebleu), the mean sentence-level chrF++ change with a 95% bootstrap interval,
  how often the reviewer flags a draft and how often the revision changes it, the share of sentences the revision
  made better or worse, whether every number in the source survives (Urdu digits normalised), and whether the output
  is in the right script.
- **Models:** `qwen2.5:7b` and `llama3.1:8b` through Ollama.

```bash
python3 -m pip install --user -r requirements-eval.txt
# accept the FLORES+ terms at https://huggingface.co/datasets/openlanguagedata/flores_plus, then:
python3 scripts/fetch_flores.py
python3 -m linguaflow.evaluation --models qwen2.5:7b llama3.1:8b --n 100
```

The run resumes where it stopped. On an 8 GB laptop one sentence takes about a minute (three model calls; Urdu
needs many tokens), so 100 sentences in both directions for two models is an overnight run. Outputs: `results/v0.2/summary.md` and `summary.csv` (committed) and
`runs.jsonl` with every draft, review and revision (kept locally, because it contains FLORES+ sentences).

## Status

Version 0.2.0 in development. The agent steps are shared by the app and the evaluation; tests run without a model. The FLORES+ evaluation above is set up and its results will be added here; until then, output quality has not been measured.
