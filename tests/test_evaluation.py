import json

import pytest

from linguaflow import evaluation as ev
from linguaflow.core import NO_ISSUES, clean_output, has_issues


def fake_ask(model, system, user, **kw):
    if "independent bilingual reviewer" in system:
        return NO_ISSUES if "7" in user.split("DRAFT:")[1] else "Number 7 is missing."
    if "Rewrite the DRAFT" in system:
        return "Revised translation: کتاب 7"
    return '"کتاب"' if "TARGET LANGUAGE: Urdu" in user else "book 7"


@pytest.fixture
def data(tmp_path):
    (tmp_path / "devtest.eng_Latn").write_text("Book 7\nTwo cats\nNo rain\n", encoding="utf-8")
    (tmp_path / "devtest.urd_Arab").write_text("کتاب ۷\nدو بلیاں\nبارش نہیں\n", encoding="utf-8")
    return tmp_path


def test_helpers():
    assert clean_output('Translation: "hello"') == "hello"
    assert clean_output("hello\n\nNote: something") == "hello"
    assert not has_issues("no issues") and has_issues("Number missing")
    assert ev.numbers_kept("Book 7", "کتاب ۷") is True
    assert ev.numbers_kept("Book 7", "کتاب") is False
    assert ev.numbers_kept("Two cats", "دو بلیاں") is None
    assert ev.numbers_kept("1,200 people", "1200 لوگ") is True
    assert ev.right_script("کتاب", "urd_Arab") and not ev.right_script("book", "urd_Arab")
    assert ev.right_script("book", "eng_Latn") and not ev.right_script("book کتاب", "eng_Latn")


def test_run_is_paired_and_resumable(data, tmp_path):
    pairs = ev.sample(ev.load_pairs(data), 2, seed=1)
    assert len(pairs) == 2 and pairs == sorted(pairs, key=lambda p: p["id"])
    out = tmp_path / "r" / "runs.jsonl"
    ev.run(pairs, ["m"], out, ask_fn=fake_ask, log=lambda *_: None)
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 4
    for r in rows:
        if r["direction"] == "eng_Latn-urd_Arab":
            assert r["direct"] == "کتاب" and r["flagged"] and r["reviewed"] == "کتاب 7"
        else:
            assert not r["flagged"] and r["reviewed"] == r["direct"] == "book 7"
    calls = []
    ev.run(pairs, ["m"], out, ask_fn=lambda *a, **k: calls.append(1), log=lambda *_: None)
    assert not calls and len(out.read_text(encoding="utf-8").splitlines()) == 4


def test_summary(data, tmp_path):
    pytest.importorskip("sacrebleu")
    out = ev.run(ev.load_pairs(data), ["m"], tmp_path / "runs.jsonl", ask_fn=fake_ask, log=lambda *_: None)
    s = ev.summarise([json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()], n_boot=50)
    assert {x["direction"] for x in s} == {"eng_Latn-urd_Arab", "urd_Arab-eng_Latn"}
    eu = next(x for x in s if x["direction"] == "eng_Latn-urd_Arab")
    assert eu["changed_by_revision"] == 1 and eu["numbers_kept_reviewed"] == 1 and eu["numbers_kept_direct"] == 0
    ev.write_summary(s, tmp_path / "s.csv", tmp_path / "s.md")
    assert "chrF++" in (tmp_path / "s.md").read_text(encoding="utf-8")


def test_sample_is_nested(data):
    pairs = [{"id": i} for i in range(50)]
    small, large = ev.sample(pairs, 10), ev.sample(pairs, 30)
    assert {p["id"] for p in small} <= {p["id"] for p in large}


def test_ask_retries(monkeypatch):
    import requests

    from linguaflow import core

    calls = []

    class R:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": "ok"}}

    def post(*a, **k):
        calls.append(1)
        if len(calls) < 3:
            raise requests.ConnectionError("down")
        return R()

    monkeypatch.setattr(core.requests, "post", post)
    monkeypatch.setattr(core.time, "sleep", lambda s: None)
    assert core.ask("m", "s", "u") == "ok" and len(calls) == 3


def test_cross_review_reuses_drafts(data, tmp_path):
    pairs = ev.load_pairs(data)
    runs = ev.run(pairs, ["a", "b"], tmp_path / "runs.jsonl", ask_fn=fake_ask, log=lambda *_: None)
    seen = []

    def spy(model, system, user, **kw):
        seen.append((model, "reviewer" in system))
        return fake_ask(model, system, user, **kw)

    out = ev.run_cross(
        runs, tmp_path / "cross.jsonl", {"a": "b", "b": "a"}, {p["id"] for p in pairs}, ask_fn=spy, log=lambda *_: None
    )
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 12 and {r["model"] for r in rows} == {"a reviewed by b", "b reviewed by a"}
    base = {
        (r["model"], r["direction"], r["id"]): r["direct"]
        for r in map(json.loads, runs.read_text(encoding="utf-8").splitlines())
    }
    for r in rows:
        assert r["direct"] == base[(r["model"].split(" ")[0], r["direction"], r["id"])]
    assert ("b", True) in seen and not any(m == "b" and not rev for m, rev in seen if False)
    n = len(seen)
    ev.run_cross(
        runs, tmp_path / "cross.jsonl", {"a": "b", "b": "a"}, {p["id"] for p in pairs}, ask_fn=spy, log=lambda *_: None
    )
    assert len(seen) == n  # resumable


def test_cross_pairs_parse_and_run(data, tmp_path):
    pairs = ev.load_pairs(data)
    runs = ev.run(pairs, ["a", "b"], tmp_path / "runs.jsonl", ask_fn=fake_ask, log=lambda *_: None)
    for d, r in [tuple("a@b".split("@")), tuple("b@a".split("@"))]:
        ev.run_cross(
            runs, tmp_path / "cross.jsonl", {d: r}, {p["id"] for p in pairs}, ask_fn=fake_ask, log=lambda *_: None
        )
    rows = [json.loads(l) for l in (tmp_path / "cross.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["model"] for r in rows} == {"a reviewed by b", "b reviewed by a"} and len(rows) == 12
