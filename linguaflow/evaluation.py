"""Does the reviewer agent improve translation? A paired evaluation on FLORES+ (English <-> Urdu).

For every sentence the same first draft is scored twice: as it is ("direct") and after the review-and-revise
step ("reviewed"). The difference is therefore caused by the review step alone. If the reviewer finds no
errors the draft is kept unchanged, as in the app.

Run (after scripts/fetch_flores.py):
    python3 -m linguaflow.evaluation --models qwen2.5:7b llama3.1:8b --n 100
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import time
from pathlib import Path

from .core import ask, has_issues, review, revise, translate

LANG = {"eng_Latn": "English", "urd_Arab": "Urdu"}
DIRECTIONS = [("eng_Latn", "urd_Arab"), ("urd_Arab", "eng_Latn")]
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ARABIC_SCRIPT = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
_LATIN = re.compile(r"[A-Za-z]")


def load_pairs(data_dir: str | Path) -> list[dict]:
    d = Path(data_dir)
    eng = (d / "devtest.eng_Latn").read_text(encoding="utf-8").splitlines()
    urd = (d / "devtest.urd_Arab").read_text(encoding="utf-8").splitlines()
    if len(eng) != len(urd):
        raise ValueError(f"line counts differ: {len(eng)} English, {len(urd)} Urdu")
    return [{"id": i, "eng_Latn": e, "urd_Arab": u} for i, (e, u) in enumerate(zip(eng, urd))]


def sample(pairs: list[dict], n: int, seed: int = 13) -> list[dict]:
    """The first n pairs of one fixed shuffle, so a smaller n is a subset of a larger one."""
    order = list(pairs)
    random.Random(seed).shuffle(order)
    return sorted(order[:n], key=lambda p: p["id"])


def numbers(text: str) -> list[str]:
    return re.findall(r"\d+(?:[.,]\d+)*", text.translate(_DIGITS))


def numbers_kept(src: str, hyp: str) -> bool | None:
    """True if every number in the source appears in the output (Urdu digits normalised). None if no numbers."""
    want = numbers(src)
    if not want:
        return None
    have = [x.replace(",", "") for x in numbers(hyp)]
    return all(w.replace(",", "") in have for w in want)


def right_script(hyp: str, tgt: str) -> bool:
    """Urdu output should be mainly Arabic script; English output should not contain it."""
    arabic, latin = len(_ARABIC_SCRIPT.findall(hyp)), len(_LATIN.findall(hyp))
    return arabic > latin if tgt == "urd_Arab" else arabic == 0


def run_one(pair: dict, src: str, tgt: str, model: str, ask_fn=ask, seed: int = 0) -> dict:
    kw = {"temperature": 0.0, "seed": seed}
    s, t = LANG[src], LANG[tgt]
    t0 = time.time()
    draft = translate(pair[src], s, t, model, ask_fn=ask_fn, **kw)
    rev = review(pair[src], draft, s, t, model, ask_fn=ask_fn, **kw)
    final = revise(pair[src], draft, rev, s, t, model, ask_fn=ask_fn, **kw) if has_issues(rev) else draft
    return {
        "model": model,
        "direction": f"{src}-{tgt}",
        "id": pair["id"],
        "source": pair[src],
        "reference": pair[tgt],
        "direct": draft,
        "review": rev,
        "flagged": has_issues(rev),
        "reviewed": final,
        "seconds": round(time.time() - t0, 2),
    }


def run(pairs: list[dict], models: list[str], out: str | Path, ask_fn=ask, log=print) -> Path:
    """Resumable: rows already in ``out`` are skipped."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["model"], r["direction"], r["id"]))
    total = len(models) * len(DIRECTIONS) * len(pairs)
    ids = {p["id"] for p in pairs}
    k = sum(1 for (m, _, i) in done if m in models and i in ids)
    with out.open("a", encoding="utf-8") as f:
        for model in models:
            for src, tgt in DIRECTIONS:
                for p in pairs:
                    if (model, f"{src}-{tgt}", p["id"]) in done:
                        continue
                    f.write(json.dumps(run_one(p, src, tgt, model, ask_fn), ensure_ascii=False) + "\n")
                    f.flush()
                    k += 1
                    if k % 25 == 0:
                        log(f"{k}/{total} {model} {src}-{tgt}")
    return out


