# LinguaFlow: Multilingual Translation Agents

[![CI](https://github.com/MHKhan50/multilingual-translation-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/multilingual-translation-agents/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25134237.svg)](https://doi.org/10.5281/zenodo.25134237)

A local-first, multi-agent translation, communication and language-learning workspace.

**Main finding (real data):** English to Urdu loses numbers in most sentences that have them.

## Names, glossaries, tone, files and learning

```bash
python -m linguaflow "Dear Ayesha, your fee of £490 is due on 12/03/2027" --to "Roman Urdu" --names Ayesha --tone formal --back
python -m linguaflow - --file letter.docx --to Urdu --glossary terms.csv      # also .srt subtitles and .txt
```

| Part | What it does |
|---|---|
| Protected parts | names you give, emails, links, amounts, dates and reference numbers are replaced by markers the model copies, then put back; anything lost is flagged |
| Glossary | a CSV of your own terms, required in the translation and checked afterwards |
| Tone | formal, neutral or friendly register |
| Files | subtitles (timings kept), Word documents (styles and tables kept) and text files, translated piece by piece |
| Checks | back-translation with word and number overlap, missing sentences, and medical, legal, immigration or financial content sent to a person |
| Report | a quality table: numbers kept, script, and which translations a person must check |
| Learning | everyday phrases in English, Roman Urdu and Urdu, and common Quranic words with meanings, as a daily item or a short quiz |

## Easy start (no terminal needed)

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it, or clone it.
2. On a Mac, double-click **`start.command`** (the first time, right-click → Open, because it was downloaded).
   On Windows or Linux, run the same steps by hand: `pip install -r requirements.txt` then `streamlit run app.py`.
3. The page opens in your browser.

It uses a free local model through [Ollama](https://ollama.com): install it once and run `ollama pull qwen2.5:7b && ollama pull llama3.1:8b`. Nothing leaves your computer.

## Real-data study: do open MT models keep the numbers?

`mt_numbers_study/mt_numbers_study.py` translates English sentences that contain a number (OPUS-100 test sets, up
to 300 per language) with the open OPUS-MT Marian models (Tiedemann and Thottingal, 2020) into Urdu, Arabic,
Hindi, French and German on CPU, and checks the numbers with a digit-normalising check (any script mapped to 0-9,
separators removed). The human reference of each sentence is checked the same way. Every flagged output in a
random sample of up to 40 per language was then read by hand (labels in `mt_numbers_study/results/audit_*.csv`).

| Lang | Sentences | MT flagged | Reference flagged | Audited | Real errors among flags | Est. sentences with a real number error | MT output identical to reference |
|---|---|---|---|---|---|---|---|
| ar | 165 | 24% | 42% | 40 | 28% | **7%** | 7% |
| de | 300 | 8% | 51% | 25 | 44% | **4%** | 8% |
| fr | 300 | 9% | 28% | 27 | 11% | **1%** | 6% |
| hi | 65 | 14% | 22% | 9 | 89% | **12%** | 32% |
| ur | 42 | 64% | 67% | 27 | 96% | **62%** | 5% |

![Flag rates](mt_numbers_study/results/mt_numbers.png)
![Audit](mt_numbers_study/results/mt_audit.png)

Findings:

1. **English to Urdu loses numbers in most sentences that have them.** 96% of the audited Urdu flags are real errors
   (numbers dropped, 615 dolphins becoming 66, $50 million becoming a billion, a repeated "2,000" loop); about 62%
   of Urdu sentences with numbers come out with a wrong number set. French (1%) and German (4%) are far safer.
2. **The Arabic model invents paragraph numbers.** 9 of 40 audited Arabic flags are numbers like "1 -" or "16 -"
   added at the start of a sentence, a habit learned from UN documents in its training data.
3. **Most French and German flags are the check's fault, not the model's**: 24-hour times (2:05 pm -> 14:05),
   thousands separators and words for numbers. A production check needs time, separator and number-word handling.
4. **Part of the test data looks memorised.** 32% of Hindi outputs are word-for-word identical to the reference,
   including garbled references (a software string with a wrong "SOCKS4"). OPUS-100 test sentences overlap the
   models' training data, so scores on it flatter OPUS-MT.

Limits: one model family; up to 300 sentences per language (Urdu 42, Hindi 65 contain numbers); one annotator; small
audits for Hindi (9) and German (25). Kaggle CPU notebook: `notebooks/mt_numbers_cpu.ipynb`.

## Features
- Translation with explicit source/target language selection, including **Urdu and Roman Urdu** (Urdu in English
  letters, as customers in Pakistan write).
- **Checks in code on every translation** (0.3.0), from this repository's own studies below: every number in the
  source must appear in the translation (Urdu, Arabic and Hindi digits normalised); a missing number gets one
  targeted fix, and if it is still missing the result is marked "check by a person". The output script must match
  the target language.
- **No self-review by default**: our evaluation found that a small model reviewing its own draft did not help, so a
  review step runs only with a *different* review model (default in the app: llama3.1:8b reviewing qwen2.5:7b).
- Command line for messages: `python -m linguaflow "Aap ki file kab tak ready hogi?" --from "Roman Urdu" --to English`
  (exit code 1 when a person must check the result).
- Separate agents for register/cultural context, grammar improvement, language tutoring and independent quality review.
- Local Ollama inference; no cloud LLM API configured.
- Markdown report export.

## Setup
1. Install Python 3.11+ and [Ollama](https://ollama.com/).
2. Pull a model: `ollama pull qwen2.5:7b && ollama pull llama3.1:8b`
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
Translation draft → (optional) Independent Reviewer, a different model (lists concrete errors or replies "NO ISSUES")
→ Reviser (fixes only the listed errors) → number and script checks in code, with one targeted number fix →
Register & Context → Grammar Coach → Language Tutor.
The app shows the first draft next to the final translation, so you can see what the review changed.

## Reliability
Model output is not certified translation. Review numbers, names, negation, dates and ambiguous phrases. For legal, medical, immigration, financial or safety-critical use, use a qualified human translator. Cultural notes are cautious suggestions, not universal rules.

## Evaluation: does the reviewer agent help? (v0.2)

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

### Results (4 December 2026; [`results/v0.2/summary.md`](results/v0.2/summary.md))

| Model | Direction | chrF++ direct | chrF++ after review | Mean change per sentence [95% CI] | Drafts flagged | Revision better / worse |
|---|---|---|---|---|---|---|
| llama3.1:8b | English → Urdu | 36.6 | 36.7 | +0.06 [−0.96, +1.15] | 82% | 35% / 45% |
| llama3.1:8b | Urdu → English | 55.5 | 52.3 | **−3.24 [−5.27, −1.51]** | 71% | 22% / 45% |
| qwen2.5:7b | English → Urdu | 23.7 | 23.7 | −0.03 [−0.11, +0.04] | 4% | 1% / 3% |
| qwen2.5:7b | Urdu → English | 45.9 | 45.9 | +0.05 [−0.49, +0.79] | 22% | 7% / 14% |

100 sentences per direction. Numbers in the source survived equally often before and after review (80–100%, 20
sentences with numbers per direction), and 98–100% of outputs were in the right script.

What this shows:
1. **Self-review did not improve translation for either model in either direction.** In the one case with a clear
   effect it made translation worse: llama3.1:8b, Urdu → English, −3.2 chrF++, with revisions hurting twice as
   often as they helped.
2. **The two reviewers fail in opposite ways.** llama3.1:8b flags 71–82% of its own drafts and rewrites most of
   them without net gain; qwen2.5:7b almost never flags its own English → Urdu drafts (4%), although they are its
   weakest output (chrF++ 23.7 against 36.6 for llama3.1:8b).
3. A reviewer step that the same small model performs on its own work should therefore not be presented as a quality
   control. The app keeps the review visible, shows the first draft next to the final text, and says so.

Limitations: 100 sentences of one benchmark (FLORES+, Wikipedia-style text), two 7–8B models, one prompt per step,
chrF++ only (no human judgement).

Next: **external review** (`--cross`): each model's unchanged first drafts are reviewed by the *other* model and then
revised by the drafting model, to test whether a different reviewer helps where self-review does not:
```bash
python3 -m linguaflow.evaluation --models qwen2.5:7b llama3.1:8b --n 100 --cross
```

## Limitations

- **Real-data study:** One model family; up to 300 sentences per language (Urdu 42, Hindi 65 contain numbers); one annotator; small audits for Hindi (9) and German (25).

## Roadmap

An external-review run (a different model reviewing the draft) is next.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
make run       # open the app at http://localhost:8501
make docker    # build and run the container
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

### Command line

```bash
pip install -e .
linguaflow --help
```

`linguaflow` is installed as a command; the page (`app.py` or `start.command`) works as before.


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`linguaflow-mcp` (or `python -m linguaflow.mcp_server`) starts linguaflow as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"linguaflow": {"command": "linguaflow-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
