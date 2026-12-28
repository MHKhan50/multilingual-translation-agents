"""Command line: python -m linguaflow "Aap ki file kab tak ready hogi?" --from "Roman Urdu" --to English"""

import argparse
import sys

from .core import LANGUAGES, chat_available, checked_translation


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="linguaflow", description="Checked translation with a local model")
    ap.add_argument("text", help="text to translate, or - to read it from standard input")
    ap.add_argument("--from", dest="source", default="English", choices=LANGUAGES)
    ap.add_argument("--to", dest="target", default="Roman Urdu", choices=LANGUAGES)
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--review-model", default=None, help="a different model for review (optional)")
    a = ap.parse_args(argv)
    text = sys.stdin.read() if a.text == "-" else a.text
    if not chat_available():
        print("Ollama is not running. Start it and run: ollama pull " + a.model, file=sys.stderr)
        return 2
    translation, notes, _, _ = checked_translation(text, a.source, a.target, a.model, a.review_model)
    print(translation)
    for n in notes:
        print("  - " + n, file=sys.stderr)
    return 1 if any(n.startswith("CHECK BY A PERSON") for n in notes) else 0


if __name__ == "__main__":
    raise SystemExit(main())
