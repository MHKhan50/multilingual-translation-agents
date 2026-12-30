"""Translation tools around the checked translator: protecting names, dates and amounts, a glossary, tone,
files (subtitles, Word, text) translated piece by piece with their layout kept, back-translation, checks for
missing parts and sensitive content, a quality report, and small learning aids (phrases and Quranic words).

Every function that needs a model takes `ask_fn`, so it runs with Ollama or any other client.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from .checks import missing_numbers, numbers, script_problem
from .core import ask, checked_translation, clean_output

EXTRA_LANGUAGES = {
    "Punjabi (Shahmukhi)": "arabic",
    "Pashto": "arabic",
    "Sindhi": "arabic",
    "Persian": "arabic",
    "Saraiki": "arabic",
    "Azerbaijani": "latin",
    "Kazakh": "cyrillic",
    "Uzbek": "latin",
}

# --------------------------------------------------------------------------- protecting what must not change

PROTECT = [
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("url", re.compile(r"https?://\S+")),
    (
        "money",
        re.compile(r"(?:£|\$|€|Rs\.?|PKR)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?(?:PKR|GBP|USD|rupees)", re.I),
    ),
    (
        "date",
        re.compile(
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|"
            r"Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}\b"
        ),
    ),
    ("ref", re.compile(r"\b[A-Z]{1,4}-?\d{3,}\b")),
]


def protect(text: str, names: List[str] = ()) -> Tuple[str, Dict[str, str]]:
    """Swap emails, links, amounts, dates, reference numbers and given names for markers ⟦1⟧, ⟦2⟧ ... that a model
    copies unchanged; `restore` puts the originals back."""
    table: Dict[str, str] = {}

    def keep(m):
        key = f"⟦{len(table) + 1}⟧"
        table[key] = m.group(0)
        return key

    for n in sorted([x for x in names if x], key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(n)}\b", keep, text)
    for _, rx in PROTECT:
        text = rx.sub(keep, text)
    return text, table


def restore(text: str, table: Dict[str, str]) -> Tuple[str, List[str]]:
    """Originals back in; returns the text and any markers the model lost."""
    lost = [k for k in table if k not in text]
    for k, v in table.items():
        text = text.replace(k, v)
    return text, [table[k] for k in lost]


def glossary_prompt(glossary: Dict[str, str]) -> str:
    if not glossary:
        return ""
    pairs = "; ".join(f"'{s}' -> '{t}'" for s, t in glossary.items())
    return f" Always translate these terms exactly as given: {pairs}."


def glossary_misses(source: str, translation: str, glossary: Dict[str, str]) -> List[str]:
    return [
        f"{s} -> {t}"
        for s, t in glossary.items()
        if re.search(rf"\b{re.escape(s)}\b", source, re.I) and t.lower() not in translation.lower()
    ]


TONE = {
    "formal": " Use a formal, respectful register (for example 'Aap' and polite verb forms in Urdu).",
    "neutral": "",
    "friendly": " Use a warm, friendly register, as in a message to a customer you know.",
}


@dataclass
class Result:
    text: str
    notes: List[str]


def translate_protected(
    text: str,
    source: str,
    target: str,
    model: str = "qwen2.5:7b",
    names: List[str] = (),
    glossary: Optional[Dict[str, str]] = None,
    tone: str = "neutral",
    ask_fn=ask,
) -> Result:
    """The checked translation with protected parts, a glossary and a tone; every problem goes in the notes."""
    glossary = glossary or {}
    safe, table = protect(text, list(names))
    extra = glossary_prompt(glossary) + TONE.get(tone, "") + " Copy every marker like ⟦1⟧ exactly."

    def ask_with(m, system, user, **kw):
        return ask_fn(m, system + extra, user, **kw)

    out, notes, _, _ = checked_translation(safe, source, target, model, None, ask_with)
    out, lost = restore(out, table)
    if lost:
        notes.append("CHECK BY A PERSON: lost in translation: " + ", ".join(lost))
    miss = glossary_misses(text, out, glossary)
    if miss:
        notes.append("CHECK BY A PERSON: glossary terms not used: " + "; ".join(miss))
    notes += [f"CHECK BY A PERSON: {x}" for x in completeness(text, out)]
    s = sensitive(text)
    if s:
        notes.append(f"CHECK BY A PERSON: {s} content; a qualified person should review before it is used.")
    return Result(out, notes)


# --------------------------------------------------------------------------- checks


def completeness(source: str, translation: str) -> List[str]:
    """Signs that part of the text was dropped: far fewer sentences or a much shorter translation."""

    def sents(t):
        return len([s for s in re.split(r"[.!?۔؟]+", t) if s.strip()])

    out = []
    s, t = sents(source), sents(translation)
    if s >= 3 and t < 0.6 * s:
        out.append(f"the translation has {t} sentences, the source {s}")
    if len(source) > 80 and len(translation) < 0.45 * len(source):
        out.append("the translation is much shorter than the source")
    return out


SENSITIVE = [
    ("medical", r"\b(diagnos|dose|mg\b|prescription|surgery|symptom|allerg|medicine|dawa|ilaj)"),
    ("legal", r"\b(contract|court|lawyer|solicitor|affidavit|agreement|liability|wakeel|adalat)"),
    ("immigration", r"\b(visa|asylum|home office|biometric|passport|immigration|sponsor|CAS\b|BRP)"),
    ("financial", r"\b(loan|interest rate|bank account|sort code|IBAN|tax return)"),
]


def sensitive(text: str) -> Optional[str]:
    kinds = [k for k, rx in SENSITIVE if re.search(rx, text, re.I)]
    return ", ".join(kinds) if kinds else None


def back_translation(
    source: str, translation: str, src_lang: str, tgt_lang: str, model: str = "qwen2.5:7b", ask_fn=ask
) -> Dict:
    """Translate back and compare with the source: shared words and numbers. A low overlap is a prompt to look."""
    back = clean_output(
        ask_fn(
            model,
            "Translate the TEXT into the target language. Return only the translation.",
            f"SOURCE LANGUAGE: {tgt_lang}\nTARGET LANGUAGE: {src_lang}\n\nTEXT:\n{translation}",
        )
    )
    a = set(re.findall(r"\w{3,}", source.lower()))
    b = set(re.findall(r"\w{3,}", back.lower()))
    overlap = len(a & b) / max(1, len(a))
    return {
        "back_translation": back,
        "word_overlap": round(overlap, 2),
        "numbers_lost": missing_numbers(source, back),
        "look_again": overlap < 0.4 or bool(missing_numbers(source, back)),
    }


# --------------------------------------------------------------------------- files

SRT_BLOCK = re.compile(r"(\d+)\s*\n(\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3})\s*\n(.*?)(?:\n\s*\n|\Z)", re.S)


def translate_srt(text: str, fn: Callable[[str], str]) -> str:
    """Subtitles translated line block by block; numbers and timings kept exactly."""
    out = []
    for n, timing, body in SRT_BLOCK.findall(text):
        out.append(f"{n}\n{timing}\n{fn(body.strip())}\n")
    return "\n".join(out)


def translate_docx(src: Path, dst: Path, fn: Callable[[str], str]) -> int:
    """A Word file translated paragraph by paragraph (and in tables); styles and layout stay. Needs python-docx."""
    from docx import Document

    doc = Document(str(src))
    n = 0
    paras = list(doc.paragraphs) + [p for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs]
    for p in paras:
        if p.text.strip():
            new = fn(p.text)
            for r in p.runs[1:]:
                r.text = ""
            if p.runs:
                p.runs[0].text = new
            n += 1
    doc.save(str(dst))
    return n


def translate_text_file(text: str, fn: Callable[[str], str]) -> str:
    """Plain text translated paragraph by paragraph, blank lines kept."""
    return "\n\n".join(fn(p) if p.strip() else p for p in text.split("\n\n"))


# --------------------------------------------------------------------------- report and learning


def quality_report(rows: List[Dict]) -> str:
    """rows: source, translation, target, notes. A table of what was checked and what a person must look at."""
    lines = ["# Translation quality report", "", "| # | Numbers kept | Script | Needs a person |", "|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        miss = missing_numbers(r["source"], r["translation"])
        scr = (
            script_problem(r["translation"], r["target"])
            if r["target"] in ("Urdu", "English", "Roman Urdu", "Arabic")
            else None
        )
        flag = any(str(n).startswith("CHECK BY A PERSON") for n in r.get("notes", [])) or bool(miss) or bool(scr)
        lines.append(
            f"| {i} | {'yes' if not miss else 'no: ' + ', '.join(miss)} | {scr or 'ok'} | {'yes' if flag else 'no'} |"
        )
    n_flag = sum(1 for x in lines[4:] if x.endswith("| yes |"))
    lines += ["", f"{len(rows)} translations; {n_flag} for a person to check."]
    return "\n".join(lines) + "\n"


PHRASES = [  # English, Roman Urdu, Urdu
    ("Hello, how are you?", "Assalam o Alaikum, aap kaise hain?", "السلام علیکم، آپ کیسے ہیں؟"),
    ("Thank you very much.", "Bohat shukriya.", "بہت شکریہ۔"),
    ("Please wait a moment.", "Zara intezar karein.", "ذرا انتظار کریں۔"),
    ("Where is the station?", "Station kahan hai?", "اسٹیشن کہاں ہے؟"),
    ("How much does this cost?", "Ye kitne ka hai?", "یہ کتنے کا ہے؟"),
    ("I don't understand.", "Mujhe samajh nahi aaya.", "مجھے سمجھ نہیں آیا۔"),
    ("Could you say that again, please?", "Dobara keh dein, please.", "دوبارہ کہہ دیں، مہربانی۔"),
    ("Your file is complete.", "Aap ki file mukammal hai.", "آپ کی فائل مکمل ہے۔"),
    ("The appointment is tomorrow at ten.", "Appointment kal das baje hai.", "ملاقات کل دس بجے ہے۔"),
    ("See you soon.", "Jald milte hain.", "جلد ملتے ہیں۔"),
]

QURAN_WORDS = [  # Arabic, transliteration, meaning
    ("الله", "Allah", "God"),
    ("رَبّ", "Rabb", "Lord, Sustainer"),
    ("رَحْمَٰن", "Rahman", "the Most Merciful"),
    ("رَحِيم", "Raheem", "the Especially Merciful"),
    ("كِتَاب", "Kitab", "book"),
    ("صَلَاة", "Salah", "prayer"),
    ("زَكَاة", "Zakah", "obligatory charity"),
    ("صَبْر", "Sabr", "patience"),
    ("شُكْر", "Shukr", "gratitude"),
    ("إِيمَان", "Iman", "faith"),
    ("تَقْوَىٰ", "Taqwa", "God-consciousness"),
    ("جَنَّة", "Jannah", "garden, Paradise"),
    ("يَوْم", "Yawm", "day"),
    ("قَلْب", "Qalb", "heart"),
    ("نُور", "Nur", "light"),
    ("عِلْم", "Ilm", "knowledge"),
    ("رَسُول", "Rasul", "messenger"),
    ("حَقّ", "Haqq", "truth, right"),
    ("دِين", "Deen", "way of life, religion"),
    ("سَلَام", "Salam", "peace"),
]


def daily(day_number: int, kind: str = "phrase") -> Tuple[str, str, str]:
    items = PHRASES if kind == "phrase" else QURAN_WORDS
    return items[day_number % len(items)]


def quiz(kind: str = "phrase", n: int = 5, start: int = 0) -> List[Dict]:
    items = PHRASES if kind == "phrase" else QURAN_WORDS
    out = []
    for i in range(n):
        a, b, c = items[(start + i) % len(items)]
        out.append(
            {
                "ask": a if kind == "phrase" else b,
                "answer": b if kind == "phrase" else c,
                "also": c if kind == "phrase" else a,
            }
        )
    return out


def name_kept(source: str, translation: str, names: List[str]) -> float:
    """Share of the given names that appear unchanged in the translation (a separate score from meaning)."""
    present = [n for n in names if n in source]
    return round(sum(n in translation for n in present) / len(present), 3) if present else 1.0


__all__ = ["numbers", "EXTRA_LANGUAGES"]
