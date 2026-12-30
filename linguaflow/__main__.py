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
    ap.add_argument("--names", default="", help="comma-separated names to keep unchanged")
    ap.add_argument("--glossary", help="CSV file: source term,target term")
    ap.add_argument("--tone", default="neutral", choices=["formal", "neutral", "friendly"])
    ap.add_argument("--file", help="translate a .srt, .docx or .txt file instead of TEXT (pass - as TEXT)")
    ap.add_argument("--out", help="where to write the translated file")
    ap.add_argument("--back", action="store_true", help="also translate back and compare")
    a = ap.parse_args(argv)
    text = sys.stdin.read() if a.text == "-" and not a.file else a.text
    if not chat_available():
        print("Ollama is not running. Start it and run: ollama pull " + a.model, file=sys.stderr)
        return 2
    if a.names or a.glossary or a.tone != "neutral" or a.file or a.back:
        return _tools(a, text)
    translation, notes, _, _ = checked_translation(text, a.source, a.target, a.model, a.review_model)
    print(translation)
    for n in notes:
        print("  - " + n, file=sys.stderr)
    return 1 if any(n.startswith("CHECK BY A PERSON") for n in notes) else 0


def _tools(a, text) -> int:
    import csv
    from pathlib import Path

    from . import tools

    glossary = {}
    if a.glossary:
        with open(a.glossary, encoding="utf-8") as f:
            glossary = {r[0].strip(): r[1].strip() for r in csv.reader(f) if len(r) >= 2}
    names = [n.strip() for n in a.names.split(",") if n.strip()]
    flagged = []

    def one(s: str) -> str:
        r = tools.translate_protected(s, a.source, a.target, a.model, names, glossary, a.tone)
        flagged.extend(n for n in r.notes if n.startswith("CHECK BY A PERSON"))
        return r.text

    if a.file:
        src = Path(a.file)
        out = Path(a.out or src.with_name(src.stem + "_" + a.target.split()[0].lower() + src.suffix))
        if src.suffix.lower() == ".srt":
            out.write_text(tools.translate_srt(src.read_text(encoding="utf-8"), one), encoding="utf-8")
        elif src.suffix.lower() == ".docx":
            tools.translate_docx(src, out, one)
        else:
            out.write_text(tools.translate_text_file(src.read_text(encoding="utf-8"), one), encoding="utf-8")
        print(f"written to {out}")
    else:
        translated = one(text)
        print(translated)
        if a.back:
            bt = tools.back_translation(text, translated, a.source, a.target, a.model)
            print(f"  back: {bt['back_translation']} (overlap {bt['word_overlap']})", file=sys.stderr)
    for n in dict.fromkeys(flagged):
        print("  - " + n, file=sys.stderr)
    return 1 if flagged else 0


if __name__ == "__main__":
    raise SystemExit(main())
