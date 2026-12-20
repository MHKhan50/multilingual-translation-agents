"""Do open machine-translation models keep the numbers?

Sentences: English sentences that contain a number, from the OPUS-100 test sets (Helsinki-NLP/opus-100), up to 300
per language. Systems: the open Marian OPUS-MT models (Tiedemann and Thottingal, 2020) for English to Urdu, Arabic,
Hindi, French and German, run on CPU. For each output we compare the numbers with the English source using a check
that maps every Unicode digit to 0-9 and ignores group separators, and record which digit script the model writes.
The human reference of the same sentence is checked the same way for comparison. A random sample of 40 flagged
model outputs per language is saved for a hand audit (dropped or changed number versus legitimate rewrite).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import unicodedata
from collections import Counter

import numpy as np
import pandas as pd

MODELS = {
    "ur": "Helsinki-NLP/opus-mt-en-ur",
    "ar": "Helsinki-NLP/opus-mt-en-ar",
    "hi": "Helsinki-NLP/opus-mt-en-hi",
    "fr": "Helsinki-NLP/opus-mt-en-fr",
    "de": "Helsinki-NLP/opus-mt-en-de",
}
PREFIX = {"ar": ">>ara<< "}
CAP = 300
AUDIT = 40
SEED = 0
ASCII_NUM = re.compile(r"[0-9]+(?:[.,][0-9]+)*")
UNI_NUM = re.compile(r"\d+(?:[.,٫٬،'’]\d+)*")


def numbers(s: str) -> Counter:
    return Counter(
        "".join(str(unicodedata.digit(c)) for c in t if unicodedata.category(c) == "Nd") for t in UNI_NUM.findall(s)
    )


def digit_script(s: str) -> str:
    names = set()
    for ch in s:
        if unicodedata.category(ch) == "Nd":
            n = unicodedata.name(ch).split(" DIGIT")[0]
            names.add("ASCII" if n.startswith("DIGIT") else n)
    return "+".join(sorted(names)) if names else "none"


def flag(src: str, tgt: str) -> bool:
    return numbers(src) != numbers(tgt)


def sentences(lang: str):
    from datasets import load_dataset

    for cfg in (f"en-{lang}", f"{lang}-en"):
        try:
            d = load_dataset("Helsinki-NLP/opus-100", cfg, split="test")
            pairs = [(x["translation"]["en"], x["translation"][lang]) for x in d]
            pairs = [p for p in pairs if ASCII_NUM.search(p[0]) and 3 <= len(p[0].split()) <= 60]
            rng = np.random.default_rng(SEED)
            idx = rng.choice(len(pairs), size=min(CAP, len(pairs)), replace=False)
            return [pairs[i] for i in sorted(idx)]
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError(last)


def translate(lang: str, src: list, bs: int = 16) -> list:
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    tok = MarianTokenizer.from_pretrained(MODELS[lang])
    m = MarianMTModel.from_pretrained(MODELS[lang]).eval()
    out = []
    for i in range(0, len(src), bs):
        batch = [PREFIX.get(lang, "") + s for s in src[i : i + bs]]
        enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=256)
        with torch.no_grad():
            gen = m.generate(**enc, num_beams=4, max_new_tokens=256)
        out += tok.batch_decode(gen, skip_special_tokens=True)
        print(lang, i + len(batch), "/", len(src), flush=True)
    return out


def analyse(lang: str, pairs: list, mt: list, out: str) -> dict:
    rows = [
        {
            "source": s,
            "reference": r,
            "mt": t,
            "flag_mt": flag(s, t),
            "flag_ref": flag(s, r),
            "mt_script": digit_script(t),
            "ref_script": digit_script(r),
        }
        for (s, r), t in zip(pairs, mt)
    ]
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(out, f"mt_{lang}.csv"), index=False)
    fl = d[d.flag_mt]
    if len(fl):
        fl.sample(min(AUDIT, len(fl)), random_state=SEED).to_csv(os.path.join(out, f"audit_{lang}.csv"), index=False)
    return {
        "sentences": int(len(d)),
        "mt_flag_rate": float(d.flag_mt.mean()),
        "ref_flag_rate": float(d.flag_ref.mean()),
        "both_flag": float((d.flag_mt & d.flag_ref).mean()),
        "mt_digit_scripts": d.mt_script.value_counts().to_dict(),
        "ref_digit_scripts": d.ref_script.value_counts().to_dict(),
    }


def figure(res: dict, path: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    L = list(res["languages"])
    x = np.arange(len(L))
    w = 0.38
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(x - w / 2, [res["languages"][g]["mt_flag_rate"] for g in L], w, color="#1f5fbf", label="OPUS-MT output")
    ax.bar(x + w / 2, [res["languages"][g]["ref_flag_rate"] for g in L], w, color="#f2c12e", label="Human reference")
    ax.set_xticks(x)
    ax.set_xticklabels(L)
    ax.set_ylim(0, 1)
    ax.legend(frameon=False)
    ax.set_ylabel("Sentences whose numbers differ from the source")
    ax.set_title("Number mismatches: machine translation against the human reference")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="mt_numbers_study/results")
    ap.add_argument("--langs", nargs="+", default=list(MODELS))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = {"cap_per_language": CAP, "models": MODELS, "languages": {}}
    for g in a.langs:
        try:
            pairs = sentences(g)
            mt = translate(g, [s for s, _ in pairs])
            res["languages"][g] = analyse(g, pairs, mt, a.out)
            print(g, res["languages"][g], flush=True)
        except Exception as e:  # noqa: BLE001
            print("skip", g, e, flush=True)
        with open(os.path.join(a.out, "summary.json"), "w") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    figure(res, os.path.join(a.out, "mt_numbers.png"))


if __name__ == "__main__":
    main()
