"""Checks made in code on every translation, from what this repository's own studies found:

- English to Urdu loses numbers in most sentences that have them (mt_numbers_study: about 62% with OPUS-MT), so
  every number in the source must appear in the translation (any digit script, separators ignored); one targeted
  fix is tried, and a translation that still misses a number is marked for human review.
- Urdu output must be in Urdu script, Roman Urdu and English in Latin letters.
- A small model reviewing its own draft did not improve translation and sometimes made it worse (evaluation, v0.2),
  so the app applies a revision only when the reviewer is a different model.
"""

from __future__ import annotations

import re
from typing import List, Optional

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩०१२३४५६७८९", "012345678901234567890123456789")
_ARABIC_SCRIPT = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
_LATIN = re.compile(r"[A-Za-z]")
ARABIC_SCRIPT_LANGS = {"Urdu", "Arabic"}
LATIN_LANGS = {"English", "Roman Urdu", "Spanish", "French", "German", "Portuguese", "Turkish", "Swahili", "Italian"}


def numbers(text: str) -> List[str]:
    return [n.replace(",", "") for n in re.findall(r"\d+(?:[.,]\d+)*", text.translate(_DIGITS))]


def missing_numbers(source: str, translation: str) -> List[str]:
    """Numbers in the source that the translation does not contain (each listed once)."""
    have = numbers(translation)
    out = []
    for n in numbers(source):
        if n not in have and n not in out:
            out.append(n)
    return out


def script_problem(translation: str, target: str) -> Optional[str]:
    arabic, latin = len(_ARABIC_SCRIPT.findall(translation)), len(_LATIN.findall(translation))
    if target in ARABIC_SCRIPT_LANGS and latin > arabic:
        return f"{target} translation is mostly in Latin letters"
    if target in LATIN_LANGS and arabic > 0:
        return f"{target} translation contains Urdu/Arabic script"
    return None