def run_cross(runs: str | Path, out: str | Path, reviewers: dict, ids: set, ask_fn=ask, log=print) -> Path:
    """External review: another model reviews each existing first draft; the drafting model then revises.

    The drafts are taken unchanged from ``runs``, so the comparison with self-review is paired.
    Rows are written with model = "<drafter> reviewed by <reviewer>". Resumable.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {
            (r["model"], r["direction"], r["id"]) for r in map(json.loads, out.read_text(encoding="utf-8").splitlines())
        }
    base = [
        r
        for r in map(json.loads, Path(runs).read_text(encoding="utf-8").splitlines())
        if r["id"] in ids and r["model"] in reviewers
    ]
    kw = {"temperature": 0.0, "seed": 0}
    with out.open("a", encoding="utf-8") as f:
        for k, r in enumerate(base, 1):
            name = f"{r['model']} reviewed by {reviewers[r['model']]}"
            if (name, r["direction"], r["id"]) in done:
                continue
            src, tgt = (LANG[x] for x in r["direction"].split("-"))
            t0 = time.time()
            rev = review(r["source"], r["direct"], src, tgt, reviewers[r["model"]], ask_fn=ask_fn, **kw)
            final = (
                revise(r["source"], r["direct"], rev, src, tgt, r["model"], ask_fn=ask_fn, **kw)
                if has_issues(rev)
                else r["direct"]
            )
            f.write(
                json.dumps(
                    {
                        **r,
                        "model": name,
                        "review": rev,
                        "flagged": has_issues(rev),
                        "reviewed": final,
                        "seconds": round(time.time() - t0, 2),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            f.flush()
            if k % 25 == 0:
                log(f"{k}/{len(base)} {name} {r['direction']}")
    return out


def _chrf():
    from sacrebleu.metrics import CHRF  # imported here so the app does not need sacrebleu

    return CHRF(word_order=2)  # chrF++


def summarise(rows: list[dict], n_boot: int = 1000, seed: int = 7) -> list[dict]:
    chrf = _chrf()
    rng = random.Random(seed)
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault((r["model"], r["direction"]), []).append(r)
    out = []
    for (model, direction), g in sorted(groups.items()):
        g = sorted(g, key=lambda r: r["id"])
        refs = [r["reference"] for r in g]
        tgt = direction.split("-")[1]
        res = {
            "model": model,
            "direction": direction,
            "n": len(g),
            "flagged_by_reviewer": sum(r["flagged"] for r in g) / len(g),
            "changed_by_revision": sum(r["reviewed"] != r["direct"] for r in g) / len(g),
        }
        sent = {}
        for cond in ("direct", "reviewed"):
            hyps = [r[cond] for r in g]
            res[f"chrf_{cond}"] = chrf.corpus_score(hyps, [refs]).score
            sent[cond] = [chrf.sentence_score(h, [ref]).score for h, ref in zip(hyps, refs)]
            kept = [k for k in (numbers_kept(r["source"], r[cond]) for r in g) if k is not None]
            res[f"numbers_kept_{cond}"] = sum(kept) / len(kept) if kept else float("nan")
            res[f"right_script_{cond}"] = sum(right_script(h, tgt) for h in hyps) / len(g)
        diff = [b - a for a, b in zip(sent["direct"], sent["reviewed"])]
        boots = sorted(sum(diff[rng.randrange(len(diff))] for _ in diff) / len(diff) for _ in range(n_boot))
        res["chrf_delta"] = res["chrf_reviewed"] - res["chrf_direct"]
        res["sentence_delta_mean"] = sum(diff) / len(diff)
        res["sentence_delta_lo"], res["sentence_delta_hi"] = boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]
        res["revision_better"] = sum(d > 0 for d in diff) / len(diff)
        res["revision_worse"] = sum(d < 0 for d in diff) / len(diff)
        res["n_with_numbers"] = sum(numbers_kept(r["source"], r["direct"]) is not None for r in g)
        out.append(res)
    return out


def write_summary(summary: list[dict], csv_path: str | Path, md_path: str | Path) -> None:
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    lines = [
        "| Model | Direction | n | chrF++ direct | chrF++ reviewed | Δ (sentence mean, 95% CI) | Flagged | Changed | Better / worse | Numbers kept (direct → reviewed) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in summary:
        lines.append(
            f"| {s['model']} | {s['direction'].replace('_Latn', '').replace('_Arab', '').replace('-', '→')} | {s['n']} "
            f"| {s['chrf_direct']:.1f} | {s['chrf_reviewed']:.1f} "
            f"| {s['sentence_delta_mean']:+.2f} [{s['sentence_delta_lo']:+.2f}, {s['sentence_delta_hi']:+.2f}] "
            f"| {100 * s['flagged_by_reviewer']:.0f}% | {100 * s['changed_by_revision']:.0f}% "
            f"| {100 * s['revision_better']:.0f}% / {100 * s['revision_worse']:.0f}% "
            f"| {100 * s['numbers_kept_direct']:.0f}% → {100 * s['numbers_kept_reviewed']:.0f}% (n={s['n_with_numbers']}) |"
        )
    Path(md_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", default="data/flores_plus")
    ap.add_argument("--models", nargs="+", default=["qwen2.5:7b"])
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", default="results/v0.2")
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument(
        "--cross",
        action="store_true",
        help="external review: each model's drafts reviewed by the other model (needs exactly two --models)",
    )
    ap.add_argument(
        "--pairs",
        nargs="*",
        default=[],
        help="with --cross: drafter:reviewer pairs, e.g. qwen2.5:3b@llama3.1:8b (use @ between the two models)",
    )
    a = ap.parse_args(argv)
    out = Path(a.out)
    runs = out / "runs.jsonl"
    if a.cross:
        if a.pairs:
            pairs = [tuple(x.split("@", 1)) for x in a.pairs]
            if any(len(p) != 2 or p[0] == p[1] for p in pairs):
                raise SystemExit("pairs look like drafter@reviewer, with two different models")
        elif len(a.models) == 2:
            pairs = [(a.models[0], a.models[1]), (a.models[1], a.models[0])]
        else:
            raise SystemExit("--cross needs two --models or --pairs")
        keep = {p["id"] for p in sample(load_pairs(a.data_dir), a.n)}
        cross = out / "cross" / "runs.jsonl"
        if not a.summary_only:
            for drafter, reviewer in pairs:
                run_cross(runs, cross, {drafter: reviewer}, keep)
        rows = [r for r in map(json.loads, cross.read_text(encoding="utf-8").splitlines()) if r["id"] in keep]
        summary = summarise(rows)
        write_summary(summary, out / "cross" / "summary.csv", out / "cross" / "summary.md")
        print((out / "cross" / "summary.md").read_text(encoding="utf-8"))
        return
    if not a.summary_only:
        pairs = sample(load_pairs(a.data_dir), a.n)
        print(f"{len(pairs)} sentences x {len(DIRECTIONS)} directions x {len(a.models)} models")
        run(pairs, a.models, runs)
    keep = {p["id"] for p in sample(load_pairs(a.data_dir), a.n)}
    rows = [r for r in map(json.loads, runs.read_text(encoding="utf-8").splitlines()) if r["id"] in keep]
    summary = summarise(rows)
    write_summary(summary, out / "summary.csv", out / "summary.md")
    print((out / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
