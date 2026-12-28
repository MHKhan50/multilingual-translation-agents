from linguaflow import core
from linguaflow.checks import missing_numbers, script_problem


def test_missing_numbers_any_script_and_separators():
    assert missing_numbers("Fee is 1,200 pounds for 2 years", "فیس ۱۲۰۰ پاؤنڈ ۲ سال") == []
    assert missing_numbers("615 dolphins", "66 ڈولفن") == ["615"]
    assert missing_numbers("No numbers", "کوئی نہیں") == []


def test_script_problem():
    assert script_problem("Aap ki file tayyar hai", "Roman Urdu") is None
    assert "Urdu/Arabic script" in script_problem("آپ کی فائل", "Roman Urdu")
    assert "Latin letters" in script_problem("Aap ki file", "Urdu")


def test_number_fix_and_no_self_review(monkeypatch):
    calls = []

    def fake(model, system, user, **kw):
        calls.append((model, system[:40]))
        if "dropped or changed these numbers" in system:
            return "Aap ki fee 1200 pound hai, 2 saal ke liye."
        if "independent bilingual reviewer" in system:
            return core.NO_ISSUES
        return "Aap ki fee pound hai, 2 saal ke liye."

    t, notes, draft, review = core.checked_translation(
        "Your fee is 1,200 pounds for 2 years.", "English", "Roman Urdu", "m1", None, ask_fn=fake
    )
    assert "1200" in t and notes[0] == "Numbers restored: 1200" and review == ""
    assert not any("reviewer" in s for _, s in calls)  # no self-review by default
    core.checked_translation("2 years", "English", "Roman Urdu", "m1", "m2", ask_fn=fake)
    assert any(m == "m2" for m, _ in calls)  # review only by a different model


def test_number_still_missing_is_flagged():
    t, notes, *_ = core.checked_translation(
        "615 dolphins", "English", "Urdu", "m", None, ask_fn=lambda *a, **k: "ڈولفن 66"
    )
    assert any(n.startswith("CHECK BY A PERSON: numbers missing") for n in notes)
